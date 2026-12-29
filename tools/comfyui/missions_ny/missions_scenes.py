"""The mission letter's 21 pictures (GMPICS, assets/map/mission_pictures.png) for Grafikk: ny, each rendered in
Blender after the original's own picture: the same things at the same places, in worn wood, stone, canvas and paper
under the same light, in the look the town views have ("rendered", the owner's pick). Here are the ten without people
or fire and what all share; what burns and the yard are missions_fire.py's (3, 14, 19, 20, 21), the people on the quay,
the wanted bill and the mutiny missions_quay.py's (6, 7, 8, 9, 17, 18). Both are run from here.

    Blender -b -P tools/comfyui/missions_ny/missions_scenes.py -- OUTDIR [N ...]

writes OUTDIR/mission_<n>.png at 1920 x 1152, twice what the sheet takes (missions_sheet.py render runs this and
takes them down). MISSIONS_SAMPLES (72) and MISSIONS_SCALE (2.0) give a quick look: 24 and 1.0 take some
seconds a picture. The pictures by keyword (mission_board.gd PICTURES):

 1 ware          goods on a ship's deck in the sails' shade: casks and crates round the mast
 2 eskort        five ships on open sea under a sky full of cloud
 4 flotte        a galleon close on either side, three ships far off between them
 5 hafen         a fleet sailing in on a town of red roofs, a castle on its shore
10 dokument      a sealed scroll, an inkwell and quill, rolled maps and a chart on a red table
11 geld          coins strewn and stacked on the table, an open strongbox full of them
12 schatz        a treasure room: two paintings, a bust on its column, a shield, a helmet, chests, scrolls
13 schiff        a brig under full sail
15 ausbau        a fort going up on a dark hill, scaffolds round it, a stormy sky
16 gebaeude      three tall houses under red roofs on grass, the fort behind

A thing stands where the original's does: view() sets the horizon by its place in the picture, spot() finds
the place on the ground or the sea under a point of the picture (0 to 1 from its upper left corner), tall() how
big something is that is so many pixels there. The rest is shared: the sea and the sky are tools/blender/open_sea.py's
(the clouds sky_day.jpg, sky.py's render), the ships sail_ships.py's, the materials picture_surfaces.py's, the
town's houses town_buildings.py's. Nothing here reads the original: the chart on the table is a coastline made by
noise, the two paintings our own figures.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
sys.path.insert(0, os.path.join(ROOT, "tools/blender"))
sys.path.insert(0, HERE)
import open_sea as O  # noqa: E402
import people as P  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402
import town_buildings as TB  # noqa: E402
import town_surfaces as S  # noqa: E402

W, H = 960, 576
SKY = os.path.join(HERE, "sky_day.jpg")
SKY_HORIZON = 0.05
WARM = (1.35, 0.95, 0.72)      # Tripo's grey-brown hulls brought to the originals' red-brown wood


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def view(at, lens, horizon, turn=0.0):
    """A camera looking along +y (turn degrees to the right of it), the horizon `horizon` of the picture's
    height from its top."""
    d = bpy.data.cameras.new("cam")
    d.lens = lens
    d.clip_end = 5000
    o = bpy.data.objects.new("cam", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    pitch = math.atan((horizon - 0.5) * d.sensor_width * H / W / lens)
    o.rotation_euler = (math.pi / 2 + pitch, 0, -math.radians(turn))
    bpy.context.scene.camera = o
    return o


def ray(cam, px, py):
    """The way from the camera through the picture's point (0 to 1 from its upper left corner)."""
    k = cam.data.sensor_width / cam.data.lens
    v = Vector(((px - 0.5) * k, (0.5 - py) * k * H / W, -1.0))
    return cam.rotation_euler.to_matrix() @ v


def spot(cam, px, py, z=0.0):
    """Where the plane at height z lies under the picture's point."""
    d = ray(cam, px, py)
    return Vector(cam.location) + d * ((z - cam.location.z) / d.z)


def tall(cam, at, pixels):
    """How many units at `at` are `pixels` of the picture."""
    return pixels * (Vector(at) - Vector(cam.location)).length * cam.data.sensor_width / cam.data.lens / W


def sun(bearing, height, energy, colour=(255, 243, 222), angle=1.5):
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle = energy, math.radians(angle)
    d.color = S.lin(*colour)
    o = bpy.data.objects.new("sun", d)
    bpy.context.scene.collection.objects.link(o)
    b, h = math.radians(bearing), math.radians(height)
    o.rotation_euler = Vector((-math.sin(b) * math.cos(h), -math.cos(b) * math.cos(h), -math.sin(h))).to_track_quat("-Z", "Y").to_euler()
    return o


def render(out, samples=72, scale=2.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples = int(os.environ.get("MISSIONS_SAMPLES", samples))
    sc.cycles.use_denoising = True
    k = float(os.environ.get("MISSIONS_SCALE", scale))
    sc.render.resolution_x, sc.render.resolution_y = int(W * k), int(H * k)
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)


# --- Ashore --------------------------------------------------------------------------------------------

def put(verts, faces, material, name="thing", smooth=False, points=None, corners=None):
    """A mesh; points are vectors named on its points, corners sRGB colours named on its faces."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for key, values in (points or {}).items():
        a = me.attributes.new(key, "FLOAT_VECTOR" if np.ndim(values) == 2 else "FLOAT", "POINT")
        a.data.foreach_set("vector" if np.ndim(values) == 2 else "value", np.asarray(values, np.float32).ravel())
    for key, colours in (corners or {}).items():
        a = me.color_attributes.new(key, "FLOAT_COLOR", "CORNER")
        rows = [(*S.lin(*c), 1.0) for f, c in zip(faces, colours) for _ in f]
        a.data.foreach_set("color", np.array(rows, np.float32).ravel())
    if smooth:
        me.shade_smooth()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def again(o, at, turn=0.0, scale=1.0):
    """The same thing stood somewhere else."""
    c = bpy.data.objects.new(o.name, o.data)
    c.location, c.rotation_euler, c.scale = at, (0, 0, turn), scale if isinstance(scale, tuple) else (scale,) * 3
    bpy.context.scene.collection.objects.link(c)
    return c


def built(mesh, name="house"):
    """A town_buildings Mesh in the town views' plaster and tile."""
    m = bpy.data.materials.get("m_building") or S.building()
    return put(mesh.v, mesh.f, m, name, corners={"col": mesh.c})


def terrain(x0, x1, y0, y1, step, height, material, extra=None):
    xs, ys = np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step)
    X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y)
    c = len(xs)
    faces = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(len(ys) - 1) for i in range(c - 1)]
    return put(np.stack([X, Y, Z], -1).reshape(-1, 3), faces, material, "ground", True, {k: f(X, Y).ravel() for k, f in (extra or {}).items()})


def rumple(X, Y, scale, seed, octaves=5):
    """Soft noise over the ground, about -1 to 1."""
    out, amp, total = np.zeros_like(X, float), 1.0, 0.0
    for o in range(octaves):
        g = np.random.default_rng(seed * 31 + o).random((128, 128))
        u, v = (X / scale * 2 ** o) % 128, (Y / scale * 2 ** o) % 128
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        i1, j1 = (i + 1) % 128, (j + 1) % 128
        i, j = i % 128, j % 128
        out += amp * ((g[j, i] * (1 - a) + g[j, i1] * a) * (1 - b) + (g[j1, i] * (1 - a) + g[j1, i1] * a) * b)
        total += amp
        amp *= 0.5
    return out / total * 2 - 1


def round_tower(at, r, h, material, crenels=9, batter=0.06, lip=0.07, crown=None):
    """A round tower of coursed stone, a little wider at its foot, its battlements on a jutting ring."""
    n = 48
    x, y, z = at
    crown = crown or r * 0.62
    rings = [(r * (1 + batter), 0.0), (r, h * 0.5), (r, h - crown * 1.3), (r * (1 + lip), h - crown * 1.02), (r * (1 + lip), h)]
    verts, side, faces = [], [], []
    for rad, up in rings:
        for k in range(n + 1):
            a = math.tau * k / n
            verts.append((x + rad * math.cos(a), y + rad * math.sin(a), z + up))
            side.append((a * r, up, 0))
    m = n + 1
    faces = [(j * m + k, j * m + k + 1, (j + 1) * m + k + 1, (j + 1) * m + k) for j in range(len(rings) - 1) for k in range(n)]
    faces.append(tuple((len(rings) - 1) * m + k for k in range(n)))
    if crenels:
        out, inside, tall = r * (1 + lip), r * 0.78, crown * 0.62
        for c in range(crenels):
            a0, a1 = math.tau * (c + 0.2) / crenels, math.tau * (c + 0.8) / crenels
            b = len(verts)
            for up in (0, tall):
                for rad in (out, inside):
                    for q in range(5):
                        a = a0 + (a1 - a0) * q / 4
                        verts.append((x + rad * math.cos(a), y + rad * math.sin(a), z + h + up))
                        side.append((a * r, h + up, 0))
            for q in range(4):
                faces += [(b + q, b + q + 1, b + 11 + q, b + 10 + q), (b + 6 + q, b + 5 + q, b + 15 + q, b + 16 + q), (b + 10 + q, b + 11 + q, b + 16 + q, b + 15 + q)]
            faces += [(b, b + 10, b + 15, b + 5), (b + 4, b + 9, b + 19, b + 14)]
    return put(verts, faces, material, "tower", points={"side": side})


def straight_wall(a, b, foot, tops, material, thick=1.2, crenels=0.0):
    """A wall from a to b (x, y), its top along tops: (share of the way, height)s; crenels is a merlon's width."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    along = b - a
    long = along.length
    out = Vector((-along.y, along.x, 0)).normalized() * thick / 2
    cuts = [(k * long, h) for k, h in tops]
    if crenels:
        steps, x = [], 0.0
        up = True
        while x < long:
            h = np.interp(x, [c[0] for c in cuts], [c[1] for c in cuts])
            top = h + (crenels * 0.8 if up else 0)
            steps += [(x, top), (min(long, x + crenels), top)]
            x += crenels
            up = not up
        cuts = steps
    verts, side, faces = [], [], []
    for d, h in cuts:
        p = a + along * (d / long)
        for s in (-1, 1):
            for z in (foot, h):
                verts.append(p + out * s + Vector((0, 0, z)))
                side.append((d, z, 0))
    for k in range(len(cuts) - 1):
        q = k * 4
        faces += [(q, q + 4, q + 5, q + 1), (q + 6, q + 2, q + 3, q + 7), (q + 1, q + 5, q + 7, q + 3)]
    q = (len(cuts) - 1) * 4
    faces += [(0, 1, 3, 2), (q, q + 2, q + 3, q + 1)]
    return put(verts, faces, material, "wall", points={"side": side})


class Timber(V.Parts):
    """Poles and boards of one wood."""

    def pole(self, a, b, r=0.09, rnd=None, bend=0.0):
        a, b = Vector(a), Vector(b)
        mid = a.lerp(b, 0.5) + (Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * bend if rnd else Vector())
        self.tube("wood", [a, a.lerp(mid, 0.6), mid, mid.lerp(b, 0.5), b] if bend else [a, b], r, 7)

    def stand(self, material):
        return self.done({"wood": material}, Matrix.Identity(4), {})

    def scaffold(self, a, b, foot, top, rnd, bays=1, lift=1.9, deep=1.1, r=0.085, horns=True, lean=0.0):
        """Standards, ledgers and crossed braces between a and b (x, y), two rows deep, the tops of the
        standards bent over as the original's hoists are."""
        a, b = Vector((*a, 0)), Vector((*b, 0))
        way = (b - a).normalized()
        back = Vector((-way.y, way.x, 0)) * deep
        feet = [a.lerp(b, k / bays) for k in range(bays + 1)]
        up = lambda p, z: Vector((p.x + lean * (1 - (z - foot) / (top - foot)), p.y, z))  # noqa: E731
        for row in (0, 1):
            off = back * row
            tall = [top + rnd.uniform(-0.9, 0.5) for _ in feet]
            for p, t in zip(feet, tall):
                self.pole(up(p + off, foot - 0.6), up(p + off, t), r, rnd, 0.05)
                if horns and row == 0:
                    c = up(p + off, t)
                    s = way * (0.75 if p is feet[0] else -0.75)
                    self.tube("wood", [c, c + Vector((0, 0, 0.35)) + s * 0.25, c + Vector((0, 0, 0.5)) + s * 0.7, c + Vector((0, 0, 0.3)) + s * 1.1], [r, r, r * 0.9, r * 0.6], 7)
            z = foot + lift * 0.7
            while z < top - 0.2:
                self.pole(up(feet[0] + off, z) - way * 0.25, up(feet[-1] + off, z + rnd.uniform(-0.12, 0.12)) + way * 0.25, r * 0.8)
                z += lift
            for p, q in zip(feet, feet[1:]):
                z = foot + lift * 0.7
                k = 0
                while z + lift < top + 0.4:
                    for one, two in (((p, q),) if row or rnd.random() < 0.3 else ((p, q), (q, p))):
                        self.pole(up(one + off, z), up(two + off, z + lift), r * 0.65)
                    z += lift
                    k += 1
        z = foot + lift * 0.7
        while z < top - 0.2:
            for p in feet:
                self.pole(up(p, z), up(p + back, z), r * 0.7)
            z += lift


