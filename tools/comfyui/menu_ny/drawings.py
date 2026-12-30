"""The start menu's and the hall of fame's faded drawings for Grafikk: ny (issue #67), washed into their paper: the pirates on the beach (DBACK1
and 2), drawn in pen from our own scene (beach_render.py, pen.py; issue 21), and the great cabin (the hall's picture), painted from our own scene
(tools/comfyui/papers_ny, issue #93). The help's (OBACK, issue #94) is made of two that were there: the book's galleon and the credits' pirate, where
the original has a ship at anchor and its pirates on the beach.

    Blender -b -P tools/comfyui/menu_ny/beach_render.py -- .shots/beach21/pass
    PYTHON -I tools/comfyui/menu_ny/drawings.py draw [.shots/beach21/pass]   # render/beach.png, the drawing itself
    PYTHON -I tools/comfyui/menu_ny/drawings.py wash [NAME]                  # washes/NAME.png, for dialogs_ny.json

Afterwards dialogs_ny.py menu_back menu_back2 menu_hall help_back. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "boards_art")]
import make_art  # noqa: E402
import pen  # noqa: E402

WASHES = HERE / "washes"
CABIN = HERE.parent / "papers_ny/paint/cabin.jpg"    # made from our own scene (papers_ny)
SHIP, PIRATE = HERE.parent / "papers_ny/paint/galleon.jpg", HERE / "render/credits.png"
BEACH, PASSES = HERE / "render/beach.png", ROOT / ".shots/beach21/pass"
SMOKE = (48.5, 56.0)        # the metres off, where beach_render.py has its smoke and nothing else


def draw(folder=PASSES) -> None:
    """The beach in pen, the board's 640 x 480 four times as large."""
    cv2.imwrite(str(BEACH), np.uint8(np.round(255 * pen.draw(Path(folder), SMOKE))), [cv2.IMWRITE_PNG_COMPRESSION, 9])


# How each is washed in. rect: where it goes on the 640 x 480 board; open: the power its darks are opened by; paper:
# the hundredth of its light that is the bare paper; depth: what its darkest and lightest hundredth make of the paper;
# ink: its outlines' (make_art.ink_lines); fade: how far in from the rect's sides, and from its top and bottom, it comes
# up out of the paper (units). The beach is drawn, not toned: `BEACH_INK` is what its blackest line takes of the paper, measured on the
# original's at the crouching pirate and the seven who run, and BEACH_FADE as fade.
BEACH_INK, BEACH_FADE = 0.42, (34, 20)
WASH = {
    "cabin": {"rect": (14, 10, 612, 459), "paper": 80, "open": 0.55, "depth": (0.74, 1.04), "ink": 0.0, "fade": (44, 36)},
}


# The help's two: rect as WASH's. The pirate goes into the paper at his foot, over the last `foot` units.
HELP_SHIP = {"rect": (16, 16, 372, 372), "paper": 88, "open": 0.62, "depth": (0.77, 1.03), "ink": 0.05, "fade": (56, 40)}
HELP_PIRATE = {"rect": (326, 187, 352, 264), "open": 0.5, "depth": (0.72, 1.0), "ink": 0.07, "foot": 28}


def help_wash() -> None:
    board = np.ones((480 * 4, 640 * 4), np.float32)
    for spec, path in ((HELP_SHIP, SHIP), (HELP_PIRATE, PIRATE)):
        img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        x, y, w, h = [v * 4 for v in spec["rect"]]
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if img.shape[1] > w else cv2.INTER_CUBIC)
        there = np.ones((h, w), np.float32)
        if path == PIRATE:
            # He stands on a clear ground.
            there = img[..., 3].astype(np.float32) / 255
            img = np.uint8(img[..., :3] * there[..., None] + 255 * (1 - there[..., None]))
            out = np.clip(np.arange(h)[::-1] / (4.0 * spec["foot"]), 0, 1)
            there = there * np.float32(out * out * (3 - 2 * out))[:, None]
        img = np.uint8(255 * np.power(img.astype(np.float32) / 255, spec["open"]))
        shade = make_art.toned(img, spec.get("paper", 97), spec["depth"], spec["ink"])
        if "fade" in spec:
            shade = make_art.out_of_paper(shade, *[v * 4 for v in spec["fade"]])
        # The one in front hides what is behind him.
        part = board[y:y + h, x:x + w]
        cut = part.shape
        board[y:y + h, x:x + w] = part * (1 - there[:cut[0], :cut[1]]) + (shade * there + (1 - there))[:cut[0], :cut[1]] * there[:cut[0], :cut[1]]
    make_art.store(WASHES / "help.png", board, (640, 480))


def wash(name: str) -> None:
    """washes/NAME.png: the drawing as shading over the whole board at twice its size, as make_art.store() writes it."""
    if name == "help":
        return help_wash()
    if name == "beach":
        lines = cv2.imread(str(BEACH), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
        shade = make_art.out_of_paper(1 - BEACH_INK * (1 - lines), *[v * 4 for v in BEACH_FADE])
        return make_art.store(WASHES / "beach.png", shade, (640, 480))
    spec = WASH[name]
    img = cv2.imread(str(CABIN))
    if "open" in spec:
        img = np.uint8(255 * np.power(img.astype(np.float32) / 255, spec["open"]))
    x, y, w, h = [v * 4 for v in spec["rect"]]
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if img.shape[1] > w else cv2.INTER_CUBIC)
    # Its light from the darkest to the paper's, drawn together to the depth the board's drawing has.
    shade = make_art.toned(img, spec["paper"], spec["depth"], spec["ink"])
    shade = make_art.out_of_paper(shade, *[v * 4 for v in spec["fade"]])
    board = np.ones((480 * 4, 640 * 4), np.float32)
    board[y:y + h, x:x + w] = shade
    make_art.store(WASHES / (name + ".png"), board, (640, 480))


if __name__ == "__main__":
    if sys.argv[1] == "draw":
        draw(*sys.argv[2:3])
    else:
        for each in sys.argv[2:] or ["beach", *WASH, "help"]:
            wash(each)
