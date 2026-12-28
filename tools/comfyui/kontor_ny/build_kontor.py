"""Subjects built in Blender code for the kontor's and the transfer's buttons (icons.json here, "build"),
added to tools/comfyui/icons/commands/build.py's (whose helpers and materials they use) and
tools/comfyui/battle/boards/build_battle.py's (the Tripo hulls, the wreck) by kontor_render.py before
the command icons' icon_render.py runs.

As the command icons: each subject about two units across, standing on z = 0 with its front to -y,
flat shaded, or in the original's own pixels and straight on, as build_front.py's. The ship of these
buttons is build_front.py's ship_side, and little_ship where there are two or three.

- sinking: the ship broken in two, her mast and the sea before her (TCOMMS 1), in the original's pixels;
- coin_stacks: the gold a ship is sold for (HCOMMS 0), in the original's pixels;
- fort_wall: a short stretch of curtain wall with three round towers under red caps and a gate, the
  fort as HCOMMS 1 to 3 draw it under their tools;
- torch: a burning torch, the fuse of FestungAbreissen (HCOMMS 1);
- hammer, saw: crossed over the wall (HCOMMS 2);
- trowel, heap: a mason's trowel over a heap of mortar (HCOMMS 3).
"""
import math
import random

import bmesh

import build as B
import build_front as F
from build import M, box, cyl, slab, place, mat, from_bmesh


def MK(kind):
    """The kontor pieces' own materials (beside build.M's)."""
    table = {
        "wall": dict(col="9a968e", col2="7e7a72", tex="noise", scale=7.0, rough=0.85),
        "wall_dark": dict(col="3a3632", rough=0.85),
        "cap": dict(col="c8301e", rough=0.5),
        "flame": dict(col="ff8a10", rough=0.5, emit=2.0),
        "flame_core": dict(col="fff0a0", rough=0.5, emit=3.0),
        "rag": dict(col="4a3a2a", rough=0.9),
        "mortar": dict(col="e8c890", col2="d0ac70", tex="noise", scale=5.0, rough=0.9),
    }
    return mat("k_" + kind, **table[kind])


def sinking(part="mast"):
    """TCOMMS 1, in the original's pixels: the ship broken in two, her bow up at the left and her stern at the right,
    one white sail still on the mast between them, and the sea before them. Three layers: mast, halves, sea."""
    wood, light, deep, red = F.P("a4682c", 0.65), F.P("c89058", 0.6), F.P("6e4416", 0.7), F.P("7c2434", 0.6)
    if part == "mast":
        return [F.bar((11.2, 3.6), (11.2, 16.0), 1.3, wood, 0.0, 1.0, "mast"),
                F._sail(8.4, 14.8, 6.6, 11.4, [F.P("f8f8f6", 0.8), F.P("c4c4c2", 0.8)], 0.8, 1.0)]
    if part == "halves":
        bow = [(1.0, 6.4), (2.8, 7.4), (4.4, 10.0), (8.8, 9.8), (9.4, 17.4), (5.2, 18.4), (3.6, 13.0), (1.6, 9.0)]
        stern = [(14.0, 18.0), (14.4, 13.0), (17.4, 10.6), (18.2, 6.0), (20.2, 6.0), (21.6, 8.6), (21.6, 17.0), (19.0, 19.0)]
        return [F.flat(bow, 1.4, wood, bevel=0.25, name="bow"), F.flat([(4.8, 10.5), (6.6, 10.4), (8.6, 17.0), (6.4, 17.6)], 1.7, light, bevel=0.1, name="deck"),
                F.flat([(1.2, 6.8), (2.4, 7.8), (4.8, 13.6), (5.8, 17.8), (5.0, 17.8), (3.8, 13.4), (1.6, 8.6)], 1.7, deep, name="keel"),
                F.flat(stern, 1.4, wood, bevel=0.25, name="stern"), F.flat([(18.6, 8.8), (19.8, 8.6), (18.4, 17.8), (15.6, 18.0)], 1.7, red, bevel=0.1, name="red"),
                F.flat([(19.9, 6.4), (21.2, 8.8), (21.2, 16.6), (19.4, 17.8)], 1.65, deep, name="keel")]
    edge = [(0.9, 14.4), (2.6, 12.8), (4.2, 14.2), (6.2, 15.4), (8.4, 13.6), (10.4, 13.2), (12.4, 14.4), (13.8, 13.4), (16.2, 15.4), (18.4, 15.2), (20.6, 13.0),
            (22.8, 14.0), (23.0, 16.6), (20.8, 18.4), (18.8, 20.4), (15.0, 21.2), (8.0, 21.2), (4.2, 19.8), (2.4, 17.6), (1.0, 16.4)]
    sea = [F.flat(edge, 1.0, F.P("4a6cc4", 0.4), bevel=0.2, name="sea")]
    crest, trough = F.P("98a8e4", 0.4), F.P("1c5ca8", 0.4)
    for k, (x, y, w) in enumerate(((3.2, 15.4, 2.6), (9.8, 14.8, 2.4), (18.8, 16.6, 3.0), (6.0, 17.0, 3.4), (12.6, 16.8, 3.0), (8.2, 19.2, 3.2), (14.8, 19.2, 3.4), (20.2, 15.0, 1.8),
                                   (3.8, 17.0, 1.8), (10.2, 17.2, 2.0), (16.2, 17.4, 2.0), (12.0, 19.6, 2.0), (13.2, 15.2, 1.6), (6.6, 15.8, 1.6))):
        sea.append(F.flat([(x, y), (x + w / 2, y - 0.35), (x + w, y), (x + w / 2, y + 0.55)], 0.25, crest if k < 8 else trough, 1.0, name="wave"))
    return sea


