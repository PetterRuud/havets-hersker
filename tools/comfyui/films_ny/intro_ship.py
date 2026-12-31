"""The great deck of the intro (intro_films.py): by night, when men come swinging over on ropes and the eye goes past a skeleton that
is tied to a boom (359 to 485), and the same deck in the morning, the eye sinking along the skeleton (1009 to 1135).

Both are one place and one eye. By night it goes 3.5 m to the left, 5.35 m over the deck, and keeps the great mast in the middle;
by day it stands where it met the skeleton and sinks a metre while it turns. The skeleton is found from two of the day's views,
the rest from how far things shift against the mast by night (notes/ghidra/films.md, "INTRO"). The deck is z 0 and the mast
stands at (0, 9.7)."""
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
import rank_sets as R
import sail_ships as V
import ship_kit as K
from film_kit import path, shake, smooth

SAMPLES = {"night_deck": 128, "day_deck": 128}
RATE = 12.0
MAST = Vector((0.0, 9.7, 0.0))
# By night: how far to the right the eye is, and where in the picture it has the mast.
ACROSS = [(359, 1.90), (380, 1.42), (400, 0.95), (412, 0.55), (421, 0.185), (428, -0.09), (435, -0.32), (452, -0.80), (470, -1.28), (485, -1.62)]
HOLDS = [(359, 313.0), (394, 309.0), (420, 303.0), (452, 296.0), (485, 286.0)]
# By day: how high, how far turned to the right, how far tipped up.
DAY = [(1009, (5.5, -10.1, -10.6)), (1055, (5.13, -6.2, -7.5)), (1100, (4.77, -1.6, -4.4)), (1135, (4.6, 0.23, -2.85))]


def night_eye(cam, f):
    c = path(ACROSS, f)
    yaw = math.degrees(math.atan2(-c, MAST.y) - math.atan((path(HOLDS, f) - 320) / T.FOCUS))
    T.aim(cam, (c, 0, 5.35), yaw, -8.8)
    return cam


def day_eye(cam, f):
    high, yaw, tip = path(DAY, f)
    T.aim(cam, (0.35, 0, high), yaw, tip)
    return cam


# --- The deck -----------------------------------------------------------------------------------------------

