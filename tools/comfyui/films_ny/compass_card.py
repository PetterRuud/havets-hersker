"""The card of the intro's compass (intro_compass.py), drawn after the original's: a disc with a ship engraved on it inside three
double rings, a lily for north, seven pointed winds filled with scrolls and marked with their letters, eight plain ones between
them, the thirty-two points, and a scale of degrees. Everything is drawn here with curves; nothing is taken from the original's
picture but where its rings and points lie (notes/ghidra/films.md, "INTRO").

    python3 -I tools/comfyui/films_ny/compass_card.py OUT.png [SIZE]

A unit is the disc's radius; the card is EDGE of them out, north up. The ink is black on white: its colour is the material's.
"""
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

EDGE = 2.885
FONT = "/System/Library/Fonts/Supplemental/Baskerville.ttc"
WINDS = {45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}


def bezier(points, n=24):
    """A run of cubic curves: a point, then two handles and a point for each."""
    out = [points[0]]
    for i in range(0, len(points) - 3, 3):
        a, b, c, d = (np.array(p, float) for p in points[i:i + 4])
        for k in range(1, n + 1):
            t = k / n
            out.append(tuple((1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d))
    return out


class Card:
    def __init__(self, size):
        self.n = size * 2
        self.im = Image.new("L", (self.n, self.n), 255)
        self.d = ImageDraw.Draw(self.im)
        self.k = self.n / 2 / EDGE

    def at(self, p, turn=0.0):
        a = math.radians(turn)
        x, y = p[0] * math.cos(a) + p[1] * math.sin(a), -p[0] * math.sin(a) + p[1] * math.cos(a)
        return self.n / 2 + x * self.k, self.n / 2 - y * self.k

    def fill(self, points, turn=0.0, ink=0):
        self.d.polygon([self.at(p, turn) for p in points], fill=ink)

    def line(self, points, wide, turn=0.0, ink=0):
        """wide is a number, or a function of the share of the way."""
        n = len(points)
        for i in range(n - 1):
            w = (wide(i / max(1, n - 1)) if callable(wide) else wide) * self.k
            a, b = self.at(points[i], turn), self.at(points[i + 1], turn)
            self.d.line([a, b], fill=ink, width=max(1, round(w)))
            self.d.ellipse([a[0] - w / 2, a[1] - w / 2, a[0] + w / 2, a[1] + w / 2], fill=ink)

    def ring(self, r, wide, ink=0):
        c, a, b = self.n / 2, (r + wide / 2) * self.k, (r - wide / 2) * self.k
        self.d.ellipse([c - a, c - a, c + a, c + a], outline=ink, width=max(1, round(a - b)))

    def disc(self, r, ink=255):
        c, a = self.n / 2, r * self.k
        self.d.ellipse([c - a, c - a, c + a, c + a], fill=ink)

    def text(self, words, p, turn, high):
        f = ImageFont.truetype(FONT, round(high * self.k * 1.45), index=0)
        w = round(f.getlength(words)) + 20
        t = Image.new("L", (w, round(high * self.k * 2)), 0)
        ImageDraw.Draw(t).text((w / 2, t.height / 2), words, font=f, fill=255, anchor="mm")
        t = t.rotate(-turn, expand=True, resample=Image.BICUBIC)
        x, y = self.at(p, turn)
        self.im.paste(0, (round(x - t.width / 2), round(y - t.height / 2)), t)


def curl(x, y, r, start, turns, way=1, n=60, shrink=0.12):
    """A scroll that winds inwards from its edge."""
    return [(x + r * (1 - (1 - shrink) * t) * math.cos(math.radians(start) + way * math.tau * turns * t), y + r * (1 - (1 - shrink) * t) * math.sin(math.radians(start) + way * math.tau * turns * t)) for t in (i / n for i in range(n + 1))]


def scrolls(card, turn, rnd):
    """The filling of a wind's point: a stem that winds up it with a scroll and leaves at every bend."""
    y, side, k = 1.12, rnd.choice((-1, 1)), 0
    while y < 1.78:
        half = 0.215 * (2.02 - y) / 1.02
        r = half * 0.50
        c = (side * half * 0.34, y + r)
        card.line(curl(c[0], c[1], r, 270 if side > 0 else 270, 1.45, side), lambda t: 0.020 * (1 - 0.55 * t) * (half / 0.2) ** 0.5, turn)
        for a in (20, 75, 130, 185, 240):
            q = math.radians(a if side > 0 else 180 - a)
            tip = (c[0] + math.cos(q) * r * 1.42, c[1] + math.sin(q) * r * 1.42)
            foot = [(c[0] + math.cos(q + s) * r * 0.98, c[1] + math.sin(q + s) * r * 0.98) for s in (-0.22, 0.30)]
            if abs(tip[0]) < half * 0.92:
                card.fill([foot[0], ((foot[0][0] + tip[0]) / 2 + 0.01 * side, (foot[0][1] + tip[1]) / 2), tip, foot[1]], turn)
        card.d.ellipse([v + s * 0.022 * card.k * (half / 0.2) for s in (-1, 1) for v in card.at(c, turn)], fill=0)
        y += r * 1.72
        side, k = -side, k + 1


def wind(card, turn, letter, rnd):
    """One of the seven great points: a dark edge, two fine lines within it, scrolls between."""
    tip = 2.06
    card.fill([(-0.275, 0.94), (0, tip), (0.275, 0.94)], turn)
    card.fill([(-0.222, 0.94), (0, tip - 0.16), (0.222, 0.94)], turn, 255)
    card.line([(-0.198, 0.94), (0, tip - 0.25), (0.198, 0.94)], 0.011, turn)
    scrolls(card, turn, rnd)
    card.line([(0.18 * math.cos(math.radians(a)), 1.0 + 0.10 * math.sin(math.radians(a)) + 0.02) for a in range(0, 181, 12)], 0.014, turn)
    card.text(letter, (0, 2.235), turn, 0.17 if len(letter) == 1 else 0.13)


def between(card, turn):
    """The plain point between two winds: a knob, a waist and a long blade."""
    half = bezier([(0.0, 0.96), (0.09, 1.0), (0.082, 1.10), (0.040, 1.12), (0.070, 1.17), (0.060, 1.24), (0.050, 1.32), (0.034, 1.60), (0.014, 1.95), (0.0, 2.30)])
    card.fill([(-x, y) for x, y in half] + half[::-1], turn)


def lily(card):
    """North."""
    def both(points, ink=0):
        for s in (-1, 1):
            card.fill([(s * x, y) for x, y in points], 0, ink)
    # The middle leaf.
    leaf = bezier([(0.0, 2.22), (0.05, 2.05), (0.21, 1.90), (0.20, 1.74), (0.19, 1.60), (0.07, 1.52), (0.055, 1.38), (0.05, 1.36), (0.02, 1.36), (0.0, 1.36)])
    both(leaf)
    vein = bezier([(0.0, 2.02), (0.03, 1.93), (0.10, 1.86), (0.095, 1.74), (0.09, 1.64), (0.03, 1.56), (0.012, 1.42), (0.01, 1.41), (0.005, 1.41), (0.0, 1.41)])
    both(vein, 255)
    both(bezier([(0.0, 1.92), (0.025, 1.85), (0.045, 1.80), (0.042, 1.72), (0.04, 1.64), (0.01, 1.58), (0.0, 1.46)]))
    # The two that bend outwards and curl.
    both(bezier([(0.05, 1.37), (0.11, 1.55), (0.20, 1.72), (0.37, 1.76), (0.55, 1.80), (0.66, 1.66), (0.64, 1.52), (0.62, 1.39), (0.47, 1.33), (0.40, 1.42),
                 (0.36, 1.48), (0.40, 1.56), (0.47, 1.545), (0.44, 1.50), (0.45, 1.455), (0.50, 1.46), (0.56, 1.47), (0.57, 1.57), (0.52, 1.615), (0.44, 1.68), (0.31, 1.63), (0.24, 1.52), (0.18, 1.43), (0.14, 1.38), (0.11, 1.345)]))
    both(bezier([(0.135, 1.42), (0.18, 1.52), (0.24, 1.63), (0.35, 1.68), (0.27, 1.67), (0.19, 1.58), (0.135, 1.42)]), 255)
    # The band, and the foot.
    card.fill([(-0.165, 1.375), (0.165, 1.375), (0.165, 1.285), (-0.165, 1.285)])
    card.fill([(-0.140, 1.352), (0.140, 1.352), (0.140, 1.308), (-0.140, 1.308)], 0, 255)
    both(bezier([(0.0, 1.285), (0.05, 1.285), (0.05, 1.20), (0.045, 1.14), (0.04, 1.08), (0.02, 1.03), (0.0, 0.98)]))
    both(bezier([(0.05, 1.285), (0.10, 1.22), (0.17, 1.16), (0.26, 1.18), (0.33, 1.20), (0.34, 1.10), (0.27, 1.08), (0.235, 1.07), (0.22, 1.10), (0.235, 1.125), (0.18, 1.115), (0.09, 1.13), (0.05, 1.20)]))


def ship(card, rnd):
    """The engraving: a ship before the wind on a long sea, clouds over her, hatched as with a burin."""
    big = card.k
    r = 0.70
    hull = bezier([(-0.42, -0.11), (-0.40, -0.20), (-0.36, -0.29), (-0.28, -0.31), (-0.05, -0.33), (0.16, -0.33), (0.27, -0.30), (0.33, -0.26), (0.37, -0.20), (0.44, -0.13),
                   (0.36, -0.14), (0.30, -0.16), (0.27, -0.19), (0.10, -0.215), (-0.10, -0.215), (-0.24, -0.19), (-0.28, -0.16), (-0.34, -0.12), (-0.42, -0.11)])

    def inside(x, y):
        return x * x + y * y < r * r
    # The sky in level strokes, broken where the clouds are.
    for i in range(46):
        y = 0.68 - i * 0.021
        x = -0.72
        while x < 0.72:
            long = rnd.uniform(0.05, 0.22)
            cloud = math.sin(3.1 * x + 7 * y) + math.sin(6.3 * x - 9 * y + 1.0) + 0.6 * math.sin(13 * x + 4 * y)
            if cloud < 0.35 and inside(x, y) and inside(x + long, y):
                card.line([(x + long * t / 4, y + 0.004 * math.sin(20 * (x + long * t / 4))) for t in range(5)], lambda t: 0.0085 * math.sin(math.pi * min(1, max(0, t + 0.12))) + 0.002)
            x += long + 0.02
    # The sea in waves.
    for i in range(19):
        y = -0.255 - i * 0.026
        x = -0.72
        while x < 0.72:
            long = 0.13
            if inside(x, y) and inside(x + long, y):
                card.line([(x + long * t / 8, y + 0.020 * abs(math.sin(math.pi * t / 8)) ** 1.4) for t in range(9)], lambda t, i=i: 0.006 + 0.010 * t * (0.6 + 0.02 * i))
            x += long + rnd.uniform(-0.01, 0.015)
    card.fill(hull)
    for y0, y1 in ((-0.232, -0.242), (-0.268, -0.276)):
        card.line([(-0.33 + 0.60 * t / 12, y0 + (y1 - y0) * t / 12 + 0.02 * (2 * t / 12 - 1) ** 2) for t in range(13)], 0.007, ink=255)
    for i in range(9):
        card.d.rectangle([*card.at((-0.27 + 0.058 * i, -0.243)), *card.at((-0.248 + 0.058 * i, -0.262))], fill=255)
    # Masts, yards and sails.
    for x, top in ((-0.27, 0.36), (-0.03, 0.54), (0.20, 0.43)):
        card.line([(x, -0.2), (x, top)], 0.014)
        card.line([(x, top), (x - 0.10, top - 0.012), (x - 0.13, top - 0.035)], 0.018)
        for lo, hi, half in ((-0.13, 0.08, 0.125), (0.10, 0.27, 0.10), (0.285, 0.40, 0.07)):
            s = (top + 0.2) / 0.74
            lo, hi, half = (lo + 0.13) * s - 0.13, (hi + 0.13) * s - 0.13, half * s
            sail = bezier([(x - half * 0.86, hi), (x - half * 0.6, (lo + hi) / 2), (x - half * 1.0, lo + 0.02), (x - half, lo), (x - half * 0.3, lo + 0.035), (x + half * 0.5, lo + 0.035), (x + half * 1.14, lo),
                           (x + half * 1.30, (lo + hi) / 2), (x + half * 1.05, hi - 0.03), (x + half * 0.86, hi)])
            card.fill(sail, ink=255)
            card.line(sail + sail[:1], 0.0075)
            for j in range(11):
                u = j / 11
                xs = x - half * 0.85 + half * 1.9 * u
                card.line([(xs + 0.022 * math.sin(math.pi * t / 6), hi - 0.012 - (hi - lo - 0.05) * t / 6 * (1 - 0.55 * u)) for t in range(7)], lambda t: 0.007 * (1 - t) + 0.001)
            card.line([(x - half * 1.02, hi), (x + half * 1.02, hi)], 0.013)
    card.line([(0.37, -0.15), (0.60, 0.00)], 0.012)
    for tip, foot in (((0.20, 0.33), (0.58, -0.01)), ((0.20, 0.16), (0.50, -0.06))):
        s = bezier([tip, (0.30, 0.18), (0.38, 0.05), foot, (0.46, -0.05), (0.38, -0.08), (0.30, -0.09), (0.31, 0.03), (0.27, 0.13), tip])
        card.fill(s, ink=255)
        card.line(s, 0.007)
    for a, b in (((-0.03, 0.5), (0.20, 0.1)), ((-0.27, 0.33), (-0.03, 0.05)), ((-0.27, 0.33), (-0.40, -0.12)), ((0.2, 0.4), (0.6, 0.0))):
        card.line([a, b], 0.004)
    assert big


def leaves(card):
    """A wreath round the engraving, white on black."""
    for r, ink in ((0.80, 0), (0.70, 0)):
        card.ring(r, 0.012, ink)
    n = 44
    for i in range(n):
        a = 360 / n * i
        card.fill(bezier([(0, 0.712), (0.05, 0.725), (0.07, 0.76), (0.035, 0.792), (0.0, 0.775), (-0.02, 0.75), (0, 0.712)], 8), a)
        card.line([(0.004, 0.722), (0.030, 0.775)], 0.006, a, 255)


def draw(size=4096):
    rnd = random.Random(1602)
    card = Card(size)
    # The thirty-two points, under the rest.
    for i in range(64):
        a = 360 / 64 * i
        if i % 4 == 2:
            card.fill([(-0.030, 1.50), (0, 2.34), (0.030, 1.50), (0, 1.44)], a)
        elif i % 2 and i not in (1, 63):
            card.fill([(-0.017, 2.0), (0, 2.38), (0.017, 2.0)], a)
    for r, w in ((1.93, 0.011), (1.975, 0.011)):
        card.ring(r, w)
    for a in range(8):
        between(card, 22.5 + 45 * a)
    for a, letter in WINDS.items():
        wind(card, a, letter, rnd)
    # Room for the lily.
    for s in (-1, 1):
        card.fill([(0, 0.95), (s * 0.36, 0.95), (s * 0.70, 1.40), (s * 0.68, 1.80), (0, 2.30)], 0, 255)
    lily(card)
    for r, w in ((2.47, 0.012), (2.515, 0.022), (2.60, 0.008), (2.835, 0.010)):
        card.ring(r, w)
    for i in range(360):
        long = 0.09 if i % 10 == 0 else (0.065 if i % 5 == 0 else 0.042)
        card.line([(0, 2.835), (0, 2.835 - long)], 0.011 if i % 5 == 0 else 0.007, i)
    for i in range(36):
        d = i * 10
        q = min(d % 180, 180 - d % 180)
        card.text(str(q), (0, 2.675), d, 0.075)
    # The disc and its rings.
    card.disc(1.0)
    leaves(card)
    ship(card, rnd)
    for r, w in ((1.0, 0.020), (0.965, 0.009), (0.915, 0.009), (0.89, 0.014), (0.84, 0.009)):
        card.ring(r, w)
    return card.im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    draw(int(sys.argv[2]) if len(sys.argv) > 2 else 4096).save(sys.argv[1])
