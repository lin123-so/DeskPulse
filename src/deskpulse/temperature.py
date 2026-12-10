"""Temperature reading and the cool / normal / hot classification."""
from __future__ import annotations

import ctypes
import logging
import math
import time
from dataclasses import dataclass

SOURCE_THERMAL = "thermal"
SOURCE_ESTIMATE = "estimate"
SOURCE_LABELS = {SOURCE_THERMAL: "系统热区", SOURCE_ESTIMATE: "负载估算"}

STATE_COOL = "cool"
STATE_NORMAL = "normal"
STATE_HOT = "hot"
STATE_LABELS = {STATE_COOL: "凉快", STATE_NORMAL: "正常", STATE_HOT: "高温"}

DEFAULT_COOL_BELOW = 50.0
DEFAULT_HOT_FROM = 80.0
HYSTERESIS = 5.0

SOURCE_AUTO = "auto"
SOURCES = (SOURCE_AUTO, SOURCE_THERMAL, SOURCE_ESTIMATE)

# The estimate follows CPU load with thermal inertia and rises faster than it
# falls. It is used when no hardware temperature can be read, or on request.
ESTIMATE_BASE_C = 38.0
ESTIMATE_SPAN_C = 50.0
RISE_TAU_S = 12.0
FALL_TAU_S = 30.0
READING_TAU_S = 6.0

_PDHFMT_DOUBLE = 0x00000200
_PDH_MORE_DATA = 0x800007D2
_PDH_VALID_DATA = (0x00000000, 0x00000001)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TemperatureReading:
    celsius: float
    source: str
    state: str

    @property
    def source_label(self) -> str:
        return SOURCE_LABELS.get(self.source, self.source)

    @property
    def state_label(self) -> str:
        return STATE_LABELS.get(self.state, self.state)


class _FormattedValue(ctypes.Structure):
    _fields_ = [("CStatus", ctypes.c_ulong), ("doubleValue", ctypes.c_double)]


class _FormattedItem(ctypes.Structure):
    _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", _FormattedValue)]


class ThermalZoneReader:
    """Reads the Windows thermal-zone counter, which needs no administrator rights.

    Windows reports the value in kelvin. The counter is absent on many machines
    and some firmware reports impossible values; in both cases ``read`` returns
    ``None`` so the caller can fall back to an estimate. After repeated failures
    the reader pauses for a while before trying again.
    """

    PATH = r"\Thermal Zone Information(*)\Temperature"
    MAX_FAILURES = 3
    RETRY_AFTER_S = 60.0

    def __init__(self) -> None:
        self._pdh = None
        self._query = ctypes.c_void_p()
        self._counter = ctypes.c_void_p()
        self._failures = 0
        self._retry_at = 0.0
        self.error = ""

    @property
    def available(self) -> bool:
        return self._query and self._failures < self.MAX_FAILURES

    def _fail(self, message: str) -> None:
        self._failures += 1
        self.error = message
        if self._failures >= self.MAX_FAILURES:
            self._retry_at = time.monotonic() + self.RETRY_AFTER_S
            logger.debug("Thermal zone unavailable: %s", message)

    def _load(self) -> bool:
        if self._pdh is not None:
            return True
        try:
            pdh = ctypes.WinDLL("pdh", use_last_error=True)
        except (OSError, AttributeError):
            self.error = "本机无法使用性能计数器"
            return False
        pdh.PdhOpenQueryW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        pdh.PdhOpenQueryW.restype = ctypes.c_ulong
        pdh.PdhAddEnglishCounterW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        pdh.PdhAddEnglishCounterW.restype = ctypes.c_ulong
        pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
        pdh.PdhCollectQueryData.restype = ctypes.c_ulong
        pdh.PdhGetFormattedCounterArrayW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.c_void_p,
        ]
        pdh.PdhGetFormattedCounterArrayW.restype = ctypes.c_ulong
        pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
        self._pdh = pdh
        return True

    def open(self) -> bool:
        if self._query:
            return True
        if not self._load():
            return False
        if self._pdh.PdhOpenQueryW(None, None, ctypes.byref(self._query)) != 0:
            self._fail("无法打开性能计数器查询")
            return False
        if self._pdh.PdhAddEnglishCounterW(self._query, self.PATH, None, ctypes.byref(self._counter)) != 0:
            self.close()
            self._fail("本机没有系统热区温度计数器")
            return False
        return True

    def close(self) -> None:
        if self._query and self._pdh is not None:
            self._pdh.PdhCloseQuery(self._query)
        self._query = ctypes.c_void_p()
        self._counter = ctypes.c_void_p()

    def read(self) -> float | None:
        if self._failures >= self.MAX_FAILURES:
            if time.monotonic() < self._retry_at:
                return None
            self.close()
            self._failures = 0
        if not self.open():
            return None
        if self._pdh.PdhCollectQueryData(self._query) != 0:
            self._fail("热区温度暂不可读")
            return None
        size = ctypes.c_ulong(0)
        count = ctypes.c_ulong(0)
        status = self._pdh.PdhGetFormattedCounterArrayW(
            self._counter, _PDHFMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), None
        )
        if status not in (0, _PDH_MORE_DATA) or not size.value:
            self._fail("热区温度暂不可读")
            return None
        buffer = ctypes.create_string_buffer(size.value)
        status = self._pdh.PdhGetFormattedCounterArrayW(
            self._counter, _PDHFMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), buffer
        )
        if status != 0 or not count.value:
            self._fail("热区温度暂不可读")
            return None
        items = ctypes.cast(buffer, ctypes.POINTER(_FormattedItem * count.value)).contents
        values = [
            kelvin_to_celsius(item.FmtValue.doubleValue)
            for item in items
            if item.FmtValue.CStatus in _PDH_VALID_DATA
        ]
        values = [value for value in values if value is not None]
        self._failures = 0
        self.error = ""
        return max(values) if values else None


