"""A battle sea of "Grafikk: ny" (issue 13), seen from straight above as the original's: the ground ground.py made, dry
and under the water, with its trees, piers and halls, under the sun of the harbor and the town views.

    Blender -b -P tools/comfyui/battle/seas/sea_view.py -- NN [samples=64] [scale=2]

reads work/NN/ground.npz and trees.json, and the piers and halls of manmade.json, writes renders/bbackNN.png (2048 x 1536),
renders/bbackNN_mask.png (white where there is land, for check.py) and renders/bbackNN_open.png (white where the water lies
open, with no pier, tree or hall over it, for water.py). The water's own waves are not in the picture: the game moves them
over it (src/view/battle/sea_water.gdshader).
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import picture_surfaces as Q  # noqa: E402
import town_buildings as TB  # noqa: E402
import town_surfaces as S  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
N = int(argv[0])
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
W, H, PAD, K = 1024, 768, 24, 2
WORK, OUT = os.path.join(HERE, "work", "%02d" % N), os.path.join(HERE, "renders")
os.makedirs(OUT, exist_ok=True)
made = json.load(open(os.path.join(HERE, "manmade.json"))).get(str(N), {})
data = np.load(os.path.join(WORK, "ground.npz"))
Z = data["z"]
rnd = random.Random(900 + N)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def world(x, y, z=0.0):
    return Vector((x, H - y, z))


def ground_at(x, y):
    j, i = int(np.clip((y + PAD) * K, 0, Z.shape[0] - 1)), int(np.clip((x + PAD) * K, 0, Z.shape[1] - 1))
    return float(Z[j, i])


def link(name, me, *materials):
    for m in materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


# --- The ground: a point for every pixel of the render ------------------------------------------------
def ground():
    rows, cols = Z.shape
    y, x = np.mgrid[0:rows, 0:cols].astype(np.float32)
    at = np.stack([(x + 0.5) / K - PAD, H - ((y + 0.5) / K - PAD), Z], -1).reshape(-1, 3)
    i = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)[None]).ravel()
    quads = np.stack([i, i + cols, i + cols + 1, i + 1], -1).astype(np.int32)
    me = bpy.data.meshes.new("ground")
    me.vertices.add(len(at))
    me.vertices.foreach_set("co", at.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    c = np.ones((len(at), 4), np.float32)
    c[:, :3] = S.linear(data["colour"].reshape(-1, 3))
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
    n = S.Net("m_ground", 0.95, 0.08)
    return link("ground", me, n.done(n.colour_of()))


# --- Trees, seen from above: boughs round a stem, tufts of leaves along each ----------------------------
def crown(seed, boughs, tufts, reach, droop):
    """A crown one unit in radius: leaves as small bent blades on boughs that go out and a little down from the top."""
    r = random.Random(seed)
    v, f, c = [], [], []
    for ring, (count, high, share) in enumerate(((boughs, 0.55, 1.0), (boughs - 2, 0.82, 0.72), (max(4, boughs // 2), 1.02, 0.42))):
        turn0 = r.uniform(0, math.tau)
        for b in range(count):
            a = turn0 + math.tau * (b + r.uniform(-0.28, 0.28)) / count
            out_ = share * reach * r.uniform(0.8, 1.08)
            for k in range(tufts):
                t = (k + r.uniform(0.2, 0.9)) / tufts
                d = out_ * t
                p = Vector((math.cos(a) * d, math.sin(a) * d, high - droop * t * t * share))
                spread = 0.05 + 0.2 * share * math.sin(min(1.0, t * 1.15) * math.pi * 0.86)
                for side in (-1, 1, r.choice((-1, 1))):
                    w = a + side * r.uniform(0.5, 1.25)
                    long = (0.13 + spread) * r.uniform(0.75, 1.3)
                    tip = p + Vector((math.cos(w) * long, math.sin(w) * long, r.uniform(-0.09, 0.07)))
                    across = Vector((-math.sin(w), math.cos(w), r.uniform(-0.5, 0.5))) * long * r.uniform(0.2, 0.34)
                    mid = p.lerp(tip, 0.45) + Vector((0, 0, 0.03))
                    i = len(v)
                    v += [p, mid + across, tip, mid - across]
                    f.append((i, i + 1, i + 2, i + 3))
                    c.append((0.62 + 0.5 * t + 0.1 * ring) * r.uniform(0.72, 1.25))
    me = bpy.data.meshes.new("crown%d" % seed)
    me.from_pydata([tuple(p) for p in v], [], f)
    shade = np.repeat(np.float32(c), 4)
    me.color_attributes.new("shade", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.stack([shade, shade, shade, np.ones_like(shade)], -1).ravel())
    me.materials.append(leaf())
    return me


def leaf():
    m = bpy.data.materials.get("m_crown")
    if m:
        return m
    n = S.Net("m_crown", 0.75, 0.15)
    own = n.node("ObjectInfo")
    shade = n.node("SeparateColor", n.colour_of("shade")).outputs[0]
    return n.done(n.times(n.times(own.outputs["Color"], shade), n.span(own.outputs["Random"], 0, 1, 0.85, 1.18)))


def trees():
    big = [crown(i, 11 + i % 3, 7, 1.0, 0.5) for i in range(5)]
    small = [crown(20 + i, 8, 4, 1.0, 0.35) for i in range(4)]
    for x, y, r, kind, colour in json.load(open(os.path.join(WORK, "trees.json"))):
        me = (big if r > 8 else small)[rnd.randrange(4)]
        ob = link("tree", me)
        s = r * rnd.uniform(0.95, 1.1)
        ob.matrix_world = Matrix.Translation(world(x, y, ground_at(x, y) - 0.05 * s)) @ Matrix.Rotation(rnd.uniform(0, math.tau), 4, "Z") @ Matrix.Diagonal((s, s, s * 0.75, 1))
        c = np.float64(colour)
        lift = (1.3, 7) if kind == "green" else (1.12, 4)
        ob.color = (*S.lin(*np.clip(c * lift[0] + lift[1] * np.float64([0.6, 1.0, 0.35]), 0, 255)), 1)


# --- Piers and halls ------------------------------------------------------------------------------------
def planks():
    """The piers' decks: boards laid across, on posts, a beam along each side."""
    v, f, c = [], [], []

    def box(p, along, long, wide, z0, z1, shade):
        u, w = along * long / 2, Vector((-along.y, along.x, 0)) * wide / 2
        i = len(v)
        for z in (z0, z1):
            v.extend(tuple(Vector((q.x, q.y, z))) for q in (p - u - w, p + u - w, p + u + w, p - u + w))
        f.extend([(i, i + 1, i + 5, i + 4), (i + 1, i + 2, i + 6, i + 5), (i + 2, i + 3, i + 7, i + 6), (i + 3, i, i + 4, i + 7), (i + 4, i + 5, i + 6, i + 7)])
        c.extend([shade] * 5)

    for pier in made.get("piers", []):
        wide, deck = float(pier.get("w", 5)), float(pier.get("z", 3.4))
        for a, b in zip(pier["line"][:-1], pier["line"][1:]):
            p, q = world(*a), world(*b)
            way, long = (q - p).normalized(), (q - p).length
            count = max(1, round(long / 1.9))
            for k in range(count):
                at = p + way * long * (k + 0.5) / count
                top = max(deck, ground_at(at.x, H - at.y) + 0.8)
                box(at + Vector((-way.y, way.x, 0)) * rnd.uniform(-0.25, 0.25), way, long / count * 0.86, wide * rnd.uniform(0.95, 1.06), top - 0.6, top + rnd.uniform(-0.1, 0.1), rnd.uniform(0.72, 1.2))
            side = Vector((-way.y, way.x, 0))
            for s in (-1, 1):
                box(p + way * long / 2 + side * s * wide * 0.36, way, long, 0.8, deck - 1.4, deck - 0.7, 0.5)
                for k in range(int(long / 9) + 1):
                    at = p + way * min(long, k * 9.0 + 1.0) + side * s * (wide / 2 + 0.3)
                    box(at, way, 1.3, 1.3, -3.0, deck + 1.1, 0.62)
    if not f:
        return
    me = bpy.data.meshes.new("piers")
    me.from_pydata(v, [], f)
    shade = np.repeat(np.float32(c), 4)
    me.color_attributes.new("shade", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.stack([shade, shade, shade, np.ones_like(shade)], -1).ravel())
    n = S.Net("m_pier", 0.85, 0.1)
    pos = n.node("TexCoord").outputs["Object"]
    link("piers", me, n.done(n.times(n.times(S.lin(176, 126, 74), n.node("SeparateColor", n.colour_of("shade")).outputs[0]), n.span(n.noise(pos, 1.6, 4, 0.7), 0.3, 0.7, 0.72, 1.2))))


