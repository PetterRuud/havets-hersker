"""The boarding of the intro (intro_films.py): along the other ship's side from her stern to her waist among men on ropes (135 to
174), the men come at us (175 to 203), past two great blocks (204 to 237), and high up in the rigging with her below (238 to 266).

Her side is a wall at y = W, x runs along it from the stern to the bow, and z is measured from where the eye is at 135. What is
known of it was read off the original's frames with the eye's way solved from two depths at once (notes/ghidra/films.md)."""
import math
import random

import bpy
from mathutils import Matrix, Vector

import end_town as T
import intro_deck as D
import intro_ship as SH
import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import ship_kit as K
from film_kit import path, shake, smooth

SAMPLES = {"boarding": 128, "comers": 128, "blocks": 128, "aloft": 128}
RATE = 12.0
W = 9.0
FOCUS = 622.2
ID = Matrix.Identity(4)
# The head of her waist: a moulding that dips and climbs again (x, z).
SHEER = [(11.8, 0.43), (12.05, 0.10), (12.3, -0.35), (12.5, -0.58), (12.76, -0.72), (13.4, -0.70), (14.4, -0.42), (15.15, -0.12), (15.5, 0.06), (15.75, 0.36), (15.95, 0.62), (16.3, 0.82), (16.8, 1.05), (17.25, 1.34), (17.65, 1.78), (17.95, 2.3), (18.15, 2.9), (18.25, 3.6)]


# How they hold on who are seen from before: the arms beside the head, one hand over the other.
FRONT = {"arm.R": (178, -27, 0), "fore.R": (6, 0, 0), "arm.L": (170, -30, 0), "fore.L": (20, 0, 0), "head": (4, 0, 0), "spine": (-4, 0, 0)}
# And he who slides on his rope with bent arms, holding it before his chest.
BEFORE = {"arm.R": (96, -22, 0), "fore.R": (26, 0, 0), "arm.L": (66, -22, 0), "fore.L": (52, 0, 0), "head": (-6, 0, 0), "spine": (4, 0, 0)}


def paints():
    s = D.stuffs((84, 58, 46), "x", (118, 122, 134))
    s.update({
        "gilt": Q.wood((160, 140, 84), "m_gilt", "x", None, 0.35, 0.55, 0.3, 0.8),
        "cap": Q.wood((108, 120, 146), "m_cap", "x", None, 0.35, 0.6, 0.25, 0.8),
        "side": Q.wood((100, 100, 108), "m_side", "x", (0.23, "z"), 0.5, 0.5, 0.35, 0.9, 0.04, 0.55),
        "low": Q.wood((78, 52, 44), "m_low", "x", (0.23, "z"), 0.5, 0.5, 0.35, 0.9, 0.04, 0.55),
        "black": Q.wood((38, 36, 38), "m_black", "x", (0.27, "z"), 0.5, 0.5, 0.35, 0.9, 0.04, 0.55),
        "orange": Q.wood((196, 122, 78), "m_orange", "z", None, 0.4, 0.55, 0.3, 0.9),
        "glass": Q.simple((22, 26, 32), 0.12, 0.6, "m_sternglass", 0.1, 4),
        "shell": Q.wood((122, 128, 128), "m_shell", "x", None, 0.4, 0.5, 0.35, 0.7),
        "steel": Q.metal((132, 140, 146), 0.42, "m_steel", 0.35, 16, (84, 74, 72)),
        "ball": Q.simple((92, 92, 96), 0.5, 0.35, "m_ball", 0.4, 12),
        "served": Q.simple((122, 108, 92), 0.9, 0.12, "m_served", 0.5, 60)})
    return s


def strip(points, up, out, material, y=W, name="moulding"):
    """A moulding along points (x, z) of the side: up is (below, above) each point, out how far it stands off."""
    p, f = [], []
    for x, z in points:
        p += [(x, y + 0.03, z + up[0]), (x, y - out * 0.7, z + up[0]), (x, y - out, z + up[0] * 0.5 + up[1] * 0.5), (x, y - out * 0.7, z + up[1]), (x, y + 0.03, z + up[1])]
    for i in range(len(points) - 1):
        f += [(5 * i + k, 5 * i + 5 + k, 5 * i + 6 + k, 5 * i + 1 + k) for k in range(4)]
    n = 5 * (len(points) - 1)
    return M.put(p, f + [(4, 3, 2, 1, 0), (n, n + 1, n + 2, n + 3, n + 4)], material, name)


def wall(top, low, material, y=W):
    """The side under a line of points (x, z), down to low(x)."""
    p = [(x, y, z) for x, z in top] + [(x, y, low(x)) for x, _ in top]
    n = len(top)
    return M.put(p, [(i + 1, i, n + i, n + i + 1) for i in range(n - 1)], material, "side")


def louvre(x0, x1, z0, z1, s, slope=0.0, y=W):
    """A framed panel of leaning slats."""
    at = lambda x, z: z + slope * (x - x0)  # noqa: E731
    M.put([(x0, y - 0.01, z0), (x1, y - 0.01, at(x1, z0)), (x1, y - 0.01, at(x1, z1)), (x0, y - 0.01, z1)], [(0, 1, 2, 3)], s["dark"], "panel")
    for z in (z0, z1):
        strip([(x0, z), (x1, at(x1, z))], (-0.03, 0.03), 0.07, s["gilt"], y)
    n = max(3, round((x1 - x0) / 0.105))
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        o = M.box((x, y - 0.03, at(x, (z0 + z1) / 2)), (0.05 if 0 < k < n else 0.08, 0.055, z1 - z0), s["gilt"])
        o.rotation_euler = (0, 0, math.radians(24 if 0 < k < n else 0))


