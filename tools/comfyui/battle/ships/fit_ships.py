"""Fits each hull's size and the place of its middle to the original's frames: the outline of a
shadowless render (render_ships.py ... scale=1 noshadow) against the original's ship pixels
(assets/battle/ships_0.png without its dark blue shadow and its pale blue foam), over all 24
headings. For each hull it tries sizes and keeps the one whose best shift overlaps the original
most (the overlap over the union), then writes the size and shift into fit.json.

    PYTHON -I fit_ships.py RENDER.png [write]
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]
F = 79


def original_mask():
    im = cv2.imread(os.path.join(ROOT, "assets", "battle", "ships_0.png"), cv2.IMREAD_UNCHANGED).astype(int)
    b, g, r, a = (im[:, :, i] for i in range(4))
    shadow = (b == 105) & (g == 56) & (r == 0)
    foam = (b > r + 20) & (b >= g)
    return ((a > 0) & ~shadow & ~foam).astype(np.float32)


def main():
    render = sys.argv[1]
    write = "write" in sys.argv[2:]
    fit = json.load(open(os.path.join(HERE, "fit.json")))
    orig = original_mask()
    mine = cv2.imread(render, cv2.IMREAD_UNCHANGED)[:, :, 3].astype(np.float32) / 255.0
    pad = 12
    total = 0.0
    for row, kind in enumerate(HULLS):
        f = fit["hulls"][kind]
        cx, cy = F / 2 + f["dx"], F / 2 + f["dy"]
        best = None
        for k in np.arange(0.8, 1.26, 0.02):
            corr = None
            area_m = area_o = 0.0
            for h in range(24):
                o = orig[row * F:(row + 1) * F, h * F:(h + 1) * F]
                m = mine[row * F:(row + 1) * F, h * F:(h + 1) * F]
                warp = np.float32([[k, 0, cx - k * cx], [0, k, cy - k * cy]])
                m = cv2.warpAffine(m, warp, (F, F), flags=cv2.INTER_LINEAR)
                big = cv2.copyMakeBorder(o, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
                c = cv2.matchTemplate(big, m, cv2.TM_CCORR)
                corr = c if corr is None else corr + c
                area_m += m.sum()
                area_o += o.sum()
            y, x = np.unravel_index(np.argmax(corr), corr.shape)
            inter = corr[y, x]
            iou = inter / (area_m + area_o - inter)
            if best is None or iou > best[0]:
                best = (float(iou), float(k), int(x - pad), int(y - pad))
        iou, k, sx, sy = best
        total += iou
        # The middle moves with the scale about it and then by the shift.
        print("%-9s iou %.3f  size %.3f -> %.3f  shift %+d %+d" % (kind, iou, f["size"], f["size"] * k, sx, sy))
        if write:
            f["size"] = round(f["size"] * k, 4)
            f["dx"] = round(f["dx"] + sx, 2)
            f["dy"] = round(f["dy"] + sy, 2)
    print("mean iou %.3f" % (total / len(HULLS)))
    if write:
        json.dump(fit, open(os.path.join(HERE, "fit.json"), "w"), indent=1)


main()