def coin_stacks(stacks=((14.6, 23.0, 6), (18.0, 22.6, 12), (21.2, 23.0, 8))):
    """HCOMMS 0: stacks of gold seen from the front, by the frame pixels of each one's foot (x, y) and its coins."""
    light, deep = F.P("ffc81c", 0.4), F.P("e88c08", 0.45)
    out = []
    for i, (x, y, n) in enumerate(stacks):
        for k in range(n):
            j = 0.14 * math.sin(k * 2.3 + x * 5)
            out.append(B.cyl(1.95, 1.0, at=(x + j, -4.0 if i == 1 else -8.0, -y + 0.5 + k * 1.02), material=light if k % 2 else deep, segs=14, name="coin"))
        out.append(B.cyl(1.4, 0.1, at=(x, -4.0 if i == 1 else -8.0, -y + n * 1.02 + 0.03), material=F.P("ffe458", 0.35), segs=14, name="face"))
    return out


def fort_wall(w=2.0, h=0.62, towers=3):
    """A stretch of curtain wall with merlons, a dark gate, and towers under red caps."""
    out = []
    out.append(box((w, 0.34, h), at=(0, 0, h / 2), material=MK("wall"), bevel=0.01, name="wall"))
    n = 7
    for i in range(n):
        x = -w / 2 + (i + 0.5) * w / n
        out.append(box((w / n * 0.55, 0.34, 0.14), at=(x, 0, h + 0.07), material=MK("wall"), name="merlon"))
    out.append(box((0.36, 0.05, 0.42), at=(0, -0.17, 0.21), material=MK("wall_dark"), name="gate"))
    for i in range(towers):
        x = -w / 2 + w * i / (towers - 1)
        th = h + 0.32
        out.append(cyl(0.2, th, at=(x, -0.02, th / 2), material=MK("wall"), segs=8, name="tower"))
        out.append(cyl(0.24, 0.26, at=(x, -0.02, th + 0.13), material=MK("cap"), segs=8, r2=0.0, name="cap"))
    return out


