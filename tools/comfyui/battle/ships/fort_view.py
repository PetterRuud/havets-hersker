"""The port's fort of "Grafikk: ny" (issue 13): BFORTX (assets/battle/fort.png), 8 rows of 6 frames of 92 x 67, built in code in
the look of the harbor, the seas and the ships.

    Blender -b -P tools/comfyui/battle/ships/fort_view.py -- OUT_DIR [rows=0,2,...] [cols=0,3,...] [scale=4] [samples=96]

writes OUT_DIR/fort_<row>_<column>.png and OUT_DIR/fort_shadow_<row>_<column>.png; sheets.py lays them into the sheet.

The row is the fort's size (BattleSim.fort_frame): 0 and 1 a palisade round a timber hall, 2 to 5 a grey castle that grows to
the right, 6 the great pale one with its gilt tower tops, and 7, one frame, the town without a fort. The column is the damage.
The original's camera stands 45 degrees up (its round towers' tops are as deep as that) and its light comes from the left: the
wall towards the lower left is lit and the one towards the lower right is dark. Every place here is a pixel of the original's
frame at a height over the ground (`at`), so walls, towers and roofs stand where the original's do, and so does each breach, from
the frame the original first shows it in: damage only grows along a row.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ships_view as V  # noqa: E402

S = V.S
FRAME, PX, AT = (92, 67), 4.9, (46.0, 45.0)
V.ELEV, V.FAR = math.radians(45), 50.0
V.SUN, V.SUN_UP = math.radians(-108), math.radians(44)
SHADE_UP = math.radians(64)         # the shadow on the ground is drawn shorter, or it would be cut off by the frame
SAMPLES = int(V.opts.get("samples", 96))
HIGH, WALK = 5.1, 0.42              # a wall's height, and how far under its top one walks
COURSE, BLOCK = 0.23, 0.46
TOWER = 1.27
# The ground rises to the right: the wall there starts higher, and so does the yard.
RISE = {0: 0.7, 1: 0.7, 2: 0.6, 3: 0.6, 4: 0.6, 5: 0.75, 6: 0.5}


def at(u, v, z=0.0):
    """The point at height z that stands at (u, v) in the original's frame."""
    return V.place(u, v, z, PX, AT)


# --- Materials: "at" on the mesh is (along, height or across, the piece's own number) ------------------

def masonry(name, colour, vary=0.3, moss=0.0, course=COURSE, block=BLOCK, joint=0.55):
    """Stone in courses, each block of its own tone, the joints sunk and dark, weather running down it."""
    n = S.Net(name, 0.9, 0.15)
    x, y, own = n.node("SeparateXYZ", n.colour_of("at")).outputs[:3]
    row = n.math("DIVIDE", y, course)
    line = n.math("FLOOR", row)
    col = n.math("ADD", n.math("DIVIDE", x, block), n.math("MULTIPLY", line, 0.5))
    tone = n.node("TexWhiteNoise", n.node("CombineXYZ", n.math("FLOOR", col), line, own).outputs[0]).outputs[0]
    fx, fy = (n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", v), 0.5)) for v in (col, row))
    gap = n.math("MAXIMUM", n.span(fx, 0.40, 0.48, 0, 1), n.span(fy, 0.34, 0.47, 0, 1))
    big, fine = n.noise(n.where(), 0.8, 5, 0.65), n.noise(n.where(), 9.0, 4, 0.7)
    c = n.times(S.lin(*colour), n.span(tone, 0, 1, 1 - vary, 1 + vary))
    c = n.times(c, n.span(big, 0.3, 0.7, 0.68, 1.2))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.8, 1.16))
    if moss:
        c = n.mix(n.math("MULTIPLY", n.span(big, 0.5, 0.62, 0, moss), n.span(fine, 0.4, 0.6, 0, 1)), c, S.lin(92, 96, 52))
    c = n.times(c, n.span(gap, 0, 1, 1.0, joint))
    c = n.times(c, n.span(y, 0.0, 1.1, 0.6, 1.0))
    n.bump(n.math("ADD", n.math("MULTIPLY", gap, -1.0), n.math("MULTIPLY", fine, 0.5)), 0.8, 0.05)
    return n.done(c)


def tiles(name, colour, wide=0.2, tall=0.24, vary=0.22):
    """A roof: rows of tiles from the ridge down ("at" is along the ridge, down the slope)."""
    n = S.Net(name, 0.75, 0.25)
    x, y, own = n.node("SeparateXYZ", n.colour_of("at")).outputs[:3]
    row = n.math("DIVIDE", y, tall)
    line = n.math("FLOOR", row)
    col = n.math("ADD", n.math("DIVIDE", x, wide), n.math("MULTIPLY", line, 0.5))
    tone = n.node("TexWhiteNoise", n.node("CombineXYZ", n.math("FLOOR", col), line, own).outputs[0]).outputs[0]
    down, side = n.math("FRACT", row), n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", col), 0.5))
    big = n.noise(n.where(), 1.1, 5, 0.65)
    c = n.times(S.lin(*colour), n.span(tone, 0, 1, 1 - vary, 1 + vary))
    c = n.times(c, n.span(big, 0.3, 0.7, 0.68, 1.18))
    c = n.times(c, n.span(down, 0.74, 1.0, 1.0, 0.45))
    c = n.times(c, n.span(side, 0.38, 0.5, 1.0, 0.72))
    n.bump(n.math("SUBTRACT", down, n.span(side, 0.3, 0.5, 0, 0.6)), 0.7, 0.05)
    return n.done(c)


def boards(name, colour, wide=0.24, vary=0.32, rough=0.8):
    """Planks side by side: "at" is (along them, across them)."""
    n = S.Net(name, rough, 0.12)
    x, y, own = n.node("SeparateXYZ", n.colour_of("at")).outputs[:3]
    row = n.math("DIVIDE", y, wide)
    tone = n.node("TexWhiteNoise", n.node("CombineXYZ", n.math("FLOOR", row), own, 0.0).outputs[0]).outputs[0]
    grain = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 1.2), n.math("MULTIPLY", y, 11.0), n.math("MULTIPLY", own, 3.1)).outputs[0], 1.0, 5, 0.7)
    seam = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", row), 0.5))
    c = n.times(S.lin(*colour), n.span(tone, 0, 1, 1 - vary, 1 + vary))
    c = n.times(c, n.span(grain, 0.3, 0.7, 0.62, 1.3))
    c = n.times(c, n.span(n.noise(n.where(), 0.9, 4), 0.3, 0.7, 0.74, 1.16))
    c = n.times(c, n.span(seam, 0.36, 0.48, 1.0, 0.36))
    n.bump(n.math("ADD", n.span(seam, 0.36, 0.48, 0.0, -1.0), n.math("MULTIPLY", grain, 0.4)), 0.7, 0.05)
    return n.done(c)


def earth(name, colour, green=None):
    n = S.Net(name, 0.95, 0.05)
    big, fine = n.noise(n.where(), 0.55, 5, 0.65), n.noise(n.where(), 7.0, 5, 0.75)
    c = S.lin(*colour)
    if green:
        c = n.mix(n.span(big, 0.42, 0.56, 0, 1), c, S.lin(*green))
    c = n.times(n.times(c, n.span(big, 0.3, 0.7, 0.7, 1.2)), n.span(fine, 0.3, 0.7, 0.62, 1.3))
    n.bump(fine, 0.6, 0.08)
    n.done(c)
    return n


