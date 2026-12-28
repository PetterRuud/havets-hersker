"""The start menu's and the hall of fame's faded drawings for Grafikk: ny (issue #67): the pirates on the
beach (DBACK1 and 2), painted anew after the original's, and the great cabin (the hall's picture), painted from our own
scene (tools/comfyui/papers_ny, issue #93), washed into the menu's paper as faintly as the original has them.
The help's (OBACK, issue #94) is made of two that were there: the book's galleon and the credits' pirate, where
the original has a ship at anchor and its pirates on the beach.

    PYTHON -I tools/comfyui/menu_ny/drawings.py sent             # what the painter is shown, to look at (free)
    PYTHON -I tools/comfyui/menu_ny/drawings.py paint [NAME]     # the ones missing in paint/ (15 credits each)
    PYTHON -I tools/comfyui/menu_ny/drawings.py mend [NAME]      # what MEND asks for, once (15 credits)
    PYTHON -I tools/comfyui/menu_ny/drawings.py wash [NAME]      # washes/NAME.png, for dialogs_ny.json

Afterwards dialogs_ny.py KIT_DIR menu_back menu_back2 menu_hall help_back. The painter is Tripo's banana_pro through the
signed-in `tripo` command line tool; the tasks are in tripo_made.json. To have one painted again, move its
pictures in paint/ (NAME.jpg, and NAME_first.jpg if it was mended) away first. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "boards_art"))
import make_art  # noqa: E402
import tripo_make  # noqa: E402

PAINT = HERE / "paint"
WASHES = HERE / "washes"
CABIN = HERE.parent / "papers_ny/paint/cabin.jpg"    # made from our own scene (papers_ny)
SHIP, PIRATE = [HERE.parent / "papers_ny/paint" / name for name in ("galleon.jpg", "pirate.jpg")]
SHOTS = ROOT / ".shots/menu67"
STYLE = HERE / "render/credits.png"     # the credits' captain, for the look
LOOK = (
    " Paint it as a clean low-poly 3D render with flat facets and crisp edges, the same style as the man in image[2] (take only the "
    "style from image[2], not the man, his cannon or his colours). All of it in one sepia tone, dark brown on pale parchment, like a "
    "print on old paper, softly lit, with clear light and dark shapes that read from afar. Keep the composition of image[1]: "
    "everything at the same place and size. No text, no title, no frame, no border, no flags, no wooden signs."
)
LEFT, RIGHT = (114, 150, 186, 223, 278, 314, 350, 387), (114, 150, 186, 223)   # the planks' tops
DRAWINGS = {
    # leave: the original's title, planks and flags (x, y, w, h), painted out before it is sent.
    "beach": {
        "src": "assets/menu/back.png",
        "leave": [[44, 6, 560, 100], [350, 108, 52, 146]] + [[34, y - 3, 198, 34] for y in LEFT] + [[406, y - 3, 200, 34] for y in RIGHT],
        "prompt": (
            "image[1] is an old, faded ink drawing with oblong blanks where it is lost: pirates landing on a beach. Draw the whole scene "
            "anew, without the blanks. In the lower right corner, large and close, a pirate crouches facing left: a cloth tied round his "
            "head with its ends hanging down his back, a big hooked nose, a long drooping moustache, bare muscular shoulder and arm, one "
            "bare foot forward, his fist round the hilt of a long curved cutlass whose blade sweeps down to the lower right. Behind him, "
            "further up at the right, three big pirates in loose shirts, breeches and boots stride to the left with drawn sabres, and a "
            "drummer follows them. In the middle, smaller and further away, a row of seven pirates runs along the beach with raised "
            "sabres. Behind them stand leaning palm trees, and at the left low bushes under a drifting cloud of gun smoke and, small on "
            "the horizon, a walled town with towers. The lower left and the whole middle foreground are plain, empty, pale sand, and the "
            "sky at the top is empty and pale."
        ),
    },
}


# The first beach had a giant third arm with a sword of its own by the crouching pirate, where the original's
# striding man is lost behind a plank, a second drum in the air, and palms cut off under the title. They are
# painted out (outlines in the answer's 2048 x 1536) and it is sent back to be finished.
MEND = {
    "beach": {
        "out": [
            [(1500, 735), (1440, 800), (1395, 900), (1378, 985), (1325, 995), (1335, 1085), (1425, 1150), (1590, 1205), (1578, 1165),
             (1555, 1120), (1560, 1085), (1600, 1075), (1630, 1040), (1618, 975), (1640, 925), (1690, 890), (1725, 872), (1722, 815),
             (1690, 822), (1655, 855), (1600, 800), (1555, 745)],
            [(1722, 800), (1770, 795), (1815, 830), (1865, 835), (1870, 960), (1815, 950), (1795, 890), (1740, 890)],
        ],
        "prompt": (
            "Finish image[1], a low-poly picture in one sepia tone, and keep everything else in it exactly as it is, at the same place and "
            "size. 1: the plain sand coloured patch between the big standing pirate and the crouching one is a hole: draw the standing "
            "pirate's two legs in dark breeches and boots down to the sand there, and sand, nothing else. 2: the crouching pirate at the "
            "lower right has exactly two arms. His near fist holds the hilt of one cutlass, and its blade sweeps from under the fist down to the "
            "lower right, as now. No other hand, arm or sword near him. 3: draw the drummer's legs whole. 4: the three palms at the "
            "left are cut off at the top: draw their whole crowns, with fronds rising above into the empty sky. The sky stays empty otherwise."
        ),
    },
}


def cleared(spec: dict) -> np.ndarray:
    """The original's drawing alone, on even paper, four times as large and with its dither smoothed."""
    orig = cv2.imread(str(ROOT / spec["src"]))[..., :3]
    hole = np.zeros(orig.shape[:2], np.uint8)
    for x, y, w, h in spec["leave"]:
        hole[y:y + h, x:x + w] = 1
    # The burnt edge of the sheet and the wood round it as well.
    hole[:24] = hole[-30:] = 1
    hole[:, :38] = hole[:, -42:] = 1
    grey = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY).astype(np.float32)
    good = (1 - hole).astype(np.float32)
    paper = cv2.GaussianBlur(grey * good, (0, 0), 40) / np.maximum(cv2.GaussianBlur(good, (0, 0), 40), 1e-4)
    keep = cv2.GaussianBlur(cv2.erode(1 - hole, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2)
    ratio = 1 + (np.where(hole > 0, 1.0, grey / paper) - 1) * keep
    ratio = cv2.GaussianBlur(ratio.astype(np.float32), (0, 0), 0.8)
    big = cv2.resize(1 + (ratio - 1) * 2.2, (2048, 1536), interpolation=cv2.INTER_CUBIC)
    return np.clip(np.float32([168, 205, 224]) * big[..., None], 0, 255).astype(np.uint8)


def sent(name: str) -> list:
    SHOTS.mkdir(parents=True, exist_ok=True)
    paths = [SHOTS / ("%s_sent.png" % name), SHOTS / "style.png"]
    cv2.imwrite(str(paths[0]), cleared(DRAWINGS[name]))
    style = cv2.imread(str(STYLE), cv2.IMREAD_UNCHANGED)
    if style.shape[2] == 4:
        a = style[..., 3:].astype(np.float32) / 255
        style = (style[..., :3] * a + np.float32([168, 205, 224]) * (1 - a)).astype(np.uint8)
    cv2.imwrite(str(paths[1]), style)
    return [str(p) for p in paths]


def paint(name: str) -> None:
    out = PAINT / (name + ".jpg")
    if out.exists():
        return
    raw = SHOTS / (name + "_answer.png")
    args = ["generate", "image-to-image"] + sent(name) + ["--prompt", DRAWINGS[name]["prompt"] + LOOK, "--model", "banana_pro",
                                                          "-p", "aspect_ratio=4:3", "-p", "size=2K"]
    tripo_make.note("menu_" + name, "image", {**tripo_make.run(args, ".png", str(raw)), "model": "banana_pro"})
    PAINT.mkdir(exist_ok=True)
    cv2.imwrite(str(out), cv2.resize(cv2.imread(str(raw)), (2048, 1536), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])


# The painter took "a hole" at its word and dug a pit in the sand there: its outline in the mended answer, and
# the crouching pirate's arm over it.
PIT = [(935, 995), (965, 950), (1128, 908), (1330, 902), (1450, 910), (1600, 922), (1660, 950), (1700, 1100), (1640, 1100), (1500, 1098),
       (1210, 1100), (1060, 1062), (1000, 1050)]
ARM = [(1640, 978), (1575, 1008), (1530, 1034), (1495, 1055), (1470, 1075), (1458, 1100), (1462, 1128), (1495, 1145), (1530, 1132),
       (1542, 1090), (1600, 1072), (1640, 1050), (1700, 1040), (1700, 960)]


def levelled(img: np.ndarray) -> np.ndarray:
    """The mended beach with the pit's sand smooth again, the boots and the arm over it kept."""
    lum = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.2)
    pit, arm = np.zeros(lum.shape, np.uint8), np.zeros(lum.shape, np.uint8)
    cv2.fillPoly(pit, [np.int32(PIT)], 1)
    cv2.fillPoly(arm, [np.int32(ARM)], 1)
    people = cv2.morphologyEx(((lum < 128) | ((arm > 0) & (lum < 172))).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(people)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] < 1500:
            people[labels == i] = 0
    people = cv2.dilate(people, np.ones((3, 3), np.uint8))
    pit = cv2.dilate(pit, np.ones((15, 15), np.uint8))
    # The sand from round the pit, smoothed over it; and the shade the boots stand in.
    known = ((pit == 0) & (lum > 185)).astype(np.float32)
    wide = cv2.GaussianBlur(known, (0, 0), 60)[..., None]
    sand = cv2.GaussianBlur(img.astype(np.float32) * known[..., None], (0, 0), 60) / np.maximum(wide, 1e-4)
    boots = people.copy()
    boots[:930] = 0
    boots[arm > 0] = 0
    boots[1060:] = 0
    shade = cv2.GaussianBlur(cv2.warpAffine(boots.astype(np.float32), np.float32([[1, 0, 25], [0, 1, 6]]), boots.shape[::-1]), (0, 0), 16, None, 6)
    sand *= (1 - 0.22 * shade)[..., None]
    a = cv2.GaussianBlur(((pit > 0) & (people == 0)).astype(np.float32), (0, 0), 1.0)[..., None]
    return np.clip(img * (1 - a) + sand * a, 0, 255).astype(np.uint8)


