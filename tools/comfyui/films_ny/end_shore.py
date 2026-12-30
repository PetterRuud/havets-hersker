"""The end film's shots by the water (end_films.py): fleet, landing, quay and square. Each builds its place and gives back what sets
it to a frame of the film.

Landing and square are one town, as in the original: its places are in the square's own metres, laid out by following fixed
points of the original's frames 223 to 313 and solving for the camera (SQUARE); the landing's camera fits the same points.
The fleet's alley and the quay by the ship's side are places of their own. Measures are in notes/ghidra/films.md.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_people as E
import end_town as T
import missions_scenes as M
import open_sea as O
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import town_surfaces as S
from film_kit import path, smooth

ID = Matrix.Identity(4)
SAMPLES = {"fleet": 64, "landing": 64, "quay": 72, "square": 64}
GUARD, PRINCE, SAILOR = 1.82, 2.2, 1.72


class Water:
    """A sea `level` below z 0 that follows the camera and moves."""

    def __init__(self, cam, level, wakes=(), rate=1.0, **more):
        self.cam, self.level, self.rate = cam, level, rate
        cam.location.z -= level
        self.o = O.sea(cam, wakes, steady=True, **more)
        cam.location.z += level
        self.o.location.z = level

    def set(self, f, wakes=()):
        self.cam.location.z -= self.level
        O.roll(self.o, self.cam, f / 10 * self.rate, wakes)
        self.cam.location.z += self.level
        bpy.context.view_layer.update()
        self.o.active_material.node_tree.nodes["eye"].inputs[1].default_value = tuple(self.cam.location)


def carried(objs, name="carrier"):
    """The things made children of one empty, to be moved together."""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for o in objs:
        o.parent = e
    return e


def since(before):
    return [o for o in bpy.data.objects if o not in before]


# --- fleet, 0..70 -------------------------------------------------------------------------------------------

FLEET_EYE = [(f, (0.0 if f > 40 else -0.012 * (40 - f), 1.2 * y, 1.2 * h)) for f, y, h in (
    (0, -5.6, 1.57), (5, -4.9, 1.88), (10, -4.0, 2.26), (15, -3.3, 2.64), (20, -2.9, 3.16), (25, -2.65, 3.65), (30, -2.3, 4.11), (35, -2.0, 4.55), (40, -1.4, 4.95), (45, -1.1, 5.30), (50, -0.7, 5.62), (60, -0.3, 5.96), (70, 0.0, 6.0))]
FLEET_YAW = [(0, -4.6), (5, -4.6), (10, -4.2), (15, -3.7), (20, -3.1), (25, -2.6), (30, -2.2), (35, -1.8), (40, -1.3), (45, -0.95), (50, -0.9), (60, -0.55), (70, 0.0)]


def fleet():
    cam = T.camera()
    pitch = math.degrees(math.atan((193 - 184) / T.FOCUS))
    look = lambda f: T.aim(cam, path(FLEET_EYE, f), path(FLEET_YAW, f), pitch)  # noqa: E731
    look(70)
    T.sky(0.80, 0.02, 0.0, tone=(0.74, 0.88, 0.98), haze=(152, 198, 226), haze_height=0.42, haze_most=0.78, light=0.85, low=(150, 206, 232), high=(56, 130, 190))
    M.sun(-138, 36, 4.6, (255, 238, 212), 0.8)
    level = -1.7
    sea = Water(cam, level, deep=(4, 78, 122), body=(24, 160, 198), haze=(96, 184, 214), haze_from=40.0, haze_reach=240.0, haze_most=0.45, ripple=3.4, crest=(170, 232, 242), rough=0.24, caps=1.7, rows=900, cols=1300, wide=1.3, chop=1.6)
    glints(sea.o)
    # The ships that come in, each at its column when the shot ends, as high as there and so far off.
    white, grey = (252, 252, 250), (206, 208, 206)
    ships = []
    for k, (px, high, row, kind, yaw, tone) in enumerate((
            (55, 46, 206, "frigate", -62, grey), (155, 50, 205, "brig", -84, white), (210, 42, 206, "frigate", -80, grey), (253, 35, 205, "brig", -96, grey), (292, 42, 206, "corvette", -78, grey), (344, 50, 206, "frigate", -92, white),
            (412, 46, 206, "brig", -88, white), (442, 33, 204, "corvette", -98, white), (491, 40, 205, "frigate", -86, white), (558, 48, 209, "brig", -72, white))):
        d = (7.2 - level) * T.FOCUS / (row - 193)
        p = Vector(((px - 320) / T.FOCUS * d, d, level))
        before = set(bpy.data.objects)
        V.ship(kind, (0, 0, 0), yaw, 12 if k % 2 else -14, sails=tone, worn=0.2, light=0.08, scale=high / T.FOCUS * d / 9.3, seed=60 + k, thin=2.6)
        ships.append((carried(since(before)), p))
    # The quay: dark ground, a rim of pale stone, the jetty beyond.
    a, b = Vector((-14, 27.3, 0)), Vector((21.9, 42.6, 0))
    way = (b - a).normalized()
    inland = Vector((way.y, -way.x, 0))
    p, q = a - way * 60, b + way * 60
    earth = R.cobble("m_shore", ((52, 48, 44), (92, 86, 78), (120, 112, 102)), 0.7, 0.8)
    T.strip(p + inland * 3.0, q + inland * 3.0, q + inland * 80, p + inland * 80, earth, 0.32, 0.035, 4)
    rim = T.bank_stone()
    T.strip(p, q, q + inland * 3.15, p + inland * 3.15, rim, 0.16, 0.05, 6)
    T.strip(p, q, q - inland * 0.35 + Vector((0, 0, -2.4)), p - inland * 0.35 + Vector((0, 0, -2.4)), rim, 0.2, 0.06, 7)
    wood, dark = Q.wood((166, 110, 62), "m_jettyboards", "x", None, 0.45), Q.wood((118, 78, 46), "m_jettydark", "x", None, 0.4)
    pale = Q.wood((214, 176, 122), "m_jettypost", "z", None, 0.35)
    A, B, C, D = (Vector((x, y, -0.35)) for x, y in ((-3.6, 53.0), (0.6, 55.6), (5.6, 40.2), (1.0, 37.6)))
    T.planks(A, B, C, D, wood, dark, 0.34, 0.14)
    for (e, g), n in (((A, D), 8), ((B, C), 8), ((A, B), 3)):
        for i in range(n + 1):
            c = e.lerp(g, i / n)
            M.turned([(0.2, -2.2), (0.19, 0.55), (0.0, 0.57)], pale, 12, "post").location = c
    iron = Q.metal((46, 44, 46), 0.55, "m_chain", 0.4)
    for s0, s1, n in ((20.5, 27.5, 9), (30.0, 40.0, 11)):
        T.chain_posts([a + way * (s0 + (s1 - s0) * i / (n - 1)) + inland * 0.25 for i in range(n)], 0.95, iron, 0.045, 0.1)
    # The coach that waits, its horses to the left.
    R.coach(Vector((13.4, 26.6, 0)), math.radians(156), False)
    for s, k in ((-0.42, 4.2), (0.42, 4.75)):
        c = Vector((13.4, 26.6, 0)) + Vector((math.cos(math.radians(156)), math.sin(math.radians(156)), 0)) * k + Vector((-math.sin(math.radians(156)), math.cos(math.radians(156)), 0)) * s
        R.horse(c, 1.85, 156 - 90, (1.25, 0.8, 0.58))
    guard = E.Person("guard", GUARD, T.green_guard)
    driver = E.Person("guard", GUARD, coachman, kind="coachman")
    seat = driver.shape(sitting())
    driver.standing(seat, Vector((13.4, 26.6, 0.72)) + Vector((math.cos(math.radians(156)), math.sin(math.radians(156)), 0)) * 1.8, 156)
    # The guards who run out of the alley, four by four, and the officer who waits for them.
    steps = [guard.shape(E.walk(i / 12, 30, 26, 30, 7)) for i in range(12)]
    still = T.attention(guard)
    squad = []
    rnd = random.Random(4)
    for i in range(4):
        for j in range(4):
            squad.append((guard.standing(steps[0], (0, 0, 0), 0), i, j, rnd.uniform(0, 1), rnd.uniform(-0.09, 0.09)))
    lead = [(0, (-5.7, 12.9)), (10, (-4.2, 14.2)), (20, (-2.7, 15.1)), (32, (-0.7, 15.6)), (45, (1.4, 15.7)), (60, (3.9, 15.6)), (71, (5.7, 15.4))]
    officer = guard.standing(still[0], (0, 0, 0), -90)
    # The alley's houses: weathered boards at the left, sandstone with dark windows at the right.
    before = set(bpy.data.objects)
    board = Q.wood((128, 112, 100), "m_boards", "z", (0.3, "y"), 0.5)
    M.box((-6.0, 0, 6.0), (12.0, 16.0, 13.0), board)
    M.box((0.03, 8.0, 6.0), (0.16, 0.2, 13.0), board)
    made = since(before)
    for o in made:
        o.visible_shadow = False                # the sun is let in past it, as in the original; what stands behind us throws the shade
    left = carried(made, "left")
    M.box((-7.5, -7.0, 2.0), (9.0, 9.0, 8.0), board).visible_camera = False
    left.location = (0, 2.0, 0)
    edge = [(0, 77), (8, 63), (16, 49), (24, 33), (32, 18), (40, 0), (46, -16), (70, -60)]
    f = R.Front((4.05, 7.5), (0, -1), (-1, 0))
    brick = T.bricks("m_sandstone", (188, 150, 98), (0.36, 0.17), 1.0)
    brown, trim, dark_ = Q.simple((84, 54, 40), 0.85, 0.15, "m_alleyband", 0.35, 5, 0.5), Q.simple((226, 214, 190), 0.9, 0.1, "m_alleytrim", 0.3, 6), R.pane("m_alleypane", (20, 16, 18), 0.15)
    frame = Q.wood((52, 34, 28), "m_alleyframe", "z", None, 0.3)
    f.wall(0, 17, -0.3, 7.6, brick)
    M.straight_wall((4.2, 7.5), (12.0, 7.5), -0.3, [(0, 7.6), (1, 7.6)], brick, 0.3)
    big = T.round_window(1.5, 2.5, trim, frame, dark_)
    low = T.square_window(1.3, 1.9, brown, frame, dark_, 2, 2, 0.0, 0.16)
    for k in range(5):
        f.put(big, 2.0 + 3.1 * k, 4.2, 0.03)
        f.put(low, 2.0 + 3.1 * k, 0.75, 0.03)
    for z, h, o in ((3.1, 0.22, 0.14), (3.32, 0.2, 0.26), (3.52, 0.1, 0.16), (7.1, 0.2, 0.14), (7.3, 0.3, 0.34)):
        f.box(8.0, z, 17.2 + 2 * o, h, o, 0.7, brown)
        M.box((8.1, 7.5 + o - 0.3, z + h / 2), (8.4 + 2 * o, 0.7, h), brown)
    slate = R.SH_tiles((132, 104, 92))
    c = [Vector(p_) for p_ in ((3.6, 8.0, 7.6), (3.6, -9.5, 7.6), (12.4, -9.5, 7.6), (12.4, 8.0, 7.6))]
    top = [Vector((8.0, 3.6, 9.9)), Vector((8.0, -5.1, 9.9))]
    for face in ((c[0], c[1], top[1], top[0]), (c[3], c[0], top[0])):
        R.sheet(face, slate, "roof")
    # Casks and crates in the shade before us.
    wood_ = (150, 118, 80)
    for x, y, z, r, h, turn in ((-3.0, 1.9, 0, 0.36, 0.95, 10), (-2.75, 2.75, 0, 0.36, 0.95, 80), (-3.9, 1.2, 0, 0.36, 0.95, 40), (2.35, 1.9, 0, 0.36, 0.95, 30), (2.95, 2.5, 0, 0.36, 0.95, 120)):
        M.cask((x, y, z), r, h, (96, 74, 54), turn)
    for x, y, z, r, turn in ((-4.4, 0.6, 0.0, 0.34, 84), (2.2, 1.5, 0.95, 0.33, 66)):
        R.lying(Vector((x, y, z)), r, 0.9, (96, 74, 54), turn, 40)
    for x, y, z, size, turn in ((-2.0, 1.2, 0, (0.8, 0.7, 0.8), 0.05), (-1.2, 0.5, 0, (0.95, 0.7, 0.45), -0.06), (3.2, 1.7, 0, (0.8, 0.8, 0.85), 0.1), (3.45, 1.0, 0, (0.7, 0.7, 0.6), -0.15), (-2.9, 0.4, 0, (0.8, 0.8, 0.6), 0.12)):
        R.crate((x, y, z), size, turn, wood_)

    def animate(n):
        look(n)
        sea.set(n)
        far = 1.267 - 0.267 * n / 70
        for k, (o, p_) in enumerate(ships):
            o.location = (p_.x * far, p_.y * far, level + 0.25 * math.sin(n * 0.12 + k * 1.7))
            o.rotation_euler = (math.radians(0.9 * math.sin(n * 0.1 + 2.1 * k)), math.radians(0.7 * math.sin(n * 0.13 + k)), 0)
        x, y = path(lead, n)
        nx, ny = path(lead, n + 1)
        yaw = math.degrees(math.atan2(ny - y, nx - x)) - 24
        w = Vector((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))
        side = Vector((-w.y, w.x, 0))
        gone = sum(math.dist(path(lead, k), path(lead, k + 1)) for k in range(n))
        for o, i, j, own, off in squad:
            o.data = steps[int((gone / E.reach(GUARD, 30) + 0.08 * own) * 12) % 12]
            p_ = Vector((x, y, 0)) + w * (1.3 * (i - 1.5) + off) + side * (1.15 * (j - 1.5) - off)
            o.location, o.rotation_euler = p_, (0, 0, math.radians(yaw + 25 * off))
        spot = path([(0, (0.0, 17.5)), (16, (0.35, 17.0)), (24, (-0.1, 17.4)), (40, (-2.1, 18.2)), (55, (-3.0, 18.6)), (70, (-3.2, 18.6))], n)
        nxt = path([(0, (0.0, 17.5)), (16, (0.35, 17.0)), (24, (-0.1, 17.4)), (40, (-2.1, 18.2)), (55, (-3.0, 18.6)), (70, (-3.2, 18.6))], n + 1)
        moved = math.dist(spot, nxt)
        officer.data = steps[(n * 12 // 11) % 12] if moved > 0.045 else still[0]
        officer.location = (*spot, 0)
        officer.rotation_euler = (0, 0, math.atan2(nxt[1] - spot[1], nxt[0] - spot[0]) if moved > 0.045 else math.radians(-78))
        px = path(edge, n)
        ahead = T.seen(cam, px, 184, 1.0) - Vector(cam.location)
        left.location.x = cam.location.x + ahead.x / ahead.y * (left.location.y + 8.1 - cam.location.y)
        return cam

    return animate


def coachman(n, c, k):
    """The guard made the prince's coachman: a blue coat, a yellow hat."""
    r, g, b = n.node("SeparateColor", c).outputs[:3]
    green = n.span(n.math("SUBTRACT", g, n.math("MAXIMUM", r, b)), 0.012, 0.05, 0.0, 1.0)
    light = n.math("ADD", n.math("ADD", n.math("MULTIPLY", r, 0.3), n.math("MULTIPLY", g, 0.5)), n.math("MULTIPLY", b, 0.2))
    c = n.mix(green, c, n.times(S.lin(44, 84, 168), n.math("ADD", 0.12, n.math("MULTIPLY", g, 4.2))))
    hat = n.math("MULTIPLY", n.span(k, 0.80, 0.82, 0.0, 1.0), n.span(light, 0.03, 0.06, 1.0, 0.0))
    return n.mix(hat, c, n.times(S.lin(226, 186, 84), n.math("ADD", 0.45, n.math("MULTIPLY", light, 14.0))))