def sail(cam, kind, px, py, pixels, yaw, brace, seed, **more):
    """A ship standing on the picture's point (px, py), its masts `pixels` high in the 960 x 576 picture."""
    at = spot(cam, px, py)
    scale = tall(cam, at, pixels) / 9.6
    V.ship(kind, at, yaw, brace, seed=seed, scale=scale, thin=max(1.0, 0.8 / (scale * 933 * 0.012 / (at - Vector(cam.location)).length) * 0.5), **more)
    return O.wake(at, yaw, 8.6 * scale, 2.4 * scale)


def day(cam, shift=0.0, scale=0.9, **more):
    O.sky(SKY, cam, SKY_HORIZON, scale, shift, **more)


def scene_2():
    cam = view((0, 0, 6), 40, 0.70)
    day(cam)
    sun(200, 42, 4.8)
    w = [sail(cam, "brig", 0.11, 0.82, 118, 232, -22, 21), sail(cam, "brig", 0.315, 0.815, 118, 236, -20, 22),
         sail(cam, "frigate", 0.40, 0.85, 186, 243, -18, 23), sail(cam, "corvette", 0.675, 0.845, 138, 262, -8, 24),
         sail(cam, "brig", 0.84, 0.89, 164, 268, 0, 25)]
    O.sea(cam, w)


def scene_13():
    cam = view((0, 0, 2.2), 35, 0.69)
    day(cam)
    sun(202, 44, 5.0)
    w = [sail(cam, "brig", 0.555, 0.915, 500, 234, -30, 13, worn=1.2)]
    O.sea(cam, w)


def scene_4():
    cam = view((0, 0, 3.4), 32, 0.71)
    day(cam)
    sun(212, 40, 5.0)
    w = [sail(cam, "galleon", 0.0, 1.0, 500, 58, -30, 41, tint=WARM, sails=(196, 192, 186)), sail(cam, "galleon", 0.92, 1.0, 560, 124, 34, 42, tint=WARM)]
    for k, x in enumerate((0.493, 0.533, 0.573)):
        w.append(sail(cam, ("frigate", "galleon", "frigate")[k], x, 0.755, (52, 60, 52)[k], 270, 0, 43 + k))
    O.sea(cam, w)


def hafen_houses(rnd):
    return [built(TB.house(rnd, storeys=rnd.choice((1, 1, 2)), pitch=math.radians(rnd.uniform(40, 50)), roof=rnd.choice(ROOFS), l=rnd.uniform(1.0, 1.5))) for _ in range(16)] + \
        [built(TB.house(rnd, storeys=3, roof=rnd.choice(ROOFS))) for _ in range(2)]


ROOFS = [(156, 48, 42), (142, 42, 38), (168, 56, 46), (132, 42, 38), (150, 52, 42)]


def scene_5():
    cam = view((0, 0, 13.3), 40, 0.115)
    O.sky(SKY, cam, 0.09, 0.62, 0.1, tone=(0.72, 0.84, 0.9), haze=(128, 146, 186), haze_height=0.09, haze_most=0.7, light=1.25,
          low=(150, 192, 226), high=(60, 112, 180))
    sun(-70, 50, 5.2, (255, 238, 210))
    w = [sail(cam, "frigate", 0.195, 0.60, 150, 100, 10, 51, sails=GREY), sail(cam, "galleon", 0.24, 0.785, 236, 97, 12, 52, sails=GREY, tint=WARM),
         sail(cam, "corvette", 0.485, 0.64, 212, 93, 8, 53, sails=GREY), sail(cam, "frigate", 0.70, 0.885, 304, 97, 6, 54, sails=GREY),
         sail(cam, "brig", 0.775, 0.655, 168, 88, 8, 55, sails=GREY)]
    O.sea(cam, w, rows=700, wide=1.3, body=(48, 128, 200), deep=(12, 54, 120), swell=0.7)
    shore = [(-0.2, 0.47), (0.0, 0.47), (0.3, 0.474), (0.56, 0.468), (0.66, 0.478), (0.8, 0.476), (0.9, 0.49), (1.0, 0.505), (1.25, 0.53)]
    line = np.array([spot(cam, *p)[:2] for p in shore])
    coast = lambda X: np.interp(X, line[:, 0], line[:, 1])  # noqa: E731
    inland = lambda X, Y: Y - coast(X)  # noqa: E731
    height = lambda X, Y: np.clip(inland(X, Y) * 0.12, -1.5, 0.9) + np.clip(inland(X, Y) - 60, 0, 400) * 0.012 + 0.25 * rumple(X, Y, 14, 5)  # noqa: E731
    beach = lambda X, Y: np.clip(1.15 - np.abs(inland(X, Y) - 3) / np.where(X > 0, 9.0, 3.0), 0, 1) * np.clip(1.4 - 0.1 * np.abs(rumple(X, Y, 5, 6)), 0, 1)  # noqa: E731
    ground = Q.land((74, 78, 44), (128, 118, 72), (178, 160, 116), 0.35, 0.6, name="m_shore", patches=0.75, drop="beach")
    terrain(-120, 120, 62, 180, 0.8, height, ground, {"beach": beach})
    terrain(-420, 420, 180, 700, 6, height, ground, {"beach": beach})
    rnd = random.Random(52)
    pool = hafen_houses(rnd)
    trees = tree_pool()
    top = lambda x, y: float(height(np.array([[x]]), np.array([[y]]))[0, 0])  # noqa: E731
    keep = [spot(cam, *p) for p in ((0.26, 0.45), (0.61, 0.45))]
    y = 74.0
    while y < 620:
        gap = 3.6 + (y - 74) * 0.006
        x = -0.75 * y + rnd.uniform(0, gap)
        while x < 0.75 * y:
            px = 0.5 + x / y * 40 / 36
            u, v = x + rnd.uniform(-0.7, 0.7), y + rnd.uniform(-1.0, 1.0)
            deep = v - float(coast(np.array([u]))[0])
            castle = 0.255 < px < 0.545 and y < 112
            open_right = px > 0.53 and deep < (17 if px < 0.86 else 11) + 6 * math.sin(px * 21)
            if deep > 5.5 and not castle and not open_right and rnd.random() < (0.9 if y < 160 else 0.8):
                if rnd.random() < (0.1 if y < 220 else 0.2):
                    again(trees[rnd.randrange(len(trees))], (u, v, top(u, v) - 0.1), rnd.uniform(0, 6.3), rnd.uniform(1.8, 3.2))
                else:
                    turn = rnd.choice((0, 0, math.pi / 2)) + rnd.uniform(-0.22, 0.22)
                    again(pool[rnd.randrange(len(pool))], (u, v, top(u, v) - 0.05), turn, 2.7 * rnd.uniform(0.85, 1.15))
            x += gap * rnd.uniform(0.75, 1.15)
        y += gap * 0.95
    # The line of woods behind the last roofs.
    for k in range(900):
        again(trees[k % len(trees)], (rnd.uniform(-480, 480), rnd.uniform(600, 690), 6.0), rnd.uniform(0, 6.3), rnd.uniform(6, 11))
    # The castle: two round towers and a gate at the front, a hall with a red roof, the keep's four towers behind.
    pale = Q.stone((196, 184, 152), (0.7, 0.32))
    c = spot(cam, 0.385, 0.42)
    c.z = top(c.x, c.y)
    for dx, dy, r, h in ((-6.9, 0, 0.95, 6.6), (-3.8, 7.5, 0.95, 8.4), (0.1, 0.8, 1.35, 4.6), (2.6, -0.8, 1.15, 8.2), (5.4, 1.5, 1.05, 5.0), (7.8, 7.0, 1.0, 8.4), (-1.2, 8.5, 0.85, 7.4)):
        round_tower((c.x + dx, c.y + dy, c.z - 0.6), r, h, pale, 7)
    for a, b, h in (((-6.9, 0), (2.6, -0.8), 3.7), ((2.6, -0.8), (5.4, 1.5), 3.9), ((5.4, 1.5), (7.8, 7.0), 3.8), ((-6.9, 0), (-3.8, 7.5), 4.0), ((-3.8, 7.5), (7.8, 7.0), 5.0)):
        straight_wall((c.x + a[0], c.y + a[1]), (c.x + b[0], c.y + b[1]), c.z - 0.6, [(0, c.z + h), (1, c.z + h)], pale, 0.9, 0.42)
    again(built(TB.hall(random.Random(4), l=2.0)), (c.x - 1.6, c.y + 4.0, c.z), math.pi / 2, 3.9)
    dark = Q.simple((26, 22, 20), 0.9, name="m_hole", vary=0.1)
    for dx in (-5.6, -4.5, -3.4, -2.3, 0.9):
        box((c.x + dx, c.y - 0.62 - 0.08 * (dx + 6.9), c.z + 2.5), (0.45, 0.4, 0.8), dark)
    # The quay's edge, its posts in the water.
    t = Timber()
    wood = Q.wood((74, 50, 36), "m_quay", "x")
    for k in range(46):
        x = spot(cam, -0.05, 0.47).x + k * 1.15
        if x < spot(cam, 0.56, 0.47).x:
            yy = float(coast(np.array([x]))[0]) - 0.7
            t.pole((x, yy, -0.5), (x, yy, 0.95), 0.13)
            t.pole((x, yy, 0.75), (x + 1.15, float(coast(np.array([x + 1.15]))[0]) - 0.7, 0.75), 0.13)
    t.stand(wood)
    for m in bpy.data.materials:
        if m.name in ("m_building", "m_shore") or m.name.startswith("tree"):
            Q.hazed(m, (138, 148, 176), 110, 640, 0.85)


GREY = (178, 176, 182)


def box(at, size, material, turn=0.0, name="box"):
    x, y, z = (v / 2 for v in size)
    o = put([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)],
            [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], material, name)
    o.location, o.rotation_euler = at, turn if isinstance(turn, tuple) else (0, 0, turn)
    return o


LEAFY = (("broadleaf", (0.5, 0.9, 0.42, 0.2, (0.9, 1.0, 0.8))), ("tree_round", (0.5, 0.8, 0.4, 0.2, (0.95, 1.0, 0.8))))


def tree_pool(kinds=LEAFY):
    """The town views' trees (tools/comfyui/town/tripo), one unit high, darkened to the view."""
    out = []
    for name, tone in kinds:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "tools/comfyui/town/tripo/%s.glb" % name))
        bpy.context.view_layer.update()
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.type == "MESH":
                o.data.transform(o.matrix_world)
                co = np.array([v.co[:] for v in o.data.vertices])
                lo, hi = co.min(0), co.max(0)
                o.data.transform(Matrix.Scale(1 / (hi[2] - lo[2]), 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
                for m in o.data.materials:
                    m.name = "tree_" + name
                S.tone_tree(o.data, *tone)
                c = bpy.data.objects.new(name, o.data)
                out.append(c)
        for o in new:
            bpy.data.objects.remove(o)
    return out


def storm(cam, brown=0.0, dim=1.0, light=0.5, shades=((40, 41, 48), (88, 89, 96), (182, 179, 180))):
    """Picture 15's sky: grey cloud drawn out sideways by the wind, lighter low down; brown stains it in
    drifts, dim takes it down; light is what it gives the ground, shades the cloud's dark, middle and light."""
    sc = bpy.context.scene
    n = S.Net.__new__(S.Net)
    sc.world = n.m = bpy.data.worlds.new("storm")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    co = n.node("TexCoord")
    x, y = n.node("SeparateXYZ", co.outputs["Window"]).outputs[:2]
    at = lambda sx, sy, q: n.node("CombineXYZ", n.math("MULTIPLY", x, sx), n.math("MULTIPLY", y, sy), q).outputs[0]  # noqa: E731
    warp = n.math("MULTIPLY", n.noise(at(1.6, 2.4, 3.0), 1.0, 4, 0.6), 0.5)
    bend = n.node("CombineXYZ", n.math("ADD", n.math("MULTIPLY", x, 1.5), warp), n.math("ADD", n.math("MULTIPLY", y, 10.0), n.math("MULTIPLY", warp, 5.0)), 5.0).outputs[0]
    bands, wisps, bulk = n.noise(bend, 1.0, 7, 0.62), n.noise(at(2.6, 34.0, 1.0), 1.0, 5, 0.65), n.noise(at(1.7, 3.0, 9.0), 1.0, 4, 0.55)
    v = n.math("ADD", n.math("ADD", n.math("MULTIPLY", bands, 0.6), n.math("MULTIPLY", wisps, 0.22)), n.math("MULTIPLY", bulk, 0.42))
    v = n.math("ADD", v, n.span(y, 0.2, 1.0, 0.07, -0.05))
    c = n.mix(n.span(v, 0.5, 0.62, 0.0, 1.0), S.lin(*shades[0]), S.lin(*shades[1]))
    c = n.mix(n.span(v, 0.6, 0.74, 0.0, 1.0), c, S.lin(*shades[2]))
    if brown:
        c = n.mix(n.span(n.noise(at(2.2, 5.0, 21.0), 1.0, 4, 0.6), 0.48, 0.66, 0.0, brown), c, S.lin(74, 50, 46))
    seen = n.node("Background", c, dim)
    round_ = n.node("Background", S.lin(124, 124, 130), light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], round_.outputs[0], seen.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])


