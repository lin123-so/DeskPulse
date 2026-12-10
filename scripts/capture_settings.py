"""Render the settings dialog to build/previews/settings.png for visual checks."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from deskpulse.config import Settings, bundled_theme_root  # noqa: E402
from deskpulse.settings_dialog import SettingsDialog  # noqa: E402
from deskpulse.theme import APP_STYLESHEET, ThemeRegistry  # noqa: E402

OUTPUT = ROOT / "build" / "previews" / "settings.png"


def main() -> int:
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)
    registry = ThemeRegistry(pack_root=ROOT / "build" / "theme-packs", builtin_root=bundled_theme_root())
    dialog = SettingsDialog(Settings(theme="gemini", scale=130), ["Ethernet", "WLAN"], r"D:\DeskPulse\settings.json", registry)
    dialog.show()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    QTimer.singleShot(400, lambda: (dialog.grab().save(str(OUTPUT)), app.quit()))
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
