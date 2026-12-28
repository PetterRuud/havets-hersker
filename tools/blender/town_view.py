"""A town view built in 3D and rendered to a picture (the test of 2026-12-08: the original's town
views rebuilt as low-poly scenes instead of painted pictures). The layout is the original view's own,
traced on its 640 x 480 picture (tools/comfyui/town/views/viewNN.json); the camera is the one that
picture implies (the ground's horizon at y 95, from the river's width at the near and far banks and
FUN_0007f920's lot sizes), so a point of the layout, and every lot, lands where the original has it.
The cattle, horses and round trees are Tripo models (MODELS/cow.glb, horse.glb, tree_round.glb); the
houses, churches, halls, towers and bridges are built by tools/blender/town_buildings.py; the ground,
fields, roads, water, conifers, mountains and clouds are built here. Light as the town's factory sprites
(tools/blender/factory_sprite.py): the sun from the right and a little behind.

    Blender -b -P tools/blender/town_view.py -- LAYOUT.json MODELS OUT.png [width=1600] [height=1200] [samples=64]
        [look=LOOK.json]

LOOK is a town set's look (tools/comfyui/town/looks/sS.json): the sets it is for (so the props keep
off those towns' lots), ground and water colours, the backdrop (mountains, hills, flat or none), the
share of round trees in the woods, and for set 1 a city filling the back, for set 2 the sea along the
horizon with vineyards before it. Without one the view is set 0's (and set 4's).

The picture's 4:3 middle is always the original's frame; a wider render shows more ground at the sides.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town_buildings  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
LAYOUT, MODELS, OUT = argv[:3]
opts = dict(a.split("=", 1) for a in argv[3:] if "=" in a)
WIDTH = int(opts.get("width", 1600))
HEIGHT = int(opts.get("height", 1200))
SAMPLES = int(opts.get("samples", 64))
L = json.load(open(LAYOUT))
LOOK = json.load(open(opts["look"])) if "look" in opts else {}
if "sets" in LOOK:
    _ground_number = L["lot_towns"][0] % 10
    L["lot_towns"] = [10 * s_ + _ground_number for s_ in LOOK["sets"]]


def blob(cx, cy, rx, ry):
    """An irregular patch round (cx, cy) in the picture, rx by ry across its middle: a polygon whose
    radius wanders smoothly (the same patch every render)."""
    r = random.Random(int(cx * 7919 + cy * 104729 + rx * 31))
    terms = [(r.uniform(0.08, 0.2), k, r.uniform(0, math.tau)) for k in (2, 3, 5)]
    points = []
    for i in range(28):
        a = math.tau * i / 28
        f = 1 + sum(amp * math.sin(k * a + ph) for amp, k, ph in terms)
        points.append([cx + math.cos(a) * rx * f, cy + math.sin(a) * ry * f])
    return points


def shapes(entry):
    """A polygon, or a {"blob": [cx, cy, rx, ry]} patch, as points."""
    return blob(*entry["blob"]) if isinstance(entry, dict) else entry


# Zones and groves may be given as patches; each patch is its own zone or grove.
L["zones"] = [[name, shapes(poly)] for name, poly in L["zones"]]
L["groves"] = [[shapes(poly), density, kind] for poly, density, kind in L["groves"]]

CAM_H = 10.0
PITCH = math.radians(14.0)
VFOV = math.radians(45.0)
F = 240.0 / math.tan(VFOV / 2)
FWD = np.array([0.0, math.cos(PITCH), -math.sin(PITCH)])
UP = np.array([0.0, math.sin(PITCH), math.cos(PITCH)])
RIGHT = np.array([1.0, 0.0, 0.0])

COLOURS = {
    "tan": (206, 172, 108), "olive": (174, 156, 92), "far": (150, 140, 90), "plough": (118, 86, 56),
    "plough2": (146, 110, 72), "pale": (216, 194, 144), "field": (150, 122, 78), "crop": (84, 122, 56), "meadow": (92, 156, 64), "dirt": (118, 92, 66), "bank": (88, 146, 70),
    "road": (138, 128, 112), "water": (78, 128, 166), "pond": (70, 116, 150), "forest": (66, 96, 56),
    "conifer": (52, 104, 62), "conifer2": (70, 120, 60), "round": (92, 140, 64), "trunk": (96, 70, 48),
    "rock": (124, 128, 110), "rock2": (104, 110, 96), "snow": (226, 230, 236), "slope": (110, 120, 84),
    "cloud": (246, 248, 252), "chicken": (240, 236, 226), "fence": (110, 82, 58),
}
COLOURS.update({k: tuple(v) for k, v in LOOK.get("colours", {}).items()})
COLOURS.setdefault("sea", (52, 136, 172))
COLOURS.setdefault("sand", (222, 200, 150))
COLOURS.setdefault("vine", (66, 112, 46))
COLOURS.setdefault("hill", (70, 104, 60))
COLOURS.setdefault("hill2", (88, 120, 66))
BACKDROP = LOOK.get("backdrop", "mountains")
ROUND_SHARE = float(LOOK.get("round_share", 0.22))
# The woods as thick as the original's: a layout's forest and grove densities times these (a grove
# of conifers is a wood, as dense as the forest; one of round trees stands scattered in a field).
FOREST_THICK = float(LOOK.get("forest_thick", 5.0))
GROVE_THICK = float(LOOK.get("grove_thick", 6.0))
ROUND_GROVE_THICK = float(LOOK.get("round_grove_thick", 2.0))
# Set 6's open ground is dotted with bushes and small trees: how many per 100 picture pixels (of a
# tree 10 pixels across, as plant counts).
SCRUB = float(LOOK.get("scrub", 0.0))
SEA_BELOW = float(LOOK.get("sea_below", -1))
CITY = LOOK.get("city")


def linear(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ground(x, y, z=0.0):
    """Picture point(s) to the ground plane at height z (world, metres-ish)."""
    x = np.asarray(x, np.float64)
    y = np.asarray(y, np.float64)
    ray = RIGHT * ((x - 320) / F)[..., None] + FWD + UP * ((240 - y) / F)[..., None]
    t = (z - CAM_H) / ray[..., 2]
    return np.array([0.0, 0.0, CAM_H]) + ray * t[..., None]


def picture_of(w):
    """A ground point back to the picture."""
    v = np.asarray(w, np.float64) - np.array([0.0, 0.0, CAM_H])
    depth = v @ FWD
    return 320 + (v @ RIGHT) / depth * F, 240 - (v @ UP) / depth * F


def height(X, Y):
    """The ground's gentle swell, so the facets catch the light differently."""
    X = np.asarray(X)
    Y = np.asarray(Y)
    return 0.0035 * Y * (0.5 + 0.25 * np.sin(1.7 * X + 0.31 * Y) + 0.25 * np.sin(0.93 * X - 1.27 * Y + 1.0))


def inside(px, py, poly):
    poly = np.asarray(poly, np.float64)
    res = np.zeros(np.shape(px), bool)
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    for a, b, c, d in zip(x0, y0, x1, y1):
        res ^= ((b > py) != (d > py)) & (px < (c - a) * (py - b) / (d - b + 1e-12) + a)
    return res


