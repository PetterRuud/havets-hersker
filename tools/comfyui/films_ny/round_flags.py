"""The round screen for Grafikk: ny (PLAYER_CHANGE_SCREEN, RoundFlags): SBACK's masts and sky as a
low-poly scene, and each nation's cloth flag waving at the main mast's head in the original film's
place, SANIMn's 204 x 252 at (241, 39) of the 640 x 480 screen, ten frames a second.

    Blender -b -P tools/comfyui/films_ny/round_flags.py -- OUT_DIR TEX_DIR [back] [flags=1,2,...]
        [frames=0,5] [preview=N] [samples=24]

back renders OUT_DIR/back.png (1280 x 960, no flag); flags renders OUT_DIR/sanimN/NNN.png, the
flag's place on the screen with a margin (FILM_RECT padded by PAD), for pack.py to cut exactly, so
the film's edge is the backdrop's own pixels; preview=N renders the whole screen with film N's
first frame (OUT_DIR/preview_N.png). The flag throws no shadow, so the backdrop outside the film's
place stays true while it waves.

The originals (SANIM1..12.SMK) loop ten frames (SANIM1..5 with a ring frame, the eleventh), so the
wave here is periodic in ten. The light is the battle seas' (scene_kit.py).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_kit as sk  # noqa: E402

W, H = 1280, 960            # the screen at 2x
FILM_RECT = (241, 39, 204, 252)   # the original's, in screen pixels (x, y, w, h)
PAD = 16                    # render pixels round it, cut away by pack.py
FRAMES = 10
WOOD = (104, 70, 42)
WOOD_DARK = (78, 52, 32)
ROPE = (150, 128, 92)
IRON = (52, 50, 48)
GOLD = (214, 172, 70)
# The camera aloft in the rigging, as SBACK's: looking forward and 15 degrees up at the main mast
# 22 ahead, so the horizon lies at the screen's y 385 and the main mast stands at x 240.
CAM_AT = Vector((3.3, -22.0, 14.0))
CAM_TO = Vector((3.3, 0.0, 14.0 + 22.0 * math.tan(math.radians(15.2))))
LENS = 30.0
# The flag: its hoist on the staff above the main mast, flying to the right (+x) with the wind.
MAST_TOP = 27.6
FLAG_W = 8.2
FLAG_H = FLAG_W * 0.75
FLAG_TOP = 29.0
# The seas' sun from the upper left, low across the flag's face so its folds read (full on, a white
# cloth comes out flat white, as the flags agent found).
SUN_TOWARD = (-0.85, -0.32, 0.5)


def opts_from(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a), {a for a in argv if "=" not in a}


def mat(name, rgb, rough=0.8):
    return sk.hazed(name, sk.srgb(*rgb), near=120.0, far=2400.0, rough=rough)


def spar(p0, p1, r0, r1, m, verts=8):
    return sk.cylinder("spar", p0, p1, r0, r1, m, verts)


def rope(p0, p1, m, r=0.055):
    return sk.cylinder("rope", p0, p1, r, r, m, 4)


def mast(x, y, height, wood, dark, rope_m, iron, top_at=0.62, yards=(0.36, 0.7, 0.9), spread=7.5, lift_max=1.0,
         yard_scale=1.0, footropes=True):
    """A mast with its top (a round platform), yards across, yard_scale times the usual length (their
    lifts up to the yards at lift_max of the height, so none runs through the flag; footropes under
    them if footropes), shrouds with ratlines to the deck's sides and a cap. Returns the head's
    point."""
    base = Vector((x, y, -2.0))
    head = Vector((x, y, height))
    spar(base, head, 0.55, 0.26, wood)
    # The cap where the topmast joins.
    sk.cylinder("cap", (x, y, height * top_at - 0.1), (x, y, height * top_at + 0.5), 0.75, 0.75, dark, 8)
    # The top: a round platform on its trestles.
    sk.cylinder("top", (x, y, height * top_at - 0.35), (x, y, height * top_at), 1.9, 1.9, dark, 10)
    for k, at in enumerate(yards):
        z = height * at
        half = 6.5 * (1.0 - at * 0.55) * yard_scale
        spar((x - half, y, z), (x, y, z), 0.12, 0.26, wood)
        spar((x, y, z), (x + half, y, z), 0.26, 0.12, wood)
        # Footropes and lifts down from the yard's ends.
        if footropes:
            rope((x - half, y, z), (x - half * 0.5, y, z - 0.9), rope_m, 0.04)
            rope((x + half, y, z), (x + half * 0.5, y, z - 0.9), rope_m, 0.04)
        if at <= lift_max:
            rope((x - half, y, z), (x, y, min(height, z + height * 0.15)), rope_m, 0.04)
            rope((x + half, y, z), (x, y, min(height, z + height * 0.15)), rope_m, 0.04)
    # The shrouds: from the top's rim down to the sides, both sides, with ratlines across.
    top_z = height * top_at
    for side in (-1, 1):
        lines = []
        for k in range(4):
            a = Vector((x + side * 1.6, y + (k - 1.5) * 0.45, top_z - 0.2))
            b = Vector((x + side * spread, y + (k - 1.5) * 1.6 - 1.0, -1.0))
            rope(a, b, rope_m, 0.06)
            lines.append((a, b))
        for r in range(1, 16):
            f = r / 16.0
            p = [a.lerp(b, f) for a, b in lines]
            for i in range(3):
                rope(p[i], p[i + 1], rope_m, 0.035)
        # The topmast's shrouds from the head to the top's rim.
        rope((x, y, height - 0.6), (x + side * 1.8, y, top_z), rope_m, 0.045)
    return head


def flag_mesh(nu=16, nv=12):
    """The cloth: a grid of nu x nv quads, split on alternating diagonals, its UVs the design's."""
    verts, faces, uvs = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            verts.append((0.0, 0.0, 0.0))
    idx = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            faces += [(a, b, c), (a, c, d)] if (i + j) % 2 == 0 else [(a, b, d), (b, c, d)]
    me = bpy.data.meshes.new("flag")
    me.from_pydata(verts, [], faces)
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        poly.use_smooth = False
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            i, j = vi % (nu + 1), vi // (nu + 1)
            uv.data[li].uv = (i / nu, 1.0 - j / nv)
    obj = bpy.data.objects.new("flag", me)
    bpy.context.scene.collection.objects.link(obj)
    obj.visible_shadow = False
    return obj, nu, nv


