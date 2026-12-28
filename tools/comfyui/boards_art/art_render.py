"""The drawings the original paints into its boards and the port card, rendered again in Blender as
low-poly masters for Grafikk: ny, into OUTDIR (make_art.py lays them into the boards and the card).

    Blender -b -P tools/comfyui/boards_art/art_render.py -- OUTDIR [ID ...]

Everything is the repository's models
(assets/models/buildings/tripo/, assets/models/ships/tripo/, tools/comfyui/icons/) and Blender code,
the battle box's scene kit (tools/comfyui/battle/boards/events_render.py) and the fort builders of
the battle (tools/comfyui/battle/ships/render_fort.py, read through its source as
kontor_ny/fort_render.py does). The battle paper's ships are painted (tools/comfyui/papers_ny).

    kontor_card     the port card's kontor button (PSECT's 57 x 54): the original's three red-roofed
                    houses side by side, built in its own pixels: a tall one between a lower one on the left
                    and a low one on the right, their fronts straight on
    yard_0, yard_1  the port card's yard (PSECT chunk 2, two frames of 54 x 38), built in the frames' own
                    pixels: a patch of sand with the scaffold's posts round the ship, the front ones on
                    slanting feet; frame 0 a hull in frame, round ribs under a thin rail and the great
                    curved stem on the right, frame 1 a plain round-sided hull with a dark stem, her
                    three masts up with one long spar across them (FUN_000d1f90 shows frame 1 while a
                    finished hull waits)
    castle          the fort board's castle (GSECT frame 2, board pixels 8..132 x 24..138), as the
                    original's: a front wall across the board with merlons along its walk, two square
                    towers at its corners with corbelled, crenellated tops and slits, and a stone
                    gable with two windows behind the walk, all in the battle fort's stone; the
                    camera maps it to the board's pixels at four times, so the stock slots and arrows
                    the code draws land on the wall
    factory         the factory board's building (board pixels 36..140 x 44..130), as the original's:
                    a long low stone hall, its gable to the front, with a raised middle, eight windows
                    along it and three in the middle, under the town factories' red tiles, mapped to
                    the board as the castle is
    finance         the finance board's faded picture (423 x 383): a plain open wooden box full of
                    gold at the upper right, gold coins strewn over a table and a stack of them in the
                    middle, as the original's box and coins; make_art.py washes it in
    harbour         the fleet board's faded picture (234 x 398, its lower half): a big ship with bare
                    yards on the right, a smaller one nearly end on in the middle, a timber pier on the
                    left and a low wooded shore; make_art.py washes it in

BOARDS_SAMPLES overrides the samples for a quick look.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/battle/boards"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/battle/ships"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/book_ny"))
import build as B  # noqa: E402
import build_battle as BB  # noqa: E402
import build_front as FR  # noqa: E402
import events_render as E  # noqa: E402
import kit as K  # noqa: E402
import book_render as BR  # noqa: E402

# The battle fort's builders and stone, without the call at its end that renders the battle's sheet.
FORT_PY = os.path.join(ROOT, "tools/comfyui/battle/ships/render_fort.py")
_body, _tail = open(FORT_PY).read().rsplit("\nmain()", 1)
assert _tail.strip() == "", "render_fort.py no longer ends with main()"
F = {"__file__": FORT_PY, "__name__": "render_fort"}
exec(compile(_body, FORT_PY, "exec"), F)

GLOBE = "tools/comfyui/icons/commands/models/globe.glb"
GALLEON = "assets/models/ships/tripo/galleon.glb"

# The town factories' light (tools/blender/factory_sprite.py, the goods' sky): the sun from the right
# and a little behind; the front-on drawings take the boards' light, from the front left and above.
FACTORY_SUN = (80, 50)
FRONT_SUN = (-140, 42)


def samples(n):
    return int(os.environ.get("BOARDS_SAMPLES", n))


def collector():
    """render_fort's builders add their pieces to a frame; this one only keeps them."""
    class Parts:
        def __init__(self):
            self.parts = []

        def add(self, obj):
            self.parts.append(obj)
            return obj
    return Parts()


def plain_world(strength=0.6, colour="b8ccdc"):
    BR.world(colour, strength)


def render(out, n, transparent=True, width=None, height=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples(n)
    sc.cycles.use_denoising = True
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "Standard"
    if width:
        sc.render.resolution_x, sc.render.resolution_y = int(width), int(height)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)


def board_camera(box, ground_y, ppu, elev, centre_x=0.0, scale=4):
    """An orthographic camera along +y, elev degrees down, that maps the world to a board's pixels:
    the picture is box (x0, y0, x1, y1, board pixels) at scale times; world x 0 is board x centre (the
    box's middle unless given), one world unit is ppu board pixels, and a point on the ground at the
    front (y = 0, z = 0) is at board y ground_y. A point (x, y, z) lands at board
    (mid + x ppu, ground_y - (y sin e + z cos e) ppu)."""
    x0, y0, x1, y1 = box
    e = math.radians(elev)
    look = Vector((0, math.cos(e), -math.sin(e)))
    up = Vector((0, math.sin(e), math.cos(e)))
    w, h = (x1 - x0) / ppu, (y1 - y0) / ppu
    cx = ((x0 + x1) / 2 - (centre_x if centre_x else (x0 + x1) / 2)) / ppu
    cv = (ground_y - (y0 + y1) / 2) / ppu
    sc = bpy.context.scene
    sc.render.resolution_x = int(round((x1 - x0) * scale))
    sc.render.resolution_y = int(round((y1 - y0) * scale))
    d = bpy.data.cameras.new("cam")
    d.type = "ORTHO"
    d.ortho_scale = max(w, h)
    d.clip_end = 1000
    o = bpy.data.objects.new("cam", d)
    sc.collection.objects.link(o)
    o.location = Vector((cx, 0, 0)) + up * cv - look * 200
    o.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    return o


def joined(path, rot_z=0.0):
    """A GLB's meshes as one object, turned rot_z degrees, its foot's middle at the origin."""
    objs = BR.import_glb(path)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    if rot_z:
        o.data.transform(Matrix.Rotation(math.radians(rot_z), 4, "Z"))
    lo, hi = BR.bounds([o])
    o.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    return o