def stern_window(x, z, s, wide=0.86, high=1.15, y=W):
    """A round-headed window with its bars between two carved posts."""
    r = wide / 2
    head = [(r * math.cos(a), high - r + r * math.sin(a)) for a in (math.pi * k / 14 for k in range(15))]
    line = [(r, 0.0)] + head + [(-r, 0.0)]
    M.put([(x + a, y - 0.01, z + b) for a, b in line], [tuple(range(len(line)))[::-1]], s["glass"], "glass")
    p = V.Parts()
    p.tube("g", [(x + a * 1.06, y - 0.05, z + b * 1.03) for a, b in line], 0.055, 8)
    p.tube("g", [(x + a * 1.24, y - 0.04, z + b * 1.10) for a, b in line], 0.045, 8)
    for q in (-r / 3, r / 3):
        p.tube("d", [(x + q, y - 0.03, z), (x + q, y - 0.03, z + high - 0.05)], 0.014, 6)
    for k in (0.25, 0.5, 0.75):
        p.tube("d", [(x - r, y - 0.03, z + high * k), (x + r, y - 0.03, z + high * k)], 0.014, 6)
    p.done({"g": s["gilt"], "d": s["dark"]}, ID, {})
    for q in (-1, 1):
        o = D.baluster(high * 0.92, s["gilt"], 1.5)
        o.location = (x + q * r * 1.55, y - 0.08, z - 0.05)
        o = D.baluster(0.20, s["gilt"], 1.5)
        o.location = (x + q * r * 1.55, y - 0.08, z + high * 0.92)
    strip([(x - r * 1.9, z - 0.06), (x + r * 1.9, z - 0.06)], (-0.06, 0.05), 0.14, s["gilt"], y)


def shield(x, z, s, y=W):
    """A gun port with a round carved shield before it."""
    M.box((x, y - 0.02, z), (0.66, 0.06, 0.92), s["dark"])
    for a, b in (((-0.38, -0.5), (0.38, -0.5)), ((-0.38, 0.5), (0.38, 0.5))):
        strip([(x + a[0], z + a[1]), (x + b[0], z + b[1])], (-0.06, 0.06), 0.10, s["gilt"], y)
    for q in (-0.36, 0.36):
        M.box((x + q, y - 0.05, z), (0.09, 0.10, 1.0), s["gilt"])
    o = M.turned([(0.001, 0.12), (0.06, 0.115), (0.08, 0.07), (0.17, 0.07), (0.20, 0.10), (0.24, 0.10), (0.27, 0.04), (0.27, 0.0)], s["gilt"], 32, "shield")
    o.matrix_world = Matrix.Translation((x, y - 0.05, z)) @ Matrix.Rotation(math.radians(90), 4, "X")


def waist_side(s, fall=0.0):
    """Her waist from the pillar at 11.8 to the dark bulge of her bow at 18.3; fall leans the whole towards the bow."""
    lean = lambda x: -fall * (x - 14.4)  # noqa: E731
    top = [(x, z + lean(x)) for x, z in SHEER]
    second = lambda x: -2.10 + 0.105 * (x - 12.8) + lean(x)  # noqa: E731
    wall([(x, z) for x, z in top ], lambda x: second(x) - 0.2, s["side"])
    wall([(11.0, second(11.0) - 0.2), (19.0, second(19.0) - 0.2)], lambda x: -9.0, s["low"])
    strip(top, (-0.20, -0.02), 0.13, s["gilt"])
    strip(top, (-0.02, 0.10), 0.20, s["cap"])
    for q in (0.0, -0.32):
        strip([(x, second(x) + q) for x in (10.6, 13, 15.5, 18.6)], (-0.045, 0.045), 0.10, s["gilt"])
    for x, a, b in ((11.8, 0.40, -2.1), (14.45, -0.50, -1.95), (16.85, 0.95, -1.7)):
        M.box((x, W - 0.06, (a + b) / 2 + lean(x)), (0.13, 0.12, a - b), s["gilt"])
    slope = 0.20 - fall
    louvre(13.02, 14.30, -1.36 + lean(13.02), -0.88 + lean(13.02), s, slope)
    louvre(14.66, 16.60, -1.06 + lean(14.66), -0.52 + lean(14.66), s, slope)
    shield(17.62, -0.30 + lean(17.62), s)
    # The bulge of the bow, dark, with bolts and a pale stripe that leans.
    M.put([(18.25, W - 0.35, 4.6), (18.45, W - 0.45, -9), (27, W - 2.2, -9), (27, W - 2.2, 7)], [(3, 2, 1, 0)], s["black"], "bow")
    M.put([(17.9, W, 2.2 + lean(18)), (18.25, W - 0.35, 4.6), (18.45, W - 0.45, -9), (18.1, W, -9)], [(0, 1, 2, 3)][::-1], s["black"], "edge")
    p = V.Parts()
    p.tube("g", [(18.75, W - 0.60, 4.2), (19.05, W - 0.66, 0.4), (19.35, W - 0.74, -4.5)], 0.07, 8)
    rnd = random.Random(4)
    for _ in range(46):
        x, z = rnd.uniform(18.6, 23), rnd.uniform(-3, 4)
        y = W - 0.45 - (x - 18.45) * 0.205
        p.tube("i", [(x, y + 0.02, z), (x, y - 0.02, z)], 0.022, 8)
    p.done({"g": s["gilt"], "i": s["iron"]}, ID, {})


def stern_side(s):
    """Her stern: the rail, the wall with its two windows, lanterns on their posts, a yard in the light of a fire."""
    a, b = Vector((-5.4, W, -0.30)), Vector((2.46, W, -1.49))
    D.rail(a, b, 0.90, 30, s, 1.0)
    line = [(-5.4, -0.34), (2.55, -1.55)]
    wall(line, lambda x: -7.0, s["side"])
    strip(line, (-0.09, 0.05), 0.14, s["gilt"])
    strip([(x, z - 0.42) for x, z in line], (-0.04, 0.04), 0.09, s["gilt"])
    strip([(-5.4, -3.0), (2.6, -3.1)], (-0.06, 0.06), 0.14, s["gilt"])
    for x in (-4.05, -2.1, -0.15):
        stern_window(x, -2.86, s)
    M.box((2.62, W + 0.05, -4.2), (0.22, 0.3, 5.6), s["gilt"])
    for x, z in ((-1.55, 1.62), (0.28, 1.08), (-3.6, 2.0)):
        D.lantern((x, W + 0.25, z), 0.66, s, z + 1.5, 26.0)
    D.lantern((2.4, W + 5.0, 1.05), 0.62, s, 3.0, 26.0)
    D.spar((0.62, W + 0.6, 1.22), (5.2, W + 1.6, 4.3), 0.17, 0.22, s, "orange")


