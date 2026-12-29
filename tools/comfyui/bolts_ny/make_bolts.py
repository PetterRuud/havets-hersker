"""The storm's lightning for Grafikk: ny, drawn in code after GANIM's (issue #13): the harbor's bolt (chunk 0, 31 x 73) and
the lookout's on the fleet card (chunk 1, 16 x 24), four frames each on one row, at four times their pixels:

    assets/harbor/ny/x4/bolts.png       assets/map/ny/x4/view_bolts.png

StormBolts shows the frames at 20 a second, so each stroke stands a twentieth of a second and jumps to the next, and the
last is only its foot. Where a stroke runs, forks and ends was read off the original's frames and is given here in their
pixels: the stem first, then its branches. Between those points the thread is broken up finer (crooked), thick and white
in the stem, thin and bluer in the branches, thinning out to their ends, with a violet glow round it.

    PYTHON -I tools/comfyui/bolts_ny/make_bolts.py

writes .shots/bolts/<sheet>.png too, the original over the new on a storm's sky. PYTHON is
~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SHOTS = ROOT / ".shots/bolts"
X = 4               # the sheet's pixels to the original's
FINE = 4            # drawn on this many times the sheet's
CORE = np.float32([255, 252, 250])      # B, G, R
EDGE = np.float32([255, 214, 196])
GLOW = np.float32([255, 150, 138])

HARBOR = [
    [[(15, 2), (15, 4), (17, 7), (16, 11), (16, 14), (17, 18), (16, 21), (18, 23), (16, 27), (13, 31), (12, 33), (14, 36), (14, 41), (12, 44)],
     [(16, 11), (14, 14), (12, 18), (11, 21)], [(12.5, 17), (14.5, 18.5), (16, 21)], [(18, 23), (18, 25.5), (19, 27)], [(16, 27), (16, 30)],
     [(12.5, 34), (11, 36)], [(14, 36), (16, 38), (16, 40)]],
    [[(14, 2), (14, 5), (13, 8), (14, 10), (13, 13), (15, 16), (16, 19), (14, 22), (15, 24), (16, 27), (15, 30), (16, 33), (17, 37), (15, 40), (15, 43), (13, 48), (15, 51), (15, 54)],
     [(15, 30), (13, 32), (12, 36), (13, 38), (15, 40)], [(14, 6), (15, 8)], [(14, 22), (13, 24)], [(17, 37), (18, 41)], [(15, 43), (17, 46)]],
    [[(15, 2), (16, 6), (16, 11), (17, 16), (16, 19), (16, 25), (16, 30), (17, 32), (15, 34), (17, 38), (18, 42), (15, 47), (15, 51), (16, 54), (17, 57), (15, 61)],
     [(17, 17), (19, 20), (20, 22)], [(15, 34), (13, 37), (13, 42), (15, 47)], [(13.5, 36), (11, 37)], [(13, 43), (11, 46)],
     [(16, 46), (18, 50), (20, 54), (22, 56), (22, 58), (21, 61)], [(22, 58), (24, 61)]],
    [[(15, 32), (15, 34), (13, 38), (15, 43), (14, 45), (13, 49), (14, 51), (13, 54), (15, 57), (14, 60)],
     [(15, 43), (18, 47), (18, 50), (19, 51)], [(18, 48), (15, 49), (14, 51)], [(13, 54), (11, 57)], [(15, 57), (16, 59), (17, 61)]],
]
LOOKOUT = [
    [[(7, 1), (8, 3), (8, 6), (7, 8), (7, 12), (7, 15), (7, 18), (8, 20)],
     [(8, 6), (11, 8), (12, 10), (13, 11)], [(11, 8), (9, 10)], [(7, 12), (9, 13), (10, 15)], [(7, 14), (5, 17), (4, 18)]],
    [[(8, 1), (7, 4), (7, 6), (9, 10), (8, 13), (8, 15), (9, 17), (8, 19), (6, 22)],
     [(7, 6), (4, 8), (3, 9)], [(4.5, 8), (6, 10)], [(8, 13), (5, 15), (7, 17)], [(9, 10.5), (10, 13)], [(9, 17), (10, 19), (9, 21)], [(7.5, 3.5), (9, 4)]],
    [[(7, 1), (8, 3), (8, 6), (6, 10), (6, 12), (7, 15), (7, 17), (8, 20), (6, 23)],
     [(6, 12.5), (4, 15), (3, 17)], [(7, 13), (9, 15), (10, 16)], [(7, 15), (5, 18), (4, 20)], [(8, 20.5), (9, 22)]],
    [[(8, 10), (8, 14), (7, 17), (6, 19), (5, 22)], [(8, 14), (11, 17), (9, 19)], [(7, 18), (7, 21), (8, 22)]],
]
SHEETS = {
    # name: the original, the sheet, a frame's size, the strokes, how thick the stem and a branch are (original pixels)
    "bolts": ("assets/harbor/bolts.png", "assets/harbor/ny/x4/bolts.png", (31, 73), HARBOR, 0.78, 0.46),
    "view_bolts": ("assets/map/view_bolts.png", "assets/map/ny/x4/view_bolts.png", (16, 24), LOOKOUT, 0.62, 0.38),
}


def crooked(points, rnd, much=0.24, least=1.1):
    """The line through the points, each stretch broken in the middle and moved aside, down to least pixels long."""
    out = [np.float32(points[0]) + 0.5]
    for a, b in zip(points, points[1:]):
        line = [np.float32(a) + 0.5, np.float32(b) + 0.5]
        while np.linalg.norm(line[1] - line[0]) > least:
            finer = [line[0]]
            for p, q in zip(line, line[1:]):
                way = q - p
                finer += [(p + q) / 2 + np.float32([-way[1], way[0]]) * rnd.uniform(-much, much), q]
            line = finer
        out += line[1:]
    return np.float32(out)


def stroke(size, strokes, stem, branch, seed):
    """One frame: how much of the thread and of its glow is at each fine pixel."""
    k = X * FINE
    w, h = size[0] * k, size[1] * k
    thread, halo = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    rnd = np.random.default_rng(seed)
    for n, points in enumerate(strokes):
        line = crooked(points, rnd)
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        far /= far[-1]
        for i in range(len(line) - 1):
            t = (far[i] + far[i + 1]) / 2
            # The stem comes thin out of the cloud and holds its thickness almost to the foot; a branch thins out all the way.
            wide = stem * min(1.0, 0.35 + 6 * t) * min(1.0, 0.45 + 3.2 * (1 - t)) if n == 0 else branch * (1 - 0.7 * t)
            light = min(1.0, 0.3 + 7 * t) if n == 0 else 1 - 0.45 * t
            one = np.zeros((h, w), np.uint8)
            a, b = [tuple(int(round(v * k * 16)) for v in p) for p in (line[i], line[i + 1])]
            cv2.line(one, a, b, 255, max(1, int(round(wide * k))), cv2.LINE_AA, 4)
            thread = np.maximum(thread, one.astype(np.float32) / 255 * light)
            halo = np.maximum(halo, one.astype(np.float32) / 255 * light * (1.0 if n == 0 else 0.6))
    return thread, halo


def frame(size, strokes, stem, branch, seed):
    k = X * FINE
    thread, halo = stroke(size, strokes, stem, branch, seed)
    near = cv2.GaussianBlur(halo, (0, 0), 0.55 * k) * 1.1
    wide = cv2.GaussianBlur(halo, (0, 0), 1.7 * k) * 1.5
    glow = np.clip(0.6 * near + 0.55 * wide, 0, 0.62)
    # Nothing at the cell's edges, or the smooth drawing would take it into the next frame.
    h, w = thread.shape
    x, y = np.minimum(np.arange(w), np.arange(w)[::-1]) / k, np.minimum(np.arange(h), np.arange(h)[::-1]) / k
    glow *= np.clip(x / 2.5, 0, 1)[None, :] * np.clip(y / 1.5, 0, 1)[:, None]
    inner = np.clip(cv2.GaussianBlur(thread, (0, 0), 0.12 * k) * 1.6 - 0.6, 0, 1)[..., None]
    body = EDGE * (1 - inner) + CORE * inner
    solid = thread + glow * (1 - thread)
    colour = (body * thread[..., None] + GLOW * (glow * (1 - thread))[..., None])
    return cv2.resize(np.dstack([colour, solid * 255]), (size[0] * X, size[1] * X), interpolation=cv2.INTER_AREA)


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    for name, (original, sheet, size, frames, stem, branch) in SHEETS.items():
        img = np.hstack([frame(size, strokes, stem, branch, 40 + n) for n, strokes in enumerate(frames)])
        a = img[..., 3:] / 255
        img[..., :3] = np.where(a > 1e-3, img[..., :3] / np.maximum(a, 1e-3), GLOW)
        img = np.clip(img + 0.5, 0, 255).astype(np.uint8)
        cv2.imwrite(str(ROOT / sheet), img)
        was = cv2.imread(str(ROOT / original), cv2.IMREAD_UNCHANGED)
        both = []
        for one in (cv2.resize(was, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST), img):
            a = one[..., 3:].astype(np.float32) / 255
            both.append(np.clip(one[..., :3] * a + np.float32([74, 58, 52]) * (1 - a), 0, 255).astype(np.uint8))
        cv2.imwrite(str(SHOTS / (name + ".png")), cv2.resize(np.vstack(both), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
        print("written", sheet, img.shape)


if __name__ == "__main__":
    main()
