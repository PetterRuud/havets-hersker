"""Puts the sky and the air on a town view's render (tools/blender/town_view.py):

    PYTHON -I tools/comfyui/town/finish_view.py RENDER.png OUT.png [LOOK.json]

RENDER has a clear sky and RENDER_far.png beside it, how far off everything stands. The air between
turns the woods and hills blue-grey with distance, and far off takes the sky's own colour at its foot,
so that a plain's edge melts into it. The sky is painted from noise laid on a high plane, so that the
clouds close up towards the horizon: the original's wind-drawn wisps (its sets 0, 3, 4, 5 and 6), or
with a look's "sky": "heaps" its heaped clouds with the light breaking through right of the middle
(sets 1 and 2). None of the original's own picture is in it.
"""
import json
import sys

import cv2
import numpy as np

SOURCE, OUT = sys.argv[1:3]
LOOK = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
FAR_MAX = 2000.0                     # town_view.py's
PITCH, VFOV = np.radians(14), np.radians(45)
bgr = lambda r, g, b: np.array((b, g, r), np.float32) / 255
SKY_FOOT, SKY_TOP = bgr(150, 172, 206), bgr(38, 70, 146)
CLOUD, CLOUD_DARK = bgr(206, 218, 238), bgr(84, 104, 156)
AIR = bgr(112, 126, 150)
# The distance that lets a third of a thing's own colour through; a look may see farther ("air").
AIR_REACH = float(LOOK.get("air", 440.0))


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - 0.055).astype(np.float32)


def fbm(x, y, octaves, gain, seed):
    """Fractal noise at any points, about 0 to 1."""
    total, amp, norm = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        a = np.random.default_rng(seed * 101 + o).random((256, 256)).astype(np.float32)
        fx, fy = (x * 2 ** o) % 256, (y * 2 ** o) % 256
        x0, y0 = np.floor(fx).astype(int) % 256, np.floor(fy).astype(int) % 256
        tx, ty = fx - np.floor(fx), fy - np.floor(fy)
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        x1, y1 = (x0 + 1) % 256, (y0 + 1) % 256
        total += amp * ((a[y0, x0] * (1 - tx) + a[y0, x1] * tx) * (1 - ty) + (a[y1, x0] * (1 - tx) + a[y1, x1] * tx) * ty)
        norm += amp
        amp *= gain
    return total / norm


def sky(h, w, heaps):
    """The sky, and the same without its clouds."""
    k = h / 480.0
    xx, yy = np.meshgrid((np.arange(w, dtype=np.float32) - w / 2) / k, np.arange(h, dtype=np.float32) / k)
    f = 240 / np.tan(VFOV / 2)
    up = (240 - yy) / f
    dx, dy, dz = xx / f, np.cos(PITCH) + up * np.sin(PITCH), -np.sin(PITCH) + up * np.cos(PITCH)
    rise = np.clip(dz, 0.004, None) + 0.10
    u, v = dx / rise, dy / rise
    wind = np.radians(24)
    u, v = u * np.cos(wind) + v * np.sin(wind), -u * np.sin(wind) + v * np.cos(wind)
    warp = fbm(u * 0.6, v * 0.6, 4, 0.55, 3)
    clear = np.clip((dz - 0.012) / 0.05, 0, 1)
    out = SKY_FOOT + (SKY_TOP - SKY_FOOT) * (np.clip(dz / 0.16, 0, 1) ** 0.62)[..., None]
    if heaps:
        out = out * 0.7 + bgr(100, 118, 162) * 0.3
    bare = out
    if heaps:
        # The clouds stand up here: laid out on the picture, twice as wide as high.
        hx, hy = xx / 95, yy / 50
        bend = fbm(hx * 0.7, hy * 0.7, 4, 0.55, 11)
        lump = fbm(hx + bend, hy + bend, 7, 0.56, 12)
        lit = np.clip((lump - fbm(hx + bend + 0.10, hy + bend - 0.16, 7, 0.56, 12)) * 5 + 0.45, 0, 1)
        glow = np.exp(-(((xx - 112) / 95) ** 2 + ((yy - 62) / 42) ** 2))
        grey = np.clip((fbm(hx * 0.5 + 7, hy * 0.8, 6, 0.55, 14) - 0.42) / 0.2, 0, 1) * 0.6 * clear
        out = out * (1 - grey[..., None]) + bgr(92, 110, 158) * grey[..., None]
        body = CLOUD_DARK + (np.array((1, 1, 1), np.float32) * 0.97 - CLOUD_DARK) * (lit * (0.45 + 0.55 * glow))[..., None]
        cover = np.clip((lump - 0.55 + glow * 0.13) / 0.09, 0, 1) * 0.85 * clear
        out = out * (1 - cover[..., None]) + body * cover[..., None]
        return out + (bgr(226, 234, 248) - out) * (glow * 0.35 * clear)[..., None], bare
    wisps = fbm(u * 0.55 + warp * 1.6, v * 3.0 + warp * 2.4, 6, 0.5, 4)
    lump = fbm(u * 1.1 + warp, v * 1.5 + warp, 7, 0.55, 5)
    thin = np.clip((wisps - 0.42) / 0.3, 0, 1) ** 1.4 * 0.5 * clear
    thick = np.clip((lump - 0.53) / 0.14, 0, 1) * 0.6 * clear
    lit = np.clip((lump - fbm(u * 1.1 + warp + 0.05, v * 1.5 + warp + 0.12, 7, 0.55, 5)) * 9 + 0.62, 0, 1)
    out = out * (1 - thin[..., None]) + CLOUD * thin[..., None]
    return out * (1 - thick[..., None]) + (CLOUD_DARK + (CLOUD - CLOUD_DARK) * lit[..., None]) * thick[..., None], bare


render = cv2.imread(SOURCE, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
far = cv2.imread(SOURCE[:-4] + "_far.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535 * FAR_MAX
# A pixel half sky counts as the land in front, not as something farther off.
far = cv2.erode(far, np.ones((3, 3), np.uint8))
alpha = render[..., 3:]
land = to_linear(render[..., :3])
heaven, bare = (to_linear(np.clip(s, 0, 1)) for s in sky(*far.shape, LOOK.get("sky") == "heaps"))
# What stands up against the sky takes the sky's colour there, a little darker, so that it stays a shape.
rows = np.arange(far.shape[0], dtype=np.float32) / far.shape[0] * 480
behind = bare * (0.72 + 0.28 * np.clip((rows - 88) / 7, 0, 1))[:, None, None]
air = to_linear(AIR) + (behind - to_linear(AIR)) * np.clip((far - 250) / 900, 0, 1)[..., None]
thick = np.minimum(1 - np.exp(-np.clip(far - 35, 0, None) / AIR_REACH), 0.96)[..., None]
land = land * (1 - thick) + air * thick
im = to_srgb(land * 1.12 * alpha + heaven * (1 - alpha))
# The shadows a little deeper, the light a little warmer.
im = np.clip(im + (im.mean(2, keepdims=True) - 0.42) * 0.10, 0, 1)
cv2.imwrite(OUT, (im * 255).round().astype(np.uint8))
