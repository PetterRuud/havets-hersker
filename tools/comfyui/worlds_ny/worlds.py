"""The charts of "Grafikk: ny": the original's own eleven pictures, painted again at four times their size.

    PYTHON -I tools/comfyui/worlds_ny/worlds.py [--out OUTDIR] [world01 ...]

It reads assets/maps/worldNN.png (640 x 480, the player's own copy) and writes assets/maps/ny/x4/worldNN.jpg
(2560 x 1920), every coast, island, river and ridge on the original's pixels, so ports, fleets and clicks stay right:

- the land is every pixel that is not the sea's blue; its outline is smoothed and given a little of a coast's
  raggedness, less than half a map pixel; an island of a pixel or two is kept as a small round one;
- the ground is the picture's own colours, its black shadows lifted, drawn sharp by letting the strokes flow together
  along their own direction (a coherence shock filter), then given a brush's hairs along them and light from the upper left;
- a river is a thin blue stroke inside the land, followed through its paler pixels, and drawn as one line that goes on to
  the water or to its next stretch;
- the sea is painted anew, paler at the coasts, and shows what the original has under it (the ice of world02).

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV and numpy). A chart takes two seconds.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
K = 4                               # the picture's size to the map's
S = 8                               # coasts and rivers are drawn this much finer than the map, then cut down
JOIN = 9                            # a river's end goes on to the water or its next stretch this many map pixels ahead
QUALITY = 90
LAKES = ("world11",)               # its thin blue is lakes and fjords, painted as they are; as rivers they would be joined

DEEP, SHOAL, RIVER = (np.array(c, np.float32) for c in ((46, 93, 135), (84, 134, 160), (64, 114, 150)))


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def up(a, k=K, how=cv2.INTER_CUBIC):
    return cv2.resize(a, None, fx=k, fy=k, interpolation=how)


def over(base, top, a):
    return base * (1 - a[..., None]) + top * a[..., None]


def noise(h, w, cell, seed, octaves=4):
    """Soft unevenness of about 1 either way, its largest patches cell pixels wide."""
    rng = np.random.default_rng(seed)
    out, total = np.zeros((h, w), np.float32), 0.0
    for o in range(octaves):
        c = max(cell / 2 ** o, 1.0)
        g = rng.normal(0, 1, (int(h / c) + 4, int(w / c) + 4)).astype(np.float32)
        big = cv2.resize(g, (int(g.shape[1] * c) + 1, int(g.shape[0] * c) + 1), interpolation=cv2.INTER_CUBIC)
        out += big[int(c):int(c) + h, int(c):int(c) + w] * 0.5 ** o
        total += 0.25 ** o
    return out / total ** 0.5


# ---- reading the original

def read_land(im):
    """1 where the picture has land, 1 where it has blue too thin for the coast (a line of its own over the land), and 1
    where that is a river."""
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    water = ((b - r > 30) & (b - g > 10)).astype(np.uint8)
    square = np.ones((3, 3), np.uint8)
    wide = cv2.dilate(cv2.erode(water, square, borderType=cv2.BORDER_REPLICATE), square) & water
    thin = water & (1 - wide)
    # A river's paler pixels, between two of its sure ones.
    cold = b - r
    ground = blur(cold * (1 - water), 4) / (blur((1 - water).astype(np.float32), 4) + 1e-3)
    bluish = (cold > -8) & (cold - ground > 26) & (b - g > -14) & (b < 180)
    lines = thin
    for turn in range(14):
        # Far from a sure pixel (the Nile's pale middle) only where the ground round it is clearly another colour.
        lines = lines | (bluish & (cv2.dilate(lines, square) == 1) & ((turn < 3) | (cold - ground > 42))).astype(np.uint8)
    lines = cv2.morphologyEx(lines, cv2.MORPH_CLOSE, square) & (1 - wide)
    # Blue beside the open water is the coast's own notches, not a river.
    off = cv2.distanceTransform(1 - wide, cv2.DIST_L2, 5)
    beside = off < 2.6
    thin = thin & ~beside
    lines[beside] = 0
    solid = blur((1 - water).astype(np.float32), 2.5)
    river = np.zeros_like(thin)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(lines, connectivity=8)
    for k in range(1, n):
        x, y, bw, bh, area = stats[k]
        own = lab == k
        if max(bw, bh) >= 7 and area <= 3.4 * max(bw, bh) and solid[own].mean() > 0.5 and off[own].mean() > 4.5:
            river[own] = 1
    return ((water == 0) | (thin == 1)).astype(np.uint8), thin, river


def nearest(land, a):
    """a with every pixel off the land given the nearest land's value."""
    _, lab = cv2.distanceTransformWithLabels(1 - land, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(land)
    table = np.zeros((lab.max() + 1, 2), np.int32)
    table[lab[ys, xs]] = np.stack([ys, xs], 1)
    at = table[lab]
    return a[at[..., 0], at[..., 1]]


def strokes(a):
    """The direction of the picture's strokes at each pixel, from the light round it."""
    gx, gy = cv2.Sobel(blur(a, 0.8), cv2.CV_32F, 1, 0), cv2.Sobel(blur(a, 0.8), cv2.CV_32F, 0, 1)
    xx, yy, xy = blur(gx * gx, 1.8), blur(gy * gy, 1.8), blur(gx * gy, 1.8)
    turn = 0.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    return np.stack([np.cos(turn), np.sin(turn)], -1).astype(np.float32)


def middle(lines):
    """Strokes thinned to one pixel (Zhang and Suen)."""
    a = np.pad(lines.astype(bool), 1)
    while True:
        before = a.sum()
        for turn in (0, 1):
            n = [np.roll(a, s, (0, 1)) for s in ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]
            count = sum(k.astype(int) for k in n)
            steps = sum((~n[k] & n[(k + 1) % 8]).astype(int) for k in range(8))
            x, y = ((n[0] & n[2] & n[4], n[2] & n[4] & n[6]) if turn == 0 else (n[0] & n[2] & n[6], n[0] & n[4] & n[6]))
            a &= ~(a & (count >= 2) & (count <= 6) & (steps == 1) & ~x & ~y)
        if a.sum() == before:
            return a[1:-1, 1:-1]


# ---- the lines, S times the map's size

def coast(land):
    """The land, its outline smooth and a little ragged."""
    h, w = land.shape
    big = cv2.copyMakeBorder(land, 3, 3, 3, 3, cv2.BORDER_REPLICATE).astype(np.float32)
    soft = blur(up(big, S), 3.6)[3 * S:-3 * S, 3 * S:-3 * S] + up(noise(h * 4, w * 4, 9, 71, 3), S // 4) * 0.07
    mask = (soft > 0.47).astype(np.uint8)
    n, _, stats, mid = cv2.connectedComponentsWithStats(land, connectivity=8)
    for k in range(1, n):
        if stats[k][4] <= 5:
            cv2.circle(mask, tuple(int((v + 0.5) * S) for v in mid[k]), int((0.5 + 0.17 * stats[k][4]) * S), 1, -1)
    return mask


def beds(river, land):
    """The rivers, a map pixel wide, winding a little, their ends joined to the water or the next stretch ahead."""
    h, w = land.shape
    ys, xs = np.nonzero(middle(river))
    bed = np.zeros((h * S, w * S), np.uint8)
    have = set(zip(xs.tolist(), ys.tolist()))
    line = lambda x, y, u, v: cv2.line(bed, (int((x + .5) * S), int((y + .5) * S)), (int((u + .5) * S), int((v + .5) * S)), 1, S - 1)
    around = lambda x, y: [(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dx or dy) and (x + dx, y + dy) in have]
    wet = land == 0
    for x, y in have:
        if len(around(x, y)) == 1:
            (bx, by), best = around(x, y)[0], None
            for v in range(max(0, y - JOIN), min(h, y + JOIN + 1)):
                for u in range(max(0, x - JOIN), min(w, x + JOIN + 1)):
                    ahead = (u - x) * (x - bx) + (v - y) * (y - by)
                    off = np.hypot(u - x, v - y)
                    if (wet[v, u] or (u, v) in have) and ahead > 0.55 * off * np.hypot(x - bx, y - by) and 1.5 < off <= JOIN and (best is None or off < best[0]):
                        best = (off, u, v)
            if best:
                line(x, y, best[1], best[2])
        for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
            if (x + dx, y + dy) in have and not (dx and dy and ((x + dx, y) in have or (x, y + dy) in have)):
                line(x, y, x + dx, y + dy)
    wx, wy = (up(noise(h, w, 7, 80 + k, 2), S) * 0.32 * S for k in (0, 1))
    y, x = np.mgrid[0:h * S, 0:w * S].astype(np.float32)
    return (cv2.remap(blur(bed.astype(np.float32), 5), x + wx, y + wy, cv2.INTER_LINEAR) > 0.38).astype(np.uint8)


# ---- the brush

def coherent(img, rounds, reach, blend):
    """Weickert's coherence shock filter: strokes flow together and their edges turn sharp."""
    for _ in range(rounds):
        g = img.mean(2)
        e = cv2.cornerEigenValsAndVecs(np.clip(g, 0, 255).astype(np.uint8), reach, 3).reshape(*g.shape, 3, 2)
        x, y = e[..., 1, 0], e[..., 1, 1]
        xx, xy, yy = (cv2.Sobel(g, cv2.CV_32F, a, b, ksize=5) for a, b in ((2, 0), (1, 1), (0, 2)))
        light = (x * x * xx + 2 * x * y * xy + y * y * yy) < 0
        img = img * (1 - blend) + np.where(light[..., None], cv2.dilate(img, None), cv2.erode(img, None)) * blend
    return img


def hairs(grain, way, reach, seed, shape):
    """The marks of a brush drawn along way: grain wide, reach pixels long either way, 1 strong."""
    h, w = shape
    a = np.random.default_rng(seed).normal(0, 1, shape).astype(np.float32)
    a = blur(a, grain) if grain else a
    y, x = (v.astype(np.float32) for v in np.mgrid[0:h, 0:w])
    total = a.copy()
    for side in (1, -1):
        px, py, dx, dy = x, y, way[..., 0] * side, way[..., 1] * side
        for k in range(1, reach + 1):
            px, py = px + dx, py + dy
            total += cv2.remap(a, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (1 - k / (reach + 1.5))
            nx, ny = (cv2.remap(way[..., c], px, py, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE) for c in (0, 1))
            turn = np.where(nx * dx + ny * dy < 0, np.float32(-1), np.float32(1))
            dx, dy = nx * turn, ny * turn
    return total / total.std()


def paint_ground(im, land, bed):
    """The land's picture, painted; under the sea and the rivers it goes on as the land beside them."""
    under = cv2.dilate(cv2.resize(bed, land.shape[::-1], interpolation=cv2.INTER_AREA), np.ones((2, 2), np.uint8))
    dry = land * (1 - np.minimum(under, 1))
    # The coast's own pixels are half sea: the ones behind them, where there are any.
    inner = cv2.erode(land, np.ones((2, 2), np.uint8))
    lone = cv2.distanceTransform(1 - cv2.erode(land, np.ones((3, 3), np.uint8)), cv2.DIST_L2, 5) > 3
    keep = ((dry == 1) & ((inner == 1) | lone)).astype(np.uint8)
    im = cv2.bilateralFilter(nearest(keep, im), 5, 30, 1.2)
    # The black shadows, lifted to a deep brown green.
    lift = np.clip((78 - im.mean(2, keepdims=True)) / 78, 0, 1)
    im = im * (1 - lift * 0.4) + np.array((74, 72, 48), np.float32) * lift * 0.62
    big = np.clip(up(im), 0, 255)
    big = blur(coherent(big, 3, 9, 0.45), 0.7) * 0.8 + big * 0.2
    light = im.mean(2) / 255
    way = up(strokes(light), K, cv2.INTER_LINEAR)
    way /= np.linalg.norm(way, axis=2, keepdims=True) + 1e-6
    rough = np.clip(up(np.sqrt(blur((blur(light, 0.7) - blur(light, 3.4)) ** 2, 4))) / 0.045, 0.28, 1.2)
    shape = big.shape[:2]
    marks = hairs(0, way, 9, 3, shape) * 0.028 * rough + hairs(2.2, way, 9, 5, shape) * 0.04 * np.minimum(rough, 1)
    face = blur(big.mean(2), 2.0)
    sun = np.clip((cv2.Sobel(face, cv2.CV_32F, 1, 0) + cv2.Sobel(face, cv2.CV_32F, 0, 1)) / 8 * 0.018, -0.12, 0.16)
    big = big * np.array((1.06, 1.08, 1.04), np.float32) + np.array((12, 11, 8), np.float32)
    grey = big.mean(2, keepdims=True)
    return (grey + (big - grey) * 0.92) * (1 + sun + marks)[..., None]


def paint_sea(im, land, mask, out):
    """The sea, out map pixels from land at each place."""
    h, w = mask.shape
    broad, turn = noise(h, w, 240, 9, 5), noise(h, w, 620, 12, 2) * 0.35
    way = np.stack([np.cos(turn), np.sin(turn)], -1).astype(np.float32)
    marks = hairs(1.6, way, 30, 4, (h, w)) * 0.02
    sea = DEEP * (1 + broad * 0.05 + marks)[..., None]
    sea = over(sea, SHOAL * (1 + marks)[..., None], np.exp(-out / 2.6) * 0.55 + np.exp(-out / 15) * 0.16)
    # What the original has under the water, paler than any of its sea.
    wet = nearest(1 - cv2.dilate(land, np.ones((3, 3), np.uint8)), im)
    pale = blur(cv2.medianBlur(wet[..., 0].astype(np.uint8), 5).astype(np.float32), 1.0)
    pale = up(np.clip((pale - 84) / 70, 0, 1))
    sea = over(sea, up(blur(cv2.medianBlur(wet.astype(np.uint8), 3).astype(np.float32), 0.8)) * (1 + marks * 1.5)[..., None], np.clip(pale * 1.5, 0, 1))
    # The land's shadow on it, to the lower right.
    fall = np.zeros_like(mask)
    for d in range(1, 6):
        fall[d:, d:] = np.maximum(fall[d:, d:], mask[:-d, :-d])
    return sea * (1 - 0.34 * blur(fall, 1.4))[..., None]


def draw(name, out):
    im = cv2.imread(str(ROOT / "assets/maps" / (name + ".png")))[..., ::-1].astype(np.float32)
    h, w = im.shape[:2]
    land, _, river = read_land(im)
    if name in LAKES:
        river[:] = 0
    shore, bed = coast(land), beds(river, land)
    bed &= shore
    cut = lambda a: cv2.resize(a.astype(np.float32), (w * K, h * K), interpolation=cv2.INTER_AREA)
    mask = cut(shore)
    on = (mask > 0.5).astype(np.uint8)
    away, inside = (cv2.distanceTransform(a, cv2.DIST_L2, 5) / K for a in (1 - on, on))
    ground = paint_ground(im, land, bed) * (1 - np.exp(-(inside / 0.5) ** 2) * 0.22)[..., None]
    ground = over(ground, np.broadcast_to(RIVER, ground.shape), cut(bed) * 0.92)
    done = np.clip(over(paint_sea(im, land, mask, away), ground, mask), 0, 255).astype(np.uint8)
    cv2.imwrite(str(out / (name + ".jpg")), done[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, QUALITY, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    print(name, flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    out = ROOT / "assets/maps/ny/x4"
    if args[:1] == ["--out"]:
        out, args = Path(args[1]), args[2:]
    out.mkdir(parents=True, exist_ok=True)
    for name in args or ["world%02d" % k for k in range(1, 12)]:
        draw(name, out)
