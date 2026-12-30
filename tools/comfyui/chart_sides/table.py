"""The captain's table that lies beside the chart in a wide window (Grafikk: ny; chart.gd, TABLE_LEFT and TABLE_RIGHT),
seen from straight above in the look of the mission pictures and the boards (2026-12-30, issue 19).

One picture for every chart and every window, 32:9 with the chart's 4:3 at its middle; wings.py cuts the two sides out of it.
The chart is a scroll 1.0 m by 0.75 m that lies on the table, its two rolls right at the chart's edges (the owner's pick of 2026-12-11).
The camera hangs 2.8 m over it, so what is tall leans a little outwards. The things are placed so that a 16:9 window already has the
compass, the dividers, the coins, the spyglass and the inkwell; 21:9 adds the candle, the hourglass, the purse, the astrolabe
and the logbook; 32:9 the lantern, the globe, the sealed scroll, the rolled charts and the strongbox. All of it is built here in code
of the mission pictures' kit (missions_ny/missions_scenes.py). The low-poly table of 2026-12-11 is in git at b98c77ec.

    Blender -b -P tools/comfyui/chart_sides/table.py -- OUT.png [height=1620] [samples=128] [x=0,1] [chart=0]

chart=0 leaves out the chart and draws the things in towards the middle: the table of the first screen (../menu_ny/first_screen.py).
x renders only that share of the width, for a look. Lengths below are metres on the table; U brings them to the kit's units.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools/comfyui/missions_ny"), os.path.join(ROOT, "tools/blender"), os.path.join(ROOT, "tools/comfyui/icons/commands")]
import missions_scenes as M  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402
import town_surfaces as S  # noqa: E402

U = 5.0
CHART_W, CHART_H = 1.0, 0.75
ROLL = 0.026                                    # the chart's rolls, their radius
SHIFT = 2 * ROLL + 0.01                         # and so much further out lies everything beside them
BARE_SHIFT = -0.114                             # and without the chart, round the first screen's narrower scroll
CAM = 2.8
TABLE = -0.0008
UNIT = Matrix.Identity(4)
rnd = random.Random(1540)


def at(x, y, z=0.0):
    """A point of the table, x and y from the chart's middle (x without the roll), z above it."""
    return Vector(((x + SHIFT * math.copysign(1, x)) * U, y * U, (TABLE + z) * U))


def lie(o, where, yaw=0.0, r=0.0, tip=90.0):
    """Something turned on a lathe laid down: its axis along yaw, resting on its radius r."""
    o.matrix_world = Matrix.Translation(where + Vector((0, 0, r))) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(tip), 4, "Y")
    return o


def tubes(material, runs, name="tubes"):
    """Rods: runs of (points, radius or radii)."""
    t = V.Parts()
    for points, r in runs:
        t.tube("a", [Vector(p) for p in points], r if isinstance(r, (list, tuple)) else [r] * len(points), 14)
    return t.done({"a": material}, UNIT, {})


def group(before, where, yaw=0.0, scale=1.0):
    """All that has been made since `before`, set down on the table as one."""
    bpy.context.view_layer.update()
    k = Matrix.Translation(where) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(scale, 4)
    for o in bpy.data.objects:
        if o not in before and o.parent is None:
            o.matrix_world = k @ o.matrix_world


def now():
    return set(bpy.data.objects)


def ring(r, n=48, z=0.0, a0=0.0, a1=math.tau):
    return [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n), z) for i in range(n + 1)]


# --- What things are made of ---------------------------------------------------------------------------------

def brass(name="m_brass", tone=(214, 160, 74), dirt=(120, 84, 42)):
    return Q.metal(tone, 0.3, name, 0.12, 9.0, patina=dirt)


def iron():
    return Q.metal((88, 84, 80), 0.46, "m_iron", 0.35, 14.0, patina=(84, 56, 40))


def engraved(name, tone=(214, 160, 74), ticks=72, lines=(0.35, 0.8)):
    """Brass with a scale cut into it: "side" is (the way round, the height, the radius)."""
    n = S.Net(name, 0.32, 0.5)
    n.b.inputs["Metallic"].default_value = 0.92
    a, _, r = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
    n_ = n.noise(n.node("TexCoord").outputs["Object"], 9.0, 5, 0.7)
    q = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", a, float(ticks))), 0.5))
    cut = n.math("MULTIPLY", n.span(q, 0.42, 0.45, 0.0, 1.0), n.span(r, lines[0], lines[0] + 0.004, 0.0, 1.0))
    for v in lines:
        cut = n.math("MAXIMUM", cut, n.span(n.math("ABSOLUTE", n.math("SUBTRACT", r, v)), 0.002, 0.004, 1.0, 0.0))
    c = n.times(n.times(S.lin(*tone), n.span(n_, 0.3, 0.7, 0.62, 1.2)), n.span(cut, 0.0, 1.0, 1.0, 0.25))
    n.bump(n.math("SUBTRACT", n.math("MULTIPLY", n_, 0.2), cut), 0.5, 0.006)
    return n.done(c)


def clear(name="m_clear", tone=(206, 226, 220), alpha=0.16):
    """Thin old glass."""
    def make(name):
        n = S.Net(name, 0.05, 0.8)
        n.b.inputs["Coat Weight"].default_value = 1.0
        n.b.inputs["Coat Roughness"].default_value = 0.03
        n.put(n.b.inputs["Alpha"], n.span(n.node("LayerWeight").outputs["Facing"], 0.0, 1.0, alpha, 0.75))
        return n.done(S.lin(*tone))
    return Q._once(name, make)


def leather(tone, name, scale=9.0):
    """Hide: a fine crackle and the shine of hands."""
    def make(name):
        n = S.Net(name, 0.5, 0.4)
        pos = n.node("TexCoord").outputs["Object"]
        big, fine = n.noise(pos, scale * 0.5, 5, 0.65), n.noise(pos, scale * 9, 3, 0.7)
        c = n.times(n.times(S.lin(*tone), n.span(big, 0.3, 0.7, 0.55, 1.35)), n.span(fine, 0.3, 0.7, 0.8, 1.14))
        n.put(n.b.inputs["Roughness"], n.span(big, 0.3, 0.7, 0.42, 0.68))
        n.bump(n.math("ADD", big, n.math("MULTIPLY", fine, 0.5)), 0.45, 0.012)
        return n.done(c)
    return Q._once(name, make)


