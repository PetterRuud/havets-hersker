"""Shared Blender helpers of the low-poly renders of 2026-12 (render_fort.py, and the kontor's, the boards', the chart
border's and the program's icon's that import it; the battle's own sprites are ships_view.py's now): one scene per sheet, every
frame built side by side under one orthographic camera, so a whole sheet is one render.

The camera looks north (+y) and down by ELEV degrees, as the original's sprites are seen (52, the
best fit of the hulls' outlines to the original's frames): heading 3 points up the
screen and the headings turn clockwise, 15 degrees a step. The sun stands high behind and to the
right (SUN_BEARING clockwise from the line of sight, SUN_HEIGHT up), so shadows fall down and a little
left as the original's do, short enough to stay in a frame; the water is a shadow catcher, so a
shadow comes out as see-through black over whatever sea the game draws.

A Sheet knows its grid (columns, rows, the frame's size in the original's pixels), the scale it is
rendered at and how many of the original's pixels a Blender unit is (ppu). anchor() gives the point
on the water that lands at a pixel of a frame, so a frame's object is built at the origin and moved
there.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

ELEV = 50.0
SUN_BEARING = 35.0
SUN_HEIGHT = 58.0


def srgb(r, g, b, a=1.0):
    """A colour given in 0..255 sRGB as Blender's linear RGBA."""
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


