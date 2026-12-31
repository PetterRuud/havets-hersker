"""The barrel of the intro (intro_films.py): someone sends it down on those who fight below (267 to 303), and it comes over us (304
to 322). The deck below is that of the shot that follows (intro_deck.waist); the barrel is pushed on the deck above it, and leaps from the
head of the steps. y is ahead, and the steps begin at y 0. The places were measured in the original's frames."""
import math

import bpy
from mathutils import Matrix, Vector

import end_town as T
import intro_cabin as IC
import intro_deck as D
import missions_scenes as M
import rank_sets as R
import ship_kit as K
from film_kit import path, shake, smooth

SAMPLES = {"push": 128, "over_us": 128}
RATE = 12.0
UP = 1.2                      # how high the upper deck lies


def push():
    cam = T.camera()
    cam.data.clip_start = 0.03
    s = D.stuffs((46, 30, 24))
    foot, bed = D.waist(cam, s)
    D.dead(bed)
    # The upper deck; steps go down from it between two walls that carry the rails.
    near = D.Q.wood((104, 88, 72), "m_neardeck", "x", (0.26, "y"), 0.5, 0.5, 0.35, 0.9, 0.04, 0.55)
    D.planks(-6, 6, -7, 0, near, UP)
    M.box((0, 0.03, UP / 2 - 0.03), (12, 0.08, UP), s["dark"])
    for i in range(5):
        M.box((-0.64, 0.24 + 0.40 * i, UP * (1 - (i + 1) / 6) / 2), (2.5, 0.42, UP * (1 - (i + 1) / 6)), near)
    for x, y0, y1, drop in ((-1.90, -0.45, 0.75, 0.62), (0.62, -0.10, 0.95, 0.56)):
        top = UP + 1.05
        M.put([(x + q, y, z) for q in (-0.07, 0.07) for y, z in ((y0, 0), (y1, 0), (y1, top - drop), (y0, top))], [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)], s["mast"], "wall")
        D.rail((x, y0, top), (x, y1, top - drop), 0.80, 4, s, fat=1.15)
        out = -1 if x < 0 else 1
        M.box((x + out * 0.62, y0, top + 0.85), (1.30, 0.16, 0.07), s["rail"])
    # Casks heaped at both ends of it.
    k = [D.cask(0.42, 1.12, col, s) for col in ((92, 80, 70), (84, 72, 62))]
    for i, (x, y, z, up, turn) in enumerate(((-2.42, -0.95, UP + 1.24, 1, 0), (-3.28, -1.10, UP + 1.24, 1, 40), (-2.55, -1.45, UP + 2.26, 0, 14), (-2.42, -0.95, UP + 0.12, 1, 0), (-3.28, -1.10, UP + 0.12, 1, 0), (1.12, -0.62, UP + 0.92, 0, 84), (1.30, -0.30, UP + 1.70, 0, 96), (1.12, -0.62, UP + 0.10, 0, 90))):
        o = M.again(k[i % 2], (x, y, z))
        o.rotation_euler = (math.radians(70 * i), math.pi / 2 if up else 0, math.radians(turn))
    for o in k:
        o.hide_render = True
    # Lanterns on their posts, nets and shrouds against the dark, red ropes across.
    for x, y, high in ((-2.75, 5.3, 2.35), (3.45, 6.0, 2.35)):
        D.lantern((x, y, high), 0.62, s, high, 26.0)
    for a, b, c, d, n, m in (((-4.6, 6.0, 0.3), (-2.9, 8.8, 0.3), (-2.4, 8.4, 9.5), (-2.6, 8.2, 9.5), 5, 30), ((3.4, 13.0, 1.0), (6.2, 11.0, 1.0), (2.4, 12.2, 10.0), (2.0, 12.4, 10.0), 9, 32), ((1.1, 15.8, 1.2), (3.4, 15.8, 1.2), (1.6, 13.4, 10.0), (1.0, 13.4, 10.0), 7, 30)):
        D.net(a, b, c, d, n, m, 0.013, s["tarred"])
    for z in (4.6, 5.1, 6.0):
        D.spar((-9, 14.6, z), (9, 13.4, z + 0.5), 0.045, 0.045, s, "spar")
    for x in (-2.9, -3.15, -2.55):
        D.rope((x, 3.6 + 2 * (x + 3), 9.0), (x - 0.1, 3.4 + 2 * (x + 3), 0.0), 0.024, s["rope"])
    c = D.Crates(((138, 118, 96), (126, 104, 84)), 5, 0.15)
    for x, y, z, w, turn in ((-3.05, 7.4, 0, 1.0, 14), (-1.95, 6.9, 0, 1.0, -22), (-4.3, 9.6, 0, 1.2, 6), (-4.2, 9.8, 1.05, 1.1, -4), (-1.1, 11.0, 1.1, 1.0, 8)):
        c.put((x, y, z), (w, w, 1.0), turn, int(x) % 2)

    men = [D.Fighter("kerchief"), D.Fighter("young", dye=D.moss), D.Fighter("bald", 1.80, dye=D.moss), D.Fighter("kerchief")]
    barrel = D.cask(0.50, 1.28, (112, 101, 88), s)
    hands = IC.Arm("L", 62, 2.0), IC.Arm("R", 62, 2.0)
    D.murk((3, 3, 5), (8, 9, 13), 0.10, 2.2, (60, 72, 100))
    fires = [(R.lamp(at, to, e, (q, q), col, spread).data, e) for at, to, e, q, col, spread in (
        ((2.6, 8.6, 3.6), (3.6, 11.2, 1.0), 170.0, 0.4, (255, 160, 84), 80),
        ((1.0, 5.8, 3.4), (1.95, 7.9, 1.3), 40.0, 0.3, (255, 178, 104), 60),
        ((-1.6, 3.0, 3.6), (-2.6, 5.4, 1.0), 48.0, 0.3, (255, 172, 104), 90),
        ((1.7, 2.6, 3.4), (-0.2, 4.4, 1.2), 30.0, 0.3, (255, 172, 104), 90),
        ((-0.2, 1.4, UP + 2.6), (-1.9, 0.2, UP + 1.4), 24.0, 0.2, (255, 166, 88), 70))]
    R.lamp((0.5, -5.5, UP + 3.4), (-0.4, -1.0, UP + 0.4), 80.0, (1.2, 1.2), (206, 204, 204), 70)
    R.lamp((-4.4, 1.6, 6.0), foot + Vector((-0.4, -0.5, 2.4)), 90.0, (0.6, 0.6), (255, 218, 190), 36)
    R.lamp((-3.6, 3.2, 5.2), (-2.4, 7.0, 0.8), 34.0, (0.5, 0.5), (236, 214, 196), 50)

    eye = [(267, (-1.00, -3.80, 1.35, 0.0, 0.0)), (273, (-0.90, -3.45, 1.38, 0.0, -0.6)), (280, (-0.70, -2.90, 1.45, -0.5, -2.0)), (287, (-0.50, -2.20, 1.62, -1.5, -5.0)), (295, (-0.40, -1.20, 1.86, -2.2, -10.0)), (303, (-0.35, -0.20, 2.12, -2.6, -16.0))]
    # It is heaved up, rolls ahead of the eye and leaps from the top step.
    way = [(265, (-1.55, -2.35, 0.50)), (267, (-1.46, -2.25, 0.52)), (270, (-1.20, -2.02, 0.68)), (273, (-0.96, -1.86, 0.76)), (277, (-0.88, -1.58, 0.72)), (280, (-0.76, -1.28, 0.63)), (287, (-0.58, -0.62, 0.55)), (295, (-0.42, 0.55, 0.73)), (303, (-0.24, 1.66, 0.72))]
    rise = {"spine": (34, 0, 0), "chest": (10, 0, 0), "thigh.L": (96, -14, 0), "shin.L": (-112, 0, 0), "thigh.R": (52, -14, 0), "shin.R": (-118, 0, 0), "arm.L": (52, -40, 0), "fore.L": (62, 0, 0), "arm.R": (20, -46, 0), "fore.R": (70, 0, 0)}

    def animate(f):
        t = f / RATE
        x, y, z, yaw, tip = path(eye, f)
        T.aim(cam, (x, y, UP + z), yaw, tip)
        x, y, z = path(way, f)
        c = Vector((x, y, UP + z))
        turn = path([(265, 8.0), (280, 3.0), (303, -2.0)], f)
        barrel.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(-(y + 2.35) / 0.5, 4, "X")
        # The hands push once and let go.
        reach = path([(268, -0.60), (271, 0.0), (274, 0.06), (277, -0.40), (279, -0.9)], f)
        for hand, side in zip(hands, (-1, 1)):
            at = c + Vector((side * 0.27 - 0.06, -0.34 + reach, 0.40 - 0.12 * abs(reach)))
            hand.to(at, (-0.10 * side, 0.80, 0.42), (0, -0.55, 0.85), 0.42)
            hand.o.hide_render = not 269 <= f <= 278
        k = smooth((f - 284) / 17)
        sway = lambda w, q: 0.5 + 0.5 * math.sin(w * t + q)  # noqa: E731
        men[0].set(D.EP.between(D.HIGH, D.LUNGE, sway(5.0, 0.6)), (-3.05 + 0.2 * k, 5.1, 0), 40)
        men[1].set(D.EP.between(rise, D.EP.between(D.GUARD, D.STAND, sway(6.0, 0.4)), k), (-0.62, 4.5 - 0.4 * k, 0), -86)
        men[2].set(D.EP.between(rise, D.EP.between(D.LUNGE, D.HIGH, sway(5.0, 1.4)), k), (0.40 - 0.05 * k, 5.0 - 0.5 * k, 0), -100)
        for man in men[1:3]:
            man.show(f >= 281)
        men[3].set(D.EP.between(D.STAND, D.GUARD, sway(3.0, 1.0)), (1.95, 7.9, 0), 84)
        for i, (d, e) in enumerate(fires):
            d.energy = e * (1 + 0.14 * shake(t, 3 + i, 5.0) + 0.07 * shake(t, 13 + i, 11.0))
        return cam
    return animate


