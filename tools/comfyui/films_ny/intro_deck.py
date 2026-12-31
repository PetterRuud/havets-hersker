"""The deck of the intro's fight (intro_films.py), and what every shot aboard is put together from: planks, masts, rails of fat
balusters, crates, casks, rope laid round itself, nets, lanterns, smoke. Here too the shot that looks down on the fight (323 to
358): the young sailor and the bald one at swords, and the barrel that comes rolling out of the dark and takes the young one off
his feet. A unit is a metre; the camera is solved from the masts' lean and the men's height (notes/ghidra/films.md, "INTRO")."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_people as EP
import end_town as T
import intro_cabin as IC
import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import ship_kit as K
import town_surfaces as S
from film_kit import path, smooth

SAMPLES = {"fight": 128}
RATE = 12.0
ID = Matrix.Identity(4)
CRATE, CASK = (158, 134, 108), (122, 102, 80)


# --- What a deck is made of --------------------------------------------------------------------------------

def stuffs(floor=(86, 58, 44), along="x", mast=(138, 140, 146)):
    side = "y" if along == "x" else "x"
    return {
        "floor": Q.wood(floor, "m_deck_" + along, along, (0.26, side), 0.5, 0.42, 0.4, 0.9, 0.035, 0.55),
        "mast": weathered(mast, "m_mast"),
        "spar": Q.wood((92, 82, 74), "m_spar", "z", None, 0.5, 0.6, 0.3, 1.0),
        "rail": Q.wood((128, 104, 84), "m_rail", "z", None, 0.4, 0.5, 0.35, 1.0),
        "beam": Q.wood((104, 78, 60), "m_beam", "x", None, 0.45, 0.55, 0.3, 1.0),
        "rope": Q.simple((104, 84, 64), 0.9, 0.12, "m_rope", 0.45, 60),
        "tarred": Q.simple((44, 36, 32), 0.75, 0.25, "m_tarred", 0.4, 60),
        "iron": Q.metal((66, 62, 66), 0.45, "m_deckiron", 0.4, 18, (88, 54, 38)),
        "dark": Q.wood((48, 34, 28), "m_deckdark", "x", None, 0.45, 0.55, 0.3, 1.0),
    }


def weathered(colour, name, fine_=1.0):
    """The wood of a mast: grey, split along its grain, darker in the splits. It is made along z; fine_ is for a thinner stick."""
    def make(name):
        n = S.Net(name, 0.62, 0.3)
        pos = n.node("TexCoord").outputs["Object"]
        fine, broad, split = n.noise(pos, 26.0 * fine_, 5, 0.7, (1.0, 1.0, 0.045)), n.noise(pos, 5.0 * fine_, 4, 0.6, (1.0, 1.0, 0.10)), n.noise(pos, 15.0 * fine_, 3, 0.55, (1.0, 1.0, 0.02))
        c = n.times(S.lin(*colour), n.span(fine, 0.3, 0.7, 0.45, 1.40))
        c = n.times(c, n.span(broad, 0.3, 0.7, 0.42, 1.35))
        gap = n.span(split, 0.34, 0.42, 1.0, 0.0)
        c = n.times(c, n.span(gap, 0.0, 1.0, 1.0, 0.25))
        n.bump(n.math("SUBTRACT", n.math("MULTIPLY", fine, 0.6), gap), 0.7, 0.012)
        return n.done(c)
    return Q._once(name, make)


def planks(x0, x1, y0, y1, material, z=0.0):
    return M.put([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], material, "planks")


def mast(foot, r0, r1, high, s, hoops=(), wound=(), key="mast"):
    """A mast that stands on foot; hoops are the heights of its iron bands, wound [(height, how many turns of rope)]."""
    o = [M.turned([(r0 + (r1 - r0) * k / 8, high * k / 8) for k in range(9)], s[key], 48, "mast")]
    at = lambda z: r0 + (r1 - r0) * z / high  # noqa: E731
    for z in hoops:
        q = at(z)
        o.append(M.turned([(q - 0.01, z - 0.045), (q + 0.016, z - 0.045), (q + 0.02, z - 0.035), (q + 0.02, z + 0.035), (q + 0.016, z + 0.045), (q - 0.01, z + 0.045)], s["iron"], 48, "band"))
    for z, turns in wound:
        o.append(coil(at(z), z, turns, 0.022, s["tarred"]))
    for q in o:
        q.location = Vector(foot) + Vector((0, 0, q.location.z))
    return o


def coil(r, z, turns, thick, material):
    """Turns of rope laid close round something upright."""
    p = V.Parts()
    n = 28
    pts = [((r + thick * 0.8) * math.cos(math.tau * k / n), (r + thick * 0.8) * math.sin(math.tau * k / n), z + 1.9 * thick * k / n) for k in range(int(turns * n) + 1)]
    p.tube("r", pts, thick, 8)
    return p.done({"r": material}, ID, {})[0]


def spar(a, b, r0, r1, s, key="mast", wound=()):
    """A yard or a boom from a to b; wound is [(how far along it, 0 to 1, turns)]."""
    a, b = Vector(a), Vector(b)
    m = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    long = (b - a).length
    o = [M.turned([(0.001, 0.0)] + [(r0 + (r1 - r0) * k / 8, long * k / 8) for k in range(9)] + [(0.001, long)], s[key], 32, "spar")]
    for k, turns in wound:
        o.append(coil(r0 + (r1 - r0) * k, long * k, turns, 0.02, s["rope"]))
    for q in o:
        q.matrix_world = m @ q.matrix_world
    return o


def rope(a, b, r, material, sag=0.0):
    """A rope of three strands from a to b; the thicker, the longer its lay."""
    return R.laid(a, b, r, material, 0.16 / r, sag)


def net(a, b, c, d, across, up, r, material, bag=0.0, seed=1):
    """Ratlines or a net between four corners (a to b its foot, d to c its head): thin ropes, a little slack."""
    a, b, c, d = (Vector(q) for q in (a, b, c, d))
    rnd = random.Random(seed)
    out = (b - a).cross(d - a).normalized()
    at = lambda u, v: a.lerp(b, u).lerp(d.lerp(c, u), v) + out * bag * math.sin(math.pi * u) * math.sin(math.pi * v)  # noqa: E731
    p = V.Parts()
    for i in range(across + 1):
        p.tube("r", [at(i / across, j / up) for j in range(up + 1)], r, 6)
    slack = (d - a).length / up * 0.10
    for j in range(1, up):
        w = rnd.uniform(-0.08, 0.08) / up
        for i in range(across):
            q = [at((i + k / 3) / across, j / up + w) for k in range(4)]
            for k in (1, 2):
                q[k].z -= slack
            p.tube("r", q, r * 0.7, 5)
    return p.done({"r": material}, ID, {})[0]


def baluster(high, material, fat=1.0):
    prof = [(0.050, 0.0), (0.058, 0.02), (0.058, 0.07), (0.036, 0.10), (0.040, 0.13), (0.078, 0.22), (0.092, 0.32), (0.088, 0.42), (0.062, 0.54), (0.036, 0.66), (0.030, 0.73), (0.046, 0.76), (0.052, 0.79), (0.040, 0.83), (0.034, 0.86), (0.052, 0.90), (0.058, 0.94), (0.050, 1.0)]
    return M.turned([(r * high * fat, z * high) for r, z in prof], material, 24, "baluster")


def rail(a, b, high, count, s, fat=1.0, wound=True, key="rail"):
    """A row of the original's fat balusters under a beam, a rope wound along the beam."""
    a, b = Vector(a), Vector(b)
    one = baluster(high, s[key], fat)
    out = [one]
    for k in range(count):
        p = a.lerp(b, (k + 0.5) / count)
        if k:
            out.append(M.again(one, p))
        else:
            one.location = p
    way = (b - a).normalized()
    turn = (way.to_track_quat("X", "Z")).to_euler()
    for z, w, h in ((high + 0.04, 0.15, 0.08), (-0.035, 0.17, 0.07)):
        o = M.soft(M.box((0, 0, 0), ((b - a).length + 0.1, w, h), s["beam"]), 0.012)
        o.location, o.rotation_euler = (a + b) / 2 + Vector((0, 0, z)), turn
        out.append(o)
    if wound:
        p = V.Parts()
        n = int((b - a).length / 0.15)
        side = Vector((-way.y, way.x, 0))
        pts = [a + way * ((b - a).length * k / (12 * n)) + Vector((0, 0, high + 0.04)) + side * (0.083 * math.cos(math.tau * k / 12)) + Vector((0, 0, 0.049 * math.sin(math.tau * k / 12))) for k in range(12 * n + 1)]
        p.tube("r", pts, 0.012, 6)
        out += p.done({"r": s["rope"]}, ID, {})
    return out


