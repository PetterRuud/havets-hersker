"""A town view built in 3D and rendered to a picture. The layout is the original view's own, traced on
its 640 x 480 picture (tools/comfyui/town/views/viewNN.json); the camera is the one that picture
implies (the ground's horizon at y 95, from the river's width at the near and far banks and
FUN_0007f920's lot sizes), so a point of the layout, and every lot, lands where the original has it.
The look is the original's too (the owner's pick of five on 2026-12-28, over the bright low-poly one of
2026-12-08): worn ground, tiled roofs, dark woods, haze over the hills, a wind-drawn sky. The cattle,
horses, spruces and broadleaf trees are Tripo models (MODELS/*.glb); the houses, churches, halls,
towers and bridges are built by tools/blender/town_buildings.py, the palms and the ground here; the
materials are tools/blender/town_surfaces.py's.

    Blender -b -P tools/blender/town_view.py -- LAYOUT.json MODELS OUT.png [width=1600] [height=1200] [samples=48]
        [look=LOOK.json]

writes OUT with a clear sky, OUT_far.png (everything's distance, over FAR_MAX) and OUT_depth.png (the
objects' distance, for the game); tools/comfyui/town/finish_view.py puts the sky and the air on.

LOOK is a town set's look (tools/comfyui/town/looks/sS.json): the sets it is for (so the props keep
off those towns' lots), ground and water colours, the backdrop (mountains, hills, flat or none), the
share of broadleaf trees in the woods, and for set 1 a city filling the back, for set 2 the shore's
line with palm plantations before it, for sets 3 and 5 a village on the hills. Its "grounds" are what
the set has of its own on each of the ten grounds, against set 0's layout: "without" (a key of the
layout, or one of its zones, groves or towns by number), "as" (a zone by number is another kind of
ground), "colours", "scrub", and more "zones", "groves", "towns", "roads" and so on. A town may say what
stands in it ("huts": round ones only), and a grove may be "palms" (rows this far apart) or "cane" (a
plantation). Without a look the view is set 0's (and set 4's).

The picture's 4:3 middle is always the original's frame; a wider render shows more ground at the sides.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town_buildings  # noqa: E402
import town_surfaces  # noqa: E402
from town_surfaces import linear  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
LAYOUT, MODELS, OUT = argv[:3]
opts = dict(a.split("=", 1) for a in argv[3:] if "=" in a)
WIDTH = int(opts.get("width", 1600))
HEIGHT = int(opts.get("height", 1200))
SAMPLES = int(opts.get("samples", 48))
L = json.load(open(LAYOUT))
LOOK = json.load(open(opts["look"])) if "look" in opts else {}
if "sets" in LOOK:
    _ground_number = L["lot_towns"][0] % 10
    L["lot_towns"] = [10 * s_ + _ground_number for s_ in LOOK["sets"]]
GROUND = L["lot_towns"][0] % 10
# What the look's set has of its own on this ground.
OWN = LOOK.get("grounds", {}).get(str(GROUND), {})
for _i, _kind in OWN.get("as", {}).items():
    L["zones"][int(_i)][0] = _kind
for _what in OWN.get("without", []):
    _key, *_at = _what.split()
    if _at:
        L[_key][int(_at[0])] = None
    else:
        del L[_key]
for _key in ("zones", "groves", "towns"):
    L[_key] = [e for e in L[_key] if e is not None]
for _key, _more in OWN.items():
    if _key in ("zones", "groves", "towns", "roads", "haystacks", "bushes", "mounds"):
        L[_key] = L.get(_key, []) + _more
    elif _key in ("pond", "boat", "churches", "forest"):
        L[_key] = _more


def blob(cx, cy, rx, ry):
    """An irregular patch round (cx, cy) in the picture, rx by ry across its middle: a polygon whose
    radius wanders smoothly (the same patch every render)."""
    r = random.Random(int(cx * 7919 + cy * 104729 + rx * 31))
    terms = [(r.uniform(0.08, 0.2), k, r.uniform(0, math.tau)) for k in (2, 3, 5)]
    points = []
    for i in range(28):
        a = math.tau * i / 28
        f = 1 + sum(amp * math.sin(k * a + ph) for amp, k, ph in terms)
        points.append([cx + math.cos(a) * rx * f, cy + math.sin(a) * ry * f])
    return points


def shapes(entry):
    """A polygon, or a {"blob": [cx, cy, rx, ry]} patch, as points."""
    return blob(*entry["blob"]) if isinstance(entry, dict) else entry


# Zones and groves may be given as patches; each patch is its own zone or grove.
L["zones"] = [[name, shapes(poly)] for name, poly in L["zones"]]
L["groves"] = [[shapes(poly), density, kind] for poly, density, kind in L["groves"]]

CAM_H = 10.0
PITCH = math.radians(14.0)
VFOV = math.radians(45.0)
F = 240.0 / math.tan(VFOV / 2)
FWD = np.array([0.0, math.cos(PITCH), -math.sin(PITCH)])
UP = np.array([0.0, math.sin(PITCH), math.cos(PITCH)])
RIGHT = np.array([1.0, 0.0, 0.0])

# The original's own hues (its pictures' means), a step lighter than its dark pictures.
COLOURS = {
    "tan": (152, 126, 76), "olive": (118, 104, 60), "far": (112, 100, 64), "plough": (88, 64, 42),
    "plough2": (112, 84, 54), "pale": (170, 150, 108), "field": (126, 100, 60), "crop": (62, 92, 40),
    "meadow": (56, 96, 44), "dirt": (88, 66, 46), "bank": (54, 84, 42), "road": (92, 72, 52),
    "water": (50, 68, 92), "pond": (34, 52, 62), "forest": (40, 54, 32), "rock": (96, 92, 80),
    "hill": (86, 84, 62), "hill_meadow": (120, 112, 66), "hill_wood": (38, 54, 34),
    "soil": (108, 94, 58), "ochre": (146, 114, 56), "pasture": (84, 98, 60),
    "sea": (30, 92, 116), "sand": (172, 150, 106), "chicken": (240, 236, 226), "fence": (74, 54, 38),
}
COLOURS.update({k: tuple(v) for k, v in {**LOOK.get("colours", {}), **OWN.get("colours", {})}.items()})
BACKDROP = LOOK.get("backdrop", "mountains")
ROUND_SHARE = float(LOOK.get("round_share", 0.22))
# The woods as thick as the original's: a layout's forest and grove densities times these (a grove
# of conifers is a wood, as dense as the forest; one of round trees stands scattered in a field).
FOREST_THICK = float(LOOK.get("forest_thick", 5.0))
GROVE_THICK = float(LOOK.get("grove_thick", 6.0))
ROUND_GROVE_THICK = float(LOOK.get("round_grove_thick", 2.0))
# Set 6's open ground is dotted with bushes and small trees: how many per 100 picture pixels (of a
# tree 10 pixels across, as plant counts).
SCRUB = float(OWN.get("scrub", LOOK.get("scrub", 0.0)))
# The open grounds 4 to 9 of sets 0 and 3 are darker.
if GROUND >= 4 and BACKDROP in ("mountains", "hills"):
    COLOURS["tan"] = tuple(0.84 * c for c in COLOURS["tan"])
# Set 2's shore: a line of picture points from left to right, the sea above it.
SHORE = LOOK.get("shore")
SEA = bool(SHORE)
CITY = LOOK.get("city")


def sea_at(x):
    """The picture's y of the shore at x (the sea is above it); far above the picture without a sea."""
    return np.interp(x, [p[0] for p in SHORE], [p[1] for p in SHORE]) if SEA else np.full(np.shape(x), -1e9)


def ground(x, y, z=0.0):
    """Picture point(s) to the ground plane at height z (world, metres-ish)."""
    x = np.asarray(x, np.float64)
    y = np.asarray(y, np.float64)
    ray = RIGHT * ((x - 320) / F)[..., None] + FWD + UP * ((240 - y) / F)[..., None]
    t = (z - CAM_H) / ray[..., 2]
    return np.array([0.0, 0.0, CAM_H]) + ray * t[..., None]


def picture_of(w):
    """A ground point back to the picture."""
    v = np.asarray(w, np.float64) - np.array([0.0, 0.0, CAM_H])
    depth = v @ FWD
    return 320 + (v @ RIGHT) / depth * F, 240 - (v @ UP) / depth * F


