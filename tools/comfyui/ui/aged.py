"""The outline and the drop shadow of "Grafikk: ny"'s boards (dialogs_ny.py, the battle's boards_ny.py) and of
its banner (vellum.py), so that they stand off the scene:

- an outline: a thin dark line just outside the sheet's outer edge (paper and rolls together);
- a soft drop shadow down and to the right, laid under the sheet where the picture has room.

A sheet running off the picture's border has no line there. Lengths are in the 640 x 480 screen's units; ppu is
the picture's pixels per unit. Pictures are premultiplied float BGRA, as dialogs_ny.py holds them.
"""
import math

import cv2
import numpy as np

X = 4
LINE, LINE_WIDTH = 0.8, 0.6  # how dark, how wide (units)
SHADOW = 0.55
SHADOW_OFFSET = (1.25, 2.5)  # units, right and down: the light from the upper left, as the planks'
SHADOW_BLUR = 1.75
LINE_BGR = np.array([0.06, 0.11, 0.17], np.float32)  # Style.INK, a little darker
SHADOW_BGR = np.array([0.03, 0.04, 0.06], np.float32)


def _padded(alpha, pad):
    return cv2.copyMakeBorder(alpha, pad, pad, pad, pad, cv2.BORDER_REPLICATE)


def line(alpha, ppu):
    """The outline: a ring LINE_WIDTH units wide just outside the sheet (alpha 0..1), as premultiplied
    BGRA. A sheet running off the picture's border gets none there."""
    pad = int(math.ceil(2 * ppu)) + 2
    a = _padded(alpha, pad)
    outside = (a < 0.5).astype(np.uint8)
    d = cv2.distanceTransform(outside, cv2.DIST_L2, 5)
    r = LINE_WIDTH * ppu
    ring = np.clip(r + 0.5 - d, 0, 1) * outside
    ring = ring[pad:-pad, pad:-pad] * LINE
    return np.dstack([LINE_BGR[None, None, :] * ring[..., None], ring]).astype(np.float32)


def shadow(alpha, ppu):
    """The drop shadow of a sheet (alpha 0..1), as premultiplied BGRA, faded out towards the picture's
    border so it is not cut there."""
    dx, dy = (int(round(v * ppu)) for v in SHADOW_OFFSET)
    pad = int(math.ceil(4 * SHADOW_BLUR * ppu)) + max(dx, dy) + 2
    a = _padded(alpha.astype(np.float32), pad)
    moved = np.zeros_like(a)
    moved[dy:, dx:] = a[:a.shape[0] - dy, :a.shape[1] - dx]
    soft = cv2.GaussianBlur(moved, (0, 0), SHADOW_BLUR * ppu)[pad:-pad, pad:-pad]
    h, w = alpha.shape
    fade = 1.5 * ppu
    ramp_x = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / fade, 0, 1)
    ramp_y = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / fade, 0, 1)
    sh = soft * SHADOW * np.minimum(ramp_y[:, None], ramp_x[None, :])
    return np.dstack([SHADOW_BGR[None, None, :] * sh[..., None], sh]).astype(np.float32)


def over(dst, src):
    """Premultiplied src over dst, the same size."""
    dst[:] = src + dst * (1 - src[..., 3:4])


def lay(dst, sheet, ppu=X, card=False):
    """A sheet (premultiplied, the size of dst) laid on dst with its shadow and outline; a card (lying
    on the board beneath, whose own line and shadow show round it) without them."""
    if not card:
        a = sheet[..., 3]
        over(dst, shadow(a, ppu))
        over(dst, line(a, ppu))
    over(dst, sheet)
