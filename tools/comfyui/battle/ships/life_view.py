"""The battle's sea life of "Grafikk: ny" (issue 13): BFUN (assets/battle/fun_0..10.png), after the original's own films, with the
camera, the light and the water of the ships (ships_view.py). Every animal is built here in code; there are no models.

    Blender -b -P tools/comfyui/battle/ships/life_view.py -- OUT_DIR [films=0,7,...] [frames=0,3,...] [samples=64]

    0, 1   a dolphin leaping across, left to right and back (36 x 17, 15 frames)
    2, 3   a shark's fin going round in a ring, and the other way round (76 x 49, 18 frames)
    4      the kraken dragging a ship down (79 x 79, 10 frames)
    6      the kraken by itself (58 x 42, 8 frames)
    7, 8   the whale: it comes up, blows, and goes down with its flukes in the air (79 x 33, 22 frames)
    9, 10  five fish leaping (56 x 38, 16 frames)

Film 5, the rings on the water, is effects.py's. The odd film of a pair is the even one's way mirrored, rendered by itself, so that
the light still comes from the right. Every place below is a pixel read off the original's frame. Writes OUT_DIR/fun_<film>_<frame>.png
and its _shadow.png, which sheets.py lays into the sheets.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ships_view as V  # noqa: E402
import sink_view as K  # noqa: E402
from ships_view import S, Y  # noqa: E402

SIZE = {0: (36, 17, 15), 2: (76, 49, 18), 4: (79, 79, 10), 6: (58, 42, 8), 7: (79, 33, 22), 9: (56, 38, 16)}
FRAMES = [int(v) for v in V.opts["frames"].split(",")] if "frames" in V.opts else None
PX = 4.9


class View:
    """The frame being drawn: where its pixels are in the world, mirrored for the odd film of a pair."""
    wide, tall, middle, mirror = 79, 79, (39.5, 39.5), False


def at(u, v, z=0.0):
    return V.place(View.wide - u if View.mirror else u, v, z, PX, View.middle)


def facing(u, v, p):
    """The point at (u, v) as far from the camera as p."""
    back = Vector((0, -math.cos(V.ELEV), math.sin(V.ELEV)))
    a, c = at(u, v, 0.0), at(u, v, 1.0)
    return a + (c - a) * ((p - a).dot(back) / (c - a).dot(back))


def rise(u, v, line):
    """The point at (u, v) that stands over, or hangs under, the place where row `line` of the frame lies on the water."""
    return V.place(View.wide - u if View.mirror else u, v, 0, PX, View.middle, depth=at(u, line).y)


# --- Materials ---------------------------------------------------------------------------------------

def skin(name, back, side, belly, rough=0.32, shine=0.6, spots=0.0, split=(-0.35, 0.15, 0.7), head=None, line=False):
    """An animal's wet skin. "at" on the mesh is (along from the tail in units, how far up it looks -1..1, along from the head)."""
    n = S.Net(name, rough, shine)
    along, up, nose = n.node("SeparateXYZ", n.colour_of("at")).outputs[:3]
    big, fine = n.noise(n.where(), 1.6, 5, 0.6), n.noise(n.where(), 11.0, 4, 0.7)
    wave = n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", big, 0.5), 0.5))
    c = n.mix(n.span(wave, split[0], split[1], 0, 1), S.lin(*belly), S.lin(*side))
    c = n.mix(n.span(wave, split[1], split[2], 0, 1), c, S.lin(*back))
    if head:
        c = n.mix(n.span(nose, head[1], head[2], 1, 0), c, S.lin(*head[0]))
    c = n.times(c, n.span(big, 0.3, 0.7, 0.66, 1.26))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.86, 1.12))
    if spots:
        c = n.mix(n.span(fine, 0.6, 0.68, 0, spots), c, S.lin(200, 208, 214))
    if line:                                # the mouth
        gape = n.math("ABSOLUTE", n.math("SUBTRACT", up, n.math("ADD", 0.24, n.math("MULTIPLY", nose, 0.1))))
        c = n.mix(n.math("MULTIPLY", n.span(gape, 0.02, 0.05, 0.8, 0), n.span(nose, 1.6, 1.8, 1, 0)), c, S.lin(10, 14, 26))
    n.bump(n.math("ADD", big, n.math("MULTIPLY", fine, 0.35)), 0.3, 0.1)
    return n.done(c)


def arm_skin():
    """The kraken: black and slick, its arms paler inside with two rows of suckers."""
    n = S.Net("m_arm", 0.28, 0.7)
    along, up, side = n.node("SeparateXYZ", n.colour_of("at")).outputs[:3]
    big, fine = n.noise(n.where(), 1.8, 5, 0.65), n.noise(n.where(), 9.0, 4, 0.7)
    c = n.mix(n.span(big, 0.4, 0.64, 0, 1), S.lin(30, 28, 34), S.lin(62, 48, 56))
    c = n.mix(n.span(up, -0.35, -0.75, 0, 0.85), c, S.lin(96, 70, 74))
    pace = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", along, 5.5)), 0.5))
    row = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", side), 0.42))
    dot = n.math("ADD", n.math("POWER", n.math("MULTIPLY", pace, 2.6), 2.0), n.math("POWER", n.math("MULTIPLY", row, 4.2), 2.0))
    c = n.mix(n.math("MULTIPLY", n.span(dot, 0.7, 1.0, 1, 0), n.span(up, -0.45, -0.6, 0, 1)), c, S.lin(158, 124, 118))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.7, 1.3))
    n.bump(n.math("ADD", big, n.math("MULTIPLY", fine, 0.6)), 0.5, 0.08)
    return n.done(c)


def hide():
    """The kraken's head: the arms' black, mottled, and furrowed from the eyes back."""
    n = S.Net("m_arm_head", 0.3, 0.7)
    along, up, nose = n.node("SeparateXYZ", n.colour_of("at")).outputs[:3]
    big, fine = n.noise(n.where(), 2.2, 5, 0.65), n.noise(n.where(), 8.0, 4, 0.7)
    fold = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", along, 1.5), n.math("MULTIPLY", up, 3.2), 0.0).outputs[0], 1.0, 3, 0.6)
    c = n.mix(n.span(big, 0.44, 0.62, 0, 1), S.lin(24, 23, 28), S.lin(52, 41, 47))
    c = n.mix(n.span(fine, 0.6, 0.7, 0, 0.35), c, S.lin(104, 88, 92))
    c = n.times(c, n.span(fold, 0.35, 0.65, 0.6, 1.1))
    n.bump(n.math("ADD", n.math("MULTIPLY", fold, 1.0), n.math("ADD", big, n.math("MULTIPLY", fine, 0.4))), 0.7, 0.14)
    return n.done(c)


