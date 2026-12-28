"""The battle's sea life (BFUN, assets/battle/fun_0..10.png) as low-poly renders, each sheet in the
original's grid (sea_battle.gd SEA_LIFE_ART and KRAKEN) and its creature where the original's is in
every frame (the pixel paths below were measured from the original's sheets, 2026-12-11). Lit and
seen as the ships are (kit.py); what lies under the sea's surface shows faded through it.

    0, 1   a dolphin leaping across, left to right and back (36 x 17, 15 frames)
    2, 3   a shark's fin circling, clockwise and back (76 x 49, 18 frames)
    4      the kraken dragging a ship down (79 x 79, 10 frames, centred on the ship)
    5      rings spreading on the water (49 x 35, 11 frames)
    6      the kraken's arms rising and sinking again (58 x 42, 8 frames)
    7, 8   a whale surfacing, spouting and diving, its flukes last (79 x 33, 22 frames)
    9, 10  a school of fish crossing (56 x 38, 16 frames)

The odd sheet of each pair is the even one's path mirrored left for right, rendered (not flipped) so
the light still falls from the same side. The creatures are Tripo models (models/, models.json): the
whale, the dolphin, the shark, the fish and the kraken's head; the kraken's long arms, which move from
frame to frame, are built here.

    Blender -b -P render_life.py -- OUT_DIR [CHUNK ...] [samples=N]

writes OUT_DIR/fun_<chunk>.png and its shadow and interleaved twins; sheets.py lays them into the
game's fun_<chunk>.png.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import render_fx as fx  # noqa: E402
import render_ships as rs  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIT = json.load(open(os.path.join(HERE, "fit.json")))
PPU, ELEV = FIT["ppu"], FIT["elev"]
SCALE = 4
# How much of what lies under the surface the sea hides (1 hides it all).
MURK = 0.72

ART = {0: (36, 17, 15), 1: (36, 17, 15), 2: (76, 49, 18), 3: (76, 49, 18), 4: (79, 79, 10),
       5: (49, 35, 11), 6: (58, 42, 8), 7: (79, 33, 22), 8: (79, 33, 22), 9: (56, 38, 16), 10: (56, 38, 16)}

# The original's dolphin is brown (about 105 75 50 lit), its whale navy, its kraken black: what the
# models' own colours are multiplied by to come there.
DOLPHIN_TINT = (1.0, 0.74, 0.56)
# The shark's body under the surface, dark so it reads as a shadow there.
SHARK_DEEP_TINT = (0.24, 0.25, 0.3)
KRAKEN_SKIN, KRAKEN_SUCKER = (54, 42, 60), (150, 92, 104)


# --- Building blocks ------------------------------------------------------------------------------

class Mesh:
    """A mesh gathered face by face with a colour per face (flat, faceted)."""

    def __init__(self):
        self.verts, self.faces, self.cols = [], [], []

    def add(self, pts, rgb):
        base = len(self.verts)
        self.verts += [tuple(p) for p in pts]
        self.faces.append(tuple(range(base, base + len(pts))))
        self.cols.append(rgb)

    def object(self, name, rough=0.6):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        me.update()
        attr = me.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
        for poly, rgb in zip(me.polygons, self.cols):
            c = kit.srgb(*rgb)
            for li in poly.loop_indices:
                attr.data[li].color = c
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        me.materials.append(kit.vertex_colour_material(name + "_vc", rough=rough))
        # Shared corners merged, so the faces join up (the colours stay per face).
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        return obj


def sea_model(name, length, turn=-90.0):
    """models/<name>.glb along +x (turn is what brings its head there: an image to model comes facing
    +y), length long, the middle of its box at the origin, flat-shaded."""
    obj = kit.import_joined(os.path.join(HERE, "models", name + ".glb"))
    obj.name = name
    me = obj.data
    me.transform(Matrix.Rotation(math.radians(turn), 4, "Z"))
    lo, hi = box(me)
    me.transform(Matrix.Scale(length / (hi.x - lo.x), 4) @ Matrix.Translation(-(lo + hi) / 2))
    me.update()
    for p in me.polygons:
        p.use_smooth = False
    return obj


def box(me):
    return (Vector([min(v.co[i] for v in me.vertices) for i in range(3)]),
            Vector([max(v.co[i] for v in me.vertices) for i in range(3)]))


def tint(obj, rgb):
    """The model's own colours multiplied by rgb (linear), on materials of its own."""
    for slot in obj.material_slots:
        slot.material = slot.material.copy()
        nt = slot.material.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rgb
        nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, mul.inputs[0])
        nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
    return obj


def dolphin_model(length=1.4):
    return tint(sea_model("dolphin", length), DOLPHIN_TINT)


def shark_model(length=2.1):
    """The shark's dark body along +x, its fin's foot at the origin's height, and its dorsal fin by
    itself, drawn taller than the model's (FIN_TALL) as the original's is; only the fin rides above
    the sea."""
    body = sea_model("shark", length)
    lo, hi = box(body.data)
    # The dorsal fin: the highest point of the middle half, and the back under it.
    mid = [v.co for v in body.data.vertices if abs(v.co.x) < 0.25 * length]
    tip = max(mid, key=lambda c: c.z)
    foot = lo.z + (tip.z - lo.z) * FIN_FOOT
    fin = body.copy()
    fin.data = body.data.copy()
    bpy.context.scene.collection.objects.link(fin)
    bm = bmesh.new()
    bm.from_mesh(fin.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) > 0.3 * length], context="FACES")
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, foot), plane_no=(0, 0, 1),
                           clear_inner=True)
    bm.to_mesh(fin.data)
    bm.free()
    fin.data.transform(Matrix.Diagonal((FIN_LONG, 1.3, FIN_TALL, 1)) @ Matrix.Translation((-tip.x, 0, -foot)))
    fin.data.transform(Matrix.Translation((-0.1 * length, 0, 0)))
    return tint(body, SHARK_DEEP_TINT), fin


