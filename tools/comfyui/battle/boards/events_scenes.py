"""The box's pictures after a battle (BEREIGX, assets/battle/events.png) that are not a scene Grafikk: ny has already, built after
the original's own: every mast, sail, cask and hill stands where the original's is seen, in the look of the mission pictures and
the news films. events_view.py takes the others from those and grades and compares all of them.

    Blender -b -P tools/comfyui/battle/boards/events_scenes.py -- OUTDIR [0 2 3 5 8] [scale=2] [samples=128]

writes OUTDIR/event_<n>.png, 960 x 576 times scale:

0  the fleet has won: two ships coming on in golden light, a great one close on the right, black sails before a golden one, a
   little one's bow on the left; as the news film ESCRA09 begins
2  a draw: a leaden sea seen from high up under a pale sky, low black hills; a ship standing off on the left, one with amber
   jibs on the right, and between them the masts of one that has gone down
3  both give up: a night of smoke, a ship bow on with a fire on her deck, a shot-up one on the right lit from below, one burning
   out on the left, and what floats
5  no fort: the mission letter's fleet before a town (missions_scenes.py's scene_5), here under a plain blue evening sky
8  the fort's booty: a ship coming on by day, seen over our own rail with a gun, casks, a chest and boards on the deck

Places are given in the original's pixels (240 x 144) times four."""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.abspath(os.path.join(HERE, "..", "..", d)) for d in ("films_ny", "news_ny")]
import ship_kit as K  # noqa: E402
from ship_kit import F, M, O, Q, S, V  # noqa: E402  (whose materials go with a thing that is moved; see harbor)
import films_afloat as A  # noqa: E402
import missions_quay as Y  # noqa: E402
import ship_films as SF  # noqa: E402

K.W, K.H = M.W, M.H = 960, 576
FOCUS = 933.0                 # a lens of 35 mm, as the mission pictures'


def four(points):
    return [(4 * x, 4 * y) for x, y in points]


def toned(material, stops, much, streak=0.0):
    """The material drawn towards the colours that the picture has at its row: stops [(row, colour), ...] in the original's
    rows, much how far, streak how uneven."""
    n = S.Net.__new__(S.Net)
    n.m, n.t = material, material.node_tree
    out = n.t.nodes["Material Output"]
    was = out.inputs["Surface"].links[0].from_socket
    y = n.node("SeparateXYZ", n.node("TexCoord").outputs["Window"]).outputs[1]
    row = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), 144.0)
    c = K.ramp(n, row, stops)
    if streak:
        far = n.node("CameraData").outputs["View Distance"]
        x, _, _ = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Position"]).outputs[:3]
        at = n.node("CombineXYZ", n.math("MULTIPLY", n.math("DIVIDE", x, far), 7.0), n.math("MULTIPLY", n.math("LOGARITHM", far, math.e), 24.0), 3.0).outputs[0]
        c = n.times(c, n.span(n.noise(at, 1.0, 5, 0.66), 0.3, 0.7, 1.0 - streak, 1.0 + streak))
    n.t.links.new(n.node("MixShader", much, was, n.node("Emission", c, 1.0).outputs[0]).outputs[0], out.inputs["Surface"])


def blots(n, px, py, places):
    """How much of soft patches is seen at a point: places (x, y, half width, half height, slope, how much) in the original's
    pixels."""
    total = 0.0
    for x, y, a, b, slope, much in places:
        dx = n.math("SUBTRACT", px, 4.0 * x)
        dy = n.math("SUBTRACT", n.math("SUBTRACT", py, 4.0 * y), n.math("MULTIPLY", dx, slope))
        u, v = n.math("DIVIDE", dx, 4.0 * a), n.math("DIVIDE", dy, 4.0 * b)
        k = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", u, u), n.math("MULTIPLY", v, v)), -1.0)), much)
        total = n.math("ADD", total, k)
    return total


# --- 0: the fleet has won ------------------------------------------------------------------------------------

