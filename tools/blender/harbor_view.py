"""The harbor of "Grafikk: ny" after the original's HBACK1A to HBACK7C and what it draws over them (issue 13): the
bay with the town in its seven sizes, in fair weather, storm and calm, and the fort, the counting house, the piers,
the yard, the hulls for sale, the chosen fleet's ships and the fleets far out, each where the classic harbor draws it.

    Blender -b -P tools/blender/harbor_view.py -- mock OUT.png [stage=7] [weather=a]   everything in one picture
    Blender -b -P tools/blender/harbor_view.py -- land OUT_DIR [stages=1234567] [lights=ab]
    Blender -b -P tools/blender/harbor_view.py -- skies OUT_DIR
    Blender -b -P tools/blender/harbor_view.py -- parts OUT_DIR [name ...]

land renders the bay alone, 32:9 with nothing where the sky is, land7a.png and so on; skies the three skies to go
behind (sky_a.png, sky_b.png, sky_c.png). parts renders the things drawn over it (PARTS), three pictures of each: the
place without it, with it, and its outline. tools/comfyui/harbor_ny/make_harbor.py runs them all and makes the
game's files. HARBOR_SAMPLES gives a quick look. Places are the original picture's own, 640 x 480; the kit is
missions_scenes.py's, open_sea.py's and sail_ships.py's.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/missions_ny"))
import missions_scenes as M  # noqa: E402

O, Q, S, TB, V = M.O, M.Q, M.S, M.TB, M.V
HIGH, LENS, HORIZON = 28.0, 35.0, 165.0     # the camera over the water, its lens, the horizon's row
F = 640 * LENS / 36                         # pixels to the unit at one unit's distance
WIDE = 4096 / 1536                          # a wide window's picture to the game's (SideWings.SHARE on each side)

# The waterline, from the far left round the bay and the yard's spit to the right.
COAST = [(-900, 199), (-300, 198), (-60, 197), (0, 197), (55, 196), (108, 195), (123, 201), (156, 208), (160, 213), (147, 218), (150, 228), (134, 233), (173, 238), (233, 240), (300, 243), (366, 247),
         (393, 252), (427, 260), (456, 267), (450, 274), (433, 280), (407, 290), (389, 297), (390, 302), (407, 310), (450, 322), (500, 331), (550, 335), (600, 332), (640, 333), (720, 338), (900, 352), (1500, 390)]
# The land's height by the way it lies seen (the picture's column) and how far off it is.
LAND = {
    -400: [(500, 5), (600, 15), (700, 18), (1100, 22)],
    0: [(520, 5), (610, 15), (700, 18), (1100, 22)],
    120: [(480, 4), (580, 15), (700, 20), (1100, 22)],
    165: [(300, 3), (420, 14), (520, 20), (700, 22), (1100, 22)],
    200: [(235, 2), (270, 6), (340, 14), (440, 28), (560, 31), (1100, 26)],
    240: [(232, 2), (260, 5), (330, 18), (440, 43), (540, 44), (1100, 30)],
    283: [(228, 2), (255, 4), (330, 11), (400, 21), (490, 52), (580, 54), (1100, 40)],
    315: [(228, 2), (255, 4), (320, 7), (340, 12), (500, 55), (600, 57), (1100, 50)],
    400: [(220, 2), (245, 3), (290, 3.5), (310, 9), (500, 53), (650, 60), (1100, 60)],
    500: [(110, 1.2), (150, 3.4), (200, 4.2), (268, 3.6), (290, 9), (500, 54), (700, 78), (1200, 80)],
    640: [(108, 1.2), (150, 4), (215, 7), (285, 5.6), (305, 11), (500, 56), (800, 104), (1300, 118)],
    900: [(108, 1.2), (150, 4), (215, 8), (285, 7), (305, 12), (500, 58), (800, 110), (1300, 126)],
}
# The town's wall: the picture's column, how far off.
WALL = [(280, 412), (296, 366), (314, 322), (345, 304), (400, 290), (455, 278), (500, 270), (540, 274), (585, 284), (625, 290), (720, 296), (900, 300)]
# By the town's size: its right edge, how deep it is, the share of red roofs, its wall's height and stuff, how
# thickly it is built, how much of the woods still stands.
TOWN = {1: (470, 150, 0.0, 0, "", 0.4, 1.0), 2: (520, 160, 0.12, 0, "", 0.55, 1.0), 3: (490, 125, 0.5, 7.5, "stakes", 0.8, 1.0), 4: (585, 160, 0.5, 9, "stone", 0.86, 0.9),
        5: (660, 260, 0.6, 11, "stone", 0.88, 0.75), 6: (880, 420, 0.66, 13.5, "stone", 0.92, 0.5), 7: (1010, 560, 0.7, 16.5, "stone", 0.94, 0.3)}


def column(X, Y):
    return 320 + X / np.maximum(Y, 1.0) * F


def under(px, py, z=0.0):
    """The place at height z under the picture's point."""
    d = (HIGH - z) * F / (py - HORIZON)
    return Vector(((px - 320) / F * d, d, z))


def away(px, d, z=0.0):
    return Vector(((px - 320) / F * d, d, z))


def shoreline():
    """COAST on the ground, its corners rounded, with the land closed behind it."""
    p = np.array([under(x, y)[:2] for x, y in COAST])
    for _ in range(3):
        p = np.concatenate([p[:1], np.stack([p[:-1] * 0.75 + p[1:] * 0.25, p[:-1] * 0.25 + p[1:] * 0.75], 1).reshape(-1, 2), p[-1:]])
    return p


SHORE = shoreline()


def inland(X, Y):
    """How far in from the water, below 0 out on it."""
    shape = np.shape(X)
    P = np.stack([np.ravel(X), np.ravel(Y)], -1)
    a, b = SHORE[:-1], SHORE[1:]
    ab = b - a
    best = np.full(len(P), 1e18)
    odd = np.zeros(len(P), bool)
    for i in range(len(a)):
        ap = P - a[i]
        t = np.clip((ap @ ab[i]) / (ab[i] @ ab[i]), 0, 1)
        best = np.minimum(best, ((ap - t[:, None] * ab[i]) ** 2).sum(1))
        # A ray straight away from us crosses the shore: once is water, twice is land across a bay.
        cross = (a[i, 0] > P[:, 0]) != (b[i, 0] > P[:, 0])
        at = a[i, 1] + (P[:, 0] - a[i, 0]) * ab[i, 1] / (ab[i, 0] if ab[i, 0] else 1e-9)
        odd ^= cross & (at > P[:, 1])
    return (np.sqrt(best) * np.where(odd, -1, 1)).reshape(shape)


def lie(X, Y):
    """LAND between its columns."""
    u = column(X, Y)
    keys = sorted(LAND)
    rows = np.stack([np.interp(Y, *zip(*LAND[k])) for k in keys])
    i = np.clip(np.searchsorted(keys, u) - 1, 0, len(keys) - 2)
    k0, k1 = np.take(keys, i), np.take(keys, i + 1)
    t = np.clip((u - k0) / (k1 - k0), 0, 1)
    t = t * t * (3 - 2 * t)
    return np.take_along_axis(rows, i[None], 0)[0] * (1 - t) + np.take_along_axis(rows, i[None] + 1, 0)[0] * t


def height(X, Y):
    d = inland(X, Y)
    h = np.minimum(lie(X, Y), np.maximum(d, 0) * 0.16 + np.maximum(d - 70, 0) * 0.3 + 0.25)
    rough = np.clip(d / 40, 0, 1)
    folds = M.rumple(X + 0.5 * Y, Y - 0.3 * X, 46, 3) * 3.4 + M.rumple(X, Y, 13, 4) * 1.5 + M.rumple(X, Y, 3.2, 6) * 0.22
    return np.where(d > 0, h + rough * folds * np.clip(Y / 300, 0.35, 1.4), d * 0.09)


def top(p):
    return float(height(np.array([[p[0]]]), np.array([[p[1]]]))[0, 0])


def on_land(px, py):
    """The ground under the picture's point."""
    z = 1.5
    for _ in range(8):
        p = under(px, py, z)
        z = (z + top(p)) / 2
    return Vector((p.x, p.y, top(p)))


def grounds():
    sand = Q.land((86, 60, 36), (176, 136, 84), (206, 166, 108), 0.16, 1.0, (0.6, 1.25, 1.0), "m_sand", 0.55, "beach")
    beach = lambda X, Y: np.clip(1.25 - np.abs(inland(X, Y) - 1.2) / (0.012 * Y + 0.6), 0, 1)  # noqa: E731
    M.terrain(-480, 480, 62, 330, 1.0, height, sand, {"beach": beach})
    M.terrain(-1840, 1840, 330, 1300, 4.0, height, sand, {"beach": beach})
    # The bare mountain on the far left.
    peak = lambda X, Y: 22 + 118 * np.exp(-(((column(X, Y) - 2) / 34) ** 2)) + 62 * np.exp(-(((column(X, Y) - 72) / 24) ** 2)) + 16 * M.rumple(X, Y * 0.4, 190, 9) - np.where(Y < 1700, (1700 - Y) * 0.6, (Y - 1700) * 0.3)  # noqa: E731
    M.terrain(-1700, -480, 1360, 1950, 8, peak, Q.land((44, 40, 32), (150, 138, 110), (112, 104, 74), 0.03, 1.6, (0.6, 0.6, 6.0), "m_rock", 0.3))
    # Two lone posts behind the yard's place, there on the bare beach too.
    t = M.Timber()
    for u, v in ((520, 264), (543, 259)):
        p = on_land(u, v)
        t.pole((p.x, p.y, p.z - 0.4), (p.x, p.y, p.z + 4.4), 0.12)
    t.stand(Q.wood((70, 50, 36), "m_posts", "z", vary=0.45))


# --- The town ------------------------------------------------------------------------------------------

RED, GREY = [(104, 16, 22), (78, 12, 20), (124, 22, 26), (92, 18, 22)], [(104, 86, 64), (84, 70, 54), (116, 98, 74), (74, 62, 50)]
WHITE = [(214, 210, 200), (196, 190, 176), (204, 196, 178), (176, 166, 146)]


def houses(rnd):
    make = lambda roof, n: [M.built(TB.house(rnd, storeys=rnd.choice((1, 2, 2)), pitch=math.radians(rnd.uniform(48, 60)), roof=rnd.choice(roof), wall=rnd.choice(WHITE), timbered=rnd.random() < 0.5,  # noqa: E731
                                                     l=rnd.uniform(0.95, 1.4))) for _ in range(n)]
    return make(RED, 12), make(GREY, 12)


