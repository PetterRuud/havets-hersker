"""Makes the painted harbor and its wings one picture in a wide window (issue #69). extend_picture.py painted the
wings outwards in square steps, each 2 to 4 levels off its neighbour, so faint vertical lines stood in the sky, the
sea and the grass; and the left wing's sea was choppy facets in light and dark blue against the picture's calm water.

    PYTHON -I tools/comfyui/even_wings.py paint     # the left wing's sea painted anew, if refs/ lacks it (15 credits)
    PYTHON -I tools/comfyui/even_wings.py           # harbor_bare.png and both wings

- Each step takes its neighbour's edge, from the picture outwards: the difference along the join is spread over the
  step as a membrane (the fine of it dies out within its own size, the even part over the whole step). The picture
  itself is not touched by this.
- The left wing's sea, and the wing's facets that reach into the picture's own left edge, are the painter's calm water
  (refs/wide_left_sea.jpg), lined up on the land, under the land as it was.

The left wing as it was is refs/wide_left_choppy.png; the picture and the right wing come from mend_shore.py. Run it after
that, and storm_compose.py after this. PYTHON needs opencv-python-headless and numpy (~/Developer/ComfyUI/.venv).
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mend_shore as M  # noqa: E402
import storm_compose as S  # noqa: E402
import tripo_make  # noqa: E402

WING, WIDE, HORIZON = S.WING, S.WIDE, S.HORIZON
STEP = 384              # a painted step's width
FADED = 4               # columns at a join that extend_picture.seam mixed with the neighbour's edge
CROP = 1152             # what the painter is shown: the left wing and the picture's edge, 3:2
FADE = (1010, 1140)     # where the painter's water gives way to the picture's, past the last facet that reached in
CHOPPY = os.path.join(HERE, "refs", "wide_left_choppy.png")
CALM = os.path.join(HERE, "refs", "wide_left_sea.jpg")
SHOTS = os.path.join(S.ROOT, ".shots", "wing69")
PROMPT = (
    "The same picture, same camera and framing, same low-poly 3D style and light. Change only the sea in the left three quarters: it is choppy there, "
    "with many small light and dark blue facets, while at the right edge it is calm. Paint the whole sea as the same calm water as at the right edge: the same "
    "deep, even blue, with only a few very large, very faint flat facets, and a slightly lighter, shallow band along the beaches. One sea from the left edge to the "
    "right, with no vertical line, no waves, no white caps and no small facets anywhere. Keep the sky, the mountains, the hills, the trees, the beaches and the shoreline "
    "exactly as they are and where they are. No ships, no text."
)


def membrane(edge: np.ndarray, wide: int) -> np.ndarray:
    """edge (h x 3), the difference along a join, spread over wide columns: whole at column 0, none at the far side,
    harmonic between."""
    h = edge.shape[0]
    waves = np.stack([cv2.dct(edge[:, c:c + 1].astype(np.float32))[:, 0] for c in range(3)], 1)
    x = np.arange(wide, dtype=np.float64)[None]
    k = np.pi * np.arange(h)[:, None] / h
    k[0] = 1e-6
    fall = np.exp(-k * x) * (1 - np.exp(-2 * k * (wide - x))) / (1 - np.exp(-2 * k * wide))
    out = np.empty((h, wide, 3), np.float32)
    for c in range(3):
        for each in range(wide):
            out[:, each, c] = cv2.dct((waves[:, c] * fall[:, each]).astype(np.float32)[:, None], flags=cv2.DCT_INVERSE)[:, 0]
    return out


def evened(wing: np.ndarray, picture: np.ndarray, right: bool) -> np.ndarray:
    """A wing (float) whose steps each start where their neighbour ends; worked on as a right wing."""
    turn = (lambda im: im) if right else (lambda im: im[:, ::-1])
    out, beside = turn(wing).astype(np.float32).copy(), turn(picture).astype(np.float32)
    for start in range(0, WING, STEP):
        before = out[:, start - 3:start] if start else beside[:, -3:]
        edge = before.mean(1)
        step = out[:, start:start + STEP]
        gap = edge - step[:, FADED:FADED + 3].mean(1)
        # Where a tree or a ridge does not meet its other half, the difference is no matter of tone.
        gap = np.where(np.abs(gap).max(1, keepdims=True) > 14, np.clip(gap, -4, 4), gap)
        step[:, FADED:] += membrane(gap, step.shape[1] - FADED)
        t = (np.arange(FADED) + 1)[None, :, None] / (FADED + 1)
        step[:, :FADED] = edge[:, None] * (1 - t) + step[:, FADED:FADED + 1] * t
    return turn(out)


def mended_peak(left: np.ndarray) -> np.ndarray:
    """The far mountain on the outermost join (x 85), where the painted steps repeat a strip: its dark face runs up to
    the join as a ridge, and the wood and the meadow under it are those a little to the left."""
    out = left.copy()
    dark = left[:, 94:98].mean(1)[:, None]
    out[117:178, 82:94] = dark[117:178]
    # The wood, 28 columns from the left; what shows of the mountain behind it is the dark face.
    wood = np.roll(left, 28, 1)[176:206, 82:93]
    rock = wood[..., 2:] >= wood[..., 1:2]
    out[176:206, 82:93] = np.where(rock, dark[176:177], wood)
    # The meadow under it, even from one side to the other.
    t = np.linspace(0, 1, 15)[None, :, None]
    out[205:223, 77:92] = left[205:223, 76:77] * (1 - t) + left[205:223, 91:92] * t
    return out


def panorama() -> np.ndarray:
    """The three pictures side by side, the wings evened, before the sea (float)."""
    user, old = cv2.imread(M.NY + "harbor.png"), cv2.imread(M.OLD)
    picture = np.floor(np.clip(M.mended(user, old) + 0.5, 0, 255)).astype(np.float32)
    left = mended_peak(evened(cv2.imread(CHOPPY), picture, False))
    right = evened(M.mended_wing(cv2.imread(M.OLD_WING)), picture, True)
    return np.hstack([left, picture, right])


def whole(im: np.ndarray) -> np.ndarray:
    """To bytes, with a grain under one level, so the long slopes do not show as bands."""
    grain = np.random.default_rng(69).uniform(-0.5, 0.5, im.shape[:2])[..., None]
    return np.clip(np.floor(im + 0.5 + grain * (np.abs(im - np.round(im)) > 0.01)), 0, 255).astype(np.uint8)


def paint() -> None:
    if os.path.exists(CALM):
        return
    os.makedirs(SHOTS, exist_ok=True)
    sent, raw = os.path.join(SHOTS, "sent.png"), os.path.join(SHOTS, "answer.png")
    cv2.imwrite(sent, whole(panorama()[:, :CROP]))
    if "sent" in sys.argv:
        return
    args = ["generate", "image-to-image", sent, "--prompt", PROMPT, "--model", "banana_pro", "-p", "aspect_ratio=3:2", "-p", "size=2K"]
    tripo_make.note("harbor_left_sea", "image", {**tripo_make.run(args, ".png", raw), "model": "banana_pro"})
    cv2.imwrite(CALM, cv2.imread(raw), [cv2.IMWRITE_JPEG_QUALITY, 94])


def calm(whole_view: np.ndarray) -> np.ndarray:
    """The panorama with the painter's calm water for the left wing's sea, fading into the picture's own over FADE."""
    sent = whole(whole_view[:, :CROP])
    answer = S.lined_up(cv2.imread(CALM), sent).astype(np.float32)
    wet = S.water_and_sky(sent, WING)
    # The thin shade under the old beach, neither sea nor sand, goes with the old sea.
    hue, _, light = cv2.split(cv2.cvtColor(sent, cv2.COLOR_BGR2HSV))
    near = cv2.dilate((wet > 0.5).astype(np.uint8), np.ones((5, 3), np.uint8)) > 0
    shade = (near & (light < 135) & ((hue < 25) | (hue > 80))) | (wet > 0.5)
    # No specks left in the water, none made in the sand.
    shade = cv2.morphologyEx(cv2.morphologyEx(shade.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    wet = np.maximum(wet, cv2.GaussianBlur(shade.astype(np.float32), (0, 0), 0.6))
    wet[:HORIZON] = 0
    # The picture's blue is the measure, where both show the same water.
    both = (wet > 0.99) & (S.blues(np.clip(answer, 0, 255).astype(np.uint8)) > 0)
    both[:, :FADE[0]] = False
    answer += np.median(sent[both].astype(np.float32) - answer[both], 0)
    # Along the land the painter's beach and its shade lie a pixel or two off: the nearest open water there instead.
    land = (S.blues(np.clip(answer, 0, 255).astype(np.uint8)) == 0).astype(np.uint8)
    land = cv2.morphologyEx(land, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    land[:HORIZON + 3] = 1
    close = cv2.dilate(land, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    _, nearest = cv2.distanceTransformWithLabels(close, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    water = np.zeros((nearest.max() + 1, 3), np.float32)
    water[nearest[close == 0]] = answer[close == 0]
    ashore = (wet < 0.5).astype(np.uint8)
    beside = cv2.dilate(ashore, np.ones((9, 9), np.uint8)) > 0
    beside[:HORIZON + 8] &= ashore[:HORIZON + 8] > 0
    answer = np.where((beside & (close > 0))[..., None], water[nearest], answer)
    u = np.clip((np.arange(CROP) - FADE[0]) / (FADE[1] - FADE[0]), 0, 1)
    wet = (wet * (1 - u * u * (3 - 2 * u)))[..., None]
    out = whole_view.copy()
    out[:, :CROP] = whole_view[:, :CROP] * (1 - wet) + answer * wet
    return out


def main() -> None:
    save = lambda path, im: cv2.imwrite(path, im, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    out = whole(calm(panorama()))
    save(os.path.join(S.ROOT, S.FAIR["left"]), out[:, :WING])
    save(os.path.join(S.ROOT, S.FAIR["center"]), out[:, WING:WING + WIDE])
    save(os.path.join(S.ROOT, S.FAIR["right"]), out[:, WING + WIDE:])


if __name__ == "__main__":
    paint() if "paint" in sys.argv else main()
