"""The films of the web page (public/havets-hersker/ in second-voyage/website): the harbor at its top, a battle and
the five ships. All go round without an end. Writes them to the folder it is given, as AV1 (.webm) and H.264 (.mp4), with the
still picture that stands there until a film runs, or in its place (.webp).

    python3 tools/godot_quiet.py -t 1200 --path . --fixed-fps 30 --resolution 2560x1080 -s tools/readme_shots.gd -- page top film ny
    python3 tools/godot_quiet.py -t 1200 --path . --fixed-fps 30 --resolution 1920x1080 -s tools/readme_shots.gd -- page battle film ny
    python3 tools/page_films.py <website>/public/havets-hersker/films [harbor] [battle] [ships]      # needs Pillow, numpy and ffmpeg

The ships are the scenes of the game's own pages about them, whose frames tools/comfyui/films_ny/ship_films.py makes.
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / ".shots/page/film"
SHIP_FRAMES = ROOT / "tools/comfyui/films_ny/out/ship_films"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else sys.exit("Which folder? <website>/public/havets-hersker/films")
FPS = 30
# So many frames of the end go over into the beginning.
FADE = 30
# The battle: its first frame with every ship in the picture, and the part of the picture without the wind rose.
BATTLE_FROM = 160
BATTLE = (300, 0, 1660, 1080)
# The game's names of the ship films, and the page's.
SHIPS = {"brig": "brigg", "corvette": "korvette", "frigate": "fregatte", "fluyt": "fleute", "galleon": "galeone"}


def read(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.float32)


def looped(paths, fade, change):
    """The frames in turn. The last `fade` of them are laid over the first, so the film goes on where it ends."""
    count = len(paths) - fade
    for i in range(count):
        frame = read(paths[i])
        if i < fade:
            share = (i + 0.5) / fade
            frame = frame * share + read(paths[count + i]) * (1 - share)
        yield change(frame)


def film(name, frames, size, fps, crf, still=0):
    """`crf` is for AV1 and H.264."""
    raw = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % size, "-r", str(fps), "-i", "-"]
    colour = ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
              "-color_trc", "bt709", "-color_range", "tv"]
    coders = {".webm": ["-c:v", "libsvtav1", "-preset", "4", "-crf", str(crf[0]), "-g", "300", "-svtav1-params", "tune=0"],
              ".mp4": ["-c:v", "libx264", "-preset", "veryslow", "-crf", str(crf[1]), "-profile:v", "high", "-movflags", "+faststart"]}
    running = [subprocess.Popen(["ffmpeg", "-v", "error", "-y", *raw, *colour, *coder, str(OUT / (name + end))], stdin=subprocess.PIPE,
                                env={**os.environ, "SVT_LOG": "1"})
               for end, coder in coders.items()]
    for index, frame in enumerate(frames):
        image = Image.fromarray(np.clip(frame + 0.5, 0, 255).astype(np.uint8))
        if image.size != size:
            image = image.resize(size, Image.LANCZOS)
        if index == still:
            image.save(OUT / f"{name}.webp", quality=80, method=6)
        for each in running:
            each.stdin.write(image.tobytes())
    for each in running:
        each.stdin.close()
        if each.wait():
            sys.exit(f"ffmpeg failed on {name}")
    print(name, size, index + 1, "frames,", ", ".join(f"{end[1:]} {(OUT / (name + end)).stat().st_size // 1024} KB" for end in (*coders, ".webp")))


def harbor():
    paths = sorted((FRAMES / "top").glob("*.jpg"))
    film("harbor", looped(paths, FADE, lambda frame: frame[3:1077]), (1920, 806), FPS, (34, 23))


def battle():
    paths = sorted((FRAMES / "battle").glob("*.jpg"))[BATTLE_FROM:]
    left, top, right, bottom = BATTLE
    film("battle", looped(paths, FADE // 2, lambda frame: frame[top:bottom, left:right]), (1200, 952), FPS, (42, 27), 120)


def ships():
    for name, folder in SHIPS.items():
        paths = sorted((SHIP_FRAMES / folder).glob("*.png"))
        film(name, (read(p) for p in paths), (960, 720), 10, (32, 23), len(paths) // 3)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for each in (harbor, battle, ships):
        if len(sys.argv) == 2 or each.__name__ in sys.argv[2:]:
            each()
