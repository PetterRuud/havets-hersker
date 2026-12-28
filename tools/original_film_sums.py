#!/usr/bin/env python3
"""The films' part of tests/original_import.json: each film's count of frames, its size, and the sums of
its last frame, the middle one and the first, from ffmpeg, a reader of Smacker that is not ours. Needs
ffmpeg and oldgame-no/MERGED. Black is empty in the films drawn over a picture (FilmStrip.CLEAR_FILMS).
"""

import hashlib
import json
import pathlib
import struct
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILMS = ROOT / "oldgame-no" / "MERGED" / "ANIM"
SUMS = ROOT / "tests" / "original_import.json"
CLEAR = ["hyarda", "hyardb", "hyardc", "manim1", "globe"] + [f"hfanim{number}" for number in range(1, 8)]
DARK = 12


def sums(name: str) -> list:
    path = FILMS / f"{name.upper()}.SMK"
    width, height = struct.unpack("<II", path.read_bytes()[4:12])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True, check=True).stdout
    size = width * height * 4
    count = len(raw) // size
    row = [count, width, height]
    for number in (count - 1, count // 2, 0):
        frame = raw[number * size:(number + 1) * size]
        if name in CLEAR:
            frame = b"".join(frame[at:at + 4] if max(frame[at:at + 3]) >= DARK else bytes(4) for at in range(0, size, 4))
        row.append(hashlib.md5(frame).hexdigest())
    return row


def main() -> None:
    kept = json.loads(SUMS.read_text())
    kept["films"] = {name: sums(name) for name in kept["films"]}
    SUMS.write_text(json.dumps(kept, indent="\t", ensure_ascii=False) + "\n")
    print(len(kept["films"]), "films")


if __name__ == "__main__":
    main()
