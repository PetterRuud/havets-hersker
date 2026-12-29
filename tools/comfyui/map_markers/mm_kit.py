"""Shared Blender helpers for the chart's markers (copied from tools/blender/goods_icon.py and
tools/comfyui/battle/ships/render_ships.py and kit.py, which stay as they are): the scene, colours, a
glTF imported as one object, faceted builders, and one master rendered on a clear background under an
orthographic camera.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector


def srgb(r, g, b, a=1.0):
    """A colour given in 0..255 sRGB as Blender's linear RGBA."""
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_joined(path):
    """A glTF's meshes joined into one object, its transforms baked into the data (glTF imports use
    quaternions, so the data is turned, not rotation_euler)."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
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
    obj = bpy.context.view_layer.objects.active
    for o in new:
        if o is not obj and o.name in bpy.data.objects:
            bpy.data.objects.remove(o)
    return obj


def flat(name, rgb, rough=0.75, metal=0.0, emit=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    col = srgb(*rgb)
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if emit:
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def mesh_object(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    return obj


def from_bmesh(bm, name, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    return obj


def cylinder(name, r, depth, mat, segs=6, at=(0, 0, 0), r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(at) + Vector((0, 0, depth / 2)))
    return from_bmesh(bm, name, mat)


def blob(name, radius, mat, seed=0, subdiv=1, squash=(1, 1, 1), jitter=0.18, at=(0, 0, 0)):
    """A faceted lump (an icosphere with its corners pushed about)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    for v in bm.verts:
        k = 1.0 + rnd.uniform(-jitter, jitter)
        v.co = Vector((v.co.x * k * squash[0] + at[0], v.co.y * k * squash[1] + at[1], v.co.z * k * squash[2] + at[2]))
    return from_bmesh(bm, name, mat)


def torus(name, R, r, mat, segs=14, rsegs=5, phase=0.0):
    verts, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * (i + phase) / segs
        ca, sa = math.cos(a), math.sin(a)
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            rr = R + r * math.cos(b)
            verts.append((rr * ca, rr * sa, r * math.sin(b)))
    for i in range(segs):
        for j in range(rsegs):
            a = i * rsegs + j
            b = i * rsegs + (j + 1) % rsegs
            c = ((i + 1) % segs) * rsegs + (j + 1) % rsegs
            d = ((i + 1) % segs) * rsegs + j
            faces.append((a, b, c, d))
    return mesh_object(name, verts, faces, mat)


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    return obj


# --- One master --------------------------------------------------------------------------------------

def scene(size=256, samples=64, sky=0.6):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:  # noqa: BLE001 - CPU is fine too
        pass
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = sky
    sc.world = w
    return sc


def sun(bearing=230.0, height=45.0, energy=4.0):
    """The sun where it stands, its bearing clockwise (seen from above) from the camera's line of sight
    (+y); 230 is to the left on the camera's side, so its light comes from the upper left as the
    chart's table lamp's does."""
    b, h = math.radians(bearing), math.radians(height)
    toward = Vector((math.sin(b) * math.cos(h), math.cos(b) * math.cos(h), math.sin(h)))
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = energy
    data.angle = math.radians(2.0)
    obj = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()


def camera(objs, elev=30.0, fill=0.92, ortho=None, centre=None):
    """An orthographic camera looking along +y and down by elev. Framed to the objects' outline (the
    larger side filling `fill` of the picture), or with a fixed ortho scale about a fixed centre."""
    e = math.radians(elev)
    look = Vector((0, math.cos(e), -math.sin(e)))
    right = Vector((1, 0, 0))
    up = right.cross(look)
    if ortho is None:
        pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
        xs = [p.dot(right) for p in pts]
        ys = [p.dot(up) for p in pts]
        mid = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2
        ortho = max(max(xs) - min(xs), max(ys) - min(ys)) / fill
    else:
        mid = Vector(centre or (0, 0, 0))
    data = bpy.data.cameras.new("cam")
    data.type = "ORTHO"
    data.ortho_scale = ortho
    data.clip_end = 200
    cam = bpy.data.objects.new("cam", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = mid - look * 50
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
