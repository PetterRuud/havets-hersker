"""Repaints one building of the user's harbor picture for one of its states, in the picture's own paint:
a crop round the building (its box on the 640 x 480 picture, grown by a margin) goes to Tripo's
image-to-image with the prompt, the answer is lined up on the crop (SIFT matches on what did not
change, a homography: the editor returns a square and may stretch it unevenly), and the box is set
back into the full picture, feathered and colour-matched along its edge. Writes the full picture
of that state (the source for the next stage) and the patch (the box, RGBA, at the picture's size)
that the game lays over the base picture (Harbor.picture_texture).

    TRIPO_API_KEY=tsk_... PYTHON tools/comfyui/paint_patch.py SOURCE.png X,Y,W,H OUT_FULL.png OUT_PATCH.png "PROMPT" [MODEL]

PYTHON needs opencv-python-headless and tripo3d. MODEL is banana_pro (15 credits) by default. A PROMPT
of "-" repaints nothing: the patch is SOURCE's box as it is (the building taken out, from the picture
emptied for the 3D buildings).
"""
import asyncio
import os
import shutil
import sys
import tempfile

import cv2
import numpy as np
from tripo3d import TripoClient

MARGIN = 40      # picture pixels of surroundings round the box, for the line-up
UPSCALE = 3      # the crop is sent this much larger
FEATHER = 3.0    # the box's edge, in file pixels


async def repaint(path: str, prompt: str, model: str) -> str:
    async with TripoClient(api_key=os.environ["TRIPO_API_KEY"]) as client:
        task_id = await client.image_to_image(path, prompt=prompt, model=model)
        task = await client.wait_for_task(task_id, verbose=False)
        files = await client.download_task_models(task, os.path.dirname(path))
        print("repainted", task_id, task.status)
        return next(iter(files.values()))


def main() -> None:
    source, box, out_full, out_patch, prompt = sys.argv[1:6]
    model = sys.argv[6] if len(sys.argv) > 6 else "banana_pro"
    full = cv2.imread(source)
    k = full.shape[1] / 640
    x, y, w, h = [float(v) for v in box.split(",")]
    if prompt == "-":
        mask = np.zeros(full.shape[:2], np.float32)
        cv2.rectangle(mask, (int(x * k), int(y * k)), (int((x + w) * k), int((y + h) * k)), 1, -1)
        soft = cv2.GaussianBlur(mask, (0, 0), FEATHER)
        cv2.imwrite(out_full, full)
        cv2.imwrite(out_patch, np.dstack([full, np.clip(soft * 255, 0, 255).astype(np.uint8)]))
        print("wrote", out_full, out_patch)
        return
    cx0, cy0 = int(max(0, (x - MARGIN) * k)), int(max(0, (y - MARGIN) * k))
    cx1, cy1 = int(min(full.shape[1], (x + w + MARGIN) * k)), int(min(full.shape[0], (y + h + MARGIN) * k))
    crop = full[cy0:cy1, cx0:cx1]
    work = tempfile.mkdtemp()
    sent = os.path.join(work, "crop.png")
    cv2.imwrite(sent, cv2.resize(crop, None, fx=UPSCALE, fy=UPSCALE, interpolation=cv2.INTER_LANCZOS4))
    edit = cv2.imread(asyncio.run(repaint(sent, prompt, model)))
    # Line the answer up on the crop.
    sift = cv2.SIFT_create(6000)
    grey = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    k1, d1 = sift.detectAndCompute(grey(edit), None)
    k2, d2 = sift.detectAndCompute(grey(crop), None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.75 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good])
    hom, inliers = cv2.findHomography(src, dst, cv2.RANSAC, 2.5)
    print("lined up on", int(inliers.sum()), "of", len(good), "matches")
    warp = cv2.warpPerspective(edit, hom, (crop.shape[1], crop.shape[0]), flags=cv2.INTER_AREA,
                               borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    # The box, feathered, colour-matched along its inner edge.
    mask = np.zeros(full.shape[:2], np.float32)
    cv2.rectangle(mask, (int(x * k), int(y * k)), (int((x + w) * k), int((y + h) * k)), 1, -1)
    mask_crop = mask[cy0:cy1, cx0:cx1]
    edge = (mask_crop > 0.5) & (cv2.erode(mask_crop, np.ones((15, 15))) < 0.5)
    base = crop.astype(np.float32)
    for c in range(3):
        a, b = warp[..., c][edge], base[..., c][edge]
        warp[..., c] = (warp[..., c] - a.mean()) * (b.std() / max(a.std(), 1e-3)) + b.mean()
    soft = cv2.GaussianBlur(mask, (0, 0), FEATHER)
    painted = full.astype(np.float32).copy()
    s = soft[cy0:cy1, cx0:cx1, None]
    painted[cy0:cy1, cx0:cx1] = base * (1 - s) + warp * s
    painted = np.clip(painted, 0, 255).astype(np.uint8)
    cv2.imwrite(out_full, painted)
    patch = np.dstack([painted, np.clip(soft * 255, 0, 255).astype(np.uint8)])
    cv2.imwrite(out_patch, patch)
    shutil.rmtree(work, ignore_errors=True)
    print("wrote", out_full, out_patch)


if __name__ == "__main__":
    main()
