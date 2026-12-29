"""Low-poly buildings and bridges for the town views (tools/blender/town_view.py), built here from
boxes and slopes rather than taken from Tripo models: the user found the Tripo houses' roofs wrong and
the cities too alike (2026-12-11). The original's houses (MBACK) are pale stone under steep crimson
roofs of visible tile rows, a chimney each; its cities add tall gabled town houses, long halls and a
tower here and there; its bridges are wooden footbridges, a ramp up from each bank to a level span on
X-braced trestles, rails on both sides.

Every builder returns a Mesh (vertices, faces and one sRGB colour per face) in its own frame: standing
on z 0, its middle at the origin, its ridge along y. A house's longer side is about one unit, as the
Tripo houses were, so town_view.py's sizes still hold.

    Blender -b -P tools/blender/town_buildings.py -- OUT.png

renders the whole set in a row at the town view's slant, for judging them by eye.
"""
import math
import random

# The original's roofs are a warm red, green a little above blue (MBACK's roof pixels run R:G:B
# about 76:24:20).
ROOFS = [(160, 50, 40), (148, 44, 36), (172, 58, 46), (138, 46, 38), (156, 56, 42), (130, 52, 42)]
# Pale stone, a little greyer and darker than white, as the original's walls stand against its ground.
WALLS = [(190, 180, 156), (202, 196, 178), (180, 168, 144), (190, 176, 142), (170, 164, 150), (210, 204, 188)]
TIMBER = (84, 60, 44)
BRICK = [(156, 84, 62), (142, 74, 56), (168, 98, 70)]
WINDOW = (50, 46, 44)
DOOR = (96, 66, 44)
CHIMNEY = (146, 132, 118)
STONE = (176, 168, 150)
COPPER = (96, 140, 118)
SLATE = (84, 88, 96)
WOOD = (96, 68, 46)
WOOD_DARK = (70, 48, 34)


def shade(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


class Mesh:
    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def face(self, pts, colour):
        base = len(self.v)
        self.v.extend(tuple(float(x) for x in p) for p in pts)
        self.f.append(tuple(range(base, base + len(pts))))
        self.c.append(tuple(colour))

    def box(self, lo, hi, colour, top=None, bottom=False):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        self.face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], colour)
        self.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], colour)
        self.face([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], colour)
        self.face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], colour)
        self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top or colour)
        if bottom:
            self.face([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], colour)

    def beam(self, a, b, thick, colour):
        """A square post from point a to point b."""
        ax, ay, az = a
        bx, by, bz = b
        dx, dy, dz = bx - ax, by - ay, bz - az
        n = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        d = (dx / n, dy / n, dz / n)
        # Two directions across it.
        up = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = (d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0])
        un = math.sqrt(sum(x * x for x in u))
        u = tuple(x / un * thick / 2 for x in u)
        w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        wn = math.sqrt(sum(x * x for x in w)) or 1.0
        w = tuple(x / wn * thick / 2 for x in w)
        corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        ring = lambda p: [tuple(p[i] + s * u[i] + t * w[i] for i in range(3)) for s, t in corners]
        A, B = ring(a), ring(b)
        for i in range(4):
            j = (i + 1) % 4
            self.face([A[i], A[j], B[j], B[i]], colour)
        self.face(B, colour)

    def add(self, other, dx=0.0, dy=0.0, dz=0.0, turn=0.0):
        cos, sin = math.cos(turn), math.sin(turn)
        base = len(self.v)
        for x, y, z in other.v:
            self.v.append((x * cos - y * sin + dx, x * sin + y * cos + dy, z + dz))
        self.f.extend(tuple(base + i for i in f) for f in other.f)
        self.c.extend(other.c)


