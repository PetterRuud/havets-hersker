"""The news films ashore, each after the original's own frames (news_films.py renders them, film_kit.py holds what they
share; README.md has the table):

ESCRA04  the burnt works, the mission letter's picture 20 with its fires moving
ESCRA07  a revolt: the mob against the evening sky before a tower
ESCRB04  a mutiny: the same mob under the mast with the hanged man
ESCRA02  the fort in ruins, picture 21, in dust and fighting
ESCRA03  the plague: from a boarded door down a lane by moonlight, where the dead are fetched
ESCRA05  the burnt yards at night from the air
ESCRA01  the shipyard: a ship in frame behind its scaffold, the log pile, timber carried by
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
from film_kit import B, F, M, Moving, O, S, TAU, flat, path, seen, shake, smooth  # noqa: E402
import missions_quay as Y  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402


# --- The burnt works -----------------------------------------------------------------------------------------

def escra04():
    F.scene_20()
    cam = bpy.context.scene.camera
    at, pitch = cam.location.copy(), cam.rotation_euler.x

    def animate(f, t):
        k = f / 82
        cam.location = at + Vector((1.2 * k, 2.8 * k, 0.0))
        cam.rotation_euler = (pitch, 0, math.radians(4.6 * k))
        F.burn(t, 0.45)
    return animate


# --- The mob -------------------------------------------------------------------------------------------------

# The dusk's clouds: the middle, how wide and high (960 x 576), how thick, how brightly their rims are lit.
BANKS = ((420, 150, 170, 62, 1.0, 0.1), (520, 205, 120, 50, 0.9, 0.3), (330, 190, 110, 40, 0.7, 0.05), (770, 232, 190, 34, 1.0, 1.0), (930, 214, 110, 34, 0.9, 0.9), (640, 246, 120, 22, 0.6, 0.8), (40, 112, 90, 22, 0.8, 0.5), (900, 40, 130, 16, 0.35, 0.2))


def dusk(light=0.22):
    """The two films' sky: brown overhead, orange low down, a dark bank of cloud whose rims the sun still has."""
    n = S.Net.__new__(S.Net)
    bpy.context.scene.world = n.m = bpy.data.worlds.new("dusk")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    x, y = n.node("SeparateXYZ", n.node("TexCoord").outputs["Window"]).outputs[:2]
    px, py = n.math("MULTIPLY", x, 960.0), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), 576.0)

    def bank(down):
        """How thick the cloud is there, `down` pixels lower; and how much of it is of a kind whose rim is lit."""
        y1 = n.math("ADD", py, down)
        place = n.node("CombineXYZ", n.math("DIVIDE", px, 100.0), n.math("DIVIDE", y1, 52.0), 3.0).outputs[0]
        qx = n.math("ADD", px, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(place, 0.9, 6, 0.6), 0.5), 210.0))
        qy = n.math("ADD", y1, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(place, 1.1, 6, 0.62, (1.0, 1.0, -1.0)), 0.5), 90.0))
        thick, lit = 0.0, 0.0
        for u, v, wide, high, much, rim in BANKS:
            a, b = n.math("DIVIDE", n.math("SUBTRACT", qx, float(u)), float(wide)), n.math("DIVIDE", n.math("SUBTRACT", qy, float(v)), float(high))
            k = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b)), -1.5)), much)
            thick, lit = n.math("ADD", thick, k), n.math("ADD", lit, n.math("MULTIPLY", k, rim))
        return n.math("MULTIPLY", thick, n.span(n.noise(place, 2.2, 6, 0.65), 0.34, 0.66, 0.5, 1.35)), n.math("DIVIDE", lit, n.math("ADD", thick, 0.02)), n.noise(place, 1.6, 6, 0.65, (1.0, 1.4, 1.0))
    v, lit, mottle = bank(0.0)
    below, _, _ = bank(15.0)
    streaks = n.noise(n.node("CombineXYZ", n.math("DIVIDE", px, 260.0), n.math("DIVIDE", py, 26.0), 9.0).outputs[0], 1.0, 5, 0.6)
    c = n.mix(n.span(y, 0.0, 0.5, 0.0, 1.0), S.lin(218, 82, 8), S.lin(146, 58, 7))
    c = n.mix(n.span(y, 0.5, 0.95, 0.0, 1.0), c, S.lin(82, 40, 7))
    c = n.times(c, n.span(streaks, 0.3, 0.7, 0.8, 1.18))
    c = n.mix(n.span(v, 0.12, 0.5, 0.0, 0.94), c, n.mix(n.span(mottle, 0.4, 0.68, 0.0, 1.0), S.lin(46, 18, 7), S.lin(98, 40, 10)))
    # The sun is on the upper rims: where the cloud is thin and thicker right under.
    glow = n.math("MULTIPLY", n.math("MULTIPLY", n.span(n.math("SUBTRACT", below, v), 0.02, 0.3, 0.0, 1.0), n.span(v, 0.06, 0.22, 0.0, 1.0)), lit)
    c = n.mix(glow, c, S.lin(236, 108, 40))
    round_ = n.node("Background", S.lin(190, 74, 26), light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], round_.outputs[0], n.node("Background", c, 1.0).outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])


def double(keys):
    """Keys read off the original at 480 across brought to the pictures' 960."""
    return [(f, (x * 2, y * 2)) for f, x, y in keys]


class Rebel:
    """Someone who is only a shape: head is where the top of his head is seen, hands where his fists are (right,
    left; None lets one hang), d how far off he stands, reach how much further or nearer his fists are (keyed too)."""

    def __init__(self, cam, material, d, head, hands=(None, None), yaw=180.0, tall=1.8, reach=(0.0, 0.0), elbows=((-1, 0.25, -0.35), (1, 0.25, -0.35)), fine=0.016, pose=None, **man):
        self.cam, self.material, self.d, self.head, self.hands, self.yaw, self.tall, self.reach, self.elbows, self.fine = cam, material, d, head, hands, yaw, tall, reach, elbows, fine
        self.man, self.pose = man, pose or {}

    def place(self, f):
        top = seen(self.cam, *path(self.head, f), self.d)
        return Matrix.Translation(top - Vector((0, 0, self.tall * 1.01))) @ Matrix.Rotation(math.radians(self.yaw), 4, "Z") @ Matrix.Scale(self.tall / 1.8, 4)

    def grip(self, f, k):
        """Where his fist is."""
        far = self.reach[k]
        return seen(self.cam, *path(self.hands[k], f), self.d + (path(far, f) if isinstance(far, list) else far))

    def build(self, f):
        m = self.place(f)
        back = m.inverted()
        hands = [back @ self.grip(f, k) if self.hands[k] else None for k in (0, 1)]
        t = f / 10
        pose = {"lean": 3 * shake(t, self.yaw, 0.7), "side": 4 * shake(t, self.d * 7, 0.8), "head": (6 * shake(t, 3 + self.d, 0.9), 14 * shake(t, 5 + self.d, 0.6), 0)}
        pose.update(self.pose)
        o = B.man(B.Pose(hands=hands, elbows=self.elbows, grip=(True, True), **pose), material=self.material, fine=self.fine, **self.man)
        o.matrix_world = m


def arms(cam, black):
    """What the mob shakes: (shape, how long it was made, its foot's path, its tip's, how far off)."""
    out = []

    def pole(long, r):
        t = V.Parts()
        t.tube("wood", [(0, 0, 0), (0, 0, long)], r, 8)
        return t.done({"wood": black}, Matrix.Identity(4), {})

    def tool(parts, long, d, foot, tip):
        out.append((M.joined(parts), long, double(foot), double(tip), d))
    steel = Q.metal((70, 60, 60), 0.4, "m_blade_dusk", 0.3)
    # A broad sword with its hilt, for the man at the right.
    sword = [flat([(-0.03, 0.12), (-0.028, 0.92), (0.0, 1.0), (0.022, 0.9), (0.03, 0.12)], steel, 0.012), flat([(-0.13, 0.09), (0.13, 0.09), (0.14, 0.125), (-0.14, 0.125)], black, 0.03)] + pole(0.13, 0.017)
    tool(sword, 1.0, 3.55, [(0, 434, 222), (5, 424, 214), (10, 412, 210), (15, 395, 202), (20, 380, 193), (25, 376, 198), (30, 381, 203), (35, 396, 203), (40, 402, 196), (45, 411, 194), (50, 421, 181), (55, 445, 180), (60, 452, 184)],
         [(0, 365, 147), (5, 392, 134), (10, 420, 128), (15, 411, 115), (20, 387, 107), (25, 358, 117), (30, 338, 138), (35, 325, 131), (40, 325, 119), (45, 343, 112), (50, 370, 97), (55, 404, 84), (60, 418, 90)])
    # The scythe at the far right.
    blade = [(0.02, 1.86), (0.12, 1.99), (0.3, 2.06), (0.5, 2.05), (0.66, 1.98), (0.5, 1.99), (0.32, 1.97), (0.17, 1.9), (0.06, 1.78)]
    tool(pole(1.95, 0.021) + [flat(blade, black, 0.02)], 1.95, 4.6, [(0, 470, 288), (10, 502, 290), (20, 486, 292), (25, 488, 288), (30, 470, 276), (35, 480, 260), (45, 478, 249), (50, 482, 245), (55, 486, 234), (60, 490, 236)],
         [(0, 396, 165), (5, 402, 162), (10, 417, 166), (20, 444, 158), (25, 425, 156), (30, 390, 168), (35, 360, 192), (40, 346, 199), (45, 340, 206), (50, 352, 200), (55, 369, 190), (60, 372, 186)])
    # Two pikes.
    head = [(-0.018, 1.96), (-0.05, 2.02), (-0.012, 2.05), (-0.05, 2.17), (0.0, 2.36), (0.05, 2.17), (0.012, 2.05), (0.05, 2.02), (0.018, 1.96)]
    tool(pole(2.0, 0.018) + [flat(head, black, 0.03)], 2.36, 4.9, [(0, 316, 300), (10, 321, 300), (20, 318, 300), (30, 301, 300), (35, 306, 300), (45, 325, 300), (50, 335, 300), (55, 348, 300), (60, 346, 300)],
         [(0, 296, 148), (5, 308, 140), (10, 322, 136), (15, 325, 141), (20, 319, 158), (25, 309, 178), (30, 298, 181), (35, 295, 162), (40, 298, 129), (45, 304, 124), (50, 322, 124), (55, 356, 129), (60, 350, 138)])
    tool(pole(2.0, 0.018) + [flat(head, black, 0.03)], 2.36, 5.2, [(0, 120, 300), (10, 100, 300), (20, 90, 300), (30, 98, 300), (45, 110, 300), (60, 108, 300)],
         [(0, 116, 140), (5, 110, 92), (10, 83, 82), (15, 70, 82), (20, 82, 97), (26, 94, 170), (36, 92, 170), (45, 95, 99), (50, 98, 99), (55, 100, 140), (60, 102, 170)])
    # The halberd.
    axe = [(0.015, 1.72), (0.09, 1.66), (0.17, 1.72), (0.19, 1.82), (0.16, 1.92), (0.08, 1.9), (0.02, 1.86), (0.018, 1.95), (0.0, 2.2), (-0.018, 1.95), (-0.02, 1.86), (-0.12, 1.8), (-0.02, 1.74)]
    tool(pole(1.9, 0.02) + [flat(axe, black, 0.03)], 2.2, 5.0, [(0, 372, 330), (20, 350, 262), (25, 372, 262), (30, 392, 272), (35, 388, 300), (45, 372, 310), (50, 350, 310), (55, 336, 300), (60, 338, 300)],
         [(0, 300, 300), (12, 288, 200), (20, 270, 146), (25, 300, 151), (30, 328, 163), (35, 344, 186), (40, 346, 200), (45, 344, 204), (50, 337, 184), (55, 318, 178), (60, 318, 186)])
    # The long knife of the one at the left edge.
    knife = [(-0.02, 0.1), (-0.03, 0.55), (-0.015, 0.8), (0.03, 0.72), (0.045, 0.45), (0.03, 0.1)]
    tool(pole(0.12, 0.018) + [flat(knife, steel, 0.01)], 0.8, 2.35, [(0, 38, 262), (10, 46, 246), (20, 56, 244), (25, 62, 232), (30, 66, 218), (35, 70, 212), (40, 68, 206), (45, 60, 212), (50, 44, 216), (55, 36, 230), (60, 34, 238)],
         [(0, 92, 300), (10, 106, 290), (20, 128, 284), (25, 142, 274), (30, 148, 258), (35, 150, 250), (40, 148, 242), (45, 146, 250), (50, 144, 262), (55, 122, 282), (60, 118, 288)])
    # A boathook waved behind them.
    hook = [(-0.015, 1.5), (-0.02, 1.62), (0.05, 1.7), (0.13, 1.66), (0.15, 1.56), (0.12, 1.62), (0.05, 1.64), (0.015, 1.58), (0.015, 1.5)]
    tool(pole(1.55, 0.016) + [flat(hook, black, 0.03)], 1.7, 4.4, [(0, 60, 330), (20, 78, 320), (30, 88, 300), (40, 70, 300), (60, 60, 320)],
         [(0, 40, 300), (16, 44, 220), (25, 60, 156), (32, 48, 160), (40, 40, 176), (48, 50, 176), (60, 74, 196)])
    return out


