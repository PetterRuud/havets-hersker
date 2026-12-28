"""The drawings the original paints into its boards and the port card, made for Grafikk: ny from the
masters art_render.py renders (render/<id>.png, git-ignored):

    PYTHON -I tools/comfyui/boards_art/make_art.py [render [ID ...]] [boards KIT_DIR]

render first renders the masters (all, or the ids given) in one Blender run; the pictures are then
made from the masters there are:

    assets/map/ny/x4/card_kontor.png   the port card's kontor button (57 x 54 at four times)
    assets/map/ny/x4/card_yard.png     the port card's yard, frame 0 the ribs, frame 1 the hull
    pieces/fort_castle.png             the fort board's castle (both fort boards), board 8..132 x 24..138
    pieces/factory.png                 the factory board's building, board 36..140 x 44..130
    pieces/arsenal_kontor.png          the arsenal's kontor, in the original's 148, 62, 64 x 52
    pieces/chronicle_globe.png         the Chronik's globe on black, its frame's 98 x 97: frame 0
                                       of the ny globe film (tools/comfyui/films_ny/globe.py), which
                                       turns over it on a clear background
    pieces/ships_hulls.png             the yard list's hull shadows, under the new GSHIPS pictures
    pieces/ships_yard.png              the yard list's sketch of the slip, top right
    pieces/finance_wash.png            the finance board's chest and coins, a shading of its paper
    pieces/battle_wash.png             the battle paper's ships, a shading of BINTRO's and the
                                       AUSWERTUNG's paper, from the painting in papers_ny
    pieces/harbour_wash.png            the fleet board's harbour, a shading of its paper

The pieces are what tools/comfyui/ui/dialogs_ny.json (fort_board, arsenal, factory, ships,
chronicle, finance_panel, fleet_panel) and tools/comfyui/battle/boards/boards_ny.json (fort_hold, intro,
results) lay on the boards in place of the original's drawing ("drawn", with their line and
shadow) or its faded picture ("washes"); boards KIT_DIR rebuilds those boards
(board_kit.py's KIT_DIR) and writes the comparisons into .shots/boards_art/.

The card's kontor, the arsenal's kontor, the castle and the factory take the overhaul's icon line
and shadow (tools/comfyui/icons/commands/make_sheets.py: a 2.5 px line of 0c0c0c round the outline
and the outlined shape again in 482410 three pixels down and right, at four times). The yard has no
line (round its ribs it read as a black cage at 54 x 38), its sand fading out at its edge. The kontor and
the yard are fitted into the box the original's picture fills, so they stand where it stood and as
large; the castle and the factory are rendered on the board's own pixels.

A wash is the render's light against its own blurred light (the picture without its large shapes),
matched quantile by quantile to the original's faded picture as dialogs_ny.faded() carried it (its
light against its paper, at the board's strength) over the same rect, so the new picture is as faint
as the old; the shadows are warmed (blue taken down more than red) as sepia. It is stored over the
whole board at twice its size as a 16-bit PNG (32768 leaves the paper as it is).

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import math
import os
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

PAD = int(math.ceil(MS.LINE_W))
STEP = MS.STEP
# The yard: how far its sand fades out at the edge (units), and the line round what stands off it
# (0: none; a line round the ribs reads as a black cage at 54 x 38).
SAND_FEATHER = 1.6
YARD_LINE = 0.0
# The hull shadows under the yard list's GSHIPS pictures: dark brown, offset down and right, soft.
HULL_SHADOW = dict(colour=(0x10, 0x14, 0x1c), alpha=0.5, offset=1.5, grow=0.75, blur=1.1)
# The washes: the sepia warmth (each channel's power on a shade under the paper's, B, G, R).
SEPIA = (1.3, 1.08, 0.9)


GLOBE_FILM = ROOT / "tools/comfyui/films_ny/globe.py"


# The first help's parrot (tools/blender/goods_icon.py's options): from its left side, leaning forward,
# lit from the front; and the original's place of it with its perch on the board (units).
PARROT_VIEW = ["yaw=-90", "elev=4", "ry=-11", "sun=-25", "sunel=35", "energy=4.6", "sky=0.9", "size=640"]
PARROT_RECT = (315, 0, 104, 98)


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
    if "parrot" in ids:
        ids.remove("parrot")
        cmd = [BLENDER, "-b", "-P", str(ROOT / "tools/blender/goods_icon.py"), "--", str(ROOT / "tools/comfyui/first_help/models/parrot.glb"),
               str(RENDER / "parrot.png")] + PARROT_VIEW
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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


def lined(img, box, size, align="bottom"):
    """A master fitted into box (x0, y0, x1, y1, pixels of a picture size w, h) less the line and
    shadow, centred across and standing on the box's foot (or centred), with the icons' line and
    shadow; straight BGRA floats."""
    x0, y0, x1, y1 = box
    iw, ih = x1 - x0 - 2 * PAD - STEP, y1 - y0 - 2 * PAD - STEP
    rgb, a = MS.fit(img, iw, ih)
    oh, ow = a.shape
    at = (x0 + PAD + (iw - ow) // 2, y0 + PAD + (ih - oh) if align == "bottom" else y0 + PAD + (ih - oh) // 2)
    return MS.compose(rgb, a, size, at, False)


def lined_in_place(img):
    """A master rendered on the board's own pixels, with the icons' line and shadow where it is."""
    f = img.astype(np.float32) / 255
    a = f[..., 3]
    rgb = np.clip(np.where(a[..., None] > 1e-4, f[..., :3], 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = grey[..., None] + (rgb - grey[..., None]) * MS.SATURATION
    return MS.compose(np.clip(rgb, 0, 1), a, (img.shape[1], img.shape[0]), (0, 0), False)


# --- The port card -------------------------------------------------------------------------------

def card_kontor():
    orig = cv2.imread(str(ROOT / "assets/map/card_kontor.png"), cv2.IMREAD_UNCHANGED)
    h, w = orig.shape[:2]
    box = [v * X for v in alpha_box(orig[..., 3].astype(np.float32) / 255)]
    out = lined(master("kontor_card"), box, (w * X, h * X))
    write(ROOT / "assets/map/ny/x4/card_kontor.png", to_u8(out))
    return out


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

def castle():
    out = lined_in_place(master("castle"))
    write(PIECES / "fort_castle.png", to_u8(out))


def factory():
    out = lined_in_place(master("factory"))
    write(PIECES / "factory.png", to_u8(out))


# The harbor's kontor as it was drawn for its model (refs/kontor.png): its outline, off its lawn, and the
# upper edges of the bands over and under its second storey from the ground, by x (y above, y below).
KONTOR_DRAWN = ROOT / "tools/comfyui/refs/kontor.png"
KONTOR_OUTLINE = [
    (287, 581), (584, 373), (923, 281), (923, 252), (940, 243), (1006, 236), (1060, 242), (1069, 252), (1069, 244), (1408, 143),
    (1743, 520), (1728, 555), (1677, 571), (1657, 1428), (1635, 1435), (1465, 1507), (1465, 1512), (1343, 1562), (1343, 1556),
    (964, 1728), (939, 1742), (913, 1729), (717, 1645), (717, 1651), (700, 1646), (591, 1604), (408, 1529), (377, 1519), (355, 605), (302, 622),
]
KONTOR_WALLS = (0.80, 0.80, 0.77)       # the pale walls made grey stone, as the original's (B, G, R)
KONTOR_BANDS = [(355, 957, 1222), (908, 1135, 1418), (962, 1130, 1412), (1648, 890, 1150)]


def kontor_drawn():
    """The harbor's kontor with a storey less, as the original's house has three and is wider than high."""
    img = cv2.imread(str(KONTOR_DRAWN))
    h, w = img.shape[:2]
    red = np.clip((img[..., 2].astype(np.float32) - img[..., 1] - 25) / 25, 0, 1)[..., None]     # the roof and the door
    img = np.uint8(img * (red + (1 - red) * np.float32(KONTOR_WALLS)))
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.int32(KONTOR_OUTLINE)], 255, cv2.LINE_AA)
    x = np.arange(w, dtype=np.float32)
    at, over, under = np.float32(KONTOR_BANDS).T
    over, under = np.interp(x, at, over), np.interp(x, at, under)
    y = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w))
    y = np.where(y < over, y, y + under - over).astype(np.float32)
    return cv2.remap(np.dstack([img, mask]), np.tile(x, (h, 1)), y, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def arsenal_kontor():
    """In the original's rect (148, 62, 64 x 52), fitted into the box its drawing fills."""
    orig = cv2.imread(str(ROOT / "assets/harbor/arsenal.png"), cv2.IMREAD_UNCHANGED)
    rx, ry, rw, rh = 148, 62, 64, 52
    m = D.keep_mask(orig, (rx, ry, rw, rh), [], loose=True)[ry:ry + rh, rx:rx + rw]
    box = [v * X for v in alpha_box(m.astype(np.float32))]
    out = lined(kontor_drawn(), box, (rw * X, rh * X))
    write(PIECES / "arsenal_kontor.png", to_u8(out))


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
    """The parrot on its perch over the first help's top right corner (GPANELFH), the icons' line and
    shadow round it."""
    _, _, w, h = PARROT_RECT
    write(PIECES / "parrot.png", to_u8(lined(master("parrot"), (0, 0, w * X, h * X), (w * X, h * X))))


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

