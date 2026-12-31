"""The captain's cabin of the intro (intro_films.py): by night, when a man with a sabre comes in at the door (486 to 531), the
candles he cuts down (532 to 559), the chest that is shut and taken away (560 to 583) and the portrait that is lifted from the
wall (584 to 604); and the same room the day after (1136 to 1181).

The room is measured in the two wide views, which are pans from one place: the eye is 1 m over the floor and looks along +y;
the corner is at CORNER, one wall runs from it to the left and the other, the stern's with its windows, to the right and leans
out at its top. A place on a wall is how far it is from the corner (t), how far out in the room and how high."""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_palace as EPA
import end_people as EP
import end_town as T
import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import ship_kit as K
import town_surfaces as S
from film_kit import path, smooth

SAMPLES = {"cabin": 160, "candles": 160, "chest": 128, "portrait": 128, "cabin_day": 160}
RATE = 12.0
ID = Matrix.Identity(4)
HERE = os.path.dirname(os.path.abspath(__file__))
CORNER = Vector((0.2, 8.3, 0.0))
HIGH, RAIL = 2.80, 1.0


# --- The room ----------------------------------------------------------------------------------------------

class Wall:
    """One of the two walls: x runs to the right as one looks at it, y into it and z up. side -1 is the left one."""

    def __init__(self, side):
        self.side = side
        k = Matrix(((0.766, -0.643, 0), (0.643, 0.766, 0), (0, 0, 1))) if side < 0 else Matrix(((0.643, 0.766, 0), (-0.766, 0.643, 0), (0, 0, 1)))
        self.m = Matrix.Translation(CORNER) @ k.to_4x4()
        if side > 0:
            self.m = self.m @ Matrix.Rotation(-math.atan(0.19), 4, "X")

    def at(self, t, out=0.0, z=0.0):
        return self.m @ Vector((self.side * t, -out, z))

    def put(self, o):
        o.matrix_world = self.m @ o.matrix_world
        return o

    def box(self, t0, t1, z0, z1, out0, out1, material, edge=0.0):
        x0, x1 = sorted((self.side * t0, self.side * t1))
        v = [(x, -o, z) for x in (x0, x1) for o in (out1, out0) for z in (z0, z1)]
        o = M.put(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], material, "wall")
        o.matrix_world = self.m.copy()
        return M.soft(o, edge) if edge else o

    def frame(self, t0, t1, z0, z1, rim, out, material, wide=None):
        """Four mouldings round a field."""
        t0, t1 = sorted((t0, t1))
        for a, b, c, d in ((t0 - rim, t1 + rim, z1, z1 + rim), (t0 - rim, t1 + rim, z0 - rim, z0), (t0 - rim, t0, z0, z1), (t1, t1 + rim, z0, z1)):
            self.box(a, b, c, d, 0.0, out, material, min(rim, out) * 0.35)

    def picture(self, name, t, w, h, z, rim, dim=1.0, wood=None):
        m = M.framed(os.path.join(HERE, "paintings", name), w, h, (0, 0, 0), 0, 0, wood or stuffs()["frame"], rim, dim)
        new = [o for o in bpy.context.scene.objects if o.name.split(".")[0] in ("canvas", "frame") and not o.get("hung")]
        for o in new:
            o["hung"] = 1
            o.matrix_world = self.m @ Matrix.Translation((self.side * t, -0.03, z - rim)) @ o.matrix_world
        return m


def stuffs():
    return {
        "wall": Q.wood((94, 50, 40), "m_cabinwall", "z", (0.31, "x"), 0.4, 0.5, 0.35, 1.2),
        "panel": Q.wood((108, 68, 50), "m_cabinpanel", "z", None, 0.45, 0.5, 0.35, 1.0),
        "post": Q.wood((158, 112, 82), "m_cabinpost", "z", None, 0.35, 0.5, 0.3, 1.0),
        "trim": Q.wood((170, 124, 92), "m_cabintrim", "x", None, 0.35, 0.45, 0.35, 1.0),
        "beam": Q.wood((126, 88, 66), "m_cabinbeam", "x", None, 0.4, 0.55, 0.3, 1.0),
        "coffer": Q.wood((40, 38, 30), "m_cabincoffer", "x", (0.2, "y"), 0.4, 0.7, 0.2, 1.0),
        "floor": Q.wood((74, 56, 44), "m_cabinfloor", "y", (0.24, "x"), 0.4, 0.42, 0.4, 1.0, 0.03),
        "frame": Q.wood((150, 100, 66), "m_cabinframe", "z", None, 0.3, 0.45, 0.4, 1.2),
        "dark": Q.wood((58, 34, 24), "m_cabindark", "x", None, 0.4, 0.35, 0.5, 1.0),
        "brass": Q.metal((214, 176, 96), 0.32, "m_cabinbrass", 0.2, 20),
        "iron": Q.metal((52, 50, 52), 0.45, "m_cabiniron", 0.3, 20),
    }


def bracket(wall, t, s, big=1.0):
    """The curved knee that a post has under its beam: it swings out into the room."""
    n = 16
    arc = [(0.085 + 0.46 * big * (1 - math.cos(a)), 1.95 + (HIGH - 2.07) * math.sin(a)) for a in np.linspace(0, math.pi / 2, n)]
    back = [(0.0, z) for _, z in arc]
    loop = [(o + 0.075 + 0.02 * math.sin(k * 0.9), z - 0.03 * (k / n)) for k, (o, z) in enumerate(arc)]
    v, f = [], []
    for x in (-0.075, 0.075):
        v += [(wall.side * t + x, -o, z) for o, z in loop] + [(wall.side * t + x, -o, z) for o, z in back]
    for k in range(n - 1):
        f += [(k, k + 1, n + k + 1, n + k), (2 * n + k, 3 * n + k, 3 * n + k + 1, 2 * n + k + 1), (k, 2 * n + k, 2 * n + k + 1, k + 1)]
    f += [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]
    o = M.put(v, f, s["post"], "knee")
    o.matrix_world = wall.m.copy()
    M.soft(o, 0.012)
    wall.box(t - 0.105, t + 0.105, 1.88, 1.95, 0.0, 0.15, s["trim"], 0.015)


def post(wall, t, s, knee=True, wide=0.2):
    wall.box(t - wide / 2, t + wide / 2, 0.0, HIGH, 0.0, 0.085, s["post"], 0.012)
    for z, h, o in ((0.0, 0.16, 0.125), (RAIL - 0.05, 0.10, 0.125)):
        wall.box(t - wide / 2 - 0.02, t + wide / 2 + 0.02, z, z + h, 0.0, o, s["trim"], 0.012)
    if knee:
        bracket(wall, t, s)


def wax():
    def make(name):
        n = S.Net(name, 0.45, 0.4)
        for key, v in (("Subsurface Weight", 0.35), ("Subsurface Scale", 0.02)):
            if key in n.b.inputs:
                n.b.inputs[key].default_value = v
        n.bump(n.noise(n.node("TexCoord").outputs["Object"], 34.0, 3), 0.25, 0.002)
        return n.done(S.lin(214, 202, 154))
    return Q._once("m_wax", make)


def candle(r, h, seed, lit=True):
    """A thick candle standing on the origin: its rim melted uneven, wax run down it, a wick. Gives back one object."""
    rnd = np.random.default_rng(seed)
    N, rows = 64, 34
    p, q = rnd.uniform(0, 6.3, 4), rnd.uniform(0.6, 1.0, 4)
    rim = lambda a: h + r * (0.20 * q[0] * math.sin(2 * a + p[0]) + 0.16 * q[1] * math.sin(3 * a + p[1]) + 0.08 * math.sin(7 * a + p[2]))  # noqa: E731
    v, f = [], []
    for j in range(rows + 1):
        k = j / rows
        for i in range(N):
            a = math.tau * i / N
            low, low2 = 0.12 + 0.5 * (0.5 + 0.5 * math.sin(1.7 * a + p[0])), 0.35 + 0.4 * (0.5 + 0.5 * math.sin(2.3 * a + p[1]))
            run = 0.20 * max(0.0, math.sin(3 * a + p[2])) ** 5 * smooth((k - low) / 0.10) * (1.25 - 0.5 * k) + 0.13 * max(0.0, math.sin(5 * a + p[3])) ** 6 * smooth((k - low2) / 0.10)
            rr = r * (1.02 - 0.05 * k + run + 0.012 * math.sin(4 * a + 9 * k + p[1]) + (0.10 if j == 0 else 0))
            v.append((rr * math.cos(a), rr * math.sin(a), rim(a) * k))
    for rr, drop in ((0.80, 0.02), (0.62, -0.10), (0.30, -0.13), (0.0, -0.13)):
        for i in range(N):
            a = math.tau * i / N
            v.append((r * rr * math.cos(a), r * rr * math.sin(a), rim(a) * (1 if drop > 0 else 0.5) + (h * 0.5 if drop <= 0 else 0) + drop * r))
    for j in range(rows + 4):
        f += [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for i in range(N)]
    body = M.put(v, f, wax(), "candle", True)
    t = V.Parts()
    t.tube("wick", [(0, 0, h - 0.2 * r), (0.004, 0, h + 0.18 * r), (0.10 * r, 0.02 * r, h + 0.34 * r)], 0.045 * r, 6)
    return M.joined([body] + t.done({"wick": Q.simple((22, 17, 15), 0.9, name="m_cabinwick")}, ID, {}), "candle")


