"""Mode D: Neon Arc Gauges Cockpit (4 radial dials + waveform + 3 telemetry pods)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from . import i18n as I
from . import theme as T
from .telemetry import TelemetrySnapshot
from .widgets import (
    ArcGaugeWidget,
    AreaChartWidget,
    StackedBarWidget,
    make_mantle_card,
)


class GaugesModeWidget(QWidget):
    """Mode D: Spaceship cockpit radial arc gauges + live telemetry curve + 3 bottom pods."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._last_snap: TelemetrySnapshot | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 10)
        root.setSpacing(8)

        # 1. Hero 4-Gauge Cockpit Row
        dials_card = make_mantle_card(radius=12, border_hex=T.MAUVE, border_alpha=0.38)
        dl = QHBoxLayout(dials_card)
        dl.setContentsMargins(10, 8, 10, 8)
        dl.setSpacing(6)

        self._g_cpu = ArcGaugeWidget("CPU", T.PINK, T.MAUVE, size=128)
        self._g_gpu = ArcGaugeWidget("GPU", T.MAUVE, T.BLUE, size=128)
        self._g_vram = ArcGaugeWidget("VRAM", T.PEACH, T.PINK, size=128)
        self._g_ram = ArcGaugeWidget("RAM", T.TEAL, T.GREEN, size=128)
        for g in (self._g_cpu, self._g_gpu, self._g_vram, self._g_ram):
            dl.addWidget(g, 1, Qt.AlignmentFlag.AlignCenter)
        root.addWidget(dials_card)

        # 2. Synchronized Dual-Channel + RAM Waveform
        wave_card = make_mantle_card(radius=11)
        wl = QVBoxLayout(wave_card)
        wl.setContentsMargins(10, 7, 10, 8)
        wl.setSpacing(4)

        wh = QHBoxLayout()
        self._wave_title = QLabel(I.tr("gauges.trend"))
        self._wave_title.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:12px; border:none; background:transparent;")
        self._wave_meta = QLabel("P:--G E:--G · CTX --k/s · IRQ --k/s")
        self._wave_meta.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        wleg = QLabel(
            f"<span style='color:{T.PINK}'>━ CPU</span>  "
            f"<span style='color:{T.MAUVE}'>━ GPU</span>  "
            f"<span style='color:{T.TEAL}'>━ RAM</span>"
        )
        wleg.setStyleSheet("font-size:11px; border:none; background:transparent;")
        wh.addWidget(self._wave_title)
        wh.addWidget(self._wave_meta)
        wh.addStretch(1)
        wh.addWidget(wleg)
        wl.addLayout(wh)

        self._wave = AreaChartWidget(height=74, min_val=0.0, max_val=100.0)
        wl.addWidget(self._wave)
        root.addWidget(wave_card)

        # 3. Bottom 3-Column Telemetry Pods (NVMe / Network / Top 3 Procs)
        pods = QHBoxLayout()
        pods.setSpacing(8)

        # Pod 1: NVMe Disk
        p_dsk = make_mantle_card(radius=10)
        pdl = QVBoxLayout(p_dsk)
        pdl.setContentsMargins(10, 7, 10, 8)
        pdl.setSpacing(4)
        self._dsk_title = QLabel(I.tr("gauges.disk"))
        self._dsk_title.setStyleSheet(f"color:{T.YELLOW}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        self._dsk_rw = QLabel("R -- · W --")
        self._dsk_rw.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:11.5px; border:none; background:transparent;")
        self._dsk_sub = QLabel("--")
        self._dsk_sub.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._dsk_part_lbl = QLabel("C: --%  D: --%")
        self._dsk_part_lbl.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
        self._dsk_bar = StackedBarWidget(height=5, radius=2.5)
        for w in (self._dsk_title, self._dsk_rw, self._dsk_sub, self._dsk_part_lbl, self._dsk_bar):
            pdl.addWidget(w)
        pods.addWidget(p_dsk, 1)

        # Pod 2: Network
        p_net = make_mantle_card(radius=10)
        pnl = QVBoxLayout(p_net)
        pnl.setContentsMargins(10, 7, 10, 8)
        pnl.setSpacing(4)
        self._net_title = QLabel("● Network")
        self._net_title.setStyleSheet(f"color:{T.BLUE}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        self._net_spd = QLabel("↓--  ↑--")
        self._net_spd.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:11.5px; border:none; background:transparent;")
        self._net_sub = QLabel("Ping --ms · TCP --")
        self._net_sub.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        self._net_tot = QLabel("--")
        self._net_tot.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11px; border:none; background:transparent;")
        self._net_spark = AreaChartWidget(height=18, auto_scale=True, show_grid=False, line_width=1.4)
        for w in (self._net_title, self._net_spd, self._net_sub, self._net_tot, self._net_spark):
            pnl.addWidget(w)
        pods.addWidget(p_net, 1)

        # Pod 3: Top 3 Hot Processes & System
        p_sys = make_mantle_card(radius=10)
        psl = QVBoxLayout(p_sys)
        psl.setContentsMargins(10, 7, 10, 8)
        psl.setSpacing(3)
        self._sys_title = QLabel(I.tr("gauges.top3"))
        self._sys_title.setStyleSheet(f"color:{T.GREEN}; font-weight:700; font-size:11.5px; border:none; background:transparent;")
        psl.addWidget(self._sys_title)
        self._top_rows: list[QLabel] = []
        for idx in range(3):
            lbl = QLabel("--")
            col = T.TEXT if idx == 0 else T.SUBTEXT1
            lbl.setStyleSheet(f"color:{col}; font-size:11px; border:none; background:transparent;")
            psl.addWidget(lbl)
            self._top_rows.append(lbl)
        self._sys_foot = QLabel("--")
        self._sys_foot.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
        psl.addWidget(self._sys_foot)
        pods.addWidget(p_sys, 1)

        root.addLayout(pods)

    def retranslate_ui(self) -> None:
        self._wave_title.setText(I.tr("gauges.trend"))
        self._dsk_title.setText(I.tr("gauges.disk"))
        self._sys_title.setText(I.tr("gauges.top3"))
        if self._last_snap is not None:
            self.update_snapshot(self._last_snap)

    def update_snapshot(self, s: TelemetrySnapshot) -> None:
        self._last_snap = s
        c_t = f"{s.cpu_temp_c:.0f}°C" if s.cpu_temp_c is not None else "--°C"
        g_t = f"{s.dgpu_temp_c:.0f}°C" if s.dgpu_temp_c is not None else "--°C"

        # 4 Arc Gauges
        cpu_alert = T.RED if (s.cpu_total >= 88 or (s.cpu_temp_c is not None and s.cpu_temp_c >= 84)) else None
        self._g_cpu.set_reading(
            s.cpu_total,
            f"{s.cpu_total:.0f}%",
            c_t,
            f"{s.p_ghz:.1f}/{s.e_ghz:.1f}G" if s.e_core_threads else f"{s.cpu_ghz:.1f}GHz",
            alert_hex=cpu_alert,
        )

        gpu_pct = s.dgpu_util if s.dgpu_available else s.igpu_util
        gpu_alert = T.RED if (gpu_pct >= 90 or (s.dgpu_temp_c is not None and s.dgpu_temp_c >= 82)) else None
        pwr_s = f"{s.dgpu_power_w:.0f}W" if s.dgpu_power_w is not None else "--W"
        self._g_gpu.set_reading(
            gpu_pct,
            f"{gpu_pct:.0f}%",
            g_t if s.dgpu_available else "iGPU",
            f"{pwr_s} · {s.dgpu_clock_mhz}M" if s.dgpu_available else I.tr("gauges.shared", gb=s.igpu_shared_gb),
            alert_hex=gpu_alert,
        )

        v_pct = (s.dgpu_vram_used_gb / s.dgpu_vram_total_gb * 100.0) if s.dgpu_vram_total_gb > 0 else 0.0
        self._g_vram.set_reading(
            v_pct,
            f"{v_pct:.0f}%",
            f"{s.dgpu_vram_used_gb:.1f}/{s.dgpu_vram_total_gb:.0f}G" if s.dgpu_available else "--",
            f"{s.dgpu_mem_clock_mhz}M · {s.dgpu_pstate}" if s.dgpu_available else "N/A",
            alert_hex=T.RED if v_pct >= 90 else None,
        )

        self._g_ram.set_reading(
            s.ram_pct,
            f"{s.ram_pct:.0f}%",
            f"{s.ram_used_gb:.1f}/{s.ram_total_gb:.0f}G",
            I.tr("gauges.ram_foot", stby=s.ram_standby_gb, com=s.ram_commit_gb),
            alert_hex=T.PEACH if s.ram_pct >= 88 else None,
        )

        # Waveform
        self._wave_meta.setText(
            f"{s.cpu_short} · CTX {s.ctx_switches_k:.0f}k/s · IRQ {s.interrupts_k:.0f}k/s"
        )
        self._wave.set_series([
            (s.hist_cpu, T.PINK, 0.22),
            (s.hist_gpu, T.MAUVE, 0.16),
            (s.hist_ram, T.TEAL, 0.0),
        ])

        # Pod 1: Disk
        self._dsk_rw.setText(
            f"<span style='color:{T.GREEN}'>R {T.format_disk_rate(s.disk_read_bps)}</span>"
            f"  <span style='color:{T.PEACH}'>W {T.format_disk_rate(s.disk_write_bps)}</span>"
        )
        self._dsk_sub.setText(I.tr("gauges.disk_sub", act=s.disk_active_pct, lat=s.disk_latency_ms, iops=s.disk_read_iops + s.disk_write_iops))
        self._dsk_part_lbl.setText("  ".join(f"{p.mount}{p.percent:.0f}%" for p in s.partitions[:3]) or "--")
        top_part_pct = (s.partitions[0].percent / 100.0) if s.partitions else 0.0
        self._dsk_bar.set_segments([(top_part_pct, T.BLUE)])

        # Pod 2: Net
        self._net_title.setText(f"● {s.net_iface[:10]} {s.net_link_mbps}M" if s.net_link_mbps else f"● {s.net_iface[:12]}")
        self._net_spd.setText(
            f"<span style='color:{T.TEAL}'>↓{T.format_net_rate(s.net_down_bps)}</span>"
            f"  <span style='color:{T.PINK}'>↑{T.format_net_rate(s.net_up_bps)}</span>"
        )
        ping_s = f"{s.net_ping_ms:.0f}ms" if s.net_ping_ms is not None else "--ms"
        self._net_sub.setText(f"Ping {ping_s} · TCP {s.net_tcp_conns}")
        self._net_tot.setText(I.tr("gauges.net_tot", rx=s.net_rx_total_gb, tx=s.net_tx_total_gb))
        self._net_spark.set_series([(s.hist_net_dn, T.TEAL, 0.25), (s.hist_net_up, T.PINK, 0.14)])

        # Pod 3: Top 3 Processes
        top3 = sorted(s.processes, key=lambda x: x.cpu_pct, reverse=True)[:3]
        for idx, lbl in enumerate(self._top_rows):
            if idx < len(top3):
                pr = top3[idx]
                nm = pr.name if len(pr.name) <= 13 else pr.name[:12] + "…"
                lbl.setText(f"{nm:<13} {pr.cpu_pct:4.1f}%  {pr.mem_gb:.1f}G")
            else:
                lbl.setText("--")
        self._sys_foot.setText(I.tr("gauges.foot", up=T.format_uptime(s.uptime_sec), procs=s.proc_count))
