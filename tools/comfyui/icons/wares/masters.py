"""The masters of the wares and mission objects built in code (wares.json, build_wares.py), for the two tools that
make their sheets, goods/make_sheet.py and icons/things/make_sheets.py.

    PYTHON -I tools/comfyui/icons/wares/masters.py [ID ...]     # renders them, all or the ids given

master(id) gives one as a picture. One of several layers (icon_render.py's "layer") has a dark line round each
layer where it lies over those behind it, as the original draws its beans, tusks and swords: drawn here, as wide as
the sheets' own line will be when the picture is fitted into their box.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
SPEC = json.load(open(os.path.join(HERE, "wares.json")))
WARES = {i["id"]: i for i in SPEC["icons"]}
LINE = np.array([0x0c, 0x0c, 0x0c], np.float32) / 255
LINE_W, BOX = 2.0, 84        # the line between two layers, and the box of the sheets, at 4x


def render(ids=()):
    subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", os.path.join(HERE, "render.py"), "--", os.path.join(HERE, "wares.json"),
                    os.path.join(HERE, "render")] + list(ids), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def read(name):
    f = os.path.join(HERE, "render", name + ".png")
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def master(ident):
    whole = read(ident)
    parts, n = [], 0
    while (img := read("%s_L%d" % (ident, n))) is not None:
        parts.append(img.astype(np.float32) / 255)
        n += 1
    if whole is None or len(parts) < 2:
        return whole
    ys, xs = np.nonzero(whole[:, :, 3] > 8)
    width = WARES[ident].get("line", LINE_W) * max(np.ptp(xs) + 1, np.ptp(ys) + 1) / BOX
    col, alpha = parts[0][:, :, :3], parts[0][:, :, 3]
    for part in parts[1:]:
        own = part[:, :, 3]
        d = cv2.distanceTransform(1 - (own >= 0.3).astype(np.uint8), cv2.DIST_L2, 5)
        line = np.clip(width + 0.5 - d, 0, 1) * (alpha >= 0.3)
        col = col * (1 - line[:, :, None]) + LINE * line[:, :, None]
        out = own + alpha * (1 - own)
        col = (part[:, :, :3] * own[:, :, None] + col * (alpha * (1 - own))[:, :, None]) / np.maximum(out, 1e-6)[:, :, None]
        alpha = out
    return np.clip(np.dstack([col, alpha]) * 255 + 0.5, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    render(sys.argv[1:])