def gable_roof(m, w, l, h, pitch, colour, eave=0.07, verge=0.06, rows=6, gable_overhang=True, lift=0.012):
    """A gable roof over a w x l footprint whose walls are h high, its ridge along y: each slope in rows
    of tiles from the eave up, each row's lower edge standing a little proud of the one below (a dark
    step between them), boards along its edges."""
    t = math.tan(pitch)
    rise = w / 2 * t
    ridge = h + rise
    yo = l / 2 + (verge if gable_overhang else 0.0)
    nx = math.sin(pitch)
    nz = math.cos(pitch)
    for side in (-1, 1):
        x_eave = side * (w / 2 + eave)
        z_eave = h - eave * t
        prev = None
        for k in range(rows):
            s0, s1 = k / rows, (k + 1) / rows
            xa, za = x_eave * (1 - s0), z_eave + (ridge - z_eave) * s0
            xb, zb = x_eave * (1 - s1), z_eave + (ridge - z_eave) * s1
            lx, lz = side * nx * lift, nz * lift
            lower = [(xa + lx, -yo, za + lz), (xa + lx, yo, za + lz)]
            upper = [(xb, -yo, zb), (xb, yo, zb)]
            c = shade(colour, 1 + ((k * 37) % 7 - 3) * 0.018)
            m.face([lower[0], lower[1], upper[1], upper[0]], c)
            if prev is not None:
                m.face([prev[0], prev[1], lower[1], lower[0]], shade(colour, 0.55))
            prev = upper
        # The eave's board.
        m.face([(x_eave, -yo, z_eave - 0.035), (x_eave, yo, z_eave - 0.035), (x_eave + side * nx * lift, yo, z_eave + nz * lift),
                (x_eave + side * nx * lift, -yo, z_eave + nz * lift)], shade(colour, 0.5))
        # The verge boards at the gables.
        for y in (-yo, yo):
            m.face([(x_eave, y, z_eave - 0.035), (0, y, ridge - 0.035), (0, y, ridge + lift), (x_eave, y, z_eave + lift)], shade(colour, 0.62))
    # The ridge's cap.
    m.face([(-0.02, -yo, ridge + 0.006), (0.02, -yo, ridge + 0.006), (0.02, yo, ridge + 0.006), (-0.02, yo, ridge + 0.006)], shade(colour, 0.7))
    return ridge


def windows_on(m, face_axis, at, span, z_from, storeys, storey_h, colour=WINDOW, width=0.07, tall=0.11, gap=0.24, door=False, outward=1,
               timber=None):
    """Windows on a wall: face_axis 'x' (the wall at x = at, running along y over span) or 'y'; a row
    on each storey; a door in the middle of the bottom row when door is True; timber, a colour, draws
    the half-timbering's beams between them."""
    count = max(1, int(span / gap))
    step = span / count
    o = 0.004 * outward

    def put(u0, u1, z0, z1, c):
        if face_axis == "x":
            m.face([(at + o, u0, z0), (at + o, u1, z0), (at + o, u1, z1), (at + o, u0, z1)], c)
        else:
            m.face([(u0, at + o, z0), (u1, at + o, z0), (u1, at + o, z1), (u0, at + o, z1)], c)

    for s in range(storeys):
        zc = z_from + storey_h * (s + 0.55)
        for i in range(count):
            uc = -span / 2 + step * (i + 0.5)
            if door and s == 0 and i == count // 2:
                put(uc - 0.05, uc + 0.05, z_from, z_from + 0.19, DOOR)
                continue
            put(uc - width / 2, uc + width / 2, zc - tall / 2, zc + tall / 2, colour)
        if timber is not None:
            zb = z_from + storey_h * s
            put(-span / 2, span / 2, zb, zb + 0.022, timber)
            for i in range(count + 1):
                uc = -span / 2 + step * i
                put(uc - 0.012, uc + 0.012, zb, zb + storey_h, timber)
            if s == storeys - 1:
                put(-span / 2, span / 2, zb + storey_h - 0.022, zb + storey_h, timber)


