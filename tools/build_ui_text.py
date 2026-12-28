#!/usr/bin/env python3
"""Turn tools/ui_<language>.txt (English|the language's, a line each) into src/data/text/ui_<code>.json.

The English lines are the keys the scripts use; GameText.start gives them to Godot's
TranslationServer. A line the original has word for word is not written here but named, as
@INFO/HVAngebot, and taken from its texts (GameText.interface_table). ui_norwegian.txt is the
first: the others have the same keys in the same order, and this says so when they do not.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LANGUAGES = {"norwegian": "no", "swedish": "sv", "danish": "da", "finnish": "fi"}


def lines(name: str) -> list:
    text = (ROOT / "tools" / f"ui_{name}.txt").read_text(encoding="utf-8")
    return [line.split("|", 1) for line in text.split("\n") if "|" in line]


def main() -> None:
    first = [english for english, _said in lines("norwegian")]
    wrong = []
    for name, code in LANGUAGES.items():
        found = lines(name)
        if [english for english, _said in found] != first:
            wrong.append(f"ui_{name}.txt has not the keys of ui_norwegian.txt")
        for english, said in found:
            if not said or not said.startswith("@") and re.findall("%[sd]", said) != re.findall("%[sd]", english):
                wrong.append(f"ui_{name}.txt: {english}|{said}")
        target = ROOT / "src" / "data" / "text" / f"ui_{code}.json"
        target.write_text(json.dumps(dict(found), ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        print(name, len(dict(found)), "strings")
    if wrong:
        sys.exit("\n".join(wrong))


if __name__ == "__main__":
    main()