# --- The table and the chart ----------------------------------------------------------------------------------

def table():
    """Oak planks, each its own board, worn round at the edges, pegged at the joints."""
    oak = Q.wood((92, 56, 35), "m_oak", "x", None, 0.5, 0.52, 0.35, 0.75, wear=0.45)
    peg = Q.wood((58, 34, 22), "m_peg", "z", None, 0.4)
    wide, gap = 0.15, 0.0022
    y = -0.45
    while y < 0.44:
        cuts = sorted(rnd.choice((-1, 1)) * rnd.uniform(0.58, 1.35) for _ in range(rnd.choice((1, 2))))
        ends = [-1.62] + cuts + [1.62]
        for a, b in zip(ends[:-1], ends[1:]):
            z = rnd.uniform(-0.0006, 0.0)
            o = M.box((((a + b) / 2) * U, (y + wide / 2) * U, (TABLE + z - 0.015) * U), ((b - a - gap) * U, (wide - gap) * U, 0.03 * U), oak, (0, 0, math.radians(rnd.uniform(-0.05, 0.05))), "plank")
            M.soft(o, 0.0028 * U)
            for e, s in ((a, 1), (b, -1)):
                if abs(e) < 1.6:
                    for q in (0.24, 0.76):
                        M.pose(M.turned([(0.0, 0.0), (0.0042 * U, 0.0), (0.0046 * U, -0.004)], peg, 16, "peg"), ((e + s * 0.016) * U, (y + q * wide) * U, (TABLE + z + 0.0004) * U))
        y += wide
    M.box((0, 0, (TABLE - 0.05) * U), (3.6 * U, 1.2 * U, 0.02 * U), Q.simple((14, 9, 6), 0.95, name="m_under"))


def scroll_rolls():
    """The chart's sheet and the two rolls the rest of it is wound on, tied with red ribbon."""
    skin = Q.paper((222, 188, 132), "m_skin", 0.7)
    M.box((0, 0, -0.002), ((CHART_W + 2 * ROLL) * U, 0.9 * U, 0.004), skin)
    silk = Q.simple((150, 30, 24), 0.55, 0.3, "m_tape", 0.3, 20)
    for s in (-1, 1):
        x = s * (CHART_W / 2 + ROLL) * U
        o = M.curl("roll", skin, 0.92 * U, lambda t, s=s: ROLL * U * (1 + 0.012 * math.sin(t * 23 + s) + 0.01 * math.sin(t * 61)), 3.2, 0.012, 160, 90, 0.007, math.radians(62 if s < 0 else 118))
        o.location, o.rotation_euler = (x, 0, ROLL * U), (0, 0, math.pi / 2)
        for y in (-0.26, 0.24):
            b = M.curl("tie", silk, 0.0135 * U, lambda t: ROLL * U * 1.05, 1.02, 0.0, 90, 4, 0.006)
            b.location, b.rotation_euler = (x, y * U, ROLL * U), (0, 0, math.pi / 2)


# --- Beside it, on the left ------------------------------------------------------------------------------------

def compass(where, yaw):
    """A dry compass in its box: the brass bowl, the card with its rose, the needle under glass; the lid laid open."""
    was = now()
    walnut = Q.wood((110, 58, 32), "m_walnut", "x", None, 0.45, 0.42, 0.45, 1.6)
    w, h, t = 0.40, 0.20, 0.035
    for x, y, a, b in ((0, -w / 2 + t / 2, w, t), (0, w / 2 - t / 2, w, t), (-w / 2 + t / 2, 0, t, w - 2 * t), (w / 2 - t / 2, 0, t, w - 2 * t)):
        M.soft(M.box((x, y, h / 2), (a, b, h), walnut), 0.008)
    M.box((0, 0, 0.03), (w - t, w - t, 0.03), Q.simple((60, 24, 20), 0.95, name="m_baize", scale=60))
    metal = brass()
    M.pose(M.turned([(0.148, 0.05), (0.158, 0.17), (0.166, 0.182), (0.166, 0.19), (0.15, 0.192), (0.146, 0.17), (0.14, 0.15), (0.0, 0.15)], metal, 72), (0, 0, 0))
    card = M.turned([(0.0, 0.155), (0.139, 0.155)], card_face(), 72, "card")
    card.location = (0, 0, 0)
    ink, red = Q.simple((40, 30, 34), 0.8, name="m_roseink"), Q.simple((164, 36, 28), 0.8, name="m_rosered")
    for k in range(16):
        long = 0.1 if k % 4 == 0 else 0.076 if k % 4 == 2 else 0.05
        a, q = math.tau * k / 16, 0.021 if k % 2 == 0 else 0.011
        z = 0.1565 + 0.0006 * (2 if k % 4 == 0 else 1 if k % 4 == 2 else 0)
        p, l, r = (Vector((d * math.cos(b), d * math.sin(b), z)) for d, b in ((long, a), (q, a + math.pi / 8), (q, a - math.pi / 8)))
        o = Vector((0, 0, z))
        M.put([o, p, l], [(0, 1, 2)], ink if k % 4 else red, "ray")
        M.put([o, r, p], [(0, 1, 2)], Q.simple((206, 186, 146), 0.85, name="m_raypale"), "ray")
    steel = Q.metal((70, 84, 110), 0.25, "m_needle", 0.1)
    n = math.radians(98)
    d, s = Vector((math.cos(n), math.sin(n), 0)), Vector((-math.sin(n), math.cos(n), 0))
    z = Vector((0, 0, 0.17))
    M.put([z + d * 0.115, z + s * 0.012, z - d * 0.115, z - s * 0.012, z + Vector((0, 0, 0.006))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], steel, "needle")
    M.pose(M.turned([(0.0, 0.182), (0.009, 0.178), (0.011, 0.165)], metal, 20), (0, 0, 0))
    M.pose(M.turned([(0.0, 0.189), (0.146, 0.189)], clear(), 48), (0, 0, 0))
    # The lid, opened to the left, its inside to us.
    M.soft(M.box((-w - 0.02, 0, 0.03), (w, w, 0.06), walnut), 0.01)
    for x, y, a, b in ((0, -w / 2 + t / 2, w, t), (0, w / 2 - t / 2, w, t), (-w / 2 + t / 2, 0, t, w - 2 * t), (w / 2 - t / 2, 0, t, w - 2 * t)):
        M.soft(M.box((x - w - 0.02, y, 0.075), (a, b, 0.04), walnut), 0.006)
    for y in (-0.11, 0.11):
        tubes(metal, [([(-w / 2 - 0.01, y - 0.03, 0.115), (-w / 2 - 0.01, y + 0.03, 0.115)], 0.012)])
    M.soft(M.box((w / 2 + 0.006, 0, 0.13), (0.014, 0.05, 0.06), metal), 0.004)
    group(was, where, yaw)


