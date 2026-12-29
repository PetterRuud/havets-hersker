"""The picture on the fleet and port cards (FleetView) for "Grafikk: ny": the coast of tools/blender/coast_view.py, after the
original's PPANS, PHARBS and PFORTS, and the town views' grounds through the spyglass for PSIGHT (issue 13).

    PYTHON -I tools/comfyui/map_markers/make_view.py render [coast] [towns] [forts]     # Blender, into .shots/cards_ny/
    PYTHON -I tools/comfyui/map_markers/make_view.py sheets [pans] [harbors] [forts] [sights]     # the game's sheets

render takes some 25 minutes on an M1 Pro (run it under caffeinate; COAST_SAMPLES=16 gives a quick look). sheets writes to
assets/map/ny/x4/, four pixels to one of the original's:

- pans.jpg: the panorama of 526 x 105 in fair weather, storm and calm. The original has one land, the same in every weather,
  two waters (the calm's is the fair one's) and three skies, and so has this, but that the storm's land is STORM as light;
  FleetView draws the town and the fort in it so too.
- harbors.png: the town in its seven sizes, in cells of the window's 175 x 72 from the panorama's x 351 (HARBOR_NY), cut out
  as the harbor's parts are: laid over the bare coast it gives the render back.
- forts.png: the seven forts, six states each, cut out alike with their shadows, in cells of FORT_NY, seven a row.
- sights.jpg: PSIGHT's seven are ground 0 of the town's seven sets of MBACK, SIGHT_SCALE as large, its (313, 229) in the
  middle of a glass 96 across (found by matching, 2026-12-29), so these are the town views of the same grounds.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHOTS = os.path.join(ROOT, ".shots", "cards_ny")
OUT = os.path.join(ROOT, "assets/map/ny/x4")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
X = 4                               # the sheets' and the renders' pixels to one of the original's
STORM = (0.70, 0.71, 0.76)          # how light the land is in the storm: red, green, blue (FleetView.STORM_NY)
TOWN = (351, 0, 175, 72)            # FleetView.HARBOR_NY, coast_view.TOWN_BOX
FORT_FROM = (352, 6)                # coast_view.FORT_BOX's corner
FORT = (360, 9, 64, 46)             # FleetView.FORT_NY
JPEG = [cv2.IMWRITE_JPEG_QUALITY, 92]
SIGHT_SCALE, SIGHT_AT = 0.22, (313.0, 229.5)
GLASS = (87.5, 50.5, 48.0)          # the spyglass in its 175 x 105: the middle, the radius


def read(name, alpha=False):
    p = cv2.imread(os.path.join(SHOTS, name + ".png"), cv2.IMREAD_UNCHANGED)
    assert p is not None, name
    p = p.astype(np.float32) / (65535 if p.dtype == np.uint16 else 255)
    return p if alpha else p[..., :3]


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def eight(p):
    return np.clip(p * 255 + 0.5, 0, 255).astype(np.uint8)


def pans():
    fair, rough, land = read("coast_a", True), read("coast_b", True), read("land", True)[..., 3:]
    rows = []
    for weather, sky in zip((fair, rough, fair), "abc"):
        seen = weather[..., :3] * weather[..., 3:] + read("sky_" + sky) * (1 - weather[..., 3:])
        if sky == "b":
            dim = fair[..., :3] * np.float32(STORM[::-1])
            seen = seen * (1 - land) + dim * land
        rows.append(eight(seen))
    cv2.imwrite(os.path.join(OUT, "pans.jpg"), np.vstack(rows), JPEG)


def over_sky(name):
    """A render with the sky behind it left clear, laid on a middle blue so that two can be told apart."""
    p = read(name, True)
    return p[..., :3] * p[..., 3:] + np.float32((0.72, 0.52, 0.40)) * (1 - p[..., 3:]), p[..., 3]


def cut(off, on, solid):
    """The picture that turns off into on when it is laid over it: the least cover a colour from 0 to 1 can do it with,
    whole where solid is."""
    change = cv2.GaussianBlur(np.abs(on - off).max(-1), (0, 0), 1.6)
    on = off + (on - off) * np.maximum(solid, smooth(change, 0.014, 0.04))[..., None]
    cover = np.maximum((1 - on / np.maximum(off, 1e-3)).max(-1), ((on - off) / np.maximum(1 - off, 1e-3)).max(-1))
    cover = np.clip(np.maximum(cover, solid), 0, 1)
    colour = np.clip((on - (1 - cover)[..., None] * off) / np.maximum(cover, 1e-3)[..., None], 0, 1)
    cover[cover < 0.015] = 0
    colour[cover == 0] = 0
    return np.dstack([colour, cover])


def harbors():
    off, clear = over_sky("town_0")
    cells = []
    for size in range(1, 8):
        on, land = over_sky("town_%d" % size)
        # Where the picture has much changed it is the town's own, whole, whatever lies behind (the sky is another in each weather).
        change = cv2.GaussianBlur(np.abs(on - off).max(-1), (0, 0), 1.2)
        solid = smooth(change, 0.05, 0.11) * land
        solid = np.where(np.abs(land - clear) > 0.02, land, solid)
        cells.append(eight(cut(off, on, solid)))
    cv2.imwrite(os.path.join(OUT, "harbors.png"), np.hstack(cells), [cv2.IMWRITE_PNG_COMPRESSION, 9])


def forts():
    off, _ = over_sky("fort_0")
    x, y, w, h = FORT
    x0, y0 = (x - FORT_FROM[0]) * X, (y - FORT_FROM[1]) * X
    w, h = w * X, h * X
    sheet = np.zeros((6 * h, 7 * w, 4), np.uint8)
    down, along = np.mgrid[0:off.shape[0], 0:off.shape[1]]
    # Its shadow dies out before the cell's edge.
    edge = np.minimum(np.minimum(along - x0, x0 + w - 1 - along), np.minimum(down - y0, y0 + h - 1 - down))
    for size in range(1, 8):
        for hurt in range(6):
            name = "fort_%d_%d" % (size, hurt)
            solid = read(name + "_mask", True)[..., 3]
            on, _ = over_sky(name)
            on = off + (on - off) * np.maximum(solid, smooth(edge, 0, 24))[..., None]
            frame = (size - 1) * 6 + hurt
            sheet[frame // 7 * h:(frame // 7 + 1) * h, frame % 7 * w:(frame % 7 + 1) * w] = eight(cut(off, on, solid))[y0:y0 + h, x0:x0 + w]
    cv2.imwrite(os.path.join(OUT, "forts.png"), sheet, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def sights():
    sys.path.insert(0, os.path.join(HERE, "..", "news_ny"))
    import telescope as T
    k = SIGHT_SCALE * X / T.VIEW_SCALE
    cx, cy, r = (v * X for v in GLASS)
    away = np.hypot(*np.meshgrid(np.arange(175 * X) + 0.5 - cx, np.arange(105 * X) + 0.5 - cy)) / r
    glass = np.clip((1 - away) * r + 0.5, 0, 1) * (1 - 0.5 * np.clip((away - 0.82) / 0.18, 0, 1) ** 2)
    cells = []
    for number in range(1, 8):
        land = T.panorama(T.FILMS[number])
        small = cv2.resize(land, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).astype(np.float32)
        ox, oy = k * (T.WING + T.VIEW_SCALE * SIGHT_AT[0]) - cx, k * T.VIEW_SCALE * SIGHT_AT[1] - cy
        view = cv2.warpAffine(small, np.float32([[1, 0, ox], [0, 1, oy]]), (175 * X, 105 * X), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        cells.append(np.clip(view * glass[..., None] + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(os.path.join(OUT, "sights.jpg"), np.hstack(cells), JPEG)


if __name__ == "__main__":
    what, names = sys.argv[1], sys.argv[2:]
    if what == "render":
        os.makedirs(SHOTS, exist_ok=True)
        for name_ in names or ("coast", "towns", "forts"):
            run = subprocess.run([BLENDER, "-b", "-P", os.path.join(ROOT, "tools/blender/coast_view.py"), "--", name_, SHOTS], capture_output=True, text=True)
            print("\n".join(l for l in (run.stdout + run.stderr).splitlines() if l.startswith(("RENDERED", "Traceback", "  File")) or "Error" in l))
    else:
        for name_ in names or ("pans", "harbors", "forts", "sights"):
            {"pans": pans, "harbors": harbors, "forts": forts, "sights": sights}[name_]()
