"""The places of the seven promotion films (rank_films.py): each a function that builds the original's scene as its camera
saw it and gives the camera back. Places are read off the original's picture, 640 x 480: at() is the ground under a point of
it, R.place() a point so far off in one of its columns. A unit is a metre. The kits are the missions' and the news films'.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import films_ashore as SH
import missions_scenes as M
import open_sea as O
import picture_surfaces as Q
import rank_films as R
import rank_trees as T
import sail_ships as V
import town_surfaces as S

W, H, F = R.W, R.H, R.F
M.W, M.H = W, H             # the news films' kit has set its own
EYE = 1.55


def eye(horizon, high=EYE, lens=R.LENS):
    return M.view((0, 0, high), lens, horizon / H)


def at(cam, px, py, z=0.0):
    return M.spot(cam, px / W, py / H, z)


def day(cam, shift, scale=0.62, **more):
    O.sky(M.SKY, cam, M.SKY_HORIZON, scale, shift, aspect=H / W, **more)


def water(cam, level, wakes=(), **more):
    """The sea `level` below the ground, which is z 0."""
    high = cam.location.z
    cam.location.z = high - level
    o = O.sea(cam, wakes, **more)
    o.location.z = level
    cam.location.z = high
    bpy.context.view_layer.update()
    for node in o.active_material.node_tree.nodes:
        if node.type == "VECT_MATH" and node.operation == "SUBTRACT":
            node.inputs[1].default_value = tuple(cam.location)
    return o


def laid(a, b, r, material, turns=11.0, sag=0.0):
    """A thick rope from a to b, three strands laid round each other, turns to the metre."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    u = way.cross(Vector((0, 1, 0))).normalized()
    v = way.cross(u)
    long = (b - a).length
    t = V.Parts()
    n = int(long * turns * 14)
    for s in range(3):
        pts = []
        for i in range(n + 1):
            q = math.tau * (turns * long * i / n + s / 3)
            pts.append(a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) + (u * math.cos(q) + v * math.sin(q)) * r * 0.5)
        t.tube("rope", pts, r * 0.56, 8)
    return t.done({"rope": material}, Matrix.Identity(4), {})


def crate(p, size, turn=0.0, colour=(168, 124, 80), board=0.13, seed=0):
    """A packing case as the originals' films have them: upright boards on every side, a frame of battens round each side
    and round the sunk lid, its nails. p is its foot's middle."""
    w, d, h = size
    side, lid = Q.wood(colour, "m_crate_%d" % colour[0], "z", (board, "x"), 0.45, gap=0.05), Q.wood(colour, "m_cratelid_%d" % colour[0], "x", (board, "y"), 0.45, gap=0.05)
    end = Q.wood(colour, "m_crateend_%d" % colour[0], "z", (board, "y"), 0.45, gap=0.05)
    light = tuple(min(255, int(c * 1.1)) for c in colour)
    bx, by, bz = [Q.wood(light, "m_batten%s_%d" % (k, colour[0]), k, None, 0.45) for k in "xyz"]
    b, t = min(0.085, 0.17 * h), 0.022
    parts = [M.box((0, 0, h / 2 - 0.012), (w - 2 * t, d - 2 * t, h - 0.03), side)]
    for s in (-1, 1):
        parts.append(M.box((s * (w / 2 - t), 0, h / 2 - 0.012), (0.004, d - 2 * t, h - 0.03), end))
    parts.append(M.box((0, 0, h - 0.024), (w - 2 * t, d - 2 * t, 0.012), lid))
    for z in (b / 2, h - b / 2):
        for s in (-1, 1):
            parts.append(M.box((0, s * (d / 2 - t / 2), z), (w, t, b), bx))
            parts.append(M.box((s * (w / 2 - t / 2), 0, z), (t, d, b), by))
    for s in (-1, 1):
        for q in (-1, 1):
            parts.append(M.box((s * (w / 2 - b / 2), q * (d / 2 - t / 2 + 0.002), h / 2), (b, t, h - 2 * b), bz))
            parts.append(M.box((s * (w / 2 - t / 2 + 0.002), q * (d / 2 - b / 2), h / 2), (t, b, h - 2 * b), bz))
        parts.append(M.box((0, s * (d / 2 - b / 2), h - t / 2 + 0.003), (w, b, t), bx))
        parts.append(M.box((s * (w / 2 - b / 2), 0, h - t / 2 + 0.006), (b, d - 2 * b, t), by))
    for o in parts:
        soft = o.modifiers.new("soft", "BEVEL")
        soft.width, soft.segments = 0.004, 2
    o = M.joined(parts, "crate")
    return M.pose(o, p, (0, 0, turn))


def case(cam, x0, x1, top, d, deep, turn=0.0, up=0.0, colour=(168, 124, 80), board=0.13):
    """A crate whose front the original has from column x0 to x1, d metres off, its lid's front edge at the row top."""
    p = R.place(cam, (x0 + x1) / 2, d, up)
    return crate((p.x, p.y + deep / 2, up), ((x1 - x0) / F * d, deep, max(0.1, EYE - (top - cam["horizon"]) / F * d - up)), turn, colour, board)


def lying(p, r, long, colour, turn, roll=0):
    """A cask on its side on the ground at p, its axis turned from the way we look."""
    a = math.radians(turn)
    o = M.cask((p.x + math.sin(a) * long / 2, p.y + math.cos(a) * long / 2, p.z + r), r, long, colour)
    o.rotation_euler = (math.pi / 2, math.radians(roll), -a)
    return o


def rail(a, b, high, count, material, thick=0.05):
    M.balustrade(a, b, high, count, material)


def cobble(name, colours, scale=1.0, bump=1.0):
    """Trodden gravel: small stones, each its own shade."""
    n = S.Net(name, 0.92, 0.12)
    pos = n.where()
    cells = n.t.nodes.new("ShaderNodeTexVoronoi")
    n.put(cells.inputs["Vector"], pos)
    cells.inputs["Scale"].default_value = 26.0 * scale
    fine = n.t.nodes.new("ShaderNodeTexVoronoi")
    n.put(fine.inputs["Vector"], pos)
    fine.inputs["Scale"].default_value = 70.0 * scale
    own, small = n.node("SeparateColor", cells.outputs["Color"]).outputs[0], n.node("SeparateColor", fine.outputs["Color"]).outputs[1]
    c = n.mix(own, S.lin(*colours[0]), S.lin(*colours[1]))
    c = n.mix(n.span(small, 0.55, 1.0, 0.0, 0.7), c, S.lin(*colours[2]))
    c = n.times(c, n.span(cells.outputs["Distance"], 0.2, 0.75, 1.1, 0.35))
    c = n.times(c, n.span(n.noise(pos, 0.9, 5, 0.65), 0.3, 0.7, 0.6, 1.3))
    n.bump(n.math("ADD", n.math("MULTIPLY", cells.outputs["Distance"], -1.0), n.math("MULTIPLY", fine.outputs["Distance"], -0.35)), bump, 0.02 / scale)
    return n.done(c)


# --- 2: the quay -------------------------------------------------------------------------------------------

def broad_brig(r, brace):
    """The original's brig: three broad sails on a mast, the lowest nearly down to the rail."""
    r.square_mast((1.75, 0, 0.6), (1.62, 0, 9.4), (3.9, 6.5), ((3.95, 2.15, 1.45, 2.3), (6.6, 1.85), (8.85, 1.3)), brace, 1.12, 1.0, belly=0.26)
    r.square_mast((-1.25, 0, 0.6), (-1.5, 0, 9.5), (4.0, 6.6), ((4.05, 2.2, 1.5, 2.35), (6.75, 1.9), (9.0, 1.35)), brace, 1.14, 1.0, belly=0.26)
    V.gaff_and_head(r, (-1.45, 3.3, 1.5), (-3.7, 4.5), (-4.75, 1.75), 9.5, ((3.7, 1.15), (5.6, 2.15), (6.9, 2.85)), (1.62, 3.75, 6.1, 8.4), brace)


def quay():
    cam = eye(277)
    cam["horizon"] = 277.0
    day(cam, -0.16, 0.56, tone=(0.62, 0.74, 0.9), haze=(168, 186, 214), haze_height=0.07, haze_most=0.8, light=0.9, low=(172, 198, 230), high=(52, 100, 172))
    M.sun(118, 38, 4.2, (255, 238, 212), 1.0)
    level = -1.8
    # The brig coming in, her masts as high in the picture as the original's.
    d = (EYE - level) * F / (303 - 277)
    ship = R.place(cam, 236, d, level)
    V.plain("m_flag", (226, 220, 208), 0.15)
    V.ship("brig", ship, -54, -6, rig=broad_brig, sails=(222, 208, 184), worn=1.1, light=0.3, scale=264 / F * d / 9.6, seed=21, flag=[((1.6, 0, 9.6), 1.1), ((-1.6, 0, 9.4), 1.1)])
    water(cam, level, [O.wake(ship, -54, 30, 8)], deep=(3, 14, 34), body=(10, 44, 78), haze=(140, 162, 194), haze_from=45.0, haze_reach=160.0, haze_most=0.9, ripple=1.5, crest=(96, 150, 190), rough=0.22)
    ground = cobble("m_gravel", ((104, 98, 88), (172, 162, 146), (222, 214, 198)))
    M.terrain(-9, 9, 0.8, 9.0, 0.06, lambda X, Y: np.where(Y < 8.95, 0.012 * M.rumple(X, Y, 0.7, 4), -0.8), ground)
    M.box((0, 9.0, -0.75), (20, 0.34, 1.6), Q.stone((150, 140, 122), (0.9, 0.4), 0.02, "m_edge"))
    pale = Q.wood((164, 126, 84), "m_rail2", "z", vary=0.35)
    M.balustrade((-6.2, 8.75, 0.05), (1.6, 8.75, 0.05), 0.56, 25, pale)
    # The jetty at the left on its piles, and the stem of a boat drawn up on it.
    old = Q.wood((86, 64, 46), "m_pile", "z", vary=0.5)
    boards = Q.wood((98, 74, 52), "m_jetty2", "x", (0.3, "y"), 0.45)
    a, b = Vector((-21.5, 28.0, 0.62)), Vector((-13.6, 46.0, 0.62))
    way = b - a
    turn = math.atan2(way.y, way.x)
    for lift, thick, wide in ((0.0, 0.16, 3.4), (-0.34, 0.4, 2.9)):
        M.box(((a.x + b.x) / 2, (a.y + b.y) / 2, 0.62 + lift), (way.length, wide, thick), boards, turn)
    side = Vector((-way.y, way.x, 0)).normalized()
    for k in range(9):
        for s in (-1.75, 1.75):
            p = a + way * (k / 8) + side * s
            tall = 2.0 + 0.5 * ((k * 7 + int(s)) % 3) / 2
            M.turned([(0.19, 0), (0.18, tall + 1.2), (0.0, tall + 1.22)], old, 14, "pile").location = (p.x, p.y, level - 0.9)
    t = V.Parts()
    t.tube("wood", [(-15.8, 29.5, 0.2), (-15.2, 29.8, 1.6), (-14.75, 30.0, 2.9), (-14.5, 30.1, 3.9)], [0.62, 0.5, 0.33, 0.16], 6)
    t.done({"wood": Q.wood((52, 42, 36), "m_stem", "z")}, Matrix.Identity(4), {})
    # The pier at the right.
    M.box((4.05, 11.6, 0.0), (1.9, 9.0, 0.16), Q.wood((92, 66, 44), "m_pier", "x", (0.26, "y"), 0.45), math.radians(-14))
    for px, d_, top in ((506, 13.5, 312), (541, 10.6, 323), (478, 11.5, 306)):
        p = R.place(cam, px, d_, -1.5)
        M.box((p.x, p.y, 0.0), (0.22, 0.22, 2 * (EYE - (top - 277) / F * d_)), old)
    # The gun on its truck, its muzzle to the sea.
    import missions_quay as MQ
    gun = at(cam, 172, 424)
    Q.metal((126, 124, 126), 0.4, "m_gun", 0.5, 9, (84, 78, 74))
    MQ.long_gun((gun.x + 0.62, gun.y + 0.1, 0), 169, 2.2, 0.2, 0.7)
    # Casks and cases.
    cask = (128, 88, 52)
    lying(at(cam, 218, 487), 0.27, 0.86, cask, 58, 20)
    lying(at(cam, 300, 436), 0.25, 0.8, cask, 60, 70)
    lying(at(cam, 455, 446), 0.25, 0.8, cask, 62, 130)
    for px, d_, up, r, h in ((452, 7.6, 0.62, 0.3, 0.78), (478, 7.9, 0.62, 0.3, 0.76), (489, 7.2, 0.0, 0.32, 0.86)):
        p = R.place(cam, px, d_, up)
        M.cask((p.x, p.y, up), r, h, (104, 74, 50), px)
    p = R.place(cam, 462, 7.6, 0)
    M.chest_crate((p.x, p.y, 0), (0.95, 0.8, 0.6), 4, (120, 88, 58))
    wood = (168, 124, 80)
    case(cam, 546, 600, 344, 6.6, 0.6, -3, 0, wood)
    case(cam, 494, 530, 366, 6.1, 0.55, 5, 0, (150, 108, 70))
    case(cam, 514, 566, 396, 5.6, 0.5, -8, 0, (158, 114, 74))
    case(cam, 530, 612, 418, 5.1, 0.62, 5, 0, wood)
    case(cam, 442, 606, 446, 4.15, 0.62, -5, 0, wood)
    case(cam, 600, 700, 322, 4.6, 0.8, 4, 0, (138, 98, 62))
    # The three stays at the left, close to us.
    hemp = Q.simple((128, 88, 52), 0.85, 0.15, "m_hemp", 0.45, 60, 0.6)
    for (x0, y0), (x1, y1) in (((-6, 78), (150, 495)), ((-6, 222), (76, 495)), ((-6, 344), (27, 495))):
        d_ = 1.7
        up = lambda px, py: Vector(cam.location) + M.ray(cam, px / W, py / H) * d_  # noqa: E731
        laid(up(x0, y0), up(x1, y1), 0.0125 + 0.0025, hemp, 9)
    return cam


# --- 4: the garden -----------------------------------------------------------------------------------------

def trodden(cam, strokes, X, Y, soft=0.35, seed=3):
    """How much of a path lies on the ground at X, Y (0 to 1): strokes are lines of (column, row, half its width in metres)."""
    out = np.zeros_like(X, float)
    ragged = 0.16 * M.rumple(X, Y, 0.9, seed, 4)
    for line in strokes:
        pts = [(at(cam, px, py), w) for px, py, w in line]
        for (a, wa), (b, wb) in zip(pts, pts[1:]):
            dx, dy = b.x - a.x, b.y - a.y
            t = np.clip(((X - a.x) * dx + (Y - a.y) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
            d = np.hypot(X - a.x - t * dx, Y - a.y - t * dy) + ragged
            w = wa + (wb - wa) * t
            out = np.maximum(out, np.clip((w - d) / (soft * w) + 0.5, 0, 1))
    return out


def pathed(name, stones, dark, light, scale=1.0):
    """Turf with a gravel path through it, where the ground's "path" says."""
    n = S.Net(name, 0.96, 0.06)
    pos = n.where()
    path = n.node("Attribute", attribute_name="path").outputs["Fac"]
    cells = n.t.nodes.new("ShaderNodeTexVoronoi")
    n.put(cells.inputs["Vector"], pos)
    cells.inputs["Scale"].default_value = 34.0 * scale
    own = n.node("SeparateColor", cells.outputs["Color"]).outputs[0]
    s = n.mix(own, S.lin(*stones[0]), S.lin(*stones[1]))
    s = n.times(s, n.span(cells.outputs["Distance"], 0.2, 0.8, 1.12, 0.45))
    s = n.times(s, n.span(n.noise(pos, 0.8, 5, 0.65), 0.3, 0.7, 0.72, 1.22))
    g = n.mix(n.span(n.noise(pos, 0.5, 5, 0.65), 0.35, 0.65, 0.0, 1.0), S.lin(*dark), S.lin(*light))
    g = n.times(g, n.span(n.noise(pos, 24.0, 4, 0.7), 0.3, 0.7, 0.5, 1.4))
    edge = n.span(n.math("ADD", path, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(pos, 9.0, 4, 0.7), 0.5), 0.9)), 0.35, 0.65, 0.0, 1.0)
    n.bump(n.math("ADD", n.math("MULTIPLY", cells.outputs["Distance"], n.math("MULTIPLY", edge, -1.0)), n.math("MULTIPLY", n.noise(pos, 40.0, 4, 0.7), 0.5)), 1.0, 0.018 / scale)
    return n.done(n.mix(edge, g, s))


def spray(nozzle, up, wide, count, seed, floor, size=0.0045, power=1.0):
    """A fountain's water: drops thrown up from the nozzle and falling round it, each drawn out along its way."""
    rng = np.random.default_rng(seed)
    g = 9.8
    v0 = np.sqrt(2 * g * up * (1 - 0.42 * rng.random(count) ** 1.6))
    a, out = rng.uniform(0, math.tau, count), wide / (2 * np.sqrt(2 * up / g)) * np.sqrt(rng.random(count)) * rng.uniform(0.5, 1.2, count)
    life = (v0 + np.sqrt(np.maximum(0, v0 ** 2 + 2 * g * (nozzle[2] - floor)))) / g
    t = life * rng.random(count) ** power
    p = np.stack([nozzle[0] + np.cos(a) * out * t, nozzle[1] + np.sin(a) * out * t, nozzle[2] + v0 * t - g * t * t / 2], 1)
    way = np.stack([np.cos(a) * out, np.sin(a) * out, v0 - g * t], 1)
    way *= np.clip(0.011, 0.012 / (np.linalg.norm(way, axis=1) + 1e-6), 0.02)[:, None]
    side = np.array([1.0, 0, 0]) * (size * rng.uniform(0.5, 1.5, count))[:, None]
    v = np.stack([p - way, p + side, p + way, p - side], 1).reshape(-1, 3)
    f = np.arange(count * 4).reshape(-1, 4)
    m = Q._once("m_spray", lambda name: glowing(name, (226, 238, 250), 0.75, 0.8))
    return T.mesh("spray", v, f, m)


