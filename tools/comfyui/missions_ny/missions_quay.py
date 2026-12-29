"""The mission letter's pictures with people in them (7, 8, 9, 17, 18) and the wanted man's bill (6), made as the
others are (missions_scenes.py, which runs them and holds what they share):

 6 pirat         the bill with the wanted pirate's likeness nailed up on the quay
 7 mann          a captain, hand on hip, the other on his rapier
 8 frau          a lady with a fan
 9 gruppe        two musketeers and three hands
17 ausruestung   eight soldiers behind four cannon
18 moral         a mutiny against the evening sky, all in silhouette

The originals of 6 to 9 and 17 stand on one quay before one ship, and so do these: quay() builds it. The people are
Tripo's (models/, from words alone, 2026-12-29, brought down by tools/blender/slim_glb.py), their clothes dyed
to the originals' here.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import missions_scenes as M
import missions_fire as F
import open_sea as O
import picture_surfaces as Q
import sail_ships as V
import town_surfaces as S

W, H = M.W, M.H
MODELS = "tools/comfyui/missions_ny/models/%s.glb"
WATER, EYE = -2.4, 1.3      # the quay's stones are z 0


# --- People ------------------------------------------------------------------------------------------------

def figure(name, tall, at, yaw=-90.0, dye=None, mirror=False, rough=0.8):
    """A person `tall` high with hat and all, standing at `at`, looking along yaw (-90 is at the camera). dye is a
    function of the nodes, the colour and the share of the height, that gives the colour back."""
    objs = M.model(MODELS % name, tall, at, yaw)
    for o in objs:
        if mirror:
            a = math.radians(yaw)
            side = Vector((-math.sin(a), math.cos(a), 0))
            o.data.transform(Matrix.Translation(at) @ Matrix.Scale(-1, 4, side) @ Matrix.Translation(-Vector(at)))
            o.data.flip_normals()
        for k, slot in enumerate(o.material_slots):
            m = slot.material.copy()
            m.name = "%s_%d" % (name, len(bpy.data.materials))
            slot.material = m
            n = S.Net.__new__(S.Net)
            n.m, n.t = m, m.node_tree
            n.b = next(q for q in n.t.nodes if q.type == "BSDF_PRINCIPLED")
            for key in ("Metallic", "Roughness"):
                for link in list(n.b.inputs[key].links):
                    n.t.links.remove(link)
            n.b.inputs["Metallic"].default_value, n.b.inputs["Roughness"].default_value = 0.0, rough
            n.b.inputs["Specular IOR Level"].default_value = 0.25
            if dye:
                paint = n.b.inputs["Base Color"].links[0].from_socket
                z = n.node("SeparateXYZ", n.where()).outputs[2]
                n.t.links.new(dye(n, paint, n.math("DIVIDE", n.math("SUBTRACT", z, at[2]), tall)), n.b.inputs["Base Color"])
    return objs


def parts_of(n, c):
    s = n.node("SeparateColor", c)
    return s.outputs[0], s.outputs[1], s.outputs[2]


def band(n, k, low, high, soft=0.01):
    return n.math("MULTIPLY", n.span(k, low - soft, low + soft, 0.0, 1.0), n.span(k, high - soft, high + soft, 1.0, 0.0))


def olive_coat(n, c, k):
    """The captain's dark coat faded to the original's pale olive."""
    r, g, b = parts_of(n, c)
    light = n.math("ADD", n.math("MULTIPLY", r, 0.4), n.math("MULTIPLY", g, 0.6))
    m = n.math("MULTIPLY", n.span(n.math("DIVIDE", r, g), 1.16, 1.34, 1.0, 0.0), n.span(n.math("DIVIDE", b, g), 1.04, 1.16, 1.0, 0.0))
    m = n.math("MULTIPLY", n.math("MULTIPLY", m, band(n, k, 0.29, 0.855)), n.span(light, 0.16, 0.24, 1.0, 0.0))
    pale = n.times(S.lin(172, 163, 130), n.math("ADD", 0.42, n.math("MULTIPLY", n.math("SQRT", light), 1.5)))
    return n.mix(m, c, pale)


def gown(n, c, k):
    """The lady's silk: the blue paler and greyer, the gold browner, the hair fairer."""
    r, g, b = parts_of(n, c)
    light = n.math("ADD", n.math("MULTIPLY", g, 0.7), n.math("MULTIPLY", b, 0.3))
    blue = n.span(n.math("SUBTRACT", b, n.math("MULTIPLY", r, 1.6)), 0.02, 0.06, 0.0, 1.0)
    ruffle = n.math("MULTIPLY", blue, n.span(g, 0.05, 0.1, 1.0, 0.0))
    c1 = n.mix(blue, c, n.times(S.lin(104, 138, 166), n.math("ADD", 0.3, n.math("MULTIPLY", light, 2.4))))
    c1 = n.mix(ruffle, c1, n.times(S.lin(40, 72, 98), n.math("ADD", 0.5, n.math("MULTIPLY", light, 9.0))))
    gold = n.math("MULTIPLY", n.span(n.math("SUBTRACT", r, n.math("MULTIPLY", b, 3.0)), 0.04, 0.1, 0.0, 1.0), n.span(k, 0.8, 0.83, 1.0, 0.0))
    c1 = n.mix(gold, c1, n.times(S.lin(158, 122, 76), n.math("ADD", 0.35, n.math("MULTIPLY", light, 2.0))))
    hair = n.math("MULTIPLY", n.span(n.math("DIVIDE", r, b), 3.0, 3.8, 0.0, 1.0), n.span(k, 0.86, 0.9, 0.0, 1.0))
    return n.mix(n.math("MULTIPLY", hair, 0.8), c1, n.times(S.lin(232, 188, 84), n.math("ADD", 0.25, n.math("MULTIPLY", light, 2.6))))


def forester(n, c, k):
    """The musketeer's coat a livelier green."""
    r, g, b = parts_of(n, c)
    m = n.span(n.math("SUBTRACT", g, n.math("MULTIPLY", r, 1.25)), 0.0, 0.008, 0.0, 1.0)
    return n.mix(m, c, n.node("VectorMath", c, (2.0, 2.7, 1.7), operation="MULTIPLY").outputs[0])


