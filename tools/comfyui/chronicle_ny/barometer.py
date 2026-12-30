"""The Chronik's picture 1 (of September 1549), drawn in code: a dictionary's figure of a mercury barometer beside an
aneroid one's dial and works. Every part stands where the original's stands, in the pixels of its 98 x 97."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FINE = 32  # drawn at this many times the original's pixels, and made smaller
INK, BROWN, TAN, PALE, PAPER = (24, 15, 8), (104, 68, 30), (176, 134, 74), (226, 200, 150), (249, 249, 246)
FONT = "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"


class Pen:
    def __init__(self) -> None:
        self.image = Image.new("RGB", (98 * FINE, 97 * FINE), PAPER)
        self.draw = ImageDraw.Draw(self.image)

    def at(self, points: list) -> list:
        return [(x * FINE, y * FINE) for x, y in points]

    def line(self, points: list, wide: float = 0.34, ink: tuple = INK) -> None:
        p = self.at(points)
        self.draw.line(p, fill=ink, width=max(1, round(wide * FINE)), joint="curve")
        r = wide * FINE / 2
        for x, y in (p[0], p[-1]):
            self.draw.ellipse((x - r, y - r, x + r, y + r), fill=ink)

    def shape(self, points: list, fill: tuple | None = None, wide: float = 0.34, ink: tuple = INK) -> None:
        if fill:
            self.draw.polygon(self.at(points), fill=fill)
        if wide:
            self.line([*points, points[0]], wide, ink)

    def box(self, x: float, y: float, to_x: float, to_y: float, fill: tuple | None = None, wide: float = 0.34, ink: tuple = INK) -> None:
        self.shape([(x, y), (to_x, y), (to_x, to_y), (x, to_y)], fill, wide, ink)

    def round(self, x: float, y: float, rx: float, ry: float, fill: tuple | None = None, wide: float = 0.34, ink: tuple = INK) -> None:
        self.shape(arc(x, y, rx, ry, 0, 360), fill, wide, ink)

    def shade(self, x: float, y: float, to_x: float, to_y: float, step: float = 0.55, wide: float = 0.16, ink: tuple = BROWN) -> None:
        """Upright lines as an engraver shades a round thing, closer towards its right side."""
        at, gap = to_x, step * 0.6
        while at > x:
            self.line([(at, y), (at, to_y)], wide, ink)
            at -= gap
            gap *= 1.22

    def words(self, x: float, y: float, said: str, high: float = 3.5, anchor: str = "ls") -> None:
        self.draw.text((x * FINE, y * FINE), said, fill=INK, font=ImageFont.truetype(FONT, round(high * FINE)), anchor=anchor)


def arc(x: float, y: float, rx: float, ry: float, start: float, end: float) -> list:
    return [(x + rx * math.cos(math.radians(a)), y + ry * math.sin(math.radians(a))) for a in np.linspace(start, end, 90)]


def mercury(pen: Pen) -> None:
    # The ring it hangs by, its cap, and the brass tube with the slot the column shows in.
    pen.round(22.7, 3.4, 1.5, 1.5, None, 0.5)
    pen.box(20.6, 4.9, 24.8, 6.6, TAN)
    pen.shape([(19.2, 7.9), (20.4, 6.6), (25.2, 6.6), (26.4, 7.9)], PALE)
    pen.box(19.2, 7.9, 26.4, 46.4, PALE)
    pen.shade(24.6, 8.3, 26.2, 46.0, 0.5)
    pen.shade(19.3, 8.3, 20.1, 46.0, 0.6)
    pen.box(21.2, 11.0, 25.0, 34.6, PAPER)
    pen.box(23.2, 11.0, 24.8, 34.6, INK, 0.1)
    pen.line([(23.6, 18.4), (23.6, 34.2)], 0.22, TAN)
    for i in range(44):
        y = 11.6 + i * 0.52
        pen.line([(21.3, y), (22.5 if i % 5 == 0 else 21.9, y)], 0.14)
    pen.box(21.1, 17.4, 25.1, 19.6, None, 0.3)
    pen.line([(14.2, 18.4), (22.8, 18.4)], 0.5)
    # The vernier's knob, the ferrule and the neck.
    pen.line([(19.2, 36.0), (26.4, 36.0)])
    pen.box(22.6, 38.6, 24.8, 44.0, BROWN)
    pen.round(26.9, 41.8, 1.7, 2.5, TAN)
    for i in range(6):
        pen.line([(25.6 + i * 0.5, 40.0 + abs(i - 2.5) * 0.25), (25.6 + i * 0.5, 43.6 - abs(i - 2.5) * 0.25)], 0.14)
    pen.shape([(19.2, 46.4), (26.4, 46.4), (24.2, 48.6), (21.4, 48.6)], TAN)
    pen.box(21.5, 48.6, 24.1, 50.6, BROWN)
    pen.round(22.8, 51.7, 1.4, 1.1, TAN)
    # The cistern: the glass, the flanges with their bolts, the mercury with the ivory point on it.
    pen.line([(19.4, 62.4), (19.4, 56.4), *arc(22.9, 55.6, 3.5, 2.9, 180, 360), (26.4, 56.4), (26.4, 62.4)], 0.36)
    pen.line([(19.4, 57.4), (26.4, 57.4)], 0.22)
    pen.line([(20.4, 58.2), (20.4, 61.8)], 0.18, BROWN)
    pen.shade(25.0, 57.6, 26.2, 62.2, 0.5)
    pen.box(16.4, 62.4, 29.6, 64.4, TAN)
    for x in (17.6, 28.4):
        pen.box(x - 0.8, 61.4, x + 0.8, 62.4, INK, 0.1)
        pen.line([(x, 64.4), (x, 69.6)], 0.36)
    pen.box(18.9, 64.4, 27.1, 69.6, PAPER)
    pen.shape([(18.9, 67.0), (21.0, 66.7), (24.6, 66.8), (27.1, 66.6), (27.1, 69.6), (18.9, 69.6)], BROWN, 0.24)
    pen.shape([(22.4, 64.4), (23.4, 64.4), (22.9, 66.8)], PAPER, 0.2)
    pen.shade(24.4, 66.8, 27.0, 69.5, 0.5, 0.2, INK)
    pen.box(15.8, 69.6, 30.2, 71.6, TAN)
    pen.line([(15.8, 70.7), (30.2, 70.7)], 0.16)
    # The leather bag in its case, and the screw that lifts it.
    pen.box(18.4, 71.6, 27.6, 81.0, PAPER, 0.28, BROWN)
    pen.line([(19.8, 71.8), (20.4, 75.6), (21.8, 78.6), (24.2, 78.6), (25.6, 75.6), (26.2, 71.8)], 0.28)
    for x in (21.0, 22.2, 23.0, 23.8, 25.0):
        pen.line([(x, 72.0), (22.9 + (x - 22.9) * 0.55, 78.2)], 0.14, BROWN)
    pen.box(16.9, 81.0, 29.0, 82.2, TAN)
    pen.box(21.7, 82.2, 24.1, 91.6, PALE)
    for i in range(13):
        pen.line([(21.5, 82.9 + i * 0.68), (24.3, 82.5 + i * 0.68)], 0.18)
    pen.shape([(20.6, 91.6), (25.2, 91.6), (26.6, 93.2), (26.2, 94.8), (19.6, 94.8), (19.2, 93.2)], TAN)
    for i in range(9):
        pen.line([(20.0 + i * 0.72, 92.4), (20.0 + i * 0.72, 94.5)], 0.16)
    # What the figure says beside its parts; the words lead to them as the original's do.
    for y, said in ((14.0, "scale"), (17.6, "with"), (21.2, "vernier"), (31.8, "brass"), (39.0, "knob"), (42.6, "of same"),
                    (64.4, "ivory"), (67.6, "point"), (72.8, "mercury"), (87.2, "lifting"), (91.0, "screw")):
        pen.words(0.7, y, said)
    pen.line([(9.0, 63.6), (14.2, 63.6), (22.0, 66.0)], 0.18)
    pen.line([(12.4, 71.9), (14.6, 71.4), (19.6, 68.6)], 0.18)
    pen.line([(9.4, 90.2), (20.8, 90.2)], 0.18)


def aneroid(pen: Pen) -> None:
    # The dial, its rim dark on the side away from the light, cut by the picture's edge as the original's is.
    x, y = 62.8, 15.6
    pen.round(x + 0.9, y + 0.3, 16.4, 16.2, TAN, 0.3)
    pen.shape([*arc(x + 0.9, y + 0.3, 16.4, 16.2, -62, 4), *reversed(arc(x, y, 14.7, 14.7, -62, 4))], INK, 0.1)
    pen.round(x, y, 14.7, 14.7, PAPER, 0.4)
    pen.round(x, y, 13.7, 13.7, None, 0.16)
    pen.round(x, y, 11.7, 11.7, None, 0.16)
    for i in range(61):
        a = math.radians(125 + i * 290 / 60)
        r = 11.7 if i % 5 == 0 else 12.7
        pen.line([(x + r * math.cos(a), y + r * math.sin(a)), (x + 13.7 * math.cos(a), y + 13.7 * math.sin(a))], 0.26 if i % 5 == 0 else 0.13)
    for a, said in ((150, "28"), (205, "29"), (270, "30"), (335, "31")):
        a = math.radians(a)
        pen.words(x + 9.8 * math.cos(a), y + 9.8 * math.sin(a), said, 3.0, "mm")
    for tx, ty, said in ((56.9, 16.4, "rain"), (69.0, 16.4, "fair")):
        pen.words(tx, ty, said, 2.8, "mm")
    for i in range(7):  # the works seen through the open middle
        pen.round(x, y + 5.6, 0.6 + i * 0.42, 0.6 + i * 0.42, None, 0.12, BROWN)
    a = math.radians(-73)
    tip = (x + 11.2 * math.cos(a), y + 11.2 * math.sin(a))
    tail = (x - 4.4 * math.cos(a), y - 4.4 * math.sin(a))
    side = (-math.sin(a), math.cos(a))
    pen.shape([tip, (x + side[0] * 0.75, y + side[1] * 0.75), tail, (x - side[0] * 0.75, y - side[1] * 0.75)], INK, 0.1)
    pen.round(tail[0], tail[1], 0.9, 0.9, INK, 0.1)
    pen.round(x, y, 1.1, 1.1, TAN, 0.3)
    pen.words(51.0, 36.3, "aneroid barometer", 3.9, "ms")


def works(pen: Pen) -> None:
    # The case from its open side: the glass and the rim on the left, the wooden back on the right.
    pen.shape([(45.2, 42.4), (49.4, 39.4), (49.4, 83.4), (45.2, 80.6)], PALE)
    pen.shape([(44.2, 67.0), (45.2, 66.4), (45.2, 81.4), (44.2, 80.8)], BROWN)
    pen.line([(46.6, 41.6), (46.6, 81.4)], 0.2)
    pen.line([(47.9, 40.8), (47.9, 82.2)], 0.2)
    pen.box(49.4, 39.6, 77.6, 83.2, PAPER, 0.4)
    pen.box(49.4, 39.6, 77.6, 42.6, TAN, 0.36)
    pen.box(49.4, 80.2, 77.6, 83.2, TAN, 0.36)
    for y0 in (40.2, 80.8):
        for i in range(4):
            pen.line([(49.8, y0 + i * 0.6), (77.2, y0 + i * 0.6 + 0.1 * (i % 2))], 0.13, BROWN)
    pen.box(74.6, 38.4, 80.6, 43.2, BROWN, 0.4)
    pen.box(74.6, 79.6, 80.6, 84.8, BROWN, 0.4)
    pen.box(77.0, 43.2, 79.6, 79.6, PALE, 0.36)
    pen.shade(78.2, 43.4, 79.5, 79.4, 0.5)
    pen.box(49.4, 42.6, 51.0, 80.2, BROWN, 0.3)
    pen.box(52.6, 44.0, 54.0, 78.8, PALE, 0.3)  # the dial, on its edge
    pen.line([(51.0, 46.4), (52.6, 46.4)], 0.5)
    pen.line([(51.0, 77.0), (52.6, 77.0)], 0.5)
    # The hand's arbor with its hairspring, the chain, and the lever over all of it.
    pen.line([(54.0, 49.4), (63.4, 49.4)], 0.44)
    for i in range(5):
        pen.round(59.6, 49.4, 0.5 + i * 0.42, 1.0 + i * 0.72, None, 0.15)
    pen.box(56.4, 47.2, 57.4, 51.6, TAN, 0.24)
    for i in range(12):
        pen.round(63.6 + i * 0.86, 51.4, 0.44, 0.3, None, 0.18)
    pen.box(57.4, 52.8, 69.4, 54.0, BROWN, 0.26)
    pen.shape([(72.4, 49.6), (75.8, 49.6), (75.8, 55.0), (74.2, 56.6), (72.4, 55.0)], TAN, 0.34)
    pen.line([(69.4, 53.4), (72.4, 53.0)], 0.4)
    # The strong spring that holds the box open, bent under it, and the box with its waves.
    outer = [(63.6, 57.0), (65.8, 57.2), (66.0, 65.6), (67.8, 69.4), *arc(62.6, 71.0, 5.4, 5.6, 0, 170)]
    inner = [*reversed(arc(62.6, 71.0, 4.1, 4.2, 0, 170)), (66.5, 69.8), (64.6, 66.0), (64.4, 58.6), (63.6, 58.4)]
    pen.shape([*outer, *inner], TAN, 0.32)
    pen.box(57.6, 55.6, 59.4, 67.4, BROWN, 0.3)
    pen.line([(60.6, 58.0), (60.6, 63.6)], 0.4)
    pen.line([(62.2, 58.0), (62.2, 63.6)], 0.4)
    pen.box(56.6, 69.8, 64.6, 73.8, PALE, 0.4)
    for i in range(7):
        pen.line([(57.4 + i, 70.0), (57.9 + i, 71.8), (57.4 + i, 73.6)], 0.2)
    pen.box(56.0, 74.6, 58.6, 80.2, TAN, 0.3)
    # The post and the screw that sets it, against the back.
    pen.shape([(73.6, 56.6), (74.8, 56.6), (76.4, 61.0), (72.0, 61.0)], BROWN, 0.3)
    pen.box(71.0, 61.0, 77.0, 62.2, INK, 0.1)
    pen.box(75.2, 67.0, 76.4, 78.0, BROWN, 0.26)
    for i in range(14):
        pen.line([(75.1, 67.8 + i * 0.72), (76.5, 67.4 + i * 0.72)], 0.15, INK)
    pen.box(71.6, 73.8, 74.8, 74.8, TAN, 0.24)
    # Its words.
    for ty, said in ((52.4, "hair"), (56.0, "spring"), (62.6, "strong"), (66.2, "spring"), (71.8, "vacuum"), (75.4, "box"), (80.4, "screw"), (88.0, "case")):
        pen.words(97.4, ty, said, 3.5, "rs")
    pen.line([(90.6, 51.4), (82.0, 48.0), (61.8, 48.6)], 0.18)
    pen.line([(87.4, 61.6), (81.4, 61.8), (66.0, 63.4)], 0.18)
    pen.line([(85.8, 70.8), (81.4, 69.6), (64.6, 71.4)], 0.18)
    pen.line([(88.8, 79.4), (83.4, 76.6), (76.6, 76.2)], 0.18)
    pen.line([(90.0, 87.0), (86.4, 86.4), (80.4, 82.6)], 0.18)


def picture(times: int) -> np.ndarray:
    pen = Pen()
    mercury(pen)
    aneroid(pen)
    works(pen)
    return np.asarray(pen.image.resize((98 * times, 97 * times), Image.LANCZOS))[:, :, ::-1].copy()


if __name__ == "__main__":
    import sys

    Image.fromarray(picture(10)[:, :, ::-1]).save(sys.argv[1])
