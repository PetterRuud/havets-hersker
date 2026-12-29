"""What the scenes the painter was shown are laid out with (events_sent.py, missions_sent.py, papers_sent.py): places given in
the original's 240 x 144 picture (pic_at, pic_ground, pic_units), the camera and the render's settings, and the four
scenes of the first, low-poly news films that a painted picture was made from: ESCRA07, ESCRA10 and ESCRA02 for the box
after a battle, ESCRB04 for the mission letter's mutiny. The films themselves are news_films.py's since 2026-12-29, and what
was here for the others went then (news_render.py and fires.py, in git at 1e77b103).

Nothing is rendered by this file. A scene builds itself and returns animate(frame, count), which sets it to a frame.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/battle/boards"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/missions_ny"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/films_ny"))
import events_render as E  # noqa: E402  (puts icons/commands and tools/blender on the path)
import build as B  # noqa: E402
import build_battle as BB  # noqa: E402, F401  (missions_sent.py's)
import town_buildings as TB  # noqa: E402
import people as P  # noqa: E402
import missions_render as M  # noqa: E402
import scene_kit as sk  # noqa: E402

PW, PH = 240.0, 144.0       # the original's picture, the unit every place below is given in
TAU = math.tau
col = E.col


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def camera(at, look, lens=35.0):
    E.camera(at, look, lens)
    cam = bpy.context.scene.camera
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_start = 0.05
    return cam


def aim(cam, at, look, roll=0.0):
    """Moves the camera to at, looking at look, rolled by roll degrees."""
    cam.location = Vector(at)
    q = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y")
    if roll:
        q = q @ Matrix.Rotation(math.radians(roll), 4, "Z").to_quaternion()
    cam.rotation_euler = q.to_euler()


def pic_ray(cam, px, py):
    """The ray through the point (px, py) of the original's 240 x 144 picture."""
    d = cam.data
    k = d.sensor_width / d.lens / PW
    local = Vector(((px - PW / 2.0) * k, (PH / 2.0 - py) * k, -1.0))
    return Vector(cam.location), (cam.rotation_euler.to_matrix() @ local).normalized()


def pic_at(cam, px, py, depth):
    """The point that shows at (px, py), depth units ahead of the camera along its axis."""
    o, d = pic_ray(cam, px, py)
    ahead = cam.rotation_euler.to_matrix() @ Vector((0.0, 0.0, -1.0))
    return o + d * (depth / d.dot(ahead))


def pic_ground(cam, px, py, z=0.0):
    """The point at height z that shows at (px, py)."""
    o, d = pic_ray(cam, px, py)
    return o + d * ((z - o.z) / d.z)


def pic_units(cam, point, px):
    """How many units px pixels of the original's picture span at point's depth."""
    ahead = cam.rotation_euler.to_matrix() @ Vector((0.0, 0.0, -1.0))
    depth = (Vector(point) - Vector(cam.location)).dot(ahead)
    return px * depth * cam.data.sensor_width / cam.data.lens / PW


class Dyn:
    """Objects rebuilt every frame (figures that move their arms, flames, a cloth): `with dyn:` removes
    the last frame's and records what the block makes."""

    def __init__(self):
        self.names = []

    def clear(self):
        for n in self.names:
            o = bpy.data.objects.get(n)
            if o is None:
                continue
            me = o.data
            bpy.data.objects.remove(o)
            if me is not None and me.users == 0:
                if isinstance(me, bpy.types.Mesh):
                    bpy.data.meshes.remove(me)
                elif isinstance(me, bpy.types.Light):
                    bpy.data.lights.remove(me)
        self.names = []

    def __enter__(self):
        self.clear()
        self.before = set(bpy.data.objects.keys())
        return self

    def __exit__(self, *exc):
        self.names = [n for n in bpy.data.objects.keys() if n not in self.before]


def wave_cloth(w, h, material, t, waves=1.3, depth=0.18, droop=0.1, nx=10, nz=6, name="cloth"):
    """A flag's cloth in the xz plane, its hoist on x = 0, its folds travelling to the fly with t
    (seconds)."""
    bm = bmesh.new()
    grid = []
    for i in range(nx + 1):
        u = i / nx
        row = []
        for j in range(nz + 1):
            v = j / nz
            ph = TAU * (waves * u - 1.1 * t) + 0.6 * v
            y = depth * w * math.sin(ph) * u ** 0.7
            x = w * u * (1.0 - 0.06 * (1 - math.cos(ph)) * u)
            z = -h * v - droop * h * u ** 2 + 0.04 * h * math.sin(ph * 1.7 + v)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(nx):
        for j in range(nz):
            bm.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
    return B.from_bmesh(bm, name, material)


