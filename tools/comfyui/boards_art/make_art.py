"""The drawings the original paints into its boards and the port card, made for Grafikk: ny from the
masters objects_render.py and art_render.py render (render/<id>.png, git-ignored):

    PYTHON -I tools/comfyui/boards_art/make_art.py [render [ID ...]] [boards]

render first renders the masters (all, or the ids given); the pictures are then made from the masters there are:

    assets/map/ny/x4/card_kontor.png   the port card's kontor button (57 x 54 at four times)
    assets/map/ny/x4/card_yard.png     the port card's yard, frame 0 the ribs, frame 1 the hull
    assets/info/ny/x4/quill.png        the book's inkwell and quill
    pieces/castle.png, factory.png     the fort boards' castle and the factory board's building
    pieces/hold.png, hull.png          the fleets' holds: our own with its beams, a strange one's planked stern (drawn here)
    pieces/shelf.png, cabinet.png      the arsenal's shelf and the port card's three
    pieces/arsenal_kontor.png          the arsenal's kontor, from the harbor view's own (assets/harbor/ny/parts)
    pieces/parrot.png                  the first help's parrot
    pieces/chronicle_globe.png         the Chronik's globe on black, its frame's 98 x 97: frame 0
                                       of the ny globe film (tools/comfyui/films_ny/globe.py), which
                                       turns over it on a clear background
    pieces/ships_hulls.png             the yard list's hull shadows, under the new GSHIPS pictures
    pieces/ships_yard.png              the yard list's sketch of the slip, top right
    pieces/finance_wash.png            the finance board's chest and coins, a shading of its paper
    pieces/battle_wash.png             the battle paper's ships, a shading of BINTRO's and the
                                       AUSWERTUNG's paper, from the painting in papers_ny
    pieces/harbour_wash.png            the fleet board's harbour, a shading of its paper

The pieces are what tools/comfyui/ui/dialogs_ny.json and tools/comfyui/battle/boards/boards_ny.json lay on the boards
in place of the original's drawing ("drawn") or its faded picture ("washes"); boards rebuilds the boards that have
them and writes the comparisons into .shots/boards_art/.

What the original presses into its paper is rendered in the board's own pixels (OBJECTS), so the arrows, the numbers
and the stock's pictures the game draws lie where they do on the original's; its wood, stone, tiles and coins are
made here (textures(), coins()), and pressed() gives it the dark edge and the light rim it has in the paper.

A wash is a shading: how much lighter or darker than the bare paper it makes it, its shadows warmed (blue taken down
more than red) as sepia, stored over the whole board at twice its size as a 16-bit PNG (32768 leaves the paper as it is).

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RENDER = HERE / "render"
PIECES = HERE / "pieces"
PAINTED = ROOT / "tools/comfyui/papers_ny/paint"
SHOTS = ROOT / ".shots/boards_art"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
X = 4
sys.path.insert(0, str(ROOT / "tools/comfyui/icons/commands"))
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import make_sheets as MS  # noqa: E402
import dialogs_ny as D  # noqa: E402
import vellum as V  # noqa: E402

# The yard: how far its sand fades out at the edge (units), and the line round what stands off it
# (0: none; a line round the ribs reads as a black cage at 54 x 38).
SAND_FEATHER = 1.6
YARD_LINE = 0.0
# The hull shadows under the yard list's GSHIPS pictures: dark brown, offset down and right, soft.
HULL_SHADOW = dict(colour=(0x10, 0x14, 0x1c), alpha=0.5, offset=1.5, grow=0.75, blur=1.1)
# The washes: the sepia warmth (each channel's power on a shade under the paper's, B, G, R).
SEPIA = (1.3, 1.08, 0.9)


GLOBE_FILM = ROOT / "tools/comfyui/films_ny/globe.py"


# What objects_render.py builds, and the box of its board (x0, y0, x1, y1) that each picture covers.
OBJECTS = {"castle": (4, 30, 138, 140), "factory": (30, 40, 144, 132), "hold": (2, 34, 150, 150), "shelf": (2, 52, 150, 128),
           "cabinet": (0, 36, 154, 132), "houses": (0, 0, 57, 54), "finance": (0, 0, 423, 383), "parrot": (0, 0, 104, 98), "quill": (0, 0, 161, 146)}
TEXTURES = RENDER / "textures"


def render(ids):
    """The masters: art_render.py's, and for "globe" frame 0 of the Chronik's ny globe film
    (tools/comfyui/films_ny/globe.py, the films' own camera and light), so the film, which turns
    on a clear background over the panel, covers the still exactly."""
    ids = list(ids)
    if "globe" in ids:
        ids.remove("globe")
        cmd = [BLENDER, "-b", "-P", str(GLOBE_FILM), "--", str(RENDER / "globe_film"), "frames=0", "scale=4", "samples=96"]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (RENDER / "globe_film" / "000.png").replace(RENDER / "globe.png")
    things = [i for i in ids if i in OBJECTS]
    if things:
        textures()
        coins()
        cmd = [BLENDER, "-b", "-P", str(HERE / "objects_render.py"), "--", str(TEXTURES), str(RENDER)]
        cmd += ["%s=%s" % (i, ",".join(map(str, OBJECTS[i]))) for i in things]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ids = [i for i in ids if i not in OBJECTS]
    if ids:
        cmd = [BLENDER, "-b", "-P", str(HERE / "art_render.py"), "--", str(RENDER)] + ids
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def master(name):
    img = cv2.imread(str(RENDER / (name + ".png")), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit("no master render/%s.png (make_art.py render %s)" % (name, name))
    return img


def alpha_box(a, thresh=0.5):
    ys, xs = np.nonzero(a > thresh)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def write(path, img):
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("wrote", path.relative_to(ROOT), img.shape[1], "x", img.shape[0])


def to_u8(rgba):
    return np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8)


# --- The textures of what is built (objects_render.py) --------------------------------------------

def save_texture(name, colour, height):
    TEXTURES.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(TEXTURES / (name + ".png")), to_u8(colour))
    height = (height - height.min()) / np.ptp(height)
    cv2.imwrite(str(TEXTURES / (name + "_h.png")), np.uint16(height * 65535))


def masonry(rng, size, course, long_, joint, wild):
    """Stones in courses over size x size units: how high each point stands (0 in the joints), and a number to
    each stone, -1..1. wild: how far the joints stray (units)."""
    n = size * X
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / X
    y, x = y + wild * V.fbm(rng, n, n, 22, 22, 3), x + wild * V.fbm(rng, n, n, 18, 18, 3)
    row = np.floor(y / course).astype(int)
    off, tone = np.minimum(y - row * course, (row + 1) * course - y), np.zeros((n, n), np.float32)
    for r in range(row.min(), row.max() + 1):
        here = row == r
        ends = np.cumsum(np.r_[-long_ * rng.uniform(1, 2), long_ * rng.uniform(0.6, 1.45, int(size / long_ * 1.6) + 6)])
        k = np.clip(np.searchsorted(ends, x[here]) - 1, 0, len(ends) - 2)
        off[here] = np.minimum(off[here], np.minimum(x[here] - ends[k], ends[k + 1] - x[here]))
        tone[here] = rng.uniform(-1, 1, len(ends))[k]
    return np.sin(np.clip((off - joint / 2) / 0.6, 0, 1) * np.pi / 2), tone


def calmed(wood, share):
    """The wood with only this share of its grain."""
    return cv2.GaussianBlur(wood, (0, 0), 12) * (1 - share) + wood * share


def textures():
    """The wood is the planks' (vellum.py), four boards of it, once with less grain; the castle's and the factory's stone; the houses'
    rubble; and the roofs' tiles."""
    rng = np.random.default_rng([V.SEED, 70])
    boards = np.vstack([V.grain(rng, 160, 12) for _ in range(4)])
    save_texture("wood", boards, cv2.GaussianBlur(boards.mean(2), (0, 0), 0.8))
    calm = calmed(boards, 0.5)
    save_texture("calm", calm, cv2.GaussianBlur(calm.mean(2), (0, 0), 0.8))
    for name, size, stones, colour, spread, joints, seed in (("stone", 120, (2.5, 4.4, 0.3, 0.4), (80, 104, 114), 0.12, 0.38, 71), ("rubble", 60, (1.6, 2.6, 0.2, 0.5), (112, 140, 156), 0.05, 0.13, 73)):
        rng = np.random.default_rng([V.SEED, seed])
        high, tone = masonry(rng, size, *stones)
        n = size * X
        rough = V.fbm(rng, n, n, 9, 9, 4)
        light = (1 + spread * tone + 0.22 * rough + 0.16 * V.fbm(rng, n, n, 130, 130, 3)) * (1 - joints + joints * high)
        warm = np.clip(V.fbm(rng, n, n, 60, 60, 3) + 0.1, 0, 1)[..., None] * np.float32([-0.16, -0.05, 0.05])
        save_texture(name, np.float32(colour) / 255 * light[..., None] * (1 + warm), high + 0.35 * rough)
    rng = np.random.default_rng([V.SEED, 72])
    down, across = 2.4, 1.5     # units from tile to tile
    y, x = np.mgrid[0:24 * X, 0:30 * X].astype(np.float32) / X
    row = np.floor(y / down)
    at = (x + 0.5 * across * (row % 2)) / across
    low, one = y / down - row, np.floor(at)     # how far down its row; which tile
    hump = np.sqrt(np.clip(1 - ((at - one) * 2 - 1) ** 2, 0, 1))
    tone = rng.uniform(-1, 1, (12, 20))[row.astype(int), one.astype(int) % 20]
    light = (1 + 0.16 * tone + 0.15 * V.fbm(rng, *y.shape, 8, 8, 3)) * (0.55 + 0.45 * hump * (0.35 + 0.65 * np.clip(low * 3, 0, 1)))
    save_texture("tiles", np.float32([44, 52, 150]) / 255 * light[..., None], hump * 0.8 + low * 0.9)


def coins():
    """The two faces of a coin: a cross with a ball in each corner, and a crowned shield; both in a ring of beads."""
    n = 512
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1
    r, at = np.hypot(x, y), np.arctan2(y, x)
    step = lambda v, soft=0.012: np.clip(v / soft + 0.5, 0, 1)
    ring = step(r - 0.93) + 0.7 * step(0.045 - np.abs(r - 0.68)) * step(np.cos(at * 40), 0.8) + 0.5 * step(0.02 - np.abs(r - 0.60))
    letters = step(0.085 - np.abs(r - 0.80)) * step(np.sin(at * 23) + 0.7 * np.sin(at * 61), 0.4) * 0.8
    cross = np.maximum(step(0.07 + 0.05 * r - np.abs(x)), step(0.07 + 0.05 * r - np.abs(y))) * step(0.54 - r)
    balls = step(0.08 - np.hypot(np.abs(x) - 0.27, np.abs(y) - 0.27))
    shield = step(0.30 - np.abs(x) - 0.55 * np.clip(y - 0.05, 0, 1) ** 1.5) * step(y + 0.22) * step(0.46 - y)
    charge = shield * (0.7 + 0.5 * np.sign(x) * np.sign(y - 0.08)) + step(0.28 - np.abs(x)) * step(0.10 + 0.06 * np.cos(x * 34) - np.abs(y + 0.36)) * 0.9
    rng = np.random.default_rng([V.SEED, 75])
    for name, face in (("coin_a", cross + balls), ("coin_b", charge)):
        high = cv2.GaussianBlur((ring + letters + face).astype(np.float32), (0, 0), 3)
        worn = 1 + 0.12 * V.fbm(rng, n, n, 60, 60, 4)
        save_texture(name, np.float32([74, 150, 196]) / 255 * ((0.62 + 0.38 * np.clip(high, 0, 1)) * worn)[..., None], high)


def pressed(picture, deep=0.62, edge=0.26):
    """A thing (premultiplied, X pixels a unit) lying in a hollow of the paper, as the original's do: dark close
    round it, and past that the paper's edge catching the light, most at the lower right."""
    a = picture[..., 3]
    off = cv2.distanceTransform(np.uint8(a < 0.5), cv2.DIST_L2, 5) / X
    dark = deep * np.exp(-(off / 1.5) ** 2)
    rise = cv2.GaussianBlur(np.exp(-((off - 3.6) / 1.5) ** 2), (0, 0), 1.5)
    wide = cv2.GaussianBlur(a, (0, 0), 5 * X)
    slope = -(cv2.Sobel(wide, cv2.CV_32F, 1, 0) + cv2.Sobel(wide, cv2.CV_32F, 0, 1))
    glow = rise * edge * np.clip(1 + slope / (np.abs(slope).max() + 1e-6), 0, 2)
    room = np.minimum.outer(*[np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (1.5 * X), 0, 1) for n in a.shape])
    dark, glow = dark * room, glow * room
    out = np.dstack([np.float32([0.68, 0.90, 1.0]) * glow[..., None], glow]).astype(np.float32)
    D.over(out, np.dstack([np.float32([0.02, 0.06, 0.10]) * dark[..., None], dark]).astype(np.float32), 0, 0)
    D.over(out, picture, 0, 0)
    return out


