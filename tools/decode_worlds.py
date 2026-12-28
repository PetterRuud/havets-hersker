#!/usr/bin/env python3
"""Decode Herrscher der Meere world charts into PNGs and a port list.

WORLD??.MAP:
  640 x 480 indexed pixels
  768-byte VGA palette (6-bit RGB)
  one byte count, then 317-byte harbor records (40 slots)
    name at byte 8 (cp850, 12 bytes)
    grid cell at bytes 299 and 300, each cell 8 pixels
    population, a dword at byte 303 (port +0x162 in HDM.EXE, clamped 100..50000)
  a 4800-byte grid, column by column (x * 60 + y): bit 0 set is land (FUN_000d2b10)
  the 80 x 60 current grid, column by column (x * 60 + y): direction 0..7, 8 for none.
    HDM.EXE FUN_000d7540 reads it at 0x1e54e5.
"""

from __future__ import annotations

import json
import re
import struct
import zlib
from pathlib import Path


WIDTH = 640
HEIGHT = 480
RECORD = 317
HARBOR_SLOTS = 40
COLS = 80
ROWS = 60
CELL = 8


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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def nation_names(stem: str) -> list[str]:
    text = Path(f"oldgame-no/MERGED/TEXT/{stem}.TXT").read_bytes().decode("cp850").replace("\r", "")
    # The sections aren't always in order: XFLAGS1 opens with [02.Land].
    return [name.strip() for _, name in sorted(re.findall(r"\[(\d\d)\.Land\]\n(.*)\n", text))]


def own_goods(game: Path) -> list[dict]:
    """XGOODS1.INI and .TXT, the northern map's goods in the frames of the usual ones."""
    names = dict(re.findall(r"\[(\d\d)\.Ware\]\s*\n(.+?)\s*\n", (game / "TEXT" / "XGOODS1.TXT").read_bytes().decode("cp850").replace("\r", "")))
    text = (game / "DATA" / "XGOODS1.INI").read_text("latin-1").replace("\r", "")
    goods = []
    # Food = 1 marks what a starving crew breaks open (1.3 0x128b0, table 0x152670).
    for number, price, factory, output, food in re.findall(r"\[(\d\d)\.Ware\]\nPrice = (\d+)\nFactory = (\d+)\nProduction = (\d+)\nFood = (\d+)", text):
        name = names[number]
        goods.append({"frame": int(number), "name": name, "price": int(price), "factory": int(factory), "output": int(output), "food": food == "1"})
    return goods


def read_ini_maps(path: Path) -> list[dict]:
    maps = []
    current = None
    for line in path.read_bytes().decode("cp850").splitlines():
        line = line.strip()
        if line.startswith("[MAP"):
            current = {}
            maps.append(current)
        elif line.startswith("["):
            current = None
        elif current is not None and "=" in line:
            key, value = line.split("=", 1)
            current[key.strip()] = value.strip()
    return maps


def slug(name: str) -> str:
    chars = []
    for char in name.lower():
        if char.isalnum():
            chars.append(char)
        elif char in " .'’-":
            chars.append("-")
    text = "".join(chars)
    while "--" in text:
        text = text.replace("--", "-")
    return text.strip("-")


def is_water(palette: bytes, index: int) -> bool:
    red, green, blue = palette[index * 3 : index * 3 + 3]
    return blue > red + 8 and blue > green


def nearest_water(pixels: bytes, palette: bytes, x: int, y: int) -> tuple[int, int]:
    if is_water(palette, pixels[y * WIDTH + x]):
        return x, y
    for radius in range(1, 48):
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if max(abs(dx), abs(dy)) != radius:
                    continue
                xx = x + dx
                yy = y + dy
                if 0 <= xx < WIDTH and 0 <= yy < HEIGHT and is_water(palette, pixels[yy * WIDTH + xx]):
                    return xx, yy
    return x, min(HEIGHT - 1, y + CELL)


