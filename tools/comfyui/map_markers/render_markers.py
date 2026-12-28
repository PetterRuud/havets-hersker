"""Masters of the chart's markers (PICONS chunk 0, assets/map/picons.png and picons_selected.png; the
route's dots and ring, route_dots.png and route_ring.png), each on a clear background, for
make_sheets.py to fit into the originals' frames.

    Blender -b -P render_markers.py -- OUT_DIR [ID ...]

IDs (all of them when none is given):
    ship_<colour>   a fleet: a Tripo hull from astern, its sails in the colour (frames 0..5)
    flag_<colour>   a harbor: a pennant on a pole in a cairn (frames 6..11)
    dot             the route's bead
    ring_<n>        the route's end, n 0..2: rings of radius 1.5, 2.5 and 3.5 chart pixels
    hull_<kind>     a hull from astern in white, to compare the five (not in the sheets)
Options: hull=galleon (the fleets' hull; the brig, corvette, fluyt and frigate tried too), yaw=DEG (its turn off astern), elev=DEG, size=PX.

The colours are the original's (measured on PICONS: the median and the light of each frame's own
colour), so a nation reads as it did: red, blue, yellow, green, the pirates' black, white.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mm_kit as K  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]
# sRGB. Sails: a little above the original's median sail colour, as the facets' shade darkens them.
SAILS = {
    "red": (214, 44, 38),
    "blue": (66, 98, 214),
    "yellow": (250, 190, 34),
    "green": (82, 162, 46),
    "black": (62, 58, 54),
    "white": (236, 236, 230),
}
# The flags are the original's lighter, purer set (frames 6..11: the yellow lemon, the green bright).
FLAGS = {
    "red": (214, 40, 36),
    "blue": (60, 100, 200),
    "yellow": (238, 222, 24),
    "green": (98, 200, 50),
    "black": (62, 58, 54),
    "white": (236, 236, 232),
}
ORDER = ["red", "blue", "yellow", "green", "black", "white"]
# The route ring: palette 7, 8 and 9 of the original (yellows 255, 230 and 214), radius in chart pixels.
RINGS = [(1.5, (255, 255, 40)), (2.5, (236, 230, 30)), (3.5, (222, 214, 24))]
# The rendered masters' scale for the dot and rings: pixels a chart pixel (the sheet is 4).
FINE = 32


def ship(colour, opts):
    kind = opts.get("hull", "galleon")
    obj = K.import_joined(os.path.join(ROOT, "assets", "models", "ships", "tripo", kind + ".glb"))
    obj.name = kind
    K.recolour(obj, SAILS.get(colour, (236, 236, 230)), (1.0, 1.3, K.WOOD_HUE))
    obj.data.materials.clear()
    obj.data.materials.append(K.vertex_colour_material(kind + "_vc"))
    for p in obj.data.polygons:
        p.use_smooth = False
    # The bow (+x) away from the camera, turned a little so the side shows.
    yaw = math.radians(90.0 + float(opts.get("yaw", 10)))
    obj.data.transform(Matrix.Rotation(yaw, 4, "Z"))
    return [obj], float(opts.get("elev", 16))


def flag(colour, opts):
    rgb = FLAGS[colour]
    cloth = K.flat("cloth", rgb, rough=0.7)
    pole_mat = K.flat("pole", (120, 78, 40), rough=0.6)
    gold = K.flat("gold", (230, 176, 60), rough=0.35, metal=0.6)
    stone = K.flat("stone", (132, 126, 116), rough=0.9)
    h, w, fh = 1.55, 1.3, 0.86
    pole = K.cylinder("pole", 0.055, h, pole_mat, segs=6)
    knob = K.blob("knob", 0.1, gold, seed=2, subdiv=1, jitter=0.05, at=(0, 0, h + 0.05))
    cairn = K.blob("cairn", 0.34, stone, seed=7, subdiv=1, squash=(1.15, 1.0, 0.55), jitter=0.22, at=(0, 0, 0.06))
    # The pennant: flies to -x from the pole's top, a grid of quads waving across y, split into
    # triangles so every fold is a flat facet; it tapers a little and droops at its end.
    cols, rows = 5, 2
    verts, faces = [], []
    for i in range(cols + 1):
        u = i / cols
        x = -w * u
        wave = 0.22 * math.sin(u * math.pi * 1.7 + 0.3) * u ** 0.7
        top = h - 0.04 - 0.1 * u * u
        bot = top - fh * (1.0 - 0.28 * u)
        for j in range(rows + 1):
            v = j / rows
            verts.append((x, wave + 0.03 * math.sin(v * 3.0 + u * 4.0), top + (bot - top) * v))
    for i in range(cols):
        for j in range(rows):
            a = i * (rows + 1) + j
            b = a + rows + 1
            if (i + j) % 2:
                faces += [(a, b, b + 1), (a, b + 1, a + 1)]
            else:
                faces += [(a, b, a + 1), (b, b + 1, a + 1)]
    cloth_obj = K.mesh_object("cloth", verts, faces, cloth)
    objs = [pole, knob, cairn, cloth_obj]
    turn = Matrix.Rotation(math.radians(float(opts.get("yaw", -28))), 4, "Z")
    for o in objs:
        o.data.transform(turn)
    return objs, float(opts.get("elev", 28))


def dot(opts):
    mat = K.flat("bead", (255, 150, 10), rough=0.45)
    bead = K.blob("bead", 1.0, mat, seed=3, subdiv=1, jitter=0.04)
    return [bead]


def ring(n):
    radius, rgb = RINGS[n]
    mat = K.flat("ring", rgb, rough=0.4, metal=0.3)
    # Kept inside the 8 x 8 frame with room for make_sheets.py's dark line: the outer edge at 3.7.
    r = 0.42
    R = min(radius, 3.7 - r)
    return [K.torus("ring", R, r, mat, segs=10 + 4 * n, rsegs=5, phase=0.5)]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    ids = [a for a in argv[1:] if "=" not in a] or (
        ["ship_" + c for c in ORDER] + ["flag_" + c for c in ORDER] + ["dot", "ring_0", "ring_1", "ring_2"])
    os.makedirs(out_dir, exist_ok=True)
    for ident in ids:
        K.reset()
        size = int(opts.get("size", 256))
        if ident.startswith("ring_") or ident == "dot":
            # Fixed scale, seen from straight above: the frame is 8 chart pixels across.
            sc = K.scene(size=8 * FINE, samples=48)
            objs = dot(opts) if ident == "dot" else ring(int(ident[5:]))
            if ident == "dot":
                # The bead is drawn 2 chart pixels across, so its master fills a quarter of the frame.
                objs[0].scale = (1.0, 1.0, 1.0)
            K.sun(bearing=225, height=50, energy=4.0)
            K.camera(objs, elev=90.0 - 1e-3, ortho=8.0 if ident != "dot" else 2.6, centre=(0, 0, 0))
        else:
            sc = K.scene(size=size, samples=64)
            if ident.startswith("hull_"):
                objs, elev = ship("white", dict(opts, hull=ident[5:]))
            elif ident.startswith("ship_"):
                objs, elev = ship(ident[5:], opts)
            elif ident.startswith("flag_"):
                objs, elev = flag(ident[5:], opts)
            else:
                raise SystemExit("unknown id " + ident)
            K.sun(bearing=float(opts.get("sun", 230)), height=float(opts.get("sunel", 45)), energy=4.0)
            K.camera(objs, elev=elev, fill=0.94)
        K.render(os.path.join(out_dir, ident + ".png"))
        print("MASTER", ident)


if __name__ == "__main__":
    main()