def built(name):
    x0, y0, x1, y1 = OBJECTS[name]
    return cv2.resize(D.premul(master(name)), ((x1 - x0) * X, (y1 - y0) * X), interpolation=cv2.INTER_AREA)


# --- The port card -------------------------------------------------------------------------------

def card_kontor():
    write(ROOT / "assets/map/ny/x4/card_kontor.png", D.unpremul_u8(pressed(built("houses"), 0.45, 0.10)))


def yard_frame(frame):
    """A yard frame at four times (216 x 152): the render with its sand faded out at the edge and a
    line round what stands off the sand; premultiplied floats."""
    full = cv2.resize(D.premul(master("yard_%d" % frame)), (54 * X, 38 * X), interpolation=cv2.INTER_AREA)
    body = cv2.resize(D.premul(master("yard_%d_body" % frame)), (54 * X, 38 * X), interpolation=cv2.INTER_AREA)
    a, ab = full[..., 3], body[..., 3]
    d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    feather = np.clip(d / (SAND_FEATHER * X), 0, 1)
    new_a = np.maximum(ab, a * feather)
    pic = full * (new_a / np.maximum(a, 1e-6))[..., None]
    pic[..., 3] = new_a
    sand = np.clip(a * feather - ab, 0, 1)
    out_body = cv2.distanceTransform((ab < 0.3).astype(np.uint8), cv2.DIST_L2, 5)
    line = np.clip(YARD_LINE + 0.5 - out_body, 0, 1) * (ab < 0.3) * (1 - np.clip(sand * 2, 0, 1)) if YARD_LINE else np.zeros_like(a)
    layer = np.zeros_like(pic)
    layer[..., :3] = MS.LINE / 255 * line[..., None]
    layer[..., 3] = line
    D.over(layer, pic, 0, 0)
    return layer


