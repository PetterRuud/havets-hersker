"""Reads a battle sea picture (assets/battle/back/bbackNN.png, 1024 x 768, seen from straight above) for the redraw: where
the land is. ground.py makes the ground from it, sea_view.py (Blender) the picture.

    PYTHON -I tools/comfyui/battle/seas/trace.py NN [NN ...]      (or all)

writes work/NN/land.png, the original's land, which check.py compares the render against.

The battle itself sails a hex grid of its own (assets/battle/levels.json), not the picture, so the coasts must stay on the
original's pixels: the land is read pixel by pixel (the water tints all it covers blue; land above it is not).
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
WORK = os.path.join(HERE, "work")
W, H = 1024, 768
# The picture is read with this much border repeated round it, so land touching the frame runs on
# past it and no coast is drawn along the frame.
PAD = 24

# A pixel is land where the water's blue tint is under this (blue minus the larger of red and green,
# on the picture with its wave glints filtered out). Per-picture overrides in TUNING.
LAND_TINT = 2.0
LAND_CORE = -2.5
LAND_REACH = 6
CORE_MIN = 14
# Sea pockets inside land smaller than this are land (the pale rock reads a little blue in places).
HOLE_FILL = 260
HOLE_DARK_MAX = 4000
HOLE_DARK_TINT = 5.0
HOLE_GLINTS = 0.015
# Land patches smaller than this are glints or noise, not rocks.
MIN_ISLAND = 10

TUNING = json.load(open(os.path.join(HERE, "tuning.json"))) if os.path.exists(os.path.join(HERE, "tuning.json")) else {}
MANMADE = json.load(open(os.path.join(HERE, "manmade.json"))) if os.path.exists(os.path.join(HERE, "manmade.json")) else {}


def read(n):
    im = cv2.imread(os.path.join(ROOT, "assets", "battle", "back", "bback%02d.png" % n))
    if im is None:
        raise SystemExit("no picture %d" % n)
    return im


def manmade_mask(n, shape, offset, sheds=False, grow=2.0):
    """The man-made pieces' footprints (manmade.json), in the (padded) picture: the piers, and with
    sheds=True the sheds too, each grown by `grow` pixels."""
    m = np.zeros(shape, np.uint8)
    entry = MANMADE.get(str(n), {})
    for pier in entry.get("piers", []):
        pts = np.array(pier["line"], np.float32) + offset
        w = float(pier.get("w", 5))
        for a, b in zip(pts[:-1], pts[1:]):
            cv2.line(m, tuple(int(round(v)) for v in a), tuple(int(round(v)) for v in b), 1, max(1, int(round(w + grow))))
    if sheds:
        for shed in entry.get("sheds", []):
            (cx, cy), (length, width) = shed["c"], shed["size"]
            box = cv2.boxPoints(((cx + offset, cy + offset), (length + 2 * grow, width + 2 * grow), float(shed.get("angle", 0))))
            cv2.fillPoly(m, [np.round(box).astype(np.int32)], 1)
    return m


def tint(im):
    """The water's blue tint per pixel, the glints filtered out."""
    med = cv2.medianBlur(im, 5).astype(np.float32)
    sm = cv2.GaussianBlur(med, (0, 0), 1.0)
    return sm[..., 0] - np.maximum(sm[..., 1], sm[..., 2])


def land_of(n, im):
    tune = TUNING.get(str(n), {})
    bl = tint(im)
    # Hysteresis: land is surely land where the tint is well below the line (LAND_CORE), and reaches
    # from there over pixels under the line (LAND_TINT) for at most LAND_REACH pixels. The rock under
    # the shallows reads nearly untinted in patches, but never well below, so it stays sea.
    core = (bl < float(tune.get("core", LAND_CORE))).astype(np.uint8)
    core = cv2.medianBlur(core * 255, 5) > 127
    lab, k = ndimage.label(core)
    if k:
        sizes = ndimage.sum(np.ones(lab.shape), lab, np.arange(1, k + 1))
        core = np.concatenate([[False], sizes >= CORE_MIN])[lab]
    under = bl < float(tune.get("tint", LAND_TINT))
    land = core.copy()
    step = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    for _ in range(int(tune.get("reach", LAND_REACH))):
        land = (cv2.dilate(land.astype(np.uint8), step) > 0) & under | land
    # The piers over the water are drawn as piers, not land.
    piers = manmade_mask(n, land.shape, 0, grow=6.0)
    if piers.any():
        zone = cv2.dilate(piers, np.ones((11, 11), np.uint8)) > 0
        # Under a pier, land only where the land runs on well past it on both sides (the pier's
        # landward end); a deck over the water, its shadow and its posts are not land.
        solid = cv2.erode(land.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
        cut = land & ~((piers > 0) & ~cv2.dilate(solid.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool))
        opened = cv2.morphologyEx(cut.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
        land = np.where(zone, opened, land)
        # Specks of land by a pier are its posts and shadow.
        near = cv2.dilate(piers, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))) > 0
        lab, k = ndimage.label(land)
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            piece = lab[sl] == i
            if piece.sum() < 90 and (near[sl] & piece).mean() / max(piece.mean(), 1e-9) > 0.5:
                land[sl][piece] = False
    # The binary mask smoothed: specks of glint or shadow out.
    land = cv2.medianBlur(land.astype(np.uint8) * 255, 5) > 127
    for poly in tune.get("land", []):
        cv2.fillPoly(land.view(np.uint8), [np.array(poly, np.int32)], 1)
    for poly in tune.get("sea", []):
        cv2.fillPoly(land.view(np.uint8), [np.array(poly, np.int32)], 0)
    land = land.astype(bool)
    # Small sea pockets inside the land are land.
    lab, k = ndimage.label(~land)
    if k:
        sizes = ndimage.sum(np.ones(lab.shape), lab, np.arange(1, k + 1))
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        fill = np.zeros(k + 1, bool)
        tints = ndimage.median(bl, lab, np.arange(1, k + 1))
        raw = im.astype(np.int16)
        glint = ((raw.min(axis=2) > 140) & (raw[..., 0] >= raw[..., 2])).astype(np.float64)
        glints = ndimage.mean(glint, lab, np.arange(1, k + 1))
        for i, (s, t, g) in enumerate(zip(sizes, tints, glints), 1):
            # A small pocket, or a larger one barely tinted and without the waves' glints: dark land
            # in shadow, not water (water inside the land is as blue as the shallows, or glints).
            if i not in edge and (s < HOLE_FILL or (s < HOLE_DARK_MAX and t < HOLE_DARK_TINT and g < HOLE_GLINTS)):
                fill[i] = True
        land |= fill[lab]
    # Specks of land out.
    lab, k = ndimage.label(land)
    if k:
        sizes = ndimage.sum(np.ones(lab.shape), lab, np.arange(1, k + 1))
        keep = np.concatenate([[False], sizes >= int(tune.get("min_island", MIN_ISLAND))])
        land = keep[lab]
    return land


def main(n):
    land = land_of(n, read(n))
    out_dir = os.path.join(WORK, "%02d" % n)
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, "land.png"), land.astype(np.uint8) * 255)
    print("traced %02d" % n)


if __name__ == "__main__":
    args = sys.argv[1:]
    numbers = range(1, 41) if args == ["all"] else [int(a) for a in args]
    for n in numbers:
        main(n)