def mob(cam, black):
    """The rebels of ESCRA07 and ESCRB04, their paths read off the original's frames; returns what moves them."""
    lead = Rebel(cam, black, 2.35, double([(0, 220, 129), (10, 218, 121), (20, 214, 117), (30, 210, 115), (35, 212, 118), (40, 216, 122), (50, 218, 132), (60, 220, 134)]), bulk=1.2, tall=1.8, fine=0.011, seed=4,
                 look={"cloth": (20, 14, 12)}, elbows=((-1, 0.2, -0.1), (1, 0.1, 0.1)),
                 hands=(double([(0, 298, 320), (20, 296, 322), (26, 290, 312), (29, 268, 200), (31, 254, 146), (35, 241, 112), (40, 258, 88), (45, 274, 73), (50, 279, 60), (55, 250, 74), (60, 236, 82)]), double([(0, 140, 320), (20, 142, 318), (28, 146, 306), (35, 150, 310), (45, 146, 304), (60, 146, 308)])),
                 reach=([(0, 0.0), (26, 0.05), (31, 0.3), (36, 0.38), (42, 0.2), (50, 0.0), (55, 0.12), (60, 0.16)], 0.1))
    swords = Rebel(cam, black, 3.6, double([(0, 377, 206), (10, 370, 207), (20, 370, 209), (30, 370, 210), (40, 375, 206), (48, 374, 207), (55, 388, 206), (60, 392, 204)]), hair=False, seed=7, shirt="sleeves", fine=0.013,
                   hands=(None, double([(0, 330, 272), (20, 336, 284), (40, 334, 290), (60, 344, 284)])), elbows=((-1, 0.4, -0.7), (1, 0.3, -0.6)), reach=(-0.05, -0.2))
    tools = arms(cam, black)
    blade = tools[0]
    swords.hands = (blade[2], swords.hands[1])
    near = Rebel(cam, black, 2.35, double([(0, 2, 84), (10, 3, 80), (18, 0, 72), (25, -30, 44), (32, -46, 36), (40, -46, 34), (48, -38, 44), (54, -14, 78), (60, -4, 90)]), yaw=205, bulk=1.2, tall=1.85, seed=9, fine=0.013, hands=(tools[5][2], None), elbows=((-0.7, 0.5, 0.4), (1, 0.3, -0.5)))
    kerchief = Rebel(cam, black, 3.7, double([(0, 90, 222), (10, 95, 223), (20, 106, 225), (26, 104, 248), (34, 98, 250), (40, 96, 214), (46, 88, 216), (54, 92, 222), (60, 90, 226)]), yaw=165, hat="kerchief", seed=11,
                     hands=(double([(0, 120, 300), (24, 124, 300), (30, 116, 280), (60, 120, 290)]), double([(0, 60, 300), (22, 58, 290), (30, 40, 236), (36, 34, 212), (42, 42, 200), (50, 48, 214), (60, 58, 250)])))
    others = [Rebel(cam, black, d, double(keys), yaw=yaw, seed=20 + k, hat=hat, hair=hat is None, fine=0.02) for k, (d, yaw, hat, keys) in enumerate((
        (4.3, 170, None, [(0, 160, 254), (10, 164, 258), (25, 158, 262), (35, 154, 254), (45, 158, 256), (60, 160, 252)]),
        (4.2, 185, None, [(0, 282, 300), (18, 276, 262), (26, 275, 228), (35, 278, 228), (45, 280, 232), (55, 276, 230), (60, 276, 232)]),
        (4.6, 175, "wide", [(0, 340, 268), (10, 338, 262), (25, 344, 254), (40, 340, 262), (50, 326, 262), (60, 322, 266)]),
        (4.8, 190, "cap", [(0, 452, 270), (10, 448, 272), (20, 440, 270), (30, 446, 270), (45, 430, 272), (60, 440, 270)]),
        (5.2, 180, None, [(0, 258, 272), (15, 262, 276), (30, 256, 282), (45, 304, 276), (60, 306, 274)]),
        (5.0, 200, "kerchief", [(0, 128, 278), (20, 140, 274), (40, 134, 276), (60, 128, 272)])))]
    # The swordsman's helmet: a round skull with its neck guard.
    helmet = M.turned([(0.0, 0.262), (0.05, 0.255), (0.095, 0.225), (0.122, 0.17), (0.128, 0.1), (0.122, 0.045), (0.12, 0.02), (0.138, -0.01), (0.156, -0.022)], black, 28, "helmet")
    people = [lead, swords, near, kerchief, *others]
    moving = Moving()

    def move(f):
        with moving:
            for r in people:
                r.build(f)
        for o, long, foot, tip, d in tools:
            a, b = seen(cam, *path(foot, f), d), seen(cam, *path(tip, f), d)
            # The cut shapes face us, whichever way the pole goes.
            way = (b - a).normalized()
            side = Vector((0, 1, 0)).cross(way).normalized()
            face = way.cross(side).normalized()
            k = (b - a).length / long
            o.matrix_world = Matrix.Translation(a) @ Matrix(((side.x * k, face.x * k, way.x * k, 0), (side.y * k, face.y * k, way.y * k, 0), (side.z * k, face.z * k, way.z * k, 0), (0, 0, 0, 1)))
        helmet.matrix_world = swords.place(f) @ Matrix.Translation((0, 0.015, 1.61))
    return move


def escra07():
    cam, at, black, wood = Y.evening()
    dusk()
    wall = Q.simple((15, 11, 10), 0.95, 0.05, "m_tower_black", 0.4, 3.0, 0.8)
    c = at(214, 600, 13.0)
    top = at(214, 208, 11.2)
    M.round_tower((c.x, c.y, c.z - 3), 1.85, top.z - c.z + 3, wall, 9, 0.0, 0.17, 1.25)
    # Its flag on a leaning pole.
    foot, truck = at(204, 160, 12.4), at(240, -60, 12.4)
    t = V.Parts()
    t.tube("wood", [foot, truck], [0.055, 0.045], 8)
    t.done({"wood": black}, Matrix.Identity(4), {})
    # The torches at its corner, and the light they throw on the mob's edges.
    for px, py, d, h, r in ((372, 352, 10.8, 1.9, 0.17), (384, 344, 10.6, 1.3, 0.13), (358, 360, 10.9, 1.0, 0.15)):
        F.flame(at(px, py, d), r, h, px, (0.2, 0), 0.62, 1.0, (1.0, 0.26, 0.03))
    F.firelight(at(372, 330, 10.4), 260, 0.3)
    F.firelight(at(180, 520, 6.5), 60, 0.2)
    F.flame(at(192, 540, 6.4), 0.07, 0.5, 3, (0.03, 0), 0.8)
    F.flame(at(96, 420, 7.4), 0.08, 0.75, 4, (0.05, 0), 0.8)
    F.firelight(at(100, 380, 7.0), 60, 0.2)
    move = mob(cam, black)
    moving = Moving()

    def animate(f, t):
        move(f)
        F.burn(t, 0.5)
        with moving:
            # The flag's cloth, hung by its edge on the pole.
            n, m = 26, 10
            verts = []
            low = path([(0, 0.0), (12, 0.06), (24, 0.10), (35, 0.42), (47, 0.62), (60, 0.3)], f)
            for j in range(m + 1):
                for i in range(n + 1):
                    u, v = i / n, j / m
                    p = truck.lerp(foot, 0.22 + 0.32 * low + 0.27 * v)
                    a = TAU * (1.25 * u - 1.4 * t) + 0.8 * v
                    verts.append(p + Vector((1.55 * u, 0.24 * u ** 0.8 * math.sin(a), -0.10 * u - 0.12 * u * u * (1 + math.sin(0.9 * t * 3)) + 0.05 * u * math.cos(a))))
            o = M.put(verts, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], black, "flag", True)
            o.modifiers.new("thick", "SOLIDIFY").thickness = 0.01
    return animate


def escrb04():
    cam, at, black, wood = Y.evening()
    dusk()
    Y.gallows(at, black, wood)
    # A stay that comes down past the leader's shoulder.
    r = V.Rig(20)
    r.rope(at(424, 226, 8.4), at(640, 640, 8.4), 0.02)
    r.done({"rope": black}, Matrix.Identity(4), {})
    hook, long = at(604, 46, 8.2), 0.52
    dead = B.man(B.Pose(hands=((-0.2, 0.06, 0.82), (0.2, 0.05, 0.82)), head=(24, 0, 16), feet=((-0.07, 0.0, -0.08), (0.07, 0.02, -0.08)), toes=(-10, 10), side=3), hat="cap", bulk=0.95, fine=0.013, seed=3, material=black, name="hanged")
    r = V.Rig(19)
    r.rope((0, 0, 0), (0, 0, -long - 0.02), 0.02)
    rope = r.done({"rope": black}, Matrix.Identity(4), {})
    move = mob(cam, black)

    def animate(f, t):
        move(f)
        # He turns on his rope, from his side to his back, and swings with the ship.
        swing = Matrix.Rotation(math.radians(5.5 * math.sin(TAU * t / 3.4 + 2.6)), 4, "Y")
        m = Matrix.Translation(hook) @ swing
        for o in rope:
            o.matrix_world = m
        dead.matrix_world = m @ Matrix.Translation((0, 0, -long)) @ Matrix.Rotation(math.radians(path([(0, 70), (10, 40), (20, 10), (30, -20), (40, -5), (60, 25)], f)), 4, "Z") @ Matrix.Scale(0.97, 4) @ Matrix.Translation((0, 0.02, -1.6))
    return animate


# --- The fort in ruins ---------------------------------------------------------------------------------------

def stroll(t, hands=None, stride=0.66, **more):
    """A step of someone who walks or runs, his hands where they are wanted."""
    p = B.walk(t, stride)
    if hands:
        p.hands = tuple(q if q is not None else p.hands[k] for k, q in enumerate(hands))
    for key, value in more.items():
        setattr(p, key, value)
    return p


def plumed_helmet(steel, plume):
    """An iron cap that hides its wearer's face down to the mouth, and an upright red plume; it stands on the crown of a
    head at its foot."""
    cap = M.turned([(0.0, 0.2), (0.05, 0.195), (0.1, 0.165), (0.12, 0.11), (0.126, 0.05), (0.127, 0.02), (0.148, 0.006), (0.15, -0.008), (0.127, 0.0), (0.124, -0.06), (0.116, -0.12), (0.112, -0.12)], steel, 28, "cap")
    tuft = M.turned([(0.0, 0.62), (0.012, 0.58), (0.03, 0.47), (0.044, 0.34), (0.04, 0.24), (0.014, 0.185)], plume, 14, "tuft")
    return M.joined([cap, tuft], "helmet")


def armour(steel):
    """A breastplate with its shoulders and the plates over the hips, in the space of a man 1.8 high."""
    body = M.turned([(0.09, 1.53), (0.13, 1.50), (0.20, 1.42), (0.225, 1.30), (0.215, 1.17), (0.185, 1.07), (0.20, 1.03), (0.245, 0.93), (0.285, 0.80), (0.275, 0.80)], steel, 36, "breast")
    body.scale = (1.12, 0.78, 1)
    parts = [body]
    for s in (-1, 1):
        for k in range(3):
            o = M.turned([(0.0, 0.0), (0.05, -0.008), (0.09, -0.035), (0.112, -0.085), (0.105, -0.085)], steel, 24, "shoulder")
            o.location, o.rotation_euler = (s * (0.235 + 0.035 * k), 0, 1.545 - 0.055 * k), (0, s * math.radians(24 + 16 * k), 0)
            parts.append(o)
    return M.joined(parts, "armour")


