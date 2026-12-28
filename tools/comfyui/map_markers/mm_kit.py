"""Shared Blender helpers for the chart's markers (copied from tools/blender/goods_icon.py and
tools/comfyui/battle/ships/render_ships.py and kit.py, which stay as they are): the scene, colours, a
glTF imported as one object, the Tripo hulls' sails recoloured, faceted builders, and one master
rendered on a clear background under an orthographic camera.
"""
import colorsys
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


def to_srgb(c):
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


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


def vertex_colour_material(name="vc", attr="Color", rough=0.85):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    node = nt.nodes.new("ShaderNodeVertexColor")
    node.layer_name = attr
    nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
    return mat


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


# --- The Tripo hulls' sails, as render_ships.py paints them ----------------------------------------

WOOD_HUE, WOOD_PULL, WOOD_SAT, WOOD_VAL = 0.075, 0.75, 1.7, 0.72


def is_sail(c):
    hi, lo = max(c[:3]), min(c[:3])
    return hi > 0.55 and (hi - lo) / max(hi, 1e-6) < 0.3


def wood(c, tune=(1.0, 1.0, WOOD_HUE)):
    h, s, v = colorsys.rgb_to_hsv(*(to_srgb(x) for x in c[:3]))
    dh = ((tune[2] - h + 0.5) % 1.0) - 0.5
    h = (h + dh * WOOD_PULL) % 1.0
    s = min(0.8, max(s, 0.18) * WOOD_SAT * tune[1])
    v = min(1.0, v * WOOD_VAL * tune[0])
    return tuple(to_linear(x) for x in colorsys.hsv_to_rgb(h, s, v)) + (1.0,)


def recolour(obj, rgb, tune=(1.0, 1.0, WOOD_HUE)):
    """Paints obj's sails (its pale, grey-white faces) in rgb, keeping each face's own light and shade
    of the texture, and turns the rest towards the original's warm wood."""
    me = obj.data
    attr = me.color_attributes["Color"]
    target = srgb(*rgb)
    lum = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    n = 0
    for poly in me.polygons:
        cols = [attr.data[i].color for i in poly.loop_indices]
        avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
        if is_sail(avg):
            n += 1
            k = min(1.1, max(0.85, lum(avg) / 0.8))
            for i in poly.loop_indices:
                attr.data[i].color = (target[0] * k, target[1] * k, target[2] * k, 1.0)
        else:
            for i in poly.loop_indices:
                attr.data[i].color = wood(attr.data[i].color, tune)
    return n


# brace() is render_ships.py's, but that the sails set along the ship (the jibs) stay where they are: turned with a
# mast near them they were torn, and a scrap of the corvette's hung in the air before its bow.
def brace(obj, degrees, floor=0.0):
    """Turns the square sails and their yards about each mast by degrees, as a ship braced on a
    tack: the Tripo hulls carry them square across the deck, so seen from the side they were edge
    on and the album's colour all but gone. The square sails are the sail faces facing along the
    ship (x); they are grouped by mast along x, and everything in a group's slab above its lowest
    sail is turned about the vertical through the mast (the mast itself turns about its own axis).
    Nothing under floor, a share of the ship's height, is taken for a sail or turned: the corvette's pale
    trim is under its sails, and its bow was torn open with them."""
    me = obj.data
    attr = me.color_attributes["Color"]
    ground = min(v.co.z for v in me.vertices)
    floor = ground + floor * (max(v.co.z for v in me.vertices) - ground)
    square, along = [], set()
    for poly in me.polygons:
        if poly.center.z < floor:
            continue
        cols = [attr.data[i].color for i in poly.loop_indices]
        avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
        if is_sail(avg) and abs(poly.normal.x) > 0.6 and poly.area > 1e-4:
            square.append(poly)
        elif is_sail(avg) and abs(poly.normal.y) > 0.6:
            along.add(poly.index)
    square.sort(key=lambda p: p.center.x)
    groups, cur = [], []
    for p in square:
        if cur and p.center.x - cur[-1].center.x > 0.35:
            groups.append(cur)
            cur = []
        cur.append(p)
    if cur:
        groups.append(cur)
    turn = math.radians(degrees)
    moved = set()
    for g in groups:
        if sum(p.area for p in g) < 0.3:
            continue
        x0 = min(p.center.x for p in g) - 0.25
        x1 = max(p.center.x for p in g) + 0.25
        z0 = max(floor, min(min(me.vertices[v].co.z for v in p.vertices) for p in g) - 0.15)
        mx = sorted(p.center.x for p in g)[len(g) // 2]
        rot = Matrix.Rotation(turn, 3, "Z")
        for poly in me.polygons:
            c = poly.center
            if poly.index in moved or poly.index in along or not (x0 <= c.x <= x1 and c.z >= z0):
                continue
            moved.add(poly.index)
            for v in poly.vertices:
                co = me.vertices[v].co
                d = rot @ Vector((co.x - mx, co.y, co.z))
                me.vertices[v].co = Vector((d.x + mx, d.y, d.z))
    me.update()
    print("BRACE", obj.name, len(groups), "masts", len(moved), "faces")


HULL_TOP = 0.22     # the share of a ship's height that is hull


def paint(obj, tune=(1.0, 1.0, WOOD_HUE), trim=None, canvas=None):
    """Turns everything but obj's sails towards the original's wood; trim (linear) goes on the pale parts of the hull,
    which are no sails (the corvette's), and canvas evenly on the sails (the fluyt's have grey squares)."""
    me = obj.data
    attr = me.color_attributes["Color"]
    low, top = [f(v.co.z for v in me.vertices) for f in (min, max)]
    for poly in me.polygons:
        cols = [attr.data[i].color for i in poly.loop_indices]
        if not is_sail([sum(c[k] for c in cols) / len(cols) for k in range(3)]):
            for i in poly.loop_indices:
                attr.data[i].color = wood(attr.data[i].color, tune)
        elif trim and poly.center.z < low + HULL_TOP * (top - low):
            for i in poly.loop_indices:
                attr.data[i].color = trim
        elif canvas:
            for i in poly.loop_indices:
                attr.data[i].color = canvas
        poly.use_smooth = False
    me.materials.clear()
    me.materials.append(vertex_colour_material(obj.name + "_vc"))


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
