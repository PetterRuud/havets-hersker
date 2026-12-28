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


# --- The mission objects ----------------------------------------------------------------------------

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
