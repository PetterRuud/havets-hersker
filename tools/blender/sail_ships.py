"""Ships under sail for the rendered pictures (tools/comfyui/missions_ny/missions_scenes.py), smooth and close
to the originals' own: a brig, a corvette and a frigate lofted here, and the galleon and the fluyt whose hulls
are Tripo's (tools/comfyui/films_ny/models/, made for the ship page's films). The masts, yards, sails and ropes
are built here for all five. Everything is in the ship's own frame, ten units long: the bow +x, port +y, the
waterline z 0. Imported inside Blender.

    ship("brig", at=(0, 40, 0), yaw=215, brace=20, canvas=(225, 222, 214))
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import town_surfaces as S  # noqa: E402

MODELS = os.path.join(ROOT, "tools/comfyui/films_ny/models/%s.glb")
TAU = math.tau


# --- Materials ---------------------------------------------------------------------------------------

def canvas(colour, light=0.22, worn=1.0, grey=0.0):
    """Sailcloth: strips sewn side by side, streaked from head to foot by weather, a little light let through,
    darker by the share grey towards a mainsail's foot.
    "cloth" on the mesh is (across, down from the head, the sail's own number), in units."""
    n = S.Net("m_canvas_%02x%02x%02x_%d" % (*colour, int(light * 100)), 0.95, 0.05)
    x, down, own = n.node("SeparateXYZ", n.colour_of("cloth")).outputs[:3]
    at = lambda sx, sy: n.node("CombineXYZ", n.math("MULTIPLY", x, sx), n.math("MULTIPLY", down, sy), n.math("MULTIPLY", own, 7.3)).outputs[0]  # noqa: E731
    broad, streak, fine = n.noise(at(1.1, 0.35), 1.0, 3), n.noise(at(5.0, 0.42), 1.0, 5, 0.7), n.noise(at(17.0, 1.2), 1.0, 4, 0.7)
    c = n.times(lin(colour), n.span(broad, 0.34, 0.66, 1.0 - 0.2 * worn, 1.06))
    c = n.times(c, n.span(streak, 0.34, 0.68, 1.0 - 0.5 * worn, 1.08))
    c = n.times(c, n.span(fine, 0.3, 0.7, 1.0 - 0.24 * worn, 1.1))
    seam = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", x, 3.4)), 0.5))
    c = n.times(c, n.span(seam, 0.44, 0.49, 1.0, 0.8))
    # Darker where it gathers at the head.
    c = n.times(c, n.span(down, 0.0, 0.35, 0.72, 1.0))
    if grey:
        c = n.times(c, n.span(down, 0.4, 2.2, 1.0, 1.0 - grey))
    n.bump(n.math("ADD", streak, n.math("MULTIPLY", broad, 2.0)), 0.7, 0.1)
    n.done(c)
    t = n.t
    through = n.node("BsdfTranslucent", c)
    mix = n.node("MixShader", light, n.b.outputs[0], through.outputs[0])
    t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return n.m


def lin(c):
    return S.lin(*c)


def timber(name, bands, seam=9.0, shine=0.25, rough=0.6, coat=1.0):
    """A ship's side: bands is (the share of the rail's height it starts at, its colour); planks laid along it,
    dark wet wood at the water, streaks running down from the rail. "side" on the mesh is (along, height,
    share of the rail's height)."""
    n = S.Net(name, rough, shine)
    x, z, share = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
    ramp = n.t.nodes.new("ShaderNodeValToRGB")
    n.put(ramp.inputs[0], n.math("ADD", n.math("MULTIPLY", share, 0.5), 0.25))
    ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    while len(el) > 1:
        el.remove(el[-1])
    for k, (at, colour) in enumerate(bands):
        e = el[0] if k == 0 else el.new(max(0.0, min(1.0, at * 0.5 + 0.25)))
        if k == 0:
            e.position = 0.0
        e.color = (*lin(colour), 1)
    at = lambda sx, sz: n.node("CombineXYZ", n.math("MULTIPLY", x, sx), n.math("MULTIPLY", z, sz), 0.0).outputs[0]  # noqa: E731
    grain, stain, runs = n.noise(at(1.4, 22.0), 1.0, 5, 0.7), n.noise(at(0.9, 1.6), 1.0, 4), n.noise(at(9.0, 0.7), 1.0, 4, 0.7)
    c = n.times(ramp.outputs[0], n.span(grain, 0.3, 0.7, 0.62, 1.3))
    c = n.times(c, n.span(stain, 0.3, 0.7, 0.72, 1.18))
    c = n.times(c, n.span(runs, 0.35, 0.65, 0.76, 1.1))
    plank = n.math("FRACT", n.math("MULTIPLY", z, seam))
    c = n.times(c, n.span(plank, 0.0, 0.14, 0.5, 1.0))
    c = n.times(c, n.span(z, 0.0, 0.3, 0.45, 1.0))
    n.bump(n.math("ADD", n.span(plank, 0.0, 0.16, 0.0, 1.0), n.math("MULTIPLY", grain, 0.4)), 0.6 * coat, 0.03)
    return n.done(c)


def plain(name, colour, vary=0.45, rough=0.75, shine=0.15, scale=9.0, stretch=None):
    """Wood, rope or iron with a grain."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    n = S.Net(name, rough, shine)
    at = n.where()
    return n.done(n.times(lin(colour), n.span(n.noise(at, scale, 4, 0.7, stretch), 0.3, 0.7, 1.0 - vary, 1.0 + vary)))


# --- Building ----------------------------------------------------------------------------------------

class Parts:
    """Faces gathered by material and made one smooth mesh of each."""

    def __init__(self):
        self.by = {}

    def add(self, key, verts, faces, extra=None):
        vs, fs, ex = self.by.setdefault(key, ([], [], []))
        b = len(vs)
        vs.extend(tuple(v) for v in verts)
        fs.extend(tuple(i + b for i in f) for f in faces)
        ex.extend(extra or [(0.0, 0.0, 0.0)] * len(verts))

    def done(self, materials, m, attribute):
        out = []
        for key, (vs, fs, ex) in self.by.items():
            me = bpy.data.meshes.new(key)
            me.from_pydata(vs, [], fs)
            a = me.attributes.new(attribute.get(key, "own"), "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.array(ex, np.float32).ravel())
            me.shade_smooth()
            if key in ("box", "dark", "gilt"):
                me.shade_flat()
            me.transform(m)
            me.materials.append(materials[key])
            o = bpy.data.objects.new(key, me)
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return out

    def box(self, key, at, size, turn=0.0):
        (x, y, z), (a, b, c) = at, size
        cs, sn = math.cos(turn), math.sin(turn)
        vs = []
        for dx in (-1, 1):
            for dy in (-1, 1):
                for dz in (-1, 1):
                    u, v = dx * a / 2, dy * b / 2
                    vs.append((x + u * cs - v * sn, y + u * sn + v * cs, z + dz * c / 2))
        self.add(key, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def tube(self, key, points, radii, sides=10):
        pts = [Vector(p) for p in points]
        radii = radii if isinstance(radii, (list, tuple)) else [radii] * len(pts)
        verts, faces = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = d.cross(a)
            verts += [p + (a * math.cos(TAU * k / sides) + b * math.sin(TAU * k / sides)) * radii[i] for k in range(sides)]
        for i in range(len(pts) - 1):
            for k in range(sides):
                n = (k + 1) % sides
                faces.append((i * sides + k, i * sides + n, (i + 1) * sides + n, (i + 1) * sides + k))
        faces.append(tuple(range(sides)))
        faces.append(tuple((len(pts) - 1) * sides + k for k in range(sides)))
        self.add(key, verts, faces)

    def rope(self, a, b, r=0.012, sag=0.0):
        a, b = Vector(a), Vector(b)
        n = 8 if sag else 1
        self.tube("rope", [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, 5)


class Rig(Parts):
    def __init__(self, seed, thin=1.0):
        super().__init__()
        self.rnd = random.Random(seed)
        self.count = 0
        self.thin = thin

    def cloth(self, grid, across, down):
        """A sail from a grid of points (rows from the head to the foot)."""
        self.count += 1
        own = self.rnd.uniform(0, 40)
        rows, cols = len(grid), len(grid[0])
        verts = [p for row in grid for p in row]
        extra = [(across * (i / (cols - 1) - 0.5) + own, down * j / (rows - 1), own) for j in range(rows) for i in range(cols)]
        faces = [(j * cols + i, j * cols + i + 1, (j + 1) * cols + i + 1, (j + 1) * cols + i) for j in range(rows - 1) for i in range(cols - 1)]
        self.add("cloth", verts, faces, extra)

    def square(self, head, foot, belly, roach=0.12, cols=26, rows=20):
        """A square sail between its yard's ends and its foot's (port, starboard), blown out by belly."""
        (hp, hs), (fp, fs) = [[Vector(p) for p in pair] for pair in (head, foot)]
        belly = Vector(belly)
        folds = [(self.rnd.uniform(2.5, 9), self.rnd.uniform(0, TAU), self.rnd.uniform(0.3, 1)) for _ in range(5)]
        across, down = (hp - hs).length, ((hp + hs) / 2 - (fp + fs) / 2).length
        grid = []
        for j in range(rows + 1):
            v = j / rows
            row = []
            for i in range(cols + 1):
                u = i / cols
                k = u + 0.05 * math.sin(TAU * u) * -math.sin(math.pi * v)
                p = hp.lerp(hs, k).lerp(fp.lerp(fs, k), v)
                full = (math.sin(math.pi * u) ** 0.8) * math.sin(math.pi * min(1.0, 0.04 + 0.8 * v ** 0.85))
                crease = sum(a * math.sin(f * TAU * u + q) for f, q, a in folds) / 5
                p += belly * (full + 0.2 * crease * (1 - 0.5 * v) * math.sin(math.pi * min(1, v + 0.12)))
                # The foot cut up in a curve, the leeches a little in.
                p.z += roach * down * math.sin(math.pi * u) * v ** 4
                row.append(p)
            grid.append(row)
        self.cloth(grid, across, down)

    def fore_and_aft(self, head, tack, clew, belly, rows=18):
        """A jib or, with its head a pair of points, a gaff's four-cornered sail."""
        pair = isinstance(head[0], (tuple, Vector))
        head = [Vector(p) for p in head] if pair else [Vector(head)] * 2
        tack, clew, belly = Vector(tack), Vector(clew), Vector(belly)
        grid = []
        for j in range(rows + 1):
            v = j / rows
            row = []
            for i in range(rows + 1):
                u = i / rows
                a, b = head[0].lerp(tack, v), head[1].lerp(clew, v)
                p = a.lerp(b, u) + belly * (math.sin(math.pi * u) * math.sin(math.pi * min(1.0, 0.08 + 0.8 * v)))
                p.z += 0.05 * (a - b).length * math.sin(math.pi * u) * v ** 4
                row.append(p)
            grid.append(row)
        self.cloth(grid, (tack - clew).length, (head[0] - tack).length)

    def furled(self, a, b, r=0.12, lumps=9):
        a, b = Vector(a), Vector(b)
        steps, sides = lumps * 6, 10
        sizes = [self.rnd.uniform(0.8, 1.2) for _ in range(lumps + 1)]
        side = (b - a).normalized().cross(Vector((0, 0, -1))).normalized()
        grid = []
        for i in range(steps + 1):
            u = i / steps
            fat = r * (0.5 + 0.6 * abs(math.sin(math.pi * u * lumps)) ** 0.6 * sizes[int(u * lumps)]) * (0.5 + 0.5 * math.sin(math.pi * u) ** 0.4)
            c = a.lerp(b, u) + Vector((0, 0, -0.03 - fat))
            grid.append([c + (side * math.cos(TAU * s / sides) + Vector((0, 0, -math.sin(TAU * s / sides) * 1.1))) * fat for s in range(sides + 1)])
        self.cloth(grid, r * 5, (b - a).length)

    # ---- spars

    def mast(self, foot, truck, r=0.13):
        foot, truck = Vector(foot), Vector(truck)
        at = lambda z: foot.lerp(truck, (z - foot.z) / (truck.z - foot.z))  # noqa: E731
        zs = [foot.z + (truck.z - foot.z) * k for k in (0.0, 0.54, 0.545, 0.82, 0.825, 1.0)]
        self.tube("spar", [at(z) for z in zs], [r, r * 0.86, r * 0.6, r * 0.5, r * 0.34, r * 0.18])
        return at

    def top(self, at, r=0.34, basket=False):
        at = Vector(at)
        n = 20
        ring = lambda rad, z: [at + Vector((math.cos(TAU * k / n) * rad, math.sin(TAU * k / n) * rad, z)) for k in range(n)]  # noqa: E731
        verts = ring(0.08, -0.3) + ring(r * 0.9, -0.05) + ring(r, -0.03) + ring(r, 0.03)
        faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(3) for k in range(n)]
        self.add("spar", verts, faces + [tuple(3 * n + k for k in range(n))])
        if basket:
            for z in (0.17, 0.32):
                loop = ring(r * 1.06, z)
                self.tube("spar", loop + [loop[0]], 0.022, 6)
            for a, b in list(zip(ring(r, 0.0), ring(r * 1.06, 0.32)))[::2]:
                self.tube("spar", [a, b], 0.016, 5)

    def yard(self, middle, half, brace, r=0.05):
        middle, b = Vector(middle), math.radians(brace)
        d = Vector((math.sin(b), math.cos(b), 0))
        self.tube("spar", [middle + d * (half * k) for k in (1.0, 0.5, 0.0, -0.5, -1.0)], [r * 0.45, r * 0.85, r, r * 0.85, r * 0.45], 8)
        return middle + d * half, middle - d * half

    def shrouds(self, feet, top, rungs, r=0.013):
        feet, top = [Vector(f) for f in feet], Vector(top)
        high = [top + (f - top) * 0.03 for f in feet]
        for f, t in zip(feet, high):
            self.rope(f, t, r * self.thin)
        for i in range(1, rungs):
            row = [f.lerp(t, i / rungs) for f, t in zip(feet, high)]
            for a, b in zip(row, row[1:]):
                self.rope(a, b, r * 0.65 * self.thin)

    def square_mast(self, foot, truck, tops, tiers, brace, side, deck, thick=0.13, belly=0.34, basket=False, set_from=0):
        """A mast with its square sails: tiers are (the yard's height, half its length), the lowest with its
        foot's height and half breadth besides; side is the ship's half breadth there and deck its rail."""
        at = self.mast(foot, truck, thick)
        b = math.radians(brace)
        ahead, port = Vector((math.cos(b), -math.sin(b), 0.0)), Vector((math.sin(b), math.cos(b), 0.0))
        for k, z in enumerate(tops):
            self.top(at(z), 0.42 - 0.14 * k if basket else 0.32 - 0.12 * k, basket)
        below = None
        yards = []
        for i, tier in enumerate(tiers):
            z, half = tier[:2]
            head = self.yard(at(z) + ahead * (thick + 0.04), half, brace, 0.028 + half * 0.017)
            yards.append(head)
            if below is None:
                below = [at(tier[2]) + ahead * 0.26 + port * (tier[3] * s) for s in (1, -1)]
            if i >= set_from:
                inset = [head[0].lerp(head[1], 0.03), head[1].lerp(head[0], 0.03)]
                self.square([p - Vector((0, 0, 0.05)) for p in inset], [p + Vector((0, 0, 0.07)) for p in below], ahead * (belly * half), roach=0.05 if i == 0 else 0.09)
            for p in head:
                self.rope(p, at(min(truck[2] - 0.1, z + 0.75 * half)), 0.009 * self.thin)
                if i == 0:
                    self.rope(p, (foot[0] - 2.6, math.copysign(side * 0.8, p.y), deck + 0.1), 0.008 * self.thin, 0.1)
            below = head
        for s in (1, -1):
            self.shrouds([(foot[0] + 0.12 - 0.2 * k, side * s, deck) for k in range(6)], at(tops[0] - 0.05), 15)
            if len(tiers) > 1:
                self.shrouds([at(tops[0]) + Vector((0.08 - 0.09 * k, s * 0.32, 0.03)) for k in range(4)], at(tiers[1][0] + 0.25), 13, 0.01)
            for k in range(2):
                self.rope((foot[0] - 1.2 - 0.25 * k, side * s, deck), at(truck[2] - 0.5 - 1.6 * k), 0.009 * self.thin)
        return at


