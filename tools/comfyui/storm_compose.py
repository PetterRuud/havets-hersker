"""Composes the harbor's storm look (issue #24) from the repaints storm_picture.py keeps in refs/: the
repaint's sky and sea behind the user's own land, the land under one colour change fitted to the
repaint's land. Works on the whole panorama (left wing, picture, right wing), so nothing steps at a join.

    PYTHON -I tools/comfyui/storm_compose.py            # the storm's three pictures and the colour change

Writes assets/harbor/ny/storm/harbor_bare.png, storm/wide/left.png and right.png, storm/yard/*.png (the
yard's patches, whose cove shows the storm's sea, already in the storm's colours) and
src/data/harbor_storm.json (Harbor.storm_paths, Harbor.storm_grade_path, Harbor.patch_look). PYTHON needs
opencv-python-headless and numpy (~/Developer/ComfyUI/.venv).
"""
import json
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FAIR = {"left": "assets/harbor/ny/wide/left.png", "center": "assets/harbor/ny/harbor_bare.png",
        "right": "assets/harbor/ny/wide/right.png"}
# The three as they were when the repaint was made, before mend_shore.py and even_wings.py: the answers
# line up on these and the colour change is fitted on them.
REPAINTED = {"left": "tools/comfyui/refs/wide_left_choppy.png", "center": "tools/comfyui/refs/harbor_bare_with_seam.png",
             "right": "tools/comfyui/refs/wide_right_with_seam.png"}
OUT = "assets/harbor/ny/storm/"
GRADE = "src/data/harbor_storm.json"
WING, WIDE, HIGH = 853, 1024, 768
HORIZON = 204           # the first row that can be sea
# A wing is repainted with this much of the finished storm beside it (a 4:3 crop in all).
STRIP = WIDE - WING
# The cove behind the yard's posts on the picture (x, y, x, y): small scraps of water, let through.
COVE = (690, 380, 785, 445)
YARD = "assets/harbor/ny/yard/"
# The crops' places on the panorama.
AT = {"left": 0, "center": WING, "right": WING + WIDE - STRIP}


def panorama(pictures: dict = FAIR) -> np.ndarray:
    """The fair picture between its wings."""
    return np.hstack([cv2.imread(os.path.join(ROOT, pictures[k])) for k in ("left", "center", "right")])


def blues(fair: np.ndarray) -> np.ndarray:
    return cv2.inRange(cv2.cvtColor(fair, cv2.COLOR_BGR2HSV), (84, 28, 70), (118, 255, 255))


def water_and_sky(fair: np.ndarray, picture_x: int = 0) -> np.ndarray:
    """How much of each pixel is sea or sky (0..1): the picture's blues, which nothing on land has but
    the kontor's windows and two awnings, small patches that are left out (all but the cove's).
    picture_x is where the harbor picture starts on fair."""
    blue = blues(fair)
    count, label, stats, _ = cv2.connectedComponentsWithStats(blue, connectivity=4)
    big = np.zeros(count, bool)
    big[1:] = stats[1:, cv2.CC_STAT_AREA] > 1500
    mask = big[label].astype(np.uint8)
    # Slivers of water between the pier's posts and of sky between the trees belong to it as well.
    near = cv2.dilate(mask, np.ones((9, 9), np.uint8))
    small = (blue > 0) & (near > 0) & ~big[label]
    mask[small] = 1
    x0, y0, x1, y1 = COVE[0] + picture_x, COVE[1], COVE[2] + picture_x, COVE[3]
    if 0 <= x0 and x1 <= fair.shape[1]:
        mask[y0:y1, x0:x1] |= (blue[y0:y1, x0:x1] > 0).astype(np.uint8)
    # Pinholes in the sea and sky.
    holes, hole_label, hole_stats, _ = cv2.connectedComponentsWithStats(1 - mask, connectivity=4)
    for i in range(1, holes):
        if hole_stats[i, cv2.CC_STAT_AREA] < 12:
            mask[hole_label == i] = 1
    # One pixel into the land, where the fair sea and sky show through the edge, and a soft step.
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3)))
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.6)


def without_posts(water: np.ndarray, fair: np.ndarray, picture_x: int = 0, dark: int = 105) -> np.ndarray:
    """The water less the yard's posts in the cove, whose dark wood is as blue as the sea."""
    x0, y0, x1, y1 = COVE[0] + picture_x, COVE[1], COVE[2] + picture_x, COVE[3] + 25
    wood = (fair[y0:y1, x0:x1].max(-1) < dark).astype(np.float32)
    out = water.copy()
    out[y0:y1, x0:x1] *= 1 - cv2.GaussianBlur(wood, (0, 0), 0.5)
    return out