# The low hills in the open grounds (`mounds`: a hill's middle in the picture, its width and its height
# there), each as where it stands in the world, its reach across and away, and how high it is.
MOUNDS = []
for _x, _y, _wide, _high in L.get("mounds", []):
    _w = ground(_x, _y)
    _px = float((_w - np.array([0.0, 0.0, CAM_H])) @ FWD) / F
    MOUNDS.append((_w[0], _w[1], _wide * _px / 3.4, _wide * _px / 3.4 * 0.8, _high * _px))


def height(X, Y):
    """The ground's gentle swell, so that it catches the light differently, and its low hills."""
    X = np.asarray(X)
    Y = np.asarray(Y)
    up = 0.0035 * Y * (0.5 + 0.25 * np.sin(1.7 * X + 0.31 * Y) + 0.25 * np.sin(0.93 * X - 1.27 * Y + 1.0))
    for x_, y_, across, away, high in MOUNDS:
        up = up + high * np.exp(-((X - x_) / across) ** 2 - ((Y - y_) / away) ** 2) * (1 + 0.12 * np.sin(0.9 * X + 0.5 * Y))
    return up


def inside(px, py, poly):
    poly = np.asarray(poly, np.float64)
    res = np.zeros(np.shape(px), bool)
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    for a, b, c, d in zip(x0, y0, x1, y1):
        res ^= ((b > py) != (d > py)) & (px < (c - a) * (py - b) / (d - b + 1e-12) + a)
    return res