# --- Tackle -------------------------------------------------------------------------------------------------

def rope_end(p, at, way, r, turns=4, thick=0.022):
    """The lashing round a rope where its eye begins."""
    m = Vector(way).to_track_quat("Z", "Y").to_matrix()
    n = 20
    p.tube("i", [Vector(at) + m @ Vector(((r + thick * 0.7) * math.cos(math.tau * k / n), (r + thick * 0.7) * math.sin(math.tau * k / n), 1.95 * thick * k / n)) for k in range(turns * n + 1)], thick, 8)


def block(a, b, share, s, size=1.0, thin=0.030, fat=0.058, turn=0.0):
    """A great block that hangs in a tackle from a (its thin rope) to b (its fat one), at share of the way."""
    a, b = Vector(a), Vector(b)
    at, way = a.lerp(b, share), (b - a).normalized()
    m = Matrix.Translation(at) @ way.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(turn), 4, "X") @ Matrix.Scale(size, 4)
    out = []
    # Two cheeks with their corners cut, the sheave between them.
    outline = [(-0.33, -0.05), (-0.26, -0.19), (-0.05, -0.23), (0.18, -0.21), (0.32, -0.08), (0.33, 0.06), (0.24, 0.20), (0.02, 0.24), (-0.20, 0.20), (-0.32, 0.08)]
    n = len(outline)
    for side in (-1, 1):
        rings = [(0.030, 0.93), (0.045, 1.0), (0.115, 1.0), (0.155, 0.80)]
        p = [(x * k, side * y, z * k) for y, k in rings for x, z in outline]
        f = [(n * i + j, n * i + (j + 1) % n, n * i + n + (j + 1) % n, n * i + n + j) for i in range(3) for j in range(n)]
        f += [tuple(range(n)), tuple(range(3 * n, 4 * n))[::-1]]
        if side < 0:
            f = [q[::-1] for q in f]
        out.append(M.put(p, [q[::-1] for q in f], s["shell"], "cheek"))
        pin = M.turned([(0.001, 0.02), (0.045, 0.02), (0.055, 0.0)], s["steel"], 20, "pin")
        pin.matrix_world = Matrix.Translation((0, side * 0.156, 0)) @ Matrix.Rotation(math.radians(-90 * side), 4, "X")
        out.append(pin)
    sheave = M.turned([(0.001, -0.028), (0.17, -0.028), (0.15, 0.0), (0.17, 0.028), (0.001, 0.028)], s["steel"], 32, "sheave")
    sheave.matrix_world = Matrix.Rotation(math.radians(90), 4, "X")
    out.append(sheave)
    p = V.Parts()
    # The iron strap goes round it and ends in an eye at the one end, a hook at the other.
    p.tube("i", [(x * 1.05, 0, z * 1.05) for x, z in outline + outline[:1]], 0.026, 8)
    for q, long in ((-1, 0.30), (1, 0.40)):
        loop = [(q * (0.30 + long * (0.5 - 0.5 * math.cos(math.tau * k / 24))), 0.055 * math.sin(math.tau * k / 24) * 0.6, 0.062 * math.sin(math.tau * k / 24)) for k in range(25)]
        p.tube("i", loop, 0.022, 8)
        rope_end(p, (q * (0.30 + long * 0.86), 0, 0), (q, 0, 0), thin / size if q < 0 else fat / size, 4 if q > 0 else 3, 0.024)
    out += p.done({"i": s["steel"]}, ID, {})
    for o in out:
        o.matrix_world = m @ o.matrix_world
    out += D.rope(at - way * 0.52 * size, a, thin, s["served"])
    out += D.rope(at + way * 0.60 * size, b, fat, s["served"])
    return out


# --- Smoke --------------------------------------------------------------------------------------------------

class Smoke:
    """Puffs that drift, each (x, y, z, size, how fast it goes, how thick from 0 to 1)."""
    kinds = 0

    def __init__(self, places, light=(54, 55, 61), dark=(17, 17, 20), thick=0.8):
        self.places = places
        Smoke.kinds += 1
        stuff = K.puffs("m_smoke%d" % Smoke.kinds, light, dark, thick)
        self.cards = [K.card(None, stuff, 3.1 * i + 1 + 0.7 * Smoke.kinds, "m_puff") for i in range(len(places))]
        bpy.context.scene.cycles.transparent_max_bounces = 96

    def set(self, t, drift=(0.35, 0.0, 0.10)):
        for i, (o, (x, y, z, size, fast, thick)) in enumerate(zip(self.cards, self.places)):
            q = Vector(drift) * fast * t
            K.aged(o, Vector((x, y, z)) + q, size * (1 + 0.05 * t), min(0.98, 1.0 - thick + 0.02 * t))


def fighters(count, seed, x0, x1, y0, y1, z):
    """Those who fight on her deck behind the rail; gives back what moves them."""
    rnd = random.Random(seed)
    who = []
    for i in range(count):
        name = ("young", "bald", "kerchief")[i % 3]
        man = D.Fighter(name, rnd.uniform(1.72, 1.82), dye=D.moss if i % 4 == 1 else None)
        x = x0 + (x1 - x0) * (i + rnd.uniform(0.2, 0.8)) / count
        who.append((man, Vector((x, rnd.uniform(y0, y1), z)), rnd.choice((0, 180)) + rnd.uniform(-40, 40), rnd.uniform(3.6, 5.4), rnd.uniform(0, 6), rnd.sample((D.GUARD, D.LUNGE, D.HIGH, D.STAND), 2)))

    def set_(t):
        for man, at, yaw, rate, seed_, (a, b) in who:
            man.set(D.EP.between(a, b, 0.5 + 0.5 * math.sin(rate * t + seed_)), at, yaw)
    return set_


# --- boarding, 135..174 -------------------------------------------------------------------------------------

