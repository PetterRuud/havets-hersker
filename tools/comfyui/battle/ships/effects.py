"""The battle's small effects of "Grafikk: ny" (issue 13), grown in code at the places and times of the original's own frames:
the shot's splash and hit (splash, blast), the ram's spray and splinters (ram), the guns' puff (puff), the ball (ball), the
burning ship's smoke (smoke_0..5), the white flag (white_flag) and the rings on the water (fun_5). Drawn at eight times the original's pixels, kept at four.

    PYTHON -I effects.py [NAME ...]      # -> assets/battle/ny/x4/<name>.png

A cloud is a heap of puffs, each a ball of noise with its own heat, lit from the upper left as the ships are; spray is
drops on their way through the air, each drawn as the streak it leaves. The numbers in the tables are the original's: where
its jets stand up, where its fire is in which frame, how its flag swings (measured on 2026-12-29).
"""
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "assets", "battle", "ny", "x4"))
Z, KEEP = 8, 4


# --- Pictures ----------------------------------------------------------------------------------------

def blank(w, h):
    """Colour (RGB, times its cover) and cover."""
    return np.zeros((h * Z, w * Z, 4), np.float32)


def over(im, rgb, a):
    im[..., :3] = im[..., :3] * (1 - a[..., None]) + rgb * a[..., None]
    im[..., 3] = im[..., 3] * (1 - a) + a


