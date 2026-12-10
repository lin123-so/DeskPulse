"""Theme packs: palettes, the widget stylesheet and theme discovery."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtGui import QColor, QImage, QPixmap

from .config import DEFAULT_THEME_ID, SCALE_MAX, SCALE_MIN, bundled_theme_root, theme_pack_root
from .temperature import STATE_COOL, STATE_HOT, STATE_NORMAL

logger = logging.getLogger(__name__)

STATES = (STATE_COOL, STATE_NORMAL, STATE_HOT)
STATE_LABELS = {STATE_COOL: "凉快", STATE_NORMAL: "正常", STATE_HOT: "高温"}
THEME_FORMAT = 1
THEME_FILE = "theme.json"
MASCOT_FILES = {STATE_COOL: "cool.png", STATE_NORMAL: "normal.png", STATE_HOT: "hot.png"}

TIER_COMPACT = "compact"
TIER_STANDARD = "standard"
TIER_LARGE = "large"
LARGE_FROM = 1.3

DEFAULT_METRIC_COLORS = {
    "cpu": "#9297FF",
    "memory": "#55C6D9",
    "disk": "#E6B86E",
    "network": "#75A7F7",
    "battery": "#68D0A4",
}
STATE_COLORS = {STATE_COOL: "#5BC8F5", STATE_NORMAL: "#58D39A", STATE_HOT: "#FF6B5C"}
LIVE_COLOR = "#67D5AE"
DANGER = "#D55963"


def _rgb(color: str) -> tuple[int, int, int]:
    qcolor = QColor(color)
    return qcolor.red(), qcolor.green(), qcolor.blue()


def _mix(first: str, second: str, amount: float) -> str:
    a, b = _rgb(first), _rgb(second)
    return QColor(
        round(a[0] + (b[0] - a[0]) * amount),
        round(a[1] + (b[1] - a[1]) * amount),
        round(a[2] + (b[2] - a[2]) * amount),
    ).name()


def _alpha(color: str, alpha: int) -> str:
    red, green, blue = _rgb(color)
    return f"rgba({red}, {green}, {blue}, {alpha})"


def _valid_color(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
        return False
    try:
        int(value[1:], 16)
    except ValueError:
        return False
    return QColor(value).isValid()


def _luminance(color: str) -> float:
    red, green, blue = (channel / 255.0 for channel in _rgb(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


@dataclass(frozen=True)
class Palette:
    card: str
    border: str
    text: str
    muted: str
    faint: str
    accent: str
    accent_end: str
    metrics: dict[str, str]
    light: bool

    @property
    def base(self) -> str:
        return "#000000" if self.light else "#FFFFFF"

    @property
    def panel(self) -> str:
        return _alpha(self.base, 14 if self.light else 10)

    @property
    def panel_border(self) -> str:
        return _alpha(self.base, 18 if self.light else 13)

    @property
    def button(self) -> str:
        return _alpha(self.base, 16 if self.light else 12)

    @property
    def button_hover(self) -> str:
        return _alpha(self.base, 30 if self.light else 24)

    @property
    def button_pressed(self) -> str:
        return _alpha(self.base, 40 if self.light else 30)

    @property
    def button_disabled(self) -> str:
        return _alpha(self.base, 9 if self.light else 7)

    @property
    def track(self) -> str:
        return _mix(self.card, self.text, 0.14)

    @property
    def dot(self) -> str:
        return _mix(self.card, self.text, 0.24)

    @property
    def dot_hover(self) -> str:
        return _mix(self.card, self.text, 0.4)

    @property
    def danger_text(self) -> str:
        return "#B3262C" if self.light else "#F1B4B8"

    @property
    def danger_hover_text(self) -> str:
        return "#8E1B21" if self.light else "#FFD6D9"

    @property
    def bubble(self) -> str:
        return _mix(self.card, self.text, 0.08)

    def state_color(self, state: str) -> str:
        if self.light:
            return {"cool": "#1F8FC4", "normal": "#1F9E6B", "hot": "#D9402F"}[state]
        return STATE_COLORS[state]

    def metric_color(self, key: str) -> str:
        return self.metrics.get(key, DEFAULT_METRIC_COLORS.get(key, self.accent))

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "Palette":
        data = data if isinstance(data, dict) else {}
        colors = {key: value for key, value in data.items() if _valid_color(value)}
        card = colors.get("card", "#0F131C")
        text = colors.get("text", "#F2F4F8")
        accent = colors.get("accent", "#7772E2")
        metrics = dict(DEFAULT_METRIC_COLORS)
        supplied = data.get("metrics")
        if isinstance(supplied, dict):
            metrics.update({key: value for key, value in supplied.items() if key in metrics and _valid_color(value)})
        return cls(
            card=card,
            border=colors.get("border", _mix(card, text, 0.2)),
            text=text,
            muted=colors.get("muted", _mix(card, text, 0.68)),
            faint=colors.get("faint", _mix(card, text, 0.52)),
            accent=accent,
            accent_end=colors.get("accent_end", _mix(accent, "#FFFFFF", 0.35)),
            metrics=metrics,
            light=_luminance(card) > 0.6,
        )


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    palette: Palette
    directory: Path

    def mascot(self, state: str) -> QPixmap | None:
        path = self.directory / MASCOT_FILES[state]
        image = QImage(str(path))
        if image.isNull():
            logger.warning("Theme %s is missing %s", self.id, path.name)
            return None
        return QPixmap.fromImage(image)


def load_theme(directory: Path) -> Theme | None:
    """Load one theme folder, returning ``None`` when it is not usable."""
    try:
        data = json.loads((directory / THEME_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{directory.name}：theme.json 无法读取（{exc.__class__.__name__}）") from None
    if not isinstance(data, dict):
        raise ValueError(f"{directory.name}：theme.json 格式不正确")
    if data.get("format", THEME_FORMAT) != THEME_FORMAT:
        raise ValueError(f"{directory.name}：主题包版本不受支持")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{directory.name}：缺少主题名称")
    palette = data.get("palette")
    if palette is not None and not isinstance(palette, dict):
        raise ValueError(f"{directory.name}：配色格式不正确")
    for state in STATES:
        if QImage(str(directory / MASCOT_FILES[state])).isNull():
            raise ValueError(f"{directory.name}：缺少形象图片 {MASCOT_FILES[state]}")
    return Theme(id=directory.name, name=name.strip()[:24], palette=Palette.from_dict(palette), directory=directory)


class ThemeRegistry:
    """Built-in themes plus packs found next to the program; a pack can replace a built-in."""

    def __init__(self, pack_root: Path | None = None, builtin_root: Path | None = None) -> None:
        self.pack_root = pack_root if pack_root is not None else theme_pack_root()
        self.builtin_root = builtin_root if builtin_root is not None else bundled_theme_root()
        self.themes: dict[str, Theme] = {}
        self.errors: list[str] = []
        self.reload()

    def reload(self) -> None:
        self.themes = {}
        self.errors = []
        self._load_from(self.builtin_root)
        self._load_from(self.pack_root)
        if DEFAULT_THEME_ID not in self.themes and self.themes:
            fallback = next(iter(self.themes.values()))
            self.themes[DEFAULT_THEME_ID] = fallback
        if not self.themes:
            raise RuntimeError("没有可用的主题")

    def _load_from(self, root: Path) -> None:
        if not root.is_dir():
            return
        for directory in sorted(root.iterdir(), key=lambda item: item.name.lower()):
            if not directory.is_dir():
                continue
            try:
                theme = load_theme(directory)
            except ValueError as exc:
                self.errors.append(str(exc))
                logger.warning("Skipping theme pack: %s", exc)
                continue
            except OSError as exc:
                self.errors.append(f"{directory.name}：读取失败（{exc.strerror or exc}）")
                continue
            self.themes[theme.id] = theme

    def get(self, theme_id: str | None) -> Theme:
        return self.themes.get(theme_id or DEFAULT_THEME_ID) or self.themes[DEFAULT_THEME_ID]

    def ordered(self) -> list[Theme]:
        default = self.themes[DEFAULT_THEME_ID]
        others = sorted(
            (theme for key, theme in self.themes.items() if key != DEFAULT_THEME_ID),
            key=lambda theme: theme.name,
        )
        return [default, *others]


class UIScale:
    """Sizes in one of three tiers: content is trimmed when small and enriched when large."""

    def __init__(self, percent: int) -> None:
        self.percent = max(SCALE_MIN, min(SCALE_MAX, int(percent)))
        self.value = self.percent / 100.0
        if self.value < 1.0:
            self.tier = TIER_COMPACT
        elif self.value < LARGE_FROM:
            self.tier = TIER_STANDARD
        else:
            self.tier = TIER_LARGE
        self.font_value = max(0.85, self.value)

    def px(self, base: float) -> int:
        return max(1, round(base * self.value))

    def font(self, base: float) -> int:
        return max(8, round(base * self.font_value))

    @property
    def compact(self) -> bool:
        return self.tier == TIER_COMPACT

    @property
    def large(self) -> bool:
        return self.tier == TIER_LARGE


def widget_stylesheet(palette: Palette, scale: UIScale) -> str:
    f = scale.font
    p = scale.px
    return f"""