def in_green(n, c, k):
    """The man in blue again as the young one behind: green waistcoat, dark breeches."""
    r, g, b = parts_of(n, c)
    light = n.math("ADD", n.math("MULTIPLY", g, 0.7), n.math("MULTIPLY", b, 0.3))
    blue = n.span(n.math("SUBTRACT", b, n.math("MULTIPLY", r, 1.4)), 0.01, 0.04, 0.0, 1.0)
    c = n.mix(blue, c, n.times(S.lin(64, 120, 72), n.math("ADD", 0.2, n.math("MULTIPLY", light, 5.5))))
    c = n.mix(band(n, k, 0.2, 0.52), c, n.times(c, 0.12))
    return n.mix(n.span(k, 0.955, 0.965, 0.0, 1.0), c, n.times(c, 0.35))


# --- The quay ------------------------------------------------------------------------------------------------

def long_gun(at, yaw, long=2.6, r=0.2, lift=0.62):
    """A ship's cannon, all black, on its low truck; yaw is where it points."""
    iron, dark = Q.metal((44, 44, 48), 0.45, "m_gun", 0.5, 9, (28, 26, 28)), Q.wood((44, 32, 26), "m_truck", "x")
    k = long / 2.6
    prof = [(0.0, -0.16), (0.05, -0.15), (0.06, -0.08), (0.035, -0.04), (0.15, 0.0), (1.0, 0.03), (1.08, 0.06), (1.08, 0.12), (0.98, 0.15), (0.94, 0.8), (1.0, 0.82), (1.0, 0.88), (0.9, 0.9), (0.84, 1.5), (0.9, 1.52), (0.9, 1.58), (0.8, 1.6), (0.7, 2.35), (0.78, 2.37),
            (0.78, 2.41), (0.72, 2.43), (0.86, 2.54), (0.9, 2.58), (0.86, 2.62), (0.5, 2.62), (0.46, 2.5), (0.0, 2.4)]
    o = M.turned([(a * r, z * k) for a, z in prof], iron, 36, "gun")
    o.modifiers.new("edges", "EDGE_SPLIT").split_angle = math.radians(28)
    o.location, o.rotation_euler = Vector(at) + Vector((0, 0, lift)), (0, math.pi / 2 - 0.02, math.radians(yaw))
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    parts = [M.box((0.75 * k, s * r * 1.15, lift * 0.62), (1.5 * k, 0.09, lift * 0.62), dark) for s in (1, -1)] + [M.box((0.75 * k, 0, lift * 0.35), (1.5 * k, r * 2.3, 0.08), dark)]
    for x in (0.2, 1.25):
        for s in (1, -1):
            w = M.turned([(0.0, 0.0), (0.17, 0.0), (0.17, 0.09), (0.0, 0.09)], dark, 24, "wheel", False)
            w.location, w.rotation_euler = (x * k, s * (r * 1.15 + (0.05 if s > 0 else 0.14)), 0.17), (-math.pi / 2, 0, 0)
            parts.append(w)
    p = M.joined(parts, "truck")
    p.matrix_world = m
    return o


def high_footed(r, brace):
    """sail_ships.py's galleon with its courses cut high, so that the hull shows under them."""
    for foot, truck, thick, top, tiers in (((1.75, 0, 1.0), (1.45, 0, 9.0), 0.14, 5.1, ((4.9, 2.2, 3.05, 2.35), (7.95, 1.45))),
                                           ((-0.7, 0, 1.0), (-1.05, 0, 10.0), 0.16, 5.6, ((5.4, 2.55, 3.3, 2.7), (8.75, 1.65)))):
        r.square_mast(foot, truck, (top, top + 3.3), tiers, brace, 1.25, 1.8, thick, 0.27, basket=True)
    for foot, truck, thick, top, fore, peak in (((-2.35, 0, 1.6), (-2.7, 0, 8.3), 0.12, 6.0, (-0.1, 0.32, 4.65), (-4.0, 0.32, 6.3)),
                                                ((-3.95, 0, 2.6), (-4.25, 0, 8.75), 0.11, 6.7, (-1.75, 0.32, 5.0), (-5.6, 0.32, 6.65))):
        at = r.mast(foot, truck, thick)
        r.top(at(top), 0.32, True)
        r.tube("spar", [fore, Vector(fore).lerp(Vector(peak), 0.45), peak], [0.03, 0.05, 0.025], 8)
        r.furled(fore, peak, 0.1, 19)
        for s in (1, -1):
            r.shrouds([(foot[0] + 0.1 - 0.2 * k, s * 0.72, 2.75 if foot[0] > -3 else 3.35) for k in range(4)], at(top - 0.1), 14, 0.009)
        r.rope(peak, at(truck[2] - 0.2), 0.011)
    r.tube("spar", [(-4.6, 0.0, 2.85), (-6.45, 0.0, 3.55)], [0.06, 0.03], 8)
    r.rope((-6.4, 0, 3.55), (-4.2, 0, 8.4), 0.012)
    r.tube("spar", [(4.4, 0, 2.2), (6.4, 0, 3.1)], [0.1, 0.04], 8)
    for a, c in (((1.5, 0, 7.9), (6.2, 0, 3.0)), ((1.6, 0, 5.1), (5.2, 0, 2.5)), ((-1.0, 0, 8.7), (1.6, 0, 5.4)), ((-0.85, 0, 5.5), (1.7, 0, 2.2)), ((-2.6, 0, 6.2), (-0.8, 0, 2.6)), ((-4.2, 0, 6.9), (-2.4, 0, 3.6))):
        r.rope(a, c, 0.014)


def great_ship(origin, yaw, scale, sails, tint=(0.62, 0.5, 0.42), brace=-26, val=0.8, seed=9, light=0.45):
    V.ship("galleon", origin, yaw, brace, sails=sails, worn=0.4, light=light, scale=scale, seed=seed, sat=0.45, val=val, tint=tint, rig=high_footed)


