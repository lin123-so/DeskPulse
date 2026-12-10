from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the single-file DeskPulse.exe")
    parser.add_argument(
        "--dist",
        default=str(ROOT / "dist"),
        help="输出目录，默认为项目下的 dist",
    )
    options = parser.parse_args()
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "DeskPulse",
        "--icon",
        str(ROOT / "assets" / "deskpulse.ico"),
        "--add-data",
        f"{ROOT / 'assets' / 'themes' / 'pip'}{os.pathsep}themes/pip",
        "--paths",
        str(ROOT / "src"),
        "--distpath",
        options.dist,
        "--workpath",
        str(ROOT / "build"),
        "--specpath",
        str(ROOT),
        str(ROOT / "launcher.py"),
    ]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
