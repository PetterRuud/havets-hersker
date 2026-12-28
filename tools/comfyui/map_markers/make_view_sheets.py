"""The ships and the wind rose of the fleet and port boards' view (FleetView) for Grafikk: ny, laid into the
originals' order at four times their pixels in assets/map/ny/x4/. The coast, the towns, the forts and the
spyglass are view_paint.py's since issue #71.

    view_ships.png      PSHIPS chunk 2, the five hulls broadside, bows right
    view_ships_lit.png  chunk 3, the same lit (the ship under the mouse)
    view_far_ships.png  chunk 0, frame 4 - hull, bows left
    view_rose.png       PROSE, the wind rose's nine frames

The ships have no dark line round them (the owner's wish, 2026-12-28). Each fills its original's box and stands on its
waterline, in a cell with room round it for its reflection, its foam, its wake and a lit one's glow: FleetView.SHIP_NY
and FAR_SHIP_NY say where the cells lie.

    PYTHON -I make_view_sheets.py [render [MODE ...]]    # render first (ships, rose, or both)
    PYTHON -I make_view_sheets.py compare     # only the comparison

Writes .shots/map_markers/<sheet>.png, the original at 4x (nearest) over the new one.
"""
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_sheets as MS  # noqa: E402

RENDERS = os.path.join(HERE, "out", "view")
OUT = MS.OUT
X = 4
# The cells about the original's (x, y, w, h in its pixels): FleetView.SHIP_NY and FAR_SHIP_NY.
NEAR_CELL = (-5, -3, 44, 28)
FAR_CELL = (-3, -2, 27, 17)
SEA = np.float32([0x86, 0x7a, 0x30]) / 255      # the sea's shade a reflection sinks into (BGR)
FOAM = np.float32([0xf0, 0xf2, 0xe4]) / 255
HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]


