"""The small news board's sailor made ready for his films (sailor_films.py): Tripo's full mesh cut off at
the hips (the films show him from the chest up), brought down to FACES with the face kept denser, given
a skeleton of the upper body with the fingers (Mixamo's names) and Blender's heat weights, and a mouth
that opens: the lip line cut, the lips folded in, teeth and a tongue behind them, and two shape keys:
"open" lets the lower lip and the jaw down, "round" draws the mouth together.

    Blender -b -P tools/comfyui/news_ny/sailor_model.py -- RAW.glb OUT.glb

RAW.glb is the model as Tripo Studio's text to model gave it (the words are in README.md); it is not kept,
OUT (models/sailor.glb) is. Tripo's own rigging failed on this mesh (December 29, 2026), so the joints
were read off square views of him (SPINE, ARM, HAND). He stands on z 0 facing +x, his left hand to +y, 1 high.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

RAW, OUT = [os.path.abspath(a) for a in sys.argv[sys.argv.index("--") + 1:][:2]]
FACES, TEXTURE = 90000, 2048
CUT = 0.62  # of his height, from the floor
P = "mixamorig:"
# The mouth: the lip line's height, half its width, how far the skin goes with the lips.
LIP, HALF = 0.8937, 0.0140
OPEN, JAW, UPPER = 0.0098, 0.0085, 0.0032  # how far the lower lip and the jaw go down at 1, and the upper lip up
CHIN = 0.8655

# The trunk's joints (z; x is the middle of him there) and the arm's (y, z).
SPINE = (("Hips", None, 0.55), ("Spine", "Hips", 0.62), ("Spine1", "Spine", 0.68), ("Spine2", "Spine1", 0.745),
         ("Neck", "Spine2", 0.838), ("Head", "Neck", 0.882), ("HeadTop_End", "Head", 1.0))
ARM = (("Shoulder", "Spine2", 0.028, 0.822), ("Arm", "Shoulder", 0.112, 0.812), ("ForeArm", "Arm", 0.171, 0.668), ("Hand", "ForeArm", 0.240, 0.566))
# The right hand's joints as two pictures of it show them, 0.00016 to the pixel round HAND_AT: from outside
# (its x) and from the front (its x), and the height both have.
HAND_AT, PX = Vector((0.0, -0.27, 0.52)), 0.00016
UP = Vector((0, 0.55, 1)).normalized()
HAND = {"Index": ((738, 648, 520), (752, 668, 630), (752, 712, 712), (740, 752, 780)),
        "Middle": ((662, 562, 515), (672, 604, 685), (670, 648, 780), (665, 688, 865)),
        "Ring": ((585, 528, 520), (588, 560, 680), (576, 590, 770), (565, 618, 845)),
        "Pinky": ((495, 505, 530), (500, 522, 640), (487, 540, 720), (475, 555, 785)),
        "Thumb": ((650, 640, 285), (700, 722, 360), (735, 785, 440), (765, 852, 528))}


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=RAW)
body = max((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: len(o.data.polygons))
body.data.transform(Matrix.Translation((0, 0, 0.5)) @ body.matrix_world)
body.parent = None
body.matrix_world = Matrix.Identity(4)
for o in list(bpy.context.scene.objects):
    if o != body:
        bpy.data.objects.remove(o)
scene = bpy.context.scene
bpy.context.view_layer.objects.active = body


# --- The skeleton ---------------------------------------------------------------------------------

def middle(y, z):
    """The middle of him from front to back at a point of the front view: of the first piece a line meets."""
    dep = bpy.context.evaluated_depsgraph_get()
    ok, a, *_ = scene.ray_cast(dep, Vector((1, y, z)), Vector((-1, 0, 0)))
    ok2, b, *_ = scene.ray_cast(dep, Vector((-1, y, z)), Vector((1, 0, 0)))
    if not (ok and ok2):
        raise SystemExit("nothing at %.3f %.3f" % (y, z))
    return (a.x + b.x) / 2


joints = {}
for name, parent, z in SPINE:
    x = middle(0.0, min(z, 0.985))
    joints[name] = (parent, Vector((x - (0.012 if "Spine" in name or name == "Hips" else 0.0), 0.0, z)))
joints["Neck"][1].x = middle(0.0, 0.850) - 0.006
joints["Head"][1].x = joints["Neck"][1].x + 0.008
joints["HeadTop_End"][1].x = joints["Head"][1].x + 0.01
for side, s in (("Right", -1), ("Left", 1)):
    for name, parent, y, z in ARM:
        joints[side + name] = (parent if parent == "Spine2" else side + parent, Vector((middle(y * s, z), y * s, z)))
    across = Vector((0, UP.z, -UP.y))
    for finger, places in HAND.items():
        for k, (out, front, row) in enumerate(places, 1):
            p = HAND_AT + Vector((1, 0, 0)) * (out - 500) * PX + across * (front - 500) * PX + UP * (500 - row) * PX
            p.y *= -s
            joints["%sHand%s%d" % (side, finger, k)] = (side + "Hand" + ("" if k == 1 else finger + str(k - 1)), p)

arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature"))
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
bones = arm.data.edit_bones
for name, (parent, at) in joints.items():
    b = bones.new(P + name)
    b.head = at
    if parent:
        b.parent = bones[P + parent]
NEXT = {"Hips": "Spine", "Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Neck", "Neck": "Head", "Head": "HeadTop_End"}
for side in ("Right", "Left"):
    NEXT.update({side + "Shoulder": side + "Arm", side + "Arm": side + "ForeArm", side + "ForeArm": side + "Hand", side + "Hand": side + "HandMiddle1"})
    NEXT.update({"%sHand%s%d" % (side, f, k): "%sHand%s%d" % (side, f, k + 1) for f in HAND for k in (1, 2, 3)})
for name, (parent, at) in joints.items():
    b = bones[P + name]
    if name in NEXT:
        b.tail = joints[NEXT[name]][1]
    else:
        b.tail = at + (at - joints[parent][1]).normalized() * 0.008
        b.use_deform = False
bpy.ops.object.mode_set(mode="OBJECT")

# --- The mesh ---------------------------------------------------------------------------------------

bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < CUT and abs(v.co.y) < 0.165], context="VERTS")
bm.to_mesh(body.data)
bm.free()
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
full = len(body.data.polygons)
face = body.vertex_groups.new(name="keep")
for v in body.data.vertices:
    front = smooth((v.co.z - 0.85) / 0.02) * smooth((v.co.x - 0.0) / 0.02)
    face.add([v.index], 1 - 0.85 * front, "REPLACE")
dec = body.modifiers.new("collapse", "DECIMATE")
dec.ratio = FACES / full
dec.vertex_group = "keep"
dec.vertex_group_factor = 1.0
bpy.ops.object.modifier_apply(modifier=dec.name)
body.vertex_groups.remove(body.vertex_groups["keep"])

# The weights, before the mouth is cut open.
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
bare = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups) < 0.01]
print("WEIGHTS", len(body.data.vertices), "points,", len(bare), "without")

# --- The mouth --------------------------------------------------------------------------------------

bm = bmesh.new()
bm.from_mesh(body.data)


def lips(f, reach=0.004):
    c = f.calc_center_median()
    return c.x > 0.03 and abs(c.y) < HALF * 1.15 and abs(c.z - LIP) < reach


def cut(at, normal, reach):
    faces = [f for f in bm.faces if lips(f, reach)]
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=at, plane_no=normal, dist=1e-6)


for y in (-HALF, HALF):
    cut((0, y, 0), (0, 1, 0), 0.0015)
cut((0, 0, LIP), (0, 0, 1), 0.004)
near = [e for e in bm.edges if all(abs(v.co.z - LIP) < 0.006 and v.co.x > 0.03 for v in e.verts)]
bmesh.ops.dissolve_degenerate(bm, dist=2e-6, edges=near)
line = [e for e in bm.edges if all(abs(v.co.z - LIP) < 2e-6 and v.co.x > 0.03 and abs(v.co.y) < HALF + 1e-5 for v in e.verts)]
bmesh.ops.split_edges(bm, edges=line)
part = bm.verts.layers.int.new("part")  # 1 the upper lip's edge, 2 the lower's
rims = {1: [], 2: []}
for e in bm.edges:
    if e.is_boundary and all(abs(v.co.z - LIP) < 2e-6 and v.co.x > 0.03 and abs(v.co.y) < HALF + 1e-5 for v in e.verts):
        k = 1 if e.link_faces[0].calc_center_median().z > LIP else 2
        rims[k].append(e)
        for v in e.verts:
            v[part] = max(v[part], k)
print("LIPS", len(line), len(rims[1]), len(rims[2]))
for k, turn in ((1, 0.0016), (2, -0.0016)):
    edges = rims[k]
    for back, dz in ((0.0022, 0.4), (0.005, 1.0)):
        new = bmesh.ops.extrude_edge_only(bm, edges=edges)["geom"]
        old = {v for e in edges for v in e.verts}
        verts = [g for g in new if isinstance(g, bmesh.types.BMVert)]
        edges = [g for g in new if isinstance(g, bmesh.types.BMEdge) and all(v in verts for v in g.verts)]
        for v in verts:
            v[part] = k
            bow = math.sqrt(max(0.0, 1 - (v.co.y / HALF) ** 2))
            v.co.x -= back * (0.15 + 0.85 * bow)
            v.co.z += turn * dz * bow ** 2
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if any(v[part] for v in f.verts)])
bm.to_mesh(body.data)
bm.free()
body.data.validate()
which = [d.value for d in body.data.attributes["part"].data]
body.data.attributes.remove(body.data.attributes["part"])

body.shape_key_add(name="Basis")
keys = {n: body.shape_key_add(name=n, from_mix=False) for n in ("open", "round")}
FRONT = max(v.co.x for v in body.data.vertices if abs(v.co.z - LIP) < 0.004 and abs(v.co.y) < 0.004)
for i, v in enumerate(body.data.vertices):
    x, y, z = v.co
    if x < 0.0 or z < CHIN - 0.03 or z > LIP + 0.03:
        continue
    upper = which[i] == 1 or (which[i] == 0 and z > LIP)
    out = abs(y) / HALF
    arch = math.sqrt(max(0.0, 1 - min(1.0, out) ** 2))
    ahead = smooth((x - 0.02) / 0.02)
    near = math.exp(-((z - LIP) / 0.009) ** 2) * (1 - smooth((out - 0.9) / 0.9)) * ahead
    # Round: the corners go in, the lips forward.
    keys["round"].data[i].co = x + 0.0035 * near * (1 - 0.5 * min(1.0, out)), y * (1 - 0.30 * near), z
    if upper:
        keys["open"].data[i].co = x, y * (1 - 0.08 * near), z + UPPER * arch * math.exp(-((z - LIP) / 0.006) ** 2) * ahead
        continue
    # The jaw turns about its hinge below the ears: more the farther forward, less out on the cheeks.
    jaw = JAW * smooth((x - 0.005) / 0.05) * smooth((z - (CHIN - 0.028)) / 0.022) * (1 - 0.75 * smooth((abs(y) - 0.012) / 0.028))
    hold = 1 - smooth((out - 0.55) / 0.5) if z > LIP - 0.004 else 1.0  # the corners stay with the cheeks
    hold = 1 - (1 - hold) * math.exp(-((LIP - z) / 0.006) ** 2)
    lip = math.exp(-((LIP - z) / 0.008) ** 2) * ahead
    down = (jaw * (1 - lip) + OPEN * arch * lip) * hold
    keys["open"].data[i].co = x - 0.22 * jaw, y * (1 - 0.08 * near), z - down

for g in list(body.vertex_groups):
    if g.name not in arm.data.bones:
        body.vertex_groups.remove(g)
head = body.vertex_groups[P + "Head"]


# Teeth and a tongue, hung in the head; the lower ones go down with the jaw (the shape key).
def inside(name, verts, faces, colour, rough, down=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = colour + (1,), rough
    # Little light comes in between the lips: a glimmer of their own.
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = colour + (1,), 0.025
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.vertex_groups.new(name=P + "Head").add(range(len(verts)), 1.0, "REPLACE")
    o.shape_key_add(name="Basis")
    k = o.shape_key_add(name="open", from_mix=False)
    for i, v in enumerate(me.vertices):
        k.data[i].co = v.co.x - 0.2 * down, v.co.y, v.co.z - down
    o.parent = arm
    o.modifiers.new("Armature", "ARMATURE").object = arm
    return o


def arch_of(z0, z1, back, wide, n=28):
    """A bow of teeth from z0 to z1, back behind the lips."""
    verts, faces = [], []
    for i in range(n + 1):
        a = math.pi * (i / n - 0.5)
        notch = 0.00025 * (i % 2)
        for z, d in ((z0, 0.0), ((z0 + z1) / 2, 0.0006), (z1, 0.0)):
            verts.append((FRONT - back - 0.016 * (1 - math.cos(a)) + d - notch, wide * math.sin(a), z))
    for i in range(n):
        for j in (0, 1):
            faces.append((3 * i + j, 3 * i + 3 + j, 3 * i + 4 + j, 3 * i + 1 + j))
    return verts, faces


extra = [inside("teeth", *arch_of(LIP - 0.0014, LIP + 0.0055, 0.0072, 0.0128), (0.66, 0.59, 0.47), 0.35),
         inside("teeth_low", *arch_of(LIP - 0.0085, LIP - 0.0028, 0.0100, 0.0086), (0.62, 0.54, 0.43), 0.35, OPEN * 1.05)]
tongue_v, tongue_f = [], []
for i in range(9):
    for j in range(12):
        a, b = math.pi * i / 8, 2 * math.pi * j / 12
        tongue_v.append((FRONT - 0.020 + 0.011 * math.cos(a), 0.0095 * math.sin(a) * math.cos(b), LIP - 0.0045 + 0.0030 * math.sin(a) * math.sin(b)))
for i in range(8):
    for j in range(12):
        tongue_f.append((i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j))
extra.append(inside("tongue", tongue_v, tongue_f, (0.42, 0.11, 0.09), 0.4, OPEN * 0.75))

body.name = body.data.name = "sailor"
for p in body.data.polygons:
    p.use_smooth = True
for image in bpy.data.images:
    if max(image.size) > TEXTURE:
        image.scale(TEXTURE, TEXTURE)
        image.pack()
bpy.ops.object.select_all(action="DESELECT")
for o in [body, arm] + extra:
    o.select_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_image_format="JPEG", export_jpeg_quality=90,
                          export_normals=False, export_morph=True, export_morph_normal=False, export_animations=False)
print("SAILOR %d faces of %d, lips at x %.4f, %d KB" % (len(body.data.polygons), full, FRONT, os.path.getsize(OUT) // 1024))
for n, (parent, at) in joints.items():
    if n.startswith("Right") or n in dict((s[0], 1) for s in SPINE):
        print("JOINT", n, tuple(round(v, 4) for v in at))
