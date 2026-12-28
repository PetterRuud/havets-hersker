"""The harbor's storm look for "Grafikk: ny" (issue #24): Tripo's image-to-image repaints the user's
harbor picture as in a storm, then each wing from a 4:3 crop that already holds a strip of the finished
storm, so the clouds and waves run on across the joins. The answers are kept as they came in refs/, so
the composing (storm_compose.py) can be tried again without spending credits.

    PYTHON -I tools/comfyui/storm_picture.py [center|left|right|left_sea ...]

Runs the signed-in `tripo` command line tool (npm tripo-cli; `tripo login`), so no key is needed here.
PYTHON needs opencv-python-headless (~/Developer/ComfyUI/.venv). banana_pro at 2K, 15 credits a picture.
A picture whose answer is already in refs/ is skipped; the wings need the centre's first. The left
wing's answer kept a smooth sea beside the strip, with a step between them, so left_sea sends the
composed crop once more for its sea alone (storm_compose.py then reads that answer for the left wing).
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import storm_compose  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STYLE = (
    "same low-poly 3D style with flat facets. {change} a sky full of dark grey low-poly storm clouds in "
    "many shades with a few paler breaks, dim cold light over everything, the sea dark grey-green with "
    "rough faceted waves and white caps. Keep every building, tree, hill, mountain, pier, road, "
    "shoreline and the castle exactly where they are and the same shape and size. No rain streaks, no "
    "lightning, no ships, no text."
)
CENTER = "The same picture, same camera and framing, " + STYLE.format(
    change="Change only the weather to a heavy storm at sea:")
WING = (
    "The same picture, same camera and framing, " + STYLE.format(
        change="A strip along the {side} edge already shows a heavy storm at sea; the rest still has fair "
               "weather. Keep that strip exactly as it is and change the weather of all the rest to the "
               "same storm, its clouds, waves and light running on from the strip without any seam:")
)
SEA = (
    "The same picture, same camera and framing, same low-poly 3D style with flat facets and the same colours. "
    "Change only the sea in the lower left and middle: it is too smooth there, and a straight vertical "
    "line runs down the sea at the right where two kinds of water meet. Paint the whole sea as one, with "
    "the same rough, long, faceted storm waves, dark grey-green troughs and thin white caps as the sea at "
    "the right edge, larger towards the bottom, with no vertical line anywhere. Keep the clouds, the "
    "mountains, the hills, the trees, the shoreline and the right edge exactly as they are. No ships, no text."
)


def repaint(name: str) -> None:
    out = os.path.join(HERE, "refs", "storm_%s.png" % name)
    if os.path.exists(out):
        print("kept", out)
        return
    work = tempfile.mkdtemp()
    sent = os.path.join(work, name + ".png")
    if name == "center":
        shutil.copy(os.path.join(storm_compose.ROOT, storm_compose.FAIR["center"]), sent)
        prompt = CENTER
    elif name == "left_sea":
        cv2.imwrite(sent, storm_compose.composed()[0][:, :storm_compose.WIDE])
        prompt = SEA
    else:
        cv2.imwrite(sent, storm_compose.wing_input(name))
        prompt = WING.format(side="right" if name == "left" else "left")
    subprocess.run(["tripo", "generate", "image-to-image", sent, "--model", "banana_pro", "-p", "aspect_ratio=4:3",
                    "-p", "size=2K", "--name", "storm_" + name, "--prompt", prompt, "-o", work, "--json", "--yes"],
                   check=True, env={**os.environ, "TRIPO_CLIENT_APP": "claude"})
    shutil.move(glob.glob(os.path.join(work, "**", "generated_image.*"), recursive=True)[0], out)
    shutil.rmtree(work, ignore_errors=True)
    print("repainted", out)


if __name__ == "__main__":
    for wanted in sys.argv[1:] or ["center", "left", "right", "left_sea"]:
        repaint(wanted)
