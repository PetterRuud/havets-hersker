"""The book's sheets for Grafikk: ny, in the originals' layouts and frame orders, from the masters
book_render.py (the pieces) and book_pages.py (the pages) render (render/<id>.png), into assets/info/ny/x4/ (Style.art draws each in the
original's place at the original's size):

    quill.png        161 x 146 at 4x: the inkwell and quill, fitted into the box the original's fills
    rose.png         70 x 88 at 4x: the ship and the wind arrows (rendered in the frame's pixels)
    list_slider.png  96 x 24 at 4x: the slider plain, then lit (the amber gem, the lit treatment)
    scrollbar.png    8 x 204 at 4x: the rod
    slider.png       21 x 33 at 4x: the small scroll (not drawn by the game)
    marks.png        150 x 15 at 4x: the ten rings, radius 1, 2, 3, 4, 5, 6, 5, 4, 3, 2 as the
                     original's (not drawn by the game)
    topics.jpg       2800 x 370 at 2x, a JPEG as the book's own picture (ny/x4/infoview.jpg) is: the
                     seven page pictures washed onto the redrawn book's paper

    PYTHON -I tools/comfyui/book_ny/make_book.py [render [ID ...]]

render first renders the masters (all, or the ids given), the pieces in one Blender run and the pages in another after it. The pieces get the
overhaul's treatment as the command icons have it (tools/comfyui/icons/commands/make_sheets.py): a
2.5 px line in 0c0c0c round the outline and the outlined shape again in 482410 3 px down and right;
the lit slider its picture lighter, the shadow in 613c1c and the warm line (ffdc80, 1.5 px) inside
the dark one.

A page is the redrawn book's paper under the page (ny/x4/infoview.jpg at the page's place, 220, 86 on
the 640 x 480 picture, so the page meets the paper round it unbroken) with the render washed into it
as the original's pictures are: the paper multiplied by the render's light, matched quantile by
quantile to the original page's light against its paper over the page's middle (the originals keep
their pictures faint, the darkest about 0.8 of the paper and the middle the paper itself, so the
book's text stays legible), the match smoothed so that bare paper and open sky do not go to spots, its
spread widened (CONTRAST, or the page's own in PAGE_TONE), faded out towards the page's edges
through a soft, cloudy border, the shadows warmer (blue taken down more than red), as sepia. Where a picture lies
the paper has none of the book's facets, only its slow light and its grain (even()).

Four pages are not renders but paintings (the captain, the galleon, the fleet and the fort: papers_ny/paint/, made by
papers_ny/papers_paint.py), washed in the same way.

It also writes .shots/book_ny/sheets_compare.png (each piece sheet, the original at 4x over the new)
and .shots/book_ny/pages_compare.jpg (the seven pages, original over new).

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
RENDER = os.path.join(HERE, "render")
PAINT = os.path.join(HERE, "..", "papers_ny", "paint")
OUT = os.path.join(ROOT, "assets/info/ny/x4")
SHOTS = os.path.join(ROOT, ".shots/book_ny")
X = 4
LINE = np.array([0x0c, 0x0c, 0x0c], np.float32)    # BGR of the albums' 0c0c0c line
SHADOW = np.array([0x10, 0x24, 0x48], np.float32)  # BGR of 482410
SHADOW_LIT = np.array([0x1c, 0x3c, 0x61], np.float32)  # BGR of 613c1c
WARM = np.array([0x80, 0xdc, 0xff], np.float32)    # BGR of ffdc80
WARM_W = 1.5
LINE_W, STEP = 2.5, 3
GAIN_LIT = 1.35
SATURATION = 1.1
PARCHMENT = (132, 183, 215)

# The page picture: its place on the book, the book picture's scale, and the wash.
PAGE_AT = (220, 86)
PAGE = (400, 370)
PAGE_X = 2
CONTRAST = 1.45  # the originals' spread of light, widened (a page may say more)
WASH_DARK, WASH_LIGHT = 0.62, 1.06
SMOOTH = 0.05  # how wide the match is smoothed, of a picture's light
WARMTH = np.array([1.3, 1.0, 0.8], np.float32)  # BGR weights of the darkening: warmer, as sepia
INNER = (0.15, 0.85)  # the part of a page whose light is matched (its middle, inside the fade)
MARKS = [1, 2, 3, 4, 5, 6, 5, 4, 3, 2]
# Per page: how far in the fade reaches (original pixels), and for the painted ones (papers_ny) the painting and its
# box on the page.
PAGE_TONE = {
    0: dict(fade=26, paint="captain"),
    1: dict(fade=26, paint="galleon", box=(28, 24, 344, 344)),
    2: dict(fade=26, paint="fleet"),
    3: dict(fade=26, contrast=1.5),
    4: dict(fade=34, contrast=1.7),
    5: dict(fade=26, paint="fort"),
    6: dict(fade=26, contrast=3.0),
}


def render(ids):
    for script, mine in (("book_render.py", [i for i in ids if not i.startswith("page_")]), ("book_pages.py", [i for i in ids if i.startswith("page_")])):
        if mine or not ids:
            subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, script), "--", RENDER] + mine, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def master(name):
    f = os.path.join(RENDER, name + ".png")
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def painted(name, box=(0, -15, 400, 400)):
    """A painting of papers_ny in its box on the page, its outermost pixels carried on where it does not reach."""
    img = cv2.imread(os.path.join(PAINT, name + ".jpg"))
    x, y, w, h = [v * PAGE_X for v in box]
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    pw, ph = PAGE[0] * PAGE_X, PAGE[1] * PAGE_X
    img = cv2.copyMakeBorder(img, max(0, y), max(0, ph - y - h), max(0, x), max(0, pw - x - w), cv2.BORDER_REPLICATE)
    return img[max(0, -y):, max(0, -x):][:ph, :pw]


def original(name):
    img = cv2.imread(os.path.join(ROOT, "assets/info", name), cv2.IMREAD_UNCHANGED)
    return img if img.shape[2] == 4 else np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])


# --- The overhaul's treatment (as tools/comfyui/icons/commands/make_sheets.py) -------------------

def over(bc, ba, fc, fa):
    a = fa + ba * (1 - fa)
    c = (fc * fa[:, :, None] + bc * (ba * (1 - fa))[:, :, None]) / np.maximum(a, 1e-6)[:, :, None]
    return c, a


def brighten(rgb):
    knee = 0.6
    hsv = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_BGR2HSV)
    h, sat, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    v = np.where(v <= knee, v * GAIN_LIT, knee * GAIN_LIT + (v - knee) * (1 - knee * GAIN_LIT) / (1 - knee))
    sat = sat * 0.95
    w = np.clip((h - 5) / 15, 0, 1) * np.clip((75 - h) / 20, 0, 1)
    h = h + (48 - h) * 0.45 * w
    return np.clip(cv2.cvtColor(np.dstack([h, sat, v]).astype(np.float32), cv2.COLOR_HSV2BGR), 0, 1)


def straight(img):
    """A BGRA master as straight BGR and alpha, floats 0-1, its colours a little more saturated."""
    m = img.astype(np.float32) / 255
    rgb, a = m[:, :, :3], m[:, :, 3]
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = grey[:, :, None] + (rgb - grey[:, :, None]) * SATURATION
    return np.clip(rgb, 0, 1), a


def fit(img, w, h):
    """The master cropped to its alpha and scaled (premultiplied, by area) into w x h."""
    a = img[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    m = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    mh, mw = m.shape[:2]
    s = min(w / mw, h / mh)
    nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3:4]
    rgb = np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0)
    out = np.dstack([np.clip(rgb, 0, 1), a]) * 255
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def compose(img, size, at=(0, 0), lit=False, line_w=LINE_W, step=STEP):
    """One frame (size w, h) with the master img at `at`: the shadow, the dark line and the object,
    back to front; lit, the object lighter, the shadow lighter and the warm line inside the dark."""
    w, h = size
    rgb, a = straight(img)
    obj = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    x0, y0 = at
    oh, ow = a.shape
    obj[y0:y0 + oh, x0:x0 + ow] = a[:h - y0, :w - x0]
    col[y0:y0 + oh, x0:x0 + ow] = (brighten(rgb) if lit else rgb)[:h - y0, :w - x0]
    inside = (obj >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(obj, np.clip(line_w + 0.5 - d, 0, 1))
    shadow = cv2.warpAffine(shape, np.float32([[1, 0, step], [0, 1, step]]), (w, h)) if step else np.zeros_like(shape)
    out_c = np.zeros((h, w, 3), np.float32) + (SHADOW_LIT if lit else SHADOW) / 255
    out_c, out_a = over(out_c, shadow, np.zeros_like(col) + LINE / 255, shape)
    out_c, out_a = over(out_c, out_a, col, obj)
    if lit:
        d_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        warm = np.clip(WARM_W + 0.5 - d_in, 0, 1) * obj
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + WARM / 255, warm)
    return np.clip(np.dstack([out_c, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def shrink(img, k):
    """A frame-sized master scaled by k about its middle (room for the line and shadow at the
    frame's edges)."""
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), 0, k)
    f = img.astype(np.float32) / 255
    f[:, :, :3] *= f[:, :, 3:4]
    f = cv2.warpAffine(f, m, (w, h), flags=cv2.INTER_AREA)
    a = f[:, :, 3:4]
    f[:, :, :3] = np.where(a > 1e-4, f[:, :, :3] / np.maximum(a, 1e-4), 0)
    return np.clip(f * 255 + 0.5, 0, 255).astype(np.uint8)