def victory():
    eye = K.Eye((0, 0, 0.5), FOCUS, 482)
    O.drawn(eye.o, ((30, 96, 186), (18, 60, 138)), (138, 158, 220), low=(150, 160, 184), high=(70, 100, 170), light=0.62, lean=0.55, haze=(48, 116, 214), haze_most=0.5, haze_height=0.2, seed=9.0, reach=(0.46, 0.65), fine=9.0, grain=0.4)
    M.sun(228, 34, 4.8, (255, 218, 150), 1.0)
    # The two that come on, the right one in the shade.
    wakes = []
    for x, kind, sails, light in ((-4.98, 8, (255, 238, 196), 0.4), (4.02, -8, (150, 124, 74), 0.1)):
        V.ship("frigate", (x, 30.0, 0), 270, kind, sails=sails, worn=0.8, light=light, seed=91 + (x > 0))
        wakes.append(O.wake((x, 30.0), 270, 8.6, 2.4, 0.5))
    # The bow of a little one close on the left.
    V.timber("m_hull_brig", ((0, (26, 18, 12)), (0.12, (116, 84, 46)), (0.44, (60, 42, 26)), (0.52, (140, 104, 56)), (0.8, (52, 38, 24)), (0.86, (128, 94, 50)), (0.95, (60, 44, 26))))
    V.ship("brig", (-2.67, 6.24, 0.0), 72, 0, seed=94, scale=0.62, rig=little_rig)
    F.firelight((-1.2, 3.2, 1.6), 190, 0.5, (255, 206, 136))

    # The great one on the right: her foresails black, a stripe of sun across them, the mainsail golden behind.
    at = Vector((6.9, 16.0, 0))
    r = K.Rig(eye, at, 222, 93, 1.0, 1.12)
    V.loft(r, dict(aft=-5.2, fore=4.2, beam=1.45, rail=(1.4, 0.6, 0.2), ports=(-4.0, 0.72, 10, 0.5), tumble=0.12, rake=0.6, knee=0.0, full=3.4))
    upright = lambda x, thick: r.pole(r.seen((x, 0, 11.5)), r.seen((x, 0, 1.0)), thick)  # noqa: E731
    fore, main = upright(3.2, 0.16), upright(-1.5, 0.17)
    r.stuff = "cloth_black"
    r.sail(fore(100).x, 0.0, four([(170, 27.5), (206, 24)]), four([(172.5, 28.5), (203.5, 25.5)]), four([(173, 97), (203, 98.5)]), 0.24, 0.09, 0.05, 0.16)
    r.sail(fore(-40).x, 0.0, four([(176, -16), (203, -20)]), four([(178, -15), (201, -19)]), four([(173, 24.5), (204, 21.5)]), 0.24, 0.07, 0.06, 0.16)
    r.stuff = "cloth"
    r.sail(main(100).x, 0.0, four([(199, -9), (252, -18)]), four([(202, -8), (250, -17)]), four([(202, 91), (251, 80)]), 0.2, 0.1, 0.05, 0.16)
    r.top(fore(4 * 24), 0.42)
    for mast, x in ((fore, fore(100).x), (main, main(100).x)):
        for side in (1, -1):
            r.shrouds([(x + 0.1 - 0.2 * q, side * 1.35, 1.8) for q in range(6)], mast(4 * 22), 17)
    a, b = Vector((4.0, 0, 1.6)), Vector((6.0, 0, 2.15))
    r.tube("spar", [a, b], [0.13, 0.06], 9)
    r.rope(b, fore(4 * 22), 0.02)
    r.rope(b, fore(4 * -20), 0.016)
    black = marked(V.canvas((46, 38, 32), 0.03, 1.3), (206, 178, 124), [(174, 45, 8, 3.0, 0.14, 0.8), (184, 47.4, 9, 3.2, 0.17, 0.75), (197, 50.6, 9, 3.4, 0.24, 0.8)])
    gold = marked(V.canvas((255, 232, 180), 0.12, 0.9), (36, 28, 19), [(202, 34, 6, 13, 0.0, 1.5), (208, 50, 10, 11, 0.9, 1.5), (211, 65, 11, 10, 0.0, 1.5), (205, 82, 9, 15, 0.0, 1.5)])
    side = V.timber("m_victor", ((0, (20, 16, 13)), (0.3, (52, 38, 26)), (0.52, (26, 20, 15)), (0.62, (120, 88, 48)), (0.7, (34, 25, 18)), (0.93, (92, 66, 38))), 7.0)
    parts = K.laid(r, SF.woods(gold, side, cloth_black=black, gilt=V.plain("m_old_gilt", (120, 88, 44), 0.35)))
    K.Afloat(r, parts)
    for o in parts:
        o.visible_shadow = not o.name.startswith(("cloth_black", "rope", "spar"))      # their shade on the mainsail is marked's
    wakes.append(O.wake(at, 205, 10.0, 3.0, 0.5))
    O.sea(eye.o, wakes, (7, 9, 15), (16, 22, 34), (24, 38, 70), [O.Tile(30.0, 2.6, 80, 0.045, 1), O.Tile(11.3, 0.8, 100, 0.02, 2)], 70.0, haze_from=30, haze_reach=260, haze_most=0.6, crest=(66, 78, 104))
    # What lies about on our own deck: a gun's barrel, two cases.
    gun = M.turned([(0.0, 0.0), (0.09, 0.02), (0.14, 0.05), (0.15, 0.1), (0.13, 0.16), (0.12, 0.7), (0.14, 0.72), (0.11, 0.76), (0.09, 1.7), (0.12, 1.76), (0.115, 1.86), (0.07, 1.9), (0.0, 1.9)], Q.metal((196, 152, 72), 0.45, "m_brass_gun", 0.3), 28, "gun")
    gun.matrix_world = A.K.between(Vector((-1.86, 8.1, 0.33)), Vector((-0.7, 5.9, 0.12)), 1.9)
    M.chest_crate((-0.5, 4.75, -0.42), (0.88, 0.5, 0.62), 6, (176, 138, 62))
    M.chest_crate((0.93, 4.7, -0.28), (0.78, 0.5, 0.62), -5, (184, 148, 68))


def little_rig(r, brace):
    """What is seen of the little one: her bowsprit, a stay, the shrouds."""
    r.tube("spar", [(3.0, 0, 1.0), (5.0, 0, 1.85), (6.95, 0, 2.72)], [0.12, 0.1, 0.06], 12)
    at = r.mast((-1.9, 0, 0.6), (-2.1, 0, 13.0), 0.14)
    r.shrouds([(-1.1 - 0.3 * k, -1.12, 1.0) for k in range(6)], at(7.0), 24, 0.008)
    r.rope(at(12.2), (6.7, 0, 2.6), 0.012)


def marked(m, colour, places):
    """The cloth in another colour where the original's is lit or in the shade (see blots), its edge frayed along the weave."""
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    x, y = n.node("SeparateXYZ", n.node("TexCoord").outputs["Window"]).outputs[:2]
    px, py = n.math("MULTIPLY", x, 960.0), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), 576.0)
    fray = n.math("MULTIPLY", n.math("SUBTRACT", n.noise(n.where(), 3.0, 5, 0.7, (1.0, 1.0, 0.25)), 0.5), 0.7)
    k = n.span(n.math("ADD", blots(n, px, py, places), fray), 0.36, 0.7, 0.0, 1.0)
    for q in list(n.t.nodes):
        if q.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT"):
            socket = q.inputs["Base Color" if q.type == "BSDF_PRINCIPLED" else "Color"]
            n.put(socket, n.mix(k, socket.links[0].from_socket, S.lin(*colour)))
    return m


# --- 2: a draw -----------------------------------------------------------------------------------------------

WATER = [(59, (112, 112, 120)), (66, (100, 100, 107)), (78, (85, 85, 92)), (90, (65, 66, 71)), (102, (49, 51, 55)), (114, (34, 41, 48)), (126, (27, 33, 40)), (144, (20, 26, 32))]


