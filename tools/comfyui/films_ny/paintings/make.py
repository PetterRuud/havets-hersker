"""The paintings on the walls of the films' rooms, cut from public-domain scans on Wikimedia Commons and darkened as the original's are.

    make.py fetch     the scans into scans/ (not in git)
    make.py           the pictures

The hall (promotion film 7, the end film's doors and audience) has the same two as the original's, cut where it cut them:
 hall_a   Pietro Perugino, Christ Giving the Keys to St Peter (about 1482): "Entrega de las llaves a San Pedro (Perugino).jpg"
 hall_b   Paolo Veronese, The Wedding at Cana (1563): "Paolo Veronese 008.jpg"
The captain's cabin of the intro has others of the same kind: whose the original's are was not found.
 cabin_a  for the nursing woman in a yellow kerchief: Pieter de Hooch, Mother Nursing Her Child (Detroit, 89.39), seen in a mirror
 cabin_b  for the figures in red under a grey sky: the musicians of The Wedding at Cana
 cabin_c  for the man in a black coat with a white ruffle: Portrait of a Gentleman, after Thomas Gainsborough (Salford, 1868-14)
"""
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCANS = os.path.join(HERE, "scans")
WARM = (1.0, 0.95, 0.86)
# The file, the width asked for (None: as it is), the part shown (left, top, right, bottom, of a height of 1), its size, how dark,
# how much of its colour, its tone, and whether it is turned round.
PICTURES = {
    "hall_a": ("Entrega de las llaves a San Pedro (Perugino).jpg", 1280, (0.425, 0, 1.142, 1), (600, 840), 1.5, 0.72, WARM, False),
    "hall_b": ("Paolo Veronese 008.jpg", 1600, (0.427, 0, 1.148, 1), (600, 840), 1.8, 0.85, WARM, False),
    "cabin_a": ("Pieter de Hooch - Mother Nursing Her Child - 89.39 - Detroit Institute of Arts.jpg", 1280, (0.135, 0.02, 0.7245, 1), (720, 1200), 1.25, 1.35, (1.0, 0.86, 0.62), True),
    "cabin_b": ("Paolo Veronese 008.jpg", 1600, (0.522, 0.35, 0.938, 1), (512, 800), 2.2, 0.95, (1.0, 0.88, 0.72), False),
    "cabin_c": ("Thomas Gainsborough (1727-1788) (after) - Portrait of a Gentleman - 1868-14 - Salford Museum and Art Gallery.jpg", None, (0.147, 0.01, 0.667, 0.99), (640, 1208), 1.3, 1.1, (1.0, 0.92, 0.78), False),
}
SAME = {"cabin_b": "hall_b"}

if sys.argv[1:] == ["fetch"]:
    os.makedirs(SCANS, exist_ok=True)
    for name, (file, width, *_) in PICTURES.items():
        if name in SAME:
            continue
        url = "https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/%s" % urllib.parse.quote(file) + ("&width=%d" % width if width else "")
        answer = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "picture-search/1.0"}), timeout=120)
        with open(os.path.join(SCANS, name + ".jpg"), "wb") as f:
            f.write(answer.read())
        time.sleep(5)
    sys.exit()

for name, (_, _, (left, top, right, bottom), size, dark, colour, tone, turned) in PICTURES.items():
    im = Image.open(os.path.join(SCANS, SAME.get(name, name) + ".jpg")).convert("RGB")
    im = im.crop([round(k * im.height) for k in (left, top, right, bottom)]).resize(size, Image.LANCZOS)
    if turned:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(im, np.float32) / 255
    grey = a.mean(2, keepdims=True)
    a = (grey + (a - grey) * colour).clip(0, 1) ** dark * np.array(tone)
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(os.path.join(HERE, name + ".jpg"), quality=90)
