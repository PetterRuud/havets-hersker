"""The chart's markers for Grafikk: ny, laid into the originals' frames at four times their pixels in
assets/map/ny/x4/ (Style.art draws them in the originals' place):

    picons.png           PICONS chunk 0: the six fleets (0..5), the six harbors (6..11), the red X (12)
    picons_selected.png  the same lit (the chosen fleet, the blinking harbor); frame 12 empty, as the
                         original's
    route_dots.png       the route's bead, eight frames by heading, displaced as the original's dot
    route_ring.png       the ring at the route's end, three frames growing

Each master (render_markers.py; the red X is the command icons' tools/comfyui/icons/commands/render/
red_x.png) is fitted into the box its original frame's picture fills, so it stands where the original
stood and as large, with a see-through shadow a step down and right, so it reads over the low-poly
sea, the land and the ice alike. The harbors and the red X are outlined as the overhaul's icons are (a
2.5 px dark line); the fleets have no line since 2026-12-28 (the owner's choice for every small ship).
The lit frames lift the colours as the overhaul's lit icons do and add its lit mark (a thin warm line
inside the dark one) or, for the fleets, the original's pale blue halo round the ship.

    PYTHON -I make_sheets.py [render [ID ...]]    # render the masters first (all, or the IDs)
    PYTHON -I make_sheets.py compare              # only the comparison, original | new

Writes .shots/map_markers/<sheet>.png: the original at 4x (nearest) over the new sheet, on the
low-poly chart's sea and on its land.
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
MASTERS = os.path.join(HERE, "out", "masters")
OUT = os.path.join(ROOT, "assets", "map", "ny", "x4")
SHOTS = os.path.join(ROOT, ".shots", "map_markers")
X = 4
LINE = np.array([0x0c, 0x0c, 0x0c], np.float32) / 255     # the overhaul's dark line (BGR)
WARM = np.array([0x80, 0xdc, 0xff], np.float32) / 255     # ffdc80, its lit mark
HALO = np.array([0xd6, 0xa5, 0x99], np.float32) / 255     # 99a5d6, the original's selected halo
LINE_W, STEP, SHADOW_A, WARM_W = 2.5, 3, 0.45, 1.5
SATURATION = 1.12
ORDER = ["red", "blue", "yellow", "green", "black", "white"]


def render(ids):
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "render_markers.py"), "--", MASTERS] + list(ids),
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def master(ident):
    path = (os.path.join(ROOT, "tools", "comfyui", "icons", "commands", "render", "red_x.png") if ident == "red_x"
            else os.path.join(MASTERS, ident + ".png"))
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit("no master " + path)
    return img


def original(name):
    return cv2.imread(os.path.join(ROOT, "assets", "map", name), cv2.IMREAD_UNCHANGED)


def box_of(frame):
    ys, xs = np.nonzero(frame[:, :, 3] > 0)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def premul_resize(m, w, h):
    m = m.astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3:4]
    rgb = np.clip(np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0), 0, 1)
    return rgb, a[:, :, 0]


def fit(img, w, h):
    """The master cropped to its alpha and scaled into w x h, keeping its shape."""
    ys, xs = np.nonzero(img[:, :, 3] > 8)
    m = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    mh, mw = m.shape[:2]
    s = min(w / mw, h / mh)
    rgb, a = premul_resize(m, max(1, round(mw * s)), max(1, round(mh * s)))
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = grey[:, :, None] + (rgb - grey[:, :, None]) * SATURATION
    return np.clip(rgb, 0, 1), a


def over(bc, ba, fc, fa):
    a = fa + ba * (1 - fa)
    c = (fc * fa[:, :, None] + bc * (ba * (1 - fa))[:, :, None]) / np.maximum(a, 1e-6)[:, :, None]
    return c, a


def lift(rgb):
    """The overhaul's lit icons (tools/comfyui/icons/things): the original's lit frames are a step
    up its palette ramps, V' = 1 - (1 - V)^1.85 with the saturation 0.93 times, the hue kept."""
    hsv = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_BGR2HSV)
    hsv[:, :, 2] = 1 - (1 - hsv[:, :, 2]) ** 1.85
    hsv[:, :, 1] *= 0.93
    return np.clip(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), 0, 1)


