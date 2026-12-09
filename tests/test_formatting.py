from deskpulse.formatting import clamp_percent, format_bytes, format_speed


def test_format_bytes():
    assert format_bytes(0) == "0 B"
    assert format_bytes(1024) == "1.0 KB"
    assert format_bytes(1536) == "1.5 KB"


def test_format_speed_and_percent():
    assert format_speed(1024 * 1024) == "1.0 MB/s"
    assert clamp_percent(120) == 100
    assert clamp_percent(-1) == 0