def smooth(points, step=3.0):
    """A Catmull-Rom line through the picture points, sampled about every `step` picture pixels."""
    p = [np.array(q, np.float64) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int(np.linalg.norm(c - b) / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return np.array(out)


# --- Scene ---------------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rng = random.Random(1540)


def flat_material(name="flat"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
    return m


def mesh_object(name, verts, faces, colours):
    """A flat-shaded mesh, one colour per face (linear RGB, 0-1)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    data = np.repeat(np.asarray(colours, np.float32), [len(f) for f in faces], axis=0)
    rgba = np.concatenate([data, np.ones((len(data), 1), np.float32)], axis=1)
    col.data.foreach_set("color", rgba.ravel())
    me.materials.append(flat_material())
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def jitter(name, n, amount=0.05):
    base = linear(COLOURS[name])
    return np.clip(base[None, :] * (1 + np.array([rng.uniform(-amount, amount) for _ in range(n)]))[:, None], 0, 1)


# --- Ground: a grid in the picture's own space, so the facets are one size on the screen ----------
xs = np.arange(-700, 1341, 8.0)
ys = np.concatenate([np.arange(112, 200, 4.0), np.arange(200, 524, 6.0)])
gx, gy = np.meshgrid(xs, ys)
jx = gx + np.array([[rng.uniform(-2.5, 2.5) for _ in xs] for _ in ys])
jy = gy + np.array([[rng.uniform(-1.5, 1.5) for _ in xs] for _ in ys])
world = ground(jx, jy)
world[..., 2] = height(world[..., 0], world[..., 1]) + np.array([[rng.uniform(0, 0.0015) for _ in xs] for _ in ys]) * world[..., 1]
if SEA_BELOW > 0:
    # The sea lies flat; the land rises a little from its shore.
    world[..., 2] = np.where(jy < SEA_BELOW, -0.05, world[..., 2] * np.clip((jy - SEA_BELOW) / 25.0, 0, 1))
rows, cols = gx.shape
verts = world.reshape(-1, 3)
faces = []
centres = []
for r in range(rows - 1):
    for c in range(cols - 1):
        a, b, d, e = r * cols + c, r * cols + c + 1, (r + 1) * cols + c, (r + 1) * cols + c + 1
        tris = [(a, d, b), (b, d, e)] if (r + c) % 2 == 0 else [(a, d, e), (a, e, b)]
        for t in tris:
            faces.append(t)
            centres.append(((jx.flat[t[0]] + jx.flat[t[1]] + jx.flat[t[2]]) / 3, (jy.flat[t[0]] + jy.flat[t[1]] + jy.flat[t[2]]) / 3))
centres = np.array(centres)
kind = np.full(len(faces), "tan", dtype=object)
for name, poly in L["zones"]:
    kind[inside(centres[:, 0], centres[:, 1], poly)] = name
forest_poly = L["forest"][0]
kind[inside(centres[:, 0], centres[:, 1], forest_poly)] = "forest"
if SEA_BELOW > 0:
    kind[centres[:, 1] < SEA_BELOW + 5] = "sand"
    kind[centres[:, 1] < SEA_BELOW] = "sea"
if CITY:
    kind[inside(centres[:, 0], centres[:, 1], forest_poly)] = "far"
# The river's banks: faces near its line, green. A ground without a river (6 to 9) gets none.
RIVER = L.get("river", {"width": 0.0, "line": []})
if RIVER["line"]:
    river_line = smooth(RIVER["line"], 2.0)
    river_world = ground(river_line[:, 0], river_line[:, 1])
else:
    river_line = np.zeros((0, 2))
    river_world = np.array([[0.0, 1e6, 0.0]])
face_world = ground(centres[:, 0], centres[:, 1])


def near_line(points, line_world, reach):
    out = np.zeros(len(points), bool)
    for k in range(0, len(points), 4000):
        p = points[k:k + 4000, None, :2]
        d = np.min(np.linalg.norm(p - line_world[None, :, :2], axis=2), axis=1)
        out[k:k + 4000] = d < reach
    return out


if RIVER["line"]:
    kind[near_line(face_world, river_world, RIVER["width"] * 0.5 + 0.35)] = "bank"
cols_ = np.array([linear(COLOURS[k]) for k in kind]) * (1 + np.array([rng.uniform(-0.06, 0.06) for _ in kind]))[:, None]
mesh_object("ground", verts, faces, np.clip(cols_, 0, 1))


def strip(name, line_pic, width, colour, lift, amount=0.05):
    """A band of constant width along a picture line, on the ground."""
    pts = smooth(line_pic, 2.0)
    w = ground(pts[:, 0], pts[:, 1])
    w[:, 2] = height(w[:, 0], w[:, 1]) + lift + 0.003 * w[:, 1]
    tangent = np.gradient(w[:, :2], axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-9
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    left = w.copy()
    right = w.copy()
    left[:, :2] += normal * width / 2
    right[:, :2] -= normal * width / 2
    verts = np.concatenate([left, right])
    n = len(w)
    faces = []
    for i in range(n - 1):
        faces += [(i, i + 1, n + i), (i + 1, n + i + 1, n + i)]
    return mesh_object(name, verts, faces, jitter(colour, len(faces), amount))


if RIVER["line"]:
    strip("river_bank", RIVER["line"], RIVER["width"] + 0.5, "bank", 0.02)
    strip("river", RIVER["line"], RIVER["width"], "water", 0.035, 0.04)
for k, line in enumerate(L["roads"]):
    strip("road%d" % k, line, 0.42, "road", 0.03, 0.05)


def polygon(name, poly_pic, colour, lift, grow=1.0):
    pts = np.asarray(poly_pic, np.float64)
    w = ground(pts[:, 0], pts[:, 1])
    centre = w.mean(axis=0)
    w[:, :2] = centre[:2] + (w[:, :2] - centre[:2]) * grow
    z = float(np.max(height(w[:, 0], w[:, 1]))) + lift
    bm = bmesh.new()
    vs = [bm.verts.new((p[0], p[1], z)) for p in w]
    bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    verts = [v.co[:] for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    return mesh_object(name, verts, faces, jitter(colour, len(faces), 0.04))


if "pond" in L:
    polygon("pond_bank", L["pond"], "bank", 0.02, 1.05)
    polygon("pond", L["pond"], "pond", 0.04)

# --- Mountains, far away along the horizon: forested foothills rising to grey-green rock ----------
# The original's mountains (set 0) are grey-green to their tops, under a blue haze, without snow; a
# look may give them a snow line (snow_line, in world units of height: 28 snows the highest peaks).
SNOW_LINE = float(LOOK.get("snow_line", 1e9))
HILL_SCALE = {"mountains": 1.0, "hills": 0.6, "flat": 0.14, "none": 0.0}[BACKDROP]


def mountain_height(x, d):
    if BACKDROP in ("hills", "flat"):
        # Low rolling hills, rounder than the mountains.
        rise = min(1.0, max(0.0, (d - 150.0) / 140.0))
        return HILL_SCALE * rise * (20 + 7 * math.sin(0.006 * x + 0.8) + 5 * math.sin(0.017 * x + 2.1 + 0.01 * d) + 2 * math.sin(0.05 * x - 0.03 * d))
    rise = min(1.0, max(0.0, (d - 150.0) / 110.0)) ** 1.3
    fall = 1.0 - max(0.0, (d - 360.0) / 140.0) * 0.6
    ridge = (19 + 9 * math.sin(0.0088 * x + 1.3) + 6 * math.sin(0.023 * x + 0.4 + 0.012 * d)
             + 5 * abs(math.sin(0.051 * x + 0.031 * d)) + 3 * math.sin(0.11 * x - 0.05 * d))
    return rise * fall * ridge


mv, mf, mc = [], [], []
xs_m = np.arange(-1500, 1501, 22.0)
ds_m = np.arange(150.0, 470.0, 20.0)
for d in ds_m:
    for x in xs_m:
        xx, dd = x + rng.uniform(-7, 7), d + rng.uniform(-7, 7)
        mv.append((xx, dd, mountain_height(xx, dd) + (rng.uniform(-1.2, 1.2) if d > 160 else 0.0)))
cols_m = len(xs_m)
for i in range(len(ds_m) - 1):
    for j in range(cols_m - 1):
        a_, b_, d_, e_ = i * cols_m + j, i * cols_m + j + 1, (i + 1) * cols_m + j, (i + 1) * cols_m + j + 1
        for t in ([(a_, b_, d_), (b_, e_, d_)] if (i + j) % 2 == 0 else [(a_, b_, e_), (a_, e_, d_)]):
            mf.append(t)
            p0, p1, p2 = (np.array(mv[k]) for k in t)
            n = np.cross(p1 - p0, p2 - p0)
            n = n / (np.linalg.norm(n) + 1e-9)
            nz = abs(n[2])
            h = (p0[2] + p1[2] + p2[2]) / 3
            if BACKDROP in ("hills", "flat"):
                name = "hill" if rng.random() < 0.6 else "hill2"
            elif h > SNOW_LINE and (nz > 0.7 or rng.random() < 0.25):
                name = "snow"
            elif nz < 0.62:
                name = "rock" if rng.random() < 0.55 else "rock2"
            elif h < 5:
                name = "forest"
            elif h < 13:
                name = "slope" if rng.random() < 0.7 else "forest"
            else:
                name = "rock" if rng.random() < 0.5 else "slope"
            # Further away a little paler and bluer: the air between.
            haze = min(0.45, max(0.0, ((p0[1] + p1[1] + p2[1]) / 3 - 160.0) / 300.0 * 0.45))
            c = linear(COLOURS[name]) * (1 + rng.uniform(-0.07, 0.07))
            mc.append(c * (1 - haze) + linear((180, 196, 214)) * haze)
if BACKDROP in ("mountains", "hills", "flat"):
    mountains = mesh_object("mountains", mv, mf, np.clip(mc, 0, 1))
    # They cast no shadow: with the sun from behind, their foot's shadow drew a dark line across the forest.
    mountains.visible_shadow = False
# The ground beyond the grid, to the horizon, where no mountains stand behind it: land or the sea.
far_y = float(ground(320, 113)[1])
far_kind = "sea" if SEA_BELOW > 0 else "far"
mesh_object("beyond", [(-6000, far_y - 20, -0.06), (6000, far_y - 20, -0.06), (6000, 9000, -0.06), (-6000, 9000, -0.06)], [(0, 1, 2, 3)], [linear(COLOURS[far_kind])])

# --- Clouds: faceted, far and high ----------------------------------------------------------------
for k in range(7):
    far = rng.uniform(800, 1100)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(rng.uniform(-900, 900), far, CAM_H + far * rng.uniform(0.12, 0.17)))
    ob = bpy.context.active_object
    ob.scale = (rng.uniform(50, 110), rng.uniform(20, 40), rng.uniform(6, 12))
    me = ob.data
    col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    for li in range(len(col.data)):
        col.data[li].color = (*linear(COLOURS["cloud"]), 1.0)
    me.materials.append(flat_material())


# --- Models ---------------------------------------------------------------------------------------
def load_model(path, size, axis="footprint"):
    """A Tripo model joined into one mesh, standing on z 0, its middle at the origin, `size` across
    (its larger horizontal side) or long (axis="length"). Returns (mesh data, its long axis: x or y)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.parent = None
    ob.data.transform(ob.matrix_world)
    ob.matrix_world.identity()
    for o in new:
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o)
    co = np.array([v.co[:] for v in ob.data.vertices])
    lo, hi = co.min(0), co.max(0)
    ob.data.transform(Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    ext = hi - lo
    k = size / max(ext[0], ext[1])
    ob.data.transform(Matrix.Scale(k, 4))
    sc.collection.objects.unlink(ob)
    return ob.data, ("x" if ext[0] >= ext[1] else "y"), ext * k


def tone(data, saturation=1.0, value=1.0, hue=0.5):
    """Tones a model's texture (Tripo's colours run bright): a Hue/Saturation node before its colour."""
    for m in data.materials:
        if m is None or not m.use_nodes:
            continue
        nt_ = m.node_tree
        bsdf_ = next((n for n in nt_.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_ is None or not bsdf_.inputs["Base Color"].is_linked:
            continue
        link = bsdf_.inputs["Base Color"].links[0]
        hs = nt_.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = saturation
        hs.inputs["Value"].default_value = value
        hs.inputs["Hue"].default_value = hue
        nt_.links.new(link.from_socket, hs.inputs["Color"])
        nt_.links.new(hs.outputs["Color"], bsdf_.inputs["Base Color"])


def place(data, at, yaw, scale, name="prop"):
    ob = bpy.data.objects.new(name, data)
    ob.location = Vector(at)
    ob.rotation_euler = (0, 0, yaw)
    ob.scale = (scale, scale, scale)
    sc.collection.objects.link(ob)
    return ob


roads_world = [ground(*smooth(r, 3.0).T) for r in L["roads"]]
pond_world = ground(*np.asarray(L["pond"], np.float64).T) if "pond" in L else np.zeros((0, 3))


# The original's lots of every town that draws this view (towns.json): nothing is put on them, as
# a factory may stand there. Each keeps half its width (FUN_0007f920's size at its depth) clear.
def lot_percent(y):
    """FUN_0007f920 (Plots.lot_percent): a lot's size in percent by its picture y."""
    return 100 if y >= 350 else (1 if y <= 100 else min(100, max(1, int(int((y - 100) * 100 / 250) * 91 / 100 + 10))))


def lot_rule(y):
    """Plots.view_lot_rule: a factory's size against true perspective, half way to the original's."""
    depth = lambda at_y: float((ground(320, at_y) - np.array([0.0, 0.0, CAM_H])) @ FWD)
    return ((lot_percent(int(y)) / lot_percent(250)) / (depth(250) / depth(y))) ** 0.5


LOTS = []
FACTORIES = []
_scenes = json.load(open("src/data/towns.json"))["scenes"]
for _town in L.get("lot_towns", []):
    for _e in _scenes[_town]:
        _x, _y = float(_e[1]), float(_e[2])
        _percent = 100 if _y >= 350 else (1 if _y <= 100 else min(100, max(1, int((_y - 100) * 100 / 250 * 91 / 100 + 10))))
        _half = 63 * _percent / 100 / 2
        _a, _b = ground(_x - _half, _y), ground(_x + _half, _y)
        LOTS.append((ground(_x, _y - 54 * _percent / 100 / 3), float(np.linalg.norm((_b - _a)[:2])) / 2))
        # The factory the game may stand there (Plots.view_factory): its base middle 0.8 behind the
        # lot's point, 2 units across times its size class's scale and about 1.7 of that high; kept
        # as its box's outline in the picture and the depth of its front.
        _s = (0.72, 0.83, 0.95)[min(3, max(1, int(_e[0]))) - 1] * lot_rule(_y)
        _base = ground(_x, _y) + np.array([0.0, 0.8, 0.0])
        _corners = np.array([_base + np.array([dx * _s, dy * _s, dz * _s]) for dx in (-1, 1) for dy in (-1, 1) for dz in (0.0, 1.7)])
        _px, _py = picture_of(_corners)
        FACTORIES.append((_px.min() - 2, _py.min() - 2, _px.max() + 2, _py.max() + 2, float((_base - np.array([0.0, 0.0, CAM_H])) @ FWD) - _s))


def in_town(p):
    x_, y_ = picture_of(p)
    return any(inside(np.array([x_]), np.array([y_]), np.asarray(t[0]))[0] for t in L["towns"])


def clear_of_lots(p, margin=0.0, share=1.0):
    """Clear of every lot's middle by `share` of its half width (plus margin)."""
    q = np.asarray(p)[:2]
    return all(np.linalg.norm(q - c[:2]) > r * share + margin for c, r in LOTS)


def hides_lot(p, tall, reach):
    """Whether a thing `tall` high and `reach` from its middle to its side, standing at p, would stand
    in front of a lot's factory in the picture (the game hides a factory's pixels behind anything
    nearer, so trees and houses there would cover it)."""
    if tall <= 0:
        return False
    p = np.asarray(p, np.float64)
    corners = np.array([p + np.array([dx * reach, dy * reach, dz]) for dx in (-1, 1) for dy in (-1, 1) for dz in (0.0, tall)])
    px, py = picture_of(corners)
    near = float((p - np.array([0.0, 0.0, CAM_H])) @ FWD) - reach
    for x0, y0, x1, y1, front in FACTORIES:
        if near < front and px.max() > x0 and px.min() < x1 and py.max() > y0 and py.min() < y1:
            return True
    return False


def clear_of_ways(p, margin):
    q = np.asarray(p)[None, :2]
    if np.min(np.linalg.norm(river_world[:, :2] - q, axis=1)) < RIVER["width"] / 2 + 0.3 + margin:
        return False
    for rw in roads_world:
        if np.min(np.linalg.norm(rw[:, :2] - q, axis=1)) < 0.21 + margin:
            return False
    return True


def scatter(poly, count, min_gap, margin, tries=4000, avoid_pond=True, lots=True, tall=0.0, reach=0.3):
    """Picture-uniform points in a polygon, clear of the roads and water, at least min_gap apart; with
    `tall`, none where a thing that high (and `reach` round) would cover a lot's factory."""
    poly = np.asarray(poly, np.float64)
    lo, hi = poly.min(0), poly.max(0)
    got = []
    for _ in range(tries):
        if len(got) >= count:
            break
        x, y = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
        if not inside(np.array([x]), np.array([y]), poly)[0]:
            continue
        if avoid_pond and "pond" in L and inside(np.array([x]), np.array([y]), np.asarray(L["pond"]))[0]:
            continue
        w = ground(x, y)
        if not clear_of_ways(w, margin):
            continue
        if lots and not clear_of_lots(w, 0.1):
            continue
        if min_gap > 0 and any(np.linalg.norm(w[:2] - g[:2]) < min_gap for g in got):
            continue
        w[2] = float(height(w[0], w[1]))
        if lots and hides_lot(w, tall, reach):
            continue
        got.append(w)
    return got


def maybe_model(name, size, saturation=1.0, value=1.0, hue=0.5):
    """A Tripo prop when its file is there (MODELS/NAME.glb), else None."""
    import os
    path = f"{MODELS}/{name}.glb"
    if not os.path.exists(path):
        return None
    data, axis, ext = load_model(path, size)
    tone(data, saturation, value, hue)
    return data


def building_data(mesh, name="building"):
    """A town_buildings.Mesh as mesh data to place (its sRGB face colours made linear)."""
    ob = mesh_object(name, mesh.v, mesh.f, np.array([linear(c) for c in mesh.c]))
    sc.collection.objects.unlink(ob)
    return ob.data


_brng = random.Random(1541)
houses = [(building_data(town_buildings.house(_brng), "house"), 1.0) for _ in range(20)]
# A big town's buildings beyond the village houses: tall town houses with stepped gables, three-storey
# houses, halls and towers (town_buildings.city_set), each with its weight.
city_buildings = [(building_data(b, "house"), wt) for b, wt in town_buildings.city_set(_brng)]
church_model = building_data(town_buildings.church(_brng), "church")
cow, cow_axis, _ = load_model(f"{MODELS}/cow.glb", 0.65)
horse, _, _ = load_model(f"{MODELS}/horse.glb", 0.8)
round_tree, _, _ = load_model(f"{MODELS}/tree_round.glb", 0.95)
tone(round_tree, 1.0, 0.42)



def pick(pool):
    return rng.choices([h[0] for h in pool], [h[1] for h in pool])[0]


# A town of forty houses or more is a market town: a few of a city's buildings among its houses.
for poly, count, size in L["towns"]:
    for w in scatter(poly, count, size * 0.95, size * 0.55, tall=size * 1.7, reach=size * 0.55):
        if SEA_BELOW > 0 and picture_of(w)[1] < SEA_BELOW + 8:
            continue
        yaw = math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-14, 14))
        data = pick(city_buildings) if count >= 40 and rng.random() < 0.15 else pick(houses)
        ob = place(data, w, yaw, size * rng.uniform(0.85, 1.15), "house")
        ob.scale[2] *= rng.uniform(0.92, 1.1)

for a, b in L["bridges"]:
    A, B = ground(*a), ground(*b)
    d = B - A
    length = float(np.linalg.norm(d[:2]))
    mid = (A + B) / 2
    mid[2] = float(max(height(A[0], A[1]), height(B[0], B[1]))) + 0.02
    place(building_data(town_buildings.bridge(length * 1.04), "bridge"), mid, math.atan2(d[1], d[0]), 1.0, "bridge")

for kind_, model, herd in (("cows", cow, L.get("cows")), ("horses", horse, L.get("horses"))):
    if not herd:
        continue
    poly, count = herd
    for w in scatter(poly, count, 0.9, 0.1):
        place(model, w, rng.uniform(0, math.tau), rng.uniform(0.9, 1.1), kind_)


def tree_mesh(kind_):
    bm = bmesh.new()
    colours = []
    if kind_ == "conifer":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.07, radius2=0.07, depth=0.5, matrix=Matrix.Translation((0, 0, 0.25)))
        colours += ["trunk"] * len(bm.faces)
        for k, (r, z, hgt) in enumerate([(0.42, 0.35, 0.7), (0.34, 0.75, 0.6), (0.24, 1.12, 0.55)]):
            n0 = len(bm.faces)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=r, radius2=0.0, depth=hgt, matrix=Matrix.Translation((0, 0, z + hgt / 2)))
            colours += ["conifer" if k % 2 == 0 else "conifer2"] * (len(bm.faces) - n0)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.08, radius2=0.06, depth=0.55, matrix=Matrix.Translation((0, 0, 0.27)))
        colours += ["trunk"] * len(bm.faces)
        n0 = len(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.45, matrix=Matrix.Translation((0, 0, 0.85)))
        colours += ["round"] * (len(bm.faces) - n0)
    me = bpy.data.meshes.new("tree_" + kind_)
    bm.to_mesh(me)
    bm.free()
    verts = [v.co[:] for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    cs = np.array([linear(COLOURS[c]) * (1 + rng.uniform(-0.08, 0.08)) for c in colours])
    ob = mesh_object("tree_" + kind_, verts, faces, np.clip(cs, 0, 1))
    sc.collection.objects.unlink(ob)
    return ob.data


trees = {"conifer": tree_mesh("conifer"), "round": round_tree}
bush_model = maybe_model("bush", 0.45, 0.8, 0.7)


def vineyards(poly):
    """Rectangular vineyards over a picture polygon: rows of vines as short raised segments, each
    plot's rows one way or the other, paths between the plots."""
    pts = np.asarray(poly, np.float64)
    w = ground(pts[:, 0].clip(-700, 1300), pts[:, 1])
    lo, hi = w[:, :2].min(0), w[:, :2].max(0)
    hi[1] = min(hi[1], 150.0)
    vv, vf, vc = [], [], []
    plot = 7.0
    for px in np.arange(lo[0], hi[0], plot):
        for py in np.arange(lo[1], hi[1], plot * 0.8):
            centre = np.array([px + plot / 2, py + plot * 0.4, 0.0])
            x_, y_ = picture_of(centre)
            if not inside(np.array([x_]), np.array([y_]), pts)[0] or not clear_of_ways(centre, 1.5) or not clear_of_lots(centre, 1.0) or in_town(centre):
                continue
            if rng.random() < 0.12:
                continue
            along_x = rng.random() < 0.5
            span = plot - 1.2
            for r_ in np.arange(0.0, span, 0.8):
                for t in np.arange(0.0, span, 1.1):
                    if along_x:
                        x0, y0, x1, y1 = px + 0.6 + t, py + 0.5 + r_, px + 0.6 + min(t + 1.0, span), py + 0.5 + r_ + 0.34
                    else:
                        x0, y0, x1, y1 = px + 0.6 + r_, py + 0.5 + t, px + 0.6 + r_ + 0.34, py + 0.5 + min(t + 1.0, span * 0.8)
                    row_mid = np.array([(x0 + x1) / 2, (y0 + y1) / 2, 0.0])
                    if not clear_of_lots(row_mid, 0.3) or hides_lot(row_mid, 0.5, 0.6):
                        continue
                    z0 = float(height((x0 + x1) / 2, (y0 + y1) / 2)) + 0.01
                    h = 0.46
                    base = len(vv)
                    vv.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z0 + h), (x1, y0, z0 + h), (x1, y1, z0 + h), (x0, y1, z0 + h)])
                    for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
                        vf.append(tuple(base + k for k in f))
                        vc.append(linear(COLOURS["vine"]) * (1 + rng.uniform(-0.12, 0.08)))
    if vv:
        mesh_object("vines", vv, vf, vc)