def haze(colour, thick):
    """Air that hides what is far off: it only gives light and takes it, so it renders without grain."""
    m = bpy.data.materials.new("m_haze")
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    out, both = n.nodes.new("ShaderNodeOutputMaterial"), n.nodes.new("ShaderNodeAddShader")
    dark, light = n.nodes.new("ShaderNodeVolumeAbsorption"), n.nodes.new("ShaderNodeEmission")
    dark.inputs["Color"].default_value, dark.inputs["Density"].default_value = (0, 0, 0, 1), thick
    light.inputs["Color"].default_value, light.inputs["Strength"].default_value = (*S.lin(*colour), 1), thick
    n.links.new(dark.outputs[0], both.inputs[0])
    n.links.new(light.outputs[0], both.inputs[1])
    n.links.new(both.outputs[0], out.inputs["Volume"])
    o = M.box((0, 24, 9), (110, 46, 20), m)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def escra02():
    F.scene_21()
    cam = bpy.context.scene.camera
    # Lighter than the picture: the day comes through the dust.
    M.storm(cam, 0.0, 1.0, 1.35, ((92, 98, 110), (128, 134, 146), (176, 177, 180)))
    M.sun(200, 48, 1.0, (236, 236, 240), 25)
    zero, pitch = cam.location.copy(), cam.rotation_euler.x
    horizon = 0.46 * M.H
    at = lambda px, d, z=0.0: Vector(((px - 480) / 933 * d, d, z))  # noqa: E731
    up = lambda py, d: 2.2 - (py - horizon) / 933 * d  # noqa: E731
    mat = bpy.data.materials.get
    rnd = random.Random(2)
    # What picture 21 has no room for: the walls go on to both sides.
    rough, slate, pale = mat("m_rough_stone"), F.sooty((112, 111, 108), "m_house_21", 0.5), mat("m_pale_21")
    for o in list(bpy.data.objects):
        if o.name.startswith("shape"):
            o.data.materials.clear()
            o.data.materials.append(slate)
        # The film has no beam hanging in at the top, and its second spill of rubble lies lower.
        if o.name.startswith("box") and (o.location - at(61, 5.0, up(63, 5.0))).length < 0.1:
            bpy.data.objects.remove(o)
            continue
        if o.name.startswith("heap") and o.data.vertices[0].co.x > -1.0:
            o.location += Vector((-0.17, 0, -0.42))
        elif o.name.startswith("box") and o.data.materials[0].name == "m_grit" and o.location.x > -0.98:
            o.location += Vector((-0.17, 0, -0.42))
    F.masonry(cam, [(-330, 640), (-330, 40), (-190, 20), (-36, 60), (-36, 640)], 5.4, rough, rnd)
    F.masonry(cam, [(726, 380), (728, 292), (760, 262), (800, 256), (850, 262), (890, 300), (900, 380)], 7.2, rough, rnd)
    F.masonry(cam, [(996, 640), (996, 350), (1060, 338), (1120, 372), (1210, 380), (1330, 420), (1330, 640)], 5.0, rough, rnd)
    pts = [(1008, 80), (1190, 34), (1330, 60), (1700, 110), (1700, 420), (1008, 420)]
    f = [at(px, 13.2, up(py, 13.2)) for px, py in pts]
    M.put(f + [q + Vector((0, 5, 0)) for q in f], [tuple(range(6))] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)], F.sooty((70, 70, 72), "m_near_house", 0.5), "house")
    M.straight_wall(tuple(at(-420, 21)[:2]), tuple(at(62, 25.5)[:2]), -0.3, [(0, 6.4), (0.5, 6.4), (0.52, 5.9), (0.7, 6.3), (1, 6.5)], pale, 1.4)
    # The film's tower stands higher than the picture's; the foot of the turret by the breach.
    M.round_tower(at(492, 33.0, -0.3), 1.72, up(-34, 33.0), pale, 0, 0.05, 0.3, 1.5)
    M.round_tower(at(98, 13.5, -0.3), 0.40, up(158, 13.5) + 0.4, mat("m_turret"), 0, lip=0.0)
    t = M.Timber()
    a, b = at(-400, 20.6, 6.5), at(76, 25.0, 6.5)
    for k in range(23):
        q = a.lerp(b, k / 22)
        t.pole(q, q + Vector((0, 0, rnd.uniform(0.8, 1.1))), 0.05)
        t.pole(q + Vector((0, 0, 0.95)), a.lerp(b, (k + 1) / 22) + Vector((0, 0, 0.95)), 0.045)
    # The gallery's platforms to both sides of the tower, what holds them up and what has come down from them.
    for (ax, ay), (bx, by), d, w in (((150, 62), (150, 200), 20.5, 0.09), ((192, 84), (400, 84), 21.0, 0.1), ((196, 84), (196, 176), 21.0, 0.08), ((300, 84), (300, 150), 21.0, 0.08), ((262, 84), (372, 48), 20.8, 0.07),
                                     ((516, 84), (694, 86), 21.0, 0.11), ((520, 66), (690, 68), 21.0, 0.045), ((524, 84), (524, 60), 21.0, 0.05), ((604, 84), (604, 60), 21.0, 0.05), ((684, 86), (684, 60), 21.0, 0.05), ((612, 86), (612, 210), 21.0, 0.09),
                                     ((676, 86), (676, 220), 21.0, 0.09), ((640, 212), (688, 130), 20.5, 0.07), ((668, 214), (714, 128), 20.2, 0.08), ((700, 218), (738, 132), 20.4, 0.07), ((200, 180), (290, 104), 20.0, 0.10), ((222, 186), (300, 130), 19.6, 0.08),
                                     ((176, 170), (318, 146), 19.8, 0.07), ((240, 188), (262, 108), 19.9, 0.07), ((600, 214), (740, 206), 20.0, 0.06), ((690, 216), (692, 300), 19.6, 0.08), ((720, 210), (728, 300), 19.4, 0.07)):
        t.pole(at(ax, d, up(ay, d)), at(bx, d, up(by, d)), w)
    t.stand(Q.wood((124, 80, 52), "m_gallery", "z", vary=0.5))
    burnt = Q.wood((74, 50, 36), "m_fallen", "z", vary=0.5)
    for (ax, ay), (bx, by), d, w in (((512, 116), (598, 214), 19.0, 0.95), ((566, 110), (640, 196), 19.2, 0.42), ((486, 128), (540, 208), 19.4, 0.3)):
        M.bar(at(ax, d, up(ay, d)), at(bx, d, up(by, d)), w, burnt)
    M.straight_wall(tuple(at(500, 24.5)[:2]), tuple(at(740, 25.5)[:2]), -0.3, [(0, up(120, 24.5)), (0.3, up(98, 24.5)), (0.62, up(104, 24.5)), (0.7, up(150, 24.5)), (0.86, up(168, 24.5)), (1, up(204, 25.5))], pale, 0.9)
    F.masonry(cam, [(176, 350), (182, 200), (222, 184), (262, 190), (318, 186), (338, 200), (344, 350)], 13.6, mat("m_light_stone"), rnd, 0.4, 0.14, 0.4)
    # The stump of a wall that one fights on, a heap under the other's feet.
    F.masonry(cam, [(212, 350), (216, 262), (250, 251), (330, 253), (392, 256), (452, 252), (480, 272), (486, 300), (512, 318), (516, 350)], 11.7, mat("m_light_stone"), rnd, 0.3, 0.13, 0.5)
    for _ in range(60):
        x, z = rnd.uniform(-1, 1), rnd.uniform(0, 1)
        q = Vector((3.05 + 1.5 * x, 8.9 - 1.3 * (1 - z) + rnd.uniform(-0.2, 0.2), 0.1 + 1.25 * z * (1 - 0.35 * x * x)))
        M.soft(M.box(q, (rnd.uniform(0.3, 0.7), rnd.uniform(0.3, 0.6), rnd.uniform(0.25, 0.5)), rough, (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 3))), 0.02)
    brick = Q.simple((150, 78, 48), 0.95, 0.1, "m_brick", 0.45, 8.0, 0.6)
    for _ in range(90):
        q = at(rnd.gauss(430, 46), rnd.gauss(8.6, 0.7), 0.0)
        M.box(q + Vector((0, 0, rnd.uniform(0.02, 0.2))), (0.24, 0.12, 0.08), brick, (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 3)))
    # The gun's wheel one has fallen by.
    iron, oak = Q.metal((96, 102, 112), 0.5, "m_tyre", 0.4), Q.wood((112, 112, 110), "m_wheel_21", "x", vary=0.3)
    hub, big = Vector(((474 - 480) / 933 * 4.0, 4.0, 0.82)), 1.0
    wheel = [M.turned([(0.235, -0.03), (0.275, -0.03), (0.275, 0.03), (0.235, 0.03), (0.235, -0.03)], iron, 40, "tyre"), M.turned([(0.0, 0.07), (0.05, 0.06), (0.07, 0.0), (0.05, -0.06), (0.0, -0.07)], iron, 20, "hub")]
    for k in range(10):
        a = TAU * k / 10
        wheel.append(M.bar((0.05 * math.cos(a), 0.05 * math.sin(a), 0), (0.25 * math.cos(a), 0.25 * math.sin(a), 0), 0.036, oak))
    for o in wheel:
        for m in list(o.modifiers):
            o.modifiers.remove(m)
    w = M.joined(wheel, "wheel")
    w.location, w.rotation_euler, w.scale = hub, (math.radians(74), math.radians(8), math.radians(-14)), (big,) * 3
    M.bar(hub + Vector((-0.07, 0.07, 0)), hub + Vector((0.9, 1.6, 0.1)), 0.13, burnt)
    # Dust in the court and over the walls, and the air full of it.
    for px, d, r0, r1, high, lean, seed, thick in ((540, 11.5, 0.9, 1.9, 4.6, (0.9, 0.4), 31, 0.30), (430, 16.0, 1.2, 2.6, 6.5, (-0.6, 0.6), 32, 0.22), (800, 17.0, 1.3, 2.6, 8.0, (0.8, 0.5), 33, 0.45), (-60, 9.5, 0.8, 1.9, 4.6, (0.6, 0.3), 34, 0.3),
                                                  (940, 7.4, 0.9, 1.9, 4.2, (-0.5, 0.4), 35, 0.42), (640, 6.4, 0.6, 1.3, 1.9, (0.5, 0.2), 36, 0.42), (860, 4.6, 0.5, 1.1, 1.5, (-0.4, 0.2), 37, 0.30)):
        F.plume(at(px, d, -0.1), r0, r1, high, lean, seed, (164, 166, 168), thick * 0.95, 1.2, 0.8, 0.6, 15, 0.8, 0.34)
    haze((142, 144, 148), 0.015)
    blade = lambda: M.joined([flat([(-0.02, 0.1), (-0.018, 0.86), (0.0, 0.95), (0.018, 0.86), (0.02, 0.1)], Q.metal((176, 184, 196), 0.25, "m_blade", 0.1), 0.01), flat([(-0.09, 0.08), (0.09, 0.08), (0.09, 0.105), (-0.09, 0.105)], iron, 0.03)] +  # noqa: E731
                             rod((0, 0, -0.03), (0, 0, 0.09), 0.014, oak), "sword")
    swords = [blade(), blade(), blade(), blade()]
    club = M.turned([(0.0, 0.0), (0.016, 0.0), (0.018, 0.4), (0.045, 0.7), (0.05, 0.8), (0.03, 0.86), (0.0, 0.87)], mat("m_beam_near"), 14, "club")
    spear = M.joined(rod((0, 0, 0), (0, 0, 2.0), 0.014, mat("m_beam_near")) + [flat([(0, 2.25), (0.035, 2.08), (0, 2.0), (-0.035, 2.08)], iron, 0.02)], "spear")
    steel = Q.metal((34, 35, 40), 0.42, "m_iron_cap", 0.35)
    helmet, plates = plumed_helmet(steel, Q.simple((176, 40, 30), 0.9, name="m_plume", vary=0.45, scale=30)), armour(steel)
    moving = Moving()
    native = {"skin": (138, 88, 58), "cloth": (150, 128, 92), "hair": (22, 18, 18), "belt": (120, 60, 40), "boot": (120, 78, 52)}

    def hold(o, m, hand, tip):
        """A blade from a man's hand to a point of his own space."""
        a, b = m @ Vector(hand), m @ Vector(tip)
        o.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()

    def animate(f, t):
        dx, turn = path([(0, (-2.55, 22.3)), (12, (-1.75, 15.8)), (24, (-0.9, 8.8)), (35, (-0.12, 1.9)), (47, (0.75, -6.5)), (60, (1.55, -14.0))], f)
        cam.location = zero + Vector((dx, 0, 0))
        cam.rotation_euler = (pitch, 0, -math.radians(turn))
        F.burn(t, 0.4)
        with moving:
            # The defender in his armour, on the heap behind the wall: he comes along it, then stands and looks about him.
            look = 26 * math.sin(t * 1.5)
            x = path([(0, 0.75), (6, 0.6), (22, 0.13), (36, 0.0), (44, -0.12), (60, -0.4)], f)
            going = 1 - smooth((f - 16) / 12)
            p = stroll(0.75 * t, ((-0.42, -0.14, 0.98), (0.42, -0.12, 0.98)), 0.12 + 0.42 * going, lean=3 + 2 * math.sin(t * 2.2), twist=8 * math.sin(t * 1.3), head=(4, look, 0), elbows=((-1, 0.5, 0), (1, 0.5, 0)))
            o = B.man(p, {"shirt": (22, 22, 26), "cloth": (40, 30, 26), "skin": (74, 54, 46)}, "sleeves", fine=0.013, seed=3, hair=False, bulk=1.15)
            m = B.stand(o, Vector((3.0 + x, 8.2, 1.58)), -14 - 34 * going, 1.86).matrix_world
            helmet.matrix_world = m @ Matrix.Translation((0, 0.0, 1.70)) @ Matrix.Rotation(math.radians(look), 4, "Z")
            plates.matrix_world = m @ Matrix.Translation((0, 0, p.pelvis.z - 0.95)) @ Matrix.Rotation(math.radians(p.twist), 4, "Z")
            # One in blue who gives way before him, and falls.
            down = smooth((f - 18) / 11)
            q = Vector((1.6, 7.9, 0.95)).lerp(Vector((2.3, 7.8, 0.75)), min(1.0, f / 26))
            p = stroll(-0.9 * t, ((-0.36, -0.36, 1.32 - 0.4 * down), (0.44, 0.1, 1.2)), 0.5 * (1 - down), lean=-10 - 22 * down, grip=(True, False), head=(-8, 0, 0))
            o = B.man(p, {"shirt": (62, 78, 112), "cloth": (52, 54, 66), "boot": (196, 196, 194)}, "sleeves", fine=0.014, seed=14)
            m = B.stand(o, q - Vector((0, 0, 0.25 * down)), 78, 1.8, Matrix.Rotation(math.radians(-62 * down), 4, "X")).matrix_world
            hold(swords[3], m, (-0.36, -0.36, 1.32 - 0.4 * down), (-0.4, -0.95, 1.75 - 0.5 * down))
            # The one in white on the broken wall, giving ground.
            x = path([(0, -0.4), (24, 0.0), (36, 0.0), (48, 0.45), (60, 0.85)], f)
            lift = 0.5 + 0.5 * math.sin(t * 5.0)
            hand, tip = (-0.42, -0.28, 1.15 + 0.35 * lift), (-0.95, -0.75, 1.35 + 0.8 * lift)
            o = B.man(stroll(0.5 * t, (hand, (0.45, 0.2, 1.35)), 0.4, twist=20, grip=(True, False)), {"shirt": (206, 206, 214), "cloth": (50, 52, 62), "hat": (96, 66, 100)}, "sleeves", hat="kerchief", fine=0.013, seed=5)
            m = B.stand(o, at(345, 11.4, up(252, 11.4)) + Vector((x, 0, 0)), 62, 2.28).matrix_world
            hold(swords[0], m, hand, tip)
            # He who has come down by the wheel: on his knees with his back to us, one hand on it, his sword up at last.
            rise = smooth((f - 34) / 8)
            wave = math.sin(t * 4.2)
            left = (0.36, -0.16, 0.62)
            back = Vector((-0.5, 0.05, 0.34)).lerp(Vector((-0.16, -0.42, 1.0 + 0.05 * wave)), rise)
            o = B.man(B.Pose(pelvis=(0, 0.05, 0.3), lean=26 - 10 * rise + 2 * wave, side=-8 + 8 * rise, head=(-8, 10 * wave, 0), hands=(back, left), feet=((-0.2, 0.55, 0.0), (0.18, 0.6, 0.0)), knees=((-0.4, -1, 0), (0.4, -1, 0)), toes=(180, 180), grip=(True, False)),
                      {"shirt": (44, 52, 74), "cloth": (46, 44, 46), "skin": (208, 122, 84)}, "vest", fine=0.009, seed=6)
            m = B.stand(o, Vector((-0.46, 4.4, 0.42)), 178, 1.58).matrix_world
            hold(swords[1], m, back, back + Vector((0.08 * wave, -0.1, 1.0)) if rise > 0.02 else back + Vector((-0.9, -0.3, -0.1)))
            # The natives in the court: one with a spear before the burnt house, one who comes out from behind the broken
            # wall with his club, one further off, and one who runs through with a sword he has taken.
            jab = math.sin(t * 7)
            q = Vector((path([(0, 2.35), (15, 1.75), (24, 1.8), (40, 2.2), (60, 1.5)], f), 10.2, 0.25))
            hand, aim = (-0.3, 0.02 - 0.14 * jab, 1.62), (-0.24, -0.9, 1.72 + 0.06 * jab)
            o = B.man(stroll(1.1 * t, (hand, (0.36, -0.4 - 0.1 * jab, 1.3)), 0.5, lean=10, grip=(True, False)), native, None, legs="knee", fine=0.012, seed=8)
            m = B.stand(o, q, -58, 1.8).matrix_world
            a = m @ Vector(hand)
            spear.matrix_world = Matrix.Translation(a) @ (m @ Vector(aim) - a).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Translation((0, 0, -0.95))
            q = Vector((path([(0, -4.4), (28, -2.6), (40, -1.7), (60, -1.15)], f), 9.4, 0.35))
            up_he = 0.5 + 0.5 * math.sin(t * 5.5)
            hand = (-0.34, -0.12, 1.55 + 0.45 * up_he)
            o = B.man(stroll(1.25 * t + 0.4, (hand, (0.4, -0.3, 1.1)), 0.6, lean=14, grip=(True, False)), {**native, "skin": (164, 92, 60), "cloth": (120, 60, 44)}, None, legs="knee", fine=0.012, seed=9)
            m = B.stand(o, q, 52, 1.76).matrix_world
            hold(club, m, hand, (hand[0], hand[1] - 0.3, hand[2] + 0.7))
            q = at(620, 16.0).lerp(at(520, 15.0), f / 60)
            B.stand(B.man(stroll(1.2 * t + 0.1, ((-0.34, -0.1, 2.0), None), 0.7, lean=8), native, None, legs="knee", fine=0.015, seed=19), q, -70, 1.8)
            q = at(455, 17.0).lerp(at(590, 15.0), f / 60)
            hand = (-0.34, -0.3, 1.5 + 0.3 * math.sin(t * 6))
            o = B.man(stroll(1.2 * t + 0.2, (hand, None), 0.7, lean=6, grip=(True, False)), {"shirt": (120, 42, 36), "cloth": (60, 54, 50)}, "sleeves", hat="wide", fine=0.015, seed=10)
            m = B.stand(o, q, 60, 1.78).matrix_world
            hold(swords[2], m, hand, (hand[0], hand[1] - 0.55, hand[2] + 0.75))
            # One lies in the rubble.
            B.stand(B.man(B.Pose(pelvis=(0, 0, 0.95), hands=((-0.62, -0.1, 1.75), (0.5, -0.1, 0.9)), feet=((-0.2, -0.05, 0.02), (0.16, 0.06, 0.05)), head=(-10, 50, 0), side=6), {"shirt": (150, 146, 136), "cloth": (70, 76, 92)}, "sleeves", fine=0.013, seed=12),
                    at(560, 8.6, 0.2) + Vector((-0.9, 0, 0)), 0, 1.78, Matrix.Rotation(math.radians(112), 4, "Z") @ Matrix.Rotation(math.radians(86), 4, "X"))
    return animate


