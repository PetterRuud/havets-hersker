"""The mission letter's pictures with people and fire as they were painted for Grafikk: ny (GMPICS; issue #89, 2026-12-27).
The letter has missions_scenes.py's renders since 2026-12-29; kept for the fires that the news films (news_ny/fires.py) and
scene_paint.py's FIRE take from paint/. How it is done is in tools/comfyui/scene_paint.py.

    Blender -b -P tools/comfyui/missions_ny/missions_sent.py -- [NAME ...]       # what the painter is shown (free)
    PYTHON -I tools/comfyui/missions_ny/missions_paint.py paint NAME ...         # the ones missing in paint/ (15 credits each)
    PYTHON -I tools/comfyui/missions_ny/missions_paint.py compare OUT.jpg [N ...]  # the original beside the new

7, 8, 9 and 17 stand on one quay, as in the original: "quay" is painted first, and their people are put into it. 19 is 14
set on fire. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import scene_paint  # noqa: E402
from scene_paint import REFS, ROUGH, SHIPS, SIZE, STYLE  # noqa: E402

PAINT = HERE / "paint"
SENT = HERE / "render/sent"
SHOTS = ROOT / ".shots/missions_paint"
ON_QUAY = (
    "image[1] is the finished background: keep it exactly, the same ship, sails, sky, rail, crates and quay at the same places, in the same colours and the same crop. "
    "Put into it the people of image[2], a rough block model that only shows where they stand, how large they are and how they hold themselves; model them anew, nothing left of its "
    "blocks. From image[3] take only how a low-poly person is made, not the man, his clothes or his colours. The people: "
)
LIT = " They are lit from the left as the quay is, with soft shadows on the ground."
# The captain's coat below the belt, breeches and boots in the painted picture 7: his boots are as dark as the quay.
CAPTAIN_LEGS = [
    (1708, 1040), (1663, 1245), (1688, 1258), (1676, 1290), (1675, 1320), (1683, 1365), (1688, 1377), (1675, 1384), (1673, 1475), (1686, 1484), (1692, 1610), (1680, 1636),
    (1650, 1665), (1625, 1696), (1762, 1696), (1764, 1640), (1758, 1610), (1782, 1494), (1797, 1478), (1800, 1390), (1793, 1388), (1803, 1340), (1820, 1250), (1822, 1150),
    (1833, 1142), (1850, 1200), (1863, 1270), (1872, 1290), (1880, 1340), (1888, 1385), (1895, 1410), (1886, 1414), (1890, 1480), (1896, 1508), (1908, 1512), (1926, 1595),
    (1932, 1645), (1927, 1696), (2004, 1696), (1998, 1640), (1999, 1520), (2003, 1508), (2014, 1490), (2013, 1400), (2003, 1385), (2005, 1370), (2013, 1330), (2004, 1280),
    (2010, 1272), (2046, 1262), (2050, 1245), (2015, 1120), (1990, 1040)]
# on: the painted picture that is the background, image[1]. like: a painted picture whose people are the pattern. also: more pictures the painter is shown, from tools/comfyui/refs.
# style: other words than STYLE's. The rest is scene_paint.finished's.
# 21's second answer kept the great beams as plain blocks and its gallery in the air, where its first had them well made but a
# bare yard and walls of a few blocks: the first's beams, its tower and the gallery on its wall are laid over the second.
FORT_TOWER = [(812, 545), (1262, 1040), (1330, 1022), (1385, 965), (1442, 945), (1452, 1012), (1486, 1012), (1486, 720), (1546, 700), (1546, 640), (1500, 380), (900, 380), (812, 500)]
FORT_BEAMS = [
    ([(0, 807), (51, 816), (107, 805), (137, 853), (133, 803), (149, 800), (187, 837), (167, 920), (173, 960), (336, 1696), (0, 1696)], {"move": (1.05, 1.0, 0, 0)}),
    ([(147, 920), (283, 835), (357, 907), (300, 1020), (447, 1060), (504, 1053), (711, 1256), (707, 1287), (660, 1333), (687, 1380), (627, 1363), (667, 1416), (589, 1357), (587, 1411),
      (400, 1227), (267, 1087)], {"move": (1.0, 1.0, 0, 40)}),
    ([(300, 1017), (349, 920), (460, 693), (496, 607), (524, 524), (531, 573), (596, 509), (567, 627), (615, 593), (607, 653), (651, 620), (627, 693), (707, 595), (667, 707), (647, 800),
      (480, 1071)], {}),
    ([(109, 37), (285, 93), (290, 171), (200, 493), (183, 496), (157, 460), (133, 453), (100, 487), (73, 447), (27, 467), (0, 460), (0, 375)], {"move": (1.17, 1.17, 0, -45)}),
    ([(2031, 951), (2040, 933), (2127, 887), (2193, 900), (2493, 1287), (2511, 1307), (2347, 1696), (2125, 1696), (2140, 1660), (2173, 1587), (2343, 1313), (2307, 1357), (2033, 989)], {}),
]
PICTURES = {
    # Kapern: three ships close together, the left one burning under black smoke, the middle one bow on with fire at its side,
    # the right one a great ship broadside, firing: a row of glowing ports.
    "3": {"prompt": ROUGH + (
        "a sea fight by day. On the left a two-master burns from end to end, its bow to the right: ragged, scorched grey sails, small flames and glowing embers along the deck and up the rigging, "
        "black smoke from both masts drifting up to the left. In the middle, close, a ship comes straight towards us, its round bow high out of the water, under four grey sails, fire and "
        "brown smoke along its right side, dark smoke rising behind its sails. On the right the largest ship lies broadside to us, its stern at the right end, a reddish brown hull with a "
        "long, straight row of open gun ports that all flash yellow-orange as it fires; two tall masts with two rows of big, full, light grey sails each and a small mizzen, two white flags. Between it and the "
        "middle ship splinters of wood fly through the air over white splashes. They stand at the same places and are as large as now. A dark blue faceted sea, a rich blue sky with big white clouds. The "
        "flames are many curling tongues, not cones. "
    ) + SHIPS},
    # Pirat: a wanted poster close on the right, a small copy on a board at the left edge.
    "6": {"style": STYLE.replace("No text, no frame", "No readable letters, no frame"), "prompt": ROUGH + (
        "a wanted poster on a harbour quay by day. On the right, very close and filling more than half of the picture, hangs a large sheet of old yellow paper, tilted a little, its "
        "top edge rolled forward into a thick curl with a black iron nail through it, its side and lower edges torn and frayed. On it a fine drawing in brown ink, with hatching like an old engraving: head and "
        "shoulders of a grim old pirate captain with a long white beard, knitted brows, a large three-cornered hat with a feather, a coat with braids and fringed epaulettes. The drawing "
        "takes only the middle of the sheet, with wide empty paper round it. Below it five lines of tiny, wavy brown scrawl that nobody can read. At the left edge a small "
        "copy of the poster hangs on a brown wooden board on a post; above and behind it the high dark stern of a moored ship with a carved balcony rail and rigging. Between them, farther off, "
        "a ship with tall cream sails lies beyond the quay's rail of turned posts, with two casks by the rail; a brown cask lies on the quay close to the poster. Dark stone quay, blue sea, a blue "
        "sky with white clouds, warm light from the left."
    )},
    # The quay of 7, 8, 9 and 17 without anybody.
    "quay": {"prompt": ROUGH + (
        "an old harbour quay by day with nobody on it. Beyond the quay lies a great three-masted ship of about 1700, seen a little from behind: its bow with the bowsprit to the left, its high carved "
        "stern castle with windows, gilt and lanterns to the right, its dark brown hull half hidden by the quay. Its three tall masts, with round tops, yards, shrouds and stays, carry "
        "huge, full, cream-white sails that fill the picture from its left quarter to beyond the middle and run out over the upper edge. The quay is of dark, worn stone "
        "and lies in soft shade. Along its left edge, from the lower left corner inwards, runs a rail with turned wooden posts; before it stands a row of low wooden crates, two larger ones stacked at its inner "
        "end; beyond it on a lower jetty stand two small casks. On the right old brown casks with iron hoops lie in two rows, a long wooden chest on top of them. The middle and the whole lower right of the quay are "
        "empty. Bright blue sea with the horizon at half the height, as now; a rich blue sky with long white faceted clouds. Warm sunlight from the left."
    )},
    # Mann: the captain. He came the wrong way round, hand on hip to the right, and too far to the right.
    "7": {"on": "quay", "also": ["captain_half.png"], "stood": {"by": -150, "mirror": True, "outline": CAPTAIN_LEGS}, "prompt": ON_QUAY + (
        "one proud captain of about forty-five, standing right of the middle, cut off by the lower edge at his shins, his face turned a little to the right, weathered, with a brown moustache. A very wide, "
        "flat, black felt hat; a close-fitting grey-green coat buttoned up to its high collar, its skirt to the middle of his thighs, golden epaulettes, a dark belt with a buckle, broad turned-back "
        "cuffs; blue breeches, high black boots. The hand on the left of the picture is on his hip, the elbow out; the other arm reaches out and down, its hand resting on the cup hilt of a long, thin "
        "rapier that stands upright on its point beside him."
    ) + LIT},
    # Frau: the lady with the fan.
    "8": {"on": "quay", "also": ["captain_half.png"], "stood": {"by": 330}, "prompt": ON_QUAY + (
        "one elegant lady of about 1650, standing right of the middle, seen from the front, cut off by the lower edge, her head almost at the upper edge. A calm, handsome, natural face that looks at us; blond "
        "hair pinned up in a wreath of thick curls round her head; a narrow blue necklace. A wide court gown: a neckline from shoulder to shoulder edged with dark blue lace, short puffed sleeves, a "
        "golden-brown front from the bodice down to the hem, over it to both sides a wide, shining light blue satin skirt with broad borders of dark blue ruffles; the skirt spreads until it is twice as "
        "wide as her shoulders. White gloves to above the elbow. The hand on the left of the picture holds an open, dark brown pleated fan up beside her shoulder; the other arm hangs down, a little away from the skirt."
    ) + LIT},
    # Gruppe: two musketeers, a man in blue, a younger one, a sailor. Shown the block figures, the painter kept them.
    "9": {"on": "quay", "like": "7", "prompt": (
        "image[1] is the finished background: keep it exactly, the same ship, sails, sky, rail, crates, casks and quay at the same places, in the same colours and the same crop. Put five men into it. image[2] is "
        "another picture of the same series: its captain shows how finely people are modelled here, their faces, hands, folds, belts and boots; he himself is not in this picture. The five wait on the quay to be "
        "hired, in easy, natural postures, turned a little to each other, each with a face of his own, all seen whole from hat to boots, no one taller than two thirds of the picture. In front two musketeers in wide "
        "black felt hats, green jackets to the hips with white collars and broad white cuffs, a brown leather strap slanting over the breast, brown breeches and high black boots: one stands exactly in the middle of the "
        "picture, a hand on his hip; the other, darker, with long brown hair, stands at three quarters of its width; their boots almost touch the lower edge. Between these two, farther back, a man in a loose blue shirt, "
        "white breeches and a grey hat, and half hidden behind him a shorter young man in a dark green jacket. At the right, before the casks, a sailor in a blue-and-white striped shirt, long dark trousers "
        "and a blue cap leans with one arm on the chest."
    ) + LIT},
    # Werft: the bare hull on the slip.
    "14": {"prompt": ROUGH + (
        "a shipyard by day: a new, dark brown ship's hull of about 1700 stands on the slip, seen from a little above, its round, planked bow with a strong curved stem close to us and to the right, its high stern with a "
        "lantern far to the left. Three tall bare masts with shrouds run out over the upper edge; on the yards the cream-white sails are furled in thick bundles, one long yard across the top of the picture, a slanting one on "
        "the left mast, and one low under the bowsprit, which points up to the right. Along the side of the hull that faces us stands a row of seven tall wooden posts, each with a slanting shore at "
        "its foot. On both sides dark wooden piers: in the lower left corner many crates and casks, one cask lying on top; at the right edge more casks and crates, stacked. Between the piers a "
        "strip of blue water under the bow. The hull, the posts and the piers stand at the same places as now. Behind it the calm blue sea with the horizon as high as now, and a pale, light blue sky full of soft white and "
        "grey faceted clouds. No people."
    )},
    # Ausruestung: soldiers behind their guns. The first answer kept the block figures; the second puts men in their place.
    "17_first": {"on": "quay", "also": ["captain_half.png"], "prompt": ON_QUAY.replace("the same ship, sails, sky, rail, crates and quay", "the same ship, sky, rail and quay") + (
        "eight soldiers in a loose row from the middle to the right edge, smaller the farther they stand: wide black felt hats, dark green coats to the knee, white collars, belts, brown breeches, boots; the "
        "first has a hand on his hip. Before them on the quay lie four long, heavy, black iron cannon on low wooden carriages with small wheels, side by side, pointing down to the right, as in image[2]. The "
        "casks, the chest and the crates of image[1] on the right and before the rail are gone; instead big dark casks lie in two rows in the lower left corner. The ship's sails are now of a dull greyish "
        "violet. The whole lower half with the guns, the casks and the men's legs lies in deep brown shade."
    )},
    "17": {"on": "17_first", "like": "9", "prompt": (
        "image[1] is a nearly finished picture: keep its ship, sails, sky, sea, rail, quay, the casks in the lower left, the view and the crop exactly. But its eight soldiers are wooden dolls and its guns rough "
        "blocks: model both anew. image[2] is another picture of the same series: its musketeer with the black hat shows how the soldiers look and how finely people are modelled here, the "
        "face, the hands, the folds, the belt and the boots; nothing else is taken from it. Eight soldiers stand BEHIND the row of guns, which hide their boots: the first and "
        "largest a little left of the middle, a hand on his hip, the others to the right of him up to the right edge, smaller the farther off they are, in a loose row with uneven gaps, each with his own face and "
        "posture, some with an arm on a belt, some turned to each other. All wear wide black felt hats, dark green coats to the knee, white collars and cuffs, brown leather belts, brown breeches. No man stands in front of "
        "the guns. The four guns lie side by side at the same places as now: long, round, tapering barrels of black iron with rings, a knob at the breech and trunnions, on low, stepped, dark wooden ship's "
        "carriages with small wheels. The whole lower half of the picture, the guns, the casks and the men's legs, lies in deep, dark brown shade; the men's faces and shoulders get soft light from the left."
    )},
    # Moral: the mutiny, black against a red evening.
    "18": {"also": ["captain_half.png"], "red": (0.55, 1.55), "prompt": ROUGH + (
        "mutiny on a ship at sunset: the men are nearly black silhouettes against the sky. In the middle, larger than all others and cut off at the waist, a broad-shouldered bareheaded man seen from behind, who "
        "throws his LEFT arm straight up beside the mast, the hand open. Left of him the thick mast with its round top, a long yard slanting across the whole upper part of the picture from the left edge up to the "
        "right, shrouds with ratlines on the left. From the yard, right of the middle, a hanged man hangs small and limp on a rope, his head bent. At the left edge a man leans in from the "
        "shrouds, seen from the side. Along the lower edge the heads of more men; on the right one in a helmet who holds up a long broad sword; between them a halberd, a spear and a curved sickle on a pole. "
        "Thin glowing orange edges on heads and shoulders. The sky is a dark, dull red-brown above with heavy, dark, faceted clouds lit red from below, and deep orange only low at the horizon. From image[2] take "
        "only how a low-poly person is made, with natural shoulders, arms, hands and cloth; not the man, none of his colours."
    )},
    # Brandwerft: the yard of 14 on fire.
    "19": {"on": "14", "prompt": (
        "Keep image[1] exactly as it is, the same ship, posts, piers, casks, crates, sea and crop, and set the shipyard on fire. Along the whole deck of the ship, from the stern to the bow, burns a low, wide "
        "line of yellow and orange fire behind the rail, many curling tongues of flame, not cones, licking up round the feet of the masts. On the left pier behind the casks and on the right pier on the "
        "casks burn two more fires. Great, soft, blue-grey and dark grey faceted clouds of smoke rise from all of them and drift up to the left across the masts and the sky, so that the sky shows only in part. "
        "The fire throws warm orange light on the masts, the furled sails, the deck and the nearest casks; the hull's side stays dark brown. No people."
    )},
    # Brandproduktion: a works burning at dusk.
    "20": {"prompt": ROUGH + (
        "a burnt-down works in the open country at dusk. On the left the stump of a black, charred wall with a tall post, and beside it a high fire that roars up into the "
        "air in long, thin, orange tongues with sparks. From there to the right a long, low, open timber frame of posts, beams and cross braces, charred and half fallen, in two rows, orange fire glowing "
        "behind and between the timbers; in its middle a slender lattice tower, twice as high, leaning a little, and right of the tower the black ruin of a small house. On the dark, "
        "trampled ground before it many burnt beams lie scattered flat, with a few glowing embers, and the fire's light falls on the ground. The frame, the tower and the fire stand at the same places and are as large as now. A "
        "great, heavy sky takes the upper two thirds: long, dark grey and violet-grey faceted clouds in level streaks with paler gaps. The flames are many curling tongues, not cones. No people."
    )},
    # Brandfestung: the fort in ruins, seen through its broken wall. The box after a battle has the pattern of its stonework.
    "21": {"also": ["../battle/boards/paint/event_7.jpg"], "wiped": [((40, 455, 100, 640), 0.085), ((540, 455, 1600, 640), 0.10)],
           "first_wiped": [((180, 455, 605, 640), 0.085), ((600, 455, 1600, 640), 0.16)],
           "mend": [([(478, 566), (672, 566), (706, 640), (706, 800), (420, 800)], (-310, 0), False), ([(500, 508), (668, 508), (694, 540), (668, 560), (490, 560)], (330, -20), False), ([(606, 460), (690, 460), (690, 492), (606, 492)], (0, 34), False),
                    ([(0, 560), (120, 560), (160, 800), (160, 1000), (0, 1000)], (205, 0), False)],
           "laid": [(FORT_TOWER, {"loose": 0, "warm": ((1700, 1010), 760)})] + FORT_BEAMS, "prompt": ROUGH + (
        "a fort shot to ruins, under a dark evening sky. We stand close before its outer wall and look through a wide breach into the yard. The wall is of many small, rough, dark grey stones in uneven courses, each one "
        "chipped and a little out of line, with ragged, broken edges: at the left it stands almost as high as the picture and falls away in steps to the breach, at the right it is lower. Great, splintered brown beams have fallen over the left part "
        "and lean against it, one hangs down over its top at the upper left corner; over the right part hangs a long, pale, squared stone beam, snapped in the middle. In the yard beyond stand a round stone tower with "
        "battlements, left of it a long, battered wall with a broken wooden gallery along its top, right of it the shell of a burnt-out house with fallen roof timbers and one fire among them, whose light falls on "
        "the ground and the stones near it. At the right edge the plain black side of a building. In the breach heaps of small rubble, hewn stones and planks. Thin smoke. The sky is of heavy, dark violet-grey faceted clouds. "
        "Take from image[2] only how its stone walls, rubble and splintered beams are made, not its places or its light. Dark grey, stone and brown; only the fire glows. The flame is of curling tongues, not cones. No people."
    )},
}


def paint(name: str) -> None:
    spec = PICTURES[name]
    shown = [PAINT / ("mission_%s.jpg" % spec["on"])] if "on" in spec else []
    if "like" in spec:
        shown.append(PAINT / ("mission_%s.jpg" % spec["like"]))
    elif name != "19":
        shown.append(SENT / ("mission_%s.png" % name.split("_")[0]))
    shown += [REFS / ref for ref in spec.get("also", [])]
    scene_paint.paint("mission_" + name, spec["prompt"], shown, PAINT / ("mission_%s.jpg" % name), SHOTS, spec.get("style", STYLE))


def picture(name: str) -> np.ndarray:
    """The painted picture as the sheet has it."""
    return scene_paint.finished(PAINT / ("mission_%s.jpg" % name), PICTURES[name])


def compare(out: str, names: list[str]) -> None:
    original = cv2.imread(str(ROOT / "assets/map/mission_pictures.png"))
    rows = []
    for name in names or [n for n in PICTURES if n != "17_first" and (PAINT / ("mission_%s.jpg" % n)).exists()]:
        k = (7 if name == "quay" else int(name)) - 1
        x, y = k % 7 * 240, k // 7 * 144
        old = cv2.resize(original[y:y + 144, x:x + 240], SIZE, interpolation=cv2.INTER_NEAREST)
        rows.append(np.hstack([old, picture(name)]))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare(sys.argv[2], sys.argv[3:])
    else:
        for wanted in sys.argv[2:]:
            paint(wanted)
