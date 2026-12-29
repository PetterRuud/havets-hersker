"""What the ship page's five films share (ship_films.py): the way from a place in the original's picture to a place in the
scene, a ship rigged by where its masts, yards and sails are seen, rock along a traced outline, the skies, and water that is
after a film's length as it was at its start. Imported inside Blender.

A place in a picture is given in 1280 x 960, the page's 640 x 480 twice over (the original's frames are 640 x 240, shown twice
as high)."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools", "comfyui", "missions_ny")]
import missions_fire as F  # noqa: E402
import missions_scenes as M  # noqa: E402
import open_sea as O  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402
import town_surfaces as S  # noqa: E402

W, H = 1280, 960
TAU = math.tau

# The grain of a ship's wood goes with the ship.
S.Net.where = lambda self: self.node("TexCoord").outputs["Object"]


def tide(k, cosines, sines=()):
    """A movement made of whole swings over the film, nothing at its start: how much of a cosine and of a sine of one, two, three
    ... of them."""
    return sum(a * (math.cos(TAU * (i + 1) * k) - 1) for i, a in enumerate(cosines)) + sum(b * math.sin(TAU * (i + 1) * k) for i, b in enumerate(sines))


def cycle(k, times, phase=0.0):
    """A sine that goes a whole number of times over the film (k 0 to 1)."""
    return math.sin(TAU * times * k + phase)


# --- The eye -------------------------------------------------------------------------------------------

class Eye:
    """The camera at `at`, looking along +y; f how many pixels a unit is at a distance of one, horizon the row the horizon
    lies on."""

    def __init__(self, at, f, horizon):
        d = bpy.data.cameras.new("eye")
        d.sensor_width, d.lens, d.clip_start, d.clip_end = 36.0, 36.0 * f / W, 0.05, 40000
        self.o = bpy.data.objects.new("eye", d)
        bpy.context.scene.collection.objects.link(self.o)
        bpy.context.scene.camera = self.o
        self.at, self.f, self.horizon = Vector(at), f, horizon
        self.o.location = at
        self.o.rotation_euler = (math.pi / 2 + math.atan((horizon - H / 2) / f), 0, 0)
        self.turned = self.o.rotation_euler.to_matrix()

    def ray(self, px, py):
        return self.turned @ Vector(((px - W / 2) / self.f, (H / 2 - py) / self.f, -1.0))

    def lie(self, px, py, z=0.0):
        """The point at height z seen at a point of the picture."""
        d = self.ray(px, py)
        return self.at + d * ((z - self.at.z) / d.z)

    def far(self, px, py, away):
        """The point `away` along +y seen at a point of the picture."""
        d = self.ray(px, py)
        return self.at + d * (away / d.y)

    def shown(self, p):
        v = self.turned.transposed() @ (Vector(p) - self.at)
        return W / 2 - self.f * v.x / v.z, H / 2 + self.f * v.y / v.z

    def unit(self, p):
        """How many pixels a unit is at p."""
        return self.f / abs((self.turned.transposed() @ (Vector(p) - self.at)).z)


# --- The ships -----------------------------------------------------------------------------------------

class Rig(V.Rig):
    """A ship at `at`, its bow towards yaw (degrees from +x), put together from where the parts of it are seen by the eye.
    Everything is kept in the ship's own frame: the bow +x, port +y, the water z 0."""

    def __init__(self, eye, at, yaw, seed=1, thin=1.0, scale=1.0, roll=0.0, trim=0.0):
        super().__init__(seed, thin)
        self.eye, self.stuff, self.group = eye, "cloth", ""
        self.place = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(scale, 4)
        self.lean = Matrix.Rotation(math.radians(trim), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X")
        self.back = (self.place @ self.lean).inverted()

    def add(self, key, *rest):
        """Sails go to self.stuff, another cloth when it is set; what is added while self.group is set can be turned by itself."""
        super().add((self.stuff if key == "cloth" else key) + ("@" + self.group if self.group else ""), *rest)

    def _on(self, px, py, through, normal):
        a, d = self.back @ self.eye.at, self.back.to_3x3() @ self.eye.ray(px, py)
        n = Vector(normal)
        return a + d * ((Vector(through) - a).dot(n) / d.dot(n))

    def mid(self, px, py, y=0.0):
        """What is seen at a point of the picture and stands y to port of the ship's middle."""
        return self._on(px, py, (0, y, 0), (0, 1, 0))

    def across(self, px, py, x, brace=0.0):
        """The same, in the upright plane through x that the yards of a mast lie in; brace turns their port ends forward."""
        b = math.radians(brace)
        return self._on(px, py, (x, 0, 0), (math.cos(b), -math.sin(b), 0))

    def level(self, px, py, z):
        return self._on(px, py, (0, 0, z), (0, 0, 1))

    def seen(self, p):
        return self.eye.shown(self.place @ self.lean @ Vector(p))

    # ---- the parts

    def pole(self, truck, foot, r=0.13):
        """A mast from where its head and its foot are seen; returns the point of it at a row of the picture."""
        a, b = self.mid(*foot), self.mid(*truck)
        self.mast(a, b, r)

        def at(row):
            lo, hi = 0.0, 1.0
            for _ in range(30):
                k = (lo + hi) / 2
                lo, hi = (k, hi) if self.seen(a.lerp(b, k))[1] > row else (lo, k)
            return a.lerp(b, k)
        return at

    def spar(self, a, b, r=0.05, key="spar"):
        a, b = Vector(a), Vector(b)
        self.tube(key, [a.lerp(b, k) for k in (0.0, 0.12, 0.3, 0.5, 0.7, 0.88, 1.0)], [r * k for k in (0.45, 0.68, 0.92, 1.0, 0.92, 0.68, 0.45)], 10)

    def sail(self, x, brace, yard, head, foot, belly=0.3, r=0.055, roach=0.06, off=0.1, points=None, lifts=0.0, hollow=0.0):
        """A yard and its square sail on the mast at x: each a pair of points of the picture (left, right). off is how far before the
        mast they hang (behind it if it is under 0), points how far down its reef hangs, lifts how high its ropes reach."""
        b = math.radians(brace)
        ahead = Vector((math.cos(b), -math.sin(b), 0.0))
        way = 1.0 if off >= 0 else -1.0
        a, c = [self.across(*p, x, brace) for p in yard]
        lift = ahead * off
        self.spar(a + lift, c + lift, r)
        if lifts:
            for p in (a, c):
                self.rope(p + lift, (x, 0, (a.z + c.z) / 2 + lifts), 0.009 * self.thin)
        if head is None:
            return a + lift, c + lift
        hs = [self.across(*p, x, brace) + lift - Vector((0, 0, r * 0.6)) for p in head]
        fs = [self.across(*p, x, brace) + ahead * (off + 0.12 * way) for p in foot]
        half = (a - c).length / 2
        self.hollow = hollow
        self.square(hs, fs, ahead * (belly * half * (1 if off >= 0 else 1)), roach=roach)
        return a + lift, c + lift

    def basket(self, at, r):
        """A railed top round a mast, r half its width."""
        at, n = Vector(at), 22
        ring = lambda wide, z: [at + Vector((math.cos(TAU * k / n) * wide * r, math.sin(TAU * k / n) * wide * r, z * r)) for k in range(n)]  # noqa: E731
        verts = ring(0.3, -0.75) + ring(0.86, -0.12) + ring(0.95, -0.08) + ring(0.95, 0.04)
        self.add("spar", verts, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(3) for k in range(n)] + [tuple(3 * n + k for k in range(n))])
        for z, wide, thick in ((0.36, 1.02, 0.04), (0.72, 1.08, 0.065)):
            loop = ring(wide, z)
            self.tube("spar", loop + [loop[0]], thick * r, 6)
        for a, b in list(zip(ring(0.95, 0.0), ring(1.08, 0.72)))[::2]:
            self.tube("spar", [a, b], 0.035 * r, 5)

    def level_brace(self, x, a, b):
        """How a level yard on the mast at x must be braced to be seen through two points of the picture."""
        gap = lambda q: self.across(*a, x, q).z - self.across(*b, x, q).z  # noqa: E731
        turns = [-80 + 2 * i for i in range(81)]
        found = [(p, q) for p, q in zip(turns, turns[1:]) if gap(p) * gap(q) < 0 and abs(gap(p) - gap(q)) < 2]
        lo, hi = min(found, key=lambda p: abs(p[0]))
        for _ in range(30):
            k = (lo + hi) / 2
            lo, hi = (k, hi) if gap(lo) * gap(k) > 0 else (lo, k)
        return lo

    def half_seen(self, x, brace, yard, head, foot, belly=0.3, r=0.055, roach=0.06, off=0.1):
        """A yard and its square sail of which only the port end is seen, a point of the picture each: the other end is as far
        from the mast."""
        b = math.radians(brace)
        ahead, side = Vector((math.cos(b), -math.sin(b), 0.0)), Vector((math.sin(b), math.cos(b), 0.0))
        both = lambda p, by: [Vector((x, 0, p.z)) + side * ((p - Vector((x, 0, p.z))).dot(side) * s) + ahead * by for s in (1, -1)]  # noqa: E731
        yard, head, foot = [self.across(*p, x, brace) for p in (yard, head, foot)]
        self.spar(*both(yard, off), r)
        half = abs((yard - Vector((x, 0, yard.z))).dot(side))
        self.square([p - Vector((0, 0, r * 0.6)) for p in both(head, off)], both(foot, off + 0.12), ahead * (belly * half), roach=roach)

    def foot_ropes(self, a, b, drop=0.32):
        """The rope the men stand on under a yard, on its stirrups."""
        a, b = Vector(a), Vector(b)
        for u, v in ((0.02, 0.48), (0.98, 0.52)):
            self.rope(a.lerp(b, u), a.lerp(b, v), 0.008 * self.thin, drop / 4)


