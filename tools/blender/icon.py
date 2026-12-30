"""The game's icon: the harbor's galleon under sail in the evening, the sun low before her, in the start menu's red and gold, cut
to the rounded square macOS draws its icons in.

    Blender -b -P tools/blender/icon.py -- render OUT.png [scale=0.5] [samples=64]   # the scene, 1024 px square
    PYTHON tools/blender/icon.py OUT.png                       # assets/icon.png and assets/icon.ico from it

PYTHON is any with Pillow. The ship, the sea and the light are the rendered pictures' (sail_ships.py, open_sea.py, and the skies of
tools/comfyui/films_ny/ship_kit.py). macOS wants the square 824 px in a picture of 1024, with room for its shadow; Windows shows its
icon to the edge, so the .ico has the square alone, 16 to 256 px.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SIDE = 1024
# Where the ship points, how her yards are braced and how far she heels, and the eye: where it is, what it looks at, its width in degrees.
YAW, BRACE, HEEL = 206.0, -20.0, -3.0
EYE, AT, WIDE = (-3.4, -21.5, 1.9), (-0.30, 0.0, 4.6), 32.5


def sky(K, S):
    """Dark red over gold, long clouds lit from under, the sun's glow on the horizon to the left. Rows are of 960, columns of 1280."""
    n, px, py = K.world()
    long_, torn = K.drift(n, px, py, 700, 85, 0.10, 3.0, 5, 0.55, 70), K.drift(n, px, py, 240, 40, 0.10, 9.0, 6, 0.62, 50)
    cloud = n.math("ADD", n.math("MULTIPLY", long_, 0.72), n.math("MULTIPLY", torn, 0.28))
    c = K.ramp(n, py, [(0, (86, 16, 18)), (230, (150, 34, 22)), (440, (214, 92, 36)), (600, (244, 162, 72)), (700, (255, 214, 130))])
    dx, dy = n.math("SUBTRACT", px, 250.0), n.math("SUBTRACT", py, 690.0)
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", dx, dx), 0.55), n.math("MULTIPLY", n.math("MULTIPLY", dy, dy), 1.4)))
    c = n.mix(n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", off, -170.0)), 0.95), c, S.lin(255, 238, 180))
    lit = K.ramp(n, py, [(0, (150, 44, 32)), (260, (214, 84, 44)), (560, (255, 176, 92))])
    dark = K.ramp(n, py, [(0, (56, 12, 18)), (300, (96, 26, 28)), (640, (190, 92, 58))])
    c = n.mix(n.span(cloud, 0.49, 0.60, 0.0, 0.75), c, dark)
    c = n.mix(n.math("MULTIPLY", n.span(cloud, 0.46, 0.50, 0.0, 0.7), n.span(cloud, 0.50, 0.55, 1.0, 0.0)), c, lit)
    K.behind(n, c, (250, 178, 110), (120, 60, 70), 0.75)


def render(out, opts):
    sys.path[:0] = [HERE, os.path.join(HERE, "..", "comfyui", "films_ny")]
    import bpy
    import ship_kit as K
    from mathutils import Matrix, Vector
    from ship_kit import M, O, S, V

    M.reset()
    sc = bpy.context.scene
    d = bpy.data.cameras.new("eye")
    d.angle, d.clip_end = math.radians(WIDE), 40000
    eye = bpy.data.objects.new("eye", d)
    sc.collection.objects.link(eye)
    sc.camera = eye
    eye.location = EYE
    eye.rotation_euler = (Vector(AT) - Vector(EYE)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    sky(K, S)
    K.sun((-0.40, -0.90, 0.40), 5.0, (255, 218, 164), 2.0)
    K.sun((0.9, 0.5, 0.5), 0.9, (255, 130, 90), 20.0)
    V.ship("galleon", (0, 0, 0), YAW, BRACE, sails=(250, 240, 214), worn=0.35, light=0.3, heel=HEEL, seed=5, thin=1.7, val=1.5)
    # A red pennant on every mast, streaming ahead with the wind in the sails.
    flags = V.Parts()
    for k, (at, length) in enumerate((((1.45, 0, 9.0), 2.2), ((-1.05, 0, 10.0), 2.5), ((-2.7, 0, 8.3), 1.4), ((-4.25, 0, 8.75), 1.5))):
        V.pennant(flags, at, length, 5 + k, -BRACE)
    flags.done({"flag": V.plain("m_pennant", (226, 40, 30), 0.1)}, Matrix.Rotation(math.radians(YAW), 4, "Z") @ Matrix.Rotation(math.radians(HEEL), 4, "X"), {})
    tiles = [O.Tile(11.0, 3.6, 80, 0.085, 1, chop=0.6, shortest=0.14), O.Tile(3.1, 0.7, 120, 0.006, 2)]
    O.sea(eye, [O.wake((0, 0), YAW, 9.0, 2.4)], (10, 34, 52), (30, 92, 104), (236, 160, 96), tiles, 40.0, 1.3, 900, 1100, haze_from=8.0, haze_reach=70.0, haze_most=0.75,
          rough=0.10, ripple=0.35, crest=(120, 168, 160), swell=0.35)
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising = int(opts.get("samples", 256)), True
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 6, 16
    sc.render.resolution_x = sc.render.resolution_y = int(SIDE * float(opts.get("scale", 1)))
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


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
        own = sys.argv[sys.argv.index("--") + 2:]
        render(os.path.abspath(own[0]), dict(a.split("=", 1) for a in own[1:]))
    else:
        icons(sys.argv[1])
