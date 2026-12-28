#!/usr/bin/env python3
"""Upscale the films into assets_hd/video/, which FilmStrip plays in place of assets/video/.

Same layout as a .pack, with the logical size in the header and bigger frames. The films that run
inside a scene go x4, or they show as a patch on the upscaled picture, and one without transparency
fades out at its edges so it melts into that picture. Every other film stands alone and goes x2.

    tools/upscale_films.py [film ...]    default: every film not done yet
"""
import io
import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image

from upscale_art import ASSETS, OUT, RECIPES, SCALE, finish, filled, upscale

FILMS = ["hwatera", "hwaterb", "hwaterc", "manim1", "globe"] + [f"hfanim{n}" for n in range(1, 8)] + ["hyarda", "hyardb", "hyardc"]
# The films that stand alone, which only need to be sharp at a 1080p window.
WHOLE = sorted(path.stem for path in (ASSETS / "video").glob("*.pack") if path.stem not in FILMS)
WHOLE_SCALE = 2
# Shown at twice their height (VideoBoard, ShipSheet), so their frames can take the height the upscaler gives.
TALL = ("intro", "extro2", "brigg", "fleute", "fregatte", "galeone", "korvette")
QUALITY = 82
# The two long films: a lower quality does not show, and they are most of the size.
LONG = ("intro", "extro2")
LONG_QUALITY = 60
# How far in, in the film's own pixels, an opaque film fades in from its edges.
FADE = 6


def read(film):
    data = (ASSETS / "video" / f"{film}.pack").read_bytes()
    frames, fps, width, height = struct.unpack("<IfII", data[4:20])
    offsets = struct.unpack(f"<{frames + 1}I", data[20:24 + frames * 4])
    return fps, width, height, [data[offsets[n]:offsets[n + 1]] for n in range(frames)]


def faded(size):
    ramp = Image.new("L", size, 255)
    pixels = ramp.load()
    for y in range(size[1]):
        for x in range(size[0]):
            edge = min(x, y, size[0] - 1 - x, size[1] - 1 - y)
            if edge < FADE * SCALE:
                pixels[x, y] = 255 * edge // (FADE * SCALE)
    return ramp


def target_of(film):
    return OUT / "video" / f"{film}.hdfilm"


def convert(film, temp):
    fps, width, height, frames = read(film)
    kind = "sprite" if frames[0][:4] == b"RIFF" else "picture"
    folder = temp / film / "in"
    folder.mkdir(parents=True)
    small = []
    for n, frame in enumerate(frames):
        image = Image.open(io.BytesIO(frame)).convert("RGBA")
        small.append(image)
        (filled(image) if kind == "sprite" else image).save(folder / f"{n}.png")
    model = RECIPES[kind][0]
    upscale(folder, temp / film / "out", model)
    whole = film in WHOLE
    edge = None if kind == "sprite" or whole else faded((width * SCALE, height * SCALE))
    shape = (width * WHOLE_SCALE, height * WHOLE_SCALE * (2 if film in TALL else 1))
    packed = []
    for n, image in enumerate(small):
        done = finish(image, Image.open(temp / film / "out" / f"{n}.png").convert("RGBA"), kind)
        if whole:
            done = done.convert("RGB").resize(shape, Image.LANCZOS)
        elif edge is not None:
            done.putalpha(edge)
        buffer = io.BytesIO()
        done.save(buffer, format="WEBP", quality=LONG_QUALITY if film in LONG else QUALITY, method=4)
        packed.append(buffer.getvalue())
    start = 20 + 4 * (len(packed) + 1)
    offsets = [start]
    for frame in packed:
        offsets.append(offsets[-1] + len(frame))
    target = target_of(film)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as out:
        out.write(b"HDMV" + struct.pack("<IfII", len(packed), fps, width, height))
        out.write(struct.pack(f"<{len(offsets)}I", *offsets))
        out.write(b"".join(packed))
    print(film, kind, len(packed), target.stat().st_size // 1024, "KB", flush=True)


def main():
    for film in sys.argv[1:] or [name for name in FILMS + WHOLE if not target_of(name).exists()]:
        with tempfile.TemporaryDirectory() as name:
            convert(film, Path(name))


if __name__ == "__main__":
    main()
