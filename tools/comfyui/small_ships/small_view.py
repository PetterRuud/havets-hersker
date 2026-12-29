"""The small ships of "Grafikk: ny" (issue 13), from the side: GSHIPS' five hulls under sail and bare, its wreck and its
whirlpool (assets/battle/result_ships.png), built in code in the look of the battle's ships (tools/blender/sail_ships.py).
TSHIPS and PSHIPS (the transfer's, the kontor's and the cards' ships) are the same drawings smaller, and are made from
these pictures too (small_sheets.py).

    Blender -b -P tools/comfyui/small_ships/small_view.py -- OUT_DIR [what=fluyt,wreck,...] [scale=16] [samples=64]

writes OUT_DIR/<hull>_<l|r>[_bare].png, wreck_<l|r>.png and whirlpool.png, 70 x 48 of the original's pixels each at `scale`,
clear round it.

Everything is given where it stands in the original's frame with the bow to the left, in its pixels: across from the frame's
left edge and down from its top, read off GSHIPS' frames 0 to 10 and 22 (2026-12-29). The ships with the bow to the right are
the original's mirrored, and are the same here, lit from the same side.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import sail_ships as Y  # noqa: E402
import town_surfaces as S  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
WIDE, TALL, SCALE, SAMPLES = 70, 48, int(opts.get("scale", 16)), int(opts.get("samples", 64))
K = 4.9               # the original's pixels to a unit, as the battle's ships have it
KEEL, MIDDLE = 46.0, 44.0
ELEV = math.radians(4)
BRACE = math.radians(35)   # the near ends of the yards aft: the sails show their full side, as narrow as the original's
SINE, COSINE = math.sin(BRACE), math.cos(BRACE)

S.Net.where = lambda self: self.node("TexCoord").outputs["Object"]


def at(px, row, y=0.0):
    """A point of the frame in the ship's own frame: the bow +x, port (the side seen) +y, the sea z 0."""
    return Vector(((MIDDLE - px) / K, y, (KEEL - row) / K))


def line(points):
    """How far a bow or a stern stands out over its place at the water, by the height: from its points in the frame, the
    water's first."""
    zs, out = [(KEEL - row) / K for _, row in points], [abs(px - points[0][0]) / K for px, _ in points]
    return lambda z: float(np.interp(z, zs, out))


def shares(spec):
    """The share of the hull's length at a point of the frame, as Y.loft lays it out."""
    ks = np.linspace(-0.05, 1.05, 1101)

    def find(px, row):
        z = (KEEL - row) / K
        x = spec["aft"] + (spec["fore"] - spec["aft"]) * ks + spec["stem"](z) * np.maximum(0, (ks - 0.7) / 0.3) ** 2 - \
            spec["counter"](z) * np.maximum(0, (0.14 - ks) / 0.14)
        return float(np.interp((MIDDLE - px) / K, x, ks))
    return find


def heights(points, find, soft=0.0):
    """The rail's height over the share of the hull's length, from its points in the frame, bow first."""
    xs, zs = [find(*p) for p in reversed(points)], [(KEEL - row) / K for _, row in reversed(points)]
    fine = np.linspace(-0.2, 1.2, 561)
    rail = np.interp(fine, xs, zs)
    if soft:
        reach = np.arange(-60, 61)
        w = np.exp(-(reach * 0.0025 / soft) ** 2 / 2)
        rail = np.convolve(np.pad(rail, 60, "edge"), w / w.sum(), "valid")
    return lambda k: float(np.interp(k, fine, rail))


# --- The hulls ---------------------------------------------------------------------------------------

