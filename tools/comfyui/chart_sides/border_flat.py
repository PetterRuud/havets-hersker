"""Mock-up 2, its flat layer: what a 16th-century chart draws on its sea, built low-poly and rendered
from straight above over a shadow catcher (so it lies on the low-poly sea in compose_border.py):
three compass roses of 32 points (each point a ridge whose two faces take the sun differently, as
the painted roses' light and dark halves), the north a fleur-de-lis and the east a cross, their
rhumb lines in the period's black, green and red; and the chart's cartouche with its title.

The frame is the 32:9 master (3840 x 1080, 1 unit = 100 px, y up), the chart's 4:3 middle at x 12
to 26.4 left clear. The sun is the low-poly chart's: from the upper left, 30 degrees high.

    Blender -b -P border_flat.py -- OUT.png [samples=64] [scale=1]
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from kit import B, linear  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
SAMPLES = int(opts.get("samples", 64))
SCALE = float(opts.get("scale", 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
W, H = 38.4, 10.8


def P(x_px, y_px):
    """Master pixels (y down) to units (y up)."""
    return x_px / 100.0, (1080 - y_px) / 100.0


def ccw(pts):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]


TIERS = [  # count, length (share of R), half-width (share of the point's length), z, light, dark
    (16, 0.46, 0.15, 0.000, (186, 64, 48), (118, 38, 28)),
    (8, 0.6, 0.15, 0.010, (82, 138, 78), (44, 86, 48)),
    (4, 0.8, 0.16, 0.020, (238, 228, 204), (46, 40, 36)),
    (4, 1.0, 0.13, 0.030, (222, 178, 86), (96, 64, 38)),
]


def rose(cx, cy, R, lines=True):
    verts, faces, cols = [], [], []
    for count, share, hw, z0, light, dark in TIERS:
        step = 32 // count
        offset = {16: 1, 8: 2, 4: 4 if share < 0.9 else 0}[count]
        if count == 4 and share < 0.9:
            offset = 4
        for k in range(count):
            idx = offset + k * (32 // count) if count != 16 else 1 + 2 * k
            if count == 4 and share >= 0.9:
                idx = 8 * k
            elif count == 4:
                idx = 4 + 8 * k
            elif count == 8:
                idx = 2 + 4 * k
            a = math.pi / 2 - math.tau * idx / 32
            d = Vector((math.cos(a), math.sin(a)))
            n = Vector((-d.y, d.x))
            L = R * share
            c = Vector((cx, cy))
            tip = c + d * L
            lb = c + d * (L * 0.24) + n * (L * hw)
            rb = c + d * (L * 0.24) - n * (L * hw)
            h = 0.11 * L
            base = len(verts)
            verts += [(cx, cy, z0 + h), (lb.x, lb.y, z0), (tip.x, tip.y, z0 + 0.004), (rb.x, rb.y, z0)]
            faces += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
            cols += [linear(light), linear(dark)]
    kit.mesh_object("rose", verts, faces, cols, kit.flat_material("rose", rough=0.7, spec=0.2))
    # The ring the points cross, and its two fine rules.
    def annulus(r0, r1, z, rgb, n=48, name="ring"):
        vs, fs = [], []
        for i in range(n):
            a = math.tau * i / n
            vs += [(cx + r0 * math.cos(a), cy + r0 * math.sin(a), z), (cx + r1 * math.cos(a), cy + r1 * math.sin(a), z)]
        for i in range(n):
            j = (i + 1) % n
            fs.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        kit.mesh_object(name, vs, fs, [linear(rgb)] * len(fs), kit.flat_material("rose", rough=0.7, spec=0.2))
    annulus(R * 0.5, R * 0.6, -0.004, (226, 210, 168))
    annulus(R * 0.49, R * 0.505, -0.003, (60, 46, 34))
    annulus(R * 0.595, R * 0.61, -0.003, (60, 46, 34))
    # The 32 ticks on the ring.
    for i in range(32):
        a = math.tau * i / 32
        d = Vector((math.cos(a), math.sin(a)))
        B.box((R * 0.06, R * 0.008, 0.002), at=(cx + d.x * R * 0.55, cy + d.y * R * 0.55, -0.002),
              material=kit.plain("tick", (60, 46, 34), rough=0.8), rot=(0, 0, math.degrees(a)), name="tick")
    gold = kit.plain("gold", (222, 178, 86), rough=0.4, metal=0.5)
    B.cyl(R * 0.05, 0.03, at=(cx, cy, 0.03 + 0.11 * R + 0.0), material=gold, segs=12, name="boss")
    # North: a fleur-de-lis beyond the north point; east: a cross.
    s = R * 0.34
    pieces = [[(0, 1.0), (-0.15, 0.55), (0, 0.28), (0.15, 0.55)],
              [(0.06, 0.32), (0.34, 0.42), (0.46, 0.66), (0.36, 0.72), (0.3, 0.52), (0.06, 0.46)],
              [(-0.06, 0.32), (-0.06, 0.46), (-0.3, 0.52), (-0.36, 0.72), (-0.46, 0.66), (-0.34, 0.42)],
              [(-0.22, 0.24), (0.22, 0.24), (0.22, 0.33), (-0.22, 0.33)],
              [(-0.12, 0.0), (0.12, 0.0), (0.0, 0.25)]]
    for pts in pieces:
        B.slab(ccw([(cx + x * s, cy + R * 0.97 + y * s) for x, y in pts]), 0.03, 0.0, gold, at=(0, 0, 0.03), name="lis")
    t = R * 0.07
    ex = cx + R * 1.06
    B.slab(ccw([(ex - t * 0.35, cy - t * 1.4), (ex + t * 0.35, cy - t * 1.4), (ex + t * 0.35, cy + t * 1.4), (ex - t * 0.35, cy + t * 1.4)]),
           0.03, 0.0, kit.plain("cross", (150, 40, 32), rough=0.6), at=(0, 0, 0.03), name="cross")
    B.slab(ccw([(ex - t * 1.0, cy + t * 0.25), (ex + t * 1.0, cy + t * 0.25), (ex + t * 1.0, cy + t * 0.85), (ex - t * 1.0, cy + t * 0.85)]),
           0.03, 0.0, kit.plain("cross", (150, 40, 32), rough=0.6), at=(0, 0, 0.03), name="cross")
    if not lines:
        return
    # The rhumb lines: eight winds black, eight half winds green, sixteen quarter winds red.
    for i in range(32):
        a = math.pi / 2 - math.tau * i / 32
        d = Vector((math.cos(a), math.sin(a)))
        n = Vector((-d.y, d.x))
        r0, r1 = R * 0.62, 48.0
        w = 0.011 if i % 4 == 0 else 0.009
        rgb, alpha = ((40, 34, 30), 0.38) if i % 4 == 0 else (((40, 110, 60), 0.5) if i % 2 == 0 else ((160, 50, 40), 0.45))
        p0, p1 = Vector((cx, cy)) + d * r0, Vector((cx, cy)) + d * r1
        vs = [(*(p0 + n * w), 0.001), (*(p1 + n * w), 0.001), (*(p1 - n * w), 0.001), (*(p0 - n * w), 0.001)]
        m = bpy.data.materials.get("rhumb%d" % (i % 4 and (2 if i % 2 == 0 else 1)))
        if m is None:
            m = kit.plain("rhumb%d" % (i % 4 and (2 if i % 2 == 0 else 1)), rgb, rough=0.9)
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
        ob = kit.mesh_object("rhumb", vs, [(0, 3, 2, 1)], [linear(rgb)], m)
        ob.visible_shadow = False


# The roses: one in each 16:9 strip, a large one out in each 32:9 side.
rose(*P(1068, 650), 0.95)
rose(*P(330, 560), 2.0)
rose(*P(3520, 470), 1.7)

# The cartouche, in the right 21:9 band: a strapwork frame (Tripo's came out as an envelope seen from
# above, its flap over the title), the title in the font of the period. Built here.
cx, cy = P(3030, 560)
parch = kit.plain("cart_parch", (230, 214, 172), rough=0.85)
strap = kit.plain("strap", (140, 62, 40), rough=0.6)
gold = bpy.data.materials.get("gold")
pw, ph = 2.2, 1.12
B.box((pw + 0.1, ph + 0.1, 0.03), at=(cx, cy, 0.015), material=parch, name="panel")
def notched(w, h, n):
    """A rectangle w by h about the cartouche's middle, its corners cut in by n (counter-clockwise)."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return [(x0 + n, y0), (x1 - n, y0), (x1 - n, y0 + n), (x1, y0 + n), (x1, y1 - n), (x1 - n, y1 - n),
            (x1 - n, y1), (x0 + n, y1), (x0 + n, y1 - n), (x0, y1 - n), (x0, y0 + n), (x0 + n, y0 + n)]
