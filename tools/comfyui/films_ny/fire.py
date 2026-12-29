"""The fire over a burning lot for Grafikk: ny (film MANIM1, Plots.play_fire), after the original's: one tall flame and five
small ones round it, on a clear background, in its 77 frames at its 14.08 a second (MANIM1.SMK, 68 x 56).

    Blender -b -P tools/comfyui/films_ny/fire.py -- OUT_DIR [frames=0,30] [scale=4] [samples=48]

writes OUT_DIR/NNN.png (68 x 56 times scale, RGBA). The original is one filmed flame laid six times over a building, and
where each of them stands (FIRES), how high and how strong it burns from frame to frame (HIGH, STRONG) are read from its
frames. The flames are the mission letter's burning volumes (../missions_ny/missions_fire.py). They stand on a lot seen at the
town views' slant, whose middle is FOOT pixels over the frame's lower edge (Plots.FIRE_FOOT, FIRE_UNITS).

The original's town plays it round for as long as the town is shown (FUN_00080090's widget flags 0x835, bit 1), so the last
JOIN frames pass over into the fire as it was before the first, and frame 76 runs into frame 0.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "missions_ny"))
import missions_fire as F  # noqa: E402
import missions_scenes as M  # noqa: E402
import town_surfaces as S  # noqa: E402

FRAMES, FPS, JOIN = 77, 100000.0 / 7100.0, 14
W, H = 68, 56
SLANT = 18.0        # the view factories' slant, between their 16 and 21 degree renders
ACROSS = 2.9        # how many of the views' units the frame is across
FOOT = 6.0          # how far up from its bottom the lot's middle stands
UNIT = ACROSS / W
# The flames: the foot's place in the frame, how wide it is there, and how high the flame is beside the tall one's. They stand
# as the original's do, but for the two on the roofs, which are (20, 32) and (48, 27) there: ny's burnt works are lower.
# The tall one is two that burn into each other, as broad half way up as at the foot.
FIRES = [(32.0, 51.6, 12.0, 0.98), (38.0, 52.0, 12.0, 1.0), (20.8, 34.6, 7.0, 0.5), (17.6, 44.6, 7.0, 0.48), (26.6, 39.2, 8.0, 0.6), (47.6, 34.4, 7.2, 0.52), (50.8, 46.0, 7.2, 0.5)]
# The tall flame's height in the frame's pixels, and how bright it is of the brightest, at every fourth frame; round.
HIGH = [29, 26, 31, 32, 26, 23, 19, 21, 24, 27, 27, 28, 32, 37, 35, 24, 23, 28, 34, 33]
STRONG = [0.8, 0.82, 0.98, 0.72, 0.36, 0.3, 0.34, 0.42, 0.52, 0.62, 0.6, 0.6, 0.62, 0.6, 0.5, 0.44, 0.42, 0.56, 0.64, 0.74]


def course(knots, f):
    """A round course read off at frame f, smoothly between its knots."""
    at = (f % FRAMES) / FRAMES * len(knots)
    i, t = int(at), at - int(at)
    a, b, c, d = (knots[(i + k) % len(knots)] for k in (-1, 0, 1, 2))
    return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))


def light(k, share):
    """Lets the flame that F.flame has just made burn after the course: its height and its glow at each moment, and its end
    passing over into its beginning."""
    d, name, step, low, shape, still = F.LIVE[-1]
    most = max(HIGH) * share * UNIT

    def value(p, t):
        f = t * FPS
        tall = course(HIGH, f) * share * UNIT / most
        glow = 0.25 + 0.75 * course(STRONG, f)
        q = p.copy()
        q[:, 2] /= tall
        q[:, :2] /= 0.72 + 0.28 * glow
        out = still(q, t)
        late = (f % FRAMES) - (FRAMES - JOIN)
        if late > 0:
            s = late / JOIN
            s = s * s * (3 - 2 * s)
            out = np.sqrt((1 - s) * out ** 2 + s * still(q, t - FRAMES / FPS) ** 2)
        return out * glow
    F.LIVE[-1] = (d, name, step, low, shape, value)


def shown(v):
    """Linear light as the screen shows it."""
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def clear(path, out):
    """A flame has no body, so Blender gives it no cover: here it covers as much as it shines."""
    im = bpy.data.images.load(path)
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    rgb = shown(px.reshape(-1, 4)[:, :3])
    peak = rgb.max(1)
    cover = np.clip(1 - (1 - peak) ** 1.35, 0, 1)
    cover[cover < 0.02] = 0
    to = bpy.data.images.new("out", w, h, alpha=True)
    to.alpha_mode = "STRAIGHT"
    to.pixels.foreach_set(np.concatenate([np.clip(rgb / np.maximum(cover, 1e-3)[:, None], 0, 1), cover[:, None]], 1).astype(np.float32).ravel())
    to.filepath_raw, to.file_format = out, "PNG"
    to.save()
    bpy.data.images.remove(to)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, opts = os.path.abspath(argv[0]), dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    scale = int(opts.get("scale", 4))
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    M.reset()
    sc = bpy.context.scene
    # The eye looks north and down by SLANT, from far enough that nothing narrows; the lot's middle is FOOT pixels up.
    e = math.radians(SLANT)
    look, up = Vector((0, math.cos(e), -math.sin(e))), Vector((0, math.sin(e), math.cos(e)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", ACROSS
    cam.location, cam.rotation_euler = up * ((H / 2 - FOOT) * UNIT) - look * 20, look.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    for k, (x, y, wide, share) in enumerate(FIRES):
        F.flame(((x - W / 2) * UNIT, -0.02 * k, (H - FOOT - y) * UNIT / math.cos(e)), wide * UNIT * 0.63, 1.12 * max(HIGH) * share * UNIT / math.cos(e), seed=3 + 4 * k, lean=(0.05 * share, 0.0), heat=1.0, fine=22 if k < 2 else 12)
        light(k, share)
    sc.render.engine = "CYCLES"
    S.render_on_gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising = int(opts.get("samples", 48)), True
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = W * scale, H * scale
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode, sc.render.image_settings.color_depth = "OPEN_EXR", "RGBA", "16"
    os.makedirs(out, exist_ok=True)
    raw = os.path.join(out, "raw.exr")
    for f in range(FRAMES):
        if only is not None and f not in only:
            continue
        F.burn(f / FPS)
        sc.render.filepath = raw
        bpy.ops.render.render(write_still=True)
        clear(raw, os.path.join(out, "%03d.png" % f))
        print("RENDERED", f, flush=True)
    os.remove(raw)
    for q in F.LIVE:
        os.remove(q[0].filepath)


if __name__ == "__main__":
    main()
