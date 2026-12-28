#!/usr/bin/env python3
"""Turn tools/ui_norwegian.txt (English|Norsk, a line each) into src/data/text/ui_no.json.

The English lines are the keys the scripts use; GameText.start gives them to Godot's
TranslationServer. A line the original has word for word is not written here but named, as
@INFO/HVAngebot, and taken from its texts (GameText.interface_table).
"""

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> None:
    table = {}
    for line in (ROOT / "tools" / "ui_norwegian.txt").read_text(encoding="utf-8").split("\n"):
        if "|" in line:
            english, norsk = line.split("|", 1)
            table[english] = norsk
    target = ROOT / "src" / "data" / "text" / "ui_no.json"
    target.write_text(json.dumps(table, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    print(len(table), "strings")


if __name__ == "__main__":
    main()
