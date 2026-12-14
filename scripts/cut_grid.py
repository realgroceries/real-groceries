"""Cut a generated food "contact sheet" (RGBA, transparent background, items in a grid) into one PNG per item.

    python scripts/cut_grid.py sheet.png name1,name2,...  [--out content/gen/library/grid] [--cols 4]

Names go left to right, top to bottom; "-" skips an item. Items are found from the alpha channel (faint
halos dropped): empty horizontal gaps split the rows, then empty vertical gaps split each row, so items
don't have to sit exactly on a grid, only in rows with clear space between them. Output: tight-cropped RGBA PNGs,
longest side at most 640 px.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def _runs(profile: np.ndarray, min_gap: int, min_len: int) -> list[tuple[int, int]]:
    """Spans where profile > 0, merging gaps shorter than min_gap and dropping spans shorter than min_len."""
    on = np.flatnonzero(profile > 0)
    if not len(on):
        return []
    spans, s0, prev = [], on[0], on[0]
    for x in on[1:]:
        if x - prev > min_gap:
            spans.append((s0, prev + 1))
            s0 = x
        prev = x
    spans.append((s0, prev + 1))
    return [(a, b) for a, b in spans if b - a >= min_len]


def cut(sheet: Path, names: list[str], out: Path, cols: int = 4, lo: int = 60, hi: int = 200) -> list[Path]:
    im = Image.open(sheet).convert("RGBA")
    arr = np.asarray(im).copy()
    a = ((arr[..., 3].astype(np.float32) - lo) / (hi - lo)).clip(0, 1)  # drop faint halos, keep glass see-through
    arr[..., 3] = (a * 255).astype(np.uint8)
    mask = a > 0.5
    H, W = mask.shape
    boxes = []
    for y0, y1 in _runs(mask.sum(1) > W * 0.004, 12, H // 20):
        band = mask[y0:y1]
        for x0, x1 in _runs(band.sum(0) > 2, 12, W // 30):
            ys = np.flatnonzero(band[:, x0:x1].any(1))
            boxes.append((y0 + ys[0], x0, y0 + ys[-1] + 1, x1))
    cells = len(boxes) != len(names)
    if cells:  # items touch across rows: fall back to equal grid cells
        rows = -(-len(names) // cols)
        ch, cw = H / rows, W / cols
        boxes = []
        for r in range(rows):
            for c in range(cols):
                y0, x0 = int(r * ch), int(c * cw)
                cell = mask[y0:int((r + 1) * ch), x0:int((c + 1) * cw)]
                # keep the biggest span each way, so slivers of the neighbours at the cell edge drop out
                yr = max(_runs(cell.sum(1), 6, 1) or [(0, 1)], key=lambda t: t[1] - t[0])
                xr = max(_runs(cell[yr[0]:yr[1]].sum(0), 6, 1) or [(0, 1)], key=lambda t: t[1] - t[0])
                boxes.append((y0 + yr[0], x0 + xr[0], y0 + yr[1], x0 + xr[1]))
        print(f"note: used equal {cols}x{rows} cells; check the crops")
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for (y0, x0, y1, x1), name in zip(boxes, names):
        if name == "-":
            continue
        pad = 0 if cells else 10
        img = Image.fromarray(arr[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad], "RGBA")
        img = img.crop(img.getbbox())
        img.thumbnail((640, 640), Image.LANCZOS)
        p = out / f"{name}.png"
        img.save(p, optimize=True)
        paths.append(p)
    return paths


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("names")
    ap.add_argument("--out", default="content/gen/library/grid")
    ap.add_argument("--cols", type=int, default=4)
    a = ap.parse_args()
    for p in cut(Path(a.sheet), a.names.split(","), Path(a.out), a.cols):
        print(p)
