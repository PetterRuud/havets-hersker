"""The command and control icons made into sheets for Grafikk: ny (assets/ui/ny/x4/<name>.png, four
times the original's pixels, the same frames, order and rows), from the masters icon_render.py
renders (render/<id>.png, 192 px; the wheel's turns render/wheel_<k>.png, 432 px).

    PYTHON -I tools/comfyui/icons/commands/make_sheets.py [render] [ID ...]

render first renders the masters (all, or the ids given) in one Blender run; the sheets and the
comparison are then made from whatever masters there are:

    assets/ui/ny/x4/pcomms.png, pcomms_lit.png, gcomms.png, gcomms_lit.png, gcomms_side.png,
    gcomms_side_lit.png, controls.png, controls_lit.png, arrows.png, bullets.png, wheel.png, wheel_ring.png
    .shots/icons_commands_compare.png   each sheet, the original at 4x over the new one

Each icon takes the place of the original's: it is fitted into the box the original frame's picture
fills (its alpha's bounds, less stray pixels), so it stands where the original stood and as large,
and outlined and shadowed as the goods icons are (tools/comfyui/goods/make_sheet.py: a dark line
round the outline, 2.5 px, in these albums' 0c0c0c, and the outlined shape again in their 482410
three pixels down and right; an icon of thin strokes has a thinner line, "line" in icons.json). A frame without an icon stays empty: none of the original's pixels may be in here.

The lit frames (the _lit sheets, arrows.png's frames 0 and 1, bullets.png's lower row) are drawn
as the original's are against their plain twins: the picture lighter (its value about 1.35 times,
softly capped, the browns turned towards gold) and the shadow a step lighter (613c1c); the dark
line stays, and the overhaul's lit mark (the town factories', icons/things') goes inside it, a thin
warm line (ffdc80, 1.5 px) along the object's edge. The wheel has the line but no shadow (its
handles reach the frame's edge). The ring round the wheel (wheel_ring.png, 71 frames, plain row and lit row) is drawn here: frame f
fills f / 70 of the circle clockwise from the top, yellow to orange to red by its angle, as the
original's does (GANIM chunks 4 and 5), on the wheel's rim.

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
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
X = 4
LINE = np.array([0x0c, 0x0c, 0x0c], np.float32)    # BGR of PCOMMS' and GCOMMS' 0c0c0c line
SHADOW = np.array([0x10, 0x24, 0x48], np.float32)  # BGR of its 482410
SHADOW_LIT = np.array([0x1c, 0x3c, 0x61], np.float32)  # BGR of 613c1c, the original's lit shadow
WARM = np.array([0x80, 0xdc, 0xff], np.float32)    # BGR of ffdc80, the factories' lit line
WARM_W = 1.5
LINE_W, STEP = 2.5, 3
GAIN_LIT = 1.35  # the lit frames' value, measured on the original's wooden arrows (lum 107 to 162)
SATURATION = 1.1
PARCHMENT = (150, 190, 215)

SPEC = json.load(open(os.path.join(HERE, "icons.json")))
ICONS = {i["id"]: i for i in SPEC["icons"]}
# The mission letter is the missions' document (GSGOODS 6), so its master is the wares' ("wares:letter").
WARES = os.path.join(HERE, "..", "wares")
ICONS.update({"wares:" + i["id"]: i for i in json.load(open(os.path.join(WARES, "wares.json")))["icons"]})


def render(ids):
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "icon_render.py"), "--", os.path.join(HERE, "icons.json"),
                    os.path.join(HERE, "render")] + list(ids), check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def master(icon_id):
    word, _, name = icon_id.rpartition(":")
    f = os.path.join(WARES if word == "wares" else HERE, "render", name + ".png")
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def picture_box(frame):
    """The original frame's picture: the bounds of its alpha, leaving out the parts without any of
    the dark outline (GCOMMS 8, 9, 12 and 13 hold stray white pixels round their arrows)."""
    a = (frame[:, :, 3] > 0).astype(np.uint8)
    dark = (frame[:, :, :3].astype(np.float32) @ np.float32([0.114, 0.587, 0.299])) < 70
    n, lab, stats, _ = cv2.connectedComponentsWithStats(a, connectivity=8)
    keep = np.zeros_like(a)
    for i in range(1, n):
        part = lab == i
        if stats[i, cv2.CC_STAT_AREA] >= 3 and (dark & part).any():
            keep[part] = 1
    ys, xs = np.nonzero(keep)
    if len(xs) == 0:
        # GICONS 5 and 6, the settings' anchor, has no dark outline at all.
        ys, xs = np.nonzero(a)
    if len(xs) == 0:
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def layers(icon_id, read=master):
    """The icon's masters a layer at a time, the hindmost first (icon_render.py's "layer"); read gives a
    master by its name, for the sheets of another folder."""
    n = 0
    while (img := read("%s_L%d" % (icon_id, n))) is not None:
        yield img
        n += 1


def fit(img, w, h, stretch=False, of=None):
    """The master cropped to its alpha and scaled (premultiplied, by area) into w x h; straight BGR
    and alpha as floats 0-1. A layer is cropped as the whole master (of) it belongs to is."""
    a = (img if of is None else of)[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    m = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    mh, mw = m.shape[:2]
    if stretch:
        nw, nh = w, h
    else:
        s = min(w / mw, h / mh)
        nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3:4]
    rgb = np.clip(np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = grey[:, :, None] + (rgb - grey[:, :, None]) * SATURATION
    return np.clip(rgb, 0, 1), a[:, :, 0]


def over(bc, ba, fc, fa):
    a = fa + ba * (1 - fa)
    c = (fc * fa[:, :, None] + bc * (ba * (1 - fa))[:, :, None]) / np.maximum(a, 1e-6)[:, :, None]
    return c, a


def brighten(rgb):
    """The original's lit frames against their plain ones (its palette a step or two up the ramp:
    99653c to d2b269, 79441c to 99653c): the value about 1.35 times, softly capped, a little less
    saturation, and the browns and oranges turned towards gold."""
    knee = 0.6
    hsv = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_BGR2HSV)
    h, sat, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    v = np.where(v <= knee, v * GAIN_LIT, knee * GAIN_LIT + (v - knee) * (1 - knee * GAIN_LIT) / (1 - knee))
    sat = sat * 0.95
    w = np.clip((h - 5) / 15, 0, 1) * np.clip((75 - h) / 20, 0, 1)
    h = h + (48 - h) * 0.45 * w
    return np.clip(cv2.cvtColor(np.dstack([h, sat, v]).astype(np.float32), cv2.COLOR_HSV2BGR), 0, 1)


def compose(rgb, a, size, at, lit, outline=True, shadow_step=STEP, line_w=LINE_W, parts=()):
    """One frame (size w, h) with the object at `at` (its top left): the shadow, the line and the
    object, back to front (no shadow with shadow_step 0). parts, the object's layers (colour, alpha),
    are laid over it one by one, each but the first with a line of its own on those behind it."""
    w, h = size
    obj = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    x0, y0 = at
    oh, ow = a.shape
    obj[y0:y0 + oh, x0:x0 + ow] = a
    col[y0:y0 + oh, x0:x0 + ow] = brighten(rgb) if lit else rgb
    if not outline:
        return np.dstack([col, obj])
    inside = (obj >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(obj, np.clip(line_w + 0.5 - d, 0, 1))
    m = np.float32([[1, 0, shadow_step], [0, 1, shadow_step]])
    shadow = cv2.warpAffine(shape, m, (w, h)) if shadow_step else np.zeros_like(shape)
    out_c = np.zeros((h, w, 3), np.float32) + (SHADOW_LIT if lit else SHADOW) / 255
    out_a = shadow
    out_c, out_a = over(out_c, out_a, np.zeros_like(col) + LINE / 255, shape)
    out_c, out_a = over(out_c, out_a, col, obj)
    for k, (part_rgb, part_a) in enumerate(parts):
        own = np.zeros((h, w), np.float32)
        own[y0:y0 + oh, x0:x0 + ow] = part_a
        col[y0:y0 + oh, x0:x0 + ow] = brighten(part_rgb) if lit else part_rgb
        if k:
            d_own = cv2.distanceTransform(1 - (own >= 0.3).astype(np.uint8), cv2.DIST_L2, 5)
            out_c, out_a = over(out_c, out_a, np.zeros_like(col) + LINE / 255, np.clip(line_w + 0.5 - d_own, 0, 1) * shape)
        out_c, out_a = over(out_c, out_a, col, own)
    if lit and line_w >= WARM_W:
        # The overhaul's lit mark: a thin warm line along the object's edge, inside the dark one.
        d_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        warm = np.clip(WARM_W + 0.5 - d_in, 0, 1) * obj
        out_c, out_a = over(out_c, out_a, np.zeros_like(col) + WARM / 255, warm)
    return np.dstack([out_c, out_a])


def icon_frame(icon_id, orig_frame, lit, stretch):
    """The new frame at 4x for one original frame, or None without a master."""
    img = master(icon_id)
    box = picture_box(orig_frame)
    if img is None or box is None:
        return None
    fh, fw = orig_frame.shape[:2]
    x0, y0, x1, y1 = [v * X for v in box]
    line_w = ICONS[icon_id].get("line", LINE_W)
    pad = int(math.ceil(line_w))
    iw, ih = x1 - x0 - 2 * pad - STEP, y1 - y0 - 2 * pad - STEP
    rgb, a = fit(img, iw, ih, stretch)
    gain = ICONS[icon_id].get("gain", 1.0)
    rgb = np.clip(rgb * gain, 0, 1)
    parts = [(np.clip(c * gain, 0, 1), pa) for c, pa in (fit(own, iw, ih, stretch, img) for own in layers(icon_id))]
    oh, ow = a.shape
    at = (x0 + pad + (iw - ow) // 2, y0 + pad + (ih - oh) // 2)
    out = compose(rgb, a, (fw * X, fh * X), at, lit, line_w=line_w, parts=parts)
    if "gleams" in ICONS[icon_id]:
        # Light on clear glass: laid on without a line of its own.
        light, own = fit(master(ICONS[icon_id]["gleams"]), iw, ih, stretch, img)
        gc, ga = np.zeros((fh * X, fw * X, 3), np.float32), np.zeros((fh * X, fw * X), np.float32)
        gc[at[1]:at[1] + oh, at[0]:at[0] + ow], ga[at[1]:at[1] + oh, at[0]:at[0] + ow] = light, own
        out = np.dstack(over(out[:, :, :3], out[:, :, 3], gc, ga))
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def to_bgra(img):
    return img if img.shape[2] == 4 else np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])


def make_sheet(sheet):
    """The plain sheet and, with "lit", its lit twin; returns {file: (original, new)}."""
    fw, fh = sheet["frame"]
    cols = sheet["columns"]
    stretch_ids = SPEC.get("stretch", [])
    made = {}
    files = [(sheet["file"], False)] + ([(sheet["lit"], True)] if "lit" in sheet else [])
    for name, lit_sheet in files:
        orig = to_bgra(cv2.imread(os.path.join(ROOT, "assets/ui", name), cv2.IMREAD_UNCHANGED))
        new = np.zeros((orig.shape[0] * X, orig.shape[1] * X, 4), np.uint8)
        for i, icon_id in enumerate(sheet.get("frames", [])):
            if icon_id is None:
                continue
            r, c = divmod(i, cols)
            fr = orig[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw]
            lit = lit_sheet or i in sheet.get("lit_frames", [])
            stretch = sheet.get("stretch", False) or any(icon_id.startswith(p) for p in stretch_ids)
            f = icon_frame(icon_id, fr, lit, stretch)
            if f is not None:
                new[r * fh * X:(r + 1) * fh * X, c * fw * X:(c + 1) * fw * X] = f
        made[name] = (orig, new)
    return made


def make_wheel(sheet):
    """GANIM's ten turns of the wheel from the masters, which keep one frame (54 units on 432 px).
    The original wheel has no line; it gets the icons' dark line, thinner (its own wood is dark), without
    the shadow (its handles reach the frame's edge)."""
    fw, fh = sheet["frame"]
    orig = to_bgra(cv2.imread(os.path.join(ROOT, "assets/ui", sheet["file"]), cv2.IMREAD_UNCHANGED))
    new = np.zeros((orig.shape[0] * X, orig.shape[1] * X, 4), np.uint8)
    for k in range(sheet["columns"]):
        img = master("%s_%d" % (sheet["turns"], k))
        if img is None:
            continue
        m = img.astype(np.float32) / 255
        m[:, :, :3] *= m[:, :, 3:4]
        m = cv2.resize(m, (fw * X, fh * X), interpolation=cv2.INTER_AREA)
        a = m[:, :, 3:4]
        rgb = np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0)
        out = compose(rgb, a[:, :, 0], (fw * X, fh * X), (0, 0), False, shadow_step=0, line_w=1.8)
        new[:, k * fw * X:(k + 1) * fw * X] = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
    return {sheet["file"]: (orig, new)}