def rope(a, b, sag=0.0, r=0.02, material=None, n=6):
    """A rope from a to b, sagging by sag at its middle."""
    a, b = Vector(a), Vector(b)
    pts = [tuple(a.lerp(b, k / n) - Vector((0, 0, sag * 4 * (k / n) * (1 - k / n)))) for k in range(n + 1)]
    return B.tube(pts, r, material or col("1e1810", 0.9), segs=4, name="rope")


def ratlines(foot_a, foot_b, top, rungs, material, r=0.035, rung_r=0.022, shrouds=5):
    """A ladder of shrouds from a line of feet (foot_a to foot_b) up to one top, with rungs across."""
    foot_a, foot_b, top = Vector(foot_a), Vector(foot_b), Vector(top)
    for k in range(shrouds):
        f = foot_a.lerp(foot_b, k / max(1, shrouds - 1))
        B.tube([tuple(f), tuple(top)], r, material, segs=4, name="shroud")
    for k in range(1, rungs + 1):
        t = k / (rungs + 1)
        B.tube([tuple(foot_a.lerp(top, t)), tuple(foot_b.lerp(top, t))], rung_r, material, segs=3, name="ratline")


# --- The mob: ESCRA07 (revolt) and ESCRB04 (mutiny) ---------------------------------------------

POSE = {k: (Vector(v[0]), Vector(v[1])) for k, v in P.POSES.items()}
POSE["fist"] = (Vector((-0.34, -0.06, 1.72)), Vector((-0.3, -0.1, 2.05)))
POSE["wield"] = (Vector((-0.4, -0.12, 1.45)), Vector((-0.5, -0.22, 1.62)))
POSE["low"] = (Vector((-0.34, -0.1, 1.2)), Vector((-0.4, -0.24, 1.16)))


def pose(a, b, k):
    """Between two named poses of the viewer's left arm; mirrored for the right by arm()."""
    pa, pb = POSE[a], POSE[b]
    return (pa[0].lerp(pb[0], k), pa[1].lerp(pb[1], k))


def mirror(p):
    return (Vector((-p[0].x, p[0].y, p[0].z)), Vector((-p[1].x, p[1].y, p[1].z)))


def weapon(kind, hand, tip, black, k=0.6):
    """A weapon held in hand and pointing to tip (world points), its head flat towards the camera
    (at k of their size): the shaft from a little below the hand to
    the tip."""
    hand, tip = Vector(hand), Vector(tip)
    up = (tip - hand).normalized()
    face = Vector((0.0, -1.0, 0.0))
    face = (face - up * face.dot(up)).normalized()
    side = up.cross(face).normalized()
    # Local x along side, y along the shaft, z towards the camera.
    basis = Matrix((side, up, face)).transposed().to_4x4()
    at = lambda p: Matrix.Translation(p) @ basis @ Matrix.Scale(k, 4)
    length = (tip - hand).length
    if kind == "sword":
        L = length / k
        o = B.slab([(-0.05, 0), (0.05, 0), (0.035, L - 0.14), (0, L), (-0.035, L - 0.14)], 0.03, material=black)
        o.data.transform(at(hand))
        o = B.slab([(-0.2, -0.03), (0.2, -0.03), (0.2, 0.03), (-0.2, 0.03)], 0.04, material=black)
        o.data.transform(at(hand + up * 0.03))
        return
    B.tube([tuple(hand - up * 0.6), tuple(tip)], 0.022, black, segs=4)
    if kind == "spear":
        o = B.slab([(-0.08, 0), (0.08, 0), (0, 0.45)], 0.03, material=black)
        o.data.transform(at(tip))
    elif kind == "axe":
        o = B.slab([(0.0, -0.1), (0.42, -0.24), (0.46, 0.22), (0.0, 0.1)], 0.04, material=black)
        o.data.transform(at(tip - up * 0.25))
    elif kind == "scythe":
        outer = [(0.0, 0.02), (0.2, 0.07), (0.38, 0.03), (0.5, -0.08), (0.56, -0.26)]
        inner = [(0.48, -0.16), (0.38, -0.06), (0.21, -0.02), (0.0, -0.06)]
        o = B.slab(outer + inner, 0.03, material=black)
        o.data.transform(at(tip))
    elif kind == "halberd":
        o = B.slab([(0, -0.22), (0.42, -0.1), (0.42, 0.24), (0, 0.1)], 0.04, material=black)
        o.data.transform(at(tip - up * 0.35))
        o = B.slab([(-0.06, 0), (0.06, 0), (0, 0.4)], 0.03, material=black)
        o.data.transform(at(tip))