def kelvin_to_celsius(kelvin: float) -> float | None:
    celsius = kelvin - 273.15
    if not math.isfinite(celsius) or not -20.0 <= celsius <= 150.0:
        return None
    return celsius


def classify_temperature(celsius: float, cool_below: float, hot_from: float, previous: str | None) -> str:
    """Map a temperature to a state, holding the current state until it clears a gap."""
    cool_below = min(cool_below, hot_from - 1.0)
    gap = min(HYSTERESIS, max(1.0, (hot_from - cool_below) / 3.0))
    if previous == STATE_HOT and celsius >= hot_from - gap:
        return STATE_HOT
    if previous == STATE_COOL and celsius < cool_below + gap:
        return STATE_COOL
    if celsius >= hot_from:
        return STATE_HOT
    if celsius < cool_below:
        return STATE_COOL
    return STATE_NORMAL


class TemperatureMonitor:
    """Produces one smoothed reading per update from the best available source."""

    def __init__(self, reader=None, cool_below: float = DEFAULT_COOL_BELOW, hot_from: float = DEFAULT_HOT_FROM):
        self.reader = reader if reader is not None else ThermalZoneReader()
        self.cool_below = float(cool_below)
        self.hot_from = float(hot_from)
        self.source_mode = SOURCE_AUTO
        self._load_level = 0.0
        self._smoothed: float | None = None
        self._source: str | None = None
        self._last_update: float | None = None
        self._state: str | None = None

    def set_source_mode(self, mode: str) -> None:
        self.source_mode = mode if mode in SOURCES else SOURCE_AUTO
        self._source = None

    def set_thresholds(self, cool_below: float, hot_from: float) -> None:
        self.cool_below = float(cool_below)
        self.hot_from = float(hot_from)
        self._state = None

    def reset(self) -> None:
        self._last_update = None
        self._state = None
        self._smoothed = None
        self._source = None

    def _estimate(self, cpu_percent: float, elapsed: float) -> float:
        tau = RISE_TAU_S if cpu_percent >= self._load_level else FALL_TAU_S
        blend = 1.0 - math.exp(-elapsed / tau)
        self._load_level += (cpu_percent / 100.0 - self._load_level) * blend
        return ESTIMATE_BASE_C + ESTIMATE_SPAN_C * self._load_level

    def update(self, cpu_percent: float, now: float | None = None) -> TemperatureReading:
        now = time.monotonic() if now is None else now
        elapsed = 1.0 if self._last_update is None else min(5.0, max(0.0, now - self._last_update))
        self._last_update = now
        estimate = self._estimate(cpu_percent, elapsed)
        zone = None
        if self.source_mode != SOURCE_ESTIMATE:
            zone = self.reader.read()
        if zone is not None and self.source_mode != SOURCE_ESTIMATE:
            raw, source = zone, SOURCE_THERMAL
        else:
            raw, source = estimate, SOURCE_ESTIMATE
        if self._smoothed is None or source != self._source:
            self._smoothed = raw
        elif source == SOURCE_THERMAL:
            # Hardware readings can jump between steps; the estimate already has inertia.
            self._smoothed += (raw - self._smoothed) * (1.0 - math.exp(-elapsed / READING_TAU_S))
        else:
            self._smoothed = raw
        self._source = source
        self._state = classify_temperature(self._smoothed, self.cool_below, self.hot_from, self._state)
        return TemperatureReading(round(self._smoothed, 1), source, self._state)
