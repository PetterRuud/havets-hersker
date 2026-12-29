"""The gull of Grafikk: ny (issue #13), assets/ui/ny/gull.png: one bird far off, as wide as the original's widest (seven
pixels, 0xcdb10), in EIGHT steps of a wing beat from the wings up (the original's flip 0) to the wings down (flip 1).
PixelBirds (src/view/ui/pixel_birds.gd) draws it over the harbor and the boards' view, where, how large and in the
rhythm 1.3's birds fly. The original's are its dark slate (40, 44, 44) all over; so is this one, a little paler on top.

    PYTHON -I tools/comfyui/birds_ny/make_gull.py

Each frame is CELL original pixels (8 x 4), PIXEL times as large, the body's middle in the cell's. The sheet is imported
with mipmaps, as it is drawn at an eighth of its size and less. Writes .shots/birds/gull.png too, enlarged on a sky.
PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SHEET = ROOT / "assets/ui/ny/gull.png"
EIGHT, CELL, PIXEL, FINE = 8, (8, 4), 12, 8
DARK, PALE = np.float32([44, 44, 40]), np.float32([70, 66, 58])      # B, G, R
# The wrist and the tip of the right wing from the body's middle, in the original's pixels (y down): up and down.
UP, DOWN = ((1.55, -1.0), (3.4, -1.3)), ((1.7, -0.62), (3.4, 0.5))


def curve(points, n=24):
    """A smooth line through three points."""
    a, b, c = [np.float32(p) for p in points]
    mid = 2 * b - (a + c) / 2
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * mid + t * t * c


def frame(k):
    s = PIXEL * FINE
    w, h = CELL[0] * s, CELL[1] * s
    t = k / (EIGHT - 1)
    wrist, tip = [np.float32(u) * (1 - t) + np.float32(d) * t for u, d in zip(UP, DOWN)]
    shape, light = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    place = lambda p: np.int32(np.round((np.float32(p) + np.float32(CELL) / 2) * s))  # noqa: E731
    for side in (-1, 1):
        front = curve(((0.0, -0.12), wrist, tip))
        far = np.linspace(0, 1, len(front))
        thick = 0.78 * (1 - far) ** 0.6 + 0.05
        back = front + np.stack([-0.12 * np.ones_like(far), thick], 1)
        flip = np.float32([side, 1])
        cv2.fillPoly(shape, [place(np.vstack([front, back[::-1]]) * flip)], 255)
        cv2.fillPoly(light, [place(np.vstack([front, (front + (back - front) * 0.4)[::-1]]) * flip)], 255)
    middle = place((0, 0.14))
    cv2.ellipse(shape, tuple(int(v) for v in middle), (int(0.5 * s), int(0.33 * s)), 0, 0, 360, 255, -1)
    size = (CELL[0] * PIXEL, CELL[1] * PIXEL)
    a = cv2.resize(shape, size, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    top = cv2.resize(light, size, interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    return np.dstack([DARK * (1 - top) + PALE * top, a * 255])


def main():
    img = np.clip(np.hstack([frame(k) for k in range(EIGHT)]) + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(str(SHEET), img)
    a = img[..., 3:].astype(np.float32) / 255
    shot = np.clip(img[..., :3] * a + np.float32([196, 168, 140]) * (1 - a), 0, 255).astype(np.uint8)
    out = ROOT / ".shots/birds"
    out.mkdir(parents=True, exist_ok=True)
    rows = np.vstack([shot[:, :img.shape[1] // 2], shot[:, img.shape[1] // 2:]])
    cv2.imwrite(str(out / "gull.png"), cv2.resize(rows, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
    print("written", SHEET.relative_to(ROOT), img.shape)


if __name__ == "__main__":
    main()
