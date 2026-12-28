#!/usr/bin/env python3
"""Turn a language's TEXT folder into src/data/text/<language>.json.

  tools/convert_text.py en oldgame-en/TEXT
  tools/convert_text.py no oldgame-no/CD/HDMEERE/NOR/TEXT

oldgame-en/TEXT is HenrytheSlav's fan translation:
https://github.com/HenrytheSlav/English-translation-for-Herrscher-der-Meere-1998-
Its repository has no license file. The JSON made from it may ship with the game, its translator named
(the owner's word, issue #81).

The files are [key] sections in code page 850. | marks a place a word may break, 0x11 a place a
line may break. The output maps file name to key to text, with the lines joined into one paragraph,
except the sections in KEEP_LINES, which are laid out by hand. A HISTORY entry still in German is
left out, so the game takes the remake's own English from src/data/text/en_own.json, which
GameText lays over en.json (the Chronik from 1565 on, names, and what is too long for its board).
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = ["DESCRIBE", "FIRST", "GEFECHT", "HISTORY", "INFO", "INFOVIEW", "MAIN", "MESSAGE", "MISSION", "MOUSE",
         "NEWS", "ONLINE", "SOBJNAME", "WELTINFO", "WHDM", "XWELT1"]
# The names of goods, nations and maps, each a [key] and one line (World.apply_names). The fan
# translation's MAP.TXT puts each name on its key's line and numbers the maps as the German 1.0, and
# its XFLAGS2 renames the made-up houses, so English takes these from src/data/text/en_own.json.
# WORLD01 and WORLD11 name the ports of the historical map and Østersjøen by their WELTINFO and
# XWELT1 key (World.port_title); the other maps have no such file, and keep the chart's names.
NAME_FILES = ["GGOODS", "XGOODS1", "GFLAGS", "XFLAGS1", "XFLAGS2", "MAP", "WORLD01", "WORLD11"]
KEEP_LINES = {"Vorgeschichte"}
KEEP_FILES = {"WELTINFO", "XWELT1"}
GERMAN = re.compile(r"\b(und|der|die|das|nicht|für|mit|von|ein|eine|ist|wird|wurde|werden|nach|auf|im|den|dem|des)\b")
ENGLISH = re.compile(r"\b(the|and|was|were|of|in|to|by|from|with)\b")


def sections(path: pathlib.Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    current = None
    for line in path.read_bytes().decode("cp850").replace("\r", "").split("\n"):
        match = re.fullmatch(r"\s*\[(.+)\]\s*", line)
        if match:
            current = found.setdefault(match[1], [])
        elif current is not None:
            current.append(line.rstrip())
    return found


def flow(lines: list[str]) -> str:
    text = "\n".join(lines).replace("|\n", "").replace("|", "")
    text = re.sub("\x11\\s*", "", text)
    return re.sub(r"\s*\n\s*", " ", text).strip()


def still_german(text: str) -> bool:
    return len(GERMAN.findall(text)) > len(ENGLISH.findall(text))


def main() -> None:
    language, source = sys.argv[1], ROOT / sys.argv[2]
    out: dict[str, dict[str, str]] = {}
    left_out = 0
    for name in FILES + NAME_FILES:
        if not (source / f"{name}.TXT").exists():
            continue
        table: dict[str, str] = {}
        for key, lines in sections(source / f"{name}.TXT").items():
            keep = key in KEEP_LINES or name in KEEP_FILES
            text = "\n".join(lines).replace("|", "").strip("\n") if keep else flow(lines)
            if name == "HISTORY" and language == "en" and still_german(text):
                left_out += 1
                continue
            table[key] = text
        out[name] = table
    target = ROOT / "src" / "data" / "text" / f"{language}.json"
    target.write_text(json.dumps(out, indent=0, ensure_ascii=False, sort_keys=True))
    print(f"{language}: {sum(len(t) for t in out.values())} texts, {left_out} Chronik entries still German")


if __name__ == "__main__":
    main()