def smooth(points, step=3.0):
    """A Catmull-Rom line through the picture points, sampled about every `step` picture pixels."""
    p = [np.array(q, np.float64) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int(np.linalg.norm(c - b) / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return np.array(out)


# --- Scene ---------------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rng = random.Random(1540)


SURFACES = {
    "ground": town_surfaces.ground(), "road": town_surfaces.road(), "water": town_surfaces.water(), "sea": town_surfaces.sea(),
    "building": town_surfaces.building(), "rough": town_surfaces.rough(), "leaves": town_surfaces.leaves(),
    "hills": town_surfaces.hills(COLOURS["hill"], COLOURS["hill_wood"], COLOURS["hill_meadow"], bool(LOOK.get("hills_wooded"))),
}


def mesh_object(name, verts, faces, colours, surface="rough", soft=False):
    """A mesh with one colour per face (linear RGB, 0-1) and one of SURFACES, its faces flat or soft."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    col = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    data = np.repeat(np.asarray(colours, np.float32), [len(f) for f in faces], axis=0)
    rgba = np.concatenate([data, np.ones((len(data), 1), np.float32)], axis=1)
    col.data.foreach_set("color", rgba.ravel())
    me.materials.append(SURFACES[surface])
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), soft))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def jitter(name, n, amount=0.05):
    base = linear(COLOURS[name])
    return np.clip(base[None, :] * (1 + np.array([rng.uniform(-amount, amount) for _ in range(n)]))[:, None], 0, 1)


# --- Ground: a fine grid in the picture's own space, its zones with worn edges ---------------------
def soft_noise(shape, cell, seed):
    """Smooth noise, about -1 to 1, its lumps `cell` corners across."""
    a = np.random.default_rng(seed).normal(0, 1, (int(shape[0] / cell) + 4, int(shape[1] / cell) + 4))
    yy, xx = np.arange(shape[0]) / cell, np.arange(shape[1]) / cell
    y0, x0 = yy.astype(int), xx.astype(int)
    fy, fx = yy - y0, xx - x0
    fy, fx = (3 * fy ** 2 - 2 * fy ** 3)[:, None], (3 * fx ** 2 - 2 * fx ** 3)[None, :]
    g = lambda i, j: a[np.ix_(y0 + i, x0 + j)]
    return ((g(0, 0) * (1 - fx) + g(0, 1) * fx) * (1 - fy) + (g(1, 0) * (1 - fx) + g(1, 1) * fx) * fy) * 0.8


forest_poly = L["forest"][0]
# A ground without a river (6 to 9) gets no banks.
RIVER = L.get("river", {"width": 0.0, "line": []})
if RIVER["line"]:
    river_line = smooth(RIVER["line"], 2.0)
    river_world = ground(river_line[:, 0], river_line[:, 1])
else:
    river_line = np.zeros((0, 2))
    river_world = np.array([[0.0, 1e6, 0.0]])
pond_world = ground(*np.asarray(L["pond"], np.float64).T) if "pond" in L else np.zeros((0, 3))
pond_level = float(np.max(height(pond_world[:, 0], pond_world[:, 1]))) + 0.04 if len(pond_world) else 0.0


def build_ground():
    """The ground's mesh: at each corner its zone's colour ("col"), the way and strength of the
    plough's rows ("field"), and whether it is crop or grass ("more"), for the ground's material."""
    xs = np.arange(-700, 1341, 2.5)
    ys = np.concatenate([np.arange(108, 200, 1.2), np.arange(200, 530, 2.0)])
    gx, gy = np.meshgrid(xs, ys)
    shape = gx.shape
    # The zones are looked up a little off, so that their edges wander.
    wx = gx + 5 * soft_noise(shape, 9, 1) + 2.5 * soft_noise(shape, 3, 2)
    wy = gy + (2.6 * soft_noise(shape, 9, 3) + 1.3 * soft_noise(shape, 3, 4)) * np.clip((gy - 100) / 200, 0.3, 1.4)
    w = ground(gx, gy)
    w[..., 2] = height(w[..., 0], w[..., 1])
    kind = np.full(shape, "tan", dtype=object)
    rows = np.zeros(shape + (3,), np.float32)
    crop = np.zeros(shape, np.float32)
    for i, (name, poly) in enumerate(L["zones"]):
        here = inside(wx, wy, poly)
        kind[here] = name
        crop[here] = name.startswith("crop")
        a = random.Random(i * 31 + 5).uniform(0, math.pi)
        rows[here] = (math.cos(a), math.sin(a), 1.0) if name.startswith(("plough", "crop")) else (0.0, 0.0, 0.0)
    kind[inside(wx, wy, forest_poly)] = "far" if CITY or SEA else "forest"
    if SEA:
        # The land comes down to its shore as sand, and lies under the sea beyond it.
        above = gy - sea_at(gx) + 1.5 * soft_noise(shape, 5, 6)
        kind[above < 9] = "sand"
        w[..., 2] = np.where(above < 0, -0.6, w[..., 2] * np.clip(above / 25.0, 0, 1))
    grass = np.isin(kind, ("meadow", "pasture", "bank", "forest", "crop")).astype(np.float32)
    flat = w.reshape(-1, 3)
    if RIVER["line"]:
        d = np.concatenate([np.min(np.linalg.norm(flat[k:k + 4000, None, :2] - river_world[None, ::2, :2], axis=2), axis=1) for k in range(0, len(flat), 4000)])
        d = d.reshape(shape) - RIVER["width"] / 2 + 0.16 * soft_noise(shape, 4, 9)
        kind[d < 0.4] = "bank"
        grass[d < 0.4] = 1
        rows[d < 0.4] = 0
        # The bed lies under the water, the banks fall to it.
        w[..., 2] -= 0.12 * np.clip((0.12 - d) / 0.12, 0, 1)
    if len(pond_world):
        middle = pond_world.mean(axis=0)
        ring = lambda grow: np.array([picture_of(middle + (q - middle) * grow) for q in pond_world])
        shore = inside(wx * 0.4 + gx * 0.6, wy * 0.4 + gy * 0.6, ring(1.09))
        kind[shore] = "bank"
        grass[shore] = 1
        rows[shore] = 0
        # The land comes down to the water's level over some way, and the bed lies under it.
        near = inside(gx, gy, ring(1.05)).astype(np.float64)
        for _ in range(14):
            p = np.pad(near, 1, mode="edge")
            near = np.maximum((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4, near * 0.98)
        w[..., 2] = w[..., 2] * (1 - near) + (pond_level - 0.025) * near
        w[inside(gx, gy, ring(0.985)), 2] = pond_level - 0.16
    colour = np.zeros(shape + (3,), np.float32)
    for name in set(kind.ravel()):
        colour[kind == name] = linear(COLOURS[name])
    index = np.arange(kind.size).reshape(shape)
    faces = np.stack([index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]], axis=-1).reshape(-1, 4)
    me = bpy.data.meshes.new("ground")
    me.vertices.add(kind.size)
    me.vertices.foreach_set("co", w.reshape(-1).astype(np.float32))
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    one = np.ones(shape, np.float32)
    for name, layers in (("col", np.dstack([colour, one])), ("field", np.dstack([rows * 0.5 + 0.5, one])), ("more", np.dstack([crop, grass, one * 0, one]))):
        me.color_attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", layers.astype(np.float32).ravel())
    me.materials.append(SURFACES["ground"])
    sc.collection.objects.link(bpy.data.objects.new("ground", me))


build_ground()


def strip(name, line_pic, width, colour, lift, surface, amount=0.05):
    """A band of constant width along a picture line, on the ground; its "side" runs from 1 to -1 across."""
    pts = smooth(line_pic, 2.0)
    w = ground(pts[:, 0], pts[:, 1])
    w[:, 2] = height(w[:, 0], w[:, 1]) + lift + 0.003 * w[:, 1]
    tangent = np.gradient(w[:, :2], axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-9
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    left = w.copy()
    right = w.copy()
    left[:, :2] += normal * width / 2
    right[:, :2] -= normal * width / 2
    verts = np.concatenate([left, right])
    n = len(w)
    faces = []
    for i in range(n - 1):
        faces += [(i, i + 1, n + i), (i + 1, n + i + 1, n + i)]
    ob = mesh_object(name, verts, faces, jitter(colour, len(faces), amount), surface)
    ob.data.attributes.new("side", "FLOAT", "POINT").data.foreach_set("value", np.r_[np.ones(n), -np.ones(n)].astype(np.float32))
    return ob


if RIVER["line"]:
    strip("river", RIVER["line"], RIVER["width"], "water", 0.035, "water", 0.0)
for k, line in enumerate(L["roads"]):
    strip("road%d" % k, line, 0.46, "road", 0.03, "road")


if len(pond_world):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((p[0], p[1], pond_level)) for p in pond_world])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    mesh_object("pond", [v.co[:] for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces],
                np.tile(linear(COLOURS["pond"]), (len(bm.faces), 1)), "water")
    bm.free()

# --- The hills, far away along the horizon ---------------------------------------------------------
# The outline of the original's hills on its picture (sets 0, 3, 4 and 5 share it): high on the left,
# a dip right of the middle, rising again; past the picture's sides they roll on.
HILL_TOPS = [(-700, 66), (-420, 82), (-200, 70), (-60, 80), (60, 70), (150, 72), (240, 90), (330, 104), (420, 102), (520, 90), (620, 85), (760, 74),
             (900, 88), (1080, 72), (1340, 80)]
HILL_CREST = 300.0


def hill_height(x, d):
    """The hills' height at x, d away: up out of the plain at 150 to a crest that meets HILL_TOPS on the
    picture, with a ridge's folds on it; a flat backdrop only swells a little."""
    rise = min(1.0, max(0.0, (d - 150.0) / 130.0))
    rise = rise * rise * (3 - 2 * rise)
    p = Vector((x * 0.0062, d * 0.0075, 3.1))
    folds = 1 - abs(noise.fractal(p * 3.1, 0.9, 2.1, 5))
    if BACKDROP == "flat":
        return rise * (2.0 + 2.0 * noise.fractal(p, 1.0, 2.0, 2) + folds)
    top = np.interp(320 + x / HILL_CREST * F, [t[0] for t in HILL_TOPS], [t[1] for t in HILL_TOPS])
    crest = CAM_H + (95.0 - top) / F * HILL_CREST
    fall = 1.0 - max(0.0, (d - HILL_CREST) / 170.0) * 0.5
    return rise * fall * (crest + 5.0 * (folds - 0.75) + 3.0 * noise.fractal(p * 1.7, 1.0, 2.0, 3))


if BACKDROP != "none":
    xs_h, ds_h = np.arange(-1300, 1301, 6.0), np.arange(140.0, 470.0, 4.5)
    n_h = len(xs_h)
    verts_h = [(x, d, hill_height(x, d)) for d in ds_h for x in xs_h]
    faces_h = [(i * n_h + j, i * n_h + j + 1, (i + 1) * n_h + j + 1, (i + 1) * n_h + j) for i in range(len(ds_h) - 1) for j in range(n_h - 1)]
    mountains = mesh_object("mountains", verts_h, faces_h, np.tile(linear(COLOURS["hill"]), (len(faces_h), 1)), "hills", soft=True)
    # They cast no shadow: with the sun from behind, their foot's shadow drew a dark line across the forest.
    mountains.visible_shadow = False
# The ground beyond the grid, to the horizon, where no hills stand behind it: land or the sea.
if SEA:
    near_sea = float(ground(320, max(p[1] for p in SHORE) + 12)[1])
    mesh_object("beyond", [(-6000, near_sea, -0.05), (6000, near_sea, -0.05), (6000, 9000, -0.05), (-6000, 9000, -0.05)], [(0, 1, 2, 3)], [linear(COLOURS["sea"])], "sea")
else:
    far_y = float(ground(320, 113)[1])
    mesh_object("beyond", [(-6000, far_y - 20, -0.06), (6000, far_y - 20, -0.06), (6000, 9000, -0.06), (-6000, 9000, -0.06)], [(0, 1, 2, 3)], [linear(COLOURS["far"])])


# --- Models ---------------------------------------------------------------------------------------
def load_model(path, size, axis="footprint"):
    """A Tripo model joined into one mesh, standing on z 0, its middle at the origin, `size` across
    (its larger horizontal side) or long (axis="length"). Returns (mesh data, its long axis: x or y)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.parent = None
    ob.data.transform(ob.matrix_world)
    ob.matrix_world.identity()
    for o in new:
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o)
    co = np.array([v.co[:] for v in ob.data.vertices])
    lo, hi = co.min(0), co.max(0)
    ob.data.transform(Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    ext = hi - lo
    k = size / max(ext[0], ext[1])
    ob.data.transform(Matrix.Scale(k, 4))
    sc.collection.objects.unlink(ob)
    return ob.data, ("x" if ext[0] >= ext[1] else "y"), ext * k


def tone(data, saturation=1.0, value=1.0, hue=0.5):
    """Tones a model's texture (Tripo's colours run bright): a Hue/Saturation node before its colour."""
    for m in data.materials:
        if m is None or not m.use_nodes:
            continue
        nt_ = m.node_tree
        bsdf_ = next((n for n in nt_.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_ is None or not bsdf_.inputs["Base Color"].is_linked:
            continue
        link = bsdf_.inputs["Base Color"].links[0]
        hs = nt_.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = saturation
        hs.inputs["Value"].default_value = value
        hs.inputs["Hue"].default_value = hue
        nt_.links.new(link.from_socket, hs.inputs["Color"])
        nt_.links.new(hs.outputs["Color"], bsdf_.inputs["Base Color"])


def place(data, at, yaw, scale, name="prop"):
    ob = bpy.data.objects.new(name, data)
    ob.location = Vector(at)
    ob.rotation_euler = (0, 0, yaw)
    ob.scale = (scale, scale, scale)
    sc.collection.objects.link(ob)
    return ob


roads_world = [ground(*smooth(r, 3.0).T) for r in L["roads"]]


# The original's lots of every town that draws this view (towns.json): nothing is put on them, as
# a factory may stand there. Each keeps half its width (FUN_0007f920's size at its depth) clear.
def lot_percent(y):
    """FUN_0007f920 (Plots.lot_percent): a lot's size in percent by its picture y."""
    return 100 if y >= 350 else (1 if y <= 100 else min(100, max(1, int(int((y - 100) * 100 / 250) * 91 / 100 + 10))))


def lot_rule(y):
    """Plots.view_lot_rule: a factory's size against true perspective, half way to the original's."""
    depth = lambda at_y: float((ground(320, at_y) - np.array([0.0, 0.0, CAM_H])) @ FWD)
    return ((lot_percent(int(y)) / lot_percent(250)) / (depth(250) / depth(y))) ** 0.5


LOTS = []
FACTORIES = []
_scenes = json.load(open("src/data/towns.json"))["scenes"]
for _town in L.get("lot_towns", []):
    for _e in _scenes[_town]:
        _x, _y = float(_e[1]), float(_e[2])
        _percent = 100 if _y >= 350 else (1 if _y <= 100 else min(100, max(1, int((_y - 100) * 100 / 250 * 91 / 100 + 10))))
        _half = 63 * _percent / 100 / 2
        _a, _b = ground(_x - _half, _y), ground(_x + _half, _y)
        LOTS.append((ground(_x, _y - 54 * _percent / 100 / 3), float(np.linalg.norm((_b - _a)[:2])) / 2))
        # The factory the game may stand there (Plots.view_factory): its base middle 0.8 behind the
        # lot's point, 2 units across times its size class's scale and about 1.7 of that high; kept
        # as its box's outline in the picture and the depth of its front.
        _s = (0.72, 0.83, 0.95)[min(3, max(1, int(_e[0]))) - 1] * lot_rule(_y)
        _base = ground(_x, _y) + np.array([0.0, 0.8, 0.0])
        _corners = np.array([_base + np.array([dx * _s, dy * _s, dz * _s]) for dx in (-1, 1) for dy in (-1, 1) for dz in (0.0, 1.7)])
        _px, _py = picture_of(_corners)
        FACTORIES.append((_px.min() - 2, _py.min() - 2, _px.max() + 2, _py.max() + 2, float((_base - np.array([0.0, 0.0, CAM_H])) @ FWD) - _s))


def in_town(p):
    x_, y_ = picture_of(p)
    return any(inside(np.array([x_]), np.array([y_]), np.asarray(t[0]))[0] for t in L["towns"])


def clear_of_lots(p, margin=0.0, share=1.0):
    """Clear of every lot's middle by `share` of its half width (plus margin)."""
    q = np.asarray(p)[:2]
    return all(np.linalg.norm(q - c[:2]) > r * share + margin for c, r in LOTS)


def hides_lot(p, tall, reach):
    """Whether a thing `tall` high and `reach` from its middle to its side, standing at p, would stand
    in front of a lot's factory in the picture (the game hides a factory's pixels behind anything
    nearer, so trees and houses there would cover it)."""
    if tall <= 0:
        return False
    p = np.asarray(p, np.float64)
    corners = np.array([p + np.array([dx * reach, dy * reach, dz]) for dx in (-1, 1) for dy in (-1, 1) for dz in (0.0, tall)])
    px, py = picture_of(corners)
    near = float((p - np.array([0.0, 0.0, CAM_H])) @ FWD) - reach
    for x0, y0, x1, y1, front in FACTORIES:
        if near < front and px.max() > x0 and px.min() < x1 and py.max() > y0 and py.min() < y1:
            return True
    return False


def clear_of_ways(p, margin):
    q = np.asarray(p)[None, :2]
    if np.min(np.linalg.norm(river_world[:, :2] - q, axis=1)) < RIVER["width"] / 2 + 0.3 + margin:
        return False
    for rw in roads_world:
        if np.min(np.linalg.norm(rw[:, :2] - q, axis=1)) < 0.21 + margin:
            return False
    return True


def scatter(poly, count, min_gap, margin, tries=4000, avoid_pond=True, lots=True, tall=0.0, reach=0.3):
    """Picture-uniform points in a polygon, clear of the roads and water, at least min_gap apart; with
    `tall`, none where a thing that high (and `reach` round) would cover a lot's factory."""
    poly = np.asarray(poly, np.float64)
    lo, hi = poly.min(0), poly.max(0)
    got = []
    for _ in range(tries):
        if len(got) >= count:
            break
        x, y = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
        if not inside(np.array([x]), np.array([y]), poly)[0]:
            continue
        if avoid_pond and "pond" in L and inside(np.array([x]), np.array([y]), np.asarray(L["pond"]))[0]:
            continue
        w = ground(x, y)
        if not clear_of_ways(w, margin):
            continue
        if lots and not clear_of_lots(w, 0.1):
            continue
        if min_gap > 0 and any(np.linalg.norm(w[:2] - g[:2]) < min_gap for g in got):
            continue
        w[2] = float(height(w[0], w[1]))
        if lots and hides_lot(w, tall, reach):
            continue
        got.append(w)
    return got


def maybe_model(name, size, saturation=1.0, value=1.0, hue=0.5):
    """A Tripo prop when its file is there (MODELS/NAME.glb), else None."""
    import os
    path = f"{MODELS}/{name}.glb"
    if not os.path.exists(path):
        return None
    data, axis, ext = load_model(path, size)
    tone(data, saturation, value, hue)
    return data


def building_data(mesh, name="building"):
    """A town_buildings.Mesh as mesh data to place (its sRGB face colours made linear)."""
    ob = mesh_object(name, mesh.v, mesh.f, np.array([linear(c) for c in mesh.c]), "building" if name in ("house", "church") else "rough")
    sc.collection.objects.unlink(ob)
    return ob.data


_brng = random.Random(1541)
houses = [(building_data(town_buildings.house(_brng), "house"), 1.0) for _ in range(20)]
# Sets 3 and 5 have round huts in their villages far off (a town whose fourth is "huts").
huts = [(building_data(town_buildings.round_hut(_brng), "house"), 1.0) for _ in range(8)]
# A big town's buildings beyond the village houses: tall town houses with stepped gables, three-storey
# houses, halls and towers (town_buildings.city_set), each with its weight.
city_buildings = [(building_data(b, "house"), wt) for b, wt in town_buildings.city_set(_brng)]
church_model = building_data(town_buildings.church(_brng), "church")
cow, cow_axis, _ = load_model(f"{MODELS}/cow.glb", 0.65)
horse, _, _ = load_model(f"{MODELS}/horse.glb", 0.8)

def pick(pool):
    return rng.choices([h[0] for h in pool], [h[1] for h in pool])[0]


# A town of forty houses or more in its layout is a market town: a few of a city's buildings among its houses.
for poly, count, size, *of in L["towns"]:
    # As many and as small as the original's stand.
    count, size = round(count * 1.7), size * 0.86
    for w in scatter(poly, count, size * 0.95, size * 0.55, tall=size * 1.7, reach=size * 0.55):
        if picture_of(w)[1] < sea_at(picture_of(w)[0]) + 8:
            continue
        yaw = math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-14, 14))
        data = pick(huts) if "huts" in of else pick(city_buildings) if count >= 68 and rng.random() < 0.12 else pick(houses)
        ob = place(data, w, yaw, size * rng.uniform(0.85, 1.15), "house")
        ob.scale[2] *= rng.uniform(0.92, 1.1)

