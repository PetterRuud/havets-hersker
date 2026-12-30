"""The end film's shots on the way to the throne (end_films.py): ride, steps, doors, audience and throne. Each builds its place and
gives back what sets it to a frame of the film.

The doors and the audience are in the hall of the seventh promotion film (rank_sets.hall()), whose parts they are built of: a nave
between two arcades, an aisle at the left, the doors at the one end and the throne under its curtains at the other. The cameras
were solved from the columns, the walls' courses and the doors, whose places the original's frames show; steps was unprojected
from one height above the gravel. Measures are in notes/ghidra/films.md.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_people as E
import end_town as T
import missions_quay as MQ
import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import rank_trees as TR
import sail_ships as V
import town_surfaces as S
from film_kit import path, smooth

ID = Matrix.Identity(4)
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = {"ride": 72, "steps": 72, "doors": 96, "audience": 96, "throne": 128}
GUARD, PRINCE, KING = 1.9, 2.2, 2.05


def standing(name, tall, at, yaw, dye=None, models="tools/comfyui/films_ny/models/end_%s.glb", rough=0.75):
    """One of the models that is only stood somewhere."""
    old = MQ.MODELS
    MQ.MODELS = models
    try:
        return MQ.figure(name, tall, at, yaw, dye, False, rough)
    finally:
        MQ.MODELS = old


# --- ride, 314..364 ------------------------------------------------------------------------------------------

def ride():
    cam = T.camera()
    pitch = 2.1
    T.aim(cam, (0, 0, 1.9), 0, pitch)
    T.sky(0.86, 0.05, 0.02, tone=(0.62, 0.76, 1.0), haze=(214, 228, 246), haze_height=0.12, haze_most=0.7, light=0.95, low=(176, 206, 240), high=(74, 128, 206))
    M.sun(214, 46, 4.2, (255, 240, 214), 0.8)
    land = bpy.data.objects.new("land", None)              # all that the coach drives away from
    bpy.context.scene.collection.objects.link(land)
    before = set(bpy.data.objects)
    hill = lambda X, Y: 0.05 * M.rumple(X, Y, 3.0, 4) + 2.3 * np.exp(-((X - 12.5) / 12.0) ** 2 - ((Y - 74) / 26.0) ** 2) + 2.6 * np.exp(-((X + 10) / 16.0) ** 2 - ((Y - 120) / 22.0) ** 2)  # noqa: E731
    flat = lambda x, y: hill(np.asarray(x, float), np.asarray(y, float))  # noqa: E731
    M.terrain(-60, 60, -12, 150, 0.6, hill, TR.turf("m_ridemeadow", (34, 74, 22), (104, 140, 46), (92, 88, 44), 0.12))
    for row0, row1, count, high, seed in ((0.57, 1.05, 620000, 0.11, 6),):
        TR.grass(cam, (row0, row1), count, high, seed, flat, None, (24, 62, 16), (112, 152, 50), "m_rideblade", 120.0, drive=(0, -9.6))
    # The wood on both sides, firs before leafy trees, and a few that stand alone in the meadow.
    rng = np.random.default_rng(8)
    pale, deep_, fir = TR.leaf((34, 72, 20), (132, 166, 56), "m_ridepale", 0.35), TR.leaf((22, 58, 22), (82, 128, 48), "m_ridedeep", 0.32), TR.leaf((14, 56, 38), (52, 126, 78), "m_ridefir", 0.25)
    trunk = TR.bark((104, 86, 66), "m_ridebark")
    kinds = []
    for k, (high, wide, green) in enumerate(((9.0, 3.1, pale), (10.5, 3.3, deep_), (8.2, 2.7, pale))):
        kinds.append(TR.tree((0, -400, 0), high, high * 0.16, (wide, wide * 0.95, high * 0.43), 0.17, 40 + k, 11, 0.32, green, trunk, 46, 1900, low=-1.0, spread=0.36, thin=0.12))
    firs = [conifer(high, wide, 60 + k, fir, trunk) for k, (high, wide) in enumerate(((11.5, 2.5), (9.5, 2.2)))]

    def plant(kind, x, y, scale, turn):
        for o in kind:
            M.again(o, (x, y, float(flat(x, y)) - 0.05), turn, scale)

    for side, edge in ((-1, 13.0), (1, 15.5)):
        for k in range(46):
            y = rng.uniform(16, 118)
            x = side * (edge + 0.02 * y + abs(rng.normal(0, 7.0)) + (2.5 if y < 26 else 0))
            near = firs if rng.random() < 0.33 else kinds
            plant(near[rng.integers(len(near))], x, y, rng.uniform(0.62, 1.05), rng.uniform(0, math.tau))
    for x, y, s, kind in ((-13.6, 30, 0.95, firs[0]), (-15.5, 36, 1.0, kinds[1]), (-19, 27, 1.05, kinds[1]), (11.8, 68, 0.62, firs[1]), (19.5, 39, 0.9, kinds[2]), (16.6, 33, 0.7, kinds[1]), (22.5, 30, 0.95, firs[0]), (-12.0, 52, 0.9, firs[1])):
        plant(kind, x, y, s, x)
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not land:
            o.parent = land
    # The seat he sits on: a rounded back of brown wood, two leather panels in it, a gilt knob at each end of its rail.
    coach = bpy.data.objects.new("coach", None)
    bpy.context.scene.collection.objects.link(coach)
    before = set(bpy.data.objects)
    wood = Q.wood((66, 36, 22), "m_seatwood", "x", None, 0.35, 0.4, 0.4)
    leather = Q.simple((166, 82, 34), 0.5, 0.4, "m_seatleather", 0.45, 5, 0.6)
    gilt = Q.metal((232, 190, 74), 0.3, "m_seatgilt", 0.15, 9)
    y0, top, half = 2.72, 1.54, 0.965
    outline = [(-half, 0.7), (-half, 1.24), (-half + 0.05, 1.36), (-half + 0.16, 1.48), (-half + 0.3, top), (half - 0.3, top), (half - 0.16, 1.48), (half - 0.05, 1.36), (half, 1.24), (half, 0.7)]
    back = M.put([(x, y0 + d, z) for d in (0, 0.13) for x, z in outline], [tuple(range(9, -1, -1)), tuple(range(10, 20))] + [(k, k + 1, 11 + k, 10 + k) for k in range(9)], wood, "back")
    M.soft(back, 0.03)
    t = V.Parts()
    t.tube("w", [(x, y0 - 0.01, z) for x, z in outline], 0.038, 10)
    t.done({"w": wood}, ID, {})
    for s in (-1, 1):
        panel = [(s * 0.1, 0.72), (s * 0.1, 1.44), (s * (half - 0.33), 1.44), (s * (half - 0.2), 1.38), (s * (half - 0.13), 1.24), (s * (half - 0.12), 0.72)]
        q = M.put([(x, y0 - 0.035 + d, z) for d in (0, 0.05) for x, z in (panel if s > 0 else panel[::-1])], [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(k, 6 + k, 6 + (k + 1) % 6, (k + 1) % 6) for k in range(6)], leather, "panel")
        M.soft(q, 0.02)
        M.turned([(0, 0), (0.036, 0), (0.04, 0.012), (0.02, 0.03), (0.024, 0.05), (0.036, 0.072), (0.034, 0.098), (0.014, 0.118), (0.01, 0.13), (0, 0.135)], gilt, 20, "knob").location = (s * 0.638 - 0.01, y0 + 0.05, top + 0.01)
        t = V.Parts()
        t.tube("d", [(s * (half - 0.1), y0 - 0.06, 1.3), (s * (half - 0.16), y0 - 0.2, 1.17), (s * (half - 0.17), y0 - 0.26, 0.9)], 0.024, 8)
        t.done({"d": Q.simple((34, 30, 32), 0.4, 0.4, "m_seatdark", 0.3)}, ID, {})
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not coach:
            o.parent = coach
    # He himself, half his length, both hands on his cane.
    him = standing("cane", 1.12, (0, 0, 0), -90)
    seat = bpy.data.objects.new("him", None)
    bpy.context.scene.collection.objects.link(seat)
    for o in him:
        o.parent = seat
    feather = plume(him)
    bow(him, feather)
    feather.parent = seat
    # The guard on foot behind the coach, four abreast.
    guard = E.Person("guard", GUARD, T.green_guard)
    row = [(E.Actor(guard), x, y, k) for k, (x, y) in enumerate(((-2.85, 11.0), (-1.65, 11.1), (0.62, 11.0), (1.82, 11.0), (-1.1, 13.2), (1.2, 13.3)))]

    def animate(f):
        t = f - 314
        land.location = (0, 0.19 * t, 0)
        rock = 0.030 * math.sin(math.tau * (t - 2) / 104) + 0.004 * math.sin(t * 0.9)
        coach.location, coach.rotation_euler = (0.004 * math.sin(t * 0.13), 0, rock), (0, 0.004 * math.sin(t * 0.17), 0)
        more = 0.040 * math.sin(math.tau * (t - 4) / 104) + 0.005 * math.sin(t * 0.9 - 0.5)
        seat.location = (-0.105 + 0.016 * math.sin(math.tau * (t - 2) / 88), 2.2, 1.145 + more)
        seat.rotation_euler = (0.010 * math.sin(t * 0.12), 0.010 * math.sin(math.tau * (t - 6) / 70), 0.012 * math.sin(t * 0.07))
        for a, x, y, k in row:
            a.set(E.walk(0.19 * t / E.reach(GUARD, 20) + 0.07 * (k % 3), 20, 16, 30), (x, y, float(flat(x, y - 0.19 * t))), -90)
        return cam

    return animate


def plume(him):
    """The ostrich feather that hangs out behind his hat at our left: a quill and its barbs, grey above, rose below."""
    v = np.concatenate([np.array([o.matrix_world @ q.co for q in o.data.vertices]) for o in him])
    hat = v[v[:, 2] > v[:, 2].max() * 0.88]
    half, mid, back = np.abs(hat[:, 0]).max(), hat[:, 2].min() * 0.55 + hat[:, 2].max() * 0.45, 0.05
    rng = np.random.default_rng(3)
    keys = np.array([(-0.55, 0.10, -0.42), (-0.98, 0.13, -0.24), (-1.30, 0.13, -0.26), (-1.50, 0.12, -0.44)]) * (half, 1, half) + (0, back, mid)
    u = np.linspace(0, 1, 300)
    line = np.stack([np.interp(u, (0, 0.4, 0.75, 1), keys[:, k]) for k in range(3)], 1)
    for _ in range(40):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    verts, faces, tone = [], [], []
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    for p, w, k in zip(line, way, u):
        across = np.array([-w[2], 0, w[0]])
        for s in (-1, 1):
            for _ in range(4):
                long = half * 0.24 * math.sin(math.pi * min(1, 0.12 + 0.9 * k)) ** 0.5 * rng.uniform(0.7, 1.15)
                d = across * s * 0.8 + w * 0.6 + rng.normal(0, 0.12, 3)
                tip = p + d * long + (0, rng.normal(0, 0.012), -0.25 * long)
                q = p + d * long * 0.5 + (0, 0, 0.03 * long)
                i = len(verts)
                verts += [p - w * 0.0012, p + w * 0.0012, q + w * 0.0012, q - w * 0.0012, tip]
                faces += [(i, i + 1, i + 2), (i, i + 2, i + 3), (i + 3, i + 2, i + 4)]
                tone += [np.clip(0.5 - 0.5 * s * np.sign(across[2]) + rng.normal(0, 0.12), 0, 1)] * 5
    n = S.Net("m_plume", 0.8, 0.1)
    m = n.done(n.mix(n.node("Attribute", attribute_name="tone").outputs["Fac"], S.lin(150, 144, 146), S.lin(196, 118, 124)))
    return TR.mesh("plume", np.array(verts), np.array(faces), m, {"tone": np.array(tone)})


def conifer(high, wide, seed, green, barked):
    """A fir: a straight trunk and whorls of drooping boughs, each a spray of needles in bunches."""
    rng = np.random.default_rng(seed)
    v, f, side = [], [], []

    def tube(a, b, ra, rb):
        i = len(v)
        way = np.subtract(b, a)
        n = np.cross(way, (0.3, 0.2, 1.0) if abs(way[2]) < 0.9 * np.linalg.norm(way) else (1, 0, 0))
        n = n / np.linalg.norm(n)
        m = np.cross(way / np.linalg.norm(way), n)
        for p, r in ((a, ra), (b, rb)):
            for k in range(6):
                q = math.tau * k / 6
                v.append(np.asarray(p) + r * (math.cos(q) * n + math.sin(q) * m))
                side.append((k / 6, p[2], r))
        f.extend((i + k, i + (k + 1) % 6, i + 6 + (k + 1) % 6, i + 6 + k) for k in range(6))

    foot = 0.02 * high
    tube((0, 0, 0), (0, 0, high * 0.5), foot, foot * 0.55)
    tube((0, 0, high * 0.5), (0, 0, high), foot * 0.55, 0.01)
    at = []
    z = high * 0.10
    while z < high * 0.985:
        k = z / high
        long = wide * (1 - k) ** 0.85 * min(1.0, 0.55 + 4.0 * k) + 0.12
        for a in rng.uniform(0, math.tau) + np.arange(6) * math.tau / 6 + rng.normal(0, 0.18, 6):
            l_ = long * rng.uniform(0.72, 1.12)
            fall = rng.uniform(0.12, 0.3)
            pts = [np.array([math.cos(a) * l_ * u, math.sin(a) * l_ * u, z + l_ * (0.16 * u - (fall + 0.16) * u * u * 0.9)]) for u in (0, 0.35, 0.7, 1.0)]
            for i in range(3):
                tube(pts[i], pts[i + 1], 0.012 * (1.3 - 0.35 * i), 0.012 * (0.95 - 0.35 * i))
            n = int(46 * l_ + 16)
            u = rng.uniform(0.12, 1.02, n)
            p = np.stack([np.interp(u, (0, 0.35, 0.7, 1.0), [q[c] for q in pts]) for c in range(3)], 1)
            out = rng.normal(0, 1, (n, 1)) * 0.20 * l_ * (1.1 - u[:, None])
            p = p + out * np.array([-math.sin(a), math.cos(a), 0]) - np.abs(rng.normal(0, 0.05, (n, 1))) * np.array([0, 0, 1]) * (1 + l_ * 0.6)
            at.append(p)
        z += high * 0.030 * (1.25 - 0.5 * k)
    b = TR.mesh("wood", np.array(v), np.array(f), barked, {"side": np.array(side)}, True)
    at = np.concatenate(at)
    needles = (((0, 0, 0), (0.12, 0.3, 0.02), (0.10, 0.62, 0), (0, 1, -0.05), (-0.10, 0.62, 0), (-0.12, 0.3, 0.02)), ((0, 1, 5), (1, 2, 5), (2, 4, 5), (2, 3, 4)))
    w, g, tone, rib = TR.leafage(rng, np.repeat(at, 2, 0) + rng.normal(0, 0.03, (len(at) * 2, 3)), 0.21, needles, 0.35)
    leaves = TR.mesh("leaves", w, g, green, {"tone": tone, "rib": rib})
    print("FIR", len(at) * 2, "sprays")
    b.location = leaves.location = (0, -400, 0)
    return b, leaves


# --- steps, 365..471 -----------------------------------------------------------------------------------------

def within(points, X, Y, soft):
    """1 inside a shape on the ground, 0 outside, soft metres between."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    far, inside = np.full(X.shape, 1e9), np.zeros(X.shape, bool)
    n = len(points)
    for k in range(n):
        (ax, ay), (bx, by) = points[k], points[(k + 1) % n]
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        far = np.minimum(far, np.hypot(X - ax - t * dx, Y - ay - t * dy))
        cross = (ay > Y) != (by > Y)
        inside ^= cross & (X < ax + (Y - ay) * dx / np.where(dy == 0, 1e-9, dy))
    return np.clip(0.5 + np.where(inside, far, -far) / soft, 0, 1)