def patch(name, colour, green):
    """The town's green, thinning out towards its edge ("at" is how far out, 0 to 1)."""
    n = earth(name, colour, green)
    out = n.node("SeparateXYZ", n.colour_of("at")).outputs[0]
    ragged = n.math("ADD", out, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(n.where(), 1.3, 5, 0.7), 0.5), 0.75))
    n.t.links.new(n.span(ragged, 0.72, 0.96, 1.0, 0.0), n.b.inputs["Alpha"])
    return n.m


STONE = {"grey": (134, 129, 122), "pale": (202, 199, 192)}


def materials(row):
    pale = row == 6
    stone = STONE["pale" if pale else "grey"]
    return {
        "wall": masonry("m_wall", stone, 0.24 if pale else 0.3, 0.0 if pale else 0.25),
        "rubble": V.Y.plain("m_rubble", (168, 164, 156) if pale else (146, 141, 132), 0.45),
        "crown": masonry("m_crown", (206, 166, 84), 0.24, 0.5, joint=0.6), "gilt": boards("m_gilt", (168, 132, 60), 0.3),
        "floor": masonry("m_floor", (112, 106, 98), 0.25, 0.2, 0.36, 0.5),
        "keep": masonry("m_keep", (128, 116, 88), 0.24, 0.2, 0.2, 0.4) if row >= 2 else boards("m_hall", (132, 118, 92), 0.22, 0.24),
        "white": masonry("m_white", (196, 186, 162), 0.1, 0.0, joint=0.85), "church": masonry("m_church", (170, 156, 132), 0.2, 0.15),
        "ochre": masonry("m_ochre", (190, 164, 92), 0.1, 0.0, joint=0.85),
        "roof": tiles("m_roof", (128, 34, 35) if pale else (182, 47, 50)) if row >= 2 else tiles("m_shingle", (196, 158, 108), 0.24, 0.34, 0.3),
        "low": tiles("m_low", (112, 30, 31) if pale else (128, 33, 35)), "beam": V.Y.plain("m_beam", (112, 68, 36), 0.45), "dark": V.Y.plain("m_dark", (16, 14, 13), 0.1),
        "walk": boards("m_walk", (128, 72, 34), 0.26), "stake": boards("m_stake", (110, 63, 33), 9.0, 0.5), "tip": V.Y.plain("m_tip", (164, 108, 60), 0.4),
        "yard": earth("m_yard", (84, 72, 60)).m, "green": patch("m_green", (104, 84, 52), (74, 98, 38)), "leaf": V.Y.plain("m_leaf", (62, 88, 34), 0.6, 0.95, 0.05, 6.0),
        "pane": V.Y.plain("m_pane", (26, 26, 30), 0.2, 0.3, 0.5), "frame": V.Y.plain("m_frame", (168, 150, 118), 0.25), "lime": V.Y.plain("m_lime", (164, 176, 178), 0.25)}


# --- Building ----------------------------------------------------------------------------------------