# bow, stern: their lines from the water up; the hull is half as broad as beam; rail: its points in the frame, bow first.
# bands: the side's colours from the water up, in shares of the sheer; warm: (from, to, share from, colour, how much) a
# brighter quarter; ports: (the first, the last, their step, their row); gilt: the galleries aft, from where, on which row.
HULLS = {
    "fluyt": dict(
        bow=((32.2, 46), (30.8, 45), (29.6, 44), (28.7, 42.6), (28.2, 41), (28, 38.2)), stern=((57, 46), (58.2, 45), (59.2, 43), (59.7, 40), (60, 35)),
        loft=dict(tuck=0.03, full=3.0, stern=0.6, tumble=0.12, beam=0.98), sheer=(1.22, 0.55, 0.3),
        rail=((28, 38.2), (36.5, 38.6), (38.5, 40), (48, 40), (51, 38.8), (54, 36.9), (57, 35.4), (60, 35)), soft=0.02,
        bands=((0, (40, 34, 28)), (0.16, (100, 58, 24)), (0.5, (126, 76, 32)), (0.72, (72, 46, 22)), (0.77, (176, 130, 56)), (0.93, (74, 50, 28))),
        warm=((48, 60, 0.5, (232, 180, 90), 0.8), (28, 37, 0.6, (206, 150, 76), 0.65)), ports=()),
    "corvette": dict(
        bow=((25.8, 46), (25, 45), (24, 44), (23.2, 43), (23, 42), (23.4, 41), (24.4, 40)), stern=((60.8, 46), (61.5, 45), (62, 44), (62, 40), (61.6, 39.2)),
        loft=dict(tuck=0.05, full=2.8, stern=0.62, beam=1.02), sheer=(1.2, 0.0, 0.0),
        rail=((23, 40), (51, 40), (53, 39.2), (62, 39.2)), soft=0.006,
        bands=((0, (38, 34, 30)), (0.17, (212, 142, 72)), (0.38, (160, 98, 46)), (0.47, (96, 56, 26)), (0.55, (84, 50, 22)), (0.9, (40, 30, 24))),
        warm=((50, 62, 0.2, (226, 160, 88), 0.65), (24, 40, 0.15, (196, 126, 74), 0.4)), ports=((28, 59, 2.6, 41.4),)),
    "brig": dict(
        bow=((29.4, 46), (28.6, 45), (27.7, 44), (26.7, 43), (26.1, 42), (26, 40)), stern=((54.8, 46), (56, 45), (56.7, 44), (57, 43), (57, 40)),
        loft=dict(tuck=0.05, full=2.4, stern=0.6, beam=0.98), sheer=(1.2, 0.0, 0.0),
        rail=((26, 40), (57, 40)), soft=0.0,
        bands=((0, (46, 32, 24)), (0.18, (92, 44, 24)), (0.36, (112, 66, 32)), (0.56, (146, 94, 44)), (0.92, (92, 58, 30))),
        warm=((26, 34, 0.6, (172, 116, 58), 0.6),), ports=((32, 50, 2, 42.5),)),
    "frigate": dict(
        bow=((22.4, 46), (21.2, 45), (20, 44), (19, 42.6), (18.3, 41), (18, 39.2)),
        stern=((63.6, 46), (65, 45), (66.2, 44), (67.3, 43), (68, 41.6), (68, 40.4), (67.2, 39), (66.2, 38), (65, 37.3)),
        loft=dict(tuck=0.1, full=2.4, stern=0.62, beam=1.12), sheer=(1.3, 0.2, 0.0),
        rail=((18, 39.2), (36.5, 39.2), (37.5, 40), (50.5, 40), (52, 39.2), (55, 38), (59, 37.3), (65, 37.3)), soft=0.006,
        bands=((0, (48, 34, 28)), (0.16, (94, 44, 24)), (0.33, (230, 174, 86)), (0.5, (100, 50, 26)), (0.66, (124, 70, 30)), (0.86, (40, 30, 24))),
        warm=((51, 68, 0.34, (226, 146, 74), 0.75), (20, 28, 0.3, (222, 156, 84), 0.65)), ports=((25, 61, 2.4, 43.3), (24, 64, 2.4, 41.3))),
    "galleon": dict(
        bow=((19.4, 46), (18.4, 44.5), (17.6, 42.6), (17.6, 40.6), (19, 39)), stern=((63.8, 46), (64.4, 44), (65.6, 42.6), (67, 40.6), (68, 38.4), (68.4, 35), (68.4, 31)),
        loft=dict(tuck=0.0, full=2.2, stern=0.5, beam=1.2), sheer=(1.63, 0.0, 0.0),
        rail=((18, 39.2), (20.5, 39), (24, 38.2), (24.4, 36.6), (30.8, 36.4), (31.4, 37.6), (34, 37.4), (36, 38), (49, 38), (49.6, 36.6), (54, 36.6),
              (54.6, 35), (59, 35), (59.6, 33), (62.4, 32.2), (63, 31), (68.4, 31)), soft=0.0,
        bands=((0, (36, 30, 26)), (0.13, (104, 50, 22)), (0.24, (160, 96, 42)), (0.36, (98, 48, 20)), (0.7, (142, 82, 34)), (0.8, (88, 46, 20)),
               (0.98, (124, 70, 30)), (1.16, (96, 52, 24)), (1.4, (118, 66, 30))),
        warm=(), ports=((22, 64, 2.05, 41.4), (22, 65, 2.05, 39.4)),
        gilt=((50, 37.4), (58.5, 35.6), (60.5, 33.5))),
}


def side(name, bands, warm):
    """The ship's side: Y.timber's planks, with a warmer paint over a part of it."""
    m = Y.timber(name, bands, 5.0)
    n = S.Net.__new__(S.Net)
    n.m, n.t, n.b = m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
    was = n.b.inputs["Base Color"].links[0].from_socket
    x, _, share = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
    x = n.math("SUBTRACT", x, n.math("MULTIPLY", n.math("SIGN", x), 9.0))
    grain = n.node("VectorMath", was, (0.33, 0.33, 0.33), operation="DOT_PRODUCT").outputs["Value"]
    for a, b, low, colour, much in warm:
        x0, x1 = (MIDDLE - b) / K, (MIDDLE - a) / K
        soft = (x1 - x0) * 0.4
        f = n.math("MULTIPLY", n.span(x, x0 - 0.1, x0 + soft, 0, 1), n.span(x, x1 - soft, x1 + 0.1, 1, 0))
        f = n.math("MULTIPLY", n.math("MULTIPLY", f, n.span(share, low - 0.1, low + 0.15, 0, 1)), much)
        was = n.mix(f, was, n.times(S.lin(*colour), n.span(grain, 0.02, 0.16, 0.45, 1.15)))
    tone = n.node("HueSaturation", None, 1.02, 0.8)
    n.put(tone.inputs["Color"], was)
    n.put(n.b.inputs["Base Color"], tone.outputs[0])
    return m


