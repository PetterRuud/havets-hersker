"""The scene behind the start menu's faded drawing (DBACK1 and 2; Grafikk: ny, 2026-12-30, issue 21): pirates on a beach, rendered in
Blender for drawings.py to draw in pen (drawings.py draw).

    Blender -b -P tools/comfyui/menu_ny/beach_render.py -- OUTDIR [scale=4] [samples=48]

writes OUTDIR/light.png (the scene in plain daylight), form.png (which way every surface faces) and depth.png (how near it is, 16 bits), over
nothing where nothing stands. The picture is the board's 640 x 480 at `scale`, and all is stood where the original's drawing has it: near us at the
lower right a pirate squats with a drawn cutlass, behind him three stride to the left with a drummer after them, seven run along the beach further
off, under palms; bushes and gun smoke at the left, a walled town on the horizon. The people are the end film's (films_ny/end_people.py).
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("tools/comfyui/films_ny", "tools/comfyui/missions_ny", "tools/blender", "tools/comfyui/icons/commands")]
import end_people as E  # noqa: E402
import missions_scenes as M  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import rank_trees as TR  # noqa: E402
import sail_ships as V  # noqa: E402
import town_surfaces as S  # noqa: E402

FOCUS = 900.0                 # pixels of the 640 x 480 board
HORIZON, EYE = 118.0, 1.7
ID = Matrix.Identity(4)


def at(px, py, d):
    """The point d metres off under a point of the board."""
    return Vector(((px - 320) / FOCUS * d, d, EYE - (py - HORIZON) / FOCUS * d))


def off(py):
    """How far off the sand is in a row: level as far as the three who stride, then falling away to the water's edge."""
    if py >= 292:
        return EYE * FOCUS / (py - HORIZON)
    a = EYE * FOCUS / (292 - HORIZON)
    return a * (37.0 / a) ** ((292 - py) / (292 - 232))


def sand():
    rows, cols = np.concatenate([np.linspace(232, 300, 40), np.linspace(303, 520, 60)]), np.linspace(-80, 720, 90)
    verts = [at(x, y, off(y)) + Vector((0, 0, 0.012 * off(y) / 9 * math.sin(x * 0.13 + y * 0.7) * math.sin(y * 0.31 + x * 0.05))) for y in rows for x in cols]
    n = len(cols)
    return M.put(verts, [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(rows) - 1) for i in range(n - 1)], Q.simple((236, 226, 206), 0.95, 0.0, "m_sand", 0.06, 3), "sand", True)


def pale(tone):
    """The clothes in another cloth, the skin left."""
    def dye(n, c, k):
        r, g, b = n.node("SeparateColor", c).outputs[:3]
        light = n.math("ADD", n.math("ADD", n.math("MULTIPLY", r, 0.3), n.math("MULTIPLY", g, 0.5)), n.math("MULTIPLY", b, 0.2))
        skin = n.span(n.math("SUBTRACT", r, n.math("MULTIPLY", b, 1.25)), 0.03, 0.09, 0.0, 1.0)
        return n.mix(skin, n.times(S.lin(*tone), n.math("ADD", 0.5, n.math("MULTIPLY", light, 1.2))), c)
    return dye


def bare(n, c, k):
    """His shirt drawn as skin: he is bare to the waist (the heights are his, 1 high)."""
    high = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Position"]).outputs[2]
    return n.mix(n.span(high, 0.55, 0.56, 0.0, 1.0), pale((214, 206, 190))(n, c, k), n.mix(n.span(high, 0.866, 0.874, 0.0, 1.0), S.lin(190, 124, 92), c))