def original_shading(orig, rect, strength):
    """dialogs_ny.faded()'s shading of the original's picture over rect, before its edge fade."""
    x, y, w, h = rect
    lum = orig[..., :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299])
    region = lum[y:y + h, x:x + w]
    base = cv2.GaussianBlur(cv2.medianBlur(region.astype(np.uint8), 31).astype(np.float32), (0, 0), 12)
    ratio = cv2.GaussianBlur(region / np.maximum(base, 1), (0, 0), 1.1)
    return 1 + (ratio - 1) * strength


def render_shading(img, scale, base_units):
    """The render's light against its own blurred light (a Gaussian of base_units): what of the
    picture is not its largest shapes, as faded() reads the original's; img is the board at scale
    times its units. The base is wider than faded()'s, so a ship or the chest keeps its shade and
    not only its edges: the renders' flat facets have less fine detail than the original's paint."""
    lum = img[..., :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299])
    base = cv2.GaussianBlur(lum, (0, 0), base_units * scale)
    return cv2.GaussianBlur(lum / np.maximum(base, 1), (0, 0), 0.8 * scale)


def ink_lines(img, ink, low=70.0, high=260.0):
    """A faint ink line along the render's strong edges (a ship's outline against the sky, its masts
    and yards), as the original's painted ships carry their rigging and outlines: 1 less up to ink
    where the light's gradient (Sobel, of 0..255) runs from low to high; the facets' own steps are
    weaker and stay unlined."""
    lum = cv2.GaussianBlur(img[..., :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299]), (0, 0), 1.0)
    mag = np.hypot(cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3))
    edge = cv2.GaussianBlur(np.clip((mag - low) / (high - low), 0, 1), (0, 0), 0.8)
    return 1 - ink * edge


