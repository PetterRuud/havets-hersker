"""The ship's wheel in the morning (intro_films.py, 886 to 946): the eye turns six degrees to the right past it, behind it the
quarterdeck in mist, one man dead over a yard and another hanging by his foot. The eye only turns, so how far off things are is
not measured but judged by their size; each is stood where the original has it in its first picture."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_people as EP
import end_town as T
import intro_deck as D
import intro_sea as IS
import missions_scenes as M
import picture_surfaces as Q
import sail_ships as V
import ship_kit as K
import town_surfaces as S
from film_kit import path, shake

SAMPLES = {"wheel": 128}
RATE = 12.0
EYE = 1.75


def helm(r, s):
    """A ship's wheel in the x-z plane about its hub: a rim of felloes, sixteen turned spokes that end in handles, a drum."""
    wood, dark, brass = Q.wood((118, 82, 58), "m_wheel", "z", None, 0.45, 0.42, 0.4, 1.6), Q.wood((74, 52, 38), "m_rim", "x", None, 0.45, 0.42, 0.4, 1.6), Q.metal((170, 132, 70), 0.4, "m_wheelbrass", 0.3, 20)
    ring = lambda q, w, d, n=96: M.turned([(q - w, -d), (q + w, -d), (q + w + 0.006, -d * 0.6), (q + w + 0.006, d * 0.6), (q + w, d), (q - w, d), (q - w - 0.006, d * 0.6), (q - w - 0.006, -d * 0.6), (q - w, -d)], dark, n, "rim")  # noqa: E731
    parts = [ring(r, 0.030, 0.034), ring(r * 0.40, 0.016, 0.026, 64)]
    parts.append(M.turned([(r + 0.012, -0.0385), (r + 0.012, -0.036), (r - 0.012, -0.036), (r - 0.012, -0.0385), (r + 0.012, -0.0385)], brass, 96, "line"))
    for z, q in ((-0.055, 0.105), (-0.075, 0.05)):
        parts.append(M.turned([(0.002, z - 0.012), (q * 0.7, z - 0.012), (q, z), (q, 0.03)], dark if q > 0.08 else wood, 48, "hub", False))
    for o in parts:
        o.rotation_euler = (-math.pi / 2, 0, 0)
    prof = [(0.016, 0.09), (0.022, 0.16), (0.016, 0.20), (0.026, 0.24), (0.026, 0.28), (0.017, 0.31), (0.021, 0.42), (0.015, 0.50), (0.024, 0.54), (0.024, r + 0.05), (0.014, r + 0.065), (0.022, r + 0.10), (0.026, r + 0.15), (0.021, r + 0.21), (0.025, r + 0.235), (0.018, r + 0.262), (0.0, r + 0.268)]
    for k in range(16):
        o = M.turned(prof, wood, 16, "spoke")
        o.rotation_euler = (0, math.tau * k / 16, 0)
        parts.append(o)
        parts.append(M.turned([(0.0, -0.041), (0.007, -0.040), (0.008, -0.036)], brass, 10, "pin"))
        parts[-1].rotation_euler = (-math.pi / 2, 0, 0)
        parts[-1].location = (r * math.sin(math.tau * (k + 0.5) / 16), 0, r * math.cos(math.tau * (k + 0.5) / 16))
    bpy.context.view_layer.update()
    for o in parts:
        o["home"] = [v for row in o.matrix_world for v in row]
    return parts


def dusky(n, c, k):
    """The hanging man's breeches, a blue black."""
    r, g, b = n.node("SeparateColor", c).outputs[:3]
    much = n.math("MULTIPLY", n.span(n.math("DIVIDE", g, r), 0.62, 0.74, 0.0, 1.0), n.span(k, 0.60, 0.62, 1.0, 0.0))
    return n.mix(much, c, n.times(S.lin(52, 56, 74), n.math("ADD", 0.35, n.math("MULTIPLY", g, 8.0))))