def pale_marble():
    """The steps' stone: nearly white, cloudy, fine brown veins and pits."""
    def make(name):
        n = S.Net(name, 0.55, 0.3)
        pos = n.where()
        c = n.mix(n.span(n.noise(pos, 1.3, 6, 0.62), 0.32, 0.68, 0.0, 1.0), S.lin(240, 235, 224), S.lin(216, 207, 190))
        vein = n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(pos, 2.3, 7, 0.7), 0.5))
        c = n.mix(n.span(vein, 0.0, 0.022, 0.34, 0.0), c, S.lin(170, 138, 100))
        pits = n.noise(pos, 26.0, 5, 0.75)
        c = n.mix(n.span(pits, 0.62, 0.72, 0.0, 0.5), c, S.lin(150, 118, 84))
        n.bump(n.math("ADD", n.math("MULTIPLY", n.noise(pos, 9.0, 5, 0.7), 0.6), n.math("MULTIPLY", n.span(pits, 0.6, 0.72, 1.0, 0.0), 0.5)), 0.35, 0.012)
        return n.done(c)
    return Q._once("m_steps", make)


def steps():
    cam = T.camera()
    T.aim(cam, (0, 0, 2.57), 0, -20)
    T.sky(0.8, 0.0, 0.0, light=0.62, low=(188, 200, 214), high=(116, 142, 176))
    M.sun(243, 30, 6.4, (255, 243, 224), 0.7)
    g = lambda px, py, z=0.0: T.ground(cam, px, py, z)  # noqa: E731
    along = Vector((math.cos(math.radians(19.5)), math.sin(math.radians(19.5)), 0))
    out = Vector((-along.y, along.x, 0))                    # away from us, down the steps
    rise = 0.17
    # The lawn, the gravel from the drive to the steps, the drive's planks beyond.
    edge = [(-40, 226), (60, 214), (150, 204), (196, 190), (214, 160), (222, 128), (240, 104), (262, 84), (284, 62), (304, 40), (330, 12), (352, -12), (398, -30), (420, -12), (384, 22), (362, 62), (366, 104), (384, 134), (420, 158), (470, 170), (540, 172), (680, 160), (700, 330), (-40, 330)]
    mark = [tuple(g(*p)[:2]) for p in edge]
    path_ = lambda X, Y: within(mark, X, Y, 0.5)  # noqa: E731
    bare = lambda X, Y: 0.02 * M.rumple(X, Y, 1.6, 4)  # noqa: E731
    ground = R.pathed("m_lawn", ((92, 66, 38), (214, 174, 116)), (18, 48, 14), (62, 104, 32), 0.8)
    M.terrain(-11.0, 11.0, 3.0, 13.0, 0.05, bare, ground, {"path": path_})
    M.terrain(-24.0, 24.0, 13.0, 44.0, 0.12, bare, ground, {"path": path_})
    TR.grass(cam, (-0.06, 0.62), 420000, 0.075, 4, bare, lambda x, y: path_(x, y) < 0.42, (16, 48, 12), (84, 134, 40), "m_lawnblade", 44.0)
    chips = np.random.default_rng(12)
    n = 26000
    X, Y = chips.uniform(-5, 6, n), chips.uniform(4.0, 13.0, n)
    keep = path_(X, Y) > 0.5
    X, Y = X[keep], Y[keep]
    stones(X, Y, bare(X, Y), chips)
    # The steps, two of them, and the landing we look from.
    marble, near_ = pale_marble(), 2 * rise
    foot, brow = g(160, 245, rise), g(180, 330, near_)
    a, b = foot - along * 6, foot + along * 9
    slab(a, b, out, 3.2, 0.0, rise, marble)
    a, b = brow - along * 6, brow + along * 9
    slab(a, b, out, 9.0, 0.0, near_, marble)
    # The upper step's shade on the lower is a line along it that we see; the sun that gives the posts their long shades would
    # hide it behind the edge, so an unseen board goes on where the step ends.
    a, b = a + out * 0.2, b + out * 0.2
    nose = M.put([(q.x, q.y, near_ - 0.01) for q in (a, b, b + out * 0.17, a + out * 0.17)], [(0, 1, 2, 3)], marble, "nosing")
    nose.visible_camera = nose.visible_glossy = nose.visible_diffuse = False
    # The low walls that go down beside them and out along the landing, a ball on every post.
    for px, py, side, high in ((178, 330, -1, 0.86), (571, 264, 1, 1.08)):
        p = g(px, py, near_)
        w = 0.44
        near = p + along * side * w / 2 - out * 0.0 + Vector((0, 0, 0))
        near = Vector((near.x, near.y, 0)) + out * 0.18
        turn = math.atan2(along.y, along.x)
        M.soft(M.box(near + Vector((0, 0, high / 2)), (w, w, high), marble, turn), 0.015)
        far = near + out * 1.95 + along * side * 0.0
        M.soft(M.box(far + Vector((0, 0, 0.29)), (w * 0.62, w * 0.62, 0.58), marble, turn), 0.012)
        M.soft(M.box((near + far) / 2 + Vector((0, 0, 0.23)), (w * 0.42, 1.95, 0.46), marble, turn), 0.012)
        M.soft(M.box(near + along * side * 3.2 + Vector((0, 0, high / 2 - 0.02)), (6.0, w * 0.96, high - 0.04), marble, turn), 0.015)
        for q, r, z in ((near, 0.155, high), (far, 0.115, 0.58)):
            M.turned([(0, -0.02), (r * 0.62, -0.02), (r * 0.6, 0.02), (r * 0.45, 0.045)] + [(r * math.sin(k), 0.03 + r - r * math.cos(k)) for k in np.linspace(0.5, math.pi, 22)], marble, 40, "ball").location = q + Vector((0, 0, z))
    # The coach he came in, its horses before it, two guards by it.
    hind, fore = g(86, 172), g(214, 98)
    yaw = math.atan2(fore.y - hind.y, fore.x - hind.x)
    size = 1.38
    o = R.coach(Vector((0, 0, 0)), 0, False)
    w, left = Vector((math.cos(yaw), math.sin(yaw), 0)), Vector((-math.sin(yaw), math.cos(yaw), 0))
    axle = hind + left * 0.6 * size
    o.matrix_world = Matrix.Translation(axle) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Diagonal((1.12, 1, 0.96, 1))
    for s, k in ((-0.52, 5.1), (0.56, 5.25)):
        R.horse(axle + w * k + left * s, 2.05, math.degrees(yaw) - 90, (1.25, 0.8, 0.58) if s < 0 else (1.4, 0.86, 0.6))
    guard = E.Person("guard", GUARD, T.green_guard)
    watch = [(E.Actor(guard), g(40, 90), -62), (E.Actor(guard), g(152, 34), -70)]
    # The tree by the path, and those behind us at the left whose shade lies on the lawn.
    trunk = TR.bark((104, 88, 70), "m_stepsbark")
    p = g(590, 148)
    TR.tree((p.x, p.y, 0), 6.4, 1.75, (2.3, 2.1, 2.3), 0.10, 21, 4, 0.10, TR.leaf((14, 40, 12), (70, 112, 36), "m_stepsleaf", 0.3), trunk, 34, 1300, spread=0.12)
    for x, y, high, wide, seed in ((-9.5, 5.0, 9.0, 2.8, 22), (-7.5, 13.5, 7.0, 2.2, 23)):
        if high:
            TR.tree((x, y, 0), high, high * 0.35, (wide, wide, high * 0.33), 0.2, seed, 5, 0.17, TR.leaf((14, 40, 12), (70, 112, 36), "m_stepsleaf", 0.3), trunk, 26, 900, spread=0.2)
    prince = E.Actor(E.Person("prince", 1.98))
    prince.wear(sword(), "hips", rest_sword())
    line = [(365, tuple(g(300, 148)[:2])), (390, tuple(g(309, 205)[:2])), (410, tuple(g(322, 226, 0.03)[:2])), (430, tuple(g(337, 242, rise)[:2])), (450, tuple(g(346, 266, rise)[:2])), (471, tuple(g(359, 303, near_)[:2]))]
    e1, e2 = foot.dot(out), brow.dot(out)

    def animate(f):
        x, y = path(line, f)
        a_, b_ = path(line, f - 3), path(line, f + 3)
        gone = sum(math.dist(path(line, k), path(line, k + 1)) for k in range(365, f))
        d = Vector((x, y, 0)).dot(out)
        z = rise * smooth((e1 - d + 0.30) / 0.42) + rise * smooth((e2 - d + 0.30) / 0.42)
        turns = E.walk(gone / E.reach(1.98, 19) + 0.05, 19, 15, 22, 2)
        up = math.exp(-((d - e1) / 0.3) ** 2) + math.exp(-((d - e2) / 0.3) ** 2)
        for s in "LR":                                   # a knee lifted higher over a step
            turns["thigh." + s] = (turns["thigh." + s][0] + 9 * up * (turns["shin." + s][0] < -14), *turns["thigh." + s][1:])
        way = math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))
        prince.set(turns, (x, y, z), way * 0.5 - 90 * 0.5)
        for k, (who, p, look) in enumerate(watch):
            who.set(E.merged(E.hanging(), {"head": (0, 0, 6 * math.sin(f * 0.05 + k)), "spine": (0.7 * math.sin(f * 0.17 + k), 0, 0)}), p, look)
        return cam

    return animate