def headcloth():
    """A cloth wound round the head, its ends falling back over his left shoulder, for the head of the sailor 1 high."""
    m = Q.simple((196, 176, 150), 0.85, 0.1, "m_headcloth", 0.25, 30, 0.5)
    verts, faces, n, rows = [], [], 96, 80
    for i in range(rows + 1):
        t = i / rows
        for q in range(n):
            a = math.tau * q / n
            # Folds that run round it, slanting down to the knot.
            fold = abs(math.sin(1.5 * math.tau * t + 2.3 * math.cos(a - 2.5) * (1 - 0.6 * t) + 0.4 * math.sin(3 * a))) ** 0.6
            r = math.cos(math.pi / 2 * t) ** 0.55 * (1 + 0.10 * fold * (1 - t))
            low = 0.942 + 0.018 * math.cos(a) - 0.010 * math.sin(a) + 0.003 * math.sin(4 * a)
            verts.append((-0.004 + 0.066 * r * math.cos(a), 0.055 * r * math.sin(a), low + (1.012 - low) * math.sin(math.pi / 2 * t) ** 0.95))
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q) for i in range(rows) for q in range(n)]
    parts = [M.put(verts, faces, m, "cloth", True)]
    knot = Vector((-0.056, 0.036, 0.938))
    t = V.Parts()
    t.tube("cloth", [knot + Vector((0.016, 0.004, 0.016)), knot, knot + Vector((-0.012, 0.006, -0.010))], [0.012, 0.018, 0.012], 14)
    parts += t.done({"cloth": m}, ID, {})
    for out, long, wide in ((0.150, 0.09, 0.036), (0.085, 0.13, 0.030)):
        verts, n, across = [], 24, 15
        for i in range(n + 1):
            f = i / n
            mid = knot + Vector((-long * f, out * f ** 0.8, -0.008 - 0.150 * f ** 1.25))
            w = 0.010 + wide * f ** 0.6
            for q in range(across):
                u = 2 * q / (across - 1) - 1
                verts.append(mid + Vector((-0.9 * w * u, 0.5 * w * u, 0.0055 * math.sin(7.0 * u + 2.0 * f + out * 40) * min(1, 3 * f) - 0.012 * u * u)))
        faces = [(across * i + a, across * i + a + 1, across * (i + 1) + 1 + a, across * (i + 1) + a) for i in range(n) for a in range(across - 1)]
        parts.append(M.put(verts, faces, m, "end", True))
    return M.joined(parts, "headcloth")


def moustache(nose):
    """Long and hanging, under a nose whose tip is there."""
    hair = Q.simple((40, 30, 24), 0.8, name="m_moustache")
    t = V.Parts()
    for s in (1, -1):
        line = [(-0.008, 0.001, -0.012), (-0.007, 0.008, -0.013), (-0.011, 0.017, -0.018), (-0.018, 0.023, -0.029), (-0.021, 0.025, -0.043), (-0.018, 0.028, -0.053)]
        t.tube("hair", [nose + Vector((x, s * y, z)) for x, y, z in line], [0.003, 0.0048, 0.0044, 0.0034, 0.0024, 0.001], 10)
    return M.joined(t.done({"hair": hair}, ID, {}), "moustache")


def fist(rig, side, thick=0.011):
    """That hand closed round something `thick`: what is past its knuckles is rolled up towards the palm."""
    a, b = rig.joint["hand." + side], rig.end["hand." + side]
    d = (b - a) / np.linalg.norm(b - a)
    mine = rig.w[:, rig.bones.index("hand." + side)] > 0.5
    # The palm's broad way is that of the hand's second axis; its inner side is towards his thigh.
    hand = rig.v[mine] - a
    flat = hand - np.outer(hand @ d, d)
    broad = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]
    broad = broad - d * (broad @ d)
    broad /= np.linalg.norm(broad)
    inward = np.cross(d, broad)
    inward *= np.sign(inward @ np.array([0, -1 if side == "L" else 1, 0]))
    along = hand @ d
    knuckle = 0.50 * along.max()
    turn_ = np.clip((along - knuckle) / (thick * 1.55), 0, 4.4)
    past = along > knuckle
    deep = hand @ inward
    r = thick * 1.55
    new = hand.copy()
    roll = d[None] * (np.sin(turn_) * (r - deep))[:, None] + inward[None] * (r - np.cos(turn_) * (r - deep))[:, None]
    rest = hand - np.outer(along, d) - np.outer(deep, inward)
    new[past] = (rest + d * knuckle + roll)[past]
    rig.v[mine] = a + new
    return a + d * (knuckle * 0.97) + inward * r           # where the thing it holds goes through