def scene_15():
    cam = view((0, 0, 1.5), 35, 0.80)
    storm(cam)
    sun(-112, 36, 2.6, (236, 236, 250), 4)
    top = lambda x: 3.15 - 0.0072 * np.minimum(0, x + 1) ** 2 - 0.0012 * np.maximum(0, x - 4) ** 2  # noqa: E731
    height = lambda X, Y: top(X) * np.clip((Y + 1) / 25, 0, 1) ** 1.15 - 1.3 * np.clip((3 - Y) / 5, 0, 1) + (0.95 * rumple(X + 0.7 * Y, Y, 7.5, 15) * np.clip((25 - Y) / 6, 0.2, 1) + 0.16 * rumple(X, Y, 1.2, 16)) * np.clip((Y - 1) / 6, 0.12, 1)  # noqa: E731
    terrain(-34, 34, 0.5, 60, 0.16, height, Q.land((30, 20, 16), (88, 65, 49), (94, 74, 50), 0.8, 1.0, (0.45, 1.3, 1.0), "m_hill", 0.35))
    grey = Q.stone((118, 118, 124), (0.66, 0.27), 0.03)
    D = 28.0
    X = lambda px: (px - 0.5) * 36 / 35 * D  # noqa: E731
    Z = lambda py: 1.5 + (0.80 - py) * 0.6 * 36 / 35 * D  # noqa: E731
    round_tower((X(0.222), D + 1.0, 0), 1.18, Z(0.335), grey, 9)
    round_tower((X(0.445), D - 0.4, 0), 1.5, Z(0.255), grey, 11)
    straight_wall((X(0.255), D + 1.6), (X(0.40), D + 0.8), 0, [(0, Z(0.345)), (0.35, Z(0.345)), (0.36, Z(0.32)), (1, Z(0.32))], grey, 1.4)
    straight_wall((X(0.49), D + 0.6), (X(0.83), D + 4.0), 0, [(0, Z(0.375)), (0.06, Z(0.375)), (0.07, Z(0.36)), (0.6, Z(0.36)), (0.61, Z(0.33)), (0.74, Z(0.27)), (0.87, Z(0.33)), (1, Z(0.335))], grey, 1.6)
    straight_wall((X(0.83), D + 4.0), (X(0.90), D + 12), 0, [(0, Z(0.335)), (1, Z(0.34))], grey, 1.6)
    # The gate: a dark arch with its portcullis, a ring of stones round it.
    gx, gy, gz = X(0.322), D + 0.42, float(top(X(0.322))) - 0.3
    arch = [(-0.72, 0)] + [(-0.72 * math.cos(math.pi * k / 14), 2.6 + 0.85 * math.sin(math.pi * k / 14)) for k in range(15)] + [(0.72, 0)]
    put([(gx + a, gy, gz + b) for a, b in arch], [tuple(range(len(arch)))[::-1]], Q.simple((14, 11, 12), 0.95, name="m_gate", vary=0.1), "gate")
    ring = [(a * 1.24, b * 1.09 if b else 0) for a, b in arch]
    k = len(arch)
    put([(gx + a, gy - 0.05, gz + b) for a, b in arch + ring], [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], Q.simple((120, 118, 122), 0.9, name="m_ring", bump=0.6), "ring")
    rnd = random.Random(15)
    bars = Timber()
    for a in (-0.48, -0.24, 0.0, 0.24, 0.48):
        bars.pole((gx + a, gy - 0.02, gz), (gx + a, gy - 0.02, gz + 3.3 - abs(a)), 0.028)
    for b in range(7):
        bars.pole((gx - 0.7, gy - 0.02, gz + 0.4 + 0.42 * b), (gx + 0.7, gy - 0.02, gz + 0.4 + 0.42 * b), 0.024)
    bars.stand(Q.simple((92, 60, 48), 0.8, name="m_bars"))
    t = Timber()
    t.scaffold((X(0.112), D - 1.4), (X(0.172), D - 1.4), 1.6, Z(0.235), rnd)
    t.scaffold((X(0.303), D - 1.0), (X(0.355), D - 1.0), 2.4, Z(0.235), rnd)
    t.scaffold((X(0.62), D - 1.0), (X(0.685), D - 1.0), 2.6, Z(0.185), rnd)
    t.scaffold((X(0.72), D - 1.2), (X(0.775), D - 1.2), 2.6, Z(0.105), rnd)
    t.scaffold((X(0.81), D + 0.6), (X(0.885), D + 0.6), 2.6, Z(0.185), rnd, lean=0.7)
    t.scaffold((X(0.60), D + 2.6), (X(0.70), D + 2.6), Z(0.36), Z(0.19), rnd, 2, 1.2)
    # The one that fell over: poles in a heap before the wall.
    for _ in range(30):
        x, z = X(rnd.uniform(0.49, 0.585)), rnd.uniform(0, 2.4)
        a = rnd.choice((rnd.gauss(0.35, 0.25), rnd.gauss(-0.4, 0.3)))
        d = Vector((math.cos(a), rnd.uniform(-0.2, 0.2), math.sin(a))) * rnd.uniform(0.8, 2.2)
        c = Vector((x, D - 2.2 + rnd.uniform(-0.5, 0.6), 3.0 + z * (1 - abs(x - X(0.54)) / 3.2)))
        t.pole(c - d, c + d, 0.06)
    t.pole((X(0.905), D - 1.5, 2.9), (X(0.93), D - 1.5, 2.4), 0.08)
    t.stand(Q.wood((150, 88, 36), "m_poles", "z", vary=0.35))


ROOF_EDGE = [TB.shade((178, 24, 28), k) for k in (0.5, 0.62)]


def mansion(wall, wings, long=1.55, wide=0.96, seed=1):
    """Picture 16's houses: three storeys of close-set arched windows on a brick foot, a low red roof whose
    gable looks to -y with a pediment in it, two-storey wings; wings are (dx, dy, length along x, depth)."""
    m, flue = TB.Mesh(), []
    rnd = random.Random(seed)
    storey, pitch = 0.42, math.radians(28)
    trim, glass, brick = TB.shade(wall, 1.22), (34, 30, 30), (132, 70, 52)

    def openings(axis, at, span, storeys, s, door):
        n = max(2, int(span / 0.155))
        step = span / n
        o = lambda d: at + d * s  # noqa: E731
        q = lambda u, z, d: (o(d), u, z) if axis == "x" else (u, o(d), z)  # noqa: E731
        for f in range(storeys):
            z0 = storey * f + 0.11
            for i in range(n):
                u = -span / 2 + step * (i + 0.5)
                w, t = 0.042, 0.2
                if door and f == 0 and i == n // 2:
                    m.face([q(u - 0.075, 0, 0.008), q(u + 0.075, 0, 0.008), q(u + 0.075, 0.25, 0.008), q(u, 0.29, 0.008), q(u - 0.075, 0.25, 0.008)], (62, 36, 26))
                    continue
                arch = [(-w, z0), (w, z0), (w, z0 + t - 0.03), (w * 0.6, z0 + t), (-w * 0.6, z0 + t), (-w, z0 + t - 0.03)]
                m.face([q(u + a * 1.45, z + (0.02 if z > z0 else -0.015), 0.004) for a, z in arch], trim)
                m.face([q(u + a, z, 0.008) for a, z in arch], glass)
                for a in (0,):
                    m.face([q(u - 0.004, z0, 0.01), q(u + 0.004, z0, 0.01), q(u + 0.004, z0 + t, 0.01), q(u - 0.004, z0 + t, 0.01)], TB.shade(wall, 0.8))
            band = storey * f
            if f:
                m.face([q(-span / 2 * 1.02, band + 0.02, 0.012), q(span / 2 * 1.02, band + 0.02, 0.012), q(span / 2 * 1.02, band + 0.05, 0.012), q(-span / 2 * 1.02, band + 0.05, 0.012)], trim)
        if span > 0.3:
            m.face([q(-span / 2 * 1.03, 0, 0.006), q(span / 2 * 1.03, 0, 0.006), q(span / 2 * 1.03, 0.085, 0.006), q(-span / 2 * 1.03, 0.085, 0.006)], brick)

    def block(dx, dy, w, l, storeys, turn, door=False):
        nonlocal m
        keep, m = m, TB.Mesh()
        h = storeys * storey + 0.05
        m.box((-w / 2, -l / 2, -0.3), (w / 2, l / 2, h), wall)
        rise = w / 2 * math.tan(pitch)
        for y, s in ((-l / 2, -1), (l / 2, 1)):
            m.face([(-w / 2, y, h), (w / 2, y, h), (0, y, h + rise)], wall)
            openings("y", y, w * 0.93, storeys, s, door and s < 0)
            e = 0.012 * s
            for k, c in ((0.62, trim), (0.46, TB.shade(wall, 0.62))):
                m.face([(-w / 2 * k, y + e, h + 0.05), (w / 2 * k, y + e, h + 0.05), (0, y + e, h + 0.05 + rise * k * 0.92)], c)
                e += 0.004 * s
        for x, s in ((-w / 2, -1), (w / 2, 1)):
            openings("x", x, l * 0.95, storeys, s, False)
        ridge = TB.gable_roof(m, w, l, h, pitch, (178, 24, 28), eave=0.11, verge=0.1, rows=7)
        m.c = [(96, 20, 22) if c in ROOF_EDGE else c for c in m.c]
        if storeys > 2:
            cy = l * rnd.uniform(0.1, 0.3)
            m.box((-0.07, cy - 0.07, h), (0.07, cy + 0.07, ridge + 0.17), TB.CHIMNEY, top=(40, 36, 34))
            flue[:] = [0.0, cy, ridge + 0.17]
        one, m = m, keep
        m.add(one, dx, dy, 0, turn)
    block(0, 0, wide, long, 3, 0, True)
    for dx, dy, l, w in wings:
        block(dx, dy, w, l, 2, math.pi / 2)
    panes = [i for i, c in enumerate(m.c) if c == glass]
    o = built(m, "mansion")
    o.data.materials.append(Q.simple((20, 18, 20), 0.25, 0.5, "m_glass_16", 0.3))
    for i in panes:
        o.data.polygons[i].material_index = 1
    return o, flue


def scene_16():
    cam = view((0, 0, 0.75), 35, 0.575)
    O.sky(SKY, cam, SKY_HORIZON, 0.66, -0.06, tone=(0.55, 0.64, 0.66), haze=(128, 150, 186), haze_height=0.08, haze_most=0.6)
    sun(215, 38, 2.7)
    at = lambda px, d: ((px - 0.5) * 36 / 35 * d, d)  # noqa: E731
    marks = [(*at(0.17, 6.4), 0.0), (*at(0.44, 8.4), 0.2), (*at(0.80, 7.2), 0.12), (*at(0.6, 14), 0.4), (*at(0.0, 14), 0.4), (*at(1.0, 14), 0.4), (0, 2.5, -0.08), (-2, 2.5, -0.1),
             (2, 2.5, -0.05), (0, 24, 0.5), (-14, 24, 0.5), (14, 24, 0.5)]

    def height(X, Y):
        d = [((X - x) ** 2 + (Y - y) ** 2 + 0.15) ** -1.4 for x, y, _ in marks]
        return sum(k * z for k, (_, _, z) in zip(d, marks)) / sum(d) + (0.045 * rumple(X, Y, 1.3, 7) + 0.018 * rumple(X, Y, 0.35, 8)) * np.clip((Y - 1) / 2, 0.3, 1)
    terrain(-16, 16, 1.2, 30, 0.05, height, Q.land((22, 42, 16), (92, 108, 42), (134, 104, 54), 2.4, 1.0, (0.7, 1.4, 1.0), "m_grass", 0.6))
    top = lambda x, y: float(height(np.array([[x]]), np.array([[y]]))[0, 0])  # noqa: E731
    for wall, (x, y), turn, wings, seed in (((176, 152, 74), at(0.18, 6.6), 60, ((-0.9, -0.1, 1.0, 0.85), (0.8, 0.45, 0.6, 0.7)), 1),
                                            ((104, 164, 160), at(0.45, 8.6), -60, ((-1.0, 0.3, 1.0, 0.8), (0.95, 0.42, 0.9, 0.8)), 2),
                                            ((176, 156, 160), at(0.84, 7.3), -64, ((-0.95, 0.3, 0.9, 0.8), (1.0, 0.35, 1.0, 0.95)), 3)):
        o, flue = mansion(wall, wings, seed=seed)
        o.location, o.rotation_euler = (x, y, top(x, y)), (0, 0, math.radians(turn))
        if seed > 1:
            smoke(Vector((x, y, top(x, y) - 0.04)) + Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector(flue), seed)
    # The fort being built behind (picture 15's), far off.
    grey, (fx, fy) = Q.stone((128, 122, 116), (0.2, 0.09)), at(0.612, 17)
    z = top(fx, fy) - 0.3
    round_tower((fx, fy, z), 0.42, 2.0, grey, 8)
    straight_wall((fx + 0.3, fy + 0.3), (fx + 1.6, fy + 0.7), z, [(0, z + 1.6), (1, z + 1.6)], grey, 0.4, 0.12)
    rnd = random.Random(16)
    t = Timber()
    t.scaffold((fx - 0.95, fy + 0.4), (fx - 0.55, fy + 0.4), z, z + 2.15, rnd, 1, 0.42, 0.3, 0.02)
    t.scaffold((fx + 0.95, fy - 0.2), (fx + 1.35, fy - 0.2), z, z + 2.3, rnd, 1, 0.42, 0.3, 0.02)
    t.stand(Q.wood((132, 78, 40), "m_poles", "z", vary=0.35))


