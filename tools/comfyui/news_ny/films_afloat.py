"""The news films on the water and aboard, each after the original's own frames (news_films.py renders them, film_kit.py
holds what they share; README.md has the table):

ESCRA06A to E  a new ship of the five kinds stands in past the quay
ESCRA08  the pirates' flag over the round top, seen from below as one climbs round it
ESCRA09  a fight with pirates: out between two ships that come on, a black-sailed one passing on the right
ESCRA10  a pirate's empty deck: the dead in the rigging, the wheel turning by itself
ESCRB02  a storm at night: three ships, what is left of others, and the lightning, at the original's frames
ESCRB03  (and 06) down in the hold: a coffin with a crucifix among the lading, two lanterns, ropes that swing
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as K  # noqa: E402
from film_kit import B, F, M, Moving, O, S, TAU, lying, path, seen, shake, smooth  # noqa: E402
import missions_quay as Y  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402
import town_buildings as TB  # noqa: E402

SKIN = (206, 152, 108)


# --- The water ---------------------------------------------------------------------------------------------

class Water:
    """The sea of a film: its surface at height z, laid out again for every frame."""

    def __init__(self, cam, z=0.0, metre=1.0, rows=520, cols=900, **more):
        self.cam, self.z, self.metre = cam, z, metre
        cam.location.z -= z
        self.o = O.sea(cam, [], rows=rows, cols=cols, steady=True, **more)
        self.o.location.z = z
        cam.location.z += z
        self._eye()

    def _eye(self):
        self.o.active_material.node_tree.nodes["eye"].inputs[1].default_value = tuple(self.cam.location)

    def at(self, t, wakes=()):
        self.cam.location.z -= self.z
        O.roll(self.o, self.cam, t, wakes, self.metre)
        self.cam.location.z += self.z
        self._eye()


class Vessel:
    """A ship built once and moved: to(at, yaw, heel, trim, scale) sets her."""

    def __init__(self, kind, brace, seed, thin=1.0, **more):
        self.parts = V.ship(kind, (0, 0, 0), 0.0, brace, seed=seed, thin=thin, **more)
        bpy.context.view_layer.update()
        self.own = [o.matrix_world.copy() for o in self.parts]

    def to(self, at, yaw, heel=0.0, trim=0.0, scale=1.0):
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(trim), 4, "Y") @ Matrix.Rotation(math.radians(heel), 4, "X") @ Matrix.Scale(scale, 4)
        for o, own in zip(self.parts, self.own):
            o.matrix_world = m @ own


# --- The quay ------------------------------------------------------------------------------------------------

# Where the original's things stand was worked out from where they are seen in six of its frames, the eye 3.63 over the
# stones: so the camera's way, and so what is given here in units.
EYE, HORIZON, QUAY_WATER = 3.63, 308 / 576, -1.3
WAY = [(0, (0.0, 0.0)), (15, (0.56, 0.76)), (30, (1.13, 1.56)), (45, (1.68, 2.30)), (60, (2.08, 2.80)), (75, (2.27, 3.06))]


def far_town(cam):
    """The town over the water, pale with distance: sand, houses up the hill to its ridge, woods to the left."""
    rnd = random.Random(6)
    ridge = lambda px: np.interp(px, (-400, 0, 120, 190, 300, 420, 560, 760, 900, 1000, 1400), (25, 27, 29, 25, 27, 34, 30, 34, 31, 30, 27))  # noqa: E731
    shore = lambda px: np.interp(px, (-400, 0, 300, 600, 760, 1000, 1400), (330, 330, 318, 300, 285, 275, 270))  # noqa: E731

    def height(X, Y):
        px = 480 + 933 * X / Y
        d = Y - shore(px)
        sand = np.interp(px, (100, 300, 560, 800, 1400), (8, 12, 30, 46, 50))
        up = np.interp(np.clip(d / 150, 0, 1), (0, 0.2, 0.55, 1), (0.0, 0.3, 0.62, 1.0))
        return np.where(d < 0, -3, np.where(d < sand, 0.17 * np.clip(d, 0, 200), 0.17 * sand + (ridge(px) - 0.17 * sand) * np.clip(up, 0, 1) ** 1.0)) + 0.6 * M.rumple(X, Y, 40, 7)
    ground = Q.land((92, 96, 90), (136, 132, 122), (178, 166, 142), 0.05, 0.4, name="m_far_shore", patches=0.8, drop="sand")
    M.terrain(-300, 360, 262, 520, 4, height, ground, {"sand": lambda X, Y: np.clip(1.4 - np.abs(Y - shore(480 + 933 * X / Y)) / np.interp(480 + 933 * X / Y, (100, 300, 560, 800, 1400), (8, 12, 30, 46, 50)), 0, 1)})
    roofs = [(150, 134, 130), (122, 114, 116), (166, 150, 142), (108, 102, 108), (184, 172, 164)]
    pool = [M.built(TB.house(rnd, storeys=rnd.choice((1, 2, 2, 3)), pitch=math.radians(rnd.uniform(38, 50)), roof=rnd.choice(roofs), l=rnd.uniform(0.9, 1.5))) for _ in range(12)]
    trees = M.tree_pool((("broadleaf", (0.5, 0.3, 0.3, 0.2, (0.95, 1.0, 0.95))),))
    top = lambda x, y: float(height(np.array([[x]]), np.array([[y]]))[0, 0])  # noqa: E731
    for _ in range(2200):
        px, k = rnd.uniform(-60, 1300), rnd.random() ** 0.8
        s = float(shore(px))
        sand = float(np.interp(px, (100, 300, 560, 800, 1400), (8, 12, 30, 46, 50)))
        y = s + sand + 1 + k * (158 - sand)
        x = (px - 480) / 933 * y
        if px < 175 or rnd.random() < 0.05:
            M.again(rnd.choice(trees), (x, y, top(x, y) - 0.4), rnd.uniform(0, 6.3), rnd.uniform(5, 9))
        else:
            M.again(rnd.choice(pool), (x, y, top(x, y) - 0.3), rnd.choice((0, 0, math.pi / 2)) + rnd.uniform(-0.25, 0.25), rnd.uniform(6.0, 9.5))
    for m in bpy.data.materials:
        if m.name in ("m_building", "m_far_shore") or m.name.startswith("tree"):
            Q.hazed(m, (142, 156, 192), 100, 420, 0.62)


def scroll(c, r, wide, material, turn=0.0, turns=1.9):
    """A carved volute, its face towards us."""
    line = []
    for k in range(46):
        a = TAU * turns * k / 45 + turn
        q = r * (1 - 0.86 * k / 45)
        line.append((c[0] + q * math.cos(a), c[1], c[2] + q * math.sin(a)))
    p = V.Parts()
    p.tube("stone", line, [wide * (1 - 0.6 * k / 45) for k in range(46)], 8)
    p.done({"stone": material}, Matrix.Identity(4), {})


def moored(d=12.0):
    """The stern of the ship that lies at the quay on the left, with her mizzen and what hangs from its yard."""
    x = lambda px: (px - 480) / 933 * d  # noqa: E731
    oak, dark = Q.wood((128, 96, 56), "m_moored_oak", "x", vary=0.4), Q.wood((58, 44, 34), "m_moored_dark", "x", (0.22, "z"), 0.4)
    gilt, pale = Q.metal((206, 168, 66), 0.4, "m_moored_gilt", 0.3), Q.simple((122, 118, 110), 0.85, 0.15, "m_moored_carved", 0.4, 6.0, 0.6)
    M.soft(M.box((x(275) - 4.0, d + 0.45, 3.34), (8.0, 1.3, 0.13), oak), 0.03)
    M.soft(M.box((x(262) - 4.0, d + 0.5, 3.18), (8.0, 1.1, 0.16), oak), 0.04)
    Y.small_rail((x(272), d, 3.42), (x(272) - 5.0, d, 3.42), 0.8, 27, oak)
    Y.small_rail((x(272), d, 3.42), (x(272) - 0.1, d + 1.1, 3.42), 0.8, 5, oak)
    M.box((x(165) - 3.0, d + 0.6, 2.4), (6.0, 1.0, 1.5), dark)
    M.box((x(100) - 3.0, d + 0.7, 0.2), (6.0, 1.0, 3.6), dark)
    # The gilt figures under the gallery: pairs of beasts back to back.
    p = V.Parts()
    for k in range(5):
        c = x(150) - 0.46 * k
        for s in (-1, 1):
            p.tube("gilt", [(c + s * 0.05, d + 0.05, 2.34), (c + s * 0.13, d, 2.44), (c + s * 0.07, d - 0.02, 2.6), (c + s * 0.12, d, 2.78), (c + s * 0.06, d - 0.02, 2.93), (c + s * 0.15, d - 0.03, 2.99)], [0.04, 0.045, 0.055, 0.045, 0.05, 0.02], 7)
            p.tube("gilt", [(c + s * 0.09, d - 0.02, 2.62), (c + s * 0.19, d - 0.05, 2.7), (c + s * 0.16, d - 0.05, 2.8)], [0.03, 0.025, 0.015], 6)
    p.done({"gilt": gilt}, Matrix.Identity(4), {})
    # Its bracket: a run of scrolls, and the spar that sticks out.
    for px, y, r in ((205, 398, 0.33), (160, 424, 0.36), (118, 440, 0.34), (188, 446, 0.24), (76, 452, 0.34)):
        scroll((x(px), d - 0.06, EYE - (y - 308) / 933 * d), r, 0.12, pale, px * 0.03)
    M.box((x(120), d + 0.3, 2.15), (1.7, 0.6, 1.0), pale)
    p = V.Parts()
    a, b = Vector((x(186), d - 0.7, 1.72)), Vector((x(226), d - 0.9, 1.0))
    for k in range(9):
        p.tube("black" if k % 2 else "white", [a.lerp(b, k / 9), a.lerp(b, (k + 1) / 9)], 0.1, 9)
    p.done({"black": Q.simple((22, 20, 22), 0.8, name="m_fender_black"), "white": Q.simple((196, 192, 184), 0.8, name="m_fender_white")}, Matrix.Identity(4), {})
    # The mast with its wooldings, the yard with its furled sail, the shrouds, the tackles.
    r = V.Rig(66, 1.0)
    mast = Vector((x(34), d + 0.75, 0))
    r.tube("spar", [mast, mast + Vector((0, 0, 13))], [0.34, 0.28], 18)
    for z in (4.4, 4.5, 4.6, 6.3, 6.4, 6.5, 6.6, 8.9, 9.0, 9.1):
        r.tube("rope", [mast + Vector((0, 0, z)), mast + Vector((0, 0, z + 0.07))], 0.36, 18)
    a, b = Vector((x(28), d + 0.25, 5.98)), Vector((-2.68, d - 0.25, 5.52))
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.1, 0.1, 0.06], 9)
    r.furled(a + Vector((0, -0.04, 0.09)), a.lerp(b, 0.93) + Vector((0, -0.04, 0.09)), 0.11, 12)
    r.shrouds([(x(70 + 26 * k), d + 0.9, 3.5) for k in range(5)], mast + Vector((0.1, 0.0, 12.0)), 34, 0.016)
    for k in (0.33, 0.68, 0.97):
        q = a.lerp(b, k)
        r.tube("rope", [q - Vector((0, 0, 0.02)), q - Vector((0, 0, 0.12)), q - Vector((0, 0, 0.27)), q - Vector((0, 0, 0.32))], [0.03, 0.11, 0.1, 0.02], 9)
        r.tube("rope", [q - Vector((0, 0, 0.3)), Vector((q.x, d, 4.2))], 0.03, 6)
    r.tube("rope", [a + Vector((0.5, 0, 0)), a + Vector((0.55, 0, 0.35))], 0.06, 6)
    r.done({"spar": Q.wood((120, 96, 66), "m_moored_spar", "z", vary=0.35), "rope": Q.simple((42, 34, 28), 0.9, name="m_moored_rope"), "cloth": V.canvas((140, 118, 86), 0.1, 1.0)}, Matrix.Identity(4), {"cloth": "cloth"})


def quayside(cam):
    """The stones, the rail, the jetty with its casks, the barrels on the right."""
    edge = lambda X: np.interp(X, (-12, -1.0, 1.4, 14), (13.6, 13.6, 17.8, 18.6))  # noqa: E731
    M.terrain(-12, 14, 4.5, 19, 0.07, lambda X, Y_: np.where(Y_ < edge(X), 0.03 * M.rumple(X, Y_, 0.9, 4), -1.2), Q.land((54, 47, 40), (112, 96, 78), (132, 112, 86), 1.5, 0.9, (1.0, 1.0, 1.0), "m_quay_stones", 0.45))
    side = Q.stone((110, 98, 82), (0.6, 0.3), 0.03)
    M.straight_wall((-12, 13.7), (-1.0, 13.45), -2.0, [(0, 0.92), (1, 0.92)], side, 0.3)
    M.straight_wall((-1.0, 13.6), (1.4, 17.9), -2.0, [(0, 0.1), (1, 0.1)], side, 0.3)
    M.straight_wall((1.4, 17.9), (14, 18.7), -2.0, [(0, 0.1), (1, 0.1)], side, 0.3)
    rail = Q.wood((112, 86, 58), "m_quay_rail_6", "z", vary=0.35)
    Y.small_rail((-1.3, 13.4, 0.92), (-11.0, 13.65, 0.92), 0.76, 42, rail)
    dark, top = Q.wood((66, 50, 38), "m_jetty_6", "x", (0.2, "y"), 0.4), Q.wood((108, 82, 56), "m_jetty_top", "y", (0.22, "x"), 0.4)
    post = Q.wood((52, 42, 34), "m_jetty_post", "z", vary=0.4)
    M.soft(M.box((0.1, 13.6, 2.02), (2.6, 1.7, 0.12), top), 0.02)
    M.box((0.1, 12.78, 1.88), (2.6, 0.1, 0.18), dark)
    M.box((0.3, 13.5, 1.05), (2.4, 1.4, 0.12), dark)
    for px, y, h in ((-1.13, 12.7, 2.47), (-0.2, 12.75, 2.0), (0.6, 12.72, 2.0), (1.34, 12.75, 2.4), (-1.1, 14.4, 2.3), (1.3, 14.4, 2.3)):
        M.soft(M.box((px, y, h / 2 - 0.9), (0.15, 0.15, h + 1.8), post), 0.02)
    t = M.Timber()
    for a, b in (((-1.1, 12.75, 0.3), (0.1, 12.75, 1.8)), ((0.1, 12.75, 1.8), (1.3, 12.75, 0.4)), ((-1.0, 12.7, 1.2), (1.3, 12.7, 1.25))):
        t.pole(a, b, 0.06)
    # A boat's worth of dark timber stowed under it.
    rnd = random.Random(61)
    for k in range(13):
        t.pole((-0.6 + rnd.uniform(-0.3, 0.3), 12.9 + 0.09 * k, 1.2 + rnd.uniform(0, 0.22)), (1.7 + rnd.uniform(-0.4, 0.3), 12.9 + 0.09 * k, 1.2 + rnd.uniform(0, 0.24)), 0.075)
    t.stand(post)
    for k, (px, y) in enumerate(((-0.52, 13.3), (-0.12, 13.25), (0.3, 13.35), (-0.3, 13.75), (0.12, 13.8), (0.62, 13.7))):
        M.cask((px, y, 2.08), 0.19, 0.46, (126, 98, 66), 40 * k)
    colour, low = (118, 98, 70), (104, 84, 60)
    for px, y, turn in ((2.1, 12.35, 28), (3.45, 12.45, 24), (4.85, 12.6, 26), (6.3, 12.8, 24), (7.8, 13.1, 26), (3.3, 13.6, 25), (4.8, 13.9, 25), (6.3, 14.1, 25), (7.8, 14.4, 25)):
        Y.lying(px, y, 0.0, 0.48, 1.2, low, -turn)
    for px, y in ((4.75, 13.9), (6.9, 14.5), (9.0, 15.1)):
        Y.lying(px, y, 0.72, 0.66, 1.5, colour, -26)
    M.chest_crate((8.6, 16.9, 1.3), (0.85, 0.8, 0.95), 8, (136, 102, 66))
    M.cask((9.5, 16.8, 2.5), 0.42, 1.2, low, 0, (0.4, 1.2))
    M.box((8.8, 16.9, 0.65), (3.0, 1.2, 1.3), post)
    # The case and the bale by the moored ship.
    M.chest_crate((-3.78, 10.7, 0.75), (0.95, 0.85, 0.85), 0, (190, 156, 108))
    M.box((-3.8, 10.8, 0.37), (1.2, 1.0, 0.75), post)
    M.soft(M.box((-5.0, 10.2, 1.1), (1.9, 0.9, 2.3), Q.wood((64, 46, 32), "m_dark_case", "z", (0.3, "x"), 0.35)), 0.03)


# kind, brace, yaw, her middle and length in the picture in the first and the last frame, whether she flies pennants
SHIPS = {"a": ("brig", 46, 196, (672, 300), (548, 385), False), "b": ("corvette", -64, 198, (640, 395), (505, 500), True), "c": ("frigate", 46, 194, (682, 415), (548, 550), True),
         "d": ("fluyt", 32, 197, (705, 390), (575, 510), False), "e": ("galleon", -62, 192, (720, 470), (590, 640), False)}
LENGTH = {"brig": 8.6, "corvette": 9.4, "frigate": 9.4, "fluyt": 9.6, "galleon": 10.4}


# The ships' sides as the original's five are painted: (the share of the rail's height a band starts at, its colour).
SIDES = {"brig": ((0, (30, 27, 24)), (0.2, (50, 43, 36)), (0.62, (34, 30, 27)), (0.86, (150, 138, 112)), (0.93, (48, 40, 34))),
         "corvette": ((0, (52, 40, 26)), (0.14, (132, 104, 52)), (0.36, (92, 70, 38)), (0.42, (158, 126, 62)), (0.68, (52, 40, 30)), (0.73, (66, 50, 112)), (0.92, (96, 78, 60))),
         "frigate": ((0, (158, 150, 132)), (0.2, (50, 44, 38)), (0.5, (212, 208, 196)), (0.64, (54, 47, 40)), (0.92, (84, 72, 58)))}


def browned(o):
    """The fluyt's painted side in the original's dark brown, her gilt left to her."""
    for m in o.data.materials:
        n = m.node_tree
        tone = next((q for q in n.nodes if q.type == "HUE_SAT"), None)
        if not tone:
            continue
        paint = tone.inputs["Color"].links[0].from_socket
        parts = n.nodes.new("ShaderNodeSeparateColor")
        parts.mode = "HSV"
        n.links.new(paint, parts.inputs[0])

        def span(value, a, b, to0=0.0, to1=1.0):
            q = n.nodes.new("ShaderNodeMapRange")
            for k, v in enumerate((a, b, to0, to1)):
                q.inputs[k + 1].default_value = v
            n.links.new(value, q.inputs[0])
            return q.outputs[0]

        def times(a, b):
            q = n.nodes.new("ShaderNodeMath")
            q.operation = "MULTIPLY"
            n.links.new(a, q.inputs[0])
            n.links.new(b, q.inputs[1])
            return q.outputs[0]

        def mixed(k, a, b):
            q = n.nodes.new("ShaderNodeMix")
            q.data_type = "RGBA"
            n.links.new(k, q.inputs[0])
            for v, socket in ((a, q.inputs[6]), (b, q.inputs[7])):
                if isinstance(v, tuple):
                    socket.default_value = (*S.lin(*v), 1)
                else:
                    n.links.new(v, socket)
            return q.outputs[2]
        # Gilt is yellow, full and light; the dark patches of the paint hardly show in the brown.
        gilt = times(times(span(parts.outputs[0], 0.055, 0.085), span(parts.outputs[1], 0.45, 0.6)), span(parts.outputs[2], 0.18, 0.32))
        n.links.new(mixed(gilt, mixed(span(parts.outputs[2], 0.0, 0.25), (84, 57, 40), (98, 66, 45)), paint), tone.inputs["Color"])


def arrival(which, frames=76):
    def build():
        cam = M.view((0, 0, EYE), 35, HORIZON)
        kind, brace, yaw, (c0, l0), (c1, l1), flags = SHIPS[which]
        if which == "b":
            O.sky(M.SKY, cam, M.SKY_HORIZON, 0.8, 0.02, haze=(196, 214, 240), haze_height=0.1, haze_most=0.8, light=0.9)
            sea = Water(cam, QUAY_WATER, 0.6, deep=(24, 62, 120), body=(70, 124, 184), haze=(196, 214, 238), haze_from=9, haze_reach=60, haze_most=0.9)
        else:
            O.drawn(cam, ((116, 150, 220), (92, 116, 186)), (178, 204, 244), low=(150, 172, 206), high=(84, 116, 176), light=0.85, lean=0.24, much=1.0, haze=(150, 178, 226), haze_most=0.5, seed=2.0, reach=(0.43, 0.66), fine=11.0, grain=0.36)
            sea = Water(cam, QUAY_WATER, 0.6, deep=(6, 28, 52), body=(20, 66, 92), haze=(48, 92, 106), haze_from=14, haze_reach=90, haze_most=0.6, crest=(82, 122, 142))
            far_town(cam)
        M.sun(138, 38, 3.5, (255, 236, 206), 1.5)
        quayside(cam)
        moored()
        D = 42.0
        size = l0 * D / 933 / LENGTH[kind] / math.cos(math.radians(yaw - 180)) * 1.02
        tops = {"corvette": ((2.3, 0, 7.9), (-0.5, 0, 8.7), (-3.05, 0, 7.1)), "frigate": ((2.25, 0, 8.6), (-0.6, 0, 9.4), (-3.2, 0, 7.6))}.get(kind, ())
        if kind in SIDES:
            V.timber("m_hull_" + kind, SIDES[kind])
        ship = Vessel(kind, brace, 60 + ord(which), 1.1, sails=(224, 211, 184), worn=1.2, light=0.3, flag=[(p, 1.1) for p in tops] if flags else None)
        for o in ship.parts:
            if kind == "fluyt":
                browned(o)
            if o.name.startswith("flag"):
                o.data.materials[0] = Q.simple((214, 192, 142), 0.85, name="m_pennant_6")
        x0, x1 = (c0 - 480) / 933 * D, (c1 - 480) / 933 * (D * l0 / l1 * 1.05) + WAY[-1][1][0]
        y1 = D * l0 / l1 * 1.05 + WAY[-1][1][1]
        moving = Moving()
        look = lambda cloth, **more: {"skin": SKIN, "cloth": cloth, **more}  # noqa: E731
        green, dark, straw, vest = (112, 158, 32), (36, 34, 40), (188, 146, 84), (188, 178, 34)

        def animate(f, t):
            x, y = path(WAY, f)
            cam.location = (x, y, EYE)
            k = f / 75
            at = Vector((x0 + (x1 - x0) * k, D + (y1 - D) * k, QUAY_WATER + 0.05 * math.sin(1.1 * t)))
            grown = size * (1 + 0.05 * k)
            ship.to(at, yaw, 1.6 * math.sin(0.9 * t + 1), 0.7 * math.sin(1.2 * t), grown)
            sea.at(t, [O.wake(at, yaw, 8.6 * grown, 2.4 * grown, 0.8)])
            with moving:
                B.stand(B.man(B.Pose(lean=4, twist=6 * shake(t, 1, 0.5), head=(6, 24 * shake(t, 2, 0.3), 0), hands=((-0.33, -0.12, 1.16), (0.32, -0.2, 1.1)), feet=((-0.14, 0.05, 0), (0.15, -0.06, 0))), look(green), None, fine=0.013, seed=31, bulk=1.1), (-1.68, 12.75, 0), 168, 1.8)
                gx, gy = path([(0, (-0.46, 12.25)), (30, (-1.4, 12.1)), (60, (-2.0, 11.2)), (75, (-2.45, 10.7))], f)
                B.stand(B.man(B.walk(0.62 * t, 0.36, head=(4, -10, 0)), look(dark, shirt=vest), "vest", fine=0.013, seed=32), (gx, gy, 0), -28, 1.78)
                B.stand(B.man(B.Pose(lean=1 + shake(t, 4, 0.6), head=(0, 20 * shake(t, 5, 0.35), 0), hands=((-0.2, -0.2, 1.1), (0.2, -0.22, 1.06))), look(dark, shirt=vest), "vest", fine=0.013, seed=33), (3.74, 15.75, 0), 176, 1.76)
                # The two with the chest between them.
                lift = 0.05 * smooth(0.5 + 0.5 * math.sin(1.7 * t))
                M.chest_crate((2.02, 15.85, 0.78 + lift), (0.62, 0.5, 0.46), 4, (120, 88, 60))
                for s, turn, seed in ((-1, 90, 34), (1, -90, 35)):
                    B.stand(B.man(B.Pose(pelvis=(0, 0.06, 0.86), lean=26, head=(-8, 10 * s, 0), hands=((-0.22, -0.52, 0.86 + lift), (0.22, -0.52, 0.86 + lift)), feet=((-0.16, 0.1, 0), (0.16, -0.12, 0)), grip=(True, True)), look(straw, belt=(60, 40, 34)), None, fine=0.013, seed=seed, bulk=1.08),
                            (2.02 + s * 0.78, 15.85, 0), turn, 1.8)
        return animate
    return build


# --- The pirates' flag ----------------------------------------------------------------------------------------

FLAG = os.path.join(K.ROOT, "tools/comfyui/films_ny/out/flags/tex/sanim5.png")


def pirate_cloth():
    """The pirates' flag as cloth: the design that flags/designs.py draws, on "flag" of the mesh."""
    n = S.Net("m_pirate_flag", 0.85, 0.1)
    at = n.colour_of("flag")
    t = n.node("TexImage", at)
    t.image, t.extension = bpy.data.images.load(FLAG), "EXTEND"
    weave = n.noise(at, 1.0, 4, 0.6, (26.0, 14.0, 1.0))
    c = n.times(t.outputs[0], n.span(weave, 0.3, 0.7, 0.72, 1.08))
    n.b.inputs["Subsurface Weight"].default_value = 0.0
    return n.done(n.mix(0.06, c, S.lin(96, 90, 80)))