def glowing(name, colour, strength, alpha):
    n = S.Net(name, 0.2, 0.6)
    n.b.inputs["Emission Color"].default_value = (*S.lin(*colour), 1.0)
    n.b.inputs["Emission Strength"].default_value = strength * 0.6
    n.b.inputs["Alpha"].default_value = alpha
    return n.done(S.lin(*colour))


def garden():
    import missions_quay as MQ
    cam = eye(142)
    cam["horizon"] = 142.0
    day(cam, 0.1, 0.72, tone=(0.66, 0.76, 0.92), haze=(196, 208, 228), haze_height=0.10, haze_most=0.8, light=0.8, low=(172, 198, 230), high=(52, 100, 172))
    M.sun(146, 40, 4.0, (255, 238, 208), 0.8)
    walks = [[(-20, 219, 0.55), (150, 219, 0.6), (250, 216, 0.75), (330, 206, 0.8), (400, 194, 0.8), (480, 184, 0.9), (520, 176, 1.2)], [(520, 176, 1.2), (560, 174, 0.8), (660, 174, 0.7)],
             [(-30, 174, 0.7), (520, 174, 0.7)], [(290, 212, 0.9), (290, 235, 1.3), (270, 265, 1.2), (246, 300, 0.95), (252, 345, 0.7), (262, 420, 0.56), (250, 520, 0.52)], [(330, 262, 0.95), (318, 300, 0.8)]]
    flat = lambda X, Y: 0.03 * M.rumple(X, Y, 2.6, 4)  # noqa: E731
    mat = pathed("m_garden", ((126, 104, 74), (214, 188, 146)), (16, 46, 12), (54, 104, 30))
    walk = lambda X, Y: trodden(cam, walks, X, Y)  # noqa: E731
    M.terrain(-5, 5, 1.5, 9.0, 0.045, flat, mat, {"path": walk})
    M.terrain(-26, 26, 9.0, 36.0, 0.12, flat, mat, {"path": walk})
    even = lambda x, y: 0.03 * M.rumple(x, y, 2.6, 4)  # noqa: E731
    T.grass(cam, (0.355, 1.02), 330000, 0.075, 4, even, lambda x, y: walk(x, y) < 0.42, (14, 46, 10), (74, 130, 36))
    # The wall round it, its steps, the house at the right.
    d = 31.5
    stone = SH.rubble((176, 148, 108), "m_wall", 0.16)
    X = lambda px, d_=d: (px - 320) / F * d_  # noqa: E731
    up = lambda row, d_=d: EYE + (142 - row) / F * d_  # noqa: E731
    M.straight_wall((X(-40), d), (X(700), d), -0.2, [(0, up(133)), (1, up(133))], stone, 0.6)
    M.straight_wall((X(-40), d + 0.35), (X(700), d + 0.35), -0.2, [(0, up(124)), (1, up(124))], stone, 0.4)
    cope = Q.stone((150, 122, 84), (1.2, 0.3), 0.02, "m_cope")
    M.box((0, d - 0.1, up(133) + 0.04), (60, 0.95, 0.1), cope)
    M.box((0, d + 0.35, up(124) + 0.04), (60, 0.6, 0.1), cope)
    M.box((X(560), d + 3.2, up(55) / 2), (X(700) - X(424), 6.0, up(55)), stone)
    house = [(X(424), d + 0.1), (X(720), d + 0.1), (X(720), d + 7), (X(424), d + 7)]
    for a, b in zip(house, house[1:] + house[:1]):
        M.straight_wall(a, b, -0.2, [(0, up(58)), (1, up(58))], stone, 0.5)
    M.box((X(572), d + 3.4, up(55)), (X(720) - X(420), 7.6, 0.22), cope)
    M.straight_wall((X(478), d - 0.5), (X(720), d - 0.5), -0.2, [(0, up(64)), (1, up(64))], stone, 0.8)
    M.box((X(600), d - 0.5, up(63)), (X(720) - X(476), 1.1, 0.2), cope)
    steps = 9
    for foot, top, k in ((285, 222, -1), (490, 440, 1)):
        a, b = X(foot, d - 1), X(top, d - 1)
        for i in range(steps):
            x0, x1 = a + (b - a) * i / steps, a + (b - a) * (i + 1) / steps
            z = up(133) * (i + 1) / steps
            M.box(((x0 + x1) / 2, d - 0.95, z / 2), (abs(x1 - x0) + 0.03, 1.1, z), cope)
        M.box((a, d - 1.5, 0.3), (0.3, 0.3, 0.7), cope)
        M.turned([(0, 0), (0.07, 0.02), (0.05, 0.06), (0.17, 0.16), (0.2, 0.28), (0.14, 0.42), (0, 0.47)], cope, 20, "ball").location = (a, d - 1.5, 0.64)
    # Hedges before it.
    green = T.leaf((14, 34, 10), (62, 98, 30), "m_hedge")
    for px, half, row, deep, seed in ((40, 27, 156, 0.9, 1), (82, 22, 152, 0.9, 2), (200, 42, 147, 1.0, 3), (243, 24, 157, 0.8, 4), (515, 28, 152, 0.9, 5), (572, 44, 143, 1.1, 6), (630, 40, 148, 1.0, 7)):
        d_ = 28.6 + 0.35 * (seed % 3)
        T.bush((X(px, d_), d_, 0), (half / F * d_, deep, up(row, d_)), 9000, 0.12, seed, green)
    # The trees: where their feet are, how high, how wide.
    leaves = T.leaf((16, 48, 14), (78, 132, 40), "m_tree4", 0.36)
    trunk = T.bark((146, 122, 94), "m_bark4")
    for px, row, top, fork, left, right, seed, foot, much in ((86, 281, -14, 142, -18, 192, 11, 0.12, 6), (160, 200, -4, 130, 96, 244, 12, 0.2, 5), (38, 182, 36, 136, -30, 100, 13, 0.22, 4), (541, 204, 6, 126, 474, 606, 14, 0.17, 5),
                                                             (612, 236, 28, 152, 536, 690, 15, 0.16, 5), (574, 177, 84, 150, 548, 604, 16, 0.16, 3), (374, 171, 74, 118, 352, 396, 17, 0.14, 3)):
        p = at(cam, px, row)
        m = p.y / F
        high = EYE + (142 - top) * m
        wide = (right - left) / 2 * m
        T.tree((p.x, p.y, -0.03), high, EYE + (142 - fork) * m, (wide, wide * 0.9, (high - EYE - (142 - fork) * m) * 0.56), foot, seed, much * 2, 0.058 + 0.0022 * p.y, leaves, trunk, 18, 1500, lean=((left + right) / 2 * m - px * m, 0), low=-0.9,
               spread=0.05 * wide, thin=0.36)
    # The wild bush in front.
    p = at(cam, 92, 452)
    T.tree((p.x, p.y + 0.5, 0), 0.92, 0.1, (0.82, 0.62, 0.52), 0.02, 5, 9, 0.05, T.leaf((10, 26, 8), (48, 78, 24), "m_bush4", 0.25), T.bark((48, 38, 28), "m_bark_dark"), 40, 1700, 0.045, low=-1.0, spread=0.045, tip=0.0022,
           starts=[((k * 0.09 - 0.3, 0.05 * (k % 3), 0), (k * 0.19 - 0.62, 0.1 * (k % 3 - 1), 0.3)) for k in range(8)])
    # The fountain.
    p = at(cam, 334, 306)
    m = p.y / F
    grey = Q.simple((186, 176, 154), 0.85, 0.15, "m_basin", 0.4, 22, 0.8)
    M.turned([(0.0, 0.0), (0.30, 0.0), (0.31, 0.05), (0.26, 0.08), (0.16, 0.11), (0.105, 0.2), (0.1, 0.36), (0.13, 0.48), (0.24, 0.54), (0.33, 0.6), (0.35, 0.68), (0.36, 0.7), (0.46, 0.72), (0.485, 0.75), (0.485, 0.79), (0.45, 0.805), (0.43, 0.785), (0.3, 0.74), (0.0, 0.72)], grey, 64, "basin").location = p
    M.turned([(0.0, 0.72), (0.08, 0.72), (0.085, 0.8), (0.05, 0.83), (0.045, 0.88), (0.075, 0.98), (0.085, 1.07), (0.06, 1.12), (0.07, 1.15), (0.0, 1.16)], grey, 32, "nozzle").location = p
    water_ = M.turned([(0.0, 0.775), (0.44, 0.775)], Q.simple((120, 160, 190), 0.08, 0.8, "m_pool", 0.2, 20, 0.6), 48, "pool")
    water_.location = p
    nozzle = (p.x, p.y, 1.15)
    spray(nozzle, up(64, p.y) - 1.15, 0.5, 9000, 4, 0.78, 0.0022)
    spray(nozzle, up(66, p.y) - 1.15, 0.16, 2600, 5, 1.2, 0.0026)
    # The two who walk there.
    p = at(cam, 143, 226)
    MQ.figure("lady", up(136, p.y), (p.x, p.y, 0), 165, sky_gown)
    p = at(cam, 108, 220)
    MQ.figure("blueman", up(139, p.y) + 0.02, (p.x, p.y, 0), 20, MQ.in_green)
    return cam


def MQ_gown(n, c, k):
    import missions_quay as MQ
    return MQ.gown(n, c, k)


def sky_gown(n, c, k):
    """The missions' lady in the original's light blue, her hair fair."""
    r, g, b = n.node("SeparateColor", c).outputs[:3]
    light = n.math("ADD", n.math("ADD", n.math("MULTIPLY", r, 0.3), n.math("MULTIPLY", g, 0.5)), n.math("MULTIPLY", b, 0.2))
    skirt = n.span(k, 0.56, 0.6, 1.0, 0.0)
    return n.mix(skirt, MQ_gown(n, c, k), n.times(S.lin(150, 190, 226), n.math("ADD", 0.35, n.math("MULTIPLY", light, 2.6))))


# --- 6: the court of the palace ----------------------------------------------------------------------------

def sided(o, s=0.0, z=0.0):
    """The box o with "side" on its corners, for the coursed stones: along its faces, and up."""
    p = np.array([v.co[:] for v in o.data.vertices])
    a = o.data.attributes.new("side", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.stack([s + p[:, 0] - p[:, 1], z + p[:, 2], 0 * s + p[:, 2] * 0], 1).astype(np.float32).ravel())
    return o


class Front:
    """The face of a house: it stands on the ground at `foot` and runs from there along `way`, its outside to `out`; s is
    metres along it, z up, and o out of it."""

    def __init__(self, foot, way, out):
        self.foot, self.way, self.out = Vector((*foot, 0)), Vector((*way, 0)).normalized(), Vector((*out, 0)).normalized()
        self.turn = math.atan2(self.out.y, self.out.x) + math.pi / 2       # a thing whose face is to -y

    def at(self, s, o=0.0, z=0.0):
        return self.foot + self.way * s + self.out * o + Vector((0, 0, z))

    def box(self, s, z, w, h, o, deep, material):
        """A box whose middle is at s, its foot at z, its face o out of the wall."""
        return sided(M.box(self.at(s, o - deep / 2, z + h / 2), (w, deep, h), material, self.turn), s, z + h / 2)

    def put(self, thing, s, z=0.0, o=0.0):
        return M.again(thing, self.at(s, o, z), self.turn)

    def wall(self, s0, s1, z0, z1, material, o=0.0, thick=0.3):
        a, b = self.at(s0, o - thick / 2), self.at(s1, o - thick / 2)
        return M.straight_wall((a.x, a.y), (b.x, b.y), z0, [(0, z1), (1, z1)], material, thick)

    def slope(self, s0, s1, low, high, material):
        """A roof's side from (o, z) low to high."""
        p = [self.at(s, *q) for q in (low, high) for s in (s0, s1)]
        long = math.hypot(high[0] - low[0], high[1] - low[1])
        return M.put(p, [(0, 1, 3, 2)], material, "slope", points={"side": [(s0, 0, 0), (s1, 0, 0), (s0, long, 0), (s1, long, 0)]})


def panes(w, h, cols, rows, frame, glass, bar=0.022, rim=0.055, deep=0.05, back=0.03):
    """A window whose face is the plane y 0, its foot's middle at the origin: a rim, bars, and the glass behind them."""
    parts = [M.box((0, back, h / 2), (w - rim, 0.012, h - rim), glass)]
    for s in (-1, 1):
        parts.append(M.box((s * (w - rim) / 2, 0, h / 2), (rim, deep, h), frame))
    for z in (rim / 2, h - rim / 2):
        parts.append(M.box((0, 0, z), (w - 2 * rim, deep, rim), frame))
    iw, ih = w - 2 * rim, h - 2 * rim
    for k in range(1, cols):
        parts.append(M.box((-iw / 2 + iw * k / cols, 0.004, h / 2), (bar, deep * 0.6, ih), frame))
    for k in range(1, rows):
        parts.append(M.box((0, 0.004, rim + ih * k / rows), (iw, deep * 0.6, bar), frame))
    return M.joined(parts, "panes")


def hidden(o):
    """What only its copies show."""
    o.location = (0, -400, 0)
    return o


def pane(name, tone=(62, 82, 104), rough=0.06):
    """Window glass: dark, the sky in it."""
    def make(name):
        n = S.Net(name, rough, 1.0)
        pos = n.where()
        n.bump(n.noise(pos, 2.2, 2, 0.5), 0.12, 0.05)
        return n.done(n.times(S.lin(*tone), n.span(n.noise(pos, 0.7, 4, 0.6), 0.3, 0.7, 0.55, 1.5)))
    return Q._once(name, make)


def wheel(r, spokes, wide, wood, iron):
    """A carriage wheel in the plane of x and z, its hub at the origin."""
    parts = [M.turned([(r - 0.05, -wide / 2), (r - 0.012, -wide / 2), (r - 0.012, wide / 2), (r - 0.05, wide / 2), (r - 0.05, -wide / 2)], wood, 48, "felloe", False),
             M.turned([(r - 0.012, -wide / 2 - 0.004), (r, -wide / 2 - 0.004), (r, wide / 2 + 0.004), (r - 0.012, wide / 2 + 0.004)], iron, 48, "tyre", False),
             M.turned([(0.0, 0.1), (0.03, 0.1), (0.035, 0.06), (0.055, 0.045), (0.06, 0.0), (0.05, -0.05), (0.035, -0.07), (0.0, -0.075)], wood, 18, "hub")]
    t = V.Parts()
    for k in range(spokes):
        a = math.tau * k / spokes
        t.tube("wood", [(0.045 * math.cos(a), 0.045 * math.sin(a), 0), (0.5 * r * math.cos(a), 0.5 * r * math.sin(a), 0), ((r - 0.04) * math.cos(a), (r - 0.04) * math.sin(a), 0)], [0.014, 0.011, 0.012], 7)
    parts += t.done({"wood": wood}, Matrix.Identity(4), {})
    o = M.joined(parts, "wheel")
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return o


def brocade(name, gold, ground, scale=16.0):
    """Gilt scrollwork on a ground, as if stamped."""
    def make(name):
        n = S.Net(name, 0.35, 0.8)
        pos = n.node("TexCoord").outputs["Object"]
        bent = n.node("VectorMath", pos, n.times(n.node("CombineXYZ", n.noise(pos, scale * 0.6, 2), n.noise(pos, scale * 0.7, 2), n.noise(pos, scale * 0.8, 2)).outputs[0], 0.12), operation="ADD").outputs[0]
        v = n.noise(bent, scale, 2, 0.4)
        line = n.math("ABSOLUTE", n.math("SUBTRACT", v, 0.5))
        curl_ = n.span(line, 0.02, 0.05, 1.0, 0.0)
        n.put(n.b.inputs["Metallic"], n.span(curl_, 0, 1, 0.25, 0.8))
        n.bump(curl_, 0.7, 0.008)
        return n.done(n.mix(curl_, S.lin(*ground), S.lin(*gold)))
    return Q._once(name, make)