def slab(a, b, out, deep, z0, z1, material):
    """A step: its far edge from a to b at the height z1, `deep` of it towards us."""
    p = [Vector((q.x, q.y, 0)) for q in (a, b, b - out * deep, a - out * deep)]
    o = M.put([(q.x, q.y, z) for z in (z0, z1) for q in p], [(4, 5, 6, 7)[::-1], (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], material, "step")
    return M.soft(o, 0.012)


def stones(X, Y, Z, rng):
    """The gravel's larger stones, lying loose on it."""
    n = len(X)
    r = rng.uniform(0.010, 0.030, n)[:, None]
    ring = [(1, 0, 0.1), (0.3, 0.95, 0.0), (-0.85, 0.6, 0.12), (-0.8, -0.6, 0.0), (0.35, -0.9, 0.1), (0.05, 0.05, 0.75)]
    turn = rng.uniform(0, math.tau, n)
    v = []
    for x, y, z in ring:
        k = rng.uniform(0.75, 1.25, (n, 1))
        v.append(np.stack([X, Y, Z], 1) + r * k * np.stack([x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn), np.full(n, z)], 1))
    v = np.stack(v, 1).reshape(-1, 3)
    f = (np.array([(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)])[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 3)
    m = S.Net("m_chips", 0.9, 0.1)
    tone = m.node("Attribute", attribute_name="tone").outputs["Fac"]
    return TR.mesh("chips", v, f, m.done(m.mix(tone, S.lin(112, 82, 50), S.lin(226, 192, 138))), {"tone": np.repeat(rng.uniform(0, 1, n), 6)})


def sword(long=1.0):
    """A sword in its sheath along -z, its hilt over the origin, `long` in all."""
    gilt, dark, steel = Q.metal((226, 184, 82), 0.3, "m_hilt", 0.15, 30), Q.simple((52, 50, 58), 0.4, 0.45, "m_sheath", 0.3, 30), Q.metal((206, 212, 222), 0.25, "m_steel", 0.1, 20)
    t = V.Parts()
    k = long
    t.tube("d", [(0, 0, -0.02 * k), (0, 0, -0.80 * k)], [0.0135 * k, 0.009 * k], 10)
    t.tube("g", [(0, 0, -0.02 * k), (0, 0, -0.075 * k)], 0.0155 * k, 10)
    t.tube("g", [(0, 0, -0.76 * k), (0, 0, -0.80 * k), (0, 0, -0.825 * k)], [0.0115 * k, 0.0115 * k, 0.004 * k], 10)
    t.tube("g", [(0, 0, 0.0), (0, 0, 0.03 * k), (0, 0, 0.09 * k), (0, 0, 0.135 * k)], [0.008 * k, 0.012 * k, 0.011 * k, 0.008 * k], 10)
    t.tube("g", [(0, 0, 0.13 * k), (0, 0, 0.145 * k), (0, 0, 0.165 * k), (0, 0, 0.18 * k)], [0.009 * k, 0.019 * k, 0.019 * k, 0.006 * k], 12)
    t.tube("g", [(-0.10 * k, 0, 0.018 * k), (-0.06 * k, 0, 0.0), (0.06 * k, 0, 0.0), (0.10 * k, 0, -0.018 * k)], [0.009 * k, 0.0065 * k, 0.0065 * k, 0.009 * k], 8)
    ring = [(0.052 * k * math.cos(a), 0.012 * k, -0.004 * k + 0.045 * k * math.sin(a)) for a in np.linspace(math.pi, math.tau, 13)]
    t.tube("g", ring, 0.005 * k, 8)
    t.tube("g", [(0.058 * k, 0, 0.0), (0.072 * k, 0, 0.045 * k), (0.058 * k, 0, 0.10 * k), (0.012 * k, 0, 0.14 * k)], 0.005 * k, 8)
    return M.joined(t.done({"g": gilt, "d": dark, "s": steel}, ID, {}), "sword")


def rest_sword():
    """At his right hip, slanting back and out (for wear())."""
    return Matrix.Translation((0.055, -0.115, 0.50)) @ Matrix.Rotation(math.radians(26), 4, "Y") @ Matrix.Rotation(math.radians(-10), 4, "X") @ Matrix.Rotation(math.radians(20), 4, "Z") @ Matrix.Scale(0.46, 4)


# --- The hall ------------------------------------------------------------------------------------------------

def snow_cloth(f, name, along, size=0.36):
    """The painted cloth along the foot of the hall's walls: gold snow stars on blue between upright lines, dots across."""
    n = S.Net(name, 0.7, 0.25)
    s, o, z = R.flat_of(n, f)
    x, _ = R.cell(n, s if along == "s" else o, size)
    y, _ = R.cell(n, z, size)
    x, y = n.math("MULTIPLY", x, size), n.math("MULTIPLY", y, size)
    m = lambda op, *a: n.math(op, *a)  # noqa: E731
    near = lambda v, w, soft=0.003: n.span(v, w, w + soft, 1.0, 0.0)  # noqa: E731
    y = m("SUBTRACT", y, 0.04)

    def star(x, y, r, w):
        ax, ay = m("ABSOLUTE", x), m("ABSOLUTE", y)
        big, small = m("MAXIMUM", ax, ay), m("MINIMUM", ax, ay)
        # The diagonals are the same arms seen in axes turned by an eighth.
        bx, by = m("ABSOLUTE", m("MULTIPLY", m("ADD", x, y), 0.7071)), m("ABSOLUTE", m("MULTIPLY", m("SUBTRACT", x, y), 0.7071))
        big2, small2 = m("MAXIMUM", bx, by), m("MINIMUM", bx, by)
        arm = m("MULTIPLY", near(small, w), near(big, r))
        arm2 = m("MULTIPLY", near(small2, w), near(big2, r * 0.86))
        fork = m("MULTIPLY", near(m("ABSOLUTE", m("SUBTRACT", m("SUBTRACT", big, r * 0.62), small)), w * 0.9), near(small, r * 0.3))
        return m("MAXIMUM", m("MAXIMUM", arm, arm2), fork)

    g = m("MAXIMUM", star(x, y, size * 0.21, size * 0.012), star(x, m("ADD", y, size * 0.5), size * 0.07, size * 0.012))
    line = m("MULTIPLY", n.span(m("ABSOLUTE", x), size * 0.462, size * 0.47, 0.0, 1.0), 0.9)
    dots = m("MULTIPLY", near(m("ABSOLUTE", m("ADD", y, size * 0.36)), size * 0.012), n.span(m("ABSOLUTE", R.cell(n, x, size / 9)[0]), 0.22, 0.28, 1.0, 0.0))
    g = m("MAXIMUM", m("MAXIMUM", g, line), dots)
    c = n.times(S.lin(18, 30, 96), n.span(n.noise(n.where(), 6.0, 4, 0.65), 0.3, 0.7, 0.7, 1.2))
    return n.done(n.mix(g, c, S.lin(206, 184, 58)))


def velvet(name="m_drape", colour=(52, 74, 178), sheen=1.0, folds=0.0):
    """The curtains' heavy silk: bright along the folds that meet the light; folds is how dark drape()'s creases are."""
    n = S.Net(name, 0.5, 0.3)
    v = n.where()
    c = n.times(S.lin(*colour), n.span(n.noise(v, 30.0, 4, 0.7), 0.3, 0.7, 0.82, 1.15))
    if folds:
        c = n.times(c, n.span(n.node("Attribute", attribute_name="tone").outputs["Fac"], 0.1, 0.8, 1.0 - folds, 1.12))
    for key, value in (("Sheen Weight", 0.5 * sheen), ("Sheen Roughness", 0.35)):
        if key in n.b.inputs:
            n.b.inputs[key].default_value = value
    n.bump(n.noise(v, 55.0, 3, 0.7), 0.25, 0.004)
    return n.done(c)


def drape(tops, tie, foot, material, folds=9, deep=0.09, narrow=0.17, out=(0, -1, 0), sag=0.35, inner=1.0):
    """A curtain hung along tops (its two upper corners), gathered at tie and falling from there to the foot's height; inner is
    how much of its width the gathered cloth still has at the foot."""
    a, b, tie = (np.array(p, float) for p in (*tops, tie))
    out = np.array(out, float)
    nu, nv = folds * 14, 90
    along = (b - a) / np.linalg.norm(b - a)
    v, tone, u_ = [], [], np.linspace(0, 1, nu + 1)
    for j in range(nv + 1):
        t = j / nv
        for u in u_:
            top = a + (b - a) * u
            hold = tie + along * (u - 0.5) * narrow
            if t < 0.72:
                k = t / 0.72
                p = top + (hold - top) * k
                # The cloth hangs straight first, then swings in to the band.
                bow = k * (1 - k) * 4 * sag
                side = np.dot(hold - top, along)
                p = p - along * side * bow * 0.42
                p[2] = top[2] + (hold[2] - top[2]) * (k ** 0.96)
                full = (1 - k) ** 0.7 + 0.32 * k
            else:
                k = (t - 0.72) / 0.28
                p = hold + along * (u - 0.5) * (narrow * 1.6 * inner) * smooth(k * 1.4)
                p[2] = hold[2] + (foot - hold[2]) * k
                full = 0.32 + 0.3 * k
            wave = math.sin(math.tau * folds * u + 0.5 * math.sin(5 * u + 2 * t)) + 0.35 * math.sin(math.tau * folds * 2.3 * u + 1.7)
            tone.append(0.5 + 0.37 * wave)
            v.append(p + out * (deep * full * wave + 0.05 * math.sin(math.pi * min(1, t / 0.72))))
    w = nu + 1
    faces = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)]
    o = M.put(v, faces, material, "drape", True, points={"tone": np.array(tone)})
    o.modifiers.new("cloth", "SOLIDIFY").thickness = 0.012
    return o


