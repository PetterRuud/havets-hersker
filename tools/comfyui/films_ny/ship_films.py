"""The ship page's five films for Grafikk: ny (the buy box's "i", ShipSheet), each after the original's own (BRIGG.SMK to
GALEONE.SMK): the same ship from the same side, in the same light, with what stands round her where it stands there.

    Blender -b -P tools/comfyui/films_ny/ship_films.py -- OUTDIR [films=brigg,korvette] [frames=0,40] [part=1/2]
        [missing=1] [samples=40] [scale=1]

writes OUTDIR/<film>/NNN.png at 1280 x 960, all but the last frame, which is the first again (pack.py). Every film's eye was worked
out from the original's picture, and everything is given by where it is seen there (ship_kit.py). How a ship moves was read off the
original's frames too: what a few places of her do from frame to frame, solved for her roll, trim and heave (tide).

brigg     the brig in the ice by day, nearly bow on, the sun behind her
korvette  the corvette at night, her side to us, green and blue, the full moon behind her sails
fregatte  the frigate at dusk under a torn sky, firing her broadside, two of her fleet beyond
fleute    the fluyt at the quay by night, from under her stern
galeone   the galleon from low on the water, the sun behind her sails
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ship_kit as K  # noqa: E402
from ship_kit import M, O, Q, S, V, cycle, tide  # noqa: E402


# --- BRIGG: in the ice -------------------------------------------------------------------------------------

# The leads in the ice and the floes in them, traced from the original's picture.
LEADS = [
    [(72, 888), (150, 879), (240, 868), (273, 877), (266, 891), (184, 905), (205, 925), (228, 937), (300, 941), (366, 946), (440, 962), (450, 1010), (90, 1010), (122, 960), (142, 930), (94, 896)],
    [(190, 627), (245, 618), (330, 618), (400, 617), (490, 612), (560, 611), (700, 611), (860, 607), (905, 609), (960, 615), (1100, 619), (1180, 620), (1310, 625),
     (1310, 659), (1230, 661), (1150, 672), (1098, 686), (1040, 689), (1000, 700), (948, 706), (974, 717), (950, 722), (974, 734), (978, 750), (1025, 763), (1091, 771), (1123, 787), (1132, 808),
     (1136, 834), (1090, 834), (1048, 830), (1023, 827), (992, 829), (950, 847), (912, 854), (868, 868), (836, 862), (800, 863), (742, 872), (690, 884), (640, 884), (588, 879), (618, 868), (668, 858),
     (640, 852), (576, 850), (480, 842), (440, 841), (492, 836), (545, 827), (572, 800), (566, 770), (640, 700), (700, 640), (560, 627), (400, 626), (290, 629)],
    [(1100, 884), (1150, 883), (1172, 895), (1232, 893), (1310, 898), (1310, 936), (1215, 942), (1172, 952), (1190, 966), (1240, 1010), (1040, 1010), (1072, 960), (1104, 953), (1118, 938), (1176, 937), (1214, 922), (1204, 906), (1160, 901), (1110, 899)],
]
FLOES = [
    [(882, 783), (930, 781), (976, 784), (1030, 792), (1074, 800), (1044, 808), (972, 812), (925, 807), (882, 802)],
    [(752, 834), (790, 822), (838, 815), (910, 811), (944, 816), (966, 826), (930, 843), (890, 845), (834, 846), (770, 843)],
]


def inside(poly, x, y):
    out = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        out ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax)
    return out


def away_from(poly, x, y):
    """How far the points are from the outline, over 0 outside it and under 0 inside."""
    best = np.full(x.shape, 1e9)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return np.where(inside(poly, x, y), -best, best)


def ice(eye, thick=0.13):
    """The ice, its points laid evenly in the picture: snow blown into low ridges, broken off along the leads."""
    rows, cols = 620, 1150
    py = eye.horizon + 1.2 + (1000 - eye.horizon - 1.2) * np.linspace(0, 1, rows) ** 1.25
    px = np.linspace(-40, 1320, cols)
    PX, PY = np.meshgrid(px, py)
    r = [eye.ray(640, v) for v in py]
    far = np.array([-eye.at.z / d.z * d.y for d in r])[:, None]
    X, Y = eye.at.x + (PX - 640) / eye.f * np.array([-eye.at.z / d.z for d in r])[:, None], eye.at.y + np.broadcast_to(far, PX.shape)
    # The edges broken: the outlines read through a noise that is as large near by as far off.
    jag = lambda s, q: M.rumple(X, Y, s, q, 5)  # noqa: E731
    qx, qy = X + 0.16 * jag(1.6, 3) + 0.42 * jag(6.0, 5), Y + 0.2 * jag(1.6, 4) + 0.7 * jag(6.0, 6)
    flat = lambda poly: [tuple(eye.lie(*p)[:2]) for p in poly]  # noqa: E731
    d = np.full(X.shape, 1e9)
    for poly in LEADS:
        d = np.minimum(d, away_from(flat(poly), qx, qy))
    for poly in FLOES:
        d = np.maximum(d, -away_from(flat(poly), qx, qy))
    # Hair cracks here and there on the plain.
    crack = np.abs(M.rumple(X, Y, 14.0, 11, 4)) + 0.6 * np.clip(M.rumple(X, Y, 30.0, 12, 2) + 0.15, 0, 1)
    k = np.clip((d + 0.02) / np.maximum(0.10, 2.5 * np.gradient(far[:, 0]) * -1)[:, None], 0, 1)
    edge = k * k * (3 - 2 * k)
    lie = 0.5 + 0.5 * M.rumple(X, Y * 0.45, 2.2, 21, 6)
    drifts = 0.10 * M.rumple(X * 0.5, Y, 5.5, 22, 5) + 0.05 * (1 - np.abs(M.rumple(X * 0.35, Y, 1.7, 23, 5)) * 2.2)
    Z = -0.35 + edge * (0.35 + thick + drifts * np.clip(d / 0.9, 0.15, 1)) - 0.05 * np.clip(1 - crack / 0.018, 0, 1) * edge
    i = np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1].ravel()
    n = S.Net("m_ice", 0.75, 0.25)
    pos = n.where()
    z = n.node("SeparateXYZ", pos).outputs[2]
    shade = n.node("Attribute", attribute_name="lie").outputs["Fac"]
    c = n.mix(n.span(shade, 0.36, 0.62, 0.0, 1.0), S.lin(228, 238, 248), S.lin(253, 253, 252))
    c = n.times(c, n.span(n.noise(pos, 1.1, 6, 0.72, (0.4, 1.6, 1.0)), 0.3, 0.7, 0.88, 1.06))
    # Grit and old snow in streaks, as the original's flecks.
    fleck = n.math("ADD", n.math("MULTIPLY", n.noise(pos, 5.0, 5, 0.8, (0.35, 1.6, 1.0)), 0.7), n.math("MULTIPLY", n.noise(pos, 0.33, 3, 0.6), 0.3))
    c = n.mix(n.span(fleck, 0.62, 0.70, 0.0, 0.5), c, S.lin(150, 160, 178))
    c = n.mix(n.span(z, 0.02, thick * 0.8, 1.0, 0.0), c, S.lin(120, 168, 222))
    n.bump(n.math("ADD", n.noise(pos, 3.2, 6, 0.75, (0.4, 1.5, 1.0)), n.math("MULTIPLY", n.noise(pos, 18.0, 3, 0.7), 0.3)), 0.5, 0.05)
    n.done(c)
    far_ = n.node("CameraData").outputs["View Distance"]
    veil = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", far_, -1.0 / 420.0))), 0.9)
    mix = n.node("MixShader", veil, n.b.outputs[0], n.node("Emission", S.lin(226, 240, 250), 1.0).outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
    return M.put(np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i, i + 1, i + cols + 1, i + cols], -1).tolist(), n.m, "ice", True, {"lie": lie.ravel()})


def still_water(colour, name="m_lead", rough=0.04, ripple=0.10, scale=3.0, mirror=0.4):
    """Water that hardly moves: its own colour, and mirror of what stands round it."""
    n = S.Net(name, 0.9, 0.0)
    pos = n.where()
    a = K.round_noise(n, pos, scale, 4, 0.6, 0.12)
    b = K.round_noise(n, pos, scale * 0.23, 3, 0.5, 0.3)
    n.bump(n.math("ADD", a, n.math("MULTIPLY", b, 2.0)), ripple, 0.10)
    n.done(n.times(S.lin(*colour), n.span(n.noise(pos, 0.3, 4, 0.6), 0.3, 0.7, 0.86, 1.1)))
    glass = n.node("BsdfAnisotropic", (1.0, 1.0, 1.0, 1.0), rough)
    n.t.links.new(n.b.inputs["Normal"].links[0].from_socket, glass.inputs["Normal"])
    mix = n.node("MixShader", mirror, n.b.outputs[0], glass.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
    return n.m


def plane(z, material, size=9000.0):
    return M.put([(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], [(0, 1, 2, 3)], material, "plane")


def woods(sails, hull, **more):
    """A ship's materials by the names of her parts."""
    out = {"cloth": sails, "hull": hull, "spar": V.plain("m_spar", (84, 62, 46), 0.4, stretch=(1, 1, 0.3)), "rope": V.plain("m_rope", (44, 36, 30), 0.2),
           "dark": V.plain("m_dark", (14, 11, 10), 0.1), "lid": V.plain("m_lid", (120, 60, 34), 0.3), "gilt": V.plain("m_gilt", (170, 126, 60), 0.35, 0.45, 0.5),
           "panel": V.plain("m_panel", (96, 56, 34), 0.45), "deck": V.plain("m_deck", (150, 112, 74), 0.3), "pane": V.plain("m_pane", (60, 78, 104), 0.3, 0.1, 0.8),
           "frame": V.plain("m_frame", (92, 66, 44), 0.35), "iron": V.plain("m_iron", (30, 30, 32), 0.2, 0.5, 0.4), "flag": V.plain("m_flag", (150, 34, 30), 0.2)}
    out.update(more)
    out.setdefault("counter", out["panel"])     # the stern under the flat stern's foot
    return out


def brigg():
    eye = K.Eye((0, 0, 4.858), 2091, 521)
    n, px, py = K.world()
    c = K.ramp(n, py, [(0, (190, 200, 240)), (260, (190, 206, 244)), (420, (196, 216, 246)), (521, (214, 228, 248))])
    broad = K.drift(n, px, py, 620, 190, 0.18, 4.0, 4, 0.55, 90)
    c = n.mix(n.span(broad, 0.42, 0.58, 0.0, 0.9), c, S.lin(192, 194, 234))
    c = n.mix(n.span(K.drift(n, px, py, 520, 170, 0.18, 12.0, 4, 0.55, 90), 0.5, 0.64, 0.0, 0.8), c, S.lin(180, 212, 248))
    wisp = K.drift(n, px, py, 420, 34, -0.16, 7.0, 7, 0.66, 60)
    c = n.mix(n.math("MULTIPLY", n.span(wisp, 0.52, 0.72, 0.0, 0.5), n.span(K.drift(n, px, py, 500, 240, 0, 21.0, 2), 0.4, 0.6, 0.1, 1.0)), c, S.lin(232, 238, 252))
    K.behind(n, c, (206, 220, 246), (150, 180, 236), 0.62)
    K.sun((-0.7, 0.75, 1.0), 4.2, (255, 244, 226), 2.0)

    ice(eye)
    plane(0.0, still_water((92, 138, 220)))
    # The mountains over the ice, and the rocks in it.
    range_ = K.rock_face("m_range", (92, 92, 104), (140, 138, 148), 110.0, (176, 178, 192), 0.93, haze=((172, 176, 204), 0.45), bump=0.8)
    K.rock(eye, [(-60, 505), (0, 499), (40, 491), (88, 497), (110, 479), (152, 469), (196, 488), (214, 463), (240, 457), (292, 469), (318, 494), (346, 487), (380, 476), (440, 483), (456, 486), (497, 461), (520, 468), (552, 437),
                 (600, 452), (680, 462), (760, 447), (812, 428), (832, 417), (852, 426), (880, 466), (926, 494), (946, 497)], [(-60, 521), (946, 521)], 900, range_, 3.0, 0.16, 640, 150, 2400, 0.05, 0.8)
    K.rock(eye, [(930, 500), (946, 494), (962, 481), (1000, 470), (1030, 446), (1066, 437), (1106, 453), (1130, 469), (1148, 446), (1172, 422), (1192, 431), (1216, 400), (1250, 371), (1284, 380), (1340, 350)], [(930, 521), (1340, 521)],
           800, range_, 8.0, 0.14, 420, 170, 1900, 0.05, 0.8)
    slab = K.rock_face("m_slab", (62, 66, 74), (106, 108, 114), 2.6, (150, 156, 168), 0.9)
    K.rock(eye, [(344, 566), (352, 556), (366, 526), (372, 522), (426, 523), (431, 516), (468, 518), (471, 525), (496, 527), (503, 552), (512, 565)], [(344, 566), (512, 565)], 9, slab, 1.5, 0.07, 200, 60, None, 0.05, 0.45)
    berg = K.rock_face("m_berg", (72, 68, 68), (148, 138, 130), 1.9, (222, 206, 184), 0.55)
    K.rock(eye, [(893, 612), (902, 580), (914, 512), (950, 503), (990, 494), (1020, 492), (1050, 516), (1074, 544), (1078, 572), (1096, 570), (1128, 566), (1140, 559), (1154, 580), (1157, 622)], [(893, 612), (1000, 616), (1157, 622)], 7, berg, 5.0, 0.10,
           300, 120, None, 0.10, 0.45)
    pale = K.rock_face("m_pale", (98, 86, 76), (196, 182, 162), 1.2, (240, 240, 240), 0.5)
    K.rock(eye, [(-60, 570), (0, 584), (30, 596), (66, 600), (72, 566), (80, 572), (90, 588), (104, 590), (120, 604), (160, 618), (200, 627)], [(-60, 662), (0, 660), (100, 652), (200, 628)], 5, pale, 2.0, 0.10, 220, 80, None, 0.06, 0.6)
    K.rock(eye, [(-60, 890), (0, 898), (40, 912), (90, 921), (138, 930), (146, 946)], [(-60, 1000), (60, 985), (146, 948)], 2.4, pale, 6.0, 0.12, 200, 70, None, 0.05, 0.6)
    crag = K.rock_face("m_crag", (104, 98, 92), (216, 206, 192), 0.7, (240, 238, 232), 0.6)
    K.rock(eye, [(884, 912), (892, 890), (898, 858), (912, 848), (940, 850), (985, 856), (1012, 850), (1022, 838), (1030, 808), (1040, 812), (1046, 846), (1060, 862), (1078, 852), (1100, 850), (1104, 880), (1112, 918)],
           [(884, 914), (940, 926), (990, 944), (1040, 958), (1084, 950), (1112, 920)], 1.8, crag, 7.0, 0.13, 300, 120, None, 0.12, 0.5)
    K.rock(eye, [(1134, 846), (1137, 770), (1160, 770), (1166, 778), (1196, 782), (1210, 792), (1230, 789), (1262, 794), (1300, 790), (1340, 800)], [(1134, 848), (1200, 854), (1340, 866)], 2.6, crag, 9.0, 0.08, 260, 100, None, 0.16, 0.4)

    ship = K.Rig(eye, (1.097, 35.604, 0), -112.4, 11, 1.25)
    hull = dict(aft=-4.3, fore=4.0, beam=1.3, rail=(1.36, 0.34, 0.3), ports=(-3.1, 0.86, 7, 0.62), tumble=0.06, full=2.5, rake=0.62, knee=0.55, lantern=False)
    V.loft(ship, hull)
    brig_rig(ship)
    sails = V.canvas((160, 143, 133), 0.13, 0.7)
    side = V.timber("m_brigg", ((0, (34, 28, 26)), (0.2, (58, 46, 40)), (0.52, (84, 66, 54)), (0.72, (44, 36, 32)), (0.94, (96, 74, 58))), 7.0)
    afloat = K.Afloat(ship, K.laid(ship, woods(sails, side, lid=V.plain("m_pale_lid", (190, 176, 160), 0.2), gilt=V.plain("m_carved", (124, 98, 72), 0.4))))

    def animate(k, f):
        afloat.to(0.0, tide(k, (0.344, 0.068)), tide(k, (0.056, 0.009)))
    return animate


