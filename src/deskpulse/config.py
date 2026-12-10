from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any


APP_DIR_NAME = "DeskPulse"
DEFAULT_THEME_ID = "pip"
SCALE_MIN = 70
SCALE_MAX = 200
TEMPERATURE_SOURCES = ("auto", "thermal", "estimate")


def application_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def theme_pack_root() -> Path:
    """Folder next to the program holding user-supplied theme packs."""
    return application_directory() / "themes"


def bundled_theme_root() -> Path:
    """Folder holding the theme that ships inside the program."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", application_directory())) / "themes"
    return application_directory() / "assets" / "themes"


@dataclass
class Settings:
    opacity: int = 85
    always_on_top: bool = True
    click_through: bool = False
    auto_start: bool = False
    selected_nic: str = "auto"
    selected_disk: str | None = None
    x: int | None = None
    y: int | None = None
    theme: str = DEFAULT_THEME_ID
    scale: int = 100
    temp_source: str = "auto"
    cool_below: float = 50.0
    hot_from: float = 80.0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Settings":
        allowed = {field.name for field in fields(cls)}
        values = {key: value for key, value in data.items() if key in allowed}

        def number(name: str, default: float, cast=float) -> Any:
            try:
                return cast(float(values.get(name, default)))
            except (TypeError, ValueError, OverflowError):
                return default

        settings = cls()
        settings.opacity = min(100, max(30, number("opacity", settings.opacity, int)))
        settings.always_on_top = bool(values.get("always_on_top", settings.always_on_top))
        settings.click_through = bool(values.get("click_through", settings.click_through))
        settings.auto_start = bool(values.get("auto_start", settings.auto_start))
        settings.selected_nic = str(values.get("selected_nic") or "auto")
        settings.selected_disk = str(values["selected_disk"]) if values.get("selected_disk") else None
        settings.x = number("x", settings.x, int) if values.get("x") is not None else None
        settings.y = number("y", settings.y, int) if values.get("y") is not None else None
        settings.theme = str(values.get("theme") or DEFAULT_THEME_ID)
        settings.scale = min(SCALE_MAX, max(SCALE_MIN, number("scale", settings.scale, int)))
        source = str(values.get("temp_source") or "auto")
        settings.temp_source = source if source in TEMPERATURE_SOURCES else "auto"
        settings.cool_below = min(150.0, max(0.0, number("cool_below", settings.cool_below)))
        settings.hot_from = min(150.0, max(settings.cool_below + 5.0, number("hot_from", settings.hot_from)))
        return settings


class SettingsStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or application_directory() / "settings.json"
        self.last_error = ""

    def load(self) -> Settings:
        self.last_error = ""
        if not self.path.exists():
            return Settings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("settings root must be an object")
            return Settings.from_dict(data)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            self.last_error = f"配置读取失败，已使用默认设置：{exc}"
            return Settings()

    def save(self, settings: Settings) -> bool:
        self.last_error = ""
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(
                json.dumps(asdict(settings), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.replace(temporary, self.path)
            return True
        except OSError as exc:
            self.last_error = f"当前目录不可写，本次设置不会保存：{exc}"
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            return False
