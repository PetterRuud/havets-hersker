"""Shared Blender pieces for the chart-side mock-ups: GLB loading (joined, turned, scaled, its
transform baked into the mesh, as glTF imports carry quaternion rotations), flat one-colour-per-face
meshes in town_view.py's way, and the project's sRGB-to-linear colours. Imported inside Blender."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
import build as B  # noqa: E402  (the command icons' builders, used read-only)

MODELS = os.path.join(HERE, "models")
CMD = os.path.join(ROOT, "tools/comfyui/icons/commands/models")
THINGS = os.path.join(ROOT, "tools/comfyui/icons/things")
SHIPS = os.path.join(ROOT, "assets/models/ships/tripo")


def linear(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def sc():
    return bpy.context.scene


def joined(objs, name="part"):
    """Joins mesh objects (their transforms baked) into one object."""
    objs = [o for o in objs if o.type == "MESH"]
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def glb(path, size, at=(0, 0, 0), yaw=0.0, pre=(), by="footprint", sink=0.0, name=None, tone=None, mirror=False):
    """A GLB as one object: turned by pre [(axis, degrees), ...] first, then size across its larger
    horizontal side (by="footprint"), tall (by="height") or long (by="length"), standing on z 0 at
    its middle, then turned by yaw (degrees) and moved to at (sunk by sink of its height)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    ob = joined([o for o in new if o.type == "MESH"], name or os.path.basename(path)[:-4])
    for o in new:
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o)
    for axis, deg in pre:
        ob.data.transform(Matrix.Rotation(math.radians(deg), 4, axis.upper()))
    if mirror:
        # Its mirror image (left for right), the mesh itself mirrored so the light stays true.
        ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        ob.data.flip_normals()
    co = np.array([v.co[:] for v in ob.data.vertices])
    lo, hi = co.min(0), co.max(0)
    ob.data.transform(Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    ext = hi - lo
    ref = {"footprint": max(ext[0], ext[1]), "height": ext[2], "length": max(ext)}[by]
    k = size / ref
    ob.data.transform(Matrix.Scale(k, 4))
    if sink:
        ob.data.transform(Matrix.Translation(Vector((0, 0, -sink * ext[2] * k))))
    ob.data.transform(Matrix.Rotation(math.radians(yaw), 4, "Z"))
    ob.data.transform(Matrix.Translation(Vector(at)))
    if tone:
        tone_model(ob, **tone)
    return ob


def tone_model(ob, saturation=1.0, value=1.0, hue=0.5):
    """town_view.py's tone: a Hue/Saturation node before a textured model's colour."""
    for m in ob.data.materials:
        if m is None or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
            continue
        link = bsdf.inputs["Base Color"].links[0]
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = saturation
        hs.inputs["Value"].default_value = value
        hs.inputs["Hue"].default_value = hue
        nt.links.new(link.from_socket, hs.inputs["Color"])
        nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])


def built(objs, scale, at=(0, 0, 0), yaw=0.0, pre=(), name="built"):
    """build.py's objects (about two units, standing on z 0) joined, turned, scaled and moved."""
    ob = joined(objs, name)
    for axis, deg in pre:
        ob.data.transform(Matrix.Rotation(math.radians(deg), 4, axis.upper()))
    ob.data.transform(Matrix.Scale(scale, 4))
    ob.data.transform(Matrix.Rotation(math.radians(yaw), 4, "Z"))
    ob.data.transform(Matrix.Translation(Vector(at)))
    return ob


def flat_material(name="flat", rough=0.92, spec=0.15):
    """town_view.py's: the face colour from the "col" attribute."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def mesh_object(name, verts, faces, colours, material=None):
    """A flat-shaded mesh, one colour per face (linear RGB 0-1)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    data = np.repeat(np.asarray(colours, np.float32), [len(f) for f in faces], axis=0)
    rgba = np.concatenate([data, np.ones((len(data), 1), np.float32)], axis=1)
    col.data.foreach_set("color", rgba.ravel())
    me.materials.append(material or flat_material())
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    sc().collection.objects.link(ob)
    return ob


def plain(name, rgb, rough=0.6, metal=0.0, emit=0.0):
    """A one-colour material from sRGB 0-255."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = (*linear(rgb), 1.0)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
    return m


def cycles(width, height, samples, out):
    s = sc()
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    try:
        s.cycles.device = "GPU"
    except Exception:
        pass
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x = width
    s.render.resolution_y = height
    s.render.resolution_percentage = 100
    s.render.filepath = out