def boarding():
    cam = T.camera()
    cam.data.clip_start = 0.05
    s = paints()
    stern_side(s)
    waist_side(s)
    # Between them she lies low in the smoke.
    wall([(2.6, -1.7), (11.9, -1.6)], lambda x: -9.0, s["black"])
    strip([(2.6, -1.66), (11.9, -1.55)], (-0.06, 0.08), 0.12, s["cap"])
    D.planks(2.6, 27, W + 0.05, 18, s["floor"], -1.9)
    dark = s["tarred"]
    for a, b, c, d, n, m in (((3.2, 9.3, -1.6), (6.0, 9.3, -1.6), (5.0, 10.6, 7.0), (4.2, 10.6, 7.0), 8, 26), ((8.4, 9.3, -1.6), (11.0, 9.3, -1.6), (10.2, 10.6, 7.0), (9.4, 10.6, 7.0), 8, 26), ((14.7, 9.3, -0.4), (17.2, 9.3, 1.6), (17.0, 10.8, 9.0), (16.4, 10.8, 9.0), 9, 28), ((-4.6, 10.4, 0.0), (-2.6, 10.4, 0.0), (-3.0, 11.6, 8.0), (-3.6, 11.6, 8.0), 7, 24)):
        D.net(a, b, c, d, n, m, 0.013, s["rope"])
    # The near rigging: upright ropes that go by, ratlines, slack lines far off.
    rnd = random.Random(12)
    for i in range(30):
        x, y = -3.6 + 0.80 * i + rnd.uniform(-0.3, 0.3), rnd.uniform(3.6, 6.4)
        r = rnd.choice((0.014, 0.018, 0.026, 0.042))
        q = rnd.uniform(-0.25, 0.25)
        D.rope((x - q, y, 5.0), (x + q, y, -6.0), r, dark)
        if r > 0.04:
            D.rope((x - q + 0.17, y + 0.1, 5.0), (x + q + 0.13, y + 0.1, -6.0), 0.036, dark)
    D.net((3.6, 6.8, -5.0), (7.4, 6.8, -5.0), (6.4, 7.2, 3.4), (4.4, 7.2, 3.4), 9, 24, 0.012, dark)
    D.net((11.6, 5.4, -4.6), (14.8, 5.4, -5.0), (14.4, 5.4, 4.2), (12.0, 5.4, 4.0), 4, 9, 0.014, dark)
    for k in range(5):
        D.rope((-4 + 0.4 * k, 12, 2.6 + 0.3 * k), (5 + 1.5 * k, 13, 1.4 + 0.34 * k), 0.022, dark, 0.9)
    night = dict(s, shell=s["black"], steel=s["iron"], served=dark)
    block((-4.6, 5.3, 2.94), (17.6, 5.3, -4.6), 0.571, night, 2.5, 0.095, 0.10, 18)

    men = [SH.Swinger("young", 1.78, s, None, [(131, (238, 124, 6.8, -74, 10)), (135, (262, 114, 6.1, -72, 10)), (142, (302, 100, 5.1, -66, 6)), (149, (396, 48, 3.9, -52, 0)), (156, (474, -26, 3.4, -10, -6)), (163, (446, -118, 3.5, 16, -10)), (170, (396, -72, 4.4, 20, -14)), (176, (330, -60, 5.0, 20, -16))], 0.4, FRONT),
           SH.Swinger("kerchief", 1.78, s, None, [(131, (414, 130, 8.2, 60, 10)), (135, (420, 124, 8.0, 60, 8)), (142, (432, 118, 7.5, 50, 5)), (149, (398, 110, 7.4, 40, 2)), (156, (348, 98, 7.5, 36, -4)), (163, (222, 112, 7.9, 30, -8)), (170, (158, 136, 8.3, 30, -12)), (176, (90, 150, 8.6, 30, -12))], 2.1, FRONT),
           SH.Swinger("bald", 1.80, s, D.moss, [(131, (380, 80, 6.4, 70, 8)), (135, (386, 48, 6.0, 70, 8)), (142, (388, 0, 5.2, 60, 5)), (149, (380, -78, 4.6, 50, 0)), (156, (332, -170, 4.4, 40, -6)), (160, (300, -260, 4.4, 40, -8))], 1.0, FRONT),
           SH.Swinger("bald", 1.80, s, D.pale, [(131, (520, 126, 7.0, 74, 10)), (135, (505, 122, 6.8, 74, 10)), (142, (487, 124, 6.3, 70, 8)), (149, (466, 128, 5.6, 64, 4)), (156, (452, 190, 5.2, 60, 0)), (160, (400, 330, 5.2, 60, 0))], 3.2, FRONT)]
    crew = fighters(8, 5, 12.6, 18.2, 10.2, 12.4, -1.5)
    more = fighters(3, 9, 1.0, 6.0, 10.2, 11.6, -1.7)
    rnd = random.Random(3)
    places = [(-3.5 + 1.45 * i + rnd.uniform(-0.5, 0.5), rnd.uniform(6.9, 8.6), rnd.uniform(-3.6, 1.4), rnd.uniform(1.5, 2.5), rnd.uniform(0.5, 1.4), 0.78 if 2.2 < -3.5 + 1.45 * i < 10.6 else 0.30) for i in range(17)]
    places += [(3.4 + 0.98 * i, 7.6 + 0.12 * i, (-2.6, -0.4)[i % 2], 2.0, 0.8, 0.86) for i in range(7)]
    places += [(-4 + 2.2 * i, 13.5 + 0.2 * i, rnd.uniform(-1, 3.5), 3.2, 0.6, 0.62) for i in range(11)]
    # And low by the eye, where her side ends below.
    places += [(2.6 + 1.5 * i, 6.3 + 0.25 * (i % 3), (-4.4, -3.7, -4.9)[i % 3], 2.1, 0.8, 0.80) for i in range(7)]
    smoke = Smoke(places)
    time = D.murk((10, 11, 14), (50, 52, 58), 0.12, 1.5, (94, 106, 132))
    M.sun(212, 40, 0.42, (204, 212, 232), 6)
    fires = [(R.lamp(at, to, e, (q, q), col, spread).data, e) for at, to, e, q, col, spread in (
        ((-3.8, 7.4, 1.7), (-2.4, 9.0, -0.6), 40.0, 0.4, (255, 184, 104), 130),
        ((2.4, 8.4, 3.4), (3.0, 10.2, 2.6), 26.0, 0.3, (255, 172, 108), 110),
        ((14.2, 13.2, 2.4), (14.6, 10.4, -0.4), 190.0, 0.4, (255, 146, 72), 120),
        ((17.6, 9.6, 3.4), (15.8, 11.2, 0.2), 90.0, 0.3, (255, 158, 84), 120),
        ((15.0, 5.6, 3.6), (14.8, 9.0, -1.0), 70.0, 0.9, (232, 222, 210), 70))]
    eye = [(135, (0.0, 0.0)), (142, (2.1, -0.58)), (149, (4.92, -1.38)), (156, (8.26, -1.60)), (163, (11.6, -1.0)), (170, (14.86, 0.23)), (174, (16.7, 1.10))]

    def animate(f):
        t = f / RATE
        time.default_value = 2.0 * t
        x, z = path(eye, f)
        T.aim(cam, (x, 0.0, z), 0.0, 0.0)
        for q in men:
            q.set(cam, f)
        crew(t)
        more(t)
        smoke.set((f - 135) / RATE)
        for i, (d, e) in enumerate(fires):
            d.energy = e * (1 + 0.16 * shake(t, 3 + i, 5.0) + 0.08 * shake(t, 13 + i, 11.0))
        return cam
    return animate


