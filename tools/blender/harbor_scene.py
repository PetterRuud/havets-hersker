"""The whole harbor laid out in Blender with the models of build_models.py, matched to the user's harbor
picture (assets/harbor/ny/harbor.png), so the style can be judged as one scene.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/blender/harbor_scene.py -- OUT.png

Everything is placed by where the picture draws it: a point of the 640 x 480 picture is cast through
the camera onto the ground (to_ground), and a thing's size comes from its width on the picture
(per_pixel). So the render lines up with the picture and the two can be laid over each other.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_models as bm  # noqa: E402

bm.INK_HULL = False

bm.PALETTE.update({
    "sea": (0.24, 0.48, 0.62),
    "sea_shallow": (0.42, 0.58, 0.64),
    "sand": (0.91, 0.85, 0.64),
    "grass": (0.55, 0.65, 0.31),
    "grass_dark": (0.45, 0.56, 0.29),
    "pine": (0.22, 0.38, 0.22),
    "rock": (0.66, 0.58, 0.54),
    "sail": (0.97, 0.96, 0.93),
    "hull": (0.40, 0.26, 0.16),
    "field": (0.74, 0.64, 0.46),
    "awning_red": (0.66, 0.24, 0.20),
    "awning_blue": (0.34, 0.44, 0.56),
    "awning_white": (0.90, 0.88, 0.80),
    "awning_green": (0.40, 0.55, 0.32),
    "market_ground": (0.66, 0.58, 0.42),
    "goods_orange": (0.85, 0.52, 0.18),
    "skin": (0.85, 0.66, 0.52),
    "plaster_warm": (0.58, 0.51, 0.42),
    "plaster_dim": (0.70, 0.64, 0.53),
    "plaster_warmgrey": (0.62, 0.60, 0.56),
    "plaster_cream": (0.82, 0.76, 0.62),
    "wall_stone": (0.62, 0.56, 0.48),
    "wall_stone_dark": (0.53, 0.48, 0.41),
    "sea_b": (0.235, 0.47, 0.61),
    "sea_c": (0.25, 0.495, 0.635),
    "sea_d": (0.21, 0.42, 0.56),
    "sea_shallow_b": (0.52, 0.64, 0.62),
    "sand_b": (0.82, 0.75, 0.53),
    "grass_b": (0.50, 0.61, 0.29),
    "grass_c": (0.58, 0.68, 0.33),
    "grass_d": (0.47, 0.58, 0.27),
    "roof_tan": (0.60, 0.50, 0.40),
    "roof_crimson": (0.46, 0.20, 0.20),
    "roof_dull": (0.56, 0.27, 0.22),
    "roof_deep": (0.64, 0.23, 0.21),
    "roof_brick": (0.58, 0.27, 0.23),
    "roof_maroon": (0.49, 0.18, 0.20),
    "roof_greybrown": (0.46, 0.40, 0.36),
})

# The five hull types, each its own shape (build_models.ship's arguments).
SHIP_KINDS = {
    # The picture's five ships, each its own (the user and the reviewer, 2026-11-14).
    # lower big: the galleon, a low waist rising in steps to a high quarterdeck, warm brown with dark
    # wales, a broad slanting lateen aft, a spritsail.
    "galleon": dict(masts=3, tiers=2, beam_k=0.3, stern=2.0, ports=0, rise=2.0, mast_k=1.1, freeboard=1.15,
                    lateen=True, spritsail=True, hull="hull_warm", wale="wale_tan"),
    # upper left: long, low, flat; two big sail stacks and a small mizzen sail; a dark hull with one
    # tan band of gun ports; a spritsail.
    "frigate": dict(masts=3, tiers=2, beam_k=0.18, stern=0.4, ports=10, rise=0.5, mast_k=0.95,
                    port_band=True, hull="hull_dark", wale="wale_tan", spritsail=True, lateen=True, freeboard=0.95),
    # upper middle: the most sail, three broad tiers over a shorter hull, two fat jibs.
    "corvette": dict(masts=3, tiers=3, beam_k=0.24, stern=0.5, hull="hull_dark", wale="wale_tan", ports=0, mast_k=1.05,
                     freeboard=0.8, rise=0.5, jib=True, jibs=3, lateen=True),
    # upper right: round and deep, curved sheer, two masts of broad sails, a fat jib, a lateen aft.
    "brig": dict(masts=2, tiers=2, beam_k=0.32, stern=1.2, hull="hull_warm", wale="wale_tan", ports=0, rise=2.4,
                 mast_k=1.35, freeboard=1.0, lateen=True, jib=True),
    # the small one: golden ochre, round, two masts of broad sails and a small lateen, no spritsail.
    "fluyt": dict(masts=2, tiers=2, beam_k=0.4, stern=1.1, hull="hull_gold", wale="wale_tan", ports=0, rise=3.0,
                  mast_k=1.2, freeboard=1.25, lateen=True),
}

rng = random.Random(7)
# Where the picture draws the lower pier group: its middle at the ships' waterline, its width, and how
# far behind that line the model's middle lies (the ships stand in its front part).
LOWER_AT = (350, 322)
LOWER_WIDTH_PX = 165
LOWER_BACK = 0.0
# The model was made from a view a little higher than the harbor camera: tip it towards the camera.
LOWER_TILT = 12.0
# The hulls in the model: bow (x0) to stern (x1), their rail's height, and their kind; their line (y).
LOWER_HULLS = [(-0.47, 0.03, 0.095, "galleon"), (0.08, 0.31, 0.08, "fluyt")]
LOWER_HULL_Y = -0.25
WIDTH, HEIGHT = 1024, 768
PICTURE = (640, 480)
# The camera: the horizon about 60 picture pixels down, as in the picture.
EYE = (0.0, -14.0, 10.0)
PITCH = 71.0
LENS = 30.0
SENSOR = 36.0


# --- The picture's coordinates on the ground ----------------------------------------------------------

def _ray(px, py):
    """The view ray through a point of the 640 x 480 picture, in world space."""
    x = (px / PICTURE[0] - 0.5) * SENSOR
    y = (0.5 - py / PICTURE[1]) * SENSOR * HEIGHT / WIDTH
    local = Vector((x, y, -LENS))
    pitch = math.radians(PITCH)
    world = Vector((local.x, local.y * math.cos(pitch) - local.z * math.sin(pitch),
                    local.y * math.sin(pitch) + local.z * math.cos(pitch)))
    return world.normalized()


def to_ground(px, py, h=0.0):
    """Where a point of the picture meets the ground at height h."""
    d = _ray(px, py)
    t = (h - EYE[2]) / d.z
    return (EYE[0] + d.x * t, EYE[1] + d.y * t, h)


def to_picture(x, y, z):
    """Where a world point lies on the 640 x 480 picture."""
    pitch = math.radians(PITCH)
    d = Vector((x - EYE[0], y - EYE[1], z - EYE[2]))
    # Into the camera's frame: undo its turn about x.
    local = Vector((d.x, d.y * math.cos(pitch) + d.z * math.sin(pitch), -d.y * math.sin(pitch) + d.z * math.cos(pitch)))
    sx = local.x / -local.z * LENS
    sy = local.y / -local.z * LENS
    return (sx / SENSOR + 0.5) * PICTURE[0], (0.5 - sy / (SENSOR * HEIGHT / WIDTH)) * PICTURE[1]


def rise(qx, qy):
    """The land's height above its flat shore at the ground point under picture point (qx, qy): flat
    for 45 pixels up from the waterline, then climbing to the hills, highest in the rounded hill
    behind the castle, as the picture's land climbs from the beach (the reviewer, 2026-11-14)."""
    d = shore_y(qx) - qy
    t = min(1.0, max(0.0, (d - 28) / 70))
    t = t * t * (3 - 2 * t)
    # Rolling low ground on the left, and the big hill behind the castle rising to the town's level
    # (the user's picture: a green hill with a conifer clump climbs from the castle to the town).
    hill = 1.6 + 0.5 * math.sin(qx * 0.05) + 4.0 * math.exp(-((qx - 300) / 60) ** 2)
    hill *= min(1.0, max(0.0, (360 - qx) / 50))
    return 0.2 + hill * t


