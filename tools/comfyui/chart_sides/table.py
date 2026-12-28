"""Mock-up 1: the chart lying on a captain's chart table, seen from straight above.

One picture for every chart and every window: rendered once at 32:9 (3840 x 1080) with the chart's
4:3 middle at the centre; a narrower window shows the middle crop of it (compose_table.py). The chart
is a board 1.0 m by 0.75 m (1440 px a metre), 12 mm thick, its parchment showing a few millimetres
beyond the map's picture; the camera hangs 2.8 m above it, so the board's top fills exactly the
middle 1440 x 1080 and tall props lean a little outward, as in a photograph. The props are placed so
the 16:9 strip (0.167 m each side) already holds a compass, dividers, coins, a spyglass and an
inkwell; 21:9 (0.375 m) adds the candle, hourglass, purse, astrolabe and logbook; 32:9 (0.833 m) the
lantern, globe, rolled charts and a strongbox. The light: a warm lamp from the upper left (the
chart's own sun is from the upper left), the candle and the lantern.

    Blender -b -P table.py -- OUT.png [width=3840] [height=1080] [samples=64] [mode=board|scroll|rolls]
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from kit import B, linear  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
WIDTH = int(opts.get("width", 3840))
HEIGHT = int(opts.get("height", 1080))
SAMPLES = int(opts.get("samples", 64))

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
rng = random.Random(1540)

CHART_W, CHART_H = 1.0, 0.75
# mode=scroll (mock-up 4): the chart is a long scroll lying on the table, the far side of the world
# (the chart's picture wrapped east to west) showing WRAP beyond each edge, then the scroll's roll;
# every prop moves SHIFT outward to make room.
# mode=rolls (the user's pick, 2026-12-11): mock-up 4 without the far side, which looked wrong
# repeated: the rolls stand right at the chart's edges.
MODE = opts.get("mode", "board")
SCROLL = MODE in ("scroll", "rolls")
WRAP = 150 / 1440 if MODE == "scroll" else 0.0
ROLL = 0.026
SHIFT = WRAP + 2 * ROLL + 0.01 if SCROLL else 0.0
BOARD = 0.0008 if SCROLL else 0.012
TABLE = -BOARD
MARGIN = 0.008
CAM_H = 2.8
HALF_W = CHART_H / 2 * WIDTH / HEIGHT  # the frame's half width on the board's top

# --- The table: planks along its length, faceted, a dark floor in the gaps -------------------------
WOODS = [(68, 42, 25), (61, 37, 22), (75, 47, 29), (56, 35, 20), (65, 41, 25), (71, 44, 26)]
PLANK = 0.15
GAP = 0.003
CELL = 0.034


def plank(x0, x1, y0, y1, base, phase):
    nx = max(2, int(round((x1 - x0) / CELL)))
    ny = 4
    xs = np.linspace(x0, x1, nx + 1)
    ys = np.linspace(y0, y1, ny + 1)
    verts = []
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            jx = 0 if i in (0, nx) else rng.uniform(-0.3, 0.3) * CELL
            jy = 0 if j in (0, ny) else rng.uniform(-0.2, 0.2) * (y1 - y0) / ny
            v = (2 * (j / ny) - 1)
            z = TABLE - 0.0016 * v * v + rng.uniform(-0.0007, 0.0007)
            if j in (0, ny) or i in (0, nx):
                z -= 0.0018  # the plank's worn edge
            verts.append((x + jx, y + jy, z))
    faces, cols = [], []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            b, c, d = a + 1, a + nx + 2, a + nx + 1
            tri = [(a, b, c), (a, c, d)] if (i + j) % 2 == 0 else [(a, b, d), (b, c, d)]
            for t in tri:
                cx = sum(verts[k][0] for k in t) / 3
                cy = sum(verts[k][1] for k in t) / 3
                grain = 1 + 0.10 * math.sin(cx * 9 + phase + 2.2 * math.sin(cy * 40 + phase)) \
                    + 0.06 * math.sin(cx * 31 + cy * 90 + phase * 2)
                faces.append(t)
                cols.append(np.clip(linear(base) * grain * (1 + rng.uniform(-0.06, 0.06)), 0, 1))
    kit.mesh_object("plank", verts, faces, cols, kit.flat_material("wood", rough=0.55, spec=0.35))


y = -0.45
k = 0
while y < 0.45:
    base = WOODS[k % len(WOODS)]
    # Each plank in two or three lengths, the joints out in the sides.
    cuts = sorted(rng.choice([-1, 1]) * rng.uniform(0.55, 1.35) for _ in range(rng.choice([1, 2])))
    edges = [-1.6] + cuts + [1.6]
    for a, b in zip(edges[:-1], edges[1:]):
        plank(a + GAP / 2, b - GAP / 2, y + GAP / 2, y + PLANK - GAP / 2, base, rng.uniform(0, 6.3))
    y += PLANK
    k += 1
floor = kit.mesh_object("floor", [(-2, -1, TABLE - 0.02), (2, -1, TABLE - 0.02), (2, 1, TABLE - 0.02), (-2, 1, TABLE - 0.02)],
                        [(0, 1, 2, 3)], [linear((18, 11, 7))])

# --- The chart board: dark wood sides, parchment top, the map's picture in the middle -------------
img = bpy.data.images.load(os.path.join(kit.HERE, "src", "map.png"))
cm = bpy.data.materials.new("chart")
cm.use_nodes = True
tex = cm.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
tex.extension = "REPEAT"
bsdf = cm.node_tree.nodes["Principled BSDF"]
cm.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
parchment = kit.plain("parchment", (218, 196, 148), rough=0.85)
ink = kit.plain("ink", (70, 48, 30), rough=0.8)
if SCROLL:
    # The sheet runs on past the chart's edges with the world's far side; a little of the picture's
    # own colour glows through, so the far side reads as the same chart under the lamp.
    cm.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = float(opts.get("glow", 0.0))
    half = CHART_W / 2 + WRAP + ROLL
    xs_ = np.linspace(-half, half, 41)
    verts, faces = [], []
    for x_ in xs_:
        verts += [(x_, -0.375, 0.0), (x_, 0.375, 0.0)]
    for i in range(len(xs_) - 1):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me = bpy.data.meshes.new("chart")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            vx, vy, _ = verts[me.loops[li].vertex_index]
            uv.data[li].uv = (vx / CHART_W + 0.5, vy / CHART_H + 0.5)
    me.materials.append(cm)
    S.collection.objects.link(bpy.data.objects.new("chart", me))
    # The two rolls the rest of the scroll is wound on.
    roll_side = kit.plain("roll_side", (132, 112, 80), rough=0.85)
    tie = kit.plain("tie", (140, 32, 28), rough=0.6)
    for sx in (-1, 1):
        rx = sx * (CHART_W / 2 + WRAP + ROLL)
        B.cyl(ROLL, 0.9, at=(rx, 0, ROLL + 0.0002), material=roll_side, segs=14, rot=(90, 0, 0), name="scroll_roll")
        # The wound sheet's outer edge, and the ribbons it is tied with.
        B.box((0.0016, 0.9, 0.0016), at=(rx - sx * ROLL * 0.55, 0, ROLL * 1.84), material=ink, name="roll_edge")
        for ty in (-0.26, 0.24):
            B.cyl(ROLL * 1.08, 0.014, at=(rx, ty, ROLL + 0.0002), material=tie, segs=14, rot=(90, 0, 0), name="roll_tie")
else:
    bx = CHART_W / 2 + MARGIN
    side = kit.plain("board_side", (52, 34, 22), rough=0.6)
    board = B.box((2 * bx, 0.9, BOARD), at=(0, 0, TABLE + BOARD / 2), material=side, name="board")
    top = kit.mesh_object("sheet", [(-bx, -0.45, 0.0002), (bx, -0.45, 0.0002), (bx, 0.45, 0.0002), (-bx, 0.45, 0.0002)],
                          [(0, 1, 2, 3)], [linear((218, 196, 148))], parchment)
    # The neat line along the map's edge, as period charts have.
    for sx in (-1, 1):
        B.box((0.0016, 0.9, 0.0003), at=(sx * (CHART_W / 2 + 0.0026), 0, 0.0004), material=ink, name="neat")
    me = bpy.data.meshes.new("chart")
    me.from_pydata([(-0.5, -0.375, 0.0006), (0.5, -0.375, 0.0006), (0.5, 0.375, 0.0006), (-0.5, 0.375, 0.0006)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(cm)
    chart = bpy.data.objects.new("chart", me)
    S.collection.objects.link(chart)

# --- Props ------------------------------------------------------------------------------------------
M = kit.MODELS


def X(x):
    return x + math.copysign(SHIFT, x)


def T(x, y):
    return (X(x), y, TABLE)


# Left, 16:9 strip
kit.glb(os.path.join(M, "compass.glb"), 0.13, T(-0.592, 0.175), yaw=6)
dl = []
hinge = B.cyl(0.011, 0.007, at=(0, 0, 0.0045), material=B.M("brass"), segs=12, name="hinge")
dl.append(hinge)
for s in (-1, 1):
    leg = B.slab([(-0.0012, -0.165), (0.0012, -0.165), (0.006, 0), (-0.006, 0)], 0.004, 0.0, B.M("steel"), at=(0, 0, 0.001), name="leg")
    B.place(leg, rot=(0, 0, s * 11))
    dl.append(leg)
kit.built(dl, 1.0, T(-0.585, 0.02), yaw=-8, name="dividers")
kit.built(B.coins(((0, 0, 6), (0.62, -0.25, 3), (-0.45, -0.42, 1))), 0.045, T(-0.6, -0.27), yaw=20, name="coins")

# Left, 21:9
kit.glb(os.path.join(M, "candle.glb"), 0.125, T(-0.775, 0.215), yaw=0, name="candle", tone={"value": 0.8})
# Lying on its side, as in the still lifes: from straight above a standing one is only its cap.
hg = kit.built(B.hourglass(), 0.088, T(-0.731, 0.046), pre=[("x", 90)], yaw=-30, name="hourglass")
hg.data.transform(Matrix.Translation(Vector((0, 0, 0.55 * 0.088 + 1.0 * 0.088 * 0))))
_hg_wood = kit.plain("hg_wood", (110, 66, 34), rough=0.6)
for i, m in enumerate(hg.data.materials):
    if m is not None and m.name.startswith("wood"):
        hg.data.materials[i] = _hg_wood
kit.glb(os.path.join(kit.THINGS, "taxsack.glb"), 0.13, T(-0.762, -0.265), yaw=-35, name="purse")

# Left, 32:9
kit.glb(os.path.join(M, "lantern.glb"), 0.12, T(-1.02, 0.2), yaw=15, name="lantern")
kit.glb(os.path.join(kit.CMD, "globe.glb"), 0.23, T(-1.12, -0.17), yaw=-30, name="globe")
kit.glb(os.path.join(kit.THINGS, "scroll.glb"), 0.3, T(-0.99, 0.0), yaw=74, by="length", name="scroll_l",
        tone={"saturation": 0.8, "value": 0.8})

# Right, 16:9: the spyglass along the chart's edge, the inkwell below it
spy = []
x = 0.0
for r, n, m in [(0.021, 0.13, "leather"), (0.0175, 0.1, "brass"), (0.0145, 0.08, "brass"), (0.0115, 0.05, "brass")]:
    spy.append(B.cyl(r, n, at=(x + n / 2, 0, 0.022), material=B.M(m), segs=12, rot=(0, 90, 0)))
    spy.append(B.cyl(r + 0.002, 0.008, at=(x + n - 0.004, 0, 0.022), material=B.M("brass"), segs=12, rot=(0, 90, 0)))
    x += n
spy.append(B.cyl(0.024, 0.012, at=(0.006, 0, 0.022), material=B.M("brass"), segs=12, rot=(0, 90, 0)))
kit.built(spy, 1.0, T(0.585, -0.13), yaw=96, name="spyglass")
sheet_pts = [(X(0.66), -0.36), (X(0.93), -0.33), (X(0.92), -0.12), (X(0.65), -0.15)]
kit.mesh_object("note", [(px, py, TABLE + 0.0004) for px, py in sheet_pts], [(0, 1, 2, 3)], [linear((196, 176, 132))], parchment)
for i_ in range(9):
    L_ = rng.uniform(0.12, 0.22) if i_ % 4 != 3 else rng.uniform(0.05, 0.1)
    yy = -0.175 - i_ * 0.019
    xx = X(0.68) + 0.0012 * i_
    B.box((L_, 0.0022, 0.0002), at=(xx + L_ / 2, yy + 0.07 * (xx + L_ / 2 - X(0.66)) * 0.5, TABLE + 0.0007), material=ink, rot=(0, 0, 5), name="writing")
kit.glb(os.path.join(M, "inkwell.glb"), 0.12, T(0.6, -0.27), yaw=200, name="inkwell")

# Right, 21:9
# A mariner's astrolabe (the instrument of 1540; the sextant is of the 1730s): a heavy brass ring with
# its cross, the alidade with its sight vanes, and the ring it hangs from.
def circle(r, n=28, cw=False):
    pts = [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n)) for i in range(n)]
    return pts[::-1] if cw else pts


brass = B.M("brass")
ast = [B.slab(circle(0.078), 0.007, 0.0, brass, holes=(circle(0.064, cw=True),), name="ring"),
       B.box((0.13, 0.009, 0.006), at=(0, 0, 0.003), material=brass),
       B.box((0.009, 0.13, 0.006), at=(0, 0, 0.003), material=brass),
       B.cyl(0.012, 0.01, at=(0, 0, 0.005), material=brass, segs=12),
       B.box((0.15, 0.011, 0.004), at=(0, 0, 0.009), material=B.M("brass"), rot=(0, 0, 32)),
       B.torus(0.012, 0.003, at=(0, 0.093, 0.004), material=brass, segs=14, rsegs=5),
       B.box((0.016, 0.01, 0.006), at=(0, 0.08, 0.003), material=brass)]
for s_ in (-1, 1):
    ast.append(B.box((0.004, 0.011, 0.016), at=(s_ * 0.06 * math.cos(math.radians(32)), s_ * 0.06 * math.sin(math.radians(32)), 0.016),
                     material=brass, rot=(0, 0, 32)))
kit.built(ast, 1.0, T(0.79, 0.2), yaw=-18, name="astrolabe")
book = []
leather = kit.plain("book", (98, 34, 26), rough=0.7)
pages = kit.plain("pages", (226, 212, 176), rough=0.9)
book.append(B.box((0.19, 0.14, 0.004), at=(0, 0, 0.002), material=leather))
book.append(B.box((0.18, 0.132, 0.024), at=(0.004, 0, 0.016), material=pages))
book.append(B.box((0.19, 0.14, 0.004), at=(0, 0, 0.030), material=leather))
book.append(B.box((0.01, 0.14, 0.032), at=(-0.094, 0, 0.016), material=leather))
book.append(B.box((0.02, 0.012, 0.006), at=(0.09, 0, 0.018), material=B.M("brass")))
kit.built(book, 1.0, T(0.8, -0.05), yaw=-12, name="logbook")

# Right, 32:9: rolled charts and a strongbox
roll_m = kit.plain("roll", (214, 192, 146), rough=0.85)
roll_end = kit.plain("roll_end", (170, 146, 104), rough=0.9)
ribbon = kit.plain("ribbon", (150, 30, 26), rough=0.6)
for (rx, ry, yaw, L, r) in [(1.08, 0.22, 8, 0.46, 0.026), (1.1, 0.16, 2, 0.44, 0.024), (1.04, 0.105, -6, 0.4, 0.022)]:
    parts = [B.cyl(r, L, at=(0, 0, r), material=roll_m, segs=12, rot=(0, 90, 0)),
             B.cyl(r * 0.92, 0.002, at=(L / 2 + 0.001, 0, r), material=roll_end, segs=12, rot=(0, 90, 0)),
             B.cyl(r * 0.92, 0.002, at=(-L / 2 - 0.001, 0, r), material=roll_end, segs=12, rot=(0, 90, 0)),
             B.cyl(r * 1.06, 0.012, at=(0.04, 0, r), material=ribbon, segs=12, rot=(0, 90, 0))]
    kit.built(parts, 1.0, T(rx, ry), yaw=yaw, name="roll")
kit.glb(os.path.join(kit.THINGS, "chest.glb"), 0.28, T(1.17, -0.19), yaw=8, name="chest", tone={"saturation": 0.85, "value": 0.8})

# --- Light ------------------------------------------------------------------------------------------
w = bpy.data.worlds.new("room")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (*linear((40, 30, 22)), 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = float(opts.get("ambient", 0.12))
S.world = w


def light(kind, at, energy, colour, size=0.0, aim=None, name="light"):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = colour
    if kind == "AREA":
        d.size = size
    elif kind in ("POINT", "SPOT"):
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    S.collection.objects.link(o)
    o.location = at
    if aim is not None:
        o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


light("AREA", (-0.9, 1.0, 1.9), float(opts.get("key", 170)), (1.0, 0.84, 0.64), size=1.4, aim=(0.2, -0.2, 0), name="lamp")
light("AREA", (1.4, -0.6, 2.2), float(opts.get("fill", 25)), (0.85, 0.88, 1.0), size=2.0, aim=(0, 0, 0), name="fill")
cand = bpy.data.objects["candle"]
cc = np.array([cand.matrix_world @ v.co for v in cand.data.vertices])
# The flame: the model's own tip, lit, and a small light in it.
tip = cc[cc[:, 2] > cc[:, 2].max() - 0.012]
fl = (tip[:, 0].mean(), tip[:, 1].mean(), cc[:, 2].max() - 0.006)
B.ico(0.0095, at=(fl[0], fl[1], fl[2] + 0.004), material=kit.plain("flame", (255, 214, 140), emit=30.0), subdiv=1, name="flame_glow")
light("POINT", (fl[0], fl[1], fl[2] + 0.05), float(opts.get("flame", 3.0)), (1.0, 0.62, 0.28), size=0.01, name="flame")
lan = bpy.data.objects["lantern"]
lc = np.array([lan.matrix_world @ v.co for v in lan.data.vertices])
lat = (lc[:, 0].mean(), lc[:, 1].mean(), lc[:, 2].min() + 0.35 * (lc[:, 2].max() - lc[:, 2].min()))
B.ico(0.012, at=lat, material=kit.plain("lantern_glow", (255, 196, 110), emit=14.0), subdiv=1, name="lantern_glow")
light("POINT", (lat[0], lat[1], lat[2] + 0.02), float(opts.get("lantern", 10.0)), (1.0, 0.6, 0.26), size=0.015, name="lantern_light")

# --- Camera -----------------------------------------------------------------------------------------
cd = bpy.data.cameras.new("cam")
cd.sensor_fit = "VERTICAL"
cd.angle = 2 * math.atan((CHART_H / 2) / CAM_H)
cd.clip_end = 20
cam = bpy.data.objects.new("cam", cd)
S.collection.objects.link(cam)
cam.location = (0, 0, CAM_H)
S.camera = cam

kit.cycles(WIDTH, HEIGHT, SAMPLES, OUT)
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
