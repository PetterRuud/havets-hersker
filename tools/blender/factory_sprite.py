"""A Tripo factory rendered for the user's town picture (Plots.town_picture): seen from above at the
picture's slant, lit from the right as the picture's houses are (their right faces light, their
left ones in shade), with its shadow falling on the ground to the left. Two PNGs come out, both with a clear background: OUT (the building
and its shadow, the shadow black in the alpha) and OUT with _body before .png (the building alone,
for its outline and its tint in tools/comfyui/town/make_factories.py).

    Blender -b -P tools/blender/factory_sprite.py -- IN.glb OUT.png [yaw=DEG] [elev=DEG] [sun=DEG] [sunel=DEG]
        [energy=W] [sky=S] [base=F] [samples=N] [size=PX]

yaw turns the model about the vertical before it is seen (Tripo stands a building square to its
axes, so a corner view is a turn of 45 + 90 n). elev is the camera's slant above the ground (30).
sun is the light's bearing clockwise from the camera's line of sight (80: from the right, a little
behind) and sunel its height (50); energy its strength (4) and sky the fill light's (0.3), chosen
by eye against the user's town picture's factories (tools/comfyui/refs/town_user.png). base=F
drops the faces lying in the lowest F of its height, a plate Tripo stood it on. ortho=W fixes the
camera's width in world units (the model is 2 across), so renders at different slants share one scale;
OUT with .json for .png then gives that scale (px_per_unit) and where the model's base middle, its
point on the ground, falls in the picture (anchor, in pixels from the top left). warm=1 lights it with the
town views' low yellow sun and blue sky (town_view.py) instead of white ones, and writes the building
in even daylight as well (_flat).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town_surfaces  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
opts = dict(a.split("=", 1) for a in argv[2:] if "=" in a)
yaw = math.radians(float(opts.get("yaw", 0)))
elev = math.radians(float(opts.get("elev", 30)))
sun = math.radians(float(opts.get("sun", 80)))
sunel = math.radians(float(opts.get("sunel", 50)))
base = float(opts.get("base", 0))
size = int(opts.get("size", 1024))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.parent = None
obj.data.transform(obj.matrix_world)
obj.matrix_world.identity()
for o in list(bpy.context.scene.objects):
    if o is not obj:
        bpy.data.objects.remove(o)

# Stand it on the ground, two units across its larger side, turned by yaw.
pts = [v.co for v in obj.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
if base > 0:
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    cut = lo.z + (hi.z - lo.z) * base
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) <= cut], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    pts = [v.co for v in obj.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
s = 2.0 / max(hi.x - lo.x, hi.y - lo.y)
obj.data.transform(__import__("mathutils").Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
obj.data.transform(__import__("mathutils").Matrix.Scale(s, 4))
obj.data.transform(__import__("mathutils").Matrix.Rotation(yaw, 4, "Z"))
height = (hi.z - lo.z) * s

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(opts.get("samples", 128))
sc.cycles.use_denoising = True
town_surfaces.render_on_gpu(sc)
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = size

# The ground only takes the shadow.
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
ground = bpy.context.active_object
ground.is_shadow_catcher = True

w = bpy.data.worlds.new("sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.30, 0.42, 0.66, 1) if "warm" in opts else (0.72, 0.8, 0.9, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = float(opts.get("sky", 0.3))
sc.world = w

# The camera looks along +y from the -y side (the model's front, the view Tripo was given).
look = Vector((0, math.cos(elev), -math.sin(elev)))
target = Vector((0, 0, height * 0.42))
cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = float(opts["ortho"]) if "ortho" in opts else max(3.6, height * 1.5)
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
cam.location = target - look * 20
cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

# The sun: where it stands, turned clockwise (seen from above) from the line of sight; its light
# runs the other way.
toward = Vector((math.sin(sun) * math.cos(sunel), math.cos(sun) * math.cos(sunel), math.sin(sunel)))
light_dir = -toward
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = float(opts.get("energy", 4))
sun_data.angle = math.radians(2.0)
if "warm" in opts:
    sun_data.color = (1.0, 0.89, 0.72)
sun_obj = bpy.data.objects.new("sun", sun_data)
sc.collection.objects.link(sun_obj)
sun_obj.rotation_euler = light_dir.to_track_quat("-Z", "Y").to_euler()

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
ground.hide_render = True
sc.render.filepath = out[:-4] + "_body.png"
bpy.ops.render.render(write_still=True)
if "warm" in opts:
    # The building once more in even daylight, _flat: which of it is grey wall, whatever the sun's colour.
    sun_obj.hide_render = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    sc.render.filepath = out[:-4] + "_flat.png"
    bpy.ops.render.render(write_still=True)
# The base middle (the origin) seen by the orthographic camera: straight below the target, so the
# middle column, and lower by the target's height along the camera's up.
px_per_unit = size / cam_data.ortho_scale
anchor = [size / 2, size / 2 + target.z * math.cos(elev) * px_per_unit]
import json
json.dump({"px_per_unit": px_per_unit, "anchor": anchor, "elev": math.degrees(elev)}, open(out[:-4] + ".json", "w"))
print("FACES", len(obj.data.polygons), "HEIGHT", round(height, 3))