def stand(px, py):
    """The ground point (on the rising land) that the picture shows at (px, py)."""
    lo, hi = py, py + 160
    for _ in range(22):
        q = (lo + hi) / 2
        g = to_ground(px, q, 0.0)
        z = rise(px, q)
        if to_picture(g[0], g[1], z)[1] < py:
            lo = q
        else:
            hi = q
    g = to_ground(px, lo, 0.0)
    return (g[0], g[1], rise(px, lo))


def per_pixel(px, py, h=0.0):
    """World units per picture pixel across, at that point of the ground."""
    a = to_ground(px - 0.5, py, h)
    b = to_ground(px + 0.5, py, h)
    return math.hypot(b[0] - a[0], b[1] - a[1])


# --- What the picture draws, in its own coordinates -------------------------------------------------

# The land and the sea end here, a little behind the hills, so the hills and the town meet the sky
# as in the picture (its horizon is the land's skyline, not a far sea line).
BACK = 0.0

# The waterline from the far left round the bay to the right edge, as the picture has it.
SHORE = [(-200, 150), (0, 150), (60, 150), (110, 152), (130, 160), (140, 172), (152, 186), (185, 193), (225, 196),
         (265, 200), (305, 203), (345, 206), (385, 209), (415, 214), (428, 228), (436, 255), (437, 285), (442, 308),
         (470, 322), (520, 335), (580, 345), (640, 349), (840, 360)]


def poly_on_ground(points, h, back_y=None):
    """A land polygon: the picture points cast to the ground, closed far behind."""
    if back_y is None:
        back_y = BACK
    ground = [to_ground(x, y, h)[:2] for x, y in points]
    # Closed wide behind, as the view widens with distance.
    return ground + [(400.0, ground[-1][1]), (400.0, back_y), (-400.0, back_y), (-400.0, ground[0][1])]


def slab(parts, poly, z0, z1, material):
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    bm.mesh(parts, verts, faces, material)


def band(parts, points, offset_px, z, material):
    """A strip of the ground between a line of picture points and the same line offset_px lower."""
    top = [to_ground(x, y, 0.0)[:2] for x, y in points]
    bottom = [to_ground(x, y + offset_px, 0.0)[:2] for x, y in points]
    n = len(points)
    verts = [(x, y, z) for x, y in top] + [(x, y, z) for x, y in bottom]
    faces = [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)]
    bm.mesh(parts, verts, faces, material)


def shore_y(px):
    """The waterline's picture y at a picture x (SHORE, interpolated)."""
    for (x0, y0), (x1, y1) in zip(SHORE, SHORE[1:]):
        if x0 <= px <= x1:
            return y0 + (y1 - y0) * (px - x0) / max(x1 - x0, 1e-6)
    return SHORE[0][1] if px < SHORE[0][0] else SHORE[-1][1]


TONES = {
    "deep": ["sea", "sea_b", "sea_c"],
    "shallow": ["sea_shallow", "sea_shallow_b"],
    "sand": ["sand", "sand_b"],
    "grass": ["grass", "grass_b", "grass_c", "grass_d"],
}