def tree_size(w, big=1.0):
    """A tree's mean size at w: larger with distance, so the far woods do not dwindle to dots."""
    return big * 1.05 * (1 + max(0.0, float(w[1]) - 30) * 0.015)


def tree_cover(w, big=1.0):
    """How many trees a picture pixel of woods needs at w against one whose trees are 10 pixels
    across: a near tree covers more of the picture, so fewer are planted there (at most 3 times as
    many far off)."""
    depth = float((np.asarray(w) - np.array([0.0, 0.0, CAM_H])) @ FWD)
    across = 0.84 * tree_size(w, big) / max(depth, 1.0) * F
    return min(3.0, (10.0 / across) ** 2)


def orchard(poly, rows=1.5, step=1.0, size=0.56):
    """An orchard over a picture polygon: small round trees in straight rows `rows` apart, `step`
    apart along them, the rows turned its own way, clear of the roads, water, towns and lots (a
    vineyard is the same with smaller plants closer together)."""
    pts = np.asarray(poly, np.float64)
    w = ground(pts[:, 0].clip(-700, 1300), pts[:, 1])
    lo, hi = w[:, :2].min(0), w[:, :2].max(0)
    turn = rng.uniform(0, math.pi)
    c, s_ = math.cos(turn), math.sin(turn)
    mid = (lo + hi) / 2
    reach = float(np.linalg.norm(hi - lo)) / 2 + 1
    for u in np.arange(-reach, reach, rows):
        for v in np.arange(-reach, reach, step):
            p = np.array([mid[0] + u * c - v * s_, mid[1] + u * s_ + v * c, 0.0])
            x_, y_ = picture_of(p)
            if not inside(np.array([x_]), np.array([y_]), pts)[0] or in_town(p) or not clear_of_ways(p, 0.2) or not clear_of_lots(p, 0.1):
                continue
            p[2] = float(height(p[0], p[1]))
            if hides_lot(p, 1.6 * size, 0.6 * size) or rng.random() < 0.08:
                continue
            place(trees["round"], p, rng.uniform(0, math.tau), size * rng.uniform(0.9, 1.1) * (1 + max(0.0, float(p[1]) - 30) * 0.01), "tree")