# How each is washed in. rect: where it goes on the 640 x 480 board; open: the power its darks are opened by; paper:
# the hundredth of its light that is the bare paper; depth: what its darkest and lightest hundredth make of the paper;
# ink: its outlines' (make_art.ink_lines); fade: how far in from the rect's sides, and from its top and bottom, it comes
# up out of the paper (units).
WASH = {
    "beach": {"rect": (0, 0, 640, 480), "paper": 97, "depth": (0.79, 1.02), "ink": 0.13, "fade": (34, 20)},
    "cabin": {"rect": (14, 10, 612, 459), "paper": 80, "open": 0.55, "depth": (0.74, 1.04), "ink": 0.0, "fade": (44, 36)},
}


# The help's two: rect as WASH's; the pirate's cannon is cut by the plank at y 442.
HELP_SHIP = {"rect": (16, 16, 372, 372), "paper": 88, "open": 0.62, "depth": (0.77, 1.03), "ink": 0.05, "fade": (56, 40)}
HELP_PIRATE = {"rect": (334, 214, 316, 237), "open": 0.6, "depth": (0.72, 1.0), "ink": 0.07}


def help_wash() -> None:
    board = np.ones((480 * 4, 640 * 4), np.float32)
    for spec, path in ((HELP_SHIP, SHIP), (HELP_PIRATE, PIRATE)):
        img = cv2.imread(str(path))
        x, y, w, h = [v * 4 for v in spec["rect"]]
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if img.shape[1] > w else cv2.INTER_CUBIC)
        there = np.ones((h, w), np.float32)
        if path == PIRATE:
            # Off his green, and the green's shine off his edges.
            blue, green, red = cv2.split(img.astype(np.float32))
            much = green - np.maximum(blue, red)
            there = cv2.GaussianBlur(1 - np.clip((much - 12) / 40, 0, 1), (0, 0), 1.0)
            img[..., 1] = np.minimum(green, np.maximum(blue, red)).astype(np.uint8)
            img = np.uint8(img * there[..., None] + 255 * (1 - there[..., None]))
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
    spec = WASH[name]
    img = levelled(cv2.imread(str(PAINT / "beach.jpg"))) if name == "beach" else cv2.imread(str(CABIN))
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


