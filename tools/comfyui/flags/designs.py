"""The nations' flags as flat designs, drawn in code from the original frames (GFLAGS, XFLAGS2 and
the Baltic set: assets/ui/flags*.png), for the low-poly cloth that flag_render.py renders.

Every design is 4:3 on a 120 x 90 grid (y down), the cloth's whole face, drawn at TEX_W x TEX_H
pixels (supersampled) with clean edges: the originals are already waving and shaded, so nothing is
taken from their pixels but the layout, the charges and the colours.

    PYTHON -I tools/comfyui/flags/designs.py OUT.png      # every design side by side, for a look

`texture(name, small)` gives one design; a name is a nation (england, france, castile, portugal,
sweden, denmark, hanse, montague, kreuzheim, espinoza, vabblargers), pirates or neutral, with
"_grey" for the grey frame of a nation out of play, or "pirates+<nation>[_grey]" for the pirates'
flag with a master's flag in its canton. `small` picks the small sheet's layout where the original's
small frame differs from its large one (France's 4 x 3 lilies, the neutral cross).
"""
import math
import re
import sys

import cv2
import numpy as np

GW, GH = 120.0, 90.0       # the design grid
TEX_W, TEX_H = 1200, 900   # the texture
SS = 2                     # supersampling while drawing
PX = TEX_W / GW * SS       # canvas pixels per grid unit


def rgb(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# The originals' colours (their small frames, which are flat), a little cleaned up.
WHITE = rgb("f2f0ea")
RED = rgb("c81414")       # England's cross, ea0000 in the small frame, deeper in the large
BLUE_FR = rgb("1e2a9e")   # France 181899
GOLD = rgb("e8c032")      # the lilies, castles, suns: bea514 .. ffc228
GOLD_DARK = rgb("8a5e10")
ORANGE = rgb("c27500")
RED_CAST = rgb("b80c0c")  # Castile and Portugal aa0000
BLUE_GATE = rgb("2a44c4")
BLUE_PT = rgb("2032b0")   # the quinas
INK = rgb("201812")       # the charges' outline
BLACK = rgb("1c1c1e")     # the pirates' flag 202020
BONE = rgb("dcd6c6")
BONE_DARK = rgb("6e6858")
STEEL = rgb("cdd2d8")
STEEL_DARK = rgb("6c7480")
BRASS = rgb("c49a44")
GRIP = rgb("6a4422")
BLUE_N = rgb("5a4ee0")    # the neutral cross 7561fa
N_INK = rgb("2c2e2e")
BLUE_SE = rgb("1a5eaa")   # Sweden 1861ae
YELLOW_SE = rgb("f4c424")
RED_DK = rgb("c00c18")    # Denmark b60404 / aa0000
RED_HANSE = rgb("c01e12") # b62010
RING = rgb("d8d8d4")
HULL = rgb("c8c6c0")
MAST = rgb("5a4a3a")
BLUE_MO = rgb("2e5688")   # Montague 2c5071
RAY_RED = rgb("c4401a")
BLUE_KR = rgb("4668b8")   # Kreuzheim 4469ba
YELLOW_KR = rgb("f8c22c")
GOLD_KR = rgb("b89a18")
RED_ES = rgb("bc0a0a")    # Espinoza b60404
YELLOW_ES = rgb("eed818")
GREEN_ES = rgb("2a8c1c")  # 0caa00 / 486d1c
GREEN_VA = rgb("46a226")  # vabbLargers 44a124
FACE = rgb("9a5a10")

NATIONS = ["england", "france", "castile", "portugal", "sweden", "denmark", "hanse",
           "montague", "kreuzheim", "espinoza", "vabblargers"]


# ---------------------------------------------------------------- drawing

class Canvas:
    def __init__(self, fill):
        self.img = np.zeros((int(TEX_H * SS), int(TEX_W * SS), 3), np.float32)
        self.img[:] = fill

    def _pts(self, pts):
        return np.round(np.asarray(pts, np.float64) * PX * 16).astype(np.int32).reshape(-1, 1, 2)

    def poly(self, polys, colour):
        # one call each: fillPoly fills several polygons even-odd, and the charges' parts overlap
        for p in polys:
            cv2.fillPoly(self.img, [self._pts(p)], colour, cv2.LINE_8, 4)

    def stroke(self, polys, width, colour, closed=True):
        t = max(1, int(round(width * PX)))
        for p in polys:
            cv2.polylines(self.img, [self._pts(p)], closed, colour, t, cv2.LINE_8, 4)
        # round joins and caps
        r = width * PX / 2
        if r >= 1.5:
            for p in polys:
                for x, y in np.asarray(p):
                    cv2.circle(self.img, (int(round(x * PX * 16)), int(round(y * PX * 16))),
                               int(round(r * 16)), colour, -1, cv2.LINE_8, 4)

    def rect(self, x0, y0, x1, y1, colour):
        self.poly([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]], colour)

    def charge(self, polys, fill, ink=INK, width=1.0):
        """A shape with a dark outline round it (outline first, then the fill over its inner half)."""
        if ink is not None and width > 0:
            self.stroke(polys, width, ink)
        self.poly(polys, fill)

    def result(self):
        return cv2.resize(self.img, (TEX_W, TEX_H), interpolation=cv2.INTER_AREA)


