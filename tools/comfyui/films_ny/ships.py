"""The ship page's films for Grafikk: ny (the buy box's "i", ShipSheet): five low-poly scenes after the
original's five (BRIGG..GALEONE.SMK), each its own still scene with its own light, the camera holding
still and the ship barely moving, as theirs do. Each film is as long as the original's (10 frames a
second: 81, 81, 61, 81 and 101 frames with the ring frame), its last frame its first, since the page
loops the film from frame 1 after its last.

    Blender -b -P tools/comfyui/films_ny/ships.py -- OUT_DIR [films=brigg,korvette,...] [frames=0,40]
        [width=1280] [samples=20]

writes OUT_DIR/<film>/NNN.png at width x 3/4 width (the page is 640 x 480: the original's 640 x 240
frames have tall pixels). pack.py makes the films. Things are put where the original's stand by
points of the 1280 x 960 picture (scene_kit.on_plane, at_depth, units).

- brigg: the brig in pack ice by day, nearly bow on, a little right of the middle, its eight square
  sails standing tall and narrow, under a pale lavender sky with thin
  streaks of cloud, the sun low behind its sails. The ice is faceted in the picture's own space and
  a facet is water where the original's first frame is blue, so the leads lie where its leads lie;
  the grey mountains follow its skyline and the dark icy rocks stand where its rocks stand. It rolls
  half a degree.
- korvette: the corvette at night, broadside with its bow to the right, green sides and a dark blue
  strake, its sails dim against a sky of faceted dark clouds, the full moon at the upper right behind its rigging, lighting the scene
  from behind; the teal sea glows faintly. It rolls a degree and the water shimmers.
- fregatte: a frigate at a stormy dusk, broadside and close, its bow to the right and its stern cut
  by the picture's left edge, a lantern lighting its mizzen orange; the corvette and the brig of its
  fleet beyond on the right by a dark low coast. It fires a broadside from frame 10: each gun port
  flashes for two frames, from the middle outwards, and smoke rolls out along the gun deck and thins
  away, gone by frame 45.
- fleute: the fluyt at night in harbor from low on the quay by its stern quarter: its high plum-brown
  stern with gilt mouldings and windows, its square sails furled and the lateen yard's sail hanging in
  swags overhead; crates, barrels and a gangplank on the quay in front, a lamp post and torches, the
  galleon moored ahead, and the town's dark houses with lit windows
  across the harbor. The torches flicker, the ship rocks a little and the swags swing with it.
- galeone: the galleon by day seen from low at the water, three quarters from astern (its painted stern
  castle at the right, the bow away to the left, the camera solved from the original's picture), heaving and rolling on a teal
  swell that hides its foot, the sun behind its glowing sails with a ringed glare, rocky cliffs at
  both sides and gulls circling.

The ships have been made for these scenes since 2026-12-27 (issue #90); before, they were the harbor's
small Tripo hulls. The galleon's and the fluyt's hulls are Tripo's, made to be seen from astern
(models/, tripo_make.py stern_galleon and stern_fluyt); the brig's, the corvette's and the frigate's are
lofted here (lofted). All five are rigged here (rig.py), their masts, yards and sails where the
original's stand. The news films of a new ship and of a pirate fight use them too (news_ny/news_render.py);
ship() still gives a harbor hull, for that tool's storm. Every motion is periodic over the film, so its last
frame is its first (the ring frame) and the loop has no jump.
"""
import math
import os
import random
import struct
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "battle", "ships"))
import kit  # noqa: E402
import render_ships as rs  # noqa: E402
import rig  # noqa: E402
import scene_kit as sk  # noqa: E402

FPS = 10.0
LENGTH = 10.0
TAU = math.tau


def opts_from(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a)


def wave(t, cycles, phase=0.0):
    """A sine periodic over the film (t 0..1), whole cycles of it."""
    return math.sin(TAU * cycles * t + phase)


# ---------------------------------------------------------------- the ships


def ship(kind, sails=(214, 206, 188), braced=rs.BRACE, val=1.0, sat=1.0):
    """A Tripo hull as the battle's sheets have it (braced, the wood pulled to the original's), its
    sails in `sails` (sRGB), LENGTH long, its middle at the origin, the bow along +x. Returns the object and the set
    of its sail faces."""
    obj = kit.import_joined(os.path.join(ROOT, "assets", "models", "ships", "tripo", kind + ".glb"))
    obj.name = kind
    if braced:
        rs.brace(obj, braced)
    me = obj.data
    attr = me.color_attributes["Color"]
    sail_faces = set()
    for poly in me.polygons:
        cols = [attr.data[i].color for i in poly.loop_indices]
        if rs.is_sail([sum(c[k] for c in cols) / len(cols) for k in range(3)]):
            sail_faces.add(poly.index)
    rs.recolour(obj, sails, False, rs.HULL_WOOD.get(kind, (1.0, 1.0, rs.WOOD_HUE)))
    xs = [v.co.x for v in me.vertices]
    me.transform(Matrix.Scale(LENGTH / (max(xs) - min(xs)), 4))
    me.materials.clear()
    me.materials.append(kit.vertex_colour_material(kind + "_vc", sat=sat, val=val))
    for p in me.polygons:
        p.use_smooth = False
    return obj, sail_faces


def stern_hull(kind, water, val=1.0, sat=1.0):
    """A hull made to be seen from astern (models/<kind>.glb: Tripo's, textured, without masts), LENGTH
    long, the bow along +x, the waterline `water` above its keel at z 0. val and sat tone its picture."""
    obj = kit.import_joined(os.path.join(HERE, "models", kind + ".glb"))
    obj.name = kind
    me = obj.data
    me.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    xs, zs = [v.co.x for v in me.vertices], [v.co.z for v in me.vertices]
    me.transform(Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(LENGTH / (max(xs) - min(xs)), 4))
    me.transform(Matrix.Translation((0.0, 0.0, -water - min(zs) * LENGTH / (max(xs) - min(xs)))))
    for p in me.polygons:
        p.use_smooth = False
    for mat in me.materials:
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for name in ("Metallic", "Normal"):
            for link in list(bsdf.inputs[name].links):
                nt.links.remove(link)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.2
        paint = bsdf.inputs["Base Color"].links[0].from_socket
        tone = nt.nodes.new("ShaderNodeHueSaturation")
        tone.inputs["Saturation"].default_value, tone.inputs["Value"].default_value = sat, val
        nt.links.new(paint, tone.inputs["Color"])
        nt.links.new(tone.outputs["Color"], bsdf.inputs["Base Color"])
    return obj