for a, b in L["bridges"]:
    A, B = ground(*a), ground(*b)
    d = B - A
    length = float(np.linalg.norm(d[:2]))
    mid = (A + B) / 2
    mid[2] = float(max(height(A[0], A[1]), height(B[0], B[1]))) + 0.02
    place(building_data(town_buildings.bridge(length * 1.04), "bridge"), mid, math.atan2(d[1], d[0]), 1.0, "bridge")

for kind_, model, herd in (("cows", cow, L.get("cows")), ("horses", horse, L.get("horses"))):
    if not herd:
        continue
    poly, count = herd
    for w in scatter(poly, count, 0.9, 0.1):
        place(model, w, rng.uniform(0, math.tau), rng.uniform(0.9, 1.1), kind_)


def tree_model(name, tall, *toned):
    """A Tripo tree standing `tall` high, its colours brought to the view's (town_surfaces.tone_tree)."""
    data, _axis, ext = load_model(f"{MODELS}/{name}.glb", 1.0)
    data.transform(Matrix.Scale(tall / float(ext[2]), 4))
    town_surfaces.tone_tree(data, *toned)
    return data


def blades(plant, foot, way, length, width, droop, colour, leaflets=0):
    """One leaf from foot, pointing way (its bearing and rise) and bending down by droop: a blade, or
    with leaflets a palm's frond."""
    verts, faces, colours = plant
    bearing, rise = way
    out = np.array([math.cos(bearing), math.sin(bearing), 0.0])
    side = np.array([-out[1], out[0], 0.0])
    steps = 6
    spine, at, a = [np.array(foot, np.float64)], np.array(foot, np.float64), rise
    for _ in range(steps):
        at = at + (out * math.cos(a) + np.array([0.0, 0.0, math.sin(a)])) * length / steps
        a -= droop / steps
        spine.append(at)

    def quad(points, shade):
        faces.append(tuple(range(len(verts), len(verts) + len(points))))
        verts.extend(tuple(p) for p in points)
        colours.append(linear(colour) * shade)

    if leaflets:
        for k in range(1, leaflets):
            t = k / leaflets * steps
            i = min(int(t), steps - 1)
            p = spine[i] + (spine[i + 1] - spine[i]) * (t - i)
            q = spine[i] + (spine[i + 1] - spine[i]) * min(1.0, t - i + 0.45)
            reach = width * math.sin(math.pi * (0.12 + 0.8 * k / leaflets))
            for hand in (-1, 1):
                tip = q + side * hand * reach + np.array([0.0, 0.0, -reach * 0.45]) + out * reach * 0.35
                quad([p, q, tip], rng.uniform(0.75, 1.2))
    else:
        for i in range(steps):
            w0, w1 = (width * math.sin(math.pi * (0.1 + 0.88 * j / steps)) for j in (i, i + 1))
            for hand in (-1, 1):
                fold = np.array([0.0, 0.0, 0.35])
                quad([spine[i], spine[i + 1], spine[i + 1] + (side * hand + fold) * w1, spine[i] + (side * hand + fold) * w0], rng.uniform(0.8, 1.15))