def sitting(open_=6, forward=(26, 58)):
    """On a box, the reins in his hands."""
    p = E.hanging(33, 8)
    for s in "LR":
        p["thigh." + s], p["shin." + s], p["foot." + s] = (82, -10 + open_, 0), (-78, 0, 0), (0, 0, 0)
        p["arm." + s], p["fore." + s] = (forward[0], -33, 0), (forward[1], -8, 0)
    p["spine"], p["head"] = (6, 0, 0), (2, 0, 0)
    return p


# --- The town, for landing and square ------------------------------------------------------------------------

CORNER, ALONG = Vector((-4.5, -1.95, 0)), Vector((math.cos(math.radians(39)), math.sin(math.radians(39)), 0))
INLAND = Vector((-ALONG.y, ALONG.x, 0))
WATER, STAGE = -2.9, -2.4
at = lambda u, w, z=0.0: CORNER + ALONG * u + INLAND * w + Vector((0, 0, z))  # noqa: E731


def house_front(a, b):
    """The Front of a house whose face runs from a to b, a at the left for one who looks at it."""
    way = Vector((b[0] - a[0], b[1] - a[1], 0))
    long = way.length
    return R.Front(a, way[:2], (way.y, -way.x)), long


def town(fine):
    f, long = house_front((-25.3, 26.4), (-10.35, 39.4))
    T.pale_palace(f, long)
    f, long = house_front((-10.3, 39.45), (6.5, 54.6))
    T.ochre_house(f, long)
    f, long = house_front((6.6, 55.2), (22.8, 43.0))
    T.gothic_palace(f, long)
    f, long = house_front((22.9, 43.0), (41.0, 47.4))
    T.tower_house(f, long)
    f, long = house_front((-47.0, 20.5), (-25.6, 26.2))
    T.brown_house(f, long)
    earth, pale, wall = T.paving(), T.bank_stone(), R.masonry("m_quaywall", (118, 108, 94), (0.62, 0.26), 1.2)
    T.strip(at(0, 4.4), at(64, 4.4), at(64, 60), at(0, 60), earth, fine, 0.03, 4, "ground")
    e = at(0, 60)
    T.strip(CORNER + Vector((0, 0.9, 0)), at(0, 60), Vector((-75, e.y, 0)), Vector((-75, CORNER.y + 0.9, 0)), earth, fine, 0.03, 9, "ground")
    T.strip(at(0, 0), at(64, 0), at(64, 4.5), at(0, 4.5), pale, 0.09, 0.05, 6)
    T.strip(at(0, 0), at(64, 0), at(64, -2.0, STAGE - 0.7), at(0, -2.0, STAGE - 0.7), pale, 0.09, 0.09, 7)
    # Its end, from the wall's corner out to its foot: nothing is seen between the two.
    T.strip(at(0.14, 0.4, 0.10), at(0.14, -2.0, STAGE - 0.62), at(0.14, -2.0, WATER - 1.0), at(0.14, 0.4, WATER - 1.0), pale, 0.09, 0.03, 8)
    M.straight_wall((-75, CORNER.y + 0.2), (CORNER.x + 0.14, CORNER.y + 0.2), WATER - 1.0, [(0, 0.02), (1, 0.02)], wall, 0.6)
    R.sided(M.box(((CORNER.x - 75) / 2, CORNER.y + 0.42, 0.03), (75 + CORNER.x, 1.05, 0.16), R.masonry("m_coping", (124, 116, 100), (1.1, 0.53), 0.8)))
    # The two ramps and the landing stage.
    wood, dark = Q.wood((150, 104, 58), "m_ramp", "x", None, 0.45), Q.wood((112, 78, 44), "m_rampdark", "x", None, 0.4)
    rnd = random.Random(8)
    for u, wide in ((1.65, 2.9), (17.4, 2.7)):
        T.planks(at(u, 0.02, 0.17), at(u + wide, 0.02, 0.17), at(u + wide, -2.12, STAGE + 0.10), at(u, -2.12, STAGE + 0.10), wood, dark, 0.26, 0.1, rnd)
    T.planks(at(0.9, -3.6, STAGE), at(0.9, -1.9, STAGE), at(46, -1.9, STAGE), at(46, -3.6, STAGE), Q.wood((176, 122, 68), "m_stage", "x", None, 0.45), wood, 0.3, 0.12, rnd)
    t = V.Parts()
    for k in range(30):
        t.tube("p", [at(1.0 + 1.55 * k, -3.62, STAGE + 0.16), at(1.0 + 1.55 * k, -3.62, WATER - 1.0)], 0.13, 9)
    t.done({"p": dark}, ID, {})
    iron = Q.metal((46, 44, 46), 0.55, "m_chain", 0.4)
    for u0, u1, n in ((5.4, 13.0, 10), (24.5, 32.0, 10)):
        T.chain_posts([at(u0 + (u1 - u0) * k / (n - 1), 1.0) for k in range(n)], 0.78, iron)


