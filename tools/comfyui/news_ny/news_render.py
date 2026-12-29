"""The first news films of Grafikk: ny, until 2026-12-29; news_films.py makes them now. This one stays for its kit, that
events_sent.py, missions_sent.py and papers_sent.py lay their scenes out with (pic_at, pic_ground).

The large board's 240 x 144 films ESCRA and ESCRB (NewsBox) as low-poly scenes after each original's subject, composition, light and motion, rendered frame by frame
in Blender. The telescope films ESCRC01..07 are not rendered here: telescope.py pans them over the
town views' renders, as the originals pan over MBACK. Nor is ESCRA04, which fires.py makes out of a painting;
fires.py also makes the fires that stand in ESCRA05 and ESCRA07 (its sprites, to be there first).

    Blender -b -P tools/comfyui/news_ny/news_render.py -- OUT_DIR [films=escra07,...] [frames=0,40]
        [every=N] [samples=16] [scale=3]

writes OUT_DIR/<film>/NNN.png at scale times the original's 240 x 144 (720 x 432 by default; every=N
renders every Nth frame only, for a quick look). news_pack.py packs them. Every film has its
original's frame count (the originals' ring frames are real frames here: ny's news films have none,
FilmStrip.NY_RING_FILMS) and is played once, holding its last frame.

The scenes are built with the overhaul's kits so they sit with the rest of ny: the battle box's
(tools/comfyui/battle/boards/events_render.py: sky, sun, clouds, sea, walls, rubble, barrels,
crates, smoke), the mission letter's (tools/comfyui/missions_ny/: people built in code,
rails, scaffolds, the sunset's streaks), the ship films' (tools/comfyui/films_ny/: the
ship page's five ships, the faceted sea and clouds that carry their own light), the town's
buildings (tools/blender/town_buildings.py) and the object icons' Tripo treasure. The films are
listed in FILMS with what each shows.
"""
import math
import os
import random
import sys
import time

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
import build_battle as BB  # noqa: E402
import town_buildings as TB  # noqa: E402
import people as P  # noqa: E402
import missions_render as M  # noqa: E402
import scene_kit as sk  # noqa: E402
import ships as S  # noqa: E402

PW, PH = 240.0, 144.0       # the original's picture, the unit every place below is given in
TAU = math.tau
col = E.col
BLACK = "080504"


# --- The kit ------------------------------------------------------------------------------------