def render(modes):
    for mode in modes or ("ships", "rose"):
        subprocess.run([MS.BLENDER, "-b", "-P", os.path.join(HERE, "render_view.py"), "--", RENDERS, mode],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def load(name):
    img = cv2.imread(os.path.join(RENDERS, name), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit("no render " + name)
    return img


def afloat(rgb, a, size, at, water, lit, grain):
    """A ship on the sea in a clear cell: its reflection, the ship, the foam along its waterline and the wake it draws;
    lit, brighter in a soft warm glow. water is the waterline's row, grain the foam's seed."""
    w, h = size
    oh, ow = a.shape
    x0, y0 = at
    col, obj = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    col[y0:y0 + oh, x0:x0 + ow] = MS.lift(rgb) if lit else rgb
    obj[y0:y0 + oh, x0:x0 + ow] = a
    out_c, out_a = np.zeros_like(col) + MS.WARM, MS.glow(obj) if lit else np.zeros_like(obj)
    # The reflection: the ship upside down under its waterline, squeezed, dimmed and broken by the ripples.
    rows = h - water
    squeeze = 4.0
    y = water - 1 - np.arange(rows, dtype=np.float32) * squeeze
    ripple = 1.2 * np.sin(np.arange(rows) * 2.1 + grain)
    mx = np.arange(w, dtype=np.float32)[None, :] + ripple[:, None].astype(np.float32)
    my = np.repeat(y[:, None], w, axis=1).astype(np.float32)
    ref_a = cv2.remap(obj, mx.astype(np.float32), my, cv2.INTER_LINEAR)
    ref_c = cv2.remap(col * obj[..., None], mx.astype(np.float32), my, cv2.INTER_LINEAR) / np.maximum(ref_a, 1e-3)[..., None]
    fade = np.linspace(0.6, 0.0, rows, dtype=np.float32)[:, None]
    under_c, under_a = np.zeros_like(col), np.zeros_like(obj)
    under_c[water:], under_a[water:] = ref_c * 0.45 + SEA * 0.55, ref_a * fade
    out_c, out_a = MS.over(out_c, out_a, under_c, under_a)
    out_c, out_a = MS.over(out_c, out_a, col, obj)
    # The foam: a thin broken line along the hull, higher at the bow, and a wake astern of it.
    hull = np.nonzero(obj[water - 3] > 0.5)[0]
    left, right = hull.min(), hull.max()
    if grain % 2:
        bow, aft, way = left, right, -1
    else:
        bow, aft, way = right, left, 1
    rng = np.random.default_rng(grain)
    foam = np.zeros((h * 4, w * 4), np.uint8)
    line = []
    for k in np.linspace(0, 1, 13):
        line.append((aft + (bow + 2 * way - aft) * k, water - 0.5 + rng.uniform(-0.3, 0.7) - 2.2 * max(0, k - 0.86) / 0.14))
    low = [(x, y_ + 1.6 + rng.uniform(0, 1.1)) for x, y_ in line]
    cv2.fillPoly(foam, [np.int32(np.array(line + low[::-1]) * 4)], 255, cv2.LINE_AA)
    long = 0.32 * (right - left)
    for drop, share in ((0.4, 1.0), (2.8, 0.6)):
        x, y_ = aft - 0.5 * way, water + drop
        cv2.fillPoly(foam, [np.int32(np.array([(x + 6 * way, y_ - 0.2), (x - long * share * way, y_ + 1.0), (x + 6 * way, y_ + 1.5)]) * 4)], 210, cv2.LINE_AA)
    foam = cv2.resize(foam.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA) * 0.9
    return MS.to8(np.dstack(MS.over(out_c, out_a, np.zeros_like(col) + FOAM, foam)))


def ship_sheet(prefix, orig_name, frame_size, cell, hull_of, lit=False):
    orig = MS.original(orig_name)
    fw, fh = frame_size
    cx, cy, cw, ch = [v * X for v in cell]
    frames = []
    for f in range(orig.shape[1] // fw):
        x0, y0, x1, y1 = [v * X for v in MS.box_of(orig[:, f * fw:(f + 1) * fw])]
        pad = 1
        rgb, a = MS.fit(load("%s_%s.png" % (prefix, HULLS[hull_of(f)])), x1 - x0 - 2 * pad, y1 - y0 - 2 * pad)
        oh, ow = a.shape
        # The waterline on the original's, the ship in the middle of its box.
        water = y1 - 1 - cy
        at = (int(np.clip((x0 + x1 - ow) // 2 - cx, 3, cw - ow - 3)), water - oh)
        frames.append(afloat(rgb, a, (cw, ch), at, water, lit, 2 * f + (1 if prefix == "far" else 0)))
    return np.hstack(frames)


def rose():
    frames = []
    for f in range(9):
        rgb, a = MS.premul_resize(load("rose_%d.png" % f), 24 * X - 4, 24 * X - 4)
        frames.append(MS.to8(MS.compose(rgb, a, (24 * X, 24 * X), (2, 2), shadow=False, line_w=1.2)))
    return np.hstack(frames)


def compare(name, new, orig_name=None):
    orig = MS.original(orig_name or name)
    big = cv2.resize(orig, (orig.shape[1] * X, orig.shape[0] * X), interpolation=cv2.INTER_NEAREST)
    if big.shape[2] == 3:
        big = np.dstack([big, np.full(big.shape[:2], 255, np.uint8)])
    if new.shape[2] == 3:
        new = np.dstack([new, np.full(new.shape[:2], 255, np.uint8)])
    big = cv2.copyMakeBorder(big, 0, 0, 0, max(0, new.shape[1] - big.shape[1]), cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    new = cv2.copyMakeBorder(new, 0, 0, 0, big.shape[1] - new.shape[1], cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    bg = np.zeros((max(new.shape[0], big.shape[0]), new.shape[1], 3), np.uint8)
    bg[:] = (150, 104, 52)
    gap = np.full((8, new.shape[1], 3), 30, np.uint8)
    sheet = np.vstack([MS.on(bg[:big.shape[0]], big), gap, MS.on(bg[:new.shape[0]], new)])
    if sheet.shape[1] > 2400:
        k = 2400 / sheet.shape[1]
        sheet = cv2.resize(sheet, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    os.makedirs(MS.SHOTS, exist_ok=True)
    cv2.imwrite(os.path.join(MS.SHOTS, os.path.splitext(name)[0] + ".png"), sheet)


def main():
    args = sys.argv[1:]
    if args[:1] == ["render"]:
        render(args[1:])
    sheets = [
        ("view_ships.png", ship_sheet("near", "view_ships.png", (34, 22), NEAR_CELL, lambda f: f), None),
        ("view_ships_lit.png", ship_sheet("near", "view_ships_lit.png", (34, 22), NEAR_CELL, lambda f: f, lit=True), None),
        ("view_far_ships.png", ship_sheet("far", "view_far_ships.png", (21, 13), FAR_CELL, lambda f: 4 - f), None),
        ("view_rose.png", rose(), None),
    ]
    for name, img, orig_name in sheets:
        if args[:1] != ["compare"]:
            cv2.imwrite(os.path.join(OUT, name), img)
        compare(name, img, orig_name)
        print("SHEET", name, img.shape[1], "x", img.shape[0])


if __name__ == "__main__":
    main()
