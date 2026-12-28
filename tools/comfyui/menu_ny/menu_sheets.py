"""The start menu's pictures that are not boards, for Grafikk: ny, into assets/menu/ny/x4/ (Style.art
draws them in the originals' place; the boards are tools/comfyui/ui/dialogs_ny.py's menu_*):

- credits.jpg (CR_BACK, credits.png): the pirate painted from credits_render.py's scene (papers_ny, issue #93)
  in the original's red and gold, the painting's brightness matched to the original's figure quantile by
  quantile and coloured through its colours from dark to light, over a faceted ground whose facets take
  the original's tones beneath them, with a few dark chart lines across it as the original's map has,
  and the title (tools/comfyui/ui/logo.py) where the original has it, each Nordic edition's its own. A half-scale JPEG (1280 x 960),
  as the other full-screen pictures.
- sound_arrows.png (the sound and settings boards' and the Chronik's arrows): frames 2 and 3 of the
  overhaul's arrows (assets/ui/ny/x4/arrows.png, read only), which are the original's two.

    PYTHON -I tools/comfyui/menu_ny/menu_sheets.py [credits] [arrows]
"""
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import logo  # noqa: E402

OUT = ROOT / "assets/menu/ny/x4"
PIRATE = ROOT / "tools/comfyui/papers_ny/paint/pirate.jpg"
SCALE = 2  # the JPEG's pixels per screen unit
CREDITS_LOGO = (31, 13)  # the title's box corner on CR_BACK (measured against DBACK1's)
# The original's figure: its outline on the screen, whose brightness the painting takes, and the colours it goes through
# from dark to light (measured there: a red man, a golden gun and collar), without the greens of its dither.
FIGURE = [(205, 290), (240, 200), (275, 140), (330, 110), (400, 130), (440, 200), (455, 170), (500, 165), (510, 220), (485, 415), (470, 420),
          (480, 345), (400, 440), (340, 479), (130, 479), (110, 440), (140, 345), (205, 330)]
RAMP = [(0, 0, 4), (0, 0, 56), (0, 12, 96), (0, 24, 142), (4, 52, 164), (14, 88, 180), (34, 126, 196), (86, 166, 220), (150, 206, 240)]
LIGHT = 1.25    # a little lighter than it, as flat facets have no glints
PLACE = (0.82, 58, 480)     # how large the painting is laid, its left edge and its foot: the hat stands under the title
FACET = 34  # screen units between the ground's facet points
LINES = 7  # dark chart lines across the ground


def lum(bgr):
    return bgr.astype(np.float32) @ np.float32([0.114, 0.587, 0.299])


def ramp():
    """RAMP at every brightness, 0..255."""
    at = lum(np.float32(RAMP))
    return np.stack([np.interp(np.arange(256), at, np.float32(RAMP)[:, c]) for c in range(3)], 1).astype(np.float32)


def match(values, reference):
    """values' brightness moved to reference's distribution, quantile by quantile."""
    q = np.linspace(0, 100, 101)
    return np.interp(values, np.percentile(values, q), np.percentile(reference, q))