def smoke(at, seed, size=0.16, rise=0.75, lean=0.42, colour=(196, 188, 170)):
    """A chimney's smoke, a real volume in a leaning box."""
    m = bpy.data.materials.new("smoke")
    n = S.Net.__new__(S.Net)
    m.use_nodes = True
    n.m, n.t = m, m.node_tree
    n.t.nodes.remove(n.t.nodes["Principled BSDF"])
    x, y, z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Object"]).outputs[:3]
    # The plume's axis leans and widens with the height.
    k = n.math("DIVIDE", z, rise)
    off = n.math("SUBTRACT", x, n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", k, 0.0), 1.3), lean))
    r = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", off, off), n.math("MULTIPLY", y, y)))
    wide = n.math("ADD", 0.045, n.math("MULTIPLY", k, size))
    puff = n.noise(n.node("VectorMath", n.node("TexCoord").outputs["Object"], (seed * 3.1, seed, seed * 1.7), operation="ADD").outputs[0], 9.0, 5, 0.68)
    d = n.span(n.math("ADD", n.math("DIVIDE", r, wide), n.math("MULTIPLY", n.math("SUBTRACT", puff, 0.5), 3.4)), 0.3, 1.0, 1.0, 0.0)
    d = n.math("MULTIPLY", n.math("MULTIPLY", d, n.span(k, 0.0, 1.0, 1.0, 0.0)), n.span(k, 0.0, 0.04, 0.0, 1.0))
    v = n.t.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*S.lin(*colour), 1)
    n.put(v.inputs["Density"], n.math("MULTIPLY", d, 26.0))
    n.t.links.new(v.outputs[0], n.t.nodes["Material Output"].inputs["Volume"])
    o = box((0, 0, 0), (1, 1, 1), m)
    o.data.transform(Matrix.Translation((lean / 2, 0, rise / 2)) @ Matrix.Diagonal((lean + 0.9, 0.7, rise, 1)))
    o.location = at
    return o


# --- Goods, tables and what lies on them ---------------------------------------------------------------

def look(at, to, lens, roll=0.0):
    d = bpy.data.cameras.new("cam")
    d.lens, d.clip_end = lens, 5000
    d.clip_start = 0.01
    o = bpy.data.objects.new("cam", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_euler = ((Vector(to) - Vector(at)).to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(roll), 4, "Z").to_quaternion()).to_euler()
    bpy.context.scene.camera = o
    bpy.context.view_layer.update()
    return o


