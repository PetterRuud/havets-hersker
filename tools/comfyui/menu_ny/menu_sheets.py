"""The start menu's pictures that are not boards, for Grafikk: ny, into assets/menu/ny/x4/ (Style.art
draws them in the originals' place; the boards are tools/comfyui/ui/dialogs_ny.py's menu_*):

- credits.jpg (CR_BACK, credits.png): the pirate painted from credits_render.py's scene (papers_ny, issue #93)
  in the original's red and gold, the painting's brightness matched to the original's figure quantile by
  quantile and coloured through its colours from dark to light, over the old chart in dark red that lies
  behind the original's: rough parchment, its rhumb lines and its dark lands at the original's places,
  and the title (tools/comfyui/ui/logo.py) where the original has it, each Nordic edition's its own. A half-scale JPEG (1280 x 960),
  as the other full-screen pictures.
- sound_arrows.png (the sound and settings boards' and the Chronik's arrows): frames 2 and 3 of the
  overhaul's arrows (assets/ui/ny/x4/arrows.png, read only), which are the original's two.

    PYTHON -I tools/comfyui/menu_ny/menu_sheets.py [credits] [arrows]
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import logo  # noqa: E402
import vellum as V  # noqa: E402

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
# The chart behind him, measured on the original (screen units): its rhumb lines; its lands, the dark ones filled and
# the one at the lower left only a coast; how light it is about some places (middle, reach, by how much); and the
# brightness a fiftieth, a tenth ... of it has.
RHUMBS = [((30, 0), (160, 480)), ((0, 104), (430, 474)), ((0, 308), (640, 118)), ((0, 308), (325, 480)), ((0, 31), (140, 0)), ((112, 0), (480, 440)), ((238, 0), (340, 480)), ((400, 0), (560, 440)),
          ((437, 0), (520, 480)), ((518, 0), (640, 474)), ((604, 0), (640, 250)), ((630, 0), (640, 180)), ((640, 320), (170, 480))]
LANDS = [([(136, 84), (182, 84), (186, 104), (180, 128), (168, 142), (158, 148), (146, 134), (138, 118), (130, 104)], 0.85),
         ([(86, 292), (98, 300), (108, 290), (124, 284), (129, 298), (126, 314), (122, 328), (104, 332), (90, 330), (88, 312)], 0.75),
         ([(536, 388), (560, 372), (592, 368), (602, 392), (596, 424), (612, 446), (604, 480), (492, 480), (500, 446), (520, 424), (534, 408)], 1.0),
         ([(498, 26), (520, 14), (548, 8), (560, 0), (600, 0), (584, 14), (566, 26), (540, 30), (512, 36)], 0.7),
         ([(300, 0), (316, 0), (326, 14), (324, 30), (314, 22), (306, 10)], 0.7), ([(560, 58), (590, 48), (600, 62), (576, 72)], 0.5)]
COAST = [(18, 480), (26, 452), (32, 424), (36, 402), (54, 397), (82, 394), (92, 408), (96, 434), (100, 452), (84, 462), (60, 466), (46, 482)]
LIGHTS = [((20, 260), (90, 110), 0.55), ((575, 200), (80, 60), 0.75), ((150, 30), (130, 40), 0.25), ((60, 430), (50, 40), 0.4), ((430, 270), (70, 60), 0.35), ((300, 120), (60, 30), 0.3),
          ((90, 470), (300, 60), -0.35), ((620, 330), (90, 80), -0.4), ((190, 130), (100, 50), -0.45), ((560, 90), (110, 40), -0.35)]
CHART_RAMP = [(0, 0, 0), (0, 0, 88), (0, 12, 118), (2, 38, 146), (10, 84, 184)]
TONES = ((0, 0), (2, 1), (10, 5), (25, 13), (50, 21), (75, 30), (90, 42), (98, 62), (100, 96))


def lum(bgr):
    return bgr.astype(np.float32) @ np.float32([0.114, 0.587, 0.299])


def ramp(colours=RAMP):
    """The colours at every brightness, 0..255."""
    at = lum(np.float32(colours))
    return np.stack([np.interp(np.arange(256), at, np.float32(colours)[:, c]) for c in range(3)], 1).astype(np.float32)


def match(values, reference):
    """values' brightness moved to reference's distribution, quantile by quantile."""
    q = np.linspace(0, 100, 101)
    return np.interp(values, np.percentile(values, q), np.percentile(reference, q))


def chart(w, h):
    """The old chart the original's pirate stands before: rough parchment in dark red, its lines and its lands."""
    rng = np.random.default_rng([V.SEED, 80])
    k = SCALE
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / k
    # Its roughness, a little longer across than down, lit from the upper left.
    rough = V.fbm(rng, h, w, 26 * k, 40 * k, 6) + 0.45 * V.fbm(rng, h, w, 4 * k, 6 * k, 4) + 0.35 * V.fbm(rng, h, w, 1.2 * k, 1.8 * k, 2)
    rough = rough.astype(np.float32)
    light = (rough - np.roll(rough, (k, k), (0, 1)))
    light = light / light.std()
    clouds = V.fbm(rng, h, w, 90 * k, 130 * k, 4).astype(np.float32)
    tone = 0.6 * light + 0.9 * rough / rough.std() + 0.7 * clouds / clouds.std()
    for (cx, cy), (rx, ry), much in LIGHTS:
        tone += 3.2 * much * np.exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
    order = np.linspace(0, 100, 201)
    lit = np.interp(tone, np.percentile(tone, order), np.interp(order, *zip(*TONES))).astype(np.float32)
    # The lands: their coasts frayed, darkest at the coast, a paler line inside it as an engraver shades it.
    fray = np.dstack([V.fbm(rng, h, w, 9 * k, 9 * k, 5), V.fbm(rng, h, w, 9 * k, 9 * k, 5)]).astype(np.float32)
    fray = fray / fray.std() * 2.2 * k

    def frayed(mask):
        gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
        return cv2.remap(mask, gx + fray[..., 0], gy + fray[..., 1], cv2.INTER_LINEAR)
    for outline, much in LANDS:
        mask = np.zeros((h, w), np.uint8)
        cv2.fillPoly(mask, [np.int32(np.float32(outline) * k * 16)], 255, cv2.LINE_AA, 4)
        mask = frayed(mask.astype(np.float32) / 255)
        deep = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / k
        line = np.exp(-((deep - 7) / 1.1) ** 2) * 0.35 + np.exp(-((deep - 14) / 1.6) ** 2) * 0.2
        lit *= 1 - much * np.clip(cv2.GaussianBlur(mask, (0, 0), 1.2 * k) * (0.95 - line), 0, 1)
        lit *= 1 - 0.45 * much * cv2.GaussianBlur(mask, (0, 0), 7 * k)
    coast = np.zeros((h, w), np.uint8)
    cv2.polylines(coast, [np.int32(np.float32(COAST) * k * 16)], False, 255, 7 * k, cv2.LINE_AA, 4)
    coast = frayed(coast.astype(np.float32) / 255)
    lit *= 1 - 0.95 * np.clip(cv2.GaussianBlur(coast, (0, 0), 1.0 * k) * 1.2, 0, 1)
    # The lines, drawn with a pen that runs dry here and there.
    lines = np.zeros((h, w), np.uint8)
    for a, b in RHUMBS:
        cv2.line(lines, tuple(int(v * k * 16) for v in a), tuple(int(v * k * 16) for v in b), 255, k, cv2.LINE_AA, 4)
    pen = np.clip(0.75 + 0.3 * V.fbm(rng, h, w, 14 * k, 14 * k, 3), 0.35, 1)
    lit *= 1 - 0.95 * cv2.GaussianBlur(lines.astype(np.float32) / 255, (0, 0), 0.25 * k) * pen.astype(np.float32)
    lut = ramp(CHART_RAMP)
    at = np.clip(lit, 0, 254.9)
    low = at.astype(int)
    return lut[low] + (lut[low + 1] - lut[low]) * (at - low)[..., None]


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
    ground = chart(w, h)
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
