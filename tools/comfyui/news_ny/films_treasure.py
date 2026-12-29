"""ESCRB01, the treasure found: a sunken chest of gold on a beach and the one who still watches over it.

Where the chest, the watcher and the camera are was worked out from the chest's corners in six of the original's frames
(960 x 576, a lens of 560 pixels). So everything here is given in the chest's own space: its front's lower left corner is
0, x along its front, y to its back, z up its side, its length 1. The chest stands tilted in the sand; UP is the way up of
the world in that space, the middle of what the sea's horizon says in the six. The original's sea stays level whatever the
camera does, a picture behind it all; so ours is a card before the camera.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from film_kit import B, M, O, S, TAU, path  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402

LENS = 560
# Frame: place, bearing, how far up it looks, roll (degrees).
WAY = [(0, (-0.550, -0.624, 1.464, -61.5, -38.8, 4.8)), (15, (-0.485, -0.664, 1.411, -53.6, -37.6, 5.1)), (30, (-0.437, -0.730, 1.370, -45.9, -35.8, 5.1)),
       (45, (-0.351, -0.811, 1.292, -37.5, -32.3, 4.3)), (60, (-0.260, -0.889, 1.266, -29.6, -30.0, 3.4)), (75, (-0.111, -0.954, 1.216, -21.3, -27.1, 2.5))]
UP = Vector((0.2374, 0.3614, 0.9017)).normalized()
DEEP, HIGH = 0.471, 0.561
HINGE, LIP = Vector((0, DEEP, HIGH)), Vector((0, DEEP + 0.254, HIGH + 0.481))


def _world():
    e1 = (Vector((1, 0, 0)) - UP * UP.x).normalized()
    return Matrix((e1, UP.cross(e1), UP)).to_4x4()


WORLD = _world()


def seat(f):
    """The camera's place in the world at frame f."""
    x, y, z, turn, up, roll = path(WAY, f)
    return WORLD @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(90 + up), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Z")


def ray(f, px, py):
    m = seat(f)
    return m.translation, (m.to_3x3() @ Vector(((px - 480) / LENS, (288 - py) / LENS, -1))).normalized()


class Dune:
    """The sand: a smooth hill through places given in the chest's space, falling to the shore round about."""

    def __init__(self):
        near = [(-0.283, 0.268, 0.07), (0, 0, 0.02), (1, 0, 0.0), (0.02, -0.19, 0.18), (0.29, -0.21, 0.3), (0.62, -0.2, 0.355), (0.2, -0.46, 0.4), (0.24, -0.68, 0.46), (0.6, -0.66, 0.44), (0.62, -1.02, 0.54), (0, 0.47, 0.05)]
        pts = [WORLD @ Vector(p) for p in near]
        for r, z, n in ((2.6, 0.27, 10), (5.0, 0.1, 12), (9.0, -0.3, 14)):
            for k in range(n):
                a = TAU * k / n
                # Lower on the far right, where it falls away in the shade.
                pts.append(Vector((0.4 + r * math.cos(a), r * math.sin(a), z - 0.45 * max(0.0, math.cos(a + 0.2)) * min(1.0, 3.2 / r))))
        # A thin plate bent through them.
        P = self.P = np.array([p[:2] for p in pts])
        n = len(P)
        A = np.zeros((n + 3, n + 3))
        A[:n, :n] = self._bend(P, P) + 1e-4 * np.eye(n)
        A[:n, n:] = np.hstack([np.ones((n, 1)), P])
        A[n:, :n] = A[:n, n:].T
        self.w = np.linalg.solve(A, np.array([p[2] for p in pts] + [0, 0, 0]))

    @staticmethod
    def _bend(a, b):
        r2 = ((a[:, None] - b[None]) ** 2).sum(-1)
        return 0.5 * r2 * np.log(np.maximum(r2, 1e-12))

    def high(self, X, Y):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        q = np.stack([X.ravel(), Y.ravel()], -1)
        z = (self._bend(q, self.P) @ self.w[:-3] + self.w[-3] + q @ self.w[-2:]).reshape(X.shape)
        return z + 0.012 * M.rumple(X, Y, 0.35, 5) + 0.05 * M.rumple(X, Y, 1.6, 6) * np.clip(np.hypot(X, Y) - 1.0, 0, 1)

    def seen(self, f, px, py):
        """Where on the sand the original's pixel lies."""
        o, d = ray(f, px, py)
        t = np.linspace(0.2, 9, 1500)
        P = np.array(o)[None] + t[:, None] * np.array(d)[None]
        under = P[:, 2] < self.high(P[:, 0], P[:, 1])
        k = int(np.argmax(under)) if under.any() else -1
        return Vector(P[k])


