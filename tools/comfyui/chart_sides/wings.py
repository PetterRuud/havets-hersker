"""The chart's wide-window sides for "Grafikk: ny" (the user's pick of the mock-ups, 2026-12-11: the
chart a scroll on the captain's table, its rolls right at the chart's edges, no far side): the left
and right of the rolls master (table.py mode=rolls, 3840 x 1080, the chart in the middle) cut at the
rolls' inner edges, so none of the render's own chart comes along, their outer ends darkened to the
table's floor, so a window wider than 32:9 fades out into dark. Chart.gd draws them against the
chart's edges at its height (TABLE_LEFT, TABLE_RIGHT).

    PYTHON -I tools/comfyui/chart_sides/wings.py MASTER.png assets/map/ny
"""
import os
import sys

import cv2
import numpy as np

# Where the rolls meet the chart in the master (measured on its middle row: the left roll ends at
# 1193, the right begins at 2646; the 4:3 middle is 1200 to 2640, the rolls' tops lean outward).
LEFT_END = 1193
RIGHT_START = 2646
FADE = 90
FLOOR = np.array([7, 11, 18], np.float32)  # BGR


def main():
    master = cv2.imread(sys.argv[1]).astype(np.float32)
    out = sys.argv[2]
    left = master[:, :LEFT_END].copy()
    right = master[:, RIGHT_START:].copy()
    ramp = np.linspace(0.0, 1.0, FADE, dtype=np.float32) ** 1.5
    left[:, :FADE] = left[:, :FADE] * ramp[None, :, None] + FLOOR * (1 - ramp[None, :, None])
    right[:, -FADE:] = right[:, -FADE:] * ramp[::-1][None, :, None] + FLOOR * (1 - ramp[::-1][None, :, None])
    os.makedirs(out, exist_ok=True)
    for name, part in (("table_left.jpg", left), ("table_right.jpg", right)):
        cv2.imwrite(os.path.join(out, name), np.clip(part, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("wings", left.shape[1], right.shape[1], "x", master.shape[0])


if __name__ == "__main__":
    main()
