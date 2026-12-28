"""Subjects built in Blender code for the small icons and pointers (small.json, "build"): the town's
demolish button (the house the torch is held to), the treaty symbols' card, the wreath and the dove of peace and
the hand with the money bag of trade, and the mouse pointers (the rapier, the target marker, the exit
door, the arrowheads and the coloured arrows). render.py adds them to the command icons' build.py,
whose helpers and materials they use, before running its icon_render.py.

Units as in build.py: an object about two units across, standing on z = 0 with its front to -y; the
flat ones (the treaty card and everything laid on it, the pointers) lie in the xy plane, x right and
y up in a view from straight above, their thickness along +z. The house, the wreath, the dove, the hand and the
bag, the door, the arrowheads and the coloured arrows are built in the original frame's own pixels with
build_front.py's helpers (F).
"""
import math
import random

from mathutils import Vector

import build_front as F
from build import M, box, cyl, mat, slab, sword, torus, uvsphere


def S(kind):
    """This folder's materials, beside build.M's."""
    table = {
        # The treaty card: the original's grey-brown speckled sheet (PICONS chunk 2, its mean
        # 9a8a78 with 7a6a5a and b0a090 specks), its rolled edges lighter.
        "card": dict(col="9c8a74", col2="85735f", tex="noise", scale=14.0, rough=0.85),
        "card_roll": dict(col="c8beae", col2="aea392", tex="noise", scale=10.0, rough=0.7),
        "card_back": dict(col="e2ddd2", rough=0.6),
        "gilt": dict(col="d8b050", rough=0.35, metal=0.7),
        "marker": dict(col="c8ccd2", rough=0.3, metal=0.6),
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


# --- The demolish button ---------------------------------------------------------------------------

def torched_house():
    """TCOMMS 1: the house the torch is held to, turned a little to the right: its light front with two rows of two
    dark windows, its side in the shade, and the red roof whose slope one sees."""
    front, side, dark, slit = F.P("a4a29e", 0.8), F.P("66625c", 0.85), F.P("48484a", 0.85), F.P("30241e", 0.8)
    red, deep, light = F.P("b83848", 0.6), F.P("6e1c24", 0.7), F.P("f06058", 0.5)
    out = [F.flat([(9.0, 13.0), (12.8, 8.8), (17.4, 4.6), (22.0, 9.8), (21.2, 16.6), (16.2, 22.0), (9.0, 22.0)], 0.5, dark, -0.2, name="under"),
           F.flat([(9.0, 13.0), (16.2, 14.6), (16.2, 22.0), (9.0, 22.0)], 0.6, front, name="front"),
           F.flat([(9.0, 13.2), (12.8, 9.6), (16.4, 14.8), (16.2, 15.0)], 0.6, F.P("86827c", 0.8), name="gable"),
           F.flat([(16.2, 14.6), (21.2, 10.0), (21.2, 16.6), (16.2, 22.0)], 0.6, side, name="side"),
           F.flat([(17.4, 15.6), (19.2, 13.8), (19.2, 17.0), (17.4, 19.0)], 0.1, dark, 0.6, name="window")]
    for x in (10.2, 13.2):
        for y in (14.6, 18.0):
            out.append(F.flat([(x, y), (x + 1.9, y), (x + 1.9, y + 1.8), (x, y + 1.8)], 0.1, slit, 0.6, name="window"))
    out += [F.flat([(12.8, 8.8), (17.4, 4.6), (22.2, 9.8), (16.6, 15.0)], 0.6, red, 0.7, 0.1, "roof"),
            F.flat([(12.2, 9.6), (17.0, 4.8), (17.6, 5.2), (13.4, 10.2)], 0.3, deep, 1.3, name="ridge"),
            F.flat([(14.4, 10.2), (18.2, 6.6), (18.9, 7.5), (15.2, 11.2)], 0.1, light, 1.3, name="shine")]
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


def _leaf(at, heading, length, width, z):
    """A thick leaf from its foot in frame pixels, folded along the middle: one half light, the other dark."""
    d, foot = Vector((math.cos(heading), math.sin(heading))), Vector(at)
    n = Vector((-d.y, d.x))
    rib = [foot, foot + d * length * 0.5, foot + d * length]
    left, right = [[foot + d * length * k + n * width * w * side for k, w in ((0.22, 0.42), (0.58, 0.5))] for side in (-1, 1)]
    verts = [(q.x, -q.y, z + h) for q, h in ((rib[0], 0.2), (rib[1], 0.8), (rib[2], 0.1), (left[0], 0), (left[1], 0), (right[0], 0), (right[1], 0))]
    faces = [(0, 3, 1), (3, 4, 1), (4, 2, 1), (0, 1, 5), (5, 1, 6), (6, 1, 2)]
    up = (left[1] - rib[1]).dot(Vector((-0.6, -0.8))) > 0      # the half towards the light
    mats = [F.P("46d840", 0.5), F.P("14a014", 0.55)]
    return F.mesh(verts, faces, mats, lambda i, c: 0 if (i < 3) == up else 1, "leaf")


def wreath():
    """PICONS, peace: the thick green wreath, two branches from the foot up to the open top."""
    cx, cy, rx, ry = 23.6, 15.2, 11.7, 11.4
    at = lambda a: (cx + rx * math.cos(a), cy + ry * math.sin(a))
    out = []
    for side in (-1, 1):
        ends = (90, 90 + side * 143)
        angles = [math.radians(ends[0] + (ends[1] - ends[0]) * i / 16) for i in range(17)]
        out.append(F.ridge([at(a) for a in angles], [1.6] * 16 + [0.8], F.P("0c7814", 0.6), 0.0, 0.6, "branch"))
        for i in range(10):
            a = math.radians(90 + side * (2 + 14.6 * i))
            heading = a + side * math.pi / 2
            for k, splay in enumerate((0.52, -0.52)):
                out.append(_leaf(at(a + side * 0.1 * k), heading + splay, 4.0 - 0.06 * i, 2.5, 0.5 + 0.04 * i + 0.25 * k))
        a = math.radians(ends[1] - side * 4)
        out.append(_leaf(at(a), a + side * math.pi / 2, 3.2, 2.2, 1.4))
    return out


def peace_dove():
    """PICONS, peace: the white dove flying to the right, its wings raised to the upper left, the tail spread at the
    lower left, a yellow beak and the feet drawn up."""
    white, pale, grey, shade = F.P("fafaf8", 0.5), F.P("dcdcdc", 0.55), F.P("b0b2b6", 0.6), F.P("8c929c", 0.6)
    feet = F.P("b87818", 0.6)
    out = [F.faceted([(24.2, 13.6), (22.8, 10.0), (23.6, 6.6), (25.4, 8.6), (26.6, 11.8), (27.2, 13.8)], (24.6, 10.6), [shade, grey, grey, shade], 0.0, 0.5, name="far wing"),
           F.faceted([(21.6, 15.6), (19.6, 17.4), (16.0, 17.6), (15.8, 18.8), (17.0, 20.0), (20.0, 19.4), (23.6, 18.8)], (19.4, 18.4), [pale, white, grey, pale, grey, shade, grey], 0.2, 0.6, name="tail"),
           F.bar((25.4, 17.8), (24.6, 19.8), 1.0, feet, 0.0, 0.6, "foot"), F.bar((27.2, 17.6), (26.6, 19.6), 1.0, feet, 0.0, 0.6, "foot"),
           F.faceted([(20.0, 17.2), (21.6, 14.4), (24.6, 13.0), (27.4, 12.8), (30.0, 13.8), (30.4, 15.4), (28.6, 17.6), (25.0, 19.0), (21.6, 18.8)], (25.6, 15.4),
                     [pale, white, white, white, pale, pale, grey, grey, pale], 0.6, 1.0, name="body"),
           F.faceted([(27.4, 12.6), (28.6, 11.4), (30.2, 11.4), (31.2, 12.4), (31.0, 14.2), (29.6, 15.2), (27.8, 14.6)], (29.4, 13.0), [white, white, white, pale, pale, pale, white], 1.2, 0.9, name="head"),
           F.faceted([(30.8, 12.0), (33.2, 13.2), (30.9, 14.0)], (31.6, 13.0), [F.P("f8c848", 0.5), F.P("d08c20", 0.5), F.P("e8b038", 0.5)], 1.2, 0.5, name="beak"),
           F.flat([(29.5, 12.4), (30.2, 12.4), (30.2, 13.1), (29.5, 13.1)], 0.2, F.P("101014", 0.4), 2.0, name="eye"),
           F.faceted([(26.2, 16.2), (25.2, 12.4), (22.8, 9.2), (19.6, 5.8), (18.8, 9.0), (18.0, 9.6), (18.8, 12.0), (18.2, 13.0), (20.0, 15.0), (22.8, 16.8)], (21.6, 11.8),
                     [grey, white, white, white, pale, pale, white, grey, pale, grey], 1.8, 0.7, name="wing")]
    for a, b in (((19.4, 9.4), (21.4, 13.4)), ((20.8, 8.4), (23.2, 13.6))):
        out.append(F.bar(a, b, 0.5, grey, 2.4, 0.3, "feather"))
    return out


def money_hand(part="bag"):
    """PICONS, trade: an arm in a black sleeve and a white cuff, its fist round the tied neck of a brown money bag.
    Four layers, back to front: the bag, the sleeve, the cuff and the hand."""
    if part == "bag":
        tan, brown, umber, deep = F.P("a4763e", 0.75), F.P("85592a", 0.8), F.P("664018", 0.8), F.P("48300f", 0.85)
        out = [F.faceted([(26.0, 7.0), (22.8, 3.4), (24.8, 3.6), (25.6, 1.4), (27.2, 2.8), (29.2, 1.4), (29.6, 3.4), (31.4, 3.4), (29.8, 7.0)], (27.6, 5.0),
                         [umber, brown, tan, umber, tan, brown, umber, deep], 0.0, 0.6, name="tuft"),
               F.faceted([(25.8, 12.0), (30.0, 12.0), (31.6, 15.2), (34.2, 19.0), (35.2, 23.0), (33.8, 26.4), (30.6, 27.8), (25.8, 27.8), (22.8, 26.2), (21.8, 23.0), (22.8, 19.0), (24.8, 15.4)],
                         (27.6, 21.0), [brown, umber, umber, deep, deep, deep, deep, umber, brown, tan, tan, tan], 0.0, 2.2, name="bag")]
        for pts in ([(26.8, 12.6), (25.8, 16.6), (25.4, 20.4)], [(28.2, 12.6), (28.6, 16.0), (28.4, 19.4)], [(29.4, 12.8), (31.2, 16.8), (32.0, 20.4)]):
            out.append(F.stroke(pts, [1.0, 0.8, 0.2], deep, 1.4, 1.0, "fold"))
        return out
    if part == "sleeve":
        black, soft, edge = F.P("060608", 0.75), F.P("121216", 0.7), F.P("24242c", 0.65)
        return [F.faceted([(18.6, 9.4), (20.4, 14.0), (23.0, 20.4), (20.4, 21.8), (16.0, 23.0), (12.6, 21.6), (10.4, 18.6), (10.2, 14.6), (12.0, 11.6), (15.2, 10.4)], (15.0, 15.4),
                          [black, black, soft, black, black, soft, soft, edge, edge, soft], 0.0, 1.4, name="sleeve")]
    if part == "cuff":
        white, pale, blue = F.P("fafafa", 0.55), F.P("d4d8de", 0.6), F.P("8ea0b4", 0.6)
        out = [F.flat([(18.2, 9.2), (21.6, 8.0), (24.0, 11.8), (25.6, 17.0), (24.8, 20.8), (22.4, 21.4), (20.6, 17.2), (19.0, 13.0)], 0.5, white, name="cuff")]
        for a, b, m in (((19.6, 9.4), (23.8, 20.4), blue), ((21.2, 9.0), (24.8, 18.6), pale)):
            out.append(F.bar(a, b, 0.8, m, 0.5, 0.4, "pleat"))
        return out
    skin, light, warm, dark = F.P("f0bc88", 0.55), F.P("fcd8a4", 0.5), F.P("dc9468", 0.6), F.P("a45c38", 0.7)
    out = [F.faceted([(21.8, 8.6), (23.4, 6.0), (27.0, 5.4), (30.8, 5.8), (31.6, 9.4), (31.0, 12.6), (27.4, 13.6), (23.6, 13.0), (22.2, 11.4)], (25.4, 9.4),
                     [light, light, dark, dark, dark, dark, warm, skin, skin], 0.0, 1.0, name="fist")]
    for k, (x0, y, x1) in enumerate(((25.0, 6.6, 31.2), (25.2, 8.6, 32.2), (25.2, 10.6, 32.0), (25.4, 12.4, 30.8))):
        out.append(F.bar((x0, y), (x1, y + 0.2), 1.75, (light, skin, skin, warm)[k], 0.9, 1.1, "finger"))
    out.append(F.stroke([(22.6, 9.6), (24.4, 7.4), (27.2, 7.0)], [2.0, 2.0, 1.2], light, 1.8, 0.8, "thumb"))
    return out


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


def exit_arch(part="door"):
    """GCURSORS 6: the way out, a light wooden arch round a door of dark planks with a black gap between its leaves, a ring
    on the left one, and over the gap (a layer of its own) the green arrow out to the left."""
    if part == "arrow":
        return [F.flat([(14.8, 17.2), (18.6, 13.6), (18.6, 15.8), (23.2, 15.8), (23.2, 18.8), (18.6, 18.8), (18.6, 21.0)], 0.6, F.P("34c02c", 0.45), bevel=0.15, name="arrow"),
                F.flat([(15.9, 17.4), (23.0, 17.4), (23.0, 18.6), (18.4, 18.6), (18.4, 20.2)], 0.1, F.P("46801c", 0.5), 0.6, name="shade")]
    # The arch's outline from its left foot over the top to the right one, at its outer and its inner edge.
    outer = [(4.0, 31.4)] + F.curve((4.0, 9.4), (5.4, 6.2), (8.6, 3.2), (12.6, 1.4), (18.2, 1.4), (22.2, 3.2), (25.4, 6.2), (26.8, 9.4), n=2) + [(26.8, 31.4)]
    inner = [(6.6, 31.4)] + F.curve((6.6, 10.0), (7.6, 7.6), (9.8, 5.4), (13.0, 3.9), (17.8, 3.9), (21.0, 5.4), (23.2, 7.6), (24.2, 10.0), n=2) + [(24.2, 31.4)]
    n = len(outer)
    mid = [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(outer, inner)]
    verts = [(x, -y, z) for row, z in ((outer, 1.0), (mid, 1.7), (inner, 1.0)) for x, y in row]
    faces = [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in (0, 1) for i in range(n - 1)]
    wood = [F.P("c4945a", 0.65), F.P("9a653a", 0.65)]
    out = [F.mesh(verts, faces, wood, lambda i, c: i // (n - 1), "arch"), F.flat(inner, 0.3, F.P("0a0808", 0.9), name="dark")]
    def top(x):
        # The height of the inner arch over x.
        for (x0, y0), (x1, y1) in zip(inner, inner[1:]):
            if x0 <= x <= x1 and x1 > x0:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return inner[1][1]
    for left, planks in ((6.9, ("6e3a14", "865422", "5e3214", "90602a")), (16.4, ("42200e", "553010", "6a3a16", "7c4c20"))):
        w = 1.78
        for k, col in enumerate(planks):
            a, b = left + k * w, left + (k + 1) * w - 0.22
            out.append(F.flat([(a, 31.4), (a, top(a) + 0.4), (b, top(b) + 0.4), (b, 31.4)], 0.3, F.P(col, 0.75), 0.3, 0.06, "plank"))
    out.append(torus(1.25, 0.42, at=(12.3, -17.4, 0.9), material=F.P("b4b6ba", 0.35, 0.2), segs=10, rsegs=4, name="ring"))
    return out


def arrowhead(point="up"):
    """GCURSORS 7 and 8: a slender bronze arrowhead with drawn back barbs on its shaft, light down its left side and
    dark down its right (so also when it points down)."""
    gold, bright, tan, brown, umber = (F.P(c, r) for c, r in (("e4b870", 0.4), ("fce4a4", 0.35), ("a0682e", 0.5), ("5c3410", 0.55), ("3c1e08", 0.6)))
    at = (lambda x, y: (x, y)) if point == "up" else (lambda x, y: (x + 1.0, 31.4 - y))
    piece = lambda pts, z: [(*(lambda q: (q[0], -q[1]))(at(x, y)), z + h) for x, y, h in pts]
    def facets(pts, faces, mats, z, name):
        return F.mesh(piece(pts, z), faces, mats, lambda i, c: i, name)
    shaft = facets([(11.2, 14, 0), (12.6, 14, 0.8), (14.6, 14, 1.0), (17.6, 14, 0), (11.2, 30, 0), (12.6, 30, 0.8), (14.6, 30, 1.0), (17.6, 30, 0)],
                   [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], [tan, gold, brown], 0.0, "shaft")
    head = facets([(14.2, 1.4, 0), (7.0, 15.2, 0), (7.6, 17.2, 0), (11.6, 19.0, 0), (14.2, 16.8, 1.7), (21.6, 15.2, 0), (21.0, 17.2, 0), (17.0, 19.0, 0), (14.2, 19.0, 0.9), (11.9, 7.6, 0), (16.7, 8.0, 0)],
                  [(0, 9, 4), (9, 1, 4), (1, 2, 4), (2, 3, 4), (3, 8, 4), (0, 4, 10), (10, 4, 5), (5, 4, 6), (6, 4, 7), (7, 4, 8)],
                  [gold, gold, tan, tan, bright, brown, umber, gold, tan, umber], 0.9, "head")
    shine = F.flat([at(13.3, 5.4), at(13.8, 6.2), at(13.0, 11.4), at(11.6, 12.6)], 0.1, bright, 1.6, name="shine")
    return [shaft, head, shine]


def battle_arrow(edges, face):
    """GCURSORS 9 to 12: the battle's slim coloured arrow, its point at the top left, white along its upper right and grey
    along its lower left edges."""
    return F.bevelled([(0.8, 0.8), (12.7, 6.5), (10.3, 8.1), (14.8, 12.5), (12.5, 14.8), (8.3, 10.5), (6.5, 12.7)], 0.8, edges, face, None, (0.71, -0.71), mid=(7.6, 7.4))