class Crates:
    """Packing cases: a few are built, the rest are these again, turned another way and of another size."""

    def __init__(self, colours=(CRATE,), seed=1, board=0.17):
        self.rnd = random.Random(seed)
        self.kinds = [R.crate((0, 0, -900), (1.0, 1.0, 1.0), 0, c, board) for c in colours]
        for o in self.kinds:
            o.hide_render = True

    def put(self, at, size, turn=0.0, kind=0):
        """size is (across, deep, high); turn in degrees."""
        c = M.again(self.kinds[kind % len(self.kinds)], at, math.radians(turn), tuple(size))
        return c

    def seen(self, cam, a, b, deep, high, up=0.0, kind=0):
        """A case whose near side stands on the points of the picture a and b, on a floor `up` high; deep goes away from us."""
        p, q = T.ground(cam, *a, up), T.ground(cam, *b, up)
        way = q - p
        out = Vector((-way.y, way.x, 0)).normalized()
        if out.dot(p - cam.location) < 0:
            out = -out
        return self.put((p + q) / 2 + out * deep / 2, (way.length, deep, high), math.degrees(math.atan2(way.y, way.x)), kind)


def cask(r, long, colour=CASK, s=None, roped=True):
    """A barrel about its own middle, its axis along x, with rope wound between its hoops."""
    o = M.cask((0, 0, 0), r, long, colour)
    parts = [o, M.turned([(0.001, 0.045 * long), (r * 0.80, 0.045 * long)], bpy.data.materials["m_cask_head"], 40, "head")]
    if roped:
        for k in (0.235, 0.765):
            z = long * k
            parts.append(coil(r * (0.8 + 0.2 * math.sin(math.pi * (0.06 + 0.88 * k))), z - 0.03, 2, 0.026, s["rope"]))
    o = M.joined(parts, "cask")
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -long / 2)))
    return o