def card_face():
    n = S.Net("m_card", 0.85, 0.1)
    a, _, r = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
    c = n.times(S.lin(226, 206, 164), n.span(n.noise(n.node("TexCoord").outputs["Object"], 22.0, 4), 0.3, 0.7, 0.82, 1.08))
    q = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", a, 72.0)), 0.5))
    mark = n.math("MULTIPLY", n.span(q, 0.36, 0.4, 0.0, 1.0), n.span(r, 0.121, 0.122, 0.0, 1.0))
    for v in (0.108, 0.12, 0.134):
        mark = n.math("MAXIMUM", mark, n.span(n.math("ABSOLUTE", n.math("SUBTRACT", r, v)), 0.0006, 0.0014, 1.0, 0.0))
    return n.done(n.mix(n.math("MULTIPLY", mark, 0.85), c, S.lin(52, 36, 30)))


def dividers(where, yaw):
    """A pair of dividers half open: brass above, steel points."""
    was = now()
    metal, steel = brass(), Q.metal((186, 190, 196), 0.28, "m_steel", 0.1)
    for s in (-1, 1):
        a = math.radians(-90 + s * 11)
        d = Vector((math.cos(a), math.sin(a), 0))
        lift = Vector((0, 0, 0.032))
        tubes(metal, [([d * 0.02 + lift, d * 0.10 + lift, d * 0.2 + lift, d * 0.42 + lift, d * 0.44 + lift], [0.026, 0.03, 0.022, 0.017, 0.022])])
        tubes(steel, [([d * 0.44 + lift, d * 0.6 + lift * 0.85, d * 0.86 + lift * 0.25], [0.016, 0.012, 0.002])])
    M.turned([(0.0, 0.074), (0.03, 0.073), (0.048, 0.066), (0.052, 0.05), (0.052, 0.014), (0.045, 0.0)], metal, 32)
    M.turned([(0.0, 0.09), (0.014, 0.088), (0.018, 0.074)], steel, 16)
    group(was, where, yaw)


def candle(where):
    """A candle in its brass pan, burning: wax run down one side, the pan's ring for a finger."""
    was = now()
    metal = brass()
    M.turned([(0.0, 0.02), (0.2, 0.02), (0.255, 0.035), (0.285, 0.06), (0.292, 0.062), (0.294, 0.055), (0.26, 0.012), (0.2, 0.0)], metal, 72)
    M.turned([(0.115, 0.02), (0.1, 0.03), (0.098, 0.12), (0.112, 0.14), (0.112, 0.15), (0.09, 0.15), (0.088, 0.1)], metal, 48)
    tubes(metal, [([(0.29 + 0.07 - 0.07 * math.cos(a), 0.07 * math.sin(a), 0.05) for a in np.linspace(0, math.tau, 30)], 0.013)])
    wax = S.Net("m_wax_pale", 0.42, 0.4)
    wax.b.inputs["Subsurface Weight"].default_value = 0.6
    wax.b.inputs["Subsurface Radius"].default_value = (0.09, 0.05, 0.025)
    wax = wax.done(S.lin(238, 220, 178))
    top = 0.34
    N, prof = 48, [(0.088, 0.1), (0.086, 0.22), (0.084, 0.31), (0.082, top), (0.07, top + 0.004), (0.055, top - 0.02), (0.02, top - 0.03), (0.0, top - 0.028)]
    verts = []
    for r, z in prof:
        for k in range(N):
            a = math.tau * k / N
            q = r * (1 + 0.05 * math.sin(3 * a + 1) + 0.03 * math.sin(7 * a + z * 9))
            verts.append((q * math.cos(a), q * math.sin(a), z + (0.02 * math.sin(a + 0.6) if z > 0.3 else 0)))
    M.put(verts, [(j * N + k, j * N + (k + 1) % N, (j + 1) * N + (k + 1) % N, (j + 1) * N + k) for j in range(len(prof) - 1) for k in range(N)], wax, "wax", True)
    tubes(wax, [([(0.084 * math.cos(a), 0.084 * math.sin(a), top + 0.005), (0.095 * math.cos(a), 0.095 * math.sin(a), z), (0.1 * math.cos(a), 0.1 * math.sin(a), z - 0.03)], [0.014, 0.017, 0.02]) for a, z in ((0.4, 0.2), (0.75, 0.25), (2.6, 0.27), (4.4, 0.18))])
    tubes(Q.simple((24, 18, 16), 0.9, name="m_wick"), [([(0, 0, top - 0.04), (0.004, 0.002, top + 0.03), (0.012, 0.004, top + 0.045)], 0.006)])
    fire = S.Net("m_flame", 1.0, 0.0)
    z = fire.node("SeparateXYZ", fire.node("TexCoord").outputs["Object"]).outputs[2]
    fire.put(fire.b.inputs["Emission Color"], fire.mix(fire.span(z, 0.02, 0.17, 0.0, 1.0), S.lin(255, 196, 84), S.lin(255, 112, 16)))
    fire.b.inputs["Emission Strength"].default_value = 1.15
    M.turned([(0.0, 0.0), (0.028, 0.015), (0.037, 0.045), (0.028, 0.10), (0.011, 0.16), (0.0, 0.2)], fire.done((0.0, 0.0, 0.0)), 24, "flame").location = (0.012, 0.004, top + 0.025)
    group(was, where, 205)
    d = bpy.data.lights.new("candle", "POINT")
    d.energy, d.color, d.shadow_soft_size = 24.0, S.lin(255, 178, 92), 0.10
    o = bpy.data.objects.new("candle", d)
    o.location = where + Vector((0, 0, top + 0.62))
    bpy.context.scene.collection.objects.link(o)


