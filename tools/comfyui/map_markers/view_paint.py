"""The picture on the fleet and port cards (FleetView) for Grafikk: ny, painted in the painted harbor's look
(issue #71), after the original's PPANS, PHARBS, PFORTS and PSIGHT.

    PYTHON -I tools/comfyui/map_markers/view_paint.py sent NAME ...     # what the painter is shown, to look at (free)
    PYTHON -I tools/comfyui/map_markers/view_paint.py paint NAME ...    # the ones missing in paint/ (15 credits each)
    PYTHON -I tools/comfyui/map_markers/view_paint.py sheets [pans] [harbors] [forts] [sights]    # the game's sheets from them

The painter is Tripo's banana_pro through the signed-in `tripo` command line tool; the tasks are in
tripo_made.json. The answers are kept in paint/ as JPEGs; one already there is skipped, so move it away to have it
anew. PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import tripo_make  # noqa: E402

PAINT = HERE / "paint"
SHOTS = ROOT / ".shots/view_paint"
MAP = ROOT / "assets/map"
HARBOR = ROOT / "tools/comfyui/refs/harbor_bare.png"
STYLE = (
    " Paint it in exactly the style, light and colours of image[2]: a clean low-poly 3D render with flat facets, bright green meadows, dark green "
    "pointed firs, pale sand beaches, a calm teal blue sea of large flat facets and a pale blue sky. Take only the style from image[2], not its "
    "buildings, jetties or people. No text, no frame, no border."
)
# The panorama is 526 x 105; FleetView shows it from x 0 (the open sea), 200, 265 and 351, 175 wide, so the sea and
# the coast are two pictures. from: the strip of PPANS (x, width); size: what is sent, the strip and more sea under it.
SCENES = {
    "coast": {
        "from": (200, 326), "size": (2016, 864),
        "prompt": (
            "image[1] is an old, coarse picture of an empty coast seen from a ship. Draw the same view anew, with every shape at the same place and "
            "size: the horizon at the same height; low bare brown hills far away on the horizon in the left third; from the middle a wooded shore "
            "that comes nearer to the right, with a thin sand beach along the water, a dark fir wood on the hill, a gentle grassy slope "
            "in front of the wood and brown rounded hills behind it; and at the right edge a sandy point that reaches out into the water. The slope between the "
            "beach and the hills is open meadow with only a few firs. There are no buildings, no ships and no people. The whole lower half and the left are empty sea."
        ),
    },
}
# The coast's answer stands COAST_DOWN units lower than what was sent (it drew more sky), and all else where it was.
COAST = (200, 326)
COAST_DOWN = 17.0
PORT = 351              # the panorama's x where the window with the town begins
TOWN = (394, 5, 125, 53)
FORT = (368, 15, 46, 30)
EDITS = {
    "sea": {
        "prompt": (
            "Edit image[1], a low-poly picture of the sea and a coast. Take all the land out of it: the brown hills, the wooded shore, the trees and the "
            "beach, and carry the same sea and the same sky on in their place, so that nothing but open sea reaches a straight, level horizon all the way across, at "
            "the same height as now. Add three long, thin, flat, white low-poly clouds low in the sky. Keep the sea's facets, colours and light as they are. No land, no "
            "ships, no text, no border."
        ),
    },
    # The storm is the sky and the sea alone, as in the original and the painted harbor: the land is laid back over it.
    "coast_storm": {"prompt": (
        "Edit image[1], a low-poly picture of a coast: turn its weather into the storm of image[2]. The sky becomes grey, with heavy, dark, faceted low-poly "
        "storm clouds like those in image[2], and the sea dark grey-green, with rough faceted waves and white foam on their crests like those in image[2], and a little "
        "surf along the beach. The horizon, the hills, the trees, the meadow, the beach and the sandy point stay exactly as they are and where they are, in the same "
        "colours. Take only the weather from image[2]: no buildings, no jetties, no ships. No text, no border.")},
    "sea_storm": {"prompt": (
        "Edit image[1], a low-poly picture of the open sea: turn its weather into the storm of image[2]. The sky becomes grey, with heavy, dark, faceted low-poly "
        "storm clouds like those in image[2], and the sea dark grey-green, with rough faceted waves and white foam on their crests like those in image[2]. The "
        "horizon stays a straight line at exactly the same height, all the way across. Take only the weather from image[2]: no land, no buildings, no jetties, no ships. "
        "No text, no border.")},
    # frames: the original's strips (PHARBS 1..7; 0: no town). Its first town is drawn larger than its second (422 and 341
    # pixels of roof, 81 and 60 units wide), so they change places here: a town that grows does not shrink.
    "towns_a": {"frames": [2, 1, 3, 4], "words": (
        "Top left: about twenty-five houses on the top of the hill and down its slope, over the left half only. Top right: about thirty-two houses, a little "
        "further to the right. Bottom left: about thirty-eight houses, down to the meadow's middle. Bottom right: about forty-five houses, reaching four fifths of the way across.")},
    "towns_b": {"frames": [5, 6, 7, 0], "words": (
        "Top left: about fifty houses, reaching four fifths of the way across. Top right: about sixty-five houses, more of them behind on the right. Bottom left: a crowded town of about "
        "ninety houses over the whole hill and slope to near the right edge, with a church tower. Bottom right: no house at all, the same as in image[1].")},
}
# PSIGHT, a foreign port through the spyglass by the town's kind (175 x 105, seven): all on one sheet, four and three.
SIGHTS = (
    "image[1] is a sheet from an old, coarse game: seven round pictures on black, four above and three below, each a view through a spyglass of a small "
    "town inland. Draw the sheet anew with the same seven circles at the same places and of the same size, sharp and clean, and in each the same view with every "
    "thing where it is now. In all seven: a row of small timber-framed and stone houses with steep red roofs on the left and middle, a third of the way down; before them pale "
    "straw-coloured and green fields, a narrow blue stream that runs from the right edge down to the left edge, brown field paths, a few bushes at the right edge, a "
    "small red roof at the lower right edge and the top of a red roof at the very bottom; and a blue sky with thin white streaks of cloud. Behind the houses they "
    "differ. Above, from the left: the first has a dark line of firs and bare grey-brown mountains; the second is a large town, its red-roofed houses standing close "
    "together all the way up a wide, low hill to the horizon, on pale sandy ground; the third has rows of green plantation bushes and behind them a turquoise sea, on golden sand; the "
    "fourth has a second row of red houses and hills covered with leafy green wood. Below, from the left: the fifth has a dark line of firs and bare "
    "grey-brown mountains; the sixth a dark line of firs and hills covered with leafy green wood; the seventh a long, narrow turquoise lake, green bushes on its shore and low "
    "wooded hills. The eighth place is empty and black. Paint it in exactly the style, light and colours of image[2]: a clean low-poly 3D render with flat facets, the houses "
    "like those of its town. Take only the style from image[2]. Everything outside the circles is plain black. No text, no frame."
)
# The first answer (sights_drawn) has all in its place but as brushwork; the second turns it into the harbor's facets.
SIGHTS_FACETS = (
    "image[1] is a sheet of seven round pictures on black. Turn all seven from brushwork into clean low-poly 3D renders, in exactly the style, light and colours of "
    "image[2]: every surface made of large, flat, smooth, sharp-edged facets, as if modelled in 3D and lit by a clear sun, with no brush strokes, no grass blades and no grain. "
    "The fields become smooth faceted ground in pale straw, sand and bright fresh green; the stream and the paths even bands with clean edges, the stream clear teal blue and "
    "unbroken from the right edge to the left; the firs dark green cones and the leafy trees faceted round crowns as in image[2]; the mountains and hills brown and green facets; "
    "the houses small timber-framed models with red and brown roofs like those of the town in image[2]; the sky pale blue and smooth with a few thin white low-poly clouds. "
    "Bright and sunny as image[2]. Keep the seven circles and everything in them where they are and as large as they are. Take only the style from image[2], none of its buildings. Everything "
    "outside the circles stays plain black. No text, no frame."
)
TOWNS = (
    "image[1] is a sheet of four equal pictures, two by two, all of the same empty low-poly coast. image[2] is a sheet of the same four pictures "
    "from an old, coarse game, where a town of red-roofed houses grows on the hill. Draw image[1] again with the town built into each of its four pictures, at the "
    "places and as wide and as high as in image[2], and each town the one before it with more houses round it. %s The houses are small, timber-framed "
    "and stone houses with steep red and brown roofs, like those of the town in image[3], standing close together in rows up the slope; they take the place of the trees "
    "where they stand. There is no town wall and no castle. Keep the hills, the sea, the beach, the sandy point, the sky and all the other trees in every one of the "
    "four pictures exactly as they are and where they are. The same clean low-poly 3D style and light as image[1]. No text, no lines between the pictures."
)


def coarse(img: np.ndarray, size: tuple) -> np.ndarray:
    """The original's strip with its dither smoothed, its sea carried on downwards to the size asked for."""
    w, h = size
    strip = cv2.GaussianBlur(cv2.medianBlur(img, 3), (0, 0), 0.6)
    k = w / strip.shape[1]
    big = cv2.resize(strip, (w, int(round(strip.shape[0] * k))), interpolation=cv2.INTER_CUBIC)
    more = h - big.shape[0]
    return np.vstack([big, big[::-1][:more]]) if more > 0 else big[:h]