def gilt_throne():
    """The gilt throne, its front to -y, the middle of its front on the ground at the origin."""
    gold = Q.metal((244, 208, 66), 0.30, "m_thronegold", 0.7, 20)
    chased = S.Net("m_thronechased", 0.34, 0.6)
    chased.b.inputs["Metallic"].default_value = 0.9
    at = chased.node("TexCoord").outputs["Object"]
    swirl = chased.math("ABSOLUTE", chased.math("SUBTRACT", chased.noise(at, 9.0, 3, 0.55), 0.5))
    chased.bump(chased.span(swirl, 0.0, 0.07, 1.0, 0.0), 1.0, 0.03)
    chased = chased.done(chased.mix(chased.span(swirl, 0.0, 0.035, 1.0, 0.0), S.lin(236, 200, 70), S.lin(84, 56, 12)))
    red = Q.simple((178, 22, 30), 0.62, 0.3, "m_thronered", 0.3, 22, 0.5)
    pearl = Q.simple((224, 226, 236), 0.12, 0.7, "m_pearl", 0.1)
    fw, bw, deep, arm, high = 0.58, 0.50, 0.84, 0.86, 1.50
    t = V.Parts()
    ball = lambda r: [(r * math.sin(k), r - r * math.cos(k)) for k in np.linspace(0, math.pi, 20)]  # noqa: E731
    made = []
    for s in (-1, 1):
        t.tube("g", [(s * fw, 0, 0.06), (s * fw, 0, arm - 0.10)], 0.052, 20)
        for z, r in ((0.0, 0.082), (arm - 0.085, 0.090)):
            o = M.turned(ball(r), gold, 32, "knob")
            o.location = (s * fw, 0, z)
            made.append(o)
        for z in (0.15, arm - 0.12):
            o = M.turned([(0.05, -0.02), (0.07, -0.012), (0.074, 0.0), (0.07, 0.012), (0.05, 0.02)], gold, 28, "ring")
            o.location = (s * fw, 0, z)
            made.append(o)
        # The back posts, twisted, slanting a little back.
        n = 70
        rope = [(s * bw + 0.015 * math.cos(k * 0.62), deep + 0.10 * k / n + 0.015 * math.sin(k * 0.62), 0.05 + (high - 0.12) * k / n) for k in range(n + 1)]
        t.tube("g", rope, 0.036, 14)
        for z, y, r in ((high - 0.085, deep + 0.10, 0.086), (0.0, deep, 0.075)):
            o = M.turned(ball(r), gold, 32, "knob")
            o.location = (s * bw, y, z)
            made.append(o)
        t.tube("g", [(s * fw, 0.02, arm - 0.16), (s * (fw - 0.01), deep * 0.35, arm - 0.12), (s * (bw + 0.03), deep * 0.75, arm - 0.13), (s * bw, deep + 0.03, arm - 0.10)], [0.036, 0.042, 0.038, 0.03], 14)
        t.tube("g", [(s * fw, 0, 0.13), (s * bw, deep, 0.13)], 0.026, 12)
        made.append(M.put([(s * (fw - 0.015), 0.02, 0.2), (s * (bw - 0.015), deep, 0.2), (s * (bw - 0.015), deep, 0.46), (s * (fw - 0.015), 0.02, 0.46)], [(0, 1, 2, 3)], chased, "cheek"))
    t.tube("g", [(-fw, 0, 0.13), (fw, 0, 0.13)], 0.026, 12)
    t.tube("g", [(-bw, deep + 0.09, high - 0.22), (bw, deep + 0.09, high - 0.22)], 0.022, 12)
    made.append(M.soft(M.box((0, 0.012, 0.315), (2 * fw - 0.08, 0.035, 0.31), chased), 0.008))
    made.append(M.soft(M.box((0, deep / 2 + 0.01, 0.505), (2 * fw - 0.03, deep + 0.05, 0.075), red), 0.03))
    back = M.soft(M.box((0, deep + 0.055, 0.93), (2 * bw - 0.13, 0.09, 0.80), red, (math.radians(-3), 0, 0)), 0.04)
    made.append(back)
    # The crest: on each side an arch from the post to behind his head and a scroll that rises beside it, and a pearl between.
    y = deep + 0.10

    def round_(keys):
        k = np.array(keys, float)
        k = np.concatenate([2 * k[:1] - k[1:2], k, 2 * k[-1:] - k[-2:-1]])
        u = np.linspace(0, 1, 9)[:-1, None]
        way = [0.5 * (2 * q + (r - p) * u + (2 * p - 5 * q + 4 * r - e) * u ** 2 + (3 * q - p - 3 * r + e) * u ** 3) for p, q, r, e in zip(k, k[1:], k[2:], k[3:])]
        return np.concatenate(way + [k[-2:-1]])

    for s in (-1, 1):
        for keys, r in ((((0.45, -0.10), (0.41, -0.05), (0.36, -0.015), (0.30, -0.002), (0.24, -0.02), (0.20, -0.07), (0.18, -0.15)), 0.018),
                        (((0.16, -0.20), (0.175, -0.10), (0.19, 0.0), (0.18, 0.08), (0.12, 0.125), (0.05, 0.12)), 0.018)):
            way = round_(keys)
            t.tube("g", [(s * q[0], y, high + q[1]) for q in way], [r * (0.75 + 0.25 * math.sin(math.pi * k / (len(way) - 1))) for k in range(len(way))], 12)
    o = M.turned(ball(0.062), pearl, 28, "pearl")
    o.location = (0, y, high + 0.08)
    made.append(o)
    made += t.done({"g": gold}, ID, {})
    return M.joined(made, "throne")


NAVE, OFF, END, AISLE = 6.13, 0.56, 16.2, -7.66