# --- Hulls -------------------------------------------------------------------------------------------

LOFTED = {
    # aft and fore, the half breadth, the rail amidships with its rise aft and fore, the bands, the gun ports
    "brig": dict(aft=-4.3, fore=4.0, beam=1.18, rail=(1.0, 0.3, 0.42), ports=(-3.0, 0.78, 8, 0.6), bands=(
        (0, (46, 30, 22)), (0.12, (104, 60, 36)), (0.44, (128, 74, 44)), (0.5, (52, 34, 24)), (0.56, (138, 84, 50)), (0.76, (56, 36, 26)),
        (0.8, (122, 72, 42)), (0.95, (60, 38, 26)))),
    "corvette": dict(aft=-4.5, fore=4.1, beam=1.1, rail=(1.02, 0.36, 0.36), ports=(-3.3, 0.68, 10, 0.6), bands=(
        (0, (40, 28, 22)), (0.12, (92, 58, 36)), (0.44, (52, 34, 24)), (0.5, (178, 140, 78)), (0.72, (52, 34, 24)), (0.78, (104, 64, 40)),
        (0.95, (60, 40, 28)))),
    "frigate": dict(aft=-4.7, fore=4.1, beam=1.24, rail=(1.22, 0.42, 0.36), ports=(-3.6, 0.62, 12, 0.58), bands=(
        (0, (38, 27, 22)), (0.1, (88, 54, 34)), (0.42, (46, 30, 22)), (0.48, (168, 118, 66)), (0.7, (46, 30, 22)), (0.75, (110, 66, 40)),
        (0.94, (62, 40, 28)))),
}