def house(rng, w=None, l=None, storeys=None, pitch=None, timbered=None, roof=None, wall=None, chimney=True):
    """A house: stone or half-timbered walls of one to three storeys under a steep gable roof."""
    m = Mesh()
    storeys = storeys or rng.choice([1, 2, 2, 2])
    storey_h = 0.34
    h = storeys * storey_h + 0.04
    l = l or rng.uniform(0.82, 1.18)
    w = w or l * rng.uniform(0.58, 0.72)
    pitch = pitch or math.radians(rng.uniform(50, 58))
    timbered = rng.random() < 0.28 if timbered is None else timbered
    wall = wall or (rng.choice(WALLS[1::2] + [WALLS[5]]) if timbered else rng.choice(WALLS))
    roof = roof or rng.choice(ROOFS)
    m.box((-w / 2, -l / 2, 0), (w / 2, l / 2, h), wall)
    rise = w / 2 * math.tan(pitch)
    for y, s in ((-l / 2, -1), (l / 2, 1)):
        m.face([(-w / 2, y, h), (w / 2, y, h), (0, y, h + rise)], shade(wall, 0.97))
        windows_on(m, "y", y, w * 0.8, 0.0, storeys, storey_h, outward=s, timber=TIMBER if timbered else None)
        # A small window up in the gable.
        m.face([(-0.03, y + 0.004 * s, h + rise * 0.3), (0.03, y + 0.004 * s, h + rise * 0.3), (0.03, y + 0.004 * s, h + rise * 0.3 + 0.08),
                (-0.03, y + 0.004 * s, h + rise * 0.3 + 0.08)], WINDOW)
    for x, s in ((-w / 2, -1), (w / 2, 1)):
        windows_on(m, "x", x, l * 0.86, 0.0, storeys, storey_h, outward=s, door=(s == 1), timber=TIMBER if timbered else None)
    ridge = gable_roof(m, w, l, h, pitch, roof)
    if chimney:
        cx = rng.choice([-1, 1]) * w * rng.uniform(0.12, 0.22)
        cy = rng.uniform(-0.3, 0.3) * l
        m.box((cx - 0.045, cy - 0.045, h + rise * 0.4), (cx + 0.045, cy + 0.045, ridge + 0.1), CHIMNEY, top=shade(CHIMNEY, 0.45))
    return m


def stepped_gable(m, y, w, h, pitch, colour, s, steps=None, rng=None):
    """A stepped gable wall at y (facing s, -1 or 1) standing above a roof of the given pitch."""
    steps = steps or 4
    rise = w / 2 * math.tan(pitch)
    dx = w / 2 / steps
    dz = rise * 1.08 / steps
    t = 0.05
    y0, y1 = (y, y + t * s) if s > 0 else (y + t * s, y)
    for k in range(steps):
        x0 = -w / 2 + k * dx
        m.box((x0, y0, h + k * dz), (-x0, y1, h + (k + 1) * dz + (0.06 if k == steps - 1 else 0.0)), colour, top=shade(colour, 0.8))
    # Its top's pinnacle.
    m.box((-0.03, y0, h + steps * dz + 0.06), (0.03, y1, h + steps * dz + 0.16), colour)


def town_house(rng, storeys=None, brick=None):
    """A tall town house of the Hansa towns, its stepped gable to the front (y = -l/2): two or three
    storeys, rendered stone or brick."""
    m = Mesh()
    storeys = storeys or rng.choice([2, 3, 3])
    storey_h = 0.34
    h = storeys * storey_h + 0.04
    w = rng.uniform(0.55, 0.7)
    l = rng.uniform(0.85, 1.1)
    pitch = math.radians(rng.uniform(55, 60))
    brick = rng.random() < 0.4 if brick is None else brick
    wall = rng.choice(BRICK) if brick else rng.choice(WALLS)
    roof = rng.choice(ROOFS)
    m.box((-w / 2, -l / 2, 0), (w / 2, l / 2, h), wall)
    for x, s in ((-w / 2, -1), (w / 2, 1)):
        windows_on(m, "x", x, l * 0.86, 0.0, storeys, storey_h, outward=s)
    for y, s in ((-l / 2, -1), (l / 2, 1)):
        windows_on(m, "y", y + 0.05 * s, w * 0.8, 0.0, storeys, storey_h, outward=s, door=(s == -1), gap=0.18)
        stepped_gable(m, y, w, h, pitch, wall, s)
        rise = w / 2 * math.tan(pitch)
        for z in (h + rise * 0.15, h + rise * 0.55):
            yy = y + 0.054 * s
            m.face([(-0.035, yy, z), (0.035, yy, z), (0.035, yy, z + 0.1), (-0.035, yy, z + 0.1)], WINDOW)
    gable_roof(m, w, l, h, pitch, roof, verge=0.0, gable_overhang=False)
    return m


