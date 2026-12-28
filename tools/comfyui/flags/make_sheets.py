"""The nations' flags for Grafikk: ny as low-poly cloth renders, in the originals' layouts at four
times their size in assets/ui/ny/x4/ (Style.art draws them in the originals' place):

    flags.png, flags_lit.png, flags_n.png, flags_lit_n.png, flags_x.png, flags_lit_x.png
        GFLAGS chunks 0 and 3 (the Baltic set, XFLAGS2): 19 frames of 48 x 32 in a row
    flags_small.png, flags_small_lit.png, flags_small_n.png, flags_small_x.png
        GFLAGS chunks 1 and 2: 12 x 2 frames of 20 x 15, the first 19 filled

The frames (Balance.flag_frame, fleet_flag_frame): 0..3 the four nations in play, 4..7 the same out
of play (grey), 8 and 9 the pirates (the same picture in the original), 10 the neutral N, 11..14 the
pirates' flag with its master's flag in the canton, 15..18 the same with the master grey.

    PYTHON -I tools/comfyui/flags/make_sheets.py render           # textures, both cloths in Blender, sheets
    PYTHON -I tools/comfyui/flags/make_sheets.py render castile   # the flags holding Castile again, sheets
    PYTHON -I tools/comfyui/flags/make_sheets.py                  # the sheets from the renders there are

Each frame: the design (designs.py) on one waving cloth whose outline is the original frame's
(smoothed) and whose folds grow towards the fly, rendered at 8x (flag_render.py), fitted into the box
the original frame's picture fills less the line and shadow, so every flag stands where the
original's stood and as large; then the overhaul's line round it (0c0c0c, 2.5 px at 4x) and the
outlined shape again one step down and right in 482410. The lit sheets take the original's lit
step, V' = 1 - (1 - V)^1.85 with hue and saturation kept (measured on all four lit sheets), the
lit shadow 613c1c and the overhaul's lit mark inside the dark line (ffdc80, 1.5 px). The grey frames
are the colour designs' luminance, as the original's are. The small flags fill their frame as the
originals do, so their cloth has straight edges and a smaller wave.
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import designs  # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
UI = os.path.join(ROOT, "assets", "ui")
OUT = os.path.join(UI, "ny", "x4")
SHOTS = os.path.join(ROOT, ".shots", "flags_ny")
TEX = os.path.join(HERE, "tex")
RENDER = os.path.join(HERE, "render")

X = 4
LINE = np.array([0x0c, 0x0c, 0x0c], np.float32)      # BGR of the icons' 0c0c0c line
SHADOW = np.array([0x10, 0x24, 0x48], np.float32)    # BGR of their 482410
SHADOW_LIT = np.array([0x1c, 0x3c, 0x61], np.float32)  # 613c1c, the original's lit shadow
WARM = np.array([0x80, 0xdc, 0xff], np.float32)      # ffdc80, the overhaul's lit line
WARM_W = 1.5
LIT_K = 1.85

SETS = {"": ["england", "france", "castile", "portugal"],
        "_n": ["england", "sweden", "denmark", "hanse"],
        "_x": ["montague", "kreuzheim", "espinoza", "vabblargers"]}

# The two cloths. Sizes in the original frame's pixels.
CLOTH = {
    "large": {"frame": (48, 32), "grid": (12, 8), "line": 2.5, "step": 3,
              # amplitude, waves along u and v, phase, growth towards the fly
              "waves": [(2.6, 1.25, -0.22, 0.5, 0.75), (1.1, 2.4, 0.4, 2.3, 0.5)], "jitter": 0.35},
    "small": {"frame": (20, 15), "grid": (7, 5), "line": 2.0, "step": 2,
              "waves": [(0.75, 1.1, -0.2, 0.5, 0.6), (0.3, 2.2, 0.4, 2.3, 0.5)], "jitter": 0.12},
}
LIGHT = {"az": 60, "height": 30, "energy": 4.0, "sky": 0.18}
SAMPLES = 64


def frame_names(masters):
    return (masters + [m + "_grey" for m in masters] + ["pirates", "pirates", "neutral"]
            + ["pirates+" + m for m in masters] + ["pirates+" + m + "_grey" for m in masters])


SHEETS = [  # file, set, cloth, lit, columns
    ("flags.png", "", "large", False, 19), ("flags_lit.png", "", "large", True, 19),
    ("flags_n.png", "_n", "large", False, 19), ("flags_lit_n.png", "_n", "large", True, 19),
    ("flags_x.png", "_x", "large", False, 19), ("flags_lit_x.png", "_x", "large", True, 19),
    ("flags_small.png", "", "small", False, 12), ("flags_small_lit.png", "", "small", True, 12),
    ("flags_small_n.png", "_n", "small", False, 12), ("flags_small_x.png", "_x", "small", False, 12),
]


def needed():
    """{cloth: [texture names]} for every sheet."""
    out = {"large": set(), "small": set()}
    for _, s, cloth, _, _ in SHEETS:
        out[cloth].update(frame_names(SETS[s]))
    return {k: sorted(v) for k, v in out.items()}


# ---------------------------------------------------------------- the cloth

def smooth(v, sigma=1.2):
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(v, r, mode="edge"), k, mode="valid")


def outline_curves():
    """The original large flag's outline (GFLAGS frame 0; every frame shares it within a few
    pixels): its top and bottom edges by column, its hoist and fly edges by row, smoothed."""
    a = cv2.imread(os.path.join(UI, "flags.png"), cv2.IMREAD_UNCHANGED)[:, :48, 3] > 0
    h, w = a.shape
    # only the columns and rows the flag mostly fills: the outermost ones hold a corner's few
    # pixels, which would bend the edges there (held level beyond them)
    cols = np.nonzero(a.sum(0) > 0.75 * h)[0]
    rows = np.nonzero(a.sum(1) > 0.75 * w)[0]
    top = np.array([np.argmax(a[:, x]) for x in cols], np.float64)
    bot = np.array([h - np.argmax(a[::-1, x]) for x in cols], np.float64)
    left = np.array([np.argmax(a[y]) for y in rows], np.float64)
    right = np.array([w - np.argmax(a[y, ::-1]) for y in rows], np.float64)
    xs, ys = cols + 0.5, rows + 0.5
    allc, allr = np.nonzero(a.any(0))[0], np.nonzero(a.any(1))[0]
    T = lambda x, v=smooth(top): np.interp(x, xs, v)
    B = lambda x, v=smooth(bot): np.interp(x, xs, v)
    L = lambda y, v=smooth(left): np.interp(y, ys, v)
    R = lambda y, v=smooth(right): np.interp(y, ys, v)
    return T, B, L, R, (allc[0], allc[-1] + 1, allr[0], allr[-1] + 1)


def cloth_verts(kind):
    c = CLOTH[kind]
    w, h = c["frame"]
    nu, nv = c["grid"]
    if kind == "large":
        T, B, L, R, (x0, x1, y0, y1) = outline_curves()
    else:
        T, B = (lambda x: 0.0 * x), (lambda x: 0.0 * x + h)
        L, R = (lambda y: 0.0 * y), (lambda y: 0.0 * y + w)
        x0, x1, y0, y1 = 0, w, 0, h
    rng = np.random.default_rng(7)
    rows = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0)
            for _ in range(12):  # the point (u, v) of the patch bounded by the four edges
                y = T(x) + v * (B(x) - T(x))
                x = L(y) + u * (R(y) - L(y))
            z = 0.0
            for amp, ku, kv, ph, grow in c["waves"]:
                z += amp * (1 - grow + grow * u) * math.sin(2 * math.pi * (ku * u + kv * v) + ph)
            if 0 < i < nu and 0 < j < nv:
                z += rng.uniform(-1, 1) * c["jitter"]
                x += rng.uniform(-1, 1) * c["jitter"] * 0.4
                y += rng.uniform(-1, 1) * c["jitter"] * 0.4
            else:
                z += rng.uniform(-1, 1) * c["jitter"] * 0.5
            row.append([float(x), float(y), float(z)])
        rows.append(row)
    return rows


# ---------------------------------------------------------------- rendering

def render(only=()):
    """Every texture and its render, or with `only` those whose name holds one of its words (so
    "castile" redoes castile, castile_grey and the pirates' frames with Castile in the canton)."""
    jobs = needed()
    for kind, names in jobs.items():
        if only:
            names = [n for n in names if any(w in n for w in only)]
            if not names:
                continue
        os.makedirs(os.path.join(TEX, kind), exist_ok=True)
        os.makedirs(os.path.join(RENDER, kind), exist_ok=True)
        pairs = []
        for n in names:
            t = os.path.join(TEX, kind, n + ".png")
            designs.save(designs.texture(n, kind == "small"), t)
            pairs.append([t, os.path.join(RENDER, kind, n + ".png")])
        c = CLOTH[kind]
        job = {"frame": c["frame"], "margin": 2, "scale": 8, "verts": cloth_verts(kind),
               "light": LIGHT, "samples": SAMPLES, "jobs": pairs}
        path = os.path.join(RENDER, kind + ".json")
        json.dump(job, open(path, "w"))
        subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "flag_render.py"), "--", path],
                       check=True, stdout=subprocess.DEVNULL)
        print("rendered", kind, len(pairs))