def brig_rig(r):
    brace = 19.0
    # fore and main: the mast, then its yards from the lowest, each with its sail's head and foot.
    fore, main = r.pole((667, 95), (666, 760), 0.15), r.pole((741, 147), (738, 745), 0.15)
    x = r.mid(666, 500).x
    r.top(fore(528), 0.3)
    r.sail(x, brace, ((534, 541), (800, 531)), ((578, 548), (775, 540)), ((556, 706), (800, 746)), 0.2, 0.075, 0.05)
    r.sail(x, brace, ((558, 366), (752, 356)), ((588, 368), (748, 361)), ((572, 534), (772, 530)), 0.26, 0.06, 0.09)
    r.sail(x, brace, ((594, 249), (752, 237)), ((616, 250), (724, 242)), ((582, 357), (746, 352)), 0.26, 0.05, 0.1)
    r.sail(x, brace, ((612, 173), (724, 160)), ((627, 171), (711, 164)), ((617, 240), (712, 230)), 0.26, 0.04, 0.12)
    x = r.mid(739, 500).x
    r.top(main(523), 0.3)
    r.sail(x, brace, ((618, 546), (866, 537)), ((650, 550), (832, 545)), ((640, 722), (846, 706)), 0.2, 0.075, 0.05)
    r.sail(x, brace, ((640, 384), (842, 373)), ((664, 388), (816, 381)), ((640, 536), (833, 527)), 0.26, 0.06, 0.09)
    r.sail(x, brace, ((660, 284), (820, 269)), ((688, 286), (790, 275)), ((655, 372), (821, 361)), 0.26, 0.05, 0.1)
    r.sail(x, brace, ((690, 215), (788, 202)), ((700, 216), (781, 206)), ((688, 268), (789, 262)), 0.26, 0.04, 0.12)
    # The bowsprit with its two jibs, and the sail on the gaff aft.
    a, b = r.mid(588, 742), r.mid(503, 669)
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.11, 0.075, 0.03], 9)
    for head, tack, clew, y in (((625, 342), (508, 671), (552, 668), 0.0), ((636, 424), (549, 698), (582, 690), 0.0)):
        head, tack, clew = r.mid(*head), r.mid(*tack), r.mid(*clew, y)
        r.fore_and_aft(head, tack, clew, (0, -0.35, 0))
        r.rope(head.lerp(tack, -0.5), tack, 0.012)
    r.rope(fore(108), b, 0.011)
    r.rope(b, (4.15, 0, 0.5), 0.012)
    r.rope(main(158), fore(178), 0.010)
    r.rope(main(280), fore(368), 0.010)
    peak, clew = r.mid(857, 419), r.mid(862, 690)
    throat, tack = r.mid(752, 528) - Vector((0.1, 0, 0)), r.mid(752, 716) - Vector((0.1, 0, 0))
    r.spar(throat, peak.lerp(throat, -0.02), 0.04)
    r.spar(tack, clew.lerp(tack, -0.04), 0.05)
    r.fore_and_aft((throat, peak), tack, clew, (0, 0.35, 0))
    for at, low, high in ((fore, 0.6, 110), (main, 0.6, 162)):
        foot = at(740)
        for s in (1, -1):
            r.shrouds([(foot.x + 0.1 - 0.2 * q, s * 1.12, 1.34) for q in range(6)], at(536), 15)
            r.shrouds([at(522) + Vector((0.08 - 0.09 * q, s * 0.28, 0)) for q in range(4)], at(368), 12, 0.010)
            for z, back in ((high, 1.5), (high + 90, 1.2)):
                r.rope((foot.x - back, s * 1.15, 1.36), at(z), 0.009)
    # The catheads and what stands on her deck.
    for s in (1, -1):
        r.spar((3.3, s * 0.8, 1.6), (3.9, s * 1.5, 1.78), 0.07, "gilt")
    r.box("deck", (0.4, 0, 1.45), (1.5, 0.9, 0.5))
    r.box("panel", (-2.7, 0, 1.6), (0.9, 0.8, 0.6))


# --- KORVETTE: by the full moon ----------------------------------------------------------------------------

def korvette():
    eye = K.Eye((0, 0, 0.82), 2200, 690)
    n, px, py = K.world()
    # Torn clouds with the moon behind them, lighter on the left.
    bulk = K.drift(n, px, py, 330, 210, 0.12, 3.0, 7, 0.6, 130)
    fine = K.drift(n, px, py, 90, 52, 0.12, 9.0, 6, 0.66, 40)
    v = n.math("ADD", n.math("MULTIPLY", bulk, 0.75), n.math("MULTIPLY", fine, 0.25))
    v = n.math("ADD", v, n.math("MULTIPLY", n.math("SUBTRACT", 560.0, px), 0.000085))
    c = K.ramp(n, v, [(0.38, (9, 10, 14)), (0.46, (15, 17, 23)), (0.54, (26, 29, 37)), (0.64, (46, 51, 61)), (0.72, (62, 67, 78))])
    dx, dy = n.math("SUBTRACT", px, 752.0), n.math("SUBTRACT", py, 206.0)
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy)))
    # Its light on the clouds, then the moon with its seas, and the cloud that lies before it low on the right.
    c = n.node("VectorMath", c, n.times(S.lin(96, 94, 82), n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", n.math("MAXIMUM", n.math("SUBTRACT", off, 100.0), 0.0), -70.0)), 0.22)), operation="ADD").outputs[0]
    mare = n.noise(n.node("CombineXYZ", n.math("DIVIDE", px, 62.0), n.math("DIVIDE", py, 62.0), 2.0).outputs[0], 1.0, 7, 0.62)
    face = n.mix(n.span(mare, 0.36, 0.62, 0.0, 1.0), S.lin(74, 73, 58), S.lin(124, 121, 98))
    face = n.times(face, n.span(off, 60.0, 108.0, 1.0, 0.72))
    veil = n.span(n.math("ADD", n.math("MULTIPLY", n.math("ADD", dx, n.math("MULTIPLY", dy, 1.15)), 0.0068), n.math("MULTIPLY", n.math("SUBTRACT", fine, 0.5), 1.5)), 0.05, 0.8, 0.0, 1.0)
    c = n.mix(n.math("MULTIPLY", n.span(off, 106.5, 108.5, 1.0, 0.0), n.math("SUBTRACT", 1.0, veil)), c, face)
    c = n.mix(n.span(py, 640, 690, 0.0, 0.55), c, S.lin(16, 22, 28))
    K.behind(n, c, (26, 52, 64), (40, 50, 72), 0.55)
    lamp = K.sun((-0.55, -1.0, 0.8), 0.42, (206, 214, 255), 6.0)
    moon = K.sun((0.16, 1.0, 0.47), 3.4, (232, 228, 206), 3.0)
    moon.visible_glossy = lamp.visible_glossy = False

    tiles = [O.Tile(11.3, 0.8, 200, 0.010, 1), O.Tile(4.7, 0.3, 165, 0.005, 2)]
    sea = O.sea(eye.o, [], (8, 58, 72), (32, 102, 116), (12, 42, 50), tiles, 8.6, 1.1, 640, 1200, haze_from=60, haze_reach=700, haze_most=0.85, rough=0.16, ripple=0.4, crest=(120, 170, 186), swell=0.22)

    shaded(sea, eye, [[(520, 756), (560, 752), (800, 752), (790, 800), (770, 832), (700, 838), (612, 850), (586, 838), (560, 806), (524, 782)],
                      [(130, 822), (150, 802), (270, 776), (400, 760), (505, 755), (470, 772), (340, 800), (220, 822), (150, 830)]], 0.42)
    nearer(sea, 5.0, 12.0, 1.7, (150, 160, 190), 0.36)

    ship = K.Rig(eye, (-1.92, 32.8, 0), 0.0, 5, 1.3, 1.0, 0.0, 1.5)
    hull = dict(aft=-4.15, fore=4.0, beam=1.15, rail=(1.4, 0.16, 0.12), ports=(0, 0, 0, 0.6), full=2.7, stern=0.5, rake=0.5, knee=0.0, lantern=False)
    skin, rail = V.loft(ship, hull)
    ship.by["rail"] = ship.by.pop("spar")
    K.guns(ship, skin, hull, [(ship.mid(x, 690, -1.1).x, 0.86) for x in (283, 340, 407, 472, 545, 632, 705)], (0.19, 0.24), True, 0.2)
    quarter_gallery(ship, ship.mid(228, 692, -1.0), 0.32, 0.64)
    beak(ship, skin, rail)
    korvette_rig(ship)
    side = V.timber("m_korvette", ((0, (16, 16, 14)), (0.17, (118, 148, 92)), (0.66, (54, 58, 160)), (0.9, (176, 170, 112))), 6.0)
    gilt = V.plain("m_carved", (168, 164, 104), 0.35, 0.6, 0.35)
    sails = V.canvas((174, 166, 167), 0.05, 0.8, 0.58)
    afloat = K.Afloat(ship, K.laid(ship, woods(sails, side, gilt=gilt, rail=gilt, panel=V.plain("m_gallery", (104, 98, 60), 0.4), frame=V.plain("m_lintel", (120, 104, 62), 0.3), lid=V.plain("m_lintel", (120, 104, 62), 0.3), flag=V.plain("m_pale_flag", (150, 146, 148), 0.2),
                                               spar=V.plain("m_spar", (70, 62, 44), 0.4, stretch=(1, 1, 0.3)))))

    def animate(k, f):
        afloat.to(0.0, tide(k, (0.86,)))
        O.roll(sea, eye.o, 8.0 * k, (), 0.25, 8.0)
    return animate


def nearer(sea, a, b, times, colour, much):
    """The water lighter towards the eye: from b units off to a, times as light and much of a colour."""
    m = sea.active_material
    n = S.Net.__new__(S.Net)
    n.m, n.t, n.b = m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
    was = n.b.inputs["Base Color"].links[0].from_socket
    k = n.span(n.node("CameraData").outputs["View Distance"], a, b, 1.0, 0.0)
    n.put(n.b.inputs["Base Color"], n.mix(n.math("MULTIPLY", k, much), n.times(was, n.math("ADD", 1.0, n.math("MULTIPLY", k, times - 1.0))), S.lin(*colour)))


def shaded(sea, eye, polys, much):
    """The water darker where a ship's sails lie mirrored in it: outlines in the picture, much of its light left."""
    m = sea.active_material
    co = np.empty(len(sea.data.vertices) * 3, np.float32)
    sea.data.vertices.foreach_get("co", co)
    v = (co.reshape(-1, 3) - np.array(eye.at)) @ np.array(eye.turned)
    deep = np.minimum(v[:, 2], -1e-6)
    px, py = 640 - eye.f * v[:, 0] / deep, 480 + eye.f * v[:, 1] / deep
    k = np.zeros(len(v))
    for poly in polys:
        k = np.maximum(k, np.clip(0.5 - away_from(poly, px, py) / 16.0, 0, 1))
    sea.data.attributes.new("shade", "FLOAT", "POINT").data.foreach_set("value", k.astype(np.float32))
    n = S.Net.__new__(S.Net)
    n.m, n.t, n.b = m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
    was = n.b.inputs["Base Color"].links[0].from_socket
    ragged = n.math("ADD", n.node("Attribute", attribute_name="shade").outputs["Fac"], n.math("MULTIPLY", n.math("SUBTRACT", n.noise(n.where(), 2.2, 4, 0.7, (0.4, 1.6, 1.0)), 0.5), 0.8))
    n.put(n.b.inputs["Base Color"], n.times(was, n.span(ragged, 0.35, 0.65, 1.0, much)))


def dimmed(eye, objs, canvas, blots):
    """The sails of a canvas darker where they are in the original's picture: blots (x, y, half its width, half its height, how
    much of the light it takes), soft and frayed along the weave. Call it where the ship stands at the film's start."""
    for o in objs:
        if o.active_material is not canvas:
            continue
        v = o.data.vertices
        k = np.zeros(len(v), np.float32)
        for i, p in enumerate(v):
            px, py = eye.shown(o.matrix_world @ p.co)
            k[i] = 1 - math.prod(1 - much * math.exp(-(abs((px - x) / a) ** 2.6 + abs((py - y) / b) ** 2.6)) for x, y, a, b, much in blots)
        o.data.attributes.new("dim", "FLOAT", "POINT").data.foreach_set("value", k)
    n = S.Net.__new__(S.Net)
    n.m, n.t = canvas, canvas.node_tree
    dim = n.node("Attribute", attribute_name="dim").outputs["Fac"]
    cloth = n.node("SeparateXYZ", n.colour_of("cloth")).outputs
    fray = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", cloth[0], 6.0), n.math("MULTIPLY", cloth[1], 1.1), cloth[2]).outputs[0], 1.0, 5, 0.7)
    keep = n.math("MAXIMUM", 0.0, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", dim, n.span(fray, 0.3, 0.7, 0.7, 1.25))))
    for q in list(canvas.node_tree.nodes):
        if q.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT"):
            socket = q.inputs["Base Color" if q.type == "BSDF_PRINCIPLED" else "Color"]
            n.put(socket, n.times(socket.links[0].from_socket, keep))


def quarter_gallery(r, at, wide, high):
    """The bowed gallery at the quarter, a gilt basket round its panes, on both sides."""
    for s in (1, -1):
        c = Vector((at.x, s * (abs(at.y) - 0.12), at.z))
        rib = lambda u, v: c + Vector((wide * u, s * 0.42 * math.sqrt(max(0.0, 1 - (abs(u) ** 2.2 + abs(v) ** 2.6) / 1.05)), high * v))  # noqa: E731,B023
        verts, faces, cols, rows = [], [], 14, 20
        edge = lambda a: Vector((math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a))))  # noqa: E731
        for j in range(rows + 1):
            for i in range(cols + 1):
                v = -1 + 2 * j / rows
                reach = (1 - abs(v) ** 2.6) ** (1 / 2.2)
                verts.append(rib(reach * (-1 + 2 * i / cols), v))
        faces = [(j * (cols + 1) + i, j * (cols + 1) + i + 1, (j + 1) * (cols + 1) + i + 1, (j + 1) * (cols + 1) + i) for j in range(rows) for i in range(cols)]
        r.add("panel", verts, faces)
        ring = [rib(*(edge(math.tau * k / 40) * 0.98)) for k in range(41)]
        r.tube("gilt", ring, 0.05, 8)
        for v in (-0.66, -0.34, -0.02, 0.3, 0.62):
            reach = (1 - abs(v) ** 2.6) ** (1 / 2.2)
            r.tube("gilt", [rib(reach * (-1 + 2 * i / 12), v) + Vector((0, s * 0.02, 0)) for i in range(13)], 0.03 if v != -0.02 else 0.045, 6)
        for u in (-0.55, 0.0, 0.55):
            r.tube("gilt", [rib(u, 0.62 - 1.28 * i / 10) + Vector((0, s * 0.02, 0)) for i in range(11)], 0.024, 6)


def beak(r, skin, rail, gauge=1.0, carved=False):
    """The head: carved scrolls on both bows, rails that sweep up to the figure under the bowsprit; with carved a board of carving
    fills it between the rails."""
    for s in (1, -1):
        a = skin(0.9, rail(0.9) - 0.1)
        rails = []
        for k, (z0, z1, x1) in enumerate(((-0.02, 0.02, 5.02), (-0.24, -0.22, 4.96), (-0.44, -0.5, 4.72), (-0.62, -0.72, 4.5))):
            p = skin(0.9, rail(0.9) + z0)
            q = Vector((x1, s * 0.05, rail(1) + z1))
            m = p.lerp(q, 0.55) + Vector((0, 0.12, -0.1))
            rails.append([Vector((v.x, s * abs(v.y), v.z)) for v in (p, p.lerp(m, 0.5) + Vector((0, 0.02, -0.02)), m, m.lerp(q, 0.5) + Vector((0, 0.02, -0.02)), q)])
            r.tube("gilt", [(p.x - 0.35, s * (p.y + 0.06), p.z + 0.02), (p.x, s * (p.y + 0.02), p.z), (m.x, s * (abs(m.y) + 0.05), m.z), tuple(q)], [gauge * w for w in (0.05, 0.05, 0.04, 0.035)], 8)
        for k in range(5):
            u = 0.15 + 0.17 * k
            top, low = Vector((a.x + 0.95 * u, s * (a.y * (1 - u * 0.95) + 0.06), rail(1) - 0.02 - 0.1 * math.sin(math.pi * u))), Vector((a.x + 0.72 * u, s * (a.y * (1 - u * 0.95) + 0.02), rail(1) - 0.62))
            r.tube("gilt", [top, top.lerp(low, 0.5) + Vector((0.05, 0, 0)), low], [gauge * w for w in (0.03, 0.04, 0.03)], 7)
        if carved:
            r.add("gilt", [v for line in rails for v in line], [(5 * j + i, 5 * j + i + 1, 5 * j + i + 6, 5 * j + i + 5) for j in range(1, 3) for i in range(4)])
        # Scrolls on the bow itself.
        for x, z, big in ((3.35, 1.12, 0.2), (3.05, 1.28, 0.15), (3.62, 0.86, 0.16)):
            kk = (x + 4.15) / 8.15
            line = []
            for j in range(26):
                t = math.tau * 1.6 * j / 25
                q = big * (1 - 0.8 * j / 25)
                p = skin(kk + q * math.cos(t) / 8.15, z + q * math.sin(t))
                line.append((p.x, s * (p.y + 0.03), p.z))
            r.tube("gilt", line, [0.035 * gauge * (1 - 0.5 * j / 25) for j in range(26)], 7)
    # The figure.
    r.tube("gilt", [(4.7, 0, rail(1) - 0.7), (4.95, 0, rail(1) - 0.3), (5.1, 0, rail(1) + 0.02), (5.18, 0, rail(1) + 0.2), (5.2, 0, rail(1) + 0.3)], [gauge * w for w in (0.06, 0.12, 0.13, 0.08, 0.05)], 10)
    r.tube("dark", [(3.9, 0, 0.1), (4.35, 0, 0.75), (4.8, 0, rail(1) - 0.55)], [0.1, 0.09, 0.06], 8)


def korvette_rig(r):
    brace = 56.0
    main, fore, mizzen = r.pole((459, 128), (456, 672), 0.13), r.pole((645, 138), (641, 668), 0.12), r.pole((292, 344), (292, 668), 0.075)
    for at, yards, sails in ((main, (((330, 416), (556, 433)), ((378, 249), (520, 271)), ((404, 154), (494, 167))),
                              (((338, 420), (542, 438), (318, 642), (531, 657)), ((386, 253), (514, 273), (362, 410), (546, 430)), ((410, 156), (488, 168), (398, 246), (509, 264)))),
                             (fore, (((540, 418), (738, 446)), ((572, 254), (704, 279)), ((600, 159), (686, 171))),
                              (((546, 424), (732, 449), (527, 655), (768, 646)), ((579, 258), (699, 281), (553, 408), (729, 440)), ((605, 161), (680, 172), (588, 247), (697, 270))))):
        x = at(420).x
        for k, (yard, (ha, hb, fa, fb)) in enumerate(zip(yards, sails)):
            r.sail(x, brace, yard, (ha, hb), (fa, fb), 0.2 if k else 0.12, (0.06, 0.045, 0.035)[k], (0.03, 0.05, 0.08)[k], 0.14)
        r.top(at(440), 0.24)
        r.top(at(262), 0.14)
        foot = at(664)
        for s in (1, -1):
            r.shrouds([at(436) + Vector((0.06 - 0.07 * q, s * 0.22, 0)) for q in range(4)], at(270), 10, 0.009)
            r.rope((foot.x - 1.1, s * 1.1, 1.42), at(170), 0.008)
            r.rope((foot.x - 0.9, s * 1.1, 1.42), at(255), 0.008)
    x = mizzen(420).x
    r.sail(x, brace, ((250, 371), (340, 377)), ((257, 374), (333, 380)), ((244, 470), (337, 479)), 0.2, 0.03, 0.05, 0.09)
    r.top(mizzen(486), 0.16)
    peak, clew = r.mid(207, 448, 0.1), r.mid(202, 611, 0.25)
    throat, tack = r.mid(284, 512), r.mid(283, 626)
    r.spar(throat, peak.lerp(throat, -0.03), 0.028)
    r.spar(tack, clew.lerp(tack, -0.06), 0.034)
    r.fore_and_aft((throat, peak), tack, clew, (0, 0.3, 0))
    for s in (1, -1):
        r.shrouds([(mizzen(660).x + 0.05 - 0.16 * q, s * 0.85, 1.5) for q in range(4)], mizzen(488), 9, 0.010)
    a, b = r.mid(770, 662), r.mid(1060, 486)
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.085, 0.055, 0.024], 9)
    r.tube("spar", [a.lerp(b, 0.45) + Vector((0, 0, 0.09)), b + Vector((0, 0, 0.03))], [0.04, 0.02], 8)
    for head, tack, clew in (((774, 317), (1021, 468), (919, 546)), ((708, 332), (886, 553), (790, 611))):
        head, tack, clew = r.mid(*head), r.mid(*tack), r.mid(*clew, 0.25)
        way = (tack - head).normalized()
        r.rope(head - way * 1.6, tack + way * 0.55, 0.009)
        r.fore_and_aft(head, tack, clew, (0, 0.3, 0))
    r.rope(fore(142), b, 0.008)
    r.rope(main(134), fore(166), 0.007)
    r.rope(main(262), fore(440), 0.008)
    r.rope(mizzen(352), main(440), 0.007)
    r.rope(b, (4.3, 0, 0.6), 0.009)
    p = mizzen(352)
    V.pennant(r, (p.x, 0, p.z), 0.62, 4, 0)
    # The rail round the quarterdeck.
    for s in (1, -1):
        for q in range(12):
            r.tube("gilt", [(-4.3 + 0.21 * q, s * 0.86, 1.5), (-4.3 + 0.21 * q, s * 0.86, 1.72)], 0.014, 5)
        r.tube("gilt", [(-4.35, s * 0.86, 1.72), (-1.95, s * 0.95, 1.68)], 0.022, 6)


