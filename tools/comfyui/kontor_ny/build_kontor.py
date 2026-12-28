"""Subjects built in Blender code for the kontor's and the transfer's buttons (icons.json here, "build"),
added to tools/comfyui/icons/commands/build.py's (whose helpers and materials they use) and
tools/comfyui/battle/boards/build_battle.py's (the Tripo hulls, the wreck) by kontor_render.py before
the command icons' icon_render.py runs.

As the command icons: each subject about two units across, standing on z = 0 with its front to -y,
flat shaded.

- broken_ship: a Tripo hull broken in two, both halves rearing up out of the water (TCOMMS 1);
- water: a low disc of faceted water with a ring of foam (TCOMMS 1);
- fort_wall: a short stretch of curtain wall with three round towers under red caps and a gate, the
  fort as HCOMMS 1 to 3 draw it under their tools;
- torch: a burning torch, the fuse of FestungAbreissen (HCOMMS 1);
- hammer, saw: crossed over the wall (HCOMMS 2);
- trowel, heap: a mason's trowel over a heap of mortar (HCOMMS 3).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import build as B
from build import M, box, cyl, slab, place, mat, from_bmesh


def MK(kind):
    """The kontor pieces' own materials (beside build.M's)."""
    table = {
        "sea": dict(col="2f6fb8", rough=0.25),
        "sea_light": dict(col="4f8fd8", rough=0.25),
        "foam": dict(col="eef4fa", rough=0.5),
        "wall": dict(col="9a968e", col2="7e7a72", tex="noise", scale=7.0, rough=0.85),
        "wall_dark": dict(col="3a3632", rough=0.85),
        "cap": dict(col="c8301e", rough=0.5),
        "flame": dict(col="ff8a10", rough=0.5, emit=2.0),
        "flame_core": dict(col="fff0a0", rough=0.5, emit=3.0),
        "rag": dict(col="4a3a2a", rough=0.9),
        "mortar": dict(col="e8c890", col2="d0ac70", tex="noise", scale=5.0, rough=0.9),
    }
    return mat("k_" + kind, **table[kind])


def _import_hull(path, size, bare=False):
    import build_battle
    objs = build_battle.ship_model(path, bare=bare, size=size, keep_bounds=False)
    return [o for o in objs if o.type == "MESH" and len(o.data.polygons)]


def _bisect(o, keep_positive):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0),
                           clear_inner=keep_positive, clear_outer=not keep_positive)
    bm.to_mesh(o.data)
    bm.free()


def broken_ship(path="assets/models/ships/tripo/brig.glb", size=2.2, gap=0.3, tilt=34, sink=0.5, bare=True):
    """The hull broken amidships, each half rearing its broken end down into the water and its own
    end up (the original's TCOMMS 1: a brown hull in two); bare, its masts without their sails."""
    out = []
    for side in (-1, 1):
        objs = _import_hull(path, size, bare)
        for o in objs:
            _bisect(o, keep_positive=side > 0)
            # Each half pivots on its broken end: its far end goes up.
            m = (Matrix.Translation((side * gap / 2, 0, -sink))
                 @ Matrix.Rotation(math.radians(-side * tilt), 4, "Y"))
            o.data.transform(m)
        out += objs
    return out


def water(r=1.25, ry=0.75, segs=14, seed=3):
    """A low disc of faceted water (an ellipse on the ground, rx r, ry), its rim in foam."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    centre = bm.verts.new((0, 0, 0.0))
    rim = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        k = rnd.uniform(0.9, 1.06)
        rim.append(bm.verts.new((math.cos(a) * r * k, math.sin(a) * ry * k, rnd.uniform(-0.02, 0.03))))
    mid = []
    for i in range(segs):
        a = 2 * math.pi * (i + 0.5) / segs
        mid.append(bm.verts.new((math.cos(a) * r * 0.55, math.sin(a) * ry * 0.55, rnd.uniform(-0.02, 0.04))))
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append(bm.faces.new((centre, mid[i], mid[j])))
        faces.append(bm.faces.new((mid[i], rim[j], mid[j])))
        faces.append(bm.faces.new((mid[i], rim[i], rim[j])))
    o = from_bmesh(bm, "water", MK("sea"))
    o.data.materials.append(MK("sea_light"))
    for k, p in enumerate(o.data.polygons):
        p.material_index = 1 if rnd.random() < 0.4 else 0
    foam = []
    for i in range(segs * 2 + 1):
        a = 2 * math.pi * i / (segs * 2)
        foam.append((math.cos(a) * r * 0.97, math.sin(a) * ry * 0.97, 0.04 + 0.02 * math.sin(i * 1.7)))
    ring = B.tube(foam, 0.05, MK("foam"), segs=4, name="foam")
    return [o, ring]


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
