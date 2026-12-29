"""The round screen for Grafikk: ny (PLAYER_CHANGE_SCREEN, RoundFlags): SBACK's three masts against the sea and the clouds, and
each nation's flag waving at the main mast's head, SANIMn's 204 x 252 at (241, 39) of the 640 x 480 screen, ten frames a second.

    Blender -b -P tools/comfyui/films_ny/round_flags.py -- OUT_DIR SKY TEX_DIR [back] [flags=1,2,...] [frames=0,5]
        [preview=N] [samples=64]

SKY is round_sky.py's picture, TEX_DIR round_designs.py's flags. back renders OUT_DIR/back.png (1280 x 960, no flag); flags
renders OUT_DIR/sanimN/NNN.png, the flag's place on the screen with a margin (FILM_RECT padded by PAD), for pack.py to cut
exactly, so the film's edge is the backdrop's own pixels; preview=N the whole screen with film N's flag (frames=, else 0).

Every mast, band, rope and plank stands where SBACK's is seen: places are the original screen's pixels and how far off the
thing is (`at`). The cloth is the original's own: its twelve films show one cloth waving, whose shape in all ten frames was
solved from them together (README.md, "The round screen's flags"); round_cloth.json has it as the control points of a cubic
B-spline, across x down points a frame, each x and y in tenths of a film's pixel and z towards us. It goes round in ten.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ship_kit as K  # noqa: E402
from ship_kit import M, O, Q, S, V  # noqa: E402

FILM_RECT = (241, 39, 204, 252)   # the original's, in screen pixels (x, y, w, h)
PAD = 16                          # render pixels round it, cut away by pack.py
FRAMES = 10
LATER = {6, 8, 9, 10, 11, 12}      # the films that begin a frame later in the wave
HORIZON, FOCUS = 760, 1538.0      # the render's row of the horizon and how many of its pixels a unit is a unit away
MAIN, LEFT, RIGHT = 30.0, 41.0, 19.0    # how far off the three masts stand
FLAG = 29.2
# How the original lights the cloth: from the upper left and a little behind it, as its folds' brightness told; x right, y down,
# z towards us.
SUN, SKY, LIT = (-0.496, -0.790, -0.362), (-0.441, -0.895, -0.073), (0.803, 1.049, 0.583)

EYE = None


def at(x, y, away):
    """The point that far off seen at a point of the original's screen."""
    return EYE.far(2 * x, 2 * y, away)


def wide(p, pixels):
    """Half of a width given in the original's pixels, at p."""
    return pixels / EYE.unit(p)