def loft(parts, spec):
    """spec: LOFTED's, and what a hull may have of its own: tuck, the share of its length over which the stern is
    rounded; full, how bluff the bow is; stern, how much it narrows aft; tumble, how much narrower the rail is than
    the belly under it; rake, how far the bow leans out; knee, how far the head reaches ahead of it (0: none); top, the
    rail's own height over the share of its length, where it steps up and down over the sheer that rail gives; stem and
    counter, how far the bow and the stern stand out over the water at a height; lantern, False for none."""
    aft, fore, beam, tuck = spec["aft"], spec["fore"], spec["beam"], spec.get("tuck", 0.0)
    bluff, narrow, tumble = spec.get("full", 2.6), spec.get("stern", 0.62), spec.get("tumble", 0.0)
    lean, reach = spec.get("rake", 0.75), spec.get("knee", 0.62)
    mid, up_aft, up_fore = spec["rail"]
    sheer = lambda k: mid + up_aft * max(0.0, 1 - k * 1.7) ** 2 + up_fore * max(0.0, (k - 0.45) / 0.55) ** 2  # noqa: E731

    rail = spec.get("top", sheer)
    stem, counter = spec.get("stem"), spec.get("counter")

    def skin(k, z):
        share = z / sheer(k)
        wide = 0.80 + 0.2 * math.sin(math.pi * min(1.0, max(0.0, (share + 0.55) / 1.05)) * 0.5) - 0.11 * max(0.0, share - 0.45) ** 1.3 * 1.8
        if share < 0:
            wide *= 1 - 0.5 * share ** 2
        if tumble:
            up = max(0.0, min(1.0, (share - 0.4) / 0.5))
            wide *= 1 - tumble * up * up * (3 - 2 * up)
        full = bluff + 0.6 * max(0.0, share)
        bow = (1.0 - max(0.0, (k - 0.6) / 0.4) ** full)
        stern = 1.0 - (narrow - 0.3 * max(0.0, min(1.0, share))) * max(0.0, (0.36 - k) / 0.36) ** 2
        out = stem(z) if stem else lean * max(0.0, share + 0.3) ** 1.6
        rake = out * max(0.0, (k - 0.7) / 0.3) ** 2 - (counter(z) if counter else 0.36 * max(0.0, share)) * max(0.0, (0.14 - k) / 0.14)
        if k < tuck:                       # a stern rounded as it is seen from above
            stern *= 0.45 + 0.55 * math.sqrt(1 - ((tuck - k) / tuck) ** 2)
        return Vector((aft + (fore - aft) * k + rake, max(0.02, beam * wide * bow * stern), z))
    steps, rows = 70, 26
    for s in (1, -1):
        verts, extra = [], []
        for i in range(steps + 1):
            k = i / steps
            for j in range(rows + 1):
                share = -0.6 + 1.6 * j / rows
                p = skin(k, share * rail(k))
                verts.append((p.x, p.y * s, p.z))
                extra.append((p.x + 9 * s, p.z, p.z / sheer(k)))
        n = rows + 1
        parts.add("hull", verts, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(steps) for j in range(rows)], extra)
        for share, r in ((1.0, 0.045), (0.78, 0.03), (0.5, 0.035)):
            line = rail if share == 1.0 else sheer
            parts.tube("spar", [(p.x, p.y * s, p.z) for p in (skin(i / 40, share * line(i / 40)) for i in range(41))], r, 6)
        first, step, count, share = spec["ports"]
        for i in range(count):
            k = (first + step * i - aft) / (fore - aft)
            p = skin(k, share * sheer(k))
            q = skin(k + 0.02, share * sheer(k))
            turn = math.atan2(s * (q.y - p.y), q.x - p.x)
            parts.box("dark", (p.x, s * p.y, p.z), (0.2, 0.06, 0.17), turn)
            parts.box("lid", (p.x, s * (p.y + 0.07), p.z + 0.13), (0.23, 0.16, 0.03), turn)
        # Channels, where the shrouds come down.
    # The stern: its panel, two rows of panes in gilt, a lantern.
    high = rail(0)
    ring = [skin(0, (-0.6 + 1.6 * j / 12) * high) for j in range(13)]
    parts.add("panel", [(p.x, p.y, p.z) for p in ring] + [(p.x, -p.y, p.z) for p in ring], [(j, j + 1, 14 + j, 13 + j) for j in range(12)])
    for z, r in ((high * 1.02, 0.05), (high * 0.5, 0.035), (high * 0.82, 0.025)):
        p = skin(0, min(z, high))
        parts.tube("gilt", [(p.x - 0.03, p.y, z), (p.x - 0.03, -p.y, z)], r, 6)
    for i in range(5):
        p = skin(0, high * 0.66)
        parts.box("pane", (p.x - 0.03, p.y * 0.36 * (i - 2), high * 0.66), (0.06, p.y * 0.25, high * 0.2))
    top = skin(0, high)
    if spec.get("lantern", True):
        parts.tube("gilt", [(top.x - 0.12, 0, high), (top.x - 0.12, 0, high + 0.2)], 0.02, 6)
        parts.tube("gilt", [(top.x - 0.12, 0, high + 0.18), (top.x - 0.12, 0, high + 0.24), (top.x - 0.12, 0, high + 0.4), (top.x - 0.12, 0, high + 0.46)], [0.05, 0.08, 0.08, 0.02], 8)
    # The deck, inside the rail.
    n = 40
    deck = []
    for i in range(n + 1):
        p = skin(i / n, 0.8 * rail(i / n))
        deck += [(p.x, p.y * 0.98, p.z), (p.x, -p.y * 0.98, p.z)]
    parts.add("deck", deck, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
    if not reach:
        return skin, rail
    # The head: a knee under the bowsprit with two rails on each side.
    bow = skin(1, rail(1))
    out = Vector((bow.x + reach, 0, rail(1) + 0.02))
    for y in (-0.03, 0.03):
        parts.add("spar", [(bow.x - 0.5, y, 0.1), (bow.x - 0.12, y, 0.55), (bow.x + 0.48 * reach, y, rail(1) - 0.35), tuple(out + Vector((0, y, 0.1))),
                           (bow.x - 0.05, y, rail(1) - 0.12)], [(0, 1, 2, 3, 4)])
    for s in (1, -1):
        for low in (0.05, 0.3):
            p = skin(0.94, rail(0.94) - low)
            parts.tube("gilt", [(p.x, s * p.y, p.z), ((p.x + out.x) / 2, s * p.y * 0.4, p.z - 0.16), (out.x, 0.02 * s, out.z + 0.06 - low * 0.4)], 0.025, 6)
    return skin, rail


def stern_hull(kind, water, val=1.0, sat=1.0, tint=(1.0, 1.0, 1.0)):
    """A hull of Tripo's in the ship's frame, its waterline `water` above its keel."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=MODELS % kind)
    bpy.context.view_layer.update()
    new = [o for o in bpy.context.scene.objects if o not in before]
    objs = [o for o in new if o.type == "MESH"]
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    xs = [v.co.x for o in objs for v in o.data.vertices]
    zs = [v.co.z for o in objs for v in o.data.vertices]
    k = 10.0 / (max(xs) - min(xs))
    m = Matrix.Translation((0, 0, -water - min(zs) * k)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(k, 4)
    for o in objs:
        o.data.transform(m)
        o.data.shade_smooth()
        o.modifiers.new("edges", "EDGE_SPLIT").split_angle = math.radians(32)
        for mat in o.data.materials:
            nt = mat.node_tree
            b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            for name in ("Metallic", "Normal", "Roughness"):
                for link in list(b.inputs[name].links):
                    nt.links.remove(link)
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.0, 0.7
            b.inputs["Specular IOR Level"].default_value = 0.2
            paint = b.inputs["Base Color"].links[0].from_socket
            net = S.Net.__new__(S.Net)
            net.m, net.t, net.b = mat, nt, b
            tone = net.node("HueSaturation", None, sat, val)
            net.put(tone.inputs["Color"], paint)
            at = net.node("TexCoord").outputs["Object"]
            # The grain and the plank seams the painted texture is too coarse to have.
            c = net.node("VectorMath", tone.outputs[0], tint, operation="MULTIPLY").outputs[0]
            c = net.times(c, net.span(net.noise(at, 5.0, 5, 0.7, (0.5, 1.0, 5.0)), 0.3, 0.7, 0.6, 1.35))
            z = net.node("SeparateXYZ", at).outputs[2]
            c = net.times(c, net.span(net.math("FRACT", net.math("MULTIPLY", z, 7.0)), 0.0, 0.14, 0.62, 1.0))
            nt.links.new(c, b.inputs["Base Color"])
    return objs


# --- The ships ---------------------------------------------------------------------------------------

def brig(r, brace):
    r.square_mast((1.75, 0, 0.6), (1.62, 0, 9.0), (3.75, 6.1), ((3.55, 1.72, 1.45, 1.85), (5.75, 1.42), (7.3, 1.05), (8.45, 0.7)), brace, 1.12, 1.0)
    r.square_mast((-1.25, 0, 0.6), (-1.5, 0, 9.5), (3.95, 6.4), ((3.75, 1.82, 1.5, 1.95), (6.05, 1.5), (7.7, 1.1), (8.95, 0.74)), brace, 1.14, 1.0)
    gaff_and_head(r, (-1.45, 3.3, 1.5), (-3.7, 4.5), (-4.75, 1.75), 9.5, ((3.7, 1.15), (5.6, 2.15), (6.9, 2.85)), (1.62, 3.75, 6.1, 8.4), brace)


def corvette(r, brace):
    r.square_mast((2.35, 0, 0.6), (2.3, 0, 8.0), (3.45, 5.6), ((3.3, 1.45, 1.4, 1.55), (5.25, 1.2), (6.7, 0.88)), brace, 1.0, 1.05)
    r.square_mast((-0.4, 0, 0.6), (-0.5, 0, 8.8), (3.75, 6.1), ((3.6, 1.6, 1.4, 1.72), (5.75, 1.32), (7.35, 0.96)), brace, 1.08, 1.02)
    r.square_mast((-2.9, 0, 0.8), (-3.05, 0, 7.2), (3.2, 5.0), ((4.7, 1.0, 3.3, 1.1), (5.95, 0.72)), brace, 0.95, 1.15, 0.1)
    gaff_and_head(r, (-3.0, 2.9, 1.6), (-4.7, 3.7), (-5.2, 1.75), 7.2, ((3.8, 1.12), (5.5, 2.0), (6.6, 2.6)), (2.3, 3.45, 5.6, 7.6), brace)


def frigate(r, brace):
    r.square_mast((2.3, 0, 0.7), (2.25, 0, 8.7), (3.75, 6.1), ((3.6, 1.6, 1.6, 1.7), (5.8, 1.3), (7.3, 0.95), (8.2, 0.66)), brace, 1.12, 1.25)
    r.square_mast((-0.5, 0, 0.7), (-0.6, 0, 9.5), (4.05, 6.6), ((3.9, 1.75, 1.6, 1.88), (6.25, 1.42), (7.9, 1.04), (8.9, 0.72)), brace, 1.2, 1.22)
    r.square_mast((-3.05, 0, 0.9), (-3.2, 0, 7.7), (3.5, 5.4), ((4.95, 1.1, 3.5, 1.2), (6.35, 0.8)), brace, 1.05, 1.4, 0.11)
    gaff_and_head(r, (-3.15, 3.1, 1.9), (-4.9, 4.0), (-5.3, 2.05), 7.7, ((3.8, 1.35), (5.5, 2.2), (6.7, 2.85)), (2.25, 3.75, 6.1, 8.2), brace)


def gaff_and_head(r, mast, peak, end, truck, sprit, fore, brace):
    """The gaff sail on the last mast (its place, the gaff's height and the boom's) and the bowsprit with
    its jibs and stays (fore: the foremast's place and three heights on it)."""
    x, high, low = mast
    lee = math.copysign(0.3, -brace or 1)
    a, b = (peak[0], lee * 2.6, peak[1]), (end[0], lee * 3.8, end[1])
    r.tube("spar", [(x, 0, high), a], [0.035, 0.02], 7)
    r.tube("spar", [(x, 0, low), b], [0.045, 0.025], 7)
    r.fore_and_aft(((x - 0.06, 0, high - 0.03), Vector(a) - Vector((0, 0, 0.04))), (x - 0.06, 0, low + 0.07), Vector(b) + Vector((0.12, 0, 0.06)), (0, lee * 0.9, 0))
    r.rope(a, (x, 0, truck - 1.4), 0.009)
    pts = [(p[0], 0, p[1]) for p in sprit]
    r.tube("spar", pts, [0.09, 0.055, 0.022], 9)
    fx, z1, z2, z3 = fore
    for z, p in ((z1, (sprit[0][0] + 0.9, 0, sprit[0][1] + 0.45)), (z2, pts[1]), (z3, pts[2])):
        r.rope((fx, 0, z), p, 0.011)
    r.rope(pts[2], (sprit[0][0] - 0.1, 0, 0.35), 0.01)
    for (hz, foot), (cx, cz) in zip(((z3 * 0.86, pts[2]), (z2 * 0.98, pts[1])), ((sprit[1][0] - 1.0, sprit[1][1] - 0.35), (sprit[0][0] + 0.1, sprit[0][1] + 0.6))):
        foot = Vector(foot)
        head = Vector((fx, 0, hz)).lerp(foot, 0.1)
        r.fore_and_aft(head, foot.lerp(head, 0.06), (cx, lee * 0.9, cz), (0, lee * 0.8, 0))


def galleon(r, brace):
    """The rig of the ship page's galleon (films_ny/ships.py galleon_rig), its square sails set."""
    for foot, truck, thick, top, tiers in (((1.75, 0, 1.0), (1.45, 0, 9.0), 0.14, 5.1, ((4.9, 2.2, 2.05, 2.4), (7.95, 1.45))),
                                           ((-0.7, 0, 1.0), (-1.05, 0, 10.0), 0.16, 5.6, ((5.4, 2.55, 2.2, 2.75), (8.75, 1.65)))):
        r.square_mast(foot, truck, (top, top + 3.3), tiers, brace, 1.25, 1.8, thick, 0.4, basket=True)
    for foot, truck, thick, top, fore, peak in (((-2.35, 0, 1.6), (-2.7, 0, 8.3), 0.12, 6.0, (-0.1, 0.32, 4.65), (-4.0, 0.32, 6.3)),
                                                ((-3.95, 0, 2.6), (-4.25, 0, 8.75), 0.11, 6.7, (-1.75, 0.32, 5.0), (-5.6, 0.32, 6.65))):
        at = r.mast(foot, truck, thick)
        r.top(at(top), 0.32, True)
        r.tube("spar", [fore, Vector(fore).lerp(Vector(peak), 0.45), peak], [0.03, 0.06, 0.025], 8)
        r.furled(fore, peak, 0.15, 12)
        for s in (1, -1):
            r.shrouds([(foot[0] + 0.1 - 0.2 * k, s * 0.72, 2.75 if foot[0] > -3 else 3.35) for k in range(4)], at(top - 0.1), 12)
        r.rope(peak, at(truck[2] - 0.2), 0.011)
    r.tube("spar", [(-4.6, 0.0, 2.85), (-6.45, 0.0, 3.55)], [0.07, 0.04], 8)
    for a, c in (((1.5, 0, 7.9), (5.0, 0, 2.55)), ((1.6, 0, 5.1), (4.4, 0, 2.3)), ((-1.0, 0, 8.7), (1.6, 0, 5.4)), ((-0.85, 0, 5.5), (1.7, 0, 2.2)),
                 ((-2.6, 0, 6.2), (-0.8, 0, 2.6)), ((-4.2, 0, 6.9), (-2.4, 0, 3.6))):
        r.rope(a, c, 0.014)


def fluyt(r, brace):
    for foot, truck, thick, top, tiers in (((3.0, 0, 0.8), (3.0, 0, 8.3), 0.13, 4.6, ((4.4, 1.7, 1.9, 1.85), (6.9, 1.2))),
                                           ((0.3, 0, 0.6), (0.2, 0, 10.0), 0.15, 5.4, ((5.2, 2.0, 1.9, 2.15), (8.4, 1.45)))):
        r.square_mast(foot, truck, (top,), tiers, brace, 1.2, 1.5, thick, 0.4, basket=True)
    at = r.mast((-3.0, 0, 1.6), (-3.15, 0, 7.6), 0.12)
    r.top(at(5.3), 0.32, True)
    fore, peak, low = (-1.2, -0.3, 3.0), (-4.9, -0.3, 6.6), (-5.1, -0.45, 3.4)
    r.tube("spar", [fore, Vector(fore).lerp(Vector(peak), 0.4), peak], [0.03, 0.07, 0.03], 8)
    r.fore_and_aft(Vector(peak) - Vector((0, 0, 0.06)), Vector(fore) - Vector((0, 0, 0.05)), low, (0, -0.3, 0))
    r.tube("spar", [(3.9, 0, 1.6), (6.2, 0, 3.1)], [0.11, 0.05], 8)
    for a, c in (((3.0, 0, 7.4), (6.0, 0, 3.0)), ((0.25, 0, 8.9), (3.0, 0, 4.9)), ((0.25, 0, 5.3), (2.9, 0, 2.2)), ((-3.1, 0, 5.4), (0.2, 0, 2.4))):
        r.rope(a, c, 0.014)


def pennant(r, at, length, seed, away):
    """A narrow flag at a masthead, streaming away (degrees in the ship's frame)."""
    rnd = random.Random(seed)
    a = math.radians(away)
    d, q = Vector((math.cos(a), math.sin(a), 0)), rnd.uniform(0, 6)
    n = 16
    top, low = [], []
    for i in range(n + 1):
        k = i / n
        p = Vector(at) + d * (length * k) + Vector((-d.y, d.x, 0)) * (0.09 * math.sin(k * 9 + q) * (0.2 + k)) - Vector((0, 0, 0.16 * k * k * length))
        w = 0.13 * (1 - 0.85 * k)
        top.append(p + Vector((0, 0, w)))
        low.append(p - Vector((0, 0, w)))
    r.add("flag", top + low, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])


def ship(kind, at, yaw, brace=15.0, sails=(236, 233, 225), worn=0.9, light=0.22, scale=1.0, heel=0.0, sink=0.0, seed=1, flag=None, val=1.0, sat=1.0, tint=(1.0, 1.0, 1.0), thin=1.0, rig=None, cloth=None):
    """A ship under sail at `at`, its bow towards yaw (degrees from +x), its yards braced: over 0 their port
    ends go forward and the sails look to starboard. rig is a function that rigs it otherwise than its kind's
    own, cloth another material for its sails. Returns its objects."""
    m = Matrix.Translation(Vector(at) - Vector((0, 0, sink))) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(heel), 4, "X") @ \
        Matrix.Scale(scale, 4)
    r = Rig(seed, thin)
    objs = []
    materials = {"cloth": cloth or canvas(sails, light, worn), "spar": plain("m_spar", (104, 70, 44), 0.35, stretch=(1, 1, 0.3)),
                 "rope": plain("m_rope", (52, 40, 30), 0.2), "dark": plain("m_dark", (14, 11, 10), 0.1), "lid": plain("m_lid", (120, 60, 34), 0.3),
                 "gilt": plain("m_gilt", (170, 126, 60), 0.35, 0.45, 0.5), "panel": plain("m_panel", (96, 56, 34), 0.45), "deck": plain("m_deck", (150, 112, 74), 0.3),
                 "pane": plain("m_pane", (60, 78, 104), 0.3, 0.1, 0.8), "flag": plain("m_flag", (150, 34, 30), 0.2)}
    if kind in LOFTED:
        loft(r, LOFTED[kind])
        materials["hull"] = bpy.data.materials.get("m_hull_" + kind) or timber("m_hull_" + kind, LOFTED[kind]["bands"])
    else:
        objs = stern_hull(kind, 0.75 if kind == "fluyt" else 0.5, val, sat, tint)
        for o in objs:
            o.data.transform(m)
    (rig or {"brig": brig, "corvette": corvette, "frigate": frigate, "galleon": galleon, "fluyt": fluyt}[kind])(r, brace)
    if flag:
        for k, place in enumerate(flag):
            pennant(r, *place, seed + k, 180)
    return objs + r.done(materials, m, {"cloth": "cloth", "hull": "side"})
