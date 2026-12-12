"""Custom high-DPI QPainter widgets styled in Catppuccin Macchiato."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from . import i18n as I
from . import theme as T
from .telemetry import ProcessMetric


class AreaChartWidget(QWidget):
    """Smooth high-DPI multi-series area/line chart (also works as compact sparkline)."""

    def __init__(
        self,
        height: int = 64,
        min_val: float = 0.0,
        max_val: float = 100.0,
        auto_scale: bool = False,
        show_grid: bool = True,
        line_width: float = 1.8,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._series: list[tuple[list[float], str, float]] = []  # (values, hex_color, fill_alpha)
        self._min_val = min_val
        self._max_val = max_val
        self._auto_scale = auto_scale
        self._show_grid = show_grid
        self._line_width = line_width
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_series(self, series: list[tuple[list[float], str, float]]) -> None:
        self._series = series
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = float(self.width())
        h = float(self.height())
        if w <= 4 or h <= 4:
            return

        # Subtle background & grid
        if self._show_grid:
            grid_pen = QPen(T.qcolor(T.SURFACE1, 110), 1.0, Qt.PenStyle.DashLine)
            p.setPen(grid_pen)
            for r in (0.25, 0.5, 0.75):
                y = round(h * r) + 0.5
                p.drawLine(QPointF(0, y), QPointF(w, y))

        if not self._series:
            return

        min_v = self._min_val
        max_v = self._max_val
        if self._auto_scale:
            peak = 64.0
            for vals, _, _ in self._series:
                if vals:
                    peak = max(peak, max(vals))
            max_v = peak * 1.18
            min_v = 0.0

        span = max(1e-6, max_v - min_v)
        pad_y = 3.0

        for vals, hex_col, fill_alpha in self._series:
            n = len(vals)
            if n < 2:
                continue
            step_x = (w - 4.0) / max(1, n - 1)
            pts: list[QPointF] = []
            for i, v in enumerate(vals):
                norm = max(0.0, min(1.0, (v - min_v) / span))
                x = 2.0 + i * step_x
                y = (h - pad_y) - norm * (h - pad_y * 2.0)
                pts.append(QPointF(x, y))

            line_path = QPainterPath(pts[0])
            for pt in pts[1:]:
                line_path.lineTo(pt)

            if fill_alpha > 0.0:
                area_path = QPainterPath(line_path)
                area_path.lineTo(QPointF(pts[-1].x(), h - 1.0))
                area_path.lineTo(QPointF(pts[0].x(), h - 1.0))
                area_path.closeSubpath()
                grad = QLinearGradient(0, 0, 0, h)
                c_top = T.qcolor(hex_col, int(255 * fill_alpha))
                c_bot = T.qcolor(hex_col, 8)
                grad.setColorAt(0.0, c_top)
                grad.setColorAt(1.0, c_bot)
                p.fillPath(area_path, QBrush(grad))

            p.setBrush(Qt.BrushStyle.NoBrush)
            pen = QPen(T.qcolor(hex_col, 245), self._line_width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawPath(line_path)

            # Glow dot on latest sample (only for non-tiny charts)
            if self._show_grid and h >= 44:
                last = pts[-1]
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(T.qcolor(hex_col, 90))
                p.drawEllipse(last, 4.5, 4.5)
                p.setBrush(T.qcolor(hex_col, 255))
                p.drawEllipse(last, 2.3, 2.3)


class PixelBlockChartWidget(QWidget):
    """Retro btop-inspired segmented pixel-block histogram for Mode B (Orbital CRT)."""

    def __init__(self, height: int = 80, bars: int = 26, parent=None) -> None:
        super().__init__(parent)
        self._values: list[float] = []
        self._bars = bars
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_values(self, vals: list[float]) -> None:
        self._values = vals[-self._bars :] if vals else []
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        w = float(self.width())
        h = float(self.height())
        if w <= 8 or h <= 8:
            return

        # Dashed center line
        p.setPen(QPen(T.qcolor(T.SURFACE1, 130), 1.0, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(0, round(h * 0.5) + 0.5), QPointF(w, round(h * 0.5) + 0.5))

        if not self._values:
            return

        n = self._bars
        vals = ([0.0] * max(0, n - len(self._values))) + self._values
        gap = 2.0
        col_w = max(2.0, (w - gap * (n - 1)) / n)
        seg_h = 4.0
        seg_gap = 2.0
        max_segs = max(2, int(h // (seg_h + seg_gap)))

        p.setPen(Qt.PenStyle.NoPen)
        for i, v in enumerate(vals):
            x = i * (col_w + gap)
            active = max(1, round((max(0.0, min(100.0, v)) / 100.0) * max_segs)) if v > 0.4 else 0
            for s in range(active):
                ratio = (s + 1) / max_segs
                if ratio > 0.82:
                    col = T.RED
                elif ratio > 0.64:
                    col = T.PEACH
                elif ratio > 0.44:
                    col = T.MAUVE
                else:
                    col = T.PINK
                y = h - (s + 1) * (seg_h + seg_gap) + seg_gap
                p.setBrush(T.qcolor(col, 235))
                p.drawRect(QRectF(x, y, col_w, seg_h))


class HybridThreadGridWidget(QWidget):
    """Interactive P-Core / E-Core micro-bar matrix with live hover tooltips."""

    def __init__(self, rows: int = 2, cols: int = 16, height: int = 40, parent=None) -> None:
        super().__init__(parent)
        self._rows = rows
        self._cols = cols
        self._values: list[float] = [0.0] * (rows * cols)
        self._is_p: list[bool] = [True] * (rows * cols)
        self._labels: list[str] = [f"T{i}" for i in range(rows * cols)]
        self.setFixedHeight(height)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_threads(self, values: list[float], is_p_flags: list[bool], labels: list[str] | None = None) -> None:
        self._values = list(values)
        self._is_p = list(is_p_flags)
        if labels is not None:
            self._labels = list(labels)
        else:
            self._labels = [
                f"{'P-T' if (i < len(is_p_flags) and is_p_flags[i]) else 'E-T'}{i}"
                for i in range(len(values))
            ]
        # Auto-adjust grid if thread count differs
        total = max(1, len(values))
        if self._rows == 2 and total > 16:
            self._cols = (total + 1) // 2
        elif self._rows == 1:
            self._cols = total
        self.update()

    def _cell_index_at(self, pos: QPointF) -> int:
        w = max(1.0, float(self.width()))
        h = max(1.0, float(self.height()))
        col = int(pos.x() / (w / max(1, self._cols)))
        row = int(pos.y() / (h / max(1, self._rows)))
        col = max(0, min(self._cols - 1, col))
        row = max(0, min(self._rows - 1, row))
        idx = row * self._cols + col
        return idx if idx < len(self._values) else -1

    def mouseMoveEvent(self, event) -> None:
        idx = self._cell_index_at(event.position())
        if idx >= 0:
            lbl = self._labels[idx] if idx < len(self._labels) else f"T{idx}"
            QToolTip.showText(event.globalPosition().toPoint(), f"{lbl}: {self._values[idx]:.1f}%", self)
        super().mouseMoveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = float(self.width())
        h = float(self.height())
        if not self._values or w <= 4 or h <= 4:
            return

        gap_x = 3.0
        gap_y = 4.0
        cell_w = max(3.0, (w - gap_x * (self._cols - 1)) / self._cols)
        cell_h = max(4.0, (h - gap_y * (self._rows - 1)) / self._rows)

        p.setPen(Qt.PenStyle.NoPen)
        for idx, val in enumerate(self._values):
            r = idx // self._cols
            c = idx % self._cols
            if r >= self._rows:
                break
            x = c * (cell_w + gap_x)
            y = r * (cell_h + gap_y)
            track = QRectF(x, y, cell_w, cell_h)
            p.setBrush(T.qcolor(T.SURFACE1, 125))
            p.drawRoundedRect(track, 2.0, 2.0)

            pct = max(0.0, min(100.0, val))
            fill_h = max(2.0, cell_h * (pct / 100.0)) if pct > 0.5 else 0.0
            if fill_h > 0:
                is_p = self._is_p[idx] if idx < len(self._is_p) else True
                col = T.thread_color(pct, is_p)
                p.setBrush(T.qcolor(col, 240))
                p.drawRoundedRect(QRectF(x, y + (cell_h - fill_h), cell_w, fill_h), 2.0, 2.0)


class StackedBarWidget(QWidget):
    """Smooth rounded horizontal multi-segment or gradient progress bar."""

    def __init__(self, height: int = 8, radius: float = 4.0, parent=None) -> None:
        super().__init__(parent)
        self._segments: list[tuple[float, str]] = []  # (fraction 0..1, hex_color)
        self._gradient: tuple[float, str, str] | None = None
        self._radius = radius
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_segments(self, segments: list[tuple[float, str]]) -> None:
        self._gradient = None
        self._segments = segments
        self.update()

    def set_gradient(self, fraction: float, start_hex: str, end_hex: str) -> None:
        self._segments = []
        self._gradient = (max(0.0, min(1.0, fraction)), start_hex, end_hex)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = float(self.width())
        h = float(self.height())
        if w <= 2 or h <= 2:
            return

        clip_path = QPainterPath()
        clip_path.addRoundedRect(QRectF(0, 0, w, h), self._radius, self._radius)
        p.setClipPath(clip_path)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(T.qcolor(T.SURFACE1, 130))
        p.drawRect(QRectF(0, 0, w, h))

        if self._gradient is not None:
            frac, c1, c2 = self._gradient
            fw = w * frac
            if fw > 0.5:
                grad = QLinearGradient(0, 0, w, 0)
                grad.setColorAt(0.0, T.qcolor(c1))
                grad.setColorAt(1.0, T.qcolor(c2))
                p.setBrush(QBrush(grad))
                p.drawRect(QRectF(0, 0, fw, h))
        else:
            x = 0.0
            for frac, hex_col in self._segments:
                fw = w * max(0.0, min(1.0, frac))
                if x + fw > w:
                    fw = max(0.0, w - x)
                if fw > 0.5:
                    p.setBrush(T.qcolor(hex_col, 240))
                    p.drawRect(QRectF(x, 0, fw, h))
                    x += fw


class ScanlineOverlayWidget(QWidget):
    """Optional subtle CRT scanlines overlay for Mode B (completely mouse-transparent)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._enabled = True

    def set_scanlines_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self.setVisible(enabled)
        self.update()

    def paintEvent(self, event) -> None:
        if not self._enabled:
            return
        p = QPainter(self)
        pen = QPen(QColor(18, 19, 30, 44) if T.IS_DARK else QColor(76, 79, 105, 18), 1.0)
        p.setPen(pen)
        w = self.width()
        for y in range(0, self.height(), 3):
            p.drawLine(0, y, w, y)