# ---------------------------------------------------------------- the sheets

def load_render(kind, name):
    """The render as premultiplied BGR and alpha, cropped to the cloth."""
    img = cv2.imread(os.path.join(RENDER, kind, name + ".png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    img /= 65535.0 if img.max() > 255 else 255.0
    a = img[:, :, 3]
    ys, xs = np.nonzero(a > 0.02)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgb = img[:, :, :3]
    if name.endswith("_grey") and not name.startswith("pirates+"):
        # the original's grey frames hold no colour at all
        y = rgb @ np.float32([0.114, 0.587, 0.299])
        rgb = np.repeat(y[:, :, None], 3, 2)
    return rgb * img[:, :, 3:4], img[:, :, 3]


def fit(pm, a, w, h):
    """Premultiplied picture scaled to exactly w x h (area-averaged), back to straight colour."""
    interp = cv2.INTER_AREA if w < a.shape[1] else cv2.INTER_CUBIC
    pm = cv2.resize(pm, (w, h), interpolation=interp)
    a = np.clip(cv2.resize(a, (w, h), interpolation=interp), 0, 1)
    rgb = np.clip(np.where(a[:, :, None] > 1e-4, pm / np.maximum(a[:, :, None], 1e-4), 0), 0, 1)
    return rgb, a


def over(bc, ba, fc, fa):
    a = fa + ba * (1 - fa)
    c = (fc * fa[:, :, None] + bc * (ba * (1 - fa))[:, :, None]) / np.maximum(a, 1e-6)[:, :, None]
    return c, a


def brighten(rgb):
    """The original's lit step: V' = 1 - (1 - V)^1.85, hue and saturation kept."""
    hsv = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_BGR2HSV)
    hsv[:, :, 2] = 1 - (1 - np.clip(hsv[:, :, 2], 0, 1)) ** LIT_K
    return np.clip(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), 0, 1)


