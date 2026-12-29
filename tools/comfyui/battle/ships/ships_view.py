"""The battle's ships of "Grafikk: ny" (issue 13): BSHIPSA0..B4's five hulls (assets/battle/ships_N.png) built in code in the
look of the harbor and the seas (tools/blender/sail_ships.py) and seen as the original's are.

    Blender -b -P tools/comfyui/battle/ships/ships_view.py -- OUT_DIR [hulls=frigate,...] [colours=red,...] [heads=0,3,...]
        [scale=4] [samples=64]

writes OUT_DIR/<hull>_<colour>_<heading>.png (the ship, clear round it) and OUT_DIR/<hull>_shadow_<heading>.png (what it
throws on the water), 79 x 79 of the original's pixels each at `scale`. sheets.py lays them into the sheets.

The camera and every hull's place, size, masts, yards and sails are measured on the original's own frames (HULLS): its five
colours differ in the sails only, so what is hull and what is sail is known for every pixel, and outlines were fitted to both
over all 24 headings (2026-12-29). The original's camera stands 55 degrees up and 23 of the ship's units from it (a hull is
about ten long), so the masts lean out of the picture's middle; the yards are braced with their port ends forward.
Heading 3 is bow up, each next one 15 degrees clockwise.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import sail_ships as Y  # noqa: E402
import town_surfaces as S  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
FRAME, SCALE, SAMPLES = 79, int(opts.get("scale", 4)), int(opts.get("samples", 64))
ELEV, FAR = math.radians(55), 23.0
# From where the original's shadows fall: clockwise from the line of sight, and up.
SUN, SUN_UP = math.radians(45), math.radians(63)

# The sails' cloth in the nations' colours, sRGB.
COLOURS = {"red": (190, 64, 54), "blue": (62, 96, 190), "yellow": (222, 178, 70), "green": (62, 150, 60), "black": (58, 53, 50)}

# px: the original's pixels to a unit; at: where the ship's middle stands in the frame. The hull runs from aft to fore, half as
# broad as beam, its rail amidships with its rise aft and fore. bands: the side's colours from the water up. decks: (from, to
# along the hull 0..1, height in shares of the rail, and a colour of its own); across: the planks lie athwart.
HULLS = {
    "brig": dict(
        px=4.90, at=(38.75, 44.8), brace=15, deck=(156, 104, 58),
        loft=dict(tuck=0.045, full=2.2, knee=0.3, aft=-5.05, fore=2.5, beam=1.2, rail=(0.92, 0.22, 0.18), ports=(-3.6, 0.8, 7, 0.6), bands=(
            (0, (62, 34, 20)), (0.12, (128, 58, 34)), (0.45, (86, 40, 24)), (0.55, (140, 70, 40)), (0.8, (84, 44, 26)), (0.92, (150, 98, 54)))),
        decks=((0.0, 0.2, 0.9), (0.2, 0.8, 0.7), (0.8, 1.0, 0.86))),
    "corvette": dict(
        px=4.90, at=(37.65, 47.65), brace=21, deck=(166, 132, 76), across=True,
        loft=dict(tuck=0.17, full=3.7, stern=0.66, rake=0.3, knee=0, aft=-5.1, fore=3.0, beam=1.16, rail=(0.95, 0.75, 0.12), ports=(-3.6, 0.72, 9, 0.56), bands=(
            (0, (50, 34, 20)), (0.12, (92, 64, 36)), (0.5, (66, 45, 26)), (0.6, (116, 84, 48)), (0.78, (72, 50, 30)), (0.92, (150, 116, 68)))),
        decks=((0.0, 0.16, 0.92), (0.16, 0.87, 0.86), (0.87, 1.0, 0.93))),
    "frigate": dict(
        px=4.90, at=(39.5, 45.5), brace=20, deck=(190, 126, 74),
        loft=dict(tuck=0.12, aft=-5.75, fore=3.15, beam=1.1, rail=(1.05, 0.22, 0.2), ports=(-4.5, 0.66, 11, 0.62), bands=(
            (0, (70, 46, 26)), (0.1, (190, 140, 74)), (0.3, (74, 50, 28)), (0.42, (170, 112, 56)), (0.72, (66, 42, 26)), (0.8, (120, 72, 38)),
            (0.93, (80, 48, 28)))),
        decks=((0.0, 0.3, 0.9), (0.3, 0.76, 0.66), (0.76, 1.0, 0.88))),
    "fluyt": dict(
        px=4.90, at=(38.75, 43.05), brace=10, deck=(130, 86, 48),
        loft=dict(tuck=0.02, full=4.4, stern=0.6, tumble=0.34, rake=0.35, knee=0.3, aft=-5.0, fore=2.55, beam=1.14, rail=(1.33, 0.5, 0.22), ports=(-3.0, 0.95, 5, 0.42), bands=(
            (0, (46, 32, 20)), (0.12, (74, 50, 28)), (0.5, (58, 40, 24)), (0.58, (214, 156, 88)), (0.67, (58, 40, 24)), (0.78, (188, 130, 70)), (0.83, (62, 42, 24)),
            (0.93, (106, 72, 40)))),
        decks=((0.0, 0.2, 0.93), (0.2, 0.34, 0.82), (0.34, 0.82, 0.72), (0.82, 1.0, 0.88))),
    "galleon": dict(
        px=4.90, at=(37.8, 44.9), brace=1, deck=(152, 92, 40), across=True,
        loft=dict(full=2.3, stern=0.62, knee=0, aft=-6.45, fore=3.8, beam=1.2, rail=(1.05, 1.0, 0.2), ports=(-4.4, 0.9, 8, 0.5), bands=(
            (0, (60, 34, 20)), (0.12, (104, 58, 30)), (0.42, (72, 40, 24)), (0.5, (196, 136, 62)), (0.64, (84, 44, 26)), (0.8, (176, 116, 54)), (0.92, (104, 60, 32)))),
        decks=((0.0, 0.11, 1.0, (104, 90, 52)), (0.11, 0.305, 0.94, (112, 56, 34)), (0.305, 0.37, 0.9, (84, 80, 62)), (0.37, 0.49, 0.8, (170, 138, 90)),
               (0.49, 0.765, 0.66), (0.765, 0.865, 0.92, (160, 108, 58)), (0.865, 1.0, 0.8, (132, 78, 44)))),
}


# --- The scene ---------------------------------------------------------------------------------------

S.Net.where = lambda self: self.node("TexCoord").outputs["Object"]     # the grain turns with the ship


def scene(px, at, size=(FRAME, FRAME)):
    """The empty scene and its camera: a frame of `size` of the original's pixels, the point (0, 0, 0) at `at` in it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
    sc.cycles.use_denoising = True
    r.film_transparent = True
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y = size[0] * SCALE, size[1] * SCALE
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.66, 0.78, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.world = w
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    back = Vector((0, -math.cos(ELEV), math.sin(ELEV)))
    cam.location = back * FAR
    cam.rotation_euler = (-back).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_width = 36
    wide = max(size)
    cam.data.angle = 2 * math.atan(wide / px / 2 / FAR)
    cam.data.shift_x, cam.data.shift_y = (size[0] / 2 - at[0]) / wide, (at[1] - size[1] / 2) / wide
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    toward = Vector((math.sin(SUN) * math.cos(SUN_UP), math.cos(SUN) * math.cos(SUN_UP), math.sin(SUN_UP)))
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, math.radians(2.0), (1.0, 0.95, 0.86)
    return sc