def path(d, steps=14):
    """An SVG path (absolute M, L, H, V, C, Q, Z) as a list of polylines."""
    toks = re.findall(r"[MLHVCQZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
    polys, cur, i, cmd = [], [], 0, None
    pos = (0.0, 0.0)

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        if re.match(r"[A-Z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd == "Z":
                if cur:
                    polys.append(cur)
                cur = []
                continue
        if cmd == "M":
            if cur:
                polys.append(cur)
            pos = (num(), num())
            cur = [pos]
            cmd = "L"
        elif cmd == "L":
            pos = (num(), num())
            cur.append(pos)
        elif cmd == "H":
            pos = (num(), pos[1])
            cur.append(pos)
        elif cmd == "V":
            pos = (pos[0], num())
            cur.append(pos)
        elif cmd == "C":
            p1, p2, p3 = (num(), num()), (num(), num()), (num(), num())
            p0 = pos
            for k in range(1, steps + 1):
                t = k / steps
                a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
                cur.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0],
                            a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
            pos = p3
        elif cmd == "Q":
            p1, p2 = (num(), num()), (num(), num())
            p0 = pos
            for k in range(1, steps + 1):
                t = k / steps
                a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
                cur.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
            pos = p2
        else:
            raise ValueError(d)
    if cur:
        polys.append(cur)
    return [np.asarray(p, np.float64) for p in polys]


def place(polys, at, scale, rot=0.0, flip=False):
    """Local shapes (about 0, 0) scaled (a number or (sx, sy)), mirrored in x, turned by rot
    degrees (clockwise on the picture) and moved to `at`."""
    sx, sy = (scale, scale) if np.isscalar(scale) else scale
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for p in polys:
        p = np.asarray(p, np.float64).copy()
        if flip:
            p[:, 0] = -p[:, 0]
        p = p * (sx, sy)
        p = np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c], 1)
        out.append(p + at)
    return out