def hourglass(where, yaw):
    """An hourglass lying on its side, its sand run into the lower bulb's belly."""
    was = now()
    board = Q.wood((124, 70, 38), "m_glasswood", "x", None, 0.45, 0.4, 0.45, 1.8)
    long, r = 0.62, 0.15
    parts = []
    for z, s in ((0.0, 1), (long, -1)):
        parts.append(M.turned([(0.0, z), (r * 0.92, z), (r, z + s * 0.01), (r, z + s * 0.03), (r * 0.9, z + s * 0.04), (r * 0.9, z + s * 0.046), (0.0, z + s * 0.046)], board, 48))
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        p = M.turned([(0.012, 0.04), (0.018, 0.07), (0.011, 0.1), (0.013, 0.2), (0.021, 0.31), (0.013, 0.42), (0.011, 0.52), (0.018, 0.55), (0.012, 0.58)], board, 16)
        p.location = (0.122 * math.cos(a), 0.122 * math.sin(a), 0)
        parts.append(p)
    bulb = lambda z: 0.012 + 0.088 * abs(math.sin(math.pi * min(1.0, abs(z - long / 2) / (long / 2 - 0.046)) ** 0.62 * 0.86)) ** 0.9  # noqa: E731
    zs = np.linspace(0.05, long - 0.05, 50)
    parts.append(M.turned([(bulb(z), z) for z in zs], clear(), 48, "glass"))
    sand = Q.simple((226, 178, 112), 0.95, name="m_sand", vary=0.25, scale=60, bump=0.3)
    for a, b, high in ((0.055, 0.27, 0.35), (0.40, 0.565, 0.15)):       # what lies in each bulb, below a level: the glass is on its side
        zz = np.linspace(a, b, 24)
        verts, faces, N = [], [], 24
        for z in zz:
            q = bulb(z) * 0.95
            for k in range(N):
                t = math.tau * k / N
                verts.append((max(q * math.cos(t), -q * high), q * math.sin(t), z))
        faces = [(j * N + k, j * N + (k + 1) % N, (j + 1) * N + (k + 1) % N, (j + 1) * N + k) for j in range(len(zz) - 1) for k in range(N)] + [tuple(range(N)), tuple(range((len(zz) - 1) * N, len(zz) * N))]
        parts.append(M.put(verts, faces, sand, "sand", True))
    M.pose(M.turned([(0.02, long / 2 - 0.02), (0.026, long / 2), (0.02, long / 2 + 0.02)], leather((90, 52, 30), "m_binding"), 20), (0, 0, 0))
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o not in was]:
        # Laid down along x: what was +x is now down.
        o.matrix_world = Matrix.Translation((-long / 2, 0, r)) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ o.matrix_world
    group(was, where, yaw)


def purse(where, yaw, silver, gold):
    """A leather purse standing open, its mouth in folds, gold in it and beside it."""
    was = now()
    hide = leather((156, 92, 52), "m_purse", 5.0)
    N, prof = 96, [(0.02, 0.0), (0.2, 0.004), (0.285, 0.05), (0.31, 0.13), (0.28, 0.23), (0.2, 0.31), (0.145, 0.35), (0.155, 0.38), (0.2, 0.42), (0.235, 0.445), (0.225, 0.45), (0.18, 0.42), (0.125, 0.37), (0.11, 0.33)]
    verts = []
    for j, (r, z) in enumerate(prof):
        fold = max(0.0, (z - 0.14) / 0.31) ** 1.2 * 0.16
        for k in range(N):
            a = math.tau * k / N
            q = r * (1 + fold * math.sin(11 * a + 0.8 * math.sin(2 * a)) + 0.04 * math.sin(2 * a + 1) + 0.025 * math.sin(5 * a + z * 8))
            verts.append((q * math.cos(a), q * math.sin(a), z + 0.02 * math.sin(3 * a) * (z > 0.35)))
    M.put(verts, [(j * N + k, j * N + (k + 1) % N, (j + 1) * N + (k + 1) % N, (j + 1) * N + k) for j in range(len(prof) - 1) for k in range(N)], hide, "purse", True)
    cord = Q.simple((112, 30, 24), 0.8, name="m_cord", vary=0.35, scale=50)
    loop = [(p[0] * (1 + 0.05 * math.sin(9 * i / 48 * math.tau)), p[1] * (1 + 0.05 * math.sin(9 * i / 48 * math.tau)), 0.35) for i, p in enumerate(ring(0.163, 48))]
    tubes(cord, [(loop, 0.013),
                 ([(0.15, -0.06, 0.35), (0.24, -0.12, 0.27), (0.31, -0.18, 0.12), (0.36, -0.2, 0.02), (0.46, -0.16, 0.014), (0.52, -0.2, 0.014)], 0.012),
                 ([(0.15, -0.05, 0.35), (0.27, -0.08, 0.25), (0.33, -0.1, 0.1), (0.38, -0.08, 0.018), (0.44, -0.03, 0.014)], 0.012)])
    for k in range(26):
        a, q = rnd.uniform(0, math.tau), 0.1 * math.sqrt(rnd.random())
        M.drop(gold if k % 3 else silver, (q * math.cos(a), q * math.sin(a), 0.3 + 0.06 * k / 26), 0.066, rnd, 24)
    group(was, where, yaw)
    for x, y in ((0.076, 0.03), (0.09, -0.012), (0.062, -0.045)):
        p = where + Vector((x * U, y * U, 0))
        M.drop(gold, p, 0.07, rnd, 3)


