"""The intro's shots over the water (intro_films.py): the ships by the light of morning, and what is left of the others.

The camera of the last shot is solved from points followed through the original's frames 1182 to 1380 (notes/ghidra/films.md,
"INTRO"): it draws back and rises, and stands from about 1370. The two ships, the masts of a sunken one between them and the
hills stand where the solution puts them. One unit is what it is in tools/blender/sail_ships.py, a ship some nine high.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_town as T
import missions_scenes as M
import open_sea as O
import sail_ships as V
import town_surfaces as S
from film_kit import path

SAMPLES = {"morning": 64}
RATE = 12.0
CANVAS, OCHRE = (178, 180, 176), (156, 114, 64)

LEFT, RIGHT = (-4.15, 34.6, 0), (5.0, 31.85, 0)

# The eye: frame, (x, y, z), degrees up.
MORNING = [(1182, (-0.95, 14.90, 0.35), 7.10), (1190, (-0.88, 14.15, 1.40), 5.70), (1200, (-0.77, 13.15, 2.95), 3.55), (1210, (-0.65, 12.25, 4.33), 1.75),
           (1220, (-0.55, 11.35, 5.48), 0.00), (1230, (-0.49, 10.50, 6.50), -1.66), (1240, (-0.44, 9.70, 7.45), -3.18), (1250, (-0.40, 8.75, 8.50), -4.60),
           (1260, (-0.36, 7.70, 9.62), -6.05), (1270, (-0.32, 6.75, 10.68), -7.42), (1280, (-0.28, 5.79, 11.75), -8.84), (1290, (-0.23, 4.86, 12.82), -10.20),
           (1300, (-0.19, 3.98, 13.83), -11.48), (1310, (-0.15, 3.23, 14.75), -12.65), (1320, (-0.12, 2.60, 15.55), -13.68), (1330, (-0.09, 2.03, 16.22), -14.53),
           (1340, (-0.06, 1.45, 16.80), -15.22), (1350, (-0.03, 0.85, 17.30), -15.70), (1360, (-0.01, 0.35, 17.68), -16.05), (1372, (0.0, 0.0, 17.94), -16.27)]


# --- The air ------------------------------------------------------------------------------------------------

class Mist:
    """Mist that lies on the water, thinner with every unit up: every material seen by the camera fades into it by how much of it
    lies between, worked out from the two heights and the way between them, so nothing has to be rendered as a volume."""

    def __init__(self, near, far, high, cam, wisps=0.35):
        self.cam, self.eyes, self.shifts, self.much = cam, [], [], []
        self.given = near, far, high, wisps

    def over(self, skip=()):
        """Laid over all materials there are now."""
        for m in list(bpy.data.materials):
            if m.use_nodes and m.users and m.name not in skip and not m.node_tree.nodes["Material Output"].get("misted"):
                self._lay(m)
        return self

    def _lay(self, m):
        near, beyond, high, wisps = self.given
        t = m.node_tree
        out = t.nodes.get("Material Output")
        if not out or not out.inputs["Surface"].links:
            return
        n = S.Net.__new__(S.Net)
        n.m, n.t = m, t
        before = out.inputs["Surface"].links[0].from_socket
        pos = n.where()
        eye = n.node("CombineXYZ", 0.0, 0.0, 1.0)
        self.eyes.append(eye)
        ez = n.node("SeparateXYZ", eye.outputs[0]).outputs[2]
        pz = n.math("MAXIMUM", n.node("SeparateXYZ", pos).outputs[2], 0.0)
        far = n.node("CameraData").outputs["View Distance"]
        fall = lambda z: n.math("EXPONENT", n.math("MULTIPLY", z, -1.0 / high))  # noqa: E731
        apart = n.math("SUBTRACT", ez, pz)
        apart = n.math("MULTIPLY", n.math("MAXIMUM", n.math("ABSOLUTE", apart), 0.02), n.math("SUBTRACT", n.math("MULTIPLY", n.math("GREATER_THAN", apart, 0.0), 2.0), 1.0))
        mean = n.math("DIVIDE", n.math("MULTIPLY", n.math("SUBTRACT", fall(pz), fall(ez)), high), apart)
        moved = n.node("VectorMath", pos, (0.0, 0.0, 0.0), operation="ADD")
        self.shifts.append(moved)
        drift = n.span(n.noise(moved.outputs[0], 0.11, 4, 0.6, (0.6, 1.0, 2.2)), 0.3, 0.7, 1.0 - wisps, 1.0 + wisps)
        much = n.node("Value")
        self.much.append(much)
        lies = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", mean, far), much.outputs[0]), drift)
        colour = n.mix(n.span(far, 24.0, 170.0, 0.0, 1.0), S.lin(*near), S.lin(*beyond))
        seen = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", lies, -1.0))), n.node("LightPath").outputs["Is Camera Ray"])
        mix = n.node("MixShader", seen, before, n.node("Emission", colour, 1.0).outputs[0])
        t.links.new(mix.outputs[0], out.inputs["Surface"])
        out["misted"] = True

    def set(self, seconds, thick):
        for m in self.much:
            m.outputs[0].default_value = thick
        for e in self.eyes:
            e.inputs[2].default_value = self.cam.location.z
        for s in self.shifts:
            s.inputs[1].default_value = (0.35 * seconds, 0.05 * seconds, 0.0)


def overcast(low, mid, high, haze, light=1.0):
    """A grey sky of long low cloud, hung over the world as on a ceiling, so that it draws together towards the horizon."""
    n = S.Net.__new__(S.Net)
    bpy.context.scene.world = n.m = bpy.data.worlds.new("overcast")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    x, y, z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Generated"]).outputs[:3]
    up = n.math("ADD", n.math("MAXIMUM", z, 0.0), 0.16)
    at = n.node("CombineXYZ", n.math("DIVIDE", x, up), n.math("DIVIDE", y, up), 4.0)
    bend = n.noise(at.outputs[0], 0.5, 3, 0.55)
    warped = n.node("VectorMath", at.outputs[0], n.node("CombineXYZ", n.math("MULTIPLY", bend, 1.6), n.math("MULTIPLY", bend, 0.7), 0.0).outputs[0], operation="ADD").outputs[0]
    bulk, wisp = n.noise(warped, 0.55, 7, 0.56, (0.42, 1.0, 1.0)), n.noise(warped, 2.4, 5, 0.62, (0.22, 1.0, 1.0))
    v = n.math("ADD", n.math("MULTIPLY", bulk, 0.76), n.math("MULTIPLY", wisp, 0.24))
    c = n.mix(n.span(v, 0.36, 0.5, 0.0, 1.0), S.lin(*low), S.lin(*mid))
    c = n.mix(n.span(v, 0.5, 0.64, 0.0, 1.0), c, S.lin(*high))
    c = n.mix(n.math("EXPONENT", n.math("MULTIPLY", n.math("MAXIMUM", z, 0.0), -16.0)), c, S.lin(*haze))
    shown = n.node("Background", c, 1.0)
    round_ = n.node("Background", n.mix(n.span(z, -0.1, 0.7, 0.0, 1.0), S.lin(*haze), S.lin(*high)), light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], round_.outputs[0], shown.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])


# --- The ships ----------------------------------------------------------------------------------------------

def cage(r, at, wide=0.2, high=0.36):
    """The top of the originals' masts: a round of iron bent up like the arms of a candlestick, the pole through it."""
    at = Vector(at)
    r.top(at, wide * 0.6)
    for k in range(8):
        a = math.tau * k / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        r.tube("spar", [at + d * (wide * s) + Vector((0, 0, high * u)) for s, u in ((0.3, -0.12), (0.85, 0.02), (1.06, 0.3), (0.98, 0.72), (0.7, 1.0))], 0.022, 5)