# --- comers, 175..203 ---------------------------------------------------------------------------------------

def comers():
    cam = T.camera()
    cam.data.clip_start = 0.05
    s = paints()
    y = 8.0
    D.rail((-9, y, -1.80), (9, y, -1.80), 0.90, 46, s)
    D.planks(-9, 9, y, 17, s["floor"], -1.82)
    M.put([(-9, y - 0.02, -1.8), (9, y - 0.02, -1.8), (9, y - 0.02, -7), (-9, y - 0.02, -7)], [(0, 1, 2, 3)], s["side"], "side")
    for z, h in ((-1.86, 0.06), (-2.27, 0.05), (-2.72, 0.05)):
        strip([(-9, z), (9, z)], (-h, h), 0.12, s["gilt"], y)
    for x in (-6.4, -3.6, -0.8, 2.0, 4.8):
        louvre(x, x + 1.5, -3.75, -3.15, s, 0.0, y)
    for k in range(8):
        D.lantern((-9.45 + 2.5 * k + 0.02, y + 0.35, 1.02), 0.62, s, 2.8, 26.0)
    s2 = dict(s, mast=s["orange"])
    D.spar((0.78, y + 0.6, -1.8), (0.62, y + 0.6, 7.0), 0.045, 0.045, s2, "orange")
    D.spar((1.42, y + 0.5, 0.95), (1.18, y + 0.6, 6.0), 0.03, 0.14, s2, "orange")
    D.spar((2.15, y + 0.4, 0.78), (5.4, y + 4.6, -0.5), 0.15, 0.17, s, "beam")
    for a, b, c, d, n, m in (((-2.4, y + 0.7, -0.9), (-1.3, y + 0.7, -0.9), (-1.6, y + 1.4, 1.0), (-2.1, y + 1.4, 1.0), 7, 11), ((-8.4, y + 1.6, -1.6), (-5.2, y + 1.6, -1.6), (-6.2, y + 2.4, 3.6), (-7.2, y + 2.4, 3.6), 8, 18), ((3.6, y + 1.4, -1.6), (6.8, y + 1.4, -1.6), (5.6, y + 2.2, 7.0), (4.6, y + 2.2, 7.0), 8, 28)):
        D.net(a, b, c, d, n, m, 0.016, s["rope"])
    pale = Q.simple((96, 100, 108), 0.8, 0.2, "m_paleropes", 0.3, 40)
    for x0, x1, q in ((1.65, 1.95, 4.6), (2.0, 2.4, 4.6), (2.25, 2.75, 4.8), (2.6, 3.3, 4.8), (-1.45, -1.5, 5.4), (0.55, 0.55, 5.0), (3.2, 4.1, 5.0)):
        D.rope((x0, q, 5.0), (x1, q, -5.0), 0.013, pale)

    eye = lambda f: -path([(171, -1.0), (175, 0.0), (182, 1.9), (189, 3.8), (196, 5.6), (203, 7.5)], f)  # noqa: E731

    def look(f):
        T.aim(cam, (0, eye(f), 0.0), 0.0, -3.6)
    look(189)
    for px, d, r in ((66, 1.55, 0.016), (122, 1.9, 0.016), (272, 2.3, 0.014), (415, 2.2, 0.015), (456, 1.25, 0.028), (515, 1.35, 0.026), (640, 1.25, 0.018), (-20, 1.4, 0.02)):
        p = T.seen(cam, px, 184, d)
        lean = (px - 300) / 9000 * d
        D.rope((p.x - lean, p.y, 3.6), (p.x + lean, p.y, -3.4), r, s["rope"])
    look(203)
    a, b = T.seen(cam, 520, 330, 2.4), T.seen(cam, 760, 262, 1.4)
    block(a, b, 0.42, s, 0.7)

    men = [SH.Swinger("young", 1.78, s, None, [(171, (285, 116, 6.4, -92, 4)), (175, (286, 112, 6.0, -92, 3)), (182, (290, 116, 5.5, -88, 1)), (189, (302, 112, 4.9, -84, -2)), (196, (290, 48, 3.7, -80, -5)), (200, (284, -190, 2.6, -78, -6)), (203, (268, -470, 1.75, -76, -6)), (205, (260, -1200, 1.4, -76, -6))], 0.2, FRONT, True),
           SH.Swinger("bald", 1.80, s, D.moss, [(171, (446, 40, 6.9, -96, -4)), (175, (440, 58, 6.6, -96, -4)), (182, (424, 104, 5.9, -98, -2)), (189, (412, 112, 5.0, -100, 0)), (196, (428, 58, 3.8, -100, 3)), (200, (440, -170, 2.7, -100, 4)), (203, (462, -455, 1.85, -100, 4)), (205, (470, -1200, 1.4, -100, 4))], 2.4, FRONT, True),
           SH.Swinger("kerchief", 1.78, s, None, [(171, (122, 52, 6.6, -86, 6)), (175, (134, 38, 6.2, -86, 5)), (182, (146, 10, 5.6, -84, 4)), (189, (156, -44, 4.9, -82, 2)), (196, (150, -170, 3.6, -80, 0)), (199, (146, -330, 2.8, -80, 0))], 1.2, FRONT, True)]
    crew = fighters(9, 21, -6.4, 7.0, y + 0.8, y + 3.4, -1.8)
    rnd = random.Random(8)
    places = [(-7.5 + 1.15 * i + rnd.uniform(-0.4, 0.4), rnd.uniform(5.4, 7.4), rnd.uniform(-3.8, -0.9), rnd.uniform(1.3, 2.2), rnd.uniform(0.6, 1.5), 0.80) for i in range(16)]
    places += [(-5.0 + 1.5 * i, 2.6 - 0.4 * (i % 3), rnd.uniform(-1.6, 1.1), rnd.uniform(1.2, 1.9), rnd.uniform(0.8, 1.6), 0.50) for i in range(9)]
    places += [(-8 + 2.0 * i, y + 4.5 + 0.2 * i, rnd.uniform(-0.6, 3.6), 2.8, 0.7, 0.62) for i in range(9)]
    smoke = Smoke(places, (66, 68, 74), (22, 22, 26))
    time = D.murk((3, 3, 5), (54, 55, 60), 0.14, 1.5, (114, 118, 128))
    fires = [(R.lamp(at, to, e, (q, q), col, spread).data, e) for at, to, e, q, col, spread in (
        ((-4.6, 6.2, 0.6), (-4.0, 8.0, -2.0), 20.0, 0.4, (255, 170, 104), 130),
        ((1.3, y - 1.1, 2.6), (1.5, y + 0.6, 0.9), 16.0, 0.3, (255, 172, 112), 100),
        ((-0.5, y + 5.5, 2.4), (-0.5, y + 1.6, -1.0), 70.0, 0.5, (255, 196, 140), 130),
        ((4.4, y - 0.8, 1.6), (4.4, y + 1.8, -0.8), 16.0, 0.3, (255, 200, 150), 120))]
    M.sun(196, 42, 0.50, (222, 226, 234), 8)

    def animate(f):
        t = f / RATE
        time.default_value = 2.0 * t
        look(f)
        for q in men:
            q.set(cam, f)
        crew(t)
        smoke.set((f - 175) / RATE, (0.5, -0.25, 0.10))
        for i, (d, e) in enumerate(fires):
            d.energy = e * (1 + 0.16 * shake(t, 3 + i, 5.0) + 0.08 * shake(t, 13 + i, 11.0))
        return cam
    return animate