def draw():
    eye = K.Eye((0, 0, 10.0), FOCUS, 236)
    n, px, py = K.world()
    c = K.ramp(n, py, [(0, (164, 164, 166)), (120, (160, 160, 161)), (236, (164, 164, 165))])
    c = n.mix(n.span(px, 0, 260, 0.75, 0.0), c, S.lin(138, 141, 144))
    haze = K.drift(n, px, py, 420, 60, 0.10, 3.0, 5, 0.6, 60)
    c = n.times(c, n.span(haze, 0.35, 0.65, 0.93, 1.07))
    fray = K.drift(n, px, py, 150, 16, 0.10, 8.0, 6, 0.68, 34)
    light = blots(n, px, py, [(108, 15, 13, 5, 0.12, 0.7), (70, 29, 11, 3.5, 0.02, 0.6), (110, 30, 38, 4, 0.12, 0.62), (108, 42, 24, 7, 0.10, 0.85), (160, 2, 34, 6, -0.1, 0.55), (222, 14, 22, 12, -0.3, 0.42),
                              (184, 37, 9, 2.5, 0.0, 0.4), (214, 46, 15, 3, 0.0, 0.45), (45, 52, 22, 5, 0.0, 0.4), (168, 47, 40, 7, 0.0, 0.28), (214, 34, 12, 3, 0.0, 0.3)])
    c = n.mix(n.math("MINIMUM", 1.0, n.math("MULTIPLY", light, n.span(fray, 0.34, 0.6, 0.4, 1.35))), c, S.lin(232, 232, 234))
    K.behind(n, c, (150, 152, 158), (176, 176, 180), 0.75)
    K.sun((-0.35, -1.0, 1.1), 1.0, (244, 244, 255), 12.0)

    hill = Q.simple((24, 24, 26), 0.95, 0.0, "m_far_hill", 0.4, 0.02)
    for k, line in enumerate(([(18, 59.6), (24, 58), (30, 56.4), (34, 55.4), (40, 57.4), (50, 58.8), (57, 59.6)], [(57, 59.6), (66, 58.6), (74, 57.2), (81, 57), (85, 55.2), (89, 54.4), (96, 54.4), (99, 56.8), (104, 58.8), (109, 59.4)],
                              [(107, 59.4), (114, 58), (120, 56), (125, 56.4), (128, 59.4)], [(133, 59.6), (137, 58.6), (141, 59.6)],
                              [(140, 59.6), (147, 58), (160, 57), (166, 54.2), (172, 52), (180, 51.4), (185, 53.4), (188, 57.6), (193, 59.2)], [(189, 59.4), (198, 57), (202, 54.6), (212, 53.4), (220, 54.6), (228, 53.4), (234, 55), (238, 57.8), (244, 59)])):
        line = four(line)
        K.rock(eye, line, [(line[0][0], 236.5), (line[-1][0], 236.5)], 480, hill, k + 3, 0.07, 220, 40, 7000, 0.0, 0.7)

    a, b = eye.lie(4 * 80, 4 * 127), eye.lie(4 * 178, 4 * 139)
    sea = O.sea(eye.o, [O.wake(a, 238, 9.5, 2.6, 0.55, 0.5), O.wake(b, -32, 8.2, 2.3, 0.5, 0.5)], (26, 34, 44), (52, 62, 74), (112, 112, 120), None, 62.0, haze_from=6, haze_reach=60, rough=0.22, ripple=0.7, crest=(92, 96, 108))
    toned(sea.active_material, WATER, 0.62, 0.16)

    grey, amber = V.canvas((128, 129, 134), 0.16, 1.0, 0.3), V.canvas((132, 92, 33), 0.2, 0.9)
    side = V.timber("m_off", ((0, (28, 26, 26)), (0.45, (66, 58, 52)), (0.72, (34, 30, 30)), (0.94, (56, 48, 44))), 7.0)
    deck, gilt = V.plain("m_dim_deck", (74, 66, 60), 0.3), V.plain("m_dim_gilt", (88, 80, 70), 0.3)
    for m in (grey, side, deck, gilt):
        toned(m, WATER, 0.42)
    toned(amber, WATER, 0.12)
    more = dict(spar=V.plain("m_dim_spar", (46, 42, 40), 0.3), rope=V.plain("m_dim_rope", (40, 40, 42), 0.2), cloth_amber=amber, deck=deck, gilt=gilt, lid=gilt, panel=gilt)
    ports = (-3.1, 0.86, 7, 0.62)

    # The one that stands off, her masts seen one before the other.
    r = K.Rig(eye, a, 238, 21, 1.2, 1.2)
    V.loft(r, dict(aft=-4.3, fore=4.0, beam=1.25, rail=(1.15, 0.34, 0.36), ports=ports, tumble=0.06, rake=0.62, lantern=False))
    brace = -32.0
    fore, main = r.pole(four([(75, 49)])[0], four([(72, 120)])[0], 0.13), r.pole(four([(80, 52)])[0], four([(84, 117)])[0], 0.14)
    for at, tiers in ((main, (((62, 100), (70, 99), (66, 102, 118)), ((67, 77), (72, 93), (69, 98, 98)), ((71, 65), (74, 88), (71, 93, 76)))),
                      (fore, (((60, 101), (67, 94), (61, 97, 119)), ((65, 78), (68, 89), (65, 94, 99.5)), ((68, 65), (71, 84), (67, 89, 77)), ((71, 54), (73, 81), (70, 84, 64))))):
        x = at(4 * 100).x
        for k, ((_, row), (left, right), (fl, fr, foot)) in enumerate(tiers):
            r.sail(x, brace, four([(left - 1.5, row), (right + 1.5, row)]), four([(left, row + 0.6), (right, row + 0.6)]), four([(fl, foot), (fr, foot)]), 0.3, (0.075, 0.06, 0.045, 0.035)[k], (0.05, 0.08, 0.1, 0.1)[k])
        r.top(at(4 * (tiers[0][0][1] - 1)), 0.32)
        r.top(at(4 * (tiers[1][0][1] - 1)), 0.2)
        for s in (1, -1):
            r.shrouds([(at(470).x + 0.1 - 0.2 * q, s * 1.15, 1.2) for q in range(5)], at(4 * (tiers[0][0][1] - 1)), 13)
    a0, b0 = r.mid(*four([(62, 117)])[0]), r.mid(*four([(47, 108)])[0])
    r.tube("spar", [a0, b0], [0.1, 0.03], 8)
    for head, tack, clew in (((68, 74), (52, 104), (60, 103)), ((67, 82), (57, 109), (63, 107))):
        r.fore_and_aft(*(r.mid(*p) for p in four((head, tack, clew))), (0, 0.4, 0))
    r.rope(fore(4 * 51), b0, 0.012)
    r.rope(main(4 * 54), fore(4 * 66), 0.011)
    K.Afloat(r, K.laid(r, SF.woods(grey, side, **more)))

    # The one with the amber jibs.
    r = K.Rig(eye, b, -30, 22, 1.2, 0.98)
    V.loft(r, dict(aft=-4.3, fore=4.0, beam=1.2, rail=(1.1, 0.3, 0.34), ports=ports, tumble=0.06, rake=0.62, lantern=False))
    main, fore = r.pole(four([(159, 65)])[0], four([(156, 131)])[0], 0.13), r.pole(four([(186, 65)])[0], four([(185, 135)])[0], 0.13)
    brace = 50.0
    for at, tiers in ((main, ((113, 144, 163, 140, 164, 128), (94, 148, 164, 143, 165, 112), (77, 153, 164, 148, 166, 93), (68, 156.5, 162, 154, 164, 76))),
                      (fore, ((118, 171, 198, 167, 199, 133), (93.5, 176, 197, 170, 199, 116), (76, 180, 193, 177, 197, 92.5), (68, 183.5, 189, 181, 192, 75)))):
        x = at(4 * 100).x
        for k, (row, left, right, fl, fr, foot) in enumerate(tiers):
            r.sail(x, brace, four([(left - 1.5, row), (right + 1.5, row)]), four([(left, row + 0.6), (right, row + 0.6)]), four([(fl, foot), (fr, foot)]), 0.28, (0.075, 0.06, 0.045, 0.035)[k], (0.05, 0.08, 0.1, 0.1)[k])
        r.top(at(4 * (tiers[0][0] - 1)), 0.32)
        r.top(at(4 * (tiers[2][0] - 1)), 0.2)
        for s in (1, -1):
            r.shrouds([(at(515).x + 0.1 - 0.2 * q, s * 1.12, 1.15) for q in range(5)], at(4 * (tiers[0][0] - 1)), 13)
    a0, b0 = r.mid(*four([(205, 141)])[0]), r.mid(*four([(240, 133)])[0])
    r.tube("spar", [a0, a0.lerp(b0, 0.5), b0], [0.1, 0.07, 0.03], 8)
    r.stuff = "cloth_amber"
    for head, tack, clew in (((162, 73), (177, 99), (168, 119)), ((191, 100), (212, 138), (201, 137)), ((200, 96), (225, 136), (210, 138)), ((206, 92), (238, 133.5), (221, 137))):
        head, tack, clew = (r.mid(*p) for p in four((head, tack, clew)))
        r.fore_and_aft(head, tack, clew, (0, 0.35, 0))
        r.rope(head + (head - tack) * 0.45, tack, 0.012)
    r.stuff = "cloth"
    K.Afloat(r, K.laid(r, SF.woods(grey, side, **more)))

    # What still stands out of the water of the third.
    t = V.Parts()
    for x, lean, yards in ((112.5, 0.5, ((84.5, 5.5), (91, 7))), (133, -0.4, ((84, 4.5), (90.5, 6.5)))):
        foot = eye.lie(4 * x, 4 * 98)
        unit = foot.y / FOCUS * 4
        top = foot + Vector((lean * unit, 0, 21 * unit))
        t.tube("spar", [foot - Vector((0, 0, 1.0)), foot.lerp(top, 0.55), top], [0.13, 0.1, 0.04], 8)
        nest = foot.lerp(top, 0.9)
        t.tube("spar", [nest, nest + Vector((0, 0, 0.12)), nest + Vector((0, 0, 0.3))], [0.16, 0.36, 0.4], 12)
        for row, half in yards:
            p = foot.lerp(top, (98 - row) / 21)
            t.tube("spar", [p + Vector((-half * unit, 0.4, 0.14 * lean)), p + Vector((half * unit, -0.4, -0.3 * lean))], [0.05, 0.05], 6)
        for s in (-1, 1):
            t.rope(foot + Vector((s * 5 * unit, 0, 0)), foot.lerp(top, 0.85), 0.02)
    t.done({"spar": more["spar"], "rope": more["rope"]}, Matrix.Identity(4), {})


