"""Does a picture of Grafikk: ny hold any of the original's own pixels? Those may not ship (DEVELOPMENT.md,
"What is the original's"). Each is held against the original of its name, wherever both are drawn, in
pieces of 12 x 12 of the original's pixels, and the share of pieces that are the same picture is listed.

    PYTHON -I tools/comfyui/original_pixels.py

A board has some by its layout alone (a plank's end and seams, a gauge, the title's letters): up to an
eighth when this was written (2026-12-27), where the sheets that held copies stood at three fifths and
over. Look at what stands higher than its neighbours. The charts (maps/) stand at a fifth to a third and
are the exception DEVELOPMENT.md names. PYTHON has numpy and Pillow.
"""
import pathlib

import numpy as np
from PIL import Image

ASSETS = pathlib.Path(__file__).resolve().parents[2] / "assets"
PIECE = 12
SAME = 0.93  # how alike the two pieces' light and dark must run, 1 being the same
PLAIN = 14  # a piece with less contrast than this says nothing


def pixels(picture, size=None):
    picture = picture.convert("RGBA")
    return np.asarray(picture.resize(size, Image.BOX) if size else picture, float)


def alike(old, new):
    both = (old[..., 3] > 200) & (new[..., 3] > 200)
    if both.sum() < PIECE * PIECE * 0.4:
        return None
    a, b = [p[..., :3][both] - p[..., :3][both].mean(0) for p in (old, new)]
    if a.std() < PLAIN:
        return None
    return (a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum() + 1e-9) > SAME


def main():
    found = []
    for path in sorted(ASSETS.rglob("*")):
        parts = path.relative_to(ASSETS).parts
        if "ny" not in parts or path.suffix not in (".png", ".jpg", ".webp"):
            continue
        folder = parts[:parts.index("ny")]
        if folder == ("help", "shots"):  # in both languages, of the help's own pictures
            folder = folder[:1]
        original = ASSETS.joinpath(*folder) / (path.stem.removesuffix("_en") + ".png")
        if not original.exists():
            continue
        old, picture = pixels(Image.open(original)), Image.open(path)
        height, width = old.shape[:2]
        if abs(picture.width / picture.height - width / height) > 0.02:
            continue
        new = pixels(picture, (width, height))
        said = [alike(old[y:y + PIECE, x:x + PIECE], new[y:y + PIECE, x:x + PIECE])
                for y in range(0, height - PIECE + 1, PIECE) for x in range(0, width - PIECE + 1, PIECE)]
        said = [s for s in said if s is not None]
        if any(said):
            found.append((sum(said) / len(said), sum(said), len(said), path.relative_to(ASSETS)))
    for share, same, of, path in sorted(found, reverse=True):
        print("%3.0f %%  %4d of %4d  %s" % (share * 100, same, of, path))


if __name__ == "__main__":
    main()
