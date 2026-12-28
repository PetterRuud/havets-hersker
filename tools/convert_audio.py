#!/usr/bin/env python3
"""Convert the original's music, speech and chronicle for the remake.

- src/data/music.json: DATA/MUSIC.INI: each song's file, its 16-slot successor table as
  FUN_00132540 fills it, and its StartList in seconds. assets/music/*.mp3 for the songs in use.
- assets/speech/*.mp3: SPEECH, mono.
- src/data/battle_speech.json and assets/sound/battle/: SOUND/BATTLE/*.DAT, by speaker, event
  and motivation, with the WAV files they name.
- src/data/chronicle.json: TEXT/HISTORY.TXT (German, code page 850) and DATA/HISTPIC.INI.
- assets/chronicle/panel.png, pics.png: CPANEL and CPIC.

Needs ffmpeg with libmp3lame, and Pillow.
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from decode_albums import parse_album  # noqa: E402
from decode_pic import decode_pic  # noqa: E402

GAME = ROOT / "oldgame-no" / "MERGED"
DATA = ROOT / "src" / "data"
# Songs FUN_001336d0 is asked for: the sites are listed in notes/ghidra/menus-sound.md "Music".
# 1.3 adds 5 and 6, the harbor's songs (0xcbf40).
REQUESTED = {0, 1, 2, 3, 5, 6, 8, 9, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25, 27, 28, 29, 35}
BYTES_PER_SECOND = 88200


def encode(source: pathlib.Path, target: pathlib.Path, *args: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), *args, str(target)], check=True)


def find(folder: pathlib.Path, name: str) -> pathlib.Path | None:
    for path in folder.iterdir():
        if path.name.lower() == name.lower():
            return path
    return None


def successors(text: str) -> list[int]:
    """FUN_00132540: entry k fills the table from slot 16k / n to the end."""
    table = [-1] * 16
    if not text:
        return table
    items = [int(item) for item in text.split(":")]
    for k, item in enumerate(items):
        for slot in range(k * 16 // len(items), 16):
            table[slot] = item
    return table


def music() -> None:
    songs: dict[int, dict] = {}
    current = None
    for line in (GAME / "DATA" / "MUSIC.INI").read_text("latin-1").splitlines():
        line = line.strip()
        match = re.fullmatch(r"\[SONG(\d+)\]", line)
        if match:
            current = songs.setdefault(int(match[1]), {})
        elif line.startswith("[") or "=" not in line or current is None:
            continue
        else:
            key, value = line.split("=", 1)
            current[key] = value
    table = []
    used = set(REQUESTED)
    waiting = list(REQUESTED)
    for number in range(max(songs) + 1):
        table.append(None)
    while waiting:
        for item in successors(songs.get(waiting.pop(), {}).get("SuccList", "")):
            if item >= 0 and item not in used:
                used.add(item)
                waiting.append(item)
    for number in sorted(used):
        song = songs[number]
        name = song["MusicFile"].split("\\")[-1].lower().replace(".wav", "")
        starts = [int(item) / BYTES_PER_SECOND for item in song.get("StartList", "").split(":") if item]
        table[number] = {"file": f"res://assets/music/{name}.mp3", "next": successors(song.get("SuccList", "")), "start": starts}
        encode(find(GAME / "MUSIC", name + ".wav"), ROOT / "assets" / "music" / f"{name}.mp3", "-b:a", "128k")
    (DATA / "music.json").write_text(json.dumps({"songs": table}, indent=0))


def speech() -> None:
    for path in sorted((GAME / "SPEECH").iterdir()):
        encode(path, ROOT / "assets" / "speech" / f"{path.stem.lower()}.mp3", "-ac", "1", "-b:a", "48k")


def battle_speech() -> None:
    battle = GAME / "SOUND" / "BATTLE"
    out = {}
    # SPEECH.DAT names each speaker's DAT (0x4346c). 1.3's Norwegian one gives every computer side
    # NOR's player2.dat, so the German nation files are not heard.
    files: dict[str, pathlib.Path] = {}
    speaker = None
    for raw in find(battle, "speech.dat").read_text("latin-1").splitlines():
        line = raw.strip()
        if not line or line.lower().startswith("rem") or line == "[start]":
            continue
        if line.startswith("["):
            speaker = line[1:-1].lower()
        elif speaker is not None:
            parts = line.split("\\")
            if parts[0].lower() == "nor":
                parts = parts[1:]
            files[speaker] = find(battle, parts[-1])
    for speaker in ["player1", "player2", "pirat", "england", "france", "portugal", "spain"]:
        events: dict[str, list] = {}
        event = None
        for raw in files[speaker].read_text("latin-1").splitlines():
            line = raw.strip()
            if not line or line.lower().startswith("rem"):
                continue
            if line == "[start]":
                if event is not None:
                    event.append([])
            elif line.startswith("["):
                event = None if line == "[biggest]" else events.setdefault(line[1:-1], [])
            elif event and line.lower().endswith(".wav"):
                parts = line.split("\\")
                source = find(battle / parts[-2], parts[-1])
                if source is None:
                    continue
                target = ROOT / "assets" / "sound" / "battle" / parts[-2].lower() / parts[-1].lower()
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                event[-1].append("res://" + str(target.relative_to(ROOT)))
        out[speaker] = events
    (DATA / "battle_speech.json").write_text(json.dumps(out, indent=0))


def flow(lines: list[str]) -> str:
    # 0x11 marks a place to break a line; the space after it comes from the line end.
    text = "\n".join(lines).replace("|\n", "").replace("|", "")
    text = re.sub("\x11\\s*", "", text)
    return re.sub(r"\s*\n\s*", " ", text).strip()


def chronicle() -> None:
    sections: dict[str, list[str]] = {}
    current = None
    for line in (GAME / "TEXT" / "HISTORY.TXT").read_text("cp850").splitlines():
        match = re.fullmatch(r"\[(.+)\]\s*", line)
        if match:
            current = sections.setdefault(match[1], [])
        elif current is not None:
            current.append(line.rstrip())
    pictures = {}
    for line in (GAME / "DATA" / "HISTPIC.INI").read_text("latin-1").splitlines():
        match = re.fullmatch(r"\[(\d\d\.\d{4})\](\d+)\s*", line)
        if match:
            pictures[match[1]] = int(match[2])
    entries = {}
    for key, lines in sections.items():
        if re.fullmatch(r"\d\d\.\d{4}", key):
            month, year = key.split(".")
            entry = {"text": flow(lines), "picture": pictures.get(key, -1)}
            voice = ROOT / "assets" / "speech" / f"{year}_{month}.mp3"
            entry["voice"] = f"res://assets/speech/{voice.name}" if voice.exists() else ""
            entries[key] = entry
    out = {
        "title": "\n".join(sections["Das Jahr"]).strip(), "first_title": "\n".join(sections["bis 1550"]).strip(),
        "first": "\n".join(sections["Vorgeschichte"]).replace("|", ""), "entries": entries,
    }
    (DATA / "chronicle.json").write_text(json.dumps(out, indent=0, ensure_ascii=False))
    pictures_dir = GAME / "PICTURES"
    palette = decode_pic((pictures_dir / "OBACK.PIC").read_bytes())[3]
    folder = ROOT / "assets" / "chronicle"
    folder.mkdir(exist_ok=True)
    panel = parse_album(pictures_dir / "CPANEL.ALB")[0][0]
    image = Image.new("RGBA", (panel["width"], panel["height"]))
    image.putdata([(0, 0, 0, 0) if b == 0 else palette[b] + (255,) for b in panel["pixels"][:panel["frame"]]])
    image.save(folder / "panel.png", optimize=True)
    pics = parse_album(pictures_dir / "CPIC.ALB")[0][0]
    size = pics["width"] * pics["height"]
    sheet = Image.new("RGB", (pics["width"] * pics["count"], pics["height"]))
    for index in range(pics["count"]):
        frame = Image.new("RGB", (pics["width"], pics["height"]))
        frame.putdata([palette[b] for b in pics["pixels"][index * size:(index + 1) * size]])
        sheet.paste(frame, (index * pics["width"], 0))
    sheet.save(folder / "pics.png", optimize=True)
    print(len(entries), "chronicle entries,", sum(1 for e in entries.values() if e["voice"]), "with a voice")


if __name__ == "__main__":
    music()
    speech()
    battle_speech()
    chronicle()