def wall_at(u):
    return float(np.interp(u, *zip(*WALL)))


def town(stage, rnd):
    right, deep, red, tall, stuff, thick, _ = TOWN[stage]
    reds, greys = houses(rnd)
    d = 0.0
    while d < deep:
        # The rows lie closer the farther up they are, as seen.
        u = 290 + rnd.uniform(0, 14)
        while u < right:
            D = wall_at(u) + (24 if tall else 36) + d + rnd.uniform(-3, 3)
            wide = 12.6 * F / D
            short = 200 if u < 440 else 420 if u < 560 else 900
            if rnd.random() < thick and d < short:
                p = away(u, D)
                size = 12.0 * rnd.uniform(0.85, 1.2) * (1.0 if d < 200 else 1.15)
                pool = reds if rnd.random() < red else greys
                turn = rnd.choice((0, 0, math.pi / 2, 0.5)) + rnd.uniform(-0.3, 0.3)
                M.again(pool[rnd.randrange(len(pool))], (p.x, p.y, top(p) - 0.8), turn, size)
            u += wide * rnd.uniform(0.95, 1.3) * (1.0 if thick > 0.7 else 1.35)
        d += 15.5 if thick > 0.7 else 22
    m = TB.tower(random.Random(4))
    m.c = [(88, 50, 38) if c[1] > c[0] else (142, 130, 108) if c[0] - c[2] > 40 else c for c in m.c]
    church = M.built(m, "church")
    p = away(362, wall_at(362) + (62 if tall else 84))
    M.again(church, (p.x, p.y, top(p) - 1), 0.3, 11.5)
    if stuff:
        ring(right, tall, stuff, rnd)


def ring(right, tall, stuff, rnd):
    line = [away(u, wall_at(u)) for u in np.arange(280, right + 1, 4)]
    if stuff == "stakes":
        t = M.Timber()
        end = away(right + 2, wall_at(right) + 40)
        line += [line[-1].lerp(end, k / 8) for k in range(1, 9)]
        for a, b in zip(line, line[1:]):
            n = max(1, int((b - a).length / 0.9))
            for k in range(n):
                p = a.lerp(b, k / n)
                z = top(p)
                t.pole((p.x, p.y, z - 2), (p.x + rnd.uniform(-0.1, 0.1), p.y, z + tall * rnd.uniform(0.88, 1.08)), 0.5)
        t.stand(Q.wood((52, 40, 30), "m_stakes", "z", vary=0.4))
        return
    grey = Q.stone((132, 118, 92), (2.5, 1.2), 0.1, "m_ring", 2.6)
    end = away(right + 6, wall_at(right) + 60)
    line += [line[-1].lerp(end, k / 6) for k in range(1, 7)]
    foot = [top(p) for p in line]
    crest = [z + tall * (0.72 + 0.28 * min(1, k / 20)) for k, z in enumerate(foot)]
    for _ in range(6):
        crest = [np.mean(crest[max(0, i - 1):i + 2]) for i in range(len(crest))]
    verts, side, faces, along = [], [], [], 0.0
    for i, p in enumerate(line):
        along += (p - line[i - 1]).length if i else 0
        q = line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]
        back = Vector((-q.y, q.x, 0)).normalized() * 3.0
        back = back if back.y > 0 else -back
        for at, z in ((p, foot[i] - 3), (p, crest[i]), (p + back, crest[i]), (p + back, foot[i] - 3)):
            verts.append((at.x, at.y, z))
            side.append((along, z, 0))
    for i in range(len(line) - 1):
        k = 4 * i
        faces += [(k + j, k + 4 + j, k + 5 + j, k + 1 + j) for j in range(3)]
    M.put(verts, faces, grey, "ring", points={"side": side})
    # Square towers along it, and the gate between two of them.
    for u in (314, 402, 500, 596, 700, 804, 912):
        if u < right - 20:
            p = away(u, wall_at(u) - 1.2)
            i = (u - 280) // 4
            z, h = foot[i] - 3, crest[i] - foot[i] + 5.6
            for a, b in (((-3.6, -2.4), (3.6, -2.4)), ((3.6, -2.4), (3.6, 4)), ((-3.6, 4), (-3.6, -2.4)), ((3.6, 4), (-3.6, 4))):
                M.straight_wall((p.x + a[0], p.y + a[1]), (p.x + b[0], p.y + b[1]), z, [(0, z + h), (1, z + h)], grey, 0.8, 1.1)
            M.box((p.x, p.y + 0.8, z + h - 1.2), (6.6, 6, 0.6), grey)


# --- The woods -----------------------------------------------------------------------------------------

def woods(stage):
    pool = M.tree_pool((("spruce", (0.49, 0.8, 0.27, 0.16, (0.8, 0.98, 0.6))),))
    right, _, _, tall, _, _, share = TOWN[stage]

    def spread(seed, count, u0, u1, d0, d1, size, keep=lambda u, d, r: True):
        """Each wood by its own seed, so it stands the same whatever the town's size."""
        rnd = random.Random(seed)
        for _ in range(count):
            u, d, r = rnd.uniform(u0, u1), math.sqrt(rnd.uniform(d0 ** 2, d1 ** 2)), rnd.random()
            high, w, l = size * rnd.uniform(0.65, 1.25), rnd.uniform(0.62, 0.85), rnd.uniform(0.62, 0.85)
            p, turn, tree = away(u, d), rnd.uniform(0, 6.3), pool[rnd.randrange(len(pool))]
            if keep(u, d, r) and inland(np.array([[p.x]]), np.array([[p.y]]))[0, 0] > 3:
                M.again(tree, (p.x, p.y, top(p) - 0.4), turn, (high * w, high * l, high))
    # The far shore's line, the hill left of the town, its slope.
    spread(1, 1750, -580, 215, 600, 760, 15)
    spread(2, 330, -580, 175, 500, 600, 11)
    spread(3, 330, 205, 284, 400, 560, 14, lambda u, d, r: d > 560 - (u - 205) * 2.0)
    spread(4, 110, 165, 290, 290, 430, 10)
    # Below the town: some, whatever its size.
    spread(5, 70, 288, 470, 252, 312, 8.5, lambda u, d, r: d < wall_at(u) - 14 and d > 246 + abs(u - 380) * 0.05)
    # The woods on the right, down to the yard's spit, and on the hill behind the smaller towns; far out to the
    # right they stand by the largest too.
    spread(6, 2100, 330, 1230, 205, 300, 8.5 if tall else 12, lambda u, d, r: r < (share if u < 640 else max(share, 0.55)) * min(1, (u - 300) / 170) * (1 if stage < 7 else min(1, max(0, (u - 660) / 160))) and
           d < wall_at(u) - ((26 if u < 520 else 12) if tall else -10) and d > 262 - (u - 330) * 0.24)
    spread(7, 2900, 470, 1230, 285, 620, 14, lambda u, d, r: r < max(share, 0.8) and d > wall_at(u) - 12 and u > right + 6 + (d - 280) * 0.05)
    if stage < 3:
        spread(8, 120, 286, 480, 300, 350, 11, lambda u, d, r: d < wall_at(u) + 22)


# --- What the game draws over the picture --------------------------------------------------------------

def ragged(hurt, seed, long, high):
    """The height left of a wall high units high along its way, by the original's five stages of damage."""
    rnd = random.Random(seed)
    share, deep = (0, 0.4, 0.55, 0.75, 0.95, 1.0)[hurt], (0, 0.16, 0.26, 0.42, 0.52, 0.56)[hurt]
    least = (0, 0, 0, 0.02, 0.1, 0.24)[hurt]
    n = max(4, int(long / 2.6))
    knots = [rnd.random() for _ in range(n + 1)]
    fine = [rnd.uniform(-1, 1) for _ in range(int(long / 0.42) + 3)]

    def left(d):
        v = np.interp(d / long * n, range(n + 1), knots)
        bite = max(0.0, (v - (1 - share)) / share)
        jag = np.interp(d / 0.42, range(len(fine)), fine) * 0.28 if bite > 0.03 else 0.0
        return high * (1 - least - deep * min(1, bite * 1.25)) + jag, bite > 0.03 or least > 0
    return left


def stone_wall(p, q, z, h, stuff, hurt, seed):
    """A wall with its walk jutting out at its head, whole or broken down."""
    out = Vector(((q - p).y, -(q - p).x, 0)).normalized() * 0.55
    long = (q - p).length
    if not hurt:
        M.straight_wall(p[:2], q[:2], z, [(0, z + h), (1, z + h)], stuff, 1.6, 0.72)
        M.straight_wall((p + out)[:2], (q + out)[:2], z + h - 2.6, [(0, z + h - 1.2), (1, z + h - 1.2)], stuff, 1.9)
        return
    left = ragged(hurt, seed, long, h)
    tops, whole, run, k = [], [], None, 0
    for d in np.arange(0, long + 0.01, 0.36):
        at, broken = left(d)
        tops.append((d / long, z + at + (0.58 if not broken and k % 4 < 2 else 0)))
        k += 1
        if not broken and run is None:
            run = d
        if (broken or d + 0.36 > long) and run is not None:
            whole.append((run, d))
            run = None
    M.straight_wall(p[:2], q[:2], z, tops, stuff, 1.6)
    way = (q - p).normalized()
    for d0, d1 in whole:
        if d1 - d0 > 1.2:
            M.straight_wall((p + out + way * d0)[:2], (p + out + way * d1)[:2], z + h - 2.6, [(0, z + h - 1.2), (1, z + h - 1.2)], stuff, 1.9)
    if hurt > 2:
        rnd = random.Random(seed + 7)
        for _ in range(int(long * (hurt - 1) * 0.7)):
            e = p.lerp(q, rnd.random()) + out * rnd.uniform(2.0, 6.5)
            s = rnd.uniform(0.35, 0.95)
            M.box((e.x, e.y, top(e) + s * 0.2), (s * 1.3, s, s * 0.8), Q.simple((150, 148, 150), 0.95, 0.05, "m_fallen", 0.5, 1.5), (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 3)))


