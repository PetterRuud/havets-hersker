"""The painted harbor's fort in the original's seven sizes (issue #66): HFORT1..7, picked by the fort's
level / 2 (FUN_00045910), each intact, in five damage stages, in scaffolding and in ruins.

    PYTHON -I tools/comfyui/fort_sizes.py paint [N ...]       # the intact forts that are missing (paid)
    PYTHON -I tools/comfyui/fort_sizes.py states [N ...]      # their damage, scaffolding and ruin (paid)
    PYTHON -I tools/comfyui/fort_sizes.py patches [N ...]     # the game's patches and lit twins from them
    PYTHON -I tools/comfyui/fort_sizes.py sheet OUT.jpg       # every patch over the harbor, beside HFORT

The paint is Tripo's image-to-image (banana_pro at 2K, 15 credits a picture) through the signed-in
`tripo` command line tool, on a 4:3 crop of the user's harbor picture round its castle, with the
original's own picture as the second image. The user's castle is HFORT5 (a pair of towers at the left,
one at the front right, one at the back right, the roof on the left); HFORT3, 4, 6 and 7 stand on the
same ground plan, so they are edits of it (3 of 4's answer, 7 of 6's: START), while the wooden 1 and 2
are painted over the kontor's renders of them (map_markers/town_models.py) on the bare hill. The painter
fills about half its frame whatever it is asked, so VIEW's frame is what makes a fort small. Size 0 is
the site with no fort ("none"), and HFORT0 chunk 1, a new fort's building site ("building").

The states come four to a picture: the intact fort's crop two by two, painted after the original's
frames laid out the same way (STATES). The answers are kept in refs/fort_sizes/, as JPEGs 2048 wide;
one already there is skipped, so move it away to have it anew. The full harbor pictures in between are
made from them in .shots/fort_sizes/full/, so run paint and states before patches on a new machine.

Each answer is lined up on the crop (SIFT on what did not change, a homography) at SHARP times the
picture's pixels and then averaged down, colour-matched on the ground round the fort, and set into the
picture where it differs from it (inside the box FORT), so the rest, the storm's sky too, stays its own.
A patch (assets/harbor/ny/fort/N/STATE.png, Harbor.fort_patch) is the whole picture's size, clear but where
it differs from the harbor's; its _lit twin is a quarter brighter with a thin warm line round the fort, as
the kontor's and the yard's had. The harbor is another since 2026-12-29 (harbor_ny/): the forts are used by
map_markers/view_paint.py, for the picture on the cards, and patches and sheet have no picture to lie on.
PYTHON is ~/Developer/ComfyUI/.venv (opencv-python-headless).
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import tripo_make  # noqa: E402

REFS = os.path.join(HERE, "refs", "fort_sizes")
ORIGINALS = os.path.join(ROOT, "assets", "harbor")
OUT = os.path.join(ROOT, "assets", "harbor", "ny", "fort")
FULL = os.path.join(ROOT, ".shots", "fort_sizes", "full")
SIZES = [0, 1, 2, 4, 3, 5, 6, 7]   # in the order they are painted
OWN = 5
START = {3: 4, 7: 6}            # painted from another fort's answer
# The 4:3 crop each fort is painted in, file pixels of the 1024 x 768 picture.
CASTLE_VIEW = (240, 131, 320, 240)
VIEW = {0: (290, 196, 200, 150), 1: (305, 211, 164, 123), 2: (300, 196, 200, 150)}
FORT = (300, 162, 191, 164)     # the box a fort may fill, file pixels: from the beach to the kontor
BOXES = {0: (302, 236, 156, 90), 1: (312, 205, 146, 121)}   # a smaller one for what is small
ANIMAL = (456, 302, 36, 26)     # and what grazes in its corner, left alone
CHANGED = 9                     # a patch covers what differs from the picture by more than this
FEATHER = 1.5
SHARP = 4
FOOT = (400, 304)               # the middle of the castle's foot, file pixels
RENDERED = {1: (82, -13), 2: (104, 0)}   # the renders' widths and how far aside they stand, file pixels
# The states of a sheet, row by row, and the original's frame each follows.
STATES = {
    "a": ["stage1", "stage2", "stage3", "stage4"],
    "b": ["stage5", "ruin", "building", "intact"],
}

# What the painter got wrong in a sheet, set right from another of its states: (state to take it from,
# the box in file pixels). A red roof over the whole yard of 3, and a stone floating in the yard of 4.
MEND = {(3, "stage2"): ("stage1", (359, 231, 50, 32)), (4, "stage1"): ("intact", (364, 248, 24, 17))}
# In the last stage and the ruin nothing of a stone fort stands higher than its walls (HFORT's frame 5),
# but the painter left the towers' stumps: they are cut along a ragged line about this file row.
LOW = 241

KEEP = (
    " Keep everything else in image[1] exactly as it is and where it is: the hills, the trees, the sand squares, "
    "the wall, the shore, the house and the animal. Same camera and framing, the same clean low-poly 3D style with "
    "flat facets, the same soft light and shadow. No text."
)
EDIT = (
    "Edit image[1], a low-poly 3D harbor landscape with a grey stone castle: a pair of round towers at its left corner (one "
    "in front of the other), one tower at the front right corner, one tower at the back right corner, and a red gable "
    "roof inside at the left. {change} image[2] is an old pixel drawing of the castle as it shall be; follow its "
    "towers and roofs. The castle keeps its exact size, place, outline and ground plan, its front wall with the two arched "
    "niches and its battlements." + KEEP
)
WOODEN = (
    "Edit image[1], a low-poly 3D landscape with a rough grey-yellow model of a small fort in its middle. Paint that model anew as {look}. "
    "image[2] is an old pixel drawing of the fort: follow its towers, their places and heights, and its roof. The fort "
    "keeps the exact size, place and height of the model in image[1]; it does not grow." + KEEP
)
TIMBER = "weathered, dull grey-brown timber logs, as dark as the tree trunks and piers of such a harbor, not yellow and not orange"
LOOK = {
    "none": "Edit image[1], a low-poly 3D harbor landscape. Take the grey stone castle away, with its shadow, as if it had never been "
            "there: smooth, gently faceted green grass where it stood, the row of dark fir trees on the hill behind it running on, and the whole "
            "corner of the flat sand-coloured field behind it to be seen, with clean straight edges." + KEEP,
    "building": "Edit image[1], a low-poly 3D landscape. In the middle of the grass set the building site of a small wooden fort, as large as "
                "in image[2], an old pixel drawing of it: a square of thin upright wooden poles and a half-raised palisade of low posts, one "
                "corner towards us, a taller frame of poles at its left corner, a stack of light timber lying at its left foot, and small heaps of "
                "white stones and dark earth to the right. Everything is of " + TIMBER + ", the fresh poles a little lighter. It takes up "
                "less than half of the picture's width." + KEEP,
    1: WOODEN.format(look="a compact wooden frontier fort of upright " + TIMBER + ", one corner of it towards us: "
                          "two high palisade walls meeting at that front corner, each topped by a wooden parapet, one single square log "
                          "watchtower standing in the front corner and rising to nearly twice the height of the walls with a "
                          "wooden parapet and no roof, and a dark gabled wooden hall rising above the wall at the left. No "
                          "other tower, no stone"),
    2: WOODEN.format(look="a compact wooden frontier fort of upright " + TIMBER + ", one corner of it towards us: two "
                          "high palisade walls meeting at that front corner, each topped by a wooden parapet, exactly two square log "
                          "watchtowers with wooden parapets and no roofs, one standing in the front corner and one at the far "
                          "right corner, both rising to nearly twice the height of the walls, and a red gable roof "
                          "rising above the right wall between them. No other tower, no stone"),
    # The rear left tower stayed though the prompt takes it away, which is HFORT4's castle.
    4: EDIT.format(change="Take away the rear one of the two left towers, so one single tower stands at the left front corner, and "
                          "take away the back right tower, so exactly two towers are left, both at the front. Take away the red "
                          "roof at the left and set it instead inside the far right corner, above the right wall."),
    6: EDIT.format(change="Add one single tower more: a round tower of the same kind and thickness standing on the back wall right behind the red roof, "
                          "left of the middle. Its top is level with the top of the back right tower, no higher. All the four "
                          "towers that are there keep their exact height and place, so there are exactly five towers."),
    7: "Edit image[1], a low-poly 3D harbor landscape with a grey stone castle with six towers, roughly edited by hand. Clean it up. On the "
       "back wall between the tower behind the roof and the back right tower another tower was roughly pasted: make it stand there properly, "
       "behind the wall. Then make the castle magnificent: all its walls and all six towers of clean, warm white stone, the "
       "crenellated top of every one of the six towers gilded all over in shining gold, its roof dark red. Add a second dark red gable roof "
       "inside, to the right, just behind the front right tower. image[2] is an old pixel drawing of the castle as it shall be. "
       "Everything of the castle but this keeps its exact size, place, height, colours and ground plan." + KEEP,
}
SHEET = (
    "image[1] is a sheet of the same low-poly 3D picture four times, two by two. Paint the fort in it anew in {how} "
    "image[2] is an old pixel drawing of the same fort in the same four states laid out the same way: follow how much of it stands in each. {states} "
    "The fort keeps its place and width in all of them, and what still stands keeps its shape and colours. Keep the clean "
    "low-poly 3D style with flat facets. Keep all the ground, trees, houses, shore and the framing of all four pictures "
    "exactly as they are, and the sheet two by two with no lines between. No fire, no smoke, no text."
)
SHEETS = {
    "a": SHEET.format(how="all four, more and more damaged by cannon fire.", states=(
        "Top left: light damage, the tops of the towers chipped. Top right: the tower tops broken off, the roof holed. Bottom left: heavy "
        "damage, the towers cut shorter, gaps in the walls, the roof mostly gone. Bottom right: very heavy damage, the "
        "towers broken down almost to the height of the walls, the walls jagged, no roof. A little {rubble} lies at the "
        "foot, more in each. The yard inside the walls is open: there is no roof but the one that image[1] shows.")),
    # Its first two cells hold the fort of stage 4 already: from the whole fort, the painter left more standing
    # than there. (1b and 2b were painted from the whole fort, and came out low.)
    "b": SHEET.format(how="three of them.", states=(
        "The two at the top show it badly shot to pieces; break it down much further. Top left: every single tower is broken off below the top "
        "of the walls and the walls are down to half their height, so only low jagged stumps are standing, as in image[2], "
        "no roof, no tower at the back, {rubble} round them. Top right: the very same low stumps, burnt out and blackened with soot. "
        "Bottom left: the whole undamaged fort being built higher, behind a scaffolding of light yellow wooden poles, planks and "
        "ladders, a few piles of timber and stone at its foot. Bottom right: leave it exactly as it is.")),
}
RUBBLE = {1: "splintered, charred timber", 2: "splintered, charred timber", 7: "broken white stone"}


def picture(name: str) -> np.ndarray:
    """The harbor picture as it was when the forts were painted over it (its shore was mended afterwards):
    the answers line up on that one."""
    return cv2.imread({"stage0": os.path.join(HERE, "refs", "harbor_bare_with_seam.png")}[name])


def crop(full: np.ndarray, size: int) -> np.ndarray:
    x, y, w, h = VIEW.get(size, CASTLE_VIEW)
    return full[y:y + h, x:x + w]


def fort_box(size: int) -> np.ndarray:
    """Where a patch may paint, as a mask of the whole picture."""
    box = np.zeros((768, 1024), np.uint8)
    x, y, w, h = BOXES.get(size, FORT)
    box[y:y + h, x:x + w] = 1
    x, y, w, h = ANIMAL
    box[y:y + h, x:x + w] = 0
    return box


def original(size: int, state: str) -> np.ndarray:
    """HFORT's frame for a state on a plain ground, enlarged with its pixels kept."""
    if state == "none":
        return np.full((672, 896, 3), (110, 160, 120), np.uint8)
    if state in ("building", "ruin"):
        rgba = cv2.imread(os.path.join(ORIGINALS, "fort%d_%s.png" % (size, {"building": "build"}.get(state, state))), cv2.IMREAD_UNCHANGED)
    else:
        frame = 0 if state == "intact" else int(state[-1])
        rgba = cv2.imread(os.path.join(ORIGINALS, "fort%d_damage.png" % size), cv2.IMREAD_UNCHANGED)[:, frame * 101:(frame + 1) * 101]
    canvas = np.full((84, 112, 3), (110, 160, 120), np.float32)
    alpha = rgba[..., 3:].astype(np.float32) / 255
    canvas[9:76, 5:106] = canvas[9:76, 5:106] * (1 - alpha) + rgba[..., :3] * alpha
    return cv2.resize(canvas.astype(np.uint8), None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)


