"""The small ships' pictures (small_view.py) laid into the originals' sheets for "Grafikk: ny", at four times their pixels:

    assets/battle/ny/x4/result_ships.png                GSHIPS, 23 frames of 70 x 48, plain over lit
    assets/transfer/ny/x4/tships.png, tships_lit.png    TSHIPS, 12 frames of 50 x 40
    assets/map/ny/x4/view_ships.png, view_ships_lit.png PSHIPS chunks 2 and 3, the five hulls with the bow to the right
    assets/map/ny/x4/view_far_ships.png                 PSHIPS chunk 0, frame 4 - hull, the bow to the left

    PYTHON -I tools/comfyui/small_ships/small_sheets.py [render [WHAT ...]]

render first renders the pictures (all, or those given: a hull, wreck, whirlpool), about three minutes for all.

- GSHIPS' frames are the pictures as they are: they were built on its pixels. 0-9 have the bow to the left, each hull
  (fluyt, corvette, brig, frigate, galleon) under sail and bare, 12-21 to the right, 10 and 11 are the wreck, 22 the
  whirlpool. The original's bare brig stands two pixels aft of the one under sail, and so does this.
- TSHIPS and PSHIPS are the same drawings smaller in the original too: a hull's picture is taken down until it fills the
  box the original's fills, and stands on its row. TSHIPS' have foam along the waterline (Style.tships_frame has the order:
  the hulls with the bow to the right, to the left, and the wreck). The view's lie in the water, with a reflection, foam and
  a wake (afloat), in cells with room round them for those: FleetView.SHIP_NY and FAR_SHIP_NY say where the cells lie.
- No dark line round any (the owner's wish, 2026-12-28), and no shadow. A lit frame is brighter, in a soft warm glow.

Writes .shots/small/<sheet>.png, the original at 4x over the new one. PYTHON is ~/Developer/ComfyUI/.venv/bin/python.
"""
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
RENDER = os.path.join(HERE, "render")
X = 4
HULLS = ["fluyt", "corvette", "brig", "frigate", "galleon"]
VIEW_HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]        # PSHIPS' order
GSHIPS = (70, 48)
# The view's cells about the original's (x, y, w, h in its pixels): FleetView.SHIP_NY and FAR_SHIP_NY.
NEAR_CELL = (-5, -3, 44, 28)
FAR_CELL = (-3, -2, 27, 17)
# BGR: the glow round a lit ship, the sea's shade a reflection sinks into, and foam.
WARM = np.float32([0x80, 0xdc, 0xff]) / 255
SEA = np.float32([0x86, 0x7a, 0x30]) / 255
FOAM = np.float32([0xf0, 0xf2, 0xe4]) / 255


# --- Pictures: premultiplied colour and cover, floats --------------------------------------------------

def original(path):
    img = cv2.imread(os.path.join(ROOT, path), cv2.IMREAD_UNCHANGED)
    if img.shape[2] == 3:
        img = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    return img


def box_of(cover):
    ys, xs = np.nonzero(cover)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def picture(name):
    img = cv2.imread(os.path.join(RENDER, name + ".png"), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit("no picture %s (run with render)" % name)
    img = img.astype(np.float32) / 255
    img[..., :3] *= img[..., 3:]
    return img


def taken_down(img, w, h):
    """Smaller, and a little sharper for it."""
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    soft = cv2.GaussianBlur(img, (0, 0), 0.8)
    out = np.clip(img + 0.45 * (img - soft), 0, 1)
    out[..., :3] = np.minimum(out[..., :3], out[..., 3:])
    return out


def over(under, img):
    return img + under * (1 - img[..., 3:])


def lit(img):
    """Brighter, as the original's lit frames are a step up its colours, with a warm glow behind."""
    a = img[..., 3]
    hsv = cv2.cvtColor(img[..., :3] / np.maximum(a, 1e-4)[..., None], cv2.COLOR_BGR2HSV)
    hsv[..., 2] = 1 - (1 - np.clip(hsv[..., 2], 0, 1)) ** 1.85
    hsv[..., 1] *= 0.93
    bright = np.dstack([cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR) * a[..., None], a])
    glow = np.clip(cv2.GaussianBlur(a, (0, 0), 3.5) * 1.5, 0, 0.8)
    return over(np.dstack([WARM * glow[..., None], glow]), bright)


def to8(img):
    a = img[..., 3:]
    return np.clip(np.dstack([img[..., :3] / np.maximum(a, 1e-4), a]) * 255 + 0.5, 0, 255).astype(np.uint8)


# --- GSHIPS --------------------------------------------------------------------------------------------