def lamp(at, to, energy, size, colour=(255, 214, 160), spread=None):
    d = bpy.data.lights.new("lamp", "AREA")
    d.energy, d.size, d.color = energy, size, S.lin(*colour)
    if spread:
        d.spread = math.radians(spread)
    o = bpy.data.objects.new("lamp", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def room(colour, strength):
    w = bpy.data.worlds.new("room")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*S.lin(*colour), 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = strength
    bpy.context.scene.world = w


def turned(profile, material, n=40, name="turned", smooth=True, point=None):
    """A lathe's work: profile is (radius, height)s; "side" on it is (the way round, 0 to 1, the height, a number)."""
    verts, side, faces = [], [], []
    m = n + 1
    for r, z in profile:
        for k in range(m):
            a = math.tau * k / n
            verts.append((r * math.cos(a), r * math.sin(a), z))
            side.append((k / n, z, r))
    faces = [(j * m + k, j * m + k + 1, (j + 1) * m + k + 1, (j + 1) * m + k) for j in range(len(profile) - 1) for k in range(n)]
    return put(verts, faces, material, name, smooth, {"side": side})


def pose(o, at, rot=(0, 0, 0), scale=1.0):
    o.location, o.rotation_euler, o.scale = at, tuple(math.radians(v) for v in rot), (scale,) * 3
    return o


def joined(objs, name="set"):
    """Several things made one, in the world's frame."""
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects.selected:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    objs[0].name = name
    objs[0].select_set(False)
    return objs[0]


def staves(colour, name):
    """A cask's side: 22 staves, each its own shade."""
    def make(name):
        n = S.Net(name, 0.55, 0.35)
        a, z, _ = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
        own = n.node("ObjectInfo").outputs["Random"]
        q = n.math("MULTIPLY", a, 22.0)
        board = n.t.nodes.new("ShaderNodeTexWhiteNoise")
        n.put(board.inputs[0], n.node("CombineXYZ", n.math("FLOOR", q), own, 0.0).outputs[0])
        at = n.node("CombineXYZ", n.math("MULTIPLY", a, 95.0), n.math("MULTIPLY", z, 2.2), n.math("MULTIPLY", own, 50.0)).outputs[0]
        grain, stain = n.noise(at, 1.0, 5, 0.7), n.noise(n.node("CombineXYZ", n.math("MULTIPLY", a, 6.0), n.math("MULTIPLY", z, 1.5), n.math("MULTIPLY", own, 30.0)).outputs[0], 1.0, 4)
        c = n.times(S.lin(*colour), n.span(board.outputs[0], 0, 1, 0.68, 1.2))
        c = n.times(n.times(c, n.span(grain, 0.3, 0.7, 0.55, 1.4)), n.span(stain, 0.3, 0.7, 0.6, 1.2))
        edge = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", q), 0.5))
        gap = n.span(edge, 0.43, 0.48, 0.0, 1.0)
        c = n.times(c, n.span(gap, 0, 1, 1.0, 0.2))
        n.bump(n.math("SUBTRACT", n.math("MULTIPLY", grain, 0.4), gap), 0.6, 0.02)
        return n.done(c)
    return Q._once(name, make)


def cask(at, r=0.42, h=1.1, colour=(112, 92, 66), turn=0.0, rot=(0, 0)):
    """A barrel standing on `at`: bellied staves, six iron hoops, its head sunk under the chime."""
    belly = lambda k: r * (0.8 + 0.2 * math.sin(math.pi * (0.06 + 0.88 * k)))  # noqa: E731
    side = [(belly(k / 24), h * k / 24) for k in range(25)]
    body = turned(side + [(belly(1) - 0.05 * r, h), (belly(1) - 0.08 * r, h * 0.965)], staves(colour, "m_staves_%d" % colour[0]))
    head = turned([(0.001, h * 0.965), (belly(1) - 0.07 * r, h * 0.965)], Q.wood(tuple(int(c * 0.8) for c in colour), "m_cask_head", "x", (0.16, "y")))
    iron = Q.metal((70, 66, 64), 0.5, "m_hoop", 0.3, patina=(96, 58, 40))
    hoops = []
    for k in (0.035, 0.13, 0.33, 0.67, 0.87, 0.965):
        rr, w = belly(k), 0.024 * h
        hoops.append(turned([(rr - 0.01, h * k - w), (rr + 0.018 * r, h * k - w), (rr + 0.02 * r, h * k + w), (rr - 0.01, h * k + w)], iron, 40, "hoop"))
    o = joined([body, head] + hoops, "cask")
    return pose(o, at, (rot[0], rot[1], turn))


def chest_crate(at, size, turn=0.0, colour=(136, 116, 84), mark=None, seed=0):
    """A packing case: boards on every side under battens, a shipper's mark on its front."""
    w, d, h = size
    m = Q.wood(colour, "m_case_%d" % colour[0], "x", (0.2, "z"), 0.4)
    batten = Q.wood(tuple(int(c * 0.86) for c in colour), "m_batten_%d" % colour[0], "x", None, 0.4)
    parts = [box((0, 0, h / 2), (w, d, h), m)]
    b = min(0.1, 0.13 * h)
    for z in (b / 2, h - b / 2):
        for s in (-1, 1):
            parts.append(box((0, s * (d / 2 + 0.012), z), (w + 0.05, 0.03, b), batten))
            parts.append(box((s * (w / 2 + 0.012), 0, z), (0.03, d + 0.05, b), batten))
    for s in (-1, 1):
        for q in (-1, 1):
            parts.append(box((s * (w / 2 - b / 2 + 0.01), q * (d / 2 + 0.014), h / 2), (b, 0.03, h - 2 * b), batten))
    parts.append(box((0, 0, h + 0.012), (w + 0.05, d + 0.05, 0.03), Q.wood(colour, "m_lid_%d" % colour[0], "x", (0.17, "y"), 0.4)))
    o = joined(parts, "case")
    pose(o, at, (0, 0, turn))
    if mark:
        t = writing(mark, h * 0.24, Q.simple((26, 22, 20), 0.95, name="m_stencil", vary=0.25, scale=30, alpha=0.85))
        t.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((0, -d / 2 - 0.004, h * 0.5)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    return o


def writing(words, size, material, spacing=1.05):
    cu = bpy.data.curves.new("words", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.space_character, cu.space_line = words, size, "CENTER", "CENTER", spacing, 0.85
    cu.materials.append(material)
    o = bpy.data.objects.new("words", cu)
    bpy.context.scene.collection.objects.link(o)
    return o


def balustrade(a, b, high, count, material):
    """Turned balusters between two rails, rising with the deck from a to b (their feet)."""
    a, b = Vector(a), Vector(b)
    prof = [(0.055, 0.0), (0.055, 0.1), (0.03, 0.14), (0.045, 0.2), (0.066, 0.34), (0.06, 0.42), (0.03, 0.62), (0.024, 0.72), (0.042, 0.77), (0.03, 0.81), (0.05, 0.86), (0.05, 1.0)]
    one = turned([(r * high, z * high) for r, z in prof], material, 14, "baluster")
    for k in range(count + 1):
        p = a.lerp(b, k / count)
        again(one, p, 0.0) if k else setattr(one, "location", p)
    t = V.Parts()
    up = Vector((0, 0, high + 0.05))
    for lift, r in ((up, 0.075), (Vector((0, 0, -0.03)), 0.06)):
        t.tube("wood", [a + lift, b + lift], r, 8)
    t.done({"wood": material}, Matrix.Identity(4), {})


def scene_1():
    cam = view((0, 0, 1.9), 30, 0.42)
    day(cam, 0.02, 0.62, haze=(196, 212, 236), haze_most=0.6, light=0.8, low=(132, 158, 184), high=(74, 104, 144))
    sun(-42, 40, 7.0, (255, 214, 176), 0.6)
    g = lambda px, py, z=0.0: spot(cam, px, py, z)  # noqa: E731
    brown, dark = Q.wood((112, 74, 48), "m_rail", "z", vary=0.35), Q.wood((74, 54, 40), "m_bulwark", "x", (0.3, "z"))
    deck = Q.wood((128, 78, 54), "m_deck_1", "x", (0.34, "y"), 0.4, 0.75)
    box((0, 12, -0.05), (40, 34, 0.1), deck)
    # The ship's side, rising to the stern, its bulwark and the rail on it.
    a, b = Vector((-7.4, 9.2, 1.32)), Vector((0.55, 14.2, 1.78))
    balustrade(a - (b - a) * 0.3, b + (b - a) * 0.1, 0.92, 26, brown)
    mid = (a + b) / 2
    way = b - a
    side = box((mid.x, mid.y + 0.1, 0.55), (way.length * 1.8, 0.2, 2.3), dark, math.atan2(way.y, way.x))
    side.rotation_euler.y = -math.atan2(way.z, way.to_2d().length)
    # The stern house: dark panelling, two windows, a gallery rail on its roof.
    panel = Q.wood((66, 50, 40), "m_panel_1", "z", (0.5, "x"), 0.35)
    house = [box((0, 0, 2.4), (9.0, 5.0, 4.8), panel), box((0, -2.52, 4.75), (9.3, 0.3, 0.24), panel), box((0, -2.52, 2.05), (9.1, 0.12, 0.16), panel)]
    pane, frame = Q.simple((96, 116, 128), 0.12, 0.9, "m_pane_1", 0.35, 3, glow=0.12), Q.wood((54, 40, 32), "m_frame_1", "z")
    for x in (-2.35, -0.85, 0.75):
        house.append(box((x, -2.53, 3.2), (0.72, 0.06, 1.15), pane))
        for dx, w in ((-0.4, 0.1), (0.4, 0.1), (0, 0.045)):
            house.append(box((x + dx, -2.57, 3.2), (w, 0.08, 1.3), frame))
        for dz, h in ((-0.62, 0.1), (0.62, 0.1), (0, 0.045), (-0.3, 0.035), (0.3, 0.035)):
            house.append(box((x, -2.57, 3.2 + dz), (0.9, 0.08, h), frame))
        for dx in (-0.62, 0.62):
            house.append(box((x + dx, -2.56, 3.2), (0.14, 0.08, 1.9), frame))
    o = joined(house, "house")
    pose(o, (6.7, 14.6, -0.5), (0, 0, -13))
    balustrade((2.2, 13.3, 4.45), (10.4, 11.4, 4.45), 0.55, 26, brown)
    # The mast in its coat, a yard high up, the sails that shade the cargo.
    t = V.Rig(1)
    m = g(0.56, 0.69)
    t.tube("spar", [(m.x, m.y, 0), (m.x, m.y, 6), (m.x, m.y, 16)], [0.53, 0.5, 0.42], 28)
    for z in (0.12, 1.5, 3.4, 5.0):
        t.tube("rope", [(m.x, m.y, z), (m.x, m.y, z + 0.13)], 0.56, 28)
    # The shrouds and their ratlines on the left, stays across the sky, tackle to the house.
    top = Vector((m.x - 0.4, m.y + 0.6, 15.0))
    t.shrouds([a + (b - a) * k + Vector((0, 0, 0.95)) for k in (-0.22, -0.12, -0.02, 0.08, 0.18, 0.28)], top, 34, 0.036)
    for p, q, r in (((-6.4, 8.0, 1.4), (m.x - 0.2, m.y, 7.1), 0.035), ((-7.0, 8.4, 2.0), (-2.4, 8.6, 9.5), 0.045), ((-5.9, 7.6, 1.2), (m.x - 0.4, m.y, 3.55), 0.02), ((-7.4, 8.8, 1.8), (-0.4, 12.5, 2.62), 0.018),
                    ((m.x + 0.3, m.y, 6.9), (2.6, 12.4, 5.3), 0.03), ((m.x + 0.3, m.y, 5.6), (2.3, 12.4, 4.8), 0.02), ((6.4, 12.2, 5.4), (7.4, 14.0, 12.0), 0.03), ((7.0, 12.2, 5.4), (7.6, 14.0, 12.0), 0.03),
                    ((7.6, 12.2, 5.4), (7.8, 14.0, 12.0), 0.03)):
        t.rope(p, q, r)
    for k in range(9):
        z = 5.6 + 0.42 * k
        f = (z - 5.4) / 6.6
        t.rope((6.4 + f, 12.2 + 1.8 * f, z), (7.6 + 0.2 * f, 12.2 + 1.8 * f, z), 0.018)
    pale = (196, 206, 206)
    t.square([(-14.0, 12.0, 11.6), (-7.0, 13.0, 11.6)], [(-13.8, 11.4, 6.0), (-6.4, 12.0, 6.9)], (0.5, -1.4, 0))
    t.square([(3.4, 18.4, 12.0), (12.0, 18.4, 12.0)], [(2.4, 18, 6.2), (12.5, 18, 6.9)], (0, -1.6, 0))
    t.done({"spar": Q.wood((122, 88, 58), "m_mast_1", "z"), "rope": Q.simple((34, 28, 24), 0.9, name="m_tar"), "cloth": V.canvas(pale, 0.35, 0.9)}, Matrix.Identity(4), {"cloth": "cloth"})
    # What stands between the sun and the cargo: sails out of the picture, with the light coming by their edges.
    shade = Q.simple((40, 40, 40), 1.0, name="m_shade")
    to_sun = Vector((math.sin(math.radians(-42)) * math.cos(math.radians(40)), math.cos(math.radians(-42)) * math.cos(math.radians(40)), math.sin(math.radians(40))))
    for x0, x1, y0, y1 in ((-1.2, 12, -1, 11.5), (-2.35, -1.75, 0, 12), (-3.5, -3.15, 0, 12), (-4.9, -4.4, 0, 12)):
        q = put([(x, y, 0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], shade, "shade")
        q.location = to_sun * 22
        q.visible_camera = q.visible_diffuse = q.visible_glossy = False
    # The cargo.
    sea_green, warm = (108, 112, 98), (150, 134, 98)
    for px, py, r, h, up in ((0.455, 0.835, 0.58, 1.62, 0), (0.558, 0.735, 0.6, 1.6, 0), (0.69, 0.80, 0.6, 1.62, 0.0), (0.765, 0.73, 0.58, 1.62, 0.12), (0.632, 0.74, 0.6, 1.62, 0), (0.845, 0.665, 0.55, 1.6, 0)):
        p = g(px, py)
        cask((p.x, p.y, up), r, h, sea_green, px * 900)
    p = g(0.632, 0.73)
    cask((p.x + 0.02, p.y + 0.1, 1.64), 0.56, 1.5, sea_green, 40)
    for px, z, d in ((0.832, 1.7, 11.0), (0.925, 1.9, 11.2)):
        cask(((px - 0.5) * 1.2 * d, d, z), 0.5, 1.4, sea_green, px * 700)
        box(((px - 0.5) * 1.2 * d, d, z / 2), (1.2, 1.2, z), Q.wood(warm, "m_case_150", "x", (0.2, "z"), 0.4))
    for px, py, w, h, up, turn, mark, col in (
            (0.155, 0.765, 1.02, 0.76, 0, 3, "H.H.\nN 14", warm), (0.155, 0.765, 1.0, 0.76, 0.8, -4, "C O G", warm), (0.272, 0.775, 0.8, 0.78, 0, 12, "N 7", warm),
            (0.272, 0.775, 0.78, 0.78, 0.82, 5, "V.O.", warm), (0.342, 0.715, 0.72, 0.72, 0, -3, None, warm), (0.85, 0.745, 0.98, 0.86, 0, -8, "R L\n1 7", (150, 156, 142)),
            (0.945, 0.775, 1.12, 0.92, 0, 4, "N 22", (150, 156, 142)), (0.945, 0.775, 1.05, 0.95, 0.95, -5, "K. B.", (150, 156, 142)),
            (0.675, 0.99, 1.95, 0.42, 0, -5, "S T O C K H O L M", (120, 122, 110)), (0.65, 0.95, 1.25, 0.36, 0.45, 3, "N 31", (130, 132, 118)), (0.69, 0.92, 0.5, 0.36, 0.84, 14, None, (130, 132, 118))):
        p = g(px, py)
        chest_crate((p.x, p.y + 0.5 * min(w, 1.1), up), (w, min(w, 1.05), h), turn, col, mark)


# --- The table -----------------------------------------------------------------------------------------

def table_top(colour=(172, 74, 30)):
    o = box((0, 0, -0.05), (9, 7, 0.1), Q.wood(colour, "m_table", "x", None, 0.45, 0.55, 0.3, 0.8, wear=0.5))
    o.rotation_euler.z = math.radians(24)
    return o


def curl(name, material, length, radius, turns=2.4, tight=0.014, n=150, steps=40, thick=0.006, start=0.0):
    """Rolled paper lying along x, its middle on the origin: radius(t) its outer radius at the share t of its
    length; the sheet winds inwards, tight thinner each turn."""
    verts, faces = [], []
    for i in range(steps + 1):
        t = i / steps
        for k in range(n + 1):
            a = start + turns * math.tau * k / n
            r = radius(t) - tight * turns * k / n - 0.05 * radius(t) * max(0, 1 - k / (n * 0.08)) * -1
            verts.append(((t - 0.5) * length, r * math.cos(a), r * math.sin(a)))
    m = n + 1
    faces = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(steps) for k in range(n)]
    o = put(verts, faces, material, name, True)
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness = thick
    return o


def rolled_maps(cam, ends, r, band=None, knob=True):
    """A roll of charts lying from one point of the table to another, a stick through it, a red band round it."""
    a, b = Vector(ends[0]), Vector(ends[1])
    way = b - a
    yaw = math.atan2(way.y, way.x)
    parts = []
    for k, (q, tone) in enumerate(((1.0, (158, 136, 114)), (0.72, (128, 106, 86)))):
        o = curl("roll", Q.paper(tone), way.length + 0.12 * k, lambda t, q=q: r * q * (1 + 0.05 * math.sin(t * 9 + k)), 3.2, 0.02 * r / 0.15, 120, 24, 0.008, 1.2 + k)
        o.location, o.rotation_euler = (*((a + b) / 2)[:2], a.z + r), (0, 0, yaw)
        parts.append(o)
    if knob:
        t = V.Parts()
        d = way.normalized()
        c = Vector((0, 0, r))
        t.tube("wood", [a + c - d * 0.16, a + c - d * 0.03], [r * 0.4, r * 0.42], 20)
        t.tube("wood", [a + c - d * 0.05, a + c + d * 0.2], [r * 0.25, r * 0.25], 16)
        t.done({"wood": Q.wood((66, 40, 28), "m_knob", "x")}, Matrix.Identity(4), {})
    if band:
        o = curl("band", Q.simple((120, 26, 20), 0.6, 0.3, "m_band", 0.3, 20), band[1], lambda t: r * 1.045, 1.02, 0.0, 80, 4, 0.004)
        o.location, o.rotation_euler = a.lerp(b, band[0]) + Vector((0, 0, r)), (0, 0, yaw)


def chart_cloth(corner, along, wide, deep, material, seed, lift=0.03, rim=0.03):
    """An old chart spread over the table from a corner, its edges a little up and worn uneven."""
    way = math.radians(along)
    u, v = Vector((math.cos(way), math.sin(way), 0)), Vector((-math.sin(way), math.cos(way), 0))
    n, m = 110, 90
    X, Y = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, m + 1))
    wave = lift * (0.6 + rumple(X * 5, Y * 5, 1.0, seed, 3)) + rim * np.exp(-np.minimum(np.minimum(X, 1 - X) * wide, np.minimum(Y, 1 - Y) * abs(deep)) / 0.05) * (0.7 + rumple(X * 9, Y * 9, 1.0, seed + 1, 3))
    ragged = 0.012 * rumple(X * 40 + 3, Y * 40, 1.0, seed + 2, 3)
    pts = [Vector(corner) + u * (x * wide + r) + v * (y * deep + r) + Vector((0, 0, 0.004 + max(0.0, w))) for x, y, w, r in zip(X.ravel(), Y.ravel(), wave.ravel(), ragged.ravel())]
    c = n + 1
    return put(pts, [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(m) for i in range(n)], material, "chart", True,
               {"on": np.stack([X.ravel() * wide, Y.ravel() * deep, 0 * X.ravel()], -1)}), u, v


def chart_ink(name, seed=3.0, paper=(170, 134, 92), ink=(74, 44, 34), sea=(120, 92, 84), scale=1.5, foxed=1.0):
    """An old chart's drawing: coasts with their shores hatched, hills inland, ruled lines, all faded into the
    skin it is drawn on. Its own invented land."""
    n = S.Net(name, 0.9, 0.08)
    at = n.colour_of("on")
    x, y, _ = n.node("SeparateXYZ", at).outputs[:3]
    f = n.noise(n.node("VectorMath", at, (seed, seed * 1.7, seed), operation="ADD").outputs[0], scale, 7, 0.6)
    land = n.span(f, 0.497, 0.503, 0.0, 1.0)
    c = n.mix(land, n.times(S.lin(*sea), n.span(n.math("SINE", n.math("MULTIPLY", f, 420.0)), -1, 1, 0.8, 1.12)), S.lin(*paper))
    coast = n.span(n.math("ABSOLUTE", n.math("SUBTRACT", f, 0.5)), 0.003, 0.009, 1.0, 0.0)
    hills = n.math("MULTIPLY", n.span(n.noise(at, scale * 6.0, 3, 0.7), 0.56, 0.6, 0.0, 0.8), n.span(f, 0.53, 0.58, 0.0, 1.0))
    for v, k in ((coast, 0.9), (hills, 0.55)):
        c = n.mix(n.math("MULTIPLY", v, k), c, S.lin(*ink))
    for line in (n.math("ADD", n.math("MULTIPLY", x, 2.1), y), n.math("SUBTRACT", x, n.math("MULTIPLY", y, 1.3)), x, y):
        e = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", line, 2.3)), 0.5))
        c = n.mix(n.span(e, 0.486, 0.494, 0.0, 0.35), c, S.lin(*ink))
    blot, fibre = n.noise(at, 4.0, 6, 0.7), n.noise(at, 50.0, 4, 0.75)
    c = n.times(c, n.span(blot, 0.3, 0.7, 1 - 0.55 * foxed, 1.2))
    c = n.times(c, n.span(fibre, 0.3, 0.7, 0.62, 1.25))
    n.bump(n.math("ADD", fibre, n.math("MULTIPLY", blot, 2.0)), 0.6, 0.008)
    return n.done(c)


def scene_10():
    cam = look((0.0, -2.35, 2.15), (0.0, 0.0, 0.0), 50)
    room((70, 44, 34), 0.32)
    lamp((-1.5, 1.5, 2.3), (0.1, -0.1, 0), 92, 0.26, (255, 232, 204))
    lamp((-2.0, -2.4, 2.2), (0, 0, 0), 20, 1.6, (255, 214, 184))
    g = lambda px, py, z=0.0: spot(cam, px, py, z)  # noqa: E731
    table_top()
    # The chart, a red legend along its upper edge.
    chart, u, v = chart_cloth(g(0.425, 0.735), 36, 2.6, -1.9, chart_ink("m_chart_10", 3.3, (176, 138, 100), (70, 40, 34), (134, 104, 96)), 10, 0.02, 0.02)
    red = Q.simple((132, 44, 34), 0.95, name="m_legend", vary=0.35, scale=30, alpha=0.75)
    w = writing("T E R R A R V M   O R B I S", 0.115, red)
    w.visible_shadow = False
    w.matrix_world = Matrix.Translation(g(0.425, 0.735) + u * 1.12 + v * -0.105 + Vector((0, 0, 0.045))) @ Matrix.Rotation(math.radians(36), 4, "Z")
    # The rolls behind.
    rolled_maps(cam, (g(0.055, 0.31), g(1.02, 0.045)), 0.135, (0.48, 0.13))
    rolled_maps(cam, (g(0.045, 0.16), g(0.80, -0.07)), 0.12, None)
    p = g(0.0, 0.05)
    rolled_maps(cam, (p + Vector((0.1, 0, 0.17)), g(0.7, -0.10) + Vector((0, 0, 0.17))), 0.11, None)
    # The scroll, its ends flared, a white ribbon round it, the seal on the ribbon.
    a, b = g(0.225, 0.485), g(0.665, 0.80)
    way = (b - a).to_2d()
    yaw = math.atan2(way.y, way.x)
    r = lambda t: 0.142 + 0.062 * abs(2 * t - 1) ** 2.2  # noqa: E731
    low = 0.17
    skin = curl("scroll", Q.paper((200, 182, 154)), way.length, r, 2.6, 0.013, 180, 60, 0.006, -1.9)
    mid = (a + b) / 2
    skin.location, skin.rotation_euler = (mid.x, mid.y, low), (0, 0, yaw)
    silk = Q.simple((226, 216, 206), 0.5, 0.35, "m_silk", 0.12, 14, 0.15)
    band = curl("ribbon", silk, 0.13, lambda t: r(0.47) + 0.006, 1.01, 0.0, 90, 6, 0.003)
    c = a.lerp(b, 0.47)
    band.location, band.rotation_euler = (c.x, c.y, low), (0, 0, yaw)
    along, across = Vector((math.cos(yaw), math.sin(yaw), 0)), Vector((math.sin(yaw), -math.cos(yaw), 0))
    s = c + across * 0.2 + Vector((0, 0, 0.13)) - along * 0.03
    seal(s, 0.125, (across * 0.72 + Vector((0, 0, 0.69)) - along * 0.05).normalized())
    for k, (dx, turn) in enumerate(((-0.045, -8), (0.05, 10))):
        tail(s + across * 0.02 + along * dx + Vector((0, 0, -0.06)), across + along * math.tan(math.radians(turn)), 0.17, 0.07, silk)
    # The inkwell and its quill.
    at = g(0.495, 0.395)
    glass = Q._once("m_glass", lambda name: blue_glass(name))
    pose(turned([(0.0, 0.0), (0.125, 0.0), (0.142, 0.015), (0.146, 0.05), (0.143, 0.17), (0.13, 0.205), (0.09, 0.222), (0.082, 0.24), (0.086, 0.252), (0.1, 0.262), (0.1, 0.285), (0.09, 0.295), (0.074, 0.292),
                 (0.07, 0.25), (0.07, 0.2)], glass, 48), at)
    pose(turned([(0.0, 0.205), (0.1, 0.205)], Q.simple((12, 12, 26), 0.1, 0.8, "m_ink", 0.1), 24), at)
    quill(at + Vector((0.01, 0.0, 0.1)), at + Vector((-0.2, 0.26, 0.95)), cam)


def blue_glass(name):
    n = S.Net(name, 0.16, 0.6)
    n.b.inputs["Transmission Weight"].default_value = 0.35
    n.b.inputs["Coat Weight"].default_value = 0.6
    pos = n.node("TexCoord").outputs["Object"]
    v = n.noise(pos, 11.0, 4)
    n.bump(v, 0.25, 0.01)
    return n.done(n.times(S.lin(116, 122, 176), n.span(v, 0.3, 0.7, 0.7, 1.2)))


def seal(at, r, face):
    """Red wax pressed with a stamp: a lipped, uneven disc, a crowned ship's wheel of raised lines in it."""
    n = S.Net("m_wax", 0.28, 0.5)
    n.b.inputs["Subsurface Weight"].default_value = 0.25
    n.b.inputs["Subsurface Radius"].default_value = (0.03, 0.006, 0.004)
    n.b.inputs["Coat Weight"].default_value = 0.4
    m = n.done(n.times(S.lin(186, 26, 20), n.span(n.noise(n.node("TexCoord").outputs["Object"], 30.0, 4), 0.3, 0.7, 0.75, 1.15)))
    N, R = 96, 46
    verts, faces = [], []
    for j in range(R + 1):
        q = j / R
        for k in range(N):
            a = math.tau * k / N
            rim = 1 + 0.05 * math.sin(2 * a + 1) + 0.03 * math.sin(5 * a) + 0.012 * math.sin(9 * a + 2)
            rad = r * q * rim
            x, y = q * math.cos(a), q * math.sin(a)
            z = 0.16 * r
            if q > 0.82:
                z = r * (0.16 + 0.15 * math.sin(math.pi * min(1, (q - 0.82) / 0.18) * 0.62)) * (1 if q < 0.985 else 0.35)
            elif q > 0.68:
                z += 0.05 * r * (1 if 0.70 < q < 0.735 else 0) + 0.045 * r * (math.sin(a * 26) > 0.2) * (0.755 < q < 0.80)
            else:
                spokes = min(abs(math.sin(a * 4)) * q, 1) < 0.07
                z += 0.075 * r * max(float(spokes and q > 0.1), float(0.36 < q < 0.46), float(q < 0.13), float(0.5 < q < 0.62 and math.cos(a * 8) > 0.6))
            verts.append((rad * math.cos(a), rad * math.sin(a), z))
    faces = [(j * N + k, j * N + (k + 1) % N, (j + 1) * N + (k + 1) % N, (j + 1) * N + k) for j in range(R) for k in range(N)]
    back = len(verts)
    verts += [(1.0 * r * math.cos(math.tau * k / N), r * math.sin(math.tau * k / N), -0.02) for k in range(N)]
    faces += [(R * N + k, R * N + (k + 1) % N, back + (k + 1) % N, back + k) for k in range(N)]
    o = put(verts, faces, m, "seal", True)
    o.location = at
    o.rotation_euler = Vector(face).to_track_quat("Z", "Y").to_euler()


def tail(at, way, length, wide, material):
    """A ribbon's end, cut like a swallow's tail, hanging and lying on the table."""
    way = Vector((way.x, way.y, 0)).normalized()
    q = Vector((-way.y, way.x, 0))
    n = 24
    verts, faces = [], []
    for i in range(n + 1):
        t = i / n
        z = max(0.014 + 0.012 * math.sin(t * 7), at[2] * (1 - t * 2.0))
        p = Vector((at[0], at[1], 0)) + way * (length * t) + Vector((0, 0, z))
        for k in (-1, 0, 1):
            cut = 0.0 if i < n else (0.0 if k else -0.34 * wide * 2)
            verts.append(p + q * (k * wide / 2) + way * cut)
    faces = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n) for k in (0, 1)]
    o = put(verts, faces, material, "tail", True)
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.003


