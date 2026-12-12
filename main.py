"""Entry point for PerfLite · Catppuccin Macchiato Performance Monitor."""

from __future__ import annotations

import argparse
import sys

from PySide6.QtWidgets import QApplication

from src.app import PerfMonitorWindow
from src.theme import build_base_qss, make_mono_font


def main() -> int:
    parser = argparse.ArgumentParser(description="PerfLite Catppuccin Macchiato Performance Monitor")
    parser.add_argument(
        "--mode",
        choices=("dock", "orbital", "drawer", "gauges", "hud", "island"),
        default=None,
        help="Initial UI mode",
    )
    parser.add_argument(
        "--lang",
        choices=("zh", "en"),
        default=None,
        help="Initial UI language (zh or en)",
    )
    args, qt_args = parser.parse_known_args()

    app = QApplication([sys.argv[0], *qt_args])
    app.setQuitOnLastWindowClosed(False)
    app.setFont(make_mono_font(9.5))
    app.setStyleSheet(build_base_qss())

    win = PerfMonitorWindow(initial_mode=args.mode, initial_lang=args.lang)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
