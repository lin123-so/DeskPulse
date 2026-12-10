import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication

from deskpulse.app import DeskPulseController
from deskpulse.config import Settings, bundled_theme_root
from deskpulse.temperature import SOURCE_ESTIMATE, TemperatureMonitor
from deskpulse.theme import ThemeRegistry


class FixedReader:
    def __init__(self, celsius):
        self.celsius = celsius

    def read(self):
        return self.celsius


@pytest.fixture
def controller(tmp_path):
    QCoreApplication.setOrganizationName("DeskPulseTests")
    app = QApplication.instance() or QApplication([])
    settings = Settings(theme="pip", scale=100)
    registry = ThemeRegistry(pack_root=tmp_path / "themes", builtin_root=bundled_theme_root())
    controller = DeskPulseController(
        app,
        persist_settings=False,
        registry=registry,
        temperature=TemperatureMonitor(reader=FixedReader(40.0)),
        show_tray=False,
    )
    controller.settings = settings
    yield controller
    controller.shutdown()
    controller.widget.close()


def test_theme_and_scale_changes_reach_the_widget(controller):
    controller.change_theme("pip")
    assert controller.widget.theme.id == "pip"
    assert controller.settings.theme == "pip"
    assert controller._theme_actions["pip"].isChecked()

    controller.change_scale(150)
    assert controller.widget.scale.percent == 150
    assert controller.settings.scale == 150
    controller.change_scale(150)
    assert controller.widget.scale.percent == 150


def test_temperature_thresholds_and_source_are_applied(controller):
    controller.change_temperature(20.0, 30.0, SOURCE_ESTIMATE)

    assert controller.temperature.cool_below == 20.0
    assert controller.temperature.hot_from == 30.0
    assert controller.temperature.source_mode == SOURCE_ESTIMATE
    assert controller.settings.temp_source == SOURCE_ESTIMATE


def test_refresh_fast_updates_temperature_and_mascot(controller):
    controller.widget.show()
    controller.refresh_fast()

    assert controller.widget._temperature is not None
    assert controller.widget._mascot_state is not None
    assert controller.widget.temperature_row.value_label.text().endswith("°C")


def test_open_task_manager_runs_in_background_and_reports_result(controller):
    from unittest.mock import MagicMock, patch

    from PySide6.QtCore import QThreadPool

    controller.show_toast = MagicMock()
    with patch("deskpulse.app.open_task_manager", return_value=(False, "无法打开任务管理器：测试")) as launch:
        controller.open_task_manager()
        assert controller._task_manager_worker is not None
        assert QThreadPool.globalInstance().waitForDone(5000)
        QCoreApplication.processEvents()

    launch.assert_called_once()
    assert controller._task_manager_worker is None
    controller.show_toast.assert_called_once_with("无法打开任务管理器：测试", 4000)