inner = [(cx - pw / 2, cy - ph / 2), (cx - pw / 2, cy + ph / 2), (cx + pw / 2, cy + ph / 2), (cx + pw / 2, cy - ph / 2)]
B.slab(notched(pw + 0.62, ph + 0.5, 0.2), 0.05, 0.0, gold, holes=(inner,), name="rim")
B.slab(notched(pw + 0.5, ph + 0.38, 0.17), 0.08, 0.0, strap, holes=(inner,), name="strap")
for sx in (-1, 1):
    for sy in (-1, 1):
        B.cyl(0.085, 0.1, at=(cx + sx * (pw / 2 + 0.13), cy + sy * (ph / 2 + 0.1), 0.05), material=gold, segs=10, name="rosette")
    # The side scrolls: a curl at each end.
    B.cyl(0.1, 0.62, at=(cx + sx * (pw / 2 + 0.36), cy, 0.1), material=parch, segs=10, rot=(90, 0, 0), name="curl")
    B.cyl(0.06, 0.64, at=(cx + sx * (pw / 2 + 0.36), cy, 0.1), material=kit.plain("curl_in", (170, 146, 104), rough=0.9), segs=10, rot=(90, 0, 0), name="curl_in")
# A shell on top, a pendant below.
B.slab(ccw([(cx + 0.36 * math.cos(a), cy + ph / 2 + 0.2 + 0.3 * math.sin(a)) for a in [math.pi * i / 10 for i in range(11)]]),
       0.06, 0.0, gold, name="shell")
