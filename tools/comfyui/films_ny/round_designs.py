"""The twelve flags of the round screen as flat designs, for round_flags.py's cloth, drawn in code.

    PYTHON -I tools/comfyui/films_ny/round_designs.py OUT_DIR [sheet]

writes OUT_DIR/sanimN.png (1440 x 960); sheet also OUT_DIR/sheet.png with all twelve. The films by nation are the
original's: FUN_00096e10 plays SANIM1..5 by nation +0x3036 (England, France, Spain, Portugal, the pirates), 1.3's MAP.INI
gives the Baltic map SANIM1, 6, 7, 8 (England, Sweden, Denmark, the Hanse) and the nine made-up maps SANIM9..12
(Montague, Kreuzheim, Espinoza, vabbLargers), SANIM5 the pirates everywhere (notes/ghidra/screens.md, norwegian.md).

What is on each flag, where and in what colour, was read off the original's films laid flat: all twelve are one cloth
waving, so its shape could be solved for (README.md, "The round screen's flags") and every film unrolled to 720 x 480,
which is the measure of every place below. Colours are the unlit cloth's; round_flags.py lights them.
"""
import math
import os
import sys

import cv2
import numpy as np

W, H, SS = 720, 480, 4
WHITE, GREY_WHITE = (160, 160, 150), (146, 148, 147)
RED, GOLD, INK = (138, 13, 14), (150, 132, 19), (24, 18, 13)


class Cloth:
    """A flag being drawn, its places in 720 x 480."""

    def __init__(self, colour):
        self.p = np.empty((H * SS, W * SS, 3), np.float32)
        self.p[:] = colour

    def mask(self, shapes, soft=0.0):
        m = np.zeros(self.p.shape[:2], np.uint8)
        for s in shapes:
            cv2.fillPoly(m, [np.round(np.asarray(s, float) * SS * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        return cv2.GaussianBlur(m, (0, 0), soft * SS) if soft else m

    def lay(self, mask, colour):
        self.p += (np.asarray(colour, np.float32) - self.p) * mask[..., None]

    def fill(self, shape, colour, ink=None, thick=2.5):
        """A shape, with a line of ink round it."""
        if ink is not None:
            self.line(shape, ink, thick * 2, True)
        self.lay(self.mask([shape]), colour)

    def line(self, points, colour, thick, closed=False):
        m = np.zeros(self.p.shape[:2], np.uint8)
        cv2.polylines(m, [np.round(np.asarray(points, float) * SS * 16).astype(np.int32)], closed, 255, max(1, round(thick * SS)), cv2.LINE_AA, 4)
        self.lay(m.astype(np.float32) / 255, colour)

    def save(self, path):
        small = cv2.resize(self.p, (W * 2, H * 2), interpolation=cv2.INTER_AREA)
        cv2.imwrite(path, np.clip(small, 0, 255)[..., ::-1].astype(np.uint8))
        return small


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def curve(points, closed=True, steps=8):
    """A smooth line through points; one given twice in a row is a corner."""
    p = [np.asarray(q, float) for q in points]
    out, n = [], len(p)
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + k) % n] if closed else p[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2))
        if np.allclose(b, c):
            continue
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out if closed else out + [p[-1]]


def oval(cx, cy, rx, ry=None):
    return [(cx + rx * math.cos(a), cy + (ry or rx) * math.sin(a)) for a in np.linspace(0, math.tau, 90, endpoint=False)]


def moved(points, dx, dy, k=1.0):
    return [(dx + k * x, dy + k * y) for x, y in points]


def turned(points, degrees, cx, cy):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in points]


# --- What is on them ----------------------------------------------------------------------------------

