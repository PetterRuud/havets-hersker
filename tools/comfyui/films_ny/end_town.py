"""The town of the end film (end_shore.py): the five houses round its square, each a function that builds one along a
rank_sets.Front, and what the shots by the water share: the sky that stands still while the camera turns, the guards, the paving.
A unit is a metre and a guard 1.8 of them, hat and all; the houses' heights are measured in the original's square (frames 223
to 313, notes/ghidra/films.md).
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import town_surfaces as S

ID = Matrix.Identity(4)
FOCUS = 35 / 36 * 640


# --- The view ----------------------------------------------------------------------------------------------

def camera():
    cam = M.view((0, 0, 1), 35, 0.5)
    return cam


def aim(cam, at, yaw=0.0, pitch=0.0):
    """Looks along +y, yaw degrees to the right of it and pitch up."""
    cam.location = at
    cam.rotation_euler = (math.pi / 2 + math.radians(pitch), 0, -math.radians(yaw))
    bpy.context.view_layer.update()


def seen(cam, px, py, d):
    """The point d metres off (along the way one looks) under a point of the 640 x 368 picture."""
    v = M.ray(cam, px / M.W, py / M.H)
    ahead = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    return Vector(cam.location) + v * (d / v.dot(ahead))


def ground(cam, px, py, z=0.0):
    return M.spot(cam, px / M.W, py / M.H, z)


def sky(scale=0.9, shift=0.0, up=0.0, tone=(1, 1, 1), haze=(178, 204, 240), haze_height=0.10, haze_most=0.85, light=1.0, low=(150, 196, 232), high=(34, 92, 172)):
    """The missions' sky of cumulus (open_sea.sky), hung round the world and not on the picture, so that it stays where it is while
    the camera turns; it is laid out for one that looks along +y."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    sc.world = w
    n = S.Net.__new__(S.Net)
    n.m, n.t = w, w.node_tree
    img = bpy.data.images.load(M.SKY)
    iw, ih = img.size
    x, y, z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Generated"]).outputs[:3]
    ahead = n.math("MAXIMUM", y, 0.05)
    a = n.math("MULTIPLY", n.math("DIVIDE", x, ahead), FOCUS / 640)
    h = n.math("MULTIPLY", n.math("DIVIDE", z, ahead), FOCUS / 368)
    u = n.math("ADD", n.math("MULTIPLY", a, scale), 0.5 + shift)
    v = n.math("ADD", n.math("MULTIPLY", n.math("ADD", h, up), scale * 368 / 640 * iw / ih), M.SKY_HORIZON)
    t = n.node("TexImage", n.node("CombineXYZ", u, v, 0.0).outputs[0])
    t.image, t.extension, t.interpolation = img, "MIRROR", "Cubic"
    c = n.node("VectorMath", t.outputs[0], tone, operation="MULTIPLY").outputs[0]
    mist = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("MAXIMUM", h, 0.0), -1.0 / haze_height)), haze_most)
    shown = n.node("Background", n.mix(mist, c, S.lin(*haze)), 1.0)
    ramp = n.mix(n.span(z, 0.0, 0.6, 0.0, 1.0), S.lin(*low), S.lin(*high))
    mirrored = n.node("Background", ramp, light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], mirrored.outputs[0], shown.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])


# --- What the houses are made of ---------------------------------------------------------------------------

def bricks(name, colour, size=(0.42, 0.15), worn=0.5):
    return R.masonry(name, colour, size, worn)


def lancet(w, h, spring, n=9):
    """A pointed arch's outline from its left foot round to its right, w wide and h high, the arch from `spring` up."""
    rise = h - spring
    r = (rise * rise + w * w / 4) / w                                          # two circles that meet in the point
    q = math.acos(max(-1.0, min(1.0, 1 - w / (2 * r))))
    left = [(-w / 2 + r - r * math.cos(q * k / n), spring + r * math.sin(q * k / n)) for k in range(n + 1)]
    return [(-w / 2, 0.0)] + left + [(-x, z) for x, z in left[::-1][1:]] + [(w / 2, 0.0)]


