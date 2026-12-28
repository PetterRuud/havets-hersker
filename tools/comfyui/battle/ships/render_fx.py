"""The battle's effects as low-poly renders, each sheet in the original's grid (sea_battle.gd reads
them): the sinking ship (BANIMX 8/9/11/12, sink_0..3), the wrecks (BWRACK, wreck_0..2), the ram's
splinters (ram), the shot's splash and hit (splash, blast), the ball, the muzzle puff, the burning
ship's smoke (BSMOKE, smoke_0..5) and the white flag. Built in code from faceted pieces, lit and seen
as the ships are (kit.py), every frame of a sheet side by side in one scene.

    Blender -b -P render_fx.py -- OUT_DIR SUBJECT [SUBJECT ...] [samples=N]

SUBJECT is sink, wreck, ram, splash, blast, puff, ball, smoke or flag; each writes OUT_DIR/<subject>.png
(and its _shadow and interleaved twins where it casts a shadow), which sheets.py cuts into the game's
sheets.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import render_ships as rs  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIT = json.load(open(os.path.join(HERE, "fit.json")))
PPU = FIT["ppu"]
ELEV = FIT["elev"]

_mats = {}


def mat(key, rgb, alpha=1.0, rough=0.8, emit=0.0, metal=0.0, unlit=False):
    """A material by key, made once; alpha is rounded to tenths so fading pieces share a few."""
    alpha = round(alpha, 1)
    k = (key, alpha)
    if k not in _mats:
        if unlit:
            _mats[k] = kit.unlit("%s_%.1f" % k, kit.srgb(*rgb), alpha)
        else:
            _mats[k] = kit.flat("%s_%.1f" % k, kit.srgb(*rgb), rough=rough, emit=emit, alpha=alpha, metal=metal)
    return _mats[k]


WOOD = (118, 76, 40)
DARK_WOOD = (78, 50, 28)
PALE_WOOD = (160, 118, 72)
CLOTH = (176, 166, 144)
IRON = (40, 40, 44)
SPRAY = (232, 242, 250)
FOAM = (236, 244, 248)
SMOKE = (118, 116, 112)
DARK_SMOKE = (70, 68, 66)
FLAME = (255, 150, 30)
FLAME_CORE = (255, 236, 140)


def put(obj, sheet, col, row, at=None, offset=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """obj moved to frame (col, row) of sheet: its origin at pixel `at` of the frame (its middle by
    default), then offset (units) and turned by rot (radians about x, y, z)."""
    base = sheet.anchor(col, row, at)
    obj.rotation_mode = "XYZ"
    obj.location = base + Vector(offset)
    obj.rotation_euler = rot
    obj.scale = (scale, scale, scale) if not isinstance(scale, tuple) else scale
    obj["cell"] = [col, row]
    return obj


def flat_ring(name, a, b, width, alpha, material, n=28, z=0.02, wobble=0.0, seed=0):
    """A flat ellipse ring (semi-axes a, b, outward width), white fading outwards: foam on the water."""
    rnd = random.Random(seed)
    verts, faces, fa = [], [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1.0 + rnd.uniform(-wobble, wobble)
        c, s = math.cos(t), math.sin(t)
        verts.append((a * c * k, b * s * k, z))
        verts.append(((a + width) * c * k, (b + width) * s * k, z))
        fa += [alpha, 0.0]
    for i in range(n):
        p, q = 2 * i, 2 * ((i + 1) % n)
        faces.append((p, q, q + 1, p + 1))
    obj = kit.mesh_object(name, verts, faces, material)
    attr = obj.data.attributes.new("fa", "FLOAT", "POINT")
    for i, v in enumerate(fa):
        attr.data[i].value = v
    return obj


def foam_disc(name, r, alpha, material, n=8, seed=0):
    """A flat faceted blot of foam, opaque at its middle and clear at its edge."""
    rnd = random.Random(seed)
    verts = [(0, 0, 0.02)]
    fa = [alpha]
    for i in range(n):
        t = 2 * math.pi * i / n + rnd.uniform(-0.2, 0.2)
        k = r * rnd.uniform(0.7, 1.15)
        verts.append((k * math.cos(t), k * math.sin(t), 0.02))
        fa.append(0.0)
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    obj = kit.mesh_object(name, verts, faces, material)
    attr = obj.data.attributes.new("fa", "FLOAT", "POINT")
    for i, v in enumerate(fa):
        attr.data[i].value = v
    return obj


def blob(name, radius, material, seed, squash=(1, 1, 1), subdiv=1, jitter=0.2):
    return kit.lowpoly_blob(name, radius, material, seed=seed, subdiv=subdiv, squash=squash, jitter=jitter)


# --- The sinking ship ---------------------------------------------------------------------------

def sink(out, samples):
    """BANIMX 8, 9, 11 and 12: the ship going down at four slants, its sails gone (the original's
    bare masts and yards), 10 frames of 79 x 79 at 6 a second, centred on the ship. Sheet k serves
    the headings 21..2, 3..8, 9..14 and 15..20 (sea_battle.sink_sheet), so it is drawn at the middle
    of its six: 23.5 + 6k. The hull settles by the bow and heels, the sea closes over it; the last
    frames are the mast tips, then the foam alone."""
    sheet = kit.Sheet(10, 4, (79, 79), scale=2, ppu=PPU, elev=ELEV)
    kit.cut_plane(0.0)
    hull = rs.load_hull("frigate", (200, 200, 200), bare=True)
    fit = FIT["hulls"]["frigate"]
    size = fit["size"]
    fmat = rs.foam_material()
    unseen = []
    for k in range(4):
        turn = rs.heading_turn(23.5 + 6 * k)
        for fr in range(10):
            t = fr / 8.0
            tc = min(t, 1.0)
            drop = 0.1 + 1.6 * tc + 6.0 * tc ** 2.5 + (1.2 if fr == 9 else 0.0)
            pitch = math.radians(13 * min(t, 1.0) ** 0.9)
            roll = math.radians(22 * min(t, 1.0) ** 0.8)
            at = sheet.anchor(fr, k, (39.5 + fit["dx"], 39.5 + fit["dy"]))
            cp = kit.link_copy(hull, cell=(fr, k))
            cp.matrix_world = (Matrix.Translation(at + Vector((0, 0, -drop * size)))
                               @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(pitch, 4, "Y")
                               @ Matrix.Rotation(roll, 4, "X") @ Matrix.Scale(size, 4))
            # Foam round where the hull meets the sea, closing in as it goes down.
            a = (4.4 * (1.0 - 0.6 * tc) + 0.6) * size
            b = (1.5 * (1.0 - 0.3 * tc) + 0.3) * size
            ring = flat_ring("sinkfoam", a, b, (0.3 + 0.5 * t) * size, 0.42 * (1.0 - 0.4 * t), fmat,
                             wobble=0.15, seed=fr + 10 * k)
            ring.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
            ring["cell"] = [fr, k]
            unseen.append(ring)
            rnd = random.Random(100 + fr + 10 * k)
            for i in range(2 + fr):
                d = foam_disc("bubble", rnd.uniform(0.2, 0.45) * size * (1 + 0.6 * t), 0.45 * (1.0 - 0.3 * t), fmat,
                              seed=rnd.randint(0, 999))
                d.matrix_world = (Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
                                  @ Matrix.Translation((rnd.uniform(-3.2, 3.2) * size * (1 - 0.4 * tc), rnd.uniform(-1.4, 1.4) * size, 0)))
                d["cell"] = [fr, k]
                unseen.append(d)
    kit.hide(hull)
    sheet.render_split(os.path.join(out, "sink.png"), samples, unseen=unseen)


# --- The wrecks ---------------------------------------------------------------------------------

def plank(name, length, width, rgb, seed, thick=0.08):
    m = mat(name, rgb)
    return kit.box(name, (length, width, thick), m)


def barrel(name, r=0.28, h=0.62):
    obj = kit.cylinder(name, r, h, mat("barrel", (110, 72, 38)), verts=8)
    band = kit.cylinder(name + "_band", r * 1.04, h * 0.12, mat("band", (52, 48, 46), metal=0.5, rough=0.5), verts=8)
    band.parent = obj
    band2 = kit.cylinder(name + "_band2", r * 1.04, h * 0.12, mat("band", (52, 48, 46), metal=0.5, rough=0.5), verts=8,
                         location=(0, 0, h * 0.32))
    band2.parent = obj
    band.location = (0, 0, -h * 0.32)
    return obj


def mast_piece(name, length, yard=None, sail=True, seed=0):
    """A broken mast lying on the sea: the spar along x, a yard across it, a torn sail hanging off."""
    root = kit.cylinder(name, 0.13, length, mat("mast", (96, 62, 34)), verts=6, rot=(0, math.pi / 2, 0))
    parts = [root]
    if yard:
        y = kit.cylinder(name + "_yard", 0.09, yard, mat("mast", (96, 62, 34)), verts=6,
                         location=(length * 0.28, 0, 0.12), rot=(math.pi / 2, 0, 0.25))
        parts.append(y)
        if sail:
            rnd = random.Random(seed)
            verts = [(length * 0.28 + 0.05, -yard * 0.3, 0.14), (length * 0.28 + 0.05, yard * 0.26, 0.14),
                     (length * 0.28 - 0.7, yard * 0.2 + rnd.uniform(-0.2, 0.2), 0.0),
                     (length * 0.28 - 0.55, -yard * 0.05, 0.02),
                     (length * 0.28 - 0.8, -yard * 0.25 + rnd.uniform(-0.2, 0.2), -0.02)]
            faces = [(0, 1, 2, 3), (0, 3, 4)]
            parts.append(kit.mesh_object(name + "_sail", verts, faces, mat("cloth", CLOTH)))
    return parts


def capsized_hull():
    """A brig's hull turned keel up, cut off above its deck: the wreck that floats bottom up."""
    obj = rs.load_hull("brig", (200, 200, 200), bare=True)
    kit.cut_below(obj, -9.0)  # bake only
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0.9), plane_no=(0, 0, 1), clear_outer=True)
    bm.to_mesh(obj.data)
    bm.free()
    # Darker, weathered wood.
    attr = obj.data.color_attributes["Color"]
    for d in attr.data:
        c = d.color
        d.color = (c[0] * 0.62, c[1] * 0.6, c[2] * 0.62, 1.0)
    obj.data.transform(Matrix.Rotation(math.pi, 4, "X"))
    return obj