def result_ships():
    names = []
    for way in "lr":
        for hull in HULLS:
            names += ["%s_%s" % (hull, way), "%s_%s_bare" % (hull, way)]
        if way == "l":
            names += ["wreck_l", "wreck_r"]
    names.append("whirlpool")
    w, h = GSHIPS[0] * X, GSHIPS[1] * X
    rows = [[], []]
    for name in names:
        img = taken_down(picture(name), w, h)
        shift = {"brig_l_bare": 2 * X, "brig_r_bare": -2 * X}.get(name, 0)
        if shift:
            img = cv2.warpAffine(img, np.float32([[1, 0, shift], [0, 1, 0]]), (w, h))
        rows[0].append(to8(img))
        rows[1].append(to8(lit(img)))
    return np.vstack([np.hstack(r) for r in rows])


# --- The same smaller ------------------------------------------------------------------------------------

def small(name, box, size):
    """A picture with its own box brought to the original's (in its pixels) in a clear cell of `size`, as long as that is and
    standing on its foot."""
    img = picture(name)
    x0, y0, x1, y1 = box_of(img[..., 3] > 0.3)
    img = img[y0:y1, x0:x1]
    # A masthead or a pennant may stand a little over the original's, not over the frame.
    s = min((box[2] - box[0]) * X / img.shape[1], box[3] * X / img.shape[0])
    w, h = max(1, round(img.shape[1] * s)), max(1, round(img.shape[0] * s))
    out = np.zeros((size[1] * X, size[0] * X, 4), np.float32)
    left, top = round((box[0] + box[2]) / 2 * X - w / 2), box[3] * X - h
    left = min(max(left, 0), size[0] * X - w)
    out[top:top + h, left:left + w] = taken_down(img, w, h)
    return out


def transfer_ships():
    names = ["%s_%s" % (hull, way) for way in "rl" for hull in HULLS] + ["wreck_l", "wreck_r"]
    frames = original("assets/transfer/tships.png")
    out = ([], [])
    for i, name in enumerate(names):
        cell = frames[:, i * 50:(i + 1) * 50]
        img = small(name, box_of(cell[..., 3] > 0), (50, 40))
        foam = None if name.startswith("wreck") else foam_along(img, sum(name.encode()))
        for sheet, one in zip(out, (img, lit(img))):
            sheet.append(to8(one if foam is None else over(one, foam)))
    return [np.hstack(s) for s in out]


def foam_along(img, seed):
    """A thin broken line of foam where the hull meets the water: along its lower edge, from the stern to where the edge leaves
    the water under the bow."""
    h, w = img.shape[:2]
    solid = img[..., 3] > 0.78
    cols = np.nonzero(solid.any(0))[0]
    low = np.array([np.nonzero(solid[:, c])[0].max() for c in cols], np.float32)
    middle = len(low) // 4
    keel = middle + int(np.argmax(low[middle:-middle]))
    first = last = keel
    while first > 0 and abs(low[first - 1] - low[first]) < 2.5 and low[first - 1] > low[keel] - 20:
        first -= 1
    while last < len(cols) - 1 and abs(low[last + 1] - low[last]) < 2.5 and low[last + 1] > low[keel] - 20:
        last += 1
    edge = cv2.GaussianBlur(low[first:last + 1][None], (9, 1), 0)[0]
    rng = np.random.default_rng(seed)
    knots = np.arange(-2, len(edge) + 6, 7)
    ys = np.interp(knots, np.arange(len(edge)), edge)
    top = [(cols[first] + x, y - 0.8 + rng.uniform(-0.5, 0.5)) for x, y in zip(knots, ys)]
    thick = np.clip(np.minimum(np.arange(len(top)), np.arange(len(top))[::-1]) / 2.0, 0, 1)
    under = [(x, y + (1.9 + rng.uniform(0, 1.6)) * k) for (x, y), k in zip(top, thick)]
    return white([top + under[::-1]], (h, w), 0.85)


def white(shapes, size, much):
    """Foam in the given outlines."""
    h, w = size
    big = np.zeros((h * 4, w * 4), np.uint8)
    for shape in shapes:
        cv2.fillPoly(big, [np.int32(np.array(shape) * 4)], 255, cv2.LINE_AA)
    a = cv2.resize(big.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA) * much
    return np.dstack([FOAM * a[..., None], a])


# --- The cards' view -------------------------------------------------------------------------------------