def glow(name, colour, k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*S.lin(*colour), 1)
    b.inputs["Emission Color"].default_value = (*S.lin(*colour), 1)
    b.inputs["Emission Strength"].default_value = k
    b.inputs["Roughness"].default_value = 0.2
    return m


MADE = {
    "whale": lambda: skin("m_whale", (22, 54, 108), (38, 86, 152), (110, 146, 188), spots=0.3, split=(-0.6, 0.0, 0.8), line=True),
    "dolphin": lambda: skin("m_dolphin", (58, 54, 54), (90, 80, 74), (150, 108, 74), split=(-0.35, 0.12, 0.6)),
    "shark": lambda: skin("m_shark", (40, 42, 46), (52, 54, 58), (90, 92, 94), rough=0.45, shine=0.4),
    "fish": lambda: skin("m_fish", (26, 32, 74), (196, 204, 212), (224, 226, 224), rough=0.25, shine=0.8, split=(-0.5, 0.05, 0.42), head=((226, 172, 72), 0.16, 0.34)),
    "fins": lambda: Y.plain("m_fins", (30, 38, 84), 0.3, 0.4, 0.5), "arm": arm_skin, "eye": lambda: glow("m_eye", (206, 22, 10), 0.3),
    "pupil": lambda: glow("m_pupil", (240, 180, 30), 0.6), "black": lambda: Y.plain("m_black", (8, 9, 12), 0.1, 0.2, 0.8), "drop": lambda: glow("m_drop", (214, 230, 244), 0.25)}


# --- Bodies ------------------------------------------------------------------------------------------