def bow_on(r, brace):
    """The left ship: two masts almost in one line before us, each with three sails that run up to a point like one, and a
    bowsprit that stands steep."""
    r.square_mast((1.75, 0, 0.7), (1.68, 0, 9.0), (3.95, 6.55), ((3.72, 1.86, 1.42, 2.2), (6.2, 1.18), (7.68, 0.66)), brace, 1.15, 1.25, belly=0.26)
    r.square_mast((-1.15, 0, 0.7), (-1.3, 0, 9.75), (4.1, 6.9), ((3.9, 1.95, 1.5, 2.28), (6.5, 1.24), (8.05, 0.7)), brace, 1.2, 1.22, belly=0.26)
    r.mast((-3.3, 0, 0.9), (-3.45, 0, 6.6), 0.1)
    r.furled((-2.2, 0.1, 3.2), (-4.6, 0.1, 5.4), 0.12, 8)
    r.tube("spar", [(3.55, 0, 1.3), (4.7, 0, 2.55), (5.55, 0, 3.5)], [0.08, 0.06, 0.03], 9)
    r.yard((4.5, 0, 2.3), 0.95, brace)
    for a, b in (((1.7, 0, 8.0), (5.5, 0, 3.45)), ((1.72, 0, 6.5), (4.9, 0, 2.8)), ((1.73, 0, 3.9), (4.2, 0, 2.0)), ((-1.25, 0, 8.8), (1.7, 0, 6.5)), ((-3.4, 0, 6.2), (-1.2, 0, 4.0))):
        r.rope(a, b, 0.013)
    # The rails of the head, below the bowsprit.
    for s in (1, -1):
        for z in (1.15, 0.85, 0.55):
            r.tube("gilt", [(3.7, 0.55 * s, z), (4.15, 0.34 * s, z - 0.12), (4.62, 0.05 * s, z + 0.08)], 0.035, 6)


