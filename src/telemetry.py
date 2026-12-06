"""Real-time hardware telemetry collector running on a dedicated background QThread."""

from __future__ import annotations

import os
import re
import socket
import threading
import time
from collections import deque
from dataclasses import dataclass, field

import psutil
from PySide6.QtCore import QThread, Signal

from .win_native import (
    BatteryStateSnapshot,
    PdhCollector,
    detect_hybrid_thread_flags,
    get_battery_state,
    get_cpu_registry_info,
    get_performance_info,
    shorten_cpu_name,
)

try:
    import pynvml  # provided by nvidia-ml-py
    _HAS_NVML = True
except Exception:
    pynvml = None
    _HAS_NVML = False


HISTORY_LEN = 54
_PID_RE = re.compile(r"pid_(\d+)_", re.IGNORECASE)
_LUID_RE = re.compile(r"luid_(0x[0-9a-fA-F]+_0x[0-9a-fA-F]+)_", re.IGNORECASE)


@dataclass
class ProcessMetric:
    pid: int
    name: str
    cpu_pct: float
    mem_gb: float
    gpu_pct: float
    disk_mbps: float


@dataclass
class PartitionMetric:
    mount: str
    used_gb: float
    total_gb: float
    percent: float


@dataclass
class TelemetrySnapshot:
    # Host & static info
    username: str = ""
    hostname: str = ""
    cpu_name: str = ""
    cpu_short: str = ""
    physical_cores: int = 0
    logical_threads: int = 0
    p_thread_flags: list[bool] = field(default_factory=list)
    p_core_threads: int = 0
    e_core_threads: int = 0
    uptime_sec: float = 0.0

    # CPU real-time
    cpu_total: float = 0.0
    per_thread: list[float] = field(default_factory=list)
    p_avg: float = 0.0
    e_avg: float = 0.0
    cpu_ghz: float = 0.0
    p_ghz: float = 0.0
    e_ghz: float = 0.0
    cpu_temp_c: float | None = None
    ctx_switches_k: float = 0.0
    interrupts_k: float = 0.0
    proc_count: int = 0
    thread_count: int = 0
    handle_count_k: float = 0.0

    # NVIDIA dGPU (NVML) + Intel iGPU (PDH)
    dgpu_available: bool = False
    dgpu_name: str = "GPU"
    dgpu_short: str = "GPU"
    dgpu_util: float = 0.0
    dgpu_mem_ctrl: float = 0.0
    dgpu_vram_used_gb: float = 0.0
    dgpu_vram_total_gb: float = 0.0
    dgpu_temp_c: float | None = None
    dgpu_power_w: float | None = None
    dgpu_power_limit_w: float | None = None
    dgpu_clock_mhz: int = 0
    dgpu_mem_clock_mhz: int = 0
    dgpu_enc_pct: int = 0
    dgpu_dec_pct: int = 0
    dgpu_fan_pct: int | None = None
    dgpu_pstate: str = ""

    igpu_util: float = 0.0
    igpu_shared_gb: float = 0.0

    # RAM & Virtual Memory
    ram_total_gb: float = 0.0
    ram_used_gb: float = 0.0
    ram_avail_gb: float = 0.0
    ram_pct: float = 0.0
    ram_standby_gb: float = 0.0
    ram_modified_gb: float = 0.0
    ram_commit_gb: float = 0.0
    ram_commit_limit_gb: float = 0.0
    swap_used_gb: float = 0.0
    swap_total_gb: float = 0.0

    # Storage (NVMe / Disk)
    disk_active_pct: float = 0.0
    disk_read_bps: float = 0.0
    disk_write_bps: float = 0.0
    disk_read_iops: int = 0
    disk_write_iops: int = 0
    disk_latency_ms: float = 0.0
    partitions: list[PartitionMetric] = field(default_factory=list)

    # Network
    net_iface: str = "Network"
    net_link_mbps: int = 0
    net_down_bps: float = 0.0
    net_up_bps: float = 0.0
    net_rx_total_gb: float = 0.0
    net_tx_total_gb: float = 0.0
    net_ping_ms: float | None = None
    net_tcp_conns: int = 0
    net_udp_conns: int = 0

    # Battery
    battery: BatteryStateSnapshot = field(default_factory=BatteryStateSnapshot)

    # Processes
    processes: list[ProcessMetric] = field(default_factory=list)

    # Ring buffers for charts
    hist_cpu: list[float] = field(default_factory=list)
    hist_gpu: list[float] = field(default_factory=list)
    hist_ram: list[float] = field(default_factory=list)
    hist_net_dn: list[float] = field(default_factory=list)
    hist_net_up: list[float] = field(default_factory=list)
    hist_cpu_temp: list[float] = field(default_factory=list)
    hist_gpu_temp: list[float] = field(default_factory=list)


