"""The book's pieces for Grafikk: ny, rendered in Blender as masters into
OUTDIR (make_book.py lays them into assets/info/ny/x4/).

    Blender -b -P tools/comfyui/book_ny/book_render.py -- OUTDIR [ID ...]

The pieces are built in their original frame's pixels (x right and y up from the frame's middle, one
unit a pixel), seen from straight above in an orthographic camera that holds the frame exactly, at
four times its pixels, so every frame keeps the original's scale and centre (as the command icons'
wheel and the battle's rose are made):

    rose            the speed page's rose (INFOVIEW chunk 4, 70 x 88), built in the original's pixels: the
                    ship straight from above, bow up, her brown hull with its wells, the white sails
                    along her and two yards across, and the eight thin wind arrows pointing in at her where the
                    original's are, black ahead, red on the bows, yellow abeam, green on the quarters, blue astern
    gem, gem_lit    the list's slider (48 x 24): a red gem (amber under the mouse, as the original's
                    lit twin) in a gold bezel between two red arrows
    rod             the list's scroll bar (8 x 204): an eight-sided wooden rod with brass ends
    sheet           the small scroll (21 x 33, not drawn by the game): a parchment sheet between two
                    rolls, lines of ink on it
    ring_1..ring_6  the marks (15 x 15, not drawn by the game): an eight-sided gold ring of radius
                    1 to 6

The page pictures are book_pages.py's (2 to 6) and the painter's (0 and 1: tools/comfyui/papers_ny).
models/captain.glb is the bust the painter was shown for the first. page_camera is here for
menu_ny/credits_render.py.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/battle/boards"))
sys.path.insert(0, os.path.join(ROOT, "tools/blender"))
import build as B  # noqa: E402
import build_front as F  # noqa: E402
import events_render as E  # noqa: E402

X = 4          # the pieces' pixels per original pixel


# --- Kit -----------------------------------------------------------------------------------------

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(hexcol):
    return B.lin(hexcol)


def mat(name, col, rough=0.5, metal=0.0, emit=0.0):
    return B.mat("book_" + name, col, rough=rough, metal=metal, emit=emit)


def import_glb(path):
    """The meshes of a GLB with their whole transforms baked in."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
    bpy.context.view_layer.update()
    new = [o for o in bpy.context.scene.objects if o not in before]
    objs = [o for o in new if o.type == "MESH"]
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    return objs


def bounds(objs):
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


def transform(objs, m):
    for o in objs:
        o.data.transform(m)


