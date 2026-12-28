"""Subjects for the command icons that stand straight on, as the original's do: the harbor gate, the
computer, the treaties' sheet, the options' scroll, the sextant, the diskette, the wooden arrows, the
magnifiers, the anchor, the shield, the thin check and X, and the arrows that lie over them. icon_render.py looks here for a "build" that build.py has not.

Every subject is built in the original's own pixels, read off its 24 x 24 frame, so its parts have
the original's proportions. The flat ones lie in the xy plane, the frame's (px, py) at (px, -py), seen
from straight above (elev 90) with the light from the upper left (sun -45), as the original's have it.
The gate, the computer and the coins stand on z = 0 with their front to -y, seen from the front and a
little above, never turned.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import build as B

# A surface that faces the light comes out about this much brighter than its colour (the sun and the
# sky's fill together), so a colour read off the original is taken down by it first.
EXPOSURE = 1.35


def P(hexcol, rough=0.55, metal=0.0):
    """A plain material that comes out near an sRGB colour of the original's."""
    name = "px_%s_%s_%s" % (hexcol, rough, metal)
    m = bpy.data.materials.get(name)
    if m is None:
        m = B.mat(name, hexcol, rough, metal)
        c = [min(v / EXPOSURE, 1.0) for v in B.lin(hexcol)[:3]]
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c + [1.0]
    return m


def mesh(verts, faces, mats, pick, name="mesh"):
    """A flat shaded mesh with a material per face: pick(i, centre) is its number in mats."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats:
        me.materials.append(m)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for i, p in enumerate(me.polygons):
        p.material_index = pick(i, p.center)
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def px(points):
    """Frame pixels (y down) as points of the plane (y up)."""
    return [(x, -y) for x, y in points]


def flat(points, depth, material, z=0.0, bevel=0.0, name="flat"):
    """A flat shape by its outline in frame pixels, either way round."""
    pts = px(points)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    return B.slab(pts, depth, bevel, material, at=(0, 0, z), name=name, rounded=False)


def bar(a, b, width, material, z=0.0, depth=1.2, name="bar"):
    """A straight bar between two frame pixels, its top cut to a ridge."""
    return ridge([a, b], [width, width], material, z, depth, name)


def ridge(points, widths, material, z=0.0, depth=1.2, name="ridge"):
    """A stroke through frame pixels, as wide as widths at each, with a ridge along its middle: one
    side takes the light and the other the shade, as the original's strokes are drawn."""
    pts = [Vector((x, -y)) for x, y in points]
    verts, faces = [], []
    for i, p in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector((-along.y, along.x)) * widths[i] / 2
        for q, h in ((p + side, 0), (p + side * 0.92, depth * 0.45), (p, depth), (p - side * 0.92, depth * 0.45), (p - side, 0)):
            verts.append((q.x, q.y, z + h))
    for i in range(len(pts) - 1):
        for k in range(4):
            a = i * 5 + k
            faces.append((a, a + 1, a + 6, a + 5))
    n = (len(pts) - 1) * 5
    faces += [(0, 1, 2, 3, 4), (n, n + 1, n + 2, n + 3, n + 4)]
    return mesh(verts, faces, [material], lambda i, c: 0, name)


def curve(*points, n=6):
    """A smooth line through a few frame pixels (Catmull-Rom)."""
    p = [Vector(points[0]) * 2 - Vector(points[1])] + [Vector(q) for q in points] + [Vector(points[-1]) * 2 - Vector(points[-2])]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(q) for q in out + [p[-2]]]


def grown(widths, n):
    """n widths spread evenly over the given ones."""
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(widths) - 1)
        k = min(int(t), len(widths) - 2)
        out.append(widths[k] + (widths[k + 1] - widths[k]) * (t - k))
    return out


def stroke(points, widths, material, z=0.0, depth=1.2, name="stroke"):
    pts = curve(*points)
    return ridge(pts, grown(widths, len(pts)), material, z, depth, name)


def faceted(points, centre, mats, z=0.0, height=0.6, order=None, name="facets"):
    """A shape by its outline in frame pixels, cut like a stone: a facet from every edge up to the centre, in the
    colours of mats by turns (or by order, a number for each edge)."""
    n = len(points)
    verts = [(centre[0], -centre[1], z + height)] + [(x, -y, z) for x, y in points] + [(x, -y, z - 0.5) for x, y in points]
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
    return mesh(verts, faces, mats, lambda i, c: (order[i % n] if order else i) % len(mats), name)


def lying(profile, a, b, colours, pick=None, z=0.0, segs=12, rough=0.6, lift=0.0, name="turned"):
    """A turned body lying from frame pixel a to b: (radius, share of the way) pairs, in colours by pick(share, up),
    up from -1 at its lower right to 1 at its upper left. lift raises the end b (degrees)."""
    a, b = Vector((a[0], -a[1])), Vector((b[0], -b[1]))
    along = b - a
    o = B.lathe([(r, t * along.length) for r, t in profile], P(colours[0], rough), segs=segs, name=name)
    for c in colours[1:]:
        o.data.materials.append(P(c, rough))
    turn = Matrix.Rotation(math.atan2(along.y, along.x) - math.pi / 2, 4, "Z") @ Matrix.Rotation(math.radians(lift - 90), 4, "X")
    o.data.transform(turn)
    o.data.update()
    side = Vector((-along.y, along.x)).normalized()
    if side.dot(Vector((-1, 1))) < 0:
        side = -side
    big = max(r for r, _ in profile)
    if pick:
        for p in o.data.polygons:
            c = p.center.xy
            p.material_index = min(len(colours) - 1, max(0, int(pick(c.dot(along) / along.length_squared, c.dot(side) / big))))
    o.data.transform(Matrix.Translation((a.x, a.y, z)))
    return o


def blade(tip, pommel, guard=0.70, width=1.5, wings=3.6, bow=1.8, grip="8a5a30"):
    """A sword between two frame pixels, guard the share of the way from the tip to its guard, whose ends bow
    back towards the pommel."""
    a, b = Vector(tip), Vector(pommel)
    u = (b - a).normalized()
    s = Vector((-u.y, u.x))
    g = a.lerp(b, guard)
    steel, pale = P("d2d6dc", 0.35, 0.1), P("a8acb4", 0.4, 0.1)
    return [ridge([tuple(a), tuple(a + u * 2.0), tuple(g)], [0.4, width, width], steel, 0.0, 1.3, "blade"),
            ridge(curve(tuple(g - s * wings + u * bow), tuple(g - s * wings * 0.5 + u * 0.3), tuple(g), tuple(g + s * wings * 0.5 + u * 0.3), tuple(g + s * wings + u * bow)),
                  grown([1.2, 1.4, 1.6, 1.4, 1.2], 25), pale, 0.4, 1.3, "guard"),
            ridge([tuple(g), tuple(b)], [1.6, 1.8], P(grip, 0.6), 0.2, 1.3, "grip"),
            B.uvsphere(1.0, at=(b.x, -b.y, 0.8), material=pale, segs=8, rings=6, name="pommel")]


# --- The wooden arrows ---------------------------------------------------------------------------

# From the edge that lies away from the light to the one that faces it, and the face between them.
WOOD_EDGE = ("4e2204", "6c3808", "94581e", "e2a878")
WOOD_FACE = ("87522a", "8e5a30", "986238")