def facets(original, w, h, rng):
    """A ground of flat triangles, each the original's mean colour beneath it, a little varied."""
    small = cv2.resize(original, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    soft = cv2.GaussianBlur(small, (0, 0), 10 * SCALE)
    step = FACET * SCALE
    pts = []
    for gy in range(-1, int(h / step) + 2):
        for gx in range(-1, int(w / step) + 2):
            pts.append((min(max((gx + rng.uniform(0.15, 0.85)) * step, 0), w - 1),
                        min(max((gy + rng.uniform(0.15, 0.85)) * step, 0), h - 1)))
    pts += [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    sub = cv2.Subdiv2D((0, 0, w, h))
    for p in pts:
        sub.insert((float(p[0]), float(p[1])))
    out = np.zeros((h, w, 3), np.float32)
    for t in sub.getTriangleList():
        tri = np.array(t, np.float32).reshape(3, 2)
        if (tri < -1).any() or (tri[:, 0] > w + 1).any() or (tri[:, 1] > h + 1).any():
            continue
        mask = np.zeros((h, w), np.uint8)
        cv2.fillConvexPoly(mask, np.round(tri * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
        sel = mask > 0
        if not sel.any():
            continue
        colour = soft[sel].mean(0) * rng.uniform(0.86, 1.12)
        a = (mask.astype(np.float32) / 255.0)[..., None]
        out = out * (1 - a) + colour[None, None, :] * a
    return out


def off_green(img):
    """A painting on plain green without it: its colours times their alpha, and the alpha, floats."""
    bgr = img.astype(np.float32)
    other = np.maximum(bgr[..., 0], bgr[..., 2])
    green = bgr[..., 1] - other
    alpha = 1 - np.clip((green - 25) / (np.percentile(green, 40) * 0.85 - 25), 0, 1)
    bgr[..., 1] = np.minimum(bgr[..., 1], other)
    return bgr * alpha[..., None], alpha


def credits():
    original = cv2.imread(str(ROOT / "assets/menu/credits.png"))
    w, h = 640 * SCALE, 480 * SCALE
    rng = random.Random(1997)
    # The ground's tones without the original's title (its light letters and glow painted out).
    x0, y0, x1, y1 = logo.BOX
    lx, ly = CREDITS_LOGO
    title = np.zeros(original.shape[:2], np.uint8)
    box = (slice(ly, ly + y1 - y0), slice(lx, lx + x1 - x0))
    title[box] = (lum(original[box]) > 110).astype(np.uint8) * 255
    title = cv2.dilate(title, np.ones((9, 9), np.uint8))
    ground = facets(cv2.inpaint(original, title, 9, cv2.INPAINT_TELEA), w, h, rng)
    # The chart's lines: long straight strokes across, darker than the ground.
    lines = np.zeros((h, w), np.float32)
    for _ in range(LINES):
        a = rng.uniform(0, math.pi)
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        dx, dy = math.cos(a) * w * 1.5, math.sin(a) * w * 1.5
        cv2.line(lines, (int(cx - dx), int(cy - dy)), (int(cx + dx), int(cy + dy)), 1.0, SCALE, cv2.LINE_AA)
    ground *= (1 - 0.35 * cv2.GaussianBlur(lines, (0, 0), 0.6))[..., None]
    # The figure: the painting's brightness matched to the original's figure, coloured through its ramp.
    painted, alpha = off_green(cv2.imread(str(PIRATE)))
    k, left, foot = PLACE
    size = (round(w * k), round(h * k))
    place = np.zeros((h, w, 4), np.float32)
    x, y = left * SCALE, foot * SCALE - size[1]
    place[y:y + size[1], x:x + size[0]] = cv2.resize(np.dstack([painted, alpha]), size, interpolation=cv2.INTER_AREA)[:, :w - x]
    alpha = place[..., 3]
    figure = lum(place[..., :3] / np.maximum(alpha, 1e-3)[..., None])
    outline = np.zeros(original.shape[:2], np.uint8)
    cv2.fillPoly(outline, [np.int32(FIGURE)], 1)
    reference = cv2.GaussianBlur(lum(original), (0, 0), 0.8)[outline > 0]
    inside = alpha > 0.5
    matched = figure.copy()
    matched[inside] = match(figure[inside], reference) * LIGHT
    lut = ramp()
    coloured = lut[np.clip(matched, 0, 255).astype(int)]
    out = ground * (1 - alpha[..., None]) + coloured * alpha[..., None]
    # A dark vignette at the foot, where the original fades to black under the cannon.
    fade = np.clip((np.arange(h) / h - 0.78) / 0.22, 0, 1)[:, None, None] * 0.45
    out *= 1 - fade
    titled(out, "", CREDITS_LOGO)
    for language, places in logo.PLACES.items():
        if (logo.folder(language) / logo.SOURCE).exists():
            titled(out, language, places["credits"])


def titled(picture, language, at):
    """The picture under an edition's title, written among that language's assets."""
    out = picture.copy()
    # From logo.py's four times down to the JPEG's two.
    layer = logo.layer(language)
    layer = cv2.resize(layer, (layer.shape[1] * SCALE // logo.X, layer.shape[0] * SCALE // logo.X), interpolation=cv2.INTER_AREA)
    lx, ly = at[0] * SCALE, at[1] * SCALE
    region = out[ly:ly + layer.shape[0], lx:lx + layer.shape[1]] / 255.0
    region = layer[..., :3] + region * (1 - layer[..., 3:4])
    out[ly:ly + layer.shape[0], lx:lx + layer.shape[1]] = region * 255.0
    dest = logo.folder(language) / "menu/ny/x4/credits.jpg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest), np.clip(out + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("credits", dest.relative_to(ROOT))


def arrows():
    sheet = cv2.imread(str(ROOT / "assets/ui/ny/x4/arrows.png"), cv2.IMREAD_UNCHANGED)
    cell = (17 * 4, 11 * 4)
    frames = [sheet[0:cell[1], f * cell[0]:(f + 1) * cell[0]] for f in (2, 3)]
    dest = OUT / "sound_arrows.png"
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest), np.hstack(frames), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("arrows", dest.relative_to(ROOT))


if __name__ == "__main__":
    wanted = set(sys.argv[1:]) or {"credits", "arrows"}
    if "credits" in wanted:
        credits()
    if "arrows" in wanted:
        arrows()
