import pytest
from PySide6.QtWidgets import QApplication

from deskpulse.models import BatteryStats, DiskStats, MemoryStats, NetworkStats, FastMetrics, SlowMetrics
from deskpulse.widget import DesktopWidget


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance() or QApplication([])
    yield application


def sample_slow_metrics():
    disks = (
        DiskStats("C:\\", "C:", 50, 50, 100),
        DiskStats("D:\\", "D:", 75, 25, 100),
    )
    return SlowMetrics(disks=disks, battery=BatteryStats(80, True))


def test_disk_click_selection_and_battery_visibility(app):
    widget = DesktopWidget()
    selected = []
    widget.diskSelected.connect(selected.append)
    widget.set_slow_metrics(sample_slow_metrics())

    assert "C:" in widget.disk_row.value_label.text()
    widget.cycle_disk()
    assert "D:" in widget.disk_row.value_label.text()
    assert selected == ["D:\\"]

    widget.set_slow_metrics(SlowMetrics(disks=(), battery=None))
    assert widget.battery_row.isHidden()
    widget.close()


def test_fast_metrics_update(app):
    widget = DesktopWidget()
    metrics = FastMetrics(
        cpu_percent=23.0,
        memory=MemoryStats(50, 512, 1024),
        network=NetworkStats("Ethernet", "Ethernet", 1024, 2048),
    )

    widget.set_fast_metrics(metrics)

    assert widget.cpu_row.value_label.text() == "23%"
    assert "512 B" in widget.memory_row.detail_label.text()
    assert "1.0 KB/s" in widget.network_row.value_label.text()
    widget.close()


def test_carousel_shows_one_page_and_removes_missing_battery(app):
    widget = DesktopWidget()
    widget.set_slow_metrics(sample_slow_metrics())

    assert widget.width() == 214
    assert widget.stack.count() == 5
    assert sum(not row.isHidden() for row in widget._pages.values()) == 1

    widget._select_page(1)
    assert widget.stack.currentWidget() is widget.memory_row
    widget._advance_page()
    assert widget.stack.currentWidget() is widget.disk_row

    widget.set_slow_metrics(SlowMetrics(disks=(), battery=None))
    assert widget.stack.count() == 4
    assert widget._dots[4].isHidden()
    assert widget.stack.currentWidget() is widget.disk_row
    widget.close()