def curve(points, n=90):
    """A smooth line through points, evenly walked: [(place, way on, how far from the start)]."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    fine = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(24):
            t = k / 24
            fine.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    fine.append(p[-2])
    far = [0.0]
    for a, b in zip(fine, fine[1:]):
        far.append(far[-1] + (b - a).length)
    out = []
    for k in range(n + 1):
        want = far[-1] * k / n
        i = min(len(fine) - 2, int(np.searchsorted(far, want, side="right")) - 1)
        t = (want - far[i]) / max(1e-6, far[i + 1] - far[i])
        out.append((fine[i].lerp(fine[i + 1], t), (fine[i + 1] - fine[i]).normalized(), want))
    return out


class Bodies:
    """Smooth pieces by material, each point with its "at"."""

    def __init__(self):
        self.by, self.under = {}, []

    def grid(self, key, rows, ats, closed=True):
        vs, fs, ex = self.by.setdefault(key, ([], [], []))
        b, m = len(vs), len(rows[0])
        for r, a in zip(rows, ats):
            vs.extend(tuple(p) for p in r)
            ex.extend(a)
        for i in range(len(rows) - 1):
            for j in range(m if closed else m - 1):
                k = (j + 1) % m
                fs.append((b + i * m + j, b + i * m + k, b + (i + 1) * m + k, b + (i + 1) * m + j))

    def sweep(self, key, line, half, side=None, sides=22, inward=None):
        """A body round a line that starts at its tail: half(far from the tail, far from the head) is its half breadth and half
        height. `side` is the way its breadth lies; `inward` turns its underside towards a point."""
        long, rows, ats, s = line[-1][2], [], [], None
        for p, d, far in line:
            if side is not None:
                s = (side - d * side.dot(d)).normalized()
            elif s is None:
                s = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((0, 1, 0))).normalized()
            else:
                s = (s - d * s.dot(d)).normalized()
            if inward is not None:
                away = p - inward
                away = away - d * away.dot(d)
                if away.length > 0.05:
                    s = s.lerp(away.normalized().cross(d), 0.35).normalized()
            up = s.cross(d) if side is None and inward is not None else (d.cross(s) if d.cross(s).z >= 0 or side is None else s.cross(d))
            w, h = half(far, long - far)
            ring = [math.tau * k / sides for k in range(sides)]
            rows.append([p + s * (w * math.cos(a)) + up * (h * math.sin(a)) for a in ring])
            ats.append([(far, math.sin(a), math.cos(a) if key == "arm" else long - far) for a in ring])
        self.grid(key, rows, ats)

    def blade(self, key, front, notch, tip, thick, bow=0.18, turn=None):
        """A fin or half a fluke: its leading edge from `front` to `tip`, its trailing edge from `notch`, both bowed."""
        front, notch, tip = Vector(front), Vector(notch), Vector(tip)
        n = (tip - front).cross(notch - front).normalized() if turn is None else turn
        out = (front - notch).normalized()
        cols, rows, ats = 12, [], []
        for i in range(17):
            e = i / 16
            a = front.lerp(tip, e) + out * (bow * (tip - front).length * math.sin(math.pi * e) * 0.9)
            c = notch.lerp(tip, e) + out * (bow * (tip - front).length * math.sin(math.pi * e) * 1.3)
            ring = []
            for k in range(cols * 2):
                x = k / cols if k <= cols else 2 - k / cols
                bulge = thick * math.sin(math.pi * min(1, x ** 0.7)) * (1 - e) ** 0.6 * (1 if k <= cols else -1)
                ring.append(a.lerp(c, x) + n * bulge)
            rows.append(ring)
            ats.append([(e, 0.4, 5.0)] * (cols * 2))
        self.grid(key, rows, ats)

    def fluke(self, key, root, away, tip, thick):
        """Half a whale's tail: from the stock's end `root`, whose way out is `away`, to `tip`."""
        long = (tip - root).length
        back = Vector((0, -math.cos(V.ELEV), math.sin(V.ELEV)))
        away = (away - back * away.dot(back)).normalized()          # spread out to be seen
        lat = (tip - root) - away * (tip - root).dot(away)
        lat = lat.normalized() if lat.length > 0.1 * long else away.orthogonal().normalized()
        n = lat.cross(away)
        lead = (root - away * 0.5 + lat * 0.1, root + lat * (0.72 * long) - away * (0.02 * long), tip)
        trail = (root + away * 0.12, root + lat * (0.12 * long) + away * (0.4 * long), tip)
        bez = lambda q, t: q[0] * (1 - t) ** 2 + q[1] * (2 * t * (1 - t)) + q[2] * (t * t)  # noqa: E731
        cols, rows, ats = 12, [], []
        for i in range(21):
            e = i / 20
            a, c = bez(lead, e), bez(trail, e)
            rows.append([a.lerp(c, k / cols if k <= cols else 2 - k / cols) + n * (thick * math.sin(math.pi * (k / cols % 1.0)) * (1 - e) ** 0.6 * (1 if k <= cols else -1)) for k in range(cols * 2)])
            ats.append([(e, 0.3 + 0.5 * e, 5.0)] * (cols * 2))
        self.grid(key, rows, ats)

    def ball(self, key, p, r, stretch=(1, 1, 1), n=10, m=7):
        rows = [[Vector(p) + Vector((math.sin(math.pi * j / m) * math.cos(math.tau * i / n) * stretch[0], math.sin(math.pi * j / m) * math.sin(math.tau * i / n) * stretch[1],
                                     math.cos(math.pi * j / m) * stretch[2])) * r for i in range(n)] for j in range(m + 1)]
        self.grid(key, rows, [[(0, 0, 5.0)] * n] * (m + 1))

    def drops(self, rnd, p, n, spread, high, size=0.045, back=(0, 0)):
        """Water thrown up from p."""
        for _ in range(n):
            a, r, h = rnd.uniform(0, math.tau), spread * rnd.random() ** 0.6, high * rnd.random() ** 1.4
            self.ball("drop", Vector(p) + Vector((math.cos(a) * r + back[0] * h, math.sin(a) * r + back[1] * h, h + 0.03)), size * rnd.uniform(0.4, 1.0), n=6, m=4)

    def done(self):
        out = []
        for key, (vs, fs, ex) in self.by.items():
            me = bpy.data.meshes.new(key)
            me.from_pydata(vs, [], fs)
            a = me.attributes.new("at", "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.array(ex, np.float32).ravel())
            me.shade_smooth()
            name = "m_" + key
            me.materials.append(bpy.data.materials.get(name) or MADE[key]())
            o = bpy.data.objects.new(key, me)
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return out


# --- The water ---------------------------------------------------------------------------------------

def seen(objs, only=None, clear=()):
    """Where the bodies cut the sea, and what of them is a little way under it: arrays of (x, y) and of (x, y, depth)."""
    cross, under = [np.zeros((0, 2))], [np.zeros((0, 3))]
    for o in objs:
        if o.name.split(".")[0] in ("drop", "rope", "cloth", "flag") or (only and o.name.split(".")[0] not in only):
            continue
        me = o.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        m = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        ed = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get("vertices", ed)
        ed = ed.reshape(-1, 2)
        a, b = co[ed[:, 0]], co[ed[:, 1]]
        cut = (a[:, 2] > 0) != (b[:, 2] > 0)
        a, b = a[cut], b[cut]
        t = (a[:, 2] / (a[:, 2] - b[:, 2] + 1e-9))[:, None]
        cross.append((a + (b - a) * t)[:, :2])
        deep = co[(co[:, 2] < 0.05) & (co[:, 2] > -2.2)]
        if o.name.split(".")[0] not in clear:
            under.append(deep)
    return np.concatenate(cross), np.concatenate(under)


def near(w, pts, cell=0.06):
    """How far every place of the water picture is from the nearest of pts."""
    d = np.full((w.tall, w.wide), 99.0, np.float32)
    if len(pts):
        for x, y in np.unique(np.round(pts / cell).astype(int), axis=0) * cell:
            d = np.minimum(d, (w.x - x) ** 2 + (w.y - y) ** 2)
    return np.sqrt(d)


def water(objs, seed, streaks=(), rings=(), white=1.0, shade=0.55, only=None, broad=0.1, wide=1.0, clear=()):
    """The white round what cuts the sea and the dark of what is under it; streaks are ((x, y), ...) wakes, rings (x, y, r, strength)."""
    half_w, half_h = View.wide / PX / 2 + 1, View.tall / PX / 1.6 + 1
    w = V.Water(-half_w, half_w, half_h, seed, 30)
    n1, n2, n3 = w.noise(0.6, 0.45), w.noise(0.2, 0.16, 3), w.noise(0.32, 0.26, 3)
    cross, under = seen(objs, only, clear)
    a = np.zeros((w.tall, w.wide))
    if len(cross):
        d = near(w, cross)
        a = np.exp(-(d / broad) ** 2) * np.clip(0.55 + 0.5 * n1, 0, 0.9)
        a = np.maximum(a, np.exp(-((d - 0.34) / 0.2) ** 2) * np.clip(n2 * 0.85 - 0.2, 0, 0.7) * wide)
        a = np.maximum(a, np.exp(-((d - 0.75) / 0.11) ** 2) * np.clip(n3 * 0.5 - 0.05, 0, 0.35) * wide)
    for line in streaks:
        p = np.array([(q[0], q[1]) for q in line])
        d, share = np.full((w.tall, w.wide), 99.0), np.zeros((w.tall, w.wide))
        for i in range(len(p) - 1):
            e = p[i + 1] - p[i]
            t = np.clip(((w.x - p[i][0]) * e[0] + (w.y - p[i][1]) * e[1]) / (e @ e + 1e-9), 0, 1)
            q = np.hypot(w.x - p[i][0] - t * e[0], w.y - p[i][1] - t * e[1])
            share = np.where(q < d, (i + t) / (len(p) - 1), share)
            d = np.minimum(d, q)
        spread = 0.07 + 0.2 * share
        a = np.maximum(a, np.exp(-(d / spread) ** 2) * (1 - share) ** 0.8 * np.clip(0.55 + 0.75 * n2, 0, 1) * 0.95)
    for x, y, r, k in rings:
        d = np.hypot(w.x - x, w.y - y) * (1 + 0.05 * n1)
        a = np.maximum(a, np.exp(-((d - r) / 0.13) ** 2) * np.clip(0.4 + 0.6 * n2, 0, 1) * k)
        a = np.maximum(a, np.exp(-(d / (r * 0.7)) ** 2) * np.clip(n3 * 0.9, 0, 1) * k)
    out = [w.lay(np.clip(a * white, 0, 0.96), (0.74, 0.85, 0.95))]
    if len(under) and shade:
        dark = np.zeros((w.tall, w.wide))
        cells = {}
        for x, y, z in under:
            key = (round(x / 0.1), round(y / 0.1))
            cells[key] = max(cells.get(key, -9.0), z)
        for (x, y), z in cells.items():
            r = 0.13 + 0.12 * min(1.5, -min(z, 0))
            dark = np.maximum(dark, np.exp(-((w.x - x * 0.1) ** 2 + (w.y - y * 0.1) ** 2) / r ** 2) * math.exp(min(z, 0) / 0.8))
        o = w.lay(np.clip(dark, 0, 1) * shade, (0.004, 0.03, 0.09))
        o.location.z = -0.002
        out.append(o)
    return out


# --- The whale ---------------------------------------------------------------------------------------

WHALE = ((0, 0.0), (0.06, 0.13), (0.5, 0.17), (1.2, 0.33), (2.0, 0.6), (2.9, 0.92), (3.8, 1.08), (4.6, 1.08), (5.2, 0.98), (5.6, 0.86))


def whale_half(far, nose, slim=1.0):
    r = float(np.interp(far * slim, [k for k, _ in WHALE], [r for _, r in WHALE]))
    return r * min(1.0, (nose / 0.75) ** 0.45 if nose > 0 else 0) * 1.0, r * 0.86 * min(1.0, (nose / 0.75) ** 0.45 if nose > 0 else 0)


# From the frame where it dives: its line from the tail's fork forward, the tips of its flukes, and the water's row under it.
DIVE = {13: (((33, 27.0, -1.5), (40, 0, -0.5), (47, 0, 0.35), (54, 0, 0.5), (61, 0, -0.35), (67, 0, -1.6)), None),
        14: (((42, 0, -1.7), (45, 0, -0.45), (50, 0, 1.0), (57, 0, 1.5), (63.5, 0, 0.5), (68, 0, -1.5), (71, 0, -3.4)), None),
        15: (((51.5, 0, 2.9), (57, 0, 2.6), (62.5, 0, 1.6), (66.5, 0, -0.1), (70, 0, -2.2), (72, 0, -4.2)), ((45.6, 14.4), (45.4, 23.4))),
        16: (((58.6, 0, 3.4), (61.6, 0, 2.1), (64.6, 0, 0.4), (67, 0, -1.7), (69, 0, -4.4)), ((50.8, 14.4), (58.6, 7.2))),
        17: (((63.6, 0, 3.8), (65, 0, 2.2), (66.8, 0, 0.3), (68.4, 0, -1.8), (70, 0, -4.4)), ((56.8, 9.2), (66.6, 7.4))),
        18: (((66.6, 0, 3.0), (66.8, 0, 1.7), (67.2, 0, 0.0), (68, 0, -2.0), (69, 0, -4.4)), ((61.8, 11.2), (71.6, 11.2))),
        19: (((68.6, 0, 1.9), (69.2, 0, 0.8), (69.8, 0, -0.8), (70.4, 0, -2.6), (71, 0, -4.6)), ((70.4, 13.6), (75.6, 19.6))),
        20: (((70.6, 0, 0.5), (71, 0, -0.6), (71.4, 0, -2.0), (71.8, 0, -4.0)), ((66.0, 19.4), (75.4, 19.4))),
        21: (((73, 0, -0.9), (73.2, 0, -2.0), (73.4, 0, -3.4), (73.6, 0, -4.6)), ((70.6, 24.6), (75.4, 24.8)))}
LINE = 25.5


def whale(frame, b, rnd):
    """Its body, its flukes and what it blows."""
    side = Vector((0, 1, 0))
    if frame <= 12:
        c = {0: 9.5, 1: 11.5, 2: 13.4}.get(frame, 17.4 + 4.08 * (frame - 3))
        z = {0: -0.66, 1: -0.5, 2: -0.2, 12: -0.14}.get(frame, -0.08)
        tilt = {0: 0.25, 1: 0.18, 2: 0.08, 11: -0.03, 12: -0.12}.get(frame, 0.0)
        line = curve([at(c + u, LINE - 1.6) + Vector((0, 0, z + dz + tilt * u / 12)) for u, dz in ((-17.5, -0.75), (-13, -0.2), (-7, 0.0), (0, 0.04), (6, 0.0), (12.4, -0.06))])
        b.sweep("whale", line, whale_half, side)
        p, d, _ = line[-13]
        for s in (1, -1):
            b.ball("black", p + Vector((0, -0.9 * s, 0.56)), 0.085)
        tail = [line[0][0]]
        # What it blows: a jet that rises, spreads and falls.
        jet = {3: 1.1, 4: 2.4, 5: 4.0, 6: 5.0, 7: 5.4, 8: 3.2, 9: 2.4, 10: 1.1, 11: 0.4}.get(frame, 0)
        hole = line[-17][0] + Vector((0, 0, 0.88))
        for k in range(int(jet * 60)):
            h = rnd.random() ** (0.8 if frame < 7 else 1.1) * jet
            r = (0.05 + 0.075 * h) * rnd.random() ** 0.5
            a = rnd.uniform(0, math.tau)
            b.ball("drop", hole + Vector((r * math.cos(a) + 0.03 * h, r * math.sin(a), h)), rnd.uniform(0.018, 0.055) * (1.15 - 0.09 * h), n=6, m=4)
        return tail
    spine, tips = DIVE[frame]
    line = curve([at(u, LINE) + Vector((0, 0, z)) for u, _, z in spine])
    b.sweep("whale", line, lambda far, nose: whale_half(far, nose, 0.66 if tips else 0.78), side)
    if tips:
        p, d, _ = line[0]
        for u, v in tips:
            b.fluke("whale", p, -d, facing(u, v, p), 0.09)
    if 15 <= frame <= 19:
        q = min(line, key=lambda t: abs(t[0].z))[0]
        b.drops(rnd, (q.x, q.y, 0), 16, 0.9, 0.7, 0.04)
    return []


# --- The dolphin -------------------------------------------------------------------------------------

DOLPHIN = ((0, 0.06), (0.4, 0.11), (0.9, 0.23), (1.5, 0.38), (2.1, 0.42), (2.6, 0.34), (2.85, 0.24), (3.0, 0.12), (3.25, 0.085), (3.4, 0.02))
# Tail, middle and nose.
LEAP = [((3, 17), (9, 13.2), (14.4, 9.8)), ((5, 14.5), (12, 10), (17.6, 7.4)), ((10, 11), (16.5, 6.6), (21.8, 5.4)), ((11.5, 8.8), (18.5, 5), (24, 4.2)),
        ((12.5, 8), (20, 4.2), (26, 4.4)), ((12.5, 6.2), (20.5, 4.4), (28, 7.2)), ((13.2, 4.8), (21.5, 4.8), (29, 9.4)), ((15, 3.8), (23, 5.8), (30, 10.8)),
        ((17.5, 3.2), (25, 7), (31, 12)), ((20, 4.8), (27, 8.6), (32.5, 14)), ((23, 4.8), (28.5, 10), (33, 16)), ((25.2, 7.2), (30, 12.6), (33.6, 19)), ((28, 9), (31.5, 15), (34, 22)),
        ((30.4, 10.8), (32.4, 18), (34, 25)), None]


def dolphin(frame, b, rnd):
    line_v = 11.8
    if frame <= 4:
        q = at(11 if frame else 12, line_v)
        b.drops(rnd, q, (22, 30, 34, 20, 8)[frame], 0.45 + 0.12 * frame, (0.7, 1.1, 1.3, 0.9, 0.4)[frame], 0.05)
    if 9 <= frame:
        q = at(30.6, line_v)
        b.drops(rnd, q, (14, 26, 34, 34, 26, 14)[frame - 9], 0.6, (0.5, 0.8, 1.1, 1.1, 0.8, 0.4)[frame - 9], 0.05)
    if LEAP[frame] is None:
        return []
    line = curve([rise(u, v, line_v) for u, v in LEAP[frame]], 60)
    k = line[-1][2] / 3.4
    half = lambda far, nose: (lambda r: (r, r * 1.08))(float(np.interp(far / k, [a for a, _ in DOLPHIN], [r for _, r in DOLPHIN])))  # noqa: E731
    side = Vector((0, 1, 0))
    b.sweep("dolphin", line, half, side, 18)
    p, d, _ = line[0]
    up = Vector((-d.z, 0, d.x)) * (1 if d.x > 0 else -1)
    for s in (1, -1):
        b.blade("dolphin", line[4][0], p - d * 0.02, p - d * 0.22 + side * (0.56 * s) + up * 0.05, 0.035, 0.14)
    q, e, _ = line[31]
    n = Vector((-e.z, 0, e.x)) * (1 if e.x > 0 else -1)
    b.blade("dolphin", q + e * 0.3 + n * 0.3, q - e * 0.2 + n * 0.3, q - e * 0.42 + n * 0.88, 0.05, 0.12)
    q, e, _ = line[43]
    n = Vector((-e.z, 0, e.x)) * (1 if e.x > 0 else -1)
    for s in (1, -1):
        b.blade("dolphin", q + side * (0.26 * s) - n * 0.2 + e * 0.12, q + side * (0.26 * s) - n * 0.2 - e * 0.14, q + side * (0.62 * s) - n * 0.55 - e * 0.42, 0.03, 0.1)
        b.ball("black", line[51][0] + side * (0.21 * s) + n * 0.06, 0.035)
    return []


# --- The shark ---------------------------------------------------------------------------------------

ROUND = [(14.5, 13.5), (22, 10.5), (36, 8), (55.6, 12.4), (63, 17.8), (67.5, 26.4), (58.4, 36), (47.4, 41.2), (35, 42.4), (20, 38.6), (13, 33.4), (10, 25.6), (13.6, 16.4), (22, 9.6), (35.6, 7.6),
         (55, 12.6), (62, 18), (67.5, 26)]
OUT = (0.18, 0.5, 0.85, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0.62, 0.36, 0.1)       # how much of the fin is out of the water


def shark(frame, b, rnd):
    way = [at(u, v) for u, v in ROUND]
    p = way[frame]
    d = (way[min(frame + 1, 17)] - way[max(frame - 1, 0)]).normalized()
    side = Vector((-d.y, d.x, 0))
    k = OUT[frame]
    # The fin, swept back; all of it stands as far down as it is not out.
    down = Vector((0, 0, -1.65 * (1 - k) - 0.06))
    b.blade("shark", p + d * 0.68 + down, p - d * 0.62 + down, p - d * 0.78 + Vector((0, 0, 1.65)) + down, 0.09, 0.13, side)
    bend = (way[min(frame + 1, 17)] - p).normalized() if frame < 17 else d
    line = curve([p - d * 2.1 - bend * 0.3 + Vector((0, 0, -0.75)), p - d * 1.1 + Vector((0, 0, -0.62)), p + Vector((0, 0, -0.56 - (1 - k))), p + d * 1.5 + Vector((0, 0, -0.62))], 40)
    prof = ((0, 0.04), (0.6, 0.12), (1.5, 0.36), (2.4, 0.42), (3.1, 0.3), (3.7, 0.04))
    b.sweep("shark", line, lambda far, nose: (lambda r: (r, r * 0.9))(float(np.interp(far, [a for a, _ in prof], [r for _, r in prof]))), None, 14)
    for s in (1, -1):
        b.blade("shark", p + d * 0.75 + side * 0.3 * s + Vector((0, 0, -0.62)), p + d * 0.35 + side * 0.3 * s + Vector((0, 0, -0.62)), p + side * 1.05 * s + Vector((0, 0, -0.7)), 0.03)
    # Its wake, along the way it came.
    trail = curve(way, 340)
    here = min(range(len(trail)), key=lambda i: (trail[i][0] - p).length + (0 if abs(trail[i][2] / trail[-1][2] * 17 - frame) < 4 else 99))
    long = (0.4, 1.0, 2.2, 4.4, 6.0)[frame] if frame < 5 else (3.6, 2.4, 1.2)[frame - 15] if frame > 14 else 6.4
    behind = [trail[i][0] for i in range(here, -1, -6) if trail[here][2] - trail[i][2] < long]
    return [behind] if len(behind) > 1 else []


# --- The fish ----------------------------------------------------------------------------------------

FISH = ((0, 0.05), (0.12, 0.07), (0.4, 0.17), (0.7, 0.2), (0.95, 0.15), (1.1, 0.07), (1.16, 0.01))
# Where each stands in frame 4, and when it comes up and goes down.
SCHOOL = (((17.6, 8.0), 1.6, 13.9), ((32.0, 9.0), 0.8, 13.2), ((9.6, 15.6), 1.7, 12.9), ((19.6, 18.0), 0.0, 14.2), ((14.0, 27.6), 0.9, 13.6))


def fish(frame, b, rnd):
    rings = []
    for (u, v), t0, t1 in SCHOOL:
        x = u + 2.12 * (frame - 4)
        t = (frame - t0) / (t1 - t0)
        ground = at(x, v + 0.36 * (frame - 4) + 2.2)
        lead = at(x + 5, v + 0.36 * (frame - 4) + 6.4) - ground
        ahead = Vector((lead.x, lead.y, 0)).normalized()
        z = 1.12 * math.sin(math.pi * min(max(t, -0.06), 1.06)) - 0.12
        pitch = 0.75 * math.cos(math.pi * min(max(t, 0), 1))
        if -0.08 < t < 1.08:
            d = (ahead + Vector((0, 0, pitch))).normalized()
            m = Vector((ground.x, ground.y, z))
            side = Vector((-ahead.y, ahead.x, 0))
            up = d.cross(side) if d.cross(side).z > 0 else side.cross(d)
            wag = side * (0.07 * math.sin(frame * 1.9 + u))
            line = curve([m - d * 0.58 + wag, m - d * 0.2, m + d * 0.2, m + d * 0.58], 26)
            b.sweep("fish", line, lambda far, nose: (lambda r: (r * 0.62, r * 1.05))(float(np.interp(far, [a for a, _ in FISH], [r for _, r in FISH]))), side, 14)
            p = line[0][0]
            for s in (1, -1):
                b.blade("fins", p + d * 0.08, p - d * 0.04, p - d * 0.24 + up * (0.24 * s), 0.018, 0.1)
            b.blade("fins", m + d * 0.12 + up * 0.17, m - d * 0.2 + up * 0.13, m - d * 0.24 + up * 0.36, 0.015, 0.1)
            for s in (1, -1):
                b.blade("fins", m + d * 0.2 + side * 0.1 * s, m + d * 0.08 + side * 0.1 * s, m - d * 0.12 + side * 0.36 * s + up * 0.06, 0.012, 0.1)
                b.ball("black", line[22][0] + side * (0.075 * s) + up * 0.045, 0.026, n=6, m=4)
        for when, sign in ((t0, -1), (t1, 1)):              # the splash where it comes up and where it goes in
            age = frame - when
            if -0.6 <= age <= 2.4:
                x1 = u + 2.12 * (when - 4)
                q = at(x1 + 1.5 * sign, v + 0.36 * (when - 4) + 2.6)
                b.drops(rnd, q, int(13 * (1 - age / 3.2)), 0.18 + 0.1 * max(age, 0), 0.75 * (1 - abs(age - 0.6) / 2.6), 0.04)
                rings.append((q.x, q.y, 0.14 + 0.13 * max(age, 0), 0.4 * (1 - max(age, 0) / 2.6)))
    return rings


# --- The kraken --------------------------------------------------------------------------------------

def head(b, left, right, line, high=1.0, eye=None, small=0.0):
    """The kraken's head between two columns of the frame, blunt at the eyes and pointed behind."""
    a, c = at(left, line), at(right, line)
    long = (c - a).length
    lift = Vector((0, 0, high * 0.18 - small))
    r = min(1.12, long * 0.3)
    pts = [a + lift, a.lerp(c, 0.35) + lift, a.lerp(c, 0.7) + lift, c + lift * 0.4 - Vector((0, 0, 0.12))]
    mirrored = eye is not None and eye[0] > (left + right) / 2
    prof = lambda x: (math.sin(math.pi * min(1, max(0, x)) ** 0.8) ** 0.55 if 0 < x < 1 else 0.0)  # noqa: E731

    def half(far, nose):
        k = far / max(1e-6, far + nose)
        k = 1 - k if mirrored else k
        w = r * prof(k) * (1.0 - 0.18 * k)
        return w, w * 0.92 * high
    b.sweep("arm_head", curve(pts, 60), half, Vector((0, 1, 0)), 26)
    if eye:
        p = V.place(View.wide - eye[0] if View.mirror else eye[0], eye[1], 0, PX, View.middle, depth=a.y - 0.42)
        b.ball("eye", p, 0.25, (1, 0.8, 0.9), 14, 9)
        b.ball("pupil", p + Vector((0, -0.13, 0.1)), 0.095, n=10, m=6)
        b.ball("black", p + Vector((0, -0.2, 0.15)), 0.045, n=8, m=5)