# --- FREGATTE: a broadside at dusk ---------------------------------------------------------------------------

# Where her ports are seen, and at which frame each gun goes off: read off the original's frames.
SHOTS = ((175, 14), (243, 7), (312, 17), (374, 11), (440, 4), (500, 6), (557, 8), (612, 4), (660, 12), (715, 7))


def fregatte():
    eye = K.Eye((0, 0, 0.635), 1365, 797)
    n, px, py = K.world()
    bulk = K.drift(n, px, py, 340, 120, 0.03, 5.0, 7, 0.6, 90)
    fine = K.drift(n, px, py, 130, 22, 0.02, 11.0, 6, 0.68, 26)
    v = n.math("ADD", n.math("MULTIPLY", bulk, 0.72), n.math("MULTIPLY", fine, 0.28))
    # Darker on the left and overhead, open towards the right.
    v = n.math("ADD", v, n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", px, 640.0), 0.00006), n.math("MULTIPLY", n.math("SUBTRACT", py, 330.0), 0.00007)))
    c = K.ramp(n, v, [(0.38, (18, 17, 19)), (0.45, (30, 29, 32)), (0.52, (44, 43, 47)), (0.60, (58, 56, 59)), (0.70, (76, 73, 75))])
    red = n.math("MULTIPLY", n.math("MULTIPLY", n.span(px, 1080, 1220, 0.0, 1.0), n.math("MULTIPLY", n.span(py, 380, 420, 0.0, 1.0), n.span(py, 470, 515, 1.0, 0.0))), n.span(fine, 0.38, 0.6, 0.3, 1.0))
    c = n.mix(n.math("MULTIPLY", red, 0.75), c, S.lin(92, 74, 76))
    c = n.mix(n.span(py, 700, 800, 0.0, 0.5), c, S.lin(38, 38, 42))
    K.behind(n, c, (54, 62, 64), (66, 66, 74), 0.36)
    K.sun((-0.75, -1.0, 0.72), 1.25, (255, 238, 236), 22.0).visible_glossy = False

    tiles = [O.Tile(17.0, 1.7, 185, 0.016, 1), O.Tile(6.7, 0.5, 160, 0.007, 2)]
    sea = O.sea(eye.o, [], (4, 44, 39), (12, 80, 68), (13, 56, 50), tiles, 14.0, 1.12, 640, 1200, haze_from=20, haze_reach=160, haze_most=0.8, rough=0.2, ripple=0.5, crest=(50, 118, 102), swell=0.26)
    # The coast behind her, low and dark.
    coast = K.rock_face("m_coast", (30, 28, 26), (52, 46, 42), 14.0, haze=((40, 38, 40), 0.35))
    warm = K.rock_face("m_warm_coast", (74, 40, 26), (150, 84, 44), 9.0, haze=((60, 44, 40), 0.3))
    K.rock(eye, [(800, 776), (826, 762), (852, 757), (872, 760), (890, 772), (905, 790), (912, 796)], [(800, 798.5), (912, 798.5)], 40, warm, 6, 0.2, 160, 60, 200, 0.05, 0.8)
    K.rock(eye, [(560, 790), (600, 764), (660, 752), (720, 748), (800, 760), (850, 768), (905, 752), (940, 744), (985, 752), (1030, 757), (1080, 768), (1160, 766), (1220, 752), (1300, 748), (1360, 756)], [(560, 797.5), (1360, 797.5)], 90, coast, 4, 0.2, 400, 70, 260, 0.05, 0.8)

    ship = K.Rig(eye, (-1.884, 16.341, 0), 27.39, 9, 1.0)
    hull = dict(aft=-5.3, fore=3.75, beam=1.2, rail=(1.22, 0.3, 0.05), ports=(0, 0, 0, 0.5), full=2.5, stern=0.45, rake=0.5, knee=0.0, tumble=0.1)
    hull["top"] = K.rail_from(ship, hull, ((-40, 694), (120, 710), (241, 723), (252, 741), (408, 746), (420, 765), (562, 764), (572, 752), (700, 749), (800, 744)), -1.1)
    skin, rail = V.loft(ship, hull)
    ship.by["rail"] = ship.by.pop("spar")
    ports = [ship.mid(x, 822, -1.18) for x, _ in SHOTS]
    K.guns(ship, skin, hull, [(p.x, 0.43) for p in ports], (0.19, 0.2), True, 0.2)
    side = V.timber("m_fregatte", ((0, (22, 17, 14)), (0.12, (40, 27, 20)), (0.25, (160, 150, 158)), (0.45, (28, 21, 17)), (0.62, (44, 30, 23)), (0.66, (28, 20, 16)), (0.9, (48, 32, 24)), (1.0, (56, 37, 26))), 6.0)
    gilt = V.plain("m_carved", (176, 168, 112), 0.45, 0.75, 0.0)
    stern_windows(ship, skin, hull)
    beak(ship, skin, rail, 0.7, True)
    # The waist's balusters.
    for s in (1, -1):
        a, b = ship.mid(424, 768, -1.15).x, ship.mid(602, 768, -1.15).x
        for x in np.linspace(a, b, 25):
            p = skin((x - hull["aft"]) / (hull["fore"] - hull["aft"]), 1.0)
            ship.tube("gilt", [(x, s * (p.y + 0.05), 0.93), (x, s * (p.y + 0.06), 1.0), (x, s * (p.y + 0.05), 1.1)], [0.014, 0.022, 0.014], 6)
    turning = fregatte_rig(ship)
    sails = V.canvas((184, 178, 181), 0.12, 0.7)
    trim = V.plain("m_trim", (92, 66, 44), 0.35)
    afloat = K.Afloat(ship, K.laid(ship, woods(sails, side, gilt=gilt, rail=trim, lid=V.plain("m_port_lid", (150, 96, 60), 0.3), frame=V.plain("m_port_frame", (44, 32, 26), 0.3), panel=V.plain("m_stern", (62, 34, 24), 0.4),
                                               spar=V.plain("m_spar", (44, 34, 28), 0.4, stretch=(1, 1, 0.3)), cloth_dim=V.canvas((122, 108, 100), 0.10, 0.6), flag=V.plain("m_pale_flag", (150, 132, 128), 0.2), glass=K.shining((84, 44, 28), 0.16, "m_panes"))), turning)
    # The mizzen's sails, which the light would only graze, have some of their own.
    aft = bpy.data.collections.new("mizzen")
    for o in afloat.objs:
        if o.name.startswith("cloth@mizzen"):
            aft.objects.link(o)
    K.sun((0.35, -1.0, 0.4), 0.85, (255, 244, 244), 22.0).light_linking.receiver_collection = aft
    # The shadow of the mast and its top on the mainsails.
    dimmed(eye, afloat.objs, sails, [(395, 530, 52, 62, 0.62), (440, 545, 48, 50, 0.4), (420, 418, 62, 42, 0.5), (392, 640, 34, 130, 0.5), (430, 690, 60, 40, 0.3), (380, 330, 26, 80, 0.25)])
    other = consort(eye)

    lit = []
    glow = ship.mid(108, 694, -0.55)
    for p, power, on in (((-4.9, -0.35, 1.7), 12.0, None), (glow, 24.0, aft), ((3.35, -0.1, 1.62), 0.5, None)):
        o = K.lamp(ship.place @ Vector(p), power, (255, 122, 44), 0.12)
        o.data.specular_factor, o.light_linking.receiver_collection = 0.25, on
        lit.append((o, power, Vector(p)))
    smoke = K.puffs("m_gunsmoke", (118, 114, 120), (54, 52, 56), 0.5)
    fire, core = K.puffs("m_flash", (255, 180, 90), (255, 120, 40)), K.shining((255, 206, 130), 3.0, "m_core")
    guns = []
    for q, (p, (_, start)) in enumerate(zip(ports, SHOTS)):
        k = (p.x - hull["aft"]) / (hull["fore"] - hull["aft"])
        muzzle = Vector((p.x, -(skin(k, 0.43).y + 0.24), 0.43))
        light = K.lamp(ship.place @ (muzzle + Vector((0, -0.05, 0.02))), 0.0, (255, 170, 96), 0.05)
        light.data.specular_factor = 0.25
        cards = [K.card(eye, smoke, 3.7 * q + 1.9 * j) for j in range(5)]
        guns.append((start, muzzle, light, cards, K.card(eye, fire, 50.0 + q), M.put(*ball(0.035), core, "core", True)))
    to_eye = (eye.at - ship.place @ Vector((-1, -1.4, 0.5))).normalized()

    def animate(k, f):
        swung = cycle(k, 1)
        afloat.to(tide(k, (-0.24, 0.18), (0.62, -0.04)), tide(k, (0.556, -0.277)), tide(k, (0.027, -0.019), (-0.011,)), tide(k, (-0.02,), (0.2,)), main=-9.0 * swung, fore=-6.0 * swung)
        other.to(1.15 * swung)
        O.roll(sea, eye.o, 6.0 * k, (), 0.25, 6.0)
        for i, (o, power, p) in enumerate(lit):
            o.data.energy = power * (1 + 0.12 * cycle(k, 5 + 2 * i, i) + 0.08 * cycle(k, 11, 2 * i))
            o.location = afloat.m @ p
        m = afloat.m
        for start, muzzle, light, cards, flash, heart in guns:
            t = f - start
            power = {0: 1.0, 1: 1.0, 2: 0.8, 3: 0.55, 4: 0.3, 5: 0.12}.get(t, 0.0)
            at = m @ muzzle
            light.location, light.data.energy = at, 26.0 * power
            heart.matrix_world = Matrix.Translation(at) @ Matrix.Scale(max(0.01, 1.3 * power), 4)
            heart.hide_render = power < 0.25
            K.aged(flash, at + to_eye * 0.12, 0.3, 0.08 + 0.2 * t if 0 <= t < 4 else -1)
            for j, o in enumerate(cards):
                # Thrown out of the port, then hanging along her side and drifting aft and up.
                old = (t - 1 - 0.8 * j) / 28.0
                grown = 1 - math.exp(-5.5 * max(0.0, old))
                way = Vector((-0.16 * old + 0.13 * math.sin(2.1 * j + start), -0.12 - 0.22 * grown - 0.05 * j, 0.02 + 0.30 * old + 0.10 * math.cos(1.7 * j)))
                K.aged(o, m @ (muzzle + way) + to_eye * 0.05 * j, 0.2 + 0.46 * grown + 0.14 * old, old)
    return animate


def ball(r, n=10):
    verts = [(r * math.sin(math.pi * j / n) * math.cos(math.tau * i / (2 * n)), r * math.sin(math.pi * j / n) * math.sin(math.tau * i / (2 * n)), r * math.cos(math.pi * j / n)) for j in range(n + 1) for i in range(2 * n)]
    return verts, [(j * 2 * n + i, j * 2 * n + (i + 1) % (2 * n), (j + 1) * 2 * n + (i + 1) % (2 * n), (j + 1) * 2 * n + i) for j in range(n) for i in range(2 * n)]


def stern_windows(r, skin, spec):
    """The gallery at the quarter: a row of arched windows over a row of low ones, in pale gilt."""
    long = spec["fore"] - spec["aft"]
    seen = lambda px: max(r.mid(px, 790, -1.25).x, spec["aft"] + 0.02)  # noqa: E731

    def on(x, z, out, s):
        p = skin((x - spec["aft"]) / long, min(z, 1.1))
        return Vector((x, s * (p.y + out), z))

    for s in (1, -1):
        # The gallery stands out from the side; its windows stand where the original's are seen.
        x0, x1 = seen(4), seen(140)
        box = lambda key, z0, z1, out: r.add(key, [on(x, z, o, s) for x in np.linspace(x0, x1, 9) for z, o in ((z0, 0.0), (z0, out), (z1, out), (z1, 0.0))],  # noqa: E731,B023
                                             [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(8) for j in range(4)] + [(0, 1, 2, 3), (32, 33, 34, 35)])
        for z0, z1, out in ((0.28, 0.36, 0.22), (0.66, 0.71, 0.22), (1.08, 1.15, 0.24)):
            box("rail", z0, z1, out)
        for z0, z1, out in ((0.36, 0.66, 0.16), (0.71, 1.08, 0.18)):
            box("panel", z0, z1, out)
        for places, z0, z1, wide, out, arch, gauge in (((40, 66, 92, 118), 0.76, 0.98, 21, 0.19, 0.08, 0.03), ((28, 80, 127), 0.42, 0.61, 38, 0.17, 0.0, 0.026)):
            for px in places:
                x, w = seen(px), (seen(px + wide / 2) - seen(px - wide / 2)) / 2
                r.add("glass", [on(x - w, z0, out + 0.01, s), on(x + w, z0, out + 0.01, s), on(x + w, z1, out + 0.01, s), on(x - w, z1, out + 0.01, s)], [(0, 1, 2, 3)])
                rim = [(x - w, z0), (x + w, z0), (x + w, z1)] + ([(x + w * math.cos(a), z1 + arch * math.sin(a)) for a in np.linspace(0.3, math.pi - 0.3, 7)] if arch else []) + [(x - w, z1), (x - w, z0)]
                r.tube("gilt", [on(a, b, out + 0.02, s) for a, b in rim], gauge, 6)
                r.tube("gilt", [on(x, z0, out + 0.02, s), on(x, z1 + arch * 0.8, out + 0.02, s)], 0.014, 5)
                r.tube("gilt", [on(x - w, (z0 + z1) / 2, out + 0.02, s), on(x + w, (z0 + z1) / 2, out + 0.02, s)], 0.014, 5)
                if arch:
                    # A carved post at each side.
                    for u in (-1.0, 1.0):
                        q = x + u * w * 1.28
                        r.tube("gilt", [on(q, z0 - 0.02, out + 0.03, s), on(q, (z0 + z1) / 2, out + 0.05, s), on(q, z1 + 0.02, out + 0.03, s)], [0.03, 0.016, 0.026], 6)
        # The rail of the poop.
        for x in np.linspace(-5.25, -3.0, 21):
            p = skin((x - spec["aft"]) / long, 1.2)
            top = spec["top"]((x - spec["aft"]) / long)
            r.tube("gilt", [(x, s * p.y, top), (x, s * p.y, top + 0.17)], 0.014, 5)
        ends = [(x, s * skin((x - spec["aft"]) / long, 1.2).y, spec["top"]((x - spec["aft"]) / long) + 0.18) for x in (-5.25, -4.2, -3.0)]
        r.tube("gilt", ends, 0.024, 6)


def fregatte_rig(r):
    brace = -70.0
    main, fore, mizzen = r.pole((393, 160), (369, 760), 0.08), r.pole((640, 255), (642, 765), 0.075), r.pole((172, 322), (140, 720), 0.06)
    behind_ = 0.15
    # The yards of the main and the fore mast swing round their masts, so they are braced as the original's: the port end the farther.
    swinging = -31.0
    x, r.group = main(460).x, "main"
    r.sail(x, swinging, ((296, 264), (524, 247)), ((314, 265), (503, 252)), ((247, 458), (556, 440)), 0.12, 0.035, 0.03, behind_)
    r.sail(x, swinging, ((238, 474), (566, 447)), ((252, 479), (557, 454)), ((221, 733), (593, 744)), 0.12, 0.05, 0.02, behind_)
    x, r.stuff, r.group = fore(500).x, "cloth_dim", "fore"
    r.sail(x, swinging, ((540, 350), (744, 327)), ((570, 349), (736, 334)), ((548, 490), (786, 482)), 0.12, 0.035, 0.03, behind_)
    r.sail(x, swinging, ((548, 508), (804, 492)), ((560, 512), (797, 499)), ((560, 748), (824, 742)), 0.12, 0.05, 0.02, behind_)
    r.stuff, r.group = "cloth", "mizzen"
    x = mizzen(440).x
    r.sail(x, brace, ((122, 391), (218, 371)), ((131, 390), (208, 375)), ((118, 494), (227, 511)), 0.16, 0.026, 0.05, behind_)
    for at, row, big in ((main, 452, 0.2), (fore, 497, 0.19), (mizzen, 520, 0.14)):
        r.top(at(row), big)
    # The mizzen's long yard with its sail.
    a, b = r.mid(98, 450, 0.1), r.mid(224, 660, 0.1)
    r.spar(a, b, 0.035)
    r.fore_and_aft((r.mid(222, 657, 0.12), r.mid(100, 455, 0.12)), r.mid(214, 716, 0.12), r.mid(69, 714, 0.12), (0, 0.3, 0))
    r.group = ""
    # The bowsprit, the small mast on its end and the two sails there.
    foot, end = r.mid(778, 760), r.mid(893, 630)
    r.tube("spar", [foot, foot.lerp(end, 0.5), end], [0.1, 0.07, 0.045], 9)
    r.tube("spar", [end, r.mid(892, 560), r.mid(891, 496)], [0.04, 0.03, 0.014], 8)
    r.top(end + Vector((0, 0, 0.04)), 0.13)
    x, r.stuff = end.x, "cloth_dim"
    r.sail(x, brace, ((852, 575), (946, 547)), ((862, 574), (938, 552)), ((846, 676), (984, 700)), 0.12, 0.022, 0.05, 0.05)
    r.sail(x - 0.5, brace, ((826, 690), (986, 706)), ((832, 694), (976, 710)), ((826, 752), (912, 753)), 0.10, 0.028, 0.04, 0.05)
    for a, b in ((fore(270), r.mid(892, 500)), (fore(497), foot.lerp(end, 0.7)), (main(170), fore(330)), (main(452), fore(700)), (mizzen(330), main(470)), (end, Vector((3.9, 0, 0.35))), (r.mid(98, 452, 0.1), mizzen(335))):
        r.rope(a, b, 0.009)
    for at, row, side, deck, back in ((main, 460, 1.12, 1.24, 1.0), (fore, 503, 1.02, 1.2, 0.95), (mizzen, 524, 0.98, 1.5, 0.7)):
        for s in (1, -1):
            base = at(748).x
            r.shrouds([(base + 0.02 - back * q / 5, s * side, deck) for q in range(6)], at(row), 14, 0.011)
    for at, row, long in ((mizzen, 338, 0.75), (main, 196, 0.8), (fore, 300, 0.7)):
        p = at(row)
        V.pennant(r, (p.x, 0, p.z), long, 4, 0)
    return {"main": (main(460).x, 0.0), "fore": (fore(500).x, 0.0)}


def consort(eye):
    """The ship of her fleet that comes on beyond, bow to us."""
    r = K.Rig(eye, eye.lie(1150, 823), -93.0, 21, 2.4, 1.1)
    hull = dict(aft=-4.2, fore=3.8, beam=1.1, rail=(0.98, 0.3, 0.12), ports=(-3.0, 0.8, 8, 0.6), full=2.6, rake=0.5, knee=0.0, lantern=False)
    skin, rail = V.loft(r, hull)
    beak(r, skin, rail, 0.9, True)
    x = 1.9
    brace = 8.0
    r.mast((x, 0, 0.6), (x, 0, r.across(1135, 492, x, brace).z), 0.12)
    r.sail(x, brace, ((1080, 508), (1180, 501)), ((1086, 510), (1174, 504)), ((1072, 560), (1194, 555)), 0.2, 0.035, 0.05, 0.16)
    r.sail(x, brace, ((1062, 562), (1204, 555)), ((1072, 564), (1195, 558)), ((1050, 652), (1214, 648)), 0.22, 0.045, 0.05, 0.16)
    r.sail(x, brace, ((1040, 656), (1222, 650)), ((1050, 658), (1212, 654)), ((1031, 772), (1206, 768)), 0.16, 0.06, 0.03, 0.16)
    x = -1.0
    r.mast((x, 0, 0.6), (x, 0, r.across(1147, 486, x, brace).z), 0.12)
    for yard, head, foot in ((((1098, 498), (1198, 494)), ((1104, 501), (1190, 498)), ((1090, 560), (1206, 556))), (((1078, 562), (1222, 558)), ((1088, 565), (1214, 561)), ((1070, 654), (1226, 650))), (((1060, 657), (1240, 652)), ((1070, 660), (1232, 656)), ((1060, 772), (1258, 778)))):
        r.sail(x, brace, yard, head, foot, 0.2, 0.045, 0.05, 0.16)
    a = Vector((3.4, 0, 0.9))
    b = r.across(1236, 696, 5.6)
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.1, 0.06, 0.03], 8)
    r.rope(Vector((1.9, 0, r.across(1135, 520, 1.9, brace).z)), b, 0.012)
    side = V.timber("m_consort", ((0, (30, 22, 18)), (0.2, (54, 38, 28)), (0.5, (120, 104, 96)), (0.72, (44, 32, 26))), 6.0)
    gilt = bpy.data.materials["m_carved"]
    objs = K.laid(r, woods(V.canvas((206, 197, 197), 0.17, 0.65), side, gilt=gilt))
    return K.Afloat(r, objs)