class ProcessTableWidget(QWidget):
    """Lightweight Catppuccin sortable top-process list (shared across Mode A/B/C)."""

    sort_changed = Signal(str)

    def __init__(self, max_rows: int = 5, show_pid: bool = False, parent=None) -> None:
        super().__init__(parent)
        self._max_rows = max_rows
        self._show_pid = show_pid
        self._sort_by = "cpu"
        self._row_labels: list[tuple[QLabel | None, QLabel, QLabel, QLabel, QLabel, QLabel]] = []
        self._row_style_cache: dict[int, tuple] = {}
        self._sort_btns: dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)

        # Header + sort selector bar
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(4)

        self._title_lbl = QLabel(I.tr("proc.title"))
        self._title_lbl.setStyleSheet(f"color:{T.TEXT}; font-weight:600; font-size:12px; border:none; background:transparent;")
        hdr.addWidget(self._title_lbl)
        hdr.addStretch(1)

        for key, text in (("cpu", "CPU"), ("mem", "MEM"), ("gpu", "GPU"), ("disk", "DSK")):
            btn = QPushButton(text)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(20)
            btn.clicked.connect(lambda _=False, k=key: self._on_click_sort(k))
            self._sort_btns[key] = btn
            hdr.addWidget(btn)
        root.addLayout(hdr)

        # Column headers
        col_row = QHBoxLayout()
        col_row.setContentsMargins(2, 0, 2, 2)
        col_row.setSpacing(6)
        col_style = f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;"
        if self._show_pid:
            l_pid = QLabel("PID")
            l_pid.setFixedWidth(48)
            l_pid.setStyleSheet(col_style)
            col_row.addWidget(l_pid)
        self._col_name = QLabel(I.tr("proc.col.name"))
        self._col_name.setStyleSheet(col_style)
        col_row.addWidget(self._col_name, 1)

        self._col_cpu = QLabel("CPU%")
        self._col_mem = QLabel(I.tr("proc.col.mem"))
        self._col_gpu = QLabel("GPU%")
        self._col_disk = QLabel(I.tr("proc.col.disk"))
        for lbl, w in ((self._col_cpu, 44), (self._col_mem, 54), (self._col_gpu, 42), (self._col_disk, 52)):
            lbl.setFixedWidth(w)
            lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lbl.setStyleSheet(col_style)
            col_row.addWidget(lbl)
        root.addLayout(col_row)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{T.rgba_str(T.SURFACE2, 0.45)}; border:none;")
        root.addWidget(sep)

        # Fixed pool of row widgets (zero dynamic allocation per tick!)
        for _ in range(self._max_rows):
            rw = QWidget()
            rw.setStyleSheet("background:transparent; border:none;")
            rl = QHBoxLayout(rw)
            rl.setContentsMargins(2, 1, 2, 1)
            rl.setSpacing(6)
            pid_l = None
            if self._show_pid:
                pid_l = QLabel("--")
                pid_l.setFixedWidth(48)
                pid_l.setStyleSheet(f"color:{T.OVERLAY0}; font-size:11.5px; border:none; background:transparent;")
                rl.addWidget(pid_l)
            name_l = QLabel("--")
            name_l.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            name_l.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11.5px; border:none; background:transparent;")
            rl.addWidget(name_l, 1)

            cpu_l = QLabel("--")
            mem_l = QLabel("--")
            gpu_l = QLabel("--")
            dsk_l = QLabel("--")
            for lbl, w in ((cpu_l, 44), (mem_l, 54), (gpu_l, 42), (dsk_l, 52)):
                lbl.setFixedWidth(w)
                lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11.5px; border:none; background:transparent;")
                rl.addWidget(lbl)
            root.addWidget(rw)
            self._row_labels.append((pid_l, name_l, cpu_l, mem_l, gpu_l, dsk_l))

        self.set_sort_by("cpu")

    def set_title(self, text: str) -> None:
        self._title_lbl.setText(text)

    def retranslate_ui(self) -> None:
        self._col_name.setText(I.tr("proc.col.name"))
        self._col_mem.setText(I.tr("proc.col.mem"))
        self._col_disk.setText(I.tr("proc.col.disk"))

    def _on_click_sort(self, key: str) -> None:
        self.set_sort_by(key)
        self.sort_changed.emit(key)

    def set_sort_by(self, key: str) -> None:
        self._sort_by = key
        for k, btn in self._sort_btns.items():
            if k == key:
                btn.setStyleSheet(
                    f"QPushButton {{ background:{T.rgba_str(T.PINK, 0.18)}; color:{T.PINK}; "
                    f"border:1px solid {T.rgba_str(T.PINK, 0.55)}; border-radius:4px; "
                    f"padding:0 6px; font-size:11px; font-weight:600; }}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton {{ background:{T.rgba_str(T.MANTLE, 0.6)}; color:{T.SUBTEXT0}; "
                    f"border:1px solid {T.rgba_str(T.SURFACE2, 0.4)}; border-radius:4px; "
                    f"padding:0 6px; font-size:11px; }}"
                    f"QPushButton:hover {{ color:{T.TEXT}; background:{T.rgba_str(T.SURFACE0, 0.75)}; }}"
                )

    def update_processes(self, procs: list[ProcessMetric]) -> None:
        key_fn = {
            "cpu": lambda p: p.cpu_pct,
            "mem": lambda p: p.mem_gb,
            "gpu": lambda p: p.gpu_pct,
            "disk": lambda p: p.disk_mbps,
        }.get(self._sort_by, lambda p: p.cpu_pct)

        ranked = sorted(procs, key=key_fn, reverse=True)[: self._max_rows]
        for idx, (pid_l, name_l, cpu_l, mem_l, gpu_l, dsk_l) in enumerate(self._row_labels):
            if idx < len(ranked):
                pr = ranked[idx]
                is_top = idx == 0
                base_col = T.TEXT if is_top else T.SUBTEXT1
                wt = "font-weight:600;" if is_top else ""
                if pid_l is not None:
                    pid_l.setText(str(pr.pid))
                name_l.setText(pr.name)
                name_l.setToolTip(f"{pr.name} (PID {pr.pid})")

                c_col = T.PINK if pr.cpu_pct >= 20.0 else base_col
                m_col = T.TEAL if pr.mem_gb >= 2.0 else base_col
                g_col = T.MAUVE if pr.gpu_pct >= 15.0 else base_col
                d_col = T.YELLOW if pr.disk_mbps >= 10.0 else base_col

                cpu_l.setText(f"{pr.cpu_pct:.1f}")
                mem_l.setText(f"{pr.mem_gb:.2f}G" if pr.mem_gb >= 1.0 else f"{int(pr.mem_gb * 1024)}M")
                gpu_l.setText(f"{pr.gpu_pct:.0f}%" if pr.gpu_pct >= 0.5 else "0%")
                dsk_l.setText(f"{pr.disk_mbps:.1f}M" if pr.disk_mbps >= 0.1 else "0M")

                # Only reparse QSS when a row's colors/weight actually change (zero overhead per tick!)
                style_sig = (is_top, c_col, m_col, g_col, d_col)
                if self._row_style_cache.get(idx) != style_sig:
                    self._row_style_cache[idx] = style_sig
                    name_l.setStyleSheet(f"color:{base_col}; font-size:11.5px; {wt} border:none; background:transparent;")
                    cpu_l.setStyleSheet(f"color:{c_col}; font-size:11.5px; {wt} border:none; background:transparent;")
                    mem_l.setStyleSheet(f"color:{m_col}; font-size:11.5px; {wt} border:none; background:transparent;")
                    gpu_l.setStyleSheet(f"color:{g_col}; font-size:11.5px; {wt} border:none; background:transparent;")
                    dsk_l.setStyleSheet(f"color:{d_col}; font-size:11.5px; {wt} border:none; background:transparent;")
            else:
                if pid_l is not None:
                    pid_l.setText("")
                name_l.setText("")
                cpu_l.setText("")
                mem_l.setText("")
                gpu_l.setText("")
                dsk_l.setText("")


