from types import SimpleNamespace
from unittest.mock import patch

from deskpulse.monitors import SystemMonitor, calculate_rate


def counters(received, sent):
    return {"Ethernet": SimpleNamespace(bytes_recv=received, bytes_sent=sent)}


def test_calculate_rate_handles_counter_reset():
    assert calculate_rate(2000, 1000, 2) == 500
    assert calculate_rate(100, 200, 2) == 0
    assert calculate_rate(200, 100, 0) == 0


def test_network_uses_selected_interface_and_time_delta():
    monitor = SystemMonitor()
    monitor.selected_nic = "Ethernet"
    with (
        patch("deskpulse.monitors.psutil.net_io_counters", return_value=counters(1000, 500)),
        patch("deskpulse.monitors.time.monotonic", return_value=10.0),
    ):
        first = monitor.network()
    with (
        patch("deskpulse.monitors.psutil.net_io_counters", return_value=counters(3000, 1000)),
        patch("deskpulse.monitors.time.monotonic", return_value=12.0),
    ):
        second = monitor.network()

    assert first.download_bps == 0
    assert second.interface == "Ethernet"
    assert second.download_bps == 1000
    assert second.upload_bps == 250


def test_fixed_disks_skip_removable_media():
    partitions = [
        SimpleNamespace(mountpoint="C:\\", fstype="NTFS", opts="rw,fixed"),
        SimpleNamespace(mountpoint="E:\\", fstype="FAT32", opts="rw,removable"),
    ]
    usage = SimpleNamespace(percent=50.0, free=512, total=1024)
    with (
        patch("deskpulse.monitors.psutil.disk_partitions", return_value=partitions),
        patch("deskpulse.monitors.psutil.disk_usage", return_value=usage) as disk_usage,
        patch.dict("os.environ", {"SystemRoot": "C:\\Windows"}),
    ):
        disks = SystemMonitor.disks()

    assert len(disks) == 1
    assert disks[0].name == "C:"
    disk_usage.assert_called_once_with("C:\\")
