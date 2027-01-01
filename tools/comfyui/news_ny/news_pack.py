"""Packs the news films of Grafikk: ny (news_films.py's, telescope.py's and sailor_films.py's frames) into
assets_hd/video/ny/<film>.ogv, Ogg Theora as films_ny/pack.py's, with the frame count, the rate and the
original's width and height (read from assets/video/<film>.pack) in src/data/films_ny.json. The pictures
are three times the original's size. ESCRB06 is ESCRB03's frames, as the original's two are one file. compare writes the sheets to .shots/news_ny/: each film's original (upscaled) above the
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
import pack as FP  # noqa: E402  (original, frames_of, theora_folder, strip)

OUT = os.path.join(HERE, "out", "news")
SHOTS = os.path.join(ROOT, ".shots", "news_ny")
FILMS = ["escra01", "escra02", "escra03", "escra04", "escra05", "escra06a", "escra06b", "escra06c", "escra06d", "escra06e",
         "escra07", "escra08", "escra09", "escra10", "escrb01", "escrb02", "escrb03", "escrb04", "escrb06",
         "escrc01", "escrc02", "escrc03", "escrc04", "escrc05", "escrc06", "escrc07"]
SAILOR = ["escrd%02d" % n for n in (*range(1, 16), 17, 19, 20, 21)]
FILMS += SAILOR
SAME = {"escrb06": "escrb03"}
# Theora's, 0 to 63.
QUALITY = 56
# In Swedish, Danish and Finnish the sailor's pictures come in an order of their own (sailor_words.py), so each is looked up from
# the whole one before it: that one is near.
SAILOR_KEYFRAME = 16


def pack(films):
    for film in films:
        FP.theora_folder(film, os.path.join(OUT, SAME.get(film, film)), QUALITY, SAILOR_KEYFRAME if film in SAILOR else FP.KEYFRAME)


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
