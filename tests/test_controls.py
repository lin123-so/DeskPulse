import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from deskpulse.controls import HoldButton


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance() or QApplication([])
    yield application


def test_hold_button_completes_only_after_duration(app):
    button = HoldButton("长按清空", duration_ms=120)
    completed = []
    button.holdCompleted.connect(lambda: completed.append(True))
    button.show()
    QTest.qWait(20)
    QTest.mouseMove(button, button.rect().center())
    QTest.mousePress(button, Qt.MouseButton.LeftButton)
    QTest.qWait(180)
    QTest.mouseRelease(button, Qt.MouseButton.LeftButton)

    assert completed == [True]
    assert button.text() == "长按清空"
    button.close()


def test_hold_button_cancels_short_press(app):
    button = HoldButton("长按清空", duration_ms=120)
    completed = []
    cancelled = []
    button.holdCompleted.connect(lambda: completed.append(True))
    button.cancelled.connect(cancelled.append)
    button.show()
    QTest.qWait(20)
    QTest.mouseMove(button, button.rect().center())
    QTest.mousePress(button, Qt.MouseButton.LeftButton)
    QTest.qWait(30)
    QTest.mouseRelease(button, Qt.MouseButton.LeftButton)

    assert completed == []
    assert len(cancelled) == 1
    button.close()
