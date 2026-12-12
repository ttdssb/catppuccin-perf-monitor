"""Multi-theme palette registry (Catppuccin Macchiato/Mocha/Latte, Tokyo Night, Nord, Gruvbox)."""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase

THEME_ORDER = ("macchiato", "mocha", "latte", "tokyo", "nord", "gruvbox")

THEMES: dict[str, dict[str, str | bool]] = {
    "macchiato": {
        "is_dark": True,
        "CRUST": "#181926",
        "MANTLE": "#1E2030",
        "BASE": "#24273A",
        "SURFACE0": "#363A4F",
        "SURFACE1": "#494D64",
        "SURFACE2": "#5B6078",
        "OVERLAY0": "#6E738D",
        "SUBTEXT0": "#A5ADCB",
        "SUBTEXT1": "#B8C0E0",
        "TEXT": "#CAD3F5",
        "PINK": "#F5C2E7",
        "MAUVE": "#C6A0F6",
        "BLUE": "#8AADF4",
        "LAVENDER": "#B7BDF8",
        "TEAL": "#8BD5CA",
        "GREEN": "#A6DA95",
        "YELLOW": "#EED49F",
        "PEACH": "#F5A97F",
        "RED": "#ED8796",
        "KITTY_TOP": "#FCE2F3",
        "KITTY_BOT": "#EAB5DE",
        "KITTY_EAR": "#E38BB5",
        "KITTY_EYE": "#24273A",
    },
    "mocha": {
        "is_dark": True,
        "CRUST": "#11111B",
        "MANTLE": "#181825",
        "BASE": "#1E1E2E",
        "SURFACE0": "#313244",
        "SURFACE1": "#45475A",
        "SURFACE2": "#585B70",
        "OVERLAY0": "#6C7086",
        "SUBTEXT0": "#A6ADC8",
        "SUBTEXT1": "#BAC2DE",
        "TEXT": "#CDD6F4",
        "PINK": "#F5C2E7",
        "MAUVE": "#CBA6F7",
        "BLUE": "#89B4FA",
        "LAVENDER": "#B4BEFE",
        "TEAL": "#94E2D5",
        "GREEN": "#A6E3A1",
        "YELLOW": "#F9E2AF",
        "PEACH": "#FAB387",
        "RED": "#F38BA8",
        "KITTY_TOP": "#FCE2F3",
        "KITTY_BOT": "#E8B0DB",
        "KITTY_EAR": "#E38BB5",
        "KITTY_EYE": "#1E1E2E",
    },
    "latte": {
        "is_dark": False,
        "CRUST": "#DCE0E8",
        "MANTLE": "#E6E9EF",
        "BASE": "#EFF1F5",
        "SURFACE0": "#CCD0DA",
        "SURFACE1": "#BCC0CC",
        "SURFACE2": "#ACB0BE",
        "OVERLAY0": "#8C8FA1",
        "SUBTEXT0": "#6C6F85",
        "SUBTEXT1": "#5C5F77",
        "TEXT": "#4C4F69",
        "PINK": "#EA76CB",
        "MAUVE": "#8839EF",
        "BLUE": "#1E66F5",
        "LAVENDER": "#7287FD",
        "TEAL": "#179299",
        "GREEN": "#40A02B",
        "YELLOW": "#DF8E1D",
        "PEACH": "#FE640B",
        "RED": "#D20F39",
        "KITTY_TOP": "#FFE4F5",
        "KITTY_BOT": "#F4B4DE",
        "KITTY_EAR": "#E577B8",
        "KITTY_EYE": "#4C4F69",
    },
    "tokyo": {
        "is_dark": True,
        "CRUST": "#101016",
        "MANTLE": "#16161E",
        "BASE": "#1A1B26",
        "SURFACE0": "#24283B",
        "SURFACE1": "#363D59",
        "SURFACE2": "#414868",
        "OVERLAY0": "#565F89",
        "SUBTEXT0": "#9AA5CE",
        "SUBTEXT1": "#A9B1D6",
        "TEXT": "#C0CAF5",
        "PINK": "#F7768E",
        "MAUVE": "#BB9AF7",
        "BLUE": "#7AA2F7",
        "LAVENDER": "#9ECE6A",
        "TEAL": "#73DACA",
        "GREEN": "#9ECE6A",
        "YELLOW": "#E0AF68",
        "PEACH": "#FF9E64",
        "RED": "#F7768E",
        "KITTY_TOP": "#FFD6E0",
        "KITTY_BOT": "#E8A0BF",
        "KITTY_EAR": "#D96C8C",
        "KITTY_EYE": "#1A1B26",
    },
    "nord": {
        "is_dark": True,
        "CRUST": "#20242D",
        "MANTLE": "#272C36",
        "BASE": "#2E3440",
        "SURFACE0": "#3B4252",
        "SURFACE1": "#434C5E",
        "SURFACE2": "#4C566A",
        "OVERLAY0": "#67738B",
        "SUBTEXT0": "#B2BCD0",
        "SUBTEXT1": "#D8DEE9",
        "TEXT": "#ECEFF4",
        "PINK": "#88C0D0",
        "MAUVE": "#B48EAD",
        "BLUE": "#81A1C1",
        "LAVENDER": "#8FBCBB",
        "TEAL": "#8FBCBB",
        "GREEN": "#A3BE8C",
        "YELLOW": "#EBCB8B",
        "PEACH": "#D08770",
        "RED": "#BF616A",
        "KITTY_TOP": "#E6F4F8",
        "KITTY_BOT": "#B8DAE6",
        "KITTY_EAR": "#B48EAD",
        "KITTY_EYE": "#2E3440",
    },
    "gruvbox": {
        "is_dark": True,
        "CRUST": "#17191A",
        "MANTLE": "#1D2021",
        "BASE": "#282828",
        "SURFACE0": "#3C3836",
        "SURFACE1": "#504945",
        "SURFACE2": "#665C54",
        "OVERLAY0": "#7C6F64",
        "SUBTEXT0": "#BDAE93",
        "SUBTEXT1": "#D5C4A1",
        "TEXT": "#EBDBB2",
        "PINK": "#FE8019",
        "MAUVE": "#D3869B",
        "BLUE": "#83A598",
        "LAVENDER": "#8EC07C",
        "TEAL": "#8EC07C",
        "GREEN": "#B8BB26",
        "YELLOW": "#FABD2F",
        "PEACH": "#FE8019",
        "RED": "#FB4934",
        "KITTY_TOP": "#FBF1C7",
        "KITTY_BOT": "#E8C39E",
        "KITTY_EAR": "#D3869B",
        "KITTY_EYE": "#282828",
    },
}

