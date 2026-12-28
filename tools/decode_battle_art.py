#!/usr/bin/env python3
r"""Decode the visible battle's pictures (FUN_00032510) into assets/battle/.

- back/bbackNN.png: the 41 field backgrounds, 1024 x 768, each with its BPALnn palette.
- ships_N.png: BSHIPSA0..4 and BSHIPSB0..4 (album N = the nation number +0x50), 24
  headings across and the five hulls (byte +0x1f) down, 79 x 79 a frame.
- fort.png: BFORTX, the seven fort sizes down and six damage frames across, then the ruin.
- puff.png, splash.png, blast.png, white_flag.png, sink_K.png: BANIMX chunks 0, 1, 2, 3
  and the sinking chunks 8, 9, 11, 12. Chunk 0 is the gun's puff of smoke.
- ball.png: BBIBX chunk 7, the flying ball (FUN_00044cc0).
- swords.png and ram.png: BANIM2X chunks 3 and 1, boarding and the ram's wreckage.
- fun_N.png: BFUN chunks, the sea creatures of FUN_00028df0. Chunk 4 is the kraken pulling a
  ship down (FUN_00040cb0, `0x309a0`).
- src/data/battle_places.json: DATA\BANIM2L, BANIM2R and BANIM3X, the guns' and the smoke's places
  on a ship's 79 x 79 frame as [row][heading] of [x, y, delay, layer].
- wreck_N.png: BWRACK's three chunks of 73 x 38, five frames each. smoke_N.png: BSMOKE's six.
- menu.png: BMENUX chunks 0 and 1, the 17 command symbols plain and lit.
- rose.png, truce.png, speed.png, cpu.png, frame.png: BBIBX chunks 2, 3, 13, 15, 16.
- event_board.png and events.png: BPANELX chunk 2 and the 11 BEREIGX pictures of the
  end-of-battle box (FUN_00038a40), with BPAL.PAL; BEREIGX uses entries 0..175 and its 0 is
  black, not clear.
- assets/ui/objects.png: GSGOODS chunks 0 and 1, the mission objects by code, plain and lit.
- assets/ui/wheel_ring.png: GANIM chunks 4 and 5, the ring on the wheel (FUN_000836a0), 71 frames plain and lit.
- results_fort_left.png and results_fort_right.png: BAUSW.ALB's two 280 x 180 patches of the page under a fort.
- results.png and result_ships.png: BAUSW.PIC, the results screen (FUN_00024230), and GSHIPS
  chunks 0 and 1 (plain and lit, 23 frames of 70 x 48) in its palette.

Sprites use BPAL08; the level palettes share entries 0..176 and 255.
Needs Pillow.
"""

import json
import pathlib
import re
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from decode_albums import parse_album, read_palette  # noqa: E402
from decode_pic import decode_pic  # noqa: E402

PICTURES = ROOT / "oldgame-no" / "MERGED" / "PICTURES"
ANIM = ROOT / "oldgame-no" / "MERGED" / "ANIM"
OUT = ROOT / "assets" / "battle"


def frames(chunk: dict) -> list[bytes]:
    size = chunk["width"] * chunk["height"]
    return [chunk["pixels"][i * size:(i + 1) * size] for i in range(chunk["count"])]


def rgba(pixels: bytes, palette: list) -> list:
    return [(0, 0, 0, 0) if b == 0 else palette[b] + (255,) for b in pixels]


def opaque(chunk: dict, palette: list) -> Image.Image:
    """Every frame of a chunk side by side, index 0 drawn as its color."""
    size = chunk["width"] * chunk["height"]
    sheet = Image.new("RGB", (chunk["count"] * chunk["width"], chunk["height"]))
    for index in range(chunk["count"]):
        frame = Image.new("RGB", (chunk["width"], chunk["height"]))
        frame.putdata([palette[b] for b in chunk["pixels"][index * size:(index + 1) * size]])
        sheet.paste(frame, (index * chunk["width"], 0))
    return sheet