def quill(foot, tip, cam):
    """A goose feather: its shaft and a vane on either side with the barbs drawn in it."""
    foot, tip = Vector(foot), Vector(tip)
    d = (tip - foot).normalized()
    wide = d.cross(Vector(cam.location) - foot).normalized()
    n = 60
    line = [foot.lerp(tip, i / n) + wide * (0.05 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    t = V.Parts()
    t.tube("wood", line, [0.013 * (1 - 0.7 * i / n) + 0.002 for i in range(n + 1)], 8)
    t.done({"wood": Q.simple((214, 196, 160), 0.5, 0.3, "m_shaft", 0.15)}, Matrix.Identity(4), {})
    m = S.Net("m_vane", 0.8, 0.15)
    x, y, _ = m.node("SeparateXYZ", m.colour_of("on")).outputs[:3]
    barb = m.math("SINE", m.math("MULTIPLY", m.math("ADD", y, m.math("MULTIPLY", x, -0.9)), 520.0))
    c = m.times(S.lin(206, 196, 206), m.span(barb, -1, 1, 0.68, 1.08))
    c = m.times(c, m.span(m.noise(m.colour_of("on"), 14.0, 4), 0.3, 0.7, 0.7, 1.1))
    m.bump(barb, 0.5, 0.004)
    m = m.done(c)
    up = d.cross(wide)
    rnd = random.Random(3)
    for s, w in ((1, 0.085), (-1, 0.055)):
        verts, on = [], []
        first = int(n * 0.24)
        for i in range(first, n + 1):
            q = (i - first) / (n - first)
            full = w * (min(1, q * 5) ** 0.7) * (1 - q ** 5) * (1 - (0.35 if rnd.random() < 0.09 else 0))
            for k in range(5):
                e = k / 4
                verts.append(line[i] + wide * (s * full * e) + d * (0.6 * full * e) + up * (0.016 * math.sin(math.pi * e)))
                on.append((full * e, i / n, 0))
        rows = n - first
        put(verts, [(i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5) for i in range(rows) for k in range(4)], m, "vane", True, {"on": on})


def coin_metal(name, colour, dark):
    """A struck coin: a head in relief, letters round it, dirt in its hollows."""
    n = S.Net(name, 0.3, 0.5)
    n.b.inputs["Metallic"].default_value = 0.4
    x, y, own = n.node("SeparateXYZ", n.colour_of("on")).outputs[:3]
    r = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    a = n.math("ARCTAN2", y, x)
    seed = n.math("MULTIPLY", n.node("ObjectInfo").outputs["Random"], 60.0)
    head = n.span(n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 2.3), n.math("MULTIPLY", y, 2.0), seed).outputs[0], 1.0, 3, 0.55), 0.42, 0.47, 0.0, 1.0)
    head = n.math("MULTIPLY", head, n.span(r, 0.55, 0.62, 1.0, 0.0))
    lines = n.math("MULTIPLY", n.span(n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 9.0), n.math("MULTIPLY", y, 9.0), seed).outputs[0], 1.0, 2, 0.5), 0.5, 0.56, 0.0, 0.5), n.span(r, 0.55, 0.62, 1.0, 0.0))
    ring = n.math("MULTIPLY", n.span(r, 0.67, 0.69, 0.0, 1.0), n.span(r, 0.83, 0.85, 1.0, 0.0))
    letters = n.math("MULTIPLY", ring, n.span(n.noise(n.node("CombineXYZ", n.math("MULTIPLY", a, 5.0), n.math("MULTIPLY", r, 7.0), seed).outputs[0], 1.0, 1, 0.5), 0.48, 0.54, 0.0, 0.9))
    relief = n.math("ADD", n.math("ADD", head, lines), letters)
    wear = n.noise(n.node("TexCoord").outputs["Object"], 40.0, 4)
    c = n.mix(n.span(relief, 0.0, 0.6, 0.0, 1.0), S.lin(*dark), S.lin(*colour))
    c = n.mix(n.span(r, 0.86, 0.9, 0.0, 1.0), c, S.lin(*colour))
    c = n.times(c, n.span(wear, 0.3, 0.7, 0.7, 1.12))
    n.bump(relief, 1.0, 0.006)
    return n.done(c)


def coins():
    """One silver and one gold coin, a unit across the half, to be stood about."""
    out = []
    for name, colour, dark in (("silver", (238, 244, 250), (136, 142, 156)), ("gold", (246, 222, 172), (150, 112, 68))):
        prof = [(0.0, 0.10), (0.84, 0.10), (0.87, 0.13), (0.97, 0.13), (1.0, 0.10), (1.0, -0.10), (0.96, -0.13), (0.0, -0.13)]
        m = coin_metal("m_" + name, colour, dark)
        o = turned(prof, m, 44, name, False)
        a = o.data.attributes.new("on", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.array([(v.co.x, v.co.y, 0) for v in o.data.vertices], np.float32).ravel())
        o.modifiers.new("edges", "BEVEL").width = 0.01
        o.location = (0, 0, -50)
        out.append(o)
    return out


def drop(coin, at, r, rnd, tilt=5.0):
    o = again(coin, (at[0], at[1], at[2] + r * 0.13 + 0.012), rnd.uniform(0, 6.3), r)
    o.rotation_euler = (math.radians(rnd.uniform(-tilt, tilt)), math.radians(rnd.uniform(-tilt, tilt)), rnd.uniform(0, 6.3))
    return o