def fire_stuff():
    m = bpy.data.materials.get("m_tongue")
    if m:
        return m
    m = bpy.data.materials.new("m_tongue")
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Object"]).outputs[2]
    rim = n.node("LayerWeight", 0.35).outputs["Facing"]
    c = n.mix(n.span(z, 0.0, 1.0, 0.0, 1.0), S.lin(255, 190, 84), S.lin(255, 226, 150))
    glow = n.node("Emission", n.mix(rim, c, S.lin(255, 140, 36)), n.math("MULTIPLY", n.span(z, 0.02, 0.40, 0.12, 1.0), 1.7))
    mix = n.node("MixShader", n.math("POWER", rim, 1.6), glow.outputs[0], n.node("BsdfTransparent").outputs[0])
    n.t.links.new(mix.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


class Flame:
    """A candle's flame, one unit high before it is set; it bends and flickers with to()."""
    ROWS, N = 18, 16

    def __init__(self, high, seed, light=0.0, colour=(255, 160, 70)):
        self.high, self.seed = high, seed
        self.o = M.put(self.shape(0.0, 0.0), [(j * self.N + i, j * self.N + (i + 1) % self.N, (j + 1) * self.N + (i + 1) % self.N, (j + 1) * self.N + i) for j in range(self.ROWS) for i in range(self.N)], fire_stuff(), "tongue", True)
        self.o.visible_shadow = self.o.visible_diffuse = False
        self.lamp = K.lamp((0, 0, 0), light, colour, 0.012) if light else None
        self.light = light

    def shape(self, t, draught):
        v = []
        s = self.seed * 2.1
        for j in range(self.ROWS + 1):
            k = j / self.ROWS
            r = 0.125 * (math.sin(math.pi * min(1.0, k * 1.12 + 0.06) ** 0.62) ** 1.15 if k < 0.84 else math.sin(math.pi * 0.985 ** 0.62) ** 1.15 * 6 * (1 - k)) * (1 + 0.10 * math.sin(9 * k - 11 * t + s))
            x = k ** 1.6 * (0.10 * math.sin(7.3 * t + s) + 0.07 * math.sin(12.1 * t - 5 * k + s) + draught)
            y = k ** 1.6 * 0.06 * math.sin(8.7 * t + 2 * s)
            tall = k * (1 + 0.10 * math.sin(6.1 * t + s) + 0.06 * math.sin(15.0 * t + 3 * s))
            v += [(x + r * math.cos(math.tau * i / self.N), y + r * math.sin(math.tau * i / self.N), tall) for i in range(self.N)]
        return v

    def to(self, at, t, much=1.0, draught=0.0):
        self.o.hide_render = much <= 0.02
        self.o.data.vertices.foreach_set("co", np.array(self.shape(t, draught), np.float32).ravel())
        self.o.data.update()
        self.o.matrix_world = Matrix.Translation(at) @ Matrix.Scale(self.high * max(0.05, much), 4)
        if self.lamp:
            self.lamp.location = Vector(at) + Vector((0, 0, 0.6 * self.high))
            self.lamp.data.energy = self.light * much * (1 + 0.08 * math.sin(9.1 * t + self.seed) + 0.06 * math.sin(14.3 * t + 2 * self.seed))


def sconce(wall, t, z, s, seed, out=0.17):
    """A candle on a pan before a post. Gives back where its flame stands."""
    at = wall.at(t, out, z)
    pan = M.turned([(0.0, -0.05), (0.012, -0.04), (0.02, -0.012), (0.075, 0.0), (0.082, 0.012), (0.07, 0.008), (0.0, 0.006)], s["brass"], 32, "pan")
    pan.location = at
    p = V.Parts()
    p.tube("b", [at + Vector((0, 0, -0.02)), at + Vector((0, 0, -0.09)), wall.at(t, 0.09, z - 0.12)], 0.009, 8)
    p.done({"b": s["brass"]}, ID, {})
    c = candle(0.033, 0.135, seed)
    c.location = at + Vector((0, 0, 0.006))
    return at + Vector((0, 0, 0.145))


def window(wall, t, w, z0, z1, s, glass, sill=True):
    """An arched window two panes wide: jambs and an arch of boards cut out, lead and bars, the sky behind."""
    r = w / 2
    n = 18
    arch = [(-r, z0)] + [(-r * math.cos(a), z1 - r * 0.72 + r * 0.72 * math.sin(a)) for a in np.linspace(0, math.pi, n)] + [(r, z0)]
    out = [(-r - 0.055, z0 - 0.05)] + [(-(r + 0.055) * math.cos(a), z1 - r * 0.72 + (r * 0.72 + 0.055) * math.sin(a)) for a in np.linspace(0, math.pi, n)] + [(r + 0.055, z0 - 0.05)]
    m = len(arch)
    v = [(x, y, z) for y, ring in ((-0.05, arch), (-0.05, out), (0.10, arch), (0.02, out)) for x, z in ring]
    f = [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)] + [(k, 2 * m + k, 2 * m + (k + 1) % m, (k + 1) % m) for k in range(m)] + [(m + k, m + (k + 1) % m, 3 * m + (k + 1) % m, 3 * m + k) for k in range(m)]
    o = M.put(v, f, s["trim"], "arch")
    o.matrix_world = wall.m @ Matrix.Translation((wall.side * t, 0, 0))
    M.soft(o, 0.006)
    g = M.put([(x, 0.085, z) for x, z in arch], [tuple(range(m))], glass, "sky")
    g.matrix_world = o.matrix_world.copy()
    p = V.Parts()
    top = lambda x: z1 - r * 0.72 + r * 0.72 * math.sqrt(max(0.0, 1 - (x / r) ** 2))  # noqa: E731
    p.box("w", (0, 0.055, (z0 + top(0)) / 2), (0.040, 0.03, top(0) - z0))
    for k in range(1, 4):
        z = z0 + (z1 - z0) * k / 4.15
        p.box("w", (0, 0.055, z), (w, 0.026, 0.034))
    for o in p.done({"w": s["panel"]}, o.matrix_world.copy(), {}):
        o.data.shade_flat()
    return [wall.m @ Vector((wall.side * t + x, 0.0, z)) for x, z in arch]


def holed(wall, t0, t1, z0, z1, holes, material):
    """The wall's boards from t0 to t1 with arched windows cut out: (t, wide, foot, top)s."""
    side = wall.side
    a = t0
    for t, w, h0, h1 in holes:
        r = w / 2 + 0.04
        wall.box(a, t - r, z0, z1, -0.05, 0.0, material)
        wall.box(t - r, t + r, z0, h0 - 0.03, -0.05, 0.0, material)
        n = 18
        arch = [(-r * math.cos(k), h1 - r * 0.72 + r * 0.76 * math.sin(k)) for k in np.linspace(0, math.pi, n)]
        v = [(side * t + x, 0.0, z) for x, z in arch] + [(side * t + x, 0.0, z1) for x, _ in arch]
        o = M.put(v, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], material, "wall")
        o.matrix_world = wall.m.copy()
        a = t + r
    wall.box(a, t1, z0, z1, -0.05, 0.0, material)


WINDOWS = ((2.17, 0.66, 1.085, 2.14), (3.49, 0.66, 1.06, 2.12), (4.85, 0.66, 1.06, 2.12))


def night_glass():
    def make(name):
        n = S.Net(name, 0.12, 0.6)
        x, y, z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Object"]).outputs[:3]
        n.put(n.b.inputs["Emission Color"], n.mix(n.span(z, 1.0, 2.2, 0.0, 1.0), S.lin(20, 27, 33), S.lin(40, 50, 60)))
        n.b.inputs["Emission Strength"].default_value = 0.8
        return n.done(S.lin(10, 14, 18))
    return Q._once("m_nightglass", make)


def day_glass():
    def make(name):
        n = S.Net(name, 0.2, 0.3)
        at = n.node("TexCoord").outputs["Object"]
        x, y, z = n.node("SeparateXYZ", at).outputs[:3]
        cloud = n.noise(at, 1.4, 5, 0.6)
        c = n.mix(n.span(z, 1.0, 2.15, 0.0, 1.0), S.lin(176, 186, 204), S.lin(140, 158, 190))
        c = n.mix(n.span(cloud, 0.42, 0.68, 0.0, 0.7), c, S.lin(206, 210, 218))
        n.put(n.b.inputs["Emission Color"], c)
        n.b.inputs["Emission Strength"].default_value = 1.0
        return n.done((0.0, 0.0, 0.0))
    return Q._once("m_dayglass", make)


def room(day=False):
    """The walls, the ceiling and the floor, with all that hangs on them. Gives back what else needs to know."""
    s = stuffs()
    left, right = Wall(-1), Wall(1)
    glass = day_glass() if day else night_glass()
    # The left wall, with its doorway.
    d0, d1, dz = 1.83, 2.62, 2.14
    left.box(-0.9, d0, 0, HIGH, -0.05, 0.0, s["wall"])
    left.box(d0, d1, dz, HIGH, -0.05, 0.0, s["wall"])
    left.box(d1, 6.5, 0, HIGH, -0.05, 0.0, s["wall"])
    left.frame(d0, d1, 0.02, dz, 0.055, 0.05, s["trim"])
    holed(right, -0.4, 6.6, 0, HIGH, WINDOWS, s["wall"])
    marks = [right.at(t, 0, (z0 + z1) / 2) for t, _, z0, z1 in WINDOWS]
    lights = [window(right, *w, s, glass) for w in WINDOWS]
    # The rail round it at breast height, the skirting, the cornice.
    for wall, spans in ((left, ((0, d0 - 0.05), (d1 + 0.05, 6.5))), (right, ((0, 6.5),))):
        for a, b in spans:
            wall.box(a, b, RAIL - 0.035, RAIL + 0.035, 0.0, 0.055, s["trim"], 0.012)
            wall.box(a, b, 0.0, 0.14, 0.0, 0.05, s["trim"], 0.01)
        wall.box(0, 6.5, HIGH - 0.10, HIGH, 0.0, 0.10, s["trim"], 0.02)
    for wall, posts in ((left, (0.07, 1.60, 2.85, 3.95, 5.1)), (right, (0.10, 1.63, 2.83, 4.17, 5.6))):
        for t in posts:
            post(wall, t, s, not (wall is left and t < 0.2))
        for a, b in zip(posts, posts[1:]):
            if wall is left and a == 1.60:
                continue
            a, b = a + 0.24, b - 0.24
            wall.box(a, b, 0.27, 0.83, 0.0, 0.012, s["panel"])
            wall.frame(a, b, 0.27, 0.83, 0.045, 0.03, s["trim"])
    left.picture("cabin_a.jpg", 0.95, 0.70, 1.17, 1.14, 0.075, 1.0)
    left.picture("hall_b.jpg", 3.40, 0.56, 0.95, 1.16, 0.07, 0.2)
    left.picture("hall_a.jpg", 4.52, 0.62, 0.95, 1.16, 0.07, 0.2)
    right.picture("cabin_b.jpg", 0.86, 0.72, 1.12, 1.14, 0.05, 0.8, s["dark"])
    # The ceiling: beams both ways as the walls run, dark boards between them.
    M.box((0, 4.0, HIGH + 0.10), (14, 14, 0.04), s["coffer"])
    turn = left.m.to_3x3().to_4x4()
    for k in range(-1, 9):
        for wall, other in ((left, right), (right, left)):
            mid = Vector((CORNER.x, CORNER.y, HIGH + 0.03)) + (Vector((-0.766, -0.643, 0)) if wall is left else Vector((0.643, -0.766, 0))) * (0.45 + 1.02 * k)
            o = M.box((0, 0, 0), (13.0, 0.20, 0.13), s["beam"])
            way = Vector((0.643, -0.766, 0)) if wall is left else Vector((0.766, 0.643, 0))
            o.matrix_world = Matrix.Translation(mid + way * (4.0 if wall is left else -4.0)) @ Matrix.Rotation(math.atan2(way.y, way.x), 4, "Z")
            M.soft(o, 0.012)
    M.box((0, 4.0, -0.03), (14, 14, 0.06), s["floor"])
    return s, left, right, marks, lights


def door(left, s):
    """The leaf, hung at its left side; open() turns it into the room."""
    w, h = 0.78, 2.12
    parts = [M.box((w / 2, 0.02, h / 2), (w, 0.045, h), s["panel"])]
    for z0, z1 in ((0.18, 0.92), (1.08, 1.96)):
        for a, b, c, d in ((0.10, w - 0.10, z1, z1 + 0.035), (0.10, w - 0.10, z0 - 0.035, z0), (0.10, 0.135, z0, z1), (w - 0.135, w - 0.10, z0, z1)):
            for y in (-0.008, 0.048):
                parts.append(M.box(((a + b) / 2, y, (c + d) / 2), (b - a, 0.02, d - c), s["trim"]))
    for y in (-0.03, 0.07):
        knob = M.turned([(0.0, 0.035), (0.02, 0.028), (0.026, 0.012), (0.014, 0.0), (0.012, -0.02)], s["brass"], 20, "knob")
        knob.rotation_euler = (math.pi / 2 if y < 0 else -math.pi / 2, 0, 0)
        knob.location = (w - 0.06, y, 1.0)
        parts.append(knob)
    o = M.joined(parts, "door")

    def open_(degrees):
        o.matrix_world = left.m @ Matrix.Translation((-2.615, 0.0, 0.01)) @ Matrix.Rotation(math.radians(-degrees), 4, "Z")
    open_(0)
    return open_