def guns(r, skin, spec, places, size=(0.24, 0.24), lid=True, run=0.28):
    """Gun ports along both sides at places (x, z): a frame, the dark hole, the gun run out of it and the lid raised over it."""
    a, b = spec["aft"], spec["fore"]
    w, h = size
    for x, z in places:
        k = (x - a) / (b - a)
        p, q = skin(k, z), skin(k + 0.01, z)
        for s in (1, -1):
            turn = math.atan2(s * (q.y - p.y), q.x - p.x)
            r.box("frame", (p.x, s * p.y, z), (w * 1.35, 0.07, h * 1.35), turn)
            r.box("dark", (p.x, s * (p.y + 0.02), z), (w, 0.07, h), turn)
            if run:
                r.tube("iron", [(p.x, s * (p.y - 0.1), z), (p.x, s * (p.y + run * 0.86), z), (p.x, s * (p.y + run * 0.9), z), (p.x, s * (p.y + run), z)], [w * 0.26, w * 0.2, w * 0.27, w * 0.25], 10)
            if lid:
                r.box("lid", (p.x, s * (p.y + 0.11), z + h * 0.78), (w * 1.2, 0.24, 0.035), turn)


def rail_from(r, spec, points, beam):
    """The rail's height over the share of the hull's length, from where it is seen along the side beam to port of the middle:
    its points in the picture from aft."""
    found = [r.mid(px, py, beam) for px, py in points]
    ks = [(p.x - spec["aft"]) / (spec["fore"] - spec["aft"]) for p in found]
    zs = [p.z for p in found]
    return lambda k: float(np.interp(k, ks, zs))