def two_by_two(cells: list) -> np.ndarray:
    return np.vstack([np.hstack(cells[:2]), np.hstack(cells[2:])])


def keep(name: str, answer: np.ndarray) -> None:
    size = (2048, round(answer.shape[0] * 2048 / answer.shape[1]))
    cv2.imwrite(os.path.join(REFS, name + ".jpg"), cv2.resize(answer, size, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 93])


def ask(name: str, sent: np.ndarray, guide: np.ndarray, prompt: str) -> np.ndarray:
    out = os.path.join(REFS, name + ".jpg")
    if not os.path.exists(out):
        paths = []
        for part, image in (("sent", sent), ("guide", guide)):
            path = os.path.join(ROOT, ".shots", "fort_sizes", "%s_%s.png" % (name, part))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            cv2.imwrite(path, image)
            paths.append(path)
        args = ["generate", "image-to-image"] + paths + ["--prompt", prompt, "--model", "banana_pro", "-p", "aspect_ratio=4:3", "-p", "size=2K"]
        raw = os.path.join(ROOT, ".shots", "fort_sizes", name + "_answer.png")
        tripo_make.note("harbor_fort_" + name, "image", {**tripo_make.run(args, ".png", raw), "model": "banana_pro"})
        keep(name, cv2.imread(raw))
    return cv2.imread(out)