def opts_from(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return Vector(a).lerp(Vector(b), k)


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


def objects_made(fn, *args, **kw):
    """Runs fn and returns the objects it made (for moving a built thing as one)."""
    before = set(bpy.data.objects.keys())
    fn(*args, **kw)
    return [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]


def bake(objs, m):
    """Moves built objects (their mesh data) by the matrix m."""
    for o in objs:
        if o.type == "MESH":
            o.data.transform(m)
        else:
            o.matrix_world = m @ o.matrix_world


def group(objs, name="group"):
    """Parents objects to an empty at the origin, so they move together per frame."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        o.parent = root
    return root


def glow_mat(name, hexcol, strength):
    return col(hexcol, 0.5, strength)


class Fire:
    """A painted fire that licks and tears (fires.py's sprites): a board standing at `at` that turns to the camera and has the
    fire's next picture every frame, burning `tall` high, with sparks going up from it. Only the camera sees the board; the
    light it throws, `light` strong, flickers."""

    WIDE, FLAME = 480 / 512, 0.72 * 512      # fires.py's W by H, and how much of H burns

    def __init__(self, at, name, tall, seed, light=0.0, sparks=0):
        self.at, self.name, self.tall, self.seed, self.light, self.sparks = Vector(at), name, tall, seed, light, sparks
        high = tall / self.FLAME * 512
        half = high * self.WIDE / 2
        if seed % 2:
            half = -half        # every other one mirrored
        foot = -8 / 512 * high
        me = bpy.data.meshes.new("fire")
        me.from_pydata([(-half, 0, foot), (half, 0, foot), (half, 0, foot + high), (-half, 0, foot + high)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="uv")
        for k, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
            uv.data[k].uv = c
        self.board = bpy.data.objects.new("fire", me)
        bpy.context.scene.collection.objects.link(self.board)
        self.board.location = self.at
        for seen in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
            setattr(self.board, seen, False)
        m = bpy.data.materials.new("fire")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        self.picture = nt.nodes.new("ShaderNodeTexImage")
        self.picture.extension = "CLIP"
        glow, clear = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
        mix, end = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(self.picture.outputs["Color"], glow.inputs["Color"])
        nt.links.new(self.picture.outputs["Alpha"], mix.inputs["Fac"])
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(glow.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], end.inputs["Surface"])
        me.materials.append(m)
        self.ember = col("ff9a30", 0.5, 2.5)

    def burn(self, frame, cam):
        """Its next picture, its light and its sparks (called inside `with dyn:`)."""
        img = bpy.data.images.load(os.path.join(HERE, "out", "fires", self.name, "%03d.png" % ((frame + 37 * self.seed) % 139)))
        old, self.picture.image = self.picture.image, img
        if old is not None:
            bpy.data.images.remove(old)
        way = Vector(cam.location) - self.at
        self.board.rotation_euler = (0, 0, math.atan2(way.x, -way.y))
        fl = random.Random(self.seed * 1000 + frame)
        if self.light:
            E.point_light(self.at + Vector((0, 0, 0.45 * self.tall)), self.light * fl.uniform(0.85, 1.12), "ff7c22", 0.3 * self.tall)
        rnd = random.Random(self.seed)
        for _ in range(self.sparks):
            life, start, side, wind = rnd.uniform(1.0, 2.2), rnd.uniform(0, 9), rnd.uniform(-0.2, 0.2), rnd.uniform(0.0, 0.3)
            age = ((frame / 10.0 + start) % life) / life
            size = 0.009 * self.tall * rnd.uniform(0.6, 1.2) * min(1.0, 4 * (1 - age))
            B.ico(size, at=self.at + self.tall * Vector((side + wind * age, 0, 0.5 + 1.1 * age)), material=self.ember, subdiv=1)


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
    fire = Fire(torch - Vector((0.05, 0, 0.35)), "bonfire", 2.5, 8, sparks=5)

    def animate(f, n):
        t = f / 10.0
        with dyn:
            mob(t, cam, black)
            fire.burn(f, cam)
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


# --- The new ship at the quay: ESCRA06A..E (brig, corvette, frigate, fluyt, galleon) --------------

# The new ship by film: its hull, and where its middle and waterline show in the first frame and how
# long it is there (the original's picture).
NEW_SHIP = {"escra06a": ("brig", 154, 97, 72), "escra06b": ("corvette", 160, 110, 100), "escra06c": ("frigate", 172, 96, 104),
            "escra06d": ("fluyt", 172, 97, 96), "escra06e": ("galleon", 186, 100, 128)}


def harbour_town(seed, y0=120.0, x_span=(-200.0, 220.0), rise=0.16, rows=9, scale=4.6):
    """The town across the harbour (missions_render.scene_5's way): a low hill from the far shore,
    the town views' houses in rows up it, a hall and towers among them, all paled by the haze."""
    rnd = random.Random(seed)
    E.grid(420, 160, 6, lambda x, y, r: 0.4 + max(0.0, (y + 70) * rise) + r.uniform(0, 0.8), col("b0a070", 0.9),
           at=(10, y0 + 70, -1.4), seed=seed)
    B.box((420, 4, 1.4), at=(10, y0 - 2, -0.9), material=col("a8987a", 0.9))
    blocks = [TB.town_house(rnd) for _ in range(10)] + [TB.house(rnd, storeys=rnd.choice((2, 3))) for _ in range(18)] + \
        [TB.hall(rnd) for _ in range(2)]
    for row in range(rows):
        y = y0 + 4 + row * 7.0
        x = x_span[0] + rnd.uniform(0, 5)
        ground = -0.6 + max(0.0, (y - y0 + 2) * rise)
        while x < x_span[1]:
            if rnd.random() < 0.88:
                E.mesh_object(blocks[rnd.randrange(len(blocks))], (x, y + rnd.uniform(-1.5, 1.5), ground),
                              rnd.choice((0, math.pi / 2)) + rnd.uniform(-0.15, 0.15), scale)
            x += rnd.uniform(5.2, 7.2)
    for x, y in ((-60, y0 + 20), (40, y0 + 34), (110, y0 + 14)):
        E.mesh_object(TB.tower(rnd), (x, y, -0.6 + (y - y0) * rise), 0.0, scale * 1.8)
    E.mesh_object(TB.church(rnd), (-10, y0 + 26, -0.6 + 26 * rise), 0.3, scale * 1.5)


def quay_men(t, spots):
    """The quay's workers: bare backs and green breeches as the original's, one in a yellow shirt,
    standing, walking (moving along their path with a little bob) or bent to a load."""
    for k, (a, b, yaw, shirt, arms) in enumerate(spots):
        u = (t / 7.6) % 1.0 if a != b else 0.0
        at = Vector(a).lerp(Vector(b), u)
        bob = 0.03 * abs(math.sin(TAU * t * 0.9 + k)) if a != b else 0.0
        swing = 0.12 * math.sin(TAU * t * 0.9 + k) if a != b else 0.04 * math.sin(TAU * t / 2.5 + k)
        if arms == "walk":
            arm = ((Vector((-0.26, swing, 1.13)), Vector((-0.27, swing * 2.2 - 0.02, 0.86))),
                   (Vector((0.26, -swing, 1.13)), Vector((0.27, -swing * 2.2 - 0.02, 0.86))))
        else:
            arm = arms
        P.person(tuple(at + Vector((0, 0, bob))), yaw, height=1.8, skin="c08858", shirt=shirt or "c08858", breeches="5a8a2a",
                 boots="3a2a1e", hair="2a1e14", arms=arm, detail=1)


def place_by_picture(obj, cam, px, py, z, length_px, length, heading):
    """Stands a ship (S.place) so its middle shows at (px, py) on the water z, scaled so its length
    spans about length_px of the picture's width at that depth (broadside), length its own."""
    at = pic_ground(cam, px, py, z)
    k = pic_units(cam, at, length_px) / length
    obj.scale = (k, k, k)
    return S.place(obj, at=(at.x, at.y, z), heading=heading), at, k


def person_at(cam, px, py, depth, h=1.8, **kw):
    """A figure whose head shows at (px, py), depth units ahead."""
    head = pic_at(cam, px, py, depth)
    return head - Vector((0, 0, P.HEAD_Z * h / 1.8))


def stern_at(obj, point, heading, k):
    """Stands a ship (S.place, scaled k) so its stern's middle is at point."""
    h = math.radians(heading)
    obj.scale = (k, k, k)
    half = S.LENGTH / 2.0 * k
    at = Vector(point) + Vector((math.cos(h), math.sin(h), 0.0)) * half
    return S.place(obj, at=(at.x, at.y, point[2]), heading=heading)


def new_ship(kind, canvas=(222, 212, 190)):
    """The ship page's own ship (films_ny/ships.py) under sail, seen from its port side, its sails turned
    as the original's: the corvette's to us, the others' nearly edge on."""
    rnd = random.Random(64)
    if kind == "brig":
        return S.brig(rnd, -34.0, canvas)
    if kind == "corvette":
        return S.corvette(rnd, canvas, -58.0)
    if kind == "frigate":
        return S.frigate(rnd, canvas, -34.0)[0]
    hull = S.stern_hull(kind, 0.75 if kind == "fluyt" else 0.5)
    if kind == "fluyt":
        S.fluyt_rig(hull, rnd, canvas, -34.0)
    else:
        S.galleon_rig(hull, rnd, canvas, brace=-40.0)
    return hull


def escra06(film):
    """ESCRA06A..E (a new ship completed): the new ship lying beyond a pier off the quay by day, the
    town on its hill across the harbour, a big ship's stern gallery and rigging on the left, barrels
    lying in a stack on the right, men at work. The camera stands on the quay and slowly zooms in
    towards the right of the picture, as the original's: the stern on the left goes out of the
    picture and the new ship grows to fill the middle. ESCRA06B (the corvette) is seen from low under
    a sky of cumulus, the ship close and tall above the quay, as its original."""
    kind, sx, sy, slen = NEW_SHIP[film]
    low = film == "escra06b"
    if low:
        M.blue_day(-150, 40, 3.6, clouds=30, seed=62, cloud_y=120, cloud_z=40, spread=(160, 30, 30), size=(5, 11), high=10,
                   horizon="d0e0f4", zenith="1a46b0")
    else:
        M.sky("98b4e0", "16348a", 0.8, mid="2e58b0", steep=6.0)
        E.sun(-140, 38, 3.4)
        M.streaks(26, 61, colour="dce4f2", y=240.0)
    E.sea("1e4e7a", rough=0.2, amp=0.16, size=(500, 300), at=(0, 140, -1.0), seed=6)
    pitch = 1.7 if not low else 8.0
    cz = 3.2 if not low else 1.1
    look0 = Vector((0, 100, cz + 100 * math.tan(math.radians(pitch))))
    cam = camera((0, 0, cz), look0, 30)
    bpy.context.view_layer.update()
    if not low:
        harbour_town(66, y0=165.0, rise=0.4, rows=12, scale=3.8)
        for d, a in ((120, 0.14), (175, 0.2)):
            E.fog(d, a, "c4d0e4", 0, 600, 44)
    # The quay under the camera, its edge at y 15 on the left; the rail along it.
    edge = 15.0
    M.plank_floor(-30, 40, -8, edge, 0.0, 601, "5a5048", 0.55, "4a4038")
    B.box((70, edge + 8, 1.2), at=(5, (edge - 8) / 2, -0.62), material=col("3e3934", 0.9))
    M.rail((-9.0, edge - 0.2, 0), (0.5, edge - 0.2, 0), 1.0, material=col("5a6a8a", 0.7))
    # The pier out from the quay towards the ship, crates and barrels on it.
    pier = col("4a3e30", 0.85)
    B.box((3.4, 10, 0.3), at=(3.2, edge + 5.0, -0.15), material=pier)
    for y in range(int(edge) + 1, int(edge) + 11, 3):
        for x in (1.6, 4.8):
            B.cyl(0.14, 2.2, at=(x, y, -0.9), material=B.M("wood_dark"), segs=6)
    for at, sz, tn in (((2.2, edge + 2.0, 0.0), 0.8, 10), ((3.8, edge + 3.0, 0.0), 0.9, -6), ((2.4, edge + 4.2, 0.0), 0.7, 20),
                       ((2.5, edge + 2.2, 0.8), 0.6, 5), ((-0.8, edge - 1.4, 0.0), 0.7, 15), ((-1.8, edge - 0.8, 0.0), 0.8, -10)):
        E.crate(at, sz, math.radians(tn))
    for at in ((4.0, edge + 6.2, 0.5), (2.4, edge + 7.0, 0.5)):
        E.barrel(at, 0.42, 1.0)
    # The barrels on the right, lying in a stack along y, and one standing before it.
    stack = pic_ground(cam, 226, 150, 0.0) if not low else pic_ground(cam, 226, 132, 0.0)
    for level, n in enumerate((5, 4)):
        for i in range(n):
            M.barrel_lying((stack.x + level * 0.1, stack.y + i * 0.9 + level * 0.45, 0.44 + level * 0.76), 0.45, 1.1, 4)
    near = pic_ground(cam, 196, 158, 0.0) if not low else pic_ground(cam, 192, 142, 0.0)
    E.barrel((near.x, near.y, 0.55), 0.45, 1.1)
    # The big ship moored on the left: its stern gallery towards us, its mizzen and shrouds above.
    left = S.stern_hull("galleon", 0.6)
    S.galleon_rig(left, random.Random(63), canvas=(214, 204, 180), furled=True)
    stern = pic_at(cam, 8, 104 if not low else 110, 8.0 if not low else 6.5)
    stern_at(left, (stern.x, stern.y, -1.6), 98.0, 2.0)
    # The new ship beyond the pier, broadside, its bow to the left.
    ship = new_ship(kind)
    rock, _, k = place_by_picture(ship, cam, sx, sy, -1.0, slen, 10.0, 186.0 if not low else 178.0)
    if low:
        ship.scale = (k * 1.2,) * 3
    dyn = Dyn()
    if not low:
        feet = [((88, 144), (70, 144), 70, None, "walk"), ((106, 138), (90, 139), 64, None, "walk"),
                ((176, 134), None, 200, "d8c030", (P.POSES["down"], P.POSES["hip"])),
                ((140, 104), None, 120, None, (P.POSES["front"], P.POSES["front"])),
                ((126, 103), None, 250, None, (P.POSES["front"], P.POSES["front"])),
                ((112, 112), None, 150, None, (P.POSES["shoulder"], P.POSES["down"]))]
    else:
        feet = [((78, 140), (64, 140), 70, None, "walk"), ((94, 136), (82, 137), 64, None, "walk"),
                ((170, 136), None, 200, "d8c030", (P.POSES["down"], P.POSES["hip"])),
                ((140, 118), None, 120, None, (P.POSES["front"], P.POSES["front"]))]
    men = []
    for a, b, yaw, shirt, arms in feet:
        pa = pic_ground(cam, a[0], a[1], 0.0)
        pb = pic_ground(cam, b[0], b[1], 0.0) if b else pa
        men.append((pa, pb, yaw, shirt, arms))
    # The zoom: about this point of the first frame's picture, to this many times.
    centre, zoom = ((176, 80), 1.45) if not low else ((186, 80), 1.2)
    _, d0 = pic_ray(cam, 120, 72)
    _, d1 = pic_ray(cam, *centre)
    origin = Vector(cam.location)

    def animate(f, n):
        t = f / 10.0
        k = 0.5 * smooth(f / (n - 1)) + 0.5 * f / (n - 1)
        aim(cam, origin, origin + d0.lerp(d1, k) * 50.0)
        cam.data.lens = 30.0 * zoom ** k
        rock(roll=0.8 * math.sin(TAU * t / 5.0), pitch=0.3 * math.sin(TAU * t / 6.0 + 1.0), heave=0.04 * math.sin(TAU * t / 5.0))
        with dyn:
            quay_men(t, men)
    return animate


# --- ESCRA08 (a pirate captain hired), ESCRA09 (a pirate fight), ESCRA10 (a pirate destroyed) -----

FLAG_TEX = os.path.join(ROOT, "tools/comfyui/films_ny/out/flags/tex/sanim5.png")


def pirate_flag(w, h):
    """The round screen's pirate flag (films_ny/round_flags.py's cloth and the flags agent's design,
    films_ny/flag_textures.py, SANIM5): returns the cloth and a function that waves it at t seconds
    with its hoist at a point, flying along +x."""
    sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/films_ny"))
    import round_flags as RF
    if not os.path.exists(FLAG_TEX):
        raise SystemExit("run tools/comfyui/films_ny/flag_textures.py first (%s)" % FLAG_TEX)
    cloth, nu, nv = RF.flag_mesh()
    cloth.data.materials.append(RF.flag_material(FLAG_TEX))

    def wave(t, hoist, turn=0.0, period=1.1):
        me = cloth.data
        c, sn = math.cos(turn), math.sin(turn)
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                grow = u ** 0.9
                ph = TAU * (1.6 * u - t / period) + 0.7 * v
                depth = grow * h * (0.11 * math.sin(ph) + 0.035 * math.sin(2.0 * ph + 1.7 * v - TAU * t / period))
                x = u * w - grow * w * 0.03 * (1.0 - math.cos(ph))
                z = -v * h - grow * h * (0.06 * v + 0.03 * math.sin(ph + 1.1))
                me.vertices[j * (nu + 1) + i].co = Vector(hoist) + Vector((x * c - depth * sn, x * sn + depth * c, z))
        me.update()
    return cloth, wave


def wood_mat(name, hexcol, rough=0.8):
    return col(hexcol, rough)


def fighting_top(at, r, wood, dark, posts=12):
    """A round top: a platform on the mast with a ring of turned posts under a rail."""
    at = Vector(at)
    B.cyl(r, 0.18, at=tuple(at), material=dark, segs=16)
    B.cyl(r * 0.7, 0.5, at=tuple(at - Vector((0, 0, 0.3))), material=dark, segs=12, r2=r * 0.95)
    B.torus(r, 0.05, at=tuple(at + Vector((0, 0, 0.75))), material=wood, segs=24, rsegs=4)
    for k in range(posts):
        a = TAU * k / posts
        p = at + Vector((r * math.cos(a), r * math.sin(a), 0.0))
        B.lathe([(0.05, 0.0), (0.05, 0.1), (0.03, 0.3), (0.045, 0.55), (0.03, 0.75), (0.0, 0.75)], material=wood, segs=5,
                at=tuple(p + Vector((0, 0, 0.09))), name="post")


def streak_sky(seed, n, colour, xs, ys, zs):
    """Long thin streaks of high cloud, a little lighter than the sky round them."""
    rnd = random.Random(seed)
    m = col(colour, 1.0, 0.25)
    for k in range(n):
        c = Vector((rnd.uniform(*xs), rnd.uniform(*ys), rnd.uniform(*zs)))
        o = B.ico(rnd.uniform(5, 9), material=m, subdiv=1, name="streak")
        B.place(o, scale=(rnd.uniform(5.0, 9.0), 1.0, rnd.uniform(0.06, 0.12)), rot=(0, rnd.uniform(-8, 8), rnd.uniform(-25, 10)), at=c)


def escra08():
    """ESCRA08 (a pirate captain hired): the pirate flag flying at the masthead against a blue sky
    streaked with cloud, the round top below it with the lookout in it, stays running off to the
    right, a fore-and-aft sail rising from the lower left. The camera, low on deck looking up the
    mast, rises slowly up it while the ship rolls, so the top sinks down the picture and the flag
    stays near the top."""
    M.sky("a4bce8", "3a5cb8", 0.8, mid="5a7ccc", steep=1.4)
    E.sun(-120, 40, 3.4)
    streak_sky(81, 34, "b8c8ec", (-160, 160), (30, 200), (50, 170))
    wood, dark = col("6a4a2a", 0.8), col("3a2a1a", 0.85)
    rope_m = col("2a2218", 0.9)
    mast = []
    mast += objects_made(B.cyl, 0.32, 20.0, at=(0, 0, 9.0), material=wood, segs=10, r2=0.26)
    mast += objects_made(B.cyl, 0.2, 9.5, at=(0, 0, 22.8), material=wood, segs=8, r2=0.12)
    top_z = 18.8
    mast += objects_made(fighting_top, (0, 0, top_z), 1.5, wood, dark)
    mast += objects_made(B.ico, 0.22, at=(0, 0, 27.7), material=dark, subdiv=1)
    # The topgallant yard slanting across the topmast, a gaff and its sail below the top.
    mast += objects_made(B.tube, [(-2.2, 0.4, 23.0), (1.4, -0.3, 25.6)], 0.08, wood, 5)
    mast += objects_made(B.tube, [(0.0, 0.0, 15.5), (-5.0, -1.5, 17.5)], 0.1, wood, 5)
    sail = col("a08a68", 0.9)
    mast += objects_made(B.slab, [(0, 0), (5.2, 1.8), (5.6, -14.0), (0.0, -14.0)], 0.05, material=sail, rot=(90, 0, 180),
                         at=(0, -0.2, 15.4))
    # The stays: from the masthead off to the right and down to the left; shrouds to the top's rim.
    for a, b in (((0, 0, 27.4), (26, -8, 2)), ((0, 0, 24.5), (24, 2, 0)), ((0, 0, 27.4), (-22, -6, 2)),
                 ((0, 0, top_z - 0.3), (14, -4, 0))):
        mast += objects_made(rope, a, b, sag=0.15, r=0.04, material=rope_m)
    for k in range(6):
        a = TAU * (k + 0.5) / 6
        mast += objects_made(rope, (1.4 * math.cos(a), 1.4 * math.sin(a), top_z), (0, 0, 24.0), r=0.03, material=rope_m)
    lookout = P.person((0.6, -0.5, top_z + 0.1), 200, height=1.8, skin="c89060", shirt="d8b830", breeches="5a4a3a", boots="2a1e14",
                       hat="cap", hat_colour="8a2a1a", arms=("out", "shoulder"), detail=1)
    mast += lookout
    rig = group(mast, "rig")
    cloth, wave = pirate_flag(4.8, 3.2)
    cloth.parent = rig
    cam = camera((-2.2, -8.5, 10.5), (0.9, 0.0, 23.6), 30)

    def animate(f, n):
        t = f / 10.0
        k = f / (n - 1)
        rig.rotation_euler = (math.radians(1.8 * math.sin(TAU * t / 7.0)), math.radians(3.5 * math.sin(TAU * t / 9.0 + 0.6) - 1.5), 0)
        wave(t, (0.2, 0.0, 27.6), turn=math.radians(-18))
        aim(cam, (-2.2 + 0.6 * k, -8.5, 10.5 + 4.5 * k), (0.9, 0.0, 23.6 + 1.2 * k))
    return animate


def escra09():
    """ESCRA09 (a pirate fight): from our deck, a gun on its carriage in front and shrouds going up
    on the left, two ships under full sail come on bow first out of a dark sea, the pirate's black
    sails close on the right. The camera runs forward over the bow out to sea: the deck drops away,
    the pirate slides out to the right, and the two ships grow until they pass on either side."""
    M.sky("a8c0e8", "3a5cb8", 0.8, mid="5a7ccc", steep=1.6)
    E.sun(170, 30, 3.8)
    streak_sky(91, 40, "c0d0f0", (-200, 200), (60, 260), (30, 140))
    E.sea("08101c", rough=0.35, amp=0.22, size=(600, 600), at=(0, 220, -2.0), seed=9)
    # Our deck and bow under the camera, the gun on the left, a crate, shrouds going up.
    deck = col("6a5238", 0.85)
    B.box((7, 9, 0.3), at=(0, -3.0, -0.15), material=deck)
    B.box((0.3, 9, 0.9), at=(-3.4, -3.0, 0.45), material=col("4a3420", 0.85))
    B.box((0.3, 9, 0.9), at=(3.4, -3.0, 0.45), material=col("4a3420", 0.85))
    B.box((7, 4, 2.2), at=(0, -4.0, -1.3), material=col("3a2a1a", 0.85))
    M.cannon((-1.5, 0.6, 0.0), -28, length=2.2)
    E.crate((0.4, 1.6, 0.0), 0.7, math.radians(12))
    rope_m = col("3a2e22", 0.9)
    ratlines((-3.3, -2.0, 0.9), (-3.3, 1.2, 0.9), (-6.0, -1.0, 14.0), 10, rope_m, shrouds=4)
    B.tube([(-2.0, 1.0, 0.6), (4.0, 22.0, 9.0)], 0.03, rope_m, segs=4)
    # The two ships coming on, bow first, and the pirate close on the right with black sails.
    a, b = S.brig(random.Random(92), 12.0, (216, 206, 186)), S.brig(random.Random(93), -16.0, (210, 200, 180))
    p = S.stern_hull("galleon", 0.5, val=0.55, sat=0.6)
    S.galleon_rig(p, random.Random(94), canvas=(48, 44, 42), brace=-24.0)
    a.scale = b.scale = (1.5, 1.5, 1.5)
    p.scale = (1.4, 1.4, 1.4)
    ya, yb = 38.0, 40.0
    rock_a = S.place(a, at=(-8.0, ya, -2.2), heading=-87.0)
    rock_b = S.place(b, at=(4.5, yb, -2.2), heading=-93.0)
    rock_p = S.place(p, at=(11.0, 12.0, -2.2), heading=-78.0)
    cam = camera((0.0, -2.0, 0.9), (0.0, 60.0, 0.9), 32)

    def animate(f, n):
        t = f / 14.085
        k = f / (n - 1)
        # Forward 22 units over the film, rising a little over the bow; the ships come on 12 more.
        yaw = math.radians(5.5 * (1.0 - k))
        at = Vector((0.0, -2.0 + 22.0 * k, 0.9 + 1.2 * smooth(k * 3)))
        ahead = Vector((math.sin(yaw), math.cos(yaw), math.tan(math.radians(10.0))))
        aim(cam, at, at + ahead * 50.0, roll=1.2 * math.sin(TAU * t / 6.0))
        rock_a(roll=2.0 * math.sin(TAU * t / 5.5), pitch=1.4 * math.sin(TAU * t / 4.6), heave=0.0)
        a.location.y = ya - 12.0 * k
        rock_b(roll=2.0 * math.sin(TAU * t / 5.0 + 1.0), pitch=1.4 * math.sin(TAU * t / 4.2 + 2.0), heave=0.0)
        b.location.y = yb - 12.0 * k
        rock_p(roll=2.5 * math.sin(TAU * t / 6.0 + 2.0), pitch=1.0 * math.sin(TAU * t / 5.0), heave=0.0)
        p.location.y = 12.0 + 13.0 * k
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

# --- ESCRA01 (shipbuilding advances): the yard ---------------------------------------------------

def hull_frame(at, heading, length, beam, depth, wood, n=15):
    """A ship's frame on the stocks: the keel, the ribs (U-shaped timbers, narrower towards the
    ends), the stem and stern posts curving up, and a few ribbands along them."""
    at = Vector(at)
    h = math.radians(heading)
    fwd = Vector((math.cos(h), math.sin(h), 0.0))
    side = Vector((-fwd.y, fwd.x, 0.0))
    B.tube([tuple(at - fwd * length / 2), tuple(at + fwd * length / 2)], 0.2, wood, segs=6)
    ribs = []
    for i in range(n):
        u = -0.5 + i / (n - 1)
        w = beam / 2 * (1.0 - (abs(u) * 2) ** 2.2 * 0.75)
        d = depth * (1.0 + 0.15 * (abs(u) * 2) ** 2)
        c = at + fwd * u * length * 0.92
        pts = []
        for k in range(13):
            a = math.radians(-108 + 216 * k / 12)
            pts.append(tuple(c + side * w * math.sin(a) + Vector((0, 0, d * (1.0 - math.cos(a)) * 0.62))))
        B.tube(pts, 0.11, wood, segs=5, name="rib")
        ribs.append(pts)
    for s in (-1, 1):
        post = [tuple(at + fwd * s * (length / 2 - 0.3 * (1 - k / 6) ** 2) * (1 + 0.06 * k / 6) + Vector((0, 0, depth * 1.25 * k / 6)))
                for k in range(7)]
        B.tube(post, 0.16, wood, segs=5)
    for k in (3, 5, 9):
        B.tube([r[k] for r in ribs], 0.07, wood, segs=4, name="ribband")
        B.tube([r[12 - k] for r in ribs], 0.07, wood, segs=4, name="ribband")


def escra01():
    """ESCRA01 (shipbuilding advances): the yard by day: a ship's frame of pale new ribs on the stocks
    among tall dark scaffold poles and cross braces, a high pile of logs on the left, timbers lying
    about, a crate on the right, the workmen carrying a beam between them. The camera trucks slowly
    right along the yard, the log pile going out on the left."""
    M.blue_day(-140, 40, 3.6, clouds=26, seed=11, cloud_y=150, cloud_z=40, spread=(200, 40, 30), size=(6, 13), high=6,
               horizon="b8cce8", zenith="1a3c96")
    E.grid(200, 120, 4, lambda x, y, r: r.uniform(0, 0.25), col("a08a5a", 0.95), at=(0, 40, -0.1), seed=12)
    pale, dark = col("c8a878", 0.8), col("3e2e1e", 0.85)
    hull_frame((4.5, 17.0, 1.0), 28.0, 18.0, 6.0, 4.0, pale)
    hull_frame((9.0, 30.0, 1.0), 22.0, 16.0, 5.4, 3.6, pale)
    M.scaffold(-2.0, 16.0, 24.5, 0.0, 8.0, 14, step=2.6, lift=2.4, colour="d0b888", depth=1.0)
    rnd = random.Random(15)
    for k in range(26):
        x, y = rnd.uniform(-3, 20), rnd.uniform(9, 34)
        h = rnd.uniform(7, 12)
        B.cyl(0.17, h, at=(x, y, h / 2), material=dark, segs=6)
        if k % 2:
            B.tube([(x, y, rnd.uniform(1, 3)), (x + rnd.uniform(-3, 3), y + rnd.uniform(-1, 1), rnd.uniform(5, 8))], 0.09, dark, segs=4)
    # The log pile on the left, the logs lying along the view.
    for row in range(10):
        for i in range(3):
            r = 0.3
            x = -3.6 + i * 0.62 + (0.31 if row % 2 else 0.0)
            B.cyl(r, 10.0, at=(x, 6.0 + rnd.uniform(-0.4, 0.4), r + row * 0.52), material=col("d0b888" if (row + i) % 2 else "b89c68", 0.85),
                  segs=8, rot=(90, 0, 0))
    for x, y in ((-2.0, 1.4), (-2.0, 6.0), (-2.0, 10.6), (-4.2, 3.0)):
        B.cyl(0.17, 7.5, at=(x, y, 3.75), material=dark, segs=6)
    # Timbers on the ground, the crates on the right.
    for k in range(9):
        B.box((rnd.uniform(3, 6), 0.3, 0.25), at=(rnd.uniform(-1, 10), rnd.uniform(3, 9), 0.13), material=dark,
              rot=(0, 0, rnd.uniform(-25, 25)))
    for at, sz, t in (((7.6, 4.0, 0.0), 1.6, 8), ((9.4, 5.8, 0.0), 1.8, -6), ((8.2, 4.4, 1.6), 1.2, 14)):
        E.crate(at, sz, math.radians(t))
    cam = camera((0.0, -2.0, 2.4), (3.0, 20.0, 4.2), 30)
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        k = f / (n - 1)
        aim(cam, (0.0 + 2.4 * k, -2.0, 2.4), (3.0 + 2.8 * k, 20.0, 4.2))
        with dyn:
            # Two men carrying a beam on their shoulders across the yard, a third waving them on.
            u = (t / 18.0)
            for k2, (x0, y0) in enumerate(((2.4, 12.0), (4.6, 12.6))):
                x = x0 + 2.6 * u
                bob = 0.03 * abs(math.sin(TAU * t * 0.8 + k2))
                P.person((x, y0, bob), 80, height=1.8, skin="c08858", shirt="c08858", breeches="6a5a3a", boots="3a2a1e",
                         hair="2a1e14", arms=("shoulder", "shoulder") if k2 else ("shoulder", "down"), detail=1)
            B.box((4.0, 0.22, 0.22), at=(3.5 + 2.6 * u, 12.3, 1.62), material=pale, rot=(0, 0, 15))
            P.person((0.4, 7.0, 0), 200, height=1.8, skin="c08858", shirt="c08858", breeches="5a6a3a", boots="3a2a1e",
                     hair="2a1e14", arms=(P.POSES["out"], (Vector((0.3, -0.1, 1.5)), Vector((0.45, -0.3, 1.62 + 0.1 * math.sin(TAU * t / 1.4))))),
                     detail=1)
            P.person((7.4, 14.0, 0), 150, height=1.8, skin="c08858", shirt="c08858", breeches="6a5a3a", boots="3a2a1e",
                     hair="2a1e14", arms=("front", "front"), detail=1)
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


# --- ESCRA03 (an epidemic): the plague alley at night ------------------------------------------

def boards(at, yaw, w, h, wood, paint):
    """A window boarded up, two planks across in an X and one along, a red cross daubed on it."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    out = [B.box((w * 1.2, 0.06, h * 0.22), material=wood, rot=(0, 25, 0)),
           B.box((w * 1.2, 0.06, h * 0.22), material=wood, rot=(0, -20, 0), at=(0, -0.02, -h * 0.2)),
           B.box((w * 1.1, 0.06, h * 0.2), material=wood, at=(0, -0.04, h * 0.32), rot=(0, -6, 0))]
    out += [B.box((w * 0.5, 0.02, 0.05), material=paint, at=(0, -0.08, 0.05), rot=(0, 45, 0)),
            B.box((w * 0.5, 0.02, 0.05), material=paint, at=(0, -0.08, 0.05), rot=(0, -45, 0))]
    out.append(B.box((w, 0.04, h), material=col("0e0c0a", 0.9), at=(0, 0.04, 0)))
    for o in out:
        o.data.transform(m)


def shroud(at, yaw, length=1.7, colour="c8c0a8"):
    """A body wrapped in a pale shroud, lying."""
    o = B.ico(0.5, material=col(colour, 0.9), subdiv=2, name="shroud")
    o.data.transform(Matrix.Translation(Vector(at) + Vector((0, 0, 0.18))) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @
                     Matrix.Diagonal((length, 0.42, 0.34, 1)))
    return o


def escra03():
    """ESCRA03 (an epidemic in the colony): a narrow town alley by night under a cloudy moonlit sky:
    stone houses with their windows boarded up and a red cross daubed on the boards, a door lit from
    inside, the dead lying in their shrouds on the cobbles, a man carrying one on his shoulder to a
    cart. The camera turns from the boarded window close on the left to look down the alley; the
    original goes back to its first picture with its ring frame, this one holds on the alley."""
    M.sky("3a5078", "101a2c", 1.6, mid="26385a", steep=2.0)
    sk.sun((0.6, -0.25, 0.76), energy=1.5, colour=(0.6, 0.7, 1.0), angle=2.0)
    cloud = sk.glow_vc("night_cloud", 1.0)
    for k in range(10):
        c = Vector((random.Random(k).uniform(-60, 60), 120 + random.Random(k + 9).uniform(-20, 40), 40 + random.Random(k + 3).uniform(0, 30)))
        sk.cloud_vc(c, 9.0, random.Random(30 + k), (46, 60, 88), (0.3, 0.2, -1.0), cloud, puffs=8, flat=0.3, lit=0.8)
    stone = B.mat("alley_stone", "9a9484", col2="74705e", tex="noise", scale=1.6, rough=0.95)
    wood, paint = col("5a3e24", 0.85), col("b01810", 0.6)
    E.grid(40, 60, 0.6, lambda x, y, r: r.uniform(0, 0.08), col("4a4a48", 0.9), at=(0, 20, -0.04), seed=31)
    rnd = random.Random(32)
    # Houses: the wall close on the left, a row down the left of the alley, the end, and the right.
    for x, y, w, l, h, yaw in ((-3.2, -1.0, 4.0, 10.0, 9.0, 0), (-5.0, 9.0, 4.0, 6.0, 8.0, 0), (-4.8, 16.0, 4.0, 5.0, 9.0, 0),
                               (1.0, 24.0, 8.0, 4.0, 8.5, 0), (5.2, 14.0, 4.0, 8.0, 7.5, 0), (5.6, 5.0, 4.0, 6.0, 8.0, 0)):
        B.box((w, l, h), at=(x, y, h / 2), material=stone)
        roof = B.slab([(-w / 2 - 0.4, 0), (w / 2 + 0.4, 0), (0, w * 0.55)], l + 0.6, material=col("5a2e22", 0.9), rot=(90, 0, 0))
        roof.data.transform(Matrix.Translation((x, y + (l + 0.6) / 2, h)))
        for z in (2.6, 5.4):
            for u in (-0.3, 0.3):
                face = x + (w / 2 + 0.02) * (1 if x < 0 else -1)
                if rnd.random() < 0.6:
                    B.box((0.06, 0.8, 1.1), at=(face, y + u * l, z), material=col("141210", 0.8))
    # The gallery of beams overhead on the left.
    for k in range(7):
        B.box((0.2, 0.2, 2.6), at=(-1.0, 3.0 + k * 1.2, 6.5), material=wood, rot=(0, 55, 0))
    B.box((0.25, 9.0, 0.25), at=(-0.3, 6.6, 7.4), material=wood)
    boards((-1.18, 1.0, 3.4), 90, 1.6, 1.8, wood, paint)
    boards((-2.98, 8.0, 2.6), 90, 1.3, 1.5, wood, paint)
    boards((3.18, 12.0, 2.6), -90, 1.3, 1.5, wood, paint)
    boards((3.58, 4.0, 2.8), -90, 1.4, 1.6, wood, paint)
    # The lit door.
    B.box((0.1, 1.0, 2.0), at=(-2.96, 12.0, 1.0), material=col("ff9a40", 0.5, 3.0))
    E.point_light((-2.4, 12.0, 1.4), 40, "ff9040", 0.3)
    # The cart at the far end with bodies on it, the dead on the cobbles.
    iron = col("2a2622", 0.6)
    B.box((2.2, 1.4, 0.2), at=(1.4, 18.5, 1.0), material=wood)
    for s in (-1, 1):
        cart_wheel((1.4, 18.5 + s * 0.8, 0.7), 0.7, Matrix.Rotation(math.radians(90), 4, "X"), wood, iron)
    B.tube([(0.3, 18.5, 1.0), (-1.4, 18.5, 0.3)], 0.06, wood, segs=4)
    shroud((1.4, 18.4, 1.1), 0, 1.4)
    shroud((1.6, 18.7, 1.4), 10, 1.3)
    shroud((0.6, 3.0, 0.0), 70)
    shroud((1.8, 6.5, 0.0), -30, 1.6, "b8b0a0")
    shroud((-0.8, 9.0, 0.0), 20, 1.5)
    # One dead not yet wrapped, lying in his blue coat by the wall.
    dead = P.person((0, 0, 0), 0, height=1.8, skin="b88a6a", coat="2a3a7a", breeches="2a2a3a", boots="1e1a18", hair="2a1e14",
                    arms=("down", "out"), detail=1)
    P.place_all(dead, Matrix.Translation((-0.2, 3.6, 0.22)) @ Matrix.Rotation(math.radians(80), 4, "Z") @
                Matrix.Rotation(math.radians(-88), 4, "X"))
    cam = camera((1.8, -4.0, 1.7), (-3.0, 6.0, 3.2), 30)
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        k = smooth(min(1.0, f / 40.0))
        aim(cam, (1.8 - 1.0 * k, -4.0 + 0.4 * k, 1.7), lerp((-3.0, 6.0, 3.2), (1.0, 20.0, 2.6), k))
        with dyn:
            # The bearer: from the door down the alley to the cart, the body on his shoulder.
            u = min(1.0, max(0.0, (t - 1.5) / 5.5))
            at = lerp((-1.0, 11.0, 0.0), (0.0, 17.2, 0.0), u)
            bob = 0.03 * abs(math.sin(TAU * t * 0.9))
            P.person(tuple(at + Vector((0, 0, bob))), 160 if u < 1 else 190, height=1.8, skin="b88a6a", coat="2a2a30",
                     breeches="2a2a30", boots="1e1a18", hat="wide", hat_colour="141414", arms=("shoulder", "shoulder"), detail=1)
            shroud(at + Vector((0, 0, 1.45 + bob)), 70, 1.3)
    return animate


# --- ESCRA04 (a warehouse burnt), ESCRA05 (works destroyed): fires --------------------------------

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


def compound(at, turn, seed, wood, w=8.0, l=6.0):
    """A works' yard from above: a fence of posts and rails round it, a timber frame or two in it."""
    rnd = random.Random(seed)
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z")
    objs = []
    corners = [(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)]
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / 1.0)
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            objs.append(B.box((0.12, 0.12, 1.2), at=(x, y, 0.6), material=wood))
        for z in (0.5, 1.0):
            objs.append(B.tube([(x0, y0, z), (x1, y1, z)], 0.05, wood, segs=4))
        objs.append(B.tube([(x0, y0, 0.1), (x1, y1, 1.1)], 0.04, wood, segs=4))
    for j in range(rnd.randint(1, 2)):
        cx, cy = rnd.uniform(-w / 4, w / 4), rnd.uniform(-l / 4, l / 4)
        fw, fl, fh = rnd.uniform(2, 3.5), rnd.uniform(1.5, 2.5), rnd.uniform(1.8, 2.8)
        for sx in (-1, 1):
            for sy in (-1, 1):
                objs.append(B.box((0.14, 0.14, fh), at=(cx + sx * fw / 2, cy + sy * fl / 2, fh / 2), material=wood))
        for sy in (-1, 1):
            objs.append(B.tube([(cx - fw / 2, cy + sy * fl / 2, fh), (cx + fw / 2, cy + sy * fl / 2, fh)], 0.07, wood, segs=4))
            objs.append(B.tube([(cx - fw / 2, cy + sy * fl / 2, 0.2), (cx + fw / 2, cy + sy * fl / 2, fh)], 0.05, wood, segs=4))
        for sx in (-1, 1):
            objs.append(B.tube([(cx + sx * fw / 2, cy - fl / 2, fh), (cx + sx * fw / 2, cy + fl / 2, fh)], 0.07, wood, segs=4))
    for o in objs:
        o.data.transform(m)


def escra05():
    """ESCRA05 (production sites destroyed by an enemy, or fallen into ruin): the works by night from
    above: yards fenced with posts and rails, timber frames standing in them, timbers strewn about, fires
    blazing up in several, their light on the dark ground. The camera flies slowly over and round them."""
    M.sky("36423e", "10141a", 1.1)
    E.sun(-30, 40, 0.9, "8ca4b0")
    E.grid(220, 220, 4, lambda x, y, r: r.uniform(0, 0.4), col("283032", 0.95), at=(0, 0, -0.2), seed=501)
    wood, dark = col("6a6a5a", 0.85), col("3c3a34", 0.9)
    rnd = random.Random(502)
    for k in range(22):
        at = (rnd.uniform(-26, 26), rnd.uniform(-20, 30), 0.0)
        compound(at, rnd.uniform(-0.3, 0.3), 510 + k, wood, rnd.uniform(6, 10), rnd.uniform(5, 8))
    rnd = random.Random(504)
    for k in range(150):
        B.box((rnd.uniform(1.2, 4.0), 0.16, 0.16), at=(rnd.uniform(-24, 24), rnd.uniform(-16, 30), 0.2), material=dark if k % 3 else wood,
              rot=(rnd.uniform(-4, 4), rnd.uniform(-6, 6), rnd.gauss(0, 30)))
    rnd = random.Random(503)
    for k in range(160):
        B.cyl(rnd.uniform(0.8, 1.8), rnd.uniform(3, 7), at=(rnd.uniform(-70, 70), rnd.uniform(38, 66), 2.0), material=col("10150f", 0.95),
              segs=5, r2=0.0)
    fires = [Fire(at, name, tall, k + 1, light, 8) for k, (at, name, tall, light) in enumerate((
        ((-2.0, 0.0, 0.1), "bonfire", 5.6, 900), ((9.0, 7.0, 0.1), "low", 4.6, 600), ((-12.0, 9.0, 0.1), "blaze", 4.4, 520),
        ((14.0, -6.0, 0.1), "blaze", 4.6, 600), ((-9.0, -10.0, 0.1), "low", 3.6, 380), ((3.0, 16.0, 0.1), "bonfire", 4.4, 480),
        ((20.0, 14.0, 0.1), "blaze", 4.2, 420)))]
    # What burns: a heap of charred timbers round each fire's foot, some before it.
    char = col("17120f", 0.95)
    for fire in fires:
        for k in range(9):
            b = TAU * k / 9 + rnd.uniform(-0.3, 0.3)
            out = fire.tall * rnd.uniform(0.16, 0.34)
            B.box((fire.tall * rnd.uniform(0.3, 0.55), 0.2, 0.2), at=tuple(fire.at + Vector((out * math.cos(b), out * math.sin(b), rnd.uniform(0.1, 0.4)))),
                  material=char, rot=(rnd.uniform(-10, 10), rnd.uniform(-16, 16), rnd.uniform(0, 180)))
    cam = camera((0, -20, 9), (0, 0, 0), 32)
    dyn = Dyn()

    def animate(f, n):
        k = f / (n - 1)
        a = math.radians(-25 + 60 * k)
        r = 19 - 5 * k
        aim(cam, (r * math.sin(a), -r * math.cos(a), 9 - 2 * k), (2 * k, 2 * k, 1.0))
        with dyn:
            for fire in fires:
                fire.burn(f, cam)
    return animate


# --- ESCRB01 (a treasure found), ESCRB02 (a ship lost in a storm), ESCRB03/06 (the hold) ----------

def skeleton(at, yaw, bone, dark, think=1.0):
    """A sitting skeleton built of faceted bones: the skull (with dark sockets and a jaw), the spine,
    the ribs as hoops, the pelvis, the legs drawn up, one hand to its chin."""
    objs = []
    s = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    spine = [(0, 0.05, 0.25), (0, 0.08, 0.55), (0, 0.05, 0.85), (0, -0.02, 1.1)]
    objs.append(B.tube(spine, 0.035, bone, segs=5))
    objs.append(B.ico(0.13, at=(0, 0.0, 0.25), material=bone, subdiv=1))
    for k in range(6):
        z = 0.62 + k * 0.08
        r = 0.16 - abs(k - 2.5) * 0.012
        o = B.torus(r, 0.018, at=(0, -0.02, z), material=bone, segs=12, rsegs=3)
        o.data.transform(Matrix.Translation((0, -0.02, z)) @ Matrix.Diagonal((1.0, 0.75, 1, 1)) @ Matrix.Translation((0, 0.02, -z)))
        objs.append(o)
    skull = B.ico(0.12, at=(0, -0.04, 1.27), material=bone, subdiv=2)
    skull.data.transform(Matrix.Translation((0, -0.04, 1.27)) @ Matrix.Diagonal((0.85, 1.0, 1.1, 1)) @ Matrix.Translation((0, 0.04, -1.27)))
    objs.append(skull)
    objs.append(B.box((0.12, 0.08, 0.06), at=(0, -0.12, 1.16), material=bone))
    for sx in (-1, 1):
        objs.append(B.ico(0.03, at=(sx * 0.045, -0.15, 1.29), material=dark, subdiv=1))
        # The legs drawn up: thigh forward and up to the knee, shin down.
        hip, knee, foot = (sx * 0.1, 0, 0.22), (sx * 0.14, -0.42, 0.62), (sx * 0.16, -0.55, 0.05)
        objs.append(B.tube([hip, knee], 0.035, bone, segs=4))
        objs.append(B.tube([knee, foot], 0.03, bone, segs=4))
        objs.append(B.ico(0.04, at=knee, material=bone, subdiv=1))
        sh = (sx * 0.17, 0.0, 1.05)
        if sx < 0:
            elbow, hand = (-0.16, -0.32, 0.72), (-0.05, -0.2, 1.12 * think + 0.7 * (1 - think))
        else:
            elbow, hand = (0.2, -0.3, 0.72), (0.16, -0.48, 0.6)
        objs.append(B.tube([sh, elbow, hand], 0.028, bone, segs=4))
        for fgr in range(3):
            objs.append(B.tube([hand, tuple(Vector(hand) + Vector((0.03 * (fgr - 1), -0.03, 0.08)))], 0.012, bone, segs=3))
    for o in objs:
        o.data.transform(s)
    return objs


def sparkle(at, size, mat):
    """A glint on the gold: two thin crossed spikes of light."""
    for rot in ((0, 0, 0), (0, 90, 0), (0, 45, 0), (0, -45, 0)):
        k = 1.0 if rot[1] in (0, 90) else 0.5
        o = B.box((size * 0.06, size * 0.02, size * k), material=mat)
        B.place(o, rot=(90 - 90, rot[1], 0), at=at)


def escrb01():
    """ESCRB01 (a treasure found): the open chest heaped with gold and pearls on the sand (the object
    icons' Tripo treasure), a skeleton sitting beside it with its hand to its chin, another skull on
    the sand by a pit, coins spilt about, the grey sea and sky beyond; glints flash on the gold. The
    camera closes in slowly."""
    M.sky("b8bcc4", "6a7484", 0.85, mid="9aa0aa")
    E.sun(-120, 35, 3.0, "fff0dc")
    E.sea("4a5a6a", rough=0.3, amp=0.2, size=(400, 300), at=(0, 160, -1.0), seed=3)
    E.grid(200, 60, 1.5, lambda x, y, r: max(0.0, 2.0 - abs(y - 4) * 0.1) * 0.6 + r.uniform(0, 0.25), col("b89a6a", 0.95),
           at=(0, 20, -0.6), seed=11)
    chest = E.glb("tools/comfyui/icons/things/treasure.glb", (-0.8, 3.4, 0.0), yaw=-30, size=2.4)
    bone, dark = col("d8cca0", 0.7), col("1a1610", 0.9)
    skeleton((0.75, 2.3, 0.0), -35, bone, dark)
    skull = B.ico(0.14, at=(0.55, 1.35, 0.12), material=bone, subdiv=2)
    for sx in (-1, 1):
        B.ico(0.035, at=(0.55 + sx * 0.05, 1.22, 0.14), material=dark, subdiv=1)
    pit = B.cyl(0.4, 0.04, at=(0.1, 1.55, 0.0), material=col("1a140e", 0.95), segs=9)
    pit.data.transform(Matrix.Diagonal((1.3, 0.7, 1.0, 1)))
    gold = col("e8b828", 0.25, 0.3, metal=0.8)
    rnd = random.Random(12)
    for k in range(50):
        B.cyl(0.07, 0.02, at=(rnd.uniform(-2.6, -0.4), rnd.uniform(1.2, 2.6), 0.02 + rnd.uniform(0, 0.12)), material=gold, segs=8,
              rot=(rnd.uniform(-30, 30), rnd.uniform(-30, 30), 0))
    cam = camera((0.1, -0.2, 1.9), (-0.2, 4.0, 0.8), 30)
    glint = col("fffce8", 0.5, 12.0)
    spots = [(-1.1, 2.9, 1.05), (-0.55, 3.1, 1.1), (-0.85, 2.7, 0.98), (-1.3, 3.2, 1.0), (-0.35, 2.8, 0.95)]
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        k = f / (n - 1)
        aim(cam, (0.1 + 0.25 * k, -0.2 + 0.5 * k, 1.9 - 0.25 * k), (-0.2 + 0.15 * k, 4.0, 0.8))
        with dyn:
            for j, at in enumerate(spots):
                u = ((t + j * 0.7) / 1.8) % 1.0
                if u < 0.35:
                    sparkle(at, 0.35 * math.sin(math.pi * u / 0.35), glint)
    return animate


def escrb02():
    """ESCRB02 (a ship lost in a storm): ships labouring at night in a storm, rain driving across,
    lightning striking and flashing the sky white, the lit sails of a ship on the left glowing orange,
    the sea strewn with barrels, crates and planks, green when the lightning shows it. The camera
    heaves a little with the sea."""
    sk.sky(horizon=(30, 34, 38), zenith=(10, 12, 14), fill=(0.08, 0.1, 0.11), strength=0.6, band=0.5)
    world = bpy.context.scene.world
    E.sun(150, 25, 0.35, "a0b0c0")
    sea = sk.Sea(inner=1.0, outer=900.0, growth=1.1, segments=72, seed=22, amp=0.5, near=20.0, far=500.0,
                 deep=(4, 22, 20), light=(14, 56, 48), haze=(24, 28, 32), rough=0.4, spec=0.3)
    sea.obj.location = (0, 10, 0)
    a, _ = S.ship("galleon", sails=(190, 168, 132), val=0.55)
    a.scale = (1.8, 1.8, 1.8)
    rock_a = S.place(a, at=(7.5, 24.0, -0.3), heading=8.0)
    b, _ = S.ship("frigate", sails=(170, 150, 120), val=0.45)
    rock_b = S.place(b, at=(-3.0, 52.0, -0.3), heading=-170.0)
    c, _ = S.ship("fluyt", sails=(230, 150, 70), val=0.6)
    c.scale = (1.3, 1.3, 1.3)
    rock_c = S.place(c, at=(-12.0, 20.0, -0.3), heading=150.0)
    E.point_light((-10.0, 17.0, 5.0), 900, "ff8a30", 1.0)
    rnd = random.Random(23)
    flot = []
    for k in range(18):
        at = Vector((rnd.uniform(-10, 10), rnd.uniform(6, 22), 0.0))
        objs = objects_made(E.barrel if k % 3 else E.crate, (0, 0, 0), *((0.35, 0.9) if k % 3 else (0.7,)))
        root = group(objs, "flot")
        root.location = at
        root.rotation_euler = (math.radians(rnd.uniform(60, 100)) if k % 3 else 0, 0, rnd.uniform(0, TAU))
        flot.append((root, at, rnd.uniform(0, TAU)))
    cam = camera((0.0, -6.0, 3.0), (0.0, 30.0, 6.0), 30)
    rain_m = col("6a7a88", 0.5, 0.35)
    bolt_m = col("e8f0ff", 0.3, 40.0)
    flashes = [(0, 2), (29, 36), (49, 58), (60, 66)]
    bolts = {0: (95, 0), 30: (70, 0), 33: (72, 0), 50: (60, 0), 54: (58, 0)}
    dyn = Dyn()

    def strike(f, n):
        for a0, a1 in flashes:
            if a0 <= f <= a1:
                return 1.0 - 0.5 * ((f - a0) % 3) / 2.0
        return 0.0

    def animate(f, n):
        t = f / 10.0
        aim(cam, (0.0, -6.0, 3.0 + 0.3 * math.sin(TAU * t / 3.0)), (0.0, 30.0, 6.0), roll=1.5 * math.sin(TAU * t / 4.0))
        sea.waves(t / 7.5, 2)
        rock_a(roll=5 * math.sin(TAU * t / 3.5), pitch=2 * math.sin(TAU * t / 4.1))
        rock_b(roll=4 * math.sin(TAU * t / 3.2 + 1), pitch=2 * math.sin(TAU * t / 3.9 + 2))
        rock_c(roll=5 * math.sin(TAU * t / 3.7 + 2), pitch=2 * math.sin(TAU * t / 4.4 + 1))
        for root, at, ph in flot:
            root.location = at + Vector((0, 0, 0.25 * math.sin(TAU * t / 2.5 + ph)))
        flash = strike(f, n)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
        for node in world.node_tree.nodes:
            if node.type == "BACKGROUND" and node.inputs["Color"].is_linked:
                node.inputs["Strength"].default_value = 1.0 + 9.0 * flash
            elif node.type == "BACKGROUND":
                node.inputs["Strength"].default_value = 0.6 + 6.0 * flash
        with dyn:
            if flash:
                E.sun(180, 30, 2.5 * flash, "d8e0ff")
            if f in bolts or f - 1 in bolts or f - 2 in bolts:
                key = f if f in bolts else (f - 1 if f - 1 in bolts else f - 2)
                px, _ = bolts[key]
                r = random.Random(key)
                top = pic_at(cam, px, -10, 80.0)
                pts = [top]
                for j in range(9):
                    pts.append(pts[-1] + Vector((r.uniform(-2.5, 2.5), r.uniform(-1, 1), -4.0)))
                B.tube([tuple(p) for p in pts], 0.2, bolt_m, segs=4)
            r = random.Random(f)
            for j in range(160):
                d = r.uniform(3, 30)
                p = pic_at(cam, r.uniform(-10, 250), r.uniform(-10, 150), d)
                B.tube([tuple(p), tuple(p + Vector((0.1 * d / 10, 0, -0.5 * d / 10)))], 0.004 * d / 3, rain_m, segs=3)
    return animate


def escrb03():
    """ESCRB03 and ESCRB06 (the crew starved, lost for want of hands; the cargo plundered; one film in
    the original, its two names one file): the dark hold: the ship's ribs arching overhead, a lantern
    hanging from a beam and swinging, a coffin with a cross on its lid, crates and a sack, ropes
    hanging. The ship rolls slowly, so the lantern swings and the camera sways."""
    M.sky("2a1a10", "1a1008", 0.35)
    wood = col("4a3220", 0.85)
    dark = col("2a1c12", 0.9)
    for k in range(8):
        y = 2.0 + k * 1.6
        pts = []
        for j in range(13):
            a = math.radians(-100 + 200 * j / 12)
            pts.append((3.4 * math.sin(a), y, 3.8 - 3.2 * (1 - math.cos(a)) * 0.55))
        B.tube(pts, 0.22, wood, segs=5)
        B.box((7.0, 0.3, 0.3), at=(0, y, 3.9), material=dark)
    B.box((7.4, 14.0, 0.2), at=(0, 8.0, 4.1), material=dark)
    B.box((7.4, 14.0, 0.2), at=(0, 8.0, -0.1), material=col("3a2818", 0.9))
    for y in range(6, 16, 3):
        B.box((0.25, 0.25, 4.0), at=(-2.6, y, 2.0), material=dark)
    # The coffin on the left, a little tipped, its lid with a cross.
    coffin = B.slab([(-0.35, 0), (0.35, 0), (0.45, 1.4), (0.3, 2.0), (-0.3, 2.0), (-0.45, 1.4)], 0.5, material=col("3a2416", 0.85))
    place = Matrix.Translation((-1.3, 1.4, 0.35)) @ Matrix.Rotation(math.radians(-30), 4, "Z") @ Matrix.Rotation(math.radians(32), 4, "X") @ \
        Matrix.Scale(1.25, 4)
    coffin.data.transform(place)
    for size, at in (((0.08, 0.9, 0.04), (0, 1.2, 0.52)), ((0.5, 0.08, 0.04), (0, 1.5, 0.52))):
        o = B.box(size, at=at, material=col("c8b48a", 0.6))
        o.data.transform(place)
    for at, sz, tn in (((0.9, 2.2, 0.0), 0.9, 10), ((1.8, 2.8, 0.0), 1.0, -8), ((1.3, 2.6, 0.9), 0.7, 25), ((2.4, 4.5, 0.0), 0.9, 4)):
        E.crate(at, sz, math.radians(tn))
    sack = B.ico(0.45, at=(-0.1, 2.0, 0.35), material=col("6a5a3a", 0.95), subdiv=1)
    sack.data.transform(Matrix.Translation((-0.1, 2.0, 0.35)) @ Matrix.Diagonal((1.4, 1.0, 0.8, 1)) @ Matrix.Translation((0.1, -2.0, -0.35)))
    for x in (2.0, 2.3, 2.6):
        rope((x, 4.0, 3.9), (x + 0.1, 4.2, 0.0), r=0.03, material=col("5a4a30", 0.9))
    lamp_top = Vector((0.4, 3.6, 3.8))
    glass = col("ffb050", 0.3, 6.0)
    iron = col("1a1612", 0.6)
    cam = camera((-0.4, -1.8, 1.8), (0.2, 10.0, 1.9), 28)
    dyn = Dyn()

    def animate(f, n):
        t = f / 10.0
        sw = math.radians(9.0 * math.sin(TAU * t / 3.0))
        aim(cam, (-0.4, -1.8, 1.8), (0.2 + 0.3 * math.sin(TAU * t / 6.0), 10.0, 1.9), roll=2.0 * math.sin(TAU * t / 6.0))
        with dyn:
            d = Vector((math.sin(sw), 0, -math.cos(sw))) * 0.8
            at = lamp_top + d
            B.tube([tuple(lamp_top), tuple(at)], 0.015, iron, segs=3)
            B.cyl(0.08, 0.22, at=tuple(at - Vector((0, 0, 0.11))), material=glass, segs=6)
            B.cyl(0.11, 0.05, at=tuple(at - Vector((0, 0, 0.24))), material=iron, segs=6)
            B.cyl(0.1, 0.06, at=tuple(at + Vector((0, 0, 0.02))), material=iron, segs=6, r2=0.02)
            E.point_light(at - Vector((0, 0.3, 0.15)), 260 * random.Random(f).uniform(0.9, 1.05), "ffa048", 0.15)
    return animate


# --- main ---------------------------------------------------------------------------------------

FILMS = {
    "escra07": (61, escra07),
    "escrb04": (61, escrb04),
    "escra01": (181, escra01),
    "escra02": (61, escra02),
    "escra03": (72, escra03),
    "escra05": (139, escra05),
    "escrb01": (76, escrb01),
    "escrb02": (76, escrb02),
    "escrb03": (61, escrb03),
    "escra08": (181, escra08),
    "escra09": (181, escra09),
    "escra10": (121, escra10),
    "escra06a": (76, lambda: escra06("escra06a")),
    "escra06b": (66, lambda: escra06("escra06b")),
    "escra06c": (76, lambda: escra06("escra06c")),
    "escra06d": (76, lambda: escra06("escra06d")),
    "escra06e": (76, lambda: escra06("escra06e")),
}


def setup(width, height, samples):
    sc = sk.setup_render(width, height, samples)
    sc.render.use_persistent_data = True
    sc.cycles.use_denoising = True
    sc.view_settings.exposure = 0.0
    return sc


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts = opts_from(argv[1:])
    films = opts.get("films", ",".join(FILMS)).split(",")
    scale = float(opts.get("scale", 3))
    samples = int(opts.get("samples", 16))
    every = int(opts.get("every", 1))
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    for film in films:
        count, build = FILMS[film]
        E.reset()
        setup(int(PW * scale), int(PH * scale), samples)
        animate = build()
        os.makedirs(os.path.join(out_dir, film), exist_ok=True)
        start = time.time()
        done = 0
        for f in range(count):
            if only is not None and f not in only:
                continue
            if only is None and f % every and f != count - 1:
                continue
            animate(f, count)
            sk.render(os.path.join(out_dir, film, "%03d.png" % f))
            done += 1
        print("FILM %s: %d frames in %.0f s" % (film, done, time.time() - start))


if __name__ == "__main__":
    main()
