"""The pictures behind the kontor's and the transfer's boards (the original's painted harbor and water,
assets/dialogs/kontor.png and assets/transfer/tback01..03.png) as low-poly renders in the user's
harbor picture's look (tools/comfyui/refs/harbor_user.png: teal sea in flat facets, a pale sand beach, grass
in two greens, dark low-poly conifers), written to tops/<name>.jpg at twice the original's size and
carried on to both sides for a wide window, 32:9 in all (3414 x 960, issue #92).
tools/comfyui/ui/dialogs_ny.py lays the boards' paper, banner and planks over the middle 640 x 480
("backdrop" in dialogs_ny.json); wings.py cuts the sides.

    Blender -b -P tools/comfyui/kontor_ny/top_render.py -- [kontor] [tback01] [tback02] [tback03] [samples=N]

- kontor: the original's coast, traced by hand from its picture (COAST, in its pixels), stays where
  it is, so the boards' controls lie where they lay: the seller's flags and the fort (Market.KONTOR_FORT,
  90, 75, 101 x 67) on the land to the left, a sand spit running out under the fort, the fleet's
  ships (KONTOR_SHIPS) and the status and toolbar on the water, the far shore along the top right
  under the date. An orthographic camera looks down by ELEV; the ground is laid out stretched along
  the line of sight by 1 / sin(ELEV), so every point on the water shows at its pixel of the original
  while the land, the trees and the hills stand up out of it. Forest where the original has it
  (behind the far beach and along the left), none on the fort's place. The beach is brown and wet at
  the water as the original's is, for the orange labels that lie on it (the speed, the fleet's name,
  the date): on a pale one they could not be read. Beside the picture the coast is the remake's own.
- tback01..03: open sea from a camera looking down at it from a height, no horizon (as the
  original's), the facets growing with distance. TBACK01 at ordinary wind, TBACK02 at wind 14 and
  over (Market.refresh_transfer: grey, rough, white caps, overcast), TBACK03 under 2 (pale, smooth).

The light is the chart's and the battle seas': a warm sun from the upper left, a pale sky.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tops")
W, H = 640, 480
WIDE = 1707                     # the render's width in the same pixels: the picture and SideWings.SHARE to each side
SCALE = 2
PPU = 10.0
ELEV = 52.0

# The kontor's coast in the original's pixels, from the right edge to the left (land above it): the
# original's from 640 to 0, our own beside it.
COAST = [(1260, 70), (1205, 66), (1150, 52), (1095, 41), (1045, 45), (1000, 60), (962, 82), (925, 92), (880, 88), (838, 72),
         (800, 52), (756, 36), (700, 27), (640, 28), (575, 30), (532, 32), (511, 40), (502, 54), (494, 67), (450, 74), (350, 80), (250, 84),
         (205, 88), (186, 94), (182, 99), (195, 104), (212, 113), (235, 121), (250, 128), (245, 136), (210, 146),
         (150, 156), (75, 165), (0, 168), (-60, 172), (-112, 184), (-150, 203), (-196, 214), (-246, 206), (-290, 188),
         (-342, 184), (-396, 200), (-440, 226), (-500, 240), (-560, 236), (-620, 244)]
LAND = [(-620, -60), (1260, -60)] + COAST
FORT = (84, 62, 205, 150)       # the fort's place (KONTOR_FORT, with room round it): no trees
BEACH = 8.0                     # the sand's width inland of the water line, pixels

PALETTE = {
    "sea": (65, 126, 138), "shallow": (92, 150, 150), "sand": (166, 140, 94), "sand_wet": (124, 106, 76), "grass": (132, 151, 72),
    "grass_dark": (106, 125, 62), "forest_floor": (84, 104, 52), "tree": (59, 81, 42), "trunk": (92, 64, 40),
}

WEATHER = {
    # sea colour, wave height, white caps, sky colour and strength, sun energy and spread (degrees)
    "tback01": dict(sea=(58, 124, 152), amp=0.16, caps=0.0, sky=(0.62, 0.76, 0.95), sky_k=0.9, sun=3.4, spread=3, seed=1),
    "tback02": dict(sea=(68, 86, 94), amp=0.38, caps=0.06, sky=(0.74, 0.77, 0.8), sky_k=1.2, sun=1.0, spread=35, seed=2),
    "tback03": dict(sea=(112, 172, 184), amp=0.05, caps=0.0, sky=(0.75, 0.86, 1.0), sky_k=1.1, sun=3.0, spread=6, seed=3),
}


def lin(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup(samples, sky, sky_k):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:  # noqa: BLE001 - CPU is fine too
        pass
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = WIDE * SCALE
    sc.render.resolution_y = H * SCALE
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = tuple(sky) + (1,)
    bg.inputs["Strength"].default_value = sky_k
    sc.world = world
    return sc


def add_sun(energy, spread, bearing=-45.0, height=42.0):
    """The sun at bearing (degrees clockwise from the camera's line of sight, -45: behind and to the
    left, so from the upper left of the picture) and height."""
    b, h = math.radians(bearing), math.radians(height)
    toward = Vector((math.sin(b) * math.cos(h), math.cos(b) * math.cos(h), math.sin(h)))
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = energy
    data.angle = math.radians(spread)
    data.color = (1.0, 0.96, 0.88)
    sun = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()


def colour_material(name="vc", rough=0.8, ior=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    node = nt.nodes.new("ShaderNodeVertexColor")
    node.layer_name = "col"
    nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = ior
    return m


def mesh(name, verts, faces, colours, material):
    """A flat-shaded mesh, each face its colour (sRGB 0..255)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    lc = lin(np.asarray(colours, np.float64)).astype(np.float32)
    data = np.zeros((len(me.loops), 4), np.float32)
    for p in me.polygons:
        for li in p.loop_indices:
            data[li, :3] = lc[p.index]
            data[li, 3] = 1
    col.data.foreach_set("color", data.reshape(-1))
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def vary(rgb, rnd, k=0.06):
    f = 1 + rnd.uniform(-k, k)
    return tuple(min(255, max(0, c * f)) for c in rgb)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


