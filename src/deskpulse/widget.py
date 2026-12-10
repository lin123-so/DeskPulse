from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QMouseEvent, QPixmap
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
from .temperature import TemperatureReading
from .theme import Palette, STATES, Theme, UIScale, bubble_stylesheet, widget_stylesheet
from .win32_window import set_windows_click_through

CARD_WIDTH = 246
CARD_MARGINS = (12, 10, 12, 11)
MARGIN = 6
MASCOT_HEIGHT = 116
MASCOT_OVERLAP = 0.36
DRAG_THRESHOLD = 6
PAGE_NAMES = {
    "cpu": "CPU",
    "memory": "内存",
    "disk": "磁盘",
    "network": "网络",
    "battery": "电池",
    "temperature": "温度",
}


class MetricRow(QFrame):
    def __init__(self, name: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("metricPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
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
        self.progress_color = "#858AF5"
        self.track_color = "#30374A"
        self._scale_hint = UIScale(100)

        self.top_layout = QHBoxLayout()
        self.top_layout.setContentsMargins(0, 0, 0, 0)
        self.top_layout.addWidget(self.name_label)
        self.top_layout.addStretch(1)
        self.top_layout.addWidget(self.value_label)
        self.body_layout = QVBoxLayout(self)
        self.body_layout.setContentsMargins(10, 8, 10, 8)
        self.body_layout.setSpacing(4)
        self.body_layout.addLayout(self.top_layout)
        self.body_layout.addWidget(self.detail_label)
        self.body_layout.addWidget(self.progress)
        for widget in (self.name_label, self.value_label, self.detail_label, self.progress):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def place_value_below_title(self) -> None:
        self.top_layout.removeWidget(self.value_label)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.body_layout.insertWidget(1, self.value_label)

    def style(self, panel_height: int, show_detail: bool, scale: UIScale) -> None:
        self.setFixedHeight(panel_height)
        self.detail_label.setVisible(show_detail)
        margins = [scale.px(value) for value in (10, 8, 10, 8)]
        self.body_layout.setContentsMargins(*margins)
        self.body_layout.setSpacing(scale.px(4))
        self._style_progress(scale)

    def set_progress(self, percent: float) -> None:
        self.progress.setValue(round(clamp_percent(percent)))

    def set_progress_color(self, color: str, track: str | None = None) -> None:
        self.progress_color = color
        if track is not None:
            self.track_color = track
        self._style_progress(self._scale_hint)

    def _style_progress(self, scale: UIScale) -> None:
        self._scale_hint = scale
        bar = scale.px(2)
        height = scale.px(4)
        self.progress.setStyleSheet(
            f"QProgressBar {{ background: {self.track_color}; border: none; border-radius: {bar}px;"
            f" max-height: {height}px; min-height: {height}px; }}"
            f"QProgressBar::chunk {{ border-radius: {bar}px; background: {self.progress_color}; }}"
        )


class ClickableMetricRow(MetricRow):
    clicked = Signal()

    def __init__(self, name: str, parent=None) -> None:
        super().__init__(name, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("单击切换固定磁盘")

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class Mascot(QLabel):
    """The theme character. A click opens the temperature bubble; dragging moves the widget."""

    clicked = Signal()
    dragMoved = Signal(QPoint)
    dragFinished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("mascot")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("点击查看温度")
        self._source: QPixmap | None = None
        self._press_pos: QPoint | None = None
        self._dragging = False

    def set_image(self, pixmap: QPixmap | None) -> None:
        self._source = pixmap
        self._rescale()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rescale()

    def _rescale(self) -> None:
        if self._source is None or self.width() <= 0 or self.height() <= 0:
            self.clear()
            return
        ratio = self.devicePixelRatioF()
        scaled = self._source.scaled(
            self.size() * ratio,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        scaled.setDevicePixelRatio(ratio)
        super().setPixmap(scaled)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press_pos is not None:
            moved = event.position().toPoint() - self._press_pos
            if not self._dragging and moved.manhattanLength() >= DRAG_THRESHOLD:
                self._dragging = True
            if self._dragging:
                self.dragMoved.emit(event.globalPosition().toPoint() - self._press_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._press_pos is not None and event.button() == Qt.MouseButton.LeftButton:
            dragging = self._dragging
            self._press_pos = None
            self._dragging = False
            event.accept()
            if dragging:
                self.dragFinished.emit()
            elif self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
            return
        super().mouseReleaseEvent(event)


class Bubble(QLabel):
    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setObjectName("bubble")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_text(self, text: str, anchor: QPoint, duration_ms: int = 3600) -> None:
        self._timer.stop()
        self.setText(text)
        self.adjustSize()
        screen = QGuiApplication.screenAt(anchor) or QGuiApplication.primaryScreen()
        x = anchor.x() - self.width()
        y = anchor.y()
        if screen is not None:
            area = screen.availableGeometry()
            x = max(area.left() + 4, min(x, area.right() - self.width() - 4))
            y = max(area.top() + 4, min(y, area.bottom() - self.height() - 4))
        self.move(x, y)
        self.show()
        self.raise_()
        self._timer.start(duration_ms)


class DesktopWidget(QWidget):
    settingsRequested = Signal()
    taskManagerRequested = Signal()
    recycleBinRequested = Signal()
    diskSelected = Signal(str)
    positionMoved = Signal(int, int)
    visibilityChanged = Signal(bool)
    pageChanged = Signal(str)

    def __init__(self, opacity: int = 85, always_on_top: bool = True, theme: Theme | None = None) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.setObjectName("desktopWidget")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("DeskPulse")
        self.setToolTip("拖动卡片空白区域移动；悬停暂停轮播")
        self.setWindowOpacity(opacity / 100.0)
        self._click_through = False
        self._dragging = False
        self._drag_offset = QPoint()
        self._disks: tuple[DiskStats, ...] = ()
        self._selected_disk: str | None = None
        self._hovered = False
        self._current_key = "cpu"
        self._scale = UIScale(100)
        self._theme: Theme | None = None
        self._palette = Palette.from_dict(None)
        self._fast: FastMetrics | None = None
        self._slow: SlowMetrics | None = None
        self._temperature: TemperatureReading | None = None
        self._mascot_state: str | None = None

        self.card = QFrame(self)
        self.card.setObjectName("card")
        self.card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.card.installEventFilter(self)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(0, 0, 0, 105))
        self.card.setGraphicsEffect(shadow)

        self.card_layout = QVBoxLayout(self.card)
        self.card_layout.setSpacing(6)
        accent = QFrame()
        accent.setObjectName("accentLine")
        accent.setFixedHeight(2)
        accent.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.card_layout.addWidget(accent)

        header = QHBoxLayout()
        header.setSpacing(5)
        dot = QLabel("●")
        dot.setObjectName("liveDot")
        brand = QLabel("DESKPULSE")
        brand.setObjectName("brand")
        self.temp_chip = QLabel("--°C")
        self.temp_chip.setObjectName("tempChip")
        self.temp_chip.setToolTip("当前温度")
        self.settings_button = QToolButton()
        self.settings_button.setObjectName("settingsButton")
        self.settings_button.setText("设置")
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.clicked.connect(self.settingsRequested)
        header.addWidget(dot)
        header.addWidget(brand)
        header.addStretch(1)
        header.addWidget(self.temp_chip)
        header.addWidget(self.settings_button)
        for label in (dot, brand, self.temp_chip):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.header_layout = header
        self.card_layout.addLayout(header)

        self.cpu_row = MetricRow("CPU")
        self.memory_row = MetricRow("MEMORY")
        self.disk_row = ClickableMetricRow("DISK · 点击切换")
        self.network_row = MetricRow("NETWORK")
        self.network_row.place_value_below_title()
        self.network_row.value_label.setObjectName("networkValue")
        self.network_row.progress.hide()
        self.battery_row = MetricRow("BATTERY")
        self.temperature_row = MetricRow("TEMP")
        for row in (self.cpu_row, self.memory_row, self.network_row, self.battery_row, self.temperature_row):
            row.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._pages = {
            "cpu": self.cpu_row,
            "memory": self.memory_row,
            "disk": self.disk_row,
            "network": self.network_row,
            "battery": self.battery_row,
            "temperature": self.temperature_row,
        }
        self.stack = QStackedWidget()
        self.stack.installEventFilter(self)
        for row in self._pages.values():
            self.stack.addWidget(row)
        self.stack.setCurrentWidget(self.cpu_row)
        self.disk_row.clicked.connect(self.cycle_disk)

        self._dots: list[QToolButton] = []
        indicators = QHBoxLayout()
        indicators.setContentsMargins(0, 0, 0, 0)
        indicators.setSpacing(5)
        indicators.addStretch(1)
        for index, key in enumerate(self._pages):
            button = QToolButton()
            button.setObjectName("pageDot")
            button.setCheckable(True)
            button.setAutoExclusive(False)
            button.setFixedSize(11, 11)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip(f"查看{PAGE_NAMES[key]}")
            button.clicked.connect(lambda _checked=False, i=index: self._select_page(i, manual=True))
            self._dots.append(button)
            indicators.addWidget(button)
        indicators.addStretch(1)
        self.indicators = indicators

        actions = QHBoxLayout()
        actions.setSpacing(6)
        self.task_button = QPushButton("任务管理器")
        self.task_button.setObjectName("compactButton")
        self.task_button.setProperty("compact", True)
        self.task_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.task_button.clicked.connect(self.taskManagerRequested)
        self.recycle_button = HoldButton("清空回收站")
        self.recycle_button.setObjectName("dangerButton")
        self.recycle_button.setProperty("compact", True)
        self.recycle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recycle_button.setToolTip("长按 1.5 秒执行；松开、移出或按 Esc 取消")
        self.recycle_button.holdCompleted.connect(self.recycleBinRequested)
        actions.addWidget(self.task_button, 1)
        actions.addWidget(self.recycle_button, 1)
        self.actions = actions

        # The body keeps clear of the part of the character that overlaps the card.
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(6)
        self.body_layout.addWidget(self.stack)
        self.body_layout.addLayout(indicators)
        self.body_layout.addLayout(actions)
        self.card_layout.addWidget(self.body)

        self.mascot = Mascot(self)
        self.mascot.clicked.connect(self._show_bubble)
        self.mascot.dragMoved.connect(self._drag_to)
        self.mascot.dragFinished.connect(lambda: self.positionMoved.emit(self.x(), self.y()))
        self.bubble = Bubble()

        self._carousel_timer = QTimer(self)
        self._carousel_timer.setInterval(3200)
        self._carousel_timer.timeout.connect(self._advance_page)

        self.set_theme(theme, initial=True)
        self.set_scale(100)
        self._sync_dots()

    # ----- theme and scale -------------------------------------------------

    def set_theme(self, theme: Theme | None, initial: bool = False) -> None:
        if theme is None:
            return
        self._theme = theme
        self._palette = theme.palette
        self._mascot_state = None
        self._relayout()

    @property
    def theme(self) -> Theme | None:
        return self._theme

    @property
    def scale(self) -> UIScale:
        return self._scale

    def set_scale(self, percent: int) -> None:
        self._scale = UIScale(percent)
        self._relayout()

    def _mascot_box(self) -> tuple[int, int]:
        height = self._scale.px(MASCOT_HEIGHT)
        aspect = 0.8
        if self._theme is not None:
            widths = []
            for state in STATES:
                pixmap = self._theme.mascot(state)
                if pixmap is not None and pixmap.height() > 0:
                    widths.append(pixmap.width() / pixmap.height())
            if widths:
                aspect = max(widths)
        return max(1, round(height * aspect)), height

    def _relayout(self) -> None:
        scale = self._scale
        palette = self._palette
        self.setStyleSheet(widget_stylesheet(palette, scale))
        self.bubble.setStyleSheet(bubble_stylesheet(palette, scale))
        margins = [scale.px(value) for value in CARD_MARGINS]
        self.card_layout.setContentsMargins(*margins)
        self.card_layout.setSpacing(scale.px(6))
        self.card.setFixedWidth(scale.px(CARD_WIDTH))
        self.header_layout.setSpacing(scale.px(5))
        self.body_layout.setSpacing(scale.px(6))
        self.actions.setSpacing(scale.px(6))
        self.indicators.setSpacing(scale.px(5))

        box_width, _ = self._mascot_box()
        overlap = round(box_width * MASCOT_OVERLAP)
        self.body_layout.setContentsMargins(0, 0, overlap, 0)
        self._mascot_overlap = overlap

        compact, large = scale.compact, scale.large
        panel_height = scale.px(58 if compact else 76)
        for row in self._pages.values():
            row.style(panel_height, show_detail=not compact, scale=scale)
        row_colors = {
            "cpu": self.cpu_row,
            "memory": self.memory_row,
            "disk": self.disk_row,
            "network": self.network_row,
            "battery": self.battery_row,
        }
        for key, row in row_colors.items():
            row.set_progress_color(palette.metric_color(key), palette.track)
        for index, button in enumerate(self._dots):
            size = scale.px(11)
            button.setFixedSize(size, size)
        self.dots_visible = not compact
        self.temp_chip.setVisible(large)
        self.stack.setFixedHeight(panel_height)

        card_width = scale.px(CARD_WIDTH)
        margin = scale.px(MARGIN)
        self._margin = margin
        self._overlap = overlap
        self.card_layout.activate()
        card_height = self.card.sizeHint().height()
        self._card_rect = QRect(margin, margin, card_width, card_height)
        total_width = 2 * margin + card_width + (box_width - overlap)
        self.setFixedSize(total_width, 2 * margin + card_height)
        self._position_mascot()
        self._sync_dots()
        self._render_all()

    def _content_width(self) -> int:
        """Width available to text inside a metric panel."""
        return max(
            40,
            self._card_rect.width()
            - 2 * self._scale.px(CARD_MARGINS[0])
            - self._overlap
            - 2 * self._scale.px(10),
        )

    def _position_mascot(self) -> None:
        box_width, box_height = self._mascot_box()
        card = self._card_rect
        x = card.right() + 1 - self._overlap
        y = max(self._margin, card.bottom() + 1 - box_height + self._scale.px(3))
        self.mascot.setGeometry(x, y, box_width, box_height)
        self.card.setGeometry(card)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if getattr(self, "_card_rect", None) is not None:
            self._position_mascot()

    # ----- pages -----------------------------------------------------------

    def _page_keys(self) -> list[str]:
        return [key for key, row in self._pages.items() if self.stack.indexOf(row) >= 0]

    def _sync_dots(self) -> None:
        keys = self._page_keys()
        for index, button in enumerate(self._dots):
            button.setVisible(self.dots_visible and index < len(keys))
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

    def _show_bubble(self) -> None:
        reading = self._temperature
        if reading is None:
            return
        lines = [f"{reading.celsius:.0f}°C · {reading.state_label}", f"来源：{reading.source_label}"]
        if reading.source == "estimate":
            lines.append("读不到硬件温度时按 CPU 负载估算")
        anchor = self.mapToGlobal(QPoint(self.mascot.x() - self._scale.px(4), self.mascot.y() + self._scale.px(6)))
        self.bubble.show_text("\n".join(lines), anchor)

    # ----- window behaviour ------------------------------------------------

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
        self.bubble.hide()
        self.visibilityChanged.emit(False)

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide()

    def _begin_drag(self, global_pos: QPoint) -> None:
        self._dragging = True
        self._drag_offset = global_pos - self.frameGeometry().topLeft()
        self.bubble.hide()

    def _drag_to(self, mascot_top_left: QPoint) -> None:
        self.move(mascot_top_left - self.mascot.pos())

    def _end_drag(self) -> None:
        self._dragging = False
        self.positionMoved.emit(self.x(), self.y())

    def eventFilter(self, watched, event) -> bool:
        if watched in (self.card, getattr(self, "stack", None)) and not self._click_through:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._begin_drag(event.globalPosition().toPoint())
                return True
            if event.type() == QEvent.Type.MouseMove and self._dragging:
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
            if event.type() == QEvent.Type.MouseButtonRelease and self._dragging:
                self._end_drag()
                return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self._click_through:
            self._begin_drag(event.globalPosition().toPoint())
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
            self._end_drag()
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
            self.bubble.hide()
            self._sync_carousel()
        if self.winId():
            set_windows_click_through(int(self.winId()), enabled)

    def set_recycle_busy(self, busy: bool) -> None:
        self.recycle_button.setDisabled(busy)
        self.recycle_button.setText("清空中…" if busy else "清空回收站")

    # ----- data ------------------------------------------------------------

    def _render_all(self) -> None:
        if self._fast is not None:
            self._render_fast(self._fast)
        if self._slow is not None:
            self._render_slow(self._slow)
        if self._temperature is not None:
            self._render_temperature(self._temperature)

    def set_fast_metrics(self, metrics: FastMetrics) -> None:
        self._fast = metrics
        self._render_fast(metrics)

    def _render_fast(self, metrics: FastMetrics) -> None:
        scale = self._scale
        if metrics.cpu_count:
            detail = f"处理器总占用 · {metrics.cpu_count} 逻辑处理器"
        else:
            detail = "处理器总占用"
        self.cpu_row.value_label.setText(f"{metrics.cpu_percent:.0f}%")
        self.cpu_row.detail_label.setText(detail if scale.large else "处理器总占用")
        self.cpu_row.set_progress(metrics.cpu_percent)

        memory = metrics.memory
        used, total = format_bytes(memory.used), format_bytes(memory.total)
        self.memory_row.value_label.setText(f"{memory.percent:.0f}%")
        self.memory_row.detail_label.setText(
            f"已用 {used} / 共 {total}" if scale.large else f"{used} / {total}"
        )
        self.memory_row.set_progress(memory.percent)

        network = metrics.network
        self.network_row.value_label.setText(
            f"↓ {format_speed(network.download_bps)}   ↑ {format_speed(network.upload_bps)}"
        )
        self.network_row.detail_label.ensurePolished()
        font_metrics = self.network_row.detail_label.fontMetrics()
        width = self._content_width()
        display_name = font_metrics.elidedText(
            network.display_name, Qt.TextElideMode.ElideMiddle, width
        )
        if scale.large:
            self.network_row.detail_label.setText(
                f"{display_name} · 下载 {format_speed(network.download_bps)} 上传 {format_speed(network.upload_bps)}"
            )
        else:
            self.network_row.detail_label.setText(display_name)
        self.network_row.detail_label.setToolTip(network.display_name)

    def set_slow_metrics(self, metrics: SlowMetrics) -> None:
        self._slow = metrics
        self._render_slow(metrics)

    def _render_slow(self, metrics: SlowMetrics) -> None:
        self._disks = metrics.disks
        if self._disks:
            self._show_disk(self._current_disk())
        else:
            self.disk_row.name_label.setText("DISK")
            self.disk_row.value_label.setText("—")
            self.disk_row.detail_label.setText("未检测到固定磁盘")
            self.disk_row.set_progress(0)
        self._show_battery(metrics.battery)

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
        scale = self._scale
        self.disk_row.value_label.setText(f"{disk.name}  {disk.percent:.0f}%")
        free = format_bytes(disk.free)
        if scale.large:
            used = format_bytes(disk.total - disk.free)
            self.disk_row.detail_label.setText(
                f"已用 {used} / 共 {format_bytes(disk.total)} · 剩余 {free}"
            )
        else:
            self.disk_row.detail_label.setText(f"剩余 {free}")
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

    def set_temperature(self, reading: TemperatureReading) -> None:
        self._temperature = reading
        self._render_temperature(reading)

    def _render_temperature(self, reading: TemperatureReading) -> None:
        palette = self._palette
        scale = self._scale
        color = palette.state_color(reading.state)
        self.temperature_row.value_label.setText(f"{reading.celsius:.0f}°C")
        if scale.compact:
            detail = reading.state_label
        elif scale.large:
            detail = f"数据来源：{reading.source_label} · {reading.state_label}"
        else:
            detail = f"{reading.source_label} · {reading.state_label}"
        self.temperature_row.detail_label.setText(detail)
        self.temperature_row.detail_label.setVisible(not scale.compact)
        self.temperature_row.set_progress((reading.celsius - 30.0) / 0.7)
        self.temperature_row.set_progress_color(color, palette.track)
        self.temp_chip.setText(f"{reading.celsius:.0f}°C")
        self.temp_chip.setStyleSheet(f"color: {color};")
        if self._theme is not None and self._mascot_state != reading.state:
            self._mascot_state = reading.state
            self.mascot.set_image(self._theme.mascot(reading.state))