def quay(sails=(255, 246, 230), sunny=(168, 46, 3.7), stacks=True, blocks=True, dim=1.0, ship=((-1.49, 12.8), 126, 1.25), tone=(1.0, 1.0, 1.0)):
    cam = M.view((0, 0, EYE), 35, 0.503)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.74, -0.09, tone=tone, haze_height=0.08, haze_most=0.6, light=0.95 * dim, low=(172, 198, 230), high=(52, 100, 172))
    M.sun(*sunny[:2], sunny[2], (255, 238, 216), 1.0)
    cam.location.z = EYE - WATER
    sea = O.sea(cam, [], deep=(6, 36, 100), body=(22, 86, 170))
    sea.location.z = WATER
    cam.location.z = EYE
    bpy.context.view_layer.update()
    # The sea knows its own heights: the camera's place in its colours is the one it was laid out from.
    for node in bpy.data.materials["m_open_sea"].node_tree.nodes:
        if node.type == "VECT_MATH" and node.operation == "SUBTRACT":
            node.inputs[1].default_value = tuple(cam.location)
    # The ship as it would stand by the quay's edge, moved off from the eye and grown by as much.
    (x, y), yaw, scale = ship
    far = 1.4
    great_ship((x * far, y * far, EYE + (WATER - EYE) * far), yaw, scale * far, sails)
    ground = Q.land((30, 25, 20), (84, 70, 54), (104, 88, 66), 2.4, 0.9, (1.0, 1.0, 1.0), "m_quay_top", 0.5)
    edge = lambda X: np.interp(X, (-4, -2.6, -1.0, 0.2, 9), (3.9, 4.45, 8.7, 9.3, 9.3))  # noqa: E731
    M.terrain(-6, 9, 0.6, 9.5, 0.05, lambda X, Y: np.where(Y < edge(X), 0.012 * M.rumple(X, Y, 0.5, 4), -0.6), ground)
    side = Q.stone((92, 82, 70), (0.5, 0.22), 0.03)
    for a, b in (((-6, 3.2), (-2.6, 4.45)), ((-2.6, 4.45), (-1.0, 8.7)), ((-1.0, 8.7), (0.2, 9.3)), ((0.2, 9.3), (9, 9.3))):
        M.straight_wall(a, b, WATER - 0.5, [(0, 0.1), (1, 0.1)], side, 0.16)
    rail = Q.wood((150, 116, 78), "m_quay_rail", "z", vary=0.35)
    small_rail((-2.72, 4.1, 0.12), (-1.0, 8.75, 0.12), 0.36, 13, rail)
    small_rail((-4.4, 3.2, 0.12), (-2.72, 4.1, 0.12), 0.36, 6, rail)
    # The jetty beyond it with its casks.
    dark = Q.wood((70, 54, 42), "m_jetty", "x", (0.2, "y"))
    M.box((-3.55, 9.3, 0.0), (2.4, 0.9, 0.1), dark)
    for x in (-4.6, -3.9, -3.1, -2.5):
        M.box((x, 8.9, -1.2), (0.12, 0.12, 2.9), dark)
    for px, d in ((124, 9.2), (166, 9.1), (182, 9.5), (207, 9.2), (150, 9.6)):
        M.cask(((px - 480) / 933 * d, d, 0.05), 0.19, 0.46, (112, 84, 58), px)
    if blocks:
        rnd = random.Random(8)
        cut = Q.simple((78, 70, 62), 0.95, 0.1, "m_cut_stone", 0.45, 6.0, 0.8)
        a, b = Vector((-2.05, 3.5, 0)), Vector((-0.62, 6.3, 0))
        way = (b - a).normalized()
        turn = math.atan2(way.y, way.x)
        for row, (count, off, up, keep) in enumerate(((9, 0.0, 0.0, 1.0), (9, 0.28, 0.0, 1.0), (8, 0.06, 0.2, 0.75), (7, 0.32, 0.2, 0.5))):
            for k in range(count):
                if rnd.random() < keep:
                    p = a + way * (0.36 * k + 0.1 * row) + Vector((-way.y, way.x, 0)) * -off
                    M.soft(M.box((p.x, p.y, up + 0.1), (0.34, 0.24, 0.19), cut, turn + rnd.uniform(-0.05, 0.05)), 0.012)
        for px, d, up, w, h, t, c in ((436, 6.6, 0.0, 0.56, 0.42, 4, (150, 112, 82)), (424, 6.65, 0.45, 0.46, 0.36, -5, (156, 118, 88)), (360, 6.9, 0.0, 0.4, 0.3, 14, (120, 92, 68))):
            M.chest_crate(((px - 480) / 933 * d, d, up), (w, w * 0.85, h), t, c)
    if stacks:
        colour = (124, 90, 58)
        for px, d, z in ((688, 5.75, 0.0), (752, 5.7, 0.0), (817, 5.65, 0.0), (883, 5.6, 0.0), (949, 5.55, 0.0), (720, 5.72, 0.47), (785, 5.67, 0.47), (850, 5.62, 0.47), (917, 5.57, 0.47)):
            lying((px - 480) / 933 * d, d, z, 0.27, 0.8, colour, 14 + 0.3 * (px % 7))
        o = M.box((2.42, 5.4, 1.15), (0.3, 0.8, 0.25), Q.wood((104, 74, 52), "m_coffer", "y", (0.13, "x")), (0.0, 0.32, math.radians(38)))
        M.soft(o, 0.02)
    return cam


def lying(x, y, z, r, long, colour, turn):
    """A cask on its side at (x, y), its head towards us, turned a little to the left."""
    a = math.radians(turn)
    M.cask((x + math.sin(a) * long / 2, y + math.cos(a) * long / 2, z + r), r, long, colour).rotation_euler = (math.pi / 2, 0, -a)


def small_rail(a, b, high, count, material):
    a, b = Vector(a), Vector(b)
    prof = [(0.09, 0.0), (0.09, 0.1), (0.045, 0.14), (0.08, 0.24), (0.1, 0.36), (0.085, 0.46), (0.045, 0.66), (0.04, 0.74), (0.07, 0.8), (0.05, 0.86), (0.085, 0.92), (0.085, 1.0)]
    one = M.turned([(r * high, z * high) for r, z in prof], material, 16, "baluster")
    for k in range(count + 1):
        p = a.lerp(b, k / count)
        if k:
            M.again(one, p)
        else:
            one.location = p
    t = V.Parts()
    up = Vector((0, 0, high + 0.02))
    t.tube("wood", [a + up, b + up], 0.035, 8)
    t.done({"wood": material}, Matrix.Identity(4), {})


def standing(cam, px, feet, top):
    """Where someone stands whose feet and hat are at those heights of the picture, and how tall that is."""
    horizon = H * (1 - O.horizon_row(cam))
    d = EYE * 933 / (feet - horizon)
    return Vector(((px - 480) / 933 * d, d, 0.0)), EYE + (horizon - top) * d / 933


