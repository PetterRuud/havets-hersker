"""The sinking ship (BANIMX 8, 9, 11 and 12, sink_0..3) and the wrecks (BWRACK, wreck_0..2) of "Grafikk: ny" (issue 13), after
the original's own films and with the ships of ships_view.py: its frigate, bare of sails, and pieces broken off its brig.

    Blender -b -P tools/comfyui/battle/ships/sink_view.py -- OUT_DIR [subjects=sink,wreck] [films=0,..] [frames=0,..] [samples=64]

writes OUT_DIR/sink_<film>_<frame>.png, OUT_DIR/wreck_<kind>_<frame>.png and the shadow of each (<...>_shadow.png), which
sheets.py lays into the sheets.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ships_view as V  # noqa: E402
from ships_view import S, Y  # noqa: E402

FILMS = [int(v) for v in V.opts["films"].split(",")] if "films" in V.opts else None
FRAMES = [int(v) for v in V.opts["frames"].split(",")] if "frames" in V.opts else None


def pair(sc, objs, white, cut, water, path):
    """The shadow and the picture, as ships_view.main takes them."""
    water.hide_render, cut.hide_render, white.hide_render = False, True, True
    for o in objs:
        o.visible_camera = False
    V.shoot(sc, path + "_shadow.png", 24)
    water.hide_render, cut.hide_render, white.hide_render = True, False, False
    for o in objs:
        o.visible_camera = True
    V.shoot(sc, path + ".png", V.SAMPLES)


# --- The sinking ship --------------------------------------------------------------------------------

# How far the ship is down at each of the ten frames, in its own units (its rail is 1.05 over the water, its masts 9), and how
# far its bow stands up, in degrees. The original's masts go straight down at this pace. Its film 11 (heading 12) floods
# amidships and the others from the stern.
DOWN = {0: (0.1, 0.5, 0.95, 1.35, 1.85, 2.45, 3.2, 4.0, 4.9, 5.9), 2: (0.05, 0.4, 0.8, 1.05, 1.3, 1.95, 2.8, 3.7, 4.8, 5.9)}
BOW_UP = {0: (0.5, 4, 8, 12, 15, 16, 15, 14, 12, 11), 2: (0,) * 10}


def bare(r, h, skin, rail):
    """The frigate's masts and yards, the lowest sails rolled up on theirs."""
    b = h["brace"]
    d = Vector((math.sin(math.radians(b)), math.cos(math.radians(b)), 0))
    ahead = Vector((d.y, -d.x, 0)) * 0.17
    for foot, truck, tops, tiers, half, rail_at, thick in (
            ((1.7, 0, 0.7), (1.62, 0, 8.75), (4.05, 6.6), ((3.75, 1.98, 1.72, 2.12), (5.45, 1.62), (7.05, 1.18), (8.2, 0.66)), 1.0, 1.1, 0.13),
            ((-1.4, 0, 0.7), (-1.52, 0, 9.1), (4.25, 7.0), ((3.95, 2.2, 1.76, 2.5), (5.8, 1.84), (7.4, 1.42), (8.55, 0.8)), 1.02, 1.1, 0.13),
            ((-4.45, 0, 0.9), (-4.52, 0, 6.7), (3.6, 5.2), ((3.7, 1.1, 2.5, 1.2), (5.15, 0.95), (6.1, 0.55)), 0.8, 1.25, 0.1)):
        r.square_mast(foot, truck, tops, tiers, b, half, rail_at, thick, set_from=99)
        for z, long in (tiers[0][:2], tiers[1][:2]):
            at = Vector((foot[0] + (truck[0] - foot[0]) * (z - foot[2]) / (truck[2] - foot[2]), 0, z)) + ahead
            r.furled(at + d * long * 0.96, at - d * long * 0.96, 0.05 + 0.045 * long, 9)
    r.tube("spar", [(-4.52, 0, 4.45), (-5.5, -0.9, 4.62)], [0.035, 0.02], 7)
    r.tube("spar", [(-4.5, 0, 1.9), (-5.75, -1.25, 2.1)], [0.045, 0.025], 7)
    r.tube("spar", [(3.0, 0, 1.12), (5.3, 0, 2.35), (7.3, 0, 3.3)], [0.1, 0.06, 0.025], 9)
    for a, c in (((1.72, 0, 8.5), (7.3, 0, 3.3)), ((1.75, 0, 6.6), (6.0, 0, 2.7)), ((1.75, 0, 4.2), (4.6, 0, 2.0)), ((-1.45, 0, 8.6), (1.65, 0, 6.0)),
                 ((-1.45, 0, 6.6), (1.7, 0, 1.3)), ((-4.5, 0, 6.2), (-1.5, 0, 4.0))):
        r.rope(a, c, 0.012)
    for x in (-3.4, -0.4, 0.55):
        V.hatch(r, x, V.on_deck(h, rail, x))
    V.guns(r, skin, rail, h, (-5.0, -4.2, -2.6, -1.9, -0.7, 0.1, 0.9, 2.4))