def lantern(at, tall=0.62, s=None, post=0.0, light=30.0, colour=(255, 176, 92)):
    """A six-sided ship's lantern with a pointed roof, on a post `post` high or hung (post 0): at is its foot."""
    iron = s["iron"]
    glass = Q._once("m_lampglass", lambda name: _lampglass(name))
    r = 0.24 * tall
    o = [M.turned([(0.0, 0.0), (r * 0.5, 0.0), (r * 0.6, 0.05 * tall), (r * 0.72, 0.07 * tall), (r * 0.72, 0.10 * tall), (0.0, 0.10 * tall)], iron, 6, "foot", False),
         M.turned([(r * 1.22, 0.62 * tall), (r * 1.22, 0.65 * tall), (r * 0.55, 0.84 * tall), (r * 0.26, 0.90 * tall), (r * 0.26, 0.94 * tall), (r * 0.12, 0.96 * tall), (0.001, 1.06 * tall)], iron, 6, "roof", False),
         M.turned([(r * 0.70, 0.10 * tall), (r * 1.02, 0.62 * tall)], glass, 6, "glass", False)]
    p = V.Parts()
    for k in range(6):
        a = math.tau * k / 6
        d = Vector((math.cos(a), math.sin(a), 0))
        p.tube("i", [d * r * 0.72 + Vector((0, 0, 0.09 * tall)), d * r * 1.05 + Vector((0, 0, 0.63 * tall))], 0.014 * tall, 6)
    if post:
        p.tube("i", [(0, 0, -post), (0, 0, 0.02)], 0.024, 10)
        for z in (-post, -post * 0.55, -0.10):
            p.tube("i", [(0, 0, z), (0, 0, z + 0.05)], 0.042, 10)
    o += p.done({"i": iron}, ID, {})
    wick = M.turned([(0.001, 0.0), (0.016, 0.012), (0.026, 0.035), (0.028, 0.06), (0.022, 0.095), (0.012, 0.135), (0.005, 0.17), (0.001, 0.20)], Q._once("m_lampflame", lambda name: K.shining((255, 170, 70), 9.0, name)), 14, "wick")
    wick.location.z = 0.16 * tall
    wick.scale = (tall * 1.5,) * 3
    wick.visible_shadow = False
    o.append(wick)
    for q in o:
        q.location = Vector(at) + q.location
        q.visible_shadow = q.name.startswith("glass") is False
    if light:
        o.append(K.lamp(Vector(at) + Vector((0, 0, 0.3 * tall)), light, colour, 0.05))
        o[-1].visible_glossy = False
    return o


