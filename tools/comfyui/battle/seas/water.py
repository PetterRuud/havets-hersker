"""What the game's moving water (src/view/battle/sea_water.gdshader) needs beside a battle sea's picture.

    PYTHON -I tools/comfyui/battle/seas/water.py waves            the wind sea, one tile for all
    PYTHON -I tools/comfyui/battle/seas/water.py NN [NN ...]      (or all) where the water lies and how deep, per picture

waves writes assets/battle/back/ny/waves.png, 512 x 512, a tile of 256 of the original's pixels: a wind sea made from its
spectrum, the wind along x. Red: its slope along the wind (128 level). Green: the glints on its
crests, thin broken lines. Blue: its height (128 the middle).

NN writes assets/battle/back/ny/water/bbackNN.webp, 1024 x 768, from sea_view.py's render and ground.py's ground. Red: how
far a point is from the edge of the open water, 128 on it, 8 a pixel, more on the water. Green: how much of the ground
shows through the water. A pier, a tree or a hall is not open water.
"""
import os
import sys

import cv2
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
NY = os.path.join(HERE, "..", "..", "..", "..", "assets", "battle", "back", "ny")
PAD, K = 24, 2


def waves(size=256.0, n=512, longest=24.0, seed=5):
    rng = np.random.default_rng(seed)
    k = 2 * np.pi * np.fft.fftfreq(n, size / n)
    kx, ky = np.meshgrid(k, k)
    kk = np.hypot(kx, ky)
    kk[0, 0] = 1
    p = np.exp(-1.25 * (2 * np.pi / longest / kk) ** 2) / kk ** 4.0 * (0.02 + (np.abs(kx) / kk) ** 4) * np.exp(-(kk * 0.7) ** 2)
    p[0, 0] = 0
    f = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) * np.sqrt(p)
    z, slope = np.fft.ifft2(f).real, np.fft.ifft2(1j * kx * f).real
    # A glint is a thin line along the top of a wave of the longer sort, broken where a noise of its own is low.
    g = f * np.exp(-(kk * 1.5) ** 2)
    top, lean, bend = np.fft.ifft2(g).real, np.fft.ifft2(1j * kx * g).real, np.fft.ifft2(-kx ** 2 * g).real
    off = lean / np.minimum(bend, -bend.std() * 0.3)              # how far the crest is, in the original's pixels
    r = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) * np.exp(-(kk * 1.6) ** 2)
    r = np.fft.ifft2(r).real
    broken = np.clip(r / r.std() * 0.9 + 0.35, 0, 1)
    line = np.exp(-(off / 0.62) ** 2) * (bend < 0) * np.clip((top / top.std() - 0.35) / 0.9, 0, 1) * broken
    out = np.stack([128 + 127 * z / z.std() / 3.2, 255 * np.clip(line * 1.5, 0, 1), 128 + 127 * slope / slope.std() / 3.2], -1)     # B, G, R
    cv2.imwrite(os.path.join(NY, "waves.png"), np.clip(out, 0, 255).round().astype(np.uint8))


def lie(n):
    open_ = cv2.imread(os.path.join(HERE, "renders", "bback%02d_open.png" % n), cv2.IMREAD_GRAYSCALE) > 127
    d = (ndimage.distance_transform_edt(open_) - ndimage.distance_transform_edt(~open_)).astype(np.float32) / 2
    d = cv2.resize(d, (1024, 768), interpolation=cv2.INTER_AREA)
    shelf = np.load(os.path.join(HERE, "work", "%02d" % n, "ground.npz"))["shelf"][PAD * K:-PAD * K, PAD * K:-PAD * K]
    shelf = cv2.GaussianBlur(cv2.resize(shelf, (1024, 768), interpolation=cv2.INTER_AREA), (0, 0), 2.0)
    out = np.dstack([np.zeros_like(shelf), shelf, np.clip(128 + 8 * d, 0, 255).round().astype(np.uint8)])
    os.makedirs(os.path.join(NY, "water"), exist_ok=True)
    cv2.imwrite(os.path.join(NY, "water", "bback%02d.webp" % n), out, [cv2.IMWRITE_WEBP_QUALITY, 101])


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["waves"]:
        waves()
    else:
        for n in range(1, 41) if args == ["all"] else [int(a) for a in args]:
            lie(n)
