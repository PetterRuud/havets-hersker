"""The battle's low-poly fort of 2026-12-11. The game's is fort_view.py's since 2026-12-29; this is kept because the
boards' drawings (tools/comfyui/boards_art/art_render.py) borrow its builders and stone.

The port's fort in a port battle (BFORTX, assets/battle/fort.png): 8 rows of 6 frames of 92 x 67,
built in code from faceted pieces and lit as the ships are (kit.py), but seen from lower down
(ELEV): the original's fort shows its walls tall, its plan turned so the front wall runs down to the
right (TURN), and it fills its frame from the left edge, growing to the right with its size.

The row is the fort's size, BattleSim.fort_frame: clamp(fort level / 2, 1, 7) - 1. As the original's:
rows 0 and 1 a palisade of stakes round a tall timber blockhouse, rows 2 to 5 a grey stone castle
growing (curtain walls, round corner towers, a keep under a red roof at the back, more halls inside
as it grows), row 6 a great pale fortress whose towers have gilt tops. Row 7 holds one frame, the
port given up: its houses and church on their green, without a fort (the town's Tripo models,
tools/comfyui/town/tripo/). The column is the damage (under 20, 35, 50, 65, 80 and above: frames 0
to 5): roofs holed, walls breached into rubble, tower tops broken, then the roofs on fire and burnt
out, the stone blackened. Each breakable piece has its own threshold, so the damage only ever grows
along a row.

Each row is scaled and moved so its outline fills the original's (fort_fit.json, measured
from a quick render made with `fit`).

    Blender -b -P render_fort.py -- OUT_DIR [samples=N] [fit]

writes OUT_DIR/fort.png and its shadow and interleaved twins.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FIT = json.load(open(os.path.join(HERE, "fit.json")))
FRAME = (92, 67)
ELEV = 36.0
TURN = math.radians(-31)
ANCHOR = (46.0, 40.0)
FIT_SHRINK = 0.7

STONE = (124, 120, 114)
WHITE_STONE = (196, 190, 176)
DARK_STONE = (86, 82, 78)
ROOF = (164, 58, 42)
GOLD = (214, 172, 72)
TIMBER = (96, 64, 38)
STAKE = (112, 74, 40)
PLASTER = (206, 192, 164)
GROUND = (82, 74, 58)
CHAR = (30, 26, 24)
GREEN = (70, 100, 46)
GRASS = (88, 116, 54)
FLAME = (255, 146, 34)
FLAME_CORE = (255, 228, 130)
SMOKE = (70, 66, 62)

_mats = {}


def mat(rgb, rough=0.85, metal=0.0, scorch=0.0, bricks=False):
    """A material for a colour, darkened by scorch (0..1) towards soot; bricks lays courses of
    stone over it (in the piece's own x+y and z, so they follow every wall)."""
    rgb = tuple(int(c * (1 - scorch) + CHAR[i] * scorch) for i, c in enumerate(rgb))
    key = (rgb, rough, metal, bricks)
    if key in _mats:
        return _mats[key]
    m = kit.flat("m%d" % len(_mats), kit.srgb(*rgb), rough=rough, metal=metal)
    if bricks:
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        add = nt.nodes.new("ShaderNodeMath")
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        nt.links.new(sep.outputs["X"], add.inputs[0])
        nt.links.new(sep.outputs["Y"], add.inputs[1])
        nt.links.new(add.outputs[0], comb.inputs["X"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
        nt.links.new(comb.outputs[0], brick.inputs["Vector"])
        light = tuple(min(255, int(c * 1.1)) for c in rgb)
        dark = tuple(int(c * 0.86) for c in rgb)
        mortar = tuple(int(c * 0.58) for c in rgb)
        brick.inputs["Color1"].default_value = kit.srgb(*light)
        brick.inputs["Color2"].default_value = kit.srgb(*dark)
        brick.inputs["Mortar"].default_value = kit.srgb(*mortar)
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Mortar Size"].default_value = 0.03
        brick.inputs["Brick Width"].default_value = 0.44
        brick.inputs["Row Height"].default_value = 0.2
        brick.inputs["Bias"].default_value = 0.0
        nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    _mats[key] = m
    return m


def unlit(rgb, alpha=1.0):
    key = ("unlit", rgb, alpha)
    if key not in _mats:
        _mats[key] = kit.unlit("u%d" % len(_mats), kit.srgb(*rgb), alpha)
    return _mats[key]


class Frame:
    """Collects one frame's pieces about its own origin, then moves them all into the sheet."""

    def __init__(self, sheet, col, row, fit):
        self.sheet, self.col, self.row = sheet, col, row
        self.fit = fit
        self.parts = []

    def add(self, obj):
        self.parts.append(obj)
        return obj

    def place(self):
        bpy.context.view_layer.update()
        k, sx, sy = self.fit
        at = self.sheet.anchor(self.col, self.row, (ANCHOR[0] + sx, ANCHOR[1] + sy))
        m = Matrix.Translation(at) @ Matrix.Rotation(TURN, 4, "Z") @ Matrix.Scale(k, 4)
        for o in self.parts:
            o.matrix_world = m @ o.matrix_world
            o["cell"] = [self.col, self.row]


def box(fr, size, rgb, at, yaw=0.0, scorch=0.0, rough=0.85, bricks=False, material=None):
    o = kit.box("b", size, material or mat(rgb, rough, scorch=scorch, bricks=bricks))
    o.location = (at[0], at[1], at[2] + size[2] / 2)
    o.rotation_euler = (0, 0, yaw)
    return fr.add(o)


def prism_roof(fr, length, width, height, rgb, at, yaw=0.0, scorch=0.0):
    """A pitched roof: its ridge along x at height above `at`, eaves a little past the walls."""
    l, w = length / 2 + 0.08, width / 2 + 0.1
    verts = [(-l, -w, 0), (l, -w, 0), (l, w, 0), (-l, w, 0), (-l, 0, height), (l, 0, height)]
    faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    o = kit.mesh_object("roof", verts, faces, mat(rgb, 0.8, scorch=scorch))
    o.location = at
    o.rotation_euler = (0, 0, yaw)
    return fr.add(o)


def cone(fr, r, h, rgb, at, verts=8, scorch=0.0, r2=0.0, metal=0.0, rough=0.8, bricks=False):
    o = kit.cylinder("c", r, h, mat(rgb, rough, metal, scorch, bricks), verts=verts, radius2=r2)
    o.location = (at[0], at[1], at[2] + h / 2)
    return fr.add(o)


def rubble(fr, rnd, at, spread, n, rgb, scorch):
    for _ in range(n):
        r = rnd.uniform(0.1, 0.24)
        o = kit.lowpoly_blob("rubble", r, mat(rgb, scorch=scorch), seed=rnd.randint(0, 9999), subdiv=1,
                             squash=(1, 1, 0.6), jitter=0.3)
        o.location = (at[0] + rnd.uniform(-spread, spread), at[1] + rnd.uniform(-spread * 0.5, spread * 0.5), r * 0.3)
        fr.add(o)


def fire(fr, rnd, at, size, smoke=False):
    """Flames licking up from `at` (a roof or the rubble); smoke over them only when asked (the
    original's burning fort shows fire alone, and stacked puffs read as chimneys at this size)."""
    for j in range(7):
        h = rnd.uniform(0.35, 0.7) * size
        core = j % 2 == 0
        c = kit.cylinder("flame", rnd.uniform(0.1, 0.17) * size, h, unlit(FLAME_CORE if core else FLAME), verts=5,
                         radius2=0.01)
        c.location = (at[0] + rnd.uniform(-0.35, 0.35) * size, at[1] + rnd.uniform(-0.25, 0.25) * size, at[2] + h / 2)
        c.rotation_euler = (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0)
        fr.add(c)
    if smoke:
        for j in range(3):
            r = rnd.uniform(0.25, 0.4) * size
            b = kit.lowpoly_blob("smoke", r, mat(SMOKE, 1.0), seed=rnd.randint(0, 999), subdiv=1, jitter=0.2)
            b.location = (at[0] + 0.15 * j * size, at[1], at[2] + (0.8 + 0.45 * j) * size)
            fr.add(b)


def wall(fr, a, b, height, thick, rgb, damage, th, rnd, scorch, crenel=True):
    """A stretch of curtain wall from a to b with merlons along its top; a merlon or two knocked off
    a step before its threshold th, and past it the wall stands broken, lower and jagged, with its
    stones fallen at its foot."""
    a, b = Vector(a), Vector(b)
    d = b - a
    length = d.length
    yaw = math.atan2(d.y, d.x)
    mid = (a + b) / 2
    if damage >= th:
        for side, frac in ((-1, rnd.uniform(0.25, 0.35)), (1, rnd.uniform(0.2, 0.32))):
            seg = length * frac
            c = mid + d.normalized() * side * (length / 2 - seg / 2)
            box(fr, (seg, thick, height * rnd.uniform(0.45, 0.8)), rgb, (c.x, c.y, 0), yaw, scorch, bricks=True)
        box(fr, (length * 0.4, thick * 0.9, height * 0.18), rgb, (mid.x, mid.y, 0), yaw, scorch, bricks=True)
        rubble(fr, rnd, (mid.x, mid.y), length * 0.3, 7, rgb, scorch)
        return
    box(fr, (length, thick, height), rgb, (mid.x, mid.y, 0), yaw, scorch, bricks=True)
    # The wall-walk's parapet: merlons along the outer edge.
    if crenel:
        n = max(2, int(length / 0.36))
        chipped = damage >= th - 1
        for i in range(n):
            if i % 2 or (chipped and i % 6 == 2):
                continue
            c = a + d * ((i + 0.5) / n)
            out = Vector((-d.y, d.x, 0)).normalized() * thick * 0.35
            box(fr, (length / n * 0.95, thick * 0.32, 0.2), rgb, (c.x - out.x, c.y - out.y, height), yaw, scorch)


def tower(fr, at, r, height, rgb, damage, th, rnd, scorch, top="crenel"):
    """A round tower; top is "crenel" (a ring of merlons), "roof" (a red cone) or "gilt" (an open top
    with a gilt rim and cupola). Past its threshold its top is broken off and fallen."""
    if damage >= th:
        cone(fr, r, height * rnd.uniform(0.5, 0.7), rgb, (at[0], at[1], 0), verts=10, scorch=scorch, r2=r * 0.95,
             bricks=True)
        rubble(fr, rnd, at, r * 1.3, 5, rgb, scorch)
        return
    cone(fr, r, height, rgb, (at[0], at[1], 0), verts=10, scorch=scorch, r2=r, bricks=True)
    if top == "roof":
        cone(fr, r * 1.15, r * 1.6, ROOF, (at[0], at[1], height), verts=10, scorch=scorch)
    elif top == "gilt":
        cone(fr, r * 1.1, 0.16, GOLD, (at[0], at[1], height), verts=10, scorch=scorch, r2=r * 1.1, metal=0.6, rough=0.35)
        dome = kit.lowpoly_blob("dome", r * 0.7, mat(GOLD, 0.35, 0.6, scorch), seed=1, subdiv=1, squash=(1, 1, 0.8),
                                jitter=0.0)
        dome.location = (at[0], at[1], height + 0.16 + r * 0.2)
        fr.add(dome)
        cone(fr, 0.04, r * 0.8, GOLD, (at[0], at[1], height + 0.16 + r * 0.7), verts=4, metal=0.6, rough=0.35)
    else:
        cone(fr, r * 1.06, 0.1, rgb, (at[0], at[1], height), verts=10, scorch=scorch, r2=r * 1.06)
        for i in range(8):
            t = 2 * math.pi * i / 8
            box(fr, (0.2, 0.16, 0.2), rgb, (at[0] + math.cos(t) * r * 0.92, at[1] + math.sin(t) * r * 0.92, height + 0.1), t,
                scorch)


def building(fr, at, size, wall_rgb, damage, th_hole, th_burn, rnd, scorch, yaw=0.0, roof_h=None, roof_rgb=ROOF,
             bricks=False):
    """A house, hall or keep: walls and a pitched red roof with windows; holed past th_hole (a dark
    gap torn in the roof), burning past th_burn (the roof charred, flames out of it) and burnt out a
    step later (the roof gone but for charred rafters, a glow inside, the walls sooted)."""
    l, w, h = size
    burning = damage >= th_burn
    burnt = damage >= th_burn + 1
    sc = min(0.6, scorch + (0.12 if burning else 0.0) + (0.1 if burnt else 0.0))
    box(fr, (l, w, h), wall_rgb, (at[0], at[1], 0), yaw, sc, bricks=bricks)
    # Windows: dark slits on the long sides.
    cy, sy = math.cos(yaw), math.sin(yaw)
    nwin = max(1, int(l / 0.42))
    for side in (-1, 1):
        for i in range(nwin):
            u = -l / 2 + l * (i + 0.5) / nwin
            for z in ([h * 0.55] if h < 1.4 else [h * 0.35, h * 0.72]):
                px = at[0] + cy * u - sy * side * (w / 2 + 0.005)
                py = at[1] + sy * u + cy * side * (w / 2 + 0.005)
                box(fr, (0.1, 0.02, 0.17), CHAR, (px, py, z - 0.085), yaw, 0)
    rh = roof_h if roof_h is not None else w * 0.6
    top = (at[0], at[1], h)
    if burnt:
        glow = box(fr, (l * 0.9, w * 0.88, 0.03), FLAME, top, yaw, material=unlit(FLAME))
        for i in range(4):
            x = -l / 2 + l * (i + 0.5) / 4
            c = Vector((math.cos(yaw) * x, math.sin(yaw) * x, 0)) + Vector(top)
            r = box(fr, (0.07, w * 0.95, 0.07), CHAR, (c.x, c.y, h + rh * 0.35), yaw, 0)
            r.rotation_euler = (rnd.uniform(-0.3, 0.3), 0, yaw)
        fire(fr, rnd, (at[0], at[1], h), max(0.8, min(l, w) * 0.9))
        return
    prism_roof(fr, l, w, rh, (70, 40, 30) if burning else roof_rgb, top, yaw, scorch)
    if damage >= th_hole:
        box(fr, (l * 0.5, w * 0.55, 0.06), CHAR, (at[0] + cy * l * 0.12, at[1] + sy * l * 0.12, h + rh * 0.4), yaw)
    if burning:
        fire(fr, rnd, (at[0] + cy * l * 0.12, at[1] + sy * l * 0.12, h + rh * 0.4), max(0.7, min(l, w) * 0.8))


# --- The forts ------------------------------------------------------------------------------------

def stockade(fr, damage, size, rnd):
    """Rows 0 and 1: a tall palisade of close-set sharpened stakes round a timber blockhouse of three
    storeys, a watchtower on stilts at a corner."""
    w, d = (4.2, 3.4) if size == 0 else (4.5, 3.6)
    scorch = 0.06 * damage
    box(fr, (w * 0.96, d * 0.96, 0.03), GROUND, (0, 0, 0), 0, scorch * 0.5)
    pts = []
    perim = 2 * (w + d)
    n = int(perim / 0.2)
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        k = 1.0 / max(abs(c) ** 4 + abs(s) ** 4, 1e-6) ** 0.25
        pts.append((c * k * w / 2, s * k * d / 2, t))
    ths = random.Random(77 + size)
    gaps = [(ths.uniform(0, 2 * math.pi), ths.uniform(1.0, 5.6)) for _ in range(3 + size)]
    for i, (x, y, t) in enumerate(pts):
        hit = any(damage >= th and abs(((t - c + math.pi) % (2 * math.pi)) - math.pi) < 0.32 for c, th in gaps)
        h = random.Random(i * 7 + size).uniform(1.25, 1.5)
        if hit:
            if rnd.random() < 0.55:
                box(fr, (h * 0.9, 0.18, 0.15), STAKE, (x * 1.06, y * 1.06, 0), t + rnd.uniform(-0.6, 0.6), scorch + 0.25)
            continue
        box(fr, (0.21, 0.21, h), STAKE, (x, y, 0), t, scorch)
        cone(fr, 0.13, 0.25, STAKE, (x, y, h), verts=4, scorch=scorch)
    # The gate: two posts and a lintel in the front.
    for side in (-0.5, 0.5):
        box(fr, (0.25, 0.25, 1.8), TIMBER, (side + 0.4, -d / 2, 0), 0, scorch)
    box(fr, (1.3, 0.25, 0.2), TIMBER, (0.4, -d / 2, 1.8), 0, scorch)
    # The blockhouse: three storeys, each jutting out over the one below, under a steep roof.
    bw, bd = (1.8, 1.5) if size == 0 else (2.0, 1.6)
    bx, by = -0.35, 0.35
    storeys = [(1.0, 1.1), (1.1, 0.95), (1.18, 0.85)]
    z = 0.0
    for i, (grow, hgt) in enumerate(storeys):
        if damage >= 4.0 + i * 0.5 and i == 2:
            rubble(fr, rnd, (bx, by), 0.8, 5, TIMBER, scorch + 0.3)
            break
        box(fr, (bw * grow, bd * grow, hgt), TIMBER, (bx, by, z), 0, scorch + (0.25 if damage >= 4 else 0))
        for side in (-1, 1):
            for j in range(3):
                box(fr, (0.12, 0.02, 0.2), CHAR, (bx - bw * grow / 2 + bw * grow * (j + 0.5) / 3, by + side * (bd * grow / 2 + 0.01),
                                                   z + hgt * 0.4), 0, 0)
        z += hgt
    else:
        prism_roof(fr, bw * 1.2, bd * 1.2, 0.9, (82, 54, 32), (bx, by, z), 0, scorch)
        if damage >= 2.0:
            box(fr, (bw * 0.4, bd * 0.4, 0.05), CHAR, (bx + 0.2, by, z + 0.4), 0)
    if damage >= 4.0:
        fire(fr, rnd, (bx, by, z * 0.9), 1.1)
    # A long timber hall along the right.
    building(fr, (1.2, -0.3), (1.6, 0.9, 0.75), TIMBER, damage, 2.5, 4.5, rnd, scorch, yaw=math.pi / 2,
             roof_rgb=(92, 60, 36))
    # The watchtower on stilts at the back right.
    x, y = w / 2 - 0.5, d / 2 - 0.5
    broken = damage >= 3.0
    legs = 1.9 if not broken else 0.9
    for dx in (-0.28, 0.28):
        for dy in (-0.28, 0.28):
            box(fr, (0.11, 0.11, legs), TIMBER, (x + dx, y + dy, 0), 0, scorch)
    if not broken:
        box(fr, (0.85, 0.85, 0.4), TIMBER, (x, y, legs), 0, scorch)
        cone(fr, 0.66, 0.5, (82, 54, 32), (x, y, legs + 0.4), verts=4, scorch=scorch)
    else:
        rubble(fr, rnd, (x, y), 0.5, 4, TIMBER, scorch + 0.3)


def castle(fr, damage, size, rnd):
    """Rows 2 to 6: a curtain wall round a court with a round tower at each corner, the keep at the
    back corner and halls inside; growing with size; row 6 in pale stone with gilt-topped towers."""
    white = size == 6
    rgb = WHITE_STONE if white else STONE
    k = size - 2
    w = 3.6 + 1.0 * k
    d = 3.0 + 0.35 * k
    hgt = 1.15 + 0.1 * k
    r = 0.5 + 0.05 * k
    scorch = 0.05 * damage
    ths = random.Random(77 + size)
    box(fr, (w, d, 0.04), GROUND, (0, 0, 0), 0, scorch * 0.6)
    corners = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4):
        a, b = Vector(corners[i]), Vector(corners[(i + 1) % 4])
        dirn = (b - a).normalized()
        a2, b2 = a + dirn * r * 0.8, b - dirn * r * 0.8
        nseg = 2 if (b - a).length < 5 else 3
        for s in range(nseg):
            p, q = a2.lerp(b2, s / nseg), a2.lerp(b2, (s + 1) / nseg)
            th = ths.uniform(1.5, 4.6)
            if i == 0 and s == 0:
                th = 9  # the gate's stretch stands
            wall(fr, p, q, hgt, 0.42, rgb, damage, th, rnd, scorch)
    # The gate in the front wall: a dark arch, a gatehouse for the bigger ones.
    gx = -w / 2 + r + (w - 2 * r) / 4
    box(fr, (0.55, 0.06, 0.75), CHAR, (gx, -d / 2 - 0.23, 0), 0)
    if size >= 4:
        for side in (-0.55, 0.55):
            tower(fr, (gx + side, -d / 2 - 0.05), 0.34, hgt + 0.5, rgb, damage, ths.uniform(3.5, 6.5), rnd, scorch,
                  top="gilt" if white else ("roof" if size >= 5 else "crenel"))
    for i, (x, y) in enumerate(corners):
        tower(fr, (x, y), r, hgt + 0.75 + 0.05 * k, rgb, damage, ths.uniform(2.5, 5.5), rnd, scorch,
              top="gilt" if white else ("roof" if size >= 4 and i % 2 == 1 else "crenel"))
    # The keep: tall, in the back left corner, under a steep red roof.
    kw = 1.4 + 0.1 * k
    building(fr, (-w / 2 + r + kw * 0.55, d / 2 - r - kw * 0.45), (kw, kw * 0.9, 2.3 + 0.15 * k), rgb, damage, 1.7, 3.8, rnd,
             scorch, roof_h=kw * 0.85, bricks=True)
    # Halls inside, more as it grows.
    halls = [((0.35, 0.25), (1.5, 0.85, 0.95), 0.0), ((w * 0.3, -d * 0.12), (1.2, 0.8, 0.85), math.pi / 2),
             ((-0.2, -d * 0.2), (1.3, 0.7, 0.8), 0.0), ((w * 0.32, d * 0.22), (1.0, 0.7, 0.8), 0.0)]
    for j, (at, sz, yaw) in enumerate(halls[:k + (1 if size >= 3 else 0)]):
        building(fr, at, sz, PLASTER if not white else WHITE_STONE, damage, ths.uniform(1.2, 3.2), ths.uniform(3.2, 4.6),
                 rnd, scorch, yaw=yaw)


TOWN = os.path.join(ROOT, "tools", "comfyui", "town", "tripo")
_town_models = {}


def town_model(name):
    """One of the town's Tripo models, joined, standing on z = 0 with its middle at the origin and one
    unit tall; kept hidden and copied."""
    if name not in _town_models:
        obj = kit.import_joined(os.path.join(TOWN, name + ".glb"))
        vs = [v.co for v in obj.data.vertices]
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        mid = (lo + hi) / 2
        obj.data.transform(Matrix.Scale(1.0 / (hi.z - lo.z), 4) @ Matrix.Translation((-mid.x, -mid.y, -lo.z)))
        for p in obj.data.polygons:
            p.use_smooth = False
        kit.hide(obj)
        _town_models[name] = obj
    return _town_models[name]


def town(fr, rnd):
    """Row 7: the port given up, without a fort: its church and houses on their green among trees."""
    # The green: an irregular faceted patch.
    verts, faces = [(0, 0, 0.02)], []
    n = 18
    for i in range(n):
        t = 2 * math.pi * i / n
        k = rnd.uniform(0.85, 1.1)
        verts.append((math.cos(t) * 3.4 * k, math.sin(t) * 2.5 * k, 0.02))
    for i in range(n):
        faces.append((0, 1 + i, 1 + (i + 1) % n))
    fr.add(kit.mesh_object("green", verts, faces, mat(GRASS)))
    spots = [("house_a", -2.0, 0.9, 0.3, 0.95), ("house_b", -0.5, 1.4, 0.0, 1.0), ("house_c", 1.0, 1.1, 0.4, 0.95),
             ("house_a", 2.2, 0.4, 1.6, 0.9), ("house_b", -2.3, -0.5, 1.2, 0.9), ("house_c", 1.4, -0.6, 1.4, 1.0),
             ("house_a", 0.3, -1.3, 0.1, 0.9), ("house_b", -1.2, -1.4, 0.3, 0.85), ("house_c", 2.4, -1.4, 0.0, 0.85)]
    for name, x, y, yaw, s in spots:
        cp = kit.link_copy(town_model(name), (x, y, 0), yaw, s * 1.05)
        fr.add(cp)
    ch = kit.link_copy(town_model("church"), (-0.6, 0.1, 0), math.pi / 2 + 0.2, 2.0)
    fr.add(ch)
    # Trees as faceted lumps of the original's dark green (the town's Tripo tree is a brighter lime).
    for x, y in [(2.9, 1.5), (-3.0, 1.2), (3.0, -0.4), (-2.9, -1.5), (0.6, 2.0), (-0.6, -2.2), (1.5, 2.1)]:
        s = rnd.uniform(0.32, 0.42)
        t = kit.lowpoly_blob("tree", s, mat(GREEN), seed=int(x * 10 + y * 3), subdiv=1, squash=(1, 1, 1.15))
        t.location = (x, y, s * 1.1)
        fr.add(t)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    flags = {a for a in argv[1:] if "=" not in a}
    samples = int(opts.get("samples", 48))
    fitting = "fit" in flags
    os.makedirs(out, exist_ok=True)
    fit_path = os.path.join(HERE, "fort_fit.json")
    fits = json.load(open(fit_path)) if os.path.exists(fit_path) and not fitting else {}
    kit.reset()
    sheet = kit.Sheet(6, 8, FRAME, scale=1 if fitting else 4, ppu=FIT["ppu"], elev=ELEV, catcher=not fitting)
    for row in range(8):
        # The fit's render shrinks every row (about the anchor) so none runs off its frame.
        fit = [FIT_SHRINK, 0.0, 0.0] if fitting else fits.get(str(row), [1.0, 0.0, 0.0])
        for col in range(1 if fitting else (6 if row < 7 else 1)):
            # The same seed along a row, so a piece's threshold is the same in every frame.
            rnd = random.Random(1000 + row)
            fr = Frame(sheet, col, row, fit)
            if row < 2:
                stockade(fr, col, row, rnd)
            elif row < 7:
                castle(fr, col, row, rnd)
            else:
                town(fr, rnd)
            fr.place()
    if fitting:
        sheet.render(os.path.join(out, "fort_fit.png"), 8)
    else:
        sheet.render_split(os.path.join(out, "fort.png"), samples)


main()
