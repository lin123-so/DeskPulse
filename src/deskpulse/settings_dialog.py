from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .config import Settings


class SettingsDialog(QDialog):
    opacityChanged = Signal(int)
    alwaysOnTopChanged = Signal(bool)
    autoStartRequested = Signal(bool)
    nicChanged = Signal(str)

    def __init__(self, settings: Settings, interfaces: list[str], config_path: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("DeskPulse 设置")
        self.setModal(True)
        self.setMinimumWidth(360)
        self._updating = False

        title = QLabel("偏好设置")
        title.setStyleSheet("font-size: 18px; font-weight: 650; color: #F4F6FA;")
        subtitle = QLabel("所有设置仅保存在本机")
        subtitle.setStyleSheet("color: #8F98AA; margin-bottom: 8px;")

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(settings.opacity)
        self.opacity_value = QLabel(f"{settings.opacity}%")
        self.opacity_value.setMinimumWidth(42)
        opacity_row = QWidget()
        opacity_layout = QHBoxLayout(opacity_row)
        opacity_layout.setContentsMargins(0, 0, 0, 0)
        opacity_layout.addWidget(self.opacity_slider, 1)
        opacity_layout.addWidget(self.opacity_value)

        self.nic_combo = QComboBox()
        self.nic_combo.addItem("自动识别主网卡", "auto")
        for name in interfaces:
            self.nic_combo.addItem(name, name)
        if settings.selected_nic != "auto" and settings.selected_nic not in interfaces:
            self.nic_combo.addItem(f"{settings.selected_nic}（当前不可用）", settings.selected_nic)
        index = self.nic_combo.findData(settings.selected_nic)
        self.nic_combo.setCurrentIndex(max(0, index))

        self.top_checkbox = QCheckBox("悬浮窗始终置顶")
        self.top_checkbox.setChecked(settings.always_on_top)
        self.start_checkbox = QCheckBox("登录 Windows 后自动启动")
        self.start_checkbox.setChecked(settings.auto_start)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(16)
        form.addRow("窗口透明度", opacity_row)
        form.addRow("监控网卡", self.nic_combo)
        form.addRow("窗口行为", self.top_checkbox)
        form.addRow("启动", self.start_checkbox)

        path_label = QLabel(f"配置文件：{config_path}")
        path_label.setWordWrap(True)
        path_label.setStyleSheet("color: #7F899B; font-size: 10px;")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(form)
        layout.addSpacing(8)
        layout.addWidget(path_label)
        layout.addSpacing(8)
        layout.addWidget(buttons)

        self.opacity_slider.valueChanged.connect(self._opacity_changed)
        self.top_checkbox.toggled.connect(self.alwaysOnTopChanged)
        self.start_checkbox.toggled.connect(self._auto_start_changed)
        self.nic_combo.currentIndexChanged.connect(self._nic_changed)

    def _opacity_changed(self, value: int) -> None:
        self.opacity_value.setText(f"{value}%")
        if not self._updating:
            self.opacityChanged.emit(value)

    def _auto_start_changed(self, checked: bool) -> None:
        if not self._updating:
            self.autoStartRequested.emit(checked)

    def _nic_changed(self, index: int) -> None:
        if not self._updating and index >= 0:
            self.nicChanged.emit(str(self.nic_combo.itemData(index)))

    def set_auto_start_checked(self, checked: bool) -> None:
        self._updating = True
        self.start_checkbox.setChecked(checked)
        self._updating = False