def waving(hoist, fly, t, material, cols=60, rows=30):
    """A flag at t seconds: hoist its (upper, lower) corner at the mast, fly how it stretches from there; the wave runs
    out along it and grows."""
    (a, b), fly = (Vector(v) for v in hoist), Vector(fly)
    out = fly.cross(b - a).normalized()
    points, uv = [], []
    for j in range(rows + 1):
        v = j / rows
        for i in range(cols + 1):
            u = i / cols
            w = 0.24 * u ** 0.7 * math.sin(7.4 * u - 5.2 * t + 1.1 * v) + 0.11 * u * math.sin(15.0 * u - 9.0 * t + 2.6 * v + 1) + 0.07 * u * math.sin(4.0 * v + 3.1 * t)
            drop = 0.08 * u * math.sin(9 * u - 6.1 * t + 2) + 0.03 * u * math.sin(23 * u - 9 * t) - 0.06 * u * u
            points.append(a.lerp(b, v) + fly * (u * (1 - 0.03 * math.sin(3 * t + 2 * v))) + out * w + Vector((0, 0, drop)))
            uv.append((0.5 + 0.84 * (u - 0.5), 0.5 - 0.86 * (v - 0.5), 0))
    n = cols + 1
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(rows) for i in range(cols)]
    return M.put(points, faces, material, "flag", smooth=True, points={"flag": uv})