# --- 3: both give up ------------------------------------------------------------------------------------------

def burnt_rig(r, brace):
    """What still stands of the ship on the left: three masts, their sails nearly edge on."""
    for x, truck, tiers in ((2.6, 6.6, ((3.9, 1.3, 1.2, 1.4), (5.9, 0.9))), (0.45, 9.9, ((4.4, 1.6, 1.4, 1.7), (7.2, 1.2), (9.0, 0.8))), (-2.55, 8.6, ((4.0, 1.4, 1.5, 1.5), (6.4, 1.0), (7.9, 0.7)))):
        r.square_mast((x, 0, 0.9), (x, 0, truck), (tiers[0][0] - 0.1, tiers[1][0] - 0.1), tiers, brace, 1.1, 1.2, 0.13, 0.5)
    r.tube("spar", [(3.9, 0, 1.4), (6.4, 0, 2.6)], [0.09, 0.03], 8)
    r.rope((2.6, 0, 6.0), (6.2, 0, 2.5), 0.013)


def fog(name, colour, shade, thick):
    """The material of smoke that lies in banks: a card of it is soft all round, lighter where it swells towards the light."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    seed = n.node("Attribute", attribute_type="OBJECT", attribute_name="seed").outputs["Fac"]
    x, y, _ = n.node("SeparateXYZ", n.colour_of("card")).outputs[:3]
    at = lambda k, up: n.node("CombineXYZ", n.math("ADD", n.math("MULTIPLY", x, k), seed), n.math("ADD", n.math("MULTIPLY", y, 1.25 * k), up), seed).outputs[0]  # noqa: E731
    lump, above, fine = n.noise(at(0.95, 0.0), 1.0, 5, 0.55), n.noise(at(0.95, 0.22), 1.0, 5, 0.55), n.noise(at(3.2, 0.0), 1.0, 5, 0.62)
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    body = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", lump, 0.5), 2.0), n.math("SUBTRACT", 0.75, n.math("MULTIPLY", off, 0.95)))
    alpha = n.math("MULTIPLY", n.math("MULTIPLY", n.span(body, 0.0, 0.9, 0.0, 1.0), n.span(off, 0.45, 0.98, 1.0, 0.0)), n.span(fine, 0.25, 0.7, thick * 0.75, thick * 1.1))
    lit = n.math("ADD", n.span(n.math("SUBTRACT", lump, above), -0.14, 0.14, 0.0, 0.75), n.span(fine, 0.3, 0.7, 0.0, 0.25))
    glow = n.node("Emission", n.mix(lit, S.lin(*shade), S.lin(*colour)), 1.0)
    n.t.links.new(n.node("MixShader", alpha, n.node("BsdfTransparent").outputs[0], glow.outputs[0]).outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


def shot(colour, name, places):
    """Sailcloth with holes shot and burnt in it where the original's sails have theirs (see blots), charred round them."""
    m = V.canvas(colour, 0.2, 1.3)
    m.name = name
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    x, y = n.node("SeparateXYZ", n.node("TexCoord").outputs["Window"]).outputs[:2]
    px, py = n.math("MULTIPLY", x, 960.0), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), 576.0)
    at = n.where()
    rag = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", n.noise(at, 1.3, 4, 0.6), 0.5), 1.1), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(at, 6.0, 4, 0.7, (1.0, 1.0, 0.5)), 0.5), 0.6))
    v = n.math("ADD", n.math("MINIMUM", blots(n, px, py, places), 1.0), rag)
    out = m.node_tree.nodes["Material Output"]
    whole = out.inputs["Surface"].links[0].from_socket
    char = n.node("BsdfDiffuse", S.lin(22, 18, 16)).outputs[0]
    edge = n.node("MixShader", n.span(v, 0.34, 0.5, 0.0, 0.95), whole, char).outputs[0]
    n.t.links.new(n.node("MixShader", n.span(v, 0.495, 0.505, 0.0, 1.0), edge, n.node("BsdfTransparent").outputs[0]).outputs[0], out.inputs["Surface"])
    return m


