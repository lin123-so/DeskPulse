import pytest
from PySide6.QtWidgets import QApplication

from deskpulse.models import BatteryStats, DiskStats, MemoryStats, NetworkStats, FastMetrics, SlowMetrics
from deskpulse.temperature import TemperatureReading
from deskpulse.theme import STATE_COOL, STATE_HOT, STATE_NORMAL, ThemeRegistry
from deskpulse.widget import DesktopWidget


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance() or QApplication([])
    yield application


@pytest.fixture(scope="module")
def registry(tmp_path_factory):
    from deskpulse.config import bundled_theme_root

    return ThemeRegistry(pack_root=tmp_path_factory.mktemp("themes"), builtin_root=bundled_theme_root())


def sample_slow_metrics():
    disks = (
        DiskStats("C:\\", "C:", 50, 50, 100),
        DiskStats("D:\\", "D:", 75, 25, 100),
    )
    return SlowMetrics(disks=disks, battery=BatteryStats(80, True))


def sample_fast_metrics():
    return FastMetrics(
        cpu_percent=23.0,
        memory=MemoryStats(50, 512, 1024),
        network=NetworkStats("Ethernet", "Ethernet", 1024, 2048),
        cpu_count=16,
    )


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
    assert len(widget._page_keys()) == 5
    widget.close()


def test_fast_metrics_update(app):
    widget = DesktopWidget()

    widget.set_fast_metrics(sample_fast_metrics())

    assert widget.cpu_row.value_label.text() == "23%"
    assert widget.memory_row.detail_label.text() == "512 B / 1.0 KB"
    assert "1.0 KB/s" in widget.network_row.value_label.text()
    widget.close()


def test_carousel_shows_one_page_and_removes_missing_battery(app):
    widget = DesktopWidget()
    widget.set_slow_metrics(sample_slow_metrics())

    assert widget.card.width() == 246
    assert widget.stack.count() == 6
    assert sum(not row.isHidden() for row in widget._pages.values()) == 1

    widget._select_page(1)
    assert widget.stack.currentWidget() is widget.memory_row
    widget._advance_page()
    assert widget.stack.currentWidget() is widget.disk_row

    widget.set_slow_metrics(SlowMetrics(disks=(), battery=None))
    assert widget.stack.count() == 5
    assert widget.stack.currentWidget() is widget.disk_row
    widget.close()


def test_scale_tiers_trim_and_enrich_content(app, registry):
    widget = DesktopWidget(theme=registry.get("pip"))
    widget.set_fast_metrics(sample_fast_metrics())
    widget.set_slow_metrics(sample_slow_metrics())

    widget.set_scale(70)
    assert widget.scale.compact
    assert widget.memory_row.detail_label.isHidden()
    assert widget._dots[0].isHidden()
    assert widget.temp_chip.isHidden()
    small_width = widget.width()

    widget.set_scale(100)
    assert not widget.memory_row.detail_label.isHidden()
    assert not widget._dots[0].isHidden()
    assert widget.memory_row.detail_label.text() == "512 B / 1.0 KB"
    assert widget.width() > small_width

    widget.set_scale(150)
    assert widget.scale.large
    assert not widget.temp_chip.isHidden()
    assert widget.memory_row.detail_label.text() == "已用 512 B / 共 1.0 KB"
    assert "16 逻辑处理器" in widget.cpu_row.detail_label.text()
    widget.close()


def test_mascot_follows_theme_and_temperature_state(app, registry):
    widget = DesktopWidget(theme=registry.get("pip"))
    widget.set_temperature(TemperatureReading(41.0, "thermal", STATE_COOL))
    assert widget._mascot_state == STATE_COOL
    assert widget.temperature_row.value_label.text() == "41°C"
    assert "凉快" in widget.temperature_row.detail_label.text()

    widget.set_temperature(TemperatureReading(88.0, "estimate", STATE_HOT))
    assert widget._mascot_state == STATE_HOT
    assert "高温" in widget.temperature_row.detail_label.text()
    assert "负载估算" in widget.temperature_row.detail_label.text()

    widget.set_theme(registry.get("pip"))
    assert widget._mascot_state is STATE_HOT
    widget.close()


def test_state_constant_names_are_distinct():
    assert {STATE_COOL, STATE_NORMAL, STATE_HOT} == {"cool", "normal", "hot"}
