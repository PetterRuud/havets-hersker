"""The game's icon: the harbor's galleon (assets/models/ships/tripo/galleon.glb) under a red evening sky,
in the start menu's colours, cut to the rounded square macOS draws its icons in.

    Blender -b -P tools/blender/icon.py -- render OUT.png      # the scene, 1024 px square
    PYTHON tools/blender/icon.py OUT.png                       # assets/icon.png and assets/icon.ico from it

PYTHON is any with Pillow. The ship is the harbor's low-poly hull of 2026-12, its square sails turned to show and its wood pulled to
the original's; its helpers are tools/comfyui/battle/ships/kit.py and films_ny/scene_kit.py. macOS wants the square 824 px in a picture of 1024, with room for its shadow;
Windows shows its icon to the edge, so the .ico has the square alone, 16 to 256 px.
"""
import colorsys
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKY_LOW, SKY_HIGH = (246, 176, 92), (126, 26, 22)
LENGTH, BRACE = 10.0, 28.0


def is_sail(c):
    hi, lo = max(c[:3]), min(c[:3])
    return hi > 0.55 and (hi - lo) / max(hi, 1e-6) < 0.3


def wood(c):
    """A face that is not sail, turned towards the original's dark, warm wood."""
    h, s, v = colorsys.rgb_to_hsv(*(x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in c[:3]))
    h = (h + (((0.075 - h + 0.5) % 1.0) - 0.5) * 0.75) % 1.0
    rgb = colorsys.hsv_to_rgb(h, min(0.8, max(s, 0.18) * 1.7 * 1.25), min(1.0, v * 0.72 * 0.86))
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb) + (1.0,)


def brace(me, mean):
    """Turns the square sails with their yards about each mast: the hull carries them square across the deck."""
    from mathutils import Matrix, Vector
    square = sorted((p for p in me.polygons if is_sail(mean(p)) and abs(p.normal.x) > 0.6 and p.area > 1e-4), key=lambda p: p.center.x)
    groups = []
    for p in square:
        if groups and p.center.x - groups[-1][-1].center.x <= 0.35:
            groups[-1].append(p)
        else:
            groups.append([p])
    rot, moved = Matrix.Rotation(math.radians(BRACE), 3, "Z"), set()
    for g in groups:
        if sum(p.area for p in g) < 0.3:
            continue
        xs = sorted(p.center.x for p in g)
        z0 = min(me.vertices[v].co.z for p in g for v in p.vertices) - 0.15
        mx = xs[len(g) // 2]
        for p in me.polygons:
            if p.index in moved or not (xs[0] - 0.25 <= p.center.x <= xs[-1] + 0.25 and p.center.z >= z0):
                continue
            moved.add(p.index)
            for v in p.vertices:
                co = me.vertices[v].co
                me.vertices[v].co = rot @ Vector((co.x - mx, co.y, co.z)) + Vector((mx, 0, 0))
    me.update()


def galleon(kit, sails):
    """The harbor's galleon, LENGTH long, its sails in `sails` (sRGB), its middle at the origin and the bow along +x."""
    from mathutils import Matrix
    obj = kit.import_joined(os.path.join(ROOT, "assets", "models", "ships", "tripo", "galleon.glb"))
    me = obj.data
    paint = me.color_attributes["Color"].data
    mean = lambda p: [sum(paint[i].color[k] for i in p.loop_indices) / len(p.loop_indices) for k in range(3)]  # noqa: E731
    brace(me, mean)
    target = kit.srgb(*sails)
    for p in me.polygons:
        c = mean(p)
        if is_sail(c):      # its own light and shade kept
            k = min(1.15, max(0.75, (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 0.8))
            for i in p.loop_indices:
                paint[i].color = (target[0] * k, target[1] * k, target[2] * k, 1.0)
        else:
            for i in p.loop_indices:
                paint[i].color = wood(paint[i].color)
        p.use_smooth = False
    xs = [v.co.x for v in me.vertices]
    me.transform(Matrix.Scale(LENGTH / (max(xs) - min(xs)), 4))
    me.materials.clear()
    me.materials.append(kit.vertex_colour_material("galleon_vc", sat=1.0, val=1.0))
    return obj


def render(out):
    for folder in ("films_ny", "battle/ships"):
        sys.path.insert(0, os.path.join(HERE, "..", "comfyui", folder))
    import kit
    import scene_kit as sk

    sk.reset()
    sk.setup_render(1024, 1024, 96)
    sk.sky(horizon=SKY_LOW, zenith=SKY_HIGH, fill=(0.95, 0.82, 0.78), strength=0.7, band=0.4)
    sk.camera((-9.5, -13.5, 2.6), (0.1, 0.0, 3.5), 54.0)
    sk.sun((-0.75, -0.6, 0.62), energy=3.6, colour=(1.0, 0.93, 0.8))
    hull = galleon(kit, (244, 230, 200))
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
    hull.rotation_mode = "XYZ"
    hull.rotation_euler, hull.location = (math.radians(-3.0), math.radians(1.0), math.pi), (0.0, 0.0, -0.05)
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