def hull(r, h):
    spec = dict(h["loft"], aft=(MIDDLE - h["stern"][0][0]) / K, fore=(MIDDLE - h["bow"][0][0]) / K, stem=line(h["bow"]), counter=line(h["stern"]),
                rail=h["sheer"], knee=0, lantern=False, ports=(0, 0, 0, 0.5), bands=h["bands"])
    share = shares(spec)
    spec["top"] = heights(h["rail"], share, h["soft"])
    skin, rail = Y.loft(r, spec)
    r.by["rail"] = r.by.pop("spar")
    for first, last, step, row in h["ports"]:
        z = (KEEL - row) / K
        for px in np.arange(first, last, step):
            p, q = skin(share(px, row), z), skin(share(px, row) + 0.02, z)
            for s in (1, -1):
                r.box("dark", (p.x, s * p.y, z), (0.19, 0.07, 0.19), math.atan2(s * (q.y - p.y), q.x - p.x))
    for px, row in h.get("gilt", ()):
        # The galleries of the high stern, standing out over it.
        z = (KEEL - row) / K
        for s in (1, -1):
            way = [skin(k, z) for k in np.linspace(share(px, row), 0, 14)]
            pts = [(p.x, s * (p.y + 0.02), z) for p in way]
            r.tube("gilt", pts + [(pts[-1][0] - 0.1, s * (way[-1].y + 0.03), z)], 0.085, 8)
        p = skin(0, z)
        r.box("gilt", (p.x - 0.06, 0, z), (0.12, 2 * p.y, 0.16))
    return skin, rail


# --- The rigs ----------------------------------------------------------------------------------------

class Side(Y.Rig):
    """A rig given by where its parts are in the frame."""

    def __init__(self, bare):
        super().__init__(7, 1.3)
        self.bare = bare

    def cloth(self, grid, across, down):
        super().cloth(grid, across, min(down, 1.9))

    def pole(self, px, top, foot, r=0.13, lean=0.0):
        return self.mast(at(px, foot), at(px - lean, top), r)

    def spread(self, row, left, right, y=0.0):
        """The near and the far end of a braced yard that shows from left to right."""
        half = (right - left) / 2 / K / SINE
        middle = at((left + right) / 2, row, 0.16 + y)
        d = Vector((-SINE, COSINE, 0))
        return middle + d * half, middle - d * half, half

    def spar(self, a, b, r=0.045):
        self.tube("spar", [a, a.lerp(b, 0.25), a.lerp(b, 0.5), a.lerp(b, 0.75), b], [r * 0.5, r * 0.9, r, r * 0.9, r * 0.5], 8)

    def sail(self, head, foot, belly=0.32, roach=0.07):
        """A square sail from its yard (row, left, right) to its foot."""
        p, s, half = self.spread(*head)
        self.spar(p.lerp(s, -0.04), s.lerp(p, -0.04), 0.03 + 0.014 * half)
        if self.bare:
            return
        a, b, _ = self.spread(foot[0], foot[1], foot[2], 0.1)
        drop = Vector((0, 0, 0.04))
        self.square([p.lerp(s, 0.02) - drop, s.lerp(p, 0.02) - drop], [a, b], Vector((COSINE, SINE, 0)) * (belly * half), roach=roach)

    def rolled(self, row, left, right, r=0.13):
        """A yard with its sail made fast along it."""
        p, s, half = self.spread(row, left, right)
        self.spar(p.lerp(s, -0.05), s.lerp(p, -0.05), 0.03 + 0.014 * half)
        self.furled(p.lerp(s, 0.05), s.lerp(p, 0.05), r, 7)

    def jib(self, head, tack, clew, lee=0.35):
        head, tack, clew = at(*head), at(*tack), at(*clew, lee)
        self.rope(head.lerp(tack, -0.08), tack.lerp(head, -0.08), 0.01)
        self.fore_and_aft(head, tack, clew, (0, lee, 0))

    def stays(self, *pairs):
        for a, b in pairs:
            self.rope(at(*a), at(*b), 0.009)

    def rigging(self, px, top, deck, side, back=5.0, n=5, rungs=11):
        """The shrouds of a mast on both sides, from the hull to the height `top`."""
        for s in (1, -1):
            self.shrouds([at(px - 0.4 + back * k / (n - 1), deck, s * side) for k in range(n)], at(px, top), rungs, 0.011)

    def flag(self, px, row, length, seed=1):
        """A pennant that streams towards the bow, as the original's do."""
        rnd = np.random.default_rng(seed)
        q, n = rnd.uniform(0, 6), 14
        top, low = [], []
        for i in range(n + 1):
            k = i / n
            p = at(px - length * k, row + 0.5 * k * k, 0.12 * math.sin(k * 7 + q) * (0.3 + k))
            w = 0.17 * (1 - 0.45 * k)
            top.append(p + Vector((0, 0, w)))
            low.append(p - Vector((0, 0, w)))
        self.add("flag", top + low, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])


def fluyt(r):
    r.pole(32.7, 14, 39)
    r.pole(46, 11, 40.4, 0.14)
    r.pole(54.6, 18, 37, 0.12)
    for px, row in ((32.7, 26.6), (46, 25.6), (54.6, 26)):
        r.top(at(px, row), 0.3, True)
    if r.bare:
        for q in ((17.6, 30, 35), (27.9, 29, 35.2), (16.8, 42.2, 48.4), (27.2, 42, 50.4)):
            r.rolled(*q)
    else:
        r.sail((17.2, 30, 34.2), (24.6, 29.4, 35))
        r.sail((27.6, 29.6, 35.3), (36, 28.9, 36))
        r.sail((16.6, 43.2, 48.2), (24.8, 42.8, 49.2))
        r.sail((27, 42.2, 50), (36.8, 41.6, 50.8))
        r.flag(32.7, 15.2, 2.9, 1)
    r.rigging(32.7, 27, 39.4, 0.8, 4)
    r.rigging(46, 26, 40, 0.92, 5)
    r.rigging(54.6, 27, 37.6, 0.72, 3.4, 4, 8)
    r.spar(at(30, 39.4), at(20, 35), 0.085)
    if r.bare:
        r.rolled(37, 21.4, 23.6, 0.05)
    r.stays(((32.7, 17.5), (20.6, 35.2)), ((32.7, 26.6), (25, 37)), ((46, 15.5), (33, 26.6)), ((46, 25.6), (34, 38.4)), ((54.6, 25), (47, 38.6)))
    r.box("wood", at(58.4, 34.4), (0.16, 0.16, 0.75))
    for px, row, tall in ((59.2, 41, 1.9), (59.8, 44.2, 0.75)):
        r.box("panel", at(px, row), (0.3, 0.1, tall))


