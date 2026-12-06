"""Catppuccin Macchiato palette and styling helpers for PerfLite."""

from PySide6.QtGui import QColor, QFont, QFontDatabase

# Exact palette extracted from user's VS Code & Windows Terminal Catppuccin Macchiato config
CRUST = "#181926"
MANTLE = "#1E2030"
BASE = "#24273A"
SURFACE0 = "#363A4F"
SURFACE1 = "#494D64"
SURFACE2 = "#5B6078"
OVERLAY0 = "#6E738D"
SUBTEXT0 = "#A5ADCB"
SUBTEXT1 = "#B8C0E0"
TEXT = "#CAD3F5"

PINK = "#F5C2E7"      # Signature cursor / statusBar / active tab top border
MAUVE = "#C6A0F6"     # Signature widget border
BLUE = "#8AADF4"      # Primary cool accent
LAVENDER = "#B7BDF8"
TEAL = "#8BD5CA"
GREEN = "#A6DA95"
YELLOW = "#EED49F"
PEACH = "#F5A97F"
RED = "#ED8796"


def qcolor(hex_str: str, alpha: int = 255) -> QColor:
    c = QColor(hex_str)
    c.setAlpha(max(0, min(255, alpha)))
    return c


def rgba_str(hex_str: str, alpha_float: float) -> str:
    c = QColor(hex_str)
    a = max(0.0, min(1.0, alpha_float))
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {a:.3f})"


_RESOLVED_MONO_FAMILY: str | None = None


def mono_family() -> str:
    global _RESOLVED_MONO_FAMILY
    if _RESOLVED_MONO_FAMILY is not None:
        return _RESOLVED_MONO_FAMILY
    families = set(QFontDatabase.families())
    for candidate in (
        "JetBrainsMono NF",
        "JetBrainsMono Nerd Font",
        "JetBrains Mono",
        "Cascadia Mono",
        "Consolas",
    ):
        if candidate in families:
            _RESOLVED_MONO_FAMILY = candidate
            return candidate
    _RESOLVED_MONO_FAMILY = "Consolas"
    return _RESOLVED_MONO_FAMILY


def make_mono_font(pt: float = 9.5, bold: bool = False) -> QFont:
    f = QFont(mono_family())
    f.setPointSizeF(pt)
    f.setBold(bold)
    f.setStyleHint(QFont.StyleHint.Monospace)
    return f


def temp_color(temp_c: float | None) -> str:
    if temp_c is None:
        return SUBTEXT0
    if temp_c >= 84:
        return RED
    if temp_c >= 72:
        return PEACH
    if temp_c >= 62:
        return YELLOW
    return GREEN


def load_color(pct: float, default: str = PINK) -> str:
    if pct >= 88:
        return RED
    if pct >= 70:
        return PEACH
    return default


def thread_color(pct: float, is_pcore: bool) -> str:
    if pct >= 85:
        return RED
    if pct >= 68:
        return PEACH
    return PINK if is_pcore else BLUE


def format_net_rate(bytes_per_sec: float) -> str:
    kb = bytes_per_sec / 1024.0
    if kb >= 1024.0:
        mb = kb / 1024.0
        if mb >= 100.0:
            return f"{mb:.0f}M/s"
        return f"{mb:.1f}M/s"
    if kb >= 100.0:
        return f"{kb:.0f}K/s"
    return f"{kb:.0f}K/s"


def format_disk_rate(bytes_per_sec: float) -> str:
    mb = bytes_per_sec / (1024.0 * 1024.0)
    if mb >= 100.0:
        return f"{mb:.0f}M/s"
    if mb >= 10.0:
        return f"{mb:.1f}M/s"
    if mb >= 0.1:
        return f"{mb:.1f}M/s"
    kb = bytes_per_sec / 1024.0
    if kb >= 1.0:
        return f"{kb:.0f}K/s"
    return "0M/s"


def format_uptime(sec: float) -> str:
    total = max(0, int(sec))
    days, rem = divmod(total, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    if days > 0:
        return f"{days}d {h:02d}:{m:02d}:{s:02d}"
    return f"{h:02d}:{m:02d}:{s:02d}"


def build_base_qss() -> str:
    fam = mono_family()
    return f"""
    * {{
        font-family: "{fam}", "Microsoft YaHei UI", Consolas, monospace;
        color: {TEXT};
    }}
    QToolTip {{
        background-color: {MANTLE};
        color: {TEXT};
        border: 1px solid {MAUVE};
        border-radius: 5px;
        padding: 4px 7px;
        font-size: 12px;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 6px;
        margin: 2px 0;
    }}
    QScrollBar::handle:vertical {{
        background: {SURFACE1};
        border-radius: 3px;
        min-height: 20px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {MAUVE};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {SURFACE0};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {PINK};
        border: 1px solid {CRUST};
        width: 12px;
        height: 12px;
        margin: -4px 0;
        border-radius: 6px;
    }}
    QSlider::sub-page:horizontal {{
        background: {MAUVE};
        border-radius: 2px;
    }}
    QMenu {{
        background-color: {MANTLE};
        color: {TEXT};
        border: 1px solid {MAUVE};
        border-radius: 8px;
        padding: 4px;
        font-size: 12px;
    }}
    QMenu::item {{
        padding: 5px 18px 5px 12px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background-color: {SURFACE0};
        color: {PINK};
    }}
    QMenu::separator {{
        height: 1px;
        background: {SURFACE1};
        margin: 4px 8px;
    }}
    """
