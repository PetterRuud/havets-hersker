"""The view on the fleet and port cards of "Grafikk: ny" after the original's PPANS, PHARBS and PFORTS (issue 13): the
open sea, the coast and the bay before a port, 526 x 105 of the original's pixels, the town on the hill in its seven sizes
and the seven forts in their six states.

    Blender -b -P tools/blender/coast_view.py -- mock OUT.png [town=7] [fort=5] [hurt=0]     everything in one picture
    Blender -b -P tools/blender/coast_view.py -- coast OUT_DIR      coast_a.png, coast_b.png: the land and the sea in fair
                                                                    weather and storm, nothing where the sky is; land.png:
                                                                    where it is land; sky_a.png, sky_b.png, sky_c.png
    Blender -b -P tools/blender/coast_view.py -- towns OUT_DIR [1 ... 7]      town_0.png (the hill alone) and town_1.png ..
    Blender -b -P tools/blender/coast_view.py -- forts OUT_DIR [1 ... 7]      fort_0.png (the shore alone) and fort_1_0.png ..,
                                                                    with the outline of each beside it (_mask.png)

tools/comfyui/map_markers/make_view.py runs it and cuts the game's sheets. Places are the panorama's own; the land, the light
and the forts are harbor_view.py's, with this coast's numbers put in its terms. COAST_SAMPLES gives a quick look.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harbor_view as H  # noqa: E402

M, O, Q, S, TB = H.M, H.O, H.Q, H.S, H.TB
WIDE, TALL = 526, 105       # the panorama
SCALE = 4                   # the renders' pixels to one of the original's
SIDE = 320 - WIDE / 2       # harbor_view's middle column is 320: the panorama's x lies SIDE further right in its terms
BAY = {k: getattr(H, k) for k in ("HIGH", "HORIZON", "COAST", "LAND", "SHORE", "top")}      # the harbor's own

H.HIGH, H.HORIZON = 15.0, 24.0
# The waterline, traced on PPANS.
COAST = [(-4000, 24.02), (178, 24.03), (200, 24.3), (236, 25.2), (249, 27.4), (262, 29), (280, 30), (326, 30.6), (337, 32.6), (347, 36.5), (355, 41), (363, 45.6), (369, 47.6), (382, 48.8), (396, 50.6),
         (420, 51.8), (446, 52.6), (460, 53.6), (464, 55.6), (461, 58.4), (458.5, 61), (464, 64.6), (476, 66.8), (492, 68), (510, 68.8), (526, 69.2), (560, 70.5), (640, 74), (900, 86)]
H.COAST = [(x + SIDE, y) for x, y in COAST]
# The land's height by the column and how far off: the wooded line far out, the knoll left of the town, the bare hills
# behind it, the sandy point on the right.
LAND = {
    176: [(1500, 1), (2600, 2)],
    262: [(1850, 1), (2050, 6), (2600, 10)],
    282: [(1540, 1), (1620, 12), (1720, 24), (1900, 27), (2600, 20)],
    326: [(1440, 1), (1540, 13), (1660, 25), (1850, 29), (2600, 20)],
    340: [(1050, 1), (1200, 8), (1330, 15), (1500, 25), (1700, 28), (2600, 20)],
    349: [(740, 1), (820, 5), (960, 12), (1100, 21), (1250, 28), (1500, 30), (2600, 20)],
    356: [(560, 1), (660, 5), (760, 14), (860, 25), (960, 33), (1100, 34), (1500, 30)],
    364: [(430, 1), (520, 3), (640, 11), (760, 24), (860, 34), (1000, 37), (1500, 30)],
    385: [(385, 1), (480, 2.2), (560, 5), (660, 15), (760, 27), (840, 34), (960, 37.5), (1500, 38)],
    397: [(370, 1), (480, 2.4), (570, 6), (660, 14), (780, 27), (900, 41), (1000, 50.5), (1150, 50), (1700, 40)],
    408: [(360, 1), (480, 2.6), (570, 6), (660, 12), (800, 24), (920, 39), (1010, 47), (1150, 47), (1700, 40)],
    425: [(348, 1), (440, 2.6), (560, 7), (660, 11), (800, 20), (920, 31), (1020, 38), (1150, 38), (1700, 40)],
    445: [(340, 1), (430, 2.6), (540, 6.5), (660, 10), (800, 17), (920, 28), (1020, 34), (1150, 34), (1700, 38)],
    462: [(330, 1), (420, 2.4), (520, 5.5), (660, 8), (800, 12), (920, 19), (1020, 25), (1150, 26), (1700, 32)],
    480: [(215, 1), (300, 1.8), (400, 2.6), (500, 4.6), (640, 7), (800, 11), (920, 19), (1020, 26), (1150, 28), (1700, 34)],
    492: [(210, 1), (300, 2.0), (400, 2.8), (500, 5), (640, 8), (800, 14), (920, 25), (1020, 33.5), (1150, 34), (1700, 38)],
    516: [(205, 1), (300, 2.2), (400, 3.2), (500, 6.5), (640, 11), (800, 18), (920, 28), (1020, 34), (1150, 34), (1700, 40)],
    560: [(200, 1), (300, 2.6), (400, 4), (500, 9), (640, 16), (800, 26), (1020, 40), (1700, 50)],
    900: [(150, 1), (300, 3), (400, 6), (500, 14), (640, 26), (800, 36), (1020, 50), (1700, 60)],
}
H.LAND = {x + SIDE: v for x, v in LAND.items()}
H.SHORE = H.shoreline()
# The bare hills out on the horizon: the panorama's x, the row of their tops.
FAR_HILLS = [(174, 24.6), (180, 22), (186, 18.5), (191, 15.5), (194, 10.5), (197, 8.4), (200, 9), (204, 11), (212, 11.6), (219, 11.2), (225, 8), (231, 7), (238, 7), (241, 4.6), (246, 4.8), (251, 5.6), (254, 8.4),
             (258, 12), (268, 13), (280, 13), (288, 15), (300, 20), (330, 25)]
FAR = 3400.0
HAZE = {"a": (104, 132, 190), "b": (76, 80, 78)}
SEA = {"a": {"deep": (16, 62, 86), "body": (38, 104, 132), "crest": (112, 168, 190)}, "b": {"deep": (12, 17, 18), "body": (44, 48, 46), "crest": (146, 130, 106)}}


def away(x, d, z=0.0):
    return H.away(x + SIDE, d, z)


def samples(n):
    return int(os.environ.get("COAST_SAMPLES", n))


def eye():
    M.reset()
    M.W, M.H = 640, TALL
    cam = M.view((0, 0, H.HIGH), H.LENS, H.HORIZON / TALL)
    cam.data.clip_end = 9000
    cam.data.sensor_width *= WIDE / 640
    M.W = WIDE
    return cam


# --- The land ------------------------------------------------------------------------------------------

def height(X, Y):
    """harbor_view's, for hills that rise nearer the water."""
    d = H.inland(X, Y)
    h = np.minimum(H.lie(X, Y), np.maximum(d, 0) * 0.16 + np.maximum(d - 8, 0) * 2.4 + 0.25)
    rough = np.clip(d / 40, 0, 1) * np.clip(Y / 420, 0.3, 1.3)
    folds = M.rumple(X + 0.5 * Y, Y - 0.3 * X, 60, 3) * 2.2 + M.rumple(X, Y, 15, 4) * 1.3 + M.rumple(X, Y, 3.6, 6) * 0.25
    return np.where(d > 0, h + rough * folds, d * 0.09)


