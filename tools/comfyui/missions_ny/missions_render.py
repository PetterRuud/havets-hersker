"""The mission letter's first kit, low-poly like the battle box's (tools/comfyui/battle/boards/events_render.py:
sky, sun, sea, clouds, smoke, walls, rubble, barrels, crates) and built on it: the steep skies, blue_day,
foam, flames, plume, plank_floor, barrel_lying, rail, cannon, scaffold, tower, streaks, the poster. The letter's
own pictures are missions_scenes.py's renders and missions_paint.py's paintings now; this kit still serves what the
painter is shown for them (missions_sent.py), the news films (news_ny/news_render.py) and the battle box
(battle/boards/events_sent.py, whose pictures 4 and 5 are scene_2 and scene_5).

    Blender -b -P tools/comfyui/missions_ny/missions_render.py -- OUTDIR [people] [2] [5]

writes OUTDIR/mission_<name>.png at 960 x 576: people is a line-up of people.py's figures, for judging them.
MISSIONS_SAMPLES and MISSIONS_SCALE override the samples and the size for a quick look.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/battle/boards"))
sys.path.insert(0, HERE)
import events_render as E  # noqa: E402  (puts icons/commands and tools/blender on the path)
import build as B  # noqa: E402
import town_buildings as TB  # noqa: E402
import people as P  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/book_ny"))
import book_render as K  # noqa: E402  (the book's slip under a hull, its round keep, the GLB fit)

W, H = 960, 576
OUT = os.path.join(HERE, "render")  # where the poster's face is rendered
col = E.col


def render(out, samples=48, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(os.environ.get("MISSIONS_SAMPLES", samples))
    sc.cycles.use_denoising = True
    k = float(os.environ.get("MISSIONS_SCALE", 1.0))
    sc.render.resolution_x, sc.render.resolution_y = int(W * k), int(H * k)
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = exposure
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)


def scene_people():
    """A line-up of the figures, for judging them."""
    E.sky("d8e4f0", "3060b8")
    E.sun(-40, 35, 3.6)
    B.box((40, 40, 0.1), at=(0, 10, -0.05), material=col("6a6058", 0.9))
    P.person((-3, 4, 0), 0, coat="8a9078", waistcoat="6a7060", breeches="2a3a78", boots="1e1a18", hat="wide", hat_up=0.08,
             arms=("hip", "hilt"), beard="moustache", hair="3a2418", cuffs="7a8068", epaulettes="d8b040")
    P.person((-1.5, 4, 0), 0, skin="f0c8a8", gown={"under": "c8a050", "over": "a8c8e0", "trim": "1e2a4a", "bodice": "c8a050",
                                                     "frill": "1e2a4a", "necklace": "f0f0f0"},
             hair="e8c060", hair_style="bun", gloves="f4f4f0", arms=("fan", "down"))
    P.person((0, 4, 0), 0, coat="2e7a3a", breeches="3a3020", boots="1e1a18", hat="wide", collar="e8e4d8", arms=("hip", "down"),
             cuffs="e8e4d8")
    P.person((1.5, 4, 0), 0, shirt="f0f0f0", stripes="2a4a9a", breeches="2a2a40", stockings="d8d4c8", boots=None, hat="cap",
             hat_colour="2a3a6a", arms=("front", "front"))
    P.person((3, 4, 0), 0, all_black=True, arms=("raise", "down"))
    E.camera((0, -6, 1.6), (0, 4, 1.1), 40)


# --- The kit beyond the battle box's ----------------------------------------------------------------

def sky(horizon, zenith, strength=0.75, below=None, steep=4.0, mid=None):
    """events_render.sky with a steeper ramp, so the deep colour comes down nearer the horizon as in
    the originals' skies (mid: a third colour half way up)."""
    E.sky(horizon, zenith, strength, below)
    nt = bpy.context.scene.world.node_tree
    for n in nt.nodes:
        if n.type == "MATH":
            n.inputs[1].default_value = steep
        if n.type == "VALTORGB" and mid:
            e = n.color_ramp.elements.new(0.45)
            e.color = B.lin(mid)