def crows_nest(c, r, wood, dark):
    """A round top on its mast: two rims, splayed posts, a lower gallery of turned bars, its floor."""
    ring = lambda q, z, thick: p.tube("wood", [(c[0] + q * math.cos(TAU * k / 48), c[1] + q * math.sin(TAU * k / 48), c[2] + z) for k in range(49)], thick, 8)  # noqa: E731
    p = V.Parts()
    ring(r, 0.0, 0.066 * r)
    ring(0.97 * r, -0.17 * r, 0.05 * r)
    ring(0.68 * r, -0.62 * r, 0.05 * r)
    ring(0.66 * r, -0.92 * r, 0.06 * r)
    for k in range(20):
        a = TAU * k / 20
        at = lambda q, z: (c[0] + q * r * math.cos(a), c[1] + q * r * math.sin(a), c[2] + z * r)  # noqa: E731
        p.tube("wood", [at(1.0, 0.0), at(0.97, -0.2), at(0.8, -0.48), at(0.68, -0.62)], 0.032 * r, 6)
    for k in range(34):
        a = TAU * k / 34
        p.tube("wood", [(c[0] + 0.67 * r * math.cos(a), c[1] + 0.67 * r * math.sin(a), c[2] - z * r) for z in (0.62, 0.7, 0.77, 0.84, 0.92)], [0.016 * r, 0.032 * r, 0.02 * r, 0.034 * r, 0.018 * r], 6)
    p.done({"wood": wood}, Matrix.Translation((0, 0, 0)), {})
    M.turned([(0.0, -0.9 * r), (0.66 * r, -0.9 * r), (0.7 * r, -0.94 * r), (0.66 * r, -1.03 * r), (0.2 * r, -1.12 * r), (0.0, -1.12 * r)], dark, 40, "floor").location = c


def hanging(a, b, long, belly, material, seams=16, cols=48, rows=40, seed=1, foot=1.0):
    """A square sail under a yard from a to b, `long` deep, belly the way it is blown. `seams` cloths wide."""
    a, b, belly = Vector(a), Vector(b), Vector(belly)
    points, own = [], []
    f = F.noise(np.array([[i / cols * 5.0, j / rows * 2.0, seed * 1.7] for j in range(rows + 1) for i in range(cols + 1)]), 31, 3) - 0.5
    for j in range(rows + 1):
        v = j / rows
        for i in range(cols + 1):
            u = i / cols
            wide = 1 + (foot - 1) * v
            q = a.lerp(b, 0.5 + (u - 0.5) * wide)
            deep = math.sin(math.pi * min(1.0, 0.06 + 0.94 * u)) ** 0.7 * math.sin(math.pi * min(1.0, 0.8 * v)) + 0.3 * math.sin(math.pi * v)
            points.append(q + Vector((0, 0, -long * v)) + belly * (deep + 0.16 * f[j * (cols + 1) + i] * (0.3 + v)))
            own.append((u * seams, v * long, f[j * (cols + 1) + i]))
    n = cols + 1
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(rows) for i in range(cols)]
    return M.put(points, faces, material, "sail", smooth=True, points={"cloths": own})


def old_canvas(colour, name, light=0.0):
    """Tanned sailcloth in its cloths: every one its own shade, seams between, streaks of weather down them."""
    n = S.Net(name, 0.92, 0.05)
    x, z, _ = n.node("SeparateXYZ", n.colour_of("cloths")).outputs[:3]
    which = n.t.nodes.new("ShaderNodeTexWhiteNoise")
    which.noise_dimensions = "1D"
    n.put(which.inputs["W"], n.math("FLOOR", x))
    seam = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", x), 0.5))
    run = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 2.2), n.math("MULTIPLY", z, 0.35), 0.0).outputs[0], 1.0, 6, 0.7)
    blot = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 0.4), n.math("MULTIPLY", z, 0.7), 4.0).outputs[0], 1.0, 4, 0.6)
    c = n.times(S.lin(*colour), n.span(which.outputs["Value"], 0.0, 1.0, 0.8, 1.14))
    c = n.times(n.times(c, n.span(run, 0.3, 0.7, 0.66, 1.25)), n.span(blot, 0.3, 0.7, 0.8, 1.14))
    c = n.times(c, n.span(seam, 0.44, 0.49, 1.0, 0.5))
    n.bump(n.math("ADD", run, n.math("MULTIPLY", n.span(seam, 0.42, 0.5, 0.0, 1.0), -1.0)), 0.5, 0.02)
    if light:
        n.b.inputs["Emission Color"].default_value = (*S.lin(*colour), 1)
        n.b.inputs["Emission Strength"].default_value = light
    return n.done(c)


# The camera's way round the top, worked out from where its rim, the mast's ends, the yards and the block on the stay are
# seen in eight of the original's frames: place, bearing, how far up it looks; a unit is the top's half breadth.
ALOFT = [(0, (0.0, -10.5, -7.42, -6.1, 34.6)), (30, (-1.05, -9.93, -6.8, -13.0, 34.7)), (60, (-2.05, -9.44, -6.2, -19.7, 34.3)), (90, (-3.06, -8.67, -5.46, -27.6, 33.7)),
         (120, (-4.07, -8.03, -4.77, -35.6, 32.3)), (150, (-4.99, -7.33, -4.11, -43.1, 30.8)), (170, (-5.54, -6.88, -3.62, -47.6, 29.6)), (180, (-5.85, -6.64, -3.38, -50.2, 28.9))]


def escra08():
    cam = M.view((0, -10.5, -7.42), 35, 0.5)
    cam.rotation_euler.x = math.pi / 2 + math.radians(30)
    O.drawn(cam, ((70, 116, 208), (34, 74, 176)), (158, 184, 234), low=(120, 150, 200), high=(70, 104, 176), light=0.75, haze_most=0.0, seed=5.0, reach=(0.42, 0.68), fine=9.0, grain=0.34, lean=0.2)
    M.sun(152, 46, 3.6, (255, 240, 214), 1.2)
    wood, black = Q.wood((132, 112, 82), "m_aloft", "z", vary=0.4), Q.wood((44, 36, 32), "m_aloft_yard", "z", vary=0.4)
    rim, under = Q.wood((122, 100, 72), "m_aloft_rim", "x", vary=0.4), Q.wood((40, 32, 27), "m_aloft_floor", "x", (0.18, "y"), 0.4)
    p = V.Parts()
    p.tube("wood", [(0, 0, -12), (0, 0, -1.0), (0, 0, 1.0), (0, 0, 4.59)], [0.22, 0.17, 0.14, 0.075], 20)
    p.tube("wood", [(0, 0, 4.55), (0, 0, 4.62)], 0.09, 12)
    p.done({"wood": wood}, Matrix.Identity(4), {})
    crows_nest((0, 0, 0), 1.0, rim, under)
    way = Vector((0.607, 0.794, 0))
    low, high = Vector((-1.75, -3.29, -2.04)), Vector((-1.01, -1.61, 2.22))
    p = V.Parts()
    p.tube("wood", [low, low + way * 1.2, low + way * 4.0, low + way * 7.6, low + way * 8.4], [0.115, 0.13, 0.16, 0.12, 0.09], 14)
    p.tube("wood", [high, high + way * 1.0, high + way * 2.2, high + way * 3.6], [0.075, 0.085, 0.09, 0.06], 12)
    p.done({"wood": black}, Matrix.Identity(4), {})
    # The yards' sawn ends are paler.
    for q, r in ((low, 0.118), (high, 0.078)):
        o = M.turned([(0, 0), (r, 0), (r, 0.03), (0, 0.03)], Q.simple((158, 128, 90), 0.85, name="m_sawn"), 18, "end")
        o.matrix_world = Matrix.Translation(q - way * 0.02) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4()
    hanging(low + way * 0.62 + Vector((0.09, -0.07, 0.03)), low + way * 7.9 + Vector((0.09, -0.07, 0.03)), 9.0, (0.62, -0.47, 0), old_canvas((132, 114, 86), "m_tanned", 0.06), seams=13, foot=1.08)
    p = V.Parts()
    block = Vector((3.42, -2.71, 0.44))
    for a, b, r in (((0, 0, 2.4), (-8.35, 5.6, -8.75), 0.018), ((0, 0, 2.2), tuple(block), 0.018), (tuple(block), tuple(block + Vector((2.58, -1.26, -0.88)) * 3), 0.018), (tuple(block), (0, 0, -2.1), 0.016),
                    ((0, 0, -2.25), (11.0, -9.8, -1.6), 0.018), ((0.05, 0, 2.3), tuple(high + way * 0.2), 0.012), ((0.05, 0, 2.9), tuple(high + way * 3.4), 0.012)):
        p.tube("rope", [a, b], r, 6)
    for k in range(6):
        a = TAU * (k + 0.5) / 6
        p.tube("faint", [(0.1 * math.cos(a), 0.1 * math.sin(a), 2.3), (0.93 * math.cos(a), 0.93 * math.sin(a), 0.0)], 0.011, 5)
    p.tube("pin", [block - Vector((0.07, -0.05, 0)), block, block + Vector((0.07, -0.05, 0))], [0.03, 0.065, 0.03], 9)
    p.done({"rope": Q.simple((40, 34, 32), 0.9, name="m_stay"), "faint": Q.simple((58, 62, 84), 0.9, name="m_shroud_far"), "pin": Q.simple((188, 156, 104), 0.7, name="m_block")}, Matrix.Identity(4), {})
    cloth = pirate_cloth()
    moving = Moving()

    def animate(f, t):
        x, y, z, turn, up = path(ALOFT, f)
        cam.location = (x, y, z)
        cam.rotation_euler = (math.pi / 2 + math.radians(up), 0, math.radians(turn))
        with moving:
            # It is hoisted as we come round.
            z, up = path([(0, (2.17, 0.30)), (30, (2.15, 0.22)), (60, (2.75, 0.10)), (90, (3.37, 0.0)), (120, (3.88, -0.1)), (150, (3.92, -0.2)), (180, (3.92, -0.3))], f)
            waving(((0.2, -0.16, z), (0.32, -0.08, z - 1.48)), (2.62, -1.5, up + 0.12 * math.sin(0.9 * t)), t, cloth)
            B.stand(B.man(B.Pose(lean=3, head=(2, 30 * shake(t, 8, 0.35), 0), hands=((-0.3, -0.16, 1.2), (0.12, -0.34, 1.62)), grip=(False, True)), {"skin": SKIN, "cloth": (60, 50, 44), "shirt": (204, 190, 30)}, "vest", fine=0.012, seed=81),
                    (-0.4, -0.12, -0.92), 62, 1.62)
    return animate


