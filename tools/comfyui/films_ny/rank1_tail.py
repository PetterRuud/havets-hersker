"""The first promotion film's man has his fox's tail on his right side; Tripo hung it on his left. Cut off, turned over
and hung where the original has it, a quarter longer.

    Blender -b -P tools/comfyui/films_ny/rank1_tail.py -- IN.glb OUT.glb
"""
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
MID = -0.058                     # the middle of his head, to the side
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
o.data.transform(o.matrix_world)
o.parent, o.matrix_world = None, Matrix.Identity(4)
bm = bmesh.new()
bm.from_mesh(o.data)
# The tail hangs free of his hair from the cap down: out of this line, at every height.
UP, OUT = (0.28, 0.285, 0.30, 0.31, 0.33, 0.36, 0.40, 0.445), (0.050, 0.042, 0.035, 0.029, 0.023, 0.0165, 0.0175, 0.0155)
sel = [f for f in bm.faces if all(0.281 < v.co.z < 0.445 and v.co.x < 0.0 and v.co.y > np.interp(v.co.z, UP, OUT) for v in f.verts)]
keep = {f.index for f in sel}
tail = bm.copy()
tail.faces.ensure_lookup_table()
bmesh.ops.delete(tail, geom=[f for f in tail.faces if f.index not in keep], context="FACES")
bmesh.ops.delete(bm, geom=sel, context="FACES")
bm.to_mesh(o.data)
bm.free()
top = max((v.co for v in tail.verts), key=lambda c: c.z).copy()
print("TAIL", len(tail.verts))
pivot = Vector((top.x, top.y, top.z - 0.012))
swing = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(34), 4, "X") @ Matrix.Scale(1.22, 4) @ Matrix.Translation(-pivot)
flip = Matrix.Translation((0, 2 * MID, 0)) @ Matrix.Diagonal((1, -1, 1, 1))
bmesh.ops.transform(tail, matrix=Matrix.Translation((0, 0.012, 0)) @ flip @ swing, verts=tail.verts)
bmesh.ops.reverse_faces(tail, faces=tail.faces)
me = bpy.data.meshes.new("tail")
tail.to_mesh(me)
t = bpy.data.objects.new("tail", me)
bpy.context.collection.objects.link(t)
me.materials.append(o.data.materials[0])
for ob in list(bpy.context.scene.objects):
    ob.select_set(ob in (o, t))
bpy.context.view_layer.objects.active = o
bpy.ops.object.join()
bpy.ops.export_scene.gltf(filepath=out, use_selection=True)
