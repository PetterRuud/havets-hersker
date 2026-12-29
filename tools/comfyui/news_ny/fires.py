"""The fires of the first news films of Grafikk: ny (issue #93); news_films.py's, since 2026-12-29, are volumes. The painter's flames, cut out of two of the mission letter's
paintings (missions_ny/paint/), are bent by waves that run up through them, so that they lick and tear as fire does.

    PYTHON -I tools/comfyui/news_ny/fires.py sprites          # out/fires/<fire>/NNN.png, which news_render.py sets up in its scenes
    PYTHON -I tools/comfyui/news_ny/fires.py escra04 [every=N]    # the burnt works, out/news/escra04/NNN.png
    PYTHON -I tools/comfyui/news_ny/fires.py look             # .shots/news_ny/fires.jpg: the sprites in a row

ESCRA04 is the scene of the letter's picture 20 in the original as well (the same burnt works, GMPICS 20), so its film is that
painting: its two fires taken out, moving ones put in their place, behind the fence where they were, with sparks and smoke rising
and the ground's glow wavering, and the camera going slowly nearer as the original's does.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from scene_paint import redness, step  # noqa: E402

PAINT = HERE.parent / "missions_ny/paint"
OUT = HERE / "out"
SHOTS = ROOT / ".shots/news_ny"
RATE = 10.0     # pictures a second, as the two films have
W, H = 480, 512     # a flame's picture; it stands on the foot's middle, FLAME of it high when still
FLAME = 0.72

# Where each fire is cut from: the picture, its outline there, and how much its foot, a ship's rail, rises to the right.
CUTS = {
    "tall": ("mission_20.jpg", [(513, 645), (815, 645), (830, 1120), (800, 1236), (518, 1236), (508, 900)], 0.0),
    "barrel": ("mission_19.jpg", [
        (2277, 888), (2300, 915), (2308, 940), (2300, 962), (2282, 980), (2276, 997), (2290, 1012), (2307, 1013), (2322, 1027), (2324, 1017),
        (2333, 1005), (2357, 995), (2383, 977), (2368, 940), (2395, 963), (2401, 988), (2382, 1002), (2357, 1015), (2349, 1033), (2368, 1060),
        (2390, 1048), (2391, 1017), (2403, 1040), (2400, 1060), (2375, 1080), (2387, 1103), (2394, 1137), (2373, 1153), (2377, 1162), (2320, 1167),
        (2260, 1153), (2227, 1128), (2229, 1093), (2253, 1090), (2271, 1057), (2253, 1017), (2250, 993), (2267, 963), (2287, 940), (2286, 917)], 0.0),
    "deck": ("mission_19.jpg", [
        (1427, 717), (1440, 730), (1455, 753), (1453, 780), (1462, 777), (1473, 760), (1497, 742), (1488, 712), (1507, 737), (1508, 753), (1495, 768),
        (1493, 780), (1517, 787), (1553, 823), (1571, 853), (1573, 837), (1548, 793), (1538, 780), (1540, 760), (1547, 742), (1567, 728), (1603, 710),
        (1607, 690), (1587, 658), (1613, 672), (1629, 703), (1617, 725), (1583, 750), (1571, 768), (1607, 813), (1648, 798), (1648, 760), (1662, 783),
        (1658, 807), (1627, 842), (1612, 877), (1467, 898), (1426, 902), (1414, 870), (1405, 840), (1403, 812), (1410, 788), (1437, 767), (1430, 738)], 0.134),
}
# The fires put together of them, back to front: the cut, how large (of FLAME), how far to the side (of W), mirrored, its waves' seed.
FIRES = {
    "bonfire": [("tall", 1.0, 0.0, False, 3), ("deck", 0.8, -0.04, True, 1), ("barrel", 0.74, 0.08, False, 2)],
    "blaze": [("tall", 0.95, 0.06, True, 4), ("deck", 0.96, 0.02, False, 5), ("barrel", 0.78, -0.1, True, 6)],
    "low": [("deck", 0.74, 0.1, True, 7), ("deck", 0.66, -0.12, False, 8), ("barrel", 0.62, 0.0, False, 9)],
}
# The burnt works: the painting, and in it each fire's foot, how high it burns, which of FIRES it is, and the box its painted
# flames are taken out of; behind: whether the black beams in front of it hide it.
WORKS = "mission_20.jpg"
WORKS_FIRES = [
    {"foot": (676, 1234), "tall": 600, "fire": "bonfire", "box": (500, 470, 850, 1250), "behind": False},
    {"foot": (1806, 1190), "tall": 330, "fire": "blaze", "box": (1650, 790, 1912, 1200), "behind": True},
]
WORKS_FILM = {"pictures": 83, "size": (720, 432), "near": (2430, 2170), "fire_at": (0.275, 0.735)}
PICTURES = 139      # ESCRA05 is the longer


def cut(name: str) -> np.ndarray:
    """A fire alone, BGRA floats, colours times alpha, standing on the foot's middle of a W x H picture, FLAME of it high."""
    file, outline, rise = CUTS[name]
    img = cv2.imread(str(PAINT / file))
    pts = np.int32(outline)
    x0, y0 = pts.min(0) - 6
    x1, y1 = pts.max(0) + 6
    part = img[y0:y1, x0:x1]
    inside = np.zeros(part.shape[:2], np.uint8)
    cv2.fillPoly(inside, [pts - (x0, y0)], 255, cv2.LINE_AA)
    a = step(0.2, 0.36, redness(part)) * step(0.5, 0.7, part[..., 2] / 255.0) * inside / 255.0
    # The sparks and what the light only touches go; the flames hang together.
    count, labels, stats, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8))
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] < 600:
            a[cv2.dilate((labels == i).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
    # By night a flame has no daylight on its edges: the rosy ones made orange.
    part = part.astype(np.float32) * np.float32([0.62, 0.96, 1.0])
    k = FLAME * H / (y1 - y0 - 12)
    move = np.float32([[k, 0, W / 2 - k * (x1 - x0) / 2], [k * rise, k, H - 8 - k * (y1 - y0 - 6)]])
    rgba = np.dstack([part / 255 * a[..., None], a]).astype(np.float32)
    return cv2.warpAffine(rgba, move, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)


def waves(seed: int, n: int, x: np.ndarray, y: np.ndarray, t: float, across: float, up: float, speed: float) -> np.ndarray:
    """A sum of n sines running up (y is the height, 0 at the foot) at speed heights a second, about -1..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(np.broadcast(x, y).shape, np.float32)
    for _ in range(n):
        kx, ky = rng.uniform(-across, across), rng.uniform(0.5, 1.0) * up
        out += np.sin(2 * np.pi * (kx * x + ky * (y - speed * rng.uniform(0.75, 1.25) * t)) + rng.uniform(0, 2 * np.pi))
    return out / (0.75 * n)


def licking(still: np.ndarray, seed: int, t: float, lean: float = 0.0) -> np.ndarray:
    """A cut fire t seconds on: its tongues swayed by waves that run up it, drawn long and short, their tips torn off."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x, u = xx / W - 0.5, (H - 8 - yy) / (FLAME * H)
    high = np.clip(u, 0, 1.6)
    long = 1.0 + 0.24 * waves(seed + 10, 3, x, 0 * u, t, 2.2, 0.8, 1.6) * np.minimum(1, high * 1.6)
    side = 0.05 * high ** 0.8 * waves(seed + 20, 4, x, u, t, 0.9, 1.5, 1.35) + 0.022 * high * waves(seed + 30, 3, x, u, t, 3.0, 3.2, 1.6)
    side += lean * high ** 1.6
    mx = xx - side * W
    my = H - 8 - u / long * FLAME * H
    out = cv2.remap(still, mx, my.astype(np.float32), cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    torn = step(0.0, 0.16, 1.12 + 0.36 * waves(seed + 40, 4, x, u, t, 3.0, 2.0, 1.5) - high)
    return out * torn[..., None]


def over(under: np.ndarray, top: np.ndarray) -> np.ndarray:
    return top + under * (1.0 - top[..., 3:4])


def fire(name: str, t: float, stills: dict, seed: int = 0, lean: float = 0.0) -> np.ndarray:
    """One of FIRES t seconds on, BGRA floats, colours times alpha."""
    out = np.zeros((H, W, 4), np.float32)
    for which, size, aside, mirror, wave in FIRES[name]:
        flame = licking(stills[which][:, ::-1] if mirror else stills[which], 100 * wave + 7 * seed, t, lean)
        move = np.float32([[size, 0, W * (0.5 - size / 2 + aside)], [0, size, H - size * H]])
        out = over(out, cv2.warpAffine(flame, move, (W, H), flags=cv2.INTER_AREA))
    # Its foot is embers, and fades into the ground it stands on.
    up = (H - 6 - np.arange(H, dtype=np.float32))[:, None, None]
    ember = 1 - step(0, 46, up)
    out[..., :3] = out[..., :3] * (1 - ember) + np.float32([0.03, 0.22, 0.75]) * out[..., 3:4] * ember
    out *= step(0, 10, up)
    return out


def sprites() -> None:
    stills = {name: cut(name) for name in CUTS}
    for i, name in enumerate(FIRES):
        folder = OUT / "fires" / name
        folder.mkdir(parents=True, exist_ok=True)
        for f in range(PICTURES):
            img = fire(name, f / RATE, stills, i)
            a = img[..., 3:4]
            straight = np.where(a > 1e-3, img[..., :3] / np.maximum(a, 1e-3), 0)
            cv2.imwrite(str(folder / ("%03d.png" % f)), np.clip(np.dstack([straight, a]) * 255 + 0.5, 0, 255).astype(np.uint8))
        print("fire", name, PICTURES)


def look() -> None:
    stills = {name: cut(name) for name in CUTS}
    ground = np.float32([0.16, 0.12, 0.12])
    show = lambda img: img[..., :3] + ground * (1 - img[..., 3:4])
    rows = [np.hstack([show(stills[n]) for n in CUTS] + [np.tile(ground, (H, W, 1))] * 4)]
    rows += [np.hstack([show(fire(n, f / RATE, stills, i)) for f in range(20, 27)]) for i, n in enumerate(FIRES)]
    SHOTS.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(SHOTS / "fires.jpg"), np.clip(np.vstack(rows) * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])


def smoke_field() -> np.ndarray:
    """Clouded noise 1024 across that repeats, 0..1."""
    rng = np.random.default_rng(93)
    out = np.zeros((1024, 1024), np.float32)
    for cells, much in ((8, 0.5), (16, 0.28), (32, 0.15), (64, 0.07)):
        small = rng.random((cells, cells)).astype(np.float32)
        wide = np.pad(small, 2, mode="wrap")
        big = cv2.resize(wide, None, fx=1024 / cells, fy=1024 / cells, interpolation=cv2.INTER_CUBIC)
        e = 2 * 1024 // cells
        out += much * big[e:e + 1024, e:e + 1024]
    return np.clip(out, 0, 1)


def smoked(img: np.ndarray, field: np.ndarray, foot: tuple, tall: float, t: float, seed: int, most: float) -> np.ndarray:
    """Dark smoke going up over a fire and off to the right, wider the higher."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    up = (foot[1] - 0.75 * tall - yy) / tall
    aside = (xx - foot[0] - 0.35 * tall * np.clip(up, 0, 9) ** 1.25) / (tall * (0.2 + 0.24 * np.clip(up, 0, 9)))
    grain = cv2.remap(field, (xx * 520 / tall * 0.5 - 40 * t + 300 * seed) % 1023, ((yy + 0.42 * tall * t) * 520 / tall * 0.42 + 200 * seed) % 1023,
                      cv2.INTER_LINEAR)
    a = most * step(0.36, 0.66, grain) * np.exp(-aside ** 2 * 1.4) * step(0.0, 0.5, up) * (1 - step(1.3, 2.6, up))
    return img * (1 - a[..., None]) + np.float32([50, 44, 46]) * a[..., None]


def sparks(img: np.ndarray, foot: tuple, tall: float, t: float, seed: int, n: int) -> None:
    """Glowing bits carried up from a fire, each for a second or two, over and over; drawn into img."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        life, start = rng.uniform(1.1, 2.3), rng.uniform(0, 9)
        side, wind, sway, size = rng.uniform(-0.2, 0.2), rng.uniform(0.0, 0.32), rng.uniform(0.01, 0.05), rng.uniform(0.0045, 0.009)
        age = ((t + start) % life) / life
        x = foot[0] + tall * (side + wind * age + sway * np.sin(9 * age + start))
        y = foot[1] - tall * (0.45 + 1.15 * age)
        glow = min(1.0, 3.5 * (1 - age)) * min(1.0, 8 * age)
        spot = np.zeros(img.shape[:2], np.uint8)
        cv2.circle(spot, (round(x * 8), round(y * 8)), round(tall * size * 8), 255, -1, cv2.LINE_AA, 3)
        a = spot[..., None] / 255.0 * glow
        img[:] = img * (1 - a) + np.float32([70, 165, 255]) * a


def escra04(every: int = 1) -> None:
    painting = cv2.imread(str(PAINT / WORKS))
    lit = np.zeros(painting.shape[:2], np.uint8)
    for one in WORKS_FIRES:
        x0, y0, x1, y1 = one["box"]
        part = painting[y0:y1, x0:x1]
        lit[y0:y1, x0:x1] = ((redness(part) > 0.22) & (part[..., 2] > 125)) * 255
    lit = cv2.dilate(lit, np.ones((11, 11), np.uint8))
    plate = cv2.inpaint(painting, lit, 9, cv2.INPAINT_TELEA).astype(np.float32)
    h, w = plate.shape[:2]
    # The black beams and the house, which stand before the further fire; behind it the sky and the ground, not their black.
    front = 1 - step(52, 74, cv2.GaussianBlur(painting, (0, 0), 1.0).max(2).astype(np.float32))
    far = ((lit == 0) & (painting.max(2) > 90)).astype(np.float32)
    behind = cv2.GaussianBlur(painting * far[..., None], (0, 0), 30) / np.maximum(cv2.GaussianBlur(far, (0, 0), 30), 1e-3)[..., None]
    x0, y0, x1, y1 = WORKS_FIRES[1]["box"]
    a = ((lit > 0) * (1 - front))[y0:y1, x0:x1, None]
    plate[y0:y1, x0:x1] = painting[y0:y1, x0:x1] * (1 - a) + behind[y0:y1, x0:x1] * a
    warm = step(0.03, 0.14, redness(plate.astype(np.uint8)))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    near = [np.exp(-(((xx - f["foot"][0]) / (1.5 * f["tall"])) ** 2 + ((yy - f["foot"][1]) / (0.9 * f["tall"])) ** 2)) for f in WORKS_FIRES]
    field = smoke_field()
    stills = {name: cut(name) for name in CUTS}
    folder = OUT / "news/escra04"
    folder.mkdir(parents=True, exist_ok=True)
    count, (ow, oh) = WORKS_FILM["pictures"], WORKS_FILM["size"]
    for f in range(0, count, every):
        t = f / RATE
        img = plate.copy()
        for i, one in enumerate(WORKS_FIRES):
            waver = 0.2 * float(waves(50 + i, 5, np.float32(0), np.float32(0), t, 0.0, 1.6, 1.0))
            img *= 1 + ((0.12 + waver) * near[i] * warm)[..., None]
        for i, one in enumerate(WORKS_FIRES):
            img = smoked(img, field, one["foot"], one["tall"], t, i, 0.5) if not one["behind"] else img
            k = one["tall"] / (FLAME * H)
            move = np.float32([[k, 0, one["foot"][0] - k * W / 2], [0, k, one["foot"][1] - k * (H - 8)]])
            flame = cv2.warpAffine(fire(one["fire"], t, stills, 20 + i), move, (w, h), flags=cv2.INTER_LINEAR)
            if one["behind"]:
                flame *= (1 - front)[..., None]
            img = img * (1 - flame[..., 3:]) + 255 * flame[..., :3]
            sparks(img, one["foot"], one["tall"], t, 60 + i, 26 if i == 0 else 8)
        # The camera goes nearer, the great fire staying where it is.
        go = f / (count - 1)
        go = go * go * (3 - 2 * go)
        wide = WORKS_FILM["near"][0] + (WORKS_FILM["near"][1] - WORKS_FILM["near"][0]) * go
        k = 2 * ow / wide
        at = WORKS_FILM["fire_at"]
        move = np.float32([[k, 0, 2 * ow * at[0] - k * WORKS_FIRES[0]["foot"][0]], [0, k, 2 * oh * at[1] - k * WORKS_FIRES[0]["foot"][1]]])
        big = cv2.warpAffine(img, move, (2 * ow, 2 * oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        cv2.imwrite(str(folder / ("%03d.png" % f)), np.clip(cv2.resize(big, (ow, oh), interpolation=cv2.INTER_AREA) + 0.5, 0, 255).astype(np.uint8))
    print("escra04", len(range(0, count, every)), "pictures")


if __name__ == "__main__":
    if sys.argv[1] == "escra04":
        escra04(int(sys.argv[2].split("=")[1]) if len(sys.argv) > 2 else 1)
    else:
        {"sprites": sprites, "look": look}[sys.argv[1]]()
