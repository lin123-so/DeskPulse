from __future__ import annotations

import ctypes
import os
import subprocess
import sys


SHERB_NOCONFIRMATION = 0x00000001
SHERB_NOPROGRESSUI = 0x00000002
SHERB_NOSOUND = 0x00000004
ERROR_ELEVATION_REQUIRED = 740
ERROR_CANCELLED = 1223


def _task_manager_file() -> str:
    system_file = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskmgr.exe")
    return system_file if os.path.isfile(system_file) else "taskmgr.exe"


def open_task_manager() -> tuple[bool, str]:
    # 直接启动最快，也最常见。个别系统设置下它会返回“需要提升”，
    # 这时改走系统外壳，由 Windows 负责提升权限（可能弹出确认提示）。
    try:
        subprocess.Popen([_task_manager_file()], close_fds=True)
        return True, "已打开任务管理器"
    except OSError as exc:
        if getattr(exc, "winerror", None) != ERROR_ELEVATION_REQUIRED:
            return False, f"无法打开任务管理器：{exc}"
    try:
        os.startfile(_task_manager_file())
    except OSError as exc:
        if getattr(exc, "winerror", None) == ERROR_CANCELLED:
            return False, "已取消打开任务管理器"
        return False, f"无法打开任务管理器：{exc}"
    return True, "已打开任务管理器"


def empty_recycle_bin() -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "清空回收站仅支持 Windows"
    try:
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        empty = shell32.SHEmptyRecycleBinW
        empty.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint]
        empty.restype = ctypes.c_long
        result = empty(
            None,
            None,
            SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND,
        )
        if result == 0:
            return True, "回收站已清空"
        return False, f"清空回收站失败（HRESULT 0x{result & 0xFFFFFFFF:08X}）"
    except (OSError, AttributeError) as exc:
        return False, f"清空回收站失败：{exc}"