def card_yard():
    sheet = np.hstack([yard_frame(0), yard_frame(1)])
    write(ROOT / "assets/map/ny/x4/card_yard.png", D.unpremul_u8(sheet))
    return sheet


# --- The boards' drawings -------------------------------------------------------------------------

def objects():
    """What lies in the paper of the fort's board, the factory's, the fleets' holds, the arsenal's and the port card."""
    for name in OBJECTS:
        if name not in ("houses", "finance", "parrot", "quill"):
            write(PIECES / (name + ".png"), D.unpremul_u8(pressed(built(name))))
    write(PIECES / "hull.png", D.unpremul_u8(pressed(hull())))


# A strange fleet's hull (GSECT frame 1, BSECT's; board pixels, HULL_BOX): its outline down the left side, its keel's
# half width at its top and foot, how far apart its planks lie at the keel and how steeply they fall from it there.
HULL_BOX = (2, 34, 146, 146)
HULL_LINE = [(19.5, 39.5), (19.0, 54), (15.5, 66), (10.5, 78), (9.2, 92), (12.5, 107), (21, 120), (35, 131), (52, 138), (74.5, 140.4)]
HULL_KEEL, HULL_KEEL_WIDE = 74.5, (4.4, 7.6)
HULL_PLANKS = [(40, 0.16), (53, 0.20), (66, 0.24), (79, 0.30), (92, 0.38), (104, 0.48), (115, 0.60), (126, 0.74), (150, 0.9)]


