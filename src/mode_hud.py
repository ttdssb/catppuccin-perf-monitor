"""Mode E: Tactical Game Overlay HUD (Ultra-compact Vertical Corner HUD <-> Razor-Thin Top Strip)."""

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
from .widgets import AreaChartWidget, StackedBarWidget


class HudModeWidget(QWidget):
    """Mode E: High-contrast tactical HUD engineered for gaming/rendering with vertical & horizontal strip modes."""

    layout_size_changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._horizontal = False
        self._last_state: str | None = None
        self._last_ct_col: str | None = None
        self._last_gt_col: str | None = None
        self._last_snap: TelemetrySnapshot | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(9, 4, 9, 9)
        root.setSpacing(6)

        # =====================================================================
        # 1. Vertical Tactical Corner HUD (default, 336px wide)
        # =====================================================================
        self._vert_box = QWidget()
        vl = QVBoxLayout(self._vert_box)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(6)

        # Tactical Status Header
        hdr = QFrame()
        hdr.setObjectName("HudHdr")
        hdr.setStyleSheet(
            f"QFrame#HudHdr {{ background:{T.rgba_str(T.CRUST, 0.85)}; "
            f"border-left:3px solid {T.PINK}; border-top:1px solid {T.rgba_str(T.SURFACE2, 0.45)}; "
            f"border-right:1px solid {T.rgba_str(T.SURFACE2, 0.45)}; border-bottom:1px solid {T.rgba_str(T.SURFACE2, 0.45)}; "
            f"border-radius:4px; }}"
        )
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(8, 4, 8, 4)
        hl.setSpacing(6)
        self._status_pill = QLabel("NOMINAL")
        self._status_pill.setStyleSheet(
            f"color:{T.GREEN}; background:{T.rgba_str(T.GREEN, 0.16)}; "
            f"border:none; border-radius:3px; padding:1px 6px; font-weight:700; font-size:11px;"
        )
        self._hdr_tag = QLabel("RT-HUD")
        self._hdr_tag.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._orient_btn_v = self._make_orient_btn(I.tr("hud.to_horiz"))
        hl.addWidget(self._status_pill)
        hl.addWidget(self._hdr_tag)
        hl.addStretch(1)
        hl.addWidget(self._orient_btn_v)
        vl.addWidget(hdr)

        # CPU Tactical Row
        cpu_f = self._make_tactical_block(T.PINK)
        cfl = QVBoxLayout(cpu_f)
        cfl.setContentsMargins(8, 6, 8, 6)
        cfl.setSpacing(4)
        cr1 = QHBoxLayout()
        cl_t = QLabel("CPU")
        cl_t.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._v_cpu_clk = QLabel("--/--G")
        self._v_cpu_clk.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._v_cpu_temp = QLabel("--°C")
        self._v_cpu_temp.setStyleSheet(f"color:{T.GREEN}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._v_cpu_pct = QLabel("--%")
        self._v_cpu_pct.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:13px; border:none; background:transparent;")
        cr1.addWidget(cl_t)
        cr1.addWidget(self._v_cpu_clk)
        cr1.addStretch(1)
        cr1.addWidget(self._v_cpu_temp)
        cr1.addWidget(self._v_cpu_pct)
        cfl.addLayout(cr1)
        self._v_cpu_bar = StackedBarWidget(height=5, radius=2.0)
        cfl.addWidget(self._v_cpu_bar)
        vl.addWidget(cpu_f)

        # GPU Tactical Row
        gpu_f = self._make_tactical_block(T.MAUVE)
        gfl = QVBoxLayout(gpu_f)
        gfl.setContentsMargins(8, 6, 8, 6)
        gfl.setSpacing(4)
        gr1 = QHBoxLayout()
        gl_t = QLabel("GPU")
        gl_t.setStyleSheet(f"color:{T.MAUVE}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._v_gpu_pwr = QLabel("--W · --M")
        self._v_gpu_pwr.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._v_gpu_temp = QLabel("--°C")
        self._v_gpu_temp.setStyleSheet(f"color:{T.GREEN}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._v_gpu_pct = QLabel("--%")
        self._v_gpu_pct.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:13px; border:none; background:transparent;")
        gr1.addWidget(gl_t)
        gr1.addWidget(self._v_gpu_pwr)
        gr1.addStretch(1)
        gr1.addWidget(self._v_gpu_temp)
        gr1.addWidget(self._v_gpu_pct)
        gfl.addLayout(gr1)
        self._v_gpu_bar = StackedBarWidget(height=5, radius=2.0)
        gfl.addWidget(self._v_gpu_bar)
        self._v_vram = QLabel("VRAM -- / -- GB · Enc/Dec --/--% · P0")
        self._v_vram.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
        gfl.addWidget(self._v_vram)
        vl.addWidget(gpu_f)

        # Compact Split: RAM & I/O
        split = QHBoxLayout()
        split.setSpacing(6)

        ram_f = self._make_tactical_block(T.TEAL)
        rfl = QVBoxLayout(ram_f)
        rfl.setContentsMargins(8, 5, 8, 5)
        rfl.setSpacing(2)
        rt = QLabel("MEM")
        rt.setStyleSheet(f"color:{T.TEAL}; font-weight:700; font-size:11px; border:none; background:transparent;")
        self._v_ram = QLabel("--/--G (--%)")
        self._v_ram.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        self._v_ram2 = QLabel("--")
        self._v_ram2.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:10.5px; border:none; background:transparent;")
        for w in (rt, self._v_ram, self._v_ram2):
            rfl.addWidget(w)
        split.addWidget(ram_f, 1)

        io_f = self._make_tactical_block(T.BLUE)
        ifl = QVBoxLayout(io_f)
        ifl.setContentsMargins(8, 5, 8, 5)
        ifl.setSpacing(2)
        it = QLabel("NET & SSD")
        it.setStyleSheet(f"color:{T.BLUE}; font-weight:700; font-size:11px; border:none; background:transparent;")
        self._v_net = QLabel("↓-- · --ms")
        self._v_net.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        self._v_ssd = QLabel("SSD --M/s · --ms")
        self._v_ssd.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:10.5px; border:none; background:transparent;")
        for w in (it, self._v_net, self._v_ssd):
            ifl.addWidget(w)
        split.addWidget(io_f, 1)
        vl.addLayout(split)

        # Dual Oscilloscope Waveform
        osc_f = self._make_tactical_block(T.LAVENDER)
        ofl = QVBoxLayout(osc_f)
        ofl.setContentsMargins(8, 5, 8, 6)
        ofl.setSpacing(3)
        oh = QHBoxLayout()
        ot = QLabel("DUAL OSCILLOSCOPE")
        ot.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:10.5px; font-weight:600; border:none; background:transparent;")
        ol = QLabel(f"<span style='color:{T.PINK}'>━ CPU</span>  <span style='color:{T.MAUVE}'>━ GPU</span>")
        ol.setStyleSheet("font-size:10.5px; border:none; background:transparent;")
        oh.addWidget(ot)
        oh.addStretch(1)
        oh.addWidget(ol)
        ofl.addLayout(oh)
        self._osc = AreaChartWidget(height=58, min_val=0.0, max_val=100.0)
        ofl.addWidget(self._osc)
        vl.addWidget(osc_f)

        root.addWidget(self._vert_box)

        # =====================================================================
        # 2. Horizontal Top Strip HUD (730px wide razor-thin game overlay!)
        # =====================================================================
        self._horiz_box = QFrame()
        self._horiz_box.setObjectName("HudHorizStrip")
        self._horiz_box.setStyleSheet(
            f"QFrame#HudHorizStrip {{ background:{T.rgba_str(T.CRUST, 0.88)}; "
            f"border-left:3px solid {T.PINK}; border-top:1px solid {T.rgba_str(T.MAUVE, 0.45)}; "
            f"border-right:1px solid {T.rgba_str(T.MAUVE, 0.45)}; border-bottom:1px solid {T.rgba_str(T.MAUVE, 0.45)}; "
            f"border-radius:5px; }}"
        )
        hbl = QHBoxLayout(self._horiz_box)
        hbl.setContentsMargins(10, 5, 8, 5)
        hbl.setSpacing(12)

        self._h_cpu = QLabel("CPU --% --°C")
        self._h_gpu = QLabel("GPU --% --°C --W")
        self._h_vram = QLabel("VRAM --G")
        self._h_ram = QLabel("RAM --G")
        self._h_net = QLabel("NET ↓-- --ms")
        for lbl in (self._h_cpu, self._h_gpu, self._h_vram, self._h_ram, self._h_net):
            lbl.setStyleSheet("border:none; background:transparent; font-size:12px;")
            hbl.addWidget(lbl)
        hbl.addStretch(1)
        self._orient_btn_h = self._make_orient_btn(I.tr("hud.to_vert"))
        hbl.addWidget(self._orient_btn_h)
        self._horiz_box.setVisible(False)
        root.addWidget(self._horiz_box)

    @staticmethod
    def _make_tactical_block(stripe_hex: str) -> QFrame:
        f = QFrame()
        f.setObjectName("HudBlock")
        f.setStyleSheet(
            f"QFrame#HudBlock {{ background:{T.rgba_str(T.MANTLE, 0.84)}; "
            f"border-left:2px solid {stripe_hex}; "
            f"border-top:1px solid {T.rgba_str(T.SURFACE2, 0.35)}; "
            f"border-right:1px solid {T.rgba_str(T.SURFACE2, 0.35)}; "
            f"border-bottom:1px solid {T.rgba_str(T.SURFACE2, 0.35)}; border-radius:4px; }}"
        )
        return f

    def _make_orient_btn(self, text: str) -> QPushButton:
        b = QPushButton(text)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFixedHeight(20)
        b.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.SURFACE0, 0.8)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.45)}; border-radius:4px; padding:0 7px; font-size:11px; font-weight:600; }}"
            f"QPushButton:hover {{ background:{T.SURFACE1}; }}"
        )
        b.clicked.connect(self.toggle_horizontal)
        return b

    def is_horizontal(self) -> bool:
        return self._horizontal

    def set_horizontal(self, horiz: bool) -> None:
        if self._horizontal == horiz:
            return
        self._horizontal = horiz
        self._vert_box.setVisible(not horiz)
        self._horiz_box.setVisible(horiz)
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)
        self.layout_size_changed.emit()

    def retranslate_ui(self) -> None:
        self._orient_btn_v.setText(I.tr("hud.to_horiz"))
        self._orient_btn_h.setText(I.tr("hud.to_vert"))
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)

    def toggle_horizontal(self) -> None:
        self.set_horizontal(not self._horizontal)

    def update_snapshot(self, s: TelemetrySnapshot) -> None:
        self._last_snap = s
        c_t = f"{s.cpu_temp_c:.0f}°C" if s.cpu_temp_c is not None else "--°C"
        g_t = f"{s.dgpu_temp_c:.0f}°C" if s.dgpu_temp_c is not None else "--°C"
        pwr_s = f"{s.dgpu_power_w:.0f}W" if s.dgpu_power_w is not None else "--W"
        ping_s = f"{s.net_ping_ms:.0f}ms" if s.net_ping_ms is not None else "--ms"

        if self._horizontal:
            self._h_cpu.setText(
                f"<span style='color:{T.PINK}'>CPU</span> <b>{s.cpu_total:.0f}%</b> "
                f"<span style='color:{T.temp_color(s.cpu_temp_c)}'>{c_t}</span>"
            )
            self._h_gpu.setText(
                f"<span style='color:{T.MAUVE}'>GPU</span> <b>{s.dgpu_util:.0f}%</b> "
                f"<span style='color:{T.temp_color(s.dgpu_temp_c)}'>{g_t}</span> "
                f"<span style='color:{T.PEACH}'>{pwr_s}</span>"
            )
            self._h_vram.setText(f"<span style='color:{T.YELLOW}'>VRAM</span> <b>{s.dgpu_vram_used_gb:.1f}G</b>")
            self._h_ram.setText(f"<span style='color:{T.TEAL}'>RAM</span> <b>{s.ram_used_gb:.1f}G</b>")
            self._h_net.setText(f"<span style='color:{T.BLUE}'>NET</span> <b>↓{T.format_net_rate(s.net_down_bps)}</b> <span style='color:{T.GREEN}'>{ping_s}</span>")
            return

        # Thermal State Badge
        if (s.cpu_temp_c is not None and s.cpu_temp_c >= 84) or (s.dgpu_temp_c is not None and s.dgpu_temp_c >= 80) or s.cpu_total >= 88:
            st = "hot"
        elif s.cpu_total >= 65 or s.dgpu_util >= 70:
            st = "boost"
        else:
            st = "ok"

        if st != self._last_state:
            self._last_state = st
            if st == "hot":
                self._status_pill.setText("HIGH LOAD")
                self._status_pill.setStyleSheet(
                    f"color:{T.RED}; background:{T.rgba_str(T.RED, 0.2)}; border:none; border-radius:3px; padding:1px 6px; font-weight:700; font-size:11px;"
                )
            elif st == "boost":
                self._status_pill.setText("BOOST")
                self._status_pill.setStyleSheet(
                    f"color:{T.YELLOW}; background:{T.rgba_str(T.YELLOW, 0.18)}; border:none; border-radius:3px; padding:1px 6px; font-weight:700; font-size:11px;"
                )
            else:
                self._status_pill.setText("NOMINAL")
                self._status_pill.setStyleSheet(
                    f"color:{T.GREEN}; background:{T.rgba_str(T.GREEN, 0.16)}; border:none; border-radius:3px; padding:1px 6px; font-weight:700; font-size:11px;"
                )

        # CPU
        self._v_cpu_clk.setText(f"{s.p_ghz:.1f}/{s.e_ghz:.1f}G" if s.e_core_threads else f"{s.cpu_ghz:.1f}GHz")
        self._v_cpu_temp.setText(c_t)
        cc = T.temp_color(s.cpu_temp_c)
        if cc != self._last_ct_col:
            self._last_ct_col = cc
            self._v_cpu_temp.setStyleSheet(f"color:{cc}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._v_cpu_pct.setText(f"{s.cpu_total:.0f}%")
        self._v_cpu_bar.set_segments([(s.cpu_total / 100.0, T.load_color(s.cpu_total, T.PINK))])

        # GPU
        self._v_gpu_pwr.setText(f"{pwr_s} · {s.dgpu_clock_mhz}M" if s.dgpu_available else f"iGPU {s.igpu_util:.0f}%")
        self._v_gpu_temp.setText(g_t)
        gc = T.temp_color(s.dgpu_temp_c)
        if gc != self._last_gt_col:
            self._last_gt_col = gc
            self._v_gpu_temp.setStyleSheet(f"color:{gc}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._v_gpu_pct.setText(f"{s.dgpu_util:.0f}%" if s.dgpu_available else f"{s.igpu_util:.0f}%")
        self._v_gpu_bar.set_segments([(s.dgpu_util / 100.0, T.load_color(s.dgpu_util, T.MAUVE))])
        self._v_vram.setText(
            f"VRAM {s.dgpu_vram_used_gb:.1f}/{s.dgpu_vram_total_gb:.0f}G · Enc/Dec {s.dgpu_enc_pct}/{s.dgpu_dec_pct}% · {s.dgpu_pstate or '--'}"
            if s.dgpu_available
            else I.tr("hud.shared", gb=s.igpu_shared_gb)
        )

        # RAM & I/O
        self._v_ram.setText(f"{s.ram_used_gb:.1f}/{s.ram_total_gb:.0f}G ({s.ram_pct:.0f}%)")
        self._v_ram2.setText(I.tr("hud.ram2", stby=s.ram_standby_gb, com=s.ram_commit_gb))
        self._v_net.setText(f"↓{T.format_net_rate(s.net_down_bps)} · {ping_s}")
        self._v_ssd.setText(f"SSD {T.format_disk_rate(s.disk_read_bps + s.disk_write_bps)} · {s.disk_latency_ms:.1f}ms")

        # Oscilloscope
        self._osc.set_series([
            (s.hist_cpu, T.PINK, 0.20),
            (s.hist_gpu, T.MAUVE, 0.14),
        ])
