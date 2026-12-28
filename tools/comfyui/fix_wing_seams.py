"""Repairs the seams of wings made by extend_picture.py before 2026-12-08. Its blend copied the
neighbour's first BLEND columns into each step's edge instead of fading towards the neighbour, so every
join (the picture and the first step, and step and step) repeated a BLEND-pixel strip: the wing's edge
column is the neighbour's column 23. Here the painted columns under that blend are worked back out
(the blend was linear and is known exactly), as far as they can be (towards the copied end they cannot),
and the last few columns fade to the neighbour's edge column instead (extend_picture.seam).

    PYTHON -I tools/comfyui/fix_wing_seams.py THEN.png NOW.png LEFT.png RIGHT.png

THEN is the picture as it was when the wings were painted (the first step's blend used it), NOW the
picture as the game draws it (the first seam fades to it). The wings are written over in place. Each
wing is square steps of half the picture's height, laid outwards (extend_picture.side).
"""
import sys

import cv2
import numpy as np

BLEND = 24
# Columns from the seam that are faded rather than worked back out (the blend's weight on the painted
# columns is too small there to undo: three columns, where it is under an eighth).
FADE = 3


def fix_left(wing, picture_then, picture_now, step):
    w = wing.astype(np.float32)
    t = np.linspace(0, 1, BLEND)
    end = w.shape[1]
    while end > BLEND:
        if end == w.shape[1]:
            copied, edge = picture_then[:, :BLEND], picture_now[:, 0]
        else:
            copied, edge = w[:, end:end + BLEND].copy(), w[:, end]
        cols = w[:, end - BLEND:end]
        keep = BLEND - FADE
        painted = (cols[:, :keep] - copied[:, :keep] * t[None, :keep, None]) / (1 - t[None, :keep, None])
        cols[:, :keep] = painted
        u = np.linspace(0, 1, FADE + 1)[1:][None, :, None]
        cols[:, keep:] = painted[:, -1:] * (1 - u) + edge[:, None] * u
        end -= step
    return np.clip(w, 0, 255).astype(np.uint8)


def fix_right(wing, picture_then, picture_now, step):
    w = wing.astype(np.float32)
    t = np.linspace(0, 1, BLEND)
    start = 0
    while start < w.shape[1] - BLEND:
        if start == 0:
            copied, edge = picture_then[:, -BLEND:], picture_now[:, -1]
        else:
            copied, edge = w[:, start - BLEND:start].copy(), w[:, start - 1]
        cols = w[:, start:start + BLEND]
        painted = (cols[:, FADE:] - copied[:, FADE:] * (1 - t[None, FADE:, None])) / t[None, FADE:, None]
        cols[:, FADE:] = painted
        u = np.linspace(1, 0, FADE + 1)[:-1][None, :, None]
        cols[:, :FADE] = painted[:, :1] * (1 - u) + edge[:, None] * u
        start += step
    return np.clip(w, 0, 255).astype(np.uint8)


def main():
    then = cv2.imread(sys.argv[1]).astype(np.float32)
    now = cv2.imread(sys.argv[2]).astype(np.float32)
    step = then.shape[0] // 2
    left = cv2.imread(sys.argv[3])
    right = cv2.imread(sys.argv[4])
    # The left wing is the outermost steps' last columns: its seams lie a whole step apart from the
    # picture's edge inwards.
    cv2.imwrite(sys.argv[3], fix_left(left, then, now, step))
    cv2.imwrite(sys.argv[4], fix_right(right, then, now, step))
    print("mended", sys.argv[3], sys.argv[4])


if __name__ == "__main__":
    main()