def hull():
    """The stern of a fleet that is not ours, its planks rising to the keel's post from both sides."""
    k = 2 * X   # drawn at twice the size
    x0, y0, x1, y1 = HULL_BOX
    h, w = (y1 - y0) * k, (x1 - x0) * k
    line = np.float32(HULL_LINE)
    # Its corners rounded off, and the same on the other side.
    fine = np.linspace(0, len(line) - 1, 181)
    left = np.stack([np.interp(fine, np.arange(len(line)), line[:, i]) for i in (0, 1)], 1).astype(np.float32)
    left[1:-1] = cv2.GaussianBlur(left, (1, 41), 0, sigmaY=11, borderType=cv2.BORDER_REPLICATE)[1:-1]
    ring = np.concatenate([left, np.stack([2 * HULL_KEEL - left[::-1, 0], left[::-1, 1]], 1)])
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.int32(np.round((ring - [x0, y0]) * k * 16))], 255, cv2.LINE_AA, 4)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / k
    y, x = y + y0, x + x0
    side = np.abs(x - HULL_KEEL)
    # Which plank a point lies on, and how far across it: the planks' seams are lines that fall away from the keel.
    at, fall = np.float32(HULL_PLANKS).T
    seams = np.stack([a + f * side + 0.0016 * side ** 2 for a, f in zip(at, fall)])
    which = np.clip((y[None] >= seams).sum(0) - 1, 0, len(at) - 2)
    upper, lower = np.take_along_axis(seams, which[None], 0)[0], np.take_along_axis(seams, which[None] + 1, 0)[0]
    across = (y - upper) / (lower - upper)
    rng = np.random.default_rng([V.SEED, 74])
    wood, tones = np.zeros((h, w, 3), np.float32), rng.uniform(0.86, 1.12, (2, len(at)))
    for half in (0, 1):
        for i in range(len(at) - 1):
            board = calmed(V.grain(rng, 80, 14), 0.55)
            here = (which == i) & ((x > HULL_KEEL) == bool(half))
            wood[here] = cv2.remap(board, (side * X).astype(np.float32), (np.clip(across, 0, 0.99) * 14 * X).astype(np.float32), cv2.INTER_LINEAR)[here] * tones[half, i]
    gap = np.minimum(across, 1 - across) * (lower - upper)
    height = 2.2 * np.clip(gap / 0.9, 0, 1) ** 0.6
    # The post, broader at its foot, stands proud of the planks.
    wide = np.interp(y, (39, 140), HULL_KEEL_WIDE)
    post = np.clip((wide - side) * k / 2 + 0.5, 0, 1)
    grain = cv2.resize(np.transpose(calmed(V.grain(rng, y1 - y0, 18), 0.55), (1, 0, 2)), (18 * k, h), interpolation=cv2.INTER_CUBIC)
    cx = int((HULL_KEEL - x0 - 9) * k)
    upright = wood.copy()
    upright[:, cx:cx + 18 * k] = grain
    wood = wood * (1 - post[..., None]) + upright * 0.95 * post[..., None]
    height = height * (1 - post) + post * (4.5 + 1.5 * np.clip((wide - side) / 1.2, 0, 1))
    # The whole of it round: it falls away at its sides and its foot.
    inside = cv2.distanceTransform(np.uint8(mask > 127), cv2.DIST_L2, 5) / k
    bulge = np.sqrt(np.clip(1 - (1 - np.clip(inside / 34, 0, 1)) ** 2, 0, 1))
    light = V.lit(cv2.GaussianBlur((height * k / 2).astype(np.float32), (0, 0), 1.2), 0.9) * (0.36 + 0.72 * bulge)
    light = light * (1 - 0.65 * np.exp(-(np.clip(y - 39.5, 0, 9) / 1.6) ** 2))
    light = light * (1 - 0.5 * np.exp(-(np.clip(side - wide, 0, 99) / 1.4) ** 2) * (side > wide) * (x > HULL_KEEL))
    a = (mask / 255.0).astype(np.float32)[..., None]
    out = np.dstack([np.clip(wood * 0.98 * light[..., None], 0, 1) * a, a]).astype(np.float32)
    return cv2.resize(out, ((x1 - x0) * X, (y1 - y0) * X), interpolation=cv2.INTER_AREA)