H.height = height


def bare_hills(X, Y):
    """FAR_HILLS' line, falling away towards us to the water."""
    x = H.column(X, Y) - SIDE
    top = H.HIGH + (H.HORIZON - np.interp(x, *zip(*FAR_HILLS))) * FAR / H.F
    share = np.clip((Y - 2550) / (FAR - 2550), 0, 1.25)
    folds = M.rumple(X, Y * 0.35, 120, 9) + 0.5 * M.rumple(X, Y * 0.3, 42, 10)
    return top * share ** 0.8 * (1 + 0.2 * folds * np.clip((0.99 - share) * 6, 0, 1)) - 3 + 5 * M.rumple(X, Y, 40, 11) * np.clip(share, 0, 0.6)


def grounds():
    sand = Q.land((84, 62, 38), (168, 134, 88), (202, 166, 112), 0.12, 1.0, (0.6, 1.25, 1.0), "m_sand", 0.55, "beach")
    beach = lambda X, Y: np.clip(1.25 - np.abs(H.inland(X, Y) - 1.4) / (0.010 * Y + 0.5), 0, 1)  # noqa: E731
    M.terrain(20, 420, 190, 720, 1.2, H.height, sand, {"beach": beach})
    M.terrain(-160, 1150, 720, 2500, 5.0, H.height, sand, {"beach": beach})
    M.terrain(-560, 420, 2500, 3700, 9.0, bare_hills, Q.land((112, 82, 48), (190, 150, 92), (150, 128, 78), 0.02, 1.8, (0.6, 0.6, 3.0), "m_rock", 0.35))