def truce():
    eye = K.Eye((0, 0, 2.5), FOCUS, 384)
    n, px, py = K.world()
    c = n.mix(n.span(K.drift(n, px, py, 300, 220, 0.0, 5.0, 4, 0.6, 60), 0.4, 0.62, 0.0, 1.0), S.lin(11, 11, 12), S.lin(18, 18, 20))
    K.behind(n, c, (30, 32, 36), (20, 22, 28), 0.5)
    K.sun((0.25, -1.0, 0.75), 0.75, (246, 232, 218), 14.0).visible_glossy = False
    sea = O.sea(eye.o, [], (7, 10, 14), (24, 31, 40), (26, 28, 32), None, 40.0, haze_from=12, haze_reach=60, haze_most=0.8, rough=0.16, ripple=0.8, crest=(40, 46, 54))
    sea.active_material.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.7

    toned(sea.active_material, [(97, (15, 15, 17)), (105, (36, 38, 41)), (114, (34, 37, 41)), (124, (25, 28, 33)), (144, (16, 18, 23))], 0.55, 0.55)
    torn = shot((172, 154, 136), "m_shot_sail", [(185, 36, 9, 3.2, 0.0, 1.0), (181, 70, 12, 3.6, 0.0, 1.0), (178, 104, 9, 9, 0.0, 1.0), (202, 60, 15, 2.6, 0.0, 1.0), (229, 20, 9, 2.2, 0.0, 1.0), (229, 107, 13, 8, -0.5, 1.0), (194, 107, 8, 4, 0.0, 0.8), (196, 16, 5, 5, 0.0, 0.7), (228, 64, 8, 2, 0.0, 0.9)])
    worn = shot((172, 154, 136), "m_worn_sail", [(138, 47, 6, 1.6, 0.0, 1.0), (120, 9, 2.2, 5, 0.0, 0.9)])
    side = V.timber("m_night", ((0, (22, 18, 16)), (0.35, (70, 50, 36)), (0.6, (36, 28, 24)), (0.72, (84, 60, 42)), (0.94, (46, 36, 28))), 7.0)
    dull = V.plain("m_night_gilt", (52, 40, 30), 0.3)
    more = dict(spar=V.plain("m_night_spar", (62, 46, 34), 0.4, stretch=(1, 1, 0.3)), gilt=dull, lid=dull)

    # The one in the middle, bow on: the foresails before the wider ones of her mainmast.
    at = eye.lie(4 * 118, 4 * 114)
    r = K.Rig(eye, at, -100, 31, 1.3, 1.42)
    V.loft(r, dict(aft=-4.3, fore=4.0, beam=1.3, rail=(1.2, 0.3, 0.5), ports=(-3.1, 0.86, 7, 0.62), tumble=0.05, rake=0.62, lantern=False))
    main, fore = r.pole(four([(121, 1)])[0], four([(120, 104)])[0], 0.15), r.pole(four([(118, 3)])[0], four([(116, 106)])[0], 0.14)
    for mast, tiers in ((main, ((57, 99, 147, 92, 151, 85), (24, 104, 141, 99, 146, 56), (7, 110, 134, 104, 140, 23))), (fore, ((57, 100, 137, 97, 138.5, 82.5), (24, 103, 134, 99, 138, 55), (8, 109, 130, 105, 134, 22)))):
        x = mast(4 * 60).x
        for k, (row, left, right, fl, fr, foot) in enumerate(tiers):
            r.sail(x, -8.0, four([(left - 3, row + 0.5), (right + 3, row - 0.5)]), four([(left, row + 1), (right, row)]), four([(fl, foot), (fr, foot)]), 0.22, (0.09, 0.07, 0.05)[k], (0.07, 0.09, 0.1)[k], 0.14)
            r.top(mast(4 * (row + 1.5)), (0.4, 0.26, 0.16)[k])
        for s in (1, -1):
            r.shrouds([(x + 0.1 - 0.2 * q, s * 1.2, 1.3) for q in range(5)], mast(4 * 58), 13)
    a, b = r.mid(*four([(117, 100)])[0]), Vector((6.4, 0.0, 2.3))
    r.tube("spar", [a, b], [0.11, 0.05], 8)
    for z, q in ((4 * 26, 1.0), (4 * 58, 0.7)):
        r.rope(fore(z), a.lerp(b, q), 0.013)
    # A spar shot loose from the masthead, hanging in its ropes.
    p, q = r.across(*four([(82, 7.5)])[0], 2.0), r.across(*four([(116, 20)])[0], 2.0)
    r.spar(p, q, 0.05)
    p, q = r.across(*four([(99, 47)])[0], 2.6), r.across(*four([(121, 55)])[0], 2.6)
    r.spar(p, q, 0.05)
    r.rope(fore(4 * 4), r.across(*four([(83, 62)])[0], 2.0), 0.02)
    K.Afloat(r, K.laid(r, SF.woods(worn, side, **more)))
    hot = (1.0, 0.36, 0.06)
    deck = at + Vector((-0.45, -5.4, 0))
    F.flame(deck + Vector((-0.1, 0, 1.75)), 0.62, 2.3, 5, (0.1, 0), 1.0, 1.0, hot)
    F.flame(deck + Vector((0.55, 0.3, 1.8)), 0.35, 1.3, 6, (0.1, 0), 0.8, 1.0, hot)
    # Close before the foot of the foresail, so that the light dies away up it.
    light = r.place @ fore(4 * 80)
    F.firelight(light + Vector((-0.1, -1.7, -0.1)), 470, 0.5)

    # The one on the right, near and shot to rags.
    at = eye.lie(4 * 211, 4 * 127)
    r = K.Rig(eye, at, -100, 32, 1.1, 1.08)
    V.loft(r, dict(aft=-4.3, fore=4.0, beam=1.3, rail=(1.2, 0.3, 0.5), ports=(-3.1, 0.86, 7, 0.62), tumble=0.05, rake=0.62, lantern=False))
    fore = r.pole(four([(214, -14)])[0], four([(211, 118)])[0], 0.14)
    x = fore(4 * 60).x
    r.stuff = "cloth_torn"
    for k, (row, left, right, fl, fr, foot) in enumerate(((64, 181, 236, 172, 238, 109), (23.5, 188, 236, 178, 237, 62.5), (-10, 198, 236, 192, 238, 22))):
        r.sail(x, -8.0, four([(left - 5, row + 0.8), (right + 3, row - 0.4)]), four([(left, row + 1), (right, row)]), four([(fl, foot), (fr, foot)]), 0.22, (0.09, 0.07, 0.05)[k], (0.05, 0.05, 0.05)[k], 0.14)
        r.top(fore(4 * (row + 1.5)), (0.4, 0.26, 0.16)[k])
    r.stuff = "cloth"
    for s in (1, -1):
        r.shrouds([(x + 0.1 - 0.2 * q, s * 1.2, 1.3) for q in range(5)], fore(4 * 65), 13)
    r.tube("spar", [(3.9, 0, 1.5), (6.3, 0, 2.5)], [0.11, 0.04], 8)
    K.Afloat(r, K.laid(r, SF.woods(worn, side, cloth_torn=torn, **more)))
    near = at.y - 4.4
    for px_, py_, away, r_, high, seed in ((203, 116, near, 0.4, 1.0, 11), (213, 117, near, 0.32, 0.8, 12), (234, 44, near + 0.5, 0.08, 0.6, 14)):
        F.flame(eye.far(4 * px_, 4 * py_, away), r_, high, seed, (0.08, 0), 0.7, 1.0, hot)
    hang = (r.place @ fore(4 * 60)).y
    for x_, row, e in ((199, 99, 105), (221, 93, 34), (200, 53, 60), (222, 56, 36)):
        F.firelight(eye.far(4 * x_, 4 * row, hang - 1.15), e, 0.3)

    # The one that burns out on the left.
    at = eye.lie(4 * 50, 4 * 107)
    s = at.y / 26.5
    V.ship("brig", at, 182, 4, worn=1.2, scale=s, seed=33, thin=1.5, rig=burnt_rig, cloth=F.tattered((170, 146, 120), 0.40, 7))
    for x, z, r_, high, seed in ((2.6, 2.6, 0.26, 1.8, 21), (0.45, 1.8, 0.34, 2.3, 23), (0.45, 4.9, 0.24, 1.9, 24), (-2.5, 1.6, 0.18, 1.0, 25)):
        p = at + Vector((-x, -0.5, z)) * s
        F.flame(p, r_ * s, high * s, seed, (0.1 * s, 0), 0.6, 1.0, hot, 14)
    for x, z, e in ((2.6, 3.4, 700), (0.5, 3.2, 1300), (0.5, 6.2, 700), (-2.5, 3.0, 260)):
        F.firelight(at + Vector((-x - 0.1, -1.2, z)) * s, e, 0.8)

    # The smoke, in banks of soft cards: (column, row, half its size, how far off) in the original's pixels.
    rnd = random.Random(9)
    pale, dim, warm = fog("m_bank", (82, 85, 89), (38, 40, 43), 0.62), fog("m_rag", (56, 60, 65), (22, 24, 27), 0.6), fog("m_fire_smoke", (150, 86, 44), (52, 38, 30), 0.5)
    k = 0

    def bank(x0, x1, y0, y1, size, away, count, what):
        nonlocal k
        for i in range(count):
            u = (i + 0.5) / count
            d = away * rnd.uniform(0.94, 1.06)
            o = K.card(eye, what, 3.7 * k + 1.3)
            K.aged(o, eye.far(4 * (x0 + (x1 - x0) * u + rnd.uniform(-4, 4)), 4 * rnd.uniform(y0, y1), d), size * rnd.uniform(0.8, 1.25) * 4 * d / FOCUS, 0.0)
            k += 1
    bank(-6, 34, 72, 90, 24, 75, 10, pale)
    bank(-4, 100, 94, 104, 22, 42, 18, pale)
    bank(60, 92, 70, 88, 17, 48, 7, dim)
    bank(92, 176, 102, 114, 18, 23.5, 16, pale)
    bank(106, 128, 92, 99, 9, 23, 4, warm)
    bank(150, 176, 62, 98, 17, 35, 11, dim)
    bank(-8, 104, 106, 122, 20, 21, 20, pale)
    bank(96, 186, 114, 122, 14, 19, 12, dim)
    bank(166, 248, 116, 128, 16, 13.2, 14, dim)
    bank(-8, 34, 4, 16, 21, 80, 9, dim)
    bank(56, 100, 2, 13, 17, 80, 9, dim)
    bank(100, 152, -5, 3, 13, 60, 7, dim)
    bank(166, 200, 0, 10, 15, 80, 7, dim)

    # What floats.
    wood, black = Q.wood((92, 68, 48), "m_wreck", "x", vary=0.5, wear=0.6), Q.wood((44, 34, 28), "m_wet", "x", vary=0.5, wear=0.4)
    glowing = Q.wood((206, 150, 96), "m_lit_spar", "x", vary=0.4)
    p, q = eye.lie(4 * 93, 4 * 125.5, 0.12), eye.lie(4 * 122, 4 * 137, 0.1)
    M.bar(p, q, 0.17, glowing)
    lamp = F.firelight(p.lerp(q, 0.4) + Vector((0.1, -0.5, 0.75)), 42, 0.2, (255, 170, 90))
    lamp.data.use_custom_distance, lamp.data.cutoff_distance = True, 2.4
    at = eye.lie(4 * 56, 4 * 146)
    M.cask((at.x, at.y, -0.62), 0.78, 1.6, (96, 80, 62), 20, (5, -4))
    for _ in range(24):
        row = 127 + 18 * rnd.random() ** 0.8
        p = eye.lie(4 * rnd.uniform(-6, 246), 4 * row, rnd.uniform(0.0, 0.1))
        a = rnd.gauss(0, 0.35)
        long = rnd.uniform(0.5, 2.0)
        M.bar(p, p + Vector((math.cos(a) * long, math.sin(a) * long, rnd.uniform(-0.08, 0.16))), rnd.uniform(0.05, 0.14), rnd.choice((wood, black, black)))
    for px_, row, up in ((171, 137, 0.7), (30, 134, 0.5), (222, 139, 0.45), (84, 141, 0.35)):
        p = eye.lie(4 * px_, 4 * row, -0.2)
        M.bar(p, p + Vector((rnd.uniform(-0.3, 0.3), 0.1, up + 0.2)), 0.14, black)