def silhouette():
    """Black that stays black against a bright sky: no gloss to catch its colour."""
    m = bpy.data.materials.get("silhouette")
    if m is None:
        m = bpy.data.materials.new("silhouette")
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = B.lin("060403")
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    return m


def blacken(objs, m):
    for o in objs:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(m)


def mob(t, cam, black):
    """The crowd of both films, black against the sky: the big man from behind in the middle, who
    raises his fist from 2.9 s; a spear, a scythe, a halberd, a sword and an axe shaken high; heads
    along the bottom. Places are the original's (its 240 x 144 picture) at their depth; a weapon is
    given by where its tip shows, swinging about that point."""

    def osc(period, phase):
        return 0.5 + 0.5 * math.sin(TAU * t / period + phase)

    big_raise = smooth((t - 2.9) / 0.9)
    fist = (POSE["down"][0].lerp(Vector((-0.24, -0.04, 1.66)), big_raise), POSE["down"][1].lerp(Vector((-0.18, -0.08, 2.02)), big_raise))
    if big_raise >= 1.0:
        k = osc(1.1, 0.0)
        fist = (Vector((-0.24, -0.04, 1.62 + 0.05 * k)), Vector((-0.17, -0.1, 1.96 + 0.08 * k)))
    lift = lambda period, phase: pose("wield", "raise", 0.4 + 0.6 * osc(period, phase))
    # (head px, py, depth, height, yaw, bulk, left arm, right arm, weapon, which arm, tip px, py)
    members = [
        (110, 75, 1.75, 1.95, 180, 1.32, fist, mirror(pose("down", "low", 0.3 * osc(2.3, 1.0))), None, 0, 0, 0),
        (189, 114, 2.0, 1.85, 200, 1.2, lift(1.9, 2.0), mirror(POSE["low"]), "scythe", 0, 184 - 6 * osc(1.9, 2.0), 76 - 8 * osc(1.9, 2.0)),
        (154, 160, 2.6, 1.85, 185, 1.0, lift(1.6, 0.5), mirror(POSE["down"]), "spear", 0, 148 + 6 * osc(1.6, 0.5), 76 - 10 * osc(1.6, 0.5)),
        (222, 132, 3.0, 1.85, 210, 1.0, mirror(POSE["down"]), mirror(lift(1.4, 3.0)), "halberd", 1, 232 - 10 * osc(1.4, 3.0), 66 - 8 * osc(1.4, 3.0)),
        (172, 138, 3.4, 1.8, 185, 1.0, lift(1.2, 1.4), mirror(POSE["down"]), "sword", 0, 170 + 10 * osc(1.2, 1.4), 84 - 12 * osc(1.2, 1.4)),
        (52, 118, 2.6, 1.85, 165, 1.1, mirror(POSE["down"]), mirror(lift(1.7, 0.2)), "sword", 1, 44 - 14 * osc(1.7, 0.2), 92 - 10 * osc(1.7, 0.2)),
        (16, 114, 2.4, 1.85, 160, 1.1, lift(1.5, 2.6), mirror(POSE["down"]), "axe", 0, 24 + 6 * osc(1.5, 2.6), 70 - 10 * osc(1.5, 2.6)),
        (140, 140, 2.6, 1.8, 180, 1.1, POSE["down"], mirror(POSE["down"]), None, 0, 0, 0),
        (80, 142, 2.4, 1.8, 175, 1.1, POSE["down"], mirror(POSE["down"]), None, 0, 0, 0),
        (236, 140, 2.8, 1.85, 200, 1.0, lift(1.3, 0.8), mirror(POSE["down"]), "spear", 0, 238, 92 - 8 * osc(1.3, 0.8)),
        (124, 128, 6.0, 1.8, 185, 1.0, POSE["down"], mirror(lift(1.8, 4.0)), "axe", 1, 128 + 4 * osc(1.8, 4.0), 100 - 8 * osc(1.8, 4.0)),
    ]
    for px, py, depth, h, yaw, bulk, left, right, kind, which, tx, ty in members:
        head = pic_at(cam, px, py, depth)
        at = head - Vector((0, 0, P.HEAD_Z * h / 1.8))
        arms = (left, right)
        blacken(P.person(tuple(at), yaw, height=h, all_black=True, arms=arms, detail=2 if px == 110 else 1, bulk=bulk), black)
        if kind is None:
            continue
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(h / 1.8, 4) @ \
            Matrix.Diagonal((bulk, 1.0 + (bulk - 1) * 0.6, 1.0, 1.0))
        hw = m @ Vector(arms[which][1])
        weapon(kind, hw, pic_at(cam, tx, ty, depth), black)


