"""Cut green-screen character renders into transparent theme-pack assets.

Usage:
    python scripts/make_theme_assets.py --manifest build/characters/manifest.json

The manifest maps each theme to its three source renders and its palette. The
script removes the flat green background, crops and resizes the character, and
writes ``<output>/<theme id>/{theme.json, normal.png, hot.png, cool.png}``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

STATES = ("normal", "hot", "cool")
TARGET_HEIGHT = 512
MARK_WIDTH_RATIO = 0.2
MARK_HEIGHT_RATIO = 0.08
STRONG_GREEN = 90
WEAK_GREEN = 40


def _to_bgra(image: QImage) -> np.ndarray:
    image = image.convertToFormat(QImage.Format.Format_ARGB32)
    raw = np.array(image.constBits(), dtype=np.uint8)
    return raw.reshape(image.height(), image.width(), 4).copy()


def _greenness(bgra: np.ndarray) -> np.ndarray:
    red = bgra[:, :, 2].astype(np.int16)
    green = bgra[:, :, 1].astype(np.int16)
    blue = bgra[:, :, 0].astype(np.int16)
    return green - np.maximum(red, blue)


def _neighbour_min(mask: np.ndarray) -> np.ndarray:
    padded = np.pad(mask, 1, mode="edge")
    result = mask.copy()
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            if dy == 1 and dx == 1:
                continue
            result &= padded[dy : dy + mask.shape[0], dx : dx + mask.shape[1]]
    return result


def _flood_background(is_green: np.ndarray) -> np.ndarray:
    """Mark green pixels reachable from the image border."""
    height, width = is_green.shape
    background = np.zeros_like(is_green)
    stack: list[tuple[int, int]] = []
    for x in range(width):
        for y in (0, height - 1):
            if is_green[y, x] and not background[y, x]:
                background[y, x] = True
                stack.append((y, x))
    for y in range(height):
        for x in (0, width - 1):
            if is_green[y, x] and not background[y, x]:
                background[y, x] = True
                stack.append((y, x))
    while stack:
        y, x = stack.pop()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < height and 0 <= nx < width and is_green[ny, nx] and not background[ny, nx]:
                background[ny, nx] = True
                stack.append((ny, nx))
    return background


def _erase_corner_mark(bgra: np.ndarray) -> None:
    """Paint over the small generator mark stamped in the bottom-right corner."""
    height, width = bgra.shape[:2]
    mark_w, mark_h = int(width * MARK_WIDTH_RATIO), int(height * MARK_HEIGHT_RATIO)
    region = bgra[height - mark_h :, width - mark_w :]
    green = _greenness(region) > STRONG_GREEN
    if not green.any():
        return
    fill = np.median(region[green].reshape(-1, 4), axis=0)
    region[~green] = fill


def _prune_specks(opaque: np.ndarray) -> np.ndarray:
    """Drop tiny stray islands left in the backdrop; the marks around a character are kept."""
    factor = 4
    height, width = opaque.shape
    small = opaque[: height // factor * factor, : width // factor * factor]
    small = small.reshape(small.shape[0] // factor, factor, small.shape[1] // factor, factor)
    small = small.any(axis=(1, 3))
    seen = np.zeros_like(small)
    areas: list[int] = []
    keep = np.zeros_like(small)
    for start_y, start_x in zip(*np.nonzero(small)):
        if seen[start_y, start_x]:
            continue
        stack = [(int(start_y), int(start_x))]
        seen[start_y, start_x] = True
        cells = []
        while stack:
            y, x = stack.pop()
            cells.append((y, x))
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        areas.append(cells)
    if not areas:
        return opaque
    largest = max(len(cells) for cells in areas)
    for cells in areas:
        if len(cells) * 250 >= largest:
            for y, x in cells:
                keep[y, x] = True
    kept = np.repeat(np.repeat(keep, factor, axis=0), factor, axis=1)
    result = np.zeros_like(opaque)
    result[: kept.shape[0], : kept.shape[1]] = opaque[: kept.shape[0], : kept.shape[1]] & kept
    result[kept.shape[0] :, :] = opaque[kept.shape[0] :, :]
    result[:, kept.shape[1] :] = opaque[:, kept.shape[1] :]
    return result


def cut_out(source: QImage) -> QImage:
    bgra = _to_bgra(source)
    _erase_corner_mark(bgra)
    greenness = _greenness(bgra)
    # Pockets of backdrop enclosed by the character share its flat colour; the
    # strong threshold keeps green details on the character itself.
    background = _flood_background(greenness > WEAK_GREEN) | (greenness > STRONG_GREEN)
    opaque = _prune_specks(~background)
    rows = np.flatnonzero(opaque.any(axis=1))
    columns = np.flatnonzero(opaque.any(axis=0))
    if not len(rows) or not len(columns):
        raise ValueError("no foreground found")
    margin = 6
    top, bottom = max(0, rows[0] - margin), min(bgra.shape[0] - 1, rows[-1] + margin)
    left, right = max(0, columns[0] - margin), min(bgra.shape[1] - 1, columns[-1] + margin)
    bgra = bgra[top : bottom + 1, left : right + 1]
    opaque = opaque[top : bottom + 1, left : right + 1]

    # Shrink by one pixel to drop the green fringe, then soften the silhouette.
    alpha = _neighbour_min(opaque).astype(np.float32)
    padded = np.pad(alpha, 1, mode="constant")
    soft = (
        4 * alpha + padded[:-2, 1:-1] + padded[2:, 1:-1] + padded[1:-1, :-2] + padded[1:-1, 2:]
    ) / 8.0
    bgra[:, :, 3] = (np.clip(soft * 1.4, 0, 1) * 255).astype(np.uint8)
    height, width = bgra.shape[:2]
    result = QImage(np.ascontiguousarray(bgra), width, height, QImage.Format.Format_ARGB32).copy()
    target_height = TARGET_HEIGHT
    return result.scaled(
        max(1, round(target_height * width / height)),
        target_height,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    for theme in manifest["themes"]:
        output = args.manifest.resolve().parent / theme["output"] / theme["id"]
        output.mkdir(parents=True, exist_ok=True)
        for state in STATES:
            cut = cut_out(QImage(str(args.manifest.resolve().parent / theme["sources"][state])))
            if not cut.save(str(output / f"{state}.png"), "PNG"):
                raise SystemExit(f"failed to write {output / state}.png")
        theme_json = {"format": 1, "id": theme["id"], "name": theme["name"], "palette": theme["palette"]}
        (output / "theme.json").write_text(
            json.dumps(theme_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print("theme", theme["id"], "->", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