def wash(name, orig_path, rect, strength, base_units, spread=1.0):
    """The render name washed for the board orig_path: its shading matched to the original's faded
    picture over rect (units), spread times, the shadows warmed; written over the whole board at twice its size."""
    orig = cv2.imread(str(ROOT / orig_path), cv2.IMREAD_UNCHANGED)
    H, W = orig.shape[:2]
    img = master(name)[..., :3]
    scale = img.shape[1] // W
    mine = render_shading(img, scale, base_units)
    theirs = original_shading(orig, rect, strength)
    x, y, w, h = rect
    inset = 12
    m_o = np.zeros((h, w), bool)
    m_o[inset:h - inset, inset:w - inset] = True
    m_r = cv2.resize(m_o.astype(np.uint8), (w * scale, h * scale), interpolation=cv2.INTER_NEAREST).astype(bool)
    region = mine[y * scale:(y + h) * scale, x * scale:(x + w) * scale]
    qs = np.linspace(0, 100, 201)
    q_r = np.percentile(region[m_r], qs)
    q_o = np.percentile(theirs[m_o], qs)
    q_r = np.maximum.accumulate(q_r + np.arange(len(q_r)) * 1e-7)
    matched = np.interp(mine, q_r, q_o)
    matched = 1 + (matched - 1) * spread
    out = np.dstack([np.where(matched < 1, np.power(np.maximum(matched, 1e-3), k), matched) for k in SEPIA])
    out = cv2.resize(out, (W * 2, H * 2), interpolation=cv2.INTER_AREA)
    path = PIECES / (name + "_wash.png")
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), np.clip(out * 32768 + 0.5, 0, 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("wrote", path.relative_to(ROOT), out.shape[1], "x", out.shape[0], "16-bit",
          "matched %.2f..%.2f" % (q_o[2], q_o[-3]))


def toned(img, paper, depth, ink):
    """The picture's own light as shading: what its darkest hundredth, its bare paper (paper: that hundredth
    of its light) and its lightest make of the board's paper (depth: the darkest, the lightest; 1 leaves it),
    with ink lines. Unlike render_shading() it keeps large dark shapes, a hull, whole."""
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
    """A shading of a whole board, warmed as wash() does, at twice the board's size (units), in steps of 1/512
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


def washes():
    wash("finance", "assets/map/finance_panel.png", (30, 6, 366, 370), 0.7, 40, spread=1.3)
    battle()
    harbour()


# --- The boards and the comparisons --------------------------------------------------------------

DIALOG_BOARDS = ["fort_board", "arsenal", "factory", "ships", "chronicle", "finance_panel", "first_help", "fleet_panel"]
BATTLE_BOARDS = ["fort_hold", "intro", "results"]


def boards(kit_dir):
    py = sys.executable
    subprocess.run([py, "-I", str(ROOT / "tools/comfyui/ui/dialogs_ny.py"), kit_dir] + DIALOG_BOARDS, check=True, cwd=ROOT)
    subprocess.run([py, "-I", str(ROOT / "tools/comfyui/battle/boards/boards_ny.py"), kit_dir] + BATTLE_BOARDS, check=True, cwd=ROOT)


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


ALL = ["kontor_card", "yard_0", "yard_1", "castle", "factory", "globe", "parrot", "finance", "harbour"]


def main():
    args = sys.argv[1:]
    kit_dir = None
    if "boards" in args:
        i = args.index("boards")
        kit_dir = args[i + 1]
        args = args[:i] + args[i + 2:]
    if args and args[0] == "render":
        render(args[1:] or ALL)
    card_kontor()
    frame1 = card_yard()[:, 54 * X:]
    castle()
    factory()
    arsenal_kontor()
    chronicle_globe()
    parrot()
    ships_hulls()
    ships_yard(frame1)
    washes()
    if kit_dir:
        boards(kit_dir)
        compare()


if __name__ == "__main__":
    main()