def hall(rng, l=None, storeys=3):
    """A long hall (a guild hall, a warehouse): three storeys under a long roof, stepped gables at
    its ends, and a little turret on the ridge."""
    m = Mesh()
    storey_h = 0.36
    h = storeys * storey_h + 0.04
    l = l or rng.uniform(1.9, 2.4)
    w = rng.uniform(0.85, 1.0)
    pitch = math.radians(rng.uniform(52, 56))
    brick = rng.random() < 0.5
    wall = rng.choice(BRICK) if brick else rng.choice(WALLS)
    roof = rng.choice(ROOFS)
    m.box((-w / 2, -l / 2, 0), (w / 2, l / 2, h), wall)
    for x, s in ((-w / 2, -1), (w / 2, 1)):
        windows_on(m, "x", x, l * 0.9, 0.0, storeys, storey_h, outward=s, door=(s == 1), tall=0.14)
    for y, s in ((-l / 2, -1), (l / 2, 1)):
        windows_on(m, "y", y + 0.05 * s, w * 0.8, 0.0, storeys, storey_h, outward=s, gap=0.2, tall=0.14)
        stepped_gable(m, y, w, h, pitch, wall, s, steps=5)
    ridge = gable_roof(m, w, l, h, pitch, roof, verge=0.0, gable_overhang=False, rows=8)
    if rng.random() < 0.6:
        cap = rng.choice([COPPER, SLATE])
        m.box((-0.1, -0.1, ridge - 0.15), (0.1, 0.1, ridge + 0.22), wall)
        _spire(m, 0.12, ridge + 0.22, 0.42, cap)
    return m


def _spire(m, half, z, tall, colour, sides=4):
    """A pointed roof, `sides` faces round, `half` from its middle to a side, on z."""
    top = (0.0, 0.0, z + tall)
    corners = [(half * math.cos(math.tau * (i + 0.5) / sides) * math.sqrt(2) if sides == 4 else half * math.cos(math.tau * i / sides),
                half * math.sin(math.tau * (i + 0.5) / sides) * math.sqrt(2) if sides == 4 else half * math.sin(math.tau * i / sides), z)
               for i in range(sides)]
    for i in range(sides):
        m.face([corners[i], corners[(i + 1) % sides], top], shade(colour, 1.0 + (i % 2) * 0.06))


def tower(rng, tall=None, half=None):
    """A square tower, stone or brick, under a tall pointed roof of copper or slate."""
    m = Mesh()
    half = half or rng.uniform(0.24, 0.3)
    tall = tall or rng.uniform(1.6, 2.2)
    wall = rng.choice([STONE] + BRICK)
    m.box((-half, -half, 0), (half, half, tall), wall)
    for k in range(3):
        z = tall * (0.35 + 0.22 * k)
        for s in (-1, 1):
            m.face([(-0.03, s * (half + 0.004), z), (0.03, s * (half + 0.004), z), (0.03, s * (half + 0.004), z + 0.12), (-0.03, s * (half + 0.004), z + 0.12)], WINDOW)
            m.face([(s * (half + 0.004), -0.03, z), (s * (half + 0.004), 0.03, z), (s * (half + 0.004), 0.03, z + 0.12), (s * (half + 0.004), -0.03, z + 0.12)], WINDOW)
    m.box((-half - 0.03, -half - 0.03, tall), (half + 0.03, half + 0.03, tall + 0.05), shade(wall, 0.85))
    _spire(m, half + 0.03, tall + 0.05, half * rng.uniform(3.0, 4.2), rng.choice([COPPER, SLATE, ROOFS[0]]), sides=rng.choice([4, 8]))
    return m