def compose(rgb, a, size, at, lit, line_w, step):
    """One frame (w, h) with the cloth's top left at `at`: the shadow, the line, the cloth."""
    w, h = size
    obj = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    x0, y0 = at
    oh, ow = a.shape
    obj[y0:y0 + oh, x0:x0 + ow] = a
    col[y0:y0 + oh, x0:x0 + ow] = brighten(rgb) if lit else rgb
    inside = (obj >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(obj, np.clip(line_w + 0.5 - d, 0, 1))
    m = np.float32([[1, 0, step], [0, 1, step]])
    shadow = cv2.warpAffine(shape, m, (w, h)) if step else np.zeros_like(shape)
    out_c = np.zeros((h, w, 3), np.float32) + (SHADOW_LIT if lit else SHADOW) / 255
    out_c, out_a = over(out_c, shadow, np.zeros_like(col) + LINE / 255, shape)
    out_c, out_a = over(out_c, out_a, col, obj)
    if lit:
        d_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        warm = np.clip(WARM_W + 0.5 - d_in, 0, 1) * obj
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + WARM / 255, warm)
    return np.dstack([out_c, out_a])


def boxes(original, fw, fh, cols, count):
    """The box each original frame's picture fills, in its frame's pixels."""
    a = original[:, :, 3] > 0
    out = []
    for f in range(count):
        x, y = (f % cols) * fw, (f // cols) * fh
        sub = a[y:y + fh, x:x + fw]
        ys, xs = np.nonzero(sub)
        out.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None)
    return out