# --- The sheets ----------------------------------------------------------------------------------

def make_quill():
    orig = original("quill.png")
    img = master("quill")
    fh, fw = orig.shape[:2]
    ys, xs = np.nonzero(orig[:, :, 3])
    x0, y0, x1, y1 = xs.min() * X, ys.min() * X, (xs.max() + 1) * X, (ys.max() + 1) * X
    pad = int(math.ceil(LINE_W))
    iw, ih = x1 - x0 - 2 * pad - STEP, y1 - y0 - 2 * pad - STEP
    f = fit(img, iw, ih)
    oh, ow = f.shape[:2]
    # The pot stands where the original's does, in the box's lower right.
    at = (x0 + pad + iw - ow, y0 + pad + ih - oh)
    return {"quill.png": (orig, compose(f, (fw * X, fh * X), at))}


def make_rose():
    orig = original("rose.png")
    fh, fw = orig.shape[:2]
    return {"rose.png": (orig, compose(shrink(master("rose"), 0.96), (fw * X, fh * X), line_w=1.4))}


def make_list_slider():
    orig = original("list_slider.png")
    fh, fw = orig.shape[:2]
    new = np.zeros((fh * X, fw * X, 4), np.uint8)
    half = fw * X // 2
    new[:, :half] = compose(shrink(master("gem"), 0.94), (half, fh * X))
    new[:, half:] = compose(shrink(master("gem_lit"), 0.94), (half, fh * X), lit=True)
    return {"list_slider.png": (orig, new)}