def great_deck(cam, day):
    s = D.stuffs((96, 70, 54), mast=(122, 114, 106)) if day else D.stuffs((78, 52, 37), mast=(126, 128, 134))
    rnd = random.Random(7)
    D.planks(-13, 14, 1.0, 34, s["floor"])
    # The great mast with its broad band, its yard in two arms that go back from it, the loops of the foot-ropes.
    D.mast(MAST, 0.52, 0.50, 16.0, s, (3.82, 4.32), ((3.92, 9),))
    for tip, r in (((-6.9, 14.6, 5.45), 0.17), ((5.0, 15.2, 5.45), 0.17)):
        a = Vector((0, 9.75, 6.12))
        b = Vector(tip)
        D.spar(a, b, 0.24, r, s, "mast", ((0.35, 4), (0.62, 4), (0.95, 3)))
        for k0, k1 in ((0.10, 0.36), (0.36, 0.63), (0.63, 0.95)):
            D.rope(a.lerp(b, k0) - Vector((0, 0, 0.18)), a.lerp(b, k1) - Vector((0, 0, 0.16)), 0.018, s["tarred"], 0.42 * (k1 - k0) / 0.3)
    # The second mast, a heap of shot at its foot.
    foot = Vector((2.7, 19.5, 0))
    D.mast(foot, 0.30, 0.27, 14.0, s, (2.0, 4.6), ((2.2, 6),))
    shot = M.turned([(0.13 * math.sin(k), -0.13 * math.cos(k)) for k in np.linspace(0, math.pi, 9)], s["iron"], 14, "shot")
    shot.hide_render = True
    for row, n in enumerate((8, 7, 6, 5, 4)):
        for i in range(n):
            for j in range(3):
                M.again(shot, foot + Vector(((i - (n - 1) / 2) * 0.265, -0.55 - 0.23 * (2 - j) + 0.10 * row, 0.13 + 0.21 * row))).hide_render = False
    # The upper deck behind: its front of boards, the beam, the rail, the stairs, a lantern, cases heaped up there.
    wall = Q.wood((112, 80, 56), "m_front", "x", (0.42, "z"), 0.45, 0.6, 0.3, 0.9, 0.05)
    M.box((2.75, 26.95, 2.0), (17.5, 0.2, 4.0), wall)
    M.box((2.75, 26.75, 4.08), (17.7, 0.6, 0.22), s["dark"])
    for x in np.arange(-5.8, 11.6, 1.7):
        M.box((x, 26.80, 2.0), (0.16, 0.16, 4.0), s["beam"])
    M.box((2.75, 32, 4.1), (17.5, 10, 0.1), s["floor"])
    D.rail((-5.9, 26.75, 4.2), (7.2, 26.75, 4.2), 0.72, 34, s, 1.0, False)
    step = Q.wood((134, 96, 66), "m_step", "x", None, 0.4, 0.55, 0.3)
    for x0, x1 in ((-0.9, 1.7),):
        for k in range(12):
            M.box(((x0 + x1) / 2, 22.4 + 0.37 * k, 0.16 + 0.34 * k), (x1 - x0, 0.36, 0.06), step)
        for x in (x0 - 0.05, x1 + 0.05):
            M.bar((x, 22.2, 0.35), (x, 26.6, 4.35), 0.12, s["beam"])
    D.lantern((-2.4, 26.5, 2.6), 0.62, s, 0.0, 10.0 if day else 26.0)
    M.turned([(0.10, 0), (0.10, 2.2), (0.13, 2.25), (0.13, 3.9), (0.42, 4.0), (0.46, 4.25), (0.44, 4.5), (0.36, 4.6), (0.40, 4.7), (0.34, 4.95), (0.0, 5.0)], s["beam"], 20, "belfry").location = (1.75, 23.2, 0.2)
    c = D.Crates(((176, 136, 96), (156, 120, 86), (186, 142, 94)) if day else ((150, 124, 98), (134, 110, 88), (160, 128, 92)), 9, 0.15)
    for x, y, z, w in ((8.4, 28.2, 4.15, 1.15), (9.7, 28.3, 4.15, 1.2), (7.2, 28.5, 4.15, 0.9), (9.0, 28.3, 5.3, 1.2), (8.9, 28.3, 6.35, 0.7)):
        c.put((x, y, z), (w, 1.0, 1.1 if z < 6 else 0.6), rnd.uniform(-6, 6), rnd.randrange(3))
    # The ship's sides: the far part of the left one, open rails at the right.
    a, b = Vector((-10.6, 18.0, 0)), Vector((-9.2, 34.0, 0))
    D.rail(a, b, 1.0, 34, s, 1.0, False)
    M.box((-11.4, 11, 0.5), (0.25, 14, 1.0), s["dark"])
    for z in (2.6, 3.1, 3.6, 4.1):
        M.box((11.6, 17.5, z), (0.10, 19, 0.17), s["beam"])
    for y in np.arange(9, 28, 2.4):
        M.box((11.7, y, 2.2), (0.18, 0.18, 4.4), s["dark"])
    # Shrouds at both sides and from the masts to the upper deck.
    thin = s["tarred"]
    D.net((-10.4, 23, 0.9), (-7.9, 26, 0.9), (-6.6, 23.0, 13.0), (-7.2, 22.6, 13.0), 9, 40, 0.017, thin)
    D.net((-5.4, 26.6, 4.4), (-1.0, 26.6, 4.4), (0.6, 21.0, 13.5), (0.1, 21.0, 13.5), 9, 34, 0.017, thin)
    D.net((2.2, 26.6, 4.4), (4.6, 26.6, 4.4), (2.95, 19.9, 12.5), (2.6, 19.9, 12.5), 8, 30, 0.017, thin)
    D.net((11.6, 21, 4.3), (11.4, 26, 4.3), (8.6, 24.5, 15.0), (8.4, 23.2, 15.0), 8, 36, 0.017, thin)
    D.net((3.7, 11.6, 0.4), (4.9, 12.4, 0.4), (2.9, 19.0, 9.6), (2.65, 19.0, 9.6), 6, 34, 0.015, thin)

    # Cases: the high stack at the left, the pyramid behind the mast, the long stack at the right, the heap near us.
    def pile(x, y, wide, deep, high, tiers, turn=0.0, slip=0.10):
        for k, n in enumerate(tiers):
            for i in range(n):
                c.put((x + (i - (n - 1) / 2) * wide * 1.03 + rnd.uniform(-slip, slip), y + rnd.uniform(-slip, slip), k * high), (wide, deep, high), turn + rnd.uniform(-5, 5), rnd.randrange(3))
    pile(-6.4, 11.0, 1.35, 1.2, 0.88, (3, 2, 2))
    c.put((-5.0, 9.6, 0), (1.3, 1.1, 0.75), 14, 2)
    pile(-3.8, 21.0, 1.25, 1.2, 1.18, (3, 2, 2))
    for k, (x0, n) in enumerate(((5.0, 4), (5.5, 4), (5.9, 3), (6.1, 3))):
        for i in range(n):
            c.put((x0 + 0.62 + i * 1.27, 23.6 + 0.35 * k, 0.86 * k), (1.22, 1.3, 0.83), rnd.uniform(-2, 2), 2)
    pile(3.9, 11.2, 1.15, 1.1, 0.82, (3, 2), 4)
    pile(6.6, 11.0, 1.2, 1.15, 0.92, (2, 2, 2), -8)
    pile(5.2, 14.6, 1.1, 1.1, 0.95, (3, 2), 6)
    if day:
        pile(6.4, 11.7, 1.25, 1.2, 0.92, (3, 3, 3, 2), -4)
        pile(-7.6, 13.4, 1.3, 1.2, 0.95, (3, 3, 2), 8)
        pile(-6.2, 16.8, 1.2, 1.2, 1.0, (3, 2, 2), 4)
        c.put((-2.35, 17.8, 0), (1.1, 1.1, 1.05), 12, 2)
    # Casks heaped round the mast's foot, some lying about.
    k = [D.cask(0.36, 0.95, col, s) for col in ((126, 108, 88), (104, 88, 72))]
    for o in k:
        o.hide_render = True
    for tier, spots in enumerate((((-1.6, 8.9), (-0.85, 8.75), (-0.1, 8.7), (0.65, 8.75), (1.4, 8.95), (-1.25, 9.6), (1.15, 9.6), (2.1, 9.3)), ((-0.85, 8.95), (-0.12, 8.85), (0.62, 8.9), (-1.2, 9.5), (1.1, 9.4)), () if day else ((-0.45, 9.0), (0.28, 8.95)))):
        for x, y in spots:
            o = M.again(k[rnd.randrange(2)], (x + rnd.uniform(-0.04, 0.04), y, 0.475 + 0.96 * tier))
            o.rotation_euler = (0, math.pi / 2, rnd.uniform(0, 6))
    if day:
        for x, y, a_, up in ((-0.9, 12.6, 8, 0), (0.1, 12.2, 70, 1), (0.8, 12.9, 0, 1), (1.7, 13.6, 30, 0), (2.8, 12.4, 100, 0), (-2.2, 14.2, 40, 0), (4.6, 17.0, 20, 0)):
            o = M.again(k[rnd.randrange(2)], (x, y, 0.475 if up else 0.36))
            o.rotation_euler = (0, math.pi / 2 if up else 0, math.radians(a_))
        for i in range(26):                             # broken boards
            o = M.box((rnd.uniform(-3, 5), rnd.uniform(11.5, 18), 0.05), (rnd.uniform(0.3, 1.1), 0.14, 0.03), s["beam"], (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.2, 0.2), rnd.uniform(0, 3)))
    # Another ship's mast, far off at the left.
    if not day:
        D.mast((-14.4, 45.0, 0), 0.36, 0.30, 10.6, s)
        D.spar((-26, 45, 7.6), (-2, 45, 11.0), 0.12, 0.12, s)
    # Ropes that hang close before us at the right.
    for x, y in ((1.27, 4.6), (1.67, 4.7), (1.87, 4.6)):
        D.rope((x + 0.03, y, 11.0), (x - 0.05, y, 0.0), 0.028, s["rope"])
    return s


