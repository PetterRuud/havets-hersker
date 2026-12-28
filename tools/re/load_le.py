#!/usr/bin/env python3
"""Write a flat image of a DOS/4G LE executable, with the fixups applied.

  load_le.py oldgame/HDMEERE/HDM.EXE .shots/hdm-fixed.bin
  load_le.py oldgame-no/HAVETS/HDM.EXE .shots/hdm-no.bin

File offset 0 of the image is address 0x10000. The first line gives hdm-fixed.bin byte for byte, plus one page of padding at the end.
"""

import struct
import sys

IMAGE_BASE = 0x10000
OFFSET_32 = 7
RELATIVE_32 = 8
SELECTOR = 2


def main() -> None:
    data = open(sys.argv[1], "rb").read()
    header = data.find(b"LE\x00\x00")
    while struct.unpack("<H", data[header + 8:header + 10])[0] != 2:
        header = data.find(b"LE\x00\x00", header + 1)

    def dword(at: int) -> int:
        return struct.unpack("<I", data[at:at + 4])[0]

    pages, page_size, last_page = dword(header + 0x14), dword(header + 0x28), dword(header + 0x2C)
    object_table, object_count, page_map = dword(header + 0x40), dword(header + 0x44), dword(header + 0x48)
    fixup_pages, fixup_records, data_pages = dword(header + 0x68), dword(header + 0x6C), dword(header + 0x80)
    objects = [struct.unpack("<6I", data[header + object_table + i * 24:][:24]) for i in range(object_count)]
    image = bytearray(max(o[0] + o[1] for o in objects) - IMAGE_BASE + page_size)
    for _, base, _, first, count, _ in objects:
        for index in range(count):
            entry = header + page_map + (first - 1 + index) * 4
            number = (data[entry] << 16) | (data[entry + 1] << 8) | data[entry + 2]
            size = page_size if number != pages else last_page
            start = base + index * page_size - IMAGE_BASE
            image[start:start + size] = data[data_pages + (number - 1) * page_size:][:size]
    for _, base, _, first, count, _ in objects:
        for index in range(count):
            page = header + fixup_pages + (first - 1 + index) * 4
            at, end = header + fixup_records + dword(page), header + fixup_records + dword(page + 4)
            while at < end:
                source, flags = data[at], data[at + 1]
                offset = struct.unpack("<h", data[at + 2:at + 4])[0]
                target_object = data[at + 4]
                at += 5
                if flags & 0x40:
                    target_object = struct.unpack("<H", data[at - 1:at + 1])[0]
                    at += 1
                kind = source & 0xF
                if kind == SELECTOR:
                    continue
                if flags & 0x10:
                    target = dword(at)
                    at += 4
                else:
                    target = struct.unpack("<H", data[at:at + 2])[0]
                    at += 2
                value = objects[target_object - 1][1] + target
                place = base + index * page_size + offset - IMAGE_BASE
                if place < 0:
                    continue
                if kind == OFFSET_32:
                    image[place:place + 4] = struct.pack("<I", value)
                elif kind == RELATIVE_32:
                    image[place:place + 4] = struct.pack("<I", (value - (place + IMAGE_BASE + 4)) & 0xFFFFFFFF)
    open(sys.argv[2], "wb").write(image)


if __name__ == "__main__":
    main()
