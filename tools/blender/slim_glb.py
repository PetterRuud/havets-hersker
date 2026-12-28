"""A fresh Tripo model (H3.1 gives 40 MB: a million faces and 4K maps) made small enough to keep in the
repo: its parts joined, the doubled corners merged, the faces brought down to FACES, flat-shaded (the
references are facets, so the normal map goes, and no normals are written: a glTF without them is flat by
its specification, and the corners stay shared), and its maps brought down to TEXTURE pixels as JPEGs.
Overwrites the file unless OUT is given. Bringing the faces down drags the picture along on flat walls, so
a model with painted patterns (the galleon's stern, films_ny/models/) is given bake=1: the slim one gets a
new layout and the full one's colours are baked onto it.

    Blender -b -P tools/blender/slim_glb.py -- IN.glb [OUT.glb] [faces=14000] [texture=1024] [bake=1]
"""
import os
import sys

import bpy
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
paths = [a for a in argv if "=" not in a]
opts = dict(a.split("=") for a in argv if "=" in a)
src, out = paths[0], paths[-1]
FACES, TEXTURE = int(opts.get("faces", 14000)), int(opts.get("texture", 1024))
BAKE = opts.get("bake", "0") == "1"


def baked(full, slim):
    """The full model's colours on the slim one, laid out anew."""
    paint = slim.data.materials[0].copy()
    for mat in full.data.materials:
        tree = mat.node_tree
        bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        glow = tree.nodes.new("ShaderNodeEmission")
        tree.links.new(bsdf.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
        tree.links.new(glow.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    slim.data.materials.clear()
    slim.data.materials.append(paint)
    bpy.ops.object.select_all(action="DESELECT")
    slim.select_set(True)
    bpy.context.view_layer.objects.active = slim
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0015)
    bpy.ops.object.mode_set(mode="OBJECT")
    image = bpy.data.images.new("baked", TEXTURE, TEXTURE)
    tree = paint.node_tree
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    tree.nodes.active = node
    full.select_set(True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    reach = max(slim.dimensions)
    bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=reach * 0.004, max_ray_distance=reach * 0.012, margin=6)
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    for name in ("Base Color", "Metallic", "Roughness"):
        for link in list(bsdf.inputs[name].links):
            tree.links.remove(link)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.0, 0.8
    tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    image.pack()
    bpy.data.objects.remove(full)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.data.transform(obj.matrix_world)
obj.parent = None
obj.matrix_world = Matrix.Identity(4)
for o in list(bpy.context.scene.objects):
    if o != obj:
        bpy.data.objects.remove(o)
before = len(obj.data.polygons)

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=max(obj.dimensions) * 1e-5)
bpy.ops.object.mode_set(mode="OBJECT")
full = None
if BAKE:
    full = obj.copy()
    full.data = obj.data.copy()
    for slot, material in enumerate(obj.data.materials):
        full.data.materials[slot] = material.copy()
    bpy.context.scene.collection.objects.link(full)
if len(obj.data.polygons) > FACES:
    dec = obj.modifiers.new("collapse", "DECIMATE")
    dec.ratio = FACES / len(obj.data.polygons)
    bpy.ops.object.modifier_apply(modifier=dec.name)
if "custom_normal" in obj.data.attributes:
    obj.data.attributes.remove(obj.data.attributes["custom_normal"])
obj.data.shade_flat()

for slot in obj.material_slots:
    tree = slot.material.node_tree
    for n in [n for n in tree.nodes if n.type in ("NORMAL_MAP",)]:
        for link in list(n.inputs["Color"].links):
            tree.nodes.remove(link.from_node)
        tree.nodes.remove(n)
if full:
    baked(full, obj)
for image in bpy.data.images:
    if image.users and max(image.size) > TEXTURE:
        k = TEXTURE / max(image.size)
        image.scale(round(image.size[0] * k), round(image.size[1] * k))
        image.pack()
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(out), export_format="GLB", use_selection=True, export_image_format="JPEG",
                          export_jpeg_quality=88, export_normals=False)
print("SLIM %s: %d faces to %d, %d KB, size %s" % (os.path.basename(out), before, len(obj.data.polygons), os.path.getsize(out) // 1024,
                                                   [round(v, 2) for v in obj.dimensions]))