def lantern(where, yaw):
    """A ship's lantern: a brass cage with horn panes, a pointed roof with its vent and ring, a light in it."""
    was = now()
    metal = brass("m_lantern", (168, 118, 58), (78, 56, 36))
    w = 0.27
    M.soft(M.box((0, 0, 0.03), (0.66, 0.66, 0.06), metal), 0.012)
    M.soft(M.box((0, 0, 0.66), (0.66, 0.66, 0.05), metal), 0.012)
    for x in (-w, w):
        for y in (-w, w):
            tubes(metal, [([(x, y, 0.05), (x, y, 0.65)], 0.022)])
    pane = S.Net("m_horn", 0.35, 0.4)
    v = pane.noise(pane.node("TexCoord").outputs["Object"], 5.0, 4)
    glow = pane.times(S.lin(255, 176, 84), pane.span(v, 0.3, 0.7, 0.6, 1.2))
    pane.put(pane.b.inputs["Emission Color"], glow)
    pane.b.inputs["Emission Strength"].default_value = 1.6
    pane = pane.done(S.lin(190, 130, 60))
    for k in range(4):
        M.box((0.262 * math.cos(math.tau * k / 4), 0.262 * math.sin(math.tau * k / 4), 0.355), (0.008, 0.5, 0.58), pane, (0, 0, math.tau * k / 4))
        a = math.tau * k / 4
        for q in (-0.09, 0.09):
            d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            tubes(metal, [([d * 0.275 + s * q + Vector((0, 0, 0.06)), d * 0.275 + s * q + Vector((0, 0, 0.65))], 0.008)])
    roof = M.turned([(0.46, 0.68), (0.44, 0.7), (0.3, 0.82), (0.15, 0.9), (0.13, 0.98), (0.18, 0.99), (0.16, 1.03), (0.07, 1.08), (0.0, 1.09)], metal, 4, "roof", False)
    roof.rotation_euler = (0, 0, math.pi / 4)
    tubes(metal, [([(0.11 * math.cos(a), 0.0, 1.16 + 0.11 * math.sin(a)) for a in np.linspace(0, math.tau, 30)], 0.014)])
    group(was, where, yaw)
    d = bpy.data.lights.new("lantern", "POINT")
    d.energy, d.color, d.shadow_soft_size = 60.0, S.lin(255, 170, 84), 0.3
    o = bpy.data.objects.new("lantern", d)
    o.location = where + Vector((0.5, -0.1, 0.55))
    bpy.context.scene.collection.objects.link(o)


def globe(where, yaw):
    """A table globe: the ball in its brass meridian, the paper-covered horizon on four turned legs."""
    was = now()
    r, high = 0.47, 0.62
    N, R = 96, 48
    verts, faces = [], []
    for j in range(R + 1):
        for k in range(N):
            a, b = math.pi * j / R, math.tau * k / N
            verts.append((r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a)))
    faces = [(j * N + k, (j + 1) * N + k, (j + 1) * N + (k + 1) % N, j * N + (k + 1) % N) for j in range(R) for k in range(N)]
    paper = M.chart_ink("m_globe", 5.4, (196, 156, 104), (78, 46, 34), (120, 118, 96), 2.6, 0.8)
    ball = M.put(verts, faces, paper, "ball", True, {"on": verts})
    ball.matrix_world = Matrix.Translation((0, 0, high)) @ Matrix.Rotation(math.radians(38), 4, "Y")
    metal, board = brass(), Q.wood((108, 58, 34), "m_stand", "x", None, 0.4, 0.42, 0.45, 1.6)
    tubes(metal, [([(0.505 * math.cos(a), 0, high + 0.505 * math.sin(a)) for a in np.linspace(0, math.tau, 70)], 0.02)])
    M.turned([(0.525, high - 0.012), (0.72, high - 0.012), (0.735, high), (0.72, high + 0.012), (0.525, high + 0.012), (0.525, high - 0.012)], board, 96)
    M.turned([(0.54, high + 0.0135), (0.705, high + 0.0135)], horizon(), 96)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        p = M.turned([(0.05, 0.0), (0.055, 0.03), (0.03, 0.07), (0.035, 0.12), (0.05, 0.3), (0.03, 0.42), (0.045, 0.5), (0.05, high)], board, 20)
        p.location = (0.64 * math.cos(a), 0.64 * math.sin(a), 0)
    group(was, where, yaw)


def horizon():
    n = S.Net("m_horizon", 0.8, 0.15)
    a, _, r = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
    c = n.times(S.lin(214, 180, 126), n.span(n.noise(n.node("TexCoord").outputs["Object"], 6.0, 5), 0.3, 0.7, 0.7, 1.12))
    mark = 0.0
    for ticks, r0, r1 in ((72, 0.555, 0.58), (12, 0.58, 0.69), (180, 0.67, 0.69)):
        q = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", a, float(ticks))), 0.5))
        one = n.math("MULTIPLY", n.span(q, 0.5 - 0.0006 * ticks - 0.03, 0.5 - 0.0004 * ticks - 0.01, 0.0, 1.0), n.math("MULTIPLY", n.span(r, r0, r0 + 0.001, 0.0, 1.0), n.span(r, r1, r1 + 0.001, 1.0, 0.0)))
        mark = n.math("MAXIMUM", mark, one)
    for v in (0.555, 0.58, 0.67, 0.69):
        mark = n.math("MAXIMUM", mark, n.span(n.math("ABSOLUTE", n.math("SUBTRACT", r, v)), 0.001, 0.003, 1.0, 0.0))
    return n.done(n.mix(n.math("MULTIPLY", mark, 0.8), c, S.lin(64, 38, 30)))