def sea_mask(pixels: bytes, palette: bytes, ports: list[dict]) -> str:
    """80 by 60 cells. A cell is sea when at least eight of its pixels are water.

    Eight pixels keeps a narrow strait open without turning a speck of blue into a canal.
    """
    cols = WIDTH // CELL
    rows = HEIGHT // CELL
    mask = bytearray(cols * rows)
    for y in range(rows):
        for x in range(cols):
            water = 0
            for dy in range(CELL):
                for dx in range(CELL):
                    if is_water(palette, pixels[(y * CELL + dy) * WIDTH + x * CELL + dx]):
                        water += 1
            if water >= 8:
                mask[y * cols + x] = 1
    for port in ports:
        wx, wy = port["water"]
        cx = min(cols - 1, max(0, wx // CELL))
        cy = min(rows - 1, max(0, wy // CELL))
        mask[cy * cols + cx] = 1
    return "".join("1" if cell else "0" for cell in mask)


def grid_mask(grid: bytes) -> str:
    """The map's own 80 x 60 grid, column by column (x * 60 + y). HDM.EXE loads it at
    0x1e0804 + 0x3a21, and FUN_000d2b10 counts a cell as water when bit 0 is clear.
    Returned row by row, 1 for water."""
    return "".join(
        "1" if (grid[x * ROWS + y] & 1) == 0 else "0" for y in range(ROWS) for x in range(COLS)
    )


def decode_world(path: Path) -> tuple[bytes, list[dict], str]:
    data = path.read_bytes()
    pixels = data[: WIDTH * HEIGHT]
    palette = data[WIDTH * HEIGHT : WIDTH * HEIGHT + 768]
    rest = data[WIDTH * HEIGHT + 768 :]
    count = rest[0]
    ports = []
    used = set()
    for index in range(count):
        record = rest[1 + index * RECORD : 1 + (index + 1) * RECORD]
        name = record[8:20].split(b"\x00", 1)[0].decode("cp850").strip()
        if not name:
            continue
        port_id = slug(name)
        if port_id in used:
            port_id = f"{port_id}-{index}"
        used.add(port_id)
        x = int(record[299]) * CELL + CELL // 2
        y = int(record[300]) * CELL + CELL // 2
        water_x, water_y = nearest_water(pixels, palette, x, y)
        # Four production slots. Each is a 1-based index into the 15 trade goods.
        goods = []
        for slot in (23, 25, 27, 29):
            good = int(record[slot])
            if 1 <= good <= 15 and good not in goods:
                goods.append(good)
        ports.append(
            {
                "id": port_id,
                "name": name,
                "x": x,
                "y": y,
                "water": [water_x, water_y],
                # The fort as the port record's first bytes: gun type +0, cannons +1, shot +2,
                # garrison +4, and the built places +0x136. A port may have no fort at all.
                # Port +0x3a: 50 plot bytes in a ten by five grid. MBUIL.DAT lists a town's
                # lots with row + column * 10, so they run here in that order. 3 is no lot,
                # 0 a free one (low five bits), 1 and 2 a town's site of the first or second good.
                "lots": [record[0x3A + row * 5 + column] & 0x1F for column in range(5) for row in range(10)],
                # Port +0x15d and +0x166, the town's MBUIL.DAT scene, and +0x150, a yard.
                "town": int(record[298]) * 10 + int(record[307]),
                "yard": int(record[285]) != 0,
                "fort": int(record[0x136 - 0x33]),
                "fort_gun_type": int(record[0]),
                "fort_cannons": int(record[1]),
                "fort_shot": struct.unpack_from("<H", record, 2)[0],
                "fort_garrison": struct.unpack_from("<H", record, 4)[0],
                "population": struct.unpack_from("<I", record, 303)[0],
                # Port +0x13a, the owner at the start: 0 England, 1 France, 2 Spain,
                # 3 Portugal, 4 the pirates, 5 the town's own people.
                "nation": int(record[0x13A - 0x33]),
                # Port +0x139, the town level 0..15 (FUN_000d1330). It follows the
                # population in FUN_0012c5d0 and sets the yard price (FUN_00126ae0).
                "town_level": int(record[0x139 - 0x33]),
                # Port +0x1e..+0x21 as the editor saved them (FUN_00149e00 recomputes
                # them at a new game), and +0x22, the stock of each product by nation
                # (six nations x two products, words, FUN_000d14e0).
                "gaps": list(record[0x1E:0x22]),
                "stocks": list(struct.unpack_from("<12h", record, 0x22)),
                "goods": goods,
            }
        )
    navigable = grid_mask(rest[1 + HARBOR_SLOTS * RECORD : 1 + HARBOR_SLOTS * RECORD + COLS * ROWS])
    colors = [
        (palette[i * 3] * 255 // 63, palette[i * 3 + 1] * 255 // 63, palette[i * 3 + 2] * 255 // 63)
        for i in range(256)
    ]
    rgba = bytearray(WIDTH * HEIGHT * 4)
    for i, index in enumerate(pixels):
        red, green, blue = colors[index]
        rgba[i * 4 : i * 4 + 4] = bytes((red, green, blue, 255))
    start = 1 + HARBOR_SLOTS * RECORD + COLS * ROWS
    grid = rest[start : start + COLS * ROWS]
    # After the currents: the 40 x 40 word table, a count byte, and 50 places of 10 bytes
    # (map block +0x6c22): x and y cells, then two route bytes. FUN_000d3000 finds treasure there.
    list_at = start + COLS * ROWS + 3200 + 1
    treasures = []
    for index in range(50):
        x, y = struct.unpack_from("<ii", rest, list_at + index * 10)
        if 0 < x < COLS and 0 < y < ROWS:
            treasures.append([x, y])
    # Stored row by row (y * 80 + x) like the sea mask.
    currents = "".join(str(grid[x * ROWS + y]) for y in range(ROWS) for x in range(COLS))
    return bytes(rgba), ports, navigable, currents, treasures


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    # 1.3's maps, named by text\\map.txt.
    data = Path("oldgame-no/MERGED/DATA")
    names = dict(re.findall(r"\[MAP(\d+)\]\s*\n(.+?)\s*\n", (data.parent / "TEXT" / "MAP.TXT").read_bytes().decode("cp850").replace("\r", "")))
    image_dir = root / "assets" / "maps"
    maps = []
    entries = read_ini_maps(data / "MAP.INI")
    # MAP1 is 1.3's northern map. The chart lists come first so the old maps keep their numbers.
    for index, entry in list(enumerate(entries))[1:] + [(0, entries[0])]:
        number = int(entry["File"].split("world")[1][:2])
        world_id = f"world{number:02d}"
        entry["Name"] = names[str(index + 1)]
        rgba, ports, navigable, currents, treasures = decode_world(data / f"WORLD{number:02d}.MAP")
        write_png(image_dir / f"{world_id}.png", WIDTH, HEIGHT, rgba)
        flags = entry.get("FlagsAlb", "")
        chart = {
            "id": world_id,
            "name": entry["Name"],
            # The name's key in MAP.TXT, for the language chosen (World.apply_names); "name" stays
            # the Norwegian edition's, which a save names its map by.
            "name_key": f"MAP{index + 1}",
            "nations": nation_names("XFLAGS1" if "xflags1" in flags else "XFLAGS2" if "xflags2" in flags else "GFLAGS"),
            "flag_set": "_n" if "xflags1" in flags else "_x" if "xflags2" in flags else "",
            "flag_films": [int(entry[f"FlagSmk{n}"].split("sanim")[1].split(".")[0]) for n in range(1, 6)],
            "chronicle": number == 1,
            "port_texts": {1: "WELTINFO", 11: "XWELT1"}.get(number, ""),
            "image": f"res://assets/maps/{world_id}.png",
            "width": WIDTH,
            "height": HEIGHT,
            "cell": CELL,
            "sea": navigable,
            "currents": currents,
            "treasures": treasures,
            "ports": ports,
        }
        if number == 11:
            chart["goods"] = own_goods(data.parent)
            chart["ship_lists"] = ["eng", "swe", "dan", "han", "pir"]
            chart["basic_year"] = int(entry["BasicYear"])
            chart["time_fact"] = int(entry["TimeFact"]) / 100
            chart["range_fact"] = int(entry["RangeFact"]) / 100
            chart["scale"] = int(entry["Scale"])
        # MAP.INI's HarbnamesTxt (world01.txt, world11.txt) gives the shown names; the map's own name
        # stays the key into the town texts (WELTINFO/XWELT1).
        if "HarbnamesTxt" in entry:
            shown_file = data.parent / "TEXT" / entry["HarbnamesTxt"].split("\\")[-1].upper()
            shown = dict(re.findall(r"\[(.+?)\]\s*\n(.+?)\s*\n", shown_file.read_bytes().decode("cp850").replace("\r", "")))
            for port in ports:
                port["info_key"] = port["name"]
                port["name"] = shown.get(port["name"], port["name"])
        maps.append(chart)
        print(f"{entry['Name']}: {len(ports)} ports")
    out = root / "src" / "data" / "worlds.json"
    out.write_text(json.dumps({"maps": maps}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