def arsenal_kontor():
    """The harbor's kontor (tools/blender/harbor_view.py) in the original's rect (148, 62, 64 x 52), in the box its
    drawing fills: it is the same house."""
    orig = cv2.imread(str(ROOT / "assets/harbor/arsenal.png"), cv2.IMREAD_UNCHANGED)
    rx, ry, rw, rh = 148, 62, 64, 52
    m = D.keep_mask(orig, (rx, ry, rw, rh), [], loose=True)[ry:ry + rh, rx:rx + rw]
    x0, y0, x1, y1 = [v * X for v in alpha_box(m.astype(np.float32))]
    house = D.premul(cv2.imread(str(ROOT / "assets/harbor/ny/parts/kontor.png"), cv2.IMREAD_UNCHANGED))
    bx0, by0, bx1, by1 = alpha_box(house[..., 3])
    house = house[by0:by1, bx0:bx1]
    s = min((x1 - x0) / house.shape[1], (y1 - y0) / house.shape[0])
    house = cv2.resize(house, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    out = np.zeros((rh * X, rw * X, 4), np.float32)
    D.over(out, house, (x0 + x1 - house.shape[1]) // 2, y1 - house.shape[0])
    write(PIECES / "arsenal_kontor.png", D.unpremul_u8(pressed(out, 0.35, 0.10)))


def chronicle_globe():
    """The globe in its frame (44, 57, 98 x 97) on the original's black: frame 0 of the ny globe film
    (96 x 96 at four times, render/globe.png), where the film plays (ChronicleBoard: the panel's
    45, 57), so the turning film covers it."""
    orig = cv2.imread(str(ROOT / "assets/chronicle/panel.png"), cv2.IMREAD_UNCHANGED)
    fx, fy, fw, fh = 44, 57, 98, 97
    cell = orig[fy:fy + fh, fx:fx + fw, :3].astype(np.float32)
    lum = cell @ np.float32([0.114, 0.587, 0.299])
    black = np.median(cell[lum < 24].reshape(-1, 3), axis=0) / 255
    film = master("globe").astype(np.float32) / 255
    a = film[..., 3:4]
    out = np.zeros((fh * X, fw * X, 3), np.float32) + black
    ax, ay = (45 - fx) * X, (57 - fy) * X
    h, w = min(film.shape[0], out.shape[0] - ay), min(film.shape[1], out.shape[1] - ax)
    out[ay:ay + h, ax:ax + w] = film[:h, :w, :3] * a[:h, :w] + out[ay:ay + h, ax:ax + w] * (1 - a[:h, :w])
    write(PIECES / "chronicle_globe.png", np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8))


# FUN_00046da0: each hull's GSHIPS frame (result_ships.png, 70 x 48) and its place on the yard list.
YARD_PICTURES = {"galleon": (28, 57, 8), "frigate": (28, 99, 6), "corvette": (32, 136, 2), "fluyt": (32, 174, 0),
                 "brig": (37, 212, 4)}
SHIPS_HULLS_RECT = (20, 50, 100, 224)
SHIPS_YARD_RECT = (284, 6, 74, 52)
SHIPS_YARD_BOX = (296, 12, 350, 53)  # the original sketch's ship and slip, measured on the board


def parrot():
    """The parrot on its perch over the first help's top right corner (GPANELFH): the post goes into the paper and has
    a soft shadow on it, as the branch's end has."""
    bird = built("parrot")
    y = np.arange(bird.shape[0], dtype=np.float32) / X
    bird *= (1 - np.clip((y - 87) / 8, 0, 1) ** 1.5)[:, None, None]
    lying = cv2.GaussianBlur(np.roll(bird[..., 3], (round(1.2 * X), round(1.6 * X)), (0, 1)), (0, 0), 1.5 * X)
    lying *= 0.6 * np.clip((y - 63) / 5, 0, 1)[:, None]
    under = np.zeros_like(bird)
    under[..., 3] = lying
    write(PIECES / "parrot.png", D.unpremul_u8(bird + under * (1 - bird[..., 3:])))


def ships_hulls():
    """The yard list's black hull shapes under its GSHIPS pictures, again as the shadows of the new
    pictures (assets/battle/ny/x4/result_ships.png): each frame's outline, grown a little, cast down
    and right, soft."""
    sheet = cv2.imread(str(ROOT / "assets/battle/ny/x4/result_ships.png"), cv2.IMREAD_UNCHANGED)
    rx, ry, rw, rh = SHIPS_HULLS_RECT
    a = np.zeros((rh * X, rw * X), np.float32)
    fw, fh = 70 * X, 48 * X
    for x, y, frame in YARD_PICTURES.values():
        cell = sheet[0:fh, frame * fw:(frame + 1) * fw, 3].astype(np.float32) / 255
        px, py = int((x - rx + HULL_SHADOW["offset"]) * X), int((y - ry + HULL_SHADOW["offset"]) * X)
        a[py:py + fh, px:px + fw] = np.maximum(a[py:py + fh, px:px + fw], cell)
    k = int(HULL_SHADOW["grow"] * X) * 2 + 1
    a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    a = cv2.GaussianBlur(a, (0, 0), HULL_SHADOW["blur"] * X) * HULL_SHADOW["alpha"]
    out = np.zeros((rh * X, rw * X, 4), np.float32)
    out[..., :3] = np.float32(HULL_SHADOW["colour"]) / 255
    out[..., 3] = a
    write(PIECES / "ships_hulls.png", to_u8(out))


def ships_yard(frame1):
    """The yard list's sketch, top right: the card's yard frame 1, fitted into the box the original's
    sketch fills (SHIPS_YARD_BOX)."""
    rx, ry, rw, rh = SHIPS_YARD_RECT
    x0, y0, x1, y1 = [(v - o) * X for v, o in zip(SHIPS_YARD_BOX, (rx, ry, rx, ry))]
    pic = frame1.copy()
    ys, xs = np.nonzero(pic[..., 3] > 0.03)
    pic = pic[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = min((x1 - x0) / pic.shape[1], (y1 - y0) / pic.shape[0])
    pic = cv2.resize(pic, (int(pic.shape[1] * s), int(pic.shape[0] * s)), interpolation=cv2.INTER_AREA)
    out = np.zeros((rh * X, rw * X, 4), np.float32)
    D.over(out, pic, (x0 + x1 - pic.shape[1]) // 2, y1 - pic.shape[0])
    write(PIECES / "ships_yard.png", D.unpremul_u8(out))


# --- The washes ----------------------------------------------------------------------------------


def ink_lines(img, ink, low=70.0, high=260.0):
    """A faint ink line along the render's strong edges (a ship's outline against the sky, its masts
    and yards), as the original's painted ships carry their rigging and outlines: 1 less up to ink
    where the light's gradient (Sobel, of 0..255) runs from low to high; the facets' own steps are
    weaker and stay unlined."""
    lum = cv2.GaussianBlur(img[..., :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299]), (0, 0), 1.0)
    mag = np.hypot(cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3))
    edge = cv2.GaussianBlur(np.clip((mag - low) / (high - low), 0, 1), (0, 0), 0.8)
    return 1 - ink * edge


def toned(img, paper, depth, ink):
    """The picture's own light as shading: what its darkest hundredth, its bare paper (paper: that hundredth
    of its light) and its lightest make of the board's paper (depth: the darkest, the lightest; 1 leaves it),
    with ink lines. Large dark shapes, a hull, stay whole."""
    lum = img[..., :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299])
    dark, bare, light = np.percentile(lum, 1), np.percentile(lum, paper), np.percentile(lum, 99.5)
    shade = np.interp(lum, [dark, bare, max(light, bare + 1)], [depth[0], 1.0, depth[1]]).astype(np.float32)
    return cv2.GaussianBlur(shade, (0, 0), 1.5) * ink_lines(img, ink)