def blue_day(sun_bearing=160, sun_height=35, energy=3.6, clouds=30, seed=7, cloud_y=200, cloud_z=40, horizon="c4d8f0",
             zenith="1a44a0", spread=(300, 60, 26), size=(7, 16), strength=0.8, high=7):
    """The originals' bright day: a deep blue sky full of white cloud, the sun high on one side; a bank
    of cloud far off and bigger ones higher up."""
    sky(horizon, zenith, strength, mid="4a78c4")
    E.sun(sun_bearing, sun_height, energy)
    if clouds:
        E.clouds(clouds, (0, cloud_y, cloud_z), spread, seed, colour="fbfbfb", emit=0.45, size=size)
    if high:
        E.clouds(high, (0, cloud_y * 0.7, cloud_z * 1.8), (spread[0] * 0.7, spread[1] * 0.4, spread[2] * 0.8), seed + 1,
                 colour="fbfbfb", emit=0.45, size=(size[0] * 0.9, size[1]))


def foam(at, length, width, seed, yaw=0.0, n=10):
    """White water along a hull or a bow wave: flat faceted lumps on the sea."""
    rnd = random.Random(seed)
    m = col("e8eef4", 0.7, 0.15)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for k in range(n):
        u = rnd.uniform(-0.5, 0.5) * length
        v = rnd.uniform(-0.5, 0.5) * width
        o = B.ico(rnd.uniform(0.25, 0.6), material=m, subdiv=1, name="foam")
        B.place(o, scale=(rnd.uniform(1.2, 2.2), rnd.uniform(0.8, 1.4), 0.18),
                at=(at[0] + u * c - v * s, at[1] + u * s + v * c, at[2] + 0.02))


def flames(at, seed, size=1.0, light=0.3, n=7, lean=0.0):
    """Fire: tongues of flame, pointed faceted cones leaning in the wind, see-through orange round a
    yellow heart, a few sparks of red at their feet."""
    rnd = random.Random(seed)
    outer = flame_material("flame_out", "ff5a10", 2.6, 0.75)
    inner = flame_material("flame_in", "ffb030", 4.0, 0.9)
    for k in range(n):
        h = size * rnd.uniform(1.0, 2.2)
        r = size * rnd.uniform(0.35, 0.6)
        c = Vector(at) + Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.6, 0.6), 0)) * size
        rot = (rnd.uniform(-8, 8), lean + rnd.uniform(-12, 12), rnd.uniform(0, 60))
        o = B.cyl(r, h, material=outer, segs=5, r2=0.0, name="flame")
        B.place(o, rot=rot, at=c + Vector((0, 0, h / 2)))
        if k % 2 == 0:
            o = B.cyl(r * 0.55, h * 0.6, material=inner, segs=5, r2=0.0, name="flame_core")
            B.place(o, rot=rot, at=c + Vector((0, 0, h * 0.3)))
    if light:
        E.point_light(Vector(at) + Vector((0, 0, size * 1.5)), 1500 * size * light, "ff8a30", size)


def flame_material(name, colour, strength, alpha):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = B.lin(colour)
    bsdf.inputs["Emission Color"].default_value = B.lin(colour)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Alpha"].default_value = alpha
    return m


def plume(at, rise, drift, seed, colour="1e1a18", size=1.6, n=16, alpha=0.92):
    """A thick column of smoke: clusters of faceted lumps going up and out with the wind, growing,
    the lower ones darker and denser, the upper paler and thinner."""
    rnd = random.Random(seed)
    mats = []
    for k in range(4):
        m = bpy.data.materials.new("plume%d_%d" % (seed, k))
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = B.lin(E.B_shade(colour, 1.0 + 0.3 * k))
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Alpha"].default_value = alpha - 0.14 * k
        mats.append(m)
    at, drift = Vector(at), Vector(drift)
    for k in range(n):
        t = k / max(1, n - 1)
        c = at + drift * (t ** 1.3) + Vector((0, 0, rise * t))
        r = size * (0.6 + 2.2 * t)
        for j in range(4):
            o = B.ico(r * rnd.uniform(0.55, 1.0), material=mats[min(3, int(t * 4))], subdiv=1, name="plume")
            B.place(o, scale=(rnd.uniform(1.0, 1.4), rnd.uniform(0.8, 1.2), rnd.uniform(0.75, 1.0)), rot=(0, 0, rnd.uniform(0, 90)),
                    at=c + Vector((rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.5, 0.5))) * r * 0.8)


