from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def create_app_icon(size: int = 64) -> QIcon:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor("#171D29")))
    margin = size * 0.06
    painter.drawRoundedRect(
        margin, margin, size - 2 * margin, size - 2 * margin, size * 0.22, size * 0.22
    )
    path = QPainterPath()
    points = [
        (0.20, 0.54),
        (0.32, 0.54),
        (0.40, 0.32),
        (0.51, 0.72),
        (0.61, 0.45),
        (0.80, 0.45),
    ]
    path.moveTo(QPointF(size * points[0][0], size * points[0][1]))
    for x, y in points[1:]:
        path.lineTo(QPointF(size * x, size * y))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(
        QPen(
            QColor("#9297FF"),
            max(2.0, size * 0.065),
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    painter.drawPath(path)
    painter.end()
    return QIcon(pixmap)