def boil(h, skin, rail, down, up, frame):
    """The white water over what is under and round what is not, and a ring where each mast goes in."""
    w = V.Water(-8.0, 6.5, 3.4, 40 + frame)
    n1, n2 = w.noise(0.6, 0.4), w.noise(0.2, 0.15, 3)
    edge, over = np.full((w.tall, w.wide), 9.0), np.zeros((w.tall, w.wide))
    ay, s, c = np.abs(w.y), math.sin(math.radians(up)), math.cos(math.radians(up))
    for k in np.linspace(0, 1, 90):
        q = skin(k, rail(k))
        level = (down - q.x * s) / c                                   # the sea's height up the hull there
        half = skin(k, max(0.0, min(level, rail(k)))).y
        d = np.hypot(w.x - q.x * c, np.maximum(ay - half, 0))
        if level < rail(k):
            edge = np.minimum(edge, d)
        else:
            over = np.maximum(over, np.exp(-(d / 0.42) ** 2) * math.exp(-(level - rail(k)) / 1.5))
    a = np.exp(-(edge / 0.24) ** 2) * np.clip(0.75 + 0.5 * n1, 0, 1) * (0.9 if down < 4 else 0.0)
    a = np.maximum(a, over * np.clip(0.26 + 0.5 * n1 + 0.4 * n2, 0, 0.9))
    for x, top in ((1.66, 8.7), (-1.46, 9.0), (-4.5, 6.6)):
        level = (down - x * s) / c
        if 1.2 < level < top:
            rr = np.hypot(w.x - (x * c - level * s), w.y)
            a = np.maximum(a, np.exp(-((rr - 0.34) / 0.13) ** 2) * np.clip(0.2 + 0.5 * n2, 0, 0.7))
    # The rings spreading where the hull went.
    if down > 3.5:
        t = down - 3.5
        rr = np.hypot((w.x + 1.0) / 2.2, w.y)
        a = np.maximum(a, np.exp(-((rr - 0.6 - 0.25 * t) / 0.12) ** 2) * np.clip(0.2 + 0.55 * n2, 0, 0.6) * max(0.0, 1 - t / 5))
    return w.lay(np.clip(a, 0, 0.95), (0.7, 0.82, 0.93))


def sink():
    h = V.HULLS["frigate"]
    sc = V.scene(h["px"], h["at"])
    r = Y.Rig(7, 1.35)
    skin, rail = Y.loft(r, h["loft"])
    V.decks(r, h, skin, rail)
    bare(r, h, skin, rail)
    parts = r.done(V.materials("frigate", (112, 60, 46)), Matrix.Identity(4), {"cloth": "cloth", "flag": "cloth", "hull": "side"})
    cut, water = V.catcher()
    for film in FILMS or range(4):
        turn = Matrix.Rotation(math.radians(135 - 15 * 6 * film), 4, "Z")                    # headings 0, 6, 12 and 18
        for frame in FRAMES or range(10):
            down, up = DOWN.get(film, DOWN[0])[frame], BOW_UP.get(film, BOW_UP[0])[frame]
            m = turn @ Matrix.Translation((0, 0, -down)) @ Matrix.Rotation(math.radians(-up), 4, "Y")
            for o in parts:
                o.matrix_world = m
            white = boil(h, skin, rail, down, up, frame)
            white.matrix_world = turn
            pair(sc, parts, white, cut, water, os.path.join(V.OUT, "sink_%d_%d" % (film, frame)))
            bpy.data.objects.remove(white)
        print("RENDERED sink", film, flush=True)