def ground_under(x, row, near=190.0, far=1500.0):
    """The ground seen at the panorama's points: their place and how far off (0 where there is only sky or water)."""
    x, row = np.asarray(x, float), np.asarray(row, float)
    d = np.geomspace(near, far, 700)
    D = np.repeat(d[None], len(x), 0)
    X = (x[:, None] + SIDE - 320) / H.F * D
    Z = H.height(X, D)
    seen = H.HORIZON + (H.HIGH - Z) * H.F / D <= row[:, None]
    seen &= Z > 0.4
    first = np.argmax(seen, 1)
    k = np.arange(len(x))
    return X[k, first], D[k, first], np.where(seen.any(1), Z[k, first], -1.0)


# --- The woods -----------------------------------------------------------------------------------------

POOL = []


def crest(x, near, far):
    """The row of the ground's highest line between two distances."""
    d = np.linspace(near, far, 160)
    D = np.repeat(d[None], len(x), 0)
    return (H.HORIZON + (H.HIGH - H.height((x[:, None] + SIDE - 320) / H.F * D, D)) * H.F / D).min(1)


def plant(seed, count, x0, x1, top, foot, size, keep=1.0, slim=0.72):
    """Spruces whose feet are seen between the rows top and foot (each a number or a line of (x, row)s; top may be the
    distances (near, far) between which the ground's own crest is it, and foot is then so far below), size of the
    picture's pixels high."""
    rng = np.random.default_rng(seed)
    row_of = lambda line, x: np.interp(x, *zip(*line)) if isinstance(line, list) else np.full(len(x), float(line))  # noqa: E731
    x = rng.uniform(x0, x1, count)
    a = crest(x, *top) + 0.15 if isinstance(top, tuple) else row_of(top, x)
    b = row_of(foot, x) + (a if isinstance(top, tuple) else 0)
    row = a + (b - a) * rng.random(count)
    r, high, turn, which = rng.random(count), size * rng.uniform(0.62, 1.22, count), rng.uniform(0, 6.3, count), rng.integers(0, 1000, count)
    w = rng.uniform(slim * 0.85, slim * 1.15, (count, 2))
    X, D, Z = ground_under(x, row, far=2400.0)
    share = keep(x, row) if callable(keep) else keep
    for i in np.nonzero((r < share) & (Z > 0.8))[0]:
        h = high[i] * D[i] / H.F
        M.again(POOL[which[i] % len(POOL)], (X[i], D[i], Z[i] - 0.03 * h), turn[i], (h * w[i, 0], h * w[i, 1], h))


BELT_TOP = [(390, 26), (400, 27), (412, 30), (424, 34), (436, 33.5), (455, 34), (466, 38), (480, 41), (492, 40.5), (505, 38), (526, 37)]
BELT_FOOT = [(390, 28), (400, 31), (412, 34), (424, 38), (436, 40), (455, 42), (466, 46), (480, 48), (492, 47.5), (505, 48), (526, 51)]


