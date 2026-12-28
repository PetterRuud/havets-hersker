"""Subjects built in Blender code for the small icons and pointers (small.json, "build"): the town's
demolish button (a torch over a house), the treaty symbols' card, laurel, dove and iron ball,
and the mouse pointers (the rapier, the target marker, the boarding hook, the shield, the exit
door, the spear points and the coloured arrows). render.py adds them to the command icons' build.py,
whose helpers and materials they use, before running its icon_render.py.

Units as in build.py: an object about two units across, standing on z = 0 with its front to -y; the
flat ones (the treaty card and everything laid on it, the pointers) lie in the xy plane, x right and
y up in a view from straight above, their thickness along +z.
"""
import math
import random

from mathutils import Matrix, Vector

from build import M, arrow, box, cyl, door_arch, ico, lathe, mat, place, slab, sword, torus, tube, uvsphere


def S(kind):
    """This folder's materials, beside build.M's."""
    table = {
        "flame_out": dict(col="ff7a10", rough=0.6, emit=2.2),
        "flame_mid": dict(col="ffb020", rough=0.6, emit=2.6),
        "flame_in": dict(col="fff080", rough=0.6, emit=3.0),
        "pitch": dict(col="2a2018", rough=0.8),
        "roof": dict(col="c0402a", col2="a83424", tex="noise", scale=7.0, rough=0.7),
        "wall": dict(col="a8a29a", col2="8c867e", tex="noise", scale=9.0, rough=0.85),
        "window": dict(col="1c1a20", rough=0.4),
        # The treaty card: the original's grey-brown speckled sheet (PICONS chunk 2, its mean
        # 9a8a78 with 7a6a5a and b0a090 specks), its rolled edges lighter.
        "card": dict(col="9c8a74", col2="85735f", tex="noise", scale=14.0, rough=0.85),
        "card_roll": dict(col="c8beae", col2="aea392", tex="noise", scale=10.0, rough=0.7),
        "card_back": dict(col="e2ddd2", rough=0.6),
        "gilt": dict(col="d8b050", rough=0.35, metal=0.7),
        "leaf": dict(col="3aa83a", rough=0.5),
        "leaf_dark": dict(col="228a2c", rough=0.5),
        "stem": dict(col="4a6a20", rough=0.6),
        "dove": dict(col="f2f0ea", rough=0.55),
        "dove_shade": dict(col="d8d8dc", rough=0.55),
        "beak": dict(col="d89040", rough=0.5),
        "skin": dict(col="e0a070", rough=0.6),
        "skin_dark": dict(col="c88858", rough=0.6),
        "sleeve": dict(col="6a3c1c", col2="5a3216", tex="noise", scale=8.0, rough=0.75),
        "cuff": dict(col="ece6d6", rough=0.6),
        "marker": dict(col="c8ccd2", rough=0.3, metal=0.6),
        "shield_red": dict(col="d42020", rough=0.4),
        "shield_yellow": dict(col="f0d020", rough=0.4),
        "point": dict(col="c89048", rough=0.3, metal=0.8),
        "shaft": dict(col="8a5a2a", col2="74481e", tex="wood", scale=1.6, rough=0.6),
        "ptr_red": dict(col="d81818", rough=0.35),
        "ptr_blue": dict(col="1c28d0", rough=0.35),
        "ptr_green": dict(col="18b018", rough=0.35),
        "ptr_yellow": dict(col="f0e010", rough=0.35),
    }
    return mat("s_" + kind, **table[kind])


def _mesh_from(verts, faces, name, material):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if material is not None:
        me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


# --- The demolish button: a torch over a house ---------------------------------------------------

def flame(h=1.0, r=0.32):
    """A low-poly flame: three nested teardrops, the outer orange, the core pale yellow, each
    twisted a little and leaning, so their facets flicker in the light."""
    out = []
    for k, (kind, s) in enumerate((("flame_out", 1.0), ("flame_mid", 0.74), ("flame_in", 0.48))):
        prof = [(0, 0), (r * s * 0.7, 0.08 * h), (r * s, 0.25 * h * s), (r * s * 0.82, 0.48 * h * s),
                (r * s * 0.45, 0.75 * h * s), (0, h * s)]
        o = lathe(prof, S(kind), segs=7, start=k * 17, name="flame")
        place(o, at=(0, -0.04 * k, 0.0))
        out.append(o)
    # Two tongues beside the main flame.
    for side in (-1, 1):
        o = lathe([(0, 0), (r * 0.42, 0.1 * h), (r * 0.3, 0.32 * h), (0, 0.52 * h)], S("flame_out"), segs=5,
                  name="tongue")
        place(o, rot=(0, 28 * side, 0), at=(0.12 * side, 0.02, 0.1 * h))
        out.append(o)
    return out