def corvette(r):
    r.pole(33.6, 11.6, 40)
    r.pole(45.4, 10.6, 40, 0.14)
    r.pole(56.4, 22.4, 39.4, 0.11)
    r.top(at(33.6, 27.6), 0.26)
    r.top(at(45.4, 26.6), 0.28)
    if r.bare:
        for q in ((14.6, 31.2, 36), (19.6, 31.6, 36.8), (28.6, 30, 38.8), (13.6, 43, 48), (18.4, 43, 48.8), (27.8, 40.6, 50.6), (24.4, 53.2, 59)):
            r.rolled(*q)
        r.spar(at(56.6, 34.5), at(60.4, 28.6), 0.035)
        r.furled(at(57, 33.6), at(60.2, 28.9), 0.1, 5)
        r.rolled(34.4, 12.4, 15.6, 0.06)
    else:
        r.sail((14.2, 32, 35.8), (18.8, 31.7, 36.4))
        r.sail((19.5, 31.6, 36.7), (27.4, 30.6, 37.8))
        r.sail((28.4, 30.3, 37.8), (39.6, 29.3, 38.8))
        r.sail((12.8, 43.4, 47.6), (17.6, 43, 48.4))
        r.sail((18.4, 42.6, 48.5), (26.6, 41.4, 49.8))
        r.sail((27.4, 41, 49.9), (39.6, 40, 51))
        r.sail((24.6, 53.4, 58), (30.2, 53, 58.7))
        r.spar(at(56.6, 31.2), at(61, 28.8), 0.03)
        r.fore_and_aft((at(56.8, 31.4, 0.02), at(60.8, 29.2, 0.1)), at(56.8, 38), at(61, 36.6, 0.2), (0, 0.2, 0))
        r.jib((27, 23.2), (14.6, 32), (20, 35.4))
        r.jib((29.2, 27.4), (20.8, 35.8), (26.4, 39))
        r.flag(33.4, 12, 2.2, 1)
        r.flag(45.2, 11, 2.8, 2)
    r.rigging(33.6, 28, 40, 0.95)
    r.rigging(45.4, 27, 40, 1.0)
    r.rigging(56.4, 28.5, 39.4, 0.8, 3.4, 4, 8)
    r.spar(at(27, 41.2), at(11, 31.8), 0.075)
    r.stays(((33.6, 13), (11.6, 32)), ((33.6, 19), (15, 34.2)), ((33.6, 28), (22, 38.4)), ((45.4, 18), (33.6, 28)), ((45.4, 27), (34.4, 39.8)), ((56.4, 24), (46, 28)))


def brig(r):
    r.pole(36.2, 16, 40.4, 0.12)
    r.pole(48.2, 15.8, 40.4, 0.12)
    r.top(at(36.2, 32.4), 0.22)
    r.top(at(48.2, 32.2), 0.22)
    if r.bare:
        for x in (36.2, 48.2):
            for row, a, b in ((18.4, -2.2, 2), (22, -2.8, 2.6), (26.4, -3.2, 3), (33.6, -3.8, 3.6)):
                r.rolled(row, x + a, x + b, 0.08)
        r.spar(at(48.5, 34.5), at(52.6, 28.8), 0.03)
        r.furled(at(49, 33.8), at(52.4, 29.1), 0.1, 5)
    else:
        for x in (36, 48):
            r.sail((17.8, x - 1.5, x + 1.3), (20.2, x - 1.8, x + 1.5), 0.15, 0.1)
            r.sail((20.9, x - 1.9, x + 1.6), (24.9, x - 2.3, x + 1.9), 0.15, 0.09)
            r.sail((25.6, x - 2.5, x + 2.1), (31.9, x - 3, x + 2.6))
            r.sail((33, x - 3, x + 2.8), (39.6, x - 3.5, x + 3.3))
        r.jib((32.6, 24), (19.4, 37.2), (29.8, 38.4), 0.45)
        r.jib((34.4, 28.6), (26, 38.6), (33, 38.6), 0.3)
        r.jib((45.4, 25.4), (37.6, 34), (44, 33.4), 0.25)
        r.jib((46, 31), (38.2, 39), (43.6, 39), 0.25)
        r.spar(at(48.5, 31), at(52.2, 28.8), 0.03)
        r.fore_and_aft((at(48.6, 31.2, 0.02), at(52, 29.1, 0.1)), at(48.6, 38.4), at(52, 37, 0.2), (0, 0.2, 0))
    r.rigging(36.2, 33, 40.4, 0.92, 4)
    r.rigging(48.2, 33, 40.4, 0.92, 4)
    r.spar(at(30, 41), at(17, 37.2), 0.07)
    r.stays(((36.2, 17.6), (17.6, 37.4)), ((36.2, 25.4), (24, 39)), ((48.2, 17.4), (36.4, 25)), ((48.2, 25), (37, 39.8)))


