"""Lays the renders of the battle sprites into the game's sheets (assets/battle/ny/x4/, the originals'
names and layouts) and draws the comparison, original | new, per sheet (.shots/battle_ny/ships/).

A render comes as two pictures: the objects, and the shadow they cast on the water alone. The shadow is laid under
the objects as see-through dark blue, so it darkens whatever sea the game draws, as the original's opaque dark blue
did. Nothing has an outline (the owner's choice of 2026-12-28).

    PYTHON -I sheets.py ships        # out/ships/<hull>_<colour>_<heading>.png -> ships_0..4.webp
    PYTHON -I sheets.py sink         # out/ships/sink_<film>_<frame>.png and wreck_... -> sink_0..3, wreck_0..2.webp
    PYTHON -I sheets.py fort         # out/ships/fort_<row>_<column>.png -> fort.webp
    PYTHON -I sheets.py life         # out/ships/fun_<film>_<frame>.png -> fun_0..10.png but 5 (life:N,... for some)
    PYTHON -I sheets.py compare      # the comparison sheets of everything there is
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(HERE, "out")
DEST = os.path.join(ROOT, "assets", "battle", "ny", "x4")
ORIG = os.path.join(ROOT, "assets", "battle")
SHOTS = os.path.join(ROOT, ".shots", "battle_ny", "ships")
# Album N is BSHIPSA0..A4 then B0..B4, the same five colours twice (B differs from A in a few pixels).
# One sheet a colour is written, ships_0..4; the game draws albums 5 to 9 with them (Style.NY_SAME).
ALBUMS = ["red", "blue", "yellow", "green", "black"]


def load(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit("missing " + path)
    if im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    return im.astype(np.float32) / 255.0


def over(top, under):
    """top over under, both straight-alpha BGRA floats."""
    ta, ua = top[:, :, 3:4], under[:, :, 3:4]
    a = ta + ua * (1 - ta)
    rgb = (top[:, :, :3] * ta + under[:, :, :3] * ua * (1 - ta)) / np.maximum(a, 1e-6)
    return np.dstack([rgb, a])


def edge_fade(shape, cols, rows, cw, ch, px):
    """1 inside every frame, falling to 0 over its outer px pixels: a shadow that runs to a frame's
    edge would be cut off straight where the game stops drawing the frame."""
    h, w = shape
    y = np.arange(h, dtype=np.float32) % ch
    x = np.arange(w, dtype=np.float32) % cw
    fy = np.clip(np.minimum(y + 0.5, ch - y - 0.5) / px, 0, 1)
    fx = np.clip(np.minimum(x + 0.5, cw - x - 0.5) / px, 0, 1)
    f = np.outer(fy, fx)
    return f * f * (3 - 2 * f)


def bleed(im):
    """The colour of the see-through pixels taken from their nearest coloured neighbours, so the
    smooth filtering and mipmaps the game draws these with do not pull dark fringes in from them."""
    a = im[:, :, 3:4]
    rgb = im[:, :, :3].copy()
    filled = np.zeros_like(rgb)
    weight = np.zeros_like(a)
    for sigma in (1, 3, 9, 27):
        w = cv2.GaussianBlur(a, (0, 0), sigma)[:, :, None]
        c = cv2.GaussianBlur(rgb * a, (0, 0), sigma)
        take = (weight < 1e-4) & (w > 1e-4)
        filled = np.where(take, c / np.maximum(w, 1e-6), filled)
        weight = np.where(take, 1.0, weight)
    clear = a < 1.0 / 255
    return np.dstack([np.where(clear, filled, rgb), a])


def save(im, name):
    os.makedirs(DEST, exist_ok=True)
    out = np.clip(bleed(im) * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(DEST, name + ".png"), out, [cv2.IMWRITE_PNG_COMPRESSION, 9])


# The ships are rendered one picture a heading (ships_view.py), at four times the original's pixels, and kept at three:
# sharp on a 1440p screen, 36 MB of pixels a colour. WebP at 92 is a fifth of the PNG and shows no difference.
HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]
FRAME, HEADINGS, SHIP_SCALE = 79, 24, 3
SHIP_SHADOW, SHIP_SHADOW_RGB = 0.72, (40, 22, 8)        # BGR, against the seas of the same look


def laid(name, frame=(FRAME, FRAME), scale=SHIP_SCALE):
    """A picture of ships_view.py, sink_view.py or fort_view.py over its shadow, softened and faded towards the frame's edge."""
    picture, shade = name if isinstance(name, tuple) else (name, name + "_shadow")
    folder = os.path.join(OUT, "ships")
    obj, sh = load(os.path.join(folder, picture + ".png")), load(os.path.join(folder, shade + ".png"))[:, :, 3]
    h, w = obj.shape[:2]
    px = w / frame[0]
    sh = cv2.GaussianBlur(sh, (0, 0), px * 0.4) * edge_fade((h, w), 1, 1, w, h, min(5, frame[1] / 8) * px)
    under = np.dstack([np.full((h, w, 3), np.array(SHIP_SHADOW_RGB, np.float32) / 255, np.float32), sh * SHIP_SHADOW])
    im = over(obj, under)
    im[:, :, :3] *= im[:, :, 3:4]
    small = cv2.resize(im, (frame[0] * scale, frame[1] * scale), interpolation=cv2.INTER_AREA)
    small[:, :, :3] /= np.maximum(small[:, :, 3:4], 1e-6)
    return small


def save_webp(im, name):
    from PIL import Image
    out = np.clip(bleed(im) * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGRA2RGBA)).save(os.path.join(DEST, name + ".webp"), quality=92, method=6, exact=True)