QWidget {{
    color: {palette.text};
    font-family: "Segoe UI", "Microsoft YaHei UI";
    font-size: {f(12)}px;
}}
QFrame#card {{
    background: {palette.card};
    border: 1px solid {palette.border};
    border-radius: {p(14)}px;
}}
QFrame#accentLine {{
    border: none;
    border-radius: 1px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {palette.accent}, stop:1 {palette.accent_end});
}}
QFrame#metricPanel {{
    background: {palette.panel};
    border: 1px solid {palette.panel_border};
    border-radius: {p(10)}px;
}}
QLabel#brand {{
    color: {palette.text};
    font-size: {f(13)}px;
    font-weight: 700;
    letter-spacing: 1px;
}}
QLabel#liveDot {{ color: {LIVE_COLOR}; font-size: {f(15)}px; }}
QLabel#tempChip {{
    color: {palette.muted};
    font-size: {f(10)}px;
    background: {palette.panel};
    border: 1px solid {palette.panel_border};
    border-radius: {p(8)}px;
    padding: 1px {p(6)}px;
}}
QLabel#metricName {{
    color: {palette.muted};
    font-size: {f(10)}px;
    font-weight: 600;
}}
QLabel#metricValue {{
    color: {palette.text};
    font-size: {f(18)}px;
    font-weight: 650;
}}
QLabel#networkValue {{
    color: {palette.text};
    font-size: {f(11)}px;
    font-weight: 600;
}}
QLabel#metricDetail {{ color: {palette.muted}; font-size: {f(10)}px; }}
QProgressBar {{
    background: {palette.track};
    border: none;
    border-radius: {p(2)}px;
    max-height: {p(4)}px;
    min-height: {p(4)}px;
    text-align: center;
}}
QProgressBar::chunk {{ border-radius: {p(2)}px; background: {palette.accent}; }}
QPushButton, QToolButton {{
    background: {palette.button};
    border: 1px solid {palette.panel_border};
    border-radius: {p(8)}px;
    color: {palette.text};
    padding: {p(7)}px {p(10)}px;
}}
QPushButton:hover, QToolButton:hover {{
    background: {palette.button_hover};
    border-color: {_alpha(palette.base, 34 if palette.light else 28)};
}}
QPushButton:pressed, QToolButton:pressed {{ background: {palette.button_pressed}; }}
QPushButton:disabled {{
    color: {palette.faint};
    background: {palette.button_disabled};
}}
QPushButton#dangerButton {{
    color: {palette.danger_text};
    background: {_alpha(DANGER, 20 if palette.light else 15)};
    border-color: {_alpha(DANGER, 48 if palette.light else 35)};
}}
QPushButton#dangerButton:hover {{
    color: {palette.danger_hover_text};
    background: {_alpha(DANGER, 34 if palette.light else 28)};
}}
QPushButton#dangerButton:disabled {{ color: {palette.faint}; }}
QPushButton[compact="true"] {{
    padding: {p(5)}px {p(3)}px;
    border-radius: {p(7)}px;
    font-size: {f(11)}px;
}}
QToolButton#pageDot {{
    background: {palette.dot};
    border: 1px solid transparent;
    border-radius: {p(6)}px;
    padding: 0;
}}
QToolButton#pageDot:hover {{ background: {palette.dot_hover}; }}
QToolButton#pageDot:checked {{
    background: {palette.accent};
    border-color: {palette.accent_end};
}}
QToolButton#settingsButton {{
    border: none;
    background: transparent;
    color: {palette.muted};
    padding: {p(4)}px {p(6)}px;
    font-size: {f(11)}px;
}}
QToolButton#settingsButton:hover {{ color: {palette.text}; }}
"""


def bubble_stylesheet(palette: Palette, scale: UIScale) -> str:
    return (
        f"QLabel {{ background: {palette.bubble}; color: {palette.text};"
        f" border: 1px solid {palette.border}; border-radius: {scale.px(10)}px;"
        f" padding: {scale.px(8)}px {scale.px(12)}px; font-size: {scale.font(12)}px;"
        ' font-family: "Segoe UI", "Microsoft YaHei UI"; }'
    )


# Styles for everything outside the floating card: dialogs, menus and sliders.
APP_STYLESHEET = """
QWidget {
    color: #E8EBF2;
    font-family: "Segoe UI", "Microsoft YaHei UI";
    font-size: 12px;
}
QDialog, QMenu {
    background: #171C26;
    color: #E8EBF2;
    border: 1px solid #303746;
}
QMenu { padding: 6px; }
QMenu::item { padding: 7px 24px; border-radius: 5px; }
QMenu::item:selected { background: #30384A; }
QMenu::item:checked { background: #30384A; }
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
QComboBox, QAbstractSpinBox {
    background: #202633; border: 1px solid #38404E;
    border-radius: 7px; padding: 6px 9px; min-width: 120px;
    selection-background-color: #3A4254;
}
QAbstractSpinBox QLineEdit { background: transparent; color: #E8EBF2; border: none; }
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { width: 18px; border: none; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background: #202633; border: 1px solid #38404E;
    selection-background-color: #3A4254; color: #E8EBF2;
}
QDialogButtonBox QPushButton { min-width: 64px; }
QDialog QPushButton, QDialog QToolButton {
    background: rgba(255, 255, 255, 12);
    border: 1px solid rgba(255, 255, 255, 15);
    border-radius: 8px;
    color: #DDE2EB;
    padding: 7px 10px;
}
QDialog QPushButton:hover, QDialog QToolButton:hover {
    background: rgba(255, 255, 255, 24);
    border-color: rgba(255, 255, 255, 28);
}
QLabel#sectionTitle { color: #F4F6FA; font-size: 14px; font-weight: 650; }
QLabel#hint { color: #8F98AA; font-size: 11px; }
QLabel#themeName { color: #DDE2EB; font-size: 11px; }
QLabel#themeNameChecked { color: #FFFFFF; font-size: 11px; font-weight: 600; }
QLabel#stateLabel { color: #8F98AA; font-size: 10px; }
QToolButton#themeTile {
    background: #202633; border: 2px solid #38404E; border-radius: 10px; padding: 4px;
    font-size: 11px;
}
QToolButton#themeTile:hover { background: #262D3B; border-color: #4A5468; }
QToolButton#themeTile:checked { background: #2A3145; border-color: #8D92F1; }
"""
