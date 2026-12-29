"""The drawings washed into the papers of Grafikk: ny, painted anew (issue #93): the book's captain, galleon, fleet and fort
(topics.jpg), the battle's paper (intro.jpg and results.jpg), the hall of fame's cabin (hall.jpg) and the pirate behind the
credits (credits.jpg). How it is done is in tools/comfyui/scene_paint.py.
The fleet and the fort are rendered since 2026-12-29 (book_ny/book_pages.py): nothing uses their paintings any more.

    Blender -b -P tools/comfyui/papers_ny/papers_sent.py -- [NAME ...]     # what the painter is shown (free)
    PYTHON -I tools/comfyui/papers_ny/papers_paint.py paint NAME ...       # the ones missing in paint/ (15 credits each)
    PYTHON -I tools/comfyui/papers_ny/papers_paint.py sent pirate          # the pirate's: credits_render.py's scene on green

They are laid in by the tools that make the papers: book_ny/make_book.py, boards_art/make_art.py, menu_ny/drawings.py and
menu_ny/menu_sheets.py. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import scene_paint  # noqa: E402
from scene_paint import ROUGH, SHIPS, STYLE  # noqa: E402

PAINT = HERE / "paint"
SENT = HERE / "render"
SHOTS = ROOT / ".shots/papers_paint"
SEPIA = (
    " All of it in one sepia tone, dark brown on pale parchment, like a print on old paper, with strong, clear light and dark shapes that read from afar; the sky "
    "is almost bare, pale paper."
)
# aspect: the shape of the answer, that of what is sent.
PICTURES = {
    "captain": {"aspect": "1:1", "prompt": ROUGH + (
        "the portrait of a sea captain about 1700, head and shoulders, bareheaded, as large and at the same place as the block head. A weather-beaten, handsome, grim man of forty with a straight nose, "
        "strong cheekbones and short stubble. His long, thick, wavy hair is combed back from his brow and blown out wildly by the wind to both sides, in many loose locks, a few strands across his cheek; a "
        "small earring. His head is turned a little as now, but his eyes look straight at us. Hard light from the right: the right half of his face is bright, the left half lies in deep shadow. A dark coat "
        "with a high, open collar, which fades out into the bare paper below and at the sides. The face is finely modelled in many small, soft facets, a living man and no mask, and the hair in "
        "long, thin, curved locks. Nothing behind him but plain, pale, empty paper."
    ) + SEPIA},
    "galleon": {"aspect": "1:1", "prompt": ROUGH + (
        "a great war galleon seen from low on the water, from behind and a little to the side, sailing away from us to the left. Its stern is close to us at the right and towers up: a high, flat, richly carved "
        "transom with two rows of windows, a gallery and three lanterns, the rudder below it. From there its long side runs away to the left, with two rows of open gun ports and guns run out, to the bow and the bowsprit, small in the "
        "distance. Three tall masts with round fighting tops, big square sails full of wind on the first two, set in rows one over the other, a slanting yard with a furled sail on the last one, many shrouds and "
        "stays. Behind it at the right a dark, wooded hill comes down to the water. A narrow strip of dark, calm water below, fading out into bare paper at the bottom. The ship stands at the same place and is as large as now."
    ) + SEPIA},
    "fleet": {"aspect": "1:1", "prompt": ROUGH + (
        "a fleet of five ships sailing in a long line, seen from the masthead of another ship. Close to us at the right the first ship, a two-master with a long, low, dark hull, its bow and long bowsprit to the lower right, "
        "its square sails dark against the light, three rows on each mast, and its big triangular jibs and staysails shining white. The other four follow it, one behind the other, further and further away to the upper left, the last one tiny on the horizon, "
        "paler and paler in the haze, with white sails. They stand at the same places and are as large as now. The sun stands low behind them: the sky over the horizon glows pale, and the wide, "
        "dark sea is covered with bright, glittering waves. The sea fades out into bare paper at the bottom and at the sides. "
    ) + SHIPS + SEPIA},
    "fort": {"aspect": "1:1", "prompt": ROUGH + (
        "an old castle on a hill, seen from below. On the left a tall, pale stone house under a high, steep, tiled hip roof with dormers and thin, pointed corner turrets, sunlit; lower stone buildings with "
        "rows of small windows and tiled roofs in front of it; between them and the tower a wing in shadow. On the right one huge, plain, round tower of dark stone, twice as high, with a jutting, "
        "battlemented top, almost black against the pale sky, its left edge catching the light. The buildings stand on a rough stone foot wall, and in front of it grow big, leafy bushes and small trees; at the right a dark, wooded slope "
        "falls away. All buildings stand at the same places and are as large as now. The hill fades out into bare paper at the bottom. No people."
    ) + SEPIA},
    "battle": {"aspect": "4:3", "prompt": ROUGH + (
        "the sea after a great battle. On the right, close, a great ship of the line under full sail comes slowly past, its bow with the bowsprit to the left; it towers up to near the top edge, three masts with four rows of big, dark, shot-torn sails, "
        "yards and dense rigging, its dark hull with rows of gun ports. In the middle, far off, a ship lies still, its three masts bare. On the left the wreck of a ship sinks, only its high stern out of the water, its mast leaning out to the left "
        "with torn ropes. In front of the great ship a broken mast with a fighting top and its yards crossed stands slanting out of the water. In the foreground, awash in dark, shallow water, lie old guns, broken "
        "beams, a piece of a ship's rail and planks. All stand at the same places and are as large as now. A pale, empty, hazy sky. The water fades out into bare paper at the bottom. No people."
    ) + SEPIA},
    "cabin": {"aspect": "4:3", "prompt": ROUGH + (
        "the great cabin in the stern of a big sailing ship about 1700, seen from its door, nobody in it. Across the back wall a row of five tall windows with small square panes between carved posts, daylight pouring in through them and falling in long "
        "patches over the plank floor, and a cushioned bench under them. Heavy beams overhead; an oil lamp hangs from them on chains. In the middle a big table with turned legs, on it a large open sea chart, "
        "a rolled one, books, a pair of dividers and two candles in brass holders. At the left a carved armchair with a high back, half turned to the windows, a framed portrait of a ship on the wall above it and a sea chest "
        "behind it. At the right a big globe in its wooden stand, and behind it a curtained bunk. Everything stands at the same place and is as large as now."
    ) + SEPIA.replace("; the sky is almost bare, pale paper", "")},
    # The credits take the original's red afterwards; the green ground is cut away.
    "pirate": {"aspect": "4:3", "style": STYLE.replace("No text, no frame", "The whole background is one plain, flat, bright green without any shadow. No text, no frame"), "prompt": ROUGH + (
        "a fierce pirate captain about 1700, shown to the hips, leaning towards us over the barrel of a big bronze gun. A lean, hard face with knitted brows, a dark moustache with drooping ends and a chin beard, long, dark, "
        "braided hair, gold earrings; a wide black hat with a curling plume; a heavy, dark leather coat with broad embroidered cuffs and shoulder flaps over a waistcoat and an open white collar, a leather belt with a big brass "
        "buckle slanting over his breast. At the right he holds up his left fist, which grips the hilt of a cutlass with a curved brass guard, its blade pointing straight down in full view; the fist has "
        "well made fingers. His right arm lies over the gun, the big hand clearly made with five fingers, and holds a rolled old chart tied with a ribbon and a seal. The gun points at the lower left, its wide, "
        "round muzzle close to us, with rings and a cast lion's head on the barrel. Warm light from the left, his far side in deep shadow, a strong contrast. Man, gun, chart and cutlass stand at the same places and are as large as now. "
    )},
}


def green() -> None:
    """The pirate's scene (menu_ny/render/credits.png, on a clear ground) on green."""
    img = cv2.imread(str(HERE.parent / "menu_ny/render/credits.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    a = img[..., 3:] / 255
    cv2.imwrite(str(SENT / "pirate.png"), img[..., :3] * a + np.float32([40, 200, 40]) * (1 - a))


if __name__ == "__main__":
    if sys.argv[1] == "sent":
        green()
    else:
        for wanted in sys.argv[2:]:
            spec = PICTURES[wanted]
            scene_paint.paint("paper_" + wanted, spec["prompt"], [SENT / (wanted + ".png")], PAINT / (wanted + ".jpg"), SHOTS, spec.get("style", STYLE), spec["aspect"])