def ships():
    f = FRAME * SHIP_SCALE
    for album, colour in enumerate(ALBUMS):
        sheet = np.zeros((len(HULLS) * f, HEADINGS * f, 4), np.float32)
        for row, hull in enumerate(HULLS):
            for k in range(HEADINGS):
                sheet[row * f:(row + 1) * f, k * f:(k + 1) * f] = laid(("%s_%s_%02d" % (hull, colour, k), "%s_shadow_%02d" % (hull, k)))
        save_webp(sheet, "ships_%d" % album)
        print("ships_%d" % album, colour)


def sinking():
    """The sinking films and the wrecks (sink_view.py)."""
    for name, frame, films, frames in (("sink", (FRAME, FRAME), 4, 10), ("wreck", (73, 38), 3, 5)):
        for k in range(films):
            save_webp(np.hstack([laid("%s_%d_%d" % (name, k, f), frame) for f in range(frames)]), "%s_%d" % (name, k))
            print("%s_%d" % (name, k))


def fort():
    """The port's fort (fort_view.py): 8 sizes by 6 damages, the last size one frame only."""
    w, h = 92 * 4, 67 * 4
    sheet = np.zeros((8 * h, 6 * w, 4), np.float32)
    for row in range(8):
        for col in range(1 if row == 7 else 6):
            sheet[row * h:(row + 1) * h, col * w:(col + 1) * w] = laid(("fort_%d_%d" % (row, col), "fort_shadow_%d_%d" % (row, col)), (92, 67), 4)
    save_webp(sheet, "fort")
    print("fort")


# The sea life (life_view.py): the films' frames and how many of them; film 5, the rings on the water, is effects.py's.
LIFE = {0: (36, 17, 15), 1: (36, 17, 15), 2: (76, 49, 18), 3: (76, 49, 18), 4: (79, 79, 10), 6: (58, 42, 8), 7: (79, 33, 22), 8: (79, 33, 22), 9: (56, 38, 16), 10: (56, 38, 16)}


def life(films):
    for k in films:
        w, h, frames = LIFE[k]
        save(np.hstack([laid("fun_%d_%d" % (k, f), (w, h), 4) for f in range(frames)]), "fun_%d" % k)
        print("fun_%d" % k)


def flat_on_sea(im, sea=(150, 100, 45)):
    rgb = im[:, :, :3] * 255
    a = im[:, :, 3:4]
    return (rgb * a + np.array(sea, np.float32) * (1 - a)).astype(np.uint8)


# The sheets this folder makes, for compare() (the battle's boards in the same folder are another
# tool's), and the sea life's frame widths, so its long strips are wrapped into rows.
MINE = (["ships_%d" % k for k in range(len(ALBUMS))] + ["sink_%d" % k for k in range(4)] + ["wreck_%d" % k for k in range(3)]
        + ["smoke_%d" % k for k in range(6)] + ["ram", "splash", "blast", "puff", "ball", "white_flag", "fort"]
        + ["fun_%d" % k for k in range(11)])
FUN_W = {0: 36, 1: 36, 2: 76, 3: 76, 4: 79, 5: 49, 6: 58, 7: 79, 8: 79, 9: 56, 10: 56}


def compare(names=None, zoom=2, wrap=3000):
    """One picture per sheet: the original over the new one, both on the same sea blue at the new
    one's scale (the original enlarged without smoothing), zoom times the original's size (four for
    the small sea life); a long strip is cut into rows of whole frames at most `wrap` wide."""
    os.makedirs(SHOTS, exist_ok=True)
    names = names or [n for n in MINE if any(os.path.exists(os.path.join(DEST, n + e)) for e in (".png", ".webp"))]
    for name in names:
        orig = load(os.path.join(ORIG, name + ".png"))
        new = load(os.path.join(DEST, name + (".png" if os.path.exists(os.path.join(DEST, name + ".png")) else ".webp")))
        h, w = orig.shape[:2]
        z = 4 if name.startswith("fun_") and h < 60 else zoom
        H, W = int(h * z), int(w * z)
        a = flat_on_sea(cv2.resize(orig, (W, H), interpolation=cv2.INTER_NEAREST))
        b = cv2.resize(flat_on_sea(new), (W, H), interpolation=cv2.INTER_AREA)
        fw = FUN_W.get(int(name[4:]), w) * z if name.startswith("fun_") else W
        per = max(1, wrap // fw) * fw if W > wrap else W
        rows = []
        for x in range(0, W, per):
            pa, pb = a[:, x:x + per], b[:, x:x + per]
            pad = per - pa.shape[1]
            pa = np.pad(pa, ((0, 0), (0, pad), (0, 0)), constant_values=32)
            pb = np.pad(pb, ((0, 0), (0, pad), (0, 0)), constant_values=32)
            rows += [pa, np.full((3, per, 3), 90, np.uint8), pb, np.full((8, per, 3), 32, np.uint8)]
        cv2.imwrite(os.path.join(SHOTS, name + ".png"), np.vstack(rows))
    print("compare:", len(names), "sheets in", SHOTS)


if __name__ == "__main__":
    for what in sys.argv[1:]:
        if what == "ships":
            ships()
        elif what == "compare":
            compare()
        elif what.startswith("compare:"):
            compare(what[8:].split(","))
        elif what == "sink":
            sinking()
        elif what == "fort":
            fort()
        elif what == "life":
            life(LIFE)
        elif what.startswith("life:"):
            life([int(k) for k in what[5:].split(",")])