def scene_9():
    cam = quay()
    for name, px, feet, top, yaw, dye, mirror in (("musketeer", 466, 578, 183, -82, forester, False), ("musketeer", 688, 592, 180, -100, forester, True), ("blueman", 546, 540, 222, -84, None, False), ("blueman", 602, 510, 250, -70, in_green, False),
                                                  ("sailor", 832, 540, 230, -62, None, False)):
        at, tall = standing(cam, px, feet, top)
        figure(name, tall, at, yaw, dye, mirror)


def scene_7():
    cam = quay()
    d = 2.95
    at = Vector(((640 - 480) / 933 * d, d, 0.1))
    figure("captain", 1.96, at, -74, olive_coat)
    rapier(Vector(((783 - 480) / 933 * (d - 0.02), d - 0.02, 0.0)), 1.03)


def rapier(at, high):
    """Stood on its point, the cup and the crossbar under the hand."""
    steel, grip = Q.metal((176, 186, 200), 0.25, "m_blade", 0.1), Q.simple((36, 28, 26), 0.6, name="m_grip")
    t = V.Parts()
    t.tube("steel", [at, at + Vector((0, 0, high * 0.2)), at + Vector((0, 0, high - 0.16))], [0.004, 0.011, 0.016], 8)
    top = at + Vector((0, 0, high - 0.16))
    t.tube("grip", [top, top + Vector((0, 0, 0.12))], 0.014, 10)
    t.tube("steel", [top + Vector((0, 0, 0.115)), top + Vector((0, 0, 0.13)), top + Vector((0, 0, 0.15)), top + Vector((0, 0, 0.165))], [0.012, 0.024, 0.024, 0.008], 12)
    t.tube("steel", [top + Vector((-0.12, 0, 0.025)), top + Vector((0.12, 0, 0.025))], 0.007, 8)
    bow = [top + Vector((0.06 * math.sin(math.pi * k / 10) + 0.012, -0.02, 0.01 + 0.12 * k / 10)) for k in range(11)]
    t.tube("steel", bow, 0.006, 6)
    t.done({"steel": steel, "grip": grip}, Matrix.Identity(4), {})
    cup = M.turned([(0.012, 0.0), (0.045, 0.006), (0.078, 0.03), (0.084, 0.052), (0.079, 0.052), (0.043, 0.012), (0.012, 0.006)], steel, 40, "cup")
    cup.location = top - Vector((0, 0, 0.02))


def scene_8():
    cam = quay()
    # A little light from beside us, that the nose's shadow does not cut the face.
    M.sun(200, 30, 1.1, (255, 232, 214), 25)
    d = 1.95
    figure("lady", 1.78, Vector(((650 - 480) / 933 * d, d, 0.09)), -86, gown, rough=0.5)


def scene_17():
    cam = quay((196, 180, 206), (172, 40, 2.0), stacks=False, dim=0.8, blocks=False)
    first = figure("musketeer", 1.0, (0, 0, 0), 0, forester)
    horizon = H * (1 - O.horizon_row(cam))
    for px, top, d, yaw in ((451, 230, 5.3, -86), (572, 247, 6.3, -80), (640, 258, 6.8, -88), (690, 262, 7.2, -94), (736, 262, 6.7, -80), (786, 276, 8.6, -90), (858, 266, 8.0, -96), (920, 266, 7.9, -100)):
        tall = EYE + (horizon - top) * d / 933
        for o in first:
            M.again(o, Vector(((px - 480) / 933 * d, d, 0)), math.radians(yaw), tall)
    for o in first:
        o.hide_render = True
    for px, py, d in ((284, 470, 4.6), (516, 440, 5.6), (626, 414, 6.6), (752, 397, 7.6)):
        # px, py is the muzzle's middle: the gun comes back from there towards us.
        a, long = math.radians(158), 1.75
        long_gun(Vector(((px - 480) / 933 * d, d, 0)) - Vector((math.cos(a), math.sin(a), 0)) * long, 158, long, 0.15, EYE - (py - horizon) * d / 933)
    for x, z in ((-1.02, 0.0), (-1.06, 0.44), (-2.2, 0.0), (-2.24, 0.44)):
        M.cask((x - 1.12, 4.2, z + 0.225), 0.225, 1.1, (74, 56, 44), 0, (0, 90))


# --- The bill --------------------------------------------------------------------------------------------------

def likeness():
    """The wanted man, our own pirate, rendered in grey; engraved() draws him in lines."""
    out = os.path.join(M.HERE, "render", "likeness.png")
    M.reset()
    M.room((210, 210, 210), 0.55)
    cam = M.look((0, -6, 0.6), (0, 0, 0.5), 152)
    for o in M.model("tools/comfyui/icons/things/pirate.glb", 1.0, (0, 0, 0), -76):
        o.modifiers.new("weld", "WELD").merge_threshold = 1e-4
        o.modifiers.new("round", "SUBSURF").render_levels = 3
        o.modifiers.new("soft", "SMOOTH").iterations = 10
        for m in o.data.materials:
            n = S.Net.__new__(S.Net)
            n.m, n.t = m, m.node_tree
            n.b = next(q for q in n.t.nodes if q.type == "BSDF_PRINCIPLED")
            paint = n.b.inputs["Base Color"].links[0].from_socket
            r, g, b = parts_of(n, paint)
            beard = n.span(n.math("SUBTRACT", r, n.math("MULTIPLY", g, 2.2)), 0.05, 0.12, 0.0, 1.0)
            grey = n.math("ADD", n.math("MULTIPLY", n.math("MAXIMUM", r, b), 0.8), 0.12)
            v = n.math("ADD", n.math("MULTIPLY", grey, n.math("SUBTRACT", 1.0, beard)), n.math("MULTIPLY", beard, 0.95))
            n.t.links.new(n.node("CombineColor", v, v, v).outputs[0], n.b.inputs["Base Color"])
            for key in ("Metallic", "Roughness"):
                for link in list(n.b.inputs[key].links):
                    n.t.links.remove(link)
            n.b.inputs["Metallic"].default_value, n.b.inputs["Roughness"].default_value = 0.0, 0.9
    M.sun(140, 40, 3.2, (255, 255, 255), 3)
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising = 48, True
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = out
    sc.render.image_settings.color_mode = "RGBA"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    return out


def blurred(a, k):
    for axis in (0, 1):
        n = 2 * k + 1
        c = np.cumsum(np.pad(a, [(n, 0) if q == axis else (0, 0) for q in (0, 1)], mode="edge"), axis)
        a = (np.take(c, range(n, c.shape[axis]), axis) - np.take(c, range(0, c.shape[axis] - n), axis)) / n
        a = np.roll(a, -k, axis)
    return a