# --- The pirate fight ----------------------------------------------------------------------------------------

def pirate_sails():
    """Her sails in the ship's own space: the foremast's black, stained and with a pale band across, the others white."""
    n = S.Net("m_pirate_sails", 0.92, 0.05)
    pos = n.node("TexCoord").outputs["Object"]
    x, y, z = n.node("SeparateXYZ", pos).outputs[:3]
    run = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 3.0), n.math("MULTIPLY", y, 3.0), n.math("MULTIPLY", z, 0.4)).outputs[0], 1.0, 6, 0.7)
    blot = n.noise(pos, 0.7, 5, 0.65)
    seam = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", n.math("ADD", x, y), 2.4)), 0.5))
    black = n.times(S.lin(48, 43, 46), n.span(run, 0.3, 0.7, 0.5, 1.6))
    rust = n.math("MULTIPLY", n.span(run, 0.5, 0.66, 0.0, 0.6), n.span(n.math("ADD", z, n.math("MULTIPLY", blot, 2.0)), 3.4, 4.8, 0.0, 1.0))
    black = n.mix(rust, black, S.lin(82, 62, 50))
    band = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("SUBTRACT", z, n.math("MULTIPLY", y, 0.42)), n.math("ADD", 4.0, n.math("MULTIPLY", blot, 0.3))))
    black = n.mix(n.span(band, 0.24, 0.32, 1.0, 0.0), black, n.times(S.lin(214, 204, 186), n.span(run, 0.3, 0.7, 0.8, 1.1)))
    white = n.times(S.lin(228, 218, 200), n.span(run, 0.3, 0.7, 0.72, 1.12))
    c = n.mix(n.span(x, 0.5, 0.62, 0.0, 1.0), white, black)
    c = n.times(c, n.span(seam, 0.44, 0.49, 1.0, 0.66))
    n.bump(run, 0.4, 0.03)
    n.put(n.b.inputs["Emission Color"], c)
    n.b.inputs["Emission Strength"].default_value = 0.10
    return n.done(c)


def small_craft(r, brace):
    """What is seen of our own side's little ship: her mast, its shrouds, the bowsprit and its stays."""
    r.tube("spar", [(3.0, 0, 1.0), (5.0, 0, 1.85), (6.95, 0, 2.72)], [0.12, 0.1, 0.06], 12)
    at = r.mast((-1.5, 0, 0.6), (-1.7, 0, 13.0), 0.16)
    r.top(at(8.0), 0.45)
    for s in (1, -1):
        r.shrouds([(-0.7 - 0.3 * k, 1.12 * s, 1.0) for k in range(6)], at(7.9), 26, 0.014)
    for z, x in ((7.9, 5.0), (10.4, 6.7), (12.6, 6.9)):
        r.rope(at(z), (x, 0, 1.85 + 0.44 * (x - 5.0)), 0.014)


def escra09():
    eye = 0.5
    cam = M.view((0, 0, eye), 35, 482 / 576)
    O.drawn(cam, ((150, 176, 226), (118, 134, 186)), (172, 200, 242), low=(150, 160, 184), high=(96, 112, 160), light=0.7, lean=0.55, haze=(160, 190, 236), haze_most=0.55, haze_height=0.2, seed=9.0, reach=(0.44, 0.66), fine=9.0, grain=0.34)
    M.sun(228, 34, 4.2, (255, 240, 214), 1.0)
    sea = Water(cam, 0.0, 2.4, deep=(16, 18, 32), body=(30, 34, 54), haze=(58, 64, 92), haze_from=30, haze_reach=260, haze_most=0.6, crest=(92, 104, 134), tiles=[O.Tile(30.0, 2.6, 80, 0.045, 1), O.Tile(11.3, 0.8, 100, 0.02, 2)])
    left = Vessel("frigate", 8, 91, 1.0, sails=(255, 246, 224), worn=0.55, light=0.4)
    right = Vessel("frigate", -8, 92, 1.0, sails=(176, 168, 154), worn=1.2, light=0.16)
    pirate = Vessel("galleon", -46, 93, 0.9, cloth=pirate_sails(), tint=(0.66, 0.54, 0.46), sat=0.6, val=0.75)
    V.ship("brig", (-2.67, 6.24, 0.0), 72, 0, seed=94, scale=0.62, rig=small_craft)
    # What lies about on our own deck: a gun's barrel, two cases.
    gun = M.turned([(0.0, 0.0), (0.09, 0.02), (0.14, 0.05), (0.15, 0.1), (0.13, 0.16), (0.12, 0.7), (0.14, 0.72), (0.11, 0.76), (0.09, 1.7), (0.12, 1.76), (0.115, 1.86), (0.07, 1.9), (0.0, 1.9)], Q.metal((196, 162, 104), 0.45, "m_brass_gun", 0.3), 28, "gun")
    a, b = Vector((-1.86, 8.1, 0.33)), Vector((-0.7, 5.9, 0.12))
    gun.matrix_world = K.between(a, b, 1.9)
    M.chest_crate((-0.5, 4.75, -0.42), (0.88, 0.5, 0.62), 6, (190, 150, 100))
    M.chest_crate((0.93, 4.7, -0.28), (0.78, 0.5, 0.62), -5, (200, 162, 112))
    nearer = [(0, 30.0), (20, 26.8), (40, 23.6), (60, 20.8), (75, 18.5), (95, 15.6), (120, 12.0), (150, 8.1), (165, 5.9), (180, 3.7)]

    def animate(f, t):
        gone = 30.0 - path(nearer, f)
        cam.location = (0, gone * 0.62, eye + 0.02 * math.sin(0.9 * t))
        own = gone * 0.38
        wakes = []
        for ship, x, q in ((left, -4.98, 0.0), (right, 4.02, 2.0)):
            at = Vector((x, 30.0 - own, 0.03 * math.sin(1.1 * t + q)))
            ship.to(at, 270, 1.5 * math.sin(0.8 * t + q), 1.0 * math.sin(1.1 * t + q))
            wakes.append(O.wake(at, 270, 8.6, 2.4, 0.9))
        x, d = path([(0, (6.8, 13.6)), (20, (7.1, 13.4)), (40, (7.4, 13.1)), (60, (8.3, 12.8)), (75, (9.2, 12.6)), (95, (10.6, 12.4)), (120, (12.6, 12.0)), (180, (17.6, 11.4))], f)
        at = Vector((x, cam.location.y + d, 0.02 * math.sin(t)))
        pirate.to(at, 216, 1.2 * math.sin(0.7 * t + 1), 0.7 * math.sin(t), 1.15)
        wakes.append(O.wake(at, 216, 9.4, 2.8, 0.9))
        sea.at(t, wakes)
    return animate


# --- The empty deck ------------------------------------------------------------------------------------------

def ships_boat(place, long, beam, deep, material, inside):
    """An open boat: pointed at +x, a flat stern at the other end; its keel at z 0."""
    def side(k, share):
        full = math.sin(math.pi / 2 * min(1.0, 1.5 * (1 - k) + 0.02)) ** 0.6 * (0.62 + 0.38 * min(1.0, k / 0.4))
        up = deep * (share * (1 + 0.28 * max(0.0, k - 0.5) ** 1.5 * 2 + 0.1 * max(0.0, 0.3 - k)) + 0.12 * max(0.0, k - 0.8) * (1 - share) * 5)
        return Vector((long * (k - 0.5) + 0.1 * long * share * max(0.0, k - 0.8) * 5 * 0.4, beam / 2 * full * math.sin(math.pi / 2 * min(1.0, 0.97 * share + 0.03)) ** 0.85, up))
    p = V.Parts()
    n, m = 30, 10
    for s in (1, -1):
        rows = [[side(i / n, j / m) for j in range(m + 1)] for i in range(n + 1)]
        p.add("wood", [(q.x, s * q.y, q.z) for row in rows for q in row], [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)])
        for share, thick in ((1.0, 0.022 * long), (0.72, 0.009 * long), (0.44, 0.007 * long)):
            p.tube("wood", [(q.x, s * (q.y + 0.004 * long), q.z) for q in (side(k, share) for k in np.linspace(0, 1, 26))], thick, 6)
    ring = [side(0, j / m) for j in range(m + 1)]
    p.add("wood", [(q.x, q.y, q.z) for q in ring] + [(q.x, -q.y, q.z) for q in ring], [(j, j + 1, m + 2 + j, m + 1 + j) for j in range(m)])
    for k in (0.12, 0.42, 0.66):
        q = side(k, 0.8)
        p.box("in", (q.x, 0, q.z), (0.07 * long, 2 * q.y, 0.03 * deep))
    for o in p.done({"wood": material, "in": inside}, Matrix.Identity(4), {}):
        for q in o.data.polygons:
            q.use_smooth = True
        o.modifiers.new("thick", "SOLIDIFY").thickness = 0.012 * long
        o.matrix_world = place


def lantern(at, r, lit=1.0):
    """A ship's lantern, its ring at `at`: a pointed roof, bars, amber panes with the flame behind."""
    iron, glass = Q.metal((62, 64, 72), 0.55, "m_lantern_iron", 0.4), Q.simple((232, 146, 34), 0.3, 0.4, "m_lantern_glass_%d" % int(10 * lit), 0.4, 9.0, 0.0, 1.0, 1.1 * lit)
    parts = [M.turned([(0.0, -0.3 * r), (0.12 * r, -0.4 * r), (0.2 * r, -0.62 * r), (0.5 * r, -1.2 * r), (1.2 * r, -1.75 * r), (1.2 * r, -1.85 * r), (0.85 * r, -1.9 * r)], iron, 8, "roof", False),
             M.turned([(0.78 * r, -1.9 * r), (0.9 * r, -2.6 * r), (0.72 * r, -3.4 * r)], glass, 8, "panes", False),
             M.turned([(0.75 * r, -3.35 * r), (0.95 * r, -3.42 * r), (0.95 * r, -3.6 * r), (0.4 * r, -3.72 * r), (0.0, -3.72 * r)], iron, 8, "foot", False)]
    p = V.Parts()
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        p.tube("iron", [(q * r * math.cos(a), q * r * math.sin(a), z * r) for q, z in ((0.84, -1.88), (0.97, -2.6), (0.8, -3.4))], 0.06 * r, 5)
    p.tube("iron", [(0.16 * r * math.cos(TAU * k / 12), 0, -0.16 * r + 0.16 * r * math.sin(TAU * k / 12)) for k in range(13)], 0.04 * r, 5)
    parts += p.done({"iron": iron}, Matrix.Identity(4), {})
    return parts