def bevelled(points, cut=0.95, edges=WOOD_EDGE, face=WOOD_FACE, gleam="f4d494", light=(-0.71, -0.71), z=0.0, mid=None, name="wood"):
    """A raised piece (its outline in frame pixels, its middle where mid is or in the middle of them) with its edges cut slanting, each as bright as it faces
    the light, a gleam along the brightest, and its face in low facets: how the original draws its
    wooden arrows and boards."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    mid = Vector(mid) if mid else sum(pts, Vector((0, 0))) / n
    if sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    out = []            # the outward normal of every edge (y down, the outline clockwise as seen)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d = (b - a).normalized()
        out.append(Vector((d.y, -d.x)))
    inner = []
    for i in range(n):
        p, q = out[i - 1], out[i]
        k = cut / (1 + p.dot(q))
        inner.append(pts[i] - (p + q) * k)
    turned = [q.dot(Vector(light)) for q in out]
    verts = [(p.x, -p.y, z) for p in pts] + [(p.x, -p.y, z + 0.38) for p in inner] + [(mid.x, -mid.y, z + 0.46)]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    step = lambda t, m: min(m - 1, max(0, int(round((t + 1) / 2 * (m - 1)))))
    mats = [P(c, 0.6) for c in edges + face]
    made = [mesh(verts, faces, mats, lambda i, c: step(turned[i % n], len(edges)) if i < n else len(edges) + step(turned[i % n], len(face)), name)]
    if gleam:
        i = max(range(n), key=lambda k: turned[k])
        a, b, c, d = pts[i], pts[(i + 1) % n], inner[(i + 1) % n], inner[i]
        at = lambda u, v: a.lerp(b, u).lerp(d.lerp(c, u), v)
        made.append(flat([tuple(q) for q in (at(0.2, 0.3), at(0.72, 0.3), at(0.68, 0.72), at(0.26, 0.72))], 0.08, P(gleam, 0.4), z + 0.3, name="gleam"))
    return made


ARROWS = {"left": [(7.0, 12.0), (15.0, 4.2), (15.0, 19.8)], "right": [(17.0, 12.0), (9.0, 19.8), (9.0, 4.2)],
          "up": [(12.0, 14.0), (19.6, 22.0), (4.4, 22.0)], "down": [(12.0, 10.0), (4.4, 2.0), (19.6, 2.0)]}


def wood_arrow(point="up"):
    return bevelled(ARROWS[point])


def wood_skip():
    """GCOMMS 15 and CONTROLS 0, to the first: a thin upright bar, and clear of it the arrow."""
    return bevelled([(5.9, 4.0), (8.1, 4.0), (8.1, 19.8), (5.9, 19.8)], 0.75) + bevelled([(10.0, 11.9), (17.6, 4.4), (17.6, 19.4)])


def wood_step():
    """CONTROLS 1, one back: a small block at the foot, and clear of it the arrow."""
    return bevelled([(9.9, 16.1), (12.1, 16.1), (12.1, 20.1), (9.9, 20.1)], 0.75) + bevelled([(13.9, 12.9), (21.8, 5.2), (21.8, 20.4)])


def wood_double(point="up"):
    """CONTROLS 3 and 4: two arrows, one over the other."""
    up = [(15.9, 5.2), (22.9, 12.9), (8.9, 12.9)] if point == "up" else [(15.9, 12.8), (8.9, 5.1), (22.9, 5.1)]
    return bevelled(up, 0.9) + bevelled([(x, y + 9.1) for x, y in up], 0.9)


def wood_board():
    """GCOMMS 21: one thick upright board."""
    return bevelled([(8.0, 5.0), (16.8, 5.0), (16.8, 19.0), (8.0, 19.0)], 1.5)


# The magnifiers share one frame, so that their gleams are laid where the glass is.
def clear_magnifier(part="glass", again=False):
    """CONTROLS 2 and 8, search and search again: a steel ring one sees through, a wooden handle, and by the second a
    small arrow to the right. The two gleams on the glass (part "gleams") are laid on without a line."""
    cx, cy = (13.2, 10.5) if again else (14.2, 10.5)
    if part == "gleams":
        white = P("fafafa", 0.4)
        return [stroke([(cx - 3.9, cy - 0.2), (cx - 3.0, cy - 2.6), (cx - 0.6, cy - 3.9)], [0.7, 1.7, 0.6], white, 0.0, 0.3),
                stroke([(cx + 3.7, cy + 1.0), (cx + 2.8, cy + 2.8), (cx + 1.0, cy + 3.8)], [0.4, 0.9, 0.4], P("c8ccd2", 0.4), 0.0, 0.3)]
    n = 20
    ring, shades = [], [P(c, 0.35, 0.2) for c in ("8a8e94", "b4b8be", "e8eaee")]
    for r, h in ((7.5, 0.0), (6.6, 0.8), (5.6, 0.0)):
        ring += [(cx + r * math.cos(2 * math.pi * i / n), -cy - r * math.sin(2 * math.pi * i / n), h) for i in range(n)]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0, 1) for i in range(n)]
    def pick(i, c):
        # The outer slope is light towards the upper left, the inner one towards the lower right.
        t = (-(c.x - cx) + (c.y + cy)) / 9.6 * (1 if i < n else -1)
        return 2 if t > 0.45 else 1 if t > -0.45 else 0
    a, b = (cx + 5.0, cy + 5.0), (cx + 12.0, cy + 11.6)
    out = [mesh(ring, faces, shades, pick, "ring"), bar(a, (cx + 6.6, cy + 6.5), 2.0, P("b4b8be", 0.35, 0.2), 0.0, 1.0, "socket"),
           bar((cx + 6.4, cy + 6.3), b, 2.4, P("a86c3c", 0.6), 0.1, 1.2, "handle"),
           bar((cx + 7.4, cy + 6.5), (cx + 11.6, cy + 10.5), 0.6, P("eec08c", 0.5), 0.9, 0.5, "shine")]
    if again:
        out += bevelled([(24.0, 3.0), (28.2, 7.3), (24.0, 11.0)], 1.1)
    return out


# --- Signs that lie flat -------------------------------------------------------------------------

def stout_anchor():
    """PCOMMS 10, BMENUX 1, GCOMMS 11 and the menu's bullet: the anchor as the original's, its shank upright under the
    ring, the broad palm of the near fluke at the left and the far arm swinging up at the right."""
    steel, pale, dark = P("7f93a4", 0.4, 0.2), P("b9c6d2", 0.35, 0.2), P("55677a", 0.45, 0.2)
    ring = B.torus(1.75, 0.62, at=(10.9, -5.2, 0.7), material=pale, segs=14, rsegs=5, name="ring")
    return [stroke([(10.6, 19.4), (14.2, 18.9), (18.0, 16.0), (20.6, 11.4)], [2.2, 2.3, 2.0, 1.4], steel, 0.0, 1.3, "arm"),
            faceted([(20.9, 8.6), (22.3, 11.0), (21.7, 13.4), (19.2, 14.6), (19.4, 11.2)], (20.7, 11.6), [pale, dark, steel, steel, pale], 0.6, 0.8, name="far palm"),
            faceted([(3.2, 8.6), (5.0, 9.0), (6.8, 12.0), (9.6, 13.0), (10.4, 17.6), (9.8, 20.8), (7.0, 18.6), (5.2, 15.4), (3.4, 11.6)], (7.2, 15.0),
                    [pale, steel, steel, dark, dark, dark, steel, pale, pale], 0.4, 1.0, name="palm"),
            bar((10.9, 7.0), (10.9, 20.4), 2.3, steel, 1.0, 1.5, "shank"), bar((10.5, 7.4), (10.5, 17.6), 0.6, P("dfe7ee", 0.35), 2.0, 0.4, "shine"), ring]


def quartered_shield():
    """BMENUX 2 and GCURSORS 4: a broad steel shield, two red and two yellow fields let into it."""
    rim, pale = P("a6a8ac", 0.4, 0.2), P("dcdee2", 0.35, 0.2)
    red, deep, yellow, gold = P("e83a30", 0.45), P("b81414", 0.5), P("fff03a", 0.45), P("dcb410", 0.5)
    outline = [(8.4, 4.0), (17.6, 4.0), (19.0, 5.4), (19.0, 14.0), (17.8, 16.8), (15.6, 19.2), (13.0, 21.0), (10.4, 19.2), (8.2, 16.8), (7.0, 14.0), (7.0, 5.4)]
    out = [flat(outline, 0.8, rim, bevel=0.25, name="shield"),
           flat([(8.6, 4.4), (17.2, 4.4), (16.6, 5.0), (9.0, 5.0)], 0.1, pale, 0.8, name="shine"), flat([(7.4, 5.8), (7.9, 6.2), (7.9, 13.6), (7.4, 13.8)], 0.1, pale, 0.8, name="shine"),
           flat([(12.4, 5.6), (12.9, 5.6), (12.9, 19.6), (12.4, 19.2)], 0.1, pale, 0.8, name="shine")]
    for quarter, centre, a, b in (([(8.2, 5.6), (12.0, 5.6), (12.0, 11.3), (8.2, 11.3)], (10.6, 9.4), red, deep), ([(14.0, 5.6), (17.8, 5.6), (17.8, 11.3), (14.0, 11.3)], (16.4, 9.4), yellow, gold),
                                  ([(8.2, 12.9), (12.0, 12.9), (12.0, 19.0), (9.5, 16.9), (8.2, 14.5)], (10.8, 15.6), yellow, gold),
                                  ([(14.0, 12.9), (17.8, 12.9), (17.8, 14.5), (16.5, 16.9), (14.0, 19.0)], (15.8, 15.2), red, deep)):
        out.append(faceted(quarter, centre, [a, b, b, a] if len(quarter) == 4 else [a, b, b, a, a], 0.9, 0.35, name="field"))
    return out


def torch(part="flame"):
    """HCOMMS 1 (the fuse at the fort) and TCOMMS 1 (the demolished factory): a leaning stick, and on its end a tall flame that
    burns straight up. Two layers."""
    if part == "stick":
        return [bar((1.9, 19.4), (10.0, 11.2), 2.0, P("9c5c34", 0.65), 0.0, 1.0, "stick"),
                bar((7.4, 13.8), (10.2, 10.9), 2.5, P("6a2030", 0.75), 0.2, 1.1, "rag")]
    tongue = lambda pts, col, z: flat(curve(*pts, n=4), 0.5, P(col, 0.6), z, 0.12, "flame")
    return [tongue([(9.6, 12.0), (8.7, 9.6), (7.8, 7.0), (8.0, 4.8), (9.0, 3.4), (9.6, 4.4), (10.4, 2.2), (12.2, -0.4), (12.9, 1.8), (12.8, 3.6), (13.8, 3.2),
                    (14.9, 5.4), (14.6, 7.8), (13.4, 9.6), (11.6, 11.6)], "ff9a08", 0.0),
            tongue([(9.9, 11.2), (9.2, 9.0), (8.8, 7.0), (9.2, 5.6), (10.2, 6.0), (10.7, 3.8), (11.7, 1.8), (12.0, 4.4), (12.4, 5.6), (13.4, 5.4), (13.4, 7.4),
                    (12.2, 9.2), (11.0, 11.0)], "ffe014", 0.5),
            tongue([(10.2, 10.2), (9.9, 8.6), (10.5, 7.6), (11.0, 5.8), (11.6, 7.6), (11.8, 8.8), (11.0, 10.2)], "fffbd0", 1.0)]


def corner_marks():
    """BMENUX 0, select: the four thin corners of a square."""
    m, out = P("d80a0a", 0.45), []
    for sx in (0, 1):
        for sy in (0, 1):
            pts = [(3.0, 3.0), (7.4, 3.0), (7.4, 4.3), (4.3, 4.3), (4.3, 7.4), (3.0, 7.4)]
            out.append(flat([(22.8 - x if sx else x, 22.8 - y if sy else y) for x, y in pts], 0.8, m, bevel=0.15, name="corner"))
    return out


def line_graph(part="axes"):
    """PCOMMS 3: four thin lines over two thin axes, along the original's own points, each a layer."""
    if part == "axes":
        dark = P("1c1a14", 0.7)
        out = [flat([(1.0, 2.0), (2.0, 2.0), (2.0, 23.0), (1.0, 23.0)], 0.8, dark, name="axis"), flat([(1.0, 20.9), (22.4, 20.9), (22.4, 22.0), (1.0, 22.0)], 0.8, dark, name="axis")]
        return out + [flat([(x, 21.6), (x + 1.0, 21.6), (x + 1.0, 23.0), (x, 23.0)], 0.8, dark, name="tick") for x in (4.2, 7.2, 10.2, 13.2, 16.2, 19.2)]
    points, col = {"green": ([(2.3, 10.6), (7.5, 5.4), (13.4, 11.4), (19.4, 17.5), (22.2, 17.5)], "44c024"), "blue": ([(2.3, 14.7), (4.5, 12.5), (11.2, 19.4), (14.9, 19.4), (19.6, 14.5), (22.2, 14.5)], "7a68ff"),
                   "yellow": ([(2.3, 5.3), (9.6, 12.6), (10.9, 12.6), (14.5, 9.2), (18.5, 13.4), (20.4, 11.5), (22.2, 11.5)], "f4ee10"),
                   "red": ([(2.3, 17.7), (8.5, 11.4), (11.5, 14.5), (17.5, 8.4), (19.5, 10.5), (21.2, 8.8)], "e8480c")}[part]
    return [ridge(points, [1.1] * len(points), P(col, 0.5), 0.0, 0.5, part)]