def wave(obj, nu, nv, t, hoist):
    """Places the cloth at phase t (0..1 a whole period): travelling folds that grow towards the
    fly, the fly drawn in where the folds take up cloth, the lower edge sagging a little."""
    me = obj.data
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            grow = u ** 0.9
            ph = math.tau * (1.6 * u - t) + 0.7 * v
            depth = grow * (0.62 * math.sin(ph) + 0.2 * math.sin(2.0 * ph + 1.7 * v - math.tau * t))
            x = u * FLAG_W - grow * 0.22 * (1.0 - math.cos(ph)) * 0.5
            z = -v * FLAG_H - grow * (0.35 * v + 0.16 * math.sin(ph + 1.1))
            me.vertices[j * (nu + 1) + i].co = Vector((hoist.x + 0.25 + x, hoist.y + depth, hoist.z + z))
    me.update()


def flag_material(path):
    m = bpy.data.materials.new("cloth")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Specular IOR Level"].default_value = 0.1
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def build(seed=5):
    rnd = random.Random(seed)
    sk.sky(horizon=(206, 222, 236), zenith=(52, 104, 186), band=0.55)
    sk.sun(SUN_TOWARD)
    sk.camera(CAM_AT, CAM_TO, LENS)
    sk.Sea(calm=0.0, amp=0.2, near=60.0, far=1500.0, seed=7).waves(0.0)
    wood, dark, rope_m, iron = mat("wood", WOOD), mat("dark", WOOD_DARK), mat("rope", ROPE, 0.95), mat("iron", IRON)
    gold = mat("gold", GOLD, 0.4)
    # The main mast with the flag, and two others nearer, left and right, as SBACK's: the left one's
    # head at the screen's y 180, the right one running off the top. The main mast is bare above one
    # long yard just over its top, as SBACK's (three short yards up it, each with its footropes under
    # it, read as a ladder's rungs at first, 2026-12-12).
    head = mast(0.0, 0.0, MAST_TOP, wood, dark, rope_m, iron, top_at=0.45, yards=(0.52,), spread=6.5,
                lift_max=0.65, yard_scale=1.75, footropes=False)
    mast(-4.5, -8.5, 20.5, wood, dark, rope_m, iron, top_at=0.78, yards=(0.62, 0.84), spread=5.0)
    mast(12.6, -5.0, 34.0, wood, dark, rope_m, iron, top_at=0.5, yards=(0.36, 0.74), spread=5.0)
    # The flag staff and its truck, and stays between the heads.
    spar(head, head + Vector((0, 0, FLAG_TOP - MAST_TOP + 0.6)), 0.16, 0.11, wood)
    sk.cylinder("truck", head + Vector((0, 0, FLAG_TOP - MAST_TOP + 0.6)),
                head + Vector((0, 0, FLAG_TOP - MAST_TOP + 0.95)), 0.28, 0.2, gold, 8)
    rope((0.0, 0.0, MAST_TOP * 0.95), (-4.5, -8.5, 20.0), rope_m, 0.05)
    rope((0.0, 0.0, MAST_TOP * 0.7), (12.6, -5.0, 21.0), rope_m, 0.05)
    rope((-4.5, -8.5, 16.0), (0.0, 0.0, MAST_TOP * 0.45), rope_m, 0.05)
    rope((0.0, 0.0, MAST_TOP * 0.9), (2.0, 30.0, 4.0), rope_m, 0.06)
    rope((12.6, -5.0, 17.0), (0.0, 0.0, MAST_TOP * 0.63), rope_m, 0.05)
    # The clouds: big low-poly cumulus across the sky, nearer and larger than the ship films'.
    white = sk.hazed("cloud", sk.srgb(244, 246, 250), near=400.0, far=4000.0, rough=1.0, spec=0.0, emit=0.1)
    # Spread over the screen: across the view's width and from the horizon to its top (40 degrees up).
    for k in range(24):
        d = rnd.uniform(300, 1000)
        x = rnd.uniform(-0.75, 0.8) * d + 3.3
        up = math.radians(rnd.uniform(1.5, 38.0))
        z = 14.0 + d * math.tan(up)
        sk.cloud((x, d, z), rnd.uniform(26, 52) * d / 500.0 * (1.0 + up), rnd, white, puffs=rnd.randint(5, 9))
    return Vector((0.0, 0.0, FLAG_TOP))