def facets(parts, only, step_x, step_y, grow, y_from=95.0, y_to=520.0, jitter=0.3):
    """The sea, the beach and the grass as one sheet of large flat triangles, each a slightly
    different tone, laid on a jittered grid in the picture's own space (so the facets are big in
    front and small far off, as the picture's are): water below the waterline, sand just above it,
    grass beyond."""
    xs = [x for x in range(-260, 900, step_x)]
    ys = []
    y = y_from
    while y < y_to:
        ys.append(y)
        y += step_y + (y - y_from) * grow
    grid = {}
    for j, py in enumerate(ys):
        for i, px in enumerate(xs):
            jx = rng.uniform(-jitter, jitter) * step_x if 0 < i < len(xs) - 1 else 0
            jy = rng.uniform(-0.3, 0.3) * (ys[j + 1] - py if j + 1 < len(ys) else 10) if 0 < j < len(ys) - 1 else 0
            qx, qy = px + jx, py + jy
            land = qy < shore_y(qx) - 3
            z = (rise(qx, qy) + 0.005 + rng.uniform(0.0, 0.04)) if land else -0.02
            g = to_ground(qx, qy, 0.0)
            grid[i, j] = (g[0], g[1], z, qx, qy)
    by_tone = {}
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            a, b, c, d = grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]
            tris = [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]
            for tri in tris:
                cx = sum(v[3] for v in tri) / 3
                cy = sum(v[4] for v in tri) / 3
                line = shore_y(cx)
                # Only the open sea and the grass well inland are faceted; the shallows, the beach
                # and the grass's edge stay clean shapes laid over them.
                if cy > line + 22:
                    kind = "deep"
                elif cy < line - 30:
                    kind = "grass"
                else:
                    continue
                if kind != only:
                    continue
                tone = rng.choice(TONES[kind])
                if kind == "deep" and cx < 25:
                    tone = "sea_d"  # darker facets only along the left edge
                # Sea facets lie flat at the water's level, even where a large one reaches the shore.
                pts = [(v[0], v[1], -0.02) if kind == "deep" else v[:3] for v in tri]
                by_tone.setdefault(tone, []).append(pts)
    for tone, tris in by_tone.items():
        verts = []
        faces = []
        for tri in tris:
            n = len(verts)
            # Counter-clockwise seen from above, so the faces point up.
            (x0, y0, _), (x1, y1, _), (x2, y2, _) = tri
            if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) < 0:
                tri = [tri[0], tri[2], tri[1]]
            verts.extend(tri)
            faces.append((n, n + 1, n + 2))
        bm.mesh(parts, verts, faces, tone)


def wall_y(px):
    """The town wall's foot on the picture: from beside the castle it falls to the right, round the hill."""
    t = (px - 296) / 344
    return 130 + 44 * t + 4 * math.sin(t * math.pi)


def tree(parts, at, tall):
    bm.cylinder(parts, at, tall * 0.04, tall * 0.25, "timber", sides=5)
    bm.cylinder(parts, (at[0], at[1], at[2] + tall * 0.18), tall * 0.26, tall * 0.85, "pine", sides=6, top_radius=0.0)


def pier(parts, a, b, width_px=7):
    """A slim plank jetty from picture point a to b, on posts."""
    pa = to_ground(*a, 0.25)
    pb = to_ground(*b, 0.25)
    w = width_px * per_pixel(*a)
    length = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
    turn = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
    mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, 0.25)
    bm.box(parts, mid, (length, w, 0.06), "wood", turn=turn)
    steps = max(2, int(length / 0.5))
    for i in range(steps + 1):
        t = i / steps
        x = pa[0] + (pb[0] - pa[0]) * t
        y = pa[1] + (pb[1] - pa[1]) * t
        for side in (-1, 1):
            ox, oy = -math.sin(turn) * side * w / 2, math.cos(turn) * side * w / 2
            bm.box(parts, (x + ox, y + oy, 0.1), (0.06, 0.06, 0.4), "timber")