def cutlass(long=0.74, bend=0.13, wide=0.045):
    """A cutlass, its grip at the origin and its curved blade along -z, the edge to +x."""
    steel, brass, grip = Q.metal((206, 210, 216), 0.35, "m_blade", 0.1), Q.metal((190, 150, 80), 0.4, "m_hilt", 0.2), Q.simple((70, 44, 30), 0.7, name="m_grip")
    n = 24
    verts = []
    for i in range(n + 1):
        t = i / n
        mid = Vector((-bend * math.sin(math.pi * 0.5 * t) ** 2 * 1.6 + bend * 0.2 * t, 0, -0.07 - long * t))
        w = wide * (1 - 0.15 * t) * min(1.0, (1 - t) * 5 + 0.02)
        verts += [mid + Vector((w / 2, 0, 0)), mid + Vector((-w / 2, 0.006, 0)), mid + Vector((-w / 2, -0.006, 0))]
    faces = [(3 * i + a, 3 * i + b, 3 * i + 3 + b, 3 * i + 3 + a) for i in range(n) for a, b in ((0, 1), (1, 2), (2, 0))]
    blade = M.put(verts, faces, steel, "blade")
    t = V.Parts()
    t.tube("grip", [(0, 0, -0.06), (0.004, 0, 0.0), (-0.004, 0, 0.075)], [0.016, 0.018, 0.015], 12)
    t.tube("brass", [(0.05, 0, -0.066), (-0.05, 0, -0.066)], 0.012, 10)
    t.tube("brass", [(0.045, 0, -0.066), (0.075, 0, -0.02), (0.06, 0, 0.05), (0.004, 0, 0.088)], [0.016, 0.02, 0.014, 0.008], 10)
    t.tube("brass", [(-0.004, 0, 0.07), (-0.004, 0, 0.105)], [0.02, 0.022], 12)
    return M.joined([blade] + t.done({"grip": grip, "brass": brass}, ID, {}), "cutlass")


def drum():
    side, rim, skin = Q.simple((150, 90, 60), 0.7, name="m_drum"), Q.simple((90, 50, 36), 0.6, name="m_drumrim"), Q.simple((232, 220, 196), 0.8, name="m_drumskin")
    parts = [M.turned([(0.21, -0.17), (0.21, 0.17)], side, 40), M.turned([(0.0, 0.175), (0.205, 0.175)], skin, 40), M.turned([(0.0, -0.175), (0.205, -0.175)], skin, 40)]
    for z in (-0.16, 0.16):
        parts.append(M.turned([(0.21, z - 0.03), (0.228, z - 0.03), (0.228, z + 0.03), (0.21, z + 0.03)], rim, 40))
    t = V.Parts()
    for k in range(16):
        a, b = math.tau * k / 16, math.tau * (k + 0.5) / 16
        t.tube("cord", [(0.222 * math.cos(a), 0.222 * math.sin(a), 0.15), (0.222 * math.cos(b), 0.222 * math.sin(b), -0.15)], 0.006, 6)
        t.tube("cord", [(0.222 * math.cos(b), 0.222 * math.sin(b), -0.15), (0.222 * math.cos(a + math.tau / 16), 0.222 * math.sin(a + math.tau / 16), 0.15)], 0.006, 6)
    return M.joined(parts + t.done({"cord": skin}, ID, {}), "drum")