def nave(lo=-9.0):
    """The hall as the audience shows it: x 0 is the left arcade, y runs to the throne."""
    left, right = R.Front((0, 0), (0, 1), (1, 0)), R.Front((NAVE, OFF), (0, 1), (-1, 0))
    gold, gilt, beam_, brown, red = R.hall_stuffs()
    hi, bay = END, R.BAY
    R.hall_floor(left, lo, hi, AISLE - 0.6, NAVE + 4.0, 0.22)
    R.vaults(left, ((0.12, NAVE - 0.12), (AISLE + 0.02, -0.12)), lo, hi, R.SPRING, bay, tie=Q.wood((38, 22, 16), "m_darktie", "x", None, 0.3))
    R.arcade(left, range(-4, 6), range(-3, 6), lo, hi, bay, (-2, 0, 2, 4), (190, 98, 58), (168, 146, 126))
    R.arcade(right, range(-4, 6), range(-3, 6), lo - OFF, hi - OFF, bay, (-2, 0, 2, 4), (190, 98, 58), (168, 146, 126))
    # The aisle's wall and its end, courses and cloth.
    wall = R.Front((AISLE, 0), (0, 1), (1, 0))
    end = R.Front((0, END), (1, 0), (0, -1))
    wall_s, wall_o = R.cream_blocks(wall, "m_hallwall", "s"), R.cream_blocks(end, "m_hallend", "s")
    wall.wall(lo, hi, 0, 5.8, wall_s, 0.0, 0.5)
    M.put([end.at(a, 0, z) for a, z in ((AISLE - 0.5, 0), (0.1, 0), (0.1, 9.6), (AISLE - 0.5, 9.6))], [(0, 1, 2, 3)], wall_o, "end")
    M.put([end.at(a, 0, z) for a, z in ((NAVE - 0.1, 0), (NAVE + 4, 0), (NAVE + 4, 9.6), (NAVE - 0.1, 9.6))], [(0, 1, 2, 3)], wall_o, "end")
    far = R.Front((NAVE + 4.0, 0), (0, 1), (-1, 0))
    far.wall(lo, hi, 0, 9.6, wall_s, 0.0, 0.5)
    green = Q.simple((150, 164, 36), 0.6, 0.3, "m_dadoedge", 0.3, 5)
    for f, a, b, w in ((wall, lo, hi, "s"), (end, AISLE, 0.0, "s"), (end, 0.0, NAVE + 4, "s"), (far, lo, hi, "s")):
        for z, h in ((2.6, 0.13), (3.93, 0.13), (4.98, 0.13)):
            if not (f is end and a == 0.0):
                f.box((a + b) / 2, z, b - a, h, 0.03, 0.1, red)
        f.box((a + b) / 2, 0.16, b - a, 1.18, 0.03, 0.08, snow_cloth(f, "m_dado", w))
        f.box((a + b) / 2, 1.34, b - a, 0.07, 0.06, 0.12, green)
        f.box((a + b) / 2, 0.09, b - a, 0.08, 0.06, 0.12, green)
        f.box((a + b) / 2, 0.0, b - a, 0.1, 0.06, 0.12, brown)
    wall.box((lo + hi) / 2, 5.12, hi - lo, 0.16, 0.1, 0.24, gold)
    end.box((AISLE) / 2, 5.12, -AISLE, 0.12, 0.05, 0.12, gold)
    return left, right, wall, end


def court_gown(skirt, front, hair=None, bodice=None):
    """The missions' lady in another silk, her hair another colour."""
    def dye(n, c, k):
        r, g, b = n.node("SeparateColor", c).outputs[:3]
        light = n.math("ADD", n.math("ADD", n.math("MULTIPLY", r, 0.3), n.math("MULTIPLY", g, 0.5)), n.math("MULTIPLY", b, 0.2))
        blue = n.span(n.math("SUBTRACT", b, n.math("MULTIPLY", r, 1.6)), 0.02, 0.06, 0.0, 1.0)
        below = n.span(k, 0.56, 0.6, 1.0, 0.0)
        silk = lambda colour: n.times(S.lin(*colour), n.math("ADD", 0.35, n.math("MULTIPLY", light, 2.6)))  # noqa: E731
        q = n.mix(below, n.mix(blue, c, silk(bodice or skirt)), n.mix(blue, silk(front), silk(skirt)))
        crown = n.math("MULTIPLY", n.span(n.math("DIVIDE", r, n.math("MAXIMUM", b, 0.002)), 3.0, 3.8, 0.0, 1.0), n.span(k, 0.86, 0.9, 0.0, 1.0))
        return n.mix(n.math("MULTIPLY", crown, 0.85), q, n.times(S.lin(*(hair or (232, 188, 84))), n.math("ADD", 0.25, n.math("MULTIPLY", light, 2.6))))
    return dye


# --- doors, 472..562 -----------------------------------------------------------------------------------------

DOOR_EYE = [(472, (-1.52, -5.46, 1.82)), (490, (-1.05, -5.98, 1.68)), (510, (-0.55, -6.39, 1.60)), (526, (-0.20, -6.85, 1.45)), (541, (-0.05, -7.2, 1.32)), (562, (-0.05, -7.2, 1.32))]
DOOR_YAW = [(472, 14.8), (490, 10.0), (510, 5.0), (526, 2.0), (541, 0.7), (562, 0.7)]
DOOR_PITCH = [(472, 2.85), (490, 3.8), (510, 4.6), (526, 5.3), (541, 5.85), (562, 5.85)]


def arc(half, low, top, n=24):
    """A flat arch's line from its left foot to its right, over (0, top)."""
    h = top - low
    r = (half * half + h * h) / (2 * h)
    a = math.asin(half / r)
    return [(r * math.sin(q), top - r + r * math.cos(q)) for q in np.linspace(-a, a, n)]