def church(rng):
    """A church: a tall nave under a steep red roof, a choir lower behind it, and a west tower with a
    copper spire at its front (y = -l/2)."""
    m = Mesh()
    w, l, h = 0.9, 1.8, 0.95
    pitch = math.radians(56)
    wall = STONE
    m.box((-w / 2, -l / 2, 0), (w / 2, l / 2, h), wall)
    rise = w / 2 * math.tan(pitch)
    m.face([(-w / 2, l / 2, h), (w / 2, l / 2, h), (0, l / 2, h + rise)], wall)
    for x, s in ((-w / 2, -1), (w / 2, 1)):
        for i in range(4):
            y = -l / 2 + l * (i + 0.6) / 4.4
            m.face([(x + 0.004 * s, y - 0.05, 0.25), (x + 0.004 * s, y + 0.05, 0.25), (x + 0.004 * s, y + 0.05, 0.72), (x + 0.004 * s, y - 0.05, 0.72)], WINDOW)
    gable_roof(m, w, l, h, pitch, ROOFS[0], rows=8)
    # The choir.
    cw, cl, ch = 0.64, 0.55, 0.75
    m.box((-cw / 2, l / 2 - 0.05, 0), (cw / 2, l / 2 + cl, ch), wall)
    choir = Mesh()
    gable_roof(choir, cw, cl + 0.05, ch, pitch, ROOFS[3], rows=5)
    crise = cw / 2 * math.tan(pitch)
    choir.face([(-cw / 2, (cl + 0.05) / 2, ch), (cw / 2, (cl + 0.05) / 2, ch), (0, (cl + 0.05) / 2, ch + crise)], wall)
    m.add(choir, dy=l / 2 + cl / 2 - 0.025)
    # The tower.
    half = 0.3
    tall = 2.0
    ty = -l / 2 - half + 0.06
    m.box((-half, ty - half, 0), (half, ty + half, tall), wall)
    for z in (0.9, 1.5):
        m.face([(-0.04, ty - half - 0.004, z), (0.04, ty - half - 0.004, z), (0.04, ty - half - 0.004, z + 0.2), (-0.04, ty - half - 0.004, z + 0.2)], WINDOW)
        m.face([(half + 0.004, ty - 0.04, z), (half + 0.004, ty + 0.04, z), (half + 0.004, ty + 0.04, z + 0.2), (half + 0.004, ty - 0.04, z + 0.2)], WINDOW)
    m.face([(-0.07, ty - half - 0.004, 0), (0.07, ty - half - 0.004, 0), (0.07, ty - half - 0.004, 0.28), (-0.07, ty - half - 0.004, 0.28)], DOOR)
    m.box((-half - 0.03, ty - half - 0.03, tall), (half + 0.03, ty + half + 0.03, tall + 0.05), shade(wall, 0.85))
    spire = Mesh()
    _spire(spire, half + 0.03, 0.0, 1.3, COPPER, sides=8)
    m.add(spire, dy=ty, dz=tall + 0.05)
    return m