# The ring's colour by its angle (degrees clockwise from the top), as the original's frame 70 has it:
# yellow to 135, orange to 250, then dark red and red; under the mouse the orange goes yellow.
RING_PLAIN = [(0, "fff43c"), (120, "ffe214"), (160, "ffa400"), (235, "ff8a00"), (268, "d24400"), (300, "e81a0a"),
              (360, "e00808")]
RING_LIT = [(0, "fffa78"), (200, "ffec3c"), (240, "ffc020"), (268, "e85a14"), (300, "ff3a2a"), (360, "ff3434")]
RING_EDGE = {False: "5a4628", True: "7a6640"}
RING_R, RING_HALF = 51.6, 4.6          # the tube's middle and half width at 4x (the original's 12.9 and ~1.2)


def ring_colour(stops, ang):
    hexes = [s[1] for s in stops]
    xs = [s[0] for s in stops]
    cols = np.array([[int(h[i:i + 2], 16) for i in (4, 2, 0)] for h in hexes], np.float32) / 255  # BGR
    out = np.zeros(ang.shape + (3,), np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(ang, xs, cols[:, ch])
    return out


def ring_frame(f, lit, n=54 * X, frames=71):
    """Frame f of the ring: a faceted tube on the wheel's rim, its dark edge and its light from the
    upper right, filled clockwise from the top to f / 70 of the circle."""
    if f == 0:
        return np.zeros((n, n, 4), np.uint8)
    c = n / 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) + 0.5
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy)
    ang = (np.degrees(np.arctan2(dx, -dy)) + 360) % 360
    end = 360.0 * f / (frames - 1)
    k = r * math.pi / 180
    if f == frames - 1:
        cover = np.ones_like(r)
    else:
        cover = np.clip(np.minimum(ang, end - ang) * k + 0.5, 0, 1)
    t = (r - RING_R) / RING_HALF
    # Four flat facets across the tube (the low-poly look), lit from the upper right.
    tq = np.clip(np.floor((t + 1) * 2) / 2 - 0.75, -0.75, 0.75)
    nz = np.sqrt(np.clip(1 - tq * tq, 0, 1))
    ux, uy = dx / np.maximum(r, 1e-3), dy / np.maximum(r, 1e-3)
    nx, ny = tq * ux, tq * uy
    L = np.array([0.45, -0.55, 0.7]); L /= np.linalg.norm(L)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    base = ring_colour(RING_LIT if lit else RING_PLAIN, ang)
    col = base * (0.55 + 0.55 * lam[..., None])
    spec = np.clip((lam - 0.9) / 0.1, 0, 1) ** 2 * 0.5
    col = col + (1 - col) * spec[..., None]
    core = np.clip(RING_HALF + 0.5 - np.abs(r - RING_R), 0, 1)
    edge_w = 1.8
    shape = np.clip(RING_HALF + edge_w + 0.5 - np.abs(r - RING_R), 0, 1)
    h = RING_EDGE[lit]
    edge = np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255
    out_c, out_a = over(np.zeros((n, n, 3), np.float32) + edge, shape * cover, np.clip(col, 0, 1), core * cover)
    return np.clip(np.dstack([out_c, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def make_ring(sheet):
    fw, fh = sheet["frame"]
    orig = to_bgra(cv2.imread(os.path.join(ROOT, "assets/ui", sheet["file"]), cv2.IMREAD_UNCHANGED))
    cols = sheet["columns"]
    new = np.zeros((fh * X * 2, fw * X * cols, 4), np.uint8)
    for lit in (0, 1):
        for f in range(cols):
            new[lit * fh * X:(lit + 1) * fh * X, f * fw * X:(f + 1) * fw * X] = ring_frame(f, bool(lit), fw * X, cols)
    return {sheet["file"]: (orig, new)}


def on_paper(img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    bg = np.zeros(img.shape[:2] + (3,), np.float32) + PARCHMENT
    return (img[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)


def compare(made):
    """Per sheet, its name, the original at 4x and the new one under it; the ring as frames 0, 10,
    ..., 70 of both rows, and over the wheel's first frame."""
    blocks = []
    width = 0
    for name, (orig, new) in made.items():
        o4 = cv2.resize(orig, (new.shape[1], new.shape[0]), interpolation=cv2.INTER_NEAREST)
        if name == "wheel_ring.png":
            fw = 54 * X
            sel = list(range(0, 71, 10)) + [70]
            pick = lambda img: np.vstack([np.hstack([img[r * fw:(r + 1) * fw, f * fw:(f + 1) * fw] for f in sel]) for r in (0, 1)])
            o4, new = pick(o4), pick(new)
            wheel_new = made.get("wheel.png", (None, None))[1]
            if wheel_new is not None:
                wheel_old = cv2.resize(made["wheel.png"][0], (wheel_new.shape[1], wheel_new.shape[0]), interpolation=cv2.INTER_NEAREST)
                for img, w in ((o4, wheel_old), (new, wheel_new)):
                    under = w[:, :fw].astype(np.float32)
                    for r in (0, 1):
                        for j in range(len(sel)):
                            cell = img[r * fw:(r + 1) * fw, j * fw:(j + 1) * fw].astype(np.float32)
                            a = cell[:, :, 3:4] / 255
                            rgb = cell[:, :, :3] * a + under[:, :, :3] * (1 - a)
                            al = np.maximum(cell[:, :, 3:4], under[:, :, 3:4])
                            img[r * fw:(r + 1) * fw, j * fw:(j + 1) * fw] = np.dstack([rgb, al]).astype(np.uint8)
        pair = np.vstack([on_paper(o4), np.zeros((6, new.shape[1], 3), np.uint8) + 90, on_paper(new)])
        head = np.zeros((26, pair.shape[1], 3), np.uint8) + np.uint8(PARCHMENT)
        cv2.putText(head, name + "  (original 4x above, new below)", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 40, 60), 1,
                    cv2.LINE_AA)
        blocks.append(np.vstack([head, pair]))
        width = max(width, pair.shape[1])
    # Wide sheets wrap so the picture stays readable.
    rows = []
    for b in blocks:
        if b.shape[1] > 1600:
            parts = [b[:, i:i + 1600] for i in range(0, b.shape[1], 1600)]
            rows += parts
        else:
            rows.append(b)
    W = max(r.shape[1] for r in rows)
    rows = [cv2.copyMakeBorder(r, 0, 12, 0, W - r.shape[1], cv2.BORDER_CONSTANT, value=PARCHMENT) for r in rows]
    os.makedirs(os.path.join(ROOT, ".shots"), exist_ok=True)
    cv2.imwrite(os.path.join(ROOT, ".shots/icons_commands_compare.png"), np.vstack(rows))


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    made = {}
    for sheet in SPEC["sheets"]:
        if sheet.get("ring"):
            made.update(make_ring(sheet))
        elif "turns" in sheet:
            made.update(make_wheel(sheet))
        else:
            made.update(make_sheet(sheet))
    out_dir = os.path.join(ROOT, "assets/ui/ny/x4")
    os.makedirs(out_dir, exist_ok=True)
    for name, (orig, new) in made.items():
        cv2.imwrite(os.path.join(out_dir, name), new, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    compare(made)
    print("sheets written:", ", ".join(made))


if __name__ == "__main__":
    main()
