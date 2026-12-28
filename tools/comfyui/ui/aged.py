"""The aged parchment of "Grafikk: ny": one treatment for the banner (Style.banner) and every board
dialogs_ny.py and the battle's boards_ny.py draw, so they read as old paper standing off the scene:

- a paper texture: faint fibres, a fine grain, soft clouds, a few tide-marked stains and rusty
  foxing spots, multiplied into the paper (and the rolls), the darker the browner;
- wear: the paper browned and darkened towards its torn edges, the most in the notches and corners
  (the paper round them is open on more sides), in a band whose width wanders;
- an outline: a thin dark line just outside the sheet's outer edge (paper and rolls together);
- a soft drop shadow down and to the right, laid under the sheet where the picture has room.

A side of the paper that is not torn (under a roll, at the picture's border, or a card's straight
side lying on the board beneath) is not an edge: it gets no wear and no line. Lengths are in the
640 x 480 screen's units; ppu is the picture's pixels per unit (4 for the boards, 176 / 74 for the
banner's file). Pictures are premultiplied float BGRA, as dialogs_ny.py holds them.

    PYTHON -I tools/comfyui/ui/aged.py [strength]

writes assets/ui/ny/banner_aged.png and banner_shadow.png (Style.BANNER, Style.BANNER_SHADOW) from
the user's banner.png; dialogs_ny.py does the same when it builds everything.
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BANNER = ROOT / "assets/ui/ny/banner.png"
BANNER_AGED = ROOT / "assets/ui/ny/banner_aged.png"
BANNER_SHADOW = ROOT / "assets/ui/ny/banner_shadow.png"
BANNER_PPU = 176.0 / 74.0  # 1 / Style.BANNER_SCALE
# The banner's rolls in its file's columns (dialogs_ny.ROLL_LEFT, ROLL_RIGHT): its paper lies between.
BANNER_PAPER = (74, 966)
# The room round the banner's file in its shadow's picture (Style.BANNER_SHADOW_PAD).
BANNER_SHADOW_PAD = 16

X = 4
# board_kit.py's parchment sheet (640 x 480 units at four pixels a unit): the texture is made at its
# size and cut at the same place as the paper, so a card on a board meets it unbroken.
SHEET = (1920, 2560)
SEED = 1997

# The three strengths shown to the user (.shots/aged_ny/options/); STRENGTH is the one in use.
# texture and wear scale the paper's marks and the edges' browning, line is the outline's opacity
# and width (units), shadow the drop shadow's opacity.
PRESETS = {
    "light": {"texture": 0.6, "wear": 0.6, "line": 0.55, "line_w": 0.5, "shadow": 0.4},
    "medium": {"texture": 1.0, "wear": 1.0, "line": 0.8, "line_w": 0.6, "shadow": 0.55},
    "strong": {"texture": 1.6, "wear": 1.5, "line": 0.95, "line_w": 0.75, "shadow": 0.7},
}
STRENGTH = "medium"
SHADOW_OFFSET = (1.25, 2.5)  # units, right and down: the light from the upper left, as the planks'
SHADOW_BLUR = 1.75
LINE_BGR = np.array([0.06, 0.11, 0.17], np.float32)  # Style.INK, a little darker
SHADOW_BGR = np.array([0.03, 0.04, 0.06], np.float32)
# How a darkening of the paper turns it brown: blue goes first, red last (BGR).
BROWN = np.array([1.35, 1.1, 0.8], np.float32)
RUST = np.array([1.6, 1.2, 0.7], np.float32)


def preset():
    return PRESETS[STRENGTH]


# --- The texture ----------------------------------------------------------------------------------

def _noise(rng, h, w, cell_px):
    """Smooth noise of unit spread with features about cell_px across."""
    gh, gw = int(math.ceil(h / cell_px)) + 3, int(math.ceil(w / cell_px)) + 3
    small = rng.standard_normal((gh, gw)).astype(np.float32)
    big = cv2.resize(small, (int(gw * cell_px), int(gh * cell_px)), interpolation=cv2.INTER_CUBIC)
    big = big[int(cell_px):int(cell_px) + h, int(cell_px):int(cell_px) + w]
    big = cv2.GaussianBlur(big, (0, 0), max(0.5, cell_px * 0.35))
    return (big - big.mean()) / max(1e-6, big.std())


def texture(h, w, ppu, seed=SEED, strength=None):
    """The marks of old paper over h x w pixels at ppu pixels a unit, as a BGR factor to multiply in."""
    k = (strength or preset())["texture"]
    rng = np.random.default_rng(seed)
    area = (h / ppu) * (w / ppu)
    dark = np.zeros((h, w), np.float32)
    rust = np.zeros((h, w), np.float32)
    # Clouds: the paper never took the light evenly.
    dark += 0.022 * (0.65 * _noise(rng, h, w, 34 * ppu) + 0.35 * _noise(rng, h, w, 11 * ppu))
    # Grain.
    dark += 0.010 * _noise(rng, h, w, 0.7 * ppu)
    # Fibres: short thin strokes, a few darker, a few lighter, lying every way.
    fib = np.zeros((h, w), np.uint8)
    lit = np.zeros((h, w), np.uint8)
    for _ in range(int(area / 26)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        angle = rng.uniform(0, math.pi)
        length = rng.uniform(2.0, 7.0) * ppu
        bend = rng.uniform(-0.5, 0.5)
        pts = []
        for i in range(4):
            t = i / 3 - 0.5
            a = angle + bend * t
            pts.append((x + math.cos(a) * length * t, y + math.sin(a) * length * t))
        pts = np.round(np.array(pts) * 16).astype(np.int32)
        cv2.polylines(fib if rng.random() < 0.6 else lit, [pts], False, int(rng.uniform(90, 255)), 1, cv2.LINE_AA, 4)
    soft = max(0.4, 0.12 * ppu)
    dark += 0.045 * cv2.GaussianBlur(fib.astype(np.float32) / 255.0, (0, 0), soft)
    dark -= 0.035 * cv2.GaussianBlur(lit.astype(np.float32) / 255.0, (0, 0), soft)
    # Stains: a few soft blots, each with a darker tide line where it dried.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wobble = _noise(rng, h, w, 7 * ppu)
    for _ in range(max(1, int(round(area / 26000)))):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        ra, rb = rng.uniform(9, 30) * ppu, rng.uniform(6, 22) * ppu
        turn = rng.uniform(0, math.pi)
        x0, x1 = int(max(0, cx - ra * 1.3)), int(min(w, cx + ra * 1.3))
        y0, y1 = int(max(0, cy - ra * 1.3)), int(min(h, cy + ra * 1.3))
        if x1 <= x0 or y1 <= y0:
            continue
        dx, dy = xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy
        u = (dx * math.cos(turn) + dy * math.sin(turn)) / ra
        v = (-dx * math.sin(turn) + dy * math.cos(turn)) / rb
        d = np.sqrt(u * u + v * v) + 0.12 * wobble[y0:y1, x0:x1]
        inside = np.clip((1.0 - d) / 0.12, 0, 1)
        tide = np.exp(-((d - 0.97) / 0.035) ** 2)
        amount = rng.uniform(0.6, 1.0)
        rust[y0:y1, x0:x1] += amount * (0.022 * inside + 0.05 * tide)
    # Foxing: rusty spots in loose clusters.
    spots = np.zeros((h, w), np.uint8)
    for _ in range(max(1, int(round(area / 7000)))):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        for _ in range(int(rng.integers(2, 11))):
            r = rng.uniform(0.25, 1.2) * ppu
            px = cx + rng.normal(0, 5 * ppu)
            py = cy + rng.normal(0, 4 * ppu)
            cv2.circle(spots, (int(px * 16), int(py * 16)), max(1, int(r * 16)), int(rng.uniform(70, 255)), -1, cv2.LINE_AA, 4)
    rust += 0.16 * cv2.GaussianBlur(spots.astype(np.float32) / 255.0, (0, 0), max(0.5, 0.35 * ppu))
    dark *= k
    rust *= k
    factor = 1.0 - dark[..., None] * BROWN[None, None, :] - rust[..., None] * RUST[None, None, :]
    return np.clip(factor, 0.55, 1.08).astype(np.float32)


_sheet = {}


def sheet_texture():
    """The texture over the whole parchment sheet at the boards' scale (made once)."""
    key = STRENGTH
    if key not in _sheet:
        _sheet[key] = texture(SHEET[0], SHEET[1], X)
    return _sheet[key]


