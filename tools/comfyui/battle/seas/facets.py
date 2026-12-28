"""The battle seas' facets as a map the game's moving water reads (src/view/battle/sea_water.gdshader).

    python -I tools/comfyui/battle/seas/facets.py 3 [22 ...]      # or: all

First, a picture (about 2 s): Blender -b -P tools/comfyui/battle/seas/build.py -- NN facets=1
(facets.sh does both.) Writes assets/battle/back/ny/facets/bbackNN.webp (lossless), as large as the picture
(2048 x 1536): red and green are the middle of the facet the pixel lies in, over the field's width
and height, so the swell lights a facet as one; blue is 255 where the picture shows open water. That
is the triangulation's sea less what the picture draws over it (surf, piers, trees, sheds), told by
colour, as the seas are blue throughout (blue at least WET over red).
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BACK = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "assets", "battle", "back", "ny"))
W, H = 1024, 768
SCALE = 2
WET = 28


def facets(n):
    data = np.load(os.path.join(HERE, "work", "%02d" % n, "facets.npz"))
    points, sea = data["points"], data["sea"]
    out = np.zeros((H * SCALE, W * SCALE, 3), np.uint8)
    for f in sea:
        corners = points[f]
        cx, cy = corners.mean(0)
        colour = (255, int(round(np.clip(cy / H, 0, 1) * 255)), int(round(np.clip(cx / W, 0, 1) * 255)))
        cv2.fillConvexPoly(out, np.round(corners * SCALE * 16).astype(np.int32), colour, cv2.LINE_8, 4)
    picture = cv2.imread(os.path.join(BACK, "x4", "bback%02d.jpg" % n)).astype(np.int32)
    wet = ((picture[..., 0] - picture[..., 2]) >= WET).astype(np.uint8)
    wet = cv2.medianBlur(wet, 5)
    out[wet == 0] = 0
    file = os.path.join(BACK, "facets", "bback%02d.webp" % n)
    os.makedirs(os.path.dirname(file), exist_ok=True)
    Image.fromarray(out[..., ::-1]).save(file, lossless=True, quality=100, method=6)
    print("%02d  %d facets  %.0f %% water  %d KB" % (n, len(sea), (out[..., 0] > 0).mean() * 100, os.path.getsize(file) // 1024))


for n in range(1, 41) if "all" in sys.argv[1:] else [int(a) for a in sys.argv[1:]]:
    facets(n)