def make_mantle_card(radius: int = 11, border_hex: str | None = None, border_alpha: float = 0.42) -> QFrame:
    card = QFrame()
    card.setObjectName("CatMantleCard")
    b_hex = border_hex if border_hex is not None else T.SURFACE2
    card.setStyleSheet(
        f"QFrame#CatMantleCard {{ background-color:{T.rgba_str(T.MANTLE, 0.86 if T.IS_DARK else 0.94)}; "
        f"border:1px solid {T.rgba_str(b_hex, border_alpha if T.IS_DARK else 0.65)}; "
        f"border-radius:{radius}px; }}"
    )
    return card


def make_pill_tile(title: str, value_color: str | None = None) -> tuple[QFrame, QLabel]:
    box = QFrame()
    box.setObjectName("CatPillTile")
    v_col = value_color if value_color is not None else T.TEXT
    box.setStyleSheet(
        f"QFrame#CatPillTile {{ background-color:{T.rgba_str(T.SURFACE0, 0.58 if T.IS_DARK else 0.72)}; "
        f"border:1px solid {T.rgba_str(T.OVERLAY0, 0.30 if T.IS_DARK else 0.42)}; border-radius:6px; }}"
    )
    lay = QVBoxLayout(box)
    lay.setContentsMargins(6, 4, 6, 4)
    lay.setSpacing(1)
    t_lbl = QLabel(title)
    t_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    t_lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
    v_lbl = QLabel("--")
    v_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    v_lbl.setStyleSheet(f"color:{v_col}; font-size:12px; font-weight:600; border:none; background:transparent;")
    lay.addWidget(t_lbl)
    lay.addWidget(v_lbl)
    box.title_label = t_lbl  # type: ignore[attr-defined]
    return box, v_lbl