def zone_at(x_, y_):
    """The ground's zone at a picture point (the last of the layout's zones holding it), else tan."""
    name = "tan"
    for zname, zpoly in L["zones"]:
        if inside(np.array([x_]), np.array([y_]), zpoly)[0]:
            name = zname
    return name


def plant(poly, density, kind_, big=1.0, where=None):
    """Trees over a picture polygon, `density` of them per 100 picture pixels where a tree is 10
    pixels across (tree_cover), so a wood covers its ground alike near and far; `where`, if given,
    a test of the picture point a tree may stand on."""
    poly = np.asarray(poly, np.float64)
    area = 0.5 * abs(np.dot(poly[:, 0], np.roll(poly[:, 1], 1)) - np.dot(poly[:, 1], np.roll(poly[:, 0], 1)))
    near_y, far_y = float(poly[:, 1].max()), float(poly[:, 1].min())
    most = max(tree_cover(ground(320, y_), big) for y_ in (near_y, far_y, (near_y + far_y) / 2))
    count = int(area * density * most / 100.0)
    for w in scatter(poly, count, 0.0, 0.15, tries=count * 6):
        if rng.random() > tree_cover(w, big) / most:
            continue
        x_, y_ = picture_of(w)
        if any(inside(np.array([x_]), np.array([y_]), np.asarray(t[0]))[0] for t in L["towns"]):
            continue
        if where is not None and not where(x_, y_):
            continue
        size = tree_size(w, big) * rng.uniform(0.8 / 1.05, 1.3 / 1.05)
        if hides_lot(w, 1.8 * size, 0.45 * size):
            # Where a tree would cover a lot's factory, a clump of low bushes keeps the wood's
            # undergrowth.
            for _ in range(3 if bush_model is not None else 0):
                bush_size = rng.uniform(1.1, 1.6) * size / 1.05
                q = w + np.array([rng.uniform(-0.5, 0.5) * size, rng.uniform(-0.5, 0.5) * size, 0.0])
                q[2] = float(height(q[0], q[1]))
                if clear_of_ways(q, 0.05) and clear_of_lots(q, 0.1) and not hides_lot(q, 0.35 * bush_size, 0.3 * bush_size):
                    place(bush_model, q, rng.uniform(0, math.tau), bush_size, "bush")
            continue
        # A forest of conifers has a round tree here and there; some conifers grow slim.
        k = kind_
        if kind_ == "conifer" and rng.random() < ROUND_SHARE:
            k = "round"
        ob = place(trees[k], w, rng.uniform(0, math.tau), size * (1.15 if k == "round" else 1.0), "tree")
        if k == "conifer" and rng.random() < 0.4:
            ob.scale = (size * 0.75, size * 0.75, size * 1.3)


