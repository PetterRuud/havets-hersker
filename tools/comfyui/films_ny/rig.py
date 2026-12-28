"""Masts, yards, sails and ropes for the ships seen close in ships.py: the two hulls made to be seen from
astern (models/galleon.glb and models/fluyt.glb, Tripo's, without masts, since what Tripo makes of ropes
and spars is lumps), galeone and fleute, and the hull lofted there for korvette. Everything is in the ship's own frame (the bow +x, port +y, the waterline z 0, ten
units long) and hangs on the hull, so it rocks with it.
"""
import math

from mathutils import Vector

import scene_kit as sk

TAU = math.tau
SPAR = (96, 70, 46)
SPAR_DARK = (62, 46, 32)
ROPE = (58, 46, 34)


class Rig:
    """Collects the parts of one material each (wood, rope, cloth) and makes one mesh of each."""

    def __init__(self, hull, rnd, spar=SPAR, dark=SPAR_DARK, rope=ROPE, canvas=(214, 200, 166)):
        self.hull, self.rnd = hull, rnd
        self.spar, self.dark, self.rope_colour, self.canvas = spar, dark, rope, canvas
        self.parts = {k: ([], [], []) for k in ("wood", "rope", "cloth")}

    def add(self, kind, verts, faces, colours):
        vs, fs, cs = self.parts[kind]
        b = len(vs)
        vs.extend(verts)
        fs.extend(tuple(i + b for i in f) for f in faces)
        cs.extend(colours)

    def finish(self, wood, rope, cloth):
        out = {}
        for kind, mat in (("wood", wood), ("rope", rope), ("cloth", cloth)):
            vs, fs, cs = self.parts[kind]
            if fs:
                out[kind] = sk.vc_mesh("rig_" + kind, vs, fs, cs, mat)
                out[kind].parent = self.hull
        return out

    # ---- spars and ropes

    def tube(self, points, radii, colour, sides=7, kind="wood"):
        """A faceted tube through points, radii at each, its ends closed."""
        pts = [Vector(p) for p in points]
        verts, faces, cols = [], [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = d.cross(a)
            for k in range(sides):
                t = TAU * k / sides
                verts.append(p + (a * math.cos(t) + b * math.sin(t)) * radii[i])
        for i in range(len(pts) - 1):
            for k in range(sides):
                n = (k + 1) % sides
                faces.append((i * sides + k, i * sides + n, (i + 1) * sides + n, (i + 1) * sides + k))
                cols.append(sk.shade(colour, self.rnd.uniform(0.9, 1.08)))
        for i in (0, len(pts) - 1):
            faces.append(tuple(i * sides + k for k in range(sides)))
            cols.append(colour)
        self.add(kind, verts, faces, cols)

    def rope(self, a, b, sag=0.0, r=0.018, steps=6):
        a, b = Vector(a), Vector(b)
        n = steps if sag else 1
        pts = [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
        self.tube(pts, [r] * (n + 1), self.rope_colour, sides=4, kind="rope")

    def mast(self, foot, truck, r=0.15):
        """A mast in three lengths, each thinner than the last; returns at(z), its axis at that height."""
        foot, truck = Vector(foot), Vector(truck)
        at = lambda z: foot.lerp(truck, (z - foot.z) / (truck.z - foot.z))  # noqa: E731
        zs = [foot.z + (truck.z - foot.z) * k for k in (0.0, 0.56, 0.561, 0.85, 0.851, 1.0)]
        self.tube([at(z) for z in zs], [r, r * 0.8, r * 0.62, r * 0.5, r * 0.34, r * 0.22], self.spar)
        return at

    def nest(self, at, r=0.42, h=0.34):
        """A round top: its floor on brackets, a basket of stanchions and two rails."""
        at, sides = Vector(at), 12
        ring = lambda rad, z: [at + Vector((math.cos(TAU * k / sides) * rad, math.sin(TAU * k / sides) * rad, z)) for k in range(sides)]  # noqa: E731
        lathe = [ring(0.1, -0.32), ring(r * 0.86, -0.04), ring(r * 0.92, 0.04)]
        verts = [v for loop in lathe for v in loop]
        faces, cols = [], []
        for i in range(2):
            for k in range(sides):
                n = (k + 1) % sides
                faces.append((i * sides + k, i * sides + n, (i + 1) * sides + n, (i + 1) * sides + k))
                cols.append(sk.shade(self.dark, self.rnd.uniform(0.9, 1.15)))
        faces.append(tuple(2 * sides + k for k in range(sides)))
        cols.append(self.dark)
        self.add("wood", verts, faces, cols)
        for z, rad in ((h * 0.55, r * 0.98), (h, r * 1.06)):
            loop = ring(rad, z)
            self.tube(loop + [loop[0]], [0.028] * (sides + 1), self.dark, sides=4)
        for low, high in zip(ring(r * 0.92, 0.0), ring(r * 1.06, h)):
            self.tube([low, high], [0.02, 0.02], self.dark, sides=4)

    def yard(self, middle, half, brace=0.0, tilt=0.0, r=0.075):
        """A yard across the ship, its port end `brace` degrees forward and `tilt` degrees up; returns its
        port and its starboard end."""
        middle = Vector(middle)
        b, t = math.radians(brace), math.radians(tilt)
        d = Vector((math.sin(b) * math.cos(t), math.cos(b) * math.cos(t), math.sin(t)))
        self.tube([middle + d * (half * k) for k in (1.0, 0.55, 0.0, -0.55, -1.0)], [r * 0.45, r * 0.85, r, r * 0.85, r * 0.45], self.dark)
        return middle + d * half, middle - d * half

    def shrouds(self, feet, top, rungs=14, r=0.016):
        """The ropes from the ship's side (feet, from fore to aft) to the mast's top, with ratlines."""
        feet, top = [Vector(f) for f in feet], Vector(top)
        spread = [top + (f - top) * 0.04 for f in feet]
        for f, t in zip(feet, spread):
            self.rope(f, t, r=r)
        for i in range(1, rungs):
            k = i / rungs
            row = [f.lerp(t, k) for f, t in zip(feet, spread)]
            for a, b in zip(row, row[1:]):
                self.rope(a, b, r=r * 0.7)

    # ---- canvas

    def sail(self, head, foot, belly, cols=10, rows=8, roach=0.25, tone=1.0):
        """A square sail between its head's ends and its foot's (port, starboard), blown out by belly (a
        vector); its cloths, strips of canvas side by side, a little lighter and darker in turn."""
        (hp, hs), (fp, fs) = [[Vector(p) for p in pair] for pair in (head, foot)]
        belly = Vector(belly)
        verts, faces, colours = [], [], []
        for j in range(rows + 1):
            v = j / rows
            for i in range(cols + 1):
                u = i / cols
                p = hp.lerp(hs, u).lerp(fp.lerp(fs, u), v)
                full = math.sin(math.pi * (0.08 + 0.84 * u)) * math.sin(math.pi * min(1.0, 0.1 + 0.72 * v))
                p += belly * full * self.rnd.uniform(0.94, 1.06)
                p.z += roach * math.sin(math.pi * u) * v ** 3
                verts.append(p)
        for j in range(rows):
            for i in range(cols):
                a, b, c, d = j * (cols + 1) + i, j * (cols + 1) + i + 1, (j + 1) * (cols + 1) + i + 1, (j + 1) * (cols + 1) + i
                cloth = (0.95 if i % 2 else 1.03) * tone
                for tri in (((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))):
                    faces.append(tri)
                    colours.append(sk.shade(self.canvas, cloth * self.rnd.uniform(0.95, 1.05)))
        self.add("cloth", verts, faces, colours)

    def jib(self, head, tack, clew, belly, rows=8, tone=1.0):
        """A three-cornered sail (or, with its head a pair of points, a gaff's four-cornered one)."""
        head = [Vector(p) for p in head] if isinstance(head[0], (tuple, Vector)) else [Vector(head)] * 2
        tack, clew, belly = Vector(tack), Vector(clew), Vector(belly)
        verts, faces, colours = [], [], []
        for j in range(rows + 1):
            v = j / rows
            for i in range(rows + 1):
                u = i / rows
                full = math.sin(math.pi * u) * math.sin(math.pi * min(1.0, 0.1 + 0.8 * v))
                verts.append(head[0].lerp(tack, v).lerp(head[1].lerp(clew, v), u) + belly * full)
        for j in range(rows):
            for i in range(rows):
                a, b, c, d = j * (rows + 1) + i, j * (rows + 1) + i + 1, (j + 1) * (rows + 1) + i + 1, (j + 1) * (rows + 1) + i
                for tri in ((a, b, c), (a, c, d)):
                    if len({tuple(verts[k]) for k in tri}) == 3:
                        faces.append(tri)
                        colours.append(sk.shade(self.canvas, tone * self.rnd.uniform(0.93, 1.05)))
        self.add("cloth", verts, faces, colours)

    def furled(self, a, b, r=0.15, lumps=9, hang=(0, 0, -1), tone=1.0):
        """A sail taken in along the spar from a to b: a roll under it, drawn tight by a gasket between
        each two lumps."""
        a, b, hang = Vector(a), Vector(b), Vector(hang).normalized()
        d = (b - a).normalized()
        out = d.cross(hang).normalized()
        sides, steps = 7, lumps * 4
        verts, faces, colours = [], [], []
        sizes = [self.rnd.uniform(0.75, 1.2) for _ in range(lumps + 1)]
        for i in range(steps + 1):
            u = i / steps
            k = min(lumps - 1, int(u * lumps))
            swell = abs(math.sin(math.pi * u * lumps)) ** 0.7
            fat = r * (0.42 + 0.75 * swell * sizes[k]) * (0.55 + 0.45 * math.sin(math.pi * min(1.0, max(0.0, u))) ** 0.5)
            c = a.lerp(b, u) + hang * (0.05 + fat * 0.95)
            for s in range(sides):
                t = TAU * s / sides + 0.3 * (i % 2)
                verts.append(c + (out * math.cos(t) * 0.85 + hang * math.sin(t) * 1.1) * fat)
        for i in range(steps):
            for s in range(sides):
                n = (s + 1) % sides
                q = (i * sides + s, i * sides + n, (i + 1) * sides + n, (i + 1) * sides + s)
                for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    faces.append(tri)
                    colours.append(sk.shade(self.canvas, tone * self.rnd.uniform(0.84, 1.08)))
        self.add("cloth", verts, faces, colours)