def hall(at, size, angle):
    """A long hall under a tiled roof, its ridge along angle, leaning off a little to the north: the original's eye stood
    somewhat to the south, and saw the wall or the gable on that side under the roof."""
    long, wide = size
    m = TB.house(rnd, l=long / wide * 1.1, w=1.0, storeys=2, pitch=math.radians(38), timbered=False, roof=(146, 100, 74), wall=(84, 84, 66), chimney=False)
    me = bpy.data.meshes.new("hall")
    me.from_pydata([tuple(p) for p in m.v], [], [tuple(q) for q in m.f])
    lin = S.linear(np.float64(m.c)).astype(np.float32)
    c = np.repeat(np.concatenate([lin, np.ones((len(lin), 1), np.float32)], 1), [len(q) for q in m.f], axis=0)
    me.color_attributes.new("col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", c.ravel())
    a = math.radians(angle)
    turn, lean = Matrix.Rotation(math.atan2(-math.cos(a), -math.sin(a)), 4, "Z"), Matrix.Identity(4)
    lean[1][2] = 0.62
    me.transform(turn.inverted() @ lean @ turn)       # an object's own matrix cannot hold it
    ob = link("hall", me, tiles())
    ob.matrix_world = Matrix.Translation(world(at[0], at[1] + wide * 0.22, ground_at(*at) - 0.3)) @ turn @ Matrix.Scale(wide * 0.8, 4)


