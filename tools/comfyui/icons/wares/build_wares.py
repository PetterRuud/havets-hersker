"""The trade goods and mission objects that are built in code (wares.json, "build"), each in the original's own
pixels, read off its 24 x 24 frame, as build_front.py's subjects are (the frame's (x, y) lies at (x, -y), seen from
straight above with the light from the upper left). The cloth, the bars and the pie stand in space and are seen
from the front and above. Imported by render.py inside Blender.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import build as B
import build_front as F
from build_front import P, bar, blade, curve, flat, lying, mesh, ridge


def _inside(p, poly):
    odd = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            odd = not odd
    return odd


def _edge_distance(p, poly):
    best = 1e9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
        best = min(best, (p - a - ab * t).length)
    return best


def loop(*points, n=3):
    """A smooth closed line through a few frame pixels (Catmull-Rom)."""
    p, out = [Vector(q) for q in points], []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def pillow(points, height, colours, step=1.9, rise=None, pick=None, z=0.0, seed=3, rough=0.75, bump=0.0, name="pillow"):
    """A body by its outline in frame pixels, rounded up from its edge to height within rise pixels of it (or to its
    middle), in small facets. Its colours go by chance, or pick(x, y, chance) says which; bump makes it uneven."""
    rng = random.Random(seed)
    poly = [Vector((x, -y)) for x, y in points]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(poly, poly[1:] + poly[:1])) < 0:
        poly.reverse()
    edge = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        n = max(1, round((b - a).length / step))
        edge += [a.lerp(b, k / n) for k in range(n)]
    x0, x1 = min(p.x for p in poly), max(p.x for p in poly)
    y0, y1 = min(p.y for p in poly), max(p.y for p in poly)
    inner, row, y = [], 0, y0 + step / 2
    while y < y1:
        x = x0 + step * (0.25 + 0.5 * (row % 2))
        while x < x1:
            q = Vector((x + rng.uniform(-0.28, 0.28) * step, y + rng.uniform(-0.28, 0.28) * step))
            if _inside(q, poly) and _edge_distance(q, poly) > 0.5 * step:
                inner.append(q)
            x += step
        y += step * 0.87
        row += 1
    n = len(edge)
    pts, _, faces = delaunay_2d_cdt(edge + inner, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-5)[:3]
    far = [_edge_distance(p, poly) for p in pts]
    top = rise or max(far)
    verts = []
    for p, d in zip(pts, far):
        t = min(d / top, 1.0)
        verts.append((p.x, p.y, z + height * math.sqrt(max(0.0, 1 - (1 - t) ** 2)) + (rng.uniform(-bump, bump) if d > 0.05 else 0)))
    faces = [f for f in faces if _inside(sum((pts[i] for i in f), Vector((0, 0))) / len(f), poly)]
    mats = [P(c, rough) for c in colours]
    chosen = lambda i, c: min(len(mats) - 1, max(0, int(pick(c.x, -c.y, rng.random()) if pick else rng.random() * len(mats))))
    return mesh(verts, faces, mats, chosen, name)


# --- The trade goods -----------------------------------------------------------------------------

def cotton():
    """GOODS 1: one big soft bale, white wadding that swells out in lumps between the cords that tie it up."""
    rng = random.Random(7)
    white = [P(c, 0.95) for c in ("faf9f6", "f0eeea", "d8d6d2", "c8c6c2")]
    out = [pillow(loop((1.4, 8.0), (3.4, 4.0), (8.0, 1.6), (13.6, 1.6), (19.0, 3.6), (21.2, 7.0), (20.8, 13.4), (17.4, 18.0), (12.4, 21.0), (8.0, 19.8), (3.0, 17.2), (1.4, 13.0)), 2.6, ("9a9084", "88807a", "a89e90"), 2.0, 3.0, seed=2, rough=0.9, name="sack")]
    for x, y, wide, high, n in ((8.0, 3.2, 3.6, 1.3, 8), (15.6, 3.3, 3.8, 1.3, 8), (19.4, 8.2, 1.9, 3.2, 8), (18.9, 14.4, 2.0, 3.2, 8), (3.9, 8.2, 2.4, 4.0, 10), (4.5, 15.8, 2.9, 2.0, 8), (11.8, 18.6, 4.2, 2.2, 11), (12.0, 10.3, 5.0, 4.9, 19)):
        for k in range(n):
            a, r = k * 2.399963, math.sqrt((k + 0.4) / n)
            lump = B.ico(rng.uniform(1.7, 2.3), at=(x + wide * r * 0.86 * math.cos(a), -y - high * r * 0.86 * math.sin(a), 1.6 + 1.5 * (1 - r * r) + (n == 19)), material=white[k % 2 if n == 19 else 2 + k % 2], subdiv=2, name="lump")
            out.append(lump)
    cord = P("7a5c34", 0.8)
    for line in (((7.0, 2.4), (6.6, 7.0), (6.7, 12.0), (8.0, 19.6)), ((1.4, 12.2), (6.6, 14.0), (12.0, 15.9), (16.8, 15.0), (21.0, 11.2)), ((3.4, 4.6), (9.6, 4.9), (15.6, 5.1), (17.6, 8.6), (17.0, 13.6), (16.4, 18.4))):
        pts = curve(*line, n=4)
        out.append(ridge(pts, [0.7] * len(pts), cord, 4.0, 0.8, "cord"))
    return out


def _tripo(model):
    """A Tripo model of the repo's (a path from this folder), its meshes with their transforms put into them."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), model))
    bpy.context.view_layer.update()
    new = [o for o in bpy.context.scene.objects if o not in before]
    objs = [o for o in new if o.type == "MESH"]
    for o in objs:
        m = o.matrix_world.copy()
        o.parent = None
        o.data.transform(m)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    return objs


def _texture(o):
    """The colour picture of a Tripo model and its pixels, rows from the bottom."""
    import numpy as np
    img = next(n.image for n in o.data.materials[0].node_tree.nodes if getattr(n, "image", None))
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    return img, px.reshape(img.size[1], img.size[0], 4)


def captive(part="sand"):
    """GOODS 2: a man sitting on a low bank of sand, chained by the foot to an iron ball as big as his head. The man
    is the Tripo figure without its hill (the yellow of its picture) and its small ball."""
    if part == "sand":
        bank = loop((0.6, 17.6), (2.0, 15.6), (5.4, 14.6), (8.2, 16.2), (12.6, 15.4), (17.0, 16.4), (21.6, 16.8), (22.2, 18.8), (17.6, 20.7), (10.0, 21.2), (4.0, 20.2))
        return [pillow(bank, 2.4, ("d0a95c", "c09a50", "dcb86c", "a88444"), 2.2, 2.6, bump=0.28, seed=6, rough=0.9, name="sand")]
    if part == "ball":
        iron = P("5c5e64", 0.35, 0.2)
        out = [B.uvsphere(2.75, at=(2.9, -11.8, 0), material=iron, segs=12, rings=8, name="ball")]
        for k, (x, y) in enumerate(((5.4, 13.2), (6.3, 14.1), (7.2, 14.9), (8.1, 15.5))):
            out.append(B.torus(0.62, 0.24, at=(x, -y, 0.6), material=P("44464c", 0.4, 0.2), segs=9, rsegs=5, rot=(0, 55 * (k % 2), -40), sx=1.35, name="link"))
        return out
    import bmesh
    objs = _tripo("../../goods/slaves_figure.glb")
    for o in objs:
        img, px = _texture(o)
        uv = o.data.uv_layers.active.data
        gone = set()
        for p in o.data.polygons:
            u, v = [sum(uv[i].uv[k] for i in p.loop_indices) / p.loop_total for k in (0, 1)]
            r, g, b = px[int(v % 1 * (px.shape[0] - 1)), int(u % 1 * (px.shape[1] - 1)), :3]
            grey = max(r, g, b) < 0.62 and min(r, g, b) > 0.72 * max(r, g, b)
            x, y, z = p.center
            if r > 0.5 and g > 0.76 * r and b < 0.82 * r or abs(x) > 0.2 or y > 0.215 or z < -0.315 or grey and z < 0:
                gone.add(p.index)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in gone], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    return objs