class Rigging(V.Parts):
    def pole(self, key, points, away, sides=28):
        """A round timber through points (x, y, width) of the screen."""
        ps = [at(x, y, away[i] if isinstance(away, (list, tuple)) else away) for i, (x, y, _) in enumerate(points)]
        self.tube(key, ps, [wide(p, w) for p, (_, _, w) in zip(ps, points)], sides)

    def line(self, a, b, away, width, key="hemp", sag=0.0):
        """A rope between two points of the screen."""
        far = away if isinstance(away, (list, tuple)) else (away, away)
        p, q = at(*a, far[0]), at(*b, far[1])
        n = 10 if sag else 1
        self.tube(key, [p.lerp(q, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], wide(p, width), 8)

    def laid(self, a, b, away, width, turn=1.5, key="hemp"):
        """A thick rope near enough for its three strands to be seen."""
        p, q = at(*a, away), at(*b, away)
        r, long = wide(p, width), (q - p).length
        d = (q - p).normalized()
        u = d.cross(Vector((0, 1, 0))).normalized()
        w = d.cross(u)
        n = int(long / (r * turn)) * 2
        for s in range(3):
            pts = [p.lerp(q, i / n) + (u * math.cos(math.tau * (i / n * long / (r * 7) + s / 3)) + w * math.sin(math.tau * (i / n * long / (r * 7) + s / 3))) * r * 0.55 for i in range(n + 1)]
            self.tube(key, pts, r * 0.56, 7)

    def band(self, key, x, y, width, high, away, lean=0.0, sides=36):
        """A ring round a mast: its middle on the screen, how wide and how high."""
        p = at(x, y, away)
        r, h = wide(p, width), wide(p, high)
        up = Vector((lean, 0, 1)).normalized()
        q = 0.16 * h
        self.tube(key, [p - up * h, p - up * (h - q), p + up * (h - q), p + up * h], [r * 0.985, r, r, r * 0.985], sides)

    def wound(self, x0, x1, y0, y1, width, away, turns, key="hemp"):
        """Rope wound round a mast from one height to another."""
        n = 26 * turns
        pts = []
        for i in range(n + 1):
            k = i / n
            c = at(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, away)
            r = wide(c, width)
            pts.append(c + Vector((math.cos(math.tau * k * turns), math.sin(math.tau * k * turns), 0)) * r)
        self.tube(key, pts, wide(pts[0], abs(y1 - y0) / turns * 1.12), 7)

    def cap(self, a, b, r, h, key="iron", n=20):
        """The iron cap that holds a topmast to the head of the mast below it: both of them stand in it."""
        a, b = Vector(a), Vector(b)
        d = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
        s = Vector((-d.y, d.x, 0))
        edge = lambda q: [a + (-d * math.sin(math.pi * k / n) + s * math.cos(math.pi * k / n)) * q for k in range(n + 1)] + \
            [b + (d * math.sin(math.pi * k / n) - s * math.cos(math.pi * k / n)) * q for k in range(n + 1)]  # noqa: E731
        rings = [(r * 0.96, -h), (r, -h * 0.86), (r, h * 0.86), (r * 0.96, h)]
        loop = [[p + Vector((0, 0, z)) for p in edge(q)] for q, z in rings]
        m = len(loop[0])
        self.add(key, [p for ring in loop for p in ring], [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(3) for i in range(m)])
        for ring in (loop[0], loop[3]):
            self.add(key + "_flat", ring, [tuple(range(m))])

    def plank(self, a, b, away, thick, deep=0.3, key="beam"):
        """A beam between two points of the screen, thick in the original's pixels, deep along the way we look."""
        far = away if isinstance(away, (list, tuple)) else (away, away)
        p, q = at(*a, far[0]), at(*b, far[1])
        d = (q - p).normalized()
        side = Vector((-d.y, d.x, 0)).normalized() * deep / 2
        up = d.cross(side).normalized() * wide(p, thick)
        if up.z < 0:
            up = -up
        vs = [e + side * s + up * t for e in (p, q) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            self.add(key, [vs[i] for i in f], [(0, 1, 2, 3)])

    def shrouds(self, heads, feet, away, rows, width, near=0.0):
        """Ropes from their heads on the screen to their feet, with ratlines at rows (left height, right height)."""
        far = (away, away - near)
        for a, b in zip(heads, feet):
            self.line(a, b, far, width, "shroud")
        on = lambda a, b, y: (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y)  # noqa: E731
        for l, r in rows:
            n = len(heads)
            pts = [on(heads[i], feet[i], l + (r - l) * i / (n - 1)) for i in range(n)]
            deep = [far[0] + (far[1] - far[0]) * (p[1] - heads[0][1]) / (feet[0][1] - heads[0][1]) for p in pts]
            for i in range(n - 1):
                self.line(pts[i], pts[i + 1], (deep[i], deep[i + 1]), width * 0.92, "ratline")
            out = [(pts[0][0] - 1.0, pts[0][1]), (pts[-1][0] + 1.0, pts[-1][1])]
            self.line(out[0], pts[0], deep[0], width, "ratline")
            self.line(out[1], pts[-1], deep[-1], width, "ratline")

    def top(self, x, away, rail, floor, foot):
        """The railed top round a mast: rail and floor (row, width), foot (row, width) of the timbers that bear it."""
        c = at(x, rail[0], away)
        n, ring = 40, lambda row, w: [Vector((at(x, row, away).x + math.cos(math.tau * k / 40) * wide(c, w), away + math.sin(math.tau * k / 40) * wide(c, w), at(x, row, away).z)) for k in range(41)]
        high, low, mid = ring(*rail), ring(*floor), ring((rail[0] * 0.45 + floor[0] * 0.55), rail[1] * 0.45 + floor[1] * 0.55)
        self.tube("rail", high, wide(c, 2.6), 10)
        self.tube("rail", low, wide(c, 2.6), 10)
        self.tube("rail", mid, wide(c, 1.5), 8)
        for k in range(0, n, 2):
            self.tube("rail", [low[k], low[k].lerp(high[k], 0.3), low[k].lerp(high[k], 0.7), high[k]], [wide(c, w) for w in (1.5, 2.6, 2.6, 1.5)], 8)
        self.add("beam", low[:-1], [tuple(range(n))])
        for y in (-0.5, 0.0, 0.5):
            for s in (-1, 1):
                a = at(x + s * floor[1] * 0.36, floor[0] + 1.5, away + y)
                b = at(x + s * foot[1] * 0.4, foot[0], away + y * 0.8)
                self.tube("beam", [a, b], wide(c, 7), 4)


def materials():
    wood = lambda name, colour, along, vary=0.62: Q.wood(colour, name, along=along, vary=vary, rough=0.75, shine=0.18, fine=1.5, wear=0.5)  # noqa: E731
    iron = lambda name: Q.simple((22, 20, 21), 0.5, 0.32, name, 0.45, 9.0, 0.35)  # noqa: E731
    hemp = lambda name, colour: Q.simple(colour, 0.9, 0.08, name, 0.4, 24.0, 0.3)  # noqa: E731
    return dict(mast=wood("m_mast", (74, 53, 29), "z"), near=wood("m_near_mast", (78, 55, 30), "z"), yard=wood("m_yard", (64, 48, 28), "x"), beam=wood("m_beam", (70, 54, 32), "x"),
                rail=wood("m_rail", (124, 98, 58), "x", 0.4), iron=iron("m_band"), iron_flat=iron("m_band_flat"), hemp=hemp("m_hemp", (150, 124, 78)), shroud=hemp("m_shroud", (112, 92, 58)),
                ratline=hemp("m_ratline", (138, 116, 74)), tar=hemp("m_tar", (34, 27, 20)), seize=hemp("m_seize", (108, 86, 52)), ring=Q.metal((96, 94, 92), 0.4, "m_ring", 0.3))


def loop(r, key, c, radius, thick, tip=(1, 0, 0)):
    """A ring of iron at c, seen from its side."""
    u, w = Vector(tip).normalized(), Vector((0, 0, 1))
    r.tube(key, [c + (u * math.cos(math.tau * k / 24) + w * math.sin(math.tau * k / 24)) * radius for k in range(25)], thick, 8)


def main_mast(r):
    d, t = MAIN, MAIN - 0.75
    r.pole("mast", [(222.5, 486, 19), (224.5, 420, 18.5), (226, 330, 18), (228, 250, 17), (229, 210, 16.5)], d)
    r.pole("mast", [(236, 303, 10.5), (237.4, 220, 9.6), (239.2, 120, 7.8), (240.4, 68, 6.4)], t)
    r.band("iron", 240.4, 67.5, 7.4, 9, t)
    loop(r, "ring", at(246.3, 66.5, t), wide(at(246, 66, t), 5.0), wide(at(246, 66, t), 1.5))
    r.cap(at(228.6, 213, d), at(237.6, 213, t), wide(at(229, 213, d), 20), wide(at(229, 213, d), 10.5))
    r.cap(at(227.6, 270.5, d), at(236.7, 270.5, t), wide(at(229, 270, d), 21), wide(at(229, 270, d), 11.5))
    for y, w, h in ((225, 18.6, 2.6), (243, 18.8, 2.6), (261.5, 19.2, 2.8), (282, 19.6, 4), (321, 19.8, 4), (360.5, 20.4, 4.4), (382, 20.8, 4.6), (461, 21, 4)):
        x = 228.8 - (y - 210) * 0.0235
        r.band("iron", x, y, w, h, d)
        for q in (-0.75, -0.25, 0.3, 0.8):
            a = math.pi * q / 2
            p = at(x, y, d)
            s = wide(p, w)
            r.tube("iron", [p + Vector((math.sin(a) * s, -math.cos(a) * s, 0)) * k for k in (0.98, 1.09)], wide(p, h * 0.75), 8)
    r.wound(226, 225.7, 330.5, 338, 19.4, d, 5, "seize")
    r.wound(225.3, 224.8, 364, 379, 19.8, d, 9, "seize")
    # The crosstrees.
    r.plank((190, 297.6), (257, 298.6), d + 0.9, 3.8, 0.34)
    r.plank((190.5, 302.6), (271, 301.4), d - 0.95, 4.0, 0.34)
    r.plank((212, 295.4), (246, 303.6), (d + 1.1, d - 1.2), 4.2, 0.3)
    r.plank((224, 294.6), (262, 301.2), (d + 1.1, d - 1.2), 4.2, 0.3)
    r.wound(236, 236, 296.5, 305, 13, t, 5, "tar")
    r.pole("tar", [(229.5, 302, 3), (229, 310, 9), (230, 318, 16)], d - 0.25)
    # The yard, slung before the mast.
    y0 = d - 0.62
    r.pole("yard", [(38, 333.6, 5), (62, 335.6, 6.4), (150, 341.6, 9), (205, 345.4, 11), (246, 348.3, 11.4), (307, 352, 8.4), (356, 355.3, 5.6), (371, 356.4, 3.6)], y0)
    for x, y, w, h in ((62, 335.8, 9.4, 11), (150, 341.8, 11.8, 12), (307, 352.2, 11, 9), (355, 355.4, 8.4, 7)):
        p = at(x, y, y0)
        s, long = wide(p, w), wide(p, h)
        way = (at(x + 10, y + 0.55, y0) - p).normalized()
        r.tube("iron", [p - way * long, p - way * long * 0.8, p + way * long * 0.8, p + way * long], [s * 0.96, s, s, s * 0.96], 24)
    for x in (229.5, 243.5):
        c = at(x, 347.2, y0)
        s = wide(c, 1)
        for k in (-1.3, 1.3):
            r.tube("hemp", [c + Vector(((k * 1.2 - 5 + 9 * math.cos(a)) * s, -math.cos(a) * 13.4 * s, math.sin(a) * 13.4 * s)) for a in np.linspace(-math.pi * 0.55, math.pi * 0.55, 20)], s * 1.5, 8)
        r.tube("hemp", [c + Vector((s * v, -4 * s, -13.8 * s)) for v in (-9, -3, 5)], s * 1.5, 8)
        r.tube("hemp", [c + Vector((s * v, -4 * s, 13.8 * s)) for v in (-9, -3, 4)], s * 1.4, 8)
    # Lifts, braces and stays.
    r.line((236, 303.5), (38.5, 333.2), (d - 0.95, y0), 2.7, "tar")
    r.line((246, 303.8), (369, 355.6), (d - 0.95, y0), 2.7, "tar")
    r.line((238.5, 303.5), (459, 482), (d - 1.0, d - 9), 1.8, "hemp")
    r.line((370, 356.4), (515, 482), (y0, d - 9), 1.7, "hemp")
    r.line((368.5, 357), (238, 482), (y0, d - 4), 1.5, "shroud")
    r.shrouds([(206.8 + 2.35 * i, 305 + i * 0.6) for i in range(5)], [(117 + 10.6 * i, 480) for i in range(5)], d - 0.2,
              [(354, 354.5), (366.5, 367), (379.5, 380), (393.5, 393.5), (407.5, 408), (423.5, 424), (440.5, 442), (457.5, 460.5), (475.5, 478.5)], 1.75, 4.0)
    r.shrouds([(234.4 + 2.0 * i, 317 - i * 1.2) for i in range(4)], [(265 + 13.6 * i, 480) for i in range(4)], d - 0.2,
              [(357, 356.5), (369.5, 369), (382.2, 382), (395, 395), (408, 408), (422, 422), (436.6, 436.6), (450.5, 452), (464.5, 467)], 1.75, 4.0)
    # The top, and what hangs under it.
    r.top(224, d, (418.4, 76), (436.4, 68), (447.5, 38))
    for i in range(5):
        r.line((203.6 + 2.2 * i, 446), (190.5 + 4.2 * i, 484), d, 1.5, "shroud")
        r.line((234.2 + 2.3 * i, 446), (234.5 + 4.8 * i, 484), d, 1.5, "shroud")


def left_mast(r):
    d, t = LEFT, LEFT - 0.75
    r.pole("mast", [(18.6, 488, 14.4), (24.5, 410, 14), (29.6, 336, 13), (32.2, 293, 12.4)], d)
    r.pole("mast", [(35.4, 362, 7.6), (39.6, 290, 7.0), (43.4, 225, 5.8), (46.8, 184, 5.0)], t)
    r.band("iron", 47.0, 182.4, 6.6, 8, t)
    r.cap(at(31.4, 294.6, d), at(39.3, 294.6, t), wide(at(32, 294, d), 14.5), wide(at(32, 294, d), 7.6))
    r.cap(at(29.4, 338, d), at(36.8, 338, t), wide(at(30, 338, d), 15), wide(at(30, 338, d), 7.4))
    for y, w, h in ((302, 14.2, 2.2), (317, 14.4, 2.4), (331, 14.6, 2.6), (377, 15, 3), (421, 15.4, 3), (466, 16, 3)):
        r.band("iron", 32.2 - (y - 293) * 0.0705, y, w, h, d, 0.06)
    r.wound(27, 26.6, 380, 387, 14.8, d, 5, "seize")
    r.wound(24.8, 23.8, 407, 419, 15, d, 8, "seize")
    r.plank((-6, 358.4), (52, 359.4), d + 0.9, 3.0, 0.34)
    r.plank((-4, 362), (64, 359.6), d - 0.95, 3.2, 0.34)
    r.wound(34, 34, 357, 364, 11, t, 4, "tar")
    y0 = d - 0.5
    r.pole("yard", [(-8, 395, 9), (40, 396.4, 8), (98, 396.4, 6), (148, 396.6, 4), (160, 396.8, 2.6)], y0, 20)
    for x, w, h in ((98, 7.6, 7), (147, 6, 5)):
        p = at(x, 396.5, y0)
        r.tube("iron", [p - Vector((wide(p, h), 0, 0)), p + Vector((wide(p, h), 0, 0))], wide(p, w), 20)
    for x in (27, 39):
        c = at(x, 396, y0)
        s = wide(c, 1)
        r.tube("hemp", [c + Vector((math.sin(a) * 2.4 * s, -math.cos(a) * 10 * s, math.sin(a) * 10 * s)) for a in np.linspace(-math.pi * 0.55, math.pi * 0.55, 18)], s * 1.3, 7)
    r.line((42, 362.6), (159.5, 396.6), (d - 0.95, y0), 2.1, "tar")
    r.line((32, 341), (-6, 380), (d - 0.95, y0), 2.0, "tar")
    r.line((30, 362), (-6, 370), (d - 0.95, y0), 2.0, "tar")
    r.line((36, 334), (55.5, 484), (d - 1.0, d - 5), 2.6, "hemp")
    r.line((32, 363), (121, 484), (d - 1.0, d - 8), 1.6, "hemp")
    r.line((159.5, 397), (90, 484), (y0, d - 8), 1.5, "shroud")
    for i in range(6):
        r.line((15 + 1.6 * i, 364), (-16 + 2.6 * i, 418), d - 0.2, 1.7, "shroud")
    r.shrouds([(35 + 1.3 * i, 372) for i in range(4)], [(64 + 7.2 * i, 484) for i in range(4)], d - 0.2,
              [(409, 410), (419, 420), (430, 431), (440, 441), (450, 452), (460.5, 463), (471, 474)], 1.4, 4.0)
    r.top(20.5, d, (448.6, 60), (461.6, 52), (470, 30))
    for i in range(4):
        r.line((3 + 2 * i, 469), (-5 + 3.4 * i, 486), d, 1.5, "shroud")
        r.line((30 + 2 * i, 469), (31 + 3.4 * i, 486), d, 1.5, "shroud")


def right_mast(r):
    d, t = RIGHT, RIGHT - 0.8
    r.pole("near", [(617, 490, 28), (608.5, 395, 27.4), (603.5, 330, 26.8), (598.6, 262, 26)], d, 40)
    r.pole("near", [(626.4, 392, 18), (619.6, 285, 16.6), (610, 150, 13.4), (599.2, 34, 10)], t, 32)
    r.band("iron", 598.4, 34.6, 13.4, 15.5, t, -0.09)
    loop(r, "ring", at(609.4, 32.6, t), wide(at(609, 32, t), 9.4), wide(at(609, 32, t), 2.2))
    r.cap(at(598.4, 257.5, d), at(616.8, 257.5, t), wide(at(598, 257, d), 34), wide(at(598, 257, d), 16.5), n=28)
    r.cap(at(604.4, 345, d), at(622.4, 345, t), wide(at(604, 345, d), 34), wide(at(604, 345, d), 13.5), n=28)
    for y, w, h in ((273.6, 28.6, 4.4), (302, 28.6, 4.6), (329.4, 29, 4.8), (361.4, 29.4, 5)):
        x = 598.6 + (y - 262) * 0.0745
        r.band("iron", x, y, w, h, d, -0.07)
        p = at(x, y, d)
        for a in (-1.35, -0.7, 0.1, 0.8):
            r.tube("iron", [p + Vector((math.sin(a), -math.cos(a), 0)) * wide(p, w) * k for k in (0.98, 1.1)], wide(p, h * 0.8), 10)
    r.laid((608.6, 36), (642, 384), t - 0.15, 3.6)
    # The platform on its trestles.
    r.plank((538, 391.2), (660, 390.4), d - 1.5, 4.6, 0.36)
    r.plank((560, 388.6), (660, 388.4), d + 1.1, 4.0, 0.36)
    r.plank((568, 389), (584, 393.4), (d + 1.3, d - 1.5), 5.0, 0.3)
    r.plank((618, 389), (634, 393.4), (d + 1.3, d - 1.5), 5.0, 0.3)
    r.plank((566, 396.4), (660, 396), d - 0.9, 6.4, 0.5)
    r.band("iron", 612, 425, 29, 4, d, -0.08)
    r.wound(613.5, 615, 438, 453, 30, d, 7, "hemp")
    for a, b in (((579, 399), (556.5, 471)), ((585, 399), (567.5, 471)), ((591, 399), (579, 471)), ((598, 399), (589.5, 468)), ((603, 399), (600, 470)), ((620, 399), (625, 452))):
        r.line(a, b, d - 0.9, 2.9, "hemp")
    r.line((561, 461.4), (600, 462.6), d - 0.9, 2.3, "hemp")
    r.line((621, 398), (640, 460), d - 1.2, 3.0, "tar")
    r.laid((619, 399), (468, 484), d - 1.7, 4.4, 1.5, "tar")
    # Its yard comes up from the left.
    y0 = d - 1.3
    r.pole("yard", [(500, 490.5, 14), (557, 477.4, 17), (610, 465, 19), (662, 453, 20)], (y0, y0, y0, y0), 32)
    p, way = at(557, 477.4, y0), (at(610, 465, y0) - at(557, 477.4, y0)).normalized()
    r.tube("iron", [p - way * wide(p, 17), p - way * wide(p, 14), p + way * wide(p, 14), p + way * wide(p, 17)], [wide(p, w) for w in (21, 22, 22, 21)], 28)
    for x, y in ((607, 466), (632, 460)):
        c = at(x, y, y0)
        s = wide(c, 1)
        r.tube("hemp", [c + Vector((math.sin(a) * 9 * s + abs(math.sin(a)) * 5 * s * (-1 if a < 0 else 1), -math.cos(a) * 21 * s, math.sin(a) * 21 * s)) for a in np.linspace(-math.pi * 0.55, math.pi * 0.5, 22)], s * 3.0, 9)
    r.line((596, 451), (640, 455.6), y0 - 0.5, 2.6, "hemp")


# --- The flag ------------------------------------------------------------------------------------------

def spline(points, count):
    """What each of so many control points weighs in at each of count places along an even cubic B-spline tied at its ends, and
    in its slope there."""
    knots = np.concatenate([[0] * 3, np.linspace(0, 1, points - 2), [1] * 3])
    u = np.clip(np.linspace(0, 1, count), 0, 1 - 1e-9)
    b = [np.where((u >= knots[i]) & (u < knots[i + 1]), 1.0, 0.0) for i in range(len(knots) - 1)]
    low = b
    for k in range(1, 4):
        low, b = b, [sum(w for w in ((u - knots[i]) / (knots[i + k] - knots[i]) * b[i] if knots[i + k] > knots[i] else 0.0,
                                     (knots[i + k + 1] - u) / (knots[i + k + 1] - knots[i + 1]) * b[i + 1] if knots[i + k + 1] > knots[i + 1] else 0.0)) + np.zeros_like(u) for i in range(len(b) - 1)]
    slope = [sum(w for w in (3 / (knots[i + 3] - knots[i]) * low[i] if knots[i + 3] > knots[i] else 0.0, -3 / (knots[i + 4] - knots[i + 1]) * low[i + 1] if knots[i + 4] > knots[i + 1] else 0.0)) + np.zeros_like(u) for i in range(points)]
    return np.stack(b, 1), np.stack(slope, 1)


class Flag:
    ACROSS, DOWN = 193, 129

    def __init__(self):
        net = json.load(open(os.path.join(HERE, "round_cloth.json")))
        c = np.array(net["frames"], float).reshape(FRAMES, net["down"], net["across"], 3) / 10
        (bu, su), (bv, sv) = spline(net["across"], self.ACROSS), spline(net["down"], self.DOWN)
        lay = lambda v, u: np.einsum("vj,tjic,ui->tvuc", v, c, u)  # noqa: E731
        self.p, du, dv = lay(bv, bu), lay(bv, su), lay(sv, bu)
        self.p[..., 0] = 14 + (self.p[..., 0] - 14) * 0.985        # its fly just inside the film, whose edge the original's touches
        n = np.cross(du, dv)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        toward, up = n @ np.array(SUN), n @ np.array(SKY)
        self.light = LIT[0] + LIT[1] * toward / (1 + np.exp(-12 * toward)) + LIT[2] * up
        w, h = self.ACROSS, self.DOWN
        i = np.arange((h - 1) * w).reshape(h - 1, w)[:, :-1].ravel()
        me = bpy.data.meshes.new("flag")
        me.from_pydata(self.places(0).tolist(), [], np.stack([i, i + w, i + w + 1, i + 1], -1).tolist())
        grid = np.stack(np.meshgrid(np.linspace(0, 1, w), np.linspace(1, 0, h)), -1).reshape(-1, 2)
        uv = me.uv_layers.new(name="UVMap")
        loops = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", loops)
        uv.data.foreach_set("uv", grid[loops].ravel().astype(np.float32))
        me.attributes.new("light", "FLOAT", "POINT")
        me.shade_smooth()
        self.o = bpy.data.objects.new("flag", me)
        bpy.context.scene.collection.objects.link(self.o)
        self.o.visible_shadow = self.o.visible_diffuse = self.o.visible_glossy = False
        self.to(0)

    def places(self, k):
        x, y, z = self.p[k].reshape(-1, 3).T
        away = FLAG - z / (FOCUS / 2 / FLAG)
        x, y = 2 * (FILM_RECT[0] + x), 2 * (FILM_RECT[1] + y)
        ray = np.array(EYE.turned) @ np.stack([(x - K.W / 2) / FOCUS, (K.H / 2 - y) / FOCUS, -np.ones_like(x)])
        return (np.array(EYE.at)[:, None] + ray * (away / ray[1])).T

    def seen(self, u, v):
        """Where a point of the cloth is on the original's screen, frame by frame."""
        return [(FILM_RECT[0] + p[0], FILM_RECT[1] + p[1]) for p in self.p[:, round(v * (self.DOWN - 1)), round(u * (self.ACROSS - 1))]]

    def to(self, k):
        self.o.data.vertices.foreach_set("co", self.places(k).ravel().astype(np.float32))
        self.o.data.attributes["light"].data.foreach_set("value", self.light[k].ravel().astype(np.float32))
        self.o.data.update()

    def wear(self, path):
        """Dresses it in a design. Its light is the original's and multiplies the colours as they are shown, as there."""
        n = S.Net.__new__(S.Net)
        n.m = bpy.data.materials.new("cloth")
        n.m.use_nodes = True
        n.t = n.m.node_tree
        n.t.nodes.clear()
        uv = n.node("TexCoord").outputs["UV"]
        t = n.node("TexImage", uv)
        t.image = bpy.data.images.load(path, check_existing=False)
        t.image.colorspace_settings.name = "Non-Color"
        t.interpolation = "Cubic"
        light = n.node("Attribute", attribute_name="light").outputs["Fac"]
        weave = n.math("ADD", n.noise(uv, 1.0, 3, 0.7, (60.0, 620.0, 1.0)), n.noise(uv, 1.0, 3, 0.7, (900.0, 40.0, 1.0)))
        worn = n.noise(uv, 5.0, 5, 0.6)
        c = n.times(t.outputs[0], n.math("MULTIPLY", light, n.math("MULTIPLY", n.span(weave, 0.7, 1.3, 0.9, 1.1), n.span(worn, 0.3, 0.7, 0.95, 1.05))))
        shown = n.node("Gamma", c, 2.2).outputs[0]
        n.t.links.new(n.node("Emission", shown, 1.0).outputs[0], n.node("OutputMaterial").inputs["Surface"])
        self.o.data.materials.clear()
        self.o.data.materials.append(n.m)


def lashings(flag, wear):
    """The ropes that hold the flag, one set a frame: from the ring at the masthead, and down to the crosstrees."""
    sets = []
    for k in range(FRAMES):
        r = Rigging()
        head, foot = flag.seen(26 / 720, 22 / 480)[k], flag.seen(20 / 720, 460 / 480)[k]
        r.line((245.4, 68), head, (MAIN - 0.75, FLAG - 0.05), 1.7, "hemp")
        r.line(foot, (243.4, 299), (FLAG - 0.05, MAIN - 0.75), 1.9, "tar")
        sets.append(r.done(wear, K.Matrix.Identity(4), {}))
    return sets


# --- The scene -----------------------------------------------------------------------------------------

def toned(material, stops, much):
    """The sea drawn towards the colours the original's has at its rows."""
    n = S.Net.__new__(S.Net)
    n.m, n.t = material, material.node_tree
    out = n.t.nodes["Material Output"]
    was = out.inputs["Surface"].links[0].from_socket
    row = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.node("SeparateXYZ", n.node("TexCoord").outputs["Window"]).outputs[1]), 480.0)
    far = n.node("CameraData").outputs["View Distance"]
    x, _, _ = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Position"]).outputs[:3]
    lanes = lambda a, b, q: n.noise(n.node("CombineXYZ", n.math("MULTIPLY", n.math("DIVIDE", x, far), a), n.math("MULTIPLY", n.math("LOGARITHM", far, math.e), b), q).outputs[0], 1.0, 5, 0.62)  # noqa: E731
    patch = n.math("ADD", n.math("MULTIPLY", lanes(9.0, 9.0, 3.0), 0.55), n.math("MULTIPLY", lanes(26.0, 30.0, 9.0), 0.45))
    c = n.times(K.ramp(n, row, stops), n.span(patch, 0.36, 0.52, 0.5, 1.05))
    c = n.mix(n.span(patch, 0.5, 0.66, 0.0, 0.62), c, S.lin(168, 194, 224))
    n.t.links.new(n.node("MixShader", much, was, n.node("Emission", c, 1.0).outputs[0]).outputs[0], out.inputs["Surface"])