def puffs(name, colour, shade, thick=0.95):
    """The material of smoke cards: a cloud torn by noise that changes with the object's own "age" (0 to 1, thin at its end);
    "seed" makes each another, thick is how much of what is behind it hides. "card" on the mesh is (across, up), -1 to 1."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    n.t.nodes.clear()
    own = lambda key: n.node("Attribute", attribute_type="OBJECT", attribute_name=key).outputs["Fac"]  # noqa: E731
    age, seed = own("age"), own("seed")
    x, y, _ = n.node("SeparateXYZ", n.colour_of("card")).outputs[:3]
    deep = n.math("ADD", seed, n.math("MULTIPLY", age, 1.1))
    at = lambda k, up: n.node("CombineXYZ", n.math("ADD", n.math("MULTIPLY", x, k), seed), n.math("ADD", n.math("MULTIPLY", y, k), up), deep).outputs[0]  # noqa: E731
    lump = n.noise(at(1.15, 0.0), 1.0, 7, 0.62)
    above = n.noise(at(1.15, 0.16), 1.0, 7, 0.62)
    off = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    body = n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", lump, 0.5), 2.4), 0.62), n.math("MULTIPLY", n.math("POWER", off, 1.7), 1.15))
    body = n.math("SUBTRACT", body, n.math("MULTIPLY", age, 0.62))
    alpha = n.math("MULTIPLY", n.span(body, 0.0, 0.42, 0.0, 1.0), n.math("MULTIPLY", n.span(off, 0.75, 0.98, 1.0, 0.0), n.span(age, 0.25, 1.0, thick, 0.0)))
    lit = n.span(n.math("SUBTRACT", lump, above), -0.09, 0.09, 0.0, 1.0)
    glow = n.node("Emission", n.mix(lit, S.lin(*shade), S.lin(*colour)), 1.0)
    mix = n.node("MixShader", alpha, n.node("BsdfTransparent").outputs[0], glow.outputs[0])
    n.t.links.new(mix.outputs[0], n.node("OutputMaterial").inputs["Surface"])
    return m


def card(eye, material, seed, name="puff"):
    """A square that faces the eye, a unit to each side; set its matrix, and its age with aged()."""
    q = [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)]
    o = M.put(q, [(0, 1, 2, 3)], material, name, False, {"card": np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)])})
    o["seed"], o["age"] = float(seed), 0.0
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def aged(o, at, size, age):
    o.matrix_world = Matrix.Translation(at) @ Matrix.Scale(size, 4)
    o["age"] = float(age)
    o.hide_render = not 0.0 <= age < 1.0
    o.update_tag()


def lamp(at, energy, colour, size=0.05):
    d = bpy.data.lights.new("lamp", "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, S.lin(*colour), size
    o = bpy.data.objects.new("lamp", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    return o


def shining(colour, strength, name):
    """What gives light itself: a flame, a lantern's glass."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value = (*S.lin(*colour), 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def laid(parts, materials):
    """The parts made objects that a film moves together."""
    kind = {k: k.split("@")[0] for k in parts.by}
    return parts.done({k: materials[v] for k, v in kind.items()}, Matrix.Identity(4), {k: "side" if v == "hull" else "cloth" if v.startswith("cloth") else "own" for k, v in kind.items()})


