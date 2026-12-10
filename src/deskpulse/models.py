from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MemoryStats:
    percent: float
    used: int
    total: int


@dataclass(frozen=True)
class NetworkStats:
    interface: str
    display_name: str
    download_bps: float
    upload_bps: float


@dataclass(frozen=True)
class DiskStats:
    mount: str
    name: str
    percent: float
    free: int
    total: int


@dataclass(frozen=True)
class BatteryStats:
    percent: float
    plugged: bool


@dataclass(frozen=True)
class FastMetrics:
    cpu_percent: float
    memory: MemoryStats
    network: NetworkStats
    cpu_count: int = 0


@dataclass(frozen=True)
class SlowMetrics:
    disks: tuple[DiskStats, ...]
    battery: BatteryStats | None