def wheel():
    cam = T.camera()
    cam.data.clip_start = 0.05
    T.aim(cam, (0, 0, EYE), 0, 0)
    s = D.stuffs((92, 72, 58), mast=(140, 124, 106))
    rnd = random.Random(4)
    at = lambda px, py, d: T.seen(cam, px, py, d)  # noqa: E731
    D.planks(-16, 16, 0.5, 40, s["floor"])

    # The wheel, its axle's box before it.
    hub = at(402, 336, 2.62)
    spokes = helm(0.615, s)
    axle = M.turned([(0.0, 0.0), (0.13, 0.0), (0.14, 0.03), (0.14, 0.72), (0.0, 0.72)], s["dark"], 40, "drum")
    axle.matrix_world = Matrix.Translation(hub + Vector((0, 0.06, 0))) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    for y in (0.16, 0.66):
        M.soft(M.box((hub.x, hub.y + y, hub.z / 2 - 0.05), (0.22, 0.12, hub.z + 0.3), s["beam"]), 0.02)
    # Casks heaped beside it.
    cask = lambda r, long, col=(118, 92, 70): D.cask(r, long, col, s)  # noqa: E731
    o = cask(0.29, 0.74)
    o.matrix_world = Matrix.Translation(at(256, 292, 3.3)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    for px, py, d, turn in ((196, 384, 3.0, 24), (262, 392, 3.25, -8), (322, 388, 3.5, 12)):
        o = cask(0.33, 0.86, (128, 98, 72))
        o.matrix_world = Matrix.Translation(at(px, py, d)) @ Matrix.Rotation(math.radians(90 + turn), 4, "Z") @ Matrix.Rotation(math.radians(30 * turn), 4, "X")
    o = cask(0.34, 0.9, (150, 122, 92))
    o.matrix_world = Matrix.Translation(at(27, 202, 8.2)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    M.box((at(27, 202, 8.2).x - 0.4, 8.4, 0.55), (2.6, 1.0, 1.1), s["dark"])

    # The mast before us with a stave beside it, the yard, the ropes that sag under it.
    p = at(313, 184, 9.3)
    D.mast((p.x, p.y, 0), 0.31, 0.30, 12.0, s, (), ((4.0, 7), (0.9, 5)))
    M.box((p.x + 0.30, p.y - 0.18, 5.0), (0.14, 0.14, 12.0), s["beam"])
    D.spar(at(136, 32, 8.1), at(420, -26, 8.8), 0.17, 0.225, s, "mast", ((0.27, 9), (0.55, 4)))
    D.spar(at(116, 24, 8.0), at(148, 58, 8.2), 0.05, 0.05, s, "dark")
    tar = s["tarred"]
    for a, b, sag, r in (((165, 44, 8.1), (292, 34, 8.7), 0.20, 0.018), ((160, 50, 8.2), (290, 58, 8.8), 0.05, 0.015), ((146, 47, 8.1), (292, 14, 8.7), 0.0, 0.016), ((334, 14, 8.7), (500, -30, 9.6), 0.25, 0.022), ((336, 2, 8.7), (480, -40, 9.6), 0.22, 0.019)):
        D.rope(at(*a), at(*b), r, tar, sag)
    D.rope(at(358, -10, 9.0), at(361, 240, 9.0), 0.045, s["rope"])
    # Where the rail runs: along the right, the lanterns on their posts before and behind it.
    rail_ = [at(214, 238, 5.2), at(790, 270, 3.4)]
    for q in rail_:
        q.z = 0.0
    top = EYE - (at(214, 238, 5.2).z * 0 + (238 - 184) / T.FOCUS * 5.2)
    D.rail(rail_[0], rail_[1], top - 0.08, 15, s, 1.0, False)
    for px, py, d in ((201, 266, 5.0), (575, 292, 5.6)):
        q = at(px, py, d)
        D.lantern(q, 0.60, s, q.z, 3.0)
    q = at(160, 300, 11.0)
    D.lantern(q, 0.60, s, q.z, 4.0)

    # Farther masts in the mist; the thick one at the right has two platforms.
    for px, d, r0, key in ((104, 12.0, 0.21, "mast"), (242, 16.0, 0.26, "mast"), (510, 13.0, 0.31, "mast")):
        q = at(px, 184, d)
        D.mast((q.x, q.y, 0), r0, r0 * 0.95, 14.0, s, (), ((EYE + (184 - 60) / T.FOCUS * d, 6), (EYE + (184 - 18) / T.FOCUS * d, 12)))
    q = at(588, 184, 12.5)
    D.mast((q.x, q.y, 0), 0.86, 0.80, 14.0, dict(s, tower=D.weathered((84, 74, 68), "m_tower")), (3.0, 3.6), (), "tower")
    for row, r, thick in ((66, 1.14, 0.55), (128, 0.98, 0.62), (8, 1.0, 0.30)):
        z = EYE + (184 - row) / T.FOCUS * 12.5
        o = M.turned([(0.8, -thick / 2), (r * 0.94, -thick / 2), (r, -thick / 2 + 0.06), (r, thick / 2 - 0.06), (r * 0.94, thick / 2), (0.8, thick / 2)], s["dark"], 26, "top", False)
        o.location = (q.x, q.y, z)
        for k in range(26):
            a = math.tau * k / 26
            M.box((q.x + r * math.cos(a), q.y + r * math.sin(a), z), (0.09, 0.14, thick + 0.12), s["beam"], a)
    # The far side: two long beams with a net hung under them, boats under canvas, the bulwark.
    pale = Q.wood((172, 146, 118), "m_palebeam", "z", None, 0.4, 0.6, 0.3)
    s2 = dict(s, pale=pale)
    for a, b in (((104, 97), (520, 138)), ((104, 113), (520, 160))):
        D.spar(at(*a, 12.8), at(*b, 14.2), 0.075, 0.075, s2, "pale")
    n = 22
    p1 = V.Parts()
    for k in range(n):
        u0, u1, u2 = k / n, (k + 0.62) / n, (k + 1.3) / n
        for u, v in ((u0, u1), (u0, u2), (u2, u1)):
            a = at(110 + 400 * u, 115 + 46 * u, 12.9 + 1.3 * u)
            b = at(110 + 400 * min(v, 1), 205, 13.1 + 1.3 * v)
            p1.tube("r", [a, b], 0.012, 5)
    p1.done({"r": tar}, D.ID, {})
    canvas = Q.simple((150, 146, 142), 0.9, 0.1, "m_boatcover", 0.25, 5, 0.3)
    for px, py, d, long, high, turn in ((140, 218, 14.0, 2.1, 1.35, 10), (252, 212, 16.0, 2.4, 1.3, -6), (420, 226, 15.0, 3.2, 0.8, 4)):
        v, f = [], []
        for i in range(25):
            u = -1 + 2 * i / 24
            w = (1 - abs(u) ** 3.2) ** 0.55
            for j in range(13):
                a = math.pi * j / 12
                v.append((long / 2 * u, 0.62 * w * math.cos(a) * (0.75 + 0.25 * math.sin(a)), high * (0.35 + 0.65 * w) * math.sin(a) ** 0.8 * (1 if w > 0 else 0)))
        for i in range(24):
            for j in range(12):
                f.append((13 * i + j, 13 * i + j + 1, 13 * i + 14 + j, 13 * i + 13 + j))
        o = M.put(v, f, canvas, "boat", True)
        q = at(px, py, d)
        o.location, o.rotation_euler = q, (0, 0, math.radians(turn))
    M.box((0, 15.2, 0.62), (30, 0.3, 1.24), s["beam"])
    for px in range(100, 200, 13):
        q = at(px, 250, 11.6)
        D_ = D.baluster(0.62, s["rail"], 1.1)
        D_.location = (q.x, q.y, 0.62)
    M.box((at(150, 250, 11.6).x, 11.6, 1.28), (3.2, 0.16, 0.08), s["beam"])
    # The shrouds close at the left, whose ratlines slope, and those at the right; a stair's rail before the left ones.
    for px0, px1, r in ((-6, 0, 0.020), (4, 18, 0.016), (30, 34, 0.016), (52, 48, 0.026), (66, 63, 0.030), (90, 86, 0.018), (99, 96, 0.026), (117, 114, 0.030), (133, 116, 0.014)):
        D.rope(at(px0, -30, 4.4), at(px1 - 4, 400, 4.6), r, s["rope"] if r > 0.02 else tar)
    for a, b in (((131, 19), (-20, 44)), ((126, 66), (-20, 101)), ((121, 124), (-20, 163)), ((118, 164), (-20, 206)), ((116, 205), (-20, 250))):
        D.rope(at(*a, 4.4), at(*b, 4.1), 0.013, tar, 0.02)
    a, b, c, d = at(655, 235, 8.0), at(760, 235, 7.0), at(650, -40, 7.0), at(556, -40, 8.0)
    D.net(a, b, c, d, 6, 20, 0.014, tar)
    a, b, c, d = at(548, 240, 9.0), at(560, 240, 9.0), at(544, -40, 8.6), at(526, -40, 8.6)
    D.net(a, b, c, d, 2, 16, 0.013, tar)
    a, b, c, d = at(352, 232, 9.6), at(436, 232, 9.6), at(414, -40, 8.8), at(340, -40, 8.8)
    D.net(a, b, c, d, 3, 13, 0.011, tar)
    a, b, c, d = at(484, 214, 10.6), at(491, 214, 10.6), at(500, 30, 10.6), at(494, 30, 10.6)
    D.net(a, b, c, d, 1, 22, 0.012, tar)
    a, b = at(-30, 232, 3.9), at(128, 358, 3.3)
    D.spar(a, b, 0.05, 0.05, s, "dark")
    for k in range(5):
        q = a.lerp(b, 0.12 + 0.17 * k)
        o = D.baluster(0.80, s["rail"], 0.9)
        o.location = q - Vector((0, 0, 0.85))

    # The dead.
    over = D.Fighter("kerchief", 1.78, None)
    y0 = at(250, 2, 8.45)
    over.lay({"spine": (56, 0, 0), "chest": (30, 0, 0), "neck": (18, 0, 0), "head": (10, 0, 14), "arm.L": (128, -46, 0), "fore.L": (12, 0, 0), "arm.R": (136, -30, 0), "fore.R": (8, 0, 0), "thigh.L": (20, 2, 0), "thigh.R": (12, 0, 0), "shin.L": (-24, 0, 0), "shin.R": (-12, 0, 0)},
             Matrix.Translation(y0 + Vector((0.0, 0.10, 0.12))) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(44), 4, "Y") @ Matrix.Translation((0, 0, -0.55 * 1.78)))
    hung = D.Fighter("young", 1.78, None, dusky)
    hang = {"thigh.L": (4, 4, 0), "shin.L": (-4, 0, 0), "foot.L": (-55, 0, 0), "thigh.R": (18, 74, 0), "shin.R": (-26, 0, 0), "foot.R": (-10, 0, 0), "arm.L": (168, -46, 0), "fore.L": (12, 0, 0), "arm.R": (172, -42, 0), "fore.R": (8, 0, 0), "head": (-10, 0, 14), "spine": (-4, 0, 0)}
    hung.person.rig.pose(hang, False)
    rig = hung.person.rig
    toe = Vector((rig.where("foot.L") @ np.append(rig.joint["foot.L"], 1.0))[:3]) * 1.78
    knot = at(456, 22, 7.9)
    line = D.rope((0, 0, 0), (0, 0, 6), 0.013, tar)

    IS.overcast((134, 147, 184), (156, 170, 204), (214, 226, 240), (150, 162, 194), 0.48)
    M.sun(215, 38, 2.0, (255, 238, 214), 9)
    mist = IS.Mist((78, 85, 102), (112, 122, 144), 1.5, cam, 0.85, 0.34, (5.0, 26.0)).over()

    def animate(f):
        t = f / RATE
        k = (f - 886) / 60
        T.aim(cam, (0, 0, EYE), 6.1 * k, -0.45 * k)
        turn = 2.2 * math.sin(0.55 * t + 0.6)
        for o in spokes:
            o.matrix_world = Matrix.Translation(hub) @ Matrix.Rotation(math.radians(turn), 4, "Y") @ Matrix([list(o["home"])[4 * i:4 * i + 4] for i in range(4)])
        swing = Matrix.Translation(knot + Vector((0, 0, 4))) @ Matrix.Rotation(math.radians(1.6 * math.sin(1.1 * t)), 4, "Y") @ Matrix.Translation((0, 0, -4))
        for o in line:
            o.matrix_world = swing
        hung.lay(hang, swing @ Matrix.Rotation(math.radians(6 * math.sin(0.5 * t + 1.0)), 4, "Z") @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Rotation(math.radians(100), 4, "Z") @ Matrix.Translation(-toe))
        mist.set(t, 0.13)
        return cam
    return animate
