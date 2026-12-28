"""The pictures of the box after a battle (events.jpg, BEREIGX) painted anew for Grafikk: ny (issue #89): the scenes
built in code had stick figures for people and cones for fire. How it is done is in tools/comfyui/scene_paint.py.

    Blender -b -P tools/comfyui/battle/boards/events_sent.py -- [N ...]      # what the painter is shown (free)
    PYTHON -I tools/comfyui/battle/boards/events_paint.py paint N ...        # the ones missing in paint/ (15 credits each)
    PYTHON -I tools/comfyui/battle/boards/events_paint.py compare OUT.jpg    # the original, what the painter was shown, the new

battle_sheets.py lays them into events.jpg. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parents[1]))
import scene_paint  # noqa: E402
from scene_paint import REFS, ROUGH, SHIPS, SIZE  # noqa: E402

PAINT = HERE / "paint"
SENT = HERE / "render/sent"
SHOTS = ROOT / ".shots/events_paint"
SAME = {9: 7, 10: 4}    # BEREIGX has one picture for the two
# also: more pictures the painter is shown, from tools/comfyui/refs. The rest is scene_paint.finished's.
PICTURES = {
    # The fleet has won: two ships bow on under full sail in the middle, a ship's black and golden sails close on the right, a
    # bow with its bowsprit across the lower left, streaks of cloud, low golden light.
    0: {"prompt": ROUGH + (
        "a victorious fleet at sea in low golden sunlight. In the left middle and in the middle two ships come straight towards us under full sail, "
        "their canvas cream and gold in the sun, a little apart, at the same places and as high as now. On the right, very close and cut off by the edge, a great ship's side and "
        "towering sails, the nearest sails almost black in their own shadow, the ones behind them glowing gold. In the lower left corner, close, the dark wooden bow of a "
        "beaten ship with its long bowsprit pointing up to the right; a few broken spars and planks float in the water before us. A rope stay crosses the upper left corner. "
        "The sky is deep blue with long, slanting, streaky white clouds that run from the upper left to the lower right. The horizon is as low as now. "
    ) + SHIPS},
    # The harbor has won: BEREIGX's own is a crowd black against a red evening before a round tower with a flag, a big man
    # in front with a hand at his mouth, a spear, an axe, a halberd and a scythe to the right, and glowing edges of fire.
    1: {"also": ["captain_half.png"], "up": 0.0, "black": 0.3, "prompt": (
        ROUGH + "the men who held "
        "their fort cheer at sunset, all nearly black silhouettes against the sky. On the left a massive round stone tower with battlements, as large as the block there, its wall plain and "
        "dark, a flag on a pole on its top. In front of it in the middle, larger than all others and cut off at the waist, a big bareheaded man with a bull neck and a loose shirt, seen "
        "from behind and turned to the right, his face in profile, one hand beside his open mouth, shouting. To his right, lower, the heads and shoulders of five more men at "
        "different heights, some in hats, one in a helmet, one with his strong arm raised. In their hands stand a spear, a broad axe, a long halberd and a scythe with a "
        "long curved blade. Left of the big man, low down, a few more heads and one raised sword. Behind his shoulder a real bonfire: many curling tongues of flame, with sparks; its "
        "glow draws thin orange edges along his neck and shoulder and the tower's side. The sky is deep dark red above, glowing orange at the horizon, with long, heavy, dark "
        "clouds lit red from below. From image[2] take only how a low-poly person is made, with natural shoulders, arms, hands and cloth; not the man, none of its colours."
    )},
    # A draw: a grey, still sea from high up, black hills along the horizon under a pale sky, a ship left of the middle and
    # two close together on the right, dim, with ochre sails before them.
    2: {"light": 0.72, "prompt": ROUGH + (
        "a battle that nobody won: a wide, still, lead-grey sea in dull evening light, seen from high up, so that the ships stand below the horizon. The horizon lies "
        "a little above the middle, at the same height as now, and all along it runs a row of low, rounded, almost black hills. Above them a pale grey sky with a few long, "
        "bright, faceted streaks of cloud. Left of the middle a single ship comes towards us, on the right two ships lie close together, at the same places and as large as now, "
        "all under grey sails, dim and dark in the haze, with their reflections in the still water. The ship farthest to the right has three narrow triangular "
        "sails of dark ochre yellow before its mast, and one such sail is between the two. Everything is grey, blue-grey and black but for that ochre. No sunshine, no fire, no people. "
    ) + SHIPS},
    # Both give up: night, a ship bow on with torn sails that a fire on its deck lights from below, a larger one cut by the
    # right edge, burning masts far off on the left, smoke low over the water, floating timbers.
    3: {"wiped": [((1000, 1090, 1150, 1232), 0.7), ((2290, 1080, 2528, 1330), 0.75)],
        "burning": [((1078, 1236), 230), ((2375, 1335), 330, True), ((2475, 1340), 400)], "prompt": ROUGH + (
        "the end of a sea battle by night, both sides worn out. In the middle a great ship comes straight towards us, at the same place and size as now, its brown-grey sails torn "
        "and full of shot holes, yards hanging broken; a fire on its deck lights the lowest sail orange from below, and the light dies away upwards. On the right, closer "
        "and larger and cut off by the edge, a second ship with ragged sails burnt through, the holes edged with glowing orange, flames behind them. Far off on the left the bare masts "
        "of two wrecks burn like torches. Thick, dark blue-grey smoke rolls low over the whole water and hides the hulls, and rises black behind the ships. In front "
        "dark water with floating timbers, a barrel and one pale broken spar. The flames are many curling tongues, not cones. The picture is dark: black, blue-grey "
        "and brown, only the fires glow. "
    ) + SHIPS},
    # A fleet comes out to defend its port, and the same picture for a fleet that has escaped (10): five ships on a dark blue
    # sea under a great cloudy sky.
    4: {"shade": (730, 1010, 1160, 1275), "prompt": ROUGH + (
        "a fleet of five ships on the open sea under a great sky. From the left: two brown two-masted ships with tan sails, the second close behind the largest ship; the "
        "largest, a three-master with brilliant white upper sails and its lower sails in blue shadow, left of the middle; and on the right two ships that come straight towards us, "
        "with dazzling white sails. They stand at the same places and are as small as now, all on or just below the horizon, which is as low as now. The sea is dark blue with "
        "faceted waves. The sky fills two thirds of the picture: heavy, layered white and grey low-poly clouds in long banks one above the other, with deep blue between them, and a "
        "bright, hazy strip along the horizon. "
    ) + SHIPS},
    # No fort: five ships from behind, sailing in to a town of red roofs that fills the land, a castle in it.
    5: {"whole": True, "prompt": ROUGH + (
        "a fleet of five ships sails into an undefended harbour town, seen from high up behind the ships, which sail away from us towards the shore, so that we see their sterns and "
        "the back of their sails. The ships stand at the same places and are as large as now: two large ones in front, left of the middle and on the right, and three smaller ones "
        "beyond them. Their sails are blue-grey in shadow, their hulls dark, and white foam trails behind them on the bright blue, faceted water. Beyond a pale sand shore the whole land is "
        "covered by a wide old town of hundreds of small houses with dark red roofs, rising gently to a low, hazy ridge; in its midst, left of the middle, a pale stone castle with "
        "square towers with battlements, a gate and a long wall round a yard. Clear blue sky above. "
    ) + SHIPS},
    # The fleet has lost: a beaten ship's deck, two masts, yards sloping down to both sides, ratlines to the right, a boat, a
    # barrel, the rail broken with spars across it, and a dead man head down in the rigging.
    6: {"also": ["captain_half.png"], "prompt": (
        "Draw image[1] anew as a finished picture: the deck of a beaten, abandoned sailing ship after a sea battle. Keep the thick main mast right of the "
        "middle, the thinner mast to the left of it, the barrel between them, the rail behind, the ship's boat behind the rail on the left and the rope ladders on the right where they are. The two yards at the "
        "top have come loose and slope down from the main mast to both sides, with slack ropes hanging in loops under them. The rail on the right is broken, and splintered spars and "
        "planks lean across each other there in place of the steering wheel. A sailor hangs upside down high between the two masts, one foot caught in a rope, limp, his "
        "arms hanging down, at the same place and as large as now, in a torn pale shirt and dark breeches, without blood. The deep blue sky has a few long white "
        "clouds. Late, low sunlight from the left on the brown wood. From image[2] take only how a low-poly person is made, not the man himself."
    )},
    # The harbor has lost, and the same picture for the fleet that has won against the fort (9): the fort's yard in ruins under
    # smoke, a leaning beam, hanging timbers, a broken gun in the rubble, a pale beam at the right edge.
    7: {"mend": [([(-20, 1500), (275, 1385), (285, 1700), (-20, 1700)], (300, -20)), ([(665, 75), (830, 75), (830, 260), (665, 260)], (-330, 0))],
        "prompt": ROUGH + (
        "the inside of a stone fort just after it was shot to pieces and taken. We stand in the yard among heaps of broken grey stone. On the left a slope of rubble with a thick, dark beam leaning on "
        "it, and behind it the broken stump of a square white-plastered building; in the middle, farther off, a tall, round, dark tower stands broken off, half hidden in dust; right of "
        "it a torn wooden gallery hangs from the wall, its posts and rafters bare and crooked; farther right a small dark turret with a pointed roof, and a long wall of "
        "grey stone blocks that comes towards us and rises to the right edge, its top broken in steps. In front, half buried in the rubble, lies an overturned iron cannon with a broken "
        "wooden wheel; close at the lower right a long, pale, squared beam, broken in the middle, leans on the stones. Grey smoke and dust drift through the yard, with a few small dying "
        "embers. A dull grey sky. All colours are grey, stone and dark brown. No people. "
    )},
    # The fort's booty: over our deck with its rail, casks, crates and ropes, a ship under full sail close by.
    8: {"prompt": (
        "Redraw image[1] in exactly its own look: a simple low-poly 3D render, every plank, cask, sail and wave made of a few large flat facets in plain, even colours, "
        "with no wood grain, no rope fibres, no cloth texture, nothing photographic. Everything stays at its place; only the shapes become better. It is the deck of our "
        "ship, loaded with booty, and a ship of our fleet sails close by. The other ship, left of the middle, is a fine three-master seen from the side, its bow to the right, with a long bowsprit and "
        "two jibs, three high rows of full cream-coloured sails and a dark brown hull with a row of gun ports; it fills the height from the horizon almost to the upper edge, and "
        "its hull shows whole above our rail. The sea is a deep green-blue of faceted waves, the sky a rich blue with three long, pale, faceted streaks of cloud. In front our plank deck "
        "and its rail with turned posts; a black cannon at the rail on the left; many casks with dark hoops in the middle, some lying, one standing; on the right a stout wooden "
        "bollard, crates, a tied bale and a small open chest of gold. Three thick brown ropes run across the left side as in image[1]: each starts at the upper left "
        "and goes steeply down to the right. Warm sunlight from the left. No people. "
    )},
}


def paint(n: int) -> None:
    spec = PICTURES[n]
    shown = [SENT / ("event_%d.png" % n)] + [REFS / name for name in spec.get("also", [])]
    scene_paint.paint("event_%d" % n, spec["prompt"], shown, PAINT / ("event_%d.jpg" % n), SHOTS)


def picture(n: int) -> np.ndarray:
    """The painted picture as events.jpg has it."""
    n = SAME.get(n, n)
    return scene_paint.finished(PAINT / ("event_%d.jpg" % n), PICTURES[n])


def compare(out: str) -> None:
    original = cv2.imread(str(ROOT / "assets/battle/events.png"))
    rows = []
    for n in range(11):
        old = cv2.resize(original[:, n * 240:(n + 1) * 240], SIZE, interpolation=cv2.INTER_NEAREST)
        shown = cv2.resize(cv2.imread(str(SENT / ("event_%d.png" % SAME.get(n, n)))), SIZE, interpolation=cv2.INTER_AREA)
        rows.append(np.hstack([old, shown, picture(n)]))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare(sys.argv[2])
    else:
        for number in sys.argv[2:]:
            paint(int(number))