PIE = {"blue": (70, 180, "5c78dc", "3c50a4"), "green": (-64, 70, "3cd430", "1c9410"), "yellow": (180, 242, "fcf410", "a89410"), "red": (242, 296, "ee1010", "a81408")}


def pie_front(part="rest"):
    """PCOMMS 4: a thick pie from the front and a little above, its red slice drawn out towards us. With part "left" or "right",
    one of the two bare swords that cross over it."""
    if part in ("left", "right"):
        out = blade((7.2, -0.4), (17.6, 12.0), 0.70, 1.35, 2.0, 0.5, "b88a48") if part == "left" else blade((16.4, -0.4), (6.0, 12.0), 0.70, 1.35, 2.0, 0.5, "b88a48")
        return upright(out, 21.6, -1.0 - (part == "right"), -11.8)
    out = []
    for name, (a0, a1, top, side) in PIE.items():
        if (name == "red") != (part == "red"):
            continue
        o = B.lathe([(0, 0), (11.0, 0), (11.0, 6.4), (0, 6.4)], P(side, 0.5), segs=max(3, round((a1 - a0) / 12)), start=a0, sweep=a1 - a0, name="pie")
        o.data.materials.append(P(top, 0.45))
        for p in o.data.polygons:
            p.material_index = int(p.normal.z > 0.5)
        if name == "red":
            mid = math.radians((a0 + a1) / 2)
            B.place(o, at=(1.7 * math.cos(mid), 1.7 * math.sin(mid), 0))
        out.append(o)
    return out