def place(u, v, z=0.0, px=4.9, at=(FRAME / 2, FRAME / 2), depth=None):
    """The point that stands at (u, v) in the frame of scene(px, at): the one at height z, or the one as far back as `depth` (its y)."""
    back = Vector((0, -math.cos(ELEV), math.sin(ELEV)))
    ray = Vector(((u - at[0]) / px, 0, 0)) + Vector((0, math.sin(ELEV), math.cos(ELEV))) * ((at[1] - v) / px) - back * FAR
    cam = back * FAR
    return cam + ray * ((z - cam.z) / ray.z if depth is None else (depth - cam.y) / ray.y)


def plane(name, mat, size=80, z=0.0):
    me = bpy.data.meshes.new(name)
    a = size / 2
    me.from_pydata([(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    bpy.context.scene.collection.objects.link(o)
    return o


def holdout():
    m = bpy.data.materials.new("m_holdout")
    m.use_nodes = True
    t = m.node_tree
    t.links.new(t.nodes.new("ShaderNodeHoldout").outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m


# --- The ship's own materials ------------------------------------------------------------------------

def planking(name, colour, wide=0.13, across=False):
    """A deck: planks along the ship (or athwart it) with dark seams, their butts and wear."""
    n = S.Net(name, 0.75, 0.12)
    x, y, _ = n.node("SeparateXYZ", n.where()).outputs[:3]
    if across:
        x, y, wide = y, x, 0.22
    row = n.math("DIVIDE", y, wide)
    own = n.node("TexWhiteNoise", n.node("CombineXYZ", n.math("FLOOR", row), n.math("FLOOR", n.math("ADD", n.math("DIVIDE", x, 1.7), n.math("MULTIPLY", n.math("FLOOR", row), 0.37))), 0.0).outputs[0]).outputs[0]
    c = n.times(S.lin(*colour), n.span(own, 0, 1, 0.78, 1.16))
    c = n.times(c, n.span(n.noise(n.where(), 3.0, 5, 0.7, (5.0, 0.35, 1.0) if across else (0.35, 5.0, 1.0)), 0.3, 0.7, 0.72, 1.2))
    c = n.times(c, n.span(n.noise(n.where(), 0.9, 4), 0.3, 0.7, 0.8, 1.12))
    seam = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", row), 0.5))
    return n.done(n.times(c, n.span(seam, 0.36, 0.48, 1.0, 0.5)))


def materials(kind, sails):
    h = HULLS[kind]
    own = {"deck_%d" % i: planking("m_deck_%d" % i, d[3], across=h.get("across", False)) for i, d in enumerate(h["decks"]) if len(d) > 3}
    return {**own, "linen": Y.canvas((206, 190, 162), 0.3, 0.3), "cloth": Y.canvas(sails, 0.42, 0.55), "flag": Y.canvas(sails, 0.3, 0.2), "hull": Y.timber("m_hull", h["loft"]["bands"], 7.0),
            "spar": Y.plain("m_spar", (112, 76, 44), 0.35, stretch=(1, 1, 0.3)), "rope": Y.plain("m_rope", (58, 46, 34), 0.2),
            "dark": Y.plain("m_dark", (20, 16, 13), 0.1), "lid": Y.plain("m_lid", (128, 74, 40), 0.3), "gilt": Y.plain("m_gilt", (186, 140, 66), 0.3, 0.45, 0.4),
            "panel": Y.plain("m_panel", (104, 64, 36), 0.4), "deck": planking("m_deck", h["deck"], across=h.get("across", False)), "pane": Y.plain("m_pane", (60, 78, 104), 0.3, 0.1, 0.8),
            "wood": Y.plain("m_wood", (138, 88, 48), 0.4), "iron": Y.plain("m_iron", (34, 33, 34), 0.2, 0.5, 0.4), "box": Y.plain("m_box", (120, 76, 42), 0.35)}


# --- Decks -------------------------------------------------------------------------------------------

def decks(r, h, skin, rail):
    """The stepped decks inside the rail, with their bulkheads."""
    r.by.pop("deck", None)
    inside = lambda k, share: (lambda p: (p.x, max(0.02, p.y * 0.97), p.z))(skin(k, share * rail(k)))  # noqa: E731
    for i, (a, b, share, *own) in enumerate(h["decks"]):
        verts, n = [], 24
        for j in range(n + 1):
            x, y, z = inside(a + (b - a) * j / n, share)
            verts += [(x, y, z), (x, -y, z)]
        r.add("deck_%d" % i if own else "deck", verts, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n)])
        if i:
            low, high = sorted((share, h["decks"][i - 1][2]))
            x, y, z0 = inside(a, low)
            x, y, z1 = inside(a, high)
            r.add("panel", [(x, y, z0), (x, -y, z0), (x, -y, z1), (x, y, z1)], [(0, 1, 2, 3)])
            r.tube("wood", [(x, y, z1 + 0.02), (x, -y, z1 + 0.02)], 0.035, 6)
            for s in np.linspace(-0.8, 0.8, 7):
                r.tube("wood", [(x, y * s, z1), (x, y * s, z1 + 0.24)], 0.018, 5)
            r.tube("wood", [(x, y * 0.9, z1 + 0.25), (x, -y * 0.9, z1 + 0.25)], 0.024, 5)


def hatch(r, x, z, a=0.5, b=0.55):
    r.box("box", (x, 0, z + 0.04), (a, b, 0.09))
    r.box("dark", (x, 0, z + 0.075), (a - 0.1, b - 0.1, 0.05))
    for k in np.linspace(-0.5, 0.5, 6):
        r.box("wood", (x + k * (a - 0.1), 0, z + 0.1), (0.02, b - 0.08, 0.02))
        r.box("wood", (x, k * (b - 0.1), z + 0.1), (a - 0.08, 0.02, 0.02))


def boat(r, x, z, long=1.5, y=0.0):
    n, m = 14, 8
    verts = []
    for i in range(n + 1):
        k = i / n
        half = 0.27 * (1 - abs(2 * k - 1) ** 2.6) ** 0.7 + 0.004
        for j in range(m + 1):
            a = math.pi * j / m
            verts.append((x + long * (k - 0.5), y + half * math.cos(a), z + 0.3 - 0.24 * math.sin(a) + 0.07 * (2 * k - 1) ** 2))
    r.add("lid", verts, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)])
    for k in (-0.25, 0.0, 0.25):
        r.box("wood", (x + long * k, y, z + 0.27), (0.09, 0.44, 0.02))
    for k in (-0.3, 0.3):
        r.box("box", (x + long * k, y, z + 0.03), (0.08, 0.7, 0.07))