def bridge(length, high=None, width=0.5):
    """A wooden footbridge along x, `length` from bank to bank: a ramp up from each end to a level span
    on X-braced trestles, its legs down into the river, rails on both sides."""
    m = Mesh()
    high = high or min(0.42, max(0.24, length * 0.075))
    ramp = length * 0.27
    x0, x1 = -length / 2, length / 2

    def deck_z(x):
        if x < x0 + ramp:
            return high * (x - x0) / ramp
        if x > x1 - ramp:
            return high * (x1 - x) / ramp
        return high

    # The deck in planks, a little apart in colour, and its edge below.
    n = max(8, int(length / 0.1))
    for i in range(n):
        a, b = x0 + length * i / n, x0 + length * (i + 1) / n
        za, zb = deck_z(a), deck_z(b)
        c = shade(WOOD, 1.0 + (0.08 if i % 2 else -0.04) + ((i * 13) % 5 - 2) * 0.02)
        m.face([(a, -width / 2, za), (b, -width / 2, zb), (b, width / 2, zb), (a, width / 2, za)], c)
        for y in (-width / 2, width / 2):
            m.face([(a, y, za - 0.05), (b, y, zb - 0.05), (b, y, zb), (a, y, za)], WOOD_DARK)
    # The rails: posts and two rails along each side, following the deck.
    posts = max(4, int(length / 0.3))
    for y in (-width / 2 + 0.02, width / 2 - 0.02):
        pts = []
        for i in range(posts + 1):
            x = x0 + 0.04 + (length - 0.08) * i / posts
            z = deck_z(x)
            m.beam((x, y, z - 0.04), (x, y, z + 0.34), 0.035, WOOD_DARK)
            pts.append((x, z))
        for zoff in (0.17, 0.33):
            for (xa, za), (xb, zb) in zip(pts, pts[1:]):
                m.beam((xa, y, za + zoff), (xb, y, zb + zoff), 0.03, WOOD_DARK)
    # The trestles under the level span: legs at each end of it and between, X braces along each side
    # and across.
    span_x = [x0 + ramp, x1 - ramp]
    bays = max(1, int(round((span_x[1] - span_x[0]) / 0.9)))
    legs = [span_x[0] + (span_x[1] - span_x[0]) * i / bays for i in range(bays + 1)]
    foot = -0.35
    for x in legs:
        for y in (-width / 2 + 0.04, width / 2 - 0.04):
            m.beam((x, y, foot), (x, y, high - 0.04), 0.05, WOOD_DARK)
        m.beam((x, -width / 2 + 0.04, foot + 0.1), (x, width / 2 - 0.04, high - 0.08), 0.03, WOOD_DARK)
        m.beam((x, width / 2 - 0.04, foot + 0.1), (x, -width / 2 + 0.04, high - 0.08), 0.03, WOOD_DARK)
    for xa, xb in zip(legs, legs[1:]):
        for y in (-width / 2 + 0.02, width / 2 - 0.02):
            m.beam((xa, y, foot + 0.12), (xb, y, high - 0.07), 0.035, WOOD_DARK)
            m.beam((xb, y, foot + 0.12), (xa, y, high - 0.07), 0.035, WOOD_DARK)
    # A leg under each ramp's middle.
    for x in (x0 + ramp * 0.5, x1 - ramp * 0.5):
        for y in (-width / 2 + 0.04, width / 2 - 0.04):
            m.beam((x, y, foot), (x, y, deck_z(x) - 0.04), 0.045, WOOD_DARK)
    return m