def wreck(out, samples):
    """BWRACK: three wrecks, five frames each of 73 x 38, looping at 3 a second for good, drawn with
    their middle 15 left of and 20 below where the ship sank: 0 a broken mast with its yard and a
    torn sail, a stove-in piece of hull and planks; 1 the hull floating keel up among planks; 2 planks,
    barrels and a crate scattered. Every piece bobs and turns a little through the loop."""
    sheet = kit.Sheet(5, 3, (73, 38), scale=4, ppu=PPU, elev=ELEV)
    kit.cut_plane(0.0)
    fmat = rs.foam_material()
    unseen = []
    hull = capsized_hull()
    kit.hide(hull)

    def scene(kind):
        """(object factory, x, y, z, yaw, size) for each piece of wreck `kind`, in units about its middle."""
        rnd = random.Random(7 + kind)
        pieces = []
        if kind == 0:
            pieces.append((lambda: mast_piece("mast", 4.6, yard=2.9, seed=3), -0.6, 0.1, 0.06, math.radians(-25), 1.0))
            pieces.append((lambda: [plank("plank", 1.4, 0.28, WOOD, 1)], 1.9, -0.6, 0.03, math.radians(40), 1.0))
            pieces.append((lambda: [plank("plank", 0.9, 0.24, PALE_WOOD, 2)], -2.4, -0.9, 0.03, math.radians(-70), 1.0))
            pieces.append((lambda: [barrel("barrel")], 2.6, 0.6, 0.05, 0.3, 1.0))
            pieces.append((lambda: [kit.box("hullbit", (1.2, 0.7, 0.35), mat("dwood", DARK_WOOD))], -2.6, 0.7, 0.05,
                           math.radians(15), 1.0))
        elif kind == 1:
            pieces.append((lambda: [kit.link_copy(hull)], 0.0, 0.0, 0.18, math.radians(-12), 0.62))
            pieces.append((lambda: [plank("plank", 1.2, 0.26, WOOD, 3)], 2.6, -0.7, 0.03, math.radians(70), 1.0))
            pieces.append((lambda: [plank("plank", 0.8, 0.22, PALE_WOOD, 4)], -2.9, -0.5, 0.03, math.radians(-30), 1.0))
            pieces.append((lambda: [barrel("barrel")], -2.4, 0.9, 0.05, 0.0, 0.9))
        else:
            spots = [(-2.6, 0.3), (-1.3, -0.8), (-0.1, 0.5), (1.1, -0.5), (2.4, 0.4), (0.6, 1.0), (-1.6, 1.0)]
            for i, (x, y) in enumerate(spots):
                r = rnd.random()
                if r < 0.55:
                    pieces.append((lambda i=i: [plank("plank", rnd.uniform(0.7, 1.5), rnd.uniform(0.2, 0.3),
                                                      [WOOD, PALE_WOOD, DARK_WOOD][i % 3], i)],
                                   x, y, 0.03, rnd.uniform(0, math.pi), 1.0))
                elif r < 0.8:
                    pieces.append((lambda: [barrel("barrel")], x, y, 0.05, rnd.uniform(0, 3), 1.0))
                else:
                    pieces.append((lambda: [kit.box("crate", (0.6, 0.6, 0.5), mat("crate", (136, 96, 54)))], x, y, 0.08,
                                   rnd.uniform(0, 3), 1.0))
            pieces.append((lambda: mast_piece("spar", 2.2, yard=None, sail=False), 0.3, -0.1, 0.06, math.radians(20), 1.0))
        return pieces

    shrink = 0.72
    for kind in range(3):
        pieces = [(mk, x * shrink, y * shrink, z, yaw, size * shrink) for mk, x, y, z, yaw, size in scene(kind)]
        phases = [random.Random(kind * 31 + i).uniform(0, 2 * math.pi) for i in range(len(pieces))]
        for fr in range(5):
            w = 2 * math.pi * fr / 5
            for i, (make, x, y, z, yaw, size) in enumerate(pieces):
                ph = phases[i]
                bob = 0.07 * math.sin(w + ph)
                tilt = (math.radians(4) * math.sin(w + ph + 1.0), math.radians(4) * math.cos(w + ph), yaw + math.radians(2.5) * math.sin(w + ph))
                drift = (0.06 * math.sin(w + ph), 0.04 * math.cos(w + ph))
                for obj in make():
                    base = obj.matrix_basis.copy()
                    m = (Matrix.Translation(sheet.anchor(fr, kind) + Vector((x + drift[0], y + drift[1], z + bob)))
                         @ Euler(tilt, "XYZ").to_matrix().to_4x4() @ Matrix.Scale(size, 4))
                    obj.parent = None
                    obj.matrix_world = m @ base
                    obj["cell"] = [fr, kind]
                    for ch in obj.children:
                        ch["cell"] = [fr, kind]
            # Foam lapping round the pieces.
            rnd = random.Random(500 + kind * 10 + fr)
            for i in range(6):
                d = foam_disc("lap", rnd.uniform(0.15, 0.32), rnd.uniform(0.3, 0.5), fmat, seed=rnd.randint(0, 999))
                put(d, sheet, fr, kind, offset=(rnd.uniform(-2.4, 2.4), rnd.uniform(-1.0, 1.0), 0))
                unseen.append(d)
    sheet.render_split(os.path.join(out, "wreck.png"), samples, unseen=unseen)