MADE["arm_head"] = lambda: hide()


def arm(b, pts, thick=0.42, thin=0.08, inward=None):
    line = curve(pts, 110)
    b.sweep("arm", line, lambda far, nose: (lambda r: (r, r * 0.92))((thin + (thick - thin) * (nose / (far + nose)) ** 0.85) * min(1.0, (nose / 0.12 + 0.02) ** 0.5)), None, 18, inward)


# The kraken by itself: the head (from, to, its row, its height), the eye, and the arms from their foot to their tip: (u, v, the row
# of the water they stand over).
ALONE = [
    dict(head=(35.4, 42.2, 30.6, 0.5), arms=(((33.6, 28, 26), (32.4, 25, 26), (30.4, 23.4, 26)),), thick=0.26),
    dict(head=(30.4, 40.6, 29.6, 0.8), arms=(((31.8, 28, 25.5), (29.4, 23.4, 25.5), (25.6, 18.4, 25.5)),), thick=0.3),
    dict(head=(30.2, 44, 29.2, 0.95), eye=(30.0, 27.4), arms=(((31.4, 27, 25), (31, 21, 25), (30.6, 15.6, 25), (27.8, 12.8, 25), (24, 14.8, 25)), ((27.4, 34.4, 32.6), (23, 31.2, 32.6), (18.8, 28.8, 32), (14.6, 28.8, 31)))),
    dict(head=(28.6, 46, 29.6, 1.0), eye=(30.0, 26.8), arms=(((33.6, 28, 26), (31.4, 22.6, 26), (31.2, 17.4, 26), (34.4, 13.4, 26), (34, 9.6, 26), (29.8, 8.4, 26)), ((30, 34, 32.5), (24.4, 32.6, 33), (18.6, 28.6, 32), (14, 26.4, 31), (10, 27, 30)),
                                                             ((30, 31, 29.5), (27, 28.6, 30), (25.6, 25.2, 30), (22.6, 24, 29.5), (20.4, 25.6, 29)))),
    dict(head=(28.8, 48.4, 30.4, 1.08), eye=(27.6, 27.2), arms=(((32.4, 27, 27), (27.4, 21.6, 27), (25.8, 15.6, 27), (28.2, 9.4, 27), (28, 4.6, 27), (24, 2.6, 27), (20, 4.6, 27), (19.6, 7.8, 27)),
                                                               ((31, 33, 32.5), (24, 31, 33), (17.4, 27, 33), (12.4, 22.8, 32), (8.6, 24, 31), (6.4, 27.4, 30)), ((29, 30, 30), (25.4, 27, 30), (22.4, 22.4, 30), (18.6, 20.4, 30), (15, 21.4, 30)))),
    dict(head=(33.8, 46, 30, 0.85), arms=(((35.6, 24.6, 23.5), (31.6, 20, 23.5), (29.8, 14, 23.5), (27, 9.4, 23.5), (22.4, 7.4, 23.5)), ((30.6, 26.4, 25), (27.6, 21.6, 25), (25.4, 16, 25), (21, 13.6, 25), (17.4, 17, 25)),
                                          ((26.4, 29, 28), (23.6, 25, 28), (20.4, 23.6, 28), (17, 26.6, 28))), thick=0.3),
    dict(head=(34.4, 41.6, 30.8, 0.55), arms=(((30, 26.4, 25), (27.4, 20.4, 25), (23.6, 16, 25), (20, 16, 25), (18, 19.8, 25)), ((24.6, 28, 26.6), (21.6, 23.2, 26.6), (18.6, 21.8, 26.6), (16, 24.6, 26.6))), thick=0.28),
    dict(head=(33.4, 38.6, 30.4, 0.45), arms=(((32.6, 27, 25), (31, 23.8, 25), (28.6, 22.4, 25)),), thick=0.22),
]