def sand():
    n = S.Net("m_dune", 0.95, 0.05)
    pos = n.node("TexCoord").outputs["Object"]
    big, mid, fine = n.noise(pos, 0.9, 4, 0.6), n.noise(pos, 5.0, 5, 0.65, (1.0, 2.2, 1.0)), n.noise(pos, 90.0, 3, 0.7)
    c = n.mix(n.span(big, 0.35, 0.65, 0.0, 1.0), S.lin(148, 114, 88), S.lin(180, 144, 112))
    c = n.times(n.times(c, n.span(mid, 0.3, 0.7, 0.78, 1.14)), n.span(fine, 0.3, 0.7, 0.8, 1.16))
    n.bump(n.math("ADD", n.math("MULTIPLY", mid, 2.2), n.math("MULTIPLY", fine, 0.35)), 0.6, 0.02)
    return n.done(c)


def bony():
    n = S.Net("m_bone", 0.62, 0.3)
    pos = n.node("TexCoord").outputs["Object"]
    big, fine = n.noise(pos, 9.0, 5, 0.65), n.noise(pos, 60.0, 4, 0.7)
    c = n.mix(n.span(big, 0.4, 0.66, 0.0, 0.8), S.lin(216, 210, 172), S.lin(146, 134, 96))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.8, 1.1))
    n.bump(n.math("ADD", big, n.math("MULTIPLY", fine, 0.4)), 0.35, 0.006)
    return n.done(c)


def chest():
    """The chest and its thrown-back lid, dark boards in darker irons."""
    side = Q.wood((74, 74, 88), "m_coffer", "y", (0.14, "z"), 0.5, wear=0.6)
    inner = Q.wood((66, 68, 84), "m_coffer_in", "x", (0.13, "z"), 0.4, wear=0.7)
    front = Q.wood((22, 19, 20), "m_coffer_front", "x", (0.14, "z"), 0.5, wear=0.6)
    edge, cap = Q.wood((66, 64, 56), "m_coffer_edge", "x", vary=0.5, wear=0.6), Q.wood((150, 116, 72), "m_coffer_cap", "z", (0.12, "y"), 0.4)
    brass = Q.metal((190, 164, 100), 0.4, "m_coffer_stud", 0.3)
    t, foot = 0.035, -0.25
    out = []
    for x0, x1, y0, y1, m in ((0, 1, 0.012, t, front), (0, 1, DEEP - t, DEEP, side), (0, t, 0, DEEP, side), (1 - t, 1, 0, DEEP, side)):
        out.append(M.box(((x0 + x1) / 2, (y0 + y1) / 2, (foot + HIGH) / 2), (x1 - x0, y1 - y0, HIGH - foot), m))
    w = 0.05
    for a, b in (((0, 0, HIGH), (1, 0, HIGH)), ((0, DEEP, HIGH), (1, DEEP, HIGH)), ((0, 0, HIGH), (0, DEEP, HIGH)), ((1, 0, HIGH), (1, DEEP, HIGH)), ((0, 0, foot), (0, 0, HIGH)), ((1, 0, foot), (1, 0, HIGH)), ((0, DEEP, foot), (0, DEEP, HIGH)), ((1, DEEP, foot), (1, DEEP, HIGH)),
                 ((0, 0.004, 0.02), (1, 0.004, 0.02)), ((0.0, 0, 0.02), (0.0, DEEP, 0.02))):
        out.append(M.bar(a, b, w, edge))
    frame = Q.wood((70, 74, 78), "m_coffer_frame", "z", vary=0.5, wear=0.6)
    for x in (0.065, 0.935):
        out.append(M.soft(M.box((x, -0.004, (foot + HIGH) / 2), (0.11, 0.03, HIGH - foot - 0.01), frame), 0.006))
    out.append(M.soft(M.box((0.5, -0.003, HIGH - 0.05), (0.98, 0.028, 0.07), edge), 0.006))
    # The lid: half a barrel from the hinge to its lip, open to us.
    chord = LIP - HINGE
    back = Vector((0, chord.z, -chord.y)).normalized()
    arc = [HINGE + chord * (0.5 - 0.5 * math.cos(math.pi * k / 20)) + back * (0.21 * math.sin(math.pi * k / 20) ** 0.8) for k in range(21)]
    shell = M.put([p + Vector((x, 0, 0)) for x in (0.0, 1.0) for p in arc], [(k, k + 1, 22 + k, 21 + k) for k in range(20)], inner, "lid", True)
    shell.modifiers.new("thick", "SOLIDIFY").thickness = -0.03
    out.append(shell)
    for x, m in ((-0.004, cap), (0.028, inner), (0.972, inner), (1.004, cap)):
        out.append(M.put([p + Vector((x, 0, 0)) for p in arc], [tuple(range(21))], m, "lid's end"))
    for a, b in ((HINGE, LIP), (HINGE + Vector((1, 0, 0)), LIP + Vector((1, 0, 0))), (LIP, LIP + Vector((1, 0, 0))), (HINGE + Vector((0, 0.03, 0.03)), HINGE + Vector((1, 0.03, 0.03)))):
        out.append(M.bar(a, b, 0.042, edge))
    p = V.Parts()
    for k in range(7):
        for x in (0.0, 1.0):
            q = Vector((x, -0.026, 0.05 + 0.075 * k))
            p.tube("stud", [q, q + Vector((0, -0.004, 0)), q + Vector((0, -0.01, 0))], [0.011, 0.009, 0.002], 9)
    out += p.done({"stud": brass}, Matrix.Identity(4), {})
    return out