def doors():
    cam = T.camera()
    R.room_light((0.34, 0.33, 0.36), 0.03, 0.42)
    gold, gilt, beam_, brown, red = R.hall_stuffs()
    wide, wall_y = 6.22, 0.40
    f = R.Front((0, wall_y), (1, 0), (0, -1))
    blocks = R.cream_blocks(f, "m_doorwall", "s", (186, 172, 132))
    inner, outer = [(-1.55, 0.0)] + arc(1.55, 3.2, 3.77) + [(1.55, 0.0)], [(-2.03, 0.0)] + arc(2.03, 3.32, 4.33) + [(2.03, 0.0)]
    middle = [(-1.8, 0.0)] + arc(1.8, 3.26, 4.05) + [(1.8, 0.0)]
    for a, b in ((-7.5, -1.8), (1.8, 7.5)):
        M.put([f.at(x, 0, z) for x, z in ((a, 0), (b, 0), (b, 7), (a, 7))], [(0, 1, 2, 3)], blocks, "wall")
    M.put([f.at(x, 0, z) for x, z in middle[1:-1]] + [f.at(x, 0, 7) for x, _ in middle[1:-1]], [(k, k + 1, 25 + k, 24 + k) for k in range(23)], blocks, "wall")
    green = Q.simple((150, 164, 36), 0.6, 0.3, "m_dadoedge", 0.3, 5)
    for s in (-1, 1):
        a, b = 2.0, 7.5
        m, w = s * (a + b) / 2, b - a
        for z, a_ in ((2.45, 1.9), (3.64, 1.5), (4.85, 0.0)):       # the upper ones run on behind the arch
            f.box(s * (a_ + b) / 2, z, b - a_, 0.13, 0.02, 0.08, red)
        f.box(m, 0.16, w, 1.16, 0.03, 0.08, snow_cloth(f, "m_doorcloth", "s", 0.42))
        f.box(m, 1.31, w, 0.08, 0.06, 0.12, green)
        f.box(m, 0.09, w, 0.08, 0.06, 0.12, green)
        f.box(m, 0.0, w, 0.1, 0.06, 0.12, brown)
    # The two arcades that end here, coming towards us.
    for x, out in ((-wide / 2, 1), (wide / 2, -1)):
        R.arcade(R.Front((x, 0), (0, 1), (out, 0)), range(-4, 0), range(-3, 1), -11, wall_y, R.BAY, (), (178, 92, 54))
    # The frame: broad boards round the opening, a lip on either edge, pegs in pairs and round heads between them.
    oak, oak2 = Q.wood((158, 68, 22), "m_doorframe", "z", None, 0.6, 0.55, 0.28, 2.2), Q.wood((190, 84, 28), "m_doorpegs", "z", None, 0.4, 0.5, 0.35, 2.0)
    face = 0.13
    verts = [f.at(x, o, z) for o in (face, -0.55) for x, z in inner] + [f.at(x, o, z) for o in (face, 0.0) for x, z in outer]
    n = len(inner)
    M.put(verts, [(k, k + 1, 2 * n + k + 1, 2 * n + k) for k in range(n - 1)] + [(n + k, n + k + 1, k + 1, k) for k in range(n - 1)] + [(2 * n + k, 2 * n + k + 1, 3 * n + k + 1, 3 * n + k) for k in range(n - 1)], oak, "frame")
    t = V.Parts()
    ball = M.turned([(0.045 * math.sin(k), -0.045 * math.cos(k)) for k in np.linspace(0, math.pi, 12)], oak2, 16, "corner")
    R.hidden(ball)
    for line, r, o in ((inner, 0.045, face), (outer, 0.045, face - 0.01)):
        for part in (line[:2], line[1:-1], line[-2:]):
            t.tube("w", [f.at(x, o, z) for x, z in part], r, 12)
        for x, z in (line[1], line[-2]):
            f.put(ball, x, z, o)
    t.done({"w": oak2}, ID, {})
    head = M.turned([(0.0, 0.055), (0.03, 0.05), (0.055, 0.035), (0.068, 0.012), (0.07, 0.0)], oak2, 24, "head")
    head.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    R.hidden(head)
    for s in (-1, 1):
        for z in (0.02, 0.98, 1.95, 2.93):
            for d in (-0.095, 0.095):
                M.soft(f.box(s * 1.79 + d, z, 0.085, 0.2, face + 0.045, 0.06, oak2), 0.01)
        for z in (0.55, 1.52, 2.50):
            f.put(head, s * 1.79, z, face)
    curve = arc(1.8, 3.26, 4.05, 101)
    for k in (-0.52, -0.3, -0.1, 0.1, 0.3, 0.52):
        i = 50 + round(50 * k)
        (x, z), (x1, z1) = curve[i], curve[i + 1]
        lean = math.atan2(z1 - z, x1 - x)
        if abs(k) in (0.1, 0.52):
            f.put(head, x, z, face)
        else:
            for d in (-0.09, 0.09):
                o = M.box(f.at(x + d * math.cos(lean), face + 0.015, z + d * math.sin(lean)), (0.085, 0.06, 0.2), oak2, (0, -lean, 0))
                M.soft(o, 0.01)
    # The two leaves, planks on our side, panels on the other; each turns about its hinge.
    leaves = [leaf_of_door(s, arc(1.55, 3.2, 3.77, 49)) for s in (-1, 1)]
    # The room behind: a long painted wall, its vault, the pictures on it.
    room = R.Front((0, 4.75), (1, 0), (0, -1))
    R.hall_floor(R.Front((0, wall_y - 0.5), (1, 0), (0, 1)), -9, 9, -9, 6)
    M.put([room.at(a, 0, z) for a, z in ((-9, 0), (9, 0), (9, 4.5), (-9, 4.5))], [(0, 1, 2, 3)], R.cream_blocks(room, "m_roomwall", "s", (186, 172, 132)), "room")
    for z in (2.15, 3.17):
        room.box(0, z, 18, 0.13, 0.02, 0.08, red)
    room.box(0, 4.24, 18, 0.12, 0.03, 0.1, red)
    room.box(0, 4.36, 18, 0.14, 0.08, 0.2, gold)
    room.box(0, 0.16, 18, 1.04, 0.03, 0.08, snow_cloth(room, "m_roomcloth", "s", 0.36))
    room.box(0, 1.19, 18, 0.07, 0.06, 0.12, green)
    room.box(0, 0.05, 18, 0.1, 0.06, 0.12, green)
    R.vaults(room, ((0.0, 4.2),), -9, 9, 4.42, R.BAY, False)
    for x, picture in ((-2.92, "hall_b.jpg"), (0.0, "hall_a.jpg"), (2.86, "hall_b.jpg")):
        M.framed(os.path.join(HERE, "paintings", picture), 1.66, 1.98, room.at(x, 0.05, 1.56 - 0.26), 0, 0, R.brocade("m_hallframe", (226, 178, 70), (92, 60, 20), 14.0), 0.26, 0.85)
    M.put([f.at(a, -0.5, z) for a, z in ((-9, 0), (-1.6, 0), (-1.6, 7), (-9, 7))] + [f.at(a, -0.5, z) for a, z in ((1.6, 0), (9, 0), (9, 7), (1.6, 7))], [(0, 1, 2, 3), (4, 5, 6, 7)], brown, "behind")
    guard = E.Person("guard", 1.94, T.green_guard)
    pair = [(E.Actor(guard), Vector((x, 3.1, 0)), 0.1 + k * 0.5) for k, x in enumerate((-0.78, 1.0))]
    prince = E.Actor(E.Person("prince", 2.1))
    prince.wear(sword(), "hips", rest_sword())
    line = [(500, (0.05, 1.55)), (536, (0.02, 1.28)), (544, (0.0, 0.75)), (552, (0.0, -0.25)), (562, (0.02, -1.3))]
    # Light: a high window's behind us at the left, which the open leaf keeps from the room; the room's own, on its wall.
    day = R.lamp(Vector((-3.75, -4.2, 2.9)), Vector((1.6, -0.6, 1.9)), 260, (1.0, 1.0), (255, 226, 182))
    day.visible_glossy = True
    R.lamp(Vector((-3.7, -9.6, 3.2)), Vector((1.0, 0.5, 2.0)), 70, (0.8, 1.4), (255, 226, 188))
    R.lamp(Vector((4.1, -1.3, 2.9)), Vector((3.2, 0.4, 2.1)), 26, (0.5, 0.9), (255, 226, 188), 120)       # behind the open leaf
    R.lamp(Vector((0.0, 0.75, 2.9)), Vector((0.0, 3.4, 1.2)), 9, (2.0, 0.4), (226, 232, 255))
    R.lamp(Vector((0.0, 3.35, 4.1)), Vector((0.0, 4.75, 1.4)), 40, (6.0, 0.3), (255, 238, 212))
    R.lamp(Vector((0.0, 2.0, 2.6)), Vector((0.0, 3.6, 6.5)), 34, (5.0, 0.8), (226, 234, 255))

    swing = [(503, 0), (504, 9), (505, 25), (506, 44), (507, 68), (508, 88), (509, 104), (510, 111), (514, 106.5), (519, 103.5), (530, 104)]

    def animate(f_):
        T.aim(cam, path(DOOR_EYE, f_), path(DOOR_YAW, f_), path(DOOR_PITCH, f_))
        for leaf, s in zip(leaves, (-1, 1)):
            shade_of(s, path([(503, 1.0), (505, 1.9), (507, 2.2)] if s < 0 else [(503, 1.0), (505, 0.45), (507, 0.2)], f_))
            leaf.matrix_world = Matrix.Translation((s * 1.55, wall_y - 0.07, 0)) @ Matrix.Rotation(math.radians(path(swing, f_) if f_ > 503 else 0) * s, 4, "Z")
        x, y = path(line, f_)
        gone = sum(math.dist(path(line, k), path(line, k + 1)) for k in range(500, f_))
        go = smooth((f_ - 532) / 8)
        pace = E.walk(gone / E.reach(2.1, 21) + 0.25, 21, 16, 26, 2)
        rest = E.merged(E.hanging(26, 14), {"spine": (0.7 * math.sin(f_ * 0.2), 0, 0)})
        prince.set(E.between(rest, pace, go), (x, y, 0), -90)
        for k, (who, p, shift) in enumerate(pair):
            who.set(E.merged(E.hanging(), {"head": (0, 0, 5 * math.sin(f_ * 0.07 + k)), "spine": (0.7 * math.sin(f_ * 0.19 + k), 0, 0)}), p, -90 + (6 if k == 0 else -8))
        return cam

    return animate


def turning(material, name):
    """Wood whose shade is set from frame to frame: a leaf that turns to the window or from it. Its factor is the node called name."""
    t = material.node_tree
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    if name not in t.nodes:
        n = t.nodes.new("ShaderNodeMix")
        n.name, n.data_type, n.blend_type = name, "RGBA", "MULTIPLY"
        n.inputs[0].default_value, n.inputs[7].default_value = 1.0, (1, 1, 1, 1)
        t.links.new(bsdf.inputs["Base Color"].links[0].from_socket, n.inputs[6])
        t.links.new(n.outputs[2], bsdf.inputs["Base Color"])
    return material


def shade_of(side, k):
    n = bpy.data.materials["m_leafplank%d" % side].node_tree.nodes["leaf%d" % side]
    n.inputs[7].default_value = (k, k, k, 1)


def leaf_of_door(side, line):
    """A leaf of the doors, its hinge at the origin, reaching towards the middle; its face to us (-y) is planks, the other
    panels in a frame. line is the opening's arch."""
    wide, deep = 1.545, 0.10
    wood, dark = turning(Q.wood((118, 47, 13), "m_leafplank%d" % side, "z", None, 0.6, 0.6, 0.22, 2.4), "leaf%d" % side), Q.wood((170, 74, 24), "m_leafframe", "z", None, 0.55, 0.55, 0.28, 2.2)
    pts = [(x, z) for x, z in line if (x <= 0) == (side < 0) or abs(x) < 1e-6]
    pts = sorted({(round(abs(abs(x) - 1.55), 4), round(z, 4)) for x, z in pts})        # from the hinge to the middle
    pts = [(min(x, wide), z - 0.012) for x, z in pts]
    to = -side                                               # the way from the hinge to the middle
    ring = [(0.004, 0.012)] + [(wide - 0.0, 0.012)] + pts[::-1]
    n = len(ring)
    verts = [(to * x, y, z) for y in (0.0, deep) for x, z in ring]
    front, back = tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))
    faces = [front, back] + [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)]
    if to < 0:
        faces = [q[::-1] for q in faces]
    parts = [M.put(verts, faces, wood, "leaf")]
    shade = Q.wood((62, 26, 10), "m_leafshade", "z", None, 0.6, 0.55, 0.28, 2.2)
    for m in (Q.wood((196, 96, 52), "m_leafedge", "z", None, 0.5, 0.55, 0.28, 2.2), shade if side < 0 else Q.wood((160, 68, 20), "m_leafback", "z", None, 0.6, 0.6, 0.22, 2.4)):
        parts[0].data.materials.append(m)
    for k, q in enumerate(parts[0].data.polygons):
        q.material_index = (0, 2)[k] if k < 2 else 1
    if side < 0:                                             # the left one's panels turn from the light
        dark = shade
    height = lambda x: float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts]))  # noqa: E731
    # Stiles, rails and the arch's own rail, the panels lying lower: plain on the back, only just raised on our side.
    y = deep + 0.016
    for y_, thick, m in ((y, 0.034, dark), (-0.002, 0.016, wood)):
        for x in (0.075, 0.77, wide - 0.075):
            h = height(x) - 0.02
            parts.append(M.soft(M.box((to * x, y_, h / 2 + 0.01), (0.15, thick, h), m), 0.012 if thick > 0.02 else 0.005))
        for z in (0.12, 0.70, 1.22, 1.74, 2.28, 2.82):
            parts.append(M.soft(M.box((to * wide / 2, y_ - 0.002, z), (wide - 0.02, thick - 0.007, 0.13 if z > 0.2 else 0.22), m), 0.012 if thick > 0.02 else 0.005))
    t = V.Parts()
    t.tube("w", [(to * x, y - 0.012, z - 0.06) for x, z in pts], 0.06, 10)
    parts += t.done({"w": dark}, ID, {})
    # The ring handles, one on each side, a lion's mask over each; the lock's plate on the edge.
    gilt, steel = Q.metal((240, 204, 86), 0.28, "m_doorring", 0.25, 40), Q.simple((214, 214, 216), 0.35, 0.6, "m_lock", 0.2, 30)
    x = to * (wide - 0.44)
    for y_, d in ((-0.008, -1), (deep + 0.03, 1)):
        o = M.turned([(0.0, 0.055), (0.022, 0.05), (0.036, 0.034), (0.046, 0.014), (0.05, 0.0)], gilt, 24, "mask")
        o.data.transform(Matrix.Translation((x, y_, 1.47)) @ Matrix.Rotation(math.pi / 2 * (1 if d < 0 else -1), 4, "X"))
        parts.append(o)
        t = V.Parts()
        t.tube("g", [(x + 0.078 * math.sin(a), y_ + d * (0.055 - 0.03 * (1 - math.cos(a)) / 2), 1.37 + 0.088 * math.cos(a)) for a in np.linspace(0, math.tau, 25)], 0.0095, 10)
        for s in (-1, 1):
            t.tube("g", [(x + 0.01 * s, y_ + d * 0.03, 1.52), (x + 0.035 * s, y_ + d * 0.025, 1.535), (x + 0.04 * s, y_ + d * 0.01, 1.50)], 0.009, 8)
        parts += t.done({"g": gilt}, ID, {})
    parts.append(M.soft(M.box((to * (wide + 0.002), deep / 2, 1.66), (0.008, 0.062, 0.19), steel), 0.003))
    return M.joined(parts, "leaf")