def level(h, k):
    return next(d[2] for d in h["decks"] if d[0] <= k <= d[1])


def on_deck(h, rail, x):
    """The deck's height at x."""
    k = (x - h["loft"]["aft"]) / (h["loft"]["fore"] - h["loft"]["aft"])
    return level(h, k) * rail(k)


def guns(r, skin, rail, h, xs):
    spec = h["loft"]
    for x in xs:
        k = (x - spec["aft"]) / (spec["fore"] - spec["aft"])
        p = skin(k, level(h, k) * rail(k))
        for s in (1, -1):
            r.box("lid", (p.x, s * (p.y - 0.34), p.z + 0.06), (0.15, 0.3, 0.1))
            r.tube("iron", [(p.x, s * (p.y - 0.5), p.z + 0.14), (p.x, s * (p.y - 0.06), p.z + 0.15)], [0.06, 0.04], 8)


# --- Rigs --------------------------------------------------------------------------------------------

def jib(r, head, tack, clew, lee=-0.12):
    r.rope(head, tack, 0.013)
    r.fore_and_aft(Vector(head).lerp(Vector(tack), 0.02), Vector(tack).lerp(Vector(head), 0.03), (clew[0], lee * 1.6, clew[2]), (0, lee * 1.2, 0))


def frigate(r, h, skin, rail):
    b = h["brace"]
    r.square_mast((1.7, 0, 0.7), (1.62, 0, 8.75), (4.05, 6.6), ((3.75, 1.98, 1.72, 2.12), (5.45, 1.62), (7.05, 1.18), (8.2, 0.66)), b, 1.0, 1.1, belly=0.26)
    r.square_mast((-1.4, 0, 0.7), (-1.52, 0, 9.1), (4.25, 7.0), ((3.95, 2.2, 1.76, 2.5), (5.8, 1.84), (7.4, 1.42), (8.55, 0.8)), b, 1.02, 1.1, belly=0.26)
    r.square_mast((-4.45, 0, 0.9), (-4.52, 0, 6.7), (3.6, 5.2), ((5.15, 0.95, 4.0, 1.25), (6.1, 0.55)), b, 0.8, 1.25, 0.1, belly=0.26)
    # The mizzen's gaff sail, its boom swung out.
    a, c = Vector((-5.5, -0.9, 4.62)), Vector((-5.75, -1.25, 2.1))
    r.tube("spar", [(-4.52, 0, 4.45), a], [0.035, 0.02], 7)
    r.tube("spar", [(-4.5, 0, 1.9), c], [0.045, 0.025], 7)
    r.fore_and_aft(((-4.58, 0, 4.42), a), (-4.56, 0, 1.98), c + Vector((0.08, 0, 0.06)), (0.05, -0.22, 0))
    r.tube("spar", [(3.0, 0, 1.12), (5.3, 0, 2.35), (7.3, 0, 3.3)], [0.1, 0.06, 0.025], 9)
    jib(r, (1.75, 0, 7.6), (7.2, 0, 3.28), (5.3, 0, 2.85))
    jib(r, (1.75, 0, 6.2), (5.35, 0, 2.55), (3.7, 0, 1.95))
    r.rope((1.72, 0, 8.5), (7.3, 0, 3.3), 0.011)
    r.rope((-1.45, 0, 8.6), (1.65, 0, 6.0), 0.011)
    r.rope((-1.45, 0, 6.6), (1.7, 0, 1.3), 0.012)
    r.rope((-4.5, 0, 6.2), (-1.5, 0, 4.0), 0.011)
    for x, z in ((1.62, 8.75), (-1.52, 9.1), (-4.52, 6.7)):
        Y.pennant(r, (x, 0, z - 0.02), 0.75, int(z * 10), 205)
    for x in (-3.4, -0.4, 0.55):
        hatch(r, x, on_deck(h, rail, x))
    boat(r, -0.55 + 0.9, 0.74, 1.35)
    guns(r, skin, rail, h, (-5.0, -4.2, -2.6, -1.9, -0.7, 0.1, 0.9, 2.4))
    r.tube("wood", [(-2.75, 0, 0.7), (-2.75, 0, 1.0), (-2.75, 0, 1.08)], [0.13, 0.11, 0.17], 12)       # the capstan
    r.box("box", (-3.95, 0, 1.24), (0.1, 0.34, 0.3))


