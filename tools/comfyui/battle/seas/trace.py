"""Reads a battle sea picture (assets/battle/back/bbackNN.png, 1024 x 768, seen from straight above)
for the low-poly redraw: where the land is, the depth of the water, the relief and colour of the land,
the trees, and the points of the faceted mesh. build.py (Blender) builds and renders the scene from it.

    PYTHON -I tools/comfyui/battle/seas/trace.py NN [NN ...]      (or all)

writes work/NN/: land.png (the original's land, the reference the check compares against),
scene.json (the coasts as straight-sided rings, the mesh points, the trees, the man-made pieces) and
maps.npz (height, land and sea colour, the coast mask the mesh's faces are sorted by).

The battle itself sails a hex grid of its own (assets/battle/levels.json), not the picture, so the
coasts must stay on the original's pixels: the land is read pixel by pixel (the water tints all it
covers blue; land above it is not), traced between the pixel centres at four times the size and cut
into straight sides at most COAST_TOLERANCE off the traced line and at most COAST_SIDE long.
"""
import json
import math
import os
import random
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
UP = 4  # the coast is traced at this many times the picture's size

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
COAST_TOLERANCE = 1.2
COAST_SIDE = 8.0
# The mesh: a point every LAND_STEP on land; at sea from SEA_NEAR by the coast to SEA_FAR in the deep.
LAND_STEP = 10.0
SEA_NEAR = 13.0
SEA_FAR = 46.0
SAND_WIDTH = 4.0  # land this near the coast is sand, where it is low
TREE_STEP = 6.5

TUNING = json.load(open(os.path.join(HERE, "tuning.json"))) if os.path.exists(os.path.join(HERE, "tuning.json")) else {}
MANMADE = json.load(open(os.path.join(HERE, "manmade.json"))) if os.path.exists(os.path.join(HERE, "manmade.json")) else {}

# The overhaul's palette (the low-poly chart's, src/view/lowpoly/lowpoly_chart.gd, and the town
# views', tools/blender/town_view.py), sRGB 0-255.
SAND = np.array([214, 194, 146], np.float32)
SEA_DEEP = np.array([50, 92, 140], np.float32)
SEA_MID = np.array([58, 112, 152], np.float32)
SEA_SHALLOW = np.array([82, 146, 162], np.float32)
SEA_SHORE = np.array([118, 172, 170], np.float32)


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
    return sm[..., 0] - np.maximum(sm[..., 1], sm[..., 2]), med


def land_of(n, im):
    tune = TUNING.get(str(n), {})
    bl, med = tint(im)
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
    return land, bl, med