def lily(f, x, y):
    side = [(0, -44), (7, -40), (13, -31), (13, -23), (13, -23), (21, -25), (31, -23), (38, -16), (39, -9), (35, 1), (29, 9), (25, 13), (25, 13), (21, 9), (22, 3), (18, 0),
            (13, 2), (12, 10), (15, 18), (14, 29), (22, 36), (22, 36), (19, 39), (12, 36), (8, 36), (5, 43), (0, 45)]
    f.fill(curve(moved(side + [(-a, b) for a, b in reversed(side[1:-1])], x, y)), GOLD, (104, 92, 22), 0.6)


def castle(f, dx, dy, k=1.0):
    """Castile's: three towers on a wall that spreads towards its foot, a blue gate."""
    at = lambda *p: moved(p, dx, dy, k)  # noqa: E731
    ink = 2.6 * k
    # the towers behind the wall
    f.fill(at((-46, 72), (-28, 72), (-27, 95), (-47, 95)), GOLD, INK, ink)
    f.fill(at((-1, 48), (26, 48), (27, 96), (-2, 96)), GOLD, INK, ink)
    f.fill(at((46, 64), (70, 64), (71, 98), (45, 98)), GOLD, INK, ink)
    for x0, x1, y0, y1 in ((-57, -19, 62, 72), (-13, 34, 37, 48), (40, 75, 55, 65)):
        f.fill(at((x0, y0), (x1, y0), (x1 - 2, y1), (x0 + 2, y1)), GOLD, INK, ink)
        for i in range(1, 4):
            f.line(at((x0 + (x1 - x0) * i / 4, y0), (x0 + (x1 - x0) * i / 4, y0 + 5)), INK, 2.6 * k)
    f.line(at((2, 63), (12, 66), (24, 65)), INK, 3 * k)
    f.line(at((9, 74), (13, 76)), INK, 3 * k)
    # the wall in three faces, its walk above and its foot below
    f.fill(at((-60, 107), (-25, 109), (-32, 166), (-78, 157)), GOLD, INK, ink)
    f.fill(at((46, 107), (71, 98), (88, 154), (56, 166)), GOLD, INK, ink)
    f.fill(at((-24, 107), (45, 106), (54, 166), (-32, 166)), GOLD, INK, ink)
    f.fill(at((-68, 93), (-25, 93), (-25, 108), (-66, 107)), GOLD, INK, ink)
    f.fill(at((47, 93), (78, 80), (80, 91), (49, 105)), GOLD, INK, ink)
    f.fill(at((-24, 94), (46, 92), (46, 106), (-24, 107)), GOLD, INK, ink)
    f.fill(at((-83, 158), (-32, 167), (-34, 190), (-89, 178)), GOLD, INK, ink)
    f.fill(at((56, 167), (88, 155), (94, 171), (57, 189)), GOLD, INK, ink)
    f.fill(at((-31, 167), (55, 167), (56, 190), (-33, 191)), GOLD, INK, ink)
    # its stones
    for row, y in enumerate((116, 126, 136, 146, 156)):
        spread = (y - 107) / 60
        for x in range(-52 - int(10 * spread), 80 + int(12 * spread), 13):
            x += 6 * (row % 2)
            if (x < -28 or -18 < x < 42 or x > 58) and not (y > 148 and -12 < x < 36):
                f.line(at((x - 2.4, y), (x + 2.4, y)), (112, 78, 10), 2.3 * k)
    f.fill(at((-7, 193), (-6, 160), (-3, 156), (25, 156), (29, 160), (32, 193)), (12, 20, 142), INK, ink)


