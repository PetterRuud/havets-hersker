"""The town's pennant for Grafikk: ny: a wooden pole with a grey pennant and a tuft of grass at its foot,
built in code and rendered as the town views' factories are (tools/blender/factory_sprite.py: lit from
the right, a little behind, its shadow on the ground), into the original's lot cell at four times its
size.

    Blender -b -P tools/comfyui/town/pennant.py -- [OUT.png] [samples=N]

The original's is frame 60 (Plots.FLAG_FRAME) of every lot sheet, the same in all 70 (MPRODS): the
town puts it on each free lot once a build button is pressed, and over a ruin (FUN_00082390,
0x8262a..0x8268e). It is 63 x 54 with the pole's four columns at x 27..30 from its top at y 7 to its
foot at y 46, the cloth from the pole's top to a point at x 54, 12 rows deep at the pole, sagging to 15
and its tail curling up, and grass round the foot. This one is drawn into a 252 x 216 cell
(assets/town/ny/x4/pennant.png, OUT by default) with the pole's foot and top where the original's
are, so Style.art draws it in the original's place at the original's size. The camera looks 16
degrees down, the middle of the town views' slants (11 to 26, Plots.view_factory); a pole stands the
same at all of them.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opts = dict(a.split("=", 1) for a in argv if "=" in a)
paths = [a for a in argv if "=" not in a]
OUT = paths[0] if paths else os.path.join(ROOT, "assets", "town", "ny", "x4", "pennant.png")

SCALE = 4
CELL = (63 * SCALE, 54 * SCALE)
# The original's pole, in its cell's pixels: the middle of columns 27..30, from y 7 to y 46.
FOOT = (29.0 * SCALE, 46.5 * SCALE)
TOP_Y = 7.0 * SCALE
ELEV = math.radians(16)
# The town views' factory light until 2026-12-28; in the lower sun they have now (34 up) the pole's
# shadow would run out of the cell.
SUN, SUNEL, ENERGY, SKY = math.radians(80), math.radians(50), 3.9, 0.6

POLE_H = 1.0            # the pole, foot to top, in world units
PX = POLE_H / 39.5      # one of the original's pixels in world units


def material(name, rgb, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def mesh_object(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def pole():
    """An eight-sided pole, a little thinner at the top, with a small round cap."""
    r0, r1, n = 2.1 * PX, 1.7 * PX, 8
    verts, faces = [], []
    for k, (z, r) in enumerate([(0.0, r0), (POLE_H + 0.6 * PX, r1)]):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    verts.append((0, 0, POLE_H + 1.6 * PX))
    for i in range(n):
        faces.append((n + i, n + (i + 1) % n, 2 * n))
    # The wood: a warm mid brown (the original's pole is orange-brown with a light stripe).
    return mesh_object("pole", verts, faces, material("wood", (0.33, 0.12, 0.03), 0.65), smooth=True)


def cloth():
    """The pennant: a strip from the pole's top to a point 23 of the original's pixels to the right,
    its outline traced from the original's rows (CLOTH_TOP, CLOTH_FOOT): 12 deep at the pole, sagging to 15 a
    third of the way out, then narrowing as its tail curls up to the point; it folds in depth along
    its length."""
    nu, nv = 30, 8
    length = 23 * PX

    def at(table, x):
        for (x0, y0), (x1, y1) in zip(table, table[1:]):
            if x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return table[-1][1]

    verts, index = [], {}
    for i in range(nu + 1):
        u = i / nu
        zt = POLE_H - at(CLOTH_TOP, u * 23) * PX
        zf = POLE_H - at(CLOTH_FOOT, u * 23) * PX
        for j in range(nv + 1):
            v = j / nv
            x = 2.0 * PX + u * length
            # Folds in depth, two along it, deeper towards the tail, twisting a little across it, so
            # the facets catch the light in bands as the original's dark folds.
            fold = math.sin(2 * math.pi * (1.7 * u - 0.08)) * (0.3 + 0.7 * u)
            y = (3.0 * fold + 0.9 * (v - 0.5) * math.cos(2 * math.pi * 1.7 * u) * u) * PX
            z = zt + (zf - zt) * v
            index[(i, j)] = len(verts)
            verts.append((x, y, z))
    faces = []
    for i in range(nu):
        for j in range(nv):
            faces.append((index[(i, j)], index[(i + 1, j)], index[(i + 1, j + 1)], index[(i, j + 1)]))
    ob = mesh_object("cloth", verts, faces, material("cloth", (0.16, 0.16, 0.15), 0.95))
    return ob


# The original's cloth, read from frame 60: its top and foot in pixels below the pole's top, by
# pixels out from the pole.
CLOTH_TOP = [(0, 0), (2, 1), (4, 2), (6, 3), (7, 4), (9, 5), (12, 6), (15, 5), (17, 3), (19, 2), (21, 2), (23, 4)]
CLOTH_FOOT = [(0, 12), (3, 13), (5, 14), (7, 15), (10, 14), (13, 13), (14, 12), (15, 11), (16, 9), (17, 8),
              (18, 7), (20, 5), (23, 4)]


def grass():
    """A tuft of faceted blades round the pole's foot, the original's green, about seven of its pixels
    high and twelve across."""
    import random
    rnd = random.Random(7)
    verts, faces = [], []
    for k in range(34):
        a = 2 * math.pi * k / 17 + rnd.uniform(-0.2, 0.2)
        r = rnd.uniform(0.6, 5.5) * PX
        x, y = r * math.cos(a), r * math.sin(a) * 0.7
        h = rnd.uniform(4.0, 8.0) * PX
        w = rnd.uniform(1.0, 1.6) * PX
        lean = rnd.uniform(0.6, 2.4) * PX
        dx, dy = math.cos(a) * lean, math.sin(a) * lean
        t = a + math.pi / 2
        b0 = len(verts)
        verts += [(x - math.cos(t) * w / 2, y - math.sin(t) * w / 2, 0.0),
                  (x + math.cos(t) * w / 2, y + math.sin(t) * w / 2, 0.0),
                  (x + dx, y + dy, h)]
        faces.append((b0, b0 + 1, b0 + 2))
    return mesh_object("grass", verts, faces, material("grass", (0.1, 0.3, 0.025), 0.9))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
pole()
cloth()
grass()

sc.render.engine = "CYCLES"
sc.cycles.samples = int(opts.get("samples", 96))
sc.cycles.use_denoising = True
try:
    sc.cycles.device = "GPU"
except Exception:
    pass
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = CELL
sc.render.filter_size = 1.2

bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
ground = bpy.context.active_object
ground.is_shadow_catcher = True

w = bpy.data.worlds.new("sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = SKY
sc.world = w

# The camera: orthographic, looking along +y and ELEV down, scaled so the pole spans the original's
# rows and shifted so its foot lands on the original's.
look = Vector((0, math.cos(ELEV), -math.sin(ELEV)))
up = Vector((0, math.sin(ELEV), math.cos(ELEV)))
right = Vector((1, 0, 0))
ppu = (FOOT[1] - TOP_Y) / (POLE_H * math.cos(ELEV))
cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = CELL[0] / ppu
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
centre = right * ((CELL[0] / 2 - FOOT[0]) / ppu) + up * ((FOOT[1] - CELL[1] / 2) / ppu)
cam.location = centre - look * 20
cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

toward = Vector((math.sin(SUN) * math.cos(SUNEL), math.cos(SUN) * math.cos(SUNEL), math.sin(SUNEL)))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = ENERGY
sun.angle = math.radians(2.0)
sun_obj = bpy.data.objects.new("sun", sun)
sc.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
# Two renders, with the ground's shadow and without, so the shadow can be laid at the town factories'
# strength (make_factories.py SHADOW: the picture's shadows darken the sand by 40 %).
import numpy as np
full_path, body_path = OUT[:-4] + "_full.png", OUT[:-4] + "_body.png"
sc.render.filepath = full_path
bpy.ops.render.render(write_still=True)
ground.hide_render = True
sc.render.filepath = body_path
bpy.ops.render.render(write_still=True)


def pixels(path):
    img = bpy.data.images.load(path)
    a = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(a)
    return img, a.reshape(img.size[1], img.size[0], 4)


_, full = pixels(full_path)
img, body = pixels(body_path)
ba, fa = body[..., 3], full[..., 3]
shadow = np.where(ba < 0.999, np.clip((fa - ba) / np.maximum(1 - ba, 1e-3), 0, 1), 0) * 0.4
out = body.copy()
out[..., 3] = ba + (1 - ba) * shadow
# The colour was written straight (unpremultiplied); keep the body's colour where it stands.
out[..., :3] = np.where(ba[..., None] > 1e-3, body[..., :3], 0)
img.pixels.foreach_set(out.ravel())
img.filepath_raw = OUT
img.file_format = "PNG"
img.save()
os.remove(full_path)
os.remove(body_path)
print("PENNANT", OUT, CELL)