def desk(s):
    """The desk before the left wall: a front with a carved round, a turned post at its corner."""
    x0, x1, y, h = -2.6, -0.80, 3.9, 0.82
    M.soft(M.box(((x0 + x1) / 2, y + 0.36, h - 0.02), (x1 - x0 + 0.12, 0.84, 0.045), s["dark"]), 0.012)
    M.box(((x0 + x1) / 2, y + 0.40, h / 2 - 0.02), (x1 - x0 - 0.14, 0.62, h - 0.12), s["panel"])
    M.soft(M.box(((x0 + x1) / 2, y + 0.38, 0.05), (x1 - x0 + 0.10, 0.80, 0.10), s["dark"]), 0.012)
    for x in (x1 - 0.05, x0 + 0.05):
        for yy in (y, y + 0.72):
            leg = M.turned([(0.05, 0.10), (0.055, 0.14), (0.032, 0.18), (0.045, 0.30), (0.055, 0.42), (0.045, 0.54), (0.030, 0.62), (0.05, 0.66), (0.055, 0.70), (0.055, 0.775)], s["post"], 28, "leg")
            leg.location = (x, yy, 0)
    for x in (-1.40, -2.15):
        for a, b, c, d in ((-0.30, 0.30, 0.20, 0.235), (-0.30, 0.30, 0.66, 0.695), (-0.30, -0.265, 0.20, 0.69), (0.265, 0.30, 0.20, 0.69)):
            M.soft(M.box((x + (a + b) / 2, y + 0.08, (c + d) / 2), (b - a, 0.035, d - c), s["post"]), 0.006)
        ring = M.turned([(0.0, 0.03), (0.09, 0.028), (0.13, 0.020), (0.150, 0.034), (0.170, 0.03), (0.178, 0.0)], Q.simple((96, 104, 112), 0.4, 0.6, "m_medal", 0.75, 9, 0.8), 48, "medal")
        ring.matrix_world = Matrix.Translation((x, y + 0.085, 0.45)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    return h


def book(size, cover, pages=(196, 172, 122), name="book"):
    """A closed book lying on the origin's plane: its middle there, its back to -x."""
    w, d, h = size
    t = 0.10 * h
    p = Q.paper(pages, "m_leaves_%d" % pages[0])
    leaves = S.Net("m_edges_%s_%d" % (name, pages[0]), 0.9, 0.1)
    z = leaves.node("SeparateXYZ", leaves.node("TexCoord").outputs["Object"]).outputs[2]
    line = leaves.noise(leaves.node("CombineXYZ", leaves.math("MULTIPLY", z, 900.0), 0.0, 0.0).outputs[0], 1.0, 2, 0.5)
    leaves = leaves.done(leaves.times(S.lin(*pages), leaves.span(line, 0.3, 0.7, 0.55, 1.15)))
    parts = [M.box((0.01 * w, 0, h / 2), (w * 0.96, d * 0.95, h - 2 * t), leaves)]
    for z in (t / 2, h - t / 2):
        parts.append(M.soft(M.box((0, 0, z), (w, d, t), cover), t * 0.4))
    a = np.linspace(-math.pi / 2, math.pi / 2, 12)
    v = [(-w * 0.48 - 0.32 * h * math.cos(k), y, h / 2 + h / 2 * math.sin(k)) for y in (-d / 2, d / 2) for k in a]
    parts.append(M.put(v, [(k, k + 1, 13 + k, 12 + k) for k in range(11)] + [tuple(range(12)), tuple(range(23, 11, -1))], cover, "back", True))
    del p
    return M.joined(parts, name)


def open_book(w, d, cover, pages=(206, 204, 200), thick=0.045, seed=1):
    """An open book lying on the origin's plane, its back along y: two swelling blocks of leaves on a cover."""
    m = S.Net("m_print_%d_%d" % (pages[0], seed), 0.85, 0.12)
    x, y, _ = m.node("SeparateXYZ", m.colour_of("on")).outputs[:3]
    row = m.math("FRACT", m.math("MULTIPLY", y, 17.0))
    word = m.noise(m.node("CombineXYZ", m.math("MULTIPLY", x, 26.0), m.math("FLOOR", m.math("MULTIPLY", y, 17.0)), float(seed)).outputs[0], 1.0, 2, 0.6)
    ink = m.math("MULTIPLY", m.span(m.math("ABSOLUTE", m.math("SUBTRACT", row, 0.5)), 0.16, 0.24, 1.0, 0.0), m.span(word, 0.42, 0.48, 0.0, 0.75))
    ink = m.math("MULTIPLY", ink, m.math("MULTIPLY", m.span(m.math("ABSOLUTE", m.math("SUBTRACT", m.math("ABSOLUTE", x), 0.52)), 0.36, 0.38, 1.0, 0.0), m.span(m.math("ABSOLUTE", y), 0.86, 0.88, 1.0, 0.0)))
    stain = m.noise(m.colour_of("on"), 1.6, 5, 0.65)
    paper = m.done(m.mix(ink, m.times(S.lin(*pages), m.span(stain, 0.3, 0.7, 0.72, 1.1)), S.lin(54, 44, 40)))
    n, k = 40, 14
    top = lambda q: thick * (0.25 + 0.95 * math.sin(math.pi * min(1.0, abs(q) * 0.93 + 0.04) ** 0.55) ** 0.8)  # noqa: E731
    v, on = [], []
    for j in range(k + 1):
        for i in range(n + 1):
            q = 2 * i / n - 1
            v.append((q * w / 2, (2 * j / k - 1) * d / 2, top(q) + 0.012))
            on.append((q, 2 * j / k - 1, 0))
    m_ = n + 1
    f = [(j * m_ + i, j * m_ + i + 1, (j + 1) * m_ + i + 1, (j + 1) * m_ + i) for j in range(k) for i in range(n)]
    base = len(v)
    for j in (0, k):
        for i in range(n + 1):
            q = 2 * i / n - 1
            v.append((q * w / 2, (2 * j / k - 1) * d / 2, 0.008))
            on.append((q, 2.0, 0))
    f += [(i, i + 1, base + i + 1, base + i) for i in range(n)] + [(k * m_ + i, k * m_ + i + 1, base + m_ + i + 1, base + m_ + i) for i in range(n)]
    f += [(j * m_ + e, (j + 1) * m_ + e, base + m_ + e, base + e) for e in (0, n) for j in ()]
    block = M.put(v, f, paper, "leaves", True, {"on": np.array(on)})
    sides = [M.box((s * w / 2, 0, 0.008 + top(1) / 2 + 0.002), (0.004, d, top(1) + 0.004), Q.paper(pages, "m_leafside_%d" % pages[0])) for s in (-1, 1)]
    boards = [M.soft(M.box((s * (w / 4 + 0.006), 0, 0.004), (w / 2 + 0.012, d + 0.022, 0.008), cover), 0.003) for s in (-1, 1)]
    return M.joined([block] + sides + boards, "open")


def map_ball(centre, r, tilt=(18, 14, 0), aged=0.0):
    """A big old globe seen close: a drawn map in brown inks under yellowed varnish, a horizon ring, a meridian of brass with its
    finial, on a post. The land is no land there is."""
    n = S.Net("m_mapball_%d" % int(aged * 10), 0.42, 0.45)
    at = n.node("TexCoord").outputs["Object"]
    unit = n.node("VectorMath", at, None, None, 1.0 / r, operation="SCALE").outputs[0]
    f = n.noise(unit, 1.35, 9, 0.60)
    land = n.span(f, 0.498, 0.502, 0.0, 1.0)
    x, y, z = n.node("SeparateXYZ", unit).outputs[:3]
    paper = n.mix(land, S.lin(158, 98, 52), S.lin(124, 70, 34)) if not aged else n.mix(land, S.lin(126, 112, 84), S.lin(78, 68, 52))
    c = n.times(paper, n.span(n.noise(unit, 2.1, 7, 0.72), 0.32, 0.68, 0.42, 1.2))
    c = n.mix(n.span(n.noise(unit, 3.3, 6, 0.7), 0.52, 0.66, 0.0, 0.55), c, S.lin(172, 104, 22))
    more = n.noise(n.node("VectorMath", unit, (3.1, 1.7, 0.4), operation="ADD").outputs[0], 2.6, 9, 0.62)
    c = n.mix(n.span(n.math("ABSOLUTE", n.math("SUBTRACT", more, 0.5)), 0.002, 0.008, 0.75, 0.0), c, S.lin(48, 24, 12))
    coast = n.span(n.math("ABSOLUTE", n.math("SUBTRACT", f, 0.5)), 0.001, 0.007, 1.0, 0.0)
    shore = n.math("MULTIPLY", n.span(n.math("ABSOLUTE", n.math("SUBTRACT", f, 0.485)), 0.004, 0.016, 0.7, 0.0), n.math("SUBTRACT", 1.0, land))
    lon, lat = n.math("ARCTAN2", y, x), n.math("ARCSINE", n.math("MINIMUM", n.math("MAXIMUM", z, -1.0), 1.0))
    grid = 0.0
    for v, k in ((lon, 12 / math.pi), (lat, 12 / math.pi)):
        e = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("ADD", n.math("MULTIPLY", v, k), 0.5)), 0.5))
        grid = n.math("MAXIMUM", grid, n.span(e, 0.010, 0.022, 0.55, 0.0))
    names = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", lon, 34.0), n.math("MULTIPLY", n.math("FLOOR", n.math("MULTIPLY", lat, 11.0)), 9.0), 2.0).outputs[0], 1.0, 3, 0.8)
    rows = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", lat, 11.0)), 0.5))
    words = n.math("MULTIPLY", n.math("MULTIPLY", n.span(names, 0.57, 0.60, 0.0, 0.8), n.span(rows, 0.10, 0.16, 1.0, 0.0)), land)
    hills = n.math("MULTIPLY", n.math("MULTIPLY", n.span(n.noise(unit, 13.0, 3, 0.7), 0.58, 0.62, 0.0, 0.7), n.span(f, 0.53, 0.57, 0.0, 1.0)), land)
    for v, k in ((shore, 0.5), (grid, 1.0), (coast, 0.95), (words, 1.0), (hills, 1.0)):
        c = n.mix(n.math("MULTIPLY", v, k), c, S.lin(52, 27, 14))
    c = n.times(c, n.span(n.noise(unit, 26.0, 4, 0.75), 0.3, 0.7, 0.80, 1.12))
    if aged:
        # Its varnish crazed and yellow in patches, paper gone.
        crack = n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(unit, 3.1, 8, 0.72), 0.5))
        c = n.mix(n.span(crack, 0.0, 0.012, aged, 0.0), c, S.lin(24, 18, 14))
        c = n.mix(n.span(n.noise(unit, 1.7, 5, 0.6), 0.50, 0.62, 0.0, 0.6 * aged), c, S.lin(168, 142, 52))
        c = n.mix(n.span(n.noise(unit, 2.3, 6, 0.65), 0.60, 0.66, 0.0, 0.75 * aged), c, S.lin(150, 140, 130))
        n.bump(n.noise(unit, 5.0, 7, 0.7), 0.7 * aged, 0.01)
    ball = M.turned([(r * math.sin(k), -r * math.cos(k)) for k in np.linspace(0, math.pi, 64)], n.done(c), 96, "ball")
    wood_, brass = Q.wood((186, 152, 108), "m_globering", "x", None, 0.25, 0.45, 0.4, 2.0), Q.simple((186, 104, 62) if not aged else (122, 88, 70), 0.38, 0.6, "m_copper", 0.25, 40)
    turn = Matrix.Rotation(math.radians(tilt[2]), 4, "Z") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y") @ Matrix.Rotation(math.radians(tilt[0]), 4, "X")
    ball.matrix_world = Matrix.Translation(centre) @ turn @ Matrix.Rotation(math.radians(40), 4, "Z")
    ring = M.turned([(1.045 * r, -0.024 * r), (1.235 * r, -0.024 * r), (1.245 * r, 0.0), (1.235 * r, 0.024 * r), (1.045 * r, 0.024 * r), (1.045 * r, -0.024 * r)], wood_ if not aged else Q.simple((166, 170, 184), 0.5, 0.4, "m_palering", 0.25, 20), 96, "ring", False)
    ring.matrix_world = Matrix.Translation(centre) @ Matrix.Rotation(math.radians(-6), 4, "Y") @ Matrix.Rotation(math.radians(5), 4, "X")
    t = V.Parts()
    t.tube("b", [((r * 1.075) * math.sin(k), 0, (r * 1.075) * math.cos(k)) for k in np.linspace(-0.35, math.pi + 0.25, 60)], 0.034 * r, 8)
    t.tube("b", [(0, 0, 0.98 * r), (0, 0, 1.10 * r), (0, 0, 1.16 * r), (0, 0, 1.22 * r), (0, 0, 1.30 * r), (0, 0, 1.46 * r)], [0.05 * r, 0.06 * r, 0.035 * r, 0.085 * r, 0.03 * r, 0.012 * r], 14)
    t.tube("b", [(0.13 * r, 0, 1.17 * r), (-0.13 * r, 0, 1.17 * r)], 0.02 * r, 8)
    meridian = t.done({"b": brass}, ID, {})[0]
    meridian.matrix_world = Matrix.Translation(centre) @ turn
    foot = M.turned([(0.0, -1.06 * r), (0.10 * r, -1.08 * r), (0.16 * r, -1.2 * r), (0.09 * r, -1.35 * r), (0.12 * r, -2.4 * r)], stuffs()["dark"], 24, "foot")
    foot.location = centre
    cradle = V.Parts()
    for k in range(4):
        a = math.radians(45 + 90 * k)
        cradle.tube("w", [(math.cos(a) * 1.16 * r * math.cos(q), math.sin(a) * 1.16 * r * math.cos(q), -1.16 * r * math.sin(q)) for q in np.linspace(0.12, math.pi / 2, 14)], 0.05 * r, 8)
    for o in cradle.done({"w": stuffs()["dark"]}, ID, {}):
        o.location = centre
    return ball