# --- The kontor's coast -------------------------------------------------------------------------

def inside(px, py, poly):
    """Points (arrays) inside the polygon, by ray casting."""
    px, py = np.asarray(px, np.float64), np.asarray(py, np.float64)
    res = np.zeros(px.shape, bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = (y1 > py) != (y2 > py)
        xint = x1 + (py - y1) * (x2 - x1) / ((y2 - y1) if y2 != y1 else 1e-9)
        res ^= cond & (px < xint)
    return res


def coast_distance(px, py):
    px, py = np.asarray(px, np.float64), np.asarray(py, np.float64)
    best = np.full(px.shape, 1e9)
    for (x1, y1), (x2, y2) in zip(COAST[:-1], COAST[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = np.clip(((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(px - (x1 + t * dx), py - (y1 + t * dy)))
    return best


class Field:
    """The land and the coast's distance at every whole pixel of a box, for the many single points that
    darts asks about."""

    def __init__(self, box):
        self.x0, self.y0, x1, y1 = box
        xs, ys = np.meshgrid(np.arange(self.x0, x1 + 1), np.arange(self.y0, y1 + 1))
        self.land = inside(xs, ys, LAND)
        self.far = coast_distance(xs, ys)

    def at(self, x, y):
        i, j = int(round(y)) - self.y0, int(round(x)) - self.x0
        return bool(self.land[i, j]), float(self.far[i, j])


def ground(px, py, z=0.0):
    """The world point that the camera shows at picture pixel (px, py) when it lies at height z."""
    s, c = math.sin(math.radians(ELEV)), math.cos(math.radians(ELEV))
    sy = -(py - H / 2) / PPU
    return Vector(((px - W / 2) / PPU, (sy - z * c) / s, z))


def darts(rnd, box, spacing, keep, tries=30):
    """Points over box (x0, y0, x1, y1) at least spacing(x, y) apart (dart throwing on a grid)."""
    x0, y0, x1, y1 = box
    cell = 4.0
    grid = {}
    pts = []
    n = int((x1 - x0) * (y1 - y0) / 6)
    for _ in range(n * 3):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = spacing(x, y)
        if r <= 0 or not keep(x, y):
            continue
        gx, gy = int(x // cell), int(y // cell)
        reach = int(math.ceil(r / cell))
        ok = True
        for i in range(gx - reach, gx + reach + 1):
            for j in range(gy - reach, gy + reach + 1):
                for qx, qy in grid.get((i, j), ()):
                    if (qx - x) ** 2 + (qy - y) ** 2 < r * r:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            pts.append((x, y))
            grid.setdefault((gx, gy), []).append((x, y))
    return pts


def height(px, py, d, land, rnd):
    if not land:
        return -0.02 + rnd.uniform(-0.03, 0.03) * min(1.0, d / 40.0)
    rise = 0.9 * min(1.0, d / 70.0) ** 1.4
    back = 1.6 * max(0.0, min(1.0, (55 - py) / 70.0)) if px < 520 else 0.6 * max(0.0, min(1.0, (22 - py) / 30.0))
    return 0.06 + rise + back + rnd.uniform(-0.06, 0.06) * min(1.0, d / 15.0)


def clearing(px, py):
    """A smooth field over the picture, low in the forest's clearings."""
    return (math.sin(px * 0.045 + 1.3) * math.sin(py * 0.06 + 0.4)
            + 0.5 * math.sin(px * 0.11 - py * 0.07 + 2.1) + 0.3 * math.sin(px * 0.23 + py * 0.19))


def forest(px, py, d):
    """Where the original's forest stands: the land behind the far beach and along the left edge, back
    from the shore, with clearings, never on the fort's place; the spit open but for a few trees."""
    x0, y0, x1, y1 = FORT
    if x0 <= px <= x1 and y0 <= py <= y1:
        return 0.0
    if d < 14:
        return 0.0
    if px > 660:
        return 1.0 if clearing(px, py) > -0.75 else 0.15
    if px > 500:
        return 1.0 if py < 22 else 0.0
    if py < 66 - max(0, px - 300) * 0.05 or px < 62 + 13 * math.sin(py * 0.13) + 7 * math.sin(py * 0.31 + 1):
        return 1.0 if clearing(px, py) > -0.75 else 0.15
    return 0.08


def kontor(samples):
    rnd = random.Random(7)
    sc = setup(samples, (0.72, 0.8, 0.92), 0.8)
    add_sun(3.6, 3)
    # Points: the coast (every 6 pixels), a row inland at the beach's width, a row out at sea, and
    # darts over land (finer) and sea (coarser far out).
    coast_pts = []
    for (x1, y1), (x2, y2) in zip(COAST[:-1], COAST[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 6))
        for k in range(n):
            coast_pts.append((x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n))
    coast_pts.append(COAST[-1])
    rows = []
    for i in range(1, len(coast_pts) - 1):
        (ax, ay), (bx, by) = coast_pts[i - 1], coast_pts[i + 1]
        nx, ny = -(by - ay), bx - ax
        ln = math.hypot(nx, ny) or 1
        nx, ny = nx / ln, ny / ln
        x, y = coast_pts[i]
        for off in (BEACH * 0.45, BEACH, -5.0):
            qx, qy = x + nx * off, y + ny * off
            # The offset point on the side it is meant for (land for the beach row).
            if bool(inside([qx], [qy], LAND)[0]) == (off > 0) and coast_distance([qx], [qy])[0] > abs(off) * 0.7:
                rows.append((qx, qy))
    box = (-590, -50, 1230, 520)

    field = Field(box)

    def spacing(x, y):
        land, d = field.at(x, y)
        if land:
            return 9.0 if d > 4 else 0
        return 0 if d < 7 else min(34.0, 10 + d * 0.35)

    free = darts(rnd, box, spacing, lambda x, y: True)
    pts = coast_pts + rows + free
    # Corners, so the triangulation covers the frame.
    pts += [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]
    edges = [(i, i + 1) for i in range(len(coast_pts) - 1)]
    vco = [Vector((x, y)) for x, y in pts]
    out_v, _, out_f, _, _, _ = delaunay_2d_cdt(vco, edges, [], 0, 1e-4)
    P = np.array([(v.x, v.y) for v in out_v])
    is_land = inside(P[:, 0], P[:, 1], LAND)
    dist = coast_distance(P[:, 0], P[:, 1])
    on_coast = dist < 0.5
    verts = []
    zs = []
    for i, (x, y) in enumerate(P):
        z = 0.03 if on_coast[i] else height(x, y, dist[i], bool(is_land[i]), rnd)
        zs.append(z)
        verts.append(tuple(ground(x, y, z)))
    faces, colours = [], []
    for f in out_f:
        if len(f) < 3:
            continue
        cx, cy = P[list(f)].mean(0)
        land = bool(inside([cx], [cy], LAND)[0])
        d = coast_distance([cx], [cy])[0]
        if land:
            if d < BEACH * 0.9:
                c = vary(PALETTE["sand_wet" if d < BEACH * 0.45 else "sand"], rnd, 0.04)
            elif forest(cx, cy, d) >= 1.0 and clearing(cx, cy) > -0.75:
                c = vary(PALETTE["forest_floor"], rnd, 0.1)
            else:
                c = vary(PALETTE["grass"] if rnd.random() < 0.6 else PALETTE["grass_dark"], rnd, 0.06)
        else:
            t = max(0.0, 1.0 - d / 30.0)
            c = vary(mix(PALETTE["sea"], PALETTE["shallow"], t * 0.8), rnd, 0.05)
        faces.append(f)
        colours.append(c)
    mesh("coast", verts, faces, colours, colour_material("ground", 0.75, 0.35))
    trees(rnd, zs, P, is_land, dist)
    camera_ortho()
    render(sc, "kontor")


def trees(rnd, zs, P, is_land, dist):
    """Low-poly conifers (a trunk and two stacked six-sided cones) in the forest, one mesh."""
    box = (-585, -40, 1225, 260)
    field = Field(box)
    spots = darts(rnd, box, lambda x, y: 8.0 if field.at(x, y)[0] else 0, lambda x, y: True)
    verts, faces, colours = [], [], []
    for x, y in spots:
        d = coast_distance([x], [y])[0]
        f = forest(x, y, d)
        if f <= 0 or rnd.random() > f:
            continue
        z = height(x, y, d, True, rnd) - 0.05
        base = ground(x, y, z)
        hgt = rnd.uniform(1.2, 2.3)
        r = hgt * rnd.uniform(0.28, 0.34)
        green = vary(PALETTE["tree"], rnd, 0.14)
        dark = tuple(c * 0.82 for c in green)
        for k, (z0, z1, rr) in enumerate(((0.25, 0.75, 1.0), (0.55, 1.0, 0.72))):
            add_cone(verts, faces, colours, base + Vector((0, 0, hgt * z0)), r * rr, hgt * (z1 - z0), 6,
                     green if k else dark, rnd.uniform(0, math.pi))
        add_cone(verts, faces, colours, base, r * 0.18, hgt * 0.3, 4, PALETTE["trunk"], 0.0, r_top=r * 0.18)
    if faces:
        mesh("trees", verts, faces, colours, colour_material("trees", 0.85, 0.2))


def add_cone(verts, faces, colours, base, r, h, n, rgb, turn, r_top=0.0):
    i0 = len(verts)
    for k in range(n):
        a = turn + 2 * math.pi * k / n
        verts.append(tuple(base + Vector((math.cos(a) * r, math.sin(a) * r, 0))))
    if r_top > 0:
        for k in range(n):
            a = turn + 2 * math.pi * k / n
            verts.append(tuple(base + Vector((math.cos(a) * r_top, math.sin(a) * r_top, h))))
        for k in range(n):
            faces.append((i0 + k, i0 + (k + 1) % n, i0 + n + (k + 1) % n, i0 + n + k))
            colours.append(rgb)
        return
    verts.append(tuple(base + Vector((0, 0, h))))
    apex = i0 + n
    for k in range(n):
        faces.append((i0 + k, i0 + (k + 1) % n, apex))
        colours.append(rgb)
    faces.append(tuple(i0 + k for k in reversed(range(n))))
    colours.append(rgb)


def camera_ortho():
    s, c = math.sin(math.radians(ELEV)), math.cos(math.radians(ELEV))
    look = Vector((0, c, -s))
    data = bpy.data.cameras.new("cam")
    data.type = "ORTHO"
    data.ortho_scale = WIDE / PPU
    data.clip_end = 1000
    cam = bpy.data.objects.new("cam", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = -look * 200
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam


# --- The transfer's open sea ------------------------------------------------------------------

def sea(name, samples):
    w = WEATHER[name]
    rnd = random.Random(w["seed"])
    sc = setup(samples, w["sky"], w["sky_k"])
    # From the left, out of the line the sea would mirror it along (the original's glare would
    # blow the low-poly facets out white).
    add_sun(w["sun"], w["spread"], bearing=-115.0, height=40.0)
    cam_h, pitch, fov = 9.0, 42.0, 56.0
    # Rows outward from the camera, the spacing growing with the distance, jittered.
    pts = []
    d = 2.0
    while d < 140:
        s = 0.55 + 0.045 * d
        half = d * 1.2 + 14
        x = -half + rnd.uniform(0, s)
        while x < half:
            pts.append((x + rnd.uniform(-0.3, 0.3) * s, d + rnd.uniform(-0.3, 0.3) * s, s))
            x += s
        d += s * 0.87
    vco = [Vector((x, y)) for x, y, _ in pts]
    out_v, _, out_f, out_orig, _, _ = delaunay_2d_cdt(vco, [], [], 0, 1e-5)
    zs = []
    for v in out_v:
        swell = math.sin(v.x * 0.35 + v.y * 0.22) * 0.5 + math.sin(v.x * -0.17 + v.y * 0.41) * 0.5
        zs.append(w["amp"] * (0.6 * rnd.uniform(-1, 1) + 0.5 * swell))
    verts = [(v.x, v.y, z) for v, z in zip(out_v, zs)]
    faces, colours = [], []
    for f in out_f:
        if len(f) < 3:
            continue
        zc = sum(zs[i] for i in f) / len(f)
        c = vary(w["sea"], rnd, 0.05)
        faces.append(f)
        colours.append(c)
        # White caps: on a crest, a fleck of foam in the facet's highest corner (a third of its size,
        # a little above it).
        if w["caps"] and zc > w["amp"] * 0.2 and rnd.random() < w["caps"] * 4:
            top = max(f, key=lambda i: zs[i])
            t = Vector(verts[top])
            k = len(verts)
            for i in f:
                v = t + (Vector(verts[i]) - t) * rnd.uniform(0.25, 0.4)
                verts.append((v.x, v.y, v.z + 0.02))
            faces.append(tuple(range(k, k + len(f))))
            colours.append(vary((226, 232, 234), rnd, 0.03))
    mesh("sea", verts, faces, colours, colour_material("sea", 0.42, 0.4))
    data = bpy.data.cameras.new("cam")
    data.lens_unit = "FOV"
    data.angle = 2 * math.atan(math.tan(math.radians(fov) / 2) * WIDE / W)
    data.sensor_fit = "HORIZONTAL"
    data.clip_end = 1000
    cam = bpy.data.objects.new("cam", data)
    sc.collection.objects.link(cam)
    cam.location = (0, 0, cam_h)
    cam.rotation_euler = (math.radians(90 - pitch), 0, 0)
    sc.camera = cam
    render(sc, name)


def render(sc, name):
    os.makedirs(OUT, exist_ok=True)
    sc.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = dict(a.split("=", 1) for a in argv if "=" in a)
    names = [a for a in argv if "=" not in a] or ["kontor", "tback01", "tback02", "tback03"]
    samples = int(opts.get("samples", 64))
    for name in names:
        reset()
        if name == "kontor":
            kontor(samples)
        else:
            sea(name, samples)


main()