def woods(town=0):
    POOL[:] = M.tree_pool((("spruce", (0.49, 0.72, 0.24, 0.13, (0.84, 0.94, 0.6))),))
    # The line far out and the slope under it.
    plant(1, 1500, 281, 356, (1100, 2100), 3.2, 5.2)
    plant(2, 150, 284, 356, [(284, 20), (356, 22)], [(284, 27), (330, 28), (345, 32), (356, 34)], 4.2, 0.75)
    # The knoll left of the town, thick on its top, thin down its side.
    plant(3, 1500, 352, 396, (700, 1000), [(352, 6), (362, 5.5), (388, 5.5), (396, 9)], 6.2)
    plant(4, 170, 350, 396, 14, [(350, 28), (396, 27)], 5.6)
    plant(5, 14, 362, 382, [(362, 35), (382, 42)], [(362, 38), (382, 44)], 3.4)
    # The dark belt below the hills, and a few before it.
    plant(6, 2600, 392, 527, BELT_TOP, BELT_FOOT, 7.4, 0.95)
    plant(7, 60, 425, 527, [(425, 38), (527, 48)], [(425, 43), (466, 48), (527, 54)], 4.4)
    # The wood that comes in on the right, and the scrub on the point.
    plant(8, 200, 514, 527, [(514, 30), (527, 18)], [(514, 36), (527, 38)], 9.0)
    if town:
        # Trees among the houses, and thicker below them.
        plant(10, 420, 393, TOWNS[town][0] + 4, UPPER, LOWER, 5.0, 0.8)
    if 0 < town < 5:
        # The smaller towns have the wood on the hill on the right still.
        plant(11, 900, 470, 519, [(470, 22), (482, 16.5), (519, 16)], BELT_TOP, 6.0, (0.95, 0.95, 0.9, 0.45)[town - 1])
    plant(9, 130, 508, 527, [(508, 54), (527, 50)], [(508, 60), (527, 66)], 2.4, lambda x, row: np.interp(x, [508, 527], [0.1, 0.95]), 1.7)


# --- The town ------------------------------------------------------------------------------------------

# Its houses are seen between these rows, from the hill's top down to the belt: (x, row)s.
UPPER = [(393, 9), (400, 9.5), (408, 11.5), (418, 14.5), (430, 17), (445, 20.5), (458, 23.5), (470, 26.5), (490, 29), (512, 28)]
LOWER = [(393, 21), (402, 25), (415, 28), (430, 30.5), (455, 33), (470, 35), (490, 36.5), (512, 35)]
# By its size: how far right it reaches, how thickly it is built, how far down the hill it comes (0 to 1). PHARBS' first
# town is drawn larger than its second; they change places here, so that a town that grows does not shrink.
TOWNS = {1: (444, 0.5, 0.75), 2: (458, 0.62, 0.85), 3: (476, 0.68, 0.9), 4: (494, 0.76, 1.0), 5: (503, 0.84, 1.0), 6: (507, 0.88, 1.0), 7: (513, 0.95, 1.0)}
# The largest two stand on the hill on the right too.
BACK = {6: [(474, 18), (480, 16.5), (505, 17)], 7: [(452, 19), (462, 20), (474, 17), (505, 16.5), (512, 18)]}
BACK_FOOT = {6: [(474, 22), (505, 23)], 7: [(452, 24), (474, 28), (512, 29)]}


def houses(rnd):
    white = [(138, 124, 104), (112, 98, 80), (90, 74, 58), (72, 58, 46), (156, 144, 124)]
    red = [(104, 24, 26), (88, 20, 22), (118, 28, 28), (96, 28, 24)]
    return [M.built(TB.house(rnd, storeys=rnd.choice((1, 2, 2)), pitch=math.radians(rnd.uniform(48, 60)), roof=rnd.choice(red), wall=rnd.choice(white), timbered=rnd.random() < 0.6, l=rnd.uniform(1.0, 1.5)))
            for _ in range(16)]


