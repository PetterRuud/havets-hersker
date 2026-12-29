"""The wind rose of the fleet and port boards' view (FleetView, FUN_000a3a90) for Grafikk: ny, rendered in Blender:
PROSE (view_rose.png), a faceted red eight-point star, plain and with the wind's pale blade at each of the eight
headings (frame 1 north, clockwise).

    Blender -b -P render_view.py -- OUT_DIR [samples=N]

make_view_sheets.py lays the renders into the sheet. The coast, towns, forts and spyglass views behind it were rendered
here too until issue #71 (make_view.py makes them now), and the view's ships until 2026-12-29 (../small_ships/).
"""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mm_kit as K  # noqa: E402


def rose(out, samples):
    """PROSE: frame 0 the plain star; frame k the wind's blade towards heading k - 1 (north, then
    clockwise in eighths), as the original's frames."""
    for frame in range(9):
        K.reset()
        K.scene(size=24 * 16, samples=samples, sky=0.7)
        red = K.flat("red", (214, 40, 36), rough=0.5)
        dark = K.flat("dark", (128, 20, 20), rough=0.5)
        gold = K.flat("gold", (250, 214, 60), rough=0.3, metal=0.5)
        blade = K.flat("blade", (214, 226, 250), rough=0.35, metal=0.2)
        blade_dark = K.flat("blade_d", (130, 150, 214), rough=0.35, metal=0.2)
        objs = []
        for i in range(8):
            long = i % 2 == 0
            r = 11.0 if long else 8.8
            wd = 2.2 if long else 2.0
            objs += star_point(i * 45.0, r, wd, 1.3, red, dark)
        objs.append(K.blob("stud", 1.6, gold, seed=1, subdiv=1, jitter=0.03, at=(0, 0, 1.2)))
        if frame > 0:
            objs += star_point((frame - 1) * 45.0, 11.6, 2.4, 2.4, blade, blade_dark, z=0.6)
        K.sun(bearing=225, height=50, energy=4.0)
        K.camera(objs, elev=90.0 - 1e-3, ortho=24.0, centre=(0, 0, 0))
        K.render(os.path.join(out, "rose_%d.png" % frame))
        print("ROSE", frame)


def star_point(bearing, r, w, h, lit, shade, z=0.0):
    """One point of the star, from the centre out to r, w wide at its root, ridged h high: its two
    halves are the two facets, one lit and one in shade, as a compass rose's points are drawn."""
    b = math.radians(bearing)
    tip = Vector((r * math.sin(b), r * math.cos(b), z))
    side = Vector((math.cos(b), -math.sin(b), 0)) * w
    root = Vector((0, 0, z + h))
    left = Vector((0, 0, z)) - side + Vector((math.sin(b), math.cos(b), 0)) * w * 0.9
    right = Vector((0, 0, z)) + side + Vector((math.sin(b), math.cos(b), 0)) * w * 0.9
    a = K.mesh_object("pl", [tuple(root), tuple(left), tuple(tip)], [(0, 1, 2)], lit)
    c = K.mesh_object("pr", [tuple(root), tuple(tip), tuple(right)], [(0, 1, 2)], shade)
    return [a, c]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:])
    os.makedirs(out, exist_ok=True)
    rose(out, int(opts.get("samples", 64)))


if __name__ == "__main__":
    main()