def rod(a, b, r, material):
    """A straight stick."""
    t = V.Parts()
    t.tube("wood", [a, b], r, 8)
    return t.done({"wood": material}, Matrix.Identity(4), {})


# --- The plague ----------------------------------------------------------------------------------------------

def cobbles():
    """A lane's round stones, wet between them."""
    n = S.Net("m_cobbles", 0.6, 0.5)
    pos = n.where()
    bent = n.node("VectorMath", pos, n.times(n.node("CombineXYZ", n.noise(pos, 3.0, 2), n.noise(pos, 3.4, 2), 0.0).outputs[0], 0.12), operation="ADD").outputs[0]
    v = n.t.nodes.new("ShaderNodeTexVoronoi")
    v.feature = "DISTANCE_TO_EDGE"
    v.inputs["Scale"].default_value = 7.0
    n.put(v.inputs["Vector"], n.node("Mapping", bent, None, None, (1.0, 0.8, 0.0)).outputs[0])
    w = n.t.nodes.new("ShaderNodeTexVoronoi")
    w.inputs["Scale"].default_value = 7.0
    n.put(w.inputs["Vector"], n.node("Mapping", bent, None, None, (1.0, 0.8, 0.0)).outputs[0])
    round_ = n.span(v.outputs["Distance"], 0.0, 0.22, 0.0, 1.0)
    fine, dirt = n.noise(pos, 22.0, 4, 0.7), n.noise(pos, 0.8, 4, 0.6)
    c = n.times(S.lin(104, 106, 102), n.span(n.node("SeparateColor", w.outputs["Color"]).outputs[0], 0.0, 1.0, 0.5, 1.25))
    c = n.times(n.times(c, n.span(fine, 0.3, 0.7, 0.6, 1.3)), n.span(round_, 0.0, 0.5, 0.2, 1.0))
    c = n.mix(n.span(dirt, 0.45, 0.66, 0.0, 0.8), c, n.times(S.lin(58, 52, 42), n.span(fine, 0.3, 0.7, 0.5, 1.5)))
    n.bump(n.math("ADD", n.math("POWER", round_, 0.5), n.math("MULTIPLY", fine, 0.25)), 1.0, 0.05)
    return n.done(c)


def rubble(colour, name, high=0.12):
    """A wall of thin split stones laid without mortar: torn edges, dark hollows between. "side" as Q.stone's."""
    n = S.Net(name, 0.95, 0.05)
    side = n.colour_of("side")
    bent = n.node("VectorMath", side, n.times(n.node("CombineXYZ", 0.0, n.noise(side, 1.5, 3), 0.0).outputs[0], 0.3), operation="ADD").outputs[0]
    torn = n.noise(bent, 1.0, 6, 0.62, (1.1, 1.0 / high, 1.0))
    fine, stain = n.noise(side, 24.0, 4, 0.7), n.noise(side, 0.7, 4, 0.6)
    ridge = n.math("ABSOLUTE", n.math("SUBTRACT", torn, 0.5))
    face = n.span(ridge, 0.0, 0.085, 0.0, 1.0)
    c = n.times(S.lin(*colour), n.span(torn, 0.32, 0.68, 0.62, 1.4))
    c = n.times(n.times(c, n.span(fine, 0.3, 0.7, 0.7, 1.25)), n.span(stain, 0.3, 0.7, 0.72, 1.15))
    c = n.times(c, n.span(face, 0.0, 0.7, 0.16, 1.0))
    n.bump(n.math("ADD", n.math("ADD", n.math("MULTIPLY", n.math("POWER", face, 0.6), 1.2), n.math("MULTIPLY", torn, 1.6)), n.math("MULTIPLY", fine, 0.2)), 1.0, 0.07)
    return n.done(c)


def cross(at, size, red, thick=0.05):
    """The plague's red cross, painted in two strokes on a wall whose face is the plane of `at`'s own x and z."""
    a = M.joined([M.box((0, 0, 0), (size, 0.012, thick), red, (0, math.radians(27), 0)), M.box((0, 0.004, 0), (size * 0.92, 0.012, thick), red, (0, math.radians(-38), 0))], "cross")
    a.matrix_world = at
    return a