def simplify(ring, tol, side):
    """Douglas-Peucker on a closed ring, also splitting any side longer than `side`."""
    n = len(ring)
    if n < 4:
        return ring
    # Start from the two points farthest apart, so the ring's ends are not an arbitrary corner.
    a = 0
    b = int(np.argmax(np.sum((ring - ring[0]) ** 2, axis=1)))
    keep = np.zeros(n, bool)
    keep[a] = keep[b] = True
    stack = [(a, b), (b, n)]
    ext = np.vstack([ring, ring[:1]])
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        p, q = ext[i], ext[j]
        seg = ext[i + 1:j]
        d = q - p
        L = math.hypot(*d)
        if L < 1e-9:
            dev = np.hypot(*(seg - p).T)
        else:
            dev = np.abs(d[0] * (seg[:, 1] - p[1]) - d[1] * (seg[:, 0] - p[0])) / L
        k = int(np.argmax(dev))
        if dev[k] > tol or L > side:
            m = i + 1 + (k if dev[k] > tol else (j - i) // 2 - 1)
            keep[m % n] = True
            stack.append((i, m))
            stack.append((m, j))
    return ring[keep]


def trace_coast(land_pad):
    """The land's outlines as straight-sided rings, in padded picture pixels (pixel i spans i..i+1)."""
    big = cv2.resize(land_pad.astype(np.float32), None, fx=UP, fy=UP, interpolation=cv2.INTER_LINEAR) > 0.5
    contours, _ = cv2.findContours(big.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    rings = []
    for c in contours:
        pts = (c[:, 0, :].astype(np.float64) + 0.5) / UP
        area = abs(cv2.contourArea(pts.astype(np.float32)))
        if area < 6:
            # The smallest rocks as diamonds 2.5 pixels across.
            cx, cy = pts.mean(0)
            rings.append(np.array([[cx - 1.25, cy], [cx, cy - 1.25], [cx + 1.25, cy], [cx, cy + 1.25]]))
            continue
        s = simplify(pts, COAST_TOLERANCE, COAST_SIDE)
        if len(s) >= 3:
            rings.append(s)
    return rings


def raster(rings, shape, up):
    m = np.zeros((shape[0] * up, shape[1] * up), np.uint8)
    polys = [np.round(r * up * 16).astype(np.int32) for r in rings]
    cv2.fillPoly(m, polys, 255, lineType=cv2.LINE_8, shift=4)
    return m


def poisson(radius, region, rng, existing, step=3.0):
    """Points over `region` (bool, padded picture), each at least radius(x, y) from the others."""
    hgt, wid = region.shape
    cell = 4.0
    grid = {}

    def add(p):
        grid.setdefault((int(p[0] // cell), int(p[1] // cell)), []).append(p)

    for p in existing:
        add(p)
    ys, xs = np.mgrid[0:hgt:step, 0:wid:step]
    cand = np.stack([xs.ravel(), ys.ravel()], 1).astype(np.float64)
    cand += np.array([[rng.uniform(0, step), rng.uniform(0, step)] for _ in range(len(cand))])
    cand = cand[(cand[:, 0] < wid - 0.01) & (cand[:, 1] < hgt - 0.01)]
    ok = region[cand[:, 1].astype(int), cand[:, 0].astype(int)]
    cand = cand[ok]
    order = list(range(len(cand)))
    rng.shuffle(order)
    out = []
    for idx in order:
        p = cand[idx]
        r = radius(p)
        cx, cy = int(p[0] // cell), int(p[1] // cell)
        reach = int(math.ceil(r / cell))
        free = True
        for gx in range(cx - reach, cx + reach + 1):
            for gy in range(cy - reach, cy + reach + 1):
                for q in grid.get((gx, gy), ()):
                    if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 < r * r:
                        free = False
                        break
                if not free:
                    break
            if not free:
                break
        if free:
            out.append(p)
            add(p)
    return out


def grade_land(colour, land_dist):
    """The original's land colours, smoothed and lifted into the overhaul's brighter, muted palette."""
    c = colour.astype(np.float32)
    hsv = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    v2 = np.clip(0.16 + v * 1.0, 0, 1)
    s2 = np.clip(s * 1.2, 0, 0.62)
    out = cv2.cvtColor(np.dstack([h, s2 * 255, v2 * 255]).astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    return out


def main(n):
    tune = TUNING.get(str(n), {})
    rng = random.Random(1000 + n)
    im = read(n)
    land, bl, med = land_of(n, im)
    out_dir = os.path.join(WORK, "%02d" % n)
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, "land.png"), land.astype(np.uint8) * 255)

    # Everything else is read on the picture with its border repeated PAD pixels round it.
    P = PAD
    land_p = cv2.copyMakeBorder(land.astype(np.uint8), P, P, P, P, cv2.BORDER_REPLICATE) > 0
    # The depth, colours and trees are read with the piers and sheds painted out of the original.
    pieces = manmade_mask(n, im.shape[:2], 0, sheds=True, grow=4.0)
    clean = cv2.inpaint(im, pieces, 6, cv2.INPAINT_TELEA) if pieces.any() else im
    im_p = cv2.copyMakeBorder(clean, P, P, P, P, cv2.BORDER_REPLICATE)
    rings = trace_coast(land_p)
    coast4 = raster(rings, land_p.shape, UP)
    land_poly = cv2.resize(coast4, (land_p.shape[1], land_p.shape[0]), interpolation=cv2.INTER_AREA) > 127

    # --- The water's depth: its blue tint, from the coast's to the open sea's ---
    med_p = cv2.medianBlur(im_p, 5).astype(np.float32)
    sm = cv2.GaussianBlur(med_p, (0, 0), 4.0)
    bl4 = sm[..., 0] - np.maximum(sm[..., 1], sm[..., 2])
    sea_px = ~land_p
    deep = float(np.percentile(bl4[sea_px], 75)) if sea_px.any() else 40.0
    shore = float(tune.get("tint", LAND_TINT))
    depth = np.clip((bl4 - shore) / max(8.0, deep - shore), 0, 1) ** 0.8
    dist_sea = ndimage.distance_transform_edt(~land_poly)
    # By the coast the water is always a little shallow, however the original's tint reads there.
    depth = np.minimum(depth, 0.12 + dist_sea / 45.0)
    depth = cv2.GaussianBlur(depth.astype(np.float32), (0, 0), 2.0)
    d = depth[..., None]
    sea_col = np.where(d < 0.25, SEA_SHORE + (SEA_SHALLOW - SEA_SHORE) * (d / 0.25),
                       np.where(d < 0.6, SEA_SHALLOW + (SEA_MID - SEA_SHALLOW) * ((d - 0.25) / 0.35),
                                SEA_MID + (SEA_DEEP - SEA_MID) * ((d - 0.6) / 0.4)))

    # --- The land's relief: rising from the coast, higher where the original is light ---
    dist_land = ndimage.distance_transform_edt(land_poly)
    rgb = cv2.cvtColor(med_p.astype(np.uint8), cv2.COLOR_BGR2RGB)
    colour = cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 4.0)
    lum = cv2.GaussianBlur(cv2.cvtColor(med_p.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 5.0)
    hmax = float(tune.get("height", 34.0))
    noise = cv2.GaussianBlur(np.array([[rng.uniform(-1, 1) for _ in range(land_p.shape[1] // 8 + 2)] for _ in range(land_p.shape[0] // 8 + 2)], np.float32), (0, 0), 1.0)
    noise = cv2.resize(noise, (land_p.shape[1] + 16, land_p.shape[0] + 16), interpolation=cv2.INTER_CUBIC)[:land_p.shape[0], :land_p.shape[1]]
    height = hmax * (1 - np.exp(-dist_land / 17.0)) * (0.5 + 1.0 * lum + 0.4 * noise)
    # The ground under a shed is level, at its middle's height.
    for shed in MANMADE.get(str(n), {}).get("sheds", []):
        pad_m = np.zeros(land_p.shape, np.uint8)
        (cx, cy), (length, width) = shed["c"], shed["size"]
        box = cv2.boxPoints(((cx + P, cy + P), (length + 8, width + 8), float(shed.get("angle", 0))))
        cv2.fillPoly(pad_m, [np.round(box).astype(np.int32)], 1)
        inside = (pad_m > 0) & land_poly
        if inside.any():
            height[inside] = float(np.median(height[inside]))
    height = np.where(land_poly, np.maximum(height, 0.6), 0.0).astype(np.float32)

    land_col = grade_land(colour, dist_land)
    # Sand along the shore where the land is low (not under a cliff).
    sand = (dist_land <= SAND_WIDTH) & land_poly & (height < hmax * 0.4)
    k = np.clip(1.0 - (dist_land - 1.0) / SAND_WIDTH, 0, 1)[..., None] * sand[..., None]
    land_col = land_col * (1 - k * 0.85) + SAND * k * 0.85

    # --- Trees, where the original has its dark green or autumn clumps ---
    # A tree is a clump darker than the ground round it, olive to green and more saturated than the
    # grey-green rock; an autumn tree an orange or yellow clump much more saturated than the brown.
    sm12 = cv2.GaussianBlur(med_p, (0, 0), 1.2)
    hsv = cv2.cvtColor(sm12.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    lum12 = cv2.cvtColor(sm12.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    dark = cv2.GaussianBlur(lum12, (0, 0), 7) - lum12
    tint12 = sm12[..., 0] - np.maximum(sm12[..., 1], sm12[..., 2])
    green = (hh >= 24) & (hh <= 48) & (ss > 66) & (dark > 3) & (tint12 < -6)
    autumn = (hh >= 10) & (hh <= 40) & (ss > 150) & (vv > 105)
    trees_m = (green | autumn) & (cv2.erode(land_poly.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    trees_m &= manmade_mask(n, land_p.shape, P, sheds=True, grow=8.0) == 0
    dens = cv2.GaussianBlur(trees_m.astype(np.float32), (0, 0), 2.5)
    region = dens > float(tune.get("tree_cut", 0.38))
    pts = poisson(lambda p: TREE_STEP, region, rng, [], step=2.0)
    trees = []
    for x, y in pts:
        xi, yi = int(x), int(y)
        c = cv2.cvtColor(np.uint8([[sm12[yi, xi].clip(0, 255)]]), cv2.COLOR_BGR2RGB)[0, 0]
        kind = "autumn" if autumn[max(0, yi - 2):yi + 3, max(0, xi - 2):xi + 3].mean() > 0.3 else "green"
        size = 3.2 + 2.4 * min(1.0, dens[yi, xi]) + rng.uniform(-0.5, 0.6)
        trees.append([round(float(x) - P, 2), round(float(y) - P, 2), round(float(size), 2), kind, [int(v) for v in c]])

    # --- The mesh's points: the coast's corners, then the land and the sea filled round them ---
    coast_pts = [p for r in rings for p in r]
    land_pts = poisson(lambda p: LAND_STEP, land_poly & (dist_land > 2.5), rng, coast_pts, step=2.5)

    def sea_r(p):
        xi, yi = int(p[0]), int(p[1])
        near = min(1.0, dist_sea[yi, xi] / 60.0)
        return SEA_NEAR + (SEA_FAR - SEA_NEAR) * max(near, 0.0) * (0.35 + 0.65 * depth[yi, xi])

    sea_pts = poisson(sea_r, (~land_poly) & (dist_sea > 2.5), rng, coast_pts + land_pts, step=3.0)

    def unpad(seq):
        return [[round(float(p[0]) - P, 3), round(float(p[1]) - P, 3)] for p in seq]

    scene = {
        "picture": n,
        "pad": P,
        "up": UP,
        "rings": [unpad(r) for r in rings],
        "land_points": unpad(land_pts),
        "sea_points": unpad(sea_pts),
        "trees": trees,
        "height_max": hmax,
        "manmade": MANMADE.get(str(n), {}),
    }
    json.dump(scene, open(os.path.join(out_dir, "scene.json"), "w"))
    np.savez_compressed(os.path.join(out_dir, "maps.npz"),
                        height=height, land_colour=np.clip(land_col, 0, 255).astype(np.uint8),
                        sea_colour=np.clip(sea_col, 0, 255).astype(np.uint8), depth=depth.astype(np.float16),
                        coast=coast4)
    print("traced %02d: %d rings, %d land and %d sea points, %d trees" % (n, len(rings), len(land_pts), len(sea_pts), len(trees)))


if __name__ == "__main__":
    args = sys.argv[1:]
    numbers = range(1, 41) if args == ["all"] else [int(a) for a in args]
    for n in numbers:
        main(n)