def stem(plant, height_, thick, lean, colour):
    """A plant's stem, bending as it rises; gives its top."""
    verts, faces, colours = plant
    at = lambda t: np.array([lean * t * t, 0.0, height_ * t])
    n, rings = 6, 5
    base = len(verts)
    for r in range(rings + 1):
        t = r / rings
        verts.extend(tuple(at(t) + np.array([math.cos(math.tau * k / n), math.sin(math.tau * k / n), 0.0]) * thick * (1.25 - 0.5 * t)) for k in range(n))
    for r in range(rings):
        for k in range(n):
            faces.append(tuple(base + v for v in (r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k)))
            colours.append(linear(colour) * (0.8 if r % 2 else 1.05))
    return at(1.0)


def plant_data(name, plant):
    ob = mesh_object(name, *plant[:2], np.clip(plant[2], 0, 1), "leaves")
    sc.collection.objects.unlink(ob)
    return ob.data


def palm_model():
    """A palm one unit high, as the original's coast has: a bent stem and a wide crown of hanging fronds."""
    plant = ([], [], [])
    top = stem(plant, 0.8, 0.02, rng.uniform(-0.12, 0.12), (122, 104, 72))
    for k in range(12):
        green = rng.choice([(92, 138, 44), (110, 152, 50), (74, 118, 40)])
        blades(plant, top, (math.tau * k / 12 + rng.uniform(-0.2, 0.2), rng.uniform(0.3, 1.0)), rng.uniform(0.42, 0.52), 0.13, rng.uniform(1.5, 2.2), green, leaflets=12)
    return plant_data("palm", plant)


def cane_model(green):
    """The tall leafy plant of the original's plantations, one unit high: blades all the way up."""
    plant = ([], [], [])
    top = stem(plant, 0.72, 0.022, rng.uniform(-0.04, 0.04), (112, 108, 58))
    for k in range(17):
        t = 0.3 + 0.7 * k / 16
        shade = 0.55 + 0.5 * t
        blades(plant, top * t, (k * 2.4 + rng.uniform(-0.3, 0.3), rng.uniform(0.7, 1.15)), rng.uniform(0.34, 0.44), 0.035, rng.uniform(1.4, 2.1), tuple(c * shade for c in green))
    return plant_data("cane", plant)


TREES = LOOK.get("trees", "woods")
if TREES == "palms":
    palms = [palm_model() for _ in range(4)]
    canes = [[cane_model(green) for _ in range(3)] for green in ((86, 146, 40), (112, 152, 46), (66, 128, 40))]
else:
    trees = {"conifer": tree_model("spruce", 1.75, 0.42, 0.6, 1.0, 0.5, (0.62, 0.82, 0.42)),
             "round": tree_model("broadleaf", 1.3, 0.5, 0.95, 1.7, 0.8, (0.95, 1.1, 0.75))}
# A palm by a road or a river stands twice as high as the trees there do.
BY_THE_WAY = 2.0 if TREES == "palms" else 1.0
bush_model = maybe_model("bush", 0.45, 0.8, 0.42)


def tree(kind_):
    """A tree of the look's own: on set 2's coast every tree is a palm."""
    return rng.choice(palms) if TREES == "palms" else trees[kind_]


def plantation(poly, tall, apart, step, rows=6, gap=3.5):
    """Blocks of plants in straight rows over a picture polygon, `tall` high, each block of one kind,
    bare ground round it, as the original's coast has. The rows run away from the eye, a little to
    one side or the other, so that the ground shows between them."""
    pts = np.asarray(poly, np.float64)
    w = ground(pts[:, 0].clip(-700, 1340), pts[:, 1])
    lo, hi = w[:, :2].min(0), w[:, :2].max(0)
    hi[1] = min(hi[1], 200.0)
    wide = rows * apart
    by = lo[1] - 1.0
    while by < hi[1]:
        # A block looks as deep far off as near, so it is deeper there.
        deep = wide * (0.9 + by * 0.012)
        for bx in np.arange(lo[0] - wide, hi[0] + wide, wide + gap):
            bx += rng.uniform(-0.3, 0.3) * gap
            lean = (bx + wide / 2) / (by + deep / 2) + rng.uniform(-0.14, 0.14)
            kind_, high = rng.choice(canes), tall * rng.uniform(0.8, 1.1)
            if rng.random() < 0.08:
                continue
            for r in range(rows):
                for t in np.arange(0.0, deep, step * (1 + by * 0.004)):
                    p = np.array([bx + r * apart * (1 + t / max(by, 20.0) * 0.6) + lean * t + rng.uniform(-0.08, 0.08), by + t + rng.uniform(-0.08, 0.08), 0.0])
                    x_, y_ = picture_of(p)
                    if not inside(np.array([x_]), np.array([y_]), pts)[0] or y_ < sea_at(x_) + 6 or in_town(p) or not clear_of_ways(p, 0.3) or not clear_of_lots(p, 0.3):
                        continue
                    if hides_lot(p, high * 1.1, 0.3 * high):
                        continue
                    p[2] = float(height(p[0], p[1]))
                    place(rng.choice(kind_), p, rng.uniform(0, math.tau), high * rng.uniform(0.9, 1.1), "tree")
        by += deep + gap * (1 + by * 0.012)


def palm_rows(poly, apart=2.1):
    """Tall palms standing in loose rows over a picture polygon."""
    pts = np.asarray(poly, np.float64)
    w = ground(pts[:, 0].clip(-700, 1340), pts[:, 1])
    lo, hi = w[:, :2].min(0), w[:, :2].max(0)
    turn = rng.uniform(-0.3, 0.3)
    mid, reach = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2 + 1
    for u in np.arange(-reach, reach, apart):
        for v in np.arange(-reach, reach, apart * 0.7):
            p = np.array([mid[0] + u * math.cos(turn) - v * math.sin(turn) + rng.uniform(-0.3, 0.3), mid[1] + u * math.sin(turn) + v * math.cos(turn) + rng.uniform(-0.3, 0.3), 0.0])
            x_, y_ = picture_of(p)
            if not inside(np.array([x_]), np.array([y_]), pts)[0] or y_ < sea_at(x_) + 5 or in_town(p) or not clear_of_ways(p, 0.2) or not clear_of_lots(p, 0.1):
                continue
            if "pond" in L and any(inside(np.array([x_]), np.array([y_ + off]), np.asarray(L["pond"]))[0] for off in (-5, 0, 5)):
                continue
            tall = 2.3 * rng.uniform(0.8, 1.15)
            if rng.random() < 0.12 or hides_lot(p, tall, 0.4 * tall):
                continue
            p[2] = float(height(p[0], p[1]))
            place(rng.choice(palms), p, rng.uniform(0, math.tau), tall, "tree")


def tree_size(w, big=1.0):
    """A tree's mean size at w: larger with distance, so the far woods do not dwindle to dots."""
    return (1.5 if TREES == "palms" else 0.78) * big * (1 + max(0.0, float(w[1]) - 30) * 0.007)