def tint(objs, k, toward=None):
    """A Tripo hull's colours (its vertex colours, or its textures' base colour) darkened by k, or
    mixed towards a colour (a hull in shade, a charred one)."""
    for o in objs:
        attr = o.data.color_attributes.get("Color") if o.type == "MESH" else None
        if attr is not None:
            target = B.lin(toward)[:3] if toward else None
            for d in attr.data:
                c = d.color
                if target:
                    d.color = (c[0] * k + target[0] * (1 - k), c[1] * k + target[1] * (1 - k), c[2] * k + target[2] * (1 - k), c[3])
                else:
                    d.color = (c[0] * k, c[1] * k, c[2] * k, c[3])


# --- The two pictures the battle box uses ---------------------------------------------------------------

def scene_2():
    """Eskort: five ships in a line on open sea under a cloudy sky, the middle one nearest."""
    blue_day(160, 38, 3.4, clouds=34, seed=21, cloud_y=200, cloud_z=40, spread=(260, 60, 30), size=(6, 15), high=4)
    E.sea("1e52a8", amp=0.3)
    for k, (kind, x, y, yaw) in enumerate([("brig", -24, 62, 200), ("frigate", -10, 64, 205), ("galleon", -5, 52, 222),
                                           ("fluyt", 9, 58, 262), ("corvette", 19.5, 60, 268)]):
        E.ship(kind, (x, y, 0), yaw)
        foam((x, y, 0), 6, 2.5, k, yaw, 8)
    E.camera((0, 0, 2.6), (0, 70, 10.6), 38)


def scene_5():
    """Hafen: a fleet sailing into a harbour town, seen from above and behind; red roofs crowd the
    hill beyond the shore, a castle among them."""
    sky("c8d4e2", "5a80b8", 0.75, steep=2.5)
    E.clouds(10, (0, 330, 40), (260, 30, 10), 53, colour="f4f4f4", emit=0.35, size=(5, 10))
    E.sun(-35, 42, 3.0)
    E.sea("1e52a8", amp=0.35, size=(400, 300), at=(0, 60, 0))
    E.grid(340, 170, 5, lambda x, y, r: 0.8 + max(0.0, (y + 72) * 0.12) + r.uniform(0, 0.6), col("c0aa7a", 0.9),
           at=(0, 170, -0.4), seed=51)
    B.box((340, 5, 1.6), at=(0, 86, 0.4), material=col("c8b88a", 0.9))
    rnd = random.Random(52)
    blocks = [TB.town_house(rnd) for _ in range(10)] + [TB.house(rnd, storeys=rnd.choice((2, 3))) for _ in range(16)] + \
        [TB.hall(rnd) for _ in range(3)]
    for row in range(16):
        y = 96 + row * 6.0
        x = -130.0 + rnd.uniform(0, 4)
        ground = 0.8 + max(0.0, (y - 98) * 0.12)
        while x < 130:
            if not (row in (1, 2, 3, 4) and -44 < x < -10):
                E.mesh_object(blocks[rnd.randrange(len(blocks))], (x, y + rnd.uniform(-1.2, 1.2), ground),
                              rnd.choice((0, math.pi / 2)) + rnd.uniform(-0.12, 0.12), 4.8)
            x += rnd.uniform(4.6, 6.0)
    # The castle: a long hall between towers, a keep behind.
    E.mesh_object(TB.hall(rnd, l=2.8), (-27, 106, 2.0), math.pi / 2, 9.0)
    E.mesh_object(TB.hall(rnd, l=1.6), (-27, 116, 2.8), 0.0, 9.0)
    for x in (-40, -14):
        E.mesh_object(TB.tower(rnd), (x, 105, 1.9), 0.0, 9.0)
    for d, a in ((150, 0.1), (200, 0.18)):
        E.fog(d, a, "c8d0dc", -10, 600, 140)
    for k, (kind, x, y) in enumerate([("frigate", -12, 52), ("galleon", -8, 38), ("fluyt", 1.5, 58), ("galleon", 6, 32),
                                      ("brig", 11, 50)]):
        E.ship(kind, (x, y, 0), 93 + 4 * (k % 2), scale=1.5)
        foam((x, y - 7, 0), 3, 3, 50 + k, 90, 14)
    E.camera((0, -18, 30), (0, 82, -1.7), 40)