def sheet_part(ox, oy, w, h):
    """The sheet's texture over w x h pixels from (ox, oy), as paper() cuts the parchment sheet."""
    tex = sheet_texture()
    part = tex[oy:oy + h, ox:ox + w]
    if part.shape[0] < h or part.shape[1] < w:
        part = cv2.resize(tex, (w, h), interpolation=cv2.INTER_LINEAR)
    return part


# --- Wear, line and shadow ------------------------------------------------------------------------

def wear(far, ppu, seed=SEED + 1, strength=None):
    """The edges' browning as a BGR factor: far is the paper (0..1) with its sides that are not torn
    pushed out of the way; the picture's border is not an edge."""
    k = (strength or preset())["wear"]
    if k <= 0:
        return np.ones(far.shape + (3,), np.float32)
    inside = (far > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(inside, cv2.DIST_L2, 5) / ppu
    rng = np.random.default_rng(seed)
    band = 1.0 + 0.45 * _noise(rng, far.shape[0], far.shape[1], 6 * ppu)
    band = np.clip(band, 0.35, 2.2)
    burn = np.exp(-d / (0.9 * band))
    # Open on more sides (a notch, a corner): the paper round it shows through the blur.
    broad = 1.0 - cv2.GaussianBlur(far.astype(np.float32), (0, 0), 3.0 * ppu, borderType=cv2.BORDER_REPLICATE)
    broad = np.clip((broad - 0.08) * 1.6, 0, 1) * (d < 8)
    amount = k * (0.11 * burn + 0.10 * broad * band)
    amount *= inside
    return np.clip(1.0 - amount[..., None] * BROWN[None, None, :], 0.5, 1).astype(np.float32)


def _padded(alpha, pad):
    return cv2.copyMakeBorder(alpha, pad, pad, pad, pad, cv2.BORDER_REPLICATE)


def line(alpha, ppu, strength=None):
    """The outline: a ring line_w units wide just outside the sheet (alpha 0..1), as premultiplied
    BGRA. A sheet running off the picture's border gets none there."""
    s = strength or preset()
    pad = int(math.ceil(2 * ppu)) + 2
    a = _padded(alpha, pad)
    outside = (a < 0.5).astype(np.uint8)
    d = cv2.distanceTransform(outside, cv2.DIST_L2, 5)
    r = s["line_w"] * ppu
    ring = np.clip(r + 0.5 - d, 0, 1) * outside
    ring = ring[pad:-pad, pad:-pad] * s["line"]
    return np.dstack([LINE_BGR[None, None, :] * ring[..., None], ring]).astype(np.float32)


def shadow(alpha, ppu, strength=None):
    """The drop shadow of a sheet (alpha 0..1), as premultiplied BGRA, faded out towards the picture's
    border so it is not cut there."""
    s = strength or preset()
    dx, dy = (int(round(v * ppu)) for v in SHADOW_OFFSET)
    pad = int(math.ceil(4 * SHADOW_BLUR * ppu)) + max(dx, dy) + 2
    a = _padded(alpha.astype(np.float32), pad)
    moved = np.zeros_like(a)
    moved[dy:, dx:] = a[:a.shape[0] - dy, :a.shape[1] - dx]
    soft = cv2.GaussianBlur(moved, (0, 0), SHADOW_BLUR * ppu)[pad:-pad, pad:-pad]
    h, w = alpha.shape
    fade = 1.5 * ppu
    ramp_x = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / fade, 0, 1)
    ramp_y = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / fade, 0, 1)
    sh = soft * s["shadow"] * np.minimum(ramp_y[:, None], ramp_x[None, :])
    return np.dstack([SHADOW_BGR[None, None, :] * sh[..., None], sh]).astype(np.float32)