def tree_cover(w, big=1.0):
    """How many trees a picture pixel of woods needs at w against one whose trees are 10 pixels
    across: a near tree covers more of the picture, so fewer are planted there (at most 3 times as
    many far off)."""
    depth = float((np.asarray(w) - np.array([0.0, 0.0, CAM_H])) @ FWD)
    across = 0.84 * tree_size(w, big) / max(depth, 1.0) * F
    return min(3.0, (10.0 / across) ** 2)


def zone_at(x_, y_):
    """The ground's zone at a picture point (the last of the layout's zones holding it), else tan."""
    name = "tan"
    for zname, zpoly in L["zones"]:
        if inside(np.array([x_]), np.array([y_]), zpoly)[0]:
            name = zname
    return name


def plant(poly, density, kind_, big=1.0, where=None):
    """Trees over a picture polygon, `density` of them per 100 picture pixels where a tree is 10
    pixels across (tree_cover), so a wood covers its ground alike near and far; `where`, if given,
    a test of the picture point a tree may stand on."""
    poly = np.asarray(poly, np.float64)
    area = 0.5 * abs(np.dot(poly[:, 0], np.roll(poly[:, 1], 1)) - np.dot(poly[:, 1], np.roll(poly[:, 0], 1)))
    near_y, far_y = float(poly[:, 1].max()), float(poly[:, 1].min())
    most = max(tree_cover(ground(320, y_), big) for y_ in (near_y, far_y, (near_y + far_y) / 2))
    count = int(area * density * most / 100.0)
    for w in scatter(poly, count, 0.0, 0.15, tries=count * 6):
        if rng.random() > tree_cover(w, big) / most:
            continue
        x_, y_ = picture_of(w)
        if any(inside(np.array([x_]), np.array([y_]), np.asarray(t[0]))[0] for t in L["towns"]):
            continue
        if where is not None and not where(x_, y_):
            continue
        size = tree_size(w, big) * rng.uniform(0.76, 1.24)
        if hides_lot(w, 1.8 * size, 0.45 * size):
            # Where a tree would cover a lot's factory, a clump of low bushes keeps the wood's
            # undergrowth.
            for _ in range(3 if bush_model is not None else 0):
                bush_size = rng.uniform(1.4, 2.0) * size
                q = w + np.array([rng.uniform(-0.5, 0.5) * size, rng.uniform(-0.5, 0.5) * size, 0.0])
                q[2] = float(height(q[0], q[1]))
                if clear_of_ways(q, 0.05) and clear_of_lots(q, 0.1) and not hides_lot(q, 0.35 * bush_size, 0.3 * bush_size):
                    place(bush_model, q, rng.uniform(0, math.tau), bush_size, "bush")
            continue
        # A forest of conifers has a round tree here and there; some conifers grow slim.
        k = kind_
        if kind_ == "conifer" and rng.random() < ROUND_SHARE:
            k = "round"
        ob = place(tree(k), w, rng.uniform(0, math.tau), size * (1.15 if k == "round" else 1.0), "tree")
        if k == "conifer" and TREES != "palms" and rng.random() < 0.4:
            ob.scale = (size * 0.75, size * 0.75, size * 1.3)


if CITY:
    # Set 1: the city fills the back up to the horizon, its houses larger with distance so they reach it.
    city_poly = [[x_, 100.0 if y_ < 130 else y_] for x_, y_ in forest_poly]
    # Half of them village houses, half a city's (town houses, halls and towers), a church in a few
    # hundred.
    for w in scatter(city_poly, int(CITY["houses"]), 0.0, 0.3, tries=12000, tall=2.4, reach=0.8):
        size = 1.4 * (1 + max(0.0, float(w[1]) - 40) * 0.022) * rng.uniform(0.85, 1.15)
        if rng.random() < float(CITY.get("church_share", 0.004)):
            data, size = church_model, size * 0.85
        else:
            data = pick(city_buildings) if rng.random() < float(CITY.get("city_share", 0.5)) else pick(houses)
        place(data, w, math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-10, 10)), size, "house")
elif SEA:
    # Set 2: plantations from the shore to the fields, where set 0 has its forest.
    plantation([[-700, 100], [1340, 100]] + [[x_, y_] for x_, y_ in forest_poly if y_ > 150], 3.0, 2.1, 0.7)
else:
    plant(L["forest"][0], L["forest"][1] * FOREST_THICK, "conifer")
for poly, density, kind_ in L["groves"]:
    if kind_ == "palms":
        palm_rows(poly, density)
        continue
    if kind_ == "cane":
        plantation(poly, 1.6, 1.3, 0.5, gap=0.9)
        continue
    if SEA and kind_ == "conifer":
        # Set 2's groves are plantations and rows of palms, as its original's.
        if L["roads"]:
            plantation(poly, 1.6, 1.3, 0.5, gap=2.0)
        else:
            palm_rows(poly)
        continue
    plant(poly, density * (GROVE_THICK if kind_ == "conifer" else ROUND_GROVE_THICK), kind_)
if SCRUB > 0:
    # Set 6's open ground: bushes and small round trees all over it, as its original's.
    # Not on the fields: only where the ground is grass (its zone tan, olive, meadow, far or field, all
    # grass in set 6's colours).
    open_poly = [[-700, 480], [1340, 480]] + [[x_, y_ + 6] for x_, y_ in forest_poly if y_ > 150]
    plant(open_poly, SCRUB, "round", big=1.35, where=lambda x_, y_: zone_at(x_, y_) in ("tan", "olive", "meadow", "far", "field"))
# A few round trees along the river's banks, as the user's picture has.
# river_trees: every how many of the river line's points (2 picture pixels apart) a tree may stand.
for i in range(10, len(river_line) - 10, int(L.get("river_trees", 11))):
    if rng.random() < 0.5:
        x, y = river_line[i]
        side = rng.choice([-1, 1])
        w = ground(x + side * rng.uniform(8, 14), y + rng.uniform(-3, 3))
        w[2] = float(height(w[0], w[1]))
        if clear_of_ways(w, 0.1) and clear_of_lots(w, 0.1) and not hides_lot(w, 1.4, 0.45):
            k = rng.choice(["round", "conifer"])
            place(tree(k), w, rng.uniform(0, math.tau), BY_THE_WAY * rng.uniform(0.8, 1.1), "tree")
# Rows of trees along some roads, as the user's picture has.
for r_index in L.get("tree_roads", []):
    line = smooth(L["roads"][r_index], 2.0)
    for i in range(6, len(line) - 6, 9):
        if rng.random() < 0.3:
            continue
        x, y = line[i]
        tangent = line[min(i + 1, len(line) - 1)] - line[i - 1]
        normal = np.array([-tangent[1], tangent[0]]) / (np.linalg.norm(tangent) + 1e-9)
        px = line[i] + normal * rng.choice([-1, 1]) * (4 + (y - 180) * 0.03)
        if any(inside(np.array([px[0]]), np.array([px[1]]), np.asarray(t[0]))[0] for t in L["towns"]):
            continue
        w = ground(px[0], px[1])
        w[2] = float(height(w[0], w[1]))
        if clear_of_ways(w, 0.05) and clear_of_lots(w, 0.1) and not hides_lot(w, 1.3, 0.45):
            k = "round" if rng.random() < 0.6 else "conifer"
            place(tree(k), w, rng.uniform(0, math.tau), BY_THE_WAY * rng.uniform(0.75, 1.0), "tree")

# Sets 3 and 5: trees over the hills and a village on their slope (`hill_village`: its picture's
# left, right, top and bottom), as their originals have.
if LOOK.get("hills_wooded"):
    for _ in range(5200):
        d = rng.uniform(165, 330)
        x = rng.uniform(-1.9, 1.9) * d
        if noise.fractal(Vector((x * 0.02, d * 0.03, 8.0)), 1.0, 2.0, 3) < 0.05:
            continue
        place(tree("conifer" if rng.random() < 0.35 else "round"), (x, d, hill_height(x, d) - 0.2), rng.uniform(0, math.tau), rng.uniform(2.2, 3.6), "mountains_tree")
if "hill_village" in LOOK:
    x0, x1, y0, y1 = LOOK["hill_village"]
    for _ in range(4000):
        d = rng.uniform(165, 330)
        x = (rng.uniform(x0, x1) - 320) / F * d
        w = np.array([x, d, hill_height(x, d) - 0.3])
        if y0 < picture_of(w)[1] < y1 and rng.random() < 0.02:
            place(pick(houses), w, rng.uniform(0, math.tau), rng.uniform(3.4, 4.6), "mountains_house")

