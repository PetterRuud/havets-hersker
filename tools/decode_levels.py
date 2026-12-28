#!/usr/bin/env python3
"""DATA/WORLDnn.LEV to src/data/battle_levels.json: the battle level of every map cell.

FUN_00042050 reads 80 x 60 comma-separated numbers, FUN_000420d0 looks one up. Each map's table
goes out as one string, a letter a cell: chr(48 + number), by column then row.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "oldgame-no" / "MERGED" / "DATA"


def main() -> None:
    out = {}
    for path in sorted(DATA.glob("WORLD*.LEV")):
        numbers = [int(word) for word in path.read_text().replace("\n", " ").replace(",", " ").split()]
        assert len(numbers) == 4800, (path, len(numbers))
        out[path.stem.lower()] = "".join(chr(48 + number) for number in numbers)
    (ROOT / "src" / "data" / "battle_levels.json").write_text(json.dumps(out, indent=0) + "\n")


if __name__ == "__main__":
    main()