def broad(r, brace):
    """The right ship's two masts: a course, a topsail, a topgallant and a royal on each, and the cage above."""
    for x, k in ((1.28, 1.0), (-1.28, 1.02)):
        r.square_mast((x, 0, 0.6), (x - 0.05, 0, 7.25 * k), (3.2 * k, 5.0 * k), ((3.0 * k, 1.3, 1.2, 1.42), (4.77 * k, 0.98), (5.78 * k, 0.68), (6.3 * k, 0.42)), brace, 0.98, 1.0, 0.1, 0.24)
        cage(r, (x - 0.05, 0, 6.72 * k))
    r.tube("spar", [(3.5, 0, 1.1), (4.6, 0, 1.6), (6.2, 0, 2.2)], [0.09, 0.06, 0.03], 9)
    for a, b in (((1.25, 0, 6.6), (6.1, 0, 2.18)), ((1.25, 0, 5.0), (5.4, 0, 1.9)), ((-1.3, 0, 6.8), (1.2, 0, 5.7)), ((-1.3, 0, 5.1), (1.25, 0, 3.2))):
        r.rope(a, b, 0.014)
    r.tube("spar", [(-3.9, 0, 1.2), (-5.2, 0, 1.75)], [0.06, 0.035], 7)


def staysails(r, brace):
    """The right ship's sails of another cloth: between her masts, and four before the foremast."""
    lee = math.copysign(1.0, -brace or 1)
    r.fore_and_aft((-1.2, 0, 6.5), (1.05, lee * 0.05, 4.4), (0.0, lee * 0.75, 1.6), (0, lee * 0.35, 0))
    r.fore_and_aft((-1.2, 0, 4.1), (0.95, lee * 0.05, 2.5), (0.3, lee * 0.7, 1.25), (0, lee * 0.25, 0))
    for (hx, hz), (tx, tz), (cx, cz) in (((1.5, 5.9), (6.0, 2.2), (4.95, 1.5)), ((1.55, 4.9), (5.1, 1.95), (4.1, 1.4)), ((1.6, 4.0), (4.25, 1.7), (3.3, 1.3)), ((1.65, 3.2), (3.45, 1.5), (2.55, 1.15))):
        r.fore_and_aft((hx, 0, hz), (tx, 0, tz), (cx, lee * 0.8, cz), (0, lee * 0.4, 0))
    r.fore_and_aft((-1.45, 0, 3.4), (-1.45, 0, 1.2), (-4.4, lee * 0.5, 1.35), (0, lee * 0.4, 0))


def placed(at, yaw, scale=1.0, heel=0.0, sink=0.0):
    return Matrix.Translation(Vector(at) - Vector((0, 0, sink))) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(heel), 4, "X") @ Matrix.Scale(scale, 4)


def common():
    return {"cloth": V.canvas((166, 158, 142), 0.15, 1.3), "spar": V.plain("m_spar", (104, 70, 44), 0.35, stretch=(1, 1, 0.3)), "rope": V.plain("m_rope", (52, 40, 30), 0.2),
            "gilt": V.plain("m_gilt", (170, 126, 60), 0.35, 0.45, 0.5), "dark": V.plain("m_dark", (14, 11, 10), 0.1)}