# --- 8: the fort's booty ----------------------------------------------------------------------------------------

DECK, TALL = 2.9, 1.7         # our deck over the water, the eye over the deck


def bright():
    """A clear day: strong blue, its clouds only a lighter blue."""
    n, px, py = K.world()
    c = K.ramp(n, py, [(0, (42, 82, 168)), (90, (39, 77, 160)), (180, (47, 94, 180)), (290, (58, 108, 192)), (324, (68, 114, 186))])
    big = K.drift(n, px, py, 330, 130, -0.25, 6.0, 6, 0.6, 90)
    c = n.mix(n.span(big, 0.5, 0.7, 0.0, 0.5), c, S.lin(82, 124, 214))
    c = n.mix(n.span(big, 0.32, 0.46, 0.4, 0.0), c, S.lin(36, 58, 144))
    fine = K.drift(n, px, py, 110, 60, -0.25, 13.0, 6, 0.66, 50)
    veil = blots(n, px, py, [(8, 14, 16, 9, 0.0, 0.8), (124, 9, 24, 12, -0.35, 0.95), (22, 78, 40, 9, 0.0, 0.5), (158, 48, 16, 9, 0.0, 0.4), (200, 76, 60, 6, 0.0, 0.4), (68, 62, 14, 12, 0.0, 0.3), (232, 58, 20, 16, 0.0, 0.3)])
    c = n.mix(n.math("MULTIPLY", veil, n.span(fine, 0.3, 0.65, 0.3, 1.0)), c, S.lin(132, 154, 216))
    K.behind(n, c, (128, 156, 196), (58, 98, 176), 0.8)


def cask(px, top, r, turn, colour, long, lying=True, foot=None):
    """A cask of the deck whose upper edge is seen at a point of the picture; hoops of split withies, as the original's."""
    d = (TALL - 2 * r if lying else TALL - long) * FOCUS / (4 * top - 324)
    at = Vector(((4 * px - 480) / FOCUS * d, d, DECK))
    if lying:
        a = math.radians(turn)
        o = M.cask((at.x + math.sin(a) * long / 2, at.y + math.cos(a) * long / 2, DECK + r), r, long, colour)
        o.rotation_euler = (math.pi / 2, math.radians(px * 7 % 360) * 0.0, -a)
    else:
        o = M.cask(at, r, long, colour, turn)
    withy = Q.wood((176, 140, 92), "m_withy", "x", vary=0.35)
    for s in o.material_slots:
        if s.material.name == "m_hoop":
            s.material = withy
    return o