def save(frames, name, rows=1):
    """The frames side by side, at KEEP times the original's pixels."""
    out = []
    for im in frames:
        h, w = im.shape[:2]
        out.append(cv2.resize(im, (w * KEEP // Z, h * KEEP // Z), interpolation=cv2.INTER_AREA))
    im = np.hstack(out)
    a = im[..., 3:]
    rgb = im[..., :3] / np.maximum(a, 1e-4)
    # The see-through pixels take their neighbours' colour, so smooth drawing pulls no dark fringe in.
    near, cover = cv2.GaussianBlur(im[..., :3], (0, 0), 3), cv2.GaussianBlur(im[..., 3], (0, 0), 3)[..., None]
    rgb = np.where(a > 0.004, rgb, near / np.maximum(cover, 1e-4))
    px = (np.clip(np.dstack([rgb[..., ::-1], a]), 0, 1) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(DEST, name + ".png"), px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(name, px.shape[1], "x", px.shape[0])


def fbm(seed, size=256, octaves=6, first=3, fall=0.55):
    """Noise around 0, about -1..1."""
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((size, size), np.float32), 1.0, 0.0
    for k in range(octaves):
        n = first * 2 ** k
        if n > size:
            break
        out += amp * cv2.resize(rng.normal(size=(n + 3, n + 3)).astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC)
        total += amp * amp
        amp *= fall
    return out / math.sqrt(total)


_noise = {}


def noise(k):
    if k not in _noise:
        _noise[k] = (fbm(100 + k), fbm(500 + k, first=5))
    return _noise[k]


# --- Clouds ------------------------------------------------------------------------------------------

HOT = np.array([(255, 244, 150), (255, 216, 44), (255, 158, 22), (222, 82, 16), (110, 34, 16)], np.float32) / 255
LIGHT = np.array((-0.5, -0.62, 0.6), np.float32) / math.sqrt(0.5 ** 2 + 0.62 ** 2 + 0.6 ** 2)


def puff(im, x, y, r, k, dens=1.0, heat=0.0, grey=(0.62, 0.61, 0.6), dark=(0.2, 0.19, 0.19), rough=0.5, soft=0.35, turn=0.0):
    """One ball of smoke or fire, r of the original's pixels large, at (x, y). heat 1 is white-hot, under 0.15 only smoke."""
    if r <= 0.05 or dens <= 0.01:
        return
    h, w = im.shape[:2]
    reach = r * 1.7
    x0, x1 = max(0, int((x - reach) * Z)), min(w, int((x + reach) * Z) + 1)
    y0, y1 = max(0, int((y - reach) * Z)), min(h, int((y + reach) * Z) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    gx, gy = np.meshgrid((np.arange(x0, x1) + 0.5) / Z, (np.arange(y0, y1) + 0.5) / Z)
    u, v = ((gx - x) / r).astype(np.float32), ((gy - y) / r).astype(np.float32)
    c, s = math.cos(turn), math.sin(turn)
    p, q = u * c - v * s, u * s + v * c
    big, small = noise(k % 40)
    at = lambda n: cv2.remap(n, (p / 3.6 + 0.5) * 255, (q / 3.6 + 0.5) * 255, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)  # noqa: E731
    n1, n2 = at(big), at(small)
    rr = np.hypot(u, v)
    d = 1.0 - rr + rough * 0.5 * n1 + rough * 0.18 * n2
    a = np.clip(d / soft, 0, 1)
    a = a * a * (3 - 2 * a) * dens
    height = np.sqrt(np.clip(1.15 - rr * rr, 0, None)) + 0.34 * n1 + 0.12 * n2
    height = cv2.GaussianBlur(height, (0, 0), max(0.6, r * Z * (0.045 if heat > 0.3 else 0.085)))
    dx, dy = np.gradient(height, axis=1) * r * Z, np.gradient(height, axis=0) * r * Z
    lit = (-dx * LIGHT[0] - dy * LIGHT[1] + LIGHT[2]) / np.sqrt(1 + dx * dx + dy * dy)
    lit = np.clip(0.5 + 0.62 * lit, 0, 1)[..., None]
    rgb = np.array(dark, np.float32) * (1 - lit) + np.array(grey, np.float32) * lit
    if heat > 0.02:
        t = np.clip(heat * (0.75 + 0.45 * d + 0.4 * n1), 0, 1.15)
        g = np.clip((1.15 - t) / 1.15 * 4.6, 0, 3.999)
        i = g.astype(int)
        f = (g - i)[..., None]
        fire = HOT[i] * (1 - f) + HOT[np.minimum(i + 1, 4)] * f
        m = np.clip((t - 0.16) / 0.22, 0, 1)[..., None]
        rgb = rgb * (1 - m) + fire * m
    over(im[y0:y1, x0:x1], np.clip(rgb, 0, 1), a)


# --- Spray -------------------------------------------------------------------------------------------

def streaks(im, drops, rgb=(0.95, 0.98, 1.0)):
    """drops: (x, y, the place it was at just before, how thick, how white)."""
    h, w = im.shape[:2]
    layer = np.zeros((h, w), np.float32)
    for x, y, px, py, thick, a in drops:
        if a <= 0.02:
            continue
        one = np.zeros((h, w), np.uint8) if thick > 1.2 else None
        p, q = (int(x * Z * 16), int(y * Z * 16)), (int(px * Z * 16), int(py * Z * 16))
        x0, x1 = int(max(0, min(x, px) * Z - 12)), int(min(w, max(x, px) * Z + 12))
        y0, y1 = int(max(0, min(y, py) * Z - 12)), int(min(h, max(y, py) * Z + 12))
        if x1 <= x0 or y1 <= y0:
            continue
        one = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.line(one, (p[0] - x0 * 16, p[1] - y0 * 16), (q[0] - x0 * 16, q[1] - y0 * 16), 255, max(1, int(round(thick * Z))), cv2.LINE_AA, 4)
        part = layer[y0:y1, x0:x1]
        np.maximum(part, one.astype(np.float32) / 255 * a, out=part)
    over(im, np.array(rgb, np.float32), np.clip(cv2.GaussianBlur(layer, (0, 0), 0.7), 0, 1))


def ring(im, x, y, r, a, k, wide=0.7):
    """White water spreading on the sea, seen from 55 degrees up."""
    h, w = im.shape[:2]
    gx, gy = np.meshgrid((np.arange(w) + 0.5) / Z, (np.arange(h) + 0.5) / Z)
    u, v = gx - x, (gy - y) / 0.6
    n = cv2.remap(noise(k)[1], ((u / 40 + 0.5) * 255).astype(np.float32), ((v / 40 + 0.5) * 255).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    d = np.hypot(u, v) - r * (1 + 0.16 * n)
    over(im, np.array((0.8, 0.88, 0.96), np.float32), np.exp(-(d / wide) ** 2) * np.clip(0.55 + 0.5 * n, 0, 1) * a)


# Where the original's five jets stand up: x, the water under them, the frame they first show, how high they go.
JETS = ((27.4, 38.5, 0, 7.5), (17.8, 35.0, 1, 11.0), (22.4, 41.0, 3, 7.5), (32.4, 38.8, 3, 9.5), (15.2, 37.0, 3, 7.0))


def splash():
    frames = []
    for f in range(10):
        im = blank(60, 56)
        for j, (x, y, first, high) in enumerate(JETS):
            t = f - first + 0.55
            if t <= 0:
                continue
            rng = np.random.default_rng(10 + j)
            life = 5.0
            ring(im, x, y, 0.8 + 0.75 * t, 0.62 * max(0, 1 - t / 7), j)
            g = 2 * high / (2.1 ** 2)
            drops, mist = [], []
            for i in range(120):
                up, side = math.sqrt(rng.uniform(0.12, 1.0)), rng.normal(0, 1)
                vy, vx = g * 2.1 * up, side * 0.5 * (1.25 - up * 0.6)
                born, thick = rng.uniform(0, 1.5), rng.uniform(0.1, 0.34)
                s = t - born
                if s <= 0:
                    continue
                place = lambda q: (x + side * 0.35 + vx * q, y - vy * q + 0.5 * g * q * q)  # noqa: E731, B023
                if place(s)[1] > y + 0.4:
                    continue
                fade = max(0.0, 1 - s / life) ** 0.6
                drops.append((*place(s), *place(max(0, s - 0.38)), thick * (1 - 0.3 * s / life), fade * rng.uniform(0.55, 1.0)))
                if i < 9:
                    mist.append((*place(s), 0.8 + 0.5 * s, 0.34 * fade, i))
            for mx, my, r, a, i in mist:
                puff(im, mx, my, r, 7 * j + i, a, 0, (0.93, 0.96, 1.0), (0.66, 0.76, 0.92), 0.7, 0.8, i)
            streaks(im, drops)
        frames.append(im)
    save(frames, "splash")


# The hit's fires: x, y, the frame it goes off in, how many it lasts, how large it gets, how it drifts, how hot; then its smoke.
FIRES = ((26.0, 25.5, 0, 5.5, 5.4, (0.1, -0.5), 1.15), (26.5, 19.0, 1.4, 5.5, 4.2, (0.0, -0.85), 0.95), (33.5, 30.5, 1.2, 4.6, 4.0, (0.3, -0.35), 1.1),
         (23.5, 32.5, 2.0, 4.6, 3.0, (-0.35, 0.35), 0.95), (21.5, 20.5, 2.4, 4.0, 2.6, (-0.4, -0.25), 0.85), (27.5, 25.0, 3.0, 4.2, 4.6, (0.1, -0.1), 1.15),
         (35.0, 25.5, 2.6, 4.4, 3.2, (0.35, -0.1), 1.05), (33.0, 27.5, 4.5, 4.2, 3.6, (0.15, -0.25), 1.15), (40.0, 26.5, 4.6, 5.0, 3.4, (0.0, -0.35), 1.05),
         (38.0, 20.0, 7.0, 4.0, 3.2, (0.0, -0.5), 0.9))
SMOKES = ((27.0, 14.5, 1.5, 7.0, 4.0, (0.1, -0.25)), (24.0, 19.0, 3.5, 6.0, 3.6, (-0.25, -0.3)), (29.0, 18.0, 4.0, 6.0, 3.8, (0.35, -0.3)), (32.0, 22.0, 5.0, 7.0, 3.6, (0.4, -0.5)),
          (37.0, 17.5, 6.6, 8.2, 5.2, (0.12, -0.24)), (40.5, 18.5, 7.6, 7.0, 3.8, (0.0, -0.25)), (34.5, 24.0, 8.0, 6.4, 2.6, (-0.05, -0.05)), (33.5, 27.5, 8.4, 5.6, 1.8, (0, 0)))


def blast():
    frames = []
    for f in range(14):
        im = blank(60, 56)
        t = f + 0.35
        for i, (x, y, first, life, r, (vx, vy)) in enumerate(SMOKES):
            a = (t - first) / life
            if 0 < a < 1:
                s = t - first
                puff(im, x + vx * s, y + vy * s, r * (0.45 + 0.65 * a ** 0.6), 20 + i, 0.85 * min(1, a * 6) * (1 - a) ** 0.7, 0, (0.6, 0.59, 0.58), (0.17, 0.16, 0.16), 0.8, 0.5, 0.3 * a + i)
        for i, (x, y, first, life, r, (vx, vy), hot) in enumerate(FIRES):
            a = (t - first) / life
            if 0 < a < 1:
                s = t - first
                for part in range(3):
                    q = i * 5 + part * 2.1
                    ox, oy = math.cos(q) * r * 0.42 * (0.4 + a), math.sin(q) * r * 0.42 * (0.4 + a)
                    puff(im, x + ox + vx * s, y + oy + vy * s, r * (0.34 + 0.42 * min(1, a * 2.2)), 3 * i + part, min(1, (1 - a) * 2.6), 0.86 * hot * (1 - a ** 1.6) + 0.04,
                         (0.52, 0.5, 0.49), (0.12, 0.11, 0.11), 0.95, 0.3, 0.5 * a + q)
        # Bits of wood thrown out of it.
        rng = np.random.default_rng(5)
        for i in range(16):
            ang, v, up = rng.uniform(0, math.tau), rng.uniform(1.2, 3.4), rng.uniform(1.0, 3.4)
            s = t - 1.0
            if 0 < s < rng.uniform(4, 8):
                x, y = 28 + math.cos(ang) * v * s, 25 + math.sin(ang) * v * 0.55 * s - up * s + 0.32 * s * s
                turn, half = i + s * rng.uniform(0.6, 2.0), rng.uniform(0.3, 0.75)
                streaks(im, [(x + math.cos(turn) * half, y + math.sin(turn) * half * 0.8, x - math.cos(turn) * half, y - math.sin(turn) * half * 0.8, 0.22, 0.95)], (0.26, 0.15, 0.08))
        frames.append(im)
    save(frames, "blast")


# The ram's six pieces of wood: where they leave, how fast, how long they are, how they turn.
WOOD = ((35.5, 52.0, -0.25, -16.2, 2.2, 0.5), (32.5, 52.5, -2.1, -13.6, 1.4, -0.8), (36.5, 52.0, 2.35, -15.0, 2.5, 0.6), (37.0, 52.5, 2.7, -11.4, 1.5, 0.9), (34.0, 52.0, -1.2, -9.6, 1.6, 1.1),
        (35.5, 52.0, 0.7, -10.8, 1.9, -0.5))


def ram():
    frames = []
    for f in range(12):
        im = blank(78, 78)
        rng = np.random.default_rng(31)
        t = f + 0.15
        ring(im, 35, 54, 2 + 1.75 * t, 0.6 * max(0, 1 - t / 9.5), 3, 1.1)
        drops, mist = [], []
        for i in range(760):
            up, side, deep = rng.uniform(0.1, 1.0) ** 0.6, float(np.clip(rng.normal(0, 1), -2, 2)), float(np.clip(rng.normal(0, 1), -2, 2))
            born = rng.uniform(0, 4.0) * (1.25 - 0.6 * up)
            s = t - born
            g = 3.4
            vy, vx, vz = 15.4 * up, side * 1.35, deep * 0.85
            place = lambda q: (35 + side * 1.4 + vx * q, 52 + deep * 0.7 + vz * q - vy * q + 0.5 * g * q * q)  # noqa: E731, B023
            thick, strong = rng.uniform(0.12, 0.42), rng.uniform(0.35, 1.0)
            if s <= 0 or place(s)[1] > 54 + vz * s:
                continue
            fade = max(0.0, 1 - max(0.0, t - 5.8) / 3.8)
            drops.append((*place(s), *place(max(0, s - 0.22)), thick, strong * fade))
            if i % 14 == 0:
                mist.append((*place(s), 2.4 + 0.5 * s, 0.3 * fade, i))
        for mx, my, r, a, i in mist:
            puff(im, mx, my, r, i // 14, a, 0, (0.9, 0.94, 1.0), (0.58, 0.7, 0.9), 0.8, 0.9, i)
        streaks(im, drops[::2], (0.74, 0.82, 0.99))
        streaks(im, drops[1::2], (0.93, 0.96, 1.0))
        for x, y, vx, vy, long, spin in WOOD:
            s = t
            px, py = x + vx * s, y + vy * s + 0.5 * 3.45 * s * s
            if py > 56 + 0.8 * abs(vx) or f > 10:
                continue
            turn = 0.7 * spin * s + long
            dx, dy = math.cos(turn) * long, math.sin(turn) * long * 0.8
            streaks(im, [(px + dx, py + dy, px - dx, py - dy, 0.85, 1.0)], (0.2, 0.11, 0.05))
            streaks(im, [(px + dx * 0.94, py + dy * 0.94 - 0.14, px - dx * 0.94, py - dy * 0.94 - 0.14, 0.5, 1.0)], (0.62, 0.38, 0.18))
        frames.append(im)
    save(frames, "ram")


def muzzle():
    """The guns' puff: 7 frames of 9 x 9."""
    rng = np.random.default_rng(8)
    bits = [(rng.uniform(0, math.tau), rng.uniform(0.3, 1.0), rng.uniform(0.7, 1.15)) for _ in range(9)]
    frames = []
    for f in range(7):
        im = blank(9, 9)
        t = f / 6
        out, r, a = 0.2 + 2.9 * t ** 0.8, 0.75 + 1.05 * math.sin(math.pi * min(1, t * 1.15 + 0.08)) ** 0.8, min(1, 1.35 - 1.12 * t)
        for i, (ang, far, size) in enumerate(bits):
            tone = 0.98 - 0.26 * t
            puff(im, 4.4 + math.cos(ang) * far * out, 4.4 + math.sin(ang) * far * out, r * size * (0.8 if f == 0 else 1), i, a * 0.9, 0, (tone, tone, tone * 0.99), (0.6 - 0.12 * t,) * 3, 0.8, 0.55, t + i)
        frames.append(im)
    save(frames, "puff")


def ball():
    """A small iron ball, the same in its four frames as the original's."""
    im = blank(14, 14)
    gx, gy = np.meshgrid((np.arange(14 * Z) + 0.5) / Z, (np.arange(14 * Z) + 0.5) / Z)
    x, y, r = 6.2, 6.2, 1.72
    d = np.hypot(gx - x, gy - y)
    u, v = (gx - x) / r, (gy - y) / r
    z = np.sqrt(np.clip(1 - u * u - v * v, 0, None))
    lit = np.clip(u * LIGHT[0] + v * LIGHT[1] + z * LIGHT[2], 0, 1)
    shine = np.clip(u * -0.32 + v * -0.4 + z * 0.86, 0, 1) ** 26
    rgb = np.clip(0.05 + 0.3 * lit[..., None] * np.array((1.0, 1.0, 1.05)) + 0.62 * shine[..., None], 0, 1).astype(np.float32)
    over(im, rgb, np.clip((r - d) * Z + 0.5, 0, 1).astype(np.float32))
    save([im] * 4, "ball")


# The burning ship's smoke, two kinds of three strengths: how many puffs, how far the column goes (x, y), how large they
# get, how light it is, how large the fire is.
BURNS = ((7, 8.0, 8.5, 3.3, 0.58, 1.5), (11, 12.0, 13.0, 5.8, 0.56, 2.1), (15, 18.5, 20.0, 7.2, 0.64, 2.1),
         (7, 8.0, 9.0, 3.9, 0.66, 1.7), (11, 10.0, 12.0, 6.6, 0.72, 2.1), (15, 16.5, 19.0, 7.9, 0.76, 2.4))


def smoke():
    for n, (count, dx, dy, r, tone, fire) in enumerate(BURNS):
        frames = []
        rng = np.random.default_rng(60 + n)
        parts = [(i / count + rng.uniform(0, 0.3 / count), rng.normal(0, 1), rng.normal(0, 1), rng.uniform(0.8, 1.2)) for i in range(count)]
        for f in range(4):
            im = blank(30, 30)
            ages = sorted((((p + f / 4) % 1.0, i) for i, (p, *_) in enumerate(parts)), reverse=True)
            for a, i in ages:
                _, sx, sy, size = parts[i]
                wide = r * (0.32 + 0.78 * a ** 0.7) * size
                x = 4.0 + dx * a ** 1.15 + sx * 0.32 * r * a ** 0.6
                y = 25.5 - dy * a ** 0.85 + sy * 0.28 * r * a ** 0.6
                x, y = min(29.4 - wide, max(wide + 0.4, x)), max(wide + 0.6, y)
                dens = min(1.0, a * 9) * min(1.0, (1 - a) * 2.8) * 0.94
                light = tone * (0.74 + 0.36 * a)
                puff(im, x, y, wide, i + 9 * n % 31, dens, max(0.0, 0.42 - 2.6 * a), (light, light * 0.985, light * 0.97), (0.17 + 0.1 * a,) * 3, 0.72 if n < 3 else 0.5, 0.45, 0.8 * a + i)
            for i in range(7):
                a = (i / 7 + f / 4 + 0.13 * i) % 1.0
                q = math.sin(i * 2.4 + 1)
                size = fire * (0.55 + 0.35 * abs(q)) * (1 - 0.55 * a)
                puff(im, 3.6 + q * fire * 0.75, 26.3 - a * fire * 1.35, min(size, 28.8 - 26.0 + size * 0.3), 13 + i + f, 0.98 * min(1, (1 - a) * 2.5), 1.0 - 0.6 * a, (0.4, 0.38, 0.37), (0.1,) * 3, 0.9, 0.4, f + i)
            frames.append(im)
        save(frames, "smoke_%d" % n)


# The white flag's fifteen frames: the staff's head (its foot stays at (21.5, 36.3)), and how far the cloth reaches out.
STAFF = (34.7, 31.7, 27.7, 23.6, 19.3, 15.3, 11.3, 8.3, 11.3, 15.3, 19.3, 23.7, 27.7, 31.7, 34.7)
REACH = (-9, 12.5, 18, 19, 20, 20.5, 21, 18.5, 13.5, -10, -16.5, -18.5, -19, -19, -17.5)


def flag():
    frames = []
    for f in range(15):
        im = blank(55, 41)
        head = np.array((STAFF[f], 6.2 + 0.0165 * (STAFF[f] - 21.5) ** 2))
        foot = np.array((21.5, 36.4))
        down = (foot - head) / np.linalg.norm(foot - head)
        reach = REACH[f]
        # The cloth: a sheet from the staff's upper third, waves running out along it, shaded by how it turns.
        nu, nv, long, hoist = 72, 26, 20.0, 12.2
        fold = math.sqrt(max(0.0, 1 - min(1.0, abs(reach) / 21.5) ** 2))               # what it lacks in reach it has in folds
        grid = np.zeros((nv + 1, nu + 1, 2))
        depth = np.zeros((nv + 1, nu + 1))
        for i in range(nu + 1):
            u = i / nu
            w = math.tau * (0.95 * u - f / 5.0)
            for j in range(nv + 1):
                v = j / nv
                side = (0.5 + 1.5 * u) * math.sin(w + 0.5 * v)
                grid[j, i] = head + down * (0.5 + hoist * v * (1 - 0.06 * u)) + np.array((reach * u + 0.9 * fold * math.sin(w * 1.4 + v), 2.6 * u * u * (0.35 + fold) - 0.55 * side + 0.25 * math.sin(5 * u + f)))
                depth[j, i] = (1.0 + 2.4 * fold) * u ** 0.6 * math.cos(w + 0.5 * v)
        layer, tone = np.zeros(im.shape[:2], np.uint8), np.zeros(im.shape[:2], np.float32)
        lit = np.gradient(depth, axis=1) * nu / 21.0
        for i in range(nu):
            for j in range(nv):
                q = np.round(np.array([grid[j, i], grid[j, i + 1], grid[j + 1, i + 1], grid[j + 1, i]]) * Z * 16).astype(np.int32)
                cv2.fillConvexPoly(tone, q, float(np.clip(0.9 + 0.32 * lit[j, i] * (1 if reach > 0 else -1), 0.5, 1.0)), cv2.LINE_8, 4)
                cv2.fillConvexPoly(layer, q, 255, cv2.LINE_8, 4)
        tone = cv2.GaussianBlur(tone, (0, 0), 1.6) / np.maximum(cv2.GaussianBlur(layer.astype(np.float32) / 255, (0, 0), 1.6), 1e-3)
        weave = 1 - 0.03 * (cv2.resize(noise(2)[1], im.shape[1::-1]) > 0.4)
        t = np.clip(tone * weave, 0, 1)[..., None]
        rgb = np.array((0.56, 0.62, 0.72)) * (1 - t) / 0.5 * 0.5 + np.array((0.99, 0.99, 0.97)) * t
        cloth = (np.clip(rgb, 0, 1).astype(np.float32), cv2.GaussianBlur(layer.astype(np.float32) / 255, (0, 0), 0.6))
        over(im, *cloth)
        # The staff over it, round and turned, with a knob.
        gx, gy = np.meshgrid((np.arange(55 * Z) + 0.5) / Z, (np.arange(41 * Z) + 0.5) / Z)
        length = float(np.linalg.norm(foot - head))
        along, across = (gx - head[0]) * down[0] + (gy - head[1]) * down[1], (gx - head[0]) * down[1] - (gy - head[1]) * down[0]
        half = 0.62
        inside = np.clip((half - np.abs(across)) * Z + 0.5, 0, 1) * np.clip((along + 0.2) * Z, 0, 1) * np.clip((length - along) * Z, 0, 1)
        shade = np.clip(0.62 + 0.5 * across / half * (1 if down[1] > 0 else -1), 0.2, 1.1)
        grain = 1 + 0.13 * np.sin(along * 5.1 + 2 * np.sin(along * 1.3))
        over(im, np.clip(np.array((0.62, 0.4, 0.22)) * (shade * grain)[..., None], 0, 1).astype(np.float32), inside.astype(np.float32))
        d = np.hypot(gx - head[0], gy - head[1] + 0.2)
        shine = np.clip(1.05 - np.hypot(gx - head[0] + 0.3, gy - head[1] + 0.5) / 1.2, 0.25, 1)
        over(im, np.clip(np.array((0.8, 0.55, 0.3)) * shine[..., None], 0, 1).astype(np.float32), np.clip((0.95 - d) * Z + 0.5, 0, 1).astype(np.float32))
        frames.append(im)
    save(frames, "white_flag")


# The rings on the water: how far they reach in each frame.
RIPPLES = (5, 12, 15, 17, 19, 17.5, 18.5, 16, 14.5, 12.5, 6)


def ripples():
    """Rings 3.2 pixels apart running out round (24.5, 19): a dark side and a light one to each wave, and glints on the light."""
    frames = []
    gx, gy = np.meshgrid((np.arange(49 * Z) + 0.5) / Z, (np.arange(35 * Z) + 0.5) / Z)
    u, v = gx - 24.5, (gy - 19) / 0.82
    d, turn = np.hypot(u, v), np.arctan2(v, u)
    at = lambda n, k, q: cv2.remap(n, ((u / k + 0.5 + 0.13 * q) % 1.0 * 255).astype(np.float32), ((v / k + 0.5 + 0.07 * q) % 1.0 * 255).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)  # noqa: E731
    for f, reach in enumerate(RIPPLES):
        im = blank(49, 35)
        far = d + (0.12 * np.sin(2 * turn + 0.5 * f) + 0.1 * np.sin(7 * turn - 0.4 * f + 1) + 0.13 * at(noise(4)[1], 60, 0)) * np.clip(d / 11, 0, 1)
        wave = np.cos(math.tau * (far / 3.2 - f / 3.0))
        edge = np.clip((reach + 1.4 - far) / 3.0, 0, 1) * np.clip(1.15 - 0.45 * d / 19, 0, 1) * (1 if f < 8 else (0.85, 0.65, 0.45)[f - 8])
        light = 0.72 - 0.28 * (u * 0.6 + v * 0.8) / np.maximum(d, 1.0)             # the side towards the light is the brighter
        over(im, np.array((0.03, 0.2, 0.36), np.float32), (np.clip(-wave, 0, 1) ** 1.4 * edge * 0.2).astype(np.float32))
        over(im, np.array((0.36, 0.6, 0.7), np.float32), (np.clip(wave, 0, 1) ** 1.8 * edge * light * 0.62).astype(np.float32))
        glint = np.clip(wave - 0.55, 0, 1) / 0.45 * np.clip(at(noise(9)[1], 26, f) * 2.6 - 1.7, 0, 1)
        over(im, np.array((0.95, 0.98, 1.0), np.float32), (glint * edge).astype(np.float32))
        frames.append(im)
    save(frames, "fun_5")


MADE = {"splash": splash, "blast": blast, "ram": ram, "puff": muzzle, "ball": ball, "smoke": smoke, "white_flag": flag, "fun_5": ripples}

if __name__ == "__main__":
    for name in sys.argv[1:] or MADE:
        MADE[name]()