def mend(name: str) -> None:
    """The first answer (paint/NAME_first.jpg) with its faults painted out, finished by the painter."""
    first, out = PAINT / (name + "_first.jpg"), PAINT / (name + ".jpg")
    if first.exists() or name not in MEND:
        return
    img = cv2.imread(str(out))
    hole = np.zeros(img.shape[:2], np.uint8)
    for line in MEND[name]["out"]:
        cv2.fillPoly(hole, [np.int32(line)], 255)
    img[hole > 0] = (166, 202, 224)
    shown, raw = SHOTS / (name + "_mend.png"), SHOTS / (name + "_mended.png")
    cv2.imwrite(str(shown), img)
    if "look" in sys.argv:
        return
    args = ["generate", "image-to-image", str(shown), "--prompt", MEND[name]["prompt"], "--model", "banana_pro",
            "-p", "aspect_ratio=4:3", "-p", "size=2K"]
    tripo_make.note("menu_" + name + "_mended", "image", {**tripo_make.run(args, ".png", str(raw)), "model": "banana_pro"})
    out.rename(first)
    cv2.imwrite(str(out), cv2.resize(cv2.imread(str(raw)), (2048, 1536), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == "__main__":
    for each in sys.argv[2:] or (list(WASH) + ["help"] if sys.argv[1] == "wash" else list(DRAWINGS)):
        {"sent": sent, "paint": paint, "mend": mend, "wash": wash}[sys.argv[1]](each)