def stump(p, r, z, h, stuff, hurt, seed):
    """A round tower broken off, hollow inside."""
    rnd = random.Random(seed)
    n = 40
    deep = (0, 1.4, 2.6, 4.0, 2.6, 2.0)[hurt]
    knots = [rnd.uniform(0, 1) for _ in range(7)]
    rim = [h - deep * np.interp(k / n * 7, range(8), knots + knots[:1]) - 0.35 * rnd.random() for k in range(n)]
    rim.append(rim[0])
    verts, side = [], []
    for ring in range(5):
        for k in range(n + 1):
            a = math.tau * k / n
            rad = (r * 1.06, r, r, r * 0.7, r * 0.7)[ring]
            up = (0, h * 0.4, rim[k], rim[k] - 0.1, 0)[ring]
            verts.append((p.x + rad * math.cos(a), p.y + rad * math.sin(a), z + up))
            side.append((a * r, up, 0))
    m = n + 1
    M.put(verts, [(j * m + k, j * m + k + 1, (j + 1) * m + k + 1, (j + 1) * m + k) for j in range(4) for k in range(n)], stuff, "tower", points={"side": side})


def gold_crown(p, r, z):
    """Fort 7's: a flaring crown of points."""
    n, verts, faces = 18, [], []
    for k in range(n):
        a = math.tau * k / n
        for rad, up in ((r * 1.03, 0), (r * 1.2, 1.4 if k % 2 else 2.7), (r * 1.06, 1.3 if k % 2 else 2.6), (r * 0.86, 0.1)):
            verts.append((p.x + rad * math.cos(a), p.y + rad * math.sin(a), z + up))
    for k in range(n):
        b, c = 4 * k, 4 * ((k + 1) % n)
        faces += [(b + j, c + j, c + j + 1, b + j + 1) for j in range(3)]
    faces.append(tuple(4 * k + 3 for k in range(n)))
    M.put(verts, faces, Q.simple((206, 160, 40), 0.42, 0.5, "m_gold", 0.35, 1.2), "crown")


def sooty(stuff, much):
    """The same stone after a fire."""
    name = "%s_soot%d" % (stuff.name, much)
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = stuff.copy()
    m.name = name
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.b = next(b for b in n.t.nodes if b.type == "BSDF_PRINCIPLED")
    paint = n.b.inputs["Base Color"].links[0].from_socket
    low = 1.0 - 0.21 * much
    n.put(n.b.inputs["Base Color"], n.times(paint, n.span(n.noise(n.where(), 0.24, 5, 0.66), 0.36, 0.56, 1.0, low)))
    return m


def hall(p, turn, size, roof, seed=3, squat=1.0):
    h = M.built(TB.house(random.Random(seed), w=1.0, l=1.25, storeys=2, roof=roof, wall=(150, 146, 140), timbered=False, chimney=False), "hall")
    h.location, h.rotation_euler, h.scale = p, (0, 0, turn), (size, size, size * squat)


def heap(p, r, high, colour, name, seed):
    """Rubble, sand or bricks tipped in a heap: lumps on a mound."""
    rnd = random.Random(seed)
    stuff = Q.simple(colour, 0.9, 0.05, name, 0.7, 3.0)
    for _ in range(46):
        a, d = rnd.uniform(0, 6.3), r * math.sqrt(rnd.random())
        s = rnd.uniform(0.35, 0.8) * r * 0.34
        z = top((p.x + d * math.cos(a), p.y + d * math.sin(a))) + high * (1 - d / r) ** 1.0
        M.box((p.x + d * math.cos(a), p.y + d * math.sin(a), z), (s * 1.5, s, s), stuff, (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)))


def stack(t, p, turn, long, rows, wide, r):
    """Timber laid up."""
    way, over = Vector((math.cos(turn), math.sin(turn), 0)), Vector((-math.sin(turn), math.cos(turn), 0))
    for row in range(rows):
        for k in range(wide):
            c = p + over * (k - (wide - 1) / 2) * r * 2.1 + Vector((0, 0, r + row * r * 1.9))
            t.pole(tuple(c - way * long / 2), tuple(c + way * long / 2), r)


def lattice(t, p, q, z, h, rnd, step=1.7, lift=2.1, off=1.5, r=0.13):
    """Scaffolding before a wall from p to q: standards and ledgers."""
    out = Vector(((q - p).y, -(q - p).x, 0)).normalized() * off
    n = max(1, int((q - p).length / step))
    for k in range(n + 1):
        e = p.lerp(q, k / n) + out
        t.pole((e.x, e.y, z - 0.5), (e.x, e.y, z + h + rnd.uniform(0.1, 1.0)), r)
        if k % 3 == 1:
            f = e + out * 1.3
            t.pole((f.x, f.y, z - 0.5), (e.x, e.y, z + h * 0.45), r * 0.8)
    y = z + lift * 0.6
    while y < z + h + 0.3:
        t.pole(tuple(p + out + Vector((0, 0, y - p.z))), tuple(q + out + Vector((0, 0, y - q.z))), r * 0.9)
        y += lift


def caged(t, p, r, z, h, rnd, lift=2.1):
    """Scaffolding round a tower."""
    k = r + 0.9
    corners = [Vector((p.x + sx * k, p.y + sy * k, 0)) for sx, sy in ((-1, -1), (0, -1.15), (1, -1), (1.15, 0), (1, 1), (-1, 1), (-1.15, 0))]
    for c in corners:
        t.pole((c.x, c.y, z - 0.5), (c.x, c.y, z + h + rnd.uniform(-0.2, 0.8)), 0.13)
    y = z + 1.2
    while y < z + h + 0.2:
        ring_ = [Vector((c.x, c.y, y)) for c in (corners[0], corners[2], corners[4], corners[5])]
        for a, b in zip(ring_, ring_[1:] + ring_[:1]):
            t.pole(tuple(a), tuple(b), 0.11)
        y += lift


def new_wood():
    return Q.wood((186, 146, 84), "m_new_wood", "z", vary=0.3)


def works(t, where):
    """What lies about a fort being built: stacked timber, white stone, earth and bricks."""
    for kind, px, py in where:
        p = on_land(px, py)
        if kind == "wood":
            stack(t, p, -0.5, 5.2, 4, 5, 0.3)
        elif kind == "stone":
            heap(p, 2.4, 2.6, (196, 196, 200), "m_white_heap", int(px))
        else:
            heap(p, 2.6, 1.8, (64, 42, 38), "m_dark_heap", int(px))
            heap(p + Vector((0.8, -0.4, 0)), 1.0, 1.9, (140, 44, 36), "m_brick_heap", int(px) + 1)


STONE_TOWERS = {  # the corner, the radius, the height
    3: (("a", 2.5, 19.0), ("b", 2.3, 18.5)), 4: (("a", 2.4, 19.0), ("e", 1.8, 20.0), ("b", 2.1, 18.5)),
    5: (("a", 2.4, 19.0), ("e", 1.8, 20.5), ("b", 2.0, 18.5), ("c", 2.1, 25.0)),
    6: (("a", 2.4, 19.5), ("e", 1.8, 21.0), ("b", 2.2, 19.0), ("c", 2.1, 25.0), ("d", 2.6, 27.5)),
    7: (("a", 2.4, 18.5), ("e", 1.8, 20.0), ("b", 2.3, 17.5), ("c", 2.2, 24.0), ("d", 2.6, 25.5), ("f", 2.4, 25.0))}


CROWNED = {1: "b", 2: "b", 3: "b"}  # fort 7's corners that still have their crowns at each stage of damage