def coach(at_, yaw, hood=True):
    """An open coach: the hind axle's middle on the ground at at_, its way along yaw; gilt panels, red seats and doors, a
    folded black hood, high wheels. Without its hood it is the end film's: brown boards within, a high one before, the door on our
    right let down."""
    wood, iron = Q.wood((150, 112, 66), "m_coachwood", "x", None, 0.4), Q.metal((86, 78, 70), 0.45, "m_coachiron")
    gilt, dark = Q.metal((214, 172, 64), 0.32, "m_coachgilt", 0.2), Q.simple((44, 28, 22), 0.45, 0.4, "m_coachdark", 0.3)
    gold = brocade("m_brocade", (232, 196, 80), (120, 84, 18))
    red = Q.simple((168, 22, 20), 0.55, 0.3, "m_coachred", 0.25, 5)
    if not hood:
        gold, dark = brocade("m_brocade2", (222, 178, 52), (172, 128, 26)), Q.wood((150, 78, 34), "m_coachboards", "x", (0.12, "y"), 0.5)
    blue = Q.simple((36, 44, 62), 0.5, 0.4, "m_coachblue", 0.3)
    leather = Q.simple((22, 20, 20), 0.5, 0.4, "m_coachhood", 0.3, 9, 0.5)
    parts = []
    hind, fore, base, half = 0.4, 0.35, 1.9, 0.6
    big, small = wheel(hind, 12, 0.045, wood, iron), wheel(fore, 12, 0.045, wood, iron)
    for x, r, one in ((0.0, hind, big), (base, fore, small)):
        for s in (-1, 1):
            parts.append(M.again(one, (x, s * half, r), 0 if s < 0 else math.pi))
            parts[-1].data = one.data.copy()
        parts.append(M.box((x, 0, r), (0.06, 2 * half - 0.1, 0.06), wood))
    for o in (big, small):
        bpy.data.objects.remove(o)
    parts.append(M.box((base / 2, 0, 0.36), (base, 0.07, 0.07), wood))
    # The body: its side's outline from the rear round, cut into the hind panel, the door and the fore panel.
    side = 0.44
    foot = [(0.2, 0.8), (0.26, 0.62), (0.38, 0.5), (0.56, 0.42), (0.7, 0.4), (1.12, 0.4), (1.26, 0.42), (1.44, 0.52), (1.56, 0.66), (1.62, 0.82)]
    rim = [(0.08, 1.02), (0.2, 0.99), (0.36, 0.95), (0.54, 0.89), (0.7, 0.85), (1.12, 0.85), (1.26, 0.88), (1.44, 0.94), (1.58, 1.0), (1.72, 1.03)]
    out = lambda k: side + 0.035 * math.sin(math.pi * k / 9)  # noqa: E731
    for s in (-1, 1):
        for k in range(9):
            v = [(foot[k][0], s * (out(k) - 0.05), foot[k][1]), (foot[k + 1][0], s * (out(k + 1) - 0.05), foot[k + 1][1]), (rim[k + 1][0], s * out(k + 1), rim[k + 1][1]), (rim[k][0], s * out(k), rim[k][1])]
            if k == 4 and not hood and s < 0:
                y0, y1 = s * (out(k) + 0.01), s * (out(k) + 0.44)
                for a, b, c, d, q in ((y0, 0.84, y1, 0.70, red), (y1, 0.70, y1 + 0.02 * s, 0.44, blue)):
                    parts.append(M.soft(M.put([(x, y, z + w) for w in (0, -0.035) for x, y, z in ((v[0][0], a, b), (v[1][0], a, b), (v[1][0], c, d), (v[0][0], c, d))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], q, "step"), 0.01))
            elif k == 4:
                m = lambda a, b, q: tuple(a[i] + (b[i] - a[i]) * q for i in range(3))  # noqa: E731
                lo, hi = (m(v[0], v[3], 0.42), m(v[1], v[2], 0.42)), None
                parts.append(M.put([v[0], v[1], lo[1], lo[0]], [(0, 1, 2, 3)], blue, "panel"))
                parts.append(M.put([lo[0], lo[1], v[2], v[3]], [(0, 1, 2, 3)], red, "door"))
            else:
                parts.append(M.put(v, [(0, 1, 2, 3)], gold, "panel"))
        t = V.Parts()
        t.tube("g", [(x, s * out(k), z) for k, (x, z) in enumerate(rim)], 0.017, 8)
        t.tube("g", [(x, s * (out(k) - 0.05), z) for k, (x, z) in enumerate(foot)], 0.015, 8)
        for k in (4, 5):
            t.tube("g", [(foot[k][0], s * (out(k) - 0.045), foot[k][1]), (rim[k][0], s * (out(k) + 0.004), rim[k][1])], 0.011, 6)
        # The springs that carry it.
        for x0, way, r in ((0.0, 1, hind), (base, -1, fore)):
            t.tube("g", [(x0, s * 0.4, r + 0.03), (x0 - way * 0.16, s * 0.4, r + 0.16), (x0 - way * 0.2, s * 0.4, r + 0.36), (x0 - way * 0.1, s * 0.4, r + 0.52), (x0 + way * 0.06, s * 0.41, r + 0.55)], 0.018, 8)
        parts += t.done({"g": gilt}, Matrix.Identity(4), {})
    skin = [(x, z) for x, z in [rim[0]] + foot + [rim[-1]]]
    parts.append(M.put([(x, s * 0.41, z) for x, z in skin for s in (-1, 1)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(skin) - 1)], dark, "skin", True))
    for x, z, l, h in ((0.42, 0.62, 0.34, 0.16), (1.38, 0.62, 0.3, 0.16)):
        parts.append(M.soft(M.box((x, 0, z + h / 2), (l, 0.8, h), red), 0.04))
    t = V.Parts()
    for k in range(6 if hood else 0):       # the hood folded down behind
        t.tube("l", [(0.03 - 0.035 * k, -0.47, 1.05 + 0.012 * k), (-0.02 - 0.045 * k, -0.4, 1.1 + 0.018 * k), (-0.04 - 0.045 * k, 0, 1.12 + 0.02 * k), (-0.02 - 0.045 * k, 0.4, 1.1 + 0.018 * k), (0.03 - 0.035 * k, 0.47, 1.05 + 0.012 * k)], 0.045, 8)
    parts += t.done({"l": leather}, Matrix.Identity(4), {})
    if hood:
        dash = [(1.72, 0.78), (1.9, 0.72), (2.08, 0.78), (2.2, 0.94), (2.26, 1.12)]
        parts.append(M.put([(x, s * 0.4, z) for x, z in dash for s in (-1, 1)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(4)], dark, "dash", True))
        parts.append(M.box((1.86, 0, 1.0), (0.26, 0.74, 0.12), dark))
    else:
        parts.append(M.soft(M.put([(x + d, s * w, z) for d in (0, 0.05) for x, w, z in ((1.6, 0.42, 0.78), (1.86, 0.47, 1.32)) for s in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6), (0, 4, 5, 1)], dark, "board"), 0.012))
    t = V.Parts()
    t.tube("w", [(base, 0, 0.4), (2.6, 0, 0.5), (4.1, 0, 0.66)], [0.035, 0.03, 0.022], 8)
    t.tube("w", [(2.5, -0.5, 0.47), (2.5, 0.5, 0.47)], 0.022, 8)
    parts += t.done({"w": wood}, Matrix.Identity(4), {})
    o = M.joined(parts, "coach")
    o.matrix_world = Matrix.Translation(at_) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((1.0, 1.0, 0.94, 1.0))
    return o


def bell_tower(at_, high, r, stone, green):
    """One of the palace's little towers: a drum with columns round it, a pale dome, a lantern with its own."""
    parts = [M.turned([(r, 0), (r, high * 0.42), (r * 1.16, high * 0.425), (r * 1.16, high * 0.45), (r * 0.8, high * 0.455), (r * 0.8, high * 0.66)], stone, 32, "drum", False),
             M.turned([(r * 0.8, high * 0.64), (r * 1.1, high * 0.645), (r * 1.14, high * 0.665), (r * 1.0, high * 0.67), (r * 0.94, high * 0.71), (r * 0.7, high * 0.76), (r * 0.34, high * 0.79), (r * 0.3, high * 0.8)], green, 32, "dome"),
             M.turned([(r * 0.24, high * 0.79), (r * 0.24, high * 0.92), (r * 0.4, high * 0.922), (r * 0.36, high * 0.94), (r * 0.12, high * 0.965), (r * 0.05, high * 1.0), (0.0, high * 1.03)], stone, 20, "lantern")]
    post = lambda x, y, z, h, q: M.turned([(q * 1.3, 0), (q * 1.3, h * 0.06), (q, h * 0.08), (q * 0.9, h * 0.92), (q * 1.3, h * 0.95), (q * 1.3, h)], stone, 10, "post")  # noqa: E731
    for k in range(8):
        a = math.tau * k / 8 + 0.2
        for ring, z, h, q in ((r * 1.05, high * 0.45, high * 0.195, r * 0.1), (r * 0.36, high * 0.8, high * 0.12, r * 0.05)):
            o = post(0, 0, 0, h, q)
            o.location = (math.cos(a) * ring, math.sin(a) * ring, z)
            parts.append(o)
    o = M.joined(parts, "bell_tower")
    o.location = at_
    return o


def dome(at_, r, lead, rib, stone, seg=16, high=1.0):
    """A great dome of lead with its ribs, and the stone lantern on it."""
    n = 28
    arc = [(r * math.cos(math.pi / 2 * k / n), r * high * math.sin(math.pi / 2 * k / n)) for k in range(n)]
    o = M.turned([(r, -r * 0.5)] + arc + [(0.08 * r, r * high)], lead, 96, "dome")
    o.location = at_
    t = V.Parts()
    for k in range(seg):
        a = math.tau * k / seg
        t.tube("rib", [(q * math.cos(a) * 1.004, q * math.sin(a) * 1.004, z) for q, z in arc], 0.02 * r, 6)
    for k in (9, 18):
        q, z = arc[k]
        t.tube("rib", [(q * math.cos(math.tau * i / 64) * 1.004, q * math.sin(math.tau * i / 64) * 1.004, z) for i in range(65)], 0.012 * r, 6)
    t.done({"rib": rib}, Matrix.Translation(at_), {})
    top = r * high
    parts = [M.turned([(0.17 * r, top - 0.03 * r), (0.17 * r, top + 0.03 * r), (0.0, top + 0.03 * r)], stone, 32, "ring", False), M.turned([(0.2 * r, top + 0.42 * r), (0.2 * r, top + 0.47 * r), (0.15 * r, top + 0.56 * r), (0, top + 0.62 * r)], stone, 32, "cap")]
    for k in range(8):
        a = math.tau * k / 8 + 0.3
        c = M.turned([(0.02 * r, top), (0.018 * r, top + 0.43 * r)], stone, 10, "post")
        c.location = (0.14 * r * math.cos(a), 0.14 * r * math.sin(a), 0)
        parts.append(c)
    M.joined(parts, "lantern").location = at_


def court():
    cam = eye(236)
    cam["horizon"] = 236.0
    O.drawn(cam, light=0.8, much=0.8, lean=0.2, low=(150, 176, 214), high=(52, 90, 170))
    M.sun(128, 36, 4.2, (255, 232, 196), 0.8)
    X = lambda px, d_: (px - 320) / F * d_  # noqa: E731
    up = lambda row, d_: EYE + (236 - row) / F * d_  # noqa: E731
    greens = [[(-30, 324, 0.2), (150, 298, 0.2), (305, 279, 0.16)], [(-30, 347, 0.45), (28, 340, 0.2)], [(560, 300, 0.4), (680, 303, 0.5)], [(640, 385, 0.62), (690, 480, 0.9)], [(290, 290, 0.35), (420, 286, 0.35)]]
    bare = lambda x, y: 1.0 - trodden(cam, greens, x, y, 0.3, 6)  # noqa: E731
    flat = lambda x, y: 0.014 * M.rumple(x, y, 1.1, 4)  # noqa: E731
    mat = pathed("m_court", ((44, 32, 22), (176, 142, 98)), (18, 46, 12), (58, 100, 30), 0.62)
    M.terrain(-4, 4.4, 2.0, 7.0, 0.035, flat, mat, {"path": bare})
    M.terrain(-13, 13, 7.0, 27.0, 0.1, flat, mat, {"path": bare})
    T.grass(cam, (0.56, 1.02), 260000, 0.05, 6, flat, lambda x, y: bare(x, y) < 0.5, (16, 48, 10), (80, 136, 38))
    a = math.radians(27.8)
    way, across = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a)))
    corner = Vector((-0.55, 22.9))
    rough = Q.simple((150, 134, 98), 0.95, 0.08, "m_roughcast", 0.4, 26, 0.9)
    grey, black = Q.simple((128, 140, 122), 0.9, 0.1, "m_pilaster", 0.25, 6, 0.3), Q.simple((38, 38, 36), 0.7, 0.2, "m_panel", 0.3)
    slate = Q.stone((58, 64, 66), (0.2, 0.09), 0.008, "m_slate6", 0.2)
    tan, glass = Q.wood((206, 166, 104), "m_sash", "z", None, 0.2), pane("m_pane6", (92, 118, 146))
    lead = Q.simple((62, 62, 58), 0.6, 0.35, "m_lead", 0.45, 1.6, 0.4)
    win = hidden(panes(0.6, 1.14, 3, 6, tan, glass, 0.018, 0.05, 0.07))
    # A dormer: its cheeks, its window, its curved hood.
    bits = [M.box((0, 0.46, 0.44), (0.54, 0.86, 0.9), tan), panes(0.56, 0.94, 3, 5, tan, glass, 0.018, 0.06, 0.05)]
    bits[-1].location.y = 0.0
    hood = [(0.36 * math.cos(q), 0.93 + 0.15 * math.sin(q)) for q in np.linspace(0, math.pi, 13)]
    hood = [(-0.36, 0.89), (0.36, 0.89)] + hood
    bits.append(M.put([(x, y, z) for y in (-0.08, 0.95) for x, z in hood], [tuple(range(15)), tuple(range(29, 14, -1))] + [(k, (k + 1) % 15, 15 + (k + 1) % 15, 15 + k) for k in range(15)], tan, "hood"))
    dormer = hidden(M.joined(bits, "dormer"))
    # A lamp on the eaves: a white foot, a dark spindle.
    lamp = hidden(M.joined([M.box((0, 0, 0.06), (0.12, 0.12, 0.12), Q.simple((214, 214, 208), 0.6, 0.3, "m_lampfoot")),
                            M.turned([(0.03, 0.1), (0.07, 0.18), (0.035, 0.24), (0.06, 0.32), (0.02, 0.4), (0.03, 0.46), (0.008, 0.52), (0.0, 0.68)], black, 12, "spindle")], "lamp"))
    eaves, ridge = 4.24, 5.5
    for front, long in ((Front(corner, -way, across), 17.0), (Front(corner, across, -way), 15.0)):
        front.wall(0, long, -0.2, eaves, rough)
        front.box(long / 2, eaves, long + 0.3, 0.1, 0.16, 0.5, black)
        front.slope(-0.0, long, (0.1, eaves + 0.08), (-0.62, ridge), slate)
        front.slope(-0.6, long, (-0.62, ridge), (-6.0, ridge + 0.5), slate)
        for k in range(int(long / 1.6) + 1):
            s = 0.12 + 1.6 * k
            front.box(s, 0, 0.34, eaves, 0.07, 0.1, grey)
            front.put(dormer, s + 0.12, eaves + 0.08, 0.02)
            front.put(lamp, s + 0.92, eaves + 0.08, 0.08)
            for z in (0.72, 2.52):
                front.put(win, s + 0.8, z, 0.03)
            front.box(s + 0.8, 3.74, 1.2, 0.42, 0.012, 0.05, black)
            front.box(s + 0.8, 2.08, 1.2, 0.3, 0.012, 0.05, black)
    # The domes and the towers behind.
    white, green = Q.simple((196, 192, 180), 0.8, 0.2, "m_towerstone", 0.3, 5, 0.3), Q.simple((134, 146, 116), 0.7, 0.3, "m_copper", 0.35, 3)
    rib = Q.simple((40, 34, 30), 0.6, 0.3, "m_rib", 0.2)
    d = 44.0
    dome((X(241, d), d, up(136, d)), 103 / F * d, lead, rib, white, 14)
    d = 34.0
    dome((X(668, d), d, up(116, d)), 112 / F * d, lead, rib, white, 14)
    for px, top, foot, half, d in ((118, -30, 86, 19, 36.0), (313, 19, 88, 11, 58.0)):
        high = (foot + 60 - top) / F * d
        bell_tower((X(px, d), d, up(foot + 60, d)), high / 1.03, half / F * d * 0.86, white, green)
    # The trees in their stone rings.
    leaves, trunk = T.leaf((30, 76, 14), (112, 168, 44), "m_tree6", 0.4), T.bark((150, 94, 58), "m_bark6")
    ring = Q.simple((112, 110, 106), 0.9, 0.12, "m_ring", 0.35, 14, 0.8)
    for px, row, top, fork, left, right, seed, foot, much in ((63, 334, 134, 236, -8, 148, 21, 0.1, 7), (248, 303, 160, 236, 188, 308, 22, 0.11, 7), (389, 296, 192, 242, 344, 432, 23, 0.1, 6), (561, 425, 32, 252, 436, 690, 24, 0.105, 8), (629, 296, 206, 246, 592, 668, 25, 0.09, 6)):
        p = at(cam, px, row)
        m = p.y / F
        high, wide, split = up(top, p.y), (right - left) / 2 * m, up(fork, p.y)
        T.tree((p.x, p.y, 0), high, split, (wide, wide * 0.9, (high - split) * 0.55), foot, seed, much, 0.045 + 0.003 * p.y, leaves, trunk, 20, 1500, lean=((left + right) / 2 * m - px * m, 0), low=-0.9, spread=0.05 * wide, thin=0.36)
        M.turned([(0.22, 0.0), (0.33, 0.0), (0.34, 0.2), (0.31, 0.23), (0.25, 0.23), (0.22, 0.17), (0.0, 0.16)], ring, 40, "ring").location = p
    # The coach and its two horses.
    near, far = at(cam, 127, 414), at(cam, 292, 380)
    yaw = math.atan2(far.y - near.y, far.x - near.x)
    side = Vector((-math.sin(yaw), math.cos(yaw), 0))
    coach(near + side * 0.6, yaw)
    along = Vector((math.cos(yaw), math.sin(yaw), 0))
    for s, k in ((-0.34, 3.25), (0.38, 3.15)):
        p = near + side * (0.6 + s) + along * k
        horse((p.x, p.y, 0), 1.62, math.degrees(yaw) + 180, (1.0, 0.8, 0.66) if s < 0 else (1.35, 0.86, 0.62))
    return cam


