"""Mode B: Orbital Pixel-CRT Console (retro terminal-style hardware monitor)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import i18n as I
from . import theme as T
from .telemetry import TelemetrySnapshot
from .widgets import (
    HybridThreadGridWidget,
    PixelBlockChartWidget,
    ProcessTableWidget,
    ScanlineOverlayWidget,
    StackedBarWidget,
    make_chip_button,
    set_chip_button_active,
)


class OrbitalModeWidget(QWidget):
    """Mode B: Retro pixel-CRT space station terminal dashboard with reactive ASCII cat."""

    sort_changed = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._crt_on = True
        self._last_thermal_state: str | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 10)
        root.setSpacing(8)

        # --- Retro Space Station Status Header ---
        hdr_frame = QFrame()
        hdr_frame.setStyleSheet(
            f"QFrame {{ background:{T.rgba_str(T.CRUST, 0.78)}; "
            f"border:1px solid {T.rgba_str(T.BLUE, 0.45)}; border-radius:6px; }}"
        )
        hl = QHBoxLayout(hdr_frame)
        hl.setContentsMargins(10, 6, 10, 6)
        hl.setSpacing(10)

        self._cat_lbl = QLabel(" /\\_/\\\n( o.o )")
        self._cat_lbl.setStyleSheet(
            f"color:{T.PINK}; font-weight:700; font-size:11.5px; border:none; background:transparent;"
        )
        hl.addWidget(self._cat_lbl)

        meta_col = QVBoxLayout()
        meta_col.setSpacing(2)
        self._host_lbl = QLabel("USER@HOST · ORBITAL MONITOR")
        self._host_lbl.setStyleSheet(
            f"color:{T.TEXT}; font-weight:700; font-size:12.5px; border:none; background:transparent;"
        )
        self._sub_lbl = QLabel("UP --:--:-- · PROCS -- · THREADS -- · HANDLES --k · BAT --%")
        self._sub_lbl.setStyleSheet(
            f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;"
        )
        meta_col.addWidget(self._host_lbl)
        meta_col.addWidget(self._sub_lbl)
        hl.addLayout(meta_col, 1)

        self._crt_btn = make_chip_button(I.tr("orb.crt_on"), active=True)
        self._crt_btn.clicked.connect(self._toggle_crt)
        hl.addWidget(self._crt_btn)

        self._thermal_badge = QLabel("THERMAL OK")
        self._thermal_badge.setStyleSheet(
            f"color:{T.GREEN}; background:{T.rgba_str(T.GREEN, 0.16)}; "
            f"border:1px solid {T.rgba_str(T.GREEN, 0.45)}; border-radius:5px; "
            f"padding:3px 8px; font-weight:700; font-size:11px;"
        )
        hl.addWidget(self._thermal_badge)
        root.addWidget(hdr_frame)

        # --- Top Row: CPU (7) + Dual GPU (5) ---
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        # CPU Box
        cpu_box = self._make_pixel_box(T.PINK)
        cbl = QVBoxLayout(cpu_box)
        cbl.setContentsMargins(10, 8, 10, 8)
        cbl.setSpacing(6)

        self._cpu_hdr = QLabel("CPU · --% · --°C")
        self._cpu_hdr.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:12px; border:none; background:transparent;")
        cbl.addWidget(self._cpu_hdr)

        cpu_split = QHBoxLayout()
        cpu_split.setSpacing(10)

        left_c = QVBoxLayout()
        left_c.setSpacing(4)
        self._cpu_blocks = PixelBlockChartWidget(height=78, bars=24)
        left_c.addWidget(self._cpu_blocks)
        self._cpu_meta = QLabel("P:--G E:--G · CTX --k · IRQ --k/s")
        self._cpu_meta.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        left_c.addWidget(self._cpu_meta)
        cpu_split.addLayout(left_c, 6)

        right_c = QVBoxLayout()
        right_c.setSpacing(4)
        self._p_lbl = QLabel("8P-Core (T0-T15)  avg --%")
        self._p_lbl.setStyleSheet(f"color:{T.PINK}; font-size:11px; border:none; background:transparent;")
        self._p_grid = HybridThreadGridWidget(rows=1, cols=8, height=28)
        self._e_lbl = QLabel("16E-Core (T16-T31) avg --%")
        self._e_lbl.setStyleSheet(f"color:{T.BLUE}; font-size:11px; border:none; background:transparent;")
        self._e_grid = HybridThreadGridWidget(rows=1, cols=8, height=28)
        right_c.addWidget(self._p_lbl)
        right_c.addWidget(self._p_grid)
        right_c.addWidget(self._e_lbl)
        right_c.addWidget(self._e_grid)
        cpu_split.addLayout(right_c, 5)

        cbl.addLayout(cpu_split)
        top_row.addWidget(cpu_box, 7)

        # GPU Box
        gpu_box = self._make_pixel_box(T.MAUVE)
        gbl = QVBoxLayout(gpu_box)
        gbl.setContentsMargins(10, 8, 10, 8)
        gbl.setSpacing(5)

        self._gpu_hdr = QLabel("GPU · --% · --°C")
        self._gpu_hdr.setStyleSheet(f"color:{T.MAUVE}; font-weight:700; font-size:12px; border:none; background:transparent;")
        gbl.addWidget(self._gpu_hdr)

        self._gpu_core_lbl = QLabel("Core --% · Power --W · P0")
        self._gpu_core_lbl.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
        self._gpu_bar = StackedBarWidget(height=7, radius=2.0)
        gbl.addWidget(self._gpu_core_lbl)
        gbl.addWidget(self._gpu_bar)

        self._vram_lbl = QLabel("VRAM -- / -- GB")
        self._vram_lbl.setStyleSheet(f"color:{T.PINK}; font-size:11px; border:none; background:transparent;")
        self._vram_bar = StackedBarWidget(height=7, radius=2.0)
        gbl.addWidget(self._vram_lbl)
        gbl.addWidget(self._vram_bar)

        g_kv = QGridLayout()
        g_kv.setHorizontalSpacing(8)
        g_kv.setVerticalSpacing(2)
        self._g_clk = QLabel("Clk --/--M")
        self._g_enc = QLabel("Enc/Dec --/--%")
        self._g_mctrl = QLabel("MemCtrl --%")
        self._g_igpu = QLabel("iGPU --%")
        for idx, (lbl, col) in enumerate((
            (self._g_clk, T.TEXT),
            (self._g_enc, T.TEAL),
            (self._g_mctrl, T.LAVENDER),
            (self._g_igpu, T.YELLOW),
        )):
            lbl.setStyleSheet(f"color:{col}; font-size:11px; border:none; background:transparent;")
            g_kv.addWidget(lbl, idx // 2, idx % 2)
        gbl.addLayout(g_kv)
        top_row.addWidget(gpu_box, 5)
        root.addLayout(top_row)

        # --- Bottom Row: MEM+IO (5) + Processes (7) ---
        bot_row = QHBoxLayout()
        bot_row.setSpacing(8)

        left_col = QVBoxLayout()
        left_col.setSpacing(8)

        # MEM Box
        mem_box = self._make_pixel_box(T.TEAL)
        mbl = QVBoxLayout(mem_box)
        mbl.setContentsMargins(10, 8, 10, 8)
        mbl.setSpacing(5)
        self._mem_hdr = QLabel("MEM · -- / -- GB (--%)")
        self._mem_hdr.setStyleSheet(f"color:{T.TEAL}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._mem_bar = StackedBarWidget(height=9, radius=2.0)
        self._mem_sub = QLabel("Standby --G · Commit --G · Swap --G")
        self._mem_sub.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        mbl.addWidget(self._mem_hdr)
        mbl.addWidget(self._mem_bar)
        mbl.addWidget(self._mem_sub)
        left_col.addWidget(mem_box)

        # Disk & Net Box
        io_box = self._make_pixel_box(T.BLUE)
        ibl = QVBoxLayout(io_box)
        ibl.setContentsMargins(10, 8, 10, 8)
        ibl.setSpacing(4)
        self._io_ssd = QLabel("SSD --% · R:-- W:-- · --ms")
        self._io_ssd.setStyleSheet(f"color:{T.YELLOW}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
        self._io_ssd2 = QLabel("IOPS --/-- · C:--% D:--%")
        self._io_ssd2.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{T.rgba_str(T.SURFACE2, 0.45)}; border:none;")

        self._io_net = QLabel("NET ↓-- ↑-- · --ms")
        self._io_net.setStyleSheet(f"color:{T.BLUE}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
        self._io_net2 = QLabel("RX --G · TX --G · TCP --")
        self._io_net2.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        for w in (self._io_ssd, self._io_ssd2, sep, self._io_net, self._io_net2):
            ibl.addWidget(w)
        left_col.addWidget(io_box)
        bot_row.addLayout(left_col, 5)

        # Process Box
        proc_box = self._make_pixel_box(T.GREEN)
        pbl = QVBoxLayout(proc_box)
        pbl.setContentsMargins(10, 8, 10, 8)
        self._proc_table = ProcessTableWidget(max_rows=6, show_pid=True)
        self._proc_table.set_title("PROCESSES")
        self._proc_table.sort_changed.connect(self.sort_changed.emit)
        pbl.addWidget(self._proc_table)
        bot_row.addWidget(proc_box, 7)

        root.addLayout(bot_row)

        # CRT Scanline overlay on top of entire Mode B widget
        self._scanlines = ScanlineOverlayWidget(self)
        self._scanlines.set_scanlines_enabled(True)
        self._scanlines.raise_()

    @staticmethod
    def _make_pixel_box(accent_hex: str) -> QFrame:
        box = QFrame()
        box.setObjectName("OrbitalPixelBox")
        box.setStyleSheet(
            f"QFrame#OrbitalPixelBox {{ background:{T.rgba_str(T.MANTLE, 0.80)}; "
            f"border:1px solid {T.rgba_str(accent_hex, 0.44)}; border-radius:5px; }}"
        )
        return box

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._scanlines.setGeometry(self.rect())
        self._scanlines.raise_()

    def retranslate_ui(self) -> None:
        self._crt_btn.setText(I.tr("orb.crt_on") if self._crt_on else I.tr("orb.crt_off"))
        self._proc_table.retranslate_ui()

    def _toggle_crt(self) -> None:
        self._crt_on = not self._crt_on
        self._scanlines.set_scanlines_enabled(self._crt_on)
        self._crt_btn.setText(I.tr("orb.crt_on") if self._crt_on else I.tr("orb.crt_off"))
        set_chip_button_active(self._crt_btn, self._crt_on)

    def set_sort_by(self, key: str) -> None:
        self._proc_table.set_sort_by(key)

    def update_snapshot(self, s: TelemetrySnapshot) -> None:
        c_t = s.cpu_temp_c
        g_t = s.dgpu_temp_c

        # Reactive ASCII Cat (only re-apply badge stylesheet when thermal state changes)
        if (c_t is not None and c_t >= 84) or (g_t is not None and g_t >= 80):
            t_state = "high"
        elif s.cpu_total >= 62 or (c_t is not None and c_t >= 70):
            t_state = "boost"
        else:
            t_state = "ok"

        if t_state != self._last_thermal_state:
            self._last_thermal_state = t_state
            if t_state == "high":
                self._cat_lbl.setText(" /\\_/\\\n( x_x )")
                self._thermal_badge.setText("HIGH THERMAL")
                self._thermal_badge.setStyleSheet(
                    f"color:{T.RED}; background:{T.rgba_str(T.RED, 0.18)}; "
                    f"border:1px solid {T.rgba_str(T.RED, 0.55)}; border-radius:5px; padding:3px 8px; font-weight:700; font-size:11px;"
                )
            elif t_state == "boost":
                self._cat_lbl.setText(" /\\_/\\\n( •̀_•́ )")
                self._thermal_badge.setText("BOOST ACTIVE")
                self._thermal_badge.setStyleSheet(
                    f"color:{T.YELLOW}; background:{T.rgba_str(T.YELLOW, 0.16)}; "
                    f"border:1px solid {T.rgba_str(T.YELLOW, 0.5)}; border-radius:5px; padding:3px 8px; font-weight:700; font-size:11px;"
                )
            else:
                self._cat_lbl.setText(" /\\_/\\\n( o.o )")
                self._thermal_badge.setText("THERMAL OK")
                self._thermal_badge.setStyleSheet(
                    f"color:{T.GREEN}; background:{T.rgba_str(T.GREEN, 0.16)}; "
                    f"border:1px solid {T.rgba_str(T.GREEN, 0.45)}; border-radius:5px; padding:3px 8px; font-weight:700; font-size:11px;"
                )

        self._host_lbl.setText(
            f"<span style='color:{T.PINK}'>{s.username.upper()}</span>"
            f"<span style='color:{T.OVERLAY0}'>@</span>"
            f"<span style='color:{T.BLUE}'>{s.hostname.upper()}</span>"
            f"  <span style='color:{T.MAUVE}'>· ORBITAL MONITOR</span>"
        )
        bat_s = f"BAT {s.battery.percent:.0f}% {'AC' if s.battery.ac_online else 'DC'}" if s.battery.present else "AC"
        if s.battery.present and s.battery.rate_w > 0.2:
            bat_s += f" ({s.battery.rate_w:.1f}W)"
        self._sub_lbl.setText(
            f"UP {T.format_uptime(s.uptime_sec)} · PROCS {s.proc_count} · THREADS {s.thread_count} · "
            f"HANDLES {s.handle_count_k:.1f}k · {bat_s}"
        )

        # CPU Panel
        c_temp_s = f"{c_t:.1f}°C" if c_t is not None else "--°C"
        self._cpu_hdr.setText(f"CPU · {s.cpu_short}  [{s.cpu_total:.0f}% · {c_temp_s}]")
        self._cpu_blocks.set_values(s.hist_cpu)
        if s.e_core_threads > 0:
            self._cpu_meta.setText(f"P:{s.p_ghz:.2f}G E:{s.e_ghz:.2f}G · CTX {s.ctx_switches_k:.0f}k · IRQ {s.interrupts_k:.0f}k/s")
        else:
            self._cpu_meta.setText(f"CLK {s.cpu_ghz:.2f}G · CTX {s.ctx_switches_k:.0f}k · IRQ {s.interrupts_k:.0f}k/s")

        p_vals = [s.per_thread[i] for i, f in enumerate(s.p_thread_flags) if f and i < len(s.per_thread)]
        e_vals = [s.per_thread[i] for i, f in enumerate(s.p_thread_flags) if (not f) and i < len(s.per_thread)]
        # Group into 8 clean bars each
        p_bars = self._bucket_avg(p_vals, 8) if p_vals else self._bucket_avg(s.per_thread, 8)
        e_bars = self._bucket_avg(e_vals, 8) if e_vals else [0.0] * 8
        self._p_lbl.setText(f"P-Cores ({len(p_vals)}T)  avg {s.p_avg:.0f}%")
        self._e_lbl.setText(f"E-Cores ({len(e_vals)}T)  avg {s.e_avg:.0f}%" if e_vals else "E-Cores (N/A)")
        self._p_grid.set_threads(p_bars, [True] * len(p_bars), [f"P-Core #{i}" for i in range(len(p_bars))])
        self._e_grid.set_threads(e_bars, [False] * len(e_bars), [f"E-Grp #{i}" for i in range(len(e_bars))])

        # GPU Panel
        g_temp_s = f"{g_t:.0f}°C" if g_t is not None else "--°C"
        pwr_s = f"{s.dgpu_power_w:.1f}W" if s.dgpu_power_w is not None else "--W"
        self._gpu_hdr.setText(f"GPU · {s.dgpu_short}  [{s.dgpu_util:.0f}% · {g_temp_s}]")
        self._gpu_core_lbl.setText(f"Core {s.dgpu_util:.0f}% · Power {pwr_s} · {s.dgpu_pstate or '--'}")
        self._gpu_bar.set_segments([(s.dgpu_util / 100.0, T.MAUVE)])
        v_frac = (s.dgpu_vram_used_gb / s.dgpu_vram_total_gb) if s.dgpu_vram_total_gb > 0 else 0.0
        self._vram_lbl.setText(f"VRAM {s.dgpu_vram_used_gb:.2f} / {s.dgpu_vram_total_gb:.1f} GB ({v_frac*100:.0f}%)")
        self._vram_bar.set_gradient(v_frac, T.MAUVE, T.PINK)
        self._g_clk.setText(f"Clk {s.dgpu_clock_mhz}/{s.dgpu_mem_clock_mhz}M")
        self._g_enc.setText(f"Enc/Dec {s.dgpu_enc_pct}%/{s.dgpu_dec_pct}%")
        self._g_mctrl.setText(f"MemCtrl {s.dgpu_mem_ctrl:.0f}%")
        self._g_igpu.setText(f"iGPU {s.igpu_util:.0f}% ({s.igpu_shared_gb:.1f}G)")

        # MEM Panel
        self._mem_hdr.setText(f"MEM · {s.ram_used_gb:.1f} / {s.ram_total_gb:.1f} GB ({s.ram_pct:.0f}%)")
        tot = max(0.1, s.ram_total_gb)
        uf = min(1.0, s.ram_used_gb / tot)
        sf = min(max(0.0, 1.0 - uf), s.ram_standby_gb / tot)
        mf = min(max(0.0, 1.0 - uf - sf), s.ram_modified_gb / tot)
        self._mem_bar.set_segments([(uf, T.TEAL), (sf, T.BLUE), (mf, T.MAUVE)])
        self._mem_sub.setText(
            f"Standby {s.ram_standby_gb:.1f}G · Commit {s.ram_commit_gb:.1f}/{s.ram_commit_limit_gb:.0f}G · Swap {s.swap_used_gb:.1f}G"
        )

        # Disk & Net Panel
        self._io_ssd.setText(
            f"SSD {s.disk_active_pct:.0f}% · R:{T.format_disk_rate(s.disk_read_bps)} W:{T.format_disk_rate(s.disk_write_bps)} · {s.disk_latency_ms:.1f}ms"
        )
        p_txt = " ".join(f"{p.mount}{p.percent:.0f}%" for p in s.partitions[:3])
        self._io_ssd2.setText(f"IOPS {s.disk_read_iops}/{s.disk_write_iops} · {p_txt}")

        ping_s = f"{s.net_ping_ms:.0f}ms" if s.net_ping_ms is not None else "--ms"
        self._io_net.setText(
            f"{s.net_iface[:8]} ↓{T.format_net_rate(s.net_down_bps)} ↑{T.format_net_rate(s.net_up_bps)} · {ping_s}"
        )
        self._io_net2.setText(
            f"RX {s.net_rx_total_gb:.2f}G · TX {s.net_tx_total_gb:.2f}G · TCP {s.net_tcp_conns} · {s.net_link_mbps}M"
        )

        # Processes
        self._proc_table.update_processes(s.processes)

    @staticmethod
    def _bucket_avg(vals: list[float], buckets: int) -> list[float]:
        if not vals:
            return [0.0] * buckets
        n = len(vals)
        if n <= buckets:
            return vals + [0.0] * (buckets - n)
        out: list[float] = []
        step = n / buckets
        for i in range(buckets):
            a = int(i * step)
            b = max(a + 1, int((i + 1) * step))
            chunk = vals[a:b]
            out.append(sum(chunk) / len(chunk))
        return out