def bill(likeness_png, wide=1100, high=1240):
    """The bill's ink, 0 to 1, as a picture: the likeness in pen strokes, seven lines of a hand nobody reads."""
    img = bpy.data.images.load(likeness_png)
    w, h = img.size
    a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    tone, inside = a[..., :3].mean(-1), a[..., 3]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    rng = np.random.default_rng(6)
    wob = blurred(rng.random((h, w)).astype(np.float32), 14)
    wob = (wob - wob.mean()) / wob.std() * 3.0
    ink = np.zeros_like(tone)
    # Strokes laid one way after another as it darkens.
    for way, gap, start in ((58, 9.0, 0.82), (118, 9.5, 0.55), (20, 8.0, 0.36), (88, 7.0, 0.2)):
        c, s = math.cos(math.radians(way)), math.sin(math.radians(way))
        line = 0.5 + 0.5 * np.cos((x * c + y * s + wob) * math.tau / gap)
        ink = np.maximum(ink, np.clip((np.clip((start - tone) / 0.3, 0, 1) * 0.62 - (1 - line)) / 0.18 + 0.4, 0, 1) * (tone < start))
    dx, dy = np.gradient(blurred(tone * inside + (1 - inside) * 1.1, 2))
    edge = np.hypot(dx, dy)
    ink = np.maximum(ink * inside, np.clip((edge - 0.022) / 0.03, 0, 1))
    ink *= np.clip((h * 0.85 - y) / (0.12 * h), 0, 1)
    page = np.zeros((high, wide), np.float32)
    left, top = 40, -20
    page[:h + top, left:left + w] = ink[-top:, :wide - left]
    rnd = random.Random(66)
    # The hand: up-strokes and loops along a line, words of a few letters.
    for row in range(6):
        px, base = 130.0, 985 + row * 44
        end = wide - 130 - (40 if row % 2 else 0) - (330 if row == 5 else 0)
        while px < end:
            for _ in range(rnd.randint(2, 8)):
                tall, loop = rnd.choice((13, 15, 15, 30, 32, -14)), rnd.uniform(9, 15)
                for q in range(60):
                    k = q / 60
                    u, v = px + loop * k + 3.4 * math.sin(math.tau * k), base - abs(tall) * (0.5 - 0.5 * math.cos(math.tau * k)) * (1 if tall > 0 else -0.8)
                    i, j = int(v), int(u + (base - v) * 0.25)
                    page[max(0, i - 1):i + 2, max(0, j - 1):j + 1 + (k > 0.5)] = rnd.uniform(0.6, 1.0)
                px += loop
            px += rnd.uniform(16, 30)
    page = np.maximum(page, 0) * (0.72 + 0.28 * blurred(rng.random(page.shape).astype(np.float32), 6))
    out = bpy.data.images.new("bill", wide, high, float_buffer=True)
    out.colorspace_settings.name = "Non-Color"
    out.pixels = np.repeat(np.clip(page[::-1], 0, 1)[..., None], 4, -1).ravel()
    return out


def parchment(name, ink, colour=(226, 204, 128)):
    n = S.Net(name, 0.85, 0.12)
    on = n.colour_of("on")
    blot, stain, fibre = n.noise(on, 3.0, 5, 0.65), n.noise(on, 1.3, 4, 0.6), n.noise(on, 60.0, 3, 0.7)
    c = n.times(S.lin(*colour), n.span(blot, 0.3, 0.7, 0.66, 1.18))
    c = n.mix(n.span(stain, 0.44, 0.66, 0.0, 0.75), c, S.lin(168, 126, 62))
    # Browner towards its edges, where hands and weather had it.
    x, y, _ = n.node("SeparateXYZ", on).outputs[:3]
    rim = n.math("MINIMUM", n.math("MINIMUM", x, n.math("SUBTRACT", 1.0, x)), n.math("ADD", y, 0.02))
    c = n.mix(n.span(n.math("ADD", rim, n.math("MULTIPLY", n.math("SUBTRACT", blot, 0.5), 0.12)), 0.0, 0.09, 0.7, 0.0), c, S.lin(140, 98, 48))
    c = n.times(c, n.span(fibre, 0.3, 0.7, 0.9, 1.06))
    img = n.node("TexImage", on)
    img.image, img.extension = ink, "CLIP"
    c = n.mix(n.math("MULTIPLY", img.outputs[0], 0.86), c, S.lin(52, 38, 24))
    n.bump(n.math("ADD", blot, n.math("MULTIPLY", fibre, 0.3)), 0.35, 0.02)
    return n.done(c)


def hung(corners, material, roll, seed, name="bill", curl=0.0):
    """A sheet hung by its rolled-up top: corners are its upper left and right, lower left and right; its edges
    are torn, its foot curls up a little."""
    ul, ur, ll, lr = [Vector(p) for p in corners]
    rng = np.random.default_rng(seed)
    n, m = 90, 110
    tear = [np.interp(np.linspace(0, 1, m + 1), np.linspace(0, 1, 34), 0.008 * np.sin(np.arange(34) * 0.45 + side) + rng.normal(0, 0.004, 34) + (-0.035 if side else 0.02) * (rng.random(34) < 0.1)) for side in (0, 1)]
    out = (ur - ul).cross(ll - ul).normalized() * -1
    if out.y > 0:
        out = -out
    verts, on = [], []
    for j in range(m + 1):
        v = j / m
        for i in range(n + 1):
            u = i / n
            e = tear[0][j] * (1 - u) + tear[1][j] * u
            foot = 0.012 * math.sin(9 * u + seed) + 0.01 * math.sin(23 * u) if v > 0.96 else 0
            p = ul.lerp(ur, u + e).lerp(ll.lerp(lr, u + e), v + foot)
            wave = 0.03 * math.sin(5.1 * v + 2.2 * u + seed) + 0.022 * math.sin(4.7 * u - 7.3 * v) + 0.008 * math.sin(13 * v + 9 * u)
            corner = curl * max(0.0, (v - 0.8) / 0.2) ** 2 * max(0.0, 1 - u / 0.35) ** 1.5
            p += out * (wave * (ur - ul).length * (0.3 + v) + corner)
            verts.append(p)
            on.append((u, 1 - v, 0))
    o = M.put(verts, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], material, name, True, {"on": on})
    way = ur - ul
    c = M.curl("roll", material, way.length * 1.06, lambda t: roll * (1 + 0.12 * abs(2 * t - 1) ** 3), 2.6, 0.012 * roll / 0.05, 110, 40, 0.004)
    c.location, c.rotation_euler = (ul + ur) / 2 + out * roll * 0.6, way.to_track_quat("X", "Z").to_euler()
    return o, out


