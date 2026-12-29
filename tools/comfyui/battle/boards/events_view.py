"""The eleven pictures of the box after a battle (BEREIGX) for Grafikk: ny, 960 x 576 each, four times the original's.

    PYTHON -I tools/comfyui/battle/boards/events_view.py render [N ...]      # their scenes in Blender (ten minutes for all)
    PYTHON -I tools/comfyui/battle/boards/events_view.py compare OUT.jpg     # each original over the new one

Six of the original's nine different pictures are frames of its news films and pictures of its mission letter, taken down to
the battle's colours (found by laying them over each other: 0.93 to 0.999 alike). Four of those are ny's own scenes of the
same, rendered at the same frame, and graded to the colours the box's picture has. The first, whose great ship the film shows
otherwise, the fifth, for its sky, and the other three are events_scenes.py's. battle_sheets.py lays them into events.jpg.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy)."""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMFY = HERE.parents[1]
RENDER = HERE / "render/events"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
SIZE = (960, 576)
SAME = {9: 7, 10: 4}    # BEREIGX has one picture for the two

# What is rendered: a news film and its frame, a mission picture, or None for events_scenes.py; then the grade: how much of the
# colour is kept, and red, green and blue each times and plus.
PICTURES = {
    0: (None, 1.0, (1.0, 1.0, 1.0), (0, 0, 0)),                           # the fleet has won
    1: (("escra07", 31), 1.0, (0.86, 0.76, 1.0), (-4, 3, 7)),             # the harbor has won
    2: (None, 1.0, (0.96, 0.96, 0.96), (0, 0, 0)),                           # a draw
    3: (None, 1.0, (1.05, 1.05, 1.05), (0, 0, 0)),                        # both give up
    4: (2, 1.0, (1.02, 0.97, 0.95), (-48, -42, -50)),                     # a fleet comes out to defend; 10, one has escaped
    5: (None, 0.92, (0.88, 0.88, 0.92), (-8, -5, -4)),                    # no fort
    6: (("escra10", 61), 1.1, (0.88, 0.90, 0.95), (-3, 1, -3)),           # the fleet has lost
    7: (("escra02", 29), 0.9, (0.79, 0.76, 0.76), (5, 9, 7)),             # the harbor has lost; 9, won against a fort
    8: (None, 1.0, (0.96, 0.96, 0.96), (0, 0, 0)),                        # the fort's booty
}


def source(n):
    what = PICTURES[n][0]
    if what is None:
        return RENDER / ("event_%d.png" % n)
    if isinstance(what, int):
        return RENDER / ("mission_%d.png" % what)
    return RENDER / what[0] / ("%03d.png" % what[1])


def render(numbers):
    def run(script, *args):
        subprocess.run([BLENDER, "-b", "-P", str(COMFY / script), "--", str(RENDER), *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for n in numbers:
        what = PICTURES[n][0]
        if what is None:
            run("battle/boards/events_scenes.py", str(n))
        elif isinstance(what, int):
            run("missions_ny/missions_scenes.py", str(what))
        else:
            run("news_ny/news_films.py", "films=" + what[0], "frames=%d" % what[1], "scale=8", "samples=96")
        print("event", n, "rendered", flush=True)


def picture(n):
    """BEREIGX's picture n, BGR."""
    n = SAME.get(n, n)
    _, colour, times, plus = PICTURES[n]
    img = cv2.resize(cv2.imread(str(source(n))), SIZE, interpolation=cv2.INTER_AREA).astype(np.float32)
    grey = (img @ np.float32((0.114, 0.587, 0.299)))[..., None]
    img = grey + (img - grey) * colour
    return np.clip(img * np.float32(times[::-1]) + np.float32(plus[::-1]) + 0.5, 0, 255).astype(np.uint8)


def compare(out):
    old = cv2.imread(str(ROOT / "assets/battle/events.png"))
    cells = []
    for n in range(9):
        a = cv2.resize(old[:, 240 * n:240 * n + 240], (640, 384), interpolation=cv2.INTER_NEAREST)
        cells.append(np.vstack([a, cv2.resize(picture(n), (640, 384), interpolation=cv2.INTER_AREA)]))
    cv2.imwrite(out, np.vstack([np.hstack(cells[k:k + 3]) for k in (0, 3, 6)]), [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == "__main__":
    if sys.argv[1] == "render":
        render([int(a) for a in sys.argv[2:]] or sorted(PICTURES))
    else:
        compare(sys.argv[2])
