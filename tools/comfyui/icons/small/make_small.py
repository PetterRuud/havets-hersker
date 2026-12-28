"""The small icons and pointers made into sheets for Grafikk: ny, four times the original's pixels in
the same frames and order, beside each original in its folder's ny/x4/ (Style.art and
Style.cursor_image take them from there):

    assets/town/ny/x4/demolish.png, demolish_lit.png     the factory board's demolish button
    assets/treaty/ny/x4/icons.png, icons_lit.png         the treaty symbols (PICONS chunks 2 and 3)
    assets/ui/ny/x4/cursors.png                          the mouse pointers (GCURSORS chunk 0)
    assets/ui/ny/x4/cursor_lots.png                      the lot outlines (GCURSORS chunk 1)
    .shots/small_icons/*.png                             each original at 4x beside the new one

    PYTHON -I tools/comfyui/icons/small/make_small.py [render] [ID ...]

render first renders the masters (all, or the ids given) in one Blender run (render.py, through the
command icons' icon_render.py); the sheets are then made from whatever masters there are. The
lot outlines have no master: they are drawn from the corners in LOT_LINES.

Each frame is a list of layers (small.json, "sheets"), each a master fitted into a box of the
original frame (its pixels; "auto" the bounds of the original's picture), so the new one stands
where the original's stood and as large; align "tl", "top" or "bottom" pins a pointer's tip to the
box's corner or edge, where the original's hotspot is. Then the command icons' treatment
(icons/commands/make_sheets.py, whose helpers this uses): a 2.5 px dark line round the frame's
picture and the outlined shape again in brown three pixels down and right; the lit frames lighter,
the browns towards gold, the overhaul's thin warm line inside the dark one.

The treaty frames are put together from parts, as the original's are: the card (a small scroll),
the symbol on it with its own dark line and a soft shadow on the paper, and, by the treaty's state,
the red X over it (none: the commands' cross, thinner), the card's lower right corner turned back
over the symbol (offered), or neither (in force).

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
COMMANDS = os.path.join(HERE, "..", "commands")
sys.path.insert(0, COMMANDS)
import make_sheets as cm  # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
X = 4
PAD = int(math.ceil(cm.LINE_W))
SPEC = json.load(open(os.path.join(HERE, "small.json")))
# Another folder's masters, by the word before the colon in a layer's id: the pointers show the battle's own symbols.
OTHERS = {"commands": COMMANDS, "battle": os.path.join(HERE, "..", "..", "battle", "boards")}
ICONS = {i["id"]: i for i in SPEC["icons"]}
for word, folder in OTHERS.items():
    ICONS.update({"%s:%s" % (word, i["id"]): i for i in json.load(open(os.path.join(folder, "icons.json")))["icons"]})
SHOTS = os.path.join(ROOT, ".shots", "small_icons")
# The symbols' own line on the card is a little finer than the frame's, and their shadow on the
# paper half as strong as the frame's on the board.
SYMBOL_LINE, SYMBOL_SHADOW = 2.0, 0.5


def render(ids):
    subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", os.path.join(HERE, "render.py"), "--", os.path.join(HERE, "small.json"),
                    os.path.join(HERE, "render")] + list(ids), check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def master(icon_id):
    """A master of render/, or of another folder's (OTHERS) for "battle:<id>"."""
    word, _, name = icon_id.rpartition(":")
    f = os.path.join(OTHERS.get(word, HERE), "render", name + ".png")
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def alpha_box(img, threshold=8):
    ys, xs = np.nonzero(img[:, :, 3] > threshold)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def place(img, box4, size, align="center", gain=1.0, step=cm.STEP, ref=None):
    """The master fitted into box4 (x0, y0, x1, y1 at 4x, less the line all round and the shadow's
    step right and below) on a frame of size (w, h): straight BGR and alpha, both frame-sized, and
    the fit (crop, scale, at) for ref, which fits another master of the same camera the same way."""
    w, h = size
    x0, y0, x1, y1 = box4
    iw, ih = x1 - x0 - 2 * PAD - step, y1 - y0 - 2 * PAD - step
    if ref is None:
        crop = alpha_box(img)
        mw, mh = crop[2] - crop[0], crop[3] - crop[1]
        s = min(iw / mw, ih / mh)
        nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
        ox = {"tl": 0, "top": (iw - nw) // 2, "bottom": (iw - nw) // 2}.get(align, (iw - nw) // 2)
        oy = {"tl": 0, "top": 0, "bottom": ih - nh}.get(align, (ih - nh) // 2)
        at = (x0 + PAD + ox, y0 + PAD + oy)
    else:
        crop, (nw, nh), at = ref
    m = img[crop[1]:crop[3], crop[0]:crop[2]].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3]
    rgb = np.clip(np.where(a[:, :, None] > 1e-4, m[:, :, :3] / np.maximum(a[:, :, None], 1e-4), 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = np.clip((grey[:, :, None] + (rgb - grey[:, :, None]) * cm.SATURATION) * gain, 0, 1)
    out_c = np.zeros((h, w, 3), np.float32)
    out_a = np.zeros((h, w), np.float32)
    ax, ay = at
    # Clip to the frame (a fit never leaves it, but a pinned corner may touch the edge).
    sx0, sy0 = max(0, -ax), max(0, -ay)
    ex, ey = min(w, ax + nw), min(h, ay + nh)
    out_c[ay + sy0:ey, ax + sx0:ex] = rgb[sy0:ey - ay, sx0:ex - ax]
    out_a[ay + sy0:ey, ax + sx0:ex] = a[sy0:ey - ay, sx0:ex - ax]
    return out_c, out_a, (crop, (nw, nh), at)


def lined(rgb, a, width=SYMBOL_LINE, shadow=SYMBOL_SHADOW):
    """A layer with its own dark line and a soft brown shadow three pixels down and right, to lie on
    the card as the original's outlined symbols do."""
    h, w = a.shape
    inside = (a >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(a, np.clip(width + 0.5 - d, 0, 1))
    m = np.float32([[1, 0, cm.STEP], [0, 1, cm.STEP]])
    sh = cv2.warpAffine(shape, m, (w, h)) * shadow
    c, al = cm.over(np.zeros((h, w, 3), np.float32) + cm.SHADOW / 255, sh,
                    np.zeros((h, w, 3), np.float32) + cm.LINE / 255, shape)
    return cm.over(c, al, rgb, a)


def finish(rgb, a, lit, parts=()):
    """The frame's treatment, as the command icons': the line, the shadow and, lit, the lighter
    picture with the warm line; parts, an icon's own layers, each with its line on those behind it."""
    h, w = a.shape
    out = cm.compose(rgb, a, (w, h), (0, 0), lit, parts=parts)
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def box4(box, orig_frame):
    if box == "auto":
        box = cm.picture_box(orig_frame)
    return tuple(v * X for v in box)


def layers_frame(layers, orig_frame, lit):
    fh, fw = orig_frame.shape[:2]
    size = (fw * X, fh * X)
    c = np.zeros((size[1], size[0], 3), np.float32)
    a = np.zeros((size[1], size[0]), np.float32)
    parts = []
    for layer in layers:
        img = master(layer["id"])
        if img is None:
            return None
        box, align, gain = box4(layer["box"], orig_frame), layer.get("align", "center"), ICONS[layer["id"]].get("gain", 1.0)
        lc, la, fit = place(img, box, size, align, gain)
        c, a = cm.over(c, a, lc, la)
        parts += [place(own, box, size, align, gain, ref=fit)[:2] for own in cm.layers(layer["id"], master)]
    return finish(c, a, lit, parts)


def treaty_frame(sheet, orig_frame, symbol, state, lit):
    """State 0 none (struck out), 1 offered (the corner turned), 2 in force."""
    fh, fw = orig_frame.shape[:2]
    size = (fw * X, fh * X)
    card_box = tuple(v * X for v in sheet["card"])
    card = master("card")
    sym = master(symbol["id"])
    if card is None or sym is None:
        return None
    cc, ca, fit = place(card, card_box, size)
    if state == 1:
        cc, ca, _ = place(master("card_curl"), card_box, size, ref=fit)
    sym_box = tuple(v * X for v in symbol["box"])
    sc, sa, sym_fit = place(sym, sym_box, size, step=0)
    # A symbol in layers has a line round each of them.
    pieces = [place(own, sym_box, size, step=0, ref=sym_fit)[:2] for own in cm.layers(symbol["id"], master)] or [(sc, sa)]
    sc, sa = lined(*pieces[0])
    for piece in pieces[1:]:
        sc, sa = cm.over(sc, sa, *lined(*piece))
    if state == 1:
        # The symbol stays on the paper; the cut corner takes its part off.
        sa = sa * np.clip(ca * 1.5, 0, 1)
    c, a = cm.over(cc, ca, sc, sa)
    if state == 1:
        fc, fa, _ = place(master("card_flap"), card_box, size, ref=fit)
        fc, fa = lined(fc, fa, width=1.5, shadow=0.45)
        c, a = cm.over(c, a, fc, fa)
    if state == 0:
        xc, xa, _ = place(master("treaty_x"), tuple(v * X for v in sheet["cross"]), size, step=0)
        xc, xa = lined(xc, xa, width=2.0, shadow=0.6)
        c, a = cm.over(c, a, xc, xa)
    return finish(c, a, lit)


def read(path):
    return cm.to_bgra(cv2.imread(os.path.join(ROOT, path), cv2.IMREAD_UNCHANGED))


def make_sheet(sheet):
    """The plain sheet and, with "lit", its lit twin: {path: (original, new)}."""
    fw, fh = sheet["frame"]
    made = {}
    files = [(sheet["file"], False)] + ([(sheet["lit"], True)] if "lit" in sheet else [])
    for path, lit in files:
        orig = read(path)
        cols = orig.shape[1] // fw
        new = np.zeros((orig.shape[0] * X, orig.shape[1] * X, 4), np.uint8)
        for i in range(cols):
            fr = orig[:, i * fw:(i + 1) * fw]
            if sheet.get("treaty"):
                f = treaty_frame(sheet, fr, sheet["symbols"][i // 3], i % 3, lit)
            else:
                f = layers_frame(sheet["frames"][i], fr, lit)
            if f is not None:
                new[:, i * fw * X:(i + 1) * fw * X] = f
        made[path] = (orig, new)
    return made


# --- The lot outlines ------------------------------------------------------------------------------

LOT_FRAME = (63, 54)
# The original's two outlines' boxes (GCURSORS chunk 1: a the hall, b the tower).
LOT_BOXES = [(0, 3, 63, 50), (6, 3, 55, 52)]
LOT_CORE = np.array([0xd4, 0xe2, 0xec], np.float32) / 255   # BGR of the outline's pale line, ece2d4
LOT_EDGE = np.array([0x22, 0x2a, 0x30], np.float32) / 255   # and its dark edge, 302a22
LOT_CORE_W, LOT_EDGE_W = 2.0, 1.6                            # at 4x: half the line's width, its edge
# The walls and roofs of the town's own two factories, their corners read off lots_render.py's drawings (1024 px): the
# drawings themselves have strokes left of windows, tiles and ledges.
LOT_LINES = [
    [[(288, 352), (383, 308), (704, 148), (796, 297), (799, 447), (565, 563), (684, 713), (916, 585), (799, 447)],
     [(383, 308), (476, 452), (796, 297)], [(476, 452), (472, 888)], [(288, 352), (290, 790)],
     [(565, 563), (560, 848)], [(684, 713), (680, 900)],
     [(290, 425), (214, 418), (123, 527), (290, 612)],
     [(123, 527), (121, 706), (472, 888), (560, 848), (680, 900), (915, 787), (916, 585)]],
    [[(429, 212), (538, 80), (738, 207), (637, 335), (429, 212)], [(538, 80), (645, 112), (839, 234), (738, 207)],
     [(444, 222), (443, 407)], [(646, 328), (650, 812), (832, 716), (828, 232)],
     [(177, 617), (319, 460), (512, 577), (367, 730), (177, 617)], [(368, 490), (443, 407), (628, 520), (488, 655), (490, 602)],
     [(619, 530), (609, 793)], [(367, 730), (358, 920)],
     [(191, 626), (192, 837), (358, 920), (609, 793), (650, 812)]],
]


def lot_frame(k):
    """One outline: the factory's lines (LOT_LINES) fitted into the original's box at 4x and drawn pale
    with a dark edge, as the original's 141 grey line between 68 grey."""
    w, h = LOT_FRAME[0] * X, LOT_FRAME[1] * X
    x0, y0, x1, y1 = (v * X for v in LOT_BOXES[k])
    pad = int(math.ceil(LOT_CORE_W + LOT_EDGE_W))
    pts = np.float32([p for line in LOT_LINES[k] for p in line])
    lo, hi = pts.min(0), pts.max(0)
    room = np.float32([x1 - x0 - 2 * pad, y1 - y0 - 2 * pad])
    s = (room / (hi - lo)).min()
    off = np.float32([x0 + pad, y0 + pad]) + (room - (hi - lo) * s) / 2

    fine = 8
    def strokes(half):
        big = np.zeros((h * fine, w * fine), np.uint8)
        for line in LOT_LINES[k]:
            q = np.int32(((np.float32(line) - lo) * s + off) * fine)
            cv2.polylines(big, [q], False, 255, int(round(2 * half * fine)), cv2.LINE_AA)
        return cv2.resize(big.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)

    stroke, edge = strokes(LOT_CORE_W), strokes(LOT_CORE_W + LOT_EDGE_W)
    c, a = cm.over(np.zeros((h, w, 3), np.float32) + LOT_EDGE, edge, np.zeros((h, w, 3), np.float32) + LOT_CORE, stroke)
    return np.clip(np.dstack([c, a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def make_lots():
    path = "assets/ui/cursor_lots.png"
    orig = read(path)
    new = np.zeros((orig.shape[0] * X, orig.shape[1] * X, 4), np.uint8)
    fw = LOT_FRAME[0] * X
    for k in range(2):
        new[:, k * fw:(k + 1) * fw] = lot_frame(k)
    return {path: (orig, new)}


# --- Output ----------------------------------------------------------------------------------------

def ny_path(path):
    return os.path.join(ROOT, os.path.dirname(path), "ny", "x4", os.path.basename(path))


def on(img, colour):
    a = img[:, :, 3:4].astype(np.float32) / 255
    return (img[:, :, :3] * a + np.float32(colour) * (1 - a)).astype(np.uint8)


def compare(made):
    """Per sheet, the original at 4x over the new one, on the overhaul's parchment and on a dark
    ground (a pointer is seen on both); plain and lit files side by side as their own blocks."""
    os.makedirs(SHOTS, exist_ok=True)
    groups = {}
    for path, pair in made.items():
        key = os.path.basename(path).replace("_lit", "")
        groups.setdefault((os.path.dirname(path), key), []).append((path, pair))
    for (folder, key), items in groups.items():
        blocks = []
        for path, (orig, new) in items:
            o4 = cv2.resize(orig, (new.shape[1], new.shape[0]), interpolation=cv2.INTER_NEAREST)
            gap = np.zeros((6, new.shape[1], 3), np.uint8) + 90
            rows = [on(o4, cm.PARCHMENT), gap, on(new, cm.PARCHMENT), gap, on(o4, (40, 46, 52)), gap,
                    on(new, (40, 46, 52))]
            pair = np.vstack(rows)
            head = np.zeros((26, pair.shape[1], 3), np.uint8) + np.uint8(cm.PARCHMENT)
            cv2.putText(head, os.path.basename(path) + "  (original 4x, new; on paper, then on dark)", (6, 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 40, 60), 1, cv2.LINE_AA)
            blocks.append(np.vstack([head, pair]))
        sheet = np.vstack([cv2.copyMakeBorder(b, 0, 12, 0, 0, cv2.BORDER_CONSTANT, value=cm.PARCHMENT) for b in blocks])
        # Wide sheets wrap so the picture stays readable.
        if sheet.shape[1] > 1800:
            n = math.ceil(sheet.shape[1] / 1800)
            step = math.ceil(sheet.shape[1] / n)
            parts = [sheet[:, i:i + step] for i in range(0, sheet.shape[1], step)]
            parts = [cv2.copyMakeBorder(p, 0, 16, 0, step - p.shape[1], cv2.BORDER_CONSTANT, value=cm.PARCHMENT)
                     for p in parts]
            sheet = np.vstack(parts)
        name = os.path.basename(folder) + "_" + key
        cv2.imwrite(os.path.join(SHOTS, name), sheet)


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    made = {}
    for sheet in SPEC["sheets"]:
        made.update(make_sheet(sheet))
    made.update(make_lots())
    for path, (orig, new) in made.items():
        out = ny_path(path)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        cv2.imwrite(out, new, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    compare(made)
    print("sheets written:", ", ".join(ny_path(p)[len(ROOT) + 1:] for p in made))


if __name__ == "__main__":
    main()