def scene_6():
    grey = likeness()
    M.reset()
    ink = bill(grey)
    cam = quay((255, 246, 230), (136, 40, 4.8), stacks=False, blocks=False, ship=((0.25, 17.4), 122, 1.25))
    at = lambda px, py, d: Vector(((px - 480) / 933 * d, d, EYE - (py - 290) * d / 933))  # noqa: E731
    paper = parchment("m_bill", ink)
    hung((at(412, 92, 1.5), at(926, 24, 1.6), at(400, 556, 1.42), at(946, 640, 1.52)), paper, 0.05, 6, "bill", 0.05)
    # Its nail, the post behind.
    iron = Q.metal((58, 56, 60), 0.45, "m_nail", 0.4)
    nail = M.turned([(0.0, 0.03), (0.022, 0.028), (0.03, 0.012), (0.026, 0.0), (0.009, -0.004), (0.008, -0.11), (0.0, -0.13)], iron, 9, "nail", False)
    nail.scale = (0.8,) * 3
    nail.location, nail.rotation_euler = at(560, 24, 1.36), (math.radians(62), 0, math.radians(-48))
    post = Q.wood((112, 58, 34), "m_post", "z", vary=0.4)
    M.soft(M.box(at(646, 300, 1.75), (0.2, 0.16, 3.2), post, 0.12), 0.012)
    # The board at the left with a small one of the same bill.
    board = Q.wood((178, 104, 44), "m_board", "x", (0.13, "z"), 0.35)
    q = at(58, 446, 2.6)
    M.soft(M.box(q, (0.54, 0.035, 0.53), board, math.radians(-7)), 0.008)
    M.box(at(112, 560, 2.68), (0.07, 0.07, 0.9), Q.wood((104, 52, 36), "m_leg", "z"))
    hung((at(14, 376, 2.52), at(137, 368, 2.5), at(18, 494, 2.52), at(137, 488, 2.5)), paper, 0.016, 3, "little", 0.01)
    M.pose(M.turned([(0.0, 0.012), (0.01, 0.01), (0.008, 0.0), (0.0, 0.0)], iron, 9, "tack"), at(78, 374, 2.46), (80, 0, 0))
    # A cask on its side, its head towards us.
    lying(at(368, 494, 3.9).x + 0.1, 4.3, 0.0, 0.33, 0.85, (120, 72, 46), 16)
    # Another ship's stern over the quay's edge: its gallery and rail, a lantern on its bracket, shrouds.
    d = 6.2
    dark, warm = Q.wood((58, 40, 32), "m_gallery", "x", (0.12, "z")), Q.wood((128, 82, 50), "m_gallery_rail", "z")
    for py0, py1, px1 in ((290, 302, 150), (302, 318, 140), (318, 332, 120), (332, 352, 98)):
        a, b = at(-90, py1, d), at(px1, py0, d)
        M.soft(M.box(((a.x + b.x) / 2, d + 0.6, (a.z + b.z) / 2), (b.x - a.x, 1.6, b.z - a.z), dark), 0.015)
    small_rail(tuple(at(-60, 288, d - 0.1)), tuple(at(134, 288, d - 0.1)), 0.33, 11, warm)
    small_rail(tuple(at(134, 288, d - 0.1)), tuple(at(134, 288, d - 0.1) + Vector((0.02, 1.4, 0))), 0.33, 7, warm)
    r = V.Rig(6)
    r.tube("spar", [at(6, 260, d + 0.5), at(3, 20, d + 0.5)], [0.07, 0.05], 10)
    r.tube("spar", [at(-20, 116, d + 0.4), at(110, 131, d + 0.4)], [0.05, 0.035], 8)
    r.shrouds([at(px, 250, d + 0.7) for px in (8, 28, 48, 68)], at(8, 60, d + 0.7), 14, 0.009)
    r.rope(at(100, 131, d + 0.4), at(100, 142, d + 0.4), 0.008)
    r.rope(at(100, 170, d + 0.4), at(100, 224, d + 0.4), 0.006)
    c = at(100, 172, d + 0.4)
    r.tube("dark", [c, c + Vector((0, 0, 0.03)), c + Vector((0, 0, 0.15)), c + Vector((0, 0, 0.2))], [0.035, 0.05, 0.06, 0.012], 8)
    r.done({"spar": Q.wood((70, 44, 34), "m_spar_6", "z"), "rope": Q.simple((44, 36, 32), 0.9, name="m_rope_6"), "dark": Q.simple((40, 38, 40), 0.5, name="m_lantern_6")}, Matrix.Identity(4), {})


# --- The mutiny ------------------------------------------------------------------------------------------------

def fist(at, r):
    """A closed hand: the palm, four knuckles and the thumb across them."""
    at = Vector(at)
    out = [[(at - Vector((0, 0, r * 0.7)), r), (at + Vector((0, 0, r * 0.2)), r * 1.05)]]
    for k in range(4):
        x = r * (0.95 - 0.62 * k)
        out.append([(at + Vector((x, 0, r * 0.75)), r * 0.42), (at + Vector((x, -r * 0.8, r * 0.7)), r * 0.42), (at + Vector((x, -r, -r * 0.1)), r * 0.4)])
    out.append([(at + Vector((r * 1.15, -r * 0.2, -r * 0.5)), r * 0.42), (at + Vector((r * 0.9, -r * 0.9, r * 0.25)), r * 0.36)])
    return out


def flesh(limbs, material, fine=0.018, rounds=9, cloth=0.03):
    """A body of rounded limbs grown together: limbs are lists of (point, radius)."""
    parts = []
    for limb in limbs:
        for (a, ra), (b, rb) in zip(limb, limb[1:]):
            a, b = Vector(a), Vector(b)
            t = V.Parts()
            t.tube("wood", [a, b], [ra, rb], 14)
            parts += t.done({"wood": material}, Matrix.Identity(4), {})
        for a, ra in limb:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=ra, location=a)
            bpy.context.object.data.materials.append(material)
            parts.append(bpy.context.object)
    o = M.joined(parts, "body")
    m = o.modifiers.new("grown", "REMESH")
    m.mode, m.voxel_size = "VOXEL", fine
    m = o.modifiers.new("soft", "SMOOTH")
    m.factor, m.iterations = 0.6, rounds
    t = bpy.data.textures.new("folds", "CLOUDS")
    t.noise_scale = 0.16
    m = o.modifiers.new("folds", "DISPLACE")
    m.texture, m.strength, m.mid_level = t, cloth, 0.5
    return o


