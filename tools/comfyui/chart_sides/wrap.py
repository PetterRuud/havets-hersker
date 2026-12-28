"""Mock-up 3: the low-poly world wrapped into the sides, as the classic look does (the chart's
right columns on the left side and its left columns on the right), dimmed and cooled towards the
window's edge so the playable 4:3 middle still reads as the chart.

    python -I wrap.py [WIDTH ...]     (default 2520; writes .shots/chart_sides/3_wrapped[_W].png)
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from screen import CH, CW, ROOT, chart, compose

OUT = os.path.join(ROOT, ".shots/chart_sides")


def wrapped(width):
    m = chart().astype(np.float32)
    x0 = (width - CW) // 2
    cols = (np.arange(width) - x0) % CW
    canvas = m[:, cols]
    # How far into the side, 0 at the chart's edge, 1 at 600 px out (the 21:9 side is 540).
    dist = np.maximum(x0 - np.arange(width), np.arange(width) - (x0 + CW - 1)).clip(0, None)
    t = np.clip(dist / 600.0, 0, 1)[None, :, None]
    # The far side a step back from the start, then fading: darker, a little greyer and bluer.
    grey = canvas.mean(2, keepdims=True)
    canvas = canvas * 0.72 + grey * 0.28
    shade = 0.82 - 0.5 * t ** 1.3
    canvas = canvas * shade
    night = np.array([52, 30, 14], np.float32)  # BGR, the deep blue the fade goes to
    canvas = canvas * (1 - 0.35 * t) + night * 0.35 * t
    # A fine edge where the playable chart begins: a soft dark line on the side's side of the seam.
    edge = np.exp(-dist / 6.0)[None, :, None] * (dist > 0)[None, :, None]
    canvas = canvas * (1 - 0.35 * edge)
    canvas = np.clip(canvas, 0, 255).astype(np.uint8)
    return compose(canvas, x0)


if __name__ == "__main__":
    widths = [int(a) for a in sys.argv[1:]] or [2520]
    os.makedirs(OUT, exist_ok=True)
    for w in widths:
        name = "3_wrapped.png" if w == 2520 else "3_wrapped_%d.png" % w
        cv2.imwrite(os.path.join(OUT, name), wrapped(w))
        print(name)