def cart(at, yaw, wood):
    """A hand cart on two wheels, its bed towards +x, its shafts out before it."""
    parts = []
    for y in (-0.56, 0.56):
        parts.append(M.turned([(0.46, -0.035), (0.53, -0.035), (0.53, 0.035), (0.46, 0.035), (0.46, -0.035)], wood, 36, "tyre", False))
        parts.append(M.turned([(0.0, 0.09), (0.06, 0.08), (0.08, 0.0), (0.06, -0.08), (0.0, -0.09)], wood, 14, "hub"))
        for o in parts[-2:]:
            o.matrix_world = Matrix.Translation((0, y, 0.53)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        for k in range(10):
            a = TAU * k / 10
            parts.append(M.bar((0.05 * math.cos(a), y, 0.53 + 0.05 * math.sin(a)), (0.48 * math.cos(a), y, 0.53 + 0.48 * math.sin(a)), 0.045, wood))
    parts.append(M.bar((0, -0.6, 0.53), (0, 0.6, 0.53), 0.08, wood))
    parts.append(M.box((0.1, 0, 0.66), (1.9, 0.86, 0.06), wood))
    for y in (-0.42, 0.42):
        parts += [M.bar((-0.9, y, 0.62), (1.95, y * 0.8, 0.6), 0.07, wood), M.bar((-0.85, y, 0.92), (1.05, y, 0.92), 0.05, wood)]
        for x in (-0.8, -0.35, 0.1, 0.55, 1.0):
            parts.append(M.bar((x, y, 0.64), (x, y, 0.92), 0.045, wood))
    for x in (-0.85, 1.05):
        parts.append(M.box((x, 0, 0.8), (0.04, 0.84, 0.26), wood))
    for o in parts:
        for m in list(o.modifiers):
            o.modifiers.remove(m)
    o = M.joined(parts, "cart")
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    return o


def board(a, b, wide, material, out, thick=0.045, near=0.0):
    """A plank nailed over a door from a to b; out is the wall's way out, near how far off it the plank lies."""
    a, b, out = Vector(a), Vector(b), Vector(out).normalized()
    way = (b - a).normalized()
    o = M.box((0, 0, 0), ((b - a).length, thick, wide), material)
    up = way.cross(out).normalized()
    c = (a + b) / 2 + out * near
    o.matrix_world = Matrix(((way.x, -out.x, up.x, c.x), (way.y, -out.y, up.y, c.y), (way.z, -out.z, up.z, c.z), (0, 0, 0, 1)))
    return M.soft(o, 0.008)


def escra03():
    cam = M.view((0, 0, 1.5), 35, 0.54)
    O.sky(M.SKY, cam, 0.18, 0.62, 0.12, tone=(0.27, 0.30, 0.36), haze=(34, 42, 60), haze_height=0.10, haze_most=0.8, light=0.20, low=(70, 84, 112), high=(84, 104, 150))
    moon = M.sun(86, 47, 2.9, (246, 238, 216), 0.6)
    M.sun(190, 30, 0.16, (190, 206, 240), 30)
    rnd = random.Random(3)
    M.terrain(-9, 9, -9, 24, 0.12, lambda X, Y: 0.035 * M.rumple(X, Y, 1.6, 5) + 0.03 * np.abs(X), cobbles())
    # The low house: laid flat stones, its near end in the dark, a shingled roof.
    flags = rubble((162, 150, 130), "m_flags")
    M.straight_wall((-2.2, 0.7), (-2.2, 7.9), -0.2, [(0, 2.78), (1, 2.78)], flags, 0.3)
    dim = Q.stone((84, 78, 70), (0.5, 0.16), 0.03, "m_dim_stone", 1.2)
    M.put([(-2.06, 0.55, -0.2), (-6.7, 0.55, -0.2), (-6.7, 0.55, 2.78), (-4.4, 0.55, 3.66), (-2.06, 0.55, 2.78)], [(0, 1, 2, 3, 4)], dim, "gable", points={"side": [(0, 0, 0), (4.6, 0, 0), (4.6, 3, 0), (2.3, 3.8, 0), (0, 3, 0)]})
    M.put([(-2.06, 8.04, -0.2), (-6.7, 8.04, -0.2), (-6.7, 8.04, 2.78), (-4.4, 8.04, 3.66), (-2.06, 8.04, 2.78)], [(0, 1, 2, 3, 4)], dim, "gable", points={"side": [(0, 0, 0), (4.6, 0, 0), (4.6, 3, 0), (2.3, 3.8, 0), (0, 3, 0)]})
    shingle = Q.wood((112, 74, 54), "m_shingle", "x", (0.17, "y"), 0.45, wear=0.7)
    for s in (1, -1):
        o = M.box((0, 0, 0), (2.62, 7.8, 0.07), shingle)
        o.location, o.rotation_euler = (-4.4 + s * 1.21, 4.3, 3.27), (0, s * math.radians(20.5), 0)
    # What stands behind it: the high plastered wall, the timbers of its gallery, a pale round tower at its end.
    plaster = F.sooty((178, 178, 176), "m_plaster_3", 0.16, 1.6)
    beam, dark = Q.wood((92, 66, 50), "m_beam_3", "z", vary=0.45), Q.simple((18, 17, 17), 0.95, name="m_dark_3")
    line = [Vector((-7.6, -6.0, 0)), Vector((-7.6, 1.8, 0)), Vector((-7.3, 10.0, 0)), Vector((-3.9, 14.2, 0))]
    t = M.Timber()
    for a, b in zip(line, line[1:]):
        M.straight_wall(tuple(a[:2]), tuple(b[:2]), -0.2, [(0, 7.3), (1, 7.3)], plaster, 0.4)
        way = (b - a).normalized()
        out = Vector((way.y, -way.x, 0))
        n = int((b - a).length / 1.05)
        for k in range(n + 1):
            q = a.lerp(b, k / n) + out * 0.2
            t.pole(q + Vector((0, 0, 7.05)), q + out * 0.85 + Vector((0, 0, 7.05)), 0.075)
            t.pole(q + Vector((0, 0, 6.25)), q + out * 0.72 + Vector((0, 0, 6.98)), 0.065)
            t.pole(q + out * 0.78 + Vector((0, 0, 7.1)), q + out * 0.78 + Vector((0, 0, 8.0)), 0.045)
        for off, z, r in ((0.8, 7.16, 0.09), (0.45, 7.16, 0.09), (0.78, 7.6, 0.04), (0.78, 8.0, 0.045)):
            t.pole(a + out * off + Vector((0, 0, z)), b + out * off + Vector((0, 0, z)), r)
    t.stand(beam)
    M.bar((-5.0, 3.2, 3.2), (-5.0, 3.2, 7.4), 0.34, Q.wood((150, 142, 128), "m_post_3", "z", vary=0.35))
    M.round_tower((-3.2, 14.6, -0.2), 0.72, 11.0, plaster, 0, lip=0.0)
    # The tall stone house down the lane, a crenellated wall and its tower behind.
    ashlar = Q.stone((104, 110, 100), (0.55, 0.3), 0.025, "m_ashlar_3", 0.9)
    c, r, l = Vector((-1.63, 12.5, 0)), Vector((0.571, 0.821, 0)), Vector((-0.821, 0.571, 0))
    M.straight_wall(tuple(c[:2]), tuple((c + r * 6.7)[:2]), -0.2, [(0, 5.05), (1, 5.05)], ashlar, 0.3)
    M.straight_wall(tuple(c[:2]), tuple((c + l * 5.5)[:2]), -0.2, [(0, 5.05), (1, 5.05)], ashlar, 0.3)
    out_r, out_l = Vector((r.y, -r.x, 0)), Vector((-r.x, -r.y, 0))
    o = M.put([c + out_r * 0.4 + out_l * 0.4 + Vector((0, 0, 5.05)), c + r * 7 + out_r * 0.4 + Vector((0, 0, 5.05)), c + r * 7 + l * 6 + Vector((0, 0, 5.3)), c + l * 6 + out_l * 0.4 + Vector((0, 0, 5.05)), c + r * 3 + l * 3 + Vector((0, 0, 6.2))],
              [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], Q.simple((40, 36, 34), 0.9, name="m_roof_3", vary=0.4), "roof")
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.12
    door, shade = Q.wood((84, 46, 32), "m_door_3", "z", (0.17, "x"), 0.35), Q.simple((22, 24, 28), 0.5, 0.4, "m_pane_3", 0.3)
    yaw = math.atan2(r.y, r.x)
    for u, z, w, h, m in ((1.75, 0.95, 1.0, 2.0, door), (4.2, 1.35, 0.55, 0.95, shade), (4.2, 3.75, 0.7, 1.0, door), (1.75, 3.75, 0.6, 0.95, shade)):
        M.box(c + r * u + out_r * 0.16 + Vector((0, 0, z)), (w + 0.2, 0.05, h + 0.2), Q.simple((72, 74, 68), 0.9, name="m_frame_3", bump=0.5), yaw)
        M.box(c + r * u + out_r * 0.19 + Vector((0, 0, z)), (w, 0.05, h), m, yaw)
    for u, z in ((1.2, 1.35), (1.2, 3.7), (3.0, 3.7)):
        q = c + l * u + out_l * 0.17 + Vector((0, 0, z))
        M.box(q, (0.62, 0.06, 1.15), Q.simple((120, 116, 104), 0.9, name="m_frame_4", bump=0.5), yaw + math.pi / 2)
        M.box(q + out_l * 0.03, (0.42, 0.06, 0.95), shade, yaw + math.pi / 2)
    black = Q.stone((52, 52, 54), (0.6, 0.3), 0.03, "m_black_3", 0.8)
    M.straight_wall((-6.0, 19.5), (14.0, 31.0), -0.2, [(0, 8.3), (1, 8.9)], black, 0.8, 0.55)
    M.straight_wall((3.9, 24.0), (7.2, 25.9), -0.2, [(0, 7.5), (1, 7.5)], black, 3.0, 0.6)
    t = M.Timber()
    a, b = Vector((-6.0, 19.2, 8.6)), Vector((14.0, 30.7, 9.2))
    for k in range(21):
        q = a.lerp(b, k / 20)
        t.pole(q, q + Vector((0, 0, 0.95)), 0.035)
    for z in (0.5, 0.95):
        t.pole(a + Vector((0, 0, z)), b + Vector((0, 0, z)), 0.035)
    t.stand(dark)
    # The shed on the right: boards, its roof rising from the lane; it lets the moon through to the house.
    planks = Q.wood((92, 86, 78), "m_planks_3", "y", (0.24, "z"), 0.45, wear=0.7)
    shed = [M.box((1.08, 1.92, 0.95), (0.12, 4.45, 2.3), planks), M.box((2.6, -0.32, 1.2), (3.2, 0.12, 2.8), Q.simple((66, 64, 60), 0.95, name="m_shed_end", vary=0.4)), M.box((2.6, 4.15, 1.2), (3.2, 0.12, 2.8), planks)]
    roof = M.box((0, 0, 0), (3.4, 5.2, 0.09), Q.wood((58, 44, 36), "m_shed_roof", "x", (0.2, "y"), 0.4))
    roof.location, roof.rotation_euler = (2.3, 1.9, 2.72), (0, math.radians(-21), 0)
    shed.append(roof)
    post = Q.wood((120, 112, 98), "m_shed_post", "z", vary=0.4)
    for y in (0.1, 1.25, 2.35, 3.3, 4.12):
        shed.append(M.box((0.98, y, 0.95), (0.09, 0.13, 2.25), post))
    rust = Q.wood((110, 46, 32), "m_rust", "z", vary=0.4)
    shed.append(M.bar((0.93, 3.75, 1.95), (0.93, 2.7, 0.3), 0.14, rust))
    shed.append(M.bar((0.93, 2.6, 0.55), (0.93, 1.3, 0.1), 0.12, post))
    red = Q.simple((176, 14, 14), 0.6, 0.3, "m_red_cross", 0.25, 30, 0.2)
    shed.append(cross(Matrix.Translation((0.96, 1.75, 1.62)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), 0.55, Q.simple((92, 20, 16), 0.8, name="m_old_red", vary=0.5), 0.09))
    for o in shed:
        o.visible_shadow = False
    # The boarded door in the low house, its cross.
    pale, brown = Q.wood((166, 116, 84), "m_board_pale", "x", vary=0.35), Q.wood((108, 88, 72), "m_board_grey", "x", vary=0.4)
    M.box((-2.04, 2.65, 0.9), (0.04, 1.5, 1.95), Q.wood((42, 32, 28), "m_dead_door", "z", (0.2, "y"), 0.4))
    out = (1, 0, 0)
    face = Matrix.Rotation(math.pi / 2, 4, "Z")
    cross(Matrix.Translation((-1.99, 2.62, 1.62)) @ face, 0.62, red, 0.07)
    board((-1.95, 1.95, 1.08), (-1.95, 3.75, 1.78), 0.24, pale, out, near=0.02)
    board((-1.95, 1.75, 1.62), (-1.95, 3.55, 0.62), 0.3, brown, out, near=0.08)
    board((-1.95, 1.2, 0.08), (-1.95, 3.6, 0.62), 0.27, pale, out, near=0.05)
    board((-1.95, 1.4, 0.92), (-1.95, 1.95, 0.98), 0.26, pale, out)
    # The near wall that the film begins on: green old stone, its door boarded and marked.
    a, b = Vector((-0.30, -7.1, 0)), Vector((-1.28, -3.18, 0))
    way = (b - a).normalized()
    out = Vector((way.y, -way.x, 0))
    green = Q.stone((160, 166, 138), (0.36, 0.27), 0.016, "m_green_stone", 1.7)
    M.straight_wall(tuple((a - out * 0.35)[:2]), tuple((b - out * 0.35)[:2]), 0.0, [(0, 5.6), (1, 5.6)], green, 0.7)
    turn = math.atan2(way.y, way.x)
    face = Matrix.Rotation(turn, 4, "Z")
    d0 = Vector((-0.80, -5.17, 0))
    on = lambda u, z, off=0.0: d0 + way * u + out * off + Vector((0, 0, z))  # noqa: E731
    M.box(on(0.5, 1.95, 0.0), (1.0, 0.06, 2.15), Q.wood((92, 92, 88), "m_near_door", "z", (0.24, "x"), 0.4), turn)
    M.box(on(0.5, 2.78, 0.02), (1.0, 0.06, 0.45), Q.simple((132, 132, 128), 0.9, name="m_transom_3", bump=0.4), turn)
    cut = Q.simple((186, 190, 160), 0.95, 0.1, "m_quoin", 0.35, 9.0, 0.9)
    for k in range(8):
        for u in (-0.13, 1.13):
            M.soft(M.box(on(u, 0.95 + 0.27 * k, 0.02), (0.24 + 0.08 * (k % 2), 0.12, 0.25), cut, turn + rnd.uniform(-0.03, 0.03)), 0.03)
    for k in range(6):
        M.soft(M.box(on(-0.05 + 0.22 * k, 3.13, 0.02), (0.2, 0.12, 0.26), cut, turn), 0.03)
    for u, z0, z1, w in ((1.56, 2.2, 4.6, 0.2), (-0.9, 2.55, 4.6, 0.3)):
        M.box(on(u, (z0 + z1) / 2, 0.01), (w, 0.06, z1 - z0), dark, turn)
        M.soft(M.box(on(u, z0 - 0.04, 0.05), (w + 0.12, 0.2, 0.1), cut, turn), 0.02)
    board(on(-0.28, 2.66), on(1.2, 2.34), 0.2, pale, out, near=0.09)
    board(on(-0.3, 1.98), on(1.24, 1.98), 0.2, pale, out, near=0.07)
    board(on(-0.22, 2.0), on(1.14, 1.34), 0.24, brown, out, near=0.13)
    cross(Matrix.Translation(on(0.46, 2.3, 0.045)) @ face, 0.42, red)
    M.box(on(0.4, 0.3, 0.5), (5.0, 1.4, 0.62), dark, turn)
    # Cases before the house's dark end, a cask by the shed.
    M.chest_crate(Vector((-2.35, -0.25, 0)), (0.95, 0.8, 0.95), 12, (176, 98, 56))
    M.chest_crate(Vector((-2.45, -0.25, 0.97)), (0.44, 0.4, 0.68), -8, (206, 132, 66))
    M.cask(Vector((0.72, 0.35, 0)), 0.29, 0.82, (112, 44, 34))
    M.chest_crate(Vector((-2.9, 9.1, 0)), (0.8, 0.7, 0.9), 20, (120, 66, 44))
    # The dead: one sewn up and one as he fell, both against the wall; two more in the lane, others on the cart.
    linen = Q.simple((206, 194, 164), 0.95, 0.05, "m_linen", 0.22, 14.0, 0.7)
    sat = B.shroud(1.05, 2, 1.72, linen)
    sat.matrix_world = Matrix.Translation((-0.42, 5.05, 0.0)) @ Matrix.Rotation(math.radians(184), 4, "Z")
    o = B.man(B.Pose(pelvis=(0, 0.08, 0.13), lean=-20, side=6, head=(66, 14, 14), hands=((-0.34, -0.12, 0.06), (0.26, -0.36, 0.08)), feet=((-0.16, -0.86, 0.02), (0.1, -0.84, 0.02)), knees=((-0.1, 0, 1), (0.1, 0, 1)), toes=(-30, 25)),
              {"shirt": (62, 88, 156), "cloth": (52, 58, 82), "skin": (176, 150, 128), "hat": (44, 34, 30)}, "sleeves", hat="cap", fine=0.01, seed=4)
    B.stand(o, (-1.86, 4.05, 0.02), 84, 1.74)
    lying = B.shroud(0.0, 5, 1.75, linen)
    lying.matrix_world = Matrix.Translation((0.62, 8.35, 0.02)) @ Matrix.Rotation(math.radians(4), 4, "Z")
    o = B.man(B.Pose(hands=((-0.5, -0.1, 1.5), (0.36, -0.1, 0.8)), feet=((-0.18, -0.05, 0.03), (0.15, 0.03, 0.0)), head=(0, 40, 0)), {"shirt": (56, 96, 72), "cloth": (70, 60, 52), "skin": (170, 142, 118)}, "sleeves", fine=0.012, seed=8)
    B.stand(o, (1.75, 7.35, 0.16), 0, 1.72, Matrix.Rotation(math.radians(96), 4, "Z") @ Matrix.Rotation(math.radians(-88), 4, "X"))
    bed = cart(Vector((0.94, 10.7, 0.0)), 225, Q.wood((122, 66, 44), "m_cart", "x", vary=0.4)).matrix_world
    for k, (x, y, z) in enumerate(((0.95, -0.2, 0.68), (0.9, 0.2, 0.7))):
        s = B.shroud(0.05, 6 + k, 1.6, linen)
        s.matrix_world = bed @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(180 + 4 * k), 4, "Z") @ Matrix.Scale(0.92, 4)
    # The body he brings: over his shoulder, then on the cart.
    c = B.Clay(0.05)
    c.line([(-0.12, -0.72, 1.3), (-0.14, -0.55, 1.42), (-0.16, -0.3, 1.52), (-0.16, 0.0, 1.57), (-0.16, 0.3, 1.5), (-0.16, 0.6, 1.36), (-0.16, 0.84, 1.24)], [0.1, 0.085, 0.13, 0.14, 0.115, 0.085, 0.07], "bone")
    points, tris, quads, _, _ = c.skin(0.013)
    f0 = B.soft_noise(points * 9 + 3, 6) - 0.5
    body = B.solid("body", points + 0.03 * f0[:, None], tris, quads, linen, {})
    laid = bed @ Matrix.Translation((0.2, 0.05, 1.05)) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(4), 4, "X") @ Matrix.Translation((0.2, -0.05, -1.38))
    moving = Moving()

    def animate(f, t):
        x, y, z, turn = path([(0, (3.6, -7.2, 2.0, 45.0)), (8, (2.5, -5.0, 1.9, 31.5)), (18, (0.9, -2.9, 1.62, 14.5)), (30, (0.45, -1.7, 1.52, 7.0)), (45, (0.2, -0.7, 1.5, 2.5)), (71, (0.0, 0.0, 1.5, 0.0))], f)
        cam.location = (x, y, z)
        cam.rotation_euler.z = math.radians(turn)
        with moving:
            if f >= 18:
                go = smooth((f - 22) / 27)
                at = Vector((-2.75, 8.55, 0)).lerp(Vector((-0.55, 9.3, 0)), go)
                lift, away = smooth((f - 49) / 6), smooth((f - 57) / 6)
                yaw = 104 + 30 * smooth((f - 44) / 6) - 62 * away
                if go < 0.995:
                    pose = B.walk(0.11 * (f - 18), 0.55, lean=11, hands=[(-0.26, -0.3, 1.32), (0.12, -0.34, 1.4)], head=(8, 22, 0))
                else:
                    up = Vector((-0.24, -0.42, 1.36)).lerp(Vector((-0.12, -0.6, 1.22)), lift).lerp(Vector((-0.27, -0.06, 0.88)), away)
                    pose = B.Pose(lean=9 + 14 * lift * (1 - away) - 7 * away, hands=(up, Vector((-up.x, up.y, up.z))), head=(10 + 8 * lift, 0, 0), feet=((-0.12, -0.12, 0), (0.12, 0.1, 0)))
                m = B.stand(B.man(pose, {"shirt": (58, 74, 122), "cloth": (54, 48, 48), "hat": (84, 62, 104), "skin": (176, 140, 112)}, "sleeves", hat="kerchief", fine=0.012, seed=9), at, yaw, 1.78).matrix_world
                k = lift
                (p0, q0, s0), (p1, q1, _) = m.decompose(), laid.decompose()
                p = p0.lerp(p1, k) + Vector((0, 0, 0.16 * math.sin(math.pi * k)))
                body.matrix_world = Matrix.Translation(p) @ q0.slerp(q1, k).to_matrix().to_4x4()
                body.hide_render = False
            else:
                body.hide_render = True
    del moon
    return animate


