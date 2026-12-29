"""The battle's low-poly ship sheets of 2026-12-11. The game's are ships_view.py's since 2026-12-29; this is kept
because the ship page's films (tools/comfyui/films_ny/ships.py) take its sails and wood (brace, recolour, HULL_WOOD).

BSHIPSA0..B4, assets/battle/ships_N.png: the harbor's five Tripo hulls
(assets/models/ships/tripo/) seen from the original's slant at its 24 headings, their sails in the
album's colour, a ring of foam at the waterline and a soft shadow on the water.

A sheet is 24 frames of 79 x 79 across (heading 0 to 23, heading 3 bow up, clockwise 15 degrees a
step) and five rows (Balance.YARD_HULLS: brig, corvette, frigate, fluyt, galleon); the album is the
nation (England red, France blue, Spain yellow, Portugal green, the pirates black; albums 5 to 9 are
0 to 4 again). Each hull's size and where its middle stands in the frame come from fit.json (measured
against the original's frames).

    Blender -b -P render_ships.py -- OUT_DIR [colours=red,blue,yellow,green,black] [scale=2]
        [samples=48] [elev=DEG] [noshadow] [hulls=brig,...] [bare]

writes OUT_DIR/ships_<colour>.png. noshadow leaves the water out (for fitting); bare takes the sails
off (the sinking film's ship).
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]
# Sail colours, sRGB: the original's five, brighter than its shaded pixels (their means are 120 46 40,
# 46 63 110, 104 83 38, 44 95 35 and 35 31 27).
COLOURS = {
    "red": (176, 52, 40),
    "blue": (52, 82, 168),
    "yellow": (214, 168, 62),
    "green": (58, 138, 52),
    "black": (46, 42, 40),
}
FRAME = (79, 79)
# The Tripo hulls' colours were baked for the harbor's flat shader; under this sun they read pale and
# pinkish beside the original's dark, warm wood (sRGB about 140 90 50 in the light, 80 60 24 in the
# shade), so every face that is not sail is turned towards that wood: its hue WOOD_PULL of the way to
# WOOD_HUE, its saturation and value scaled.
SAT, VAL = 1.0, 1.0
WOOD_HUE, WOOD_PULL, WOOD_SAT, WOOD_VAL = 0.075, 0.75, 1.7, 0.72
# Each hull's wood against the original's row (mean sRGB of its lit wood, 2026-12-11): the brig 104 73
# 51, the corvette pale 109 90 61, the frigate 101 73 51, the fluyt dark 88 65 44, the galleon 91 69
# 47. (value, saturation) factors on top of WOOD_VAL and WOOD_SAT, and the corvette's hue more yellow.
HULL_WOOD = {"brig": (1.0, 1.3, WOOD_HUE), "corvette": (1.12, 1.25, 0.095), "frigate": (1.04, 1.4, WOOD_HUE),
             "fluyt": (0.8, 1.0, WOOD_HUE), "galleon": (0.86, 1.25, WOOD_HUE)}
# The square sails turned about their masts (degrees), so their colour shows from the side.
BRACE = 28


def opts_from(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a), {a for a in argv if "=" not in a}


def is_sail(c):
    hi, lo = max(c[:3]), min(c[:3])
    return hi > 0.55 and (hi - lo) / max(hi, 1e-6) < 0.3


def to_srgb(c):
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def wood(c, tune=(1.0, 1.0, WOOD_HUE)):
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*(to_srgb(x) for x in c[:3]))
    dh = ((tune[2] - h + 0.5) % 1.0) - 0.5
    h = (h + dh * WOOD_PULL) % 1.0
    s = min(0.8, max(s, 0.18) * WOOD_SAT * tune[1])
    v = min(1.0, v * WOOD_VAL * tune[0])
    return tuple(to_linear(x) for x in colorsys.hsv_to_rgb(h, s, v)) + (1.0,)


def brace(obj, degrees):
    """Turns the square sails and their yards about each mast by degrees, as a ship braced on a
    tack: the Tripo hulls carry them square across the deck, so seen from the side they were edge
    on and the album's colour all but gone. The square sails are the sail faces facing along the
    ship (x); they are grouped by mast along x, and everything in a group's slab above its lowest
    sail is turned about the vertical through the mast (the mast itself turns about its own axis)."""
    me = obj.data
    attr = me.color_attributes["Color"]
    square = []
    for poly in me.polygons:
        cols = [attr.data[i].color for i in poly.loop_indices]
        avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
        if is_sail(avg) and abs(poly.normal.x) > 0.6 and poly.area > 1e-4:
            square.append(poly)
    square.sort(key=lambda p: p.center.x)
    groups, cur = [], []
    for p in square:
        if cur and p.center.x - cur[-1].center.x > 0.35:
            groups.append(cur)
            cur = []
        cur.append(p)
    if cur:
        groups.append(cur)
    turn = math.radians(degrees)
    moved = set()
    for g in groups:
        if sum(p.area for p in g) < 0.3:
            continue
        x0 = min(p.center.x for p in g) - 0.25
        x1 = max(p.center.x for p in g) + 0.25
        z0 = min(min(me.vertices[v].co.z for v in p.vertices) for p in g) - 0.15
        mx = sorted(p.center.x for p in g)[len(g) // 2]
        rot = Matrix.Rotation(turn, 3, "Z")
        for poly in me.polygons:
            c = poly.center
            if poly.index in moved or not (x0 <= c.x <= x1 and c.z >= z0):
                continue
            moved.add(poly.index)
            for v in poly.vertices:
                co = me.vertices[v].co
                d = rot @ Vector((co.x - mx, co.y, co.z))
                me.vertices[v].co = Vector((d.x + mx, d.y, d.z))
    me.update()
    print("BRACE", obj.name, len(groups), "masts", len(moved), "faces")


def recolour(obj, rgb, bare=False, tune=(1.0, 1.0, WOOD_HUE)):
    """Paints obj's sails (its pale, grey-white faces) in rgb, keeping each face's own light and
    shade of the texture, and turns the rest towards the original's wood; bare takes the sails off
    instead."""
    me = obj.data
    attr = me.color_attributes["Color"]
    target = kit.srgb(*rgb)
    lum = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    sails = []
    for poly in me.polygons:
        cols = [attr.data[i].color for i in poly.loop_indices]
        avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
        if is_sail(avg):
            sails.append(poly.index)
            if not bare:
                k = min(1.15, max(0.75, lum(avg) / 0.8))
                for i in poly.loop_indices:
                    attr.data[i].color = (target[0] * k, target[1] * k, target[2] * k, 1.0)
        else:
            for i in poly.loop_indices:
                attr.data[i].color = wood(attr.data[i].color, tune)
    if bare and sails:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sails], context="FACES")
        bm.to_mesh(me)
        bm.free()
    return len(sails)


def convex_hull_2d(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def foam_material():
    mat = bpy.data.materials.new("foam")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = kit.srgb(236, 244, 248)
    emit.inputs["Strength"].default_value = 1.0
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "fa"
    nt.links.new(attr.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def foam_for(obj, mat, width=0.3, bow=1.6, strength=0.42):
    """A flat ring round obj's waterline, thicker towards the bow (+x), white fading outwards."""
    pts = [(round(v.co.x, 3), round(v.co.y, 3)) for v in obj.data.vertices if -0.1 < v.co.z < 0.6]
    ring = convex_hull_2d(pts)
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    half = max(abs(p[0] - cx) for p in ring)
    verts, faces, alpha = [], [], []
    n = len(ring)
    for i, (x, y) in enumerate(ring):
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1.0
        # The outward normal of the corner: the mean of its two sides' normals.
        p0, p2 = ring[i - 1], ring[(i + 1) % n]
        ex, ey = p2[0] - p0[0], p2[1] - p0[1]
        el = math.hypot(ex, ey) or 1.0
        nx, ny = ey / el, -ex / el
        if nx * dx + ny * dy < 0:
            nx, ny = -nx, -ny
        fwd = max(0.0, (x - cx) / half)
        w = width * (1.0 + bow * fwd ** 2)
        verts.append((x - nx * 0.05, y - ny * 0.05, 0.02))
        verts.append((x + nx * w + fwd ** 3 * w * 0.8, y + ny * w, 0.02))
        alpha += [strength, 0.0]
    for i in range(n):
        a, b = 2 * i, 2 * ((i + 1) % n)
        faces.append((a, b, b + 1, a + 1))
    foam = kit.mesh_object(obj.name + "_foam", verts, faces, mat)
    fa = foam.data.attributes.new("fa", "FLOAT", "POINT")
    for i, v in enumerate(alpha):
        fa.data[i].value = v
    return foam