def stone_fort(size, hurt=0, building=False):
    white = size == 7
    stuff = Q.stone((216, 214, 214), (1.7, 0.8), 0.07, "m_fort_white", 1.6) if white else Q.stone((168, 168, 176), (1.5, 0.7), 0.05, "m_fort", 1.2)
    if hurt > 1:
        stuff = sooty(stuff, hurt - 1)
    z = top(under(235, 226, 3)) - 1.7
    at = {"a": under(211, 229, 2.6), "b": under(249, 229, 2.6), "c": away(272, 282), "d": away(222 if size == 6 else 224, 279), "e": away(204.5, 252), "f": away(243, 282)}
    left_back = away(207, 276)
    if size < 5:
        at["c"] = away(275 if size == 3 else 272, 276)
    rnd = random.Random(size)
    for k, (p, q, h) in enumerate(((at["a"], at["b"], 8.2), (at["b"], at["c"], 9.0), (at["c"], left_back, 10.4), (left_back, at["a"], 9.0))):
        stone_wall(p, q, z, h, stuff, hurt, size * 10 + k)
    for k, (name, r, h) in enumerate(STONE_TOWERS[size]):
        p = at[name]
        share = (1, 0.93, 0.84, 0.74, 0.56, 0.43)[hurt] * (1 if not hurt else rnd.uniform(0.86, 1.08))
        if not hurt or (white and name in CROWNED.get(hurt, "")):
            if white:
                M.round_tower((p.x, p.y, z), r, h - 2.4, stuff, 0, crown=1.6)
                gold_crown(p, r, z + h - 2.4)
            else:
                M.round_tower((p.x, p.y, z), r, h, stuff, 8, crown=2.0)
        else:
            stump(p, r, z, h * share, stuff, hurt, size * 100 + k)
    if hurt < 4:
        a, b = at["a"], at["b"]
        squat = 1.0 - 0.12 * hurt
        red = (128, 30, 40) if white else (110, 48, 24)
        if size > 4:
            hall((a.x + 6.4, a.y + 13, z + 1.5), math.pi / 2, 9.5, red, squat=squat)
        else:
            hall((a.x + 6.0, a.y + 9, z + 0.4), math.pi / 2, 9.0, (52, 54, 58), 5, squat=squat * 0.86)
            p = away(266, 271) if size == 3 else away(256, 272)
            hall((p.x, p.y, z + (4.0 if size == 3 else 3.2)), math.pi / 2 if size == 3 else 1.1, 5.8, red, 4, squat=squat * (1.2 if size == 3 else 1.0))
        if white:
            p = away(252, 268)
            hall((p.x, p.y, z + 4.2), math.pi / 2, 6.2, red, 6, squat=squat)
    a, b, c = at["a"], at["b"], at["c"]
    dark, shade = Q.simple((22, 19, 19), 0.9, name="m_slit", vary=0.1), Q.simple((74, 72, 78) if not white else (118, 114, 114), 0.9, name="m_niche_w" if white else "m_niche", vary=0.6, scale=1.6)
    if hurt < 5:
        for k in range(6):
            p = a.lerp(b, 0.18 + 0.13 * k)
            M.box((p.x, p.y - 0.85, z + 5.4 - 0.25 * hurt), (0.4, 0.3, 1.3), dark)
    if hurt > 2:
        patch([(212, 226), (249, 226), (268, 214), (206, 215)], (58, 48, 40), "m_burnt_ground")
    for k in (0.3, 0.7) if hurt < 5 else ():
        p = a.lerp(b, k)
        n = 9
        rim = [(p.x - 1.9, p.y - 0.84, z)] + [(p.x + 1.9 * math.cos(math.pi * (1 - i / n)), p.y - 0.84, z + 2.4 + 1.5 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(p.x + 1.9, p.y - 0.84, z)]
        M.put(rim, [tuple(range(len(rim)))], shade, "niche")
    if building:
        t = M.Timber()
        lattice(t, a, b, z, 8.6, rnd)
        lattice(t, b, c, z, 9.4, rnd)
        lattice(t, left_back, a, z, 9.4, rnd)
        for name, r, h in STONE_TOWERS[size]:
            if name in "abe" or (size == 6 and name in "df") or name == "c":
                caged(t, at[name], r, z, h * (0.98 if name in "ab" else 0.94), rnd)
        for k in range(3):
            p = c + Vector((3.0 + 1.6 * k, -4 - 6 * k, 0))
            t.pole((p.x + 4.5, p.y - 2, z), (p.x - 1.5, p.y, z + 9.5 - k), 0.14)
        works(t, (("wood", 263, 232), ("earth", 275, 229)) + ((("stone", 214, 236), ("earth", 233, 237), ("stone", 248, 236)) if size == 4 else ()))
        t.stand(new_wood())


def stakes(t, p, q, h, hurt, seed, z):
    """A stockade of whole logs, railed, a hoarding with spikes jutting out at its head."""
    long = (q - p).length
    left = ragged(hurt, seed, long, h) if hurt else (lambda d: (h, False))
    out = Vector(((q - p).y, -(q - p).x, 0)).normalized()
    rnd = random.Random(seed)
    n = int(long / 0.78)
    for k in range(n + 1):
        d = min(long, k * 0.78)
        e, (high, broken) = p.lerp(q, d / long), left(d)
        burnt = high - (rnd.uniform(0.8, 2.6) if broken else 0)
        t.tube("wood", [(e.x, e.y, z - 1), (e.x, e.y, z + burnt)], 0.4, 7)
        if broken:
            t.tube("char", [(e.x, e.y, z + burnt), (e.x + rnd.uniform(-0.15, 0.15), e.y, z + high)], [0.4, 0.22], 7)
        else:
            f = e + out * 0.85
            t.tube("old", [(f.x, f.y, z + h - 2.3), (f.x, f.y, z + h - 0.2 + rnd.uniform(-0.1, 0.1)), (f.x, f.y, z + h + 0.7)], [0.36, 0.36, 0.05], 7)
            if k % 2 == 0:
                t.tube("old", [tuple(e + Vector((0, 0, z - e.z + h - 3.1))), (f.x, f.y, z + h - 2.0)], 0.16, 6)
    for share in (0.3, 0.58):
        for k in range(int(long / 1.6) + 1):
            d0, d1 = k * 1.6, min(long, k * 1.6 + 1.7)
            if min(left(d0)[0], left(d1)[0]) > h * share + 0.4 and d1 > d0:
                a, b = p.lerp(q, d0 / long) + out * 0.5, p.lerp(q, d1 / long) + out * 0.5
                t.tube("wood", [(a.x, a.y, z + h * share), (b.x, b.y, z + h * share)], 0.2, 6)


def log_tower(t, p, half, z, h, hurt, seed, turn=0.3):
    """A square tower of upright logs, railed, a wider platform with posts at its head."""
    rnd = random.Random(seed)
    share = (1, 0.96, 0.9, 0.78, 0.6, 0.5)[hurt]
    c, s = math.cos(turn), math.sin(turn)
    at = lambda x, y, up: (p.x + x * c - y * s, p.y + x * s + y * c, z + up)  # noqa: E731
    n = 5
    for face in range(4):
        for k in range(n):
            u = -half + 2 * half * k / n
            x, y = ((u, -half), (half, u), (-u, half), (-half, -u))[face]
            high = h * share - (rnd.uniform(0, 3.4) if hurt > 1 else 0)
            burnt = high - (rnd.uniform(1, 2.5) if hurt > 1 else 0)
            t.tube("wood", [at(x, y, -1), at(x, y, burnt)], 0.36, 7)
            if hurt > 1:
                t.tube("char", [at(x, y, burnt), at(x, y, high)], [0.36, 0.2], 7)
        for k in range(1, 6):
            up = h * k / 6
            if up < h * share - 4:
                a, b = ((-half, -half), (half, -half), (half, half), (-half, half))[face], ((half, -half), (half, half), (-half, half), (-half, -half))[face]
                t.tube("old", [at(a[0] * 1.2, a[1] * 1.2, up), at(b[0] * 1.2, b[1] * 1.2, up)], 0.17, 6)
    if hurt < 2:
        w = half * 1.24
        for face in range(4):
            for k in range(6):
                u = -w + 2 * w * k / 6
                x, y = ((u, -w), (w, u), (-u, w), (-w, -u))[face]
                if hurt and rnd.random() < 0.3:
                    continue
                t.tube("old", [at(x, y, h - 2.4), at(x, y, h + (0.1 if k % 2 else 1.0))], 0.34, 7)
        t.box("old", at(0, 0, h - 2.2), (2 * w, 2 * w, 0.4), turn)


WOOD_TOWERS = {1: (15.5,), 2: (17.6, 17.2)}     # how high: the front corner's, the right's


def wood_fort(size, hurt=0, building=False):
    t = M.Timber()
    z = top(under(235, 226, 3)) - 0.8
    rnd = random.Random(size + 40)
    if size == 1:
        front, left, right = under(234, 227.5, 2.6), under(207, 223, 2.8), under(254, 222.5, 2.8)
        towers, h = [(front, 2.1, WOOD_TOWERS[1][0])], 8.2
        house = (away(221, 284, z + 1.2), 0.75, 8.6, (44, 42, 42))
    else:
        front, left, right = under(236, 228.5, 2.6), under(210, 224.5, 2.8), under(268, 220, 3.0)
        towers, h = [(front, 1.9, WOOD_TOWERS[2][0]), (right, 1.8, WOOD_TOWERS[2][1])], 8.6
        house = (away(251, 284, z + 2.4), math.pi / 2, 7.0, (118, 44, 30))
    behind = left + right - front + Vector((0, 4, 0))
    if not (building and size == 1):
        stakes(t, front, right, h, hurt, size * 10 + 1, z)
    for k, (p, q) in enumerate(((left, front), (right, behind), (behind, left))):
        stakes(t, p, q, h, hurt, size * 10 + 2 + k, z)
    for k, (p, half, high) in enumerate(towers):
        log_tower(t, p, half, z, high, hurt, size * 10 + 8 + k)
    if hurt < 4:
        hall(house[0], house[1], house[2], house[3], 7, 1.0 - 0.13 * hurt)
    materials = {"wood": Q.wood((164, 130, 74), "m_logs", "z", vary=0.5), "old": Q.wood((92, 70, 44), "m_old_logs", "z", vary=0.4), "char": Q.simple((20, 17, 16), 0.9, name="m_char", vary=0.4)}
    t.done(materials, Matrix.Identity(4), {})
    if building:
        t = M.Timber()
        if size == 1:
            # Its right half still stands in standards, a hoist over it.
            for off in (0.4, 1.6, 2.8):
                lattice(t, front, right, z, h + 1.5, rnd, 1.6, 2.0, off - 1.2, 0.17)
            p = front.lerp(right, 0.62)
            caged(t, p, 1.0, z, 19, rnd)
            t.pole((right.x + 6, right.y - 2, z), (right.x, right.y, z + 8), 0.15)
            t.pole((right.x + 5, right.y - 5, z), (right.x - 1, right.y - 2, z + 6), 0.15)
            works(t, (("wood", 206, 235), ("stone", 257, 230), ("earth", 274, 227), ("earth", 272, 233)))
        else:
            lattice(t, left, front, z, h + 0.6, rnd, 1.5, 1.8, 1.5, 0.15)
            lattice(t, front, right, z, h + 0.6, rnd, 1.5, 1.8, 1.5, 0.15)
            caged(t, right, 2.0, z, 18.5, rnd)
            for p, s in ((left, -1), (right, 1)):
                for k in range(3):
                    t.pole((p.x + s * (6 - k), p.y - 3 - 2 * k, z - 0.4), (p.x + s * 1.2, p.y - 2 * k, z + 7), 0.15)
        t.stand(new_wood())


def fort_site():
    """The first fort ordered: the ground boarded, posts going up, a hoist, the stuff lying about."""
    t = M.Timber()
    z = top(under(235, 226, 3)) - 0.4
    rnd = random.Random(9)
    a, b, c, d = under(216, 228, 2.6), under(238, 229, 2.6), under(262, 218, 3), under(228, 213, 3.4)
    for p, q in ((a, b), (b, c), (d, a), (c, d)):
        n = int((q - p).length / 1.5)
        for k in range(n):
            e = p.lerp(q, k / n)
            t.tube("wood", [(e.x, e.y, z - 1), (e.x, e.y, z + rnd.choice((2.0, 3.2, 4.6, 6.4, 9.5)))], 0.36, 7)
        for up in (0.9, 2.2):
            t.tube("wood", [tuple(p + Vector((0, 0, z - p.z + up))), tuple(q + Vector((0, 0, z - q.z + up)))], 0.24, 6)
    for k in range(17):
        s = k / 16
        p, q = a.lerp(b, s), d.lerp(c, s)
        t.tube("old", [(p.x, p.y, z + 1.5), (q.x, q.y, z + 1.5)], 0.42, 6)
    p = under(206, 225, 2.8)
    t.done({"wood": new_wood(), "old": Q.wood((70, 52, 36), "m_old_logs2", "y", vary=0.4)}, Matrix.Identity(4), {})
    t = M.Timber()
    caged(t, p, 1.1, z, 15, rnd)
    works(t, (("wood", 205, 236), ("stone", 197, 224), ("earth", 228, 236), ("earth", 238, 237), ("earth", 252, 236), ("stone", 268, 229), ("earth", 282, 229)))
    t.stand(new_wood())
    # The trodden ground.
    patch([(238, 233), (262, 226), (278, 231), (258, 238)], (92, 88, 84), "m_trodden")


def patch(corners, colour, name):
    """A piece of ground of another kind, its corners in the picture."""
    p = np.array([on_land(x, y)[:2] for x, y in corners])
    mid = p.mean(0)
    n, verts, faces = 40, [], []
    for ring_ in range(9):
        for k in range(n):
            s = k / n * len(p)
            i, f = int(s), s - int(s)
            e = p[i] * (1 - f) + p[(i + 1) % len(p)] * f
            e = mid + (e - mid) * ring_ / 8 * (0.86 + 0.14 * math.sin(k * 1.9) * math.sin(k * 0.7))
            verts.append((e[0], e[1], top(e) + 0.3))
    faces = [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k) for r in range(8) for k in range(n)]
    return M.put(verts, faces, Q.simple(colour, 0.95, 0.05, name, 0.5, 1.4), "patch", True)


