"""Mock-up 2 (and 4's sea), put together: the low-poly open sea (src/sea.png, the chart's own, which
wraps east to west) carried into the sides at the chart's scale, the flat layer (border_flat.py:
roses, rhumb lines, cartouche) over it, the figures (border_figures.py sprites, each with its shadow
and cut at the waterline) placed on it, then the real chart screen's middle over the centre.

    python -I compose_border.py FLAT.png SPRITES_DIR OUT_STEM [WIDTH ...]   (default 2520 1920 3840)
"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screen import CH, CW, compose, sea  # noqa: E402

MW = 3840
X0 = (MW - CW) // 2

# Where each figure stands in the 32:9 master: sprite, centre x, centre y (of the figure's own
# outline, not its shadow), width in px. The 16:9 strips (x 960-1200 and 2640-2880) hold a whole set.
PLACES = [
    ("windhead_r", 1078, 238, 190),
    ("galleon_l", 1080, 948, 172),
    ("serpent_r", 806, 420, 270),
    ("fluyt_r", 800, 810, 200),
    ("whale_r", 255, 900, 250),
    ("brig_r", 520, 175, 170),
    ("galleon_r", 2762, 300, 190),
    ("whale_l", 2765, 830, 215),
    ("windhead_l", 3030, 175, 180),
    ("brig_l", 3035, 935, 175),
    ("serpent_l", 3510, 860, 300),
    ("fluyt_l", 3330, 180, 170),
]


def over(dst, rgba, x, y):
    """Alpha-blends rgba (premultiplied-free, uint8) into dst with its top-left at (x, y), clipped."""
    h, w = rgba.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0
    seg = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = np.clip(seg * (1 - a) + src[..., :3] * a, 0, 255).astype(np.uint8)


def sea_master():
    s = sea()
    cols = (np.arange(MW) - X0) % CW
    return s[:, cols].copy()


SHADOW = (24, 34, 52)  # BGR: a deep sea blue, not black
SHADOW_ALPHA = 0.5


def sprite(path):
    """The figure over its shadow, the shadow eased to SHADOW_ALPHA and tinted the sea's dark blue."""
    full = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32)
    fig = cv2.imread(path[:-4] + "_fig.png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    fa = fig[..., 3:4] / 255.0
    sa = np.clip(full[..., 3:4] / 255.0 - fa, 0, 1) * SHADOW_ALPHA
    a = fa + sa * (1 - fa)
    rgb = (fig[..., :3] * fa + np.array(SHADOW, np.float32) * sa * (1 - fa)) / np.maximum(a, 1e-4)
    return np.concatenate([rgb, a * 255.0], 2).clip(0, 255).astype(np.uint8)


def place_sprites(canvas, sprite_dir, places):
    for name, cx, cy, width in places:
        path = os.path.join(sprite_dir, name + ".png")
        if not os.path.exists(path):
            print("missing", name)
            continue
        im = sprite(path)
        meta = json.load(open(path[:-4] + ".json"))
        k = width / meta["fig_w"]
        im = cv2.resize(im, (max(1, int(im.shape[1] * k)), max(1, int(im.shape[0] * k))), interpolation=cv2.INTER_AREA)
        fx, fy = meta["fig_cx"] * k, meta["fig_cy"] * k
        over(canvas, im, int(round(cx - fx)), int(round(cy - fy)))


def build(flat_path, sprite_dir, places=PLACES):
    canvas = sea_master()
    flat = cv2.imread(flat_path, cv2.IMREAD_UNCHANGED)
    if flat.shape[1] != MW:
        flat = cv2.resize(flat, (MW, CH), interpolation=cv2.INTER_AREA)
    over(canvas, flat, 0, 0)
    place_sprites(canvas, sprite_dir, places)
    return canvas


def crops(canvas, stem, widths):
    outs = []
    for w in widths:
        x0 = (MW - w) // 2
        out = compose(canvas[:, x0:x0 + w])
        path = stem + (".png" if w == 2520 else "_%d.png" % w)
        cv2.imwrite(path, out)
        outs.append(path)
    return outs


if __name__ == "__main__":
    flat, sprites, stem = sys.argv[1:4]
    widths = [int(a) for a in sys.argv[4:]] or [2520, 1920, 3840]
    for p in crops(build(flat, sprites), stem, widths):
        print(p)