# --- The burnt yards -----------------------------------------------------------------------------------------

def fence(t, a, b, rnd, high=1.0, gone=0.0, bay=1.45):
    """A yard's fence: posts, two rails, a cross in every bay; gone is the share of its bays that are down."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    n = max(1, round((b - a).length / bay))
    feet = [a.lerp(b, k / n) for k in range(n + 1)]
    for k, p in enumerate(feet):
        t.pole(p - Vector((0, 0, 0.2)), p + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), high * rnd.uniform(0.98, 1.2))), 0.07)
    for p, q in zip(feet, feet[1:]):
        t.pole(p + Vector((0, 0, 0.1)), q + Vector((0, 0, 0.1)), 0.05)
        if rnd.random() < gone:
            continue
        up = Vector((0, 0, high))
        t.pole(p + up, q + up, 0.05)
        t.pole(p + up * 0.08, q + up, 0.038)
        t.pole(p + up, q + up * 0.08, 0.038)


def lattice(t, c, top, wide=0.75):
    """A burnt-out tower: four legs, crossed between."""
    c = Vector((*c, 0))
    leg = lambda i, j, k: c + Vector((i * wide * (1 - 0.35 * k), j * wide * (1 - 0.35 * k), top * k))  # noqa: E731
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        t.pole(leg(i, j, 0), leg(i, j, 1.0), 0.08)
    for k in range(6):
        z0, z1 = k / 6, (k + 1) / 6
        for (i, j), (m, n) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            t.pole(leg(i, j, z0), leg(m, n, z1), 0.045)
            t.pole(leg(m, n, z0), leg(i, j, z1), 0.045)
            t.pole(leg(i, j, z1), leg(m, n, z1), 0.045)


# The yards as corners (x, y), how much of each side is down; the camera's way over them. Both are fitted to where
# the original's fires and fences stand in eight of its frames.
YARDS = (
    (((-8.3, 23.6), (-5.2, 13.4), (-0.5, 14.4), (-3.6, 23.9)), (0.35, 0.0, 0.5, 0.1)),
    (((-0.4, 19.0), (5.2, 23.7), (7.2, 17.8), (1.8, 11.6)), (0.0, 0.1, 0.2, 0.8)),
    (((-14.0, 27.5), (-9.0, 24.9), (-3.8, 30.0), (-9.6, 34.0)), (0.1, 0.35, 0.1, 0.2)),
    (((1.0, 25.6), (3.0, 31.4), (9.0, 29.6), (7.0, 24.0)), (0.1, 0.0, 0.2, 0.6)),
    (((7.4, 29.6), (13.6, 33.0), (16.4, 27.0), (9.6, 23.4)), (0.0, 0.1, 0.2, 0.4)),
    (((1.0, 33.0), (-5.6, 32.4), (-6.2, 38.0), (0.6, 39.2)), (0.0, 0.2, 0.2, 0.1)),
    (((9.0, 14.0), (15.6, 17.4), (18.0, 10.6), (11.4, 7.6)), (0.1, 0.2, 0.2, 0.2)),
    (((4.6, 36.0), (11.0, 38.6), (13.0, 34.4), (6.4, 32.0)), (0.2, 0.2, 0.2, 0.2)),
    (((-13.6, 14.6), (-9.6, 21.4), (-14.6, 24.6), (-18.6, 18.0)), (0.6, 0.1, 0.2, 0.2)),
    (((17.6, 23.0), (22.6, 25.4), (24.6, 19.6), (19.6, 17.4)), (0.1, 0.2, 0.2, 0.2)),
)


def escra05():
    cam = M.view((0, 0, 8.0), 35, 0.0174)
    # The sky ends at the woods: they stand on the rim of the ground that is there.
    M.storm(cam, 0.6, 0.16, 0.10, ((52, 40, 36), (52, 66, 74), (108, 110, 116)))
    M.sun(60, 42, 2.4, (164, 206, 220), 4)
    rnd = random.Random(5)
    mid = Vector((0.0, 24.0))
    land = M.terrain(-34, 34, -8, 56, 0.25, lambda X, Y: 0.10 * M.rumple(X, Y, 2.6, 41) + 0.05 * M.rumple(X, Y, 0.6, 42), Q.land((34, 40, 40), (76, 80, 78), (66, 58, 50), 1.1, 1.0, name="m_field_5", patches=0.4))
    del land
    grey, black = Q.wood((112, 118, 112), "m_rail_5", "z", vary=0.4), Q.wood((26, 24, 25), "m_char_5", "z", vary=0.5)
    t, s = M.Timber(), M.Timber()
    for corners, gone in YARDS:
        for k in range(4):
            fence(t, corners[k], corners[(k + 1) % 4], rnd, rnd.uniform(0.95, 1.15), gone[k])
        # What is left of the house in it, and what fell.
        c = sum((Vector(q) for q in corners), Vector((0, 0))) / 4
        a = rnd.uniform(0, 3)
        u, v = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))
        for _ in range(9):
            q = c + u * rnd.uniform(-2.6, 2.6) + v * rnd.uniform(-2.0, 2.0)
            w = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized() * rnd.uniform(0.8, 2.0)
            z = rnd.uniform(0.08, 0.3)
            s.pole(Vector((*q, z)) - w, Vector((*q, z + rnd.uniform(0, 0.3))) + w, rnd.uniform(0.05, 0.09))
        for i in range(4):
            q = c + u * (i * 1.1 - 1.7) + v * rnd.choice((-1.3, 1.3))
            s.pole((*q, -0.1), (*(q + u * rnd.uniform(-0.2, 0.2)), rnd.uniform(0.9, 2.5)), 0.08)
    for _ in range(110):
        r, a = 25 * math.sqrt(rnd.random()), rnd.uniform(0, TAU)
        q = mid + Vector((math.cos(a), math.sin(a))) * r
        w = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized() * rnd.uniform(0.5, 1.7)
        (t if rnd.random() < 0.6 else s).pole(Vector((*q, 0.12)) - w, Vector((*q, 0.16)) + w, rnd.uniform(0.04, 0.075))
    # Posts still upright: one by the great fire with its arm, others all over, and the towers far off.
    s.pole((-3.0, 18.9, 0), (-3.1, 18.9, 2.3), 0.09)
    s.pole((-3.5, 18.7, 1.9), (-2.4, 19.1, 2.2), 0.07)
    for x, y, h in ((7.1, 17.8, 1.9), (-7.0, 28.6, 2.6), (-7.6, 29.2, 2.2), (-6.7, 29.4, 2.9), (-1.2, 18.6, 1.9), (-0.9, 19.2, 1.5), (3.4, 37.9, 4.2), (-6.4, 13.4, 1.4), (-2.6, 37.4, 3.2), (12.0, 36.6, 3.6), (17.4, 31.0, 3.6), (19.8, 27.6, 3.2), (15.0, 35.4, 3.0), (-9.8, 37.4, 3.4), (21.4, 22.0, 3.8), (-12.6, 33.4, 3.0)):
        t.pole((x, y, 0), (x + rnd.uniform(-0.1, 0.1), y, h), 0.07)
    lattice(t, (7.9, 33.3), 5.4)
    lattice(s, (-8.4, 41.0), 3.8, 0.6)
    lattice(s, (18.6, 34.0), 4.0, 0.6)
    t.stand(grey)
    s.stand(black)
    # The woods round it all, but not where the camera flies.
    pool = M.tree_pool((("broadleaf", (0.5, 0.25, 0.10, 0.2, (0.9, 0.95, 1.0))),))
    for _ in range(420):
        a, r = math.radians(rnd.uniform(-75, 140)), rnd.uniform(20.5, 31)
        q = mid + Vector((math.sin(a), math.cos(a))) * r
        M.again(rnd.choice(pool), (q.x, q.y, -0.1), rnd.uniform(0, TAU), rnd.uniform(2.9, 4.6) * (0.75 + 0.25 * (r - 20) / 10))
    # The fires: (place, breadth, height, how its top is blown).
    fires = [((-4.9, 16.9), 0.85, 4.6, (-0.8, 0.1)), ((-4.4, 16.6), 0.95, 5.2, (0.1, 0.3)), ((-3.9, 16.8), 0.85, 4.8, (0.8, 0.1)), ((-4.5, 17.3), 0.8, 4.4, (0.2, 1.5)),
             ((1.5, 14.9), 1.15, 2.0, (6.0, 1.6)), ((2.6, 14.4), 1.05, 1.7, (5.4, 0.6)), ((3.8, 15.4), 1.0, 2.0, (4.6, 2.0)), ((5.2, 16.0), 0.9, 1.9, (3.6, 1.6)),
             ((-8.6, 28.0), 0.95, 4.2, (0.7, 0.2)), ((-8.0, 27.0), 0.85, 1.7, (5.6, 1.2)), ((-7.2, 27.6), 0.8, 2.2, (5.0, 2.4)),
             ((4.6, 26.0), 0.8, 3.4, (-0.5, 0.2)), ((5.3, 26.2), 0.85, 3.8, (0.7, 0.4)),
             ((10.0, 26.2), 0.9, 2.0, (4.6, 0.8)), ((10.6, 27.0), 0.8, 2.4, (4.0, 1.4)),
             ((-7.0, 28.9), 0.5, 2.6, (0.4, 0.0)), ((-1.2, 18.9), 0.5, 2.6, (0.5, 0.0))]
    for k, ((x, y), r, high, blown) in enumerate(fires):
        F.flame((x, y, 0.0), r, high, k + 1, blown, 0.2 if r < 0.6 else 0.26, 1.15, fine=13)
        F.firelight((x + 0.22 * blown[0], y - 0.6, 1.0), 120 * r * r * (0.3 if r < 0.6 else 1), 0.7)
    way = [(0, (0.0, 0.0, 0.35)), (20, (-3.5, 1.1, -10.2)), (40, (-7.2, 3.1, -21.4)), (55, (-9.7, 4.8, -29.3)), (75, (-12.7, 7.1, -39.6)), (95, (-15.9, 9.8, -50.2)), (115, (-18.8, 12.6, -60.4)), (138, (-21.4, 15.2, -69.4))]

    def animate(f, t):
        x, y, turn = path(way, f)
        cam.location = (x, y, 8.0)
        cam.rotation_euler.z = math.radians(turn)
        F.burn(t, 0.4)
    return animate


# --- The yard ------------------------------------------------------------------------------------------------

def ship_frame(place, pale, planks, stern=True):
    """A ship in frame, its bow to its own +x: keel, ribs with their heads bare, the ribbands that hold them."""
    _, skin, rail = F.bare_hull()
    top = lambda k: 2.75 + 0.5 * max(0.0, 0.35 - k) / 0.35 + 0.2 * max(0.0, k - 0.6) / 0.4  # noqa: E731
    p = M.Timber()
    n = 36
    for i in range(n + 1):
        k = 0.02 + 0.955 * i / n
        high = top(k) / rail(k)
        for s in (-1, 1):
            line = [skin(k, share) for share in np.linspace(0.02, high, 15)]
            head = line[-1] + Vector((0, 0, 0.12 + 0.07 * (i % 3)))
            p.tube("wood", [(q.x, s * q.y, q.z) for q in [*line, head]], 0.036 if i % 2 else 0.046, 6)
    for share, r in ((0.3, 0.022), (0.55, 0.024), (0.78, 0.024), (1.0, 0.03)):
        for s in (-1, 1):
            p.tube("wood", [(q.x, s * (q.y + 0.06), q.z) for q in (skin(k, share * top(k) / rail(k)) for k in np.linspace(0.0, 0.985, 50))], r, 5)
    for z in (0.0, 0.16):
        p.tube("wood", [(-4.6, 0, z), (0, 0, z), (4.3, 0, z)], 0.1, 6)
    p.tube("wood", [(skin(1.0, share).x + 0.05, 0, skin(1.0, share).z) for share in np.linspace(0.0, 1.0, 12)], 0.1, 6)
    for x in np.linspace(-4.0, 3.6, 9):
        p.box("wood", (x, 0, -0.16), (0.3, 0.6, 0.24))
    for o in p.stand(pale):
        o.matrix_world = place
    if stern:
        ring = [skin(0.0, share) for share in np.linspace(0.3, 0.86, 10)]
        o = M.put([(q.x - 0.1, -q.y, q.z) for q in ring] + [(q.x - 0.1, q.y, q.z) for q in ring], [(i, i + 1, 11 + i, 10 + i) for i in range(9)], planks, "transom", points={"side": [(0, 0, 0)] * 20})
        o.modifiers.new("thick", "SOLIDIFY").thickness = 0.12
        o.matrix_world = place


def log(a, b, r, material, rnd):
    """A stripped trunk, not quite straight and not quite round."""
    a, b = Vector(a), Vector(b)
    n, ring = 26, 14
    way = (b - a).normalized()
    u = way.cross(Vector((0, 0, 1))).normalized()
    v = way.cross(u)
    off = rnd.uniform(0, 90)
    verts, long = [], (b - a).length
    f = F.noise(np.array([[off + 0.45 * long * i / n, 0.7 * math.cos(TAU * j / ring), 0.7 * math.sin(TAU * j / ring)] for i in range(n + 1) for j in range(ring)]), 77, 3)
    for i in range(n + 1):
        c = a.lerp(b, i / n) + u * 0.05 * math.sin(off + 3 * i / n) + v * 0.03 * math.sin(2 * off + 5 * i / n)
        for j in range(ring):
            k = r * (1.0 - 0.12 * i / n) * (1 + 0.34 * (f[i * ring + j] - 0.5)) * (0.93 if i in (0, n) else 1)
            verts.append(c + (u * math.cos(TAU * j / ring) + v * math.sin(TAU * j / ring)) * k)
    faces = [(i * ring + j, i * ring + (j + 1) % ring, (i + 1) * ring + (j + 1) % ring, (i + 1) * ring + j) for i in range(n) for j in range(ring)]
    faces += [tuple(range(ring))[::-1], tuple(n * ring + j for j in range(ring))]
    return M.put(verts, faces, material, "log", smooth=True, points={"along": [(long * i / n + off, math.cos(TAU * j / ring), math.sin(TAU * j / ring)) for i in range(n + 1) for j in range(ring)]})


def stripped(colour, name="m_stripped"):
    """Barked logs: pale, brown where bark or a knot is left."""
    n = S.Net(name, 0.85, 0.15)
    at = n.colour_of("along")
    grain, blot, knot = n.noise(at, 1.0, 5, 0.7, (1.2, 9.0, 9.0)), n.noise(at, 1.0, 4, 0.6, (0.9, 1.6, 1.6)), n.noise(at, 1.0, 3, 0.5, (2.2, 2.6, 2.6))
    c = n.times(S.lin(*colour), n.span(grain, 0.3, 0.7, 0.72, 1.2))
    c = n.mix(n.span(blot, 0.48, 0.66, 0.0, 0.85), c, n.times(S.lin(150, 104, 62), n.span(grain, 0.3, 0.7, 0.6, 1.3)))
    c = n.mix(n.span(knot, 0.66, 0.72, 0.0, 0.85), c, S.lin(52, 36, 24))
    n.bump(n.math("ADD", grain, n.math("MULTIPLY", blot, 0.8)), 0.6, 0.02)
    return n.done(c)


def escra01():
    cam = M.view((0, 0, 3.35), 35, 0.52)
    O.drawn(cam, ((76, 104, 184), (52, 78, 156)), (166, 184, 232), low=(150, 160, 176), high=(84, 110, 170), light=0.5, haze=(120, 146, 214), haze_most=0.4)
    M.sun(158, 44, 4.0, (255, 238, 206), 1.5)
    rnd = random.Random(1)
    M.terrain(-26, 60, 5, 95, 0.3, lambda X, Y: 0.05 * M.rumple(X, Y, 2.0, 61) + 0.02 * M.rumple(X, Y, 0.5, 62), Q.land((128, 108, 76), (176, 154, 114), (150, 126, 88), 1.4, 0.7, name="m_yard_sand", patches=0.5))
    dark, pale = Q.wood((92, 76, 56), "m_yard_post", "z", vary=0.5, wear=0.6), Q.wood((206, 190, 152), "m_yard_rib", "z", vary=0.3)
    beam, cut = Q.wood((112, 90, 62), "m_yard_beam", "z", vary=0.45), Q.wood((186, 168, 130), "m_yard_plank", "z", vary=0.35)
    # The pile, its trunks stacked lengthwise away from us between three posts.
    way = Vector((0.527, 0.85, 0))
    end = Vector((-1.95, 13.2, 0))
    logs = stripped((206, 192, 152))
    z = 0.12
    for k in range(10):
        r = rnd.uniform(0.185, 0.235)
        e = end + way * rnd.uniform(-0.25, 0.2)
        log(e - way * 10.5 + Vector((0, 0, z + r)), e + Vector((0, 0, z + r * 0.95)), r, logs, rnd)
        log(e - way * 10.5 + Vector((-0.4, 0.25, z + r + 0.1)), e + Vector((-0.4, 0.25, z + r + 0.1)), r, logs, rnd)
        z += 2 * r * 0.985
    for (x, y), h, w in (((-1.46, 13.0), 5.75, 0.27), ((-2.45, 11.4), 5.85, 0.27), ((-3.64, 9.5), 5.9, 0.28), ((-5.0, 7.3), 5.9, 0.28)):
        M.bar((x, y, -0.3), (x, y, h), w, dark)
        M.bar((x - 1.0, y + 0.62, -0.3), (x - 1.0, y + 0.62, h - 0.4), w, dark)
    # The ship in frame behind its scaffold; another one further off.
    along = Matrix(((0.73, -0.69, 0), (0.69, 0.73, 0), (0, 0, 1))).to_4x4()
    size = Matrix.Diagonal((-3.0, 2.6, 2.05, 1))
    grey = Q.wood((150, 138, 112), "m_yard_transom", "x", (0.2, "z"), 0.4)
    ship_frame(Matrix.Translation((2.0, 27.2, 0.6)) @ along @ size, pale, grey)
    ship_frame(Matrix.Translation((27.6, 46.6, 0.6)) @ along @ size, pale, grey)
    front = [(-6.2, 13.2, 11.0), (-3.1, 16.0, 11.4), (0.0, 18.4, 11.0), (3.16, 21.5, 11.6), (6.05, 24.0, 10.8), (9.6, 28.4, 11.3), (12.6, 31.0, 11.2), (17.0, 36.0, 11.8), (21.0, 40.0, 11.4), (25.0, 44.0, 11.6)]
    back = [(-9.9, 21.0, 11.0), (-6.9, 24.5, 11.2), (-3.8, 27.0, 11.0), (-0.6, 29.5, 11.2), (2.4, 32.0, 11.0), (5.4, 34.6, 10.4), (8.3, 37.0, 11.0), (12.0, 41.0, 10.6), (15.0, 44.0, 11.0), (19.0, 48.0, 10.8), (23.0, 52.0, 11.0), (7.2, 25.2, 8.6), (13.6, 33.0, 9.0)]
    for x, y, h in front + back:
        M.bar((x, y, -0.3), (x + rnd.uniform(-0.1, 0.1), y, h), 0.36, dark)
    t, g = M.Timber(), M.Timber()
    for row, lift in ((front, 0), (back[:11], 1)):
        for (x0, y0, _), (x1, y1, _) in zip(row, row[1:]):
            a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0))
            up = lambda q, z: q + Vector((0, 0, z))  # noqa: E731
            if not lift:
                t.pole(up(a, 0.4), up(b, 6.1), 0.055)
                t.pole(up(a, 6.1), up(b, 0.4), 0.055)
                t.pole(up(a, 0.3), up(a.lerp(b, 0.5), 3.2), 0.045)
                t.pole(up(b, 0.3), up(a.lerp(b, 0.5), 3.2), 0.045)
            t.pole(up(a, 3.3), up(b, 3.3), 0.06)
            t.pole(up(a, 6.3 + 0.1 * lift), up(b, 6.3 + 0.1 * lift), 0.075)
            g.pole(up(a, 1.95), up(b, 1.95), 0.07)
            # Shores that hold the ribs, from the ground aslant.
            for k in (0.2, 0.5, 0.8):
                q = a.lerp(b, k)
                inward = Vector((-0.69, 0.73, 0)) * (1 if not lift else -1)
                t.pole(q - inward * 0.6, q + inward * 2.2 + Vector((0, 0, rnd.uniform(2.6, 4.6))), 0.05)
    x, y = 6.05, 24.0
    # Two poles that have sunk against each other, with what they carried.
    M.bar((18.6, 32.0, -0.3), (16.9, 32.0, 11.7), 0.4, dark)
    M.bar((19.5, 33.0, -0.3), (17.9, 33.0, 11.2), 0.4, dark)
    for z in (4.6, 7.6, 8.9):
        M.bar((17.0, 32.3, z), (22.6, 33.6, z + 0.1), 0.3, cut)
    M.bar((21.8, 33.4, -0.3), (21.8, 33.4, 10.4), 0.36, dark)
    # Odd poles on the ground.
    for _ in range(46):
        q = Vector((rnd.uniform(-1.0, 13.0), rnd.uniform(15.2, 24.0), 0.07))
        w = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.35, 0.35), 0)).normalized() * rnd.uniform(0.6, 2.0)
        if q.y < 16 + 0.9 * q.x + 3:
            t.pole(q - w, q + w + Vector((0, 0, rnd.uniform(0, 0.1))), rnd.uniform(0.03, 0.055))
    t.stand(dark)
    g.stand(Q.wood((120, 84, 58), "m_yard_rail", "z", vary=0.4))
    # Squared timber across the foreground.
    on = lambda px, py, z=0.15: K.lying(cam, px, py, z)  # noqa: E731
    for a, b, w in (((432, 494), (880, 506), 0.3), ((468, 528), (884, 541), 0.3), ((350, 562), (874, 566), 0.3), ((796, 437), (906, 447), 0.26), ((848, 462), (1030, 470), 0.26)):
        M.bar(on(*a), on(*b), w, beam)
    M.bar(on(676, 540, 0.42), on(782, 436, 0.62), 0.3, beam)
    for k in range(7):
        M.bar((7.0 + 0.1 * (k % 3), 16.2 + 0.36 * (k % 2), 0.2 + 0.3 * (k // 2)), (13.5, 16.8 + 0.36 * (k % 2), 0.2 + 0.3 * (k // 2)), 0.27, cut)
    # The cases on the right that come in as we go.
    boards, lid = Q.wood((138, 112, 84), "m_yard_case", "z", (0.17, "x"), 0.4, wear=0.6), Q.wood((172, 140, 98), "m_yard_lid", "x", (0.2, "y"), 0.4)
    for x, y, z, w, turn in ((5.98, 11.45, 0.0, 2.55, 0.0), (8.7, 11.4, 0.0, 2.6, 0.03), (8.5, 11.8, 1.5, 2.65, 0.0), (11.6, 11.5, 0.0, 2.6, -0.04)):
        M.soft(M.box((x, y, z + 0.7), (w, 0.95, 1.4), boards, turn), 0.02)
        M.soft(M.box((x, y, z + 1.43), (w + 0.08, 1.03, 0.07), lid, turn + 0.01), 0.015)
        for off in (-w / 2 + 0.06, w / 2 - 0.06):
            M.box((x + off, y - 0.49, z + 0.7), (0.12, 0.05, 1.4), boards, turn)
    # The planked stern of the next one, and a ship's masts far off beyond the hull.
    M.box((12.2, 34.2, 3.9), (3.8, 0.4, 7.0), grey, 0.12)
    M.box((19.5, 41.0, 2.9), (11.0, 0.4, 5.0), grey, 0.3)
    r = M.Timber()
    for x, h, w in ((-11.9, 18.4, 3.0), (-8.9, 15.5, 2.5)):
        r.pole((x, 60, 0), (x, 60, h), 0.16)
        for z in (0.58, 0.73, 0.87):
            r.pole((x - w * (1.2 - 0.7 * z), 59.8, h * z), (x + w * (1.2 - 0.7 * z), 59.8, h * z), 0.08)
        for s in (-1, 1):
            r.pole((x + s * 2.0, 60, 7), (x, 60, h * 0.86), 0.04)
    r.stand(dark)
    moving = Moving()
    crew = ((0.0, 0.26, {"cloth": (44, 46, 62)}, None, 1), (1.85, -0.26, {"cloth": (66, 92, 40)}, None, 0), (2.75, 0.26, {"cloth": (172, 128, 44)}, None, 1), (3.7, -0.26, {"cloth": (52, 40, 40), "hat": (164, 44, 28)}, "kerchief", 0))
    skin = (212, 158, 112)

    def animate(f, t):
        k = f / 180
        k = 0.94 * k + 0.06 * k * k
        cam.location = (4.3 * k, 0, 3.35)
        cam.rotation_euler.z = math.radians(3.7 * k)
        with moving:
            m = B.stand(B.man(B.Pose(lean=9 + 2 * shake(t, 2, 0.5), twist=8, head=(6, -12 + 10 * shake(t, 5, 0.4), 0), hands=((-0.2, -0.62, 1.3 + 0.03 * shake(t, 3, 0.8)), (0.26, -0.6, 1.24 + 0.04 * shake(t, 4, 0.8))), feet=((-0.13, 0.12, 0), (0.15, -0.16, 0)), grip=(True, True)),
                              {"cloth": (58, 42, 34), "belt": (196, 78, 32), "skin": skin}, None, fine=0.012, seed=12, bulk=1.1), (-0.72, 12.85, 0), -62, 1.8).matrix_world
            del m
            go = path([(0, 0.3), (45, 1.85), (90, 3.3), (120, 3.95), (150, 4.3), (180, 4.45)], f)
            for i, (u, side, look, hat, up) in enumerate(crew):
                high = 1.52 + 0.012 * math.sin(6.5 * t + i)
                pose = B.walk(2.0 * go + 0.27 * i, 0.3 * min(1.0, 0.25 + (180 - f) / 60), lean=5, hands=((-0.16 - side * 0.3, -0.24, high - 0.04), (0.16 - side * 0.3, 0.02, high)), grip=(True, True), head=(4, 8 * shake(t, i, 0.4), 0))
                B.stand(B.man(pose, {"skin": skin, **look}, None, hat=hat, fine=0.014, seed=20 + i, bulk=1.06), (go + u, 17.1 + side, 0), 90, 1.78)
            M.bar((go - 0.35, 17.1, 1.55), (go + 5.0, 17.1, 1.58), 0.17, cut)
    return animate


FILMS = {"escra01": (181, 10, escra01), "escra04": (83, 10, escra04), "escra07": (61, 10, escra07), "escrb04": (61, 10, escrb04), "escra02": (61, 10, escra02), "escra03": (72, 10, escra03), "escra05": (139, 10, escra05)}
