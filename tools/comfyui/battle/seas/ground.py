"""The ground of a battle sea for sea_view.py (Blender): its heights, its colours and its trees, twice as fine as the
original's pixels, made from trace.py's reading of the original (where the land is, what lies under the water, the piers)
with rock, grass and paving of its own on it.

    PYTHON -I tools/comfyui/battle/seas/ground.py NN [NN ...]      (or all)

writes work/NN/ground.npz: z (the ground's height in the original's pixels, 0 the water's surface), colour (sRGB) and shelf
(how much of the ground shows through the water, 1 at the shore and 0 in the deep), and work/NN/trees.json: each crown's
middle, radius, kind and colour. What it takes of the original is smoothed over several of its pixels: the land's and the
water's colours, and where the rock is light (it stands higher there). Its own noise makes everything finer than that.
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trace as T  # noqa: E402  (this folder's, before the standard library's)

P, K = T.PAD, 2
WIDE, TALL = (T.W + 2 * P) * K, (T.H + 2 * P) * K


def value_noise(rng, cell):
    """Smooth noise with bumps about cell of the original's pixels wide, about -1 to 1."""
    c = cell * K
    g = rng.normal(size=(int(TALL / c) + 5, int(WIDE / c) + 5)).astype(np.float32)
    big = cv2.resize(g, None, fx=c, fy=c, interpolation=cv2.INTER_CUBIC) if c > 1.01 else g
    return big[int(c):int(c) + TALL, int(c):int(c) + WIDE] * 0.62


def fractal(rng, cell, octaves, gain=0.55, ridged=False):
    out, amp, total = np.zeros((TALL, WIDE), np.float32), 1.0, 0.0
    for _ in range(octaves):
        v = value_noise(rng, cell)
        out += amp * ((1 - 2 * np.minimum(np.abs(v) * 1.35, 1.0)) if ridged else v)
        total += amp
        amp, cell = amp * gain, cell / 2.03
        if cell * K < 1.0:
            break
    return out / total