def sealed(where, yaw, long=1.5):
    """A sealed scroll, its ends flared, a ribbon and red wax."""
    a = math.radians(yaw)
    along, across = Vector((math.cos(a), math.sin(a), 0)), Vector((math.sin(a), -math.cos(a), 0))
    r = lambda t: 0.125 + 0.055 * abs(2 * t - 1) ** 2.2  # noqa: E731
    low = 0.165
    o = M.curl("scroll", Q.paper((226, 200, 156), "m_scrollskin", 0.8), long, r, 2.6, 0.012, 180, 60, 0.006, 1.0)
    o.location, o.rotation_euler = where + Vector((0, 0, low)), (0, 0, a)
    silk = Q.simple((158, 34, 28), 0.5, 0.35, "m_silk", 0.2, 14, 0.15)
    b = M.curl("ribbon", silk, 0.11, lambda t: r(0.5) + 0.006, 1.01, 0.0, 90, 6, 0.003)
    b.location, b.rotation_euler = where + Vector((0, 0, low)), (0, 0, a)
    s = where + across * 0.03 + Vector((0, 0, low + 0.136))
    M.seal(s, 0.1, (across * 0.16 + Vector((0, 0, 1))).normalized())
    for dx, turn in ((-0.04, -14), (0.045, 12)):
        M.tail(where + across * 0.13 + along * dx + Vector((0, 0, 0.1)), across + along * math.tan(math.radians(turn)), 0.22, 0.06, silk)


# --- Beside it, on the right -----------------------------------------------------------------------------------

def spyglass(where, yaw):
    """A spyglass drawn out: a leather barrel, three brass draws with their rings."""
    was = now()
    metal, hide = brass(), leather((74, 40, 26), "m_barrel", 7.0)
    M.turned([(0.0, 0.0), (0.1, 0.0), (0.118, 0.008), (0.12, 0.05), (0.107, 0.062), (0.105, 0.07)], metal, 48)
    M.turned([(0.104, 0.06), (0.106, 0.66)], hide, 48)
    M.turned([(0.105, 0.64), (0.114, 0.648), (0.115, 0.69), (0.1, 0.7), (0.086, 0.705)], metal, 48)
    z = 0.7
    for r, n in ((0.085, 0.48), (0.07, 0.4), (0.056, 0.27)):
        M.turned([(r, z - 0.01), (r, z + n - 0.05), (r + 0.011, z + n - 0.045), (r + 0.012, z + n - 0.012), (r, z + n - 0.004), (r - 0.014, z + n)], metal, 48)
        z += n
    M.turned([(0.044, z), (0.05, z + 0.01), (0.05, z + 0.06), (0.036, z + 0.07), (0.012, z + 0.062)], Q.simple((30, 22, 20), 0.4, 0.5, "m_eyepiece"), 40)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o not in was]:
        o.matrix_world = Matrix.Translation((0, 0, 0.118)) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ o.matrix_world
    group(was, where, yaw)


def script(corner, u, v, wide, lines, tall, material, seed=2):
    """Lines of an old hand on a sheet: loops and strokes of a pen that no one can read."""
    r = random.Random(seed)
    verts, faces = [], []

    def stroke(points, w):
        k0 = len(verts)
        for i, p in enumerate(points):
            d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)])
            d = d.normalized() if d.length > 1e-9 else Vector((1, 0, 0))
            side = Vector((-d.y, d.x, 0)) * w * (0.3 + 0.7 * abs(d.y))
            verts.extend((p + side, p - side))
            if i:
                a = k0 + 2 * i
                faces.append((a - 2, a - 1, a + 1, a))

    for i in range(lines):
        x, end = (0.12 if i == 0 else 0.0) + r.uniform(0, 0.01), wide * (r.uniform(0.35, 0.6) if i == lines - 1 or i == 0 else r.uniform(0.93, 1.0))
        y = -i * tall * 2.5
        while x < end:
            n = r.randint(2, 8)
            pts, q = [], 0.0
            for c in range(n):
                step, up = tall * r.uniform(0.5, 0.85), tall * r.uniform(0.4, 0.6)
                if r.random() < 0.28:
                    up *= r.choice((2.1, -1.7))
                for t in np.linspace(0, 1, 9)[:-1]:
                    pts.append(corner + u * (x + q + step * t + 0.2 * tall * math.sin(math.tau * t) + 0.42 * up * math.sin(math.pi * t)) + v * (y + up * math.sin(math.pi * t) ** 1.4) + Vector((0, 0, 0.0)))
                q += step
            stroke(pts, 0.0028)
            x += q + tall * r.uniform(0.7, 1.1)
    y = -(lines + 0.8) * tall * 2.5
    stroke([corner + u * (wide * 0.55 + 0.34 * t + 0.05 * math.sin(t * 25)) + v * (y + 0.055 * math.sin(t * 19) * (1 - t)) for t in np.linspace(0, 1, 90)], 0.0042)
    return M.put(verts, faces, material, "script")


def letter(where, yaw):
    skin = Q.paper((226, 202, 154), "m_letter", 0.55)
    wide, deep = 1.34, 1.08
    a = math.radians(yaw)
    u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    M.chart_cloth(where + v * 0.0, yaw, wide, -deep, skin, 31, 0.0, 0.012)
    script(where + u * 0.13 - v * 0.16 + Vector((0, 0, 0.0085)), u, v, wide - 0.28, 9, 0.034, Q.simple((58, 38, 30), 0.9, name="m_hand", vary=0.3, scale=20))
    M.seal(where + u * 0.26 - v * (deep - 0.15) + Vector((0, 0, 0.008)), 0.062, Vector((0, 0, 1)))