def scene_11():
    cam = look((0.0, -2.35, 2.15), (0.0, 0.0, 0.0), 50)
    room((60, 44, 38), 0.3)
    lamp((-1.7, 0.9, 2.5), (0.2, -0.1, 0), 118, 0.3, (255, 232, 200))
    lamp((-1.6, -2.4, 1.8), (0.2, 0, 0), 24, 1.6, (255, 222, 196))
    lamp((2.4, 1.6, 2.2), (0.8, 0, 0.3), 16, 0.8, (150, 210, 255))
    g = lambda px, py, z=0.0: spot(cam, px, py, z)  # noqa: E731
    table_top((150, 66, 30))
    chart_cloth(g(0.30, 0.71), 9, 1.5, -1.6, chart_ink("m_chart_11", 7.1, (150, 116, 80), (66, 42, 32), (112, 84, 74)), 11, 0.004, 0.008)
    rolled_maps(cam, (g(0.07, 0.36), g(0.52, 0.235)), 0.135, (0.93, 0.13))
    rolled_maps(cam, (g(0.06, 0.17), g(0.95, -0.05)), 0.13)
    silver, gold = coins()
    rnd = random.Random(12)
    r = 0.071
    for px, py in ((0.17, 0.52), (0.115, 0.64), (0.325, 0.40), (0.265, 0.455), (0.305, 0.45), (0.28, 0.51), (0.395, 0.34), (0.385, 0.455), (0.505, 0.415), (0.60, 0.765), (0.31, 0.805), (0.35, 0.83),
                   (0.235, 0.895), (0.36, 0.90), (0.32, 0.955), (0.58, 0.63), (0.45, 0.555)):
        drop(silver, g(px, py), r * rnd.uniform(0.92, 1.05), rnd)
    drop(silver, g(0.565, 0.65) + Vector((0, 0, 0.018)), r, rnd)
    drop(silver, g(0.33, 0.64) + Vector((0.03, 0, 0.02)), r, rnd, 9)
    drop(silver, g(0.50, 0.905) + Vector((0, 0, 0.022)), r * 1.08, rnd, 8)
    for px, py, k in ((0.285, 0.625, 1.2), (0.505, 0.60, 1.55), (0.38, 0.70, 1.25), (0.425, 0.66, 1.15), (0.47, 0.715, 1.25), (0.49, 0.845, 1.3), (0.655, 0.965, 1.3), (0.50, 0.355, 1.1)):
        drop(gold, g(px, py), r * k, rnd)
    for k in range(13):
        drop(gold, g(0.443, 0.515) + Vector((rnd.uniform(-0.006, 0.006), rnd.uniform(-0.006, 0.006), k * 0.0265)), r * 1.0, rnd, 1.5)
    for k in range(6):
        drop(gold if k in (4, 5) else silver, g(0.375, 0.59) + Vector((rnd.uniform(-0.007, 0.007), rnd.uniform(-0.007, 0.007), k * 0.024)), r * 1.0, rnd, 1.5)
    # The chest: leather panels in bands of blue-green iron, its lid thrown back, full of coins.
    front = g(0.77, 0.945)
    yaw = math.radians(21)
    u, v = Vector((math.cos(yaw), math.sin(yaw), 0)), Vector((-math.sin(yaw), math.cos(yaw), 0))
    long, deep, high = 0.95, 1.04, 0.56
    iron = Q.metal((112, 158, 170), 0.3, "m_teal", 0.22, 9, (70, 92, 100))
    skin = Q.simple((66, 30, 22), 0.6, 0.3, "m_leather", 0.5, 5, 0.5)
    velvet = Q.simple((36, 78, 88), 0.9, 0.1, "m_lining", 0.3, 20)
    at = lambda a, b, z=0.0: front + u * a + v * b + Vector((0, 0, z))  # noqa: E731
    t = 0.05
    for a, b, sx, sy in ((long / 2, t / 2, long, t), (long / 2, deep - t / 2, long, t), (t / 2, deep / 2, t, deep), (long - t / 2, deep / 2, t, deep)):
        box(at(a, b, high / 2), (sx, sy, high), skin, yaw)
    box(at(long / 2, deep / 2, high * 0.35), (long - 2 * t, deep - 2 * t, 0.02), velvet, yaw)
    for a, b, sx, sy in ((long / 2, t + 0.004, long - 2 * t, 0.01), (long / 2, deep - t - 0.004, long - 2 * t, 0.01), (long - t - 0.004, deep / 2, 0.01, deep - 2 * t)):
        box(at(a, b, high * 0.7), (sx, sy, high * 0.6), velvet, yaw)
    w = 0.095
    edge = lambda c, size: soft(box(c, size, iron, yaw), 0.018)  # noqa: E731
    for z in (0.035, high - 0.02):
        for b in (0, deep):
            edge(at(long / 2, b, z), (long + w, w * 0.8, w * 0.8))
        for a in (0, long):
            edge(at(a, deep / 2, z), (w * 0.8, deep + w, w * 0.8))
    for a in (0, long):
        for b in (0, deep):
            edge(at(a, b, high / 2), (w, w, high))
    # The bands' ragged inner edge on the panels.
    for side, (o, way, length) in enumerate(((at(0, 0), v, deep), (at(0, 0), u, long))):
        ragged(o - (u if side == 0 else v) * 0.004, way, length, high, iron, rnd)
    lid = at(long / 2, deep, high)
    tip = (v * math.cos(math.radians(62)) + Vector((0, 0, math.sin(math.radians(62)))))
    for a in (0, long):
        p, q = at(a, deep + 0.03, high), at(a, deep + 0.03, high) + tip * 0.9
        bar(p, q, w * 0.8, iron)
    bar(at(0, deep + 0.03, high + 0.03), at(long, deep + 0.03, high + 0.03), w * 0.7, iron)
    put([at(0, deep + 0.05, high), at(long, deep + 0.05, high), at(long, deep + 0.05, high) + tip * 0.9, at(0, deep + 0.05, high) + tip * 0.9], [(0, 1, 2, 3)], velvet, "lid")
    for k in range(330):
        a, b = rnd.uniform(0.12, long - 0.12), rnd.uniform(0.12, deep - 0.12)
        heap = high * 0.56 + 0.13 * math.sin(math.pi * a / long) * math.sin(math.pi * b / deep) + 0.05 * rnd.random()
        o = drop(gold if rnd.random() < 0.5 else silver, at(a, b, heap - (0.09 if k < 170 else 0)), r * rnd.uniform(1.0, 1.25), rnd, 24)


def soft(o, w):
    m = o.modifiers.new("edges", "BEVEL")
    m.width, m.segments = w, 3
    return o


def bar(a, b, w, material):
    a, b = Vector(a), Vector(b)
    o = box((0, 0, 0), (w, w, (b - a).length), material)
    o.location = (a + b) / 2
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return soft(o, 0.015)


def ragged(foot, way, length, high, material, rnd):
    """A band of metal beaten over a panel's edges, its inner rim uneven."""
    n = 60
    for z0, s in ((0.03, 1), (high - 0.03, -1)):
        rim = [0.045 + 0.028 * rnd.random() for _ in range(n + 1)]
        verts = [foot + way * (length * i / n) + Vector((0, 0, z0)) for i in range(n + 1)] + [foot + way * (length * i / n) + Vector((0, 0, z0 + s * (0.04 + rim[i]))) for i in range(n + 1)]
        put(verts, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], material, "band")
    for a0, s in ((0.03, 1), (length - 0.03, -1)):
        m = 30
        rim = [0.045 + 0.028 * rnd.random() for _ in range(m + 1)]
        verts = [foot + way * a0 + Vector((0, 0, high * i / m)) for i in range(m + 1)] + [foot + way * (a0 + s * (0.04 + rim[i])) + Vector((0, 0, high * i / m)) for i in range(m + 1)]
        put(verts, [(i, i + 1, m + 2 + i, m + 1 + i) for i in range(m)], material, "band")


# --- The treasure room -----------------------------------------------------------------------------------

def model(path, tall, at, yaw, material=None):
    """A Tripo model of the icons' standing `tall` high, smoothed."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == "MESH"]
    for o in keep:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o not in keep:
            bpy.data.objects.remove(o)
    co = np.array([v.co[:] for o in keep for v in o.data.vertices])
    lo, hi = co.min(0), co.max(0)
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(tall / (hi[2] - lo[2]), 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for o in keep:
        o.data.transform(m)
        o.data.shade_smooth()
        if material:
            o.data.materials.clear()
            o.data.materials.append(material)
            o.modifiers.new("weld", "WELD").merge_threshold = 1e-4 * tall
            o.modifiers.new("round", "SUBSURF").render_levels = 1
    return keep


def strongbox(at, size, yaw, shut=True, colour=(104, 54, 34)):
    """A chest of boards bound in blue-green iron with studs, its lid a half round."""
    w, d, h = size
    iron = Q.metal((104, 142, 150), 0.36, "m_bind", 0.3, 16, (62, 78, 82))
    board = Q.wood(colour, "m_chest_%d" % colour[0], "x", (0.12 * h / 0.4, "z"), 0.4, 0.5)
    parts = [box((0, 0, h * 0.32), (w, d, h * 0.64), board)]
    n = 18
    if shut:
        arc = [(d / 2 * math.cos(math.pi * k / n), h * 0.64 + h * 0.36 * math.sin(math.pi * k / n)) for k in range(n + 1)]
        verts = [(x, y, z) for x in (-w / 2, w / 2) for y, z in arc]
        parts.append(put(verts, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)] + [tuple(range(n + 1)), tuple(range(n + 1, 2 * n + 2))], board, "lid"))
    b = 0.075 * w
    for x in (-w / 2 + b / 2, 0, w / 2 - b / 2) if shut else (-w / 2 + b / 2, w / 2 - b / 2):
        if shut:
            verts = [(x + s * b / 2, y * 1.03, h * 0.64 + (z - h * 0.64) * 1.05) for s in (-1, 1) for y, z in arc]
            parts.append(put(verts, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], iron, "hoop"))
            parts[-1].modifiers.new("thick", "SOLIDIFY").thickness = 0.012 * w
        for s in (-1, 1):
            parts.append(box((x, s * d / 2, h * 0.32), (b, 0.03 * w, h * 0.66), iron))
    for z in (0.03 * h, h * 0.62):
        for s in (-1, 1):
            parts.append(box((0, s * d / 2, z), (w * 1.02, 0.035 * w, b), iron))
            parts.append(box((s * w / 2, 0, z), (0.035 * w, d * 1.03, b), iron))
    stud = Q.metal((190, 206, 210), 0.25, "m_stud", 0.1)
    if shut:
        for x in (-w / 2 + b / 2, w / 2 - b / 2):
            for k in range(1, n):
                y, z = arc[k]
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.017 * w, location=(x, y * 1.05, h * 0.64 + (z - h * 0.64) * 1.08))
                bpy.context.object.data.materials.append(stud)
                parts.append(bpy.context.object)
        parts.append(box((0, -d / 2 - 0.02 * w, h * 0.6), (0.12 * w, 0.05 * w, 0.2 * h), iron))
    for o in parts:
        for m in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
    return pose(joined(parts, "chest"), at, (0, 0, yaw))


def framed(picture, w, h, at, yaw, back, gold, rim=0.13, dim=1.0):
    """A painting in a stepped, gilt frame standing on `at` (its foot's middle) and leaning back."""
    m = bpy.data.materials.new("canvas")
    n = S.Net.__new__(S.Net)
    m.use_nodes = True
    n.m, n.t = m, m.node_tree
    n.b = n.t.nodes["Principled BSDF"]
    img = n.node("TexImage", n.colour_of("on"))
    img.image = bpy.data.images.load(picture)
    n.b.inputs["Roughness"].default_value, n.b.inputs["Specular IOR Level"].default_value = 0.5, 0.25
    pos = n.node("TexCoord").outputs["Object"]
    n.bump(n.math("ADD", n.noise(pos, 26.0, 4, 0.7, (1, 1, 0.4)), n.noise(pos, 7.0, 3)), 0.4, 0.01)
    n.done(n.times(img.outputs[0], dim))
    parts = [put([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], m, "canvas", points={"on": [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]})]
    # The frame's section, mitred round the corners: out from the canvas, and how far it stands forward.
    section = [(0.0, 0.0), (0.0, 0.03), (0.16, 0.05), (0.22, 0.035), (0.34, 0.04), (0.66, 0.1), (0.8, 0.105), (0.84, 0.085), (0.95, 0.085), (1.0, 0.06), (1.0, -0.03)]
    verts, faces = [], []
    for o, f in section:
        e = o * rim
        verts += [(-w / 2 - e, -f, -e), (w / 2 + e, -f, -e), (w / 2 + e, -f, h + e), (-w / 2 - e, -f, h + e)]
    for k in range(len(section) - 1):
        faces += [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for i in range(4)]
    parts.append(put(verts, faces, gold, "frame"))
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(-back), 4, "X") @ Matrix.Translation((0, 0, rim))
    for o in parts:
        o.matrix_world = m
    return m


def painting(name, build):
    """A picture for a frame, built and rendered before the room it hangs in."""
    out = os.path.join(HERE, "render", "painting_%s.png" % name)
    reset()
    build()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising = 48, True
    sc.render.resolution_x, sc.render.resolution_y = 640, 840
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    return out


