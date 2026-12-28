"""Mock-up 2's figures as sprites: each model seen three-quarter (an orthographic camera 35 degrees
above the sea, as the chart's port markers are drawn), standing in a shadow-catcher sea at its
waterline (what lies under it is hidden, so a whale or a serpent rises out of the water) and lit from
the chart's sun's side (the upper left), 50 degrees high so the shadows stay short. Each writes NAME.png (RGBA, the figure and its
shadow), NAME_fig.png (the figure alone) and NAME.json (where the figure's own outline lies in it), for compose_border.py.

    Blender -b -P border_figures.py -- OUTDIR [samples=48] [only=name,name]
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUTDIR = argv[0]
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
SAMPLES = int(opts.get("samples", 48))
ONLY = set(opts["only"].split(",")) if "only" in opts else None

M = kit.MODELS
SH = kit.SHIPS
# name: path, turns first, yaw, share of its height under the water, a floating figure's shadow drop,
# mirrored (the left-facing twin of a right-facing figure)
FIGURES = {
    "galleon_l": (os.path.join(SH, "galleon.glb"), [], 200, 0.05, None),
    "galleon_r": (os.path.join(SH, "galleon.glb"), [], -20, 0.05, None),
    "fluyt_l": (os.path.join(SH, "fluyt.glb"), [], 200, 0.05, None),
    "fluyt_r": (os.path.join(SH, "fluyt.glb"), [], -20, 0.05, None),
    "brig_l": (os.path.join(SH, "brig.glb"), [], 160, 0.05, None),
    "brig_r": (os.path.join(SH, "brig.glb"), [], 20, 0.05, None),
    "whale_l": (os.path.join(M, "whale.glb"), [("z", 90)], 15, 0.3, None, True),
    "whale_r": (os.path.join(M, "whale.glb"), [("z", 90)], -15, 0.3, None),
    "serpent_l": (os.path.join(M, "serpent.glb"), [("z", 90)], 15, 0.28, None),
    "serpent_r": (os.path.join(M, "serpent.glb"), [("z", 90)], -15, 0.28, None, True),
    "windhead_r": (os.path.join(M, "windhead.glb"), [], -10, 0.0, 0.3),
    "windhead_l": (os.path.join(M, "windhead.glb"), [], 10, 0.0, 0.3, True),
}
ELEV = math.radians(35)
RES = 800


def render(name, path, pre, yaw, sink, drop, mirror=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    ob = kit.glb(path, 2.0, (0, 0, 0), yaw=yaw, pre=pre, by="length", sink=sink, name=name, mirror=mirror)
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    height = co[:, 2].max() - co[:, 2].min()
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -(drop or 0) * height))
    plane = bpy.context.active_object
    plane.scale = (30, 30, 1)
    plane.is_shadow_catcher = True

    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.82, 0.86, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    S.world = w
    # Higher than the chart's 30 degrees, so a ship's shadow does not reach twice its length.
    el = math.radians(float(opts.get("sunel", 50)))
    toward = Vector((0.7071 * math.cos(el), -0.7071 * math.cos(el), -math.sin(el)))
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = 3.2
    sd.angle = math.radians(2)
    sd.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("sun", sd)
    S.collection.objects.link(so)
    so.rotation_euler = toward.to_track_quat("-Z", "Y").to_euler()

    look = Vector((0, math.cos(ELEV), -math.sin(ELEV)))
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.clip_end = 100
    cam = bpy.data.objects.new("cam", cd)
    S.collection.objects.link(cam)
    up = Vector((1, 0, 0)).cross(look)
    xs, ys = co @ np.array([1, 0, 0]), co @ np.array(up[:])
    span = max(xs.max() - xs.min(), ys.max() - ys.min())
    # Room for the shadow, which falls to the lower right.
    mid = Vector((1, 0, 0)) * ((xs.min() + xs.max()) / 2 + 0.3 * span) + up * ((ys.min() + ys.max()) / 2 - 0.3 * span)
    cd.ortho_scale = span * 2.4
    cam.location = mid - look * 30
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    S.camera = cam

    kit.cycles(RES, RES, SAMPLES, os.path.join(OUTDIR, name + ".png"))
    S.render.film_transparent = True
    S.render.image_settings.color_mode = "RGBA"
    bpy.context.view_layer.update()
    pts = [world_to_camera_view(S, cam, Vector(p)) for p in co[:: max(1, len(co) // 4000)]]
    px = np.array([[p.x * RES, (1 - p.y) * RES] for p in pts])
    # Only what stands above the water counts as the figure's outline.
    above = co[:: max(1, len(co) // 4000)][:, 2] > 0.0 if not drop else np.ones(len(px), bool)
    px = px[above]
    meta = {"fig_cx": float((px[:, 0].min() + px[:, 0].max()) / 2), "fig_cy": float((px[:, 1].min() + px[:, 1].max()) / 2),
            "fig_w": float(px[:, 0].max() - px[:, 0].min()), "fig_h": float(px[:, 1].max() - px[:, 1].min())}
    json.dump(meta, open(os.path.join(OUTDIR, name + ".json"), "w"))
    bpy.ops.render.render(write_still=True)
    # The figure alone, still cut at the waterline (the sea a holdout now): compose_border.py takes the
    # shadow as what the first render has beyond this one, and sets how dark it lies.
    plane.is_shadow_catcher = False
    plane.is_holdout = True
    S.render.filepath = os.path.join(OUTDIR, name + "_fig.png")
    bpy.ops.render.render(write_still=True)
    print("SPRITE", name, meta)


os.makedirs(OUTDIR, exist_ok=True)
for name, spec in FIGURES.items():
    if ONLY and name not in ONLY:
        continue
    render(name, *spec)
