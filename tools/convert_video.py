#!/usr/bin/env python3
"""Turn the Smacker films into frame packs, since Godot plays only Ogg Theora.

assets/video/NAME.pack: "HDMV", u32 frames, f32 frames a second, u32 width, height, then a
u32 offset per frame (plus the end), then the JPEG frames. NAME.mp3 is the sound.
Credits: src/data/credits.json and assets/menu/credits.png. Needs ffmpeg and Pillow.
"""

import json
import pathlib
import struct
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from decode_pic import decode_pic  # noqa: E402

GAME = ROOT / "oldgame-no" / "MERGED"
OUT = ROOT / "assets" / "video"
FILMS = {"intro": ("INTRO.SMK", 12.0, 640, 184), "extro2": ("EXTRO2.SMK", 10.0, 640, 184), "extro1": ("EXTRO1.SMK", 10.0, 640, 480)}


def film(name: str, source: str, fps: float, width: int, height: int) -> None:
    OUT.mkdir(exist_ok=True)
    path = GAME / "ANIM" / source
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-q:v", "6", f"{folder}/%05d.jpg"], check=True)
        frames = sorted(pathlib.Path(folder).glob("*.jpg"))
        blobs = [frame.read_bytes() for frame in frames]
    head = 4 + 4 + 4 + 4 + 4 + 4 * (len(blobs) + 1)
    offsets = [head]
    for blob in blobs:
        offsets.append(offsets[-1] + len(blob))
    with (OUT / f"{name}.pack").open("wb") as file:
        file.write(b"HDMV" + struct.pack("<IfII", len(blobs), fps, width, height))
        file.write(struct.pack(f"<{len(offsets)}I", *offsets))
        for blob in blobs:
            file.write(blob)
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    if "Audio" in probe:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vn", "-b:a", "96k", str(OUT / f"{name}.mp3")], check=True)


def credits() -> None:
    # FUN_00016ac0: a line of # < or > alone sets the font of the plain lines after it to 3, 1 or 2.
    lines = []
    plain = 0
    for line in (GAME / "TEXT" / "CREDITS.TXT").read_text("cp850").splitlines():
        line = line.rstrip()
        if line in ("#", "<", ">"):
            plain = {"#": 3, "<": 1, ">": 2}[line]
            lines.append({"font": plain, "text": ""})
            continue
        lines.append({"font": int(line[0]) if line[:1].isdigit() else plain, "text": line[1:] if line[:1].isdigit() else line})
    (ROOT / "src" / "data" / "credits.json").write_text(json.dumps(lines, ensure_ascii=False, indent=0))
    width, height, pixels, palette = decode_pic((GAME / "PICTURES" / "CR_BACK.PIC").read_bytes())
    picture = Image.frombytes("P", (width, height), pixels)
    picture.putpalette([value for color in palette for value in color])
    picture.save(ROOT / "assets" / "menu" / "credits.png", optimize=True)


def rate_of(path: pathlib.Path) -> tuple:
    head = path.read_bytes()[:20]
    width, height = struct.unpack("<II", head[4:12])
    rate = struct.unpack("<i", head[16:20])[0]
    return 1000.0 / rate if rate > 0 else 100000.0 / -rate if rate < 0 else 10.0, width, height


def clear_film(name: str, source: str) -> None:
    """A film drawn over a picture: black is clear, so its frames are WebP with alpha."""
    path = GAME / "ANIM" / source
    fps, width, height = rate_of(path)
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), f"{folder}/%05d.png"], check=True)
        blobs = []
        for frame in sorted(pathlib.Path(folder).glob("*.png")):
            picture = Image.open(frame).convert("RGBA")
            picture.putdata([(0, 0, 0, 0) if max(p[:3]) < 12 else p for p in picture.getdata()])
            out = pathlib.Path(folder) / "frame.webp"
            picture.save(out, "WEBP", quality=80, method=4)
            blobs.append(out.read_bytes())
    head = 4 + 4 + 4 + 4 + 4 + 4 * (len(blobs) + 1)
    offsets = [head]
    for blob in blobs:
        offsets.append(offsets[-1] + len(blob))
    with (OUT / f"{name}.pack").open("wb") as file:
        file.write(b"HDMV" + struct.pack("<IfII", len(blobs), fps, width, height))
        file.write(struct.pack(f"<{len(offsets)}I", *offsets))
        for blob in blobs:
            file.write(blob)


def scene_films() -> None:
    """The ship launches and the harbor's water (opaque), the yard, fort falls, fire and globe."""
    for stem in ["BRIGG", "KORVETTE", "FREGATTE", "FLEUTE", "GALEONE", "HWATERA", "HWATERB", "HWATERC"]:
        path = GAME / "ANIM" / f"{stem}.SMK"
        fps, width, height = rate_of(path)
        film(stem.lower(), path.name, fps, width, height)
    # The flags of FUN_00096e10, on SBACK at (241, 39).
    for number in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]:
        path = GAME / "ANIM" / f"SANIM{number}.SMK"
        fps, width, height = rate_of(path)
        film(f"sanim{number}", path.name, fps, width, height)
    for stem in ["HYARDA", "HYARDB", "HYARDC", "MANIM1", "GLOBE"] + [f"HFANIM{n}" for n in range(1, 8)]:
        clear_film(stem.lower(), f"{stem}.SMK")


def news_films() -> None:
    """The news boards' ESCR films and the promotion's RANK films, each at its own rate."""
    for path in sorted((GAME / "ANIM").glob("*.SMK")):
        if not path.stem.startswith(("ESCR", "RANK")):
            continue
        head = path.read_bytes()[:20]
        width, height = struct.unpack("<II", head[4:12])
        rate = struct.unpack("<i", head[16:20])[0]
        fps = 1000.0 / rate if rate > 0 else 100000.0 / -rate if rate < 0 else 10.0
        film(path.stem.lower(), path.name, fps, width, height)


if __name__ == "__main__":
    for key, value in FILMS.items():
        film(key, *value)
    news_films()
    scene_films()
    credits()