# --- Ram, splash, blast -------------------------------------------------------------------------

def ram(out, samples):
    """The ram (BANIM2X): 12 frames of 78 x 78 at 30 a second on the struck ship: splinters and
    planks burst out of the hull and tumble into the sea, under a burst of spray that spreads and
    falls away."""
    sheet = kit.Sheet(12, 1, (78, 78), scale=4, ppu=PPU, elev=ELEV)
    kit.cut_plane(0.0)
    fmat = rs.foam_material()
    unseen = []
    rnd = random.Random(11)
    bits = [dict(th=rnd.uniform(0, 2 * math.pi), v=rnd.uniform(1.2, 3.4), vz=rnd.uniform(2.5, 5.0),
                 l=rnd.uniform(0.35, 1.1), w=rnd.uniform(0.08, 0.2), spin=Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-6, 6))),
                 c=rnd.choice([WOOD, PALE_WOOD, DARK_WOOD])) for _ in range(16)]
    drops = [dict(th=rnd.uniform(0, 2 * math.pi), v=rnd.uniform(0.6, 2.8), vz=rnd.uniform(2.5, 5.5),
                  r=rnd.uniform(0.09, 0.22), seed=rnd.randint(0, 999)) for _ in range(46)]
    g = 9.0
    for fr in range(12):
        t = fr / 11.0 * 1.15
        for i, b in enumerate(bits):
            z = b["vz"] * t - 0.5 * g * t * t
            tl = (b["vz"] + math.sqrt(b["vz"] ** 2)) / g  # landing time
            tt = min(t, tl)
            x = math.cos(b["th"]) * b["v"] * tt
            y = math.sin(b["th"]) * b["v"] * tt
            z = max(0.03, b["vz"] * tt - 0.5 * g * tt * tt)
            rot = b["spin"] * tt if t < tl else Vector((0, 0, b["spin"].z * tl))
            p = kit.box("splinter", (b["l"], b["w"], 0.06), mat("w%d" % (i % 3), b["c"]))
            put(p, sheet, fr, 0, offset=(x, y, z + 0.4 * (1 - min(t * 3, 1))), rot=tuple(rot))
        for d in drops:
            z = d["vz"] * t - 0.5 * g * 1.2 * t * t
            if z < -0.1:
                continue
            fade = max(0.0, 1.0 - t / 1.1)
            r = d["r"] * (0.7 + 0.8 * t)
            s = blob("spray", r, mat("spray", SPRAY, alpha=0.9 * fade, rough=0.6, emit=0.4), d["seed"], squash=(1, 1, 1.2))
            put(s, sheet, fr, 0, offset=(math.cos(d["th"]) * d["v"] * t, math.sin(d["th"]) * d["v"] * t, max(z, 0.05)))
            unseen.append(s)
        ring = flat_ring("ramfoam", 0.5 + 2.2 * t, (0.5 + 2.2 * t) * 0.8, 0.35 + 0.5 * t, 0.5 * max(0.0, 1.0 - t), fmat,
                         wobble=0.15, seed=fr)
        put(ring, sheet, fr, 0)
        unseen.append(ring)
    sheet.render_split(os.path.join(out, "ram.png"), samples, unseen=unseen)