# --- blocks, 204..237 ---------------------------------------------------------------------------------------

def only(lamp, things):
    """The lamp shines on these alone."""
    c = bpy.data.collections.new("lit")
    for o in things:
        c.objects.link(o)
    lamp.light_linking.receiver_collection = c


def tilt(cam, degrees):
    """Turns the picture so that what is level rises to the right by so much."""
    cam.rotation_euler = (cam.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(-degrees), 3, "Z")).to_euler()
    bpy.context.view_layer.update()


def blocks():
    cam = T.camera()
    cam.data.clip_start = 0.03
    s = paints()
    waist_side(s, 0.30)

    def look(f):
        x, z, yaw, tip = path([(204, (15.72, 0.80, 2.4, -4.0)), (212, (15.90, 0.42, 1.2, -1.4)), (220, (16.10, 0.04, 0.0, 1.2)), (228, (16.28, -0.28, -1.3, 3.3)), (237, (16.44, -0.55, -2.4, 5.0))], f)
        T.aim(cam, (x, W - 8.4, z), yaw, tip)
        tilt(cam, -7.0)
    look(204)
    for (ax, ay), (bx, by, d), share, fat, turn, on in (((-40, 278), (800, 22, 2.2), 0.755, 0.050, 24, 1.20), ((-40, 304), (660, 284, 1.65), 0.762, 0.056, -14, 1.14)):
        a, b = T.seen(cam, ax, ay, 7.4), T.seen(cam, bx, by, d)
        block(a, a.lerp(b, on), share / on, s, 1.0, 0.032, fat, turn)
    look(220)
    g = lambda px, py, d: T.seen(cam, px, py, d)  # noqa: E731
    for (x0, x1), d, r in (((2, 50), 7.0, 0.050), ((28, 76), 7.0, 0.050), ((58, 104), 7.2, 0.050), ((80, 128), 7.2, 0.050), ((468, 418), 5.0, 0.052), ((388, 372), 5.6, 0.026), ((596, 590), 4.6, 0.02), ((640, 560), 7.4, 0.016), ((610, 520), 7.4, 0.016)):
        k = (x1 - x0) / 345
        D.rope(g(x0 - 60 * k, 405, d), g(x1 + 60 * k, -60, d), r, s["rope"] if r > 0.03 else s["tarred"])
    for q in (((120, 236, 9.4), (222, 240, 9.4), (238, -60, 11), (186, -60, 11)), ((236, 240, 9.4), (336, 246, 9.4), (320, -60, 11), (264, -60, 11))):
        D.net(*(g(*p) for p in q), 9, 24, 0.011, s["rope"])
    D.spar(g(312, 158, 9.7), g(540, -52, 11.2), 0.17, 0.22, s, "orange")
    D.spar(g(150, 110, 11.5), g(250, 104, 11.5), 0.14, 0.14, s, "beam")
    at = g(148, 148, 11.0)
    D.lantern(at - Vector((0, 0, 0.34)), 0.66, s, 2.4, 26.0)
    D.planks(9, 27, W + 0.05, 18, s["floor"], -1.6)
    men = [SH.Swinger("bald", 1.80, s, D.shaded, [(203, (560, 420, 3.0, 88, 6)), (207, (500, 330, 3.2, 88, 6)), (212, (438, 186, 3.5, 90, 4)), (220, (318, 186, 4.9, 94, 0)), (228, (240, 206, 6.2, 98, -5)), (233, (222, 188, 7.1, 98, -7)), (237, (214, 176, 7.8, 98, -8)), (239, (212, 172, 8.0, 98, -8))], 0.6, FRONT),
           SH.Swinger("kerchief", 1.78, s, D.shaded, [(202, (590, 130, 2.5, 84, 10)), (204, (606, 126, 2.6, 84, 10)), (212, (650, 150, 3.4, 84, 8)), (220, (464, 184, 4.9, 80, 4)), (228, (366, 180, 6.1, 78, -2)), (233, (338, 158, 7.0, 78, -5)), (237, (326, 150, 7.6, 78, -6)), (239, (322, 148, 7.8, 78, -6))], 2.2, FRONT)]
    crew = fighters(4, 31, 13.6, 18.0, 10.4, 12.2, -1.6)
    rnd = random.Random(6)
    places = [(12.6 + 0.95 * i, rnd.uniform(7.0, 8.4), rnd.uniform(-0.9, 1.7), rnd.uniform(1.1, 1.9), rnd.uniform(0.7, 1.5), 0.50) for i in range(9)]
    places += [(13.0 + 1.4 * i, 10.6 + 0.2 * i, rnd.uniform(0.2, 1.6), 1.6, 0.8, 0.55) for i in range(5)]
    places += [(9.5 + 2.4 * i, 14 + 0.2 * i, rnd.uniform(0, 5.5), 3.2, 0.7, 0.62) for i in range(7)]
    places += [(17.0, 4.4, 0.6, 1.1, 1.0, 0.34), (15.6, 5.2, -0.6, 1.2, 1.2, 0.30), (18.0, 5.4, 0.2, 1.4, 1.0, 0.45), (18.6, 7.2, 0.9, 1.7, 1.0, 0.7), (19.6, 6.8, -0.4, 1.7, 1.0, 0.7), (17.9, 7.6, -1.0, 1.4, 1.0, 0.5)]
    smoke = Smoke(places, (70, 71, 78), (22, 22, 26))
    time = D.murk((12, 12, 13), (50, 52, 57), 0.14, 1.5, (114, 118, 128))
    M.sun(214, 44, 0.66, (222, 226, 234), 7)
    fires = [(R.lamp(at_, to, e, (q, q), col, spread).data, e) for at_, to, e, q, col, spread in (
        ((16.4, 8.4, 3.4), (16.6, 9.9, 1.6), 24.0, 0.3, (255, 176, 116), 120),
        ((18.2, 12.0, 2.8), (17.6, 9.6, 1.0), 90.0, 0.3, (255, 176, 104), 130),
        ((14.6, 6.8, 3.2), (15.4, 9.0, -0.8), 20.0, 0.9, (232, 220, 204), 70))]

    def animate(f):
        t = f / RATE
        time.default_value = 2.0 * t
        look(f)
        for q in men:
            q.set(cam, f)
        crew(t)
        smoke.set((f - 204) / RATE, (0.45, -0.1, 0.12))
        for i, (d, e) in enumerate(fires):
            d.energy = e * (1 + 0.16 * shake(t, 3 + i, 5.0) + 0.08 * shake(t, 13 + i, 11.0))
        return cam
    return animate