def _lampglass(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    dust = n.noise(n.node("TexCoord").outputs["Object"], 14.0, 4, 0.7)
    glow = n.node("Emission", n.mix(dust, S.lin(255, 120, 32), S.lin(255, 178, 84)), n.span(dust, 0.3, 0.7, 0.10, 0.5))
    mix = n.node("MixShader", n.span(dust, 0.3, 0.7, 0.35, 0.65), n.node("BsdfTransparent").outputs[0], glow.outputs[0])
    n.t.links.new(mix.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


def murk(low, high, light=1.0, scale=2.2, tone=None):
    """Smoke and night all round, hung on the world: gives back the time that makes it drift. tone and light are what it gives."""
    n = S.Net.__new__(S.Net)
    bpy.context.scene.world = n.m = bpy.data.worlds.new("murk")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    way = n.node("TexCoord").outputs["Generated"]
    time = n.node("Value").outputs[0]
    time.default_value = 0.0
    at = n.node("VectorMath", way, n.node("CombineXYZ", n.math("MULTIPLY", time, 0.012), 0.0, n.math("MULTIPLY", time, -0.016)).outputs[0], operation="ADD").outputs[0]
    bend = n.node("TexNoise", at)
    bend.inputs["Scale"].default_value = 1.6 * scale
    at = n.node("VectorMath", at, n.times(bend.outputs["Color"], 0.42 / scale), operation="ADD").outputs[0]
    lump = n.math("ADD", n.math("MULTIPLY", n.noise(at, scale, 7, 0.6), 0.7), n.math("MULTIPLY", n.noise(at, 3.4 * scale, 5, 0.62), 0.3))
    c = n.mix(n.span(lump, 0.38, 0.66, 0.0, 1.0), S.lin(*low), S.lin(*high))
    shown = n.node("Background", c, 1.0)
    round_ = n.node("Background", S.lin(*(tone or high)), light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], round_.outputs[0], shown.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])
    return time


# --- The men ------------------------------------------------------------------------------------------------

