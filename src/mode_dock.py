"""Mode A: Catppuccin Macchiato Acrylic Side-Dock (with collapsible Mini Strip)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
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
    AreaChartWidget,
    HybridThreadGridWidget,
    ProcessTableWidget,
    StackedBarWidget,
    make_mantle_card,
    make_pill_tile,
)


class DockModeWidget(QWidget):
    """Mode A: All-in-one floating side dock with one-click collapse to mini strip."""

    layout_size_changed = Signal()
    sort_changed = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._mini_mode = False
        self._show_cpu_wave = False
        self._last_cpu_tcol: str | None = None
        self._last_gpu_tcol: str | None = None
        self._last_snap: TelemetrySnapshot | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 10)
        root.setSpacing(8)

        # --- Collapsed Mini Strip (hidden unless mini_mode) ---
        self._mini_bar = QFrame()
        self._mini_bar.setStyleSheet(
            f"QFrame {{ background:{T.rgba_str(T.MANTLE, 0.78)}; "
            f"border:1px solid {T.rgba_str(T.SURFACE2, 0.4)}; border-radius:9px; }}"
        )
        ml = QHBoxLayout(self._mini_bar)
        ml.setContentsMargins(10, 5, 10, 5)
        ml.setSpacing(10)
        self._m_cpu = QLabel("CPU --%")
        self._m_gpu = QLabel("GPU --%")
        self._m_ram = QLabel("RAM --G")
        self._m_net = QLabel("NET ↓--")
        for lbl in (self._m_cpu, self._m_gpu, self._m_ram, self._m_net):
            lbl.setStyleSheet("border:none; background:transparent; font-size:12px;")
            ml.addWidget(lbl)
        ml.addStretch(1)
        self._mini_bar.setVisible(False)
        root.addWidget(self._mini_bar)

        # --- Full Comprehensive Body ---
        self._full_body = QWidget()
        fl = QVBoxLayout(self._full_body)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(8)

        # 1. CPU Card
        cpu_card = make_mantle_card()
        cl = QVBoxLayout(cpu_card)
        cl.setContentsMargins(10, 8, 10, 8)
        cl.setSpacing(6)

        c_hdr = QHBoxLayout()
        c_hdr.setSpacing(6)
        self._cpu_title = QLabel("● CPU")
        self._cpu_title.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._cpu_topo = QLabel("--C/--T")
        self._cpu_topo.setStyleSheet(
            f"color:{T.SUBTEXT0}; background:{T.rgba_str(T.SURFACE0, 0.75)}; "
            f"border:none; border-radius:4px; padding:1px 5px; font-size:11px;"
        )
        self._cpu_temp = QLabel("--°C")
        self._cpu_temp.setStyleSheet(f"color:{T.GREEN}; font-weight:600; font-size:12px; border:none; background:transparent;")
        self._cpu_pct = QLabel("--%")
        self._cpu_pct.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:14px; border:none; background:transparent;")
        c_hdr.addWidget(self._cpu_title)
        c_hdr.addWidget(self._cpu_topo)
        c_hdr.addStretch(1)
        c_hdr.addWidget(self._cpu_temp)
        c_hdr.addWidget(self._cpu_pct)
        cl.addLayout(c_hdr)

        tiles_row = QHBoxLayout()
        tiles_row.setSpacing(6)
        t1, self._cpu_clks = make_pill_tile("P-Core / E-Core", T.TEXT)
        self._t_ctx, self._cpu_ctx = make_pill_tile(I.tr("dock.tile.ctx"), T.TEAL)
        self._t_irq, self._cpu_irq = make_pill_tile(I.tr("dock.tile.irq"), T.LAVENDER)
        tiles_row.addWidget(t1)
        tiles_row.addWidget(self._t_ctx)
        tiles_row.addWidget(self._t_irq)
        cl.addLayout(tiles_row)

        sub_row = QHBoxLayout()
        self._cpu_sub_lbl = QLabel(I.tr("dock.threads_init"))
        self._cpu_sub_lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._cpu_view_btn = QPushButton(I.tr("dock.btn.wave"))
        self._cpu_view_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cpu_view_btn.setFixedHeight(20)
        self._cpu_view_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.SURFACE0, 0.75)}; color:{T.BLUE}; "
            f"border:1px solid {T.rgba_str(T.BLUE, 0.4)}; border-radius:4px; padding:0 7px; font-size:11px; }}"
            f"QPushButton:hover {{ background:{T.rgba_str(T.SURFACE1, 0.9)}; }}"
        )
        self._cpu_view_btn.clicked.connect(self._toggle_cpu_visual)
        sub_row.addWidget(self._cpu_sub_lbl)
        sub_row.addStretch(1)
        sub_row.addWidget(self._cpu_view_btn)
        cl.addLayout(sub_row)

        self._thread_grid = HybridThreadGridWidget(rows=2, cols=16, height=40)
        self._cpu_chart = AreaChartWidget(height=48, min_val=0.0, max_val=100.0)
        self._cpu_chart.setVisible(False)
        cl.addWidget(self._thread_grid)
        cl.addWidget(self._cpu_chart)
        fl.addWidget(cpu_card)

        # 2. Dual GPU Card
        gpu_card = make_mantle_card()
        gl = QVBoxLayout(gpu_card)
        gl.setContentsMargins(10, 8, 10, 8)
        gl.setSpacing(6)

        g_hdr = QHBoxLayout()
        g_hdr.setSpacing(6)
        self._gpu_title = QLabel("● GPU")
        self._gpu_title.setStyleSheet(f"color:{T.MAUVE}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._igpu_badge = QLabel("iGPU --%")
        self._igpu_badge.setStyleSheet(
            f"color:{T.BLUE}; background:{T.rgba_str(T.BLUE, 0.16)}; "
            f"border:none; border-radius:4px; padding:1px 5px; font-size:11px;"
        )
        self._gpu_temp = QLabel("--°C")
        self._gpu_temp.setStyleSheet(f"color:{T.GREEN}; font-weight:600; font-size:12px; border:none; background:transparent;")
        self._gpu_pwr = QLabel("--W")
        self._gpu_pwr.setStyleSheet(f"color:{T.PEACH}; font-size:12px; border:none; background:transparent;")
        self._gpu_pct = QLabel("--%")
        self._gpu_pct.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:14px; border:none; background:transparent;")
        g_hdr.addWidget(self._gpu_title)
        g_hdr.addWidget(self._igpu_badge)
        g_hdr.addStretch(1)
        g_hdr.addWidget(self._gpu_temp)
        g_hdr.addWidget(self._gpu_pwr)
        g_hdr.addWidget(self._gpu_pct)
        gl.addLayout(g_hdr)

        vram_row = QHBoxLayout()
        self._vram_lbl = QLabel(I.tr("dock.vram"))
        self._vram_lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._vram_txt = QLabel("-- / -- GB")
        self._vram_txt.setStyleSheet(f"color:{T.TEXT}; font-size:11.5px; border:none; background:transparent;")
        vram_row.addWidget(self._vram_lbl)
        vram_row.addStretch(1)
        vram_row.addWidget(self._vram_txt)
        gl.addLayout(vram_row)

        self._vram_bar = StackedBarWidget(height=7, radius=3.5)
        gl.addWidget(self._vram_bar)

        g_tiles = QHBoxLayout()
        g_tiles.setSpacing(6)
        self._gt1, self._gpu_clk = make_pill_tile(I.tr("dock.tile.gclk"), T.TEXT)
        self._gt2, self._gpu_mclk = make_pill_tile(I.tr("dock.tile.mclk"), T.LAVENDER)
        self._gt3, self._gpu_enc = make_pill_tile(I.tr("dock.tile.enc"), T.TEAL)
        self._gt4, self._gpu_ps = make_pill_tile(I.tr("dock.tile.pstate"), T.YELLOW)
        for w in (self._gt1, self._gt2, self._gt3, self._gt4):
            g_tiles.addWidget(w)
        gl.addLayout(g_tiles)
        fl.addWidget(gpu_card)

        # 3. RAM & Swap Card
        ram_card = make_mantle_card()
        rl = QVBoxLayout(ram_card)
        rl.setContentsMargins(10, 8, 10, 8)
        rl.setSpacing(5)

        r_hdr = QHBoxLayout()
        self._ram_title = QLabel(I.tr("dock.ram_title"))
        self._ram_title.setStyleSheet(f"color:{T.TEAL}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._ram_hdr = QLabel("-- / -- GB (--%)")
        self._ram_hdr.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:12px; border:none; background:transparent;")
        r_hdr.addWidget(self._ram_title)
        r_hdr.addStretch(1)
        r_hdr.addWidget(self._ram_hdr)
        rl.addLayout(r_hdr)

        self._ram_bar = StackedBarWidget(height=8, radius=4.0)
        rl.addWidget(self._ram_bar)

        self._ram_detail = QLabel("--")
        self._ram_detail.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        rl.addWidget(self._ram_detail)
        fl.addWidget(ram_card)

        # 4. Disk + Network Side-by-Side
        io_row = QHBoxLayout()
        io_row.setSpacing(8)

        # Disk Card
        dsk_card = make_mantle_card()
        dl = QVBoxLayout(dsk_card)
        dl.setContentsMargins(10, 8, 10, 8)
        dl.setSpacing(5)
        dh = QHBoxLayout()
        self._disk_title = QLabel(I.tr("dock.disk_title"))
        self._disk_title.setStyleSheet(f"color:{T.YELLOW}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._dsk_meta = QLabel("--% · --ms")
        self._dsk_meta.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        dh.addWidget(self._disk_title)
        dh.addStretch(1)
        dh.addWidget(self._dsk_meta)
        dl.addLayout(dh)

        self._dsk_rw = QLabel("R -- · W --")
        self._dsk_rw.setStyleSheet(f"color:{T.TEXT}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
        dl.addWidget(self._dsk_rw)

        self._part_bars: list[tuple[QLabel, StackedBarWidget]] = []
        for _ in range(2):
            pl = QLabel("")
            pl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
            pb = StackedBarWidget(height=5, radius=2.5)
            dl.addWidget(pl)
            dl.addWidget(pb)
            self._part_bars.append((pl, pb))
        io_row.addWidget(dsk_card, 1)

        # Network Card
        net_card = make_mantle_card()
        nl = QVBoxLayout(net_card)
        nl.setContentsMargins(10, 8, 10, 8)
        nl.setSpacing(4)
        nh = QHBoxLayout()
        self._net_title = QLabel("WLAN")
        self._net_title.setStyleSheet(f"color:{T.BLUE}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._net_ping = QLabel("-- ms")
        self._net_ping.setStyleSheet(f"color:{T.GREEN}; font-size:11px; border:none; background:transparent;")
        nh.addWidget(self._net_title)
        nh.addStretch(1)
        nh.addWidget(self._net_ping)
        nl.addLayout(nh)

        self._net_spd = QLabel("↓--  ↑--")
        self._net_spd.setStyleSheet(f"color:{T.TEXT}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
        nl.addWidget(self._net_spd)

        self._net_chart = AreaChartWidget(height=34, auto_scale=True, show_grid=False, line_width=1.5)
        nl.addWidget(self._net_chart)

        self._net_foot = QLabel("--")
        self._net_foot.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        nl.addWidget(self._net_foot)
        io_row.addWidget(net_card, 1)
        fl.addLayout(io_row)

        # 5. Top Processes Card
        proc_card = make_mantle_card()
        pl_lay = QVBoxLayout(proc_card)
        pl_lay.setContentsMargins(10, 8, 10, 8)
        self._proc_table = ProcessTableWidget(max_rows=5, show_pid=False)
        self._proc_table.sort_changed.connect(self.sort_changed.emit)
        pl_lay.addWidget(self._proc_table)
        fl.addWidget(proc_card)

        root.addWidget(self._full_body)

    def is_mini(self) -> bool:
        return self._mini_mode

    def set_mini_mode(self, mini: bool) -> None:
        if self._mini_mode == mini:
            return
        self._mini_mode = mini
        self._mini_bar.setVisible(mini)
        self._full_body.setVisible(not mini)
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)
        self.layout_size_changed.emit()

    def set_sort_by(self, key: str) -> None:
        self._proc_table.set_sort_by(key)

    def retranslate_ui(self) -> None:
        self._t_ctx.title_label.setText(I.tr("dock.tile.ctx"))  # type: ignore[attr-defined]
        self._t_irq.title_label.setText(I.tr("dock.tile.irq"))  # type: ignore[attr-defined]
        self._cpu_view_btn.setText(I.tr("dock.btn.threads") if self._show_cpu_wave else I.tr("dock.btn.wave"))
        self._vram_lbl.setText(I.tr("dock.vram"))
        self._gt1.title_label.setText(I.tr("dock.tile.gclk"))  # type: ignore[attr-defined]
        self._gt2.title_label.setText(I.tr("dock.tile.mclk"))  # type: ignore[attr-defined]
        self._gt3.title_label.setText(I.tr("dock.tile.enc"))  # type: ignore[attr-defined]
        self._gt4.title_label.setText(I.tr("dock.tile.pstate"))  # type: ignore[attr-defined]
        self._ram_title.setText(I.tr("dock.ram_title"))
        self._disk_title.setText(I.tr("dock.disk_title"))
        self._proc_table.retranslate_ui()
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)

    def _toggle_cpu_visual(self) -> None:
        self._show_cpu_wave = not self._show_cpu_wave
        self._thread_grid.setVisible(not self._show_cpu_wave)
        self._cpu_chart.setVisible(self._show_cpu_wave)
        self._cpu_view_btn.setText(I.tr("dock.btn.threads") if self._show_cpu_wave else I.tr("dock.btn.wave"))
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)

    def update_snapshot(self, s: TelemetrySnapshot) -> None:
        self._last_snap = s
        c_temp_txt = f"{s.cpu_temp_c:.0f}°C" if s.cpu_temp_c is not None else "--°C"
        g_temp_txt = f"{s.dgpu_temp_c:.0f}°C" if s.dgpu_temp_c is not None else "--°C"

        if self._mini_mode:
            self._m_cpu.setText(f"<span style='color:{T.PINK}'>CPU</span> <b>{s.cpu_total:.0f}%</b> <span style='color:{T.SUBTEXT0}'>{c_temp_txt}</span>")
            self._m_gpu.setText(f"<span style='color:{T.MAUVE}'>GPU</span> <b>{s.dgpu_util:.0f}%</b> <span style='color:{T.SUBTEXT0}'>{g_temp_txt}</span>")
            self._m_ram.setText(f"<span style='color:{T.TEAL}'>RAM</span> <b>{s.ram_used_gb:.1f}G</b>")
            self._m_net.setText(f"<span style='color:{T.BLUE}'>NET</span> <b>↓{T.format_net_rate(s.net_down_bps)}</b>")
            return

        # CPU Card
        self._cpu_title.setText(f"● CPU · {s.cpu_short}")
        if s.e_core_threads > 0:
            self._cpu_topo.setText(f"{s.p_core_threads // 2}P+{s.e_core_threads}E/{s.logical_threads}T")
        else:
            self._cpu_topo.setText(f"{s.physical_cores}C/{s.logical_threads}T")
        self._cpu_temp.setText(c_temp_txt)
        c_col = T.temp_color(s.cpu_temp_c)
        if c_col != self._last_cpu_tcol:
            self._last_cpu_tcol = c_col
            self._cpu_temp.setStyleSheet(
                f"color:{c_col}; font-weight:600; font-size:12px; border:none; background:transparent;"
            )
        self._cpu_pct.setText(f"{s.cpu_total:.0f}%")
        if s.e_core_threads > 0:
            self._cpu_clks.setText(f"{s.p_ghz:.2f}/{s.e_ghz:.2f}G")
            self._cpu_sub_lbl.setText(I.tr("dock.threads_pe", n=s.logical_threads, p=s.p_avg, e=s.e_avg))
        else:
            self._cpu_clks.setText(f"{s.cpu_ghz:.2f} GHz")
            self._cpu_sub_lbl.setText(I.tr("dock.threads_all", n=s.logical_threads))
        self._cpu_ctx.setText(f"{s.ctx_switches_k:.0f}k/s")
        self._cpu_irq.setText(f"{s.interrupts_k:.0f}k/s")

        if self._show_cpu_wave:
            self._cpu_chart.set_series([(s.hist_cpu, T.PINK, 0.28)])
        else:
            self._thread_grid.set_threads(s.per_thread, s.p_thread_flags)

        # GPU Card
        if s.dgpu_available:
            self._gpu_title.setText(f"● {s.dgpu_short}")
            self._igpu_badge.setText(f"iGPU {s.igpu_util:.0f}%")
            self._gpu_temp.setText(g_temp_txt)
            g_col = T.temp_color(s.dgpu_temp_c)
            if g_col != self._last_gpu_tcol:
                self._last_gpu_tcol = g_col
                self._gpu_temp.setStyleSheet(
                    f"color:{g_col}; font-weight:600; font-size:12px; border:none; background:transparent;"
                )
            self._gpu_pwr.setText(f"{s.dgpu_power_w:.0f}W" if s.dgpu_power_w is not None else "--W")
            self._gpu_pct.setText(f"{s.dgpu_util:.0f}%")
            v_pct = (s.dgpu_vram_used_gb / s.dgpu_vram_total_gb) if s.dgpu_vram_total_gb > 0 else 0.0
            self._vram_txt.setText(f"{s.dgpu_vram_used_gb:.2f} / {s.dgpu_vram_total_gb:.1f} GB ({v_pct*100:.0f}%)")
            self._vram_bar.set_gradient(v_pct, T.MAUVE, T.PINK)
            self._gpu_clk.setText(f"{s.dgpu_clock_mhz}M")
            self._gpu_mclk.setText(f"{s.dgpu_mem_clock_mhz}M")
            self._gpu_enc.setText(f"{s.dgpu_enc_pct}/{s.dgpu_dec_pct}%")
            self._gpu_ps.setText(s.dgpu_pstate or "--")
        else:
            self._gpu_title.setText(I.tr("dock.igpu_title"))
            self._igpu_badge.setText("Shared")
            self._gpu_pct.setText(f"{s.igpu_util:.0f}%")
            self._vram_txt.setText(I.tr("dock.shared", gb=s.igpu_shared_gb))

        # RAM Card
        self._ram_hdr.setText(f"{s.ram_used_gb:.1f} / {s.ram_total_gb:.1f} GB ({s.ram_pct:.0f}%)")
        tot = max(0.1, s.ram_total_gb)
        used_f = min(1.0, s.ram_used_gb / tot)
        stby_f = min(max(0.0, 1.0 - used_f), s.ram_standby_gb / tot)
        mod_f = min(max(0.0, 1.0 - used_f - stby_f), s.ram_modified_gb / tot)
        self._ram_bar.set_segments([(used_f, T.TEAL), (stby_f, T.BLUE), (mod_f, T.MAUVE)])
        self._ram_detail.setText(
            I.tr("dock.ram_detail", used=s.ram_used_gb, stby=s.ram_standby_gb, com=s.ram_commit_gb, swap=s.swap_used_gb)
        )

        # Disk Card
        self._dsk_meta.setText(f"{s.disk_active_pct:.0f}% · {s.disk_latency_ms:.1f}ms")
        self._dsk_rw.setText(
            f"<span style='color:{T.GREEN}'>R {T.format_disk_rate(s.disk_read_bps)}</span>"
            f"  <span style='color:{T.PEACH}'>W {T.format_disk_rate(s.disk_write_bps)}</span>"
        )
        part_colors = (T.BLUE, T.TEAL)
        for idx, (pl, pb) in enumerate(self._part_bars):
            if idx < len(s.partitions):
                pt = s.partitions[idx]
                pl.setVisible(True)
                pb.setVisible(True)
                pl.setText(f"{pt.mount} {pt.used_gb:.0f}/{pt.total_gb:.0f}G ({pt.percent:.0f}%)")
                pb.set_segments([(pt.percent / 100.0, part_colors[idx % 2])])
            else:
                pl.setVisible(False)
                pb.setVisible(False)

        # Net Card
        iface_short = s.net_iface[:12]
        self._net_title.setText(f"{iface_short} {s.net_link_mbps}M" if s.net_link_mbps else iface_short)
        self._net_ping.setText(f"{s.net_ping_ms:.0f}ms" if s.net_ping_ms is not None else "--ms")
        self._net_spd.setText(
            f"<span style='color:{T.TEAL}'>↓{T.format_net_rate(s.net_down_bps)}</span>"
            f"  <span style='color:{T.PINK}'>↑{T.format_net_rate(s.net_up_bps)}</span>"
        )
        self._net_chart.set_series([
            (s.hist_net_dn, T.TEAL, 0.25),
            (s.hist_net_up, T.PINK, 0.16),
        ])
        self._net_foot.setText(I.tr("dock.net_foot", rx=s.net_rx_total_gb, tx=s.net_tx_total_gb, tcp=s.net_tcp_conns))

        # Process Table
        self._proc_table.set_title(I.tr("proc.title_counts", procs=s.proc_count, threads=s.thread_count))
        self._proc_table.update_processes(s.processes)