def booty():
    eye = K.Eye((0, 0, DECK + TALL), FOCUS, 324)
    bright()
    K.sun((0.55, -0.85, 1.0), 4.6, (255, 232, 194), 1.6)
    on = lambda x, row, z=0.0: eye.lie(4 * x, 4 * row, DECK + z)  # noqa: E731

    ship_at = eye.lie(4 * 97, 4 * 93)
    sea = O.sea(eye.o, [O.wake(ship_at, -36, 31, 8.4, 0.8, 0.5)], (5, 42, 52), (36, 112, 112), (32, 72, 96), [O.Tile(46.0, 3.2, 80, 0.15, 1), O.Tile(19.3, 1.1, 100, 0.07, 2)], 60.0, haze_from=10, haze_reach=60, haze_most=0.5, rough=0.16, ripple=1.3, crest=(150, 206, 196), caps=0.8)
    toned(sea.active_material, [(81, (24, 58, 82)), (86, (24, 60, 68)), (93, (38, 88, 90)), (100, (56, 112, 108)), (118, (64, 118, 112))], 0.4, 0.5)

    # The ship: her two masts' sails stand one before the other and nearly hide them.
    r = K.Rig(eye, ship_at, -36, 41, 1.0, 3.6)
    V.loft(r, dict(aft=-4.3, fore=4.0, beam=1.3, rail=(1.42, 0.12, 0.2), ports=(-3.2, 0.8, 8, 0.52), tumble=0.05, rake=0.55, knee=0.5, lantern=False))
    main, fore = r.pole(four([(92, 7)])[0], four([(90, 84)])[0], 0.14), r.pole(four([(110, 4)])[0], four([(110, 86)])[0], 0.13)
    brace = 47.0
    for at, tiers in ((main, ((48.5, 67, 113, 62, 114, 76), (25.5, 75, 107, 67, 112, 47), (12.5, 80, 103, 76, 107, 24.5))), (fore, ((49, 88, 128, 86, 132, 77), (25.5, 93, 119.5, 88, 127, 47.5), (10.5, 97, 114, 93, 119, 24.5)))):
        x = at(200).x
        for k, (row, left, right, fl, fr, foot) in enumerate(tiers):
            r.sail(x, brace, four([(left - 1.5, row), (right + 1.5, row)]), four([(left, row + 0.5), (right, row + 0.5)]), four([(fl, foot), (fr, foot)]), 0.3, (0.075, 0.06, 0.045)[k], (0.05, 0.07, 0.09)[k])
            r.top(at(4 * (row + 0.5)), (0.34, 0.22, 0.12)[k])
        for s in (1, -1):
            r.shrouds([(at(330).x + 0.1 - 0.2 * q, s * 1.2, 1.4) for q in range(6)], at(4 * 49), 14)
    a, b = r.mid(*four([(120, 79)])[0]), r.mid(*four([(151, 53)])[0])
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.1, 0.07, 0.03], 9)
    r.stuff = "cloth_jib"
    for head, tack, clew in (((117, 27), (142.5, 51.5), (131, 62.5)), ((110, 35), (131.5, 66), (121, 74))):
        head, tack, clew = (r.mid(*p) for p in four((head, tack, clew)))
        r.fore_and_aft(head, tack, clew, (0, 0.35, 0))
        r.rope(head + (head - tack) * 0.35, tack + (tack - head) * 0.12, 0.011)
    r.stuff = "cloth"
    r.rope(fore(24), b, 0.011)
    r.rope(b, (4.3, 0, 0.5), 0.012)
    for at, row in ((main, 8), (fore, 5)):
        V.pennant(r, at(4 * row), 0.8, row, 150)
    side = V.timber("m_prize", ((0, (24, 20, 18)), (0.34, (40, 32, 26)), (0.4, (150, 132, 98)), (0.76, (42, 34, 28)), (0.82, (108, 92, 68)), (0.95, (40, 32, 26))), 6.0)
    K.Afloat(r, K.laid(r, SF.woods(V.canvas((230, 202, 158), 0.2, 0.8), side, cloth_jib=V.canvas((196, 172, 138), 0.55, 0.9), flag=V.plain("m_white_flag", (224, 224, 226), 0.1), lid=V.plain("m_prize_lid", (92, 74, 54), 0.3))))

    # A hulk on the left with the stump of a mast.
    r = K.Rig(eye, eye.lie(4 * 20, 4 * 96.5), 4, 42, 1.4, 1.75)
    V.loft(r, dict(aft=-4.3, fore=4.0, beam=1.2, rail=(1.25, 0.1, 0.25), ports=(-3.1, 0.86, 8, 0.6), rake=0.6, knee=0.5, lantern=False))
    foot, top = r.mid(*four([(17, 90)])[0]), r.mid(*four([(17.5, 68)])[0])
    r.tube("spar", [foot, top], [0.17, 0.1], 9)
    r.furled(foot + Vector((-0.1, 0.2, 2.1)), foot + Vector((0.55, 0.2, 0.9)), 0.3, 5)
    for s in (1, -1):
        r.shrouds([(foot.x + 0.7 - 0.3 * q, s * 1.1, 1.2) for q in range(5)], foot.lerp(top, 0.9), 9, 0.016)
    r.tube("spar", [(3.7, 0, 1.4), (6.2, 0, 1.9)], [0.12, 0.05], 8)
    K.Afloat(r, K.laid(r, SF.woods(V.canvas((70, 60, 52), 0.05, 0.9), V.timber("m_hulk", ((0, (28, 22, 18)), (0.4, (92, 66, 46)), (0.7, (52, 40, 32)), (0.94, (84, 62, 44))), 7.0))))

    # Our deck, its rail, the gun.
    back = on(0, 118).y
    planks = Q.wood((124, 108, 92), "m_our_deck", "x", (0.19, "y"), 0.4, wear=0.7)
    M.box((0, back / 2, DECK - 0.1), (30, back + 0.3, 0.2), planks)
    oak = Q.wood((96, 76, 54), "m_our_rail", "x", vary=0.4)
    M.balustrade((-6.4, back, DECK), (6.4, back, DECK), 0.8, 54, Q.wood((116, 98, 74), "m_our_balusters", "z", vary=0.35))
    M.soft(M.box((0, back, DECK + 0.03), (14, 0.2, 0.08), oak), 0.015)
    gun = on(80, 121.5)
    Y.long_gun(gun, 163, 2.75, 0.33, 0.62)

    # The casks, from the farthest.
    brown = (128, 98, 66)
    cask(134, 100.5, 0.47, 50, brown, 1.05)
    cask(173.5, 120.5, 0.25, 40, brown, 0.55)
    cask(108, 118.5, 0.36, 42, (120, 90, 58), 0.95)
    cask(119, 122.5, 0.36, 44, brown, 0.98)
    cask(80, 127.5, 0.33, 46, (134, 106, 62), 0.8)
    cask(152, 116.5, 0.37, 30, (112, 84, 56), 0.84, False)

    # The bitts with their beam and pins.
    post, dark = Q.wood((128, 98, 66), "m_bitt", "z", vary=0.4, wear=0.6), Q.wood((84, 64, 46), "m_beam", "x", vary=0.45)
    p = on(169.5, 123)
    M.soft(M.box((p.x, p.y, DECK + 0.72), (0.5, 0.42, 1.44), post), 0.03)
    M.soft(M.box((p.x, p.y, DECK + 1.36), (0.56, 0.48, 0.12), post), 0.03)
    p2 = on(182, 122)
    M.soft(M.box((p2.x, p2.y, DECK + 0.73), (0.27, 0.36, 1.46), post), 0.03)
    q = on(204, 122)
    M.soft(M.box((q.x + 0.35, q.y, DECK + 0.62), (2.3, 0.3, 0.4), dark), 0.03)
    for x, up in ((188, 1.12), (195, 1.0), (201, 1.08), (209, 0.98)):
        p = on(x, 122)
        o = M.turned([(0.0, 0.0), (0.03, 0.0), (0.03, 0.28), (0.05, 0.3), (0.045, 0.4), (0.055, 0.46), (0.0, 0.48)], dark, 14, "pin")
        o.location = (p.x, p.y, DECK + up - 0.42)
    # Folded sailcloth before it, the boards of a broken case, a chest with a gun's barrel on it.
    cloth = Q.simple((158, 152, 150), 0.95, 0.05, "m_folded", 0.35, 7.0, 0.8)
    for k in range(3):
        p = on(205, 125.5 - 0.6 * k)
        M.soft(M.box((p.x + 0.03 * k, p.y, DECK + 0.07 + 0.13 * k), (1.62 - 0.08 * k, 0.8, 0.13), cloth, 0.04 * k), 0.05)
    pale = Q.wood((190, 146, 94), "m_new_board", "x", vary=0.35, wear=0.4)
    for (a, b), wide, z in ((((169, 133), (229, 126)), 0.17, 0.1), (((170, 133.5), (226, 142)), 0.17, 0.13), (((186, 140), (229, 129.5)), 0.16, 0.17), (((188, 127.5), (214, 143)), 0.15, 0.2), (((206, 143), (232, 135)), 0.18, 0.15)):
        a, b = on(*a, z), on(*b, z + 0.03)
        o = M.box((a + b) / 2, ((b - a).length, wide, 0.035), pale, math.atan2(b.y - a.y, b.x - a.x))
        M.soft(o, 0.006)
    for k in range(3):
        p = on(196 + 13 * k, 137.5 - k)
        M.box((p.x, p.y, DECK + 0.05), (0.62, 0.5, 0.08), Q.wood((138, 104, 66), "m_old_board", "x", (0.12, "y"), 0.4), 0.2 * k)
    d = 4.7
    top = TALL - (4 * 104 - 324) / FOCUS * d
    left = (4 * 216.5 - 480) / FOCUS * d
    # Turned so that we see its front only.
    turn = -math.atan2(left, d)
    stand = Matrix.Translation((left, d, DECK)) @ Matrix.Rotation(turn, 4, "Z")
    chest = M.box((0, 0, 0), (1.5, 0.9, top), Q.wood((112, 70, 42), "m_big_chest", "x", (0.24, "z"), 0.45, wear=0.5))
    chest.matrix_world = stand @ Matrix.Translation((0.75, 0.45, top / 2))
    M.soft(chest, 0.02)
    iron = Q.metal((44, 42, 44), 0.5, "m_gun", 0.5, 9, (28, 26, 28))
    for z in (0.16, top - 0.12):
        o = M.soft(M.box((0, 0, 0), (1.53, 0.93, 0.07), iron), 0.006)
        o.matrix_world = stand @ Matrix.Translation((0.75, 0.45, z))
    prof = [(0.0, 0.06), (0.055, 0.0), (0.105, 0.0), (0.125, 0.04), (0.125, 0.09), (0.1, 0.13), (0.088, 0.24), (0.1, 0.27), (0.1, 0.32), (0.09, 0.35), (0.115, 1.2), (0.125, 1.22), (0.125, 1.3), (0.115, 1.32), (0.13, 2.2)]
    o = M.turned(prof, iron, 36, "barrel")
    o.modifiers.new("edges", "EDGE_SPLIT").split_angle = math.radians(28)
    o.location, o.rotation_euler = (left - 0.02, d + 0.2, DECK + top + 0.135), (0, math.pi / 2 - 0.03, math.radians(6))

    # Three stays, near us.
    t = V.Parts()
    for a, b in (((5, -2), (71, 146)), ((-1, 18), (42.5, 146)), ((-1, 62), (18.5, 146))):
        p, q = eye.far(4 * a[0], 4 * a[1], 3.0), eye.far(4 * b[0], 4 * b[1], 3.0)
        SF.cabled(t, [p, q], 0.0165, "rope", 0.15)
    t.done({"rope": Q.simple((158, 116, 78), 0.9, 0.1, "m_stay", 0.35, 60.0, 0.4)}, Matrix.Identity(4), {})