def torch(length=2.0):
    """A torch standing on z = 0: a tapered wooden handle, a wrapped head of pitch, the flame."""
    out = [cyl(0.07, length, at=(0, 0, length / 2), material=M("wood"), segs=7, r2=0.1, name="handle"),
           cyl(0.15, 0.32, at=(0, 0, length + 0.1), material=S("pitch"), segs=7, r2=0.18, name="head")]
    for z in (length - 0.02, length + 0.2):
        out.append(torus(0.16, 0.035, at=(0, 0, z), material=M("iron"), segs=10, rsegs=4, name="band"))
    for o in flame(1.75, 0.5):
        place(o, at=(0, 0, length + 0.2))
        out.append(o)
    return out


def house():
    """A small stone house with a red gabled roof, its gable to the front (-y): two dark windows and
    a door in the front, a window in the side."""
    w, d, h = 1.3, 1.5, 0.95
    out = [box((w, d, h), at=(0, 0, h / 2), material=S("wall"), bevel=0.02, name="walls")]
    # The gable: a triangle on each end, the roof two slabs along y.
    rise = 0.62
    for y in (-d / 2, d / 2):
        g = slab([(-w / 2, 0), (w / 2, 0), (0, rise)], 0.02, 0.0, S("wall"), name="gable")
        place(g, rot=(90, 0, 0), at=(0, y + 0.01, h))
        out.append(g)
    slope = math.hypot(w / 2 + 0.12, rise + 0.08)
    ang = math.degrees(math.atan2(rise + 0.08, w / 2 + 0.12))
    for side in (-1, 1):
        r = box((slope, d + 0.24, 0.09), material=S("roof"), bevel=0.015, name="roof")
        place(r, rot=(0, ang * side, 0))
        place(r, at=(side * (w / 2 + 0.12) / 2, 0, h + rise / 2 + 0.02))
        out.append(r)
    out.append(box((0.08, d + 0.26, 0.08), at=(0, 0, h + rise + 0.06), material=S("roof"), name="ridge"))
    # Openings on the front (y = -d/2) and on the right side (x = w/2).
    for x in (-0.38, 0.38):
        out.append(box((0.22, 0.04, 0.26), at=(x, -d / 2 - 0.01, 0.6), material=S("window")))
    out.append(box((0.26, 0.04, 0.42), at=(0, -d / 2 - 0.01, 0.21), material=M("wood_dark")))
    for y in (-0.3, 0.35):
        out.append(box((0.04, 0.22, 0.26), at=(w / 2 + 0.01, y, 0.6), material=S("window")))
    out.append(box((0.04, 0.22, 0.26), at=(0, -d / 2 - 0.01, h + 0.2), material=S("window")))
    return out


# --- The treaty symbols ----------------------------------------------------------------------------

CARD_W, CARD_H = 4.3, 3.0