def spike(name, base, direction, length, radius, material, verts=5):
    """A tapering faceted jet from base along direction: a spout of water or a tongue of flame."""
    d = Vector(direction).normalized()
    cone = kit.cylinder(name, radius, length, material, verts=verts, radius2=radius * 0.15)
    cone.rotation_mode = "QUATERNION"
    cone.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    cone.location = Vector(base) + d * (length / 2)
    return cone


def splash(out, samples):
    """A shot falling short (BANIMX 1): 10 frames of 60 x 56 at 10 a second, centred where it lands:
    a crown of water spouts thrown up round a taller middle one, falling back as droplets, and a
    ring of foam left spreading."""
    sheet = kit.Sheet(10, 1, (60, 56), scale=4, ppu=PPU, elev=ELEV)
    kit.cut_plane(0.0)
    fmat = rs.foam_material()
    unseen = []
    rnd = random.Random(21)
    spouts = [dict(th=2 * math.pi * i / 8 + rnd.uniform(-0.3, 0.3), tilt=rnd.uniform(0.25, 0.6),
                   h=rnd.uniform(0.9, 1.6), r=rnd.uniform(0.1, 0.16)) for i in range(8)]
    spouts.append(dict(th=0.0, tilt=0.05, h=2.3, r=0.2))
    drops = [dict(th=rnd.uniform(0, 2 * math.pi), v=rnd.uniform(0.5, 1.6), vz=rnd.uniform(2.6, 4.6),
                  r=rnd.uniform(0.07, 0.16), seed=rnd.randint(0, 999)) for _ in range(22)]
    rise = [0.35, 0.75, 1.0, 0.95, 0.72, 0.45, 0.2, 0.0, 0.0, 0.0]
    g = 11.0
    for fr in range(10):
        k = rise[fr]
        for i, sp in enumerate(spouts):
            if k <= 0:
                continue
            d = Vector((math.cos(sp["th"]) * math.sin(sp["tilt"]), math.sin(sp["th"]) * math.sin(sp["tilt"]),
                        math.cos(sp["tilt"])))
            m = mat("spout", SPRAY, alpha=0.95 if fr < 5 else 0.8, rough=0.5, emit=0.4)
            base = sheet.anchor(fr, 0) + Vector((math.cos(sp["th"]) * 0.15, math.sin(sp["th"]) * 0.15, -0.05))
            c = spike("spout", base, d, sp["h"] * k, sp["r"] * (0.8 + 0.4 * k), m)
            c["cell"] = [fr, 0]
            unseen.append(c)
        t = max(0.0, (fr - 2) / 7.0)
        if fr >= 2:
            for dr in drops:
                tt = t * 0.9
                z = 1.0 + dr["vz"] * tt - 0.5 * g * tt * tt
                if z < 0.0:
                    continue
                b = blob("drop", dr["r"], mat("spray", SPRAY, alpha=0.9 * (1.0 - t * 0.6), rough=0.5, emit=0.4),
                         dr["seed"], subdiv=1)
                put(b, sheet, fr, 0, offset=(math.cos(dr["th"]) * dr["v"] * tt * 1.5, math.sin(dr["th"]) * dr["v"] * tt * 1.5, z))
                unseen.append(b)
        tr = fr / 9.0
        ring = flat_ring("splashring", 0.25 + 1.7 * tr, (0.25 + 1.7 * tr) * 0.85, 0.3 + 0.5 * tr, 0.75 * (1.0 - tr), fmat,
                         wobble=0.2, seed=fr)
        put(ring, sheet, fr, 0)
        unseen.append(ring)
        if fr < 8:
            dsc = foam_disc("splashfoam", 0.5 + 0.6 * tr, 0.8 * (1.0 - tr), fmat, seed=fr)
            put(dsc, sheet, fr, 0)
            unseen.append(dsc)
    sheet.render_split(os.path.join(out, "splash.png"), samples, unseen=unseen)


