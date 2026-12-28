"""A Tripo ship or building (from tools/comfyui) made ready for the game's harbor: its parts joined, turned so
its bow points along +x with the deck up, as long as LowpolyBuilder's hull of that type, its keel
at the builder's keel, and its texture baked into one colour per face (the game's ships are flat
facets in vertex colours, HarborScene.FLAT_SHADER). The texture and the materials go.

    Blender -b -P tools/blender/tripo_to_flat.py -- IN.glb OUT.glb LENGTH [flip] [height=H] [cut=Z] [palette=N]

The bow is found by itself (the end with less in its last slice); flip overrides a wrong guess.
LENGTH is the overall length, bowsprit included; height=H caps the height from keel to masthead, so a
ship with a tall rig is scaled down to the built one's height instead (LowpolyBuilder.HULLS "tall"
+ 1.25). flip turns it end for end from the guess. cut=Z drops every face above Z (in the game's units, after scaling), leaving the hull.
palette=N snaps every face to one of N colours (k-means over the faces, by area), for the few plain
colours of the user's harbor picture instead of the texture's mottling.

    Blender -b -P tools/blender/tripo_to_flat.py -- IN.glb OUT.glb WIDTH building [base=F] [turn=DEG]

building: no bow to find; WIDTH is its width across x (height=H caps its height, as for a ship), it
stands on z 0 (the ground), and turn=DEG turns it about the vertical first. base=F drops the flat plate Tripo stands a building on: every face
lying in the lowest F of its height that is grass green. gain=G scales the grey faces' colour (below 1
darker), to match the picture's stone and plaster under the game's light; coloured faces keep theirs.
drop=R,G,B,T drops everything standing on the footprint of the faces of a colour within T (summed over
the channels) of R,G,B, after scaling: a part the redraw made up, such as the shipyard's sand square
drawn as a block.
"""
import math
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out, length = argv[0], argv[1], float(argv[2])
flip = "flip" in argv[3:]
building = "building" in argv[3:]
drop = next(([float(x) for x in a[5:].split(",")] for a in argv[3:] if a.startswith("drop=")), None)
gain = next((float(a[5:]) for a in argv[3:] if a.startswith("gain=")), 1.0)
base = next((float(a[5:]) for a in argv[3:] if a.startswith("base=")), None)
turn_deg = next((float(a[5:]) for a in argv[3:] if a.startswith("turn=")), 0.0)
height = next((float(a[7:]) for a in argv[3:] if a.startswith("height=")), None)
palette = next((int(a[8:]) for a in argv[3:] if a.startswith("palette=")), 0)
cut = next((float(a[4:]) for a in argv[3:] if a.startswith("cut=")), None)
# The builder's keel lies 0.55 under the waterline (LowpolyBuilder._hull).
KEEL = -0.55
SAIL = (0.96, 0.95, 0.91)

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
obj.matrix_world = Matrix.Identity(4)

# The texture to sample: the first image feeding a material.
image = next((n.image for m in obj.data.materials if m and m.use_nodes for n in m.node_tree.nodes
              if n.type == "TEX_IMAGE" and n.image), None)
w, h = image.size
pixels = np.array(image.pixels[:], dtype=np.float32).reshape(h, w, image.channels)

bm = bmesh.new()
bm.from_mesh(obj.data)
uv = bm.loops.layers.uv.active


def sample(u, v):
    x = int((u % 1.0) * (w - 1))
    y = int((v % 1.0) * (h - 1))
    return pixels[y, x, :3]


colours = []
for f in bm.faces:
    uvs = [l[uv].uv for l in f.loops]
    mid = sum((Vector(p) for p in uvs), Vector((0, 0))) / len(uvs)
    # The face's middle and its corners pulled halfway in, averaged: the face's own colour.
    picks = [sample(*mid)] + [sample(*(mid + (Vector(p) - mid) * 0.5)) for p in uvs]
    c = np.mean(picks, axis=0)
    # Canvas: Tripo's sails come out a dull grey; pale, unsaturated faces take the builder's sail
    # colour (LowpolyBuilder.SAIL), shaded by how light they were, so they match the other ships.
    if not building and c.max() > 0.55 and c.max() - c.min() < 0.12:
        c = np.array(SAIL) * (0.88 + 0.12 * min(1.0, float(c.max()) / 0.8))
    colours.append(c)
