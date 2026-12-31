"""The intro's compass (intro_films.py, 947 to 1008): the eye draws back from a ship's compass whose card and needle spin.

A unit is the radius of the disc in the middle of the card. The camera, the needle's bearings and the card's turn are measured on
the original's frames (notes/ghidra/films.md, "INTRO"); the card is compass_card.py's own drawing:

    python3 -I tools/comfyui/films_ny/compass_card.py tools/comfyui/films_ny/out/intro/card.png
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import town_surfaces as S
from film_kit import path

SAMPLES = {"compass": 96}
CARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "intro", "card.png")
EDGE = 2.885
FOCUS = 35 / 36 * 640

HIGH = [(947, 61.6), (970, 62.6), (1008, 64.5)]                                # degrees over the card
MIDDLE = [(947, (353.0, 135.0)), (970, (342.0, 163.0)), (1008, (335.0, 168.6))]  # where the card's middle is seen, of 640 x 368
# Degrees from the picture's right, the short way round over the back.
NEEDLE = [(947, 36.5), (950, 18), (953, -1), (956, -16), (959, -31.5), (962, -43.5), (965, -53.5), (968, -58.5), (970, -65.5), (973, -70), (977, -72.5), (978, -57.5),
          (980, -29.5), (982, -0.5), (985, 31.5), (988, 63), (990, 81.5), (994, 112), (997, 126.5), (1000, 140), (1004, 151.5), (1008, 162.5)]
TURN = [(947, 625), (950, 530), (955, 370), (960, 207.5), (964, 65), (965, 39.5), (966, 22), (967, 10.5), (968, 2.5), (970, 0), (971, 1), (972, 1.5), (973, 15),
        (974, 38.5), (975, 69), (976, 104), (977, 138.5), (978, 169.5), (980, 222), (981, 248), (985, 353), (986, 379), (990, 481.5), (991, 508), (993, 553.5),
        (994, 563.5), (996, 583), (998, 604), (1000, 625.5), (1002, 648), (1004, 670), (1006, 692), (1007, 702.5), (1008, 713.5)]
NORTH = 225.0           # where the lily points at a turn of 0


def stand(cam, f):
    """The eye at a frame: over the card's middle by HIGH, turned so that the middle is seen where the original has it."""
    off, up = 2.86 + 0.0506 * (f - 947), math.radians(path(HIGH, f))
    x, y = path(MIDDLE, f)
    c, s = math.cos(up), math.sin(up)
    ahead = Vector((0, c, -s)) + Vector((1, 0, 0)) * ((320 - x) / FOCUS) + Vector((0, s, c)) * ((y - 184) / FOCUS)
    cam.location = (0, -off * c, off * s)
    cam.rotation_euler = ahead.to_track_quat("-Z", "Y").to_euler()


def printed():
    """The card: ink on laid paper, a little foxed and rubbed."""
    n = S.Net("m_card", 0.72, 0.25)
    im = n.node("TexImage")
    im.image = bpy.data.images.load(CARD)
    im.image.colorspace_settings.name = "Non-Color"
    im.interpolation = "Cubic"
    at = n.node("TexCoord").outputs["Object"]
    n.put(im.inputs[0], n.node("Mapping", at, (0.5, 0.5, 0), None, (0.5 / EDGE, 0.5 / EDGE, 1)).outputs[0])
    ink = n.span(im.outputs[0], 0.12, 0.88, 1.0, 0.0)
    rubbed = n.span(n.noise(at, 26.0, 4, 0.7), 0.28, 0.48, 0.90, 1.0)
    stains, grain = n.noise(at, 0.9, 5, 0.62), n.noise(at, 60.0, 3, 0.7)
    paper = n.mix(n.span(stains, 0.40, 0.72, 0.0, 0.55), S.lin(246, 240, 214), S.lin(226, 208, 164))
    paper = n.times(paper, n.span(grain, 0.3, 0.7, 0.94, 1.05))
    n.bump(grain, 0.25, 0.01)
    return n.done(n.mix(n.math("MULTIPLY", ink, rubbed), paper, S.lin(34, 28, 24)))


