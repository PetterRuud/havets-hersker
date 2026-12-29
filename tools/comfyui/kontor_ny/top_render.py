"""The pictures behind the kontor's and the transfer's boards for "Grafikk: ny", after the original's
(assets/dialogs/kontor.png, assets/transfer/tback01..03.png), in the harbor's and the town views' look:

- kontor: the bay's sand spit where the fort stands, the dark woods behind it and the bank across the water, with
  tools/blender/harbor_view.py's own land, trees, water and light, seen from higher up;
- tback01..03: the open sea from above without a horizon: light blue and glassy in the flat calm, brown-grey under
  white flecks at a wind of 14 and over, turquoise with small ripples in the breeze between (Market.transfer_sea).

Each 32:9, so that a wide window sees more of the same picture. The paper, the banner and the planks are laid over it
by tools/comfyui/ui/dialogs_ny.py, the sides are cut by tools/comfyui/kontor_ny/wings.py.

    Blender -b -P tools/comfyui/kontor_ny/top_render.py -- [OUT_DIR] [kontor] [tback01] [tback02] [tback03]

writes NAME.jpg, 3414 x 960, to OUT_DIR (tools/comfyui/kontor_ny/tops).
"""
import math
import os
import random
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import harbor_view as H  # noqa: E402

M, O, S = H.M, H.O, H.S
TOPS = os.path.join(HERE, "tops")

# --- The kontor's bay ----------------------------------------------------------------------------------

# harbor_view.py's own terms for this bay: the camera's height, the horizon's row, the waterline from the far left to
# the far right (traced on the original's from 0 to 640, ours beside it), the land's height by the column and how far
# off, how far out the sand shows through the water.
H.HIGH, H.HORIZON = 34.0, 12.0
H.COAST = [(-1000, 262), (-620, 244), (-560, 236), (-500, 240), (-440, 226), (-396, 200), (-342, 184), (-290, 188), (-246, 206), (-196, 214), (-150, 203), (-112, 184), (-60, 172), (0, 168),
           (75, 165), (150, 156), (210, 146), (245, 136), (250, 128), (235, 121), (212, 113), (195, 104), (182, 99), (186, 94), (205, 88), (250, 84), (350, 80), (450, 74), (494, 67), (504, 60), (503, 52),
           (487, 47), (490, 41), (512, 37), (522, 31), (536, 29), (575, 29), (640, 31), (700, 31), (756, 33), (800, 38), (850, 48), (905, 60), (960, 65), (1010, 62), (1070, 67), (1130, 82), (1190, 100), (1260, 114), (1800, 160)]
H.LAND = {
    -600: [(95, 1.5), (180, 6), (260, 14), (420, 38), (600, 74), (1700, 120)],
    -200: [(110, 1.5), (200, 5), (290, 9), (400, 22), (560, 62), (1700, 110)],
    0: [(135, 1.2), (220, 3.2), (300, 5), (380, 13), (480, 34), (620, 72), (1700, 110)],
    170: [(135, 1.2), (220, 3.0), (300, 4.5), (390, 12), (490, 32), (640, 72), (1700, 110)],
    300: [(290, 1.2), (340, 3.5), (400, 8), (520, 34), (700, 70), (1700, 100)],
    440: [(330, 1.2), (380, 4), (440, 9), (560, 34), (760, 60), (1700, 80)],
    500: [(380, 1.5), (480, 6), (620, 16), (800, 30), (1200, 42), (1700, 46)],
    530: [(1200, 2), (1290, 22), (1360, 40), (1700, 44)],
    610: [(1200, 2), (1290, 24), (1370, 42), (1700, 42)],
    632: [(1200, 2), (1300, 16), (1380, 27), (1700, 26)],
    655: [(1100, 2), (1300, 9), (1400, 18), (1700, 24)],
    760: [(900, 2), (1050, 14), (1200, 40), (1700, 60)],
    920: [(400, 2), (520, 12), (700, 40), (1000, 72), (1700, 100)],
    1250: [(190, 2), (280, 9), (420, 30), (640, 70), (1700, 120)],
}
# The sand shows far out below the spit and in the bay's inner corner.
H.shallows = lambda X, Y: np.interp(H.column(X, Y), [-600, 0, 250, 330, 420, 500, 560, 620, 760, 1260], [60, 130, 104, 50, 40, 62, 66, 34, 30, 40]) * np.clip(Y / 250, 0.6, 2.2)
H.SHORE = H.shoreline()
# The original's water is greener here than the harbor's.
H.HAZE = dict(H.HAZE, a=(74, 96, 84))
H.SKIES = dict(H.SKIES, a=lambda: H.cirrus((116, 132, 122), (62, 86, 90)))