def warped(img, rng, cell, by):
    y, x = np.mgrid[0:TALL, 0:WIDE].astype(np.float32)
    return cv2.remap(img, x + value_noise(rng, cell) * by * K, y + value_noise(rng, cell) * by * K, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def within(img, mask, s):
    """img smoothed over s of its pixels, only from where mask is."""
    m = mask.astype(np.float32)
    w = cv2.GaussianBlur(m, (0, 0), s)
    v = cv2.GaussianBlur(img.astype(np.float32) * (m if img.ndim == 2 else m[..., None]), (0, 0), s)
    return v / np.maximum(w if img.ndim == 2 else w[..., None], 1e-3)


def finer(img):
    return cv2.resize(img, (WIDE, TALL), interpolation=cv2.INTER_CUBIC)


def step(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def slabs(rng, size, stretch=1.0):
    """Broken rock: slabs about size of the original's pixels wide, each tilted its own way and at its own height, with a
    ledge or a cleft where two meet. Returns the height (about -1 to 1) and how near a cleft is (1 in it)."""
    y, x = np.mgrid[0:TALL, 0:WIDE].astype(np.float32) / (size * K)
    x = (x + value_noise(rng, size * 0.9) * 0.34 + value_noise(rng, size * 0.28) * 0.12) / stretch
    y = y + value_noise(rng, size * 0.9) * 0.34 + value_noise(rng, size * 0.28) * 0.12
    iy, ix = np.floor(y).astype(int) + 2, np.floor(x).astype(int) + 2
    h, w = iy.max() + 4, ix.max() + 4
    jy, jx, high, ty, tx = (rng.uniform(lo, hi, (h, w)).astype(np.float32) for lo, hi in ((0, 1), (0, 1), (-1, 1), (-1, 1), (-1, 1)))
    first, second, out = np.full(y.shape, 9.0, np.float32), np.full(y.shape, 9.0, np.float32), np.zeros(y.shape, np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            a, b = iy + oy, ix + ox
            dy, dx = y - (a - 2 + jy[a, b]), x - (b - 2 + jx[a, b])
            d = np.hypot(dy, dx)
            near = d < first
            second = np.where(near, first, np.minimum(second, d))
            first = np.where(near, d, first)
            out = np.where(near, high[a, b] * 0.55 + ty[a, b] * dy + tx[a, b] * dx, out)
    return out, np.exp(-((second - first) / 0.09) ** 2)


def cobbles(rng, size):
    """Round stones side by side: how far each point is from its stone's middle (0 to 1), and the stone's own shade."""
    y, x = np.mgrid[0:TALL, 0:WIDE].astype(np.float32) / (size * K)
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
    h, w = iy.max() + 3, ix.max() + 3
    jy, jx, own = (rng.uniform(0, 1, (h, w)).astype(np.float32), rng.uniform(0, 1, (h, w)).astype(np.float32), rng.uniform(0, 1, (h, w)).astype(np.float32))
    best, shade = np.full(y.shape, 9.0, np.float32), np.zeros(y.shape, np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            a, b = (iy + oy) % h, (ix + ox) % w
            d = np.hypot(iy + oy + jy[a, b] - y, ix + ox + jx[a, b] - x)
            near = d < best
            best, shade = np.where(near, d, best), np.where(near, own[a, b], shade)
    return np.clip(best / 0.75, 0, 1), shade


def crowns(n, im_p, land):
    """The trees as round crowns laid into the original's clumps, the largest first."""
    med = cv2.medianBlur(im_p, 5).astype(np.float32)
    soft = cv2.GaussianBlur(med, (0, 0), 1.2)
    hsv = cv2.cvtColor(soft.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    grey = cv2.cvtColor(soft.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    dark = np.maximum(cv2.GaussianBlur(grey, (0, 0), 9), cv2.GaussianBlur(grey, (0, 0), 22)) - grey
    blue = soft[..., 0] - np.maximum(soft[..., 1], soft[..., 2])
    # A clump stands out from the ground round it: darker, or as fresh green or autumn yellow more vivid and lighter.
    vivid = s * v / 255
    more = vivid - np.minimum(cv2.GaussianBlur(vivid, (0, 0), 14), cv2.GaussianBlur(vivid, (0, 0), 30))
    green = (h >= 24) & (h <= 52) & (s > 66) & (blue < -6) & ((dark > 7) | ((s > 115) & (more > 10)))
    autumn = (h >= 10) & (h <= 40) & (s > 140) & (v > 95) & (more > 14)
    where = (green | autumn) & (cv2.erode(land.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    where &= T.manmade_mask(n, land.shape, P, sheds=True, grow=6.0) == 0
    where = cv2.GaussianBlur(where.astype(np.float32), (0, 0), 1.8) > 0.5
    out = []
    left = where.copy()
    yy, xx = np.mgrid[0:where.shape[0], 0:where.shape[1]]
    for _ in range(600):
        d = cv2.distanceTransform(left.astype(np.uint8), cv2.DIST_L2, 5)
        y, x = np.unravel_index(int(np.argmax(d)), d.shape)
        r = float(d[y, x])
        if r < 2.4:
            break
        r = min(r, 20.0)
        disc = (yy - y) ** 2 + (xx - x) ** 2 <= (r * 0.95) ** 2
        left &= ~((yy - y) ** 2 + (xx - x) ** 2 <= (r * 1.12) ** 2)
        bar = np.interp(r, (3.5, 8.0), (26.0, 12.0))
        if more[disc].mean() < bar and dark[disc].mean() < bar:       # a hollow or a tuft of grass, not a bush
            continue
        col = np.median(soft[disc], axis=0)[::-1]
        out.append([round(x - P + 0.5, 2), round(y - P + 0.5, 2), round(r * 1.25 + 0.8, 2), "autumn" if autumn[disc].mean() > 0.35 else "green", [int(c) for c in col]])
    return out


def main(n):
    rng = np.random.default_rng(4000 + n)
    tune = T.TUNING.get(str(n), {})
    made = T.MANMADE.get(str(n), {})
    im = T.read(n)
    land = T.land_of(n, im)
    pad = lambda a: cv2.copyMakeBorder(a, P, P, P, P, cv2.BORDER_REFLECT_101)
    land_p = pad(land.astype(np.uint8)) > 0
    pieces = T.manmade_mask(n, im.shape[:2], 0, sheds=True, grow=4.0)
    im_p = pad(cv2.inpaint(im, pieces, 6, cv2.INPAINT_TELEA) if pieces.any() else im)

    # How far each point is from the coast, in the original's pixels: land above 0.
    big = cv2.GaussianBlur(cv2.resize(land_p.astype(np.float32), None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR), (0, 0), 2.2) > 0.5
    far = (ndimage.distance_transform_edt(big) - ndimage.distance_transform_edt(~big)).astype(np.float32) / 4
    far = cv2.resize(far, (WIDE, TALL), interpolation=cv2.INTER_AREA)
    ragged = fractal(rng, 9, 4, 0.6)
    far += ragged * 1.5 * np.exp(-np.abs(far) / 6)
    dry = far > 0

    med = cv2.medianBlur(im_p, 5)
    grey = cv2.cvtColor(med, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    core = cv2.erode(land_p.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    core = core if core.any() else land_p

    # --- The land ---
    low = within(grey, core, 7.0)
    band = within(grey, core, 2.6) - within(grey, core, 17.0)
    band = finer(band / max(float(band[core].std()) if core.any() else 1.0, 0.02))
    tall = 34.0
    d = np.maximum(far, 0)
    rock = warped(fractal(rng, 62, 7, 0.5, ridged=True), rng, 40, 12)
    parts = [slabs(rng, size, stretch) for size, stretch in ((34, 1.25), (15, 1.2), (6.5, 1.1), (3.0, 1.0))]
    crag = sum(k * cv2.GaussianBlur(v, (0, 0), s) for k, s, (v, _) in zip((0.8, 0.58, 0.36, 0.17), (2.2, 0.8, 0.45, 0.3), parts))
    cleft = np.clip(sum(k * v for k, (_, v) in zip((0.2, 0.4, 0.5), parts)), 0, 1)
    grit = fractal(rng, 2.4, 3, 0.8)
    c_land = finer(within(med, core, 3.0))[..., ::-1]
    r, g, b = c_land[..., 0], c_land[..., 1], c_land[..., 2]
    grass = step(g - np.maximum(r, b), 0.0, 9.0) * step(d, 1.0, 5.0)
    rise = 0.26 * tall * (1 - np.exp(-d / 2.6)) + 0.62 * tall * (1 - np.exp(-d / 34.0)) * (0.45 + 1.2 * finer(low))
    rough = 1 - np.exp(-d / 5.0)
    z = rise + rough * ((0.2 * tall * rock + 0.12 * tall * crag - 0.02 * tall * cleft) * (1 - 0.6 * grass) + 0.055 * tall * np.clip(band, -2.0, 2.0) + 0.028 * tall * grit * (1 - 0.4 * grass))
    z = np.maximum(z, 0.25 + 0.5 * np.minimum(d, 2.0))

    lum = c_land.mean(-1, keepdims=True)
    patch, grain, spot = fractal(rng, 13, 5, 0.62), fractal(rng, 2.6, 3, 0.7), fractal(rng, 5, 4, 0.65)
    c = lum + (c_land - lum) * 1.3
    greys = step(patch, 0.1, 0.38) * (1 - grass)
    c = c * (1 - 0.5 * greys[..., None]) + (lum * np.float32([1.12, 1.12, 1.16]) + 6) * 0.5 * greys[..., None]
    c = c * (1 + 0.34 * grain + 0.2 * spot + 0.11 * np.clip(band, -2, 2))[..., None]
    hollow = z - cv2.GaussianBlur(z, (0, 0), 3.5 * K)
    c = c * (1 + np.clip(hollow / 11.0, -0.3, 0.2))[..., None]
    c = c * (1 - 0.2 * cleft * (1 - grass))[..., None]
    tufts = np.maximum(grain, spot)
    c = c * (1 - 0.3 * grass * step(tufts, 0.05, 0.4))[..., None]
    # Pale rock is held back: the sun would burn it white.
    c = c * 1.18 + 6
    c_dry = np.clip(c / (1 + 0.42 * (np.clip(c.mean(-1, keepdims=True), 0, 255) / 225) ** 2.5), 0, 255)

    # --- What lies under the water ---
    sea = ~land_p
    wide_med = cv2.medianBlur(im_p, 11)
    sm = within(wide_med, sea, 4.0) if sea.any() else wide_med.astype(np.float32)
    blue = sm[..., 0] - np.maximum(sm[..., 1], sm[..., 2])
    deep = float(np.percentile(blue[sea], 78)) if sea.any() else 40.0
    shore = float(tune.get("tint", T.LAND_TINT))
    shelf = finer(1 - np.clip((blue - shore) / max(8.0, deep - shore), 0, 1) ** 1.1)
    shelf = np.clip(shelf, 0, 1)
    near, open_ = (finer(within(wide_med, sea, s_) if sea.any() else wide_med.astype(np.float32))[..., ::-1] for s_ in (4.0, 40.0))
    shown = step(shelf, 0.12, 0.5)[..., None]
    c_sea = near * shown + open_ * (1 - shown)
    g_sea = cv2.cvtColor(wide_med, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    b_sea = finer(within(g_sea, sea, 2.6) - within(g_sea, sea, 11.0)) if sea.any() else np.zeros((TALL, WIDE), np.float32)
    under = step(shelf, 0.08, 1.0)
    s = np.maximum(-far, 0)
    z_wet = -0.5 - 5.0 * (1 - np.exp(-s / 9.0)) + under * (4.0 * rock + 2.4 * cv2.GaussianBlur(crag, (0, 0), 1.6 * K) + 60.0 * b_sea)
    z_wet = np.minimum(z_wet, -0.3 - 0.05 * np.minimum(s, 8))
    c = c_sea * (1 + under * (0.14 * spot + 0.06 * grain) + under * np.clip((z_wet - cv2.GaussianBlur(z_wet, (0, 0), 4 * K)) / 9.0, -0.3, 0.3))[..., None]
    lum = c.mean(-1, keepdims=True)
    c_wet = np.clip((lum + (c - lum) * 1.08) * 1.02 + 2, 0, 255)

    # --- The paved quays ---
    pave = np.zeros((TALL, WIDE), np.uint8)
    for quay in made.get("quays", []):
        cv2.fillPoly(pave, [np.round((np.float32(quay["poly"]) + P) * K * 16).astype(np.int32)], 1, shift=4)
    if pave.any():
        on = cv2.GaussianBlur(pave.astype(np.float32), (0, 0), 1.2 * K)
        on = step(on + 0.18 * spot, 0.38, 0.62) * (far > 0.4)
        out, shade = cobbles(rng, 1.35)
        z = z * (1 - on) + on * (2.4 + 0.35 * (1 - out ** 2))
        stone = np.float32([112, 108, 101]) * (0.72 + 0.5 * shade - 0.5 * step(out, 0.6, 1.0) + 0.14 * patch)[..., None]
        c_dry = c_dry * (1 - on[..., None]) + stone * on[..., None]
    for shed in made.get("sheds", []):
        flat = np.zeros((TALL, WIDE), np.uint8)
        (cx, cy), (length, width) = shed["c"], shed["size"]
        cv2.fillPoly(flat, [np.round(cv2.boxPoints((((cx + P) * K, (cy + P) * K), ((length + 7) * K, (width + 7) * K), float(shed.get("angle", 0))))).astype(np.int32)], 1)
        here = (flat > 0) & dry
        if here.any():
            soft = cv2.GaussianBlur(flat.astype(np.float32), (0, 0), 1.5 * K) * dry
            z = z * (1 - soft) + float(np.median(z[here])) * soft

    # Under a pier the ground keeps below its deck.
    deck = np.zeros((TALL, WIDE), np.uint8)
    for pier in made.get("piers", []):
        for a, b in zip(pier["line"][:-1], pier["line"][1:]):
            cv2.line(deck, *(tuple(int(round((v + P) * K)) for v in q) for q in (a, b)), 1, round((float(pier.get("w", 5)) + 3) * K))
    if deck.any():
        soft = cv2.GaussianBlur(deck.astype(np.float32), (0, 0), 1.2 * K)
        z = z * (1 - soft) + np.minimum(z, 2.4) * soft

    z = np.where(dry, z, z_wet).astype(np.float32)
    colour = np.where(dry[..., None], c_dry, c_wet)
    work = os.path.join(T.WORK, "%02d" % n)
    os.makedirs(work, exist_ok=True)
    np.savez(os.path.join(work, "ground.npz"), z=z, colour=np.clip(colour, 0, 255).astype(np.uint8), shelf=(np.where(dry, 1, under) * 255).astype(np.uint8))
    trees = crowns(n, im_p, land_p)
    json.dump(trees, open(os.path.join(work, "trees.json"), "w"))
    print("ground %02d: %d crowns, z %.1f to %.1f" % (n, len(trees), z.min(), z.max()))


if __name__ == "__main__":
    args = sys.argv[1:]
    for n in range(1, 41) if args == ["all"] else [int(a) for a in args]:
        main(n)
