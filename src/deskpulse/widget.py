from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .controls import HoldButton
from .formatting import clamp_percent, format_bytes, format_speed
from .models import BatteryStats, DiskStats, FastMetrics, SlowMetrics
from .win32_window import set_windows_click_through


class MetricRow(QFrame):
    def __init__(self, name: str, accent: str = "#858AF5", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("metricPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedHeight(76)
        self.name_label = QLabel(name)
        self.name_label.setObjectName("metricName")
        self.value_label = QLabel("—")
        self.value_label.setObjectName("metricValue")
        self.detail_label = QLabel("等待数据")
        self.detail_label.setObjectName("metricDetail")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(f"QProgressBar::chunk {{ background: {accent}; }}")

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.name_label)
        top.addStretch(1)
        top.addWidget(self.value_label)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)
        layout.addLayout(top)
        layout.addWidget(self.detail_label)
        layout.addWidget(self.progress)
        self.top_layout = top
        self.body_layout = layout
        for widget in (self.name_label, self.value_label, self.detail_label, self.progress):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def place_value_below_title(self) -> None:
        self.top_layout.removeWidget(self.value_label)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.body_layout.insertWidget(1, self.value_label)

    def set_progress(self, percent: float) -> None:
        self.progress.setValue(round(clamp_percent(percent)))