def steering_wheel(r, wood, iron, spokes, rims):
    """What is left of a steering wheel, facing -y about the origin, r its rim's radius: spokes are (angle, how much of it
    is there), rims the pieces of the rim, from one angle to another."""
    p = V.Parts()
    ring = lambda a0, a1, q, y: [(k * r * math.cos(a), yy * r, k * r * math.sin(a)) for a in np.radians(np.linspace(a0, a1, 14)) for k, yy in zip(q, y)]  # noqa: E731
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(13)]
    for a0, a1 in rims:
        for q, y in (((0.93, 1.05), (-0.045, -0.045)), ((0.93, 1.05), (0.045, 0.045)), ((0.93, 0.93), (-0.045, 0.045)), ((1.05, 1.05), (-0.045, 0.045))):
            p.add("wood", ring(a0, a1, q, y), faces)
        for a in np.radians((a0, a1)):
            p.add("wood", [(q * r * math.cos(a), y * r, q * r * math.sin(a)) for q in (0.93, 1.05) for y in (-0.045, 0.045)], [(0, 1, 3, 2)])
    prof = ((0.1, 0.034), (0.2, 0.04), (0.28, 0.024), (0.42, 0.036), (0.56, 0.024), (0.72, 0.036), (0.86, 0.028), (1.06, 0.028), (1.1, 0.04), (1.14, 0.024), (1.2, 0.036), (1.28, 0.052), (1.35, 0.046), (1.38, 0.01))
    for a, there in spokes:
        a = math.radians(a)
        left = [(q, t) for q, t in prof if q <= 1.38 * there + 1e-6]
        p.tube("wood", [(q * r * math.cos(a), 0, q * r * math.sin(a)) for q, _ in left], [t * r for _, t in left], 9)
    objs = p.done({"wood": wood}, Matrix.Identity(4), {})
    hub = M.turned([(0.0, -0.12 * r), (0.08 * r, -0.11 * r), (0.18 * r, -0.07 * r), (0.21 * r, 0.0), (0.18 * r, 0.07 * r), (0.0, 0.09 * r)], wood, 28, "hub")
    nut = M.turned([(0.0, -0.17 * r), (0.04 * r, -0.16 * r), (0.055 * r, -0.11 * r), (0.0, -0.1 * r)], iron, 16, "nut")
    for o in (hub, nut):
        o.data.transform(Matrix.Rotation(-math.pi / 2, 4, "X"))
    return [*objs, hub, nut]


def escra10():
    # The eye is the origin; the original's horizon lies at 495 of 576.
    cam = M.view((0, 0, 0), 35, 495 / 576)
    at = lambda px, py, d: Vector(((px - 480) / 933 * d, d, (495 - py) / 933 * d))  # noqa: E731
    O.drawn(cam, ((84, 126, 208), (32, 62, 154)), (164, 190, 238), low=(110, 138, 186), high=(56, 88, 156), light=0.5, haze=(156, 196, 246), haze_most=0.8, haze_height=0.16, seed=10.0, reach=(0.44, 0.7), fine=9.0, grain=0.34, lean=-0.3)
    M.sun(208, 36, 4.8, (255, 234, 200), 1.0)
    rnd = random.Random(10)
    mast, dark = Q.wood((124, 97, 65), "m_deck_mast", "z", vary=0.45, wear=0.5), Q.wood((50, 39, 29), "m_deck_dark", "z", vary=0.45, wear=0.6)
    old, hemp, black = Q.wood((92, 71, 48), "m_deck_rail", "z", vary=0.45, wear=0.6), Q.simple((82, 65, 44), 0.95, name="m_deck_hemp", vary=0.4, scale=30.0, bump=0.5), Q.simple((34, 28, 25), 0.85, name="m_deck_tar", vary=0.3)
    # The mainmast: built of staves, its fishes, wooldings and cleats; what stands before it.
    c, thick = at(484, 495, 9.5), 0.62
    p = V.Parts()
    p.tube("mast", [c + Vector((0, 0, z)) for z in (-3, 0, 3, 8)], [thick * 1.02, thick, thick * 0.97, thick * 0.93], 28)
    for k in range(9):
        a = math.radians(180 + 20 * k)
        p.tube("mast" if k % 2 else "dark", [c + Vector((math.cos(a) * thick * 0.97, math.sin(a) * thick * 0.97, z)) for z in (-3, 8)], 0.055 if k % 2 else 0.03, 8)
    for y0, y1, q in ((250, 262, 1.09), (270, 279, 1.07), (286, 295, 1.07), (302, 311, 1.08)):
        p.tube("tar", [c + Vector((0, 0, (495 - y) / 933 * 9.5)) for y in (y1, y0)], thick * q, 28)
    for z in np.linspace(3.12, 3.72, 6):
        p.tube("hemp", [c + Vector((0, 0, z - 0.045)), c + Vector((0, 0, z + 0.045))], thick * 1.05, 28)
        p.tube("dark", [c + Vector((-0.5, -thick * 0.9, z)), c + Vector((0.86, -thick * 0.62, z + rnd.uniform(-0.02, 0.02)))], 0.045, 6)
    for px in (432, 498, 512, 524, 537, 549):
        q = at(px, 495, 8.55)
        p.tube("tar" if px % 3 else "hemp", [q + Vector((0, 0, -2)), q + Vector((0.02, 0, 7))], 0.022, 6)
    p.done({"mast": mast, "dark": dark, "tar": black, "hemp": hemp}, Matrix.Identity(4), {})
    for (px, d), w in (((424, 7.4), 0.27), ((402, 5.3), 0.09)):
        q = at(px, 495, d)
        M.bar(q + Vector((0, 0, -3)), q + Vector((0, 0, 7)), w, dark)
    # The mast on the left with its rings, and a stay beside it.
    c = at(150, 495, 7.3)
    p = V.Parts()
    p.tube("mast", [c + Vector((0, 0, z)) for z in (-3, 0, 3, 8)], [0.325, 0.315, 0.305, 0.3], 26)
    for y in (150, 160, 170, 178):
        z = (495 - y) / 933 * 7.3
        p.tube("tar", [c + Vector((0, 0, z - 0.016)), c + Vector((0, 0, z + 0.016))], 0.322, 26)
    p.tube("tar", [at(212, 700, 7.0), at(211, -200, 7.0)], 0.024, 6)
    # The yards on either side of the mainmast, their lashings and the ropes that hang in loops under them.
    d = 9.3
    for a, b, r0, r1 in (((-60, 130), (452, 8), 0.15, 0.2), ((505, 12), (1010, 112), 0.2, 0.17)):
        a, b = at(*a, d), at(*b, d)
        p.tube("spar", [a, a.lerp(b, 0.5), b], [r0, (r0 + r1) / 2 + 0.01, r1], 20)
        for k in ((0.69, 0.705, 0.72, 0.735) if r0 > r1 else (0.3, 0.32, 0.93, 0.945, 0.96)):
            p.tube("tar", [a.lerp(b, k - 0.004), a.lerp(b, k + 0.004)], 0.225, 20)
    for line in (((600, 78), (650, 112), (720, 124), (800, 116), (856, 88)), ((880, 104), (930, 142), (990, 166)), ((190, 122), (240, 128), (300, 108), (356, 60)), ((186, 130), (236, 112), (330, 88))):
        keys = list(enumerate(line))
        p.tube("tar", [at(*path(keys, k), d - 0.3) for k in np.linspace(0, len(line) - 1, 26)], 0.024, 6)
    # Spare spars across the boats, far off.
    for a, b in (((-40, 244), (404, 290)), ((-40, 280), (404, 312)), ((-40, 322), (130, 350))):
        p.tube("spar", [at(*a, 12.0), at(*b, 12.0)], 0.085, 10)
    p.done({"mast": mast, "spar": Q.wood((128, 101, 69), "m_deck_spar", "x", vary=0.4), "tar": black}, Matrix.Identity(4), {})
    r = V.Rig(10, 1.0)
    r.shrouds([at(px, 520, 8.0) for px in (648, 684, 722, 762, 826)], at(520, -330, 8.4), 60, 0.018)
    r.shrouds([at(px, 520, 11.0) for px in (278, 302, 326, 350, 374)], at(352, -260, 11.0), 70, 0.016)
    r.shrouds([at(px, 520, 12.5) for px in (-60, -20, 20, 60)], at(90, -260, 12.5), 60, 0.016)
    for k in range(3):
        r.tube("rope", [Vector((2.28 + 0.07 * k, 4.0, 2.4)), Vector((2.98 + 0.07 * k, 4.0, 0.3))], 0.012, 6)
    for k in range(13):
        r.rope(at(196 + 14 * k, 316, 11.9), at(206 + 14 * k + rnd.uniform(-20, 20), 470, 11.9), 0.012)
    r.done({"rope": Q.simple((44, 36, 32), 0.9, name="m_deck_rope")}, Matrix.Identity(4), {})
    plank = Q.wood((112, 86, 56), "m_deck_boat", "x", (0.12, "z"), 0.35)
    ships_boat(Matrix.Translation(at(192, 492, 10.4)) @ Matrix.Rotation(math.radians(204), 4, "Z") @ Matrix.Rotation(math.radians(-5), 4, "Y"), 2.15, 1.0, 0.86, plank, dark)
    ships_boat(Matrix.Translation(at(0, 426, 12.4)) @ Matrix.Rotation(math.radians(200), 4, "Z") @ Matrix.Rotation(math.radians(-5), 4, "Y"), 2.5, 1.1, 0.9, plank, dark)
    # The deck's far side, in the dark, with what is stowed there.
    M.box((0, 10.6, -1.5), (30, 0.4, 2.98), dark)
    M.box((0, 7.0, -2.2), (30, 9, 0.1), Q.wood((60, 47, 34), "m_deck_floor", "y", (0.2, "x"), 0.4))
    for k in range(22):
        px, d = rnd.uniform(20, 1300), rnd.uniform(5.6, 9.0)
        q = at(px, 495, d)
        M.cask((q.x, q.y, -0.95 + rnd.uniform(-0.2, 0.1)), rnd.uniform(0.18, 0.3), 0.72, (66, 51, 36), 40 * k) if k % 3 else M.chest_crate((q.x, q.y, -0.9), (0.6, 0.5, rnd.uniform(0.4, 0.7)), 17 * k, (62, 48, 34))
    # The rail before us and the casks at it.
    Y.small_rail((-0.31, 3.5, -0.36), (5.2, 3.5, -0.36), 0.56, 19, old)
    M.soft(M.box((2.44, 3.5, 0.235), (5.56, 0.13, 0.05), old), 0.015)
    M.cask((0.0, 3.3, -0.74), 0.265, 0.92, (98, 76, 52), 20)
    M.cask((-0.62, 2.55, -0.44), 0.24, 0.8, (92, 71, 48), 8, (0, 90))
    lamp = lantern((0, 0, 0), 0.135)
    lamp_at = at(631, 405, 5.7)
    far_lamp = lantern((0, 0, 0), 0.17)
    far_at = at(34, 418, 9.0)
    for q in (lamp_at, far_at):
        F.firelight(q + Vector((0, -0.4, -0.45)), 5, 0.1, (255, 176, 80))
    # Its angles are those of the film's last frame.
    wheel = steering_wheel(0.565, Q.wood((82, 62, 42), "m_wheel", "x", vary=0.45, wear=0.6), Q.metal((120, 104, 76), 0.45, "m_wheel_nut", 0.3),
                           [(110, 1), (88, 1), (46, 1), (66, 0.5), (24, 0.86), (2, 0.8), (-20, 1), (-64, 1), (-108, 0.8), (-152, 1), (154, 0.8), (132, 0.72), (174, 0.86)], [(82, 136), (41, 52), (-30, -4), (-160, -96)])
    wheel_at = Vector((1.53, 2.45, -0.165))
    M.box((1.55, 2.95, -0.85), (0.3, 0.5, 1.3), dark)
    # The one who hangs over the other yard.
    corpse = {"skin": (196, 152, 104), "cloth": (30, 27, 30), "belt": (70, 60, 52), "hair": (120, 84, 44)}
    o = B.man(B.Pose(lean=150, head=(10, 0, 0), hands=((-0.16, -0.5, -0.1), (0.2, -0.5, 0.0))), {**corpse, "hat": (178, 30, 26), "cloth": (206, 196, 176)}, None, hat="kerchief", fine=0.014, seed=102)
    B.stand(o, at(-14, 132, 9.0) - Vector((0, 0, 0.95)), 20, 1.8)
    B_man = B.man(B.Pose(pelvis=(0.03, 0, 0.95), lean=-3, side=2, head=(-22, 14, 0), hands=((-0.27, -0.06, 2.06), (0.25, -0.1, 2.04)), elbows=((-1, -0.3, 0), (1, -0.3, 0)), feet=((-0.02, 0, 0.02), (0.92, -0.12, 0.93)), knees=((0, -1, 0), (0.4, -0.7, -0.7)), toes=(0, 60)),
                  corpse, None, legs="long", fine=0.01, seed=101)
    foot = at(350, 118, 8.4)
    p = V.Parts()
    p.tube("rope", [foot + Vector((0, 0, -0.12)), foot + Vector((0.02, 0, 0.5)), foot + Vector((0.05, 0.3, 1.0))], 0.018, 6)
    for k in range(4):
        p.tube("rope", [foot + Vector((0.055 * math.cos(TAU * j / 10), 0.055 * math.sin(TAU * j / 10), -0.13 + 0.022 * k)) for j in range(11)], 0.012, 5)
    p.done({"rope": hemp}, Matrix.Identity(4), {})

    def animate(f, t):
        k = smooth(f / 120) * 0.25 + 0.75 * f / 120
        cam.location = (1.3 * k, 0, 0.006 * math.sin(1.2 * t))
        cam.rotation_euler.z = math.radians(7.0 * k)
        swing = 2.2 * math.sin(1.25 * t)
        B.stand(B_man, foot, 0, 1.62, Matrix.Rotation(math.radians(180 + swing), 4, "Y") @ Matrix.Rotation(math.radians(9 * math.sin(0.5 * t)), 4, "Z"))
        for parts, q, e in ((lamp, lamp_at, 0.0), (far_lamp, far_at, 1.0)):
            for o in parts:
                o.matrix_world = Matrix.Translation(q) @ Matrix.Rotation(math.radians(5 * math.sin(1.6 * t + e)), 4, "Y")
        turn = 0.55 * (120 - f) + 2 * math.sin(0.9 * t)
        for o in wheel:
            o.matrix_world = Matrix.Translation(wheel_at) @ Matrix.Rotation(math.radians(-turn), 4, "Y")
    return animate


