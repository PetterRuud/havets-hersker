"""The battle's boards in "Grafikk: ny": the pre-battle screen (intro.png and its panels), the box after
the battle (event_board.png), the defender's choice (defend_board.png) and the AUSWERTUNG
(results.png and the fort's two patches), drawn again in their originals' size and layout by
tools/comfyui/ui/dialogs_ny.py's pieces (its faceted parchment, the banner's rolls, the plank, the
recessed frames, the wood, and the aged parchment of aged.py: texture, worn edges, outline and drop
shadow) into assets/battle/ny/x4/, which Style.art draws in the originals' place.

    PYTHON -I tools/comfyui/battle/boards/boards_ny.py KIT_DIR [name ...]

KIT_DIR is board_kit.py's (tools/comfyui/ui/board_kit.py: plank0-2.png, parchment_shade.png). The
places are in boards_ny.json, measured on the originals.
"""
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import dialogs_ny as kit  # noqa: E402

SPEC = HERE / "boards_ny.json"
BANNER_INSET = 4  # units of a banner's rect (right and below) left to its shadow
_plain_banner = kit.banner_piece


def inset_banner(w_units, h_units):
    """The overhaul's banner with its shadow (dialogs_ny.banner_piece), BANNER_INSET units smaller
    than its rect, so the AUSWERTUNG's title keeps the place it had and stands off the pages."""
    return _plain_banner(w_units - BANNER_INSET, h_units - BANNER_INSET)


kit.banner_piece = inset_banner


def fort_patches(spec):
    """The AUSWERTUNG's fort patches (BAUSW.ALB, 280 x 180 at (20, 160) and (341, 160)): the new
    results picture at the patch's place, with the original patch's darkness against the original
    page there multiplied in (smoothed, so it is a shadow and not the old paper's grain)."""
    page = cv2.imread(str(ROOT / spec["results"])).astype(np.float32)
    new_path = ROOT / Path(spec["results"]).parent / "ny/x4" / (Path(spec["results"]).stem + ".jpg")
    new = cv2.imread(str(new_path)).astype(np.float32)
    scale = new.shape[1] / page.shape[1]
    for src, x, y in spec["patches"]:
        patch = cv2.imread(str(ROOT / src)).astype(np.float32)
        h, w = patch.shape[:2]
        lum = lambda img: img @ np.float32([0.114, 0.587, 0.299])
        ratio = cv2.GaussianBlur(lum(patch), (0, 0), 2.0) / np.maximum(cv2.GaussianBlur(lum(page[y:y + h, x:x + w]), (0, 0), 2.0), 1)
        # A little lighter than the original's patch, which was made for its darker, grainier page.
        ratio = 1 - (1 - np.clip(ratio, 0.15, 1.15)) * 0.8
        big = cv2.resize(ratio, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
        cut = new[int(y * scale):int(y * scale) + big.shape[0], int(x * scale):int(x * scale) + big.shape[1]]
        out = np.clip(cut * big[..., None], 0, 255).astype(np.uint8)
        dest = ROOT / Path(src).parent / "ny/x4" / (Path(src).stem + ".jpg")
        cv2.imwrite(str(dest), out, [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("fort patch", dest.relative_to(ROOT), out.shape[1], "x", out.shape[0])


def main():
    kit_dir = sys.argv[1]
    only = set(sys.argv[2:])
    specs = json.loads(SPEC.read_text())
    shade = cv2.imread(str(Path(kit_dir) / "parchment_shade.png"), cv2.IMREAD_GRAYSCALE)
    rolls = kit.banner_rolls()
    for name, spec in specs.items():
        if name.startswith("_") or name == "fort_patches" or (only and name not in only):
            continue
        kit.build(name, spec, shade, rolls)
    if not only or "fort_patches" in only or "results" in only:
        fort_patches(specs["fort_patches"])


if __name__ == "__main__":
    main()