def load_hull(kind, rgb, bare=False):
    obj = kit.import_joined(os.path.join(ROOT, "assets", "models", "ships", "tripo", kind + ".glb"))
    obj.name = kind
    if BRACE:
        brace(obj, BRACE)
    n = recolour(obj, rgb, bare, HULL_WOOD.get(kind, (1.0, 1.0, WOOD_HUE)))
    obj.data.materials.clear()
    obj.data.materials.append(kit.vertex_colour_material(kind + "_vc", sat=SAT, val=VAL))
    for p in obj.data.polygons:
        p.use_smooth = False
    print("HULL", kind, "sail faces", n)
    return obj


def heading_turn(heading):
    """The turn about z that points a model's bow (+x) at a heading: heading 3 is north (+y), each
    step 15 degrees clockwise."""
    bearing = math.radians((heading - 3) * 15.0)
    return math.pi / 2 - bearing


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts, flags = opts_from(argv[1:])
    colours = opts.get("colours", ",".join(COLOURS)).split(",")
    hulls = opts.get("hulls", ",".join(HULLS)).split(",")
    scale = int(opts.get("scale", 2))
    samples = int(opts.get("samples", 48))
    fit = json.load(open(os.path.join(HERE, "fit.json")))
    elev = float(opts.get("elev", fit.get("elev", kit.ELEV)))
    os.makedirs(out_dir, exist_ok=True)
    for colour in colours:
        kit.reset()
        sheet = kit.Sheet(24, len(hulls), FRAME, scale=scale, ppu=fit["ppu"], elev=elev,
                          catcher="noshadow" not in flags)
        kit.cut_plane(0.0)
        fmat = foam_material()
        foams = []
        for row, kind in enumerate(hulls):
            hull = load_hull(kind, COLOURS[colour], "bare" in flags)
            f = fit["hulls"][kind]
            foam = foam_for(hull, fmat)
            for heading in range(24):
                at = sheet.anchor(heading, row, (FRAME[0] / 2 + f["dx"], FRAME[1] / 2 + f["dy"]))
                turn = heading_turn(heading)
                kit.link_copy(hull, at, turn, f["size"], cell=(heading, row))
                foams.append(kit.link_copy(foam, at, turn, f["size"], cell=(heading, row)))
            kit.hide(hull)
            kit.hide(foam)
        path = os.path.join(out_dir, "ships_%s.png" % colour)
        if "noshadow" in flags:
            for o in foams:
                kit.hide(o)
            sheet.render(path, samples)
        else:
            sheet.render_split(path, samples, unseen=foams)


if __name__ == "__main__":
    main()