def ranked(guard, still):
    """The guard drawn up before the houses, three deep."""
    a, b = Vector((-23.5, 18.2, 0)), Vector((12.6, 43.4, 0))
    way = (b - a).normalized()
    back = Vector((-way.y, way.x, 0))
    yaw = math.degrees(math.atan2(-back.y, -back.x))
    places, rnd = [], random.Random(12)
    long = (b - a).length
    for row in range(3):
        s = 0.0
        while s < long:
            block = int(s / 6.4)
            if s % 6.4 < 5.4:
                places.append(a + way * (s + rnd.uniform(-0.05, 0.05) + 0.35 * (row % 2)) + back * (1.05 * row + 0.5 * math.sin(block * 2.3) + rnd.uniform(-0.06, 0.06)))
            s += 0.82
    return T.ranks(guard, still, places, yaw)


SUN = (128, 36, 4.3, (255, 238, 212), 0.8)


def waiting_coach(guard):
    """The coach in the square with its horses, the coachman on the near one, a footman up behind."""
    p, yaw = Vector((1.2, 14.15, 0)), math.radians(20.5)
    R.coach(Vector((0, 0, 0)), 0, False)
    o = bpy.context.scene.objects[-1] if bpy.context.scene.objects[-1].name.startswith("coach") else next(o for o in bpy.data.objects if o.name.startswith("coach"))
    o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(1.85, 4) @ Matrix.Diagonal((1, 0.92, 0.94, 1))
    w, side = Vector((math.cos(yaw), math.sin(yaw), 0)), Vector((-math.sin(yaw), math.cos(yaw), 0))
    for s, k in ((-0.62, 6.6), (0.66, 6.5)):
        R.horse(p + w * k + side * s, 2.35, math.degrees(yaw) - 90, (1.25, 0.8, 0.58) if s < 0 else (1.4, 0.86, 0.6))
    driver = E.Person("guard", GUARD, coachman, kind="coachman")
    riding = sitting(34, (30, 50))
    for s in "LR":
        riding["thigh." + s] = (52, 26, 0)
        riding["shin." + s] = (-58, -14, 0)
    driver.standing(driver.shape(riding), p + w * 6.25 + side * -0.62 + Vector((0, 0, 1.0)), math.degrees(yaw))
    foot = E.hanging(20, 40)
    guard.standing(guard.shape(foot), p - w * 0.75 + Vector((0, 0, 1.12)), math.degrees(yaw))
    return p, w, side