LION = [(84, 299), (88, 307), (78, 304), (84, 313), (80, 319), (90, 320), (87, 328), (99, 326), (112, 331), (126, 340), (137, 349), (126, 356), (109, 360), (98, 358), (104, 364), (91, 366), (100, 370),
        (93, 377), (103, 376), (104, 385), (112, 376), (122, 371), (143, 366), (169, 360), (182, 364), (202, 371), (204, 377), (193, 381), (168, 383), (155, 387), (148, 396), (150, 405),
        (161, 418), (154, 427), (131, 434), (120, 439), (110, 440), (119, 446), (113, 453), (124, 452), (125, 461), (133, 454), (141, 461), (143, 453), (152, 448), (165, 441), (181, 430),
        (182, 419), (178, 408), (191, 404), (204, 406), (212, 419), (229, 423), (244, 421), (249, 434), (240, 440), (222, 440), (229, 447), (219, 452), (230, 455), (231, 464), (241, 457), (251, 461),
        (254, 450), (261, 444), (267, 430), (270, 416), (264, 405), (253, 405), (244, 397), (251, 392), (261, 384), (268, 370), (266, 354), (258, 339), (250, 326), (246, 312), (250, 302), (257, 303),
        (259, 316), (267, 319), (272, 311), (270, 299), (262, 292), (249, 289), (238, 293), (232, 304), (231, 318), (237, 334), (245, 346), (253, 357), (254, 371), (246, 376), (237, 368), (225, 354),
        (208, 342), (208, 330), (214, 324), (210, 317), (216, 311), (212, 304), (219, 297), (215, 289), (218, 282), (206, 280), (192, 277), (183, 276), (171, 278), (158, 285), (149, 287), (152, 293),
        (166, 292), (176, 298), (178, 306), (170, 316), (160, 323), (147, 328), (131, 322), (112, 316), (100, 309), (94, 299), (90, 303)]


def lion(f, dx, dy):
    """Leon's, on its hind legs, crowned."""
    body = curve(moved(LION, dx, dy), steps=4)
    f.fill(body, RED, INK, 2.2)
    at = lambda *p: moved(p, dx, dy)  # noqa: E731
    f.fill(curve(at((134, 298), (150, 296), (166, 301), (176, 303), (166, 307), (150, 302))), RED, INK, 1.8)     # the tongue
    f.fill(curve(at((155, 309), (165, 313), (177, 311), (171, 319), (162, 317))), RED, INK, 1.8)                 # the jaw
    f.line(curve(at((181, 352), (176, 357), (172, 363)), False), INK, 2)
    f.fill(oval(dx + 185, dy + 280, 5, 2.4), INK)
    for y in (315, 322, 329):
        f.line(at((206, y - 5), (212, y)), INK, 1.8)
    f.fill(curve(at((179, 257), (180, 268), (192, 272), (206, 279), (217, 281), (224, 280), (233, 275), (233, 270), (221, 272), (217, 264), (207, 261), (197, 265), (190, 258))), (150, 134, 20), INK, 1.8)
    f.fill(oval(dx + 208, dy + 270, 3.4), INK)


def tower(f, x, y):
    """One of Portugal's eight castles."""
    at = lambda *p: moved(p, x, y)  # noqa: E731
    f.fill(at((-24, -26), (24, -26), (24, -13), (17, -11), (18, 3), (28, 26), (-28, 26), (-18, 3), (-17, -11), (-24, -13)), INK)
    f.fill(at((-19, -22), (19, -22), (18, -16), (-18, -16)), GOLD)
    f.fill(at((-13, -10), (13, -10), (14, 3), (21, 22), (-21, 22), (-14, 3)), GOLD)
    for i in (-9, 0, 9):
        f.line(at((i, -23), (i, -19)), INK, 2.4)
    f.line(at((-14, 4), (14, 4)), (70, 58, 14), 1.8)
    for i in (-6.5, 6.5):
        f.fill(oval(x + i, y - 5, 3.4, 4), (24, 48, 104))
    f.fill(curve(at((-7, 23), (-7, 23), (-7, 13), (0, 8), (7, 13), (7, 23), (7, 23))), (12, 20, 142), INK, 1.4)


def shield(f, x, y):
    """One of Portugal's five, with its five silver rounds."""
    side = [(46, -47), (46, -47), (46, 14), (38, 34), (22, 46), (0, 51)]
    f.fill(curve([(x + a, y + b) for a, b in side] + [(x - a, y + b) for a, b in reversed(side[:-1])]), (14, 26, 128), INK, 1.6)
    for a, b in ((-25, -27), (25, -27), (0, -2), (-25, 21), (25, 21)):
        f.fill(oval(x + a, y + b, 12.5), WHITE)


