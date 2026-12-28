"""Builds a battle sea as a low-poly scene from trace.py's reading of the original and renders it
from straight above (orthographic), at twice the original's size.

    Blender -b -P tools/comfyui/battle/seas/build.py -- NN [samples=48] [scale=2] [mask=1] [facets=1]

reads work/NN/scene.json and maps.npz, writes renders/bbackNN.png and, with mask=1 (the default),
renders/bbackNN_mask.png: the land as the render draws it (white), for check.py to compare with the
original's. With facets=1 it only writes the sea's facets (work/NN/facets.npz) for facets.py.

The scene: one constrained Delaunay triangulation of the picture whose edges include every coast
side, so the coast stays on the traced line; its land faces rise from the coast by the relief trace.py
read, coloured by the original's land (lifted into the overhaul's palette, sand at a low shore); its
sea faces lie nearly flat, a little lifted at random so the low sun breaks on them, coloured by the
water's depth (lighter in the shallows), small by the coast and large in the deep. A thin surf line
lies round every coast; low-poly trees stand where the original has its clumps; the piers, sheds and
quays of manmade.json are built on them, the sheds from tools/blender/town_buildings.py. The light
is the overhaul's chart's: a warm sun from the upper left.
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
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import town_buildings  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
N = int(argv[0])
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
SAMPLES = int(opts.get("samples", 48))
SCALE = int(opts.get("scale", 2))
MASK = opts.get("mask", "1") == "1"
FACETS = opts.get("facets", "0") == "1"
W, H = 1024, 768
WORK = os.path.join(HERE, "work", "%02d" % N)
OUT_DIR = os.path.join(HERE, "renders")
os.makedirs(OUT_DIR, exist_ok=True)

scene = json.load(open(os.path.join(WORK, "scene.json")))
maps = np.load(os.path.join(WORK, "maps.npz"))
HEIGHT = maps["height"]
LAND_COL = maps["land_colour"]
SEA_COL = maps["sea_colour"]
DEPTH = maps["depth"].astype(np.float32)
COAST = maps["coast"]
PAD = scene["pad"]
UP = scene["up"]
rng = random.Random(77 + N)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def linear(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def sample(arr, x, y):
    """A map at picture point (x, y), bilinear (maps are padded by PAD)."""
    fx, fy = x + PAD - 0.5, y + PAD - 0.5
    x0, y0 = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - x0, fy - y0
    h_, w_ = arr.shape[:2]
    x0c, x1c = min(max(x0, 0), w_ - 1), min(max(x0 + 1, 0), w_ - 1)
    y0c, y1c = min(max(y0, 0), h_ - 1), min(max(y0 + 1, 0), h_ - 1)
    a = arr[y0c, x0c].astype(np.float64)
    b = arr[y0c, x1c].astype(np.float64)
    c = arr[y1c, x0c].astype(np.float64)
    d = arr[y1c, x1c].astype(np.float64)
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def is_land(x, y):
    u, v = int((x + PAD) * UP), int((y + PAD) * UP)
    if 0 <= v < COAST.shape[0] and 0 <= u < COAST.shape[1]:
        return COAST[v, u] > 127
    return False


def world(x, y, z=0.0):
    return (x, H - y, z)


def flat_material(name="flat", alpha=False):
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if alpha:
        out = nt.nodes["Material Output"]
        mix = nt.nodes.new("ShaderNodeMixShader")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(attr.outputs["Alpha"], mix.inputs["Fac"])
        nt.links.new(clear.outputs["BSDF"], mix.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mesh_object(name, verts, faces, colours, material="flat", alpha=None):
    """A flat-shaded mesh, one sRGB colour per face (0-255), optionally an alpha per corner."""
    if not faces:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    lin = linear(np.asarray(colours, np.float64)).astype(np.float32)
    data = np.repeat(lin, [len(f) for f in faces], axis=0)
    a = np.ones((len(data), 1), np.float32) if alpha is None else np.asarray(alpha, np.float32).reshape(-1, 1)
    col.data.foreach_set("color", np.concatenate([data, a], axis=1).ravel())
    me.materials.append(flat_material(material, alpha is not None))
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


# --- One triangulation for land and sea, the coast's sides among its edges -------------------------
rings = [np.asarray(r, np.float64) for r in scene["rings"]]
coords, edges = [], []
for r in rings:
    base = len(coords)
    coords.extend(map(tuple, r))
    edges.extend((base + i, base + (i + 1) % len(r)) for i in range(len(r)))
n_coast = len(coords)
coords.extend(map(tuple, scene["land_points"]))
coords.extend(map(tuple, scene["sea_points"]))
# The frame beyond the picture, so the triangulation's hull covers it all.
M = PAD
for x in np.linspace(-M, W + M, 26):
    coords.extend([(x, -M), (x, H + M)])
for y in np.linspace(-M, H + M, 20)[1:-1]:
    coords.extend([(-M, y), (W + M, y)])
vs, es, fs, orig_v, orig_e, orig_f = delaunay_2d_cdt([Vector(c) for c in coords], edges, [], 0, 1e-4, True)
vs = [(v.x, v.y) for v in vs]
on_coast = [any(o < n_coast for o in ov) or len(ov) == 0 for ov in orig_v]

land_f, sea_f = [], []
for f in fs:
    cx = sum(vs[i][0] for i in f) / 3
    cy = sum(vs[i][1] for i in f) / 3
    (land_f if is_land(cx, cy) else sea_f).append(f)

if FACETS:
    # The facets alone, for facets.py: no scene, no render.
    np.savez_compressed(os.path.join(WORK, "facets.npz"), points=np.asarray(vs, np.float32), sea=np.asarray(sea_f, np.int32).reshape(-1, 3))
    sys.exit(0)

# Land: each corner at the relief's height, the coast's at the water's edge.
z_land = {}
for f in land_f:
    for i in f:
        if i not in z_land:
            x, y = vs[i]
            z_land[i] = 0.35 if on_coast[i] else float(sample(HEIGHT, x, y)) + rng.uniform(-0.6, 0.6)
idx = {i: k for k, i in enumerate(z_land)}
lv = [world(vs[i][0], vs[i][1], z_land[i]) for i in z_land]
lf = [tuple(idx[i] for i in f) for f in land_f]
lc = []
for f in land_f:
    cx = sum(vs[i][0] for i in f) / 3
    cy = sum(vs[i][1] for i in f) / 3
    c = sample(LAND_COL, cx, cy) * 0.6 + sum(sample(LAND_COL, *vs[i]) for i in f) / 3 * 0.4
    lc.append(np.clip(c * rng.uniform(0.95, 1.05), 0, 255))
land_ob = mesh_object("land", lv, lf, lc)

# Sea: nearly flat, each corner lifted a little at random so the facets catch the light unevenly.
z_sea = {}
for f in sea_f:
    for i in f:
        if i not in z_sea:
            x, y = vs[i]
            d = float(sample(DEPTH, x, y))
            z_sea[i] = 0.0 if on_coast[i] else rng.uniform(-1.0, 1.0) * (0.5 + 2.2 * d)
idx = {i: k for k, i in enumerate(z_sea)}
sv = [world(vs[i][0], vs[i][1], z_sea[i] - 0.2) for i in z_sea]
sf = [tuple(idx[i] for i in f) for f in sea_f]
scol = []
for f in sea_f:
    cx = sum(vs[i][0] for i in f) / 3
    cy = sum(vs[i][1] for i in f) / 3
    scol.append(np.clip(sample(SEA_COL, cx, cy) * rng.uniform(0.975, 1.025), 0, 255))
sea_ob = mesh_object("sea", sv, sf, scol)

# --- The surf: a thin pale band round every coast, fading outward -------------------------------
SURF = float(opts.get("surf", 2.6))
surf_v, surf_f, surf_c, surf_a = [], [], [], []
for r in rings:
    n = len(r)
    if n < 3:
        continue
    area = 0.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])
    # Outward from the land: which side of the ring is sea, by the coast mask beside its longest side.
    lens = np.hypot(*(np.roll(r, -1, 0) - r).T)
    k = int(np.argmax(lens))
    a_, b_ = r[k], r[(k + 1) % n]
    mid = (a_ + b_) / 2
    nrm = np.array([b_[1] - a_[1], -(b_[0] - a_[0])]) / max(lens[k], 1e-9)
    side = 1.0 if not is_land(*(mid + nrm * 0.8)) else -1.0
    out = []
    for i in range(n):
        p0, p1, p2 = r[i - 1], r[i], r[(i + 1) % n]
        e1 = p1 - p0
        e2 = p2 - p1
        n1 = np.array([e1[1], -e1[0]]) / max(np.hypot(*e1), 1e-9)
        n2 = np.array([e2[1], -e2[0]]) / max(np.hypot(*e2), 1e-9)
        m = n1 + n2
        ml = np.hypot(*m)
        m = n2 if ml < 1e-6 else m / ml
        f = min(1.0 / max(np.dot(m, n2), 0.5), 2.0)
        out.append(p1 + m * side * SURF * f)
    base = len(surf_v)
    for i in range(n):
        surf_v.append(world(r[i][0], r[i][1], 0.25))
        surf_v.append(world(out[i][0], out[i][1], 0.25))
    for i in range(n):
        j = (i + 1) % n
        a0, a1, b0, b1 = base + 2 * i, base + 2 * i + 1, base + 2 * j, base + 2 * j + 1
        surf_f.append((a0, b0, b1, a1))
        surf_c.append((236, 244, 242))
        surf_a.extend([0.75, 0.75, 0.0, 0.0])
if surf_f:
    surf_ob = mesh_object("surf", surf_v, surf_f, surf_c, material="surf", alpha=surf_a)

# --- Trees ---------------------------------------------------------------------------------------
def grade_tree(c, kind):
    c = np.asarray(c, np.float64)
    if kind == "autumn":
        # The original's orange and yellow crowns, a little richer than the ground under them.
        m = c.mean()
        return np.clip((c - m) * 1.35 + m * 1.12 + 10, 0, 255)
    # The original's crowns are near black-green; lifted to the town views' greens.
    g = np.clip(c * 1.25 + np.array([14, 30, 8]), 0, 255)
    return g


tree_bm = bmesh.new()
tree_cols = []
for x, y, size, kind, c in scene["trees"]:
    z = float(sample(HEIGHT, x, y))
    r_ = size * rng.uniform(0.92, 1.08)
    n0 = len(tree_bm.faces)
    mat = Matrix.Translation(Vector(world(x, y, z + r_ * 0.55))) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z") @ Matrix.Diagonal((r_, r_, r_ * 0.8, 1))
    bmesh.ops.create_icosphere(tree_bm, subdivisions=1, radius=1.0, matrix=mat)
    base = grade_tree(c, kind)
    for _ in range(len(tree_bm.faces) - n0):
        tree_cols.append(np.clip(base * rng.uniform(0.9, 1.1), 0, 255))
if tree_cols:
    me = bpy.data.meshes.new("trees")
    tree_bm.to_mesh(me)
    tree_bm.free()
    tv = [v.co[:] for v in me.vertices]
    tf = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    trees_ob = mesh_object("trees", tv, tf, tree_cols)

# --- Man-made: piers, quays, sheds (manmade.json, traced by hand on the original) ------------------
WOOD = (150, 108, 66)
WOOD_DARK = (96, 68, 44)
STONE = (150, 146, 136)
mm = scene.get("manmade", {})
mm_v, mm_f, mm_c = [], [], []


def box(cx, cy, length, width, angle, z0, z1, colour, top=None):
    """A box in the picture: centre, length along `angle` (degrees, picture y down), width across."""
    a = math.radians(angle)
    u = np.array([math.cos(a), math.sin(a)]) * length / 2
    v = np.array([-math.sin(a), math.cos(a)]) * width / 2
    c = np.array([cx, cy])
    corners = [c - u - v, c + u - v, c + u + v, c - u + v]
    base = len(mm_v)
    for p in corners:
        mm_v.append(world(p[0], p[1], z0))
    for p in corners:
        mm_v.append(world(p[0], p[1], z1))
    for i in range(4):
        j = (i + 1) % 4
        mm_f.append((base + i, base + j, base + 4 + j, base + 4 + i))
        mm_c.append(colour)
    mm_f.append((base + 4, base + 5, base + 6, base + 7))
    mm_c.append(top or colour)


for pier in mm.get("piers", []):
    pts = np.asarray(pier["line"], np.float64)
    w = float(pier.get("w", 5))
    deck = float(pier.get("z", 2.6))
    for a_, b_ in zip(pts[:-1], pts[1:]):
        d = b_ - a_
        L = float(np.hypot(*d))
        ang = math.degrees(math.atan2(d[1], d[0]))
        # Planks across the deck, a gap between some, and posts along both sides.
        steps = max(1, int(L / 1.6))
        for s in range(steps):
            t0, t1 = s / steps, (s + 0.82) / steps
            p = a_ + d * (t0 + t1) / 2
            shade = rng.uniform(0.88, 1.08)
            # Over land the deck runs on the ground.
            top = max(deck, float(sample(HEIGHT, p[0], p[1])) + 0.7)
            box(p[0], p[1], L / steps * 0.82, w, ang, top - 0.5, top, tuple(np.clip(np.array(WOOD) * shade, 0, 255)))
        for s in range(int(L / 7) + 1):
            p = a_ + d * (s / max(1, int(L / 7)))
            for off in (-1, 1):
                q = p + np.array([-d[1], d[0]]) / max(L, 1e-9) * off * (w / 2 + 0.2)
                box(q[0], q[1], 1.2, 1.2, ang, -1.0, deck + 0.9, WOOD_DARK)

for quay in mm.get("quays", []):
    poly = np.asarray(quay["poly"], np.float64)
    z = float(quay.get("z", 1.6))
    base = len(mm_v)
    for p in poly:
        mm_v.append(world(p[0], p[1], z))
    mm_f.append(tuple(range(base, base + len(poly))))
    mm_c.append(STONE)
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        b2 = len(mm_v)
        mm_v.extend([world(poly[i][0], poly[i][1], -0.5), world(poly[j][0], poly[j][1], -0.5)])
        mm_f.append((base + i, base + j, b2 + 1, b2))
        mm_c.append(tuple(np.array(STONE) * 0.8))

if mm_f:
    mesh_object("manmade", mm_v, mm_f, mm_c)


def put_building(mesh, cx, cy, length, angle, z):
    """A town_buildings Mesh (ridge along y, about one unit long) set on the picture."""
    vs_ = np.asarray(mesh.v, np.float64)
    span = max(vs_[:, 1].max() - vs_[:, 1].min(), 1e-6)
    k = length / span
    a = math.radians(angle)
    ob = mesh_object("building", [tuple(v) for v in mesh.v], mesh.f, mesh.c)
    # The building's y (its ridge) turned onto the picture direction `angle` (y down): world
    # (cos a, -sin a).
    turn = math.atan2(-math.cos(a), -math.sin(a))
    ob.matrix_world = Matrix.Translation(Vector(world(cx, cy, z))) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(k, 4)
    return ob


b_rng = random.Random(500 + N)
for shed in mm.get("sheds", []):
    cx, cy = shed["c"]
    length, width = shed["size"]
    ang = float(shed.get("angle", 0))
    z = float(shed.get("z", max(0.6, float(sample(HEIGHT, cx, cy)))))
    m = town_buildings.house(b_rng, l=1.0, w=width / length, storeys=1, chimney=False)
    put_building(m, cx, cy, length, ang, z)

# --- Light and camera ------------------------------------------------------------------------------
world_ = bpy.data.worlds.new("sky")
world_.use_nodes = True
bg = world_.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*linear((170, 196, 226)), 1)
bg.inputs["Strength"].default_value = float(opts.get("sky", 0.55))
sc.world = world_

# The chart's sun: from the upper left (north-west), warm.
bearing = math.radians(float(opts.get("sun", -45)))  # from north, clockwise
elev = math.radians(float(opts.get("sunel", 42)))
toward = Vector((math.sin(bearing) * math.cos(elev), math.cos(bearing) * math.cos(elev), math.sin(elev)))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = float(opts.get("energy", 3.6))
sun.angle = math.radians(2.0)
sun.color = (1.0, 0.95, 0.86)
sun_ob = bpy.data.objects.new("sun", sun)
sc.collection.objects.link(sun_ob)
sun_ob.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = W
cam_data.clip_end = 2000
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
cam.location = (W / 2, H / 2, 500)
cam.rotation_euler = (0, 0, 0)
sc.camera = cam

sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
except Exception:
    pass
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = W * SCALE
sc.render.resolution_y = H * SCALE
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
out = os.path.join(OUT_DIR, "bback%02d.png" % N)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)

# --- The land as drawn, for the check: white land, everything else black ---------------------------
if MASK:
    white = bpy.data.materials.new("white")
    white.use_nodes = True
    nt = white.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1, 1, 1, 1)
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], o.inputs["Surface"])
    for ob in list(sc.objects):
        if ob.type != "MESH":
            continue
        if ob.name.startswith("land"):
            ob.data.materials.clear()
            ob.data.materials.append(white)
        else:
            ob.hide_render = True
    bg.inputs["Strength"].default_value = 0.0
    sun_ob.hide_render = True
    sc.cycles.samples = 4
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.color_mode = "BW"
    sc.render.filepath = os.path.join(OUT_DIR, "bback%02d_mask.png" % N)
    bpy.ops.render.render(write_still=True)
    print("MASK", sc.render.filepath)