def brig(r, h, skin, rail):
    b = h["brace"]
    r.square_mast((0.84, 0, 0.6), (0.84, 0, 8.5), (3.9, 6.3), ((2.6, 1.42, 1.29, 1.5), (4.0, 1.34), (5.3, 1.24), (6.6, 0.92), (7.7, 0.58)), b, 1.05, 0.95, 0.12, belly=0.24)
    r.square_mast((-2.65, 0, 0.6), (-2.65, 0, 8.95), (3.7, 6.3), ((2.45, 1.3, 1.1, 1.36), (3.8, 1.27), (5.1, 1.23), (6.5, 0.86), (7.82, 0.46)), b, 1.1, 1.0, 0.12, belly=0.24)
    # The main's gaff sail, swung out to port.
    a, c = Vector((-4.2, 1.52, 5.16)), Vector((-4.2, 1.28, 1.2))
    r.tube("spar", [(-2.7, 0, 2.95), a], [0.035, 0.02], 7)
    r.tube("spar", [(-2.7, 0, 1.25), c], [0.045, 0.025], 7)
    r.fore_and_aft(((-2.74, 0.02, 2.9), a), (-2.74, 0.02, 1.36), c + Vector((0.06, 0, 0.06)), (-0.2, -0.16, 0))
    r.tube("spar", [(2.7, 0, 0.95), (4.4, 0, 1.6), (6.25, 0, 2.35)], [0.09, 0.06, 0.022], 9)
    jib(r, (0.95, 0, 6.75), (6.1, 0, 2.3), (3.9, 0, 2.0))
    jib(r, (0.95, 0, 5.2), (4.4, 0, 1.7), (2.5, 0, 1.55))
    jib(r, (-2.45, 0, 6.65), (0.4, 0, 3.55), (-2.1, 0, 3.5), -0.06)
    jib(r, (-2.5, 0, 5.05), (0.75, 0, 2.15), (-1.3, 0, 1.75), -0.06)
    r.rope((0.84, 0, 8.3), (6.2, 0, 2.35), 0.011)
    r.rope((-2.65, 0, 8.6), (0.84, 0, 6.3), 0.011)
    for x in (-3.9, -1.5, -0.3, 1.7):
        hatch(r, x, on_deck(h, rail, x), 0.44, 0.5)
    guns(r, skin, rail, h, (-3.3, -2.0, -1.2, -0.4, 0.4, 1.3))
    r.box("box", (-0.9, 0.45, on_deck(h, rail, -0.9) + 0.12), (0.34, 0.24, 0.22))