def candelabrum(s, sizes):
    """Five arms on a foot: the pans (x, y, z) and the candles (radius, height). Gives back its objects' parent and, for each candle,
    the candle and its place on it."""
    root = bpy.data.objects.new("holder", None)
    bpy.context.scene.collection.objects.link(root)
    p = V.Parts()
    p.tube("b", [(0, 0, 0.0), (0, 0, 0.012), (0, 0, 0.02), (0, 0, 0.035), (0, 0, 0.055), (0, 0, 0.09), (0, 0, 0.16), (0, 0, 0.23)], [0.058, 0.056, 0.030, 0.014, 0.022, 0.012, 0.016, 0.010], 20)
    objs, stands = [], []
    for k, ((x, y, z), r, h) in enumerate(sizes):
        far = math.hypot(x, y)
        if far > 0.01:
            u, w = x / far, y / far
            arc = [(0, 0, 0.10)] + [(u * far * q, w * far * q, 0.10 + (z - 0.10) * (0.35 * q + 0.95 * math.sin(math.pi * q * 0.72))) for q in np.linspace(0.12, 0.85, 12)] + [(x, y, z - 0.022)]
            p.tube("b", arc, 0.0058, 9)
            p.tube("b", [(x, y, z - 0.015), (x, y, z - 0.034), (x, y, z - 0.055), (x, y, z - 0.10), (x, y, z - 0.145)], [0.010, 0.005, 0.0075, 0.0035, 0.0012], 10)
        pan = M.turned([(0.0, -0.022), (0.022, -0.022), (0.030, -0.017), (0.045, -0.012), (0.052, -0.004), (0.078, 0.006), (0.080, 0.010), (0.060, 0.014), (r * 1.25, 0.020), (r * 1.22, 0.034), (r * 1.02, 0.034), (r * 1.0, 0.018), (0.0, 0.018)], s["brass"], 48, "pan")
        pan.scale = (1.06 if far < 0.01 else 0.86,) * 3
        pan.location = (x, y, z)
        pan.parent = root
        c = candle(r, h, 21 + k)
        stands.append((c, Vector((x, y, z + 0.016))))
    for o in p.done({"b": s["brass"]}, ID, {}):
        o.parent = root
    return root, stands


# --- cabin, 486..531 ------------------------------------------------------------------------------------------

def pan(f, a, b, y0, y1):
    return y0 + (y1 - y0) * min(1.0, max(0.0, (f - a) / (b - a)))


def young():
    return EP.Person("young", 1.78, None, 0.6)


def cabin():
    cam = T.camera()
    cam.data.clip_start = 0.03
    pitch = 1.5
    s, left, right, marks, _ = room()
    swing = door(left, s)
    T.aim(cam, (0, 0, 1.0), -2.3, pitch)
    # The passage behind the door, where the light comes from.
    left.box(1.2, 3.3, 0, HIGH, -1.7, -1.75, s["panel"])
    left.box(3.0, 3.1, 0, HIGH, -1.7, -0.06, s["wall"])
    left.box(1.3, 1.4, 0, HIGH, -1.7, -0.06, s["wall"])
    top = desk(s)
    # On the desk: an open book, another on a stand, dark heaps of things.
    b = open_book(0.34, 0.24, Q.simple((40, 26, 22), 0.6, name="m_cover_dark"), (150, 166, 194), 0.05, 3)
    b.matrix_world = Matrix.Translation(T.ground(cam, 187, 211, top)) @ Matrix.Rotation(math.radians(-12), 4, "Z")
    b.matrix_world = Matrix.Translation((-1.02, 4.18, top + 0.045)) @ Matrix.Rotation(math.radians(-14), 4, "Z") @ Matrix.Rotation(math.radians(26), 4, "X")
    b = open_book(0.36, 0.26, Q.simple((58, 34, 20), 0.6, name="m_cover_brown"), (150, 104, 62), 0.045, 5)
    b.matrix_world = Matrix.Translation((-1.50, 4.34, top + 0.13)) @ Matrix.Rotation(math.radians(12), 4, "Z") @ Matrix.Rotation(math.radians(58), 4, "X")
    for x, y, r, col in ((-0.86, 4.44, 0.075, (34, 30, 30)), (-1.92, 4.2, 0.09, (30, 26, 24)), (-2.05, 4.5, 0.12, (36, 30, 26))):
        o = M.turned([(0.0, 0.0), (r, 0.0), (r * 1.1, r * 0.8), (r * 0.7, r * 1.9), (r * 0.4, r * 2.2), (r * 0.5, r * 2.5), (0.0, r * 2.5)], Q.simple(col, 0.4, 0.5, "m_jar", 0.3), 28, "jar")
        o.location = (x, y, top)
    # The table with the five candles, polished.
    shine = Q.wood((58, 32, 22), "m_polished", "x", None, 0.35, 0.16, 0.6, 1.0)
    at = T.seen(cam, 340, 236, 4.25)
    board = M.turned([(0.0, 0.0), (0.84, 0.0), (0.88, 0.012), (0.88, 0.03), (0.84, 0.04), (0.0, 0.04)], shine, 96, "board", False)
    board.location, board.scale = (at.x + 0.10, 4.35, 0.79), (1.15, 0.92, 1)
    for x, y in ((-0.5, -0.4), (0.5, -0.4), (-0.5, 0.4), (0.5, 0.4)):
        M.turned([(0.03, 0.0), (0.045, 0.3), (0.03, 0.4), (0.045, 0.7), (0.05, 0.8)], s["dark"], 16, "leg").location = (at.x + 0.10 + x, 4.35 + y, 0)
    holder, stands = candelabrum(s, [((0, 0, 0.245), 0.027, 0.125), ((-0.19, -0.02, 0.19), 0.027, 0.095), ((0.20, 0.03, 0.20), 0.027, 0.10), ((-0.03, -0.17, 0.185), 0.027, 0.09), ((0.05, 0.17, 0.19), 0.027, 0.10)])
    stand = Vector((at.x, 4.30, 0.83))
    holder.location = stand
    flames = []
    for k, (c, q) in enumerate(stands):
        c.location = stand + q
        flames.append((Flame(0.055, 3 + k, 0.9 if k < 3 else 0.0, (255, 192, 130)), stand + q + Vector((0, 0, sum(v.co.z for v in c.data.vertices[-1:]) + 0.003))))
    flames = [(fl, Vector((q.x, q.y, stand.z + stands[k][1].z + (0.125, 0.095, 0.10, 0.09, 0.10)[k] + 0.004))) for k, (fl, q) in enumerate(flames)]
    for k, (wall, t, z) in enumerate(((left, 2.85, 1.20), (left, 3.95, 1.20), (right, 2.83, 1.22))):
        q = sconce(wall, t, z, s, 40 + k)
        flames.append((Flame(0.06, 11 + k, 1.7, (255, 184, 122)), q))
    # The lamp of glass that hangs before the corner.
    lx = T.seen(cam, 385, 122, 6.6)
    glass = S.Net("m_flask", 0.08, 0.8)
    glass = glass.done(S.lin(16, 17, 20))
    M.turned([(0.0, -0.19), (0.06, -0.185), (0.075, -0.17), (0.05, -0.155), (0.11, -0.13), (0.165, -0.06), (0.175, 0.0), (0.15, 0.08), (0.09, 0.15), (0.05, 0.19), (0.06, 0.21), (0.03, 0.23), (0.0, 0.23)], glass, 40, "flask").location = lx
    p = V.Parts()
    for a in (0, 2.1, 4.2):
        p.tube("i", [lx + Vector((0.055 * math.cos(a), 0.055 * math.sin(a), 0.20)), lx + Vector((0, 0, 0.46))], 0.006, 6)
    p.tube("i", [lx + Vector((0, 0, 0.44)), Vector((lx.x, lx.y, HIGH))], 0.007, 6)
    p.done({"i": s["iron"]}, ID, {})
    # Before us: a table with a globe, a clasped book and a casket.
    T.aim(cam, (0, 0, 1.0), -2.3, pitch)
    cloth = Q.wood((52, 30, 24), "m_neartable", "x", None, 0.35, 0.3, 0.5, 1.0)
    M.box((0.1, 0.80, 0.69), (1.7, 0.85, 0.04), cloth)
    map_ball(T.seen(cam, 613, 300, 1.30), 0.182, (6, 26, -42))
    cover = R.brocade("m_bookcover", (122, 34, 26), (30, 16, 14), 34.0)
    cover.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.0
    for link in list(cover.node_tree.nodes["Principled BSDF"].inputs["Metallic"].links):
        cover.node_tree.links.remove(link)
    big = book((0.19, 0.32, 0.075), cover, (190, 158, 98))
    near = T.ground(cam, 468, 341, 0.71 + 0.075)
    big.matrix_world = Matrix.Translation(near + Vector((-0.806, 0.592, 0)) * 0.095 + Vector((0.592, 0.806, 0)) * 0.16 - Vector((0, 0, 0.075))) @ Matrix.Rotation(math.radians(143.7), 4, "Z")
    green = Q.simple((62, 62, 38), 0.6, 0.3, "m_casket", 0.3, 20)
    c = T.ground(cam, 226, 384, 0.71) + Vector((0, 0.02, 0))
    turned_ = Matrix.Translation(c) @ Matrix.Rotation(math.radians(10), 4, "Z")
    M.soft(M.box((0, 0, 0), (0.155, 0.09, 0.03), green), 0.004).matrix_world = turned_ @ Matrix.Translation((0, 0, 0.015))
    n = 14
    arc = [(0.045 * math.cos(k), 0.045 * math.sin(k)) for k in np.linspace(0, math.pi, n)]
    lid = M.put([(x, y, z) for x in (-0.0775, 0.0775) for y, z in arc], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))], green, "lid")
    lid.matrix_world = turned_ @ Matrix.Translation((0, 0.050, 0.075)) @ Matrix.Rotation(math.radians(-74), 4, "X")
    _, coin = M.coins()
    rnd = random.Random(5)
    for _ in range(16):
        M.drop(coin, turned_ @ Vector((rnd.uniform(-0.06, 0.06), rnd.uniform(-0.03, 0.03), 0.026)), 0.010, rnd, 25)
    # The man at the door.
    man = EP.Actor(young())
    blade = sabre(0.92)
    man.wear(blade, "hand.R", grip("young", "R", (0.80, 0.05, 0.10)))

    R.room_light((0.08, 0.13, 0.16), 0.10, 0.03)
    # Moonlight through the windows; candles behind us on the globe; what light the candles throw on the ceiling.
    for q in marks:
        a = R.lamp(q + Vector((-0.10, -0.08, 0.1)), q + Vector((-2.0, -1.7, -1.0)), 5.0, (0.55, 0.9), (132, 176, 206))
        a.visible_camera = False
    key = R.lamp(Vector((-0.75, 0.05, 1.62)), T.seen(cam, 600, 310, 1.3), 3.4, (0.12, 0.12), (255, 208, 160), 62)
    low = R.lamp(Vector((-0.9, 0.35, 1.25)), T.ground(cam, 420, 345, 0.75), 0.8, (0.1, 0.1), (255, 214, 168), 70)
    wash = R.lamp(Vector((-0.9, 3.2, 1.9)), left.at(2.2, 0.0, 1.7), 5.5, (0.4, 0.4), (255, 188, 132), 120)
    back = R.lamp(left.at(2.3, -1.1, 2.3), left.at(2.2, -0.2, 0.9), 0.0, (0.4, 0.4), (255, 180, 120))
    for o in (key, low, wash, back):
        o.visible_glossy = False

    def animate(f):
        t = f / RATE
        T.aim(cam, (0, 0, 1.0), pan(f, 486, 531, -2.3, 7.9), pitch)
        opened = path([(516, 0.0), (518, 14.0), (520, 52.0), (523, 74.0), (531, 80.0)], f)
        swing(opened)
        back.data.energy = 9.0 * smooth((f - 516) / 4.0)
        draught = 0.45 * smooth((f - 517) / 3.0) * (1 - 0.6 * smooth((f - 523) / 6.0))
        for k, (fl, at_) in enumerate(flames):
            fl.to(at_, t, 1.0, draught * (1 if k < 5 else 0.6))
        k = smooth((f - 524) / 7.0)
        lean = EP.between({"spine": (4, 0, 0), "arm.R": (28, -20, 0), "fore.R": (45, 0, 0), "arm.L": (-10, -25, 0), "fore.L": (30, 0, 0), "thigh.R": (20, -6, 0), "shin.R": (-30, 0, 0), "thigh.L": (-10, -6, 0), "shin.L": (-15, 0, 0)},
                          {"spine": (22, 0, 0), "head": (-14, 0, 0), "arm.R": (52, -14, 0), "fore.R": (12, 0, 0), "arm.L": (-20, -25, 0), "fore.L": (40, 0, 0), "thigh.R": (48, -6, 0), "shin.R": (-46, 0, 0), "foot.R": (4, 0, 0), "thigh.L": (-24, -6, 0), "shin.L": (-16, 0, 0), "foot.L": (22, 0, 0)}, k)
        man.set(lean, left.at(2.12 - 0.17 * k, -0.95 + 1.25 * k, 0.01), -45 + 27 * k)
        man.o.hide_render = blade.hide_render = f < 522
        return cam
    return animate