def hung(s):
    """The boom that slants past us and the skeleton that is tied to it by its wrists; ropes run from the boom up to the rigging."""
    way = Vector((0.015, 0.75, -0.66)).normalized()
    low = Vector((-0.12, 2.06, 4.52))
    bark = D.weathered((100, 86, 76), "m_boom", 2.6)
    s = dict(s, boom=bark)
    D.spar(low - way * 3.4, low + way * 4.2, 0.155, 0.165, s, "boom", ((0.16, 3), (0.42, 4), (0.63, 3), (0.80, 4)))
    knot = low - way * 0.72 + Vector((0.12, 0, 0.05))
    cam = bpy.context.scene.camera
    was = cam.matrix_world.copy()
    day_eye(cam, 1009)
    for px, d in ((236, 5.5), (264, 6.0), (300, 6.5), (450, 7.0)):
        far = T.seen(cam, px, -20, d)
        D.rope(knot, knot + (far - knot) * 1.8, 0.024, s["rope"])
    cam.matrix_world = was
    tall = 1.38
    bones = EP.Actor(EP.Person("skeleton", tall, None, 0.7))
    pose = {"arm.L": (172, -14, 0), "fore.L": (14, 0, 0), "arm.R": (176, -12, 0), "fore.R": (8, 0, 0), "head": (22, 6, 10), "neck": (10, 0, 0), "chest": (4, 0, 0), "thigh.L": (4, 1, 0), "shin.L": (-8, 0, 0), "thigh.R": (-4, 0, 0), "shin.R": (-5, 0, 0),
            "foot.L": (-62, 0, 0), "foot.R": (-66, 0, 0)}
    bones.person.into(bones.o.data, pose, False)
    up = Vector((0.07, -0.73, 0.68)).normalized()
    front = (Vector((0, -1, 0)) - up * up.dot(Vector((0, -1, 0)))).normalized() * 1.0
    if front.z > 0:
        front = -front
    side = up.cross(front)
    hips = Vector((-0.11, 1.03, 5.06))
    m = Matrix((front, side, up)).transposed().to_4x4()
    bones.o.matrix_world = Matrix.Translation(hips) @ m @ Matrix.Translation((0, 0, -0.50 * tall))
    # What it is tied with: round the wrists, and an end that hangs in a loop below its feet.
    foot = Vector((-0.10, 1.56, 4.72))
    p = V.Parts()
    p.tube("r", [foot + Vector(q) for q in ((0.02, -0.05, 0.10), (0.0, 0.0, -0.08), (0.015, 0.05, -0.26), (0.05, 0.09, -0.36), (0.10, 0.10, -0.33), (0.12, 0.14, -0.10), (0.11, 0.18, 0.12))], 0.017, 10)
    p.done({"r": s["rope"]}, D.ID, {})
    D.rope(foot + Vector((0.10, 0.12, 0.0)), foot + Vector((0.16, 0.5, -2.6)), 0.014, s["rope"])
    return bones


