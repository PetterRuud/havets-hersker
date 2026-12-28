"""The mock-ups side by side, small, labelled: the four at 21:9, then the pick at 16:9 and 32:9.

    python -I sheet.py     (writes .shots/chart_sides/sheet.png)
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screen import ROOT  # noqa: E402

D = os.path.join(ROOT, ".shots/chart_sides")
FONT = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/EBGaramond.ttf"), 30)
BG = (24, 20, 18)
TILE = 1200
GAP = 24


def tile(name, label, width=TILE):
    im = cv2.imread(os.path.join(D, name))
    h = int(im.shape[0] * width / im.shape[1])
    im = cv2.resize(im, (width, h), interpolation=cv2.INTER_AREA)
    pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    out = Image.new("RGB", (width, h + 48), BG)
    out.paste(pil, (0, 48))
    ImageDraw.Draw(out).text((4, 6), label, font=FONT, fill=(232, 214, 170))
    return out


def row(tiles):
    w = sum(t.width for t in tiles) + GAP * (len(tiles) - 1)
    h = max(t.height for t in tiles)
    out = Image.new("RGB", (w, h), BG)
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width + GAP
    return out


rows = [
    row([tile("1_table.png", "1  The chart on a captain's table (21:9)"),
         tile("2_period_chart.png", "2  A 16th-century chart's border (21:9)")]),
    row([tile("3_wrapped.png", "3  The world wrapped, low-poly (21:9)"),
         tile("4_scroll_table.png", "4  The world scroll on the table (21:9), the pick")]),
    row([tile("4_scroll_table_1920.png", "4 at 16:9", width=int(TILE * 1920 / 2520 * 1.0)),
         tile("4_scroll_table_3840.png", "4 at 32:9", width=2 * TILE + GAP - int(TILE * 1920 / 2520) - GAP)]),
]
W = max(r.width for r in rows)
H = sum(r.height for r in rows) + GAP * (len(rows) + 1)
sheet = Image.new("RGB", (W + 2 * GAP, H), BG)
y = GAP
for r in rows:
    sheet.paste(r, (GAP, y))
    y += r.height + GAP
sheet.save(os.path.join(D, "sheet.png"))
print(os.path.join(D, "sheet.png"), sheet.size)