def glow(obj):
    """The soft light behind a lit ship, which has no line to be lit."""
    return np.clip(cv2.GaussianBlur(obj, (0, 0), 3.5) * 1.5, 0, 0.8)


def compose(rgb, a, size, at, lit=False, halo=False, shadow=True, line_w=LINE_W):
    """One frame: the shadow, the halo, the dark line and the object, back to front; line_w 0 is no line, and a
    lit frame then has a soft warm glow behind it (or its halo) and not the warm line."""
    w, h = size
    obj = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    x0, y0 = at
    oh, ow = a.shape
    obj[y0:y0 + oh, x0:x0 + ow] = a
    col[y0:y0 + oh, x0:x0 + ow] = lift(rgb) if lit else rgb
    inside = (obj >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(obj, np.clip(line_w + 0.5 - d, 0, 1)) if line_w else obj
    out_c = np.zeros((h, w, 3), np.float32)
    out_a = np.zeros((h, w), np.float32)
    if shadow:
        m = np.float32([[1, 0, STEP], [0, 1, STEP]])
        out_a = cv2.warpAffine(shape, m, (w, h)) * SHADOW_A
    if halo:
        # The original's selected fleet: a pale blue ring one chart pixel wide round the ship.
        ring = np.clip(line_w + X + 0.5 - d, 0, 1)
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + HALO, ring)
    if line_w:
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + LINE, shape)
    elif lit and not halo:
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + WARM, glow(obj))
    out_c, out_a = over(out_c, out_a, col, obj)
    if lit and line_w:
        d_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        warm = np.clip(WARM_W + 0.5 - d_in, 0, 1) * obj
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + WARM, warm)
    return np.dstack([out_c, out_a])


def to8(img):
    return np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)