B.slab(ccw([(cx - 0.26, cy - ph / 2 - 0.19), (cx + 0.26, cy - ph / 2 - 0.19), (cx, cy - ph / 2 - 0.52)]), 0.06, 0.0, gold, name="pendant")
panel_z = 0.031
font = bpy.data.fonts.load(os.path.join(kit.ROOT, "assets/fonts/IMFeENrm28P.ttf"))
ink = kit.plain("ink", (64, 36, 22), rough=0.8)
for body, dy, size in (("TYPVS ORBIS", 0.2, 0.3), ("TERRARVM", -0.22, 0.38)):
    cu = bpy.data.curves.new("title", "FONT")
    cu.body = body
    cu.font = font
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.004
    ob = bpy.data.objects.new("title", cu)
    S.collection.objects.link(ob)
    ob.location = (cx, cy + dy, panel_z + 0.005)
    ob.data.materials.append(ink)
    bpy.context.view_layer.update()
    if ob.dimensions.x > pw * 0.88:
        k = pw * 0.88 / ob.dimensions.x
        ob.scale = (k, k, 1)
    ob.visible_shadow = False

# --- The sea's stand-in, the sun and the camera -------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=1, location=(W / 2, H / 2, 0))
plane = bpy.context.active_object
plane.scale = (W * 1.2, H * 1.4, 1)
plane.is_shadow_catcher = True

w = bpy.data.worlds.new("sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.82, 0.86, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = float(opts.get("sky", 0.55))
S.world = w
el = math.radians(30)
toward = Vector((0.7071 * math.cos(el), -0.7071 * math.cos(el), -math.sin(el)))
sd = bpy.data.lights.new("sun", "SUN")
sd.energy = float(opts.get("energy", 3.2))
sd.angle = math.radians(2)
sd.color = (1.0, 0.94, 0.84)
so = bpy.data.objects.new("sun", sd)
S.collection.objects.link(so)
so.rotation_euler = toward.to_track_quat("-Z", "Y").to_euler()

cd = bpy.data.cameras.new("cam")
cd.type = "ORTHO"
cd.ortho_scale = W
cd.sensor_fit = "HORIZONTAL"
cd.clip_end = 50
cam = bpy.data.objects.new("cam", cd)
S.collection.objects.link(cam)
cam.location = (W / 2, H / 2, 20)
S.camera = cam

kit.cycles(int(3840 * SCALE), int(1080 * SCALE), SAMPLES, OUT)
S.render.film_transparent = True
S.render.image_settings.color_mode = "RGBA"
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