def skull(f):
    c4 = lambda pts: [(250 + a / 4, 20 + b / 4) for a, b in pts]  # noqa: E731
    bone = (158, 160, 160)
    head = curve(c4([(460, 38), (560, 50), (660, 90), (740, 160), (790, 240), (812, 330), (808, 420), (790, 510), (764, 560), (748, 592), (772, 608), (806, 626), (800, 660), (770, 688), (715, 704),
                     (712, 760), (700, 830), (682, 900), (640, 955), (580, 985), (510, 998), (470, 982), (440, 998), (390, 1003), (320, 985), (265, 965), (240, 910), (225, 830), (208, 730), (170, 720),
                     (125, 695), (98, 646), (118, 618), (158, 602), (152, 570), (130, 520), (100, 420), (78, 320), (85, 230), (110, 170), (160, 110), (240, 70), (340, 45)]))
    whole = f.mask([head])
    f.lay(whole, bone)
    # Round at the sides: the temples in shade, the cheekbones before them.
    for pts, shade, soft in (([(60, 250), (165, 270), (150, 420), (165, 590), (120, 600), (60, 420)], (74, 76, 78), 3.0), ([(735, 300), (840, 300), (830, 480), (750, 620), (735, 470)], (78, 80, 84), 3.0),
                             ([(100, 80), (190, 130), (180, 210), (110, 190)], (128, 130, 128), 4.0), ([(420, 40), (500, 40), (480, 180), (450, 180)], (136, 138, 136), 4.0),
                             ([(205, 700), (290, 700), (300, 880), (250, 850)], (92, 94, 94), 2.0), ([(620, 690), (715, 690), (700, 820), (640, 880)], (96, 98, 98), 2.0),
                             ([(300, 700), (620, 700), (600, 745), (320, 745)], (134, 136, 136), 3.0), ([(300, 840), (620, 830), (600, 890), (310, 890)], (132, 134, 134), 3.0),
                             ([(420, 970), (470, 930), (520, 970), (500, 1010), (440, 1010)], (96, 98, 98), 2.5)):
        f.lay(f.mask([c4(pts)], soft) * whole, shade)
    dark = (17, 13, 9)
    for pts in ([(240, 400), (265, 360), (340, 345), (390, 360), (415, 410), (425, 460), (400, 510), (340, 548), (285, 545), (245, 500), (232, 450)],
                [(500, 420), (520, 378), (570, 378), (640, 410), (672, 460), (668, 520), (630, 560), (590, 560), (530, 520), (497, 475)],
                [(460, 550), (478, 590), (505, 630), (500, 666), (474, 660), (460, 648), (446, 660), (424, 666), (415, 632), (438, 590)],
                [(246, 705), (296, 690), (298, 780), (300, 850), (285, 872), (262, 820)], [(626, 692), (672, 705), (668, 770), (650, 840), (635, 862), (622, 780)]):
        f.fill(curve(c4(pts)), dark, (70, 70, 70), 0.6)
    f.lay(f.mask([c4([(452, 660), (468, 660), (466, 610), (456, 610)])], 0.8), (60, 58, 56))
    # the teeth
    f.line(curve(c4([(302, 826), (380, 830), (460, 834), (540, 826), (618, 806)]), False), (66, 66, 66), 2.4)
    for a, top, foot in ((330, 742, 876), (366, 734, 884), (412, 730, 890), (460, 730, 892), (508, 730, 888), (552, 732, 880), (592, 738, 866)):
        f.line(c4([(a, top), (a - 2, foot)]), (104, 105, 105), 1.6)