class TelemetryWorker(QThread):
    """Low-overhead real-time hardware sampler (<0.5% CPU)."""

    snapshot_ready = Signal(object)

    def __init__(self, interval_ms: int = 1000, parent=None) -> None:
        super().__init__(parent)
        self._interval_ms = max(400, interval_ms)
        self._running = True
        self._paused = False
        self._drag_paused = False
        self._lock = threading.Lock()

        # Async ping state
        self._ping_ms: float | None = None
        self._ping_thread: threading.Thread | None = None

        # Histories
        self._hist_cpu: deque[float] = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self._hist_gpu: deque[float] = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self._hist_ram: deque[float] = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self._hist_net_dn: deque[float] = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self._hist_net_up: deque[float] = deque([0.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self._hist_cpu_temp: deque[float] = deque([45.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self._hist_gpu_temp: deque[float] = deque([40.0] * HISTORY_LEN, maxlen=HISTORY_LEN)

    def set_interval_ms(self, ms: int) -> None:
        with self._lock:
            self._interval_ms = max(400, int(ms))

    def set_paused(self, paused: bool) -> None:
        with self._lock:
            self._paused = bool(paused)

    def set_drag_paused(self, paused: bool) -> None:
        with self._lock:
            self._drag_paused = bool(paused)

    def stop(self) -> None:
        self._running = False
        self.wait(2500)

    def _start_ping_loop(self) -> None:
        def _ping_worker() -> None:
            targets = [("223.5.5.5", 53), ("1.1.1.1", 53), ("8.8.8.8", 53)]
            while self._running:
                measured = None
                for host, port in targets:
                    try:
                        t0 = time.perf_counter()
                        sock = socket.create_connection((host, port), timeout=1.5)
                        rtt = (time.perf_counter() - t0) * 1000.0
                        sock.close()
                        measured = rtt
                        break
                    except OSError:
                        continue
                self._ping_ms = measured
                for _ in range(40):
                    if not self._running:
                        return
                    time.sleep(0.1)

        self._ping_thread = threading.Thread(target=_ping_worker, daemon=True)
        self._ping_thread.start()

    @staticmethod
    def _shorten_gpu_name(name: str) -> str:
        s = name.replace("NVIDIA GeForce ", "").replace("NVIDIA ", "")
        s = s.replace(" Laptop GPU", " Laptop")
        return s.strip()

    @staticmethod
    def _is_virtual_nic(name: str, speed_mbps: int = 0) -> bool:
        # WinTUN / virtual tunnel adapters typically report 4294 Mbps (0xFFFFFFFF bps sentinel)
        if speed_mbps == 4294 or speed_mbps >= 40000:
            return True
        low = name.lower()
        virtual_keywords = (
            "loopback",
            "vethernet",
            "virtual",
            "wsl",
            "wintun",
            "tailscale",
            "wireguard",
            "zerotier",
            "vmware",
            "vbox",
            "hyper-v",
            "bluetooth",
            "npcap",
            "teredo",
            "isatap",
            "tun",
            "tap",
        )
        return any(k in low for k in virtual_keywords)

    @classmethod
    def _get_active_net_iface(cls) -> tuple[str, int, list[str]]:
        """Return (display_name, link_speed_mbps, physical_nic_names)."""
        try:
            stats = psutil.net_if_stats()
            phys_up: list[tuple[str, int]] = []
            fallback_up: list[tuple[str, int]] = []
            for name, st in stats.items():
                if not st.isup:
                    continue
                if "loopback" in name.lower():
                    continue
                if cls._is_virtual_nic(name, st.speed):
                    fallback_up.append((name, st.speed))
                else:
                    phys_up.append((name, st.speed))
            candidates = phys_up if phys_up else fallback_up
            if not candidates:
                return "Network", 0, []
            # Prefer real Ethernet/WLAN with sensible speed
            candidates.sort(key=lambda item: (item[1] if item[1] < 40000 else 0), reverse=True)
            best_name, best_speed = candidates[0]
            nic_names = [n for n, _ in phys_up] if phys_up else [best_name]
            return best_name, best_speed, nic_names
        except Exception:
            return "Network", 0, []

    @staticmethod
    def _get_partitions() -> list[PartitionMetric]:
        out: list[PartitionMetric] = []
        try:
            for part in psutil.disk_partitions(all=False):
                if "cdrom" in part.opts.lower() or not part.fstype:
                    continue
                try:
                    u = psutil.disk_usage(part.mountpoint)
                    gb = 1024.0 ** 3
                    label = part.device.rstrip("\\")
                    out.append(
                        PartitionMetric(
                            mount=label,
                            used_gb=u.used / gb,
                            total_gb=u.total / gb,
                            percent=u.percent,
                        )
                    )
                except OSError:
                    continue
        except Exception:
            pass
        return out[:4]

    def run(self) -> None:
        # Static hardware discovery
        username = os.environ.get("USERNAME", "User")
        hostname = socket.gethostname()
        cpu_name, base_ghz = get_cpu_registry_info()
        cpu_short = shorten_cpu_name(cpu_name)
        physical_cores = psutil.cpu_count(logical=False) or 1
        logical_threads = psutil.cpu_count(logical=True) or 1
        p_flags = detect_hybrid_thread_flags(logical_threads)
        p_tids = [i for i, is_p in enumerate(p_flags) if is_p]
        e_tids = [i for i, is_p in enumerate(p_flags) if not is_p]
        boot_time = psutil.boot_time()

        # Init NVML (NVIDIA GPU)
        nvml_handle = None
        dgpu_name = ""
        dgpu_short = "GPU"
        if _HAS_NVML:
            try:
                pynvml.nvmlInit()
                if pynvml.nvmlDeviceGetCount() > 0:
                    nvml_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                    raw = pynvml.nvmlDeviceGetName(nvml_handle)
                    dgpu_name = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else str(raw)
                    dgpu_short = self._shorten_gpu_name(dgpu_name)
            except Exception:
                nvml_handle = None

        # Init native PDH
        pdh_col = PdhCollector(
            p_tid=p_tids[0] if p_tids else 0,
            e_tid=e_tids[0] if e_tids else None,
        )

        # Prime psutil counters & process cache BEFORE loop so tick 0 has real data immediately
        psutil.cpu_percent(interval=None, percpu=True)
        net_iface, net_link_mbps, phys_nics = self._get_active_net_iface()
        prev_net_map = psutil.net_io_counters(pernic=True)
        prev_disk = psutil.disk_io_counters()
        prev_ts = time.perf_counter()

        # Prime process objects + IO counters
        prev_proc_io: dict[int, int] = {}
        proc_objs: dict[int, psutil.Process] = {}
        for p in psutil.process_iter(["pid", "name"]):
            pid = p.info["pid"]
            if pid == 0:
                continue
            proc_objs[pid] = p
            try:
                p.cpu_percent(interval=None)
                io = p.io_counters()
                prev_proc_io[pid] = io.read_bytes + io.write_bytes
            except Exception:
                pass

        self._start_ping_loop()

        # Slow-refresh caches
        partitions = self._get_partitions()
        tcp_conns, udp_conns = 0, 0
        tick_idx = 0
        last_proc_scan_ts = 0.0
        time.sleep(0.15)  # brief prime delta so first UI frame has non-zero real numbers

        try:
            while self._running:
                with self._lock:
                    interval_s = self._interval_ms / 1000.0
                    paused = self._paused or self._drag_paused

                if paused:
                    time.sleep(0.05)
                    continue

                t_start = time.perf_counter()
                dt = max(0.15, t_start - prev_ts)
                prev_ts = t_start

                snap = TelemetrySnapshot(
                    username=username,
                    hostname=hostname,
                    cpu_name=cpu_name,
                    cpu_short=cpu_short,
                    physical_cores=physical_cores,
                    logical_threads=logical_threads,
                    p_thread_flags=p_flags,
                    p_core_threads=len(p_tids),
                    e_core_threads=len(e_tids),
                    uptime_sec=max(0.0, time.time() - boot_time),
                )

                # --- 1. Native PDH collection ---
                scalars, arrays = pdh_col.collect()

                # --- 2. CPU per-thread & clocks ---
                per_t = psutil.cpu_percent(interval=None, percpu=True)
                if len(per_t) != logical_threads:
                    per_t = (per_t + [0.0] * logical_threads)[:logical_threads]
                snap.per_thread = per_t
                snap.cpu_total = sum(per_t) / max(1, len(per_t))
                snap.p_avg = sum(per_t[i] for i in p_tids) / max(1, len(p_tids)) if p_tids else snap.cpu_total
                snap.e_avg = sum(per_t[i] for i in e_tids) / max(1, len(e_tids)) if e_tids else snap.cpu_total

                if "cpu_perf_pct" in scalars and scalars["cpu_perf_pct"] > 5.0:
                    snap.cpu_ghz = base_ghz * (scalars["cpu_perf_pct"] / 100.0)
                else:
                    cf = psutil.cpu_freq()
                    snap.cpu_ghz = (cf.current / 1000.0) if cf else base_ghz

                snap.p_ghz = (
                    base_ghz * (scalars["p_perf_pct"] / 100.0)
                    if scalars.get("p_perf_pct", 0.0) > 5.0
                    else snap.cpu_ghz
                )
                snap.e_ghz = (
                    base_ghz * (scalars["e_perf_pct"] / 100.0)
                    if scalars.get("e_perf_pct", 0.0) > 5.0
                    else snap.cpu_ghz
                )

                snap.ctx_switches_k = scalars.get("ctx_switches", 0.0) / 1000.0
                snap.interrupts_k = scalars.get("interrupts", 0.0) / 1000.0

                # Thermal zones (HighPrecisionTemperature is in tenths of Kelvin)
                temps: list[float] = []
                for _, raw_k in arrays.get("thermal_hp", []):
                    c_val = (raw_k / 10.0) - 273.15
                    if 15.0 <= c_val <= 115.0:
                        temps.append(c_val)
                if temps:
                    snap.cpu_temp_c = max(temps)

                # --- 3. Win32 PerformanceInfo & RAM ---
                pinfo = get_performance_info()
                vm = psutil.virtual_memory()
                sw = psutil.swap_memory()
                gb = 1024.0 ** 3
                snap.proc_count = pinfo.process_count
                snap.thread_count = pinfo.thread_count
                snap.handle_count_k = pinfo.handle_count / 1000.0
                snap.ram_total_gb = vm.total / gb
                snap.ram_used_gb = vm.used / gb
                snap.ram_avail_gb = vm.available / gb
                snap.ram_pct = vm.percent
                standby_bytes = (
                    scalars.get("mem_standby_norm", 0.0)
                    + scalars.get("mem_standby_core", 0.0)
                    + scalars.get("mem_standby_res", 0.0)
                )
                snap.ram_standby_gb = standby_bytes / gb if standby_bytes > 0 else pinfo.system_cache_gb
                snap.ram_modified_gb = scalars.get("mem_modified", 0.0) / gb
                snap.ram_commit_gb = pinfo.commit_total_gb
                snap.ram_commit_limit_gb = pinfo.commit_limit_gb
                snap.swap_used_gb = sw.used / gb
                snap.swap_total_gb = sw.total / gb

                # --- 4. NVIDIA dGPU (NVML) ---
                if nvml_handle is not None:
                    snap.dgpu_available = True
                    snap.dgpu_name = dgpu_name
                    snap.dgpu_short = dgpu_short
                    try:
                        util = pynvml.nvmlDeviceGetUtilizationRates(nvml_handle)
                        snap.dgpu_util = float(util.gpu)
                        snap.dgpu_mem_ctrl = float(util.memory)
                    except Exception:
                        pass
                    try:
                        mem = pynvml.nvmlDeviceGetMemoryInfo(nvml_handle)
                        snap.dgpu_vram_used_gb = mem.used / gb
                        snap.dgpu_vram_total_gb = mem.total / gb
                    except Exception:
                        pass
                    try:
                        snap.dgpu_temp_c = float(
                            pynvml.nvmlDeviceGetTemperature(nvml_handle, pynvml.NVML_TEMPERATURE_GPU)
                        )
                    except Exception:
                        pass
                    try:
                        snap.dgpu_power_w = pynvml.nvmlDeviceGetPowerUsage(nvml_handle) / 1000.0
                    except Exception:
                        pass
                    try:
                        snap.dgpu_power_limit_w = pynvml.nvmlDeviceGetPowerManagementLimit(nvml_handle) / 1000.0
                    except Exception:
                        pass
                    try:
                        snap.dgpu_clock_mhz = int(
                            pynvml.nvmlDeviceGetClockInfo(nvml_handle, pynvml.NVML_CLOCK_GRAPHICS)
                        )
                        snap.dgpu_mem_clock_mhz = int(
                            pynvml.nvmlDeviceGetClockInfo(nvml_handle, pynvml.NVML_CLOCK_MEM)
                        )
                    except Exception:
                        pass
                    try:
                        enc, _ = pynvml.nvmlDeviceGetEncoderUtilization(nvml_handle)
                        dec, _ = pynvml.nvmlDeviceGetDecoderUtilization(nvml_handle)
                        snap.dgpu_enc_pct = int(enc)
                        snap.dgpu_dec_pct = int(dec)
                    except Exception:
                        pass
                    try:
                        snap.dgpu_fan_pct = int(pynvml.nvmlDeviceGetFanSpeed(nvml_handle))
                    except Exception:
                        snap.dgpu_fan_pct = None
                    try:
                        ps_val = pynvml.nvmlDeviceGetPerformanceState(nvml_handle)
                        snap.dgpu_pstate = f"P{ps_val}"
                    except Exception:
                        pass

                # --- 5. Per-PID GPU & iGPU from Windows PDH GPU Engine ---
                pid_gpu: dict[int, float] = {}
                luid_engine_totals: dict[str, dict[str, float]] = {}
                for inst, val in arrays.get("gpu_engine", []):
                    if val <= 0.01:
                        continue
                    m_pid = _PID_RE.search(inst)
                    if m_pid:
                        pid_num = int(m_pid.group(1))
                        pid_gpu[pid_num] = min(100.0, pid_gpu.get(pid_num, 0.0) + val)
                    m_luid = _LUID_RE.search(inst)
                    if m_luid:
                        luid = m_luid.group(1).lower()
                        eng = inst.rsplit("engtype_", 1)[-1] if "engtype_" in inst else "3D"
                        ed = luid_engine_totals.setdefault(luid, {})
                        ed[eng] = ed.get(eng, 0.0) + val

                if luid_engine_totals:
                    adapter_utils = sorted(
                        (min(100.0, max(ed.values())) for ed in luid_engine_totals.values()),
                        reverse=True,
                    )
                    if snap.dgpu_available:
                        # Pick the adapter load that best corresponds to secondary (iGPU)
                        if len(adapter_utils) >= 2:
                            # Choose the one farthest from dgpu_util
                            d0 = abs(adapter_utils[0] - snap.dgpu_util)
                            d1 = abs(adapter_utils[1] - snap.dgpu_util)
                            snap.igpu_util = adapter_utils[1] if d0 <= d1 else adapter_utils[0]
                        else:
                            snap.igpu_util = 0.0
                    else:
                        snap.igpu_util = adapter_utils[0]

                shared_vals = [v for _, v in arrays.get("gpu_shared", []) if v > 0]
                if shared_vals:
                    snap.igpu_shared_gb = min(shared_vals) / gb if len(shared_vals) > 1 else shared_vals[0] / gb

                # --- 6. Disk / NVMe ---
                cur_disk = psutil.disk_io_counters()
                if "disk_read_bps" in scalars:
                    snap.disk_read_bps = max(0.0, scalars.get("disk_read_bps", 0.0))
                    snap.disk_write_bps = max(0.0, scalars.get("disk_write_bps", 0.0))
                elif cur_disk and prev_disk:
                    snap.disk_read_bps = max(0.0, (cur_disk.read_bytes - prev_disk.read_bytes) / dt)
                    snap.disk_write_bps = max(0.0, (cur_disk.write_bytes - prev_disk.write_bytes) / dt)
                prev_disk = cur_disk

                snap.disk_active_pct = min(100.0, max(0.0, scalars.get("disk_time_pct", 0.0)))
                snap.disk_latency_ms = max(0.0, scalars.get("disk_latency_s", 0.0) * 1000.0)
                snap.disk_read_iops = int(max(0.0, scalars.get("disk_read_iops", 0.0)))
                snap.disk_write_iops = int(max(0.0, scalars.get("disk_write_iops", 0.0)))

                # --- 7. Network (sum physical NICs only to avoid VPN/TUN double counting) ---
                cur_net_map = psutil.net_io_counters(pernic=True)
                if cur_net_map:
                    target_nics = [n for n in phys_nics if n in cur_net_map] or list(cur_net_map.keys())
                    dn_delta = 0.0
                    up_delta = 0.0
                    rx_tot = 0.0
                    tx_tot = 0.0
                    for nic in target_nics:
                        c_io = cur_net_map[nic]
                        rx_tot += c_io.bytes_recv
                        tx_tot += c_io.bytes_sent
                        p_io = prev_net_map.get(nic)
                        if p_io is not None:
                            dn_delta += max(0, c_io.bytes_recv - p_io.bytes_recv)
                            up_delta += max(0, c_io.bytes_sent - p_io.bytes_sent)
                    snap.net_down_bps = dn_delta / dt
                    snap.net_up_bps = up_delta / dt
                    snap.net_rx_total_gb = rx_tot / gb
                    snap.net_tx_total_gb = tx_tot / gb
                prev_net_map = cur_net_map

                # Refresh slow-changing data every ~5 ticks
                if tick_idx % 5 == 0:
                    partitions = self._get_partitions()
                    net_iface, net_link_mbps, phys_nics = self._get_active_net_iface()
                    try:
                        conns = psutil.net_connections(kind="inet")
                        tcp_conns = sum(1 for c in conns if c.type == socket.SOCK_STREAM)
                        udp_conns = sum(1 for c in conns if c.type == socket.SOCK_DGRAM)
                    except Exception:
                        pass

                snap.partitions = partitions
                snap.net_iface = net_iface
                snap.net_link_mbps = net_link_mbps
                snap.net_ping_ms = self._ping_ms
                snap.net_tcp_conns = tcp_conns
                snap.net_udp_conns = udp_conns

                # --- 8. Battery ---
                snap.battery = get_battery_state()

                # --- 9. Top Processes (fast cached psutil.Process scan, ~1s min cadence) ---
                now_mono = time.perf_counter()
                if tick_idx == 0 or (now_mono - last_proc_scan_ts) >= 0.9:
                    proc_dt = max(0.2, now_mono - last_proc_scan_ts) if last_proc_scan_ts > 0 else dt
                    last_proc_scan_ts = now_mono
                    alive_pids: set[int] = set()
                    procs_out: list[ProcessMetric] = []
                    for p in psutil.process_iter(["pid", "name"]):
                        pid = p.info["pid"]
                        if pid == 0:
                            continue
                        alive_pids.add(pid)
                        cached = proc_objs.get(pid)
                        if cached is None:
                            proc_objs[pid] = p
                            cached = p
                            try:
                                cached.cpu_percent(interval=None)
                            except Exception:
                                continue
                            continue
                        try:
                            with cached.oneshot():
                                cpu_raw = cached.cpu_percent(interval=None)
                                cpu_norm = min(100.0, cpu_raw / max(1, logical_threads))
                                mem_gb = cached.memory_info().rss / gb
                                disk_mbps = 0.0
                                try:
                                    io = cached.io_counters()
                                    tot_io = io.read_bytes + io.write_bytes
                                    prev_io = prev_proc_io.get(pid)
                                    prev_proc_io[pid] = tot_io
                                    if prev_io is not None and tot_io >= prev_io:
                                        disk_mbps = (tot_io - prev_io) / proc_dt / (1024.0 * 1024.0)
                                except Exception:
                                    pass
                                gpu_p = pid_gpu.get(pid, 0.0)
                                name = p.info["name"] or f"pid:{pid}"
                                if cpu_norm >= 0.05 or mem_gb >= 0.04 or gpu_p >= 0.5 or disk_mbps >= 0.1:
                                    procs_out.append(
                                        ProcessMetric(
                                            pid=pid,
                                            name=name,
                                            cpu_pct=cpu_norm,
                                            mem_gb=mem_gb,
                                            gpu_pct=gpu_p,
                                            disk_mbps=disk_mbps,
                                        )
                                    )
                        except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                            continue

                    # Prune dead PIDs
                    for dead in list(proc_objs.keys()):
                        if dead not in alive_pids:
                            proc_objs.pop(dead, None)
                            prev_proc_io.pop(dead, None)

                    self._last_procs = procs_out
                snap.processes = getattr(self, "_last_procs", [])

                # --- 10. Push history buffers (pre-fill baseline on tick 0 so charts start smooth) ---
                gpu_val = snap.dgpu_util if snap.dgpu_available else snap.igpu_util
                if tick_idx == 0:
                    self._hist_cpu = deque([snap.cpu_total] * HISTORY_LEN, maxlen=HISTORY_LEN)
                    self._hist_gpu = deque([gpu_val] * HISTORY_LEN, maxlen=HISTORY_LEN)
                    self._hist_ram = deque([snap.ram_pct] * HISTORY_LEN, maxlen=HISTORY_LEN)
                    self._hist_net_dn = deque([snap.net_down_bps / 1024.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
                    self._hist_net_up = deque([snap.net_up_bps / 1024.0] * HISTORY_LEN, maxlen=HISTORY_LEN)
                    if snap.cpu_temp_c is not None:
                        self._hist_cpu_temp = deque([snap.cpu_temp_c] * HISTORY_LEN, maxlen=HISTORY_LEN)
                    if snap.dgpu_temp_c is not None:
                        self._hist_gpu_temp = deque([snap.dgpu_temp_c] * HISTORY_LEN, maxlen=HISTORY_LEN)
                else:
                    self._hist_cpu.append(snap.cpu_total)
                    self._hist_gpu.append(gpu_val)
                    self._hist_ram.append(snap.ram_pct)
                    self._hist_net_dn.append(snap.net_down_bps / 1024.0)  # KB/s
                    self._hist_net_up.append(snap.net_up_bps / 1024.0)
                    if snap.cpu_temp_c is not None:
                        self._hist_cpu_temp.append(snap.cpu_temp_c)
                    if snap.dgpu_temp_c is not None:
                        self._hist_gpu_temp.append(snap.dgpu_temp_c)

                snap.hist_cpu = list(self._hist_cpu)
                snap.hist_gpu = list(self._hist_gpu)
                snap.hist_ram = list(self._hist_ram)
                snap.hist_net_dn = list(self._hist_net_dn)
                snap.hist_net_up = list(self._hist_net_up)
                snap.hist_cpu_temp = list(self._hist_cpu_temp)
                snap.hist_gpu_temp = list(self._hist_gpu_temp)

                self.snapshot_ready.emit(snap)
                tick_idx += 1

                elapsed = time.perf_counter() - t_start
                sleep_left = max(0.05, interval_s - elapsed)
                # Sleep in short slices so stop()/interval changes respond immediately
                slept = 0.0
                while slept < sleep_left and self._running:
                    chunk = min(0.08, sleep_left - slept)
                    time.sleep(chunk)
                    slept += chunk
        finally:
            pdh_col.close()
            if nvml_handle is not None and _HAS_NVML:
                try:
                    pynvml.nvmlShutdown()
                except Exception:
                    pass