# Chickens: small white birds.
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.07, matrix=Matrix.Translation((0, 0, 0.07)))
me = bpy.data.meshes.new("chicken")
bm.to_mesh(me)
bm.free()
chicken = mesh_object("chicken", [v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons], jitter("chicken", len(me.polygons), 0.03))
bpy.data.meshes.remove(me)
sc.collection.objects.unlink(chicken)
for w in (scatter(L["chickens"][0], L["chickens"][1], 0.15, 0.1) if "chickens" in L else []):
    place(chicken.data, w, 0, 1.0, "chicken")

# A fence round the horses' paddock.
fv, ff, fc = [], [], []
# horse_fence false: the horses graze free, as on ground 5.
pad = ground(*np.asarray(L["horses"][0], np.float64).T) if "horses" in L and L.get("horse_fence", True) else np.zeros((0, 3))
for i in range(len(pad)):
    a, b = pad[i], pad[(i + 1) % len(pad)]
    n = max(2, int(np.linalg.norm((b - a)[:2]) / 0.6))
    for k in range(n + 1):
        p = a + (b - a) * k / n
        z0 = float(height(p[0], p[1]))
        base = len(fv)
        s = 0.03
        fv += [(p[0] - s, p[1] - s, z0), (p[0] + s, p[1] - s, z0), (p[0] + s, p[1] + s, z0), (p[0] - s, p[1] + s, z0),
               (p[0] - s, p[1] - s, z0 + 0.42), (p[0] + s, p[1] - s, z0 + 0.42), (p[0] + s, p[1] + s, z0 + 0.42), (p[0] - s, p[1] + s, z0 + 0.42)]
        for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
            ff.append(tuple(base + i_ for i_ in f))
            fc.append(linear(COLOURS["fence"]))
    for rail_z in (0.18, 0.36):
        za, zb = float(height(a[0], a[1])) + rail_z, float(height(b[0], b[1])) + rail_z
        base = len(fv)
        fv += [(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + 0.04), (a[0], a[1], za + 0.04)]
        ff.append((base, base + 1, base + 2, base + 3))
        fc.append(linear(COLOURS["fence"]))
if fv:
    mesh_object("fence", fv, ff, fc)


# --- Details: fences along the roads, furrows, reeds, rocks, people and the props ------------------
def along(line_world, step):
    """Points every `step` along a world polyline, with their direction."""
    out = []
    acc = 0.0
    for i in range(1, len(line_world)):
        a, b = line_world[i - 1], line_world[i]
        seg = np.linalg.norm((b - a)[:2])
        while acc <= seg and seg > 0:
            t = acc / seg
            d = (b - a)[:2] / seg
            out.append((a + (b - a) * t, d))
            acc += step
        acc -= seg
    return out


def near_bridge(p, reach=1.2):
    for a, b in L["bridges"]:
        A, B = ground(*a), ground(*b)
        if np.linalg.norm(((A + B) / 2 - p)[:2]) < np.linalg.norm((B - A)[:2]) / 2 + reach:
            return True
    return False


# Fences on one side of some roads, as the original's roads have, with a gap here and there.
fv, ff, fc = [], [], []
fence_col = linear(COLOURS["fence"])


def post(p, h=0.36):
    z0 = float(height(p[0], p[1])) + 0.02
    base = len(fv)
    s_ = 0.03
    fv.extend([(p[0] - s_, p[1] - s_, z0), (p[0] + s_, p[1] - s_, z0), (p[0] + s_, p[1] + s_, z0), (p[0] - s_, p[1] + s_, z0),
               (p[0] - s_, p[1] - s_, z0 + h), (p[0] + s_, p[1] - s_, z0 + h), (p[0] + s_, p[1] + s_, z0 + h), (p[0] - s_, p[1] + s_, z0 + h)])
    for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
        ff.append(tuple(base + k for k in f))
        fc.append(fence_col * (1 + rng.uniform(-0.1, 0.1)))


def rail(a, b, zoff):
    za, zb = float(height(a[0], a[1])) + zoff, float(height(b[0], b[1])) + zoff
    base = len(fv)
    fv.extend([(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + 0.035), (a[0], a[1], za + 0.035)])
    ff.append((base, base + 1, base + 2, base + 3))
    fc.append(fence_col)


for r_index, side in L.get("fence_roads", []):
    line = ground(*smooth(L["roads"][r_index], 2.0).T)
    last = None
    for p, d in along(line, 0.75):
        normal = np.array([-d[1], d[0], 0.0])
        q = p + normal * side * 0.38
        if near_bridge(q) or in_town(q) or rng.random() < 0.06:
            last = None
            continue
        post(q)
        if last is not None:
            rail(last, q, 0.14)
            rail(last, q, 0.29)
        last = q
# Fences along given picture lines (round a paddock, a field's edge).
for line_pic in L.get("fences", []):
    last = None
    for p, d in along(ground(*smooth(line_pic, 2.0).T), 0.75):
        if near_bridge(p, 0.2):
            last = None
            continue
        post(p)
        if last is not None:
            rail(last, p, 0.14)
            rail(last, p, 0.29)
        last = p
if fv:
    mesh_object("road_fences", fv, ff, fc)

# Rows of trees along given picture lines (a field's edge): [[points], kind, spacing in world units].
for line_pic, kind_line, step in L.get("tree_lines", []):
    for p, d in along(ground(*smooth(line_pic, 2.0).T), step):
        q = p + np.array([rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.0])
        if clear_of_ways(q, 0.05) and clear_of_lots(q) and not in_town(q) and not hides_lot(q, 1.9 * BY_THE_WAY, 0.45):
            q[2] = float(height(q[0], q[1]))
            place(tree(kind_line), q, rng.uniform(0, math.tau), BY_THE_WAY * rng.uniform(0.85, 1.15), "tree")
# Reeds by the water: thin dark-green blades in clumps along the river and round the pond.
reed_v, reed_f, reed_c = [], [], []


def reed_clump(p):
    for _ in range(rng.randint(3, 6)):
        x0, y0 = p[0] + rng.uniform(-0.12, 0.12), p[1] + rng.uniform(-0.12, 0.12)
        z0 = float(height(x0, y0)) + 0.02
        h = rng.uniform(0.18, 0.32)
        base = len(reed_v)
        reed_v.extend([(x0 - 0.015, y0, z0), (x0 + 0.015, y0, z0), (x0 + rng.uniform(-0.04, 0.04), y0 + rng.uniform(-0.04, 0.04), z0 + h)])
        reed_f.append((base, base + 1, base + 2))
        reed_c.append(linear((58, 84, 42)) * (1 + rng.uniform(-0.15, 0.15)))


for p, d in (along(river_world, 0.9) if RIVER["line"] else []):
    if rng.random() < 0.45:
        normal = np.array([-d[1], d[0], 0.0])
        q = p + normal * rng.choice([-1, 1]) * (RIVER["width"] / 2 + 0.12)
        if not near_bridge(q, 0.3) and clear_of_lots(q):
            reed_clump(q)
pond_line = np.vstack([pond_world, pond_world[:1]]) if len(pond_world) else np.zeros((0, 3))
for p, d in (along(pond_line, 0.8) if len(pond_line) else []):
    if rng.random() < 0.5:
        reed_clump(p)
if reed_v:
    mesh_object("reeds", reed_v, reed_f, reed_c)

# Rocks: a few grey stones in the meadow and by the river.
rock_v, rock_f, rock_c = [], [], []
for poly, count in L.get("rocks", []):
    for w in scatter(poly, count, 0.4, 0.1):
        bm = bmesh.new()
        r = rng.uniform(0.08, 0.2)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation((w[0], w[1], w[2] + r * 0.3)))
        for v in bm.verts:
            v.co.x += rng.uniform(-r, r) * 0.25
            v.co.y += rng.uniform(-r, r) * 0.25
            v.co.z = max(w[2], v.co.z * 1.0 - rng.uniform(0, r * 0.3))
        base = len(rock_v)
        rock_v.extend([v.co[:] for v in bm.verts])
        for f in bm.faces:
            rock_f.append(tuple(base + v.index for v in f.verts))
            rock_c.append(linear(COLOURS["rock"]) * (1 + rng.uniform(-0.12, 0.08)))
        bm.free()
