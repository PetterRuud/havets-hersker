"""Lays .shots/check_films_ny.gd's shots side by side: classic | ny | switched (a game started classic
and switched to ny), one row per shot, into .shots/films_ny/game_sheet.jpg, and prints how far each
switched shot is from the ny one (mean of 255 over the 640 x 480 picture), which should be near 0
but for what moves: the fire's smoke, the ships' sea and the cursor's hint.

    PYTHON -I tools/comfyui/films_ny/game_sheet.py
"""
import glob
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
GAME = os.path.join(ROOT, ".shots", "films_ny", "game")
LOOKS = ["classic", "ny", "switched"]
TILE = (480, 360)


def label(img, text):
    (w, h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
    cv2.rectangle(img, (0, 0), (w + 10, h + 10), (0, 0, 0), -1)
    cv2.putText(img, text, (5, h + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def main():
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(GAME, "ny", "*.png")))
    rows = []
    for name in names:
        tiles, pics = [], {}
        for look in LOOKS:
            path = os.path.join(GAME, look, name + ".png")
            img = cv2.imread(path) if os.path.exists(path) else None
            pics[look] = img
            tile = np.zeros((TILE[1], TILE[0], 3), np.uint8) if img is None else cv2.resize(img, TILE, interpolation=cv2.INTER_AREA)
            tiles.append(label(tile, "%s %s" % (name, look)))
        rows.append(np.hstack(tiles))
        if pics["ny"] is not None and pics["switched"] is not None:
            a = cv2.resize(pics["ny"], (640, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
            b = cv2.resize(pics["switched"], (640, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
            c = cv2.resize(pics["classic"], (640, 480), interpolation=cv2.INTER_AREA).astype(np.float32) if pics["classic"] is not None else a
            print("%-24s switched vs ny %5.2f   classic vs ny %5.2f" % (name, np.abs(a - b).mean(), np.abs(a - c).mean()))
    out = os.path.join(ROOT, ".shots", "films_ny", "game_sheet.jpg")
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print("SHEET", out)


if __name__ == "__main__":
    main()
