"""Main frameless Catppuccin Macchiato floating window with 3 switchable UI modes, tray, and persistence."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
from pathlib import Path

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QBrush,
    QCursor,
    QIcon,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSlider,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from . import i18n as I
from . import theme as T
from .mode_dock import DockModeWidget
from .mode_drawer import DrawerModeWidget
from .mode_gauges import GaugesModeWidget
from .mode_hud import HudModeWidget
from .mode_island import IslandModeWidget
from .mode_orbital import OrbitalModeWidget
from .telemetry import TelemetrySnapshot, TelemetryWorker
from .widgets import HybridThreadGridWidget, KittyCompanionWidget
from .win_native import apply_win11_native_frame, set_click_through, set_window_topmost

MODES = ("dock", "orbital", "drawer", "gauges", "hud", "island")
MODE_SHORT_LABELS = {
    "dock": "A",
    "orbital": "B",
    "drawer": "C",
    "gauges": "D",
    "hud": "E",
    "island": "F",
}


def mode_label(mode: str) -> str:
    return I.tr(f"mode.{mode}")


def mode_menu_desc(mode: str) -> str:
    return I.tr(f"mode.menu.{mode}")

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"
ICON_PATH = Path(__file__).resolve().parent.parent / "assets" / "perflite_cat.ico"


def create_cat_tray_icon() -> QIcon:
    """Load the custom high-DPI Catppuccin space-kitty icon (with painted fallback)."""
    if ICON_PATH.exists():
        icon = QIcon(str(ICON_PATH))
        if not icon.isNull():
            return icon
    size = 64
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Rounded Base badge
    p.setBrush(T.qcolor(T.BASE))
    p.setPen(QPen(T.qcolor(T.MAUVE), 3.5))
    p.drawRoundedRect(QRectF(4, 4, size - 8, size - 8), 14, 14)

    # Cat ears & head silhouette in Sakura Pink
    cat = QPainterPath()
    cat.moveTo(16, 44)
    cat.lineTo(16, 20)
    cat.lineTo(26, 28)
    cat.lineTo(38, 28)
    cat.lineTo(48, 20)
    cat.lineTo(48, 44)
    cat.quadTo(32, 52, 16, 44)
    cat.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(T.qcolor(T.PINK))
    p.drawPath(cat)

    # Eyes in Base
    p.setBrush(T.qcolor(T.CRUST))
    p.drawEllipse(QRectF(23, 34, 5, 5))
    p.drawEllipse(QRectF(36, 34, 5, 5))
    p.end()
    return QIcon(pm)


def create_theme_swatch_icon(theme_id: str) -> QIcon:
    """Paint a crisp dual-tone color swatch circle representing a theme palette."""
    p_def = T.THEMES.get(theme_id, T.THEMES["macchiato"])
    size = 16
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(T.qcolor(str(p_def["BASE"])))
    p.setPen(QPen(T.qcolor(str(p_def["MAUVE"])), 2.0))
    p.drawEllipse(QRectF(1.5, 1.5, size - 3.0, size - 3.0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(T.qcolor(str(p_def["PINK"])))
    p.drawEllipse(QRectF(5.0, 5.0, 6.0, 6.0))
    p.end()
    return QIcon(pm)


class PerfMonitorWindow(QWidget):
    """Frameless native Windows 11 floating performance monitor with 6 UI modes & 6 color themes."""

    def __init__(
        self,
        initial_mode: str | None = None,
        initial_lang: str | None = None,
        initial_theme: str | None = None,
    ) -> None:
        super().__init__()
        self._cfg = self._load_config()
        lang_choice = initial_lang if initial_lang in ("zh", "en") else str(self._cfg.get("lang", "zh"))
        self._lang: str = I.set_lang(lang_choice)
        theme_choice = initial_theme if initial_theme in T.THEMES else str(self._cfg.get("theme", "macchiato"))
        self._theme: str = T.set_theme(theme_choice)
        app_inst = QApplication.instance()
        if app_inst is not None:
            app_inst.setStyleSheet(T.build_base_qss())
        self._mode: str = initial_mode if initial_mode in MODES else self._cfg.get("mode", "dock")
        self._alpha: float = float(self._cfg.get("alpha", 0.92))
        self._topmost: bool = bool(self._cfg.get("topmost", True))
        self._interval_ms: int = int(self._cfg.get("interval_ms", 1000))
        self._click_through: bool = False
        self._paused: bool = False
        self._sort_by: str = str(self._cfg.get("sort_by", "cpu"))
        self._is_moving: bool = False
        self._last_snap: TelemetrySnapshot | None = None
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self._save_config)

        self.setWindowTitle("PerfLite · Catppuccin Macchiato")
        self.setWindowIcon(create_cat_tray_icon())
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self._topmost:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        # IMPORTANT: Do NOT set Qt.WA_TranslucentBackground on Windows 11!
        # WA_TranslucentBackground forces legacy CPU UpdateLayeredWindow which stutters at ~15fps on 144Hz Win11.
        # Instead we use a native GPU hardware window + Win11 DWM rounded corners/border + GPU windowOpacity.
        self._apply_opacity()

        self._build_ui()
        self._setup_shortcuts()
        self._setup_tray()

        # Apply saved sub-states
        self._dock_view.set_mini_mode(bool(self._cfg.get("dock_mini", False)))
        self._drawer_view.set_drawer_open(bool(self._cfg.get("drawer_open", True)))
        self._hud_view.set_horizontal(bool(self._cfg.get("hud_horizontal", False)))
        self._island_view.set_expanded(bool(self._cfg.get("island_expanded", True)))
        self._sync_sort(self._sort_by)

        # Activate mode & position
        self.set_mode(self._mode, anchor_preserve=False)
        self._restore_position()

        # Start real-time hardware worker
        self._worker = TelemetryWorker(interval_ms=self._interval_ms, parent=self)
        self._worker.snapshot_ready.connect(self._on_snapshot)
        self._worker.start()

    # ------------------------------------------------------------------
    # Config Persistence
    # ------------------------------------------------------------------
    @staticmethod
    def _load_config() -> dict:
        if CONFIG_PATH.exists():
            try:
                return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_config(self) -> None:
        data = {
            "mode": self._mode,
            "lang": self._lang,
            "theme": self._theme,
            "alpha": round(self._alpha, 2),
            "topmost": self._topmost,
            "interval_ms": self._interval_ms,
            "sort_by": self._sort_by,
            "dock_mini": self._dock_view.is_mini(),
            "drawer_open": self._drawer_view.is_drawer_open(),
            "hud_horizontal": self._hud_view.is_horizontal(),
            "island_expanded": self._island_view.is_expanded(),
            "x": self.x(),
            "y": self.y(),
        }
        try:
            CONFIG_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _restore_position(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        if "x" in self._cfg and "y" in self._cfg:
            x = int(self._cfg["x"])
            y = int(self._cfg["y"])
            x = max(geo.left(), min(geo.right() - self.width(), x))
            y = max(geo.top(), min(geo.bottom() - self.height(), y))
            self.move(x, y)
        else:
            # Default: cleanly docked to right edge of desktop
            x = geo.right() - self.width() - 18
            y = geo.top() + 28
            self.move(max(geo.left(), x), max(geo.top(), y))

    # ------------------------------------------------------------------
    # UI Layout & Top Mode Switcher Chrome
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 2)
        outer.setSpacing(0)

        # --- Draggable Top Titlebar with Mode Switcher ---
        self._titlebar = QWidget()
        self._titlebar.setFixedHeight(34)
        self._titlebar.setCursor(Qt.CursorShape.OpenHandCursor)
        tl = QHBoxLayout(self._titlebar)
        tl.setContentsMargins(12, 5, 10, 3)
        tl.setSpacing(6)

        self._cat_badge = QLabel("(=^･ω･^=)")
        self._cat_badge.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:12px;")
        self._title_lbl = QLabel("PerfLite")
        self._title_lbl.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:12px;")
        self._bat_badge = QLabel("⚡100%")
        self._bat_badge.setStyleSheet(
            f"color:{T.GREEN}; background:{T.rgba_str(T.GREEN, 0.14)}; "
            f"border:1px solid {T.rgba_str(T.GREEN, 0.35)}; border-radius:8px; "
            f"padding:1px 6px; font-size:11px;"
        )
        tl.addWidget(self._cat_badge)
        tl.addWidget(self._title_lbl)
        tl.addWidget(self._bat_badge)
        tl.addStretch(1)

        # One-click Cycle Switcher Button + Adaptive Mode Selector (Dropdown on narrow / Pills on wide)
        self._cycle_btn = QPushButton("⇄")
        self._cycle_btn.setToolTip(I.tr("tip.cycle"))
        self._cycle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cycle_btn.setFixedSize(26, 22)
        self._cycle_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.MAUVE, 0.22)}; color:{T.MAUVE}; "
            f"border:1px solid {T.rgba_str(T.MAUVE, 0.55)}; border-radius:5px; font-weight:700; font-size:12px; }}"
            f"QPushButton:hover {{ background:{T.MAUVE}; color:{T.CRUST}; }}"
        )
        self._cycle_btn.clicked.connect(self.cycle_mode)
        tl.addWidget(self._cycle_btn)

        # Compact Dropdown Picker (shown on narrow modes so 340px-486px never clips!)
        self._mode_menu_btn = QPushButton(f"{mode_label(self._mode)} ▾")
        self._mode_menu_btn.setToolTip(I.tr("tip.mode_menu"))
        self._mode_menu_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mode_menu_btn.setFixedHeight(22)
        self._mode_menu_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.PINK, 0.20)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.62)}; border-radius:5px; "
            f"padding:0 8px; font-size:11px; font-weight:700; }}"
            f"QPushButton:hover {{ background:{T.rgba_str(T.PINK, 0.32)}; }}"
        )
        self._mode_menu_btn.clicked.connect(self._open_mode_picker_menu)
        tl.addWidget(self._mode_menu_btn)

        # Direct 6-Mode Pills (shown on wide modes >= 580px)
        self._mode_btns: dict[str, QPushButton] = {}
        for m in MODES:
            b = QPushButton(MODE_SHORT_LABELS[m])
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedHeight(22)
            b.clicked.connect(lambda _=False, mode=m: self.set_mode(mode))
            self._mode_btns[m] = b
            tl.addWidget(b)

        # Mode A Mini-Strip quick toggle
        self._dock_mini_btn = QPushButton(I.tr("btn.mini"))
        self._dock_mini_btn.setToolTip(I.tr("tip.mini"))
        self._dock_mini_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._dock_mini_btn.setFixedHeight(22)
        self._dock_mini_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.SURFACE0, 0.78)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.4)}; border-radius:5px; padding:0 7px; font-size:11px; }}"
            f"QPushButton:hover {{ background:{T.SURFACE1}; }}"
        )
        self._dock_mini_btn.clicked.connect(self._toggle_dock_mini)
        tl.addWidget(self._dock_mini_btn)

        # Quick 1-click EN/中 Language Toggle
        self._lang_btn = QPushButton(I.tr("btn.lang"))
        self._lang_btn.setToolTip(I.tr("tip.lang"))
        self._lang_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._lang_btn.setFixedSize(26, 22)
        self._lang_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.TEAL, 0.16)}; color:{T.TEAL}; "
            f"border:1px solid {T.rgba_str(T.TEAL, 0.45)}; border-radius:5px; font-weight:700; font-size:10.5px; }}"
            f"QPushButton:hover {{ background:{T.TEAL}; color:{T.CRUST}; }}"
        )
        self._lang_btn.clicked.connect(self.toggle_language)
        tl.addWidget(self._lang_btn)

        # Pin / Settings / Minimize to Tray / Close
        self._pin_btn = self._make_icon_btn("📌", I.tr("tip.pin"), self._toggle_topmost)
        self._cfg_btn = self._make_icon_btn("⚙", I.tr("tip.settings"), self._open_settings_menu)
        self._hide_btn = self._make_icon_btn("—", I.tr("tip.hide"), self.hide)
        self._close_btn = self._make_icon_btn("×", I.tr("tip.close"), self._quit_app, danger=True)
        for btn in (self._pin_btn, self._cfg_btn, self._hide_btn, self._close_btn):
            tl.addWidget(btn)

        outer.addWidget(self._titlebar)

        # --- Stacked 6 UI Modes ---
        self._stack = QStackedWidget()
        self._create_mode_views()
        outer.addWidget(self._stack)

        self._style_titlebar_chrome()

    def _create_mode_views(self) -> None:
        self._dock_view = DockModeWidget()
        self._orbital_view = OrbitalModeWidget()
        self._drawer_view = DrawerModeWidget()
        self._gauges_view = GaugesModeWidget()
        self._hud_view = HudModeWidget()
        self._island_view = IslandModeWidget()

        self._dock_view.layout_size_changed.connect(self._fit_window_size)
        self._drawer_view.layout_size_changed.connect(self._fit_window_size)
        self._hud_view.layout_size_changed.connect(self._on_hud_layout_changed)
        self._island_view.layout_size_changed.connect(self._fit_window_size)
        self._dock_view.sort_changed.connect(self._sync_sort)
        self._orbital_view.sort_changed.connect(self._sync_sort)
        self._drawer_view.sort_changed.connect(self._sync_sort)

        self._stack.addWidget(self._dock_view)     # 0: dock
        self._stack.addWidget(self._orbital_view)  # 1: orbital
        self._stack.addWidget(self._drawer_view)   # 2: drawer
        self._stack.addWidget(self._gauges_view)   # 3: gauges
        self._stack.addWidget(self._hud_view)      # 4: hud
        self._stack.addWidget(self._island_view)   # 5: island

    def _style_titlebar_chrome(self) -> None:
        self._cat_badge.setStyleSheet(f"color:{T.PINK}; font-weight:700; font-size:12px;")
        self._title_lbl.setStyleSheet(f"color:{T.TEXT}; font-weight:700; font-size:12px;")
        self._bat_badge.setStyleSheet(
            f"color:{T.GREEN}; background:{T.rgba_str(T.GREEN, 0.14)}; "
            f"border:1px solid {T.rgba_str(T.GREEN, 0.35)}; border-radius:8px; "
            f"padding:1px 6px; font-size:11px;"
        )
        self._cycle_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.MAUVE, 0.22)}; color:{T.MAUVE}; "
            f"border:1px solid {T.rgba_str(T.MAUVE, 0.55)}; border-radius:5px; font-weight:700; font-size:12px; }}"
            f"QPushButton:hover {{ background:{T.MAUVE}; color:{T.CRUST}; }}"
        )
        self._mode_menu_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.PINK, 0.20)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.62)}; border-radius:5px; "
            f"padding:0 8px; font-size:11px; font-weight:700; }}"
            f"QPushButton:hover {{ background:{T.rgba_str(T.PINK, 0.32)}; }}"
        )
        self._dock_mini_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.SURFACE0, 0.78)}; color:{T.PINK}; "
            f"border:1px solid {T.rgba_str(T.PINK, 0.4)}; border-radius:5px; padding:0 7px; font-size:11px; }}"
            f"QPushButton:hover {{ background:{T.SURFACE1}; }}"
        )
        self._lang_btn.setStyleSheet(
            f"QPushButton {{ background:{T.rgba_str(T.TEAL, 0.16)}; color:{T.TEAL}; "
            f"border:1px solid {T.rgba_str(T.TEAL, 0.45)}; border-radius:5px; font-weight:700; font-size:10.5px; }}"
            f"QPushButton:hover {{ background:{T.TEAL}; color:{T.CRUST}; }}"
        )
        for btn, danger in ((self._cfg_btn, False), (self._hide_btn, False), (self._close_btn, True)):
            hover_col = T.RED if danger else T.PINK
            btn.setStyleSheet(
                f"QPushButton {{ background:transparent; color:{T.SUBTEXT0}; border:none; border-radius:5px; font-size:12px; }}"
                f"QPushButton:hover {{ background:{T.rgba_str(T.SURFACE0, 0.85)}; color:{hover_col}; }}"
            )
        self._sync_pin_style()

    @staticmethod
    def _make_icon_btn(text: str, tip: str, slot, danger: bool = False) -> QPushButton:
        b = QPushButton(text)
        b.setToolTip(tip)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFixedSize(22, 22)
        hover_col = T.RED if danger else T.PINK
        b.setStyleSheet(
            f"QPushButton {{ background:transparent; color:{T.SUBTEXT0}; border:none; border-radius:5px; font-size:12px; }}"
            f"QPushButton:hover {{ background:{T.rgba_str(T.SURFACE0, 0.85)}; color:{hover_col}; }}"
        )
        b.clicked.connect(slot)
        return b

    def _sync_pin_style(self) -> None:
        if self._topmost:
            self._pin_btn.setStyleSheet(
                f"QPushButton {{ background:{T.rgba_str(T.PINK, 0.2)}; color:{T.PINK}; "
                f"border:1px solid {T.rgba_str(T.PINK, 0.5)}; border-radius:5px; font-size:11px; }}"
            )
        else:
            self._pin_btn.setStyleSheet(
                f"QPushButton {{ background:transparent; color:{T.OVERLAY0}; border:none; border-radius:5px; font-size:11px; }}"
                f"QPushButton:hover {{ background:{T.rgba_str(T.SURFACE0, 0.85)}; color:{T.TEXT}; }}"
            )

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+Tab"), self, activated=self.cycle_mode)
        QShortcut(QKeySequence("Tab"), self, activated=self.cycle_mode)
        for idx, mode in enumerate(MODES, start=1):
            QShortcut(QKeySequence(str(idx)), self, activated=lambda m=mode: self.set_mode(m))
        QShortcut(QKeySequence("M"), self, activated=self._toggle_collapse_current)
        QShortcut(QKeySequence("L"), self, activated=self.toggle_language)
        QShortcut(QKeySequence("K"), self, activated=self.cycle_theme)
        QShortcut(QKeySequence("T"), self, activated=self._toggle_topmost)
        QShortcut(QKeySequence("Space"), self, activated=self._toggle_pause)
        QShortcut(QKeySequence("Escape"), self, activated=self.hide)

    def _open_mode_picker_menu(self) -> None:
        menu = QMenu(self)
        for m in MODES:
            a = QAction(mode_menu_desc(m), menu)
            a.setCheckable(True)
            a.setChecked(m == self._mode)
            a.triggered.connect(lambda _=False, mode=m: self.set_mode(mode))
            menu.addAction(a)
        menu.exec(self._mode_menu_btn.mapToGlobal(QPoint(0, self._mode_menu_btn.height() + 4)))

    # ------------------------------------------------------------------
    # Live Theme Switching (6 Curated Themes, Zero Restart)
    # ------------------------------------------------------------------
    def cycle_theme(self) -> None:
        idx = (T.THEME_ORDER.index(self._theme) + 1) % len(T.THEME_ORDER)
        self.set_theme(T.THEME_ORDER[idx])

    def set_theme(self, theme_id: str) -> None:
        new_tid = T.set_theme(theme_id)
        self._theme = new_tid
        app_inst = QApplication.instance()
        if app_inst is not None:
            app_inst.setStyleSheet(T.build_base_qss())

        # Capture sub-view states before rebuilding themed mode widgets
        dock_mini = self._dock_view.is_mini()
        dock_wave = self._dock_view._show_cpu_wave
        orb_crt = self._orbital_view._crt_on
        drw_open = self._drawer_view.is_drawer_open()
        drw_tab = self._drawer_view._stack.currentIndex()
        hud_horiz = self._hud_view.is_horizontal()
        isl_exp = self._island_view.is_expanded()
        isl_pets = self._island_view._pet_count

        # Remove old mode views cleanly
        while self._stack.count() > 0:
            old_w = self._stack.widget(0)
            self._stack.removeWidget(old_w)
            old_w.deleteLater()

        # Rebuild all 6 mode views using updated palette tokens
        self._create_mode_views()
        self._dock_view.set_mini_mode(dock_mini)
        if dock_wave:
            self._dock_view._toggle_cpu_visual()
        if not orb_crt:
            self._orbital_view._toggle_crt()
        self._drawer_view.set_drawer_open(drw_open)
        self._drawer_view._select_tab(drw_tab)
        self._hud_view.set_horizontal(hud_horiz)
        self._island_view.set_expanded(isl_exp)
        self._island_view._pet_count = isl_pets
        self._dock_view.set_sort_by(self._sort_by)
        self._orbital_view.set_sort_by(self._sort_by)
        self._drawer_view.set_sort_by(self._sort_by)

        self._stack.setCurrentIndex(MODES.index(self._mode))
        self._style_titlebar_chrome()
        self._refresh_titlebar_chrome()

        for tid, act in self._tray_theme_acts.items():
            act.setChecked(tid == self._theme)

        if self._last_snap is not None:
            self._update_active_view(self._last_snap)

        self._fit_window_size()
        self._apply_native_effects()
        self.update()
        self._save_config()

    # ------------------------------------------------------------------
    # Live Language Switching (Chinese <-> English)
    # ------------------------------------------------------------------
    def toggle_language(self) -> None:
        self.set_language("en" if self._lang == "zh" else "zh")

    def set_language(self, lang: str) -> None:
        new_lang = I.set_lang(lang)
        self._lang = new_lang
        self._retranslate_all()
        self._save_config()

    def _retranslate_all(self) -> None:
        self._cycle_btn.setToolTip(I.tr("tip.cycle"))
        self._mode_menu_btn.setToolTip(I.tr("tip.mode_menu"))
        self._dock_mini_btn.setToolTip(I.tr("tip.mini"))
        self._lang_btn.setText(I.tr("btn.lang"))
        self._lang_btn.setToolTip(I.tr("tip.lang"))
        self._pin_btn.setToolTip(I.tr("tip.pin"))
        self._cfg_btn.setToolTip(I.tr("tip.settings"))
        self._hide_btn.setToolTip(I.tr("tip.hide"))
        self._close_btn.setToolTip(I.tr("tip.close"))
        self._title_lbl.setText(I.tr("title.paused") if self._paused else "PerfLite")

        # Retranslate tray actions
        self._tray_cycle_act.setText(I.tr("menu.cycle"))
        for m, act in self._tray_mode_acts.items():
            act.setText(mode_menu_desc(m))
        self._tray_lang_menu.setTitle(I.tr("menu.language"))
        self._tray_lang_zh.setText(I.tr("menu.lang.zh"))
        self._tray_lang_en.setText(I.tr("menu.lang.en"))
        self._tray_lang_zh.setChecked(self._lang == "zh")
        self._tray_lang_en.setChecked(self._lang == "en")
        self._tray_theme_menu.setTitle(I.tr("menu.theme"))
        for tid, act in self._tray_theme_acts.items():
            act.setText(I.tr(f"theme.{tid}"))
        self._tray_top_act.setText(I.tr("menu.topmost"))
        self._tray_ct_act.setText(I.tr("menu.click_through"))
        self._tray_pause_act.setText(I.tr("menu.pause"))
        self._tray_show_act.setText(I.tr("menu.show_hide"))
        self._tray_quit_act.setText(I.tr("menu.quit"))

        # Retranslate all 6 mode views
        self._dock_view.retranslate_ui()
        self._orbital_view.retranslate_ui()
        self._drawer_view.retranslate_ui()
        self._gauges_view.retranslate_ui()
        self._hud_view.retranslate_ui()
        self._island_view.retranslate_ui()

        self._refresh_titlebar_chrome()
        if self._last_snap is not None:
            self._update_active_view(self._last_snap)

    # ------------------------------------------------------------------
    # System Tray Icon & Context Menu
    # ------------------------------------------------------------------
    def _setup_tray(self) -> None:
        self._tray = QSystemTrayIcon(create_cat_tray_icon(), self)
        self._tray.setToolTip("PerfLite · Catppuccin Macchiato")
        self._tray.activated.connect(self._on_tray_activated)

        menu = QMenu()
        self._tray_cycle_act = QAction(I.tr("menu.cycle"), self)
        self._tray_cycle_act.triggered.connect(self.cycle_mode)
        menu.addAction(self._tray_cycle_act)
        menu.addSeparator()

        self._tray_mode_acts: dict[str, QAction] = {}
        for m in MODES:
            a = QAction(mode_menu_desc(m), self)
            a.setCheckable(True)
            a.triggered.connect(lambda _=False, mode=m: (self.show_and_raise(), self.set_mode(mode)))
            menu.addAction(a)
            self._tray_mode_acts[m] = a

        menu.addSeparator()

        self._tray_theme_menu = menu.addMenu(I.tr("menu.theme"))
        self._tray_theme_acts: dict[str, QAction] = {}
        for tid in T.THEME_ORDER:
            ta = QAction(create_theme_swatch_icon(tid), I.tr(f"theme.{tid}"), self)
            ta.setCheckable(True)
            ta.setChecked(self._theme == tid)
            ta.triggered.connect(lambda _=False, t=tid: self.set_theme(t))
            self._tray_theme_menu.addAction(ta)
            self._tray_theme_acts[tid] = ta

        self._tray_lang_menu = menu.addMenu(I.tr("menu.language"))
        self._tray_lang_zh = QAction(I.tr("menu.lang.zh"), self)
        self._tray_lang_zh.setCheckable(True)
        self._tray_lang_zh.setChecked(self._lang == "zh")
        self._tray_lang_zh.triggered.connect(lambda: self.set_language("zh"))
        self._tray_lang_en = QAction(I.tr("menu.lang.en"), self)
        self._tray_lang_en.setCheckable(True)
        self._tray_lang_en.setChecked(self._lang == "en")
        self._tray_lang_en.triggered.connect(lambda: self.set_language("en"))
        self._tray_lang_menu.addAction(self._tray_lang_zh)
        self._tray_lang_menu.addAction(self._tray_lang_en)

        self._tray_top_act = QAction(I.tr("menu.topmost"), self)
        self._tray_top_act.setCheckable(True)
        self._tray_top_act.setChecked(self._topmost)
        self._tray_top_act.triggered.connect(self._toggle_topmost)
        menu.addAction(self._tray_top_act)

        self._tray_ct_act = QAction(I.tr("menu.click_through"), self)
        self._tray_ct_act.setCheckable(True)
        self._tray_ct_act.setChecked(False)
        self._tray_ct_act.triggered.connect(self._toggle_click_through)
        menu.addAction(self._tray_ct_act)

        self._tray_pause_act = QAction(I.tr("menu.pause"), self)
        self._tray_pause_act.setCheckable(True)
        self._tray_pause_act.triggered.connect(self._toggle_pause)
        menu.addAction(self._tray_pause_act)

        menu.addSeparator()

        self._tray_show_act = QAction(I.tr("menu.show_hide"), self)
        self._tray_show_act.triggered.connect(self._toggle_visible)
        menu.addAction(self._tray_show_act)

        self._tray_quit_act = QAction(I.tr("menu.quit"), self)
        self._tray_quit_act.triggered.connect(self._quit_app)
        menu.addAction(self._tray_quit_act)

        self._tray.setContextMenu(menu)
        self._tray.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible():
                self.raise_()
                self.activateWindow()
            else:
                self.show_and_raise()

    def show_and_raise(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self._apply_native_effects()

    def _toggle_visible(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show_and_raise()

    # ------------------------------------------------------------------
    # Settings Popup Menu (Opacity Slider, Refresh Rate, Blur, Click-Through)
    # ------------------------------------------------------------------
    def _open_settings_menu(self) -> None:
        menu = QMenu(self)

        # Opacity slider embedded in menu
        sl_holder = QWidget()
        sl_lay = QHBoxLayout(sl_holder)
        sl_lay.setContentsMargins(10, 6, 10, 6)
        sl_lay.setSpacing(8)
        lbl = QLabel(I.tr("menu.opacity"))
        lbl.setStyleSheet(f"color:{T.SUBTEXT1}; font-size:11.5px;")
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(65, 100)
        slider.setValue(int(round(self._alpha * 100)))
        slider.setFixedWidth(105)
        val_lbl = QLabel(f"{int(round(self._alpha * 100))}%")
        val_lbl.setFixedWidth(36)
        val_lbl.setStyleSheet(f"color:{T.PINK}; font-size:11.5px; font-weight:600;")

        def on_slide(v: int) -> None:
            self._alpha = v / 100.0
            val_lbl.setText(f"{v}%")
            self._apply_opacity()

        slider.valueChanged.connect(on_slide)
        sl_lay.addWidget(lbl)
        sl_lay.addWidget(slider)
        sl_lay.addWidget(val_lbl)
        wa = QWidgetAction(menu)
        wa.setDefaultWidget(sl_holder)
        menu.addAction(wa)
        menu.addSeparator()

        # Theme submenu with color swatch dots
        theme_menu = menu.addMenu(I.tr("menu.theme"))
        for tid in T.THEME_ORDER:
            ta = QAction(create_theme_swatch_icon(tid), I.tr(f"theme.{tid}"), menu)
            ta.setCheckable(True)
            ta.setChecked(self._theme == tid)
            ta.triggered.connect(lambda _=False, t=tid: self.set_theme(t))
            theme_menu.addAction(ta)

        # Language submenu
        lang_menu = menu.addMenu(I.tr("menu.language"))
        for code, key in (("zh", "menu.lang.zh"), ("en", "menu.lang.en")):
            la = QAction(I.tr(key), menu)
            la.setCheckable(True)
            la.setChecked(self._lang == code)
            la.triggered.connect(lambda _=False, c=code: self.set_language(c))
            lang_menu.addAction(la)

        # Refresh rate submenu
        rate_menu = menu.addMenu(I.tr("menu.rate"))
        for ms, key in ((500, "menu.rate.500"), (1000, "menu.rate.1000"), (2000, "menu.rate.2000")):
            a = QAction(I.tr(key), menu)
            a.setCheckable(True)
            a.setChecked(self._interval_ms == ms)
            a.triggered.connect(lambda _=False, v=ms: self._set_interval(v))
            rate_menu.addAction(a)

        act_opaque = QAction(I.tr("menu.opaque"), menu)
        act_opaque.setCheckable(True)
        act_opaque.setChecked(self._alpha >= 0.995)
        act_opaque.triggered.connect(self._toggle_full_opaque)
        menu.addAction(act_opaque)

        act_ct = QAction(I.tr("menu.click_through_hint"), menu)
        act_ct.setCheckable(True)
        act_ct.setChecked(self._click_through)
        act_ct.triggered.connect(self._toggle_click_through)
        menu.addAction(act_ct)

        act_pause = QAction(I.tr("menu.resume") if self._paused else I.tr("menu.pause"), menu)
        act_pause.triggered.connect(self._toggle_pause)
        menu.addAction(act_pause)

        menu.addSeparator()
        act_reset = QAction(I.tr("menu.reset_pos"), menu)
        act_reset.triggered.connect(self._reset_position)
        menu.addAction(act_reset)

        menu.exec(self._cfg_btn.mapToGlobal(QPoint(0, self._cfg_btn.height() + 4)))
        self._save_config()

    # ------------------------------------------------------------------
    # Mode Switching & Dynamic Resizing
    # ------------------------------------------------------------------
    def cycle_mode(self) -> None:
        idx = (MODES.index(self._mode) + 1) % len(MODES)
        self.set_mode(MODES[idx])

    def _target_width_for_mode(self) -> int:
        if self._mode == "hud":
            return 724 if self._hud_view.is_horizontal() else 356
        return {
            "dock": 486,
            "orbital": 848,
            "drawer": 816,
            "gauges": 644,
            "island": 438,
        }.get(self._mode, 486)

    def _refresh_titlebar_chrome(self) -> None:
        w = self._target_width_for_mode()
        is_compact = w < 560
        is_ultra_narrow = w < 380

        self._cat_badge.setVisible(True)
        self._title_lbl.setVisible((not is_compact) or self._paused)
        self._bat_badge.setVisible((not is_ultra_narrow) and (self._last_snap is None or self._last_snap.battery.present))

        # Narrow modes use sleek dropdown picker; wide modes show all 6 quick pills
        tl = self._titlebar.layout()
        if tl is not None:
            tl.setSpacing(4 if is_compact else 6)
        self._mode_menu_btn.setVisible(is_compact)
        self._mode_menu_btn.setText(f"{mode_label(self._mode)} ▾")
        self._mode_menu_btn.adjustSize()
        for m, btn in self._mode_btns.items():
            btn.setVisible(not is_compact)
            active = m == self._mode
            btn.setText(mode_label(m) if active else MODE_SHORT_LABELS[m])
            btn.setToolTip(mode_menu_desc(m))
            if active:
                btn.setStyleSheet(
                    f"QPushButton {{ background:{T.rgba_str(T.PINK, 0.22)}; color:{T.PINK}; "
                    f"border:1px solid {T.rgba_str(T.PINK, 0.65)}; border-radius:5px; "
                    f"padding:0 7px; font-size:11px; font-weight:700; }}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton {{ background:{T.rgba_str(T.MANTLE, 0.55)}; color:{T.SUBTEXT0}; "
                    f"border:1px solid {T.rgba_str(T.SURFACE2, 0.35)}; border-radius:5px; "
                    f"padding:0 7px; font-size:11px; }}"
                    f"QPushButton:hover {{ color:{T.TEXT}; background:{T.rgba_str(T.SURFACE0, 0.85)}; }}"
                )
            btn.adjustSize()

        self._dock_mini_btn.setVisible(self._mode == "dock")
        self._dock_mini_btn.setText(I.tr("btn.expand") if self._dock_view.is_mini() else I.tr("btn.mini"))

    def _on_hud_layout_changed(self) -> None:
        prev_right = self.x() + self.width()
        prev_top = self.y()
        self._refresh_titlebar_chrome()
        self._fit_window_size(anchor_right=prev_right, anchor_top=prev_top)
        self._save_config()

    def set_mode(self, mode: str, anchor_preserve: bool = True) -> None:
        if mode not in MODES:
            mode = "dock"
        prev_right = self.x() + self.width()
        prev_top = self.y()

        self._mode = mode
        idx = MODES.index(mode)
        self._stack.setCurrentIndex(idx)

        for m, act in self._tray_mode_acts.items():
            act.setChecked(m == mode)

        self._refresh_titlebar_chrome()

        if self._last_snap is not None:
            self._update_active_view(self._last_snap)

        self._fit_window_size(anchor_right=prev_right if anchor_preserve else None, anchor_top=prev_top if anchor_preserve else None)
        self._apply_native_effects()
        self.update()
        self._save_config()

    def _fit_window_size(self, anchor_right: int | None = None, anchor_top: int | None = None) -> None:
        w = self._target_width_for_mode()

        active_page = self._stack.currentWidget()
        self.setFixedWidth(w)
        if active_page is not None:
            active_page.adjustSize()
            page_h = active_page.sizeHint().height()
        else:
            page_h = 400

        target_h = 34 + page_h + 6
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            target_h = min(target_h, geo.height() - 24)
            self.setFixedHeight(max(74, target_h))

            if anchor_right is not None and anchor_top is not None:
                if anchor_right > geo.center().x() + 60:
                    nx = anchor_right - w
                else:
                    nx = self.x()
                nx = max(geo.left(), min(geo.right() - w, nx))
                ny = max(geo.top(), min(geo.bottom() - self.height(), anchor_top))
                self.move(nx, ny)
            else:
                nx = max(geo.left(), min(geo.right() - w, self.x()))
                ny = max(geo.top(), min(geo.bottom() - self.height(), self.y()))
                self.move(nx, ny)
        else:
            self.setFixedHeight(max(74, target_h))

    def _toggle_dock_mini(self) -> None:
        new_mini = not self._dock_view.is_mini()
        self._dock_view.set_mini_mode(new_mini)
        self._dock_mini_btn.setText(I.tr("btn.expand") if new_mini else I.tr("btn.mini"))
        self._save_config()

    def _toggle_collapse_current(self) -> None:
        if self._mode == "dock":
            self._toggle_dock_mini()
        elif self._mode == "drawer":
            self._drawer_view.set_drawer_open(not self._drawer_view.is_drawer_open())
            self._save_config()
        elif self._mode == "hud":
            self._hud_view.toggle_horizontal()
        elif self._mode == "island":
            self._island_view.toggle_expanded()
            self._save_config()

    def _sync_sort(self, key: str) -> None:
        self._sort_by = key
        self._dock_view.set_sort_by(key)
        self._orbital_view.set_sort_by(key)
        self._drawer_view.set_sort_by(key)
        if self._last_snap is not None:
            self._update_active_view(self._last_snap)
        self._save_config()

    def _set_interval(self, ms: int) -> None:
        self._interval_ms = ms
        self._worker.set_interval_ms(ms)
        self._save_config()

    def _toggle_pause(self) -> None:
        self._paused = not self._paused
        self._worker.set_paused(self._paused)
        self._tray_pause_act.setChecked(self._paused)
        self._title_lbl.setText(I.tr("title.paused") if self._paused else "PerfLite")

    def _toggle_topmost(self) -> None:
        self._topmost = not self._topmost
        self._tray_top_act.setChecked(self._topmost)
        self._sync_pin_style()
        set_window_topmost(int(self.winId()), self._topmost)
        self._save_config()

    def _toggle_click_through(self) -> None:
        self._click_through = not self._click_through
        self._tray_ct_act.setChecked(self._click_through)
        set_click_through(int(self.winId()), self._click_through)
        if self._click_through:
            self._tray.showMessage(
                I.tr("notify.ct_title"),
                I.tr("notify.ct_body"),
                QSystemTrayIcon.MessageIcon.Information,
                2600,
            )

    def _apply_opacity(self) -> None:
        # 1.0 removes WS_EX_LAYERED completely; <1.0 uses fast GPU LWA_ALPHA uniform
        val = 1.0 if self._alpha >= 0.995 else max(0.65, min(0.99, self._alpha))
        self.setWindowOpacity(val)

    def _toggle_full_opaque(self) -> None:
        self._alpha = 0.90 if self._alpha >= 0.995 else 1.0
        self._apply_opacity()
        self._save_config()

    def _reset_position(self) -> None:
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(max(geo.left(), geo.right() - self.width() - 18), geo.top() + 28)
            self._save_config()

    def _apply_native_effects(self) -> None:
        hwnd = int(self.winId())
        border_map = {
            "dock": T.MAUVE,
            "orbital": T.BLUE,
            "drawer": T.MAUVE,
            "gauges": T.TEAL,
            "hud": T.PINK,
            "island": T.PINK,
        }
        apply_win11_native_frame(hwnd, border_hex=border_map.get(self._mode, T.MAUVE), dark=T.IS_DARK)
        set_window_topmost(hwnd, self._topmost)
        if self._click_through:
            set_click_through(hwnd, True)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        QTimer.singleShot(10, self._apply_native_effects)

    # ------------------------------------------------------------------
    # Hardware-Composited Catppuccin Surface (DWM handles rounded clip & border)
    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        r = self.rect()
        if self._mode == "orbital":
            p.fillRect(r, T.qcolor(T.CRUST))
            p.setPen(QPen(T.qcolor(T.BLUE, 175), 1.0))
            p.drawRect(r.adjusted(0, 0, -1, -1))
        elif self._mode == "hud":
            p.fillRect(r, T.qcolor(T.CRUST))
            p.setPen(QPen(T.qcolor(T.PINK, 190), 2.0))
            p.drawLine(0, 0, r.width(), 0)
        else:
            p.fillRect(r, T.qcolor(T.BASE))
            accent = T.TEAL if self._mode == "gauges" else T.PINK
            pen_top = QPen(T.qcolor(accent, 210 if self._mode in ("drawer", "island") else 135), 2.0)
            p.setPen(pen_top)
            p.drawLine(10, 1, r.width() - 10, 1)

    # ------------------------------------------------------------------
    # True Win32 Kernel Drag (WM_NCHITTEST -> HTCAPTION, Zero Qt Event Lag)
    # ------------------------------------------------------------------
    def _is_interactive_child(self, local_pt: QPoint) -> bool:
        w = self.childAt(local_pt)
        while w is not None and w is not self:
            if isinstance(w, (QPushButton, QSlider, HybridThreadGridWidget, KittyCompanionWidget)):
                return True
            w = w.parentWidget()
        return False

    def nativeEvent(self, eventType, message):
        try:
            if eventType == b"windows_generic_MSG":
                msg = wt.MSG.from_address(int(message))
                m = msg.message
                if m == 0x0084:  # WM_NCHITTEST -> Native OS titlebar drag anywhere non-interactive
                    local_pt = self.mapFromGlobal(QCursor.pos())
                    if self.rect().contains(local_pt) and not self._is_interactive_child(local_pt):
                        return True, 2  # HTCAPTION
                    return True, 1  # HTCLIENT
                elif m == 0x00A3:  # WM_NCLBUTTONDBLCLK -> Prevent maximize; toggle collapse in titlebar
                    local_pt = self.mapFromGlobal(QCursor.pos())
                    if local_pt.y() <= 36:
                        QTimer.singleShot(0, self._toggle_collapse_current)
                    return True, 0
                elif m == 0x00A5:  # WM_NCRBUTTONUP -> Suppress ugly default Win32 system menu
                    return True, 0
                elif m == 0x0231:  # WM_ENTERSIZEMOVE -> Pause worker & repaints for 144Hz zero-stall drag
                    self._is_moving = True
                    self._worker.set_drag_paused(True)
                elif m == 0x0232:  # WM_EXITSIZEMOVE -> Edge-snap & resume telemetry
                    self._is_moving = False
                    self._worker.set_drag_paused(False)
                    self._snap_to_screen_edge()
                    self._save_timer.start()
                    if self._last_snap is not None:
                        self._update_active_view(self._last_snap)
        except Exception:
            pass
        return super().nativeEvent(eventType, message)

    def _snap_to_screen_edge(self) -> None:
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        x, y = self.x(), self.y()
        snap = 16
        if abs(x - geo.left()) < snap:
            x = geo.left()
        elif abs((x + self.width()) - geo.right()) < snap:
            x = geo.right() - self.width()
        if abs(y - geo.top()) < snap:
            y = geo.top()
        elif abs((y + self.height()) - geo.bottom()) < snap:
            y = geo.bottom() - self.height()
        if x != self.x() or y != self.y():
            self.move(x, y)

    def _update_active_view(self, s: TelemetrySnapshot) -> None:
        if self._mode == "dock":
            self._dock_view.update_snapshot(s)
        elif self._mode == "orbital":
            self._orbital_view.update_snapshot(s)
        elif self._mode == "drawer":
            self._drawer_view.update_snapshot(s)
        elif self._mode == "gauges":
            self._gauges_view.update_snapshot(s)
        elif self._mode == "hud":
            self._hud_view.update_snapshot(s)
        else:
            self._island_view.update_snapshot(s)

    # ------------------------------------------------------------------
    # Telemetry Slot & Clean Exit
    # ------------------------------------------------------------------
    def _on_snapshot(self, s: TelemetrySnapshot) -> None:
        self._last_snap = s
        if self._is_moving:
            return

        # Update top chrome cat & battery
        c_t = s.cpu_temp_c
        cat = "(=x_x=)" if (c_t is not None and c_t >= 84) else ("(=•̀ω•́=)" if s.cpu_total >= 65 else "(=^･ω･^=)")
        self._cat_badge.setText(cat)
        if s.battery.present and self._target_width_for_mode() >= 380:
            icon = "⚡" if s.battery.ac_online else "🔋"
            self._bat_badge.setText(f"{icon}{s.battery.percent:.0f}%")
            self._bat_badge.setVisible(True)
        else:
            self._bat_badge.setVisible(False)

        # Only update the currently visible mode (cuts GUI work by ~70%)
        self._update_active_view(s)

        # Live Tray Tooltip
        ct_s = f"{c_t:.0f}°C" if c_t is not None else "--"
        gt_s = f"{s.dgpu_temp_c:.0f}°C" if s.dgpu_temp_c is not None else "--"
        self._tray.setToolTip(
            f"PerfLite ({mode_label(self._mode)})\n"
            f"CPU {s.cpu_total:.0f}% ({ct_s}) | GPU {s.dgpu_util:.0f}% ({gt_s})\n"
            f"RAM {s.ram_used_gb:.1f}/{s.ram_total_gb:.1f}G | NET ↓{T.format_net_rate(s.net_down_bps)}"
        )

    def _quit_app(self) -> None:
        self._save_config()
        self._worker.stop()
        self._tray.hide()
        QApplication.quit()

    def closeEvent(self, event) -> None:
        self._save_config()
        self._worker.stop()
        self._tray.hide()
        super().closeEvent(event)
