"""A scene rendered in Blender drawn in pen, for the start menu's faded drawing (Grafikk: ny, issue 21; beach_render.py is the scene, drawings.py
`draw` the one that calls this). Nothing is painted over: every line is worked out from three passes of the same view,

    light.png   the scene in daylight (its alpha is what stands there at all)
    form.png    which way each surface faces, in the camera's directions, 0 to 1 for -1 to 1
    depth.png   how near it is: 3 divided by the metres

as a hand would set them down: outlines where one thing ends before another, gone over twice; the folds and features the light shows; creases where a
surface turns; three sets of hatching, the second and third over the first where it is dark; and under it all a thin tone. What lies far off is drawn with a lighter hand. A
shadow on the ground is hatched and has no outline, and smoke is broken strokes with shaded undersides. (The last two are 16 bits, and coded as
sRGB, as Blender writes a PNG.)
"""
import cv2
import numpy as np

GREY = np.float32([0.114, 0.587, 0.299])


def grain(shape: tuple, size: int, seed: int) -> np.ndarray:
    """Soft noise, its patches about `size` pixels, its spread 1."""
    r = np.random.default_rng(seed).normal(0, 1, (shape[0] // size + 2, shape[1] // size + 2)).astype(np.float32)
    g = cv2.resize(r, shape[::-1], interpolation=cv2.INTER_CUBIC)
    return g / g.std()


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def numbers(path) -> np.ndarray:
    """What a pass held before it was coded as sRGB, its channels as red, green, blue."""
    v = cv2.imread(str(path), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    v = v[..., 2::-1] if v.ndim == 3 else v[..., None]
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def draw(folder, smoke: tuple = (0.0, 0.0), k: float = 1.0, brush: float = 0.7) -> np.ndarray:
    """The passes in `folder` as a drawing: 1 the bare paper, 0 full ink. smoke: the metres off, from and to, that are smoke. k: the pen's width.
    brush: how dark the tone under the lines gets."""
    light = cv2.imread(str(folder / "light.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    form, metres = numbers(folder / "form.png") * 2 - 1, 3 / np.maximum(numbers(folder / "depth.png")[..., 0], 1e-5)
    there = light[..., 3]
    lum = light[..., :3] @ GREY + (1 - there)
    h, w = lum.shape
    blur = lambda img, s: cv2.GaussianBlur(img, (0, 0), s * k)  # noqa: E731
    noise = lambda size, seed: grain((h, w), int(size * k), seed)  # noqa: E731
    down, across = np.mgrid[0:h, 0:w].astype(np.float32)

    def by_hand(img, seed):
        """Everything is read a little beside where it lies: a hand is not a ruler."""
        beside = [1.6 * k * noise(60, s) + 0.7 * k * noise(16, s + 1) for s in (seed, seed + 5)]
        return cv2.remap(img, across + beside[0], down + beside[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    # The ground is what faces straight up, all but the odd pixel of a shoulder.
    flat = ((form[..., 1] > 0.97) & (there > 0.5)).astype(np.uint8)
    flat = cv2.morphologyEx(flat, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    billow = ((metres > smoke[0]) & (metres < smoke[1]) & (there > 0.5) & (flat == 0)).astype(np.float32)
    # A ring a few pixels wide along the feet that stand on it still takes their lines.
    ground = blur(cv2.erode(flat, np.ones((7, 7), np.uint8)).astype(np.float32), 1.0)
    fine = 1 - np.maximum(ground, billow)
    press = 0.72 + 0.28 * step(-1.2, 1.0, noise(38, 9))
    ink = np.zeros((h, w), np.float32)

    # Outlines, twice.
    far = np.log(metres)
    far[there < 0.5] = np.log(1e5)
    jump = np.zeros_like(lum)
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        jump = np.maximum(jump, np.abs(far - np.roll(far, (dy, dx), (0, 1))))
    jump[:3] = jump[-3:] = 0
    jump[:, :3] = jump[:, -3:] = 0
    rim = (jump > 0.08).astype(np.float32)
    # A billow's only here and there, and more under it than over it.
    cloud = cv2.dilate(billow, np.ones((7, 7), np.uint8))
    broken = step(-0.1, 0.5, noise(46, 33) - 0.9 * cv2.dilate(np.where(billow > 0, form[..., 1], -1), np.ones((5, 5), np.uint8)))
    rim *= 1 - cloud * (1 - 0.75 * broken)
    for seed, wide, strong in ((20, 0.75, 1.0), (40, 0.55, 0.6)):
        ink = np.maximum(ink, strong * press * np.clip(blur(by_hand(rim, seed), wide) * 1.9, 0, 1))

    # Folds and features: the dark side of every small difference in the light.
    for seed, (size, strong) in enumerate(((0.9, 0.9), (1.7, 0.9), (3.2, 0.6))):
        ink = np.maximum(ink, strong * press * step(0.012, 0.05, by_hand((blur(lum, size * 1.7) - blur(lum, size)) * fine, 60 + seed)))

    # Creases.
    soft, bend = blur(form, 1.0), np.zeros_like(lum)
    for dx, dy in ((1, 0), (0, 1)):
        bend = np.maximum(bend, np.linalg.norm(soft - np.roll(soft, (dy, dx), (0, 1)), axis=2))
    bend[:4] = bend[-4:] = 0
    bend[:, :4] = bend[:, -4:] = 0
    ink = np.maximum(ink, 0.75 * press * step(0.10, 0.26, by_hand(blur(bend, 0.8) * there * fine, 90)))

    # What is black is filled in.
    ink = np.maximum(ink, 0.9 * press * step(0, 0.05, 0.125 - blur(lum, 0.8)) * there)

    # Hatching, that follows the form a little; on the ground it lies nearly level.
    tone, turned = blur(lum, 3.0), blur(form, 5.0)
    # A shadow on the ground is what is darker there than the sand round it.
    lit = np.percentile(lum[flat > 0], 80) if flat.any() else 1.0
    tone = tone * (1 - ground) + np.where(blur(lum, 2.0) < 0.86 * lit, 0.30, 1.0) * ground
    tone = np.where(billow > 0, 0.62 + 0.45 * turned[..., 1], tone)
    for i, (turn, below, apart) in enumerate(((52, 0.52, 6.4), (-24, 0.34, 6.0), (80, 0.20, 5.6))):
        t = np.radians(turn)
        ground_t = np.radians(84)
        u = across * np.cos(t) + down * np.sin(t) + (2.0 * turned[..., 0] + 1.5 * turned[..., 1]) * apart * k
        v = -across * np.sin(t) + down * np.cos(t)
        if i == 0:
            u = np.where(flat > 0, across * np.cos(ground_t) + down * np.sin(ground_t), u)
            v = np.where(flat > 0, across, v)
        phase = u / (apart * k) + 0.35 * noise(70, 70 + i)
        stroke = np.abs(phase % 1 - 0.5) * 2                                       # 0 in the middle of a stroke
        lack = step(0, 0.30, below - tone) * there * (1 - ground * (i > 0))
        lifted = step(-0.9, 0.4, np.sin(v / (33 * k) + 5 * np.sin(np.floor(phase) * 12.9898)))
        ink = np.maximum(ink, 0.8 * press * lifted * lack * (1 - step(0.16, 0.40, stroke - 0.34 * lack)))

    # The lighter hand: by how far off it is.
    hand = np.interp(np.log(metres), np.log([6, 14, 45, 200]), [1.0, 0.92, 0.70, 0.50]).astype(np.float32)
    hand[there < 0.5] = 0.5
    ink = ink * 0.95 * cv2.dilate(hand, np.ones((9, 9), np.uint8))
    # The tone under the lines, laid on with a brush: what is dim, softly, and a little grain in it.
    soft = 1 - np.where(flat > 0, 1.0, np.where(billow > 0, 0.9 + 0.1 * turned[..., 1], blur(lum, 2.2)))
    wash = blur(np.clip(1.75 * soft - 0.2, 0, 1) * hand * there, 1.2) * (0.95 + 0.04 * noise(5, 21))
    return (1 - ink) * (1 - brush * np.clip(wash, 0, 1))