def fit(objs, size, at=(0, 0, 0), yaw=0.0, by="max"):
    """Centred on its foot, scaled so its largest side (or x, "x") is size, turned yaw degrees about z
    and moved to at."""
    lo, hi = bounds(objs)
    transform(objs, Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    span = (hi - lo).x if by == "x" else max(hi - lo)
    transform(objs, Matrix.Scale(size / span, 4))
    transform(objs, Matrix.Rotation(math.radians(yaw), 4, "Z"))
    transform(objs, Matrix.Translation(Vector(at)))
    return objs


def world(colour="b8ccdc", strength=0.6):
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = lin(colour)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = strength
    bpy.context.scene.world = w


def ortho_top(frame_w, frame_h):
    """A camera straight down on the frame (frame_w x frame_h units round the origin)."""
    sc = bpy.context.scene
    sc.render.resolution_x = int(frame_w * X)
    sc.render.resolution_y = int(frame_h * X)
    d = bpy.data.cameras.new("cam")
    d.type = "ORTHO"
    d.ortho_scale = max(frame_w, frame_h)
    d.clip_end = 1000
    o = bpy.data.objects.new("cam", d)
    sc.collection.objects.link(o)
    o.location = (0, 0, 200)
    o.rotation_euler = (0, 0, 0)
    sc.camera = o


def sun(bearing, height, energy=4.0, colour="ffffff"):
    E.sun(bearing, height, energy, colour)


def render(out, samples=64, transparent=True, width=None, height=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    # BOOK_SAMPLES overrides the samples for a quick look.
    sc.cycles.samples = int(os.environ.get("BOOK_SAMPLES", samples))
    sc.cycles.use_denoising = True
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "Standard"
    if width:
        sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)


def px(x, y, cx, cy):
    """An original frame's pixel (x right, y down) as a point in the frame's units."""
    return (x - cx, cy - y, 0.0)


# --- The pieces ----------------------------------------------------------------------------------

def dart(tail, tip, lit, shade, barbs, notch, width=3.0, span=8.0):
    """An arrow of the rose from one frame pixel to another, its two halves in two colours as the original's: a thin
    shaft and a long head that starts barbs behind the tip, the shaft running notch into it. lit is on its left."""
    a, b = Vector(tail), Vector(tip)
    u = (b - a).normalized()
    left = Vector((u.y, -u.x))
    for side, material in ((left, lit), (-left, shade)):
        pts = [a, a + side * width / 2, b - u * (barbs - notch) + side * width / 2, b - u * barbs + side * span / 2, b]
        F.flat([tuple(p) for p in pts], 1.2, F.P(material, 0.5), name="dart")


def piece_rose(out):
    """INFOVIEW chunk 4, in the original's pixels: the ship from above, bow up, her hull and decks in browns with the
    white sails set along her and two yards across, and round her the eight thin arrows of the wind."""
    brown, plank, deck, dark = F.P("84481c", 0.7), F.P("a87440", 0.7), F.P("643814", 0.8), F.P("3c1c0c", 0.8)
    half = [(24.6, 0.4), (26.5, 2.2), (29.0, 4.0), (32.0, 5.4), (36.0, 6.6), (41.0, 7.1), (50.0, 7.2), (57.0, 7.1), (61.0, 6.7), (64.2, 5.6)]
    ring = lambda k, y0, y1: [(34.0 - w * k, y) for y, w in half if y0 <= y <= y1] + [(34.0 + w * k, y) for y, w in reversed(half) if y0 <= y <= y1]
    F.flat(ring(1.0, 0, 99), 1.0, plank, 0.0, 0.2, "hull")
    F.flat(ring(0.86, 26, 99), 0.4, brown, 1.0, name="deck")
    for y0, y1, w in ((42.2, 48.6, 5.6), (52.2, 57.4, 5.5)):       # the waist, open between the yards
        F.flat([(34 - w, y0), (34 + w, y0), (34 + w, y1), (34 - w, y1)], 0.3, dark, 1.4, name="well")
        for x in (-3.3, 3.3):
            F.flat([(34 + x - 1.5, y0 + 0.7), (34 + x + 1.5, y0 + 0.7), (34 + x + 1.5, y1 - 0.7), (34 + x - 1.5, y1 - 0.7)], 0.3, deck, 1.7, name="hatch")
    for k in range(3):                                             # the planks of the quarterdeck
        F.flat([(29.0, 59.0 + 1.7 * k), (39.0, 59.0 + 1.7 * k), (38.8, 59.7 + 1.7 * k), (29.2, 59.7 + 1.7 * k)], 0.2, plank, 1.4, name="plank")
    F.ridge([(33.6, 17.5), (33.7, 26.0)], [0.8, 1.4], F.P("8a5a34", 0.7), 1.0, 0.8, "bowsprit")
    canvas, grey, yard = F.P("ffffff", 0.8), F.P("d2d2d0", 0.8), F.P("6a4020", 0.8)
    for y in (39.6, 49.6):
        F.bar((26.2, y + 1.7), (41.8, y + 1.7), 1.2, yard, 2.2, 0.8, "yard")
        F.ridge([(26.0, y + 0.8), (29.5, y), (34.0, y - 0.3), (38.5, y), (42.0, y + 0.8)], [1.5, 2.4, 2.7, 2.4, 1.5], grey, 2.6, 1.6, "sail")
    for points, widths in (([(33.4, 22.5), (32.6, 30.0), (33.4, 36.0), (35.0, 41.5)], [0.6, 3.6, 3.8, 1.2]),
                           ([(32.8, 41.0), (32.2, 45.5), (33.6, 50.5)], [1.2, 3.6, 1.4]),
                           ([(33.4, 51.0), (33.2, 57.0), (34.6, 64.0)], [1.2, 3.6, 1.4])):
        F.stroke(points, widths, canvas, 3.6, 2.0, "sail")
    red, green = ("ff5450", "b82014"), ("3cd42c", "4a7a20")
    dart((33.5, 0.0), (33.5, 14.5), "0c0c0c", "5e5a5e", 9.0, 0.8, span=7.4)
    dart((34.5, 84.0), (34.5, 69.5), "3c6ec0", "1c1c98", 9.0, 0.8, span=7.4)
    dart((1.0, 44.5), (16.0, 44.5), "ffff14", "ffbe28", 9.5, 1.2)
    dart((66.5, 44.5), (51.5, 44.5), "ffbe28", "ffff14", 9.5, 1.2)
    dart((8.0, 14.0), (20.0, 26.0), *red, 10.5, 2.0, span=8.6)
    dart((59.0, 14.0), (47.0, 26.0), *reversed(red), 10.5, 2.0, span=8.6)
    dart((8.0, 74.0), (20.0, 62.0), *green, 10.5, 2.0, span=8.6)
    dart((60.5, 74.0), (48.0, 62.0), *green, 10.5, 2.0, span=8.6)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.data.transform(Matrix.Translation((-35.0, 44.0, 0)))
    world("c8d4e0", 0.6)
    sun(-45, 45, 4.0)
    ortho_top(70, 88)
    render(out)


def piece_gem(out, lit=False):
    """The list slider (48 x 24): a gem in a gold bezel, an arrow either side pointing out, red and, lit, orange as the gem."""
    cx, cy = 24.0, 12.0
    gem = mat("gem_lit" if lit else "gem", "ffa018" if lit else "c8141c", rough=0.12)
    arrows = mat("arrows_lit", "ffb818", rough=0.3) if lit else B.M("red")
    c = px(23.5, 11.5, cx, cy)
    B.uvsphere(3.9, at=(c[0], c[1], 1.6), material=gem, segs=8, rings=4, scale=(1, 1, 0.6), name="gem")
    B.torus(4.4, 0.95, at=(c[0], c[1], 1.2), material=B.M("gold"), segs=16, rsegs=4, name="bezel")
    for tip, base, point in ((10.6, 17.0, "left"), (37.0, 30.6, "right")):
        length = abs(base - tip)
        mid = px((tip + base) / 2, 11.5, cx, cy)
        for o in B.triangle(w=7.0, h=length, depth=2.0, bevel=0.6, point=point, at=(mid[0], mid[1], 0.2)):
            o.data.materials[0] = arrows
    world("c8d4e0", 0.6)
    sun(60, 35, 4.0)
    ortho_top(48, 24)
    render(out)


def piece_rod(out):
    """The list's scroll bar (8 x 204): an eight-sided wooden rod with a brass cap at either end."""
    rod = mat("rod", "6a3e1c", rough=0.55)
    B.cyl(2.55, 194.0, at=(0, 0, 3.0), material=rod, segs=8, rot=(90, 22.5, 0), name="rod")
    for y in (-97.5, 97.5):
        B.cyl(3.0, 4.0, at=(0, y, 3.0), material=B.M("brass"), segs=8, rot=(90, 22.5, 0), name="cap")
    world("c8d4e0", 0.6)
    sun(60, 35, 4.0)
    ortho_top(8, 204)
    render(out)


def piece_sheet(out):
    """The small scroll (21 x 33): a parchment sheet between two rolls, three lines of ink."""
    paper = mat("sheet", "dcc28c", rough=0.8)
    roll = mat("sheet_roll", "c8a868", rough=0.75)
    B.box((12.0, 22.0, 0.6), at=(0, 0, 0.3), material=paper, name="sheet")
    for y in (-11.5, 11.5):
        B.cyl(1.9, 15.0, at=(0, y, 1.9), material=roll, segs=8, rot=(0, 90, 0), name="roll")
        for x in (-8.2, 8.2):
            B.cyl(1.2, 1.4, at=(x, y, 1.9), material=B.M("wood_dark"), segs=8, rot=(0, 90, 0), name="knob")
    ink = B.M("ink")
    rnd = random.Random(3)
    for k, y in enumerate((6.0, 2.5, -1.0, -4.5)):
        w = rnd.uniform(6.5, 9.0)
        B.box((w, 0.9, 0.3), at=(-4.5 + w / 2, y, 0.75), material=ink, name="line")
    world("c8d4e0", 0.6)
    sun(60, 35, 4.0)
    ortho_top(21, 33)
    render(out)


def piece_ring(out, radius):
    """A mark (15 x 15): an eight-sided gold ring round the frame's middle pixel."""
    gold = mat("ring", "ffe414", rough=0.3, metal=0.5, emit=0.35)
    B.torus(radius - 0.35, 0.48, at=(0, 0, 0.6), material=gold, segs=8, rsegs=4, rot=(0, 0, 22.5), name="ring")
    world("c8d4e0", 0.6)
    sun(60, 35, 4.0)
    ortho_top(15, 15)
    render(out)


# --- For the others ------------------------------------------------------------------------------

def page_camera(at, look, lens):
    E.camera(at, look, lens)


PIECES = {
    "rose": piece_rose,
    "gem": lambda out: piece_gem(out, False),
    "gem_lit": lambda out: piece_gem(out, True),
    "rod": piece_rod,
    "sheet": piece_sheet,
}
for _r in range(1, 7):
    PIECES["ring_%d" % _r] = (lambda r: (lambda out: piece_ring(out, r)))(_r)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    wanted = argv[1:] or list(PIECES)
    os.makedirs(out_dir, exist_ok=True)
    for name in wanted:
        reset()
        PIECES[name](os.path.join(out_dir, name + ".png"))