# --- audience, 563..693 --------------------------------------------------------------------------------------

HALL_EYE = [(563, (5.18, -7.25, 1.69)), (580, (5.11, -6.60, 1.68)), (600, (5.05, -5.78, 1.67)), (615, (5.02, -5.35, 1.66)), (630, (5.01, -5.05, 1.66)), (693, (5.01, -5.05, 1.66))]
HALL_YAW = [(563, -15.2), (580, -15.25), (600, -15.3), (615, -15.42), (630, -15.51), (693, -15.51)]
HALL_PITCH = [(563, 2.8), (580, 3.2), (600, 3.55), (615, 3.7), (630, 3.78), (693, 3.78)]
SEAT = Vector((3.16, 13.1, 0.34))


def kneeling():
    p = E.merged(E.hanging(24, 26), {"thigh.L": (84, 2, 0), "shin.L": (-88, 0, 0), "foot.L": (4, 0, 0), "thigh.R": (-4, 0, 0), "shin.R": (-82, 0, 0), "foot.R": (-50, 0, 0), "spine": (12, 0, 0), "neck": (10, 0, 0), "head": (10, 0, 0)})
    return p


def audience():
    cam = T.camera()
    R.room_light((0.34, 0.36, 0.44), 0.09, 0.9)
    left, right, wall, end = nave()
    gold, gilt, beam_, brown, red = R.hall_stuffs()
    # The end: blue cloth to the vault, a pelmet, two curtains drawn aside, a small canopy between them.
    plain = velvet("m_backcloth", (20, 40, 128), 0.3)
    folds = [(x, END - 0.05 - 0.018 * math.sin(x * 21) - 0.012 * math.sin(x * 47), z) for z in (0.0, 9.0) for x in np.linspace(0.0, NAVE, 260)]
    M.put(folds, [(k, k + 1, 261 + k, 260 + k) for k in range(259)], plain, "back", True)
    silk, heavy = velvet("m_drape", (62, 92, 196), 0.5), velvet("m_heavy", (66, 98, 206), 0.5, 0.72)
    z0, z1 = 5.02, 5.66
    row = np.linspace(0.12, NAVE - 0.12, 420)
    pelmet = [(x, END - 0.52 - 0.055 * math.sin(math.tau * (x - 0.12) / 0.27) * (0.5 + 0.5 * k), z0 + (z1 - z0) * (1 - k)) for k in (0.0, 0.5, 1.0) for x in row]
    M.put(pelmet, [(j * 420 + k, j * 420 + k + 1, (j + 1) * 420 + k + 1, (j + 1) * 420 + k) for j in range(2) for k in range(419)], silk, "pelmet", True).modifiers.new("cloth", "SOLIDIFY").thickness = 0.02
    t = V.Parts()
    for z in (z0 + 0.01, z1):
        t.tube("g", [(x, END - 0.535 - (0.055 if z < 5.2 else 0.028) * math.sin(math.tau * (x - 0.12) / 0.27), z) for x in row[::2]], 0.026, 6)
    t.tube("s", [(1.96, END - 0.5, 3.94), (3.96, END - 0.5, 3.94)], 0.035, 8)
    t.tube("s", [(1.7, END - 0.5, 3.66), (4.2, END - 0.5, 3.66)], 0.035, 8)
    t.done({"g": gold, "s": silk}, ID, {})
    M.put([(1.96, END - 0.5, 3.94), (3.96, END - 0.5, 3.94), (4.2, END - 0.5, 3.66), (1.7, END - 0.5, 3.66)], [(0, 1, 2, 3)], silk, "canopy")
    M.turned([(0.045 * math.sin(k), 0.045 - 0.045 * math.cos(k)) for k in np.linspace(0, math.pi, 14)], gold, 20, "tassel").location = (3.0, END - 0.55, 4.86)
    drape(((0.15, END - 0.36, z0 + 0.1), (3.0, END - 0.36, z0 + 0.1)), (0.55, END - 0.42, 1.75), 0.02, heavy, 9, 0.15, 0.42)
    drape(((NAVE - 0.15, END - 0.36, z0 + 0.1), (3.0, END - 0.36, z0 + 0.1)), (NAVE - 0.55, END - 0.42, 1.75), 0.02, heavy, 9, 0.15, 0.42)
    # The dais, two steps, and the carpet over them and down the nave.
    marble = R.hall_marble()
    for y0, h in ((11.8, 0.17), (12.2, 0.34)):
        M.soft(M.box((3.15, (y0 + END) / 2, h / 2), (3.9 - (0.3 if h > 0.2 else 0), END - y0, h), marble), 0.015)
    gilt_throne().location = SEAT
    carpet(((-9.0, 0.0), (11.79, 0.0), (11.79, 0.17), (12.19, 0.17), (12.19, 0.34), (13.6, 0.34)), 2.2, 4.05)
    # Lions, paintings, chairs along the aisle.
    for y in (5.98, 11.45):
        for z, w, d_, h in ((0.0, 1.12, 1.56, 0.2), (0.2, 0.98, 1.42, 0.68), (0.88, 1.12, 1.56, 0.18)):
            M.soft(M.box((-4.38, y, z + h / 2), (d_, w, h), marble), 0.012)
        R.lion(Vector((-4.42, y, 1.06)), math.radians(26), 1.42, marble)
    frame = R.brocade("m_hallframe", (226, 178, 70), (92, 60, 20), 14.0)
    M.framed(os.path.join(HERE, "paintings", "hall_a.jpg"), 1.86, 2.66, wall.at(11.42, 0.05, 1.98 - 0.28), 90, 0, frame, 0.28, 0.8)
    M.framed(os.path.join(HERE, "paintings", "hall_b.jpg"), 1.86, 2.66, end.at(-4.06, 0.05, 1.98 - 0.28), 0, 0, frame, 0.28, 0.8)
    for k in range(4):
        R.chair(wall, 13.0 + 0.95 * k, 0.42)
    for k in range(2):
        R.chair(end, -2.2 + 0.9 * k, 0.42)
    # The court.
    lady = "tools/comfyui/missions_ny/models/lady.glb"
    folk = []
    for x, y, tall, yaw, dye in ((0.42, 6.95, 2.0, -58, court_gown((112, 176, 222), (240, 224, 168), (240, 200, 96), (150, 92, 158))), (0.72, 11.2, 1.92, -50, court_gown((206, 120, 138), (222, 150, 160), (120, 70, 40))),
                                 (5.66, 10.3, 1.98, -128, court_gown((170, 160, 62), (202, 190, 84), (70, 40, 26), (92, 100, 96)))):
        folk.append((standing("lady", tall, (0, 0, 0), 0, dye, lady.replace("lady.glb", "%s.glb")), (x, y, 0), yaw))
    for x, y, yaw in ((0.18, 9.9, -48), (4.7, 11.9, -112)):
        folk.append((standing("courtier", 2.0, (0, 0, 0), 0), (x, y, 0.17 if y > 11.8 else 0), yaw))
    groups = []
    for objs, p, yaw in folk:
        g = bpy.data.objects.new("folk", None)
        bpy.context.scene.collection.objects.link(g)
        for o in objs:
            o.parent = g
        groups.append((g, p, yaw))
    prince = E.Actor(E.Person("prince", 2.3))
    king = E.Actor(E.Person("king", KING))
    # Light: the day through the windows at the left and behind us, the vault lit from below, the throne from the front.
    R.lamp(Vector((-6.6, 1.0, 3.6)), Vector((-1.0, 6.0, 1.0)), 360, (1.8, 3.2), (255, 240, 214)).visible_glossy = True
    R.lamp(Vector((-3.0, -6.0, 3.2)), Vector((-4.6, 8.0, 1.8)), 460, (2.0, 1.6), (255, 232, 200))
    R.lamp(Vector((2.0, -8.4, 3.4)), Vector((3.4, 5.0, 1.0)), 430, (1.6, 1.6), (255, 230, 196)).visible_glossy = True
    R.lamp(Vector((3.0, 7.0, 4.6)), Vector((3.1, 14.6, 1.6)), 190, (2.2, 0.8), (255, 236, 208), 100)
    R.lamp(Vector((3.06, 3.5, 4.95)), Vector((3.06, 3.6, 9.0)), 380, (0.7, 22.0), (255, 238, 186))
    R.lamp(Vector((-3.9, 6.0, 4.95)), Vector((-3.9, 6.1, 9.0)), 230, (0.7, 18.0), (255, 238, 186))
    line = [(563, (2.62, 0.45)), (575, (2.72, 1.2)), (590, (2.84, 2.1)), (605, (2.98, 3.1)), (618, (3.06, 3.93)), (630, (3.08, 3.97)), (693, (3.08, 3.97))]
    down = [(604, (3.16, 12.72)), (616, (3.18, 12.3)), (628, (3.2, 11.55)), (642, (3.2, 10.75)), (650, (3.2, 10.6)), (693, (3.2, 10.6))]
    sit = E.merged(E.hanging(24, 0), {"thigh.L": (84, 2, 0), "shin.L": (-80, 0, 0), "foot.L": (-4, 0, 0), "thigh.R": (84, 2, 0), "shin.R": (-80, 0, 0), "foot.R": (-4, 0, 0), "arm.L": (18, -4, 0), "arm.R": (18, -4, 0), "fore.L": (52, 0, 0), "fore.R": (52, 0, 0)})
    kneel = kneeling()

    def animate(f):
        T.aim(cam, path(HALL_EYE, f), path(HALL_YAW, f), path(HALL_PITCH, f))
        x, y = path(line, f)
        gone = sum(math.dist(path(line, k), path(line, k + 1)) for k in range(563, f))
        still = smooth((f - 606) / 16)
        stand = E.merged(E.hanging(22, 14), {"spine": (0.6 * math.sin(f * 0.16), 0, 0), "head": (0, 0, 3 * math.sin(f * 0.05))})
        prince.set(E.between(E.walk(gone / E.reach(2.3, 20) + 0.1, 20, 14, 22, 2), stand, still), (x, y, 0), 90 + 2)
        kx, ky = path(down, f)
        kz = 0.17 * smooth((ky - 12.0) / 0.3) + 0.17 * smooth((ky - 11.6) / 0.3)
        up = smooth((f - 592) / 12)
        if f <= 604:
            turns = E.merged(E.between(sit, E.hanging(22, 14), up), {"spine": (22 * math.sin(math.pi * up), 0, 0)})
            seat = SEAT + Vector((0, 0.36 - 0.74 * up, 0))
            king.set(turns, seat, -90)
        else:
            went = sum(math.dist(path(down, k), path(down, k + 1)) for k in range(604, f))
            pace = E.walk(went / E.reach(KING, 18), 18, 12, 24, 2)
            pace = E.between(E.hanging(22, 14), pace, smooth((f - 605) / 5) * (1 - smooth((f - 642) / 7)))
            low = smooth((f - 652) / 15)
            king.set(E.between(pace, E.merged(kneel, {"head": (4 * math.sin(f * 0.1), 0, 0)}), low), (kx, ky, kz), -92)
        for k, (g, p, yaw) in enumerate(groups):
            sway = math.sin(f * 0.07 + 1.7 * k)
            g.location, g.rotation_euler = p, (0.004 * math.sin(f * 0.11 + k), 0.004 * sway, math.radians(yaw + 1.6 * sway))
        return cam

    return animate