def blast(out, samples):
    """A hit (BANIMX 2): 14 frames of 60 x 56 at 10 a second, centred on the place hit: a flash of
    fire and splinters, then dark smoke rising and thinning."""
    sheet = kit.Sheet(14, 1, (60, 56), scale=4, ppu=PPU, elev=ELEV, catcher=False)
    rnd = random.Random(31)
    flames = [dict(off=Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.4, 0.4), rnd.uniform(0.0, 0.6))),
                   r=rnd.uniform(0.35, 0.65), seed=rnd.randint(0, 999)) for _ in range(9)]
    puffs = [dict(off=Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5), rnd.uniform(0.2, 0.8))),
                  r=rnd.uniform(0.4, 0.75), seed=rnd.randint(0, 999), start=rnd.randint(2, 6)) for _ in range(9)]
    bits = [dict(th=rnd.uniform(0, 2 * math.pi), v=rnd.uniform(1.0, 2.6), vz=rnd.uniform(1.5, 3.5),
                 l=rnd.uniform(0.2, 0.5), seed=rnd.randint(0, 999)) for _ in range(10)]
    for fr in range(14):
        # Fire: grows over three frames, then shrinks and reddens.
        if fr < 8:
            k = [0.35, 0.75, 1.0, 1.0, 0.85, 0.65, 0.45, 0.25][fr]
            for i, f in enumerate(flames):
                core = i < 3
                rgb = FLAME_CORE if core and fr < 5 else (FLAME if fr < 5 else (220, 90, 30))
                b = blob("flame", f["r"] * k * (0.7 if core else 1.0),
                         mat("flame%d" % (0 if core else 1) + ("r" if fr >= 5 else ""), rgb, unlit=True,
                             alpha=1.0 if fr < 6 else 0.8), f["seed"] + fr)
                put(b, sheet, fr, 0, offset=f["off"] * (0.6 + 0.5 * k) + Vector((0, 0, 0.25 + 0.1 * fr)))
        # Splinters.
        if 1 <= fr < 9:
            t = (fr - 1) / 8.0 * 0.8
            for b in bits:
                z = b["vz"] * t - 4.5 * t * t
                if z < 0:
                    continue
                p = kit.box("bit", (b["l"], 0.08, 0.05), mat("w0", WOOD))
                put(p, sheet, fr, 0, offset=(math.cos(b["th"]) * b["v"] * t, math.sin(b["th"]) * b["v"] * t, z + 0.3),
                    rot=(t * 9, t * 7, b["th"]))
        # Smoke.
        for p in puffs:
            if fr < p["start"]:
                continue
            age = (fr - p["start"]) / 9.0
            if age > 1.0:
                continue
            fade = max(0.0, 1.0 - age) ** 0.8
            rgb = DARK_SMOKE if age < 0.4 else SMOKE
            b = blob("smoke", p["r"] * (0.6 + 1.0 * age), mat("smk%d" % (age < 0.4), rgb, alpha=0.95 * fade, rough=1.0),
                     p["seed"])
            put(b, sheet, fr, 0, offset=p["off"] + Vector((0.5 * age, 0.2 * age, 1.8 * age)))
    sheet.render(os.path.join(out, "blast.png"), samples)