def frigate(r):
    r.pole(32.3, 6, 39.6, 0.14)
    r.pole(48.2, 3.6, 40, 0.15)
    r.pole(59.8, 17, 38, 0.11)
    r.top(at(32.3, 22.6), 0.28)
    r.top(at(48.2, 21.6), 0.3)
    if r.bare:
        for q in ((13, 28.2, 35), (23.2, 28, 35.2), (10.6, 44, 52), (22.8, 43, 52), (19.6, 57, 61.6)):
            r.rolled(*q, 0.1)
        r.spar(at(55.4, 34.6), at(63.4, 22.4), 0.035)
        r.furled(at(56, 33.7), at(63, 23), 0.12, 8)
        r.rolled(37, 17.6, 20.4, 0.06)
    else:
        r.sail((11.2, 29.6, 33.8), (22, 28, 34.4))
        r.sail((23.2, 28.2, 34.7), (36.6, 26.9, 35.3))
        r.sail((10, 44.4, 50.2), (20.8, 43, 51.6))
        r.sail((22, 42.8, 51.8), (37.4, 41.2, 53))
        r.sail((19.2, 57.6, 61.4), (25.4, 56.8, 62.4))
        r.spar(at(59, 26.6), at(63.2, 23.6), 0.03)
        r.fore_and_aft((at(57.4, 26.8, 0.02), at(62.8, 24, 0.1)), at(55.8, 36), at(63, 36.4, 0.2), (0, 0.25, 0))
        r.flag(32.2, 6.8, 4, 1)
        r.flag(48, 4.8, 4.2, 2)
        r.flag(59.6, 17.6, 3.6, 3)
        r.flag(12.3, 21.8, 3.2, 4)
        a, b = at(16, 34.8, 0.4), at(19.6, 35, -0.4)
        r.square([a, b], [at(16.4, 38, 0.4), at(20, 38.2, -0.4)], (0.1, 0.1, 0))
    r.rigging(32.3, 23, 39.6, 1.0)
    r.rigging(48.2, 22, 40, 1.08)
    r.rigging(59.8, 27, 37.8, 0.85, 3.6, 4, 8)
    r.spar(at(23.4, 39.8), at(12, 30), 0.08)
    r.tube("spar", [at(12.4, 31), at(12.4, 26), at(12.4, 20.6)], [0.06, 0.05, 0.03], 8)
    r.stays(((32.3, 9), (12.4, 23)), ((32.3, 12), (13, 30.6)), ((32.3, 23), (18, 35.4)), ((48.2, 9), (32.3, 22)), ((48.2, 22), (34, 39)), ((59.8, 20), (48.6, 32)))


def galleon(r):
    r.pole(29.6, 3.8, 36.6, 0.15)
    r.pole(44.6, 0, 38.2, 0.17)
    r.pole(54.6, 10, 36.6, 0.13)
    r.pole(63.6, 13, 32.4, 0.11)
    for px, row, size in ((29.6, 24.6, 0.32), (44.6, 20.6, 0.34), (54.6, 21.4, 0.26), (63.6, 22, 0.24)):
        r.top(at(px, row), size, True)
    if r.bare:
        for q in ((6.8, 28, 32), (13.4, 27.2, 32), (25.4, 27, 33), (3.2, 43, 47), (8.4, 41, 48), (21.2, 39, 50)):
            r.rolled(*q, 0.1)
        r.furled(at(50.8, 15, 0.2), at(59.4, 30.6, 0.2), 0.12, 9)
    else:
        r.sail((7.3, 27.4, 29.9), (13, 26.4, 30.4), 0.15)
        r.sail((13.9, 27, 30.7), (24.4, 24.8, 31.2))
        r.sail((25.6, 25, 31.6), (35.6, 23.8, 32.2))
        r.sail((2.6, 42.8, 45.8), (8, 41.2, 46.6), 0.15)
        r.sail((9.2, 40.9, 46.8), (20, 38.6, 48))
        r.sail((21, 39, 48.3), (35.6, 37.8, 49.6))
        r.fore_and_aft(at(50.6, 15.6, 0.22), at(48.4, 34, 0.5), at(59.2, 33, 0.3), (0.1, 0.4, 0))
    r.spar(at(50, 14.2, 0.18), at(59.4, 31.8, 0.18), 0.055)
    r.spar(at(59, 17.4, 0.18), at(64.8, 31.6, 0.18), 0.045)
    r.furled(at(59.5, 18.2, 0.2), at(64.4, 30.6, 0.2), 0.11, 8)
    r.rigging(29.6, 25, 37, 1.0)
    r.rigging(44.6, 21, 38, 1.1)
    r.rigging(54.6, 22, 36, 0.92, 3.6, 4, 9)
    r.rigging(63.6, 22.6, 32, 0.72, 3, 4, 7)
    r.spar(at(21, 38.8), at(0.8, 31), 0.09)
    r.spar(at(8.6, 32.6, 0.5), at(4.6, 33.8, -0.5), 0.03)
    r.furled(at(8.2, 33.6, 0.7), at(1.4, 34, -0.5), 0.15, 7)
    # The beak under it.
    for y in (0.0, 0.32, -0.32):
        r.tube("lid" if y else "panel", [at(19.6, 41.6 if y == 0 else 40.2, y * 1.6), at(12, 39.6, y * 0.7), at(6, 36.9)], [0.12, 0.08, 0.05], 8)
    for k in np.linspace(0.1, 0.8, 6):
        a = at(19.6, 40.2).lerp(at(6, 36.9), k)
        r.box("panel", a, (0.1, 0.9 * (1 - k), 0.07))
    r.stays(((29.6, 9), (2, 31.6)), ((29.6, 14), (9, 34)), ((29.6, 25), (15, 36.4)), ((44.6, 5), (30, 13.4)), ((44.6, 9), (30, 24.4)), ((44.6, 21), (31.4, 36.4)),
            ((54.6, 13), (45, 21)), ((63.6, 16), (55, 22)))


