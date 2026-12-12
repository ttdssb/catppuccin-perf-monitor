"""Mode F: Kitty Dynamic Island (Animated interactive Catppuccin kitty + pill/expanded card)."""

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
    KittyCompanionWidget,
    StackedBarWidget,
    make_mantle_card,
)


class IslandModeWidget(QWidget):
    """Mode F: Cozy Dynamic Island with an interactive animated Catppuccin kitty companion."""

    layout_size_changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._expanded = True
        self._pet_count = 0
        self._last_snap: TelemetrySnapshot | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 10)
        root.setSpacing(8)

        # =====================================================================
        # 1. Dynamic Island Capsule Header (Always Visible)
        # =====================================================================
        pill = QFrame()
        pill.setObjectName("KittyIslandPill")
        pill.setStyleSheet(
            f"QFrame#KittyIslandPill {{ background:{T.rgba_str(T.MANTLE, 0.90)}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.48)}; border-radius:16px; }}"
        )
        pl = QHBoxLayout(pill)
        pl.setContentsMargins(10, 6, 10, 6)
        pl.setSpacing(10)

        self._kitty = KittyCompanionWidget(size=54)
        self._kitty.petted.connect(self._on_petted)
        pl.addWidget(self._kitty)

        mid = QVBoxLayout()
        mid.setSpacing(3)

        self._mood_line = QLabel(I.tr("isl.init"))
        self._mood_line.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        mid.addWidget(self._mood_line)

        r1 = QHBoxLayout()
        r1.setSpacing(10)
        self._p_cpu = QLabel("CPU --% --°C")
        self._p_gpu = QLabel("GPU --% --°C")
        for lbl in (self._p_cpu, self._p_gpu):
            lbl.setStyleSheet("font-size:12px; border:none; background:transparent;")
            r1.addWidget(lbl)
        r1.addStretch(1)
        mid.addLayout(r1)

        r2 = QHBoxLayout()
        r2.setSpacing(10)
        self._p_ram = QLabel("RAM --%")
        self._p_net = QLabel("NET ↓--")
        for lbl in (self._p_ram, self._p_net):
            lbl.setStyleSheet("font-size:11.5px; border:none; background:transparent;")
            r2.addWidget(lbl)
        self._p_spark = AreaChartWidget(height=14, min_val=0.0, max_val=100.0, show_grid=False, line_width=1.4)
        self._p_spark.setFixedWidth(56)
        r2.addWidget(self._p_spark)
        r2.addStretch(1)
        mid.addLayout(r2)

        pl.addLayout(mid, 1)

        self._exp_btn = QPushButton("▴")
        self._exp_btn.setToolTip(I.tr("isl.tip_exp"))
        self._exp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._exp_btn.setFixedSize(26, 26)
        self._exp_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.SURFACE0, 0.85)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.45)}; border-radius:13px; font-weight:700; font-size:12px; }}"
            f"QPushButton:hover {{ background:{T.PINK}; color:{T.CRUST}; }}"
        )
        self._exp_btn.clicked.connect(self.toggle_expanded)
        pl.addWidget(self._exp_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(pill)

        # =====================================================================
        # 2. Expandable Cozy Details Card
        # =====================================================================
        self._detail = make_mantle_card(radius=14, border_hex=T.MAUVE, border_alpha=0.38)
        dl = QVBoxLayout(self._detail)
        dl.setContentsMargins(12, 9, 12, 10)
        dl.setSpacing(7)

        # Dual waveform
        wh = QHBoxLayout()
        self._curve_title = QLabel(I.tr("isl.curve"))
        self._curve_title.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:11.5px; border:none; background:transparent;")
        wl = QLabel(f"<span style='color:{T.PINK}'>━ CPU</span>  <span style='color:{T.MAUVE}'>━ GPU</span>")
        wl.setStyleSheet("font-size:11px; border:none; background:transparent;")
        wh.addWidget(self._curve_title)
        wh.addStretch(1)
        wh.addWidget(wl)
        dl.addLayout(wh)

        self._chart = AreaChartWidget(height=62, min_val=0.0, max_val=100.0)
        dl.addWidget(self._chart)

        # RAM & VRAM Stacked Bars
        ram_row = QHBoxLayout()
        self._ram_lbl = QLabel(I.tr("isl.ram"))
        self._ram_lbl.setStyleSheet(f"color:{T.TEAL}; font-weight:600; font-size:11px; border:none; background:transparent;")
        self._d_ram_txt = QLabel("-- / -- GB (--%)")
        self._d_ram_txt.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._d_ram_txt.setStyleSheet(f"color:{T.TEXT}; font-size:11px; border:none; background:transparent;")
        ram_row.addWidget(self._ram_lbl)
        ram_row.addWidget(self._d_ram_txt, 1)
        dl.addLayout(ram_row)
        self._d_ram_bar = StackedBarWidget(height=7, radius=3.5)
        dl.addWidget(self._d_ram_bar)

        vram_row = QHBoxLayout()
        self._vram_lbl = QLabel(I.tr("isl.vram"))
        self._vram_lbl.setStyleSheet(f"color:{T.MAUVE}; font-weight:600; font-size:11px; border:none; background:transparent;")
        self._d_vram_txt = QLabel("-- / -- GB · --W")
        self._d_vram_txt.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._d_vram_txt.setStyleSheet(f"color:{T.TEXT}; font-size:11px; border:none; background:transparent;")
        vram_row.addWidget(self._vram_lbl)
        vram_row.addWidget(self._d_vram_txt, 1)
        dl.addLayout(vram_row)
        self._d_vram_bar = StackedBarWidget(height=7, radius=3.5)
        dl.addWidget(self._d_vram_bar)

        # Quick IO Footer
        self._d_io = QLabel("SSD --M/s · NET ↓-- ↑-- · Ping --ms")
        self._d_io.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
        dl.addWidget(self._d_io)

        # Mini Top 3 Processes
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{T.rgba_str(T.SURFACE2, 0.4)}; border:none;")
        dl.addWidget(sep)

        self._top3_title = QLabel(I.tr("isl.top3"))
        self._top3_title.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        dl.addWidget(self._top3_title)

        self._top3: list[QLabel] = []
        for idx in range(3):
            row = QLabel("--")
            row.setStyleSheet(
                f"color:{T.TEXT if idx == 0 else T.SUBTEXT1}; font-size:11.5px; border:none; background:transparent;"
            )
            dl.addWidget(row)
            self._top3.append(row)

        root.addWidget(self._detail)

    def retranslate_ui(self) -> None:
        self._kitty.retranslate_ui()
        self._exp_btn.setToolTip(I.tr("isl.tip_exp"))
        self._curve_title.setText(I.tr("isl.curve"))
        self._ram_lbl.setText(I.tr("isl.ram"))
        self._vram_lbl.setText(I.tr("isl.vram"))
        self._top3_title.setText(I.tr("isl.top3"))
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)
        else:
            self._mood_line.setText(I.tr("isl.init"))

    def _on_petted(self) -> None:
        self._pet_count += 1
        idx = self._pet_count % 4
        self._mood_line.setText(I.tr(f"isl.pet.{idx}", n=self._pet_count))

    def is_expanded(self) -> bool:
        return self._expanded

    def set_expanded(self, expanded: bool) -> None:
        if self._expanded == expanded:
            return
        self._expanded = expanded
        self._detail.setVisible(expanded)
        self._exp_btn.setText("▴" if expanded else "▾")
        if expanded and self._last_snap is not None:
            self.update_snapshot(self._last_snap)
        self.layout_size_changed.emit()

    def toggle_expanded(self) -> None:
        self.set_expanded(not self._expanded)

    def update_snapshot(self, s: TelemetrySnapshot) -> None:
        self._last_snap = s
        c_t = f"{s.cpu_temp_c:.0f}°C" if s.cpu_temp_c is not None else "--°C"
        g_t = f"{s.dgpu_temp_c:.0f}°C" if s.dgpu_temp_c is not None else "--°C"

        self._kitty.set_telemetry_mood(s.cpu_total, s.dgpu_util, s.cpu_temp_c)

        # Dynamic witty status text (don't overwrite right after a pet click)
        if self._kitty._pet_ticks == 0:
            if s.cpu_temp_c is not None and s.cpu_temp_c >= 82:
                self._mood_line.setText(I.tr("isl.mood.hot", temp=c_t))
            elif s.dgpu_util >= 70:
                self._mood_line.setText(I.tr("isl.mood.gpu", pct=s.dgpu_util))
            elif s.cpu_total >= 65:
                self._mood_line.setText(I.tr("isl.mood.cpu", pct=s.cpu_total))
            elif s.cpu_total < 18 and s.dgpu_util < 20:
                self._mood_line.setText(I.tr("isl.mood.idle", temp=c_t))
            else:
                self._mood_line.setText(I.tr("isl.mood.active", ghz=s.p_ghz))

        self._p_cpu.setText(
            f"<span style='color:{T.PINK}'>CPU</span> <b>{s.cpu_total:.0f}%</b> "
            f"<span style='color:{T.temp_color(s.cpu_temp_c)}'>{c_t}</span>"
        )
        self._p_gpu.setText(
            f"<span style='color:{T.MAUVE}'>GPU</span> <b>{s.dgpu_util:.0f}%</b> "
            f"<span style='color:{T.temp_color(s.dgpu_temp_c)}'>{g_t}</span>"
        )
        self._p_ram.setText(f"<span style='color:{T.TEAL}'>RAM</span> <b>{s.ram_pct:.0f}%</b>")
        self._p_net.setText(f"<span style='color:{T.BLUE}'>↓{T.format_net_rate(s.net_down_bps)}</span>")
        self._p_spark.set_series([(s.hist_cpu, T.PINK, 0.25)])

        if not self._expanded:
            return

        self._chart.set_series([
            (s.hist_cpu, T.PINK, 0.24),
            (s.hist_gpu, T.MAUVE, 0.16),
        ])

        tot = max(0.1, s.ram_total_gb)
        uf = min(1.0, s.ram_used_gb / tot)
        sf = min(max(0.0, 1.0 - uf), s.ram_standby_gb / tot)
        self._d_ram_txt.setText(f"{s.ram_used_gb:.1f} / {s.ram_total_gb:.1f} GB ({s.ram_pct:.0f}%)")
        self._d_ram_bar.set_segments([(uf, T.TEAL), (sf, T.BLUE)])

        v_frac = (s.dgpu_vram_used_gb / s.dgpu_vram_total_gb) if s.dgpu_vram_total_gb > 0 else 0.0
        pwr_s = f"{s.dgpu_power_w:.0f}W" if s.dgpu_power_w is not None else "--W"
        self._d_vram_txt.setText(
            f"{s.dgpu_vram_used_gb:.2f} / {s.dgpu_vram_total_gb:.0f} GB · {pwr_s}"
            if s.dgpu_available else I.tr("isl.shared", gb=s.igpu_shared_gb)
        )
        self._d_vram_bar.set_gradient(v_frac, T.MAUVE, T.PINK)

        ping_s = f"{s.net_ping_ms:.0f}ms" if s.net_ping_ms is not None else "--ms"
        self._d_io.setText(
            f"SSD {T.format_disk_rate(s.disk_read_bps + s.disk_write_bps)} · "
            f"NET ↓{T.format_net_rate(s.net_down_bps)} ↑{T.format_net_rate(s.net_up_bps)} · {ping_s}"
        )

        top3 = sorted(s.processes, key=lambda x: x.cpu_pct, reverse=True)[:3]
        for idx, lbl in enumerate(self._top3):
            if idx < len(top3):
                pr = top3[idx]
                nm = pr.name if len(pr.name) <= 18 else pr.name[:17] + "…"
                lbl.setText(f"• {nm:<19} CPU {pr.cpu_pct:4.1f}%  MEM {pr.mem_gb:.2f}G")
            else:
                lbl.setText("• --")
