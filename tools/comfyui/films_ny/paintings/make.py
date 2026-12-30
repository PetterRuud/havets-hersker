"""The two paintings on the walls of the hall (promotion film 7, the end film's doors and audience): the same two the
original's hall has, cut from public-domain scans on Wikimedia Commons where the original cut them, darkened as its are.

    make.py fetch     the scans into scans/ (not in git)
    make.py           hall_a.jpg and hall_b.jpg

hall_a  Pietro Perugino, Christ Giving the Keys to St Peter (about 1482): "Entrega de las llaves a San Pedro (Perugino).jpg"
hall_b  Paolo Veronese, The Wedding at Cana (1563): "Paolo Veronese 008.jpg"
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
# The file, the width asked for, the part shown (left, right, of a height of 1), how dark, how much of its colour.
PICTURES = {
    "hall_a": ("Entrega de las llaves a San Pedro (Perugino).jpg", 1280, (0.425, 1.142), 1.5, 0.72),
    "hall_b": ("Paolo Veronese 008.jpg", 1600, (0.427, 1.148), 1.8, 0.85),
}

if sys.argv[1:] == ["fetch"]:
    os.makedirs(SCANS, exist_ok=True)
    for name, (file, width, *_) in PICTURES.items():
        url = "https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/%s&width=%d" % (urllib.parse.quote(file), width)
        answer = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "picture-search/1.0"}), timeout=120)
        with open(os.path.join(SCANS, name + ".jpg"), "wb") as f:
            f.write(answer.read())
        time.sleep(5)
    sys.exit()

for name, (_, _, (left, right), dark, colour) in PICTURES.items():
    im = Image.open(os.path.join(SCANS, name + ".jpg")).convert("RGB")
    im = im.crop((round(left * im.height), 0, round(right * im.height), im.height)).resize((600, 840), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    grey = a.mean(2, keepdims=True)
    a = (grey + (a - grey) * colour).clip(0, 1) ** dark * np.array([1.0, 0.95, 0.86])
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(os.path.join(HERE, name + ".jpg"), quality=90)