def sabre(long=0.9, wide=0.034):
    """A curved sabre, its grip through the origin along z, the blade up from it and bent back to -x."""
    steel = Q.metal((196, 200, 206), 0.18, "m_sabre", 0.15, 12)
    grip_ = Q.simple((46, 30, 24), 0.6, 0.3, "m_sabregrip", 0.3, 40)
    n = 26
    v, f = [], []
    for k in range(n + 1):
        q = k / n
        x = -0.16 * long * q ** 2
        z = 0.06 + (long - 0.06) * q
        w = wide * (1 - 0.15 * q) * (1 if q < 0.8 else math.sqrt(max(0.0, 1 - ((q - 0.8) / 0.2) ** 2)) + 0.02)
        tilt = 0.32 * q
        a, b = Vector((x + w / 2 * math.cos(tilt), 0, z + w / 2 * math.sin(tilt))), Vector((x - w / 2 * math.cos(tilt), 0, z - w / 2 * math.sin(tilt)))
        m = a.lerp(b, 0.72)
        v += [a, m + Vector((0, 0.0032, 0)), b, m - Vector((0, 0.0032, 0))]
    f = [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(n) for i in range(4)]
    blade = M.put(v, f, steel, "blade")
    p = V.Parts()
    p.tube("g", [(0, 0, -0.065), (0.004, 0, 0.0), (0, 0, 0.05)], [0.013, 0.015, 0.013], 12)
    p.tube("b", [(0.0, 0, 0.055), (0.050, 0, 0.050), (0.062, 0, 0.0), (0.045, 0, -0.06), (0.0, 0, -0.072)], 0.005, 8)
    p.tube("b", [(-0.045, 0, 0.062), (0.0, 0, 0.055)], 0.006, 8)
    p.tube("b", [(0, 0, -0.06), (-0.006, 0, -0.082)], [0.017, 0.012], 12)
    return M.joined([blade] + p.done({"g": grip_, "b": stuffs()["brass"]}, ID, {}), "sabre")


def grip(name, side, way, back=(-1, 0, 0), scale=1.0, tall=1.78):
    """The rest of a weapon made along +z in that hand as he stands in JOINTS, 1 high: it points along way, its edge from `back`."""
    j = EP.JOINTS[name]
    s = 1 if side == "L" else -1
    a, b = Vector(j["hand"]), Vector(j["hand_end"])
    p = a.lerp(b, 0.62)
    p.y *= s
    z = Vector(way).normalized()
    x = (Vector(back) * -1 - z * z.dot(Vector(back) * -1)).normalized()
    y = z.cross(x)
    return Matrix.Translation(p) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Scale(scale / tall, 4)


# --- candles, 532..559 -----------------------------------------------------------------------------------------

def candles():
    cam = T.camera()
    cam.data.clip_start = 0.03
    s, left, right, _, _ = room()
    door(left, s)
    eye = left.at(0.80, 2.30, 1.22)
    T.aim(cam, eye, -40.0, 0.75)
    sees = lambda px, py, d: T.seen(cam, px, py, d)  # noqa: E731
    foot = sees(387, 337, 1.10)
    right_, ahead = Vector((0.766, 0.643, 0)), Vector((-0.643, 0.766, 0))
    top = foot.z
    shine = Q.wood((34, 24, 22), "m_blacktable", "x", None, 0.3, 0.12, 0.6, 1.0)
    M.box((foot.x, foot.y, top - 0.02), (1.7, 0.95, 0.04), shine, math.radians(40)).location = foot + right_ * -0.1 + ahead * 0.08 - Vector((0, 0, 0.022))
    k = 1.10 / T.FOCUS
    # Where the pans are in the picture: beside the stem (pixels), how high over the foot, how deep behind it.
    spots = [((-2, 148), 0.02, 0.031, 0.155), ((-117, 122), 0.0, 0.027, 0.125), ((125, 118), 0.02, 0.029, 0.135), ((-20, 113), -0.17, 0.030, 0.125), ((18, 124), 0.17, 0.027, 0.115)]
    holder, stands = candelabrum(s, [(((x * k), deep, y * k), r, h) for (x, y), deep, r, h in spots])
    turn = Matrix.Rotation(math.radians(40), 4, "Z")
    flames = [Flame(0.055, 5 + i, 0.9 if i < 4 else 0.5, (255, 176, 104)) for i in range(5)]
    # The blade, close to us, its flat to the eye.
    steel = S.Net("m_bigblade", 0.16, 0.6)
    steel.b.inputs["Metallic"].default_value = 0.95
    at_ = steel.node("TexCoord").outputs["Object"]
    streak = steel.noise(at_, 60.0, 4, 0.7, (1.0, 1.0, 0.03))
    steel.bump(streak, 0.12, 0.002)
    steel = steel.done(steel.times(S.lin(206, 200, 190), steel.span(streak, 0.3, 0.7, 0.8, 1.1)))
    n = 40
    v = []
    for i in range(n + 1):
        q = i / n
        bend = 0.16 * (1 - q) ** 2 - 0.02 * q
        z = 0.62 * (1 - q)
        w = 0.105 * (1 if q < 0.78 else math.sqrt(max(0.0, 1 - ((q - 0.78) / 0.22) ** 2)) + 0.01)
        a, b = bend * -1 + w, bend * -1 - w * 0.55
        for x, y in ((a, 0.0), (a - 0.26 * w, -0.0115), (b + 0.30 * w, -0.0125), (b, -0.002), (b, 0.002), (b + 0.30 * w, 0.0125), (a - 0.26 * w, 0.0115)):
            v.append((x, y, z))
    blade = M.put(v, [(7 * i + j, 7 * i + (j + 1) % 7, 7 * i + 7 + (j + 1) % 7, 7 * i + 7 + j) for i in range(n) for j in range(7)], steel, "blade", False)
    M.soft(blade, 0.0008)
    # The night's light on the walls, what gleams on the brass once the flames are gone.
    R.room_light((0.12, 0.13, 0.19), 0.17, 0.10)
    cool = R.lamp(eye + right_ * 0.62 - ahead * 0.5 + Vector((0, 0, 0.75)), left.at(1.0, 0, 1.0), 40.0, (0.14, 0.14), (176, 178, 214), 100)
    gold = R.lamp(eye - right_ * 1.0 + ahead * 0.35 + Vector((0, 0, 0.95)), foot + Vector((0, 0, 0.15)), 0.0, (0.5, 0.35), (255, 196, 116), 70)
    gold.visible_glossy = True
    glint = R.lamp(eye + right_ * 0.55 + ahead * 0.05 + Vector((0, 0, 0.25)), eye + ahead * 0.8, 0.0, (1.3, 0.7), (255, 204, 116), 90)
    glint.visible_glossy, glint.visible_diffuse = True, False
    wall_ = R.lamp(foot + Vector((0, 0, 0.55)) + ahead * 0.35, left.at(0.70, 0, 1.45), 0.0, (0.25, 0.25), (255, 128, 72), 150)

    def animate(f):
        t = f / RATE
        gone = path([(543, 0.0), (545, 0.10), (547, 0.30), (550, 0.72), (553, 1.25), (556, 1.8)], f)
        shake = 0.012 * math.sin(9 * t) * smooth((f - 539) / 1.5) * (1 - smooth((f - 543) / 2))
        base = Matrix.Translation(foot - right_ * 0.62 * gone - ahead * 0.55 * gone) @ turn @ Matrix.Rotation(math.radians(-14) * gone + shake, 4, "Y")
        holder.matrix_world = base
        lit = 1.0 if f < 539 else path([(539, 0.8), (540, 0.35), (541, 0.0)], f)
        x_blade = path([(538, -40.0), (539, 60.0), (540, 172.0), (541, 306.0), (542, 470.0), (543, 640.0), (544, 860.0)], f)
        blade.hide_render = not 539 <= f <= 543
        lean = -9 - 3 * (f - 540)
        blade.matrix_world = Matrix.Translation(sees(x_blade, 208, 0.80)) @ turn @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Rotation(math.radians(-6), 4, "Z") @ Matrix.Rotation(math.radians(5), 4, "X")
        for i, ((c, q), fl) in enumerate(zip(stands, flames)):
            home = 387 + spots[i][0][0]
            # Cut through when the edge has come so far; then they fly with the blade, turning.
            hit = next((g for g in np.arange(538.5, 545, 0.1) if path([(538, -40.0), (539, 60.0), (540, 172.0), (541, 306.0), (542, 470.0), (543, 640.0), (544, 860.0)], g) > home - 60 - 70 * (i in (0, 2, 3))), 544.0) - (0.6 if i in (0, 2) else 0.0)
            w = max(0.0, f - hit)
            fly = Vector((0.0, 0.0, 0.0)) + right_ * (0.115 * w + 0.028 * w * w) + Vector((0, 0, 0.030 * w - 0.012 * w * w)) - ahead * 0.02 * w * (1 if i % 2 else -1)
            c.matrix_world = Matrix.Translation(fly) @ (base if w == 0 else Matrix.Translation(foot) @ turn) @ Matrix.Translation(q) @ Matrix.Rotation(math.radians(13 + 4 * i) * w, 4, "Y") @ Matrix.Rotation(math.radians(5 * i - 8) * w, 4, "X")
            c.hide_render = bool(w > 6)
            _, r, h = spots[i][1:]
            fl.to(c.matrix_world @ Vector((0, 0, h + 0.004)), t, lit if w == 0 else 0.0, 0.0 if f < 538 else -0.5 * smooth(f - 537.5))
        much = path([(532, 1.0), (538, 1.04), (539, 0.9), (540, 0.35), (541, 0.10), (542, 0.03), (543, 0.0)], f)
        wall_.data.energy = 5.0 * much * (1 + 0.05 * math.sin(11 * t) + 0.04 * math.sin(17.3 * t))
        gold.data.energy = path([(538, 0.0), (539, 3.0), (540, 4.6), (542, 4.8), (543, 3.4), (544, 1.5), (546, 0.0)], f)
        glint.data.energy = 2.2 if 538 < f < 545 else 0.0
        cool.data.energy = path([(532, 4.5), (543, 7.0), (548, 7.5), (559, 4.5)], f)
        return cam
    return animate


