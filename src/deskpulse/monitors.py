from __future__ import annotations

import os
import socket
import time
from dataclasses import dataclass

import psutil

from .models import (
    BatteryStats,
    DiskStats,
    FastMetrics,
    MemoryStats,
    NetworkStats,
    SlowMetrics,
)


AGGREGATE_INTERFACE = "__aggregate__"


def calculate_rate(current: int, previous: int, elapsed: float) -> float:
    if elapsed <= 0 or current < previous:
        return 0.0
    return (current - previous) / elapsed


@dataclass
class _NetworkBaseline:
    key: str
    received: int
    sent: int
    timestamp: float


class SystemMonitor:
    def __init__(self) -> None:
        self.selected_nic = "auto"
        self._network_baseline: _NetworkBaseline | None = None
        psutil.cpu_percent(interval=None)

    @staticmethod
    def memory() -> MemoryStats:
        stats = psutil.virtual_memory()
        return MemoryStats(
            percent=float(stats.percent), used=int(stats.used), total=int(stats.total)
        )

    @staticmethod
    def _is_loopback(name: str) -> bool:
        lowered = name.lower()
        return lowered == "lo" or "loopback" in lowered

    def available_interfaces(self) -> list[str]:
        try:
            stats = psutil.net_if_stats()
            names = [
                name
                for name, stat in stats.items()
                if stat.isup and not self._is_loopback(name)
            ]
            if not names:
                names = [
                    name
                    for name in psutil.net_if_addrs()
                    if not self._is_loopback(name)
                ]
        except (OSError, RuntimeError):
            return []
        primary = self._detect_primary_interface()
        return sorted(names, key=lambda name: (name != primary, name.lower()))

    def _detect_primary_interface(self) -> str | None:
        local_ip = ""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(("8.8.8.8", 80))
                local_ip = sock.getsockname()[0]
        except OSError:
            return None
        try:
            for name, addresses in psutil.net_if_addrs().items():
                if self._is_loopback(name):
                    continue
                for address in addresses:
                    if address.family == socket.AF_INET and address.address == local_ip:
                        return name
        except (OSError, RuntimeError):
            return None
        return None

    def _resolve_interface(self) -> tuple[str, str]:
        if self.selected_nic != "auto":
            return self.selected_nic, self.selected_nic
        primary = self._detect_primary_interface()
        if primary:
            return primary, primary
        return AGGREGATE_INTERFACE, "非回环网卡汇总"

    @staticmethod
    def _aggregate_counters(counters: dict[str, object]) -> tuple[int, int]:
        received = 0
        sent = 0
        for name, counter in counters.items():
            if SystemMonitor._is_loopback(name):
                continue
            received += int(counter.bytes_recv)
            sent += int(counter.bytes_sent)
        return received, sent

    def reset_network_baseline(self) -> None:
        self._network_baseline = None

    def network(self) -> NetworkStats:
        key, display_name = self._resolve_interface()
        counters = psutil.net_io_counters(pernic=True)
        now = time.monotonic()
        if key == AGGREGATE_INTERFACE:
            received, sent = self._aggregate_counters(counters)
        elif key in counters:
            received = int(counters[key].bytes_recv)
            sent = int(counters[key].bytes_sent)
        else:
            key, display_name = AGGREGATE_INTERFACE, "非回环网卡汇总"
            received, sent = self._aggregate_counters(counters)

        baseline = self._network_baseline
        if baseline is None or baseline.key != key:
            download = upload = 0.0
        else:
            elapsed = now - baseline.timestamp
            download = calculate_rate(received, baseline.received, elapsed)
            upload = calculate_rate(sent, baseline.sent, elapsed)
        self._network_baseline = _NetworkBaseline(key, received, sent, now)
        return NetworkStats(key, display_name, download, upload)

    def fast_metrics(self) -> FastMetrics:
        return FastMetrics(
            cpu_percent=float(psutil.cpu_percent(interval=None)),
            memory=self.memory(),
            network=self.network(),
            cpu_count=int(psutil.cpu_count() or 0),
        )

    @staticmethod
    def _system_mount() -> str:
        drive = os.path.splitdrive(os.environ.get("SystemRoot", r"C:\Windows"))[0]
        return (drive or "C:") + "\\"

    @staticmethod
    def disks() -> tuple[DiskStats, ...]:
        results: list[DiskStats] = []
        try:
            partitions = psutil.disk_partitions(all=False)
        except (OSError, RuntimeError):
            return ()
        system_mount = SystemMonitor._system_mount().lower()
        ordered = sorted(partitions, key=lambda item: item.mountpoint.lower() != system_mount)
        for partition in ordered:
            options = partition.opts.lower()
            if "cdrom" in options or "removable" in options:
                continue
            if not partition.mountpoint or not partition.fstype:
                continue
            try:
                usage = psutil.disk_usage(partition.mountpoint)
            except (OSError, PermissionError):
                continue
            name = partition.mountpoint.rstrip("\\/") or partition.mountpoint
            results.append(
                DiskStats(
                    mount=partition.mountpoint,
                    name=name,
                    percent=float(usage.percent),
                    free=int(usage.free),
                    total=int(usage.total),
                )
            )
        return tuple(results)

    @staticmethod
    def battery() -> BatteryStats | None:
        try:
            battery = psutil.sensors_battery()
        except (OSError, RuntimeError, AttributeError):
            return None
        if battery is None:
            return None
        return BatteryStats(percent=float(battery.percent), plugged=bool(battery.power_plugged))

    def slow_metrics(self) -> SlowMetrics:
        return SlowMetrics(disks=self.disks(), battery=self.battery())