class Swinger:
    """One who comes over on a rope, hanging by both hands; to() says where in the picture his hands are and how far off."""

    HANG = {"arm.R": (158, -16, 0), "fore.R": (28, 0, 0), "arm.L": (166, -16, 0), "fore.L": (22, 0, 0), "head": (-10, 0, 0), "spine": (-6, 0, 0)}

    def __init__(self, name, tall, s, dye=None, keys=(), legs=0.0, hang=None, over=False):
        """hang is another way to hold on; over is for one who swings over us, his legs flung apart as he comes near."""
        self.hang, self.over = hang or self.HANG, over
        self.man = D.Fighter(name, tall, None, dye)
        self.keys, self.legs = keys, legs
        self.rope = D.rope((0, 0, -1.4), (0, 0, 11), 0.022, s["rope"])
        self.name = name

    def set(self, cam, f):
        fs = [k[0] for k in self.keys]
        here = fs[0] <= f <= fs[-1]
        self.man.show(here)
        for o in self.rope:
            o.hide_render = not here
        if not here:
            return
        px, py, d, yaw, lean = path(self.keys, f)
        t = f / RATE
        kick = 0.5 + 0.5 * math.sin(3.4 * t + self.legs)
        do = dict(self.hang)
        do.update({"thigh.R": (18 + 50 * kick, -8, 0), "shin.R": (-30 - 40 * kick, 0, 0), "thigh.L": (52 - 40 * kick, -8, 0), "shin.L": (-62 + 30 * kick, 0, 0), "foot.R": (-20, 0, 0), "foot.L": (-24, 0, 0)})
        if self.over:
            k = smooth((5.0 - d) / 2.6)
            for q, a, b in (("R", 40, -74), ("L", 14, -52)):
                (x, y, z), (u, v, w) = do["thigh." + q], do["shin." + q]
                do["thigh." + q], do["shin." + q] = (x + (a - x) * k, y + 26 * k, z), (u + (b - u) * k, v, w)
        rig = self.man.person.rig
        rig.pose(do, False)
        tall = self.man.person.tall
        hold = sum((Vector((rig.where("hand." + q) @ np.append((rig.joint["hand." + q] + rig.end["hand." + q]) / 2, 1.0))[:3]) for q in "LR"), Vector()) / 2 * tall
        at = T.seen(cam, px, py, d)
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        self.man.lay(do, m @ Matrix.Translation(-hold))
        for o in self.rope:
            o.matrix_world = m


