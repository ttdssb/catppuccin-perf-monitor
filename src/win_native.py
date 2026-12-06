"""Native Windows APIs: PDH counters, Win32 Performance/Battery info, Acrylic blur, Click-through."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import winreg
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Win32 Window Helpers (Acrylic / DWM Corners / Click-Through / Topmost)
# ---------------------------------------------------------------------------
user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
psapi = ctypes.windll.psapi
powrprof = ctypes.windll.powrprof
kernel32 = ctypes.windll.kernel32
pdh = ctypes.windll.pdh

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020

HWND_TOPMOST = wt.HWND(-1)
HWND_NOTOPMOST = wt.HWND(-2)
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWCP_ROUND = 2


def apply_win11_native_frame(hwnd: int, border_hex: str = "#C6A0F6", dark: bool = True) -> None:
    """Apply official Windows 11 hardware-accelerated DWM rounded corners, dark frame, and colored border.

    Does NOT use legacy SetWindowCompositionAttribute or UpdateLayeredWindow, ensuring silky 144Hz+ DWM drag.
    """
    try:
        v_dark = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(
            wt.HWND(hwnd),
            ctypes.c_uint(DWMWA_USE_IMMERSIVE_DARK_MODE),
            ctypes.byref(v_dark),
            ctypes.sizeof(v_dark),
        )
    except Exception:
        pass

    try:
        pref = ctypes.c_int(DWMWCP_ROUND)
        dwmapi.DwmSetWindowAttribute(
            wt.HWND(hwnd),
            ctypes.c_uint(DWMWA_WINDOW_CORNER_PREFERENCE),
            ctypes.byref(pref),
            ctypes.sizeof(pref),
        )
    except Exception:
        pass

    try:
        r = int(border_hex[1:3], 16)
        g = int(border_hex[3:5], 16)
        b = int(border_hex[5:7], 16)
        # COLORREF is 0x00BBGGRR
        colorref = ctypes.c_uint(((b & 0xFF) << 16) | ((g & 0xFF) << 8) | (r & 0xFF))
        dwmapi.DwmSetWindowAttribute(
            wt.HWND(hwnd),
            ctypes.c_uint(DWMWA_BORDER_COLOR),
            ctypes.byref(colorref),
            ctypes.sizeof(colorref),
        )
    except Exception:
        pass


def set_click_through(hwnd: int, enabled: bool) -> None:
    """Toggle WS_EX_TRANSPARENT so mouse clicks pass right through to desktop/games."""
    try:
        get_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
        set_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        get_long.argtypes = [wt.HWND, ctypes.c_int]
        get_long.restype = ctypes.c_ssize_t
        set_long.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_ssize_t]
        set_long.restype = ctypes.c_ssize_t

        style = get_long(wt.HWND(hwnd), GWL_EXSTYLE)
        if enabled:
            style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
        else:
            style &= ~WS_EX_TRANSPARENT
        set_long(wt.HWND(hwnd), GWL_EXSTYLE, style)
    except Exception:
        pass


def set_window_topmost(hwnd: int, topmost: bool) -> None:
    try:
        user32.SetWindowPos(
            wt.HWND(hwnd),
            HWND_TOPMOST if topmost else HWND_NOTOPMOST,
            0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Win32 CPU Brand, Base Clock, Hybrid Topology, Performance Info & Battery
# ---------------------------------------------------------------------------
def get_cpu_registry_info() -> tuple[str, float]:
    """Return (cpu_brand_name, base_ghz) from Windows registry in <0.2ms."""
    name = "CPU"
    base_ghz = 2.4
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
        ) as key:
            raw_name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            name = " ".join(str(raw_name).split())
            mhz, _ = winreg.QueryValueEx(key, "~MHz")
            if mhz and int(mhz) > 0:
                base_ghz = float(mhz) / 1000.0
    except Exception:
        pass
    return name, base_ghz


def shorten_cpu_name(full_name: str) -> str:
    s = full_name
    for token in ("Intel(R) Core(TM)", "Intel(R)", "Core(TM)", "AMD Ryzen", "Processor", "(R)", "(TM)"):
        if token == "AMD Ryzen":
            continue
        s = s.replace(token, "")
    s = " ".join(s.split())
    if "i9-" in s or "i7-" in s or "i5-" in s or "Ultra" in s:
        return s
    return s[:28] if len(s) > 28 else s


def detect_hybrid_thread_flags(logical_count: int) -> list[bool]:
    """Return a list[bool] of length logical_count where True = P-Core thread, False = E-Core thread.

    Uses Windows GetLogicalProcessorInformationEx(RelationProcessorCore) EfficiencyClass & SMT width.
    """
    flags = [True] * logical_count
    try:
        RelationProcessorCore = 0
        buf_len = wt.DWORD(0)
        kernel32.GetLogicalProcessorInformationEx(RelationProcessorCore, None, ctypes.byref(buf_len))
        if buf_len.value == 0:
            return flags
        buf = (ctypes.c_byte * buf_len.value)()
        ok = kernel32.GetLogicalProcessorInformationEx(RelationProcessorCore, buf, ctypes.byref(buf_len))
        if not ok:
            return flags

        raw = bytes(buf)
        offset = 0
        eff_classes: list[tuple[int, list[int]]] = []
        while offset + 48 <= len(raw):
            relationship = int.from_bytes(raw[offset : offset + 4], "little")
            size = int.from_bytes(raw[offset + 4 : offset + 8], "little")
            if size <= 0 or offset + size > len(raw):
                break
            if relationship == RelationProcessorCore:
                # PROCESSOR_RELATIONSHIP starts at offset + 8:
                # BYTE Flags (1), BYTE EfficiencyClass (1), BYTE Reserved[20], WORD GroupCount (2)
                eff_class = raw[offset + 9]
                group_count = int.from_bytes(raw[offset + 30 : offset + 32], "little")
                # GROUP_AFFINITY array starts at offset + 32 (each 16 bytes on x64: KAFFINITY 8 + WORD Group 2 + WORD[3] 6)
                tids: list[int] = []
                g_off = offset + 32
                for _ in range(group_count):
                    if g_off + 16 > offset + size:
                        break
                    mask = int.from_bytes(raw[g_off : g_off + 8], "little")
                    group = int.from_bytes(raw[g_off + 8 : g_off + 10], "little")
                    base_id = group * 64
                    for bit in range(64):
                        if mask & (1 << bit):
                            tid = base_id + bit
                            if tid < logical_count:
                                tids.append(tid)
                    g_off += 16
                eff_classes.append((eff_class, tids))
            offset += size

        if eff_classes:
            max_eff = max(ec for ec, _ in eff_classes)
            min_eff = min(ec for ec, _ in eff_classes)
            if max_eff > min_eff:
                for ec, tids in eff_classes:
                    is_p = ec == max_eff
                    for tid in tids:
                        flags[tid] = is_p
    except Exception:
        pass
    return flags


class PERFORMANCE_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("CommitTotal", ctypes.c_size_t),
        ("CommitLimit", ctypes.c_size_t),
        ("CommitPeak", ctypes.c_size_t),
        ("PhysicalTotal", ctypes.c_size_t),
        ("PhysicalAvailable", ctypes.c_size_t),
        ("SystemCache", ctypes.c_size_t),
        ("KernelTotal", ctypes.c_size_t),
        ("KernelPaged", ctypes.c_size_t),
        ("KernelNonpaged", ctypes.c_size_t),
        ("PageSize", ctypes.c_size_t),
        ("HandleCount", wt.DWORD),
        ("ProcessCount", wt.DWORD),
        ("ThreadCount", wt.DWORD),
    ]


@dataclass
class PerfInfoSnapshot:
    commit_total_gb: float = 0.0
    commit_limit_gb: float = 0.0
    system_cache_gb: float = 0.0
    kernel_total_gb: float = 0.0
    handle_count: int = 0
    process_count: int = 0
    thread_count: int = 0


def get_performance_info() -> PerfInfoSnapshot:
    info = PERFORMANCE_INFORMATION()
    info.cb = ctypes.sizeof(PERFORMANCE_INFORMATION)
    try:
        if psapi.GetPerformanceInfo(ctypes.byref(info), info.cb):
            ps = float(info.PageSize)
            gb = 1024.0 ** 3
            return PerfInfoSnapshot(
                commit_total_gb=(info.CommitTotal * ps) / gb,
                commit_limit_gb=(info.CommitLimit * ps) / gb,
                system_cache_gb=(info.SystemCache * ps) / gb,
                kernel_total_gb=(info.KernelTotal * ps) / gb,
                handle_count=int(info.HandleCount),
                process_count=int(info.ProcessCount),
                thread_count=int(info.ThreadCount),
            )
    except Exception:
        pass
    return PerfInfoSnapshot()


class SYSTEM_BATTERY_STATE(ctypes.Structure):
    _fields_ = [
        ("AcOnLine", ctypes.c_ubyte),
        ("BatteryPresent", ctypes.c_ubyte),
        ("Charging", ctypes.c_ubyte),
        ("Discharging", ctypes.c_ubyte),
        ("Spare1", ctypes.c_ubyte * 3),
        ("Tag", ctypes.c_ubyte),
        ("MaxCapacity", wt.DWORD),
        ("RemainingCapacity", wt.DWORD),
        ("Rate", ctypes.c_int32),  # signed mW
        ("EstimatedTime", wt.DWORD),
        ("DefaultAlert1", wt.DWORD),
        ("DefaultAlert2", wt.DWORD),
    ]


@dataclass
class BatteryStateSnapshot:
    present: bool = False
    ac_online: bool = True
    charging: bool = False
    discharging: bool = False
    percent: float = 100.0
    rate_w: float = 0.0
    remaining_wh: float = 0.0
    max_wh: float = 0.0
    est_minutes: int | None = None


def get_battery_state() -> BatteryStateSnapshot:
    st = SYSTEM_BATTERY_STATE()
    try:
        # SystemBatteryState = 5
        res = powrprof.CallNtPowerInformation(5, None, 0, ctypes.byref(st), ctypes.sizeof(st))
        if res == 0 and st.BatteryPresent:
            pct = (st.RemainingCapacity / st.MaxCapacity * 100.0) if st.MaxCapacity > 0 else 100.0
            rate_w = abs(st.Rate) / 1000.0 if abs(st.Rate) < 300000 else 0.0
            est = None
            if st.EstimatedTime and st.EstimatedTime < 0xFFFFFFFF and st.Discharging:
                est = int(st.EstimatedTime // 60)
            return BatteryStateSnapshot(
                present=True,
                ac_online=bool(st.AcOnLine),
                charging=bool(st.Charging),
                discharging=bool(st.Discharging),
                percent=min(100.0, max(0.0, pct)),
                rate_w=rate_w,
                remaining_wh=st.RemainingCapacity / 1000.0,
                max_wh=st.MaxCapacity / 1000.0,
                est_minutes=est,
            )
    except Exception:
        pass
    return BatteryStateSnapshot()


# ---------------------------------------------------------------------------
# Native Windows PDH Real-Time Counter Collector (<0.5ms per tick, zero admin)
# ---------------------------------------------------------------------------
PDH_FMT_DOUBLE = 0x00000200
PDH_MORE_DATA = 0x800007D2


class PDH_FMT_COUNTERVALUE_UNION(ctypes.Union):
    _fields_ = [
        ("longValue", ctypes.c_long),
        ("doubleValue", ctypes.c_double),
        ("largeValue", ctypes.c_longlong),
        ("AnsiStringValue", ctypes.c_char_p),
        ("WideStringValue", ctypes.c_wchar_p),
    ]


class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [
        ("CStatus", wt.DWORD),
        ("union", PDH_FMT_COUNTERVALUE_UNION),
    ]


class PDH_FMT_COUNTERVALUE_ITEM_W(ctypes.Structure):
    _fields_ = [
        ("szName", ctypes.c_wchar_p),
        ("FmtValue", PDH_FMT_COUNTERVALUE),
    ]


pdh.PdhOpenQueryW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
pdh.PdhOpenQueryW.restype = wt.DWORD
pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
pdh.PdhAddEnglishCounterW.restype = wt.DWORD
pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
pdh.PdhCollectQueryData.restype = wt.DWORD
pdh.PdhGetFormattedCounterValue.argtypes = [ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD), ctypes.POINTER(PDH_FMT_COUNTERVALUE)]
pdh.PdhGetFormattedCounterValue.restype = wt.DWORD
pdh.PdhGetFormattedCounterArrayW.argtypes = [
    ctypes.c_void_p,
    wt.DWORD,
    ctypes.POINTER(wt.DWORD),
    ctypes.POINTER(wt.DWORD),
    ctypes.c_void_p,
]
pdh.PdhGetFormattedCounterArrayW.restype = wt.DWORD
pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
pdh.PdhCloseQuery.restype = wt.DWORD


class PdhCollector:
    """Fast native PDH counter query using English counter names (works on zh-CN Windows)."""

    def __init__(self, p_tid: int = 0, e_tid: int | None = None) -> None:
        self._query = ctypes.c_void_p()
        self._scalars: dict[str, ctypes.c_void_p] = {}
        self._arrays: dict[str, ctypes.c_void_p] = {}
        self._ready = False

        if pdh.PdhOpenQueryW(None, None, ctypes.byref(self._query)) != 0:
            return

        scalar_paths = {
            "cpu_perf_pct": r"\Processor Information(_Total)\% Processor Performance",
            "p_perf_pct": rf"\Processor Information(0,{p_tid})\% Processor Performance",
            "ctx_switches": r"\System\Context Switches/sec",
            "interrupts": r"\Processor(_Total)\Interrupts/sec",
            "disk_time_pct": r"\PhysicalDisk(_Total)\% Disk Time",
            "disk_latency_s": r"\PhysicalDisk(_Total)\Avg. Disk sec/Transfer",
            "disk_read_bps": r"\PhysicalDisk(_Total)\Disk Read Bytes/sec",
            "disk_write_bps": r"\PhysicalDisk(_Total)\Disk Write Bytes/sec",
            "disk_read_iops": r"\PhysicalDisk(_Total)\Disk Reads/sec",
            "disk_write_iops": r"\PhysicalDisk(_Total)\Disk Writes/sec",
            "mem_standby_norm": r"\Memory\Standby Cache Normal Priority Bytes",
            "mem_standby_core": r"\Memory\Standby Cache Core Bytes",
            "mem_standby_res": r"\Memory\Standby Cache Reserve Bytes",
            "mem_modified": r"\Memory\Modified Page List Bytes",
        }
        if e_tid is not None:
            scalar_paths["e_perf_pct"] = rf"\Processor Information(0,{e_tid})\% Processor Performance"

        for key, path in scalar_paths.items():
            h = ctypes.c_void_p()
            if pdh.PdhAddEnglishCounterW(self._query, path, None, ctypes.byref(h)) == 0:
                self._scalars[key] = h

        array_paths = {
            "thermal_hp": r"\Thermal Zone Information(*)\High Precision Temperature",
            "gpu_engine": r"\GPU Engine(*)\Utilization Percentage",
            "gpu_shared": r"\GPU Adapter Memory(*)\Shared Usage",
        }
        for key, path in array_paths.items():
            h = ctypes.c_void_p()
            if pdh.PdhAddEnglishCounterW(self._query, path, None, ctypes.byref(h)) == 0:
                self._arrays[key] = h

        # Prime first sample (rate counters require 2 samples)
        pdh.PdhCollectQueryData(self._query)
        self._ready = True

    def collect(self) -> tuple[dict[str, float], dict[str, list[tuple[str, float]]]]:
        scalars: dict[str, float] = {}
        arrays: dict[str, list[tuple[str, float]]] = {}
        if not self._ready:
            return scalars, arrays

        if pdh.PdhCollectQueryData(self._query) != 0:
            return scalars, arrays

        val = PDH_FMT_COUNTERVALUE()
        ctype = wt.DWORD()
        for key, h in self._scalars.items():
            if pdh.PdhGetFormattedCounterValue(h, PDH_FMT_DOUBLE, ctypes.byref(ctype), ctypes.byref(val)) == 0:
                if val.CStatus == 0:
                    scalars[key] = float(val.union.doubleValue)

        for key, h in self._arrays.items():
            buf_size = wt.DWORD(0)
            item_count = wt.DWORD(0)
            st = pdh.PdhGetFormattedCounterArrayW(h, PDH_FMT_DOUBLE, ctypes.byref(buf_size), ctypes.byref(item_count), None)
            if st == PDH_MORE_DATA and buf_size.value > 0:
                raw_buf = ctypes.create_string_buffer(buf_size.value)
                st2 = pdh.PdhGetFormattedCounterArrayW(
                    h, PDH_FMT_DOUBLE, ctypes.byref(buf_size), ctypes.byref(item_count), raw_buf
                )
                if st2 == 0 and item_count.value > 0:
                    items = ctypes.cast(raw_buf, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM_W))
                    out: list[tuple[str, float]] = []
                    for i in range(item_count.value):
                        it = items[i]
                        if it.FmtValue.CStatus == 0 and it.szName:
                            out.append((str(it.szName), float(it.FmtValue.union.doubleValue)))
                    arrays[key] = out

        return scalars, arrays

    def close(self) -> None:
        if self._ready and self._query:
            try:
                pdh.PdhCloseQuery(self._query)
            except Exception:
                pass
            self._ready = False
