#!/usr/bin/env python3
"""Write the GFONT.FNT faces the remake draws.

Glyph 0 is the space. A glyph index is the character code minus 32.
Each face keeps its own advance widths, the 135 u16s at the start of its
1280-byte block after the bitmaps. Palette index 0 is empty.
"""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "oldgame-no/MERGED/PICTURES/GFONT.FNT"
PALETTE = ROOT / "oldgame-no/MERGED/PICTURES/PALETTE.PAL"
OUT = ROOT / "assets/ui/font"

# Chunk 0 is the 16×18 office face. Chunk 1 is the same size in bright yellow.
# Chunk 2 is 20×23. Chunk 4 is the 28×32 title.
FACES = (
    ("body", 0),
    ("bright", 1),
    ("medium", 2),
    ("title", 4),
    # The rest by the number FUN_00128bc0 selects: 3 yellow, 5 white, 6 red, 7..9 small reds, 12 dark.
    ("f3", 3),
    ("f5", 5),
    ("f6", 6),
    ("f7", 7),
    ("f8", 8),
    ("f9", 9),
    ("f10", 10),
    ("f11", 11),
    ("f12", 12),
)


def read_palette(path: Path) -> list[tuple[int, int, int]]:
    data = path.read_bytes()
    colors = []
    for i in range(256):
        r, g, b = data[i * 3 : i * 3 + 3]
        colors.append((r * 255 // 63, g * 255 // 63, b * 255 // 63))
    return colors


def write_png(path: Path, width: int, height: int, rgba: bytes) -> None:
    def chunk(tag: bytes, body: bytes) -> bytes:
        return (
            struct.pack(">I", len(body))
            + tag
            + body
            + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
        )

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * stride : (y + 1) * stride])
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def load_font() -> tuple[list[dict], bytes]:
    data = FONT.read_bytes()
    count = struct.unpack_from("<H", data, 2)[0]
    pos = 0xFF
    chunks = []
    for index in range(count):
        frames, width, height, frame, total = struct.unpack_from("<HHHII", data, pos)
        chunks.append(
            {"index": index, "frames": frames, "width": width, "height": height, "total": total}
        )
        pos += 0x40
    payload = data[pos:]
    cursor = 0
    for chunk in chunks:
        chunk["pixels"] = payload[cursor : cursor + chunk["total"]]
        cursor += chunk["total"]
    return chunks, payload[cursor:]


def main() -> None:
    palette = read_palette(PALETTE)
    chunks, trailer = load_font()
    faces = []
    for name, index in FACES:
        chunk = chunks[index]
        width = chunk["width"]
        height = chunk["height"]
        frames = chunk["frames"]
        sheet_w = frames * width
        rgba = bytearray(sheet_w * height * 4)
        pixels: bytes = chunk["pixels"]
        for n in range(frames):
            src = pixels[n * width * height : (n + 1) * width * height]
            for y in range(height):
                for x in range(width):
                    color = src[y * width + x]
                    r, g, b = palette[color]
                    alpha = 0 if color == 0 else 255
                    dest = ((y * sheet_w) + n * width + x) * 4
                    rgba[dest : dest + 4] = bytes((r, g, b, alpha))
        file_name = f"{name}.png"
        write_png(OUT / file_name, sheet_w, height, bytes(rgba))
        block = trailer[index * 1280 : index * 1280 + 270]
        advances = list(struct.unpack("<" + "H" * frames, block))
        faces.append(
            {
                "id": name,
                "chunk": index,
                "file": file_name,
                "width": width,
                "height": height,
                "first": 32,
                "advances": advances,
            }
        )
    (OUT / "metrics.json").write_text(json.dumps({"faces": faces}, indent=2) + "\n")
    print(f"wrote {len(faces)} faces to {OUT}")


if __name__ == "__main__":
    main()