# --- The wrecks --------------------------------------------------------------------------------------

WRECK = (73, 38)


def sea(px, py):
    """A place on the water by its pixel in the original's frame."""
    return (px - WRECK[0] / 2) / 4.9, (WRECK[1] / 2 - py) / (4.9 * math.sin(V.ELEV))


class Piece:
    """What floats together: its objects, where and how it lies, and how large it is at the water (for the foam round it)."""

    def __init__(self, rig, at, yaw, size, tilt=(0, 0, 0), z=0.0, mats=None):
        self.parts = rig.done(mats, Matrix.Identity(4), {"cloth": "cloth", "flag": "cloth", "hull": "side"})
        self.at, self.yaw, self.size, self.tilt, self.z = at, math.radians(yaw), size, tilt, z

    def broken(self, planes):
        """Cut off at planes ((point, away from what stays), ...)."""
        for o in self.parts:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            for co, no in planes:
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
            bm.to_mesh(o.data)
            bm.free()
        return self

    def lie(self, frame, phase):
        """Its place in the loop of five frames: it bobs and turns a little."""
        w = math.tau * frame / 5 + phase
        x, y = sea(*self.at)
        tx, ty, tz = (math.radians(v) for v in self.tilt)
        e = Euler((tx + math.radians(4) * math.sin(w), ty + math.radians(3) * math.cos(w), 0)).to_matrix().to_4x4()
        yaw = self.yaw + math.radians(2.5) * math.sin(w + 0.8)
        m = Matrix.Translation((x + 0.06 * math.sin(w), y + 0.05 * math.cos(w), self.z + 0.05 * math.sin(w + 1))) @ Matrix.Rotation(yaw, 4, "Z") @ e @ \
            Matrix.Rotation(tz, 4, "Z")
        for o in self.parts:
            o.matrix_world = m
        return x, y, yaw


def splinters(r, rnd, section, away, key="wood"):
    """Broken plank ends sticking out along a cut."""
    for x, y, z in section:
        long = rnd.uniform(0.08, 0.5)
        r.box(key if rnd.random() < 0.6 else "panel", (x + away * long / 2, y, z), (long + 0.1, 0.05, 0.13))


def bottom(r, skin, rail):
    """The hull under the water, which Y.loft leaves open: seen when it floats keel up."""
    verts, extra, n, m = [], [], 60, 14
    for i in range(n + 1):
        k = i / n
        p = skin(k, -0.6 * rail(k))
        for j in range(m + 1):
            a = math.pi * j / m
            z = p.z - 0.75 * min(1.0, p.y) ** 0.5 * math.sin(a) ** 0.8
            verts.append((p.x, p.y * math.cos(a), z))
            extra.append((p.x, z * 1.4 + 0.5 * math.cos(a), -0.3))
    r.add("hull", verts, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)], extra)
    r.tube("panel", [(skin(k, -0.6 * rail(k)).x, 0, skin(k, -0.6 * rail(k)).z - 0.78 * min(1.0, skin(k, -0.6 * rail(k)).y) ** 0.5) for k in np.linspace(0.02, 0.97, 30)], 0.07, 6)