def sabre(f, side):
    """A sabre with its point up at one side and its hilt at the other; side 1 points left."""
    at = lambda pts: [(p if side > 0 else 698 - p, q) for p, q in pts]  # noqa: E731
    steel, shade, dark = (156, 157, 160), (84, 84, 90), (22, 17, 14)
    blade = curve([(20, 160), (20, 160), (60, 184), (110, 214), (170, 244), (250, 271), (330, 291), (420, 309), (500, 325), (540, 346), (540, 346), (537, 363), (537, 363), (470, 355), (390, 341), (310, 319),
                   (230, 288), (150, 249), (90, 215), (48, 188)])
    f.fill(at(blade), steel, dark, 3)
    m = f.mask([at(blade)])
    f.lay(f.mask([at(curve([(48, 190), (90, 212), (150, 243), (230, 281), (310, 311), (390, 333), (470, 348), (537, 356), (537, 372), (390, 352), (230, 300), (90, 226)]))], 1.2) * m, shade)
    f.line(at(curve([(136, 241), (180, 262), (230, 281), (330, 311), (430, 331), (532, 351)], False)), (40, 36, 34), 4.2)
    f.fill(at(box(566, 341, 624, 354)), (140, 141, 142), dark, 2)
    f.lay(f.mask([at(box(566, 349, 624, 356))], 1.0), (70, 68, 68))
    f.fill(at(curve([(566, 313), (552, 313), (541, 324), (540, 338), (546, 352), (544, 368), (530, 381), (521, 383), (536, 389), (552, 383), (560, 367), (561, 352), (555, 338), (555, 326)])), steel, dark, 2)
    f.fill(at(curve([(626, 341), (636, 335), (648, 338), (654, 345), (652, 356), (642, 362), (630, 357), (625, 350)])), (150, 151, 152), dark, 2)


