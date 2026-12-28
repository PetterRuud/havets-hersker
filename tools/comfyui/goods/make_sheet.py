"""The new goods icons: the renders of the Tripo models (goods.json) and of the goods built in code
("ware", icons/wares/) made into sheets in the
original's layout (assets/ui/goods.png: frames in rows of 10, frame 0 empty, a good at its frame of
src/data/trade_goods.json), outlined and shadowed as the original's are: a dark line round the
outline and a dark brown copy of both one step down and to the right (the original's 1c1810 and
482410, one pixel each at 24 px).

    PYTHON -I tools/comfyui/goods/make_sheet.py [render] [ID ...]

render first renders the masters (render/<id>.png, 192 px) with tools/blender/goods_icon.py, one
Blender at a time, and the wares' with icons/wares/masters.py, for the given ids or all; the sheets and the comparison are then made from
whatever masters there are:

    assets/ui/ny/x4/goods.png  960 x 384, 96 px frames (4x; the frames without a new icon, 16 and up,
                               are empty: nothing in the game draws them)
    assets/ui/ny/goods_1x.png  240 x 96, 24 px frames, a hard alpha and a one-pixel line as the original's
    assets/ui/ny/x4/goods_x.png  the same for the second set, the Baltic chart's own wares (goods.json
                               "goods_x"; the original's assets/ui/goods_x.png), at 4x
    .shots/goods_compare.png   each original, upscaled, beside its new 4x and 1x (upscaled) icons
                               (.shots/goods_x_compare.png the second set's)

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "icons", "wares"))
import masters as wares  # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
LINE = np.array([0x10, 0x18, 0x1c], np.float32)    # BGR of the original's 1c1810
SHADOW = np.array([0x10, 0x24, 0x48], np.float32)  # BGR of its 482410
PARCHMENT = (150, 190, 215)                         # BGR, near the UI's paper, for the comparison
# Per scale: the frame, the box the object is fitted in, the line's width and the shadow's step.
SCALES = {4: dict(frame=96, box=84, line=2.5, step=3), 1: dict(frame=24, box=20, line=1, step=1)}
SATURATION = 1.15  # the renders a little stronger in colour, towards the original's palette

_spec = json.load(open(os.path.join(HERE, "goods.json")))
goods, goods_x, LIGHT = _spec["goods"], _spec["goods_x"], _spec.get("light", {})


def render(ids):
    built = [g["ware"] for g in goods + goods_x if "ware" in g and (not ids or g["id"] in ids)]
    if built:
        wares.render(built)
        print("rendered", ", ".join(built))
    for g in goods + [g for g in goods_x if "id" in g]:
        if "ware" in g or ids and g["id"] not in ids:
            continue
        src = os.path.join(HERE, g.get("glb", g["id"] + ".glb"))
        if not os.path.exists(src):
            print("no model for", g["id"])
            continue
        out = os.path.join(HERE, "render", g["id"] + ".png")
        args = ["%s=%s" % kv for kv in {**LIGHT, **g.get("render", {})}.items()]
        subprocess.run([BLENDER, "-b", "-P", os.path.join(ROOT, "tools/blender/goods_icon.py"), "--",
                        src, out] + args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("rendered", g["id"])


def grade(master, g):
    """A good's colours brought nearer the original's icon after rendering (goods.json "grade"): sat
    scales the saturation, contrast stretches the brightness about its middle, val scales it, hue turns the
    hue (OpenCV's 0-180 steps), tint scales blue, green and red, and warm
    mixes in a gold sheen of that share on the bright parts (the metal: silver with a gold sheen, as
    the original's bar); only = [from, to] keeps all that to the pixels of those hues (the slaves'
    sand). Without a grade the master is as rendered."""
    if not g:
        return master
    bgr = master[:, :, :3]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 0] = (hsv[:, :, 0] + g.get("hue", 0)) % 180
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * g.get("sat", 1.0), 0, 255)
    hsv[:, :, 2] = np.clip((hsv[:, :, 2] - 128) * g.get("contrast", 1.0) + 128, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * g.get("val", 1.0), 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    out = out * np.array(g.get("tint", [1, 1, 1]), np.float32)
    if g.get("warm", 0):
        light = (hsv[:, :, 2:3] / 255.0) ** 2 * g["warm"]
        out = out * (1 - light) + np.array([90, 200, 240], np.float32) * light
    if "only" in g:
        hue = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[:, :, 0]
        picked = (hue >= g["only"][0]) & (hue <= g["only"][1])
        out = np.where(picked[:, :, None], out, bgr.astype(np.float32))
    graded = master.copy()
    graded[:, :, :3] = np.clip(out, 0, 255).astype(np.uint8)
    return graded


def fit(master, box):
    """The master cropped to its alpha and scaled (premultiplied, by area) so its larger side is box;
    straight BGR and alpha as floats 0-1."""
    a = master[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    m = master[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    h, w = m.shape[:2]
    s = box / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3:4]
    rgb = np.clip(np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = grey[:, :, None] + (rgb - grey[:, :, None]) * SATURATION
    return np.clip(rgb, 0, 1), a[:, :, 0]


def icon(master, scale, share=1.0):
    """One frame: the fitted object in the middle of the frame's top-left (frame - step) square, its
    line round it and the shadow of both a step down and right. share is the ware's own part of the
    box ("box" in goods.json), for one that the original draws smaller than the rest."""
    p = SCALES[scale]
    n = p["frame"]
    rgb, a = fit(master, p["box"] * share)
    if scale == 1:
        # A little crisper before the hard alpha, as the original's pixels are.
        blur = cv2.GaussianBlur(rgb, (0, 0), 0.6)
        rgb = np.clip(rgb + 0.5 * (rgb - blur), 0, 1)
        a = (a >= 0.5).astype(np.float32)
    h, w = a.shape
    inner = n - p["step"]
    x0, y0 = (inner - w) // 2, (inner - h) // 2
    obj = np.zeros((n, n), np.float32)
    col = np.zeros((n, n, 3), np.float32)
    obj[y0:y0 + h, x0:x0 + w] = a
    col[y0:y0 + h, x0:x0 + w] = rgb
    if scale == 1:
        k = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
        shape = cv2.dilate(obj, k)
    else:
        # Soft-edged line: the distance from the object's half-alpha edge, ramped over a pixel.
        inside = (obj >= 0.5).astype(np.uint8)
        d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
        shape = np.maximum(obj, np.clip(p["line"] + 0.5 - d, 0, 1))
    m = np.float32([[1, 0, p["step"]], [0, 1, p["step"]]])
    shadow = cv2.warpAffine(shape, m, (n, n))
    # Back to front: the shadow, the line, the object.
    out_a = shadow
    out_c = np.zeros((n, n, 3), np.float32) + SHADOW / 255
    out_c, out_a = over(out_c, out_a, np.zeros_like(col) + LINE / 255, shape)
    out_c, out_a = over(out_c, out_a, col, obj)
    out = np.dstack([out_c, out_a])
    if scale == 1:
        out[:, :, 3] = (out[:, :, 3] >= 0.5)
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def over(bc, ba, fc, fa):
    a = fa + ba * (1 - fa)
    c = (fc * fa[:, :, None] + bc * (ba * (1 - fa))[:, :, None]) / np.maximum(a, 1e-6)[:, :, None]
    return c, a


def on_paper(img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    bg = np.zeros(img.shape[:2] + (3,), np.float32) + PARCHMENT
    return (img[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)


def masters_of(kinds):
    """The graded masters by frame; a good that is the first set's ("same") takes its, and one built in code
    ("ware") the one of icons/wares."""
    first = {g["id"]: g for g in goods}
    masters = {}
    for kind in kinds:
        g = first[kind["same"]] if "same" in kind else kind
        f = os.path.join(HERE, "render", g["id"] + ".png")
        if "ware" in g:
            masters[kind["frame"]] = wares.master(g["ware"])
        elif os.path.exists(f):
            masters[kind["frame"]] = grade(cv2.imread(f, cv2.IMREAD_UNCHANGED), g.get("grade", {}))
    return masters


def sheets(kinds, source, names, compare):
    """The sheets of one set: names by scale, in the layout of the original's source, and the comparison."""
    masters = masters_of(kinds)
    shares = {g["frame"]: g.get("box", 1.0) for g in kinds}
    frames = {}
    original = cv2.imread(os.path.join(ROOT, "assets/ui", source), cv2.IMREAD_UNCHANGED)
    for scale in (4, 1):
        n = SCALES[scale]["frame"]
        sheet = np.zeros((4 * n, 10 * n, 4), np.uint8)
        for frame, master in masters.items():
            ic = icon(master, scale, shares[frame])
            frames[(frame, scale)] = ic
            r, c = divmod(frame, 10)
            sheet[r * n:(r + 1) * n, c * n:(c + 1) * n] = ic
        if scale in names:
            cv2.imwrite(os.path.join(ROOT, "assets/ui/ny", names[scale]), sheet)
    # The comparison: per good the original at 4x (nearest), the new 4x, the new 1x at 4x (nearest).
    cells = []
    for g in kinds:
        r, c = divmod(g["frame"], 10)
        o = cv2.resize(original[r * 24:(r + 1) * 24, c * 24:(c + 1) * 24], (96, 96), interpolation=cv2.INTER_NEAREST)
        n4 = frames.get((g["frame"], 4), np.zeros((96, 96, 4), np.uint8))
        n1 = cv2.resize(frames.get((g["frame"], 1), np.zeros((24, 24, 4), np.uint8)), (96, 96),
                        interpolation=cv2.INTER_NEAREST)
        cell = np.hstack([on_paper(o), on_paper(n4), on_paper(n1)])
        cell = cv2.copyMakeBorder(cell, 22, 6, 6, 6, cv2.BORDER_CONSTANT, value=PARCHMENT)
        cv2.putText(cell, "%d %s" % (g["frame"], g.get("id", g.get("same"))), (8, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (30, 40, 60), 1, cv2.LINE_AA)
        cells.append(cell)
    while len(cells) % 3:
        cells.append(np.zeros_like(cells[0]) + np.uint8(PARCHMENT))
    rows = [np.hstack(cells[i:i + 3]) for i in range(0, len(cells), 3)]
    os.makedirs(os.path.join(ROOT, ".shots"), exist_ok=True)
    cv2.imwrite(os.path.join(ROOT, ".shots", compare), np.vstack(rows))
    print(source, "sheets and comparison written,", len(masters), "goods")


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    os.makedirs(os.path.join(ROOT, "assets/ui/ny/x4"), exist_ok=True)
    sheets(goods, "goods.png", {4: "x4/goods.png", 1: "goods_1x.png"}, "goods_compare.png")
    sheets(goods_x, "goods_x.png", {4: "x4/goods_x.png"}, "goods_x_compare.png")


if __name__ == "__main__":
    main()