def out_of_paper(shade, fx, fy):
    """The shading coming up out of the bare paper over fx pixels from its sides and fy from its top and foot."""
    h, w = shade.shape
    across, down = np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)
    ramp = np.clip(np.minimum(across, across[::-1]) / fx, 0, 1)[None, :] * np.clip(np.minimum(down, down[::-1]) / fy, 0, 1)[:, None]
    return 1 + (shade - 1) * ramp * ramp * (3 - 2 * ramp)


def store(path, shade, size):
    """A shading of a whole board, its shadows warmed (SEPIA), at twice the board's size (units), in steps of 1/512
    of the paper, finer than the board's own 8 bits."""
    out = np.dstack([np.where(shade < 1, np.power(shade, k), shade) for k in SEPIA])
    out = cv2.resize(out, (size[0] * 2, size[1] * 2), interpolation=cv2.INTER_AREA)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), np.clip(np.round(out * 512) * 64, 0, 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 9])


def harbour():
    """The fleet board's harbour: the board's rect (12, 206, 200 x 156) of the render, the water its bare paper,
    its darks opened (the power 0.6) so the hulls keep their planes."""
    img = master("harbour")
    k = img.shape[1] // 234
    x, y, w, h = [v * k for v in (12, 206, 200, 156)]
    part = 255 * np.power(img[y:y + h, x:x + w, :3].astype(np.float32) / 255, 0.6)
    board = np.ones(img.shape[:2], np.float32)
    board[y:y + h, x:x + w] = out_of_paper(toned(part, 45, (0.72, 1.04), 0.0), 20 * k, 10 * k)
    store(PIECES / "harbour_wash.png", board, (234, 398))


