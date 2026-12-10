"""Copy theme packs next to the program and bundle them into one zip file.

Usage:
    python scripts/pack_themes.py --source build/theme-packs --output dist/themes

Theme packs that are not meant for the public repository stay out of git; this
script only copies an existing folder and zips it.
"""
from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("theme.json", "normal.png", "hot.png", "cool.png")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="folder holding one sub-folder per theme")
    parser.add_argument("--output", required=True, type=Path, help="themes folder to create next to the program")
    parser.add_argument("--zip", type=Path, help="optional zip file to create from the output folder")
    args = parser.parse_args()

    source = (ROOT / args.source).resolve() if not args.source.is_absolute() else args.source
    output = (ROOT / args.output).resolve() if not args.output.is_absolute() else args.output
    output.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for folder in sorted(source.iterdir()):
        if not folder.is_dir() or not all((folder / name).is_file() for name in REQUIRED):
            print("skip incomplete", folder.name)
            continue
        target = output / folder.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(folder, target)
        copied.append(target)
        print("packed", folder.name)
    if args.zip:
        zip_path = (ROOT / args.zip).resolve() if not args.zip.is_absolute() else args.zip
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for folder in copied:
                for file in sorted(folder.iterdir()):
                    archive.write(file, f"{folder.name}/{file.name}")
        print("zip", zip_path, zip_path.stat().st_size // 1024, "KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
