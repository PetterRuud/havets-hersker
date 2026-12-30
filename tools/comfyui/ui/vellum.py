"""The boards' pieces in "Grafikk: ny": the vellum, its rolls, its torn and burnt edges and the planks, each
a height field lit from the upper left, after the original's (issue 18, December 30, 2026). They took the
place of the low-poly sheet, the faceted planks and the banner's square rolls of 2026-12-08 to 12-11.

- The sheet: 640 x 480 screen units, once with its ripples up and down (for rolls at the left and right), once
  with them across (rolls at the top and bottom) and once nearly without (a paper with no rolls). Every paper is cut from it at a place of its own, and
  a card lying on a board is cut where that board's paper lies beneath it, so the two meet unbroken.
- The torn edges: a line of runs of every size with a notch here and there, browned far in and charred at
  the very edge.
- The rolls: the sheet wound up, ROLL units across, its outer edge a line along it and its ends hollow.
- The planks: the rings of a board sawn off the side of a log, in long arches, fine pores, ends split along
  the grain, and a seam where the original's plank is split between its buttons.
- The banner (assets/ui/ny/banner.png): a scroll 430 x 74 units, which Style.banner stretches.

Pictures are premultiplied float BGRA (0..1), as dialogs_ny.py holds them, at X pixels a unit of the
640 x 480 screen.

    PYTHON -I tools/comfyui/ui/vellum.py        # the banner and its shadow, the planks and their seam: assets/ui/ny/
"""
import random
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aged  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
UI = ROOT / "assets/ui/ny"
X = 4
SHEET = (480 * X, 640 * X)
SEED = 1997
# From the upper left and towards the eye.
LIGHT = np.array([-0.55, -0.6, 0.58])
LIGHT /= np.linalg.norm(LIGHT)

PAPER = np.array([116, 184, 222], np.float32) / 255  # BGR
STAIN = np.array([0.50, 0.32, 0.22], np.float32)  # what a stain takes of each
BURNT = np.array([0.86, 0.74, 0.62], np.float32)
CHAR = 0.75
CALM = 0.3, 0.45  # how much of the ripples and stains a paper without rolls has
BURN_IN, CHAR_IN = 9.0, 1.6  # units in from the torn edge

ROLL = 21.0
# The paper goes this far in under a roll's middle, and this far in from the rolls' ends.
UNDER_ROLL, INSET = 10.0, 7.0
ROLL_SHADE = 10.0  # units of the sheet that a roll darkens
GLOSS = np.array([72, 66, 62], np.float32) / 255

DARK_WOOD, LIGHT_WOOD = np.array([20, 44, 66], np.float32) / 255, np.array([52, 114, 154], np.float32) / 255
WOOD_TONE = 0.86
RED = np.array([-0.20, -0.13, 0.0], np.float32)  # where the wood is red
RING = 1.5  # units from ring to ring
PLANK_PAD = 6  # units round a plank for its shadow (Style.PLANK_PAD)
PLANK_SHADOW = (1.8, 2.4, 1.5, 0.72)  # right, down, blur (units), how dark

BANNER = (430, 74)
BANNER_PAD = 7  # units round the banner for its shadow (Style.BANNER_SHADOW_PAD)
BANNER_INSET = 9.25  # its texts were set on a paper this far in
# The plank drawn by the game's code (Style.plank): three boards of this size, one above the other.
CODE_PLANK, CODE_PLANKS = (128, 32), 3


# --- Noise and light ------------------------------------------------------------------------------

def noise(rng, h, w, py, px):
    """Smooth noise, -1..1, in cells of py x px pixels."""
    grid = rng.uniform(-1, 1, (int(h / py) + 4, int(w / px) + 4)).astype(np.float32)
    big = cv2.resize(grid, (int(grid.shape[1] * px), int(grid.shape[0] * py)), interpolation=cv2.INTER_CUBIC)
    y, x = int(rng.uniform(0, py)) + int(py), int(rng.uniform(0, px)) + int(px)
    return big[y:y + h, x:x + w]


def fbm(rng, h, w, py, px, octaves=5):
    out, share, whole = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        out += share * noise(rng, h, w, max(py, 1.0), max(px, 1.0))
        whole += share
        share, py, px = share / 2, py / 2, px / 2
        if py < 1 and px < 1:
            break
    return out / whole


def lit(height, strength):
    """How much light a height field takes, 1 where it lies flat."""
    height = height.astype(np.float32)
    x = -cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) / 8 * strength
    y = -cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) / 8 * strength
    return (x * LIGHT[0] + y * LIGHT[1] + LIGHT[2]) / np.sqrt(x * x + y * y + 1) / LIGHT[2]