def battle():
    """The battle paper's ships (papers_ny's painting of them, the whole board), its hazy sky the bare paper."""
    img = cv2.resize(cv2.imread(str(PAINTED / "battle.jpg")), (640 * 3, 480 * 3), interpolation=cv2.INTER_AREA)
    opened = 255 * np.power(img.astype(np.float32) / 255, 0.7)
    store(PIECES / "battle_wash.png", toned(opened, 70, (0.77, 1.03), 0.0), (640, 480))


def finance():
    """The statement's coins and chest: the table between them a shade darker than the bare paper, the coins
    lighter than it, and all of it coming up out of the paper towards the scroll's edges."""
    img = master("finance")
    k = img.shape[1] / 423
    lum = cv2.GaussianBlur(img[..., :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299]), (0, 0), 0.5 * k)
    table = np.median(lum[int(290 * k):int(330 * k), int(20 * k):int(60 * k)])
    dark, light = np.percentile(lum, 2), np.percentile(lum, 99)
    shade = np.interp(lum, [dark, table, light], [0.66, 0.88, 1.18]).astype(np.float32)
    store(PIECES / "finance_wash.png", out_of_paper(shade, 70 * k, 34 * k), (423, 383))


def washes():
    finance()
    battle()
    harbour()


# --- The boards and the comparisons --------------------------------------------------------------