STAND = {"arm.L": (10, -30, 0), "fore.L": (30, 0, 0), "arm.R": (10, -30, 0), "fore.R": (30, 0, 0), "thigh.R": (8, -8, 0), "shin.R": (-10, 0, 0), "thigh.L": (-6, -8, 0), "shin.L": (-6, 0, 0)}
GUARD = {"spine": (8, 0, 0), "arm.R": (55, -14, 0), "fore.R": (38, 0, 0), "arm.L": (-25, 0, 0), "fore.L": (70, 0, 0), "thigh.R": (42, -8, 0), "shin.R": (-50, 0, 0), "foot.R": (8, 0, 0), "thigh.L": (-14, -10, 0), "shin.L": (-34, 0, 0), "foot.L": (18, 0, 0)}
LUNGE = {"spine": (14, 0, 0), "arm.R": (78, -10, 0), "fore.R": (10, 0, 0), "arm.L": (-50, -6, 0), "fore.L": (40, 0, 0), "thigh.R": (68, -8, 0), "shin.R": (-66, 0, 0), "thigh.L": (-34, -6, 0), "shin.L": (-10, 0, 0), "foot.L": (32, 0, 0)}
HIGH = {"spine": (-4, 0, 0), "arm.R": (150, 6, 0), "fore.R": (48, 0, 0), "arm.L": (18, -20, 0), "fore.L": (60, 0, 0), "thigh.R": (24, -8, 0), "shin.R": (-24, 0, 0), "thigh.L": (-16, -8, 0), "shin.L": (-12, 0, 0), "foot.L": (10, 0, 0)}
LOW = {"spine": (18, 0, 0), "arm.R": (36, -18, 0), "fore.R": (26, 0, 0), "arm.L": (-10, -20, 0), "fore.L": (58, 0, 0), "thigh.R": (66, -10, 0), "shin.R": (-92, 0, 0), "foot.R": (18, 0, 0), "thigh.L": (12, -10, 0), "shin.L": (-92, 0, 0), "foot.L": (-24, 0, 0)}