def pane():
    """The glass over it: clear, but for what it throws back of the light."""
    m = bpy.data.materials.new("m_pane")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, mix = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeMixShader")
    clear, shine, rim = t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeBsdfGlossy"), t.nodes.new("ShaderNodeFresnel")
    shine.inputs["Roughness"].default_value, rim.inputs["IOR"].default_value = 0.30, 1.45
    for a, b in ((rim.outputs[0], mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (shine.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        t.links.new(a, b)
    return m


def blade(steel):
    """The needle: two long points from a boss, ridged along the middle; along x."""
    long, wide, thick, ridge = 2.72, 0.165, 0.035, 0.055
    v, f = [], []
    for s in (1, -1):
        k = len(v)
        for x, w in ((0.0, wide), (0.5, wide * 0.97), (1.3, wide * 0.62), (2.2, wide * 0.22), (long, 0.004)):
            h = 0.3 + 0.7 * (w / wide)
            v += [(s * x, -w, 0), (s * x, 0, ridge * h), (s * x, w, 0), (s * x, 0, -thick * h)]
        for j in range(4):
            a, b = k + 4 * j, k + 4 * j + 4
            f += [(a + i, b + i, b + (i + 1) % 4, a + (i + 1) % 4) for i in range(4)]
    return M.put(v, f, steel, "needle")


def compass():
    cam = M.view((0, 0, 1), 35, 0.5)
    cam.data.clip_start = 0.05
    brass, dull = Q.metal((206, 156, 66), 0.26, "m_brass", 0.35, 14), Q.metal((126, 88, 36), 0.42, "m_brass_low", 0.5, 18)
    black, steel = Q.simple((16, 15, 14), 0.42, 0.4, "m_black", 0.2, 20), Q.metal((58, 58, 62), 0.27, "m_blued", 0.25, 12)
    wood = Q.simple((74, 38, 22), 0.45, 0.4, "m_case", 0.6, 6)

    # The card floats a little below the rim of the bowl.
    ring = [(EDGE * math.cos(a), EDGE * math.sin(a), 0) for a in np.linspace(0, math.tau, 181)[:-1]]
    card = M.put(ring, [tuple(range(180))], printed(), "card")
    lip = M.turned([(EDGE, 0.0), (EDGE + 0.012, -0.004), (EDGE + 0.012, -0.04)], dull, 180, "lip")
    lip.parent = card

    # The bowl: a black trough, then brass in steps with fine lines turned into it, then the case it hangs in.
    M.turned([(EDGE + 0.03, -0.5), (EDGE + 0.13, -0.2), (EDGE + 0.17, 0.34)], black, 180, "trough")
    steps = [(3.055, 0.34)]
    r = 3.055
    for wide, z in ((0.05, 0.42), (0.035, 0.40), (0.035, 0.44), (0.03, 0.42), (0.10, 0.50), (0.035, 0.47), (0.035, 0.50), (0.13, 0.48)):
        steps += [(r + 0.008, z), (r + wide - 0.010, z + 0.004), (r + wide - 0.004, z - 0.045), (r + wide, z - 0.045)]
        r += wide
    steps += [(r, 0.2)]
    M.turned(steps, brass, 240, "bowl", False)
    M.turned([(r, 0.05), (r + 0.10, 0.05), (r + 0.12, 0.30), (r + 0.2, 0.36), (9.0, 0.36)], wood, 180, "case")

    needle = blade(steel)
    needle.location = (0, 0, 0.25)
    boss = M.turned([(0.0, 0.150), (0.03, 0.148), (0.05, 0.128), (0.065, 0.122), (0.13, 0.115), (0.20, 0.092), (0.25, 0.058), (0.272, 0.034), (0.29, 0.030), (0.30, 0.012), (0.29, -0.006), (0.27, -0.03), (0.0, -0.03)], steel, 96, "boss")
    boss.location = (0, 0, 0.27)
    M.turned([(0.05, 0.3), (0.05, 0.05), (0.09, 0.0)], brass, 32, "pin")
    glass = M.put([(3.05 * math.cos(a), 3.05 * math.sin(a), 0.56) for a in np.linspace(0, math.tau, 121)[:-1]], [tuple(range(120))], pane(), "glass")
    glass.visible_shadow = False

    # Light from a cabin window behind it to the left, which the glass throws back, and a warm fill.
    R.room_light((0.55, 0.52, 0.46), 0.62, 0.30)
    window = R.lamp((-2.0, 7.0, 10.6), (0, 0.4, 0), 1150, (2.0, 1.6), (255, 248, 230))
    window.visible_glossy = True
    R.lamp((-6.5, -1.0, 7.5), (0, 0, 0), 260, (3.0, 3.0), (255, 236, 204))

    sc = bpy.context.scene
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.2

    def animate(f):
        for o in (card, needle, cam):
            o.animation_data_clear()
        for g in (f - 1, f, f + 1):
            card.rotation_euler = (0, 0, math.radians(path(TURN, g) + NORTH - 90))
            needle.rotation_euler = (0, 0, math.radians(path(NEEDLE, g)))
            card.keyframe_insert("rotation_euler", frame=g)
            needle.keyframe_insert("rotation_euler", frame=g)
        stand(cam, f)
        sc.frame_set(f)
    return animate