def lined_up(answer: np.ndarray, sent: np.ndarray) -> np.ndarray:
    """The answer laid on what was sent: SIFT matches on the land, a homography (as paint_patch.py)."""
    sift = cv2.SIFT_create(12000)
    grey = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    land = ((water_and_sky(sent) < 0.05) * 255).astype(np.uint8)
    big = cv2.resize(sent, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    k1, d1 = sift.detectAndCompute(grey(answer), None)
    k2, d2 = sift.detectAndCompute(grey(big), cv2.resize(land, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.75 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good]) / 2
    hom, inliers = cv2.findHomography(src, dst, cv2.RANSAC, 1.5)
    print("lined up on", int(inliers.sum()), "of", len(good), "matches")
    shrink = answer.shape[1] / sent.shape[1]
    soft = cv2.GaussianBlur(answer, (0, 0), 0.35 * shrink)
    return cv2.warpPerspective(soft, hom, (sent.shape[1], sent.shape[0]), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)


def fitted(fair: np.ndarray, storm: np.ndarray, water: np.ndarray) -> np.ndarray:
    """The land's one colour change from fair to storm, a 3 x 4 matrix on r, g, b, 1 (0..1): least
    squares on the blurred land, twice, the second without the pixels the first misses."""
    keep = cv2.erode((water < 0.02).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    a = cv2.GaussianBlur(fair, (0, 0), 1.5)[keep][:, ::-1] / 255.0
    b = cv2.GaussianBlur(storm, (0, 0), 1.5)[keep][:, ::-1] / 255.0
    x = np.hstack([a, np.ones((len(a), 1))])
    use = np.ones(len(a), bool)
    for _ in range(2):
        m = np.linalg.lstsq(x[use], b[use], rcond=None)[0].T
        miss = np.abs(x @ m.T - b).max(1)
        use = miss < np.percentile(miss, 85)
    return m


def graded(fair: np.ndarray, m: np.ndarray) -> np.ndarray:
    rgb = fair[..., ::-1].astype(np.float32) / 255
    out = rgb @ m[:, :3].T.astype(np.float32) + m[:, 3].astype(np.float32)
    return np.clip(out[..., ::-1] * 255, 0, 255)


def center_layers() -> tuple:
    fair = cv2.imread(os.path.join(ROOT, FAIR["center"]))
    sent = cv2.imread(os.path.join(ROOT, REPAINTED["center"]))
    storm = lined_up(cv2.imread(os.path.join(HERE, "refs", "storm_center.png")), sent)
    return fair, storm, fitted(sent, storm, water_and_sky(sent))


def wing_input(side: str) -> np.ndarray:
    """A wing's 4:3 crop of the panorama, the strip next to the picture already in the storm."""
    fair, storm, m = center_layers()
    whole = panorama()
    w = water_and_sky(fair)[..., None]
    whole[:, WING:WING + WIDE] = np.clip(graded(fair, m) * (1 - w) + storm * w, 0, 255).astype(np.uint8)
    return whole[:, AT[side]:AT[side] + WIDE]


def yard_patches(m: np.ndarray, sea: np.ndarray, fair: np.ndarray) -> None:
    """The yard's patches in the storm: their land under the colour change, their cove the storm's sea
    (painted on under what stands before it in the picture), a quarter brighter in the lit twins."""
    # Grown, as the repaint's posts stand a few pixels off the picture's.
    dry = cv2.dilate(((water_and_sky(fair) < 0.95) * 255).astype(np.uint8), np.ones((13, 13), np.uint8))
    x0, y0, x1, y1 = 640, 340, 1010, 560
    under = sea.copy()
    under[y0:y1, x0:x1] = cv2.inpaint(sea[y0:y1, x0:x1].astype(np.uint8), dry[y0:y1, x0:x1], 7, cv2.INPAINT_TELEA)
    for name in ("idle", "none", "idle_lit", "work_lit"):
        patch = cv2.imread(os.path.join(ROOT, YARD, name + ".png"), cv2.IMREAD_UNCHANGED)
        water = cv2.dilate((blues(patch[..., :3]) > 0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3)))
        w = cv2.GaussianBlur(water.astype(np.float32), (0, 0), 0.6)
        w = without_posts(w, patch[..., :3], 0, 125 if name.endswith("_lit") else 105)[..., None]
        wet = np.clip(under * (1.25 if name.endswith("_lit") else 1.0), 0, 255)
        rgb = np.clip(graded(patch[..., :3], m) * (1 - w) + wet * w, 0, 255).astype(np.uint8)
        os.makedirs(os.path.join(ROOT, OUT, "yard"), exist_ok=True)
        cv2.imwrite(os.path.join(ROOT, OUT, "yard", name + ".png"), np.dstack([rgb, patch[..., 3]]))


def composed() -> tuple:
    """The storm's panorama, the land's colour change, and the sky and sea alone."""
    fair_center, storm_center, m = center_layers()
    fair, sent = panorama(), panorama(REPAINTED)
    sky_sea = np.zeros(fair.shape, np.float32)
    sky_sea[:, WING:WING + WIDE] = storm_center
    for side in ("left", "right"):
        x0 = AT[side]
        answer = os.path.join(HERE, "refs", "storm_%s_sea.png" % side)
        if not os.path.exists(answer):
            answer = os.path.join(HERE, "refs", "storm_%s.png" % side)
        part = lined_up(cv2.imread(answer), sent[:, x0:x0 + WIDE]).astype(np.float32)
        # The strip both have: the wing's answer takes the centre's colours there and fades into it.
        strip = slice(WIDE - STRIP, WIDE) if side == "left" else slice(0, STRIP)
        here = slice(x0 + strip.start, x0 + strip.stop)
        water = water_and_sky(sent[:, x0:x0 + WIDE])[:, strip] > 0.9
        for rows in (slice(0, HIGH // 3), slice(HIGH // 3, HIGH)):   # the sky and the sea apart
            use = water[rows]
            if use.sum() < 500:
                continue
            shift = np.median(sky_sea[rows, here][use], 0) - np.median(part[rows][:, strip][use], 0)
            part[rows] += np.clip(shift, -25, 25)
        u = np.linspace(0, 1, STRIP)[None, :, None]
        u = u * u * (3 - 2 * u)
        if side == "right":
            u = u[:, ::-1]
        # u: how much of the centre (towards the picture's middle).
        sky_sea[:, here] = part[:, strip] * (1 - u) + sky_sea[:, here] * u
        rest = slice(0, WING) if side == "left" else slice(STRIP, WIDE)
        sky_sea[:, x0 + rest.start:x0 + rest.stop] = part[:, rest]
    w = without_posts(water_and_sky(fair, WING), fair, WING)
    # Above the horizon the fair picture's blue is bright sky; a dark face taken for it is a mountain's shaded side
    # (all but its rim, where the fair sky would show).
    dark = ((fair[:HORIZON].max(-1) < 170) & (w[:HORIZON] > 0.5)).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    _, label, stats, _ = cv2.connectedComponentsWithStats(dark)
    face = (dark > 0) & (stats[label, cv2.CC_STAT_AREA] > 300)
    face = cv2.erode(cv2.morphologyEx(face.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), np.ones((3, 3), np.uint8))
    w[:HORIZON] *= 1 - cv2.GaussianBlur(face.astype(np.float32), (0, 0), 0.6)
    w = w[..., None]
    return np.clip(graded(fair, m) * (1 - w) + sky_sea * w, 0, 255).astype(np.uint8), m, sky_sea


def main() -> None:
    done, m, sky_sea = composed()
    yard_patches(m, sky_sea[:, WING:WING + WIDE], cv2.imread(os.path.join(ROOT, FAIR["center"])))
    os.makedirs(os.path.join(ROOT, OUT, "wide"), exist_ok=True)
    cv2.imwrite(os.path.join(ROOT, OUT, "wide/left.png"), done[:, :WING])
    cv2.imwrite(os.path.join(ROOT, OUT, "harbor_bare.png"), done[:, WING:WING + WIDE])
    cv2.imwrite(os.path.join(ROOT, OUT, "wide/right.png"), done[:, WING + WIDE:])
    with open(os.path.join(ROOT, GRADE), "w") as f:
        json.dump({"rows": [[round(float(v), 4) for v in row[:3]] for row in m],
                   "offset": [round(float(row[3]), 4) for row in m]}, f, indent="\t")
        f.write("\n")
    print("grade", m.round(3).tolist())


if __name__ == "__main__":
    main()