if CITY:
    # Set 1: the city fills the back up to the horizon, its houses larger with distance so they reach it.
    city_poly = [[x_, 100.0 if y_ < 130 else y_] for x_, y_ in forest_poly]
    # Half of them village houses, half a city's (town houses, halls and towers), a church in a few
    # hundred.
    for w in scatter(city_poly, int(CITY.get("houses", 520)), 0.0, 0.3, tries=12000, tall=2.4, reach=0.8):
        size = 1.4 * (1 + max(0.0, float(w[1]) - 40) * 0.022) * rng.uniform(0.85, 1.15)
        if rng.random() < float(CITY.get("church_share", 0.004)):
            data, size = church_model, size * 0.85
        else:
            data = pick(city_buildings) if rng.random() < float(CITY.get("city_share", 0.5)) else pick(houses)
        place(data, w, math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-10, 10)), size, "house")
elif SEA_BELOW > 0:
    # Set 2: vineyards where set 0 has its forest, between the shore and the fields.
    vine_poly = [[x_, max(y_, SEA_BELOW + 6)] for x_, y_ in forest_poly]
    vineyards(vine_poly)
    plant(vine_poly, L["forest"][1] * 0.08, "conifer")
else:
    plant(L["forest"][0], L["forest"][1] * FOREST_THICK, "conifer")
