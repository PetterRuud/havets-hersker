"""The Chronik's seventeen pictures for "Grafikk: ny": the same engravings and paintings the original's were scanned from,
taken from public scans, laid over the original's crops and given its tones (README.md here).

    pictures.py fetch            the scans of pictures.json into scans/ (not in git)
    pictures.py fit [CELL ...]   finds each crop in its scan and writes the place into pictures.json
    pictures.py make             assets/chronicle/ny/x4/pics.png and out/compare.png (original | ny)
"""
import importlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCANS = HERE / "scans"
OUT = HERE / "out"
SHEET = ROOT / "assets/chronicle/pics.png"
NY = ROOT / "assets/chronicle/ny/x4/pics.png"
W, H, TIMES = 98, 97, 4
AGENT = {"User-Agent": "picture-search/1.0"}

LIST = json.loads((HERE / "pictures.json").read_text())


def crop(cell: int) -> np.ndarray:
    return cv2.imread(str(SHEET))[:, W * cell : W * cell + W]


def scan(cell: int) -> np.ndarray:
    row = LIST[str(cell)]
    picture = cv2.imread(str(SCANS / f"{cell:02d}.jpg"))
    return picture[:, ::-1].copy() if row.get("mirrored") else picture


def load(url: str) -> bytes:
    """One file, and patience when the server says it has had enough (429 with Retry-After)."""
    for again in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120).read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or again == 5:
                raise
            said = error.headers.get("Retry-After") or ""
            time.sleep(min(int(said), 300) if said.isdigit() else 60 * (again + 1))
    raise RuntimeError(url)


def fetch() -> None:
    SCANS.mkdir(exist_ok=True)
    for cell, row in LIST.items():
        to = SCANS / f"{int(cell):02d}.jpg"
        if "file" not in row or to.exists():
            continue
        url = "https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/" + urllib.parse.quote(row["file"])
        if row.get("width"):
            url += f"&width={row['width']}"
        to.write_bytes(load(url))
        print(cell, row["file"], cv2.imread(str(to)).shape)
        time.sleep(5)


def band(a: np.ndarray, k: float = 1.0) -> np.ndarray:
    """The lines of a picture without its dither and without its broad light, by which any two faces are alike."""
    return cv2.GaussianBlur(a, (0, 0), 1.3 * k) - cv2.GaussianBlur(a, (0, 0), 7 * k)


def grey(a: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)


def fit(cell: int) -> None:
    row = LIST[str(cell)]
    small, large = grey(crop(cell)), grey(scan(cell))
    lines = band(small)
    best = (-1.0, 0.0, (0, 0))
    for wide in np.geomspace(W * 1.0, W * 9, 160):
        k = wide / large.shape[1]
        if large.shape[0] * k < H:
            continue
        t = band(cv2.resize(large, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))
        if t.shape[1] < W or t.shape[0] < H:
            continue
        _, v, _, p = cv2.minMaxLoc(cv2.matchTemplate(t, lines, cv2.TM_CCOEFF_NORMED))
        if v > best[0]:
            best = (v, k, p)
    v, k, p = best
    # On from there: turned and stretched a little too, on the scan at the crop's own size.
    t = band(cv2.resize(large, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))
    m = np.array([[1, 0, p[0]], [0, 1, p[1]]], np.float32)
    try:
        after, m = cv2.findTransformECC(lines, t, m, cv2.MOTION_AFFINE, (3, 400, 1e-7), None, 3)
    except cv2.error:
        after = -1.0
    row["place"] = [round(float(x), 5) for x in (m / k).ravel()]
    row["alike"] = [round(float(v), 3), round(float(after), 3)]
    print(cell, row["name"], "alike", row["alike"], "one pixel of the crop is", round(1 / k, 2), "of the scan")
    save()


def save() -> None:
    text = json.dumps(LIST, indent=1, ensure_ascii=False)
    text = re.sub(r"\[([^\[\]{}]*)\]", lambda found: "[" + ", ".join(part.strip() for part in found.group(1).split(",")) + "]", text)
    (HERE / "pictures.json").write_text(text + "\n")