# --- chest, 560..583 --------------------------------------------------------------------------------------------

class Arm:
    """The model of a forearm (intro_arm.glb, a left one): its sleeve drawn out to the elbow, its fingers bent as told, set by where the
    middle of its grip is, which way it reaches and where the back of the hand looks. side "R" is it seen in a mirror."""

    def __init__(self, side, fist=0.0, long=2.3):
        o = M.joined(M.model("tools/comfyui/films_ny/models/intro_arm.glb", 0.38, (0, 0, 0), 0), "arm")
        for slot in o.material_slots:
            b = next(q for q in slot.material.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
            for key in ("Metallic", "Roughness"):
                for link in list(b.inputs[key].links):
                    slot.material.node_tree.links.remove(link)
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.0, 0.6
            b.inputs["Specular IOR Level"].default_value = 0.3
        n = len(o.data.vertices)
        v = np.empty(n * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3).astype(float) - (0, 0, 0.19)
        y = v[:, 1]
        k = np.maximum(0, -0.10 - y)
        wide = 1 + 0.9 * k * (long - 1) / 1.3
        v[:, 0], v[:, 2] = v[:, 0] * wide, v[:, 2] * wide
        v[:, 1] = np.where(y < -0.10, -0.10 - k * long, y)
        if fist:
            finger = (y > 0.24) & ~((v[:, 2] < -0.04) & (y < 0.33))
            s = v[finger, 1] - 0.24
            bend = math.radians(fist) * np.minimum(1.0, s / 0.20)
            # Bent about the knuckles in an arc: what lies deeper in the hand turns on a shorter one.
            r = 0.20 / math.radians(fist)
            z0 = 0.10
            q = r - (z0 - v[finger, 2])
            v[finger, 1] = 0.24 + q * np.sin(bend) + np.maximum(0, s - 0.20) * np.cos(bend)
            v[finger, 2] = z0 - r + q * np.cos(bend) - np.maximum(0, s - 0.20) * np.sin(bend)
        if side == "R":
            v[:, 0] *= -1
        o.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
        if side == "R":
            o.data.flip_normals()
        if "custom_normal" in o.data.attributes:
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        o.data.shade_smooth()
        o.data.update()
        self.o = o

    def to(self, at, way, back, size=0.39):
        y = Vector(way).normalized()
        x = y.cross(Vector(back)).normalized()
        z = x.cross(y)
        self.o.matrix_world = Matrix.Translation(at) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Scale(size, 4) @ Matrix.Translation((0, -0.30, 0.02))


def little_chest(long, deep, high):
    """The chest, its near lower corner at the origin, long along +x and deep along +y: the box, and the lid hung on the near edge."""
    iron = Q.simple((142, 146, 126), 0.45, 0.5, "m_chestiron", 0.4, 60, 0.5)
    skin = Q.wood((58, 40, 30), "m_chestskin", "x", None, 0.4, 0.5, 0.35, 5.0)
    gilt = Q.metal((190, 168, 96), 0.3, "m_cheststud", 0.1)
    lining = Q.simple((40, 24, 18), 0.8, 0.1, "m_chestlining", 0.3, 30)
    rnd = random.Random(4)
    t = 0.012
    parts = []
    for a, b, sx, sy in ((long / 2, t / 2, long, t), (long / 2, deep - t / 2, long, t), (t / 2, deep / 2, t, deep), (long - t / 2, deep / 2, t, deep)):
        parts.append(M.box((a, b, high / 2), (sx, sy, high), skin))
    parts.append(M.box((long / 2, deep / 2, 0.02), (long - 2 * t, deep - 2 * t, 0.01), lining))
    for a, b, sx, sy in ((long / 2, t, long, 0.004), (long / 2, deep - t, long, 0.004), (t, deep / 2, 0.004, deep), (long - t, deep / 2, 0.004, deep)):
        parts.append(M.soft(M.box((a, b, high), (sx + 0.012, sy + 0.012, 0.010), Q.metal((176, 138, 66), 0.35, "m_chestrim", 0.2, 30)), 0.003))
    # Bands beaten over its edges, their inner rims uneven.

    def band(foot, along, up, wide):
        n = 34
        rim = [wide * (0.72 + 0.5 * rnd.random()) for _ in range(n + 1)]
        a, b = Vector(along), Vector(up).normalized()
        v = [Vector(foot) + a * (i / n) for i in range(n + 1)] + [Vector(foot) + a * (i / n) + b * rim[i] for i in range(n + 1)]
        o = M.put(v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], iron, "band")
        o.modifiers.new("thick", "SOLIDIFY").thickness = 0.003
        parts.append(o)
    e, w = 0.0025, 0.017
    for o, a, long_ in (((-e, 0, 0), (0, 1, 0), deep), ((0, -e, 0), (1, 0, 0), long), ((long + e, 0, 0), (0, 1, 0), deep), ((0, deep + e, 0), (1, 0, 0), long)):
        o, a = Vector(o), Vector(a)
        band(o, a * long_, (0, 0, 1), w)
        band(o + Vector((0, 0, high)), a * long_, (0, 0, -1), w)
        band(o, Vector((0, 0, high)), a, w)
        band(o + a * long_, Vector((0, 0, high)), -a, w)
    for o in parts:
        for m in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
    body = M.joined(parts, "chest")
    # The lid: half a round, its caps of iron, rows of studs over it.
    n = 22
    r, up = deep / 2, deep * 0.50
    arc = [(r - r * math.cos(math.pi * k / n), up * math.sin(math.pi * k / n)) for k in range(n + 1)]
    v = [(x, y, z) for x in (0.0, long) for y, z in arc]
    lid = [M.put(v, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], skin, "lid"), M.put(v, [(0, n, 2 * n + 1, n + 1)], lining, "under")]
    for x in (-0.004, long + 0.004):
        lid.append(M.put([(x, y, z) for y, z in arc], [tuple(range(n + 1))], iron, "cap"))
    for x0, x1 in ((-0.004, 0.020), (long - 0.020, long + 0.004)):
        lid.append(M.put([(x, r + (y - r) * 1.02, z * 1.02) for x in (x0, x1) for y, z in arc], [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], iron, "hoop"))
    for x in (0.008, long * 0.30, long * 0.70, long - 0.008):
        for k in np.linspace(0.05, 0.95, 12 if 0.01 < x < long - 0.01 else 20):
            a = math.pi * k
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.0046 if 0.01 < x < long - 0.01 else 0.0036, location=(x, r - r * 1.02 * math.cos(a), up * 1.02 * math.sin(a)))
            bpy.context.object.data.materials.append(gilt)
            bpy.context.object.data.shade_smooth()
            lid.append(bpy.context.object)
    lid = M.joined(lid, "lid")
    return body, lid


def beads(points, r, material, seed=1):
    """Beads on a string along the points."""
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, -50))
    one = bpy.context.object
    one.data.materials.append(material)
    one.data.shade_smooth()
    out, way = [], [Vector(p) for p in points]
    for a, b in zip(way, way[1:]):
        n = max(1, round((b - a).length / (2 * r)))
        for i in range(n):
            out.append(M.again(one, a.lerp(b, i / n), rnd.uniform(0, 6), (r * rnd.uniform(0.85, 1.05), r, r)))
    return out