class Afloat:
    """A ship's objects, moved as one about where she lies. turning is where the masts of the rig's groups stand, {group: (x, y)}."""

    def __init__(self, rig, objs, turning=None):
        self.rig, self.objs, self.turning = rig, objs, turning or {}
        self.to()

    def to(self, roll=0.0, trim=0.0, heave=0.0, yaw=0.0, **braced):
        """braced: how far a group's yards are swung round their mast, in degrees."""
        m = self.rig.place @ Matrix.Translation((0, 0, heave)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ self.rig.lean @ \
            Matrix.Rotation(math.radians(trim), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X")
        self.m = m
        for o in self.objs:
            group = o.name.partition("@")[2].partition(".")[0]
            if group in braced:
                at = Vector((*self.turning[group], 0))
                o.matrix_world = m @ Matrix.Translation(at) @ Matrix.Rotation(math.radians(braced[group]), 4, "Z") @ Matrix.Translation(-at)
            else:
                o.matrix_world = m


# --- Noise that comes round ----------------------------------------------------------------------------

def round_noise(n, at, scale, detail, rough, reach=0.35):
    """Noise over the water's flat that changes with the film and is at its end as it was at its start: the third and the fourth
    of its measures go once round a ring. The two nodes to turn are named ring_*; see turn()."""
    x, y, _ = n.node("SeparateXYZ", at).outputs[:3]
    c, s = n.node("Value").outputs[0], n.node("Value").outputs[0]
    k = len([q for q in n.t.nodes if q.name.startswith("ring_c")])
    c.node.name, s.node.name = "ring_c%d_%s" % (k, reach), "ring_s%d_%s" % (k, reach)
    t = n.t.nodes.new("ShaderNodeTexNoise")
    t.noise_dimensions = "4D"
    n.put(t.inputs["Vector"], n.node("CombineXYZ", x, y, c).outputs[0])
    n.put(t.inputs["W"], s)
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Roughness"].default_value = scale, detail, rough
    return t.outputs[0]


def turn(k):
    """Every round_noise of the scene as it is at k of the film."""
    for m in bpy.data.materials:
        if m.node_tree:
            for q in m.node_tree.nodes:
                if q.name.startswith("ring_"):
                    reach = float(q.name.split("_")[2])
                    q.outputs[0].default_value = reach * (math.cos if q.name[5] == "c" else math.sin)(TAU * k)


# --- Skies ---------------------------------------------------------------------------------------------

def world():
    n = S.Net.__new__(S.Net)
    bpy.context.scene.world = n.m = bpy.data.worlds.new("sky")
    n.m.use_nodes = True
    n.t = n.m.node_tree
    x, y = n.node("SeparateXYZ", n.node("TexCoord").outputs["Window"]).outputs[:2]
    return n, n.math("MULTIPLY", x, W), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, y), H)


def ramp(n, v, stops):
    """The colours on the way of a number: [(number, colour), ...], lowest first."""
    c = S.lin(*stops[0][1])
    for (a, _), (b, colour) in zip(stops, stops[1:]):
        c = n.mix(n.span(v, a, b, 0.0, 1.0), c, S.lin(*colour))
    return c