def lookout():
    """PCOMMS 9: the telescope across the whole frame, wide at the upper left and drawn out thin to the lower right, a small
    red arrow forward and one back in the two free corners."""
    steel = ("8e9298", "b4b8be", "e4e6ea", "6c7076")
    pick = lambda t, up: 3 if up < -0.5 else 0 if up < -0.05 else 2 if up < 0.45 else 1
    out = [lying([(0, 0.0), (2.6, 0.0), (3.35, 0.0), (3.35, 0.07), (2.95, 0.08), (2.75, 0.36), (3.0, 0.37), (3.0, 0.41), (2.1, 0.42), (2.0, 0.68), (2.25, 0.69), (2.25, 0.73), (1.45, 0.74), (1.35, 0.93), (1.8, 0.94),
                  (1.8, 1.0), (0, 1.0)], (3.2, 3.4), (20.6, 20.8), steel, pick, segs=12, rough=0.35, name="telescope")]
    red = P("f03030", 0.4)
    arrow = [(15.8, 3.1), (18.0, 3.1), (18.0, 1.4), (22.2, 4.5), (18.0, 7.6), (18.0, 5.9), (15.8, 5.9)]
    return out + [flat(arrow, 1.3, red, bevel=0.3, name="arrow"), flat([(23.2 - x, 21.6 - y) for x, y in arrow], 1.3, red, bevel=0.3, name="arrow")]


def thin_check(col="38b42c"):
    """GCOMMS 6: two brush strokes, the long one bowed and running out to a point."""
    m = P(col, 0.4)
    return [stroke([(1.4, 9.4), (4.0, 13.2), (6.4, 20.0)], [2.2, 2.7, 2.5], m, 0.0, 1.3),
            stroke([(6.5, 21.0), (9.4, 13.8), (13.6, 7.0), (19.2, 1.2)], [2.7, 2.9, 2.6, 1.7], m, 0.1, 1.4)]


def thin_cross(col="f03030"):
    """GCOMMS 7 and PCOMMS 17: two thin strokes, a little bowed, that cross above the middle."""
    m = P(col, 0.4)
    return [stroke([(1.6, 2.6), (10.0, 9.0), (17.6, 20.6)], [2.4, 2.5, 1.7], m, 0.0, 1.3),
            stroke([(20.6, 3.4), (10.6, 10.0), (1.4, 19.6)], [2.4, 2.5, 1.9], m, 0.2, 1.4)]


def plus_sign(at=(4.0, 4.0), length=8.0, width=2.2, col="e01414"):
    x, y = at
    l, w = length / 2, width / 2
    pts = [(x - w, y - l), (x + w, y - l), (x + w, y - w), (x + l, y - w), (x + l, y + w), (x + w, y + w), (x + w, y + l),
           (x - w, y + l), (x - w, y + w), (x - l, y + w), (x - l, y - w), (x - w, y - w)]
    return [flat(pts, 1.0, P(col, 0.4), bevel=0.3, name="plus")]


def sextant_front():
    """PCOMMS 11: the frame an A, its apex a block with the pivot, the arc along the foot, the index arm
    straight down the middle and past the arc, the telescope out to the upper right."""
    light, mid, dark = P("f0f1f2", 0.35, 0.1), P("c2c4c6", 0.4, 0.1), P("85878a", 0.45, 0.1)
    out = [stroke([(2.4, 17.2), (6.6, 19.4), (11.6, 20.2), (16.6, 19.4), (20.8, 17.2)], [2.5, 2.3, 2.2, 2.3, 2.5], mid, 0.0, 1.2, "arc"),
           bar((10.4, 4.4), (3.0, 17.0), 1.9, light, 0.6, 1.3, "leg"),
           bar((12.6, 4.4), (20.2, 17.0), 1.9, light, 0.6, 1.3, "leg")]
    for x in (2.7, 20.5):
        out.append(flat([(x - 0.9, 15.4), (x + 0.9, 15.4), (x + 1.6, 16.4), (x + 1.6, 17.8), (x + 0.8, 18.6), (x - 0.8, 18.6), (x - 1.6, 17.8), (x - 1.6, 16.4)],
                        1.7, light, 0.4, 0.3, "foot"))
    out.append(bar((11.5, 3.0), (11.5, 22.4), 2.0, light, 1.6, 1.4, "arm"))
    out.append(flat([(9.6, 1.0), (13.4, 1.0), (13.4, 5.0), (12.6, 5.8), (10.4, 5.8), (9.6, 5.0)], 1.8, mid, 1.8, 0.35, "block"))
    out.append(B.cyl(0.95, 0.8, at=(11.5, -3.0, 4.0), material=light, segs=12, name="pivot"))
    out.append(bar((14.2, 9.4), (15.4, 7.8), 2.3, dark, 1.4, 1.8, "eyepiece"))
    out.append(bar((15.2, 8.1), (19.4, 2.6), 2.6, light, 1.4, 2.2, "telescope"))
    out.append(bar((18.9, 3.2), (19.8, 2.1), 3.0, mid, 1.5, 2.4, "rim"))
    return out


def sextant_and_sword(part="sextant"):
    """BMENUX 12: the sextant, small, and upright beside it a sword as high as the picture, its point up. Two layers."""
    if part == "sword":
        return long_sword((18.0, 0.9), (18.0, 22.2), guard=0.70, width=2.1, wings=4.4)
    out = sextant_front()
    for o in out:
        B.place(o, scale=0.62)
    return out


def long_sword(tip=(20.8, 1.2), end=(1.2, 20.8), guard=0.70, width=1.9, wings=4.6):
    """PCOMMS 8, BMENUX 5 and GCURSORS 2: a long bright blade as wide at its point as at its hilt, a straight guard of steel
    across it, a grip of golden brown without a pommel. Between two frame pixels, guard the share of the way."""
    a, b = Vector(tip), Vector(end)
    u = (b - a).normalized()
    s = Vector((-u.y, u.x))
    g = a.lerp(b, guard)
    at = lambda k, side=0.0: tuple(g + u * k + s * side)
    return [ridge([tuple(a), tuple(a + u * 1.3), at(0)], [0.5, width, width], P("eceef2", 0.3, 0.05), 0.0, 1.2, "blade"),
            ridge([at(0.4, -wings), at(0.2, -wings * 0.6), at(0), at(0.2, wings * 0.6), at(0.4, wings)], [2.0, 1.7, 2.1, 1.7, 2.0], P("c4c8ce", 0.35, 0.1), 0.6, 1.4, "guard"),
            ridge([at(0.8), tuple(b)], [1.9, 2.2], P("a87c3c", 0.5), 0.1, 1.4, "grip")]


def bar_front(part="black"):
    """PCOMMS 2: six bars from the axis to the right, as long as the original's, over the axes of line_graph."""
    if part == "axes":
        return line_graph("axes")
    row, end, cols = {"black": (0, 9.0, ("0c0c0e", "2a2a2e", "56565a")), "white": (1, 14.0, ("b4b4b8", "ececee", "ffffff")), "blue": (2, 12.0, ("1c04a4", "4430d4", "7c68fc")), "yellow": (3, 14.0, ("f49a08", "fcc824", "fff61c")),
                      "red": (4, 18.0, ("ac0808", "dc2424", "fc5c58")), "green": (5, 16.0, ("0c8408", "18ac10", "48d840"))}[part]
    y = 3.0 + 3.0 * row
    return bevelled([(2.1, y + 0.05), (end, y + 0.05), (end, y + 2.95), (2.1, y + 2.95)], 0.8, (cols[0], cols[0], cols[2], cols[2]), (cols[1],) * 3, None, name="bar")


