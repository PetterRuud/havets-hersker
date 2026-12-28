"""The game's title, HAVETS HERSKER, as the start menu and the hall of fame show it in "Grafikk: ny":
the original's lettering (DBACK1, assets/menu/back.png) traced at four times its pixels, its edges
cut to short straight runs (the overhaul's facets) so it is crisp where the old picture is dithered,
filled cream (lighter at the top, as the original's), with a thin dark outline and a dark brown
glow of its own in place of the original's grainy one. The glow is as dark and wide as the original's
(2026-12-12): with the first cut's soft one, the cream letters faded into the overhaul's lighter
paper. dialogs_ny.py lays it on the boards that carry it
(spec "logo").

The other Nordic editions have titles of their own, HAVETS VARGAR, HAVETS HERRE and MERIEN VALTIAS, in the
same lettering: each is traced from its own DBACK1, which tools/original_languages.gd puts in
assets/{sv,da,fi}/menu/back.png (not tracked), and laid where that edition's picture has it (PLACES).

    PYTHON -I tools/comfyui/ui/logo.py OUT.png [sv|da|fi]     # the layer alone, on the parchment's colour
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = "menu/back.png"
# The other editions, and where their BOX's corner lies on the pictures it is not at the Norwegian title's place
# on (measured against each edition's DBACK1).
PLACES = {
    "sv": {"hall": (48, 9), "credits": (38, 15)},
    "da": {"hall": (50, 7), "credits": (39, 14)},
    "fi": {"back": (36, 10), "back2": (36, 10), "hall": (36, 8), "credits": (37, 14)},
}
# The lettering's box on the 640 x 480 screen (the swash of the second H reaches 582 and 107).
BOX = (50, 10, 600, 112)
# The Finnish M begins further left, with its glow.
BOXES = {"fi": (36, 10, 600, 112)}
X = 4
THRESHOLD = 188  # the letters' brightness against the glow round them
SMOOTH = 2.6  # pixels at 4x, before the threshold
FACET = 1.6  # pixels at 4x: how far a straight run may stray from the traced edge
CREAM_TOP = np.array([222, 244, 250], np.float32) / 255.0  # BGR
CREAM_BOTTOM = np.array([160, 204, 228], np.float32) / 255.0
LINE_BGR = np.array([0.05, 0.10, 0.16], np.float32)
LINE_W = 0.8  # units
GLOW_BGR = np.array([0.03, 0.08, 0.15], np.float32)
GLOW_GROW = 3.6  # units
GLOW_BLUR = 4.0
GLOW_ALPHA = 0.9

_layers = {}


def folder(language=""):
    """The assets of a language: the Norwegian's are the game's own."""
    return ROOT / "assets" / language


def mask(language=""):
    """The letters at four times the pixels over BOX, 0..1, their edges straight runs."""
    im = cv2.imread(str(folder(language) / SOURCE)).astype(np.float32)
    x0, y0, x1, y1 = BOXES.get(language, BOX)
    lum = im[y0:y1, x0:x1] @ np.float32([0.114, 0.587, 0.299])
    big = cv2.resize(lum, None, fx=X, fy=X, interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), SMOOTH)
    m = (big > THRESHOLD).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i][4] > 400:
            keep[lab == i] = 1
    contours, hierarchy = cv2.findContours(keep, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = np.zeros(keep.shape, np.uint8)
    polys = [cv2.approxPolyDP(c, FACET, True) for c in contours]
    # Outer outlines filled, holes (the A's and R's counters) cut out again.
    for i, poly in enumerate(polys):
        hole = hierarchy[0][i][3] >= 0
        cv2.fillPoly(out, [poly * 16], 0 if hole else 255, cv2.LINE_AA, 4)
    return out.astype(np.float32) / 255.0


def layer(language=""):
    """The title over BOX at four times the pixels, premultiplied BGRA, glow and outline included."""
    if language in _layers:
        return _layers[language]
    a = mask(language)
    h, w = a.shape
    letters = (a > 0.5).astype(np.uint8)
    outside = 1 - letters
    d = cv2.distanceTransform(outside, cv2.DIST_L2, 5)
    ring = np.clip(LINE_W * X + 0.5 - d, 0, 1) * outside
    grown = np.clip(GLOW_GROW * X + 0.5 - d, 0, 1)
    glow = cv2.GaussianBlur(grown, (0, 0), GLOW_BLUR * X) * GLOW_ALPHA
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    cream = CREAM_TOP[None, None, :] * (1 - t) + CREAM_BOTTOM[None, None, :] * t
    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = GLOW_BGR * glow[..., None]
    out[..., 3] = glow
    for colour, alpha in ((LINE_BGR, ring), (None, a)):
        rgb = cream * alpha[..., None] if colour is None else colour[None, None, :] * alpha[..., None]
        out[..., :3] = rgb + out[..., :3] * (1 - alpha[..., None])
        out[..., 3] = alpha + out[..., 3] * (1 - alpha)
    _layers[language] = out
    return out


if __name__ == "__main__":
    f = layer(*sys.argv[2:3])
    bg = np.ones_like(f[..., :3]) * np.float32([132.8, 183.4, 214.5]) / 255.0
    rgb = f[..., :3] + bg * (1 - f[..., 3:4])
    cv2.imwrite(sys.argv[1], np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8))
