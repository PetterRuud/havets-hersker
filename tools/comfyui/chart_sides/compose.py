"""Crops a 32:9 side render (3840 x 1080, the chart's 4:3 middle at its centre) to the window widths
asked, darkens its sides gently towards the window's edges, and pastes the real chart screen's middle
(screen.py) over the centre.

    python -I compose.py MASTER.png OUT_STEM [vignette=0.45] [scroll=1] [WIDTH ...]
        writes OUT_STEM.png for 2520 and OUT_STEM_W.png for the others (default 2520 1920 3840)

scroll=1 (mock-up 4, table.py mode=scroll): the scroll's open sheet beside the chart, out to its rolls,
is the chart's own picture wrapped east to west (as the game would draw it), dimmed towards the roll,
with a soft line at the playable chart's edge and the left roll's shadow on it; the lamp-lit sheet of
the render is only kept under the rolls.
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screen import CW, chart, compose  # noqa: E402

# table.py mode=scroll: the sheet runs WRAP_PX beyond each edge; the roll (radius 0.026 m, its centre at
# 0.63 m) is seen from 2.8 m, so its outline starts 1440 * (0.63 * 2.8 / 2.774 - 0.026 * 2.8 / 2.774) px
# from the centre.
ROLL_IN = 1440 * (0.63 * 2.8 / 2.774 - 0.026 * 2.8 / 2.774)


def vignette(img, strength):
    h, w = img.shape[:2]
    x = (np.arange(w) - w / 2) / CW  # in chart widths from the centre; the chart's edge is 0.5
    y = (np.arange(h) - h / 2) / h
    t = np.clip((np.abs(x) - 0.5) / 0.85, 0, 1)
    fx = 1 - strength * (t * t * (3 - 2 * t))
    fy = 1 - 0.18 * np.clip((np.abs(y) - 0.3) / 0.2, 0, 1) ** 2
    f = fy[:, None] * fx[None, :]
    return np.clip(img.astype(np.float32) * f[..., None], 0, 255).astype(np.uint8)


def scroll_band(m):
    """The open sheet between the chart and each roll: the chart's picture wrapped, dimmed."""
    W = m.shape[1]
    x0 = (W - CW) // 2
    pic = chart().astype(np.float32)
    out = m.astype(np.float32)
    for side in (-1, 1):
        a = int(np.ceil(W / 2 - ROLL_IN)) if side < 0 else x0 + CW
        b = x0 if side < 0 else int(np.floor(W / 2 + ROLL_IN))
        xs = np.arange(a, b)
        d = (x0 - xs) if side < 0 else (xs - (x0 + CW - 1))
        band = pic[:, (xs - x0) % CW]
        span = float(b - a)
        f = 0.8 - 0.14 * (d / span) ** 2
        f = f * (1 - 0.3 * np.exp(-d / 5.0))  # the soft line at the playable edge
        if side < 0:
            f = f * (1 - 0.4 * np.exp(-(xs - a) / 16.0))  # the roll's shadow (the lamp is to the upper left)
        else:
            f = f * (1 - 0.15 * np.exp(-(b - 1 - xs) / 10.0))
        out[:, a:b] = band * f[None, :, None]
    return np.clip(out, 0, 255).astype(np.uint8)


def crops(master, stem, widths, strength=0.45, overlay=True, scroll=False):
    m = cv2.imread(master)
    if scroll:
        m = scroll_band(m)
    m = vignette(m, strength)
    W = m.shape[1]
    outs = []
    for w in widths:
        x0 = (W - w) // 2
        out = compose(m[:, x0:x0 + w], with_overlay=overlay)
        path = stem + (".png" if w == 2520 else "_%d.png" % w)
        cv2.imwrite(path, out)
        outs.append(path)
    return outs


if __name__ == "__main__":
    args = [a for a in sys.argv[3:] if "=" not in a]
    opts = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
    widths = [int(a) for a in args] or [2520, 1920, 3840]
    for p in crops(sys.argv[1], sys.argv[2], widths, float(opts.get("vignette", 0.45)), scroll=opts.get("scroll") == "1"):
        print(p)
