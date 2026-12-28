#!/usr/bin/env python3
"""Bake the town factory strips in assets/town/lots/.

HDM.EXE FUN_0007f510 picks the factory album by port byte +0x15d, which is
WORLD??.MAP harbor byte 298, the tens digit of the town picture. So town t
draws MPRODS(t // 10). Chunk 0 is the 61-frame strip; the colors come from
MBACK t's palette. FUN_00081560 draws chunk 1 instead while the mouse is over
the lot; its 30 frames are the highlighted copies of chunk 0 frames 0-29, baked
as m<town>h.png.
"""

from __future__ import annotations

from pathlib import Path

from decode_albums import parse_album, sheet_rgba, write_png


ROOT = Path(__file__).resolve().parent.parent
PICTURES = ROOT / "oldgame-no" / "MERGED" / "PICTURES"
OUT = ROOT / "assets" / "town" / "lots"
TOWNS = 70


def town_palette(town: int) -> list[tuple[int, int, int]]:
    raw = (PICTURES / f"MBACK{town:02d}.PIC").read_bytes()[-768:]
    return [tuple(v * 255 // 63 for v in raw[i * 3 : i * 3 + 3]) for i in range(256)]


def main() -> None:
    albums = [parse_album(PICTURES / f"MPRODS{kind}.ALB")[0] for kind in range(7)]
    for town in range(TOWNS):
        palette = [town_palette(town)]
        for chunk, suffix in ((0, ""), (1, "h")):
            strip = albums[town // 10][chunk]
            width, height, rgba = sheet_rgba(
                strip["pixels"],
                strip["count"],
                strip["width"],
                strip["height"],
                palette,
                strip["count"],
                True,
            )
            write_png(OUT / f"m{town:02d}{suffix}.png", width, height, rgba)


if __name__ == "__main__":
    main()
