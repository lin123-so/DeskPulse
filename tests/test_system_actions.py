from unittest.mock import MagicMock, patch

from deskpulse.system_actions import empty_recycle_bin, open_task_manager


def test_task_manager_uses_direct_executable():
    with patch("deskpulse.system_actions.subprocess.Popen") as popen:
        success, _ = open_task_manager()

    assert success
    popen.assert_called_once_with(["taskmgr.exe"], close_fds=True)


def test_recycle_bin_uses_no_confirmation_after_hold():
    empty = MagicMock(return_value=0)
    shell = MagicMock()
    shell.SHEmptyRecycleBinW = empty
    with (
        patch("deskpulse.system_actions.sys.platform", "win32"),
        patch("deskpulse.system_actions.ctypes.WinDLL", return_value=shell),
    ):
        success, message = empty_recycle_bin()

    assert success
    assert "已清空" in message
    empty.assert_called_once()