def horse(at_, tall, yaw, tone):
    """The town views' horse, brown, standing `tall` high and looking along yaw."""
    objs = M.model("tools/comfyui/town/tripo/horse.glb", tall, at_, yaw)
    for o in objs:
        for slot in o.material_slots:
            m = slot.material.copy()
            slot.material = m
            b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
            for key in ("Metallic", "Roughness"):
                for link in list(b.inputs[key].links):
                    m.node_tree.links.remove(link)
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.0, 0.6
            if b.inputs["Base Color"].links:
                n = S.Net.__new__(S.Net)
                n.m, n.t, n.b = m, m.node_tree, b
                n.t.links.new(n.node("VectorMath", b.inputs["Base Color"].links[0].from_socket, tone, operation="MULTIPLY").outputs[0], b.inputs["Base Color"])
    return objs


# --- 5: the harbor -----------------------------------------------------------------------------------------

def harbor():
    import missions_quay as MQ
    cam = eye(270)
    cam["horizon"] = 270.0
    day(cam, 0.13, 0.6, tone=(0.62, 0.74, 0.92), haze=(176, 192, 216), haze_height=0.07, haze_most=0.8, light=0.85, low=(172, 198, 230), high=(52, 100, 172))
    M.sun(214, 40, 4.0, (255, 238, 210), 0.9)
    level = -1.2
    X = lambda px, d_: (px - 320) / F * d_  # noqa: E731
    up = lambda row, d_: EYE + (270 - row) / F * d_  # noqa: E731
    off = lambda row: (EYE - level) * F / (row - 270)  # noqa: E731
    wakes = []
    # The galleon going out, her two lateen sails furled, and the two ships lying further off in the haze.
    d = off(297)
    ship = Vector((X(324, d), d, level))
    V.plain("m_flag", (232, 228, 220), 0.1)
    V.ship("galleon", ship, 46, -34, sails=(238, 226, 202), worn=0.8, light=0.42, scale=238 / F * d / 10.9, seed=5, sat=0.75, val=0.95, tint=(1.1, 0.92, 0.72), rig=outward, flag=[])
    wakes.append(O.wake(ship, 46, 34, 9, 0.6, 0.5))
    for kind, px, row, top, yaw, tall, seed in (("frigate", 98, 283, 166, 14, 9.9, 6), ("brig", 194, 279, 182, -52, 9.6, 7)):
        d = off(row)
        ship = Vector((X(px, d), d, level))
        V.ship(kind, ship, yaw, -52 if seed == 6 else -8, rig=broad_brig if seed == 7 else None, sails=(238, 226, 204) if seed == 6 else (246, 244, 238), worn=0.7, light=0.45, scale=(row - top) / F * d / tall, seed=seed, flag=[((0.2 if seed == 6 else 1.6, 0, tall + 0.1), 1.3)])
    water(cam, level, wakes, deep=(3, 18, 46), body=(14, 62, 110), haze=(150, 170, 200), haze_from=95.0, haze_reach=300.0, haze_most=0.92, ripple=1.8, crest=(104, 160, 204), rough=0.2, foot=60.0, swell=0.55)
    # Air over the water: the far ships pale in it.
    for d, much in ((80.0, 0.42), (118.0, 0.4)):
        air = S.Net("m_air_%d" % d, 1.0, 0.0)
        air.put(air.b.inputs["Emission Color"], S.lin(178, 196, 222))
        air.b.inputs["Emission Strength"].default_value = 1.0
        air.put(air.b.inputs["Alpha"], air.math("MULTIPLY", air.span(air.node("SeparateXYZ", air.where()).outputs[2], level, level + 0.36 * d, much, 0.0), air.span(air.node("SeparateXYZ", air.where()).outputs[2], level, level + 0.03 * d, 0.0, 1.0)))
        air = air.done((0.0, 0.0, 0.0))
        M.put([(X(-60, d), d, level + 0.02), (X(700, d), d, level + 0.02), (X(700, d), d, 90), (X(-60, d), d, 90)], [(0, 1, 2, 3)], air, "air")
    land = Q.simple((138, 144, 140), 1.0, 0.0, "m_far_land", 0.3, 0.02)
    d = 900.0
    for px, half, top in ((510, 26, 262), (560, 40, 266), (622, 46, 256), (690, 60, 252)):
        w = half / F * d
        M.put([(X(px, d) + w * k / 12, d, max(level, up(270 - (270 - top) * (1 - (k / 12) ** 2) * (0.86 + 0.14 * math.sin(k * 2.1 + px)), d))) for k in range(-12, 13)] + [(X(px, d) - w * k / 12, d, level) for k in range(-12, 13)], [tuple(range(50))], land, "hill")
    # The umbrella pine behind the man's hat.
    d = 24.0
    high = up(205, d) - level
    T.tree((X(424, d), d, level), high, high * 0.74, (72 / F * d, 1.8, 0.75), 0.17, 9, 26, 0.16, T.leaf((8, 30, 22), (40, 78, 52), "m_pine", 0.15), T.bark((70, 54, 42), "m_barkpine"), 16, 900, spread=0.12, thin=0.3, low=-0.7)
    # The jetty on its piles, casks and cases on it.
    old, boards = Q.wood((72, 54, 40), "m_pile", "z", vary=0.5), Q.wood((86, 64, 46), "m_jetty5", "y", (0.26, "x"), 0.45)
    a, b = Vector((X(281, 18.6), 18.6, -0.2)), Vector((X(372, 11.6), 11.6, -0.2))
    way = b - a
    side = Vector((-way.y, way.x, 0)).normalized()
    turn = math.atan2(way.y, way.x)
    mid = (a + b) / 2 + side * 0.95
    M.box((mid.x, mid.y, -0.26), (way.length + 0.3, 2.0, 0.12), boards, turn)
    M.box((mid.x, mid.y, -0.42), (way.length + 0.1, 1.8, 0.2), old, turn)
    for k in range(5):
        for s in (0.0, 1.9):
            p = a + way * (k / 4) + side * s
            M.turned([(0.115, 0), (0.11, 1.75 + 0.1 * (k % 2)), (0.0, 1.77 + 0.1 * (k % 2))], old, 14, "pile").location = (p.x, p.y, level - 0.4)
    wood = (150, 108, 70)
    for k, (t, s, kind) in enumerate(((0.12, 1.4, 0), (0.24, 0.9, 1), (0.36, 1.5, 0), (0.44, 0.75, 1), (0.56, 1.35, 1), (0.66, 0.8, 0), (0.8, 1.3, 1))):
        p = a + way * t + side * s
        if kind:
            crate((p.x, p.y, -0.2), (0.62, 0.5, 0.42), 20 * k, wood)
        else:
            M.cask((p.x, p.y, -0.2), 0.24, 0.62, (104, 74, 50), k)
    # The quay: its edge runs with the rail, off to the right.
    edge = lambda x: 5.62 + 0.44 * x  # noqa: E731
    paved = cobble("m_quay5", ((104, 96, 84), (160, 148, 130), (206, 194, 174)), 1.0)
    M.terrain(-4.5, 9.0, 0.8, 9.2, 0.05, lambda x, y: np.where(y < edge(x) + 0.05, 0.012 * M.rumple(x, y, 0.7, 4), -0.9), paved)
    M.straight_wall((-4.5, edge(-4.5) + 0.1), (9.0, edge(9.0) + 0.1), level - 0.5, [(0, 0.03), (1, 0.03)], Q.stone((150, 140, 122), (0.9, 0.4), 0.02, "m_edge"), 0.3)
    pale = Q.wood((166, 124, 82), "m_rail2", "z", vary=0.35)
    M.balustrade((-3.4, edge(-3.4) - 0.2, 0.05), (1.4, edge(1.4) - 0.2, 0.05), 0.28, 26, pale)
    p = R.place(cam, 586, 7.4)
    M.box((p.x, p.y, 0.05), (0.95, 0.9, 0.1), boards)
    p = R.place(cam, 622, 7.0)
    M.box((p.x, p.y, 0.16), (0.14, 0.14, 0.5), old)
    red_stern(X, up)
    # Cases and casks at our feet.
    fair = (170, 124, 78)
    case(cam, -12, 47, 430, 3.7, 0.5, -10, 0, fair)
    case(cam, 60, 103, 456, 3.45, 0.42, 6, 0, (150, 108, 68))
    case(cam, 34, 78, 468, 3.2, 0.4, -4, 0, fair)
    case(cam, 220, 268, 445, 3.6, 0.46, -14, 0, fair)
    case(cam, 275, 320, 452, 3.55, 0.42, 8, 0, (150, 106, 66))
    case(cam, 318, 350, 474, 3.3, 0.36, -6, 0, fair)
    cask = (118, 78, 44)
    for px, d_, turn, roll in ((140, 3.95, 24, 20), (172, 4.5, 26, 80), (204, 4.55, 30, 140)):
        p = R.place(cam, px, d_)
        lying(p, 0.265, 0.72, cask, turn, roll)
    hemp = Q.simple((92, 62, 38), 0.85, 0.15, "m_hemp5", 0.4, 60, 0.6)
    for (x0, y0), (x1, y1) in (((66, -10), (-8, 138)), ((96, -10), (-8, 202)), ((137, -10), (-8, 270))):
        d_ = 1.9
        eye_ = lambda px, py: Vector(cam.location) + M.ray(cam, px / W, py / H) * d_  # noqa: E731
        laid(eye_(x0, y0), eye_(x1, y1), 0.0085, hemp, 14)
    return cam


def outward(r, brace):
    """The missions' great ship with her two square-rigged masts under all their canvas."""
    for foot, truck, thick, top, tiers in (((1.75, 0, 1.0), (1.45, 0, 9.0), 0.14, 5.1, ((4.9, 2.7, 1.9, 2.95), (7.95, 1.9))),
                                           ((-0.7, 0, 1.0), (-1.05, 0, 11.0), 0.16, 5.6, ((5.4, 3.0, 2.0, 3.35), (8.0, 2.2), (9.9, 1.5)))):
        r.square_mast(foot, truck, (top, top + 3.3), tiers, brace, 1.25, 1.8, thick, 0.27, basket=True)
    for foot, truck, thick, top, fore, peak in (((-2.35, 0, 1.6), (-2.7, 0, 8.3), 0.12, 6.0, (-0.1, 0.32, 6.9), (-4.6, 0.32, 3.4)),
                                                ((-3.95, 0, 2.6), (-4.25, 0, 8.75), 0.11, 6.7, (-2.1, 0.32, 6.6), (-6.1, 0.32, 3.7))):
        at_ = r.mast(foot, truck, thick)
        r.top(at_(top), 0.32, True)
        r.tube("spar", [fore, Vector(fore).lerp(Vector(peak), 0.45), peak], [0.025, 0.05, 0.03], 8)
        r.furled(fore, peak, 0.1, 19)
        for s in (1, -1):
            r.shrouds([(foot[0] + 0.1 - 0.2 * k, s * 0.72, 2.75 if foot[0] > -3 else 3.35) for k in range(4)], at_(top - 0.1), 14, 0.009)
        r.rope(peak, at_(truck[2] - 0.2), 0.011)
    r.tube("spar", [(-4.6, 0.0, 2.85), (-6.45, 0.0, 3.55)], [0.06, 0.03], 8)
    r.tube("spar", [(4.4, 0, 2.2), (6.4, 0, 3.1)], [0.1, 0.04], 8)
    for a, c in (((1.5, 0, 7.9), (6.2, 0, 3.0)), ((1.6, 0, 5.1), (5.2, 0, 2.5)), ((-1.0, 0, 8.7), (1.6, 0, 5.4)), ((-2.6, 0, 6.2), (-0.8, 0, 2.6)), ((-4.2, 0, 6.9), (-2.4, 0, 3.6))):
        r.rope(a, c, 0.014)


def red_stern(X, up):
    """The quarter of the red ship at the right: a dark hull with red scrolls, gilt window posts, a rail along her deck."""
    d = 15.2
    red, dark = Q.wood((150, 24, 18), "m_redwood", "x", None, 0.35), Q.wood((30, 30, 44), "m_bluewood", "x", (0.22, "z"), 0.35)
    gilt, glass = Q.metal((214, 178, 92), 0.35, "m_sterngilt", 0.2), pane("m_sternglass", (24, 30, 44))
    x0, x1 = X(516, d), X(720, d)
    front = Front((x0, d), (1, -0.05), (-0.05, -1))
    s = lambda px: X(px, d) - x0  # noqa: E731
    z = lambda row: up(row, d)  # noqa: E731
    long = x1 - x0
    front.box(long / 2, z(284), long, z(276) - z(284), 0.1, 3.0, red)
    front.box(long / 2, z(280.5), long + 0.06, z(279) - z(280.5), 0.13, 3.0, gilt)
    a, b = front.at(0.06, 0.0, z(276)), front.at(long, 0.0, z(276))
    M.balustrade(a, b, z(252) - z(276), 30, Q.wood((206, 160, 106), "m_sternrail", "z", vary=0.3))
    h0 = s(551)
    # The hull under it, falling in towards the water.
    rows = [(284, 0.0, 551), (300, 0.0, 552), (326, 0.02, 553), (345, -0.08, 558), (362, -0.25, 564), (384, -0.5, 572), (400, -0.7, 578)]
    verts, faces = [], []
    for row, o, px in rows:
        verts += [front.at(s(px), o, z(row)), front.at(long, o, z(row)), front.at(s(px) + 0.3, o - 3.0, z(row))]
    for k in range(len(rows) - 1):
        q = 3 * k
        faces += [(q, q + 1, q + 4, q + 3), (q, q + 3, q + 5, q + 2)]
    M.put(verts, faces, dark, "hull")
    for row, h, m, o in ((286, 0.1, red, 0.05), (297, 0.05, gilt, 0.05), (324, 0.05, gilt, 0.07), (330, 0.12, red, 0.09)):
        front.box((h0 + long) / 2, z(row), long - h0 + 0.08, h, o, 0.12, m)
    for px in (572, 611, 652):
        front.box(s(px), z(322), 0.44, z(300) - z(322), 0.02, 0.05, glass)
        for q in (-0.27, 0.27):
            c = M.turned([(0.05, 0), (0.05, 0.04), (0.028, 0.07), (0.036, 0.25), (0.026, 0.46), (0.05, 0.49), (0.05, 0.54)], gilt, 16, "post")
            c.location = front.at(s(px) + q, 0.06, z(322))
        for q in (-0.09, 0.09):
            front.box(s(px) + q, z(322), 0.018, z(300) - z(322), 0.035, 0.02, gilt)
    t = V.Parts()
    for px in (560, 592, 624, 656, 690):
        # A scroll that carries the gallery.
        c = [(0.0, 0.1, 330), (0.02, 0.14, 336), (0.0, 0.05, 344), (0.1, -0.05, 352), (0.22, -0.16, 360), (0.24, -0.26, 366)]
        t.tube("red", [front.at(s(px) + a_, o, z(row)) for a_, o, row in c], [0.13, 0.14, 0.13, 0.11, 0.08, 0.03], 12)
    for k in range(9):
        t.tube("red", [front.at(h0 + 0.1 + 0.42 * k + 0.36 * q, 0.07 + 0.02 * math.sin(math.pi * q), z(293) + 0.09 * math.sin(math.tau * q)) for q in np.linspace(0, 1, 9)], 0.026, 6)
    t.done({"red": red}, Matrix.Identity(4), {})


# --- 1: the town house -------------------------------------------------------------------------------------

def carved(colour, name, much=1.0):
    """Light stone worked in low relief: scrolls and leaves worn by the weather."""
    def make(name):
        n = S.Net(name, 0.92, 0.1)
        pos = n.where()
        bent = n.node("VectorMath", pos, n.times(n.node("CombineXYZ", n.noise(pos, 2.4, 2), n.noise(pos, 2.6, 2), n.noise(pos, 2.2, 2)).outputs[0], 0.5), operation="ADD").outputs[0]
        line = n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(bent, 3.4, 2, 0.45), 0.5))
        up_ = n.span(line, 0.0, 0.07, 1.0, 0.0)
        fine, stain = n.noise(pos, 16.0, 4, 0.7), n.noise(pos, 0.35, 5, 0.65)
        c = n.times(S.lin(*colour), n.span(stain, 0.3, 0.7, 0.72, 1.2))
        c = n.times(n.times(c, n.span(fine, 0.3, 0.7, 0.84, 1.14)), n.span(up_, 0.0, 1.0, 0.94, 1.06))
        n.bump(n.math("ADD", n.math("MULTIPLY", up_, 0.8 * much), n.math("MULTIPLY", fine, 0.3)), 0.8, 0.045)
        return n.done(c)
    return Q._once(name, make)


