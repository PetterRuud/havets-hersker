"""The dot a chosen ship's route is drawn with in the battle (BBIBX chunk 10, assets/battle/route_dot.png, 5 x 5) for
Grafikk: ny, "Kurs i slag: prikker" on the Innstillinger board: a round bead in the original's blue, lit from the upper
left, with a thin dark rim so it stands out from the sea. Written to assets/battle/ny/x4/route_dot.png at four times the
size.

    PYTHON -I tools/comfyui/battle/boards/route_dot.py

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
from pathlib import Path

import cv2
import numpy as np

SHEET = Path(__file__).resolve().parents[4] / "assets/battle/ny/x4/route_dot.png"
SIZE, FINE = 20, 16
BLUE = np.float32([232, 138, 112])          # B, G, R: the original's (97, 117, 202), as a lit ball's middle tone
RIM = np.float32([58, 28, 18])


def main():
    n = SIZE * FINE
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / FINE - SIZE / 2
    far = np.hypot(x, y)
    ball = SIZE / 2 - 2.2
    z = np.sqrt(np.clip(1 - (far / ball) ** 2, 0, 1))
    lamp = np.float32([-0.5, -0.62, 0.6])
    lit = np.clip((x / ball * lamp[0] + y / ball * lamp[1] + z * lamp[2]) / np.linalg.norm(lamp), 0, 1)
    colour = BLUE * (0.42 + 0.68 * lit)[..., None] + 210 * (np.clip(lit, 0, 1) ** 22)[..., None]
    inside = (far <= ball)[..., None]
    colour = np.where(inside, colour, RIM)
    solid = np.where(far <= ball, 1.0, np.where(far <= ball + 1.5, 0.85, 0.0)).astype(np.float32)[..., None]
    img = np.dstack([np.clip(colour, 0, 255) * solid, solid])
    img = cv2.resize(img, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    img[..., :3] = np.where(img[..., 3:] > 1e-3, img[..., :3] / np.maximum(img[..., 3:], 1e-3), RIM)
    cv2.imwrite(str(SHEET), np.clip(np.dstack([img[..., :3], img[..., 3] * 255]) + 0.5, 0, 255).astype(np.uint8))
    print("written", SHEET.name, img.shape)


if __name__ == "__main__":
    main()
