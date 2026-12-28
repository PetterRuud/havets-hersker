"""Fits each row of the fort to the original's outline: from a quick render of each row's first
frame at the original's scale (render_fort.py ... fit, every row shrunk by FIT_SHRINK about the
anchor so none runs off its frame), the scale that makes the outline as wide or as tall as the original's (whichever is
reached first) and the shift that puts its left edge and its foot where the original's are. The
original's fort fills its frame from the left edge and grows to the right with its size.

    PYTHON -I fit_fort.py OUT_DIR/fort_fit.png
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FW, FH = 92, 67
ANCHOR = (46.0, 40.0)
FIT_SHRINK = 0.7  # render_fort.py's, the scale of the fit's render


def bbox(alpha):
    ys, xs = np.nonzero(alpha > 0.25)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def main():
    mine = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED)[:, :, 3].astype(np.float32) / 255.0
    orig = cv2.imread(os.path.join(ROOT, "assets", "battle", "fort.png"), cv2.IMREAD_UNCHANGED)[:, :, 3].astype(np.float32) / 255.0
    fits = {}
    for row in range(8):
        sl = (slice(row * FH, (row + 1) * FH), slice(0, FW))
        x0, y0, x1, y1 = bbox(mine[sl])
        X0, Y0, X1, Y1 = bbox(orig[sl])
        k = min((X1 - X0) / (x1 - x0), (Y1 - Y0) / (y1 - y0))
        ax, ay = ANCHOR
        sx = X0 - (ax + k * (x0 - ax))
        sy = Y1 - (ay + k * (y1 - ay))
        fits[str(row)] = [round(float(k * FIT_SHRINK), 4), round(float(sx), 2), round(float(sy), 2)]
        print("row %d  mine %s  orig %s  -> k %.3f shift %+.1f %+.1f" % (row, (x0, y0, x1, y1), (X0, Y0, X1, Y1), k, sx, sy))
    json.dump(fits, open(os.path.join(HERE, "fort_fit.json"), "w"), indent=1)


main()
