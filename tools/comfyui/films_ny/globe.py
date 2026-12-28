"""The Chronik's turning globe for Grafikk: ny (film GLOBE, ChronicleBoard at CPANEL + (45, 57)): the
command icons' Tripo globe (tools/comfyui/icons/commands/models/globe.glb) with its ball turned once
round in the original's 33 frames (GLOBE.SMK: 32 frames and the ring frame, 10 a second, looped), on
a clear background, as large in its 96 x 96 frame as the original's (the pin at the top row, the
foot on the bottom one).

    Blender -b -P tools/comfyui/films_ny/globe.py -- OUT_DIR [frames=0,8] [scale=4] [samples=32]

writes OUT_DIR/NNN.png (96 x scale square, RGBA). The ball is the model's faces within BALL_R of
BALL_AT (the fit of its vertices: 0.2875 round (0, 0, 0.65)); the rings, the pin and the stand stay.
The light is the overhaul's icons' (tools/comfyui/icons/commands/icon_render.py): Cycles, the
Standard view, a sun of energy 4 with a 2 degree disc from the upper left and the sky's fill.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_kit as sk  # noqa: E402

MODEL = os.path.join(HERE, "..", "icons", "commands", "models", "globe.glb")
FRAMES = 33
SIZE = 96
BALL_AT = Vector((0.0, 0.0, 0.65))
BALL_R = 0.302
# The view: a little from above, as the original's ring shows as a flat ellipse, and turned so the
# meridian ring shows as an arc on the right, as the original's.
ELEV = 14.0
AZIM = 62.0
SUN_TOWARD = (-0.55, -0.6, 0.6)


def opts_from(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a)


def split_ball(obj):
    """Separates the faces of the ball (every corner within BALL_R of BALL_AT) into an object of
    their own, pivoting on BALL_AT."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    ball = [f for f in bm.faces if all((v.co - BALL_AT).length < BALL_R for v in f.verts)]
    me = obj.data.copy()
    rest = bmesh.new()
    rest.from_mesh(obj.data)
    keep = {f.index for f in ball}
    bmesh.ops.delete(rest, geom=[f for f in rest.faces if f.index in keep], context="FACES")
    rest.to_mesh(obj.data)
    rest.free()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Translation(-BALL_AT))
    ball_obj = bpy.data.objects.new("ball", me)
    bpy.context.scene.collection.objects.link(ball_obj)
    ball_obj.location = BALL_AT
    print("BALL", len(keep), "faces of", len(keep) + len(obj.data.polygons))
    return ball_obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts = opts_from(argv[1:])
    scale = int(opts.get("scale", 4))
    samples = int(opts.get("samples", 32))
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    sk.reset()
    sc = sk.setup_render(SIZE * scale, SIZE * scale, samples, transparent=True)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
    bg.inputs["Strength"].default_value = 0.75
    sc.world = world
    sk.sun(SUN_TOWARD, energy=4.0, colour=(1.0, 0.97, 0.92))
    before = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=MODEL)
    globe = [o for o in sc.objects if o not in before and o.type == "MESH"][0]
    globe.data.transform(globe.matrix_world)
    globe.parent = None
    globe.matrix_world = Matrix.Identity(4)
    ball = split_ball(globe)
    # The camera: orthographic, fitted so the model spans the frame's height, centred across.
    e, a = math.radians(ELEV), math.radians(AZIM)
    look = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)))
    right = look.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(look)
    pts = [v.co for v in globe.data.vertices] + [v.co + BALL_AT for v in ball.data.vertices]
    xs = [p.dot(right) for p in pts]
    ys = [p.dot(up) for p in pts]
    h = (max(ys) - min(ys)) * SIZE / (SIZE - 1.0)
    mid = right * (max(xs) + min(xs)) / 2 + up * (max(ys) + min(ys)) / 2
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = h
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = mid - look * 10
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    os.makedirs(out_dir, exist_ok=True)
    for f in range(FRAMES):
        if only is not None and f not in only:
            continue
        # Once round in the 33 frames, west to east (anticlockwise from above), so frame 33 is 0.
        ball.rotation_euler = (0, 0, math.tau * f / FRAMES)
        sk.render(os.path.join(out_dir, "%03d.png" % f))


if __name__ == "__main__":
    main()