def dancer():
    """A black figure leaping before a yellow moon, a violet cloak about it."""
    room((8, 8, 26), 1.0)
    cam = look((0, -6.2, 1.55), (0.05, 0, 1.62), 50)
    disc = turned([(0.0, 0.0), (2.0, 0.0)], Q.simple((216, 190, 74), 1.0, 0, "m_moon", 0.5, 1.6, glow=0.8), 90, "moon")
    pose(disc, (0.35, 4.0, 1.0), (90, 0, 0))
    P.person((0, 0, 0.35), 0, height=2.2, all_black=True, arms=(((-0.52, -0.05, 1.62), (-0.42, -0.1, 2.12)), ((0.5, -0.05, 1.7), (0.62, -0.1, 2.2))), legs_apart=0.32, hat=None)
    cloak = V.canvas((58, 60, 148), 0.1, 1.0)
    r = V.Rig(5)
    r.fore_and_aft((-0.55, 0.3, 2.75), (-0.1, 0.3, 1.9), (-1.75, 0.5, 0.9), (0, -0.5, 0))
    r.fore_and_aft((0.7, 0.3, 2.85), (0.1, 0.3, 1.9), (1.55, 0.5, 1.0), (0, -0.5, 0))
    r.done({"cloth": cloak}, Matrix.Identity(4), {"cloth": "cloth"})
    for k, (y, z, c) in enumerate(((2.6, 0.22, (104, 116, 190)), (1.8, -0.02, (44, 46, 122)), (0.8, -0.35, (18, 18, 58)))):
        X = np.linspace(-3.4, 3.4, 160)
        top = z + 0.6 * rumple(X * 1.0 + 9 * k, X * 0 + k, 0.7, 30 + k, 6) + 0.34 * np.abs(X)
        put([(x, y, -4) for x in X] + [(x, y, t) for x, t in zip(X, top)], [(i, i + 1, 161 + i, 160 + i) for i in range(159)], Q.simple(c, 1.0, 0, "m_cloud_%d" % k, 0.5, 2.4, glow=0.5))
    t = V.Parts()
    t.tube("wood", [(-1.35, -0.4, 3.35), (0.55, -0.4, 2.1)], 0.035, 8)
    t.done({"wood": Q.simple((190, 160, 80), 0.5, 0.4, "m_staff", 0.2)}, Matrix.Identity(4), {})
    sun(200, 40, 1.6, (190, 200, 255))


def warrior():
    """A man in blue with a round shield on a crag, a town's towers under him, a pale sky."""
    cam = look((-0.25, -6.0, 1.75), (-0.2, 0, 1.55), 46)
    O.sky(SKY, cam, 0.2, 0.5, 0.2, tone=(0.9, 0.86, 0.8), haze=(196, 206, 220), haze_height=0.35, haze_most=0.8, aspect=1.3125)
    P.person((0.2, 0, 0.75), 24, height=1.9, coat="3a62a8", coat_long=False, breeches="2a3f74", boots="3a2a20", hat="cap", hat_colour="33466e", arms=(((-0.42, -0.2, 1.35), (-0.62, -0.42, 1.55)), ((0.4, -0.1, 1.2), (0.42, -0.36, 1.12))))
    s = turned([(0.0, 0.07), (0.07, 0.07), (0.2, 0.04), (0.29, 0.0), (0.3, -0.01)], Q.metal((176, 120, 60), 0.4, "m_little_shield"), 40, "shield")
    pose(s, (0.78, -0.48, 1.9), (80, 0, 20))
    t = V.Parts()
    t.tube("wood", [(-0.44, -0.45, 0.6), (-0.44, -0.45, 3.35)], 0.03, 8)
    t.done({"wood": Q.wood((110, 76, 44), "m_spear", "z")}, Matrix.Identity(4), {})
    sun(215, 40, 2.4)
    ground = Q.land((58, 62, 66), (112, 116, 104), (146, 132, 104), 2.0, 1.0)
    terrain(-4, 4, -1.2, 3, 0.05, lambda X, Y: 0.72 - 0.75 * np.abs(X - 0.15) ** 1.5 - 0.1 * Y ** 2 + 0.22 * rumple(X, Y, 0.8, 3), ground)
    rnd = random.Random(3)
    wall = Q.stone((150, 150, 158), (0.16, 0.08))
    for _ in range(9):
        x = rnd.choice((-1, 1)) * rnd.uniform(0.75, 2.2)
        round_tower((x, 1.5 + rnd.random(), -1.6), rnd.uniform(0.1, 0.2), rnd.uniform(1.0, 2.1), wall, 6)


def scene_12():
    dark, light = painting("dancer", dancer), painting("warrior", warrior)
    reset()
    cam = look((0.0, -3.4, 1.62), (0.0, 0.0, 0.62), 40)
    room((34, 30, 40), 0.22)
    lamp((-1.5, -2.2, 3.4), (0.35, 0.2, 0.3), 52, 0.5, (255, 220, 180), 75)
    lamp((2.6, -1.0, 2.6), (1.0, 0.4, 0.2), 20, 0.8, (170, 200, 255), 110)
    g = lambda px, py, z=0.0: spot(cam, px, py, z)  # noqa: E731
    box((0, 3, -0.05), (14, 14, 0.1), Q.wood((132, 58, 30), "m_floor_12", "y", (0.34, "x"), 0.45, 0.4, 0.4))
    box((0, 6.5, 3), (16, 0.2, 7), Q.simple((22, 18, 20), 0.95, name="m_wall_12"))
    gilt, bronze = Q.metal((196, 164, 82), 0.38, "m_gilt_12", 0.35, 22, (104, 74, 34)), Q.metal((150, 104, 62), 0.42, "m_bronze_12", 0.35, 22, (84, 58, 38))
    framed(dark, 1.02, 1.75, g(0.292, 0.80), 46, 13, gilt, 0.15, 1.0)
    framed(light, 0.92, 1.28, g(0.69, 0.595), -7, 7, bronze, 0.12, 0.8)
    marble = Q.simple((186, 184, 190), 0.35, 0.4, "m_marble", 0.22, 5, 0.1)
    # The bust on its pillar, the old column behind.
    p = g(0.632, 0.695)
    turned([(0.0, 0.0), (0.15, 0.0), (0.155, 0.04), (0.13, 0.075), (0.125, 0.1), (0.108, 0.13), (0.104, 0.16), (0.1, 0.4), (0.102, 0.6), (0.11, 0.64), (0.135, 0.68), (0.14, 0.72), (0.12, 0.75), (0.0, 0.75)], marble, 44, "pillar").location = p
    model("tools/comfyui/icons/things/ambassador.glb", 0.56, p + Vector((0, 0, 0.74)), -22, marble)
    c = g(0.535, 0.52)
    k = 40
    rows = [(0.30, 0.0), (0.30, 0.06), (0.25, 0.12), (0.2, 0.42), (0.165, 0.9), (0.155, 3.0)]
    verts = [((r - (0.012 if i % 2 and z > 0.1 else 0)) * math.cos(math.tau * i / k), (r - (0.012 if i % 2 and z > 0.1 else 0)) * math.sin(math.tau * i / k), z) for r, z in rows for i in range(k)]
    put(verts, [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rows) - 1) for i in range(k)], marble, "column", True).location = c
    # The shield against the first painting, its studs.
    s = [turned([(0.0, 0.13), (0.07, 0.125), (0.09, 0.09), (0.2, 0.082), (0.33, 0.045), (0.36, 0.05), (0.39, 0.03), (0.4, 0.0), (0.385, -0.01)], Q.metal((132, 104, 58), 0.32, "m_shield", 0.6, 9, (58, 52, 50)), 60, "shield")]
    stud = Q.metal((178, 196, 200), 0.22, "m_stud", 0.1)
    for n, rad, z in ((12, 0.3, 0.06), (6, 0.17, 0.09)):
        for i in range(n):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.016, location=(rad * math.cos(math.tau * i / n), rad * math.sin(math.tau * i / n), z))
            bpy.context.object.data.materials.append(stud)
            bpy.context.object.data.shade_smooth()
            s.append(bpy.context.object)
    q = g(0.435, 0.745)
    pose(joined(s, "shield"), q + Vector((0, 0.03, 0.375)), (76, 0, 54))
    # The chests, the cases in the dark behind.
    strongbox(g(0.055, 0.80), (0.78, 0.5, 0.62), 40)
    strongbox(g(0.935, 0.55), (0.98, 0.62, 0.74), -26)
    strongbox(g(0.713, 0.835), (0.37, 0.24, 0.26), 14)
    for px, d, z, w in ((0.47, 2.6, 0, 0.75), (0.45, 2.7, 0.62, 0.6), (0.79, 3.3, 0, 1.0), (0.83, 3.4, 0.9, 0.8), (0.72, 3.2, 1.0, 0.7), (0.40, 3.0, 0, 0.8)):
        chest_crate(((px - 0.5) * 0.9 * (d + 3.4), d, z), (w, w * 0.8, w * 0.85), px * 40 - 20, (128, 104, 82))
    # The helmet, a morion with its comb.
    helmet(g(0.832, 0.715), 0.155, 30)
    # On the floor: the chart, the rolls, the ship's model.
    chart_cloth(g(0.615, 0.875), -13, 1.32, 0.86, chart_ink("m_chart_12", 5.4, (188, 172, 140), (96, 74, 60), (150, 138, 122), 2.2), 12, 0.006, 0.012)
    rnd = random.Random(9)
    for (ax, ay), (bx, by), r, up in (((0.505, 0.665), (0.443, 0.915), 0.042, 0), ((0.527, 0.675), (0.487, 0.925), 0.042, 0), ((0.553, 0.70), (0.52, 0.945), 0.043, 0), ((0.60, 0.70), (0.555, 0.905), 0.042, 0),
                                      ((0.615, 0.73), (0.585, 0.965), 0.043, 0), ((0.523, 0.67), (0.467, 0.90), 0.04, 0.075)):
        a, b = g(ax, ay), g(bx, by)
        way = b - a
        o = curl("roll", Q.paper(rnd.choice(((196, 172, 134), (182, 156, 118), (206, 186, 150)))), way.length, lambda t: r * (1 + 0.1 * abs(2 * t - 1) ** 3), 3.0, 0.006, 90, 20, 0.004, rnd.uniform(0, 6))
        o.location, o.rotation_euler = (*((a + b) / 2)[:2], r + up), (0, 0, math.atan2(way.y, way.x))
        band = curl("tie", Q.simple((122, 58, 38), 0.7, name="m_tie"), 0.035, lambda t: r * 1.07, 1.02, 0.0, 50, 2, 0.003)
        m = a.lerp(b, 0.4)
        band.location, band.rotation_euler = (m.x, m.y, r + up), (0, 0, math.atan2(way.y, way.x))
    foot = g(0.342, 0.90)
    yaw = 214
    box((foot.x, foot.y, 0.05), (0.58, 0.16, 0.1), Q.wood((70, 42, 28), "m_stand", "x"), math.radians(yaw))
    V.ship("brig", foot + Vector((0, 0, 0.13)), yaw, -30, sails=(214, 206, 190), scale=0.055, seed=3, thin=1.6, worn=0.35)


def helmet(at, r, yaw):
    """A morion: its bowl, the comb over it, the brim turned up before and behind."""
    steel = Q.metal((92, 74, 60), 0.3, "m_morion", 0.4, 30, (48, 38, 34))
    n, rows = 64, 16
    verts, faces = [], []
    for j in range(rows + 1):
        k = j / rows
        for i in range(n):
            a = math.tau * i / n
            rad, z = r * math.cos(k * math.pi / 2) ** 0.75, r * 1.25 * math.sin(k * math.pi / 2)
            comb = 0.55 * r * math.exp(-(math.sin(a) * rad / (0.13 * r)) ** 2) * k ** 0.6 * (1 - 0.35 * (math.cos(a) * rad / r) ** 2)
            verts.append((1.18 * rad * math.cos(a), rad * math.sin(a), 0.3 * r + z + comb))
    for w in (1.0, 1.28, 1.5):
        for i in range(n):
            a = math.tau * i / n
            up = (w - 1) * (1.9 * abs(math.cos(a)) ** 3 - 0.45)
            verts.append((1.18 * r * w * math.cos(a) * (1 + 0.18 * (w - 1) * abs(math.cos(a))), r * (1 + (w - 1) * 0.8) * math.sin(a), 0.3 * r + r * up))
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows) for i in range(n)]
    b = (rows + 1) * n
    faces += [(b + j * n + i, b + j * n + (i + 1) % n, b + (j + 1) * n + (i + 1) % n, b + (j + 1) * n + i) for j in range(2) for i in range(n)]
    o = put(verts, faces, steel, "helmet", True)
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    return pose(o, at, (0, 0, yaw))


SCENES = {1: scene_1, 12: scene_12, 10: scene_10, 11: scene_11, 2: scene_2, 4: scene_4, 5: scene_5, 13: scene_13, 15: scene_15, 16: scene_16}

if __name__ == "__main__":
    import missions_fire
    import missions_quay
    SCENES.update({**missions_fire.SCENES, **missions_quay.SCENES})
    argv = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(argv[0], exist_ok=True)
    for name in argv[1:] or [str(k) for k in sorted(SCENES)]:
        reset()
        SCENES[int(name)]()
        render(os.path.join(os.path.abspath(argv[0]), "mission_%s.png" % name))
