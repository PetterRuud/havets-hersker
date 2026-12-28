"""The ships and the wind rose of the fleet and port boards' view (FleetView) for Grafikk: ny, from
render_view.py's renders, laid into the originals' layouts at four times their pixels in assets/map/ny/x4/
(Style.art draws them in the originals' place at their size). The coast, the towns, the forts and the
spyglass are view_paint.py's since issue #71.

    view_ships.png      PSHIPS chunk 2, the five hulls broadside, bows right, in their original boxes
    view_ships_lit.png  chunk 3, the same lit (the ship under the mouse)
    view_far_ships.png  chunk 0, frame 4 - hull, bows left
    view_rose.png       PROSE, the wind rose's nine frames

    PYTHON -I make_view_sheets.py [render [MODE ...]]    # render first (all modes or the ones named)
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


def ship_sheet(prefix, orig_name, frame_size, hull_of, lit=False):
    orig = MS.original(orig_name)
    fw, fh = frame_size
    frames = []
    for f in range(orig.shape[1] // fw):
        cell = orig[:, f * fw:(f + 1) * fw]
        x0, y0, x1, y1 = [v * X for v in MS.box_of(cell)]
        pad = 1
        iw, ih = x1 - x0 - 2 * pad, y1 - y0 - 2 * pad
        rgb, a = MS.fit(load("%s_%s.png" % (prefix, HULLS[hull_of(f)])), iw, ih)
        oh, ow = a.shape
        # The waterline on the original's, the ship in the middle of its box.
        at = (x0 + pad + (iw - ow) // 2, y1 - pad - oh)
        frames.append(MS.to8(MS.compose(rgb, a, (fw * X, fh * X), at, lit=lit, shadow=False, line_w=1.2)))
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
    bg = np.zeros((new.shape[0], new.shape[1], 3), np.uint8)
    bg[:] = (150, 104, 52)
    gap = np.full((8, new.shape[1], 3), 30, np.uint8)
    sheet = np.vstack([MS.on(bg, big), gap, MS.on(bg, new)])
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
        ("view_ships.png", ship_sheet("near", "view_ships.png", (34, 22), lambda f: f), None),
        ("view_ships_lit.png", ship_sheet("near", "view_ships_lit.png", (34, 22), lambda f: f, lit=True), None),
        ("view_far_ships.png", ship_sheet("far", "view_far_ships.png", (21, 13), lambda f: 4 - f), None),
        ("view_rose.png", rose(), None),
    ]
    for name, img, orig_name in sheets:
        if args[:1] != ["compare"]:
            cv2.imwrite(os.path.join(OUT, name), img)
        compare(name, img, orig_name)
        print("SHEET", name, img.shape[1], "x", img.shape[0])


if __name__ == "__main__":
    main()