def loose(r, x, truck, sails, brace, deck, thick=0.12):
    """A mast whose sails hang apart from each other: (the foot's height, half its breadth, the yard's height, half its length)."""
    at = r.mast((x, 0, deck), (x, 0, truck), thick)
    b = math.radians(brace)
    ahead, port = Vector((math.cos(b), -math.sin(b), 0)), Vector((math.sin(b), math.cos(b), 0))
    for low, broad, high, half in sails:
        p, s = r.yard(at(high) + ahead * (thick + 0.04), half * 1.04, brace, 0.028 + half * 0.017)
        foot = [at(low) + ahead * 0.22 + port * (broad * k) for k in (1, -1)]
        drop = Vector((0, 0, 0.05))
        r.square([p.lerp(s, 0.03) - drop, s.lerp(p, 0.03) - drop], foot, ahead * (0.24 * half), roach=0.13)
        for q in (p, s):
            r.rope(q, at(min(truck - 0.1, high + 0.6 * half)), 0.009 * r.thin)
        for q in foot:
            r.rope(q, (x - 1.6, math.copysign(0.95, q.y), deck + 0.25), 0.008 * r.thin, 0.08)
    r.top(at(sails[0][2] + 0.3), 0.3)
    for side in (1, -1):
        r.shrouds([(x + 0.1 - 0.2 * k, side * 1.02, deck + 0.2) for k in range(5)], at(sails[0][2] + 0.25), 13)
        r.shrouds([at(sails[0][2] + 0.3) + Vector((0.08 - 0.09 * k, side * 0.28, 0.03)) for k in range(3)], at(sails[-1][2]), 11, 0.009)
    return at


def striped(r, a, b, thick=0.075, parts=9):
    """A sail furled along its yard: the nation's cloth and white linen by turns."""
    a, b = Vector(a), Vector(b)
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.02, 0.042, 0.02], 8)
    for i in range(parts):
        p, q = a.lerp(b, (i + 0.03) / parts), a.lerp(b, (i + 0.97) / parts)
        fat = [thick * (0.55 + 0.45 * math.sin(math.pi * (i + k) / parts)) for k in (0.04, 0.5, 0.96)]
        r.tube("cloth" if i % 2 == 0 else "linen", [p, p.lerp(q, 0.5), q], fat, 9)


def corvette(r, h, skin, rail):
    b = h["brace"]
    loose(r, -1.52, 10.0, ((2.27, 2.03, 4.7, 1.6), (5.15, 1.5, 7.7, 0.74)), b, 0.8, 0.12)
    loose(r, 2.3, 8.4, ((2.6, 1.87, 4.35, 1.38), (4.75, 1.36, 7.35, 0.8)), b, 0.8, 0.11)
    r.mast((-4.4, 0, 1.0), (-4.4, 0, 6.7), 0.1)
    r.tube("spar", [(-4.0, 0.1, 1.7), (-4.75, 0.1, 4.3)], [0.03, 0.02], 7)
    r.furled((-4.03, 0.1, 1.85), (-4.7, 0.1, 4.1), 0.12, 7)
    for s in (1, -1):
        r.shrouds([(-4.3 - 0.16 * k, s * 0.72, 1.5) for k in range(3)], (-4.4, 0, 5.0), 10)
    r.tube("spar", [(2.7, 0, 1.15), (4.6, 0, 1.75), (6.7, 0, 2.5)], [0.09, 0.055, 0.02], 9)
    striped(r, (5.1, -1.42, 2.05), (5.16, 1.5, 2.0), 0.06)
    for a, c in (((2.3, 0, 7.4), (6.6, 0, 2.45)), ((2.3, 0, 4.3), (5.1, 0, 1.95)), ((-1.52, 0, 8.4), (2.3, 0, 4.4)), ((-1.52, 0, 4.4), (2.2, 0, 1.2)),
                 ((-4.4, 0, 6.0), (-1.52, 0, 4.2)), ((5.1, -1.4, 2.05), (6.6, 0, 2.45)), ((5.16, 1.45, 2.0), (6.6, 0, 2.45))):
        r.rope(a, c, 0.011)
    Y.pennant(r, (2.3, 0, 8.25), 0.8, 80, 205)
    hatch(r, -2.45, on_deck(h, rail, -2.45), 0.55, 0.6)
    for x in (-3.4, -0.7, 0.5, 1.5):
        z = on_deck(h, rail, x)
        half = skin((x - h["loft"]["aft"]) / (h["loft"]["fore"] - h["loft"]["aft"]), z).y * 0.95
        r.box("wood", (x, 0, z + 0.03), (0.07, 2 * half, 0.06))
    r.box("panel", (-5.42, 0, 0.75), (0.16, 0.09, 1.7))
    r.tube("spar", [(-5.5, 0, 1.55), (-5.35, 0, 2.05)], [0.05, 0.03], 7)