def hull_piece(rnd, first, last, keel_up=False):
    """A length of the brig from share `first` to share `last` of it, and where its middle was."""
    h = V.HULLS["brig"]
    r = Y.Rig(5, 1.35)
    skin, rail = Y.loft(r, h["loft"])
    V.decks(r, h, skin, rail)
    if keel_up:
        bottom(r, skin, rail)
        for key in ("deck", "gilt", "lid", "pane"):
            r.by.pop(key, None)
    spec = h["loft"]
    at = lambda k: spec["aft"] + (spec["fore"] - spec["aft"]) * k  # noqa: E731
    for k, away in ((first, -1), (last, 1)):
        if 0.02 < k < 0.98:
            for s in (1, -1):
                splinters(r, rnd, [(at(k), s * skin(k, z).y, z) for z in np.linspace(-0.2, rail(k), 9)], away)
            z = V.level(h, k) * rail(k)
            if keel_up:
                continue
            splinters(r, rnd, [(at(k), y, z) for y in np.linspace(-0.9, 0.9, 13) * skin(k, z).y], away, "deck")
    planes = []
    if first > 0.02:
        planes.append(((at(first) - 0.4, 0, 0), (-1, 0, 0)))
    if last < 0.98:
        planes.append(((at(last) + 0.4, 0, 0), (1, 0, 0)))
    mid = (at(first) + at(last)) / 2
    return r, planes, mid


