"""Pictures painted anew from our own rough scenes, for the box after a battle (battle/boards/events_paint.py), the
mission letter (missions_ny/missions_paint.py), issue #89, and the papers (papers_ny/papers_paint.py), issue #93. The painter is Tripo's banana_pro through the signed-in `tripo`
command line tool, 15 credits a picture; the tasks are in tripo_made.json. It is shown our own render, never the original,
which the words describe. An answer already kept is skipped, so move it away to have it anew. What the words taught is in
tools/comfyui/README.md, "The box's pictures, painted".
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tripo_make  # noqa: E402

REFS = HERE / "refs"
SIZE = (960, 576)       # a finished picture, four times the original's 240 x 144
# The tool takes 1800 characters at most, prompt and style together.
STYLE = (
    " Style: a clean low-poly 3D render of flat, sharp-edged facets, no brush strokes, no grain, no photographic texture; the people well modelled, with natural "
    "proportions, joints and clothes, not mannequins. No text, no frame, no border."
)
ROUGH = "image[1] is only a rough block model of where things stand. Make the finished picture of it, everything modelled anew, nothing left of its blocks: "
SHIPS = (
    "All ships are fine sailing ships of about 1700, richly modelled: planked hulls with a carved stern, rails and gun ports, tall masts with three or four rows of full, "
    "billowing sails, bowsprit and jibs, shrouds, stays and a small pennant. "
)


def paint(name: str, prompt: str, shown: list[Path], out: Path, shots: Path, style: str = STYLE, aspect: str = "3:2") -> None:
    """Has the picture painted after what is shown (image[1], image[2]...) and keeps the answer as out, a JPEG; the
    answer as it came goes to shots."""
    if out.exists():
        print(name, "is there")
        return
    print(name, "prompt", len(prompt + style), flush=True)
    raw = shots / (name + "_answer.png")
    shots.mkdir(parents=True, exist_ok=True)
    args = ["generate", "image-to-image"] + [str(p) for p in shown] + ["--prompt", prompt + style, "--model", "banana_pro", "-p", "aspect_ratio=" + aspect, "-p", "size=2K"]
    tripo_make.note(name, "image", {**tripo_make.run(args, ".png", str(raw)), "model": "banana_pro"})
    out.parent.mkdir(exist_ok=True)
    img = cv2.imread(str(raw))
    print(name, img.shape)
    cv2.imwrite(str(out), img, [cv2.IMWRITE_JPEG_QUALITY, 92])


def step(low: float, high: float, v: np.ndarray) -> np.ndarray:
    t = np.clip((v - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blackened(img: np.ndarray, left: float) -> np.ndarray:
    """The men and the tower as black against the evening as the original's: the painter lights them. The sky and the
    fire are told by their red, bright or pure."""
    f = img.astype(np.float32) / 255.0
    red, top = f[..., 2], f.max(2)
    pure = (top - f.min(2)) / np.maximum(top, 1e-3)
    keep = np.maximum(step(0.3, 0.65, red), step(0.8, 0.92, pure) * step(0.12, 0.25, red))
    keep = cv2.GaussianBlur(keep, (0, 0), 1.2)
    return np.clip(f * (left + (1.0 - left) * keep)[..., None] * 255.0, 0, 255).astype(np.uint8)


def mended(img: np.ndarray, corners: list, off: tuple, lit: bool = True) -> np.ndarray:
    """What lies off from the spot laid over it, with a soft edge and the light the spot has round it (lit: False leaves it its own)."""
    h, w = img.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.array(corners, np.int32)], 255)
    ring = (cv2.dilate(mask, np.ones((41, 41))) > 0) & (mask == 0)
    other = cv2.warpAffine(img, np.float32([[1, 0, -off[0]], [0, 1, -off[1]]]), (w, h), borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    if lit:
        other += img[ring].mean(0) - other[ring].mean(0)
    soft = (cv2.GaussianBlur(cv2.dilate(mask, np.ones((15, 15))), (0, 0), 7) / 255.0)[..., None]
    return np.clip(img * (1.0 - soft) + other * soft, 0, 255).astype(np.uint8)


def shaded(img: np.ndarray, box: tuple) -> np.ndarray:
    x0, y0, x1, y1 = box
    part = img[y0:y1, x0:x1].astype(np.float32) / 255.0
    top = part.max(2)
    blue = step(0.45, 0.65, (top - part.min(2)) / np.maximum(top, 1e-3)) * step(0.42, 0.52, top) * (part[..., 0] >= top)
    blue = cv2.GaussianBlur(blue.astype(np.float32), (0, 0), 1.5)[..., None]
    white = np.float32([0.95, 0.86, 0.80]) * (0.42 + 0.55 * top[..., None])
    out = img.copy()
    out[y0:y1, x0:x1] = np.clip((part * (1.0 - blue) + white * blue) * 255.0, 0, 255)
    return out


def cut_out(img: np.ndarray, ground: np.ndarray) -> np.ndarray:
    """How much of each pixel is somebody painted into the ground (0 to 1): what differs from it, without his shadow."""
    off = np.abs(cv2.GaussianBlur(img, (0, 0), 2).astype(np.int16) - cv2.GaussianBlur(ground, (0, 0), 2)).max(2)
    small = (img.shape[1] // 2, img.shape[0] // 2)
    seen = cv2.resize(off.astype(np.float32), small, interpolation=cv2.INTER_AREA)
    sure = cv2.morphologyEx((seen > 45).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, parts, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(sure, np.ones((9, 9), np.uint8)))
    body = (parts == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    closed = cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    mask = np.full(body.shape, cv2.GC_BGD, np.uint8)
    mask[closed > 0] = cv2.GC_PR_BGD
    mask[(body > 0) & (seen > 14)] = cv2.GC_PR_FGD
    mask[(sure > 0) & (body > 0)] = cv2.GC_FGD
    cv2.grabCut(cv2.resize(img, small, interpolation=cv2.INTER_AREA), mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    kept = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.uint8)
    kept = cv2.resize(cv2.GaussianBlur(kept * 255, (0, 0), 1.0), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return step(0.35, 0.75, kept.astype(np.float32) / 255.0)


def stood(img: np.ndarray, ground: np.ndarray, by: int, mirror: bool = False, outline: list | None = None) -> np.ndarray:
    """Whoever was painted into the ground, by pixels to the right of where he was, mirrored about his own middle or not.
    outline: the corners of a part of him that is too like the ground to be told from it."""
    a = cut_out(img, ground)
    if outline:
        x, y, w, h = cv2.boundingRect(np.array(outline, np.int32))
        part = np.zeros(a.shape, np.uint8)
        cv2.fillPoly(part, [np.array(outline, np.int32)], 255, cv2.LINE_AA)
        a[y:y + h, x:x + w] = cv2.GaussianBlur(part, (0, 0), 1.0)[y:y + h, x:x + w] / 255.0
    who, left = img.astype(np.float32), by
    if mirror:
        columns = np.flatnonzero(a.max(0) > 0.5)
        left = by + int(columns[0] + columns[-1]) - (img.shape[1] - 1)
        a, who = a[:, ::-1], who[:, ::-1]
    move = np.float32([[1, 0, left], [0, 1, 0]])
    size = (img.shape[1], img.shape[0])
    a = cv2.warpAffine(a, move, size)[..., None]
    who = cv2.warpAffine(who, move, size, borderMode=cv2.BORDER_REPLICATE)
    return np.clip(ground * (1.0 - a) + who * a, 0, 255).astype(np.uint8)


def reddened(img: np.ndarray, dark: float, bright: float) -> np.ndarray:
    """An evening the painter made too dull: the sky, told by its red, times bright and warmer, the men before it times
    dark."""
    f = img.astype(np.float32) / 255.0
    sky = cv2.GaussianBlur(step(0.19, 0.27, f[..., 2]), (0, 0), 1.0)[..., None]
    return np.clip(f * (dark + (np.float32([0.62, 0.86, 1.0]) * bright - dark) * sky) * 255.0, 0, 255).astype(np.uint8)


def redness(img: np.ndarray) -> np.ndarray:
    f = img.astype(np.float32) / 255.0
    return f[..., 2] - f[..., 0]


def wiped(img: np.ndarray, box: tuple, over: float) -> np.ndarray:
    """What is redder than over in the box taken away, what lies round it drawn together over the place."""
    x0, y0, x1, y1 = box
    mask = np.zeros(img.shape[:2], np.uint8)
    mask[y0:y1, x0:x1] = (redness(img)[y0:y1, x0:x1] > over) * 255
    return cv2.inpaint(img, cv2.dilate(mask, np.ones((9, 9), np.uint8)), 7, cv2.INPAINT_TELEA)


# A fire the painter made well, tongues and all, to lay over the cones it kept elsewhere: its picture and the box it burns in.
FIRE = (HERE / "missions_ny/paint/mission_20.jpg", (506, 640, 836, 1240))


def burning(img: np.ndarray, foot: tuple, tall: int, mirror: bool = False) -> np.ndarray:
    """FIRE laid over the picture, tall pixels high, its middle standing on foot."""
    x0, y0, x1, y1 = FIRE[1]
    fire = cv2.imread(str(FIRE[0]))[y0:y1, x0:x1]
    a = step(0.28, 0.5, redness(fire)) * step(0.55, 0.75, fire[..., 2] / 255.0)
    if mirror:
        fire, a = fire[:, ::-1], a[:, ::-1]
    k = tall / (y1 - y0)
    move = np.float32([[k, 0, foot[0] - k * (x1 - x0) / 2], [0, k, foot[1] - tall]])
    size = (img.shape[1], img.shape[0])
    a = cv2.warpAffine(a, move, size, flags=cv2.INTER_AREA)[..., None]
    fire = cv2.warpAffine(fire, move, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return np.clip(img * (1.0 - a) + fire * a, 0, 255).astype(np.uint8)


def laid(img: np.ndarray, other: np.ndarray, outline: list, move: tuple = (1.0, 1.0, 0, 0), loose: int = 9, warm: tuple | None = None) -> np.ndarray:
    """A thing out of another answer laid over this one. outline: its corners there, followed to within loose pixels and then
    drawn close to its edge (0: taken as they are); move: how many times as wide and high, and how far right and down;
    warm: a fire's place here and how far its light reaches over what is laid."""
    h, w = img.shape[:2]
    a = np.zeros((h, w), np.uint8)
    cv2.fillPoly(a, [np.array(outline, np.int32)], 255, cv2.LINE_AA)
    if loose:
        x, y, bw, bh = cv2.boundingRect(np.array(outline, np.int32))
        x0, y0, x1, y1 = max(0, x - 60), max(0, y - 60), min(w, x + bw + 60), min(h, y + bh + 60)
        inside = (a[y0:y1, x0:x1] > 127).astype(np.uint8)
        round_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * loose + 1, 2 * loose + 1))
        mask = np.full(inside.shape, cv2.GC_BGD, np.uint8)
        mask[cv2.dilate(inside, round_) > 0] = cv2.GC_PR_BGD
        mask[inside > 0] = cv2.GC_PR_FGD
        mask[cv2.erode(inside, round_, borderValue=1) > 0] = cv2.GC_FGD
        cv2.grabCut(other[y0:y1, x0:x1].copy(), mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
        a[:] = 0
        a[y0:y1, x0:x1] = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)) * np.uint8(255)
    a = cv2.GaussianBlur(a, (0, 0), 1.2 if loose else 3.0).astype(np.float32) / 255.0
    if loose:
        a = step(0.3, 0.8, a)
    m = np.float32([[move[0], 0, move[2]], [0, move[1], move[3]]])
    a = cv2.warpAffine(a, m, (w, h), borderMode=cv2.BORDER_REPLICATE)[..., None]
    thing = cv2.warpAffine(other, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    if warm:
        (fx, fy), reach = warm
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        # The sky, bluer than any stone, is not lit by it.
        solid = cv2.GaussianBlur(1.0 - step(0.0, 7.0, thing[..., 0] - thing[..., 2]), (0, 0), 2.5)
        glow = (np.clip(1.0 - np.hypot(xx - fx, yy - fy) / reach, 0, 1) * solid)[..., None]
        thing *= 1.0 + glow * np.float32([-0.1, 0.12, 0.75])
    return np.clip(img * (1.0 - a) + thing * a, 0, 255).astype(np.uint8)


def finished(path: Path, spec: dict) -> np.ndarray:
    """The kept answer as the game has it, 960 x 576, with what its spec asks:
    stood: stood's by, mirror and outline, for somebody painted into another picture (spec's on, beside it);
    mend: corners of a spot in the answer (2528 x 1696) how far off lies what is laid over it, and mended's lit;
    wiped, burning: what wiped and burning ask, one after the other;
    laid: laid's outline and what else it takes, out of the answer kept as NAME_first.jpg, from which first_wiped is wiped;
    shade: a box where blue sails become white ones in shade;
    up: where the 5:3 is cut from the 3:2, 0 at the top (0.5, the middle); whole: nothing is cut, the picture is pressed
    a tenth flatter;
    light: all the light, times this; black: how much of the light is left on what is dark and is neither sky nor fire;
    red: reddened's dark and bright."""
    img = cv2.imread(str(path))
    if "stood" in spec:
        img = stood(img, cv2.imread(str(path.with_name("mission_%s.jpg" % spec["on"]))), **spec["stood"])
    for box, over in spec.get("wiped", []):
        img = wiped(img, box, over)
    for each in spec.get("mend", []):
        img = mended(img, *each)
    if "laid" in spec:
        other = cv2.imread(str(path.with_name(path.stem + "_first.jpg")))
        for box, over in spec.get("first_wiped", []):
            other = wiped(other, box, over)
        for outline, more in spec["laid"]:
            img = laid(img, other, outline, **more)
    for fire in spec.get("burning", []):
        img = burning(img, *fire)
    if "shade" in spec:
        img = shaded(img, spec["shade"])
    if not spec.get("whole"):
        h = round(img.shape[1] * SIZE[1] / SIZE[0])
        top = round((img.shape[0] - h) * spec.get("up", 0.5))
        img = img[top:top + h]
    cut = cv2.resize(img, SIZE, interpolation=cv2.INTER_AREA)
    if "light" in spec:
        cut = np.clip(cut * spec["light"], 0, 255).astype(np.uint8)
    if "red" in spec:
        cut = reddened(cut, *spec["red"])
    return blackened(cut, spec["black"]) if "black" in spec else cut
