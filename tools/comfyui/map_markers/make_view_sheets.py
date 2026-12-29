"""The wind rose of the fleet and port boards' view (FleetView) for Grafikk: ny, laid into the original's order at
four times its pixels: assets/map/ny/x4/view_rose.png (PROSE, nine frames), from the renders of render_view.py. The
coast, the towns, the forts and the spyglass are make_view.py's, the view's ships ../small_ships/'s.

    PYTHON -I make_view_sheets.py [render]    # render first
    PYTHON -I make_view_sheets.py compare     # only the comparison

Writes .shots/map_markers/view_rose.png, the original at 4x (nearest) over the new one.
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


def render():
    subprocess.run([MS.BLENDER, "-b", "-P", os.path.join(HERE, "render_view.py"), "--", RENDERS], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def load(name):
    img = cv2.imread(os.path.join(RENDERS, name), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit("no render " + name)
    return img


def rose():
    frames = []
    for f in range(9):
        rgb, a = MS.premul_resize(load("rose_%d.png" % f), 24 * X - 4, 24 * X - 4)
        frames.append(MS.to8(MS.compose(rgb, a, (24 * X, 24 * X), (2, 2), shadow=False, line_w=1.2)))
    return np.hstack(frames)


def compare(name, new):
    orig = MS.original(name)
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
        render()
    img = rose()
    if args[:1] != ["compare"]:
        cv2.imwrite(os.path.join(OUT, "view_rose.png"), img)
    compare("view_rose.png", img)
    print("SHEET view_rose.png", img.shape[1], "x", img.shape[0])


if __name__ == "__main__":
    main()
