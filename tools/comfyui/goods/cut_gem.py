"""The luxury goods' brilliant (XGOODS1 frame 12), cut after the original's picture, as a model for make_sheet.py:

    Blender -b -P tools/comfyui/goods/cut_gem.py -- tools/comfyui/goods/x_luxury_cut.glb

The original's stone is a rounded one, wide at the shoulder and drawn in to a blunt foot a little right of its
middle, white on the left, clear blue-grey in the middle and deep blue down its right side. The outline and the
points where its facets meet are set in the original's pixels (24 x 24, y down); the facets between them are
triangles, each in one colour of the original's by where it lies. It stands on its foot, its face to +x, as the
Tripo models do.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "icons", "commands"))
import build_front as F  # noqa: E402

OUTLINE = [(6.0, 3.0), (9.8, 2.6), (13.6, 3.2), (16.4, 5.6), (17.9, 8.6), (17.4, 11.6), (15.6, 15.2), (13.6, 18.6), (11.8, 20.6),
           (9.4, 20.4), (7.2, 17.4), (4.8, 13.6), (2.6, 10.2), (2.4, 7.4), (3.8, 5.0)]
# Inside: the table's corners, then the girdle's, then the pavilion's. (x, y, height)
INNER = [(6.8, 5.8, 3.2), (10.4, 5.2, 3.4), (13.4, 6.4, 3.1), (12.6, 8.8, 3.6), (8.6, 9.0, 3.9), (5.4, 8.2, 3.2), (15.2, 9.4, 2.2),
         (10.8, 11.8, 3.6), (7.0, 12.0, 2.9), (13.8, 13.2, 2.3), (10.6, 16.2, 2.0)]
WHITE, PALE, LILAC, GREY, BLUE, DEEP = "ffffff", "e2e6f2", "aab2ec", "a8b0bc", "5f8fc0", "336a98"


def colour(i, c):
    """White at the left, lilac and grey glints in the middle, the blues down the right side."""
    x, y = c.x, -c.y
    side = (x - 10.2) + (y - 9.0) * 0.28          # how far over to the dark side
    if side > 5.2:
        return DEEP
    if side > 3.2:
        return BLUE if i % 2 else DEEP
    if side > 1.2:
        return (GREY, LILAC, PALE, BLUE)[i % 4]
    if side > -2.5:
        return (WHITE, LILAC, PALE, WHITE, GREY)[i % 5]
    return PALE if i % 4 == 1 else WHITE


bpy.ops.wm.read_factory_settings(use_empty=True)
flat = [Vector((x, -y)) for x, y in OUTLINE] + [Vector((x, -y)) for x, y, _ in INNER]
n = len(OUTLINE)
points, _, faces, _, _, _ = delaunay_2d_cdt(flat, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-5)
height = [0.0] * n + [h for _, _, h in INNER]
names = [WHITE, PALE, LILAC, GREY, BLUE, DEEP]
verts = [(p.x, p.y, height[i]) for i, p in enumerate(points)]
o = F.mesh(verts, faces, [F.P(c, 0.25) for c in names], lambda i, c: names.index(colour(i, c)), "gem")
# Up from lying to standing, its face to +x.
o.data.transform(Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"))
bpy.ops.export_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index("--") + 1]), export_format="GLB")