def palm(foot, high, lean, seed, fronds=15, long=2.6):
    """A coconut palm: a ringed, leaning trunk and a crown of drooping feathers."""
    rng = random.Random(seed)
    bark, green = Q.simple((150, 124, 92), 0.95, name="m_palmbark", vary=0.4, scale=20, bump=0.6), Q.simple((110, 124, 70), 0.8, name="m_palmleaf", vary=0.25)
    line = [Vector(foot) + Vector((lean * (i / 30) ** 1.7, 0, high * i / 30)) for i in range(31)]
    t = V.Parts()
    pts, radii = [], []
    for i in range(121):
        q = i / 120 * 30
        k = min(29, int(q))
        pts.append(line[k].lerp(line[k + 1], q - k))
        radii.append((0.17 - 0.07 * i / 120) * (1.12 if i % 3 == 0 else 0.98))
    t.tube("bark", pts, radii, 12)
    t.done({"bark": bark}, ID, {})
    verts, faces = [], []
    for k in range(fronds):
        a, rise, n = math.tau * k / fronds + rng.uniform(-0.2, 0.2), rng.uniform(0.0, 1.1), 30
        d = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        reach = long * rng.uniform(0.8, 1.1)
        rib = [line[-1] + d * (reach * math.sin(min(1.55, s * (1.25 - 0.3 * rise)))) + Vector((0, 0, rise * s * 1.1 - (0.9 + 0.5 * (1.1 - rise)) * s * s * 1.1)) for s in np.linspace(0, 1, n)]
        for i in range(2, n):
            s = i / n
            leaf = 0.62 * math.sin(math.pi * min(1, s * 0.92 + 0.06)) ** 0.7
            for w in (-1, 1):
                p = rib[i]
                tip = p + side * w * leaf * 0.75 + (rib[i] - rib[i - 1]).normalized() * leaf * 0.5 + Vector((0, 0, -leaf * rng.uniform(0.35, 0.7)))
                b = (rib[i] - rib[i - 1]) * 0.45
                j = len(verts)
                verts += [p - b, p + b, tip]
                faces.append((j, j + 1, j + 2))
    M.put(verts, faces, green, "crown")


def town(px, py, d):
    """A walled town on its hill, far off."""
    wall = Q.simple((186, 170, 146), 0.95, name="m_townwall", vary=0.15)
    c = at(px, py, d)
    k = d / FOCUS                                       # metres a pixel there
    M.straight_wall(tuple((c + Vector((-26 * k, 0, 0)))[:2]), tuple((c + Vector((28 * k, 0, 0)))[:2]), c.z, [(0, c.z + 7 * k), (1, c.z + 7 * k)], wall, 2 * k, 1.6 * k)
    for x, r, h in ((-26, 3.4, 13), (-12, 2.6, 10), (2, 4.0, 16), (15, 2.6, 11), (28, 3.2, 12)):
        M.round_tower(tuple(c + Vector((x * k, 0, 0))), r * k, h * k, wall)
    for x, w, h in ((-19, 8, 10), (-5, 7, 12), (9, 8, 11), (22, 7, 9)):
        o = M.box(tuple(c + Vector((x * k, 4 * k, h * k / 2))), (w * k, 5 * k, h * k), wall)
        M.put([tuple(o.location + Vector((sx * w * k / 2, sy * 2.5 * k, h * k / 2))) for sx in (-1, 1) for sy in (-1, 1)] + [tuple(o.location + Vector((0, 0, h * k / 2 + 4 * k)))], [(0, 1, 4), (1, 3, 4), (3, 2, 4), (2, 0, 4)], Q.simple((140, 100, 80), 0.9, name="m_townroof"), "roof")
    rows = 14
    hill = [at(px + x, 118 + 0.0 * x - (118 - py - 1) * math.exp(-((x + 2) / 60) ** 2) * t, d + 0.4 * d * t) for t in np.linspace(0, 1, rows) for x in np.linspace(-330, 260, 60)]
    M.put(hill, [(j * 60 + i, j * 60 + i + 1, (j + 1) * 60 + i + 1, (j + 1) * 60 + i) for j in range(rows - 1) for i in range(59)], Q.simple((196, 188, 160), 0.95, name="m_townhill", vary=0.2, scale=0.05), "hill", True)


def held(who, side, sword, rest):
    """A thing in his fist: rest puts it at the wrist of him 1 high."""
    who.wear(sword, "hand." + side, Matrix.Translation(who.person.rig.joint["hand." + side] * 0.35 + who.person.rig.end["hand." + side] * 0.65) @ rest @ Matrix.Scale(1 / who.person.tall, 4))