def poses(keys, f):
    """A pose keyed at frames [(frame, pose), ...]."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if f <= b:
            return EP.between(p, q, (f - a) / (b - a))
    return keys[-1][1]


class Fighter(EP.Actor):
    """A man with a sabre in his right hand (None for bare hands)."""

    def __init__(self, name, tall=1.78, way=(0.66, -0.12, -0.60), dye=None):
        super().__init__(EP.Person(name, tall, dye, 0.6))
        if way:
            self.blade = IC.sabre(0.95, 0.042)
            steel = bpy.data.materials["m_sabre"].node_tree.nodes["Principled BSDF"]
            steel.inputs["Metallic"].default_value = 0.55       # the night has little for it to mirror
            self.wear(self.blade, "hand.R", IC.grip(name, "R", way, (-1, 0, 0), 1.0, tall))

    def lay(self, turns, m):
        """In a pose, put where the matrix says and not on his feet."""
        self.person.into(self.o.data, turns, False)
        self.o.matrix_world = m
        for thing, bone, rest in self.worn:
            thing.matrix_world = m @ Matrix.Scale(self.person.tall, 4) @ Matrix(self.person.rig.where(bone).tolist()) @ rest

    def show(self, seen):
        self.o.hide_render = not seen
        for thing, _, _ in self.worn:
            thing.hide_render = not seen


def on_his_back(at, yaw, tall, lift=0.0, roll=0.0, high=0.50):
    """The matrix that lays a man down, his hips over `at` and his head towards yaw (degrees from +x), face up."""
    return Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(-lift), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0, 0, -high * tall))


# --- fight, 323..358 ----------------------------------------------------------------------------------------

def above(cam, f=323):
    """Where the eye is when it looks down on the fight; it rises a little."""
    up = 0.0062 * (f - 323)
    T.aim(cam, (0, 0, 3.36 + up), 0.0, -21.5 - 1.3 * up)
    return cam


def waist(cam, s):
    """The deck they fight on, read off the view from above: two masts, cases, casks. Gives back the great mast's foot and the case
    the dead man lies over."""
    above(cam)
    on = lambda px, py, z=0.0: T.ground(cam, px, py, z)  # noqa: E731
    planks(-14, 14, 1.0, 20, s["floor"])
    # The great mast and the two stays beside it; the post behind.
    foot = on(144, 197)
    mast(foot, 0.36, 0.37, 8.0, s, (), ((3.4, 5),))
    for px, py in ((125, 200), (174, 204)):
        p = on(px, py)
        o = M.bar(p, p + Vector((0, 0, 8)), 0.055, Q.wood((168, 116, 76), "m_batten", "z", None, 0.4))
    p = on(189, 169)
    rope(p, p + Vector((0.02, 0.1, 7)), 0.022, s["rope"])
    p = on(318, 125)
    mast(p, 0.30, 0.27, 7.0, s, (), ((2.75, 4),))
    for a, b, sag in (((345, 0), (330, 60), 0.05), ((366, 0), (350, 56), 0.06)):
        rope(T.seen(cam, *a, p.y + 1), T.seen(cam, *b, p.y + 0.6), 0.018, s["rope"], sag)
    # The cases.
    c = Crates(((120, 104, 90), (112, 96, 84), (150, 114, 78)), 4, 0.15)
    c.seen(cam, (8, 222), (68, 237), 0.95, 0.95)
    c.seen(cam, (161, 142), (216, 142), 1.0, 1.02, kind=1)
    bed = c.seen(cam, (229, 143), (290, 149), 1.0, 1.02)
    c.seen(cam, (348, 149), (406, 141), 1.1, 1.08, kind=1)
    c.put(on(213, 118) + Vector((0, 0.3, 0)), (1.2, 1.0, 1.0), 4, 1)
    c.put(on(213, 118) + Vector((-0.05, 0.3, 1.0)), (1.25, 1.0, 1.05), -5, 0)
    c.put(on(20, 150), (1.0, 1.0, 1.05), 24, 1)
    c.put(on(86, 140), (0.9, 0.9, 0.8), -12, 2)
    c.put(on(70, 118), (1.0, 1.0, 1.2), 8, 1)
    c.put(on(-40, 170), (1.1, 1.1, 1.2), 18, 0)
    near = c.seen(cam, (522, 264), (605, 266), 0.95, 0.88, kind=2)
    c.put(on(560, 176), (1.0, 0.9, 0.45), 6, 1)
    c.put(on(628, 224), (0.9, 0.9, 0.75), -20, 1)
    # Casks heaped at the right, one behind the case in the middle.
    k = [cask(0.44, 1.15, col, s) for col in ((116, 102, 88), (96, 82, 70))]
    for i, (px, py, z, turn, tip) in enumerate(((436, 128, 0.44, 28, 0), (556, 142, 0.44, -12, 0), (586, 130, 0.44, -14, 0), (572, 124, 1.20, -10, 0), (618, 134, 0.60, 0, 90), (540, 116, 0.44, 30, 0), (640, 118, 0.60, 0, 90), (600, 108, 0.60, 0, 90))):
        o = M.again(k[i % 2], on(px, py) + Vector((0, 0, z)))
        o.rotation_euler = (math.radians(47 * i), math.radians(tip), math.radians(turn))
    for o in k:
        o.hide_render = True
    # Behind: the ship's side, shrouds going up from it.
    M.box((0, 16.5, 0.55), (30, 0.2, 1.1), s["dark"])
    M.box((0, 16.45, 1.14), (30, 0.4, 0.09), s["beam"])
    net((3.1, 16.2, 1.2), (7.2, 16.2, 1.2), (4.9, 15.2, 8.5), (4.1, 15.2, 8.5), 7, 20, 0.016, s["tarred"])
    net((-8.5, 16.2, 1.2), (-4.5, 16.2, 1.2), (-6.0, 15.2, 8.5), (-6.7, 15.2, 8.5), 7, 20, 0.016, s["tarred"])
    return foot, bed


def dead(bed):
    """The dead man over his case."""
    man = Fighter("kerchief", 1.78, None)
    b = bed.matrix_world.translation
    down = Matrix.Translation((b.x - 0.20, b.y - 0.34, 1.02 + 0.11)) @ Matrix.Rotation(math.radians(8), 4, "Z") @ Matrix.Rotation(math.radians(96), 4, "Y") @ Matrix.Translation((0, 0, -0.50 * 1.78))
    man.lay({"thigh.L": (86, -6, 0), "thigh.R": (78, -10, 0), "shin.L": (-10, 0, 0), "shin.R": (-22, 0, 0), "arm.R": (92, -14, 0), "fore.R": (6, 0, 0), "arm.L": (150, -10, 0), "fore.L": (20, 0, 0), "neck": (14, 0, 0), "head": (16, 0, 20)}, down)


def fight():
    cam = T.camera()
    s = stuffs((58, 36, 28))
    foot, bed = waist(cam, s)
    on = lambda px, py, z=0.0: T.ground(cam, px, py, z)  # noqa: E731
    # The rails of the upper deck below us, the gap between them where the barrel came down.
    for a, b in (((-20, 370), (130, 344)), ((497, 343), (660, 384))):
        p, q = on(*a, 1.0), on(*b, 1.0)
        p.z = q.z = 0.0
        rail(p, q, 0.95, 5, s)

    dead(bed)
    young, bald = Fighter("young", 1.78, dye=green), Fighter("bald", 1.80)
    third, fourth = Fighter("kerchief"), Fighter("bald", 1.80, dye=pale)
    barrel = cask(0.50, 1.28, (128, 118, 108), s)

    murk((5, 6, 9), (15, 18, 24), 0.10, 2.2, (92, 108, 140))
    lamps(on, foot)

    # Where the feet are in the picture, frame by frame, and which way he looks (0 is to the right).
    y_at = [(323, (268, 206)), (328, (300, 216)), (332, (330, 228)), (337, (322, 222)), (341, (330, 208)), (344, (322, 212))]
    b_at = [(323, (404, 201)), (328, (416, 205)), (332, (448, 212)), (337, (462, 208)), (342, (492, 199)), (350, (494, 200)), (355, (484, 204)), (358, (464, 210))]
    y_do = [(323, GUARD), (327, LOW), (331, LUNGE), (336, LOW), (340, LOW), (343, LOW)]
    b_do = [(323, GUARD), (327, HIGH), (332, GUARD), (337, GUARD), (342, STAND), (349, STAND), (354, HIGH), (358, GUARD)]
    b_yaw = [(323, 185.0), (332, 180.0), (337, 200.0), (342, 235.0), (350, 240.0), (355, 215.0), (358, 190.0)]
    roll = [(323, (420, 420)), (328, (396, 372)), (332, (366, 336)), (337, (346, 306)), (342, (336, 232)), (345, (334, 220)), (347, (332, 212)), (350, (322, 194)), (353, (322, 176)), (356, (322, 152)), (358, (320, 141))]
    axis = [(323, 0.0), (337, 0.0), (342, 12.0), (345, 24.0), (347, 36.0), (350, 52.0), (353, 66.0), (358, 80.0)]
    # The young one's hips as he is thrown, how far his head is tipped down from upright, and which way his head goes.
    fall = [(343, (318, 180), 0.80, 0.0), (345, (306, 188), 1.05, 40.0), (347, (297, 204), 1.12, 76.0), (349, (290, 226), 0.85, 98.0), (351, (285, 247), 0.48, 102.0), (353, (284, 256), 0.20, 92.0), (355, (287, 257), 0.13, 90.0), (358, (288, 258), 0.12, 90.0)]

    def animate(f):
        above(cam)
        t = f / RATE
        at = lambda keys, z=0.0: on(*path(keys, f), z)  # noqa: E731
        turned = path(axis, f)
        c = at(roll, 0.5)
        far = sum((on(*path(roll, g / 4), 0.5) - on(*path(roll, (g - 1) / 4), 0.5)).length for g in range(323 * 4 + 1, int(f * 4) + 1))
        barrel.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(turned), 4, "Z") @ Matrix.Rotation(-far / 0.5, 4, "X")
        if f <= 343:
            young.set(poses(y_do, f), at(y_at), path([(323, 6.0), (332, 0.0), (337, 10.0), (343, -20.0)], f))
        else:
            hip = on(*path([(k[0], k[1]) for k in fall], f), path([(k[0], k[2]) for k in fall], f))
            tip = path([(k[0], k[3]) for k in fall], f)
            flung = {"arm.L": (30, 40, 0), "fore.L": (25, 0, 0), "arm.R": (20, 45, 0), "fore.R": (20, 0, 0), "thigh.L": (45, 0, 0), "shin.L": (-40, 0, 0), "thigh.R": (70, 8, 0), "shin.R": (-35, 0, 0), "head": (20, 0, 0)}
            spread = {"arm.L": (6, 34, 0), "fore.L": (46, 0, 60), "arm.R": (6, 30, 0), "fore.R": (40, 0, -50), "thigh.L": (6, 0, 0), "shin.L": (-10, 0, 0), "thigh.R": (8, 2, 0), "shin.R": (-6, 0, 0), "head": (-8, 0, 12)}
            do = poses([(343, LOW), (346, flung), (350, flung), (354, spread)], f)
            # Upright he looks to the right (yaw -20); lying his head is to us and his face up.
            yaw = path([(343, -20.0), (345, 25.0), (347, 64.0), (350, 90.0), (358, 86.0)], f)
            young.lay(do, Matrix.Translation(hip) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(-tip), 4, "Y") @ Matrix.Translation((0, 0, -0.52 * 1.78)))
        bald.set(poses(b_do, f), at(b_at), path(b_yaw, f))
        sway = lambda k, seed: 0.5 + 0.5 * math.sin(k * t + seed)  # noqa: E731
        third.set(EP.between(HIGH, GUARD, sway(5.2, 1.0)), on(484 + 5 * sway(3, 2), 166), -80)
        fourth.set(EP.between(GUARD, STAND, sway(4.1, 3.0)), on(512, 177), 100)
        return above(cam, f)
    return animate


def green(n, c, k):
    """The young one's breeches, nearer to the original's green."""
    r, g, b = n.node("SeparateColor", c).outputs[:3]
    much = n.math("MULTIPLY", n.span(n.math("DIVIDE", g, r), 0.62, 0.74, 0.0, 1.0), n.span(k, 0.60, 0.62, 1.0, 0.0))
    return n.mix(much, c, n.times(S.lin(104, 128, 50), n.math("ADD", 0.22, n.math("MULTIPLY", g, 9.0))))


def moss(n, c, k):
    """The same darker, for where a fire is near them."""
    return n.mix(n.span(k, 0.60, 0.62, 0.95, 0.0), green(n, c, k), S.lin(30, 33, 17))


def shaded(n, c, k):
    """One who is little more than a shadow before what burns behind him."""
    return n.times(moss(n, c, k), 0.22)


def pale(n, c, k):
    """The other bald man's breeches, a dirty grey."""
    return n.times(c, n.span(k, 0.55, 0.57, 0.5, 0.92))


