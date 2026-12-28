"""Packs the news films of Grafikk: ny (news_render.py's, telescope.py's and sailor_films.py's frames) into
assets_hd/video/ny/<film>.hdfilm, the layout FilmStrip reads (films_ny/pack.py's): "HDMV", the frame
count, the rate and the original's width and height (read from assets/video/<film>.pack), the offsets,
then WebP frames three times the original's size. ESCRB06 is ESCRB03's frames, as the original's two
are one file. compare writes the sheets to .shots/news_ny/: each film's original (upscaled) above the
new one at six points of the film, and all.jpg and sailor.jpg with every film's middle frame side by side.

    PYTHON -I tools/comfyui/news_ny/news_pack.py [pack] [compare] [films=escra01,...]
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "comfyui", "films_ny"))
import pack as FP  # noqa: E402  (read_pack, write_pack, webp, frames_of)

OUT = os.path.join(HERE, "out", "news")
SHOTS = os.path.join(ROOT, ".shots", "news_ny")
FILMS = ["escra01", "escra02", "escra03", "escra04", "escra05", "escra06a", "escra06b", "escra06c", "escra06d", "escra06e",
         "escra07", "escra08", "escra09", "escra10", "escrb01", "escrb02", "escrb03", "escrb04", "escrb06",
         "escrc01", "escrc02", "escrc03", "escrc04", "escrc05", "escrc06", "escrc07"]
SAILOR = ["escrd%02d" % n for n in (*range(1, 16), 17, 19, 20, 21)]
FILMS += SAILOR
SAME = {"escrb06": "escrb03"}
QUALITY = 86


def pack(films):
    for film in films:
        fps, width, height, old = FP.original(film)
        files = FP.frames_of(os.path.join(OUT, SAME.get(film, film)))
        assert len(files) == len(old), "%s: %d frames, want %d" % (film, len(files), len(old))
        blobs = [FP.webp(cv2.imread(path, cv2.IMREAD_COLOR), QUALITY) for path in files]
        FP.write_pack(os.path.join(FP.FILMS_NY, film + ".hdfilm"), blobs, fps, width, height)


def compare(films):
    """The large board's films to all.jpg, the small board's (three to two) to sailor.jpg."""
    os.makedirs(SHOTS, exist_ok=True)
    picks = [0, 0.2, 0.4, 0.6, 0.8, 1.0]
    for name, group, size, small in (("all", [f for f in films if f not in SAILOR], (360, 216), (240, 144)),
                                     ("sailor", [f for f in films if f in SAILOR], (360, 240), (240, 160))):
        middles = []
        for film in group:
            cv2.imwrite(os.path.join(SHOTS, film + ".jpg"), FP.strip(film, picks, size), [cv2.IMWRITE_JPEG_QUALITY, 88])
            middles.append(FP.strip(film, [0.5], small))
        if middles:
            rows = [np.hstack(middles[i:i + 7] + [np.zeros_like(middles[0])] * (7 - len(middles[i:i + 7]))) for i in range(0, len(middles), 7)]
            cv2.imwrite(os.path.join(SHOTS, name + ".jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("COMPARE", SHOTS)


if __name__ == "__main__":
    args = sys.argv[1:]
    opts = dict(a.split("=", 1) for a in args if "=" in a)
    jobs = [a for a in args if "=" not in a] or ["pack", "compare"]
    films = opts["films"].split(",") if "films" in opts else FILMS
    for job in jobs:
        globals()[job](films)