def _fold(length, depth, high, at, colours, turn, seed):
    """One thickness of a folded cloth: round at its edges and corners, a little uneven, turned about the vertical."""
    rng = random.Random(seed)
    segs, levels = 24, [(0.90, -1.0), (0.985, -0.62), (1.0, 0.0), (0.985, 0.62), (0.90, 1.0)]
    ring = []
    for i in range(segs):
        t = 2 * math.pi * (i + 0.5) / segs
        c, q = math.cos(t), math.sin(t)
        ring.append((math.copysign(abs(c) ** 0.3, c), math.copysign(abs(q) ** 0.3, q), rng.uniform(-0.22, 0.22), rng.uniform(-0.1, 0.1)))
    verts = []
    for share, up in levels:
        for x, y, a, b in ring:
            verts.append((x * (length / 2 - (1 - share) * high * 2.4) + a, y * (depth / 2 - (1 - share) * high * 2.4) + a, high / 2 * (1 + up) + b + 0.3 * math.sin(x * 2.2 + y + seed)))
    n = len(verts)
    verts += [(0, 0, 0), (0, 0, high * 0.98)]
    faces = [(k * segs + i, k * segs + (i + 1) % segs, (k + 1) * segs + (i + 1) % segs, (k + 1) * segs + i) for k in range(len(levels) - 1) for i in range(segs)]
    top = (len(levels) - 1) * segs
    faces += [((i + 1) % segs, i, n) for i in range(segs)] + [(top + i, top + (i + 1) % segs, n + 1) for i in range(segs)]
    mats = [P(c, 0.8) for c in colours]
    o = mesh(verts, faces, mats, lambda i, c: (i * 7 + i // 5 + seed) % len(mats), "fold")
    return B.place(o, at=at, rot=(0, 0, turn))


def cloth(part="blue"):
    """GOODS 5: two thick folded cloths one on the other, crimson on blue, a corner of each to the front."""
    mats, at, turn = {"blue": (("3e62b8", "4a70c4", "355a96"), (1.6, 0.0, 0.0), 32), "red": (("9c2438", "ac3046", "86202e"), (-0.6, 0.6, 7.5), 36)}[part]
    out = []
    for k, (high, wide) in enumerate(((3.0, 1.0), (2.8, 0.97), (2.6, 0.98))):
        z = (0.0, 2.5, 4.85)[k]
        out.append(_fold(17.6 * wide, 13.6 * wide, high, (at[0] + 0.45 * math.sin(k * 2.2), at[1], at[2] + z), mats, turn + 3.0 * math.sin(k * 3.1), k + (4 if part == "red" else 0)))
    if part == "red":
        # A border woven in gold across the upper fold.
        gold = P("d8781c", 0.5)
        for k in range(7):
            x, y = -6.3 + 2.1 * k, -3.8
            d = mesh([(x - 0.95, y, 0), (x, y - 0.95, 0), (x + 0.95, y, 0), (x, y + 0.95, 0), (x, y, 0.1)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [gold], lambda i, c: 0, "thread")
            out.append(B.place(d, at=(at[0], at[1], at[2] + 7.62), rot=(0, 0, turn)))
    return out


def bean(at=(8, 6), size=(6.2, 5.2), turn=0.0, seed=0):
    """One roasted coffee bean, its furrow from the upper left to the lower right, in rows of facets beside it."""
    c, q = math.cos(math.radians(45 + turn)), math.sin(math.radians(45 + turn))
    nu, across = 9, (-1.0, -0.84, -0.55, -0.24, -0.12, 0.12, 0.24, 0.55, 0.84, 1.0)
    verts, nv = [], len(across)
    for i in range(nu + 1):
        a = math.pi * (0.04 + 0.92 * i / nu)
        u, half = -math.cos(a), math.sin(a)
        bend = 0.13 * math.sin(u * 3.0) * half
        for s in across:
            v = half * s + bend * (1 - s * s)
            deep = 1.7 * half if abs(s) < 0.15 else 0.0
            z = 3.6 * math.sqrt(max(0.0, 1 - u * u - (half * s) ** 2)) - deep + 0.10 * math.sin(i * 2.7 + s * 9 + seed) * (abs(s) < 0.9)
            x, y = u * size[0], v * size[1]
            verts.append((at[0] + x * c + y * q, -at[1] - x * q + y * c, z))
    faces = [(i * nv + k, i * nv + k + 1, (i + 1) * nv + k + 1, (i + 1) * nv + k) for i in range(nu) for k in range(nv - 1)]
    mats = [P(h, 0.6) for h in ("7a441c", "744019", "80481e", "140a06")]
    return [mesh(verts, faces, mats, lambda i, p: 3 if i % (nv - 1) == 4 else (i * 5 + i // (nv - 1) + seed) % 3, "bean")]


def pipe(part="bowl"):
    """GOODS 7: a barrel of a bowl standing upright, a straight stem out of its foot to the upper right, a puff of
    smoke over it. Three layers."""
    if part == "smoke":
        puff = curve((4.2, 11.6), (3.4, 9.4), (1.8, 7.6), (1.9, 5.2), (3.2, 4.0), (3.4, 1.8), (5.8, 0.4), (8.4, 0.9), (9.6, 3.2), (11.6, 4.4), (11.8, 6.8), (9.4, 8.4), (7.2, 9.4), (6.0, 11.8), n=3)
        return [pillow(puff, 3.2, ("b4b4b6", "c6c6c8", "dadadc"), 1.9, bump=0.45, seed=5, name="smoke")]
    if part == "stem":
        return [ridge([(8.6, 17.6), (11.0, 14.8), (14.6, 10.8), (18.4, 7.7), (21.9, 7.0)], [2.6, 2.2, 2.0, 1.8, 2.1], P("a8683a", 0.5), 0.0, 1.5, "stem"),
                bar((20.2, 7.3), (22.0, 7.0), 2.3, P("4a2a18", 0.5), 0.2, 1.5, "bit")]
    wood = ("a0622e", "8a5426", "b47840")
    body = lying([(0, 0.0), (3.2, 0.0), (4.0, 0.12), (4.2, 0.5), (4.1, 0.86), (3.9, 1.0), (2.9, 1.0), (2.8, 0.8), (0, 0.8)], (5.0, 22.0), (5.0, 13.2), wood,
                 pick=lambda t, up: int(abs(math.sin(t * 9 + up * 7)) * 3), segs=12, lift=14, rough=0.5, name="bowl")
    rim = lying([(2.9, 0.9), (4.35, 0.9), (4.35, 1.03), (2.9, 1.03), (2.9, 0.9)], (5.0, 22.0), (5.0, 13.2), ("c89050",), segs=12, lift=14, rough=0.4, name="rim")
    ember = lying([(0, 0.93), (3.1, 0.93), (3.1, 0.96), (0, 0.96)], (5.0, 22.0), (5.0, 13.2), ("3a1c10",), segs=12, lift=14, name="ember")
    return [body, rim, ember]


def sugar(part="loaf"):
    """GOODS 8: a loaf of sugar, its white head out of the blue paper, and before its foot a broad heap."""
    white = ("f6f6f4", "fbfbfa", "ececea")
    if part == "heap":
        return [pillow(loop((4.6, 20.4), (5.6, 18.2), (8.2, 15.9), (12.0, 14.3), (15.6, 14.9), (19.0, 16.6), (21.6, 18.8), (22.4, 20.6), (20.0, 21.7), (13.5, 22.2), (7.0, 21.8)),
                       3.6, white, 2.0, bump=0.35, seed=8, name="heap")]
    outline = curve((1.3, 17.6), (1.7, 13.0), (2.8, 8.2), (4.2, 4.0), (5.8, 1.6), (7.8, 0.9), (9.9, 1.5), (11.6, 4.0), (13.4, 8.6), (14.6, 14.0), (14.8, 18.0), n=2) + [(12.0, 20.2), (7.0, 20.4), (2.8, 19.4)]
    tip = [(3.4, 6.2), (4.6, 8.2), (6.4, 7.0), (7.8, 9.8), (9.4, 7.4), (11.2, 8.8), (12.4, 6.6)]
    def edge(x):
        for a, b in zip(tip, tip[1:]):
            if a[0] <= x <= b[0]:
                return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
        return 6.4
    blue = ("6478d8", "5a70d0", "7486e0", "3c62ac")
    def pick(x, y, c):
        return (3 if x < 3.2 or x > 12.6 else int(c * 3)) if y > edge(x) else 4 + int(c * 3)
    return [pillow(outline, 4.4, blue + white, 1.7, pick=pick, seed=2, name="loaf")]


def ingot(kind="silver"):
    """GOODS 9: three great bars, a gold and a silver one side by side and a copper one across them, their ends to
    the lower left."""
    length, wide, high, at = {"gold": (17.0, 8.6, 6.0, (-1.4, 5.0, 0)), "silver": (17.0, 8.6, 6.0, (3.0, -4.6, 0)), "copper": (14.5, 7.6, 5.2, (3.4, 1.4, 6.05))}[kind]
    cols = {"gold": ("f8c838", "ffe070", "e0a820"), "silver": ("bcbec2", "dcdee2", "a4a6ac"), "copper": ("b47c50", "d09c74", "9c6840")}[kind]
    a, b, c, d, s = length / 2, wide / 2, length / 2 - 1.5, wide / 2 - 1.5, 0.45
    verts = [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-c - s, -d - s, high - s), (c + s, -d - s, high - s), (c + s, d + s, high - s), (-c - s, d + s, high - s),
             (-c, -d, high), (c, -d, high), (c, d, high), (-c, d, high)]
    faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
    for k in range(4):
        j = (k + 1) % 4
        faces += [(k, j, 4 + j, 4 + k), (4 + k, 4 + j, 8 + j, 8 + k)]
    o = mesh(verts, faces, [P(h, 0.42, 0.1) for h in cols], lambda i, q: 1 if i > 1 and i % 2 else 0 if i < 2 or i == 4 else 2 if i in (2, 6) else 1, kind)
    return [B.place(o, at=at)]


def drumstick():
    """GOODS 10: the roast leg, thick at the lower left, its bone and the knuckle out at the upper right."""
    a, b = (2.6, 20.6), (20.8, 3.2)
    bone = [lying([(0, 0.62), (1.35, 0.62), (1.2, 0.8), (1.3, 0.96), (0, 0.98)], a, b, ("e4e0d6", "f2f0e8"), pick=lambda t, u: u > 0, segs=8, name="bone"),
            B.uvsphere(2.0, at=(19.1, -2.6, 0.2), material=P("eae6dc", 0.5), segs=9, rings=6, name="knuckle"),
            B.uvsphere(2.0, at=(21.2, -4.4, 0.2), material=P("eae6dc", 0.5), segs=9, rings=6, name="knuckle")]
    meat = ("2e1a14", "54221a", "8a2c20", "a83a2e", "bc6840")
    def pick(t, up):
        return 0 if up < -0.55 else 1 if up < -0.15 else 2 if up < 0.3 else 4 if 0.1 < t < 0.3 and up < 0.62 else 3
    body = lying([(0, -0.02), (3.4, 0.0), (5.8, 0.07), (7.3, 0.18), (7.6, 0.30), (6.8, 0.44), (5.1, 0.57), (3.2, 0.68), (1.9, 0.74), (0, 0.75)], a, b, meat, pick, segs=16, rough=0.65, name="meat")
    return [body] + bone


def shield():
    """GOODS 11: the quartered shield of steel, which the two swords cross before."""
    out = F.quartered_shield()
    for o in out:
        B.place(o, at=(-1.0, 0.9, 0.0))
    return out


TUSKS = (((3.2, 3.0), (3.3, 8.6), (5.2, 14.6), (8.6, 20.6)), ((6.4, 3.0), (6.9, 8.4), (9.6, 13.8), (14.8, 18.6)),
         ((9.2, 3.2), (10.8, 8.0), (14.4, 12.6), (19.8, 15.3)), ((11.4, 3.6), (13.6, 7.2), (17.0, 10.4), (22.4, 12.4)))


def tusk(which=0):
    """GOODS 12: one of four long tusks that lie side by side and part towards their points."""
    pts = curve(*TUSKS[which], n=5)
    wide = F.grown([3.3, 3.3, 3.0, 2.4, 0.5], len(pts))
    out = []
    for k, (c, f, up) in enumerate((("f0ece2", 1.0, 0.0), ("fffdf6", 0.34, 1.05))):
        out.append(ridge(pts, [w * f for w in wide], P(c, 0.45), up, 1.7 if not k else 0.5, "tusk"))
    x, y = TUSKS[which][0]
    out.append(B.cyl(1.55, 0.7, at=(x, -y, 0.3), material=P("c4b89c", 0.6), segs=9, rot=(90, 0, 0), name="root"))
    return out


def carpet():
    """GOODS 13: a red carpet lying flat, a corner of it to each side, woven in bands, fringed at its two ends."""
    top, right, foot, left = [Vector(p) for p in ((13.4, 4.8), (22.6, 11.0), (9.4, 20.8), (0.8, 13.6))]
    nu, nv = 15, 11       # u along the long side (left to top), v along the short (left to foot)
    at = lambda u, v: left + (top - left) * u + (foot - left) * v + (right - top - foot + left) * u * v
    lift = lambda u, v: 0.45 * math.sin(u * 7.0 + v * 1.6)
    verts = [(at(i / nu, j / nv).x, -at(i / nu, j / nv).y, 0.8 + lift(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    mats = [P(c, 0.8) for c in ("c40c0c", "a80808", "701a1e", "e05014", "f45448")]
    def pick(k, c):
        i, j = k % nu, k // nu
        if i in (0, nu - 1) or j in (0, nv - 1):
            return 3
        if j in (1, nv - 2) or i in (1, nu - 2):
            return 1
        band = (i - 2) % 3
        if band == 1:
            return 2 if j % 4 != 1 else 4
        return 0 if (i + j) % 5 else 1
    out = [mesh(verts, faces, mats, pick, "carpet")]
    thread = P("ff9078", 0.7)
    for v in [(k + 0.5) / 9 for k in range(9)]:
        for u, way in ((0.0, -1), (1.0, 1)):
            a = at(u, v)
            d = (top - left).normalized() * way
            out.append(bar(tuple(a), tuple(a + d * 0.7), 0.6, thread, 0.5, 0.4, "fringe"))
    return out


HIDE = [(9.0, 1.4), (12.0, 0.9), (14.4, 1.6), (15.2, 3.4), (16.8, 4.0), (18.0, 2.2), (20.6, 1.6), (22.2, 3.6), (21.8, 5.4), (19.8, 6.8), (19.2, 9.4), (19.6, 12.2), (19.0, 15.0), (19.6, 17.0),
        (21.6, 18.4), (22.6, 20.4), (21.4, 22.2), (19.2, 22.4), (17.4, 21.0), (15.0, 21.4), (13.6, 23.0), (11.0, 23.2), (9.2, 21.4), (6.6, 21.2), (4.8, 22.6), (2.6, 21.6), (2.8, 19.2), (5.0, 17.6),
        (5.8, 15.4), (5.2, 12.0), (5.4, 9.0), (4.8, 6.8), (2.8, 5.6), (2.4, 3.6), (3.8, 1.8), (6.2, 1.8), (7.4, 3.6)]


def hide():
    """GOODS 14: the skin spread out with its four legs, light at the left and dark to the right."""
    browns = ("8e5422", "78441a", "623616", "482612", "30190e")
    pick = lambda x, y, c: (x - 2.5) / 20 * 4.6 + (c - 0.5) * 1.5 + (0.7 if abs(x - 12.4) < 0.9 else 0)
    return [pillow(HIDE, 1.3, browns, 1.9, 2.4, pick, bump=0.32, seed=11, rough=0.9, name="hide")]


def garments(part="shirt"):
    """GOODS 4: a blue shirt laid out behind, open at the neck, one sleeve out to the lower left, and before it a pair
    of tan breeches with their legs apart."""
    if part == "shirt":
        blue = ("7c90dc", "8496e0", "6e86d6", "8ea0e4")
        body = [(5.8, 1.4), (8.6, 0.9), (11.4, 3.4), (14.2, 0.9), (16.6, 1.6), (18.6, 4.4), (17.8, 6.4), (15.4, 6.0), (14.0, 12.4), (7.1, 12.6), (7.0, 6.4), (5.2, 10.0), (3.4, 14.2), (0.8, 12.4), (2.4, 7.4), (4.2, 3.6)]
        return [flat([(8.4, 0.7), (14.4, 0.7), (11.4, 4.4)], 0.5, P("54607c", 0.8), 0.0, name="back"),
                pillow(body, 1.7, blue, 2.4, 1.7, bump=0.16, seed=14, rough=0.85, name="shirt"),
                ridge([(8.5, 1.0), (11.4, 3.7), (14.3, 1.0)], [1.0, 1.0, 1.0], P("d8def4", 0.7), 0.7, 0.7, "collar"),
                ridge([(1.2, 11.6), (3.7, 13.2)], [1.0, 1.0], P("d8def4", 0.7), 0.9, 0.6, "cuff")]
    tan = ("c49262", "cc9a68", "bc8a5a")
    legs = [(12.2, 5.8), (19.0, 5.8), (19.8, 9.6), (22.4, 20.8), (19.0, 21.5), (15.7, 10.6), (12.5, 21.5), (9.0, 20.8), (11.4, 9.6)]
    return [pillow(legs, 2.0, tan, 2.3, 1.6, bump=0.14, seed=15, rough=0.85, name="breeches"),
            ridge([(12.0, 6.2), (19.2, 6.2)], [1.3, 1.3], P("8c5c34", 0.8), 1.0, 0.9, "band"),
            ridge([(9.2, 19.7), (12.7, 20.5)], [1.1, 1.1], P("8c5c34", 0.8), 0.9, 0.8, "hem"), ridge([(19.1, 20.5), (22.4, 19.7)], [1.1, 1.1], P("8c5c34", 0.8), 0.9, 0.8, "hem")]


def bottle(kind="flask"):
    """GOODS 15: a round blue flask with a long neck, and beside it, half a head taller, a square-shouldered green one."""
    if kind == "flask":
        a, b = (7.4, 21.4), (7.4, 3.6)
        blue = ("1c4c94", "1c64b8", "3474c4", "8ea6ec")
        pick = lambda t, up: 3 if 0.30 < up < 0.62 and 0.28 < t < 0.60 else 0 if up < -0.45 else 1 if up < 0.2 else 2
        return [lying([(0, 0.0), (3.4, 0.0), (5.0, 0.07), (6.1, 0.20), (6.3, 0.34), (5.8, 0.48), (4.4, 0.60), (2.4, 0.68), (1.75, 0.74), (1.6, 0.97), (2.0, 0.98), (2.0, 1.0), (0, 1.0)], a, b, blue, pick, segs=14, rough=0.2, name="flask"),
                B.box((2.3, 1.8, 2.0), at=(7.4, -2.9, 0), material=P("d0a850", 0.7), bevel=0.3, name="cork")]
    a, b = (18.1, 21.4), (18.1, 2.0)
    green = ("44801c", "44a824", "58c838", "b8e878")
    pick = lambda t, up: 3 if 0.42 < up < 0.72 and 0.1 < t < 0.62 else 2 if up > 0.72 and t > 0.62 else 0 if up < -0.55 or t < 0.06 else 1
    return [lying([(0, 0.0), (3.2, 0.0), (3.55, 0.03), (3.55, 0.60), (3.0, 0.68), (1.7, 0.75), (1.5, 0.95), (1.85, 0.96), (1.85, 1.0), (0, 1.0)], a, b, green, pick, segs=12, rough=0.2, name="bottle"),
            B.box((2.2, 1.8, 2.0), at=(18.1, -1.2, 0), material=P("d8a45c", 0.7), bevel=0.3, name="cork")]


def fish():
    """The second set's 1: a deep-bodied fish straight from the side, its back dark, its side pale, a great white eye."""
    cols = ("34363e", "484c56", "eef0f6", "c4cce0", "7c92aa", "587086")
    body = curve((0.7, 13.6), (3.2, 10.9), (6.4, 9.0), (10.4, 8.2), (14.2, 9.4), (17.2, 11.4), (18.6, 12.4), (18.4, 13.6), (15.8, 15.0), (12.4, 16.8), (8.4, 17.6), (4.6, 16.8), (2.0, 15.2), n=2)
    def pick(x, y, c):
        back = 11.6 - 0.10 * abs(x - 9)
        return int(c * 2) if y < back else 2 + int(c * 2) if y < back + 2.7 else 4 if y < back + 4.2 else 5
    fin = lambda pts, col: flat(pts, 0.7, P(col, 0.5), 0.0, 0.2, "fin")
    out = [fin([(7.6, 9.4), (10.2, 6.0), (12.0, 6.6), (14.6, 9.8)], "6c7888"), fin([(8.2, 16.6), (12.0, 16.2), (11.4, 19.6), (9.6, 19.2)], "6a8296"),
           fin([(17.2, 12.2), (20.4, 9.2), (22.2, 6.8), (23.2, 7.4), (21.8, 12.8), (22.8, 17.2), (21.6, 17.4), (19.6, 15.0), (17.2, 13.8)], "8ea4c0"),
           ridge([(18.4, 12.9), (20.6, 11.0), (22.4, 7.8)], [1.0, 0.9, 0.3], P("dfe4f0", 0.5), 0.6, 0.5, "ray"), ridge([(18.4, 13.1), (20.4, 14.4), (21.9, 16.8)], [1.0, 0.9, 0.3], P("a8b8d0", 0.5), 0.6, 0.5, "ray"),
           pillow(body, 3.0, cols, 1.35, 3.4, pick, seed=5, rough=0.35, bump=0.08, name="body"),
           ridge(curve((7.2, 10.2), (8.4, 12.8), (7.4, 15.8), n=4), [0.7] * 9, P("48505e", 0.6), 2.3, 0.5, "gill")]
    out.append(B.cyl(2.65, 0.5, at=(4.6, -13.0, 2.4), material=P("ffffff", 0.35), segs=14, name="eye"))
    out.append(B.cyl(1.25, 0.4, at=(4.5, -13.0, 2.7), material=P("101014", 0.3), segs=12, name="pupil"))
    out.append(B.uvsphere(0.42, at=(4.0, -12.5, 2.9), material=P("ffffff", 0.3), segs=6, rings=5, name="gleam"))
    return out


def cask(kind="beer"):
    """The second set's 2 and GICONS 10: a barrel upright before us, two bright hoops round it. The beer's bulges and is
    dark with amber and red lights between its hoops, the powder's is nearly straight and redder to the left and below."""
    if kind == "beer":
        high, profile, hoops, seg = 21.5, [(6.6, 0.0), (7.7, 0.12), (8.4, 0.27), (8.75, 0.40), (8.8, 0.5), (8.6, 0.68), (7.7, 0.88), (6.7, 1.0), (6.0, 1.0), (5.9, 0.965), (0, 0.965)], ((0.14, 0.215), (0.66, 0.75)), 28
        cols = ("5e3016", "6e3a18", "42200e", "d47c18", "b4341a", "f0ac34", "8a461c")
        def pick(t, a):
            if t > 0.9 or t < 0.12 or abs(a) > 58:
                return 2 if abs(a) > 58 or t < 0.12 else 0
            k = int(math.floor(a / (360 / 28)))
            lit = {-4: 3, -3: 4, -2: 6, -1: 4, 0: 5, 1: 3, 2: 4, 3: 3}.get(k)
            return lit if lit and 0.24 < t < 0.66 and (t > 0.42 or k % 2) else 6 if k % 2 else 1
    else:
        high, profile, hoops, seg = 19.6, [(7.3, 0.0), (7.8, 0.11), (8.25, 0.28), (8.42, 0.41), (8.45, 0.5), (8.35, 0.66), (7.9, 0.86), (7.3, 1.0), (6.6, 1.0), (6.5, 0.965), (0, 0.965)], ((0.10, 0.17), (0.80, 0.87)), 24
        cols = ("96582a", "a86c36", "6e202c", "7a401e", "b88244", "541a14")
        def pick(t, a):
            k = int(math.floor(a / (360 / 24)))
            if t < 0.1:
                return 5
            if t < 0.34 or a < -58:
                return 2 if k % 2 else 5
            return 4 if k in (-2, 1) else 3 if k > 2 or k < -4 else k % 2
    body = B.lathe([(r, t * high) for r, t in profile], P(cols[0], 0.6), segs=seg, name="cask")
    for c in cols[1:]:
        body.data.materials.append(P(c, 0.6))
    for p in body.data.polygons:
        c = p.center
        p.material_index = pick(c.z / high, math.degrees(math.atan2(c.x, -c.y))) % len(cols)
    out = [body]
    for lo, hi in hoops:
        r = lambda t: next(a[0] + (b[0] - a[0]) * (t - a[1]) / (b[1] - a[1]) for a, b in zip(profile, profile[1:]) if a[1] <= t <= b[1]) + 0.35
        band = B.lathe([(r(lo) - 0.6, lo * high), (r(lo), lo * high), (r(hi), hi * high), (r(hi) - 0.6, hi * high)], P("b8bcc2", 0.3, 0.1), segs=seg, name="hoop")
        for c in ("f4f6f8", "80868e"):
            band.data.materials.append(P(c, 0.3, 0.1))
        for p in band.data.polygons:
            a = abs(math.degrees(math.atan2(p.center.x + 1.5, -p.center.y)))
            p.material_index = 1 if a < 32 else 0 if a < 62 else 2
        out.append(band)
    return out


def meal(part="ham"):
    """GSGOODS 2: slices of ham on a pewter plate, a green bottle, a loaf and an egg, each a layer."""
    red = ("9c3020", "b03c26", "8a281c")
    if part == "ham":
        plate = loop((1.0, 11.0), (1.6, 6.8), (4.0, 3.0), (8.0, 1.0), (13.0, 1.0), (16.4, 3.4), (17.0, 7.0), (15.6, 11.2), (9.0, 12.4))
        return [pillow(plate, 0.9, ("c8cacc", "dcdee0"), 2.2, 1.6, seed=1, rough=0.35, name="plate"),
                pillow(loop((2.2, 10.2), (3.2, 6.2), (5.8, 3.2), (9.6, 2.0), (13.4, 2.4), (15.8, 4.8), (15.9, 8.6), (13.8, 11.4), (8.4, 11.6)), 0.8, ("d8aa66", "e0b878"), 2.0, 0.8, z=0.8, seed=2, name="fat"),
                pillow(loop((3.4, 9.6), (4.2, 6.6), (6.6, 4.0), (9.8, 2.9), (12.0, 3.6), (10.8, 5.6), (9.8, 7.4), (10.2, 9.6), (7.6, 11.0)), 1.0, red, 1.8, 1.0, z=1.4, seed=3, name="ham"),
                pillow(loop((11.2, 7.4), (12.8, 5.6), (13.4, 3.4), (15.0, 5.2), (15.0, 8.2), (13.2, 10.6), (11.2, 10.4)), 1.0, red, 1.8, 1.0, z=1.4, seed=4, name="ham")]
    if part == "bottle":
        return [lying([(0, 0.0), (2.7, 0.0), (3.1, 0.05), (3.1, 0.42), (2.4, 0.54), (1.15, 0.64), (1.0, 0.92), (1.3, 0.93), (1.3, 1.0), (0, 1.0)], (18.9, 18.4), (18.9, 1.0),
                      ("3a9426", "4cb232", "88d060"), pick=lambda t, up: 2 if 0.38 < up < 0.8 and t < 0.9 else (t * 9 + up * 3) % 2, segs=11, rough=0.25, name="bottle"),
                B.box((2.0, 1.9, 1.6), at=(18.9, -1.2, 0.2), material=P("d8ac5c", 0.7), bevel=0.3, name="cork")]
    if part == "loaf":
        crust = curve((9.2, 21.6), (8.8, 16.6), (8.9, 13.0), (11.4, 10.8), (15.4, 11.2), (18.4, 13.4), (21.2, 15.6), (21.8, 18.4), (21.4, 21.8), n=3)
        crumb = loop((11.0, 21.2), (10.9, 17.4), (12.6, 15.6), (15.4, 15.9), (18.4, 15.8), (20.6, 17.2), (20.5, 21.2))
        return [pillow(crust, 2.6, ("94602c", "a46c32", "845022"), 2.1, 2.6, seed=6, name="crust"), pillow(crumb, 0.8, ("c89c60", "d4aa70", "be9054"), 1.9, 0.6, z=2.3, seed=7, name="crumb")]
    egg = loop((5.2, 12.2), (7.4, 13.4), (9.2, 16.4), (9.6, 19.2), (8.0, 21.8), (5.2, 22.6), (2.6, 21.6), (1.2, 18.8), (1.6, 15.8), (3.2, 13.2))
    return [pillow(egg, 3.8, ("f6f4f0", "fdfcfa"), 1.6, seed=9, rough=0.4, name="egg")]


def helm(part="skull"):
    """GSGOODS 3: a helmet from the front, its face open in a T, a broad crest bent over it to the right, the plates of
    its collar out on both sides."""
    if part == "collar":
        return [pillow([(0.9, 11.8), (5.6, 11.9), (12.0, 14.0), (18.6, 11.9), (23.0, 11.8), (22.8, 14.4), (20.4, 16.6), (17.0, 18.8), (7.2, 18.8), (3.8, 16.6), (1.2, 14.4)], 1.6, ("6c7078", "7c8088", "5c6068"), 2.2, 1.6,
                       seed=4, rough=0.4, name="collar")]
    if part == "crest":
        return [pillow(loop((4.4, 4.0), (5.8, 1.8), (9.4, 0.5), (14.0, 0.5), (18.0, 2.6), (20.6, 6.4), (21.0, 11.4), (17.0, 12.0), (12.0, 8.0), (7.6, 5.2)), 2.2, ("888c94", "a4a8b0", "70747c"), 1.8, 1.8, seed=12, rough=0.45, name="crest")]
    shell = [(12.2, 3.4), (15.4, 4.4), (17.6, 7.0), (18.3, 10.6), (17.9, 14.4), (16.6, 17.4), (13.3, 18.9), (13.3, 12.4), (16.3, 11.6), (16.0, 9.2), (12.2, 9.8), (8.4, 9.2), (8.1, 11.6), (11.1, 12.4), (11.1, 18.9), (7.8, 17.4),
             (6.5, 14.4), (6.1, 10.6), (6.8, 7.0), (9.0, 4.4)]
    return [flat([(7.6, 8.6), (16.8, 8.6), (16.8, 12.6), (14.0, 18.4), (10.4, 18.4), (7.6, 12.6)], 0.6, P("101014", 0.9), 0.0, name="dark"),
            pillow(shell, 3.4, ("a8acb4", "bcc0c8", "969aa2"), 1.7, 2.6, seed=6, rough=0.38, name="skull"),
            ridge([(12.2, 3.6), (12.2, 6.6), (12.2, 11.4)], [0.5, 1.5, 1.0], P("dce0e6", 0.35, 0.1), 2.6, 1.2, "nose")]


def crown():
    """GSGOODS 5: the crown straight on, four slender points with a stone on each, a row of rubies round its foot."""
    gold, light, deep, dark = P("fcd818", 0.35), P("fff05c", 0.3), P("dca60c", 0.4), P("b88208", 0.45)
    mid = 12.0
    round_ = lambda x: 4.0 * math.sqrt(max(0.0, 1 - ((x - mid) / 12.5) ** 2))
    # The wall: columns from the foot up to the outline, bent round.
    top = [(0.9, 6.0), (3.6, 10.6), (6.6, 12.9), (7.8, 11.4), (9.2, 5.6), (10.6, 11.4), (12.2, 13.4), (13.8, 11.4), (15.2, 5.6), (16.6, 11.4), (17.6, 12.9), (20.4, 10.6), (22.9, 6.0)]
    verts, faces = [], []
    for x, y in top:
        foot = mid + (x - mid) * 0.74
        belt = mid + (x - mid) * 0.80
        for px_, py in ((foot, 20.0), (belt, 14.4), (x, y)):
            verts.append((px_, -py, round_(px_)))
    for i in range(len(top) - 1):
        for k in range(2):
            faces.append((i * 3 + k, (i + 1) * 3 + k, (i + 1) * 3 + k + 1, i * 3 + k + 1))
    shades = [gold, light, deep, dark]
    order = lambda i, c: 3 if c.x > 20.0 else 2 if c.x > 17.4 or 12.4 < c.x < 14.0 else 1 if 7.6 < c.x < 11.4 else 0
    out = [mesh(verts, faces, shades, order, "wall")]
    hoop = lambda y, w, m, h: ridge([(mid + (x - mid) * 0.76, y) for x in (0.6, 4.0, 8.0, 12.0, 16.0, 20.0, 23.4)], [w] * 7, m, 3.2, h, "hoop")
    out += [hoop(19.4, 1.5, light, 1.4), hoop(15.2, 1.1, deep, 1.3)]
    for x, y, c in ((1.2, 5.2, "3cd84c"), (9.2, 4.2, "ea1a1a"), (15.2, 4.2, "4a5ae0"), (22.7, 5.2, "ffe81c")):
        out.append(B.uvsphere(1.45, at=(x, -y, 2.0), material=P(c, 0.25), segs=9, rings=6, name="stone"))
    for x in (4.8, 7.6, 10.5, 13.5, 16.4, 19.2):
        out.append(B.uvsphere(0.95, at=(x, -17.3, round_(x) + 0.3), material=P("ee2c2c", 0.25), segs=8, rings=5, name="ruby"))
    return out


def letter(part="roll"):
    """GSGOODS 6 and PCOMMS 19: the rolled letter, falling a little to the right as the original's does, a big red seal
    before it and the two white ends of its ribbon under that."""
    if part == "seal":
        n = 13
        rim = [(10.4 + (2.8 + 0.22 * math.sin(k * 4.4)) * math.cos(2 * math.pi * k / n), 11.4 + (2.8 + 0.22 * math.sin(k * 4.4)) * math.sin(2 * math.pi * k / n)) for k in range(n)]
        return [flat(rim, 1.0, P("d01818", 0.35), bevel=0.4, name="seal"), B.torus(1.5, 0.32, at=(10.4, -11.4, 1.1), material=P("f04a40", 0.35), segs=13, rsegs=5, name="press")]
    if part == "ribbon":
        white = P("f2f0ec", 0.7)
        return [flat([(9.0, 13.0), (11.0, 13.0), (10.2, 17.6), (9.3, 16.7), (7.9, 17.3)], 0.4, white, name="ribbon"),
                flat([(10.2, 13.0), (12.0, 13.0), (12.9, 16.9), (11.7, 16.4), (10.9, 17.4)], 0.5, white, name="ribbon"),
                ridge([(10.2, 7.0), (11.2, 14.0)], [1.6, 1.6], white, 3.0, 0.4, "band")]
    a, b = (1.0, 8.9), (22.6, 13.4)
    paper = ("d4bc90", "c4a878", "e2cea6")
    roll = lying([(0, 0.0), (1.5, 0.0), (3.3, 0.0), (3.5, 0.03), (3.2, 0.10), (2.9, 0.40), (2.9, 0.50), (3.1, 0.88), (3.5, 0.97), (3.3, 1.0), (1.5, 1.0), (0, 1.0)], a, b, paper,
                 pick=lambda t, up: int(abs(math.sin(t * 23 + up * 5)) * 3), segs=10, rough=0.85, name="roll")
    edge = Vector((b[0] - a[0], b[1] - a[1])).normalized()
    side = Vector((-edge.y, edge.x))
    at = lambda t, s: tuple(Vector(a).lerp(Vector(b), t) + side * s)
    return [roll, ridge([at(0.01, 0.8), at(0.3, 0.9), at(0.6, 1.1), at(0.99, 0.9)], [0.5, 0.5, 0.5, 0.5], P("8a6c40", 0.9), 2.75, 0.5, "lap")]


def bust(model, turn=-82, head=1.34, shoulders=0.8, neck=8.4, round_foot=False, marble=False):
    """GSGOODS 7 and 10: a Tripo bust, 20 high, with the original's proportions: from the neck up it is made larger by head
    and from there down narrower by shoulders. The statue is the ambassador in marble, as the original's has his wig, its
    shoulders curved in under and set on a short foot."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "things", model + ".glb"))
    bpy.context.view_layer.update()
    new = [o for o in bpy.context.scene.objects if o not in before]
    objs = [o for o in new if o.type == "MESH"]
    for o in objs:
        m = o.matrix_world.copy()
        o.parent = None
        o.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z") @ m)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    pts = [v.co for o in objs for v in o.data.vertices]
    lo, hi = [Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max)]
    mid, high = (lo + hi) / 2, hi.z - lo.z
    stone = P("d6d4ce", 0.35)
    for o in objs:
        for v in o.data.vertices:
            x, y, z = (v.co.x - mid.x) / high * 20, (v.co.y - mid.y) / high * 20, (v.co.z - lo.z) / high * 20
            t = min(1.0, max(0.0, (z - neck) / 2.0))
            wide = shoulders + (head - shoulders) * t
            if round_foot and z < 3.6:
                wide *= 0.62 + 0.38 * math.sqrt(max(0.0, 1 - ((3.6 - z) / 3.6) ** 2))
            v.co = Vector((x * wide, y * wide, z if z < neck else neck + (z - neck) * (head - 0.16)))
        if marble:
            o.data.materials.clear()
            o.data.materials.append(stone)
            for p in o.data.polygons:
                p.material_index = 0
    if marble:
        objs.append(B.lathe([(0, -2.6), (3.8, -2.6), (3.8, -1.7), (2.4, -1.2), (2.2, 0.3), (0, 0.3)], stone, segs=12, name="foot"))
    return objs


def chest(part="body", lid=0):
    """GSGOODS 1 and 16: the chest with a corner to the front, a ring on the end at the left, two hasps on the long side,
    pale iron up its corners. lid is how far its lid stands open (degrees); part "gold" fills it, a heap of coins and
    a string of blue beads that hangs down over the long side."""
    long, wide, high, dome = 17.5, 11.4, 9.6, 5.4
    if part == "gold":
        rng, out = random.Random(4), []
        gold = [P(c, 0.3) for c in ("ffc414", "ffe23c", "f49c0c", "fff2a0")]
        for k in range(150):
            x, y = rng.uniform(-1, 1), rng.uniform(-1, 1)
            top = 5.2 * (1 - x * x) ** 0.6 * (1 - y * y) ** 0.6
            out.append(B.cyl(1.9, 0.6, at=(x * (long / 2 - 1.5), y * (wide / 2 - 1.5), high - 0.4 + top * (0.55 + 0.45 * (k > 60))), material=gold[(0, 1, 2, 0, 1, 3)[k % 6]], segs=10,
                             rot=(rng.uniform(-38, 38), rng.uniform(-38, 38), 0), name="coin"))
        line = _through(((-7.0, 2.4, high + 2.6), (-4.6, -1.0, high + 5.2), (-1.8, -3.8, high + 4.0), (-0.8, -6.6, high + 0.6), (0.4, -6.7, 5.4), (3.0, -6.7, 1.7), (5.4, -6.7, 4.4), (5.8, -6.6, high + 0.5), (5.4, -3.6, high + 4.0), (3.4, 0.6, high + 6.0)), 1.45)
        for k, p in enumerate(line):
            out.append(B.uvsphere(0.82, at=p, material=P(("2458c0", "a6b4f0")[k % 2], 0.25), segs=8, rings=6, name="bead"))
        return out
    if part == "spill":
        gold = [P(c, 0.3) for c in ("ffc414", "ffe23c", "f49c0c")]
        return [B.cyl(1.7, 0.55, at=(x, y, z), material=gold[k % 3], segs=11, rot=(rx, ry, 0), name="coin")
                for k, (x, y, z, rx, ry) in enumerate(((4.4, -8.6, 0.3, 0, 0), (7.0, -8.0, 0.3, 0, 0), (1.6, -9.6, 0.3, 0, 0), (5.4, -8.8, 1.1, 14, -18), (3.6, -11.2, 0.3, 0, 0), (6.4, -10.4, 0.4, 10, 8)))]
    wood, iron = [P(c, 0.65) for c in ("8e5a28", "7c4a20", "9c6832", "6a3c1a")], [P(c, 0.35, 0.1) for c in ("b4b6ba", "8c8e94", "d8dade")]
    out = []
    def slab(x0, x1, y0, y1, z0, z1, m, name="board"):
        out.append(B.box((x1 - x0, y1 - y0, z1 - z0), at=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), material=m, bevel=0.12, name=name))
    L, W = long / 2, wide / 2
    if part == "body":
        for k in range(3):
            z0, z1 = high * k / 3, high * (k + 1) / 3 - 0.12
            slab(-L, L, -W, -W + 0.8, z0, z1, wood[k])
            slab(-L, L, W - 0.8, W, z0, z1, wood[k])
            slab(-L, -L + 0.8, -W, W, z0, z1, wood[(k + 1) % 3])
            slab(L - 0.8, L, -W, W, z0, z1, wood[(k + 1) % 3])
        slab(-L + 0.4, L - 0.4, -W + 0.4, W - 0.4, 0, 0.6 if lid else high - 0.3, wood[3], "floor")
        for x in (-L, L):
            for y in (-W, W):
                slab(x - 0.75, x + 0.75, y - 0.75, y + 0.75, -0.1, high + 0.05, iron[0], "corner")
        # The ring on the end, the hasps on the long side.
        for y, z0, z1 in ((-2.6, 3.8, 7.0), (2.6, 3.8, 7.0)):
            slab(-L - 0.7, -L, y - 0.55, y + 0.55, z0, z1, iron[2], "ring")
        slab(-L - 0.8, -L, -3.1, 3.1, 3.0, 4.1, iron[0], "ring")
        for x in (-3.6, 3.6):
            slab(x - 0.75, x + 0.75, -W - 0.6, -W, 5.2, 8.6, iron[0], "hasp")
            slab(x - 0.4, x + 0.4, -W - 0.9, -W, 5.0, 6.4, iron[2], "hasp")
        return out
    # The lid, a low vault in strips of board, hinged at the back.
    n = 8
    arc = [(-W - 0.15 + (wide + 0.3) * (1 - math.cos(math.pi * k / n)) / 2, dome * math.sin(math.pi * k / n) ** 0.8) for k in range(n + 1)]
    shades = [P(c, 0.65) for c in ("94602a", "a87038", "b47e46", "bc8a50", "b07a40", "a06a34", "8c5a2a", "6a3e1c")]
    dark = P("4a2814", 0.85)
    def vault(x0, x1, grow, mats, name):
        verts = [(x, y * (1 + grow / W), z + grow + 0.02) for x in (x0, x1) for y, z in arc]
        m = n + 1
        faces = [(k, k + 1, m + k + 1, m + k) for k in range(n)] + [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [(0, m, 2 * m - 1, m - 1)]
        return mesh(verts, faces, mats, lambda i, c: i if i < n else n + (i - n), name)
    ends = [P("9a642e", 0.65), P("7c4a20", 0.65), dark]
    made = [vault(-L - 0.25, L + 0.25, 0.0, shades + ends, "lid")]
    for k in range(1, n):       # the joints of its boards
        y, z = arc[k]
        made.append(B.box((long + 0.7, 0.28, 0.28), at=(0, y, z), material=P("5c3416", 0.8), rot=(45, 0, 0), name="joint"))
    # Open, it is seen shorter than it is, so that the chest and its gold fill the picture as the original's do.
    turn = Matrix.Translation((0, W, high)) @ Matrix.Rotation(math.radians(-lid), 4, "X") @ Matrix.Diagonal((1, 0.62 if lid else 1, 0.7 if lid else 1, 1)) @ Matrix.Translation((0, -W, 0))
    for o in made:
        o.data.transform(turn)
    return made


def _through(points, step):
    """Points a step apart along a smooth line in space."""
    p = [Vector(points[0]) * 2 - Vector(points[1])] + [Vector(q) for q in points] + [Vector(points[-1]) * 2 - Vector(points[-2])]
    fine = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(24):
            t = k / 24
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out, gone = [fine[0]], 0.0
    for a, b in zip(fine, fine[1:]):
        gone += (b - a).length
        if gone >= step:
            out.append(b)
            gone = 0.0
    return out


def soldiers(which="near"):
    """GSGOODS 12: the two soldiers from the front, as broad as the original's, the left one a step behind; the Tripo
    models, their coats a brighter blue and their breeches white."""
    import bmesh
    import numpy as np
    objs = _tripo("../things/soldiers.glb")
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        near = which == "near"
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y > 0.0095) != near], context="VERTS")
        for v in bm.verts:
            x, y, z = v.co
            mid = 0.225 if near else -0.215
            v.co = Vector(((y - mid) * 24 * 1.28, -x * 24, z * 23)) + (Vector((5.6, 0, 0)) if near else Vector((-5.4, 4, 0)))
        bm.to_mesh(o.data)
        bm.free()
        img, px = _texture(o)
        # Their hats are blue as well: what is dark above the brow.
        o.data.materials.append(P("2c50b4", 0.6))
        uv = o.data.uv_layers.active.data
        for p in o.data.polygons:
            u, v = [sum(uv[i].uv[k] for i in p.loop_indices) / p.loop_total for k in (0, 1)]
            if p.center.z > 20.4 and px[int(v % 1 * (px.shape[0] - 1)), int(u % 1 * (px.shape[1] - 1)), :3].max() < 0.34:
                p.material_index = len(o.data.materials) - 1
        if not img.get("bright"):
            rgb = px[:, :, :3]
            v, low = rgb.max(2), rgb.min(2)
            sat = (v - low) / np.maximum(v, 1e-6)
            blue = (rgb[:, :, 2] >= v - 1e-6) & (sat > 0.16) & (v > 0.06)
            rgb[blue] = np.clip(rgb[blue] * np.float32([0.95, 1.05, 1.75]) + np.float32([0.0, 0.0, 0.04]), 0, 1)
            pale = (sat < 0.24) & (v > 0.30) & ~((rgb[:, :, 2] >= v - 1e-6) & (sat > 0.07) & (v < 0.55))
            rgb[pale] = np.clip(0.45 + rgb[pale] * 0.75, 0, 0.97)
            img.pixels.foreach_set(px.reshape(-1))
            img.update()
            img["bright"] = 1
    return objs


def furcoat(part="body"):
    """GSGOODS 4: a brown fur coat hung up straight from the front, its hood a ring of white fur round the dark, white
    fur down both its edges and along its hem, the sleeves down at its sides, and behind it a red one. Four layers."""
    brown, white, red = ("b47c4c", "a06a3c", "c48e5e", "905a30"), ("f2f0ec", "e0deda", "fafaf8", "cccac6"), ("a42c3c", "8a2430", "b83a4c")
    fur = lambda pts, cols, high, seed, step=1.5, z=0.0, name="fur": pillow(pts, high, cols, step, high, z=z, seed=seed, rough=0.95, bump=0.22, name=name)
    if part == "red":
        return [fur(loop((3.0, 8.4), (3.6, 5.8), (6.4, 3.4), (12.0, 2.6), (17.6, 3.2), (20.2, 5.2), (22.6, 9.6), (22.9, 11.6), (20.8, 12.0), (18.6, 9.4), (12.0, 9.0), (5.6, 8.4)), red, 1.2, 3),
                fur([(20.4, 11.0), (22.8, 10.6), (23.6, 13.0), (21.2, 13.4)], white, 0.9, 4, 1.2, 0.4)]
    if part == "sleeves":
        return [fur([(5.8, 6.2), (8.4, 8.4), (5.8, 11.6), (3.2, 15.2), (0.7, 13.8), (2.4, 9.8)], brown, 1.5, 5), fur([(0.2, 13.6), (3.4, 15.0), (2.7, 17.4), (-0.5, 16.2)], white, 1.4, 6, 1.2, 0.4),
                fur([(17.4, 6.4), (15.4, 8.6), (17.4, 11.6), (19.4, 15.2), (22.0, 14.0), (20.4, 9.8)], brown, 1.5, 7), fur([(19.0, 15.2), (22.2, 13.9), (23.2, 16.4), (20.0, 17.6)], white, 1.4, 8, 1.2, 0.4)]
    if part == "body":
        dark = flat([(8.6, 8.0), (14.8, 8.0), (14.4, 21.4), (8.8, 21.4)], 0.4, P("26262a", 0.9), 0.0, name="lining")
        out = [dark]
        for k, m in enumerate((lambda x: x, lambda x: 23.2 - x)):
            out += [fur([(m(x), y) for x, y in ((6.4, 6.6), (8.8, 9.0), (9.6, 12.0), (9.6, 20.6), (3.8, 20.6), (5.2, 14.0))], brown, 1.7, 9 + k, 1.6, 0.3),
                    fur([(m(x), y) for x, y in ((8.2, 9.4), (9.6, 10.4), (10.3, 12.6), (10.3, 20.4), (8.6, 20.4), (8.6, 12.6))], white, 1.0, 11 + k, 1.1, 1.0),
                    fur([(m(x), y) for x, y in ((2.8, 19.5), (10.4, 19.5), (10.4, 22.2), (2.4, 22.2))], white, 1.4, 13 + k, 1.3, 0.9)]
        return out
    ring = [(11.6 + 4.3 * math.cos(2 * math.pi * k / 18), 6.5 + 5.0 * math.sin(2 * math.pi * k / 18)) for k in range(18)]
    rng = random.Random(5)
    out = [flat(ring, 0.5, P("26262a", 0.9), 0.0, name="hood")]
    for k in range(26):
        a = 2 * math.pi * k / 26
        if math.sin(a) > 0.86:        # open at the throat, where the two edges begin
            continue
        out.append(B.ico(rng.uniform(1.15, 1.4), at=(11.6 + 3.9 * math.cos(a), -6.5 - 4.6 * math.sin(a), 0.8), material=P(white[k % 4], 0.95), subdiv=1, name="tuft"))
    return out


def townsmen(which="near"):
    """GSGOODS 11: the two townsmen from the front, as broad as the original's: the left one in grey with a dark hat, the
    right one in brown with a pale sleeve, both in dark boots; the Tripo models."""
    import bmesh
    import numpy as np
    objs = _tripo("../things/citizens_front.glb")
    near = which == "near"
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        # The two are one model: the loose parts whose middle lies on this one's side.
        seen, gone = set(), []
        for v in bm.verts:
            if v in seen:
                continue
            seen.add(v)
            group, todo = [v], [v]
            while todo:
                for e in todo.pop().link_edges:
                    for w in e.verts:
                        if w not in seen:
                            seen.add(w)
                            group.append(w)
                            todo.append(w)
            if (sum(w.co.y for w in group) / len(group) < -0.02) != near:
                gone += group
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
        mid = -0.205 if near else 0.17
        for v in bm.verts:
            x, y, z = v.co
            v.co = Vector(((y - mid) * 24 * 1.22 + (-5.4 if near else 5.4), -x * 24 + (0 if near else 5), z * 23))
        bm.to_mesh(o.data)
        bm.free()
        img, px = _texture(o)
        rgb = px[:, :, :3]
        v, low = rgb.max(2), rgb.min(2)
        sat = (v - low) / np.maximum(v, 1e-6)
        if near:
            pale = (sat < 0.38) & (v > 0.28)
            green = (rgb[:, :, 1] >= v - 1e-6) & (sat > 0.45)
            rgb[green] *= np.float32([0.66, 0.80, 0.9])
            rgb[pale] = v[pale][:, None] * np.float32([0.60, 0.60, 0.63])
        else:
            rgb[:] = np.clip(rgb * np.float32([0.88, 0.84, 0.84]), 0, 1)
        img.pixels.foreach_set(px.reshape(-1))
        img.update()
        o.data.materials.append(P("38383c", 0.6))
        o.data.materials.append(P("c8c8ca", 0.8))
        for p in o.data.polygons:
            if p.center.z < 3.4:
                p.material_index = len(o.data.materials) - 2
            elif not near and p.center.x > 8.6 and 10.6 < p.center.z < 17.8:
                p.material_index = len(o.data.materials) - 1
    return objs
