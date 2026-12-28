"""Renders the low-poly cloth flags in Blender: one waving cloth, its grid of vertices made by
make_sheets.py (the original flag's outline and folds), with each design as its texture.

    Blender -b -P tools/comfyui/flags/flag_render.py -- JOB.json

JOB.json holds the cloth ("verts": rows of [x, y, z] in the original frame's pixels, y down and z
away from the viewer; "frame": [w, h]; "margin" pixels round it; "scale" render pixels per frame
pixel), the light and the list of [texture, output] pairs, all rendered in one run.

The view and light follow tools/blender/goods_icon.py and the command icons' flat symbols
(tools/comfyui/icons/commands/icon_render.py): Cycles, Standard view transform, an orthographic
camera, the sky's fill (0.72, 0.8, 0.9) and a sun of energy 4 with a 2 degree disc. The flag faces
the camera as the flat symbols do, so the sun stands as theirs does: at bearing `az` clockwise from
the picture's up (60, from the upper right) and `height` degrees above the cloth's plane (35).
Every face is flat shaded, so the folds read as facets.
"""
import json
import math
import sys

import bpy
from mathutils import Vector

job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
W, H = job["frame"]
M = job.get("margin", 2)
S = job.get("scale", 8)
light = job.get("light", {})

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---- the cloth: frame (x, y, z) to Blender (x, depth, up)
rows = job["verts"]
nv, nu = len(rows) - 1, len(rows[0]) - 1
verts, uvs = [], []
for j, row in enumerate(rows):
    for i, (x, y, z) in enumerate(row):
        verts.append((x, z, -y))
faces, face_uv = [], []
idx = lambda i, j: j * (nu + 1) + i
for j in range(nv):
    for i in range(nu):
        a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
        # alternate the diagonals, as a low-poly sheet does
        tris = [(a, d, b), (b, d, c)] if (i + j) % 2 == 0 else [(a, d, c), (a, c, b)]
        faces += tris
mesh = bpy.data.meshes.new("cloth")
mesh.from_pydata(verts, [], faces)
mesh.update()
uv_layer = mesh.uv_layers.new(name="UVMap")
for poly in mesh.polygons:
    poly.use_smooth = False
    for li in poly.loop_indices:
        vi = mesh.loops[li].vertex_index
        i, j = vi % (nu + 1), vi // (nu + 1)
        uv_layer.data[li].uv = (i / nu, 1.0 - j / nv)
cloth = bpy.data.objects.new("cloth", mesh)
sc.collection.objects.link(cloth)

mat = bpy.data.materials.new("flag")
mat.use_nodes = True
nodes = mat.node_tree.nodes
bsdf = nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 1.0
for name in ("Specular IOR Level", "Specular"):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = 0.0
        break
tex = nodes.new("ShaderNodeTexImage")
tex.interpolation = "Linear"
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
mesh.materials.append(mat)

# ---- render settings, as goods_icon.py
sc.render.engine = "CYCLES"
sc.cycles.samples = int(job.get("samples", 64))
sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = int((W + 2 * M) * S)
sc.render.resolution_y = int((H + 2 * M) * S)
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"

w = bpy.data.worlds.new("sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = light.get("sky", 0.3)
sc.world = w

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = max(W, H) + 2 * M
cam_data.clip_end = 1000
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
cam.location = (W / 2, -200, -H / 2)
cam.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

az, height = math.radians(light.get("az", 60)), math.radians(light.get("height", 35))
toward = Vector((math.sin(az) * math.cos(height), -math.sin(height), math.cos(az) * math.cos(height)))
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = light.get("energy", 4)
sun_data.angle = math.radians(2.0)
sun_obj = bpy.data.objects.new("sun", sun_data)
sc.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

for src, out in job["jobs"]:
    img = bpy.data.images.load(src, check_existing=False)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    bpy.data.images.remove(img)
    print("RENDERED", out)