def heavens(path):
    n, px, py = K.world()
    t = n.node("TexImage", n.node("CombineXYZ", n.math("DIVIDE", px, K.W), n.math("SUBTRACT", 1.0, n.math("DIVIDE", py, 768.0)), 0.0).outputs[0])
    t.image, t.extension, t.interpolation = bpy.data.images.load(os.path.abspath(path)), "EXTEND", "Cubic"
    K.behind(n, t.outputs[0], (150, 176, 210), (64, 100, 168), 0.8)


def build(sky):
    global EYE
    EYE = K.Eye((0, 0, 26.0), FOCUS, HORIZON)
    heavens(sky)
    K.sun((-0.62, -0.42, 0.72), 3.4, (255, 240, 214), 1.0)
    sea = O.sea(EYE.o, [], (6, 48, 104), (34, 108, 174), (178, 200, 224), [O.Tile(150.0, 11.0, 84, 0.5, 1), O.Tile(61.0, 4.2, 100, 0.2, 2)], 14.0, haze_from=8, haze_reach=50, haze_most=0.85, crest=(140, 182, 226), swell=4.0)
    toned(sea.active_material, [(379, (178, 198, 222)), (388, (152, 180, 214)), (400, (112, 152, 204)), (420, (72, 128, 188)), (446, (38, 101, 170)), (480, (16, 78, 146))], 0.7)
    r = Rigging()
    for mast in (left_mast, main_mast, right_mast):
        mast(r)
    wear = materials()
    r.done(wear, K.Matrix.Identity(4), {})
    return wear