def wreckage(kind, mats):
    """The pieces of wreck `kind`, each where the original's lies in its frame."""
    rnd = random.Random(20 + kind)
    out = []

    def add(r, at, yaw, size, tilt=(0, 0, 0), z=0.0, planes=(), mid=0.0, scale=1.0):
        p = Piece(r, at, yaw, size, tilt, z, mats).broken(planes)
        for o in p.parts:
            o.data.transform(Matrix.Scale(scale, 4) @ Matrix.Translation((-mid, 0, 0)))
        out.append(p)

    def bit(at, size=0.3, key="wood"):
        r = Y.Rig(rnd.randint(0, 999))
        r.box(key, (0, 0, 0.02), (size, size * 0.7, 0.14))
        r.box("panel", (size * 0.2, size * 0.2, 0.09), (size * 0.8, size * 0.16, 0.06), 0.5)
        add(r, at, rnd.uniform(0, 180), (size * 0.6, size * 0.5))

    def barrel(at, up=True, size=0.4):
        r = Y.Rig(rnd.randint(0, 999))
        zs = np.linspace(-0.5, 0.5, 7)
        r.tube("wood", [(0, 0, z * 1.7 * size) for z in zs], [size * (1 - 0.7 * z * z) for z in zs], 18)
        for z in (-0.33, 0.33, 0.47):
            r.tube("iron", [(0, 0, (z - 0.03) * 1.7 * size), (0, 0, (z + 0.03) * 1.7 * size)], size * (1.02 - 0.7 * z * z), 18)
        r.tube("deck", [(0, 0, 0.5 * 1.7 * size), (0, 0, 0.515 * 1.7 * size)], size * 0.76, 18)
        add(r, at, rnd.uniform(0, 180), (size, size), (12, 8, 0) if up else (0, 80, 0), 0.1 if up else 0.12)

    def canvas(at, yaw, long, wide):
        r = Y.Rig(rnd.randint(0, 999))
        rows, cols, grid = 9, 12, []
        ragged = [rnd.uniform(0.55, 1.0) for _ in range(cols + 1)]
        for j in range(rows + 1):
            grid.append([(long * (i / cols - 0.5) * (1 - 0.35 * j / rows), wide * (0.5 - j / rows * ragged[i]),
                          0.05 + 0.07 * math.sin(i * 1.3 + j) * math.sin(j * 0.9 + 1)) for i in range(cols + 1)])
        r.cloth(grid, long, wide)
        add(r, at, yaw, (long * 0.5, wide * 0.5))

    def ghost(a, c):
        """A spar under the water, seen pale through it."""
        r = Y.Rig(1)
        (x0, y0), (x1, y1) = sea(*a), sea(*c)
        r.tube("ghost", [(0, 0, 0.0), (x1 - x0, y1 - y0, 0.0)], 0.07, 6)
        p = Piece(r, a, 0, (0, 0), (0, 0, 0), 0.02, mats)
        out.append(p)

    if kind == 0:
        # The stern, down by the broken end; the mast with its yards; a scrap of sail; the bow with its bowsprit under water.
        r, planes, mid = hull_piece(rnd, 0.0, 0.2)
        add(r, (14.3, 19.8), -14, (0.85, 0.75), (4, 14, 0), -0.2, planes, mid, 0.74)
        r = Y.Rig(3)
        a, c = Vector((-2.7, 0, 0.04)), Vector((2.3, 0, 0.1))
        r.tube("spar", [a, a.lerp(c, 0.5), c], [0.05, 0.1, 0.14], 9)
        for x, half in ((-2.1, 0.55), (-0.95, 0.85), (0.35, 1.25)):
            r.tube("spar", [(x + 0.1, half, 0.16), (x, 0, 0.2), (x - 0.1, -half, 0.1)], [0.03, 0.07, 0.03], 8)
            r.furled((x + 0.08, half * 0.7, 0.2), (x, 0.05, 0.24), 0.07, 4)
        for s in (1, -1):
            r.rope((-2.1, 0, 0.1), (1.6, 0.5 * s, 0.08), 0.02)
            r.rope((0.35, 1.2 * s, 0.14), (-0.9, 0, 0.15), 0.016)
        r.top((0.55, 0, 0.12), 0.26)
        add(r, (22.5, 12.0), -48, (0, 0))
        canvas((37.3, 22.0), 35, 1.25, 0.75)
        r, planes, mid = hull_piece(rnd, 0.76, 1.0)
        add(r, (46.8, 19.8), 16, (0.95, 0.7), (10, -5, 0), -0.3, planes, mid, 0.72)
        ghost((53.0, 16.8), (62.0, 13.0))
        ghost((30.0, 19.0), (34.5, 15.6))
        for at, size in (((36.5, 18.0), 0.28), ((26.6, 27.0), 0.34), ((31.0, 31.6), 0.2)):
            bit(at, size)
    elif kind == 1:
        # The hull keel up, a yard with what is left of its sail, and small pieces.
        h = V.HULLS["brig"]
        r = Y.Rig(5)
        skin, rail = Y.loft(r, {**h["loft"], "knee": 0})
        for key in ("deck", "gilt", "pane", "lid", "dark"):
            r.by.pop(key, None)
        bottom(r, skin, rail)
        p = Piece(r, (35.0, 20.8), 1, (2.6, 0.65), (184, 2, 0), -0.22, mats)
        for o in p.parts:
            o.data.transform(Matrix.Scale(0.58, 4) @ Matrix.Translation((0.9, 0, 0)))
        out.append(p)
        r = Y.Rig(4)
        r.tube("spar", [(-1.7, 0, 0.05), (0, 0, 0.1), (1.7, 0, 0.05)], [0.04, 0.08, 0.04], 8)
        r.furled((-1.3, 0, 0.16), (-0.1, 0, 0.18), 0.09, 5)
        r.furled((0.3, 0, 0.18), (1.2, 0, 0.16), 0.08, 4)
        add(r, (19.0, 21.0), 52, (0, 0))
        canvas((17.6, 23.6), 50, 0.9, 0.4)
        barrel((29.3, 10.4), size=0.32)
        bit((38.3, 10.3), 0.46)
        bit((43.5, 18.0), 0.5, "panel")
        bit((36.2, 28.8), 0.46, "panel")
        ghost((29.0, 15.4), (34.8, 12.2))
        ghost((31.3, 12.0), (34.0, 17.0))
        ghost((38.5, 23.0), (41.5, 26.5))
    else:
        # A side of planks, barrels, a chest, a timber, and the bow's tip keel up.
        r = Y.Rig(6)
        for i in range(5):
            long = 2.3 + rnd.uniform(-0.4, 0.3)
            r.box("wood" if i % 2 else "panel", (rnd.uniform(-0.12, 0.12), (i - 2) * 0.19, 0.05), (long, 0.175, 0.09))
        for x in (-0.7, 0.1, 0.85):
            r.box("panel", (x, 0, 0.13), (0.12, 0.95, 0.09))
        add(r, (38.0, 7.3), 10, (1.2, 0.5), (6, 0, 0))
        barrel((48.2, 6.8), size=0.42)
        barrel((28.7, 21.8), size=0.34)
        barrel((29.6, 29.4), size=0.46)
        bit((21.2, 8.4), 0.46, "panel")
        r = Y.Rig(8)
        r.box("wood", (0, 0, 0.12), (0.75, 0.5, 0.36))
        r.box("panel", (0, 0, 0.32), (0.8, 0.54, 0.06))
        for x in (-0.25, 0.25):
            r.box("iron", (x, 0, 0.33), (0.06, 0.56, 0.08))
        add(r, (24.0, 14.0), 8, (0.45, 0.3), (5, 4, 0))
        canvas((26.6, 20.4), 5, 0.9, 0.4)
        r = Y.Rig(9)
        r.box("wood", (0, 0.1, 0.1), (1.55, 0.2, 0.24))
        r.box("panel", (0.06, -0.12, 0.08), (1.4, 0.2, 0.22))
        add(r, (38.7, 23.4), 58, (0.8, 0.25), (0, 4, 0))
        r, planes, mid = hull_piece(rnd, 0.72, 1.0, True)
        add(r, (50.6, 19.0), -22, (1.2, 0.65), (180, 8, 0), -0.1, planes, mid, 0.8)
        ghost((33.0, 15.5), (36.0, 24.0))
        ghost((37.4, 27.8), (40.2, 34.0))
    return out


