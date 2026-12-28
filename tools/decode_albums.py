#!/usr/bin/env python3
"""Decode Herrscher der Meere (1997) .ALB / .FNT albums into PNG files.

Album layout (Evers & Koranda, 1997):
  0x0000  u16 magic 0x0065
  0x0002  u16 chunk count
  0x00C5  copyright string
  0x00FF  chunk headers, 0x40 bytes each:
            u16 frame_count
            u16 width
            u16 height
            u32 frame_bytes   (width * height)
            u32 total_bytes   (frame_count * frame_bytes)
  then tightly packed 8-bit pixels, chunk after chunk.

Palettes are 256 RGB triples in VGA 6-bit (0..63).
"""

from __future__ import annotations

import argparse
import html
import os
import struct
import zlib
from pathlib import Path


MAGIC = b"e\x00"
HEADER_START = 0xFF
HEADER_SIZE = 0x40
COPYRIGHT_AT = 0xC5


def read_palette(path: Path) -> list[tuple[int, int, int]]:
    data = path.read_bytes()
    if len(data) != 768:
        raise ValueError(f"{path} is {len(data)} bytes, expected 768")
    colors = []
    for i in range(256):
        r, g, b = data[i * 3 : i * 3 + 3]
        colors.append((r * 255 // 63, g * 255 // 63, b * 255 // 63))
    return colors


def parse_album(path: Path) -> tuple[list[dict], bytes]:
    data = path.read_bytes()
    if data[:2] != MAGIC:
        raise ValueError(f"{path.name} does not start with album magic 0x0065")
    if data[COPYRIGHT_AT : COPYRIGHT_AT + 9] != b"Copyright":
        raise ValueError(f"{path.name} has no Evers & Koranda copyright header")
    kind = struct.unpack_from("<H", data, 2)[0]
    chunks = []
    pos = HEADER_START
    for index in range(kind):
        count, width, height, frame, total = struct.unpack_from("<HHHII", data, pos)
        if width == 0 or height == 0 or count == 0:
            raise ValueError(f"{path.name} chunk {index} has empty dimensions")
        if frame != width * height or total != count * frame:
            raise ValueError(
                f"{path.name} chunk {index} size fields do not match {width}x{height} x {count}"
            )
        chunks.append(
            {
                "index": index,
                "count": count,
                "width": width,
                "height": height,
                "frame": frame,
                "total": total,
            }
        )
        pos += HEADER_SIZE
    payload = data[pos:]
    need = sum(chunk["total"] for chunk in chunks)
    # GFONT.FNT keeps glyph metrics after the bitmaps.
    if len(payload) < need:
        raise ValueError(f"{path.name} is short: have {len(payload)} pixel bytes, need {need}")
    cursor = 0
    for chunk in chunks:
        chunk["pixels"] = payload[cursor : cursor + chunk["total"]]
        cursor += chunk["total"]
    return chunks, payload[cursor:]


def write_png(path: Path, width: int, height: int, rgba: bytes) -> None:
    if len(rgba) != width * height * 4:
        raise ValueError("rgba size does not match dimensions")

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


def colorize(indices: bytes, palette: list[tuple[int, int, int]], transparent_zero: bool) -> bytes:
    out = bytearray(len(indices) * 4)
    for i, index in enumerate(indices):
        r, g, b = palette[index]
        alpha = 0 if transparent_zero and index == 0 else 255
        out[i * 4 : i * 4 + 4] = bytes((r, g, b, alpha))
    return bytes(out)


def sheet_rgba(
    pixels: bytes,
    count: int,
    width: int,
    height: int,
    palettes: list[list[tuple[int, int, int]]],
    columns: int,
    transparent_zero: bool,
) -> tuple[int, int, bytes]:
    columns = max(1, min(columns, count))
    rows = (count + columns - 1) // columns
    sheet_w = columns * width
    sheet_h = rows * height
    rgba = bytearray(sheet_w * sheet_h * 4)
    frame = width * height
    for n in range(count):
        palette = palettes[min(n, len(palettes) - 1)]
        src = pixels[n * frame : (n + 1) * frame]
        col = n % columns
        row = n // columns
        ox = col * width
        oy = row * height
        for y in range(height):
            for x in range(width):
                index = src[y * width + x]
                r, g, b = palette[index]
                alpha = 0 if transparent_zero and index == 0 else 255
                dest = ((oy + y) * sheet_w + (ox + x)) * 4
                rgba[dest : dest + 4] = bytes((r, g, b, alpha))
    return sheet_w, sheet_h, bytes(rgba)


def frame_palettes(album: Path, pictures: Path, chunk_index: int, frame_count: int) -> list[Path]:
    """Some albums store one palette per frame instead of one per file."""
    stem = album.stem.upper()
    if stem == "GMPICS":
        paths = [pictures / f"GMPIC{i}.PAL" for i in range(frame_count)]
        if all(path.exists() for path in paths):
            return paths
    return [palette_for(album, pictures, chunk_index)] * frame_count


def palette_for(album: Path, pictures: Path, chunk_index: int) -> Path:
    stem = album.stem.upper()
    named = {
        "BBACK": "BPAL",
        "GMPICS": "GMPIC",
        "PSIGHT": "PSIGHT",
    }
    for prefix, pal_prefix in named.items():
        if stem.startswith(prefix):
            suffix = stem[len(prefix) :]
            if prefix == "GMPICS":
                candidate = pictures / f"{pal_prefix}{chunk_index}.PAL"
            elif prefix == "PSIGHT":
                candidate = pictures / f"{pal_prefix}{chunk_index + 1}.PAL"
            else:
                candidate = pictures / f"{pal_prefix}{suffix}.PAL"
            if candidate.exists():
                return candidate
    if stem == "PPANS":
        letter = "ABC"[chunk_index] if chunk_index < 3 else "A"
        candidate = pictures / f"PPANS{letter}.PAL"
        if candidate.exists():
            return candidate
    if stem.startswith("BSHIP") or stem in {"BFORTX", "BBIBX", "BMENUX", "BPANELX", "BEREIGX"}:
        battle = pictures / "BPAL.PAL"
        if battle.exists():
            return battle
    return pictures / "PALETTE.PAL"


def zero_ratio(pixels: bytes) -> float:
    if not pixels:
        return 0.0
    return pixels.count(0) / len(pixels)


def decode_file(album: Path, pictures: Path, out_dir: Path, columns: int) -> list[dict]:
    chunks, _trailer = parse_album(album)
    written = []
    album_dir = out_dir / album.stem.lower()
    for chunk in chunks:
        palette_paths = frame_palettes(album, pictures, chunk["index"], chunk["count"])
        palettes = [read_palette(path) for path in palette_paths]
        # Full-screen pictures use color 0 as a real color. Sprites use it as the matte.
        transparent = zero_ratio(chunk["pixels"]) >= 0.04 and chunk["width"] * chunk["height"] < 400 * 300
        width, height, rgba = sheet_rgba(
            chunk["pixels"],
            chunk["count"],
            chunk["width"],
            chunk["height"],
            palettes,
            columns,
            transparent,
        )
        name = f"{chunk['index']:02d}_{chunk['count']}x_{chunk['width']}x{chunk['height']}.png"
        path = album_dir / name
        write_png(path, width, height, rgba)
        written.append(
            {
                "album": album.stem,
                "chunk": chunk["index"],
                "count": chunk["count"],
                "width": chunk["width"],
                "height": chunk["height"],
                "sheet_width": width,
                "sheet_height": height,
                "palette": palette_paths[0].name if len(palette_paths) == 1 else f"{len(palette_paths)} palettes",
                "transparent": transparent,
                "path": path,
            }
        )
    return written


def write_index(out_dir: Path, entries: list[dict]) -> None:
    sections: dict[str, list[dict]] = {}
    for entry in entries:
        sections.setdefault(entry["album"], []).append(entry)
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Herrscher der Meere pictures</title>",
        "<style>",
        "body{margin:0;background:#1c140c;color:#f3e6c4;font:16px/1.4 Palatino,serif}",
        "h1,h2{font-weight:normal;padding:0 24px}",
        "figure{display:inline-block;margin:12px;vertical-align:top;background:#2a1d12}",
        "img{max-width:640px;height:auto;background:repeating-conic-gradient(#3a2a1c 0% 25%,#24180f 0% 50%) 50%/16px 16px}",
        "figcaption{padding:6px 8px;font-size:13px}",
        "</style></head><body>",
        "<h1>Herrscher der Meere, 1997</h1>",
    ]
    for album, items in sections.items():
        parts.append(f"<h2>{html.escape(album)}</h2>")
        for item in items:
            rel = item["path"].relative_to(out_dir).as_posix()
            caption = (
                f"chunk {item['chunk']}: {item['count']} × {item['width']}×{item['height']}"
                f" · {html.escape(item['palette'])}"
            )
            parts.append(
                f"<figure><a href='{html.escape(rel)}'><img src='{html.escape(rel)}' alt=''></a>"
                f"<figcaption>{caption}</figcaption></figure>"
            )
    parts.append("</body></html>")
    (out_dir / "index.html").write_text("".join(parts), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("albums", nargs="*", type=Path, help="Album files. Defaults to every .ALB and .FNT in --pictures.")
    parser.add_argument(
        "--pictures",
        type=Path,
        default=Path("oldgame-no/MERGED/PICTURES"),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("original-preview"),
    )
    parser.add_argument("--columns", type=int, default=12)
    args = parser.parse_args()
    albums = args.albums
    if not albums:
        albums = sorted(
            path
            for path in args.pictures.iterdir()
            if path.suffix.upper() in {".ALB", ".FNT"}
        )
    entries = []
    for album in albums:
        try:
            entries.extend(decode_file(album, args.pictures, args.out, args.columns))
            print(f"ok  {album.name}")
        except Exception as exc:
            print(f"FAIL {album.name}: {exc}")
    write_index(args.out, entries)
    print(f"{len(entries)} pictures in {args.out}")


if __name__ == "__main__":
    main()