def ship(parts, foot_px, length_px, masts, turn=0.3):
    """A merchant ship, its waterline's middle at a picture point, bow to the right: a dark hull with
    a pale stripe, a raised stern, and on each mast square sails that billow, braced to face the
    viewer, as the picture's ships."""
    cx, cy, _ = to_ground(*foot_px, 0.0)
    length = length_px * per_pixel(*foot_px) * 0.82
    c, s = math.cos(turn), math.sin(turn)

    def p(x, y, z):
        return (cx + x * c - y * s, cy + x * s + y * c, z)
    beam = length * 0.24
    h = length / 2
    top = length * 0.21
    verts = [p(-h, -beam / 2, top), p(h * 1.12, 0, top * 1.15), p(-h, beam / 2, top), p(-h * 0.75, -beam * 0.3, -0.02),
             p(h * 0.85, 0, -0.02), p(-h * 0.75, beam * 0.3, -0.02)]
    bm.mesh(parts, verts, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "hull")
    stripe = [p(-h * 0.98, -beam * 0.505, top * 0.7), p(h * 1.0, -beam * 0.08, top * 0.78), p(h * 1.0, -beam * 0.08, top * 0.62),
              p(-h * 0.98, -beam * 0.505, top * 0.55)]
    bm.mesh(parts, stripe, [(0, 1, 2, 3)], "wood")
    bm.box(parts, p(-h * 0.78, 0, top + length * 0.06), (length * 0.2, beam * 0.95, length * 0.12), "hull", turn=turn)
    # The bowsprit and a jib from it to the foremast.
    bow = p(h * 1.1, 0, top * 1.15)
    tip = p(h * 1.45, 0, top * 1.6)
    bm.mesh(parts, [bow, tip, p(h * 1.1, 0.03, top * 1.15)], [(0, 1, 2)], "timber")
    fore = -h * 0.5 + (h * 1.1) * (masts - 1) / max(1, masts - 1)
    bm.mesh(parts, [tip, p(fore, 0, top + length * 0.5), p(fore, 0, top + length * 0.18)], [(0, 1, 2)], "sail")
    # The yards braced round at an angle, so the sails show as tall narrow strips, as the picture's.
    brace = 1.05
    bc, bs = math.cos(brace), math.sin(brace)
    for m in range(masts):
        x = -h * 0.5 + (h * 1.1) * m / max(1, masts - 1)
        tall = length * (1.2 if m == masts // 2 else 1.02)
        bm.box(parts, p(x, 0, top + tall / 2), (0.025, 0.025, tall), "timber", turn=turn)
        tiers = 3 if tall > length * 0.9 else 2
        for k in range(tiers):
            z0 = top + tall * (0.2 + 0.26 * k)
            z1 = z0 + tall * 0.22
            w = length * (0.36 - 0.06 * k) / 2
            mx, my, _ = p(x, 0, 0)
            # A sail as two quads bowed out towards the viewer.
            belly = w * 0.35
            nx, ny = -bs * -1, bc * -1
            pts = [(mx - bc * w, my - bs * w, z1), (mx + bc * w, my + bs * w, z1),
                   (mx + bc * w * 0.92, my + bs * w * 0.92, z0), (mx - bc * w * 0.92, my - bs * w * 0.92, z0),
                   (mx + bs * belly, my - bc * belly, (z0 + z1) / 2)]
            bm.mesh(parts, pts, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "sail")


def rig(parts, x0, x1, yc, deck, kind):
    """Masts and sails for a hull lying from x0 (its bow) to x1 in a model's own space, as
    build_models.ship rigs its own: square sails bellied towards the bow, a lateen aft, a pennant."""
    length = x1 - x0
    half = length / 2
    cx = (x0 + x1) / 2
    spec = SHIP_KINDS[kind]
    mast_k = spec.get("mast_k", 1.0)
    tiers = spec.get("tiers", 2)
    brace = math.pi + spec.get("brace", 0.6)   # bellied towards -x, the bow
    plan = [(cx - half * 0.42, 1.0), (cx + half * 0.06, 1.1), (cx + half * 0.6, 0.62)]
    top_main = deck
    for idx, (x, tall_k) in enumerate(plan):
        tall = length * tall_k * mast_k * 0.95
        if idx == 2:
            bm.cylinder(parts, (x, yc, deck - 0.002), length * 0.008, tall * 0.8, "timber", sides=6)
            low = (x - length * 0.1, yc, deck + tall * 0.18)
            high = (x + length * 0.17, yc, deck + tall * 0.55)
            foot = (x + length * 0.14, yc, deck + tall * 0.1)
            bm.mesh(parts, [low, high, foot], [(0, 1, 2)], "sailcloth_lit")
            bm.mesh(parts, [low, foot, high], [(0, 1, 2)], "sailcloth_lit")
            continue
        top = deck
        for k in range(tiers):
            bottom = deck + tall * (0.16 + (0.0 if k == 0 else 0.29 + 0.21 * (k - 1)))
            height = tall * (0.31 if k == 0 else 0.23 - 0.03 * (k - 1))
            w = length * (0.33 if k == 0 else 0.25 - 0.04 * (k - 1)) / 2
            b = brace + (0.15 if idx == 0 else -0.1)
            bm._sail(parts, x, bottom, height, w, b, belly_k=0.6)
            # _sail places its sail about y = 0; move these to the hull's line.
            for v in parts[-1].data.vertices:
                v.co.y += yc
            bm.box(parts, (x, yc, bottom + height + 0.002), (length * 0.006, w * 2.05, length * 0.006), "timber")
            top = bottom + height
        bm.cylinder(parts, (x, yc, deck - 0.002), length * 0.008, top - deck + length * 0.12, "timber", sides=6, top_radius=length * 0.005)
        top_main = max(top_main, top + length * 0.12)
        if idx == 1:
            bm.mesh(parts, [(x, yc, top_main), (x + length * 0.1, yc, top_main - length * 0.015), (x, yc, top_main - length * 0.04)],
                    [(0, 1, 2)], "sailcloth")


def stall(parts, at, size, awning):
    """A market stall: a counter with goods and a peaked cloth awning on four posts."""
    x, y, z = at
    bm.box(parts, (x, y + size * 0.1, z + size * 0.14), (size * 0.9, size * 0.35, size * 0.28), "wood")
    for k in range(3):
        bm.box(parts, (x - size * 0.3 + k * size * 0.3, y + size * 0.1, z + size * 0.32), (size * 0.18, size * 0.18, size * 0.1),
               rng.choice(["awning_red", "field", "grass_c", "sand"]))
    for sx in (-1, 1):
        bm.box(parts, (x + sx * size * 0.48, y + size * 0.3, z + size * 0.4), (size * 0.04, size * 0.04, size * 0.8), "timber")
        bm.box(parts, (x + sx * size * 0.48, y - size * 0.3, z + size * 0.3), (size * 0.04, size * 0.04, size * 0.6), "timber")
    # A sloping cloth awning, high at the back and low at the front, as the picture's stalls.
    v = [(x - size * 0.55, y + size * 0.36, z + size * 0.82), (x + size * 0.55, y + size * 0.36, z + size * 0.82),
         (x + size * 0.55, y - size * 0.42, z + size * 0.58), (x - size * 0.55, y - size * 0.42, z + size * 0.58)]
    bm.mesh(parts, v, [(0, 1, 2, 3)], awning)
    bm.mesh(parts, [(p[0], p[1], p[2] - 0.02 * size) for p in v], [(3, 2, 1, 0)], awning)


def place_model(obj, foot_px, width_px, h=0.2, turn=0.0):
    """A model with its base's middle on a picture point, as wide as the picture draws it."""
    obj.rotation_euler[2] = turn
    # Its width as seen after the turn.
    seen = abs(obj.dimensions.x * math.cos(turn)) + abs(obj.dimensions.y * math.sin(turn))
    scale = width_px * per_pixel(*foot_px, h) / max(seen, 0.001)
    obj.scale = (scale, scale, scale)
    obj.location = to_ground(*foot_px, h)
    return obj


# --- The scene -------------------------------------------------------------------------------------------

def build():
    global BACK
    BACK = to_ground(320, 100, 0.0)[1]
    bm.clear()
    parts = []
    bm.box(parts, (0, (BACK - 60) / 2, -0.04), (800, BACK + 60, 0.04), "sea")
    # The open sea in large calm facets; the land in finer ones, so its hills show.
    facets(parts, "deep", 210, 40, 0.5, jitter=0.28)
    facets(parts, "grass", 34, 7, 0.12, y_from=60.0, y_to=360.0)
    # The pale shallows: a broad band off the shore, its outer edge in long straight facets as the
    # picture's, wider in the bay by the yard.
    wide = [(x, y) for x, y in SHORE]
    reach = [24 + (14 if 430 < x < 700 else 0) + rng.uniform(-4, 4) for x, _ in SHORE]
    top = [to_ground(x, y, 0.0)[:2] for x, y in wide]
    bottom = [to_ground(x, y + r, 0.0)[:2] for (x, y), r in zip(wide, reach)]
    n = len(wide)
    verts = [(x, y, 0.005) for x, y in top] + [(x, y, 0.005) for x, y in bottom]
    bm.mesh(parts, verts, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], "sea_shallow")
    slab(parts, poly_on_ground(SHORE, 0.0), 0.0, 0.14, "sand")
    # The beach about as wide on the ground everywhere: narrower on the picture far off.
    slab(parts, poly_on_ground([(x, y - (4 + max(0.0, y - 150) * 0.12) * (1.4 if x > 430 else 1.0)) for x, y in SHORE], 0.0), 0.0, 0.2, "grass")
    ground = bm.join(parts, "ground")
    # No ink lines on the ground's facets: the picture's sea and grass have none.
    keep = bpy.data.collections.new("no_ink")
    bpy.context.scene.collection.children.link(keep)
    for col in list(ground.users_collection):
        col.objects.unlink(ground)
    keep.objects.link(ground)
    parts = []
    # Hills on the horizon and the rocky mountains on the left.
    for px, py, r_px, h in [(160, 92, 160, 1.6), (420, 70, 220, 2.6), (600, 80, 180, 2.0), (-60, 100, 150, 1.4)]:
        g = to_ground(px, py, 0.0)
        r = r_px * per_pixel(px, py)
        bm.cylinder(parts, g, r * 0.5, h * 2.0, "grass_dark", sides=7, top_radius=r * 0.12)
    # One soft faceted brown rock on the far left, partly hidden by the green foothills.
    # One faceted brown crag on the far left, rounded, low (the picture's), its foot in the hills.
    for px, py, r_px, hp in [(25, 108, 100, 22), (85, 111, 70, 12)]:
        g = to_ground(px, py, 0.0)
        r = r_px * per_pixel(px, py) * 0.5
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(g[0], g[1], 0.0))
        crag = bpy.context.active_object
        crag.scale = (r, r * 0.8, hp * per_pixel(px, py) * 1.6)
        crag.rotation_euler[2] = rng.uniform(0, 6.28)
        for v in crag.data.vertices:
            v.co *= rng.uniform(0.85, 1.12)
        crag.data.materials.append(bm.mat("rock"))
        for poly in crag.data.polygons:
            poly.use_smooth = False
        parts.append(crag)
    # Fields.
    for x0, y0, x1, y1 in [(112, 128, 200, 148), (486, 250, 600, 296), (270, 138, 330, 160)]:
        a = to_ground(x0, y1, 0.2)
        b = to_ground(x1, y0, 0.2)
        bm.box(parts, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.26), (abs(b[0] - a[0]), abs(b[1] - a[1]), 0.03), "field")
    # Woods: a dense belt behind the left shore and round the town, clumps on the right.
    # A dense belt of conifers along the far ridge on the left, against the sky.
    for _ in range(260):
        px, py = rng.uniform(-40, 220), rng.uniform(104, 122)
        if 120 < px < 200 and py > 118:
            continue
        g = stand(px, py)
        tree(parts, g, 16 * per_pixel(px, py) * rng.uniform(0.8, 1.25))
    # The conifer clump on the hill behind the castle, up to the town.
    for _ in range(140):
        px, py = rng.uniform(250, 318), rng.uniform(70, 145)
        if py > 128 and px < 285:
            continue
        g = stand(px, py)
        tree(parts, g, 10 * per_pixel(px, py) * rng.uniform(0.8, 1.25))
    # A dense dark stand of conifers on the right, with a few dead poles.
    for _ in range(55):
        px, py = rng.uniform(498, 660), rng.uniform(165, 226)
        g = to_ground(px, py, 0.2)
        tree(parts, g, 27 * per_pixel(px, py) * rng.uniform(0.85, 1.25))
    for _ in range(6):
        px, py = rng.uniform(560, 640), rng.uniform(205, 240)
        g = to_ground(px, py, 0.2)
        bm.box(parts, (g[0], g[1], 0.2 + 0.4), (0.06, 0.06, 0.8), "timber")
    # Conifers on the slopes and a dense clump on the hill behind the castle, standing on the rising land.
    bm.join(parts, "country")
    # The castle, the kontor and the market.
    # At three-quarter view, its right side receding, as the picture shows it.
    place_model(bm.castle("castle"), (250, 180), 92, turn=-0.6)
    # The kontor shows its long side, its roof's slope to the front.
    place_model(bm.kontor("kontor"), (333, 190), 46, turn=-0.4)
    parts = []
    awnings = ["awning_red", "awning_white", "awning_blue", "awning_red", "awning_white", "awning_blue", "awning_red"]
    # Stalls in an arc round an open square on the grass, as the picture's market.
    for k, (px, py) in enumerate([(372, 162), (392, 158), (423, 159), (446, 162), (472, 168), (466, 181), (360, 176)]):
        g = to_ground(px, py, 0.2)
        stall(parts, g, 22 * per_pixel(px, py), awnings[k % len(awnings)])
    # Goods in the square: crates of oranges, green produce, sacks, a log pile.
    for px, py, colour in [(405, 180, "goods_orange"), (432, 184, "grass_c"), (418, 190, "wood"), (440, 174, "goods_orange"),
                           (390, 190, "timber"), (455, 190, "wood")]:
        g = to_ground(px, py, 0.2)
        k = per_pixel(px, py)
        bm.box(parts, (g[0], g[1], 0.2 + 2.0 * k), (8 * k, 5 * k, 4 * k), "wood", turn=rng.uniform(-0.4, 0.4))
        bm.box(parts, (g[0], g[1], 0.2 + 4.6 * k), (7 * k, 4.2 * k, 1.4 * k), colour, turn=rng.uniform(-0.4, 0.4))
    # People: a coat and a head, in the picture's mixed colours.
    for _ in range(28):
        px, py = rng.uniform(362, 482), rng.uniform(166, 200)
        g = to_ground(px, py, 0.2)
        k = per_pixel(px, py)
        coat = rng.choice(["awning_red", "awning_blue", "timber", "plaster_warm", "grass_d"])
        bm.box(parts, (g[0], g[1], 0.2 + 2.0 * k), (1.8 * k, 1.4 * k, 4.0 * k), coat)
        bm.box(parts, (g[0], g[1], 0.2 + 4.6 * k), (1.3 * k, 1.3 * k, 1.3 * k), "skin")
    bm.join(parts, "market")
    # The town wall as the picture has it: angled segments folding along the hill, each catching the
    # light differently, a wedge buttress at every fold, its top stepping down with the slope, and a
    # gatehouse of two towers round an arch (the user, 2026-11-14: "the one in the picture follows
    # the terrain"; ours was a flat band).
    parts = []
    thick = 0.45
    pts = []
    for k, px in enumerate(range(290, 760, 46)):
        g = to_ground(px, wall_y(px), 0.2)
        fold = (0.95 if k % 2 else -0.7) * (1.0 if px < 640 else 0.7)
        pts.append((g[0], g[1] + fold, px))
    for (ax, ay, apx), (bx, by, bpx) in zip(pts, pts[1:]):
        mpx = (apx + bpx) / 2
        hgt = (25 + 13 * (mpx - 290) / 400) * per_pixel(mpx, wall_y(mpx))
        za, zb = 0.15 + 0.25 * (1 - (apx - 290) / 470), 0.15 + 0.25 * (1 - (bpx - 290) / 470)
        nx, ny = -(by - ay), bx - ax
        ln = math.hypot(nx, ny)
        nx, ny = nx / ln * thick / 2, ny / ln * thick / 2
        v = [(ax - nx, ay - ny, za - 0.3), (bx - nx, by - ny, zb - 0.3), (bx + nx, by + ny, zb - 0.3), (ax + nx, ay + ny, za - 0.3),
             (ax - nx, ay - ny, za + hgt), (bx - nx, by - ny, zb + hgt), (bx + nx, by + ny, zb + hgt), (ax + nx, ay + ny, za + hgt)]
        bm.mesh(parts, v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "wall_stone")
        length = math.hypot(bx - ax, by - ay)
        turn = math.atan2(by - ay, bx - ax)
        n = max(2, int(length / 0.3))
        for k in range(0, n, 2):
            t = (k + 0.5) / n
            bm.box(parts, (ax + (bx - ax) * t - nx * 0.8, ay + (by - ay) * t - ny * 0.8, za + (zb - za) * t + hgt + 0.08),
                   (0.15, 0.1, 0.16), "wall_stone", turn=turn)
        # A wedge buttress at the fold, sloping out at the foot.
        bw = [(ax - nx, ay - ny, za - 0.3), (ax - nx * 2.6, ay - ny * 2.6, za - 0.3), (ax - nx, ay - ny, za + hgt * 0.95)]
        side = (-(by - ay) / length * 0.12, (bx - ax) / length * 0.12)
        wv = bw + [(x + (bx - ax) / length * 0.18, y + (by - ay) / length * 0.18, z) for x, y, z in bw]
        bm.mesh(parts, wv, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)], "wall_stone_dark")
    # The gatehouse: two square towers round an arch, standing proud of the wall.
    gx, gy, _ = to_ground(400, wall_y(400), 0.2)
    gh = 34 * per_pixel(400, wall_y(400))
    for dx in (-0.55, 0.55):
        bm.box(parts, (gx + dx, gy - 0.1, 0.2 + gh * 0.55), (0.55, 0.75, gh * 1.1), "wall_stone_dark")
        bm.crenels(parts, (gx + dx, gy - 0.46, 0.2 + gh * 1.1), 0.55, 0.08, 0.16, "wall_stone_dark", along_x=True, every=0.14)
    bm.box(parts, (gx, gy - 0.05, 0.2 + gh * 0.8), (0.6, 0.6, gh * 0.4), "wall_stone_dark")
    bm.box(parts, (gx, gy - 0.36, 0.2 + gh * 0.3), (0.42, 0.03, gh * 0.6), "window")
    bm.cylinder(parts, (gx, gy - 0.355, 0.2 + gh * 0.6), 0.21, 0.03, "window", sides=12).rotation_euler = (math.pi / 2, 0, 0)
    bm.join(parts, "wall")
    # The town on its hill: a slope rising in the world behind the wall, and the houses standing on it
    # row by row, each the width the picture gives a house there (the reviewer, 2026-11-14: one
    # organic cluster climbing a hill, houses half again larger, a green gap in the middle).
    feet = [to_ground(x, wall_y(x), 0.2) for x in range(280, 740, 20)]

    def behind(xw):
        for (ax, ay, _), (bx, by, _) in zip(feet, feet[1:]):
            if ax <= xw <= bx:
                return ay + (by - ay) * (xw - ax) / max(bx - ax, 1e-6)
        return feet[0][1] if xw < feet[0][0] else feet[-1][1]

    slope = 0.75
    def hill_z(d):
        return 0.45 + slope * d

    # How far back the town reaches: until its ground stands at the picture's skyline.
    mid_x = to_ground(470, 140, 0.2)[0]
    depth = 1.0
    while to_picture(mid_x, behind(mid_x) + depth, hill_z(depth))[1] > 62 and depth < 80:
        depth += 0.25
    parts = []
    xs = [feet[0][0] + (feet[-1][0] + 6 - feet[0][0]) * k / 24 for k in range(25)]
    ds = [0.25 + depth * k / 10 for k in range(11)]
    grid = [[(x, behind(x) + d, hill_z(d)) for x in xs] for d in ds]
    verts = [v for row in grid for v in row]
    n = len(xs)
    faces = [(r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c) for r in range(len(ds) - 1) for c in range(n - 1)]
    bm.mesh(parts, verts, faces, "grass_dark")
    bm.join(parts, "town_hill")

    def pixels_per_unit(x, y, z):
        a = to_picture(x, y, z)
        b = to_picture(x + 1.0, y, z)
        return max(abs(b[0] - a[0]), 1e-3)

    roofs = ["roof_deep", "roof_maroon", "roof_deep", "roof_brown", "roof_greybrown", "roof_deep", "roof_brown", "roof_maroon", "roof_tan", "roof_deep"]
    plasters = ["plaster_warm", "plaster_warm", "plaster_dim", "plaster_cream"]
    count = 0
    d = 0.9
    while d < depth - 0.3:
        x = xs[0] + rng.uniform(0, 0.6)
        row_deep = 0.0
        while x < xs[-1]:
            y = behind(x) + d + rng.uniform(-0.15, 0.15)
            z = hill_z(d)
            px_x, px_y = to_picture(x, y, z)
            if px_y > wall_y(px_x) - 14:
                x += 0.5
                continue
            if px_x < 306 or (452 < px_x < 476 and px_y < 92):
                x += 0.8
                continue  # the green gap the picture has on the hill
            wide = rng.uniform(19, 28)
            w = wide / pixels_per_unit(x, y, z)
            side_on = rng.random() < 0.55
            h = bm.house("house_%d" % count, rng.uniform(0.9, 1.2), rng.uniform(1.2, 1.7), rng.choice([1, 1, 2]),
                         rng.choice(roofs), rng.choice(plasters), framed=False)
            h.rotation_euler[2] = (math.pi / 2 if side_on else 0.0) + rng.uniform(-0.35, 0.35)
            r = h.rotation_euler[2]
            seen = abs(h.dimensions.x * math.cos(r)) + abs(h.dimensions.y * math.sin(r))
            k = w / max(seen, 0.001)
            h.scale = (k, k, k)
            h.location = (x, y, z - 0.05)
            row_deep = max(row_deep, (abs(h.dimensions.y * math.cos(r)) + abs(h.dimensions.x * math.sin(r))) * k)
            x += w * rng.uniform(0.7, 0.9)
            count += 1
        d += max(row_deep * 0.75, 0.4)
    # The piers and the five ships for sale, and two far off on the left.
    parts = []
    pier(parts, (255, 231), (424, 213))
    lower_model = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "lower_hulls.glb")
    use_lower = os.path.exists(lower_model)
    if not use_lower:
        pier(parts, (268, 292), (432, 289))
        pier(parts, (272, 280), (272, 305), 9)
    bm.join(parts, "piers")
    # The ships: the lofted model (build_models.ship), bow to the left and a little towards the
    # viewer as the picture's, each as long as the picture draws it.
    # Each hull type its own model, as the picture's five ships differ: a galleon with a high stern and
    # gun ports, a long fine frigate with three tiers of sail, a round pale fluyt, a small two-masted
    # brig, a light corvette (the user, 2026-11-14: "all the ships seem to use the same model").
    models = {k: bm.ship(k, **v) for k, v in SHIP_KINDS.items()}
    for m in models.values():
        m.location = (0, 0, -100)
    for foot, length, kind in [((232, 263), 80, "frigate"), ((300, 256), 64, "corvette"), ((358, 251), 52, "brig"),
                               ((312, 340), 84, "galleon"), ((380, 328), 50, "fluyt"), ((22, 180), 24, "corvette"),
                               ((32, 174), 24, "brig")]:
        if use_lower and kind in ("galleon", "fluyt") and foot[1] > 300:
            continue  # drawn by the user's model of the lower pier
        src = models[kind]
        obj = src.copy()
        bpy.context.collection.objects.link(obj)
        g = to_ground(*foot, 0.0)
        turn = math.pi + 0.3
        seen = abs(src.dimensions.x * math.cos(turn)) + abs(src.dimensions.y * math.sin(turn))
        k = length * per_pixel(*foot) / max(seen, 0.001)
        obj.scale = (k, k, k)
        obj.rotation_euler[2] = turn
        obj.location = (g[0], g[1], 0.0)
    if use_lower:
        # The user's Tripo model of the lower pier with the galleon and the fluyt (2026-11-14), set where
        # the picture draws them and as wide.
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(lower_model))
        model = bpy.context.selected_objects[0]
        # By the whole model's width (0.985 before its sails and pier were cut away).
        k = LOWER_WIDTH_PX * per_pixel(*LOWER_AT) / 0.985
        model.scale = (k, k, k)
        g = to_ground(*LOWER_AT, 0.0)
        model.location = (g[0], g[1], -0.02)
        model.rotation_euler[0] = math.radians(LOWER_TILT)
        # The hulls are the user's; their rigs and a slim pier are ours, built in the model's own space
        # (bow towards -x there) and parented to it, so they follow its place, size and tilt.
        parts = []
        for x0, x1, deck, kind in LOWER_HULLS:
            rig(parts, x0, x1, LOWER_HULL_Y, deck, kind)
        pier_parts = []
        rig_obj = bm.join(parts, "lower_rigs")
        rig_obj.parent = model
        # A slim plank pier behind the ships, in model space too.
        for x_a, x_b, y in ((-0.47, 0.47, 0.05),):
            bm.box(pier_parts, ((x_a + x_b) / 2, y, 0.035), (x_b - x_a, 0.05, 0.008), "wood")
            n = 16
            for i in range(n + 1):
                xx = x_a + (x_b - x_a) * i / n
                for dy in (-0.025, 0.025):
                    bm.box(pier_parts, (xx, y + dy, 0.015), (0.008, 0.008, 0.045), "timber")
        bm.box(pier_parts, (-0.43, -0.02, 0.035), (0.05, 0.14, 0.008), "wood")
        pier_obj = bm.join(pier_parts, "lower_pier")
        pier_obj.parent = model
    # The yard: scaffolding on the shore by the field, timber on the beach.
    parts = []
    base = to_ground(452, 285, 0.2)
    step = 36 * per_pixel(452, 285) / 4
    for i in range(4):
        for side in (-1, 1):
            bm.box(parts, (base[0] + (i - 1.5) * step, base[1] + side * step * 1.2, 0.2 + step * 2.2),
                   (0.07, 0.07, step * 4.4), "timber")
    bm.box(parts, (base[0], base[1], 0.2 + step * 3.2), (step * 4, step * 2.6, 0.05), "timber")
    # A thick criss-cross heap of logs on the beach, and a fenced crib beside the yard.
    for i in range(16):
        g = to_ground(rng.uniform(530, 610), rng.uniform(306, 322), 0.2)
        layer = i // 5
        log = bm.box(parts, (g[0], g[1], 0.25 + layer * 0.08), (45 * per_pixel(570, 314), 0.08, 0.08), "timber",
                     turn=rng.uniform(-0.6, 0.6))
    for k in range(12):
        t = k / 11
        g = to_ground(462 + 38 * t, 312 - 26 * t, 0.2)
        bm.box(parts, (g[0], g[1], 0.2 + 0.3), (0.07, 0.07, 0.6), "timber")
    a = to_ground(462, 312, 0.2)
    b = to_ground(500, 286, 0.2)
    for z in (0.35, 0.6):
        bm.box(parts, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.2 + z), (math.hypot(b[0] - a[0], b[1] - a[1]), 0.05, 0.05),
               "timber", turn=math.atan2(b[1] - a[1], b[0] - a[0]))
    bm.join(parts, "yard")