def ground():
    sand = H.Q.land((86, 60, 36), (176, 136, 84), (206, 166, 108), 0.16, 1.0, (0.6, 1.25, 1.0), "m_sand", 0.55, "beach")
    beach = lambda X, Y: np.clip(1.25 - np.abs(H.inland(X, Y) - 1.2) / (0.012 * Y + 0.6), 0, 1)  # noqa: E731
    M.terrain(-700, 700, 76, 440, 1.0, H.height, sand, {"beach": beach})
    M.terrain(-2500, 2500, 440, 1800, 5.0, H.height, sand, {"beach": beach})


def woods():
    pool = M.tree_pool((("spruce", (0.49, 0.8, 0.27, 0.16, (0.8, 0.98, 0.6))),))

    def spread(seed, count, u0, u1, d0, d1, size, keep=lambda u, d, r: True):
        rnd = random.Random(seed)
        for _ in range(count):
            u, d, r = rnd.uniform(u0, u1), math.sqrt(rnd.uniform(d0 ** 2, d1 ** 2)), rnd.random()
            high, w, l = size * rnd.uniform(0.6, 1.25), rnd.uniform(0.62, 0.85), rnd.uniform(0.62, 0.85)
            p, turn, tree = H.away(u, d), rnd.uniform(0, 6.3), pool[rnd.randrange(len(pool))]
            if keep(u, d, r) and H.inland(np.array([[p.x]]), np.array([[p.y]]))[0, 0] > 5:
                M.again(tree, (p.x, p.y, H.top(p) - 0.4), turn, (high * w, high * l, high))

    def glade(u, d):
        """The brown clearings in the original's woods."""
        return M.rumple(np.array([[u * d / 620.0]]), np.array([[d * 1.6]]), 70, 21)[0, 0]
    # The belt behind the spit, its lower edge running from the picture's left up to the far beach.
    edge = lambda u: np.interp(u, [-640, -420, -200, -60, 0, 60, 170, 300, 460], [190, 215, 185, 215, 268, 296, 306, 372, 420])  # noqa: E731
    spread(1, 3000, -640, 505, 180, 470, 13, lambda u, d, r: d > edge(u) + 14 * math.sin(u * 0.09) + 8 * math.sin(u * 0.23) and r < 0.95 and glade(u, d) > -0.42)
    # The slope over it, thinner, to the picture's top.
    spread(2, 2600, -640, 500, 450, 800, 17, lambda u, d, r: glade(u, d) > -0.12)
    # The bank across the water: a row along its top, some on its face.
    spread(3, 420, 484, 660, 1330, 1470, 26, lambda u, d, r: u < 624 or r < 0.5)
    spread(4, 60, 510, 625, 1270, 1340, 17)
    spread(5, 60, 470, 515, 560, 1100, 17)
    # Ours, to the right.
    spread(6, 2600, 655, 1250, 260, 1500, 19, lambda u, d, r: d > np.interp(u, [650, 760, 850, 960, 1100, 1250], [1300, 1080, 700, 470, 420, 260]) and glade(u, d) > -0.3)


def kontor(out):
    cam = H.eye(True)
    M.W = 1707
    H.light("a")
    ground()
    woods()
    H.water(cam, "a", beyond=1.75)
    for m in bpy.data.materials:
        if m.name == "m_sand" or m.name.startswith("tree"):
            H.Q.hazed(m, (112, 134, 168), 520, 4200, 0.5)
    shoot(out, "kontor", 64)


# --- The transfer's sea --------------------------------------------------------------------------------

UP = -75.0          # the horizon's row, over the picture


