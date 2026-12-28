#!/usr/bin/env python3
"""Decode Herrscher der Meere (1997) .PIC pictures.

Observed in HDM.EXE FUN_001376b0 / FUN_00137400 / FUN_0015cda0:
  128-byte header. Byte 0 is 0xFF, byte 1 is 1, byte 2 is 2 (LZW), byte 3 is 8.
  Word at 0x06 is the first row, word at 0x0A is the last row (inclusive).
  Word at 0x42 is the row stride (640).
  Pixels are LZW, starting at offset 128. Clear code is 0x100, codes are
  9 bits growing to 12, packed little-endian. The last 768 bytes are a
  VGA 6-bit palette and are not part of the pixel stream.
"""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path


def lzw_decode(src: bytes, out_len: int) -> bytes:
    width = 9
    mask = (1 << width) - 1
    next_code = 0x102
    prefix = [0x100] * 4096
    suffix = [0] * 4096
    acc = 0
    bits = 0
    pos = 0
    out = bytearray()
    previous = None
    prev_first = 0

    def read_code():
        nonlocal acc, bits, pos, width, mask
        while bits < width:
            if pos >= len(src):
                return None
            acc |= src[pos] << bits
            pos += 1
            bits += 8
        code = acc & mask
        acc >>= width
        bits -= width
        return code

    def expand(code: int) -> tuple[bytes, int]:
        chars = []
        while code > 0x100:
            chars.append(suffix[code] & 0xFF)
            code = prefix[code]
        chars.append(code & 0xFF)
        chars.reverse()
        return bytes(chars), chars[0]

    while len(out) < out_len:
        code = read_code()
        if code is None:
            break
        if code == 0x100:
            width = 9
            mask = (1 << width) - 1
            next_code = 0x102
            literal = read_code()
            if literal is None or len(out) >= out_len:
                break
            out.append(literal & 0xFF)
            previous = literal
            prev_first = literal & 0xFF
            continue
        if previous is not None and code >= next_code:
            seq, _first = expand(previous)
            seq = seq + bytes([prev_first])
        else:
            seq, _first = expand(code)
        room = out_len - len(out)
        out += seq[:room]
        if previous is not None:
            prefix[next_code] = previous
            suffix[next_code] = seq[0]
            next_code += 1
            if next_code >= mask:
                if width < 12:
                    width += 1
                    mask = (1 << width) - 1
                else:
                    width = 9
                    mask = (1 << width) - 1
                    next_code = 0x102
        previous = code
        prev_first = seq[0]
        if len(out) >= out_len:
            break
    return bytes(out)


def decode_pic(data: bytes) -> tuple[int, int, bytes, list[tuple[int, int, int]]]:
    if len(data) < 128 + 768 or data[0] != 0xFF or data[1] != 1 or data[3] != 8:
        raise ValueError("not an Evers picture")
    if data[2] != 2:
        raise ValueError(f"picture compression {data[2]} is not LZW")
    y0 = struct.unpack_from("<H", data, 0x06)[0]
    y1 = struct.unpack_from("<H", data, 0x0A)[0]
    stride = struct.unpack_from("<H", data, 0x42)[0]
    height = y1 - y0 + 1
    if stride == 0 or height <= 0 or height > 1024 or stride > 1024:
        raise ValueError(f"bad picture size {stride}x{height}")
    pixels = lzw_decode(data[128:-768], stride * height)
    if len(pixels) != stride * height:
        raise ValueError(f"decoded {len(pixels)} bytes, expected {stride * height}")
    palette = []
    raw = data[-768:]
    for i in range(256):
        r, g, b = raw[i * 3 : i * 3 + 3]
        palette.append((r * 255 // 63, g * 255 // 63, b * 255 // 63))
    return stride, height, pixels, palette


def write_png(path: Path, width: int, height: int, pixels: bytes, palette: list[tuple[int, int, int]]) -> None:
    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    raw = bytearray()
    for y in range(height):
        raw.append(0)
        row = pixels[y * width : (y + 1) * width]
        for index in row:
            raw.extend(palette[index])
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def main() -> None:
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    width, height, pixels, palette = decode_pic(src.read_bytes())
    write_png(dst, width, height, pixels, palette)
    print(f"{src.name} {width}x{height} -> {dst}")


if __name__ == "__main__":
    main()
