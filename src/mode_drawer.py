"""Mode C: VS Code Catppuccin StatusBar (40px pink-top bar) + 4-Tab Full Telemetry Drawer."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import i18n as I
from . import theme as T
from .telemetry import TelemetrySnapshot
from .widgets import (
    AreaChartWidget,
    ProcessTableWidget,
    StackedBarWidget,
    make_chip_button,
    make_mantle_card,
    set_chip_button_active,
)


class DrawerModeWidget(QWidget):
    """Mode C: Ultra-slim VS Code style status bar that expands into a 4-tab full telemetry drawer."""

    layout_size_changed = Signal()
    sort_changed = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._drawer_open = True
        self._thread_rows: list[tuple[QLabel, StackedBarWidget, QLabel]] = []
        self._thread_styled = False
        self._tab_btns: list[QPushButton] = []
        self._last_snap: TelemetrySnapshot | None = None
        self._last_o_cpu_col: str | None = None
        self._last_o_gpu_col: str | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 10)
        root.setSpacing(8)

        # =====================================================================
        # 1. Always-visible VS Code Pink-Top Status Strip
        # =====================================================================
        bar = QFrame()
        bar.setStyleSheet(
            f"QFrame {{ background:{T.rgba_str(T.MANTLE, 0.86)}; "
            f"border:1px solid {T.rgba_str(T.MAUVE, 0.45)}; "
            f"border-top:2px solid {T.PINK}; border-radius:9px; }}"
        )
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(10, 5, 10, 5)
        bl.setSpacing(10)

        self._bar_cat = QLabel("(=^･ω･^=)")
        self._bar_cat.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:12px; border:none; background:transparent;")
        bl.addWidget(self._bar_cat)

        self._bar_cpu = QLabel("CPU --% --°C")
        self._bar_cpu.setStyleSheet("border:none; background:transparent; font-size:12px;")
        bl.addWidget(self._bar_cpu)

        self._bar_spark = AreaChartWidget(height=18, min_val=0.0, max_val=100.0, show_grid=False, line_width=1.4)
        self._bar_spark.setFixedWidth(48)
        bl.addWidget(self._bar_spark)

        self._bar_gpu = QLabel("GPU --% --°C")
        self._bar_ram = QLabel("RAM --G")
        self._bar_ssd = QLabel("SSD --M/s")
        self._bar_net = QLabel("NET ↓--")
        self._bar_bat = QLabel("⚡100%")
        for lbl in (self._bar_gpu, self._bar_ram, self._bar_ssd, self._bar_net, self._bar_bat):
            lbl.setStyleSheet("border:none; background:transparent; font-size:12px;")
            bl.addWidget(lbl)

        bl.addStretch(1)

        self._toggle_btn = QPushButton(I.tr("drw.collapse"))
        self._toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_btn.setFixedHeight(23)
        self._toggle_btn.setStyleSheet(
            f"QPushButton {{ background:{T.PINK}; color:{T.BASE}; border:none; "
            f"border-radius:5px; padding:0 9px; font-weight:700; font-size:11.5px; }}"
            f"QPushButton:hover {{ background:{T.MAUVE}; }}"
        )
        self._toggle_btn.clicked.connect(self._toggle_drawer)
        bl.addWidget(self._toggle_btn)
        root.addWidget(bar)

        # =====================================================================
        # 2. Expandable 4-Tab Full Telemetry Drawer
        # =====================================================================
        self._drawer_body = QFrame()
        self._drawer_body.setStyleSheet(
            f"QFrame {{ background:{T.rgba_str(T.MANTLE, 0.72)}; "
            f"border:1px solid {T.rgba_str(T.SURFACE2, 0.45)}; border-radius:11px; }}"
        )
        dl = QVBoxLayout(self._drawer_body)
        dl.setContentsMargins(10, 8, 10, 10)
        dl.setSpacing(8)

        # Sub-tab bar
        tbar = QHBoxLayout()
        tbar.setSpacing(6)
        for idx in range(4):
            b = make_chip_button(I.tr(f"drw.tab.{idx}"), active=(idx == 0))
            b.clicked.connect(lambda _=False, i=idx: self._select_tab(i))
            self._tab_btns.append(b)
            tbar.addWidget(b)
        tbar.addStretch(1)
        self._uptime_lbl = QLabel("--")
        self._uptime_lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        tbar.addWidget(self._uptime_lbl)
        dl.addLayout(tbar)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:transparent; border:none;")
        self._stack.addWidget(self._build_tab_overview())
        self._stack.addWidget(self._build_tab_cores())
        self._stack.addWidget(self._build_tab_gpu())
        self._stack.addWidget(self._build_tab_procs())
        dl.addWidget(self._stack)

        root.addWidget(self._drawer_body)

    # ------------------------------------------------------------------
    # Tab Builders
    # ------------------------------------------------------------------
    def _make_kpi_card(self, title: str, accent: str) -> tuple[QFrame, QLabel, QLabel, QLabel]:
        card = make_mantle_card(radius=9)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(2)
        top = QHBoxLayout()
        tl = QLabel(title)
        tl.setStyleSheet(f"color:{accent}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        tr = QLabel("--")
        tr.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
        top.addWidget(tl)
        top.addStretch(1)
        top.addWidget(tr)
        val = QLabel("--")
        val.setStyleSheet(f"color:{T.TEXT}; font-size:16px; font-weight:700; border:none; background:transparent;")
        sub = QLabel("--")
        sub.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        lay.addLayout(top)
        lay.addWidget(val)
        lay.addWidget(sub)
        card.title_label = tl  # type: ignore[attr-defined]
        return card, tr, val, sub

    def _build_tab_overview(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        grid = QGridLayout()
        grid.setSpacing(8)
        self._c_cpu, self._o_cpu_r, self._o_cpu_v, self._o_cpu_s = self._make_kpi_card("CPU", T.PINK)
        self._c_gpu, self._o_gpu_r, self._o_gpu_v, self._o_gpu_s = self._make_kpi_card(I.tr("drw.kpi.gpu"), T.MAUVE)
        self._c_ram, self._o_ram_r, self._o_ram_v, self._o_ram_s = self._make_kpi_card(I.tr("drw.kpi.ram"), T.TEAL)
        self._c_ssd, self._o_ssd_r, self._o_ssd_v, self._o_ssd_s = self._make_kpi_card(I.tr("drw.kpi.ssd"), T.YELLOW)
        self._c_net, self._o_net_r, self._o_net_v, self._o_net_s = self._make_kpi_card(I.tr("drw.kpi.net"), T.BLUE)
        self._c_sys, self._o_sys_r, self._o_sys_v, self._o_sys_s = self._make_kpi_card(I.tr("drw.kpi.sys"), T.GREEN)
        cards = (self._c_cpu, self._c_gpu, self._c_ram, self._c_ssd, self._c_net, self._c_sys)
        for i, card in enumerate(cards):
            grid.addWidget(card, i // 3, i % 3)
        lay.addLayout(grid)

        chart_card = make_mantle_card(radius=9)
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(10, 7, 10, 8)
        cl.setSpacing(4)
        ch = QHBoxLayout()
        self._o_chart_title = QLabel(I.tr("drw.chart_title"))
        self._o_chart_title.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:11.5px; border:none; background:transparent;")
        leg = QLabel(
            f"<span style='color:{T.PINK}'>━ CPU</span>   "
            f"<span style='color:{T.MAUVE}'>━ GPU</span>   "
            f"<span style='color:{T.TEAL}'>━ RAM</span>"
        )
        leg.setStyleSheet("font-size:11px; border:none; background:transparent;")
        ch.addWidget(self._o_chart_title)
        ch.addStretch(1)
        ch.addWidget(leg)
        cl.addLayout(ch)
        self._o_chart = AreaChartWidget(height=92, min_val=0.0, max_val=100.0)
        cl.addWidget(self._o_chart)
        lay.addWidget(chart_card)
        return w

    def _build_tab_cores(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        # Top KPI strip
        top = QHBoxLayout()
        top.setSpacing(8)
        self._c_kpis: list[QLabel] = []
        self._c_kpi_titles: list[QLabel] = []
        for key, col in (("drw.c.clk", T.PINK), ("drw.c.temp", T.PEACH), ("drw.c.ctx", T.TEAL), ("drw.c.irq", T.BLUE)):
            card = make_mantle_card(radius=8)
            card.setFixedHeight(52)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 6, 10, 6)
            cl.setSpacing(2)
            tl = QLabel(I.tr(key))
            tl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
            vl = QLabel("--")
            vl.setStyleSheet(f"color:{col}; font-size:12.5px; font-weight:700; border:none; background:transparent;")
            cl.addWidget(tl)
            cl.addWidget(vl)
            top.addWidget(card)
            self._c_kpi_titles.append(tl)
            self._c_kpis.append(vl)
        lay.addLayout(top)

        # 32-Thread Grid (4 columns × 8 rows = 32 threads!)
        grid_card = make_mantle_card(radius=9)
        gl = QVBoxLayout(grid_card)
        gl.setContentsMargins(10, 8, 10, 8)
        gl.setSpacing(5)
        self._c_hdr = QLabel("--")
        self._c_hdr.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:11.5px; border:none; background:transparent;")
        gl.addWidget(self._c_hdr)

        tgrid = QGridLayout()
        tgrid.setHorizontalSpacing(10)
        tgrid.setVerticalSpacing(4)
        for i in range(32):
            row_w = QWidget()
            row_w.setStyleSheet("background:transparent; border:none;")
            rl = QHBoxLayout(row_w)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(5)
            lbl = QLabel(f"T{i:02d}")
            lbl.setFixedWidth(28)
            lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px;")
            bar = StackedBarWidget(height=7, radius=2.5)
            pct = QLabel("0%")
            pct.setFixedWidth(30)
            pct.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            pct.setStyleSheet(f"color:{T.TEXT}; font-size:11px;")
            rl.addWidget(lbl)
            rl.addWidget(bar, 1)
            rl.addWidget(pct)
            tgrid.addWidget(row_w, i // 4, i % 4)
            self._thread_rows.append((lbl, bar, pct))
        gl.addLayout(tgrid)
        lay.addWidget(grid_card, 1)
        return w

    def _build_tab_gpu(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(8)

        # Left: dGPU details
        c1 = make_mantle_card(radius=9)
        l1 = QVBoxLayout(c1)
        l1.setContentsMargins(10, 8, 10, 8)
        l1.setSpacing(4)
        self._g_title1 = QLabel(I.tr("drw.g.title1", name="GPU"))
        self._g_title1.setStyleSheet(f"color:{T.MAUVE}; font-weight:700; font-size:12px; border:none; background:transparent;")
        l1.addWidget(self._g_title1)
        self._g_keys1: list[QLabel] = []
        self._g_rows1: list[QLabel] = []
        for idx in range(5):
            r = QHBoxLayout()
            kl = QLabel(I.tr(f"drw.g.k{idx}"))
            kl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11.5px; border:none; background:transparent;")
            vl = QLabel("--")
            vl.setStyleSheet(f"color:{T.TEXT}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
            r.addWidget(kl)
            r.addStretch(1)
            r.addWidget(vl)
            l1.addLayout(r)
            self._g_keys1.append(kl)
            self._g_rows1.append(vl)
        row.addWidget(c1, 1)

        # Right: iGPU & Thermal/Battery
        c2 = make_mantle_card(radius=9)
        l2 = QVBoxLayout(c2)
        l2.setContentsMargins(10, 8, 10, 8)
        l2.setSpacing(4)
        self._g_title2 = QLabel(I.tr("drw.g.title2"))
        self._g_title2.setStyleSheet(f"color:{T.BLUE}; font-weight:700; font-size:12px; border:none; background:transparent;")
        l2.addWidget(self._g_title2)
        self._g_keys2: list[QLabel] = []
        self._g_rows2: list[QLabel] = []
        for idx in range(5):
            r = QHBoxLayout()
            kl = QLabel(I.tr(f"drw.g.r{idx}"))
            kl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11.5px; border:none; background:transparent;")
            vl = QLabel("--")
            vl.setStyleSheet(f"color:{T.TEXT}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
            r.addWidget(kl)
            r.addStretch(1)
            r.addWidget(vl)
            l2.addLayout(r)
            self._g_keys2.append(kl)
            self._g_rows2.append(vl)
        row.addWidget(c2, 1)
        lay.addLayout(row)

        # Thermal Curve
        tc = make_mantle_card(radius=9)
        tl = QVBoxLayout(tc)
        tl.setContentsMargins(10, 7, 10, 8)
        tl.setSpacing(4)
        th = QHBoxLayout()
        self._g_temp_title = QLabel(I.tr("drw.g.temp_chart"))
        self._g_temp_title.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:11.5px; border:none; background:transparent;")
        tleg = QLabel(f"<span style='color:{T.PINK}'>━ CPU °C</span>   <span style='color:{T.MAUVE}'>━ GPU °C</span>")
        tleg.setStyleSheet("font-size:11px; border:none; background:transparent;")
        th.addWidget(self._g_temp_title)
        th.addStretch(1)
        th.addWidget(tleg)
        tl.addLayout(th)
        self._temp_chart = AreaChartWidget(height=84, min_val=30.0, max_val=100.0)
        tl.addWidget(self._temp_chart)
        lay.addWidget(tc)
        return w

    def _build_tab_procs(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        pc = make_mantle_card(radius=9)
        pl = QVBoxLayout(pc)
        pl.setContentsMargins(10, 7, 10, 8)
        self._proc_table = ProcessTableWidget(max_rows=6, show_pid=True)
        self._proc_table.set_title(I.tr("drw.p.top6"))
        self._proc_table.sort_changed.connect(self.sort_changed.emit)
        pl.addWidget(self._proc_table)
        lay.addWidget(pc)

        bot = QHBoxLayout()
        bot.setSpacing(8)

        dc = make_mantle_card(radius=9)
        dl = QVBoxLayout(dc)
        dl.setContentsMargins(10, 7, 10, 8)
        dl.setSpacing(4)
        self._p_disk_title = QLabel(I.tr("drw.p.disk_t"))
        self._p_disk_title.setStyleSheet(f"color:{T.YELLOW}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        dl.addWidget(self._p_disk_title)
        self._p_disk_l1 = QLabel("--")
        self._p_disk_l2 = QLabel("--")
        for lbl in (self._p_disk_l1, self._p_disk_l2):
            lbl.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
            dl.addWidget(lbl)
        bot.addWidget(dc, 1)

        nc = make_mantle_card(radius=9)
        nl = QVBoxLayout(nc)
        nl.setContentsMargins(10, 7, 10, 8)
        nl.setSpacing(4)
        self._p_net_title = QLabel(I.tr("drw.p.net_t"))
        self._p_net_title.setStyleSheet(f"color:{T.BLUE}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        nl.addWidget(self._p_net_title)
        self._p_net_l1 = QLabel("--")
        self._p_net_l2 = QLabel("--")
        for lbl in (self._p_net_l1, self._p_net_l2):
            lbl.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
            nl.addWidget(lbl)
        bot.addWidget(nc, 1)

        lay.addLayout(bot)
        return w

    # ------------------------------------------------------------------
    # State Controls & Data Updates
    # ------------------------------------------------------------------
    def is_drawer_open(self) -> bool:
        return self._drawer_open

    def retranslate_ui(self) -> None:
        self._toggle_btn.setText(I.tr("drw.collapse") if self._drawer_open else I.tr("drw.expand"))
        for idx, b in enumerate(self._tab_btns):
            b.setText(I.tr(f"drw.tab.{idx}"))
        self._c_gpu.title_label.setText(I.tr("drw.kpi.gpu"))  # type: ignore[attr-defined]
        self._c_ram.title_label.setText(I.tr("drw.kpi.ram"))  # type: ignore[attr-defined]
        self._c_ssd.title_label.setText(I.tr("drw.kpi.ssd"))  # type: ignore[attr-defined]
        self._c_net.title_label.setText(I.tr("drw.kpi.net"))  # type: ignore[attr-defined]
        self._c_sys.title_label.setText(I.tr("drw.kpi.sys"))  # type: ignore[attr-defined]
        self._o_chart_title.setText(I.tr("drw.chart_title"))
        for key, lbl in zip(("drw.c.clk", "drw.c.temp", "drw.c.ctx", "drw.c.irq"), self._c_kpi_titles):
            lbl.setText(I.tr(key))
        for idx, lbl in enumerate(self._g_keys1):
            lbl.setText(I.tr(f"drw.g.k{idx}"))
        self._g_title2.setText(I.tr("drw.g.title2"))
        for idx, lbl in enumerate(self._g_keys2):
            lbl.setText(I.tr(f"drw.g.r{idx}"))
        self._g_temp_title.setText(I.tr("drw.g.temp_chart"))
        self._proc_table.retranslate_ui()
        self._proc_table.set_title(I.tr("drw.p.top6"))
        self._p_disk_title.setText(I.tr("drw.p.disk_t"))
        self._p_net_title.setText(I.tr("drw.p.net_t"))
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)

    def set_drawer_open(self, opened: bool) -> None:
        if self._drawer_open == opened:
            return
        self._drawer_open = opened
        self._drawer_body.setVisible(opened)
        self._toggle_btn.setText(I.tr("drw.collapse") if opened else I.tr("drw.expand"))
        if opened and self._last_snap is not None:
            self.update_snapshot(self._last_snap)
        self.layout_size_changed.emit()

    def _toggle_drawer(self) -> None:
        self.set_drawer_open(not self._drawer_open)

    def _select_tab(self, idx: int) -> None:
        self._stack.setCurrentIndex(idx)
        for i, b in enumerate(self._tab_btns):
            set_chip_button_active(b, i == idx)
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)

    def set_sort_by(self, key: str) -> None:
        self._proc_table.set_sort_by(key)

    def update_snapshot(self, s: TelemetrySnapshot) -> None:
        self._last_snap = s
        c_t = f"{s.cpu_temp_c:.0f}°C" if s.cpu_temp_c is not None else "--°C"
        g_t = f"{s.dgpu_temp_c:.0f}°C" if s.dgpu_temp_c is not None else "--°C"

        # StatusBar Strip (always visible in Mode C)
        cat = "(=x_x=)" if (s.cpu_temp_c is not None and s.cpu_temp_c >= 84) else ("(=•̀ω•́=)" if s.cpu_total >= 65 else "(=^･ω･^=)")
        self._bar_cat.setText(cat)
        self._bar_cpu.setText(
            f"<span style='color:{T.PINK}'>CPU</span> <b>{s.cpu_total:.0f}%</b> "
            f"<span style='color:{T.temp_color(s.cpu_temp_c)}'>{c_t}</span>"
        )
        self._bar_spark.set_series([(s.hist_cpu, T.PINK, 0.25)])
        self._bar_gpu.setText(
            f"<span style='color:{T.MAUVE}'>GPU</span> <b>{s.dgpu_util:.0f}%</b> "
            f"<span style='color:{T.temp_color(s.dgpu_temp_c)}'>{g_t}</span>"
        )
        self._bar_ram.setText(f"<span style='color:{T.TEAL}'>RAM</span> <b>{s.ram_used_gb:.1f}G</b>")
        self._bar_ssd.setText(f"<span style='color:{T.YELLOW}'>SSD</span> <b>{T.format_disk_rate(s.disk_read_bps + s.disk_write_bps)}</b>")
        self._bar_net.setText(f"<span style='color:{T.BLUE}'>NET</span> <b>↓{T.format_net_rate(s.net_down_bps)}</b>")
        if s.battery.present:
            self._bar_bat.setText(f"<span style='color:{T.GREEN}'>{'⚡' if s.battery.ac_online else '🔋'}{s.battery.percent:.0f}%</span>")
        else:
            self._bar_bat.setText(f"<span style='color:{T.GREEN}'>AC</span>")

        if not self._drawer_open:
            return

        self._uptime_lbl.setText(
            I.tr("drw.uptime", host=s.hostname, up=T.format_uptime(s.uptime_sec), procs=s.proc_count, threads=s.thread_count)
        )
        pwr_s = f"{s.dgpu_power_w:.0f}W" if s.dgpu_power_w is not None else "--W"
        tab_idx = self._stack.currentIndex()

        if tab_idx == 0:
            # Tab 1: Overview
            self._o_cpu_r.setText(c_t)
            c_col = T.temp_color(s.cpu_temp_c)
            if c_col != self._last_o_cpu_col:
                self._last_o_cpu_col = c_col
                self._o_cpu_r.setStyleSheet(f"color:{c_col}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
            self._o_cpu_v.setText(f"{s.cpu_total:.0f}%")
            self._o_cpu_s.setText(f"P:{s.p_ghz:.1f}G · E:{s.e_ghz:.1f}G · {s.logical_threads}T")

            self._o_gpu_r.setText(g_t)
            g_col = T.temp_color(s.dgpu_temp_c)
            if g_col != self._last_o_gpu_col:
                self._last_o_gpu_col = g_col
                self._o_gpu_r.setStyleSheet(f"color:{g_col}; font-size:11.5px; font-weight:600; border:none; background:transparent;")
            self._o_gpu_v.setText(f"{s.dgpu_util:.0f}%")
            self._o_gpu_s.setText(f"VRAM {s.dgpu_vram_used_gb:.1f}/{s.dgpu_vram_total_gb:.0f}G · {pwr_s} · iGPU {s.igpu_util:.0f}%")

            self._o_ram_r.setText(f"{s.ram_pct:.0f}%")
            self._o_ram_v.setText(f"{s.ram_used_gb:.1f}/{s.ram_total_gb:.1f}G")
            self._o_ram_s.setText(I.tr("drw.ram_sub", stby=s.ram_standby_gb, com=s.ram_commit_gb))

            self._o_ssd_r.setText(f"{s.disk_active_pct:.0f}%")
            self._o_ssd_v.setText(T.format_disk_rate(s.disk_read_bps + s.disk_write_bps))
            self._o_ssd_s.setText(f"R:{T.format_disk_rate(s.disk_read_bps)} W:{T.format_disk_rate(s.disk_write_bps)} · {s.disk_latency_ms:.1f}ms")

            self._o_net_r.setText(f"{s.net_ping_ms:.0f}ms" if s.net_ping_ms is not None else "--ms")
            self._o_net_v.setText(f"↓{T.format_net_rate(s.net_down_bps)}")
            self._o_net_s.setText(f"↑{T.format_net_rate(s.net_up_bps)} · TCP {s.net_tcp_conns}")

            self._o_sys_r.setText("AC" if s.battery.ac_online else I.tr("drw.bat"))
            self._o_sys_v.setText(f"{s.battery.percent:.0f}%" if s.battery.present else I.tr("drw.procs_unit", n=s.proc_count))
            self._o_sys_s.setText(I.tr("drw.sys_sub", h=s.handle_count_k, t=s.thread_count))

            self._o_chart.set_series([
                (s.hist_cpu, T.PINK, 0.22),
                (s.hist_gpu, T.MAUVE, 0.16),
                (s.hist_ram, T.TEAL, 0.0),
            ])
        elif tab_idx == 1:
            # Tab 2: 32 Threads
            self._c_kpis[0].setText(f"{s.p_ghz:.2f} / {s.e_ghz:.2f} GHz" if s.e_core_threads else f"{s.cpu_ghz:.2f} GHz")
            self._c_kpis[1].setText(f"{s.cpu_temp_c:.1f}°C" if s.cpu_temp_c is not None else "N/A")
            self._c_kpis[2].setText(f"{s.ctx_switches_k:.1f} k/s")
            self._c_kpis[3].setText(f"{s.interrupts_k:.1f} k/s")
            self._c_hdr.setText(
                I.tr("drw.c.hdr_pe", cpu=s.cpu_short, n=s.logical_threads, p=s.p_avg, e=s.e_avg)
                if s.e_core_threads else I.tr("drw.c.hdr_all", cpu=s.cpu_short, n=s.logical_threads)
            )
            for i, (lbl, bar, pct_l) in enumerate(self._thread_rows):
                if i < len(s.per_thread):
                    is_p = s.p_thread_flags[i] if i < len(s.p_thread_flags) else True
                    v = s.per_thread[i]
                    if not self._thread_styled:
                        lbl.parentWidget().setVisible(True)
                        lbl.setText(f"{'P' if is_p else 'E'}{i:02d}")
                        lbl.setStyleSheet(f"color:{T.PINK if is_p else T.BLUE}; font-size:11px; border:none; background:transparent;")
                    bar.set_segments([(v / 100.0, T.thread_color(v, is_p))])
                    pct_l.setText(f"{v:.0f}%")
                elif not self._thread_styled:
                    lbl.parentWidget().setVisible(False)
            self._thread_styled = True
        elif tab_idx == 2:
            # Tab 3: Dual GPU & Thermal
            self._g_title1.setText(I.tr("drw.g.title1", name=s.dgpu_short))
            self._g_rows1[0].setText(f"{s.dgpu_util:.0f}% / {s.dgpu_mem_ctrl:.0f}%")
            self._g_rows1[1].setText(f"{s.dgpu_vram_used_gb:.2f} / {s.dgpu_vram_total_gb:.2f} GB")
            self._g_rows1[2].setText(f"{s.dgpu_clock_mhz} / {s.dgpu_mem_clock_mhz} MHz")
            self._g_rows1[3].setText(f"{g_t} / {pwr_s}")
            self._g_rows1[4].setText(f"{s.dgpu_enc_pct}% / {s.dgpu_dec_pct}%")

            self._g_rows2[0].setText(f"{s.igpu_util:.1f}%")
            self._g_rows2[1].setText(f"{s.igpu_shared_gb:.2f} GB")
            self._g_rows2[2].setText(f"{s.cpu_temp_c:.1f}°C" if s.cpu_temp_c is not None else "N/A")
            if s.battery.present:
                st = I.tr("drw.g.ac") if s.battery.ac_online else I.tr("drw.g.disch", w=s.battery.rate_w)
                self._g_rows2[3].setText(f"{s.battery.percent:.0f}% ({st})")
            else:
                self._g_rows2[3].setText(I.tr("drw.g.nobat"))
            self._g_rows2[4].setText(s.dgpu_pstate or "N/A")

            self._temp_chart.set_series([
                (s.hist_cpu_temp, T.PINK, 0.22),
                (s.hist_gpu_temp, T.MAUVE, 0.16),
            ])
        elif tab_idx == 3:
            # Tab 4: Procs & I/O
            self._proc_table.update_processes(s.processes)
            parts_s = "  |  ".join(f"{p.mount} {p.used_gb:.0f}/{p.total_gb:.0f}G ({p.percent:.0f}%)" for p in s.partitions[:3])
            self._p_disk_l1.setText(parts_s or I.tr("drw.p.nopart"))
            self._p_disk_l2.setText(
                I.tr(
                    "drw.p.disk_io",
                    act=s.disk_active_pct,
                    r=T.format_disk_rate(s.disk_read_bps),
                    ri=s.disk_read_iops,
                    w=T.format_disk_rate(s.disk_write_bps),
                    wi=s.disk_write_iops,
                    lat=s.disk_latency_ms,
                )
            )
            self._p_net_l1.setText(
                f"{s.net_iface} ({s.net_link_mbps}Mbps) · ↓{T.format_net_rate(s.net_down_bps)} ↑{T.format_net_rate(s.net_up_bps)}"
            )
            self._p_net_l2.setText(
                I.tr("drw.p.net_tot_ping", rx=s.net_rx_total_gb, tx=s.net_tx_total_gb, tcp=s.net_tcp_conns, udp=s.net_udp_conns, ping=s.net_ping_ms)
                if s.net_ping_ms is not None
                else I.tr("drw.p.net_tot", rx=s.net_rx_total_gb, tx=s.net_tx_total_gb, tcp=s.net_tcp_conns, udp=s.net_udp_conns)
            )
