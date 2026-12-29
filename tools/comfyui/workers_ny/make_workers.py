"""The shipyard's workers for Grafikk: ny: workers_render.py's two figures laid into the original's frames (HICONS, 11 x 22
each, two across) at four times their pixels, assets/harbor/ny/x4/workers.png, which Style.art draws in the original's place.
Each fills the box the original's fills, soles on the frame's lower edge (they stand on the row's bar), with a thin dark
line round it, as the original's has: the brown one would be lost on the brown plank without it.

    PYTHON -I tools/comfyui/workers_ny/make_workers.py [render]

writes .shots/workers/compare.png too, the original beside the new on the plank's brown. PYTHON is
~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
MASTERS = HERE / "render"
SHEET = ROOT / "assets/harbor/ny/x4/workers.png"
ORIGINAL = ROOT / "assets/harbor/workers.png"
SHOTS = ROOT / ".shots/workers"
X, W, H = 4, 11, 22
LINE = np.float32([0x0c, 0x0c, 0x0c]) / 255
LINE_W = 1.6
FINE = 4            # the line is drawn on this many times the sheet's pixels


def frame(k):
    img = cv2.imread(str(MASTERS / ("worker_%d.png" % k)), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    img[..., :3] *= img[..., 3:]
    ys, xs = np.where(img[..., 3] > 0.5)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    w, h, room = W * X * FINE, H * X * FINE, LINE_W * FINE
    # As high as the frame lets it be with its line, the soles down by the lower edge, and a tenth broader at most: the
    # original's stand shoulder to shoulder.
    much = min((w - 2 * room) / img.shape[1], (h - 1.4 * room) / img.shape[0])
    size = (int(min(img.shape[1] * much * 1.1, w - 2 * room)), int(img.shape[0] * much))
    img = cv2.resize(img, size, interpolation=cv2.INTER_AREA)
    big = np.zeros((h, w, 4), np.float32)
    x, y = (w - size[0]) // 2, h - size[1] - int(0.4 * room)
    big[y:y + size[1], x:x + size[0]] = img
    far = cv2.distanceTransform((big[..., 3] < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    line = np.maximum(np.clip(room + 0.5 - far, 0, 1), big[..., 3])
    out = np.dstack([big[..., :3] + LINE * (line - big[..., 3])[..., None], line])
    return cv2.resize(out, (W * X, H * X), interpolation=cv2.INTER_AREA)


def straight(img):
    """Colours no longer multiplied by how solid they are."""
    out = img.copy()
    out[..., :3] = np.where(img[..., 3:] > 1e-3, img[..., :3] / np.maximum(img[..., 3:], 1e-3), 0)
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def main():
    if sys.argv[1:] == ["render"]:
        subprocess.run([BLENDER, "-b", "-P", str(HERE / "workers_render.py"), "--", str(MASTERS)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sheet = straight(np.hstack([frame(0), frame(1)]))
    cv2.imwrite(str(SHEET), sheet)
    was = cv2.imread(str(ORIGINAL), cv2.IMREAD_UNCHANGED)
    SHOTS.mkdir(parents=True, exist_ok=True)
    both = []
    for img, way in ((cv2.resize(was, (sheet.shape[1], sheet.shape[0]), interpolation=cv2.INTER_NEAREST), None), (sheet, None)):
        a = img[..., 3:].astype(np.float32) / 255
        both.append(img[..., :3] * a + np.float32([40, 72, 102]) * (1 - a))
    cv2.imwrite(str(SHOTS / "compare.png"), cv2.resize(np.clip(np.hstack(both), 0, 255).astype(np.uint8), None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC))
    print("written", SHEET.relative_to(ROOT), sheet.shape)


if __name__ == "__main__":
    main()