def cog(f):
    """The Hanse's seal: a ship with one sail on a white sea in a ring."""
    line, white = (52, 50, 54), (136, 139, 143)
    at = lambda pts: [(180 + a / 4, 90 + b / 4) for a, b in pts]  # noqa: E731
    outer = curve([(375, 10), (460, 20), (540, 65), (590, 140), (610, 220), (590, 310), (535, 390), (450, 450), (365, 466), (280, 446), (190, 388), (130, 320), (98, 240), (95, 180), (125, 105), (185, 50), (270, 20)])
    inner = curve([(375, 50), (450, 70), (515, 120), (555, 180), (563, 240), (545, 310), (495, 370), (420, 420), (350, 432), (280, 415), (220, 360), (180, 300), (162, 230), (170, 160), (210, 100), (290, 60)])
    ring = f.mask([outer])
    hole = f.mask([inner])
    f.lay(ring * (1 - hole), white)
    f.line(outer, line, 2.4, True)
    f.line(inner, line, 2.4, True)
    centre = np.array([358.0, 240.0])
    for edge, k in ((outer, 0.965), (inner, 1.045)):
        f.line([tuple(centre + (np.asarray(p) - centre) * k) for p in edge], (92, 92, 96), 1.6, True)
    f.lay(hole * f.mask([box(0, 346, 720, 480)]), white)
    f.line([(205, 346), (520, 346)], (90, 90, 94), 1.4)
    # what stands behind the hull
    brown = (62, 38, 20)
    f.line(at([(375, 220), (345, 430), (308, 650)]), (74, 30, 26), 2.0)
    for pts in ([(700, 230), (575, 410), (380, 655)], [(590, 480), (470, 660)], [(1140, 585), (1240, 665)], [(1040, 700), (900, 740)]):
        f.line(at(pts), (62, 34, 30), 1.8)
    f.fill(at([(790, 690), (875, 630), (905, 730), (950, 815), (830, 830), (815, 740)]), brown)
    f.fill(at([(640, 780), (760, 690), (735, 830), (620, 835)]), brown)
    # the hull, plank over plank
    hull = curve(at([(92, 695), (92, 695), (112, 740), (106, 800), (116, 880), (150, 960), (196, 1022), (196, 1022), (460, 1050), (760, 1060), (1060, 1050), (1296, 1012), (1296, 1012), (1326, 900), (1322, 790),
                     (1306, 705), (1262, 655), (1262, 655), (1240, 690), (1136, 712), (1136, 712), (1130, 768), (1000, 812), (880, 836), (700, 846), (560, 830), (560, 780), (560, 780), (360, 725), (200, 690)]))
    f.fill(hull, white, line, 1.4)
    m = f.mask([hull])
    for a, b, c, d, wide in ((740, 850, 846, 706, 1.6), (790, 906, 922, 800, 4.0), (868, 966, 978, 868, 2.2), (930, 1010, 1020, 940, 4.0), (985, 1040, 1046, 990, 2.0)):
        q = curve(at([(100, a), (380, (a + b) / 2 + 22), (640, b), (820, c), (1060, (c + d) / 2 + 30), (1300, d)]), False)
        low = f.mask([[(x - wide * 0, y + wide) for x, y in q] + [(x, y - wide) for x, y in reversed(q)]], 0.8)
        f.lay(low * m, (72, 73, 80))
    f.line(at([(1290, 700), (1312, 840), (1280, 1010)]), line, 2.0)
    f.fill(at([(1290, 690), (1416, 672), (1412, 690), (1300, 716)]), (120, 110, 116), line, 0.8)
    f.fill(at([(80, 648), (330, 640), (545, 695), (540, 745), (380, 720), (200, 690), (92, 692)]), (58, 26, 24))
    for k in range(13):
        x = 110 + k * 34
        f.line(at([(x, 652 + k * 3.6), (x + 6, 690 + k * 4.4)]), (26, 18, 18), 2.4)
    for k, tall in enumerate((44, 36, 46, 40, 44, 36, 42)):
        x = 165 + k * 31
        f.line(at([(x, 700 + k * 8), (x - 4, 700 + k * 8 + tall)]), line, 3.0)
        f.line(at([(x - 10, 702 + k * 8), (x + 12, 704 + k * 8)]), line, 2.0)
    f.line(at([(365, 805), (480, 770), (560, 775)]), (100, 100, 104), 2.0)
    # the mast, its yard and the sail
    f.line(at([(752, 700), (752, 830)]), (120, 100, 104), 6)
    f.line(at([(745, 140), (745, 240)]), (104, 100, 102), 5)
    f.fill(at([(698, 60), (796, 74), (774, 152), (724, 152)]), white, line, 1.0)
    for pts in ([(560, 196), (730, 152), (790, 156), (980, 226)],):
        f.line(at(pts), (62, 34, 30), 2.2)
    f.fill(curve(at([(495, 215), (495, 215), (770, 232), (1040, 245), (1040, 245), (1092, 380), (1130, 520), (1118, 600), (1086, 652), (1030, 688), (1030, 688), (1036, 610), (1062, 572), (980, 580), (880, 620),
                     (780, 678), (690, 738), (602, 792), (602, 792), (612, 560), (590, 430), (548, 310)])), (140, 141, 143), line, 1.4)
    f.line(curve(at([(696, 236), (650, 320), (578, 404)]), False), (74, 74, 78), 2.0)
    f.line(curve(at([(770, 240), (880, 372), (1000, 460), (1104, 530)]), False), (74, 74, 78), 2.0)
    f.line(curve(at([(1062, 572), (1100, 560), (1120, 540)]), False), (92, 92, 96), 1.8)
    f.fill(at([(345, 186), (760, 224), (1156, 244), (1154, 258), (760, 240), (348, 208)]), (66, 52, 44), (30, 24, 22), 0.6)
    # the water at her side
    for y, a in ((1022, 0.0), (1048, 1.6), (1072, 0.7)):
        f.line([(180 + x / 4, 90 + (y + 13 * math.sin(x / 38 + a) + 6 * math.sin(x / 17 + a * 3)) / 4) for x in range(200 + int(a * 60), 1240 - int(a * 80), 12)], (78, 78, 90), 1.9)