def puff(out, samples):
    """The muzzle smoke (BANIMX chunk 0, 30 a second): 7 frames of 9 x 9 drawn from the gun port's
    place: a white spit, a round puff, then grey shreds blowing away."""
    sheet = kit.Sheet(7, 1, (9, 9), scale=4, ppu=PPU, elev=ELEV, catcher=False)
    rnd = random.Random(41)
    lumps = [dict(off=Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.12))),
                  dir=Vector((rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.6, 1))).normalized(),
                  seed=rnd.randint(0, 999)) for _ in range(5)]
    for fr in range(7):
        t = fr / 6.0
        for i, l in enumerate(lumps):
            if fr == 0 and i > 0:
                continue
            size = [0.09, 0.2, 0.27, 0.3, 0.26, 0.2, 0.13][fr] * (1.0 if i == 0 else 0.8)
            spread = [0.0, 0.05, 0.1, 0.17, 0.25, 0.32, 0.38][fr]
            grey = int(250 - 120 * t)
            b = blob("puff", size, mat("puff%d" % fr, (grey, grey, grey + 2), alpha=1.0 if fr < 5 else 0.8, rough=1.0,
                                       emit=0.25 if fr < 3 else 0.0), l["seed"] + fr)
            put(b, sheet, fr, 0, offset=l["off"] + l["dir"] * spread)
    sheet.render(os.path.join(out, "puff.png"), samples)