# --- night_deck, 359..485 -----------------------------------------------------------------------------------

def night_deck():
    cam = T.camera()
    cam.data.clip_start = 0.02
    night_eye(cam, 359)
    s = great_deck(cam, False)
    hung(s)
    # Ropes close before us, read off the first and the last picture.
    dark = s["tarred"]
    for f, columns in ((359, ((22, 3.3), (70, 2.9), (110, 3.4), (152, 3.0), (446, 2.6), (521, 3.0), (557, 2.7))), (480, ((62, 2.4), (140, 3.0), (152, 3.3), (229, 2.9), (287, 3.2)))):
        night_eye(cam, f)
        for px, d in columns:
            p = T.seen(cam, px, 184, d)
            D.rope((p.x + 0.02, p.y, 9.5), (p.x - 0.03, p.y, 0.2), 0.02 if d > 2.5 else 0.03, dark)
    night_eye(cam, 480)
    a, b, c, d = (T.seen(cam, *q) for q in ((-60, 420, 3.6), (190, 420, 4.4), (200, -60, 4.4), (20, -60, 3.6)))
    D.net(a, b, c, d, 6, 17, 0.010, Q.simple((96, 92, 90), 0.8, 0.2, "m_paleropes", 0.3, 40))
    night_eye(cam, 359)
    g = lambda px, py: T.ground(cam, px, py)  # noqa: E731
    p = [g(141, 352), g(140, 303), g(196, 296), g(383, 318), g(478, 224), g(505, 222), g(528, 226)]

    men = [D.Fighter("young", 1.78, dye=D.green), D.Fighter("kerchief"), D.Fighter("bald", 1.80, dye=D.pale), D.Fighter("kerchief"), D.Fighter("bald", 1.80), D.Fighter("young", 1.78), D.Fighter("kerchief")]
    # He who comes over in a blue shirt, one in the dark behind him, and two who slide down with their backs to us.
    over = [Swinger("sailor", 1.78, s, None, [(355, (255, 20, 4.6, 60, 14)), (359, (262, 30, 5.4, 55, 12)), (365, (252, 78, 7.6, 50, 4)), (371, (290, 100, 10.5, 40, -6)), (377, (392, 96, 15.0, 30, -12)), (382, (470, 70, 19.0, 30, -14))], 0.5),
            Swinger("kerchief", 1.78, s, None, [(355, (240, -90, 6.0, 40, 8)), (359, (322, -26, 8.0, 40, 2)), (365, (438, 8, 13.0, 30, -8)), (374, (598, 24, 21.0, 30, -12)), (378, (670, 20, 25.0, 30, -14))], 2.0),
            Swinger("bald", 1.80, s, D.green, [(368, (120, -200, 6.4, 80, 8)), (371, (150, -120, 6.6, 82, 6)), (377, (162, -12, 7.0, 86, 3)), (383, (193, 92, 7.6, 90, 0)), (389, (232, 182, 8.0, 94, -2)), (395, (246, 296, 8.2, 96, -3)), (399, (252, 372, 8.4, 98, -3))], 1.0),
            Swinger("bald", 1.80, s, D.green, [(383, (270, -150, 6.8, 70, 8)), (386, (276, -76, 7.0, 72, 6)), (392, (308, 20, 7.4, 78, 3)), (398, (346, 124, 7.8, 84, -2)), (404, (386, 208, 8.0, 88, -4)), (410, (420, 304, 8.2, 92, -4)), (414, (438, 380, 8.4, 92, -4))], 3.0)]

    time = D.murk((12, 14, 17), (58, 63, 70), 0.13, 1.7, (92, 106, 134))
    lights = night_lights()

    def animate(f):
        t = f / RATE
        time.default_value = t * 1.6
        night_eye(cam, f)
        sway = lambda k, seed: 0.5 + 0.5 * math.sin(k * t + seed)  # noqa: E731
        men[0].set(EP.between(D.LOW, dict(D.LOW, **{"arm.R": (120, 10, 0), "fore.R": (70, 0, 0)}), sway(4.4, 0.4)), p[0], 96 + 8 * sway(2, 1))
        men[1].set(EP.between(D.GUARD, D.LUNGE, sway(4.8, 1.2)), p[1], 18)
        men[2].set(EP.between(D.HIGH, D.GUARD, sway(4.8, 1.6)), p[2], 196)
        men[3].set(EP.between(D.STAND, D.GUARD, sway(1.8, 0.2)), p[3], -70)
        men[4].set(EP.between(D.GUARD, D.LUNGE, sway(5.2, 2.0)), p[4], 10)
        men[5].set(EP.between(D.HIGH, D.GUARD, sway(5.2, 2.4)), p[5] + Vector((0.4, 0, 0)), 188)
        men[6].set(EP.between(D.STAND, D.HIGH, sway(3.1, 4.0)), p[6] + Vector((0.6, 1.0, 0)), 200)
        for q in over:
            q.set(cam, f)
        for k, (d, e) in enumerate(lights):
            d.energy = e * (1 + 0.16 * shake(t, 3 + k, 5.0) + 0.08 * shake(t, 13 + k, 11.0))
        return cam
    return animate