def round_arch(w, h, n=12):
    r = w / 2
    return [(-r, 0.0)] + [(-r * math.cos(math.pi * k / n), h - r + r * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(r, 0.0)]


def pane(points, material, y=0.0):
    return M.put([(x, y, z) for x, z in points], [tuple(range(len(points)))[::-1]], material, "pane")


def line(t, key, points, r, y=0.0, x=0.0, z=0.0, sides=6):
    t.tube(key, [(px + x, y, pz + z) for px, pz in points], r, sides)


def twin_window(w, h, stone, dark, hood=None):
    """Two lancets under one pointed arch, a ring over them: the Gothic palace's and the tower house's."""
    parts = [pane(lancet(w, h, h * 0.6), dark, 0.0)]
    t = V.Parts()
    line(t, "s", lancet(w, h, h * 0.6), 0.055 * w, -0.03)
    for s in (-1, 1):
        line(t, "s", lancet(w * 0.44, h * 0.72, h * 0.52), 0.035 * w, -0.02, s * w * 0.235)
    t.tube("s", [(0.11 * w * math.cos(q), -0.02, h * 0.79 + 0.11 * w * math.sin(q)) for q in np.linspace(0, math.tau, 13)], 0.03 * w, 6)
    t.box("s", (0, -0.05, -0.04 * h), (w * 1.24, 0.2, 0.07 * h))
    if hood:
        line(t, "s", [(x * 1.22, z) for x, z in lancet(w, h * 1.1, h * 0.6)[1:-1]], 0.045 * w, -0.05)
    parts += t.done({"s": stone}, ID, {})
    return R.hidden(M.joined(parts, "twin"))


def round_window(w, h, stone, frame, dark):
    """The ochre house's: two round-headed lights under a round arch of white stone."""
    parts = [pane(round_arch(w, h), dark)]
    t = V.Parts()
    line(t, "s", round_arch(w * 1.08, h * 1.03), 0.075 * w, -0.03)
    for s in (-1, 1):
        line(t, "s", round_arch(w * 0.42, h * 0.72), 0.035 * w, -0.02, s * w * 0.23)
    t.tube("s", [(0.1 * w * math.cos(q), -0.02, h * 0.83 + 0.1 * w * math.sin(q)) for q in np.linspace(0, math.tau, 13)], 0.03 * w, 6)
    t.box("s", (0, -0.06, -0.03 * h), (w * 1.35, 0.24, 0.06 * h))
    t.box("f", (0, -0.01, h * 0.36), (0.95 * w, 0.05, 0.03 * h))
    parts += t.done({"s": stone, "f": frame}, ID, {})
    return R.hidden(M.joined(parts, "round"))


def square_window(w, h, stone, frame, dark, cols=2, rows=3, hood=0.0, rim=0.1):
    """A window with bars in a stone frame; hood is how far a cornice on brackets stands out over it."""
    parts = [M.box((0, 0.0, h / 2), (w, 0.02, h), dark)]
    t = V.Parts()
    for s in (-1, 1):
        t.box("s", (s * (w / 2 + rim / 2), -0.04, h / 2), (rim, 0.14, h + 2 * rim))
    for z in (-rim / 2, h + rim / 2):
        t.box("s", (0, -0.05, z), (w + 2 * rim, 0.17, rim))
    for k in range(1, cols):
        t.box("f", (-w / 2 + w * k / cols, -0.02, h / 2), (0.05, 0.04, h))
    for k in range(1, rows):
        t.box("f", (0, -0.02, h * k / rows), (w, 0.04, 0.045))
    if hood:
        t.box("s", (0, -hood / 2, h + rim * 2.1), (w + 4.4 * rim, hood + 0.1, rim))
        t.box("s", (0, -hood / 2 - 0.04, h + rim * 2.9), (w + 5.6 * rim, hood + 0.22, rim * 0.6))
        t.box("s", (0, -hood / 2, -rim * 1.3), (w + 4.4 * rim, hood + 0.1, rim * 0.8))
        for s in (-1, 1):
            t.box("s", (s * (w / 2 + rim * 0.6), -hood * 0.36, -rim * 2.6), (rim * 0.9, hood * 0.72, rim * 2.2))
            t.box("s", (s * (w / 2 + rim * 1.2), -hood * 0.36, h + rim * 0.9), (rim * 0.9, hood * 0.72, rim * 2.0))
    parts += t.done({"s": stone, "f": frame}, ID, {})
    return R.hidden(M.joined(parts, "window"))


def spread(f, thing, long, count, z, o=0.02, margin=None):
    margin = long / count / 2 if margin is None else margin
    for k in range(count):
        f.put(thing, margin + (long - 2 * margin) * (k / max(1, count - 1)), z, o)


def ledge(f, long, z, h, out, material, s0=0.0):
    return f.box(s0 + long / 2, z, long + 2 * out, h, out, 0.6 + out, material)


def body(f, s0, s1, top, deep, material):
    """The house's other walls, plain, so that it throws its shadow and shows its side."""
    for a, b in ((f.at(s0, -deep), f.at(s0, 0)), (f.at(s1, 0), f.at(s1, -deep)), (f.at(s1, -deep), f.at(s0, -deep))):
        M.straight_wall((a.x, a.y), (b.x, b.y), -0.3, [(0, top), (1, top)], material, 0.3)


def hip(f, s0, s1, eave, ridge, deep, material, out=0.35, inset=None, gable=False):
    """A roof over the house: four slopes to a ridge along it, or with gables at its ends."""
    inset = 0.0 if gable else (deep / 2 if inset is None else inset)
    a, b, c, d = f.at(s0 - out, out, eave), f.at(s1 + out, out, eave), f.at(s1 + out, -deep - out, eave), f.at(s0 - out, -deep - out, eave)
    p, q = f.at(s0 - (out if gable else 0) + inset, -deep / 2, ridge), f.at(s1 + (out if gable else 0) - inset, -deep / 2, ridge)
    for face in ((a, b, q, p), (c, d, p, q), (b, c, q), (d, a, p)):
        R.sheet(face, material, "roof")


# --- The houses --------------------------------------------------------------------------------------------

def pale_palace(f, long, bays=4, door=2):
    """The pale rose palace: tall windows on brackets between pilasters, a balustrade, an attic, a flat gabled roof with a cupola."""
    wall, trim = R.carved((168, 138, 130), "m_rosewall", 0.8), Q.simple((206, 182, 172), 0.9, 0.1, "m_rosetrim", 0.55, 2.2, 0.6)
    shade, dark = Q.simple((116, 88, 84), 0.9, 0.1, "m_roseshade", 0.3), R.pane("m_rosepane", (58, 34, 30), 0.2)
    frame = Q.wood((92, 44, 34), "m_roseframe", "z", None, 0.3)
    f.wall(0, long, -0.3, 9.1, wall)
    body(f, 0, long, 9.1, 11.0, wall)
    ledge(f, long, -0.1, 0.85, 0.1, shade)
    big = square_window(1.25, 2.3, trim, frame, dark, 2, 3, 0.34, 0.16)
    low = square_window(1.15, 0.95, trim, frame, dark, 3, 2, 0.0, 0.12)
    attic = square_window(0.95, 0.62, trim, frame, dark, 2, 1, 0.0, 0.1)
    hood = V.Parts()
    hood.tube("s", [(-1.0 + 2.0 * k / 12, -0.16, 0.42 * math.sin(math.pi * k / 12)) for k in range(13)], 0.09, 8)
    hood.tube("s", [(-1.0 + 2.0 * k / 12, -0.05, 0.40 * math.sin(math.pi * k / 12) - 0.05) for k in range(13)], 0.07, 8)
    hood = R.hidden(M.joined(hood.done({"s": trim}, ID, {}), "hood"))
    bay = long / bays
    for k in range(bays):
        s = bay * (k + 0.5)
        f.put(big, s, 3.55, 0.03)
        f.put(attic, s, 7.95, 0.03)
        if k == door:
            for ring, m, o in ((1.75, trim, 0.10), (1.42, wall, 0.16), (1.1, dark, 0.18)):
                pts = round_arch(2 * ring, ring + 1.15)
                p = pane(pts, m)
                f.put(R.hidden(p), s, 0.0, o)
            t = V.Parts()
            for q in np.linspace(0, math.pi, 12):
                t.tube("s", [(-1.45 * math.cos(q), 0, 1.15 + 1.45 * math.sin(q)), (-1.78 * math.cos(q), 0, 1.15 + 1.78 * math.sin(q))], 0.13, 5)
            f.put(R.hidden(M.joined(t.done({"s": trim}, ID, {}), "arch")), s, 0.0, 0.2)
        else:
            f.put(low, s, 1.15, 0.03)
            f.put(hood, s, 2.35, 0.04)
    for k in range(bays + 1):
        s = min(long - 0.3, max(0.3, bay * k))
        f.box(s, 0, 1.06, 1.1, 0.5, 0.6, trim)
        M.turned([(0.44, 1.1), (0.46, 1.2), (0.37, 1.3), (0.36, 3.0), (0.32, 6.3), (0.36, 6.34), (0.34, 6.4), (0.46, 6.6), (0.46, 6.62)], trim, 28, "pilaster").location = f.at(s, 0.1)
        f.box(s, 6.6, 1.0, 0.27, 0.56, 0.7, trim)
        f.box(s, 7.5, 0.6, 1.5, 0.1, 0.3, trim)
    for z, h, o, m in ((6.86, 0.2, 0.52, trim), (7.06, 0.1, 0.44, shade), (7.16, 0.16, 0.66, trim), (8.92, 0.1, 0.12, shade), (9.02, 0.2, 0.42, trim)):
        ledge(f, long, z, h, o, m)
    a, b = f.at(0.2, 0.54, 7.32), f.at(long - 0.2, 0.54, 7.32)
    M.balustrade(a, b, 0.5, int(long * 3.4), trim)
    tile = R.SH_tiles((120, 66, 58))
    p = [f.at(-0.4, 0.4, 9.22), f.at(long + 0.4, 0.4, 9.22), f.at(long + 0.4, -11.4, 9.22), f.at(-0.4, -11.4, 9.22)]
    top = [f.at(long / 2 - 0.2, -0.6, 10.9), f.at(long / 2 + 0.2, -0.6, 10.9), f.at(long / 2 + 0.2, -10.4, 10.9), f.at(long / 2 - 0.2, -10.4, 10.9)]
    for k in range(4):
        R.sheet((p[k], p[(k + 1) % 4], top[(k + 1) % 4], top[k]), tile, "roof")
    ochre = Q.simple((168, 122, 44), 0.7, 0.3, "m_cupola", 0.35, 4)
    c = M.turned([(2.1, 0.0), (2.1, 0.3), (1.95, 0.4), (1.5, 1.6), (1.15, 2.3), (1.25, 2.4), (1.2, 2.55), (0.0, 2.75)], ochre, 8, "cupola", False)
    c.location = f.at(long / 2, -3.2, 10.2)


def ochre_house(f, long, count=6):
    """The ochre brick house: small barred windows below, round twin lights over them, a third floor under a brown hipped roof."""
    wall = bricks("m_ochre", (148, 110, 62), (0.46, 0.17), 0.4)
    stone, band = Q.simple((214, 198, 168), 0.9, 0.1, "m_ochrestone", 0.3, 5, 0.3), Q.simple((118, 76, 50), 0.9, 0.1, "m_ochreband", 0.35, 4, 0.4)
    frame, dark = Q.wood((74, 48, 36), "m_ochreframe", "z", None, 0.3), R.pane("m_ochrepane", (44, 34, 32), 0.2)
    f.wall(0, long, -0.3, 9.4, wall)
    body(f, 0, long, 9.4, 10.0, wall)
    ledge(f, long, -0.1, 0.55, 0.08, band)
    mid = round_window(1.35, 2.35, stone, frame, dark)
    top = square_window(1.15, 1.55, stone, frame, dark, 2, 3, 0.0, 0.09)
    low = square_window(0.72, 0.95, stone, frame, dark, 2, 2, 0.0, 0.09)
    spread(f, mid, long, count, 3.95)
    spread(f, top, long, count, 7.35)
    spread(f, low, long, count, 1.15)
    for k in range(count):
        if k % 3 == 1:                                                         # a door with its own little roof
            s = long / count * (k + 1.0)
            f.box(s, 0, 1.25, 2.25, 0.03, 0.1, frame)
            f.box(s, 2.25, 1.7, 0.14, 0.4, 0.5, band)
            for q in (-0.75, 0.75):
                f.box(s + q, 0, 0.16, 2.25, 0.12, 0.2, stone)
    for z, h, o in ((3.05, 0.14, 0.12), (3.19, 0.12, 0.2), (3.78, 0.1, 0.1), (6.72, 0.14, 0.12), (6.86, 0.12, 0.2), (9.1, 0.16, 0.14), (9.26, 0.2, 0.34)):
        ledge(f, long, z, h, o, band)
    for s in (0.14, long - 0.14):
        f.box(s, 0, 0.3, 9.2, 0.05, 0.3, stone)
    hip(f, 0, long, 9.44, 12.9, 10.0, R.SH_tiles((108, 82, 66)), 0.5, 2.5)


def gothic_palace(f, long, steps=((0.0, 11.6), (0.42, 12.6), (0.72, 13.4)), count=9):
    """The dark palace of purple-brown brick: rows of pointed twin lights with pale tracery, a crenellated top that rises in steps."""
    wall = bricks("m_gothic", (96, 66, 64), (0.4, 0.14), 0.5)
    trace, dark = Q.simple((168, 146, 134), 0.9, 0.1, "m_tracery", 0.35, 6, 0.3), R.pane("m_gothicpane", (24, 18, 20), 0.2)
    shade = Q.simple((70, 46, 44), 0.9, 0.1, "m_gothicband", 0.3, 4, 0.4)
    ends = [a for a, _ in steps[1:]] + [1.0]
    for (a, h), b in zip(steps, ends):
        p, q = f.at(long * a, -0.3), f.at(long * b, -0.3)
        M.straight_wall((p.x, p.y), (q.x, q.y), -0.3, [(0, h), (1, h)], wall, 0.6, 0.62)
        f.box(long * (a + b) / 2, h - 0.75, long * (b - a), 0.2, 0.2, 0.5, shade)
        for k in range(int(long * (b - a) / 0.62)):
            f.box(long * a + 0.31 + 0.62 * k, h - 1.05, 0.2, 0.32, 0.16, 0.4, shade)
    body(f, 0, long, steps[0][1], 9.0, wall)
    tall = twin_window(1.3, 2.7, trace, dark, True)
    arcade = twin_window(0.98, 1.9, trace, dark)
    low = twin_window(1.15, 2.3, trace, dark, True)
    spread(f, tall, long, count, 7.6)
    spread(f, arcade, long, int(long / 1.12), 4.6)
    spread(f, low, long, count, 0.7)
    for z, h, o in ((0.0, 0.5, 0.08), (3.6, 0.18, 0.12), (4.2, 0.12, 0.1), (6.95, 0.18, 0.14)):
        ledge(f, long, z, h, o, shade)


def tower_house(f, long, low=11.4, high=16.8, part=0.55, count=8):
    """The rose-grey house with battlements: its near half low with a dark tower behind it, its far half rising as high."""
    wall = bricks("m_towerwall", (190, 156, 150), (0.5, 0.2), 0.6)
    dim = bricks("m_towerdark", (108, 84, 80), (0.5, 0.2), 0.6)
    trace, dark = Q.simple((216, 194, 184), 0.9, 0.1, "m_towertrace", 0.3, 6, 0.3), R.pane("m_towerpane", (52, 38, 40), 0.2)
    mid = long * part
    for s0, s1, h, m, o in ((0, mid * 0.5, low - 0.9, wall, -0.3), (mid * 0.5, mid, low, wall, -0.3), (mid, long, high, wall, 0.1), (-0.2, mid + 0.4, high - 0.2, dim, -2.6)):
        p, q = f.at(s0, o), f.at(s1, o)
        M.straight_wall((p.x, p.y), (q.x, q.y), -0.3, [(0, h), (1, h)], m, 0.6, 0.75)
    for a, b, h, m in ((f.at(mid, -9), f.at(mid, 0.1), high, wall), (f.at(long, 0.1), f.at(long, -9), high, wall), (f.at(-0.2, -9), f.at(-0.2, -2.6), high - 0.2, dim), (f.at(0, -3), f.at(0, 0), low - 0.9, wall)):
        M.straight_wall((a.x, a.y), (b.x, b.y), -0.3, [(0, h), (1, h)], m, 0.4, 0.75)
    one = twin_window(1.15, 2.1, trace, dark, True)
    small = twin_window(0.8, 1.35, trace, dark)
    k_, near = max(3, int(count * part)), long - mid
    for z, w, gap in ((1.0, one, 1.9), (4.6, small, 1.2), (6.9, one, 1.9), (9.4 if low < 12 else 10.2, small, 1.2)):
        for s0, s1, o in ((0, mid, 0.05), (mid, long, 0.45)):
            n = max(2, int((s1 - s0) / gap))
            for k in range(n):
                f.put(w, s0 + (s1 - s0) * (k + 0.5) / n, z, o)
    for z in (11.8, 13.6):
        n = max(2, int(near / 1.5))
        for k in range(n):
            if z < 13 or k % 2:
                f.put(small, mid + near * (k + 0.5) / n, z, 0.45)
    for z in (0.0, 3.8, 6.4, 8.95):
        f.box(mid / 2, z, mid, 0.16, 0.14, 0.4, trace)
    for z in (0.0, 3.8, 6.4, 8.95, 11.4, high - 0.8):
        f.box(mid + near / 2, z, near, 0.16, 0.54, 0.4, trace)
    for s, o, r in ((mid * 0.62, -2.2, 1.0), (mid + near * 0.5, 0.5, 0.85)):
        t = V.Parts()
        for k, m in ((1.0, 0.09), (0.55, 0.06)):
            t.tube("s", [(r * k * math.cos(q), 0, r * k * math.sin(q)) for q in np.linspace(0, math.tau, 25)], m, 6)
        for k in range(8):
            q = math.tau * k / 8
            t.tube("s", [(0.1 * math.cos(q), 0, 0.1 * math.sin(q)), (r * math.cos(q), 0, r * math.sin(q))], 0.045, 5)
        rose = M.joined([pane([(r * math.cos(q), r * math.sin(q)) for q in np.linspace(math.tau, 0, 24, endpoint=False)], dark, 0.05)] + t.done({"s": trace}, ID, {}), "rose")
        f.put(R.hidden(rose), s, high - 2.6, o)


def brown_house(f, long, count=5):
    """A plain brown house under a hipped roof of red tiles."""
    wall = bricks("m_brown", (150, 120, 88), (0.5, 0.18), 0.4)
    stone, frame, dark = Q.simple((186, 166, 138), 0.9, 0.1, "m_brownstone", 0.3, 5, 0.3), Q.wood((70, 48, 38), "m_brownframe", "z", None, 0.3), R.pane("m_brownpane", (40, 34, 34), 0.2)
    f.wall(0, long, -0.3, 8.6, wall)
    body(f, 0, long, 8.6, 10.0, wall)
    tall, low = square_window(1.2, 1.9, stone, frame, dark, 2, 3, 0.2, 0.12), square_window(1.0, 1.1, stone, frame, dark, 2, 2, 0.0, 0.1)
    for z, w in ((6.0, tall), (3.0, tall), (0.9, low)):
        spread(f, w, long, count, z)
    for z, h, o in ((0.0, 0.5, 0.08), (2.5, 0.16, 0.14), (5.4, 0.16, 0.14), (8.3, 0.3, 0.3)):
        ledge(f, long, z, h, o, stone)
    hip(f, 0, long, 8.62, 11.6, 10.0, R.SH_tiles((186, 58, 46)), 0.5, 4.0)


# --- The ground --------------------------------------------------------------------------------------------

def paving():
    """The square's dark trodden gravel and cobbles."""
    return R.cobble("m_square", ((52, 50, 40), (92, 88, 70), (134, 128, 106)), 0.75, 1.0)


def bank_stone():
    """The pale rough stone that the shore is faced with."""
    def make(name):
        n = S.Net(name, 0.95, 0.06)
        pos = n.where()
        bent = n.node("VectorMath", pos, n.times(n.node("CombineXYZ", n.noise(pos, 1.6, 3), n.noise(pos, 1.9, 3), n.noise(pos, 1.7, 3)).outputs[0], 0.5), operation="ADD").outputs[0]
        cells = n.t.nodes.new("ShaderNodeTexVoronoi")
        n.put(cells.inputs["Vector"], n.node("VectorMath", bent, (1.0, 1.0, 2.2), operation="MULTIPLY").outputs[0])
        cells.inputs["Scale"].default_value = 6.4
        own = n.node("SeparateColor", cells.outputs["Color"]).outputs[0]
        fine = n.noise(pos, 9.0, 6, 0.72)
        c = n.mix(own, S.lin(166, 160, 142), S.lin(226, 220, 202))
        c = n.times(c, n.span(cells.outputs["Distance"], 0.25, 0.72, 1.12, 0.22))
        c = n.times(n.times(c, n.span(fine, 0.3, 0.7, 0.7, 1.25)), n.span(n.noise(pos, 0.4, 4, 0.6), 0.3, 0.7, 0.78, 1.15))
        n.bump(n.math("ADD", n.math("MULTIPLY", cells.outputs["Distance"], -1.0), n.math("MULTIPLY", fine, 0.5)), 1.0, 0.12)
        return n.done(c)
    return Q._once("m_bank", make)


def strip(a, b, c, d, material, step=0.12, rough=0.05, seed=5, name="bank"):
    """Uneven ground stretched between four corners: a to b its upper edge, d to c its lower."""
    a, b, c, d = (Vector(p) for p in (a, b, c, d))
    nu, nv = max(2, int((b - a).length / step)), max(2, int((d - a).length / step))
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    A, B, C, D = (np.array(p[:]) for p in (a, b, c, d))
    p = (A * (1 - u[..., None]) + B * u[..., None]) * (1 - v[..., None]) + (D * (1 - u[..., None]) + C * u[..., None]) * v[..., None]
    n = np.cross(B - A, D - A)
    n = n / np.linalg.norm(n) * (1 if n[2] >= 0 else -1)
    lift = rough * M.rumple(u * (b - a).length, v * (d - a).length, 0.55, seed, 4)
    p = p + n * lift[..., None]
    w = nu + 1
    faces = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)]
    return M.put(p.reshape(-1, 3), faces, material, name, True)


