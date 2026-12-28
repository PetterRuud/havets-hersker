"""Cuts a 32:9 town view render (tools/blender/town_view.py) into the game's picture and its two wings
for wide windows: the 4:3 middle, and each side as wide as SideWings.SHARE of it (853 / 1024; at
1152 high that is 1280, within half a pixel). The cuts lie on one render, so the joins are seamless.

    PYTHON -I tools/comfyui/town/slice_view.py WIDE.png OUT_STEM

writes OUT_STEM.jpg, OUT_STEM_left.jpg and OUT_STEM_right.jpg (JPEG at quality 94: a quarter of the
PNG's size and alike on the flat facets, the user's choice of 2026-12-09). With WIDE's depth beside it
(WIDE with _depth before .png, town_view.py) it writes OUT_STEM_depth.png too: the 4:3 middle of the
objects' depth, its 16 bits as the red (high byte) and green (low byte) of an 8-bit picture, as Godot
reads 16-bit PNGs as 8-bit (Plots.VIEW_DEPTH_SHADER).
"""
import os
import numpy as np
import sys

import cv2

wide = cv2.imread(sys.argv[1])
h, w = wide.shape[:2]
middle = h * 4 // 3
side = (w - middle) // 2
assert w == middle + 2 * side, (w, middle, side)
stem = sys.argv[2]
JPEG = [cv2.IMWRITE_JPEG_QUALITY, 94]
cv2.imwrite(stem + "_left.jpg", wide[:, :side], JPEG)
cv2.imwrite(stem + ".jpg", wide[:, side:side + middle], JPEG)
cv2.imwrite(stem + "_right.jpg", wide[:, side + middle:], JPEG)
depth_path = sys.argv[1][:-4] + "_depth.png"
if os.path.exists(depth_path):
    depth = cv2.imread(depth_path, cv2.IMREAD_UNCHANGED)
    assert depth.dtype == np.uint16 and depth.shape == (h, w), (depth.dtype, depth.shape)
    middle_depth = depth[:, side:side + middle]
    packed = np.dstack([np.zeros_like(middle_depth, np.uint8), (middle_depth & 255).astype(np.uint8), (middle_depth >> 8).astype(np.uint8)])
    cv2.imwrite(stem + "_depth.png", packed, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("depth", middle_depth.min(), middle_depth.max())
print("cut", w, "x", h, "into", side, middle, side)