def _sheet(pts, z, material, name, jitter=0.03, seed=1, step=0.36):
    """A flat sheet over the polygon pts (counter-clockwise, convex), cut into a grid of triangles
    whose points are lifted a little at random: the low-poly paper's facets."""
    rnd = random.Random(seed)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    nx = max(2, int(round((x1 - x0) / step)))
    ny = max(2, int(round((y1 - y0) / step)))

    def inside(x, y):
        n = len(pts)
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (bx - ax) * (y - ay) - (by - ay) * (x - ax) < -1e-6:
                return False
        return True

    verts, faces, index = [], [], {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            y = y0 + (y1 - y0) * j / ny
            edge = i in (0, nx) or j in (0, ny)
            index[i, j] = len(verts)
            verts.append((x, y, z + (0 if edge else rnd.uniform(-jitter, jitter))))
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = index[i, j], index[i + 1, j], index[i + 1, j + 1], index[i, j + 1]
            for tri in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                cx = sum(verts[t][0] for t in tri) / 3
                cy = sum(verts[t][1] for t in tri) / 3
                if inside(cx, cy):
                    faces.append(tri)
    return _mesh_from(verts, faces, name, material)


def treaty_card(curl=False, flap_only=False):
    """PICONS chunk 2's card: a small scroll lying flat, its paper in facets between two rolls on the
    left and right, a thin gilt line along the top and bottom. curl=True cuts its lower right corner
    off on the diagonal and lays the corner back over the paper, rolled, its pale back up (the
    offered treaty); flap_only renders that rolled corner alone, to lay over the symbol."""
    w, h = CARD_W, CARD_H
    roll_r = 0.16
    x0, x1 = -w / 2 + roll_r * 1.6, w / 2 - roll_r * 1.6
    y0, y1 = -h / 2, h / 2
    cut = 1.22   # the corner's legs (the original's 14 of the card's 43 x 30 pixels)
    out = []
    if not flap_only:
        if curl:
            # The paper's corner cut on the diagonal; the right roll ends where the cut meets it.
            pts = [(x0, y0), (x1 - cut + roll_r * 1.6, y0), (x1, y0 + cut - roll_r * 1.6), (x1, y1), (x0, y1)]
        else:
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        out.append(_sheet(pts, 0.1, S("card"), "card", seed=3))
        out.append(box((x1 - x0, 0.05, 0.03), at=((x0 + x1) / 2, y1 - 0.1, 0.13), material=S("gilt"), name="gilt"))
        if curl:
            out.append(box((x1 - x0 - cut, 0.05, 0.03), at=((x0 + x1 - cut) / 2, y0 + 0.1, 0.13), material=S("gilt"),
                           name="gilt"))
        else:
            out.append(box((x1 - x0, 0.05, 0.03), at=((x0 + x1) / 2, y0 + 0.1, 0.13), material=S("gilt"), name="gilt"))
        # The rolls: a faceted cylinder along y on each side, the paper wound round it.
        left = cyl(roll_r, h + 0.08, at=(x0 - roll_r * 0.6, 0, roll_r), material=S("card_roll"), segs=8,
                   rot=(90, 0, 0), name="roll")
        out.append(left)
        top = y1 + 0.04
        bottom = y0 + cut - 0.1 if curl else y0 - 0.04
        right = cyl(roll_r, top - bottom, at=(x1 + roll_r * 0.6, (top + bottom) / 2, roll_r), material=S("card_roll"),
                    segs=8, rot=(90, 0, 0), name="roll")
        out.append(right)
    if curl or flap_only:
        out += _flap(x1 + roll_r * 1.6, y0, cut)
    return out


def _flap(xr, yb, cut):
    """The lower right corner turned back over the card along the diagonal, rolled up as it turns:
    a strip of the corner's triangle, mirrored over the fold, its far point lifted into a curl."""
    n = 6
    # The fold runs from (xr - cut, yb) to (xr, yb + cut); the mirrored corner's point is
    # (xr - cut, yb + cut).
    a = Vector((xr - cut, yb, 0))
    b = Vector((xr, yb + cut, 0))
    tip = Vector((xr - cut, yb + cut, 0))
    mid = (a + b) / 2
    toward = (tip - mid).normalized()
    reach = (tip - mid).length * 0.86
    verts, faces = [], []
    # Rows from the fold towards the tip; each row's width shrinks with the triangle, its height
    # rises along a quarter circle (the curl).
    rows = []
    for k in range(n + 1):
        t = k / n
        s = reach * t
        lift = 0.12 + 0.34 * (1 - math.cos(t * math.pi / 2))
        back = 0.18 * math.sin(t * math.pi / 2) ** 2
        half = (1 - t * 0.86) * (b - a).length / 2
        c = mid + toward * (s - back)
        side = (b - a).normalized()
        rows.append([len(verts), len(verts) + 1])
        verts.append(tuple(c - side * half + Vector((0, 0, lift))))
        verts.append(tuple(c + side * half + Vector((0, 0, lift))))
    for k in range(n):
        p, q = rows[k], rows[k + 1]
        faces.append((p[0], p[1], q[1], q[0]))
    o = _mesh_from(verts, faces, "flap", S("card_back"))
    sol = o.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.03
    import bpy
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="thick")
    o.select_set(False)
    return [o]


