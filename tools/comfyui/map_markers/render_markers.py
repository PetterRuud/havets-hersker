"""Masters of the chart's markers (PICONS chunk 0, assets/map/picons.png and picons_selected.png; the
route's dots and ring, route_dots.png and route_ring.png), each on a clear background, for
make_sheets.py to fit into the originals' frames.

    Blender -b -P render_markers.py -- OUT_DIR [ID ...]

IDs (all of them when none is given):
    ship_<colour>   a fleet: a ship from right ahead, her sails in the colour (frames 0..5)
    flag_<colour>   a harbor: a pennant on a pole in a cairn (frames 6..11)
    dot             the route's bead
    ring_<n>        the route's end, n 0..2: rings of radius 1.5, 2.5 and 3.5 chart pixels
Options: elev=DEG, size=PX, and for the flags yaw=DEG.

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


def sail(name, z0, z1, foot, head, cloth, belly=3.6, nx=6, nz=4):
    """A square sail filled towards us, from z1 at its yard to z0 at its foot, foot and head wide: broad and round as
    the original's, its lower edge cut up in a bow, creased into triangles."""
    verts, faces = [], []
    for j in range(nz + 1):
        v = j / nz
        w = head + (foot - head) * v + 0.9 * math.sin(math.pi * v)
        for i in range(nx + 1):
            u = i / nx
            round_ = math.sin(math.pi * (0.06 + 0.88 * u)) * math.sin(math.pi * (0.12 + 0.72 * v))
            verts.append((w * (u - 0.5), -belly * round_, z1 + (z0 - z1) * v + 0.55 * v * v * math.sin(math.pi * u)))
    for j in range(nz):
        for i in range(nx):
            a, b = j * (nx + 1) + i, (j + 1) * (nx + 1) + i
            faces += [(a, a + 1, b + 1), (a, b + 1, b)] if (i < nx / 2) == (j % 2 == 0) else [(a, a + 1, b), (a + 1, b + 1, b)]
    return K.mesh_object(name, verts, faces, cloth)


# The bow from the water up: half its breadth, and how far the stem has come forward.
BOW = [(0.0, 2.1, 0.6), (1.1, 3.1, 1.1), (2.3, 3.5, 1.7), (3.4, 3.65, 2.3), (4.5, 3.75, 3.0)]
SHEER = 1.1


def bow_at(z):
    """The bow's outline z over the water, from the stem aft along the right side; the planks rise to the stem."""
    for (z0, b0, s0), (z1, b1, s1) in zip(BOW, BOW[1:]):
        if z <= z1:
            break
    k = (z - z0) / (z1 - z0)
    half, stem = b0 + (b1 - b0) * k, s0 + (s1 - s0) * k
    rise = SHEER * z / BOW[-1][0]
    return [(0.0, -stem, z + rise), (0.5 * half, 2.0 - stem, z + 0.55 * rise), (0.88 * half, 4.6 - stem, z + 0.15 * rise), (half, 7.5, z)]


def bow_band(name, levels, mats, out=0.0):
    """The bow's two sides between the levels, out of the hull by out, in the two materials: the right one lies in the shade."""
    verts, faces = [], []
    for z in levels:
        ring = bow_at(z)
        verts += [(-x - out, y - out, h) for x, y, h in reversed(ring[1:])] + [(0, ring[0][1] - 1.4 * out, ring[0][2])] + [(x + out, y - out, h) for x, y, h in ring[1:]]
    n = 7
    for j in range(len(levels) - 1):
        for i in range(n - 1):
            a = j * n + i
            faces += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)] if i < n // 2 else [(a, a + 1, a + n), (a + 1, a + n + 1, a + n)]
    o = K.mesh_object(name, verts, faces, mats[0])
    o.data.materials.append(mats[1])
    for p in o.data.polygons:
        p.material_index = int(p.center.x > 0)
    return o


def ship(colour, opts):
    """A fleet as the original draws it, in its pixels (9 wide, 15 high): a ship that comes straight at us, two sails
    that fill the frame, under them the bow with its dark stem and the bowsprit before the sail, and the wave
    she throws up to both sides, lit from the left."""
    rgb = SAILS[colour]
    cloth = K.flat("cloth", rgb, rough=0.8)
    wood, light = [[K.flat(n, c, rough=0.6) for c in pair] for n, pair in (("wood", ((176, 116, 60), (128, 74, 36))), ("light", ((222, 176, 106), (170, 118, 62))))]
    dark = K.flat("dark", (36, 24, 16), rough=0.8)
    top, foam = K.flat("top", (120, 70, 32), rough=0.7), K.flat("foam", (236, 242, 244), rough=0.6)
    objs = [sail("course", 4.7, 9.5, 8.9, 7.8, cloth), sail("topsail", 9.9, 14.2, 7.0, 5.6, cloth)]
    for z, half in ((9.65, 4.3), (14.3, 3.0)):
        yard = K.cylinder("yard", 0.24, 2 * half, dark, segs=6, at=(0, 0, -half))
        yard.data.transform(Matrix.Translation((0, 0.2, z)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
        objs.append(yard)
    objs += [K.cylinder("mast", 0.34, 13.2, dark, segs=6, at=(0, 0.7, 2.0)), K.cylinder("top", 2.1, 0.9, top, segs=10, at=(0, 0.9, 9.5), r2=2.5)]
    objs += [bow_band("hull", [z for z, _b, _s in BOW], wood), bow_band("rail", [4.0, 4.5], light, 0.16), bow_band("wale", [2.1, 2.5], light, 0.1)]
    stem = [Vector(bow_at(z)[0]) + Vector((0, -0.1, 0)) for z, _b, _s in BOW]
    objs += [beam("stem", a, b, 0.4, 0.4, dark) for a, b in zip(stem, stem[1:])]
    objs.append(beam("bowsprit", stem[-1] + Vector((0, 0.4, -0.5)), stem[-1] + Vector((0, -5.5, 2.4)), 0.42, 0.26, dark))
    for side in (-1, 1):
        ring = [(0.3, -1.0, 0.25), (1.2, -0.8, 0.6), (2.2, 0.0, 0.8), (3.1, 1.2, 0.6), (3.8, 2.4, 0.05)]
        verts = [(side * x, y - 0.5, -0.35) for x, y, _z in ring] + [(side * x, y, z) for x, y, z in ring]
        n = len(ring)
        objs.append(K.mesh_object("wave", verts, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], foam))
    return objs, float(opts.get("elev", 7))


def beam(name, a, b, r, r2, mat):
    """A six-sided spar from a to b."""
    d = b - a
    o = K.cylinder(name, r, d.length, mat, segs=6, r2=r2)
    o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return o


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
            if ident.startswith("ship_"):
                objs, elev = ship(ident[5:], opts)
            elif ident.startswith("flag_"):
                objs, elev = flag(ident[5:], opts)
            else:
                raise SystemExit("unknown id " + ident)
            fleet = ident.startswith("ship_")
            K.sun(bearing=250.0 if fleet else 230.0, height=30.0 if fleet else 45.0, energy=4.0)
            K.camera(objs, elev=elev, fill=0.94)
        K.render(os.path.join(out_dir, ident + ".png"))
        print("MASTER", ident)


if __name__ == "__main__":
    main()