def torch(length=1.9):
    """A torch: a wooden stick, a wrapped head and a flame, upright (lean it with rot)."""
    out = [cyl(0.07, length, at=(0, 0, length / 2), material=M("wood"), segs=6, name="stick")]
    out.append(cyl(0.13, 0.3, at=(0, 0, length - 0.02), material=MK("rag"), segs=7, name="head"))
    rnd = random.Random(5)
    # The flame: three tongues round a yellow core, faceted.
    for k, (dx, h, r) in enumerate(((0.0, 1.0, 0.34), (-0.2, 0.62, 0.22), (0.2, 0.7, 0.22))):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=0.0, depth=h)
        for v in bm.verts:
            if v.co.z > -h / 2 + 0.01:
                v.co.x += rnd.uniform(-0.04, 0.04)
                v.co.y += rnd.uniform(-0.04, 0.04)
        flame = from_bmesh(bm, "flame", MK("flame"))
        place(flame, at=(dx, 0.02 * k, length + 0.05 + h / 2))
        out.append(flame)
    out.append(cyl(0.18, 0.55, at=(0, -0.2, length + 0.32), material=MK("flame_core"), segs=6, r2=0.0, name="core"))
    return out


def hammer(length=1.7):
    """A hammer, its handle along +z, its head across x."""
    out = [cyl(0.06, length, at=(0, 0, length / 2), material=M("wood"), segs=6, name="handle")]
    out.append(box((0.8, 0.26, 0.3), at=(0.08, 0, length), material=M("steel"), bevel=0.02, name="head"))
    out.append(box((0.18, 0.22, 0.26), at=(-0.4, 0, length), material=M("steel_dark"), bevel=0.02, name="face"))
    return out


def saw(length=1.6):
    """A hand saw: a tapering steel blade with teeth along its lower edge, a wooden grip at its end,
    the blade along +z."""
    w0, w1 = 0.5, 0.24
    pts = [(-w0 / 2, 0), (w0 / 2, 0), (w1 / 2 + 0.1, length), (-w1 / 2 + 0.1, length)]
    teeth = []
    n = 16
    for i in range(n + 1):
        t = i / n
        y = t * length
        x = -(w0 / 2) * (1 - t) + (-(w1 / 2) + 0.1) * t
        teeth.append((x, y))
        if i < n:
            t2 = (i + 0.5) / n
            teeth.append((-(w0 / 2) * (1 - t2) + (-(w1 / 2) + 0.1) * t2 - 0.045, t2 * length))
    outline = [(w0 / 2, 0), (w1 / 2 + 0.1, length)] + list(reversed(teeth))
    blade = slab(outline, 0.03, 0.0, M("steel"), name="blade", rounded=False)
    place(blade, rot=(90, 0, 0))
    grip = slab([(-0.32, 0), (0.32, 0), (0.28, -0.5), (-0.28, -0.5)], 0.12, 0.03, M("wood"), name="grip",
                holes=([(-0.16, -0.12), (-0.16, -0.36), (0.16, -0.36), (0.16, -0.12)],))
    place(grip, rot=(90, 0, 0), at=(0, 0.06, 0))
    return [blade, grip]


def trowel():
    """A mason's trowel: a flat pointed steel blade pointing down, its neck and wooden handle above."""
    blade = slab([(-0.32, 0), (0.0, -0.8), (0.32, 0)], 0.03, 0.0, M("steel"), name="blade", rounded=False)
    place(blade, rot=(90, 0, 0))
    neck = B.tube([(0, 0, 0.0), (0, -0.04, 0.18), (0, -0.04, 0.3)], 0.035, M("steel_dark"), segs=5, name="neck")
    handle = cyl(0.08, 0.62, at=(0, -0.04, 0.6), material=M("wood"), segs=6, name="handle")
    return [blade, neck, handle]


def heap(r=0.9, h=0.55, seed=4):
    """A heap of mortar or sand, a low faceted cone."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=9, radius1=r, radius2=0.0, depth=h)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > -h / 2 + 0.01:
            v.co.x += rnd.uniform(-0.06, 0.06)
            v.co.y += rnd.uniform(-0.06, 0.06)
            v.co.z += rnd.uniform(-0.04, 0.04)
    o = from_bmesh(bm, "heap", MK("mortar"))
    place(o, at=(0, 0, h / 2))
    return [o]