def arched(w, z0, z1, stone, frame, glass, lead):
    """One light of the great windows: a tall pane, over it a leaded one under a flat arch."""
    split = z0 + (z1 - z0) * 0.62
    parts = [M.box((0, 0.1, (z0 + split) / 2), (w, 0.02, split - z0), glass), M.box((0, 0.1, (split + z1) / 2), (w, 0.02, z1 - split), glass), M.box((0, 0.02, split), (w, 0.16, 0.12), stone)]
    t = V.Parts()
    k = 5
    for i in range(1, k):
        t.tube("lead", [(-w / 2 + w * i / k, 0.075, split), (-w / 2 + w * i / k, 0.075, z1)], 0.016, 5)
    for i in range(1, 6):
        t.tube("lead", [(-w / 2, 0.075, split + (z1 - split) * i / 6), (w / 2, 0.075, split + (z1 - split) * i / 6)], 0.016, 5)
    parts += t.done({"lead": lead}, Matrix.Identity(4), {})
    # The two shoulders of the arch over it.
    r = w * 0.42
    for s in (-1, 1):
        c = [(s * w / 2, z1), (s * w / 2, z1 - r)] + [(s * (w / 2 - r + r * math.cos(q)), z1 - r + r * math.sin(q)) for q in np.linspace(0, math.pi / 2, 7)][1:]
        n = len(c)
        parts.append(M.put([(x, y, z) for y in (-0.05, 0.09) for x, z in c], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], stone, "shoulder"))
    return M.joined(parts, "light")


def gable_window(w, h, stone, dark, deep=2.2):
    """A roof's stone dormer: two splayed jambs, a pointed opening, a steep gable over it with a finial."""
    peak = h * 0.62
    outer = [(-w / 2, 0), (-w / 2 * 0.86, peak * 0.9), (-w / 2 * 1.22, peak), (0, h), (w / 2 * 1.22, peak), (w / 2 * 0.86, peak * 0.9), (w / 2, 0)]
    a = w * 0.27
    inner = [(-a, 0), (-a, h * 0.42), (-a * 0.72, h * 0.54), (0, h * 0.68), (a * 0.72, h * 0.54), (a, h * 0.42), (a, 0)]
    n = len(outer)
    verts = [(x, y, z) for y in (0.0, 0.42) for x, z in outer + inner]
    f = []
    for i in range(n - 1):
        f += [(i, i + 1, n + i + 1, n + i), (2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1), (i, 2 * n + i, 2 * n + i + 1, i + 1), (n + i, n + i + 1, 3 * n + i + 1, 3 * n + i)]
    parts = [M.put(verts, f, stone, "gable"), M.box((0, 0.5, h * 0.3), (2 * a, 0.02, h * 0.8), dark)]
    side = [(-w / 2 * 0.86, 0.3, 0), (-w / 2 * 0.86, 0.3, peak), (0, 0.3, h * 0.95), (w / 2 * 0.86, 0.3, peak), (w / 2 * 0.86, 0.3, 0)]
    m = len(side)
    parts.append(M.put(side + [(x, deep, z) for x, _, z in side], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], stone, "cheeks"))
    t = V.Parts()
    for s in (-1, 1):       # the gable's rolled edge with its crockets, the jambs' capitals
        t.tube("s", [(s * w / 2 * 1.22, -0.05, peak), (0, -0.05, h)], 0.045 * w, 8)
        t.tube("s", [(s * a * 1.35, -0.07, 0), (s * a * 1.35, -0.07, h * 0.42)], 0.05 * w, 8)
        t.box("s", (s * a * 1.5, -0.06, h * 0.44), (0.2 * w, 0.22, 0.05 * h))
        for k in range(1, 5):
            q = k / 5
            t.tube("s", [(s * w / 2 * 1.22 * (1 - q), -0.05, peak + (h - peak) * q), (s * (w / 2 * 1.22 * (1 - q) + 0.07 * w), -0.05, peak + (h - peak) * q + 0.07 * w)], [0.045 * w, 0.02 * w], 6)
    t.tube("s", [(0, 0, h * 0.97), (0, 0, h * 1.06), (0, 0, h * 1.1), (0, 0, h * 1.2)], [0.05 * w, 0.07 * w, 0.03 * w, 0.005], 8)
    parts += t.done({"s": stone}, Matrix.Identity(4), {})
    return M.joined(parts, "dormer")


