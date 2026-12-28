"""Traces the water of the town screen's ten ground layouts from the original's pictures.

The 70 town pictures (assets/town/mbackNN.png, MBACK) are seven sets of the same ten layouts:
town n has layout n % 10 (a diagonal river with two bridges, a pond with a river, two kinds of
fields, two meanders, four of open ground) and set n // 10 (the look: set 2 has the sea along the
horizon). The water shows plainest in set 2, so each layout's water is read there, cell by cell
on a 160 x 120 grid of 4 x 4 pixels, below the sea band; the sea band itself is read from the same
pictures for the coastal set. The houses are read the same way from set 0's red roofs. Writes tools/comfyui/town/ground.json for TownScene.

    python3 tools/trace_town_ground.py
"""
import json
from PIL import Image

CELL = 4
SEA_BELOW = 160  # the horizon's sea in set 2 lies above this line


def water(rgb):
    r, g, b = rgb
    return b > r + 25 and b >= g - 5


def roof(rgb):
    r, g, b = rgb
    return r > g + 28 and r > b + 22 and r > 60


def grid(path, lo, hi, test=None):
    test = test or water
    im = Image.open(path).convert("RGB")
    px = im.load()
    rows = []
    for gy in range(480 // CELL):
        row = ""
        for gx in range(640 // CELL):
            hits = 0
            for dy in range(CELL):
                for dx in range(CELL):
                    y = gy * CELL + dy
                    if lo <= y < hi and test(px[gx * CELL + dx, y]):
                        hits += 1
            row += "1" if hits * 2 >= CELL * CELL else "0"
        rows.append(row)
    return rows


# Bridges over the water, read by eye from the pictures (the bridge's middle on the 640 x 480
# picture): layout 0's two (town 10, as the prototype had them) and layout 1's one.
BRIDGES = {0: [[180, 318], [262, 264]], 1: [[370, 290]]}

def despeckle(rows, least=6):
    """Drops water specks of fewer than `least` cells: the pictures' blue glints, not water."""
    h, w = len(rows), len(rows[0])
    cells = [list(r) for r in rows]
    seen = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if cells[y][x] != "1" or seen[y][x]:
                continue
            stack, part = [(y, x)], []
            seen[y][x] = True
            while stack:
                cy, cx = stack.pop()
                part.append((cy, cx))
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < h and 0 <= nx < w and not seen[ny][nx] and cells[ny][nx] == "1":
                        seen[ny][nx] = True
                        stack.append((ny, nx))
            if len(part) < least:
                for cy, cx in part:
                    cells[cy][cx] = "0"
    return ["".join(r) for r in cells]


layouts = []
for layout in range(10):
    layouts.append({
        "water": despeckle(grid("assets/town/mback%02d.png" % (20 + layout), SEA_BELOW, 480)),
        "bridges": BRIDGES.get(layout, []),
    })
sea = grid("assets/town/mback20.png", 0, SEA_BELOW)
# Each town's houses, its own picture's red roofs, on a coarser grid of 8 x 8 pixels: the sets
# place their houses differently (set 1's town fills the horizon, set 0's is a village at the back).
CELL = 8
roofs = [grid("assets/town/mback%02d.png" % town, 100, 480, roof) for town in range(70)]
CELL = 4
json.dump({"cell": CELL, "layouts": layouts, "sea": sea, "coastal_sets": [2], "roof_cell": 8, "roofs": roofs},
          open("tools/comfyui/town/ground.json", "w"), separators=(",", ":"))
for layout in range(10):
    print(layout, sum(r.count("1") for r in layouts[layout]["water"]))
print("sea", sum(r.count("1") for r in sea))