# --- The paper ------------------------------------------------------------------------------------

def vellum(rng, h, w, ripples=1.0, stains=1.0):
    """Paper with its ripples up and down: BGR over h x w pixels."""
    ripple = fbm(rng, h, w, 700, 46, 2) * 9 + fbm(rng, h, w, 900, 130, 2) * 22
    crease = -np.abs(fbm(rng, h, w, 90, 60, 3)) * 5
    grain = fbm(rng, h, w, 7, 5, 2) * 0.55
    shade = lit(cv2.GaussianBlur(ripple * ripples + crease, (0, 0), 2.2) + grain, 0.30)
    tone = 1 + 0.07 * fbm(rng, h, w, 300, 240, 3) + 0.05 * ripples * fbm(rng, h, w, 520, 26, 3) + 0.03 * fbm(rng, h, w, 14, 5, 3)
    out = PAPER * (np.clip(shade, 0.3, 1.6) ** 0.8 * tone)[..., None]
    stain = np.clip(fbm(rng, h, w, 170, 170, 5) - 0.2, 0, 1)
    return (out * (1 - stains * stain[..., None] * STAIN)).astype(np.float32)


_sheets = {}


def sheet(lie="up"):
    """The sheet papers are cut from, and the noise its edges burn by (made once a run). lie: how its
    ripples lie, "up" and down between rolls at the left and right, "across" between rolls at the top and
    bottom, or "calm", nearly none, for a paper that was never wound up."""
    if lie not in _sheets:
        h, w = SHEET[::-1] if lie == "across" else SHEET
        rng = np.random.default_rng([SEED, ("up", "across", "calm").index(lie)])
        paper, burn = vellum(rng, h, w, *(CALM if lie == "calm" else ())), 2.0 * fbm(rng, h, w, 40, 22, 4)
        if lie == "across":
            paper, burn = np.transpose(paper, (1, 0, 2)).copy(), burn.T.copy()
        _sheets[lie] = (paper, burn)
    return _sheets[lie]


def cut(picture, ox, oy, w, h):
    """w x h pixels of a sheet's picture from (ox, oy), its far edge carried on where it ends."""
    ys = np.clip(np.arange(oy, oy + h), 0, picture.shape[0] - 1)
    xs = np.clip(np.arange(ox, ox + w), 0, picture.shape[1] - 1)
    return picture[ys[:, None], xs[None]]


