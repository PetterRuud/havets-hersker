"""The game's icon: the harbor's galleon (assets/models/ships/tripo/galleon.glb) under a red evening sky,
in the start menu's colours, cut to the rounded square macOS draws its icons in.

    Blender -b -P tools/blender/icon.py -- render OUT.png      # the scene, 1024 px square
    PYTHON tools/blender/icon.py OUT.png                       # assets/icon.png and assets/icon.ico from it

PYTHON is any with Pillow. macOS wants the square 824 px in a picture of 1024, with room for its shadow;
Windows shows its icon to the edge, so the .ico has the square alone, 16 to 256 px.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKY_LOW, SKY_HIGH = (246, 176, 92), (126, 26, 22)


def render(out):
    sys.path.insert(0, os.path.join(HERE, "..", "comfyui", "films_ny"))
    import scene_kit as sk
    import ships
    kit = ships.kit

    sk.reset()
    sk.setup_render(1024, 1024, 96)
    sk.sky(horizon=SKY_LOW, zenith=SKY_HIGH, fill=(0.95, 0.82, 0.78), strength=0.7, band=0.4)
    sk.camera((-9.5, -13.5, 2.6), (0.1, 0.0, 3.5), 54.0)
    sk.sun((-0.75, -0.6, 0.62), energy=3.6, colour=(1.0, 0.93, 0.8))
    hull, _ = ships.ship("galleon", sails=(244, 230, 200))
    # A red pennant at the top of each mast, streaming ahead with the wind in the sails.
    tops = {}
    for v in hull.data.vertices:
        mast = round(v.co.x / 1.6)
        if v.co.z > 5.0 and v.co.z > tops.get(mast, v.co).z - 1e-6:
            tops[mast] = v.co.copy()
    red = kit.flat("pennant", sk.srgb(206, 30, 26), rough=0.8, emit=0.25)
    for top in tops.values():
        if all(o is top or abs(o.x - top.x) > 1.2 or o.z <= top.z for o in tops.values()):
            x, y, z = top
            flag = kit.mesh_object("pennant", [(x, y, z), (x, y, z - 0.62), (x + 0.85, y - 0.16, z - 0.12),
                                               (x + 0.85, y - 0.16, z - 0.58), (x + 1.7, y + 0.1, z - 0.42)],
                                   [(0, 1, 3, 2), (2, 3, 4)], red)
            flag.parent = hull
    ships.place(hull, heading=180.0)(roll=-3.0, pitch=1.0, heave=-0.05)
    sea = sk.Sea(inner=1.0, outer=1200.0, growth=1.09, segments=80, seed=7, calm=2.0, amp=0.32, near=40.0, far=700.0,
                 deep=(24, 74, 104), light=(52, 132, 150), haze=SKY_LOW, rough=0.5, spec=0.15)
    sea.waves(0.15, 2)
    sk.render(out)


def icons(source):
    from PIL import Image, ImageDraw, ImageFilter

    art = Image.open(source).convert("RGB")
    fine = 4

    def square(side):
        mask = Image.new("L", (side * fine, side * fine), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, side * fine - 1, side * fine - 1), round(side * fine * 0.225), fill=255)
        tile = art.resize((side, side), Image.LANCZOS).convert("RGBA")
        tile.putalpha(mask.resize((side, side), Image.LANCZOS))
        return tile

    mac = Image.new("RGBA", (1024, 1024))
    tile = square(824)
    shadow = Image.new("L", mac.size, 0)
    shadow.paste(tile.getchannel("A").point(lambda v: v * 3 // 10), (100, 112))
    mac.putalpha(shadow.filter(ImageFilter.GaussianBlur(10)))
    mac.alpha_composite(tile, (100, 100))
    mac.save(os.path.join(ROOT, "assets", "icon.png"), optimize=True)
    sizes = [16, 32, 48, 64, 128, 256]
    square(256).save(os.path.join(ROOT, "assets", "icon.ico"), sizes=[(s, s) for s in sizes])


if __name__ == "__main__":
    if "--" in sys.argv:
        render(os.path.abspath(sys.argv[sys.argv.index("--") + 2]))
    else:
        icons(sys.argv[1])
