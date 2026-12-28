"""The small news board's sailor made ready for his films (sailor_films.py): Tripo's full mesh cut off at
the hips (the films show him from the chest up), brought down to FACES, given the skeleton and the
weights Tripo's rigging put on its small twin, and a mouth that opens: the lip line cut, a strip of
teeth and one of dark between the cuts, and a shape key ("open") that lets the lower lip and the jaw down.

    Blender -b -P tools/comfyui/news_ny/sailor_model.py -- RAW.glb RIGGED.glb OUT.glb

RAW.glb is the model as Tripo's image to model gave it (tripo_make.json "sailor", before slim_glb.py),
RIGGED.glb the answer to
    tripo anim rig SLIM.glb --rig-type biped --spec mixamo --out-format glb
for the slimmed one (25 credits, December 24, 2026). Neither is kept; OUT (models/sailor.glb) is.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

RAW, RIGGED, OUT = [os.path.abspath(a) for a in sys.argv[sys.argv.index("--") + 1:][:3]]
FACES, TEXTURE = 45000, 2048
CUT = 0.45  # of his height, from the floor
# The mouth, measured on a front view of the face (his height 1, his front to +x).
LIP, HALF, SEAM = 0.8826, 0.0158, 0.0007
OPEN, JAW, UPPER = 0.0105, 0.0075, 0.0034  # how far the lower lip and the jaw go down at 1, and the upper lip up
NARROW, CORNER = 0.17, 0.0032  # how much narrower the mouth gets, and how far its corners go down
CHIN = 0.853


def mesh_of(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.context.scene.objects if o not in before]
    return new, max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.polygons))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


bpy.ops.wm.read_factory_settings(use_empty=True)
rig_objs, rigged = mesh_of(RIGGED)
arm = next(o for o in rig_objs if o.type == "ARMATURE")
raw_objs, body = mesh_of(RAW)
body.data.transform(body.matrix_world)
body.parent = None
body.matrix_world = Matrix.Identity(4)
foot = min(v.co.z for v in body.data.vertices)
body.data.transform(Matrix.Translation((0, 0, -foot)))
for o in list(bpy.context.scene.objects):
    if o not in (body, rigged, arm):
        bpy.data.objects.remove(o)

bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < CUT and abs(v.co.y) < 0.2], context="VERTS")
bm.to_mesh(body.data)
bm.free()
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
dec = body.modifiers.new("collapse", "DECIMATE")
dec.ratio = FACES / len(body.data.polygons)
bpy.ops.object.modifier_apply(modifier=dec.name)

# The mouth: the lip line cut three times, the strips between in teeth and dark.
teeth = bpy.data.materials.new("teeth")
dark = bpy.data.materials.new("mouth")
for m, c in ((teeth, (0.78, 0.72, 0.6, 1)), (dark, (0.02, 0.005, 0.005, 1))):
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = c, 0.8
    b.inputs["Specular IOR Level"].default_value = 0.0
    body.data.materials.append(m)
bm = bmesh.new()
bm.from_mesh(body.data)


def lips(f, reach=0.006):
    c = f.calc_center_median()
    return c.x > 0.055 and abs(c.y) < HALF * 1.1 and abs(c.z - LIP) < reach


for y in (-HALF, HALF):
    faces = [f for f in bm.faces if lips(f)]
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y, 0), plane_no=(0, 1, 0))
for z in (LIP + SEAM, LIP, LIP - SEAM):
    faces = [f for f in bm.faces if lips(f)]
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1))
strip = 0
for f in bm.faces:
    c = f.calc_center_median()
    if lips(f) and abs(c.y) < HALF and abs(c.z - LIP) < SEAM and all(abs(v.co.z - LIP) < SEAM * 1.2 for v in f.verts):
        f.material_index = 1 if c.z > LIP else 2
        strip += 1
bm.to_mesh(body.data)
bm.free()
body.shape_key_add(name="Basis")
key = body.shape_key_add(name="open", from_mix=False)
for i, v in enumerate(body.data.vertices):
    x, y, z = v.co
    if x < 0.015 or z < CHIN - 0.03:
        continue
    out = abs(y) / HALF
    round_ = math.cos(min(1.0, out) * math.pi / 2) ** 0.8
    near = (math.exp(-((z - LIP) / 0.009) ** 2) if x > 0.05 else 0.0) * (1 - smooth(out - 1.0))
    # The mouth draws together and its corners go down as it opens: a call, not a smile.
    y1 = y * (1 - NARROW * near)
    down = CORNER * near * min(1.0, out) ** 2
    if z > LIP + SEAM * 0.5:
        up = UPPER * round_ * math.exp(-((z - LIP) / 0.006) ** 2) if x > 0.055 else 0.0
        key.data[i].co.yz = y1, z + up - down
        continue
    if z > LIP - SEAM * 0.5:
        # The teeth's lower edge goes up with the lip: a thin line of them.
        key.data[i].co.yz = y1, z + (0.35 * UPPER * round_ if out < 1.0 and x > 0.055 else 0.0) - down
        continue
    jaw = JAW * smooth((x - 0.015) / 0.04) * smooth((z - (CHIN - 0.03)) / 0.02) * (1 - 0.6 * smooth((abs(y) - 0.015) / 0.03))
    lip = math.exp(-((LIP - z) / 0.007) ** 2) if x > 0.05 else 0.0
    key.data[i].co = x - 0.25 * jaw, y1, z - (jaw * (1 - lip) + OPEN * round_ * lip) - down * (1 - round_)

# The skeleton's weights from the rigged twin.
for g in rigged.vertex_groups:
    body.vertex_groups.new(name=g.name)
bpy.context.view_layer.objects.active = body
mod = body.modifiers.new("weights", "DATA_TRANSFER")
mod.object = rigged
mod.use_vert_data = True
mod.data_types_verts = {"VGROUP_WEIGHTS"}
mod.vert_mapping = "POLYINTERP_NEAREST"
mod.layers_vgroup_select_src, mod.layers_vgroup_select_dst = "ALL", "NAME"
# A mesh with shape keys takes no applied modifier: the weights are read off the evaluated copy.
deps = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(deps).data
names = {g.index: g.name for g in body.vertex_groups}
weights = [[(names[g.group], g.weight) for g in v.groups if g.weight > 0.005] for v in ev.vertices]
body.modifiers.remove(mod)
for i, ws in enumerate(weights):
    for name, w in sorted(ws, key=lambda p: -p[1])[:4]:
        body.vertex_groups[name].add([i], w, "REPLACE")
bpy.data.objects.remove(rigged)
body.name = "sailor"
body.parent = arm
body.modifiers.new("Armature", "ARMATURE").object = arm

for slot in body.material_slots:
    for n in [n for n in slot.material.node_tree.nodes if n.type == "NORMAL_MAP"]:
        for link in list(n.inputs["Color"].links):
            slot.material.node_tree.nodes.remove(link.from_node)
        slot.material.node_tree.nodes.remove(n)
for image in bpy.data.images:
    if max(image.size) > TEXTURE:
        image.scale(TEXTURE, TEXTURE)
        image.pack()
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
arm.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_image_format="JPEG", export_jpeg_quality=88,
                          export_normals=False, export_morph=True, export_morph_normal=False, export_animations=False)
print("SAILOR %d faces, %d in the mouth, unweighted %d, %d KB" % (len(body.data.polygons), strip, sum(not w for w in weights), os.path.getsize(OUT) // 1024))