def brass_hourglass():
    """PCOMMS 7 and GCURSORS 1: an hourglass turned all in brass, a broad plate at its head and its foot, between them two
    slender glasses with a white gleam down the middle."""
    brass, glass = ("744418", "9c642c", "dcac58", "4a2a10"), ("b0794a", "d8b074", "fffaf0", "7a5836")
    half = [(5.7, 0.0), (6.0, 0.4), (5.8, 1.1), (4.2, 1.5), (3.2, 2.0), (3.0, 3.0), (2.9, 4.0), (3.0, 5.4), (2.9, 7.2), (2.1, 8.8), (0.8, 9.8)]
    prof = [(0, 0.0)] + half + [(0.8, 10.6)] + [(r, 20.4 - z) for r, z in reversed(half[:-1])] + [(0, 20.4)]
    o = B.lathe(prof, P(brass[0], 0.4, 0.1), segs=18, name="hourglass")
    for c in brass[1:]:
        o.data.materials.append(P(c, 0.4, 0.1))
    for c in glass:
        o.data.materials.append(P(c, 0.25))
    for p in o.data.polygons:
        c = p.center
        a = math.degrees(math.atan2(c.x + 0.4, -c.y))
        shade = 2 if abs(a) < 16 else 1 if -52 < a < 36 else 0 if a < 70 else 3
        clear = 3.9 < c.z < 16.5
        p.material_index = shade if not clear else 4 + {2: 2, 1: 1, 0: 0, 3: 3}[shade]
    return [o]