# --- The wreck and the whirlpool ---------------------------------------------------------------------

def rag(r, a, b, drop, seed, torn=0.5, blown=(0.0, 0.25, 0.0)):
    """What is left of a sail on its yard from a to b: `drop` is where its foot hung, eaten away from the foot up."""
    rnd = np.random.default_rng(seed)
    a, b, drop, blown = Vector(a), Vector(b), Vector(drop), Vector(blown)
    cols, rows = 34, 26
    ends = np.interp(np.linspace(0, 1, cols), np.linspace(0, 1, 7), rnd.uniform(1 - torn, 1.0, 7)) + rnd.uniform(-0.07, 0.07, cols)
    holes = [(rnd.uniform(0.15, 0.85), rnd.uniform(0.3, 0.8), rnd.uniform(0.04, 0.1)) for _ in range(4)]
    verts, extra, faces = [], [], []
    for j in range(rows + 1):
        v = j / rows
        for i in range(cols + 1):
            u = i / cols
            p = a.lerp(b, u) + drop * v + blown * (math.sin(math.pi * u) * math.sin(math.pi * min(1, 0.9 * v + 0.05)) + 0.25 * math.sin(9 * u + seed) * v)
            verts.append(p)
            extra.append(((a - b).length * u + seed, min(1.6, drop.length * v), seed))
    for j in range(rows):
        for i in range(cols):
            u, v = (i + 0.5) / cols, (j + 0.5) / rows
            if v < ends[i] and all((u - x) ** 2 + (v - y) ** 2 > q * q for x, y, q in holes):
                k = j * (cols + 1) + i
                faces.append((k, k + 1, k + cols + 2, k + cols + 1))
    r.add("cloth", verts, faces, extra)


def broken(r, a, b, thick=0.12):
    """A mast broken off at its foot a, its top at b."""
    a, b = Vector(a), Vector(b)
    r.tube("spar", [a.lerp(b, k) for k in (0, 0.5, 0.52, 1.0)], [thick, thick * 0.85, thick * 0.6, thick * 0.35], 10)
    side = (b - a).normalized().cross(Vector((0, 1, 0)))
    for k in (-0.6, 0.0, 0.7):
        r.tube("wood", [a + side * (k * thick), a - (b - a).normalized() * (0.12 + 0.08 * k) + side * (k * thick)], [0.04, 0.005], 5)


def planks(r, spots, seed):
    rnd = np.random.default_rng(seed)
    for px, row, long, tilt in spots:
        d = Vector((-math.cos(math.radians(tilt)), rnd.uniform(-0.3, 0.3), math.sin(math.radians(tilt)))).normalized()
        c = at(px, row, rnd.uniform(-0.25, 0.35))
        up = d.cross(Vector((0, 1, 0))).normalized() * 0.07
        out = d.cross(up).normalized() * 0.035
        a, b = c - d * (long / 2 / K), c + d * (long / 2 / K)
        ends = [a + up, a - up, b - up * rnd.uniform(0.2, 1.0), b + up * rnd.uniform(0.2, 1.0)]
        vs = [e + out for e in ends] + [e - out for e in ends]
        r.add(("wood", "lid", "panel")[int(rnd.integers(3))], vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])


