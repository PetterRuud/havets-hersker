"""The overhaul's wooden plank and parchment sheet for "Grafikk: ny", rendered in Blender as low-poly
pieces in the banner's light (assets/ui/ny/banner.png: from the upper left), seen straight down.

- The plank: one board 256 x 32 screen units (1 unit = 1 pixel of the 640 x 480 screen), its top
  in long faceted strips along the grain, chamfered edges and chipped ends, a soft shadow down and
  to the right as the original's planks cast on their parchment. Drawn as a nine-slice
  (Style.plank, the dialogs' planks by tools/comfyui/ui/dialogs_ny.py), so it can be any length and
  height with its ends and edges unchanged.
- The parchment: a sheet 640 x 480 units in large flat facets, shaded only (grey), coloured to the
  banner's paper by dialogs_ny.py.

At four pixels a unit (the x4 pictures' scale).

    Blender -b -P tools/comfyui/ui/board_kit.py -- OUT_DIR [seed=N] [samples=N]

writes OUT_DIR/plank0.png to plank2.png (three boards) and OUT_DIR/parchment_shade.png.
"""
import math
import random
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir = argv[0].rstrip("/")
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
seed = int(opts.get("seed", 7))
samples = int(opts.get("samples", 48))
PX = 4  # pixels per screen unit

# The light: from the upper left of the picture, fairly high, as the banner's rolls are lit.
SUN_FROM = Vector((-0.55, 0.45, 0.85)).normalized()


def scene_setup(width_units, height_units, margin):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = int((width_units + 2 * margin) * PX)
    sc.render.resolution_y = int((height_units + 2 * margin) * PX)
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.88, 0.82, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    sc.world = w
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(width_units, height_units) + 2 * margin
    cam_data.clip_end = 200
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    # The picture's x is the world's x, its y down the world's -y; the camera looks straight down.
    cam.location = (width_units / 2, -height_units / 2, 50)
    sc.camera = cam
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(6.0)
    sun = bpy.data.objects.new("sun", sun_data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (-SUN_FROM).to_track_quat("-Z", "Y").to_euler()
    return sc


def flat_material(name, use_vcol):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
    if use_vcol:
        attr = nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "col"
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.75, 0.75, 0.75, 1)
    return mat


# --- The plank ----------------------------------------------------------------------------------
PLANK_L, PLANK_W, PLANK_T = 256.0, 32.0, 3.0
PLANK_MARGIN = 6.0
# Boards of the same make, each its own grain and chips, so planks side by side differ.
PLANK_VARIANTS = 3


