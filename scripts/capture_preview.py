from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication

from deskpulse.models import BatteryStats, DiskStats, FastMetrics, MemoryStats, NetworkStats, SlowMetrics
from deskpulse.theme import APP_STYLESHEET
from deskpulse.widget import DesktopWidget


app = QApplication([])
app.setStyle("Fusion")
app.setStyleSheet(APP_STYLESHEET)
widget = DesktopWidget(opacity=100)
widget.set_fast_metrics(
    FastMetrics(
        cpu_percent=23,
        memory=MemoryStats(63, 10_100_000_000, 16_000_000_000),
        network=NetworkStats("Ethernet", "Ethernet", 8_400_000, 1_200_000),
    )
)
widget.set_slow_metrics(
    SlowMetrics(
        disks=(
            DiskStats("C:\\", "C:", 68, 160_000_000_000, 500_000_000_000),
            DiskStats("D:\\", "D:", 42, 580_000_000_000, 1_000_000_000_000),
        ),
        battery=BatteryStats(82, False),
    )
)
widget.show()
app.processEvents()
widget.adjustSize()
app.processEvents()
output = ROOT / "assets" / "preview.png"
widget.grab().save(str(output), "PNG")
widget._select_page(3)
app.processEvents()
widget.grab().save(str(ROOT / "build" / "preview-network.png"), "PNG")
widget._select_page(1)
app.processEvents()
widget.grab().save(str(ROOT / "build" / "preview-memory.png"), "PNG")
widget.close()
print(output)