def turn(x=0.0, y=0.0, z=0.0):
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def squatting():
    """The one close to us: he leans forward over his cutlass, half turned our way, the blade sweeping down to the right."""
    him = E.Person("sailor", 1.74, bare, kind="linen")
    r = him.rig
    head = np.where(r.v[:, 2] > 0.885, r.v[:, 0], -9)
    nose = r.v[head.argmax()].copy()
    # A hooked nose.
    much = np.clip(1 - np.linalg.norm((r.v - nose) * (1, 1, 0.75), axis=1) / 0.021, 0, 1)[:, None]
    r.v = r.v + much ** 1.3 * np.array([0.011, 0, -0.005])
    grip = fist(r, "L")
    fist(r, "R")
    near = E.Actor(him)
    pose = E.merged(E.hanging(25, 30), {"hips": (40, 0, 0), "spine": (28, 0, 0), "chest": (18, 0, 0), "thigh.L": (150, 22, 0), "shin.L": (-146, 0, 0), "foot.L": (26, 0, 0),
                                        "thigh.R": (138, 20, 0), "shin.R": (-150, 0, 0), "foot.R": (10, 0, 0), "neck": (-26, 0, 0), "head": (-46, 0, 6)})
    pose = r.reaching(pose, "L", (0.45, 0.03, 0.61), (0.34, 0.30, 0.28))
    pose = r.reaching(pose, "R", (0.30, -0.16, 0.36), (0.10, -0.44, 0.40))
    near.wear(headcloth(), "head", ID)
    near.wear(moustache(Vector(nose) + Vector((0.009, 0, -0.004))), "head", ID)
    near.set(pose, at(594, 432, EYE * FOCUS / (432 - HORIZON)), 226)
    held_ = near.o.matrix_world @ (Matrix(r.where("hand.L").tolist()) @ Vector(grip) * him.tall)
    cutlass(0.74, 0.17, 0.04).matrix_world = Matrix.Translation(held_) @ turn(14, -40, 8) @ turn(z=180)