# --- aloft, 238..266 ----------------------------------------------------------------------------------------

ROLL = [(238, 1.5), (244, 8.6), (250, 15.5), (256, 20.5), (262, 27.0), (266, 31.0)]
LAMP = [(238, (-44, 372)), (244, (34, 330)), (250, (100, 303)), (256, (165, 265)), (262, (205, 205)), (266, (220, 170))]   # where the second lantern is seen


def aloft():
    cam = T.camera()
    cam.data.clip_start = 0.03
    s = paints()
    T.aim(cam, (0, 0, 0), 0.0, -24.0)
    tilt(cam, 27.0)
    mark = T.seen(cam, 205, 205, 7.5)

    def turned(f, yaw, tip):
        T.aim(cam, (0, 0, 0), yaw, tip)
        tilt(cam, path(ROLL, f))
        v = cam.matrix_world.inverted() @ mark
        return Vector((M.W / 2 + FOCUS * v.x / -v.z, M.H / 2 - FOCUS * v.y / -v.z))
    keys, yaw, tip = [], 0.0, -24.0
    for f, (px, py) in sorted(LAMP, reverse=True):
        for _ in range(8):
            here = turned(f, yaw, tip)
            a, b = (turned(f, yaw + 0.1, tip) - here) / 0.1, (turned(f, yaw, tip + 0.1) - here) / 0.1
            miss = Vector((px, py)) - here
            det = a.x * b.y - a.y * b.x
            yaw += (miss.x * b.y - miss.y * b.x) / det
            tip += (a.x * miss.y - a.y * miss.x) / det
        keys.append((f, (yaw, tip)))
    keys.sort()

    def look(f):
        turned(f, *path(keys, f))
    g = lambda px, py, d: T.seen(cam, px, py, d)  # noqa: E731
    # Below: the lanterns, her rail, the nets that lead down to it, the deck behind.
    look(262)
    for px, py, d in ((85, 232, 6.0), (205, 208, 7.5), (282, 192, 9.0), (362, 190, 13.0), (430, 180, 17.0)):
        at = g(px, py, d)
        D.lantern(at - Vector((0, 0, 0.36)), 0.70, s, 3.4, 26.0)
    a, b = g(262, 350, 10.0), g(590, 252, 18.5)
    D.rail(a, b, 0.95, 34, s, 1.15)
    way = (b - a).normalized()
    side = Vector((way.y, -way.x, 0)).normalized()
    if side.y > 0:
        side = -side
    before = a - way * 5
    D.rail(before, a - way * 0.1, 0.95, 18, s, 1.15)
    for z, deep, stuff in ((-0.05, 0.16, "gilt"), (-0.55, 0.10, "gilt"), (-1.4, 0.10, "gilt")):
        p = [before + side * deep, b + way * 2 + side * deep]
        M.put([p[0] + Vector((0, 0, z)), p[1] + Vector((0, 0, z)), p[1] + Vector((0, 0, z - 0.14)), p[0] + Vector((0, 0, z - 0.14)), p[0] - side * deep * 2 + Vector((0, 0, z)), p[1] - side * deep * 2 + Vector((0, 0, z))], [(0, 1, 2, 3), (4, 5, 1, 0)], s[stuff], "moulding")
    M.put([before, b + way * 2, b + way * 2 - Vector((0, 0, 8)), before - Vector((0, 0, 8))], [(0, 1, 2, 3)], s["low"], "side")
    D.net(g(-60, 420, 7.0), g(236, 330, 9.6), g(180, 214, 8.6), g(20, 180, 6.4), 26, 22, 0.012, s["rope"])
    D.net(g(120, 330, 9.0), g(330, 262, 11.5), g(200, 196, 10.0), g(110, 190, 8.4), 24, 18, 0.012, s["rope"])
    # Close by: the ratlines with iron balls at their knots, thick ropes, a yard with its gear.
    look(244)
    c = g(495, 180, 2.6)
    right = Vector((cam.matrix_world.to_3x3() @ Vector((1, 0, 0))))
    right = Vector((right.x, right.y, 0)).normalized()
    knot = lambda i, j: c + right * (-0.52 * i - 0.10 * j) + Vector((0, 0, 0.52 * j))  # noqa: E731
    p = V.Parts()
    for i in range(-4, 9):
        p.tube("r", [knot(i, -7), knot(i, 6)], 0.0075, 8)
    for j in range(-7, 7):
        p.tube("r", [knot(0 if j < 2 else -4, j), knot(8, j)], 0.0075, 8)
    p.done({"r": s["dark"]}, ID, {})
    for j in range(-7, 5):
        o = M.turned([(0.001, -0.075)] + [(0.075 * math.cos(q), 0.075 * math.sin(q)) for q in (math.pi * (k / 12 - 0.5) for k in range(1, 12))] + [(0.001, 0.075)], s["ball"], 24, "ball")
        o.location = knot(0, j)
    look(238)
    D.spar(g(150, -110, 4.6), g(350, 104, 5.2), 0.26, 0.20, s, "beam", ((0.55, 5), (0.70, 4), (0.84, 6)))
    for q, w in (((90, -30), (260, 128)), ((130, -30), (330, 120)), ((60, -60), (240, 60)), ((210, -30), (345, 80))):
        D.rope(g(*q, 4.0), g(*w, 4.6), 0.030, s["tarred"], 0.12)
    look(250)
    for (x0, y0), (x1, y1), d, r in (((-60, -100), (150, 400), 4.2, 0.040), ((20, -100), (300, 400), 4.4, 0.044), ((60, -100), (430, 400), 4.8, 0.044), ((330, -100), (640, 400), 5.6, 0.034), ((480, -100), (760, 330), 6.2, 0.03), ((130, -100), (420, 330), 5.2, 0.012), ((560, -160), (900, 330), 6.2, 0.03), ((-240, -40), (20, 420), 4.0, 0.04)):
        D.rope(g(x0, y0, d), g(x1, y1, d * 1.04), r, s["rope"])
    look(238)
    D.net(g(420, 200, 7.0), g(700, 330, 7.0), g(720, -60, 8.0), g(500, -80, 8.0), 12, 14, 0.010, s["rope"])

    men = [SH.Swinger("young", 1.78, s, None, [(234, (228, 176, 5.2, 196, -22)), (238, (224, 176, 5.0, 194, -20)), (244, (216, 174, 5.0, 190, -14)), (250, (206, 166, 5.0, 184, -9)), (256, (186, 146, 5.0, 172, -1)), (262, (160, 126, 5.1, 130, 7)), (266, (142, 112, 5.2, 110, 10)), (270, (126, 98, 5.2, 108, 12))], 0.8, BEFORE),
           SH.Swinger("kerchief", 1.78, s, None, [(243, (478, 330, 9.4, 120, -14)), (244, (490, 312, 9.4, 120, -14)), (250, (518, 246, 9.0, 116, -9)), (256, (534, 182, 8.8, 110, -1)), (262, (540, 108, 8.8, 104, 7)), (266, (532, 60, 9.0, 100, 10)), (270, (524, 20, 9.0, 100, 12))], 2.0)]
    look(256)
    rnd = random.Random(17)
    places = []
    for i in range(20):
        px, py, d = rnd.uniform(-60, 700), rnd.uniform(-120, 430), rnd.uniform(6.5, 14.0)
        q = g(px, py, d if px < 420 else max(d, 10.5))
        places.append((q.x, q.y, q.z, rnd.uniform(1.4, 2.6), rnd.uniform(0.6, 1.4), 0.60))
    smoke = Smoke(places, (56, 57, 62), (6, 6, 9))
    look(250)
    black = Smoke([(*g(px, py, d), size, 0.5, 0.9) for px, py, d, size in ((330, 80, 7.4, 1.5), (420, 180, 8.0, 1.6), (300, 210, 8.4, 1.5), (520, 60, 11.0, 1.9), (160, 170, 7.0, 1.0), (380, 300, 9.5, 1.5), (250, 20, 8.0, 1.3), (480, 300, 11.0, 1.6), (200, 330, 9.6, 1.2))], (13, 13, 16), (2, 2, 3), 0.9)
    time = D.murk((3, 3, 5), (62, 64, 70), 0.14, 1.3, (104, 114, 134))
    look(262)
    M.sun(190, 48, 0.8, (206, 212, 224), 7)
    fires = [(R.lamp(at, to, e, (q, q), col, spread).data, e) for at, to, e, q, col, spread in (
        (g(250, 120, 9.0), g(300, 300, 11.0), 62.0, 0.5, (255, 200, 146), 130),
        (g(440, 90, 12.0), g(480, 250, 15.0), 110.0, 0.5, (255, 204, 152), 130),
        (g(40, 200, 5.4), g(120, 280, 8.6), 14.0, 0.4, (255, 190, 136), 130),
        (g(600, 60, 10.0), g(536, 150, 9.0), 9.0, 0.4, (236, 228, 216), 120))]
    near = R.lamp((0, 0, 0), (0, 1, 0), 5.5, (0.4, 0.4), (255, 230, 204), 120)
    only(near, [men[0].man.o])

    def animate(f):
        t = f / RATE
        time.default_value = 2.0 * t
        look(f)
        for q in men:
            q.set(cam, f)
        for q in (smoke, black):
            q.set((f - 238) / RATE, (0.4, 0.0, 0.12))
        px, py, d = path(men[0].keys, f)[:3]
        near.location, him = g(px - 60, py - 120, d - 1.5), g(px + 30, py + 40, d)
        near.rotation_euler = (him - near.location).to_track_quat("-Z", "Y").to_euler()
        for i, (d, e) in enumerate(fires):
            d.energy = e * (1 + 0.16 * shake(t, 3 + i, 5.0) + 0.08 * shake(t, 13 + i, 11.0))
        return cam
    return animate
