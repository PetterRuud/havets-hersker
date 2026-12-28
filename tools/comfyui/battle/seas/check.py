"""Checks the rendered seas against the originals and writes them into the game.

    PYTHON -I tools/comfyui/battle/seas/check.py NN [NN ...] | all  [--write] [--sheet]

For each picture: the land as the render draws it (renders/bbackNN_mask.png, at the render's size,
taken to the original's 1024 x 768 by area) against the original's land (work/NN/land.png): the share
of the original's land kept, the share of the drawn land that is the original's, their IoU, and every
island or rock of the original (each piece of land of MIN_PIECE pixels or more) that the render lost
(less than half of it drawn), and the open cells of the battle's own hex grid whose middle is land in
the original and in the render (the grid, not the picture, decides where ships sail; the two counts
should match). Prints one line per picture and writes renders/check.json.

--write  saves each render as assets/battle/back/ny/x4/bbackNN.jpg (2048 x 1536, quality 90), the
         picture Style.art draws in "Grafikk: ny" in place of the original.
--sheet  writes .shots/battle_ny/seas/sheet_NN-MM.jpg, original | new, eight pictures a sheet, and
         .shots/battle_ny/seas/bbackNN.jpg, each pair at full size.
--grid   writes .shots/battle_ny/seas/grid_NN.jpg, original | new with the level's hex grid on both:
         a red dot on each blocked cell, a magenta ring on each open cell (one ships sail) whose
         middle the render draws mostly as land. Rings on the coast are the grid's own coarseness
         (the original's land lies there too); a ring well off the original's visible coast is land
         drawn where ships sail, such as a shelf of dark rock under the water read as rock above it.
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
RENDERS = os.path.join(HERE, "renders")
GAME = os.path.join(ROOT, "assets", "battle", "back", "ny", "x4")
SHOTS = os.path.join(ROOT, ".shots", "battle_ny", "seas")
MIN_PIECE = 6
LEVELS = json.load(open(os.path.join(ROOT, "assets", "battle", "levels.json")))


def check(n):
    orig = cv2.imread(os.path.join(HERE, "work", "%02d" % n, "land.png"), cv2.IMREAD_GRAYSCALE) > 127
    drawn = cv2.imread(os.path.join(RENDERS, "bback%02d_mask.png" % n), cv2.IMREAD_GRAYSCALE)
    drawn = cv2.resize(drawn.astype(np.float32) / 255, (orig.shape[1], orig.shape[0]), interpolation=cv2.INTER_AREA) > 0.5
    inter = np.sum(orig & drawn)
    union = np.sum(orig | drawn)
    lab, k = ndimage.label(orig)
    lost = []
    for i in range(1, k + 1):
        piece = lab == i
        size = int(piece.sum())
        if size < MIN_PIECE:
            continue
        if np.sum(piece & drawn) < 0.5 * size:
            ys, xs = np.nonzero(piece)
            lost.append([int(xs.mean()), int(ys.mean()), size])
    pieces = int(sum(1 for i in range(1, k + 1) if np.sum(lab == i) >= MIN_PIECE))
    # The battle's own grid (assets/battle/levels.json, the level drawn on this picture): its open
    # cells whose middle the original draws as land, and the render.
    cells_orig = cells_new = 0
    for level in LEVELS:
        if str(level.get("album", "")).lower().endswith("bback%02d.alb" % n):
            for cell, v in enumerate(level["cells"]):
                if v != 0:
                    continue
                row, col = divmod(cell, 23)
                x = int((col * 30 + (row & 1) * 15 - 15 - 2 + 15) * 1.5)
                y = int((row * 30 + 15) * 1.5)
                if 0 <= x < 1024 and 0 <= y < 768:
                    cells_orig += int(orig[y, x])
                    cells_new += int(drawn[y, x])
    return {
        "open_cells_on_land": [cells_orig, cells_new],
        "picture": n,
        "land_px": int(orig.sum()),
        "kept": round(float(inter / max(1, orig.sum())), 4),
        "true": round(float(inter / max(1, drawn.sum())), 4),
        "iou": round(float(inter / max(1, union)), 4) if union else 1.0,
        "pieces": pieces,
        "lost": lost,
    }


def cell_middle(cell):
    """A cell's middle in picture pixels (BattleSim.cell_center, times the picture's 1.5)."""
    row, col = divmod(cell, 23)
    return (col * 30 + (row & 1) * 15 - 2) * 1.5, (row * 30 + 15) * 1.5


def grid(n):
    """The level's grid on the original and the render; returns the open cells drawn as land."""
    a = cv2.imread(os.path.join(ROOT, "assets", "battle", "back", "bback%02d.png" % n))
    b = cv2.resize(cv2.imread(os.path.join(RENDERS, "bback%02d.png" % n)), (1024, 768), interpolation=cv2.INTER_AREA)
    m = cv2.imread(os.path.join(RENDERS, "bback%02d_mask.png" % n), cv2.IMREAD_GRAYSCALE)
    drawn = cv2.resize(m.astype(np.float32) / 255, (1024, 768), interpolation=cv2.INTER_AREA) > 0.5
    yy, xx = np.mgrid[0:768, 0:1024]
    flagged = []
    for level in LEVELS:
        if not str(level.get("album", "")).lower().endswith("bback%02d.alb" % n):
            continue
        for cell, v in enumerate(level["cells"]):
            x, y = cell_middle(cell)
            if v == 4 or not (0 <= x < 1024 and 0 <= y < 768):
                continue
            for im in (a, b):
                if v != 0:
                    cv2.circle(im, (int(x), int(y)), 2, (0, 0, 200), -1)
            if v == 0 and drawn[((xx - x) ** 2 + (yy - y) ** 2) <= 144].mean() > 0.35:
                flagged.append(cell)
                for im in (a, b):
                    cv2.circle(im, (int(x), int(y)), 12, (255, 0, 255), 2)
    os.makedirs(SHOTS, exist_ok=True)
    cv2.imwrite(os.path.join(SHOTS, "grid_%02d.jpg" % n), np.hstack([a, np.full((768, 8, 3), 255, np.uint8), b]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return flagged


def write(n):
    im = cv2.imread(os.path.join(RENDERS, "bback%02d.png" % n))
    os.makedirs(GAME, exist_ok=True)
    cv2.imwrite(os.path.join(GAME, "bback%02d.jpg" % n), im, [cv2.IMWRITE_JPEG_QUALITY, 90])


def sheets(numbers):
    os.makedirs(SHOTS, exist_ok=True)
    tiles = []
    for n in numbers:
        a = cv2.imread(os.path.join(ROOT, "assets", "battle", "back", "bback%02d.png" % n))
        b = cv2.imread(os.path.join(RENDERS, "bback%02d.png" % n))
        b1 = cv2.resize(b, (1024, 768), interpolation=cv2.INTER_AREA)
        pair = np.hstack([a, np.full((768, 8, 3), 255, np.uint8), b1])
        cv2.imwrite(os.path.join(SHOTS, "bback%02d.jpg" % n), pair, [cv2.IMWRITE_JPEG_QUALITY, 88])
        t = cv2.resize(pair, (pair.shape[1] // 3, pair.shape[0] // 3), interpolation=cv2.INTER_AREA)
        cv2.putText(t, "%d" % n, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 4)
        cv2.putText(t, "%d" % n, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        tiles.append(t)
    for s in range(0, len(tiles), 8):
        group = tiles[s:s + 8]
        while len(group) % 2:
            group.append(np.zeros_like(tiles[0]))
        rows = [np.hstack([group[i], np.full((group[i].shape[0], 12, 3), 40, np.uint8), group[i + 1]]) for i in range(0, len(group), 2)]
        sheet = np.vstack([np.vstack([r, np.full((12, r.shape[1], 3), 40, np.uint8)]) for r in rows])
        cv2.imwrite(os.path.join(SHOTS, "sheet_%02d-%02d.jpg" % (numbers[s], numbers[min(s + 7, len(numbers) - 1)])), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    numbers = list(range(1, 41)) if args == ["all"] else [int(a) for a in args]
    results = {}
    path = os.path.join(RENDERS, "check.json")
    if os.path.exists(path):
        results = json.load(open(path))
    for n in numbers:
        if not os.path.exists(os.path.join(RENDERS, "bback%02d_mask.png" % n)):
            print("bback%02d  not rendered" % n)
            continue
        r = check(n)
        results[str(n)] = r
        print("bback%02d  land %6d px  kept %.3f  true %.3f  IoU %.3f  pieces %3d  lost %s  open cells on land %d -> %d" % (
            n, r["land_px"], r["kept"], r["true"], r["iou"], r["pieces"], r["lost"] or "none", *r["open_cells_on_land"]))
        if "--grid" in sys.argv:
            print("         open cells drawn mostly as land: %s" % (grid(n) or "none"))
        if "--write" in sys.argv:
            write(n)
    json.dump(results, open(path, "w"), indent=1)
    if "--sheet" in sys.argv:
        sheets([n for n in numbers if os.path.exists(os.path.join(RENDERS, "bback%02d.png" % n))])
