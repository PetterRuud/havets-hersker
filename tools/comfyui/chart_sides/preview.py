"""A row of GLBs side by side, each two units across, seen three-quarter from 30 degrees up, to check
what Tripo made and how each model stands after import.

    Blender -b -P preview.py -- OUT.png A.glb B.glb ...
"""
import math
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, paths = argv[0], argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.context.view_layer.update()
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    for o in new:
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o)
    pts = [v.co for v in ob.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ob.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    ob.data.transform(Matrix.Scale(2.0 / max(hi - lo), 4))
    return ob


import os as _os
for i, p in enumerate(paths):
    ob = load(p)
    for _ax in "XYZ":
        _a = float(_os.environ.get("R" + _ax, 0))
        if _a:
            ob.data.transform(Matrix.Rotation(math.radians(_a), 4, _ax))
    ob.location = (i * 2.6, 0, 0)

w = bpy.data.worlds.new("sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
sc.world = w
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 3.5
so = bpy.data.objects.new("sun", sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(40), 0, math.radians(30))

import os
elev = math.radians(float(os.environ.get("ELEV", 30)))
az = 0.0
look = Vector((math.sin(az) * math.cos(elev), math.cos(az) * math.cos(elev), -math.sin(elev)))
cd = bpy.data.cameras.new("cam")
cd.type = "ORTHO"
n = len(paths)
cd.ortho_scale = n * 2.6
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
mid = Vector(((n - 1) * 1.3, 0, 0.6))
cam.location = mid - look * 30
cam.rotation_euler = look.to_track_quat("-Z", "Y" if abs(look.z) < 0.99 else "X").to_euler()
cd.clip_end = 100
sc.camera = cam
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = 260 * n
sc.render.resolution_y = 300
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