def kraken(frame, b, rnd):
    f = ALONE[frame]
    left, right, line, high = f["head"]
    head(b, left, right, line, high, f.get("eye"), max(0.0, 0.9 - high) * 0.3)
    for pts in f["arms"]:
        arm(b, [rise(u, v, l) for u, v, l in pts], f.get("thick", 0.42))
    q = at((left + right) / 2, line)
    for pts in f["arms"]:
        p = at(pts[0][0], pts[0][2])
        b.drops(rnd, p, 12, 0.5, 0.45, 0.04)
    b.drops(rnd, q, 20, 1.6, 0.35, 0.04)


# --- The kraken and the ship ----------------------------------------------------------------------------

TOP = (4, 5, 6, 6.6, 7.6, 9.4, 12.4, 15.4, 24.4, 34.4)      # the row of the mainmast's top in each frame
FOLD = (0, 1, 2, 3, 3.5, 3.5, 3, 2, 2, 2)                      # how far the two halves of the broken hull lean towards the break
SAG = (0, 0.1, 0.35, 0.6, 0.85, 0.6, 0.3, 0, 0, 0)           # and how much deeper they lie there than the masts say
# The head as above; the arm round the mainmast (its foot, a point on the way, then the row its ring lies at) and the others.
DRAG = [
    dict(arms=(((29, 49.6, 47), (27.4, 45.6, 47), (27.4, 41.8, 47), (29.4, 40.4, 47)), ((35.4, 54, 51.4), (33.6, 49.6, 51.4), (33.8, 45.4, 51.4), (36, 44, 51.4))), thick=0.3),
    dict(head=(16.6, 22, 53, 0.45), arms=(((29.4, 48, 46.4), (28.4, 42.6, 46.4), (29, 38, 46.4), (32, 36, 46.4)), ((38, 54.4, 51.6), (35.4, 49.8, 51.6), (35.6, 45.4, 51.6), (39.2, 42.4, 51.6)), ((42, 44, 42.4), (41, 40.4, 42.4), (39, 38.6, 42.4))), thick=0.32),
    dict(head=(13.6, 22, 52.6, 0.65), arms=(((27.6, 48.6, 46), (28, 42.6, 46), (29.4, 36.6, 46), (31.4, 30, 46), (33.4, 28, 46)), ((34, 52.8, 50.6), (35, 48, 50.6), (38, 43.8, 50.6), (42.4, 42, 50.6)), ((33.4, 45, 43), (34.4, 40, 43), (37.4, 37.6, 43), (40.8, 40, 43))), thick=0.34),
    dict(head=(11.6, 24.4, 52.8, 0.85), ring=((23.4, 47.4, 46), (28, 40.4, 45), 26.6), arms=(((31, 53, 51), (34, 47.6, 51), (39, 43, 51), (43.4, 42, 51), (46.6, 44.4, 51)), ((31, 46.4, 44.6), (32.4, 40.4, 44.6), (36.6, 36.8, 44.6), (41.4, 39.4, 44.6)))),
    dict(head=(10.6, 30.6, 52.2, 1.08), eye=(30.4, 47.6), ring=((28.4, 48, 48.4), (33.2, 39.6, 46), 28.4), arms=(((29, 53.6, 52.6), (35, 51.6, 53), (40.4, 48.4, 53), (44, 43.8, 52), (47.6, 43.4, 51), (50.8, 46.6, 50)), ((34, 49.4, 48), (36.2, 44.6, 48), (39.8, 41, 48), (43.6, 41.6, 48)))),
    dict(head=(11.8, 30.8, 51.4, 1.08), eye=(30.6, 46.8), ring=((28.8, 47.4, 48), (33.4, 40, 46), 29.6), arms=(((29.4, 53, 52.4), (35, 53, 53.4), (40.4, 52, 53.4), (45, 47.4, 52.4), (49.4, 47.6, 51)), ((33, 49, 47.6), (35.4, 45, 47.6), (39, 42.4, 47.6), (42, 44, 47.6)))),
    dict(head=(16.6, 33.8, 53, 1.0), eye=(32.4, 48.6), ring=((31, 49.6, 49.6), (32.6, 41, 47), 33), arms=(((32, 55, 54), (38, 55.6, 55), (42.6, 53, 55), (46.4, 49, 53.6), (50.8, 49.6, 52)), ((35, 51, 49.6), (37, 47.8, 49.6), (40.6, 47.4, 49.6)))),
    dict(head=(17.8, 31.6, 53.6, 0.8), eye=(32.0, 51.4), ring=((33.4, 50.4, 49), (33.6, 42, 47), 36.6), arms=(((36, 58, 56), (40.6, 55, 56), (45.4, 51, 55), (50, 49.4, 53.4)), ((38.6, 52, 50.6), (41, 48.4, 50.6), (44.4, 48.6, 50.6)))),
    dict(head=(18, 28, 52, 0.6), arms=(((27, 50, 46.6), (29.4, 43.4, 46.6), (32.6, 39.4, 46.6), (36, 38.8, 46.6), (38.4, 41.6, 46.6)),), thick=0.32),
    dict(head=(19, 25, 52, 0.42), arms=(((26.4, 49, 46), (28, 44.4, 46), (30.2, 43.6, 46)),), thick=0.24),
]