def make_sheet(fname, set_key, kind, lit, cols):
    c = CLOTH[kind]
    fw, fh = c["frame"]
    original = cv2.imread(os.path.join(UI, fname), cv2.IMREAD_UNCHANGED)
    rows_n = original.shape[0] // fh
    names = frame_names(SETS[set_key])
    sheet = np.zeros((original.shape[0] * X, original.shape[1] * X, 4), np.float32)
    pad = int(math.ceil(c["line"]))
    for f, (name, box) in enumerate(zip(names, boxes(original, fw, fh, cols, len(names)))):
        x0, y0, x1, y1 = [v * X for v in box]
        iw, ih = x1 - x0 - 2 * pad - c["step"], y1 - y0 - 2 * pad - c["step"]
        pm, a = load_render(kind, name)
        rgb, a = fit(pm, a, iw, ih)
        frame = compose(rgb, a, (fw * X, fh * X), (x0 + pad, y0 + pad), lit, c["line"], c["step"])
        fx, fy = (f % cols) * fw * X, (f // cols) * fh * X
        sheet[fy:fy + fh * X, fx:fx + fw * X] = frame
    assert rows_n * fh * X == sheet.shape[0]
    out = np.clip(sheet * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, fname), out)
    return original, out


# ---------------------------------------------------------------- comparisons

PAPER = np.array([0x9c, 0xc8, 0xe4], np.float32) / 255  # BGR of the overhaul's parchment, e4c89c


def on_paper(img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    return (img[:, :, :3].astype(np.float32) / 255 * a + PAPER * (1 - a))


def compare(fname, original, new, fw, fh, cols, count):
    """Each frame, the original at 4x (nearest) beside the new one, on parchment, numbered."""
    per = 4 if fw > 30 else 6
    gap, top = 12, 18
    pw = fw * X * 2 + gap
    rows = (count + per - 1) // per
    out = np.ones((rows * (fh * X + top) + gap, per * (pw + gap) + gap, 3), np.float32) * 0.18
    big = cv2.resize(original, (original.shape[1] * X, original.shape[0] * X), interpolation=cv2.INTER_NEAREST)
    labels = []
    for f in range(count):
        sx, sy = (f % cols) * fw * X, (f // cols) * fh * X
        r, c = divmod(f, per)
        ox, oy = gap + c * (pw + gap), top + r * (fh * X + top)
        out[oy:oy + fh * X, ox:ox + fw * X] = on_paper(big[sy:sy + fh * X, sx:sx + fw * X])
        out[oy:oy + fh * X, ox + fw * X + gap:ox + pw] = on_paper(new[sy:sy + fh * X, sx:sx + fw * X])
        labels.append((f, ox, oy - 4))
    out = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
    for f, x, y in labels:
        cv2.putText(out, "%d  original | new" % f, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (220, 220, 220), 1, cv2.LINE_AA)
    os.makedirs(SHOTS, exist_ok=True)
    cv2.imwrite(os.path.join(SHOTS, fname), out)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "render":
        render(sys.argv[2:])
    os.makedirs(OUT, exist_ok=True)
    for fname, set_key, kind, lit, cols in SHEETS:
        original, new = make_sheet(fname, set_key, kind, lit, cols)
        fw, fh = CLOTH[kind]["frame"]
        compare(fname, original, new, fw, fh, cols, 19)
        print("wrote", fname, new.shape[1], "x", new.shape[0])


if __name__ == "__main__":
    main()
