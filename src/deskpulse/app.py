from __future__ import annotations

import argparse
import ctypes
import logging
import sys
from collections.abc import Sequence

from PySide6.QtCore import QObject, QPoint, QRect, QRunnable, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QAction, QActionGroup, QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from . import __app_name__, __version__
from .autostart import set_auto_start
from .config import Settings, SettingsStore, application_directory, theme_pack_root
from .controls import Toast
from .icon import create_app_icon
from .monitors import SystemMonitor
from .settings_dialog import SettingsDialog
from .single_instance import SingleInstance
from .system_actions import empty_recycle_bin, open_task_manager
from .temperature import TemperatureMonitor, ThermalZoneReader
from .theme import APP_STYLESHEET, ThemeRegistry
from .widget import DesktopWidget


class WorkerSignals(QObject):
    finished = Signal(bool, str)


class RecycleWorker(QRunnable):
    def __init__(self) -> None:
        super().__init__()
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        success, message = empty_recycle_bin()
        self.signals.finished.emit(success, message)


class TaskManagerWorker(QRunnable):
    def __init__(self) -> None:
        super().__init__()
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        success, message = open_task_manager()
        self.signals.finished.emit(success, message)


class DeskPulseController(QObject):
    def __init__(
        self,
        app: QApplication,
        *,
        persist_settings: bool = True,
        registry: ThemeRegistry | None = None,
        temperature: TemperatureMonitor | None = None,
        show_tray: bool = True,
    ) -> None:
        super().__init__()
        self.app = app
        self.persist_settings = persist_settings
        self.show_tray = show_tray
        self.store = SettingsStore()
        self.settings: Settings = self.store.load()
        self.monitor = SystemMonitor()
        self.monitor.selected_nic = self.settings.selected_nic
        self.registry = registry if registry is not None else ThemeRegistry()
        self.temperature = temperature if temperature is not None else TemperatureMonitor(
            cool_below=self.settings.cool_below, hot_from=self.settings.hot_from
        )
        self.temperature.set_source_mode(self.settings.temp_source)
        self.widget = DesktopWidget(
            self.settings.opacity, self.settings.always_on_top, self.registry.get(self.settings.theme)
        )
        self.widget.set_scale(self.settings.scale)
        self.widget.select_disk(self.settings.selected_disk)
        self.toast = Toast()
        self._dialog: SettingsDialog | None = None
        self._recycle_worker: RecycleWorker | None = None
        self._task_manager_worker: TaskManagerWorker | None = None
        self._storage_warning_shown = False
        self._shutting_down = False

        self.fast_timer = QTimer(self)
        self.fast_timer.setInterval(1000)
        self.fast_timer.timeout.connect(self.refresh_fast)
        self.slow_timer = QTimer(self)
        self.slow_timer.setInterval(30_000)
        self.slow_timer.timeout.connect(self.refresh_slow)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(300)
        self.save_timer.timeout.connect(self.save_settings)

        self.tray = QSystemTrayIcon(create_app_icon(), self)
        self.tray.setToolTip("DeskPulse · 系统状态悬浮窗")
        self._build_tray()
        self._connect_widget()
        app.screenRemoved.connect(
            lambda _screen: QTimer.singleShot(0, self.ensure_visible)
        )

    def _build_tray(self) -> None:
        menu = QMenu()
        self.visibility_action = QAction("隐藏悬浮窗", menu)
        self.visibility_action.triggered.connect(self.toggle_visibility)
        self.click_through_action = QAction("鼠标穿透（托盘恢复）", menu)
        self.click_through_action.setCheckable(True)
        self.click_through_action.setChecked(self.settings.click_through)
        self.click_through_action.toggled.connect(self.change_click_through)
        self.top_action = QAction("始终置顶", menu)
        self.top_action.setCheckable(True)
        self.top_action.setChecked(self.settings.always_on_top)
        self.top_action.toggled.connect(self.change_always_on_top)
        settings_action = QAction("设置", menu)
        settings_action.triggered.connect(self.open_settings)
        quit_action = QAction("退出 DeskPulse", menu)
        quit_action.triggered.connect(self.app.quit)
        menu.addAction(self.visibility_action)
        menu.addSeparator()
        menu.addAction(self.click_through_action)
        menu.addAction(self.top_action)
        self.theme_menu = menu.addMenu("主题")
        self._theme_actions: dict[str, QAction] = {}
        self._rebuild_theme_menu()
        menu.addAction(settings_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        menu.aboutToShow.connect(self._sync_tray)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        if self.show_tray:
            self.tray.show()

    def _rebuild_theme_menu(self) -> None:
        self.theme_menu.clear()
        self._theme_actions = {}
        group = QActionGroup(self.theme_menu)
        group.setExclusive(True)
        for theme in self.registry.ordered():
            action = QAction(theme.name, self.theme_menu)
            action.setCheckable(True)
            action.setActionGroup(group)
            action.triggered.connect(lambda _checked=False, theme_id=theme.id: self.change_theme(theme_id))
            self.theme_menu.addAction(action)
            self._theme_actions[theme.id] = action
        self._sync_theme_menu()

    def _connect_widget(self) -> None:
        self.widget.settingsRequested.connect(self.open_settings)
        self.widget.taskManagerRequested.connect(self.open_task_manager)
        self.widget.recycleBinRequested.connect(self.empty_recycle_bin)
        self.widget.diskSelected.connect(self.change_disk)
        self.widget.positionMoved.connect(self.save_position)
        self.widget.visibilityChanged.connect(self._visibility_changed)
        self.widget.recycle_button.cancelled.connect(self.show_toast)

    def start(self) -> None:
        self._restore_initial_position()
        self.widget.show()
        self.widget.set_click_through(self.settings.click_through)
        self.refresh_slow()
        self.refresh_fast()
        if self.store.last_error:
            QTimer.singleShot(200, lambda: self.show_toast(self.store.last_error, 5000))

    def _restore_initial_position(self) -> None:
        self.widget.adjustSize()
        if self.settings.x is not None and self.settings.y is not None:
            self.widget.move(self.settings.x, self.settings.y)
        self.ensure_visible(force_default=self.settings.x is None or self.settings.y is None)

    def ensure_visible(self, force_default: bool = False) -> None:
        if not force_default and self._position_is_visible(self.widget.geometry()):
            return
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        self.widget.adjustSize()
        x = available.right() - self.widget.width() - 24
        y = available.top() + 24
        self.widget.move(x, y)
        self.settings.x = x
        self.settings.y = y
        self.schedule_save()

    @staticmethod
    def _position_is_visible(geometry: QRect) -> bool:
        anchor = geometry.topLeft() + QPoint(50, 25)
        return any(
            screen.availableGeometry().contains(anchor)
            for screen in QGuiApplication.screens()
        )

    def _sync_tray(self) -> None:
        self.visibility_action.setText("隐藏悬浮窗" if self.widget.isVisible() else "显示悬浮窗")
        self.top_action.blockSignals(True)
        self.top_action.setChecked(self.settings.always_on_top)
        self.top_action.blockSignals(False)
        self.click_through_action.blockSignals(True)
        self.click_through_action.setChecked(self.settings.click_through)
        self.click_through_action.blockSignals(False)
        self._sync_theme_menu()

    def _sync_theme_menu(self) -> None:
        for theme_id, action in self._theme_actions.items():
            action.blockSignals(True)
            action.setChecked(theme_id == self.settings.theme)
            action.blockSignals(False)

    def change_theme(self, theme_id: str) -> None:
        if theme_id not in self.registry.themes:
            return
        self.settings.theme = theme_id
        self.widget.set_theme(self.registry.get(theme_id))
        self.save_settings()
        self._sync_theme_menu()

    def change_scale(self, percent: int) -> None:
        if percent == self.settings.scale and self.widget.scale.percent == percent:
            return
        self.settings.scale = percent
        self.widget.set_scale(percent)
        self.schedule_save()
        self.ensure_visible()

    def change_temperature(self, cool_below: float, hot_from: float, source: str) -> None:
        self.settings.cool_below = cool_below
        self.settings.hot_from = hot_from
        self.settings.temp_source = source
        self.temperature.set_thresholds(cool_below, hot_from)
        self.temperature.set_source_mode(source)
        self.temperature.reset()
        self.save_settings()
        self.refresh_fast()

    def _tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.toggle_visibility()

    def toggle_visibility(self) -> None:
        if self.widget.isVisible():
            self.widget.hide()
        else:
            self.widget.show()
            self.widget.raise_()
            self.ensure_visible()
        self._sync_tray()

    def _visibility_changed(self, visible: bool) -> None:
        if visible:
            self.monitor.reset_network_baseline()
            self.temperature.reset()
            self.refresh_fast()
            self.refresh_slow()
            self.fast_timer.start()
            self.slow_timer.start()
        else:
            self.fast_timer.stop()
            self.slow_timer.stop()
        self._sync_tray()

    def refresh_fast(self) -> None:
        if not self.widget.isVisible():
            return
        try:
            metrics = self.monitor.fast_metrics()
            self.widget.set_fast_metrics(metrics)
            self.widget.set_temperature(self.temperature.update(metrics.cpu_percent))
        except (OSError, RuntimeError) as exc:
            logging.warning("Fast metrics refresh failed: %s", exc)

    def refresh_slow(self) -> None:
        if not self.widget.isVisible():
            return
        try:
            self.widget.set_slow_metrics(self.monitor.slow_metrics())
        except (OSError, RuntimeError) as exc:
            logging.warning("Slow metrics refresh failed: %s", exc)

    def save_position(self, x: int, y: int) -> None:
        self.settings.x = x
        self.settings.y = y
        self.schedule_save()

    def schedule_save(self) -> None:
        if self.persist_settings:
            self.save_timer.start()

    def save_settings(self) -> None:
        if not self.persist_settings:
            return
        if not self.store.save(self.settings) and not self._storage_warning_shown:
            self._storage_warning_shown = True
            self.show_toast(self.store.last_error, 5000)

    def change_click_through(self, enabled: bool) -> None:
        if enabled and not QSystemTrayIcon.isSystemTrayAvailable():
            self.show_toast("系统托盘不可用，无法安全进入穿透模式")
            self._sync_tray()
            return
        self.settings.click_through = enabled
        self.widget.set_click_through(enabled)
        self.save_settings()
        self.show_toast("鼠标穿透已开启 · 右键托盘图标可恢复" if enabled else "已恢复窗口交互")
        self._sync_tray()

    def change_always_on_top(self, enabled: bool) -> None:
        self.settings.always_on_top = enabled
        self.widget.set_always_on_top(enabled)
        self.save_settings()
        self._sync_tray()

    def change_disk(self, mount: str) -> None:
        self.settings.selected_disk = mount
        self.schedule_save()

    def change_nic(self, name: str) -> None:
        self.settings.selected_nic = name
        self.monitor.selected_nic = name
        self.monitor.reset_network_baseline()
        self.save_settings()
        self.refresh_fast()

    def open_settings(self) -> None:
        if self.settings.click_through:
            return
        dialog = SettingsDialog(
            self.settings,
            self.monitor.available_interfaces(),
            str(self.store.path),
            self.registry,
            self.widget,
        )
        self._dialog = dialog
        dialog.opacityChanged.connect(self.change_opacity)
        dialog.alwaysOnTopChanged.connect(self.change_always_on_top)
        dialog.autoStartRequested.connect(self.change_auto_start)
        dialog.nicChanged.connect(self.change_nic)
        dialog.themeChanged.connect(self.change_theme)
        dialog.scaleChanged.connect(self.change_scale)
        dialog.temperatureChanged.connect(self.change_temperature)
        dialog.finished.connect(lambda _result: setattr(self, "_dialog", None))
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def change_opacity(self, value: int) -> None:
        self.settings.opacity = value
        self.widget.set_opacity(value)
        self.schedule_save()

    def change_auto_start(self, enabled: bool) -> None:
        success, message = set_auto_start(enabled)
        if success:
            self.settings.auto_start = enabled
            self.save_settings()
        elif self._dialog is not None:
            self._dialog.set_auto_start_checked(self.settings.auto_start)
        self.show_toast(message)

    def open_task_manager(self) -> None:
        # 放到后台线程：系统弹出权限确认时，悬浮窗不会卡住。
        if self._task_manager_worker is not None:
            return
        worker = TaskManagerWorker()
        self._task_manager_worker = worker
        worker.signals.finished.connect(self._task_manager_finished)
        QThreadPool.globalInstance().start(worker)

    def _task_manager_finished(self, _success: bool, message: str) -> None:
        self._task_manager_worker = None
        self.show_toast(message, 4000)

    def empty_recycle_bin(self) -> None:
        if self._recycle_worker is not None:
            return
        self.widget.set_recycle_busy(True)
        worker = RecycleWorker()
        self._recycle_worker = worker
        worker.signals.finished.connect(self._recycle_finished)
        QThreadPool.globalInstance().start(worker)

    def _recycle_finished(self, _success: bool, message: str) -> None:
        self._recycle_worker = None
        self.widget.set_recycle_busy(False)
        self.show_toast(message, 4000)

    def show_toast(self, message: str, duration_ms: int = 2800) -> None:
        if not message:
            return
        if self.widget.isVisible():
            self.toast.show_message(message, self.widget.frameGeometry(), duration_ms)

    def shutdown(self) -> None:
        if self._shutting_down:
            return
        self._shutting_down = True
        self.save_timer.stop()
        self.save_settings()
        self.fast_timer.stop()
        self.slow_timer.stop()
        self.tray.hide()
        self.toast.hide()


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DeskPulse system status widget")
    parser.add_argument("--version", action="version", version=f"DeskPulse {__version__}")
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="列出已加载的主题和温度读数，写入程序旁的 diagnostics.txt 后退出",
    )
    parser.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args(list(argv))


