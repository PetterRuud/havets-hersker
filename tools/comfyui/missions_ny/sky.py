"""The day's sky behind the mission letter's rendered pictures (missions_scenes.py): cumulus in rows out to
the horizon, sunlit from behind us, as the original's one cloud picture behind its pictures 1, 2, 4, 13 and 16
has them. Real volumes, rendered once by Blender, since they take some minutes:

    Blender -b -P tools/comfyui/missions_ny/sky.py -- OUT.png [seed=8] [width=1600] [samples=32] [cover=0.515]
        [size=0.06] [sun=200,55]

seed moves the clouds, cover is how much of the sky stays blue (0.49 is overcast, 0.53 a few clouds), size
is one over their size, sun its bearing (0 ahead of us, 180 behind) and height. The horizon is at HORIZON of the
picture's height from its foot. sky_day.jpg is seed 8.
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../blender")))
import town_surfaces as S  # noqa: E402

HORIZON = 0.02
FOOT, TOP = 9.0, 19.0          # the clouds' feet and tops, in hundreds of metres


def clouds(seed, cover, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 200, (FOOT + TOP) / 2))
    o = bpy.context.object
    o.scale = (520, 400, TOP - FOOT)
    n = S.Net("cloud")
    n.t.nodes.remove(n.b)
    at = n.where()
    z = n.node("SeparateXYZ", at).outputs[2]
    at = n.node("VectorMath", at, (seed * 37.1, seed * 11.3, seed * 3.0), operation="ADD").outputs[0]
    lump = n.math("ADD", n.math("MULTIPLY", n.noise(at, size, 2.0, 0.5, (1.0, 1.0, 0.6)), 0.5), n.math("MULTIPLY", n.noise(at, size * 3.0, 9.0, 0.66), 0.5))
    high = n.span(z, FOOT, TOP, 0.0, 1.0)
    # What it takes to be cloud rises with the height, so they are flat below and heaped above.
    need = n.math("ADD", cover, n.math("MULTIPLY", n.math("POWER", high, 1.3), 0.17))
    body = n.math("MULTIPLY", n.span(n.math("SUBTRACT", lump, need), 0.0, 0.03, 0.0, 1.0), n.span(high, 0.0, 0.05, 0.0, 1.0))
    v = n.t.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (0.98, 0.98, 1, 1)
    v.inputs["Anisotropy"].default_value = 0.35
    v.inputs["Emission Color"].default_value = (*S.lin(82, 116, 196), 1)
    n.put(v.inputs["Density"], n.math("MULTIPLY", body, 2.2))
    n.put(v.inputs["Emission Strength"], n.math("MULTIPLY", body, 0.13))
    n.t.links.new(v.outputs[0], n.t.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(n.m)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    opt = dict(seed="8", width="1600", samples="32", cover="0.515", size="0.06", sun="200,55")
    opt.update(a.split("=", 1) for a in argv[1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising = int(opt["samples"]), True
    sc.cycles.volume_bounces, sc.cycles.max_bounces = 12, 14
    sc.render.resolution_x, sc.render.resolution_y = int(opt["width"]), int(int(opt["width"]) * 0.6)
    sc.view_settings.view_transform = "Standard"
    n = S.Net.__new__(S.Net)
    sc.world = n.m = bpy.data.worlds.new("blue")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Generated"]).outputs[2]
    c = n.mix(n.span(z, 0.0, 0.16, 0.0, 1.0), S.lin(150, 185, 235), S.lin(54, 104, 196))
    c = n.mix(n.span(z, 0.16, 0.55, 0.0, 1.0), c, S.lin(16, 52, 140))
    n.t.links.new(c, n.t.nodes["Background"].inputs[0])
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.color, d.angle = 4.6, (1, 0.95, 0.86), 0.01
    o = bpy.data.objects.new("sun", d)
    sc.collection.objects.link(o)
    b, h = (math.radians(float(v)) for v in opt["sun"].split(","))
    o.rotation_euler = Vector((-math.sin(b) * math.cos(h), -math.cos(b) * math.cos(h), -math.sin(h))).to_track_quat("-Z", "Y").to_euler()
    clouds(float(opt["seed"]), float(opt["cover"]), float(opt["size"]))
    cam = bpy.data.cameras.new("cam")
    cam.lens, cam.clip_end = 30, 5000
    o = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location = (0, 0, 0.05)
    o.rotation_euler = (math.pi / 2 + math.atan((0.5 - HORIZON) * 36 * 0.6 / 30), 0, 0)
    sc.render.filepath = os.path.abspath(argv[0])
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", argv[0], "in %.0f s" % (time.time() - t))


main()