# Where the fin leaves the back, as a share of the height from the belly fins to its tip; how much
# taller and longer than the model's it is drawn.
FIN_FOOT, FIN_TALL, FIN_LONG = 0.68, 3.0, 2.0


def fish_model(length=0.95):
    return sea_model("fish", length)


TAIL_ROOT, TAIL_FLUKES = -0.22, -0.36


def whale_model(length=3.1):
    """The Tripo whale (models/whale.glb) along +x, its head forward, length long, its middle at the
    origin and its back's top at about +0.3 of its height."""
    obj = kit.import_joined(os.path.join(HERE, "models", "whale.glb"))
    obj.name = "whale"
    vs = [v.co for v in obj.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    size = hi - lo
    # The longest side of the plan is the whale's length; turn it to run along x.
    if size.y > size.x:
        obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
        vs = [v.co for v in obj.data.vertices]
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        size = hi - lo
    mid = (lo + hi) / 2
    k = length / size.x
    obj.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-mid))
    if HEAD_SIGN < 0:
        obj.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
    # The model swims with its tail raised; its spine (the median height of each slice along x) is
    # drawn straight, so the whole back lies at the surface and the flukes flat.
    me = obj.data
    bins = 24
    xs = [[] for _ in range(bins)]
    for v in me.vertices:
        i = min(bins - 1, max(0, int((v.co.x / length + 0.5) * bins)))
        xs[i].append(v.co.z)
    spine = []
    for zs in xs:
        zs = sorted(zs)
        spine.append(zs[len(zs) // 2] if zs else None)
    for i in range(bins):
        if spine[i] is None:
            spine[i] = next(z for z in spine[i:] + spine[::-1] if z is not None)
    spine = [sum(spine[max(0, i - 1):i + 2]) / len(spine[max(0, i - 1):i + 2]) for i in range(bins)]

    def at(x):
        f = (x / length + 0.5) * bins - 0.5
        i = int(math.floor(f))
        t = f - i
        a, b = spine[max(0, min(bins - 1, i))], spine[max(0, min(bins - 1, i + 1))]
        return a + (b - a) * t

    for v in me.vertices:
        v.co.z -= at(v.co.x)
    # Its flukes are bent and twisted as well. The plane through them is turned to lie flat across
    # the body, the turn growing along the tail's stalk (TAIL_ROOT..TAIL_FLUKES, shares of the length).
    tail = np.array([v.co for v in me.vertices if v.co.x < TAIL_FLUKES * length])
    axes = np.linalg.svd(tail - tail.mean(axis=0), full_matrices=False)[2]
    across, up = Vector(axes[0]), Vector(axes[2])
    across, up = across * (1 if across.y > 0 else -1), up * (1 if up.z > 0 else -1)
    turn = Matrix((across.cross(up), across, up)).to_quaternion()
    print("whale: flukes turned by %.0f degrees" % math.degrees(turn.angle))
    root = Vector((TAIL_FLUKES * length, 0, 0))
    for v in me.vertices:
        k = min(1.0, max(0.0, (TAIL_ROOT * length - v.co.x) / ((TAIL_ROOT - TAIL_FLUKES) * length)))
        if k > 0.0:
            v.co = root + Quaternion().slerp(turn, k) @ (v.co - root)
    # The back's top at the middle stands WHALE_BACK above the origin.
    top = max(v.co.z for v in me.vertices if abs(v.co.x) < 0.15 * length)
    me.transform(Matrix.Translation((0, 0, WHALE_BACK - top)))
    me.update()
    for p in me.polygons:
        p.use_smooth = False
    return obj


WHALE_BACK = 0.42


# The Tripo whale's head: +1 if it looks along +x after import, -1 if along -x (checked by eye on a
# preview, preview_whale).
HEAD_SIGN = 1


def tube(m, pts, radii, outer, inner, sides=6):
    """A tapering tube along pts (a tentacle): parallel-transported rings, the side facing the way the
    tube curls (its suckers) in `inner`, the rest in `outer`; closed at the base, pointed at the tip."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tans = []
    for i in range(n):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        tans.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(ref).normalized()
    rings, frames = [], []
    for i in range(n):
        if i:
            q = tans[i - 1].rotation_difference(tans[i])
            nrm = (q @ nrm).normalized()
        bi = tans[i].cross(nrm).normalized()
        ring = [pts[i] + radii[i] * (math.cos(2 * math.pi * j / sides) * nrm + math.sin(2 * math.pi * j / sides) * bi)
                for j in range(sides)]
        rings.append(ring)
        frames.append((nrm, bi))
    for i in range(n - 1):
        # The way the tube bends here.
        bend = tans[min(n - 1, i + 1)] - tans[max(0, i - 1)]
        for j in range(sides):
            k = (j + 1) % sides
            c = (rings[i][j] + rings[i][k] + rings[i + 1][j] + rings[i + 1][k]) / 4
            out = (c - (pts[i] + pts[i + 1]) / 2).normalized()
            m.add([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]],
                  inner if bend.length > 1e-4 and out.dot(bend.normalized()) > 0.45 else outer)
    c = pts[0]
    for j in range(sides):
        m.add([c, rings[0][(j + 1) % sides], rings[0][j]], outer)


def curl(length, rise, curl_amount, n=26):
    """A tentacle's line in its own plane, (along, up) pairs: it leaves the water at `rise` (radians
    above the horizontal) and runs nearly straight, then hooks over towards its tip; curl_amount is
    the whole turn (radians), most of it in the last third."""
    pts = [(0.0, 0.0)]
    phi = rise
    ds = length / n
    for i in range(n):
        s = (i + 0.5) / n
        phi -= curl_amount * (0.12 + 0.88 * 4 * s ** 3) / n
        x, z = pts[-1]
        pts.append((x + math.cos(phi) * ds, z + math.sin(phi) * ds))
    return pts


def tentacle(m, base, yaw, length, rise, curl_amount, r0=0.16, sink=0.3):
    """A tentacle rising from base (its foot `sink` under the water) towards yaw, curling over."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    up = Vector((0, 0, 1))
    pts = [Vector(base) + d * u + up * (z - sink) for u, z in curl(length, rise, curl_amount)]
    n = len(pts)
    radii = [r0 * (1 - i / (n - 1)) ** 0.85 + 0.012 for i in range(n)]
    tube(m, pts, radii, KRAKEN_SKIN, KRAKEN_SUCKER)


def reach(m, base, target, height, r0=0.15, n=20, hook=0.5):
    """A tentacle from base arching over to target (a point it grips), its tip hooking down past it."""
    base, target = Vector(base), Vector(target)
    mid = (base + target) / 2 + Vector((0, 0, height))
    past = target + (target - base).normalized() * hook * 0.5 + Vector((0, 0, -hook))
    pts = []
    for i in range(n):
        t = i / (n - 1)
        if t < 0.8:
            u = t / 0.8
            p = (1 - u) ** 2 * base + 2 * (1 - u) * u * mid + u * u * target
        else:
            u = (t - 0.8) / 0.2
            p = target.lerp(past, u)
        pts.append(p)
    radii = [r0 * (1 - i / (n - 1)) ** 0.8 + 0.012 for i in range(n)]
    tube(m, pts, radii, KRAKEN_SKIN, KRAKEN_SUCKER)


def kraken_model(r):
    """The kraken's head (models/kraken_head.glb, its short arms round it) for a mantle of radius r:
    its eyes towards the camera (-y) and glowing, the water at its short arms when it is up."""
    obj = kit.import_joined(os.path.join(HERE, "models", "kraken_head.glb"))
    obj.name = "kraken"
    me = obj.data
    me.transform(Matrix.Rotation(math.radians(-24), 4, "Z"))
    lo, hi = box(me)
    k = 1.9 * r / (hi.z - lo.z)
    me.transform(Matrix.Translation((0, 0, -0.55 * r)) @ Matrix.Scale(k, 4)
                 @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    for p in me.polygons:
        p.use_smooth = False
    for slot in obj.material_slots:
        nt = slot.material.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        colour = bsdf.inputs["Base Color"].links[0].from_socket
        split = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(colour, split.inputs[0])
        red = nt.nodes.new("ShaderNodeMath")
        red.operation = "SUBTRACT"
        nt.links.new(split.outputs[0], red.inputs[0])
        nt.links.new(split.outputs[1], red.inputs[1])
        glow = nt.nodes.new("ShaderNodeMath")
        glow.operation = "MULTIPLY_ADD"
        glow.use_clamp = False
        glow.inputs[1].default_value, glow.inputs[2].default_value = 12.0, -1.2
        nt.links.new(red.outputs[0], glow.inputs[0])
        cap = nt.nodes.new("ShaderNodeClamp")
        cap.inputs["Max"].default_value = 4.0
        nt.links.new(glow.outputs[0], cap.inputs[0])
        nt.links.new(colour, bsdf.inputs["Emission Color"])
        nt.links.new(cap.outputs[0], bsdf.inputs["Emission Strength"])
    kit.hide(obj)
    return obj


def place(obj, m, cell):
    obj.matrix_world = m
    obj["cell"] = list(cell)
    return obj


def foam(sheet, cell, at_px, r, alpha, unseen, seed, z=0.0, n=8):
    d = fx.foam_disc("foam", r, alpha, FOAM_MAT[0], n=n, seed=seed)
    d.matrix_world = Matrix.Translation(sheet.anchor(cell[0], cell[1], at_px) + Vector((0, 0, z)))
    d["cell"] = list(cell)
    unseen.append(d)
    return d


def ring(sheet, cell, at_px, a, b, width, alpha, unseen, seed, yaw=0.0, offset=(0, 0, 0), n=40, wobble=0.06):
    """A soft band of foam round an ellipse (semi-axes a, b in the plan, turned by yaw): clear at
    both edges, alpha along its middle, a little uneven."""
    rnd = random.Random(seed)
    phase = rnd.uniform(0, 2 * math.pi)
    verts, faces, fa = [], [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1.0 + wobble * math.sin(3 * t + phase) + rnd.uniform(-wobble, wobble) * 0.4
        c, s_ = math.cos(t), math.sin(t)
        for dw, aa in ((0.0, 0.0), (width * 0.4, alpha), (width, 0.0)):
            verts.append(((a + dw) * c * k, (b + dw) * s_ * k, 0.02))
            fa.append(aa)
    for i in range(n):
        j, k2 = 3 * i, 3 * ((i + 1) % n)
        faces += [(j, k2, k2 + 1, j + 1), (j + 1, k2 + 1, k2 + 2, j + 2)]
    obj = kit.mesh_object("ring", verts, faces, FOAM_MAT[0])
    attr = obj.data.attributes.new("fa", "FLOAT", "POINT")
    for i, v in enumerate(fa):
        attr.data[i].value = v
    obj.matrix_world = Matrix.Translation(sheet.anchor(cell[0], cell[1], at_px) + Vector(offset)) @ Matrix.Rotation(yaw, 4, "Z")
    obj["cell"] = list(cell)
    unseen.append(obj)
    return obj


def soft_ring(sheet, cell, at_px, r, width, alpha, unseen, seed, n=48, wobble=0.03):
    """A round ripple on the water: a band clear at both edges and alpha at its middle."""
    rnd = random.Random(seed)
    verts, faces, fa = [], [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1.0 + wobble * math.sin(3 * t + rnd.uniform(0, 0.3)) + rnd.uniform(-wobble, wobble) * 0.3
        c, s_ = math.cos(t) * k, math.sin(t) * k
        for rr, aa in ((r - width / 2, 0.0), (r, alpha), (r + width / 2, 0.0)):
            verts.append((rr * c, rr * s_, 0.02))
            fa.append(aa)
    for i in range(n):
        j, k2 = 3 * i, 3 * ((i + 1) % n)
        faces += [(j, k2, k2 + 1, j + 1), (j + 1, k2 + 1, k2 + 2, j + 2)]
    obj = kit.mesh_object("ripple", verts, faces, FOAM_MAT[0])
    attr = obj.data.attributes.new("fa", "FLOAT", "POINT")
    for i, v in enumerate(fa):
        attr.data[i].value = v
    obj.matrix_world = Matrix.Translation(sheet.anchor(cell[0], cell[1], at_px))
    obj["cell"] = list(cell)
    unseen.append(obj)
    return obj


def ribbon(points, widths, alphas, cell, unseen, z=0.021):
    """A flat band of foam along points (on the water, in the scene), widths across and alphas along
    it, its edges clear: a wake."""
    verts, faces, fa = [], [], []
    n = len(points)
    for i, p in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(n - 1, i + 1)]
        d = Vector((b.x - a.x, b.y - a.y, 0))
        if d.length < 1e-6:
            d = Vector((1, 0, 0))
        d.normalize()
        side = Vector((-d.y, d.x, 0)) * widths[i]
        base = Vector((p.x, p.y, z))
        verts += [base - side, base, base + side]
        fa += [0.0, alphas[i], 0.0]
    for i in range(n - 1):
        j, k = 3 * i, 3 * (i + 1)
        faces += [(j, k, k + 1, j + 1), (j + 1, k + 1, k + 2, j + 2)]
    obj = kit.mesh_object("wake", verts, faces, FOAM_MAT[0])
    attr = obj.data.attributes.new("fa", "FLOAT", "POINT")
    for i, v in enumerate(fa):
        attr.data[i].value = v
    obj["cell"] = list(cell)
    unseen.append(obj)
    return obj


def droplets(sheet, cell, at_px, n, spread, height, t, unseen, seed, size=0.07):
    """Spray thrown up from a point, t (0..1) along its flight."""
    rnd = random.Random(seed)
    for _ in range(n):
        th = rnd.uniform(0, 2 * math.pi)
        v = rnd.uniform(0.4, 1.0) * spread
        vz = rnd.uniform(0.6, 1.0) * height
        z = vz * 4 * t * (1 - t)
        if z <= 0.01:
            continue
        b = fx.blob("drop", size * rnd.uniform(0.7, 1.3), fx.mat("spray", fx.SPRAY, alpha=0.9 * (1 - 0.5 * t), rough=0.5,
                                                                   emit=0.4), rnd.randint(0, 999))
        b.location = sheet.anchor(cell[0], cell[1], at_px) + Vector((math.cos(th) * v * t, math.sin(th) * v * t, z))
        b["cell"] = list(cell)
        unseen.append(b)


FOAM_MAT = [None]


def plan(px_from, px_to):
    """The plan's direction (radians) of a move between two pixels of a frame on the water."""
    dx = (px_to[0] - px_from[0]) / PPU
    dy = -(px_to[1] - px_from[1]) / PPU / math.sin(math.radians(ELEV))
    return math.atan2(dy, dx)


def mirror_px(p, w):
    return (w - p[0], p[1])


def mirror_yaw(yaw):
    return math.pi - yaw


def new_sheet(chunk, catcher=True):
    w, h, n = ART[chunk]
    sheet = kit.Sheet(n, 1, (w, h), scale=SCALE, ppu=PPU, elev=ELEV, catcher=catcher)
    kit.cut_plane(0.0, strength=MURK)
    FOAM_MAT[0] = rs.foam_material()
    return sheet


# --- The creatures --------------------------------------------------------------------------------

def dolphin(out, samples, chunk):
    """BFUN 0 and 1: a dolphin leaping out of the sea and back in, 18 of the original's pixels on,
    its arc's top at the frame's top; frame 0 the splash where it breaks out, frame 14 the rings
    where it went in."""
    w, h, n = ART[chunk]
    mirror = chunk == 1
    sheet = new_sheet(chunk)
    body = dolphin_model()
    kit.hide(body)
    unseen = []
    start, end = (11.5, 10.5), (29.5, 10.5)
    if mirror:
        start, end = mirror_px(start, w), mirror_px(end, w)
    yaw = plan(start, end)
    run = abs(end[0] - start[0]) / PPU
    height = 0.95
    for fr in range(n):
        cell = (fr, 0)
        if 1 <= fr <= 13:
            t = -0.1 + 1.2 * (fr - 1) / 12.0
            mid = ((start[0] + end[0]) / 2, start[1])
            base = sheet.anchor(fr, 0, mid)
            along = Vector((math.cos(yaw), math.sin(yaw), 0))
            p = base + along * (run * (t - 0.5)) + Vector((0, 0, height * 4 * t * (1 - t) - 0.05))
            pitch = math.atan2(height * 4 * (1 - 2 * t), run)
            cp = kit.link_copy(body, cell=cell)
            place(cp, Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y"), cell)
        # The sea broken where it leaves and where it goes in.
        if fr <= 5:
            k = fr / 5.0
            ring(sheet, cell, start, 0.15 + 0.5 * k, (0.15 + 0.5 * k) * 0.8, 0.12 + 0.15 * k, 0.6 * (1 - k), unseen, fr, yaw)
            if fr <= 3:
                foam(sheet, cell, start, 0.3 - 0.05 * fr, 0.75 - 0.15 * fr, unseen, fr)
                droplets(sheet, cell, start, 6, 0.6, 0.55, 0.3 + fr * 0.22, unseen, 10 + fr, 0.05)
        if fr >= 11:
            k = (fr - 11) / 3.0
            ring(sheet, cell, end, 0.15 + 0.5 * k, (0.15 + 0.5 * k) * 0.8, 0.12 + 0.15 * k, 0.6 * (1 - 0.7 * k), unseen,
                 20 + fr, yaw)
            foam(sheet, cell, end, 0.3, 0.7 - 0.2 * k, unseen, 20 + fr)
            if fr <= 13:
                droplets(sheet, cell, end, 6, 0.6, 0.5, 0.25 + k * 0.5, unseen, 30 + fr, 0.05)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


# The fin's place in each frame (the original's, measured from fun_2): one lap clockwise in 12
# frames round a ring, then half of it again; fun_3 is the same mirrored.
SHARK_PATH = [(14, 13), (21, 8), (35, 5), (55, 9), (62, 15), (67, 24), (57, 33), (47, 38), (34, 39), (19, 36), (12, 31),
              (9, 23), (13, 13), (21, 7), (35, 4), (55, 11), (62, 16), (67, 25)]


def path_at(path, f):
    """A point along a path of frame positions at a fractional frame (Catmull-Rom)."""
    f = max(0.0, min(len(path) - 1.0, f))
    i = int(math.floor(f))
    t = f - i
    p = [path[max(0, min(len(path) - 1, i + k))] for k in (-1, 0, 1, 2)]
    return tuple(0.5 * ((2 * p[1][c]) + (-p[0][c] + p[2][c]) * t + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * t * t
                        + (-p[0][c] + 3 * p[1][c] - 3 * p[2][c] + p[3][c]) * t ** 3) for c in (0, 1))


def shark(out, samples, chunk):
    """BFUN 2 and 3: a shark circling, its fin cutting the water with a white wake behind it and its
    body a dark shape under the surface; it comes up in frame 0 and goes down in frame 17."""
    w, h, n = ART[chunk]
    mirror = chunk == 3
    path = [mirror_px(p, w) if mirror else p for p in SHARK_PATH]
    sheet = new_sheet(chunk)
    body, fin_obj = shark_model()
    kit.hide(body)
    kit.hide(fin_obj)
    unseen = []
    for fr in range(n):
        cell = (fr, 0)
        a, b = path_at(path, fr - 0.3), path_at(path, fr + 0.3)
        yaw = plan(a, b)
        up = [0.35, 0.8] + [1.0] * (n - 4) + [0.8, 0.35]
        k = up[fr]
        at = sheet.anchor(fr, 0, path[fr] if fr < len(path) else path[-1])
        # The fin's foot sits on the water a little behind where the body's middle runs.
        rise = 0.6 * k - 0.6 + (1.0 - k) * -0.1
        m = Matrix.Translation(at + Vector((0, 0, rise))) @ Matrix.Rotation(yaw, 4, "Z")
        place(kit.link_copy(fin_obj, cell=cell), m, cell)
        place(kit.link_copy(body, cell=cell), m @ Matrix.Translation((0.25, 0, -0.32)), cell)
        # The wake: a band of foam where the fin has been, widening and fading behind it.
        pts, widths, alphas = [], [], []
        for j in range(0, 25):
            d = j * 0.15
            if fr - d < -0.1:
                break
            pts.append(sheet.anchor(fr, 0, path_at(path, fr - d)))
            widths.append(0.07 + 0.035 * j)
            alphas.append(0.62 * (1 - j / 25.0) ** 1.3 * (0.6 if fr - d < 0.5 else 1.0))
        if len(pts) >= 2:
            ribbon(pts, widths, alphas, cell, unseen)
        # The bow wave round the fin's foot.
        ring(sheet, cell, path[fr], 0.2, 0.1, 0.12, 0.55 * k, unseen, 100 + fr, yaw)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


def ripples(out, samples, chunk=5):
    """BFUN 5: rings spreading over the water from a point, one after another, fading as they go
    (as the original's, the widest about 18 of its pixels across the middle), and bubbles at the
    middle while they come; by the last frame little is left."""
    w, h, n = ART[chunk]
    sheet = new_sheet(chunk)
    unseen = []
    mid = (w / 2.0 - 0.5, h / 2.0 + 0.5)
    births = [0, 2, 4, 6]
    for fr in range(n):
        cell = (fr, 0)
        for i, b0 in enumerate(births):
            age = fr - b0
            if age < 0:
                continue
            r = 0.2 + 0.3 * age
            fade = max(0.0, 1.0 - age / 6.5) * max(0.0, min(1.0, (n - fr) / 3.0))
            if fade <= 0.02 or r > 1.85:
                continue
            soft_ring(sheet, cell, mid, r, 0.12 + 0.04 * age, 0.55 * fade, unseen, fr * 7 + i)
        if fr < 7:
            rnd = random.Random(fr)
            for j in range(3):
                foam(sheet, cell, (mid[0] + rnd.uniform(-3, 3), mid[1] + rnd.uniform(-2, 2)), rnd.uniform(0.06, 0.12),
                     0.6 * (1 - fr / 7.0), unseen, fr * 13 + j, n=6)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


# The kraken's arms (fun_6): how far up each frame (0..1), and the mantle's height.
ARM_GROW = [0.18, 0.4, 0.68, 0.88, 1.0, 0.72, 0.45, 0.16]


def kraken_arms(out, samples, chunk=6):
    """BFUN 6, the kraken's arm: its mantle heaves up with two red eyes and three arms rear out of the
    sea round it, curl over at the top (frame 4) and sink back."""
    w, h, n = ART[chunk]
    sheet = new_sheet(chunk)
    unseen = []
    mid = (31.0, 28.0)
    # Each arm curls in a plane across the line of sight (yaw near 0 or 180 degrees), so the camera
    # sees its hook as the original draws it.
    arms = [  # yaw (degrees), foot offset (units), length, rise (degrees), curl (degrees)
        (195, (-0.45, 0.1), 4.8, 97, 300),
        (-10, (0.05, 0.35), 3.7, 94, 280),
        (170, (-0.9, -0.35), 1.9, 50, 200),
        (15, (0.85, -0.1), 1.6, 45, 190),
    ]
    r = 0.55
    kraken = kraken_model(r)
    for fr in range(n):
        cell = (fr, 0)
        g = ARM_GROW[fr]
        # Past the top the arms sink back, their feet going down.
        down = 0.0 if fr <= 4 else (fr - 4) * 0.35
        base = sheet.anchor(fr, 0, mid)
        hz = -1.4 * r + 0.84 * min(1.0, g * 1.2) - down * 0.5
        place(kit.link_copy(kraken, cell=cell), Matrix.Translation(base + Vector((0.3, 0.05, hz))), cell)
        m = Mesh()
        for i, (yaw, off, length, rise, cu) in enumerate(arms):
            gg = max(0.0, min(1.0, g * (1.1 if i < 2 else 1.0) - 0.06 * i))
            if gg <= 0.05:
                continue
            tentacle(m, base + Vector((off[0], off[1], 0)), math.radians(yaw), length * (0.25 + 0.75 * gg), math.radians(rise),
                     math.radians(cu) * (0.45 + 0.55 * gg), r0=0.16 + 0.03 * (i < 2), sink=0.25 + down)
        if m.faces:
            m.object("arms", rough=0.45)["cell"] = list(cell)
        ring(sheet, cell, mid, 0.9 + 0.7 * g, 0.6 + 0.4 * g, 0.4, 0.5, unseen, fr)
        rnd = random.Random(40 + fr)
        for j in range(5):
            foam(sheet, cell, (mid[0] + rnd.uniform(-10, 10), mid[1] + rnd.uniform(-4, 4)), rnd.uniform(0.15, 0.3), 0.55,
                 unseen, fr * 17 + j)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


def half_hull(hull, keep_bow):
    """A copy of hull (baked) cut at its middle: the bow half (+x) or the stern half."""
    cp = hull.copy()
    cp.data = hull.data.copy()
    bpy.context.scene.collection.objects.link(cp)
    bm = bmesh.new()
    bm.from_mesh(cp.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0),
                           clear_inner=keep_bow, clear_outer=not keep_bow)
    bm.to_mesh(cp.data)
    bm.free()
    kit.hide(cp)
    return cp


def kraken_ship(out, samples, chunk=4):
    """BFUN 4, the kraken taking a ship, centred on the ship as sea_battle draws it: the ship as on
    the ship sheets (the frigate, bare of sails as the original's), arms rise round it and grip it,
    the mantle heaves up beside it with its red eyes, the hull breaks in two and both halves go down
    by their broken ends, the masts last; frame 9 is the foam and a little wreckage."""
    w, h, n = ART[chunk]
    sheet = new_sheet(chunk)
    unseen = []
    hull = rs.load_hull("frigate", (200, 200, 200), bare=True)
    f = FIT["hulls"]["frigate"]
    size = f["size"]
    hull.data.transform(Matrix.Scale(size, 4))
    kit.hide(hull)
    bow, stern = half_hull(hull, True), half_hull(hull, False)
    heading = 12
    turn = rs.heading_turn(heading)
    mid_px = (w / 2 + f["dx"], h / 2 + f["dy"])
    fmat = FOAM_MAT[0]
    L = 10.4 * size
    r = 0.75
    kraken = kraken_model(r)
    for fr in range(n):
        cell = (fr, 0)
        at = sheet.anchor(fr, 0, mid_px)
        rot = Matrix.Rotation(turn, 4, "Z")
        fwd = rot @ Vector((1, 0, 0))
        side = rot @ Vector((0, 1, 0))
        # The hull: whole and rocking in frames 0-2, broken from 3 (its halves sinking by the break).
        if fr <= 2:
            roll = math.radians([0, 4, 9][fr])
            cp = kit.link_copy(hull, cell=cell)
            place(cp, Matrix.Translation(at + Vector((0, 0, -0.1 * fr))) @ rot @ Matrix.Rotation(roll, 4, "X"), cell)
        elif fr <= 8:
            t = (fr - 3) / 5.0
            v = math.radians(14 + 26 * t)
            drop = 0.3 + 2.6 * t ** 1.3
            gap = 0.15 + 0.3 * t
            for half, s in ((bow, 1), (stern, -1)):
                if fr == 8 and s < 0:
                    continue
                m = (Matrix.Translation(at + fwd * (s * gap) + Vector((0, 0, -drop * (1.0 if s > 0 else 1.15))))
                     @ rot @ Matrix.Rotation(s * -v, 4, "Y") @ Matrix.Rotation(math.radians(10 + 12 * t), 4, "X"))
                place(kit.link_copy(half, cell=cell), m, cell)
        # The kraken.
        g = [0.15, 0.4, 0.7, 0.9, 1.0, 1.0, 0.95, 0.75, 0.45, 0.0][fr]
        head_at = at - side * 1.6 - fwd * 0.6 + Vector((0, 0, 0))
        if g > 0:
            hz = -1.4 * r + (1.0 if fr >= 2 else 0.5 * fr) * min(1.0, g * 1.1) - (0.5 if fr >= 8 else 0.0)
            place(kit.link_copy(kraken, cell=cell), Matrix.Translation(head_at + Vector((0, 0, hz)))
                  @ Matrix.Rotation(0.25, 4, "Z"), cell)
            m = Mesh()
            sink_t = 0 if fr <= 2 else (fr - 3) / 5.0
            deck = Vector((0, 0, max(0.2, 0.9 - 2.4 * sink_t)))
            # Arms from the far side curling over the deck, and from the head reaching across it.
            grips = [(-0.25, 1.2), (0.15, 1.0), (0.4, -1.3)]
            for i, (u, fside) in enumerate(grips):
                gg = max(0.0, min(1.0, g * 1.3 - 0.25 * i))
                if gg < 0.1:
                    continue
                target = at + fwd * (u * L) + deck
                base = target + side * fside * 0.9 + Vector((0, 0, -0.3))
                reach(m, base, target + side * (-fside * 0.25) * gg, 0.9 * gg + 0.3, r0=0.17, hook=0.45 * gg)
            for i, (u, ht) in enumerate([(-0.15, 1.3), (0.2, 1.0)]):
                gg = max(0.0, min(1.0, g * 1.4 - 0.3 - 0.2 * i))
                if gg < 0.1:
                    continue
                target = at + fwd * (u * L) + deck + side * 0.2
                reach(m, head_at + side * 0.3 + fwd * (0.3 * (i * 2 - 1)) + Vector((0, 0, 0.1)), target, ht * gg, r0=0.2,
                      hook=0.5 * gg)
            # One arm rearing free and curling at the top.
            if fr >= 3:
                tentacle(m, head_at - fwd * 0.7, math.atan2(-fwd.y, -fwd.x) + 0.5, 2.6 * g, math.radians(82),
                         math.radians(240) * g, r0=0.17, sink=0.25)
            if m.faces:
                m.object("arms", rough=0.45)["cell"] = list(cell)
        # The sea churned round it all.
        ring(sheet, cell, mid_px, L * 0.5 * (1.0 - 0.35 * fr / 9) + 0.4, 1.4 + 0.2 * fr / 9, 0.3 + 0.05 * fr,
             0.5 * (1 - 0.3 * fr / 9), unseen, fr, turn)
        rnd = random.Random(70 + fr)
        for j in range(4 + fr):
            off = fwd * rnd.uniform(-0.45, 0.45) * L + side * rnd.uniform(-1.6, 1.4)
            d = fx.foam_disc("churn", rnd.uniform(0.25, 0.5), 0.5, fmat, seed=rnd.randint(0, 999))
            d.matrix_world = Matrix.Translation(at + off)
            d["cell"] = list(cell)
            unseen.append(d)
        if fr == 9:
            for j in range(4):
                p = fx.plank("plank", rnd.uniform(0.5, 0.9), 0.16, fx.WOOD, j)
                p.matrix_world = Matrix.Translation(at + fwd * rnd.uniform(-1.5, 1.5) + side * rnd.uniform(-0.8, 0.8)
                                                    + Vector((0, 0, 0.03))) @ Matrix.Rotation(rnd.uniform(0, 3), 4, "Z")
                p["cell"] = list(cell)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


# The whale's middle in each frame (the original's fun_7, its body measured: it comes up at the
# left, swims 4 pixels a frame, and sounds at the right, its flukes last at x 62 to 72).
WHALE_X = [10, 11.5, 14, 17, 21, 25, 29, 33, 37, 41, 45, 49, 53, 55, 57, 59.5, 64, 67, 69, 71, 72.5, 74]
WHALE_Z = [-0.5, -0.25, -0.05] + [0.12] * 9 + [0.02, -0.1, -0.15, -0.15, -0.25, -0.35, -0.65, -1.05, -1.5, -1.95]
WHALE_PITCH = [8, 5, 2] + [0] * 9 + [-8, -18, -34, -52, -68, -78, -84, -86, -87, -88]
# As it sounds it rolls, its back to the viewer, which shows its flukes from their flat side; its tail
# leans away from the camera (seen from above, an upright tail is foreshortened) and is drawn longer:
# the original's flukes stand 22 pixels out of the sea.
WHALE_ROLL = [0] * 13 + [15, 45, 75] + [90] * 6
WHALE_LEAN = [0] * 13 + [4, 10, 18] + [25] * 6
WHALE_LONG = [1.0] * 13 + [1.05, 1.2, 1.4] + [1.55] * 6


def whale(out, samples, chunk):
    """BFUN 7 and 8: a whale coming up at the frame's left, swimming right, blowing a tall spout
    (frames 4-9), then sounding: it pitches down and goes under, its flukes rising clear of the sea
    (frames 16-19) before they slip under too. The model is the Tripo whale, its spine drawn
    straight (whale_model)."""
    w, h, n = ART[chunk]
    mirror = chunk == 8
    sheet = new_sheet(chunk)
    L = 2.9
    body = whale_model(L)
    kit.hide(body)
    unseen = []
    base_y = 27.0
    for fr in range(n):
        cell = (fr, 0)
        px = (WHALE_X[fr], base_y)
        if mirror:
            px = mirror_px(px, w)
        yaw = 0.0 if not mirror else math.pi
        at = sheet.anchor(fr, 0, px)
        zz = WHALE_Z[fr] + (0.025 * math.sin(fr * 0.9) if 3 <= fr <= 11 else 0.0)
        cp = kit.link_copy(body, cell=cell)
        place(cp, Matrix.Translation(at + Vector((0, 0, zz)))
              @ Matrix.Rotation(math.radians(-WHALE_LEAN[fr]), 4, "X") @ Matrix.Rotation(yaw, 4, "Z")
              @ Matrix.Rotation(math.radians(-WHALE_PITCH[fr]), 4, "Y")
              @ Matrix.Rotation(math.radians(-WHALE_ROLL[fr] if mirror else WHALE_ROLL[fr]), 4, "X")
              @ Matrix.Diagonal((WHALE_LONG[fr], 1.1 if fr >= 14 else 1.0, 1.0, 1.0)), cell)
        fwd = Vector((math.cos(yaw), math.sin(yaw), 0))
        # Foam along its flanks while it swims, a wake behind, rings where it comes up and sounds.
        if fr <= 12:
            ring(sheet, cell, px, L * 0.36, 0.3, 0.3, 0.42 if fr >= 2 else 0.28, unseen, fr, yaw, offset=fwd * 0.1)
            pts = [at - fwd * (L * 0.38 + 0.2 * j) for j in range(9)]
            ribbon(pts, [0.12 + 0.05 * j for j in range(9)], [0.4 * (1 - j / 9.0) for j in range(9)], cell, unseen)
        if fr <= 3:
            ring(sheet, cell, px, 0.6 + 0.45 * fr, 0.45 + 0.3 * fr, 0.3, 0.45 * (1 - fr / 4.0), unseen, 50 + fr, yaw)
        if fr >= 12:
            k = (fr - 12) / (n - 13)
            tail = at - fwd * 0.25
            ring(sheet, cell, px, 0.55 + 0.6 * k, 0.4 + 0.4 * k, 0.32, 0.5 * (1 - 0.6 * k), unseen, 60 + fr, yaw,
                 offset=-fwd * 0.2)
            foam(sheet, cell, px, 0.45, 0.5 * (1 - 0.5 * k), unseen, 70 + fr)
            if 16 <= fr <= 20:
                # Round the tail's foot, on both sides of it.
                for side in (-1, 1):
                    droplets(sheet, cell, (px[0] + 6 * side, px[1] + 1), 4, 0.3, 0.45, 0.25 + 0.15 * (fr - 16), unseen,
                             80 + fr + 40 * side, 0.045)
        # The spout: a fan of spray from the blowhole, rising, spreading and drifting away.
        if 4 <= fr <= 9:
            k = fr - 4
            hgt = [1.0, 2.0, 2.8, 3.2, 3.1, 2.6][k]
            hole = at + fwd * (L * 0.3) + Vector((0, 0, zz + WHALE_BACK))
            if k < 4:
                col = fx.spike("spout", hole, (0.04 if not mirror else -0.04, 0, 1), hgt * 0.75, 0.06 + 0.01 * k,
                               fx.mat("spout", fx.SPRAY, alpha=0.5, rough=0.5, emit=0.45))
                col["cell"] = list(cell)
                unseen.append(col)
            rnd = random.Random(90 + fr)
            for j in range(10 + 3 * k):
                u = rnd.uniform(0.3, 1.0) if k < 3 else rnd.uniform(0.45, 1.0)
                zz2 = hgt * u
                spread = 0.06 + 0.32 * u * u * (1 + 0.35 * k)
                b = fx.blob("spray", rnd.uniform(0.045, 0.085) * (1 + 0.1 * k),
                            fx.mat("spout_top", fx.SPRAY, alpha=0.75 * (1 - k / 8.0), rough=0.5, emit=0.45), rnd.randint(0, 999))
                b.location = hole + Vector((rnd.uniform(-1, 1) * spread + 0.05 * k * (1 if not mirror else -1),
                                            rnd.uniform(-0.5, 0.5) * spread, zz2))
                b["cell"] = list(cell)
                unseen.append(b)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


# The school (fun_9): where each fish swims relative to the school's middle (units in the plan), and
# its phase in the bob in and out of the water.
SCHOOL = [(-0.14, 0.98, 0.0), (1.32, 0.85, 1.7), (-0.92, -0.04, 3.1), (0.18, -0.23, 4.4), (-0.42, -1.56, 2.3)]


def school(out, samples, chunk):
    """BFUN 9 and 10: five fish crossing at the surface, down and to the right (to the left in 10),
    each skipping in and out of the water with a fleck of foam. Each breaks out in a splash of its own
    (frames 0-2) and goes under in one (12-15)."""
    w, h, n = ART[chunk]
    mirror = chunk == 10
    sheet = new_sheet(chunk)
    fish = fish_model()
    kit.hide(fish)
    unseen = []
    start, end = (13.5, 13.0), (40.8, 21.3)
    if mirror:
        start, end = mirror_px(start, w), mirror_px(end, w)
    yaw = plan(start, end)
    for fr in range(n):
        cell = (fr, 0)
        t = fr / (n - 1)
        mid = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t)
        base = sheet.anchor(fr, 0, mid)
        for i, (ox, oy, ph) in enumerate(SCHOOL):
            if mirror:
                ox = -ox
            p = base + Vector((ox, oy, 0))
            bob = math.sin(ph + fr * 1.1)
            zf = 0.13 + 0.09 * bob
            pitch = math.radians(25) * math.cos(ph + fr * 1.1)
            if fr >= 13:
                zf -= 0.14 * (fr - 12)
                pitch = math.radians(-35)
            if fr <= 1:
                zf, pitch = -0.3 + 0.22 * fr, math.radians(40)
            # The splash: up as it breaks out, up again as it dives, one fish a little after another.
            late = (i * 2 % 5) / 5.0
            burst = (fr + 0.6 - 0.5 * late) / 3.0 if fr <= 2 else (fr - 11.6 - 0.5 * late) / 4.0
            if 0.05 < burst < 0.95:
                at_px = (mid[0] + ox * PPU, mid[1] - oy * PPU * math.sin(math.radians(ELEV)))
                droplets(sheet, cell, at_px, 9, 0.5, 0.55, burst, unseen, 300 + i + (20 if fr > 2 else 0), 0.05)
                foam(sheet, cell, at_px, 0.16 + 0.16 * burst, 0.6 * (1 - 0.6 * burst), unseen, 340 + i)
            wig = math.radians(12) * math.sin(ph * 2 + fr * 1.7)
            cp = kit.link_copy(fish, cell=cell)
            place(cp, Matrix.Translation(p + Vector((0, 0, zf))) @ Matrix.Rotation(yaw + wig, 4, "Z")
                  @ Matrix.Rotation(-pitch, 4, "Y"), cell)
            d = fx.foam_disc("fleck", 0.12 + 0.05 * (bob < 0), 0.55 if bob < 0.2 else 0.3, FOAM_MAT[0], n=6,
                             seed=fr * 11 + i)
            back = Vector((math.cos(yaw + wig), math.sin(yaw + wig), 0)) * -0.2
            d.matrix_world = Matrix.Translation(p + back)
            d["cell"] = list(cell)
            unseen.append(d)
    sheet.render_split(os.path.join(out, "fun_%d.png" % chunk), samples, unseen=unseen)


SUBJECTS = {0: dolphin, 1: dolphin, 2: shark, 3: shark, 4: kraken_ship, 5: ripples, 6: kraken_arms,
            7: whale, 8: whale, 9: school, 10: school}


def preview_whale(out):
    """The whale from the side and from above, to see which way its head points."""
    sheet = kit.Sheet(2, 1, (60, 40), scale=4, ppu=PPU, elev=ELEV, catcher=False)
    body = whale_model()
    a = kit.link_copy(body, sheet.anchor(0, 0), 0.0)
    b = kit.link_copy(body, sheet.anchor(1, 0), math.pi / 2)
    kit.hide(body)
    sheet.render(os.path.join(out, "whale_preview.png"), 32)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    samples = int(opts.get("samples", 48))
    os.makedirs(out, exist_ok=True)
    chunks = [a for a in argv[1:] if "=" not in a]
    if chunks == ["preview"]:
        kit.reset()
        fx._mats.clear()
        preview_whale(out)
        return
    for c in [int(a) for a in chunks] or sorted(SUBJECTS):
        kit.reset()
        fx._mats.clear()
        SUBJECTS[c](out, samples, c)


if __name__ == "__main__":
    main()