def chest():
    cam = T.camera()
    cam.data.clip_start = 0.02
    s = stuffs()
    pitch, eye = -22.0, Vector((0, 0, 0.56))
    T.aim(cam, eye, 0, pitch)
    g = lambda px, py, z=0.0: T.ground(cam, px, py, z)  # noqa: E731
    table = Q.wood((92, 54, 32), "m_chesttable", "x", (0.21, "y"), 0.45, 0.4, 0.45, 1.6)
    M.box((0, 0.9, -0.03), (4, 1.6, 0.06), table)
    # The wall behind it: boards, a rail that falls to the right, a post, panels.
    turn = math.radians(-11)
    foot = g(330, 175)
    u, v = Vector((math.cos(turn), math.sin(turn), 0)), Vector((-math.sin(turn), math.cos(turn), 0))
    put = lambda a, z, w, h, o, d, m: M.soft(M.box(foot + u * a + v * (o - d / 2 + 0.16) + Vector((0, 0, z + h / 2)), (w, d, h), m, turn), 0.006)  # noqa: E731
    wall_ = Q.wood((96, 46, 30), "m_chestwall", "z", (0.25, "x"), 0.4, 0.5, 0.35, 1.2)
    put(0, -0.6, 5, 2.2, 0.06, 0.05, wall_)
    put(-0.5, 0.13, 1.5, 0.035, 0.0, 0.05, s["trim"])
    put(0.95, 0.13, 1.3, 0.035, 0.0, 0.05, s["trim"])
    put(0.215, -0.6, 0.12, 2.2, 0.0, 0.10, s["post"])
    for a, w in ((-0.42, 0.62), (0.80, 0.50)):
        put(a, 0.285, w, 0.03, 0.0, 0.03, s["trim"])
        for e in (-1, 1):
            put(a + e * (w / 2), 0.285, 0.03, 0.6, 0.0, 0.03, s["trim"])
        put(a, 0.31, w - 0.03, 0.6, 0.03, 0.02, s["panel"])
    for a, w in ((-0.36, 0.42), (0.78, 0.42)):
        put(a, -0.12, w, 0.02, 0.0, 0.03, s["trim"])
        put(a, 0.05, w, 0.02, 0.0, 0.03, s["trim"])
    # On the table: a dark case with a brocade bolster before it, a string of beads and coins, charts.
    M.soft(M.box(g(60, 150) + Vector((-0.06, 0.24, 0.17)), (0.66, 0.34, 0.34), Q.simple((30, 40, 30), 0.5, 0.35, "m_greencase", 0.3, 8), math.radians(-8)), 0.02)
    thick = 0.078
    a, b = g(-60, 178) + Vector((0, thick, thick)), g(190, 178) + Vector((0, thick, thick))
    long_ = (b - a).length
    cloth = R.brocade("m_bolster", (196, 142, 56), (58, 22, 20), 52.0)
    for link in list(cloth.node_tree.nodes["Principled BSDF"].inputs["Metallic"].links):
        cloth.node_tree.links.remove(link)
    cloth.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.0
    bol = M.turned([(0.0, 0.0), (0.7 * thick, 0.0), (thick, 0.02), (1.02 * thick, 0.1), (1.02 * thick, long_ - 0.03), (0.9 * thick, long_ - 0.005), (0.0, long_)], cloth, 40, "bolster")
    bol.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    gold, bead = Q.metal((226, 178, 82), 0.28, "m_beadgold", 0.2, 60), Q.simple((74, 54, 70), 0.2, 0.7, "m_beaddark", 0.3, 40)
    beads([b + Vector((-0.012, 1.06 * thick * math.cos(k), 1.06 * thick * math.sin(k))) for k in np.linspace(0.4, 3.6, 16)], 0.0055, gold, 5)
    line = [(282, 283), (270, 285), (276, 300), (271, 315), (258, 326), (240, 331), (220, 330), (200, 329), (178, 328), (160, 322), (150, 310)]
    beads([g(x, y, 0.007) for x, y in line[:5]], 0.0075, gold, 6)
    beads([g(x, y, 0.008) for x, y in line[4:]], 0.0085, bead, 7)
    silver, coin = M.coins()
    rnd = random.Random(8)
    for x, y, k, r in ((232, 294, coin, 0.021), (246, 340, coin, 0.018), (228, 346, silver, 0.017), (205, 350, coin, 0.017), (212, 300, silver, 0.015)):
        M.drop(k, g(x, y), r, rnd)
    M.rolled_maps(cam, (g(492, 330, 0.0), g(720, 215, 0.0)), 0.027, (0.62, 0.016))
    M.rolled_maps(cam, (g(505, 372, 0.0), g(640, 290, 0.0)), 0.014, (0.75, 0.014), False)
    M.rolled_maps(cam, (g(560, 374, 0.0), g(700, 300, 0.0)), 0.010, (0.35, 0.014), False)
    M.chart_cloth(g(330, 362), 20, 0.20, 0.11, M.chart_ink("m_chestchart", 5.0, (150, 104, 66), scale=9.0), 4, 0.002, 0.003)
    # The chest.
    c0, c1, c2 = g(345, 338), g(462, 300), g(281, 288)
    way = (c1 - c0).normalized()
    long, deep, high = 0.27, 0.158, 0.108
    yaw = math.atan2(way.y, way.x)
    body, lid = little_chest(long, deep, high)
    heap = []
    for k in range(170):
        x, y = rnd.uniform(0.022, long - 0.022), rnd.uniform(0.022, deep - 0.022)
        o = M.drop(coin if rnd.random() < 0.8 else silver, (x, y, high - 0.030 + 0.030 * math.sin(math.pi * x / long) * math.sin(math.pi * y / deep) + 0.006 * rnd.random()), 0.0185 * rnd.uniform(0.85, 1.15), rnd, 34)
        heap.append(o)
    heap += beads([(0.035 + 0.016 * k, deep * 0.66 + 0.022 * math.cos(k), high + 0.004 + 0.026 * math.sin(math.pi * k / 7)) for k in range(8)], 0.0085, gold, 9)
    rest = [(o, o.matrix_basis.copy()) for o in heap]
    left, right = Arm("L"), Arm("R", 62)

    R.room_light((0.16, 0.13, 0.15), 0.05, 0.10)
    key = R.lamp(Vector((0.62, 0.02, 0.95)), g(400, 270, 0.06), 1.7, (0.07, 0.07), (255, 208, 160), 62)
    side = R.lamp(Vector((-0.55, 0.10, 0.75)), g(320, 270, 0.05), 1.0, (0.10, 0.10), (255, 200, 146), 46)
    far = R.lamp(Vector((0.95, 0.75, 0.95)), foot + Vector((0.1, 0, 0.3)), 0.7, (0.2, 0.2), (255, 186, 132), 120)
    for o in (key, side, far):
        o.visible_glossy = True
    T.aim(cam, eye, 0, pitch)

    def at(px, py, d):
        T.aim(cam, eye, 0, pitch)
        return T.seen(cam, px, py, d)
    # The hands: where the grip is in the picture and how far off, the way they reach, where their backs look.
    LEFT = [(560, (52, 290, 0.60)), (562, (110, 262, 0.66)), (564, (205, 232, 0.76)), (566, (228, 218, 0.80)), (568, (238, 210, 0.82)), (572, (238, 214, 0.82)), (575, (208, 226, 0.78)), (578, (150, 262, 0.68)), (581, (95, 318, 0.58)), (583, (-40, 372, 0.52))]
    RIGHT = [(560, (440, 372, 0.60)), (562, (470, 320, 0.66)), (564, (492, 262, 0.74)), (566, (508, 244, 0.77)), (568, (512, 238, 0.78)), (572, (510, 240, 0.78)), (575, (486, 266, 0.74)), (578, (440, 330, 0.62)), (580, (400, 420, 0.54)), (583, (380, 560, 0.5))]
    LID = [(560, 100.0), (566, 101.0), (572, 98.0), (574, 96.0), (576, 74.0), (577, 40.0), (578, 6.0), (579, 0.0)]
    TUG = [(574, (0, 0, 0)), (576, (-0.012, -0.018, 0)), (578, (-0.045, -0.085, 0)), (580, (-0.09, -0.23, 0.005)), (581, (-0.11, -0.31, 0.01)), (583, (-0.16, -0.55, 0.02))]
    IN = [(560, 0.0), (564, 0.45), (568, 1.0), (573, 1.0), (578, 0.5), (581, 0.15), (583, 0.0)]

    def animate(f):
        near = path(IN, f)
        base = Matrix.Translation(c0 + Vector(path(TUG, f))) @ Matrix.Rotation(yaw, 4, "Z")
        body.matrix_world = base
        for o, m in rest:
            o.matrix_world = base @ m
        lid.matrix_world = base @ Matrix.Translation((0, 0, high + 0.004)) @ Matrix.Rotation(math.radians(path(LID, f)), 4, "X")
        left.to(at(*path(LEFT, f)), (0.80, 0.62, 0.10), (-0.25, 0.05, 1.0), 0.36)
        right.to(at(*path(RIGHT, f)), (0.18, 0.86, 0.32), (0.45, -0.35, 0.80), 0.36)
        T.aim(cam, eye + Vector((-0.02, 0.10, -0.035)) * near, 0, pitch)
        key.data.energy = 1.15 * path([(560, 1.0), (566, 0.8), (574, 0.85), (578, 1.05), (583, 0.8)], f)
        return cam
    return animate


# --- portrait, 584..604 --------------------------------------------------------------------------------------------

def portrait():
    cam = T.camera()
    cam.data.clip_start = 0.02
    s = stuffs()
    T.aim(cam, (0, 0, 0), 0, 0)
    sees = lambda px, py, d: T.seen(cam, px, py, d)  # noqa: E731
    # The wall: a lit post at the left, red boards, a niche of worn brown ones; past its end the grey room.
    d = 1.55
    x = lambda px: sees(px, 184, d).x  # noqa: E731
    red = Q.wood((128, 40, 26), "m_portraitred", "z", None, 0.35, 0.5, 0.35, 1.4)
    worn = Q.wood((92, 66, 44), "m_portraitworn", "z", None, 0.55, 0.6, 0.25, 2.2)
    pale = Q.wood((186, 116, 74), "m_portraitpost", "x", None, 0.35, 0.5, 0.3, 1.0)

    def slab(px0, px1, near, material, deep=0.05):
        a, b = x(px0), x(px1)
        return M.soft(M.box(((a + b) / 2, d - near + deep / 2, 0), (b - a, deep, 2.2), material), 0.004)
    slab(-120, 45, 0.10, pale, 0.15)
    slab(45, 178, 0.0, red)
    slab(178, 403, -0.03, worn)
    slab(410, 476, 0.0, Q.wood((138, 92, 62), "m_portraitframe", "z", None, 0.3, 0.5, 0.3, 1.0))
    M.box((x(406), d + 0.10, 0), (0.05, 0.02, 2.2), Q.simple((8, 7, 7), 0.9, name="m_gap"))
    # The room behind, by the light of its windows.
    M.box((1.6, 4.2, 0), (3.4, 0.05, 3.0), Q.wood((92, 80, 78), "m_beyond", "z", (0.4, "x"), 0.4, 0.6, 0.2, 1.0))
    grey = Q._once("m_greylight", lambda name: (lambda n: (setattr(n.b.inputs["Emission Strength"], "default_value", 0.45), n.put(n.b.inputs["Emission Color"], S.lin(96, 104, 118)), n.done((0, 0, 0)))[-1])(S.Net(name)))
    for px in (560, 632, 704):
        q = sees(px, 120, 4.1)
        M.box(q, (0.36, 0.02, 1.15), grey)
        for k in range(4):
            M.box(q + Vector((0, -0.03, -0.5 + 0.33 * k)), (0.36, 0.02, 0.025), s["dark"])
        M.box(q + Vector((0, -0.03, 0)), (0.025, 0.02, 1.15), s["dark"])
        M.box(q + Vector((0.24, -0.06, 0)), (0.10, 0.05, 1.5), s["post"])
    M.box((0.9, 2.6, -0.62), (1.6, 0.9, 0.04), s["dark"])
    small = M.turned([(0.0, 0.0), (0.05, 0.0), (0.05, 0.012), (0.018, 0.03), (0.030, 0.07), (0.022, 0.12), (0.030, 0.15), (0.014, 0.18), (0.018, 0.21), (0.0, 0.225)], Q.simple((150, 140, 136), 0.4, 0.4, "m_statue", 0.2, 30), 24, "statue")
    small.location, small.scale = sees(604, 348, 1.42), (0.62, 0.62, 0.62)
    # The candle before the wall at the left.
    c = candle(0.0535, 0.196, 77)
    spot = sees(62, 262, 0.86)
    c.location = spot
    p = M.turned([(0.0, -0.030), (0.022, -0.028), (0.034, -0.022), (0.062, -0.014), (0.070, -0.004), (0.094, 0.010), (0.096, 0.015), (0.066, 0.020), (0.0565, 0.024), (0.0, 0.020)], s["brass"], 56, "pan")
    p.location, p.scale = spot - Vector((0, 0, 0.018)), (1.06, 1.06, 1.06)
    t = V.Parts()
    q = spot - Vector((0, 0, 0.045))
    t.tube("b", [q, q - Vector((0, 0, 0.016)), q - Vector((0, 0, 0.034)), q - Vector((0, 0, 0.3))], [0.020, 0.008, 0.013, 0.004], 14)
    t.done({"b": s["brass"]}, ID, {})
    fl = Flame(0.085, 3, 1.3, (255, 190, 130))
    # The open book below.
    b = open_book(0.40, 0.27, Q.simple((58, 40, 32), 0.6, name="m_coverlow"), (150, 156, 172), 0.05, 9)
    b.matrix_world = Matrix.Translation(sees(470, 372, 0.92)) @ Matrix.Rotation(math.radians(16), 4, "Z") @ Matrix.Rotation(math.radians(20), 4, "X")
    # The portrait, carried off by its left side.
    w, h, rim = 0.40, 0.755, 0.024
    wood_ = Q.wood((176, 112, 66), "m_portraitrim", "z", None, 0.3, 0.45, 0.35, 2.4)
    M.framed(os.path.join(HERE, "paintings", "cabin_c.jpg"), w, h, (0, 0, 0), 0, 0, wood_, rim, 0.85)
    pic = [o for o in bpy.context.scene.objects if o.name.split(".")[0] in ("canvas", "frame")]
    for z0, z1, x0, x1 in ((-rim, h + rim, -w / 2 - rim, -w / 2 - rim + 0.012), (-rim, h + rim, w / 2 + rim - 0.012, w / 2 + rim), (-rim, -rim + 0.012, -w / 2 - rim, w / 2 + rim)):
        o = M.box(((x0 + x1) / 2, 0.012, (z0 + z1) / 2 + rim), (x1 - x0, 0.034, z1 - z0), wood_)
        pic.append(o)
    pic.append(M.box((0, 0.012, h / 2 + rim), (w, 0.004, h), Q.wood((44, 32, 26), "m_portraitback", "z", None, 0.3)))
    bpy.context.view_layer.update()
    rest = [(o, Matrix.Translation((w / 2 + rim, 0, 0)) @ o.matrix_world.copy()) for o in pic]      # its lower left corner at the origin
    arm = Arm("L", 118, 3.4)

    R.room_light((0.14, 0.13, 0.17), 0.10, 0.06)
    key = R.lamp(Vector((-0.42, -0.15, 0.42)), sees(330, 190, 0.8), 2.3, (0.06, 0.06), (255, 200, 146), 75)
    cold = R.lamp(Vector((1.5, 2.6, 1.0)), sees(420, 330, 1.2), 9.0, (0.6, 0.6), (150, 168, 220), 90)
    for o in (key, cold):
        o.visible_glossy = False
    CORNER_ = [(584, (229, 384, 0.90)), (588, (236, 340, 0.90)), (592, (265, 287, 0.90)), (596, (317, 273, 0.89)), (600, (387, 276, 0.87)), (604, (486, 293, 0.84))]
    HOLD = [(584, (257, 246)), (588, (262, 190)), (592, (292, 150)), (596, (345, 127)), (600, (420, 102)), (604, (512, 82))]

    def animate(f):
        t = f / RATE
        a = sees(*path(CORNER_, f))
        turn = path([(584, 17.0), (592, 13.0), (598, 9.0), (604, 4.0)], f)
        m = Matrix.Translation(a) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(8.5), 4, "Y") @ Matrix.Rotation(math.radians(-9), 4, "X")
        for o, r in rest:
            o.matrix_world = m @ r
        hx, hy = path(HOLD, f)
        up = m.to_3x3() @ Vector((0, 0, 1))
        # On the stave at the height the picture has it.
        lo, hi = 0.0, 0.80
        for _ in range(24):
            mid = (lo + hi) / 2
            q = M.ray  # noqa: F841
            pt = m @ Vector((0.0, -0.01, mid))
            row = 184 - T.FOCUS * pt.z / pt.y
            lo, hi = (mid, hi) if row > hy else (lo, mid)
        grip_ = m @ Vector((0.012, -0.018, lo))
        arm.to(grip_, (-1.0, 0.10, 0.02 + 0.10 * smooth((f - 590) / 14.0) * -1), (0.05, -1.0, 0.30), 0.36)
        del up, hx
        fl.to(spot + Vector((0.004, 0, 0.196 + 0.012)), t, 1.0, 0.16)
        key.data.energy = 2.3 * path([(584, 1.0), (590, 0.85), (597, 0.55), (600, 0.9), (604, 0.6)], f)
        return cam
    return animate