def fort(size, state):
    """The original's HFORT0 to HFORT7: "building", or how far it is shot to pieces, 0 (whole) to 5 (a ruin)."""
    if size == 0:
        fort_site()
    elif state == "building":
        (wood_fort if size < 3 else stone_fort)(size, 0, True)
    else:
        (wood_fort if size < 3 else stone_fort)(size, state)


def counting_house():
    """The original's: three storeys, a red roof with two chimneys, lime awnings over the windows."""
    m = TB.Mesh()
    wall, frame, pane, lime, red = (150, 148, 150), (206, 202, 196), (52, 62, 74), (116, 158, 44), (150, 28, 30)
    w, l, h = 9.4, 14.2, 11.6
    m.box((-w / 2, -l / 2, -2), (w / 2, l / 2, h), wall)
    pitch = math.radians(27)
    rise = w / 2 * math.tan(pitch)
    for y in (-l / 2, l / 2):
        m.face([(-w / 2, y, h), (w / 2, y, h), (0, y, h + rise)], wall)
    TB.gable_roof(m, w, l, h, pitch, red, eave=1.0, verge=1.0, rows=9, lift=0.1)
    for f in range(3):
        z = 1.1 + 3.6 * f
        m.box((-w / 2 - 0.12, -l / 2 - 0.12, z - 0.62), (w / 2 + 0.12, l / 2 + 0.12, z - 0.3), frame)
        for axis, span, n in (("y", w, 3), ("x", l, 5)):
            for i in range(n):
                u = -span / 2 + span / n * (i + 0.5)
                half = span / n * 0.36
                if f == 0 and i == n // 2:
                    box = ((u - 0.8, 0.02, -0.5), (u + 0.8, 0.1, 2.5), (50, 32, 26))
                    parts = [box]
                else:
                    parts = [((u - half - 0.14, 0.0, z - 0.1), (u + half + 0.14, 0.08, z + 2.2), frame), ((u - half, 0.05, z), (u + half, 0.12, z + 2.05), pane), ((u - half - 0.1, 0.1, z + 1.35), (u + half + 0.1, 0.75, z + 1.62), lime),
                             ((u - half - 0.1, 0.05, z + 1.6), (u + half + 0.1, 0.42, z + 2.1), lime), ((u - 0.05, 0.1, z), (u + 0.05, 0.15, z + 2.0), frame)]
                for lo, hi, c in parts:
                    for s in (-1, 1):
                        o0, o1 = (l if axis == "y" else w) / 2 + lo[1], (l if axis == "y" else w) / 2 + hi[1]
                        o0, o1 = sorted((s * o0, s * o1))
                        if axis == "y":
                            m.box((lo[0], o0, lo[2]), (hi[0], o1, hi[2]), c)
                        else:
                            m.box((o0, lo[0], lo[2]), (o1, hi[0], hi[2]), c)
    for x, y in ((-1.4, -2.4), (1.2, 3.6)):
        m.box((x - 0.7, y - 0.7, h), (x + 0.7, y + 0.7, h + rise + 1.7), (190, 184, 176), top=(40, 36, 34))
    o = M.put(m.v, m.f, plaster(), "counting_house", corners={"col": m.c})
    p = under(316, 228, 3.0)
    o.location, o.rotation_euler = (p.x, p.y + 4, top((p.x, p.y + 4)) - 0.2), (0, 0, math.radians(38))
    # The paved ground it stands on.
    patch([(290, 228), (296, 222), (312, 217), (334, 221), (339, 227), (326, 232), (304, 233)], (122, 116, 110), "m_paving")


def plaster():
    n = S.Net("m_plaster", 0.85)
    pos = n.node("TexCoord").outputs["Object"]
    stain, fine = n.noise(pos, 0.35, 5, 0.65), n.noise(pos, 2.4, 4, 0.7)
    return n.done(n.times(n.times(n.colour_of(), n.span(stain, 0.3, 0.7, 0.66, 1.1)), n.span(fine, 0.3, 0.7, 0.8, 1.12)))


def piers():
    rnd = random.Random(51)
    t = M.Timber()
    planks = []

    def pier(line, wide, deck=1.7):
        for a, b in zip(line, line[1:]):
            way = (b - a).normalized()
            across = Vector((-way.y, way.x, 0))
            n = int((b - a).length / 0.55)
            for k in range(n):
                p = a.lerp(b, (k + 0.5) / n)
                planks.append((p + Vector((0, 0, rnd.uniform(-0.03, 0.03))), way, across, 0.5, wide * rnd.uniform(0.95, 1.05)))
            n = max(1, int((b - a).length / 3.6))
            for k in range(n + 1):
                p = a.lerp(b, k / n)
                for s in (-1, 1):
                    e = p + across * s * wide * 0.44
                    t.pole((e.x, e.y, -2), (e.x, e.y, deck + (0.9 if (k + (s > 0)) % 2 else 0.1)), 0.24)
                t.pole(tuple(p + across * wide * 0.5 + Vector((0, 0, -0.25))), tuple(p - across * wide * 0.5 + Vector((0, 0, -0.25))), 0.17)
            for s in (-1, 1):
                t.pole(tuple(a + across * s * wide * 0.4 - Vector((0, 0, 0.2))), tuple(b + across * s * wide * 0.4 - Vector((0, 0, 0.2))), 0.2)
    at = lambda x, y: under(x, y, 1.7)  # noqa: E731
    pier([at(234, 254), at(340, 253), at(402, 245)], 3.0)
    pier([at(257, 299), at(330, 299), at(410, 296)], 2.4)
    pier([at(257, 300), at(269, 300)], 5.6)
    pier([at(329, 298), at(341, 298)], 5.0)
    verts, faces = [], []
    for p, way, across, a, b in planks:
        k = len(verts)
        for z in (-0.12, 0.0):
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                verts.append(p + way * x * a / 2 + across * y * b / 2 + Vector((0, 0, z)))
        faces += [(k + 4, k + 5, k + 6, k + 7), (k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7)]
    M.put(verts, faces, Q.wood((104, 76, 52), "m_deck_pier", "y", vary=0.5), "deck")
    t.stand(Q.wood((66, 46, 34), "m_piles", "z", vary=0.35))


def yard():
    """The yard with nothing to do."""
    rnd = random.Random(61)
    t = M.Timber()
    g = on_land
    # The slip's frame, a hull's first planks in it.
    a, b = g(416, 292), g(441, 290)
    way = b - a
    back = Vector((0.6, 5.0, 0))
    for k in range(5):
        for row in (0, 1):
            p = a + way * (k / 4) + back * row
            t.pole((p.x, p.y, p.z - 0.6), (p.x + rnd.uniform(-0.2, 0.2), p.y, p.z + 7.4 + rnd.uniform(-0.5, 0.6)), 0.2)
        p = a + way * (k / 4)
        t.pole((p.x, p.y, p.z + 6.6), tuple(p + back + Vector((0, 0, 6.6))), 0.13)
        t.pole((p.x - 0.3, p.y - 1.6, p.z), (p.x, p.y, p.z + 2.6), 0.13)
    for row in (0, 1):
        for z in (2.4, 6.6):
            t.pole(tuple(a + back * row + Vector((-0.8, 0, z))), tuple(b + back * row + Vector((0.8, 0, z))), 0.15)
    hull = [((a + back * 0.5).lerp(b + back * 0.5, s) + Vector((0, 0, 2.4 + 0.9 * (2 * s - 1) ** 2))) for s in np.linspace(-0.08, 1.05, 9)]
    for dy, dz in ((0, 0), (-0.8, 0.6), (0.8, 0.6), (-1.2, 1.3), (1.2, 1.3), (-1.4, 2.0), (1.4, 2.0)):
        t.tube("wood", [p + Vector((0, dy, dz)) for p in hull], 0.24, 7)
    hurdle(t, g(437, 301), g(458, 300), rnd)
    hurdle(t, g(460, 307), g(472, 300), rnd)
    # The timber lying ready.
    for k in range(17):
        c = g(rnd.uniform(520, 572), rnd.uniform(309, 319))
        turn = rnd.choice((rnd.gauss(0, 0.07), rnd.gauss(0, 0.07), rnd.gauss(0.5, 0.2), rnd.gauss(-0.5, 0.2)))
        d = Vector((math.cos(turn), math.sin(turn), 0)) * rnd.uniform(2.6, 5.0)
        z = 0.25 + 0.4 * (k // 6)
        t.pole(tuple(c - d + Vector((0, 0, z))), tuple(c + d + Vector((0, 0, z + rnd.uniform(-0.1, 0.25)))), 0.22)
    # The brush fence at the right.
    line = [g(u, v) for u, v in ((598, 292), (601, 295), (604, 297), (607, 300), (610, 303), (613, 306), (617, 309), (620, 312), (624, 315), (628, 318), (632, 320))]
    for p in line:
        t.pole((p.x, p.y, p.z - 0.4), (p.x + 0.4, p.y, p.z + 4.6 + rnd.uniform(-0.9, 0.8)), 0.11)
    for z in (1.2, 2.6, 3.7):
        t.pole(tuple(line[0] + Vector((0, 0, z))), tuple(line[-1] + Vector((0, 0, z))), 0.09)
    for _ in range(60):
        p = line[0].lerp(line[-1], rnd.uniform(0.25, 1.0)) + Vector((rnd.uniform(-0.3, 1.6), 0, rnd.uniform(0.2, 3.0)))
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.9))) * rnd.uniform(0.5, 1.2)
        t.pole(tuple(p - d), tuple(p + d), 0.05)
    t.stand(old_wood())


def old_wood():
    return Q.wood((70, 50, 36), "m_yard", "z", vary=0.45)


def hurdle(t, p, q, rnd, high=2.3):
    n = max(3, int((q - p).length / 0.9))
    for k in range(n + 1):
        e = p.lerp(q, k / n)
        t.pole((e.x, e.y, e.z - 0.3), (e.x, e.y, e.z + high + rnd.uniform(-0.1, 0.4)), 0.1)
    for share in (0.22, 0.48, 0.74, 0.92):
        z = high * share
        t.pole(tuple(p + Vector((0, 0, z))), tuple(q + Vector((0, 0, z))), 0.08)