def ball(out, samples):
    """The cannon ball in flight (BANIMX 0): 4 frames of 14 x 14, the same small iron ball (the
    original's four are alike), turned a little each frame so its facets catch the light."""
    sheet = kit.Sheet(4, 1, (14, 14), scale=4, ppu=PPU, elev=ELEV, catcher=False)
    for fr in range(4):
        b = blob("ball", 0.24, mat("iron", IRON, rough=0.35, metal=0.7), 5, jitter=0.03)
        put(b, sheet, fr, 0, rot=(0.4 * fr, 0.7 * fr, 0.3 * fr))
    sheet.render(os.path.join(out, "ball.png"), samples)


# --- Smoke and fire on a ship -------------------------------------------------------------------

def smoke(out, samples):
    """BSMOKE: the burning ship's plumes, six sheets of 4 frames of 30 x 30 at 10 a second, looping,
    drawn from the plume's place on the hull: kind 0 (sheets 0-2) and kind 1 (3-5) at levels 1, 2
    and 3 (harm over 50, 66, 82). Flames at the foot (the frame's lower left, as the original's) under
    a cloud of faceted puffs rising and drifting up to the right, larger by level; kind 0 leans
    further over than kind 1. The puffs stay in place and swell and shrink through the four frames
    (each in its own phase), so the loop boils on without a jump."""
    sheet = kit.Sheet(4, 6, (30, 30), scale=4, ppu=PPU, elev=ELEV, catcher=False)
    c = math.cos(math.radians(ELEV))
    for sh in range(6):
        kind, level = sh // 3, sh % 3 + 1
        rnd = random.Random(61 + sh)
        n = [5, 9, 14][level - 1]
        lean = 0.85 if kind == 0 else 0.62
        # Lengths and widths as the screen shows them (units of 10 of the original's pixels).
        length = [0.85, 1.6, 2.15][level - 1] * (1.0 if kind == 0 else 0.8)
        width = [0.24, 0.4, 0.56][level - 1]
        puffs = []
        for i in range(n):
            s_ = (i + 0.5) / n
            puffs.append(dict(s=s_, side=rnd.uniform(-1, 1), depth=rnd.uniform(-0.3, 0.3), k=rnd.uniform(0.75, 1.15),
                              ph=rnd.uniform(0, 2 * math.pi), seed=rnd.randint(0, 999)))
        for fr in range(4):
            w = 2 * math.pi * fr / 4
            for p_ in puffs:
                s_ = p_["s"]
                u = s_ * length
                # Along the column (right and up on the screen), then across it; a height z shows
                # z cos(ELEV) up the screen, so the screen's up is z / cos(ELEV).
                ax, ay = Vector((lean, 1.0)).normalized()
                off = p_["side"] * width * (0.4 + 0.8 * s_) + 0.06 * math.sin(w + p_["ph"])
                sx = ax * (u + 0.12) + ay * off
                sy = ay * (u + 0.12) - ax * off
                pos = Vector((sx, p_["depth"], sy / c))
                r = width * (0.55 + 0.45 * s_) * p_["k"] * (0.88 + 0.16 * math.sin(w + p_["ph"]))
                fade = 1.0 if s_ < 0.75 else max(0.25, (1.0 - s_) / 0.25)
                dark = s_ < 0.3
                b = blob("smoke", r, mat("smoke%d" % dark, DARK_SMOKE if dark else SMOKE, alpha=0.95 * fade, rough=1.0),
                         p_["seed"], squash=(1.1, 1, 0.9))
                put(b, sheet, fr, sh, at=(6, 23.5), offset=pos, rot=(0, 0, p_["ph"] + 0.2 * fr))
            # The flames: faceted tongues, flickering frame by frame.
            for j in range(2 + level):
                fl = random.Random(sh * 100 + fr * 10 + j)
                h = fl.uniform(0.3, 0.55) * (0.75 + 0.2 * level)
                core = j % 2 == 0
                cone = spike("flame", Vector((0, 0, 0)), Vector((fl.uniform(-0.3, 0.5), fl.uniform(-0.2, 0.2), 1.0)), h,
                             fl.uniform(0.1, 0.17) * (0.8 + 0.15 * level),
                             mat("flamecore" if core else "flame", FLAME_CORE if core else FLAME, unlit=True))
                cone.location = cone.location + sheet.anchor(fr, sh, (6, 23.5)) + Vector((fl.uniform(-0.2, 0.2) * level ** 0.5, fl.uniform(-0.12, 0.12), 0))
                cone["cell"] = [fr, sh]
    sheet.render(os.path.join(out, "smoke.png"), samples)