for poly, density, kind_ in L["groves"]:
    if SEA_BELOW > 0 and kind_ == "conifer":
        # Set 2's groves are orchards and vineyards, as its original's.
        orchard(poly, *rng.choice([(1.5, 1.0, 0.56), (1.0, 0.6, 0.38)]))
        continue
    plant(poly, density * (GROVE_THICK if kind_ == "conifer" else ROUND_GROVE_THICK), kind_)
if SCRUB > 0:
    # Set 6's open ground: bushes and small round trees all over it, as its original's.
    # Not on the fields: only where the ground is grass (its zone tan, olive, meadow, far or field, all
    # grass in set 6's colours).
    open_poly = [[-700, 480], [1340, 480]] + [[x_, y_ + 6] for x_, y_ in forest_poly if y_ > 150]
    plant(open_poly, SCRUB, "round", big=0.55, where=lambda x_, y_: zone_at(x_, y_) in ("tan", "olive", "meadow", "far", "field"))
# A few round trees along the river's banks, as the user's picture has.
# river_trees: every how many of the river line's points (2 picture pixels apart) a tree may stand.
for i in range(10, len(river_line) - 10, int(L.get("river_trees", 11))):
    if rng.random() < 0.5:
        x, y = river_line[i]
        side = rng.choice([-1, 1])
        w = ground(x + side * rng.uniform(8, 14), y + rng.uniform(-3, 3))
        w[2] = float(height(w[0], w[1]))
        if clear_of_ways(w, 0.1) and clear_of_lots(w, 0.1) and not hides_lot(w, 1.4, 0.45):
            k = rng.choice(["round", "conifer"])
            place(trees[k], w, rng.uniform(0, math.tau), rng.uniform(0.8, 1.1) * (1.0 if k == "round" else 1.0), "tree")
# Rows of trees along some roads, as the user's picture has.
for r_index in L.get("tree_roads", []):
    line = smooth(L["roads"][r_index], 2.0)
    for i in range(6, len(line) - 6, 9):
        if rng.random() < 0.3:
            continue
        x, y = line[i]
        tangent = line[min(i + 1, len(line) - 1)] - line[i - 1]
        normal = np.array([-tangent[1], tangent[0]]) / (np.linalg.norm(tangent) + 1e-9)
        px = line[i] + normal * rng.choice([-1, 1]) * (4 + (y - 180) * 0.03)
        if any(inside(np.array([px[0]]), np.array([px[1]]), np.asarray(t[0]))[0] for t in L["towns"]):
            continue
        w = ground(px[0], px[1])
        w[2] = float(height(w[0], w[1]))
        if clear_of_ways(w, 0.05) and clear_of_lots(w, 0.1) and not hides_lot(w, 1.3, 0.45):
            k = "round" if rng.random() < 0.6 else "conifer"
            place(trees[k], w, rng.uniform(0, math.tau), rng.uniform(0.75, 1.0), "tree")

# Chickens: small white birds.
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.07, matrix=Matrix.Translation((0, 0, 0.07)))
me = bpy.data.meshes.new("chicken")
bm.to_mesh(me)
bm.free()
chicken = mesh_object("chicken", [v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons], jitter("chicken", len(me.polygons), 0.03))
bpy.data.meshes.remove(me)
sc.collection.objects.unlink(chicken)
for w in (scatter(L["chickens"][0], L["chickens"][1], 0.15, 0.1) if "chickens" in L else []):
    place(chicken.data, w, 0, 1.0, "chicken")

# A fence round the horses' paddock.
fv, ff, fc = [], [], []
# horse_fence false: the horses graze free, as on ground 5.
pad = ground(*np.asarray(L["horses"][0], np.float64).T) if "horses" in L and L.get("horse_fence", True) else np.zeros((0, 3))
for i in range(len(pad)):
    a, b = pad[i], pad[(i + 1) % len(pad)]
    n = max(2, int(np.linalg.norm((b - a)[:2]) / 0.6))
    for k in range(n + 1):
        p = a + (b - a) * k / n
        z0 = float(height(p[0], p[1]))
        base = len(fv)
        s = 0.03
        fv += [(p[0] - s, p[1] - s, z0), (p[0] + s, p[1] - s, z0), (p[0] + s, p[1] + s, z0), (p[0] - s, p[1] + s, z0),
               (p[0] - s, p[1] - s, z0 + 0.42), (p[0] + s, p[1] - s, z0 + 0.42), (p[0] + s, p[1] + s, z0 + 0.42), (p[0] - s, p[1] + s, z0 + 0.42)]
        for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
            ff.append(tuple(base + i_ for i_ in f))
            fc.append(linear(COLOURS["fence"]))
    for rail_z in (0.18, 0.36):
        za, zb = float(height(a[0], a[1])) + rail_z, float(height(b[0], b[1])) + rail_z
        base = len(fv)
        fv += [(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + 0.04), (a[0], a[1], za + 0.04)]
        ff.append((base, base + 1, base + 2, base + 3))
        fc.append(linear(COLOURS["fence"]))
if fv:
    mesh_object("fence", fv, ff, fc)


# --- Details: fences along the roads, furrows, reeds, rocks, people and the props ------------------
def along(line_world, step):
    """Points every `step` along a world polyline, with their direction."""
    out = []
    acc = 0.0
    for i in range(1, len(line_world)):
        a, b = line_world[i - 1], line_world[i]
        seg = np.linalg.norm((b - a)[:2])
        while acc <= seg and seg > 0:
            t = acc / seg
            d = (b - a)[:2] / seg
            out.append((a + (b - a) * t, d))
            acc += step
        acc -= seg
    return out


def near_bridge(p, reach=1.2):
    for a, b in L["bridges"]:
        A, B = ground(*a), ground(*b)
        if np.linalg.norm(((A + B) / 2 - p)[:2]) < np.linalg.norm((B - A)[:2]) / 2 + reach:
            return True
    return False


# Fences on one side of some roads, as the original's roads have, with a gap here and there.
fv, ff, fc = [], [], []
fence_col = linear(COLOURS["fence"])


