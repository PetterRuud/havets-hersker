"""The spices (GOODS frame 3), after the original's picture, as a model for make_sheet.py:

    Blender -b -P tools/comfyui/goods/spice_mill.py -- tools/comfyui/goods/spices_mill.glb

The original has a wooden pepper mill with a steel crank, and behind it to the left a heap of ground spice, as
high as the mill's body. The measures are the original's pixels: x from the frame's middle, z up from its foot.
It stands with its face to +x, as the Tripo models do.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "icons", "commands"))
import build as B  # noqa: E402
import build_front as F  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
wood, light, deep, steel, dark = F.P("8e5626", 0.45), F.P("bc7c4a", 0.4), F.P("5e3614", 0.55), F.P("dcdee0", 0.3, 0.2), F.P("000000", 1.0)
X = 2.6
BODY = [(0, 0), (4.6, 0), (4.8, 0.5), (4.8, 9.2), (4.4, 10.2), (3.2, 10.9), (2.2, 11.4), (2.2, 12.2)]
out = [B.lathe(BODY + [(0, 12.2)], wood, segs=14, at=(X, 0, 0), name="body"),
       B.lathe([(0, 12.0), (2.2, 12.0), (3.3, 13.0), (3.6, 14.4), (3.1, 15.8), (1.8, 16.7), (0, 17.0)], light, segs=14, at=(X, 0, 0), name="dome")]
for z in (1.4, 8.6):
    out.append(B.cyl(4.95, 0.7, at=(X, 0, z), material=deep, segs=14, name="band"))
# The crank: up from the dome, out to the right and up again to its knob.
out.append(B.tube([(X, 0, 16.6), (X, 0, 18.2), (X + 1.2, 0, 18.9), (X + 5.4, 0, 19.2), (X + 6.8, 0, 20.4), (X + 7.4, 0, 21.8)], 0.62, steel, segs=6, name="crank"))
out.append(B.uvsphere(1.15, at=(X + 7.6, 0, 22.4), material=steel, segs=10, rings=7, name="knob"))
# A dark copy just behind the mill and to its left, which is the original's line between it and the heap.
out.append(B.lathe([(r + (0.2 if r else 0), z) for r, z in BODY] + [(3.6, 13.0), (3.8, 14.4), (3.2, 16.0), (0, 17.2)], dark, segs=14, at=(X - 0.4, 1.6, 0), name="gap"))
# The heap: a steep cone of small facets in three browns, its top beside the mill's shoulder.
rnd = random.Random(7)
rings, segs = 7, 22
verts, faces = [(-3.4, 11.0, 11.6)], []
for j in range(1, rings + 1):
    t = j / rings
    for i in range(segs):
        a = 2 * math.pi * i / segs
        r = 9.2 * t * (1 + rnd.uniform(-0.05, 0.05))
        verts.append((-3.4 + r * math.cos(a), 11.0 + 0.6 * r * math.sin(a), max(0.0, 11.6 * (1 - t ** 1.15) + (rnd.uniform(-0.35, 0.35) if j < rings else 0))))
for i in range(segs):
    faces.append((0, 1 + i, 1 + (i + 1) % segs))
    for j in range(rings - 1):
        a, b = 1 + j * segs + i, 1 + j * segs + (i + 1) % segs
        faces += [(a, a + segs, b + segs), (a, b + segs, b)]
F.mesh(verts, faces, [F.P(c, 0.9) for c in ("855020", "70421a", "9a6030")], lambda i, c: rnd.choice((0, 0, 1, 2)), "heap")
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(Matrix.Rotation(math.radians(90), 4, "Z"))
bpy.ops.export_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index("--") + 1]), export_format="GLB")