def drift(n, px, py, wide, high, lean=0.0, seed=0.0, detail=5, rough=0.62, bend=0.0, bend_size=2.0):
    """Clouds' noise in the picture: wide and high how many pixels a cloud is, lean how much it slopes, bend how much it curls."""
    y = n.math("ADD", py, n.math("MULTIPLY", px, lean))
    if bend:
        q = n.node("CombineXYZ", n.math("DIVIDE", px, wide * bend_size), n.math("DIVIDE", y, high * bend_size), seed + 31.0).outputs[0]
        y = n.math("ADD", y, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(q, 1.0, 4, 0.55), 0.5), bend))
        px = n.math("ADD", px, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(q, 1.7, 4, 0.55), 0.5), bend * 1.5))
    return n.noise(n.node("CombineXYZ", n.math("DIVIDE", px, wide), n.math("DIVIDE", y, high), seed).outputs[0], 1.0, detail, rough)


def behind(n, colour, low, high, light):
    """Ends a sky: colour is what the eye sees, and a plain ramp from low to high is what lights the scene and is mirrored."""
    z = n.node("SeparateXYZ", n.node("TexCoord").outputs["Generated"]).outputs[2]
    round_ = n.node("Background", n.mix(n.span(z, 0.0, 0.7, 0.0, 1.0), S.lin(*low), S.lin(*high)), light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], round_.outputs[0], n.node("Background", colour, 1.0).outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])


