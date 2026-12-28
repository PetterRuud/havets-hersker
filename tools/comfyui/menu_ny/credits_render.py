"""The credits' picture (CR_BACK, assets/menu/credits.png) for Grafikk: ny, rendered in Blender: after
the original's composition, a pirate captain filling the middle under the title, one hand on the hilt of
his cutlass (a Tripo model, models/captain.glb), a cannon in front of him at the lower left with its
muzzle towards us (things/cannon.glb) and a rolled chart in the fist he rests on it (things/scroll.glb);
lit from the upper left with a warm rim from the right, on a transparent ground. It is what the painter of the
pirate was shown (tools/comfyui/papers_ny, issue #93); menu_sheets.py lays the painting on the red ground.

    Blender -b -P tools/comfyui/menu_ny/credits_render.py -- OUT.png

MENU_SAMPLES overrides the samples for a quick look.
"""
import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/book_ny"))
import book_render as K  # noqa: E402

WIDTH, HEIGHT = 1280, 960  # the 640 x 480 screen at twice its pixels (a photo board's JPEG)
PIRATE_SIZE, PIRATE_AT, PIRATE_TURN = 3.05, (0.02, 0.0, -1.18), 0
CANNON_SIZE, CANNON_AT, CANNON_YAW, CANNON_TILT = 3.1, (-0.1, -1.1, -0.9), 70, 9
CHART_SIZE, CHART_AT, CHART_YAW = 1.05, (0.52, -0.95, -0.02), 0


def scene(out):
    K.reset()
    pirate = K.import_glb("tools/comfyui/menu_ny/models/captain.glb")
    # The pirate faces the camera at -90; the chart lies across at -10 (things.json).
    K.fit(pirate, PIRATE_SIZE, at=PIRATE_AT, yaw=-90 + PIRATE_TURN)
    cannon = K.import_glb("tools/comfyui/icons/things/cannon.glb")
    K.fit(cannon, CANNON_SIZE, at=CANNON_AT, yaw=CANNON_YAW)
    # Its muzzle (at 175 degrees before the turn) lifted a little, about its foot.
    ahead = math.radians(175 + CANNON_YAW)
    foot = Matrix.Translation(Vector(CANNON_AT))
    K.transform(cannon, foot @ Matrix.Rotation(math.radians(CANNON_TILT), 4, Vector((math.sin(ahead), -math.cos(ahead), 0))) @ foot.inverted())
    chart = K.import_glb("tools/comfyui/icons/things/scroll.glb")
    K.fit(chart, CHART_SIZE, at=CHART_AT, yaw=-10 + CHART_YAW)
    K.world("302020", 0.35)
    K.sun(-60, 42, 4.5, "ffe6c8")
    K.E.point_light((2.2, -0.6, 2.2), 260, "ff9a60", 1.2)
    K.E.point_light((-1.5, -3.0, 0.9), 150, "ffd0a0", 0.8)
    K.page_camera((0.0, -5.0, 1.15), (0.0, 0.0, 0.95), 40)
    K.render(out, int(os.environ.get("MENU_SAMPLES", 96)), True, WIDTH, HEIGHT)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(os.path.dirname(os.path.abspath(argv[0])), exist_ok=True)
    scene(argv[0])