def _leaf(length=0.34, width=0.13, material=None):
    pts = [(0, 0), (length * 0.3, -width / 2), (length * 0.75, -width * 0.38), (length, 0),
           (length * 0.75, width * 0.38), (length * 0.3, width / 2)]
    return slab(pts, 0.05, 0.012, material, name="leaf")


def laurel(R=1.0, leaves=8, gap=26):
    """Two laurel branches from the bottom round to the top, open there (the original's green
    wreath): a thin stem on the circle, pairs of pointed leaves along it, the outer row a shade
    darker, each tilted so its facets catch the light."""
    out = []
    rnd = random.Random(5)
    for side in (-1, 1):
        a0, a1 = -90, 90 - gap
        pts = []
        for i in range(25):
            a = math.radians(a0 + (a1 - a0) * i / 24)
            pts.append((side * R * math.cos(a), R * math.sin(a), 0.06))
        out.append(tube(pts, 0.025, S("stem"), segs=4))
        for i in range(leaves):
            t = (i + 0.6) / (leaves + 0.2)
            a = math.radians(a0 + (a1 - a0) * t)
            px, py = side * R * math.cos(a), R * math.sin(a)
            # The tangent along the branch towards its tip.
            tx, ty = -math.sin(a) * side, math.cos(a)
            heading = math.degrees(math.atan2(ty, tx))
            size = 1.0 - 0.25 * t
            for k, (off, kind, splay) in enumerate(((1, "leaf_dark", 38), (-1, "leaf", -38))):
                leaf = _leaf(0.36 * size, 0.15 * size, S(kind))
                place(leaf, rot=(rnd.uniform(-14, 14), 0, 0))
                place(leaf, rot=(0, 0, heading + splay * side))
                place(leaf, at=(px, py, 0.07 + 0.01 * k))
                out.append(leaf)
        # The tip: one leaf along the branch.
        a = math.radians(a1)
        tip = _leaf(0.3, 0.13, S("leaf"))
        place(tip, rot=(0, 0, math.degrees(math.atan2(math.cos(a), -math.sin(a) * side))))
        place(tip, at=(side * R * math.cos(a), R * math.sin(a), 0.08))
        out.append(tip)
    return out


def dove():
    """A white dove in flight to the right, seen from its side (lying in the xy plane): the body
    and head, a short beak, the tail fanned behind, both wings raised, the far one behind."""
    out = [uvsphere(0.5, at=(0, 0, 0.3), material=S("dove"), segs=10, rings=6, scale=(1.0, 0.46, 0.5), name="body")]
    place(out[0], rot=(0, 0, 14))
    out.append(uvsphere(0.2, at=(0.5, 0.2, 0.34), material=S("dove"), segs=8, rings=5, name="head"))
    b = cyl(0.07, 0.17, at=(0, 0, 0), material=S("beak"), segs=5, r2=0.0, name="beak")
    place(b, rot=(0, 90, 0), at=(0.74, 0.18, 0.36))
    out.append(b)
    out.append(uvsphere(0.032, at=(0.57, 0.26, 0.52), material=M("black"), segs=6, rings=4, name="eye"))
    tail = slab([(-0.3, 0.03), (-0.95, -0.05), (-1.02, -0.2), (-0.94, -0.33), (-0.3, -0.16)], 0.06, 0.012,
                S("dove"), at=(0, 0, 0.26), name="tail")
    out.append(tail)
    for k, (z, s, rot, kind) in enumerate(((0.12, 0.86, 18, "dove_shade"), (0.5, 1.0, 0, "dove"))):
        pts = [(0.25, 0.08), (0.05, 0.42), (-0.25, 0.78), (-0.58, 1.02), (-0.72, 0.92), (-0.62, 0.74),
               (-0.74, 0.62), (-0.6, 0.48), (-0.68, 0.36), (-0.48, 0.24), (-0.5, 0.12), (-0.25, 0.02)]
        wing = slab([(x * s, y * s) for x, y in pts], 0.06, 0.015, S(kind), name="wing")
        place(wing, rot=(rot - 10, 0, rot), at=(0.1 if k else 0.18, 0.05, z))
        out.append(wing)
    return out


def iron_ball(r=0.62):
    return [ico(r, at=(0, 0, r), material=M("iron"), subdiv=2, name="ball")]