def _diagnose() -> int:
    """Report what the packaged program can see, without opening any window."""
    lines = [f"DeskPulse {__version__}"]
    try:
        lines.append(f"themes folder: {theme_pack_root()}")
        registry = ThemeRegistry()
        for theme in registry.ordered():
            lines.append(f"theme: {theme.id} = {theme.name}")
        for error in registry.errors:
            lines.append(f"skipped: {error}")
    except (OSError, RuntimeError) as exc:
        lines.append(f"themes: unavailable ({exc})")
    reader = ThermalZoneReader()
    zone = reader.read()
    if zone is None:
        lines.append(f"thermal zone: unavailable ({reader.error or 'no reading'}); the load estimate is used")
    else:
        lines.append(f"thermal zone: {zone:.1f} C")
    text = "\n".join(lines) + "\n"
    try:
        (application_directory() / "diagnostics.txt").write_text(text, encoding="utf-8")
    except OSError:
        pass
    if sys.stdout is not None:
        sys.stdout.write(text)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    if args.diagnose:
        return _diagnose()
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DeskPulse.Desktop.1")
        except (AttributeError, OSError):
            pass
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([sys.argv[0]])
    app.setApplicationName(__app_name__)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("DeskPulse")
    app.setWindowIcon(create_app_icon())
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    instance = SingleInstance()
    if not instance.acquire():
        QMessageBox.information(None, __app_name__, "DeskPulse 已在运行，请从系统托盘找到它。")
        return 0

    controller = DeskPulseController(app, persist_settings=not args.smoke_test)
    controller.start()
    app.aboutToQuit.connect(controller.shutdown)
    app.aboutToQuit.connect(instance.release)
    if args.smoke_test:
        QTimer.singleShot(2200, app.quit)
    return app.exec()