def post(p, h=0.36):
    z0 = float(height(p[0], p[1])) + 0.02
    base = len(fv)
    s_ = 0.03
    fv.extend([(p[0] - s_, p[1] - s_, z0), (p[0] + s_, p[1] - s_, z0), (p[0] + s_, p[1] + s_, z0), (p[0] - s_, p[1] + s_, z0),
               (p[0] - s_, p[1] - s_, z0 + h), (p[0] + s_, p[1] - s_, z0 + h), (p[0] + s_, p[1] + s_, z0 + h), (p[0] - s_, p[1] + s_, z0 + h)])
    for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
        ff.append(tuple(base + k for k in f))
        fc.append(fence_col * (1 + rng.uniform(-0.1, 0.1)))


def rail(a, b, zoff):
    za, zb = float(height(a[0], a[1])) + zoff, float(height(b[0], b[1])) + zoff
    base = len(fv)
    fv.extend([(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + 0.035), (a[0], a[1], za + 0.035)])
    ff.append((base, base + 1, base + 2, base + 3))
    fc.append(fence_col)


for r_index, side in L.get("fence_roads", []):
    line = ground(*smooth(L["roads"][r_index], 2.0).T)
    last = None
    for p, d in along(line, 0.75):
        normal = np.array([-d[1], d[0], 0.0])
        q = p + normal * side * 0.38
        if near_bridge(q) or in_town(q) or rng.random() < 0.06:
            last = None
            continue
        post(q)
        if last is not None:
            rail(last, q, 0.14)
            rail(last, q, 0.29)
        last = q
# Fences along given picture lines (round a paddock, a field's edge).
for line_pic in L.get("fences", []):
    last = None
    for p, d in along(ground(*smooth(line_pic, 2.0).T), 0.75):
        if near_bridge(p, 0.2):
            last = None
            continue
        post(p)
        if last is not None:
            rail(last, p, 0.14)
            rail(last, p, 0.29)
        last = p
if fv:
    mesh_object("road_fences", fv, ff, fc)

# Rows of trees along given picture lines (a field's edge): [[points], kind, spacing in world units].
for line_pic, kind_line, step in L.get("tree_lines", []):
    for p, d in along(ground(*smooth(line_pic, 2.0).T), step):
        q = p + np.array([rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.0])
        if clear_of_ways(q, 0.05) and clear_of_lots(q) and not in_town(q):
            q[2] = float(height(q[0], q[1]))
            place(trees[kind_line], q, rng.uniform(0, math.tau), rng.uniform(0.85, 1.15), "tree")
# Furrows across the ploughed fields: darker lines, each field its own way.
for k, (name, poly) in enumerate(L["zones"]):
    if not name.startswith(("plough", "crop")):
        continue
    pts = np.asarray(poly, np.float64)
    w = ground(pts[:, 0].clip(-700, 1300), pts[:, 1])
    lo, hi = w[:, :2].min(0), w[:, :2].max(0)
    angle = rng.uniform(0, math.pi)
    d = np.array([math.cos(angle), math.sin(angle)])
    n = np.array([-d[1], d[0]])
    span = np.linalg.norm(hi - lo)
    centre = (lo + hi) / 2
    for off in np.arange(-span / 2, span / 2, 0.55):
        run = []
        for t in np.arange(-span / 2, span / 2, 0.3):
            q = centre + n * off + d * t
            x_, y_ = picture_of(np.array([q[0], q[1], 0.0]))
            # Only where the ground stays ploughed: a later zone (a meadow laid over it) wins.
            later = any(inside(np.array([x_]), np.array([y_]), np.asarray(z[1]))[0] for z in L["zones"][k + 1:] if not z[0].startswith("plough"))
            ok = 112 < y_ < 560 and inside(np.array([x_]), np.array([y_]), pts)[0] and not later and clear_of_ways(np.array([q[0], q[1], 0.0]), 0.05)
            if ok:
                run.append([x_, y_])
            elif len(run) > 2:
                strip("furrow", run, 0.1, name, 0.022, 0.0)
                run = []
            else:
                run = []
        if len(run) > 2:
            strip("furrow", run, 0.1, name, 0.022, 0.0)
for ob in [o for o in sc.objects if o.name.startswith("furrow")]:
    me = ob.data
    col = me.color_attributes["col"]
    for li in range(len(col.data)):
        c = col.data[li].color
        col.data[li].color = (c[0] * 0.72, c[1] * 0.72, c[2] * 0.72, 1.0)

# Reeds by the water: thin dark-green blades in clumps along the river and round the pond.
reed_v, reed_f, reed_c = [], [], []


def reed_clump(p):
    for _ in range(rng.randint(3, 6)):
        x0, y0 = p[0] + rng.uniform(-0.12, 0.12), p[1] + rng.uniform(-0.12, 0.12)
        z0 = float(height(x0, y0)) + 0.02
        h = rng.uniform(0.18, 0.32)
        base = len(reed_v)
        reed_v.extend([(x0 - 0.015, y0, z0), (x0 + 0.015, y0, z0), (x0 + rng.uniform(-0.04, 0.04), y0 + rng.uniform(-0.04, 0.04), z0 + h)])
        reed_f.append((base, base + 1, base + 2))
        reed_c.append(linear((70, 112, 52)) * (1 + rng.uniform(-0.15, 0.15)))


for p, d in (along(river_world, 0.9) if RIVER["line"] else []):
    if rng.random() < 0.45:
        normal = np.array([-d[1], d[0], 0.0])
        q = p + normal * rng.choice([-1, 1]) * (RIVER["width"] / 2 + 0.12)
        if not near_bridge(q, 0.3) and clear_of_lots(q):
            reed_clump(q)
pond_line = np.vstack([pond_world, pond_world[:1]]) if len(pond_world) else np.zeros((0, 3))
for p, d in (along(pond_line, 0.8) if len(pond_line) else []):
    if rng.random() < 0.5:
        reed_clump(p)
if reed_v:
    mesh_object("reeds", reed_v, reed_f, reed_c)

# Rocks: a few grey stones in the meadow and by the river.
rock_v, rock_f, rock_c = [], [], []
for poly, count in L.get("rocks", []):
    for w in scatter(poly, count, 0.4, 0.1):
        bm = bmesh.new()
        r = rng.uniform(0.08, 0.2)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation((w[0], w[1], w[2] + r * 0.3)))
        for v in bm.verts:
            v.co.x += rng.uniform(-r, r) * 0.25
            v.co.y += rng.uniform(-r, r) * 0.25
            v.co.z = max(w[2], v.co.z * 1.0 - rng.uniform(0, r * 0.3))
        base = len(rock_v)
        rock_v.extend([v.co[:] for v in bm.verts])
        for f in bm.faces:
            rock_f.append(tuple(base + v.index for v in f.verts))
            rock_c.append(linear(COLOURS["rock"]) * (1 + rng.uniform(-0.12, 0.08)))
        bm.free()
if rock_v:
    mesh_object("rocks", rock_v, rock_f, rock_c)