# --- over_us, 304..322 --------------------------------------------------------------------------------------

def over_us():
    cam = T.camera()
    cam.data.clip_start = 0.02
    s = D.stuffs((76, 56, 44))
    D.planks(-3, 3, 0.2, 9.4, s["floor"])
    M.box((0, 9.4, -0.6), (12, 0.1, 1.2), s["dark"])
    for x in (-1.5, 1.52):
        D.rail((x, 1.3, 0), (x * 1.02, 8.6, 0), 0.92, 24, s)
    for a, b, c, d, n, m in (((-4.4, 6.0, 0.5), (-2.9, 9.5, 0.5), (-2.2, 9.0, 11.0), (-3.0, 8.0, 11.0), 8, 26), ((0.4, 14, 1.4), (2.2, 14, 1.4), (1.9, 13, 10), (0.6, 13, 10), 6, 26), ((3.0, 9.6, 0.5), (4.6, 6.2, 0.5), (5.6, 8.0, 11.0), (4.6, 9.0, 11.0), 7, 24)):
        D.net(a, b, c, d, n, m, 0.012, s["tarred"])
    for a, b in (((-2.4, 7.6, 0.0), (-1.5, 7.2, 9.0)), ((-2.1, 7.7, 0.0), (-1.15, 7.3, 9.0)), ((3.9, 9.0, 2.6), (2.6, 9.0, 6.0)), ((4.6, 9.0, 3.2), (3.3, 9.0, 6.6)), ((3.2, 9.5, 5.4), (6.0, 8.5, 2.0))):
        D.rope(a, b, 0.032, s["rope"])
    for x, y in ((-2.3, 8.8), (2.35, 8.4), (3.0, 7.0)):
        o = D.cask(0.42, 1.05, (112, 94, 78), s)
        o.location, o.rotation_euler = (x, y, 0.525), (0, math.pi / 2, 0)
    barrel = D.cask(0.50, 1.28, (104, 80, 60), s)
    time = D.murk((10, 11, 13), (60, 62, 70), 0.16, 1.9, (112, 118, 132))
    smoke = [K.card(None, K.puffs("m_puffs", (74, 76, 84), (20, 21, 25), 0.8), 5 + 3 * i) for i in range(9)]
    bpy.context.scene.cycles.transparent_max_bounces = 64
    R.lamp((-0.6, 7.6, 5.5), (-0.2, 5.0, 0.5), 170.0, (1.2, 1.2), (176, 186, 208), 110)
    R.lamp((0.7, -1.8, 2.9), (-0.2, 3.0, 0.8), 15.0, (1.0, 1.0), (246, 222, 200), 80)
    # What is lit from behind: the hoops and the tops of the rails.
    R.lamp((-0.4, 9.6, 3.4), (-0.2, 3.0, 0.8), 130.0, (0.8, 0.8), (206, 214, 236), 90)
    fire = R.lamp((3.4, 5.6, 1.2), (1.5, 5.2, 0.5), 44.0, (0.4, 0.4), (255, 164, 84), 110)
    # How far off it is, how high its middle, how far across: it hops once.
    way = [(304, (6.10, 0.50, -0.26)), (308, (5.05, 0.50, -0.25)), (310, (4.55, 0.58, -0.24)), (313, (3.75, 0.80, -0.23)), (315, (3.30, 0.74, -0.24)), (317, (2.95, 0.54, -0.24)), (318, (2.70, 0.52, -0.23)), (320, (2.15, 0.56, -0.18)), (322, (1.18, 0.64, -0.10))]

    def animate(f):
        t = f / RATE
        time.default_value = 2.0 * t
        jolt = 0.012 * shake(t, 3, 9.0) * smooth((f - 312) / 6)
        T.aim(cam, (0, 0, 0.35 + jolt), 0.0, 1.3 + 20 * jolt)
        y, z, x = path(way, f)
        rolled = (6.4 - y) / 0.5
        barrel.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(path([(304, 0.0), (313, 5.0), (317, -2.0), (322, 2.0)], f)), 4, "Y") @ Matrix.Rotation(rolled, 4, "X")
        for i, o in enumerate(smoke):
            age = (0.31 * i + 0.16 * t) % 1.0
            K.aged(o, Vector((-3.6 + 0.9 * i + 0.8 * age, 9.8 + 0.25 * i, 1.0 + 2.2 * age)), 1.6 + 1.5 * age, age)
        fire.data.energy = 44.0 * (1 + 0.2 * shake(t, 7, 6.0))
        return cam
    return animate