def rapier(length=2.6):
    """GCURSORS 0, the arrow: a slim sword lying along +y, pommel at the origin, a cup guard."""
    out = [uvsphere(0.1, at=(0, 0, 0.1), material=M("steel"), segs=8, rings=6),
           cyl(0.055, 0.42, at=(0, 0.3, 0.1), material=M("leather"), segs=7, rot=(90, 0, 0)),
           box((0.56, 0.08, 0.08), at=(0, 0.54, 0.1), material=M("steel"), bevel=0.02, name="guard")]
    for x in (-0.28, 0.28):
        out.append(uvsphere(0.06, at=(x, 0.54, 0.1), material=M("steel"), segs=6, rings=4))
    out.append(uvsphere(0.13, at=(0, 0.6, 0.1), material=M("steel"), segs=8, rings=5, scale=(1, 0.6, 0.8)))
    b0, b1, w = 0.62, length, 0.07
    out.append(slab([(-w, b0), (w, b0), (w * 0.55, b1 - 0.4), (0, b1), (-w * 0.55, b1 - 0.4)], 0.08, 0.0, M("steel"),
                    at=(0, 0, 0.06), name="blade"))
    return out


def marker():
    """GCURSORS 2..5's target mark: a steel ring with a dark cross inside it."""
    out = [torus(0.8, 0.17, at=(0, 0, 0.17), material=S("marker"), segs=20, rsegs=6, name="ring")]
    for a in (45, -45):
        out.append(box((1.3, 0.2, 0.12), at=(0, 0, 0.1), material=M("iron"), rot=(0, 0, a), name="cross"))
    return out


def gold_sword():
    """GCURSORS 2: the battle's sword, its hilt gold."""
    out = sword(length=2.4)
    return out


# How square the hook's blade bends (1 a circle, lower squarer).
SQUARE = 0.6


def hook():
    """GCURSORS 3: a boarding hook as the original's: a wooden pole lying along +y, a long iron shank
    out of its socket, and at the top a broad, flat iron blade curving over to the right and down,
    tapering to its point (a thin crook on a pole read as a walking cane)."""
    out = [cyl(0.075, 1.55, at=(0, 0.78, 0.08), material=S("shaft"), segs=7, rot=(90, 0, 0), name="pole")]
    out.append(torus(0.085, 0.025, at=(0, 0.55, 0.08), material=M("iron"), segs=8, rsegs=4, rot=(90, 0, 0)))
    out.append(cyl(0.11, 0.32, at=(0, 1.6, 0.1), material=M("iron"), segs=7, r2=0.09, rot=(90, 0, 0), name="socket"))
    out.append(box((0.17, 0.72, 0.14), at=(0, 2.04, 0.1), material=M("steel_dark"), bevel=0.03, name="shank"))
    # The blade: a wide squared arc about c from just left of the shank's top (160 degrees) over the top and
    # down the right side to 70 degrees below it, nearly to the socket's height, its width falling
    # from 0.44 to a point.
    c, r_out = (0.62, 2.02), 0.84
    outer, inner = [], []
    n = 22
    for k in range(n + 1):
        t = k / n
        a = math.radians(160 - 230 * t)
        w = 0.44 * (1 - t) ** 0.8 + 0.02
        # A squared arc (a superellipse), the top a bar and a corner over the right, as the original's.
        cx, sy = math.cos(a), math.sin(a)
        sq = (math.copysign(abs(cx) ** SQUARE, cx), math.copysign(abs(sy) ** SQUARE, sy))
        outer.append((c[0] + r_out * sq[0], c[1] + r_out * sq[1]))
        inner.append((c[0] + (r_out - w) * sq[0], c[1] + (r_out - w) * sq[1]))
    # Clockwise as built, so reversed for slab's counter-clockwise outline.
    # The original's head is grey, shining iron: the icons' dark steel.
    out.append(slab(list(reversed(outer)) + inner, 0.16, 0.03, M("steel_dark"), at=(0, 0, 0.02), name="blade"))
    return out