def wreck(right):
    """What is left afloat of a lost ship: masts and rags, planks, and the stern of a fluyt going down."""
    sc = scene()
    stern, h = Side(True), HULLS["fluyt"]
    hull(stern, h)
    # The stern's top (60, 35) comes to (67.4, 38), the ship's bow far down.
    a, b = at(60, 35), at(67.6, 38)
    tilt = Matrix.Translation(b) @ Matrix.Rotation(math.radians(17), 4, "Y") @ Matrix.Translation(-a)
    turn = shifted(right)
    r = Side(False)
    planks(r, [(20, 44, 5, 22), (20.8, 44.2, 5.4, -20), (19.4, 45, 5.4, 4), (21, 45.2, 4.6, -6), (20.2, 43.6, 2.4, 50)], 3)
    # The mast with a rag at its head, wreckage round its foot.
    broken(r, at(32.6, 45.6), at(23, 31), 0.11)
    r.spar(at(24.6, 32.4, 0.1), at(21.4, 36.6, 0.1), 0.03)
    rag(r, at(24.8, 32.8, 0.12), at(21.6, 36.4, 0.12), (-0.15, 0, -0.5), 5, 0.6)
    planks(r, [(28, 42.4, 6, 52), (27, 43.6, 5, -14), (29.6, 43.4, 6, -46), (28.6, 44.8, 7, 8), (31, 44.6, 4.4, 70), (26.4, 41.8, 3.4, 80), (32, 45.4, 4, -20)], 8)
    rag(r, at(29.8, 43, 0.4), at(32.6, 42.4, 0.4), (-0.1, 0, -0.62), 11, 0.6)
    broken(r, at(38.6, 45), at(33.2, 29), 0.085)
    r.spar(at(36.8, 33.8, 0.08), at(33.4, 35, -0.08), 0.028)
    r.spar(at(37.2, 38.2, 0.08), at(33.6, 37.4, -0.08), 0.03)
    # The two masts across each other, torn sails on both.
    broken(r, at(55, 45), at(46, 31), 0.1)
    broken(r, at(40.8, 45.8), at(60, 25), 0.12)
    r.spar(at(51.2, 28.4, 0.14), at(57.2, 33.4, 0.14), 0.035)
    rag(r, at(51.4, 28.8, 0.17), at(57, 33, 0.17), (0.46, 0, -0.95), 21, 0.45, (0.1, 0.3, 0))
    r.spar(at(43, 36.2, 0.14), at(50.4, 40, 0.14), 0.035)
    rag(r, at(43.2, 36.6, 0.17), at(50.2, 39.8, 0.17), (0.12, 0, -1.25), 33, 0.6, (0.05, 0.3, 0))
    rag(r, at(48.4, 33.2, -0.1), at(52.4, 38.4, -0.1), (-0.2, 0, -0.55), 41, 0.6)
    planks(r, [(58, 44.6, 5, 10), (46, 45.2, 4.4, -6)], 5)
    mats = materials(h)
    for parts, m in ((stern, turn @ tilt), (r, turn)):
        for o in parts.done(mats, m, {"cloth": "cloth", "flag": "cloth", "hull": "side"}):
            if right:
                o.data.flip_normals()
    sea()
    shoot(sc, "wreck_" + ("r" if right else "l"))


