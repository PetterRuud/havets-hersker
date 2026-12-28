"""Decode the battle levels: DATA/BLEVELS.DAT and the DATA/BBACKnn.HEX grids.

Writes assets/battle/levels.json. Each level has its number, the land code (8 bits, the
handbook's sketch abc / h d / gfe, a the high bit), the background album, the 23 x 17
cells (0 sea, 1 land, 4 edge), 10 attacker and 10 defender start cells, and the fort's.
"""

import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "oldgame-no" / "MERGED" / "DATA"


def read_hex(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    magic, width, height = struct.unpack_from("<HHH", raw, 0)
    if magic != 0xABAD:
        sys.exit(f"{path.name}: bad magic {magic:#x}")
    cells = list(raw[6 : 6 + width * height])
    starts = list(struct.unpack_from("<21h", raw, 6 + width * height))
    return {
        "width": width,
        "height": height,
        "cells": cells,
        "attackers": starts[0:10],
        "defenders": starts[10:20],
        "fort": starts[20],
    }


def main() -> None:
    lines = [line.rstrip("\r\n") for line in (DATA / "BLEVELS.DAT").read_bytes().decode("latin-1").split("\n")]
    levels = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if line.startswith("[") and line.endswith("]") and line[1:-1].isdigit():
            number = int(line[1:-1])
            code = int(lines[index + 1].strip())
            album = lines[index + 2].strip().replace("\\", "/")
            grid = lines[index + 3].strip().replace("\\", "/")
            level = {"level": number, "code": code, "album": album}
            level.update(read_hex(DATA / pathlib.Path(grid).name.upper()))
            levels.append(level)
            index += 4
            continue
        index += 1
    out = ROOT / "assets" / "battle" / "levels.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(levels, separators=(",", ":")) + "\n")
    print(f"{len(levels)} levels -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