def spiral(f, x, y):
    """Montague's sun, ten bent flames round it."""
    out = [(-203, -83), (-203, -83), (-176, -111), (-140, -132), (-100, -143), (-68, -146), (-35, -141), (0, -127), (32, -104)]
    back = [(-35, -103), (-35, -103), (-45, -111), (-65, -119), (-90, -124), (-120, -122), (-150, -113), (-178, -99)]
    arm = curve(back + out, False)
    arms = [turned(arm, 36 * k, x, y) for k in range(10)]
    core = oval(x, y, 104)
    red, gold = (128, 16, 14), (146, 128, 18)
    for a in arms:
        f.line(a, red, 7.5, True)
    m = f.mask([core])
    for a in arms:
        m = np.maximum(m, f.mask([a]))
    yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / SS
    r = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    k = np.clip((r - 112) / 75, 0, 1)[..., None]
    tint = np.asarray(gold, np.float32) * (1 - k) + np.asarray((150, 58, 12), np.float32) * k
    glow = np.clip((78 - r) / 46, 0, 1)[..., None]
    glow = glow * glow * (3 - 2 * glow)
    tint = tint * (1 - glow) + np.asarray((156, 158, 152), np.float32) * glow
    f.p += (tint - f.p) * m[..., None]
    # Where a flame lies over the next one its edge still shows, but not across the sun.
    for a in arms:
        f.line(a[8:], red, 2.6)


def face(f, x, y):
    """vabbLargers' sun: eight waved rays, eight straight ones and a sour face."""
    red, gold = (134, 24, 24), (150, 136, 24)
    wave = curve([(-20, -108), (-20, -108), (-21, -126), (-18, -143), (-9, -159), (-2, -174), (-3, -187), (-11, -194), (-24, -196), (-24, -196), (-14, -204), (0, -207), (12, -200), (20, -183), (21, -165), (16, -146),
                  (13, -126), (16, -108), (16, -108)])
    straight = [(-19, -106), (0, -182), (19, -106)]
    for k in range(8):
        for ray, a in ((wave, 45 * k), (straight, 45 * k + 22.5)):
            f.fill(turned(ray, a, x, y), gold, red, 3)
    f.fill(oval(x, y, 107), gold, red, 3.4)
    for pts in ([(-60, -33), (-46, -39), (-30, -36)], [(12, -37), (28, -42), (42, -38)], [(-8, -14), (-13, 8), (-13, 8), (10, 10)], [(-57, 44), (-42, 39), (-18, 41), (12, 44), (30, 41), (44, 38), (48, 40)]):
        f.line(curve(moved(pts, x, y), False), red, 4.2)
    for a, b in ((-38, -26), (26, -28)):
        f.fill(oval(x + a, y + b, 4.4), red)


# --- The flags ----------------------------------------------------------------------------------------

def england():
    f = Cloth(WHITE)
    f.fill(box(0, 218, W, 262), RED)
    f.fill(box(338, 0, 382, H), RED)
    return f


def france():
    f = Cloth((14, 28, 124))
    for y, xs in ((72, range(66, 700, 147)), (240, range(140, 640, 147)), (408, range(66, 700, 147))):
        for x in xs:
            lily(f, x, y)
    return f


def castile():
    f = Cloth(RED)
    f.fill(box(360, 0, W, 240), WHITE)
    f.fill(box(0, 240, 360, H), WHITE)
    castle(f, 165, 0)
    castle(f, 525, 246)
    lion(f, 4, -2)
    lion(f, 364, -244)
    return f


def portugal():
    f = Cloth(RED)
    f.fill(box(94, 78, 626, 402), WHITE)
    for x, y in ((44, 40), (360, 38), (676, 40), (44, 240), (676, 240), (44, 440), (360, 442), (676, 440)):
        tower(f, x, y)
    for x, y in ((360, 133), (360, 240), (360, 347), (210, 240), (510, 240)):
        shield(f, x, y)
    return f


