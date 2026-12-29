"""The sky behind the round screen's masts, for round_flags.py: rows of white cumulus on deep blue, paler down to the horizon.

    PYTHON -I tools/comfyui/films_ny/round_sky.py OUT.png

writes 1280 x 768, the picture's own two pixels to one of the original's; the horizon is at 760. Where clouds lie, and how
thick, is round_sky.json's coarse reading of SBACK (64 x 38 cells for 640 x 380 pixels, 0 blue to 9 white); their puffs, torn
edges and light are noise, and the blues and whites of each height are SBACK's darkest, middle and lightest there.
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W, HORIZON, EDGE = 1280, 760, 16
# The row, and the colours there of open sky, of thin cloud and of lit cloud.
COLOURS = [(0, (20, 60, 140), (112, 148, 200), (236, 242, 250)), (120, (40, 86, 166), (118, 150, 200), (238, 243, 250)), (240, (50, 96, 171), (110, 146, 197), (230, 238, 248)),
           (360, (54, 100, 173), (110, 149, 200), (222, 232, 245)), (480, (74, 116, 180), (134, 166, 208), (220, 231, 245)), (600, (112, 148, 199), (156, 184, 216), (222, 232, 245)),
           (720, (165, 190, 220), (196, 214, 234), (226, 234, 246)), (768, (178, 199, 224), (204, 219, 236), (220, 230, 242))]


def gradient_noise(cell, seed, x, y):
    """Smooth noise about 0, cell pixels to a lump, at points given in pixels."""
    rnd = np.random.RandomState(seed)
    n = int(4096 / cell) + 8
    turn = rnd.uniform(0, 2 * np.pi, (n, n))
    gx, gy = np.cos(turn), np.sin(turn)
    x, y = x / cell + 3.1, y / cell + 3.7
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j

    def corner(a, b):
        return gx[(j + b) % n, (i + a) % n] * (fx - a) + gy[(j + b) % n, (i + a) % n] * (fy - b)
    u, v = (t * t * t * (t * (t * 6 - 15) + 10) for t in (fx, fy))
    return ((corner(0, 0) * (1 - u) + corner(1, 0) * u) * (1 - v) + (corner(0, 1) * (1 - u) + corner(1, 1) * u) * v) * 1.5


def heaps(cover, rnd):
    """Rounded puffs heaped where the clouds lie, each lit from the upper left; the lower ones stand before the upper. Returns
    how white, 0 to 1, and how much of the sky they hide."""
    high, wide = 768 + 2 * EDGE, W + 2 * EDGE
    white, hidden = np.zeros((high, wide), np.float32), np.zeros((high, wide), np.float32)
    thick = cv2.resize(cover, (W, HORIZON), interpolation=cv2.INTER_CUBIC)
    puffs = []
    while len(puffs) < 7000:
        x, y = rnd.uniform(0, W), rnd.uniform(0, HORIZON - 8)
        t = thick[int(y), int(x)]
        if rnd.uniform() < np.clip((t - 0.26) * 1.9, 0, 1) ** 1.3:
            far = 0.3 + 0.7 * ((HORIZON - y) / HORIZON) ** 0.75
            # Big ones where the cloud is thick, crumbs at its edge.
            puffs.append((y, x, (7.0 + 34 * rnd.uniform() ** 2.2 * (0.35 + 0.8 * t)) * far, t))
    for y, x, r, t in sorted(puffs):
        r2 = r * 1.25
        x0, x1, y0, y1 = int(x - r2) + EDGE, int(x + r2) + EDGE + 2, int(y - r2 * 0.8) + EDGE, int(y + r2 * 0.8) + EDGE + 2
        x0, x1, y0, y1 = max(x0, 0), min(x1, wide), max(y0, 0), min(y1, high)
        if x0 >= x1 or y0 >= y1:
            continue
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        u, w = (gx - EDGE - x) / r, (gy - EDGE - y) / (r * 0.8)
        d = np.sqrt(u * u + w * w)
        # Firm above, melting into the cloud below.
        a = np.clip((1.2 - d) / (0.45 + 0.35 * np.clip(w, 0, 1)), 0, 1)
        a = a * a * (3 - 2 * a) * (0.3 + 0.55 * min(t * 1.2, 1))
        shade = np.clip(t * 0.86 + 0.09 - (0.55 * u + 0.83 * w) * (0.13 + 0.1 * t), 0, 1)
        white[y0:y1, x0:x1] = white[y0:y1, x0:x1] * (1 - a) + shade * a
        hidden[y0:y1, x0:x1] = 1 - (1 - hidden[y0:y1, x0:x1]) * (1 - a)
    return white / np.maximum(hidden, 1e-3), hidden


def main():
    cover = np.array([[int(c) for c in row] for row in json.load(open(os.path.join(HERE, "round_sky.json")))["cover"]], np.float32) / 9
    cover = np.clip(cv2.GaussianBlur(cv2.resize(cover, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), (0, 0), 2.0), 0, 1)
    low = np.linspace(0, 1, len(cover))[:, None] ** 1.5
    cover = np.clip(cover + 1.1 * low * (cover - cv2.GaussianBlur(cover, (0, 0), 14)) - 0.06 * low, 0, 1).astype(np.float32)
    y, x = np.mgrid[-EDGE:768 + EDGE, -EDGE:W + EDGE].astype(np.float32)
    rise = np.clip((HORIZON - y) / HORIZON, 0.02, 1)
    # Lumps are smaller and flatter towards the horizon.
    k = 0.42 + 0.58 * rise ** 0.7
    X, Y = (x - W / 2) / k + 2400, y / k * 1.05 + 400
    pull = lambda seed, first, n: sum(gradient_noise(first / 2 ** o, seed + o, X, Y) * 0.55 ** o for o in range(n))  # noqa: E731
    warp = lambda im, px, py: cv2.remap(im, (x + EDGE + px * k).astype(np.float32), (y + EDGE + py * k).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
    # The haze between the clouds.
    at = ((x + pull(11, 130, 4) * 17 * k) / W * cover.shape[1] - 0.5).astype(np.float32), ((y + pull(23, 130, 4) * 15 * k) / HORIZON * cover.shape[0] - 0.5).astype(np.float32)
    haze = cv2.remap(cover, *at, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    soft = sum(gradient_noise(cell, 70 + o, X, Y * 1.4) * 0.62 ** o for o, cell in enumerate((200, 100, 50, 25, 12, 6)))
    v = np.clip(haze, 0, 1) * 0.92 + 0.03 + soft * 0.13 * np.clip(rise * 2, 0.2, 1)
    # The clouds, their round edges torn a little.
    white, hidden = heaps(cover, np.random.RandomState(5))
    px, py = pull(31, 34, 4) * 9.0, pull(47, 34, 4) * 7.5
    white, hidden = warp(white, px, py), warp(hidden, px, py)
    air = 0.3 + 0.7 * np.clip(rise * 2.2, 0, 1)
    white += soft * 0.07 * air
    v = np.clip(v + (white - v) * np.clip(hidden, 0, 1) * (0.55 + 0.45 * air), 0, 1)[..., None]
    rows = [c[0] for c in COLOURS]
    dark, thin, lit = (np.stack([np.interp(y[:, 0], rows, [c[i][q] for c in COLOURS]) for q in range(3)], -1)[:, None] for i in (1, 2, 3))
    out = np.where(v < 0.5, dark + (thin - dark) * v * 2, thin + (lit - thin) * (v * 2 - 1))
    cv2.imwrite(sys.argv[1], np.clip(out[EDGE:-EDGE, EDGE:-EDGE, ::-1], 0, 255).astype(np.uint8))
    print("SKY", sys.argv[1])


main()