def townhouse():
    cam = eye(413.7)
    day(cam, -0.2, 0.8, tone=(0.5, 0.66, 0.9), haze=(196, 206, 220), haze_height=0.10, haze_most=0.5, light=0.62, low=(168, 190, 220), high=(70, 112, 176))
    M.sun(206, 24, 3.3, (255, 216, 164), 0.8)
    a = math.radians(58.4)
    way, out = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a)))
    f = Front((-4.351, 22.217), way, out)
    stone, ashlar = carved((178, 168, 146), "m_carved"), Q.stone((176, 166, 144), (0.9, 0.38), 0.006, "m_ashlar", 0.15)
    plain = Q.simple((180, 171, 150), 0.9, 0.1, "m_dressed", 0.35, 3.0, 0.3)
    dark = Q.simple((74, 72, 70), 0.8, 0.2, "m_undercut", 0.2)
    bars, glass = Q.simple((64, 30, 26), 0.6, 0.3, "m_bars", 0.2), pane("m_pane1", (58, 76, 100), 0.04)
    lead = Q.simple((28, 30, 38), 0.6, 0.3, "m_leading", 0.1)
    pil = [0.27 + 5.87 * k for k in range(-1, 6)]
    lo, hi = -8.6, 32.0
    # The wall is built of piers and bands round its openings, so that the windows lie deep in it.
    floors = ((-0.32, 2.58, 1.86), (4.16, 6.92, 1.84), (8.32, 11.08, 1.84))
    slots = [p + d for p in pil for d in (1.47, 4.42)] + [pil[0] - 1.45]
    one = hidden(M.joined([M.box((0, 0.16, 1.4), (1.62, 0.02, 2.62), glass)] + [M.box((-0.81 + 1.62 * k / 3, 0.12, 1.4), (0.045, 0.05, 2.66), bars) for k in range(4)] + [M.box((0, 0.125, 0.1 + 2.62 * k / 4), (1.62, 0.05, 0.045), bars) for k in range(5)]
                              + [M.box((s * 0.92, -0.02, 1.4), (0.14, 0.3, 3.0), plain) for s in (-1, 1)] + [M.box((s * 1.06, 0.03, 1.4), (0.13, 0.2, 3.0), plain) for s in (-1, 1)]
                              + [M.box((0, -0.02, 2.82), (2.1, 0.32, 0.14), plain), M.box((0, -0.07, 2.95), (2.36, 0.42, 0.1), plain), M.box((0, -0.05, 0.0), (2.36, 0.4, 0.12), plain)], "window"))
    f.wall(lo, hi, -2.5, 16.5, dark, -0.42, 0.1)
    edges = sorted(slots)
    for z0, z1, w in floors:
        for a_, b_ in zip([lo - 1] + edges, edges + [hi + 1]):
            s0, s1 = a_ + 0.99, b_ - 0.99
            if s1 > s0:
                f.wall(s0, s1, z0 - 0.1, z1 + 0.2, stone, 0.0, 0.42)
        for q in edges:
            f.put(one, q, z0 - 0.05, 0.02)
    for z0, z1, m in ((-2.5, -0.42, ashlar), (2.7, 3.45, stone), (3.62, 4.08, stone), (7.0, 8.24, stone), (11.16, 12.0, stone), (15.72, 16.5, plain)):
        f.wall(lo, hi, z0, z1, m, 0.02, 0.44)
    for z, h, o, m in ((3.42, 0.1, 0.12, dark), (3.5, 0.16, 0.24, plain), (3.66, 0.08, 0.12, dark), (11.98, 0.16, 0.2, plain), (12.14, 0.16, 0.32, plain)):
        f.box((lo + hi) / 2, z, hi - lo, h, o, 0.5, m)
    f.wall(lo, pil[0] - 0.6, 12.0, 16.5, stone, 0.02, 0.44)
    # The great windows of the top floor, four lights to a bay.
    light = hidden(arched(1.0, 12.36, 15.68, plain, bars, glass, lead))
    for p in pil:
        for k in range(4):
            c = p + 0.62 + 0.58 + 1.157 * k
            f.put(light, c, 0, -0.06)
        for k in range(5):
            f.box(p + 0.62 + 1.157 * k, 12.3, 0.16, 3.45, 0.05, 0.4, plain)
        # The pilaster that runs up beside them.
        f.box(p, -2.5, 0.86, 18.9, 0.16, 0.5, plain)
        f.box(p, 3.75, 0.5, 8.1, 0.2, 0.5, stone)
        f.box(p, 12.4, 0.5, 3.4, 0.2, 0.5, plain)
        f.box(p, 16.0, 1.04, 0.2, 0.3, 0.6, plain)
        f.box(p, 12.1, 1.0, 0.24, 0.38, 0.6, plain)
    # The entablature, moulding over moulding.
    for z, h, o, m in ((16.4, 0.2, 0.22, plain), (16.6, 0.07, 0.16, dark), (16.67, 0.22, 0.34, plain), (16.9, 0.07, 0.26, dark), (16.97, 0.24, 0.48, plain), (17.22, 0.07, 0.4, dark), (17.29, 0.24, 0.62, plain), (17.54, 0.08, 0.54, dark), (17.62, 0.3, 0.86, plain), (17.92, 0.1, 0.94, plain),
                       (18.02, 0.5, 0.4, dark)):
        f.box((lo + hi) / 2, z, hi - lo, h, o, 0.9, m)
    tile = SH_tiles((168, 30, 26))
    f.slope(lo, hi, (0.36, 18.3), (-4.6, 26.6), tile)
    big, small = hidden(gable_window(2.7, 4.7, plain, lead)), hidden(gable_window(1.9, 3.6, plain, lead))
    for k in range(6):
        f.put(big, 3.2 + 5.87 * k, 18.35, 0.3)
        f.put(small, 6.1 + 5.87 * k, 20.9, -1.3)
    f.box((lo + hi) / 2, 18.28, hi - lo, 0.14, 0.62, 0.5, Q.metal((96, 104, 112), 0.5, "m_gutter", 0.4))
    # The light in the corner of the sky.
    c = Vector(cam.location) + M.ray(cam, 0.985, 0.02).normalized() * 600
    n = S.Net("m_glare", 1.0, 0.0)
    at_ = n.node("VectorMath", n.where(), tuple(c), operation="DISTANCE").outputs["Value"]
    n.put(n.b.inputs["Emission Color"], S.lin(255, 252, 244))
    n.b.inputs["Emission Strength"].default_value = 1.1
    n.put(n.b.inputs["Alpha"], n.math("POWER", n.span(at_, 10.0, 190.0, 1.0, 0.0), 1.7))
    n.done((0.0, 0.0, 0.0))
    turn = (c - Vector(cam.location)).to_track_quat("Z", "Y").to_matrix()
    M.put([c + turn @ Vector((x * 200, y * 200, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], n.m, "glare")
    # The boughs on either side of us.
    leaves, trunk = T.leaf((22, 62, 14), (88, 150, 36), "m_tree1", 0.42), T.bark((112, 74, 48), "m_bark1")
    for px, d, foot, high, wide, seed, size in ((-104, 5.4, 0.16, 6.0, 2.0, 31, 0.092), (716, 6.2, 0.2, 6.3, 2.7, 32, 0.098)):
        T.tree(((px - 320) / F * d, d, -0.4), high, 1.5, (wide, 1.7, (high - 1.2) * 0.5), foot, seed, 11, size, leaves, trunk, 20, 1900, spread=0.12, thin=0.4, shape=T.LOBED, low=-1.0)
    return cam


def SH_tiles(colour):
    """A roof's red tiles in rows, each with its rounded lip."""
    def make(name):
        n = S.Net(name, 0.8, 0.2)
        a, b, _ = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
        row = n.math("DIVIDE", b, 0.3)
        line = n.math("FLOOR", row)
        col = n.math("ADD", n.math("DIVIDE", a, 0.24), n.math("MULTIPLY", n.math("MODULO", line, 2.0), 0.5))
        u, v = n.math("SUBTRACT", n.math("FRACT", col), 0.5), n.math("FRACT", row)
        lip = n.math("SUBTRACT", v, n.math("MULTIPLY", n.math("MULTIPLY", u, u), 0.9))
        own = n.t.nodes.new("ShaderNodeTexWhiteNoise")
        n.put(own.inputs[0], n.node("CombineXYZ", n.math("FLOOR", col), line, 0.0).outputs[0])
        c = n.times(S.lin(*colour), n.span(own.outputs[0], 0, 1, 0.7, 1.25))
        c = n.times(c, n.span(lip, -0.06, 0.12, 0.25, 1.0))
        c = n.times(c, n.span(n.math("ABSOLUTE", u), 0.44, 0.5, 1.0, 0.4))
        c = n.times(c, n.span(n.noise(n.where(), 0.8, 4, 0.6), 0.3, 0.7, 0.75, 1.15))
        n.bump(n.math("SUBTRACT", n.span(lip, 0.0, 1.0, 1.0, 0.0), n.math("MULTIPLY", n.math("MULTIPLY", u, u), 1.2)), 1.0, 0.05)
        return n.done(c)
    return Q._once("m_rooftile_%d_%d_%d" % colour, make)


# --- 7: the painted hall -----------------------------------------------------------------------------------

def flat_of(n, f):
    """A point's place on the floor or a wall of the hall: along the arcade, out of it, up."""
    pos = n.node("VectorMath", n.where(), tuple(f.foot), operation="SUBTRACT").outputs[0]
    dot = lambda v: n.node("VectorMath", pos, tuple(v), operation="DOT_PRODUCT").outputs["Value"]  # noqa: E731
    return dot(f.way), dot(f.out), n.node("SeparateXYZ", pos).outputs[2]


def cell(n, v, size, shift=0.0):
    """Where in its cell a value lies, -0.5 to 0.5, and which cell that is."""
    q = n.math("ADD", n.math("DIVIDE", v, size), shift)
    return n.math("SUBTRACT", n.math("FRACT", q), 0.5), n.math("FLOOR", q)


def flower(n, x, y, r):
    """A rosette of five leaves round the origin, 0 to 1."""
    far = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    turn = n.math("ARCTAN2", y, x)
    edge = n.math("MULTIPLY", r, n.math("ADD", 0.72, n.math("MULTIPLY", n.math("COSINE", n.math("MULTIPLY", turn, 5.0)), 0.28)))
    leaf_ = n.span(n.math("SUBTRACT", edge, far), 0.0, r * 0.12, 0.0, 1.0)
    return n.math("MULTIPLY", leaf_, n.span(far, r * 0.2, r * 0.28, 0.0, 1.0))


def lion(at_, yaw, high, marble):
    """A sitting lion in marble, looking along yaw: rounds run together, his mane laid on in tufts."""
    rng = np.random.default_rng(7)
    parts = []

    def ball(p, r, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0, location=p, rotation=[math.radians(v) for v in rot])
        o = bpy.context.object
        o.scale = r if isinstance(r, tuple) else (r, r, r)
        parts.append(o)

    def limb(pts, radii, n=9):
        for (a, b), (ra, rb) in zip(zip(pts, pts[1:]), zip(radii, radii[1:])):
            for k in range(n):
                q = k / (n - 1)
                ball(tuple(Vector(a).lerp(Vector(b), q)), ra + (rb - ra) * q)
    ball((-0.14, 0, 0.5), (0.40, 0.2, 0.25), (0, -46, 0))
    ball((-0.38, 0, 0.27), (0.25, 0.22, 0.24))
    ball((0.1, 0, 0.72), (0.21, 0.2, 0.32), (0, -12, 0))
    for s in (-1, 1):
        ball((-0.3, s * 0.19, 0.26), (0.27, 0.095, 0.22), (0, -20, 0))
        limb([(-0.22, s * 0.24, 0.09), (0.06, s * 0.25, 0.055)], (0.075, 0.06))
        ball((0.11, s * 0.25, 0.05), (0.09, 0.07, 0.05))
        limb([(0.16, s * 0.13, 0.66), (0.23, s * 0.135, 0.36), (0.25, s * 0.135, 0.09)], (0.12, 0.08, 0.066))
        ball((0.32, s * 0.135, 0.05), (0.1, 0.075, 0.05))
        ball((0.2, s * 0.13, 1.31), (0.035, 0.05, 0.055))
        ball((0.42, s * 0.045, 1.045), (0.06, 0.05, 0.05))
        ball((0.37, s * 0.07, 1.21), (0.05, 0.045, 0.03))
    ball((0.27, 0, 1.15), (0.155, 0.125, 0.15))
    ball((0.4, 0, 1.115), (0.085, 0.05, 0.055), (0, 24, 0))
    ball((0.385, 0, 0.99), (0.06, 0.05, 0.035))
    ball((0.1, 0, 1.07), (0.235, 0.232, 0.29))
    ball((0.12, 0, 0.8), (0.235, 0.23, 0.26))
    ball((0.16, 0, 1.24), (0.17, 0.17, 0.13))
    for _ in range(330):                                  # the mane's locks, combed back and down
        a, k = rng.uniform(0, math.tau), rng.random()
        z = 1.25 - 0.7 * k
        wide = 0.235 * math.sqrt(max(0.05, 1 - ((z - 1.07) / 0.3) ** 2)) if z > 1.07 else 0.235 + 0.012 * math.sin(math.pi * k)
        x, y = 0.11 + wide * math.cos(a), wide * math.sin(a)
        if x > 0.24 and z > 0.98:
            continue
        ball((x, y, z), (0.032, 0.03, 0.1), (rng.normal(0, 10) + 14 * math.sin(a), rng.normal(0, 10) - 14 * math.cos(a), 0))
    limb([(-0.6, 0.04, 0.1), (-0.66, 0.16, 0.05), (-0.5, 0.3, 0.045), (-0.2, 0.36, 0.045)], (0.05, 0.035, 0.03, 0.045))
    o = M.joined(parts, "lion")
    o.data.materials.clear()
    o.data.materials.append(marble)
    r = o.modifiers.new("one", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", 0.011, True
    k = o.modifiers.new("soft", "SMOOTH")
    k.iterations, k.factor = 4, 0.5
    o.matrix_world = Matrix.Translation(at_) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(high / 1.36, 4)
    return o


BAY, SPRING = 2.8, 5.2        # the hall's arches: from column to column, and where its vaults begin


def room_light(tone=(0.3, 0.33, 0.42), light=0.12, shine=0.5):
    """The light of a room that has none of its own; shine is what polished things see of the hall behind us."""
    w = bpy.data.worlds.new("room")
    w.use_nodes = True
    bpy.context.scene.world = w
    b = w.node_tree.nodes["Background"]
    t, way = w.node_tree, w.node_tree.nodes.new("ShaderNodeLightPath")
    colour, much = t.nodes.new("ShaderNodeMix"), t.nodes.new("ShaderNodeMix")
    colour.data_type = "RGBA"
    colour.inputs[6].default_value, colour.inputs[7].default_value = (*tone, 1), (0.95, 0.82, 0.6, 1)
    much.inputs[2].default_value, much.inputs[3].default_value = light, shine
    for m in (colour, much):
        t.links.new(way.outputs["Is Glossy Ray"], m.inputs[0])
    t.links.new(colour.outputs[2], b.inputs[0])
    t.links.new(much.outputs[0], b.inputs[1])


def hall_stuffs():
    """Gold, gilt metal, the beams' wood, the brown of bases and the red of the courses."""
    gold = Q.simple((226, 184, 58), 0.32, 0.9, "m_hallgold", 0.2, 5)
    gilt = Q.metal((238, 200, 84), 0.34, "m_hallgilt", 0.15, 9)
    beam_, brown = Q.wood((92, 44, 28), "m_tie", "x", None, 0.3), Q.simple((74, 34, 24), 0.6, 0.3, "m_abacus", 0.3)
    red = Q.simple((168, 76, 46), 0.8, 0.15, "m_redband", 0.25, 4)
    return gold, gilt, beam_, brown, red


def hall_floor(f, lo, hi, a0, a1, shade=1.0):
    """Squares in squares, blue-grey and brick red on cream."""
    n = S.Net("m_hallfloor", 0.3, 0.5)
    s, o, _ = flat_of(n, f)
    (u, iu), (v, iv) = cell(n, s, 1.4, 0.5), cell(n, o, 1.4, 0.5)
    au, av = n.math("ABSOLUTE", u), n.math("ABSOLUTE", v)
    ring, inner = n.math("MAXIMUM", au, av), n.math("MINIMUM", au, av)
    cross_ = n.math("ADD", au, av)
    odd = n.math("ABSOLUTE", n.math("MODULO", n.math("ADD", iu, iv), 2.0))
    stripe = lambda x, a, b: n.math("MULTIPLY", n.span(x, a - 0.006, a + 0.006, 0.0, 1.0), n.span(x, b - 0.006, b + 0.006, 1.0, 0.0))  # noqa: E731
    c = n.times(S.lin(206, 198, 168), n.span(n.noise(n.where(), 5.0, 5, 0.65), 0.3, 0.7, 0.8, 1.12))
    blue, brick = S.lin(98, 122, 156), S.lin(184, 100, 64)
    c = n.mix(n.math("MULTIPLY", stripe(ring, 0.425, 0.475), 0.95), c, blue)
    c = n.mix(n.math("MULTIPLY", stripe(ring, 0.35, 0.39), 0.95), c, brick)
    c = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", stripe(inner, 0.09, 0.13), stripe(ring, 0.13, 0.35)), 0.95), c, n.mix(odd, brick, blue))
    c = n.mix(n.math("MULTIPLY", stripe(ring, 0.17, 0.215), 0.95), c, n.mix(odd, blue, brick))
    c = n.mix(n.math("MULTIPLY", stripe(cross_, 0.08, 0.14), 0.95), c, brick)
    joint = n.math("MINIMUM", n.math("ABSOLUTE", cell(n, s, 0.35, 0.0)[0]), n.math("ABSOLUTE", cell(n, o, 0.35, 0.0)[0]))
    c = n.times(c, n.span(joint, 0.0, 0.016, 0.62, 1.0))
    c = n.times(c, n.span(n.noise(n.where(), 0.7, 4, 0.6), 0.3, 0.7, 0.8, 1.1))
    if shade != 1.0:
        c = n.times(c, shade)
    n.bump(n.span(joint, 0.0, 0.02, 0.0, 1.0), 0.25, 0.004)
    p = [f.at(a, b, 0) for a, b in ((lo, a0), (hi, a0), (hi, a1), (lo, a1))]
    M.put(p, [(0, 1, 2, 3)], n.done(c), "floor")


def cream_blocks(f, name, along, colour=(204, 180, 122)):
    """Cream blocks, a little red flower on each."""
    n = S.Net(name, 0.9, 0.12)
    s, o, z = flat_of(n, f)
    a = s if along == "s" else o
    row = n.math("FLOOR", n.math("DIVIDE", z, 0.27))
    x, ix = cell(n, n.math("ADD", a, n.math("MULTIPLY", n.math("MODULO", row, 2.0), 0.3)), 0.6)
    y = n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", z, 0.27)), 0.5)
    own = n.t.nodes.new("ShaderNodeTexWhiteNoise")
    n.put(own.inputs[0], n.node("CombineXYZ", ix, row, 0.0).outputs[0])
    c = n.times(S.lin(*colour), n.span(own.outputs[0], 0, 1, 0.82, 1.14))
    c = n.times(c, n.span(n.noise(n.where(), 9.0, 5, 0.7), 0.3, 0.7, 0.86, 1.1))
    gap = n.math("MAXIMUM", n.span(n.math("ABSOLUTE", x), 0.482, 0.49, 0.0, 1.0), n.span(n.math("ABSOLUTE", y), 0.455, 0.475, 0.0, 1.0))
    c = n.mix(gap, c, S.lin(226, 208, 160))
    c = n.mix(n.math("MULTIPLY", flower(n, n.math("MULTIPLY", x, 0.6), n.math("MULTIPLY", y, 0.27), 0.05), 0.8), c, S.lin(176, 74, 44))
    n.bump(n.math("SUBTRACT", 1.0, gap), 0.5, 0.012)
    return n.done(c)


def lily_cloth(f, name, along):
    """The painted cloth along the foot of the walls: gold lilies on blue."""
    n = S.Net(name, 0.75, 0.2)
    s, o, z = flat_of(n, f)
    x, _ = cell(n, s if along == "s" else o, 0.36)
    y, _ = cell(n, z, 0.25)
    x, y = n.math("MULTIPLY", x, 0.36), n.math("MULTIPLY", y, 0.25)
    ax = n.math("ABSOLUTE", x)
    petal = n.span(n.math("ADD", n.math("MULTIPLY", ax, 2.6), n.math("ABSOLUTE", n.math("SUBTRACT", y, 0.02))), 0.075, 0.09, 1.0, 0.0)
    wing = n.span(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("SQRT", n.math("ADD", n.math("POWER", n.math("SUBTRACT", ax, 0.05), 2.0), n.math("POWER", n.math("ADD", y, 0.0), 2.0))), 0.034)), 0.008, 0.013, 1.0, 0.0)
    bar_ = n.math("MULTIPLY", n.span(n.math("ABSOLUTE", n.math("ADD", y, 0.035)), 0.008, 0.012, 1.0, 0.0), n.span(ax, 0.05, 0.055, 1.0, 0.0))
    line = n.span(ax, 0.168, 0.172, 0.0, 1.0)
    g = n.math("MAXIMUM", n.math("MAXIMUM", petal, n.math("MULTIPLY", wing, n.span(y, -0.02, -0.01, 0.0, 1.0))), n.math("MAXIMUM", bar_, line))
    c = n.times(S.lin(20, 30, 92), n.span(n.noise(n.where(), 6.0, 4, 0.65), 0.3, 0.7, 0.7, 1.2))
    return n.done(n.mix(g, c, S.lin(188, 168, 54)))


def vaults(f, spans, lo, hi, spring, bay, beams=True, tie=None):
    """Barrel vaults, blue with gold crosses, a rib every three quarters of a metre, and the beams that tie them; spans are where
    each begins and ends across."""
    gold, _, beam_, _, _ = hall_stuffs()
    beam_ = tie or beam_
    turn = math.atan2(f.way.y, f.way.x)
    n = S.Net("m_vault", 0.75, 0.25)
    q = n.node("SeparateXYZ", n.colour_of("side"))
    x, ix = cell(n, q.outputs[0], 0.369)
    y, _ = cell(n, n.math("ADD", q.outputs[1], n.math("MULTIPLY", n.math("MODULO", ix, 2.0), 0.16)), 0.32)
    x, y = n.math("ABSOLUTE", n.math("MULTIPLY", x, 0.369)), n.math("ABSOLUTE", n.math("MULTIPLY", y, 0.32))
    long, short = n.math("MAXIMUM", x, y), n.math("MINIMUM", x, y)
    star = n.math("MULTIPLY", n.span(long, 0.078, 0.084, 1.0, 0.0), n.span(n.math("SUBTRACT", short, n.math("MULTIPLY", long, 0.3)), 0.008, 0.014, 1.0, 0.0))
    c = n.times(S.lin(26, 42, 138), n.span(n.noise(n.where(), 7.0, 5, 0.7), 0.3, 0.7, 0.7, 1.25))
    vault = n.done(n.mix(star, c, S.lin(232, 196, 74)))
    ribs = V.Parts()
    for a, b in spans:
        r = (b - a) / 2
        rise = r if b < 1 else r * 1.04
        arc = [(a + r - r * math.cos(t), spring + rise * math.sin(t)) for t in np.linspace(0, math.pi, 33)]
        verts, side = [], []
        for s_ in (lo, hi):
            for k, (o_, z) in enumerate(arc):
                verts.append(f.at(s_, o_, z))
                side.append((s_, k / 32 * math.pi * r, 0))
        M.put(verts, [(k, k + 1, 34 + k, 33 + k) for k in range(32)], vault, "vault", points={"side": side})
        for k in range(int((hi - 0.35) / 0.737) + 1 + 6):
            ribs.tube("g", [f.at(0.35 + 0.737 * (k - 6), o_, z) for o_, z in arc], 0.034, 6)
        for k in range(-1, int((hi - lo) / bay) - 1) if beams else ():
            q0 = f.at(0.5 + bay * k, (a + b) / 2, spring + 0.08)
            M.box(q0, (0.15, b - a, 0.17), beam_, turn)
    ribs.done({"g": gold}, Matrix.Identity(4), {})


def arcade(f, arches, columns, lo, hi, bay, blue, copper=(146, 60, 34), soffit=(226, 214, 196)):
    """The painted arches between nave and aisle and the columns under them, of which those numbered in blue are blue."""
    gold, gilt, _, brown, red = hall_stuffs()
    def painted(name, base, mark, edge):
        n = S.Net(name, 0.8, 0.15)
        q = n.node("SeparateXYZ", n.colour_of("side"))
        x, _ = cell(n, q.outputs[0], 0.36)
        v = q.outputs[1]
        c = n.times(S.lin(*base), n.span(n.noise(n.where(), 6.0, 5, 0.65), 0.3, 0.7, 0.82, 1.12))
        c = n.mix(flower(n, n.math("MULTIPLY", x, 0.36), v, 0.1), c, S.lin(*mark))
        a = n.math("ABSOLUTE", v)
        c = n.mix(n.math("MAXIMUM", n.math("MULTIPLY", n.span(a, 0.17, 0.174, 0.0, 1.0), n.span(a, 0.186, 0.19, 1.0, 0.0)), n.span(a, 0.205, 0.209, 0.0, 1.0)), c, S.lin(*edge))
        c = n.mix(n.math("MULTIPLY", n.span(n.math("ABSOLUTE", x), 0.485, 0.49, 0.0, 1.0), 0.7), c, S.lin(*edge))
        return n.done(c)
    under, face = painted("m_soffit", soffit, (178, 66, 44), (170, 96, 72)), painted("m_archface", (150, 104, 80), (150, 50, 34), (112, 44, 30))
    spandrel = S.Net("m_spandrel", 0.85, 0.12)
    pos = spandrel.where()
    own = spandrel.math("ABSOLUTE", spandrel.math("SUBTRACT", spandrel.noise(pos, 3.2, 3, 0.5), 0.5))
    spandrel = spandrel.done(spandrel.mix(spandrel.span(own, 0.0, 0.035, 0.6, 0.0), spandrel.times(S.lin(156, 74, 46), spandrel.span(spandrel.noise(pos, 5.0, 5, 0.65), 0.3, 0.7, 0.78, 1.15)), S.lin(206, 132, 92)))
    r, wide, mid, half, top = 1.18, 0.42, 3.62, 0.24, 5.24
    foot = 3.32
    for k in arches:
        c0 = bay * (k + 0.5)
        steps = np.linspace(0, math.pi, 25)
        line = [(c0 - r, foot, 0.0)] + [(c0 - r * math.cos(t), mid + r * math.sin(t), mid - foot + r * t) for t in steps] + [(c0 + r, foot, 2 * (mid - foot) + r * math.pi)]
        verts, side = [], []
        for s_, z, l in line:
            for o_ in (half, -half):
                verts.append(f.at(s_, o_, z))
                side.append((l, o_ * 0.42 / half / 2, 0))
        M.put(verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)], under, "soffit", points={"side": side})
        rim = [(c0 - bay / 2, foot)] + [(max(c0 - bay / 2, min(c0 + bay / 2, c0 - (r + wide) * math.cos(t))), min(top, mid + (r + wide) * math.sin(t))) for t in steps] + [(c0 + bay / 2, foot)]
        for o_ in (half, -half):
            verts, side = [], []
            for (s_, z, l), (s2, z2) in zip(line, rim):
                verts += [f.at(s_, o_, z), f.at(s2, o_, z2)]
                side += [(l, -0.21, 0), (l, -0.21 + math.hypot(s2 - s_, z2 - z), 0)]
            M.put(verts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(line) - 1)], face, "archface", points={"side": side})
            for s0, pts in ((c0 - bay / 2, rim[1:14]), (c0 + bay / 2, rim[13:-1])):
                M.put([f.at(s0, o_ - 0.004 * (1 if o_ > 0 else -1), top)] + [f.at(a, o_ - 0.004 * (1 if o_ > 0 else -1), b) for a, b in pts], [(0, i, i + 1) for i in range(1, len(pts))], spandrel, "spandrel")
    for o_ in (half + 0.05, -half - 0.05):
        for z, q in ((5.2, 0.07), (5.33, 0.05), (5.1, 0.035)):
            a, b = f.at(lo, o_, z), f.at(hi, o_, z)
            t = V.Parts()
            t.tube("g", [a, b], q, 10)
            t.done({"g": gold}, Matrix.Identity(4), {})
    f.box((lo + hi) / 2, 5.18, hi - lo, 0.3, half, 2 * half, spandrel)
    for k in columns:
        n = S.Net("m_column%d" % k, 0.35, 0.5)
        q = n.node("SeparateXYZ", n.colour_of("side"))
        a_, _ = cell(n, q.outputs[0], 1 / 8)
        z_, iz = cell(n, q.outputs[1], 0.24)
        a_ = n.math("MULTIPLY", a_, 0.157)
        lobe = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("SQRT", n.math("ADD", n.math("MULTIPLY", a_, a_), n.math("POWER", n.math("MULTIPLY", n.math("ADD", z_, 0.2), 0.24), 2.0))), 0.06))
        mark = n.math("MULTIPLY", n.span(lobe, 0.004, 0.009, 1.0, 0.0), n.span(z_, -0.2, -0.16, 0.0, 1.0))
        if k in blue:
            c = n.mix(n.math("MULTIPLY", mark, 0.45), n.times(S.lin(70, 96, 176), n.span(n.noise(n.where(), 9.0, 4, 0.65), 0.3, 0.7, 0.8, 1.2)), S.lin(146, 168, 224))
        else:
            c = n.mix(n.math("MULTIPLY", mark, 0.5), n.times(S.lin(*copper), n.span(n.noise(n.where(), 9.0, 4, 0.65), 0.3, 0.7, 0.8, 1.2)), S.lin(104, 38, 22))
        n.bump(mark, 0.4, 0.006)
        s_ = bay * k
        M.turned([(0.215, 0.2), (0.205, 0.32), (0.2, 1.6), (0.19, 2.9)], n.done(c), 48, "shaft").location = f.at(s_, 0, 0)
        M.turned([(0.2, 2.84), (0.235, 2.86), (0.235, 2.9), (0.2, 2.92), (0.2, 3.02), (0.215, 3.1), (0.26, 3.17), (0.32, 3.2), (0.33, 3.23), (0.0, 3.23)], gilt, 48, "capital").location = f.at(s_, 0, 0)
        for z, w, h, m in ((0.0, 0.76, 0.1, brown), (0.1, 0.62, 0.07, brown), (3.22, 0.66, 0.05, brown), (3.27, 0.58, 0.06, red)):
            M.soft(f.box(s_, z, w, h, w / 2, w, m), 0.012)
        M.turned([(0.0, 0.16), (0.27, 0.16), (0.29, 0.19), (0.27, 0.23), (0.23, 0.245), (0.25, 0.27), (0.215, 0.29)], gilt, 48, "torus").location = f.at(s_, 0, 0)