def tones(cell: int) -> np.ndarray:
    """The crop's colours from its darkest to its lightest, 64 of them, with the dither taken out."""
    soft = cv2.GaussianBlur(crop(cell).astype(np.float32), (0, 0), 1.0).reshape(-1, 3)
    soft = soft[np.argsort(soft @ np.array([0.114, 0.587, 0.299], np.float32))]
    soft = np.stack([np.convolve(np.pad(soft[:, c], 60, mode="edge"), np.ones(121) / 121, "valid") for c in range(3)], 1)
    return np.stack([np.interp(np.linspace(0, 1, 64), np.linspace(0, 1, len(soft)), soft[:, c]) for c in range(3)], 1)


def ramp(place: np.ndarray, way: np.ndarray) -> np.ndarray:
    return np.stack([np.interp(place, np.linspace(0, 1, 64), way[:, c]) for c in range(3)], 1)


def on_paper(seen: np.ndarray, here: np.ndarray, cell: int, pale: np.ndarray | None = None) -> np.ndarray:
    """A picture that stands on white paper: the browns of what is drawn in the crop where `here` is 1, its paper elsewhere.
    `pale` is where only the lighter of them are used."""
    old = cv2.GaussianBlur(crop(cell).astype(np.float32), (0, 0), 0.8)
    light = old @ np.array([0.114, 0.587, 0.299], np.float32)
    paper = np.median(old[light > 232], 0)
    ink = old[light < 215]
    ink = ink[np.argsort(ink @ np.array([0.114, 0.587, 0.299], np.float32))]
    smooth = np.stack([np.convolve(np.pad(ink[:, c], 60, mode="edge"), np.ones(121) / 121, "valid") for c in range(3)], 1)
    way = np.stack([np.interp(np.linspace(0, 1, 64), np.linspace(0, 1, len(ink)), smooth[:, c]) for c in range(3)], 1)
    order = np.sort(seen[here > 0.9])
    low, high = order[len(order) // 100], order[-len(order) // 100]
    # Half by how the original's tones are shared out, half by the light itself, which keeps round things round.
    place = 0.6 * np.interp(seen.ravel(), order[::50], np.linspace(0, 1, len(order[::50]))) + 0.4 * np.clip((seen.ravel() - low) / (high - low), 0, 1)
    if pale is not None:
        place = place + pale.ravel() * (0.42 + 0.35 * place - place)
    out = ramp(place, way).reshape(*seen.shape, 3)
    return out * here[:, :, None] + paper * (1 - here[:, :, None])


def rendered(cell: int) -> np.ndarray:
    """A picture made in Blender: out/<name>.png, on nothing."""
    image = cv2.imread(str(OUT / f"{LIST[str(cell)]['rendered']}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    seen, here = grey(image[:, :, :3].astype(np.uint8)), image[:, :, 3] / 255
    if here.min() > 0.99:  # a picture to its edges
        seen = np.clip(seen + 0.9 * (seen - cv2.GaussianBlur(seen, (0, 0), 7)) + 0.5 * (seen - cv2.GaussianBlur(seen, (0, 0), 28)), 0, 255)
        order = np.sort(seen.ravel())
        low, high = order[len(order) // 200], np.median(order[-len(order) // 3 :])  # a third of it is the bare wall
        place = 0.35 * np.interp(seen.ravel(), order[::50], np.linspace(0, 1, len(order[::50]))) + 0.65 * np.clip((seen.ravel() - low) / (high - low), 0, 1)
        out = ramp(place, tones(cell)).reshape(*seen.shape, 3)
    else:
        out = on_paper(seen, here, cell)
    return np.clip(cv2.resize(out, (W * TIMES, H * TIMES), interpolation=cv2.INTER_AREA), 0, 255).astype(np.uint8)


def freed(big: np.ndarray, row: dict) -> tuple[np.ndarray, np.ndarray]:
    """How much of an engraving is kept when its figure is taken off the engraved ground: all inside the outline (drawn by
    hand, a pixel or two wide of him, and drawn in to his edge by OpenCV's GrabCut), and the ground coming in from below, on
    the left between ground[0] and ground[1], on the right between ground[2] and ground[3] (rows of the crop). The second is where there is only ground."""
    shape = np.zeros(big.shape[:2], np.uint8)
    cv2.fillPoly(shape, [np.round(np.array(row["outline"]) * TIMES).astype(np.int32)], 255)
    band = lambda px: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    mark = np.where(cv2.erode(shape, band(9)) > 0, cv2.GC_FGD, np.where(shape > 0, cv2.GC_PR_FGD, np.where(cv2.dilate(shape, band(3)) > 0, cv2.GC_PR_BGD, cv2.GC_BGD))).astype(np.uint8)
    cv2.setRNGSeed(1)
    cv2.grabCut(cv2.GaussianBlur(big, (0, 0), 2.2), mark, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    inside = np.isin(mark, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8) * 255
    inside = cv2.morphologyEx(cv2.morphologyEx(inside, cv2.MORPH_CLOSE, band(5)), cv2.MORPH_OPEN, band(3))
    inside = cv2.GaussianBlur(inside.astype(np.float32) / 255, (0, 0), 1.6)
    inside = np.clip((inside - 0.35) / 0.5, 0, 1)
    y = np.repeat(np.arange(big.shape[0])[:, None] / TIMES, big.shape[1], 1)
    x = np.repeat(np.arange(big.shape[1])[None] / TIMES, big.shape[0], 0)
    a, b, c, d = row["ground"]
    ground = np.where(x < W / 2, np.clip((y - a) / (b - a), 0, 1), np.clip((y - c) / (d - c), 0, 1))
    ground = ground * ground * (3 - 2 * ground) * 0.85
    return np.maximum(inside, ground).astype(np.float32), (1 - inside).astype(np.float32)


def picture(cell: int) -> np.ndarray:
    row = LIST[str(cell)]
    large = scan(cell)
    m = np.array(row["place"], np.float32).reshape(2, 3)
    step = float(np.sqrt(abs(np.linalg.det(m[:, :2])))) / TIMES
    if step > 1.2:
        large = cv2.GaussianBlur(large, (0, 0), 0.42 * step)
    a = m.copy()
    a[:, :2] /= TIMES
    a[:, 2] = m[:, 2] + m[:, :2] @ np.full(2, 0.5 / TIMES - 0.5, np.float32)
    big = cv2.warpAffine(large, a, (W * TIMES, H * TIMES), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    light = grey(big)
    if "outline" in row:
        here, pale = freed(big, row)
        return np.clip(on_paper(light, here, cell, pale), 0, 255).astype(np.uint8)
    order = np.sort(light.ravel())
    place = np.interp(light.ravel(), order[::50], np.linspace(0, 1, len(order[::50])))
    return np.clip(ramp(place, tones(cell)).reshape(H * TIMES, W * TIMES, 3), 0, 255).astype(np.uint8)


def make() -> None:
    OUT.mkdir(exist_ok=True)
    sheet = np.zeros((H * TIMES, W * TIMES * 17, 3), np.uint8)
    whole = True
    for cell in range(17):
        row = LIST.get(str(cell), {})
        if "place" in row:
            got = picture(cell)
        elif "rendered" in row:
            got = rendered(cell)
        elif "drawn" in row:
            sys.path.insert(0, str(HERE))
            got = importlib.import_module(row["drawn"]).picture(TIMES)
        else:
            print("missing", cell, "(the comparison shows the original's, enlarged)")
            whole = False
            got = cv2.resize(crop(cell), None, fx=TIMES, fy=TIMES, interpolation=cv2.INTER_CUBIC)
        sheet[:, W * TIMES * cell : W * TIMES * (cell + 1)] = got
    # Never a sheet with a picture of the original's in it: ny's folder is in git.
    if whole:
        cv2.imwrite(str(NY), sheet)
    rows = []
    for first in range(0, 17, 5):
        line = np.full((H * TIMES + 8, 5 * (2 * W * TIMES + 16), 3), 40, np.uint8)
        for i, cell in enumerate(range(first, min(17, first + 5))):
            x = i * (2 * W * TIMES + 16)
            line[: H * TIMES, x : x + W * TIMES] = cv2.resize(crop(cell), None, fx=TIMES, fy=TIMES, interpolation=cv2.INTER_NEAREST)
            line[: H * TIMES, x + W * TIMES + 4 : x + 2 * W * TIMES + 4] = sheet[:, W * TIMES * cell : W * TIMES * (cell + 1)]
        rows.append(line)
    cv2.imwrite(str(OUT / "compare.png"), np.concatenate(rows))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch":
        fetch()
    elif what == "fit":
        for cell in [int(c) for c in sys.argv[2:]] or [int(c) for c, row in LIST.items() if "file" in row and not row.get("by_hand")]:
            fit(cell)
    elif what == "make":
        make()
    else:
        print(__doc__)