def round_hut(rng):
    """The original's round huts (its sets 3 and 5): an eight-sided wall under a wide red roof with a
    small cap standing on its top, ragged at the eave."""
    m = Mesh()
    roof, wall = rng.choice(ROOFS), rng.choice(WALLS)
    sides, r, h = 8, rng.uniform(0.34, 0.4), rng.uniform(0.3, 0.38)
    ring = lambda radius, z: [(radius * math.cos(math.tau * (i + 0.5) / sides), radius * math.sin(math.tau * (i + 0.5) / sides), z) for i in range(sides)]
    foot, top = ring(r, 0.0), ring(r, h)
    for i in range(sides):
        j = (i + 1) % sides
        m.face([foot[i], foot[j], top[j], top[i]], shade(wall, 0.92 if i % 2 else 1.0))
        # A dark post at each corner.
        m.beam(foot[i], top[i], 0.03, TIMBER)
    capped = rng.random() < 0.7
    levels = [(r * 1.36, h - 0.06), (r * 0.98, h + 0.08), (r * 0.52, h + 0.22)]
    for k, ((r0, z0), (r1, z1)) in enumerate(zip(levels, levels[1:])):
        low, high = ring(r0, z0), ring(r1, z1)
        for i in range(sides):
            j = (i + 1) % sides
            m.face([low[i], low[j], high[j], high[i]], shade(roof, 1.0 - 0.05 * ((i + k) % 3)))
    base = levels[-1]
    if capped:
        neck = ring(base[0] * 0.9, base[1] + 0.05)
        low = ring(base[0], base[1])
        for i in range(sides):
            j = (i + 1) % sides
            m.face([low[i], low[j], neck[j], neck[i]], shade(wall, 0.7))
        base = (base[0] * 1.25, base[1] + 0.04)
    low = ring(*base)
    for i in range(sides):
        m.face([low[i], low[(i + 1) % sides], (0.0, 0.0, base[1] + base[0] * 0.55)], shade(roof, 1.0 - 0.05 * (i % 3)))
    a = math.tau * 0.5 / sides
    m.beam((0.0, r * math.cos(a) + 0.004, 0.0), (0.0, r * math.cos(a) + 0.004, h * 0.7), 0.1, DOOR)
    return m


def village_set(rng, count=18):
    return [house(rng) for _ in range(count)]


def city_set(rng):
    """The cities' buildings beyond the village houses, with how often each comes."""
    out = [(town_house(rng), 1.0) for _ in range(14)]
    out += [(house(rng, storeys=3, l=rng.uniform(1.0, 1.3)), 0.8) for _ in range(6)]
    out += [(hall(rng), 0.35) for _ in range(4)]
    out += [(tower(rng), 0.12) for _ in range(3)]
    return out


if __name__ == "__main__":
    # The set in rows, under the town view's light and slant (as town_view.py renders it).
    import sys

    import bpy
    from mathutils import Euler, Vector

    out = sys.argv[sys.argv.index("--") + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mat = bpy.data.materials.new("flat")
    mat.use_nodes = True
    attr = mat.node_tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92

    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    def put(mesh, at, turn=0.0, scale=1.4):
        me = bpy.data.meshes.new("b")
        me.from_pydata(mesh.v, [], mesh.f)
        col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
        k = 0
        for f, c in zip(mesh.f, mesh.c):
            for _ in f:
                col.data[k].color = (lin(c[0]), lin(c[1]), lin(c[2]), 1.0)
                k += 1
        me.materials.append(mat)
        ob = bpy.data.objects.new("b", me)
        ob.location = at
        ob.rotation_euler = (0, 0, turn)
        ob.scale = (scale, scale, scale)
        sc.collection.objects.link(ob)

    rng = random.Random(7)
    row = village_set(rng, 8)
    for i, b in enumerate(row):
        put(b, (i * 2.0 - 7, 0, 0), math.radians(25 + 40 * (i % 3)))
    for i, (b, _) in enumerate(city_set(rng)[::2][:9]):
        put(b, (i * 2.2 - 9, 4, 0), math.radians(20 + 45 * (i % 3)))
    put(church(rng), (-4, 9, 0), math.radians(30))
    put(hall(rng), (2, 9, 0), math.radians(70))
    put(tower(rng), (7, 9, 0), 0.0)
    put(bridge(4.5), (0, -4.5, 0), 0.0, 1.0)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("g")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (lin(206), lin(172), lin(108), 1)
    g.data.materials.append(gm)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.72, 0.9, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.9
    sun.data.angle = math.radians(2)
    toward = Vector((math.sin(math.radians(80)) * math.cos(math.radians(50)), math.cos(math.radians(80)) * math.cos(math.radians(50)), math.sin(math.radians(50))))
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens_unit = "FOV"
    cam.data.angle = math.radians(40)
    cam.location = (0, -17, 7.5)
    cam.rotation_euler = Euler((math.radians(68), 0, 0))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