def make_chip_button(text: str, active: bool = False) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    set_chip_button_active(btn, active)
    return btn


def set_chip_button_active(btn: QPushButton, active: bool) -> None:
    if active:
        btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.PINK, 0.18)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.6)}; border-radius:6px; "
            f"padding:2px 8px; font-size:11.5px; font-weight:600; }}"
        )
    else:
        btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.MANTLE, 0.65)}; color:{T.SUBTEXT0}; "
            f"border:1px solid {T.rgba_str(T.SURFACE2, 0.45)}; border-radius:6px; "
            f"padding:2px 8px; font-size:11.5px; }}"
            f"QPushButton:hover {{ color:{T.TEXT}; background:{T.rgba_str(T.SURFACE0, 0.8)}; }}"
        )


class ArcGaugeWidget(QWidget):
    """High-DPI 240-degree neon Catppuccin radial arc gauge for Mode D."""

    def __init__(
        self,
        title: str,
        start_hex: str | None = None,
        end_hex: str | None = None,
        size: int = 122,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._title = title
        self._start_hex = start_hex if start_hex is not None else T.PINK
        self._end_hex = end_hex if end_hex is not None else T.MAUVE
        self._value = 0.0
        self._center_text = "--%"
        self._sub_text = "--"
        self._foot_text = ""
        self._accent_override: str | None = None
        self.setFixedSize(size, size + 16)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_reading(
        self,
        percent: float,
        center_text: str,
        sub_text: str,
        foot_text: str = "",
        alert_hex: str | None = None,
    ) -> None:
        self._value = max(0.0, min(100.0, percent))
        self._center_text = center_text
        self._sub_text = sub_text
        self._foot_text = foot_text
        self._accent_override = alert_hex
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = float(self.width())
        dial = min(w - 10.0, float(self.height()) - 22.0)
        cx = w / 2.0
        cy = dial / 2.0 + 6.0
        radius = dial / 2.0 - 7.0
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)

        # 240-degree sweep: starts at 210 deg (bottom-left), sweeps clockwise (-240 deg)
        start_deg = 210.0
        span_deg = -240.0

        # Background track
        track_pen = QPen(T.qcolor(T.SURFACE1, 130), 8.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(track_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(arc_rect, int(start_deg * 16), int(span_deg * 16))

        # Active value arc with gradient & subtle glow
        if self._value > 0.3:
            c1 = self._accent_override or self._start_hex
            c2 = self._accent_override or self._end_hex
            sweep = span_deg * (self._value / 100.0)
            grad = QLinearGradient(arc_rect.left(), arc_rect.bottom(), arc_rect.right(), arc_rect.top())
            grad.setColorAt(0.0, T.qcolor(c1))
            grad.setColorAt(1.0, T.qcolor(c2))

            # Soft outer glow
            glow_pen = QPen(T.qcolor(c1, 55), 13.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(glow_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(sweep * 16))

            # Crisp neon arc
            val_pen = QPen(QBrush(grad), 8.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(val_pen)
            p.drawArc(arc_rect, int(start_deg * 16), int(sweep * 16))

        # Center Big Value
        p.setPen(T.qcolor(T.TEXT))
        f_big = T.make_mono_font(13.0, bold=True)
        p.setFont(f_big)
        p.drawText(QRectF(0, cy - 19, w, 24), Qt.AlignmentFlag.AlignCenter, self._center_text)

        # Center Sub-metric (Temp / GB)
        p.setPen(T.qcolor(self._accent_override or self._start_hex))
        f_sub = T.make_mono_font(8.5, bold=True)
        p.setFont(f_sub)
        p.drawText(QRectF(0, cy + 5, w, 16), Qt.AlignmentFlag.AlignCenter, self._sub_text)

        # Bottom Title
        p.setPen(T.qcolor(T.SUBTEXT1))
        f_title = T.make_mono_font(9.0, bold=True)
        p.setFont(f_title)
        p.drawText(QRectF(0, cy + radius - 6, w, 16), Qt.AlignmentFlag.AlignCenter, self._title)

        # Footer detail line
        if self._foot_text:
            p.setPen(T.qcolor(T.SUBTEXT0))
            f_foot = T.make_mono_font(7.8, bold=False)
            p.setFont(f_foot)
            p.drawText(QRectF(0, cy + radius + 9, w, 14), Qt.AlignmentFlag.AlignCenter, self._foot_text)


class KittyCompanionWidget(QWidget):
    """Interactive animated Catppuccin chibi kitty that reacts to CPU/GPU load, temp, and clicks!"""

    petted = Signal()

    def __init__(self, size: int = 56, parent=None) -> None:
        super().__init__(parent)
        self._size = size
        self._mood = "idle"  # 'idle' | 'active' | 'busy' | 'hot' | 'happy'
        self._phase = 0
        self._blink = False
        self._pet_ticks = 0
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(I.tr("kitty.tip"))
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._anim = QTimer(self)
        self._anim.setInterval(260)
        self._anim.timeout.connect(self._tick_anim)
        self._anim.start()

    def retranslate_ui(self) -> None:
        self.setToolTip(I.tr("kitty.tip"))

    def set_telemetry_mood(self, cpu_pct: float, gpu_pct: float, temp_c: float | None) -> None:
        if temp_c is not None and temp_c >= 82.0:
            self._mood = "hot"
        elif cpu_pct >= 65.0 or gpu_pct >= 72.0:
            self._mood = "busy"
        elif cpu_pct >= 22.0 or gpu_pct >= 28.0:
            self._mood = "active"
        else:
            self._mood = "idle"
        self.update()

    def _tick_anim(self) -> None:
        if not self.isVisible():
            return
        self._phase = (self._phase + 1) % 24
        self._blink = self._phase in (11,)
        if self._pet_ticks > 0:
            self._pet_ticks -= 1
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pet_ticks = 9  # ~2.3 seconds of happy hearts
            self.petted.emit()
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        s = self._size / 64.0
        p.scale(s, s)

        mood = "happy" if self._pet_ticks > 0 else self._mood
        bob = -1.6 if (self._phase % 4 in (1, 2) and mood in ("busy", "happy")) else (-0.8 if self._phase % 8 < 4 else 0.0)
        p.translate(0.0, bob)

        # Soft cosmic aura behind kitty
        aura_col = {
            "idle": T.BLUE,
            "active": T.PINK,
            "busy": T.MAUVE,
            "hot": T.RED,
            "happy": T.PINK,
        }.get(mood, T.PINK)
        aura = QRadialGradient(32, 34, 28)
        aura.setColorAt(0.0, T.qcolor(aura_col, 72))
        aura.setColorAt(1.0, T.qcolor(aura_col, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(aura))
        p.drawEllipse(QPointF(32, 34), 28, 28)

        # Ears + plump head
        ear_l = QPainterPath()
        ear_l.moveTo(14, 30)
        ear_l.quadTo(11, 11, 18, 10)
        ear_l.quadTo(25, 10, 29, 21)
        ear_l.closeSubpath()

        ear_r = QPainterPath()
        ear_r.moveTo(50, 30)
        ear_r.quadTo(53, 11, 46, 10)
        ear_r.quadTo(39, 10, 35, 21)
        ear_r.closeSubpath()

        head = QPainterPath()
        head.addEllipse(QRectF(12, 18, 40, 34))
        sil = head.united(ear_l).united(ear_r)

        fur_top = "#FFD6EA" if mood == "hot" else T.KITTY_TOP
        fur_bot = "#F5A0B8" if mood == "hot" else T.KITTY_BOT
        grad = QLinearGradient(32, 12, 32, 52)
        grad.setColorAt(0.0, QColor(fur_top))
        grad.setColorAt(1.0, QColor(fur_bot))
        p.setPen(QPen(T.qcolor(T.RED if mood == "hot" else T.MAUVE), 2.0))
        p.setBrush(QBrush(grad))
        p.drawPath(sil)

        # Inner ears
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T.KITTY_EAR))
        ie_l = QPainterPath()
        ie_l.moveTo(17, 25)
        ie_l.quadTo(16, 15, 20, 14)
        ie_l.quadTo(23, 14, 25, 21)
        ie_l.closeSubpath()
        ie_r = QPainterPath()
        ie_r.moveTo(47, 25)
        ie_r.quadTo(48, 15, 44, 14)
        ie_r.quadTo(41, 14, 39, 21)
        ie_r.closeSubpath()
        p.drawPath(ie_l)
        p.drawPath(ie_r)

        # Rosy cheeks
        p.setBrush(T.qcolor(T.RED, 145 if mood in ("happy", "hot") else 105))
        p.drawEllipse(QRectF(16, 36, 7, 4))
        p.drawEllipse(QRectF(41, 36, 7, 4))

        eye_col = QColor(T.KITTY_EYE)
        # Eyes by mood
        if mood == "happy":
            # Joyful ^ ^ curved eyes
            pen = QPen(eye_col, 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for ex in (23.0, 41.0):
                arc = QPainterPath()
                arc.moveTo(ex - 4, 34)
                arc.quadTo(ex, 28, ex + 4, 34)
                p.drawPath(arc)
        elif mood == "hot":
            # Flustered >< eyes + blue sweat drop
            pen = QPen(eye_col, 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(20, 30), QPointF(26, 33))
            p.drawLine(QPointF(26, 33), QPointF(20, 36))
            p.drawLine(QPointF(44, 30), QPointF(38, 33))
            p.drawLine(QPointF(38, 33), QPointF(44, 36))
            # Cute sweat drop
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(T.qcolor(T.BLUE))
            drop = QPainterPath()
            drop.moveTo(51, 20)
            drop.quadTo(55, 26, 51, 28)
            drop.quadTo(47, 26, 51, 20)
            p.drawPath(drop)
        elif self._blink or (mood == "idle" and self._phase % 16 in (6, 7)):
            # Cozy sleepy closed eyes
            pen = QPen(eye_col, 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(19, 33), QPointF(27, 33))
            p.drawLine(QPointF(37, 33), QPointF(45, 33))
        else:
            # Shiny anime eyes
            for ex in (23.0, 41.0):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(eye_col)
                p.drawEllipse(QPointF(ex, 33), 4.0, 4.4)
                p.setBrush(QColor("#FFFFFF"))
                p.drawEllipse(QPointF(ex - 1.3, 31.3), 1.5, 1.6)
                p.drawEllipse(QPointF(ex + 1.3, 34.6), 0.75, 0.75)
            if mood == "busy":
                # Determined little eyebrows
                pen = QPen(eye_col, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawLine(QPointF(19, 27), QPointF(26, 29))
                p.drawLine(QPointF(45, 27), QPointF(38, 29))

        # Cute ":3" mouth
        mpen = QPen(eye_col, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(mpen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        mp = QPainterPath()
        mp.moveTo(28.0, 39.5)
        mp.quadTo(30.0, 42.5, 32.0, 39.5)
        mp.quadTo(34.0, 42.5, 36.0, 39.5)
        p.drawPath(mp)

        # Floating heart when petted or tiny sparkle/zZz
        p.setFont(T.make_mono_font(8.5, bold=True))
        if mood == "happy":
            hy = 12.0 - (self._phase % 4) * 1.4
            p.setPen(T.qcolor(T.RED))
            p.drawText(QRectF(44, hy, 18, 14), Qt.AlignmentFlag.AlignCenter, "♥")
        elif mood == "idle" and self._phase % 8 < 4:
            p.setPen(T.qcolor(T.LAVENDER, 200))
            p.drawText(QRectF(46, 5, 16, 12), Qt.AlignmentFlag.AlignCenter, "✦")
        elif mood == "busy":
            p.setPen(T.qcolor(T.YELLOW))
            p.drawText(QRectF(46, 5, 16, 12), Qt.AlignmentFlag.AlignCenter, "⚡")