class Sheet:
    def __init__(self, cols, rows, cell, scale=2, ppu=10.0, elev=ELEV, sun=SUN_BEARING, sunel=SUN_HEIGHT,
                 energy=3.6, sky=0.75, catcher=True):
        self.cols, self.rows = cols, rows
        self.cw, self.ch = cell
        self.scale = scale
        self.ppu = ppu
        self.elev = math.radians(elev)
        self.width = cols * self.cw
        self.height = rows * self.ch
        sc = bpy.context.scene
        self.scene = sc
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
        sc.cycles.samples = 48
        sc.cycles.use_denoising = True
        sc.render.film_transparent = True
        sc.view_settings.view_transform = "Standard"
        sc.render.resolution_x = self.width * scale
        sc.render.resolution_y = self.height * scale
        sc.render.resolution_percentage = 100
        world = bpy.data.worlds.new("sky")
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.72, 0.8, 0.92, 1)
        bg.inputs["Strength"].default_value = sky
        sc.world = world
        # The camera: orthographic, looking along look, its frame the whole sheet.
        c, s = math.cos(self.elev), math.sin(self.elev)
        self.look = Vector((0, c, -s))
        self.right = Vector((1, 0, 0))
        self.up = Vector((0, s, c))
        cam_data = bpy.data.cameras.new("cam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = max(self.width, self.height) / ppu
        cam_data.clip_start = 0.1
        cam_data.clip_end = 400
        cam = bpy.data.objects.new("cam", cam_data)
        sc.collection.objects.link(cam)
        cam.location = -self.look * 150
        cam.rotation_euler = self.look.to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        sun_b, sun_h = math.radians(sun), math.radians(sunel)
        toward = Vector((math.sin(sun_b) * math.cos(sun_h), math.cos(sun_b) * math.cos(sun_h), math.sin(sun_h)))
        self.toward_sun = toward
        sun_data = bpy.data.lights.new("sun", "SUN")
        sun_data.energy = energy
        sun_data.angle = math.radians(3.0)
        sun_data.color = (1.0, 0.97, 0.92)
        sun_obj = bpy.data.objects.new("sun", sun_data)
        sc.collection.objects.link(sun_obj)
        sun_obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
        if catcher:
            bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, 0))
            plane = bpy.context.active_object
            plane.name = "water"
            plane.is_shadow_catcher = True

    def anchor(self, col, row, at=None, z=0.0):
        """The point at height z that the camera shows at pixel `at` (the original's pixels, from the
        frame's top left; the frame's middle by default) of frame (col, row)."""
        ax, ay = at if at is not None else (self.cw / 2.0, self.ch / 2.0)
        px = col * self.cw + ax - self.width / 2.0
        py = row * self.ch + ay - self.height / 2.0
        # A point P shows at right.P, up.P (in units) from the middle, y down the picture.
        sx, sy = px / self.ppu, -py / self.ppu
        s, c = math.sin(self.elev), math.cos(self.elev)
        return Vector((sx, (sy - z * c) / s, z))

    def render(self, out, samples=48):
        self.scene.cycles.samples = samples
        self.scene.render.filepath = out
        bpy.ops.render.render(write_still=True)

    def render_split(self, out, samples=48, unseen=(), interleave=True):
        """The objects and their shadow in separate renders: out (the objects, no water) and its
        _shadow twin (only the shadow they cast on the water, the objects unseen by the camera).
        sheets.py lays the one over the other with the shadow lightened. unseen: objects (foam,
        spray) that cast no shadow and show only with the objects.

        interleave: four renders of each, one per parity of the frame's column and row, holding only
        the objects of those frames (an object's "cell" property), so no object or shadow spills into
        a neighbouring frame; sheets.py takes each frame from its own render (out_<c><r>.png)."""
        import json
        water = bpy.data.objects.get("water")
        cuts = [o for o in self.scene.objects if o.name.startswith("cut")]
        everything = [o for o in self.scene.objects
                      if o.type == "MESH" and o is not water and o not in cuts and not o.hide_render]
        unseen = set(unseen)
        casters = [o for o in everything if o not in unseen]
        passes = [(a, b) for b in (0, 1) for a in (0, 1) if a < self.cols and b < self.rows] if interleave else [None]
        json.dump({"cols": self.cols, "rows": self.rows, "cw": self.cw, "ch": self.ch, "scale": self.scale,
                   "passes": ["%d%d" % p for p in passes if p is not None]},
                  open(out.replace(".png", ".json"), "w"))

        def in_pass(o, p):
            if p is None or "cell" not in o:
                return True
            return int(o["cell"][0]) % 2 == p[0] and int(o["cell"][1]) % 2 == p[1]

        for p in passes:
            tag = "" if p is None else "_%d%d" % p
            for o in everything:
                o.hide_render = not in_pass(o, p) or o in unseen
                o.visible_camera = False
            water.hide_render = False
            for o in cuts:
                o.hide_render = True
            self.render(out.replace(".png", "_shadow%s.png" % tag), max(16, samples // 2))
            for o in everything:
                o.hide_render = not in_pass(o, p)
                o.visible_camera = True
            water.hide_render = True
            for o in cuts:
                o.hide_render = False
            self.render(out.replace(".png", "%s.png" % tag), samples)


def cut_plane(z=0.0, strength=1.0, name="cut"):
    """The sea's surface as the camera sees it: a plane at z that hides what lies under it (a hull's
    bottom, a sinking ship), so the game's sea shows there. strength below 1 lets that much less
    through: a whale or a fish under the surface shows faded. Hidden in the shadow renders."""
    mat = bpy.data.materials.new(name + "_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hold = nt.nodes.new("ShaderNodeHoldout")
    if strength >= 1.0:
        nt.links.new(hold.outputs[0], out.inputs["Surface"])
    else:
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = strength
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(hold.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, z))
    plane = bpy.context.active_object
    plane.name = name
    plane.data.materials.append(mat)
    plane.visible_shadow = False
    return plane


# --- Materials ------------------------------------------------------------------------------------

def vertex_colour_material(name="vc", attr="Color", rough=0.85, sat=1.0, val=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    node = nt.nodes.new("ShaderNodeVertexColor")
    node.layer_name = attr
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat
    hsv.inputs["Value"].default_value = val
    nt.links.new(node.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
    return mat


def flat(name, rgba, rough=0.8, emit=0.0, alpha=1.0, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if emit:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def unlit(name, rgba, alpha=1.0):
    """Light that ignores the sun: foam, spray, flame."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = rgba
    emit.inputs["Strength"].default_value = 1.0
    if alpha < 1.0:
        mix = nt.nodes.new("ShaderNodeMixShader")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(emit.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


# --- Meshes ---------------------------------------------------------------------------------------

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


def mesh_object(name, verts, faces, mat=None, colours=None):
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


def link_copy(obj, location=(0, 0, 0), rot_z=0.0, scale=1.0, rot=None, cell=None):
    """A copy sharing obj's mesh, placed; cell (column, row) marks the frame it belongs to."""
    cp = obj.copy()
    cp.hide_render = False
    cp.hide_viewport = False
    if cell is not None:
        cp["cell"] = list(cell)
    bpy.context.scene.collection.objects.link(cp)
    cp.rotation_mode = "XYZ"
    cp.location = location
    if rot is not None:
        cp.rotation_euler = rot
    else:
        cp.rotation_euler = (0, 0, rot_z)
    cp.scale = (scale, scale, scale)
    return cp


def bake(obj):
    """obj's transform applied to a mesh of its own."""
    obj.data = obj.data.copy()
    obj.data.transform(obj.matrix_basis)
    obj.matrix_basis = Matrix.Identity(4)
    return obj


def cut_below(obj, z=0.0):
    """Every part of obj (its transform applied) under the water line z taken away, so a sinking hull
    shows only what stands above the sea."""
    bake(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def hide(obj):
    obj.hide_render = True
    obj.hide_viewport = True


def lowpoly_blob(name, radius, mat, seed=0, subdiv=1, squash=(1, 1, 1), jitter=0.18):
    """A faceted lump (an icosphere with its corners pushed about): smoke, spray, a rock."""
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    for v in bm.verts:
        k = 1.0 + rnd.uniform(-jitter, jitter)
        v.co = Vector((v.co.x * k * squash[0], v.co.y * k * squash[1], v.co.z * k * squash[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    return obj


def box(name, size, mat, location=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    obj.location = location
    obj.rotation_euler = rot
    return obj


def cylinder(name, radius, depth, mat, verts=8, location=(0, 0, 0), rot=(0, 0, 0), radius2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=depth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    obj.location = location
    obj.rotation_euler = rot
    return obj