def town(size):
    """The houses in rows up the hill; the trees that stand in their way are taken off by clear()."""
    rnd = random.Random(40)
    pool = houses(rnd)
    reach, thick, low = TOWNS[size]
    spots = []

    def rows(upper, lower, x0, x1, thick, step, seed):
        """Every size draws the same spots and shares, so a larger town has the smaller one's houses."""
        own = random.Random(seed)
        for k in range(40):
            share, x = k / 39, x0 + own.uniform(0, 4)
            while x < 516:
                a, b = np.interp(x, *zip(*upper)), np.interp(x, *zip(*lower))
                row, much = a + (b - a) * share + own.uniform(-0.5, 0.5), own.random()
                every = max(1, round(39 * step / max(b - a, 1e-3)))
                if k % every == 0 and x < x1 - own.uniform(0, 5) and much < thick:
                    spots.append((x, row, own.random()))
                x += 4.9 * own.uniform(0.85, 1.35)
    rows(UPPER, [(x, a + (b - a) * low) for (x, b), a in zip(LOWER, np.interp([x for x, _ in LOWER], *zip(*UPPER)))], 393, reach, thick, 2.1, 7)
    if size in BACK:
        rows(BACK[size], BACK_FOOT[size], BACK[size][0][0], BACK[size][-1][0], 0.85, 2.1, 8)
    X, D, Z = ground_under([s[0] for s in spots], [s[1] for s in spots])
    out = []
    for i, (x, row, r) in enumerate(spots):
        if Z[i] > 0.8:
            own = random.Random(int(r * 1e9))
            scale = 4.0 * D[i] / H.F * own.uniform(0.86, 1.2)
            out.append(M.again(pool[own.randrange(len(pool))], (X[i], D[i], Z[i] - 0.12 * scale), own.choice((0, 0, math.pi / 2, 0.5, -0.4)) + own.uniform(-0.25, 0.25), scale))
    if size > 4:
        m = TB.tower(random.Random(4))
        m.c = [(92, 44, 34) if c[1] > c[0] else c for c in m.c]
        x, d, z = (float(v[0]) for v in ground_under([437], [24]))
        out.append(M.again(M.built(m, "church"), (x, d, z - 1), 0.3, 4.6 * d / H.F))
    for o in pool:
        bpy.data.objects.remove(o)
    return out


def clear(houses_):
    """No tree stands in a house or right before one."""
    at = np.array([(o.location.x, o.location.y, o.scale.x) for o in houses_])
    for o in list(bpy.data.objects):
        if o.name.startswith("spruce") and o.users_collection:
            dx, dy = np.abs(at[:, 0] - o.location.x), at[:, 1] - o.location.y
            if ((dx < at[:, 2] * 0.62) & (dy > -at[:, 2] * 0.7) & (dy < at[:, 2] * 2.2)).any():
                bpy.data.objects.remove(o)


# --- The fort ------------------------------------------------------------------------------------------

# Where the middle of its front stands, as PFORTS' do in their cells at (368, 15): the row, and x by size.
FORT_ROW, FORT_X = 41.0, (395.0,) + (388.5,) * 6
SMALL = 0.455                       # PFORTS' 46 to HFORT's 101
# PFORTS stand higher for their width than HFORT, their back towers little over the front's: harbor_view's heights here.
STRETCH = 1.2
TOWERS, WOOD_TOWERS = {"a": 16.4, "b": 16.0, "e": 15.8, "c": 16.4, "d": 16.6, "f": 17.6}, {1: (14.0,), 2: (15.4, 13.6)}
# A stone tower that has lost its crown is this much higher, a burnt one of logs as harbor_view's: what is left of them
# then reaches as high as PFORTS' at each stage. Fort 7's crowns stay on longer than in the harbor.
BROKEN = 1.13
CROWNED = {1: "abcdef", 2: "abdf", 3: "b"}