def lamps(on, foot):
    """The light of the fight: something burns above the middle of the deck, the night is blue on what is near us."""
    pool = R.lamp(on(330, 190) + Vector((0.2, -0.4, 5.6)), on(332, 192), 230.0, (0.5, 0.5), (255, 178, 122), 74)
    out = [pool,
           R.lamp(on(300, 80) + Vector((1.4, -3.4, 3.4)), on(290, 100, 0.9), 110.0, (0.4, 0.4), (255, 150, 80), 60),
           R.lamp(on(500, 180) + Vector((-2.2, -2.6, 3.6)), on(505, 178, 1.0), 66.0, (0.5, 0.5), (255, 190, 132), 50),
           R.lamp(on(262, 175) + Vector((0, 0, 3.6)), foot + Vector((0.2, 0, 2.2)), 60.0, (0.2, 0.2), (255, 168, 104), 70),
           R.lamp(Vector((-4.6, 2.2, 4.4)), foot + Vector((-0.9, -0.5, 1.2)), 80.0, (1.0, 1.0), (160, 178, 216), 48),
           R.lamp(Vector((0.9, 2.6, 5.0)), on(300, 240, 0.4), 60.0, (0.5, 0.5), (255, 186, 132), 42),
           R.lamp(Vector((1.5, 0.6, 5.5)), on(340, 320, 0.3), 60.0, (1.5, 1.5), (150, 172, 216), 70)]
    return out
