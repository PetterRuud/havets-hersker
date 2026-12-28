"""The pictures of the first screen (src/original/first_screen.gd), which comes before the player's copy of
the original is read: the captain's table with a scroll on it, and the game's title in each language.
Writes assets/menu/ny/first/:

- table.jpg: the table that lies beside the chart (assets/map/ny/table_left.jpg and table_right.jpg), without
  the chart's own rolls, the two sides brought together round the scroll and the planks drawn out between
  them. 32:9, so a wide window sees no end of it.
- scroll.webp: a scroll as the boards' (../ui/dialogs_ny.py), SCROLL units of the 640 x 480 screen with PAD
  round it for its shadow, four pixels a unit.
- title.webp and title_sv, title_da and title_fi: ../ui/logo.py's lettering, which needs each edition's own
  DBACK1 (assets/menu/back.png, assets/<language>/menu/back.png; not tracked). Without the empty room at its
  sides, so that each lies in the middle.

    PYTHON -I tools/comfyui/menu_ny/first_screen.py KIT_DIR     # KIT_DIR: ../ui/board_kit.py's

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
TABLE = (3840, 1080)
# Where the chart's rolls begin on the left side's picture and end on the right one's, and how far from the
# middle of the table each side lies: the compass and the telescope clear of the scroll.
LEFT_ENDS = 1112
RIGHT_BEGINS = 84
LEFT_AT = -545
RIGHT_AT = 565
# The chart's right roll throws its shadow this far in over the right side. It is taken out again by how dark it is
# in these rows, where nothing lies on the table.
SHADOW = 130
BARE_ROWS = slice(12, 96)
# So many columns of each side go on into the planks between them.
GRAIN = 3


def table():
    left = cv2.imread(str(ROOT / "assets/map/ny/table_left.jpg"))[:, :LEFT_ENDS].astype(np.float32)
    right = cv2.imread(str(ROOT / "assets/map/ny/table_right.jpg"))[:, RIGHT_BEGINS:].astype(np.float32)
    bare = cv2.GaussianBlur(right[BARE_ROWS].mean(0)[None], (0, 0), 6)[0]
    right[:, :SHADOW] *= (bare[SHADOW] / bare[:SHADOW])[None]
    width, height = TABLE
    a, b = width // 2 + LEFT_AT, width // 2 + RIGHT_AT
    out = np.zeros((height, width, 3), np.float32)
    share = np.linspace(0, 1, b - a, dtype=np.float32)[None, :, None]
    out[:, a:b] = left[:, -GRAIN:].mean(1, keepdims=True) * (1 - share) + right[:, :GRAIN].mean(1, keepdims=True) * share
    out[:, a - left.shape[1]:a] = left
    out[:, b:b + right.shape[1]] = right
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def scroll(kit):
    w, h = SCROLL
    size = (w + 2 * PAD, h + 2 * PAD)
    shade = cv2.imread(str(Path(kit) / "parchment_shade.png"), cv2.IMREAD_GRAYSCALE)
    out = np.zeros((size[1] * boards.X, size[0] * boards.X, 4), np.float32)
    layer = boards.scroll(size, [PAD, PAD, w, h], "tb", "lr", None, shade, random.Random(SEED), boards.banner_rolls())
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
    save("scroll.webp", scroll(sys.argv[1]))
    for language in ("", *logo.PLACES):
        save("title%s.webp" % ("_" + language if language else ""), title(language))


if __name__ == "__main__":
    main()