def inkwell(where, cam, tip):
    """The glass inkwell on a pewter dish, the goose quill in it."""
    pewter = Q.metal((150, 148, 144), 0.4, "m_pewter", 0.2, 10, patina=(92, 88, 84))
    M.pose(M.turned([(0.0, 0.012), (0.2, 0.012), (0.24, 0.03), (0.262, 0.045), (0.268, 0.04), (0.245, 0.01), (0.2, 0.0)], pewter, 72), where)
    glass = Q._once("m_glass", lambda name: M.blue_glass(name))
    foot = where + Vector((0, 0, 0.012))
    M.pose(M.turned([(0.0, 0.0), (0.125, 0.0), (0.142, 0.015), (0.146, 0.05), (0.143, 0.17), (0.13, 0.205), (0.09, 0.222), (0.082, 0.24), (0.086, 0.252), (0.1, 0.262), (0.1, 0.285), (0.09, 0.295), (0.074, 0.292), (0.07, 0.25), (0.07, 0.2)], glass, 48), foot)
    M.pose(M.turned([(0.0, 0.205), (0.1, 0.205)], Q.simple((12, 12, 26), 0.1, 0.8, "m_ink", 0.1), 24), foot)
    M.quill(foot + Vector((-0.045, -0.025, 0.235)), foot + Vector(tip), cam)


def astrolabe(where, yaw):
    """A mariner's astrolabe (the instrument of 1540; the sextant is of the 1730s): a heavy brass ring with its scale, its cross and
    the weight at its foot, the alidade with two sight vanes, and the ring it hangs from."""
    was = now()
    cut, metal = engraved("m_scale", (206, 152, 70), 72, (0.335, 0.372)), brass()
    M.turned([(0.31, 0.0), (0.4, 0.0), (0.405, 0.006), (0.405, 0.05), (0.398, 0.056), (0.312, 0.056), (0.307, 0.05), (0.307, 0.0)], cut, 144)
    for a, b in (((0.62, 0.05), 0.0), ((0.05, 0.62), 0.0)):
        M.soft(M.box((0, 0, 0.026), (a[0], a[1], 0.044), metal), 0.006)
    n = 40
    arc = [(0.309 * math.cos(math.radians(-150 + 120 * i / n)), 0.309 * math.sin(math.radians(-150 + 120 * i / n))) for i in range(n + 1)]
    M.put([(x, y, z) for z in (0.004, 0.046) for x, y in arc], [tuple(range(n + 1)), tuple(range(2 * n + 1, n, -1))] + [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)] + [(n, 0, n + 1, 2 * n + 1)], metal, "weight")
    M.turned([(0.0, 0.1), (0.022, 0.098), (0.032, 0.088), (0.05, 0.08), (0.062, 0.05)], metal, 40)
    q = Matrix.Rotation(math.radians(34), 4, "Z")
    for o in (M.box((0, 0, 0.068), (0.76, 0.045, 0.018), metal), M.box((-0.26, 0, 0.115), (0.02, 0.07, 0.085), metal), M.box((0.26, 0, 0.115), (0.02, 0.07, 0.085), metal)):
        M.soft(o, 0.004)
        o.matrix_world = q @ Matrix.Translation(o.location)
    M.soft(M.box((0, 0.425, 0.026), (0.09, 0.06, 0.05), metal), 0.012)
    tubes(metal, [([(0.075 * math.cos(a), 0.505 + 0.075 * math.sin(a), 0.03) for a in np.linspace(0, math.tau, 30)], 0.013)])
    group(was, where, yaw)


def logbook(where, yaw):
    """The ship's log: calf over boards, raised bands on its back, gilt lines on its cover, brass corners and clasps."""
    was = now()
    w, d, h = 0.98, 0.72, 0.17
    n = S.Net("m_calf", 0.5, 0.4)
    pos = n.node("TexCoord").outputs["Object"]
    x, y, _ = n.node("SeparateXYZ", pos).outputs[:3]
    big, fine = n.noise(pos, 4.0, 5, 0.65), n.noise(pos, 60.0, 3, 0.7)
    c = n.times(n.times(S.lin(126, 48, 30), n.span(big, 0.3, 0.7, 0.55, 1.3)), n.span(fine, 0.3, 0.7, 0.82, 1.12))
    edge = n.math("MINIMUM", n.math("SUBTRACT", w / 2, n.math("ABSOLUTE", x)), n.math("SUBTRACT", d / 2, n.math("ABSOLUTE", y)))
    gilt = 0.0
    for a, b in ((0.055, 0.004), (0.068, 0.0022), (0.135, 0.003)):
        gilt = n.math("MAXIMUM", gilt, n.span(n.math("ABSOLUTE", n.math("SUBTRACT", edge, a)), b, b * 1.6, 1.0, 0.0))
    diamond = n.math("ADD", n.math("MULTIPLY", n.math("ABSOLUTE", x), 0.72), n.math("ABSOLUTE", y))
    for a, b in ((0.15, 0.004), (0.13, 0.002)):
        gilt = n.math("MAXIMUM", gilt, n.span(n.math("ABSOLUTE", n.math("SUBTRACT", diamond, a)), b, b * 1.6, 1.0, 0.0))
    gilt = n.math("MULTIPLY", gilt, n.span(fine, 0.35, 0.5, 0.35, 1.0))
    n.put(n.b.inputs["Metallic"], n.math("MULTIPLY", gilt, 0.8))
    n.bump(n.math("SUBTRACT", n.math("ADD", big, n.math("MULTIPLY", fine, 0.4)), gilt), 0.4, 0.01)
    calf = n.done(n.mix(gilt, c, S.lin(226, 176, 92)))
    page = Q.wood((222, 198, 150), "m_pages", "x", (0.006, "z"), 0.12, 0.9, 0.05, 1.0, 0.2)
    M.soft(M.box((0, 0, 0.012), (w, d, 0.024), calf), 0.008)
    M.box((0.0, 0, h / 2), (w - 0.05, d - 0.05, h - 0.03), page)
    M.soft(M.box((0, 0, h - 0.012), (w, d, 0.024), calf), 0.01)
    k = 14
    back = [(-w / 2 - 0.045 * math.sin(math.pi * i / k), h / 2 - h / 2 * math.cos(math.pi * i / k)) for i in range(k + 1)]
    M.put([(px, y, pz) for y in (-d / 2, d / 2) for px, pz in back], [(i, i + 1, k + 2 + i, k + 1 + i) for i in range(k)] + [tuple(range(k + 1)), tuple(range(k + 1, 2 * k + 2))], calf, "back", True)
    for y in (-0.24, -0.08, 0.08, 0.24):
        tubes(calf, [([(px - 0.004, y, pz) for px, pz in back], 0.014)])
    metal = brass()
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y, z, e = sx * (w / 2 + 0.003), sy * (d / 2 + 0.003), h + 0.003, 0.12
            M.put([(X, Y, z), (X - sx * e, Y, z), (X, Y - sy * e, z), (X, Y, z - 0.03), (X - sx * e, Y, z - 0.03), (X, Y - sy * e, z - 0.03)], [(0, 1, 2), (0, 1, 4, 3), (0, 2, 5, 3)], metal, "corner")
            M.pose(M.turned([(0.0, 0.016), (0.012, 0.012), (0.016, 0.0)], metal, 14), (X - sx * 0.035, Y - sy * 0.035, z))
    for y in (-0.19, 0.19):
        M.soft(M.box((w / 2 - 0.03, y, h + 0.004), (0.1, 0.05, 0.014), metal), 0.004)
        M.soft(M.box((w / 2 + 0.008, y, h / 2), (0.016, 0.045, h), metal), 0.004)
    group(was, where, yaw)