def sunset_sky(cam, seed):
    """The red evening of both films: orange low down, dark red above, a band of dark cloud lit from
    below across the middle and right (as the original's)."""
    M.sky("ff9a3a", "2a0806", 1.0, below="ff9a3a", mid="b83410", steep=2.2)
    mat = sk.glow_vc("dusk_cloud", 1.0)
    rnd = random.Random(seed)
    for px, py, wpx in ((110, 38, 70), (170, 44, 60), (225, 38, 50), (150, 58, 55), (40, 50, 40), (95, 22, 50),
                        (200, 58, 45), (240, 30, 40), (60, 30, 40)):
        c = pic_at(cam, px, py, 300.0)
        sk.cloud_vc(c, pic_units(cam, c, wpx) * 0.34, random.Random(rnd.randint(0, 999)), (40, 13, 8),
                    (0.0, -0.5, -1.0), mat, puffs=12, flat=0.18, lit=2.2, spread=0.2)


def escra07():
    """ESCRA07 (a revolt, crew deserting): rebels black against a red evening, a tower on the left
    with a flag and a torch burning at its corner, weapons shaken; the big man in front raises his
    fist. The camera holds still."""
    cam = camera((0.0, -3.0, 1.25), (0.3, 10.0, 2.1), 30)
    black = silhouette()
    sunset_sky(cam, 71)
    E.sun(0, 4, 1.2, "ff9050")
    # The tower: its top at y 33 from x 8 to 95, crenels, the flagpole from its roof.
    base = pic_at(cam, 52, 150, 16.0)
    top = pic_at(cam, 52, 34, 16.0)
    half = pic_units(cam, top, 44)
    B.box((half * 2, half * 1.6, top.z - base.z + 4), at=(top.x, top.y + half, (top.z + base.z - 4) / 2), material=black)
    for k in range(5):
        x = top.x - half + half * 2 * (k + 0.5) / 5
        if k % 2 == 0:
            B.box((half * 0.36, half * 1.6, half * 0.3), at=(x, top.y + half, top.z + half * 0.15), material=black)
    pole_top = pic_at(cam, 54, -6, 16.0)
    B.tube([(top.x + 0.3, top.y + half, top.z), tuple(pole_top)], 0.06, black, segs=4)
    # The torch on the tower's right corner (its glow rims the big man's head and the tower's edge).
    torch = pic_at(cam, 97, 84, 14.0)
    B.tube([tuple(torch - Vector((0.12, 0, 0.9))), tuple(torch)], 0.04, black, segs=4)
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        with dyn:
            mob(t, cam, black)
            M.flames(tuple(torch - Vector((0.05, 0, 0.1))), 8, 0.45, light=0.0)
            flag = wave_cloth(1.4, 0.8, black, t, waves=1.2, depth=0.12)
            flag.data.transform(Matrix.Translation(pole_top - Vector((0, 0, 0.05))) @ Matrix.Rotation(math.radians(15), 4, "Z"))
            E.point_light(pic_at(cam, 97, 80, 1.6), 25 * random.Random(f).uniform(0.85, 1.1), "ff7020", 0.2)
    return animate


