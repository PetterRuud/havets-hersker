"""The rope between the parts of the help's pages in "Grafikk: ny" (issue #96), drawn from nothing: three
strands wound to the right with an iron ferrule near each end, where the original's ruler (ODAT 72 and 74,
the same picture twice, 445 x 12) has them. Written at four times that size.

    <ComfyUI's python> -I tools/comfyui/ui/ruler_ny.py
"""

from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[3] / "assets/help/shots/ny/x4/ruler.png"
SIZE = (445, 12)
FULL = 4
#: Drawn this much larger again and brought down, so every edge is smooth.
OVER = 4
#: The rope's ends, its middle and half its thickness; the ferrules; how far a strand's winding is along.
LEFT, RIGHT, MIDDLE, HALF = 7.5, 437.5, 6.6, 4.6
FERRULES = ((12.0, 21.5), (423.5, 433.0))
FERRULE_HALF = 5.0
PITCH = 5.6
EDGE = 0.55
DARK, ROPE, LIGHT = (24, 15, 8), (120, 82, 42), (206, 162, 98)
IRON_DARK, IRON, IRON_LIGHT = (52, 54, 60), (142, 146, 154), (238, 240, 244)


def blend(low, middle, high, share):
    share = np.clip(share, 0.0, 1.0)[..., None]
    low, middle, high = (np.array(colour, float) for colour in (low, middle, high))
    return np.where(share < 0.5, low + (middle - low) * share * 2, middle + (high - middle) * (share * 2 - 1))


def main() -> None:
    scale = FULL * OVER
    x = (np.arange(SIZE[0] * scale) + 0.5) / scale
    y = (np.arange(SIZE[1] * scale) + 0.5) / scale
    x, y = np.meshgrid(x, y)
    # The rope's round: the angle around it, lit from above and to the left.
    # Each strand stands out a little from it.
    out = np.abs(np.sin(np.pi * (x / PITCH + np.sign(y - MIDDLE) * 0.475)))
    half = HALF * (0.86 + 0.14 * out ** 0.6)
    across = np.clip((y - MIDDLE) / half, -1.0, 1.0)
    angle = np.arcsin(across)
    turn = x / PITCH + angle / np.pi * 0.95
    strand = np.abs(np.sin(np.pi * turn))
    fibre = 0.5 + 0.5 * np.sin(2 * np.pi * (turn * 1.0 - angle * 1.9) * 3.0)
    light = 0.16 + 0.5 * strand ** 0.7 * np.cos(angle + 0.55).clip(0.0) + 0.16 * strand * fibre * np.cos(angle)
    light += 0.14 * np.sin(np.pi * (turn % 1.0) + 0.5) * strand
    colour = blend(DARK, ROPE, LIGHT, light)
    # Its ends are cut round.
    ends = np.maximum(np.maximum(LEFT + 2.0 - x, x - (RIGHT - 2.0)), 0.0) / 2.0
    inside = (np.abs(y - MIDDLE) / half) ** 2 + ends ** 2 <= 1.0
    core = (np.abs(y - MIDDLE) / (half - EDGE)) ** 2 + (ends * 2.0 / (2.0 - EDGE)) ** 2 <= 1.0
    colour = np.where((inside & ~core)[..., None], np.array((28, 18, 10), float), colour)
    alpha = inside.astype(float)
    for left, right in FERRULES:
        within = (x >= left) & (x <= right) & (np.abs(y - MIDDLE) <= FERRULE_HALF)
        body = (x >= left + EDGE) & (x <= right - EDGE) & (np.abs(y - MIDDLE) <= FERRULE_HALF - EDGE)
        around = np.clip((y - MIDDLE) / FERRULE_HALF, -1.0, 1.0)
        shine = 0.12 + 0.75 * np.exp(-((around + 0.42) / 0.34) ** 2) + 0.16 * np.exp(-((around - 0.7) / 0.18) ** 2)
        # A raised ring at each end of it.
        ring = np.minimum(x - left, right - x)
        shine = np.where(ring < 2.0, shine * 1.12 + 0.07, shine * 0.86)
        shine = np.where(np.abs(ring - 2.2) < 0.25, shine * 0.45, shine)
        colour = np.where(body[..., None], blend(IRON_DARK, IRON, IRON_LIGHT, shine), colour)
        colour = np.where((within & ~body)[..., None], np.array((24, 24, 28), float), colour)
        alpha = np.maximum(alpha, within)
    # Brought down by the mean, the colours by what is there of each.
    shape = (SIZE[1] * FULL, OVER, SIZE[0] * FULL, OVER)
    cover = alpha.reshape(shape).mean(axis=(1, 3))
    summed = (colour * alpha[..., None]).reshape(shape + (3,)).mean(axis=(1, 3))
    picture = np.dstack([summed / np.maximum(cover, 1e-6)[..., None], cover * 255.0])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(np.round(picture), 0, 255).astype(np.uint8), "RGBA").save(OUT, optimize=True)
    print(OUT.name, picture.shape[1], "x", picture.shape[0])


if __name__ == "__main__":
    main()