def tiles():
    """The halls' roofs, in tiles that each have their own shade, and their dark walls."""
    m = bpy.data.materials.get("m_hall")
    if m:
        return m
    n = S.Net("m_hall", 0.9, 0.05)
    x, y, z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Object"]).outputs[:3]
    b = n.t.nodes.new("ShaderNodeTexBrick")
    n.put(b.inputs["Vector"], n.node("CombineXYZ", y, n.math("MULTIPLY", z, 1.6), 0.0).outputs[0])
    for k, v in (("Color1", (1.5, 1.5, 1.5, 1)), ("Color2", (0.55, 0.55, 0.55, 1)), ("Mortar", (0.3, 0.3, 0.3, 1)), ("Scale", 1.0), ("Mortar Size", 0.012), ("Brick Width", 0.15), ("Row Height", 0.1)):
        b.inputs[k].default_value = v
    c = n.node("VectorMath", n.colour_of(), b.outputs[0], operation="MULTIPLY").outputs[0]
    return n.done(n.mix(n.math("GREATER_THAN", z, 0.7), n.colour_of(), c))


# --- Light, eye, pictures ---------------------------------------------------------------------------------
def light():
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*S.lin(168, 194, 230), 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = float(opts.get("sky", 0.62))
    sc.world = w
    bearing, high = math.radians(float(opts.get("sun", -45))), math.radians(float(opts.get("sunel", 44)))
    toward = Vector((math.sin(bearing) * math.cos(high), math.cos(bearing) * math.cos(high), math.sin(high)))
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = float(opts.get("energy", 3.4)), math.radians(1.5), (1.0, 0.94, 0.84)
    ob = bpy.data.objects.new("sun", sun)
    sc.collection.objects.link(ob)
    ob.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()


def shoot(path, samples, mode="RGB"):
    scale = float(opts.get("scale", 2))
    sc.cycles.samples, sc.cycles.use_denoising = samples, mode == "RGB"
    sc.render.resolution_x, sc.render.resolution_y = round(W * scale), round(H * scale)
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", mode
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def flat(name, value):
    n = S.Net(name)
    n.t.links.new(n.node("Emission", value, 1.0).outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
    return n.m


ground()
trees()
planks()
for shed in made.get("sheds", []):
    hall(shed["c"], shed["size"], float(shed.get("angle", 0)))
light()
cam = bpy.data.cameras.new("eye")
cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", W, 2000
eye = bpy.data.objects.new("eye", cam)
eye.location = (W / 2, H / 2, 500)
sc.collection.objects.link(eye)
sc.camera = eye
sc.render.engine = "CYCLES"
sc.cycles.max_bounces = 3
S.render_on_gpu(sc)
sc.view_settings.view_transform = "Standard"
shoot(os.path.join(OUT, "bback%02d.png" % N), int(opts.get("samples", 64)))

# Where there is land, and where the water lies open.
over = {o: [m for m in o.data.materials] for o in sc.objects if o.type == "MESH"}
black, high = flat("m_black", (0, 0, 0)), None
n = S.Net("m_height")
z = n.node("SeparateXYZ", n.where()).outputs[2]
n.t.links.new(n.node("Emission", (1, 1, 1), n.math("GREATER_THAN", z, 0.0)).outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
dry = n.m
n = S.Net("m_depth")
z = n.node("SeparateXYZ", n.where()).outputs[2]
n.t.links.new(n.node("Emission", (1, 1, 1), n.math("LESS_THAN", z, 0.0)).outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
wet = n.m
sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
for ob in sc.objects:
    if ob.type == "MESH":
        ob.data.materials.clear()
        ob.data.materials.append(wet if ob.name == "ground" else black)
shoot(os.path.join(OUT, "bback%02d_open.png" % N), 8, "BW")
for ob in sc.objects:
    if ob.type == "MESH" and ob.name != "ground":
        ob.hide_render = True
bpy.data.objects["ground"].data.materials.clear()
bpy.data.objects["ground"].data.materials.append(dry)
shoot(os.path.join(OUT, "bback%02d_mask.png" % N), 8, "BW")
print("RENDERED", N)