def carpet(line, x0, x1):
    """A red runner over the points (y, z) of its middle, woven, its edges a little darker."""
    n = S.Net("m_carpet", 0.95, 0.08)
    pos = n.where()
    c = n.times(S.lin(178, 12, 20), n.span(n.noise(pos, 60.0, 3, 0.7), 0.3, 0.7, 0.72, 1.2))
    c = n.times(c, n.span(n.noise(pos, 0.8, 4, 0.6), 0.3, 0.7, 0.85, 1.1))
    n.bump(n.noise(pos, 90.0, 2, 0.7), 0.5, 0.006)
    m = n.done(c)
    pts = [(y, z + 0.012) for y, z in line]
    pts = [(y - (0.012 if 0 < k < len(pts) - 1 else 0), z) for k, (y, z) in enumerate(pts)]
    o = M.put([(x, y, z) for y, z in pts for x in (x0, x1)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(pts) - 1)], m, "carpet")
    return o


# --- throne, 694..824 ----------------------------------------------------------------------------------------

THRONE_FAR = [(694, 3.08), (700, 2.96), (708, 2.45), (716, 1.86), (722, 1.62), (728, 1.58), (824, 1.58)]


def bow(him, feather, low=1.315, high=1.385, turn=11.0, out=0.055, down=0.062):
    """The head of the man on the throne bent forward and down, the neck between low and high giving way: the original's looks
    at us from under his brows, with his chin at the doublet's edge, and the win's words stand clear of his eyes."""
    neck = np.concatenate([np.array([q.co for q in o.data.vertices]) for o in him])
    neck = neck[(np.abs(neck[:, 2] - low) < 0.03) & (np.abs(neck[:, 0]) < 0.07)]
    pivot = np.array([0.0, neck[:, 1].mean(), low])
    print("NECK", pivot, len(neck))

    def bent(v, n, w):
        a = math.radians(turn) * w
        c, s_ = np.cos(a), np.sin(a)
        r = v - pivot
        moved = np.stack([v[:, 0], pivot[1] + r[:, 1] * c - r[:, 2] * s_ - out * w, pivot[2] + r[:, 1] * s_ + r[:, 2] * c - down * w], 1)
        return moved, np.stack([n[:, 0], n[:, 1] * c - n[:, 2] * s_, n[:, 1] * s_ + n[:, 2] * c], 1)

    for o in list(him) + [feather]:
        me = o.data
        v = np.array([q.co for q in me.vertices])
        # The neck gives way at once, under the chin; the fur and the shoulders beside it over a hand's breadth.
        side = np.abs(v[:, 0])
        foot, top = np.interp(side, (0.07, 0.12), (low, low - 0.12)), np.interp(side, (0.07, 0.12), (high, high + 0.04))
        w = np.clip((v[:, 2] - foot) / (top - foot), 0, 1)
        w = w * w * (3 - 2 * w) * np.clip((0.36 - side) / 0.14, 0, 1)
        if o is feather:
            w = np.ones(len(v))
        corner = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", corner)
        n = np.array([q.vector for q in me.corner_normals])
        own = me.has_custom_normals
        v, _ = bent(v, np.zeros_like(v), w)
        n = bent(np.zeros_like(n), n, w[corner])[1]
        me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.update()
        if own:
            me.normals_split_custom_set(n)


def throne():
    cam = T.camera()
    R.room_light((0.30, 0.34, 0.50), 0.06, 0.95)
    wall = R.Front((0, 2.0), (1, 0), (0, -1))
    plain = velvet("m_backcloth", (20, 36, 118), 0.3)
    M.put([(x, 2.0, z) for z in (0.4, 4.0) for x in (-5, 5)], [(0, 1, 3, 2)], plain, "back")
    green = Q.simple((184, 176, 54), 0.6, 0.35, "m_thronedge", 0.3, 5)
    low = -0.585                                             # the hall's floor; the throne stands on a platform the carpet covers
    wall.box(0, low, 10, 0.60 - low, 0.02, 0.06, snow_cloth(wall, "m_thronecloth", "s", 0.52))
    wall.box(0, 0.58, 10, 0.055, 0.045, 0.1, green)
    wall.box(0, low, 10, 0.07, 0.045, 0.1, green)
    M.box((0, 0.0, low - 0.1), (10, 5.0, 0.2), Q.stone((112, 106, 100), (0.5, 0.5), 0.012, "m_dais"))
    M.soft(M.box((0, 0.63, low / 2 - 0.007), (2.36, 2.02, -low - 0.014), R.hall_marble()), 0.015)
    carpet(((-0.40, low), (-0.40, -0.014), (1.6, -0.014)), -1.17, 1.17)
    gilt_throne()
    him = standing("throne", 1.76, (0, 0, 0), -90)
    seat = bpy.data.objects.new("him", None)
    bpy.context.scene.collection.objects.link(seat)
    for o in him:
        o.parent = seat
    seat.location, seat.scale = (0, 0.175, 0.0), (0.94, 1.0, 1.0)
    feather = plume(him)
    bow(him, feather)
    feather.parent = seat
    # The curtains drawn to both sides, a gold band round the left one; the sword stands by the throne.
    heavy = velvet("m_heavy", (78, 100, 194), 0.5, 0.6)
    gold = Q.metal((244, 208, 66), 0.30, "m_thronegold", 0.7, 20)
    drape(((-3.5, 1.5, 3.3), (-0.05, 1.5, 3.3)), (-2.46, 1.35, 0.70), low, heavy, 8, 0.15, 0.30, sag=0.18)
    drape(((3.6, 1.5, 3.3), (0.42, 1.5, 3.3)), (2.75, 1.35, 0.70), low, heavy, 8, 0.15, 0.30, sag=0.18)
    for x in (-2.46, 2.75):
        o = M.turned([(0.2, -0.06), (0.215, -0.05), (0.215, 0.05), (0.2, 0.06)], gold, 40, "band")
        o.location, o.scale = (x, 1.35, 0.70), (1.0, 0.6, 1.0)
    o = sword(1.38)
    hilt, foot = Vector((-0.97, 0.70, 0.95)), Vector((-1.42, 0.90, -0.33))     # the ends of it, as the camera's way shows them
    way = (hilt - foot).normalized()
    o.matrix_world = Matrix.Translation(hilt - way * 0.25) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(12), 4, "Z")
    # Light: high from the left before him, a little from the right, the gold's own gleam from low in front.
    R.lamp(Vector((-2.6, -2.4, 2.9)), Vector((0.0, 0.4, 0.9)), 125, (1.0, 1.0), (255, 232, 200)).visible_glossy = True
    R.lamp(Vector((2.8, -1.6, 2.0)), Vector((0.1, 0.5, 0.9)), 16, (1.0, 1.6), (226, 232, 255))
    R.lamp(Vector((-1.2, -0.2, 3.6)), Vector((-0.4, 1.9, 1.4)), 26, (3.0, 0.5), (236, 238, 255))
    chest = []
    for o in him:
        v = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        chest.append((o, v.reshape(-1, 3).copy()))

    def animate(f):
        d = path(THRONE_FAR, f)
        k = (3.08 - d) / 1.5
        T.aim(cam, (0, -d, 0.74 + (1.25 - 0.74) * k), -2.6 - 1.2 * k, -3.7 * k)
        # He breathes while the camera comes, thirty frames a breath; from frame 727 the picture is held (pack.py).
        b = 0.5 - 0.5 * math.cos(math.tau * (f - 694) / 30)
        for o, v in chest:
            w = np.exp(-((v[:, 2] - 1.12) / 0.17) ** 2) * (np.abs(v[:, 0]) < 0.42)
            q = v.copy()
            q[:, 1] -= 0.007 * b * w
            q[:, 2] += 0.005 * b * np.clip((v[:, 2] - 0.85) / 0.35, 0, 1)
            o.data.vertices.foreach_set("co", q.ravel())
            o.data.update()
        return cam

    return animate