# --- 5: no fort --------------------------------------------------------------------------------------------------

def harbor():
    # That scene's materials lie still in the world.
    own, S.Net.where = S.Net.where, lambda self: self.node("NewGeometry").outputs["Position"]
    M.scene_5()
    S.Net.where = own
    # The last roofs and the woods go dark against it.
    for m in bpy.data.materials:
        if m.node_tree and m.node_tree.nodes["Material Output"].get("hazed"):
            for q in m.node_tree.nodes:
                if q.type == "EMISSION":
                    q.inputs["Color"].default_value = (*S.lin(34, 46, 76), 1)
    n, px, py = K.world()
    K.behind(n, K.ramp(n, py, [(0, (26, 84, 176)), (30, (32, 92, 186)), (66, (40, 92, 172))]), (120, 160, 210), (40, 88, 170), 1.0)


SCENES = {0: victory, 2: draw, 3: truce, 5: harbor, 8: booty}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    out = os.path.abspath(argv[0])
    os.makedirs(out, exist_ok=True)
    for n in [int(a) for a in argv[1:] if "=" not in a] or sorted(SCENES):
        M.reset()
        F.LIVE.clear()
        F.LIGHTS.clear()
        O.LAID.clear()
        SCENES[n]()
        bpy.context.scene.cycles.max_bounces = 6
        bpy.context.scene.cycles.transparent_max_bounces = 24
        M.render(os.path.join(out, "event_%d.png" % n), int(opts.get("samples", 128)), float(opts.get("scale", 2)))
        for q in F.LIVE:
            if os.path.exists(q[0].filepath):
                os.remove(q[0].filepath)


if __name__ == "__main__":
    main()