# --- The storm -----------------------------------------------------------------------------------------------

# How bright the sea is in the original's frames, 0 to 1: the lightning.
FLASH = {0: 0.85, 1: 0.71, 2: 0.48, 6: 0.63, 7: 0.93, 8: 0.79, 9: 0.53, 10: 0.98, 11: 0.63, 29: 0.58, 30: 0.89, 31: 0.61, 35: 0.92, 36: 0.63, 42: 0.66, 43: 0.97, 44: 0.68, 49: 1.0, 50: 0.66, 52: 0.35,
         53: 0.82, 54: 1.0, 55: 0.93, 56: 0.76, 57: 0.52, 58: 0.21, 65: 0.65, 66: 0.95, 70: 0.68, 71: 1.0, 72: 0.9, 73: 0.56, 74: 0.26}
# Its bolts: the frames, the points they run through (960 x 576), how far off they strike.
BOLTS = [((0, 2), ((536, -10), (524, 60), (496, 120), (504, 190), (486, 270)), 60), ((6, 9), ((150, -10), (164, 60), (182, 140), (200, 190), (216, 240)), 60), ((7, 9), ((356, -10), (350, 60), (330, 130), (338, 200), (344, 290)), 34),
         ((29, 30), ((340, -10), (328, 70), (338, 140), (346, 215)), 60), ((30, 30), ((330, 90), (270, 170), (236, 230), (190, 310)), 60), ((35, 35), ((370, -10), (362, 60), (354, 120), (362, 200)), 60), ((43, 43), ((200, -10), (188, 70), (184, 140)), 60),
         ((49, 49), ((246, 30), (234, 110), (208, 215)), 60), ((54, 54), ((216, -10), (232, 80), (246, 225)), 60), ((66, 66), ((548, 110), (536, 170), (540, 235)), 60), ((71, 72), ((286, 60), (316, 140), (300, 230), (282, 320)), 60),
         ((73, 73), ((250, 10), (262, 100), (246, 215)), 60)]
# How bright the clouds are: dark, then lit from behind more and more, and dark again.
CLOUDS = [(0, 0.0), (6, 0.03), (12, 0.12), (20, 0.25), (28, 0.38), (34, 0.56), (44, 0.60), (50, 0.72), (56, 0.92), (68, 1.0), (68.9, 1.0), (69, 0.0), (75, 0.03)]


def torn_sky():
    """The night's sky, standing in the picture: black until the clouds are lit from behind. Its nodes "lit" and
    "drift" say how much and how far the clouds have gone."""
    n = S.Net.__new__(S.Net)
    bpy.context.scene.world = n.m = bpy.data.worlds.new("night")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    co = n.node("TexCoord")
    x, y = n.node("SeparateXYZ", co.outputs["Window"]).outputs[:2]
    lit, drift = n.node("Value", name="lit").outputs[0], n.node("Value", name="drift").outputs[0]
    at = lambda sx, sy, q: n.node("CombineXYZ", n.math("MULTIPLY", n.math("SUBTRACT", x, drift), sx), n.math("ADD", n.math("MULTIPLY", y, sy), n.math("MULTIPLY", drift, 0.7)), n.math("ADD", q, drift)).outputs[0]  # noqa: E731
    warp = n.math("SUBTRACT", n.noise(at(2.2, 2.6, 3.0), 1.0, 4, 0.6), 0.5)
    bend = n.node("CombineXYZ", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", x, drift), 1.9), n.math("MULTIPLY", warp, 1.1)), n.math("ADD", n.math("MULTIPLY", y, 2.1), n.math("MULTIPLY", warp, 1.1)), n.math("ADD", 7.0, drift)).outputs[0]
    bulk, fine = n.noise(bend, 1.0, 6, 0.6), n.noise(at(9.0, 12.0, 1.0), 1.0, 5, 0.65)
    v = n.math("ADD", n.math("MULTIPLY", n.span(bulk, 0.3, 0.7, 0.0, 1.0), 0.8), n.math("MULTIPLY", n.math("SUBTRACT", fine, 0.5), 0.3))
    # Darker at the right's edge and low down.
    v = n.math("ADD", v, n.math("SUBTRACT", n.math("MULTIPLY", y, 0.35), n.span(x, 0.72, 1.0, 0.12, 0.5)))
    b = n.math("MULTIPLY", lit, n.math("ADD", 0.46, n.math("MULTIPLY", v, 0.95)))
    c = n.mix(n.span(b, 0.0, 0.28, 0.0, 1.0), n.times(S.lin(17, 21, 20), n.span(fine, 0.3, 0.7, 0.7, 1.3)), S.lin(50, 48, 56))
    c = n.mix(n.span(b, 0.24, 0.56, 0.0, 1.0), c, S.lin(96, 98, 94))
    c = n.mix(n.span(b, 0.56, 1.0, 0.0, 1.0), c, S.lin(196, 195, 192))
    round_ = n.node("Background", S.lin(74, 92, 100), 0.24)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], round_.outputs[0], n.node("Background", c, 1.0).outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])
    return n.t.nodes["lit"].outputs[0], n.t.nodes["drift"].outputs[0]


def shine(colour, name, strength=1.0, alpha=1.0):
    """What is only light: a bolt, or with alpha under 1 rain."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    light = n.node("Emission", (*S.lin(*colour), 1), strength).outputs[0]
    if alpha < 1:
        light = n.node("MixShader", alpha, n.node("BsdfTransparent").outputs[0], light).outputs[0]
    n.t.links.new(light, n.node("OutputMaterial").inputs["Surface"])
    return m


def unseen(o):
    """Seen by the camera only."""
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def bolt(cam, line, d, seed, material):
    """Lightning through the points of the picture, d off: a crooked thread with short branches."""
    rnd = random.Random(seed)
    pts = [Vector(q) for q in line]
    for amp in (0.17, 0.15, 0.13, 0.11):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            w = b - a
            out += [a.lerp(b, rnd.uniform(0.35, 0.65)) + Vector((-w.y, w.x)) * rnd.uniform(-amp, amp), b]
        pts = out
    strips = [(pts, 1.7)]
    for _ in range(3):
        k = rnd.randrange(len(pts) // 5, len(pts) - 4)
        way, q = Vector((rnd.choice((-1, 1)) * rnd.uniform(0.5, 1.1), 1.0)), [pts[k]]
        for _ in range(rnd.randrange(5, 12)):
            q.append(q[-1] + way * rnd.uniform(3, 9) + Vector((rnd.uniform(-5, 5), 0)))
        strips.append((q, 0.7))
    verts, faces = [], []
    for q, wide in strips:
        for i, a in enumerate(q):
            w = wide * (1.15 - 0.6 * i / len(q))
            verts += [seen(cam, a.x - w, a.y, d), seen(cam, a.x + w, a.y, d)]
            if i:
                j = len(verts) - 4
                faces.append((j, j + 1, j + 3, j + 2))
    return unseen(M.put(verts, faces, material, "bolt"))


def rain(cam, seed, material, count=2600):
    """One frame's rain, drops of all distances: steep on the left, driven aslant on the right."""
    rnd = random.Random(seed)
    verts, faces = [], []
    for _ in range(count):
        d = 4.5 * (12.0 ** rnd.random())
        px, py = rnd.uniform(-40, 1000), rnd.uniform(-40, 576)
        a = math.radians(-6 + 40 * min(1.0, max(0.0, px / 960)) ** 0.8 + rnd.gauss(0, 5))
        long, w = rnd.uniform(12, 34) * (0.7 + 1.6 / d), 0.34 + 0.5 / d
        way = Vector((math.sin(a), math.cos(a)))
        q, e = Vector((px, py)), Vector((way.y, -way.x)) * w
        i = len(verts)
        verts += [seen(cam, *(v), d) for v in (q - e * 0.4, q + e * 0.4, q + way * long + e, q + way * long - e)]
        faces.append((i, i + 1, i + 2, i + 3))
    return unseen(M.put(verts, faces, material, "rain"))


def bare_sprit(r, points, fx, heights):
    """A bowsprit with its stays and no jib set."""
    pts = [(x, 0, z) for x, z in points]
    r.tube("spar", pts, [0.1, 0.06, 0.03], 9)
    for z, q in zip(heights, (pts[1], pts[2], pts[2])):
        r.rope((fx, 0, z), q, 0.013)
    for x, z in ((-0.1, 0.35), (-0.25, 0.7)):
        r.rope(pts[2], (points[0][0] + x, 0, z), 0.012)


def storm_rig(r, brace):
    """The near ship's: a short foremast, a tall mainmast, the mizzen with its gaff."""
    r.square_mast((2.3, 0, 0.7), (2.25, 0, 7.9), (4.4, 6.5), ((4.28, 1.25, 2.3, 1.55), (6.45, 0.66), (7.45, 0.33)), brace, 1.12, 1.25)
    r.square_mast((-0.6, 0, 0.7), (-0.7, 0, 10.8), (5.5, 8.4), ((5.35, 1.38, 1.95, 1.55), (8.9, 0.72), (10.3, 0.4)), brace, 1.2, 1.22)
    r.mast((-3.05, 0, 0.9), (-3.2, 0, 7.9), 0.11)
    r.tube("spar", [(-3.15, 0, 4.4), (-4.9, 0.5, 6.2)], [0.035, 0.02], 7)
    r.fore_and_aft(((-3.2, 0, 4.35), (-4.9, 0.5, 6.15)), (-3.2, 0, 2.0), (-5.3, 0.7, 2.1), (0, 0.4, 0))
    bare_sprit(r, ((3.7, 1.2), (5.4, 1.85), (6.8, 2.3)), 2.25, (4.2, 6.3, 7.6))


