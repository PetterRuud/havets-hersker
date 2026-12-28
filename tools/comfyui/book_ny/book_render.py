"""The book's pieces and page pictures for Grafikk: ny, rendered in Blender as low-poly masters into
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

The quill (quill, 161 x 146) is the chart sides' Tripo inkwell (tools/comfyui/chart_sides/models/
inkwell.glb) without its tray, the quill leant further over to the upper left and darkened to the
original's black feather, seen from the front 30 degrees up; make_book.py fits it into the original's
box.

Three of the seven page pictures (INFOVIEW chunk 0, 400 x 370, rendered at three times) are scenes
after each original's subject and composition, from the harbor's Tripo hulls
(assets/models/ships/tripo/), the object icons' treasure chest (tools/comfyui/icons/things/treasure.glb),
the port view's houses and church (tools/comfyui/map_markers/town_models.py) and the battle box's scene
kit (tools/comfyui/battle/boards/events_render.py: sky, sun, sea, clouds, fog):

    page_3  a harbor: a wooden jetty on piles going away on the left, two ships moored at it, a
            three-master at anchor on the right, the town in a haze behind
    page_4  the treasure: the open chest from above, slanting across the page, coins and pearls
    page_6  the yard: a bare hull with its masts on the slip, propped by shores, a row of piles round it

The captain, the galleon, the fleet and the fort (0, 1, 2, 5) are painted (tools/comfyui/papers_ny).
models/captain.glb is the bust the painter was shown for the first.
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
sys.path.insert(0, os.path.join(ROOT, "tools/blender"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/map_markers"))
import build as B  # noqa: E402
import build_battle as BB  # noqa: E402
import build_front as F  # noqa: E402
import events_render as E  # noqa: E402
import town_models as TM  # noqa: E402

X = 4          # the pieces' pixels per original pixel
PAGE_SCALE = 3  # the pages' pixels per original pixel (make_book.py brings them to the book's 2x)
PAGE = (400, 370)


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


def recolor(objs, rule):
    """icon_render.py's recolor: texture pixels of hue rule["hue"] moved to rule["to"] (the captain's
    purple skin patches)."""
    import numpy as np
    done = set()
    for o in objs:
        for slot in o.material_slots:
            if slot.material is None or not slot.material.node_tree:
                continue
            for node in slot.material.node_tree.nodes:
                img = getattr(node, "image", None)
                if img is None or img.name in done:
                    continue
                done.add(img.name)
                px = np.empty(len(img.pixels), np.float32)
                img.pixels.foreach_get(px)
                p = px.reshape(-1, 4)
                r, g, b = p[:, 0], p[:, 1], p[:, 2]
                mx, mn = p[:, :3].max(1), p[:, :3].min(1)
                d = np.maximum(mx - mn, 1e-6)
                h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
                s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
                lo, hi = rule["hue"]
                sel = (h >= lo) & (h <= hi) & (s > 0.15)
                h2 = np.where(sel, rule["to"], h)
                s2 = np.where(sel, s * rule.get("sat", 1.0), s)
                v = mx
                c = v * s2
                hp = (h2 / 60) % 6
                xx = c * (1 - np.abs(hp % 2 - 1))
                z = np.zeros_like(c)
                k = hp.astype(int)
                rgb = np.select([k[:, None] == i for i in range(6)],
                                [np.stack(t, 1) for t in ((c, xx, z), (xx, c, z), (z, c, xx), (z, xx, c), (xx, z, c), (c, z, xx))])
                rgb += (v - c)[:, None]
                p[sel, :3] = rgb[sel]
                img.pixels.foreach_set(p.reshape(-1))
                img.update()


def darken(objs, value=0.14, saturation=0.4):
    """Each material of objs copied with its base colour taken down to value (a Hue/Saturation node
    between the texture and the shader)."""
    for o in objs:
        for slot in o.material_slots:
            if slot.material is None:
                continue
            m = slot.material.copy()
            slot.material = m
            nt = m.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            sock = bsdf.inputs["Base Color"]
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Value"].default_value = value
            hsv.inputs["Saturation"].default_value = saturation
            if sock.is_linked:
                src = sock.links[0].from_socket
                nt.links.new(src, hsv.inputs["Color"])
            else:
                hsv.inputs["Color"].default_value = sock.default_value
            nt.links.new(hsv.outputs["Color"], sock)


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


def ortho_view(objs, elev, size, fill=0.94):
    """icon_render.py's view: an orthographic camera elev degrees above the ground looking along +y,
    fitted to the outline."""
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = size
    e = math.radians(elev)
    look = Vector((0, math.cos(e), -math.sin(e)))
    right = Vector((1, 0, 0))
    up = right.cross(look)
    xs = [(o.matrix_world @ v.co).dot(right) for o in objs for v in o.data.vertices]
    ys = [(o.matrix_world @ v.co).dot(up) for o in objs for v in o.data.vertices]
    mid = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2
    d = bpy.data.cameras.new("cam")
    d.type = "ORTHO"
    d.clip_end = 1000
    d.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) / fill
    o = bpy.data.objects.new("cam", d)
    sc.collection.objects.link(o)
    o.location = mid - look * 200
    o.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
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

def piece_quill(out):
    """The Tripo inkwell without its tray, the quill leant over to the upper left and black."""
    objs = import_glb("tools/comfyui/chart_sides/models/inkwell.glb")
    o = objs[0]
    pot = Vector((0.078, 0.0, 0.36))  # the pot's axis at its mouth (measured on the model)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    tray = [f for f in bm.faces if f.calc_center_median().z < 0.098]
    bmesh.ops.delete(bm, geom=tray, context="FACES")
    feather = [f for f in bm.faces if f.calc_center_median().z > 0.41]
    # The quill as an object of its own, to lean it and to darken it.
    out_bm = bmesh.new()
    vmap = {}
    for f in feather:
        vs = []
        for v in f.verts:
            if v not in vmap:
                vmap[v] = out_bm.verts.new(v.co)
            vs.append(vmap[v])
        nf = out_bm.faces.new(vs)
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    uv_src = bm.loops.layers.uv.active
    if uv_src is not None:
        uv_dst = out_bm.loops.layers.uv.new(uv_src.name)
        for f, nf in zip(feather, out_bm.faces):
            for l_src, l_dst in zip(f.loops, nf.loops):
                l_dst[uv_dst].uv = l_src[uv_src].uv
    bmesh.ops.delete(bm, geom=feather, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    me = bpy.data.meshes.new("quill")
    out_bm.to_mesh(me)
    out_bm.free()
    for m in o.data.materials:
        me.materials.append(m)
    q = bpy.data.objects.new("quill", me)
    bpy.context.scene.collection.objects.link(q)
    # Lean the quill: its tip from where the model has it to 58 degrees off upright, towards the
    # left and a little towards the viewer.
    pts = [v.co for v in me.vertices]
    tip = max(pts, key=lambda p: (p - pot).length)
    now = (tip - pot).normalized()
    lean, toward = math.radians(50), math.radians(200)
    want = Vector((math.sin(lean) * math.cos(toward), math.sin(lean) * math.sin(toward), math.cos(lean)))
    turn = now.rotation_difference(want).to_matrix().to_4x4()
    me.transform(Matrix.Translation(pot) @ turn @ Matrix.Translation(-pot))
    darken([q], 0.16, 0.35)
    objs = [o, q]
    fit(objs, 2.0)
    world("c8d4e0", 0.55)
    sun(-50, 45, 4.0)
    ortho_view(objs, 30, 640, fill=0.96)
    render(out)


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


# --- The pages -----------------------------------------------------------------------------------

def page_camera(at, look, lens):
    E.camera(at, look, lens)


def jetty(a, b, width, height):
    """A wooden jetty from a to b (xy) on piles, its deck of planks across, bollards along its
    edges and a few barrels and crates on it."""
    wood, dark = B.M("wood"), B.M("wood_dark")
    run = b - a
    length = run.length
    along = run.normalized()
    across = Vector((-along.y, along.x))
    yaw = math.degrees(math.atan2(along.y, along.x))
    n = int(length / 0.9)
    for k in range(n):
        p = a + along * (k + 0.5) * length / n
        B.box((length / n * 0.92, width, 0.25), at=(p.x, p.y, height), material=wood if k % 3 else dark, rot=(0, 0, yaw))
    for k in range(int(length / 3.0) + 1):
        p = a + along * min(length, k * 3.0)
        for side in (-1, 1):
            q = p + across * side * (width / 2 - 0.1)
            B.cyl(0.24, height + 2.4, at=(q.x, q.y, (height - 2.4) / 2 + 0.3), material=dark, segs=6)
            if k % 2 == 0:
                B.cyl(0.2, 0.7, at=(q.x, q.y, height + 0.45), material=dark, segs=6)
    for t, kind in ((5.0, "barrel"), (6.2, "barrel"), (9.0, "crate"), (17.0, "barrel"), (26.0, "crate")):
        p = a + along * t - across * 0.9
        if kind == "barrel":
            E.barrel((p.x, p.y, height + 0.65), 0.45, 1.0)
        else:
            E.crate((p.x, p.y, height + 0.12), 1.1, math.radians(yaw + 10))


def page_3(out):
    """A harbor: a jetty on piles going away on the left, two ships moored at it, a three-master at
    anchor on the right, the town behind in a haze."""
    E.sky("e4e8ec", "a8b8c8", 0.85)
    sun(-40, 30, 3.0)
    E.sea("3a6488", rough=0.15, amp=0.15, step=2.5)
    jetty(Vector((-15.0, 2.0)), Vector((-6.0, 80.0)), 4.2, 1.4)
    E.ship("fluyt", (-2.6, 30, 0), 263, scale=1.0)
    E.ship("brig", (0.2, 56, 0), 263, scale=0.9)
    E.ship("frigate", (11, 27, 0), 245, scale=1.3)
    # The town on the far shore.
    E.grid(260, 60, 6, lambda x, y, r: 1.0 + r.uniform(0, 1.0), E.col("8a8a64", 0.9), at=(0, 150, -0.5), seed=31)
    rnd = random.Random(31)
    TM.forget()
    x = -60.0
    while x < 60:
        for row in (0, 1):
            house, _ = TM.town_house(rnd, 0.6)
            house.location = (x + rnd.uniform(-2, 2) + 4 * row, 130 + 11 * row + rnd.uniform(-3, 3), 1.2 + 1.5 * row)
            house.rotation_euler = (0, 0, rnd.uniform(-0.9, 0.9))
            house.scale = house.scale * rnd.uniform(4.6, 6.0)
        x += rnd.uniform(6.0, 8.5)
    church = TM.building("church", TM.CHURCH * 6.0)
    church.location, church.rotation_euler = (-14, 137, 1.5), (0, 0, 0.3)
    E.fog(70, 0.14, "e8ecf0")
    E.fog(110, 0.3, "e8ecf0")
    page_camera((0.0, -8, 4.5), (0, 36, 4.2), 32)
    render(out, 48, False, PAGE[0] * PAGE_SCALE, PAGE[1] * PAGE_SCALE)


def page_4(out):
    """The treasure: the open chest from above, slanting across the page, on a dark floor."""
    objs = import_glb("tools/comfyui/icons/things/treasure.glb")
    fit(objs, 2.0, yaw=-30)
    E.grid(14, 14, 0.7, lambda x, y, r: r.uniform(0, 0.02), E.col("5a3c22", 0.8), at=(0, 0, -0.01), seed=41)
    world("d8d4cc", 0.5)
    sun(-60, 48, 4.0)
    page_camera((0.6, -2.4, 3.2), (0.05, 0.12, 0.35), 40)
    render(out, 64, False, PAGE[0] * PAGE_SCALE, PAGE[1] * PAGE_SCALE)


def underbody(objs, depth, wood):
    """A keel and bilge under a Tripo hull (they end a little under the waterline): a faceted wedge
    along x under the hull's bottom, narrowing to the stem and the stern, so the hull stands whole on
    the slip."""
    lo, hi = bounds(objs)
    pts = [v.co for o in objs for v in o.data.vertices if v.co.z < lo.z + 0.6]
    xs = [p.x for p in pts]
    x0, x1 = min(xs) + 0.4, max(xs) - 0.6
    half = max(abs(p.y) for p in pts) * 0.95
    bm = bmesh.new()
    n = 8
    rings = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        w = half * math.sin(math.pi * min(1.0, 0.12 + t * 0.88)) ** 0.7
        d = depth * math.sin(math.pi * min(1.0, 0.08 + t * 0.92)) ** 0.5
        z = lo.z + 0.05
        rings.append([bm.verts.new((x, -w, z)), bm.verts.new((x, -w * 0.55, z - d * 0.7)), bm.verts.new((x, 0, z - d)),
                      bm.verts.new((x, w * 0.55, z - d * 0.7)), bm.verts.new((x, w, z))])
    for i in range(n):
        for j in range(4):
            bm.faces.new([rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return B.from_bmesh(bm, "underbody", wood)


def page_6(out):
    """The yard: the galleon bare of sails on the slip, its keel on blocks, shores against its sides,
    a row of piles in front and behind, the bow to the left."""
    E.sky("eceee8", "aab8c4", 0.85)
    sun(-40, 36, 3.6)
    ground = E.col("8a7a5c", 0.95)
    E.grid(200, 160, 5, lambda x, y, r: r.uniform(0, 0.4), ground, at=(0, 60, -0.2), seed=61)
    wood = B.M("wood")
    dark = B.M("wood_dark")
    hull = BB.ship_model("assets/models/ships/tripo/galleon.glb", bare=True, size=17.0, keep_bounds=False)
    body = underbody(hull, 1.6, E.col("5a3c20", 0.7))
    hull.append(body)
    transform(hull, Matrix.Translation(Vector((0, 0, 2.2))))
    transform(hull, Matrix.Rotation(math.radians(200), 4, "Z"))
    transform(hull, Matrix.Translation(Vector((0, 26, 0))))
    # The slipway's timbers and the keel blocks.
    for k in range(9):
        B.box((1.2, 16.0, 0.4), at=(-8 + k * 2.0, 26, 0.2), material=dark, rot=(0, 0, 20 + 90))
    for k in range(6):
        x = -5 + k * 2.0
        B.box((0.9, 1.0, 1.1), at=(x * math.cos(math.radians(200)), 26 + x * math.sin(math.radians(200)), 0.75), material=wood)
    # The shores, leaning in against the hull's sides.
    a = math.radians(200)
    along = Vector((math.cos(a), math.sin(a), 0))
    across = Vector((-math.sin(a), math.cos(a), 0))
    centre = Vector((0, 26, 0))
    for k in range(6):
        t = -4.5 + k * 1.8
        for side in (-1, 1):
            foot = centre + along * t + across * side * 3.4
            head = centre + along * t + across * side * 1.5 + Vector((0, 0, 2.6))
            B.tube([tuple(foot), tuple(head)], 0.14, dark, segs=4)
    # The piles in a row in front and behind.
    for side, offset in ((-1, 5.0), (1, 4.6)):
        for k in range(8):
            t = -8.4 + k * 2.4
            p = centre + along * t + across * side * offset
            h = 3.0 + (k % 3) * 0.5
            B.cyl(0.32, h, at=(p.x, p.y, h / 2), material=dark if k % 2 else wood, segs=6)
    page_camera((7.0, 1.0, 5.0), (0.0, 26, 5.0), 30)
    render(out, 48, False, PAGE[0] * PAGE_SCALE, PAGE[1] * PAGE_SCALE)


PIECES = {
    "quill": piece_quill,
    "rose": piece_rose,
    "gem": lambda out: piece_gem(out, False),
    "gem_lit": lambda out: piece_gem(out, True),
    "rod": piece_rod,
    "sheet": piece_sheet,
}
for _r in range(1, 7):
    PIECES["ring_%d" % _r] = (lambda r: (lambda out: piece_ring(out, r)))(_r)
PIECES.update({"page_3": page_3, "page_4": page_4, "page_6": page_6})


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    wanted = argv[1:] or list(PIECES)
    os.makedirs(out_dir, exist_ok=True)
    for name in wanted:
        reset()
        PIECES[name](os.path.join(out_dir, name + ".png"))