def render(path):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    # The picture's pale sky, (0.68, 0.84, 0.87) on screen.
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    sky = nodes["Background"]
    sky.inputs["Color"].default_value = (0.43, 0.68, 0.74, 1.0)
    sky.inputs["Strength"].default_value = 1.0
    # The sky's blue only for what the camera sees; the scene is lit by a warmer, dimmer fill, as the
    # picture's colours are warm (measured against it, 2026-11-14).
    fill = nodes.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (0.62, 0.58, 0.52, 1.0)
    fill.inputs["Strength"].default_value = 0.6
    rays = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(rays.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(fill.outputs["Background"], mix.inputs[1])
    links.new(sky.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], nodes["World Output"].inputs["Surface"])
    scene.world = world
    # A warm, lower sun from the upper left: a light and a dark side on everything, longer shadows
    # (the reviewer, 2026-11-14: the render read flat and unlit).
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(58), math.radians(0), math.radians(-55)))
    sun = bpy.context.active_object.data
    sun.energy = 2.4
    sun.color = (1.0, 0.93, 0.82)
    sun.angle = math.radians(14)
    sun.use_shadow = True
    eevee = scene.eevee
    for attr, value in (("use_gtao", True), ("gtao_distance", 1.5), ("use_raytracing", True), ("use_shadows", True),
                        ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("use_fast_gi", True)):
        try:
            setattr(eevee, attr, value)
        except (AttributeError, TypeError):
            pass
    bpy.context.active_object.data.color = (1.0, 0.96, 0.9)
    bpy.ops.object.camera_add(location=EYE, rotation=(math.radians(PITCH), 0, 0))
    scene.camera = bpy.context.active_object
    scene.camera.data.lens = LENS
    scene.camera.data.sensor_width = SENSOR
    scene.camera.data.sensor_fit = "HORIZONTAL"
    scene.camera.data.clip_end = 500
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.view_settings.view_transform = "Standard"
    # Ink lines round every shape, as the picture draws them.
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 0.5
    settings = bpy.context.view_layer.freestyle_settings
    lineset = settings.linesets[0] if settings.linesets else settings.linesets.new("ink")
    lineset.select_by_visibility = True
    lineset.select_silhouette = True
    lineset.select_border = True
    lineset.select_crease = True
    if "no_ink" in bpy.data.collections:
        lineset.select_by_collection = True
        lineset.collection = bpy.data.collections["no_ink"]
        lineset.collection_negation = "EXCLUSIVE"
    if lineset.linestyle is None:
        lineset.linestyle = bpy.data.linestyles.new("ink")
    lineset.linestyle.color = (0.10, 0.08, 0.07)
    lineset.linestyle.alpha = 0.75
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[0] if argv else ".shots/blender/harbor.png")
    build()
    render(out)
    print("RENDERED", out)
