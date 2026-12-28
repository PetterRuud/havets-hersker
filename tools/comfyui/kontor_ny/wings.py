"""Cuts what lies beside the kontor's and the transfer's boards in a wide window (issue #92) from
top_render.py's wide pictures in tops/, whose middle dialogs_ny.py has laid the boards on:

    PYTHON -I tools/comfyui/kontor_ny/wings.py [kontor] [tback01] [tback02] [tback03]

writes <folder>/ny/wide/<name>_left.jpg and _right.jpg beside the board's own folder. SideWings lays
them: each as tall as the board and SHARE of its width, and TUCK further in under it, which the cut
takes along so nothing jumps at the join. The board's paper throws a shadow to its very edge; each wing
takes the shade the board has there and lets it go over FADE pixels.
"""
import pathlib
import sys

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FOLDERS = {"kontor": "assets/dialogs", "tback01": "assets/transfer", "tback02": "assets/transfer", "tback03": "assets/transfer"}
SCALE = 2           # pixels of the render to one of the board's
TUCK = 2            # SideWings.TUCK
FADE = 9            # of the board's pixels
SMOOTH = 9          # rows the shade is evened over, in the render's pixels


def shade(board, middle, column):
    """The board's light against the bare picture's along one edge, a number for each row. The paper's
    torn edge ends short of the picture's, so what is here is the water, in the paper's shadow or not."""
    a = board[:, column].astype(np.float32).mean((1, 2))
    b = middle[:, column].astype(np.float32).mean((1, 2))
    ratio = np.clip(a / np.maximum(b, 1.0), 0.0, 1.0)
    return cv2.GaussianBlur(ratio[:, None], (1, SMOOTH * 2 + 1), SMOOTH / 2)[:, 0]


def main():
    for name in sys.argv[1:] or list(FOLDERS):
        wide = cv2.imread(str(HERE / "tops" / f"{name}.jpg"))
        board = cv2.imread(str(ROOT / FOLDERS[name] / "ny" / "x4" / f"{name}.jpg"))
        height, width = wide.shape[:2]
        across = height * 4 // 3
        beside = (width - across) // 2
        assert board.shape[:2] == (height, across), (board.shape, height, across)
        middle = wide[:, beside:beside + across]
        tuck, fade = TUCK * SCALE, FADE * SCALE
        folder = ROOT / FOLDERS[name] / "ny" / "wide"
        folder.mkdir(parents=True, exist_ok=True)
        for side in ("left", "right"):
            wing = (wide[:, :beside + tuck] if side == "left" else wide[:, beside + across - tuck:]).astype(np.float32)
            edge = shade(board, middle, slice(0, 1) if side == "left" else slice(across - 1, across))
            # How far out of the board a column lies, under it counted as its edge.
            out = np.arange(wing.shape[1]) - tuck if side == "right" else beside - 1 - np.arange(wing.shape[1])
            t = np.clip(out / fade, 0.0, 1.0)
            t = t * t * (3 - 2 * t)
            wing *= (edge[:, None] + (1 - edge[:, None]) * t[None, :])[..., None]
            path = folder / f"{name}_{side}.jpg"
            cv2.imwrite(str(path), np.clip(wing, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
            print(path.relative_to(ROOT), wing.shape[1], "x", height, "shade", round(float(edge.min()), 2), "..", round(float(edge.max()), 2))


main()