def border(sc):
    x, y, w, h = [2 * v for v in FILM_RECT]
    sc.render.use_border, sc.render.use_crop_to_border = True, False
    sc.render.border_min_x, sc.render.border_max_x = (x - PAD) / K.W, (x + w + PAD) / K.W
    sc.render.border_min_y, sc.render.border_max_y = 1 - (y + h + PAD) / K.H, 1 - (y - PAD) / K.H


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, sky, designs = (os.path.abspath(a) for a in argv[:3])
    opts, words = dict(a.split("=", 1) for a in argv[3:] if "=" in a), {a for a in argv[3:] if "=" not in a}
    M.reset()
    wear = build(sky)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising = int(opts.get("samples", 64)), True
    sc.render.resolution_x, sc.render.resolution_y = K.W, K.H
    sc.view_settings.view_transform = "Standard"
    flag = Flag()
    ropes = lashings(flag, wear)

    def shot(path, k, waving=True):
        flag.to(k)
        flag.o.hide_render = not waving
        for i, objs in enumerate(ropes):
            for o in objs:
                o.hide_render = i != k or (not waving and o.name.startswith("hemp"))
        sc.render.filepath = os.path.join(out, path)
        bpy.ops.render.render(write_still=True)
        print("RENDERED", path, flush=True)

    if "back" in words:
        shot("back.png", 0, False)
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    if "preview" in opts:
        flag.wear(os.path.join(designs, "sanim%s.png" % opts["preview"]))
        for k in only or [0]:
            shot("preview_%s_%d.png" % (opts["preview"], k), k)
    if opts.get("flags"):
        border(sc)
        for n in opts["flags"].split(","):
            flag.wear(os.path.join(designs, "sanim%s.png" % n))
            for k in only or range(FRAMES):
                shot("sanim%s/%03d.png" % (n, k), (k + (int(n) in LATER)) % FRAMES)


if __name__ == "__main__":
    main()