def frames(t, a, b, wide, high, ribs, stuff="wood", r=0.17, planked=0, sheer=0.35):
    """A hull standing in its frames, from a (the bow) to b: keel, stem and sternpost, ribs, ribbands."""
    way = b - a
    over = Vector((-way.y, way.x, 0)).normalized()
    full = lambda s: max(0.05, math.sin(math.pi * min(1, 0.08 + s * 0.86)) ** 0.55)  # noqa: E731
    rise = lambda s: high * (1 + sheer * (2 * s - 1) ** 2)  # noqa: E731
    up = Vector((0, 0, 1))
    t.tube(stuff, [a - way * 0.05 + up * rise(0) * 1.05, a - way * 0.02 + up * high * 0.4, a + up * 0.5, b + up * 0.5, b + way * 0.03 + up * rise(1) * 1.05], r * 1.5, 7)
    at = lambda s, k: a.lerp(b, s) + over * wide / 2 * full(s) * math.sin(k * 1.25) + up * (0.5 + (rise(s) - 0.5) * (1 - math.cos(k * 1.5)))  # noqa: E731
    for i in range(ribs):
        s = 0.06 + 0.9 * i / (ribs - 1)
        t.tube(stuff, [at(s, k) for k in np.linspace(-1, 1, 13)], r, 6)
    for side_ in (-1, 1):
        for k in ((0.45, 0.7, 0.98) if not planked else np.linspace(0.25, 0.98, planked)):
            t.tube(stuff, [at(s, side_ * k) for s in np.linspace(0.01, 0.99, 12)], r * 0.8, 6)


SHIRTS = [(222, 206, 178), (204, 160, 122), (196, 186, 170), (92, 118, 130), (210, 170, 134)]


def man(p, facing, pose, seed, beat=0):
    """One of the yard's men, small as he is seen: legs, body, head, arms, and what he works with; beat (0 to 2) is
    how far his stroke has come."""
    rnd = random.Random(seed)
    t = V.Parts()
    f, s, up = Vector((math.cos(facing), math.sin(facing), 0)), Vector((-math.sin(facing), math.cos(facing), 0)), Vector((0, 0, 1))
    lean = {"stand": 0.05, "hammer": (0.2, 0.32, 0.42)[beat], "carry": 0.1, "haul": (0.3, 0.45, 0.6)[beat], "bend": (0.85, 0.95, 0.9)[beat]}[pose]
    k = 1.32
    hip = p + up * 0.95 * k
    chest = hip + (up * math.cos(lean) + f * math.sin(lean)) * 0.55 * k
    neck = chest + (up * math.cos(lean * 0.8) + f * math.sin(lean * 0.8)) * 0.14 * k
    for side_, step in ((-1, 0.22), (1, -0.2)):
        knee = hip + s * side_ * 0.12 * k + f * (step + 0.1) * k * 0.6 - up * 0.45 * k
        t.tube("legs", [hip + s * side_ * 0.1 * k, knee, p + s * side_ * 0.15 * k + f * step * k], [0.13 * k, 0.1 * k, 0.07 * k], 8)
    t.tube("shirt", [hip - up * 0.08 * k, hip.lerp(chest, 0.5), chest, neck], [0.17 * k, 0.19 * k, 0.21 * k, 0.09 * k], 10)
    head = neck + (up + f * lean * 0.5) * 0.14 * k
    t.tube("skin", [head - up * 0.13 * k, head - up * 0.06 * k, head + up * 0.04 * k, head + up * 0.12 * k], [0.06 * k, 0.11 * k, 0.12 * k, 0.05 * k], 10)
    t.tube("hair", [head + up * 0.04 * k - f * 0.03, head + up * 0.1 * k - f * 0.02, head + up * 0.16 * k], [0.13 * k, 0.12 * k, 0.03 * k], 10)
    reach = {"stand": ((0.2, -0.45), (0.15, -0.5)), "hammer": (((0.2, 0.5), (0.5, 0.3), (0.62, -0.15))[beat], (0.5, -0.2)), "carry": ((0.15, 0.3), (0.2, 0.32)), "haul": ((0.6, 0.0), (0.6, -0.1)), "bend": (((0.35, -0.55), (0.55, -0.5), (0.2, -0.55))[beat], (0.4, -0.5))}[pose]
    for side_, (ahead, high) in zip((-1, 1), reach):
        hand = chest + s * side_ * 0.2 * k + f * ahead * k + up * high * k
        elbow = chest.lerp(hand, 0.5) + s * side_ * 0.12 * k - up * 0.08 * k
        t.tube("skin", [chest + s * side_ * 0.2 * k, elbow, hand], [0.08 * k, 0.065 * k, 0.05 * k], 7)
        if pose == "hammer" and side_ < 0:
            t.tube("tool", [hand - f * 0.05, hand + (up * (1, 0.7, 0.1)[beat] + f * (0.1, 0.7, 1)[beat]) * 0.42 * k], 0.035 * k, 6)
    if pose == "carry":
        c = neck + s * 0.18 * k + up * 0.06
        t.tube("tool", [c - f * 2.3, c + f * 2.3], 0.13, 6)
    shirt = rnd.choice(SHIRTS)
    t.done({"legs": Q.simple(rnd.choice(((46, 56, 78), (56, 44, 36), (36, 40, 48))), 0.9, name="m_legs%d" % seed, vary=0.2), "shirt": Q.simple(shirt, 0.9, name="m_shirt%d" % seed, vary=0.2),
            "skin": Q.simple((206, 156, 118), 0.7, name="m_skin", vary=0.1), "hair": Q.simple((60, 40, 26), 0.9, name="m_hair", vary=0.2), "tool": Q.simple((120, 92, 60), 0.8, name="m_tool", vary=0.3)},
           Matrix.Identity(4), {})


def yard_at_work():
    """The yard with a hull on order: staging, a ship in her frames, another in new wood, sheers, trestles, the men."""
    yard()
    rnd = random.Random(62)
    g = on_land
    t = M.Timber()
    # An old hull in the staging behind the slip.
    a, b = g(463, 266), g(488, 284)
    frames(t, b, a, 4.4, 3.4, 9, r=0.15, planked=6)
    over = Vector((-(b - a).y, (b - a).x, 0)).normalized()
    for side_ in (-1, 1):
        for k in range(7):
            p = a.lerp(b, k / 6) + over * side_ * 3.0
            t.pole((p.x, p.y, top(p) - 0.4), (p.x + rnd.uniform(-0.3, 0.3), p.y, top(p) + rnd.uniform(5.2, 7.6)), 0.12)
        for z in (2.0, 4.4):
            p, q = a + over * side_ * 3.0, b + over * side_ * 3.0
            t.pole((p.x, p.y, top(p) + z), (q.x, q.y, top(q) + z + rnd.uniform(-0.4, 0.4)), 0.1)
    # The staging along the back, its boards.
    for u0, v0, u1, v1, high, n in ((478, 253, 547, 256, 5.6, 11), (556, 262, 588, 264, 5.2, 5)):
        p, q = g(u0, v0), g(u1, v1)
        for row in (0, 2.2):
            for k in range(n + 1):
                e = p.lerp(q, k / n) + Vector((0, row, 0))
                t.pole((e.x, e.y, top(e) - 0.4), (e.x + rnd.uniform(-0.35, 0.35), e.y, top(e) + high * rnd.uniform(0.75, 1.3)), 0.13)
        for z in (1.0, 2.0, 3.0, 4.0):
            t.box("board", tuple(p.lerp(q, 0.5) + Vector((0, -0.2, z))), ((q - p).length * rnd.uniform(0.9, 1.04), 0.12, 0.42), math.atan2((q - p).y, (q - p).x) + rnd.uniform(-0.012, 0.012))
    # Trestles of three poles.
    for u, v in ((512, 291), (524, 286), (537, 292), (548, 284)):
        p = g(u, v)
        head = p + Vector((rnd.uniform(-0.4, 0.4), 1.0, 6.2))
        for dx, dy in ((-2.2, 0), (1.9, -0.4), (0.3, 3.0)):
            e = p + Vector((dx, dy, 0))
            t.pole((e.x, e.y, top(e) - 0.3), tuple(head + Vector((dx, dy, 0)) * -0.08 + Vector((0, 0, 0.4))), 0.1)
    # The tall hurdles before them.
    hurdle(t, g(486, 302), g(508, 304), rnd, 4.2)
    hurdle(t, g(510, 303), g(532, 300), rnd, 4.0)
    # The sheers, their tackle.
    for (u0, v0), (u1, v1), high in (((551, 308), (561, 304), 10.4), ((566, 296), (574, 301), 8.2)):
        p, q = g(u0, v0), g(u1, v1)
        head = p.lerp(q, 0.5) + Vector((0, 1.0, high))
        t.pole(tuple(p), tuple(head + (head - p) * 0.06), 0.27)
        t.pole(tuple(q), tuple(head + (head - q) * 0.06), 0.27)
        e = g(u0 - 13, v0 - 6)
        t.pole(tuple(head), tuple(e), 0.05)
        t.pole(tuple(head), tuple(p.lerp(q, 0.5) + Vector((0.6, 0, 2.2))), 0.05)
    t.done({"wood": old_wood(), "board": Q.wood((112, 104, 96), "m_boards", "x", vary=0.5)}, Matrix.Identity(4), {})
    # The new hull, pale in her frames, on her blocks.
    t = M.Timber()
    a, b = g(565, 305), g(601, 302)
    frames(t, a, b, 4.2, 3.5, 11, r=0.17)
    for k in range(5):
        p = a.lerp(b, 0.1 + 0.2 * k)
        t.pole((p.x, p.y - 1.4, top(p) + 0.2), (p.x, p.y + 1.4, top(p) + 0.2), 0.28)
    t.stand(Q.wood((214, 178, 126), "m_pale", "z", vary=0.25))
    t = M.Timber()
    for k in range(6):
        p = a.lerp(b, k / 5) + Vector((0, -2.9, 0))
        t.pole((p.x, p.y, top(p)), (p.x + rnd.uniform(-0.4, 0.4), p.y + 1.2, top(p) + rnd.uniform(3.6, 6.2)), 0.11)
    t.stand(old_wood())


# The men about it, HYARDA's: where in the picture, which way they face, what they do.
MEN = ((456, 284, 0.4, "hammer"), (497, 285, 2.6, "carry"), (505, 270, 1.2, "hammer"), (516, 262, 0.3, "hammer"), (545, 271, -1.8, "stand"), (523, 296, 0.5, "bend"), (487, 311, 0.2, "haul"), (495, 316, -0.4, "bend"),
       (541, 303, 0.1, "haul"), (607, 271, 2.9, "carry"), (617, 283, 2.4, "stand"), (604, 312, 2.8, "hammer"))