def night_lights():
    """Fires we do not see: at the left stack, behind the pyramid, on the floor at the right, before the stairs. The rest is moon."""
    warm = []
    for at, to, energy, size, colour, spread in (
            ((-4.7, 9.8, 4.6), (-5.6, 11.6, 0.6), 190.0, 0.5, (255, 190, 104), 110),
            ((-3.6, 17.6, 4.6), (-3.8, 21.0, 1.2), 190.0, 0.4, (255, 176, 96), 100),
            ((5.2, 19.6, 4.4), (5.4, 23.0, 0.6), 420.0, 0.5, (255, 186, 100), 110),
            ((-0.4, 22.0, 3.6), (0.0, 27.0, 2.2), 130.0, 0.4, (255, 166, 88), 130),
            ((5.4, 7.6, 4.4), (5.0, 11.4, 0.9), 60.0, 0.5, (255, 196, 160), 80),
            ((-1.5, 6.4, 4.6), (0.0, 9.0, 1.0), 34.0, 0.4, (255, 204, 168), 70)):
        o = R.lamp(at, to, energy, (size, size), colour, spread)
        warm.append((o.data, energy))
    R.lamp((-6.0, 3.0, 10.5), (0, 9.7, 5.6), 170.0, (1.2, 1.2), (176, 186, 204), 50)
    R.lamp((-3.0, -1.5, 7.5), (-0.2, 1.2, 5.0), 11.0, (1.2, 1.2), (160, 176, 196), 60)
    R.lamp((7.0, 2.0, 12.0), (2, 14, 3), 170.0, (2.5, 2.5), (150, 172, 208), 100)
    return warm


# --- day_deck, 1009..1135 -----------------------------------------------------------------------------------

def day_deck():
    cam = T.camera()
    cam.data.clip_start = 0.02
    day_eye(cam, 1009)
    s = great_deck(cam, True)
    hung(s)
    IS.overcast((138, 150, 188), (158, 171, 206), (212, 226, 242), (156, 168, 200), 0.50)
    M.sun(150, 40, 2.1, (255, 236, 212), 8)
    mist = IS.Mist((56, 58, 70), (84, 88, 104), 1.2, cam, 0.9, 0.55, (8.0, 40.0)).over(("m_boom",))

    def animate(f):
        day_eye(cam, f)
        mist.set(f / RATE, 0.26)
        return cam
    return animate