def swirl(res=1100, seed=4):
    """The whirlpool from straight above, x and y from -1 to 1: its colour and how much of it there is."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[-1:1:res * 1j, -1:1:res * 1j]
    rad, ang = np.hypot(x, y) + 1e-6, np.arctan2(y, x)
    turn = ang / math.tau + 0.95 * np.log(rad + 0.06)           # constant along an arm

    def noise(across, along, octaves=4):
        """Noise drawn out along the arms: `across` cells round the pool, `along` from its middle to its edge."""
        out, amp, total = 0.0, 1.0, 0.0
        for _ in range(octaves):
            g = rng.normal(size=(along + 2, across))
            u, v = (turn % 1.0) * across, np.clip(rad / 1.45, 0, 0.999) * along
            iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
            fu, fv = u - iu, v - iv
            fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
            w = lambda i, j: g[j, i % across]  # noqa: E731
            out = out + amp * ((w(iu, iv) * (1 - fu) + w(iu + 1, iv) * fu) * (1 - fv) + (w(iu, iv + 1) * (1 - fu) + w(iu + 1, iv + 1) * fu) * fv)
            total += amp * amp
            amp, across, along = amp * 0.62, across * 2, along * 2
        return out / math.sqrt(total)
    broad, fine, thin = noise(7, 3), noise(22, 4), noise(52, 5, 3)
    step = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))  # noqa: E731
    c = np.zeros((res, res, 3)) + np.array((16, 76, 160))
    mix = lambda c, colour, f: c * (1 - f[..., None]) + np.array(colour) * f[..., None]  # noqa: E731
    c = mix(c, (22, 58, 92), step(broad, 0.1, 1.0) * 0.9)
    c = mix(c, (34, 28, 112), step(-broad, 0.35, 1.3) * 0.85)
    c = mix(c, (52, 92, 190), step(fine, 0.35, 1.3) * 0.8)
    c = mix(c, (118, 100, 236), step(fine * 0.6 - broad * 0.6, 0.8, 1.6) * 0.7)
    c = mix(c, (18, 32, 70), step(0.30 - rad, 0.0, 0.28) * 0.85)
    c = mix(c, (206, 222, 244), step(thin, 0.9, 1.9) * (0.6 + 0.4 * step(rad, 0.2, 0.8)))
    edge = 1.0 - rad + 0.09 * fine + 0.12 * broad
    return c, step(edge, 0.0, 0.2) * step(1 - rad, 0.0, 0.08)


def pool(half, depth):
    """The funnel in the sea, `half` across, its picture on it."""
    colour, cover = swirl()
    res = colour.shape[0]
    im = bpy.data.images.new("pool", res, res, alpha=True, float_buffer=True)
    px = np.ones((res, res, 4), np.float32)
    px[..., :3], px[..., 3] = S.linear(colour), cover
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px.ravel())
    im.update()
    m = bpy.data.materials.new("m_pool")
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.45, 0.25
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.image = im
    t.links.new(tex.outputs[0], b.inputs["Base Color"])
    t.links.new(tex.outputs[1], b.inputs["Alpha"])
    bump, grey = t.nodes.new("ShaderNodeBump"), t.nodes.new("ShaderNodeRGBToBW")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.5, 0.25
    t.links.new(tex.outputs[0], grey.inputs[0])
    t.links.new(grey.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    n = 90
    verts = [(half * (2 * i / n - 1), half * (2 * j / n - 1), -depth * math.exp(-(math.hypot(2 * i / n - 1, 2 * j / n - 1) / 0.3) ** 2)) for j in range(n + 1) for i in range(n + 1)]
    me = bpy.data.meshes.new("pool")
    me.from_pydata(verts, [], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])
    me.shade_smooth()
    uv = me.uv_layers.new()
    for loop in me.loops:
        x, y, _ = verts[loop.vertex_index]
        uv.data[loop.index].uv = (x / half / 2 + 0.5, y / half / 2 + 0.5)
    me.materials.append(m)
    o = bpy.data.objects.new("pool", me)
    o.location.x = (31.5 - MIDDLE) / K
    bpy.context.scene.collection.objects.link(o)


def whirlpool():
    """GSHIPS 22: a mast with three torn sails going round in the maelstrom."""
    global KEEL
    KEEL = 37.4
    sc = scene(math.radians(19.5))
    pool(32.6 / K, 1.0)
    r = Side(False)
    broken(r, at(34.4, 40), at(19.2, 21.6), 0.15)
    for (x0, y0), (x1, y1), drop, seed in (((18.2, 25), (22, 22.6), (-0.12, 0, -0.42), 3), ((21.8, 29.4), (27.4, 24.8), (-0.25, 0, -0.95), 7), ((27, 36), (32.6, 31), (-0.25, 0, -1.0), 12)):
        a, b = at(x0, y0, 0.18), at(x1, y1, 0.18)
        r.spar(a, b, 0.045)
        rag(r, a.lerp(b, 0.05), b.lerp(a, 0.05), drop, seed, 0.45, (0.12, 0.3, 0))
    r.done(materials(), shifted(False), {"cloth": "cloth", "flag": "cloth", "hull": "side"})
    shoot(sc, "whirlpool")
    KEEL = 46.0


RIGS = {"fluyt": fluyt, "corvette": corvette, "brig": brig, "frigate": frigate, "galleon": galleon}


# --- The scene ---------------------------------------------------------------------------------------

def materials(h=None, bare=False):
    return {"cloth": Y.canvas((204, 203, 200), 0.2, 0.6) if bare else Y.canvas((250, 249, 245), 0.36, 0.22, 0.5), "flag": Y.canvas((236, 236, 234), 0.4, 0.2),
            "hull": side("m_side", h["bands"], h["warm"]) if h else Y.plain("m_side", (150, 98, 46), 0.4),
            "spar": Y.plain("m_spar", (98, 74, 46), 0.35, stretch=(1, 1, 0.3)), "rope": Y.plain("m_rope", (72, 62, 50), 0.2), "dark": Y.plain("m_dark", (16, 14, 13), 0.1),
            "lid": Y.plain("m_lid", (132, 82, 42), 0.35), "rail": Y.plain("m_rail", (52, 38, 26), 0.3), "gilt": Y.plain("m_gilt", (168, 134, 62), 0.3, 0.45, 0.4), "panel": Y.plain("m_panel", (92, 52, 28), 0.4), "deck": Y.plain("m_deck", (134, 92, 52), 0.3),
            "pane": Y.plain("m_pane", (44, 36, 30), 0.3), "wood": Y.plain("m_wood", (112, 74, 40), 0.4)}


def scene(up=ELEV):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
    sc.cycles.use_denoising = True
    sc.cycles.samples = SAMPLES
    r.film_transparent = True
    r.resolution_x, r.resolution_y = WIDE * SCALE, TALL * SCALE
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.78, 0.84, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    sc.world = w
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = WIDE / K
    # The frame's middle, seen a little from above; the sea's near edge stays on the keel's row.
    middle = Vector(((WIDE / 2 - MIDDLE) / K, 0, (KEEL - TALL / 2) / K / math.cos(up)))
    back = Vector((0, -math.cos(up), math.sin(up)))
    cam.location = middle + back * 40
    cam.rotation_euler = (-back).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    toward = Vector((-0.3, -0.9, 0.66))
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy, sun.data.angle, sun.data.color = 3.6, math.radians(3.0), (1.0, 0.96, 0.88)
    return sc


def sea():
    """What is under water is not seen."""
    me = bpy.data.meshes.new("cut")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("cut", me)
    bpy.context.scene.collection.objects.link(o)
    o.is_holdout = True
    for a in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(o, a, False)


def shoot(sc, name):
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name, flush=True)


def turned(right):
    """The ship's frame in the scene: seen from port with the bow to the left, or the mirror of that."""
    return Matrix.Diagonal((1 if right else -1, -1, 1, 1))


def shifted(right):
    """With the bow to the right the frame is mirrored about its own middle."""
    return Matrix.Translation(((WIDE / 2 - MIDDLE) * 2 / K if right else 0, 0, 0)) @ turned(right)


def finish(r, h, right):
    objs = r.done(materials(h, r.bare), shifted(right), {"cloth": "cloth", "flag": "cloth", "hull": "side"})
    if right:
        for o in objs:
            o.data.flip_normals()
    return objs


def ship(kind, right, bare):
    sc = scene()
    r = Side(bare)
    hull(r, HULLS[kind])
    RIGS[kind](r)
    finish(r, HULLS[kind], right)
    sea()
    shoot(sc, "%s_%s%s" % (kind, "r" if right else "l", "_bare" if bare else ""))


def main():
    os.makedirs(OUT, exist_ok=True)
    for what in opts.get("what", ",".join([*HULLS, "wreck", "whirlpool"])).split(","):
        if what == "whirlpool":
            whirlpool()
            continue
        for right in [c == "r" for c in opts.get("ways", "lr")]:
            if what == "wreck":
                wreck(right)
                continue
            for bare in [c == "1" for c in opts.get("bare", "01")]:
                ship(what, right, bare)


if __name__ == "__main__":
    main()