def halves(r, h):
    """The frigate of the sinking films, broken in two abaft the foremast."""
    skin_, rail = Y.loft(r, h["loft"])
    V.decks(r, h, skin_, rail)
    K.bare(r, h, skin_, rail)
    parts = r.done(V.materials("frigate", (112, 60, 46)), Matrix.Identity(4), {"cloth": "cloth", "flag": "cloth", "hull": "side"})
    out = []
    for away in (1, -1):                    # what lies aft of the break, then what lies before it
        mine = []
        for o in parts:
            c = o.copy()
            c.data = o.data.copy()
            bpy.context.scene.collection.objects.link(c)
            bm = bmesh.new()
            bm.from_mesh(c.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.1, 0, 0), plane_no=(away, 0, 0), clear_outer=True)
            bm.to_mesh(c.data)
            bm.free()
            mine.append(c)
        out.append(mine)
    for o in parts:
        bpy.data.objects.remove(o)
    return out


def sunk(row, turn):
    """How deep the ship lies when the top of its mainmast stands at a row of the frame."""
    top = turn @ Vector((-1.52, 0, 9.1))
    return top.z - V.place(View.middle[0] + top.x * PX, row, 0, PX, View.middle, depth=top.y).z


def drag(frame, b, rnd, ship, turn):
    deep = sunk(TOP[frame], turn) - sunk(TOP[0], turn)
    for mine, sign in zip(ship, (-1, 1)):
        lean = Matrix.Translation((0.1, 0, 0)) @ Matrix.Rotation(math.radians(-sign * FOLD[frame]), 4, "Y") @ Matrix.Translation((-0.1, 0, 0))
        for o in mine:
            o.matrix_world = turn @ Matrix.Translation((0, 0, -deep - SAG[frame])) @ lean
    for mine in ship:                       # the stays go under with the bowsprit
        for o in mine:
            o.hide_render = frame >= 8 and o.name.startswith("rope")
    f = DRAG[frame]
    if "head" in f:
        left, right, line, high = f["head"]
        head(b, left, right, line, high, f.get("eye"), max(0.0, 0.9 - high) * 0.3)
        b.drops(rnd, at((left + right) / 2, line), 24, 1.7, 0.4, 0.045)
    if "ring" in f:                         # up from the water and round the mainmast
        (u0, v0, l0), (u1, v1, l1), row = f["ring"]
        mast = turn @ Vector((-1.46, 0, 0))
        m = V.place(View.middle[0] + mast.x * PX, row, 0, PX, View.middle, depth=mast.y)
        loop = [m + Vector((0.74 * math.cos(a), 0.74 * math.sin(a), -0.55 + 0.17 * (a + 2.6))) * (1 if a < 3 else 0.94) for a in np.linspace(-2.6, 3.4, 12)]
        arm(b, [rise(u0, v0, l0), rise(u1, v1, l1)] + loop, 0.4, 0.08)
    for pts in f["arms"]:
        arm(b, [rise(u, v, l) for u, v, l in pts], f.get("thick", 0.42))
        b.drops(rnd, at(pts[0][0], pts[0][2]), 14, 0.6, 0.6, 0.045)