def far_rig(r, brace):
    r.square_mast((1.75, 0, 0.6), (1.62, 0, 6.6), (3.75, 5.4), ((3.55, 1.5, 1.45, 1.75), (5.75, 0.95)), brace, 1.12, 1.0)
    r.square_mast((-1.25, 0, 0.6), (-1.5, 0, 6.9), (3.95, 5.6), ((3.7, 1.5, 1.5, 1.75), (5.95, 0.95)), brace, 1.14, 1.0)
    bare_sprit(r, ((3.6, 1.15), (5.4, 2.1), (6.7, 2.75)), 1.62, (3.6, 5.2, 6.3))
    r.fore_and_aft((4.9, 0, 3.2), (6.3, 0, 2.6), (5.5, -0.5, 1.9), (0, -0.5, 0.1), 10)


def adrift(cam):
    """What floats about of ships gone down: casks, cases, a heap of broken timber, each where the original has it."""
    rnd = random.Random(12)
    out = []
    wood = Q.wood((120, 88, 58), "m_adrift", "x", vary=0.5, wear=0.6)
    # Where in the picture, how wide there, what.
    for px, py, wide, what in ((292, 556, 112, "case"), (648, 566, 112, "case"), (392, 524, 80, "cask"), (290, 534, 60, "end"), (546, 520, 76, "cask"), (548, 510, 74, "cask"), (650, 526, 58, "end"), (738, 520, 46, "case"), (830, 518, 62, "case"),
                               (448, 550, 72, "cask"), (496, 560, 56, "case"), (195, 502, 72, "case"), (390, 490, 62, "cask"), (380, 474, 34, "case"), (432, 478, 40, "cask"), (480, 482, 26, "case"), (330, 480, 30, "end"), (150, 486, 40, "case"),
                               (560, 484, 30, "cask"), (700, 556, 50, "end")):
        at = lying(cam, px, py)
        long = wide / 933 * (at - cam.location).length
        turn = rnd.uniform(-22, 22)
        if what == "case":
            o = M.chest_crate((0, 0, -0.3 * long), (long, long * 0.7, long * 0.62), turn, (124, 94, 64))
        elif what == "cask":
            o = M.cask((0, 0, 0), long * 0.27, long, (126, 94, 62), turn, (0, 90))
            o.location = -(o.rotation_euler.to_matrix() @ Vector((0, 0, long / 2)))
        else:
            o = M.cask((0, 0, -long * 0.75), long * 0.5, long * 1.2, (126, 94, 62), turn, (rnd.uniform(-24, 24), rnd.uniform(-24, 24)))
        out.append((o, at, rnd.uniform(0, 6), 3.0))
    heap = lying(cam, 254, 486)
    for k in range(16):
        a = Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.7, 0.7), rnd.uniform(-0.1, 0.1)))
        b = a + Vector((rnd.uniform(-1.0, 1.0), rnd.uniform(-0.6, 0.6), rnd.uniform(0.05, 0.75)))
        o = M.bar(a, b, rnd.uniform(0.05, 0.11), wood)
        out.append((o, heap, 1.0, 1.2))
    bpy.context.view_layer.update()
    return [(o, o.matrix_world.copy(), at, q, much) for o, at, q, much in out]


def escrb02():
    eye = 0.8
    cam = M.view((0, 0, eye), 35, 438 / 576)
    lit, drift = torn_sky()
    sea = Water(cam, 0.0, 1.6, deep=(9, 14, 15), body=(16, 25, 27), haze=(10, 14, 15), haze_from=20, haze_reach=160, haze_most=0.8, crest=(52, 84, 92), rough=0.2, tiles=[O.Tile(26.0, 2.6, 70, 0.05, 1), O.Tile(9.7, 0.8, 110, 0.024, 2)])
    # In a flash the water is green through and through.
    m = sea.o.active_material.node_tree
    b = m.nodes["Principled BSDF"]
    n = S.Net.__new__(S.Net)
    n.m, n.t = sea.o.active_material, m
    pos = n.where()
    comb = n.math("ADD", n.math("MULTIPLY", n.noise(pos, 1.5, 6, 0.72, (0.35, 1.5, 1.0)), 0.6), n.math("MULTIPLY", n.noise(pos, 6.0, 4, 0.7, (0.4, 1.5, 1.0)), 0.4))
    n.t.links.new(n.mix(n.math("ADD", n.math("MULTIPLY", n.span(comb, 0.4, 0.6, 0.0, 1.0), 0.8), n.span(n.node("Attribute", attribute_name="lift").outputs["Fac"], -0.1, 0.13, 0.0, 0.25)), S.lin(18, 62, 52), S.lin(108, 196, 162)), b.inputs["Emission Color"])
    glow = b.inputs["Emission Strength"]
    # The three ships: the near one's foresails by our own lanterns, the far one, and on the left one with fire under her sails.
    near = Vessel("brig", -66, 121, 1.0, sails=(206, 170, 130), worn=0.9, light=0.52, rig=storm_rig)
    far = Vessel("corvette", -28, 122, 1.0, sails=(196, 170, 136), worn=1.0, light=0.12, rig=far_rig)
    left = Vessel("frigate", -12, 123, 0.7, sails=(168, 146, 72), worn=1.0, light=0.14)
    black = Q.simple((15, 13, 14), 0.8, name="m_black_hull")
    for o in left.parts:
        if o.active_material.name.startswith(("m_hull", "m_panel", "m_lid", "m_gilt", "m_spar")):
            o.data.materials[0] = black
    for o in far.parts:
        if o.active_material.name.startswith("m_hull"):
            o.data.materials[0] = Q.simple((44, 34, 29), 0.8, name="m_far_hull")
    M.sun(200, 30, 0.85, (255, 220, 186), 4.0)
    strike = M.sun(168, 50, 0.0, (255, 250, 232), 2.0)
    lamp = F.firelight((-2.25, 4.7, 1.0), 30, 0.25, (255, 132, 20))
    lamp2 = F.firelight((-2.7, 4.9, 1.9), 20, 0.3, (255, 132, 20))
    bits = adrift(cam)
    # The lightning is for the far ship and what floats; the near ships stay in their own light, as the original's do.
    struck = bpy.data.collections.new("struck")
    for o in [*far.parts, *(q[0] for q in bits), sea.o]:
        struck.objects.link(o)
    strike.light_linking.receiver_collection = struck
    drops, thread = shine((150, 168, 172), "m_rain", 0.7, 0.24), shine((240, 246, 255), "m_bolt", 1.6)
    red, amber = Q.simple((150, 40, 46), 0.9, name="m_red_flag", glow=0.35), Q.simple((214, 122, 24), 0.9, name="m_amber_flag", glow=0.7)
    dim = Q.simple((130, 96, 74), 0.9, name="m_pale_flag", glow=0.3)
    moving = Moving()
    rows = [(0, 450), (10, 424), (20, 426), (30, 434), (36, 428), (43, 416), (50, 422), (58, 440), (66, 442), (75, 420)]
    fire = [(0, 0.89), (2, 0.69), (7, 1.0), (10, 0.85), (13, 0.95), (17, 0.63), (21, 0.91), (24, 0.76), (28, 0.5), (32, 0.62), (35, 0.8), (38, 0.7), (40, 0.82), (42, 0.55), (47, 1.0), (50, 0.86), (53, 0.97), (57, 0.68), (61, 0.9), (64, 0.78), (68, 0.5), (75, 0.6)]

    def animate(f, t):
        flash = FLASH.get(f, 0.0)
        lit.default_value, drift.default_value = path(CLOUDS, f) if f < 69 else 0.02, 0.012 * f
        cam.rotation_euler = (math.pi / 2 + math.atan((path(rows, f) / 576 - 0.5) * 36 * 0.6 / 35), math.radians(0.8 * math.sin(0.9 * t)), 0)
        cam.location.z = eye + 0.05 * math.sin(1.1 * t + 1)
        bpy.context.view_layer.update()
        glow.default_value = 0.54 * flash
        strike.data.energy = 2.4 * flash
        k = path(fire, f)
        lamp.data.energy, lamp2.data.energy = 30 * k, 16 * k
        sea.at(t)
        near.to((6.45 - 0.012 * f, 22.0, 0.14 * math.sin(1.2 * t + 0.5)), 190, 1.6 * math.sin(0.95 * t), 1.3 * math.sin(1.2 * t), 1.35)
        far.to((-3.4, 40.0, 0.25 * math.sin(1.0 * t + 2)), 233, 2.4 * math.sin(0.8 * t + 1), 1.6 * math.sin(1.0 * t), 1.62)
        left.to((-3.2, 6.9, 0.03 * math.sin(1.3 * t + 1) - 0.08), 268, 1.4 * math.sin(0.9 * t + 2), 1.2 * math.sin(1.3 * t), 0.5)
        for o, own, at, q, much in bits:
            o.matrix_world = Matrix.Translation(at + Vector((0, 0, 0.03 * math.sin(1.7 * t + q)))) @ Matrix.Rotation(math.radians(much * math.sin(1.3 * t + 2 * q)), 4, "X") @ Matrix.Rotation(math.radians(much * math.sin(1.6 * t + q)), 4, "Y") @ own
        with moving:
            rain(cam, 500 + f, drops)
            for k, ((a, b), line, d) in enumerate(BOLTS):
                if a <= f <= b:
                    bolt(cam, line, d, 900 + 7 * k + f, thread)
            top = near.parts[0].matrix_world
            for x, z, long, high, m in ((2.25, 8.05, 0.62, 0.34, red), (-3.2, 8.0, 0.6, 0.32, dim), (-0.1, 2.35, 0.8, 0.5, amber)):
                a = top @ Vector((x, 1.7 if m is amber else 0, z))
                waving((a, a - Vector((0, 0, high * 1.35))), (long * 1.35, -0.25, 0.05 * math.sin(2 * t + x)), t, m, 24, 10)
    return animate


# --- The hold ------------------------------------------------------------------------------------------------

def coffin():
    """A coffin in its own space, along x from its foot at 0 to its head, the rim of its lid at z 0: a raised lid with
    sloping sides, a crucifix on it, mouldings round the box."""
    lid, box = Q.wood((156, 112, 74), "m_coffin_lid", "x", (0.17, "y"), 0.4, wear=0.5), Q.wood((112, 94, 78), "m_coffin_box", "x", (0.16, "z"), 0.45, wear=0.6)
    dark = Q.wood((52, 36, 26), "m_coffin_trim", "x", vary=0.4)
    rim = [(0, -0.15), (1.57, -0.37), (2.08, -0.22), (2.08, 0.22), (1.57, 0.37), (0, 0.15)]
    top = [(0.05, -0.085), (1.52, -0.215), (2.02, -0.12), (2.02, 0.12), (1.52, 0.215), (0.05, 0.085)]
    out = []

    def between_rings(a, za, b, zb, m):
        n = len(a)
        out.append(M.put([(x, y, za) for x, y in a] + [(x, y, zb) for x, y in b], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, "coffin"))
    grown = lambda q, by: [(x + (by if x > 1.8 else -by if x < 0.5 else 0), y + math.copysign(by, y)) for x, y in q]  # noqa: E731
    between_rings(rim, 0.0, top, 0.075, lid)
    out.append(M.put([(x, y, 0.075) for x, y in top], [tuple(range(6))], lid, "coffin"))
    between_rings(rim, -0.42, rim, 0.0, box)
    for z, by, high in ((-0.012, 0.022, 0.035), (-0.075, 0.012, 0.022), (-0.31, 0.012, 0.02), (-0.41, 0.026, 0.045)):
        q = grown(rim, by)
        between_rings(q, z - high / 2, q, z + high / 2, dark)
        between_rings(rim, z + high / 2, q, z + high / 2, dark)
    edge = V.Parts()
    ring = [Vector((x, y, 0.078)) for x, y in top]
    edge.tube("trim", ring + ring[:1], 0.009, 6)
    out += edge.done({"trim": dark}, Matrix.Identity(4), {})
    # The cross and the one on it.
    red = Q.wood((112, 48, 26), "m_cross", "x", vary=0.3)
    out += [M.box((1.48, 0, 0.09), (0.7, 0.06, 0.03), red), M.box((1.66, 0, 0.09), (0.06, 0.38, 0.03), red)]
    c = B.Clay(0.012)
    for a, b, ra, rb in (((1.62, 0, 0.13), (1.47, 0, 0.13), 0.034, 0.025), ((1.47, 0, 0.13), (1.33, 0.012, 0.14), 0.023, 0.016), ((1.33, 0.012, 0.14), (1.21, 0, 0.125), 0.016, 0.01)):
        c.limb(a, b, ra, rb, "skin")
    for y in (-1, 1):
        c.limb((1.625, 0.02 * y, 0.125), (1.65, 0.085 * y, 0.122), 0.018, 0.014, "skin")
        c.limb((1.65, 0.085 * y, 0.122), (1.675, 0.15 * y, 0.115), 0.014, 0.011, "skin")
    c.ball((1.68, 0.008, 0.135), (0.034, 0.027, 0.028), "skin")
    points, tris, quads, _, _ = c.skin(0.004)
    out.append(B.solid("figure", points, tris, quads, Q.simple((224, 216, 198), 0.45, 0.5, "m_figure", 0.15, 30.0), {}))
    return out