def evening():
    """The mutiny's sky, that the news films' rebels stand before too: the camera, a point of the picture d away, the
    black of what stands against it and of its wood."""
    cam = M.view((0, 0, 1.4), 35, 0.9)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.5, 0.17, tone=(0.72, 0.15, 0.05), haze=(226, 82, 10), haze_height=0.3, haze_most=0.85, dark=0.42, light=0.5, low=(200, 80, 30), high=(40, 20, 26))
    # The sun low behind them: it only touches their edges.
    M.sun(-28, 9, 3.2, (255, 120, 50), 2)
    M.sun(40, 12, 2.2, (255, 96, 40), 2)
    at = lambda px, py, d: Vector(cam.location) + M.ray(cam, px / W, py / H).normalized() * (d / M.ray(cam, px / W, py / H).normalized().y)  # noqa: E731
    return cam, at, Q.simple((20, 13, 12), 0.9, 0.15, "m_shape", 0.4), Q.wood((46, 28, 20), "m_shape_wood", "z", vary=0.5)


def gallows(at, black, wood):
    """The mast with its top and shrouds, the yard slung aslant and the rope from it."""
    r = V.Rig(18)
    # The mast in its bands, the timbers of its cap, the crow's nest behind it.
    foot, top = at(266, 640, 9.0), at(312, -60, 9.0)
    r.tube("spar", [foot, foot.lerp(top, 0.5), top], [0.3, 0.27, 0.22], 18)
    for k in (0.3, 0.46, 0.62, 0.78, 0.86):
        c = foot.lerp(top, k)
        r.tube("spar", [c, c + Vector((0, 0, 0.12))], 0.32, 18)
    for (ax, ay), (bx, by), w in (((250, 58), (372, 22), 0.09), ((258, 34), (350, 60), 0.08), ((264, 108), (396, 70), 0.08), ((276, 16), (362, 20), 0.1), ((284, 92), (362, 100), 0.07)):
        r.tube("spar", [at(ax, ay, 8.9), at(bx, by, 9.1)], w, 8)
    c = at(268, 262, 10.6)
    r.top(c, 0.62, True)
    r.tube("spar", [c - Vector((0, 0, 0.5)), c + Vector((0, 0, 0.05))], [0.16, 0.5], 14)
    for z in (0.5, 0.68):
        loop = [c + Vector((0.72 * math.cos(math.tau * k / 24), 0.72 * math.sin(math.tau * k / 24), z)) for k in range(25)]
        r.tube("spar", loop, 0.035, 6)
    for k in range(12):
        a = math.tau * k / 12
        r.tube("spar", [c + Vector((0.6 * math.cos(a), 0.6 * math.sin(a), 0)), c + Vector((0.72 * math.cos(a), 0.72 * math.sin(a), 0.7))], 0.028, 5)
    # The yard slung aslant, its bands, the ropes from its ends.
    a, b = at(-30, 200, 8.2), at(738, 18, 8.2)
    r.tube("spar", [a, a.lerp(b, 0.4), b], [0.09, 0.13, 0.055], 12)
    for k in (0.17, 0.33, 0.52, 0.68, 0.9):
        c = a.lerp(b, k)
        r.tube("spar", [c, c + (b - a).normalized() * 0.14], 0.155 - 0.07 * k, 12)
    for (ax, ay), (bx, by), w, d in (((738, 20), (864, 414), 0.02, 8.0), ((864, 414), (912, 600), 0.02, 8.0), ((352, 52), (738, 16), 0.014, 8.2), ((-10, 186), (284, 66), 0.014, 8.3), ((354, 92), (424, 226), 0.02, 8.4), ((560, 30), (770, -20), 0.012, 8.2)):
        r.rope(at(ax, ay, d), at(bx, by, d), w)
    r.shrouds([at(px, py, 8.6) for px, py in ((-60, 500), (-10, 520), (40, 545), (90, 565), (140, 585))], at(278, 108, 8.9), 22, 0.017)
    r.shrouds([at(px, py, 9.6) for px, py in ((168, 560), (190, 565), (212, 570))], at(286, 130, 9.4), 26, 0.014)
    r.done({"spar": wood, "rope": black}, Matrix.Identity(4), {})


