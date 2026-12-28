"""Lays the renders of the battle sprites into the game's sheets (assets/battle/ny/x4/, the originals'
names and layouts) and draws the comparison, original | new, per sheet (.shots/battle_ny/ships/).

A render comes as two pictures (kit.Sheet.render_split): the objects, and the shadow they cast on the
water alone. The shadow is laid under the objects as see-through dark blue-black (SHADOW of the
render's darkness), so it darkens whatever sea the game draws as the original's opaque dark blue
did. The objects have a thin dark line round them where the tables below say so; the ships, sailing,
sinking and wrecked, have had none since 2026-12-28 (the owner's choice of two).

    PYTHON -I sheets.py ships        # out/ships/ships_<colour>.png -> ships_0..4.png
    PYTHON -I sheets.py fx           # out/fx/* -> sink_0..3, wreck_0..2, ram, splash, ... (fx:NAME,... for some)
    PYTHON -I sheets.py fort         # out/fort/fort -> fort.png
    PYTHON -I sheets.py life         # out/life/fun_N -> fun_0..10.png (life:N,... for some)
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
SHADOW = 0.5
SHADOW_RGB = (20, 14, 8)        # BGR, a deep sea-blue black
INK_RGB = (14, 18, 24)          # BGR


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


def ink(obj, px, strength=0.7, solid_at=0.5):
    """A thin dark line round obj's solid outline (alpha over solid_at), px wide."""
    a = obj[:, :, 3]
    solid = (a > solid_at).astype(np.uint8)
    k = max(1, int(round(px * 2 + 1)))
    grown = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    grown = cv2.GaussianBlur(grown, (0, 0), 0.5)
    line = np.zeros_like(obj)
    line[:, :, :3] = np.array(INK_RGB, np.float32) / 255
    line[:, :, 3] = grown * strength
    return over(obj, line)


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


def assemble(name, suffix=""):
    """out/<name><suffix>.png, or its four interleaved renders put together frame by frame."""
    import json
    meta_path = os.path.join(OUT, name + ".json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else None
    if not meta or not meta.get("passes"):
        return load(os.path.join(OUT, name + suffix + ".png")), meta
    cw, ch = meta["cw"] * meta["scale"], meta["ch"] * meta["scale"]
    result = None
    for tag in meta["passes"]:
        part = load(os.path.join(OUT, "%s%s_%s.png" % (name, suffix, tag)))
        if result is None:
            result = np.zeros_like(part)
        a, b = int(tag[0]), int(tag[1])
        for r in range(b, meta["rows"], 2):
            for c in range(a, meta["cols"], 2):
                sl = (slice(r * ch, (r + 1) * ch), slice(c * cw, (c + 1) * cw))
                result[sl] = part[sl]
    return result, meta


def compose(name, shadow=SHADOW, line=1.0, blur=1.0, fade=5, solid_at=0.5):
    """out/<name>.png over its shadow, with the ink line (px at the render's scale, 0 for none) round
    what is more solid than solid_at, and the shadow faded over the outer `fade` pixels (the
    original's) of every frame."""
    obj, meta = assemble(name)
    if line:
        obj = ink(obj, line, solid_at=solid_at)
    try:
        sh = assemble(name, "_shadow")[0][:, :, 3]
    except SystemExit:
        return obj
    if blur:
        sh = cv2.GaussianBlur(sh, (0, 0), blur)
    if meta and fade:
        sh = sh * edge_fade(sh.shape, meta["cols"], meta["rows"], meta["cw"] * meta["scale"],
                            meta["ch"] * meta["scale"], fade * meta["scale"])
    under = np.zeros_like(obj)
    under[:, :, :3] = np.array(SHADOW_RGB, np.float32) / 255
    under[:, :, 3] = sh * shadow
    return over(obj, under)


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


def ships():
    made = {}
    for colour in sorted(set(ALBUMS)):
        base = os.path.join(OUT, "ships", "ships_%s" % colour)
        if os.path.exists(base + ".png") or os.path.exists(base + ".json"):
            made[colour] = compose(os.path.join("ships", "ships_" + colour), line=0)
    for album, colour in enumerate(ALBUMS):
        if colour in made:
            save(made[colour], "ships_%d" % album)
            print("ships_%d" % album, colour)


# Each render of render_fx.py / render_fort.py / render_life.py: (render, shadow strength, ink line
# in render pixels, [(game sheet, row)...]) -- a render of several rows is cut into one sheet a row.
FX = {
    "fx/sink": (SHADOW, 0, [("sink_%d" % k, k) for k in range(4)]),
    "fx/wreck": (0.4, 0, [("wreck_%d" % k, k) for k in range(3)]),
    "fx/ram": (0.22, 0, [("ram", 0)]),
    "fx/splash": (0.3, 0, [("splash", 0)]),
    "fx/blast": (0.0, 0, [("blast", 0)]),
    "fx/puff": (0.0, 0, [("puff", 0)]),
    "fx/ball": (0.0, 1.2, [("ball", 0)]),
    "fx/smoke": (0.0, 0, [("smoke_%d" % k, k) for k in range(6)]),
    "fx/flag": (0.0, 1.4, [("white_flag", 0)]),
    "fort/fort": (0.5, 1.4, [("fort", 0)]),
}
# The sea life (render_life.py): the ink only round the creatures, which are solid, not round the
# foam and spray (at most three quarters opaque) or what shows faded under the surface.
LIFE = {"life/fun_%d" % k: (0.3, 1.6, [("fun_%d" % k, 0)]) for k in range(11)}
LIFE_SOLID = 0.9


def fx(names=None, table=None, solid_at=0.5):
    for render, (shadow, line, rows) in (table or FX).items():
        if names and render.split("/")[-1] not in names:
            continue
        if not (os.path.exists(os.path.join(OUT, render + ".png")) or os.path.exists(os.path.join(OUT, render + ".json"))):
            continue
        im = compose(render, shadow=shadow, line=line, solid_at=solid_at)
        if render == "fx/smoke":
            # A puff reaching a frame's edge would be cut off straight there.
            im[:, :, 3] *= edge_fade(im.shape[:2], 4, 6, 120, 120, 6)
        meta_rows = len({r for _, r in rows}) if len(rows) > 1 else 1
        ch = im.shape[0] // max(meta_rows, max(r for _, r in rows) + 1)
        for name, r in rows:
            save(im[r * ch:(r + 1) * ch], name)
            print(name)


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
    names = names or [n for n in MINE if os.path.exists(os.path.join(DEST, n + ".png"))]
    for name in names:
        orig = load(os.path.join(ORIG, name + ".png"))
        new = load(os.path.join(DEST, name + ".png"))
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
        elif what == "fx":
            fx()
        elif what.startswith("fx:"):
            fx(what[3:].split(","))
        elif what == "fort":
            fx(["fort"])
        elif what == "life":
            fx(None, LIFE, LIFE_SOLID)
        elif what.startswith("life:"):
            fx(["fun_%s" % k for k in what[5:].split(",")], LIFE, LIFE_SOLID)