def boxed(ident, frame, lit, halo=False, line_w=LINE_W):
    """The master fitted into the original frame's picture box (less the line and shadow)."""
    fh, fw = frame.shape[:2]
    x0, y0, x1, y1 = [v * X for v in box_of(frame)]
    pad = int(math.ceil(line_w))
    iw, ih = x1 - x0 - 2 * pad - STEP, y1 - y0 - 2 * pad - STEP
    rgb, a = fit(master(ident), iw, ih)
    oh, ow = a.shape
    at = (x0 + pad + (iw - ow) // 2, y0 + pad + (ih - oh) // 2)
    return to8(compose(rgb, a, (fw * X, fh * X), at, lit, halo, line_w=line_w))


# The original's pennant, without the shadow it throws on the ground, and that shadow (chart pixels).
FLAG_BOX = (0, 0, 10, 9)
FLAG_SHADOW = [(0.8, 9.9), (2.0, 8.6), (5.4, 8.3), (9.6, 7.9), (9.9, 8.8), (5.4, 9.2), (4.2, 10.1)]


def pennant(ident, lit):
    """A harbor's frame: the shadow flat on the ground, from the pole's foot to the left, and over it the pennant."""
    x0, y0, x1, y1 = [v * X for v in FLAG_BOX]
    pad = int(math.ceil(LINE_W))
    rgb, a = fit(master(ident), x1 - x0 - 2 * pad, y1 - y0 - 2 * pad)
    fine = 8
    ground = np.zeros((16 * X * fine, 16 * X * fine), np.uint8)
    cv2.fillPoly(ground, [np.int32(np.float32(FLAG_SHADOW) * X * fine)], 255, cv2.LINE_AA)
    ground = cv2.resize(ground.astype(np.float32) / 255, (16 * X, 16 * X), interpolation=cv2.INTER_AREA) * SHADOW_A * 1.3
    img = compose(rgb, a, (16 * X, 16 * X), (x0 + pad, y0 + pad), lit, shadow=False)
    c, al = over(np.zeros_like(img[:, :, :3]), ground, img[:, :, :3], img[:, :, 3])
    return to8(np.dstack([c, al]))


def picons(lit):
    sheet = original("picons_selected.png" if lit else "picons.png")
    plain = original("picons.png")
    frames = []
    for f in range(13):
        orig = sheet[:, f * 16:(f + 1) * 16]
        if f == 12:
            frames.append(np.zeros((64, 64, 4), np.uint8) if lit else boxed("red_x", orig, False))
        elif f < 6:
            # The lit fleet's box is the plain one's (the original's selected adds the halo round it).
            frames.append(boxed("ship_" + ORDER[f], plain[:, f * 16:(f + 1) * 16], lit, halo=lit, line_w=0))
        else:
            frames.append(pennant("flag_" + ORDER[f - 6], lit))
    return np.hstack(frames)


def route_dots():
    """The bead, 2.4 chart pixels across, centred where the original's 2 x 2 dot is."""
    orig = original("route_dots.png")
    rgb, a = fit(master("dot"), int(2.4 * X), int(2.4 * X))
    frames = []
    for f in range(8):
        x0, y0, x1, y1 = box_of(orig[:, f * 8:(f + 1) * 8])
        cx, cy = (x0 + x1) / 2 * X, (y0 + y1) / 2 * X
        oh, ow = a.shape
        at = (int(round(cx - ow / 2)), int(round(cy - oh / 2)))
        frames.append(to8(compose(rgb, a, (8 * X, 8 * X), at, shadow=False, line_w=1.5)))
    return np.hstack(frames)


def route_ring():
    """The three rings, rendered at their own scale about the frame's middle."""
    frames = []
    for f in range(3):
        img = master("ring_%d" % f)
        rgb, a = premul_resize(img, 8 * X, 8 * X)
        frames.append(to8(compose(rgb, a, (8 * X, 8 * X), (0, 0), shadow=False, line_w=1.2)))
    return np.hstack(frames)


# --- The comparison ----------------------------------------------------------------------------------

def background(w, h, kind):
    """The low-poly chart's colours: its sea, or its green and sand land and ice, in large facets."""
    rng = np.random.default_rng(3 if kind == "sea" else 5)
    img = np.zeros((h, w, 3), np.uint8)
    cols = ([(150, 104, 52), (160, 112, 58), (140, 98, 48)] if kind == "sea"
            else [(60, 140, 96), (70, 150, 110), (110, 170, 190), (230, 232, 236), (64, 128, 100)])
    # A jittered grid of 40 px cells, each split into two triangles.
    step = 40
    nx, ny = w // step + 2, h // step + 2
    grid = np.stack(np.meshgrid(np.arange(nx) * step, np.arange(ny) * step), -1).astype(np.float32)
    grid += rng.uniform(-12, 12, grid.shape)
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b, c, d = grid[j, i], grid[j, i + 1], grid[j + 1, i + 1], grid[j + 1, i]
            for tri in ((a, b, c), (a, c, d)):
                cv2.fillConvexPoly(img, np.int32(tri), cols[rng.integers(len(cols))])
    return img


def on(bg, img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    return (bg.astype(np.float32) * (1 - a) + img[:, :, :3].astype(np.float32) * a).astype(np.uint8)


def compare(name, new):
    orig = original(name)
    big = cv2.resize(orig, (orig.shape[1] * X, orig.shape[0] * X), interpolation=cv2.INTER_NEAREST)
    if big.shape[2] == 3:
        big = np.dstack([big, np.full(big.shape[:2], 255, np.uint8)])
    rows = []
    for kind in ("sea", "land"):
        bg = background(new.shape[1], new.shape[0], kind)
        rows += [on(bg, big), on(bg, new)]
    gap = np.full((6, new.shape[1], 3), 30, np.uint8)
    sheet = np.vstack([r for pair in zip(rows, [gap] * len(rows)) for r in pair][:-1])
    os.makedirs(SHOTS, exist_ok=True)
    cv2.imwrite(os.path.join(SHOTS, name), sheet)


def main():
    args = sys.argv[1:]
    if args[:1] == ["render"]:
        render(args[1:])
    sheets = {
        "picons.png": picons(False),
        "picons_selected.png": picons(True),
        "route_dots.png": route_dots(),
        "route_ring.png": route_ring(),
    }
    os.makedirs(OUT, exist_ok=True)
    for name, img in sheets.items():
        if args[:1] != ["compare"]:
            cv2.imwrite(os.path.join(OUT, name), img)
        compare(name, img)
        print("SHEET", name, img.shape[1], "x", img.shape[0])


if __name__ == "__main__":
    main()