def grade_colours(objs, rules):
    """The objects' vertex colours (the Tripo buildings and hulls are vertex coloured) recoloured by
    hue, in sRGB: each rule (a hue range in degrees, a saturation floor or ceiling, then a target hue,
    a saturation factor and addend and a value factor) moves the colours whose hue and saturation fall
    in it; the rest keep theirs. The kontor's pale green-grey walls and pink roof become the original's
    stone and tile red this way."""
    import numpy as np
    for o in objs:
        attr = o.data.color_attributes.get("Color")
        if attr is None:
            continue
        n = len(attr.data)
        lin = np.empty(n * 4, np.float32)
        attr.data.foreach_get("color", lin)
        lin = lin.reshape(-1, 4)
        rgb = np.where(lin[:, :3] <= 0.0031308, lin[:, :3] * 12.92, 1.055 * np.power(np.maximum(lin[:, :3], 0), 1 / 2.4) - 0.055)
        mx, mn = rgb.max(1), rgb.min(1)
        v = mx
        s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
        r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
        d = np.maximum(mx - mn, 1e-6)
        h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
        h = np.where(mx - mn < 1e-6, 0, h)
        done = np.zeros(n, bool)
        for rule in rules:
            lo_h, hi_h = rule["hue"]
            inside = ((h >= lo_h) & (h <= hi_h)) if lo_h <= hi_h else ((h >= lo_h) | (h <= hi_h))
            sel = inside & (s >= rule.get("min_sat", 0.0)) & (s <= rule.get("max_sat", 1.0)) & \
                (v >= rule.get("min_val", 0.0)) & ~done
            if not sel.any():
                continue
            done |= sel
            nh = np.full(sel.sum(), rule["to"] / 360.0)
            ns = np.clip(s[sel] * rule.get("sat_k", 1.0) + rule.get("sat_add", 0.0), 0, 1)
            nv = np.clip(v[sel] * rule.get("val", 1.0), 0, 1)
            rgb[sel] = _hsv_to_rgb(nh, ns, nv)
        lin[:, :3] = np.where(rgb <= 0.04045, rgb / 12.92, np.power((rgb + 0.055) / 1.055, 2.4))
        attr.data.foreach_set("color", lin.reshape(-1))


def _hsv_to_rgb(h, s, v):
    import numpy as np
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], 1).astype(np.float32)


def factory_light(sky=0.6, sun=FACTORY_SUN, energy=4.0):
    plain_world(sky)
    BR.sun(sun[0], sun[1], energy)


# --- The port card -------------------------------------------------------------------------------

CARD_KONTOR = (57, 54)


def kontor_card(out):
    """PSECT's kontor in its own pixels: three houses side by side with their fronts straight on. The tall one in the
    middle, its gable to us and its red roof falling to the left, three rows of two windows; the lower one at the left
    with its roof falling the same way; and at the right a low one under a roof that falls towards us."""
    stone = B.mat("card_stone", "8d7a64", 0.9, col2="7c6a55", tex="noise", scale=0.5)
    shade = B.mat("card_shade", "735a43", 0.9, col2="644d39", tex="noise", scale=0.5)
    dark, slit, glass, sill = FR.P("4e3f28", 0.9), FR.P("2c2218", 0.8), FR.P("465024", 0.4), FR.P("a8957a", 0.8)
    parts = []
    add = lambda points, material, z, depth=0.6, bevel=0.0: parts.append(FR.flat(points, depth, material, z, bevel, "part"))

    def tiled(corner, along, down, rows, colours, z):
        """A roof's slope from one corner, its courses of tiles running along and laid one over the other down it."""
        corner, along, down = Vector(corner), Vector(along), Vector(down)
        for k in range(rows):
            a, b = corner + down * (k / rows), corner + down * ((k + 1.0) / rows)
            verts = [(p.x, -p.y, z + h) for p, h in ((a, 0.1), (a + along, 0.1), (b + along, 0.5), (b, 0.5), (b + along, -0.4), (b, -0.4))]
            parts.append(FR.mesh(verts, [(0, 1, 2, 3), (3, 2, 4, 5)], [colours[k % len(colours)]], lambda i, c: 0, "tiles"))

    def window(x, y, w=3.4, h=3.8, z=5.6):
        add([(x - 0.4, y - 0.4), (x + w + 0.4, y - 0.4), (x + w + 0.4, y + h + 0.4), (x - 0.4, y + h + 0.4)], dark, z, 0.1)
        add([(x, y), (x + w, y), (x + w, y + h * 0.55), (x, y + h * 0.55)], slit, z + 0.1, 0.1)
        add([(x, y + h * 0.65), (x + w, y + h * 0.65), (x + w, y + h), (x, y + h)], glass, z + 0.1, 0.1)
        add([(x - 0.7, y + h + 0.4), (x + w + 0.7, y + h + 0.4), (x + w + 0.7, y + h + 1.0), (x - 0.7, y + h + 1.0)], sill, z, 0.5)

    red, deep = [FR.P(c, 0.7) for c in ("9c3626", "8a2c1c", "943020")], FR.P("6a1e22", 0.7)
    rose = [FR.P(c, 0.7) for c in ("b03c40", "a13336")]
    # The wing at the right.
    add([(40.0, 33.0), (52.4, 33.0), (52.4, 46.0), (40.0, 46.0)], stone, 4.8)
    add([(46.6, 33.0), (52.4, 33.0), (52.4, 46.0), (47.6, 46.0)], shade, 4.9)
    for x in (42.0, 47.0):
        window(x, 36.4, 2.8, 3.4)
    for k in range(4):
        y0, y1 = 25.0 + 2.2 * k, 25.0 + 2.2 * (k + 1)
        right = lambda y: 47.0 + (y - 25.0) * 0.72
        verts = [(40.0, -y0, 5.8), (right(y0), -y0, 5.8), (right(y1), -y1, 6.2), (40.0, -y1, 6.2), (right(y1), -y1, 5.4), (40.0, -y1, 5.4)]
        parts.append(FR.mesh(verts, [(0, 1, 2, 3), (3, 2, 4, 5)], [rose[k % 2]], lambda i, c: 0, "tiles"))
    add([(40.0, 33.6), (53.2, 33.6), (53.2, 34.6), (40.0, 34.6)], deep, 5.6)
    # The house at the left: its side in the shade, its front and its roof.
    add([(3.8, 25.0), (9.6, 33.6), (11.4, 34.0), (11.4, 46.0), (9.0, 45.4), (4.4, 38.4)], dark, 4.6)
    add([(11.0, 33.0), (21.6, 26.0), (21.6, 46.0), (11.0, 46.0)], stone, 4.9)
    for x in (12.4, 17.2):
        window(x, 36.8, 2.8, 3.4)
    tiled((15.4, 16.2), (6.8, 9.6), (-13.0, 8.0), 6, red, 6.0)
    add([(1.8, 24.2), (2.9, 23.4), (9.9, 33.4), (8.6, 34.4)], deep, 6.2)
    # The tall house: its side, its front, and the roof's two slopes, the right one seen nearly from its edge.
    add([(15.2, 10.0), (24.4, 21.0), (24.4, 48.8), (21.2, 47.8), (21.2, 25.6), (15.2, 17.0)], dark, 5.0)
    add([(24.0, 22.0), (32.0, 13.6), (40.8, 20.8), (40.8, 48.8), (24.0, 48.8)], stone, 5.2)
    add([(33.0, 14.6), (40.8, 20.8), (40.8, 48.8), (34.0, 48.8)], shade, 5.35, 0.5)
    for x in (27.0, 34.4):
        for y in (22.8, 30.2, 37.6):
            window(x, y, z=6.0)
    tiled((22.6, 1.2), (9.2, 12.2), (-8.6, 8.8), 7, red, 6.6)
    add([(22.2, 1.0), (24.2, 1.4), (42.2, 20.4), (41.6, 22.4), (40.0, 21.8), (31.4, 13.6)], deep, 6.9, 0.5, 0.1)
    add([(13.6, 10.6), (14.5, 9.6), (23.6, 21.8), (22.8, 22.8)], deep, 6.9)
    w, h = CARD_KONTOR
    for o in parts:
        o.data.transform(Matrix.Translation(Vector((-w / 2, h / 2, 0))))
    plain_world(0.6)
    BR.sun(-45, 45, 4.0)
    BR.ortho_top(w, h)
    render(out, 64, width=w * 8, height=h * 8)


