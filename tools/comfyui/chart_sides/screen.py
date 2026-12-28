"""The real chart screen's middle for the chart-side mock-ups: the low-poly chart picture
(src/map.png, a copy of user://lowpoly/chart-world01-map-v14.png at 4x) scaled to 1440 x 1080, and
over it what the game draws on the chart (the parchment banner bar, the port markers, the flags),
cut from .shots/tripo/chart-wide.png where that screenshot differs from the bare picture.

    from screen import chart, sea, overlay, compose
"""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
SHOT = os.path.join(ROOT, ".shots/tripo/chart-wide.png")
CW, CH = 1440, 1080


def chart(kind="map"):
    """The low-poly chart (or its open sea) at 1440 x 1080, BGR uint8."""
    im = cv2.imread(os.path.join(HERE, "src", kind + ".png"))
    return cv2.resize(im, (CW, CH), interpolation=cv2.INTER_AREA)


def sea():
    return chart("sea")


def overlay():
    """(BGR, alpha 0-1) of what the game draws over the chart, 1440 x 1080."""
    shot = cv2.imread(SHOT)
    mid = shot[:, 540:540 + CW]
    d = np.abs(mid.astype(np.int16) - chart().astype(np.int16)).max(2)
    # The ports and flags: strong differences, thin resampling edges opened away.
    small = ((d > 45).astype(np.uint8)) * 255
    small = cv2.morphologyEx(small, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    small = cv2.dilate(small, np.ones((3, 3), np.uint8))
    # The bar: everything it covers, holes filled (where the map behind it is as pale as parchment).
    bar = np.zeros_like(small)
    bar[:180] = ((d[:180] > 25).astype(np.uint8)) * 255
    bar = cv2.morphologyEx(bar, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    bar = cv2.morphologyEx(bar, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    filled = bar.copy()
    ff = np.zeros((CH + 2, CW + 2), np.uint8)
    cv2.floodFill(filled, ff, (CW // 2, CH - 1), 255)
    holes = cv2.bitwise_not(filled)
    bar = bar | holes
    bar[180:] = 0
    mask = cv2.GaussianBlur((small | bar).astype(np.float32) / 255.0, (3, 3), 0.7)
    return mid, mask[..., None]


def compose(canvas, x0=None, with_overlay=True, kind="map"):
    """The chart (and the overlay) pasted into canvas (H 1080, any width) at x0 (default: centred)."""
    out = canvas.copy()
    if x0 is None:
        x0 = (out.shape[1] - CW) // 2
    out[:, x0:x0 + CW] = chart(kind)
    if with_overlay:
        ov, a = overlay()
        seg = out[:, x0:x0 + CW].astype(np.float32)
        out[:, x0:x0 + CW] = (seg * (1 - a) + ov.astype(np.float32) * a).astype(np.uint8)
    return out


if __name__ == "__main__":
    ov, a = overlay()
    cv2.imwrite(os.path.join(HERE, "render", "overlay_check.png"),
                (ov.astype(np.float32) * a + 255 * (1 - a)).astype(np.uint8))