class ClickableMetricRow(MetricRow):
    clicked = Signal()

    def __init__(self, name: str, accent: str, parent=None) -> None:
        super().__init__(name, accent, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("单击切换固定磁盘")


    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class DesktopWidget(QWidget):
    settingsRequested = Signal()
    taskManagerRequested = Signal()
    recycleBinRequested = Signal()
    diskSelected = Signal(str)
    positionMoved = Signal(int, int)
    visibilityChanged = Signal(bool)
    pageChanged = Signal(str)

    def __init__(self, opacity: int = 85, always_on_top: bool = True) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.setObjectName("desktopWidget")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(214)
        self.setWindowTitle("DeskPulse")
        self.setToolTip("拖动空白区域移动；悬停暂停轮播")
        self.setWindowOpacity(opacity / 100.0)
        self._click_through = False
        self._dragging = False
        self._drag_offset = QPoint()
        self._disks: tuple[DiskStats, ...] = ()
        self._selected_disk: str | None = None
        self._hovered = False
        self._current_key = "cpu"

        self.card = QFrame()
        self.card.setObjectName("card")
        self.card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.card.installEventFilter(self)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(0, 0, 0, 105))
        self.card.setGraphicsEffect(shadow)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.addWidget(self.card)
        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(12, 10, 12, 11)
        layout.setSpacing(6)

        accent = QFrame()
        accent.setObjectName("accentLine")
        accent.setFixedHeight(2)
        accent.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(accent)

        header = QHBoxLayout()
        header.setSpacing(5)
        dot = QLabel("●")
        dot.setObjectName("liveDot")
        brand = QLabel("DESKPULSE")
        brand.setObjectName("brand")
        self.settings_button = QToolButton()
        self.settings_button.setObjectName("settingsButton")
        self.settings_button.setText("设置")
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.clicked.connect(self.settingsRequested)
        header.addWidget(dot)
        header.addWidget(brand)
        header.addStretch(1)
        header.addWidget(self.settings_button)
        layout.addLayout(header)
        dot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        brand.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.cpu_row = MetricRow("CPU", "#9297FF")
        self.memory_row = MetricRow("MEMORY", "#55C6D9")
        self.disk_row = ClickableMetricRow("DISK · 点击切换", "#E6B86E")
        self.network_row = MetricRow("NETWORK", "#75A7F7")
        self.network_row.place_value_below_title()
        self.network_row.value_label.setObjectName("networkValue")
        self.network_row.progress.hide()
        self.battery_row = MetricRow("BATTERY", "#68D0A4")
        for row in (self.cpu_row, self.memory_row, self.network_row, self.battery_row):
            row.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._pages = {
            "cpu": self.cpu_row,
            "memory": self.memory_row,
            "disk": self.disk_row,
            "network": self.network_row,
            "battery": self.battery_row,
        }
        self.stack = QStackedWidget()
        self.stack.installEventFilter(self)
        for row in self._pages.values():
            self.stack.addWidget(row)
        self.stack.setCurrentWidget(self.cpu_row)
        layout.addWidget(self.stack)
        self.disk_row.clicked.connect(self.cycle_disk)

        self._dots: list[QToolButton] = []
        indicators = QHBoxLayout()
        indicators.setContentsMargins(0, 0, 0, 0)
        indicators.setSpacing(5)
        indicators.addStretch(1)
        for index, name in enumerate(("CPU", "内存", "磁盘", "网络", "电池")):
            button = QToolButton()
            button.setObjectName("pageDot")
            button.setCheckable(True)
            button.setAutoExclusive(False)
            button.setFixedSize(11, 11)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip(f"查看{name}")
            button.clicked.connect(lambda _checked=False, i=index: self._select_page(i, manual=True))
            self._dots.append(button)
            indicators.addWidget(button)
        indicators.addStretch(1)
        layout.addLayout(indicators)

        actions = QHBoxLayout()
        actions.setSpacing(6)
        self.task_button = QPushButton("任务管理器")
        self.task_button.setObjectName("compactButton")
        self.task_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.task_button.clicked.connect(self.taskManagerRequested)
        self.recycle_button = HoldButton("清空回收站")
        self.recycle_button.setObjectName("dangerButton")
        self.recycle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recycle_button.setToolTip("长按 1.5 秒执行；松开、移出或按 Esc 取消")
        self.recycle_button.holdCompleted.connect(self.recycleBinRequested)
        actions.addWidget(self.task_button, 1)
        actions.addWidget(self.recycle_button, 1)
        layout.addLayout(actions)

        self._carousel_timer = QTimer(self)
        self._carousel_timer.setInterval(3200)
        self._carousel_timer.timeout.connect(self._advance_page)
        self._sync_dots()

    def _page_keys(self) -> list[str]:
        return [
            key for key, row in self._pages.items() if self.stack.indexOf(row) >= 0
        ]

    def _sync_dots(self) -> None:
        keys = self._page_keys()
        for index, button in enumerate(self._dots):
            button.setVisible(index < len(keys))
            button.setChecked(index < len(keys) and keys[index] == self._current_key)

    def _select_page(self, index: int, manual: bool = False) -> None:
        keys = self._page_keys()
        if not keys:
            return
        index %= len(keys)
        self._current_key = keys[index]
        self.stack.setCurrentWidget(self._pages[self._current_key])
        self._sync_dots()
        if manual and not self._hovered:
            self._carousel_timer.start()
        self.pageChanged.emit(self._current_key)

    def _advance_page(self) -> None:
        keys = self._page_keys()
        if self._current_key not in keys:
            self._current_key = keys[0]
        current = keys.index(self._current_key)
        self._select_page((current + 1) % len(keys))

    def _sync_carousel(self) -> None:
        if self.isVisible() and not self._hovered:
            self._carousel_timer.start()
        else:
            self._carousel_timer.stop()

    def enterEvent(self, event) -> None:
        self._hovered = True
        self._sync_carousel()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self._sync_carousel()
        super().leaveEvent(event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.visibilityChanged.emit(True)
        self._sync_carousel()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._carousel_timer.stop()
        self.visibilityChanged.emit(False)

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide()

    def eventFilter(self, watched, event) -> bool:
        if watched in (self.card, getattr(self, "stack", None)) and not self._click_through:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._dragging = True
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if event.type() == QEvent.Type.MouseMove and self._dragging:
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
            if event.type() == QEvent.Type.MouseButtonRelease and self._dragging:
                self._dragging = False
                self.positionMoved.emit(self.x(), self.y())
                return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self._click_through:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging and not self._click_through:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._dragging:
            self._dragging = False
            self.positionMoved.emit(self.x(), self.y())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def set_opacity(self, opacity: int) -> None:
        self.setWindowOpacity(min(100, max(30, opacity)) / 100.0)

    def set_always_on_top(self, enabled: bool) -> None:
        visible = self.isVisible()
        position = self.pos()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        self.move(position)
        if visible:
            self.show()
        self.set_click_through(self._click_through)

    def set_click_through(self, enabled: bool) -> None:
        self._click_through = enabled
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, enabled)
        if enabled:
            self._hovered = False
            self._sync_carousel()
        if self.winId():
            set_windows_click_through(int(self.winId()), enabled)

    def set_recycle_busy(self, busy: bool) -> None:
        self.recycle_button.setDisabled(busy)
        self.recycle_button.setText("清空中…" if busy else "清空回收站")

    def set_fast_metrics(self, metrics: FastMetrics) -> None:
        self.cpu_row.value_label.setText(f"{metrics.cpu_percent:.0f}%")
        self.cpu_row.detail_label.setText("处理器总占用")
        self.cpu_row.set_progress(metrics.cpu_percent)
        memory = metrics.memory
        self.memory_row.value_label.setText(f"{memory.percent:.0f}%")
        self.memory_row.detail_label.setText(
            f"{format_bytes(memory.used)} / {format_bytes(memory.total)}"
        )
        self.memory_row.set_progress(memory.percent)
        network = metrics.network
        self.network_row.value_label.setText(
            f"↓ {format_speed(network.download_bps)}   ↑ {format_speed(network.upload_bps)}"
        )
        font_metrics = self.network_row.detail_label.fontMetrics()
        display_name = font_metrics.elidedText(
            network.display_name, Qt.TextElideMode.ElideMiddle, 160
        )
        self.network_row.detail_label.setText(display_name)
        self.network_row.detail_label.setToolTip(network.display_name)

    def set_slow_metrics(self, metrics: SlowMetrics) -> None:
        self._disks = metrics.disks
        if self._disks:
            self._show_disk(self._current_disk())
        else:
            self.disk_row.name_label.setText("DISK")
            self.disk_row.value_label.setText("—")
            self.disk_row.detail_label.setText("未检测到固定磁盘")
            self.disk_row.set_progress(0)
        self._show_battery(metrics.battery)
        self.adjustSize()

    def _current_disk(self) -> DiskStats:
        if self._selected_disk:
            for disk in self._disks:
                if disk.mount.lower() == self._selected_disk.lower():
                    return disk
        self._selected_disk = self._disks[0].mount
        return self._disks[0]

    def select_disk(self, mount: str | None) -> None:
        self._selected_disk = mount
        if self._disks:
            self._show_disk(self._current_disk())

    def cycle_disk(self) -> None:
        if len(self._disks) < 2:
            return
        current = self._current_disk()
        index = self._disks.index(current)
        selected = self._disks[(index + 1) % len(self._disks)]
        self._selected_disk = selected.mount
        self._show_disk(selected)
        self.diskSelected.emit(selected.mount)

    def _show_disk(self, disk: DiskStats) -> None:
        self.disk_row.value_label.setText(f"{disk.name}  {disk.percent:.0f}%")
        self.disk_row.detail_label.setText(f"剩余 {format_bytes(disk.free)}")
        self.disk_row.set_progress(disk.percent)

    def _show_battery(self, battery: BatteryStats | None) -> None:
        if battery is None:
            if self._current_key == "battery":
                self._select_page(0)
            self.stack.removeWidget(self.battery_row)
            self.battery_row.hide()
            self._sync_dots()
            return
        self.battery_row.value_label.setText(f"{battery.percent:.0f}%")
        if battery.plugged and battery.percent >= 100:
            state = "电源已连接 · 已充满"
        elif battery.plugged:
            state = "电源已连接 · 充电中"
        else:
            state = "使用电池供电"
        self.battery_row.detail_label.setText(state)
        self.battery_row.set_progress(battery.percent)
        if self.stack.indexOf(self.battery_row) < 0:
            self.battery_row.show()
            self.stack.addWidget(self.battery_row)
        self._sync_dots()