def planks(a, b, c, d, material, side, wide=0.24, thick=0.09, rnd=None):
    """Boards laid across from a-b (one end of the ramp or stage) to d-c, each its own height."""
    rnd = rnd or random.Random(3)
    a, b, c, d = (Vector(p) for p in (a, b, c, d))
    n = max(1, int(((d - a).length + (c - b).length) / 2 / wide))
    up = (b - a).cross(d - a).normalized()
    up = up if up.z >= 0 else -up
    out = []
    for k in range(n):
        p, q = (k + 0.04) / n, (k + 0.96) / n
        lift = up * rnd.uniform(0, 0.03)
        e = [a.lerp(d, p), b.lerp(c, p), b.lerp(c, q), a.lerp(d, q)]
        reach = (e[1] - e[0]).normalized() * rnd.uniform(0, 0.08)
        e = [e[0] - reach + lift, e[1] + reach + lift, e[2] + reach + lift, e[3] - reach + lift]
        v = e + [w - up * thick for w in e]
        out.append(M.put(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], material if rnd.random() < 0.7 else side, "plank"))
    return M.joined(out, "planks")


def chain_posts(points, high, iron, r=0.035, sag=0.14):
    """Iron posts with a chain from top to top."""
    t = V.Parts()
    for p in points:
        p = Vector(p)
        t.tube("i", [p, p + Vector((0, 0, high * 0.93)), p + Vector((0, 0, high * 0.94)), p + Vector((0, 0, high))], [r, r, r * 1.7, r * 0.6], 8)
    for a, b in zip(points, points[1:]):
        a, b = Vector(a) + Vector((0, 0, high * 0.86)), Vector(b) + Vector((0, 0, high * 0.86))
        n = 10
        t.tube("i", [a.lerp(b, k / n) - Vector((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)], r * 0.42, 5)
    return t.done({"i": iron}, ID, {})


# --- The guard ---------------------------------------------------------------------------------------------

def green_guard(n, c, k):
    """The guard's coat in the original's lighter green."""
    r, g, b = n.node("SeparateColor", c).outputs[:3]
    green = n.span(n.math("SUBTRACT", g, n.math("MAXIMUM", r, b)), 0.012, 0.05, 0.0, 1.0)
    return n.mix(green, c, n.times(S.lin(52, 160, 84), n.math("ADD", 0.12, n.math("MULTIPLY", g, 4.2))))


def ranks(person, shapes, places, yaw, seed=2, sway=3.0):
    """Many guards who stand still: at each place one of the shapes."""
    rnd = random.Random(seed)
    out = []
    for k, p in enumerate(places):
        out.append(person.standing(shapes[rnd.randrange(len(shapes))], p, yaw + rnd.uniform(-sway, sway), rnd.uniform(0.965, 1.03)))
    return out


def attention(person):
    """A few ways to stand at attention."""
    import end_people as E
    out = []
    for k, (turn, bend, lean) in enumerate(((0, 8, 0), (6, 12, 1), (-7, 6, -1), (3, 14, 0), (-3, 9, 1))):
        p = E.hanging(33 - k, bend)
        p["head"] = (0, 0, turn)
        p["spine"] = (lean, 0, 0)
        p["thigh.L"], p["thigh.R"] = (2 * (k % 2), -8, 0), (-2 * (k % 2), -8, 0)
        out.append(person.shape(p))
    return out


def saluting(person, k=1.0, turn=0.0):
    """His right hand going up to the brim of his hat, k from 0 to 1."""
    import end_people as E
    base = E.hanging()
    base["head"] = (0, 0, turn)
    k = k * k * (3 - 2 * k)
    a, b = np.array((0.02, -0.175, 0.58)), np.array((0.085, -0.095, 0.915))
    mid = np.array((0.24, -0.22, 0.76))
    hand = (1 - k) ** 2 * a + 2 * k * (1 - k) * mid + k * k * b
    elbow = np.array((-0.02, -0.17, 0.60)) * (1 - k) + np.array((0.03, -0.42, 0.80)) * k
    return person.rig.reaching(base, "R", hand, elbow)