def plank(variant):
    rng = random.Random(seed + 100 * variant)
    sc = scene_setup(PLANK_L, PLANK_W, PLANK_MARGIN)
    # Its shadow is cast in dialogs_ny.py, the same on every plank.
    # Across the board: the edge, the chamfer's inner line, and grain lines between (y down).
    chamfer = 1.8
    rows = [0.0, chamfer, 5.5, 9.5, 13.0, 16.5, 20.5, 24.0, 27.0, PLANK_W - chamfer, PLANK_W]
    # Along it: columns of uneven length, the long facets of the grain.
    cols = [0.0, 4.0]
    while cols[-1] < PLANK_L - 30:
        cols.append(cols[-1] + rng.uniform(18, 36))
    cols += [PLANK_L - 4.0, PLANK_L]
    # The chipped ends: each row's end stands in by up to 4 units, a notch here and there.
    def end_inset():
        return rng.choice([0.0, 0.6, 1.2, 2.0, 3.4]) if rng.random() < 0.8 else rng.uniform(3.5, 5.0)
    left = [end_inset() for _ in rows]
    right = [end_inset() for _ in rows]
    grid = []
    for i, x in enumerate(cols):
        line = []
        for j, y in enumerate(rows):
            xx = x
            if i == 0:
                xx = left[j]
            elif i == len(cols) - 1:
                xx = PLANK_L - right[j]
            elif 0 < j < len(rows) - 1 and 1 < i < len(cols) - 2:
                xx = x + rng.uniform(-8.0, 8.0)
            yy = y
            if 1 < j < len(rows) - 2:
                yy = y + rng.uniform(-1.0, 1.0)
            edge = j in (0, len(rows) - 1) or i in (0, len(cols) - 1)
            z = PLANK_T - (1.5 if edge else 0.0) + (0 if edge else rng.uniform(-0.45, 0.45))
            line.append(Vector((xx, -yy, z)))
        grid.append(line)
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in line] for line in grid]
    # Bottom ring, so the board has sides down to the ground.
    ring = [verts[i][0] for i in range(len(cols))] + [verts[-1][j] for j in range(1, len(rows))] + \
        [verts[i][-1] for i in range(len(cols) - 2, -1, -1)] + [verts[0][j] for j in range(len(rows) - 2, 0, -1)]
    base = [bm.verts.new((v.co.x, v.co.y, 0.0)) for v in ring]
    faces = []
    for i in range(len(cols) - 1):
        for j in range(len(rows) - 1):
            a, b, c, d = verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]
            if rng.random() < 0.5:
                faces += [bm.faces.new((a, d, c)), bm.faces.new((a, c, b))]
            else:
                faces += [bm.faces.new((a, d, b)), bm.faces.new((b, d, c))]
    for k in range(len(ring)):
        n = (k + 1) % len(ring)
        try:
            bm.faces.new((ring[k], base[k], base[n], ring[n]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Colour each facet: the wood's brown, each grain strip a little lighter or darker, and the
    # chamfer a touch darker.
    col = bm.loops.layers.color.new("col")
    strip_shade = [rng.choice([0.8, 0.9, 0.97, 1.03, 1.1]) for _ in rows]
    base_rgb = (0.55, 0.37, 0.2)
    for f in bm.faces:
        cy = -sum(v.co.y for v in f.verts) / len(f.verts)
        j = min(range(len(rows) - 1), key=lambda k: abs((rows[k] + rows[k + 1]) / 2 - cy))
        shade = strip_shade[j] * rng.uniform(0.95, 1.05)
        if j in (0, len(rows) - 2):
            shade *= 0.9
        # A byte colour layer holds sRGB; Blender makes it linear for shading.
        rgb = [min(1.0, c * shade) for c in base_rgb]
        for loop in f.loops:
            loop[col] = (*rgb, 1.0)
    mesh = bpy.data.meshes.new("plank")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new("plank", mesh)
    sc.collection.objects.link(obj)
    obj.data.materials.append(flat_material("wood", True))
    # Camera framing: the board plus its margin, the picture's (0, 0) at the board's corner less it.
    cam = sc.camera
    cam.data.ortho_scale = PLANK_L + 2 * PLANK_MARGIN
    cam.location = (PLANK_L / 2, -PLANK_W / 2, 50)
    sc.render.filepath = f"{out_dir}/plank{variant}.png"
    bpy.ops.render.render(write_still=True)


# --- The parchment ------------------------------------------------------------------------------
SHEET_W, SHEET_H = 640.0, 480.0


def parchment():
    rng = random.Random(seed + 1)
    sc = scene_setup(SHEET_W, SHEET_H, 0)
    # Points about 46 units apart, a few far larger facets as the banner's long creases.
    pts = []
    step = 46.0
    y = -step
    while y <= SHEET_H + step:
        x = -step
        while x <= SHEET_W + step:
            pts.append((x + rng.uniform(-18, 18), y + rng.uniform(-18, 18)))
            x += step * rng.uniform(0.8, 1.35)
        y += step * rng.uniform(0.8, 1.2)
    verts, edges, faces, _, _, _ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-4)
    bm = bmesh.new()
    bverts = [bm.verts.new((v.x, -v.y, rng.uniform(-2.2, 2.2))) for v in verts]
    for f in faces:
        try:
            bm.faces.new([bverts[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    mesh = bpy.data.meshes.new("sheet")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new("sheet", mesh)
    sc.collection.objects.link(obj)
    obj.data.materials.append(flat_material("paper", False))
    cam = sc.camera
    cam.data.ortho_scale = SHEET_W
    cam.location = (SHEET_W / 2, -SHEET_H / 2, 50)
    sc.render.film_transparent = False
    sc.render.filepath = f"{out_dir}/parchment_shade.png"
    bpy.ops.render.render(write_still=True)


what = opts.get("only", "all")
if what in ("all", "plank"):
    for v in range(PLANK_VARIANTS):
        plank(v)
if what in ("all", "parchment"):
    parchment()
