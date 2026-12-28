"""Paints the user's harbor or town picture out to the sides for wide windows, in square steps: a square of
the picture's edge so far (its inner half) and grey (its outer half) goes to Tripo's image-to-image
with the prompt to fill the grey (a square input comes back in the same framing; a wide one was
redrawn from scratch); the answer is lined up on the inner half with a homography and its outer half
added, its last SEAM columns fading to the picture's edge. Steps repeat until the wing is WING pixels wide. Writes LEFT.png and
RIGHT.png, each WING x the picture's height.

    TRIPO_API_KEY=tsk_... PYTHON tools/comfyui/extend_picture.py PICTURE.png LEFT.png RIGHT.png [WING] [MODEL] [harbor|town]

WING is 853 by default: the picture is 1024 wide, so with both wings it spans 32:9, the widest window
the game takes. PYTHON needs opencv-python-headless and tripo3d.
"""
import asyncio
import os
import sys
import tempfile

import cv2
import numpy as np
from tripo3d import TripoClient

# Columns at each join that fade to the picture's edge (seam).
SEAM = 3
PROMPT = ("This is the {side} edge of a low-poly painted harbor scene; the plain grey area on its {side} is "
          "empty. Paint the grey area as the scene's continuation in exactly the same low-poly painted "
          "style, colours, light and camera angle: {what}. Continue the horizon, the hills, the shore line "
          "and the sea seamlessly from the picture. No buildings, no town, no ships, no people, no text, no "
          "frame, no clouds: the same plain pale blue sky. Keep the existing picture part unchanged, pixel "
          "for pixel, in the same place and size.")
WHAT = {
    "left": "more open sea with soft polygon facets in the foreground and middle, and far off low-poly "
            "mountains and green hills with conifer woods along the horizon",
    "right": "more green low-poly hills with conifer woods and fields rolling away, a sandy beach and the "
             "shallow sea along the bottom continuing the shore",
}
# The town picture: the town goes on at the back and thins out to the sides; no open sand fields (the
# lots are only in the middle picture).
TOWN_PROMPT = ("This is the {side} edge of a low-poly painted medieval town scene; the plain grey area on its "
               "{side} is empty. Paint the grey area as the scene's continuation in exactly the same low-poly "
               "painted style, colours, light and camera angle: {what}. Continue the sea along the top, the "
               "rows of houses and the grass seamlessly from the picture. No large open sand fields, no "
               "people, no text, no frame, no clouds. Keep the existing picture part unchanged, pixel for "
               "pixel, in the same place and size.")
TOWN_WHAT = {
    "left": "more of the town's brown houses with dark red roofs at the back thinning out towards the edge, "
            "green meadows and dense conifer woods in the middle and front",
    "right": "more of the town's brown houses with dark red roofs at the back and middle thinning out "
             "towards the edge, green meadows and clumps of conifer trees in the front",
}
SCENE = {"prompt": PROMPT, "what": WHAT}


async def repaint(path: str, prompt: str, model: str) -> str:
    async with TripoClient(api_key=os.environ["TRIPO_API_KEY"]) as client:
        task_id = await client.image_to_image(path, prompt=prompt, model=model)
        task = await client.wait_for_task(task_id, verbose=False)
        files = await client.download_task_models(task, os.path.dirname(path))
        print("painted", task_id, task.status)
        return next(iter(files.values()))


def step(strip: np.ndarray, which: str, model: str) -> np.ndarray:
    """One square step: the outer half of a square is grey, the inner half the picture's edge so far;
    the answer is lined up on that inner half and its outer half returned (h x h/2)."""
    h = strip.shape[0]
    half = h // 2
    edge = strip[:, :half] if which == "left" else strip[:, -half:]
    grey = np.full((h, half, 3), 160, np.uint8)
    canvas = np.hstack([grey, edge] if which == "left" else [edge, grey])
    work = tempfile.mkdtemp()
    sent = os.path.join(work, which + ".png")
    cv2.imwrite(sent, canvas)
    answer = cv2.imread(asyncio.run(repaint(sent, SCENE["prompt"].format(side=which, what=SCENE["what"][which]), model)))
    sift = cv2.SIFT_create(8000)
    grey_of = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    mask = np.zeros(canvas.shape[:2], np.uint8)
    if which == "left":
        mask[:, half:] = 255
    else:
        mask[:, :half] = 255
    k1, d1 = sift.detectAndCompute(grey_of(answer), None)
    k2, d2 = sift.detectAndCompute(grey_of(canvas), mask)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.75 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good])
    hom, inliers = cv2.findHomography(src, dst, cv2.RANSAC, 2.5)
    print(which, "step lined up on", int(inliers.sum()), "of", len(good), "matches")
    warp = cv2.warpPerspective(answer, hom, (h, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    near = warp[:, half:half + 60] if which == "left" else warp[:, half - 60:half]
    real = canvas[:, half:half + 60] if which == "left" else canvas[:, half - 60:half]
    for c in range(3):
        warp[..., c] = (warp[..., c] - near[..., c].mean()) * (real[..., c].std() / max(near[..., c].std(), 1e-3)) \
            + real[..., c].mean()
    out = warp[:, :half] if which == "left" else warp[:, half:]
    return seam(out, edge, which)


def seam(out: np.ndarray, edge: np.ndarray, which: str) -> np.ndarray:
    """The painted half's last few columns towards the picture fade to the picture's edge column, so the
    two meet without a step. (Until 2026-12-08 this blended the picture's first BLEND columns into the
    painted ones, which repeated them at every join; fix_wing_seams.py mended the wings made so.)"""
    out = out.astype(np.float32)
    u = np.linspace(0, 1, SEAM + 1)[1:][None, :, None]
    if which == "left":
        out[:, -SEAM:] = out[:, -SEAM:] * (1 - u) + edge[:, :1].astype(np.float32) * u
    else:
        u = u[:, ::-1]
        out[:, :SEAM] = out[:, :SEAM] * (1 - u) + edge[:, -1:].astype(np.float32) * u
    return np.clip(out, 0, 255).astype(np.uint8)


def side(picture: np.ndarray, which: str, wing: int, model: str) -> np.ndarray:
    """Square steps outwards until the wing is wide enough."""
    strip = picture
    added = []
    while sum(a.shape[1] for a in added) < wing:
        part = step(strip, which, model)
        added.append(part)
        strip = np.hstack([part, strip] if which == "left" else [strip, part])
    done = np.hstack(added[::-1]) if which == "left" else np.hstack(added)
    return done[:, -wing:] if which == "left" else done[:, :wing]


def main() -> None:
    picture = cv2.imread(sys.argv[1])
    wing = int(sys.argv[4]) if len(sys.argv) > 4 else 853
    model = sys.argv[5] if len(sys.argv) > 5 else "banana_pro"
    if len(sys.argv) > 6 and sys.argv[6] == "town":
        SCENE.update(prompt=TOWN_PROMPT, what=TOWN_WHAT)
    cv2.imwrite(sys.argv[2], side(picture, "left", wing, model))
    cv2.imwrite(sys.argv[3], side(picture, "right", wing, model))
    print("wrote", sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    main()
