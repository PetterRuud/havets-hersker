"""The two workers that stand in a row on the shipyard's list (HICONS, assets/harbor/workers.png, 11 x 22 pixels each) for
Grafikk: ny, grown in code as the news films' people are (tools/blender/bodies.py) and laid out by the original's own
pixels: 0 the master, a blue jacket, white trousers and a three-cornered hat; 1 the workman, who counts for two: a grey
cap, long dark hair, a grey-brown jacket, brown trousers. Both face us, their arms at their sides, a red belt with a gold
buckle, black boots.

    Blender -b -P tools/comfyui/workers_ny/workers_render.py -- OUTDIR

writes OUTDIR/worker_0.png and worker_1.png, 32 times the original's size on a clear ground (make_workers.py runs this).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/blender"))
import bodies as B  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
PX = 0.085              # a pixel of the original, in metres: 22 of them are a man with his hat on
SCALE = 32
S = B.S


def at(px, py, y=0.0):
    """A place by the original's pixels, from the frame's upper left corner; y is towards (-) or from us."""
    return Vector(((px - 5.5) * PX, y, (22 - py) * PX))


def part(clay, colours, step=0.007, seed=1, fold=0.02, woven=True):
    """What is grown from the clay, each label in its colour, with folds where it is cloth."""
    points, tris, quads, own, labels = clay.skin(step)
    tint = np.array([S.lin(*colours[q]) for q in labels], np.float32)[own]
    weave = np.full(len(points), 1.0 if woven else 0.0, np.float32)
    o = B.solid("part", points, tris, quads, B.body_material(), {"tint": tint, "weave": weave})
    if fold:
        v = np.zeros(len(points) * 3, np.float32)
        o.data.vertices.foreach_get("normal", v)
        wave = B.soft_noise(points * np.float32((9, 9, 5)) + seed * 3.1, seed) - 0.5 + 0.5 * (B.soft_noise(points * 21 + seed, seed + 5) - 0.5)
        o.data.vertices.foreach_set("co", (points + v.reshape(-1, 3) * (fold * wave)[:, None]).astype(np.float32).ravel())
        o.data.update()
    return o


def head(skin, hair, beard=None):
    c = B.Clay(0.02)
    m = at(5.5, 4.0, -0.02)
    c.ball(m + Vector((0, 0.01, 0.03)), (0.118, 0.13, 0.125), "skin")
    c.ball(m + Vector((0, -0.04, -0.075)), (0.088, 0.085, 0.085), "skin")
    c.limb(m + Vector((0, -0.125, 0.02)), m + Vector((0, -0.155, -0.035)), 0.014, 0.024, "skin")
    c.limb(m + Vector((-0.07, -0.105, 0.045)), m + Vector((0.07, -0.105, 0.045)), 0.022, 0.022, "skin")
    c.limb(m + Vector((-0.035, -0.118, -0.078)), m + Vector((0.035, -0.118, -0.078)), 0.012, 0.012, "lips")
    for s in (-1, 1):
        c.ball(m + Vector((s * 0.05, -0.128, 0.008)), (0.019, 0.014, 0.015), "eyes")
        c.ball(m + Vector((s * 0.062, -0.09, -0.035)), (0.036, 0.032, 0.032), "skin")
    c.limb(at(5.5, 6.6), at(5.5, 5), 0.085, 0.08, "skin")
    if beard:
        c.ball(m + Vector((0, -0.045, -0.115)), (0.082, 0.082, 0.05), "beard")
    part(c, {"skin": skin, "lips": beard or tuple(v * 0.7 for v in skin), "eyes": (26, 18, 14), "beard": beard or skin}, 0.006, 3, 0.0, False)
    c = B.Clay(0.02)
    c.ball(m + Vector((0, 0.05, 0.05)), (0.128, 0.13, 0.13), "hair")
    if hair[1]:             # long, down to the shoulders on both sides
        for s in (-1, 1):
            c.line([m + Vector((s * 0.115, -0.01, 0.07)), m + Vector((s * 0.145, -0.02, -0.03)), m + Vector((s * 0.15, 0.0, -0.13)), m + Vector((s * 0.135, 0.02, -0.2))], [0.05, 0.05, 0.05, 0.03], "hair")
        c.ball(m + Vector((0, 0.08, -0.08)), (0.14, 0.08, 0.13), "hair")
    else:
        for s in (-1, 1):
            c.limb(m + Vector((s * 0.12, 0.0, 0.04)), m + Vector((s * 0.12, 0.01, -0.05)), 0.03, 0.022, "hair")
    part(c, {"hair": hair[0]}, 0.007, 5, 0.03, False)


def tricorne(colour, trim):
    """A three-cornered hat, a corner out to each side and one behind: the brim is turned up between them, highest over the brow."""
    m = at(5.5, 2.75, 0.0)
    n, rows, points, tints = 96, 14, [], []
    for j in range(rows + 1):
        k = j / rows
        for i in range(n):
            q = math.tau * i / n
            away = 0.5 - 0.5 * math.cos(3 * (q - math.pi / 2))      # 0 at a corner, 1 between two
            reach = 0.15 + k * (0.25 - 0.19 * away ** 0.8)
            up = (0.15 * away ** 0.9 + 0.045 * (1 - away)) * k ** 1.15
            points.append(m + Vector((reach * math.cos(q) * 1.02, reach * math.sin(q) * 0.95, up)))
            tints.append(S.lin(*(trim if j >= rows - 1 else colour)))
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows) for i in range(n)]
    o = B.solid("brim", np.float32(points), np.zeros((0, 3), int), np.array(faces), B.body_material(), {"tint": np.float32(tints), "weave": np.ones(len(points), np.float32)})
    thick = o.modifiers.new("thick", "SOLIDIFY")
    thick.thickness, thick.offset = 0.016, 0
    c = B.Clay(0.02)
    c.ball(m + Vector((0, 0.01, 0.04)), (0.15, 0.15, 0.185), "hat")
    part(c, {"hat": colour}, 0.007, 8, 0.012)


def cap(colour):
    c = B.Clay(0.02)
    m = at(5.5, 2.2, 0.01)
    c.ball(m + Vector((0, 0.0, 0.02)), (0.158, 0.165, 0.15), "cap")
    c.cuts.clear()
    for k in range(24):         # its rolled edge
        q, w = math.tau * k / 24, math.tau * (k + 1) / 24
        c.limb(m + Vector((0.155 * math.cos(q), 0.16 * math.sin(q), -0.045)), m + Vector((0.155 * math.cos(w), 0.16 * math.sin(w), -0.045)), 0.034, 0.034, "edge")
    part(c, {"cap": colour, "edge": tuple(v * 0.72 for v in colour)}, 0.007, 9, 0.02)


def worker(coat, trousers, skin, hair, buckle=(222, 168, 40), seed=1, beard=None):
    head(skin, hair, beard)
    # The jacket: a broad chest, the arms a little out from the sides, its hem over the hips.
    c = B.Clay(0.03)
    c.ball(at(5.5, 8.4, 0.01), (0.235, 0.15, 0.2), "coat")
    c.ball(at(5.5, 10.4, 0.0), (0.2, 0.14, 0.2), "coat")
    c.limb(at(3.0, 7.25, 0.0), at(8.0, 7.25, 0.0), 0.085, 0.085, "coat")
    for s in (-1, 1):
        c.ball(at(5.5 + s * 1.2, 8.4, -0.085), (0.1, 0.075, 0.11), "coat")
        c.line([at(5.5 + s * 2.75, 7.45, 0.0), at(5.5 + s * 3.55, 9.9, 0.03), at(5.5 + s * 3.6, 12.7, -0.03)], [0.095, 0.078, 0.07], "coat")
        c.ball(at(5.5 + s * 3.6, 12.6, -0.03), (0.082, 0.082, 0.045), "cuff")
        c.ball(at(5.5 + s * 1.6, 12.2, 0.02), (0.12, 0.13, 0.11), "coat")
        c.limb(at(5.5 + s * 0.35, 6.75, -0.09), at(5.5 + s * 1.5, 6.35, 0.02), 0.035, 0.04, "collar")
    part(c, {"coat": coat, "cuff": tuple(v * 0.62 for v in coat), "collar": tuple(v * 0.45 for v in coat)}, 0.007, seed, 0.035)
    c = B.Clay(0.01)
    for y0, y1 in ((6.9, 10.9),):
        c.line([at(5.5, y0, -0.12), at(5.5, 8.4, -0.168), at(5.5, y1, -0.152)], 0.014, "gap")
    part(c, {"gap": (12, 12, 16)}, 0.006, 2, 0.0)
    c = B.Clay(0.008)
    for s in (-1, 1):
        for y in (7.7, 8.7, 9.7):
            c.ball(at(5.5 + s * 0.62, y, -0.17), 0.019, "button")
    part(c, {"button": (226, 190, 96)}, 0.005, 2, 0.0, False)
    # The belt over it, and its buckle.
    c = B.Clay(0.012)
    for k in range(32):
        q, w = math.tau * k / 32, math.tau * (k + 1) / 32
        c.limb(at(5.5, 11.5) + Vector((0.222 * math.cos(q), 0.168 * math.sin(q), 0)), at(5.5, 11.5) + Vector((0.222 * math.cos(w), 0.168 * math.sin(w), 0)), 0.034, 0.034, "belt", (Vector((0, 0, 1)), 0.8))
    part(c, {"belt": (112, 34, 28)}, 0.006, 4, 0.0, False)
    c = B.Clay(0.01)
    c.ball(at(5.5, 11.5, -0.2), (0.05, 0.022, 0.05), "gold")
    part(c, {"gold": buckle}, 0.005, 4, 0.0, False)
    # The hands.
    c = B.Clay(0.015)
    for s in (-1, 1):
        w = at(5.5 + s * 3.6, 13.0, -0.035)
        c.ball(w + Vector((0, 0, -0.045)), (0.05, 0.055, 0.062), "skin")
        c.limb(w + Vector((0, -0.01, -0.07)), w + Vector((-s * 0.008, -0.012, -0.145)), 0.045, 0.034, "skin", (Vector((1, 0, 0)), 1.2))
        c.limb(w + Vector((-s * 0.03, -0.045, -0.03)), w + Vector((-s * 0.045, -0.06, -0.1)), 0.02, 0.017, "skin")
    part(c, {"skin": skin}, 0.006, 6, 0.0, False)
    # Wide trousers to the calf, the boots.
    c = B.Clay(0.02)
    c.ball(at(5.5, 13.0, 0.01), (0.205, 0.142, 0.13), "cloth")
    for s in (-1, 1):
        c.line([at(5.5 + s * 1.3, 13.2, 0.0), at(5.5 + s * 1.62, 16.0, -0.02), at(5.5 + s * 1.7, 18.35, 0.0)], [0.12, 0.118, 0.113], "cloth")
        c.limb(at(5.5 + s * 1.5, 14.0, -0.1), at(5.5 + s * 1.8, 18.0, -0.1), 0.022, 0.03, "cloth")
    part(c, {"cloth": trousers}, 0.007, seed + 20, 0.022)
    c = B.Clay(0.015)
    for s in (-1, 1):
        x = 5.5 + s * 1.75
        c.limb(at(x, 18.3, 0.01), at(x, 20.0, 0.01), 0.075, 0.07, "stocking")
        c.limb(at(x, 20.1, 0.01), at(x, 21.2, 0.01), 0.084, 0.07, "boot")
        c.line([at(x, 21.25, 0.02), at(x + s * 0.65, 21.35, -0.1), at(x + s * 1.15, 21.45, -0.16)], [0.062, 0.056, 0.044], "boot")
    part(c, {"stocking": (150, 104, 60), "boot": (52, 54, 60)}, 0.006, 7, 0.0, False)


def stage():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 96, True
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 11 * SCALE, 22 * SCALE, 100
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.86, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    cam = bpy.data.cameras.new("c")
    cam.type, cam.ortho_scale = "ORTHO", 22 * PX
    o = sc.camera = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(o)
    o.location, o.rotation_euler = (0, -8, 11 * PX), (math.radians(90), 0, 0)
    for way, power, colour, soft in (((-38, 0, -40), 4.4, (1.0, 0.95, 0.86), 6), ((60, 0, 60), 0.7, (0.8, 0.88, 1.0), 40)):
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy, sun.color, sun.angle = power, colour, math.radians(soft)
        q = bpy.data.objects.new("sun", sun)
        sc.collection.objects.link(q)
        q.rotation_euler = Matrix.Rotation(math.radians(way[2]), 3, "Z").to_4x4().to_3x3().to_euler()
        q.rotation_euler = (Matrix.Rotation(math.radians(way[2]), 3, "Z") @ Matrix.Rotation(math.radians(abs(way[0])), 3, "X")).to_euler()


def shoot(name):
    bpy.context.scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in (0, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        stage()
        if k == 0:
            worker((62, 92, 176), (216, 214, 208), (206, 146, 104), ((44, 30, 22), False), seed=1)
            tricorne((58, 58, 64), (128, 128, 132))
        else:
            worker((132, 122, 110), (146, 92, 54), (200, 138, 98), ((62, 34, 22), True), seed=2, beard=(92, 54, 34))
            cap((150, 148, 150))
        shoot("worker_%d" % k)