def escrb04():
    """ESCRB04 (mutiny): the same mob on deck at sunset under the main mast: its top and shrouds with
    ratlines on the left, a yard slanting across the sky, the captain hanged from its arm, a stay to
    the right. The camera holds still."""
    cam = camera((0.0, -3.0, 1.25), (0.3, 10.0, 2.1), 30)
    black = silhouette()
    sunset_sky(cam, 74)
    E.sun(0, 4, 1.2, "ff9050")
    d = 9.0
    mast_foot, mast_top = pic_at(cam, 80, 150, d), pic_at(cam, 77, -10, d)
    B.tube([tuple(mast_foot), tuple(mast_top)], pic_units(cam, mast_top, 6), black, segs=8)
    top = pic_at(cam, 76, 64, d)
    r = pic_units(cam, top, 22)
    B.cyl(r, 0.25, at=tuple(top), material=black, segs=14)
    B.torus(r, 0.06, at=tuple(top + Vector((0, 0, 0.55))), material=black, segs=20, rsegs=4)
    for k in range(10):
        a = TAU * k / 10
        p = top + Vector((r * math.cos(a), r * math.sin(a), 0))
        B.tube([tuple(p), tuple(p + Vector((0, 0, 0.55)))], 0.03, black, segs=3)
    # The yard across the sky and the topsail yard over it, the stay down to the right.
    yard_a, yard_b = pic_at(cam, -10, 46, d), pic_at(cam, 186, 4, d)
    B.tube([tuple(yard_a), tuple(yard_b)], 0.09, black, segs=6)
    B.tube([tuple(pic_at(cam, -10, 16, d)), tuple(pic_at(cam, 92, -2, d))], 0.06, black, segs=6)
    rope(yard_b, pic_at(cam, 238, 150, d), material=black, r=0.03)
    rope(pic_at(cam, 77, 10, d), pic_at(cam, 236, 96, d), sag=0.2, material=black, r=0.02)
    # Shrouds and ratlines from the rail on the left up to the top.
    ratlines(pic_at(cam, -30, 150, d - 1.5), pic_at(cam, 40, 152, d - 1.5), top + Vector((0, -0.2, 0)), 12, black, shrouds=6)
    hang_top = pic_at(cam, 152, 0, d - 2.0)
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        with dyn:
            mob(t, cam, black)
            # The hanged man turns a little on his rope.
            sway = 6.0 * math.sin(TAU * t / 3.4)
            foot = hang_top - Vector((0, 0, 0.9 + 1.85))
            rope(hang_top, hang_top - Vector((0, 0, 0.9)), material=black, r=0.02)
            blacken(P.person(tuple(foot), 170 + sway * 2, height=1.85, all_black=True, arms=("hang", "hang"), head_tilt=24,
                             detail=1), black)
    return animate


def ship_wheel(at, r, turn, wood, brass):
    """The ship's wheel (build.wheel's rim, spokes and handles) standing up, facing along -y, turned
    by turn radians about its axle."""
    objs = B.wheel()
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(turn, 4, "Z") @ \
        Matrix.Scale(r / 26.6, 4) @ Matrix.Translation((0, 0, -3))
    for o in objs:
        o.data.transform(m)
    return objs