def above(high):
    M.reset()
    M.W, M.H = 640, 480
    cam = M.view((0, 0, high), H.LENS, UP / 480)
    cam.data.sensor_width *= H.WIDE
    M.W = 1707
    return cam


def heaven(colour):
    """What the water mirrors: a sky whose colour is colour(net, direction, height), seen by nothing else."""
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    bpy.context.scene.world = w
    n = S.Net.__new__(S.Net)
    n.m, n.t = w, w.node_tree
    way = n.node("TexCoord").outputs["Generated"]
    n.t.links.new(n.node("Background", colour(n, way, n.node("SeparateXYZ", way).outputs[2]), 1.0).outputs[0], n.t.nodes["World Output"].inputs["Surface"])


def swell(n, size, longest, way, high, seed, across=1.0, px=2048):
    """The height of a wind sea at the point (open_sea.waves), 0 in the middle, its crests drawn out across times as long."""
    f = O.waves(size, px, longest, way, high, seed)[0]
    z = np.fft.ifft2(f).real.astype(np.float32)
    lo, hi = float(z.min()), float(z.max())
    img = bpy.data.images.new("swell%d" % seed, px, px, float_buffer=True, is_data=True)
    flat = np.ones((px, px, 4), np.float32)
    flat[..., :3] = ((z - lo) / (hi - lo))[..., None]
    img.pixels.foreach_set(flat.ravel())
    img.update()
    img.pack()
    t = n.node("TexImage", n.node("VectorMath", n.where(), (1 / size / across, 1 / size, 0.0), operation="MULTIPLY").outputs[0])
    t.image, t.interpolation, t.extension = img, "Cubic", "REPEAT"
    return n.math("MULTIPLY", n.math("ADD", n.node("SeparateXYZ", t.outputs[0]).outputs[0], lo / (hi - lo)), hi - lo)


