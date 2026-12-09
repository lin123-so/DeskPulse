from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any


APP_DIR_NAME = "DeskPulse"


def application_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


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

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Settings":
        allowed = {field.name for field in fields(cls)}
        values = {key: value for key, value in data.items() if key in allowed}
        settings = cls(**values)
        settings.opacity = min(100, max(30, int(settings.opacity)))
        settings.always_on_top = bool(settings.always_on_top)
        settings.click_through = bool(settings.click_through)
        settings.auto_start = bool(settings.auto_start)
        settings.selected_nic = str(settings.selected_nic or "auto")
        settings.selected_disk = (
            str(settings.selected_disk) if settings.selected_disk else None
        )
        settings.x = int(settings.x) if settings.x is not None else None
        settings.y = int(settings.y) if settings.y is not None else None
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