def escra10():
    """ESCRA10 (a pirate destroyed): the empty deck of the beaten pirate, close: masts banded with
    iron, the rail across behind them, a barrel, a boat on the left, shrouds and ratlines against a
    blue sky, a dead man hanging head down in the rigging by his foot, swaying, and the wheel left to
    itself, turning one way and back as the rudder takes it. The camera drifts right along the deck
    towards the wheel, which comes in from the right."""
    M.blue_day(-150, 38, 3.4, clouds=26, seed=101, cloud_y=150, cloud_z=40, spread=(200, 40, 30), size=(6, 13), high=6)
    wood, dark = col("6a4a2c", 0.8), col("3e2c1a", 0.85)
    iron = col("2a2622", 0.5, metal=0.4)
    rope_m = col("3a2e22", 0.9)
    M.plank_floor(-14, 14, -6, 14, 0.0, 1001, "6a5238", 0.5, "5a4430")
    M.rail((-14, 7.0, 0), (14, 7.0, 0), 1.1, material=col("5a4026", 0.75))
    B.box((30, 0.4, 0.5), at=(0, 7.2, 1.15), material=col("4a3420", 0.8))
    # The masts: a thin one far on the left, one nearer, and the big main mast in the middle.
    for x, y, r, h in ((-6.5, 9.0, 0.3, 26), (-3.2, 6.0, 0.36, 26), (0.6, 4.2, 0.62, 26)):
        B.cyl(r, h, at=(x, y, h / 2), material=wood, segs=12, r2=r * 0.85)
        for z in (2.2, 2.5, 2.8, 5.2, 5.5, 9.0, 9.3):
            B.cyl(r * 1.08, 0.1, at=(x, y, z), material=iron, segs=12)
    B.cyl(1.0, 1.2, at=(0.6, 4.2, 0.6), material=dark, segs=12)
    # The yards across the top, ropes looping under them.
    B.tube([(-12, 6.0, 6.0), (12, 6.0, 7.2)], 0.2, wood, segs=8)
    B.tube([(-12, 9.0, 9.0), (10, 9.0, 10.0)], 0.16, wood, segs=8)
    for x in (-6.0, -1.5, 3.5, 7.5):
        rope((x, 6.0, 6.1), (x + 2.4, 6.0, 6.2), sag=0.5, r=0.03, material=rope_m)
    # The shrouds and ratlines going up behind the rail, to the right and the left.
    ratlines((2.5, 7.4, 1.2), (8.0, 7.4, 1.2), (3.0, 4.6, 12.0), 18, rope_m, shrouds=7)
    ratlines((-7.5, 7.4, 1.2), (-3.8, 7.4, 1.2), (-4.0, 6.0, 12.0), 16, rope_m, shrouds=5)
    E.barrel((-1.0, 5.6, 0.55), 0.55, 1.1)
    # The boat in its chocks on the left beyond the rail.
    boat = B.lathe([(0.0, -1.8), (0.45, -1.5), (0.7, -0.6), (0.75, 0.4), (0.55, 1.3), (0.0, 1.8)], material=col("7a5a36", 0.8), segs=10)
    boat.data.transform(Matrix.Translation((-5.5, 8.6, 1.9)) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Diagonal((0.55, 1.0, 1.0, 1)))
    sway_root = Vector((-1.7, 3.4, 4.7))
    wheel_at = Vector((3.2, 1.6, 1.4))
    B.box((0.3, 0.3, 1.2), at=(wheel_at.x, wheel_at.y + 0.3, 0.6), material=dark)
    cam = camera((-1.0, -3.6, 1.8), (0.0, 10.0, 4.2), 28)
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        k = f / (n - 1)
        aim(cam, (-1.0 + 0.9 * k, -3.6 + 0.2 * k, 1.8), (0.0 + 1.6 * k, 10.0, 4.2 - 0.2 * k))
        with dyn:
            # The wheel runs free: a long swing one way and back.
            turn = 2.6 * math.sin(TAU * t / 9.0) + 0.9 * t
            ship_wheel(wheel_at, 1.25, turn, wood, iron)
            # The dead man in the rigging, head down by one foot, swinging.
            sw = math.radians(7.0 * math.sin(TAU * t / 3.2))
            m = Matrix.Translation(sway_root) @ Matrix.Rotation(sw, 4, "Y") @ Matrix.Rotation(math.pi, 4, "Y")
            man = P.person((0, 0, 0), 200, height=1.8, skin="c89060", shirt="e0d8c0", stripes="2a2a2a", breeches="2a2a3a",
                           boots="1e1a18", hair="2a1e14", arms=("raise", "raise"), detail=1)
            P.place_all(man, m)
            rope((sway_root.x, sway_root.y, sway_root.z - 0.05), (sway_root.x - 0.8, sway_root.y + 2.6, 6.2), r=0.025,
                 material=rope_m)
    return animate


# --- ESCRA02 (an attack by natives): the fort breaking ------------------------------------------

def dust(at, seed, t, n=10, size=1.0, rise=2.0, colour="9a9690", spread=(3.0, 1.5)):
    """Dust and smoke rolling out and up: faceted puffs that grow and thin as t (seconds) goes on,
    each starting at its own time and going round every few seconds."""
    rnd = random.Random(seed)
    for k in range(n):
        period = rnd.uniform(3.0, 5.0)
        ph = ((t / period) + rnd.random()) % 1.0
        c = Vector(at) + Vector((rnd.uniform(-1, 1) * spread[0] * (0.4 + ph), rnd.uniform(-1, 1) * spread[1], rise * ph * rnd.uniform(0.6, 1.4)))
        m = bpy.data.materials.get("dust_%s_%d" % (colour, int(ph * 8)))
        if m is None:
            m = bpy.data.materials.new("dust_%s_%d" % (colour, int(ph * 8)))
            m.use_nodes = True
            bsdf = m.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = B.lin(colour)
            bsdf.inputs["Roughness"].default_value = 1.0
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
            bsdf.inputs["Alpha"].default_value = 0.3 * (1.0 - int(ph * 8) / 8.0) ** 1.2
        o = B.ico(size * (0.6 + 1.6 * ph) * rnd.uniform(0.7, 1.2), material=m, subdiv=1, name="dust")
        B.place(o, scale=(rnd.uniform(1.0, 1.5), rnd.uniform(0.8, 1.2), rnd.uniform(0.7, 1.0)), rot=(0, 0, rnd.uniform(0, 90)), at=c)


def cart_wheel(at, r, turn, wood, iron):
    out = [B.torus(r, r * 0.09, at=(0, 0, 0), material=iron, segs=20, rsegs=5)]
    out.append(B.cyl(r * 0.18, r * 0.3, material=wood, segs=8))
    for k in range(10):
        a = TAU * k / 10
        out.append(B.tube([(0, 0, 0), (r * math.cos(a), r * math.sin(a), 0)], r * 0.045, wood, segs=4))
    for o in out:
        o.data.transform(Matrix.Translation(Vector(at)) @ turn)
    return out