# --- landing, 71..131 ----------------------------------------------------------------------------------------

def landing():
    cam = T.camera()
    T.aim(cam, (1.25, -38.1, -0.4), -1.5)
    T.sky(0.85, -0.05, 0.02, tone=(0.72, 0.84, 0.98), haze=(164, 190, 226), haze_height=0.30, haze_most=0.55, light=0.8, low=(140, 176, 220), high=(48, 92, 170))
    M.sun(*SUN)
    town(0.4)
    guard = E.Person("guard", GUARD, T.green_guard)
    still = T.attention(guard)
    ranked(guard, still)
    waiting_coach(guard)
    v = Water(cam, WATER, deep=(12, 54, 74), body=(36, 110, 130), haze=(120, 160, 180), haze_from=30.0, haze_reach=200.0, haze_most=0.4, ripple=1.5, crest=(130, 186, 204), rough=0.12, caps=0.7, rows=760, cols=1200, swell=0.5)
    glints(v.o)
    # She comes in from the right, her sails clewed up but the fore and the main, one furled under the bowsprit.
    scale, yaw = 2.3, 157
    before = set(bpy.data.objects)
    V.ship("galleon", (0, 0, 0), 0, -20, sails=(226, 216, 196), worn=0.9, light=0.3, scale=scale, seed=9, val=0.62, sat=0.6, rig=incoming, thin=1.0)
    ship = carried(since(before))
    stem = [(71, (3.4, -9.8)), (131, (-7.4, -9.8))]
    fig = guard.standing(still[0], (0, 0, 0), 0)
    fig.parent, fig.location = ship, (0.6 * scale, -0.8 * scale, 1.72 * scale)

    def animate(f):
        k = (f - 71) / 60
        x, y = (stem[0][1][q] + (stem[1][1][q] - stem[0][1][q]) * (k + 0.06 * math.sin(math.pi * k)) for q in (0, 1))
        a = math.radians(yaw)
        w = Vector((math.cos(a), math.sin(a), 0))
        mid = Vector((x, y, WATER)) - w * 4.6 * scale
        ship.location = mid + Vector((0, 0, 0.05 * math.sin(f * 0.17)))
        ship.rotation_euler = (math.radians(0.7 * math.sin(f * 0.13)), math.radians(0.5 * math.sin(f * 0.11 + 1)), a)
        v.set(f, [O.wake(mid, yaw, 9.6 * scale, 2.7 * scale, 0.75, 0.5)])
        return cam

    return animate


def berthed(r, brace):
    """The same without the boom over her stern, which the original's square does not show."""
    incoming(r, brace, False)