def fluyt(r, h, skin, rail):
    b = h["brace"]
    r.square_mast((-1.7, 0, 1.0), (-1.7, 0, 8.7), (4.0, 6.1), ((3.9, 1.88, 2.06, 2.05), (5.85, 1.68), (7.75, 0.95)), b, 0.85, 1.35, 0.13, belly=0.26, basket=True)
    r.square_mast((1.22, 0, 1.0), (1.22, 0, 7.75), (3.7, 5.3), ((3.65, 1.72, 2.31, 1.87), (5.2, 1.48), (6.65, 0.9)), b, 0.85, 1.35, 0.12, belly=0.26, basket=True)
    r.square_mast((-3.95, 0, 1.2), (-3.95, 0, 6.3), (3.7, 5.1), ((3.85, 0.74, 2.35, 0.8), (5.36, 0.62)), b, 0.7, 1.6, 0.09, belly=0.24)
    r.tube("spar", [(-3.9, 0, 3.6), (-4.4, -0.9, 4.65)], [0.03, 0.02], 7)
    r.fore_and_aft((-4.4, -0.88, 4.6), (-3.98, -0.02, 2.05), (-4.25, -0.95, 2.1), (-0.12, -0.05, 0))
    r.tube("spar", [(2.3, 0, 1.35), (3.9, 0, 2.35), (4.95, 0, 2.95)], [0.1, 0.07, 0.04], 9)
    port = Vector((math.sin(math.radians(b)), math.cos(math.radians(b)), 0))
    p, s = r.yard((3.86, 0, 2.95), 1.08, b, 0.035)                           # the spritsail, and the topsail on its own little mast
    r.square([p, s], [Vector((3.95, 0, 1.25)) + port * 0.94, Vector((3.95, 0, 1.25)) - port * 0.94], (0.22, 0, 0), roach=0.1)
    r.tube("spar", [(4.75, 0, 2.75), (4.75, 0, 5.0)], [0.055, 0.025], 8)
    p, s = r.yard((4.82, 0, 4.32), 0.56, b, 0.03)
    r.square([p, s], [Vector((4.85, 0, 2.7)) + port * 1.16, Vector((4.85, 0, 2.7)) - port * 1.16], (0.2, 0, 0), roach=0.12)
    for a, c in (((1.22, 0, 7.0), (4.75, 0, 4.4)), ((1.22, 0, 4.0), (4.2, 0, 2.5)), ((-1.7, 0, 8.0), (1.22, 0, 5.4)), ((-1.7, 0, 4.2), (1.15, 0, 1.5)), ((-3.95, 0, 5.6), (-1.7, 0, 4.0))):
        r.rope(a, c, 0.012)
    for x, z, long in ((-1.7, 8.6, 0.8), (1.22, 7.65, 0.6), (-3.95, 6.2, 0.55), (4.75, 4.92, 0.5)):
        Y.pennant(r, (x, 0, z), long, int(z * 10), 200)
    for x in (-2.6, -0.75, 0.35):
        hatch(r, x, on_deck(h, rail, x), 0.46, 0.5)
    r.box("box", (-3.2, 0, on_deck(h, rail, -3.2) + 0.13), (0.3, 0.42, 0.24))
    r.tube("wood", [(2.1, 0, 1.1), (2.1, 0, 1.45)], [0.1, 0.13], 10)
    r.box("panel", (-5.2, 0, 0.7), (0.16, 0.09, 1.7))


