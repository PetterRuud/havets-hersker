"""Print the banked scores of nations 0..3 from a row of the original's saves.

The four dwords at the decoded save's offset 0 are the banked scores (0x1bbb84 + nation x 4 in
memory, FUN_000501e0). Found 2026-11-09 from .shots/dosbox/traces/historisk, where idle England
banks 282, 558, 828, 1093 ...: FUN_00050590's steps for month words 0, 1, 2, 3.

usage: rank_from_saves.py SAVE...
"""
import struct
import sys


def decode(path):
    data = open(path, "rb").read()
    out = bytearray()
    for i in range(4, len(data) - 1, 2):
        out += bytes([data[i + 1]]) * data[i]
    return bytes(out)


def main():
    for path in sys.argv[1:]:
        print(path, list(struct.unpack_from("<4i", decode(path), 0)))


if __name__ == "__main__":
    main()
