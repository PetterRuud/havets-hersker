"""The ships and the wind rose of the fleet and port boards' view (FleetView, FUN_000a3a90) for Grafikk: ny,
rendered in Blender:

    ships         the five Tripo hulls broadside for PSHIPS chunk 2 (view_ships.png, bows right)
                  and chunk 0 (view_far_ships.png, bows left), white sails, a clear day's light.
    rose          PROSE (view_rose.png): a faceted red eight-point star, plain and with the wind's
                  pale blade at each of the eight headings (frame 1 north, clockwise).

    Blender -b -P render_view.py -- OUT_DIR MODE [samples=N]

make_view_sheets.py lays the renders into the sheets. The coast, towns, forts and spyglass views behind
them were rendered here too until issue #71; view_paint.py makes them now.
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

# The square sails turned on their masts (degrees), so they show broad from the side as the original's.
BRACE = 50


def ships(out, samples):
    hulls = ["brig", "corvette", "frigate", "fluyt", "galleon"]
    for far in (False, True):
        for kind in hulls:
            K.reset()
            K.scene(size=384, samples=samples, sky=0.7)
            obj = K.import_joined(os.path.join(ROOT, "assets", "models", "ships", "tripo", kind + ".glb"))
            obj.name = kind
            K.brace(obj, BRACE)
            me = obj.data
            attr = me.color_attributes["Color"]
            for poly in me.polygons:
                cols = [attr.data[i].color for i in poly.loop_indices]
                avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
                if not K.is_sail(avg):
                    for i in poly.loop_indices:
                        attr.data[i].color = K.wood(attr.data[i].color, (1.0, 1.3, K.WOOD_HUE))
            me.materials.clear()
            me.materials.append(K.vertex_colour_material(kind + "_vc"))
            for p in me.polygons:
                p.use_smooth = False
            # Bow (+x) to the right for the near ships, to the left for the far; turned a little
            # towards the camera.
            turn = math.radians(180 - 12) if far else math.radians(12)
            me.transform(Matrix.Rotation(turn, 4, "Z"))
            K.sun(bearing=-120, height=38, energy=4.2)
            K.camera([obj], elev=7.0 if far else 10.0, fill=0.96)
            # The sea's surface hides the hull below the waterline, as the battle's cut plane does.
            bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
            cut = bpy.context.active_object
            cut.is_holdout = True
            K.render(os.path.join(out, "%s_%s.png" % ("far" if far else "near", kind)))
            print("SHIP", far, kind)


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
            r = 11.0 if long else 7.0
            wd = 2.2 if long else 1.7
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
    opts = dict(a.split("=", 1) for a in argv[2:])
    os.makedirs(out, exist_ok=True)
    {"ships": ships, "rose": rose}[argv[1]](out, int(opts.get("samples", 64)))


if __name__ == "__main__":
    main()