def galleon(r, h, skin, rail):
    b = h["brace"]
    r.square_mast((-1.3, 0, 0.7), (-1.3, 0, 9.8), (4.1, 6.9), ((3.75, 1.98, 1.6, 2.3), (5.95, 1.62), (7.75, 1.0), (9.25, 0.44)), b, 1.12, 1.1, 0.15, belly=0.27, basket=True)
    r.square_mast((2.08, 0, 0.9), (2.08, 0, 8.4), (3.8, 6.0), ((3.4, 1.85, 1.7, 2.16), (5.1, 1.5), (6.55, 0.95), (7.75, 0.48)), b, 0.95, 1.2, 0.13, belly=0.27, basket=True)
    # The mizzen's lateen sail on its long yard, and the last mast with its own rolled up.
    r.mast((-3.7, 0, 1.4), (-3.7, 0, 7.4), 0.1)
    r.top((-3.7, 0, 5.3), 0.24, True)
    low, high = Vector((-3.47, 1.9, 2.2)), Vector((-3.32, -1.42, 6.75))
    r.tube("spar", [low, low.lerp(high, 0.5), high], [0.03, 0.055, 0.022], 8)
    r.fore_and_aft(high.lerp(low, 0.03), low.lerp(high, 0.02), (-3.6, -1.6, 2.2), (0.3, 0, 0))
    r.mast((-5.6, 0, 1.8), (-5.6, 0, 6.6), 0.085)
    striped(r, (-5.62, 1.12, 2.6), (-5.58, -1.25, 5.4), 0.075, 11)
    for x, foot, top in ((-3.7, 1.95, 5.2), (-5.6, 2.3, 4.9)):
        for s in (1, -1):
            r.shrouds([(x + 0.1 - 0.18 * k, s * 0.82, foot) for k in range(4)], (x, 0, top), 11)
    # The beak: rails run together under the bowsprit, with a grating between them.
    tip = Vector((6.35, 0, 1.75))
    for s in (1, -1):
        for z in (0.0, -0.3):
            p = skin(0.93, rail(0.93) + z)
            r.tube("gilt", [(p.x, s * p.y, p.z), ((p.x + tip.x) / 2, s * p.y * 0.42, p.z + 0.1 + z * 0.3), (tip.x, 0.03 * s, tip.z + z * 0.5)], [0.05, 0.04, 0.03], 7)
    for k in np.linspace(0.15, 0.8, 7):
        p = skin(0.93, rail(0.93))
        x, half = p.x + (tip.x - p.x) * k, p.y * (1 - k) ** 1.3
        r.box("wood", (x, 0, p.z + 0.06 + 0.25 * k), (0.07, 2 * half, 0.03))
    r.tube("spar", [(3.0, 0, 1.3), (5.4, 0, 1.75), (7.6, 0, 2.35)], [0.11, 0.075, 0.03], 9)
    striped(r, (6.0, -0.98, 2.3), (7.62, 1.15, 1.98), 0.08, 9)
    for a, c in (((2.08, 0, 7.6), (7.5, 0, 2.3)), ((2.08, 0, 4.0), (5.6, 0, 1.8)), ((-1.3, 0, 8.6), (2.08, 0, 6.0)), ((-1.3, 0, 4.4), (1.9, 0, 1.4)),
                 ((-3.7, 0, 6.6), (-1.3, 0, 4.2)), ((-5.6, 0, 5.8), (-3.7, 0, 5.2))):
        r.rope(a, c, 0.012)
    for x in (-0.35, 0.75):
        hatch(r, x, on_deck(h, rail, x), 0.5, 0.6)
    guns(r, skin, rail, h, (-0.8, 0.2, 1.0))
    r.box("panel", (-6.6, 0, 0.8), (0.18, 0.1, 1.8))


RIGS = {"brig": brig, "corvette": corvette, "frigate": frigate, "fluyt": fluyt, "galleon": galleon}


# --- The water round the hull ------------------------------------------------------------------------