DIALOG_BOARDS = ["fort_board", "arsenal", "factory", "ships", "chronicle", "finance_panel", "first_help", "fleet_panel"]
BATTLE_BOARDS = ["fort_hold", "intro", "results"]


def boards():
    py = sys.executable
    subprocess.run([py, "-I", str(ROOT / "tools/comfyui/ui/dialogs_ny.py")] + DIALOG_BOARDS, check=True, cwd=ROOT)
    subprocess.run([py, "-I", str(ROOT / "tools/comfyui/battle/boards/boards_ny.py")] + BATTLE_BOARDS, check=True, cwd=ROOT)


def flat(img, bg=(150, 190, 215)):
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if img.shape[2] == 3:
        return img
    a = img[..., 3:4].astype(np.float32) / 255
    return (img[..., :3] * a + np.float32(bg) * (1 - a)).astype(np.uint8)


def ny_file(orig_path):
    p = ROOT / orig_path
    ny = p.parent / "ny/x4" / p.name
    return ny if ny.exists() else ny.with_suffix(".jpg")


def pair(orig_path, label, width=None):
    """The original (nearest) beside the new picture, at the new one's scale (four times, or the
    JPEG's two), on the overhaul's paper colour."""
    o = cv2.imread(str(ROOT / orig_path), cv2.IMREAD_UNCHANGED)
    n = cv2.imread(str(ny_file(orig_path)), cv2.IMREAD_UNCHANGED)
    k = n.shape[1] // o.shape[1]
    o = cv2.resize(o, (n.shape[1], n.shape[0]), interpolation=cv2.INTER_NEAREST)
    img = np.hstack([flat(o), np.full((n.shape[0], 12, 3), 40, np.uint8), flat(n)])
    if width and img.shape[1] > width:
        s = width / img.shape[1]
        img = cv2.resize(img, (width, int(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
    bar = np.full((34, img.shape[1], 3), 40, np.uint8)
    cv2.putText(bar, "%s  (original | new, x%d)" % (label, k), (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (230, 230, 230), 1, cv2.LINE_AA)
    return np.vstack([bar, img])


def compare():
    SHOTS.mkdir(parents=True, exist_ok=True)
    items = [("assets/map/card_kontor.png", "card_kontor"), ("assets/map/card_yard.png", "card_yard"),
             ("assets/dialogs/fort_board.png", "fort_board"), ("assets/battle/fort_hold.png", "fort_hold"),
             ("assets/harbor/arsenal.png", "arsenal"), ("assets/dialogs/factory.png", "factory"),
             ("assets/dialogs/ships.png", "ships"), ("assets/chronicle/panel.png", "chronicle"),
             ("assets/map/finance_panel.png", "finance_panel"), ("assets/map/fleet_panel.png", "fleet_panel"), ("assets/ui/first_help.png", "first_help"), ("assets/battle/intro.png", "intro"),
             ("assets/battle/results.png", "results"), ("assets/battle/results_fort_left.png", "results_fort_left"),
             ("assets/battle/results_fort_right.png", "results_fort_right")]
    made = []
    for path, label in items:
        if not ny_file(path).exists():
            continue
        img = pair(path, label, 2400)
        cv2.imwrite(str(SHOTS / (label + ".png")), img)
        made.append(img)
    w = max(i.shape[1] for i in made)
    sheet = np.vstack([np.hstack([i, np.full((i.shape[0], w - i.shape[1], 3), 40, np.uint8)]) for i in made])
    s = min(1.0, 1600 / sheet.shape[1])
    sheet = cv2.resize(sheet, (int(sheet.shape[1] * s), int(sheet.shape[0] * s)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(SHOTS / "sheet.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("wrote", (SHOTS / "sheet.jpg").relative_to(ROOT))


ALL = [*OBJECTS, "yard_0", "yard_1", "globe", "harbour"]


def main():
    args = sys.argv[1:]
    build = "boards" in args
    if build:
        args.remove("boards")
    if args and args[0] == "render":
        render(args[1:] or ALL)
    card_kontor()
    frame1 = card_yard()[:, 54 * X:]
    objects()
    arsenal_kontor()
    chronicle_globe()
    parrot()
    write(ROOT / "assets/info/ny/x4/quill.png", D.unpremul_u8(built("quill")))
    ships_hulls()
    ships_yard(frame1)
    washes()
    if build:
        boards()
        compare()


if __name__ == "__main__":
    main()
