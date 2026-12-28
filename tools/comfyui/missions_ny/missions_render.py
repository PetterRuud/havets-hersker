"""The mission letter's pictures (GMPICS, assets/map/mission_pictures.png, 21 of 240 x 144, 7 to a row) drawn
again as low-poly scenes in Blender for Grafikk: ny, each after the original's subject and composition, with
the battle box's scene kit (tools/comfyui/battle/boards/events_render.py: sky, sun, sea, clouds, smoke, walls,
rubble, barrels, crates) so the two sets read as one: the harbor's Tripo hulls, the object icons' Tripo props
and the town views' buildings. The eleven with people and fire are painted (missions_paint.py): 3, 6, 7, 8, 9,
14 and 17 to 21.

    Blender -b -P tools/comfyui/missions_ny/missions_render.py -- OUTDIR [N ...]

writes OUTDIR/mission_<n>.png (n the picture number, 1 to 21, frame + 1 as the keyword table has it)
at four times the original's size (960 x 576); missions_sheet.py lays them into
assets/map/ny/x4/mission_pictures.jpg. MISSIONS_SAMPLES and MISSIONS_SCALE override the samples and
the size for a quick look. The kit here also serves missions_sent.py (what the painter is shown), the news films and
the battle box. The pictures by keyword (mission_board.gd PICTURES):

 1 ware          goods on a ship's deck: barrels and crates in the shade of the mast, the rail and
                 the shrouds, the stern house on the right, a bright sky beyond
 2 eskort        five ships in a line on open sea under a cloudy sky
 4 flotte        a galleon close on either side, three ships far off between them
 5 hafen         a fleet sailing into a harbour town, red roofs up the hill, a castle
10 dokument      a sealed scroll, an inkwell and quill, rolled papers and a chart on a table
11 geld          silver and gold coins strewn on a table, a stack, an open chest full of them
12 schatz        a treasure room: paintings in gilt frames, a marble bust, a shield, a helmet, chests,
                 scrolls, a ship model
13 schiff        one ship under full sail on the open sea
15 ausbau        a fort going up on a dark hill, scaffolds round its towers, a stormy sky
16 gebaeude      tall houses under red roofs on green land, smoke from the chimneys, a tower behind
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
import build_battle as BB  # noqa: E402
import town_buildings as TB  # noqa: E402
import people as P  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/book_ny"))
import book_render as K  # noqa: E402  (the book's slip under a hull, its round keep, the GLB fit)

W, H = 960, 576
OUT = os.path.join(HERE, "render")  # where a picture finds the renders it reuses (the paintings, the poster's face)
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


def ship_bounds(objs):
    pts = [v.co for o in objs for v in o.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


# --- The pictures ----------------------------------------------------------------------------------

def scene_2():
    """Eskort: five ships in a line on open sea under a cloudy sky, the middle one nearest."""
    blue_day(160, 38, 3.4, clouds=34, seed=21, cloud_y=200, cloud_z=40, spread=(260, 60, 30), size=(6, 15), high=4)
    E.sea("1e52a8", amp=0.3)
    for k, (kind, x, y, yaw) in enumerate([("brig", -24, 62, 200), ("frigate", -10, 64, 205), ("galleon", -5, 52, 222),
                                           ("fluyt", 9, 58, 262), ("corvette", 19.5, 60, 268)]):
        E.ship(kind, (x, y, 0), yaw)
        foam((x, y, 0), 6, 2.5, k, yaw, 8)
    E.camera((0, 0, 2.6), (0, 70, 10.6), 38)


def scene_4():
    """Flotte: a galleon close on the left in shadow, another close on the right showing its stern
    quarter, three ships far off on the horizon between them."""
    blue_day(120, 30, 3.6, clouds=30, seed=41, cloud_y=200, cloud_z=44, spread=(240, 50, 28))
    E.sea("1e52a8", amp=0.3)
    tint(E.ship("galleon", (-7.4, 15, 0), 248, scale=1.05), 0.45)
    E.ship("galleon", (7.6, 17, 0), 110, scale=1.1)
    for k, (kind, x) in enumerate((("frigate", -3.2), ("galleon", 0), ("fluyt", 3.2))):
        E.ship(kind, (x, 120, 0), 262 + 5 * k)
    E.camera((0, 0, 2.6), (0, 60, 9.4), 30)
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
def scene_13():
    """Schiff: one ship under full sail on the open sea, three-quarter on, its bow to the lower left."""
    blue_day(160, 35, 3.6, clouds=30, seed=131, cloud_y=180, cloud_z=40, spread=(220, 50, 30), size=(6, 14))
    E.sea("1e52a8", amp=0.3)
    E.ship("brig", (0.5, 14, 0), 218, scale=1.1)
    foam((-2.0, 12, 0), 4, 2, 132, 218, 10)
    E.camera((0, 0, 1.6), (0, 30, 5.4), 34)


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


# --- Pictures made in numpy for a texture (the poster, the chart on the table) ------------------------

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


def old_chart_image(w=640, h=480, seed=10):
    """The world's chart (assets/maps/world01.png) as an old chart: its land drawn in brown ink on
    aged paper, the coasts outlined, a grid of lines."""
    a = load_rgba(os.path.join(ROOT, "assets/maps/world01.png"))
    rgb = a[..., :3]
    land = ((rgb[..., 2] < rgb[..., 0] + 0.08) | (rgb[..., 1] > rgb[..., 2] + 0.02)).astype(np.float32)
    gx = np.zeros_like(land)
    gy = np.zeros_like(land)
    gx[:, 1:-1] = land[:, 2:] - land[:, :-2]
    gy[1:-1] = land[2:] - land[:-2]
    coast = np.clip(np.abs(gx) + np.abs(gy), 0, 1)
    rnd = np.random.RandomState(seed)
    blotch = cv_blur(rnd.rand(16, 20).astype(np.float32), a.shape[0], a.shape[1])
    paper = np.float32([0.9, 0.8, 0.58])[None, None] * (1 - 0.12 * blotch[..., None])
    out = paper * (1 - 0.25 * land[..., None]) + np.float32([0.62, 0.46, 0.26]) * 0.25 * land[..., None]
    ink = np.float32([0.25, 0.16, 0.08])
    out = out * (1 - coast[..., None]) + ink * coast[..., None]
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    grid = ((xx % 80) == 0) | ((yy % 80) == 0)
    out[grid] = out[grid] * 0.7 + ink * 0.3
    return np.dstack([out, np.ones(out.shape[:2], np.float32)])


# --- Interiors: a table, a room's light ---------------------------------------------------------------

def table(colour="7a3a1e", colour2="5a2812", size=(6, 4), seed=0):
    """A table top of reddish planks (the originals' warm wood), its grain running along x."""
    m = B.mat("table_%s" % colour, colour, col2=colour2, tex="wood", scale=1.2, rough=0.45)
    w, d = size
    n = 6
    for k in range(n):
        B.box((w, d / n * 0.98, 0.1), at=(0, -d / 2 + (k + 0.5) * d / n, -0.05), material=m)
    return m


def room_light(key_at, key_energy=120, key_colour="ffd8a8", fill="1a1410", fill_strength=0.3, size=1.5):
    w = bpy.data.worlds.new("room")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = B.lin(fill)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = fill_strength
    bpy.context.scene.world = w
    d = bpy.data.lights.new("key", "AREA")
    d.energy = key_energy
    d.size = size
    d.color = B.lin(key_colour)[:3]
    o = bpy.data.objects.new("key", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = key_at
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(key_at)).to_track_quat("-Z", "Y").to_euler()


def coin(at, r=0.06, silver=True, tilt=(0, 0), turn=0.0):
    m = col("c8ccd2", 0.25, metal=0.85) if silver else col("e0b040", 0.25, metal=0.85)
    o = B.cyl(r, r * 0.16, material=m, segs=12, name="coin")
    rim = B.torus(r * 0.8, r * 0.035, material=m, segs=12, rsegs=4, name="rim")
    rim.data.transform(Matrix.Translation((0, 0, r * 0.08)))
    for x in (o, rim):
        B.place(x, rot=(tilt[0], tilt[1], turn), at=(at[0], at[1], at[2] + r * 0.08))


def paper_roll(at, length, r, yaw=0.0, colour="d8c89c"):
    """A rolled paper lying on its side, its end showing the curl."""
    m = col(colour, 0.85)
    o = B.cyl(r, length, material=m, segs=10, name="roll")
    inner = B.cyl(r * 0.6, length + 0.01, material=col(E.B_shade(colour, 0.6), 0.9), segs=10, name="roll_in")
    for x in (o, inner):
        B.place(x, rot=(0, 90, yaw), at=(at[0], at[1], at[2] + r))


# --- The pictures, indoors and ashore ----------------------------------------------------------------------

def scene_1():
    """Ware: goods on a ship's deck by day: barrels round the foot of the mast, crates on either side,
    the rail along the ship's side with the sea and sky beyond, the shrouds going up, the stern house
    on the right; the deck and the cargo in the shade of the sails."""
    blue_day(15, 30, 2.6, clouds=26, seed=11, cloud_y=150, cloud_z=34, spread=(180, 40, 22), high=6, strength=0.6)
    E.sea("1e52a8", amp=0.25, at=(0, 200, -3.0))
    plank_floor(-14, 14, -6, 12, 0.0, 12, "5a4632", 0.45, "4a3a28")
    wood, dark = B.M("wood"), B.M("wood_dark")
    # The ship's side: a bulwark with balusters and a rail along y = 7, open to the sea beyond.
    rail((-14, 7.0, 0.3), (2.8, 7.0, 0.3), 1.0, 0.36, dark)
    B.box((17, 0.25, 0.3), at=(-5.6, 7.0, 0.15), material=dark)
    # The stern house on the right: its front with windows towards us, a rail on its roof.
    B.box((10, 5, 3.2), at=(8.2, 9.0, 1.6), material=col("4a3624", 0.8))
    for k in range(4):
        for z in (1.1, 2.3):
            B.box((0.8, 0.1, 0.7), at=(4.6 + k * 1.5, 6.45, z), material=col("1a1e26", 0.2, metal=0.3))
            B.box((0.9, 0.12, 0.08), at=(4.6 + k * 1.5, 6.42, z - 0.38), material=wood)
    rail((3.3, 6.6, 3.2), (13, 6.6, 3.2), 0.8, 0.4, dark)
    B.box((1.2, 2.0, 2.0), at=(3.2, 5.2, 1.0), material=col("4a3624", 0.8))
    # The mast, its shrouds and ratlines down to the rail, a stay to the house.
    B.cyl(0.32, 30, at=(1.6, 4.6, 15), material=wood, segs=10)
    B.cyl(0.4, 0.5, at=(1.6, 4.6, 0.25), material=dark, segs=10)
    tar = col("2a2018", 0.8)
    top = Vector((1.6, 4.8, 16))
    feet = [Vector((-6.5 + k * 1.1, 7.0, 1.3)) for k in range(6)]
    for f in feet:
        B.tube([tuple(f), tuple(top)], 0.035, tar, segs=4)
    for k in range(1, 14):
        t = k / 15
        a = feet[0].lerp(top, t)
        b = feet[-1].lerp(top, t)
        B.tube([tuple(a), tuple(b)], 0.02, tar, segs=4)
    for f in (Vector((9, 7.5, 3.4)), Vector((12, 8.0, 3.4))):
        B.tube([tuple(f), (1.6, 4.8, 12)], 0.03, tar, segs=4)
    # A yard and its sail over the top left, casting the shade.
    B.cyl(0.18, 16, at=(1.6, 4.0, 13.5), material=wood, segs=8, rot=(0, 90, 6))
    sail = BB.cloth(12, 5.5, 1.2, 0.6, col("e8e2d0", 0.9), bend=0.4)
    sail.data.transform(Matrix.Translation((-10.4, 3.8, 13.5)))
    # The cargo: barrels round the mast, crates on either side.
    for at in ((0.2, 3.2, 0.55), (1.2, 2.9, 0.55), (2.4, 3.0, 0.55), (0.8, 4.1, 0.55), (2.6, 4.2, 0.55), (0.9, 3.3, 1.66),
               (2.1, 3.6, 1.66), (1.5, 2.1, 0.55)):
        E.barrel(at, 0.48, 1.1)
    for at, sz, t in (((-3.2, 3.6, 0), 1.1, 10), ((-2.0, 3.2, 0), 1.0, -6), ((-2.7, 3.4, 1.1), 0.9, 20), ((-4.4, 4.4, 0), 1.0, 30),
                      ((4.6, 3.2, 0), 1.2, -12), ((5.6, 4.4, 0), 1.0, 8), ((4.8, 3.4, 1.2), 0.9, 4), ((0.6, 1.0, 0), 1.3, 25)):
        E.crate(at, sz, math.radians(t))
    E.camera((0.9, -3.4, 1.75), (1.4, 10, 2.4), 30)


def scene_10():
    """Dokument: a scroll sealed with red wax lying across a table, an inkwell with its quill behind,
    rolled papers at the back, an old chart spread out on the right."""
    room_light((-1.6, -1.2, 2.4), 260, "ffd4a0", "2a1a10", 0.35, 1.2)
    table()
    chart = image_material("chart", np_image("chart", old_chart_image()), 0.85)
    sheet(1.6, 1.2, chart, 10, 8, lambda u, v: (0, 0.012 * math.sin(u * 9) + 0.04 * max(0, 0.15 - u) / 0.15, 0), "chart")
    bpy.data.objects["chart"].data.transform(Matrix.Translation((0.75, 0.25, 0.012)) @ Matrix.Rotation(math.radians(-90), 4, "X") @
                                            Matrix.Rotation(math.radians(8), 4, "Y"))
    scroll = K.import_glb("tools/comfyui/icons/things/scroll.glb")
    K.fit(scroll, 1.05, at=(-0.05, -0.12, 0.0), yaw=152)
    well = K.import_glb("tools/comfyui/chart_sides/models/inkwell.glb")
    import bmesh
    for o in well:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        tray = [f for f in bm.faces if f.calc_center_median().z < 0.098]
        bmesh.ops.delete(bm, geom=tray, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    K.fit(well, 0.5, at=(0.05, 0.62, 0.0), yaw=-30)
    for at, length, r, yaw in (((-0.9, 0.75, 0), 1.4, 0.075, 4), ((-0.8, 0.95, 0), 1.3, 0.07, -3), ((-0.85, 0.85, 0.14), 1.2, 0.065, 2)):
        paper_roll(at, length, r, yaw)
    E.camera((-0.1, -1.35, 0.95), (0.05, 0.25, 0.0), 40)


def scene_11():
    """Geld: silver and gold coins strewn over a table, a stack of them, an open chest full of coins
    on the right, rolled papers at the back."""
    room_light((-1.2, -0.8, 2.2), 200, "ffd8b0", "1a120c", 0.3, 1.0)
    table()
    rnd = random.Random(11)
    for k in range(46):
        x, y = rnd.uniform(-0.95, 0.35), rnd.uniform(-0.6, 0.35)
        coin((x, y, 0), 0.055, silver=rnd.random() < 0.7, tilt=(rnd.uniform(-6, 6), rnd.uniform(-6, 6)), turn=rnd.uniform(0, 90))
    for k in range(13):
        coin((-0.22 + rnd.uniform(-0.006, 0.006), 0.02 + rnd.uniform(-0.006, 0.006), k * 0.0185), 0.055, silver=k % 3 != 0)
    for k in range(6):
        coin((0.02 + rnd.uniform(-0.006, 0.006), -0.12, k * 0.0185), 0.055, silver=True)
    chest = K.import_glb("tools/comfyui/icons/things/treasure.glb")
    K.fit(chest, 0.85, at=(0.72, 0.18, 0.0), yaw=-150)
    for at, length, r, yaw in (((-0.95, 0.75, 0), 1.3, 0.07, 6), ((-0.9, 0.92, 0), 1.2, 0.065, -2)):
        paper_roll(at, length, r, yaw)
    E.camera((-0.12, -1.05, 0.82), (0.02, 0.18, 0.0), 40)


def scene_12():
    """Schatz: a treasure room in the dark: a painting in a gilt frame leaning on the left, another
    behind on the right, a marble bust on its column, a shield, a helmet with crossed swords, chests,
    a bundle of scrolls and a ship's model, a carpet on the floor."""
    room_light((-2.5, -2.0, 3.6), 200, "ffd0a0", "0c0a0e", 0.1, 1.4)
    E.point_light((2.5, 1.5, 2.5), 40, "a8c0ff", 1.0)
    floor = B.mat("treasure_floor", "5a2a18", col2="4a2010", tex="wood", scale=0.8, rough=0.5)
    B.box((12, 12, 0.1), at=(0, 2, -0.05), material=floor)
    B.box((12, 0.2, 6), at=(0, 4.2, 3), material=col("1a1412", 0.9))
    gold = col("c89a3c", 0.3, metal=0.8)

    def painting(at, w, h, tilt, yaw, picture, darken=1.0):
        frame_w = 0.12
        pic = load_rgba(os.path.join(OUT, picture)) if picture else None
        if pic is not None:
            pic[..., :3] *= darken
            m = image_material("painting_" + picture, np_image("canvas_" + picture, pic), 0.6)
        else:
            m = col("1a2030", 0.6)
        canvas = sheet(w, h, m, 2, 2, None, "canvas")
        parts = [canvas]
        for x, z, sw, sh in ((0, h / 2 + frame_w / 2, w + 2 * frame_w, frame_w), (0, -h / 2 - frame_w / 2, w + 2 * frame_w, frame_w),
                             (-w / 2 - frame_w / 2, 0, frame_w, h), (w / 2 + frame_w / 2, 0, frame_w, h)):
            parts.append(B.box((sw, 0.08, sh), at=(x, 0.02, z), material=gold, bevel=0.02))
        for o in parts:
            o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X") @
                             Matrix.Translation((0, 0, h / 2 + frame_w)))
    painting(Vector((-1.55, 1.0, 0)), 1.5, 1.95, -14, 22, "mission_3.png", 0.55)
    painting(Vector((0.85, 3.6, 0.0)), 1.1, 1.3, -6, -4, "mission_16.png", 0.75)
    # The bust on its column.
    B.lathe([(0.24, 0.0), (0.24, 0.12), (0.17, 0.18), (0.14, 0.3), (0.13, 1.0), (0.18, 1.06), (0.22, 1.12), (0.22, 1.2), (0.0, 1.2)],
            material=col("d8d4cc", 0.35), segs=10, at=(0.05, 2.1, 0))
    bust = K.import_glb("tools/comfyui/icons/things/ambassador.glb")
    for o in bust:
        o.data.materials.clear()
        o.data.materials.append(col("e4e0d8", 0.3))
    K.fit(bust, 0.62, at=(0.05, 2.1, 1.2), yaw=-70)
    # The shield leant on the left painting, the helmet and swords on the right.
    shield = [B.cyl(0.45, 0.06, material=col("2a2420", 0.4, metal=0.6), segs=14),
              B.cyl(0.12, 0.12, at=(0, 0, 0.06), material=col("8a7a50", 0.3, metal=0.8), segs=8)]
    for k in range(10):
        a = 2 * math.pi * k / 10
        shield.append(B.ico(0.03, at=(0.36 * math.cos(a), 0.36 * math.sin(a), 0.04), material=col("a8b0b8", 0.3, metal=0.8), subdiv=1))
    for o in shield:
        o.data.transform(Matrix.Translation((-0.62, 1.45, 0.48)) @ Matrix.Rotation(math.radians(-70), 4, "X") @
                         Matrix.Rotation(math.radians(25), 4, "Y"))
    helm = K.import_glb("tools/comfyui/icons/things/weapons.glb")
    K.fit(helm, 0.75, at=(1.55, 1.15, 0.0), yaw=-120)
    big = K.import_glb("tools/comfyui/icons/things/chest.glb")
    K.fit(big, 1.0, at=(2.25, 2.55, 0.0), yaw=-125)
    left_chest = K.import_glb("tools/comfyui/icons/things/chest.glb")
    K.fit(left_chest, 0.9, at=(-2.75, 2.3, 0.0), yaw=-60)
    small = K.import_glb("tools/comfyui/icons/things/chest.glb")
    K.fit(small, 0.5, at=(0.85, 0.35, 0.0), yaw=-110)
    # The carpet, the scrolls and the ship's model.
    B.box((1.6, 1.3, 0.02), at=(1.35, 0.6, 0.01), material=B.mat("carpet", "b8a888", col2="8a7a60", tex="noise", scale=6, rough=0.9),
          rot=(0, 0, -18))
    for k in range(6):
        paper_roll((-0.15 + k * 0.1 * math.cos(0.4), -0.05 + k * 0.07, 0.0 + (k % 2) * 0.09), 0.62, 0.045, 64 + (k % 3) * 6)
    model = E.ship("galleon", (-0.65, 0.15, 0.32), 210, scale=0.06, sink=0.0)
    B.box((0.5, 0.18, 0.3), at=(-0.65, 0.15, 0.15), material=B.M("wood_dark"), rot=(0, 0, 30))
    E.camera((0.0, -2.2, 1.05), (0.1, 2.0, 0.95), 34)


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


def scene_15():
    """Ausbau: a fort going up on a dark hill under a stormy sky: round towers and curtain walls of grey
    stone, a gate, timber scaffolds round the unfinished parts."""
    sky("9aa2ae", "2a3240", 0.7, mid="5a6270")
    E.sun(150, 18, 2.2, "e0e4f0")
    E.clouds(22, (0, 160, 36), (220, 40, 20), 151, colour="5a6272", emit=0.12, size=(10, 22))
    E.clouds(10, (0, 110, 60), (160, 30, 20), 152, colour="7a8290", emit=0.15, size=(10, 22))
    hill = col("3a2e24", 0.95)
    E.grid(220, 120, 4, lambda x, y, r: max(0.0, 4.5 - (abs(x) * 0.02) ** 2 - max(0, -y) * 0.12) + r.uniform(0, 0.9), hill,
           at=(0, 30, -3.5), seed=153)
    stone = B.mat("fort_stone", "7a7a7c", col2="66666a", tex="noise", scale=1.5, rough=0.9)
    base = 1.0
    tower((-11, 30, base), 2.4, 9, stone)
    tower((-4, 32, base), 2.8, 11.5, stone)
    tower((11, 34, base), 2.6, 8.0, stone, crenels=False)
    E.wall(-9, -6, 31, 8.5, stone, 154, 1.6)
    for x0, x1, y, h, seed in ((-1.5, 9, 33, 8.0, 155), (13, 18, 35, 6.0, 156)):
        E.wall(x0, x1, y, h, stone, seed, 1.6)
    # The gate in the left wall.
    B.box((1.8, 0.4, 3.2), at=(-7.5, 30.1, base + 1.6), material=col("141210", 0.9))
    B.cyl(0.9, 0.4, at=(-7.5, 30.1, base + 3.2), material=col("141210", 0.9), segs=10, rot=(90, 0, 0))
    scaffold(-14, -9.0, 27.3, base, base + 10.5, 157)
    scaffold(-8.6, -6.6, 29.6, base, base + 9.5, 158)
    scaffold(1.0, 7.4, 31.4, base, base + 10.0, 159)
    scaffold(9.0, 14.0, 31.4, base, base + 10.5, 160)
    for k in range(5):
        B.box((0.16, 4.5, 0.16), at=(2 + k * 1.1, 29.5, base + 0.1), material=col("a86a30", 0.8), rot=(0, 0, 70 + k * 7))
    E.camera((0, -4, 1.0), (0, 30, 6.2), 34)


def scene_16():
    """Gebaeude: tall houses in yellow, green and rose under red roofs on green land, smoke from their
    chimneys, a round tower with a scaffold behind, a bright sky."""
    blue_day(-130, 34, 3.6, clouds=26, seed=161, cloud_y=170, cloud_z=40, spread=(220, 50, 24), high=7)
    grass = col("3a6a2a", 0.95)
    E.grid(300, 200, 4, lambda x, y, r: max(0.0, (y - 20) * 0.03) + r.uniform(0, 0.4), grass, at=(0, 60, -0.2), seed=162)
    rnd = random.Random(163)
    roof = (168, 40, 34)
    for (x, y, turn, wall, storeys, scale) in ((-11.5, 22, 0.15, (200, 170, 80), 3, 7.5), (-15.5, 17.5, 0.0, (204, 176, 86), 2, 6.5),
                                               (0.4, 30, 0.0, (110, 168, 164), 3, 7.0), (-4.5, 28, math.pi / 2, (100, 160, 156), 2, 6.0),
                                               (13, 23, -0.1, (210, 190, 196), 3, 7.5), (8.5, 26, math.pi / 2, (204, 184, 190), 2, 6.0)):
        m = TB.house(rnd, w=0.75, l=1.25, storeys=storeys, pitch=math.radians(45), timbered=False, roof=roof, wall=wall)
        E.mesh_object(m, (x, y, 0.0), turn + math.pi / 2, scale)
    tower((7.0, 48, 0.6), 2.0, 8, B.mat("tower_stone", "8a8680", col2="76726c", tex="noise", scale=1.5, rough=0.9))
    scaffold(9.0, 11.0, 47.0, 0.6, 8.0, 164, step=1.0, lift=1.4)
    for at, seed in (((-10.6, 21.6, 9.4), 165), ((1.6, 30.4, 9.0), 166), ((14.2, 23.2, 9.4), 167)):
        E.smoke(at, 6, seed, colour="c8c4bc", size=0.5, rise=6, lean=(2.5, 1))
    E.camera((0, -18, 3.2), (0, 30, 5.0), 34)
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


SCENES = {"people": scene_people, 1: scene_1, 2: scene_2, 4: scene_4, 5: scene_5, 10: scene_10, 11: scene_11, 12: scene_12, 13: scene_13,
          15: scene_15, 16: scene_16}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    OUT = os.path.abspath(out_dir)
    wanted = argv[1:] or [str(n) for n in SCENES if n != "people"]
    # The treasure room hangs pictures 3 and 16 as its paintings: render it after them.
    if "12" in wanted:
        wanted = [w for w in wanted if w != "12"] + ["12"]
    os.makedirs(out_dir, exist_ok=True)
    for name in wanted:
        if name not in SCENES and not name.isdigit():
            continue
        fn = SCENES.get(name) or SCENES.get(int(name))
        if fn is None:
            print("NO SCENE", name)
            continue
        E.reset()
        fn()
        render(os.path.join(out_dir, "mission_%s.png" % name))
