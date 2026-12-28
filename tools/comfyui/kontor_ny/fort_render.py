"""HFORT1-7 chunk 0 (assets/harbor/fort<L>_damage.png, 6 frames of 101 x 67 each), the fort the kontor
shows as its fort button (Market.KONTOR_FORT, frame 0), drawn again with the Tripo forts of
tools/comfyui/map_markers/town_models.py: the two sandstone ones (levels 1, 2), the grey castle growing
(3 to 6) and the white one with gilt domes (7), the same seven as the original's, and its damage columns
(frame s for damage under 20, 35, 50, 65, 80 and above; FUN_00045910). Seen as the harbor sees its fort:
from low down (ELEV), the front wall across and the right wall going back (TURN), lit from the front
left as the user's harbor picture is. The original's frames show a crumbled, sooty fort without flames,
and so do these.

Each level is scaled and placed so its intact fort is as wide as the original's frame 0 (or as tall
as the frame allows), centred on it and standing on its bottom edge; its damaged frames keep that
scale and place.

    Blender -b -P tools/comfyui/kontor_ny/fort_render.py -- OUT_DIR [samples=N]

writes OUT_DIR/fort_<c><r>.png and fort_shadow_<c><r>.png (the battle kit's split render, one per
parity of a frame's column and row, so nothing spills into a neighbour); kontor_sheets.py lays them
into the seven sheets.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHIPS = os.path.join(ROOT, "tools", "comfyui", "battle", "ships")
sys.path.insert(0, SHIPS)
sys.path.insert(0, os.path.join(ROOT, "tools", "comfyui", "map_markers"))
import kit  # noqa: E402
import town_models as TM  # noqa: E402

FRAME = (101, 67)
LEVELS = 7
STAGES = 6
ELEV = 16.0
TURN = math.radians(-26)
PPU = 12.0
SUN = -140.0   # bearing clockwise from the line of sight: in front, to the left
SUNEL = 42.0
ORIG = os.path.join(ROOT, "assets", "harbor", "fort%d_damage.png")


def build(level, stage):
    """The fort of HFORT<level> at damage column stage, turned, at the origin (unscaled)."""
    fort = TM.fort(level - 1, stage)
    fort.data.transform(Matrix.Rotation(TURN, 4, "Z"))
    bpy.context.view_layer.update()
    return [fort]


def projected_bounds(objs):
    s, c = math.sin(math.radians(ELEV)), math.cos(math.radians(ELEV))
    xs, ys = [], []
    for o in objs:
        if o.type != "MESH":
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x)
            ys.append(s * p.y + c * p.z)
    return min(xs), max(xs), min(ys), max(ys)


def original_box(level):
    """The bounds of the original frame 0's picture, in its pixels (x0, y0, x1, y1)."""
    import struct
    path = ORIG % level
    data = open(path, "rb").read()
    w, h = struct.unpack(">II", data[16:24])
    # Decode the PNG with Blender's image loader (no OpenCV here).
    img = bpy.data.images.load(path)
    px = list(img.pixels)
    xs, ys = [], []
    for y in range(h):
        row = (h - 1 - y) * w
        for x in range(FRAME[0]):
            if px[(row + x) * 4 + 3] > 0.5:
                xs.append(x)
                ys.append(y)
    bpy.data.images.remove(img)
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    samples = int(opts.get("samples", 48))
    os.makedirs(out, exist_ok=True)
    boxes = {level: original_box(level) for level in range(1, LEVELS + 1)}
    kit.reset()
    sheet = kit.Sheet(STAGES, LEVELS, FRAME, scale=4, ppu=PPU, elev=ELEV, sun=SUN, sunel=SUNEL, catcher=True)
    for level in range(1, LEVELS + 1):
        row = level - 1
        fit = None
        for stage in range(STAGES):
            objs = build(level, stage)
            if fit is None:
                bx0, bx1, by0, by1 = projected_bounds(objs)
                x0, y0, x1, y1 = boxes[level]
                # As wide as the original's, unless that would reach over the frame's top.
                k = min((x1 - x0) / (PPU * (bx1 - bx0)), (y1 - 1) / (PPU * (by1 - by0)))
                ax = (x0 + x1) / 2.0 - k * PPU * (bx0 + bx1) / 2.0
                ay = y1 + k * PPU * by0
                fit = (k, ax, ay)
                print("FORT", level, "box", boxes[level], "scale %.3f" % k)
            k, ax, ay = fit
            at = sheet.anchor(stage, row, (ax, ay))
            m = Matrix.Translation(at) @ Matrix.Scale(k, 4)
            for o in objs:
                o.matrix_world = m @ o.matrix_world
                o["cell"] = [stage, row]
    sheet.render_split(os.path.join(out, "fort.png"), samples)


main()
