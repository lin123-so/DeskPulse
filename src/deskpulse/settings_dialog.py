from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .config import SCALE_MAX, SCALE_MIN, Settings
from .temperature import SOURCE_AUTO, SOURCE_ESTIMATE, SOURCE_THERMAL
from .theme import STATE_LABELS, STATES, ThemeRegistry

SOURCE_NAMES = {
    SOURCE_AUTO: "自动（优先硬件温度）",
    SOURCE_THERMAL: "系统热区温度",
    SOURCE_ESTIMATE: "按 CPU 负载估算",
}


def _section(title: str) -> QLabel:
    label = QLabel(title)
    label.setObjectName("sectionTitle")
    return label


class SettingsDialog(QDialog):
    opacityChanged = Signal(int)
    alwaysOnTopChanged = Signal(bool)
    autoStartRequested = Signal(bool)
    nicChanged = Signal(str)
    themeChanged = Signal(str)
    scaleChanged = Signal(int)
    temperatureChanged = Signal(float, float, str)

    def __init__(
        self,
        settings: Settings,
        interfaces: list[str],
        config_path: str,
        registry: ThemeRegistry,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("DeskPulse 设置")
        self.setModal(True)
        self.setMinimumWidth(470)
        self.registry = registry
        self._updating = False
        self._tiles: dict[str, QToolButton] = {}

        title = QLabel("偏好设置")
        title.setStyleSheet("font-size: 18px; font-weight: 650; color: #F4F6FA;")
        subtitle = QLabel("所有设置仅保存在本机")
        subtitle.setStyleSheet("color: #8F98AA; margin-bottom: 8px;")

        # ----- theme picker with a three-state preview -----
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        columns = 4
        for index, theme in enumerate(registry.ordered()):
            tile = QToolButton()
            tile.setObjectName("themeTile")
            tile.setCheckable(True)
            tile.setAutoExclusive(True)
            tile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            tile.setIconSize(QSize(52, 52))
            tile.setFixedSize(108, 92)
            tile.setCursor(Qt.CursorShape.PointingHandCursor)
            tile.setToolTip(f"切换到主题“{theme.name}”")
            pixmap = theme.mascot("normal")
            if pixmap is not None:
                tile.setIcon(pixmap)
            tile.setText(theme.name)
            tile.clicked.connect(lambda _checked=False, theme_id=theme.id: self._theme_clicked(theme_id))
            grid.addWidget(tile, index // columns, index % columns)
            self._tiles[theme.id] = tile

        self._preview: dict[str, QLabel] = {}
        preview_row = QHBoxLayout()
        preview_row.setSpacing(10)
        for state in STATES:
            cell = QWidget()
            cell_layout = QVBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(2)
            image = QLabel()
            image.setFixedSize(78, 84)
            image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            caption = QLabel(STATE_LABELS[state])
            caption.setObjectName("stateLabel")
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell_layout.addWidget(image)
            cell_layout.addWidget(caption)
            preview_row.addWidget(cell)
            self._preview[state] = image
        preview_row.addStretch(1)

        pack_hint = QLabel("把主题包放进程序旁的 themes 文件夹即可出现在这里")
        pack_hint.setObjectName("hint")
        if registry.errors:
            pack_hint.setText("；".join(registry.errors[:3]))
            pack_hint.setWordWrap(True)
            pack_hint.setStyleSheet("color: #E8A0A6; font-size: 11px;")

        # ----- appearance -----
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(settings.opacity)
        self.opacity_value = QLabel(f"{settings.opacity}%")
        self.opacity_value.setMinimumWidth(44)
        self.scale_slider = QSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setRange(SCALE_MIN, SCALE_MAX)
        self.scale_slider.setSingleStep(5)
        self.scale_slider.setPageStep(10)
        self.scale_slider.setValue(settings.scale)
        self.scale_value = QLabel(f"{settings.scale}%")
        self.scale_value.setMinimumWidth(44)
        scale_note = QLabel("小尺寸精简显示内容，130% 起显示更完整的信息")
        scale_note.setObjectName("hint")
        appearance = QFormLayout()
        appearance.setHorizontalSpacing(18)
        appearance.setVerticalSpacing(14)
        appearance.addRow("窗口透明度", self._slider_row(self.opacity_slider, self.opacity_value))
        appearance.addRow("窗口大小", self._slider_row(self.scale_slider, self.scale_value))
        appearance.addRow("", scale_note)

        # ----- temperature -----
        self.source_combo = QComboBox()
        for key, name in SOURCE_NAMES.items():
            self.source_combo.addItem(name, key)
        self.source_combo.setCurrentIndex(max(0, self.source_combo.findData(settings.temp_source)))
        self.cool_spin = self._temperature_spin(settings.cool_below)
        self.hot_spin = self._temperature_spin(settings.hot_from)
        temperature_note = QLabel("形象按温度自动切换；达到高温后要再降 5°C 才会离开高温")
        temperature_note.setObjectName("hint")
        temperature_form = QFormLayout()
        temperature_form.setHorizontalSpacing(18)
        temperature_form.setVerticalSpacing(14)
        temperature_form.addRow("温度来源", self.source_combo)
        temperature_form.addRow("低于此值为凉快", self.cool_spin)
        temperature_form.addRow("达到此值为高温", self.hot_spin)
        temperature_form.addRow("", temperature_note)

        # ----- monitoring and window -----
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
        window_form = QFormLayout()
        window_form.setHorizontalSpacing(18)
        window_form.setVerticalSpacing(14)
        window_form.addRow("监控网卡", self.nic_combo)
        window_form.addRow("窗口行为", self.top_checkbox)
        window_form.addRow("启动", self.start_checkbox)

        path_label = QLabel(f"配置文件：{config_path}")
        path_label.setWordWrap(True)
        path_label.setStyleSheet("color: #7F899B; font-size: 10px;")
        buttons = QDialogButtonBox()
        close_button = buttons.addButton("关闭", QDialogButtonBox.ButtonRole.RejectRole)
        close_button.setDefault(True)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(_section("主题"))
        layout.addLayout(grid)
        layout.addLayout(preview_row)
        layout.addWidget(pack_hint)
        layout.addWidget(_section("外观"))
        layout.addLayout(appearance)
        layout.addWidget(_section("温度"))
        layout.addLayout(temperature_form)
        layout.addWidget(_section("监控与窗口"))
        layout.addLayout(window_form)
        layout.addSpacing(6)
        layout.addWidget(path_label)
        layout.addWidget(buttons)

        self.opacity_slider.valueChanged.connect(self._opacity_changed)
        self.scale_slider.valueChanged.connect(self._scale_changed)
        self.source_combo.currentIndexChanged.connect(self._temperature_edited)
        self.cool_spin.valueChanged.connect(self._temperature_edited)
        self.hot_spin.valueChanged.connect(self._temperature_edited)
        self.top_checkbox.toggled.connect(self.alwaysOnTopChanged)
        self.start_checkbox.toggled.connect(self._auto_start_changed)
        self.nic_combo.currentIndexChanged.connect(self._nic_changed)
        self.show_theme(settings.theme)

    @staticmethod
    def _slider_row(slider: QSlider, value: QLabel) -> QWidget:
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(slider, 1)
        row_layout.addWidget(value)
        return row

    @staticmethod
    def _temperature_spin(value: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0, 150)
        spin.setDecimals(0)
        spin.setSingleStep(1)
        spin.setSuffix(" °C")
        spin.setValue(value)
        return spin

    def show_theme(self, theme_id: str) -> None:
        self._updating = True
        for key, tile in self._tiles.items():
            tile.setChecked(key == theme_id)
        self._updating = False
        theme = self.registry.get(theme_id)
        for state, label in self._preview.items():
            pixmap = theme.mascot(state)
            if pixmap is not None:
                pixmap = pixmap.scaled(
                    label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            label.setPixmap(pixmap)

    def _theme_clicked(self, theme_id: str) -> None:
        self.show_theme(theme_id)
        if not self._updating:
            self.themeChanged.emit(theme_id)

    def _opacity_changed(self, value: int) -> None:
        self.opacity_value.setText(f"{value}%")
        if not self._updating:
            self.opacityChanged.emit(value)

    def _scale_changed(self, value: int) -> None:
        self.scale_value.setText(f"{value}%")
        if not self._updating:
            self.scaleChanged.emit(value)

    def _temperature_edited(self, *_args) -> None:
        if self._updating:
            return
        cool, hot = float(self.cool_spin.value()), float(self.hot_spin.value())
        if cool >= hot:
            self._updating = True
            self.cool_spin.setValue(hot - 5.0)
            self._updating = False
            cool = float(self.cool_spin.value())
        source = str(self.source_combo.currentData() or SOURCE_AUTO)
        self.temperatureChanged.emit(cool, hot, source)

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