def the_ships():
    """Both, each a list of its things."""
    V.timber("m_hull_frigate", ((0, (20, 18, 18)), (0.1, (42, 32, 28)), (0.42, (26, 22, 20)), (0.48, (66, 52, 38)), (0.7, (26, 22, 20)), (0.75, (50, 38, 30)), (0.94, (34, 28, 24))))
    left = V.ship("frigate", LEFT, -66.5, 8, sails=CANVAS, worn=0.75, light=0.16, seed=11, thin=1.7, rig=bow_on)
    at, yaw, size, sink, brace = RIGHT, -38.0, 1.1, 0.7, 32
    right = V.ship("frigate", at, yaw, brace, sails=CANVAS, worn=0.85, light=0.16, scale=size, sink=sink, seed=23, thin=1.6, rig=broad)
    r = V.Rig(31, 1.5)
    staysails(r, brace)
    right += r.done({**common(), "cloth": V.canvas(OCHRE, 0.2, 0.7)}, placed(at, yaw, size, 0.0, sink), {"cloth": "cloth"})
    return left, right


def sunken(masts, seed, size=1.0, sag=0.5):
    """What stands above the water of a ship that has gone down: her masts, leaning, with their yards askew and the ropes that
    are left. masts are (foot, truck, [(share of the height, half a yard, degrees askew)], whether the cage is on)."""
    r = V.Rig(seed, 1.6)
    heads = []
    for foot, truck, yards, caged in masts:
        foot, truck = Vector(foot), Vector(truck)
        r.tube("spar", [foot.lerp(truck, k) for k in (0, 0.55, 0.56, 1.0)], [0.085 * size, 0.07 * size, 0.05 * size, 0.025 * size], 8)
        if caged:
            cage(r, foot.lerp(truck, 0.9), 0.24 * size, 0.38 * size)
        ends = []
        for share, half, askew in yards:
            c, a = foot.lerp(truck, share) - Vector((0, 0.12, 0)), math.radians(askew)
            d = Vector((math.cos(a), 0.15, math.sin(a))) * half
            r.tube("spar", [c - d, c, c + d], [0.02 * size, 0.045 * size, 0.02 * size], 7)
            ends += [c - d, c + d]
            for e in (c - d, c + d):
                r.rope(e, foot.lerp(truck, min(0.98, share + 0.3)), 0.012, 0.03)
        for s in (-1, 1):
            for k in range(4):
                r.rope(foot.lerp(truck, 0.86), foot + Vector((s * (0.75 + 0.22 * k) * size, 0.3 * s, 0)), 0.012 * 1.4)
        for k in range(1, 9):
            r.rope(foot + (foot.lerp(truck, 0.86) - foot) * (k / 10) + Vector((-0.75 * size * (1 - k / 10), -0.3 * (1 - k / 10), 0)), foot + (foot.lerp(truck, 0.86) - foot) * (k / 10) + Vector((-1.41 * size * (1 - k / 10), -0.3 * (1 - k / 10), 0)), 0.011)
        heads.append((foot, truck, ends))
    for (f0, t0, e0), (f1, t1, e1) in zip(heads, heads[1:]):
        r.rope(f0.lerp(t0, 0.88), f1.lerp(t1, 0.72), 0.014, sag)
        r.rope(f0.lerp(t0, 0.55), f1.lerp(t1, 0.2), 0.014, sag * 0.7)
        if e0 and e1:
            r.rope(e0[-1], e1[0], 0.012, sag)
    return r.done(common(), Matrix.Identity(4), {"cloth": "cloth"})


def floating(spars):
    """Spars that lie in the water: (one end, the other, half its thickness, its colour)."""
    out = []
    for k, (a, b, r, colour) in enumerate(spars):
        p = V.Parts()
        a, b = Vector(a), Vector(b)
        p.tube("spar", [a.lerp(b, i / 6) + Vector((0, 0, 0.02 * math.sin(i * 2.1 + k))) for i in range(7)], [r * v for v in (0.7, 0.95, 1.0, 1.0, 0.95, 0.85, 0.6)], 9)
        out.append(p.done({"spar": V.plain("m_drift_%d" % k, colour, 0.4, stretch=(1, 1, 0.3))}, Matrix.Identity(4), {}))
    return out