def beads(points, r, name):
    """A string of pearls along the closed line, every fourth of them violet."""
    pts = [Vector(p) for p in points]
    long = np.cumsum([0] + [(b - a).length for a, b in zip(pts, pts[1:] + pts[:1])])
    n = int(long[-1] / (2.15 * r))
    ball = [(math.sin(math.pi * j / 6) * math.cos(TAU * i / 9), math.sin(math.pi * j / 6) * math.sin(TAU * i / 9), math.cos(math.pi * j / 6)) for j in range(7) for i in range(9)]
    faces = [(j * 9 + i, (j + 1) * 9 + i, (j + 1) * 9 + (i + 1) % 9, j * 9 + (i + 1) % 9) for j in range(6) for i in range(9)]
    kinds = ((Q.simple((226, 224, 238), 0.25, 0.6, "m_pearl", 0.06), lambda k: k % 4), (Q.simple((112, 96, 214), 0.2, 0.6, "m_violet", 0.1, glow=0.12), lambda k: not k % 4))
    for m, mine in kinds:
        verts, fs = [], []
        for k in range(n):
            if not mine(k):
                continue
            at = long[-1] * k / n
            i = min(len(pts) - 1, int(np.searchsorted(long, at, "right")) - 1)
            c = pts[i].lerp(pts[(i + 1) % len(pts)], (at - long[i]) / max(1e-9, long[i + 1] - long[i]))
            fs += [tuple(len(verts) + v for v in f) for f in faces]
            verts += [c + Vector(b) * r * (1.12 if m.name == "m_violet" else 1.0) for b in ball]
        yield M.put(verts, fs, m, name, True)


def ring(points, n=60):
    """A closed smooth line through the points."""
    k = len(points)
    keys = [(i, points[i % k]) for i in range(-2, k + 3)]
    return [Vector(path([(a + 2, b) for a, b in keys], 2 + k * i / n)) for i in range(n)]


def far_sea():
    """The bay on its card, 60 units off: lit by itself, paler to its horizon, combed by long low swells."""
    n = S.Net("m_bay", 1.0, 0.0)
    x, y, _ = n.node("SeparateXYZ", n.node("TexCoord").outputs["Object"]).outputs[:3]
    down = n.math("MAXIMUM", n.math("MULTIPLY", y, -1.0), 0.02)
    # As a plane is seen: the rows crowd together to the horizon.
    far = n.math("DIVIDE", 26.0, n.math("ADD", down, 0.35))
    v = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", n.math("MULTIPLY", x, far), 0.016), far, 3.0).outputs[0], 1.0, 5, 0.62)
    c = n.mix(n.span(down, 0.0, 9.0, 0.0, 1.0), S.lin(112, 124, 150), S.lin(58, 66, 88))
    c = n.times(c, n.span(v, 0.3, 0.7, 0.78, 1.2))
    n.put(n.b.inputs["Emission Color"], c)
    n.b.inputs["Emission Strength"].default_value = 1.0
    return n.done((0.0, 0.0, 0.0))