if palette:
    data = np.array(colours)
    weight = np.array([f.calc_area() for f in bm.faces]) + 1e-9
    rng = np.random.default_rng(1)
    centres = data[rng.choice(len(data), palette, replace=False, p=weight / weight.sum())]
    for _ in range(30):
        near = np.argmin(((data[:, None, :] - centres[None]) ** 2).sum(-1), axis=1)
        for k in range(palette):
            mine = near == k
            if mine.any():
                centres[k] = np.average(data[mine], axis=0, weights=weight[mine])
    colours = list(centres[near])
    print("PALETTE", [tuple(round(float(x), 2) for x in c) for c in centres])
# Only the grey faces (stone, plaster): a roof or a painted part keeps its colour.
colours = [np.clip(np.array(c) * (gain if max(c) - min(c) < 0.12 else 1.0), 0.0, 1.0) for c in colours]
# Flat facets: every corner of a face carries the face's colour, so it does not bleed into its
# neighbours.
col = bm.loops.layers.float_color.new("Col")
for f, c in zip(bm.faces, colours):
    for l in f.loops:
        l[col] = (float(c[0]), float(c[1]), float(c[2]), 1.0)

if building:
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.radians(turn_deg), 4, "Z"), verts=bm.verts)
    if base is not None:
        z_lo = min(v.co.z for v in bm.verts)
        z_hi = max(v.co.z for v in bm.verts)
        floor = z_lo + (z_hi - z_lo) * base
        # Its faces are low and grass green; a building's own low faces are not.
        green = {f.index for f, c in zip(bm.faces, colours) if c[1] > c[0] * 1.08 and c[1] > c[2] * 1.08}
        plate = [f for f in bm.faces if f.index in green and max(v.co.z for v in f.verts) <= floor]
        print("BASE", len(plate), "faces dropped")
        bmesh.ops.delete(bm, geom=plate, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    k = length / (hi.x - lo.x)
    if height is not None:
        k = min(k, height / (hi.z - lo.z))
    centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for v in bm.verts:
        v.co = (v.co - centre) * k
else:
    # Long axis along x, bow at +x.
    lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    size = hi - lo
    turn = Matrix.Identity(4)
    if size.y > size.x:
        turn = Matrix.Rotation(math.pi / 2, 4, "Z")
    bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
    # The bow: the bowsprit's end has far less in its outermost slice than the stern's transom.
    xs = [v.co.x for v in bm.verts]
    x_lo, x_hi = min(xs), max(xs)
    slice_w = (x_hi - x_lo) * 0.08
    at_hi = sum(1 for x in xs if x > x_hi - slice_w)
    at_lo = sum(1 for x in xs if x < x_lo + slice_w)
    if (at_hi > at_lo) != flip:
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi, 4, "Z"), verts=bm.verts)
    print("ENDS", at_lo, at_hi)
    lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    k = length / (hi.x - lo.x)
    if height is not None:
        k = min(k, height / (hi.z - lo.z))
    centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for v in bm.verts:
        v.co = (v.co - centre) * k + Vector((0, 0, KEEL))

if drop is not None:
    # After scaling, so the model keeps the size it had with it. Everything standing on the footprint
    # of the faces of that colour goes: the block's shaded sides are near the wood's colour, and the
    # model is one connected mesh, so neither the colour nor the piece alone finds them.
    r, g, b, tol = drop
    tan = [f for f in bm.faces if sum(abs(f.loops[0][col][i] - (r, g, b)[i]) for i in range(3)) < tol]
    # Only its large faces mark the footprint: log ends and post tops of a near colour are small.
    if tan:
        areas = sorted(f.calc_area() for f in tan)
        big = areas[int(len(areas) * 0.8)]
        tan = [f for f in tan if f.calc_area() >= big]
    if tan:
        xs = [v.co.x for f in tan for v in f.verts]
        ys = [v.co.y for f in tan for v in f.verts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        pad = 0.02 * max(x1 - x0, y1 - y0)
        gone = [f for f in bm.faces if x0 - pad <= f.calc_center_median().x <= x1 + pad
                and y0 - pad <= f.calc_center_median().y <= y1 + pad]
        print("DROP", len(gone), "faces on", [round(x, 2) for x in (x0, x1, y0, y1)])
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")

if cut is not None:
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > cut], context="FACES")

bm.to_mesh(obj.data)
bm.free()
obj.data.color_attributes.active_color = obj.data.color_attributes["Col"]
obj.data.materials.clear()
for f in obj.data.polygons:
    f.use_smooth = False
print("FLAT", len(obj.data.polygons), "faces, size", [round(x, 2) for x in obj.dimensions], "flip" if flip else "", "cut", cut)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=False, export_vertex_color="ACTIVE",
                          export_active_vertex_color_when_no_material=True, export_normals=True,
                          export_texcoords=False, export_materials="NONE")
