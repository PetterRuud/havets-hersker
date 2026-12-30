"""The dialogs and boards of "Grafikk: ny": each original board picture drawn again in the overhaul's
look, in the same size and layout, at four times the pixels, so Style.art can draw it in the
original's place (assets/<folder>/ny/x4/<name>.png) and every text, button and click area stays where
the original has it.

A board is built from the overhaul's pieces, in this order:
- the parchment: tools/comfyui/ui/board_kit.py's faceted sheet, coloured to the banner's paper
  (assets/ui/ny/banner.png), cut with straight-sided torn edges like the banner's;
- the rolls: the banner's own two rolls (the user's art), at the banner's scale (Style.BANNER_SCALE),
  so the rolls are one size on every scroll; left and right, or turned for top and bottom;
- an original's faded picture carried over as shading on the new paper ("faded"; no board does since 2026-12-25);
- recessed frames where a picture or film goes;
- the planks: the overhaul's plank (assets/ui/ny/plank.png, made here from board_kit.py's three
  boards), as a nine-slice the size of each original plank, with a seam where the original's plank
  is split, the boards taken in turn;
- the overhaul's own renders of what the original paints into a board (tools/comfyui/boards_art/:
  the fort board's castle, the arsenal's kontor, the factory, the yard list's shadows and sketch, the
  Chronik's globe; "drawn") and of its faded pictures (the statement's chest, the battle paper's
  ships, the fleet board's harbour, the start menu's drawings from tools/comfyui/menu_ny/drawings.py; "washes"), in place of the original's;
- the green gauges ("gauges"), drawn here at the original's places in its four greens;
- the aged parchment (tools/comfyui/ui/aged.py): the paper and rolls textured, the paper browned
  towards its torn edges, each scroll laid with a thin dark outline and a soft drop shadow where the
  picture has room. A card lying on another board ("on") takes that board's edges and adds neither.

The places come from tools/comfyui/ui/dialogs_ny.json, measured on the original pictures.

    PYTHON -I tools/comfyui/ui/dialogs_ny.py KIT_DIR [name ...]

KIT_DIR holds board_kit.py's plank.png and parchment_shade.png. With names, only those boards (by
their key in the json; "plank" for the plank alone, "banner" for the aged banner and its shadow).

A board with the game's title is made once more for each other Nordic edition whose picture is here
(logo.PLACES; "menu_back_sv" and so on), into assets/<language>/<folder>/ny/x4/.
"""
import json
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aged  # noqa: E402
import logo  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
# Where the boards are written (their assets folders' ny/x4/); a preview points it elsewhere.
OUT = ROOT
SPEC = Path(__file__).with_name("dialogs_ny.json")
X = 4  # pixels per screen unit
BANNER = ROOT / "assets/ui/ny/banner.png"
BANNER_SCALE = 74.0 / 176.0  # Style.BANNER_SCALE
PLANK_OUT = ROOT / "assets/ui/ny/plank.png"
SEAM_OUT = ROOT / "assets/ui/ny/plank_seam.png"
# The plank picture: the board, PLANK_PAD units of room round it for the shadow. Style.PLANK_*.
PLANK_PAD = 6
PLANK_MARGINS = (48, 36, 48, 36)  # left, top, right, bottom, in its pixels
PLANK_VARIANTS = 3
# The rendered boards came out lighter than the original's planks (their mean 102 of 255 against 86 on its 29
# boards), and the words on them were harder to read. A shape of boards (wood) keeps the shade its spec gives.
PLANK_TONE = 0.84
SHADOW_OFFSET = 2.5  # units, down and to the right, as the original's planks cast
SHADOW_BLUR = 1.4
SHADOW_ALPHA = 0.5
# The banner's paper (its middle's mean; BGR, as OpenCV holds pictures) and the sheet's shading to it.
PAPER_BGR = np.array([132.8, 183.4, 214.5], np.float32)
PAPER_CONTRAST = 1.8
# The banner's rolls, cut in its pixels: the left roll with the shadow it casts on the paper, the
# right roll, and the rows of their knobs (kept) above and below the stretched middle.
ROLL_LEFT = (0, 74)
ROLL_RIGHT = (966, 1024)
ROLL_CAPS = (30, 30)
# The paper's edge stands this far in from a roll's knob end (the banner's 22 of 176 rows).
PAPER_INSET = 22 * BANNER_SCALE
# Where the rolls' texture is cut from the aged sheet's (any place; fixed, so a rebuild is the same).
ROLL_TEXTURE_AT = ((0, 0), (1800, 0))
# The room round a card's picture in which its board's edges are read (pixels).
UNDER_MARGIN = 12 * X


# --- Pieces -------------------------------------------------------------------------------------

def over(dst, src, x, y):
    """Lays premultiplied src (h, w, 4, float 0..1) over dst at pixel (x, y), clipped."""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    d[:] = s + d * (1 - s[..., 3:4])


def premul(img_u8):
    f = img_u8.astype(np.float32) / 255.0
    if f.shape[2] == 3:
        f = np.dstack([f, np.ones(f.shape[:2], np.float32)])
    return np.dstack([f[..., :3] * f[..., 3:4], f[..., 3:4]])