def escra02():
    """ESCRA02 (a devastating attack by natives): the colony's fort breaking under a grey sky: stone
    walls and a round tower, a timber hoarding along the wall top tearing loose, beams crashing down,
    rubble heaped, dust and smoke rolling through; a defender in a plumed helmet on the wall, one
    lying by a broken cart wheel. The camera sinks and drifts in through the dust."""
    M.sky("c0c0bc", "7a7c80", 0.85, mid="a4a4a2")
    E.sun(-150, 30, 2.6, "f0e8d8")
    stone = B.mat("fort_stone_g", "8a8680", col2="6a6660", tex="noise", scale=2.2, rough=0.95)
    dark = col("4a4038", 0.95)
    E.grid(200, 120, 4, lambda x, y, r: r.uniform(0, 0.4), col("6a6258", 0.95), at=(0, 50, -0.2), seed=22)
    # The fort: the wall across, the round tower on the left, a tall keep on the right, broken.
    E.wall(-10, 6, 16, 4.8, stone, 23, 1.6, broken=2.6, step=0.8)
    E.wall(-12, 14, 30, 7.0, stone, 31, 1.6, broken=1.2, step=1.0)
    for x in (-10, -2, 9):
        TBH = TB.house(random.Random(x + 40), storeys=2, roof=(110, 60, 44), wall=(150, 140, 120))
        E.mesh_object(TBH, (x, 24.0, 0.0), 0.0, 4.5)
    M.tower((-6.5, 19.0, 0), 2.2, 10.0, stone)
    B.box((5.0, 4.0, 10.0), at=(7.5, 17.0, 5.0), material=stone)
    E.wall(-14, -3.5, 5, 1.8, stone, 24, 1.4, broken=1.4, step=0.7)
    E.wall(5.5, 12, 5, 1.6, stone, 25, 1.4, broken=1.2, step=0.7)
    # The coping stone bent on the right, pale.
    B.slab([(0, 0), (0.5, 0), (1.6, 2.4), (0.6, 4.6), (0.1, 4.6), (1.0, 2.4)], 0.5, material=col("c8c4bc", 0.8), rot=(90, 0, 0),
           at=(5.2, 6.0, 0.6))
    E.rubble((0, 10, 0), (8, 4), 60, 26, [stone, dark], (0.25, 1.0))
    for c, k in (((-3.0, 8.0, 0.0), 27), ((4.0, 9.0, 0.0), 28)):
        rnd = random.Random(k)
        for j in range(70):
            r = rnd.uniform(0, 1.6)
            a = rnd.uniform(0, TAU)
            B.box((0.25, 0.25, 0.2), at=(c[0] + r * math.cos(a), c[1] + r * math.sin(a) * 0.6, (1.6 - r) * 0.9),
                  material=rnd.choice([stone, dark]), rot=(rnd.uniform(0, 40), rnd.uniform(0, 40), rnd.uniform(0, 90)))
    wood = col("6a4a2c", 0.85)
    # The hoarding along the wall top, its beams on the right; the ones on the left come down.
    for k in range(8):
        x = -2 + k * 1.4
        B.tube([(x, 15.0, 6.5), (x + 0.4, 14.0, 9.0)], 0.12, wood, segs=4)
    B.box((12, 0.2, 0.2), at=(4, 14.2, 8.8), material=wood)
    falling = []
    rnd = random.Random(29)
    for k in range(6):
        base = Vector((-5.0 + k * 1.2, 14.6 - rnd.uniform(0, 1.5), 5.5 + rnd.uniform(0, 1.5)))
        o = B.box((0.35, 0.35, rnd.uniform(3.0, 5.0)), material=wood if k % 2 else col("3a2a1a", 0.85))
        o.data.transform(Matrix.Translation((0, 0, o.dimensions.z / 2 if o.dimensions.z else 2.0)))
        o.location = base
        falling.append((o, rnd.uniform(-1.5, 2.5), rnd.uniform(50, 85) * (1 if k % 2 else -1), rnd.uniform(-25, 25)))
    iron = col("2a2a2c", 0.5, metal=0.4)
    cart_wheel((1.5, 7.2, 0.8), 0.8, Matrix.Rotation(math.radians(80), 4, "X") @ Matrix.Rotation(0.3, 4, "Y"), wood, iron)
    P.person((0, 0, 0), 0, height=1.8, skin="c89070", coat="2a3a6a", breeches="2a2a3a", boots="1e1a18", hair="2a1e14",
             arms=("out", "raise"), detail=1)
    man = [o for o in bpy.data.objects if o.name.startswith(("thigh", "shin", "foot", "boot", "hips", "torso", "neck", "head", "jaw",
                                                              "nose", "eye", "ear", "upper_arm", "forearm", "hand", "joint", "skirt",
                                                              "front", "mouth", "brow", "hair"))]
    for o in man:
        o.data.transform(Matrix.Translation((-0.3, 7.8, 0.25)) @ Matrix.Rotation(math.radians(-85), 4, "X") @ Matrix.Rotation(0.6, 4, "Z"))
    P.person((6.4, 15.2, 10.0), 200, height=1.85, skin="c89070", coat="3a3a3e", breeches="2a2a2e", boots="1e1a18", hat="cap",
             hat_colour="6a6a70", arms=("raise", "down"), detail=1)
    B.cyl(0.08, 0.5, at=(6.4, 15.2, 12.05), material=col("c82018", 0.7), segs=5, r2=0.01)
    cam = camera((0.5, -2.0, 4.6), (0.3, 18.0, 2.6), 30)
    dyn = Dyn()
    base_z = [o.location.z for o, _, _, _ in falling]

    def animate(f, n):
        t = f / 10.0
        k = f / (n - 1)
        aim(cam, (0.5 - 0.8 * k, -2.0 + 1.2 * k, 4.6 - 0.6 * k), (0.3 - 1.0 * k, 18.0, 2.6 - 1.2 * k))
        for (o, start, swing, twist), z0 in zip(falling, base_z):
            u = smooth((t - start) / 2.2)
            o.rotation_euler = (math.radians(swing * (0.25 + 0.75 * u)), math.radians(twist * u), 0.0)
            o.location.z = max(0.4, z0 - 5.0 * u * u)
        with dyn:
            dust((-1.0, 9.0, 0.5), 201, t, n=11, size=1.2, rise=5.0, spread=(6.0, 3.0))
            dust((1.0, 14.0, 4.0), 204, t, n=8, size=1.4, rise=5.0, colour="b0aca4", spread=(6.0, 1.5))
            dust((2.5, 8.0, 0.2), 202, t, n=6, size=0.8, rise=3.0, colour="7a7670", spread=(4.0, 2.0))
            dust((-4.0, 13.0, 5.5), 203, t, n=6, size=1.0, rise=4.0, colour="aaa6a0", spread=(4.0, 1.5))
    return animate