# --- The white flag -----------------------------------------------------------------------------

def flag(out, samples):
    """The white flag of a struck ship or fort (BANIMX 3): 15 frames of 55 x 41 at 10 a second,
    drawn with the pole's foot near (27, 20) below the unit (sea_battle._draw_flag). The pole is
    waved from leaning right to leaning left and back, as the original's, the cloth rippling after
    it; built in the camera's plane, so it reads as the original's flag seen upright."""
    sheet = kit.Sheet(15, 1, (55, 41), scale=4, ppu=PPU, elev=ELEV, catcher=False)
    right, up = sheet.right, sheet.up
    depth = -sheet.look
    pole_m = mat("pole", (128, 84, 44))
    cloth_m = mat("flagcloth", (246, 246, 240), rough=0.9)
    foot = (24, 39)
    for fr in range(15):
        w = 2 * math.pi * fr / 15
        lean = math.radians(22) * math.cos(w)
        axis = (up * math.cos(lean) + right * math.sin(lean)).normalized()
        side = (right * math.cos(lean) - up * math.sin(lean)).normalized()
        base = sheet.anchor(fr, 0, foot, z=0)
        length = 2.9
        pole = kit.cylinder("pole", 0.07, length, pole_m, verts=6)
        rot = Vector((0, 0, 1)).rotation_difference(axis)
        pole.rotation_mode = "QUATERNION"
        pole.rotation_quaternion = rot
        pole.location = base + axis * (length / 2)
        pole["cell"] = [fr, 0]
        knob = blob("knob", 0.11, pole_m, 1, jitter=0.0)
        knob.location = base + axis * (length + 0.05)
        knob["cell"] = [fr, 0]
        # The cloth: a grid hanging from the pole's top half, waving in depth and lagging the swing.
        cols, rows = 7, 4
        fw, fh = 1.65, 1.15
        top = base + axis * (length - 0.08)
        verts, faces = [], []
        for r in range(rows + 1):
            for c in range(cols + 1):
                u, v = c / cols, r / rows
                wave = 0.24 * u * math.sin(2 * math.pi * (1.1 * u) - w * 2 + 0.4 * v)
                droop = 0.25 * u * u * (1 + math.sin(w)) * 0.5
                lag = -0.35 * u * math.sin(lean) * 1.5
                p = top + side * (u * fw) - axis * (v * fh + droop + lag * 0.3) + depth * wave + axis * (u * 0.18 * math.sin(w + u * 3))
                verts.append(p)
        for r in range(rows):
            for c in range(cols):
                a = r * (cols + 1) + c
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
        cl = kit.mesh_object("cloth", verts, faces, cloth_m)
        cl["cell"] = [fr, 0]
    sheet.render(os.path.join(out, "flag.png"), samples)


SUBJECTS = {"sink": sink, "wreck": wreck, "ram": ram, "splash": splash, "blast": blast, "puff": puff,
            "ball": ball, "smoke": smoke, "flag": flag}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    samples = int(opts.get("samples", 48))
    os.makedirs(out, exist_ok=True)
    for subject in [a for a in argv[1:] if "=" not in a]:
        kit.reset()
        _mats.clear()
        SUBJECTS[subject](out, samples)


if __name__ == "__main__":
    main()