def scene_18():
    cam, at, black, wood = evening()
    gallows(at, black, wood)
    # The hanged man.
    r = V.Rig(19)
    r.rope(at(606, 50, 8.2), at(604, 104, 8.2), 0.02)
    r.done({"rope": black}, Matrix.Identity(4), {})
    hanged = figure("sailor", 1.62, (0, 0, 0), 118)
    d = 8.1
    q = at(600, 98, d)
    for o in hanged:
        o.data.materials.clear()
        o.data.materials.append(black)
        o.matrix_world = Matrix.Translation(q) @ Matrix.Rotation(math.radians(-13), 4, "Y") @ Matrix.Translation((0, 0, -1.58))
    # Their leader from behind, his left arm up.
    d = 3.0
    g = lambda px, py, back=0.0: at(px, py, d + back)  # noqa: E731
    flesh([[(g(455, 262), 0.135), (g(456, 292), 0.12)], [(g(456, 330), 0.085), (g(456, 366), 0.12)],
           [(g(372, 392), 0.13), (g(456, 384), 0.17), (g(536, 396), 0.14)], [(g(400, 452), 0.18), (g(456, 452), 0.2), (g(512, 456), 0.18)], [(g(428, 640), 0.2), (g(486, 640), 0.2)], [(g(400, 452), 0.18), (g(424, 540), 0.165), (g(428, 640), 0.2)], [(g(512, 456), 0.18), (g(490, 540), 0.165), (g(486, 640), 0.2)],
           [(g(372, 392), 0.13), (g(346, 318, -0.1), 0.088), (g(338, 246, -0.2), 0.072), (g(344, 206, -0.2), 0.055)], *fist(g(345, 180, -0.2), 0.052),
           [(g(540, 400), 0.135), (g(562, 476), 0.1), (g(566, 560), 0.09), (g(560, 640), 0.08)], [(g(414, 276), 0.024), (g(413, 288), 0.022)], [(g(497, 276), 0.024), (g(498, 288), 0.022)], [(g(424, 356), 0.06), (g(490, 356), 0.06)]], black, 0.012, 5, 0.055)
    rnd = random.Random(18)
    # His hair, and the rags of his sleeve.
    t = V.Parts()
    for _ in range(700):
        a, up = rnd.uniform(0, math.tau), rnd.uniform(-0.55, 1.0)
        w = math.sqrt(max(0.0, 1 - up * up))
        n = Vector((math.cos(a) * w, math.sin(a) * w, up))
        q = g(455, 258) + n * 0.132
        t.tube("wood", [q, q + n * 0.012 + Vector((rnd.uniform(-0.012, 0.012), 0, rnd.uniform(-0.04, -0.01)))], [0.014, 0.004], 5)
    for k in range(16):
        q = g(528 + 3.4 * k, 402 + 0.35 * k * k)
        t.tube("wood", [q, q + Vector((rnd.uniform(0.02, 0.07), 0, -rnd.uniform(0.03, 0.1)))], [0.03, 0.004], 5)
    t.done({"wood": black}, Matrix.Identity(4), {})
    # The one with the sword at the right, in a morion.
    d = 3.6
    flesh([[(g(780, 452), 0.13), (g(780, 474), 0.12)], [(g(780, 500), 0.1), (g(778, 540), 0.16)], [(g(720, 560), 0.15), (g(780, 560), 0.2), (g(838, 556), 0.14)], [(g(730, 660), 0.2), (g(830, 660), 0.2)],
           [(g(838, 552), 0.13), (g(870, 480), 0.095), (g(884, 418), 0.07), (g(890, 384), 0.055)], *fist(g(894, 360), 0.05)], black, 0.016, 7, 0.03)
    o = M.helmet(g(779, 462), 0.14, 90)
    o.data.materials.clear()
    o.data.materials.append(black)
    blade(g(897, 356, -0.05), g(820, 158, -0.05), 0.062, black)
    # Pikes, a halberd, a sickle on its pole.
    t = V.Parts()
    d = 5.0
    for (ax, ay), (bx, by), w in (((676, 640), (640, 348), 0.022), ((706, 640), (727, 300), 0.02), ((736, 384), (980, 452), 0.022)):
        t.tube("wood", [g(ax, ay), g(bx, by)], w, 8)
    t.done({"wood": black}, Matrix.Identity(4), {})
    cut = lambda pts, d: M.put([at(x, y, d) for x, y in pts] + [at(x, y, d) + Vector((0, 0.03, 0)) for x, y in pts], [tuple(range(len(pts))), tuple(range(len(pts), 2 * len(pts)))] + [(i, (i + 1) % len(pts), len(pts) + (i + 1) % len(pts), len(pts) + i) for i in range(len(pts))], black, "iron")  # noqa: E731
    cut([(637, 372), (632, 340), (638, 338), (648, 366), (676, 364), (677, 371), (650, 376), (650, 390), (634, 392), (622, 402), (618, 384), (622, 350), (632, 366)], 5.0)
    cut([(727, 268), (739, 306), (732, 332), (735, 342), (720, 342), (723, 332), (715, 306)], 5.0)
    hook = [(746, 386), (742, 372), (748, 356), (764, 344), (784, 340), (803, 342)]
    cut(hook + [(786, 347), (769, 353), (758, 366), (757, 380)], 5.0)
    cut([(866, 412), (882, 424), (896, 448), (892, 470), (884, 452), (870, 432)], 5.0)
    # Heads and arms in the press: at the left edge a man with a club, others before the shrouds.
    d = 3.2
    flesh([[(g(8, 356), 0.13), (g(36, 362), 0.105), (g(66, 434), 0.072), (g(80, 492), 0.05)], *fist(g(84, 512), 0.045)], black, 0.014, 5, 0.04)
    t = V.Parts()
    t.tube("wood", [g(60, 500, -0.05), g(262, 604, -0.05)], [0.045, 0.085], 10)
    t.done({"wood": wood}, Matrix.Identity(4), {})
    d = 4.2
    flesh([[(g(118, 600), 0.11), (g(130, 520), 0.085), (g(160, 452), 0.065), (g(166, 392), 0.045)], [(g(167, 376), 0.05), (g(170, 362), 0.04)]], black, 0.016, 6, 0.03)
    cut([(163, 366), (150, 318), (146, 296), (152, 300), (160, 322), (172, 362)], 4.2)
    for name, px, top, size, yaw, d in (("sailor", 4, 226, 1.8, 40, 3.25), ("sailor", 204, 446, 1.8, 70, 4.0), ("musketeer", 312, 506, 1.8, 110, 4.4), ("sailor", 914, 538, 1.8, 120, 4.4), ("blueman", 640, 512, 1.8, 95, 4.6), ("sailor", 588, 536, 1.8, 60, 4.8), ("blueman", 100, 548, 1.8, 80, 4.4)):
        q = at(px, top, d)
        for o in figure(name, size, (q.x, q.y, q.z - size), yaw):
            o.data.materials.clear()
            o.data.materials.append(black)


def blade(hand, tip, wide, material):
    """A broad sword from the hand to its tip."""
    way = tip - hand
    side = way.normalized().cross(Vector((0, 1, 0)))
    hilt = hand + way * 0.14
    pts = [hilt - side * wide * 0.62, hilt.lerp(tip, 0.86) - side * wide * 0.5, tip, hilt.lerp(tip, 0.82) + side * wide * 0.34, hilt + side * wide * 0.62]
    M.put(pts, [(0, 1, 2, 3, 4)], material, "blade").modifiers.new("thick", "SOLIDIFY").thickness = 0.012
    t = V.Parts()
    t.tube("wood", [hand - way * 0.13, hilt], [0.03, 0.026], 9)
    t.tube("wood", [hand - way * 0.16, hand - way * 0.12], [0.045, 0.045], 9)
    t.tube("wood", [hilt - side * 0.17 - way * 0.02, hilt, hilt + side * 0.17 - way * 0.02], [0.03, 0.024, 0.03], 9)
    t.done({"wood": material}, Matrix.Identity(4), {})


SCENES = {6: scene_6, 7: scene_7, 8: scene_8, 9: scene_9, 17: scene_17, 18: scene_18}