def line_up(answer: np.ndarray, size: int, onto: np.ndarray, sharp: bool = False) -> np.ndarray:
    """The answer on the pixels of the crop onto, in its colours, averaged down from SHARP times as many (sharp: not
    averaged down)."""
    big = cv2.resize(onto, None, fx=SHARP, fy=SHARP, interpolation=cv2.INTER_CUBIC)
    # What stands in the fort's box has changed: it does not count for the line-up.
    free = crop(fort_box(size), size) == 0
    outside = cv2.resize(free.astype(np.uint8) * 255, None, fx=SHARP, fy=SHARP, interpolation=cv2.INTER_NEAREST)
    # What the answer is if its frame is the crop's: close already, and all there is to go by with few matches.
    plain = np.float32([[big.shape[1] / answer.shape[1], 0, 0], [0, big.shape[0] / answer.shape[0], 0], [0, 0, 1]])
    near = cv2.warpPerspective(answer, plain, (big.shape[1], big.shape[0]), flags=cv2.INTER_AREA)
    sift = cv2.SIFT_create(8000)
    k1, d1 = sift.detectAndCompute(cv2.cvtColor(cv2.resize(answer, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), outside if size in VIEW else None)
    k2, d2 = sift.detectAndCompute(cv2.cvtColor(big, cv2.COLOR_BGR2GRAY), None if size in VIEW else outside)
    good = [m for m, other in cv2.BFMatcher().knnMatch(d1, d2, k=2) if m.distance < 0.75 * other.distance]
    src = np.float32([k1[m.queryIdx].pt for m in good])
    dst = np.float32([k2[m.trainIdx].pt for m in good])
    hom, inliers = cv2.findHomography(src, dst, cv2.RANSAC, 1.5 * SHARP) if len(good) >= 8 else (None, None)
    count = int(inliers.sum()) if hom is not None else 0
    corners = np.float32([[[0, 0]], [[big.shape[1], 0]], [[big.shape[1], big.shape[0]]], [[0, big.shape[0]]]])
    moved = float(np.abs(cv2.perspectiveTransform(corners, hom) - corners).max()) / SHARP if hom is not None else 0.0
    print("  lined up on %d of %d matches, a corner moved %.1f pixels" % (count, len(good), moved))
    full = plain if hom is None or count < 25 or moved > 20 else hom.astype(np.float32) @ plain
    warp = cv2.warpPerspective(answer, full, (big.shape[1], big.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    large = warp.astype(np.float32)
    warp = cv2.resize(warp, (onto.shape[1], onto.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)
    # The colours are fitted on the ground that both have, round the box.
    ring = free & (np.abs(warp - onto).max(-1) < 40)
    for c in range(3):
        slope, offset = np.polyfit(warp[..., c][ring], onto[..., c][ring].astype(np.float32), 1)
        warp[..., c] = warp[..., c] * slope + offset
        large[..., c] = large[..., c] * slope + offset
    return np.clip(large if sharp else warp, 0, 255)


def cover(new: np.ndarray, base: np.ndarray, size: int) -> np.ndarray:
    """How much of each pixel of the whole picture is new, 0..1: what changed, its holes filled, a soft edge."""
    apart = cv2.GaussianBlur(np.abs(new.astype(np.float32) - base.astype(np.float32)).max(-1), (0, 0), 1.0)
    m = ((apart > CHANGED) & (fort_box(size) > 0)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] >= 60:
            keep[labels == i] = 1
    keep = cv2.dilate(keep, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(keep.astype(np.float32), (0, 0), FEATHER)


def set_in(answer: np.ndarray, size: int, base: np.ndarray) -> np.ndarray:
    """The harbor picture base with the answer's fort laid over it where they differ."""
    new = base.astype(np.float32)
    crop(new, size)[:] = line_up(answer, size, crop(base, size))
    m = cover(new, base, size)[..., None]
    return np.clip(base * (1 - m) + new * m, 0, 255).astype(np.uint8)


def base_of(size: int) -> np.ndarray:
    """What a fort is painted over: the user's harbor, or the bare hill for the two of wood."""
    return cv2.imread(source(0, "none")) if size in RENDERED else picture("stage0")


def to_paint(size: int) -> np.ndarray:
    """base_of, for the wooden forts with the kontor's render standing on it at their size."""
    base = base_of(size)
    if size not in RENDERED:
        return base
    render = cv2.imread(os.path.join(ORIGINALS, "ny", "x4", "fort%d_damage.png" % size), cv2.IMREAD_UNCHANGED)[:, :404].astype(np.float32)
    ys, xs = np.nonzero(render[..., 3] > 250)
    width, aside = RENDERED[size]
    share = width / (xs.max() - xs.min())
    move = np.float32([[share, 0, FOOT[0] + aside - share * (xs.max() + xs.min()) / 2], [0, share, FOOT[1] - share * ys.max()]])
    render[..., :3] *= render[..., 3:] / 255
    render = cv2.warpAffine(cv2.GaussianBlur(render, (0, 0), 0.4 / share), move, (base.shape[1], base.shape[0]), flags=cv2.INTER_LINEAR)
    return np.clip(base * (1 - render[..., 3:] / 255) + render[..., :3], 0, 255).astype(np.uint8)


def source(size: int, state: str) -> str:
    return os.path.join(FULL, "fort%d_%s.png" % (size, state))


def intact(size: int) -> np.ndarray:
    return picture("stage0") if size == OWN else cv2.imread(source(size, "intact"))


def frame(size: int) -> np.ndarray:
    """An intact fort's crop as large as the painter takes it: its own answer where there is one."""
    if size == OWN:
        return cv2.resize(crop(picture("stage0"), size), (2048, 1536), interpolation=cv2.INTER_LANCZOS4)
    return cv2.resize(cv2.imread(os.path.join(REFS, "%d.jpg" % size)), (2048, 1536), interpolation=cv2.INTER_AREA)


def sketch(size: int) -> np.ndarray:
    """START's answer with the change drawn on it by hand, as the painter would neither take a tower away
    nor add one when only told to: for 3 the rear left tower cut out down to the wall, for 7 a copy of
    the tower behind the roof set in the middle of the back wall. Places in the 2048 x 1536 frame."""
    rough = frame(START[size])
    mask = np.zeros(rough.shape[:2], np.float32)
    if size == 3:
        tower = [(552, 480), (714, 480), (714, 538), (640, 543), (636, 632), (655, 652), (658, 772), (600, 744), (594, 764), (556, 764), (552, 582)]
        other = cv2.resize(cv2.imread(os.path.join(REFS, "none.jpg")), (2048, 1536), interpolation=cv2.INTER_AREA)
        cv2.fillPoly(mask, [np.int32(tower)], 1)
    else:
        tower = np.int32([(928, 422), (985, 414), (1062, 426), (1062, 495), (1046, 525), (1046, 738), (950, 738), (950, 540), (928, 505)])
        aside = (278, 22)
        other = cv2.warpAffine(rough, np.float32([[1, 0, aside[0]], [0, 1, aside[1]]]), (2048, 1536))
        cv2.fillPoly(mask, [tower + np.int32(aside)], 1)
    mask = cv2.GaussianBlur(mask, (0, 0), 1.5)[..., None]
    rough = (rough * (1 - mask) + other * mask).astype(np.uint8)
    if size == 3:
        # The battlements of the wall that the tower stood on.
        for x in (600, 620, 640):
            y = 744 + (x - 600) * 0.48
            merlon = np.int32([(x, y - 15), (x + 11, y - 10), (x + 11, y + 9), (x, y + 4)])
            cv2.fillPoly(rough, [merlon], (118, 128, 143), cv2.LINE_AA)
    return rough


def paint(size: int) -> None:
    if size == OWN:
        return
    if size == 0:
        # The hill without the castle, then the building site on it.
        answer = ask("none", frame(OWN), original(0, "none"), LOOK["none"])
        cv2.imwrite(source(0, "none"), set_in(answer, OWN, picture("stage0")))
        hill = cv2.imread(source(0, "none"))
        answer = ask("building", cv2.resize(crop(hill, 0), (2048, 1536), interpolation=cv2.INTER_LANCZOS4), original(0, "building"), LOOK["building"])
        cv2.imwrite(source(0, "building"), set_in(answer, 0, hill))
        return
    sent = sketch(size) if size in START else cv2.resize(crop(to_paint(size), size), (2048, 1536), interpolation=cv2.INTER_LANCZOS4)
    if size not in LOOK:
        # 3 is the sketch itself: the painter always set the tower back.
        keep("%d" % size, sent)
        answer = sent
    else:
        answer = ask("%d" % size, sent, original(size, "intact"), LOOK[size])
    print("fort", size)
    cv2.imwrite(source(size, "intact"), set_in(answer, size, base_of(size)))


def cut_low(cell: np.ndarray, size: int) -> np.ndarray:
    """A sheet's cell with the fort broken off along a ragged line at LOW, the bare hill above it."""
    h, w = cell.shape[:2]
    k = w / CASTLE_VIEW[2]
    hill = cv2.resize(cv2.imread(os.path.join(REFS, "none.jpg")), (w, h), interpolation=cv2.INTER_AREA)
    rng = np.random.default_rng(size)
    xs = [float(FORT[0])]
    while xs[-1] < FORT[0] + FORT[2]:
        xs.append(xs[-1] + rng.uniform(3, 9))
    line = [((x - CASTLE_VIEW[0]) * k, (LOW + rng.uniform(-7, 6) - CASTLE_VIEW[1]) * k) for x in xs]
    left, right, top = line[0][0], line[-1][0], (FORT[1] - CASTLE_VIEW[1]) * k
    above = np.zeros((h, w), np.float32)
    cv2.fillPoly(above, [np.int32([(left, top)] + line + [(right, top)])], 1, cv2.LINE_AA)
    # The break's upper face catches the light.
    shift = np.float32([[1, 0, 0], [0, 1, 1.6 * k]])
    face = np.clip(cv2.warpAffine(above, shift, (w, h)) - above, 0, 1)[..., None]
    stone = np.abs(cell.astype(np.int16) - hill.astype(np.int16)).max(-1, keepdims=True) > 24
    lit = np.clip(cell * (1 + 0.28 * face * stone), 0, 255)
    return (lit * (1 - above[..., None]) + hill * above[..., None]).astype(np.uint8)


def states(size: int) -> None:
    if size == 0:
        return
    cell = cv2.resize(frame(size), (1024, 768), interpolation=cv2.INTER_AREA)
    for sheet, prompt in SHEETS.items():
        cells = [cell] * 4
        if sheet == "b":
            worst = answer[answer.shape[0] // 2:, answer.shape[1] // 2:]
            cells[:2] = [cv2.resize(worst, (1024, 768), interpolation=cv2.INTER_AREA)] * 2
        answer = ask("%d%s" % (size, sheet), two_by_two(cells), two_by_two([original(size, s) for s in STATES[sheet]]),
                     prompt.format(rubble=RUBBLE.get(size, "broken grey stone")))
        h, w = answer.shape[0] // 2, answer.shape[1] // 2
        parts = {state: answer[index // 2 * h:(index // 2 + 1) * h, index % 2 * w:(index % 2 + 1) * w].copy()
                 for index, state in enumerate(STATES[sheet])}
        parts["intact"] = cv2.resize(cell, (w, h), interpolation=cv2.INTER_AREA)
        for state, part in parts.items():
            if state == "intact":
                continue
            if (size, state) in MEND:
                other, (x, y, across, down) = MEND[size, state]
                view = VIEW.get(size, CASTLE_VIEW)
                k = w / view[2]
                mask = np.zeros((h, w), np.float32)
                cv2.rectangle(mask, (int((x - view[0]) * k), int((y - view[1]) * k)), (int((x + across - view[0]) * k), int((y + down - view[1]) * k)), 1, -1)
                mask = cv2.GaussianBlur(mask, (0, 0), 2)[..., None]
                part = (part * (1 - mask) + parts[other] * mask).astype(np.uint8)
            if state in ("stage5", "ruin") and size not in RENDERED:
                part = cut_low(part, size)
            print("fort", size, state)
            cv2.imwrite(source(size, state), set_in(part, size, base_of(size)))


def shape(full: np.ndarray, size: int, state: str) -> np.ndarray:
    """The fort's solid outline in a full picture: what is neither the hill nor a shadow or soot on it. The
    building site's thin poles are as dull as the grass, so there all that stands out counts."""
    hill = cv2.imread(source(0, "none"))
    new, old = [cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.int16) for im in (full, hill)]
    grass = (new[..., 1] < 121) & (new[..., 2] > 135)
    apart = np.abs(new - old).max(-1)
    m = apart > 22 if size == 0 else (apart > 14) & ~grass
    m = (m & (fort_box(size) > 0)).astype(np.uint8)
    # The trees that the painter moved a little leave small bits: gone with a wider brush, but for thin poles.
    brush, reach = (2, 27) if size == 0 else ((2, 15) if state == "building" else (5, 15))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((brush, brush), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach)))
    outlines, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    largest = max(cv2.contourArea(c) for c in outlines)
    solid = np.zeros_like(m)
    cv2.drawContours(solid, [c for c in outlines if cv2.contourArea(c) >= 0.05 * largest], -1, 1, -1)
    solid = (cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 2.0) > 0.5).astype(np.uint8)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(solid)
    areas = stats[:, cv2.CC_STAT_AREA]
    kept = [i for i in range(1, len(areas)) if areas[i] >= 0.04 * areas[1:].max()]
    return np.isin(labels, kept).astype(np.float32)


def lit(full: np.ndarray, solid: np.ndarray) -> np.ndarray:
    ring = cv2.GaussianBlur(cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) - solid, (0, 0), 0.8)[..., None]
    out = full * (1 + 0.25 * solid[..., None])
    return np.clip(out * (1 - ring) + np.float32([128, 220, 255]) * ring, 0, 255).astype(np.uint8)


def write(name: str, colours: np.ndarray, alpha: np.ndarray) -> None:
    path = os.path.join(OUT, name + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgba = np.dstack([colours, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
    rgba[rgba[..., 3] == 0] = 0
    cv2.imwrite(path, rgba, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def on_the_hill(full: np.ndarray, solid: np.ndarray) -> np.ndarray:
    """A fort painted in a narrow crop, set on the bare hill: only the fort and the ground round its foot
    are taken, as the trees behind it came out a little aside and were cut off at the crop's edge."""
    round_brush = lambda size: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    close = cv2.GaussianBlur(cv2.dilate(solid, round_brush(7)), (0, 0), 1.0)
    ground = cv2.GaussianBlur(cv2.dilate(solid, round_brush(61)), (0, 0), 6.0)
    ground *= np.clip((np.arange(len(solid), dtype=np.float32) - 256) / 14, 0, 1)[:, None]
    share = np.maximum(close, ground)[..., None]
    return np.clip(cv2.imread(source(0, "none")) * (1 - share) + full * share, 0, 255).astype(np.uint8)


def patches(size: int) -> None:
    harbor, mended = picture("stage0"), cv2.imread(os.path.join(ORIGINALS, "ny", "harbor_bare.png"))
    for state in ["none", "building"] if size == 0 else ["intact"] + STATES["a"] + STATES["b"][:3]:
        full = picture("stage0") if (size, state) == (OWN, "intact") else cv2.imread(source(size, state))
        solid = shape(full, size, state) if state != "none" else None
        if size in VIEW and state != "none":
            full = on_the_hill(full, solid)
        alpha = cover(full, harbor, -1)
        # The ground that a patch takes along from the old picture, mended as the picture's.
        ground = np.clip(1 - np.abs(full.astype(np.float32) - harbor).max(-1) / 24, 0, 1)[..., None]
        full = np.clip(full + (mended.astype(np.float32) - harbor) * ground, 0, 255).astype(np.uint8)
        if state == "none":
            write("none", full, alpha)
            continue
        write("%d/%s" % (size, state), full, alpha)
        write("%d/%s_lit" % (size, state), lit(full, solid), np.maximum(alpha, cv2.dilate(solid, np.ones((7, 7), np.uint8))))


def sheet(out: str) -> None:
    """Every patch over the harbor, plain and lit, with HFORT's picture in its corner."""
    harbor = cv2.imread(os.path.join(ORIGINALS, "ny", "harbor_bare.png")).astype(np.float32)
    rows = []
    for size in range(8):
        row = []
        for state in ["none", "building"] if size == 0 else ["intact"] + STATES["a"] + STATES["b"][:3]:
            for name in [state] if state == "none" else ["%d/%s" % (size, state), "%d/%s_lit" % (size, state)]:
                patch = cv2.imread(os.path.join(OUT, name + ".png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
                a = patch[..., 3:] / 255
                shown = (harbor * (1 - a) + patch[..., :3] * a).astype(np.uint8)[162:330, 290:500]
                shown = cv2.resize(shown, (420, 336), interpolation=cv2.INTER_CUBIC)
                shown[:84, :112] = cv2.resize(original(size, state), (112, 84), interpolation=cv2.INTER_AREA)
                row.append(shown)
        rows.append(np.hstack(row + [np.full_like(row[0], 255)] * (16 - len(row))))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    wanted = [n for n in SIZES if str(n) in sys.argv[2:]] or SIZES
    os.makedirs(REFS, exist_ok=True)
    os.makedirs(FULL, exist_ok=True)
    if sys.argv[1] == "sheet":
        sheet(sys.argv[2])
    else:
        for n in wanted:
            {"paint": paint, "states": states, "patches": patches}[sys.argv[1]](n)
