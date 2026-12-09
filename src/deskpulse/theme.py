APP_STYLESHEET = """
QWidget {
    color: #E8EBF2;
    font-family: "Segoe UI", "Microsoft YaHei UI";
    font-size: 12px;
}
QFrame#card {
    background: rgba(15, 19, 28, 242);
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 14px;
}
QFrame#accentLine {
    border: none;
    border-radius: 1px;
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #7772E2, stop:0.5 #4F9FBF, stop:1 #55B98F
    );
}
QFrame#metricPanel {
    background: rgba(255, 255, 255, 10);
    border: 1px solid rgba(255, 255, 255, 13);
    border-radius: 10px;
}
QLabel#brand {
    color: #F5F7FB;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#liveDot {
    color: #67D5AE;
    font-size: 15px;
}
QLabel#metricName {
    color: #929BAC;
    font-size: 10px;
    font-weight: 600;
}
QLabel#metricValue {
    color: #F2F4F8;
    font-size: 18px;
    font-weight: 650;
}
QLabel#networkValue {
    color: #F2F4F8;
    font-size: 11px;
    font-weight: 600;
}
QLabel#metricDetail {
    color: #8D96A8;
    font-size: 10px;
}
QProgressBar {
    background: rgba(255, 255, 255, 14);
    border: none;
    border-radius: 2px;
    max-height: 4px;
    min-height: 4px;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 2px;
    background: #858AF5;
}
QPushButton, QToolButton {
    background: rgba(255, 255, 255, 12);
    border: 1px solid rgba(255, 255, 255, 15);
    border-radius: 8px;
    color: #DDE2EB;
    padding: 7px 10px;
}
QPushButton:hover, QToolButton:hover {
    background: rgba(255, 255, 255, 24);
    border-color: rgba(255, 255, 255, 28);
}
QPushButton:pressed, QToolButton:pressed {
    background: rgba(255, 255, 255, 30);
}
QPushButton:disabled {
    color: #6F7787;
    background: rgba(255, 255, 255, 7);
}
QPushButton#dangerButton {
    color: #F1B4B8;
    background: rgba(213, 89, 99, 15);
    border-color: rgba(213, 89, 99, 35);
}
QPushButton#dangerButton:hover {
    color: #FFD6D9;
    background: rgba(213, 89, 99, 28);
}
QPushButton#compactButton {
    padding: 5px 3px;
    border-radius: 7px;
    font-size: 11px;
}
QToolButton#pageDot {
    background: #374050;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 0;
}
QToolButton#pageDot:hover { background: #596477; }
QToolButton#pageDot:checked {
    background: #969BFF;
    border-color: #B3B6FF;
}
QToolButton#settingsButton {
    border: none;
    background: transparent;
    color: #9CA5B5;
    padding: 4px 6px;
    font-size: 11px;
}
QDialog, QMenu {
    background: #171C26;
    color: #E8EBF2;
    border: 1px solid #303746;
}
QMenu { padding: 6px; }
QMenu::item { padding: 7px 24px; border-radius: 5px; }
QMenu::item:selected { background: #30384A; }
QMenu::separator { height: 1px; background: #303746; margin: 5px 8px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid #596273; background: #202633;
}
QCheckBox::indicator:checked { background: #777DE6; border-color: #8D92F1; }
QSlider::groove:horizontal {
    height: 4px; border-radius: 2px; background: #343B49;
}
QSlider::sub-page:horizontal { background: #858AF5; border-radius: 2px; }
QSlider::handle:horizontal {
    width: 14px; margin: -5px 0; border-radius: 7px; background: #D8DBFF;
}
QComboBox {
    background: #202633; border: 1px solid #38404E;
    border-radius: 7px; padding: 6px 9px; min-width: 160px;
}
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background: #202633; border: 1px solid #38404E;
    selection-background-color: #3A4254; color: #E8EBF2;
}
QDialogButtonBox QPushButton { min-width: 64px; }
"""