def over(dst, src):
    """Premultiplied src over dst, the same size."""
    dst[:] = src + dst * (1 - src[..., 3:4])


def lay(dst, sheet, ppu=X, card=False, strength=None):
    """A sheet (premultiplied, the size of dst) laid on dst with its shadow and outline; a card (lying
    on the board beneath, whose own line and shadow show round it) without them."""
    if not card:
        a = sheet[..., 3]
        over(dst, shadow(a, ppu, strength))
        over(dst, line(a, ppu, strength))
    over(dst, sheet)


# --- The banner -----------------------------------------------------------------------------------

def _premul(img_u8):
    f = img_u8.astype(np.float32) / 255.0
    return np.dstack([f[..., :3] * f[..., 3:4], f[..., 3:4]])


def _unpremul_u8(f):
    a = f[..., 3:4]
    rgb = np.where(a > 1e-6, f[..., :3] / np.maximum(a, 1e-6), 0)
    return np.clip(np.dstack([rgb, a]) * 255 + 0.5, 0, 255).astype(np.uint8)


_banner = {}


def banner():
    """The user's banner aged (texture, wear on its torn edges between the rolls, the outline in its
    margin), and its shadow BANNER_SHADOW_PAD pixels larger all round; both premultiplied, in the
    banner file's pixels."""
    if STRENGTH in _banner:
        return _banner[STRENGTH]
    src = cv2.imread(str(BANNER), cv2.IMREAD_UNCHANGED)
    f = _premul(src)
    h, w = f.shape[:2]
    a = f[..., 3]
    f[..., :3] *= texture(h, w, BANNER_PPU, seed=SEED + 7)
    # Wear only on the paper between the rolls: its torn top and bottom edges.
    far = (a > 0.5).astype(np.float32)
    far[:, :BANNER_PAPER[0]] = 1
    far[:, BANNER_PAPER[1]:] = 1
    worn = wear(far, BANNER_PPU, seed=SEED + 8)
    fade = 12
    cols = np.clip(np.minimum(np.arange(w) - BANNER_PAPER[0], BANNER_PAPER[1] - np.arange(w)) / fade, 0, 1)
    worn = 1 - (1 - worn) * cols[None, :, None]
    f[..., :3] *= worn
    aged = np.zeros_like(f)
    over(aged, line(a, BANNER_PPU))
    over(aged, f)
    p = BANNER_SHADOW_PAD
    big = cv2.copyMakeBorder(aged[..., 3], p, p, p, p, cv2.BORDER_CONSTANT, value=0)
    sh = shadow(big, BANNER_PPU)
    _banner[STRENGTH] = (aged, sh)
    return _banner[STRENGTH]


def write_banner():
    aged, sh = banner()
    cv2.imwrite(str(BANNER_AGED), _unpremul_u8(aged), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    cv2.imwrite(str(BANNER_SHADOW), _unpremul_u8(sh), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("banner", BANNER_AGED.relative_to(ROOT), BANNER_SHADOW.relative_to(ROOT), "pad", BANNER_SHADOW_PAD)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        STRENGTH = sys.argv[1]
    write_banner()
