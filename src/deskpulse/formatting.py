from __future__ import annotations


def format_bytes(value: float, *, suffix: str = "B") -> str:
    value = max(0.0, float(value))
    units = ("", "K", "M", "G", "T", "P")
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            if unit == "":
                return f"{value:.0f} {unit}{suffix}"
            return f"{value:.1f} {unit}{suffix}"
        value /= 1024.0
    return f"{value:.1f} P{suffix}"


def format_speed(bytes_per_second: float) -> str:
    return f"{format_bytes(bytes_per_second)}/s"


def clamp_percent(value: float) -> float:
    return min(100.0, max(0.0, float(value)))