def shield():
    """GCURSORS 4: a heater shield in a steel rim, quartered red and yellow under a steel cross."""
    pts = [(-0.75, 0.95), (0.75, 0.95), (0.75, 0.1), (0.6, -0.45), (0.3, -0.85), (0, -1.05),
           (-0.3, -0.85), (-0.6, -0.45), (-0.75, 0.1)]
    out = [slab(pts, 0.14, 0.05, M("steel"), name="rim")]
    inner = [(x * 0.84, y * 0.86 + 0.02) for x, y in pts]
    quads = [("shield_red", lambda x, y: x < 0 and y > 0), ("shield_yellow", lambda x, y: x >= 0 and y > 0),
             ("shield_yellow", lambda x, y: x < 0 and y <= 0), ("shield_red", lambda x, y: x >= 0 and y <= 0)]
    for kind, test in quads:
        part = _clip_quadrant(inner, test)
        if len(part) >= 3:
            out.append(slab(part, 0.06, 0.0, S(kind), at=(0, 0, 0.14), name="field"))
    out.append(box((0.16, 1.75, 0.06), at=(0, -0.05, 0.22), material=M("steel"), bevel=0.02, name="pale"))
    out.append(box((1.3, 0.16, 0.06), at=(0, 0.0, 0.22), material=M("steel"), bevel=0.02, name="fess"))
    return out


def _clip_quadrant(pts, test):
    """The part of a convex polygon in one quadrant about the origin (Sutherland-Hodgman on x = 0
    and y = 0)."""
    def clip(poly, keep, cross):
        out = []
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            ka, kb = keep(a), keep(b)
            if ka:
                out.append(a)
            if ka != kb:
                out.append(cross(a, b))
        return out
    sx = 1 if test(1, 1) or test(1, -1) else -1
    sy = 1 if test(1, 1) or test(-1, 1) else -1
    if not test(sx, sy):
        sy = -sy
    poly = clip(pts, lambda p: p[0] * sx >= 0,
                lambda a, b: (0.0, a[1] + (b[1] - a[1]) * (0 - a[0]) / (b[0] - a[0])))
    poly = clip(poly, lambda p: p[1] * sy >= 0,
                lambda a, b: (a[0] + (b[0] - a[0]) * (0 - a[1]) / (b[1] - a[1]), 0.0))
    return poly


def exit_door():
    """GCURSORS 6: the arched wooden door, a dark seam between its two leaves, a ring handle and a
    green arrow pointing out to the left."""
    out = door_arch(planks=6, w=1.5, h=2.1)
    out.append(box((0.05, 2.0, 0.26), at=(0.0, -0.05, 0.13), material=M("wood_dark"), name="seam"))
    out.append(torus(0.08, 0.025, at=(-0.18, -0.1, 0.27), material=M("steel"), segs=10, rsegs=4, name="ring"))
    for o in arrow("green", length=0.58, width=0.2, head=0.44, head_len=0.3, depth=0.12):
        place(o, at=(0.29, 0, 0), rot=(0, 0, 180))
        place(o, at=(0.38, -0.1, 0.24))
        out.append(o)
    return out


def spear(point="up"):
    """GCURSORS 7 and 8: a bronze spear point on a short wooden shaft, its blade a broad flat diamond
    with a raised middle rib (the original's is 15 wide and 28 tall, the head over half of it)."""
    out = [cyl(0.19, 1.0, at=(0, -0.42, 0.2), material=S("shaft"), segs=7, rot=(90, 0, 0), name="shaft")]
    out.append(cyl(0.23, 0.34, at=(0, 0.2, 0.22), material=S("point"), segs=7, r2=0.17, rot=(-90, 0, 0), name="socket"))
    blade = [(0, 1.75), (-0.66, 0.62), (-0.56, 0.36), (0, 0.5), (0.56, 0.36), (0.66, 0.62)]
    out.append(slab(blade, 0.16, 0.04, S("point"), at=(0, 0, 0.12), name="blade"))
    out.append(slab([(0, 1.68), (-0.13, 0.62), (0, 0.4), (0.13, 0.62)], 0.14, 0.03, S("point"), at=(0, 0, 0.22),
                    name="rib"))
    if point == "down":
        for o in out:
            place(o, rot=(0, 0, 180))
    return out


def pointer(colour="red"):
    """GCURSORS 9..12: the battle's coloured arrow, its point at the top left, a pale bevel."""
    pts = [(0, 0), (0, -1.5), (0.36, -1.16), (0.64, -1.78), (0.92, -1.64), (0.64, -1.04), (1.12, -1.04)]
    return [slab(pts, 0.18, 0.05, S("ptr_" + colour), name="pointer")]