def incoming(r, brace, boom=True):
    """The galleon coming to her berth: a course on the fore and the main mast, the rest made fast, a furled spritsail."""
    for foot, truck, thick, top, tier in (((1.75, 0, 1.0), (1.45, 0, 9.0), 0.14, 5.1, (7.6, 2.0, 3.0, 2.2)), ((-0.7, 0, 1.0), (-1.05, 0, 11.0), 0.16, 5.6, (8.6, 2.3, 3.2, 2.6))):
        r.square_mast(foot, truck, (top, top + 3.3), (tier,), brace, 1.25, 1.8, thick, 0.42, basket=True)
    for foot, truck, thick, top, fore, peak in (((-2.35, 0, 1.6), (-2.7, 0, 8.3), 0.12, 6.0, (-0.1, 0.32, 4.65), (-4.0, 0.32, 6.3)), ((-3.95, 0, 2.6), (-4.25, 0, 8.75), 0.11, 6.7, (-1.75, 0.32, 5.0), (-5.6, 0.32, 6.65))):
        up = r.mast(foot, truck, thick)
        r.top(up(top), 0.32, True)
        r.tube("spar", [fore, Vector(fore).lerp(Vector(peak), 0.45), peak], [0.03, 0.06, 0.025], 8)
        r.furled(fore, peak, 0.13, 14)
        for s in (1, -1):
            r.shrouds([(foot[0] + 0.1 - 0.2 * k, s * 0.72, 2.75 if foot[0] > -3 else 3.35) for k in range(4)], up(top - 0.1), 12)
        r.rope(peak, up(truck[2] - 0.2), 0.011)
    # The bowsprit reaches far out, its yard square across it with the sail made fast along it.
    r.tube("spar", [(4.0, 0, 2.0), (6.2, 0, 3.05), (8.4, 0, 4.1)], [0.11, 0.08, 0.035], 9)
    r.tube("spar", [(6.7, 1.75, 3.05), (6.7, 0, 3.1), (6.7, -1.75, 3.05)], [0.03, 0.05, 0.03], 8)
    r.furled((6.72, 1.7, 3.02), (6.72, -1.7, 3.02), 0.13, 9)
    if boom:
        r.tube("spar", [(-4.6, 0.0, 2.85), (-6.45, 0.0, 3.55)], [0.07, 0.04], 8)
    for a, c in (((1.5, 0, 8.4), (8.2, 0, 4.0)), ((1.6, 0, 5.1), (6.4, 0, 3.1)), ((-1.0, 0, 9.9), (1.6, 0, 5.4)), ((-0.85, 0, 5.5), (1.7, 0, 2.2)), ((-2.6, 0, 6.2), (-0.8, 0, 2.6)), ((-4.2, 0, 6.9), (-2.4, 0, 3.6)), ((-2.7, 0, 8.0), (-1.0, 0, 6.0))):
        r.rope(a, c, 0.014)


