"""Custom high-DPI QPainter widgets styled in Catppuccin Macchiato."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen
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
        pen = QPen(QColor(18, 19, 30, 44), 1.0)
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

        self._title_lbl = QLabel("进程排行")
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
        l_name = QLabel("进程名称")
        l_name.setStyleSheet(col_style)
        col_row.addWidget(l_name, 1)
        for text, w in (("CPU%", 44), ("内存", 54), ("GPU%", 42), ("磁盘", 52)):
            lbl = QLabel(text)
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


def make_mantle_card(radius: int = 11, border_hex: str = T.SURFACE2, border_alpha: float = 0.42) -> QFrame:
    card = QFrame()
    card.setObjectName("CatMantleCard")
    card.setStyleSheet(
        f"QFrame#CatMantleCard {{ background-color:{T.rgba_str(T.MANTLE, 0.80)}; "
        f"border:1px solid {T.rgba_str(border_hex, border_alpha)}; "
        f"border-radius:{radius}px; }}"
    )
    return card


def make_pill_tile(title: str, value_color: str = T.TEXT) -> tuple[QFrame, QLabel]:
    box = QFrame()
    box.setObjectName("CatPillTile")
    box.setStyleSheet(
        f"QFrame#CatPillTile {{ background-color:{T.rgba_str(T.SURFACE0, 0.55)}; "
        f"border:1px solid {T.rgba_str(T.OVERLAY0, 0.30)}; border-radius:6px; }}"
    )
    lay = QVBoxLayout(box)
    lay.setContentsMargins(6, 4, 6, 4)
    lay.setSpacing(1)
    t_lbl = QLabel(title)
    t_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    t_lbl.setStyleSheet(f"color:{T.SUBTEXT0}; font-size:11px; border:none; background:transparent;")
    v_lbl = QLabel("--")
    v_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    v_lbl.setStyleSheet(f"color:{value_color}; font-size:12px; font-weight:600; border:none; background:transparent;")
    lay.addWidget(t_lbl)
    lay.addWidget(v_lbl)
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