def ellipse(cx, cy, rx, ry, n=48, rot=0.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    p = np.stack([rx * np.cos(a), ry * np.sin(a)], 1)
    return place([p], (cx, cy), 1.0, rot)


def rect(x0, y0, x1, y1):
    return [np.asarray([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], np.float64)]


# ---------------------------------------------------------------- charges (local, about 0, 0)

FLEUR = (path("M -0.24 0.14 C -0.46 -0.25 -0.2 -0.68 0 -1 C 0.2 -0.68 0.46 -0.25 0.24 0.14 Z")
         + path("M -0.2 0.14 C -0.3 -0.4 -0.95 -0.58 -0.94 -0.08 C -0.93 0.08 -0.84 0.18 -0.7 0.24 "
                "C -0.8 0.04 -0.74 -0.24 -0.54 -0.24 C -0.38 -0.24 -0.3 -0.06 -0.3 0.14 Z")
         + path("M 0.2 0.14 C 0.3 -0.4 0.95 -0.58 0.94 -0.08 C 0.93 0.08 0.84 0.18 0.7 0.24 "
                "C 0.8 0.04 0.74 -0.24 0.54 -0.24 C 0.38 -0.24 0.3 -0.06 0.3 0.14 Z")
         + rect(-0.46, 0.1, 0.46, 0.3)
         + path("M -0.16 0.3 C -0.18 0.52 -0.06 0.76 0 0.98 C 0.06 0.76 0.18 0.52 0.16 0.3 Z")
         + path("M -0.1 0.3 C -0.3 0.36 -0.5 0.48 -0.56 0.74 C -0.36 0.64 -0.22 0.52 -0.04 0.44 Z")
         + path("M 0.1 0.3 C 0.3 0.36 0.5 0.48 0.56 0.74 C 0.36 0.64 0.22 0.52 0.04 0.44 Z"))


def castle_parts():
    """Castile's (and Portugal's) castle: three crenellated towers on a wall, in -1..1."""
    body = (rect(-0.8, -0.05, 0.8, 0.88) + rect(-0.92, -0.42, -0.5, 0.88) + rect(0.5, -0.42, 0.92, 0.88)
            + rect(-0.32, -0.72, 0.32, 0.0) + rect(-0.98, 0.8, 0.98, 1.0))
    for x0 in (-0.92, -0.76, -0.6):
        body += rect(x0, -0.6, x0 + 0.1, -0.4)
        body += rect(-x0 - 0.1, -0.6, -x0, -0.4)
    for x0 in (-0.32, -0.06, 0.2):
        body += rect(x0, -0.9, x0 + 0.12, -0.7)
    for x0 in (-0.46, 0.36):
        body += rect(x0, -0.16, x0 + 0.1, -0.03)
    openings = (path("M -0.2 0.88 L -0.2 0.52 Q -0.2 0.34 0 0.34 Q 0.2 0.34 0.2 0.52 L 0.2 0.88 Z")
                + rect(-0.08, -0.52, 0.08, -0.26) + rect(-0.76, -0.24, -0.64, -0.04)
                + rect(0.64, -0.24, 0.76, -0.04))
    return body, openings


def draw_castle(cv, at, size, fill=GOLD, gate=BLUE_GATE, ink=INK, width=0.9):
    body, openings = castle_parts()
    body, openings = place(body, at, size), place(openings, at, size)
    cv.stroke(body, width, ink)
    cv.poly(body, fill)
    # masonry: a darker course line across the wall and towers
    for yy in (0.3, 0.6):
        cv.stroke(place([np.asarray([(-0.78, yy), (-0.22, yy)]), np.asarray([(0.22, yy), (0.78, yy)])], at, size),
                  width * 0.45, GOLD_DARK, closed=False)
    cv.poly(openings, gate)


# The lion rampant, facing the hoist, on a 100 x 120 grid, drawn by hand after the original's (its
# 10 x 12 pixels show a crowned red lion rearing to the hoist): overlapping parts, outlined together.
LION_PARTS = [
    # the standing hind leg
    [(52, 88), (66, 90), (62, 103), (55, 111), (56, 117), (46, 119), (42, 121), (40, 118), (36, 119),
     (38, 115), (44, 112), (50, 103)],
    # the raised hind leg
    [(56, 78), (46, 92), (32, 97), (20, 99), (13, 96), (14, 100), (9, 102), (14, 104), (12, 107),
     (22, 106), (36, 103), (54, 97)],
    # the haunch and the torso
    ellipse(58, 86, 13, 13)[0],
    ellipse(47, 64, 17, 30, 48, rot=-22)[0],
    # the upper foreleg
    [(38, 42), (26, 39), (14, 36), (9, 32), (3, 30), (6, 34), (0, 36), (6, 38), (2, 42), (10, 41),
     (16, 43), (26, 47), (38, 52)],
    # the lower foreleg
    [(40, 56), (26, 59), (14, 60), (8, 58), (2, 59), (6, 62), (1, 65), (8, 66), (5, 70), (14, 68),
     (26, 67), (42, 66)],
    # the mane
    [(32, 7), (41, 3), (44, 8), (51, 7), (50, 13), (57, 15), (52, 20), (59, 24), (52, 27), (57, 33),
     (49, 34), (51, 41), (40, 42), (29, 30), (28, 12)],
    # the head, its jaws open
    [(40, 12), (32, 8), (24, 10), (16, 14), (10, 16), (8, 20), (14, 22.5), (21, 24.5), (12, 27),
     (11, 30), (16, 31), (26, 33), (38, 30)],
]
LION_TAIL = path("M 64 86 C 82 92 90 76 83 63 C 77 51 80 41 88 35")
LION_TUFT = [(83, 38), (85, 27), (89, 32), (92, 21), (95, 31), (101, 27), (96, 36), (90, 41)]
LION_CROWN = [(27, 9), (25, 0), (30, 4), (34, -2), (38, 3), (43, 0), (42, 9), (34, 7)]


def draw_lion(cv, at, height, flip=False, fill=RED_CAST, ink=INK):
    s = height / 122.0
    to = lambda polys: place([np.asarray(p, np.float64) - (50, 60) for p in polys], at, s, flip=flip)
    body = to(LION_PARTS + [LION_TUFT])
    tail = to(LION_TAIL)
    tail_w = 5.0 * s
    cv.stroke(body, 0.9, ink)
    cv.stroke(tail, tail_w + 0.9, ink, closed=False)
    cv.stroke(tail, tail_w, fill, closed=False)
    cv.poly(body, fill)
    crown = to([LION_CROWN])
    cv.stroke(crown, 0.6, ink)
    cv.poly(crown, GOLD)
    cv.poly(to(ellipse(22, 16, 2.2, 1.9)), ink)
    # the tongue, langued azure as the arms have it
    cv.poly(to([[(19, 25), (8, 24.5), (4, 26.5), (9, 27)]]), BLUE_GATE)
    # the claws and the mane's locks, a few dark lines
    cv.stroke(to([[(46, 14), (40, 20)], [(50, 24), (42, 28)], [(48, 33), (40, 36)]]), 0.45, ink, closed=False)


def draw_quina(cv, at, size):
    shield = path("M -0.8 -0.9 L 0.8 -0.9 L 0.8 0.2 Q 0.8 0.78 0 1 Q -0.8 0.78 -0.8 0.2 Z")
    cv.charge(place(shield, at, size), BLUE_PT, INK, 0.7)
    for x, y in ((-0.36, -0.48), (0.36, -0.48), (0, -0.06), (-0.36, 0.36), (0.36, 0.36)):
        cv.poly(ellipse(at[0] + x * size[0], at[1] + y * size[1], 0.15 * size[0], 0.15 * size[0] * 1.05), WHITE)


SKULL = (lambda: [np.asarray([(50 + 38 * math.cos(math.radians(a)), 40 + 36 * math.sin(math.radians(a)))
                              for a in range(155, 386, 10)]
                             + [(80, 64), (72, 70), (70, 82), (64, 96), (36, 96), (30, 82), (28, 70), (20, 64)],
                             np.float64)])()


def draw_skull(cv, at, width):
    s = width / 100.0
    to = lambda polys: place([np.asarray(p, np.float64) - (50, 50) for p in polys], at, s)
    cv.charge(to(SKULL), BONE, BONE_DARK, 1.0)
    for cx in (34, 66):
        cv.poly(to(ellipse(cx, 52, 11, 9.5, rot=(-12 if cx < 50 else 12))), BLACK)
    cv.poly(to([[(50, 61), (43, 74), (50, 72), (57, 74)]]), BLACK)
    cv.stroke(to([[(35, 84), (65, 84)]]), 0.55, BLACK, closed=False)
    for x in (40, 45, 50, 55, 60):
        cv.stroke(to([[(x, 79), (x, 92)]]), 0.45, BLACK, closed=False)


def cutlass():
    """A cutlass along +x, the hilt about 0, the blade from 0 to 100, curving to -y."""
    back, edge = [], []
    for k in range(0, 41):
        t = k / 40
        yb = -16 * t * t - 3
        w = (8 + 4 * math.sin(math.pi * t)) * min(1.0, (1 - t) / 0.2)
        back.append((100 * t, yb))
        edge.append((100 * t, yb + w))
    blade = [np.asarray(back + edge[::-1], np.float64)]
    fuller = [np.asarray([(100 * t, -16 * t * t - 1) for t in np.linspace(0.02, 0.7, 12)], np.float64)]
    guard = rect(-3, -11, 3, 12)
    grip = rect(-20, -3.5, -3, 3.5)
    pommel = ellipse(-23, 0, 4.5, 4.5)
    bow = path("M 1 12 Q -12 22 -26 5")
    return blade, fuller, guard, grip, pommel, bow


def draw_cutlass(cv, hilt, tip, flip=False):
    hilt, tip = np.asarray(hilt, np.float64), np.asarray(tip, np.float64)
    d = tip - hilt
    s = np.linalg.norm(d) / 100.0
    rot = math.degrees(math.atan2(d[1], d[0]))
    sc = (s, -s) if flip else (s, s)
    blade, fuller, guard, grip, pommel, bow = cutlass()
    to = lambda polys: place(polys, hilt, sc, rot)
    cv.charge(to(blade), STEEL, INK, 0.9)
    cv.stroke(to(fuller), 0.4, STEEL_DARK, closed=False)
    cv.charge(to(grip), GRIP, INK, 0.7)
    cv.charge(to(guard), BRASS, INK, 0.7)
    cv.charge(to(pommel), BRASS, INK, 0.7)


def draw_bone(cv, a, b, thick):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    d = b - a
    rot = math.degrees(math.atan2(d[1], d[0]))
    half = np.linalg.norm(d) / 2
    mid = (a + b) / 2
    shaft = place(rect(-half * 0.86, -thick / 2, half * 0.86, thick / 2), mid, 1.0, rot)
    knobs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            knobs += place(ellipse(sx * half * 0.9, sy * thick * 0.55, thick * 0.75, thick * 0.75), mid, 1.0, rot)
    cv.stroke(shaft + knobs, 1.0, BONE_DARK)
    cv.poly(shaft + knobs, BONE)


def draw_sun(cv, at, r_disc, r_long, r_short, rays=16, ray_cols=(GOLD, RAY_RED), disc=GOLD,
             centre=None, face=False):
    cx, cy = at
    polys_by_col = {0: [], 1: []}
    for i in range(rays):
        a = 2 * math.pi * i / rays - math.pi / 2
        r1 = r_long if i % 2 == 0 else r_short
        h = math.pi / rays * 1.0
        p = [(cx + r_disc * 0.9 * math.cos(a - h), cy + r_disc * 0.9 * math.sin(a - h)),
             (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
             (cx + r_disc * 0.9 * math.cos(a + h), cy + r_disc * 0.9 * math.sin(a + h))]
        polys_by_col[i % 2].append(np.asarray(p))
    for k in (1, 0):
        cv.charge(polys_by_col[k], ray_cols[k], INK, 0.6)
    cv.charge(ellipse(cx, cy, r_disc, r_disc, 64), disc, INK, 0.7)
    if centre is not None:
        cv.poly(ellipse(cx, cy, r_disc * 0.5, r_disc * 0.5, 48), centre)
    if face:
        r = r_disc
        for sx in (-1, 1):
            cv.poly(ellipse(cx + sx * 0.36 * r, cy - 0.18 * r, 0.11 * r, 0.08 * r), FACE)
            cv.stroke([np.asarray([(cx + sx * 0.22 * r, cy - 0.36 * r), (cx + sx * 0.5 * r, cy - 0.34 * r)])],
                      0.35, FACE, closed=False)
        cv.stroke([np.asarray([(cx, cy - 0.12 * r), (cx - 0.07 * r, cy + 0.14 * r), (cx + 0.05 * r, cy + 0.17 * r)])],
                  0.35, FACE, closed=False)
        mouth = [np.asarray([(cx + 0.32 * r * math.cos(t), cy + 0.2 * r + 0.2 * r * math.sin(t))
                             for t in np.linspace(0.25, math.pi - 0.25, 12)])]
        cv.stroke(mouth, 0.4, FACE, closed=False)


def greek_cross(at, size):
    a = size / 2
    w = size * 0.17
    return place([np.asarray([(-w, -a), (w, -a), (w, -w), (a, -w), (a, w), (w, w), (w, a),
                              (-w, a), (-w, w), (-a, w), (-a, -w), (-w, -w)], np.float64)], at, 1.0)


def letter_n(at, w, h):
    x0, y0 = at[0] - w / 2, at[1] - h / 2
    s = w * 0.28
    return [np.asarray([(x0, y0), (x0 + s, y0), (x0 + w - s, y0 + h * 0.68), (x0 + w - s, y0),
                        (x0 + w, y0), (x0 + w, y0 + h), (x0 + w - s, y0 + h), (x0 + s, y0 + h * 0.32),
                        (x0 + s, y0 + h), (x0, y0 + h)], np.float64)]


def cog(at, size):
    """The Hanse's cog: hull, mast, sail and pennant, in -1..1."""
    hull = path("M -0.82 0.02 L -0.54 0.02 L -0.52 0.18 L 0.5 0.18 L 0.54 0.02 L 0.84 0.02 L 0.76 0.28 "
                "Q 0.58 0.7 0.26 0.74 L -0.26 0.74 Q -0.6 0.7 -0.76 0.28 Z")
    mast = rect(-0.03, -0.8, 0.03, 0.2)
    sail = path("M -0.3 -0.62 Q 0.08 -0.7 0.46 -0.62 Q 0.56 -0.24 0.46 0.08 Q 0.08 0.02 -0.3 0.08 "
                "Q -0.2 -0.24 -0.3 -0.62 Z")
    pennant = path("M 0.03 -0.8 L 0.34 -0.74 L 0.03 -0.68 Z")
    planks = [np.asarray([(-0.7, 0.34), (0.7, 0.34)]), np.asarray([(-0.58, 0.52), (0.58, 0.52)])]
    return [place(x, at, size) for x in (hull, mast, sail, pennant, planks)]


# ---------------------------------------------------------------- the designs

def england(small):
    cv = Canvas(WHITE)
    w = 7.0
    cv.rect(60 - w / 2, 0, 60 + w / 2, GH, RED)
    cv.rect(0, 45 - w / 2, GW, 45 + w / 2, RED)
    return cv.result()


def france(small):
    cv = Canvas(BLUE_FR)
    if small:
        spots = [(x, y) for y in (15, 45, 75) for x in (15, 45, 75, 105)]
        size = (11, 12)
    else:
        spots = ([(x, 15) for x in (12, 36, 60, 84, 108)] + [(x, 45) for x in (24, 48, 72, 96)]
                 + [(x, 75) for x in (12, 36, 60, 84, 108)])
        size = (9.5, 10.5)
    for at in spots:
        cv.charge(place(FLEUR, at, size), GOLD, INK, 0.8)
    return cv.result()


def castile(small):
    cv = Canvas(WHITE)
    cv.rect(0, 0, 60, 45, RED_CAST)
    cv.rect(60, 45, GW, GH, RED_CAST)
    for at in ((30, 23), (90, 68)):
        draw_castle(cv, at, (13.5, 14))
    draw_lion(cv, (90, 23), 36)
    draw_lion(cv, (30, 68), 36)
    return cv.result()


def portugal(small):
    cv = Canvas(RED_CAST)
    bx, by = 17.0, 15.0
    cv.rect(bx, by, GW - bx, GH - by, WHITE)
    for at in ((bx / 2, by / 2), (60, by / 2), (GW - bx / 2, by / 2), (bx / 2, 45), (GW - bx / 2, 45),
               (bx / 2, GH - by / 2), (60, GH - by / 2), (GW - bx / 2, GH - by / 2)):
        draw_castle(cv, at, (6.2, 5.8), width=0.7)
    for at in ((60, 26), (60, 45), (60, 64), (35, 45), (85, 45)):
        draw_quina(cv, at, (7.0, 8.0))
    return cv.result()


def pirates(small):
    cv = Canvas(BLACK)
    for a, b in (((24, 62), (96, 84)), ((24, 84), (96, 62))):
        draw_bone(cv, a, b, 4.2)
    draw_cutlass(cv, (72, 64), (9, 11), flip=True)
    draw_cutlass(cv, (48, 64), (111, 11), flip=False)
    draw_skull(cv, (60, 27), 34)
    return cv.result()


def neutral(small):
    cv = Canvas(WHITE)
    w = 5.0
    cx, cy = (66, 45) if small else (60, 52)
    cv.rect(cx - w / 2, 0, cx + w / 2, GH, BLUE_N)
    cv.rect(0, cy - w / 2, GW, cy + w / 2, BLUE_N)
    cv.poly(letter_n((19, 18), 15, 19), N_INK)
    return cv.result()


def nordic(field, cross, small, w=16.0, cx=44.0, edge=None):
    cv = Canvas(field)
    if edge is not None:
        cv.rect(cx - w / 2 - 1.5, 0, cx + w / 2 + 1.5, GH, edge)
        cv.rect(0, 45 - w / 2 - 1.5, GW, 45 + w / 2 + 1.5, edge)
    cv.rect(cx - w / 2, 0, cx + w / 2, GH, cross)
    cv.rect(0, 45 - w / 2, GW, 45 + w / 2, cross)
    return cv.result()


def sweden(small):
    return nordic(BLUE_SE, YELLOW_SE, small, w=18.0, cx=42.0)


def denmark(small):
    return nordic(RED_DK, WHITE, small, w=14.0, cx=42.0)


def hanse(small):
    cv = Canvas(RED_HANSE)
    cv.charge(ellipse(60, 45, 42, 42, 96), RING, INK, 1.0)
    cv.charge(ellipse(60, 45, 34.5, 34.5, 96), RED_HANSE, INK, 0.8)
    hull, mast, sail, pennant, planks = cog((60, 47.5), (40, 42))
    cv.charge(mast, MAST, INK, 0.6)
    cv.charge(sail, WHITE, INK, 0.9)
    cv.charge(pennant, WHITE, INK, 0.5)
    cv.charge(hull, HULL, INK, 0.9)
    cv.stroke(planks, 0.5, rgb("8a8884"), closed=False)
    return cv.result()


def montague(small):
    cv = Canvas(BLUE_MO)
    w = 18.0
    for a, b in (((0, 0), (GW, GH)), ((0, GH), (GW, 0))):
        d = np.subtract(b, a)
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * w / 2
        cv.poly([np.asarray([np.add(a, n), np.add(b, n), np.subtract(b, n), np.subtract(a, n)])], WHITE)
    draw_sun(cv, (60, 45), 21, 34, 28, centre=rgb("f4e6a8"))
    return cv.result()


def kreuzheim(small):
    cv = Canvas(BLUE_KR)
    band = 22.0
    cv.rect(0, 0, GW, band, YELLOW_KR)
    cv.rect(0, GH - band, GW, GH, YELLOW_KR)
    for y in (band, GH - band):
        cv.rect(0, y - 1.3, GW, y + 1.3, GOLD_KR)
    # the yellow bands' row of darker squares (the original's small frame)
    for y0 in (5.5, GH - band + 5.5):
        for x in np.arange(38, GW, 10):
            cv.rect(x, y0 + 3, x + 5, y0 + 8, GOLD_KR)
    cv.rect(0, 0, 34, GH, BLACK)
    for y in (24, 66):
        cv.charge(greek_cross((17, y), 22), WHITE, None, 0)
    return cv.result()


def espinoza(small):
    cv = Canvas(YELLOW_ES)
    cv.rect(0, 0, GW, 22.5, RED_ES)
    cv.rect(0, GH - 22.5, GW, GH, RED_ES)
    cv.rect(0, 0, 54, 65, GREEN_ES)
    cv.poly(ellipse(24, 31, 19, 19, 72), WHITE)
    cv.poly(ellipse(31, 29, 16.5, 16.5, 72), GREEN_ES)
    return cv.result()


def vabblargers(small):
    cv = Canvas(WHITE)
    cv.rect(0, 0, 57, GH, GREEN_VA)
    draw_sun(cv, (57, 45), 20, 39, 30, rays=16, ray_cols=(rgb("f4cc30"), rgb("e08a1c")), disc=rgb("f2c832"),
             face=True)
    return cv.result()


DESIGNS = {n: globals()[n] for n in NATIONS + ["pirates", "neutral"]}


def grey(img):
    """The grey frame of a nation out of play: the original's grey frames are the colour frames'
    luminance (gv = 1.00 lum - 2 on England and Castile)."""
    y = img @ np.float32([0.299, 0.587, 0.114])
    return np.repeat(y[:, :, None], 3, 2)


def with_master(img, master):
    """The pirates' flag with a master's flag in its canton (GFLAGS 11..18): a third of the width
    and height, at the hoist's top."""
    out = img.copy()
    w, h = TEX_W // 3, TEX_H // 3
    out[:h, :w] = cv2.resize(master, (w, h), interpolation=cv2.INTER_AREA)
    # a thin dark seam where the canton meets the black
    out[h:h + 4, :w + 4] = BLACK
    out[:h + 4, w:w + 4] = BLACK
    return out


def texture(name, small=False):
    """One texture as float RGB (H, W, 3), 0..1, sRGB."""
    if name.startswith("pirates+"):
        return with_master(texture("pirates", small), texture(name[len("pirates+"):], small))
    if name.endswith("_grey"):
        return grey(texture(name[:-len("_grey")], small))
    return DESIGNS[name](small)


def save(img, out):
    cv2.imwrite(out, np.clip(img[:, :, ::-1] * 255 + 0.5, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    names = NATIONS + ["pirates", "neutral", "pirates+castile", "castile_grey"]
    tiles = [cv2.resize(texture(n), (480, 360), interpolation=cv2.INTER_AREA) for n in names]
    tiles += [cv2.resize(texture(n, True), (480, 360), interpolation=cv2.INTER_AREA) for n in ("france", "neutral")]
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = np.full((rows * 370, cols * 490, 3), 0.25, np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet[r * 370:r * 370 + 360, c * 490:c * 490 + 480] = t
    save(sheet, sys.argv[1] if len(sys.argv) > 1 else "designs.png")