# --- Rendering ---------------------------------------------------------------------------------------

def film(k):
    even = k if k in (4, 6) else {1: 0, 3: 2, 8: 7, 10: 9}.get(k, k)
    View.wide, View.tall, frames = SIZE[even]
    View.mirror = k != even
    h = V.HULLS["frigate"]
    View.middle = h["at"] if k == 4 else (View.wide / 2, View.tall / 2)
    sc = V.scene(PX, View.middle, (View.wide, View.tall))
    ship, turn = None, Matrix.Rotation(math.radians(-45), 4, "Z")           # heading 12
    if k == 4:
        ship = halves(Y.Rig(7, 1.35), h)
    cut, sea = V.catcher()
    for frame in FRAMES or range(frames):
        if frame >= frames:
            continue
        b, rnd, streaks, rings = Bodies(), random.Random(k * 100 + frame), (), ()
        if even == 0:
            dolphin(frame, b, rnd)
            q, age = (at(11, 11.8), frame) if frame < 7 else (at(30.6, 11.8), frame - 9)
            if 0 <= age < 6:
                rings = ((q.x, q.y, 0.25 + 0.17 * age, 0.62 * (1 - age / 6.5)),)
        elif even == 2:
            streaks = shark(frame, b, rnd)
        elif k == 4:
            drag(frame, b, rnd, ship, turn)
        elif k == 6:
            kraken(frame, b, rnd)
        elif even == 7:
            whale(frame, b, rnd)
        else:
            rings = fish(frame, b, rnd)
        objs = b.done()
        bpy.context.view_layer.update()
        ships = [o for mine in ship or () for o in mine]
        if k == 4:
            bpy.context.view_layer.update()
        whites = water(objs + ships, k * 50 + frame, streaks, rings, broad=0.08 if even in (2, 9) else 0.1, shade=0.0 if even == 9 else 0.62, wide={2: 0.3, 9: 0.35}.get(even, 1.0),
                       only=None if k != 4 else ("arm", "arm_head", "hull", "spar"), clear=("spar",) if frame >= 7 else ())
        shoot(sc, objs + ships, whites, cut, sea, os.path.join(V.OUT, "fun_%d_%d" % (k, frame)))
        for o in objs + whites:
            bpy.data.objects.remove(o)
    print("RENDERED fun", k, flush=True)


def shoot(sc, objs, whites, cut, sea, path):
    """The shadow and the picture, as ships_view.main takes them."""
    sea.hide_render, cut.hide_render = False, True
    for o in whites:
        o.hide_render = True
    for o in objs:
        o.visible_camera = False
    V.shoot(sc, path + "_shadow.png", 24)
    sea.hide_render, cut.hide_render = True, False
    for o in whites:
        o.hide_render = False
    for o in objs:
        o.visible_camera = True
    V.shoot(sc, path + ".png", V.SAMPLES)


if __name__ == "__main__":
    os.makedirs(V.OUT, exist_ok=True)
    for k in [int(v) for v in V.opts["films"].split(",")] if "films" in V.opts else (0, 1, 2, 3, 4, 6, 7, 8, 9, 10):
        film(k)