def sun(toward, energy, colour=(255, 243, 222), angle=1.5):
    """A sun that stands towards a point as seen from the scene's middle."""
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle, d.color = energy, math.radians(angle), S.lin(*colour)
    o = bpy.data.objects.new("sun", d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (-Vector(toward)).to_track_quat("-Z", "Y").to_euler()
    return o


# --- Rock ----------------------------------------------------------------------------------------------

def rock_face(name, low, high, size=1.0, snow=None, snow_from=0.62, wet=None, tilt=(1.0, 1.0, 0.45), haze=None, bump=1.0, moss=None):
    """Weathered stone: low and high the shades it runs between, size how large its marks are in units; snow, a colour, lies
    where it is flatter than snow_from; wet is how high the sea keeps it dark; haze a colour and how much of it."""
    n = S.Net(name, 0.92, 0.12)
    at = n.where()
    big, mid, fine = n.noise(at, 0.9 / size, 5, 0.65, tilt), n.noise(at, 4.0 / size, 6, 0.72, tilt), n.noise(at, 19.0 / size, 4, 0.75, tilt)
    cracks = n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(at, 2.2 / size, 6, 0.68, tilt), 0.5))
    c = n.mix(n.span(n.math("ADD", n.math("MULTIPLY", big, 0.55), n.math("MULTIPLY", mid, 0.45)), 0.34, 0.66, 0.0, 1.0), S.lin(*low), S.lin(*high))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.62, 1.32))
    c = n.times(c, n.span(cracks, 0.0, 0.05, 0.45, 1.0))
    up = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Normal"]).outputs[2]
    if moss:
        c = n.mix(n.math("MULTIPLY", n.span(up, 0.45, 0.8, 0.0, 0.8), n.span(big, 0.4, 0.6, 0.2, 1.0)), c, n.times(S.lin(*moss), n.span(fine, 0.3, 0.7, 0.7, 1.3)))
    if snow:
        lies = n.span(n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", mid, 0.5), 0.9)), snow_from - 0.08, snow_from + 0.08, 0.0, 1.0)
        c = n.mix(lies, c, S.lin(*snow))
    if wet:
        z = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Position"]).outputs[2]
        c = n.times(c, n.span(z, wet * 0.3, wet, 0.4, 1.0))
    n.bump(n.math("ADD", n.math("ADD", mid, n.math("MULTIPLY", fine, 0.4)), n.span(cracks, 0.0, 0.06, 0.0, 0.6)), 0.9 * bump, 0.16 * size)
    n.done(c)
    if haze:
        air = n.node("Emission", S.lin(*haze[0]), 1.0)
        mix = n.node("MixShader", haze[1], n.b.outputs[0], air.outputs[0])
        n.t.links.new(mix.outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
    return n.m


def rock(eye, sky, foot, deep, material, seed, rough=0.12, cols=260, rows=90, away=None, ribs=0.0, steep=0.6, base=0.0, name="rock"):
    """Rock with the outline sky [(px, py), ...] against what is behind it, standing on the line foot, deep units through: its
    front goes up from the foot, over the top and down behind. rough is how far it is broken up (shares of its height), ribs how much
    of that runs up and down, steep how upright its front is. With away it stands that far off, whatever its foot's row says."""
    seed = int(seed)
    xs = np.linspace(sky[0][0], sky[-1][0], cols + 1)
    tops, feet = np.interp(xs, *zip(*sky)), np.interp(xs, *zip(*foot))
    front, top = [], []
    for px, t, f in zip(xs, tops, feet):
        a = eye.far(px, f, away) if away else eye.lie(px, f, base)
        a.z = base
        b = eye.far(px, t, a.y - eye.at.y + deep * 0.5)
        front.append(a)
        top.append(b)
    front, top = np.array(front), np.array(top)
    tall = np.maximum(top[:, 2] - base, 0.0)
    most = tall.max()
    v = np.linspace(-0.08, 2.0, rows + 1)[:, None]
    up = np.where(v < 1, np.sign(v) * np.abs(v) ** steep, 1 - np.clip(v - 1, 0, 1) ** 2)
    out = np.where(v < 1, 0.5 * np.clip(v, 0, 1) ** (1.6 / steep * 0.75), 0.5 + 0.5 * np.clip(v - 1, 0, 1))
    X = front[None, :, 0] + (top - front)[None, :, 0] * np.clip(v * 1.0, 0, 1)
    Y = front[None, :, 1] + deep * out
    Z = base + tall[None] * up
    p = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32)
    q = p / most
    n1 = F.noise(q * 2.3 + seed, seed, 6, 0.6) - 0.5
    n2 = F.noise(q * np.array([5.0, 5.0, 1.0], np.float32) + seed * 1.7, seed + 5, 5, 0.6) - 0.5
    ridge = 0.5 - np.abs(F.noise(q * 3.1 + 9.0 + seed, seed + 9, 6, 0.62) - 0.5) * 2.0
    move = (n1 * 2.0 + ridge * 0.9) * rough + n2 * 2.0 * ribs
    move = move.reshape(X.shape) * most * np.clip(up + 0.25, 0, 1) * np.clip(tall / most * 1.6, 0.05, 1)[None]
    # Pushed out towards the eye, and a little up and down, but not over its outline by more than a jag.
    Y = Y - move * 1.0
    n3 = (F.noise(q * 6.0 + seed * 2.1, seed + 21, 5, 0.65) - 0.5).reshape(X.shape)
    X = X + n3 * 0.9 * rough * most
    Z = Z + n3 * rough * most * np.clip(up, 0, 1)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    c = cols + 1
    i = np.arange(rows * c).reshape(rows, c)[:, :-1].ravel()
    return M.put(P, np.stack([i, i + 1, i + c + 1, i + c], -1).tolist(), material, name, True)


# --- The render ----------------------------------------------------------------------------------------

def run(films, argv):
    """Renders the films' frames to OUT/<film>/NNN.png. films=a,b picks some, frames=0,40 only those frames, part=1/2 every second from
    the first, missing=1 only those that are not there, samples=N, scale=N times 1280 x 960."""
    out, opts = os.path.abspath(argv[0]), dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    scale, only = float(opts.get("scale", 1)), [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    part, of = (int(v) for v in opts.get("part", "1/1").split("/"))
    for film in opts.get("films", ",".join(films)).split(","):
        count, samples, build = films[film]
        M.reset()
        F.LIVE.clear()
        F.LIGHTS.clear()
        O.LAID.clear()
        animate = build()
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        S.render_on_gpu(sc)
        sc.cycles.samples, sc.cycles.use_denoising = int(opts.get("samples", samples)), True
        sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 6, 16
        sc.render.use_persistent_data = True
        sc.render.resolution_x, sc.render.resolution_y = int(W * scale), int(H * scale)
        sc.view_settings.view_transform = "Standard"
        os.makedirs(os.path.join(out, film), exist_ok=True)
        # The last frame is the first again, as the original's ring frame is.
        for f in range(count - 1):
            file = os.path.join(out, film, "%03d.png" % f)
            if (only is not None and f not in only) or f % of != part - 1 or (opts.get("missing") and os.path.exists(file)):
                continue
            turn(f / (count - 1))
            animate(f / (count - 1), f)
            sc.render.filepath = file
            bpy.ops.render.render(write_still=True)
        print("FILM", film, flush=True)