def rolled_charts():
    silk = Q.simple((150, 30, 24), 0.55, 0.3, "m_tape", 0.3, 20)
    for k, (x, y, yaw, long, r, tone) in enumerate(((1.08, 0.22, 8, 0.46, 0.026, (224, 194, 142)), (1.1, 0.16, 2, 0.44, 0.024, (206, 172, 122)), (1.04, 0.105, -6, 0.4, 0.022, (232, 206, 160)))):
        c, a, R = at(x, y), math.radians(yaw), r * U
        o = M.curl("chartroll", Q.paper(tone, "m_roll%d" % k, 0.9), long * U, lambda t, R=R, k=k: R * (1 + 0.03 * math.sin(t * 8 + k)), 3.4, 0.014, 160, 40, 0.006, 0.7 + 0.35 * k)
        o.location, o.rotation_euler = c + Vector((0, 0, R)), (0, 0, a)
        b = M.curl("tie", silk, 0.055, lambda t, R=R: R * 1.05, 1.02, 0.0, 90, 4, 0.004)
        b.location, b.rotation_euler = c + Vector((math.cos(a), math.sin(a), 0)) * 0.22 + Vector((0, 0, R)), (0, 0, a)


def strongbox(where, yaw):
    Q.metal((104, 100, 96), 0.42, "m_bind", 0.3, 16, (84, 60, 44))          # the kit's bands in plain iron
    M.strongbox(where, (1.42, 0.98, 0.8), yaw, True, (122, 70, 40))


# --- All of it ----------------------------------------------------------------------------------------------------

def main():
    global SHIFT
    argv = sys.argv[sys.argv.index("--") + 1:]
    given = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    chart = given.get("chart", "1") != "0"
    if not chart:
        SHIFT = BARE_SHIFT
    M.reset()
    sc = bpy.context.scene
    d = bpy.data.cameras.new("cam")
    d.sensor_fit = "VERTICAL"
    d.angle = 2 * math.atan(CHART_H / 2 / CAM)
    d.clip_end = 100
    cam = bpy.data.objects.new("cam", d)
    sc.collection.objects.link(cam)
    cam.location = (0, 0, CAM * U)
    sc.camera = cam
    bpy.context.view_layer.update()

    table()
    if chart:
        scroll_rolls()
    silver, gold = M.coins()
    for n in gold.data.materials[0].node_tree.nodes:                        # a deeper gold than the letter's coins, under this lamp
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Metallic"].default_value = 0.85
            tint = n.id_data.nodes.new("ShaderNodeMix")
            tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
            tint.inputs[0].default_value = 1.0
            n.id_data.links.new(n.inputs["Base Color"].links[0].from_socket, tint.inputs[6])
            tint.inputs[7].default_value = (1.0, 0.72, 0.30, 1.0)
            n.id_data.links.new(tint.outputs[2], n.inputs["Base Color"])
    compass(at(-0.57, 0.175), 6)
    dividers(at(-0.585, 0.035), -8)
    for x, y, high, coin in ((-0.592, -0.262, 5, gold), (-0.556, -0.272, 2, gold), (-0.604, -0.297, 1, silver), (-0.566, -0.232, 1, silver), (-0.628, -0.244, 1, gold)):
        for k in range(high):
            M.drop(coin, at(x + rnd.uniform(-0.001, 0.001), y + rnd.uniform(-0.001, 0.001), k * 0.0042), 0.071, rnd, 1.5 if high > 1 else 3)
    candle(at(-0.775, 0.215))
    hourglass(at(-0.752, 0.03), 60)
    purse(at(-0.768, -0.262), -35, silver, gold)
    lantern(at(-1.02, 0.2), 15)
    globe(at(-1.12, -0.17), -30)
    sealed(at(-0.952, 0.035), 74, 1.25)

    spyglass(at(0.60, -0.135), 95)
    letter(at(0.662, -0.115), -5)
    inkwell(at(0.612, -0.275), cam, (0.62, 0.34, 0.62))
    astrolabe(at(0.79, 0.2), -18)
    logbook(at(0.80, -0.03), -12)
    rolled_charts()
    strongbox(at(1.17, -0.19), 8)

    # A warm lamp from the upper left, as the chart's own light falls, and the sky's cooler light from a window at the right.
    M.room((86, 66, 52), 0.42)
    M.lamp((-0.9 * U, 1.0 * U, 1.9 * U), (0.1 * U, -0.1 * U, 0), float(given.get("key", 2700)), 0.55 * U, (255, 226, 186))
    M.lamp((1.5 * U, -0.5 * U, 2.2 * U), (0.3 * U, 0, 0), float(given.get("fill", 420)), 1.6 * U, (206, 218, 255))

    M.H = int(given.get("height", 1620))
    M.W = M.H * 32 // 9
    if "x" in given:
        a, b = (float(v) for v in given["x"].split(","))
        sc.render.use_border = sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = a, b, 0.0, 1.0
    M.render(argv[0], int(given.get("samples", 128)), 1.0)


if __name__ == "__main__":
    main()