# --- GALEONE: under the sun ----------------------------------------------------------------------------------

# The gulls' rounds about her, solved from the original's frames: the middle, how wide, how high, where each is at the start. All go
# once round in the film.
GULLS = ((-0.84, 9.5, 2.74, 4.78, 4.20), (-0.79, 9.5, 2.79, 4.86, 4.91), (-0.04, 9.5, 2.35, 5.38, 5.75), (-0.92, 9.5, 2.79, 5.24, 0.37), (-0.47, 9.43, 3.08, 4.44, 0.32),
         (-1.1, 9.5, 2.54, 4.37, 1.60), (-0.15, 9.5, 2.63, 5.81, 2.96))


def along_line(line, t):
    """The point a share t of the way along a line of the picture."""
    far = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(line, line[1:])])])
    return Vector([float(np.interp(t * far[-1], far, c)) for c in zip(*line)])


class Castled:
    """A hull with a castle: narrow at the stern post under a flat stern that stands out over it, her rail stepped up aft. Its steps and
    everything painted on her side are given by where they are seen. post, square and stem are where the stern post, the flat stern
    and the bow stand; aft and waist half the breadth over the height, at the stern and amidships; over how high the flat stern
    starts; side the one that is seen, 1 port and -1 starboard."""

    def __init__(self, r, rail, post, square, stem, aft, waist, over, side=1):
        self.r, self.post, self.square, self.stem, self.aft, self.waist, self.over, self.side = r, post, square, stem, aft, waist, over, side
        self.tops = [self.on(*p) for p in rail]
        self.ks = [self.along(p) for p in self.tops]

    def ends(self, z):
        aft = float(np.interp(z, (self.over - 0.16, self.over), (self.post, self.square))) - 0.05 * max(0.0, z - self.over)
        return aft, self.stem + 0.18 * max(0.0, z) ** 1.4

    def skin(self, k, z):
        a, b = self.ends(z)
        w0, w1 = (float(np.interp(z, *zip(*t))) for t in (self.aft, self.waist))
        s = 1 - (1 - min(1.0, max(0.0, k) / 0.42)) ** 2
        bow = max(0.0, 1 - max(0.0, (k - 0.62) / 0.38) ** 2.8) ** 0.8
        return Vector((a + (b - a) * k, max(0.015, (w0 + (w1 - w0) * s) * bow), z))

    def along(self, p):
        a, b = self.ends(p.z)
        return min(1.0, max(0.0, (p.x - a) / (b - a)))

    def on(self, px, py, out=0.0):
        """The point of her side seen at a point of the picture."""
        y = 0.5 * self.side
        for _ in range(8):
            p = self.r.mid(px, py, y)
            y = 0.5 * y + 0.5 * self.side * self.skin(self.along(p), p.z).y
        p = self.r.mid(px, py, y)
        return p + Vector((0, out * self.side, 0))

    def top(self, k):
        return float(np.interp(k, self.ks, [p.z for p in self.tops]))

    def build(self):
        r, rows = self.r, 34
        ks = sorted(set(np.linspace(0, 1, 90).tolist() + self.ks))
        for s in (1, -1):
            verts, extra = [], []
            for k in ks:
                for j in range(rows + 1):
                    p = self.skin(k, -0.4 + (self.top(k) + 0.4) * j / rows)
                    verts.append((p.x, p.y * s, p.z))
                    extra.append((p.x + 9 * s, p.z, p.z / 2.0))
            n = rows + 1
            r.add("hull", verts, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(ks) - 1) for j in range(rows)], extra)
            line = [self.skin(k, self.top(k)) for k in ks]
            r.tube("frame", [(p.x, p.y * s, p.z) for p in line], 0.022, 6)
        # The flat stern, and the decks.
        zs = np.linspace(-0.4, self.top(0), 30)
        ring = [self.skin(0, z) for z in zs]
        for key, below in (("counter", True), ("panel", False)):
            r.add(key, [(p.x, p.y * s, p.z) for s in (1, -1) for p in ring], [(j, j + 1, 31 + j, 30 + j) for j in range(29) if (zs[j] < self.over) == below])
        deck = [(p.x, p.y * s * 0.98, p.z - 0.10) for p in (self.skin(k, self.top(k)) for k in ks) for s in (1, -1)]
        r.add("deck", deck, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ks) - 1)])

    def back(self, px, py, out=0.0):
        """The point of the flat stern seen at a point of the picture."""
        p = self.r.across(px, py, self.square)
        p = self.r.across(px, py, self.ends(p.z)[0] - out)
        return p

    def strip(self, key, upper, lower, out=0.012, steps=36, place=None, rows=1):
        """A band between two lines of the picture (each a list of points), laid on her side; a broad one takes some rows to follow it."""
        place = place or self.on
        c = rows + 1
        verts = [place(*along_line(upper, i / steps).lerp(along_line(lower, i / steps), j / rows), out) for i in range(steps + 1) for j in range(c)]
        self.r.add(key, verts, [(c * i + j, c * i + j + 1, c * i + c + j + 1, c * i + c + j) for i in range(steps) for j in range(rows)])

    def cells(self, upper, lower, count, shapes, out=0.02, gap=0.0, place=None, power=1.0):
        """What is painted count times along a band: shapes are (key, corners), a corner how far along its cell (0 to 1) and how far
        down; power over 1 makes the cells smaller towards the band's start, as they look farther off."""
        place = place or self.on
        for i in range(count):
            a, b = ((i + gap / 2) / count) ** power, ((i + 1 - gap / 2) / count) ** power
            for key, corners in shapes:
                pts = [along_line(upper, a + (b - a) * u).lerp(along_line(lower, a + (b - a) * u), v) for u, v in corners]
                self.r.add(key, [place(*p, out) for p in pts], [tuple(range(len(pts)))])