# Active theme state & live module-level palette tokens
CURRENT_THEME: str = "macchiato"
IS_DARK: bool = True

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

PINK = "#F5C2E7"
MAUVE = "#C6A0F6"
BLUE = "#8AADF4"
LAVENDER = "#B7BDF8"
TEAL = "#8BD5CA"
GREEN = "#A6DA95"
YELLOW = "#EED49F"
PEACH = "#F5A97F"
RED = "#ED8796"

KITTY_TOP = "#FCE2F3"
KITTY_BOT = "#EAB5DE"
KITTY_EAR = "#E38BB5"
KITTY_EYE = "#24273A"


def get_theme() -> str:
    return CURRENT_THEME


def set_theme(theme_id: str) -> str:
    """Switch active palette tokens in-place across the whole application."""
    global CURRENT_THEME, IS_DARK
    global CRUST, MANTLE, BASE, SURFACE0, SURFACE1, SURFACE2, OVERLAY0, SUBTEXT0, SUBTEXT1, TEXT
    global PINK, MAUVE, BLUE, LAVENDER, TEAL, GREEN, YELLOW, PEACH, RED
    global KITTY_TOP, KITTY_BOT, KITTY_EAR, KITTY_EYE

    tid = theme_id if theme_id in THEMES else "macchiato"
    p = THEMES[tid]
    CURRENT_THEME = tid
    IS_DARK = bool(p["is_dark"])

    CRUST = str(p["CRUST"])
    MANTLE = str(p["MANTLE"])
    BASE = str(p["BASE"])
    SURFACE0 = str(p["SURFACE0"])
    SURFACE1 = str(p["SURFACE1"])
    SURFACE2 = str(p["SURFACE2"])
    OVERLAY0 = str(p["OVERLAY0"])
    SUBTEXT0 = str(p["SUBTEXT0"])
    SUBTEXT1 = str(p["SUBTEXT1"])
    TEXT = str(p["TEXT"])

    PINK = str(p["PINK"])
    MAUVE = str(p["MAUVE"])
    BLUE = str(p["BLUE"])
    LAVENDER = str(p["LAVENDER"])
    TEAL = str(p["TEAL"])
    GREEN = str(p["GREEN"])
    YELLOW = str(p["YELLOW"])
    PEACH = str(p["PEACH"])
    RED = str(p["RED"])

    KITTY_TOP = str(p["KITTY_TOP"])
    KITTY_BOT = str(p["KITTY_BOT"])
    KITTY_EAR = str(p["KITTY_EAR"])
    KITTY_EYE = str(p["KITTY_EYE"])
    return tid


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


def load_color(pct: float, default: str | None = None) -> str:
    if pct >= 88:
        return RED
    if pct >= 70:
        return PEACH
    return default if default is not None else PINK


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
    return f"{kb:.0f}K/s"


def format_disk_rate(bytes_per_sec: float) -> str:
    mb = bytes_per_sec / (1024.0 * 1024.0)
    if mb >= 100.0:
        return f"{mb:.0f}M/s"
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