# --- More of the kit ------------------------------------------------------------------------------------

def tint_sails(objs, colour, k=0.55):
    """The Tripo hulls' pale canvas (light, nearly grey vertex colours) mixed towards a colour."""
    target = B.lin(colour)[:3]
    for o in objs:
        attr = o.data.color_attributes.get("Color") if o.type == "MESH" else None
        if attr is None:
            continue
        for d in attr.data:
            c = d.color
            mx, mn = max(c[:3]), min(c[:3])
            if mx > 0.45 and (mx - mn) < 0.12 * mx + 0.03:
                d.color = (c[0] * (1 - k) + target[0] * k, c[1] * (1 - k) + target[1] * k, c[2] * (1 - k) + target[2] * k, c[3])


def plank_floor(x0, x1, y0, y1, z, seed, colour="5a5048", width=0.5, dark="4a4038"):
    """A quay or deck of planks along y, alternating a little in colour and height."""
    rnd = random.Random(seed)
    x = x0
    k = 0
    while x < x1:
        B.box((width * 0.96, y1 - y0, 0.1), at=(x + width / 2, (y0 + y1) / 2, z - 0.05 + rnd.uniform(-0.01, 0.01)),
              material=col(colour if k % 2 else dark, 0.85))
        x += width
        k += 1


def barrel_lying(at, r=0.42, h=1.0, turn=0.0):
    """A barrel on its side, its axis along x turned by turn degrees."""
    for o in [B.cyl(r, h, material=B.M("wood"), segs=10)] + [B.cyl(r * 1.04, 0.07, at=(0, 0, k * h), material=col("2e2620", 0.6), segs=10)
                                                             for k in (-0.34, 0.34)]:
        B.place(o, rot=(0, 90, turn), at=at)


def rail(a, b, height=1.0, step=0.32, material=None, post=0.07):
    """A balustrade from a to b: turned balusters under a hand rail, a post at either end."""
    m = material or B.M("wood_dark")
    a, b = Vector(a), Vector(b)
    n = max(1, int((b - a).length / step))
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        B.lathe([(0.06, 0.0), (0.06, 0.08), (0.035, 0.18), (0.05, 0.45), (0.03, 0.72), (0.045, 0.8), (0.045, 0.86), (0.0, 0.86)],
                material=m, segs=6, at=(p.x, p.y, p.z), name="baluster")
    d = b - a
    yaw = math.degrees(math.atan2(d.y, d.x))
    mid = (a + b) / 2
    B.box((d.length + 0.1, 0.12, 0.1), at=(mid.x, mid.y, mid.z + height - 0.05), material=m, rot=(0, 0, yaw))
    B.box((d.length + 0.1, 0.16, 0.08), at=(mid.x, mid.y, mid.z + 0.04), material=m, rot=(0, 0, yaw))
    for p in (a, b):
        B.box((0.16, 0.16, height + 0.08), at=(p.x, p.y, p.z + height / 2), material=m)


def cannon(at, yaw, length=2.0, colour="1c1c1e"):
    """A ship's gun on its truck carriage: a tapered iron barrel with rings, the carriage's cheeks and
    four small wheels."""
    m = col(colour, 0.45, metal=0.5)
    wood = col("3a2a1c", 0.8)
    objs = []
    objs.append(B.lathe([(0.0, -0.18), (0.16, -0.18), (0.2, -0.08), (0.2, 0.05), (0.17, 0.1), (0.15, length * 0.55),
                         (0.13, length * 0.9), (0.15, length * 0.93), (0.15, length), (0.0, length)], material=m, segs=10))
    objs[-1].data.transform(Matrix.Rotation(math.radians(-90), 4, "X"))
    objs.append(B.ico(0.09, at=(0, 0.25, 0), material=m, subdiv=1))
    for s in (-1, 1):
        objs.append(B.box((0.08, 1.1, 0.42), at=(s * 0.24, -0.1, -0.22), material=wood))
        for y in (-0.5, 0.35):
            objs.append(B.cyl(0.16, 0.08, at=(s * 0.3, y, -0.42), material=wood, segs=8, rot=(0, 90, 0)))
    objs.append(B.box((0.56, 0.9, 0.1), at=(0, -0.1, -0.4), material=wood))
    for o in objs:
        o.data.transform(Matrix.Translation(Vector(at) + Vector((0, 0, 0.58))) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
    return objs


# --- Pictures made in numpy for a texture (the poster) ------------------------------------------------

import numpy as np  # noqa: E402  (Blender's Python has numpy)


def np_image(name, rgba):
    """A Blender image from a float array (rows top to bottom, RGBA in sRGB)."""
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).astype(np.float32).ravel())
    img.pack()
    return img