def galeone():
    eye = K.Eye((0, 0, 0.188), 1203, 815)
    n, px, py = K.world()
    # Broad strokes of cloud across a blue sky, the sun with its rings behind the sails.
    broad = K.drift(n, px, py, 620, 330, 0.36, 6.0, 5, 0.52, 260)
    wisp = K.drift(n, px, py, 420, 60, 0.5, 14.0, 6, 0.62, 80)
    v = n.math("ADD", n.math("MULTIPLY", broad, 0.84), n.math("MULTIPLY", wisp, 0.16))
    v = n.math("ADD", v, n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", py, 420.0), 0.00018), n.math("MULTIPLY", n.math("SUBTRACT", px, 560.0), 0.00003)))
    c = K.ramp(n, v, [(0.36, (104, 142, 190)), (0.46, (114, 152, 200)), (0.54, (138, 175, 219)), (0.62, (162, 196, 230)), (0.74, (190, 215, 239))])
    dx, dy = n.math("SUBTRACT", px, 735.0), n.math("SUBTRACT", py, 190.0)
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy)))
    c = n.mix(n.span(off, 120.0, 236.0, 0.5, 0.0), c, S.lin(204, 214, 196))
    for r_, wide, much in ((176.0, 9.0, 0.07), (206.0, 14.0, 0.10), (228.0, 8.0, 0.06)):
        ring = n.span(n.math("ABSOLUTE", n.math("SUBTRACT", off, r_)), 0.0, wide, much, 0.0)
        c = n.mix(ring, c, S.lin(226, 230, 206))
    ray = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", n.math("ARCTAN2", dy, dx), 2.2), 3.0, 0.0).outputs[0], 1.0, 4, 0.6)
    glow = n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", n.math("MAXIMUM", n.math("SUBTRACT", off, 46.0), 0.0), -60.0)), n.span(ray, 0.3, 0.7, 0.75, 1.15))
    c = n.mix(n.math("MINIMUM", glow, 1.0), c, S.lin(250, 251, 246))
    K.behind(n, c, (158, 188, 220), (120, 156, 208), 0.62)
    K.sun((0.10, 1.0, 0.62), 3.4, (255, 246, 226), 2.0).visible_glossy = False
    K.sun((-0.9, -1.0, 0.75), 2.5, (255, 240, 214), 8.0).visible_glossy = False

    tiles = [O.Tile(13.0, 4.4, 80, 0.062, 1, chop=0.5, shortest=0.14), O.Tile(3.7, 0.7, 120, 0.0035, 2)]
    sea = O.sea(eye.o, [], (0, 48, 68), (2, 112, 106), (18, 104, 102), tiles, 30.0, 1.15, 760, 1200, haze_from=60, haze_reach=900, haze_most=0.6, rough=0.08, ripple=0.22, crest=(74, 186, 168), swell=0.3)
    next(q for q in sea.active_material.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.2
    sea.location.z = -0.09

    cliff = K.rock_face("m_cliff", (112, 105, 90), (180, 168, 144), 5.0, haze=((130, 140, 150), 0.12))
    K.rock(eye, [(860, 806), (890, 780), (910, 745), (950, 706), (1000, 682), (1046, 652), (1058, 660), (1100, 625), (1140, 600), (1168, 580), (1190, 574), (1218, 577), (1240, 600), (1262, 640), (1290, 670), (1340, 700)],
           [(860, 816.5), (1340, 816.5)], 26, cliff, 4.0, 0.10, 420, 170, 70, 0.10, 0.5)
    far = K.rock_face("m_far_cliff", (104, 108, 110), (146, 148, 146), 9.0, haze=((126, 144, 164), 0.35))
    K.rock(eye, [(-60, 775), (0, 764), (22, 737), (52, 728), (92, 740), (130, 742), (166, 762), (204, 750), (244, 748), (272, 766), (330, 790), (420, 806)], [(-60, 816), (420, 816)], 40, far, 9.0, 0.08, 360, 130, 130, 0.10, 0.45)

    ship = K.Rig(eye, (-1.256, 9.502, 0), 121.378, 17, 0.8, 1.0, 6.671, -0.23)
    hull = Castled(ship, [(808, 449), (691, 505), (689, 517), (644, 541), (640, 556), (604, 572), (572, 586), (560, 602), (546, 636), (482, 652), (470, 690), (404, 694), (398, 702), (322, 700)], -4.0, -4.26, 4.49,
                  ((-0.4, 0.05), (0.0, 0.12), (0.4, 0.22), (0.8, 0.36), (0.9, 0.49), (1.125, 0.47), (1.54, 0.43), (1.95, 0.40), (2.4, 0.38)),
                  ((-0.4, 0.46), (0.0, 0.58), (0.4, 0.66), (0.8, 0.65), (1.1, 0.58), (1.5, 0.50), (2.4, 0.42)), 0.88)
    hull.build()
    galeone_paint(ship, hull)
    galeone_rig(ship, hull)
    side = V.timber("m_galeone", ((0, (232, 216, 186)), (0.035, (226, 210, 180)), (0.05, (34, 30, 26)), (0.07, (96, 90, 78)), (0.42, (92, 85, 72)), (0.47, (104, 88, 64)), (0.8, (96, 80, 56)), (1.2, (84, 70, 50))), 9.0)
    dull = lambda name, colour, vary=0.35: V.plain(name, colour, vary)  # noqa: E731
    stuff = woods(V.canvas((228, 210, 172), 0.42, 0.8), side, frame=dull("m_beam", (74, 62, 46)), panel=dull("m_stern", (124, 100, 66), 0.5), counter=dull("m_counter", (52, 44, 32), 0.4), deck=dull("m_planks", (120, 98, 68)), lid=dull("m_lid", (158, 78, 38)), dark=dull("m_hole", (12, 11, 10), 0.1),
                  spar=V.plain("m_spar", (124, 108, 84), 0.4, stretch=(1, 1, 0.3)), rope=dull("m_rope", (58, 52, 44)), wale=dull("m_wale", (122, 94, 60)), rudder=dull("m_rudder", (112, 88, 62)), red=dull("m_red", (136, 40, 26), 0.25), blue=dull("m_blue", (62, 62, 176), 0.25),
                  vermilion=dull("m_vermilion", (206, 66, 34), 0.25), violet=dull("m_violet", (112, 66, 158), 0.25), lime=dull("m_lime", (168, 190, 62), 0.25), gold=dull("m_gold", (196, 190, 78), 0.25), pale=dull("m_pale", (190, 184, 168), 0.25), black=dull("m_black", (28, 25, 24), 0.2),
                  slate=dull("m_slate", (70, 68, 82), 0.25), iron=V.plain("m_iron", (26, 26, 28), 0.2, 0.5, 0.4), furl=V.canvas((236, 224, 196), 0.2, 0.5), flag=dull("m_flag", (190, 170, 120), 0.2))
    afloat = K.Afloat(ship, K.laid(ship, stuff))
    for o in afloat.objs:
        # The sails take nothing of the sun from each other.
        o.visible_shadow = not o.name.startswith("cloth")
    birds = [Gull(*q) for q in GULLS]

    def animate(k, f):
        afloat.to(0.0, tide(k, (-0.651, 0.537, 0.171, 0.105)), tide(k, (-0.008, 0.014, 0.009)))
        O.roll(sea, eye.o, 8.0 * k, (), 0.25, 8.0)
        for b in birds:
            b.to(k)
    return animate


class Gull:
    """A gull that goes round and round, a body and two wings of two joints each."""

    def __init__(self, x, y, wide, high, start, span=0.30):
        self.round, self.span = (x, y, wide, high, start), span
        self.o = M.put(self.shape(0.0), [(0, 1, 2), (0, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11), (5, 12, 6), (9, 13, 10)], bpy.data.materials.get("m_gull") or V.plain("m_gull", (44, 48, 60), 0.2), "gull", False)

    def shape(self, beat):
        """The nose along +x; beat -1 to 1, the wings down to up."""
        up, tip = 0.42 * beat + 0.10, 0.7 * beat - 0.25
        s = self.span / 2
        out = [(0.38 * s, 0, 0), (0.0, 0.07 * s, 0.03 * s), (-0.42 * s, 0, 0.01 * s), (0.0, -0.07 * s, 0.03 * s)]
        for side in (1, -1):
            j = Vector((0.06 * s, side * 0.48 * s * math.cos(up), 0.48 * s * math.sin(up)))
            out += [(0.16 * s, side * 0.05 * s, 0.02 * s), tuple(j + Vector((0.10 * s, 0, 0))), tuple(j + Vector((-0.14 * s, 0, 0))), (-0.14 * s, side * 0.05 * s, 0.02 * s)]
        for side in (1, -1):
            out.append((-0.12 * s, side * (0.48 * s * math.cos(up) + 0.55 * s * math.cos(tip)), 0.48 * s * math.sin(up) + 0.55 * s * math.sin(tip)))
        return out

    def to(self, k):
        x, y, wide, high, start = self.round
        a = start - math.tau * k
        self.o.data.vertices.foreach_set("co", np.array(self.shape(math.sin(math.tau * (9 * k) + 5 * start)), np.float32).ravel())
        self.o.data.update()
        # Along its round, leaning into it.
        way = math.atan2(math.cos(a), math.sin(a))
        self.o.matrix_world = Matrix.Translation((x + wide * math.cos(a), y - wide * math.sin(a), high)) @ Matrix.Rotation(way, 4, "Z") @ Matrix.Rotation(0.35, 4, "X")


def galeone_paint(r, hull):
    """The bands of colour along her castle, her ports, the flat stern."""
    # The lozenges under the poop's rail.
    up, low = [(692, 506), (808, 451)], [(690, 520), (804, 484)]
    hull.strip("frame", up, low)
    hull.cells(up, low, 10, [("lime", ((0.62, 0.06), (1.12, 0.06), (0.5, 0.94), (0.0, 0.94)))], power=1.06)
    # Panels with a red heart.
    for up, low, count, power in (([(646, 543), (804, 485)], [(646, 557), (801, 516)], 7, 1.08), ([(482, 653), (546, 637), (600, 626), (660, 612), (786, 584)], [(480, 668), (552, 656), (600, 645), (660, 634), (781, 615)], 11, 1.25)):
        hull.strip("black", up, low)
        hull.cells(up, low, count, [("pale", ((0.05, 0.10), (0.92, 0.10), (0.92, 0.20), (0.05, 0.20))), ("pale", ((0.05, 0.80), (0.92, 0.80), (0.92, 0.90), (0.05, 0.90))), ("pale", ((0.05, 0.1), (0.12, 0.1), (0.12, 0.9), (0.05, 0.9))),
                                   ("pale", ((0.85, 0.1), (0.92, 0.1), (0.92, 0.9), (0.85, 0.9))), ("red", ((0.32, 0.32), (0.68, 0.32), (0.68, 0.7), (0.32, 0.7)))], 0.022, power=power)
    # Blue and vermilion, each field cut across.
    up, low = [(562, 603), (580, 588), (606, 577), (660, 562), (803, 520)], [(562, 612), (582, 597), (606, 587), (660, 578), (802, 543)]
    hull.strip("frame", up, low)
    hull.cells(up, low, 11, [("blue", ((0.06, 0.05), (0.94, 0.05), (0.06, 0.95))), ("vermilion", ((0.94, 0.12), (0.94, 0.95), (0.14, 0.95)))], power=1.08)
    # The hourglasses.
    up, low = [(470, 672), (548, 660), (640, 641), (778, 617)], [(468, 700), (548, 688), (640, 668), (772, 654)]
    hull.strip("frame", up, low)
    hull.cells(up, low, 9, [("slate", ((0.06, 0.04), (0.94, 0.04), (0.94, 0.96), (0.06, 0.96)))], 0.02, power=1.25)
    hull.cells(up, low, 9, [("gold", ((0.16, 0.08), (0.84, 0.08), (0.55, 0.5), (0.45, 0.5))), ("gold", ((0.45, 0.5), (0.55, 0.5), (0.86, 0.94), (0.14, 0.94)))], 0.028, power=1.25)
    # Ports in two rows, their lids thrown open, the guns run out.
    for x0, z, count in ((-2.276, 0.445, 7), (-2.615, 0.857, 6)):
        for i in range(count):
            x = x0 + 1.165 * i
            k = (x - hull.ends(z)[0]) / (hull.ends(z)[1] - hull.ends(z)[0])
            p, q = hull.skin(k, z), hull.skin(k + 0.01, z)
            for s in (1, -1):
                turn = math.atan2(s * (q.y - p.y), q.x - p.x)
                r.box("frame", (p.x, s * p.y, z - 0.04), (0.28, 0.05, 0.36), turn)
                r.box("dark", (p.x, s * (p.y + 0.015), z - 0.04), (0.23, 0.05, 0.30), turn)
                r.tube("iron", [(p.x, s * (p.y - 0.1), z - 0.08), (p.x, s * (p.y + 0.30), z - 0.07), (p.x, s * (p.y + 0.31), z - 0.07), (p.x, s * (p.y + 0.36), z - 0.065)], [0.06, 0.046, 0.062, 0.056], 12)
                out = Vector((-math.sin(turn), math.cos(turn), 0)) * s
                along = Vector((math.cos(turn), math.sin(turn), 0))
                a = Vector((p.x, s * p.y, z + 0.14))
                up_ = Vector((0, 0, 0.022))
                far = a + out * 0.29 + Vector((0, 0, 0.05))
                w = along * 0.135
                corners = [a - w, a + w, far + w, far - w]
                r.add("lid", [v + up_ for v in corners] + [v - up_ for v in corners], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
                m = along * 0.112
                r.add("dark", [v - up_ * 1.3 for v in (a - m, a + m, far + m - out * 0.03, far - m - out * 0.03)], [(3, 2, 1, 0)])
    # The wale under her castle, that goes round the stern as a broad step.
    for s in (1, -1):
        line = [hull.skin(k, 0.90 - 0.05 * k) for k in np.linspace(0, 0.34, 14)]
        for z0, z1, out in ((-0.055, 0.055, 0.09),):
            verts = [(p.x, s * (p.y + o * (1 - 0.8 * i / 13)), p.z + z) for i, p in enumerate(line) for z, o in ((z0, -0.02), (z0, out), (z1, out), (z1, -0.02))]
            r.add("wale", verts, [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(13) for j in range(4)])
    r.box("wale", (-4.34, 0, 0.90), (0.22, 1.1, 0.11))
    # The flat stern: its beams, the painted band, the ribs and the shuttered windows.
    back = lambda px, py, out: hull.back(px, py, out)  # noqa: E731
    beam = lambda key, a, b, thick: r.tube(key, [hull.back(*a, 0.02), hull.back(*b, 0.02)], thick, 6)  # noqa: E731
    hull.strip("violet", [(802, 519), (930, 556)], [(801, 526), (930, 563)], 0.03, 4, back)
    hull.cells([(801, 530), (930, 567)], [(800, 541), (929, 577)], 11, [("red", ((0.2, 0), (0.8, 0), (0.8, 1), (0.2, 1)))], 0.03, 0.0, back)
    for a, b, thick in (((783, 594), (931, 632), 0.022), ((781, 607), (928, 645), 0.028), ((806, 456), (927, 487), 0.03), ((801, 514), (930, 551), 0.018), ((797, 574), (932, 612), 0.018)):
        beam("black" if thick > 0.02 else "frame", a, b, thick)
    for y in np.linspace(-0.9, 0.9, 13):
        for z0, z1 in ((0.98, 1.10), (1.24, 1.5), (1.62, 1.88)):
            w0, w1 = hull.skin(0, z0).y, hull.skin(0, z1).y
            r.tube("frame", [(hull.ends(z0)[0] - 0.012, y * w0, z0), (hull.ends(z1)[0] - 0.012, y * w1, z1)], 0.007, 5)
    for z0, z1, count in ((1.68, 1.82, 5), (0.99, 1.09, 6)):
        for i in range(count):
            y = (i + 0.5) / count * 2 - 1
            w = hull.skin(0, z0).y
            r.add("dark", [(hull.ends(z)[0] - 0.015, (y + d) * w, z) for d, z in ((-0.09, z0), (0.09, z0), (0.09, z1), (-0.09, z1))], [(0, 1, 2, 3)])
    # The rudder on the stern post.
    r.tube("rudder", [(-4.20, 0, 0.78), (-4.18, 0, 0.3), (-4.22, 0, -0.35)], [0.075, 0.095, 0.12], 4)
    for z in (0.62, 0.25):
        r.box("iron", (-4.1, 0, z), (0.2, 0.13, 0.03))
    # The poop's balustrade.
    ks = np.linspace(0.0, hull.ks[1], 24)
    for s in (1, -1):
        feet = [hull.skin(k, hull.top(k)) for k in ks]
        for p in feet:
            r.tube("spar", [(p.x, s * p.y, p.z), (p.x, s * p.y, p.z + 0.16)], 0.008, 5)
        r.tube("spar", [(p.x, s * p.y, p.z + 0.165) for p in feet], 0.013, 6)
    a = hull.skin(0, hull.top(0))
    for y in np.linspace(-a.y, a.y, 15):
        r.tube("spar", [(a.x, y, a.z), (a.x, y, a.z + 0.16)], 0.008, 5)
    r.tube("spar", [(a.x, -a.y, a.z + 0.165), (a.x, a.y, a.z + 0.165)], 0.013, 6)


def galeone_rig(r, hull):
    main, after, mizzen = r.pole((607, 35), (524, 646), 0.048), r.pole((686, 84), (637, 565), 0.055), r.pole((811, 14), (778, 470), 0.045)
    r.pole((450, 470), (417, 694), 0.034)
    # The main mast's three square sails: their port ends are seen, the others lie behind.
    x = main(360).x
    brace = r.level_brace(x, (395, 322), (582, 372))
    r.half_seen(x, brace, (395, 322), (404, 327), (251, 655), 0.16, 0.03, 0.03)
    r.half_seen(x, brace, (493, 132), (503, 138), (411, 319), 0.2, 0.024, 0.05)
    r.half_seen(x, brace, (563, 57), (570, 62), (503, 132), 0.2, 0.018, 0.06)
    for at, row, big in ((main, 156, 0.15), (main, 366, 0.235), (after, 300, 0.235), (mizzen, 208, 0.21)):
        r.basket(at(row), big)
    # The long yard of the mast behind it, its sail set; the mizzen's, its sail furled.
    low, peak, tack, clew = r.mid(495, 438, -0.1), r.mid(783, 212, -0.1), r.mid(566, 612, -0.1), r.mid(752, 600, -0.1)
    r.spar(low, peak, 0.03)
    r.fore_and_aft((low.lerp(peak, 0.02) - Vector((0, 0, 0.03)), peak.lerp(low, 0.02) - Vector((0, 0, 0.03))), tack, clew, (0, -0.22, 0))
    low, peak = r.mid(596, 411, 0.12), r.mid(913, 170, 0.12)
    r.spar(low, peak, 0.03)
    r.stuff = "furl"
    r.furled(low.lerp(peak, 0.04), low.lerp(peak, 0.97), 0.055, 11)
    # Her spritsail, furled on its yard before the bow.
    r.furled(r.mid(236, 704, 0.2), r.mid(344, 706, -0.1), 0.05, 6)
    r.stuff = "cloth"
    r.spar(r.mid(234, 699, 0.2), r.mid(346, 700, -0.1), 0.025)
    r.tube("spar", [r.mid(350, 706), r.mid(262, 690)], [0.06, 0.03], 8)
    r.spar(r.mid(307, 676, 0.3), r.mid(324, 708, 0.3), 0.012)
    # The boom out over the stern, and the rope from it to the mizzen's yard.
    a, b = r.mid(862, 546), r.mid(1024, 480)
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.04, 0.036, 0.026], 8)
    r.rope(a.lerp(b, 0.88), low.lerp(peak, 0.74), 0.006)
    r.rope(low.lerp(peak, 0.3), mizzen(470) + Vector((0.5, 0.2, 0)), 0.005)
    r.rope(low.lerp(peak, 0.42), mizzen(470) + Vector((0.3, 0.25, 0)), 0.005)
    # The shrouds.
    for at, row, back, count in ((main, 372, 0.95, 6), (after, 300, 0.9, 6), (mizzen, 206, 0.6, 4)):
        foot = at(600 if at is not mizzen else 460).x
        for s in (1, -1):
            feet = []
            for q in range(count):
                xx = foot - back * (q + 0.5) / count
                k = hull.along(Vector((xx, 0, 1.0)))
                p = hull.skin(k, hull.top(k))
                feet.append((p.x, s * (p.y + 0.02), p.z))
            r.shrouds(feet, at(row), 16, 0.007)
    for s in (1, -1):
        r.shrouds([main(356) + Vector((0.05 - 0.05 * q, s * 0.16, 0)) for q in range(4)], main(160), 12, 0.005)
    for a, b in ((main(60), (4.6, 0, 1.0)), (main(150), (3.6, 0, 1.0)), (after(120), main(372)), (after(290), main(560)), (mizzen(60), after(300)), (mizzen(200), after(520))):
        r.rope(a, b, 0.005)
    for at, row, long in ((main, 42, 0.32), (after, 100, 0.42)):
        p = at(row)
        V.pennant(r, (p.x, 0, p.z), long, 4, 180)