def make_scrollbar():
    orig = original("scrollbar.png")
    fh, fw = orig.shape[:2]
    img = master("rod")
    return {"scrollbar.png": (orig, compose(img, (fw * X, fh * X)))}


def make_slider():
    orig = original("slider.png")
    fh, fw = orig.shape[:2]
    return {"slider.png": (orig, compose(shrink(master("sheet"), 0.9), (fw * X, fh * X)))}


def make_marks():
    orig = original("marks.png")
    fh, fw = orig.shape[:2]
    n = len(MARKS)
    w = fw // n
    new = np.zeros((fh * X, fw * X, 4), np.uint8)
    for k, r in enumerate(MARKS):
        new[:, k * w * X:(k + 1) * w * X] = compose(master("ring_%d" % r), (w * X, fh * X), line_w=1.5, step=2)
    return {"marks.png": (orig, new)}


def cloudy_fade(w, h, inset, seed):
    """1 inside, 0 at the edges: a rectangle inset by inset px, its border blurred and broken by a
    low cloud noise so the fade is uneven, as the originals' pictures fade into their paper."""
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), np.float32)
    m[inset:h - inset, inset:w - inset] = 1
    m = cv2.GaussianBlur(m, (0, 0), inset * 0.55)
    noise = cv2.resize(rng.random((h // 40 + 2, w // 40 + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    noise = cv2.GaussianBlur(noise, (0, 0), 12)
    m = np.clip(m * (0.75 + 0.6 * noise) * 1.25 - 0.08, 0, 1)
    return m * m * (3 - 2 * m)


def even(paper):
    """The paper without the book's facets, their slow light and the fine grain kept."""
    f = paper.astype(np.float32)
    grain = np.clip(f - cv2.GaussianBlur(f, (0, 0), 2.0), -2.5, 2.5)
    return cv2.GaussianBlur(f, (0, 0), 45, borderType=cv2.BORDER_REPLICATE) + grain


def original_light(k):
    """The original page k's light against its paper (its luminance over the median of its top
    rows), over the page's middle."""
    orig = original("topics.png")[:, k * PAGE[0]:(k + 1) * PAGE[0], :3].astype(np.float32)
    lum = orig @ np.float32([0.114, 0.587, 0.299])
    paper = np.median(lum[:20, 40:PAGE[0] - 40])
    h, w = lum.shape
    y0, y1, x0, x1 = int(h * INNER[0]), int(h * INNER[1]), int(w * INNER[0]), int(w * INNER[1])
    return lum[y0:y1, x0:x1].ravel() / paper


def page(k, paper):
    """Page k at the book's 2x: the paper with the render washed in, its light matched to the
    original page's: the render's light, quantile by quantile over the page's middle, given the
    original's (its darkest about 0.8 of the paper, its middle the paper), then spread a little."""
    tone = PAGE_TONE[k]
    img = painted(tone["paint"], *([tone["box"]] if "box" in tone else [])) if "paint" in tone else master("page_%d" % k)
    h, w = paper.shape[:2]
    if img is None:
        return paper
    if img.shape[2] == 3:
        img = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    f = img.astype(np.float32) / 255
    f[:, :, :3] *= f[:, :, 3:4]
    f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    a = np.clip(f[:, :, 3], 0, 1)
    rgb = np.where(a[..., None] > 1e-4, f[:, :, :3] / np.maximum(a[..., None], 1e-4), 0)
    lum = rgb @ np.float32([0.114, 0.587, 0.299])
    y0, y1, x0, x1 = int(h * INNER[0]), int(h * INNER[1]), int(w * INNER[0]), int(w * INNER[1])
    middle = np.zeros_like(lum, bool)
    middle[y0:y1, x0:x1] = True
    q = np.linspace(0, 100, 201)
    have = np.percentile(lum[middle], q) + np.arange(len(q)) * 1e-6
    want = np.percentile(original_light(k), q)
    # Bare paper and open sky are nearly one light, and the match would make spots of their grain: the curve is smoothed.
    light = np.linspace(0, 1, 401, dtype=np.float32)
    curve = np.interp(light, have, want).astype(np.float32)
    have, want = light, cv2.GaussianBlur(curve[None], (0, 0), SMOOTH * 400, borderType=cv2.BORDER_REPLICATE)[0]
    factor = 1 + (np.interp(lum, have, want) - 1) * tone.get("contrast", CONTRAST)
    factor = np.clip(factor, WASH_DARK, WASH_LIGHT)
    mask = cloudy_fade(w, h, tone["fade"] * PAGE_X, 70 + k)
    dark = (1 - factor) * mask
    paper_f = paper.astype(np.float32)
    paper_f += (even(paper) - paper_f) * mask[..., None]
    weights = np.where(dark[..., None] > 0, WARMTH[None, None, :], 1.0)
    out = paper_f * (1 - dark[..., None] * weights)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def make_topics():
    orig = original("topics.png")
    book = cv2.imread(os.path.join(OUT, "infoview.jpg"))
    s = book.shape[1] / 640
    x0, y0 = int(round(PAGE_AT[0] * s)), int(round(PAGE_AT[1] * s))
    w, h = int(round(PAGE[0] * s)), int(round(PAGE[1] * s))
    paper = book[y0:y0 + h, x0:x0 + w]
    frames = [page(k, paper) for k in range(7)]
    return {"topics.jpg": (orig, np.hstack(frames))}


# --- The comparison ------------------------------------------------------------------------------

def on_paper(img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    bg = np.zeros(img.shape[:2] + (3,), np.float32) + PARCHMENT
    return (img[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)


def compare(made):
    os.makedirs(SHOTS, exist_ok=True)
    blocks = []
    for name, (orig, new) in made.items():
        if name == "topics.jpg":
            continue
        o4 = cv2.resize(orig, (new.shape[1], new.shape[0]), interpolation=cv2.INTER_NEAREST)
        if name == "scrollbar.png":
            o4, new = np.ascontiguousarray(np.rot90(o4)), np.ascontiguousarray(np.rot90(new))
        pair = np.hstack([on_paper(o4), np.zeros((new.shape[0], 8, 3), np.uint8) + 90, on_paper(new)])
        head = np.zeros((26, pair.shape[1], 3), np.uint8) + np.uint8(PARCHMENT)
        cv2.putText(head, name + "  (original 4x | new)", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 40, 60), 1, cv2.LINE_AA)
        blocks.append(np.vstack([head, pair]))
    W = max(b.shape[1] for b in blocks)
    rows = [cv2.copyMakeBorder(b, 0, 12, 0, W - b.shape[1], cv2.BORDER_CONSTANT, value=PARCHMENT) for b in blocks]
    cv2.imwrite(os.path.join(SHOTS, "sheets_compare.png"), np.vstack(rows))
    if "topics.jpg" in made:
        orig, new = made["topics.jpg"]
        o2 = cv2.resize(orig[:, :, :3], (new.shape[1], new.shape[0]), interpolation=cv2.INTER_CUBIC)
        w = new.shape[1] // 7
        rows = []
        for k in range(7):
            rows.append(np.hstack([o2[:, k * w:(k + 1) * w], np.zeros((new.shape[0], 8, 3), np.uint8) + 90, new[:, k * w:(k + 1) * w]]))
        grid = []
        for r in range(0, 7, 2):
            pair = rows[r:r + 2]
            if len(pair) == 1:
                pair.append(np.zeros_like(pair[0]) + np.uint8(PARCHMENT))
            grid.append(np.hstack([pair[0], np.zeros((pair[0].shape[0], 24, 3), np.uint8) + 60, pair[1]]))
            grid.append(np.zeros((16, grid[-1].shape[1], 3), np.uint8) + 60)
        sheet = np.vstack(grid)
        cv2.imwrite(os.path.join(SHOTS, "pages_compare.jpg"), cv2.resize(sheet, (sheet.shape[1] // 2, sheet.shape[0] // 2),
                                                                         interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    made = {}
    for make in (make_quill, make_rose, make_list_slider, make_scrollbar, make_slider, make_marks, make_topics):
        made.update(make())
    os.makedirs(OUT, exist_ok=True)
    for name, (orig, new) in made.items():
        if name.endswith(".jpg"):
            cv2.imwrite(os.path.join(OUT, name), new, [cv2.IMWRITE_JPEG_QUALITY, 92])
        else:
            cv2.imwrite(os.path.join(OUT, name), new, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    compare(made)
    print("sheets written:", ", ".join(made))


if __name__ == "__main__":
    main()
