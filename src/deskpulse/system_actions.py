from __future__ import annotations

import ctypes
import subprocess
import sys


SHERB_NOCONFIRMATION = 0x00000001
SHERB_NOPROGRESSUI = 0x00000002
SHERB_NOSOUND = 0x00000004


def open_task_manager() -> tuple[bool, str]:
    try:
        subprocess.Popen(["taskmgr.exe"], close_fds=True)
        return True, "已打开任务管理器"
    except OSError as exc:
        return False, f"无法打开任务管理器：{exc}"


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