class Build:
    """Faces by material, each corner with its "at"."""

    def __init__(self, seed):
        self.by, self.rnd, self.count = {}, random.Random(seed), 0

    def face(self, key, pts, ats=None):
        vs, fs, ex = self.by.setdefault(key, ([], [], []))
        fs.append(tuple(range(len(vs), len(vs) + len(pts))))
        vs.extend(tuple(p) for p in pts)
        ex.extend(ats or [(p[0], p[2] if len(p) > 2 else 0, 0) for p in pts])

    def box(self, key, middle, a, b, c, own=None):
        """A block with half axes a, b, c; its "at" runs along a and across b (or up c)."""
        m, a, b, c = (Vector(v) for v in (middle, a, b, c))
        own = self.rnd.random() * 50 if own is None else own
        la, lb, lc = a.length, b.length, c.length
        for n, u, v, lu, lv in ((c, a, b, la, lb), (-c, a, b, la, lb), (b, a, c, la, lc), (-b, a, c, la, lc), (a, b, c, lb, lc), (-a, b, c, lb, lc)):
            ring = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            if n.dot(u.cross(v)) < 0:
                ring = ring[::-1]
            self.face(key, [m + n + u * i + v * j for i, j in ring], [(i * lu, j * lv, own) for i, j in ring])

    def pole(self, key, a, b, r0, r1=None, sides=9, tip=0.0, tip_key=None, own=None):
        """A round pole from a to b, with a point of `tip` on it."""
        a, b = Vector(a), Vector(b)
        r1 = r0 if r1 is None else r1
        d = (b - a).normalized()
        s = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t = d.cross(s)
        own = self.rnd.random() * 50 if own is None else own
        ring = lambda p, r: [p + (s * math.cos(math.tau * k / sides) + t * math.sin(math.tau * k / sides)) * r for k in range(sides)]  # noqa: E731
        low, high, long = ring(a, r0), ring(b, r1), (b - a).length
        for k in range(sides):
            n = (k + 1) % sides
            self.face(key, [low[k], low[n], high[n], high[k]][::-1], [(0, k * 0.13, own), (0, k * 0.13 + 0.13, own), (long, k * 0.13 + 0.13, own), (long, k * 0.13, own)][::-1])
        if tip:
            top = b + d * tip
            for k in range(sides):
                self.face(tip_key or key, [high[(k + 1) % sides], high[k], top])
        else:
            self.face(tip_key or key, high[::-1])

    def done(self, mats):
        out = []
        for key, (vs, fs, ex) in self.by.items():
            me = bpy.data.meshes.new(key)
            me.from_pydata(vs, [], fs)
            a = me.attributes.new("at", "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.array(ex, np.float32).ravel())
            me.materials.append(mats[key])
            o = bpy.data.objects.new(key, me)
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return out


class Path:
    """A line over the ground, measured along; `out` is the side away from the fort's middle."""

    def __init__(self, points, middle=None, closed=False):
        self.p = [Vector((q[0], q[1], 0)) for q in points]
        if closed:
            self.p.append(self.p[0])
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.long, self.middle = self.s[-1], middle

    def __call__(self, s):
        """The point at s and the way out from it."""
        s = min(max(s, 0.0), self.long)
        i = next(k for k in range(len(self.p) - 1) if s <= self.s[k + 1] + 1e-9)
        a, b = self.p[i], self.p[i + 1]
        d = (b - a).normalized()
        out = Vector((d.y, -d.x, 0))
        p = a + d * (s - self.s[i])
        if self.middle is not None and out.dot(p - Vector((self.middle[0], self.middle[1], 0))) < 0:
            out = -out
        return p, out

    def near(self, q):
        q = Vector((q[0], q[1], 0))
        return min(np.linspace(0, self.long, 400), key=lambda s: (self(s)[0] - q).length)

    def corners(self):
        return self.s


class Breaks:
    """What is gone of a wall: its top over the places along it, and the holes through it."""

    def __init__(self, high, rnd, base=None):
        self.high, self.base, self.notches, self.holes, self.shut = high, base, [], [], []
        self.jag = [rnd.uniform(-1, 1) for _ in range(997)]

    def notch(self, s, half, low, soft=1.4):
        self.notches.append((s, half, low, soft))

    def hole(self, s, z, r):
        self.holes.append((s, z, r))

    def clear(self, path, c, r):
        """The wall ends where a tower of radius r stands at c."""
        inside = [s for s in np.linspace(0, path.long, 600) if (path(s)[0] - Vector((c.x, c.y, 0))).length < r]
        if inside:
            self.shut.append((inside[0], inside[-1]))

    def top(self, s):
        if any(a <= s <= c for a, c in self.shut):
            return 0.0
        whole = self.base(s) if self.base else self.high
        out = whole
        rough = self.jag[int(s / 0.3) % 997]
        for m, half, low, soft in self.notches:
            k = abs(s - m) / half
            if k < 1.0:
                out = min(out, low * self.high + (whole - low * self.high) * k ** soft + rough * 0.3)
        return out

    def stands(self, s, z):
        if z > self.top(s) + 1e-6:
            return False
        rough = self.jag[int(s * 5 + z * 37) % 997]
        return all(math.hypot(s - m, z - h) > r * (1 + 0.25 * rough) for m, h, r in self.holes)


def courses(b, key, path, breaks, thick, z0=0.0, top=None, block=BLOCK, course=COURSE, face_out=0.0):
    """A wall laid stone by stone in courses from z0 up, `thick` inwards from the path pushed `face_out` outwards; the stones a
    breach has taken are left out, and those beside it stay with their ends to be seen."""
    own = b.rnd.random() * 50
    rows = int(math.ceil(((top or breaks.high) - z0) / course - 1e-6))
    limit = top if top is not None else 1e9
    pts = {}

    def ring(s):
        s = round(s, 4)
        if s not in pts:
            p, out = path(s)
            pts[s] = (p + out * face_out, p + out * (face_out - thick))
        return pts[s]
    cuts = [c for c in path.corners()[1:-1]] + [c for pair in breaks.shut for c in pair if 0 < c < path.long]
    for i in range(rows):
        za, zb = z0 + i * course, min(z0 + (i + 1) * course, limit)
        edges = [-block * (0.5 if i % 2 else 1.0) + block * j for j in range(int(path.long / block) + 4)]
        edges = sorted({min(max(e, 0.0), path.long) for e in edges} | set(cuts))
        stands = [breaks.stands((p + q) / 2, (za + zb) / 2) for p, q in zip(edges, edges[1:])]
        for j, (p, q) in enumerate(zip(edges, edges[1:])):
            if not stands[j] or q - p < 1e-4:
                continue
            (oa, ia), (ob, ib) = ring(p), ring(q)
            lift = lambda v, z: (v.x, v.y, z)  # noqa: E731
            quad = [(p, za, own), (q, za, own), (q, zb, own), (p, zb, own)]
            b.face(key, [lift(oa, za), lift(ob, za), lift(ob, zb), lift(oa, zb)], quad)
            b.face(key, [lift(ib, za), lift(ia, za), lift(ia, zb), lift(ib, zb)], [quad[1], quad[0], quad[3], quad[2]])
            b.face(key, [lift(oa, zb), lift(ob, zb), lift(ib, zb), lift(ia, zb)], [(p, zb - 0.1, own), (q, zb - 0.1, own), (q, zb - 0.1, own), (p, zb - 0.1, own)])
            for k, (o, inner, x) in ((j - 1, (oa, ia, p)), (j + 1, (ob, ib, q))):
                if not (0 <= k < len(stands) and stands[k]):
                    b.face(key, [lift(o, za), lift(inner, za), lift(inner, zb), lift(o, zb)], [(x, za, own), (x + thick, za, own), (x + thick, zb, own), (x, zb, own)])


def walkway(b, path, breaks, level, inner, outer):
    """The boards one walks on behind the parapet, gone where the wall is."""
    own = b.rnd.random() * 50
    n = max(2, int(path.long / 0.25))
    for j in range(n):
        p, q = path.long * j / n, path.long * (j + 1) / n
        if breaks.top((p + q) / 2) < level - 0.35:
            continue
        (a, oa), (c, oc) = path(p), path(q)
        for z0, z1 in ((level - 0.08, level),):
            top = [(*(a + oa * outer).xy, z1), (*(c + oc * outer).xy, z1), (*(c + oc * inner).xy, z1), (*(a + oa * inner).xy, z1)]
            b.face("walk", top, [(outer, p, own), (outer, q, own), (inner, q, own), (inner, p, own)])
            b.face("walk", [(*(a + oa * inner).xy, z0), (*(c + oc * inner).xy, z0), (*(c + oc * inner).xy, z1), (*(a + oa * inner).xy, z1)], [(p, 0, own), (q, 0, own), (q, 0.1, own), (p, 0.1, own)])


def stone_wall(b, path, breaks, crown="wall", foot=0.0):
    """A curtain wall: a thick one up to the walk, a thin parapet with its merlons over it."""
    level = HIGH - WALK
    courses(b, "wall", path, breaks, 0.72, foot, level, face_out=0.36)
    courses(b, crown, path, breaks, 0.26, level, HIGH - 0.08, face_out=0.36)
    merlons(b, crown, path, breaks, HIGH - 0.08, 0.26, 0.36)
    walkway(b, path, breaks, level + 0.03, -0.44, 0.1)


def merlons(b, key, path, breaks, z, thick, face_out, long=0.46, gap=0.34, tall=0.2, scale=1.0):
    n = max(1, int(path.long / (long + gap)))
    for j in range(n):
        s = path.long * (j + 0.5) / n
        if breaks.top(s) < z - 0.02:
            continue
        p, out = path(s)
        side = Vector((-out.y, out.x, 0))
        b.box(key, p + out * (face_out - thick / 2) + Vector((0, 0, z + tall / 2)), side * (long / 2), out * (thick / 2), (0, 0, tall / 2))


def tower(b, where, r, breaks_of, high, crown="wall", floor="floor", sunk=False):
    """A round tower, open at the top: its shaft, its crown and the floor a man stands on (fallen in when `sunk`)."""
    n = 40
    path = Path([(where.x + r * math.cos(math.tau * k / n), where.y + r * math.sin(math.tau * k / n)) for k in range(n)], where, True)
    breaks = Breaks(high, b.rnd)
    for angle, half, low in breaks_of:
        s = (math.radians(angle) % math.tau) * r
        for turn in (-1, 0, 1):         # a breach may lie over where the circle closes
            breaks.notch(s + turn * path.long, half, low, 1.8)
    level = high - 0.55
    courses(b, "wall", path, breaks, 0.3, 0.0, level, block=0.4)
    courses(b, crown, path, breaks, 0.22, level, high, block=0.4, face_out=0.07)
    merlons(b, crown, path, breaks, high, 0.22, 0.07, 0.36, 0.28, 0.16)
    z = level - 0.1 if not sunk else 1.0
    ring = [path(path.long * k / n)[0] for k in range(n)]
    b.face(floor, [(p.x, p.y, z) for p in ring], [(p.x, p.y, 0) for p in ring])


def buttress(b, foot, path):
    """A buttress against the wall, its foot at a pixel of the frame."""
    foot = at(*foot, 0.0)
    p, out = path(path.near(foot))
    side = Vector((-out.y, out.x, 0)) * 0.24
    reach = max(0.7, (foot - p).dot(out))
    prof = [(0.3, 0.0), (reach, 0.0), (reach, 0.55), (0.3, 3.9)]
    own = b.rnd.random() * 50
    for s in (1, -1):
        ring = [p + out * x + side * s + Vector((0, 0, z)) for x, z in prof]
        b.face("wall", ring if s < 0 else ring[::-1], [(x, z, own) for x, z in (prof if s < 0 else prof[::-1])])
    for (x0, z0), (x1, z1) in zip(prof[1:], prof[2:]):
        b.face("wall", [p + out * x0 - side + Vector((0, 0, z0)), p + out * x0 + side + Vector((0, 0, z0)), p + out * x1 + side + Vector((0, 0, z1)), p + out * x1 - side + Vector((0, 0, z1))],
               [(0, z0, own), (0.48, z0, own), (0.48, z1, own), (0, z1, own)])


def gate(b, path, px, out_by, wide=1.0, tall=1.7, key="wall", door=True):
    """A gateway in the wall's face: a dark arch in a frame of stones, at a pixel of the frame."""
    p, out = path(path.near(at(*px, 0.6)))
    side = Vector((-out.y, out.x, 0))
    arch = [(-1, 0), (1, 0), (1, 0.62), (0.72, 0.88), (0.0, 1.0), (-0.72, 0.88), (-1, 0.62)]
    for k, grow, name in ((0.02, 1.28, key), (0.05, 1.0, "dark")):
        b.face(name, [p + out * (out_by + k) + side * (x * wide / 2 * grow) + Vector((0, 0, z * tall * (1 + (grow - 1) * 0.6))) for x, z in arch], [(x, z * tall, 3.0) for x, z in arch])
    if door:
        for x in (-0.3, 0.0, 0.3):
            b.pole("beam", p + out * (out_by + 0.07) + side * x * wide, p + out * (out_by + 0.07) + side * x * wide + Vector((0, 0, tall * 0.88)), 0.03, sides=5)


class House:
    """A house under a pitched roof, by its ridge's two ends and one eave as they lie in the frame."""

    def __init__(self, near, far, eave, ze, zr, wall="keep", roof="roof", over=0.14):
        self.a, self.c, self.ze, self.zr, self.wall, self.roof, self.over = at(*near, zr), at(*far, zr), ze, zr, wall, roof, over
        self.d = (self.c - self.a).normalized()
        self.n = Vector((self.d.y, -self.d.x, 0))       # towards the lower right
        e = at(*eave, ze) - self.a
        self.half = abs(e.x * self.n.x + e.y * self.n.y)
        self.long = (self.c - self.a).length
        g = lambda s, t: self.a + self.d * s + self.n * (t * self.half)  # noqa: E731
        self.at = lambda s, t, z: Vector((*g(s, t).xy, z))
        # Round the house: the near gable from its left to its right, then the right side, the far gable, the left side.
        self.path = Path([g(0, -1), g(0, 1), g(self.long, 1), g(self.long, -1)], (g(self.long / 2, 0).x, g(self.long / 2, 0).y), True)

    def gable(self, s):
        w, g = 2 * self.half, self.long
        for start in (0.0, w + g):
            if start <= s <= start + w:
                return self.ze + (self.zr - self.ze) * (1 - abs(s - start - w / 2) / (w / 2)) - 0.05
        return self.ze - 0.02

    def build(self, b, notches=(), holes=(), windows=(), rooms=2):
        b.rnd.seed("house %.2f" % self.long)
        breaks = Breaks(self.zr, b.rnd, self.gable)
        for s, half, low in notches:
            breaks.notch(s, half, low, 1.2)
        courses(b, self.wall, self.path, breaks, 0.2)
        # The roof: a grid of tiles on each slope, a hole where a shot went through, and the rafters under it.
        rise = self.zr - self.ze
        slope = math.hypot(self.half, rise)
        rows, cols = max(3, int((slope + self.over) / 0.24)), max(3, int((self.long + 2 * self.over) / 0.24))
        for side in (1, -1):
            own = b.rnd.random() * 50
            spot = lambda i, j, lift: self.at(-self.over + (self.long + 2 * self.over) * i / cols, side * (j / rows) * (slope + self.over) / slope, self.zr - rise * (j / rows) * (slope + self.over) / slope + 0.1 + lift)  # noqa: E731,B023

            def there(i, j):
                if not (0 <= i < cols and 0 <= j < rows):
                    return False
                p = spot(i + 0.5, j + 0.5, 0)       # noqa: B023
                return all((p - q).length > r * (1 + 0.22 * math.sin(i * 12.9 + j * 78.2 + k)) for k, (q, r) in enumerate(holes))
            for i in range(cols):
                for j in range(rows):
                    if not there(i, j):
                        continue
                    ring = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    pts = [spot(x, y, 0) for x, y in ring]
                    ats = [(x * 0.24, y * 0.24, own) for x, y in ring]
                    b.face(self.roof, pts if side > 0 else pts[::-1], ats if side > 0 else ats[::-1])
                    b.face("beam", [spot(x, y, -0.07) for x, y in ring])
                    for (x0, y0), (x1, y1), (di, dj) in zip(ring, ring[1:] + ring[:1], ((0, -1), (1, 0), (0, 1), (-1, 0))):
                        if not there(i + di, j + dj):
                            b.face(self.roof, [spot(x0, y0, 0), spot(x1, y1, 0), spot(x1, y1, -0.08), spot(x0, y0, -0.08)], [(x0 * 0.24, 0.2, own)] * 4)
            for i in range(int(self.long / 0.55) + 1):
                p, q = self.at(0.15 + i * 0.55, 0, self.zr - 0.06), self.at(0.15 + i * 0.55, side, self.ze - 0.06)
                if self.long - 0.1 > 0.15 + i * 0.55 and not any((p.lerp(q, 0.6) - h).length < r * 0.45 for h, r in holes):
                    b.pole("beam", p, q, 0.05, sides=6)
        if not any((self.at(self.long / 2, 0, self.zr) - q).length < r for q, r in holes):
            b.pole(self.roof, self.at(-self.over, 0, self.zr + 0.1), self.at(self.long + self.over, 0, self.zr + 0.1), 0.07, sides=7)
        loft = [self.at(0.1, -0.9, self.ze - 1.1), self.at(0.1, 0.9, self.ze - 1.1), self.at(self.long - 0.1, 0.9, self.ze - 1.1), self.at(self.long - 0.1, -0.9, self.ze - 1.1)]
        b.face("beam", loft)
        # Windows along a side: (from, to along the house's outline, how many, height, size).
        for s0, s1, count, z, wide, tall in windows:
            for k in range(count):
                s = s0 + (s1 - s0) * (k + 0.5) / count
                if breaks.top(s) < z + tall or not breaks.stands(s, z + tall / 2):
                    continue
                p, out = self.path(s)
                side = Vector((-out.y, out.x, 0))
                m = p + Vector((0, 0, z + tall / 2))
                b.box("frame", m, side * (wide / 2 + 0.05), out * 0.025, (0, 0, tall / 2 + 0.05))
                b.box("pane", m + out * 0.015, side * (wide / 2), out * 0.03, (0, 0, tall / 2))
        return breaks


def rubble(b, px, spread, n, key="rubble", big=0.17):
    """Stones, or splintered wood, fallen round a pixel of the frame."""
    b.rnd.seed("rubble %s" % (px,))
    for _ in range(n):
        u, v = b.rnd.gauss(px[0], spread[0] / 2), b.rnd.gauss(px[1], spread[1] / 2)
        u, v = min(max(u, 2), 90), min(max(v, 2), 65.2)
        size = big * b.rnd.uniform(0.35, 1.0)
        a = b.rnd.uniform(0, math.tau)
        d = Vector((math.cos(a), math.sin(a), b.rnd.uniform(-0.25, 0.25))).normalized()
        e = Vector((-d.y, d.x, 0)).normalized()
        if key == "rubble":
            b.box(key, at(u, v, size * 0.5), d * size, e * size * b.rnd.uniform(0.6, 1), d.cross(e) * size * 0.7)
        else:
            b.box(key, at(u, v, 0.08), d * size * 3.4, e * size * 0.4, d.cross(e) * size * 0.3)


def yard(b, paths, z):
    ring = []
    for p in paths:
        ring += [q for q in p.p if not ring or (q - ring[-1]).length > 0.2]
    b.face("yard", [(q.x, q.y, z + 0.01) for q in ring])


# --- The castles: rows 2 to 6 ------------------------------------------------------------------------

L, F, T, R = (7.5, 29.6), (35.5, 41.2), (35.8, 1.9), (84.0, 17.0)
RIGHT = {2: [(37.0, 45.6), (66.0, 32.4)], 3: [(37.0, 45.6), (69.0, 29.6), (75.6, 17.4)], 4: [(37.0, 45.8), (81.5, 24.8), (84.0, 22.0)],
         5: [(36.0, 45.6), (62.0, 45.0), (70.6, 39.0), (82.0, 23.0)], 6: [(36.0, 45.0), (73.5, 44.6), (83.0, 20.0)]}
REAR = {2: [(66.0, 32.4), (60.0, 19.6), (56.0, 13.2), (51.6, 6.8), (47.0, 5.2)], 3: [(75.6, 17.4)], 4: [(84.0, 18.2)], 5: [(84.0, 18.2)], 6: [(84.0, 18.2)]}
PROPS = {2: [(48.5, 60.5), (58.6, 55.6), (68.6, 49.6)], 3: [(49, 60.5), (59, 55.5), (69, 49.4), (74.6, 41)], 4: [(49.2, 60.5), (59, 55.5), (68.4, 49.6), (76.4, 45.4)],
         5: [(48, 66), (60.8, 65.4), (77.4, 57), (79.0, 49)], 6: [(49, 66.4), (61.4, 66.4), (82.4, 51)]}

# What each frame breaks, from the column it first shows in: a notch in a wall's top (its pixel at the crest, half its width in
# units, what is left of the height), a hole through it (its pixel and height), a tower's top (from the angle, half as wide, left),
# "sunk" a tower's floor, a roof's hole (its pixel, radius), a house's wall, and rubble (its pixel, spread in pixels, stones).
GREY = [
    (1, "sunk", "L"), (1, "notch", "right", (46.6, 43.0), 0.5, 0.5), (1, "rubble", (49, 57.5), (5, 3), 16), (1, "rubble", (9, 53.5), (4, 2), 9),
    (2, "roof", (34.0, 12.6), 0.62), (2, "notch", "front", (26.0, 38.2), 0.95, 0.66), (2, "rubble", (22, 60), (12, 4), 34),
    (3, "roof", (38.5, 7.0), 0.95), (3, "notch", "right", (51.0, 41.0), 0.9, 0.5), (3, "rubble", (56, 56.5), (7, 3), 22),
    (4, "tower", "F", ((-60, 2.4, 0.66), (110, 2.6, 0.86))), (4, "notch", "front", (27.0, 38.6), 1.5, 0.6), (4, "rubble", (58, 54.5), (11, 4), 34),
    (5, "tower", "L", ((-70, 2.4, 0.64), (90, 2.8, 0.84))), (5, "keep", 0.62, 0.9, 0.5), (5, "roof", (36.0, 15.6), 0.85), (5, "notch", "left", (22.5, 14.0), 0.35, 0.8),
    (5, "rubble", (33, 33), (5, 3), 12),
]
DAMAGE = {
    2: [(1, "hole", "back", (55.5, 24.0), 2.9, 0.75), (2, "hole", "back", (53.0, 20.0), 2.9, 0.95), (3, "hole", "back", (49.6, 12.6), 3.3, 0.8),
        (4, "notch", "back", (57.0, 15.0), 1.3, 0.22), (4, "notch", "right", (55, 38.5), 1.7, 0.4)] + GREY,
    3: [(1, "notch", "back", (62.0, 12.0), 0.75, 0.62), (2, "hole", "back", (49.6, 13.0), 3.2, 0.95), (4, "notch", "back", (66.0, 13.6), 1.5, 0.38),
        (4, "notch", "left", (20.0, 18.0), 0.9, 0.76), (4, "notch", "right", (56, 38.0), 1.2, 0.45), (5, "low", (47.5, 27.5), 0.6)] + GREY,
    4: [(1, "notch", "back", (61.5, 11.4), 1.0, 0.6), (2, "tower", "R", ((60, 1.0, 0.9),)), (2, "hole", "back", (72.6, 21.4), 3.1, 1.0), (3, "tower", "R", ((-80, 2.6, 0.8), (90, 2.6, 0.86))),
        (4, "notch", "back", (72.0, 14.6), 1.1, 0.34), (4, "notch", "left", (20.0, 18.0), 1.0, 0.74), (4, "notch", "right", (55, 38.0), 1.3, 0.42), (5, "low", (47.5, 27.5), 0.6)] + GREY,
    5: [(1, "notch", "back", (61.5, 11.4), 1.0, 0.6), (2, "tower", "R", ((60, 1.0, 0.9),)), (2, "hole", "back", (72.6, 21.4), 3.1, 1.0), (3, "tower", "R", ((-80, 2.6, 0.8), (90, 2.6, 0.86))),
        (4, "notch", "back", (72.0, 14.6), 1.1, 0.34), (4, "notch", "left", (20.0, 18.0), 1.0, 0.74), (4, "notch", "right", (56, 45.6), 1.4, 0.42), (4, "low", (63.0, 33.6), 0.75), (5, "low", (56.0, 28.0), 0.7), (5, "low", (68.0, 38.0), 0.7),
        (4, "tower", "L", ((-60, 2.6, 0.55), (110, 2.8, 0.7))), (4, "notch", "front", (15.0, 32.6), 1.2, 0.56), (4, "rubble", (7, 51), (7, 5), 20),
        (4, "rubble", (56, 63.5), (10, 3), 26)] + [d for d in GREY if d[:2] != (4, "rubble") and d[1:3] != ("tower", "F")],
    6: [(1, "notch", "back", (61.0, 11.4), 0.85, 0.7), (1, "notch", "right", (52.5, 45.4), 0.4, 0.68), (1, "rubble", (54, 64.4), (4, 1.4), 9),
        (2, "tower", "L", ((60, 1.3, 0.93),)), (2, "roof", (37.4, 9.6), 0.5), (2, "notch", "front", (21.5, 36.4), 0.55, 0.72), (2, "rubble", (12, 61), (5, 3), 16),
        (3, "tower", "F", ((-60, 2.6, 0.86), (110, 3.0, 0.88))), (3, "low", (61.5, 34.0), 0.62), (3, "notch", "right", (55.0, 45.4), 1.35, 0.28), (3, "rubble", (55, 64.2), (6, 2), 20),
        (3, "notch", "back", (74.0, 15.4), 0.75, 0.55),
        (4, "notch", "front", (21.0, 36.2), 1.75, 0.4), (4, "notch", "left", (20.5, 18.2), 0.95, 0.7), (4, "rubble", (16, 62), (11, 4), 30),
        (5, "tower", "R", ((-80, 2.6, 0.84), (90, 2.6, 0.88))), (5, "low", (53.0, 27.0), 0.95), (5, "low", (50.0, 34.0), 0.7), (5, "notch", "right", (53.0, 45.4), 2.0, 0.16),
        (5, "tower", "F", ((-70, 2.0, 0.7),)), (5, "tower", "L", ((-60, 0.8, 0.72),)), (5, "rubble", (81, 45), (6, 4), 16), (5, "rubble", (52, 63.8), (10, 3), 26),
        (5, "beams", (49, 40), 7)],
}


def castle(b, row, col):
    gone = [d for d in DAMAGE[row] if d[0] <= col]
    crest = lambda p: at(*p, HIGH)  # noqa: E731
    middle = sum((crest(p) for p in (L, F, T, RIGHT[row][-1])), Vector()) / 4
    lines = {"front": [(4.6, 33.2), (33.0, 43.6)] if row == 6 else [L, (35.5, 41.9)], "right": RIGHT[row], "back": REAR[row] + [T], "left": [(35.0, 2.0), (6.6, 29.2)]}
    paths = {k: Path([crest(p) for p in v], middle) for k, v in lines.items()}
    b.rnd.seed("breaks")
    breaks = {k: Breaks(HIGH, b.rnd) for k in lines}
    round_towers = {"L": L, "F": F}
    if row >= 4:
        round_towers["R"] = R
    if row == 6:
        round_towers["Q"] = (73.6, 40.0)
    for k, p in paths.items():
        for px in round_towers.values():
            breaks[k].clear(p, at(*px, HIGH), TOWER - 0.24)
    for d in gone:
        if d[1] == "notch":
            p = paths[d[2]]
            breaks[d[2]].notch(p.near(crest(d[3])), d[4], d[5])
        elif d[1] == "hole":
            p = paths[d[2]]
            breaks[d[2]].hole(p.near(at(*d[3], d[4])), d[4], d[5])
        elif d[1] == "rubble":
            rubble(b, *d[2:])
        elif d[1] == "beams":
            rubble(b, d[2], (9, 5), d[3], "beam", 0.3)
    pale = row == 6
    for k in lines:
        b.rnd.seed(k)
        stone_wall(b, paths[k], breaks[k], foot=RISE[row] if k == "right" else 0.0)
    for name, px in round_towers.items():
        b.rnd.seed("tower " + name)
        broken = [n for d in gone if d[1] == "tower" and d[2] == name for n in d[3]]
        sunk = any(d[1] == "sunk" and d[2] == name for d in gone) or bool(broken and min(n[2] for n in broken) < 0.92)
        tower(b, at(*px, HIGH + 0.2), TOWER, broken, HIGH + 0.2, "crown" if pale else "wall", "gilt" if pale else "floor", sunk)
    if row in (2, 3):       # the last corner has a square turret's worth of thicker wall only
        p, out = paths["right"](paths["right"].long)
        b.box("wall", (p.x, p.y, HIGH / 2), (0.42, 0.1, 0), (-0.1, 0.42, 0), (0, 0, HIGH / 2 + 0.05))
    for foot in PROPS[row]:
        s = paths["right"].near(at(*foot, 0.0))
        if breaks["right"].top(s) > HIGH * 0.75:
            buttress(b, foot, paths["right"])
    gate(b, paths["front"], (20.6, 55.0), 0.36, 0.95, 1.5)
    yard(b, list(paths.values()), RISE[row])
    # The keep, and from row 3 on the lower house in the yard.
    keep = House((29.6, 15.2), (41.2, 1.9), (34.6, 21.2), 5.0, 6.3)
    w, g = 2 * keep.half, keep.long
    knocks = [d for d in gone if d[1] == "keep"]
    keep.build(b, [(w * d[2], d[3], d[4]) for d in knocks], [(at(*d[2], 6.0), d[3]) for d in gone if d[1] == "roof"],
               [(0.25, w - 0.25, 3, z, 0.2, 0.36) for z in (1.4, 2.7, 3.9)] + [(w + 0.5, w + g - 0.4, 4, z, 0.2, 0.36) for z in (2.4, 3.8)])
    if row >= 3:
        far = {3: (62.0, 30.6), 4: (62.0, 30.6), 5: (70.0, 37.4), 6: (67.5, 35.6)}[row]
        low = House((51.0, 20.4) if not pale else (51.0, 22.4), far, (45.0, 27.4) if not pale else (44.4, 29.6), 3.3, 4.5, "keep", "low")
        w, g = 2 * low.half, low.long
        low.build(b, [], [(at(*d[2], 4.0), d[3]) for d in gone if d[1] == "low"],
                  [(w + 0.2, w + g - 0.2, max(4, int(g / 0.55)), z, 0.18, 0.34) for z in (1.2, 2.3)] + [(w + g + 0.2, 2 * w + g - 0.2, 3, z, 0.18, 0.34) for z in (1.2, 2.3)])


# --- The palisades: rows 0 and 1 ----------------------------------------------------------------------

LOG = 4.8
STAKES = {0: [(31.0, 42.0), (41.0, 40.4), (50.6, 33.6), (57.0, 27.4), (56.8, 20.0), (51.8, 8.2), (43.0, 3.6), (36.4, 2.6)],
          1: [(28.4, 40.4), (39.6, 42.4), (49.8, 33.8), (56.4, 26.6), (56.0, 19.6), (50.6, 7.6), (43.0, 3.6), (36.4, 2.6)]}
LEAN = [((40.0, 59.4), (38.0, 44)), ((50.4, 54.6), (47, 40)), ((56.4, 48.8), (53, 36)), ((60.6, 40.2), (57, 30))]
WOOD = [
    (1, "notch", (38.4, 43.0), 0.45, 0.72), (1, "poles",),
    (2, "roof", (35.4, 11.4), 0.55), (2, "gate",), (2, "fallen", 3),
    (3, "roof", (38.0, 7.4), 0.85), (3, "panel",),
    (4, "tower",), (4, "notch", (19.0, 35.0), 1.25, 0.62), (4, "splinters", (18, 61.4), (10, 4), 46),
    (5, "roof", (36.0, 14.0), 1.05), (5, "tower",), (5, "splinters", (33, 34), (6, 4), 14),
]


def palisade(b, path, breaks, ground=0.0):
    """Stakes side by side, pointed, no two of a height; a broken one ends in splinters."""
    n = int(path.long / 0.4)
    for k in range(n):
        s = path.long * (k + 0.5) / n
        p, out = path(s)
        top = breaks.top(s)
        r = b.rnd.uniform(0.175, 0.215)
        broken = top < LOG - 0.05
        high = min(top, LOG) + b.rnd.uniform(-0.12, 0.12) - 0.25
        if high < 0.5:
            continue
        lean = out * b.rnd.uniform(-0.05, 0.05)
        b.pole("stake", p + lean * 0.4 + Vector((0, 0, ground + b.rnd.uniform(-0.15, 0.1) * (ground > 0))), p + lean + Vector((0, 0, max(high, ground + 0.2))), r * 1.06, r, 9, b.rnd.uniform(0.3, 0.5) if broken else 0.3, "tip")
    for z in (1.5, LOG - 0.75):
        for j in range(len(path.p) - 1):
            a, c = path.p[j], path.p[j + 1]
            m = path((path.s[j] + path.s[j + 1]) / 2)[1] * -0.28
            steps = max(1, int((c - a).length / 0.8))
            for i in range(steps):
                s = path.s[j] + (c - a).length * (i + 0.5) / steps
                if breaks.top(s) > z:
                    b.pole("beam", a.lerp(c, i / steps) + m + Vector((0, 0, z)), a.lerp(c, (i + 1) / steps) + m + Vector((0, 0, z)), 0.08, sides=6)
    walkway(b, path, breaks, LOG - 0.5, -0.85, -0.2)


def wooden(b, row, col):
    gone = [d for d in WOOD if d[0] <= col]
    crest = lambda p: at(*p, LOG)  # noqa: E731
    line = STAKES[row]
    middle = sum((crest(p) for p in (L, line[0], T, line[3])), Vector()) / 4
    front = Path([crest(p) for p in ((8.0, 30.4), line[0])], middle)
    right = Path([crest(p) for p in line[:6]], middle)
    back = Path([crest(p) for p in line[5:]], middle)
    left = Path([crest(p) for p in (line[-1], (8.0, 29.6))], middle)
    b.rnd.seed("breaks")
    breaks = {id(p): Breaks(LOG, b.rnd) for p in (front, right, back, left)}
    for p in (front, left):
        breaks[id(p)].clear(p, at(*L, LOG), 1.0)
    flat = any(d[1] == "panel" for d in gone)
    for d in gone:
        if d[1] == "notch":
            p = min((front, right), key=lambda q: (q(q.near(crest(d[2])))[0] - Vector((*crest(d[2]).xy, 0))).length)
            breaks[id(p)].notch(p.near(crest(d[2])), d[3], d[4])
        elif d[1] == "splinters":
            rubble(b, d[2], d[3], d[4], "beam", 0.16)
    if flat:
        s = right.near(crest((56.6, 19.6)))
        breaks[id(right)].notch(s, 1.75, 0.3, 6.0)
        p, out = right(s)
        side = Vector((-out.y, out.x, 0))
        for k in range(9):                      # the stakes that stood there, lying outwards still held together
            foot = p + side * (0.4 * (k - 4)) + out * 0.1 + Vector((0, 0, 2.3))
            tip = p + side * (0.44 * (k - 4)) + out * b.rnd.uniform(4.3, 4.7) + Vector((0, 0, 1.0))
            b.pole("stake", foot, tip, 0.2, 0.19, 9, 0.3, "tip")
        for x in (1.0, 3.6):
            z = 2.3 - 1.3 * x / 4.5 + 0.24
            b.pole("beam", p + side * -1.8 + out * x + Vector((0, 0, z)), p + side * 1.8 + out * x + Vector((0, 0, z)), 0.09, sides=6)
    for k, p in enumerate((front, right, back, left)):
        b.rnd.seed("palisade %d" % k)
        palisade(b, p, breaks[id(p)], RISE[row] if k == 1 else 0.0)
    if any(d[1] == "poles" for d in gone) and not flat:
        s = right.near(crest((57.0, 22.0)))
        breaks_at = crest((57.6, 22.4)) - Vector((0, 0, 0.3))
        for end, z in (((70.0, 16.6), 4.6), ((70.6, 22.0), 4.2), ((69.0, 24.6), 3.6), ((63.4, 18.2), 4.6)):
            b.pole("beam", breaks_at, at(*end, z), 0.13, 0.07, 7, 0.2, "tip")
    # The round tower of stakes at the left corner, with its floor of boards.
    where, n = at(*L, LOG), 21
    fallen = sum(1 for d in gone if d[1] == "tower")
    b.rnd.seed("tower")
    for k in range(n):
        a = math.tau * k / n
        high = LOG + 0.05 + b.rnd.uniform(-0.1, 0.1)
        if fallen:
            high -= (0.75 + 0.35 * fallen) * (1.0 + 0.3 * math.sin(a * 3 + 1)) * (1.15 if math.sin(a) < 0.3 else 0.8)
        p = Vector((where.x + 1.1 * math.cos(a), where.y + 1.1 * math.sin(a), 0))
        b.pole("stake", p, p + Vector((0, 0, high - 0.25)), 0.21, 0.19, 9, 0.28 if not fallen else b.rnd.uniform(0.25, 0.6), "tip")
    z = LOG - 0.55 if not fallen else 1.6
    b.face("walk", [(where.x + math.cos(math.tau * k / 24), where.y + math.sin(math.tau * k / 24), z) for k in range(24)],
           [(math.cos(math.tau * k / 24), math.sin(math.tau * k / 24), 2.0) for k in range(24)])
    # The poles that hold the wall up from outside.
    down = any(d[1] == "fallen" for d in gone)
    for k, (foot, head) in enumerate(LEAN):
        if k == 3 and down:
            b.pole("beam", at(59.0, 40.4, 0.4), at(66.8, 39.8, 0.3), 0.16, 0.13, 8)
            continue
        if row == 1:
            foot = (foot[0] - 1.0 + (2.0 if k == 0 else 0), foot[1] + (1.0 if k == 0 else 0))
        q = at(*foot, 0.0)
        p, out = right(right.near(q))
        b.pole("beam", q, p + out * 0.22 + Vector((0, 0, 3.2)), 0.19, 0.15, 8)
    gate(b, front, (21.4, 53.6), 0.26, 1.1, 1.8, "beam", col < 2)
    p, out = front(front.near(at(21.4, 53.6, 0.6)))
    b.box("walk", p + out * 0.7 + Vector((0, 0, 0.06)), Vector((-out.y, out.x, 0)) * 0.55, out * 0.4, (0, 0, 0.05))
    if col >= 2:                                 # the gate lies before it
        for k in range(5):
            b.box("beam", at(14.0, 60.0, 0.1) + Vector((-out.y, out.x, 0)) * (0.24 * (k - 2)), Vector((-out.y, out.x, 0)) * 0.09, (out + Vector((0.4, 0, 0))) * 0.62, (0, 0, 0.05))
        for s in (-0.35, 0.35):
            b.box("beam", at(14.0, 60.0, 0.2) + out * s, Vector((-out.y, out.x, 0)) * 0.6, out * 0.07, (0, 0, 0.04))
    if row == 1:                                 # the platform for guns over the front corner
        a, c = crest(line[0]), crest(line[1])
        d = (c - a).normalized()
        inward = Vector((-d.y, d.x, 0))
        m = (a + c) / 2 + inward * 0.75
        b.box("dark", (m.x, m.y, LOG - 0.62), d * ((c - a).length / 2 - 0.2), inward * 0.62, (0, 0, 0.03))
        for k in (-0.45, 0.45):
            g = m + d * k
            b.box("beam", (g.x, g.y, LOG - 0.44), d * 0.17, inward * 0.34, (0, 0, 0.12))
            b.pole("dark", (g + inward * 0.35).to_2d().to_3d() + Vector((0, 0, LOG - 0.24)), (g - inward * 0.75).to_2d().to_3d() + Vector((0, 0, LOG - 0.12)), 0.12, 0.09, 9)
    if row == 1 and col:                         # a great cask, blown off the platform
        m, long = at(40.6, 57.6, 0.8), Vector((-0.5, -0.86, 0.1)).normalized()
        b.rnd.seed("cask")
        for a, c, r0, r1 in ((-0.75, 0.0, 0.68, 0.84), (0.0, 0.75, 0.84, 0.68)):
            b.pole("walk", m + long * a, m + long * c, r0, r1, 16, own=7.0)
        b.pole("dark", m + long * 0.74, m + long * 0.76, 0.56, 0.56, 16)
        for a in (-0.7, -0.3, 0.3, 0.7):
            b.pole("beam", m + long * (a - 0.05), m + long * (a + 0.05), 0.87 - 0.24 * abs(a) ** 1.5, None, 16)
        rubble(b, (47.5, 61), (6, 4), 14, "beam", 0.12)
    yard(b, [front, right, back, left], RISE[row])
    for px in (line[0], line[5], line[-1]):      # boards where two walks meet
        p, z = crest(px), LOG - 0.49
        inward = (Vector((middle.x, middle.y, 0)) - Vector((p.x, p.y, 0))).normalized() * 0.55
        if breaks[id(right)].top(right.near(p)) > z - 0.4:
            b.face("walk", [(p.x + inward.x + 0.5 * math.cos(math.tau * k / 10), p.y + inward.y + 0.5 * math.sin(math.tau * k / 10), z) for k in range(10)],
                   [(0.5 * math.cos(math.tau * k / 10), 0.5 * math.sin(math.tau * k / 10), 5.0) for k in range(10)])
    hall = House((30.2, 15.0), (41.4, 1.8), (35.4, 21.6), 4.7, 6.2)
    w, g = 2 * hall.half, hall.long
    knock = [(w * 0.72, 1.0, 0.45)] if col >= 5 else []
    hall.build(b, knock, [(at(*d[2], 5.9), d[3]) for d in gone if d[1] == "roof"],
               [(0.25, w - 0.25, 3, z, 0.18, 0.34) for z in (1.2, 2.4, 3.6)] + [(w + 0.5, w + g - 0.4, 4, 3.2, 0.18, 0.34)])


# --- Row 7: the town without a fort --------------------------------------------------------------------

def town(b):
    ring = 72
    for i in range(8):
        for k in range(ring):
            q = []
            for x, y in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)):
                a, r = math.tau * y / ring, x / 8
                p = at(45.6 + 45.0 * r * math.cos(a), 37.6 + 28.5 * r * math.sin(a), 0.0)
                q.append(((p.x, p.y, 0.012), (r, 0, 0)))
            b.face("green", [v for v, _ in q][::-1], [e for _, e in q][::-1])
    houses = [((38.8, 23.6), (48.4, 9.4), (43.0, 30.4), 3.5, 5.0, "church", "roof", ((0.3, 0.7, 1, 1.0, 0.3, 0.9),), (3, 1.2, 0.26, 1.2)),
              ((24.6, 16.4), (31.2, 15.4), (25.4, 22.4), 1.7, 2.7, "white", "roof", (), (2, 0.6, 0.2, 0.4)),
              ((16.0, 37.0), (22.8, 32.0), (18.6, 41.8), 1.1, 2.0, "white", "roof", (), (2, 0.4, 0.2, 0.36)),
              ((59.6, 18.8), (72.0, 18.2), (59.4, 25.4), 2.0, 3.1, "ochre", "low", (), (6, 0.4, 0.18, 0.4)),
              ((60.4, 38.2), (53.6, 27.0), (54.6, 41.6), 2.6, 3.9, "white", "low", ((0.2, 0.8, 2, 0.5, 0.2, 0.4), (0.2, 0.8, 2, 1.5, 0.2, 0.4)), (3, 1.4, 0.2, 0.4)),
              ((68.0, 40.6), (78.0, 37.0), (73.4, 50.0), 1.3, 2.8, "ochre", "low", ((0.3, 0.7, 1, 0.3, 0.24, 0.6),), (4, 0.5, 0.2, 0.4))]
    for near, far, eave, ze, zr, wall, roof, gable, (count, z, wide, tall) in houses:
        h = House(near, far, eave, ze, zr, wall, roof)
        w, g = 2 * h.half, h.long
        front = [(w * s0, w * s1, n, zz, a, c) for s0, s1, n, zz, a, c in gable]
        h.build(b, (), (), front + [(w + 0.3, w + g - 0.3, count, z, wide, tall), (2 * w + g + 0.3, 2 * w + 2 * g - 0.3, count, z, wide, tall)])
        if wall != "church":
            p = h.at(h.long * 0.7, 0.35, h.zr)
            b.box("white", p + Vector((0, 0, -0.1)), h.d * 0.16, h.n * 0.13, (0, 0, 0.55))
    # The church's tower, at the nave's near end, under its tall red spire.
    d = (at(48.4, 9.4, 5.0) - at(38.8, 23.6, 5.0)).normalized()
    n = Vector((d.y, -d.x, 0))
    m, half, high = at(34.4, 21.6, 6.3), 0.62, 6.3
    m = Vector((m.x, m.y, 0))
    path = Path([m + d * (half * i) + n * (half * j) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))], m, True)
    courses(b, "church", path, Breaks(high, b.rnd), 0.2)
    apex, eave = m + Vector((0, 0, high + 3.0)), half * 1.18
    base = [m + d * (eave * i) + n * (eave * j) + Vector((0, 0, high - 0.04)) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    slope = math.hypot(3.0, eave)
    for k in range(4):
        p, q = base[k], base[(k + 1) % 4]
        for j in range(12):
            a, c = j / 12, (j + 1) / 12
            pts = [apex.lerp(p, a), apex.lerp(q, a), apex.lerp(q, c), apex.lerp(p, c)]
            ats = [(-eave * a, slope * a, k), (eave * a, slope * a, k), (eave * c, slope * c, k), (-eave * c, slope * c, k)]
            b.face("roof", pts[::-1], ats[::-1])
    b.pole("frame", apex - Vector((0, 0, 0.1)), apex + Vector((0, 0, 0.5)), 0.03, sides=5)
    for z in (3.4, 4.9):
        for out in (-d, n, -n):
            side = Vector((-out.y, out.x, 0))
            b.box("pane", m + out * (half + 0.01) + Vector((0, 0, z)), side * 0.12, out * 0.02, (0, 0, 0.3))
    # The low limewashed walls between the gardens, and trees.
    for p, q in (((7.6, 51.4), (14.4, 46.6)), ((35.6, 49.2), (36.6, 43.4)), ((46.0, 50.2), (48.0, 53.0)), ((55.0, 53.2), (61.0, 59.4)), ((74.0, 51.6), (82.0, 47.4))):
        p, q = at(*p, 0.0), at(*q, 0.0)
        side = (q - p).normalized()
        b.box("lime", (p + q) / 2 + Vector((0, 0, 0.13)), (q - p) / 2, Vector((-side.y, side.x, 0)) * 0.07, (0, 0, 0.13))
    for u, v, r in ((21, 24, 0.5), (13, 32, 0.42), (29, 33, 0.4), (78, 30, 0.5), (80, 36, 0.42), (66, 34.5, 0.38), (27, 48, 0.44), (41, 56, 0.4), (66, 57, 0.46), (55, 20, 0.42), (16, 27, 0.36), (81, 54, 0.4), (51, 45, 0.34)):
        q = at(u, v, 0.0)
        b.pole("beam", q, q + Vector((0, 0, r * 1.3)), 0.06, sides=6)
        for _ in range(5):
            blob(b, q + Vector((b.rnd.uniform(-0.5, 0.5) * r, b.rnd.uniform(-0.5, 0.5) * r, r * b.rnd.uniform(1.2, 2.0))), r * b.rnd.uniform(0.5, 0.75))


def blob(b, m, r, n=9, rows=6):
    pts = [[m + Vector((math.sin(math.pi * j / rows) * math.cos(math.tau * i / n), math.sin(math.pi * j / rows) * math.sin(math.tau * i / n), math.cos(math.pi * j / rows))) * (r * b.rnd.uniform(0.82, 1.12))
            for i in range(n)] for j in range(rows + 1)]
    for j in range(rows):
        for i in range(n):
            k = (i + 1) % n
            b.face("leaf", [pts[j][i], pts[j + 1][i], pts[j + 1][k], pts[j][k]])


# --- Rendering ---------------------------------------------------------------------------------------

def main():
    os.makedirs(V.OUT, exist_ok=True)
    rows = [int(v) for v in V.opts["rows"].split(",")] if "rows" in V.opts else range(8)
    cols = [int(v) for v in V.opts["cols"].split(",")] if "cols" in V.opts else range(6)
    for row in rows:
        for col in cols:
            if row == 7 and col:
                continue
            sc = V.scene(PX, AT, FRAME)
            sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.32
            bpy.data.objects["sun"].data.energy = 5.2
            b = Build(row)          # every piece starts from a seed of its own, so what stands looks the same in every frame of a row
            if row < 2:
                wooden(b, row, col)
            elif row < 7:
                castle(b, row, col)
            else:
                town(b)
            parts = b.done(materials(row))
            water = V.plane("water", None)
            water.is_shadow_catcher = True
            water.hide_render = True
            V.shoot(sc, os.path.join(V.OUT, "fort_%d_%d.png" % (row, col)), SAMPLES)
            water.hide_render = False
            sun = bpy.data.objects["sun"]
            toward = Vector((math.sin(V.SUN) * math.cos(SHADE_UP), math.cos(V.SUN) * math.cos(SHADE_UP), math.sin(SHADE_UP)))
            sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
            for o in parts:
                o.visible_camera = False
                if o.name.startswith("green"):
                    o.hide_render = True
            V.shoot(sc, os.path.join(V.OUT, "fort_shadow_%d_%d.png" % (row, col)), 24)
        print("RENDERED fort", row, flush=True)


if __name__ == "__main__":
    main()