def fort(size, hurt=0):
    """harbor_view's fort, brought over from the harbor: turned to be seen from the same side, as large as PFORTS', and
    leant towards us as much as it is seen from higher up there."""
    here = {k: getattr(H, k) for k in (*BAY, "STONE_TOWERS", "WOOD_TOWERS", "CROWNED", "hall", "stone_wall")}
    hall, wall = H.hall, H.stone_wall
    old = set(bpy.data.objects)
    try:
        for k, v in BAY.items():
            setattr(H, k, v)
        foot = H.under(235, 229, 2.6)
        H.top = lambda p: 2.6
        whole = lambda n, name: not hurt or (n == 7 and name in CROWNED.get(hurt, ""))  # noqa: E731
        H.STONE_TOWERS = {n: tuple((name, r, TOWERS[name] * (1 if whole(n, name) else BROKEN)) for name, r, _ in v) for n, v in H.STONE_TOWERS.items()}
        H.WOOD_TOWERS, H.CROWNED = WOOD_TOWERS if hurt < 2 else H.WOOD_TOWERS, CROWNED
        # The side away from the sun is all but black in PFORTS.
        dim = Q.stone((96, 95, 104), (1.5, 0.7), 0.05, "m_fort_side", 1.2)
        dim = H.sooty(dim, hurt - 1) if hurt > 1 else dim
        H.stone_wall = lambda p, q, z, h, stuff, hurt_, seed: wall(p, q, z, h, dim if seed % 10 == 1 else stuff, hurt_, seed)
        H.hall = lambda p, turn, long, roof, seed=3, squat=1.0: hall(p, turn, long * 0.94, tuple(int(c * 0.72) for c in roof), seed, squat * 0.86)
        H.fort(size, hurt)
    finally:
        for k, v in here.items():
            setattr(H, k, v)
    x, d, z = (float(v[0]) for v in ground_under([FORT_X[size - 1]], [FORT_ROW], 380.0))
    scale = SMALL * d / foot.y
    lean = math.atan((BAY["HIGH"] - 2.6) / foot.y) - math.atan((H.HIGH - z) / d)
    turn = math.atan2(foot.x, foot.y) - math.atan2(x, d)
    bpy.context.view_layer.update()
    m = Matrix.Translation((x, d, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(lean, 4, Vector((foot.y, -foot.x, 0)).normalized()) @ Matrix.Diagonal((scale, scale, scale * STRETCH, 1)) @ Matrix.Translation(-Vector((foot.x, foot.y, 1.6)))
    new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        o.matrix_world = m @ o.matrix_world
    return new


# --- The air and the water -----------------------------------------------------------------------------

def veils():
    """The fair sky: long level veils over blue, thickest low on the left, a few torn ones high on the right."""
    n, x, y, done = H.sky_of("veils", S.lin(112, 156, 186), S.lin(40, 92, 146), 0.95)
    u, v = n.math("DIVIDE", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", x, 0.5), 640.0), WIDE / 2), 100.0), n.math("DIVIDE", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), float(TALL)), 100.0)
    lean = n.math("SUBTRACT", v, n.math("MULTIPLY", u, 0.012))
    at = lambda a, b, q: n.node("CombineXYZ", n.math("MULTIPLY", u, a), n.math("MULTIPLY", lean, b), q).outputs[0]  # noqa: E731
    warp = n.math("SUBTRACT", n.noise(at(1.6, 7.0, 4.0), 1.0, 4, 0.55), 0.5)
    bent = lambda a, b, w, q: n.node("CombineXYZ", n.math("MULTIPLY", u, a), n.math("ADD", n.math("MULTIPLY", lean, b), n.math("MULTIPLY", warp, w)), q).outputs[0]  # noqa: E731
    broad, torn = n.noise(bent(0.9, 17.0, 1.0, 1.7), 1.0, 4, 0.55), n.noise(bent(3.2, 74.0, 4.0, 8.0), 1.0, 6, 0.66)
    c = n.mix(n.span(v, 0.0, 0.22, 0.0, 1.0), S.lin(30, 84, 176), S.lin(98, 122, 208))
    thick = n.math("ADD", n.math("MULTIPLY", broad, 0.6), n.math("MULTIPLY", torn, 0.5))
    # Where the original's lie: a pale bank low over the open sea, streaks high over the town.
    bank = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("ABSOLUTE", n.math("SUBTRACT", v, 0.175)), 2.0), -520.0)), n.span(u, 0.9, 2.0, 0.17, 0.0))
    high = n.math("MULTIPLY", n.span(u, 3.9, 4.7, 0.0, 0.05), n.span(v, 0.0, 0.16, 1.0, 0.3))
    thick = n.math("ADD", thick, n.math("ADD", bank, high))
    c = n.mix(n.span(thick, 0.54, 0.74, 0.0, 0.9), c, S.lin(176, 192, 238))
    done(n.mix(n.span(thick, 0.72, 0.9, 0.0, 0.8), c, S.lin(214, 224, 248)))


# The calm's small clouds: the middle, how wide and high, how thick; the original's over the sea, ours over the land.
PUFFS = [(34, 14.5, 13, 3.4, 1.0), (93, 15.5, 19, 3.6, 0.95), (94, 6.0, 12, 1.8, 0.7), (92, 1.0, 9, 1.4, 0.7), (150, 11.5, 24, 4.4, 1.0), (163, 8.5, 14, 2.6, 0.7), (227, 0.8, 11, 1.2, 0.5), (318, 6.5, 18, 2.4, 0.5),
         (428, 5.5, 14, 2.0, 0.45), (486, 7.0, 20, 3.0, 0.6)]


