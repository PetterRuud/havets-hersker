"""The fire over a burning lot for Grafikk: ny (film MANIM1, Plots.play_fire): low-poly flames, smoke
and embers over a factory's footprint, seen at the town views' slant, on a clear background, in the
original's 77 frames at its 14.08 a second (MANIM1.SMK, 68 x 56). The original's town plays it round
for as long as the town is shown (FUN_00080090's widget flags 0x835, bit 1), so every motion here is
periodic in the 77 frames and frame 76 runs into frame 0: the fire burns as the original's does,
high, a lull a third of the way in, high again, a shorter lull near the end. (The first cut sank to
embers at the end, as the remake then played it once.)

    Blender -b -P tools/comfyui/films_ny/fire.py -- OUT_DIR [frames=0,30] [scale=4] [samples=32]

writes OUT_DIR/NNN.png (68 x 56 times scale, RGBA). The footprint is the view factories' (two units
across, tools/blender/factory_sprite.py and Plots.view_factory), its middle at the frame's bottom
middle less FOOT pixels, so Plots.play_fire stands the film's foot on the burnt factory's ground.
The flames are flat-shaded emissive facets (a yellow core, orange, red tips), the smoke faceted
blobs in the seas' light with the flames' glow under them.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_kit as sk  # noqa: E402

FRAMES = 77
FPS = 100000.0 / 7100.0
W, H = 68, 56
# The view factories' slant, between their 16 and 21 degree renders.
SLANT = 18.0
# How many units the frame is across, and how far up from its bottom the footprint's middle stands.
ACROSS = 2.9
FOOT = 6.0
CORE = (255, 236, 150)
FLAME = (255, 150, 36)
TIP = (214, 62, 22)
SMOKE = (96, 90, 84)


def opts_from(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a)


def envelope(f):
    """How high the fire stands at frame f (0..1), round in the 77 frames as MANIM1's: high, a lull
    about frame 22, high again, a shorter lull about frame 65, high at the turn."""
    t = (f % FRAMES) / FRAMES

    def dip(centre, width, depth):
        d = min(abs(t - centre), 1.0 - abs(t - centre))
        return depth * math.exp(-(d / width) ** 2)
    return 1.0 - dip(0.29, 0.1, 0.38) - dip(0.85, 0.07, 0.25)


def turn(f, rate):
    """An angle that runs at about rate radians a second and comes round a whole number of times
    in the film, so frame FRAMES is frame 0 again."""
    cycles = max(1, round(rate * FRAMES / FPS / math.tau))
    return math.tau * cycles * (f % FRAMES) / FRAMES


def emission(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Color"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.6
    nt.links.new(col.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def smoke_material():
    m = bpy.data.materials.new("smoke")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Color"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "alpha"
    attr.attribute_type = "OBJECT"
    nt.links.new(attr.outputs["Fac"], bsdf.inputs["Alpha"])
    return m


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def flame_colour(h):
    """The colour of a facet at h (0 its foot, 1 its tip)."""
    return mix(CORE, FLAME, min(1.0, h / 0.45)) if h < 0.45 else mix(FLAME, TIP, min(1.0, (h - 0.45) / 0.55))


class Tongue:
    """One flame: a five-sided spire whose rings sway and flicker, rebuilt every frame."""

    def __init__(self, rnd, at, height, radius, mat):
        self.at, self.height, self.radius = at, height, radius
        self.phase = rnd.uniform(0, math.tau)
        self.speed = rnd.uniform(0.7, 1.3)
        self.rnd = rnd
        self.sides = 5
        self.rings = 4
        me = bpy.data.meshes.new("flame")
        self.obj = bpy.data.objects.new("flame", me)
        bpy.context.scene.collection.objects.link(self.obj)
        me.materials.append(mat)
        self.obj.visible_shadow = False

    def build(self, f, power):
        rnd = random.Random(hash((self.phase, f)))
        flick = 0.62 + 0.38 * math.sin(self.phase + turn(f, 9.0 * self.speed)) * math.sin(self.phase * 1.7 + turn(f, 5.3))
        h = self.height * power * (0.75 + 0.35 * flick) * (0.9 + 0.2 * rnd.random())
        bm = bmesh.new()
        rings = []
        for k in range(self.rings):
            s = k / self.rings
            r = self.radius * (1.0 - s) ** 0.8 * (0.85 + 0.3 * rnd.random()) * min(1.0, 0.4 + power)
            sway = Vector((0.12 * s * s * math.sin(self.phase + turn(f, 6.0) + s * 2.0) + 0.08 * s * s,
                           0.08 * s * s * math.cos(self.phase * 0.7 + turn(f, 5.0)), 0))
            c = self.at + sway + Vector((0, 0, h * s))
            rot = self.phase + k * 0.6
            rings.append([bm.verts.new(c + Vector((r * math.cos(rot + a * math.tau / self.sides),
                                                   r * math.sin(rot + a * math.tau / self.sides), 0)))
                          for a in range(self.sides)])
        tip = bm.verts.new(self.at + Vector((0.1 + 0.1 * math.sin(self.phase + turn(f, 7.0)), 0.0, h)))
        faces = []
        for k in range(self.rings - 1):
            for a in range(self.sides):
                b = (a + 1) % self.sides
                faces.append((bm.faces.new((rings[k][a], rings[k][b], rings[k + 1][b], rings[k + 1][a])), (k + 0.5) / self.rings))
        for a in range(self.sides):
            b = (a + 1) % self.sides
            faces.append((bm.faces.new((rings[-1][a], rings[-1][b], tip)), 0.95))
        bmesh.ops.triangulate(bm, faces=[x[0] for x in faces])
        me = self.obj.data
        bm.to_mesh(me)
        bm.free()
        if "Color" not in me.color_attributes:
            me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        col = me.color_attributes["Color"]
        for poly in me.polygons:
            poly.use_smooth = False
            hz = (poly.center.z - self.at.z) / max(h, 1e-3)
            c = sk.srgb(*flame_colour(max(0.0, min(1.0, hz + rnd.uniform(-0.08, 0.08)))))
            for li in poly.loop_indices:
                col.data[li].color = c
        me.update()


def puff_mesh(rnd, name, mat):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-0.18, 0.18)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for poly in me.polygons:
        poly.use_smooth = False
        k = rnd.uniform(0.85, 1.15)
        for li in poly.loop_indices:
            col.data[li].color = sk.srgb(*(min(255, c * k) for c in SMOKE))
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.visible_shadow = False
    return obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts = opts_from(argv[1:])
    scale = int(opts.get("scale", 4))
    samples = int(opts.get("samples", 32))
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    sk.reset()
    sc = sk.setup_render(W * scale, H * scale, samples, transparent=True)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*sk.FILL, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = sk.FILL_STRENGTH
    sc.world = world
    sk.sun((-0.6, -0.5, 0.62))
    # The camera: orthographic, looking north and down by SLANT, the footprint's middle FOOT pixels up.
    e = math.radians(SLANT)
    look = Vector((0, math.cos(e), -math.sin(e)))
    up = Vector((0, math.sin(e), math.cos(e)))
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ACROSS
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    units = ACROSS / W
    mid = up * ((H / 2.0 - FOOT) * units)
    cam.location = mid - look * 20
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    # The flames' glow on the smoke and on each other.
    glow = bpy.data.lights.new("glow", "POINT")
    glow.color = (1.0, 0.55, 0.2)
    glow_obj = bpy.data.objects.new("glow", glow)
    sc.collection.objects.link(glow_obj)
    glow_obj.location = (0, 0, 0.5)
    rnd = random.Random(1997)
    fmat = emission("flame")
    tongues = []
    # Big tongues over the middle, small ones at the footprint's edge (an ellipse 2 x 1.2).
    for k in range(18):
        a = rnd.uniform(0, math.tau)
        r = math.sqrt(rnd.random())
        at = Vector((0.85 * r * math.cos(a), 0.5 * r * math.sin(a), 0.0))
        big = 1.0 - 0.55 * r
        tongues.append(Tongue(rnd, at, rnd.uniform(0.8, 1.3) * big * 1.75, rnd.uniform(0.14, 0.24) * (0.6 + big * 0.5), fmat))
    smat = smoke_material()
    # How high a puff's top may stand (at its depth, y 0.3) and still be in the frame: the frame's top
    # is H - FOOT pixels over the footprint's middle along the camera's up.
    top_z = ((H - FOOT) * units - 0.3 * math.sin(e)) / math.cos(e)
    # Puffs: born in turn, rising and drifting right with the wind, growing, thinning out, and gone
    # before they reach the frame's top edge (which cut them off at first).
    puffs = []
    for k in range(26):
        p = puff_mesh(rnd, "puff%d" % k, smat)
        puffs.append((p, k * FRAMES / 26.0 - 12.0, rnd.uniform(-0.45, 0.45), rnd.uniform(0.13, 0.2)))
    emat = emission("ember")
    embers = []
    for k in range(14):
        me = bpy.data.meshes.new("ember")
        s = 0.024
        me.from_pydata([(0, 0, s), (s, 0, -s), (-s, s, -s), (-s, -s, -s)], [], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)])
        col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for li in range(len(me.loops)):
            col.data[li].color = sk.srgb(255, 190, 70)
        me.materials.append(emat)
        ob = bpy.data.objects.new("ember", me)
        sc.collection.objects.link(ob)
        embers.append((ob, rnd.uniform(0, FRAMES), rnd.uniform(-0.8, 0.8), rnd.uniform(0.6, 1.1), rnd.uniform(0, math.tau)))
    os.makedirs(out_dir, exist_ok=True)
    for f in range(FRAMES):
        if only is not None and f not in only:
            continue
        power = envelope(f)
        for tg in tongues:
            tg.build(f, power)
        glow.energy = 60.0 * power
        for p, born, x0, size in puffs:
            age = ((f - born) % FRAMES) / 22.0
            if age < 0.0 or age > 1.0:
                p.hide_render = True
                continue
            p.hide_render = False
            # Thicker while the fire is high; the last puffs rise after it has gone down.
            p.location = Vector((x0 * 0.6 + age * 0.55, 0.3, 1.15 + age * 0.75))
            sz = size * (0.7 + 1.0 * age) * (0.6 + 0.4 * envelope(int(born) % FRAMES))
            p.scale = (sz * 1.2, sz, sz)
            p.rotation_euler = (age * 1.3, age * 0.7, born)
            room = min(1.0, max(0.0, (top_z - 0.06 - (p.location.z + sz * 1.2)) / 0.3))
            p["alpha"] = 0.8 * min(1.0, age * 4.0) * (1.0 - age) ** 1.5 * room
            p.hide_render = room <= 0.0
        for ob, born, x0, speed, ph in embers:
            # Three rises a film, so the embers come round with it.
            age = ((f - born) % (FRAMES / 3.0)) / (FRAMES / 3.0)
            ob.location = Vector((x0 + age * 0.3 + 0.08 * math.sin(ph + age * 9), -0.2, 0.5 + age * 1.6 * speed))
            ob.rotation_euler = (age * 7 + ph, age * 5, ph)
            ob.hide_render = power < 0.15 or (age > 0.85)
        sk.render(os.path.join(out_dir, "%03d.png" % f))


if __name__ == "__main__":
    main()