def spark():
    """A glint: a four-pointed star that only adds light; the object's own colour is its strength."""
    m = bpy.data.materials.new("m_spark")
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    x, y, _ = n.node("SeparateXYZ", n.node("TexCoord").outputs["Object"]).outputs[:3]
    r2 = n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y))
    fade = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, n.math("SQRT", r2)), 0.0), 2.0)
    star = n.math("DIVIDE", 0.0016, n.math("ADD", n.math("MULTIPLY", n.math("ABSOLUTE", x), n.math("ABSOLUTE", y)), 0.0012))
    core = n.math("EXPONENT", n.math("MULTIPLY", r2, -45.0))
    glow = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", r2, -7.0)), 0.16)
    much = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.math("ADD", star, glow), fade), core), n.node("SeparateXYZ", n.node("ObjectInfo").outputs["Color"]).outputs[0])
    light = n.node("Emission", (*S.lin(255, 246, 190), 1), n.math("MULTIPLY", much, 1.3))
    both = n.node("AddShader", n.node("BsdfTransparent").outputs[0], light.outputs[0])
    n.t.links.new(both.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


def escrb01():
    cam = M.view((0, 0, 1), 36 * LENS / 960, 0.4)
    first = seat(0)
    cam.rotation_euler = (first.to_euler("ZXY").x, 0, 0)
    O.drawn(cam, ((150, 158, 176), (126, 136, 160)), (166, 172, 182), low=(120, 122, 130), high=(108, 122, 156), light=0.36, lean=-0.25, haze=(150, 160, 180), haze_most=0.6, haze_height=0.1, seed=3.0, reach=(0.4, 0.62), fine=5.0, grain=0.2)
    bearing = math.degrees(math.atan2(*(WORLD.to_3x3() @ Vector((-0.75, -0.62, 0)))[:2]))
    M.sun(bearing, 44, 4.6, (255, 244, 222), 1.2)
    rnd = random.Random(101)
    dune = Dune()
    M.terrain(-3, 4, -3, 4, 0.025, dune.high, sand())
    M.terrain(-14, 14, -14, 14, 0.2, lambda X, Y: dune.high(X, Y) - 0.06 * ((np.abs(X - 0.5) < 3.2) & (np.abs(Y - 0.5) < 3.2)), sand())
    bay = M.put([(-90, -60, 0), (90, -60, 0), (90, 0, 0), (-90, 0, 0)], [(0, 1, 2, 3)], far_sea())
    bay.visible_shadow = bay.visible_diffuse = bay.visible_glossy = False
    own = chest()

    # The gold in it, up to its rim.
    gold = M.turned([(0.0, 0.1), (0.8, 0.1), (0.86, 0.14), (0.97, 0.14), (1.0, 0.1), (1.0, -0.1), (0.97, -0.14), (0.0, -0.14)], M.coin_metal("m_ducat", (226, 206, 138), (112, 88, 44)), 22, "ducat", False)
    a = gold.data.attributes.new("on", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.array([(v.co.x, v.co.y, 0) for v in gold.data.vertices], np.float32).ravel())
    gold.location = (0, 0, -50)
    heap = lambda x, y: HIGH - 0.045 + 0.035 * math.sin(math.pi * x) * math.sin(math.pi * y / DEEP)  # noqa: E731
    own.append(M.box((0.5, DEEP / 2, HIGH - 0.075), (0.94, DEEP - 0.06, 0.02), Q.simple((60, 46, 22), 0.9, name="m_coin_dark")))
    for k in range(620):
        x, y = rnd.uniform(0.045, 0.955), rnd.uniform(0.045, DEEP - 0.045)
        own.append(M.drop(gold, (x, y, heap(x, y) - 0.02 + 0.03 * rnd.random()), rnd.uniform(0.022, 0.028), rnd, 26))
    # The rolled chart behind it and the two strings of pearls, one over the roll, one on the coins.
    p = V.Parts()
    p.tube("chart", [(0.03, DEEP + 0.05, HIGH + 0.055), (0.76, DEEP + 0.05, HIGH + 0.055)], 0.036, 20)
    p.tube("chart", [(0.028, DEEP + 0.05, HIGH + 0.055), (0.03, DEEP + 0.05, HIGH + 0.055)], [0.018, 0.036], 20)
    own += p.done({"chart": Q.paper((178, 166, 130), "m_rolled", 0.8)}, Matrix.Identity(4), {})
    high = lambda q: tuple(Vector((0.56, 0.42, 0.665)) + (Vector(q) - Vector((0.56, 0.42, 0.665))) * 1.35 + Vector((0, 0.01, 0.02)))  # noqa: E731
    hung = [high(q) for q in ((0.565, 0.50, 0.725), (0.65, 0.475, 0.70), (0.665, 0.42, 0.655), (0.60, 0.37, 0.612), (0.53, 0.35, 0.597), (0.465, 0.38, 0.62), (0.455, 0.44, 0.67), (0.49, 0.485, 0.71))]
    own += beads(ring(hung), 0.0085, "pearls")
    laid = [Vector(p) for p in ((0.24, 0.25, 0), (0.28, 0.15, 0), (0.42, 0.12, 0), (0.58, 0.17, 0), (0.66, 0.26, 0), (0.62, 0.34, 0), (0.50, 0.35, 0), (0.45, 0.29, 0), (0.36, 0.31, 0))]
    own += beads(ring([(q.x, q.y, heap(q.x, q.y) + 0.026) for q in laid]), 0.0085, "pearls")
    bpy.context.view_layer.update()
    for o in own:
        o.matrix_world = WORLD @ o.matrix_world

    # The coins that lie about in the sand: a ring of them by the chest, a heap before the skull.
    def strewn(f, spots, count, high=0.0):
        for k in range(count):
            px, py, wide, tall = rnd.choice(spots)
            q = dune.seen(f, px + wide * rnd.gauss(0, 0.5), py + tall * rnd.gauss(0, 0.5))
            o = M.drop(gold, q + Vector((0, 0, -0.004 + high * rnd.random())), rnd.uniform(0.024, 0.029), rnd, 24)
            del o
    strewn(0, [(110, 480, 70, 26), (60, 520, 60, 40), (110, 560, 90, 26), (175, 470, 60, 30), (240, 510, 34, 44), (190, 550, 60, 30)], 420, 0.03)
    strewn(0, [(620, 510, 90, 26), (700, 530, 90, 40), (600, 560, 110, 30), (480, 575, 90, 14), (760, 540, 60, 40)], 460, 0.05)

    # The watcher, sitting before the chest, chin in hand, the legs stretched out.
    bone = bony()
    c, head = B.Clay(0.007), B.Clay(0.005)
    B.skeleton(c, (0.67, -0.255, 0.385), 16, Matrix.Rotation(math.radians(-42), 3, "Z") @ Matrix.Rotation(math.radians(10), 3, "X") @ Matrix.Rotation(math.radians(-9), 3, "Y"),
               ((0.515, -0.55, 0.70), (0.60, -0.47, 0.905), (-0.12, 0.08, 1.0)), ((0.865, -0.47, 0.60), (0.80, -0.68, 0.655), (-0.1, -0.9, -0.3)),
               [((0.56, -0.64, 0.625), (0.60, -1.02, 0.65), (0.1, -0.45, 0.88)), ((0.77, -0.64, 0.58), (0.82, -1.02, 0.62), (0.2, -0.45, 0.88))], head)
    for q, fine in ((c, 0.0032), (head, 0.0022)):
        points, tris, quads, _, _ = q.skin(fine)
        B.solid("watcher", points, tris, quads, bone, {}).matrix_world = WORLD
    # The skull and the bones of another, on a black rag.
    rag = Q.simple((34, 30, 32), 0.95, 0.05, "m_rag", 0.6, 16.0, 0.9)

    def cloth(f, line, lift):
        q = [dune.seen(f, *v) for v in line]
        middle = sum(q, Vector()) / len(q)
        edge = [middle.lerp(v, 1 + 0.16 * rnd.uniform(-1, 1) * (i % 2)) for i, v in enumerate(ring([tuple(v) for v in q], 72))]
        rows = [[middle.lerp(v, k / 8) for v in edge] for k in range(9)]
        verts = []
        for k, row in enumerate(rows):
            for v in row:
                folds = float(M.rumple(np.array([[v.x * 1.0]]), np.array([[v.y * 1.0]]), 0.07, 7)[0, 0])
                verts.append((v.x, v.y, float(dune.high(v.x, v.y)) + 0.006 + lift * (1 - (k / 8) ** 2) * (0.6 + 1.6 * folds) + 0.02 * folds * (1 - 0.7 * k / 8)))
        M.put(verts, [(k * 72 + i, k * 72 + (i + 1) % 72, (k + 1) * 72 + (i + 1) % 72, (k + 1) * 72 + i) for k in range(8) for i in range(72)], rag, "rag", True)
    cloth(0, [(690, 345), (760, 375), (828, 415), (838, 500), (800, 560), (740, 520), (700, 470), (660, 380)], 0.03)
    cloth(0, [(545, 366), (583, 368), (590, 420), (598, 468), (560, 486), (514, 472), (528, 420)], 0.012)
    c = B.Clay(0.005)
    q = dune.seen(0, 692, 452)
    to = first.translation - q
    B.skull(c, q + Vector((0, 0, 0.055)), Matrix.Rotation(math.atan2(to.x, -to.y) - 0.12, 3, "Z") @ Matrix.Rotation(math.radians(-14), 3, "X") @ Matrix.Rotation(math.radians(9), 3, "Y"), 0.95)
    lie = lambda px, py, z=0.012: dune.seen(0, px, py) + Vector((0, 0, z))  # noqa: E731
    for a, b, r in (((640, 487), (712, 492), 0.0085), ((742, 478), (806, 452), 0.009), ((540, 494), (588, 478), 0.0085), ((640, 470), (668, 480), 0.007)):
        B.bone(c, lie(*a), lie(*b), r)
    c.line([lie(543, 384, 0.02), lie(556, 402, 0.045), lie(576, 428, 0.045), lie(594, 450, 0.015)], [0.007, 0.0115, 0.0115, 0.007], "bone")
    points, tris, quads, _, _ = c.skin(0.0024)
    B.solid("other", points, tris, quads, bone, {})
    # A silver cup by the chest's corner and a small shell.
    cup = M.turned([(0.0, 0.0), (0.024, 0.0), (0.022, 0.006), (0.007, 0.012), (0.006, 0.034), (0.02, 0.044), (0.028, 0.062), (0.03, 0.09), (0.028, 0.09), (0.024, 0.062), (0.0, 0.05)], Q.metal((206, 204, 196), 0.3, "m_cup", 0.3), 28, "cup")
    cup.matrix_world = Matrix.Translation(lie(408, 492, 0.026)) @ Vector((0.75, -0.1, 0.18)).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Scale(1.35, 4)
    shell = M.turned([(0.0, 0.0), (0.014, 0.004), (0.02, 0.016), (0.012, 0.03), (0.007, 0.036), (0.0, 0.05)], bone, 16, "shell")
    shell.matrix_world = Matrix.Translation(lie(487, 398, 0.012)) @ Vector((0.6, 0.5, 0.35)).to_track_quat("Z", "Y").to_matrix().to_4x4()
    # What is left of a ship, down the shore on the right.
    p = V.Parts()
    spot = lambda px, py, d: (lambda o, w: o + w * d)(*ray(0, px, py))  # noqa: E731
    for a, b, r in (((846, 366, 3.3), (962, 196, 3.0), 0.045), ((902, 372, 3.8), (1010, 236, 3.6), 0.05), ((866, 330, 3.4), (1040, 322, 3.2), 0.04)):
        a, b = spot(*a), spot(*b)
        p.tube("rib", [a, a.lerp(b, 0.5) + Vector((0, 0, 0.04)), b], [r, r * 0.95, r * 0.7], 8)
    p.done({"rib": Q.wood((66, 60, 58), "m_wreck", "z", vary=0.5)}, Matrix.Identity(4), {})

    # Glints that run over the gold as we go round it: where and when the original has them.
    star = spark()
    glints = []
    for x, y, when, long, big in ((0.171, 0.066, 0, 9, 0.2), (0.649, 0.167, 2, 10, 0.17), (0.349, 0.164, 15, 9, 0.15), (0.133, 0.117, 30, 13, 0.24), (0.16, 0.09, 50, 11, 0.19), (0.636, 0.053, 74, 10, 0.2)):
        o = M.put([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], star, "glint")
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        glints.append((o, WORLD @ Vector((x, y, HIGH + 0.03)), when, long, big))

    def animate(f, t):
        cam.matrix_world = seat(f)
        # The horizon as high in the picture as the original's.
        bay.matrix_world = cam.matrix_world @ Matrix.Translation((0, (288 - path([(0, 196), (30, 196), (45, 215), (60, 232), (75, 240)], f)) / LENS * 60, -60))
        for o, at, when, long, big in glints:
            much = math.exp(-((f - when) / long) ** 2 * 1.4)
            near = (cam.matrix_world.translation - at).normalized() * 0.12
            o.matrix_world = Matrix.Translation(at + near) @ cam.matrix_world.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(32 + 0.5 * f), 4, "Z") @ Matrix.Scale(big * (0.5 + 0.5 * much), 4)
            o.color = (much, much, much, 1)
            o.hide_render = much < 0.02
    return animate


FILMS = {"escrb01": (76, 10, escrb01)}