# People on the roads: a body in a coloured coat and a head.
CLOTHES = [(120, 60, 40), (60, 80, 120), (150, 130, 90), (90, 110, 60), (130, 40, 40), (70, 60, 50)]
pv, pf, pc = [], [], []
road_points = [pt for r_ in roads_world for pt in r_[5:-5:6]]
for _ in range(L.get("people", 0) if road_points else 0):
    p = road_points[rng.randrange(len(road_points))].copy()
    if near_bridge(p, 0.2) or in_town(p) or not clear_of_lots(p, share=0.5):
        continue
    p[:2] += np.array([rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)])
    z0 = float(height(p[0], p[1])) + 0.03
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.07, radius2=0.045, depth=0.26, matrix=Matrix.Translation((p[0], p[1], z0 + 0.13)))
    n_body = len(bm.faces)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.045, matrix=Matrix.Translation((p[0], p[1], z0 + 0.3)))
    coat = linear(CLOTHES[rng.randrange(len(CLOTHES))])
    base = len(pv)
    pv.extend([v.co[:] for v in bm.verts])
    for k, f in enumerate(bm.faces):
        pf.append(tuple(base + v.index for v in f.verts))
        pc.append(coat if k < n_body else linear((222, 180, 150)))
    bm.free()
if pv:
    mesh_object("people", pv, pf, pc)

# The Tripo props.
for x_, y_ in L.get("churches", []):
    if SEA_BELOW > 0 and y_ < SEA_BELOW + 8:
        continue
    w = ground(x_, y_)
    w[2] = float(height(w[0], w[1]))
    place(church_model, w, math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-8, 8)), 0.95, "church")
haystack = maybe_model("haystack", 0.75, 0.7, 0.85)
if haystack is not None:
    for poly, count in L.get("haystacks", []):
        for w in scatter(poly, count, 0.8, 0.2, tall=0.7, reach=0.35):
            place(haystack, w, rng.uniform(0, math.tau), rng.uniform(0.8, 1.15), "haystack")
sheep = maybe_model("sheep", 0.42)
if sheep is not None:
    for poly, count in L.get("sheep", []):
        for w in scatter(poly, count, 0.45, 0.1):
            place(sheep, w, rng.uniform(0, math.tau), rng.uniform(0.85, 1.1), "sheep")
bush = bush_model
if bush is not None:
    for poly, count in L.get("bushes", []):
        for w in scatter(poly, count, 0.3, 0.12, tall=0.5, reach=0.3):
            place(bush, w, rng.uniform(0, math.tau), rng.uniform(0.7, 1.3), "bush")
    # And along the river's banks.
    for p, d in (along(river_world, float(L.get("river_bushes", 2.3))) if RIVER["line"] else []):
        if rng.random() < 0.5:
            normal = np.array([-d[1], d[0], 0.0])
            q = p + normal * rng.choice([-1, 1]) * (RIVER["width"] / 2 + 0.45)
            q[2] = float(height(q[0], q[1]))
            if clear_of_ways(q, 0.0) and clear_of_lots(q) and not near_bridge(q, 0.3) and not hides_lot(q, 0.5, 0.3):
                place(bush, q, rng.uniform(0, math.tau), rng.uniform(0.6, 1.0), "bush")
cart = maybe_model("cart", 0.7, 0.75, 0.85)
if cart is not None:
    for _ in range(L.get("carts", 0) if roads_world else 0):
        for _try in range(30):
            r_ = roads_world[rng.randrange(len(roads_world))]
            i = rng.randrange(4, len(r_) - 4)
            p = r_[i].copy()
            if near_bridge(p, 0.4) or in_town(p) or not clear_of_lots(p, share=0.5):
                continue
            d = r_[i + 1] - r_[i - 1]
            p[2] = float(height(p[0], p[1])) + 0.03
            place(cart, p, math.atan2(d[1], d[0]), 1.0, "cart")
            break
boat = maybe_model("boat", 0.6, 0.85, 0.85)
if boat is not None and "boat" in L:
    w = ground(*L["boat"])
    w[2] = float(np.max(height(pond_world[:, 0], pond_world[:, 1]))) + 0.05
    place(boat, w, rng.uniform(0, math.tau), 1.0, "boat")

# --- Sky, sun and camera --------------------------------------------------------------------------
world_ = bpy.data.worlds.new("sky")
world_.use_nodes = True
nt = world_.node_tree
bg = nt.nodes["Background"]
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (*linear((212, 226, 236)), 1)
ramp.color_ramp.elements[1].position = 0.22
ramp.color_ramp.elements[1].color = (*linear((74, 122, 196)), 1)
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = float(opts.get("sky", 0.75))
sc.world = world_

sun_bearing = math.radians(float(opts.get("sun", 80)))
sun_height = math.radians(float(opts.get("sunel", 50)))
toward = Vector((math.sin(sun_bearing) * math.cos(sun_height), math.cos(sun_bearing) * math.cos(sun_height), math.sin(sun_height)))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = float(opts.get("energy", 3.9))
sun.angle = math.radians(1.5)
sun.color = (1.0, 0.97, 0.92)
sun_ob = bpy.data.objects.new("sun", sun)
sc.collection.objects.link(sun_ob)
sun_ob.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

cam_data = bpy.data.cameras.new("cam")
cam_data.sensor_fit = "VERTICAL"
cam_data.angle = VFOV
cam_data.clip_end = 3000
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
cam.location = (0, 0, CAM_H)
cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0)
sc.camera = cam

sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try:
    sc.cycles.device = "GPU"
except Exception:
    pass
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = WIDTH
sc.render.resolution_y = HEIGHT
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT, len(sc.objects), "objects")

# --- The objects' depth, for the game to hide a factory's pixels behind what stands nearer ----------
# OUT with _depth before .png: 16-bit grey, the distance along the camera's line to the nearest object
# (trees, houses, fences, animals, props) over DEPTH_MAX; the ground, water, mountains and sky are far
# (white). Rendered without antialiasing so each pixel is one object's depth.
DEPTH_MAX = 400.0
FLAT_GROUND = ("ground", "river", "pond", "furrow", "mountains", "Icosphere")
for ob in sc.objects:
    if ob.type == "MESH" and (ob.name.startswith(FLAT_GROUND) or (ob.name.startswith("road") and not ob.name.startswith("road_fences"))):
        ob.hide_render = True
depth = bpy.data.materials.new("depth")
depth.use_nodes = True
nt = depth.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
cam_node = nt.nodes.new("ShaderNodeCameraData")
scale = nt.nodes.new("ShaderNodeMath")
scale.operation = "DIVIDE"
scale.inputs[1].default_value = DEPTH_MAX
emit = nt.nodes.new("ShaderNodeEmission")
outn = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(cam_node.outputs["View Z Depth"], scale.inputs[0])
nt.links.new(scale.outputs[0], emit.inputs["Color"])
nt.links.new(emit.outputs["Emission"], outn.inputs["Surface"])
bpy.context.view_layer.material_override = depth
world_.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
for link in list(world_.node_tree.links):
    if link.to_socket == world_.node_tree.nodes["Background"].inputs["Color"]:
        world_.node_tree.links.remove(link)
world_.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
sun_ob.hide_render = True
sc.cycles.samples = 1
sc.cycles.use_denoising = False
sc.cycles.filter_width = 0.01
# Raw: the depth is written as it is, not through the display's sRGB curve.
try:
    sc.view_settings.view_transform = "Raw"
except TypeError:
    sc.display_settings.display_device = "None"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.view_settings.gamma = 1.0
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "BW"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = OUT[:-4] + "_depth.png"
bpy.ops.render.render(write_still=True)
print("DEPTH", sc.render.filepath, sc.view_settings.view_transform)
