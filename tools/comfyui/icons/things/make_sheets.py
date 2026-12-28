"""The new armory and object icons for Grafikk: ny: the masters (things.json, rendered by icon_render.py
here) made into the original's sheets at four times their size, outlined and shadowed as the original's
are (a dark line round the outline, and the outlined shape again in brown one step down and right),
the way tools/comfyui/goods/make_sheet.py makes the goods.

    PYTHON -I tools/comfyui/icons/things/make_sheets.py [render] [ID ...]

render first renders the masters (render/<id>.png, 192 px) with icon_render.py, one Blender at a time,
for the given master ids or all (the ones built in code, "ware", with icons/wares/masters.py); the sheets and the comparison are then made from whatever masters
there are:

    assets/ui/ny/x4/gicons.png    1152 x 96, GICONS: 12 frames of 96 px (crew, provisions, the cannon
                                  of each gun type with its dots, the shot pile of each, a barrel,
                                  the cannons)
    assets/ui/ny/x4/supplies.png  the same sheet: assets/ui/supplies.png is GICONS again, pixel for pixel
    assets/ui/ny/x4/objects.png   1632 x 192, GSGOODS: 17 frames of 96 px, plain on the top row and lit
                                  (under the mouse) on the second; frame 0 stays empty
    .shots/icons_things_compare.png   each original frame at 4x beside its new one (and the lit pair)

A frame things.json gives no icon stays empty: none of the original's pixels may be in here. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "wares"))
import masters as wares  # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
N = 96                                              # a frame at 4x
BOX = 84                                            # the box an object is fitted in (the goods')
LINE_W, STEP = 2.5, 3                               # the line's width and the shadow's step at 4x
LINE = np.array([0x0c, 0x0c, 0x0c], np.float32)    # BGR: GICONS' and GSGOODS' line is 0c0c0c
SHADOW = np.array([0x10, 0x24, 0x48], np.float32)  # BGR of their 482410
# Lit (GSGOODS' second row): the original draws each colour one step up its palette ramp. Measured
# over all 16 frames that lifts the brightness as V' = 1 - (1 - V)^1.85 (68 -> 113, 113 -> 165,
# 141 -> 206, 40 -> 68 of 255: the darks half again as bright, the lights towards white) and takes
# the saturation down a little (x 0.93), the hue as it was. Its line stays dark and its brown shadow
# turns 794418.
LIT_POWER = 1.85
LIT_SATURATION = 0.93
LIT_SHADOW = np.array([0x1c, 0x44, 0x79], np.float32)
# The overhaul's lit things (the town's factories) have a thin warm line round them; here it runs
# just inside the dark line, so the outline keeps the original's shape.
WARM = np.array([128, 220, 255], np.float32)        # BGR, make_factories.py's
WARM_W = 1.5
PARCHMENT = (150, 190, 215)                         # BGR, near the UI's paper, for the comparison
SATURATION = 1.15                                   # as the goods: towards the original's palette
SHEETS = {
    "gicons": dict(cols=12, rows=1, lit=False),
    "objects": dict(cols=17, rows=2, lit=True),
}
# The calibre dots of GICONS 2..5, their centres in the 24 px frame (measured on the original).
DOTS = [(15.5, 3.5), (20.5, 3.5), (15.5, 8.5), (20.5, 8.5)]
DOT = 14                                            # a red ball's width at 4x

_spec = json.load(open(os.path.join(HERE, "things.json")))
masters, LIGHT = _spec["masters"], _spec.get("light", {})


def render(ids):
    built = [m["ware"] for m in masters if "ware" in m and (not ids or m["id"] in ids)]
    if built:
        wares.render(built)
        print("rendered", ", ".join(built))
    for m in masters:
        if "ware" in m or ids and m["id"] not in ids:
            continue
        src = m["src"]
        if src.endswith(".glb"):
            src = os.path.normpath(os.path.join(HERE, src))
            if not os.path.exists(src):
                print("no model for", m["id"])
                continue
        out = os.path.join(HERE, "render", m["id"] + ".png")
        args = ["%s=%s" % kv for kv in {**LIGHT, **m.get("render", {})}.items()]
        subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "icon_render.py"), "--", src, out] + args,
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("rendered", m["id"])


def fit(master, w, h):
    """The master cropped to its alpha and scaled (premultiplied, by area) to fit w x h;
    straight BGR and alpha as floats 0-1."""
    ys, xs = np.nonzero(master[:, :, 3] > 8)
    m = master[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    mh, mw = m.shape[:2]
    s = min(w / mw, h / mh)
    nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3:4]
    rgb = np.clip(np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = grey[:, :, None] + (rgb - grey[:, :, None]) * SATURATION
    return np.clip(rgb, 0, 1), a[:, :, 0]


def place(col, obj, rgb, a, x0, y0):
    """rgb/a laid over col/obj with its top left at (x0, y0)."""
    h, w = a.shape
    region = (slice(y0, y0 + h), slice(x0, x0 + w))
    col[region], obj[region] = over(col[region], obj[region], rgb, a)


def layers(icon, renders):
    """The object of one frame: its colour and alpha in a 96 px frame, before line and shadow."""
    col = np.zeros((N, N, 3), np.float32)
    obj = np.zeros((N, N), np.float32)
    inner = N - STEP
    box = icon.get("box", 1.0)
    rgb, a = fit(renders[icon["master"]], BOX * box, BOX * box * icon.get("tall", 1.0))
    if icon.get("flip"):
        rgb, a = rgb[:, ::-1], a[:, ::-1]
    h, w = a.shape
    align = icon.get("align", "center")
    pad = (inner - BOX) // 2
    x0 = pad if "left" in align else (inner - w) // 2
    y0 = inner - pad - h if "bottom" in align else (inner - h) // 2
    place(col, obj, rgb, a, x0, y0)
    for cx, cy in DOTS[:icon.get("dots", 0)]:
        d_rgb, d_a = fit(renders["ball"], DOT, DOT)
        place(col, obj, d_rgb, d_a, round(cx * 4 - DOT / 2), round(cy * 4 - DOT / 2))
    return col, obj


def frame(icon, renders, lit=False):
    col, obj = layers(icon, renders)
    # Soft-edged line: the distance from the object's half-alpha edge, ramped over a pixel.
    inside = (obj >= 0.5).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(obj, np.clip(LINE_W + 0.5 - d, 0, 1))
    shadow = cv2.warpAffine(shape, np.float32([[1, 0, STEP], [0, 1, STEP]]), (N, N))
    shadow_col = SHADOW
    if lit:
        hsv = cv2.cvtColor(col, cv2.COLOR_BGR2HSV)
        hsv[:, :, 1] *= LIT_SATURATION
        hsv[:, :, 2] = 1 - (1 - hsv[:, :, 2]) ** LIT_POWER
        col = np.clip(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), 0, 1)
        shadow_col = LIT_SHADOW
        # The warm line along the object's own edge, inside the dark one.
        d_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        ring = np.clip(WARM_W + 0.5 - d_in, 0, 1) * inside
        ring = cv2.GaussianBlur(ring, (0, 0), 0.5)
        col = col * (1 - ring[:, :, None]) + (WARM / 255) * ring[:, :, None]
    # Back to front: the shadow, the line, the object.
    out_c = np.zeros((N, N, 3), np.float32) + shadow_col / 255
    out_c, out_a = over(out_c, shadow, np.zeros_like(col) + LINE / 255, shape)
    out_c, out_a = over(out_c, out_a, col, obj)
    return np.clip(np.dstack([out_c, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def over(bc, ba, fc, fa):
    a = fa + ba * (1 - fa)
    c = (fc * fa[:, :, None] + bc * (ba * (1 - fa))[:, :, None]) / np.maximum(a, 1e-6)[:, :, None]
    return c, a


def on_paper(img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    bg = np.zeros(img.shape[:2] + (3,), np.float32) + PARCHMENT
    return (img[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)


def label(cell, text):
    cell = cv2.copyMakeBorder(cell, 22, 6, 6, 6, cv2.BORDER_CONSTANT, value=PARCHMENT)
    cv2.putText(cell, text, (8, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (30, 40, 60), 1, cv2.LINE_AA)
    return cell


def grid(cells, per_row):
    while len(cells) % per_row:
        cells.append(np.zeros_like(cells[0]) + np.uint8(PARCHMENT))
    return np.vstack([np.hstack(cells[i:i + per_row]) for i in range(0, len(cells), per_row)])


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    renders = {}
    for m in masters:
        f = os.path.join(HERE, "render", m["id"] + ".png")
        if "ware" in m:
            renders[m["id"]] = wares.master(m["ware"])
        elif os.path.exists(f):
            renders[m["id"]] = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    os.makedirs(os.path.join(ROOT, "assets/ui/ny/x4"), exist_ok=True)
    parts = []
    for name, sheet in SHEETS.items():
        original = cv2.imread(os.path.join(ROOT, "assets/ui", name + ".png"), cv2.IMREAD_UNCHANGED)
        cols, rows = sheet["cols"], sheet["rows"]
        out = np.zeros((rows * N, cols * N, 4), np.uint8)
        icons = _spec["icons"][name]
        cells = []
        for f in range(cols):
            icon = icons.get(str(f))
            ready = icon is not None and icon["master"] in renders and (not icon.get("dots") or "ball" in renders)
            new = [frame(icon, renders, lit=r == 1) if ready else None for r in range(rows)]
            for r in range(rows):
                if new[r] is not None:
                    out[r * N:(r + 1) * N, f * N:(f + 1) * N] = new[r]
            if original[:, f * 24:(f + 1) * 24, 3].any():
                pair = []
                for r in range(rows):
                    o = cv2.resize(original[r * 24:(r + 1) * 24, f * 24:(f + 1) * 24], (N, N),
                                   interpolation=cv2.INTER_NEAREST)
                    pair += [on_paper(o), on_paper(out[r * N:(r + 1) * N, f * N:(f + 1) * N])]
                title = "%s %d %s" % (name, f, icon["master"] if ready else "(none)")
                cells.append(label(np.hstack(pair), title + ("   plain | lit" if rows == 2 else "")))
        cv2.imwrite(os.path.join(ROOT, "assets/ui/ny/x4", name + ".png"), out)
        parts.append(grid(cells, 6 if rows == 1 else 3))
    # GICONS and SUPPLIES are the same picture (compared pixel for pixel), so one sheet serves both.
    shutil.copyfile(os.path.join(ROOT, "assets/ui/ny/x4/gicons.png"), os.path.join(ROOT, "assets/ui/ny/x4/supplies.png"))
    w = max(p.shape[1] for p in parts)
    parts = [cv2.copyMakeBorder(p, 0, 12, 0, w - p.shape[1], cv2.BORDER_CONSTANT, value=PARCHMENT) for p in parts]
    os.makedirs(os.path.join(ROOT, ".shots"), exist_ok=True)
    cv2.imwrite(os.path.join(ROOT, ".shots/icons_things_compare.png"), np.vstack(parts))
    print("sheets and comparison written,", len(renders), "masters")


if __name__ == "__main__":
    main()