def unpremul_u8(f):
    a = f[..., 3:4]
    rgb = np.where(a > 1e-6, f[..., :3] / np.maximum(a, 1e-6), 0)
    return np.clip(np.dstack([rgb, a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def resize(img, w, h):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    if img.shape[1] == w and img.shape[0] == h:
        return img.copy()
    shrink = w < img.shape[1] or h < img.shape[0]
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if shrink else cv2.INTER_LINEAR)


def nine(img, margins, w, h):
    """A nine-slice of premultiplied img to w x h pixels, the corners kept, the rest stretched (as
    Godot's NinePatchRect in stretch mode)."""
    l, t, r, b = margins
    H, W = img.shape[:2]
    w, h = int(round(w)), int(round(h))
    # Room too small for the margins: shrink them evenly, as the NinePatchRect does.
    fx = min(1.0, w / float(l + r)) if l + r else 1.0
    fy = min(1.0, h / float(t + b)) if t + b else 1.0
    lo, ro, to, bo = int(l * fx), int(r * fx), int(t * fy), int(b * fy)
    out = np.zeros((h, w, 4), np.float32)
    xs_src = [0, l, W - r, W]
    ys_src = [0, t, H - b, H]
    xs_dst = [0, lo, w - ro, w]
    ys_dst = [0, to, h - bo, h]
    for i in range(3):
        for j in range(3):
            sx0, sx1, sy0, sy1 = xs_src[i], xs_src[i + 1], ys_src[j], ys_src[j + 1]
            dx0, dx1, dy0, dy1 = xs_dst[i], xs_dst[i + 1], ys_dst[j], ys_dst[j + 1]
            if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
                continue
            out[dy0:dy1, dx0:dx1] = resize(img[sy0:sy1, sx0:sx1], dx1 - dx0, dy1 - dy0)
    return out


def make_plank(kit):
    """board_kit.py's boards with their shadow cast, one above the other, as Style.plank's nine-slice
    (a variant is a band PLANK_ROW high)."""
    rows = []
    for variant in range(PLANK_VARIANTS):
        board = cv2.imread(str(Path(kit) / f"plank{variant}.png"), cv2.IMREAD_UNCHANGED)
        f = premul(board)
        f[..., :3] *= PLANK_TONE
        a = f[..., 3]
        shift = int(round(SHADOW_OFFSET * X))
        shadow = np.zeros_like(a)
        shadow[shift:, shift:] = a[:-shift, :-shift]
        shadow = cv2.GaussianBlur(shadow, (0, 0), SHADOW_BLUR * X) * SHADOW_ALPHA
        out = np.zeros_like(f)
        out[..., 3] = shadow
        rows.append(f + out * (1 - f[..., 3:4]))
    board = unpremul_u8(rows[0])
    cv2.imwrite(str(PLANK_OUT), unpremul_u8(np.vstack(rows)), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    # The seam: where two boards meet, the left one's end in shade, a dark gap, the right one's end
    # in the light (from the upper left), 3 units wide; laid over a plank, stretched to its height.
    seam = np.zeros((16, 3 * X, 4), np.float32)
    seam[:, 0:X] = [0, 0, 0, 0.28]
    seam[:, X:2 * X] = [0.13 * 0.85, 0.08 * 0.85, 0.04 * 0.85, 0.85]
    seam[:, 2 * X:3 * X] = [0.2, 0.2, 0.18, 0.2]
    cv2.imwrite(str(SEAM_OUT), unpremul_u8(seam), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("plank", PLANK_OUT.relative_to(ROOT), board.shape[1], "x", board.shape[0])


def plank_piece(w_units, h_units, seams, variant=0):
    """A plank covering w x h units, with its PLANK_PAD round it, premultiplied."""
    img = premul(cv2.imread(str(PLANK_OUT), cv2.IMREAD_UNCHANGED))
    band = img.shape[0] // PLANK_VARIANTS
    img = img[(variant % PLANK_VARIANTS) * band:(variant % PLANK_VARIANTS + 1) * band]
    pad = PLANK_PAD * X
    out = nine(img, PLANK_MARGINS, w_units * X + 2 * pad, h_units * X + 2 * pad)
    seam = premul(cv2.imread(str(SEAM_OUT), cv2.IMREAD_UNCHANGED))
    for sx in seams:
        piece = resize(seam, seam.shape[1], h_units * X)
        over(out, piece, int(round(pad + sx * X - seam.shape[1] / 2)), pad)
    return out


def torn_outline(x, y, w, h, sides, rng):
    """The paper's outline in pixels: straight runs of 4 to 12 units, each corner in by up to 1.4,
    and now and then a notch like the banner's, on the torn sides; straight elsewhere."""
    def side(p0, p1, inward, torn):
        length = math.dist(p0, p1)
        pts = [p0]
        if torn:
            t = 0.0
            next_notch = rng.uniform(60, 160)
            while True:
                t += rng.uniform(4, 12)
                if t >= length - 4:
                    break
                d = rng.uniform(0, 1.4)
                if t > next_notch and t < length - 20:
                    # A notch: in and back out over 6 to 9 units.
                    half = rng.uniform(3, 4.5)
                    depth = rng.uniform(3, 5)
                    for tt, dd in ((t - half, rng.uniform(0, 0.6)), (t, depth), (t + half, rng.uniform(0, 0.6))):
                        pts.append(lerp(p0, p1, tt / length, inward, dd))
                    t += half
                    next_notch = t + rng.uniform(90, 200)
                    continue
                pts.append(lerp(p0, p1, t / length, inward, d))
        return pts

    def lerp(p0, p1, s, inward, d):
        return (p0[0] + (p1[0] - p0[0]) * s + inward[0] * d, p0[1] + (p1[1] - p0[1]) * s + inward[1] * d)

    tl, tr, br, bl = (x, y), (x + w, y), (x + w, y + h), (x, y + h)
    pts = side(tl, tr, (0, 1), "t" in sides) + side(tr, br, (-1, 0), "r" in sides) + \
        side(br, bl, (0, -1), "b" in sides) + side(bl, tl, (1, 0), "l" in sides)
    return np.array([[px * X, py * X] for px, py in pts], np.float32)


def paper_place(size_px, sheet_shape, rng, sheet_at=None):
    """The paper's place on the sheet in pixels (ox, oy): a part of it, the same on every board for
    the same seed, or at sheet_at (units)."""
    H, W = size_px
    ox = rng.randint(0, max(0, sheet_shape[1] - W))
    oy = rng.randint(0, max(0, sheet_shape[0] - H))
    if sheet_at is not None:
        ox, oy = int(round(sheet_at[0] * X)) + 40 * X, int(round(sheet_at[1] * X)) + 20 * X
    return ox, oy


def paper_masks(size_px, rect, sides, outline):
    """The paper's alpha (0..1) and its far mask: the paper with its sides that are not torn (under a
    roll, at the border, a card's straight side) pushed out to the picture's border, so only the torn
    sides are edges for the wear."""
    H, W = size_px
    mask = np.zeros((H, W), np.uint8)
    cv2.fillPoly(mask, [np.round(outline * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    a = mask.astype(np.float32) / 255.0
    far = (a > 0.5).astype(np.float32)
    x, y, w, h = [v * X for v in rect]
    x0, y0 = max(0, int(math.floor(x))), max(0, int(math.floor(y)))
    x1, y1 = max(0, int(math.ceil(x + w))), max(0, int(math.ceil(y + h)))
    m = 2 * X
    if "l" not in sides:
        far[y0:y1, :max(0, x0 + m)] = 1
    if "r" not in sides:
        far[y0:y1, max(0, x1 - m):] = 1
    if "t" not in sides:
        far[:max(0, y0 + m), x0:x1] = 1
    if "b" not in sides:
        far[max(0, y1 - m):, x0:x1] = 1
    return a, far


def paper(size_px, rect, sides, shade, rng, sheet_at=None, under=None):
    """The faceted paper over rect (units), its torn sides cut, aged (aged.py: the sheet's texture,
    the torn edges' wear), premultiplied, size_px the board's. sheet_at (units) fixes the part of the
    sheet, so a card laid on a board (the port card's lower half on the fleet board) shows the paper
    beneath it unbroken. under (under_board) is the board beneath's paper and far mask over this
    picture and UNDER_MARGIN round it: the paper is cut to it and worn by its edges."""
    x, y, w, h = rect
    H, W = size_px
    sh = shade
    ox, oy = paper_place(size_px, sh.shape, rng, sheet_at)
    part = sh[oy:oy + H, ox:ox + W]
    if part.shape[0] < H or part.shape[1] < W:
        part = cv2.resize(sh, (W, H), interpolation=cv2.INTER_LINEAR)
    lum = part.astype(np.float32) / float(sh.mean())
    rgb = PAPER_BGR[None, None, :] / 255.0 * np.power(lum, PAPER_CONTRAST)[..., None]
    outline = torn_outline(x, y, w, h, sides, rng)
    a, far = paper_masks(size_px, rect, sides, outline)
    if under is not None:
        m = UNDER_MARGIN
        a = a * under[0][m:m + H, m:m + W]
        far = cv2.copyMakeBorder(far, m, m, m, m, cv2.BORDER_REPLICATE) * under[1]
        worn = aged.wear(far, X)[m:m + H, m:m + W]
    else:
        worn = aged.wear(far, X)
    rgb = rgb * aged.sheet_part(ox, oy, W, H) * worn
    return np.dstack([np.clip(rgb, 0, 1) * a[..., None], a])


def paper_rect_for(rect, roll_dir, paper_rect, across=1.0, insets=None):
    """The paper of a scroll over rect: paper_rect, or the room its rolls leave. insets: how far in from
    the rolls' left and right ends the paper of a tb scroll begins, for one other than the banner's."""
    if paper_rect is not None:
        return paper_rect
    x, y, w, h = rect
    roll_w = (ROLL_LEFT[1] - ROLL_LEFT[0]) * BANNER_SCALE * across
    if roll_dir == "lr":
        return [x + roll_w * 0.6, y + PAPER_INSET, w - roll_w * 1.2, h - 2 * PAPER_INSET]
    if roll_dir == "tb":
        left, right = insets or (PAPER_INSET, PAPER_INSET)
        return [x + left, y + roll_w * 0.6, w - left - right, h - roll_w * 1.2]
    return [x + 1, y + 1, w - 2, h - 2]


def torn_sides(spec, roll_dir):
    return spec.get("torn", {"lr": "tb", "tb": "lr"}.get(roll_dir, "tblr"))


_masks = {}


def board_masks(name):
    """A board's main paper as build() draws it, alpha and far mask in its pixels: replayed from its
    seed, so a card lying on it (spec "on") can take its edges."""
    if name not in _masks:
        spec = json.loads(SPEC.read_text())[name]
        orig = cv2.imread(str(ROOT / spec["src"]), cv2.IMREAD_UNCHANGED)
        H, W = orig.shape[:2]
        rng = random.Random(spec.get("seed", hash(name) & 0xffff))
        roll_dir = spec.get("rolls", "")
        sides = torn_sides(spec, roll_dir)
        rect = paper_rect_for(spec.get("scroll", [0, 0, W, H]), roll_dir, spec.get("paper"), spec.get("roll_across", 1.0), spec.get("insets"))
        paper_place((H * X, W * X), aged.SHEET, rng, spec.get("sheet_at"))
        a, far = paper_masks((H * X, W * X), rect, sides, torn_outline(*rect, sides, rng))
        link = spec.get("on") or spec.get("edges_of")
        if link:
            ua, uf = under_board(link, (H * X, W * X))
            m = UNDER_MARGIN
            a = a * ua[m:m + H * X, m:m + W * X]
            far = far * uf[m:m + H * X, m:m + W * X]
        _masks[name] = (a, far)
    return _masks[name]


def under_board(link, size_px):
    """The paper and far mask of the board link names ([name, x, y]: this picture's corner lies at
    (x, y) on it, in units) over this picture and UNDER_MARGIN round it; paper beyond that board's
    picture."""
    name, bx, by = link
    a, far = board_masks(name)
    H, W = size_px
    m = UNDER_MARGIN
    ua = np.ones((H + 2 * m, W + 2 * m), np.float32)
    uf = np.ones_like(ua)
    # Canvas pixel (cy, cx) is the board's (cy - m + by * X, cx - m + bx * X).
    sx, sy = int(round(bx * X)) - m, int(round(by * X)) - m
    x0, y0 = max(0, -sx), max(0, -sy)
    x1, y1 = min(ua.shape[1], a.shape[1] - sx), min(ua.shape[0], a.shape[0] - sy)
    if x1 > x0 and y1 > y0:
        ua[y0:y1, x0:x1] = a[y0 + sy:y1 + sy, x0 + sx:x1 + sx]
        uf[y0:y1, x0:x1] = far[y0 + sy:y1 + sy, x0 + sx:x1 + sx]
    return ua, uf


def banner_rolls():
    b = cv2.imread(str(BANNER), cv2.IMREAD_UNCHANGED)
    left = b[:, ROLL_LEFT[0]:ROLL_LEFT[1]].copy()
    right = b[:, ROLL_RIGHT[0]:ROLL_RIGHT[1]].copy()
    # The left roll's cut runs through its shadow on the paper: fade the last columns out, so the
    # board's own paper shows through there.
    fade = 6
    for i in range(fade):
        left[:, -fade + i, 3] = (left[:, -fade + i, 3].astype(np.float32) * (1 - (i + 1) / (fade + 1))).astype(np.uint8)
    return premul(left), premul(right)


def roll_piece(roll, length_px, across_scale, across=1.0):
    """A roll stretched to length_px along its axis (the knob ends kept), at the banner's scale; across
    narrows it (a board whose original rolls are thinner, roll_across)."""
    caps = ROLL_CAPS
    w = int(round(roll.shape[1] * across_scale * across))
    cap_t = int(round(caps[0] * across_scale))
    cap_b = int(round(caps[1] * across_scale))
    scaled = resize(roll, w, roll.shape[0] * across_scale)
    return nine(scaled, (0, cap_t, 0, cap_b), w, length_px)


def frame(dst, rect, paper_bgr):
    """A recessed place for a picture: a darker inset, shaded on its upper and left inner sides and lit
    on the others, as if cut into the paper."""
    x, y, w, h = [int(round(v * X)) for v in rect]
    e = int(round(1.5 * X))
    inset = paper_bgr * 0.52
    dark = paper_bgr * 0.36
    light = np.minimum(paper_bgr * 1.12, 1.0)
    region = np.zeros((h, w, 4), np.float32)
    region[..., :3] = inset
    region[:e, :, :3] = dark
    region[:, :e, :3] = dark
    region[h - e:, e:, :3] = light
    region[e:, w - e:, :3] = light
    region[..., 3] = 1
    over(dst, region, x, y)


def wood(dst, shape, seed):
    """A shape of boards (a hull, a cabinet's back): the polygon filled with planks laid one above the
    other, each board_h high (their shadows part them), darkened by shade, under a rim of rim units in
    the planks' light wood; raised shapes cast the planks' shadow, sunk ones take it inside their rim."""
    poly = np.array(shape["poly"], np.float32)
    shade_k = shape.get("shade", 0.6)
    rim = shape.get("rim", 1.5)
    board_h = shape.get("board", 8)
    x0, y0 = np.floor(poly.min(0)).astype(int)
    x1, y1 = np.ceil(poly.max(0)).astype(int)
    w, h = x1 - x0, y1 - y0
    fill = np.zeros((h * X, w * X, 4), np.float32)
    y, index = 0.0, seed
    while y < h:
        piece = plank_piece(w + 16, board_h, [], index)
        over(fill, piece, int(round((-8 - PLANK_PAD) * X)), int(round((y - PLANK_PAD) * X)))
        y += board_h
        index += 1
    fill[..., :3] *= shade_k / PLANK_TONE
    local = (poly - [x0, y0]) * X
    mask = np.zeros((h * X, w * X), np.uint8)
    cv2.fillPoly(mask, [np.round(local * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    a = mask.astype(np.float32) / 255.0
    fill = np.dstack([fill[..., :3] * a[..., None] / np.maximum(fill[..., 3:4], 1e-6) * np.minimum(fill[..., 3:4], 1), a])
    raised = shape.get("raised", True)
    pad = 8 * X
    layer = np.zeros(((h * X) + 2 * pad, (w * X) + 2 * pad, 4), np.float32)
    if raised:
        shift = int(round(SHADOW_OFFSET * X))
        sh = np.zeros(layer.shape[:2], np.float32)
        sh[pad + shift:pad + shift + h * X, pad + shift:pad + shift + w * X] = a
        sh = cv2.GaussianBlur(sh, (0, 0), SHADOW_BLUR * X) * SHADOW_ALPHA
        layer[..., 3] = sh
    over(layer, fill, pad, pad)
    if rim > 0:
        wood_bgr = np.array([0.2, 0.37, 0.55])  # the planks' light wood
        r = np.zeros(layer.shape[:2], np.uint8)
        cv2.polylines(r, [np.round((local + pad) * 16).astype(np.int32)], True, 255, max(1, int(round(rim * X))), cv2.LINE_AA, 4)
        ra = r.astype(np.float32) / 255.0
        rim_layer = np.dstack([np.broadcast_to(wood_bgr, ra.shape + (3,)) * ra[..., None], ra])
        over(layer, rim_layer.astype(np.float32), 0, 0)
        if not raised:
            # Sunk: the rim's shadow falls inside, on the upper and left sides.
            inner = np.zeros(layer.shape[:2], np.float32)
            inner[pad:pad + h * X, pad:pad + w * X] = a
            off = np.zeros_like(inner)
            k = int(round(2 * X))
            off[k:, k:] = inner[:-k, :-k]
            sh = np.clip(inner - off, 0, 1)
            sh = cv2.GaussianBlur(sh, (0, 0), 1.2 * X) * inner * 0.55
            layer[..., :3] *= (1 - sh)[..., None]
    over(dst, layer, x0 * X - pad, y0 * X - pad)


def keep_mask(orig, rect, planks, loose=False, fill=True):
    """The original's pixels in rect that are neither parchment nor rolls nor a plank. loose takes only
    the light paper for parchment (a drawing with warm, darker parts of its own, as the fort)."""
    bgr = orig[..., :3].astype(np.float32)
    alpha = orig[..., 3] if orig.shape[2] == 4 else np.full(orig.shape[:2], 255, np.uint8)
    lum = bgr @ np.array([0.114, 0.587, 0.299], np.float32)
    rb = bgr[..., 2] - bgr[..., 0]
    # The paper and its darker mottling (warm, not too dark); stone, green and black stay.
    parchment = (lum > 140) & (rb > 50) & (rb < 150) if loose else (lum > 90) & (rb > 30)
    m = np.zeros(orig.shape[:2], np.uint8)
    x, y, w, h = rect
    m[y:y + h, x:x + w] = 1
    m &= (~parchment).astype(np.uint8) & (alpha > 128).astype(np.uint8)
    for px, py, pw, ph in planks:
        m[py:py + ph, px:px + pw] = 0
    # The paper's darker specks round the drawing go.
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if loose and fill:
        # A drawing is kept whole: what its outline closes in (the fort's yards, the factory's
        # floor) is part of it.
        closed = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        flood = closed.copy() * 255
        edge = np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8)
        cv2.floodFill(flood, edge, (0, 0), 255)
        m = m | (cv2.bitwise_not(flood) > 0).astype(np.uint8)
    return m


# A gauge's rows from the top, as every board of the original has them, and its shadow.
GAUGE_ROWS = ("69fa5d", "3cd230", "3cd230", "0caa00")
GAUGE_SHADOW = "201c14"


def gauge(dst, x, y, w):
    """A full green gauge at x, y (units), w long; the code draws the rest of its scale over it."""
    high = len(GAUGE_ROWS)
    bar = np.zeros(((high + 3) * X, (w + 3) * X, 4), np.uint8)
    bar[..., :3] = [int(GAUGE_SHADOW[i:i + 2], 16) for i in (4, 2, 0)]
    bar[2 * X:round((high + 1.5) * X), round(1.5 * X):round((w + 1.5) * X), 3] = 255
    bar[..., 3] = cv2.GaussianBlur(bar[..., 3], (0, 0), 0.5 * X)
    for row, colour in enumerate(GAUGE_ROWS):
        bar[row * X:(row + 1) * X, :w * X] = [int(colour[i:i + 2], 16) for i in (4, 2, 0)] + [255]
    over(dst, premul(bar), x * X, y * X)


def faded(dst, orig, rect, strength, leave=()):
    """The original's faded picture in rect as shading on the new paper: its brightness against the
    original paper's (the picture blurred away), multiplied in. leave: rects (screen units) of the
    original's own pieces (planks, flags, the title, a scroll) painted out of it first, so they leave
    no ghost on the new paper."""
    x, y, w, h = rect
    lum = orig[..., :3].astype(np.float32) @ np.array([0.114, 0.587, 0.299], np.float32)
    region = lum[y:y + h, x:x + w]
    if leave:
        hole = np.zeros(region.shape, np.uint8)
        for lx, ly, lw, lh in leave:
            hole[max(0, ly - y):max(0, ly - y + lh), max(0, lx - x):max(0, lx - x + lw)] = 255
        region = cv2.inpaint(np.clip(region, 0, 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
    base = cv2.GaussianBlur(cv2.medianBlur(region.astype(np.uint8), 31).astype(np.float32), (0, 0), 12)
    ratio = region / np.maximum(base, 1)
    # The paper's own grain is finer than the picture's strokes: smooth it away.
    ratio = cv2.GaussianBlur(ratio, (0, 0), 1.1)
    ratio = 1 + (ratio - 1) * strength
    big = cv2.resize(ratio, (w * X, h * X), interpolation=cv2.INTER_CUBIC)
    # Fade it out at the rect's edges.
    edge = np.ones((h * X, w * X), np.float32)
    f = 8 * X
    ramp = np.clip(np.minimum.reduce([np.arange(w * X)[None, :], np.arange(w * X)[::-1][None, :]]) / f, 0, 1)
    ramp_y = np.clip(np.minimum(np.arange(h * X), np.arange(h * X)[::-1])[:, None] / f, 0, 1)
    edge = ramp * ramp_y
    big = 1 + (big - 1) * edge
    d = dst[y * X:(y + h) * X, x * X:(x + w) * X]
    d[..., :3] *= np.clip(big, 0.3, 1.4)[..., None]


def wash(dst, path, x, y, w, h):
    """A shading picture made for the board (tools/comfyui/boards_art/make_art.py: a 16-bit BGR PNG
    over the whole board at any scale, 32768 leaving the paper as it is) multiplied into the rect
    (units), faded out at the rect's edges as faded() fades the original's picture."""
    img = cv2.imread(str(ROOT / path), cv2.IMREAD_UNCHANGED).astype(np.float32) / 32768.0
    H, W = dst.shape[:2]
    big = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)[y * X:(y + h) * X, x * X:(x + w) * X]
    f = 8 * X
    ramp = np.clip(np.minimum(np.arange(w * X), np.arange(w * X)[::-1])[None, :] / f, 0, 1)
    ramp_y = np.clip(np.minimum(np.arange(h * X), np.arange(h * X)[::-1])[:, None] / f, 0, 1)
    big = 1 + (big - 1) * (ramp * ramp_y)[..., None]
    d = dst[y * X:(y + h) * X, x * X:(x + w) * X]
    d[..., :3] *= np.clip(big, 0.3, 1.4)


def drawn(dst, path, x, y, w, h):
    """A drawing made for the board (tools/comfyui/boards_art/: the overhaul's render of what the
    original paints there, with its line and shadow), its picture (any scale) laid over the rect
    (units): under the board's frames, wood and planks, or with a sixth field "over", over the frames
    and wood."""
    img = premul(cv2.imread(str(ROOT / path), cv2.IMREAD_UNCHANGED))
    over(dst, resize(img, w * X, h * X), int(round(x * X)), int(round(y * X)))


def aged_roll(piece, which):
    """A roll piece with the aged sheet's texture multiplied in."""
    ox, oy = ROLL_TEXTURE_AT[which]
    piece[..., :3] *= aged.sheet_part(ox, oy, piece.shape[1], piece.shape[0])
    return piece


def scroll(size_units, rect, roll_dir, sides, paper_rect, shade, rng, rolls, sheet_at=None, under=None, across=1.0, insets=None):
    """A scroll over rect (units) on a layer of its own (the board's size, premultiplied): its paper
    (paper_rect, or the room the rolls leave), torn on sides, and the banner's rolls at its left and
    right (lr) or top and bottom (tb) ends, across times their width. aged.lay puts it on the board
    with its line and shadow."""
    W, H = size_units
    x, y, w, h = rect
    layer = np.zeros((H * X, W * X, 4), np.float32)
    paper_rect = paper_rect_for(rect, roll_dir, paper_rect, across, insets)
    if paper_rect:
        over(layer, paper((H * X, W * X), paper_rect, sides, shade, rng, sheet_at, under), 0, 0)
    left, right = rolls
    s = BANNER_SCALE * X
    if roll_dir == "lr":
        lp = aged_roll(roll_piece(left, h * X, s, across), 0)
        rp = aged_roll(roll_piece(right, h * X, s, across), 1)
        over(layer, lp, int(round(x * X)), int(round(y * X)))
        over(layer, rp, int(round((x + w) * X)) - rp.shape[1], int(round(y * X)))
    elif roll_dir in ("tb", "t"):
        # Turned a quarter clockwise: the left roll's lit side up, the right roll at the bottom.
        lp = roll_piece(left, w * X, s, across)
        top = aged_roll(np.ascontiguousarray(np.rot90(lp, -1)), 0)
        over(layer, top, int(round(x * X)), int(round(y * X)))
        if roll_dir == "tb":
            rp = roll_piece(right, w * X, s, across)
            bottom = aged_roll(np.ascontiguousarray(np.rot90(rp, -1)), 1)
            over(layer, bottom, int(round(x * X)), int(round((y + h) * X)) - bottom.shape[0])
    return layer


def icon(out, sheet, frame, columns, size, at, scale_to=1.0, dim=1.0):
    """A frame of an icon sheet laid on the board: the overhaul's redrawn sheet (assets/ui/ny/x4/, read
    only) where there is one, else the original's. scale_to draws it smaller, dim darker (a symbol that
    is not to be used, on the help's plank)."""
    path = ROOT / sheet
    redrawn = path.parent / "ny" / "x4" / path.name
    scale = X if redrawn.exists() else 1
    img = cv2.imread(str(redrawn if redrawn.exists() else path), cv2.IMREAD_UNCHANGED)
    w, h = size
    cx, cy = (frame % columns) * w * scale, (frame // columns) * h * scale
    cell = premul(img[cy:cy + h * scale, cx:cx + w * scale])
    if scale != X or scale_to != 1.0:
        cell = resize(cell, round(w * X * scale_to), round(h * X * scale_to))
    if dim != 1.0:
        cell[..., :3] = cell[..., :3] * dim * 0.6 + cell[..., :3].mean(axis=2, keepdims=True) * dim * 0.4
    over(out, cell, int(round(at[0] * X)), int(round(at[1] * X)))


def banner_piece(w_units, h_units):
    """The overhaul's banner as Style.banner draws it covering w x h units: the aged banner over its
    shadow (aged.banner()), premultiplied, and how far (pixels) the shadow reaches out round it; the
    piece's corner goes that far up and left of the banner's."""
    b, shadow = aged.banner()
    s = BANNER_SCALE * X
    pad = aged.BANNER_SHADOW_PAD
    margins = (80, 48, 64, 48)  # Style.BANNER_MARGINS
    scaled = resize(b, b.shape[1] * s, b.shape[0] * s)
    piece = nine(scaled, [int(round(m * s)) for m in margins], w_units * X, h_units * X)
    reach = int(round(pad * s))
    under = resize(shadow, shadow.shape[1] * s, shadow.shape[0] * s)
    out = nine(under, [int(round((m + pad) * s)) for m in margins], w_units * X + 2 * reach, h_units * X + 2 * reach)
    over(out, piece, reach, reach)
    return out, reach


def build(name, spec, shade, rolls):
    src = ROOT / spec["src"]
    orig = cv2.imread(str(src), cv2.IMREAD_UNCHANGED)
    if orig.shape[2] == 3:
        orig = np.dstack([orig, np.full(orig.shape[:2], 255, np.uint8)])
    H, W = orig.shape[:2]
    rng = random.Random(spec.get("seed", hash(name) & 0xffff))
    out = np.zeros((H * X, W * X, 4), np.float32)
    # A board drawn on a picture (the kontor's and the transfer's coast): the picture, with what the
    # new pieces replace (the old scroll, planks, paper edges) painted out of it first; or, with a
    # backdrop, that picture instead (any scale; tools/comfyui/kontor_ny/top_render.py's renders of the
    # coast and the sea), which has nothing to paint out.
    if spec.get("base"):
        if spec.get("backdrop"):
            path = ROOT / spec["backdrop"]
            if not path.exists():
                raise SystemExit(f"{name}: no backdrop {spec['backdrop']} (tools/comfyui/kontor_ny/top_render.py)")
            picture = cv2.imread(str(path), cv2.IMREAD_COLOR)
            # One carried on to both sides for a wide window (kontor_ny/wings.py cuts those): its middle.
            beside = (picture.shape[1] - picture.shape[0] * W // H) // 2
            picture = picture[:, beside:picture.shape[1] - beside]
            big = cv2.resize(picture, (W * X, H * X), interpolation=cv2.INTER_CUBIC)
        else:
            base = orig[..., :3].copy()
            erase = np.zeros((H, W), np.uint8)
            for x, y, w, h in spec.get("erase", []):
                erase[y:y + h, x:x + w] = 255
            if erase.any():
                base = cv2.inpaint(base, erase, 7, cv2.INPAINT_TELEA)
            big = cv2.resize(base, (W * X, H * X), interpolation=cv2.INTER_CUBIC)
        out = premul(np.dstack([np.clip(big, 0, 255).astype(np.uint8), np.full((H * X, W * X), 255, np.uint8)]))
    for shape in spec.get("under", []):
        wood(out, shape, spec.get("seed", 0))
    roll_dir = spec.get("rolls", "")
    sides = torn_sides(spec, roll_dir)
    if not spec.get("no_paper"):
        # A card lying on a board ("on") or a board cut from another's scroll ("edges_of") takes that
        # board's torn sides; a card shows its board's line and shadow, not its own.
        link = spec.get("on") or spec.get("edges_of")
        under = under_board(link, (H * X, W * X)) if link else None
        layer = scroll((W, H), spec.get("scroll", [0, 0, W, H]), roll_dir, sides, spec.get("paper"), shade, rng, rolls, spec.get("sheet_at"), under,
                       spec.get("roll_across", 1.0), spec.get("insets"))
        aged.lay(out, layer, X, card=bool(spec.get("on")))
    for part in spec.get("scrolls", []):
        r = part.get("rolls", "")
        layer = scroll((W, H), part["rect"], r, torn_sides(part, r), part.get("paper"), shade, rng, rolls)
        aged.lay(out, layer, X)
        # A wash with a sixth field "sheet" (the start menu's drawings) is on the first sheet alone:
        # under the scrolls laid on it and the title.
        for w in spec.get("washes", []) if part is spec["scrolls"][0] else []:
            if w[5:] == ["sheet"]:
                wash(out, *w[:5])
    for f in spec.get("faded", []):
        faded(out, orig, f[:4], f[4] if len(f) > 4 else 1.0, f[5] if len(f) > 5 else ())
    if spec.get("logo"):
        # The game's title (logo.py), its box's corner at the spec's place.
        lx, ly = spec["logo"]
        over(out, logo.layer(spec.get("language", "")), int(round(lx * X)), int(round(ly * X)))
    # The overhaul's own renders in place of the original's faded pictures and drawings
    # (tools/comfyui/boards_art/): washed into the paper, or laid on it under the frames and wood.
    for w in spec.get("washes", []):
        if w[5:] != ["sheet"]:
            wash(out, *w)
    for d in spec.get("drawn", []):
        if d[5:] != ["over"]:
            drawn(out, *d[:5])
    for f in spec.get("frames", []):
        frame(out, f, PAPER_BGR / 255.0)
    for shape in spec.get("wood", []):
        wood(out, shape, spec.get("seed", 0))
    for d in spec.get("drawn", []):
        if d[5:] == ["over"]:
            # A picture in a recessed frame (the Chronik's globe) goes over the frame.
            drawn(out, *d[:5])
    for x, y, w, h in spec.get("banners", []):
        piece, reach = banner_piece(w, h)
        over(out, piece, int(round(x * X)) - reach, int(round(y * X)) - reach)
    planks = [p[:4] for p in spec.get("planks", []) + spec.get("posts", [])]
    for index, p in enumerate(spec.get("planks", [])):
        x, y, w, h = p[:4]
        piece = plank_piece(w, h, p[4] if len(p) > 4 else [], p[5] if len(p) > 5 else index + spec.get("seed", 0))
        if spec.get("plank_shade"):
            # The help's plank is dark, as the original's: wooden symbols lie on it.
            piece[..., :3] *= spec["plank_shade"]
        if len(p) > 6:
            # Of its own shade: the settings board's shut tabs.
            piece[..., :3] *= p[6]
        over(out, piece, int(round((x - PLANK_PAD) * X)), int(round((y - PLANK_PAD) * X)))
    # Upright planks (a cabinet's posts): a plank as long as the post is tall, turned a quarter.
    for index, p in enumerate(spec.get("posts", [])):
        x, y, w, h = p[:4]
        piece = plank_piece(h, w, [], index + 1 + spec.get("seed", 0))
        piece = np.ascontiguousarray(np.rot90(piece, 1))
        over(out, piece, int(round((x - PLANK_PAD) * X)), int(round((y - PLANK_PAD) * X)))
    for sheet, frame_index, columns, w, h, x, y, *how in spec.get("icons", []):
        icon(out, sheet, frame_index, columns, (w, h), (x, y), *how)
    for x, y, w in spec.get("gauges", []):
        gauge(out, x, y, w)
    dest = OUT / spec["src"]
    dest = dest.parent / "ny" / "x4" / dest.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    final = unpremul_u8(out)
    if (spec.get("base") or orig[..., 3].min() == 255) and not spec.get("transparent"):
        # An opaque picture stays opaque (and smaller as three channels); "transparent" keeps the room
        # round a board whose original had the background painted into its corners.
        final = final[..., :3]
    if spec.get("photo"):
        # A full-screen board that is a picture throughout: a JPEG at half the scale (Style._ny_sheet
        # draws it at the original's size); the 640 x 480 photo in it has no more to give at four.
        final = cv2.resize(final, (W * X // 2, H * X // 2), interpolation=cv2.INTER_AREA)
        dest = dest.with_suffix(".jpg")
        cv2.imwrite(str(dest), final, [cv2.IMWRITE_JPEG_QUALITY, 92])
        stale = dest.with_suffix(".png")
        if stale.exists():
            stale.unlink()
            Path(str(stale) + ".import").unlink(missing_ok=True)
    else:
        cv2.imwrite(str(dest), final, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(name, dest.relative_to(OUT), final.shape[1], "x", final.shape[0])


def in_languages(specs):
    """The boards that carry the title, once more with each other edition's."""
    out = {}
    for name, spec in specs.items():
        out[name] = spec
        if name.startswith("_") or not spec.get("logo"):
            continue
        for language, places in logo.PLACES.items():
            src = spec["src"].replace("assets/", "assets/%s/" % language, 1)
            if (ROOT / src).exists():
                at = places.get(Path(src).stem, spec["logo"])
                out["%s_%s" % (name, language)] = {**spec, "src": src, "logo": list(at), "language": language}
    return out


def main():
    kit = sys.argv[1]
    only = set(sys.argv[2:])
    if not only or "plank" in only:
        make_plank(kit)
    if not only or "banner" in only:
        aged.write_banner()
    specs = in_languages(json.loads(SPEC.read_text()))
    shade = cv2.imread(str(Path(kit) / "parchment_shade.png"), cv2.IMREAD_GRAYSCALE)
    rolls = banner_rolls()
    for name, spec in specs.items():
        if name.startswith("_") or (only and name not in only):
            continue
        build(name, spec, shade, rolls)


if __name__ == "__main__":
    main()