def build(only=""):
    """only: "near" or "far", to look at him or at the rest alone."""
    M.sun(215, 48, 3.6, (255, 255, 255), 1.0)
    M.room((255, 255, 255), 0.5)
    sand()
    if only != "far":
        squatting()
    if only == "near":
        return
    town(262, 112, 700)
    sailor = E.Person("sailor", 1.74, pale((214, 206, 190)), kind="linen")
    striped = E.Person("sailor", 1.74, kind="striped")
    guard = E.Person("guard", 1.86, pale((176, 150, 120)), kind="buccaneer")
    # The three who stride along the beach with drawn swords, and the drummer.
    for who, px, py, phase, look, arm in ((guard, 402, 291, 0.22, 196, 128), (striped, 470, 296, 0.70, 188, 150), (sailor, 512, 300, 0.30, 200, 95)):
        a = E.Actor(who)
        step = E.merged(E.walk(phase, 30, 20, 26, 5), {})
        step["arm.R"], step["fore.R"], step["hand.R"] = (arm, -14, 0), (34, 0, 0), (0, 0, 0)
        if who is not guard:
            a.wear(E.kerchief(), "head", ID)
        held(a, "R", cutlass(0.72, 0.12), turn(0, 90 + 20, 0))
        a.set(step, at(px, py, off(py)), look)
    a = E.Actor(striped)
    beat = E.merged(E.walk(0.55, 22, 10, 30, 0), {})
    for s, y in (("L", 0.09), ("R", -0.09)):
        beat = striped.rig.reaching(beat, s, (0.20, y, 0.66 + 0.05 * (s == "R")), (0.0, y * 4, 0.56))
    a.wear(E.kerchief(), "head", ID)
    a.wear(drum(), "hips", Matrix.Translation((0.19, 0.05, 0.545)) @ turn(-16, 22, 0) @ Matrix.Scale(1 / 1.74, 4))
    a.set(beat, at(572, 288, off(288) * 1.02), 200)
    # Seven run in a row further down.
    rng = random.Random(4)
    for k, (px, py) in enumerate(((236, 231), (252, 231), (292, 233), (308, 235), (322, 236), (336, 240), (352, 242))):
        a = E.Actor((striped, guard, sailor)[k % 3])
        run = E.walk(rng.random(), 40, 40, 24, 14)
        run["arm.R"], run["fore.R"] = (rng.uniform(120, 165), -10, 0), (rng.uniform(5, 40), 0, 0)
        held(a, "R", cutlass(0.7, 0.12, 0.06), turn(0, 90 + rng.uniform(0, 50), 0))
        a.set(run, at(px, py, off(max(233, py)) * 0.96), 184 + rng.uniform(-12, 12))
    # Palms over them and at the left, bushes under the smoke.
    for px, py, high, lean, seed in ((352, 236, 5.4, -1.3, 3), (330, 236, 4.6, 0.5, 5), (392, 240, 6.2, 1.2, 8), (66, 228, 5.6, -1.2, 11), (120, 226, 6.4, 1.0, 14), (30, 232, 4.8, 0.7, 17)):
        palm(at(px, py, 40), high, lean, seed)
    green = Q.simple((120, 130, 84), 0.9, name="m_bushleaf", vary=0.3)
    for k, (px, py, w) in enumerate(((60, 222, 2.6), (104, 224, 3.2), (150, 223, 2.4), (196, 226, 2.8), (222, 224, 2.0), (380, 228, 2.2), (418, 232, 2.6))):
        TR.bush(at(px, py, 44), (w, 1.4, w * 0.55), 900, 0.24, 20 + k, green)
    # Gun smoke drifting off to the left.
    white = Q.simple((250, 250, 250), 1.0, 0.0, "m_smoke", 0.02)
    rng = random.Random(9)
    for k in range(46):
        t = rng.random()
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=rng.uniform(0.35, 1.0) * (0.6 + 0.7 * t), location=at(300 - 110 * t + rng.uniform(-14, 14), 214 - 58 * t ** 0.7 + rng.uniform(-14, 10), 52 + rng.uniform(-1, 1)))
        o = bpy.context.object
        o.data.materials.append(white)
        o.data.shade_smooth()
        o.scale = (1.25, 1.0, 0.8)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, given = os.path.abspath(argv[0]), dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    os.makedirs(out, exist_ok=True)
    M.reset()
    M.W, M.H = 640, 480
    d = bpy.data.cameras.new("cam")
    d.lens, d.clip_end = FOCUS / 640 * d.sensor_width, 5000
    d.shift_y = (HORIZON - 240) / 640                   # looking level, the horizon where the drawing has it
    cam = bpy.data.objects.new("cam", d)
    sc = bpy.context.scene
    sc.collection.objects.link(cam)
    cam.location, cam.rotation_euler = (0, 0, EYE), (math.pi / 2, 0, 0)
    sc.camera = cam
    build(given.get("only", ""))
    sc.render.film_transparent = True
    scale = float(given.get("scale", 4))
    M.render(os.path.join(out, "light.png"), int(given.get("samples", 48)), scale)
    # The same again as numbers: which way each surface faces, and how near it is.
    sc.view_settings.view_transform = "Raw"
    sc.cycles.use_denoising = False
    sc.render.image_settings.color_depth = "16"
    for name in ("form", "depth"):
        n = S.Net(name)
        out_ = n.t.nodes["Material Output"]
        if name == "form":
            v = n.node("VectorTransform", n.node("NewGeometry").outputs["Normal"], vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA").outputs[0]
            v = n.node("VectorMath", n.node("VectorMath", v, (0.5, 0.5, 0.5), operation="MULTIPLY").outputs[0], (0.5, 0.5, 0.5), operation="ADD").outputs[0]
        else:
            v = n.math("DIVIDE", 3.0, n.node("CameraData").outputs["View Z Depth"])
        e = n.node("Emission", v)
        n.t.links.new(e.outputs[0], out_.inputs[0])
        bpy.context.view_layer.material_override = n.m
        M.render(os.path.join(out, name + ".png"), 16, scale)


if __name__ == "__main__":
    main()