# --- FLEUTE: at the quay by night ------------------------------------------------------------------------------

class Quay:
    """What stands round the fluyt, given by where it is seen and how far off it is: the eye looks level here."""

    def __init__(self, eye):
        self.eye = eye

    def size(self, pixels, away):
        return pixels * away / self.eye.f

    def lathe(self, px, away, profile, material, n=24, turn=0.0, smooth=True):
        """A lathe's work round an upright axis: its profile is (half its width in pixels, the row)."""
        o = M.turned([(max(1e-4, self.size(w, away)), self.eye.far(px, row, away).z) for w, row in profile], material, n, "lathe", smooth)
        p = self.eye.far(px, 480, away)
        o.location, o.rotation_euler = (p.x, p.y, 0), (0, 0, turn)
        return o

    def slab(self, points, z, material, thick=1.2):
        """A deck at height z with its outline in the picture, and its sides down to the water."""
        top = [self.eye.lie(x, y, z) for x, y in points]
        k = len(top)
        return M.put(top + [p - Vector((0, 0, thick)) for p in top], [tuple(range(k))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], material, "slab")

    def board(self, points, away, material, thick=0.0):
        """A flat piece with its outline in the picture, upright, away from the eye (one number, or one a point)."""
        far = away if isinstance(away, (list, tuple)) else [away] * len(points)
        front = [self.eye.far(x, y, d) for (x, y), d in zip(points, far)]
        k = len(front)
        if not thick:
            return M.put(front, [tuple(range(k))], material, "board")
        return M.put(front + [p + Vector((0, thick, 0)) for p in front], [tuple(range(k))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], material, "board")

    def case(self, x0, x1, top, foot, z, turn, colour, seed=0):
        """A packing case standing at height z, seen between two columns, its head and its foot at two rows."""
        away = (self.eye.at.z - z) * self.eye.f / (foot - self.eye.horizon)
        p = self.eye.far((x0 + x1) / 2, foot, away)
        w = self.size(x1 - x0, away) * 0.92
        return M.chest_crate((p.x, p.y + w / 2, z), (w, w * 0.9, self.size(foot - top, away) * 0.97), turn, colour, None, seed)


def cabled(r, points, thick, key="mould", lay=0.34, closed=False):
    """A rope of three strands carved or laid along points."""
    pts = [Vector(p) for p in points]
    far = [0.0]
    for a, b in zip(pts, pts[1:]):
        far.append(far[-1] + (a - b).length)
    count = max(8, int(far[-1] / (lay / 10)))
    way = [Vector([float(np.interp(far[-1] * i / count, far, c)) for c in zip(*pts)]) for i in range(count + 1)]
    for strand in range(3):
        line = []
        for i, p in enumerate(way):
            d = (way[min(i + 1, count)] - way[max(i - 1, 0)]).normalized()
            a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            q = math.tau * (far[-1] * i / count / lay + strand / 3)
            line.append(p + (a * math.cos(q) + d.cross(a) * math.sin(q)) * thick * 0.5)
        r.tube(key, line, thick * 0.62, 7)


def flame_colour():
    def make(name):
        n = S.Net(name, 1.0, 0.0)
        heat = n.node("Attribute", attribute_name="heat").outputs["Fac"]
        c = n.mix(n.span(heat, 0.0, 0.55, 0.0, 1.0), S.lin(255, 236, 178), S.lin(255, 196, 104))
        c = n.mix(n.span(heat, 0.55, 1.0, 0.0, 1.0), c, S.lin(238, 120, 44))
        glow = n.node("Emission", c, 1.0)
        rim = n.node("LayerWeight", 0.35).outputs["Facing"]
        clear = n.math("MAXIMUM", n.span(rim, 0.55, 1.0, 0.0, 0.85), n.span(heat, 0.6, 1.0, 0.0, 0.7))
        mix = n.node("MixShader", clear, glow.outputs[0], n.node("BsdfTransparent").outputs[0])
        n.t.links.new(mix.outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
        return n.m
    return bpy.data.materials.get("m_torch_flame") or make("m_torch_flame")


def halo():
    """The air's glow round a flame, on a card."""
    m = bpy.data.materials.get("m_halo")
    if m:
        return m
    m = bpy.data.materials.new("m_halo")
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    x, y, _ = n.node("SeparateXYZ", n.colour_of("card")).outputs[:3]
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    much = n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, off), 0.0), 2.6), 0.2)
    both = n.node("AddShader", n.node("BsdfTransparent").outputs[0], n.node("Emission", S.lin(255, 150, 66), much).outputs[0])
    n.t.links.new(both.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


class Flame:
    """A tongue of fire that licks and leans, as it was after the film's length; its lamp flickers with it."""
    N, ROWS = 12, 16

    def __init__(self, eye, at, high, wide, seed, power=0.0, glow=0.0):
        self.at, self.high, self.wide, self.seed, self.power = Vector(at), high, wide, seed, power
        n, m = self.N, self.ROWS
        self.o = M.put(self.shape(0.0), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)], flame_colour(), "flame", True,
                       {"heat": np.repeat(np.linspace(0, 1, m + 1), n)})
        self.o.location = at
        self.o.visible_shadow = self.o.visible_diffuse = False
        self.lamp = K.lamp(self.at + Vector((0, -wide * 0.5, high * 0.4)), power, (255, 140, 60), wide * 1.2) if power else None
        if glow:
            c = K.card(eye, halo(), seed, "halo")
            c.matrix_world = Matrix.Translation(self.at + Vector((0, wide * 2, high * 0.4))) @ Matrix.Scale(glow, 4)

    def shape(self, k):
        swing = lambda times, lag: math.sin(math.tau * (times * k - lag) + self.seed * 1.7 * times)  # noqa: E731
        tall = self.high * (1 + 0.13 * swing(9, 0) + 0.09 * swing(16, 0.3))
        lean = min(tall, 4.5 * self.wide)
        out = []
        for j in range(self.ROWS + 1):
            h = j / self.ROWS
            fat = self.wide * (0.55 + 1.6 * h) * max(0.0, 1 - h) ** 1.15 * (1 + 0.14 * swing(13, h * 1.3)) * 1.12
            x = lean * h ** 1.4 * (0.10 * swing(7, h * 0.8) + 0.07 * swing(12, h * 1.4))
            y = lean * h ** 1.4 * 0.08 * swing(8, h + 0.4)
            out += [(x + fat * math.cos(math.tau * i / self.N), y + fat * math.sin(math.tau * i / self.N), tall * h) for i in range(self.N)]
        return out

    def to(self, k):
        self.o.data.vertices.foreach_set("co", np.array(self.shape(k), np.float32).ravel())
        self.o.data.update()
        if self.lamp:
            self.lamp.data.energy = self.power * (1 + 0.10 * cycle(k, 9, self.seed) + 0.08 * cycle(k, 14, 2 * self.seed))


