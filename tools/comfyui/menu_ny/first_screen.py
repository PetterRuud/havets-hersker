"""The pictures of the first screen (src/original/first_screen.gd), which comes before the player's copy of
the original is read: the captain's table with a scroll on it, and the game's title in each language.
Writes assets/menu/ny/first/:

- table.jpg: the table that lies beside the chart (../chart_sides/table.py), rendered once more without the chart and its things
  drawn in round the scroll. 32:9, so a wide window sees no end of it.
- scroll.webp: a scroll as the boards' (../ui/dialogs_ny.py), SCROLL units of the 640 x 480 screen with PAD
  round it for its shadow, four pixels a unit.
- title.webp and title_sv, title_da and title_fi: ../ui/logo.py's lettering, which needs each edition's own
  DBACK1 (assets/menu/back.png, assets/<language>/menu/back.png; not tracked). Without the empty room at its
  sides, so that each lies in the middle.

    Blender -b -P tools/comfyui/chart_sides/table.py -- tools/comfyui/chart_sides/render/bare_master.png chart=0 height=1080 samples=160
    PYTHON -I tools/comfyui/menu_ny/first_screen.py [table]

A new file is imported as the others there: compress/mode=1, compress/lossy_quality=0.9, mipmaps/generate=true.
"""
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import aged  # noqa: E402
import dialogs_ny as boards  # noqa: E402
import logo  # noqa: E402

OUT = ROOT / "assets/menu/ny/first"
SCROLL = (540, 440)
PAD = 8
SEED = 82
TABLE = ROOT / "tools/comfyui/chart_sides/render/bare_master.png"


def table():
    """The render as it is, its two ends going into the dark (chart_sides/wings.py)."""
    img = cv2.imread(str(TABLE)).astype(np.float32)
    ends = np.minimum(1, np.minimum(np.arange(img.shape[1]), np.arange(img.shape[1])[::-1]) / 90.0)[None, :, None] ** 1.5
    return np.clip(img * ends + np.float32([7, 11, 18]) * (1 - ends) + 0.5, 0, 255).astype(np.uint8)


def scroll():
    w, h = SCROLL
    size = (w + 2 * PAD, h + 2 * PAD)
    out = np.zeros((size[1] * boards.X, size[0] * boards.X, 4), np.float32)
    layer = boards.scroll(size, [PAD, PAD, w, h], "tb", "lr", None, random.Random(SEED))
    aged.lay(out, layer, boards.X)
    return boards.unpremul_u8(out)


def title(language):
    layer = logo.layer(language)
    there = np.nonzero(layer[..., 3].max(0) > 0.02)[0]
    return boards.unpremul_u8(layer[:, there[0]:there[-1] + 1])


def save(name, bgra):
    path = OUT / name
    Image.fromarray(cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGBA)).save(path, quality=92, method=6)
    print(path.relative_to(ROOT), bgra.shape[1], "x", bgra.shape[0], path.stat().st_size // 1024, "KB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT / "table.jpg"), table(), [cv2.IMWRITE_JPEG_QUALITY, 90])
    if sys.argv[1:] == ["table"]:
        return
    save("scroll.webp", scroll())
    for language in ("", *logo.PLACES):
        save("title%s.webp" % ("_" + language if language else ""), title(language))


if __name__ == "__main__":
    main()
