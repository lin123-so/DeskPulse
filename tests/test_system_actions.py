from unittest.mock import MagicMock, patch

from deskpulse.system_actions import _task_manager_file, empty_recycle_bin, open_task_manager


def _windows_error(code: int, text: str) -> OSError:
    return OSError(13, text, None, code)


def test_task_manager_uses_direct_executable():
    with (
        patch("deskpulse.system_actions.subprocess.Popen") as popen,
        patch("deskpulse.system_actions.os.startfile") as startfile,
    ):
        success, _ = open_task_manager()

    assert success
    popen.assert_called_once_with([_task_manager_file()], close_fds=True)
    startfile.assert_not_called()


def test_task_manager_falls_back_to_shell_when_elevation_required():
    with (
        patch("deskpulse.system_actions.subprocess.Popen", side_effect=_windows_error(740, "需要提升")),
        patch("deskpulse.system_actions.os.startfile") as startfile,
    ):
        success, message = open_task_manager()

    assert success
    assert "已打开" in message
    startfile.assert_called_once_with(_task_manager_file())


def test_task_manager_reports_other_launch_errors():
    with (
        patch("deskpulse.system_actions.subprocess.Popen", side_effect=_windows_error(2, "找不到文件")),
        patch("deskpulse.system_actions.os.startfile") as startfile,
    ):
        success, message = open_task_manager()

    assert not success
    assert "无法打开任务管理器" in message
    startfile.assert_not_called()


def test_task_manager_reports_cancelled_elevation():
    with (
        patch("deskpulse.system_actions.subprocess.Popen", side_effect=_windows_error(740, "需要提升")),
        patch("deskpulse.system_actions.os.startfile", side_effect=_windows_error(1223, "已取消")),
    ):
        success, message = open_task_manager()

    assert not success
    assert "已取消" in message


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