def eased(line, times=3):
    """A line of the picture with its corners rounded off, its ends kept."""
    pts = [Vector(p) for p in line]
    for _ in range(times):
        pts = [pts[0]] + [q for a, b in zip(pts, pts[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [pts[-1]]
    return pts


def swag(eye, upper, lower, away, material, folds=6.5, deep=0.05, seed=0.0, n=70, m=44):
    """Canvas hanging in a bight between two lines of the picture, its folds running from end to end."""
    upper, lower = eased(upper), eased(lower)
    verts = []
    for j in range(m + 1):
        v = j / m
        for i in range(n + 1):
            u = i / n
            p = along_line(upper, u).lerp(along_line(lower, u), v)
            full = math.sin(math.pi * u) ** 0.7
            w = folds * (v + 0.09 * math.sin(3.1 * u + seed) * v)
            fold = 0.8 * math.sin(3.3 * w + 1.3 * math.sin(1.7 * w + seed) + 1.1 * u) + 0.5 * math.sin(6.1 * w + 2.0 * math.sin(2.3 * w + 2 * seed) - 1.7 * u) + 0.22 * math.sin(13.7 * w + 3.0 * u + seed)
            verts.append(eye.far(p.x, p.y, away - deep * full * (1.9 * math.sin(math.pi * v * 0.9) + 0.30 * fold)))
    c = n + 1
    return M.put(verts, [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(m) for i in range(n)], material, "swag", True)


def fleute():
    eye = K.Eye((0, 0, 3.1), 2500, 480)
    q = Quay(eye)
    n, px, py = K.world()
    c = K.ramp(n, py, [(0, (31, 39, 60)), (120, (34, 43, 66)), (300, (42, 54, 78)), (420, (44, 54, 72)), (540, (34, 42, 52))])
    c = n.mix(n.span(K.drift(n, px, py, 420, 62, 0.10, 3.0, 6, 0.62, 60), 0.5, 0.7, 0.0, 0.55), c, S.lin(54, 66, 90))
    c = n.mix(n.span(K.drift(n, px, py, 300, 40, 0.10, 8.0, 6, 0.62, 50), 0.52, 0.68, 0.0, 0.5), c, S.lin(27, 34, 52))
    band = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", px, 1280.0), 0.80), py)       # the light streak on the right
    c = n.mix(n.math("MULTIPLY", n.span(band, 0.0, 150.0, 0.0, 0.7), n.span(py, 60, 330, 1.0, 0.2)), c, S.lin(52, 64, 84))
    K.behind(n, c, (36, 50, 58), (50, 62, 92), 0.6)
    K.sun((-0.45, -1.0, 0.75), 0.42, (214, 218, 240), 12.0).visible_glossy = False

    tiles = [O.Tile(9.0, 1.1, 170, 0.016, 1), O.Tile(3.9, 0.35, 140, 0.006, 2)]
    sea = O.sea(eye.o, [], (5, 14, 17), (13, 29, 33), (15, 26, 30), tiles, 14.0, 1.2, 620, 1100, haze_from=8, haze_reach=60, haze_most=0.6, rough=0.14, ripple=0.4, crest=(40, 62, 66), swell=0.25)
    nearer(sea, 13.0, 30.0, 3.0, (44, 66, 74), 0.5)
    town(eye)

    # The quay on the left with its balustrade, the pier under the gangway.
    stone = Q.stone((120, 118, 104), (0.42, 0.2), name="m_quay_stone")
    planks = Q.wood((88, 82, 64), "m_pier", "y", (0.16, "x"))
    q.slab([(20, 800), (455, 852), (425, 900), (612, 908), (655, 776), (30, 762)], 0.62, stone)
    feet = [eye.lie(44, 806, 0.62), eye.lie(448, 858, 0.62)]
    M.balustrade(feet[0], feet[1], 0.42, 26, Q.stone((104, 100, 88), (3.0, 3.0), name="m_baluster"))
    q.slab([(596, 806), (700, 782), (1000, 768), (1032, 792), (880, 868), (792, 905), (774, 990), (584, 990)], 0.62, planks)
    q.slab([(622, 792), (692, 787), (778, 990), (606, 990)], 0.70, Q.wood((72, 76, 60), "m_gangway", "y", (0.2, "x")), 0.07)
    # A pick left on it.
    t = V.Parts()
    a, b = eye.lie(676, 836, 0.76), eye.lie(724, 917, 0.74)
    t.tube("shaft", [a, b], 0.022, 7)
    side = (eye.lie(705, 836, 0.76) - eye.lie(655, 843, 0.76)) / 2
    along = (b - a).normalized()
    t.tube("head", [a - side + along * 0.10, a - side * 0.5 + along * 0.02, a, a + side * 0.5 + along * 0.02, a + side + along * 0.10], [0.006, 0.026, 0.036, 0.026, 0.006], 8)
    t.done({"shaft": V.plain("m_shaft", (118, 82, 50), 0.3), "head": V.plain("m_pick", (176, 176, 168), 0.3, 0.5, 0.4)}, Matrix.Identity(4), {})
    # Cases and a cask; the posts.
    wood = (128, 106, 84)
    for x0, x1, top, foot, z, turn in ((431, 484, 824, 893, 0.62, 4), (500, 598, 808, 900, 0.62, -3), (792, 878, 737, 792, 0.62, 6)):
        q.case(x0, x1, top, foot, z, turn, wood)
    p = eye.far(512, 834, 15.4)
    M.chest_crate((p.x, p.y + 0.2, p.z), (0.5, 0.42, 0.41), 2, wood)
    p = eye.lie(870, 800, 0.62)
    M.cask((p.x, p.y, 0.62), 0.27, 0.78, (112, 98, 78))
    for x0, x1, top, turn in ((936, 1038, 826, 2), (886, 948, 897, 5), (1056, 1146, 893, -2), (974, 1056, 905, 0)):
        away = 11.2 if x0 == 936 else 10.6
        p, w = eye.far((x0 + x1) / 2, top, away), q.size(x1 - x0, away) * 0.94
        M.chest_crate((p.x, p.y + w / 2, p.z - 1.0), (w, w, 1.0), turn, wood)
    post = V.plain("m_post", (70, 66, 54), 0.4, stretch=(1, 1, 0.3))
    q.lathe(872, 15.2, [(0.1, 798), (7, 799), (9, 806), (9, 990)], post, 12)
    q.lathe(1018, 20.5, [(0.1, 722), (8, 724), (10, 732), (8, 738), (8, 850)], post, 12)

    iron = V.plain("m_lamp_iron", (34, 52, 56), 0.3, 0.4, 0.5)
    fires = lanterns(eye, q, iron)
    # What the lights behind the eye give the quay and the ship's side.
    for x, y, away, power in ((1010, 250, 8.5, 140.0), (520, 330, 11.0, 105.0), (420, 250, 19.0, 95.0), (1190, 640, 14.0, 34.0), (180, 700, 11.5, 60.0), (1230, 860, 13.0, 22.0)):
        K.lamp(eye.far(x, y, away), power, (255, 218, 184), 0.8).data.specular_factor = 0.15
    near_yard(eye, q)
    right_side(eye, q)

    ship = K.Rig(eye, (-0.861, 28.168, 0), 33.0, 23, 1.2)
    hull = Castled(ship, [(235, 346), (330, 380), (470, 432), (604, 480), (618, 492), (642, 546), (722, 556), (724, 511), (905, 507)], -4.1, -4.38, 4.55,
                   ((-0.4, 0.25), (0.0, 0.35), (1.0, 0.62), (2.0, 0.84), (2.6, 0.92), (3.4, 0.92), (4.6, 0.84)),
                   ((-0.4, 1.0), (0.0, 1.2), (0.8, 1.36), (1.8, 1.30), (2.8, 1.12), (3.6, 1.0), (4.6, 0.9)), 2.5, -1)
    hull.build()
    fleute_paint(ship, hull)
    fleute_rig(ship, hull)
    side = V.timber("m_fleute", ((0, (40, 32, 30)), (0.1, (62, 48, 46)), (0.5, (92, 76, 72)), (1.6, (102, 86, 80)), (2.3, (106, 88, 82))), 7.5, coat=1.0)
    dull = lambda name, colour, vary=0.35: V.plain(name, colour, vary)  # noqa: E731
    stuff = woods(V.canvas((226, 224, 216), 0.1, 0.6), side, frame=dull("m_beam", (70, 56, 50)), panel=dull("m_stern", (52, 46, 40), 0.5), deck=dull("m_planks", (100, 84, 66)), dark=dull("m_hole", (12, 11, 12), 0.1), black=dull("m_black", (16, 13, 14), 0.2),
                  wale=dull("m_wale", (40, 34, 36)), mould=dull("m_mould", (196, 196, 138), 0.25), gold=dull("m_gold", (150, 124, 58), 0.4), pale=dull("m_pale", (102, 82, 82), 0.35), glow=dull("m_stern_gold", (122, 78, 34), 0.6), glass=dull("m_glass", (58, 48, 62), 0.3),
                  gun=V.plain("m_gun", (92, 112, 134), 0.3, 0.5, 0.4), spar=V.plain("m_spar", (70, 68, 60), 0.4, stretch=(1, 1, 0.3)), rope=dull("m_rope", (58, 62, 74)))
    afloat = K.Afloat(ship, K.laid(ship, stuff))

    def animate(k, f):
        afloat.to(tide(k, (-0.632, -0.119)), tide(k, (0.694, 0.121)), tide(k, (0.01, 0.003)))
        O.roll(sea, eye.o, 8.0 * k, (), 0.25, 8.0)
        for fire in fires:
            fire.to(k)
    return animate


def town(eye):
    """The town on its hill over the far quay."""
    rnd = random.Random(8)
    seen = lambda X, Y: 640 + eye.f * X / Y  # noqa: E731
    rise = lambda X, Y: np.clip((seen(X, Y) - 300) / 260.0, 0.12, 1.0)  # noqa: E731
    height = lambda X, Y: 0.9 + np.clip((Y - 134) / 96.0, 0, 1) ** 0.8 * 11.5 * rise(X, Y) + 0.2 * M.rumple(X, Y, 9, 5)  # noqa: E731
    M.terrain(-90, 90, 128, 250, 1.6, height, Q.land((40, 42, 34), (60, 58, 46), (74, 68, 54), 0.35, 0.6, name="m_hill"))
    stone = Q.stone((92, 90, 80), (2.2, 0.5), name="m_far_quay")
    M.box((0, 127.6, 0.2), (200, 1.0, 1.5), stone)
    M.box((eye.far(932, 455, 144).x, 144, eye.far(932, 469, 144).z + 0.72), (13.6, 2.0, 1.44), Q.simple((132, 134, 130), 0.9, name="m_white_wall", vary=0.6, scale=1.4))
    pool = M.hafen_houses(rnd)
    # Grey by night: little is left of the tiles' red.
    walls = bpy.data.materials["m_building"]
    b = next(q for q in walls.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    dull = walls.node_tree.nodes.new("ShaderNodeHueSaturation")
    dull.inputs["Saturation"].default_value, dull.inputs["Value"].default_value = 0.22, 0.62
    walls.node_tree.links.new(b.inputs["Base Color"].links[0].from_socket, dull.inputs["Color"])
    walls.node_tree.links.new(dull.outputs[0], b.inputs["Base Color"])
    Q.hazed(walls, (52, 50, 48), 110, 70, 0.72)
    y = 133.0
    while y < 238:
        x = -0.27 * y + rnd.uniform(0, 3)
        while x < 0.27 * y:
            col = seen(x, y)
            if col > 420 and rnd.random() < 0.93 and not (800 < col < 1070 and y < 147):
                z = float(height(np.array([[x]]), np.array([[y]]))[0, 0])
                M.again(pool[rnd.randrange(len(pool))], (x, y, z - 0.1), rnd.choice((0, 0, math.pi / 2)) + rnd.uniform(-0.2, 0.2), rnd.uniform(2.2, 3.3))
            x += rnd.uniform(2.9, 4.8)
        y += 8.5


def lanterns(eye, q, iron):
    """The big lantern on the left, the street lamp behind it and the torches; returns the flames."""
    fires = []
    x, away = 25, 5.0
    q.lathe(x, away, [(3, 90), (18, 94), (21, 102), (18, 110), (11, 117), (14, 124), (38, 148), (92, 203), (124, 231), (128, 240)], iron, 6, 0.15, False)
    q.lathe(x, away, [(128, 240), (104, 247), (99, 262), (90, 262), (92, 247), (70, 236)], V.plain("m_lamp_lit", (104, 74, 48), 0.3), 6, 0.15, False)
    q.lathe(x, away, [(56, 488), (72, 492), (76, 500), (76, 508), (58, 516), (30, 530), (20, 556), (28, 584), (47, 592), (47, 606), (24, 614), (13, 624), (13, 990)], iron, 24)
    t = V.Parts()
    foot = eye.far(x, 480, away)
    at = lambda wide, row, a: Vector((foot.x + q.size(wide, away) * math.cos(a), foot.y + q.size(wide, away) * math.sin(a), eye.far(x, row, away).z))  # noqa: E731
    for i in range(6):
        a = 0.15 + math.tau * i / 6
        t.tube("iron", [at(103, 246, a), at(64, 496, a)], [0.019, 0.015], 4)
    t.done({"iron": V.plain("m_lamp_post", (92, 86, 74), 0.3, 0.4, 0.4)}, Matrix.Identity(4), {})
    fires.append(Flame(eye, eye.far(47, 492, away), q.size(138, away), q.size(22, away), 1.0, 0.95, q.size(130, away)))
    # The street lamp, unlit.
    x, away = 205, 22.0
    q.lathe(x, away, [(1, 203), (3, 210), (5, 221), (15, 232), (29, 238), (30, 243), (22, 246), (20, 247)], iron, 6, 0.3, False)
    q.lathe(x, away, [(12, 293), (17, 297), (17, 300), (9, 307), (5, 314), (7, 320), (5, 328), (4.5, 505), (7, 508), (7, 513), (5, 516), (5.5, 800)], V.plain("m_street_iron", (70, 82, 92), 0.3, 0.4, 0.5), 14)
    t = V.Parts()
    foot = eye.far(x, 480, away)
    for i in range(6):
        a = 0.3 + math.tau * i / 6
        t.tube("iron", [Vector((foot.x + q.size(w, away) * math.cos(a), foot.y + q.size(w, away) * math.sin(a), eye.far(x, row, away).z)) for w, row in ((25, 245), (14, 295))], 0.012, 4)
    t.done({"iron": iron}, Matrix.Identity(4), {})
    # The torches on their poles.
    pole = V.plain("m_torch_pole", (74, 62, 50), 0.3)
    for i, (x, foot, low, high, away, power) in enumerate(((1010, 800, 489, 449, 20.0, 9.0), (1122, 520, 399, 362, 16.4, 16.0), (1236, 520, 387, 353, 16.0, 16.0))):
        q.lathe(x, away, [(1, low - 2), (8, low - 3), (9, low - 14), (11, low - 15), (10, low - 2), (6, low + 6), (4, low + 14), (3.5, low + 20), (3.5, foot)], pole, 10)
        fires.append(Flame(eye, eye.far(x, low - 4, away), q.size(low - high, away), q.size(6.5, away), 2.3 + 1.9 * i, power, q.size(60, away)))
    return fires


def near_yard(eye, q):
    """The great yard of the ship the eye stands on, high on the left, its sail hung up in bights and lit by the lantern."""
    away = 5.0
    wood = V.plain("m_near_yard", (150, 112, 84), 0.5, stretch=(1.0, 3.0, 3.0))
    t = V.Parts()
    line = [eye.far(x, y, away + 0.25) for x, y in ((90, -84), (270, 27), (440, 131), (520, 180), (556, 203))]
    t.tube("yard", line, [q.size(w, away) for w in (40, 34, 29, 25, 22)], 24)
    a, b = eye.far(545, 196, away + 0.25), eye.far(581, 196, away + 0.2)
    t.tube("yard", [a, b], [q.size(20, away), q.size(17, away)], 4)
    axis = (line[3] - line[0]).normalized()
    u = axis.cross(Vector((0, 0, 1))).normalized()
    w = axis.cross(u)
    for px, py, wide in ((252, 16, 36), (264, 23, 36), (276, 31, 36), (432, 126, 31), (444, 133, 31), (456, 141, 30)):
        c = eye.far(px, py, away + 0.25)
        cabled(t, [c + (u * math.cos(math.tau * i / 20) + w * math.sin(math.tau * i / 20)) * q.size(wide, away) for i in range(21)], 0.011, "rope", 0.05)
    cabled(t, [eye.far(x, y, away - 0.5) for x, y in ((150, -14), (100, 132), (58, 274), (-14, 396))], q.size(7, away), "rope", 0.09)
    for a, b in (((70, 9), (198, 59)), ((46, 31), (152, 55))):
        cabled(t, [eye.far(*a, away - 0.45), eye.far(*b, away - 0.45)], q.size(4, away), "rope", 0.06)
    # The gaskets round the canvas where its bights meet.
    cabled(t, [eye.far(x, y, away - 0.12) for x, y in ((283, 66), (292, 84), (289, 112), (282, 122))], q.size(4, away), "rope", 0.05)
    t.done({"yard": wood, "rope": V.plain("m_near_rope", (82, 72, 60), 0.4)}, Matrix.Identity(4), {})
    cloth = V.canvas((216, 200, 178), 0.12, 0.35)
    swag(eye, [(116, -40), (180, 6), (240, 50), (292, 78)], [(136, 10), (166, 72), (200, 108), (246, 120), (291, 108)], away, cloth, 5.5, 0.05, 0.4)
    swag(eye, [(287, 70), (340, 108), (400, 146), (452, 164), (500, 176), (520, 192)], [(289, 108), (315, 152), (340, 200), (386, 242), (432, 277), (482, 268), (521, 234)], away, cloth, 6.5, 0.06, 2.0)
    swag(eye, [(-40, -40), (60, -30), (130, -30)], [(-40, 66), (12, 46), (62, 22), (112, -4)], away, cloth, 4.5, 0.04, 4.0)
    # The lantern's light on them, without its burning the lantern's own posts.
    K.lamp(eye.far(110, 300, away - 0.95), 34.0, (255, 200, 152), 0.25).data.specular_factor = 0.1
    for o in bpy.data.objects:
        if o.name.startswith("swag"):
            o.data.attributes.new("cloth", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.zeros(len(o.data.vertices) * 3, np.float32))


def right_side(eye, q):
    """The stone balustrade on the right, the stern of a painted ship under it and her spar over it."""
    stone = Q.stone((132, 118, 96), (3.0, 3.0), name="m_right_stone")
    away = 17.0
    a, b = eye.far(1052, 598, away), eye.far(1310, 604, away - 0.6)
    M.balustrade(a, b, q.size(74, away), 13, stone)
    q.board([(1040, 598), (1320, 604), (1320, 622), (1090, 616), (1046, 608)], away - 0.1, stone, 0.6)
    hull = Q.wood((72, 70, 54), "m_other_hull", "x", (0.13, "z"))
    q.board([(1086, 612), (1330, 616), (1330, 812), (1262, 800), (1190, 772), (1138, 736), (1104, 690), (1090, 652)], away + 0.25, hull, 1.0)
    q.board([(1166, 768), (1330, 800), (1330, 905), (1262, 878), (1190, 850), (1168, 820)], away + 0.1, Q.stone((64, 66, 54), (0.5, 0.22), name="m_other_foot"), 0.8)
    t = V.Parts()
    ledge = [eye.far(x, y, away + 0.05) for x, y in ((1088, 668), (1120, 676), (1180, 690), (1250, 704), (1330, 716))]
    t.tube("rib", ledge, 0.05, 8)
    t.tube("rib", [p + Vector((0, 0.05, 0.09)) for p in ledge], 0.03, 8)
    low = [eye.far(x, y, away + 0.05) for x, y in ((1126, 742), (1170, 768), (1230, 794), (1330, 822))]
    t.tube("rib", low, 0.04, 8)
    for x0, y0, x1, y1 in ((1132, 682, 1136, 742), (1188, 694, 1192, 772), (1240, 706, 1246, 796), (1300, 716, 1306, 814)):
        t.tube("rib", [eye.far(x0, y0, away), eye.far(x0 + 9, (y0 + y1) / 2, away - 0.12), eye.far(x1, y1, away)], [0.05, 0.075, 0.04], 10)
    for x, y, wide, high in ((1163, 722, 22, 32), (1217, 742, 23, 36), (1274, 762, 25, 40)):
        c = eye.far(x, y, away + 0.15)
        verts, faces = ball(1.0, 12)
        t.add("shield", [(c.x + v[0] * q.size(wide, away), c.y + v[1] * 0.2, c.z + v[2] * q.size(high, away)) for v in verts], faces)
    for x in (1240, 1254, 1268):
        t.tube("window", [eye.far(x, 640, away - 0.05), eye.far(x, 706, away - 0.05)], 0.035 if x != 1254 else 0.02, 6)
    for y in (641, 672, 704):
        t.tube("window", [eye.far(1236, y, away - 0.05), eye.far(1272, y, away - 0.05)], 0.03 if y != 672 else 0.018, 6)
    # Her spar with the stays that come down from it.
    line = [eye.far(x, y, 12.0) for x, y in ((1131, 363), (1150, 362), (1210, 352), (1320, 334))]
    t.tube("spar", line, [0.018, 0.034, 0.048, 0.066], 12)
    for x0, y0, x1, y1 in ((1232, 350, 1212, 500), (1240, 349, 1240, 500), (1250, 347, 1270, 500), (1262, 346, 1300, 500), (1276, 344, 1330, 480), (1150, 362, 1126, 400), (1290, 340, 1236, 420)):
        t.tube("rope", [eye.far(x0, y0, 12.0), eye.far(x1, y1, 12.4)], 0.006, 5)
    t.done({"rib": V.plain("m_other_rib", (92, 86, 70), 0.4), "shield": V.plain("m_shield", (150, 206, 196), 0.3, 0.45, 0.4), "window": V.plain("m_other_window", (176, 190, 70), 0.25),
            "spar": V.plain("m_other_spar", (128, 100, 74), 0.4), "rope": V.plain("m_other_rope", (132, 106, 78), 0.2)}, Matrix.Identity(4), {})


def fleute_paint(r, hull):
    """Her carved ropes, the wales, the windows with their stepped frames, the gilt panels, the flat stern."""
    side = lambda line, out: [hull.on(x, y, out) for x, y in line]  # noqa: E731
    flat = lambda line, out: [hull.back(x, y, out) for x, y in line]  # noqa: E731
    cabled(r, side([(238, 347), (285, 364), (330, 380), (400, 406), (470, 432), (540, 457), (606, 481)], 0.02), 0.075)
    cabled(r, side([(240, 350), (240, 400), (241, 450), (243, 512)], 0.03), 0.075)
    cabled(r, flat([(236, 344), (200, 345), (162, 347)], 0.02), 0.065)
    cabled(r, flat([(161, 348), (160, 420), (158, 505), (152, 540)], 0.03), 0.06)
    cabled(r, flat([(153, 540), (163, 522), (190, 513), (228, 511)], 0.05), 0.07)
    cabled(r, side([(236, 513), (280, 516), (315, 528), (345, 546), (368, 568), (377, 590), (368, 608), (345, 618), (300, 622), (228, 624)], 0.05), 0.085)
    for line, thick in (([(250, 386), (330, 408), (420, 446), (485, 474)], 0.045), ([(248, 440), (330, 470), (420, 520), (520, 562), (628, 604)], 0.05), ([(392, 690), (460, 698), (540, 712), (650, 728)], 0.05), ([(232, 728), (300, 740), (420, 756), (520, 768), (640, 778)], 0.05)):
        r.tube("wale", side(line, 0.02), thick, 6)
    # The panels.
    for up, low, count in (([(490, 466), (593, 503)], [(488, 503), (590, 527)], 7), ([(650, 546), (734, 558)], [(650, 574), (732, 586)], 7)):
        hull.strip("gold", up, low, 0.02)
        hull.cells(up, low, count, [("wale", ((0.42, 0.1), (0.5, 0.0), (1.0, 0.92), (0.92, 1.0))), ("wale", ((0.92, 0.0), (1.0, 0.08), (0.08, 1.0), (0.0, 0.92)))], 0.028)
    # The forecastle's pale planks over the dark bow.
    hull.strip("black", [(738, 552), (800, 552), (860, 551), (924, 548)], [(700, 775), (780, 770), (860, 758), (910, 742)], 0.03, 40, None, 14)
    hull.strip("wale", [(612, 500), (628, 526), (644, 552), (650, 590), (738, 594)], [(636, 780), (654, 778), (672, 777), (688, 776), (706, 775)], 0.025, 30, None, 14)
    hull.strip("pale", [(724, 512), (800, 511), (868, 510)], [(726, 547), (800, 547), (868, 547)], 0.02)
    hull.strip("gold", [(890, 512), (914, 513)], [(890, 540), (910, 552)], 0.035, 4)
    for x in (724, 868):
        r.tube("frame", side([(x, 508), (x, 552)], 0.03), 0.04, 6)
    # The three windows: panes under an arch, stepped wings on both sides, a sill.
    for left, right, apex, z in (((411, 672), (502, 691), (463, 589), 1.0), ((226, 704), (291, 731), (266, 657), 0.72), ((322, 731), (391, 745), (360, 681), 0.72)):
        a, b, top = Vector(left), Vector(right), Vector(apex)
        rise = top - (a + b) / 2
        at = lambda u, v, out=0.05: hull.on(*((a + b) / 2 + (b - a) / 2 * u + rise * v), out)  # noqa: E731,B023
        plate = lambda key, corners, out: r.add(key, [at(u, v, out) for u, v in corners], [tuple(range(len(corners)))])  # noqa: E731,B023
        arch = [(0.34 * math.cos(t), 0.78 + 0.18 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]
        plate("glass", [(-0.34, 0.12), (0.34, 0.12)] + arch, 0.045)
        r.tube("mould", [at(*p) for p in [(-0.34, 0.06), (0.34, 0.06)] + arch + [(-0.34, 0.06)]], 0.045 * z, 7)
        r.tube("mould", [at(0, 0.08), at(0, 0.96)], 0.024 * z, 6)
        for v in (0.36, 0.62):
            r.tube("mould", [at(-0.34, v), at(0.34, v)], 0.022 * z, 6)
        for s in (-1, 1):
            for u, high in ((0.52, 0.80), (0.70, 0.70), (0.86, 0.46)):
                r.tube("mould", [at(s * u, 0.0), at(s * u, high * 0.5), at(s * u, high)], [0.045 * z, 0.032 * z, 0.045 * z], 6)
            plate("mould", [(s * 0.40, 0.0), (s * 0.96, 0.0), (s * 0.92, 0.42), (s * 0.78, 0.46), (s * 0.76, 0.66), (s * 0.40, 0.72)], 0.03)
        r.tube("mould", [at(-1.12, -0.01, 0.07), at(1.12, -0.01, 0.07)], 0.05 * z, 7)
    # Two guns over the quay.
    for x, y in ((556, 684), (648, 700)):
        p = hull.on(x, y)
        r.box("dark", (p.x, p.y, p.z), (0.36, 0.08, 0.32))
        r.tube("gun", [(p.x, p.y + 0.1, p.z), (p.x + 0.04, p.y - 0.62, p.z + 0.02), (p.x + 0.04, p.y - 0.64, p.z + 0.02), (p.x + 0.045, p.y - 0.78, p.z + 0.02)], [0.12, 0.09, 0.12, 0.11], 14)
    # The flat stern: a gilt niche in the dark, the rails under it.
    hull.strip("dark", [(166, 352), (229, 350)], [(163, 506), (234, 506)], 0.012, 4, hull.back)
    hull.strip("glow", [(176, 372), (188, 360), (206, 360), (220, 372)], [(172, 500), (184, 502), (208, 502), (224, 500)], 0.02, 12, hull.back)
    hull.strip("dark", [(186, 392), (198, 380), (210, 392)], [(184, 498), (198, 499), (212, 498)], 0.03, 8, hull.back)
    r.tube("mould", flat([(196, 500), (197, 440), (198, 430)], 0.06), [0.05, 0.05, 0.03], 8)
    for a, b in (((160, 560), (232, 556)), ((168, 620), (232, 626)), ((172, 690), (230, 700))):
        r.tube("wale", flat([a, b], 0.03), 0.04, 6)


def fleute_rig(r, hull):
    mizzen, main, fore = r.pole((393, -30), (396, 400), 0.095), r.pole((607, -30), (609, 484), 0.095), r.pole((831, -34), (833, 500), 0.085)
    y = -0.22
    r.basket(main(62), 0.46)
    r.spar(r.mid(551, 127, y), r.mid(705, 6, y), 0.045)
    r.furled(r.mid(566, 118, y), r.mid(596, 94, y), 0.12, 3)
    r.furled(r.mid(612, 82, y), r.mid(700, 12, y), 0.15, 6)
    r.top(fore(182), 0.28)
    r.spar(r.mid(770, 238, y), r.mid(930, 156, y), 0.04)
    r.furled(r.mid(776, 234, y), r.mid(822, 212, y), 0.10, 4)
    r.furled(r.mid(838, 204, y), r.mid(926, 160, y), 0.14, 6)
    r.top(mizzen(-10), 0.3)
    # The mizzen's yard, nearly on end, the canvas lashed along it.
    a, b = r.mid(424, -30, y), r.mid(479, 334, y)
    r.spar(a, b, 0.055)
    r.furled(r.mid(415, -30, y), r.mid(436, 122, y), 0.15, 7)
    r.furled(r.mid(452, 270, y), r.mid(464, 340, y), 0.14, 3)
    a, b = r.mid(884, 490), r.mid(954, 404)
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.07, 0.055, 0.035], 8)
    r.rope(fore(40), b, 0.012)
    r.rope(b, (5.0, 0, 1.6), 0.012)
    r.rope(main(70), fore(480), 0.012)
    r.rope(fore(200), main(470), 0.010)
    for at, row, back, count, deck in ((main, 80, 1.5, 6, 470), (mizzen, 60, 1.1, 5, 390), (fore, 190, 1.1, 5, 495)):
        foot = at(deck).x
        for s in (1, -1):
            feet = []
            for i in range(count):
                xx = foot + 0.3 - back * i / (count - 1)
                k = hull.along(Vector((xx, 0, 2.6)))
                p = hull.skin(k, hull.top(k))
                feet.append((p.x, s * (p.y + 0.03), p.z))
            r.shrouds(feet, at(row), 26, 0.0055)


FILMS = {"brigg": (81, 40, brigg), "korvette": (81, 40, korvette), "fregatte": (61, 40, fregatte), "fleute": (81, 48, fleute), "galeone": (101, 40, galeone)}

if __name__ == "__main__":
    K.run(FILMS, sys.argv[sys.argv.index("--") + 1:])