# --- cabin_day, 1136..1181 -----------------------------------------------------------------------------------------------

def shaft(outline, way, strength, name):
    """Light that stands in the dust before a window: its outline drawn out along way, thinner the further it goes."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    w = Vector(way)
    mid = sum((Vector(p) for p in outline), Vector()) / len(outline)
    off = n.node("VectorMath", n.where(), tuple(mid), operation="SUBTRACT").outputs[0]
    along = n.math("DIVIDE", n.node("VectorMath", off, tuple(w), operation="DOT_PRODUCT").outputs["Value"], w.dot(w))
    much = n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, along), 0.0), 1.9), n.span(n.noise(off, 1.7, 4, 0.6), 0.3, 0.7, 0.75, 1.2))
    glow = n.node("Emission", S.lin(150, 170, 206), n.math("MULTIPLY", much, strength))
    n.t.links.new(glow.outputs[0], n.node("OutputMaterial").inputs["Volume"])
    k = len(outline)
    v = [Vector(p) for p in outline] + [Vector(p) + w for p in outline]
    o = M.put(v, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], m, "shaft")
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def cabin_day():
    cam = T.camera()
    cam.data.clip_start = 0.03
    pitch = 1.5
    s, left, right, marks, lights = room(True)
    door(left, s)
    T.aim(cam, (0, 0, 1.0), 0.0, pitch)
    top = desk(s)
    bpy.context.scene.cycles.volume_step_rate = 4.0
    way = Vector((-1.75, -1.2, -1.35))
    for k, outline in enumerate(lights[:2]):
        shaft(outline, way * (1.0 if k == 0 else 1.15), 0.26, "m_shaft_%d" % k)
    for k, (wall, t, z) in enumerate(((left, 2.85, 1.20), (right, 2.83, 1.22))):
        sconce(wall, t, z, s, 40 + k)
    # The first painting is slashed: a strip of its canvas hangs over.
    q = left.m @ Matrix.Translation((-0.95, -0.12, 0))
    rag = M.put([(x, 0.012 * math.sin(9 * x + 7 * z), z) for z in np.linspace(1.86, 2.08, 6) for x in np.linspace(-0.02, 0.44, 9)], [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(5) for i in range(8)], Q.simple((20, 16, 15), 0.9, name="m_rag"), "rag", True)
    rag.matrix_world = q
    hole = M.put([(-0.33, 0.0, 2.30), (-0.05, 0.0, 2.31), (0.05, 0.0, 2.06), (-0.02, 0.0, 1.80), (-0.16, 0.0, 1.62), (-0.24, 0.0, 1.88)], [tuple(range(6))], Q.wood((104, 88, 72), "m_bareback", "z", None, 0.4), "hole")
    hole.matrix_world = left.m @ Matrix.Translation((-0.95, -0.036, 0))
    # A red curtain at the left edge, close to us.
    red = EPA.velvet("m_cabincurtain", (92, 14, 12), 0.5, 0.75)
    rows, cols, v, tone = 40, 60, [], []
    for a in range(rows + 1):
        py = -30 + 430 * a / rows
        edge = path([(-30, 6.0), (30, 26.0), (80, 52.0), (160, 82.0), (200, 80.0), (260, 56.0), (330, 14.0), (400, -14.0)], py)
        for b in range(cols + 1):
            q = b / cols
            fold = math.sin(26 * q + 0.012 * py + 0.6 * math.sin(0.01 * py))
            v.append(T.seen(cam, -90 + (edge + 90) * q, py, 1.55 + 0.035 * fold + 0.10 * q * q))
            tone.append(0.5 - 0.42 * fold)
    c_ = cols + 1
    M.put(v, [(a * c_ + b, a * c_ + b + 1, (a + 1) * c_ + b + 1, (a + 1) * c_ + b) for a in range(rows) for b in range(cols)], red, "curtain", True, {"tone": np.array(tone)})
    # On the desk: a book on end, a bowl on its side, papers.
    dark = Q.simple((40, 30, 24), 0.6, 0.3, "m_cover_dark", 0.3, 20)
    b = book((0.20, 0.30, 0.05), dark, (170, 150, 110), "tome")
    b.matrix_world = Matrix.Translation((-1.17, 4.12, top + 0.15)) @ Matrix.Rotation(math.radians(-32), 4, "Z") @ Matrix.Rotation(math.radians(68), 4, "Y") @ Matrix.Rotation(math.radians(6), 4, "X")
    bowl = M.turned([(0.0, 0.0), (0.05, 0.0), (0.10, 0.03), (0.13, 0.08), (0.122, 0.08), (0.09, 0.035), (0.0, 0.012)], Q.wood((150, 104, 74), "m_bowl", "x", None, 0.3, 0.5, 0.3, 4.0), 40, "bowl")
    bowl.matrix_world = Matrix.Translation((-0.96, 4.16, top + 0.125)) @ Matrix.Rotation(math.radians(200), 4, "X") @ Matrix.Rotation(math.radians(24), 4, "Y")
    sheet_ = Q.paper((206, 200, 188), "m_whitepaper", 0.6)
    for x, y, a in ((-1.42, 4.02, 20), (-1.52, 4.12, -8)):
        o = M.put([(i, j, 0.012 + 0.03 * i * i * 40 * (i > 0)) for j in (-0.10, 0.10) for i in np.linspace(-0.15, 0.15, 8)], [(k, k + 1, 9 + k, 8 + k) for k in range(7)], sheet_, "leaf", True)
        o.matrix_world = Matrix.Translation((x, y, top)) @ Matrix.Rotation(math.radians(a), 4, "Z")
    # On the floor: papers, white crumpled ones, a rug.
    rug = R.brocade("m_rug", (134, 118, 100), (44, 34, 40), 9.0)
    for link in list(rug.node_tree.nodes["Principled BSDF"].inputs["Metallic"].links):
        rug.node_tree.links.remove(link)
    rug.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.0
    rug.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    a, b, c, d = (T.ground(cam, *p, 0.012) for p in ((330, 372), (520, 372), (505, 332), (358, 332)))
    M.put([a, b, c, d], [(0, 1, 2, 3)], rug, "rug")
    rnd = random.Random(3)
    for px, py, r in ((271, 310, 0.055), (338, 293, 0.07), (430, 310, 0.05)):
        q = T.ground(cam, px, py, 0.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=q + Vector((0, 0, r * 0.7)))
        o = bpy.context.object
        for v in o.data.vertices:
            v.co *= rnd.uniform(0.78, 1.1)
        o.data.materials.append(sheet_)
    for px, py, w, h, a in ((452, 330, 0.34, 0.22, 14), (430, 312, 0.36, 0.16, -20), (470, 322, 0.2, 0.28, 50), (395, 318, 0.3, 0.2, 8)):
        o = M.box(T.ground(cam, px, py, 0.02), (w, h, 0.012), Q.wood((120, 96, 72), "m_splinter", "x", None, 0.4), math.radians(a))
    # Before us: the table with a book half open on its edge and the globe with a belaying pin driven into it.
    M.box((0.35, 0.80, 0.66), (1.9, 0.85, 0.04), Q.wood((52, 34, 30), "m_neartable", "x", None, 0.35, 0.4, 0.4, 1.0))
    cover = Q.simple((116, 22, 18), 0.5, 0.35, "m_redcover", 0.3, 20)
    page = S.Net("m_daypage", 0.85, 0.12)
    x, y, _ = page.node("SeparateXYZ", page.colour_of("on")).outputs[:3]
    row = page.math("ABSOLUTE", page.math("SUBTRACT", page.math("FRACT", page.math("MULTIPLY", y, 24.0)), 0.5))
    word = page.noise(page.node("CombineXYZ", page.math("MULTIPLY", x, 30.0), page.math("FLOOR", page.math("MULTIPLY", y, 24.0)), 1.0).outputs[0], 1.0, 2, 0.6)
    ink = page.math("MULTIPLY", page.math("MULTIPLY", page.span(row, 0.16, 0.24, 1.0, 0.0), page.span(word, 0.42, 0.48, 0.0, 0.6)), page.span(page.math("ABSOLUTE", page.math("SUBTRACT", x, 0.5)), 0.38, 0.40, 1.0, 0.0))
    page = page.done(page.mix(ink, S.lin(200, 192, 170), S.lin(60, 50, 44)))
    # It stands on its foot, a little open: the leaves look to the right, the boards are red at their edges.
    at = lambda *q: T.seen(cam, *q)  # noqa: E731
    quad = [at(334, 372, 0.98), at(396, 366, 1.05), at(383, 306, 1.10), at(351, 288, 1.02)]
    mid = sum(quad, Vector()) / 4
    away = Vector((0, 0.010, 0))
    M.put(quad, [(0, 1, 2, 3)], page, "page", points={"on": np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])})
    o = M.put([mid + (q - mid) * 1.12 + away for q in quad], [(0, 1, 2, 3)], cover, "board")
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    o = M.put([at(300, 374, 1.12), at(333, 374, 0.985), at(350, 284, 1.02), at(347, 290, 1.14)], [(0, 1, 2, 3)], dark, "board")
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    ball = T.seen(cam, 607, 296, 1.30)
    map_ball(ball, 0.195, (6, 26, -42), 1.0)
    pin = M.turned([(0.0, -0.10), (0.015, -0.10), (0.0155, 0.018), (0.021, 0.022), (0.021, 0.036), (0.0165, 0.040), (0.0175, 0.12), (0.0185, 0.17), (0.016, 0.178), (0.0, 0.18)], Q.wood((92, 72, 58), "m_pin", "z", None, 0.4, 0.45, 0.4, 5.0), 24, "pin")
    a, b = T.seen(cam, 512, 252, 1.16), T.seen(cam, 440, 196, 1.12)
    pin.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()

    R.room_light((0.42, 0.37, 0.38), 0.24, 0.10)
    for k, q in enumerate(marks):
        R.lamp(q + Vector((-0.12, -0.10, 0.05)), q + Vector((-2.0, -1.5, -1.2)), 26.0, (0.55, 0.95), (176, 194, 230))
    R.lamp(Vector((-0.9, 1.2, 2.2)), Vector((0.3, 6.5, 1.2)), 40.0, (1.2, 0.5), (232, 224, 226), 150)
    glow = R.lamp(right.at(2.83, 0.75, 1.5), right.at(2.83, 0.0, 1.75), 0.8, (0.12, 0.12), (255, 160, 86), 70)
    R.lamp(Vector((1.35, 0.25, 2.0)), ball + Vector((0.05, -0.1, 0.1)), 3.6, (0.3, 0.3), (226, 230, 244), 60)
    del glow

    def animate(f):
        T.aim(cam, (0, 0, 1.0), pan(f, 1136, 1181, 0.0, 5.0), pitch)
        return cam
    return animate