def flat_sea(high, rough, share, own, waves):
    """The water as one plane: own colour(net, height of the waves) under share of the sky's mirror, broken by waves."""
    n = S.Net("m_mirror", rough, 0.5)
    lift = 0.0
    for w in waves:
        lift = n.math("ADD", lift, swell(n, *w))
    bump = n.t.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    n.put(bump.inputs["Height"], lift)
    face = n.node("BsdfGlossy")
    face.inputs["Color"].default_value = (1, 1, 1, 1)
    face.inputs["Roughness"].default_value = rough
    n.t.links.new(bump.outputs[0], face.inputs["Normal"])
    under = n.node("Emission", own(n, lift), 1.0)
    much = share(n) if callable(share) else share
    mix = n.node("MixShader", much, under.outputs[0], face.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
    r = high * 60
    M.put([(-r, 0, 0), (r, 0, 0), (r, r, 0), (-r, r, 0)], [(0, 1, 2, 3)], n.m, "sea")


def tback01(out):
    """The flat calm: light blue, with the pale sky lying in it in broad patches that the ripples tear at the edges."""
    above(10.0)
    heaven(lambda n, way, z: n.mix(n.span(z, 0.1, 0.8, 0.0, 1.0), S.lin(196, 214, 252), S.lin(120, 172, 240)))

    def own(n, lift):
        pos = n.where()
        far = n.node("CameraData").outputs["View Distance"]
        x, y, _ = n.node("SeparateXYZ", pos).outputs[:3]
        # The patches are as large far off as near, by the way one looks.
        seen = n.node("CombineXYZ", n.math("DIVIDE", x, far), n.math("LOGARITHM", far, math.e), 4.0).outputs[0]
        broad = n.noise(seen, 3.4, 2, 0.5, (1.5, 0.6, 1.0))
        near, small = n.noise(pos, 1.5, 2, 0.5, (0.32, 1.0, 1.0)), n.noise(pos, 3.6, 2, 0.5, (0.36, 1.0, 1.0))
        v = n.math("ADD", n.math("MULTIPLY", broad, 0.42), n.math("ADD", n.math("MULTIPLY", near, 0.36), n.math("ADD", n.math("MULTIPLY", small, 0.22), n.math("MULTIPLY", lift, 0.6))))
        c = n.mix(n.span(v, 0.455, 0.49, 0.0, 1.0), S.lin(90, 160, 240), S.lin(160, 208, 255))
        c = n.mix(n.span(v, 0.49, 0.55, 0.0, 1.0), c, S.lin(208, 228, 255))
        return n.mix(n.span(v, 0.40, 0.45, 0.6, 0.0), c, S.lin(70, 138, 226))
    flat_sea(10.0, 0.05, 0.28, own, [(60.0, 4.6, 92, 0.035, 1, 1.8), (17.0, 1.3, 75, 0.005, 2, 1.6)])
    shoot(out, "tback01", 48)


def tback02(out):
    """The strong wind: brown-grey, white flecks torn off the crests, thicker on the left."""
    above(15.0)
    heaven(lambda n, way, z: n.mix(n.span(z, 0.1, 0.8, 0.0, 1.0), S.lin(166, 156, 148), S.lin(138, 128, 119)))

    def own(n, lift):
        pos = n.where()
        flat = n.node("VectorMath", pos, (0.75, 1.0, 1.0), operation="MULTIPLY").outputs[0]
        lanes = n.noise(pos, 0.09, 4, 0.6, (0.3, 1.0, 1.0))
        c = n.times(S.lin(136, 127, 116), n.span(lanes, 0.3, 0.7, 0.82, 1.16))
        c = n.times(c, n.span(n.noise(pos, 1.6, 4, 0.7, (0.16, 1.0, 1.0)), 0.3, 0.7, 0.78, 1.2))
        # A fleck is a torn piece of a line where one noise crosses its middle, cut short by another.
        a, b = n.noise(flat, 0.72, 2, 0.5), n.noise(flat, 1.05, 2, 0.5, (1.0, 1.0, -1.0))
        line = n.span(n.math("ABSOLUTE", n.math("SUBTRACT", a, 0.5)), 0.022, 0.085, 1.0, 0.0)
        x, y, _ = n.node("SeparateXYZ", pos).outputs[:3]
        left = n.span(n.math("DIVIDE", x, n.math("ADD", y, 8.0)), -0.7, 0.6, 0.07, -0.02)
        fleck = n.math("MULTIPLY", line, n.span(n.math("ADD", b, left), 0.52, 0.60, 0.0, 1.0))
        return n.mix(n.math("MULTIPLY", fleck, 0.85), c, S.lin(222, 218, 215))
    flat_sea(15.0, 0.25, 0.3, own, [(61.0, 4.6, 85, 0.10, 3, 1.5), (23.0, 1.5, 105, 0.026, 4, 1.2)])
    shoot(out, "tback02", 48)


def tback03(out):
    """The breeze: turquoise, pale far off and deep below, small ripples with the light on them."""
    above(13.0)

    heaven(lambda n, way, z: n.mix(n.span(z, 0.1, 0.6, 0.0, 1.0), S.lin(164, 224, 230), S.lin(70, 130, 186)))

    def own(n, lift):
        pos = n.where()
        c = n.mix(n.span(n.node("CameraData").outputs["View Distance"], 19.0, 88.0, 0.0, 1.0), S.lin(60, 118, 176), S.lin(142, 210, 222))
        c = n.times(c, n.span(lift, -0.05, 0.05, 0.78, 1.2))
        # The light on the ripples: short dashes, more of them on the crests.
        dash = n.noise(pos, 1.25, 3, 0.6, (0.36, 1.0, 1.0))
        much = n.math("ADD", dash, n.math("MULTIPLY", lift, 0.9))
        return n.mix(n.span(much, 0.55, 0.68, 0.0, 0.95), c, S.lin(206, 246, 246))
    flat_sea(13.0, 0.05, 0.35, own, [(47.0, 3.4, 122, 0.035, 5, 1.5), (15.0, 1.1, 85, 0.007, 6, 1.6)])
    shoot(out, "tback03", 48)


def shoot(out, name, samples):
    r = bpy.context.scene.render
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 95
    M.render(os.path.join(out, name + ".jpg"), H.samples(samples), 2.0)


PICTURES = {"kontor": kontor, "tback01": tback01, "tback02": tback02, "tback03": tback03}

if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    where = os.path.abspath(next((a for a in asked if a not in PICTURES), TOPS))
    for one in [a for a in asked if a in PICTURES] or list(PICTURES):
        PICTURES[one](where)