def wear(far, burn):
    """The burnt edges as a BGR factor. far is the paper (0..1) with its sides that are not torn pushed out of
    the way; burn is the sheet's noise where it lies."""
    d = cv2.distanceTransform((far > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / X + burn
    brown = np.clip(1 - d / BURN_IN, 0, 1) ** 1.7
    char = np.clip(1 - d / CHAR_IN, 0, 1)
    return ((1 - brown[..., None] * BURNT) * (1 - CHAR * char[..., None])).astype(np.float32)


def torn(rng, n, depth=3.2, notch=65.0):
    """How far in (pixels) a torn edge lies along n pixels: depth units at most, but for a notch every so often."""
    line = np.zeros(n, np.float32)
    for cell, share in ((160, 0.45), (52, 0.3), (18, 0.18), (6, 0.12), (2.5, 0.05)):
        line += share * noise(rng, 8, n, 8, cell)[0]
    line = (line - line.min()) / (np.ptp(line) + 1e-6) * depth * X
    at = np.arange(n)
    for _ in range(int(n / (notch * X))):
        middle, wide, deep = rng.uniform(0, n), rng.uniform(5, 15), rng.uniform(0.5, 1.5) * depth * X
        line += np.clip(1 - np.abs(at - middle) / wide * (1 + 0.6 * (at > middle)), 0, 1) * deep
    return line


def outline(x, y, w, h, sides, rng):
    """The paper's outline in pixels, torn on those of its sides t, r, b, l; rng is a random.Random."""
    rng = np.random.default_rng(rng.getrandbits(48))
    x, y, w, h = [v * X for v in (x, y, w, h)]
    along, down = np.arange(int(np.ceil(w)) + 1, dtype=np.float32), np.arange(int(np.ceil(h)) + 1, dtype=np.float32)
    # Every side is drawn whether it is torn or not, so that the others stay as they are.
    t, r, b, l = [torn(rng, len(a)) * (s in sides) for s, a in (("t", along), ("r", down), ("b", along), ("l", down))]
    along, down = np.minimum(along, w), np.minimum(down, h)
    runs = [(x + along, y + t), (x + w - r, y + down), ((x + along)[::-1], (y + h - b)[::-1]), ((x + l)[::-1], (y + down)[::-1])]
    return np.concatenate([np.stack(np.broadcast_arrays(*run), 1) for run in runs]).astype(np.float32)


def rolled_on(paper, x, w, left=True, right=True):
    """The shade the rolls lay on a paper (BGR factor columns): x and w are the scroll's, in pixels."""
    at = np.arange(paper, dtype=np.float32)
    out = np.ones(paper, np.float32)
    for there, edge, way, dark in ((left, x + ROLL * X, 1, 0.62), (right, x + w - ROLL * X, -1, 0.34)):
        if there:
            out *= 1 - dark * (1 - np.clip((at - edge) * way / (ROLL_SHADE * X), 0, 1)) ** 2.2
    return out


# --- The rolls ------------------------------------------------------------------------------------

def roll(rng, length, right=False):
    """An upright roll, length pixels long: the sheet wound up, premultiplied. rng is a numpy generator."""
    w, h = int(round(ROLL * X)), int(round(length))
    paper = vellum(rng, h, w)
    u = (np.arange(w) + 0.5) / w * 2 - 1
    round_ = np.sqrt(np.clip(1 - np.clip(u[None] + noise(rng, h, 8, 90, 8)[:, :1] * 0.05, -1, 1) ** 2, 0, 1))
    side = np.clip(u[None] + noise(rng, h, 8, 90, 8)[:, :1] * 0.05, -1, 1)
    light = np.clip(side * LIGHT[0] * 1.05 + round_ * 0.8, 0, 1)
    gloss = np.clip(side * -0.36 + round_ * 0.933, 0, 1) ** 14
    paper = paper * (0.10 + 1.10 * light ** 1.25)[..., None] + gloss[..., None] * GLOSS
    # The outer turn's edge: lit, with its shadow beside it on the turn beneath.
    edge = (0.36 if right else -0.30) + noise(rng, h, 8, 60, 8)[:, :1] * 0.05 + noise(rng, h, 8, 14, 8)[:, :1] * 0.02
    off = (u[None] - edge) * (w / 2) * (1 if right else -1)
    paper *= (1 - 0.5 * np.exp(-np.clip(off, 0, None) / 5) * (off > 0))[..., None]
    paper += (np.exp(-((off + 1.5) / 1.6) ** 2) * 0.10)[..., None]
    # The ends, bent with the roll, and the hollow in them.
    bend = (1 - np.sqrt(1 - u * u)) * 2.5 * X
    top, foot = torn(rng, w, 2.2, 15) + bend, torn(rng, w, 2.2, 15) + bend
    rows = np.arange(h)[:, None]
    there = ((rows > top[None]) & (rows < h - foot[None])).astype(np.float32)
    in_ = np.minimum(rows - top[None], h - foot[None] - rows) / X
    paper *= (1 - 0.82 * np.clip(1 - in_ / 3.4, 0, 1) ** 1.2)[..., None]
    there = cv2.GaussianBlur(there, (0, 0), 0.7)[..., None]
    return np.dstack([np.clip(paper, 0, 1) * there, there]).astype(np.float32)


# --- The planks -----------------------------------------------------------------------------------

def grain(rng, w_units, h_units):
    """A board's wood, w x h units with its grain along it: BGR, lit."""
    w, h = int(round(w_units * X)), int(round(h_units * X))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Sawn along the log's side: its rings lie round an axis just under the board, which leaves the wood at a
    # slant, so that they come out as long arches along it.
    axis = rng.uniform(0.3, 0.7) * h_units + 0.10 * h_units * noise(rng, h, w, 4 * h, 500)
    leaves = rng.choice([rng.uniform(-0.5, 0.12), rng.uniform(0.88, 1.5)]) * w_units
    depth = (x / X - leaves) * rng.uniform(0.045, 0.08) + 1.5 * fbm(rng, h, w, 200, 260, 3)
    from_axis = np.sqrt((y / X - axis) ** 2 + depth ** 2 + 0.4) + 0.7 * fbm(rng, h, w, 14, 130, 4)
    ring = from_axis / RING + 0.4 * noise(rng, h, w, 4 * h, 300)
    ring = ring - np.floor(ring)
    # A ring darkens slowly and ends at once.
    late = np.clip(ring / 0.82, 0, 1) ** 3.2 * np.clip((1 - ring) / 0.18, 0, 1)
    late = late * (0.72 + 0.5 * fbm(rng, h, w, 30, 90, 2))
    fibre, pore = fbm(rng, h, w, 3, 70, 3), np.clip(fbm(rng, h, w, 2, 22, 2) - 0.36, 0, 1)
    share = np.clip(0.80 - 0.74 * late + 0.22 * fibre + 0.34 * fbm(rng, h, w, 70, 300, 3), 0, 1)[..., None]
    wood = (DARK_WOOD * (1 - share) + LIGHT_WOOD * share) * (1 - 0.9 * pore)[..., None]
    wood = wood * (1 + RED * np.clip(0.3 + fbm(rng, h, w, 60, 200, 3), 0, 1)[..., None])
    return wood * np.clip(lit(-1.2 * late - pore * 2 + fibre * 0.7, 0.34), 0.6, 1.5)[..., None]


def plank(rng, w_units, h_units, seams=()):
    """A plank covering w x h units with PLANK_PAD round it, its shadow under it, premultiplied."""
    wood = grain(rng, w_units, h_units)
    (h, w), pad = wood.shape[:2], PLANK_PAD * X
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Split ends: each run of the grain ends where it likes.
    left, right = [sum(np.abs(noise(rng, h, 8, cell, 8)[:, 0]) * deep * X for cell, deep in ((15, 2.6), (5, 1.9), (2, 0.7))) for _ in range(2)]
    upper, lower = [0.35 * X * noise(rng, 8, w, 8, 40)[0] for _ in range(2)]
    there = ((x > left[:, None]) & (x < w - right[:, None]) & (y > 1 + upper[None]) & (y < h - 1 + lower[None])).astype(np.uint8)
    there = np.pad(there, pad)
    wood = np.pad(wood, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    edge = np.clip(cv2.distanceTransform(there, cv2.DIST_L2, 5) / (1.5 * X), 0, 1)
    wood *= np.clip(lit(cv2.GaussianBlur((np.sin(edge * np.pi / 2) * 6).astype(np.float32), (0, 0), 1.0), 1.25), 0.32, 1.75)[..., None]
    for at_x in seams:
        # Where two boards meet: the left one's end in shade, a gap, the right one's end in the light.
        first = pad + int(round(at_x * X)) - 4
        for i, share in enumerate((0.75, 0.5, 0.22, 0.2, 1.5, 1.9, 1.6, 1.1)):
            wood[pad:pad + h, first + i] *= share
    solid = there.astype(np.float32)
    alpha = cv2.GaussianBlur(solid, (0, 0), 0.7)
    dx, dy, blur, dark = PLANK_SHADOW
    shadow = cv2.GaussianBlur(np.roll(solid, (int(dy * X), int(dx * X)), (0, 1)), (0, 0), blur * X) * dark
    # Faded out at the picture's border, where a wide shadow would be cut.
    rows, cols = [np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / X, 0, 1) for n in shadow.shape]
    shadow = shadow * np.minimum(rows[:, None], cols[None])
    board = np.dstack([np.clip(wood * WOOD_TONE, 0, 1) * alpha[..., None], alpha])
    under = np.dstack([np.zeros(shadow.shape + (3,), np.float32), shadow])
    return (board + under * (1 - alpha[..., None])).astype(np.float32)


# --- What the game's code draws -------------------------------------------------------------------

def u8(f):
    a = f[..., 3:4]
    return np.clip(np.dstack([np.where(a > 1e-6, f[..., :3] / np.maximum(a, 1e-6), 0), a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def write(name, picture):
    cv2.imwrite(str(UI / name), u8(picture), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(name, picture.shape[1], "x", picture.shape[0])


def write_planks():
    write("plank.png", np.vstack([plank(np.random.default_rng(SEED + 40 + n), *CODE_PLANK) for n in range(CODE_PLANKS)]))
    # The seam, laid over a plank and stretched to its height: plank()'s, as shade and light.
    seam = np.zeros((16, 8, 4), np.float32)
    for i, share in enumerate((0.75, 0.5, 0.22, 0.2)):
        seam[:, i, 3] = 1 - share
    for i, share in enumerate((0.34, 0.5, 0.4, 0.1)):
        seam[:, 4 + i] = [0.32 * share, 0.6 * share, 0.86 * share, share]
    write("plank_seam.png", seam)


def write_banner():
    import dialogs_ny as boards
    w, h = BANNER
    layer = boards.scroll(BANNER, [0, 0, w, h], "lr", "tb", [UNDER_ROLL, BANNER_INSET, w - 2 * UNDER_ROLL, h - 2 * BANNER_INSET], random.Random(SEED))
    out = np.zeros_like(layer)
    aged.over(out, aged.line(layer[..., 3], X))
    aged.over(out, layer)
    write("banner.png", out)
    pad = BANNER_PAD * X
    write("banner_shadow.png", aged.shadow(cv2.copyMakeBorder(out[..., 3], pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0), X))


if __name__ == "__main__":
    write_planks()
    write_banner()