def hall_marble():
    n = S.Net("m_marble", 0.28, 0.5)
    pos = n.node("TexCoord").outputs["Object"]
    vein = n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(pos, 1.7, 7, 0.68), 0.5))
    c = n.mix(n.span(n.noise(pos, 1.1, 5, 0.6), 0.35, 0.65, 0.0, 1.0), S.lin(236, 224, 204), S.lin(212, 188, 164))
    c = n.mix(n.span(vein, 0.0, 0.03, 0.75, 0.0), c, S.lin(176, 122, 88))
    return n.done(c)


def hall():
    cam = eye(299.4)
    f = Front((2.220, 5.850), (-0.637, 0.770), (-0.770, -0.637))
    lo, hi, aisle, nave, spring, bay = -4.2, 17.6, -5.72, 6.6, 5.2, 2.8
    gold, gilt, beam_, brown, red = hall_stuffs()
    room_light((0.3, 0.33, 0.42), 0.12, 0.85)

    hall_floor(f, lo, hi, aisle - 0.6, nave)
    # The walls: cream blocks, a little red flower on each, red courses between.
    wall_s, wall_o = cream_blocks(f, "m_hallwall", "s"), cream_blocks(f, "m_hallend", "o")
    win0, win1 = 0.35, 2.47                                # the window in the wall at the right
    for a, b, z0, z1 in ((win1, hi, 0, 5.3), (lo, win0, 0, 5.3), (win0, win1, 4.5, 5.3)):
        f.wall(a, b, z0, z1, wall_s, aisle, 0.6)
    M.put([f.at(hi, a, z) for a, z in ((aisle - 0.5, 0), (nave + 0.5, 0), (nave + 0.5, 11), (aisle - 0.5, 11))], [(0, 1, 2, 3)], wall_o, "end")
    for z, h in ((2.5, 0.13), (3.76, 0.13), (4.93, 0.15)):
        f.box((win1 + hi) / 2, z, hi - win1, h, aisle + 0.012, 0.1, red)
        M.box(f.at(win1 - 0.004, aisle - 0.29, z + h / 2), (0.02, 0.58, h), red, math.atan2(f.way.y, f.way.x))
        for a, b in ((aisle, -0.2), (0.2, nave)):
            q = f.at(hi - 0.02, (a + b) / 2, z + h / 2)
            M.box(q, (0.1, b - a, h), red, math.atan2(f.way.y, f.way.x))
    f.box((lo + hi) / 2, 5.12, hi - lo, 0.16, aisle + 0.1, 0.24, gold)
    # The painted cloth along the foot of the wall: gold lilies on blue, a green border.
    f.box((2.62 + hi) / 2, 0.2, hi - 2.62, 1.3, aisle + 0.02, 0.1, lily_cloth(f, "m_dado", "s"))
    green = Q.simple((112, 128, 34), 0.6, 0.3, "m_dadoedge", 0.3, 5)
    for z, h, o_ in ((0.12, 0.12, 0.06), (1.46, 0.07, 0.05)):
        f.box((2.52 + hi) / 2, z, hi - 2.52, h, aisle + o_, 0.12, green)
    f.box(2.57, 0.0, 0.1, 1.52, aisle + 0.05, 0.12, green)
    f.box((2.52 + hi) / 2, 0.0, hi - 2.52, 0.12, aisle + 0.05, 0.12, brown)
    turn = math.atan2(f.way.y, f.way.x)
    for a, b in ((aisle + 0.05, nave),):
        M.box(f.at(hi - 0.03, (a + b) / 2, 0.82), (0.1, b - a, 1.3), lily_cloth(f, "m_dadoend", "o"), turn)
        for z in (0.16, 1.5):
            M.box(f.at(hi - 0.06, (a + b) / 2, z), (0.12, b - a, 0.09), green, turn)
    # The window: day behind dark bars, a chest under it.
    dark = Q.wood((40, 26, 20), "m_winframe", "z", None, 0.3)
    day_ = S.Net("m_day", 1.0, 0.0)
    day_.b.inputs["Emission Color"].default_value, day_.b.inputs["Emission Strength"].default_value = (*S.lin(248, 250, 255), 1.0), 3.0
    f.box((win0 + win1) / 2, 0.6, win1 - win0, 4.0, aisle - 0.62, 0.02, day_.done((0, 0, 0)))
    for z, h in ((0.0, 0.68), (1.98, 0.16), (3.2, 0.16), (4.3, 0.22)):
        f.box((win0 + win1) / 2, z, win1 - win0, h, aisle - 0.42, 0.18, dark)
    for k in range(5):
        f.box(win1 - 0.1 - k * 0.48, 0.0, 0.16 if k in (0, 4) else 0.07, 4.4, aisle - 0.42, 0.18, dark)
    vaults(f, ((0.12, nave), (aisle + 0.02, -0.12)), lo, hi, spring, bay)
    arcade(f, range(-2, 7), range(-1, 7), lo, hi, bay, (1, 4), (166, 74, 42))
    # The lions on their blocks.
    marble = hall_marble()
    for s_ in (4.0, 9.55):
        for z, w, d_, h in ((0.0, 1.12, 1.56, 0.2), (0.2, 0.98, 1.42, 0.68), (0.88, 1.12, 1.56, 0.18)):
            M.soft(f.box(s_, z, w, h, -4.38 + d_ / 2, d_, marble), 0.012)
        lion(f.at(s_, -4.42, 1.06), math.radians(193), 1.42, marble)
    # The paintings, and the chairs under them.
    for s_, w, h, z, picture in ((6.15, 1.62, 2.4, 1.98, "hall_b.jpg"), (11.72, 1.6, 2.36, 2.0, "hall_a.jpg")):
        q = f.at(s_, aisle + 0.05, z - 0.2)
        M.framed(os.path.join(R.HERE, "paintings", picture), w, h, q, math.degrees(f.turn), 0, brocade("m_hallframe", (226, 178, 70), (92, 60, 20), 14.0), 0.24, 0.8)
    for k in range(3):
        chair(f, 5.75 + 0.85 * k, aisle + 0.42)
    # Light: the day through the window, some from the front, a lamp's on the vault.
    lamp(f.at(1.3, aisle + 0.15, 2.6), f.at(4.5, 0.6, 1.2), 260, (1.9, 3.4), (255, 244, 222)).visible_glossy = True
    lamp(Vector((4.6, 0.6, 3.4)), f.at(3.0, -3.0, 1.2), 300, (1.6, 1.6), (255, 236, 206))
    lamp(Vector((2.6, -1.6, 2.7)), Vector((-0.75, 2.0, 1.3)), 62, (1.2, 1.2), (255, 238, 212))
    lamp(f.at(8.5, 3.6, 2.6), f.at(9.4, 1.0, 7.6), 190, (0.7, 0.7), (214, 226, 255), 70)
    lamp(f.at(6.5, -2.9, 2.0), f.at(6.5, -2.9, 8.0), 90, (1.4, 6.0), (255, 236, 200))
    lamp(f.at(13.5, 2.0, 3.4), f.at(17.0, -1.0, 1.6), 90, (1.6, 1.6), (255, 226, 180))
    return cam


def lamp(at_, to, energy, size, colour, spread=None):
    d = bpy.data.lights.new("lamp", "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", size[0], size[1], energy, S.lin(*colour)
    if spread:
        d.spread = math.radians(spread)
    o = bpy.data.objects.new("lamp", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at_
    o.rotation_euler = (Vector(to) - Vector(at_)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = o.visible_glossy = False
    return o


def chair(f, s, o):
    """A high-backed chair against the wall, its back to it."""
    wood = Q.wood((92, 40, 26), "m_hallchair", "z", None, 0.35)
    seat = Q.simple((120, 30, 24), 0.8, 0.15, "m_hallseat", 0.3)
    for a in (-0.24, 0.24):
        f.box(s + a, 0, 0.055, 1.32, o - 0.2, 0.055, wood)
        f.box(s + a, 0, 0.055, 0.5, o + 0.26, 0.055, wood)
    f.box(s, 0.44, 0.52, 0.07, o + 0.27, 0.52, seat)
    for z, h in ((0.18, 0.04), (0.7, 0.05), (1.16, 0.14)):
        f.box(s, z, 0.46, h, o - 0.2, 0.04, wood)
    for k in range(4):
        f.box(s - 0.15 + 0.1 * k, 0.74, 0.03, 0.43, o - 0.2, 0.03, wood)


# --- 3: the castle -----------------------------------------------------------------------------------------

def on(cam, px, py, d):
    """The point d metres off (along y) under the picture's point."""
    way = M.ray(cam, px / W, py / H)
    return Vector(cam.location) + way * (d / way.y)


def masonry(name, colour, size=(0.62, 0.27), worn=1.0):
    """Old grey rubble: blocks of every length with torn edges, wide dark joints. "side" says where on the wall a point is."""
    def make(name):
        n = S.Net(name, 0.95, 0.06)
        side = n.colour_of("side")
        bent = n.node("VectorMath", side, n.times(n.node("CombineXYZ", n.math("SUBTRACT", n.noise(side, 1.7, 3), 0.5), n.math("SUBTRACT", n.noise(side, 2.1, 3), 0.5), 0.0).outputs[0], 0.34), operation="ADD").outputs[0]
        a, z, _ = n.node("SeparateXYZ", bent).outputs[:3]
        row = n.math("DIVIDE", z, size[1])
        line = n.math("FLOOR", row)
        jump = n.t.nodes.new("ShaderNodeTexWhiteNoise")
        n.put(jump.inputs[0], n.node("CombineXYZ", 3.0, line, 0.0).outputs[0])
        wide = n.math("MULTIPLY", size[0], n.span(jump.outputs[0], 0, 1, 0.75, 1.35))
        col = n.math("ADD", n.math("DIVIDE", a, wide), n.math("MULTIPLY", jump.outputs[0], 7.0))
        own = n.t.nodes.new("ShaderNodeTexWhiteNoise")
        n.put(own.inputs[0], n.node("CombineXYZ", n.math("FLOOR", col), line, 0.0).outputs[0])
        u, v = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", col), 0.5)), n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", row), 0.5))
        edge = n.math("MINIMUM", n.math("MULTIPLY", n.math("SUBTRACT", 0.5, u), size[0]), n.math("MULTIPLY", n.math("SUBTRACT", 0.5, v), size[1]))
        edge = n.math("ADD", edge, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(side, 7.0, 6, 0.75), 0.5), 0.07))
        fine, stain = n.noise(n.where(), 11.0, 6, 0.72), n.noise(n.where(), 0.5, 5, 0.65)
        c = n.times(S.lin(*colour), n.span(own.outputs[0], 0, 1, 0.62, 1.3))
        c = n.times(n.times(c, n.span(fine, 0.3, 0.7, 0.62, 1.28)), n.span(stain, 0.3, 0.7, 0.66, 1.2))
        c = n.times(c, n.span(edge, 0.002, 0.03, 0.16, 1.0))
        n.bump(n.math("ADD", n.math("MULTIPLY", n.math("POWER", n.span(edge, 0.0, 0.08, 0.0, 1.0), 0.6), 1.0), n.math("MULTIPLY", fine, 0.75 * worn)), 1.0, 0.07)
        return n.done(c)
    return Q._once(name, make)


def sheet(points, material, name="sheet"):
    """A flat face through the points, its "side" metres along it and up."""
    p = [Vector(q) for q in points]
    n = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
    along = Vector((0, 0, 1)).cross(n)
    along = along.normalized() if along.length > 1e-3 else Vector((1, 0, 0))
    up = n.cross(along)
    return M.put(p, [tuple(range(len(p)))], material, name, points={"side": [(q.dot(along), q.dot(up), 0) for q in p]})


def spire(at_, r, h, base, roof, stone, drop=0.0, ball=True):
    """A little round turret under a tall pointed roof; base is its shaft's height under the roof, drop the corbel under it."""
    parts = []
    if base:
        parts.append(M.turned(([(0.02, -base - drop), (r * 0.5, -base - drop * 0.6), (r * 0.86, -base - drop * 0.12)] if drop else []) + [(r * 0.9, -base), (r * 0.9, -0.05)], stone, 28, "shaft", False))
        parts[-1].data.attributes["side"].data.foreach_set("vector", np.array([(math.tau * r * k, z, 0) for z in ([-base - drop, -base - drop * 0.6, -base - drop * 0.12] if drop else []) + [-base, -0.05] for k in np.linspace(0, 1, 29)], np.float32).ravel())
    cone = [(r * 1.22, 0.0), (r * 1.18, 0.03), (r * 0.82, h * 0.2), (r * 0.5, h * 0.45), (r * 0.22, h * 0.76), (0.0, h)]
    parts.append(M.turned([(0.0, 0.0)] + cone, roof, 28, "cone"))
    if ball:
        parts.append(M.turned([(0.02, h * 0.95), (0.05, h * 0.98), (0.02, h * 1.01), (0.0, h * 1.1)], roof, 10, "tip"))
    for o in parts:
        o.location = at_
    return parts


def pinnacle(at_, w, h, stone):
    """A square little pillar with a steep four-sided point."""
    M.box(Vector(at_) + Vector((0, 0, h * 0.2)), (w, w, h * 0.4), stone)
    M.box(Vector(at_) + Vector((0, 0, h * 0.42)), (w * 1.3, w * 1.3, h * 0.05), stone)
    o = M.turned([(w * 0.62, 0), (w * 0.3, h * 0.24), (0.0, h * 0.58)], stone, 4, "point", False)
    o.location, o.rotation_euler = Vector(at_) + Vector((0, 0, h * 0.44)), (0, 0, math.pi / 4)


def flag(cam, foot, top, d, wide, high, seed, flip=False):
    """A pole and its flag of red and white quarters, blown to the left."""
    a, b = on(cam, *foot, d), on(cam, *top, d)
    t = V.Parts()
    t.tube("pole", [a, b], 0.03 * d / 16, 8)
    t.done({"pole": Q.simple((150, 120, 84), 0.7, 0.3, "m_pole", 0.2)}, Matrix.Identity(4), {})
    m = d / F
    cols, rows = 24, 8
    red, white = Q.simple((226, 62, 26), 0.85, 0.1, "m_flagred", 0.12, 6), Q.simple((238, 234, 224), 0.85, 0.1, "m_flagwhite", 0.1, 6)
    grid = lambda i, j: b + Vector((-wide * m * i / cols, 0.12 * math.sin(6.2 * i / cols + seed) * m * 14 * i / cols, -high * m * (0.06 + j / rows) - m * (6.0 * (i / cols) ** 1.3 + 1.8 * math.sin(5.4 * i / cols + seed)) * wide / 45))  # noqa: E731
    for mat, side in ((red, 0), (white, 1)):
        faces, verts = [], []
        for i in range(cols):
            for j in range(rows):
                if ((i < cols / 2) == (j < rows / 2)) == (side == 0):
                    k = len(verts)
                    verts += [grid(i, j), grid(i + 1, j), grid(i + 1, j + 1), grid(i, j + 1)]
                    faces.append((k, k + 1, k + 2, k + 3))
        o = M.put(verts, faces, mat, "flag")
        o.modifiers.new("weld", "WELD").merge_threshold = 1e-4
        o.data.shade_smooth()


