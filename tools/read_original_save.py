"""Decode an original .SAV (version dword, then (count, byte) runs; every field is coded this way
from 0xbaff0113, read field by field in memory order) and print each computer nation's gold,
fleets and ships, and how many ports each nation knows.

Layout found 2026-11-07 from the readers FUN_001610d0 (ship) and FUN_00162470 (fleet):
- a nation's record holds its name; its gold is the dword 40 bytes before it. The 20 fleets
  that follow a name belong to the NEXT nation (nation 0's fleets come before the first name).
- a fleet is 0x255 bytes: 10 ships of 0x27, then the fleet fields; the last bytes before eight
  0xff are ... +0x24c berth, +0x24d, +0x24e waiting, +0x24f word, +0x251 word, +0x253 order,
  +0x254 destination (port count = none), owner.
- right after the ten ships, +0x186, the route: a direction byte a step, then +0x3c length,
  +0x3d step, the x and y cells (dwords) at fleet +0x1c4 and +0x1c8, direction, sub-step.
- a ship (0x27): 3 bytes, name (15), +0x24 (4), crew word, +2 morale, stores word, gun type,
  guns, shot word, cargo slots +0x1b/+0x1c and +0x1d/+0x1e (count, good), hull (0xff empty),
  leaks, damage, sail.
- a port is 308 bytes from its name (FUN_00165120 reads +0xd1 first, then +0 on); its 50 plot
  kinds (+0x3a; low nibble 1 or 2 a site, 0 a free lot) start 50 bytes after the name, their
  owners (+0x6d) 100 after it, the owner byte +0x13a 205 after it, and the known flags
  (+0x153 + nation) 230 after it.
- save by hand for a trace: the disk icon, "Lagre spill", slot 1, tick, tick. tools/dosbox/trace.sh
  plays a new game and saves every round this way.
- the original writes AUTOSAVE.SAV only now and then, not every round.
- the decoded save holds the month word at 102568 and the start year after it; a trace's round
  count is not the month, as a round can pass twice or stall on a box.

usage: read_original_save.py SAVE name0 name1 name2 name3 first_port_name port_count
"""
import struct
import sys

HULLS = ["brig", "corvette", "frigate", "fluyt", "galleon"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def decode(path):
    data = open(path, "rb").read()
    out = bytearray()
    for i in range(4, len(data) - 1, 2):
        out += bytes([data[i + 1]]) * data[i]
    return bytes(out)


def main():
    raw = decode(sys.argv[1])
    # The month word (1.3 0x18ab88, months since the start) and the start year after it, at the
    # same place in every save (found 2026-12-18: 36 on a save whose bar read 31 Jan 1543 from 1540).
    months, start_year = struct.unpack("<hH", raw[102568:102572])
    print("month %d since %d (%s %d)" % (months, start_year, MONTHS[months % 12], start_year + months // 12))
    names = sys.argv[2:6]
    for index, name in enumerate(names):
        at = raw.find(name.encode("latin1"))
        gold = struct.unpack("<i", raw[at - 40:at - 36])[0]
        print("%s gold %d" % (name, gold))
        if index + 1 >= len(names):
            continue
        base = at + 0xF
        for fleet in range(20):
            start = base + fleet * 0x255
            ships = []
            for slot in range(10):
                rec = raw[start + slot * 0x27:start + slot * 0x27 + 0x27]
                if rec[35] > 4:
                    continue
                cargo = [(rec[31], rec[32]), (rec[33], rec[34])]
                ships.append("%s crew %d guns %d stores %d cargo %s" % (
                    HULLS[rec[35]], struct.unpack("<H", rec[22:24])[0], rec[28],
                    struct.unpack("<H", rec[25:27])[0], [c for c in cargo if c[0]]))
            if ships:
                tail = raw[start + 0x186:start + 0x255]
                end = tail.find(b"\xff" * 8)
                # The route block (FUN_000d0c70, FUN_000d0e90): the x and y cell dwords at +0x1c4.
                x, y = struct.unpack("<ii", raw[start + 0x1C4:start + 0x1CC])
                print("  fleet of %s: order %d dest %d berth %d cell %d,%d: %s" % (
                    names[index + 1], tail[end - 4], tail[end - 3], tail[end - 11], x, y, ships))
    first = raw.find(sys.argv[6].encode("latin1"))
    count = int(sys.argv[7])
    known = [sum(raw[first + p * 308 + 230 + n] for p in range(count)) for n in range(5)]
    sites = [0] * 6
    for p in range(count):
        name_at = first + p * 308
        for kind, owner in zip(raw[name_at + 50:name_at + 100], raw[name_at + 100:name_at + 150]):
            if kind & 0xF in (1, 2) and owner < 6:
                sites[owner] += 1
    print("ports", count, "known by nation 0..4", known, "sites by owner 0..5", sites)


if __name__ == "__main__":
    main()