def coast(x: float, w: float, h: float, scale: float) -> np.ndarray:
    """The painted coast from panorama x, w units wide and h high from the window's top, scale pixels a unit."""
    img = cv2.imread(str(PAINT / "coast.jpg"))
    k = img.shape[1] / COAST[1]
    m = np.float32([[scale / k, 0, -(x - COAST[0]) * scale], [0, scale / k, -COAST_DOWN * scale]])
    big = cv2.GaussianBlur(img, (0, 0), max(0.01, 0.45 * k / scale - 0.45)) if k > scale else img
    return cv2.warpAffine(big, m, (int(round(w * scale)), int(round(h * scale))), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def original_port(frame: int) -> np.ndarray:
    """The original's window with its town of a frame (1..7; 0: none), 175 x 105."""
    view = cv2.imread(str(MAP / "pans.png"))[:105, PORT:PORT + 175].copy()
    if frame:
        x, y, w, h = TOWN
        art = cv2.imread(str(MAP / "harbors.png"), cv2.IMREAD_UNCHANGED)[:, (frame - 1) * w:frame * w]
        a = art[..., 3:].astype(np.float32) / 255
        spot = view[y:y + h, x - PORT:x - PORT + w]
        spot[:] = (art[..., :3] * a + spot * (1 - a)).astype(np.uint8)
    return view


def two_by_two(cells: list) -> np.ndarray:
    return np.vstack([np.hstack(cells[:2]), np.hstack(cells[2:])])


CELL = (1152, 768)      # a sheet's picture: 175 x 116.67 units, 3:2


SIGHT = (87.5, 50.5, 48.0)      # the spyglass's middle and radius in its 175 x 105 picture
SIGHT_CELL = (688, 768)          # its place on the painter's sheet, four across and two down
SIGHT_FILL = 322                 # its radius there


def sight_sheet() -> np.ndarray:
    """The original's seven spyglasses in the places the painter is to keep."""
    art = cv2.imread(str(MAP / "sights.png"))[:, :, :3]
    w, h = SIGHT_CELL
    out = np.zeros((2 * h, 4 * w, 3), np.uint8)
    k = SIGHT_FILL / SIGHT[2]
    disc = cv2.circle(np.zeros((h, w), np.uint8), (w // 2, h // 2), SIGHT_FILL, 255, -1)
    for kind in range(7):
        cell = art[:, kind * 175:(kind + 1) * 175]
        xs, ys = np.nonzero(cell.max(-1) > 24)[::-1]
        x, y = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
        soft = cv2.convertScaleAbs(cv2.GaussianBlur(cv2.medianBlur(cell, 3), (0, 0), 0.5), alpha=1.35, beta=8)
        big = cv2.warpAffine(soft, np.float32([[k, 0, w / 2 - x * k], [0, k, h / 2 - y * k]]), (w, h), flags=cv2.INTER_CUBIC)
        big[disc == 0] = 0
        out[kind // 4 * h:(kind // 4 + 1) * h, kind % 4 * w:(kind % 4 + 1) * w] = big
    return out


def sent(name: str) -> list:
    SHOTS.mkdir(parents=True, exist_ok=True)
    first, style, guide = SHOTS / (name + "_sent.png"), SHOTS / "style.png", SHOTS / (name + "_guide.png")
    cv2.imwrite(str(style), cv2.imread(str(HARBOR))[:, :, :3])
    if name in SCENES:
        x, w = SCENES[name]["from"]
        cv2.imwrite(str(first), coarse(cv2.imread(str(MAP / "pans.png"))[:105, x:x + w], SCENES[name]["size"]))
        return [str(first), str(style)]
    if name == "sights_drawn":
        cv2.imwrite(str(first), sight_sheet())
        return [str(first), str(style)]
    if name == "sights":
        return [str(PAINT / "sights_drawn.jpg"), str(style)]
    if name == "sea":
        cv2.imwrite(str(first), coast(COAST[0], 175, 175 / 1.5, 9))
        return [str(first)]
    if name.endswith("_storm"):
        fair = cv2.imread(str(PAINT / (name[:-6] + ".jpg")))
        cv2.imwrite(str(first), cv2.resize(fair, (2016, round(2016 * fair.shape[0] / fair.shape[1])), interpolation=cv2.INTER_AREA))
        cv2.imwrite(str(style), cv2.imread(str(HARBOR.parent / "storm" / HARBOR.name))[:, :, :3])
        return [str(first), str(style)]
    k = CELL[0] / 175
    cv2.imwrite(str(first), two_by_two([coast(PORT, 175, 175 / 1.5, k)] * 4))
    cv2.imwrite(str(guide), two_by_two([coarse(original_port(n), CELL) for n in EDITS[name]["frames"]]))
    return [str(first), str(guide), str(style)]


def prompt_of(name: str) -> str:
    if name in SCENES:
        return SCENES[name]["prompt"] + STYLE
    if name.startswith("sights"):
        return SIGHTS if name == "sights_drawn" else SIGHTS_FACETS
    return EDITS[name].get("prompt") or TOWNS % EDITS[name]["words"]


RATIO = {"coast": "21:9", "coast_storm": "21:9", "sights_drawn": "16:9", "sights": "16:9"}


def paint(name: str) -> None:
    out = PAINT / (name + ".jpg")
    if out.exists():
        return
    raw = SHOTS / (name + "_answer.png")
    args = ["generate", "image-to-image"] + sent(name) + ["--prompt", prompt_of(name), "--model", "banana_pro",
                                                          "-p", "aspect_ratio=" + RATIO.get(name, "3:2"), "-p", "size=2K"]
    tripo_make.note("view_" + name, "image", {**tripo_make.run(args, ".png", str(raw)), "model": "banana_pro"})
    PAINT.mkdir(exist_ok=True)
    img = cv2.imread(str(raw))
    print(name, img.shape)
    cv2.imwrite(str(out), img, [cv2.IMWRITE_JPEG_QUALITY, 92])


# --- The sheets ------------------------------------------------------------------------------------

X = 4                   # the sheets' pixels a unit
SEA_DOWN = 12.4         # the sea's horizon is at 37.5 units in its answer, the coast's at 25 on the panorama
RIDGE = (72, 96.5)      # the coast's sea from below its beach to a wave's ridge that runs dead level, like a seam: it is let out to the foot
LAND = (175, 64)        # a town's cell: the window's land, from panorama PORT, 0
# The painted towns by size: (sheet, its picture), sorted by how much of the hill the houses take.
TOWN_CELLS = [("towns_a", 0), ("towns_b", 0), ("towns_a", 1), ("towns_a", 2), ("towns_b", 1), ("towns_a", 3), ("towns_b", 2)]
# The original's forts in their 46 x 30 cells, whole: left, top, right, foot (PFORTS).
FORT_BOXES = [(11, 4, 37, 26), (6, 3, 38, 27), (3, 3, 42, 28), (0, 2, 45, 29), (3, 1, 42, 29), (0, 0, 46, 29), (0, 0, 46, 30)]


def scaled(img: np.ndarray, k: float, dx: float, dy: float, size: tuple) -> np.ndarray:
    """img times k with its point (dx, dy) at the corner, averaged when it shrinks, size pixels."""
    if k < 1:
        img = cv2.GaussianBlur(img, (0, 0), 0.42 / k)
    return cv2.warpAffine(img, np.float32([[k, 0, -dx * k], [0, k, -dy * k]]), size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def land_of(fair: np.ndarray) -> np.ndarray:
    """Where the fair coast is land, 0..1: neither the pale sky nor the teal sea."""
    b, g, r = [fair[..., i].astype(np.int16) for i in range(3)]
    m = ((b - r < 14) | (np.maximum(np.maximum(b, g), r) < 95)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.isin(labels, [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 4000])
    return cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)


def still(img: np.ndarray, water: np.ndarray, k: float, keep: float = 0.35) -> np.ndarray:
    """The calm: the same water with a part (keep) of its facets' contrast (smoothed over water only, so no beach runs into it)."""
    def smooth(a: np.ndarray) -> np.ndarray:
        return cv2.GaussianBlur(a, (0, 0), sigmaX=14 * k, sigmaY=5 * k)
    wet = (water > 0.99).astype(np.float32)
    soft = smooth(img * wet[..., None]) / np.maximum(smooth(wet), 1e-3)[..., None]
    flat = soft + (img.astype(np.float32) - soft) * keep
    return np.clip(img * (1 - water[..., None]) + flat * water[..., None], 0, 255).astype(np.uint8)


def breeze(fair: np.ndarray, storm: np.ndarray, water: np.ndarray, k: float, much: float, foam_to: float = 0.0) -> np.ndarray:
    """The fair day's water with the storm's waves on it, `much` of their light and shade: its own colours, evened out,
    times the storm's facets, the foam painted out of them but for thin crests on the far sea (to foam_to units under
    the horizon). The painter's fair sea was next to flat."""
    grey = cv2.cvtColor(storm, cv2.COLOR_BGR2GRAY)
    foam = (grey > 122).astype(np.uint8)
    small = (grey.shape[1] // 2, grey.shape[0] // 2)
    hole = cv2.dilate(cv2.resize(foam, small, interpolation=cv2.INTER_NEAREST), np.ones((9, 9), np.uint8))
    filled = cv2.inpaint(cv2.resize(grey, small, interpolation=cv2.INTER_AREA), hole, 5, cv2.INPAINT_TELEA)
    filled = cv2.resize(filled, grey.shape[::-1], interpolation=cv2.INTER_CUBIC).astype(np.float32)
    mend = cv2.GaussianBlur(cv2.resize(hole, grey.shape[::-1], interpolation=cv2.INTER_NEAREST).astype(np.float32), (0, 0), 2)
    waves = grey * (1 - mend) + filled * mend
    wet = (water > 0.99).astype(np.float32)

    def smooth(a: np.ndarray, x: float, y: float) -> np.ndarray:
        return cv2.GaussianBlur(a, (0, 0), sigmaX=x * k, sigmaY=y * k)
    level = smooth(waves * wet, 14, 5) / np.maximum(smooth(wet, 14, 5), 1e-3)
    light = np.clip(waves / np.maximum(level, 1), 0.6, 1.5) ** much
    even = smooth(fair * wet[..., None], 5, 1.5) / np.maximum(smooth(wet, 5, 1.5), 1e-3)[..., None]
    even = even + (fair.astype(np.float32) - even) * 0.5
    sea = even * light[..., None]
    if foam_to:
        top = int(np.argmax(wet.max(axis=1)))
        far = np.clip(1 - (np.arange(len(sea), dtype=np.float32) - top) / (foam_to * k), 0, 1)[:, None]
        crest = (cv2.GaussianBlur(cv2.erode(foam, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1) * far ** 0.7 * 0.7)[..., None]
        sea = sea * (1 - crest) + np.float32([240, 242, 226]) * crest
    return np.clip(fair * (1 - water[..., None]) + sea * water[..., None], 0, 255).astype(np.uint8)


def let_out(row: np.ndarray) -> np.ndarray:
    """The coast's window with its sea from RIDGE's first height to its second drawn out to the foot."""
    y = np.arange(row.shape[0], dtype=np.float32)
    top, ridge = RIDGE[0] * X, RIDGE[1] * X
    y = np.where(y < top, y, top + (y - top) * (ridge - top) / (row.shape[0] - top)).astype(np.float32)
    x = np.arange(row.shape[1], dtype=np.float32)
    return cv2.remap(row, np.tile(x, (len(y), 1)), np.tile(y[:, None], (1, len(x))), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def pans() -> None:
    """The panorama's three weathers (fair, storm, calm), 526 x 105 each: the sea from x 0, the coast from 200. What lies
    between them is never shown."""
    coast_art = {w: cv2.imread(str(PAINT / ("coast%s.jpg" % w))) for w in ("", "_storm")}
    sea_art = {w: cv2.imread(str(PAINT / ("sea%s.jpg" % w))) for w in ("", "_storm")}
    land = land_of(coast_art[""])[..., None]
    coast_art["_storm"] = np.clip(coast_art["_storm"] * (1 - land) + coast_art[""] * land, 0, 255).astype(np.uint8)
    k, down = coast_art[""].shape[1] / COAST[1], int(41.7 * coast_art[""].shape[1] / COAST[1])
    water = 1 - land[..., 0]
    water[:down] = 0
    coast_art["_calm"] = still(coast_art[""], water, k)
    coast_art[""] = breeze(coast_art[""], cv2.imread(str(PAINT / "coast_storm.jpg")), water, k, 0.5)
    ks, level = sea_art[""].shape[1] / 175, int(37.7 * sea_art[""].shape[1] / 175)
    water = np.zeros(sea_art[""].shape[:2], np.float32)
    water[level:] = 1
    # The calm has other clouds than the fair day, as the original's: the same ones the other way round.
    calm = sea_art[""].copy()
    calm[:level - 4] = calm[:level - 4, ::-1]
    sea_art["_calm"] = still(calm, water, ks, 0.8)
    sea_art[""] = breeze(sea_art[""], sea_art["_storm"], water, ks, 0.8, 42.0)
    rows = []
    for weather in ("", "_storm", "_calm"):
        row = np.zeros((105 * X, 526 * X, 3), np.uint8)
        row[:, :175 * X] = scaled(sea_art[weather], X / ks, 0, SEA_DOWN * ks, (175 * X, 105 * X))
        row[:, 200 * X:] = let_out(scaled(coast_art[weather], X / k, 0, COAST_DOWN * k, (326 * X, 105 * X)))
        t = np.linspace(0, 1, 25 * X, dtype=np.float32)[None, :, None]
        row[:, 175 * X:200 * X] = (row[:, 175 * X - 1:175 * X] * (1 - t) + row[:, 200 * X:200 * X + 1] * t).astype(np.uint8)
        rows.append(row)
    cv2.imwrite(str(MAP / "ny/x4/pans.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 93])


def town_cell(sheet: str, index: int) -> np.ndarray:
    """One of a sheet's four towns as a clear picture over the coast, LAND at twice X: where it differs from the bare one."""
    k = 2 * X
    answer = cv2.imread(str(PAINT / (sheet + ".jpg")))
    h, w = answer.shape[0] // 2, answer.shape[1] // 2
    part = answer[index // 2 * h:(index // 2 + 1) * h, index % 2 * w:(index % 2 + 1) * w]
    bare = coast(PORT, 175, 175 / 1.5, k)
    part = cv2.resize(part, (bare.shape[1], bare.shape[0]), interpolation=cv2.INTER_AREA)
    # Lined up on what did not change: the beach, the point, the hills.
    sift = cv2.SIFT_create(6000)
    k1, d1 = sift.detectAndCompute(cv2.cvtColor(part, cv2.COLOR_BGR2GRAY), None)
    k2, d2 = sift.detectAndCompute(cv2.cvtColor(bare, cv2.COLOR_BGR2GRAY), None)
    good = [m for m, o in cv2.BFMatcher().knnMatch(d1, d2, k=2) if m.distance < 0.7 * o.distance]
    m, inliers = cv2.estimateAffinePartial2D(np.float32([k1[g.queryIdx].pt for g in good]), np.float32([k2[g.trainIdx].pt for g in good]),
                                             ransacReprojThreshold=2.5)
    print("  %s %d: lined up on %d of %d, moved %.1f, %.1f, times %.4f" % (sheet, index, inliers.sum(), len(good), m[0, 2], m[1, 2], m[0, 0]))
    part = cv2.warpAffine(part, m, (bare.shape[1], bare.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    part, bare = part[:LAND[1] * k], bare[:LAND[1] * k]
    apart = cv2.GaussianBlur(np.abs(part.astype(np.float32) - bare).max(-1), (0, 0), 1.5)
    m = (apart > 26).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(labels, [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 900]).astype(np.uint8)
    outlines, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(m, outlines, -1, 1, -1)
    alpha = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)
    return np.dstack([part.astype(np.float32), alpha * 255])


def halved(rgba: np.ndarray) -> np.ndarray:
    """A clear picture at half its size, its colours weighed by what shows."""
    a = rgba[..., 3:] / 255
    out = cv2.resize(np.dstack([rgba[..., :3] * a, a]).astype(np.float32), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    out[..., :3] /= np.maximum(out[..., 3:], 1e-4)
    out[..., 3] *= 255
    out[out[..., 3] < 1] = 0
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def harbors() -> None:
    cells = [halved(town_cell(*c)) for c in TOWN_CELLS]
    print("  the hill they take:", [int((c[..., 3] > 128).sum() / X / X) for c in cells])
    cv2.imwrite(str(MAP / "ny/x4/harbors.png"), np.hstack(cells), [cv2.IMWRITE_PNG_COMPRESSION, 9])


def sights() -> None:
    """PSIGHT's seven spyglasses, 175 x 105 each, the glass darkening to its rim."""
    art = cv2.imread(str(PAINT / "sights.jpg"))
    w, h = art.shape[1] / 4, art.shape[0] / 2
    x, y, r = [v * X for v in SIGHT]
    k = r / (SIGHT_FILL * w / SIGHT_CELL[0] - 4)            # a few pixels in from the painted edge
    away = np.hypot(np.arange(175 * X)[None, :] + 0.5 - x, np.arange(105 * X)[:, None] + 0.5 - y) / r
    glass = np.clip((1 - away) * r + 0.5, 0, 1) * (1 - 0.55 * np.clip((away - 0.86) / 0.14, 0, 1) ** 2)
    cells = []
    for kind in range(7):
        dx, dy = (kind % 4 + 0.5) * w - x / k, (kind // 4 + 0.5) * h - y / k
        cells.append(np.clip(scaled(art, k, dx, dy, (175 * X, 105 * X)) * glass[..., None], 0, 255).astype(np.uint8))
    cv2.imwrite(str(MAP / "ny/x4/sights.jpg"), np.hstack(cells), [cv2.IMWRITE_JPEG_QUALITY, 93])


def forts() -> None:
    """PFORTS' seven forts in six stages from the painted harbor's (fort_sizes.py), from its large answers, each
    in the original's place in its cell. All stages of a fort are as large as the whole one."""
    import fort_sizes as FS
    whole = {}
    parts = {}
    inner = FS.set_in
    write = cv2.imwrite

    def taken(part, size, base):
        parts[size].append(part)
        return inner(part, size, base)
    FS.set_in = taken
    FS.print = lambda *a: None
    sheet = np.zeros((6 * 30 * X, 7 * 46 * X, 4), np.uint8)
    for size in range(1, 8):
        parts[size] = []
        cv2.imwrite = lambda *a: True          # states() writes the harbor's pictures, which are there
        FS.states(size)
        cv2.imwrite = write
        names = FS.STATES["a"] + FS.STATES["b"][:3]
        looks = {"intact": cv2.resize(FS.frame(size), (1024, 768), interpolation=cv2.INTER_AREA), **dict(zip(names, parts[size]))}
        vx, vy, vw, vh = FS.VIEW.get(size, FS.CASTLE_VIEW)
        for stage, state in enumerate(["intact", "stage1", "stage2", "stage3", "stage4", "stage5"]):
            full = FS.picture("stage0") if (size, state) == (FS.OWN, "intact") else cv2.imread(FS.source(size, state))
            solid = FS.shape(full, size, state)[vy:vy + vh, vx:vx + vw]
            colours = FS.line_up(looks[state], size, FS.crop(FS.base_of(size), size), sharp=True)
            solid = cv2.resize(solid, (colours.shape[1], colours.shape[0]), interpolation=cv2.INTER_CUBIC)
            solid = np.clip((cv2.GaussianBlur(solid, (0, 0), 3) - 0.5) * 3 + 0.5, 0, 1)
            if state == "intact":
                ys, xs = np.nonzero(solid > 0.5)
                whole[size] = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            x0, y0, x1, y1 = whole[size]
            left, top, right, foot = FORT_BOXES[size - 1]
            k = min((right - left) / (x1 - x0), foot / (y1 - y0)) * X
            across = (left + right) / 2 * X
            m = np.float32([[k, 0, across - (x0 + x1) / 2 * k], [0, k, foot * X - y1 * k]])
            pre = np.dstack([colours * solid[..., None], solid]).astype(np.float32)
            cell = cv2.warpAffine(cv2.GaussianBlur(pre, (0, 0), 0.42 / k), m, (46 * X, 30 * X), flags=cv2.INTER_LINEAR)
            a = np.clip(cell[..., 3:], 0, 1)
            # The shade it stands in, down and to the right as in the painted harbor.
            under = cv2.GaussianBlur(cv2.warpAffine(a[..., 0], np.float32([[1, 0, 5], [0, 1, 3]]), (46 * X, 30 * X)), (0, 0), 2.5) * 0.4
            under[:int((foot - 9) * X)] = 0
            under = under[..., None] * (1 - a)
            colour = (cell[..., :3] + np.float32([40, 60, 40]) * under) / np.maximum(a + under, 1e-4)
            out = np.dstack([np.clip(colour, 0, 255), np.clip((a + under) * 255, 0, 255)]).astype(np.uint8)
            out[out[..., 3] == 0] = 0
            frame = (size - 1) * 6 + stage
            sheet[frame // 7 * 30 * X:(frame // 7 + 1) * 30 * X, frame % 7 * 46 * X:(frame % 7 + 1) * 46 * X] = out
    cv2.imwrite(str(MAP / "ny/x4/forts.png"), sheet, [cv2.IMWRITE_PNG_COMPRESSION, 9])


if __name__ == "__main__":
    if sys.argv[1] == "sheets":
        for each in sys.argv[2:] or ["pans", "harbors", "forts", "sights"]:
            {"pans": pans, "harbors": harbors, "forts": forts, "sights": sights}[each]()
        raise SystemExit
    for each in sys.argv[2:]:
        {"sent": sent, "paint": paint}[sys.argv[1]](each)
