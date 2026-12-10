"""Render preview sheets of the widget for every theme, state and size tier.

Usage:
    python scripts/capture_preview.py

Writes build/previews/*.png plus the README image assets/preview.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from deskpulse.models import (  # noqa: E402
    BatteryStats,
    DiskStats,
    FastMetrics,
    MemoryStats,
    NetworkStats,
    SlowMetrics,
)
from deskpulse.config import bundled_theme_root  # noqa: E402
from deskpulse.temperature import TemperatureReading  # noqa: E402
from deskpulse.theme import APP_STYLESHEET, ThemeRegistry  # noqa: E402
from deskpulse.widget import DesktopWidget  # noqa: E402

PACK_ROOT = ROOT / "build" / "theme-packs"
OUTPUT = ROOT / "build" / "previews"
WALLPAPER = ("#2b6cd9", "#3f86f2")


def sample_metrics() -> tuple[FastMetrics, SlowMetrics]:
    fast = FastMetrics(
        cpu_percent=23,
        memory=MemoryStats(63, 10_100_000_000, 16_000_000_000),
        network=NetworkStats("Ethernet", "Ethernet", 8_400_000, 1_200_000),
        cpu_count=16,
    )
    slow = SlowMetrics(
        disks=(
            DiskStats("C:\\", "C:", 68, 160_000_000_000, 500_000_000_000),
            DiskStats("D:\\", "D:", 42, 580_000_000_000, 1_000_000_000_000),
        ),
        battery=BatteryStats(82, False),
    )
    return fast, slow


def capture(widget: DesktopWidget, page: int) -> QImage:
    widget._select_page(page, manual=True)
    widget._carousel_timer.stop()
    QApplication.processEvents()
    return widget.grab().toImage()


def compose(images: list[QImage], columns: int, gap: int = 14) -> QImage:
    cell_w = max(image.width() for image in images)
    cell_h = max(image.height() for image in images)
    rows = (len(images) + columns - 1) // columns
    sheet = QImage(columns * (cell_w + gap) + gap, rows * (cell_h + gap) + gap, QImage.Format.Format_ARGB32)
    sheet.fill(Qt.GlobalColor.transparent)
    painter = QPainter(sheet)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    for index, image in enumerate(images):
        x = gap + (index % columns) * (cell_w + gap)
        y = gap + (index // columns) * (cell_h + gap)
        painter.drawImage(x, y, image)
    painter.end()
    return sheet


def main() -> int:
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    registry = ThemeRegistry(pack_root=PACK_ROOT if PACK_ROOT.exists() else None, builtin_root=bundled_theme_root())
    if registry.errors:
        print("theme errors:", registry.errors)
    fast, slow = sample_metrics()
    readings = {
        "cool": TemperatureReading(41.2, "thermal", "cool"),
        "normal": TemperatureReading(63.0, "thermal", "normal"),
        "hot": TemperatureReading(87.4, "thermal", "hot"),
    }

    for theme in registry.ordered():
        states = []
        for state, reading in readings.items():
            widget = DesktopWidget(opacity=100, theme=theme)
            widget.set_fast_metrics(fast)
            widget.set_slow_metrics(slow)
            widget.set_temperature(reading)
            widget.show()
            QApplication.processEvents()
            states.append(capture(widget, 5))
            widget.close()
        sheet = compose(states, 3)
        sheet.save(str(OUTPUT / f"theme-{theme.id}.png"))
        print("theme", theme.id, sheet.width(), sheet.height())

    default = registry.ordered()[0]
    tiers = []
    for percent, page in ((70, 3), (100, 1), (150, 2)):
        widget = DesktopWidget(opacity=100, theme=default)
        widget.set_scale(percent)
        widget.set_fast_metrics(fast)
        widget.set_slow_metrics(slow)
        widget.set_temperature(readings["normal"])
        widget.show()
        QApplication.processEvents()
        tiers.append(capture(widget, page))
        print("scale", percent, "size", widget.width(), "x", widget.height())
        widget.close()
    compose(tiers, 3).save(str(OUTPUT / "tiers.png"))
    (ROOT / "assets").mkdir(exist_ok=True)
    compose(tiers, 3).save(str(ROOT / "assets" / "preview.png"))

    # README preview: default theme, temperature page, normal state.
    widget = DesktopWidget(opacity=100, theme=default)
    widget.set_fast_metrics(fast)
    widget.set_slow_metrics(slow)
    widget.set_temperature(readings["normal"])
    widget.show()
    QApplication.processEvents()
    capture(widget, 5).save(str(OUTPUT / "default-temperature.png"))
    widget.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
