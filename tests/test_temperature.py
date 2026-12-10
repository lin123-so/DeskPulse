from deskpulse.temperature import (
    SOURCE_ESTIMATE,
    SOURCE_THERMAL,
    STATE_COOL,
    STATE_HOT,
    STATE_NORMAL,
    TemperatureMonitor,
    classify_temperature,
    kelvin_to_celsius,
)


class FakeReader:
    """Returns a temperature already in celsius, like the real reader."""

    def __init__(self, value=None):
        self.value = value
        self.calls = 0

    def read(self):
        self.calls += 1
        return self.value


def test_kelvin_conversion_rejects_impossible_values():
    assert kelvin_to_celsius(323.15) == 50.0
    assert kelvin_to_celsius(1000) is None
    assert kelvin_to_celsius(float("nan")) is None


def test_classification_with_hysteresis():
    assert classify_temperature(40, 50, 80, None) == STATE_COOL
    assert classify_temperature(60, 50, 80, None) == STATE_NORMAL
    assert classify_temperature(80, 50, 80, None) == STATE_HOT
    # Just under the hot threshold but still inside the hold band.
    assert classify_temperature(77, 50, 80, STATE_HOT) == STATE_HOT
    assert classify_temperature(74.9, 50, 80, STATE_HOT) == STATE_NORMAL
    assert classify_temperature(52, 50, 80, STATE_COOL) == STATE_COOL
    assert classify_temperature(55.1, 50, 80, STATE_COOL) == STATE_NORMAL
    # Clearing the hold band drops straight to the matching state.
    assert classify_temperature(40, 50, 80, STATE_HOT) == STATE_COOL
    assert classify_temperature(90, 50, 80, STATE_COOL) == STATE_HOT


def test_monitor_uses_hardware_temperature_when_read():
    monitor = TemperatureMonitor(reader=FakeReader(60.0), cool_below=50, hot_from=80)

    reading = monitor.update(cpu_percent=5.0, now=0.0)

    assert reading.celsius == 60.0
    assert reading.source == SOURCE_THERMAL
    assert reading.state == STATE_NORMAL
    assert reading.source_label == "系统热区"
    assert reading.state_label == "正常"


def test_monitor_smoothes_jumping_hardware_readings():
    monitor = TemperatureMonitor(reader=FakeReader(90.0), cool_below=50, hot_from=80)
    monitor.update(0, now=0.0)
    monitor.reader.value = 40.0

    reading = monitor.update(0, now=1.0)

    assert 40.0 < reading.celsius < 90.0


def test_monitor_falls_back_to_load_estimate():
    reader = FakeReader(None)
    monitor = TemperatureMonitor(reader=reader, cool_below=50, hot_from=80)
    now = 0.0
    readings = []
    loads = [0] + [100] * 30 + [0] * 3
    for load in loads:
        now += 1.0
        readings.append(monitor.update(cpu_percent=load, now=now))

    assert reader.calls == len(readings)
    assert all(reading.source == SOURCE_ESTIMATE for reading in readings)
    assert readings[0].celsius < 45
    assert readings[1].state == STATE_COOL
    assert readings[-4].state == STATE_HOT
    assert readings[-1].celsius < readings[-4].celsius


def test_estimate_can_be_forced_even_when_hardware_is_available():
    monitor = TemperatureMonitor(reader=FakeReader(95.0))
    monitor.set_source_mode(SOURCE_ESTIMATE)

    reading = monitor.update(cpu_percent=0.0, now=0.0)

    assert reading.source == SOURCE_ESTIMATE
    assert reading.celsius < 45
    assert reading.state == STATE_COOL


def test_threshold_change_recomputes_state():
    monitor = TemperatureMonitor(reader=FakeReader(40.0), cool_below=50, hot_from=80)
    assert monitor.update(0, now=0.0).state == STATE_COOL
    monitor.set_thresholds(20, 30)
    assert monitor.update(0, now=1.0).state == STATE_HOT