if rock_v:
    mesh_object("rocks", rock_v, rock_f, rock_c)

# People on the roads: a body in a coloured coat and a head.
CLOTHES = [(120, 60, 40), (60, 80, 120), (150, 130, 90), (90, 110, 60), (130, 40, 40), (70, 60, 50)]
pv, pf, pc = [], [], []
road_points = [pt for r_ in roads_world for pt in r_[5:-5:6]]
for _ in range(L.get("people", 0) if road_points else 0):
    p = road_points[rng.randrange(len(road_points))].copy()
    if near_bridge(p, 0.2) or in_town(p) or not clear_of_lots(p, share=0.5):
        continue
    p[:2] += np.array([rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)])
    z0 = float(height(p[0], p[1])) + 0.03
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.07, radius2=0.045, depth=0.26, matrix=Matrix.Translation((p[0], p[1], z0 + 0.13)))
    n_body = len(bm.faces)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.045, matrix=Matrix.Translation((p[0], p[1], z0 + 0.3)))
    coat = linear(CLOTHES[rng.randrange(len(CLOTHES))])
    base = len(pv)
    pv.extend([v.co[:] for v in bm.verts])
    for k, f in enumerate(bm.faces):
        pf.append(tuple(base + v.index for v in f.verts))
        pc.append(coat if k < n_body else linear((222, 180, 150)))
    bm.free()
if pv:
    mesh_object("people", pv, pf, pc)

# The Tripo props.
for x_, y_ in L.get("churches", []):
    if y_ < sea_at(x_) + 8:
        continue
    w = ground(x_, y_)
    w[2] = float(height(w[0], w[1]))
    if hides_lot(w, 2.4, 0.5):
        continue
    place(church_model, w, math.radians(rng.choice([0, 90, 180, 270]) + rng.uniform(-8, 8)), 0.95, "church")
haystack = maybe_model("haystack", 0.75, 0.9, 0.5)
if haystack is not None:
    for poly, count in L.get("haystacks", []):
        for w in scatter(poly, count, 0.8, 0.2, tall=0.7, reach=0.35):
            place(haystack, w, rng.uniform(0, math.tau), rng.uniform(0.8, 1.15), "haystack")
sheep = maybe_model("sheep", 0.42)
if sheep is not None:
    for poly, count in L.get("sheep", []):
        for w in scatter(poly, count, 0.45, 0.1):
            place(sheep, w, rng.uniform(0, math.tau), rng.uniform(0.85, 1.1), "sheep")
bush = bush_model
if bush is not None:
    for poly, count in L.get("bushes", []):
        for w in scatter(poly, count, 0.3, 0.12, tall=0.5, reach=0.3):
            place(bush, w, rng.uniform(0, math.tau), rng.uniform(0.7, 1.3), "bush")
    # And along the river's banks.
    for p, d in (along(river_world, float(L.get("river_bushes", 2.3))) if RIVER["line"] else []):
        if rng.random() < 0.5:
            normal = np.array([-d[1], d[0], 0.0])
            q = p + normal * rng.choice([-1, 1]) * (RIVER["width"] / 2 + 0.45)
            q[2] = float(height(q[0], q[1]))
            if clear_of_ways(q, 0.0) and clear_of_lots(q) and not near_bridge(q, 0.3) and not hides_lot(q, 0.5, 0.3):
                place(bush, q, rng.uniform(0, math.tau), rng.uniform(0.6, 1.0), "bush")
cart = maybe_model("cart", 0.7, 0.75, 0.85)
if cart is not None:
    for _ in range(L.get("carts", 0) if roads_world else 0):
        for _try in range(30):
            r_ = roads_world[rng.randrange(len(roads_world))]
            i = rng.randrange(4, len(r_) - 4)
            p = r_[i].copy()
            if near_bridge(p, 0.4) or in_town(p) or not clear_of_lots(p, share=0.5):
                continue
            d = r_[i + 1] - r_[i - 1]
            p[2] = float(height(p[0], p[1])) + 0.03
            place(cart, p, math.atan2(d[1], d[0]), 1.0, "cart")
            break
boat = maybe_model("boat", 0.6, 0.85, 0.85)
if boat is not None and "boat" in L:
    w = ground(*L["boat"])
    w[2] = float(np.max(height(pond_world[:, 0], pond_world[:, 1]))) + 0.05
    place(boat, w, rng.uniform(0, math.tau), 1.0, "boat")

# --- Light and camera (the sky in the picture is finish_view.py's) --------------------------------------------------------------------------
world_ = bpy.data.worlds.new("sky")
world_.use_nodes = True
nt = world_.node_tree
bg = nt.nodes["Background"]
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (*linear((212, 226, 236)), 1)
ramp.color_ramp.elements[1].position = 0.22
ramp.color_ramp.elements[1].color = (*linear((74, 122, 196)), 1)
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = float(opts.get("sky", 0.7))
sc.world = world_

sun_bearing = math.radians(float(opts.get("sun", 76)))
sun_height = math.radians(float(opts.get("sunel", 34)))
toward = Vector((math.sin(sun_bearing) * math.cos(sun_height), math.cos(sun_bearing) * math.cos(sun_height), math.sin(sun_height)))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = float(opts.get("energy", 4.4))
sun.angle = math.radians(1.5)
sun.color = (1.0, 0.89, 0.72)
sun_ob = bpy.data.objects.new("sun", sun)
sc.collection.objects.link(sun_ob)
sun_ob.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

cam_data = bpy.data.cameras.new("cam")
cam_data.sensor_fit = "VERTICAL"
cam_data.angle = VFOV
cam_data.clip_end = 3000
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
cam.location = (0, 0, CAM_H)
cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0)
sc.camera = cam

sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
town_surfaces.render_on_gpu(sc)
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = WIDTH
sc.render.resolution_y = HEIGHT
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT, len(sc.objects), "objects")

# --- The objects' depth, for the game to hide a factory's pixels behind what stands nearer ----------
# OUT with _depth before .png: 16-bit grey, the distance along the camera's line to the nearest object
# (trees, houses, fences, animals, props) over DEPTH_MAX; the ground, water, mountains and sky are far
# (white). Rendered without antialiasing so each pixel is one object's depth.
DEPTH_MAX = 400.0
# Everything's distance first, over FAR_MAX: how much air lies between, for finish_view.py.
FAR_MAX = 2000.0
FLAT_GROUND = ("ground", "river", "pond", "mountains", "beyond")
depth = bpy.data.materials.new("depth")
depth.use_nodes = True
nt = depth.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
cam_node = nt.nodes.new("ShaderNodeCameraData")
scale = nt.nodes.new("ShaderNodeMath")
scale.operation = "DIVIDE"
scale.inputs[1].default_value = FAR_MAX
emit = nt.nodes.new("ShaderNodeEmission")
outn = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(cam_node.outputs["View Z Depth"], scale.inputs[0])
nt.links.new(scale.outputs[0], emit.inputs["Color"])
nt.links.new(emit.outputs["Emission"], outn.inputs["Surface"])
bpy.context.view_layer.material_override = depth
world_.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
for link in list(world_.node_tree.links):
    if link.to_socket == world_.node_tree.nodes["Background"].inputs["Color"]:
        world_.node_tree.links.remove(link)
world_.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
sun_ob.hide_render = True
sc.render.film_transparent = False
sc.cycles.samples = 4
sc.cycles.use_denoising = False
# Raw: the depth is written as it is, not through the display's sRGB curve.
try:
    sc.view_settings.view_transform = "Raw"
except TypeError:
    sc.display_settings.display_device = "None"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.view_settings.gamma = 1.0
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "BW"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = OUT[:-4] + "_far.png"
bpy.ops.render.render(write_still=True)
for ob in sc.objects:
    if ob.type == "MESH" and (ob.name.startswith(FLAT_GROUND) or (ob.name.startswith("road") and not ob.name.startswith("road_fences"))):
        ob.hide_render = True
scale.inputs[1].default_value = DEPTH_MAX
sc.cycles.samples = 1
sc.cycles.filter_width = 0.01
sc.render.filepath = OUT[:-4] + "_depth.png"
bpy.ops.render.render(write_still=True)
print("DEPTH", sc.render.filepath, sc.view_settings.view_transform)