def still():
    """The calm sky: open blue, small level clouds."""
    n, x, y, done = H.sky_of("still", S.lin(112, 156, 186), S.lin(40, 92, 146), 0.95)
    px, py = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", x, 0.5), 640.0), WIDE / 2), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), float(TALL))
    place = n.node("CombineXYZ", n.math("DIVIDE", px, 30.0), n.math("DIVIDE", py, 9.0), 3.0).outputs[0]
    qx = n.math("ADD", px, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(place, 2.0, 6, 0.62), 0.5), 40.0))
    qy = n.math("ADD", py, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(place, 1.7, 6, 0.62, (1.0, 1.0, -1.0)), 0.5), 9.0))
    thick = 0.0
    for u, v, wide, high, much in PUFFS:
        a, b = n.math("DIVIDE", n.math("SUBTRACT", qx, float(u)), float(wide)), n.math("DIVIDE", n.math("SUBTRACT", qy, float(v)), float(high))
        thick = n.math("ADD", thick, n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b)), -1.5)), much))
    v = n.math("MULTIPLY", thick, n.span(n.noise(place, 4.0, 6, 0.66), 0.34, 0.66, 0.35, 1.4))
    c = n.mix(n.span(py, 0.0, 24.0, 0.0, 1.0), S.lin(52, 104, 164), S.lin(88, 114, 204))
    c = n.mix(n.span(v, 0.15, 0.6, 0.0, 0.75), c, S.lin(140, 164, 226))
    done(n.mix(n.span(v, 0.45, 0.95, 0.0, 0.9), c, S.lin(220, 230, 250)))