def hills():
    """Bare rounded islands beyond, in two ranks, along the outlines of the original's: the middle, half the width and the height
    of each, in units, as they are 236 off and further."""
    near = ((-26, 33, 8.8), (-8, 20, 7.6), (22, 21, 8.6), (54, 12.5, 11.6), (100, 25, 9.6), (118, 17, 8.4), (-95, 24, 3.0))
    back = ((-96, 27, 13.4), (-74, 18, 11.0), (-30, 22, 14.6), (5, 17, 13.8), (28, 9, 10.4), (92, 16, 12.6), (118, 27, 14.4), (142, 17, 13.0))
    rnd = np.random.default_rng(5)

    def height(row, y0, deep, seed):
        def h(X, Y):
            out = np.full_like(X, -3.0)
            for x, half, high in row:
                y = y0 + rnd.uniform(-2, 6)
                q = ((X - x) / half) ** 2 + ((Y - y) / deep) ** 2
                out = np.maximum(out, high * np.sign(1 - q) * np.abs(1 - q) ** 0.9)
            rough = M.rumple(X, Y, 11.0, seed, 6)
            return out + np.where(out > -2.5, 2.4 * rough * np.clip((out + 1.5) / 4, 0, 1), 0) - 0.35
        return h
    import picture_surfaces as Q
    rock = Q.land((26, 30, 28), (48, 54, 48), (70, 72, 70), 0.22, 1.0, name="m_isles", patches=0.45)
    a = M.terrain(-150, 170, 226, 268, 0.6, height(near, 246, 15, 3), rock)
    b = M.terrain(-170, 200, 290, 340, 0.8, height(back, 314, 20, 4), rock)
    return a, b


# --- morning, 1182..1536 ------------------------------------------------------------------------------------

def rocking(objs, foot, seed):
    """The ship on the swell: a function of the seconds."""
    from end_shore import carried
    e = carried(objs, "ship")
    foot = Vector(foot)

    def set_(t):
        roll, trim = math.radians(0.9 * math.sin(t * 0.55 + seed)), math.radians(0.6 * math.sin(t * 0.43 + 2.1 * seed))
        e.matrix_world = Matrix.Translation(foot + Vector((0, 0, 0.05 * math.sin(t * 0.6 + seed)))) @ Matrix.Rotation(roll, 4, "X") @ Matrix.Rotation(trim, 4, "Y") @ Matrix.Translation(-foot)
    return set_


def morning():
    from end_shore import Water
    cam = T.camera()

    def look(f):
        T.aim(cam, path([(k, at) for k, at, _ in MORNING], f), 0.0, path([(k, p) for k, _, p in MORNING], f))
    look(1372)
    overcast((116, 120, 126), (146, 149, 153), (190, 192, 193), (146, 150, 154), 0.62)
    M.sun(-150, 40, 0.5, (246, 244, 238), 12)
    sea = Water(cam, 0.0, deep=(24, 34, 42), body=(44, 58, 64), haze=(150, 157, 160), haze_most=0.0, ripple=2.0, crest=(134, 148, 150), rough=0.3, caps=0.25, rows=900, cols=1300, wide=1.3, chop=0.5, swell=0.5, rate=10 / RATE)
    left, right = the_ships()
    ride = [rocking(left, LEFT, 0.4), rocking(right, RIGHT, 1.9)]
    sunken((((-1.3, 44.0, -0.6), (-0.78, 44.0, 5.35), ((0.78, 1.25, -6), (0.42, 1.5, -9)), True), ((1.6, 44.6, -0.6), (2.35, 44.6, 5.5), ((0.74, 1.2, -7), (0.35, 1.35, -5)), False)), 5)
    sunken((((-13.6, 36.0, -0.4), (-12.2, 36.0, 3.7), ((0.6, 0.9, 40),), False), ((-12.7, 35.0, -0.3), (-13.9, 35.4, 1.6), (), False)), 6)
    sunken((((16.8, 28.6, -0.4), (14.6, 29.4, 1.7), ((0.5, 0.8, 60),), True),), 7)
    floating((((-3.3, 32.6, 0.02), (-0.9, 31.6, 0.06), 0.085, (196, 188, 170)), ((-6.6, 28.2, 0.0), (-5.5, 28.5, 0.05), 0.06, (120, 92, 64)), ((3.2, 27.0, 0.0), (4.1, 26.4, 0.08), 0.07, (110, 84, 60)), ((-9.5, 40.0, 0.0), (-8.1, 40.4, 0.06), 0.07, (104, 82, 62))))
    hills()
    mist = Mist((58, 67, 74), (146, 152, 155), 1.15, cam).over()

    def animate(f):
        look(f)
        t = (f - 1182) / RATE
        sea.set(f - 1182)
        for r in ride:
            r(t)
        mist.set(t, path([(1182, 0.045), (1200, 0.12), (1222, 0.27), (1536, 0.3)], f))
        # To black, in the original's time.
        bpy.context.scene.view_settings.exposure = 2.2 * math.log2(1.0 - 0.985 * min(1.0, max(0.0, (f - 1385) / 151.0)))
        return cam

    return animate