def smoke_rising(at, seed, t, n=10, size=1.2, rise=12.0, drift=(4.0, 3.0), colour="3a3634", alpha=0.55):
    """A column of smoke going up and leaning with the wind (missions_render.plume's lumps), each
    lump rising and growing over its own period, so the column moves."""
    rnd = random.Random(seed)
    for k in range(n):
        period = rnd.uniform(4.0, 6.0)
        ph = ((t / period) + k / n) % 1.0
        c = Vector(at) + Vector((drift[0] * ph ** 1.3, drift[1] * ph ** 1.3, rise * ph)) + \
            Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.4, 0.4), 0)) * size
        step = int(ph * 6)
        name = "smoke_%s_%d_%d" % (colour, int(alpha * 100), step)
        m = bpy.data.materials.get(name)
        if m is None:
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            bsdf = m.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = B.lin(E.B_shade(colour, 1.0 + 0.25 * step / 6))
            bsdf.inputs["Roughness"].default_value = 1.0
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
            bsdf.inputs["Alpha"].default_value = alpha * (1.0 - step / 6.0)
        o = B.ico(size * (0.6 + 2.0 * ph) * rnd.uniform(0.7, 1.1), material=m, subdiv=1, name="smoke")
        B.place(o, scale=(rnd.uniform(1.0, 1.4), rnd.uniform(0.8, 1.2), rnd.uniform(0.7, 1.0)), rot=(0, 0, rnd.uniform(0, 90)), at=c)


# The film's frames and its scene.
FILMS = {"escra07": (61, escra07), "escrb04": (61, escrb04), "escra02": (61, escra02), "escra10": (121, escra10)}


def setup(width, height, samples):
    sc = sk.setup_render(width, height, samples)
    sc.render.use_persistent_data = True
    sc.cycles.use_denoising = True
    sc.view_settings.exposure = 0.0
    return sc