# --- The port card's yard ------------------------------------------------------------------------

# Built in the frames' own pixels (54 x 38, x right, y down) after PSECT's two pictures. The ground meets the
# camera's middle ray at the row YARD_FOOT and is seen YARD_ELEV degrees from above; every part stands at a depth
# (away from us), so the light and the shadows are true.
YARD_ELEV, YARD_FOOT = 24.0, 31.0


def yard_depth(y):
    """The depth of the ground's point at the pixel row y."""
    return (YARD_FOOT - y) / math.sin(math.radians(YARD_ELEV))


def yard_at(x, y, depth):
    """The point at a frame pixel, that deep in the picture."""
    e = math.radians(YARD_ELEV)
    return Vector((x, depth, ((YARD_FOOT - y) - depth * math.sin(e)) / math.cos(e)))


def yard_ground(x, y):
    return Vector((x, yard_depth(y), 0))


def along(points, n):
    """n + 1 points evenly along the smooth line through points (each a tuple of numbers)."""
    p = [Vector(q) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(n + 1):
        t = (len(points) - 1) * i / n
        k = min(int(t), len(points) - 2)
        t -= k
        a, b, c, d = p[k:k + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def sheet_of(rows, mats, pick, name):
    """A sheet of facets through rows of points."""
    m = len(rows[0])
    faces = [(k * m + q, (k + 1) * m + q, (k + 1) * m + q + 1, k * m + q + 1) for k in range(len(rows) - 1) for q in range(m - 1)]
    return FR.mesh([tuple(v) for row in rows for v in row], faces, mats, lambda i, c: pick(i // (m - 1), i % (m - 1)), name)


def yard_post(x, foot, top, material, r=0.85, prop=None):
    """A square post that stands at the frame pixel (x, foot) and reaches up to the row top; prop: the row where
    its slanting foot leaves it and the pixel where that meets the ground."""
    p = yard_ground(x, foot)
    head = yard_at(x, top, p.y)
    B.cyl(r, head.z, at=(p.x, p.y, head.z / 2), material=material, segs=4, rot=(0, 0, 32), name="post")
    if prop:
        row, fx, fy = prop
        low = yard_ground(fx, fy)
        B.tube([tuple(yard_at(x, row, p.y)), tuple(low + Vector((0, 0, 0.3)))], r * 0.95, material, segs=4, name="prop")


def keel_depth(line, x):
    """The depth of a keel that lies on the ground along the pixels of line, at x."""
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        if x <= x1:
            return yard_depth(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return yard_depth(line[-1][1])


def hull_in_frame():
    """Frame 0's ship: the keel, her bottom planked aft, sweeping up into the great curved stem; round ribs, the
    near ones bellying to the left and the far ones to the right, under one thin rail."""
    brown, dark, black, far, inner = E.col("754619", 0.75), E.col("523512", 0.8), E.col("33220f", 0.85), E.col("76552a", 0.8), E.col("94703a", 0.85)
    low = [(12.0, 23.4), (18.0, 24.8), (24.0, 27.0), (31.0, 30.4), (37.0, 32.2), (43.0, 31.6), (49.0, 27.0), (52.2, 20.4), (52.8, 14.0)]
    up = [(12.0, 17.6), (18.0, 21.0), (24.0, 24.4), (31.0, 27.8), (37.0, 29.7), (40.4, 27.6), (44.2, 23.8), (46.8, 19.4), (47.7, 14.0)]
    # Aft of the forefoot the keel lies on the ground; the stem stands over it at its own depth, coming towards us.
    n, foot = 24, yard_depth(32.2)
    lows, ups = along(low, n), along(up, n)
    near, away = [], []
    for a, b in zip(lows, ups):
        d = yard_depth(a.y) if a.x < 37 else foot
        mid = a.lerp(b, 0.36)
        near.append([yard_at(a.x, a.y, d), yard_at(mid.x, mid.y, d - 1.5), yard_at(b.x, b.y, d - 0.7)])
        away.append([yard_at(b.x, b.y, d - 0.7), yard_at(b.x, b.y, d + 1.6), yard_at(a.x, a.y, d + 1.6)])
    sheet_of(near, [brown, dark, black], lambda k, q: (2 if q == 0 else 0) if k >= 14 else (1 if q else 2), "stem")
    sheet_of(away, [dark], lambda k, q: 0, "stem_back")
    for ends in (0, n):
        FR.mesh([tuple(v) for v in near[ends] + away[ends][1:]], [(0, 1, 2, 3, 4)], [dark], lambda i, c: 0, "end")
    deep = lambda x: keel_depth([p for p in low if p[0] <= 37], x)
    rail = along([(12.0, 13.0), (22.0, 12.7), (32.0, 12.9), (44.0, 14.2)], 12)
    for ribs, r, material, bend in ((
            # far side, from the farthest: they show through between the near ones
            [[(20.4, 13.8), (19.8, 17.4), (17.0, 21.6)], [(24.0, 13.8), (23.3, 18.2), (19.6, 23.0)], [(27.8, 13.8), (27.0, 18.8), (22.4, 24.4)],
             [(31.4, 13.8), (30.4, 19.4), (25.6, 26.0)], [(35.6, 14.0), (34.4, 20.0), (29.2, 27.6)]], 0.55, far, 7.0), (
            [[(39.6, 13.9), (38.9, 18.6), (36.6, 23.6), (32.6, 28.8)], [(43.2, 14.2), (42.4, 18.6), (40.6, 24.0), (37.2, 30.4)]], 0.62, dark, 4.0), (
            [[(17.2, 13.4), (17.9, 18.4), (20.2, 22.6), (24.4, 26.2)], [(24.4, 13.2), (24.6, 19.6), (26.4, 24.4), (29.8, 28.4)],
             [(32.4, 13.2), (31.9, 19.8), (32.4, 24.8), (34.0, 29.8)]], 0.78, dark, -5.0)):
        for rib in ribs:
            d = deep(rib[-1][0])
            pts = along(rib, 9)
            B.tube([tuple(yard_at(p.x, p.y, d + bend * math.sin(math.pi / 2 * (1 - k / 9)))) for k, p in enumerate(pts)], r, material, segs=4, name="rib")
    for way, material, w, lift in ((-5.0, dark, 0.95, 0.0), (6.0, inner, 0.6, -0.7)):
        B.tube([tuple(yard_at(p.x, p.y + lift, deep(min(p.x, 37)) + way * (1 - max(0.0, (p.x - 34) / 11)))) for p in rail], w, material, segs=4, name="rail")


def hull_whole():
    """Frame 1's ship: a plain round-sided hull with a dark curved stem, three masts, one long spar across them, the
    gaff aft and the bowsprit with its stay."""
    brown, light, dark, black = E.col("74451a", 0.7), E.col("7f4e20", 0.7), E.col("4e3310", 0.8), E.col("22180d", 0.85)
    spar, pale = E.col("3a2716", 0.75), E.col("8c7040", 0.8)
    rail = [(8.2, 15.2), (10.8, 17.2), (16.0, 18.0), (24.0, 19.0), (30.0, 20.0), (34.4, 21.4), (38.0, 22.6)]
    keel = [(9.4, 20.8), (12.0, 24.4), (16.6, 27.6), (21.0, 29.8), (25.6, 31.2), (30.0, 32.0), (34.8, 32.4)]
    n, m = 16, 6
    tops, feet = along(rail, n), along(keel, n)
    rows = []
    for k, (a, b) in enumerate(zip(tops, feet)):
        d = yard_depth(b.y)
        belly = 5.2 * math.sin(math.pi * min(1.0, 0.16 + 0.9 * k / n)) ** 0.7 if k < n else 0.0
        row = []
        for q in range(m + 1):
            u = q / m
            p = a.lerp(b, u)
            row.append(yard_at(p.x, p.y, d - belly * (0.72 + 0.28 * math.sin(math.pi * min(1, u * 1.4))) * (1 - u ** 3.0)))
        rows.append(row)
    sheet_of(rows, [dark, brown, light, black], lambda k, q: 0 if q in (0, m - 1) else 3 if q == m else 1 + q % 2, "side")
    # The far side's bulwark and the deck between them.
    back = [[yard_at(a.x + 0.6, a.y - 1.7 * (1 - k / n) ** 0.4, yard_depth(b.y) + 6.0 * (1 - k / n) ** 0.5), yard_at(a.x + 0.4, a.y + 0.6, yard_depth(b.y) + 6.0 * (1 - k / n) ** 0.5),
             yard_at(a.x, a.y + 0.7, rows[k][0].y)] for k, (a, b) in enumerate(zip(tops, feet))]
    sheet_of(back, [dark, light], lambda k, q: q, "deck")
    B.tube([tuple(row[0]) for row in rows], 0.42, dark, segs=4, name="rail")
    stem = along([(38.4, 22.2), (38.0, 26.6), (36.2, 31.0), (33.8, 33.9)], 8)
    d = yard_depth(33.0)
    B.tube([tuple(yard_at(p.x, p.y, d)) for p in stem], 0.8, black, segs=4, name="stem")
    deep = lambda x: keel_depth(keel, x)
    for x, foot, r, material in ((11.6, 17.4, 0.62, pale), (17.4, 18.4, 0.6, spar), (31.6, 20.6, 0.66, spar)):
        B.tube([tuple(yard_at(x, foot + 1.5, deep(x) + 1)), tuple(yard_at(x, -1.5, deep(x) + 1))], r, material, segs=6, name="mast")
    line = lambda a, b, da, db, r, material: B.tube([tuple(yard_at(a[0], a[1], da)), tuple(yard_at(b[0], b[1], db))], r, material, segs=5, name="spar")
    line((6.4, 6.4), (41.0, 6.4), deep(11), deep(31), 0.55, pale)
    line((4.2, 15.0), (17.2, 1.8), deep(9), deep(17), 0.5, pale)
    line((36.4, 21.8), (53.4, 16.6), d, d - 7, 0.62, spar)
    line((53.4, 16.6), (41.6, 0.0), d - 7, d, 0.2, E.col("e6d29a", 0.9))


def yard_scene(frame):
    """The slip at the yard: a patch of sand, the ship on it with her bow coming towards us from the right, and the
    scaffold's posts round her, the front ones on slanting feet, as in the original's two frames:
    the hull in frame (0), or whole, her masts up and bare of sails (1)."""
    rnd = random.Random(7)
    sand, sand_dark = E.col("e0bc80", 0.95), E.col("dab478", 0.95)
    cx, cy, rx, ry = ((33.0, 30.6, 20.0, 5.6) if frame == 0 else (27.5, 31.6, 26.0, 6.2))
    n = 26
    centre = yard_ground(cx, cy)
    deep = ry / math.sin(math.radians(YARD_ELEV))
    verts = [(centre.x, centre.y, 0.1)]
    for rr in (0.36, 0.7, 1.0):
        for k in range(n):
            a = 2 * math.pi * k / n
            r = rr * (1 + rnd.uniform(-0.07, 0.07))
            verts.append((centre.x + rx * r * math.cos(a), centre.y + deep * r * math.sin(a), rnd.uniform(0, 0.1) if rr < 1 else 0.0))
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    for ring in (0, 1):
        for k in range(n):
            a, b = 1 + ring * n + k, 1 + ring * n + (k + 1) % n
            faces += [(a, a + n, b + n), (a, b + n, b)]
    tint = [int(rnd.random() < 0.3) for _f in faces]
    ground = FR.mesh(verts, faces, [sand, sand_dark], lambda i, c: tint[i], "sand")
    post, shade, grey = E.col("b8965a", 0.85), E.col("8c7040", 0.85), E.col("7c6a44", 0.85)
    if frame == 0:
        hull_in_frame()
        for x, top, foot, prop, material in ((2.6, 8.0, 22.4, (17.6, 0.6, 22.8), shade), (4.9, 7.6, 24.0, (18.2, 1.4, 26.0), post),
                                             (7.4, 6.8, 26.0, (20.0, 3.0, 28.4), shade), (10.2, 6.0, 28.0, (22.0, 5.4, 31.0), post),
                                             (14.4, 5.0, 33.6, (25.0, 9.4, 35.0), shade)):
            yard_post(x, foot, top, material, 1.5 if x > 14 else 1.0, prop)
        for x, top in ((21.6, 8.2), (24.6, 8.2), (27.0, 8.0), (30.4, 7.2), (34.4, 7.0), (40.2, 7.2), (46.4, 6.0)):
            yard_post(x, 21.0 if x < 45 else 23.4, top, shade if x in (21.6, 27.0, 34.4) else post, 1.35 if x > 45 else 0.8)
    else:
        hull_whole()
        for x, top, foot, prop, material in ((1.9, 16.4, 27.2, (24.0, 0.4, 28.2), shade), (4.2, 16.6, 28.0, (24.6, 2.4, 29.4), grey), (7.0, 17.0, 29.4, (26.0, 5.0, 31.2), shade),
                                             (10.0, 17.6, 30.6, (27.4, 7.8, 32.6), grey), (13.8, 18.6, 32.0, (28.6, 11.4, 34.2), shade),
                                             (18.2, 16.2, 34.6, (30.6, 15.8, 36.6), grey), (24.2, 16.4, 36.6, None, shade)):
            yard_post(x, foot, top, material, 1.0 if x > 14 else 0.8, prop)
        for x, top, foot in ((14.4, 16.2, 22.6), (21.6, 16.2, 24.4), (28.9, 16.4, 26.0), (34.4, 16.6, 27.4), (39.6, 16.8, 30.4)):
            yard_post(x, foot, top, grey if x in (14.4, 28.9) else shade, 0.8)
    return ground


def yard_camera():
    """One camera for both frames, framing the original's 54 x 38 at eight times."""
    e = math.radians(YARD_ELEV)
    look = Vector((0, math.cos(e), -math.sin(e)))
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 54 * 8, 38 * 8
    d = bpy.data.cameras.new("cam")
    d.type = "ORTHO"
    d.ortho_scale = 54.0
    d.clip_end = 1000
    o = bpy.data.objects.new("cam", d)
    sc.collection.objects.link(o)
    o.location = Vector((27.0, 0, 0)) + Vector((0, math.sin(e), math.cos(e))) * (YARD_FOOT - 19.0) - look * 200
    o.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    sc.camera = o


def yard(out, frame):
    """The frame, then the same without its sand (OUT with _body: what stands on it, for its line)."""
    ground = yard_scene(frame)
    factory_light(sun=FRONT_SUN)
    yard_camera()
    render(out, 96)
    ground.hide_render = True
    render(out[:-4] + "_body.png", 96)


# --- The boards ----------------------------------------------------------------------------------

CASTLE_BOX = (8, 24, 132, 138)  # board pixels the castle picture covers
CASTLE_PPU = 20.0               # board pixels per world unit
CASTLE_GROUND = 134             # board y of the wall's foot
CASTLE_ELEV = 10.0


def fine_stone(rgb, scale):
    """The battle fort's brick-coursed stone (render_fort.mat) with its courses scale times finer."""
    m = F["mat"](rgb, bricks=True)
    for node in m.node_tree.nodes:
        if node.type == "TEX_BRICK":
            node.inputs["Scale"].default_value = scale
    return m


def board_height(ground, ppu, elev):
    """For a board camera (board_camera's ground_y, ppu, elev): the world height at which a point
    depth units behind the front stands at board y."""
    e = math.radians(elev)
    return lambda y, depth=0.0: ((ground - y) / ppu - depth * math.sin(e)) / math.cos(e)


def stone_prism(fr, length, width, height, material, at):
    """render_fort.prism_roof turned with its ridge running back (its gable to the front), all of
    one material (the coursed stone, which prism_roof's own colour cannot carry)."""
    o = F["prism_roof"](fr, length, width, height, F["STONE"], at, yaw=math.pi / 2)
    o.data.materials.clear()
    o.data.materials.append(material)
    return o


def castle(out):
    """The fort board's castle as the original's (GSECT frame 2), all of coursed stone, in board
    pixels / CASTLE_PPU: the front wall from x 12 to 128, its walk at y 68 with a row of merlons to 62
    between the towers; two square towers 28 across at its corners, a little proud of it, up to y 43,
    with a corbelled band under three merlons a face to y 36 and two slits; behind the walk a stone
    gable from x 45 to 95 peaking at y 44, with two windows. The stock slots (25..117 x 83..120) and
    the arrows over and under them are laid on the wall by the board."""
    fr = collector()
    stone = F["STONE"]
    fine_stone(stone, 2.2)
    p = CASTLE_PPU
    z = board_height(CASTLE_GROUND, p, CASTLE_ELEV)
    xw = lambda x: (x - 70) / p
    thick = 0.9
    # The wall, its plinth and the merlons of its walk between the towers.
    F["box"](fr, (xw(128) - xw(12), thick, z(68)), stone, (0, thick / 2, 0), bricks=True)
    F["box"](fr, (xw(128) - xw(12) + 0.12, thick + 0.12, 0.42), stone, (0, thick / 2, 0), bricks=True)
    merlon_h = z(62) - z(68)
    n = 17
    for i in range(0, n, 2):
        x = xw(40) + (xw(100) - xw(40)) * (i + 0.5) / n
        F["box"](fr, ((xw(100) - xw(40)) / n, 0.3, merlon_h), stone, (x, 0.15, z(68)), bricks=True)
    # The towers: square, their fronts a little before the wall's, a corbelled band at the top and a
    # ring of merlons on it (three a face, the corners shared), two slits in the front.
    half = 14.0 / p
    band = half * 1.1
    mw = 0.27
    for cx in (26, 114):
        at = (xw(cx), half - 0.08)
        top = z(43)
        # The shaft stops inside the band: a face of one level with the band's top shades it black.
        F["box"](fr, (2 * half, 2 * half, z(50) + 0.05), stone, (at[0], at[1], 0), bricks=True)
        F["box"](fr, (2 * band, 2 * band, z(43) - z(50)), stone, (at[0], at[1], z(50)), bricks=True)
        F["box"](fr, (2 * band + 0.06, 2 * band + 0.06, 0.08), stone, (at[0], at[1], z(50) - 0.08))
        edge = band - mw / 2
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if i == 0 and j == 0:
                    continue
                F["box"](fr, (mw, mw, z(36) - z(43)), stone, (at[0] + i * edge, at[1] + j * edge, top), bricks=True)
        for dx in (-0.22, 0.22):
            F["box"](fr, (0.1, 0.05, z(56) - z(70)), F["CHAR"], (at[0] + dx, at[1] - half - 0.01, z(70)), 0)
    # The gable behind the walk: a block of a shade darker stone (so the walk's merlons stand out
    # against it, as the original's do) and its pointed end to the front, which stands 0.08 before
    # the block (prism_roof's eaves), with two windows on it.
    hx0, hx1 = xw(45), xw(95)
    depth, back = 2.2, 2.3
    front = back - depth / 2
    gable_stone = tuple(int(c * 0.84) for c in stone)
    gable_mat = fine_stone(gable_stone, 2.2)
    eave = z(64, front)
    F["box"](fr, (hx1 - hx0, depth, eave), gable_stone, (0, back, 0), bricks=True)
    stone_prism(fr, depth, hx1 - hx0 - 0.2, z(44, front) - eave, gable_mat, (0, back, eave))
    for dx in (-0.18, 0.18):
        F["box"](fr, (0.11, 0.05, z(53, front) - z(61, front)), F["CHAR"], (dx, front - 0.12, z(61, front)), 0)
    plain_world(0.6)
    BR.sun(FRONT_SUN[0], FRONT_SUN[1], 4.0)
    board_camera(CASTLE_BOX, CASTLE_GROUND, CASTLE_PPU, CASTLE_ELEV, centre_x=70)
    render(out, 96)


FACTORY_BOX = (30, 34, 146, 130)
FACTORY_GROUND = 125
FACTORY_ELEV = 8.0
FACTORY_PPU = 20.0
# The original's warm grey stone (its building is a shade warmer and lighter than the castle's).
FACTORY_STONE = (132, 124, 108)
# The original's windows down the hall (board x of their middles, two, three and three) and in its
# raised middle (three).
FACTORY_WINDOWS = [59, 67, 78, 86, 94, 105, 113, 121]
FACTORY_LANTERN_WINDOWS = [78, 86.5, 95]


def factory(out):
    """The factory board's building as the original's: a long low hall of stone across the board
    (x 44 to 130, standing on y 125), its gable to the front pitched low from y 79 at its ends, and
    a raised middle (x 72 to 102) with its own gable peaking at y 54, under the town factories' red
    tiles. Eight windows along the hall at y 77..84 (two, three and three, as the original's) and
    three in the raised middle at y 63..70; the board lays its wood for the goods over the hall's
    front below them (50..125 x 90..119)."""
    fr = collector()
    stone = FACTORY_STONE
    mat = fine_stone(stone, 2.2)
    p = FACTORY_PPU
    z = board_height(FACTORY_GROUND, p, FACTORY_ELEV)
    mid = 87.0
    xw = lambda x: (x - mid) / p
    roof = F["ROOF"]
    # The hall: its walls to y 79 and its low gable over them, the red roof just behind the gable.
    width, depth = xw(130) - xw(44), 3.0
    eave = z(79)
    F["box"](fr, (width, depth, eave), stone, (0, depth / 2, 0), bricks=True)
    F["box"](fr, (width + 0.1, depth + 0.1, 0.3), stone, (0, depth / 2, 0), bricks=True)
    gable = z(62) - eave
    stone_prism(fr, depth, width - 0.2, gable, mat, (0, depth / 2, eave))
    F["prism_roof"](fr, depth - 0.1, width + 0.06, gable + 0.14, roof, (0, depth / 2 + 0.12, eave - 0.03), yaw=math.pi / 2)
    # The raised middle, its front with the hall's, its own gable and roof.
    lw, ld = xw(102) - xw(72), depth - 0.4
    le = z(61)
    F["box"](fr, (lw, ld, le), stone, (0, ld / 2 - 0.02, 0), bricks=True)
    lg = z(54) - le
    stone_prism(fr, ld, lw - 0.16, lg, mat, (0, ld / 2 - 0.02, le))
    F["prism_roof"](fr, ld - 0.1, lw + 0.06, lg + 0.12, roof, (0, ld / 2 + 0.1, le - 0.03), yaw=math.pi / 2)
    # The windows: dark glass in a frame of a lighter stone, with a sill.
    sill = tuple(min(255, int(c * 1.22)) for c in stone)

    def window(x, y0, y1, front):
        F["box"](fr, (0.34, 0.04, z(y0 - 1) - z(y1 + 1)), sill, (xw(x), front - 0.02, z(y1 + 1)))
        F["box"](fr, (0.24, 0.05, z(y0) - z(y1)), (48, 48, 50), (xw(x), front - 0.04, z(y1)))
    for x in FACTORY_WINDOWS:
        window(x, 77, 84, 0.0)
    for x in FACTORY_LANTERN_WINDOWS:
        window(x, 63, 70, -0.02)
    plain_world(0.6)
    BR.sun(FRONT_SUN[0], FRONT_SUN[1], 4.0)
    board_camera(FACTORY_BOX, FACTORY_GROUND, FACTORY_PPU, FACTORY_ELEV, centre_x=mid)
    render(out, 96)


def coin(at, tilt=0.0, turn=0.0, material=None, r=0.62):
    o = B.cyl(r, 0.14, at=(0, 0, 0), material=material or B.M("gold"), segs=18, name="coin")
    B.place(o, rot=(tilt, 0, turn), at=at)
    return o


def money_box(rnd, gold):
    """The statement's chest as the original's: a plain open wooden box at the upper right, its long
    side running towards us, a rim of darker wood round its top, full of gold coins
    lying every way well under it (the object icons' Tripo treasure chest, which had stood here, has pearls and a
    lid and is a pirate's)."""
    wood, dark = B.M("wood_dark"), E.col("2e1c0e", 0.8)
    yaw = math.radians(-14)
    at = Vector((4.3, 3.2, 0))
    length, width, height, wall = 9.0, 4.8, 2.6, 0.3
    # The coins lie well under the rim, so the walls' insides show as the original's deep box.
    bed = height - 0.8
    rot = (0, 0, math.degrees(yaw))
    along = Vector((-math.sin(yaw), math.cos(yaw), 0))
    across = Vector((math.cos(yaw), math.sin(yaw), 0))

    def put(size, local, material=wood):
        p = at + across * local[0] + along * local[1]
        B.box(size, at=(p.x, p.y, local[2]), material=material, rot=rot)
    put((width, length, 0.2), (0, 0, 0.1))
    for side in (-1, 1):
        put((wall, length, height), (side * (width - wall) / 2, 0, height / 2))
        put((width, wall, height), (0, side * (length - wall) / 2, height / 2))
    # The rim: darker battens round the top, a little proud of the walls.
    for side in (-1, 1):
        p = at + across * side * (width / 2)
        B.box((wall + 0.12, length + 0.12, 0.16), at=(p.x, p.y, height + 0.02), material=dark, rot=rot)
        p = at + along * side * (length / 2)
        B.box((width + 0.12, wall + 0.12, 0.16), at=(p.x, p.y, height + 0.02), material=dark, rot=rot)
    # The coins: a bed just under the rim, and coins lying on it every way, heaped to the middle.
    inner_w, inner_l = width - 2 * wall - 0.3, length - 2 * wall - 0.3
    put((inner_w + 0.3, inner_l + 0.3, 0.1), (0, 0, bed), gold)
    for k in range(95):
        u, v = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        heap = 0.35 * (1 - abs(u) * 2) * (1 - abs(v) * 2)
        p = at + across * (u * inner_w) + along * (v * inner_l)
        coin((p.x, p.y, bed + 0.1 + heap + rnd.uniform(0, 0.12)), rnd.choice([0, 0, 8, 16, 24]), rnd.uniform(0, 180), gold)


def finance(out):
    """The original's still life: the chest open at the upper right, tilted towards us, full of gold;
    coins strewn over the table below and to the left in heaps, overlapping; a stack of coins in the
    middle; a dark cloth in folds over the table's far left."""
    rnd = random.Random(23)
    table = E.col("6a4a2c", 0.7)
    E.grid(44, 44, 1.6, lambda x, y, r: r.uniform(0, 0.03), table, at=(0, 4, 0), seed=21)
    cloth = E.col("3a3026", 0.9)
    E.grid(10, 6, 0.7, lambda x, y, r: 0.3 + 0.35 * math.sin(x * 1.3 + y * 0.4) + r.uniform(0, 0.25), cloth,
           at=(-4.8, 6.0, 0), seed=22)
    gold = B.M("gold")
    money_box(rnd, gold)
    for k in range(13):
        coin((-1.4 + rnd.uniform(-0.07, 0.07), 1.2, 0.08 + k * 0.15), 0, rnd.uniform(0, 90), gold)
    # Heaps: coins round a few middles, lying on each other, a few on edge against the others.
    heaps = [(-3.2, -0.8, 9), (-0.8, -2.6, 8), (-4.4, -3.4, 5), (1.0, -1.0, 6), (-2.0, 1.4, 5), (1.8, -3.6, 4),
             (-5.4, 0.6, 3)]
    lift = 0.0
    for cx, cy, n in heaps:
        for k in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            d = rnd.uniform(0, 1.3) * (1 + n / 10)
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
            lift += 0.016
            z = 0.1 + lift + max(0.0, 0.45 - d * 0.3) * rnd.uniform(0, 1)
            coin((x, y, z), rnd.choice([0, 0, 6, 10]), rnd.uniform(0, 180), gold)
    for k in range(8):
        coin((rnd.uniform(-6.5, 3.0), rnd.uniform(-4.6, 2.0), 0.08), rnd.choice([0, 0, 12]), rnd.uniform(0, 180), gold)
    plain_world(0.55, "d8d4cc")
    BR.sun(-50, 52, 4.0)
    E.camera((-0.4, -7.0, 15.0), (-0.4, 1.3, 0.0), 34)
    render(out, 64, transparent=False, width=423 * 2, height=383 * 2)


# The hulls of a scene washed into the paper: dark, as a print's.
DARK_GRADE = [{"hue": [0, 360], "to": 26, "sat_k": 1.0, "sat_add": 0.1, "val": 0.42}]


# The fleet board's harbour, measured on GSECT's board (assets/map/fleet_panel.png, 234 x 398): the horizon at y 310,
# the big ship's waterline at 345 and its mast tops at 238, the small one's at 331 and 268, the pier's foot at 352. Seen
# HARBOUR_F board pixels from the picture's plane by an eye HARBOUR_EYE over the water, a point y pixels below the horizon
# on the water is HARBOUR_F * HARBOUR_EYE / y away, which puts both ships at one third of their masts' height.
HARBOUR_BOARD = (234, 398)
HARBOUR_HORIZON = 310
HARBOUR_F = 300.0
HARBOUR_EYE = 3.08


def harbour_at(x, y, z=0.0):
    """The point of the scene, z over the water, whose foot on the water is seen at board (x, y)."""
    d = HARBOUR_F * HARBOUR_EYE / (y - HARBOUR_HORIZON)
    return ((x - HARBOUR_BOARD[0] / 2) * d / HARBOUR_F, d, z)


def shrouds(ship, r, material):
    """Ropes for a bare ship at the origin, its bow along x, which the Tripo hulls lack and the original shows: from each
    mast's upper part down to both rails, a little before and behind it. A mast is where the ship stands highest along x."""
    points = [v.co for o in ship for v in o.data.vertices]
    top = max(p.z for p in points)
    high = sorted(p.x for p in points if p.z > top * 0.62 and abs(p.y) < 0.12)
    masts = []
    for x in high:
        if masts and x - masts[-1][-1] < 0.5:
            masts[-1].append(x)
        else:
            masts.append([x])
    lines = []
    for group in masts:
        x = sum(group) / len(group)
        peak = max(p.z for p in points if abs(p.x - x) < 0.3 and abs(p.y) < 0.12)
        rail = [p for p in points if abs(p.x - x) < 0.5 and p.z < top * 0.3]
        if not rail:
            continue
        beam = max(abs(p.y) for p in rail)
        height = max(p.z for p in rail if abs(p.y) > beam * 0.8)
        for side in (-1, 1):
            for dx in (-0.55, -0.2, 0.2, 0.55):
                lines.append(B.tube([(x, 0, peak * 0.74), (x + dx, side * beam, height)], r, material, segs=4))
    print("SHROUDS", [round(sum(g) / len(g), 2) for g in masts], len(lines))
    return lines


def harbour(out):
    """The fleet board's faded picture, after the original: a big ship lying at the right with bare yards, its bow to
    the left; a smaller one beyond it in the middle, seen nearly end on; a timber pier on piles at the left with
    somebody on it, a bush before it; and a low wooded shore behind."""
    E.sky("f4f0e6", "e2e0da", 0.95)
    BR.sun(-50, 34, 3.0)
    E.sea("d6d6ce", rough=0.5, amp=0.04, step=2.4)
    rnd = random.Random(41)
    wood, dark = E.col("5a432c", 0.85), E.col("3a2a1c", 0.9)
    for kind, at, yaw, scale, rope in (("galleon", (154, 342), 124, 0.95, 0.022), ("fluyt", (102, 331), -112, 1.22, 0.03)):
        hull = E.ship(kind, (0, 0, 0), 0, bare=True, scale=scale)
        grade_colours(hull, DARK_GRADE)
        lines = shrouds(hull, rope, dark)
        BR.transform(hull + lines, Matrix.Translation(Vector(harbour_at(*at))) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
    # The pier: from the paper's left edge to x 74, its deck a little under the eye, on two rows of piles.
    deck = 2.72
    x0, near, _ = harbour_at(10, 352)
    x1 = harbour_at(74, 352)[0]
    far = near + 5.0
    k = 0
    x = x0
    while x < x1:
        B.box((0.44, far - near + 0.5, 0.14), at=(x + 0.23, (near + far) / 2, deck + rnd.uniform(-0.02, 0.02)), material=wood)
        x += 0.48
    for row, y in enumerate((near + 0.15, far - 0.2)):
        for px_ in (44, 53, 63, 73):
            x = harbour_at(px_, 352)[0]
            top = deck + (0.55 if px_ in (44, 73) and row == 0 else 0.0)
            B.cyl(0.17, top + 0.8, at=(x, y, (top - 0.8) / 2), material=dark, segs=6, rot=(rnd.uniform(-2, 2), rnd.uniform(-2, 2), 0))
        B.box((x1 - x0, 0.16, 0.24), at=((x0 + x1) / 2, y, deck - 0.2), material=dark)
        B.box((x1 - harbour_at(42, 352)[0], 0.14, 0.2), at=((x1 + harbour_at(42, 352)[0]) / 2, y, 1.05), material=dark)
    a, b = harbour_at(44, 352)[0], harbour_at(63, 352)[0]
    B.tube([(a, near, 0.2), (b, near, deck - 0.3)], 0.08, dark, segs=5)
    # A mooring post off its corner, and somebody in a pale shirt on the deck.
    at = harbour_at(78, 354)
    B.cyl(0.26, 1.2, at=(at[0], at[1], 0.05), material=dark, segs=6)
    E.figure((harbour_at(50, 352)[0], near + 1.6, deck + 0.07), height=1.25, weapon="none", material=E.col("efe6d2", 0.8), seed=3)
    # The bush on the bank before the pier, and the low shore behind with its trees, falling to the water at x 92.
    leaf = E.col("4c4a34", 0.95)
    for _ in range(44):
        ax, ay, _ = harbour_at(rnd.gauss(27, 5), 353)
        up = rnd.uniform(0, 1)
        B.ico(rnd.uniform(0.22, 0.42), at=(ax, ay - rnd.uniform(0.2, 0.9), 0.1 + up * 1.7), material=leaf, subdiv=1)
    land = E.col("7c7658", 0.95)
    d = 120.0

    def shore(x, y, r):
        px_ = 117 + (x - 48) * HARBOUR_F / d
        rise = max(0.0, min(1.0, (96 - px_) / 24)) * max(0.0, 1 - abs(y) / 26)
        return -0.4 + rise * (5.6 + r.uniform(-0.8, 0.8))
    E.grid(90, 60, 3.0, shore, land, at=(-48, d, 0), seed=42)
    # A tall tree at the left and a wood along the shore (board x, how high its top is, how wide it is).
    for px_, top, r in ((26, 13.0, 3.0), (47, 8.2, 1.8), (53, 9.4, 2.2), (59, 8.6, 1.9), (66, 7.0, 1.5), (73, 6.6, 1.4), (80, 5.4, 1.1)):
        x = (px_ - 117) * (d - 8) / HARBOUR_F
        for k in range(7):
            B.ico(r * rnd.uniform(0.5, 0.75), at=(x + rnd.uniform(-0.6, 0.6) * r, d - 8 + rnd.uniform(-1, 1), top - r * (0.6 + 1.1 * k / 6)),
                  material=leaf, subdiv=1)
        B.cyl(0.35, top - r, at=(x, d - 8, (top - r) / 2), material=dark, segs=5)
    E.fog(d - 14, 0.22, "f0ece2")
    E.fog(200, 0.7, "f0ece2")
    w, h = HARBOUR_BOARD
    E.camera((0, 0, HARBOUR_EYE), (0, 50, HARBOUR_EYE), 36.0 * HARBOUR_F / w)
    cam = bpy.context.scene.camera.data
    cam.sensor_fit = "HORIZONTAL"
    cam.shift_y = (HARBOUR_HORIZON - h / 2) / w
    render(out, 48, transparent=False, width=w * 6, height=h * 6)


PIECES = {
    "kontor_card": kontor_card,
    "yard_0": lambda out: yard(out, 0),
    "yard_1": lambda out: yard(out, 1),
    "castle": castle,
    "factory": factory,
    "finance": finance,
    "harbour": harbour,
}


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    wanted = argv[1:] or list(PIECES)
    os.makedirs(out_dir, exist_ok=True)
    for name in wanted:
        BR.reset()
        F["_mats"].clear()
        PIECES[name](os.path.join(out_dir, name + ".png"))