def sail_glow(name, light=0.55):
    """The sails' material when the sun stands behind them: the canvas lets light through, so the
    side we see glows (a translucent part over the corner colours)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    out = nt.nodes["Material Output"]
    bsdf = nt.nodes["Principled BSDF"]
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Color"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Specular IOR Level"].default_value = 0.1
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(col.outputs["Color"], tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = light
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def place(obj, at=(0.0, 0.0, 0.0), heading=0.0):
    """Stands obj at `at` with its bow towards heading (degrees from +x, anticlockwise seen from
    above); returns a function that rocks it: roll and pitch in degrees, heave in units."""
    obj.rotation_mode = "XYZ"
    base = Vector(at)
    h = math.radians(heading)

    def rock(roll=0.0, pitch=0.0, heave=0.0):
        obj.rotation_euler = (math.radians(roll), math.radians(pitch), h)
        obj.location = base + Vector((0.0, 0.0, heave))
    rock()
    return rock


# ---------------------------------------------------------------- the original's picture


def original_picture(film, frame=0):
    """The original's frame (assets/video/<film>.pack, 640 x 240) as a numpy array of sRGB 0..1,
    rows from the top."""
    import numpy as np
    data = open(os.path.join(ROOT, "assets", "video", film + ".pack"), "rb").read()
    count = struct.unpack("<I", data[4:8])[0]
    offs = struct.unpack("<%dI" % (count + 1), data[20:24 + count * 4])
    fd, tmp = tempfile.mkstemp(suffix=".jpg")
    os.write(fd, data[offs[frame]:offs[frame + 1]])
    os.close(fd)
    img = bpy.data.images.load(tmp)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(img)
    os.remove(tmp)
    return px


def mask_at(mask, px, py):
    """mask (rows of the 640 x 240 original) at the point (px, py) of the 1280 x 960 picture."""
    h, w = mask.shape
    x = min(w - 1, max(0, int(px * w / sk.PIC_W)))
    y = min(h - 1, max(0, int(py * h / sk.PIC_H)))
    return bool(mask[y, x])


# ---------------------------------------------------------------- the hulls lofted here

GREEN, BLUE, GILT, PITCH = (86, 104, 52), (40, 46, 106), (158, 140, 72), (24, 26, 24)
# A side's rows, from the keel up: the height (a share of the rail's), the breadth (a share of the beam)
# and the colour of the strip over it.
CORVETTE_SIDE = ((-0.35, 0.62, PITCH), (0.13, 0.92, GREEN), (0.42, 1.0, GREEN), (0.66, 0.98, BLUE), (0.92, 0.9, GILT), (1.0, 0.89, None))
BRIG_SIDE = ((-0.35, 0.6, (30, 27, 25)), (0.16, 0.92, (62, 48, 38)), (0.42, 1.0, (70, 54, 42)), (0.68, 0.98, (44, 34, 29)),
             (0.92, 0.92, (128, 104, 58)), (1.0, 0.91, None))
FRIGATE_SIDE = ((-0.35, 0.62, (34, 30, 28)), (0.12, 0.93, (92, 84, 82)), (0.34, 1.0, (104, 96, 94)), (0.5, 0.99, (52, 46, 44)),
                (0.56, 0.98, (104, 96, 94)), (0.9, 0.9, (150, 128, 66)), (1.0, 0.89, None))


def lofted(name, rnd, aft, fore, beam, sheer, side_rows, ports, gallery=1.0, gilt=GILT, muzzles=True):
    """A hull lofted along the ship, for the ships seen close from the side or the bow: from aft to fore on
    the x axis, beam its half breadth, sheer(k) the rail's height at the share k of its length from aft,
    side_rows its strips; ports are (x of the first, step, count, height as a share of the rail's); a
    quarter gallery with panes on each side of the stern, `gallery` times the corvette's, and a gilt head
    at the bow. Returns the hull and the ports' places on its -y side, (x, y, z)."""
    verts, faces, cols = [], [], []
    steps, n = 26, len(side_rows)

    def skin(x, share, wide):
        k = (x - aft) / (fore - aft)
        bow = max(0.0, 1.0 - max(0.0, (k - 0.6) / 0.4) ** 2.4)
        stern = 1.0 - 0.42 * max(0.0, (0.35 - k) / 0.35) ** 2
        rake = 0.55 * share * max(0.0, (k - 0.7) / 0.3) ** 2 - 0.35 * share * max(0.0, (0.15 - k) / 0.15)
        return Vector((x + rake, beam * wide * bow * stern + 0.03, share * sheer(k)))
    for side in (1, -1):
        base = len(verts)
        for i in range(steps + 1):
            for share, wide, _ in side_rows:
                v = skin(aft + (fore - aft) * i / steps, share, wide)
                verts.append(Vector((v.x, v.y * side, v.z)))
        for i in range(steps):
            for j in range(n - 1):
                a = base + i * n + j
                faces.append((a, a + n, a + n + 1, a + 1))
                cols.append(sk.shade(side_rows[j][2], rnd.uniform(0.92, 1.08)))
    far = (steps + 1) * n
    for i in range(steps):
        faces.append((i * n + n - 2, (i + 1) * n + n - 2, far + (i + 1) * n + n - 2, far + i * n + n - 2))
        cols.append((70, 58, 44))
    faces.append(tuple(range(n)) + tuple(far + j for j in reversed(range(n))))
    cols.append(sk.shade(side_rows[2][2], 0.8))
    hull = sk.vc_mesh(name, verts, faces, cols, sk.vc_material(name + "_hull", rough=0.75))
    paint = hull.data.materials[0]

    def box(at, size, colour):
        (x, y, z), (a, b, c) = at, size
        vs = [Vector((x + dx * a / 2, y + dy * b / 2, z + dz * c / 2)) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        sk.vc_mesh("fitting", vs, fs, [colour] * 6, paint).parent = hull
    iron = sk.hazed("iron", sk.srgb(34, 34, 38))
    first, step, count, share = ports
    places = []
    for i in range(count):
        x = first + step * i
        z = share * sheer((x - aft) / (fore - aft))
        for y in (-1, 1):
            out = y * skin(x, share, 1.0).y
            box((x, out, z), (0.25, 0.1, 0.24), (12, 12, 14))
            box((x, out + 0.05 * y, z + 0.2), (0.27, 0.16, 0.04), sk.shade(side_rows[2][2], 0.8))
            if muzzles:
                sk.cylinder("gun", (x, out - 0.1 * y, z - 0.02), (x, out + 0.28 * y, z - 0.02), 0.055, 0.045, iron, verts=6).parent = hull
        places.append((x, -skin(x, share, 1.0).y, z))
    # The quarter gallery: a gilt box of two rows of dark panes, bellied, on the stern's corner.
    g, y0 = gallery, skin(aft, 0.6, 1.0).y
    if gallery:
        low = 0.34 * sheer(0.0)
        for y in (-1, 1):
            for z, h, w in ((0.0, 0.1, 0.5), (0.29, 0.34, 0.62), (0.57, 0.09, 0.66), (0.79, 0.3, 0.58), (1.01, 0.1, 0.5)):
                box((aft + 0.32 * g, y * (y0 + 0.14), low + z * g), (w * g, 0.3, h * g), gilt)
            for z, h in ((0.29, 0.22), (0.79, 0.19)):
                for k in range(3):
                    box((aft + (0.15 + 0.17 * k) * g, y * (y0 + 0.28), low + z * g), (0.11 * g, 0.05, h * g), (30, 34, 44))
    # The stern's own windows under a gilt rail.
    back, high = skin(aft, 0.8, 1.0), sheer(0.0)
    box((back.x - 0.06, 0, 0.99 * high), (0.12, 1.7 * back.y, 0.09), gilt)
    box((back.x - 0.02, 0, 0.56 * high), (0.12, 1.75 * back.y, 0.07), gilt)
    for k in range(5):
        box((back.x - 0.03, back.y * 0.34 * (k - 2), 0.78 * high), (0.1, back.y * 0.24, 0.3 * high), (30, 34, 44))
    # The head: gilt rails sweeping up to the beak under the bowsprit, on the knee of the stem.
    gold = sk.hazed("gilt", sk.srgb(*gilt))
    f, up = fore - 2.9, sheer(1.0) - 1.54
    for y in (-1, 1):
        for z0, z1 in ((1.38, 1.72), (1.08, 1.6), (0.72, 1.48)):
            turn = (3.35 + f, 0.16 * y, (z0 + z1) / 2 - 0.06 + up)
            for a, b in (((2.65 + f, 0.34 * y, z0 + up), turn), (turn, (3.95 + f, 0.04 * y, z1 + up))):
                sk.cylinder("head_rail", a, b, 0.045, 0.035, gold, verts=5).parent = hull
    knee = [(2.6, -0.4), (3.0, -0.4), (3.3, 0.3), (3.62, 1.0 + up), (4.02, 1.62 + up), (3.86, 1.66 + up), (3.4, 1.42 + up), (2.9, 1.2 + up)]
    vs = [Vector((x + f, y, z)) for y in (-0.05, 0.05) for x, z in knee]
    m = len(knee)
    fs = [tuple(range(m)), tuple(m + i for i in reversed(range(m)))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
    sk.vc_mesh("knee", vs, fs, [(44, 38, 30)] * len(fs), paint).parent = hull
    return hull, places


def square_rig(hull, rnd, masts, brace, canvas, gaff=None, sprit=None, jibs=(), nest=0.3, shrouds=None, cloth=None, belly=1.0, thick=0.11):
    """Full sail on a lofted hull. masts: (foot, truck, the top's height, the tiers), a tier (its yard's
    height, half its yard) and the lowest one with its foot's height and half its foot's breadth besides;
    gaff: (the mast's place, the gaff's height and end, the boom's height and end); sprit: the bowsprit's
    points; jibs: (head, tack, clew); shrouds: (half breadth, height) of the ship's side where the
    lower masts' shrouds come down, None where the sails hide them. A brace over 0 turns the sails' faces to
    starboard (-y), one under 0 to port."""
    r = rig.Rig(hull, rnd, spar=(84, 66, 48), dark=(66, 52, 40), rope=(40, 36, 34), canvas=canvas)
    b = math.radians(brace)
    ahead, port = Vector((math.cos(b), -math.sin(b), 0.0)), Vector((math.sin(b), math.cos(b), 0.0))
    for foot, truck, top, tiers in masts:
        at = r.mast(foot, truck, thick)
        r.nest(at(top), nest, nest * 0.66)
        below = None
        for tier in tiers:
            z, half = tier[:2]
            head = r.yard(at(z) + ahead * 0.14, half, brace, r=0.03 + half * 0.021)
            if below is None and len(tier) > 2:
                below = [at(tier[2]) + ahead * 0.3 + port * (tier[3] * k) for k in (1, -1)]
            if below is not None:
                r.sail(head, [p + Vector((0, 0, 0.09)) for p in below], ahead * (0.36 * half * belly), cols=max(6, int(half * 6)), rows=7, roach=0.18)
            below = head
        if shrouds:
            y, z = shrouds
            for side in (1, -1):
                r.shrouds([(foot[0] + 0.2 - 0.2 * k, y * side, z) for k in range(4)], at(top - 0.1), rungs=12, r=0.012)
                r.shrouds([at(top) + Vector((0.1 - 0.1 * k, side * nest * 0.9, 0.05)) for k in range(3)], at(top + (truck[2] - top) * 0.55), rungs=12, r=0.01)
    if gaff:
        (x, y, _), high, peak, low, end = gaff
        peak, end = Vector(peak), Vector(end)
        r.tube([(x, y, high), peak], [0.04, 0.025], r.dark)
        r.tube([(x, y, low), end], [0.045, 0.03], r.dark)
        r.jib(((x - 0.08, y, high - 0.03), peak - Vector((0, 0, 0.05))), (x - 0.08, y, low + 0.08), end + Vector((0.1, 0, 0.06)), (0, math.copysign(0.22, ahead.y), 0))
    if sprit:
        r.tube(sprit, [0.1, 0.07, 0.03], r.spar)
        for foot, truck, top, _ in masts[:1]:
            r.rope((truck[0], 0, truck[2] - 0.8), sprit[2], r=0.014)
            r.rope((truck[0], 0, top + 1.2), sprit[1], r=0.014)
    for head, tack, clew in jibs:
        r.jib(head, tack, clew, (0, math.copysign(0.3, ahead.y), 0))
    r.finish(sk.vc_material("rig_wood", rough=0.8), sk.vc_material("rig_rope", rough=0.9), cloth or sk.vc_material("sails", rough=0.95))


def corvette(rnd, canvas=(150, 138, 130), brace=62.0):
    """The corvette under full sail broadside: green sides with a row of gun ports, a dark blue strake
    under a gilt rail, her masts and sails where the original's stand."""
    hull, _ = lofted("corvette", rnd, -4.75, 2.9, 1.18, lambda k: 1.32 + 0.34 * (1.0 - k) ** 3 + 0.22 * k ** 4, CORVETTE_SIDE, (-3.45, 0.74, 8, 0.58))
    square_rig(hull, rnd, (((0.75, 0, 1.0), (0.65, 0, 7.9), 4.35, ((3.95, 1.4, 1.55, 1.55), (6.0, 1.0), (7.3, 0.64))),
                           ((-1.75, 0, 1.0), (-1.95, 0, 8.1), 4.35, ((4.05, 1.42, 1.5, 1.62), (6.15, 1.02), (7.45, 0.66))),
                           ((-3.75, 0, 1.0), (-3.9, 0, 5.6), 3.35, ((3.55, 0.8), (4.85, 0.62)))),
               brace, canvas, gaff=((-3.8, 0, 0), 2.95, (-5.0, 0, 3.7), 1.9, (-5.55, 0, 1.95)), sprit=((2.4, 0, 1.45), (4.4, 0, 2.52), (5.85, 0, 3.35)),
               jibs=(((2.15, 0, 5.92), (5.45, 0, 3.45), (4.0, -0.25, 2.75)), ((1.45, 0, 5.05), (4.2, 0, 2.75), (2.75, -0.25, 1.95))))
    return hull


def brig(rnd, brace, canvas=(158, 146, 138), cloth=None):
    """The brig under full sail: a dark hull, two masts of four sails each."""
    hull, _ = lofted("brig", rnd, -4.2, 3.0, 1.25, lambda k: 1.3 + 0.24 * (1.0 - k) ** 3 + 0.24 * k ** 4, BRIG_SIDE, (-2.9, 0.86, 6, 0.55), gallery=0.0, gilt=(120, 98, 56))
    square_rig(hull, rnd, (((1.5, 0, 1.0), (1.4, 0, 9.4), 3.9, ((3.7, 1.75, 1.6, 1.8), (5.75, 1.4), (7.2, 1.0), (8.4, 0.68))),
                           ((-1.35, 0, 1.0), (-1.55, 0, 9.8), 4.1, ((3.9, 1.8, 1.7, 1.85), (6.05, 1.45), (7.55, 1.02), (8.8, 0.7)))),
               brace, canvas, gaff=((-1.45, 0, 0), 3.6, (-3.9, 0, 4.6), 2.0, (-4.7, 0, 2.15)), sprit=((2.4, 0, 1.45), (4.3, 0, 2.35), (5.7, 0, 3.1)),
               jibs=(((2.7, 0, 6.3), (5.35, 0, 3.2), (3.7, -0.2, 2.5)), ((2.1, 0, 5.3), (4.4, 0, 2.6), (2.8, -0.2, 2.0))), shrouds=(1.12, 1.35), cloth=cloth)
    return hull


def frigate(rnd, canvas=(192, 184, 184), brace=60.0):
    """The frigate broadside: weathered grey sides, a gilt gallery aft, her courses and topsails set, a
    square topsail over the gaff sail on the mizzen. Returns the hull and its ports."""
    hull, ports = lofted("frigate", rnd, -5.35, 2.75, 1.4, lambda k: 1.42 + 0.42 * (1.0 - k) ** 3 + 0.16 * k ** 4, FRIGATE_SIDE, (-3.95, 0.68, 9, 0.62), gallery=1.4,
                         gilt=(164, 140, 70))
    square_rig(hull, rnd, (((1.05, 0, 1.0), (1.0, 0, 7.1), 3.95, ((3.85, 1.42, 1.5, 1.6), (5.65, 1.05))),
                           ((-1.65, 0, 1.0), (-1.75, 0, 8.0), 4.35, ((4.2, 1.78, 1.4, 2.12), (6.45, 1.2))),
                           ((-4.1, 0, 1.0), (-4.2, 0, 6.0), 3.7, ((3.55, 0.7), (4.95, 0.52)))),
               brace, canvas, gaff=((-4.15, 0, 0), 3.3, (-4.95, 0, 4.1), 1.95, (-5.1, 0, 1.9)), sprit=((2.3, 0, 1.45), (3.7, 0, 2.1), (4.9, 0, 2.7)),
               jibs=(((1.9, 0, 4.7), (4.5, 0, 2.6), (3.0, -0.2, 2.0)),), nest=0.36, thick=0.13)
    return hull, ports


# ---------------------------------------------------------------- BRIGG: pack ice by day

BRIGG_HORIZON = 526
BRIGG_HEADING = 248.0
BRIGG_SCALE = 0.82
# The mountains' skyline along the horizon (1280 x 960 points), read from the original's first
# frame column by column; behind the ship it is drawn across.
BRIGG_SKYLINE = [(-20, 506), (8, 504), (40, 492), (88, 492), (120, 480), (152, 468), (184, 484), (216, 460),
                 (248, 460), (296, 468), (328, 496), (376, 480), (424, 480), (456, 480), (504, 464), (540, 452),
                 (600, 440), (680, 452), (760, 444), (840, 430), (872, 452), (904, 488), (936, 496), (968, 476),
                 (1016, 460), (1064, 436), (1096, 452), (1128, 464), (1160, 432), (1208, 412), (1240, 376),
                 (1256, 372), (1300, 392)]
# The rocks (picture x of the middle, y of the foot, width, height in pixels, kind), as the original's.
BRIGG_ROCKS = [(430, 566, 165, 50, "block"), (1010, 616, 250, 125, "berg"), (1120, 620, 90, 60, "berg"),
               (990, 955, 230, 140, "crag"), (1220, 862, 160, 95, "cliff"), (80, 662, 200, 70, "floe"),
               (80, 614, 30, 44, "spike"), (40, 958, 130, 50, "floe")]
ICE = (238, 243, 250)
ICE_SHADE = (176, 192, 222)
ROCK = (78, 82, 90)
SNOW = (226, 232, 242)


def brigg():
    """The brig in pack ice (BRIGG.SMK): see the module's docstring."""
    rnd = random.Random(81)
    sk.sky(horizon=(200, 214, 244), zenith=(184, 194, 238), fill=(0.8, 0.86, 1.0), strength=1.05, band=0.35)
    # The sun low behind the sails, to the left, so the side we see of sails and rocks is in shade.
    sk.sun((-0.62, 0.62, 0.42), energy=3.6, colour=(1.0, 0.96, 0.9))
    cam = sk.camera((-0.45, -15.0, 3.0), (-0.45, 0.0, 3.0 + 15.0 * 0.0323), 40.0)
    hull = brig(random.Random(82), 14.0)
    hull.scale = (BRIGG_SCALE,) * 3
    rock = place(hull, heading=BRIGG_HEADING)
    # Water: still and dark in the leads, mirroring the sky and the rocks.
    water = bpy.data.materials.new("lead")
    water.use_nodes = True
    b = water.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = sk.srgb(60, 92, 168)
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Specular IOR Level"].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(water)
    # The ice, faceted in the picture's own space (every facet about one size on the screen), with
    # the original's leads cut out of it: a facet is water where the original's first frame is.
    pic = original_picture("brigg")
    r, g, bl = pic[..., 0], pic[..., 1], pic[..., 2]
    leads = (bl - r > 45 / 255.0) & (r < 200 / 255.0)
    heading = math.radians(BRIGG_HEADING)
    along = Vector((math.cos(heading), math.sin(heading), 0.0))
    across = Vector((-along.y, along.x, 0.0))

    def by_hull(p):
        u, v = p.dot(along), p.dot(across)
        return (u / 6.4) ** 2 + (v / 2.6) ** 2 < 1.0

    cols, rows = 64, 28
    pts = []
    for j in range(rows + 1):
        py = BRIGG_HORIZON + 5 + (990 - BRIGG_HORIZON - 5) * (j / rows) ** 1.15
        for i in range(cols + 1):
            px = -60 + 1400 * i / cols
            if 0 < j < rows and 0 < i < cols:
                px += rnd.uniform(-0.38, 0.38) * 1400 / cols
                py_j = py + rnd.uniform(-0.3, 0.3) * (990 - BRIGG_HORIZON) / rows * (j / rows)
            else:
                py_j = py
            pts.append(Vector((px, py_j)))
    tri = delaunay_2d_cdt(pts, [], [], 0, 1e-6)
    spts = [Vector(p) for p in tri[0]]
    ground = [sk.on_plane(cam, p.x, p.y, 0.0) for p in spts]
    lift = [0.08 + rnd.uniform(0.0, 0.012) for _ in spts]
    verts, faces, colours = [], [], []
    vmap = {}

    def vert(k):
        if k not in vmap:
            vmap[k] = len(verts)
            g = ground[k]
            verts.append(Vector((g.x, g.y, lift[k])))
        return vmap[k]

    keep = []
    for f in tri[2]:
        if any(ground[k] is None for k in f):
            continue
        c = sum((spts[k] for k in f), Vector((0, 0))) / 3.0
        wet = [mask_at(leads, c.x, c.y)] + [mask_at(leads, spts[k].x, spts[k].y) for k in f]
        cw = (ground[f[0]] + ground[f[1]] + ground[f[2]]) / 3.0
        if sum(wet) >= 3 or by_hull(cw):
            continue
        keep.append(tuple(f))
    edge_count = {}
    for f in keep:
        for a, b2 in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            key = (min(a, b2), max(a, b2))
            edge_count[key] = edge_count.get(key, 0) + 1
    for f in keep:
        faces.append((vert(f[0]), vert(f[1]), vert(f[2])))
        colours.append(sk.shade(ICE, rnd.uniform(0.97, 1.01)))
    # A lip of shaded ice down to the water along every lead.
    for f in keep:
        for a, b2 in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            if edge_count[(min(a, b2), max(a, b2))] == 1:
                va, vb = vert(a), vert(b2)
                pa, pb = verts[va], verts[vb]
                da = len(verts)
                verts.append(Vector((pa.x, pa.y, -0.25)))
                verts.append(Vector((pb.x, pb.y, -0.25)))
                faces.append((vb, va, da, da + 1))
                colours.append(sk.shade(ICE_SHADE, rnd.uniform(0.92, 1.05)))
    sk.vc_mesh("ice", verts, faces, colours, sk.vc_material("ice", rough=0.7, spec=0.3, haze=(208, 220, 246), near=60.0, far=1400.0))
    # The far ice beyond the facets, out to the mountains.
    far = sk.on_plane(cam, 640, BRIGG_HORIZON + 5)
    ice_far = sk.hazed("ice_far", sk.srgb(*ICE), haze=(208, 220, 246), near=60.0, far=1400.0, rough=0.7)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, far.y + 1000.0, 0.1))
    p = bpy.context.active_object
    p.scale = (6000, 2000 - 1.0, 1)
    p.location.y = far.y - 5.0 + 1000.0
    p.data.materials.append(ice_far)
    # The mountains along the horizon, the original's skyline.
    hz = sk.vc_material("mountain", rough=0.9, haze=(204, 216, 244), near=300.0, far=2600.0)
    sk.ridge("mountains", cam, BRIGG_SKYLINE, 1500.0, hz, (128, 136, 150), rnd, snow=(214, 222, 236),
             snow_line=0.7, jitter=0.08, foot_z=0.0)
    # The rocks, standing where the original's stand.
    rmat = sk.vc_material("rock", rough=0.85, haze=(208, 220, 246), near=80.0, far=1400.0)
    for k, (px, py, wpx, hpx, kind) in enumerate(BRIGG_ROCKS):
        foot = sk.on_plane(cam, px, py)
        wu = sk.units(cam, foot, wpx)
        hu = sk.units(cam, foot, hpx)
        rr = random.Random(100 + k)
        if kind == "block":
            sk.rock("rock", foot, wu / 2, rr, rmat, (70, 78, 86), snow=None, squash=(1.0, 0.45, hu / wu * 2.4),
                    flat_top=0.75, jitter=0.12, turn=0.0)
        elif kind == "berg":
            sk.rock("rock", foot, wu / 2, rr, rmat, (66, 68, 74), snow=SNOW, squash=(1.0, 0.6, hu / wu * 1.35),
                    snow_above=0.5, jitter=0.3, subdiv=2)
        elif kind == "crag":
            sk.rock("rock", foot, wu / 2, rr, rmat, (104, 108, 116), snow=SNOW, squash=(1.0, 0.5, hu / wu * 1.2),
                    snow_above=0.3, jitter=0.4, subdiv=2)
        elif kind == "cliff":
            sk.rock("rock", foot, wu / 2, rr, rmat, (86, 88, 94), snow=SNOW, squash=(1.0, 0.5, hu / wu * 1.3),
                    snow_above=0.75, jitter=0.22, flat_top=0.8)
        elif kind == "spike":
            sk.rock("rock", foot, wu / 2, rr, rmat, (150, 160, 176), snow=SNOW, squash=(0.6, 0.5, hu / wu * 1.6),
                    snow_above=0.3, jitter=0.25)
        else:
            sk.rock("rock", foot, wu / 2, rr, rmat, (92, 96, 104), snow=SNOW, squash=(1.0, 0.6, hu / wu * 1.1),
                    snow_above=0.75, jitter=0.35, subdiv=2)
    # Thin lavender streaks of cloud.
    cmat = sk.glow("streak", (206, 200, 236), 1.0)
    for px, py, wpx, k in [(150, 380, 320, 0), (520, 340, 300, 1), (260, 200, 380, 2), (980, 250, 360, 3),
                           (1150, 330, 240, 4), (700, 120, 420, 5), (120, 90, 300, 6)]:
        c = sk.at_depth(cam, px, py, 2200.0)
        wu = sk.units(cam, c, wpx)
        rr = random.Random(200 + k)
        b = sk.blob("streak", 1.0, cmat, rr, subdiv=1, squash=(1.0, 0.3, 0.06), jitter=0.2)
        b.location = c
        b.scale = (wu / 2, wu / 2, wu / 2)
        b.visible_shadow = False

    def animate(t):
        rock(roll=0.5 * wave(t, 2), pitch=0.25 * wave(t, 1, 1.1), heave=0.03 * wave(t, 2, 0.5))
    return animate


# ---------------------------------------------------------------- KORVETTE: night, the full moon

KORVETTE_HORIZON = 690
# The moon: its middle and radius in the picture, as the original's, its middle 40 pixels further
# right, so the remake's taller rig hides no more of it than the original's does.
MOON = (790, 205, 108)


def korvette():
    """The corvette at night (KORVETTE.SMK): see the module's docstring."""
    rnd = random.Random(82)
    sky_hz, sky_top = (22, 30, 44), (12, 16, 26)
    sk.sky(horizon=sky_hz, zenith=sky_top, fill=(0.05, 0.065, 0.1), strength=1.0, band=0.5)
    cam = sk.camera((0.6, -18.0, 0.75), (0.6, 0.0, 0.75 + 18.0 * math.tan(math.radians(8.3))), 40.0)
    mx, my, mr = MOON
    centre = sk.at_depth(cam, mx, my, 3000.0)
    radius = sk.units(cam, centre, mr)
    # Moonlight from behind the ship, and a faint cold light from the camera's side so the hull
    # and the near side of the sails read, as the original's do.
    toward = (centre - Vector(cam.location)).normalized()
    # The moonlight is kept out of reflections: the sea's glints are the moon's own disc, as small
    # and soft as the original's shimmer.
    moonlight = sk.sun(tuple(toward), energy=0.7, colour=(0.78, 0.84, 1.0), angle=1.0)
    moonlight.visible_glossy = False
    near = sk.sun((-0.35, -0.85, 0.4), energy=0.5, colour=(0.84, 0.88, 1.0), angle=4.0)
    near.visible_glossy = False
    mrnd = random.Random(7)

    def moon_face(c):
        # Pale, with the darker seas of the moon over its upper left and middle.
        dark = (c.x + 0.3) ** 2 + (c.z - 0.25) ** 2 < 0.22 or (c.x - 0.35) ** 2 + (c.z + 0.2) ** 2 < 0.08
        return sk.shade((150, 150, 120) if dark else (206, 204, 170), mrnd.uniform(0.9, 1.06))
    m = sk.ball("moon", centre, radius, mrnd, sk.glow_vc("moon", 0.42), moon_face, subdiv=2)
    m.rotation_euler = (math.pi / 2, 0, 0)
    m.visible_shadow = False
    hull = corvette(random.Random(83))
    rock = place(hull, heading=8.0)
    # The water glows faintly in its own teal (the night's light off it), and its facets catch the moon.
    sea = sk.Sea(calm=0.0, amp=0.16, near=40.0, far=1600.0, deep=(14, 50, 62), light=(36, 86, 100), haze=sky_hz,
                 rough=0.3, spec=0.04, emit=0.5, seed=5)
    # Dark clouds over the sky, their edges catching the moon.
    cl = sk.glow_vc("cloud", 1.0)
    for k, (px, py, s) in enumerate([(120, 110, 260), (420, 70, 300), (1060, 90, 320), (1180, 330, 240), (930, 420, 200),
                      (240, 360, 220), (560, 300, 180), (620, 140, 140), (1100, 560, 260), (90, 560, 300), (330, 200, 260), (880, 420, 200), (1240, 180, 200)]):
        c = sk.at_depth(cam, px, py, 2400.0 + rnd.uniform(-300, 300))
        # Lit from the moon's side, a little brighter the nearer they stand to it.
        near_moon = max(0.0, 1.0 - math.hypot(px - mx, py - my) / 700.0)
        base = (22, 26, 37) if k % 3 else (15, 18, 26)
        sk.cloud_vc(c, sk.units(cam, c, s) * 0.55, rnd, sk.shade(base, 1.0 + 0.6 * near_moon), centre - c, cl,
                    puffs=7, flat=0.5, lit=0.7)
    def animate(t):
        rock(roll=1.0 * wave(t, 2), pitch=0.35 * wave(t, 3, 1.3), heave=0.05 * wave(t, 3, 0.4))
        sea.waves(t, 4)
    return animate


# ---------------------------------------------------------------- FREGATTE: a broadside at dusk

FREGATTE_HORIZON = 786


def fregatte():
    """The frigate's broadside at dusk (FREGATTE.SMK): see the module's docstring."""
    rnd = random.Random(83)
    sky_hz, sky_top = (74, 68, 66), (24, 25, 28)
    sk.sky(horizon=sky_hz, zenith=sky_top, fill=(0.3, 0.31, 0.34), strength=0.55, band=0.4)
    sk.sun((-0.45, -0.8, 0.32), energy=0.65, colour=(1.0, 0.88, 0.78), angle=3.0)
    cam = sk.camera((1.1, -15.0, 0.75), (1.1, 0.0, 0.75 + 15.0 * math.tan(math.radians(12.1))), 40.0)
    hull, ports = frigate(random.Random(84))
    rock = place(hull, heading=-3.0)
    sea = sk.Sea(calm=0.0, amp=0.12, near=40.0, far=1200.0, deep=(2, 28, 22), light=(10, 52, 44), haze=sky_hz,
                 rough=0.5, spec=0.05, emit=0.35, seed=9)
    # Lanterns on the quarterdeck light the mizzen orange from below, as the original's.
    lamp = bpy.data.lights.new("lantern", "POINT")
    lamp.energy = 90.0
    lamp.color = (1.0, 0.5, 0.2)
    lamp.shadow_soft_size = 0.3
    lamp_obj = bpy.data.objects.new("lantern", lamp)
    bpy.context.scene.collection.objects.link(lamp_obj)
    lamp_obj.parent = hull
    lamp_obj.location = (-3.9, -0.2, 1.7)
    # The fleet beyond, by a dark low coast.
    far = []
    for o, px, py, hd in ((corvette(random.Random(86), (120, 112, 108)), 905, 796, 18.0), (brig(random.Random(87), 20.0, (190, 182, 180)), 1150, 806, -62.0)):
        foot = sk.on_plane(cam, px, py)
        far.append((place(o, foot, hd), rnd.uniform(0, TAU)))
    coast = sk.vc_material("coast", rough=0.95, haze=sky_hz, near=200.0, far=3000.0)
    sk.ridge("coast", cam, [(760, 790), (800, 772), (840, 764), (880, 770), (930, 758), (980, 766), (1030, 760),
                            (1060, 774), (1100, 786), (1140, 790)], 420.0, coast, (40, 32, 24), rnd, jitter=0.05)
    # Heavy clouds.
    cl = sk.glow_vc("cloud", 1.0)
    for k, (px, py, s) in enumerate([(100, 60, 380), (420, 30, 420), (760, 80, 380), (1100, 40, 400), (1200, 260, 360),
                                     (960, 300, 320), (650, 360, 300), (300, 280, 340), (40, 420, 320), (860, 520, 300),
                                     (1180, 560, 260), (520, 560, 260), (250, 160, 300), (600, 200, 320), (980, 170, 300),
                                     (420, 450, 280), (1250, 420, 260), (80, 230, 260)]):
        c = sk.at_depth(cam, px, py, 2600.0 + rnd.uniform(-300, 300))
        # Dark storm clouds, paler underneath towards the horizon, where the dusk light comes in.
        base = (44, 43, 44) if k % 3 else (30, 30, 32)
        sk.cloud_vc(c, sk.units(cam, c, s) * 0.55, rnd, sk.shade(base, 0.8 + 0.5 * py / 600.0), (-0.3, -0.5, -0.6),
                    cl, puffs=8, flat=0.4, lit=0.5)
    # The broadside: a flash at each port, then smoke rolling out along the gun deck and thinning.
    mid = (len(ports) - 1) / 2.0
    flash_mat = sk.glow("flash", (255, 146, 52), 1.7)
    smoke_mat = sk.fading("gunsmoke", (98, 96, 94))
    guns = []
    for i, (x, _, z) in enumerate(ports):
        fire_at = 10 + int(round(1.3 * abs(i - mid)))
        flash = sk.blob("flash", 1.0, flash_mat, rnd, subdiv=1, squash=(0.5, 1.0, 0.45), jitter=0.3)
        flash.visible_shadow = False
        flash.parent = hull
        light = bpy.data.lights.new("muzzle", "POINT")
        light.color = (1.0, 0.6, 0.25)
        light.shadow_soft_size = 0.2
        lo = bpy.data.objects.new("muzzle", light)
        bpy.context.scene.collection.objects.link(lo)
        lo.parent = hull
        lo.location = (x, -1.9, z)
        puffs = []
        for k in range(4):
            b = sk.blob("smoke", 1.0, smoke_mat, rnd, subdiv=1, jitter=0.22)
            b.visible_shadow = False
            puffs.append((b, rnd.uniform(-0.25, 0.25), rnd.uniform(0.0, 0.6), rnd.uniform(0.75, 1.15), rnd.uniform(0, TAU)))
        guns.append((x, z, fire_at, flash, light, puffs))

    def animate(t):
        f = t * 60.0
        rock(roll=0.9 * wave(t, 2), pitch=0.3 * wave(t, 3, 0.8), heave=0.06 * wave(t, 3, 2.0))
        sea.waves(t, 3)
        for r, ph in far:
            r(roll=1.2 * math.sin(TAU * 2 * t + ph), heave=0.06 * math.sin(TAU * 3 * t + ph))
        for x, z, fire_at, flash, light, puffs in guns:
            age = f - fire_at
            on = 0.0 <= age < 2.0
            flash.hide_render = not on
            flash.location = (x, -1.55, z)
            k = 0.3 if age < 1.0 else 0.2
            flash.scale = (k, k * 1.4, k)
            light.energy = (50.0 if age < 1.0 else 18.0) if on else 0.0
            for b, dx, dz, s, ph in puffs:
                a = (age - 0.5) / 26.0
                if a < 0.0 or a > 1.0:
                    b.hide_render = True
                    continue
                b.hide_render = False
                grow = 1.0 - (1.0 - a) ** 3
                b.location = (x + dx + 0.4 * a, -1.45 - 0.8 * grow - 0.2 * ph / TAU, z + 0.45 * dz * grow + 0.3 * a)
                r = s * (0.16 + 0.34 * grow)
                b.scale = (r * 1.2, r, r * 0.9)
                b.rotation_euler = (ph + a, ph * 0.5 + a * 0.7, ph)
                b["alpha"] = 0.85 * min(1.0, a * 12.0) * (1.0 - a) ** 1.4
    return animate


# ---------------------------------------------------------------- FLEUTE: the harbor at night

FLEUTE_HEADING = 50.0
# The camera on the quay, low by the fluyt's stern quarter, in the ship's own frame (x to the bow, the
# quay on -y), and the point it looks at.
FLEUTE_CAM = (-7.6, -5.9, 1.3)
FLEUTE_AIM = (-2.0, -0.5, 1.45)
FLEUTE_LENS = 29.0
FLEUTE_WATER = 0.75
QUAY_Z = 0.55
WOOD = (92, 64, 40)
WOOD_DARK = (58, 40, 26)
IRON = (34, 32, 30)
FLAME_CORE = (255, 236, 150)
FLAME = (255, 150, 36)
FLAME_TIP = (214, 62, 22)
LAMP = (255, 206, 120)


def ship_point(obj, local):
    """A point of the ship's own frame (as built, before it rocks) in the scene."""
    return obj.matrix_world @ Vector(local)


class Flame:
    """A torch's or lamp's flame: a five-sided spire of glowing facets (a yellow core, orange, red
    tips, as the fire's), rebuilt every frame; its flicker is periodic over the film."""

    def __init__(self, at, height, radius, rnd, mat, light=None, energy=0.0):
        self.at, self.height, self.radius = Vector(at), height, radius
        self.ph = [rnd.uniform(0, TAU) for _ in range(4)]
        self.light, self.energy = light, energy
        self.obj = bpy.data.objects.new("flame", bpy.data.meshes.new("flame"))
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.data.materials.append(mat)
        self.obj.visible_shadow = False

    def build(self, t):
        p = self.ph
        flick = 0.8 + 0.2 * math.sin(TAU * 13 * t + p[0]) * math.sin(TAU * 7 * t + p[1])
        h = self.height * flick
        lean = Vector((0.18 * math.sin(TAU * 11 * t + p[2]), 0.12 * math.sin(TAU * 9 * t + p[3]), 0.0)) * self.height
        sides, rings = 5, 4
        verts, faces, cols = [], [], []
        for k in range(rings):
            s = k / rings
            r = self.radius * (1.0 - s) ** 0.7 * (0.9 + 0.1 * math.sin(TAU * 17 * t + p[k % 4] + k))
            c = self.at + lean * s * s + Vector((0.0, 0.0, h * s))
            for a in range(sides):
                ang = p[0] + k * 0.7 + a * TAU / sides
                verts.append(c + Vector((r * math.cos(ang), r * math.sin(ang), 0.0)))
        verts.append(self.at + lean + Vector((0.0, 0.0, h)))
        for k in range(rings - 1):
            for a in range(sides):
                b = (a + 1) % sides
                faces.append((k * sides + a, k * sides + b, (k + 1) * sides + b, (k + 1) * sides + a))
                cols.append(flame_colour((k + 0.5) / rings))
        top = len(verts) - 1
        for a in range(sides):
            faces.append(((rings - 1) * sides + a, (rings - 1) * sides + (a + 1) % sides, top))
            cols.append(flame_colour(0.95))
        me = self.obj.data
        me.clear_geometry()
        me.from_pydata([tuple(v) for v in verts], [], faces)
        col = me.color_attributes.get("Color") or me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for poly, c in zip(me.polygons, cols):
            poly.use_smooth = False
            for li in poly.loop_indices:
                col.data[li].color = sk.srgb(*c)
        me.update()
        if self.light is not None:
            self.light.energy = self.energy * (0.7 + 0.3 * flick)


def flame_colour(h):
    mix = lambda a, b, u: tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
    return mix(FLAME_CORE, FLAME, h / 0.45) if h < 0.45 else mix(FLAME, FLAME_TIP, min(1.0, (h - 0.45) / 0.55))


def point_light(name, at, colour, energy, radius=0.15):
    data = bpy.data.lights.new(name, "POINT")
    data.color = colour
    data.energy = energy
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(at)
    return data


def crate(name, at, size, turn, rnd, mat):
    """A wooden crate: a box of planks (each face a shade of the wood), battens round its edges."""
    sx, sy, sz = size
    m_verts, faces, cols = [], [], []

    def box(lo, hi, colour):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        b = len(m_verts)
        m_verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            faces.append(tuple(b + i for i in f))
            cols.append(sk.shade(colour, rnd.uniform(0.88, 1.1)))
    box((-sx / 2, -sy / 2, 0), (sx / 2, sy / 2, sz), WOOD)
    e = 0.05 * min(sx, sy, sz) / 0.6
    for x in (-sx / 2 - e, sx / 2 - e):
        for y in (-sy / 2 - e, sy / 2 - e):
            box((x, y, 0), (x + 2 * e, y + 2 * e, sz + e), WOOD_DARK)
    box((-sx / 2 - e, -sy / 2 - e, sz * 0.48), (sx / 2 + e, sy / 2 + e, sz * 0.52), WOOD_DARK)
    obj = sk.vc_mesh(name, [Vector(v) for v in m_verts], faces, cols, mat)
    obj.location = Vector(at)
    obj.rotation_euler = (0, 0, turn)
    return obj


def barrel(name, at, r, h, rnd, mat, lying=False):
    sides, rings = 10, 5
    verts, faces, cols = [], [], []
    for k in range(rings + 1):
        z = h * k / rings
        rr = r * (1.0 + 0.14 * math.sin(math.pi * k / rings))
        for a in range(sides):
            ang = TAU * a / sides
            verts.append(Vector((rr * math.cos(ang), rr * math.sin(ang), z)))
    for k in range(rings):
        for a in range(sides):
            b = (a + 1) % sides
            faces.append((k * sides + a, k * sides + b, (k + 1) * sides + b, (k + 1) * sides + a))
            cols.append(IRON if k in (0, rings - 1) else sk.shade(WOOD, rnd.uniform(0.85, 1.1)))
    faces.append(tuple(rings * sides + a for a in range(sides)))
    cols.append(sk.shade(WOOD_DARK, 1.1))
    obj = sk.vc_mesh(name, verts, faces, cols, mat)
    obj.location = Vector(at)
    if lying:
        obj.rotation_euler = (math.pi / 2, 0, rnd.uniform(0, TAU))
    return obj


def town_mesh(name, meshes, mat, glow_mat, rnd, lit_share=0.35):
    """Buildings of tools/blender/town_buildings.py (each (Mesh, location, turn, scale)) as one dark
    mesh, with a share of their windows lit (a second mesh just in front of each, glowing)."""
    import town_buildings as tb
    verts, faces, cols = [], [], []
    lverts, lfaces, lcols = [], [], []
    for m, at, turn, scale in meshes:
        c, s_ = math.cos(turn), math.sin(turn)
        place_ = lambda v: Vector((at[0] + (v[0] * c - v[1] * s_) * scale, at[1] + (v[0] * s_ + v[1] * c) * scale, at[2] + v[2] * scale))
        base = len(verts)
        verts.extend(place_(v) for v in m.v)
        for f, col in zip(m.f, m.c):
            faces.append(tuple(base + i for i in f))
            cols.append(sk.shade(col, 0.55))
            if col == tb.WINDOW and rnd.random() < lit_share:
                pts = [verts[base + i] for i in f]
                n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
                lb = len(lverts)
                lverts.extend(p + n * 0.02 * scale for p in pts)
                lfaces.append(tuple(range(lb, lb + len(pts))))
                lcols.append(sk.shade(LAMP, rnd.uniform(0.7, 1.0)))
    town = sk.vc_mesh(name, verts, faces, cols, mat)
    lit = sk.vc_mesh(name + "_lit", lverts, lfaces, lcols, glow_mat) if lfaces else None
    return town, lit


def fluyt_rig(hull, rnd, canvas=(206, 198, 184), sailing=None):
    """The fluyt's rig in harbor: three masts, the fore's and the main's square sails furled white on
    their yards, and close over us the mizzen's long lateen yard, its sail hanging from it half brailed.
    sailing, a brace in degrees, sets the square sails and takes the lateen in instead."""
    r = rig.Rig(hull, rnd, spar=(52, 42, 36), dark=(66, 48, 34), rope=(30, 26, 24), canvas=canvas)
    for foot, truck, thick, top, yards in (
            ((3.0, 0, 0.8), (3.0, 0, 8.3), 0.14, 4.6, ((4.2, 1.9, 8.0), (6.6, 1.2, -5.0))),
            ((0.3, 0, 0.6), (0.2, 0, 10.0), 0.17, 5.4, ((5.0, 2.3, 9.0), (7.9, 1.5, -4.0)))):
        at = r.mast(foot, truck, thick)
        r.nest(at(top), 0.42)
        below = None
        for z, half, tilt in yards:
            if sailing is not None:
                b = math.radians(sailing)
                ahead = Vector((math.cos(b), -math.sin(b), 0.0))
                head = r.yard(at(z) + ahead * 0.16, half, sailing, r=0.07)
                below = below or [at(2.3) + ahead * 0.3 + Vector((math.sin(b), math.cos(b), 0.0)) * (half * 1.08 * k) for k in (1, -1)]
                r.sail(head, [p + Vector((0, 0, 0.1)) for p in below], ahead * (0.36 * half), cols=max(6, int(half * 5)), rows=7)
                below = head
                continue
            head = r.yard(at(z) + Vector((0.18, 0, 0)), half, 14.0, tilt)
            r.furled(head[0], head[1], 0.19 if half > 1.7 else 0.14, lumps=9)
            for p in head:
                r.rope(p, at(min(truck[2] - 0.2, z + 1.6)), r=0.014)
        for side in (1, -1):
            r.shrouds([(foot[0] + 0.3 - 0.26 * k, side * 1.3, 1.6) for k in range(5)], at(top - 0.1))
            r.shrouds([at(top) + Vector((0.12 - 0.12 * k, side * 0.38, 0.05)) for k in range(3)], at(truck[2] - 1.2), rungs=16, r=0.012)
    at = r.mast((-3.0, 0, 1.6), (-3.15, 0, 7.6), 0.13)
    r.nest(at(5.3), 0.36, 0.3)
    for side in (1, -1):
        r.shrouds([(-2.8 - 0.2 * k, side * 0.95, 2.45) for k in range(4)], at(5.2), rungs=12, r=0.013)
    fore, peak = Vector((-0.6, -0.42, 3.1)), Vector((-6.6, -0.42, 5.0))
    r.tube([fore, fore.lerp(peak, 0.4), peak], [0.05, 0.12, 0.05], (112, 76, 46))
    if sailing is None:
        swags(r, fore, peak, rnd)
    else:
        r.furled(fore, peak, 0.17, lumps=11)
    for a, c in (((3.0, 0, 7.4), (5.4, 0, 2.9)), ((0.25, 0, 8.9), (3.0, 0, 4.9)), ((0.25, 0, 5.3), (2.9, 0, 2.2)), ((-3.1, 0, 5.4), (0.2, 0, 2.4))):
        r.rope(a, c, r=0.016)
    r.finish(sk.vc_material("rig_wood", rough=0.8), sk.vc_material("rig_rope", rough=0.9), sk.vc_material("canvas", rough=0.95))


def swags(r, fore, aft, rnd, count=6):
    """A lateen sail brailed up: cloth hanging under its yard in deep folds between the brails."""
    verts, faces, cols = [], [], []
    steps, rows = 8, 4
    for i in range(count):
        u0, u1 = i / count, (i + 1) / count
        sag = rnd.uniform(0.45, 0.8) * (1.35 if i in (2, 3) else 1.0)
        base = len(verts)
        for k in range(steps + 1):
            u = k / steps
            top = fore.lerp(aft, u0 + (u1 - u0) * u)
            hang = math.sin(math.pi * u) ** 0.8
            for j in range(rows + 1):
                v = j / rows
                fold = 0.09 * math.sin(math.pi * 3 * u + j) * v
                verts.append(top + Vector((0.0, -0.1 - (0.12 + 0.3 * hang) * math.sin(math.pi * v) - fold, -0.1 - v * (0.12 + sag * hang))))
        for k in range(steps):
            for j in range(rows):
                a = base + k * (rows + 1) + j
                b = a + rows + 1
                for tri in ((a, b, b + 1), (a, b + 1, a + 1)):
                    faces.append(tri)
                    cols.append(sk.shade(r.canvas, rnd.uniform(0.86, 1.08)))
    r.add("cloth", verts, faces, cols)


def lantern(at, size, rnd, mat_iron, mat_glass, energy, colour=(1.0, 0.66, 0.32)):
    """A lantern: a glowing glass box under a little iron roof, and its light."""
    x, y, z = at
    s = size
    sk.cylinder("lantern_base", (x, y, z), (x, y, z + 0.08 * s), 0.32 * s, 0.32 * s, mat_iron, verts=6)
    glass = sk.cylinder("lantern_glass", (x, y, z + 0.08 * s), (x, y, z + 0.75 * s), 0.26 * s, 0.3 * s, mat_glass, verts=6)
    glass.visible_shadow = False
    sk.cylinder("lantern_roof", (x, y, z + 0.75 * s), (x, y, z + 1.1 * s), 0.38 * s, 0.02 * s, mat_iron, verts=6)
    return point_light("lamp", (x, y, z + 0.42 * s), colour, energy, radius=0.2 * s)


def fleute():
    """The fluyt at night in harbor (FLEUTE.SMK): see the module's docstring."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
    import town_buildings as tb
    rnd = random.Random(84)
    sky_hz, sky_top = (44, 56, 82), (26, 34, 56)
    sk.sky(horizon=sky_hz, zenith=sky_top, fill=(0.08, 0.1, 0.17), strength=1.0, band=0.4)
    # A dim moon from behind the town, to the right.
    sk.sun((0.4, 0.75, 0.5), energy=0.5, colour=(0.62, 0.72, 1.0), angle=2.0)
    hd = math.radians(FLEUTE_HEADING)
    turn = Matrix.Rotation(hd, 3, "Z")
    cam = sk.camera(turn @ Vector(FLEUTE_CAM), turn @ Vector(FLEUTE_AIM), FLEUTE_LENS)
    hull = stern_hull("fluyt", FLEUTE_WATER)
    fluyt_rig(hull, random.Random(87))
    rock = place(hull, heading=FLEUTE_HEADING)
    bpy.context.view_layer.update()
    wood = sk.vc_material("wood", rough=0.85)
    plain = lambda name, rgb, rough=0.85: sk.hazed(name, sk.srgb(*rgb), haze=sky_hz, near=40.0, far=600.0, rough=rough)
    wood_m = plain("wood_plain", WOOD)
    dark_m = plain("wood_dark", WOOD_DARK)
    iron_m = plain("iron_plain", IRON, 0.5)
    glass = sk.glow("lamp_glass", LAMP, 1.5)
    fmat = sk.glow_vc("flame", 2.2)
    # The water, dark, a few slow ripples.
    sea = sk.Sea(calm=0.0, amp=0.05, near=30.0, far=600.0, deep=(10, 18, 26), light=(22, 34, 46), haze=sky_hz,
                 rough=0.2, spec=0.3, seed=11)
    # The quay: a deck of planks from the camera to the ship's side, its edge on posts.
    along = Vector((math.cos(hd), math.sin(hd), 0.0))
    out = Vector((math.sin(hd), -math.cos(hd), 0.0))
    edge = 2.35
    planks_v, planks_f, planks_c = [], [], []
    for k in range(-30, 16):
        u0, u1 = k * 0.45, k * 0.45 + 0.43
        b = len(planks_v)
        for u, w_ in ((u0, edge), (u1, edge), (u1, edge + 14.0), (u0, edge + 14.0)):
            planks_v.append(along * u + out * w_ + Vector((0, 0, QUAY_Z)))
        planks_f.append((b, b + 1, b + 2, b + 3))
        planks_c.append(sk.shade((70, 54, 40), rnd.uniform(0.8, 1.15)))
    sk.vc_mesh("quay", planks_v, planks_f, planks_c, wood)
    end = 7.2
    face_v = [along * -14 + out * edge + Vector((0, 0, QUAY_Z)), along * end + out * edge + Vector((0, 0, QUAY_Z)),
              along * end + out * edge + Vector((0, 0, -0.6)), along * -14 + out * edge + Vector((0, 0, -0.6))]
    end_v = [along * end + out * edge + Vector((0, 0, QUAY_Z)), along * end + out * (edge + 14) + Vector((0, 0, QUAY_Z)),
             along * end + out * (edge + 14) + Vector((0, 0, -0.6)), along * end + out * edge + Vector((0, 0, -0.6))]
    sk.vc_mesh("quay_end", end_v, [(0, 1, 2, 3)], [(40, 30, 22)], wood)
    sk.vc_mesh("quay_face", face_v, [(0, 1, 2, 3)], [(40, 30, 22)], wood)
    for k in range(-6, 4):
        p = along * (k * 2.0) + out * (edge + 0.1)
        sk.cylinder("pile", p + Vector((0, 0, -0.8)), p + Vector((0, 0, 0.9)), 0.13, 0.12, dark_m)
    # Its rail along the edge at the left, as the original's.
    for k in range(-6, 1):
        p = along * (k * 0.5 - 4.0) + out * (edge + 0.25)
        sk.cylinder("baluster", p + Vector((0, 0, QUAY_Z)), p + Vector((0, 0, QUAY_Z + 0.42)), 0.05, 0.05, dark_m, verts=6)
    sk.cylinder("rail", along * -7.0 + out * (edge + 0.25) + Vector((0, 0, QUAY_Z + 0.42)), along * -4.0 + out * (edge + 0.25) + Vector((0, 0, QUAY_Z + 0.42)),
                0.06, 0.06, dark_m, verts=6)
    # Crates, barrels and a plank in front, more along the quay.
    q = lambda px, py: sk.on_plane(cam, px, py, QUAY_Z)
    for k, (px, py, w, h, kind) in enumerate([(505, 905, 150, 150, "crate"), (1010, 955, 260, 190, "crate"),
                                             (870, 760, 60, 60, "crate"), (1075, 845, 70, 70, "barrel"),
                                             (330, 880, 90, 80, "crate"), (760, 905, 70, 70, "barrel"),
                                             (1180, 640, 60, 55, "crate"), (1230, 600, 34, 40, "barrel"),
                                             (960, 600, 40, 40, "barrel"), (1110, 560, 30, 28, "crate"),
                                             (560, 640, 40, 40, "barrel")]):
        foot = q(px, py)
        if foot is None:
            continue
        wu = sk.units(cam, foot, w)
        hu = sk.units(cam, foot, h)
        if kind == "crate":
            crate("crate", foot, (wu, wu * 0.9, hu), hd + rnd.uniform(-0.3, 0.3), rnd, wood)
        else:
            barrel("barrel", foot, wu / 2.3, hu, rnd, wood)
    plank_at = q(640, 950)
    if plank_at is not None:
        sk.cylinder("gangplank", plank_at + Vector((0, 0, 0.05)), plank_at + (ship_point(hull, (-2.0, -2.0, 1.2)) - plank_at) * 0.35,
                    0.1, 0.1, wood_m, verts=4)
    # The lamp post at the left with its lantern, close by the stern as the original's, and the torches.
    post = q(66, 800)
    flames = []
    if post is not None:
        top = post + Vector((0, 0, 1.5))
        sk.cylinder("lamp_post", post, top, 0.035, 0.022, iron_m, verts=8)
        lantern(top, 0.22, rnd, iron_m, glass, 60.0)
    for px, py, tall, size, energy in ((1000, 640, 1.0, 0.2, 24.0), (1190, 600, 1.2, 0.18, 20.0)):
        foot = q(px, py)
        if foot is None:
            continue
        top = foot + Vector((0, 0, tall))
        sk.cylinder("torch_post", foot, top, 0.07, 0.06, dark_m, verts=6)
        sk.cylinder("torch_cup", top, top + Vector((0, 0, 0.25)), 0.08, 0.16, iron_m, verts=6)
        light = point_light("torch", top + Vector((0, 0, 0.6)), (1.0, 0.55, 0.22), energy, 0.2)
        flames.append(Flame(top + Vector((0, 0, 0.22)), size * 1.6, size * 0.35, rnd, fmat, light, energy))
    # Another ship moored ahead, the galleon, a light under its stern.
    other = stern_hull("galleon", 0.75)
    galleon_rig(other, random.Random(88), canvas=(206, 198, 184), furled=True)
    rock2 = place(other, along * 15.0 + Vector((0, 0, 0)) - out * 0.4, FLEUTE_HEADING + 4.0)
    point_light("stern_light", other.matrix_world @ Vector((-6.2, -1.2, 3.4)), (1.0, 0.72, 0.42), 90.0, 0.3)
    # The town across the harbor: tall houses, halls and a church tower along the far quay, dark,
    # with lit windows.
    meshes = []
    trnd = random.Random(7)
    x = -70.0
    while x < 120.0:
        kind = trnd.random()
        if kind < 0.6:
            m, w = tb.town_house(trnd), 0.7
        elif kind < 0.8:
            m, w = tb.house(trnd, storeys=3), 1.0
        elif kind < 0.93:
            m, w = tb.hall(trnd), 2.3
        else:
            m, w = tb.tower(trnd), 0.6
        sc = trnd.uniform(3.4, 4.2)
        meshes.append((m, (x, 62.0 + trnd.uniform(-2, 6), 0.4), trnd.choice([0.0, math.pi]) if w < 2 else math.pi / 2, sc))
        x += w * sc + trnd.uniform(0.2, 1.2)
    meshes.append((tb.church(trnd), (-14.0, 90.0, 0.4), 0.0, 5.0))
    town_mat = sk.vc_material("town", rough=0.9, haze=sky_hz, near=30.0, far=400.0)
    town_mesh("town", meshes, town_mat, sk.glow_vc("town_windows", 1.6), rnd)
    far_quay = sk.hazed("far_quay", sk.srgb(40, 34, 30), haze=sky_hz, near=30.0, far=400.0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(25, 75, 0.35))
    fq = bpy.context.active_object
    fq.scale = (260, 30, 1)
    fq.data.materials.append(far_quay)

    def animate(t):
        rock(roll=0.8 * wave(t, 2), pitch=0.2 * wave(t, 1, 0.7), heave=0.04 * wave(t, 2, 1.9))
        rock2(roll=0.6 * wave(t, 2, 2.0), heave=0.03 * wave(t, 2, 0.3))
        sea.waves(t, 2)
        for fl in flames:
            fl.build(t)
    return animate


# ---------------------------------------------------------------- GALEONE: open sea by day, from low

GALEONE_HEADING = 0.0
# The camera low over the water on the galleon's quarter, in its own frame (the bow +x, the camera on
# the +y side, so the bow lies away to the left of the picture and the stern castle to the right, as
# the original's), and the point it looks at.
GALEONE_CAM = (-11.66, 12.4, 0.61)
GALEONE_AIM = (-2.74, 0.73, 3.66)
GALEONE_SUN = (720, 230)
# The cliffs behind (picture points of their skyline, as the original's).
GALEONE_CLIFF_RIGHT = [(860, 840), (900, 760), (940, 700), (990, 690), (1040, 650), (1090, 640), (1130, 610),
                       (1170, 590), (1205, 576), (1240, 600), (1270, 640), (1310, 700)]
GALEONE_CLIFF_LEFT = [(-30, 830), (0, 760), (40, 736), (90, 730), (140, 736), (200, 744), (250, 760), (290, 800),
                      (320, 840)]


def halo(name, at, toward_cam, radius, rgb, strength, falloff=2.0, rings=()):
    """A glare round the sun: a flat disc facing the camera, glowing in its middle and fading to
    nothing at its rim, with faint rings (each (radius share, width share, strength))."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    nt.links.new(coord.outputs["Object"], length.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    inv.use_clamp = True
    nt.links.new(length.outputs["Value"], inv.inputs[1])
    powr = nt.nodes.new("ShaderNodeMath")
    powr.operation = "POWER"
    powr.inputs[1].default_value = falloff
    nt.links.new(inv.outputs[0], powr.inputs[0])
    fac = powr.outputs[0]
    for r, w, k in rings:
        band = nt.nodes.new("ShaderNodeMath")
        band.operation = "SUBTRACT"
        band.inputs[1].default_value = r
        nt.links.new(length.outputs["Value"], band.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        nt.links.new(band.outputs[0], ab.inputs[0])
        sc = nt.nodes.new("ShaderNodeMath")
        sc.operation = "SUBTRACT"
        sc.inputs[0].default_value = 1.0
        sc.use_clamp = True
        nt.links.new(ab.outputs[0], sc.inputs[1])
        sh = nt.nodes.new("ShaderNodeMath")
        sh.operation = "POWER"
        sh.inputs[1].default_value = 1.0 / max(w, 1e-3)
        nt.links.new(sc.outputs[0], sh.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = k
        nt.links.new(sh.outputs[0], mul.inputs[0])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(fac, add.inputs[0])
        nt.links.new(mul.outputs[0], add.inputs[1])
        fac = add.outputs[0]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.srgb(*rgb)
    em.inputs["Strength"].default_value = strength
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    mix_e = nt.nodes.new("ShaderNodeMath")
    mix_e.operation = "MULTIPLY"
    mix_e.inputs[1].default_value = strength
    nt.links.new(fac, mix_e.inputs[0])
    nt.links.new(mix_e.outputs[0], em.inputs["Strength"])
    nt.links.new(clear.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    n = 32
    verts = [Vector((math.cos(TAU * i / n), math.sin(TAU * i / n), 0.0)) for i in range(n)] + [Vector((0, 0, 0))]
    faces = [(i, (i + 1) % n, n) for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(at)
    obj.scale = (radius, radius, radius)
    obj.rotation_euler = Vector(toward_cam).to_track_quat("Z", "Y").to_euler()
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    return obj


class Gull:
    """A gull: a body and two bent wings, beating `beats` times over the film, flying round an ellipse
    in the sky once (or `laps` times) over it, so it is where it started at the end."""

    def __init__(self, centre, radii, size, rnd, mat, beats, laps=1, tilt=0.3):
        self.centre, self.radii, self.size = Vector(centre), radii, size
        self.ph = rnd.uniform(0, TAU)
        self.beats, self.laps, self.tilt = beats, laps, tilt
        self.obj = bpy.data.objects.new("gull", bpy.data.meshes.new("gull"))
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.data.materials.append(mat)
        self.obj.visible_shadow = False

    def build(self, t):
        a = TAU * self.laps * t + self.ph
        rx, ry, rz = self.radii
        pos = self.centre + Vector((rx * math.cos(a), ry * math.sin(a), rz * math.sin(2 * a)))
        heading = math.atan2(ry * math.cos(a), -rx * math.sin(a))
        flap = 0.55 * math.sin(TAU * self.beats * t + self.ph)
        s = self.size
        body = [Vector((0.5, 0, 0)), Vector((-0.5, 0.06, 0)), Vector((-0.5, -0.06, 0)), Vector((0.0, 0, -0.08))]
        verts = [v * s for v in body]
        faces = [(0, 1, 3), (0, 3, 2), (1, 2, 3)]
        for side in (1, -1):
            elbow = Vector((0.05, side * 0.45 * math.cos(flap), 0.45 * math.sin(flap)))
            tip = elbow + Vector((-0.2, side * 0.5 * math.cos(flap * 1.6 - 0.25), 0.5 * math.sin(flap * 1.6 - 0.25)))
            b = len(verts)
            verts += [Vector((0.2, 0, 0)) * s, Vector((-0.15, 0, 0)) * s, elbow * s, tip * s]
            faces += [(b, b + 2, b + 1) if side > 0 else (b, b + 1, b + 2), (b + 1, b + 2, b + 3) if side > 0 else (b + 1, b + 3, b + 2)]
        me = self.obj.data
        me.clear_geometry()
        me.from_pydata([tuple(v) for v in verts], [], faces)
        for p in me.polygons:
            p.use_smooth = False
        me.update()
        self.obj.location = pos
        self.obj.rotation_euler = (self.tilt * math.sin(a), 0.0, heading)


def galleon_rig(hull, rnd, canvas=None, furled=False, brace=28.0):
    """The galleon's four masts, where the original's stand: the fore and the main with a course and a
    topsail each, set and braced so that they turn their faces to the camera on the quarter; the mizzen
    and the one aft of it with their lateens taken in; a boom out over the stern. furled has the square
    sails taken in too, as in harbor, in canvas's colour."""
    r = rig.Rig(hull, rnd, **({"canvas": canvas} if canvas else {}))
    b = math.radians(brace)
    ahead = Vector((math.cos(b), -math.sin(b), 0.0))
    for foot, truck, thick, top, course, topsail in (
            ((1.75, 0, 1.0), (1.45, 0, 9.0), 0.15, 5.1, (4.9, 2.25, 2.2, 2.45), (7.9, 1.45)),
            ((-0.7, 0, 1.0), (-1.05, 0, 10.0), 0.17, 5.6, (5.4, 2.6, 2.3, 2.8), (8.7, 1.65))):
        at = r.mast(foot, truck, thick)
        r.nest(at(top), 0.46)
        r.nest(at(top + 3.35), 0.3, 0.26)
        z, half, low, wide = course
        head = r.yard(at(z) + ahead * 0.2, half, brace, r=0.085)
        z2, half2 = topsail
        head2 = r.yard(at(z2) + ahead * 0.16, half2, brace, r=0.06)
        for p in head2:
            r.rope(p, at(truck[2] - 0.3), r=0.014)
        for side in (1, -1):
            deck = 1.75 if foot[0] > 0 else 1.95
            r.shrouds([(foot[0] + 0.25 - 0.24 * k, side * 1.28, deck) for k in range(5)], at(top - 0.1))
            r.shrouds([at(top) + Vector((0.12 - 0.12 * k, side * 0.42, 0.05)) for k in range(3)], at(top + 3.2), rungs=16, r=0.012)
        if furled:
            r.furled(*head, 0.2)
            r.furled(*head2, 0.14, lumps=7)
            continue
        clew = [at(low) + ahead * 0.35 + Vector((math.sin(b), math.cos(b), 0.0)) * (wide * k) for k in (1, -1)]
        r.sail(head, clew, ahead * 0.95, cols=12, rows=9, roach=0.3)
        r.sail(head2, [p + Vector((0, 0, 0.14)) for p in head], ahead * 0.7, cols=9, rows=8, roach=0.45)
        for p in clew:
            r.rope(p, (foot[0] - 2.2, math.copysign(1.2, p.y), 1.9), sag=0.15, r=0.016)
    for foot, truck, thick, top, fore, peak in (((-2.35, 0, 1.6), (-2.7, 0, 8.3), 0.12, 6.0, (-0.1, 0.32, 4.65), (-4.0, 0.32, 6.3)),
                                                ((-3.95, 0, 2.6), (-4.25, 0, 8.75), 0.11, 6.7, (-1.75, 0.32, 5.0), (-5.6, 0.32, 6.65))):
        at = r.mast(foot, truck, thick)
        r.nest(at(top), 0.36, 0.28)
        r.tube([fore, Vector(fore).lerp(Vector(peak), 0.45), peak], [0.035, 0.07, 0.03], r.dark)
        r.furled(fore, peak, 0.17, lumps=11, tone=1.12)
        for side in (1, -1):
            r.shrouds([(foot[0] + 0.1 - 0.2 * k, side * 0.72, 2.75 if foot[0] > -3 else 3.35) for k in range(4)], at(top - 0.1), rungs=12, r=0.013)
        r.rope(peak, at(truck[2] - 0.2), r=0.012)
    end = (-6.45, 0.0, 3.55)
    r.tube([(-4.6, 0.0, 2.85), end], [0.075, 0.045], r.spar)
    r.rope(end, (-5.6, 0.32, 6.65), r=0.016)
    # The stays forward from each masthead.
    for a, c in (((1.5, 0, 7.9), (4.6, 0, 3.0)), ((1.6, 0, 5.1), (3.6, 0, 2.6)), ((-1.0, 0, 8.7), (1.6, 0, 5.4)),
                 ((-0.85, 0, 5.5), (1.7, 0, 2.2)), ((-2.6, 0, 6.2), (-0.8, 0, 2.6)), ((-4.2, 0, 6.9), (-2.4, 0, 3.6))):
        r.rope(a, c, r=0.016)
    r.finish(sk.vc_material("rig_wood", rough=0.8), sk.vc_material("rig_rope", rough=0.9), sail_glow("sails", 0.45))


def galeone():
    """The galleon by day from low at the water (GALEONE.SMK): see the module's docstring."""
    rnd = random.Random(85)
    sky_hz, sky_top = (150, 186, 222), (104, 144, 200)
    sk.sky(horizon=sky_hz, zenith=sky_top, fill=(0.7, 0.8, 0.95), strength=0.75, band=0.55)
    hd = math.radians(GALEONE_HEADING)
    turn = Matrix.Rotation(hd, 3, "Z")
    cam = sk.camera(turn @ Vector(GALEONE_CAM), turn @ Vector(GALEONE_AIM), 42.2)
    # The sun behind the sails, high: its light comes towards the camera, so the sails glow through
    # and the hull's near side is in its own shade.
    sun_at = sk.at_depth(cam, GALEONE_SUN[0], GALEONE_SUN[1], 3000.0)
    toward = (sun_at - Vector(cam.location)).normalized()
    sk.sun(tuple(toward), energy=3.8, colour=(1.0, 0.95, 0.85), angle=2.0).visible_glossy = False
    disc = sk.ball("sun", sun_at, sk.units(cam, sun_at, 34), rnd, sk.glow_vc("sun", 6.0), lambda c: (255, 250, 236), subdiv=2)
    disc.visible_shadow = False
    halo("glare", sun_at - toward * 50.0, -toward, sk.units(cam, sun_at - toward * 50.0, 330), (255, 250, 232), 1.4,
         falloff=2.2, rings=((0.62, 0.04, 0.12), (0.8, 0.03, 0.08)))
    hull = stern_hull("galleon", 0.5)
    galleon_rig(hull, random.Random(86))
    # The light the sky and the sea throw on the side we see, which the sun is behind.
    sk.sun((-0.55, 0.8, 0.35), energy=1.5, colour=(0.9, 0.95, 1.0), angle=40.0).visible_glossy = False
    rock = place(hull, heading=GALEONE_HEADING)
    # Big teal swells round the camera: the sea's rings start at the camera, so near facets are small.
    sea = sk.Sea(inner=0.6, outer=1600.0, growth=1.08, segments=96, seed=21, calm=2.0, amp=0.4, near=60.0, far=1500.0,
                 deep=(8, 66, 76), light=(30, 132, 136), haze=sky_hz, rough=0.5, spec=0.1)
    sea.obj.location = (cam.location.x, cam.location.y, 0.0)
    sea.trains = [(math.radians(a), wl, sh) for a, wl, sh in ((200.0, 13.0, 1.0), (240.0, 8.0, 0.6), (160.0, 5.5, 0.35), (95.0, 18.0, 0.6))]
    # The cliffs behind, the original's skyline.
    rmat = sk.vc_material("cliff", rough=0.9, haze=sky_hz, near=200.0, far=1600.0)
    sk.ridge("cliff_r", cam, GALEONE_CLIFF_RIGHT, 260.0, rmat, (112, 108, 92), rnd, jitter=0.12)
    sk.ridge("cliff_l", cam, GALEONE_CLIFF_LEFT, 520.0, rmat, (110, 122, 128), rnd, jitter=0.1)
    # Streaks of high cloud.
    cmat = sk.glow_vc("cloud", 1.0)
    for px, py, wpx, k in [(140, 110, 300, 0), (420, 250, 240, 1), (90, 420, 260, 2), (1110, 150, 300, 3),
                           (1160, 430, 220, 4), (520, 60, 220, 5), (300, 560, 240, 6), (980, 540, 200, 7)]:
        c = sk.at_depth(cam, px, py, 2600.0)
        sk.cloud_vc(c, sk.units(cam, c, wpx) * 0.5, random.Random(300 + k), (206, 220, 240), toward, cmat,
                    puffs=6, flat=0.22, lit=0.35)
    # Gulls circling, dark against the bright sky.
    gmat = sk.hazed("gull", sk.srgb(70, 72, 78), haze=sky_hz, near=60.0, far=1500.0, rough=0.9)
    gulls = []
    for px, py, depth, r, beats in ((160, 130, 40.0, (5.0, 3.0, 1.0), 26), (330, 300, 46.0, (4.0, 2.5, 0.8), 30),
                                    (560, 60, 34.0, (3.5, 2.0, 0.6), 22), (900, 200, 52.0, (6.0, 3.5, 1.2), 28)):
        c = sk.at_depth(cam, px, py, depth)
        gulls.append(Gull(c, r, 0.9, rnd, gmat, beats))

    def animate(t):
        rock(roll=3.4 * wave(t, 2, 0.4), pitch=1.6 * wave(t, 2, 2.0), heave=0.16 * wave(t, 2, 1.2) + 0.05 * wave(t, 3, 0.3))
        sea.waves(t, 2)
        for g in gulls:
            g.build(t)
    return animate


# ---------------------------------------------------------------- main

FILMS = {"brigg": (81, brigg), "korvette": (81, korvette), "fregatte": (61, fregatte), "fleute": (81, fleute), "galeone": (101, galeone)}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts = opts_from(argv[1:])
    films = opts.get("films", ",".join(FILMS)).split(",")
    width = int(opts.get("width", 1280))
    samples = int(opts.get("samples", 20))
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    for film in films:
        count, build = FILMS[film]
        sk.reset()
        sk.setup_render(width, width * 3 // 4, samples)
        animate = build()
        os.makedirs(os.path.join(out_dir, film), exist_ok=True)
        for f in range(count):
            if only is not None and f not in only:
                continue
            animate(f / (count - 1))
            sk.render(os.path.join(out_dir, film, "%03d.png" % f))


if __name__ == "__main__":
    main()