def view_ships(path, frame, cell, name_of, seed, bright=False):
    frames = original(path)
    fw, _ = frame
    cx, cy, cw, ch = cell
    out = []
    for i in range(frames.shape[1] // fw):
        x0, y0, x1, y1 = box_of(frames[:, i * fw:(i + 1) * fw, 3] > 0)
        # The waterline a quarter of a pixel over the original's lowest row's foot.
        img = small(name_of(i), (x0 - cx, y0 - cy, x1 - cx, y1 - cy), (cw, ch))
        img = cv2.warpAffine(img, np.float32([[1, 0, 0], [0, 1, -1]]), (cw * X, ch * X))
        out.append(to8(afloat(img, (y1 - cy) * X - 1, bright, 2 * i + seed)))
    return np.hstack(out)


def afloat(img, water, bright, grain):
    """A ship on the sea in a clear cell: its reflection, the ship, the foam along its waterline and the wake it draws. water is
    the waterline's row, grain the foam's seed: odd for a ship with the bow to the left."""
    h, w = img.shape[:2]
    # The reflection: the ship upside down under its waterline, squeezed, dimmed and broken by the ripples.
    rows = np.arange(h - water, dtype=np.float32)
    mx = np.arange(w, dtype=np.float32)[None, :] + (1.2 * np.sin(rows * 2.1 + grain))[:, None].astype(np.float32)
    my = np.repeat((water - 1 - rows * 4.0)[:, None], w, axis=1).astype(np.float32)
    seen = cv2.remap(img, mx.astype(np.float32), my, cv2.INTER_LINEAR) * np.linspace(0.6, 0.0, h - water, dtype=np.float32)[:, None, None]
    seen[..., :3] = seen[..., :3] * 0.45 + SEA * 0.55 * seen[..., 3:]
    under = np.zeros_like(img)
    under[water:] = seen
    out = over(under, lit(img) if bright else img)
    # The foam: a thin broken line along the hull, higher at the bow, and a wake astern of it.
    hull = np.nonzero(img[water - 3, :, 3] > 0.5)[0]
    bow, aft, way = (hull.min(), hull.max(), -1) if grain % 2 else (hull.max(), hull.min(), 1)
    rng = np.random.default_rng(grain)
    line = [(aft + (bow + 2 * way - aft) * k, water - 0.5 + rng.uniform(-0.3, 0.7) - 2.2 * max(0, k - 0.86) / 0.14) for k in np.linspace(0, 1, 13)]
    shapes = [line + [(x, y + 1.6 + rng.uniform(0, 1.1)) for x, y in line][::-1]]
    long = 0.32 * (hull.max() - hull.min())
    wake = []
    for drop, share in ((0.4, 1.0), (2.8, 0.6)):
        x, y = aft - 0.5 * way, water + drop
        wake.append([(x + 6 * way, y - 0.2), (x - long * share * way, y + 1.0), (x + 6 * way, y + 1.5)])
    return over(over(out, white(shapes, (h, w), 0.9)), white(wake, (h, w), 0.74))


# --- All of them -----------------------------------------------------------------------------------------

def compare(path, new):
    orig = original(path)
    big = cv2.resize(orig, None, fx=X, fy=X, interpolation=cv2.INTER_NEAREST)
    wide = max(big.shape[1], new.shape[1])
    rows = []
    for img in (big, new):
        a = img[..., 3:].astype(np.float32) / 255
        on = (img[..., :3] * a + np.float32([150, 104, 52]) * (1 - a)).astype(np.uint8)
        rows.append(cv2.copyMakeBorder(on, 0, 8, 0, wide - img.shape[1], cv2.BORDER_CONSTANT))
    os.makedirs(os.path.join(ROOT, ".shots/small"), exist_ok=True)
    cv2.imwrite(os.path.join(ROOT, ".shots/small", os.path.basename(path)), np.vstack(rows))


def main():
    if sys.argv[1:2] == ["render"]:
        what = ["what=" + ",".join(sys.argv[2:])] if sys.argv[2:] else []
        subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "small_view.py"), "--", RENDER, "samples=96", *what], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    plain, marked = transfer_ships()
    near, far = lambda i: VIEW_HULLS[i] + "_r", lambda i: VIEW_HULLS[4 - i] + "_l"  # noqa: E731
    made = {
        "assets/battle/result_ships.png": result_ships(),
        "assets/transfer/tships.png": plain,
        "assets/transfer/tships_lit.png": marked,
        "assets/map/view_ships.png": view_ships("assets/map/view_ships.png", (34, 22), NEAR_CELL, near, 0),
        "assets/map/view_ships_lit.png": view_ships("assets/map/view_ships.png", (34, 22), NEAR_CELL, near, 0, True),
        "assets/map/view_far_ships.png": view_ships("assets/map/view_far_ships.png", (21, 13), FAR_CELL, far, 1),
    }
    for path, img in made.items():
        folder, name = os.path.split(path)
        cv2.imwrite(os.path.join(ROOT, folder, "ny/x4", name), img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        compare(path, img)
        print("SHEET", name, img.shape[1], "x", img.shape[0])


if __name__ == "__main__":
    main()