def strip(chunks: list[dict], palette: list, columns: int | None = None) -> Image.Image:
    """Frames left to right, one chunk a row (or wrapped at columns)."""
    width = chunks[0]["width"]
    height = chunks[0]["height"]
    rows = []
    for chunk in chunks:
        items = frames(chunk)
        across = columns or len(items)
        for start in range(0, len(items), across):
            rows.append(items[start:start + across])
    across = max(len(row) for row in rows)
    sheet = Image.new("RGBA", (across * width, len(rows) * height), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, item in enumerate(row):
            frame = Image.new("RGBA", (width, height))
            frame.putdata(rgba(item, palette))
            sheet.paste(frame, (x * width, y * height))
    return sheet


def read_places(path: pathlib.Path) -> list:
    """A place file: [size] rows,headings, then [row,heading], a count and delay,x,y,layer lines."""
    text = path.read_bytes().decode("latin-1").replace("\r", "")
    rows, headings = (int(v) for v in re.search(r"\[size\]\n(\d+),(\d+)", text).groups())
    table = [[[] for _ in range(headings)] for _ in range(rows)]
    # A place left of or above the picture is negative, as many of a fort's guns' are.
    for row, heading, lines in re.findall(r"\[(\d+),(\d+)\]\n\d+\n((?:\d+,-?\d+,-?\d+,\d+\n)*)", text + "\n"):
        for line in lines.split():
            delay, x, y, layer = (int(v) for v in line.split(","))
            table[int(row)][int(heading)].append([x, y, delay, layer])
    return table


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "back").mkdir(exist_ok=True)
    sprites = read_palette(PICTURES / "BPAL08.PAL")
    for number in range(1, 42):
        chunk = parse_album(PICTURES / f"BBACK{number:02d}.ALB")[0][0]
        palette = read_palette(PICTURES / f"BPAL{number:02d}.PAL")
        image = Image.frombytes("P", (chunk["width"], chunk["height"]), chunk["pixels"][:chunk["frame"]])
        image.putpalette([value for color in palette for value in color])
        image.save(OUT / "back" / f"bback{number:02d}.png", optimize=True)
    for index, name in enumerate(["A0", "A1", "A2", "A3", "A4", "B0", "B1", "B2", "B3", "B4"]):
        chunk = parse_album(PICTURES / f"BSHIPS{name}.ALB")[0][0]
        strip([chunk], sprites, 24).save(OUT / f"ships_{index}.png", optimize=True)
    fort = parse_album(PICTURES / "BFORTX.ALB")[0]
    strip(fort, sprites).save(OUT / "fort.png", optimize=True)
    anim = parse_album(ANIM / "BANIMX.ALB")[0]
    for name, index in [("puff", 0), ("splash", 1), ("blast", 2), ("white_flag", 3)]:
        strip([anim[index]], sprites).save(OUT / f"{name}.png", optimize=True)
    for number, index in enumerate([8, 9, 11, 12]):
        strip([anim[index]], sprites).save(OUT / f"sink_{number}.png", optimize=True)
    for number, chunk in enumerate(parse_album(PICTURES / "BWRACK.ALB")[0]):
        strip([chunk], sprites).save(OUT / f"wreck_{number}.png", optimize=True)
    for number, chunk in enumerate(parse_album(ANIM / "BSMOKE.ALB")[0]):
        strip([chunk], sprites).save(OUT / f"smoke_{number}.png", optimize=True)
    menu = parse_album(PICTURES / "BMENUX.ALB")[0]
    strip(menu[0:2], sprites).save(OUT / "menu.png", optimize=True)
    anim2 = parse_album(ANIM / "BANIM2X.ALB")[0]
    strip([anim2[3]], sprites).save(OUT / "swords.png", optimize=True)
    strip([anim2[1]], sprites).save(OUT / "ram.png", optimize=True)
    fun = parse_album(ANIM / "BFUN.ALB")[0]
    for number in range(11):
        strip([fun[number]], sprites).save(OUT / f"fun_{number}.png", optimize=True)
    places = {name: read_places(ROOT / "oldgame-no" / "MERGED" / "DATA" / f"{source}.DAT")
              for name, source in [("left", "BANIM2L"), ("right", "BANIM2R"), ("smoke", "BANIM3X")]}
    (ROOT / "src" / "data" / "battle_places.json").write_text(json.dumps(places, separators=(",", ":")))
    bib = parse_album(PICTURES / "BBIBX.ALB")[0]
    for name, index in [("ball", 7), ("rose", 2), ("truce", 3), ("speed", 13), ("cpu", 15), ("frame", 16), ("route_dot", 10)]:
        strip([bib[index]], sprites).save(OUT / f"{name}.png", optimize=True)
    battle = read_palette(PICTURES / "BPAL.PAL")
    panel = parse_album(PICTURES / "BPANELX.ALB")[0]
    strip([panel[2]], battle).save(OUT / "event_board.png", optimize=True)
    strip([panel[3]], battle).save(OUT / "defend_board.png", optimize=True)
    opaque(parse_album(PICTURES / "BEREIGX.ALB")[0][0], battle).save(OUT / "events.png", optimize=True)
    width, height, pixels, palette = decode_pic((PICTURES / "BAUSW.PIC").read_bytes())
    picture = Image.frombytes("P", (width, height), pixels)
    picture.putpalette([value for color in palette for value in color])
    picture.save(OUT / "results.png", optimize=True)
    for name, chunk in zip(["left", "right"], parse_album(PICTURES / "BAUSW.ALB")[0]):
        opaque(chunk, palette).save(OUT / f"results_fort_{name}.png", optimize=True)
    ships = parse_album(PICTURES / "GSHIPS.ALB")[0]
    strip(ships[0:2], palette).save(OUT / "result_ships.png", optimize=True)
    strip(parse_album(PICTURES / "GSGOODS.ALB")[0][0:2], battle).save(ROOT / "assets" / "ui" / "objects.png", optimize=True)
    ganim = parse_album(ANIM / "GANIM.ALB")[0]
    strip(ganim[4:6], battle).save(ROOT / "assets" / "ui" / "wheel_ring.png", optimize=True)
    print(f"battle art -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