def border(sc, pad):
    x, y, w, h = FILM_RECT
    x0, y0 = (x * 2 - pad) / W, 1.0 - (y * 2 + h * 2 + pad) / H
    x1, y1 = (x * 2 + w * 2 + pad) / W, 1.0 - (y * 2 - pad) / H
    sc.render.use_border = True
    sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_min_y = max(0.0, x0), max(0.0, y0)
    sc.render.border_max_x, sc.render.border_max_y = min(1.0, x1), min(1.0, y1)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, tex_dir = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    opts, flags = opts_from(argv[2:])
    samples = int(opts.get("samples", 24))
    sk.reset()
    sc = sk.setup_render(W, H, samples)
    hoist = build()
    os.makedirs(out_dir, exist_ok=True)
    if "back" in flags:
        sk.render(os.path.join(out_dir, "back.png"))
    films = [int(n) for n in opts.get("flags", "").split(",") if n]
    if "preview" in opts:
        films = [int(opts["preview"])]
    if not films:
        return
    cloth, nu, nv = flag_mesh()
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    for n in films:
        cloth.data.materials.clear()
        cloth.data.materials.append(flag_material(os.path.join(tex_dir, "sanim%d.png" % n)))
        if "preview" in opts:
            sc.render.use_border = False
            wave(cloth, nu, nv, 0.0, hoist)
            sk.render(os.path.join(out_dir, "preview_%d.png" % n))
            continue
        border(sc, PAD)
        os.makedirs(os.path.join(out_dir, "sanim%d" % n), exist_ok=True)
        for f in range(FRAMES):
            if only is not None and f not in only:
                continue
            wave(cloth, nu, nv, f / FRAMES, hoist)
            sk.render(os.path.join(out_dir, "sanim%d" % n, "%03d.png" % f))


if __name__ == "__main__":
    main()
