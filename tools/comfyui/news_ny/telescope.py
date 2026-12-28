"""The telescope films ESCRC01..07 for Grafikk: ny ("the lookout has discovered a harbour", the
large news board, by the town's kind): the town's land seen through a spyglass, a round view on black
that slides from left to right while the land in it pans the same way.

The originals are not a 3D flight but the town's own MBACK picture (ground 0 of the town's set:
ESCRC01..07 are sets 0..6, World.town_kind) panned behind a moving circle. Read from the packs by
template matching (2026-12-12): the land is MBACK at 0.305 of its size, its middle at MBACK y 233 and
x 180 + 5.29 a frame; the circle is 130 across, its middle at y 70.5 and x 69.5 + 1.96 a frame; frame
50 is Smacker's ring frame (the first picture again). Here the land is the town views' render of the
same ground (assets/town/ny/views/[sS/]view00*.jpg, its 4:3 middle MBACK at 2.4 times, with its
wings), and frame 50 is a real frame going on with the pan: ny's news films have no ring frame
(FilmStrip.NY_RING_FILMS). Sets 4 and 5 draw sets 0 and 3's views, as the town does (Plots.SET_LOOK).

    PYTHON -I tools/comfyui/news_ny/telescope.py [OUT_DIR] [scale=3]

writes OUT_DIR/escrc0N/NNN.png (default tools/comfyui/news_ny/out/news), 720 x 432 at scale 3.
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
VIEWS = os.path.join(ROOT, "assets", "town", "ny", "views")
# The film by number and the folder of its set's views (set 4 draws set 0's, set 5 set 3's).
FILMS = {1: "", 2: "s1", 3: "s2", 4: "s3", 5: "", 6: "s3", 7: "s6"}
FRAMES = 51
PW, PH = 240, 144
LAND_SCALE = 0.305          # film pixels per MBACK pixel
LAND_X0, LAND_STEP, LAND_Y = 180.0, 5.29, 233.0
CIRCLE_X0, CIRCLE_STEP, CIRCLE_Y, CIRCLE_R = 69.5, 96.0 / 49.0, 70.5, 65.0
VIEW_SCALE = 2.4            # the views' 4:3 middle is MBACK at 2.4 times
WING = 1280                 # the left wing's width: MBACK x 0 is panorama x WING


def panorama(folder):
    parts = [cv2.imread(os.path.join(VIEWS, folder, "view00%s.jpg" % p), cv2.IMREAD_COLOR) for p in ("_left", "", "_right")]
    for p in parts:
        assert p is not None, folder
    return np.hstack(parts)


def lens_mask(w, h, cx, cy, r, ss=4):
    """The round view: 1 inside, 0 outside, its edge antialiased; the light falls off a little
    towards the rim, as through a glass."""
    yy, xx = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32)
    d = np.hypot((xx + 0.5) / ss - cx, (yy + 0.5) / ss - cy)
    inside = (d <= r).astype(np.float32)
    inside = cv2.resize(inside, (w, h), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) / r
    fall = 1.0 - 0.22 * np.clip(d, 0, 1) ** 3
    return inside * fall


def film(number, out_dir, scale):
    pano = panorama(FILMS[number])
    q = scale * LAND_SCALE / VIEW_SCALE      # output pixels per panorama pixel
    small = cv2.resize(pano, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    w, h = int(PW * scale), int(PH * scale)
    folder = os.path.join(out_dir, "escrc%02d" % number)
    os.makedirs(folder, exist_ok=True)
    for f in range(FRAMES):
        cx = CIRCLE_X0 + CIRCLE_STEP * f
        land_x = LAND_X0 + LAND_STEP * f
        # Output (u, v) shows panorama-small (u + ox, v + oy).
        ox = q * (WING + VIEW_SCALE * land_x) - scale * cx
        oy = q * VIEW_SCALE * LAND_Y - scale * CIRCLE_Y
        m = np.float32([[1, 0, ox], [0, 1, oy]])
        view = cv2.warpAffine(small, m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        mask = lens_mask(w, h, scale * cx, scale * CIRCLE_Y, scale * CIRCLE_R)
        img = (view.astype(np.float32) * mask[:, :, None]).round().clip(0, 255).astype(np.uint8)
        cv2.imwrite(os.path.join(folder, "%03d.png" % f), img)
    print("TELESCOPE escrc%02d (%s): %d frames" % (number, FILMS[number] or "set 0", FRAMES))


def main():
    args = [a for a in sys.argv[1:] if "=" not in a]
    opts = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    out_dir = os.path.abspath(args[0]) if args else os.path.join(HERE, "out", "news")
    scale = int(opts.get("scale", 3))
    for number in FILMS:
        film(number, out_dir, scale)


if __name__ == "__main__":
    main()