class Water:
    """White water: a picture of how much of it there is, over x0..x1 along the ship and half to each side of it."""

    def __init__(self, x0, x1, half, seed=3, res=48):
        self.x0, self.x1, self.half = x0, x1, half
        self.wide, self.tall = int((x1 - x0) * res), int(2 * half * res)
        self.x = np.linspace(x0, x1, self.wide)[None, :]
        self.y = np.linspace(-half, half, self.tall)[:, None]
        self.rng = np.random.default_rng(seed)

    def noise(self, cx, cy, octaves=4):
        wide, tall = self.wide, self.tall
        out, amp, total = np.zeros((tall, wide)), 1.0, 0.0
        for _ in range(octaves):
            gx, gy = max(2, int((self.x1 - self.x0) / cx) + 2), max(2, int(2 * self.half / cy) + 2)
            g = self.rng.normal(size=(gy, gx))
            u, v = np.linspace(0, gx - 1.001, wide), np.linspace(0, gy - 1.001, tall)
            iu, iv = u.astype(int), v.astype(int)
            fu, fv = u - iu, (v - iv)[:, None]
            fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
            a = g[iv][:, iu] * (1 - fu) + g[iv][:, iu + 1] * fu
            b = g[iv + 1][:, iu] * (1 - fu) + g[iv + 1][:, iu + 1] * fu
            out += amp * (a * (1 - fv) + b * fv)
            total += amp * amp
            amp, cx, cy = amp * 0.6, cx / 2.1, cy / 2.1
        return out / math.sqrt(total)

    def lay(self, a, colour=(0.8, 0.88, 0.94)):
        """The object it is seen as, flat on the sea."""
        x0, x1, half = self.x0, self.x1, self.half
        im = bpy.data.images.new("foam", self.wide, self.tall, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        px = np.ones((self.tall, self.wide, 4), np.float32)
        px[..., :3] = a[..., None]
        im.pixels.foreach_set(px.ravel())
        im.update()
        m = bpy.data.materials.new("m_foam")
        m.use_nodes = True
        t = m.node_tree
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image = im
        white, clear, mix = t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeMixShader")
        white.inputs[0].default_value = (*colour, 1)
        t.links.new(tex.outputs[0], mix.inputs[0])
        t.links.new(clear.outputs[0], mix.inputs[1])
        t.links.new(white.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs["Surface"])
        me = bpy.data.meshes.new("foam")
        me.from_pydata([(x0, -half, 0.004), (x1, -half, 0.004), (x1, half, 0.004), (x0, half, 0.004)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[i].uv = c
        me.materials.append(m)
        o = bpy.data.objects.new("foam", me)
        o.visible_shadow = False
        bpy.context.scene.collection.objects.link(o)
        return o


def foam(h, skin):
    """White water where the hull cuts the sea: along the waterline, off the bow and behind the stern."""
    spec = h["loft"]
    w = Water(spec["aft"] - 4.2, spec["fore"] + 1.6, 3.0)
    x = w.x
    line = np.array([(lambda p: (p.x, p.y))(skin(k, 0.02)) for k in np.linspace(0, 1, 120)])
    # How far from the hull at the water.
    d = np.full((w.tall, w.wide), 9.0, np.float32)
    ay = np.abs(w.y)
    for px, py in line:
        inside = np.maximum(ay - py, 0)
        d = np.minimum(d, np.hypot(x - px, inside))
    bow, stern = line[-1][0], line[0][0]
    n1, n2 = w.noise(0.7, 0.35), w.noise(1.1, 0.16)
    along = np.clip((x - stern) / (bow - stern), 0, 1)
    edge = np.exp(-(d / (0.16 + 0.1 * along)) ** 2) * np.clip(0.75 + 0.5 * n1, 0, 1)
    side = np.exp(-((d - 0.25) / 0.3) ** 2) * np.clip(n2 * 1.2 - 0.1, 0, 1) * np.where(x < bow, 1, 0)
    # The bow's wave, falling back along the sides.
    back = np.clip(bow - x, 0, 99)
    crest = np.exp(-((ay - 0.1 - 0.62 * back ** 0.62) / (0.09 + 0.03 * back)) ** 2) * np.exp(-back / 2.4) * (x < bow + 0.05) * np.clip(0.8 + 0.5 * n1, 0, 1)
    # The wake.
    aft = np.clip(stern - x, 0, 99)
    spread = line[2][1] * 0.75 + 0.13 * aft
    wake = (x < stern) * np.exp(-(ay / spread) ** 4) * np.exp(-aft / 1.5) * np.clip(0.2 + 0.7 * n2, 0, 1)
    a = np.clip(edge * 0.9 + side * 0.8 + crest * 0.8 + wake * 0.75, 0, 1) * np.where(d <= 0.0, 0.0, 1.0)
    return w.lay(a * np.clip((x - w.x0) / 0.8, 0, 1))


# --- Rendering ---------------------------------------------------------------------------------------

def shoot(sc, path, samples):
    sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def catcher():
    """The sea: `cut` hides what is under it from the camera, `water` takes the shadows in a render of its own."""
    cut = plane("cut", holdout())
    cut.visible_shadow = False
    for a in ("visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(cut, a, False)
    water = plane("water", None)
    water.is_shadow_catcher = True
    return cut, water


def main():
    os.makedirs(OUT, exist_ok=True)
    heads = [int(v) for v in opts["heads"].split(",")] if "heads" in opts else range(24)
    colours = opts.get("colours", ",".join(COLOURS)).split(",")
    for kind in opts.get("hulls", ",".join(HULLS)).split(","):
        h = HULLS[kind]
        sc = scene(h["px"], h["at"])
        r = Y.Rig(7, 1.35)
        skin, rail = Y.loft(r, h["loft"])
        decks(r, h, skin, rail)
        RIGS[kind](r, h, skin, rail)
        first = materials(kind, COLOURS[colours[0]])
        parts = r.done(first, Matrix.Identity(4), {"cloth": "cloth", "flag": "cloth", "hull": "side"})
        white = foam(h, skin)
        for o in parts + [white]:
            o.rotation_mode = "XYZ"
        cloths = {c: Y.canvas(COLOURS[c], 0.42, 0.55) for c in colours}
        cut, water = catcher()
        for head in heads:
            for o in parts + [white]:
                o.rotation_euler = (0, 0, math.radians(135 - 15 * head))
            water.hide_render, cut.hide_render, white.hide_render = False, True, True
            for o in parts:
                o.visible_camera = False
            shoot(sc, os.path.join(OUT, "%s_shadow_%02d.png" % (kind, head)), 24)
            water.hide_render, cut.hide_render, white.hide_render = True, False, False
            for o in parts:
                o.visible_camera = True
            for c in colours:
                for o in parts:
                    if o.name.split(".")[0] in ("cloth", "flag"):
                        o.data.materials[0] = cloths[c]
                shoot(sc, os.path.join(OUT, "%s_%s_%02d.png" % (kind, c, head)), SAMPLES)
        print("RENDERED", kind, flush=True)


if __name__ == "__main__":
    main()
