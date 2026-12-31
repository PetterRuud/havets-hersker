"""The intro's guns (intro_films.py): the linstock that comes down to the touch-hole (0 to 24), and the muzzle that goes off at us
(25 to 37). The camera stands still in both; where things are is read off the original's pictures. A unit is a metre."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import end_town as T
import missions_fire as FI
import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import ship_kit as K
import town_surfaces as S
from film_kit import path, smooth

SAMPLES = {"linstock": 128, "muzzle": 96}
RATE = 12.0
ID = Matrix.Identity(4)


def cast_iron(name="m_gun", rust=0.35):
    """Black iron, pitted and scaled, with rust where the scale is off."""
    n = S.Net(name, 0.42, 0.5)
    n.b.inputs["Metallic"].default_value = 0.55
    at = n.node("TexCoord").outputs["Object"]
    pits, scale, broad = n.noise(at, 46.0, 4, 0.75), n.noise(at, 15.0, 6, 0.7), n.noise(at, 3.2, 4, 0.6)
    c = n.mix(n.span(scale, 0.36, 0.64, 0.0, 1.0), S.lin(46, 44, 46), S.lin(112, 112, 120))
    red = n.math("MULTIPLY", n.span(broad, 0.50, 0.66, 0.0, 1.0), n.span(scale, 0.40, 0.56, 1.0, 0.2))
    c = n.mix(n.math("MULTIPLY", red, rust), c, S.lin(118, 60, 34))
    holes = n.span(pits, 0.30, 0.40, 1.0, 0.0)
    c = n.times(c, n.span(holes, 0.0, 1.0, 1.0, 0.25))
    n.put(n.b.inputs["Roughness"], n.math("ADD", n.span(scale, 0.3, 0.7, 0.30, 0.52), n.math("MULTIPLY", red, 0.3)))
    n.bump(n.math("SUBTRACT", n.math("MULTIPLY", scale, 0.7), n.math("MULTIPLY", holes, 0.8)), 0.85, 0.006)
    return n.done(c)


def ball(r, n=20):
    return [(r * math.sin(k), -r * math.cos(k)) for k in np.linspace(0.0, math.pi, n)]


def barrel(iron):
    """A gun along +z from its breech, its breech ring at 0 and its muzzle at 2.05; the bore is 0.066 wide. Up is its +y."""
    p = [(0.0, -0.30), (0.05, -0.295), (0.075, -0.25), (0.07, -0.20), (0.05, -0.165), (0.055, -0.14), (0.12, -0.10), (0.185, -0.05), (0.20, -0.035), (0.232, -0.03), (0.238, -0.015), (0.238, 0.03), (0.232, 0.045),
         (0.213, 0.05), (0.208, 0.33), (0.216, 0.335), (0.219, 0.35), (0.219, 0.375), (0.214, 0.39), (0.200, 0.395), (0.192, 0.92), (0.205, 0.925), (0.209, 0.94), (0.209, 0.985), (0.204, 1.0), (0.184, 1.01), (0.165, 1.30),
         (0.176, 1.31), (0.176, 1.36), (0.158, 1.37), (0.140, 1.78), (0.150, 1.80), (0.150, 1.83), (0.140, 1.85), (0.150, 1.93), (0.166, 1.99), (0.168, 2.02), (0.160, 2.05), (0.075, 2.05), (0.067, 2.043), (0.066, 2.0), (0.066, 1.3), (0.0, 1.3)]
    made = [M.turned(p, iron, 96, "gun")]
    # The band's bolts and the lugs on the reinforce.
    for a in (-34, -12, 12, 34, 60, -60):
        q = math.radians(a)
        made.append(M.box((0.212 * math.sin(q), 0.212 * math.cos(q), 0.962), (0.034, 0.026, 0.05), iron, (0, 0, -q)))
    return made


def backdrop(cam, far, low, high, scale=0.9):
    """Smoke that fills the picture behind: gives back (the time, how much light is in it)."""
    m = bpy.data.materials.new("m_behind")
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    x, y, z = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Position"]).outputs[:3]
    time, much = n.node("Value").outputs[0], n.node("Value").outputs[0]
    time.default_value, much.default_value = 0.0, 1.0
    at = n.node("CombineXYZ", n.math("SUBTRACT", x, n.math("MULTIPLY", time, 0.10)), n.math("MULTIPLY", time, 0.12), n.math("SUBTRACT", z, n.math("MULTIPLY", time, 0.16))).outputs[0]
    bend = n.noise(at, 0.7 * scale, 3, 0.5)
    at = n.node("VectorMath", at, n.times(n.node("CombineXYZ", bend, bend, bend).outputs[0], 1.3), operation="ADD").outputs[0]
    lump = n.math("ADD", n.math("MULTIPLY", n.noise(at, scale, 7, 0.58), 0.75), n.math("MULTIPLY", n.noise(at, 3.1 * scale, 5, 0.6), 0.25))
    c = n.mix(n.span(lump, 0.36, 0.66, 0.0, 1.0), S.lin(*low), S.lin(*high))
    glow = n.node("Emission", n.times(c, much), 1.0)
    n.t.links.new(glow.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    a, b = T.seen(cam, -200, -120, far), T.seen(cam, 840, 520, far)
    o = M.put([(a.x, a.y, b.z), (b.x, a.y, b.z), (b.x, a.y, a.z), (a.x, a.y, a.z)], [(0, 1, 2, 3)], m, "behind")
    o.visible_diffuse = o.visible_shadow = False
    return time, much


def along(at, way, up=(0, 0, 1)):
    """The place of a thing made along +z with its top on +y."""
    z = Vector(way).normalized()
    x = Vector(up).cross(z).normalized() * -1.0
    y = z.cross(x)
    if y.z < 0:
        x, y = -x, -y
    return Matrix.Translation(at) @ Matrix((x, y, z)).transposed().to_4x4()


# --- linstock, 0..24 ------------------------------------------------------------------------------------------

TIP = [(0, (322, 112)), (4, (347, 150)), (8, (366, 172)), (12, (360, 178)), (16, (358, 180)), (20, (358, 181)), (24, (365, 186))]


def linstock():
    cam = T.camera()
    T.aim(cam, (0, 0, 0), 0, 0)
    cam.data.clip_start = 0.02
    iron = cast_iron()
    # The gun lies across the picture, its muzzle away to the right and a little nearer; we see its upper side.
    way = Vector((1.0, -0.34, 0.075)).normalized()
    hole = T.seen(cam, 370, 268, 1.28)
    place = along(hole - Vector((0, 0, 0.206)) - way * 0.62, way)
    for o in barrel(iron):
        o.matrix_world = place @ o.matrix_world
    # The plate before the vent, the vent's boss, and two slow wires that stand up out of it.
    plate = M.soft(M.box((0, 0, 0), (0.12, 0.05, 0.27), iron), 0.008)
    plate.matrix_world = place @ Matrix.Translation((0, 0.222, 0.19))
    boss = M.turned([(0.058, -0.02), (0.057, 0.004), (0.050, 0.024), (0.034, 0.038), (0.014, 0.044), (0.010, 0.036), (0.0, 0.03)], iron, 40, "vent")
    boss.matrix_world = place @ Matrix.Translation((0, 0.200, 0.62)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    vent = place @ Vector((0, 0.246, 0.62))
    wire = Q.simple((120, 62, 30), 0.6, 0.3, "m_wire", 0.3, 40)
    wires = []
    for s, high, bend in ((-0.017, 0.115, 0.012), (0.017, 0.135, 0.020)):
        p = V.Parts()
        p.tube("w", [(s, 0, -0.01), (s * 1.1, 0, high * 0.4), (s * 0.9 + bend * 0.3, 0, high * 0.8), (s + bend, 0, high)], 0.0022, 6)
        wires.append(p.done({"w": wire}, ID, {})[0])
        wires[-1].location = vent

    # The linstock: a stave wound with match cord, red with dried paint, burnt black at its end.
    n = S.Net("m_linstock", 0.8, 0.2)
    at = n.node("TexCoord").outputs["Object"]
    x = n.node("SeparateXYZ", at).outputs[0]
    grain, spots = n.noise(at, 22.0, 5, 0.7, (0.12, 1.0, 1.0)), n.noise(at, 60.0, 4, 0.75, (0.35, 1.0, 1.0))
    burnt = n.math("ADD", n.span(x, -0.44, -0.16, 0.0, 1.0), n.math("MULTIPLY", n.math("SUBTRACT", spots, 0.5), 2.2))
    c = n.mix(n.span(burnt, 0.25, 0.6, 0.0, 1.0), n.times(S.lin(150, 58, 34), n.span(grain, 0.3, 0.7, 0.5, 1.25)), S.lin(16, 12, 10))
    n.bump(n.math("ADD", grain, spots), 0.8, 0.008)
    n.b.inputs["Emission Strength"].default_value = 0.9
    n.put(n.b.inputs["Emission Color"], n.times(S.lin(255, 92, 20), n.math("MULTIPLY", n.span(x, -0.09, -0.005, 0.0, 1.0), n.span(spots, 0.52, 0.62, 0.0, 1.0))))
    stave = n.done(c)
    p = V.Parts()
    p.tube("w", [(-1.1, 0, -0.01), (-0.7, 0, 0.028), (-0.4, 0, 0.026), (-0.2, 0, 0.010), (-0.012, 0, -0.018), (0.0, 0, -0.02)], [0.030, 0.032, 0.034, 0.036, 0.037, 0.031], 20)
    stick = p.done({"w": stave}, ID, {})[0]

    # Its flame: two tongues of a real fire that are carried with it.
    for r, high, lean, seed, heat in ((0.085, 0.72, (0.02, 0.02), 5, 0.72), (0.050, 0.46, (0.13, -0.02), 11, 0.5), (0.034, 0.24, (-0.07, -0.02), 17, 0.5)):
        FI.flame((0, 0, 0), r, high, seed, lean, heat, 1.0, (1.0, 0.36, 0.05), 15)
    tongues = [o for o in bpy.data.objects if o.name.startswith("flame")]
    low = [Vector(o.location) for o in tongues]
    fire = FI.firelight((0, 0, 0), 0.0, 0.05, (255, 138, 44))
    FI.LIGHTS.clear()
    ember = K.shining((255, 190, 96), 5.0, "m_spark")
    sparks = []
    rnd = np.random.default_rng(4)
    for k in range(34):
        q = V.Parts()
        q.tube("e", [(-0.0035, 0, 0), (0.0035, 0, 0)], 0.0011, 5)
        o = q.done({"e": ember}, ID, {})[0]
        o.visible_shadow = False
        sparks.append((o, rnd.uniform(-0.5, 0.75), rnd.uniform(0.35, 1.0), int(rnd.integers(3, 6)), int(rnd.integers(0, 6))))

    time, much = backdrop(cam, 3.4, (6, 6, 7), (66, 67, 76))
    # The cold light from the open port on the right, the fire's on the rest.
    R.room_light((0.10, 0.12, 0.18), 0.10, 0.10)
    cold = R.lamp(Vector((1.5, 0.02, -0.30)), T.seen(cam, 540, 340, 1.2), 13.0, (0.5, 0.8), (196, 210, 255), 90)
    cold.visible_glossy = True

    def animate(f):
        FI.burn(f / RATE * 1.4, 0.0)
        px = path(TIP, f)
        tip = T.seen(cam, px[0], px[1] - 4, 1.24)
        stick.matrix_world = Matrix.Translation(tip) @ Matrix.Rotation(math.radians(3.0 - 0.10 * f), 4, "Y")
        for o, q in zip(tongues, low):
            o.location = tip + q + Vector((-0.035, 0.0, -0.045))
        flare = 1.0 + 0.22 * math.sin(f * 2.1) + 0.14 * math.sin(f * 4.7 + 1.0)
        fire.location = tip + Vector((-0.02 + 0.012 * math.sin(3.1 * f), -0.06, 0.09))
        fire.data.energy = 36.0 * flare * smooth((f + 2) / 5.0)
        lit = smooth((f - 9) / 3.0)                           # the wires burn down once the fire has touched them
        left = 1.0 - 0.8 * smooth((f - 10) / 13.0)
        for o in wires:
            o.matrix_world = Matrix.Translation(vent) @ Matrix.Diagonal((1, 1, left, 1))
        for o, way_, far, long, start in sparks:
            k = ((f + start) % long) / long
            o.hide_render = lit < 0.5
            end = vent + Vector((0, 0, 0.125 * left))
            o.matrix_world = Matrix.Translation(end + Vector((0.11 * far * k * way_ + 0.03 * k, -0.02, 0.12 * far * math.sin(2.2 * k)))) @ Matrix.Rotation(-math.atan2(1 - 1.6 * k, way_ + 0.2), 4, "Y") @ Matrix.Scale(1.5 - k, 4)
        time.default_value = 1.4 + f / RATE
        much.default_value = 0.26 + 0.80 * smooth(f / 18.0) + 0.10 * (flare - 1)
        return cam
    return animate


# --- muzzle, 25..37 -------------------------------------------------------------------------------------------

def carriage(place, wood_, iron):
    """A sea carriage round a gun lying as barrel() lies: two cheeks stepped down behind, an axle, a ring on the cheek."""
    for s in (-1, 1):
        steps = [(-0.42, 1.62), (0.10, 1.62), (0.10, 1.30), (0.02, 1.27), (0.02, 1.02), (-0.06, 0.98), (-0.06, 0.70), (-0.14, 0.66), (-0.14, 0.30), (-0.42, 0.30)]
        v = [(s * 0.245 + d, y, z) for d in (-0.055, 0.055) for y, z in steps]
        k = len(steps)
        f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)]
        o = M.soft(M.put(v, f, wood_, "cheek"), 0.012)
        o.matrix_world = place
        t = V.Parts()
        t.tube("i", [(s * 0.245 + s * 0.062, -0.12 + 0.05 * math.sin(a), 1.44 + 0.05 * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.009, 8)
        t.tube("i", [(s * 0.20, 0.0, 1.38), (s * 0.325, 0.0, 1.38)], 0.02, 14)
        t.done({"i": iron}, place, {})
        for y, z in ((0.02, 1.55), (-0.30, 1.5), (-0.30, 0.9)):
            b = M.turned([(0.0, 0.012), (0.014, 0.010), (0.02, 0.0)], iron, 16, "bolt")
            b.matrix_world = place @ Matrix.Translation((s * 0.30, y, z)) @ Matrix.Rotation(s * math.pi / 2, 4, "Y")
    b = M.soft(M.box((0, 0, 0), (0.72, 0.14, 0.14), wood_), 0.01)
    b.matrix_world = place @ Matrix.Translation((0, -0.36, 1.45))


def glare(name):
    """The material of what a glass does with a light: a card with "kind" 0 a ball of glow, 1 a thin ring, 2 rays, 3 a pale disc
    with a coloured rim, 4 light over everything. "thick" is how strong; the colour is the object's own."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    own = lambda key, what="Fac": n.node("Attribute", attribute_type="OBJECT", attribute_name=key).outputs[what]  # noqa: E731
    kind, thick = own("kind"), own("thick")
    x, y, _ = n.node("SeparateXYZ", n.colour_of("card")).outputs[:3]
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    is_ = lambda k: n.math("COMPARE", kind, float(k), 0.1)  # noqa: E731
    core = n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", off, 2.0), -90.0))
    fall = n.math("SUBTRACT", 1.0, off)
    glow = n.math("ADD", n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", fall, 0.0), 1.7), 0.85), n.math("MULTIPLY", core, 4.0))
    ring = n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", off, 0.92), 2.0), -3200.0))
    angle = n.math("ARCTAN2", y, x)
    ray = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", n.math("COSINE", angle), 5.0), n.math("MULTIPLY", n.math("SINE", angle), 5.0), 3.3).outputs[0], 1.6, 3, 0.7)
    rays = n.math("MULTIPLY", n.span(ray, 0.60, 0.70, 0.0, 1.0), n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", fall, 0.0), 1.3), 1.0))
    disc = n.math("ADD", n.math("MULTIPLY", n.span(off, 0.93, 0.95, 1.0, 0.0), n.span(off, 0.0, 0.95, 0.35, 0.75)), n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", off, 0.94), 2.0), -1800.0)), 0.8))
    much = 0.0
    for k, v in enumerate((glow, ring, rays, disc, 1.0)):
        much = n.math("ADD", n.math("MULTIPLY", is_(k), v), much)
    c = n.mix(n.math("MULTIPLY", is_(0), n.math("MINIMUM", core, 1.0)), own("tone", "Color"), S.lin(255, 250, 240))
    light = n.node("Emission", c, n.math("MULTIPLY", much, thick))
    add = n.node("AddShader", light.outputs[0], n.node("BsdfTransparent").outputs[0])
    n.t.links.new(add.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


def muzzle():
    cam = T.camera()
    T.aim(cam, (0, 0, 0), 0, 0)
    cam.data.clip_start = 0.02
    iron = cast_iron("m_gun_dark", 0.12)
    oak = Q.wood((112, 92, 76), "m_carriage", "z", None, 0.55, fine=1.6)
    face = T.seen(cam, 425, 225, 1.34)
    way = Vector((-0.44, -1.0, 0.01)).normalized()
    place = along(face - way * 2.05, way)
    for o in barrel(iron):
        o.matrix_world = place @ o.matrix_world
    carriage(place, oak, iron)
    # The next gun down the side.
    other = T.seen(cam, -2, 226, 1.62)
    for o in barrel(iron):
        o.matrix_world = along(other - way * 2.05, way) @ o.matrix_world
    carriage(along(other - way * 2.0, way), oak, iron)
    # The timber of the port's sill before us, cut for the lashings.
    keys = [(116, 372), (122, 322), (134, 316), (146, 322), (158, 340), (180, 352), (194, 346), (200, 322), (206, 313), (218, 313), (226, 324), (236, 342), (262, 351), (290, 344), (308, 322), (324, 312), (332, 372)]
    line = [(x, path([(a, b) for a, b in keys], x)) for x in np.arange(116, 332.5, 2.0)]
    a, b = [T.seen(cam, x, y, 1.18) for x, y in line], [T.seen(cam, x, y, 1.18) + Vector((0, 0.16, 0)) for x, y in line]
    k = len(line)
    M.soft(M.put(a + b, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)], oak, "sill"), 0.006)
    M.soft(M.box(T.seen(cam, 600, 330, 1.12), (0.135, 0.12, 0.45), oak), 0.012)

    time, much = backdrop(cam, 6.0, (12, 12, 13), (50, 49, 52), 0.8)
    R.room_light((0.20, 0.21, 0.26), 0.30, 0.16)
    R.lamp(Vector((-1.6, -0.6, 1.5)), face, 17.0, (0.8, 0.8), (214, 218, 232), 110)
    R.lamp(Vector((-1.4, 0.4, 0.2)), other, 2.4, (0.3, 0.3), (255, 150, 112), 90)

    class Eye:
        at = Vector((0, 0, 0))
    glass = glare("m_glare")
    bore = face - way * 0.30
    cards = []

    def shine(kind, tone, seed=0.0):
        o = K.card(Eye, glass, seed, "glare")
        o["kind"], o["thick"], o["tone"] = float(kind), 0.0, S.lin(*tone)
        cards.append(o)
        return o
    ball_, ring, rays = shine(0, (255, 150, 132)), shine(1, (255, 130, 124)), shine(2, (255, 196, 186))
    ghosts = [(shine(3, tone), at, size, much_) for tone, at, size, much_ in (((92, 124, 206), (214, 134), 48, 0.24), ((130, 190, 130), (290, 168), 20, 0.18), ((200, 214, 160), (258, 160), 4, 0.5), ((150, 206, 150), (276, 166), 7, 0.35))]
    veil = shine(4, (206, 200, 190))
    burst = K.lamp(face + way * 0.10, 0.0, (255, 168, 140), 0.05)
    within = K.lamp(bore + way * 0.1, 0.0, (255, 170, 150), 0.02)

    def put(o, px, py, d, size, thick):
        o.matrix_world = Matrix.Translation(T.seen(cam, px, py, d)) @ Matrix.Scale(size * d / T.FOCUS, 4)
        o["thick"] = float(thick)
        o.hide_render = thick <= 0.001
        o.update_tag()

    def animate(f):
        t = f - 25
        grown = path([(25, 0.0), (26, 16.0), (27, 40.0), (28, 66.0), (29, 92.0), (30, 118.0), (31, 142.0), (33, 172.0), (35, 205.0), (37, 250.0)], f)
        put(ball_, 425, 225, 1.24 if f > 27 else 1.44, max(1.0, grown), 0.0 if f < 26 else path([(26, 1.15), (31, 1.1), (37, 1.5)], f))
        put(ring, 425, 225, 1.21, 0.30 * grown + 14, 0.0 if f < 29 else 0.55)
        put(rays, 425, 225, 1.22, 0.92 * grown, 0.0 if f < 28 else 0.55)
        for o, (px, py), size, thick in ghosts:
            k = path([(28, 0.0), (29, 0.34), (31, 1.0), (33, 1.95), (35, 3.0), (37, 4.2)], f)
            away = path([(29, 0.96), (31, 1.0), (37, 0.92)], f)
            put(o, 425 + (px - 425) * away, 225 + (py - 225) * away, 1.18, max(0.5, size * k), 0.0 if f < 29 else thick * path([(29, 0.6), (31, 1.0), (37, 0.42)], f))
        put(veil, 425, 225, 1.15, 900, path([(31, 0.0), (33, 0.05), (35, 0.12), (37, 0.22)], f))
        burst.data.energy = path([(26, 0.0), (28, 0.6), (31, 2.6), (34, 4.0), (37, 5.5)], f)
        within.data.energy = path([(25, 0.0), (26, 0.15), (27, 0.35), (37, 0.5)], f)
        time.default_value = 3.0 + 2.0 * t / RATE
        much.default_value = path([(25, 0.8), (30, 1.0), (33, 1.9), (35, 3.8), (37, 7.0)], f)
        return cam
    return animate