def sack(at, size, seed, colour=(124, 104, 78)):
    """A full sack lying down, its neck tied to +x."""
    c = B.Clay(0.08)
    long, thick = size
    c.ball((0, 0, thick * 0.8), (long * 0.42, thick * 0.95, thick * 0.8), "cloth")
    c.ball((long * 0.18, 0, thick * 0.62), (long * 0.3, thick * 0.75, thick * 0.6), "cloth")
    c.limb((long * 0.4, 0, thick * 0.62), (long * 0.55, 0.02, thick * 0.66), thick * 0.3, thick * 0.16, "cloth")
    c.limb((long * 0.55, 0.02, thick * 0.66), (long * 0.68, 0.0, thick * 0.6), thick * 0.14, thick * 0.34, "cloth")
    points, tris, quads, _, _ = c.skin(0.014)
    folds = B.soft_noise(points * np.float32((5, 11, 11)) + seed, seed) - 0.5
    o = B.solid("sack", points, tris, quads, Q.simple(colour, 0.95, 0.05, "m_sacking", 0.35, 26.0, 0.5), {})
    v = np.zeros(len(points) * 3, np.float32)
    o.data.vertices.foreach_get("normal", v)
    o.data.vertices.foreach_set("co", (points + v.reshape(-1, 3) * (0.09 * thick / 0.3 * folds)[:, None]).astype(np.float32).ravel())
    o.data.update()
    o.location = at
    return o


# Where the four ropes that hang before us run through the picture's upper and lower edge as they swing.
SWING = [(0, ((826, 858, 893, 936), (852, 885, 935, 995))), (15, ((797, 830, 868, 913), (797, 833, 878, 933))), (30, ((766, 794, 841, 885), (740, 778, 832, 885))),
         (45, ((733, 763, 811, 854), (672, 715, 780, 835))), (60, ((697, 727, 780, 826), (615, 655, 715, 775)))]


def escrb03():
    # The eye is the origin; where the coffin lies and how the camera goes round it are worked out from the coffin's
    # corners in the original's first and last frame.
    level = 268
    cam = M.view((0, 0, 0), 35, level / 576)
    at = lambda px, py, d: Vector(((px - 480) / 933 * d, d, (level - py) / 933 * d))  # noqa: E731
    M.room((64, 60, 56), 0.05)
    rnd = random.Random(30)
    near_beam, far_beam = Q.wood((156, 100, 62), "m_hold_near", "z", vary=0.5, wear=0.6), Q.wood((100, 88, 62), "m_hold_far", "z", vary=0.5, wear=0.6)

    def rib(line, d, w, material, deep=1.0):
        pts = [at(x, y, d) for x, y in line]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            way = (b - a).normalized()
            out = Vector((-way.z, 0, way.x))
            out = out if out.dot((a + b) / 2 - Vector((0, d, -0.35))) > 0 else -out
            o = M.box((0, 0, 0), (w, w * deep, (b - a).length + 0.62 * w), material)
            side = way.cross(out)
            o.matrix_world = Matrix.Translation((a + b) / 2 + out * w / 2 + Vector((0, 0.03 * (k % 2), 0))) @ Matrix((out, side, way)).transposed().to_4x4()
            M.soft(o, 0.02)
    rib([(-60, 330), (-40, 172), (88, 34), (450, -6), (868, 46), (980, 212), (1010, 400)], 3.6, 0.5, near_beam, 0.5)
    rib([(20, 420), (45, 205), (122, 110), (360, 66), (600, 100), (690, 212), (730, 330), (735, 640)], 6.0, 0.62, far_beam, 0.6)
    rib([(170, 560), (150, 260), (230, 170), (420, 130), (600, 160), (660, 260), (680, 600)], 9.0, 0.6, far_beam, 0.6)
    # The skin of the ship behind them and the boards under foot.
    planks = Q.wood((58, 46, 34), "m_hold_skin", "y", (0.3, "z"), 0.5, wear=0.6)
    for x in (-3.4, 3.3):
        M.box((x, 7, -0.2), (0.1, 9, 4.2), planks)
    M.box((0, 7, 1.9), (7, 9, 0.1), Q.wood((58, 46, 34), "m_hold_top", "y", (0.3, "x"), 0.5))
    M.box((0, 6, -1.5), (8, 11, 0.1), Q.wood((88, 72, 48), "m_hold_floor", "x", (0.26, "y"), 0.5, wear=0.6))
    M.box((0, 11.4, 0), (9, 0.1, 5), Q.simple((3, 3, 3), 1.0, 0.0, "m_hold_end", 0.0))
    lying_so = Matrix.Translation((-0.58, 2.91, -0.72)) @ Matrix.Rotation(math.radians(143.7), 4, "Z") @ Matrix.Rotation(math.radians(-28.3), 4, "Y") @ Matrix.Rotation(math.radians(-5.2), 4, "X")
    parts = coffin()
    bpy.context.view_layer.update()
    for o in parts:
        o.matrix_world = lying_so @ o.matrix_world
    # What it leans on, and the rest of the lading.
    M.chest_crate((-1.75, 3.95, -1.45), (0.9, 0.9, 0.95), 30, (110, 86, 58))
    M.cask(at(306, 446, 4.5) + Vector((0.1, 0.0, 0.0)), 0.36, 0.95, (112, 88, 58), 12, (90, 0))
    sack(at(476, 520, 5.2), (0.95, 0.31), 3)
    M.cask(at(566, 530, 4.5), 0.3, 0.8, (118, 94, 66), -8, (82, 0))
    M.cask(at(640, 474, 6.4) + Vector((0, 0, -0.3)), 0.32, 0.8, (74, 66, 44), 40)
    M.cask(at(575, 470, 6.8) + Vector((0, 0, -0.5)), 0.3, 0.75, (70, 62, 42), 0)
    for x0, x1, y, d, c in ((631, 731, 461, 4.25, (146, 112, 78)), (732, 856, 356, 4.4, (152, 118, 82)), (857, 990, 450, 4.3, (146, 112, 78))):
        a, b = at(x0, y, d), at(x1, y, d)
        w = (b - a).x
        M.chest_crate(((a.x + b.x) / 2, d + 0.33, -1.45), (w, 0.62, a.z + 1.45), rnd.uniform(-1.5, 1.5), c)
    M.chest_crate(at(930, 420, 5.4) + Vector((0.2, 0.3, -1.1)), (0.8, 0.7, 0.9), 8, (96, 76, 52))
    M.chest_crate(at(60, 600, 3.0) + Vector((-0.4, 0.2, -0.45)), (0.6, 0.6, 0.35), 14, (80, 66, 44))
    clear, flame = Q.simple((240, 200, 130), 0.15, 0.5, "m_hold_pane", 0.3, 9.0, 0.0, 0.3, 0.22), shine((255, 232, 170), "m_hold_flame", 5.0)

    def hung(q):
        out = lantern((0, 0, 0), q, 1.1)
        out[1].data.materials[0] = clear
        return [*out, unseen(M.turned([(0.0, -3.1 * q), (0.17 * q, -2.95 * q), (0.2 * q, -2.75 * q), (0.1 * q, -2.35 * q), (0.0, -2.1 * q)], flame, 12, "flame")), M.turned([(0.0, -3.4 * q), (0.22 * q, -3.4 * q), (0.22 * q, -3.05 * q), (0.0, -3.05 * q)], Q.simple((226, 214, 180), 0.7, name="m_candle"), 12, "candle")]
    lamps = [(hung(0.115), at(520, -34, 4.3), 0.55, 0.0), (hung(0.085), at(396, 66, 6.4), 0.5, 1.3)]
    chain = Q.metal((110, 104, 96), 0.5, "m_chain", 0.3)
    hooks = []
    for _, q, long, _ in lamps:
        p = V.Parts()
        p.tube("chain", [(0, 0, 0), (0, 0, long)], 0.008, 6)
        hooks.append(p.done({"chain": chain}, Matrix.Identity(4), {}))
    # Their light, and the light of whoever looks.
    F.firelight(at(520, 40, 4.0) + Vector((0, -0.3, 0)), 40, 0.12, (255, 206, 150))
    F.firelight(at(396, 100, 6.2) + Vector((0, -0.25, 0)), 13, 0.1, (255, 204, 146))
    ours = F.firelight((0.5, -0.4, 0.75), 120, 0.4, (255, 226, 196))
    cord = Q.simple((128, 104, 78), 0.95, 0.05, "m_hold_rope", 0.35, 40.0, 0.5)
    moving = Moving()

    def animate(f, t):
        k = smooth(f / 60) * 0.35 + 0.65 * f / 60
        cam.location = (0.62 * k, 0, 0.01 * math.sin(1.1 * t))
        cam.rotation_euler.z = math.radians(10.5 * k)
        bpy.context.view_layer.update()
        ours.location.x = 0.5 + 0.62 * k
        for (parts_, q, long, e), hook in zip(lamps, hooks):
            m = Matrix.Translation(q + Vector((0, 0, long))) @ Matrix.Rotation(math.radians(3.5 * math.sin(1.1 * t + e)), 4, "Y") @ Matrix.Translation((0, 0, -long))
            for o in (*parts_, *hook):
                o.matrix_world = m
        with moving:
            upper, lower = (path([(g, v[i]) for g, v in SWING], f) for i in (0, 1))
            p = V.Parts()
            for j, (a, b) in enumerate(zip(upper, lower)):
                a, b = seen(cam, a + (a - b) * 0.12, -30, 2.2 + 0.05 * j), seen(cam, b, 606, 2.2 + 0.05 * j)
                way = (b - a).normalized()
                u = way.cross(Vector((0, 1, 0))).normalized()
                v = way.cross(u)
                bow = u * 0.012 * math.sin(1.6 * t + j)
                for strand in range(3):
                    line = []
                    for i in range(90):
                        s = i / 89
                        g = TAU * (strand / 3 + s * 15)
                        line.append(a.lerp(b, s) + bow * math.sin(math.pi * s) + (u * math.cos(g) + v * math.sin(g)) * 0.0115)
                    p.tube("cord", line, 0.0118, 7)
            p.done({"cord": cord}, Matrix.Identity(4), {})
    return animate


FILMS = {"escra06a": (76, 10, arrival("a")), "escra06b": (66, 10, arrival("b")), "escra06c": (76, 10, arrival("c")), "escra06d": (76, 10, arrival("d")), "escra06e": (76, 10, arrival("e")), "escra08": (181, 10, escra08), "escra09": (181, 14.085, escra09), "escra10": (121, 10, escra10),
         "escrb02": (76, 10, escrb02), "escrb03": (61, 10, escrb03)}
