"""Shared Blender pieces for the low-poly films of Grafikk: ny (globe.py, round_flags.py, fire.py, news_ny/sailor_films.py): the render
settings, a light, a sky, a faceted sea that waves and low-poly clouds. The ship page's films have ship_kit.py.

The light is the low-poly battle seas' (tools/comfyui/battle/seas/build.py at 83d0f657): Cycles, the Standard view, a warm
sun (1.0, 0.95, 0.86) of energy 3.6 with a 2 degree disc, and the sky's fill (0.72, 0.8, 0.92) at
0.55. The sea's colours are the seas' deep water (sRGB about 38 96 150 to 56 124 172, the renders'
open sea) and everything far away fades into the sky's horizon colour, as the seas' haze does.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

SUN_COLOUR = (1.0, 0.95, 0.86)
SUN_ENERGY = 3.6
FILL = (0.72, 0.8, 0.92)
FILL_STRENGTH = 0.55
# sRGB: the sky at the horizon and overhead, the sea's deep and lighter facets.
HORIZON = (196, 214, 228)
ZENITH = (78, 128, 196)
SEA_DEEP = (34, 88, 142)
SEA_LIGHT = (58, 128, 176)


def srgb(r, g, b, a=1.0):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(width, height, samples=24, transparent=False):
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
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    return sc


def sky(horizon=HORIZON, zenith=ZENITH, fill=FILL, strength=FILL_STRENGTH, band=0.45):
    """The world: the camera sees a gradient from horizon to zenith, everything else is lit by the
    seas' flat fill, so the sky's colour does not tint the scene."""
    sc = bpy.context.scene
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.0
    rng.inputs["From Max"].default_value = band
    nt.links.new(sep.outputs["Z"], rng.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = srgb(*horizon)
    ramp.color_ramp.elements[1].color = srgb(*zenith)
    nt.links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    seen = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(ramp.outputs["Color"], seen.inputs["Color"])
    lit = nt.nodes.new("ShaderNodeBackground")
    lit.inputs["Color"].default_value = (*fill, 1.0)
    lit.inputs["Strength"].default_value = strength
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(lit.outputs[0], mix.inputs[1])
    nt.links.new(seen.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    sc.world = world
    return world


def sun(toward, energy=SUN_ENERGY, colour=SUN_COLOUR, angle=2.0):
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = energy
    data.angle = math.radians(angle)
    data.color = colour
    obj = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (-Vector(toward).normalized()).to_track_quat("-Z", "Y").to_euler()
    return obj


def camera(location, target, lens=40.0, sensor=36.0):
    data = bpy.data.cameras.new("cam")
    data.lens = lens
    data.sensor_width = sensor
    data.sensor_fit = "HORIZONTAL"
    data.clip_start = 0.2
    data.clip_end = 4000
    cam = bpy.data.objects.new("cam", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(location)
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def hazed(name, base, haze=HORIZON, near=60.0, far=900.0, rough=0.8, spec=0.25, attr=None, emit=0.0):
    """A flat material that fades into the horizon's colour with distance from the camera, as the
    seas' haze does. attr takes the colour from a colour attribute instead of base."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    if attr:
        node = nt.nodes.new("ShaderNodeVertexColor")
        node.layer_name = attr
        nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
        if emit:
            nt.links.new(node.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base
        if emit:
            bsdf.inputs["Emission Color"].default_value = base
    if emit:
        bsdf.inputs["Emission Strength"].default_value = emit
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    camdata = nt.nodes.new("ShaderNodeCameraData")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = near
    rng.inputs["From Max"].default_value = far
    nt.links.new(camdata.outputs["View Distance"], rng.inputs["Value"])
    fog = nt.nodes.new("ShaderNodeEmission")
    fog.inputs["Color"].default_value = srgb(*haze)
    fog.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rng.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(fog.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


class Sea:
    """A faceted sea round the origin: rings growing outwards (so facets look about one size from a
    low camera), jittered, flat shaded, each face its own shade of the seas' blue. waves(t) lifts the
    corners by a few travelling waves, periodic in t (0..1 is `cycles` whole periods)."""

    def __init__(self, inner=1.0, outer=1600.0, growth=1.1, segments=72, seed=3, calm=0.0, amp=0.16,
                 deep=SEA_DEEP, light=SEA_LIGHT, haze=HORIZON, near=60.0, far=900.0, rough=0.42, spec=0.5, emit=0.0):
        rnd = random.Random(seed)
        radii = [0.0]
        r = inner
        while r < outer:
            radii.append(r)
            r *= growth
        radii.append(outer)
        points = [Vector((0.0, 0.0))]
        for k, rad in enumerate(radii[1:], 1):
            last = k == len(radii) - 1
            for s in range(segments):
                a = (s + (0.5 if k % 2 else 0.0) + (0.0 if last else rnd.uniform(-0.35, 0.35))) / segments * math.tau
                rr = rad if last else rad * (1.0 + rnd.uniform(-0.3, 0.3) * (growth - 1.0))
                points.append(Vector((rr * math.cos(a), rr * math.sin(a))))
        # A Delaunay triangulation of the jittered rings, as the battle seas' is: no folded faces.
        out = delaunay_2d_cdt(points, [], [], 0, 1e-6)
        self.base = [(p.x, p.y) for p in out[0]]
        verts = [(x, y, 0.0) for x, y in self.base]
        faces = [tuple(f) for f in out[2]]
        me = bpy.data.meshes.new("sea")
        me.from_pydata(verts, [], faces)
        me.update()
        col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for poly in me.polygons:
            poly.use_smooth = False
            t = rnd.random() ** 1.6
            c = [deep[i] + (light[i] - deep[i]) * t for i in range(3)]
            c = srgb(*c)
            for li in poly.loop_indices:
                col.data[li].color = c
        self.obj = bpy.data.objects.new("sea", me)
        bpy.context.scene.collection.objects.link(self.obj)
        me.materials.append(hazed("sea", None, haze=haze, near=near, far=far, rough=rough, spec=spec, attr="Color",
                                  emit=emit))
        self.calm = calm
        self.amp = amp
        # (direction, wavelength, share of the amplitude, whole periods over the film)
        self.trains = [(rnd.uniform(0, math.tau), rnd.uniform(5.0, 14.0), rnd.uniform(0.5, 1.0)) for _ in range(4)]

    def waves(self, t, cycles=4):
        me = self.obj.data
        for i, (x, y) in enumerate(self.base):
            r = math.hypot(x, y)
            # Calm by the hull (the foam lies there), and the swell grows a little further out.
            k = min(1.0, max(0.0, (r - self.calm) / 6.0)) if self.calm else 1.0
            z = 0.0
            for n, (d, wl, share) in enumerate(self.trains):
                ph = (x * math.cos(d) + y * math.sin(d)) / wl * math.tau
                z += share * math.sin(ph - math.tau * (cycles + n % 2) * t)
            me.vertices[i].co.z = z * self.amp * k
        me.update()


def blob(name, radius, mat, rnd, subdiv=1, squash=(1, 1, 1), jitter=0.2):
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


def cloud(at, size, rnd, mat, puffs=7, flat=0.55):
    """A low-poly cumulus: overlapping faceted puffs, flat underneath."""
    parts = []
    for i in range(puffs):
        r = size * rnd.uniform(0.35, 0.7) * (1.25 if 1 <= i <= 3 else 1.0)
        off = Vector((rnd.uniform(-1.0, 1.0) * size * 1.2, rnd.uniform(-0.3, 0.3) * size, rnd.uniform(0.0, 0.5) * size))
        b = blob("cloud", r, mat, rnd, subdiv=1, squash=(1.0, 0.8, flat + rnd.uniform(0, 0.3)), jitter=0.16)
        b.location = Vector(at) + off
        b.rotation_euler = (0, 0, rnd.uniform(0, math.tau))
        parts.append(b)
    return parts


def cylinder(name, p0, p1, r0, r1, mat, verts=8):
    """A tapered low-poly spar from p0 to p1."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r0, radius2=r1, depth=d.length)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    obj.location = (p0 + p1) / 2
    obj.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return obj


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def vc_mesh(name, verts, faces, colours, mat):
    """A flat-shaded mesh with one sRGB colour per face (the "Color" corner attribute)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for poly, c in zip(me.polygons, colours):
        poly.use_smooth = False
        lin = srgb(*c)
        for li in poly.loop_indices:
            col.data[li].color = lin
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def shade(c, k):
    return tuple(max(0.0, min(255.0, v * k)) for v in c)


def glow_vc(name, strength=1.0, attr="Color"):
    """Light of its own in each face's corner colour (the moon's faces, flames, windows)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = attr
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(col.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat


def cloud_vc(at, size, rnd, base, light, mat, puffs=7, flat=0.5, lit=0.6, spread=0.35):
    """A low-poly cloud whose faces carry their own light and shade (for dusk and night skies, where
    the scene's light leaves a cloud flat): each face base times 1 - lit/2 + lit * how much it
    faces `light` (a direction), with a little noise. mat is a glow_vc() material."""
    light = Vector(light).normalized()
    verts, faces, cols = [], [], []
    for i in range(puffs):
        r = size * rnd.uniform(0.35, 0.7) * (1.25 if 1 <= i <= 3 else 1.0)
        off = Vector((rnd.uniform(-1.0, 1.0) * size * 1.2, rnd.uniform(-0.3, 0.3) * size, rnd.uniform(0.0, 0.5) * size))
        sq = (1.0, 0.8, flat + rnd.uniform(0, 0.3))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        turn = rnd.uniform(0, math.tau)
        c, s = math.cos(turn), math.sin(turn)
        for v in bm.verts:
            k = 1.0 + rnd.uniform(-0.16, 0.16)
            x, y, z = v.co.x * k * sq[0], v.co.y * k * sq[1], v.co.z * k * sq[2]
            v.co = Vector((x * c - y * s, x * s + y * c, z)) + off
        bm.normal_update()
        base_i = len(verts)
        verts += [Vector(v.co) for v in bm.verts]
        for f in bm.faces:
            faces.append([base_i + v.index for v in f.verts])
            k = 1.0 - lit / 2.0 + lit * max(0.0, f.normal.dot(light)) + rnd.uniform(-spread, spread) * 0.3
            cols.append(shade(base, k))
        bm.free()
    obj = vc_mesh("cloud", verts, faces, cols, mat)
    obj.location = Vector(at)
    obj.visible_shadow = False
    return obj