def gale():
    """The storm's: dark and rust-grey banks drawn out level, a paler break here and there."""
    n, x, y, done = H.sky_of("gale", S.lin(96, 94, 96), None, 0.6)
    u, v = n.math("DIVIDE", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", x, 0.5), 640.0), WIDE / 2), 100.0), n.math("DIVIDE", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), float(TALL)), 100.0)
    at = lambda a, b, q: n.node("CombineXYZ", n.math("MULTIPLY", u, a), n.math("MULTIPLY", v, b), q).outputs[0]  # noqa: E731
    pull = n.math("MULTIPLY", n.math("SUBTRACT", n.noise(at(2.0, 6.0, 2.0), 1.0, 4, 0.6), 0.5), 1.5)
    place = n.node("CombineXYZ", n.math("ADD", n.math("MULTIPLY", u, 1.5), pull), n.math("ADD", n.math("MULTIPLY", v, 13.0), pull), 5.0).outputs[0]
    clumps, wisps = n.noise(place, 1.0, 7, 0.6), n.noise(place, 3.6, 5, 0.68, (0.6, 1.4, 1.0))
    s = n.math("ADD", n.math("MULTIPLY", clumps, 0.75), n.math("MULTIPLY", wisps, 0.25))
    c = n.mix(n.span(s, 0.36, 0.5, 0.0, 1.0), S.lin(34, 34, 38), S.lin(84, 78, 74))
    c = n.mix(n.span(s, 0.5, 0.66, 0.0, 1.0), c, S.lin(150, 146, 150))
    done(n.mix(n.span(v, 0.14, 0.24, 0.0, 0.45), c, S.lin(78, 73, 70)))


SKIES = {"a": veils, "b": gale, "c": still}


def light(weather):
    SKIES[weather]()
    if weather == "b":
        M.sun(222, 44, 2.7, (236, 230, 232), 5)
    else:
        M.sun(222, 38, 3.7, (255, 236, 208))


def water(cam, weather):
    shoal = lambda X, Y: np.clip(1.1 + H.inland(X, Y) / np.maximum(0.028 * Y * (1 + 0.6 * M.rumple(X, Y, 50, 12)), 3), 0, 1) * 0.7  # noqa: E731
    rough = weather == "b"
    tiles = [O.Tile(58.0, 5.5, 74, 0.1, 1), O.Tile(23.0, 2.0, 104, 0.05, 2)] if rough else [O.Tile(58.0, 4.2, 74, 0.075, 1), O.Tile(23.0, 1.6, 104, 0.036, 2)]
    return O.sea(cam, (), haze=HAZE[weather], haze_from=14, haze_reach=130, haze_most=0.35, foot=11, wide=1.1, rows=1000, cols=2600, tiles=tiles, rough=0.24, ripple=0.6, caps=0.6 if rough else 0.0,
                 shoal=(shoal, (104, 90, 66) if not rough else (62, 56, 48)), **SEA[weather])


def air(weather="a"):
    for m in bpy.data.materials:
        if m.name in ("m_building", "m_sand", "m_rock") or m.name.startswith("tree"):
            Q.hazed(m, HAZE[weather], 700, 9000 if m.name != "m_rock" else 24000, 0.7)


# --- The renders ---------------------------------------------------------------------------------------

def shoot(path, n, box=None):
    """The picture, or a box (x0, y0, x1, y1) of it."""
    sc = bpy.context.scene
    r = sc.render
    r.use_persistent_data = True
    r.use_border = r.use_crop_to_border = box is not None
    if box:
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = box[0] / WIDE, box[2] / WIDE, 1 - box[3] / TALL, 1 - box[1] / TALL
    M.render(path, n, SCALE)


def mock(out, town_=7, fort_=5, hurt=0, weather="a"):
    cam = eye()
    light(weather)
    grounds()
    woods(town_)
    if town_:
        clear(town(town_))
    if fort_:
        fort(fort_, hurt)
    water(cam, weather)
    air(weather)
    shoot(out, samples(96))


def coast(out):
    for weather in "ab":
        cam = eye()
        light(weather)
        grounds()
        woods()
        sea = water(cam, weather)
        air(weather)
        sc = bpy.context.scene
        sc.render.film_transparent = True
        shoot(os.path.join(out, "coast_%s.png" % weather), samples(160))
        if weather == "a":
            sea.is_holdout, sc.cycles.use_denoising = True, False
            shoot(os.path.join(out, "land.png"), 32)
    for weather in SKIES:
        eye()
        SKIES[weather]()
        shoot(os.path.join(out, "sky_%s.png" % weather), 16)


TOWN_BOX, FORT_BOX = (351, 0, 526, 72), (352, 6, 430, 58)       # what is rendered of the panorama for them


def towns(out, sizes):
    for size in sizes:
        cam = eye()
        light("a")
        grounds()
        woods(size)
        if size:
            clear(town(size))
        water(cam, "a")
        air()
        bpy.context.scene.render.film_transparent = True
        bpy.context.scene.render.image_settings.color_depth = "16"
        shoot(os.path.join(out, "town_%d.png" % size), samples(160), TOWN_BOX)


def forts(out, sizes):
    cam = eye()
    light("a")
    grounds()
    woods()
    water(cam, "a")
    air()
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.render.image_settings.color_depth = "16"
    ground = [o for o in sc.objects if o.type == "MESH"]
    shoot(os.path.join(out, "fort_0.png"), samples(160), FORT_BOX)
    for size in sizes:
        for hurt in range(6):
            meshes = set(bpy.data.meshes)
            new = fort(size, hurt)
            shoot(os.path.join(out, "fort_%d_%d.png" % (size, hurt)), samples(160), FORT_BOX)
            for o in ground:
                o.is_holdout = True
            shoot(os.path.join(out, "fort_%d_%d_mask.png" % (size, hurt)), 48, FORT_BOX)
            for o in ground:
                o.is_holdout = False
            for o in new:
                bpy.data.objects.remove(o)
            for me in set(bpy.data.meshes) - meshes:
                bpy.data.meshes.remove(me)


if __name__ == "__main__":
    what, out_, *rest = sys.argv[sys.argv.index("--") + 1:]
    out_ = os.path.abspath(out_)
    if what == "mock":
        opts = dict(a.split("=") for a in rest)
        mock(out_, int(opts.get("town", 7)), int(opts.get("fort", 5)), int(opts.get("hurt", 0)), opts.get("weather", "a"))
    elif what == "coast":
        coast(out_)
    elif what == "towns":
        towns(out_, [int(a) for a in rest] or range(8))
    else:
        forts(out_, [int(a) for a in rest] or range(1, 8))