def castle():
    cam = eye(400, 1.0)
    day(cam, 0.02, 0.78, tone=(0.42, 0.62, 0.86), haze=(150, 178, 206), haze_height=0.14, haze_most=0.35, light=0.55, low=(150, 180, 214), high=(48, 92, 160))
    M.sun(226, 44, 4.6, (255, 244, 222), 0.6)
    P = lambda px, py, d: on(cam, px, py, d)  # noqa: E731
    stone, pale = masonry("m_castle", (150, 148, 138)), masonry("m_castlepale", (196, 194, 180), (0.5, 0.26))
    small, trim = masonry("m_castlesmall", (142, 140, 130), (0.42, 0.2)), Q.simple((206, 202, 188), 0.9, 0.12, "m_castletrim", 0.35, 9, 0.7)
    slate, lead = Q.stone((44, 44, 42), (0.26, 0.13), 0.008, "m_castleslate", 0.3), Q.simple((70, 70, 66), 0.65, 0.3, "m_castlelead", 0.45, 3, 0.4)
    gloom = pane("m_castleglass", (52, 74, 104))
    # The grass and the old wall that goes right across behind it.
    flat = lambda x, y: 0.05 * M.rumple(x, y, 2.2, 3)  # noqa: E731
    M.terrain(-16, 16, 2.0, 22.0, 0.07, flat, T.turf("m_castleturf", (22, 44, 12), (88, 118, 40), (130, 116, 84), 0.5))
    T.grass(cam, (0.93, 1.02), 260000, 0.085, 3, flat, None, (20, 48, 10), (110, 146, 46), "m_castleblade", 30.0)
    d0 = 12.8

    def wall(x0, x1, tops, d, material, thick=1.0, crenels=0.0):
        a, b = P(x0, 400, d), P(x1, 400, d)
        return M.straight_wall((a.x, d + thick / 2), (b.x, d + thick / 2), -0.4, [((x - x0) / (x1 - x0), P(x, y, d).z) for x, y in tops], material, thick, crenels)
    wall(-30, 180, ((-30, 268), (180, 268)), d0 + 1.2, stone)
    wall(84, 200, ((84, 208), (200, 208)), d0 + 2.4, stone, 1.0, 0.42)
    wall(262, 680, ((262, 236), (384, 236), (386, 232), (680, 230)), d0, stone)
    # Its two bastions, their rims lit.
    for px, half, top, d in ((330, 52, 193, 14.6), (371, 33, 234, 12.9), (156, 24, 212, 15.0), (158, 20, 252, 13.8)):
        p = P(px, 400, d)
        z = P(px, top, d).z
        r = half / F * d
        o = M.round_tower((p.x, d + r * 0.5, -0.4), r, z + 0.4, stone, 0, 0.05, 0.12, r * 0.4)
        rim = M.turned([(r * 1.08, z - 0.14), (r * 1.14, z - 0.1), (r * 1.14, z + 0.04), (0.0, z + 0.05)], pale, 48, "rim", False)
        rim.data.attributes["side"].data.foreach_set("vector", np.array([(math.tau * r * k * (h > -9), h, 0) for h in (-0.14, -0.1, 0.12, r) for k in np.linspace(0, 1, 49)], np.float32).ravel())
        rim.location = (p.x, d + r * 0.5, 0)
    # Merlons left standing on the nearest one.
    for px, w in ((282, 22), (314, 30), (352, 34)):
        a = P(px, 200, 14.0)
        M.soft(sided(M.box((a.x, 14.2, a.z), (w / F * 14, 0.6, 15 / F * 14), pale), a.x), 0.03)
    # Buttresses.
    for px, w, top in ((437, 16, 238), (548, 20, 236), (333, 10, 262)):
        a, z = P(px, 400, d0), P(px, top, d0).z
        M.straight_wall((a.x - w / 2 / F * d0, d0 - 0.1), (a.x + w / 2 / F * d0, d0 - 0.1), -0.4, [(0, z), (1, z)], stone, 0.7)
    # The keep: its corner towards us, the front to the left with the great dormer, the gable to the right.
    foot = 262
    L, C, Rr = (203, 18.6), (301, 16.4), (386, 17.6)
    down = lambda px, d: P(px, foot, d)  # noqa: E731
    plumb = lambda px, d, row: Vector((P(px, 200, d).x, d, P(px, row, d).z))  # noqa: E731
    sheet([plumb(L[0], L[1], foot), plumb(C[0], C[1], foot), plumb(C[0], C[1], 96), plumb(L[0], L[1], 110)], stone, "keep")
    c2, r2 = plumb(C[0], C[1], 100), plumb(Rr[0], Rr[1], 100)
    lo, hi = C[1], Rr[1] + 1
    for _ in range(40):                                    # the gable's top is over the wall between its two corners
        mid = (lo + hi) / 2
        q = P(312, -16, mid)
        lo, hi = (mid, hi) if (r2 - c2).to_2d().cross((q - c2).to_2d()) < 0 else (lo, mid)
    apex = P(312, -16, lo)
    sheet([plumb(C[0], C[1], foot), plumb(Rr[0], Rr[1], foot), plumb(Rr[0], Rr[1], 112), apex, plumb(C[0], C[1], 96)], stone, "gable")
    q0, q1 = plumb(L[0] - 4, L[1], 113), plumb(C[0] - 2, C[1] - 0.25, 100)
    sheet([q0, q1, apex + Vector((0, -0.2, 0.1))], slate, "keeproof")
    t = V.Parts()
    t.tube("lead", [plumb(Rr[0] + 1, Rr[1] - 0.1, 110), apex + Vector((0.05, -0.15, 0.12))], 0.09, 8)
    t.tube("lead", [q1, apex + Vector((0, -0.15, 0.12))], 0.05, 8)
    t.done({"lead": lead}, Matrix.Identity(4), {})
    f = Front((plumb(*L, 100).x, L[1]), (plumb(*C, 100) - plumb(*L, 100)).to_2d(), Vector(((plumb(*C, 100) - plumb(*L, 100)).y, -(plumb(*C, 100) - plumb(*L, 100)).x)))
    long = (plumb(*C, 100) - plumb(*L, 100)).to_2d().length
    dormer(f, long * 0.735, P(275, 131, 17.1).z, 34 / F * 17.0 * 1.28, P(275, 66, 17.1).z - P(275, 131, 17.1).z, stone, trim, gloom, P(275, 22, 17.0).z)
    # The low block at its left with its holes, the dark roof over it.
    a, b = 147, 206
    e = 19.4
    sheet([plumb(a, e, 168), plumb(b, e - 0.4, 170), plumb(b, e - 0.4, 112), plumb(a, e, 129)], small, "block")
    sheet([plumb(a + 3, e + 0.2, 176), plumb(b, e, 176), plumb(b, e - 0.4, 166), plumb(a, e, 166)], stone, "corbel")
    sheet([plumb(a, e, 168), plumb(a, e, 129), plumb(a + 1, e + 3, 131), plumb(a + 1, e + 3, 168)], small, "blockside")
    sheet([plumb(a - 2, e - 0.1, 130), plumb(b, e - 0.5, 113), plumb(204, e + 1.6, 86)], slate, "blockroof")
    for px in (159, 170, 181):
        q = plumb(px, e - 0.14, 139 - (px - 159) * 0.1)
        M.box(q, (0.17, 0.3, 0.2), Q.simple((8, 8, 8), 1.0, 0.0, "m_hole", 0.0))
    # The pointed turrets.
    m = 15.9 / F
    spire(plumb(211, 15.9, 98), 13 * m, (98 - 38) * m * 1.0, 62 * m, lead, stone, 16 * m)
    spire(plumb(202, 19.6, 92), 3.5 * m, 22 * m, 6 * m, lead, stone)
    m = 15.6 / F
    spire(plumb(360, 15.6, 70), 17 * m, 74 * m, 118 * m, lead, small, 24 * m)
    # The great round tower, its corbelled crown.
    d = 20.5
    m = d / F
    p, r = plumb(381, d, 262), 23 * m
    top = plumb(381, d, 25).z
    M.round_tower((p.x, d, p.z), r, top - p.z, small, 0, 0.0, 0.0)
    crown = M.turned([(r, -0.5), (r * 1.06, -0.3), (r * 1.3, 0.1), (r * 1.3, 1.5)], small, 48, "crown", False)
    crown.data.attributes["side"].data.foreach_set("vector", np.array([(math.tau * r * k, z, 0) for z in (-0.5, -0.3, 0.1, 1.5) for k in np.linspace(0, 1, 49)], np.float32).ravel())
    crown.location = (p.x, d, top)
    for k in range(18):
        q = math.tau * k / 18
        o = M.turned([(0.0, -0.42), (0.1, -0.3), (0.15, 0.0), (0.15, 0.16)], trim, 10, "corbel")
        o.location = (p.x + math.cos(q) * r * 1.16, d + math.sin(q) * r * 1.16, top)
    for px in (353, 365, 393):       # its thin shafts
        q = P(px, 200, d - 0.2)
        o = M.turned([(0.09, 0), (0.09, top - p.z)], Q.simple((120, 118, 108), 0.9, 0.1, "m_castleshaft", 0.4, 7, 0.6), 12, "shaft")
        o.location = (q.x, d - math.sqrt(max(0.01, (r * 1.02) ** 2 - (q.x - p.x) ** 2)), p.z)
    spire(plumb(331, 21.5, 18), 5 * m, 18 * m, 20 * m, trim, small)
    # The wing at the right, its slate roof, the pierced parapet with its points.
    d = 16.2
    a, b = plumb(398, d, 262), plumb(690, d, 262)
    M.straight_wall((a.x, d + 0.4), (b.x, d + 0.4), a.z, [(0, plumb(398, d, 152).z), ((531 - 398) / 292, plumb(531, d, 139).z), ((590 - 398) / 292, plumb(590, d, 133).z), ((594 - 398) / 292, plumb(594, d, 140).z), ((600 - 398) / 292, plumb(600, d, 148).z), (1, plumb(690, d, 166).z)], stone, 0.8)
    t = V.Parts()
    t.tube("trim", [plumb(398, d - 0.05, 151), plumb(531, d - 0.05, 138), plumb(592, d - 0.05, 132)], 0.07, 8)
    t.done({"trim": trim}, Matrix.Identity(4), {})
    sheet([plumb(400, d + 0.5, 153), plumb(596, d + 0.5, 135), plumb(519, d + 4, 91), plumb(405, d + 4, 108)], Q.stone((84, 82, 74), (0.24, 0.12), 0.008, "m_wingslate", 0.3), "wingroof")
    m = d / F
    for px, row, h in ((438, 147, 32), (481, 142, 30), (540, 137, 32), (588, 134, 28), (627, 152, 20)):
        pinnacle(plumb(px, d - 0.1, row), 6.5 * m, h * m, trim)
    # The ruined window at the far right.
    w0 = plumb(612, d - 0.45, 216)
    arch = [(-0.27, 0), (-0.27, 0.62), (-0.2, 0.9), (0, 1.22), (0.2, 0.9), (0.27, 0.62), (0.27, 0)]
    M.put([w0 + Vector((x, 0, z)) for x, z in arch], [tuple(range(7))], Q.simple((60, 92, 132), 0.9, 0.0, "m_through", 0.3, 2, 0, 1.0, 0.35), "opening")
    t = V.Parts()
    t.tube("trim", [w0 + Vector((x * 1.25, -0.05, z * 1.04)) for x, z in arch], 0.1, 8)
    t.box("trim", w0 + Vector((0, -0.05, -0.08)), (0.95, 0.4, 0.16))
    t.done({"trim": trim}, Matrix.Identity(4), {})
    for px, row, w, h in ((603, 156, 20, 14), (624, 160, 18, 16), (640, 172, 16, 18), (585, 146, 14, 10)):
        q = plumb(px, d - 0.2, row)
        M.soft(sided(M.box(q, (w * m, 0.7, h * m), pale, 0.05), q.x), 0.04)
    # The slender spire on the wing's roof.
    d = 18.4
    m = d / F
    q = plumb(482, d, 104)
    for px in range(6):
        c = M.turned([(1.0 * m, 0), (1.0 * m, 24 * m)], lead, 8, "post")
        c.location = q + Vector((7.5 * m * math.cos(math.tau * px / 6 + 0.3), 7.5 * m * math.sin(math.tau * px / 6 + 0.3), 18 * m))
    for r0, r1, z0, z1 in ((10.5, 8.5, 0, 17), (9.5, 9.5, 17, 19), (9.5, 9.5, 41, 44)):
        c = M.turned([(0, z0 * m), (r0 * m, z0 * m), (r1 * m, z1 * m), (0, z1 * m)], lead, 6, "drum", False)
        c.location = q
    c = M.turned([(0, 44 * m), (10 * m, 44 * m), (0.0, 96 * m)], lead, 6, "point", False)
    c.location = q
    spire(plumb(427, d, 107), 4 * m, 15 * m, 0, lead, stone)
    # The far turret at the left.
    d = 24.0
    m = d / F
    spire(plumb(33, d, 241), 23 * m, 34 * m, 60 * m, lead, stone)
    spire(plumb(133, 17.0, 203), 13 * 17 / F, 20 * 17 / F, 12 * 17 / F, lead, stone)
    for foot_, top_, d, wide, high, seed in (((35, 208), (34, 162), 24.0, 23, 11, 0.4), ((133, 187), (132, 134), 17.0, 37, 14, 1.1), ((201, 88), (201, 31), 19.6, 34, 11, 0.7), ((467, 104), (462, 72), 17.6, 51, 20, 1.6)):
        flag(cam, foot_, top_, d, wide, high, seed)
    # The trees before the wall.
    leaves, trunk = T.leaf((20, 60, 12), (84, 136, 34), "m_tree3", 0.36), T.bark((104, 82, 58), "m_bark3")
    for px, row, top_, fork, left, right, seed, foot_, much, size in ((505, 480, 100, 338, 326, 656, 41, 0.17, 15, 0.09), (43, 456, 224, 370, -40, 140, 42, 0.13, 14, 0.1)):
        p = at(cam, px, row)
        m = p.y / F
        high, wide, split = P(px, top_, p.y).z, (right - left) / 2 * m, P(px, fork, p.y).z
        T.tree((p.x, p.y, -0.05), high, split, (wide, wide * 0.8, (high - split) * 0.52), foot_, seed, much, size, leaves, trunk, 20, 1700, lean=((left + right) / 2 * m - px * m, 0), low=-0.98, spread=0.045 * wide, thin=0.45)
    return cam


def dormer(f, s, z, w, h, stone, trim, glass, tip):
    """The keep's great window: two lights under a cross bar, a stepped gable over it, a pinnacle at each side."""
    f.box(s, z - 0.12, w + 0.42, h + 0.3, 0.16, 0.7, stone)
    f.box(s, z, w * 0.72, h, 0.175, 0.03, glass)
    for x, a, b, wide in ((0, 0, h, 0.09), (-w * 0.38, -0.05, h + 0.05, 0.13), (w * 0.38, -0.05, h + 0.05, 0.13)):
        f.box(s + x, z + a, wide, b - a, 0.26, 0.16, trim)
    for y, a in ((-0.1, 0.12), (h * 0.62, 0.09), (h, 0.14)):
        f.box(s, z + y, w * 0.86, a, 0.29, 0.2, trim)
    up = z + h + 0.12
    left = tip - up
    prof = [(-w * 0.44, 0), (-w * 0.36, left * 0.12), (-w * 0.25, left * 0.52), (w * 0.25, left * 0.52), (w * 0.36, left * 0.12), (w * 0.44, 0)]
    verts = [f.at(s + x, o, up + y) for o in (0.24, -0.9) for x, y in prof]
    M.put(verts, [tuple(range(6)), tuple(range(11, 5, -1))] + [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)], trim, "gable")
    f.box(s, up + left * 0.5, w * 0.66, left * 0.07, 0.3, 0.4, trim)
    for x, y, k in ((0, 0.55, 0.62), (-0.2, 0.55, 0.36), (0.2, 0.55, 0.36)):
        pinnacle(f.at(s + x * w, 0.1, up + left * y), 0.13, left * k, trim)
    for x in (-w * 0.66, w * 0.66):
        f.box(s + x, z - 0.5, w * 0.24, h + 0.75, 0.24, 0.5, stone)
        f.box(s + x, z + h + 0.18, w * 0.32, 0.09, 0.28, 0.56, trim)
        pinnacle(f.at(s + x, 0.02, z + h + 0.26), w * 0.2, left * 0.86, trim)


def staff(cam, o, rest, eyes, yaw):
    """The man's staff, through his right hand: a red-brown stick, a gilt lion's head on it."""
    hand = (116, 452)
    mat = np.array(cam.rotation_euler.to_matrix())
    v = (rest - np.array(cam.location)) @ mat
    px, py = W / 2 + v[:, 0] / -v[:, 2] * F, H / 2 - v[:, 1] / -v[:, 2] * F
    near = np.hypot(px - hand[0], py - hand[1]) < 9
    d = float(np.median(rest[near][:, 1])) if near.any() else float(eyes.y)
    a, b, c = on(cam, 126, 500, d + 0.02), on(cam, 74, 318, d - 0.1), on(cam, 57, 274, d - 0.12)
    gilt = Q.metal((226, 180, 74), 0.3, "m_staffgilt", 0.3, 30)
    t = V.Parts()
    way = (b - a).normalized()
    t.tube("wood", [a, b], 0.0165, 14)
    t.tube("gilt", [b - way * 0.13, b - way * 0.126, b - way * 0.115, b - way * 0.02, b, b + way * 0.012, b + way * 0.02], [0.018, 0.024, 0.02, 0.021, 0.028, 0.028, 0.02], 18)
    t.done({"wood": Q.simple((86, 30, 28), 0.4, 0.5, "m_staff", 0.3, 9), "gilt": gilt}, Matrix.Identity(4), {})
    lion_head((b + c) / 2 + way * 0.012, way, 0.052, gilt)


def lion_head(at_, up, r, gilt):
    """A gilt lion's head for a knob, r half its width, looking at us and a little to the left."""
    rng = np.random.default_rng(3)
    parts = []

    def ball(p, q):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=p)
        o = bpy.context.object
        o.scale = q if isinstance(q, tuple) else (q, q, q)
        parts.append(o)
    ball((0, 0, 0.1), (0.86, 0.82, 1.0))
    ball((0, -0.62, 0.02), (0.44, 0.42, 0.34))
    ball((0, -0.86, 0.14), (0.17, 0.16, 0.12))
    ball((0, -0.66, -0.3), (0.32, 0.3, 0.16))
    for s in (-1, 1):
        ball((s * 0.2, -0.86, -0.03), (0.22, 0.17, 0.17))
        ball((s * 0.34, -0.68, 0.46), (0.24, 0.16, 0.13))
        ball((s * 0.34, -0.76, 0.32), 0.09)
        ball((s * 0.68, -0.2, 0.86), (0.2, 0.12, 0.22))
    for k in range(90):
        a, z = rng.uniform(-0.2 * math.pi, 1.2 * math.pi), rng.uniform(-0.95, 1.05)
        w = 0.95 - 0.3 * abs(z)
        ball((w * math.cos(a), w * math.sin(a) * 0.9, z), (0.15, 0.15, 0.32))
    o = M.joined(parts, "lion_head")
    o.data.materials.clear()
    o.data.materials.append(gilt)
    m = o.modifiers.new("one", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", 0.045, True
    m = o.modifiers.new("soft", "SMOOTH")
    m.iterations, m.factor = 3, 0.5
    tilt = Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4()
    o.matrix_world = Matrix.Translation(at_) @ tilt @ Matrix.Rotation(math.radians(-24), 4, "Z") @ Matrix.Scale(r, 4)
    return o


# What a man holds or stands beside, set when he is in his place.
WITH = {3: staff}
SETS = {1: townhouse, 2: quay, 3: castle, 4: garden, 5: harbor, 6: court, 7: hall}