def pirates():
    f = Cloth((18, 14, 10))
    sabre(f, -1)
    sabre(f, 1)
    skull(f)
    return f


def cross(field, on):
    f = Cloth(field)
    f.fill(box(0, 179, W, 301), on)
    f.fill(box(183, 0, 309, H), on)
    return f


def hanse():
    f = Cloth((112, 17, 22))
    cog(f)
    return f


def montague():
    f = Cloth((22, 48, 96))
    arm = [(0, 0), (112, 0), (W, 402), (W, H), (W - 112, H), (0, 78)]
    f.fill(arm, (150, 154, 154))
    f.fill([(W - x, y) for x, y in arm], (150, 154, 154))
    spiral(f, 360, 238)
    return f


def kreuzheim():
    f = Cloth((138, 120, 22))
    f.fill(box(0, 120, W, 360), (84, 112, 142))
    f.fill([(0, 0)] + [(206 if k % 2 == 0 else 264, 60 * k) for k in range(9)] + [(0, H)], (28, 24, 24))
    for y in (156, 326):
        side = [(9, -9), (25, -68), (-25, -68), (-9, -9), (-81, -23), (-81, 23), (-9, 9), (-25, 68), (25, 68), (9, 9), (81, 23), (81, -23)]
        f.fill(moved(side, 100, y), (154, 155, 156))
    return f


def espinoza():
    f = Cloth((126, 22, 32))
    f.fill(box(358, 133, W, 348), (150, 134, 22))
    f.fill(box(0, 0, 358, 348), (86, 84, 32), (52, 44, 24), 1.2)
    f.fill(curve([(304, 121), (304, 121), (272, 84), (235, 62), (190, 53), (140, 62), (85, 95), (45, 145), (30, 190), (45, 237), (85, 273), (135, 295), (185, 300), (235, 286), (275, 262), (304, 233), (304, 233), (280, 252),
                  (235, 262), (190, 245), (158, 213), (146, 172), (158, 130), (190, 102), (235, 88), (275, 97)]), (156, 159, 160))
    return f


def vabblargers():
    f = Cloth((86, 82, 24))
    f.fill(box(362, 0, W, H), (142, 145, 149))
    face(f, 362, 242)
    return f


FLAGS = {1: england, 2: france, 3: castile, 4: portugal, 5: pirates, 6: lambda: cross((20, 44, 112), (146, 128, 24)), 7: lambda: cross((122, 15, 18), (150, 153, 151)), 8: hanse,
         9: montague, 10: kreuzheim, 11: espinoza, 12: vabblargers}


def finished(number):
    """A flag with its hem and the two iron eyes its ropes are tied to."""
    f = FLAGS[number]()
    hem = 1 - f.mask([box(7, 6, W - 7, H - 6)], 0.7)
    f.p *= 1 - 0.16 * hem[..., None]
    f.p *= 1 - 0.3 * np.clip(f.mask([box(6, 5, W - 6, H - 5)]) - f.mask([box(8, 7, W - 8, H - 7)]), 0, 1)[..., None]
    for x, y in ((26, 22), (20, 460)):
        f.fill(oval(x, y, 13), (34, 31, 28))
        f.fill(oval(x - 1.5, y - 1.5, 9.5), (74, 71, 66))
        f.fill(oval(x, y, 6.5), (16, 15, 14))
    return f


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    made = [finished(n).save(os.path.join(out, "sanim%d.png" % n)) for n in FLAGS]
    print("FLAGS", len(made))
    if "sheet" in sys.argv:
        small = [cv2.resize(m, (720, 480), interpolation=cv2.INTER_AREA) for m in made]
        cv2.imwrite(os.path.join(out, "sheet.png"), np.clip(np.vstack([np.hstack(small[i:i + 3]) for i in range(0, 12, 3)]) * 1.25, 0, 255)[..., ::-1])


if __name__ == "__main__":
    main()