def glints(sea, near=10.5, size=1.5):
    """The sun on the waves: short flat sparks on their crests, which light up as a wave comes under them and go out behind it. As the
    original has them, `size` of its pixels across and as thick in the picture close to us as further off. near: how far off every
    other patch of the water could have one (metres). Each is a facet turned so that it mirrors the sun to our eye, so none is in the shade."""
    m = sea.active_material
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    sun = max((o for o in bpy.context.scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), key=lambda o: o.data.energy)
    bpy.context.view_layer.update()
    lift = np.empty(len(sea.data.vertices), np.float32)
    sea.data.attributes["lift"].data.foreach_get("value", lift)
    low, top = (float(v) for v in np.quantile(lift, (0.45, 0.97)))
    cells = n.t.nodes.new("ShaderNodeTexVoronoi")
    cells.voronoi_dimensions = "2D"
    across = 3.4                                                 # patches to a metre
    n.put(cells.inputs["Vector"], n.node("VectorMath", n.where(), (across, 7.5, 1.0), operation="MULTIPLY").outputs[0])
    cells.inputs["Scale"].default_value = 1.0
    far = n.node("CameraData").outputs["View Distance"]
    own, other = n.node("SeparateColor", cells.outputs["Color"]).outputs[:2]
    crest = n.span(n.node("Attribute", attribute_name="lift").outputs["Fac"], low, top, 0.0, 2.6)
    share = n.math("MINIMUM", n.math("MULTIPLY", n.math("POWER", n.math("DIVIDE", near, far), 3.0), 0.5), 0.9)
    wide = n.math("MINIMUM", n.math("MULTIPLY", n.math("MULTIPLY", far, across * size / 2 / T.FOCUS), n.span(other, 0.0, 1.0, 0.7, 1.7)), 0.34)
    inside = n.span(n.math("DIVIDE", cells.outputs["Distance"], wide), 0.8, 1.2, 1.0, 0.0)
    some = n.math("MULTIPLY", n.math("GREATER_THAN", own, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", share, crest))), inside)
    some = n.math("MULTIPLY", some, n.span(far, 60.0, 160.0, 1.0, 0.0))
    half = n.node("VectorMath", n.node("NewGeometry").outputs["Incoming"], tuple(sun.matrix_world.to_3x3() @ Vector((0, 0, 1))), operation="ADD").outputs[0]
    facet = n.t.nodes.new("ShaderNodeBsdfAnisotropic")
    facet.inputs["Color"].default_value, facet.inputs["Roughness"].default_value = (*S.lin(255, 252, 244), 1.0), 0.34
    n.put(facet.inputs["Normal"], n.node("VectorMath", half, operation="NORMALIZE").outputs[0])
    end = next(q for q in n.t.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"]
    mix = n.t.nodes.new("ShaderNodeMixShader")
    water = end.links[0].from_socket
    n.put(mix.inputs[0], some)
    n.t.links.new(water, mix.inputs[1])
    n.t.links.new(facet.outputs[0], mix.inputs[2])
    n.t.links.new(mix.outputs[0], end)


# --- square, 223..313 ----------------------------------------------------------------------------------------

SQUARE = [(223, (-4.24, -26.58, 5.06), 4.62, -6.71), (228, (-4.10, -24.61, 4.92), 4.60, -6.71), (233, (-3.78, -22.54, 4.77), 4.41, -6.76), (238, (-3.43, -20.41, 4.61), 4.19, -6.87), (243, (-3.06, -18.21, 4.49), 3.93, -7.02),
          (248, (-2.68, -16.01, 4.39), 3.63, -7.23), (253, (-2.32, -13.79, 4.27), 3.31, -7.44), (258, (-1.96, -11.68, 4.17), 2.96, -7.68), (263, (-1.61, -9.64, 4.08), 2.58, -7.98), (268, (-1.28, -7.68, 3.95), 2.17, -8.26),
          (273, (-0.97, -5.86, 3.80), 1.75, -8.53), (278, (-0.70, -4.22, 3.69), 1.34, -8.84), (283, (-0.47, -2.78, 3.63), 0.95, -9.16), (288, (-0.28, -1.60, 3.59), 0.59, -9.45), (293, (-0.14, -0.72, 3.57), 0.29, -9.67),
          (298, (-0.05, -0.18, 3.55), 0.11, -9.80), (303, (0.0, 0.0, 3.55), 0.03, -9.85), (313, (0.0, 0.0, 3.55), 0.0, -9.86)]


def square():
    cam = T.camera()

    def look(f):
        T.aim(cam, path([k[:2] for k in SQUARE], f), path([(k[0], k[2]) for k in SQUARE], f), path([(k[0], k[3]) for k in SQUARE], f))

    look(223)
    T.sky(0.85, -0.05, 0.02, tone=(0.72, 0.84, 0.98), haze=(164, 190, 226), haze_height=0.30, haze_most=0.55, light=0.8, low=(140, 176, 220), high=(48, 92, 170))
    M.sun(*SUN)
    town(0.12)
    guard = E.Person("guard", GUARD, T.green_guard)
    still = T.attention(guard)
    ranked(guard, still)
    p, w, side = waiting_coach(guard)
    v = Water(cam, WATER, deep=(12, 54, 74), body=(36, 110, 130), haze=(120, 160, 180), haze_from=30.0, haze_reach=200.0, haze_most=0.4, ripple=1.5, crest=(130, 186, 204), rough=0.12, caps=0.7, rows=560, cols=900, swell=0.5, wide=1.4)
    glints(v.o)
    # The ship lies at the wall by our left, her stern to us.
    V.ship("galleon", (-12.2 - 4.9 * 1.9, -4.7, WATER), 180, 0, sails=(226, 216, 196), worn=0.9, light=0.3, scale=1.9, seed=9, val=0.9, sat=0.9, tint=(1.15, 0.92, 0.66), rig=berthed)
    # Those who salute as he passes, and those who stand by the horses.
    actors = []
    for x, y, yaw, k0 in ((-10.7, 10.2, -40, 226), (-7.9, 10.6, -50, 229), (4.9, 10.95, 128, 292), (7.7, 13.0, 170, 296)):
        actors.append((E.Actor(guard), (x, y, 0), yaw, k0))
    front = E.Actor(guard)
    prince = E.Actor(E.Person("prince", PRINCE))
    way = [(223, (-3.98, 6.52)), (240, (-2.6, 7.85)), (256, (-1.26, 9.02)), (285, (0.95, 10.55)), (300, (2.05, 11.5)), (309, (2.72, 12.2)), (313, (2.92, 12.45))]

    def animate(f):
        look(f)
        v.set(f)
        for a, place, yaw, k0 in actors:
            a.set(T.saluting(guard, min(1.0, max(0.0, (f - k0) / 9)), 0), place, yaw)
        front.set(E.merged(E.hanging(), {"head": (0, 0, 8 * math.sin(f * 0.05)), "spine": (0.6 * math.sin(f * 0.21), 0, 0)}), (-2.71, 23.5, 0), -78)
        x, y = path(way, f)
        a, b = path(way, f - 2), path(way, f + 2)
        gone = sum(math.dist(path(way, k), path(way, k + 1)) for k in range(223, f))
        slow = smooth((f - 304) / 8)
        prince.set(E.walk(gone / E.reach(PRINCE, 21) + 0.1, 21 * (1 - 0.6 * slow), 15 * (1 - slow), 22, 2), (x, y, 0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        return cam

    return animate


# --- quay, 132..222 ------------------------------------------------------------------------------------------

def deck(objs, x, y, high=30.0):
    """How high the topmost thing of the hull is under a point."""
    dep = bpy.context.evaluated_depsgraph_get()
    best = None
    for o in objs:
        if o.type != "MESH":
            continue
        inv = o.matrix_world.inverted()
        ok, hit, *_ = o.evaluated_get(dep).ray_cast(inv @ Vector((x, y, high)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
        if ok:
            z = (o.matrix_world @ hit).z
            best = z if best is None else max(best, z)
    return best


def moored(r, brace):
    """Her great courses hang loose, grey and patched, from the yards of all three masts."""
    for foot, truck, thick, top, tier in (((1.75, 0, 1.0), (1.45, 0, 9.0), 0.14, 5.1, (5.6, 2.3, 2.75, 2.5)), ((-0.7, 0, 1.0), (-1.05, 0, 11.0), 0.16, 5.8, (6.0, 2.6, 2.5, 2.9))):
        r.square_mast(foot, truck, (top, top + 3.3), (tier, (8.2, 1.7)), brace, 1.25, 1.8, thick, 0.36, basket=True)
    up = r.mast((-2.75, 0, 1.6), (-3.1, 0, 8.6), 0.12)
    r.top(up(6.0), 0.32, True)
    b = math.radians(brace)
    head = r.yard(up(5.4) + Vector((0.16, 0, 0)), 2.0, brace, 0.06)
    r.square([p - Vector((0, 0, 0.05)) for p in head], [Vector((-2.4 + 0.3 * math.cos(b), s * 2.0, 3.3)) for s in (1, -1)], (0.5, -0.3, 0), 0.07)
    for s in (1, -1):
        r.shrouds([(-2.65 - 0.2 * k, s * 0.85, 2.75) for k in range(5)], up(5.9), 13)
    up = r.mast((-4.1, 0, 2.6), (-4.35, 0, 8.2), 0.1)
    for s in (1, -1):
        r.shrouds([(-4.0 - 0.18 * k, s * 0.7, 3.4) for k in range(4)], up(6.2), 11)
    r.tube("spar", [(4.0, 0, 2.0), (6.2, 0, 3.05), (8.4, 0, 4.1)], [0.11, 0.08, 0.035], 9)
    for a, c in (((1.5, 0, 8.4), (8.2, 0, 4.0)), ((-1.0, 0, 9.9), (1.6, 0, 5.4)), ((-0.85, 0, 5.8), (1.7, 0, 2.2)), ((-2.9, 0, 7.8), (-0.9, 0, 3.0)), ((-4.2, 0, 7.6), (-2.8, 0, 3.6)), ((-4.3, 0, 8.0), (-3.0, 0, 6.2))):
        r.rope(a, c, 0.014)


def white_sailor(n, c, k):
    """The sailor in white canvas with a white cap."""
    r, g, b = n.node("SeparateColor", c).outputs[:3]
    light = n.math("ADD", n.math("ADD", n.math("MULTIPLY", r, 0.3), n.math("MULTIPLY", g, 0.5)), n.math("MULTIPLY", b, 0.2))
    skin = n.math("MULTIPLY", n.span(n.math("SUBTRACT", r, b), 0.05, 0.12, 0.0, 1.0), n.span(k, 0.50, 0.52, 1.0, 1.0))
    cloth = n.times(S.lin(212, 208, 196), n.math("ADD", 0.55, n.math("MULTIPLY", light, 0.9)))
    return n.mix(skin, cloth, c)


def quay():
    cam = T.camera()
    T.aim(cam, (0, 0, 2.41), 0)
    T.sky(0.8, 0.02, 0.05, tone=(0.64, 0.79, 0.98), haze=(146, 180, 224), haze_height=0.22, haze_most=0.5, light=0.8, low=(140, 176, 220), high=(48, 92, 170))
    M.sun(208, 40, 4.4, (255, 240, 214), 0.8)
    level = -1.25
    guard = E.Person("guard", GUARD, T.green_guard)
    # She lies askew to us, her stern far off at the left.
    scale, yaw = 2.5, -45
    w, out = Vector((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)), Vector((math.sin(math.radians(45)), math.cos(math.radians(45)), 0))
    middle = Vector((-9.6, 26.0, level)) + w * 4.75 * scale + out * 1.27 * scale
    before = set(bpy.data.objects)
    hull = V.ship("galleon", middle, yaw, -6, sails=(186, 174, 154), worn=1.2, light=0.24, scale=scale, seed=31, val=0.66, sat=0.7, tint=(1.0, 0.95, 0.78), rig=moored)
    bpy.context.view_layer.update()
    on_ship = lambda x, y: middle + w * x * scale - out * -y * scale  # noqa: E731
    solid = [o for o in hull if o.name.split(".")[0] not in ("cloth", "rope", "spar", "flag")]
    high = lambda p: deck(solid, p.x, p.y) or 3.2  # noqa: E731
    # The guards on her, three on the stern deck and one on the forecastle.
    still = T.attention(guard)
    for x, y, look in ((-3.3, -0.62, -110), (-3.0, -0.70, -80), (-3.75, -0.5, -120)):
        p = on_ship(x, y)
        guard.standing(still[1], (p.x, p.y, high(p)), look)
    fore = E.Actor(guard)
    p = on_ship(2.35, -0.72)
    fore_at = Vector((p.x, p.y, high(p)))
    head = on_ship(1.42, -1.2)
    head.z = 3.3
    foot = Vector((-1.95, 10.3, 0.06))
    white = E.Actor(E.Person("sailor", SAILOR, white_sailor, kind="white"))
    on_deck = on_ship(1.35, -0.72)
    on_deck.z = min(head.z, high(on_deck))
    prince = E.Actor(E.Person("prince", PRINCE * 0.93))
    ship = carried([o for o in since(before) if o.parent is None and o not in (fore.o, white.o, prince.o)], "ship")
    # The quay, the water beside her and the sea behind.
    a, b = Vector((-9.9, 25.9, 0)) - w * 60, Vector((-9.9, 25.9, 0)) + w * 60
    earth = R.cobble("m_quay", ((58, 60, 48), (98, 98, 80), (132, 128, 108)), 0.8, 0.8)
    T.strip(a, b, b - out * 70, a - out * 70, earth, 0.3, 0.04, 4)
    M.straight_wall((a.x, a.y), (b.x, b.y), level - 1, [(0, 0.05), (1, 0.05)], R.masonry("m_quayside", (112, 106, 88), (0.7, 0.3), 1.2), 0.5)
    v = Water(cam, level, deep=(4, 32, 74), body=(14, 78, 140), haze=(96, 140, 196), haze_from=40.0, haze_reach=260.0, haze_most=0.6, ripple=1.4, crest=(120, 170, 214), rough=0.2, rows=420, cols=700, foot=12.0)
    # What stands on the quay.
    wood, cask = (158, 124, 84), (112, 84, 56)
    g = lambda px, py, z=0.0: T.ground(cam, px, py, z)  # noqa: E731
    for px, py, r, h in ((30, 366, 0.36, 0.72), (92, 352, 0.36, 0.72), (596, 372, 0.30, 0.1), (628, 362, 0.42, 0.62)):
        p = g(px, py)
        M.cask((p.x, p.y, 0), r, h, cask, px)
    for px, py, size, turn in ((52, 322, (0.92, 0.8, 0.78), 0.06), (118, 372, (1.05, 0.9, 0.36), 0.2), (136, 344, (0.72, 0.7, 0.56), -0.1), (90, 398, (1.3, 0.8, 0.5), 0.04)):
        p = g(px, py)
        R.crate((p.x, p.y, 0), size, turn, wood)
    p = g(524, 336)
    white_ = Q.simple((206, 202, 186), 0.85, 0.12, "m_bollard", 0.35, 14, 0.9)
    M.turned([(0.0, 0.0), (0.27, 0.0), (0.22, 0.06), (0.155, 0.16), (0.15, 0.3), (0.2, 0.38), (0.29, 0.44), (0.30, 0.56), (0.22, 0.64), (0.0, 0.68)], white_, 28, "bollard").location = p
    # The board let down for him; its hinge is at her side.
    plank = T.planks(Vector((0, -0.62, 0)), Vector((0, 0.62, 0)), Vector((1, 0.62, 0)), Vector((1, -0.62, 0)), Q.wood((166, 144, 94), "m_gang", "y", None, 0.4), Q.wood((136, 114, 72), "m_gangdark", "y", None, 0.4), 0.021, 0.012)
    long = (foot - head).length
    lie = math.atan2(foot.z - head.z, math.hypot(foot.x - head.x, foot.y - head.y))
    plan = math.atan2(foot.y - head.y, foot.x - head.x)
    lines = V.plain("m_rope", (52, 40, 30), 0.2)
    from film_kit import Moving
    ropes = Moving()
    # The two who make her fast: one hauls, one coils down at the edge.
    sailor = E.Person("sailor", SAILOR)
    hauler, coiler = E.Actor(sailor), E.Actor(sailor)
    for who in (hauler, coiler):
        who.wear(E.kerchief(), "head", ID)
    white.wear(E.kerchief(red=(214, 210, 200)), "head", ID)
    haul_at, coil_at = g(88, 300), g(44, 257)
    watch = E.Actor(guard)
    watch_at = g(441, 331)
    hemp = Q.simple((150, 116, 70), 0.9, 0.1, "m_hempline", 0.35, 30, 0.5)
    bitt = on_ship(0.55, -1.22)
    bitt.z = 3.0
    aft = on_ship(-4.7, -0.6)
    aft.z = 5.6

    def animate(f):
        drift = Vector((0.45, -0.45, 0)) * (1 - smooth((f - 132) / 46))
        sway = Vector((0, 0, 0.03 * math.sin(f * 0.15)))
        ship.location = drift + sway
        v.set(f)
        t = f / 10
        # The hauler leans back and forward again, his hands on the line.
        pull = 0.5 - 0.5 * math.cos(f * 0.42)
        body = E.merged(E.hanging(), {"spine": (4 - 17 * pull, 0, 0), "thigh.L": (22 + 6 * pull, 0, 0), "shin.L": (-10 - 14 * pull, 0, 0), "foot.L": (6, 0, 0), "thigh.R": (-16 - 6 * pull, 0, 0), "shin.R": (-14, 0, 0), "foot.R": (20, 0, 0), "head": (6, 0, 0)})
        for s, y, x in (("L", 0.03, 0.30), ("R", -0.03, 0.20)):
            body = sailor.rig.reaching(body, s, (x - 0.10 * pull, y, 0.70 - 0.02 * pull), (0.0, 0.25 if s == "L" else -0.25, 0.55))
        aim = math.degrees(math.atan2(bitt.y - haul_at.y, bitt.x - haul_at.x))
        hauler.set(body, haul_at, aim)
        fist = hauler.o.matrix_world @ (Vector((0.27 - 0.10 * pull, 0.0, 0.70 + sailor.rig.up)) * SAILOR)
        squat = E.merged(E.hanging(25, 30), {"spine": (26, 0, 0), "thigh.L": (96, 0, 0), "shin.L": (-112, 0, 0), "foot.L": (16, 0, 0), "thigh.R": (20, 0, 0), "shin.R": (-104, 0, 0), "foot.R": (-32, 0, 0), "head": (14, 0, 0)})
        a_ = f * 0.5
        for s, k in (("L", 0.0), ("R", math.pi)):
            squat = sailor.rig.reaching(squat, s, (0.30 + 0.04 * math.cos(a_ + k), (0.06 if s == "L" else -0.06) + 0.05 * math.sin(a_ + k), 0.50), (0.0, 0.3 if s == "L" else -0.3, 0.5))
        coiler.set(squat, coil_at, -20)
        watch.set(T.saluting(guard, min(1.0, max(0.0, (f - 178) / 10)), 0), watch_at, 118)
        fore.set(T.saluting(guard, min(1.0, max(0.0, (f - 186) / 10)), -20), fore_at + drift + sway, -112)
        # The board is run out over the rail and let down to the quay.
        out_ = smooth((f - 134) / 26)
        fall = max(0.0, min(1.0, (f - 173) / 14))
        angle = math.radians(1.5) * (1 - fall ** 1.7) + lie * fall ** 1.7 - math.radians(1.8) * math.exp(-max(0, f - 187) / 3) * (f >= 187) * math.sin((f - 187) * 1.2)
        base = head + drift + sway
        plank.matrix_world = Matrix.Translation(base) @ Matrix.Rotation(plan, 4, "Z") @ Matrix.Rotation(-angle, 4, "Y") @ Matrix.Translation((-0.93 * long * (1 - out_), 0, 0)) @ Matrix.Diagonal((long, 1, 1, 1))
        came = smooth((f - 206) / 12)
        white_at = head + w * 0.05 + out * 0.42 - Vector((0, 0, 0.30)) + drift + sway
        tend = E.merged(E.hanging(), {"spine": (10, 0, 0), "head": (8, 0, 0)})
        for s, y in (("L", 0.09), ("R", -0.09)):
            tend = white.person.rig.reaching(tend, s, (0.24 + 0.05 * math.sin(f * 0.4 + y * 20) * (1 - fall), y, 0.72 + 0.14 * (1 - fall)), (0.0, y * 4, 0.55))
        away = out * 2.2 * came + w * 0.9 * came
        white.set(tend, white_at + away, math.degrees(plan) + 40 * came)
        start = head + out * 3.2 + Vector((0, 0, on_deck.z - head.z))
        come = max(0.0, min(1.0, (f - 202) / 17))
        step = start.lerp(head - out * 0.25, come)
        step.z = on_deck.z + (head.z + 0.05 - on_deck.z) * smooth((come - 0.7) / 0.3)
        prince.set(E.between(E.walk(come * 3.2 / E.reach(PRINCE, 20), 20, 14, 22), E.hanging(22, 16), smooth((come - 0.85) / 0.15)), step + drift + sway, math.degrees(plan))
        prince.o.hide_render = f < 203
        with ropes:
            r = V.Parts()
            b_, s_ = bitt + drift + sway, aft + drift + sway
            r.tube("h", [fist + (b_ - fist) * (i / 14) - Vector((0, 0, (0.75 - 0.6 * pull * smooth((f - 134) / 20)) * (1 - 0.72 * smooth((f - 134) / 26)) * 4 * (i / 14) * (1 - i / 14) * 0.5)) for i in range(15)], 0.026, 7)
            tail = Vector((haul_at.x - 0.3, haul_at.y - 0.15, 0.03))
            r.tube("h", [fist, fist + Vector((-0.2, -0.12, -0.35)), Vector((tail.x, tail.y, 0.35)), tail, tail + Vector((-0.5, 0.1, 0))], 0.024, 7)
            r.tube("h", [s_, s_.lerp(Vector((-16, 21, 3.6)), 0.5) - Vector((0, 0, 0.4)), Vector((-16, 21, 3.6))], 0.035, 7)
            r.tube("h", [Vector((coil_at.x + 0.62 + 0.24 * math.cos(q), coil_at.y - 0.2 + 0.24 * math.sin(q), 0.05 + 0.035 * q / math.tau)) for q in np.linspace(0, 6 * math.tau, 90)], 0.03, 6)
            if 160 < f < 190:
                tip = plank.matrix_world @ Vector((0.96, 0, 0))
                r.tube("h", [tip, base + Vector((0, 0, 2.6)) + out * 0.8], 0.014, 5)
            r.done({"h": hemp}, ID, {})
        return cam

    return animate