def furled_flag(part="cloth"):
    """BMENUX 9, flee: a white flag hanging in folds from the upper half of a leaning pole. Two layers."""
    if part == "pole":
        return [bar((3.4, 20.6), (13.0, 2.2), 1.9, P("a86a34", 0.6), 0.0, 1.3, "pole")]
    top, foot = curve((13.6, 3.2), (15.8, 6.2), (18.8, 8.2), (20.6, 11.0), (22.4, 14.2), n=3), curve((9.4, 12.2), (11.4, 14.2), (13.6, 15.4), (15.0, 18.0), (16.6, 20.8), n=3)
    n, m = len(top), 5
    verts, faces = [], []
    for k in range(m + 1):
        v = k / m
        for i in range(n):
            u = i / (n - 1)
            a, b = Vector(top[i]), Vector(foot[i])
            q = a.lerp(b, v)
            verts.append((q.x, -q.y, 0.6 + 1.0 * math.sin(u * 13.0 + v * 1.6) * (0.25 + u)))
    for k in range(m):
        for i in range(n - 1):
            c = k * n + i
            faces += [(c, c + 1, c + n + 1), (c, c + n + 1, c + n)]
    white = [P(c, 0.85) for c in ("ffffff", "f2f2f2", "d6d6d8", "c4c4c8")]
    def pick(i, c):
        u = (i // 2 % (n - 1) + 0.5) / (n - 1)
        dark = u * 2.2 + 0.9 * math.sin(u * 13.0 + (i // 2 // (n - 1)) * 0.32 + 1.6)
        return min(3, max(0, int(dark + 0.35 * (i % 2))))
    return [mesh(verts, faces, white, pick, "flag")]


def treaty_sheet():
    """PCOMMS 1: a sheet of old parchment, rolled in at its left edge, its lower right corner turned
    over, VP written on it in dark brown."""
    paper = B.mat("treaty_paper", "9c9184", 0.85, col2="86745f", tex="noise", scale=0.55)
    roll, back, ink = P("d8d2c8", 0.7), P("d0ccc6", 0.6), P("3a2418", 0.8)
    out = [flat([(2.4, 4.6), (21.4, 4.6), (21.4, 11.4), (16.0, 17.6), (2.4, 17.6)], 0.5, paper, name="sheet"),
           flat([(1.0, 4.4), (3.4, 4.4), (3.4, 17.8), (1.0, 17.8)], 0.3, P("6a5638", 0.8), name="roll_shade"),
           B.cyl(1.05, 13.8, at=(2.0, -11.1, 0.9), material=roll, segs=10, rot=(90, 0, 0), name="roll")]
    # The turned corner: the cut runs from the right edge to the foot, its flap lies back over the sheet.
    out.append(mesh([(21.4, -11.2, 0.5), (15.8, -17.6, 0.5), (15.9, -13.4, 1.0), (17.4, -11.7, 1.0), (18.7, -14.4, 2.2)],
                    [(0, 4, 3), (4, 1, 2), (4, 2, 3), (0, 1, 4)], [back, P("a8a29a", 0.7)], lambda i, c: 1 if i == 3 else 0, "flap"))
    w = 1.55
    for k, (a, b) in enumerate((((4.9, 6.9), (7.5, 14.9)), ((10.2, 6.9), (7.7, 14.9)), ((12.5, 6.6), (12.5, 15.4)))):
        out.append(_pen(a, b, w, ink, 0.5 + 0.03 * k))
    bowl = [(12.4, 7.2), (14.6, 7.1), (16.1, 8.0), (16.1, 9.8), (14.6, 10.9), (12.4, 11.0)]
    for k, (a, b) in enumerate(zip(bowl, bowl[1:])):
        out.append(_pen(a, b, 1.45, ink, 0.6 + 0.03 * k))
    return out


def _pen(a, b, width, ink, z=0.5):
    """A stroke of the pen: a flat bar with cut corners, a hair above the paper."""
    a, b = Vector(a), Vector(b)
    u = (b - a).normalized()
    s = Vector((-u.y, u.x)) * width / 2
    a, b = a - u * width * 0.2, b + u * width * 0.2
    return flat([tuple(a + s), tuple(b + s), tuple(b - s), tuple(a - s)], 0.22, ink, z, name="pen")


def options_scroll():
    """PCOMMS 5: a scroll hung between two gold rods, a red cross and two green ticks down its left
    side, each with a line of writing."""
    paper = B.mat("options_paper", "a88c56", 0.85, col2="957a48", tex="noise", scale=0.5)
    gold, shade, ink = P("ffd668", 0.35, 0.1), P("6e5a30", 0.85), P("4c3c34", 0.85)
    out = [flat([(2.0, 1.6), (18.6, 1.6), (18.6, 20.4), (2.0, 20.4)], 0.5, paper, name="sheet")]
    for y, dy in ((2.0, 1.5), (20.0, -1.5)):
        out.append(flat([(2.0, y), (18.6, y), (18.6, y + dy), (2.0, y + dy)], 0.12, shade, 0.5, name="fold"))
        out.append(B.cyl(1.05, 17.6, at=(10.3, -y, 1.0), material=gold, segs=10, rot=(0, 90, 0), name="rod"))
        for x in (1.4, 19.2):
            out.append(B.cyl(1.3, 0.9, at=(x, -y, 1.0), material=P("d89c30", 0.35, 0.1), segs=10, rot=(0, 90, 0), name="knob"))
    rows = (6.6, 11.0, 15.4)
    out.append(flat([(3.7, 5.0), (7.1, 5.0), (7.1, 8.4), (3.7, 8.4)], 0.5, P("d62020", 0.5), 0.5, 0.1, "box"))
    for k, (a, b) in enumerate((((4.5, 5.8), (6.3, 7.6)), ((6.3, 5.8), (4.5, 7.6)))):
        out.append(_pen(a, b, 0.75, P("ffb020", 0.5), 1.0 + 0.05 * k))
    for y in rows[1:]:
        out.append(stroke([(3.7, y + 0.2), (4.5, y + 0.9), (5.1, y + 1.7)], [1.2, 1.3, 1.3], P("2cc828", 0.45), 0.5, 0.8))
        out.append(stroke([(4.9, y + 1.8), (5.9, y - 0.1), (7.4, y - 1.8)], [1.2, 1.3, 0.8], P("2cc828", 0.45), 0.55, 0.8))
    words = (((8.8, 12.0), (12.9, 16.8)), ((8.8, 11.4), (12.3, 16.9)), ((8.8, 12.6), (13.5, 15.6)))
    for y, row in zip(rows, words):
        for x0, x1 in row:
            n = max(3, round((x1 - x0) / 0.62))
            pts = [(x0 + (x1 - x0) * i / n, -(y + (0.85 if i % 2 else -0.75 + 0.5 * ((i * 7) % 3 == 0))), 0.72) for i in range(n + 1)]
            out.append(B.tube(pts, 0.27, ink, segs=4, name="word"))
    return out


def diskette():
    """PCOMMS 15: the blue diskette upright, the red bar and the ruled label at the top, the metal
    shutter with its window at the foot."""
    body, edge, deep = P("6c7cd0", 0.45), P("9aa6e4", 0.45), P("3a6a9c", 0.5)
    out = [flat([(2.6, 2.0), (20.6, 2.0), (21.4, 2.8), (21.4, 20.2), (20.6, 21.0), (3.6, 21.0), (2.6, 20.0)], 1.2, body, bevel=0.35, name="disk"),
           flat([(3.0, 2.8), (3.9, 2.8), (3.9, 19.6), (3.0, 19.6)], 0.1, edge, 1.2, name="edge"),
           flat([(19.6, 3.2), (20.9, 3.2), (20.9, 19.8), (19.6, 19.8)], 0.1, deep, 1.2, name="shade"),
           flat([(6.0, 2.3), (18.2, 2.3), (18.2, 12.6), (6.0, 12.6)], 0.25, P("cfcfcd", 0.6), 1.2, name="label"),
           flat([(6.0, 2.3), (18.2, 2.3), (18.2, 4.5), (6.0, 4.5)], 0.35, P("e01010", 0.45), 1.2, name="red")]
    for y in (6.3, 8.3, 10.3):
        out.append(flat([(7.2, y), (17.0, y), (17.0, y + 0.75), (7.2, y + 0.75)], 0.08, P("8f8f8d", 0.7), 1.45, name="rule"))
    out.append(flat([(6.0, 14.4), (18.2, 14.4), (18.2, 21.0), (6.0, 21.0)], 0.1, deep, 1.2, name="slot"))
    out.append(flat([(7.0, 15.1), (15.4, 15.1), (15.4, 21.0), (7.0, 21.0)], 0.5, P("dcdee0", 0.35, 0.3), 1.2, 0.1, "shutter"))
    out.append(flat([(8.2, 16.1), (10.4, 16.1), (10.4, 19.8), (8.2, 19.8)], 0.1, P("2f5f90", 0.4), 1.7, name="window"))
    return out


def side_arrows(top=7.0, foot=16.2, x0=0.9, x1=23.1, col="e42424", width=1.4, head=3.9):
    """GCOMMS 0 to 3: a thin arrow down either side, bending in under it to a head. They start at the
    subject's shoulders, so it and not they fills the frame."""
    m = P(col, 0.4)
    out = []
    for flip in (False, True):
        def at(x, y):
            return (x1 - (x - x0), y) if flip else (x, y)
        shaft = [at(x0 + 1.9, top), at(x0 + 0.7, top + 2.8), at(x0 + 0.9, foot - 3.6), at(x0 + 3.0, foot - 1.2)]
        out.append(stroke(shaft, [0.7, width, width, width * 1.05], m, 0.0, 0.9, "shaft"))
        tip = Vector((x0 + 6.2, foot + 1.4))
        u = Vector((0.80, 0.60)).normalized()
        s = Vector((-u.y, u.x))
        base = tip - u * head
        pts = [tip, base + s * head * 0.56, base + u * head * 0.16, base - s * head * 0.56]
        out.append(flat([at(*p) for p in pts], 1.1, m, 0.0, 0.2, "head"))
    return out


def _sail(x0, x1, y0, y1, cloth, z, belly=1.6, slant=0.0, n=5):
    """A square sail seen from ahead of its belly: x0 to x1 at the foot, a little narrower at the yard, its foot cut up
    in a curve, white where it swells to the light and grey at the right edge."""
    verts, faces = [], []
    for j in range(n + 1):
        v = j / n
        inset = (1 - v) * (x1 - x0) * 0.09
        for i in range(n + 1):
            u = i / n
            verts.append((x0 + inset + slant * (1 - v) + (x1 - x0 - 2 * inset) * u, -(y0 + (y1 - y0) * v - 0.7 * v * math.sin(math.pi * u)),
                          z + belly * math.sin(math.pi * (0.12 + 0.88 * u)) * (0.35 + 0.65 * math.sin(math.pi * (0.15 + 0.7 * v)))))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    return mesh(verts, faces, cloth, lambda i, c: 1 if i % n == n - 1 or i // n == n - 1 else 0, "sail")


def ship_side(part="hull"):
    """GCOMMS 4: the ship from the side, her bow to the right, the square sails of two masts and the mizzen's
    three-cornered one toward the player. The hull with the masts and the sails are two layers."""
    if part == "sails":
        cloth = [P("f6f6f4", 0.8), P("bdbdbb", 0.8)]
        out = [_sail(7.9, 12.1, 2.9, 6.2, cloth, 1.0), _sail(7.5, 12.7, 7.2, 11.2, cloth, 1.0), _sail(6.9, 13.2, 12.2, 17.2, cloth, 1.0),
               _sail(14.9, 18.1, 5.9, 10.9, cloth, 1.0), _sail(14.3, 18.9, 12.0, 16.8, cloth, 1.0)]
        out.append(mesh([(5.7, -9.6, 1.0), (2.7, -14.9, 1.0), (5.9, -15.2, 1.0), (4.9, -13.4, 2.0)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], [P("e4e4e2", 0.8), P("bdbdbb", 0.8)],
                        lambda i, c: 1 if i == 2 else 0, "mizzen"))
        return out
    gold, wood, deep, red, mast = P("e2b04c", 0.55), P("a86a2c", 0.65), P("7c4a1e", 0.7), P("742434", 0.6), P("4a3424", 0.7)
    out = [flat([(2.2, 15.6), (3.4, 15.6), (4.6, 16.8), (18.0, 16.8), (19.2, 15.4), (22.6, 15.2), (20.4, 17.8), (18.6, 20.6), (17.4, 21.4), (3.2, 21.4), (2.0, 20.0)],
                1.4, wood, bevel=0.3, name="hull"),
           flat([(2.4, 16.6), (4.6, 17.0), (18.6, 17.0), (20.8, 16.2), (20.2, 17.6), (18.4, 18.2), (2.6, 18.2)], 1.7, gold, bevel=0.15, name="stripe"),
           flat([(2.4, 19.6), (18.9, 19.6), (17.2, 21.2), (3.4, 21.2)], 1.6, deep, bevel=0.1, name="foot"),
           flat([(2.4, 19.4), (9.4, 19.6), (9.0, 21.2), (3.4, 21.2)], 1.75, red, bevel=0.1, name="red")]
    for a, b, w in (((10.0, 1.4), (10.0, 17.0), 0.9), ((16.4, 4.4), (16.4, 17.0), 0.9), ((5.6, 8.8), (5.6, 16.4), 0.8), ((19.6, 16.0), (22.8, 14.4), 0.9)):
        out.append(bar(a, b, w, mast, 0.0, 0.8, "mast"))
    return out


def pointer(tail, tip, width=2.6, head=6.0, head_len=4.6, col="f03434"):
    """A straight arrow from one frame pixel to another."""
    a, b = Vector(tail), Vector(tip)
    u = (b - a).normalized()
    s = Vector((-u.y, u.x))
    n = b - u * head_len
    pts = [a - s * width / 2, n - s * width / 2, n - s * head / 2, b, n + s * head / 2, n + s * width / 2, a + s * width / 2]
    return [flat([tuple(p) for p in pts], 1.4, P(col, 0.4), bevel=0.3, name="pointer")]


def bent_arrow(points, tip, width=1.7, head=5.4, col="f03434"):
    """An arrow along a bent line of frame pixels, dark where it starts and red at its head, as the original's
    turning arrows are."""
    a, b = Vector(points[-1]), Vector(tip)
    u = (b - a).normalized()
    s = Vector((-u.y, u.x))
    return [stroke(points, [width * 0.55] + [width] * (len(points) - 1), P(col, 0.4), 0.0, 0.9, "shaft"),
            flat([tuple(q) for q in (b, a + s * head / 2, a + u * head * 0.12, a - s * head / 2)], 1.3, P(col, 0.4), 0.0, 0.25, "head")]


def little_ship():
    """The ship as TCOMMS draws her when there are two or three, 14 wide and 14 high: the hull, and the sails of
    ship_side on a dark ground, as a line round each would leave nothing of them at this size."""
    gold, wood, deep = P("e2b04c", 0.55), P("a86a2c", 0.65), P("6a3c1c", 0.7)
    dark, cloth = P("1c1610", 0.9), [P("f6f6f4", 0.8), P("bdbdbb", 0.8)]
    out = [flat([(0.6, 9.8), (1.8, 9.8), (2.6, 10.6), (10.8, 10.6), (12.2, 9.4), (14.4, 8.8), (12.2, 11.8), (11.0, 13.8), (1.4, 13.8), (0.5, 12.6)],
                0.8, wood, bevel=0.2, name="hull"),
           flat([(0.9, 10.5), (2.6, 10.9), (11.2, 10.9), (12.6, 9.9), (11.9, 11.6), (0.9, 11.9)], 1.0, gold, bevel=0.1, name="stripe"),
           flat([(0.8, 12.8), (11.4, 12.8), (10.8, 13.7), (1.5, 13.7)], 1.0, deep, bevel=0.1, name="foot")]
    for x0, x1, y0, y1 in ((4.7, 7.3, 0.5, 2.9), (4.2, 7.8, 3.5, 6.1), (3.7, 8.3, 6.7, 10.3), (9.1, 11.3, 2.7, 5.8), (8.9, 11.8, 6.4, 10.0)):
        out.append(flat([(x0 - 0.25, y0 - 0.25), (x1 + 0.25, y0 - 0.25), (x1 + 0.25, y1 + 0.3), (x0 - 0.25, y1 + 0.3)], 0.2, dark, 1.0, name="gap"))
        out.append(_sail(x0, x1, y0, y1, cloth, 1.4, 0.7))
    out.append(flat([(2.7, 5.4), (3.3, 5.4), (3.4, 10.0), (0.6, 10.0)], 0.2, dark, 1.0, name="gap"))
    out.append(flat([(2.6, 6.2), (3.0, 9.6), (1.0, 9.6)], 0.4, cloth[0], 1.2, name="mizzen"))
    return out


def door_leaf(side="left"):
    """One leaf of the controls' arched door (CONTROLS 7), in its frame's pixels: upright planks on a darker board, the
    edge that takes the light at its left. Each leaf is a layer, so the gap between them stays dark."""
    x0, x1 = (10.6, 17.2) if side == "left" else (17.6, 25.4)
    top = lambda x: 10.4 - math.sqrt(max(7.4 ** 2 - (x - 18.0) ** 2, 0)) * 0.9
    arch = lambda a, b, n=8: [(a + (b - a) * i / n, top(a + (b - a) * i / n)) for i in range(n + 1)]
    out = [flat([(x0, 22.6)] + arch(x0, x1) + [(x1, 22.6)], 0.6, P("6a3a18", 0.8), name="board")]
    n = 3
    step = (x1 - x0 - 0.9) / n
    for i in range(n):
        a = x0 + 0.9 + i * step + 0.22
        b = a + step - 0.5
        out.append(flat([(a, 22.2)] + arch(a, b, 4) + [(b, 22.2)], 0.7, P(("a8703f", "844c24", "a0683a")[i], 0.7), 0.6, 0.16, "plank"))
    out.append(flat([(x0 + 0.1, 22.3)] + arch(x0 + 0.1, x0 + 0.85, 2) + [(x0 + 0.85, 22.3)], 1.0, P("e6a888", 0.6), 0.6, 0.1, "edge"))
    return out


def long_hair():
    """The captain's hair (GCOMMS 19), falling on both sides of his face to the shoulders, in facets."""
    out = []
    for side in (-1, 1):
        ring = [(0.24, 1.34), (0.40, 1.30), (0.47, 1.05), (0.60, 0.78), (0.56, 0.66), (0.36, 0.64), (0.24, 0.80)]
        mid = (0.40, 0.94)
        verts = [(side * mid[0], -0.24, mid[1])] + [(side * x, -0.05, z) for x, z in ring] + [(side * x, 0.2, z) for x, z in ring]
        n = len(ring)
        faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
        out.append(mesh(verts, faces, [P("d8b428", 0.7), P("b8941c", 0.7)], lambda i, c: i % 2, "hair"))
    return out


def upright(objs, z=0.0, y=0.0, x=0.0):
    """Flat signs stood up to face the front."""
    for o in objs:
        B.place(o, at=(x, y, z), rot=(90, 0, 0))
    return objs


# --- Things that stand ---------------------------------------------------------------------------

def computer_front(screen_arrow=True):
    """PCOMMS 0 and GCOMMS 3: the screen straight on over its case, 17 wide and 19 high; the menu's has the
    arrow to the left, the other an empty screen."""
    white, shade, dark = P("e6e6e2", 0.5), P("a9a9a6", 0.55), P("6e6e6c", 0.6)
    out = [B.box((16.4, 9.0, 5.6), at=(0, 0, 2.8), material=white, bevel=0.45, name="case"),
           B.box((7.0, 5.0, 2.0), at=(0, 0, 6.4), material=shade, bevel=0.3, name="neck"),
           B.box((14.2, 6.4, 11.6), at=(0, 0, 13.0), material=white, bevel=0.55, name="bezel"),
           B.box((11.6, 0.5, 9.0), at=(0, -3.2, 13.1), material=P("284a9c", 0.4), bevel=0.1, name="frame"),
           B.box((10.8, 0.5, 8.2), at=(0, -3.4, 13.1), material=P("5272d6", 0.3), bevel=0.1, name="screen"),
           B.box((1.1, 0.4, 1.1), at=(-5.4, -4.5, 3.0), material=P("38d838", 0.4), name="green"),
           B.box((1.1, 0.4, 1.1), at=(-3.2, -4.5, 3.0), material=P("e01414", 0.4), name="red"),
           B.box((0.5, 0.3, 4.4), at=(1.9, -4.5, 2.8), material=shade, name="seam")]
    for z in (3.9, 1.9):
        out.append(B.box((4.6, 0.4, 0.8), at=(4.9, -4.5, z), material=dark, name="drive"))
    if screen_arrow:
        arrow = pointer((4.0, 0), (-4.2, 0), 1.9, 5.6, 3.6, "aebcf4")
        for o in arrow:
            B.place(o, scale=(1, 1, 0.3))
        out += upright(arrow, 13.1, -3.6)
    else:
        # The light on the glass.
        shine = [flat([(-4.4, -3.2), (-1.2, -3.2), (-4.4, 0.4)], 0.1, P("7e98ea", 0.3), name="shine")]
        out += upright(shine, 13.1, -3.65)
    return out


STONES = ("98948f", "b0ada8", "74716d", "8a7e6c", "a19e99")


def _tower(x, r=3.1, h=12.6, courses=7, segs=10):
    """A round tower of flat stones, each course half a stone on from the last."""
    verts, faces = [], []
    for k in range(courses):
        for lower in (True, False):
            z = h * (k + (0 if lower else 1)) / courses
            rr = r * (1.06 - 0.06 * z / h)
            for i in range(segs):
                a = 2 * math.pi * (i + 0.5 * (k % 2)) / segs
                verts.append((x + rr * math.cos(a), rr * math.sin(a), z))
        n = k * 2 * segs
        for i in range(segs):
            j = (i + 1) % segs
            faces.append((n + i, n + j, n + segs + j, n + segs + i))
    pick = lambda i, c: (i * 7 + (i // segs) * 3 + int(x > 0) * 2) % len(STONES)
    out = [mesh(verts, faces, [P(c, 0.85) for c in STONES], pick, "tower"),
           B.cyl(r * 0.9, h - 0.2, at=(x, 0, h / 2), material=P("4a4846", 0.9), segs=segs, name="core"),
           B.lathe([(0, h - 0.5), (r + 1.25, h - 0.5), (r + 1.0, h + 0.4), (1.7, h + 3.0), (0, h + 5.4)], P("e9e9e6", 0.6), segs=10,
                   at=(x, 0, 0), name="roof"),
           B.box((0.9, 0.5, 2.0), at=(x, -r * 1.0, h * 0.68), material=P("1c1a1a", 0.9), name="slit")]
    return out


def harbor_gate():
    """The harbor the original's signs show (PCOMMS 12 to 14 and 16, GCOMMS 5): two round stone towers with pale
    pointed roofs, between them a pale roof over a dark opening and a gate of planks, the sea before it. 21 wide
    and 19 high; its middle at x = 0."""
    out = _tower(-5.4) + _tower(5.4)
    dark, wood = P("16100e", 0.9), [P(c, 0.65) for c in ("b98a3e", "8f6226")]
    out.append(B.box((6.4, 2.6, 9.6), at=(0, 0.2, 4.8), material=P("7c7874", 0.85), name="wall"))
    out.append(B.box((5.8, 0.6, 9.2), at=(0, -1.2, 4.6), material=dark, name="opening"))
    out.append(B.box((4.0, 0.3, 0.9), at=(0, -1.6, 8.0), material=P("5a2814", 0.9), name="inside"))
    for i in range(5):
        out.append(B.box((1.06, 0.7, 6.4), at=(-2.2 + 1.1 * i, -1.7, 3.2), material=wood[i % 2], bevel=0.12, name="plank"))
    # The roof between the towers: hipped, its eaves out before them.
    w, r, y0, y1, z0, z1 = 4.7, 2.3, -3.7, 2.0, 9.3, 12.2
    verts = [(-w, y0, z0), (w, y0, z0), (w, y1, z0), (-w, y1, z0), (-r, -0.4, z1), (r, -0.4, z1),
             (-w, y0, z0 - 0.7), (w, y0, z0 - 0.7), (w, y1, z0 - 0.7), (-w, y1, z0 - 0.7)]
    faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (6, 7, 1, 0), (7, 8, 2, 1), (9, 6, 0, 3), (6, 9, 8, 7)]
    out.append(mesh(verts, faces, [P("f0f0ee", 0.6)], lambda i, c: 0, "eaves"))
    return out + _water()


def _water(rx=10.9, ry=10.6, top=0.4, foot=-0.7, segs=18):
    """The sea round the gate's foot: a disc of facets in the original's two blues, a few of them white."""
    verts = [(0, 0, top)]
    for f, z in ((0.55, top + 0.25), (1.0, top), (1.0, foot)):
        for i in range(segs):
            a = 2 * math.pi * (i + (0.5 if f < 1 else 0)) / segs
            g = f * (1 + 0.04 * math.sin(i * 2.6))
            verts.append((rx * g * math.cos(a), ry * g * math.sin(a), z + 0.18 * math.sin(i * 4.1) * (f < 1)))
    a, b, c = 1, 1 + segs, 1 + 2 * segs
    faces = [(0, a + i, a + (i + 1) % segs) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        faces += [(a + i, b + i, b + j), (a + i, b + j, a + j), (b + i, c + i, c + j, b + j)]
    mats = [P(h, 0.3) for h in ("8c9ce4", "6a80d4", "4a7ab0", "e8eefc")]

    def pick(i, c):
        if c.z < 0:
            return 1 + i % 2
        if i >= segs and c.y < -3.5 and (i * 11) % 7 == 0:
            return 3
        return 2 if abs(c.x) > rx * 0.72 else (i * 5 + i // 3) % 2
    return [mesh(verts, faces, mats, pick, "sea")]


def gate_info():
    """The red i before the gate's right tower, 15 high."""
    out = B.info()
    for o in out:
        B.place(o, scale=(7.6, 6.9, 3.0))
        o.data.materials.clear()
        o.data.materials.append(P("ee2a2a", 0.4))
    return upright(out, 5.4, -9.0, 8.3)


def gate_chain():
    """A heavy chain across the gate: open links and links seen on edge by turns."""
    steel, dark = P("c6c8ca", 0.35, 0.25), P("a6a8aa", 0.4, 0.25)
    out = []
    for x in (-7.2, 0, 7.2):
        out.append(B.torus(2.15, 0.88, at=(x, 0, 0), material=steel, segs=16, rsegs=6, sx=1.32, name="link"))
    for x in (-10.8, -3.6, 3.6, 10.8):
        out.append(B.box((4.4, 1.9, 1.6), at=(x, 0, 0.7), material=dark, bevel=0.5, name="edge_link"))
    return upright(out, 7.6, -9.0)


def gate_coins():
    """Three stacks of gold before the gate's right tower, as high as the original's."""
    light, deep = P("ffc81c", 0.4), P("e88c08", 0.45)
    out = []
    for x, y, n in ((6.6, -8.0, 11), (10.2, -9.6, 8), (3.6, -11.0, 5)):
        for k in range(n):
            j = 0.16 * math.sin(k * 2.3 + x * 5)
            out.append(B.cyl(2.45, 1.02, at=(x + j, y, -1.0 + 0.5 + k * 1.04), material=light if k % 2 else deep, segs=14, name="coin"))
        out.append(B.cyl(1.7, 0.12, at=(x + 0.1, y, -1.0 + n * 1.04 + 0.05), material=P("ffe050", 0.35), segs=14, name="face"))
    return out


def gate_arrow(tail, tip, col="f03434", **size):
    """An arrow before the gate, by the pixels of its picture: x from the gate's middle, y up from the sea."""
    return upright(pointer((tail[0], -tail[1]), (tip[0], -tip[1]), col=col, **size), 0.0, -9.0)


def share_arrows(top=7.0, foot=16.2, x0=0.9, x1=23.1):
    """side_arrows before a subject that stands on z = 0 about x = 0, 22 wide and 21 high."""
    return upright(side_arrows(top, foot, x0, x1), 21.6, -14.0, -12.0)


def shot_pile(layers=4):
    """GCOMMS 2: a steep heap of iron shot, a face of it to the front, 21 across."""
    iron = P("5a5c62", 0.3, 0.35)
    r = 21.0 / (2 * layers)
    out = []
    for k in range(layers):
        m = layers - k
        cells = [(j + i / 2, i * math.sqrt(3) / 2) for i in range(m) for j in range(m - i)]
        cx, cy = sum(c[0] for c in cells) / len(cells), sum(c[1] for c in cells) / len(cells)
        for x, y in cells:
            out.append(B.uvsphere(r, at=((x - cx) * 2 * r, (y - cy) * 2 * r, r + k * r * math.sqrt(8 / 3)), material=iron, segs=14, rings=9,
                                  name="shot"))
    return out