def lap(pieces, frame, kind):
    """A little white round each piece."""
    w = V.Water(-7.6, 7.6, 4.8, 90 + kind * 10 + frame)
    n = w.noise(0.5, 0.4)
    a = np.zeros((w.tall, w.wide))
    for x, y, yaw, (p, q) in pieces:
        if p:
            c, s = math.cos(yaw), math.sin(yaw)
            u, v = (w.x - x) * c + (w.y - y) * s, -(w.x - x) * s + (w.y - y) * c
            rr = np.hypot(u / p, v / q)
            a = np.maximum(a, np.exp(-((rr - 1.05) * min(p, q) / 0.13) ** 2) * np.clip(0.15 + 0.6 * n, 0, 0.75))
    return w.lay(a)


def wreck():
    for kind in FILMS or range(3):
        sc = V.scene(4.9, (WRECK[0] / 2, WRECK[1] / 2), WRECK)
        mats = V.materials("brig", (206, 202, 190))
        mats["spar"], mats["deck"] = Y.plain("m_wet_spar", (86, 52, 32), 0.35, stretch=(1, 1, 0.3)), V.planking("m_wet_deck", (124, 78, 42))
        if kind:
            mats["hull"] = Y.timber("m_wet_hull", ((0, (86, 46, 26)), (0.5, (110, 60, 34))), 9.0, 0.15, 0.6)
        g = S.Net("m_ghost", 0.9, 0.0)
        g.done(S.lin(150, 190, 208))
        mix = g.node("MixShader", 0.2, g.node("BsdfTransparent").outputs[0], g.b.outputs[0])
        g.t.links.new(mix.outputs[0], g.t.nodes["Material Output"].inputs["Surface"])
        mats["ghost"] = g.m
        pieces = wreckage(kind, mats)
        rnd = random.Random(kind)
        phases = [rnd.uniform(0, math.tau) for _ in pieces]
        cut, water = V.catcher()
        for p in pieces:
            for o in p.parts:
                o.visible_shadow = not o.name.startswith("ghost")
        for frame in FRAMES or range(5):
            places = [(*p.lie(frame, ph), p.size) for p, ph in zip(pieces, phases)]
            white = lap(places, frame, kind)
            pair(sc, [o for p in pieces for o in p.parts], white, cut, water, os.path.join(V.OUT, "wreck_%d_%d" % (kind, frame)))
            bpy.data.objects.remove(white)
        print("RENDERED wreck", kind, flush=True)


if __name__ == "__main__":
    os.makedirs(V.OUT, exist_ok=True)
    for subject in V.opts.get("subjects", "sink,wreck").split(","):
        {"sink": sink, "wreck": wreck}[subject]()
