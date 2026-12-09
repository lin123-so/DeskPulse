from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QLabel, QPushButton


class HoldButton(QPushButton):
    holdCompleted = Signal()
    cancelled = Signal(str)

    def __init__(self, text: str, duration_ms: int = 1500, parent=None) -> None:
        super().__init__(text, parent)
        self._default_text = text
        self._duration_ms = duration_ms
        self._holding = False
        self._completed = False
        self._progress = 0.0
        self._elapsed = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._advance)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._holding = True
            self._completed = False
            self._progress = 0.0
            self._elapsed.start()
            self.setText("继续按住，松开取消")
            self._timer.start()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        was_holding = self._holding
        completed = self._completed
        if was_holding and not completed:
            self._cancel("已取消，未清空回收站")
        super().mouseReleaseEvent(event)
        if completed:
            self._completed = False

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.KeyboardKey.Key_Escape and self._holding:
            self._cancel("已取消，未清空回收站")
            event.accept()
            return
        super().keyPressEvent(event)

    def _advance(self) -> None:
        if not self._holding:
            return
        if not self.underMouse():
            self._cancel("指针已移出，未清空回收站")
            return
        self._progress = min(1.0, self._elapsed.elapsed() / self._duration_ms)
        self.update()
        if self._progress >= 1.0:
            self._holding = False
            self._completed = True
            self._timer.stop()
            self.setDown(False)
            self._reset_appearance()
            self.holdCompleted.emit()

    def _cancel(self, message: str) -> None:
        self._holding = False
        self._timer.stop()
        self.setDown(False)
        self._reset_appearance()
        self.cancelled.emit(message)

    def _reset_appearance(self) -> None:
        self._progress = 0.0
        self.setText(self._default_text)
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self._holding or self._progress <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = int((self.width() - 6) * self._progress)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#E36C76"))
        painter.drawRoundedRect(3, self.height() - 5, width, 3, 1.5, 1.5)
        painter.end()


class Toast(QLabel):
    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowTransparentForInput,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setMaximumWidth(300)
        self.setStyleSheet(
            "QLabel { background: #242B38; color: #F0F2F7; border: 1px solid #465063;"
            "border-radius: 9px; padding: 10px 13px; font-size: 12px; }"
        )
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text: str, anchor, duration_ms: int = 2800) -> None:
        self._timer.stop()
        self.setText(text)
        self.adjustSize()
        x = anchor.x() + (anchor.width() - self.width()) // 2
        y = anchor.y() + anchor.height() + 8
        self.move(x, y)
        self.show()
        self.raise_()
        self._timer.start(duration_ms)