def men(beat):
    for k, (u, v, way, pose) in enumerate(MEN):
        man(on_land(u, v), way, pose, 300 + k, (beat * (1 if k % 3 else 2) + k) % 3 if pose != "haul" else (0, 1, 2, 2, 1, 0)[(beat + k) % 6])


# The hulls for sale where the classic harbor moors them: where the waterline's middle lies, how long in pixels.
HULLS = {"frigate": (236, 280, 46, 1), "corvette": (293, 274, 41, 2), "brig": (344, 267, 32, 3), "galleon": (297, 332, 58, 4), "fluyt": (360, 323, 34, 5)}
# The head of the mast the flag flies from, in the ship's frame (sail_ships.py's rigs).
TRUCK = {"brig": (-1.5, 0, 9.5), "corvette": (-0.5, 0, 8.8), "frigate": (-0.6, 0, 9.5), "galleon": (-1.05, 0, 10.0), "fluyt": (0.2, 0, 10.0)}
FLAGS = {}


def seen(p):
    """Where a place lies in the picture."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    u = world_to_camera_view(sc, sc.camera, Vector(p))
    return round(u.x * 640, 2), round((1 - u.y) * 480, 2)


def ship(name, kind, px, py, long, yaw, brace, seed, thin=1.7, churn=0.35, trail=0.2, **more):
    """A ship with her waterline's middle on the picture's point; the white water round her comes back."""
    at = under(px, py)
    scale = long * at.y / F / 8.8
    V.ship(kind, at, yaw, brace, seed=seed, scale=scale, tint=M.WARM if kind in ("galleon", "fluyt") else (1.0, 1.0, 1.0), thin=thin, **{"worn": 0.7, **more})
    FLAGS[name] = seen(at + Matrix.Rotation(math.radians(yaw), 3, "Z") @ Vector(TRUCK[kind]) * scale)
    return O.wake(at, yaw, 8.8 * scale, 2.4 * scale, churn=churn, trail=trail)


def hull(kind):
    px, py, long, seed = HULLS[kind]
    return [ship("hull/" + kind, kind, px, py, long, 197, -36, seed)]


# The chosen fleet's ships are seen from astern on the port side, all in one place here: the game sets them on
# FUN_000ceda0's places. How high each stands, in the original's 44 x 77 (GSHIPS).
ASTERN = {"galleon": (75, 75, -10), "corvette": (68, 78, -10), "brig": (56, 76, -10), "frigate": (71, 78, -10), "fluyt": (66, 76, -10)}
ASTERN_AT = (150, 420)
CANVAS = (252, 251, 247)     # the sails of GSHIPS and HFLEETS, whiter than the hulls' for sale


def astern(kind):
    tall, yaw, brace = ASTERN[kind]
    high = TRUCK[kind][2] * 1.04
    at = under(*ASTERN_AT)
    return [ship("fleet/" + kind, kind, *ASTERN_AT, tall / high * 8.8 * 1.05, yaw, brace, 20 + len(kind), 1.5, 1.05, 0.4, worn=0.35, sails=CANVAS)]


# A fleet far out: three small ships in HFLEETS' five groupings, each about its picture's middle: how far right and
# down of it, which hull, how long, its heading.
FAR = [[(-5.5, 2.0, "frigate", 13, 200, 42), (-0.5, 5.5, "corvette", 13, 338, -42), (5.0, 9.5, "brig", 13, 342, -42)],
       [(-5.5, 0.5, "corvette", 13, 205, 42), (1.0, 4.0, "frigate", 13, 212, 42), (3.5, 10.0, "brig", 14, 200, 42)],
       [(-5.0, 0.0, "corvette", 13, 200, 42), (4.0, 2.5, "brig", 13, 340, -42), (-1.0, 9.0, "frigate", 16, 342, -42)],
       [(-5.5, 0.5, "frigate", 14, 340, -42), (5.0, 4.0, "corvette", 13, 338, -42), (-3.0, 9.5, "brig", 13, 200, 42)],
       [(4.5, 0.0, "frigate", 14, 340, -42), (-4.5, 4.5, "corvette", 13, 338, -42), (-0.5, 10.0, "brig", 14, 200, 42)]]
FAR_AT = [(14, 203), (49, 203), (83, 203), (32, 229), (67, 229)]


def far_fleet(i):
    x, y = FAR_AT[i]
    return [ship("far/%d/%d" % (i, k), kind, x + 12 + dx, y + 12 + dy, long, yaw, brace, 40 + 3 * i + k, 1.7, 0.5, 0.2, light=0.6, worn=0.15, sails=CANVAS) for k, (dx, dy, kind, long, yaw, brace) in enumerate(FAR[i])]


# --- The air -------------------------------------------------------------------------------------------

def sky_of(name, round_low, round_high, strength):
    """A world whose sky is painted by the picture's place: (net, x, y, done(colour)), x and y the game's picture's
    own from 0 to 1, x beyond them on a wide one. What the water mirrors and the shadows get is a plain ramp."""
    n = S.Net.__new__(S.Net)
    bpy.context.scene.world = n.m = bpy.data.worlds.new(name)
    n.m.use_nodes = True
    n.t = n.m.node_tree
    co = n.node("TexCoord")
    x, y = n.node("SeparateXYZ", co.outputs["Window"]).outputs[:2]
    x = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", x, 0.5), M.W / 640), 0.5)

    def done(colour):
        z = n.node("SeparateXYZ", co.outputs["Generated"]).outputs[2]
        ramp = round_low if round_high is None else n.mix(n.span(z, 0.0, 0.7, 0.0, 1.0), round_low, round_high)
        mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], n.node("Background", ramp, strength).outputs[0], n.node("Background", colour, 1.0).outputs[0])
        n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])
    return n, x, y, done


def cirrus(low=(120, 146, 178), high=(52, 86, 158)):
    """The original's fair sky: deep blue, long torn veils drawn across it from the upper left. The water mirrors
    low to high."""
    n, x, y, done = sky_of("cirrus", S.lin(*low), S.lin(*high), 0.95)
    x = n.math("MULTIPLY", x, 1.3333)
    # Along the veils and across them; they fan out from low on the right.
    lean = n.math("ADD", y, n.math("MULTIPLY", x, 0.27))
    at = lambda sx, sy, q: n.node("CombineXYZ", n.math("MULTIPLY", x, sx), n.math("MULTIPLY", lean, sy), q).outputs[0]  # noqa: E731
    warp = n.math("SUBTRACT", n.noise(at(1.4, 2.2, 4.0), 1.0, 4, 0.55), 0.5)
    bent = n.node("CombineXYZ", n.math("MULTIPLY", x, 1.15), n.math("ADD", n.math("MULTIPLY", lean, 5.2), n.math("MULTIPLY", warp, 1.1)), 1.7).outputs[0]
    veil = n.noise(bent, 1.0, 4, 0.55)
    torn = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 3.4), n.math("ADD", n.math("MULTIPLY", lean, 24.0), n.math("MULTIPLY", warp, 4.5)), 8.0).outputs[0], 1.0, 6, 0.66)
    v = n.math("ADD", n.math("MULTIPLY", veil, 0.66), n.math("MULTIPLY", torn, 0.42))
    blue = n.mix(n.span(y, 0.62, 1.0, 0.0, 1.0), S.lin(58, 104, 204), S.lin(12, 34, 140))
    c = n.mix(n.math("MULTIPLY", n.math("POWER", n.span(v, 0.49, 0.69, 0.0, 1.0), 1.1), n.span(n.noise(at(1.3, 2.6, 21.0), 1.0, 3, 0.5), 0.36, 0.6, 0.12, 1.0)), blue, S.lin(168, 190, 240))
    done(n.mix(n.span(y, 0.64, 0.76, 0.55, 0.0), c, S.lin(140, 168, 226)))


# The calm sky's clouds: the middle in the original's picture, how wide and high, how thick.
PUFFS = [(278, 72, 34, 22, 1.0), (300, 88, 26, 12, 0.8), (182, 134, 36, 17, 0.95), (232, 26, 20, 13, 0.7), (226, 68, 20, 9, 0.5), (118, 100, 20, 13, 0.45), (366, 8, 22, 9, 0.6), (446, 26, 10, 8, 0.55),
         (328, 24, 8, 6, 0.35), (90, 8, 30, 8, 0.2), (-120, 60, 40, 20, 0.8), (-260, 118, 46, 16, 0.6), (-390, 40, 30, 12, 0.5), (752, 38, 48, 11, 0.8), (900, 92, 44, 16, 0.6), (1040, 30, 40, 14, 0.7)]


def calm():
    """The original's sky with no wind: open blue, a few small clouds."""
    n, x, y, done = sky_of("calm", S.lin(120, 146, 178), S.lin(52, 86, 158), 0.95)
    px, py = n.math("MULTIPLY", x, 640.0), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), 480.0)
    place = n.node("CombineXYZ", n.math("DIVIDE", px, 100.0), n.math("DIVIDE", py, 100.0), 3.0).outputs[0]
    pull = n.math("SUBTRACT", n.noise(place, 2.4, 6, 0.62), 0.5)
    push = n.math("SUBTRACT", n.noise(place, 1.9, 6, 0.62, (1.0, 1.0, -1.0)), 0.5)
    qx, qy = n.math("ADD", px, n.math("MULTIPLY", pull, 105.0)), n.math("ADD", py, n.math("MULTIPLY", push, 72.0))
    thick = 0.0
    for u, v, wide, high, much in PUFFS:
        a, b = n.math("DIVIDE", n.math("SUBTRACT", qx, float(u)), float(wide)), n.math("DIVIDE", n.math("SUBTRACT", qy, float(v)), float(high))
        far = n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b))
        thick = n.math("ADD", thick, n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", far, -1.6)), much))
    wisps = n.noise(n.node("CombineXYZ", n.math("DIVIDE", qx, 100.0), n.math("DIVIDE", qy, 100.0), 7.0).outputs[0], 5.0, 6, 0.66)
    v = n.math("MULTIPLY", thick, n.span(wisps, 0.34, 0.66, 0.25, 1.5))
    haze = n.math("MULTIPLY", n.span(n.noise(place, 0.9, 5, 0.6), 0.45, 0.75, 0.0, 0.16), 1.0)
    c = n.mix(n.span(y, 0.62, 1.0, 0.0, 1.0), S.lin(72, 122, 192), S.lin(44, 72, 122))
    c = n.mix(haze, c, S.lin(150, 176, 216))
    c = n.mix(n.span(v, 0.12, 0.62, 0.0, 0.8), c, S.lin(140, 180, 226))
    done(n.mix(n.span(v, 0.5, 1.05, 0.0, 0.9), c, S.lin(226, 236, 250)))


def gale():
    """The original's storm: clumps of dark cloud torn open to the light behind them."""
    n, x, y, done = sky_of("gale", S.lin(136, 134, 140), None, 0.62)
    # The clumps lie closer and flatter the lower they are.
    depth = n.math("DIVIDE", 0.42, n.math("ADD", n.math("MAXIMUM", n.math("SUBTRACT", y, 0.62), 0.0), 0.2))
    along = n.math("MULTIPLY", n.math("SUBTRACT", x, 0.5), n.math("MULTIPLY", depth, 3.2))
    at = lambda k, q: n.node("CombineXYZ", n.math("MULTIPLY", along, k), n.math("MULTIPLY", depth, 3.6 * k), q).outputs[0]  # noqa: E731
    pull = n.math("MULTIPLY", n.math("SUBTRACT", n.noise(at(0.9, 2.0), 1.0, 4, 0.6), 0.5), 1.6)
    place = n.node("CombineXYZ", n.math("ADD", along, pull), n.math("ADD", n.math("MULTIPLY", depth, 3.6), pull), 5.0).outputs[0]
    bulk, clumps, wisps = n.noise(at(0.45, 9.0), 1.0, 2, 0.5), n.noise(place, 1.15, 7, 0.6), n.noise(place, 3.4, 5, 0.68)
    v = n.math("ADD", n.math("ADD", n.math("MULTIPLY", clumps, 0.62), n.math("MULTIPLY", bulk, 0.3)), n.math("MULTIPLY", wisps, 0.2))
    v = n.math("ADD", v, n.math("MULTIPLY", n.math("SUBTRACT", n.math("MINIMUM", n.math("MAXIMUM", x, 0.0), 1.0), 0.5), 0.07))
    c = n.mix(n.span(v, 0.46, 0.57, 0.0, 1.0), S.lin(34, 35, 44), S.lin(92, 88, 94))
    c = n.mix(n.span(v, 0.57, 0.69, 0.0, 1.0), c, S.lin(178, 176, 192))
    done(n.mix(n.span(y, 0.64, 0.74, 0.5, 0.0), c, S.lin(112, 108, 112)))


SKIES = {"a": cirrus, "b": gale, "c": calm}
HAZE = {"a": (96, 126, 190), "b": (120, 118, 128)}


# --- The scene -----------------------------------------------------------------------------------------

def eye(wide=False):
    """The camera over the water, for the game's picture or the wide one with the same middle."""
    M.reset()
    FLAGS.clear()
    M.W, M.H = 640, 480
    cam = M.view((0, 0, HIGH), LENS, HORIZON / 480)
    if wide:
        M.W = 640 * WIDE
        cam.data.sensor_width *= WIDE
    return cam


def light(weather):
    SKIES[weather]()
    if weather == "b":
        M.sun(222, 44, 2.7, (236, 230, 232), 5)
    else:
        M.sun(222, 40, 3.7, (255, 236, 208))


def shallows(X, Y):
    """How far out the sand shows through the water."""
    return np.interp(column(X, Y), [0, 60, 130, 260, 420, 640, 900, 1200], [24, 56, 50, 26, 44, 62, 52, 40])


def water(cam, weather, wakes=(), beyond=1.2):
    def shoal(X, Y):
        d = -inland(X, Y)
        reach = shallows(X, Y) * (0.75 + 0.7 * (M.rumple(X, Y, 60, 12) + 0.4 * M.rumple(X, Y, 14, 13)))
        return np.clip(1.15 - d / np.maximum(reach, 6), 0, 1) ** 0.8 * 0.9
    wide = M.W / 640
    return O.sea(cam, wakes, deep=(24, 50, 44), body=(54, 88, 74), crest=(118, 170, 158), haze=HAZE.get(weather, HAZE["a"]), haze_from=9, haze_reach=60, haze_most=0.35, foot=48, wide=beyond, rows=900,
                 cols=int(1400 * wide * beyond / 1.2), rough=0.24, ripple=0.55, tiles=[O.Tile(70.0, 4.6, 70, 0.075, 1), O.Tile(27.0, 1.7, 100, 0.036, 2)], shoal=(shoal, (114, 92, 66)))


def air(weather):
    for m in bpy.data.materials:
        if m.name in ("m_building", "m_sand", "m_rock", "m_ring") or m.name.startswith("tree"):
            Q.hazed(m, HAZE.get(weather, HAZE["a"]), 380, 1500, 0.8)


def samples(n):
    return int(os.environ.get("HARBOR_SAMPLES", n))


def mock(out, stage=7, weather="a"):
    cam = eye()
    light(weather)
    grounds()
    town(stage, random.Random(100 + stage))
    woods(stage)
    for name in ("fort/5/0", "kontor", "piers", "yard/idle"):
        PARTS[name][1]()
    water(cam, weather, [w for kind in HULLS for w in hull(kind)])
    air(weather)
    M.render(out, samples(64))


def land(out, stages="1234567", lights="ab"):
    """The bay alone, 4096 x 1152, nothing where the sky is."""
    for stage in stages:
        for weather in lights:
            cam = eye(True)
            light(weather)
            grounds()
            town(int(stage), random.Random(100 + int(stage)))
            woods(int(stage))
            water(cam, weather)
            air(weather)
            bpy.context.scene.render.film_transparent = True
            M.render(os.path.join(out, "land%s%s.png" % (stage, weather)), samples(48), 2.4)


def skies(out):
    for weather in SKIES:
        eye(True)
        SKIES[weather]()
        M.render(os.path.join(out, "sky_%s.png" % weather), 16, 2.4)


def around(x, y, w, h):
    return (x, y, x + w, y + h)


# What the game draws over the picture: the box it is rendered in, in the original's 640 x 480, and what builds it
# (the ships give their white water back).
PARTS = {"kontor": (around(278, 172, 76, 74), counting_house), "piers": (around(224, 228, 208, 88), piers), "yard/idle": (around(404, 236, 236, 104), yard), "yard/work": (around(404, 226, 236, 114), yard_at_work)}
FORT_BOX = around(180, 146, 126, 100)
PARTS["fort/0/building"] = (FORT_BOX, lambda: fort(0, "building"))
for _size in range(1, 8):
    PARTS["fort/%d/building" % _size] = (FORT_BOX, lambda size=_size: fort(size, "building"))
    for _hurt in range(6):
        PARTS["fort/%d/%d" % (_size, _hurt)] = (FORT_BOX, lambda size=_size, hurt=_hurt: fort(size, hurt))
for _kind, (_x, _y, _long, _) in HULLS.items():
    _r = int(_long * 0.75) + 5
    PARTS["hull/" + _kind] = (around(_x - _r, _y - int(_long * 1.15) - 4, 2 * _r + 4, int(_long * 1.6) + 8), lambda kind=_kind: hull(kind))
    PARTS["fleet/" + _kind] = (around(ASTERN_AT[0] - 34, ASTERN_AT[1] - 80, 78, 108), lambda kind=_kind: astern(kind))
for _i, (_x, _y) in enumerate(FAR_AT):
    PARTS["far/%d" % _i] = (around(_x - 4, _y - 5, 34, 36), lambda i=_i: far_fleet(i))
# The yard's men over the yard at work, in the pictures of their film.
for _beat in range(6):
    PARTS["men/%d" % _beat] = (PARTS["yard/work"][0], lambda beat=_beat: men(beat))
PARTS_SCALE = 4


def parts(out, names):
    """Each thing's three pictures at PARTS_SCALE: NAME_off.png, NAME_on.png and NAME_mask.png, and where the ships
    fly their flags (parts.json)."""
    import json
    cam = eye()
    light("a")
    grounds()
    sea = water(cam, "a")
    air("a")
    sc = bpy.context.scene
    sc.render.use_border = sc.render.use_crop_to_border = True
    sc.render.image_settings.color_depth = "16"
    ground = [o for o in sc.objects if o.type == "MESH"]
    done = {}
    book = os.path.join(out, "parts.json")
    if os.path.exists(book):
        with open(book) as f:
            done = json.load(f)

    def shoot(name, what, box, n):
        x0, y0, x1, y1 = box
        r = sc.render
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 640, x1 / 640, 1 - y1 / 480, 1 - y0 / 480
        path = os.path.join(out, name.replace("/", "_") + "_" + what + ".png")
        M.render(path, n, PARTS_SCALE)

    for name in names or list(PARTS):
        box, build = PARTS[name]
        before, meshes = set(bpy.data.objects), set(bpy.data.meshes)
        FLAGS.clear()
        # All the forts stand on the same ground, and the men stand in the yard at work.
        off = {"fort": "fort_off", "men": "yard_work_on"}.get(name.split("/")[0], name.replace("/", "_") + "_off")
        if off == "yard_work_on":
            yard_at_work()
        work = [o for o in bpy.data.objects if o not in before]
        if name in ("fort/0/building", "fort/1/0") or off == name.replace("/", "_") + "_off" or not os.path.exists(os.path.join(out, off + ".png")):
            shoot(off.rsplit("_", 1)[0], off.rsplit("_", 1)[1], box, samples(96))
        wakes = build()
        own = sea
        if wakes:
            sea.hide_render = True
            own = water(cam, "a", wakes)
        new = [o for o in bpy.data.objects if o not in before and o is not own]
        shoot(name, "on", box, samples(96))
        # Its outline: all else cut out of the picture.
        for o in ground + work + [own]:
            o.is_holdout = True
        sc.render.film_transparent, sc.cycles.use_denoising = True, False
        shoot(name, "mask", box, 32)
        sc.render.film_transparent = False
        for o in ground:
            o.is_holdout = False
        done[name] = {"box": box, "off": off, "flags": dict(FLAGS)}
        for o in new + ([own] if own is not sea else []):
            bpy.data.objects.remove(o)
        for me in set(bpy.data.meshes) - meshes:
            bpy.data.meshes.remove(me)
        sea.hide_render = sea.is_holdout = False
        with open(book, "w") as f:
            json.dump(done, f, indent=1)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    opts = dict(a.split("=") for a in argv[2:] if "=" in a)
    where = os.path.abspath(argv[1])
    if argv[0] == "parts":
        parts(where, argv[2:])
    elif argv[0] == "mock":
        mock(where, int(opts.get("stage", 7)), opts.get("weather", "a"))
    else:
        {"land": land, "skies": skies}[argv[0]](where, **opts)