def load_rgba(path):
    """An image file as a float array, rows top to bottom (None when it is not there)."""
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return a


def image_material(name, img, rough=0.8, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.interpolation = "Linear"
    bsdf = nt.nodes["Principled BSDF"]
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def sheet(w, h, material, nx=12, ny=16, bend=None, name="sheet"):
    """A sheet w x h in the xz plane facing -y, its middle at the origin, with UVs, each corner
    moved by bend(u, v) -> (dx, dy, dz) (u, v from 0 to 1, v up): paper that curls and waves."""
    import bmesh
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            d = bend(u, v) if bend else (0, 0, 0)
            row.append((bm.verts.new(((u - 0.5) * w + d[0], d[1], (v - 0.5) * h + d[2])), u, v))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            f = bm.faces.new([c[0] for c in q])
            for loop, c in zip(f.loops, q):
                loop[uv].uv = (c[1], c[2])
    return B.from_bmesh(bm, name, material)


def ink_portrait(size=360):
    """The object icons' Tripo pirate (tools/comfyui/icons/things/pirate.glb) drawn in ink: rendered
    from the front in a flat light, then its edges and its dark parts hatched, as alpha."""
    E.reset()
    objs = K.import_glb("tools/comfyui/icons/things/pirate.glb")
    K.fit(objs, 2.0, at=(0, 0, 0), yaw=-80)
    K.world("ffffff", 1.0)
    K.sun(-40, 40, 2.5)
    E.camera((0, -6.0, 1.0), (0, 0, 0.95), 50)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.view_settings.view_transform = "Standard"
    tmp = os.path.join(OUT, "mission_6_face.png")
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    a = load_rgba(tmp)
    lum = a[..., :3] @ np.float32([0.3, 0.59, 0.11])
    alpha = a[..., 3]

    def grad(x):
        gx = np.zeros_like(x)
        gy = np.zeros_like(x)
        gx[:, 1:-1] = x[:, 2:] - x[:, :-2]
        gy[1:-1] = x[2:] - x[:-2]
        return np.sqrt(gx * gx + gy * gy)
    edge = np.clip(grad(lum) * 3.2 + grad(alpha) * 1.5, 0, 1)
    yy, xx = np.mgrid[0:size, 0:size]
    hatch = (((xx + yy) % 7) < 2) & (lum < 0.42)
    cross = (((xx - yy) % 7) < 2) & (lum < 0.22)
    ink = np.maximum(edge, np.maximum(hatch, cross) * 0.85) * (alpha > 0.5)
    return np.clip(ink, 0, 1)


def poster_image(ink, w=440, h=600, seed=6, lines=6):
    """A wanted poster: aged paper darker at its edges, the face in ink in its upper part and lines of
    writing under it."""
    rnd = np.random.RandomState(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    burn = np.clip(1 - edge / 42, 0, 1) ** 1.6
    blotch = cv_blur(rnd.rand(h // 20 + 2, w // 20 + 2).astype(np.float32), h, w)
    paper = np.float32([0.93, 0.82, 0.55])[None, None] * (1 - 0.1 * blotch[..., None])
    paper = paper * (1 - 0.55 * burn[..., None]) + np.float32([0.42, 0.26, 0.1])[None, None] * 0.55 * burn[..., None]
    ink_col = np.float32([0.2, 0.13, 0.08])
    out = paper.copy()
    ys, xs = np.nonzero(ink > 0.2)
    ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = int(w * 0.82)
    kh = min(int(h * 0.6), int(k * ink.shape[0] / ink.shape[1]))
    k = int(kh * ink.shape[1] / ink.shape[0])
    face = resize_nearest(ink, k, kh)
    y0, x0 = int(h * 0.08), (w - k) // 2
    region = out[y0:y0 + kh, x0:x0 + k]
    region[:] = region * (1 - face[..., None]) + ink_col * face[..., None]
    for j in range(lines):
        y = int(h * 0.7) + j * int(h * 0.045)
        x = int(w * 0.1)
        end = int(w * (0.9 if j < lines - 1 else 0.6))
        while x < end:
            word = rnd.randint(14, 46)
            out[y:y + 4, x:min(end, x + word)] = ink_col
            x += word + rnd.randint(6, 12)
    return np.dstack([out, np.ones((h, w), np.float32)])


def resize_nearest(a, w, h):
    ys = (np.arange(h) * a.shape[0] / h).astype(int)
    xs = (np.arange(w) * a.shape[1] / w).astype(int)
    return a[ys][:, xs]


def cv_blur(small, h, w):
    """A coarse random field brought up to h x w by bilinear steps (soft blotches)."""
    sh, sw = small.shape
    y = np.linspace(0, sh - 1.001, h)
    x = np.linspace(0, sw - 1.001, w)
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None], (x - x0)[None, :]
    a = small[y0][:, x0]
    b = small[y0][:, x0 + 1]
    c = small[y0 + 1][:, x0]
    d = small[y0 + 1][:, x0 + 1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def scaffold(x0, x1, y, z0, z1, seed, step=1.6, lift=1.8, colour="a86a30", depth=1.0):
    """A timber scaffold: standards every step, ledgers every lift, a cross brace in each bay, two
    rows deep."""
    rnd = random.Random(seed)
    m = col(colour, 0.8)
    xs = [x0 + k * step for k in range(int((x1 - x0) / step) + 1)]
    for yy in (y, y + depth):
        for x in xs:
            top = z1 + rnd.uniform(-0.6, 0.8)
            B.box((0.14, 0.14, top - z0), at=(x, yy, (z0 + top) / 2), material=m)
        z = z0 + lift
        while z < z1:
            B.box((xs[-1] - xs[0] + 0.3, 0.12, 0.12), at=((xs[0] + xs[-1]) / 2, yy, z), material=m)
            z += lift
        for a, b in zip(xs, xs[1:]):
            z = z0
            while z + lift <= z1 + 0.01:
                B.tube([(a, yy - 0.05, z), (b, yy - 0.05, z + lift)], 0.06, m, segs=4)
                z += lift
    for x in xs:
        z = z0 + lift
        while z < z1:
            B.box((0.1, depth, 0.1), at=(x, y + depth / 2, z), material=m)
            z += lift


def tower(at, r, h, stone, crenels=True):
    x, y, z = at
    B.cyl(r, h, at=(x, y, z + h / 2), material=stone, segs=12)
    if crenels:
        B.cyl(r * 1.08, 0.6, at=(x, y, z + h + 0.3), material=stone, segs=12)
        for k in range(12):
            if k % 2:
                continue
            a = math.radians(k * 30)
            B.box((0.9, 0.7, 0.9), at=(x + r * 1.02 * math.cos(a), y + r * 1.02 * math.sin(a), z + h + 1.05), material=stone,
                  rot=(0, 0, k * 30))


def streaks(n, seed, colour="2a0c08", y=220.0):
    """Long dark bands of cloud across a sunset sky: flattened faceted lumps strung out sideways."""
    rnd = random.Random(seed)
    m = col(colour, 1.0)
    for _ in range(n):
        c = Vector((rnd.uniform(-160, 160), y + rnd.uniform(-30, 30), rnd.uniform(45, 130)))
        for k in range(rnd.randint(3, 6)):
            o = B.ico(rnd.uniform(4, 7), material=m, subdiv=1, name="streak")
            B.place(o, scale=(rnd.uniform(3.0, 5.0), 1.0, rnd.uniform(0.12, 0.22)), rot=(0, rnd.uniform(-4, 4), 0),
                    at=c + Vector((k * rnd.uniform(14, 24), rnd.uniform(-4, 4), rnd.uniform(-3, 3))))


SCENES = {"people": scene_people, "2": scene_2, "5": scene_5}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    OUT = os.path.abspath(argv[0])
    os.makedirs(OUT, exist_ok=True)
    for name in argv[1:] or SCENES:
        E.reset()
        SCENES[name]()
        render(os.path.join(OUT, "mission_%s.png" % name))
