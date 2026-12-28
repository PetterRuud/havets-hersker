"""The mission letter's pictures for Grafikk: ny laid into their sheet: the painted ones (missions_paint.py) and
missions_render.py's renders (render/mission_<n>.png), 960 x 576 each, in GMPICS' order, seven to a row, as
assets/map/ny/x4/mission_pictures.jpg (6720 x 1728, four times the original's 1680 x 432; a picture
throughout, so a JPEG, as the battle box's events.jpg). Style.art finds it beside the original
(assets/map/mission_pictures.png) and draws it at the original's size, so the board's
Style.sheet_region(..., 7) regions of 240 x 144 land on the same pictures.

    PYTHON -I tools/comfyui/missions_ny/missions_sheet.py [render [N ...]]

render first renders the pictures that are not painted (all, or the numbers given) in one Blender run. Writes
.shots/missions_ny/compare.jpg: each original (at twice its size) above the new one, seven to a row.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import missions_paint  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
RENDER = os.path.join(HERE, "render")
ORIGINAL = os.path.join(ROOT, "assets/map/mission_pictures.png")
SHEET = os.path.join(ROOT, "assets/map/ny/x4/mission_pictures.jpg")
FRAME = (240, 144)
COLUMNS = 7
COUNT = 21
X = 4


def render(numbers):
    t = time.time()
    # The treasure room (12) hangs picture 3 as one of its paintings.
    os.makedirs(RENDER, exist_ok=True)
    cv2.imwrite(os.path.join(RENDER, "mission_3.png"), missions_paint.picture("3"))
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "missions_render.py"), "--", RENDER] + list(numbers), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("rendered in %.0f s" % (time.time() - t))


def picture(n):
    if str(n) in missions_paint.PICTURES:
        return missions_paint.picture(str(n))
    f = os.path.join(RENDER, "mission_%d.png" % n)
    if not os.path.exists(f):
        return None
    img = cv2.imread(f)
    w, h = FRAME[0] * X, FRAME[1] * X
    if img.shape[:2] != (h, w):
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    return img


def sheet():
    w, h = FRAME[0] * X, FRAME[1] * X
    rows = (COUNT + COLUMNS - 1) // COLUMNS
    out = np.zeros((rows * h, COLUMNS * w, 3), np.uint8)
    missing = []
    for n in range(1, COUNT + 1):
        img = picture(n)
        if img is None:
            missing.append(n)
            continue
        k = n - 1
        out[(k // COLUMNS) * h:(k // COLUMNS + 1) * h, (k % COLUMNS) * w:(k % COLUMNS + 1) * w] = img
    if missing:
        sys.exit("missing renders: %s (run with render)" % missing)
    os.makedirs(os.path.dirname(SHEET), exist_ok=True)
    cv2.imwrite(SHEET, out, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("mission_pictures.jpg", out.shape[1], "x", out.shape[0])
    return out


def compare(new):
    """Each original at 2x above the new one (taken down to 2x), seven pairs to a row."""
    orig = cv2.imread(ORIGINAL)
    w, h = FRAME[0] * 2, FRAME[1] * 2
    pairs = []
    for k in range(COUNT):
        r, c = k // COLUMNS, k % COLUMNS
        o = orig[r * FRAME[1]:(r + 1) * FRAME[1], c * FRAME[0]:(c + 1) * FRAME[0]]
        o = cv2.resize(o, (w, h), interpolation=cv2.INTER_NEAREST)
        n = new[r * FRAME[1] * X:(r + 1) * FRAME[1] * X, c * FRAME[0] * X:(c + 1) * FRAME[0] * X]
        n = cv2.resize(n, (w, h), interpolation=cv2.INTER_AREA)
        head = np.zeros((22, w, 3), np.uint8) + 230
        cv2.putText(head, "%d" % (k + 1), (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (30, 30, 30), 1, cv2.LINE_AA)
        pair = np.vstack([head, o, np.zeros((4, w, 3), np.uint8) + 30, n])
        pairs.append(cv2.copyMakeBorder(pair, 0, 8, 0, 8, cv2.BORDER_CONSTANT, value=(230, 230, 230)))
    rows = [np.hstack(pairs[i:i + COLUMNS]) for i in range(0, COUNT, COLUMNS)]
    out_dir = os.path.join(ROOT, ".shots/missions_ny")
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, "compare.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("compare.jpg written")


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    compare(sheet())


if __name__ == "__main__":
    main()
