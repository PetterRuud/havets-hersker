"""Grown shapes for the rendered pictures and films (tools/comfyui/news_ny/news_films.py): limbs, balls and hollows
melted together in a grid of distances and skinned by OpenVDB, and out of them a man who takes any pose, a skeleton
and the dead in their shrouds. No model of anybody's: everything is measured out here. Imported inside Blender.

A man stands on his own ground at z 0, faces -y and has his right side at -x; he is 1.8 high and is scaled and
turned where he is set. A pose says where his pelvis is, how his back leans, and where his hands and feet are; his
elbows and knees follow (Pose).
"""
import math

import bpy
import numpy as np
import openvdb
from mathutils import Matrix, Vector

import town_surfaces as S

TAU = math.tau


# --- Clay --------------------------------------------------------------------------------------------------

class Clay:
    """Shapes melted into one another over about `melt`; every shape has a label, that its skin is coloured by."""

    def __init__(self, melt=0.02):
        self.melt, self.grown, self.cuts = melt, [], []

    @staticmethod
    def _stretch(p, flat):
        """The points brought into a space where the shape is round; flat is (way, how much thinner that way)."""
        if not flat:
            return p
        way, much = Vector(flat[0]).normalized(), flat[1]
        k = sum(p[i] * way[i] for i in range(3)) * (much - 1)
        return [p[i] + k * way[i] for i in range(3)]

    def limb(self, a, b, ra, rb, label="skin", flat=None, cut=False):
        """A round limb from a to b, ra and rb thick."""
        a, b = Vector(a), Vector(b)
        if (b - a).length < 1e-5:
            b = a + Vector((0, 0, 1e-4))
        r = max(ra, rb)
        lo, hi = [min(a[i], b[i]) - r for i in range(3)], [max(a[i], b[i]) + r for i in range(3)]
        q = self._stretch([np.float32(v) for v in a], flat), self._stretch([np.float32(v) for v in b], flat)

        def d(p):
            p = self._stretch(p, flat)
            w = [q[1][i] - q[0][i] for i in range(3)]
            long = sum(v * v for v in w)
            t = np.clip(sum((p[i] - q[0][i]) * w[i] for i in range(3)) / long, 0, 1)
            return np.sqrt(sum((p[i] - q[0][i] - t * w[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)
        (self.cuts if cut else self.grown).append((d, lo, hi, label))

    def line(self, points, radii, label="skin", flat=None):
        radii = radii if isinstance(radii, (list, tuple)) else [radii] * len(points)
        for k in range(len(points) - 1):
            self.limb(points[k], points[k + 1], radii[k], radii[k + 1], label, flat)

    def ball(self, at, radii, label="skin", turn=None, cut=False):
        """An ellipsoid; turn is a rotation matrix."""
        at, r = Vector(at), Vector(radii if isinstance(radii, (list, tuple, Vector)) else (radii,) * 3)
        turn = (turn.to_3x3() if turn else Matrix.Identity(3))
        reach = [math.sqrt(sum((turn[i][j] * r[j]) ** 2 for j in range(3))) for i in range(3)]
        lo, hi = [at[i] - reach[i] for i in range(3)], [at[i] + reach[i] for i in range(3)]

        def d(p):
            v = [p[i] - at[i] for i in range(3)]
            own = [sum(turn[i][j] * v[i] for i in range(3)) for j in range(3)]
            k0 = np.sqrt(sum((own[j] / r[j]) ** 2 for j in range(3))) + 1e-6
            k1 = np.sqrt(sum((own[j] / (r[j] * r[j])) ** 2 for j in range(3))) + 1e-6
            return k0 * (k0 - 1) / k1
        (self.cuts if cut else self.grown).append((d, lo, hi, label))

    def skin(self, step, sharp=None):
        """The clay's surface: its points, its faces, and at every point the label it is nearest to."""
        lo = np.min([g[1] for g in self.grown], 0) - 4 * step - self.melt
        hi = np.max([g[2] for g in self.grown], 0) + 4 * step + self.melt
        n = np.ceil((hi - lo) / step).astype(int) + 1
        axes = [np.float32(lo[i] + step * np.arange(n[i])) for i in range(3)]
        total = np.zeros(n, np.float32)

        def block(g, margin):
            cut = []
            for i in range(3):
                a = max(0, int((g[1][i] - margin - lo[i]) / step))
                b = min(n[i], int((g[2][i] + margin - lo[i]) / step) + 2)
                cut.append(slice(a, max(a + 1, b)))
            p = [axes[0][cut[0]][:, None, None], axes[1][cut[1]][None, :, None], axes[2][cut[2]][None, None, :]]
            return tuple(cut), p
        k = self.melt / 2.4
        for g in self.grown:
            where, p = block(g, 3 * k + 3 * step)
            total[where] += np.exp(-np.maximum(g[0](p), -14 * k) / k)
        far = 3 * step + 3 * k
        d = np.minimum(-k * np.log(np.maximum(total, 1e-12)), far)
        q = (sharp or self.melt * 0.3) / 2.4
        for g in self.cuts:
            where, p = block(g, 3 * step)
            e = -g[0](p)
            d[where] = np.minimum(np.maximum(d[where], e) + q * np.log1p(np.exp(-np.abs(d[where] - e) / q)), far)
        grid = openvdb.FloatGrid(float(far))
        grid.copyFromArray(d)
        points, tris, quads = grid.convertToPolygons(0.0, 0.0)
        points = np.asarray(points, np.float32) * step + np.float32(lo)
        best, names = np.full(len(points), 1e9, np.float32), np.zeros(len(points), np.int32)
        labels = sorted({g[3] for g in self.grown})
        for g in self.grown:
            near = np.all((points > np.array(g[1]) - 0.06) & (points < np.array(g[2]) + 0.06), 1)
            if near.any():
                e = np.full(len(points), 1e9, np.float32)
                e[near] = g[0]([points[near, i] for i in range(3)])
                m = e < best
                best[m], names[m] = e[m], labels.index(g[3])
        return points, np.asarray(tris), np.asarray(quads), names, labels


def solid(name, points, tris, quads, material, marks):
    """A smooth mesh of the skin; marks are numbers or colours named on its points."""
    me = bpy.data.meshes.new(name)
    faces = np.concatenate([np.asarray(quads, np.int32).reshape(-1), np.asarray(tris, np.int32).reshape(-1)])
    count = [4] * len(quads) + [3] * len(tris)
    me.vertices.add(len(points))
    me.vertices.foreach_set("co", np.asarray(points, np.float32).ravel())
    me.loops.add(len(faces))
    me.loops.foreach_set("vertex_index", faces)
    me.polygons.add(len(count))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(count)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    me.flip_normals()
    for key, v in marks.items():
        v = np.asarray(v, np.float32)
        a = me.attributes.new(key, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "POINT")
        a.data.foreach_set("vector" if v.ndim == 2 else "value", v.ravel())
    me.shade_smooth()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def soft_noise(p, seed):
    """Noise at the points, 0 to 1."""
    g = np.random.default_rng(seed).random((32, 32, 32)).astype(np.float32)
    i = np.floor(p).astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
                out = out + w * g[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32]
    return out


# --- The man -----------------------------------------------------------------------------------------------

LOOK = {"skin": (196, 142, 102), "hair": (52, 36, 26), "cloth": (92, 104, 58), "shirt": (196, 188, 168), "belt": (48, 34, 26), "boot": (58, 42, 32), "hat": (60, 50, 44)}


def body_material():
    """Skin, cloth and hair by the colour on the points; "weave" is 1 on cloth."""
    m = bpy.data.materials.get("m_people")
    if m:
        return m
    n = S.Net("m_people", 0.6, 0.3)
    pos = n.node("TexCoord").outputs["Object"]
    weave = n.node("Attribute", attribute_name="weave").outputs["Fac"]
    fine, patch = n.noise(pos, 34.0, 4, 0.7), n.noise(pos, 6.0, 4, 0.6)
    c = n.times(n.colour_of("tint"), n.span(patch, 0.3, 0.7, 0.8, 1.15))
    c = n.times(c, n.span(n.math("MULTIPLY", weave, n.math("SUBTRACT", fine, 0.5)), -0.2, 0.2, 0.7, 1.3))
    n.put(n.b.inputs["Roughness"], n.span(weave, 0.0, 1.0, 0.5, 0.92))
    n.b.inputs["Subsurface Radius"].default_value = (0.02, 0.008, 0.005)
    n.b.inputs["Subsurface Scale"].default_value = 1.0
    n.put(n.b.inputs["Subsurface Weight"], n.span(weave, 0.0, 0.3, 0.12, 0.0))
    n.bump(n.math("ADD", n.math("MULTIPLY", patch, n.math("ADD", weave, 0.15)), n.math("MULTIPLY", fine, n.math("MULTIPLY", weave, 0.4))), 0.5, 0.02)
    return n.done(c)


def joint(a, t, l1, l2, pole):
    """Where the elbow or knee is between a and what it reaches for (and how far that is reached)."""
    a, t, pole = Vector(a), Vector(t), Vector(pole)
    way = t - a
    long = min(max(way.length, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    way = way.normalized()
    t = a + way * long
    x = (l1 * l1 - l2 * l2 + long * long) / (2 * long)
    y = math.sqrt(max(0.0, l1 * l1 - x * x))
    side = pole - way * pole.dot(way)
    side = side.normalized() if side.length > 1e-4 else Vector((0, 1, 0))
    return a + way * x + side * y, t


class Pose:
    """How a man holds himself. hands and feet are (right, left), in his own space; None lets a hand hang.
    elbows and knees say which way they bend. grip closes a hand."""

    def __init__(self, pelvis=(0, 0, 0.95), lean=0.0, side=0.0, twist=0.0, turn=0.0, head=(0, 0, 0), hands=(None, None), feet=((-0.11, 0, 0), (0.11, 0, 0)), toes=(-8, 8),
                 elbows=((-0.5, 1, -0.2), (0.5, 1, -0.2)), knees=((0, -1, 0), (0, -1, 0)), grip=(False, False), points=(None, None)):
        self.pelvis, self.lean, self.side, self.twist, self.turn, self.head = Vector(pelvis), lean, side, twist, turn, head
        self.hands, self.feet, self.toes, self.elbows, self.knees, self.grip, self.points = hands, feet, toes, elbows, knees, grip, points


def walk(t, stride=0.62, **more):
    """One step of a walk, t going from 0 to 1 over both legs' steps."""
    feet, hands = [], []
    for s, q in ((-1, 0.0), (1, 0.5)):
        k = (t + q) % 1.0
        if k < 0.6:     # on the ground, going back under him
            y, z, = -stride / 2 + stride * k / 0.6, 0.0
        else:
            u = (k - 0.6) / 0.4
            y, z = stride / 2 - stride * (u * u * (3 - 2 * u)), 0.13 * math.sin(math.pi * u)
        feet.append((s * 0.09, y, z))
        hands.append((s * 0.27, 0.02 - 0.5 * y, 0.86 + 0.25 * abs(y) * 0.5))
    bob = 0.02 * math.cos(TAU * 2 * t)
    p = dict(pelvis=(0, 0, 0.925 + bob), lean=4, twist=7 * math.sin(TAU * t), hands=hands, feet=feet)
    p.update(more)
    return Pose(**p)


def man(pose, look=None, shirt=None, legs="long", hat=None, fine=0.012, seed=1, name="man", material=None, bulk=1.0, hair=True):
    """The man in a pose. look changes LOOK's colours; shirt is None, "sleeves" or "vest"; legs "long" or "knee";
    hat None, "cap", "kerchief" or "wide"."""
    look = {**LOOK, **(look or {})}
    c = Clay(0.028)
    P = pose.pelvis
    turn = Matrix.Rotation(math.radians(pose.turn), 3, "Z")
    hips = lambda x, y, z: P + turn @ Vector((x, y, z))  # noqa: E731
    back = turn @ Matrix.Rotation(math.radians(pose.twist), 3, "Z") @ Matrix.Rotation(math.radians(pose.side), 3, "Y") @ Matrix.Rotation(math.radians(pose.lean), 3, "X")
    half = turn @ Matrix.Rotation(math.radians(pose.twist / 2), 3, "Z") @ Matrix.Rotation(math.radians(pose.side / 2), 3, "Y") @ Matrix.Rotation(math.radians(pose.lean / 2), 3, "X")
    waist = P + half @ Vector((0, 0, 0.14))
    T = lambda x, y, z: waist + back @ Vector((x * bulk, y * bulk, z - 0.14))  # noqa: E731
    top = "shirt" if shirt else "skin"
    slack = 0.012 if shirt else 0.0
    b = lambda at, r, label: c.ball(at, tuple(v * bulk + (slack if label == "shirt" else 0) for v in r), label, back)  # noqa: E731
    # The hips and the back.
    c.ball(hips(0, 0.005, 0.02), (0.165 * bulk, 0.118 * bulk, 0.115), "cloth", turn)
    for s in (-1, 1):
        c.ball(hips(s * 0.075, 0.055, -0.045), (0.085, 0.082, 0.09), "cloth", turn)
    c.ball(hips(0, 0, 0.105), (0.156 * bulk + slack, 0.112 * bulk + slack, 0.026), "belt", half)
    c.ball(P + half @ Vector((0, -0.004, 0.17)), (0.138 * bulk + slack, 0.098 * bulk + slack, 0.12), top, half)
    b(T(0, 0.012, 0.34), (0.158, 0.112, 0.19), top)
    for s in (-1, 1):
        b(T(s * 0.074, -0.068, 0.415), (0.082, 0.042, 0.06), top)
        b(T(s * 0.115, 0.045, 0.33), (0.058, 0.062, 0.14), top)
        b(T(s * 0.085, 0.085, 0.43), (0.068, 0.036, 0.078), top)
        c.limb(T(s * 0.028, 0.03, 0.605), T(s * 0.15, 0.015, 0.51), 0.036 * bulk, 0.042 * bulk + slack, top)
        c.limb(T(s * 0.02, -0.02, 0.5), T(s * 0.165, 0.0, 0.5), 0.045, 0.052 + slack, top)
        if not shirt:
            c.ball(T(s * 0.045, -0.092, 0.22), (0.045, 0.016, 0.085), top, back)
    # The neck and the head.
    c.limb(T(0, 0.018, 0.575 if shirt else 0.53), T(0, -0.004, 0.665), 0.058 * bulk ** 0.7, 0.052 * bulk ** 0.7, "skin")
    if shirt:
        c.ball(T(0, 0.022, 0.565), (0.09, 0.086, 0.036), top, back)
    nod, look_way, tilt = pose.head
    h = back @ Matrix.Rotation(math.radians(look_way), 3, "Z") @ Matrix.Rotation(math.radians(tilt), 3, "Y") @ Matrix.Rotation(math.radians(nod), 3, "X")
    neck = T(0, 0.0, 0.66)
    H = lambda x, y, z: neck + h @ Vector((x, y - 0.015, z + 0.1))  # noqa: E731
    c.ball(H(0, 0.012, 0.03), (0.074, 0.094, 0.088), "skin", h)
    c.ball(H(0, -0.036, -0.05), (0.054, 0.056, 0.056), "skin", h)
    c.ball(H(0, -0.074, -0.092), (0.026, 0.02, 0.02), "skin", h)
    c.limb(H(0, -0.086, 0.014), H(0, -0.108, -0.024), 0.008, 0.014, "skin")
    c.limb(H(-0.04, -0.074, 0.026), H(0.04, -0.074, 0.026), 0.015, 0.015, "skin")
    for s in (-1, 1):
        c.ball(H(s * 0.076, 0.012, -0.004), (0.011, 0.022, 0.032), "skin", h)
        c.ball(H(s * 0.045, -0.06, -0.022), (0.024, 0.022, 0.02), "skin", h)
        c.ball(H(s * 0.03, -0.094, 0.006), (0.016, 0.012, 0.011), "skin", h, cut=True)
    if hat == "cap":
        c.ball(H(0, 0.02, 0.07), (0.098, 0.118, 0.055), "hat", h)
        c.ball(H(0, -0.09, 0.045), (0.07, 0.05, 0.012), "hat", h)
    elif hat == "kerchief":
        c.ball(H(0, 0.02, 0.05), (0.084, 0.102, 0.08), "hat", h)
        c.limb(H(0.0, 0.11, 0.01), H(0.02, 0.15, -0.08), 0.022, 0.008, "hat")
    elif hat == "wide":
        c.ball(H(0, 0.012, 0.075), (0.2, 0.21, 0.014), "hat", h)
        c.ball(H(0, 0.012, 0.11), (0.088, 0.1, 0.075), "hat", h)
    if hair and hat != "kerchief":
        c.ball(H(0, 0.032, 0.046), (0.082, 0.096, 0.086), "hair", h)
        c.ball(H(0, 0.06, -0.02), (0.064, 0.056, 0.06), "hair", h)
    # The arms.
    for k, s in enumerate((-1, 1)):
        sh = T(s * 0.19, 0.008, 0.478)
        hand = pose.hands[k]
        hand = Vector(hand) if hand is not None else sh + Vector((s * 0.07, -0.03, -0.55))
        # A raised arm takes its shoulder with it.
        k_up = min(1.0, max(0.0, (hand.z - sh.z) / 0.45))
        sh = sh + back @ Vector((-s * 0.03, 0, 0.075)) * k_up
        el, wr = joint(sh, hand, 0.3 * bulk ** 0.5, 0.265, Vector(pose.elbows[k]))
        sleeve = "shirt" if shirt == "sleeves" else "skin"
        w = slack if shirt == "sleeves" else 0.0
        c.ball(sh, 0.064 * bulk + slack, top)
        c.limb(sh, el, 0.049 * bulk + w, 0.04 * bulk + w, sleeve)
        c.ball(sh.lerp(el, 0.48), (0.05 * bulk + w,) * 3, sleeve)
        low = "skin"
        c.limb(el, wr, 0.041 * bulk, 0.027, low)
        c.ball(el.lerp(wr, 0.25), 0.043 * bulk, low)
        if shirt == "sleeves":
            c.limb(el, el.lerp(wr, 0.3), 0.052, 0.054, "shirt")
        way = Vector(pose.points[k]).normalized() if pose.points[k] is not None else (wr - el).normalized()
        if pose.grip[k]:
            c.ball(wr + way * 0.045, (0.042, 0.042, 0.046), "skin")
        else:
            flat = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.8 else Vector((s, 0, 0))).normalized()
            c.limb(wr, wr + way * 0.075, 0.026, 0.038, "skin", (flat, 1.7))
            c.limb(wr + way * 0.075, wr + way * 0.165, 0.034, 0.016, "skin", (flat, 1.9))
            thumb = flat.cross(way).normalized()
            c.limb(wr + way * 0.04, wr + way * 0.09 + thumb * 0.05, 0.014, 0.011, "skin")
    # The legs and the feet.
    for k, s in enumerate((-1, 1)):
        hip = hips(s * 0.092 * bulk, 0, -0.03)
        foot = Vector(pose.feet[k])
        ankle = foot + Vector((0, 0, 0.085))
        kn, an = joint(hip, ankle, 0.43, 0.43, Vector(pose.knees[k]))
        c.limb(hip, kn, 0.086 * bulk + 0.006, 0.056 + 0.006, "cloth")
        c.ball(hip.lerp(kn, 0.35) + Vector((0, -0.012, 0)), 0.082 * bulk, "cloth")
        shin = "cloth" if legs == "long" else "skin"
        w = 0.01 if legs == "long" else 0.0
        c.limb(kn, an, 0.052 + w, 0.034 + w * 1.4, shin)
        c.ball(kn.lerp(an, 0.3) + (an - kn).normalized().cross(Vector((1, 0, 0))).normalized() * -0.018, (0.048 + w, 0.048 + w, 0.08), shin)
        toe = turn @ Matrix.Rotation(math.radians(pose.toes[k]), 3, "Z") @ Vector((0, -1, 0))
        # A foot lies as the leg lets it: flat under one who stands, along the shin of one who hangs.
        down = Vector((0, 0, -1)) if (an - kn).normalized().z < -0.5 else (an - kn).normalized()
        c.limb(an - toe * 0.035 + down * 0.045, an + toe * 0.13 + down * 0.055, 0.038, 0.028, "boot")
        c.limb(an, an + down * 0.045, 0.036, 0.04, "boot")
    points, tris, quads, own, labels = c.skin(fine)
    tint = np.array([S.lin(*look[q]) for q in labels], np.float32)[own]
    woven = np.array([q in ("cloth", "shirt", "hat") for q in labels])[own].astype(np.float32)
    # Folds in what is woven, locks in the hair.
    folds = soft_noise(points * np.float32((9, 9, 5)) + seed * 3.1, seed) - 0.5 + 0.5 * (soft_noise(points * 21 + seed, seed + 5) - 0.5)
    locks = np.array([q == "hair" for q in labels])[own] * (soft_noise(points * 60 + seed, seed + 9) - 0.4)
    o = solid(name, points, tris, quads, material or body_material(), {"tint": tint, "weave": woven})
    if woven.any() or hair:
        v = np.zeros(len(points) * 3, np.float32)
        o.data.vertices.foreach_get("normal", v)
        points = points + v.reshape(-1, 3) * (0.022 * folds * woven + 0.02 * locks)[:, None]
        o.data.vertices.foreach_set("co", points.astype(np.float32).ravel())
        o.data.update()
    return o


def stand(o, at, yaw=0.0, tall=1.8, tip=None):
    """Sets a man (or whatever stands on its own ground) at a place, turned by yaw degrees; tip turns him over first."""
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ (tip or Matrix.Identity(4)) @ Matrix.Scale(tall / 1.8, 4)
    return o


# --- The dead ----------------------------------------------------------------------------------------------

def shroud(bend=0.0, seed=1, long=1.75, material=None):
    """A body sewn into sailcloth, lying along +x from its feet at 0, its head at the end; bend lifts the head's end."""
    c = Clay(0.05)
    line = []
    for k, r, z in ((0.0, 0.06, 0.1), (0.05, 0.085, 0.1), (0.3, 0.095, 0.1), (0.5, 0.14, 0.13), (0.72, 0.17, 0.15), (0.84, 0.12, 0.13), (0.9, 0.09, 0.12), (0.97, 0.1, 0.12)):
        up = bend * max(0.0, k - 0.42) ** 1.3
        line.append((Vector((long * k * math.cos(0.9 * bend * max(0.0, k - 0.42)), 0, z + long * up)), r))
    for (a, ra), (b, rb) in zip(line, line[1:]):
        c.limb(a, b, ra, rb, "shirt", (Vector((0, 0, 1)), 1.15))
    c.ball(line[-1][0], (0.125, 0.108, 0.112), "shirt")
    points, tris, quads, own, labels = c.skin(0.012)
    f = soft_noise(points * np.float32((7, 13, 13)) + seed, seed) - 0.5
    o = solid("shroud", points, tris, quads, material, {})
    v = np.zeros(len(points) * 3, np.float32)
    o.data.vertices.foreach_get("normal", v)
    o.data.vertices.foreach_set("co", (points + v.reshape(-1, 3) * (0.02 * f)[:, None]).astype(np.float32).ravel())
    o.data.update()
    return o


# --- The skeleton ------------------------------------------------------------------------------------------

def bone(c, a, b, r, ends=1.6, bow=(0, 0, 0)):
    """A long bone with its knobs."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    mid = a.lerp(b, 0.5) + Vector(bow)
    side = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0))).normalized()
    c.line([a, a.lerp(mid, 0.4), mid, b.lerp(mid, 0.4), b], [r * ends * 0.85, r, r * 0.92, r, r * ends * 0.85], "bone")
    for p, s in ((a, 1), (b, -1)):
        for q in (-1, 1):
            c.ball(p + side * (q * r * ends * 0.55) + way * (s * r * 0.2), r * ends * 0.78, "bone")


def skull(c, at, turn, k=1.0):
    """A skull whose middle is at `at`, facing -y before it is turned."""
    q = lambda x, y, z: Vector(at) + turn @ (Vector((x, y, z)) * k)  # noqa: E731
    e = lambda p, r, cut=False, t=None: c.ball(q(*p), tuple(v * k for v in (r if isinstance(r, tuple) else (r,) * 3)), "bone", turn @ (t or Matrix.Identity(3)), cut)  # noqa: E731
    l = lambda p0, p1, r0, r1, cut=False: c.limb(q(*p0), q(*p1), r0 * k, r1 * k, "bone", None, cut)  # noqa: E731, E741
    e((0, 0.022, 0.034), (0.071, 0.09, 0.076))
    e((0, -0.03, 0.036), (0.06, 0.052, 0.058))
    e((0, -0.052, -0.03), (0.042, 0.034, 0.04))
    for s in (-1, 1):
        l((s * 0.052, -0.062, 0.022), (s * 0.012, -0.079, 0.024), 0.011, 0.011)                     # the brow
        l((s * 0.054, -0.06, 0.02), (s * 0.055, -0.052, -0.018), 0.009, 0.01)                       # the socket's outer rim
        l((s * 0.052, -0.056, -0.02), (s * 0.026, -0.072, -0.03), 0.011, 0.01)                      # the cheekbone
        l((s * 0.056, -0.052, -0.017), (s * 0.068, 0.006, -0.012), 0.0075, 0.006)                   # its arch back to the ear
        e((s * 0.055, 0.03, -0.03), (0.014, 0.016, 0.022))
        l((s * 0.058, 0.004, -0.016), (s * 0.05, -0.008, -0.076), 0.01, 0.011)                      # the jaw's branch
        l((s * 0.05, -0.008, -0.076), (s * 0.02, -0.066, -0.098), 0.012, 0.012)
        e((s * 0.031, -0.082, 0.0), (0.021, 0.034, 0.0195), True, Matrix.Rotation(math.radians(s * -12), 3, "Y"))
        e((s * 0.064, -0.028, 0.016), (0.014, 0.03, 0.021), True)                                    # the temple's hollow
        e((s * 0.047, -0.03, -0.05), (0.014, 0.022, 0.02), True)
        l((s * 0.0045, -0.093, -0.006), (s * 0.0085, -0.084, -0.031), 0.0055, 0.0092, True)             # the nose
    l((-0.02, -0.066, -0.098), (0.02, -0.066, -0.098), 0.013, 0.013)
    l((0, -0.078, 0.016), (0, -0.089, 0.003), 0.0085, 0.005)
    for k0, z, r in ((0, -0.058, 0.0052), (1, -0.0725, 0.0048)):
        for i in range(-4, 4):
            a = (i + 0.5) * 0.2
            x, y = 0.033 * math.sin(a * 1.15), -0.056 - 0.033 * math.cos(a * 1.15) + 0.004 * k0
            c.limb(q(x, y, z + 0.006), q(x, y, z - 0.006), r * k, r * 0.86 * k, "bone")
        for i in range(-4, 5):
            a = i * 0.2 * 1.15
            e((0.0395 * math.sin(a), -0.056 - 0.0395 * math.cos(a) + 0.004 * k0, z), (0.0014, 0.0045, 0.0075), True, Matrix.Rotation(a, 3, "Z"))
    e((0, -0.05, -0.0655), (0.05, 0.05, 0.0022), True)                                              # between the teeth


def skeleton(c, pelvis, lean, turn_head, right, left, legs, head=None):
    """A sitting skeleton. right and left are (elbow, wrist, fingers' way), legs [(knee, ankle, toes' way)], all points
    in its own space (facing -y); turn_head its head's rotation. head is a finer clay for the skull, if it gets its own."""
    P = Vector(pelvis)
    spine = []
    for k in range(18):
        u = k / 17
        a = math.radians(lean * u ** 0.8)
        prev = spine[-1][0] if spine else P + Vector((0, 0.03, 0.02))
        spine.append((prev + Vector((0, -math.sin(a), math.cos(a))) * (0.035 if k else 0.0), a))
    for k, (p, a) in enumerate(spine):
        r = 0.021 - 0.007 * k / 17
        r_ = Matrix.Rotation(-a, 3, "X")
        c.ball(p, (r * 1.1, r, 0.0135), "bone", r_)
        c.limb(p + r_ @ Vector((0, 0.012, 0)), p + r_ @ Vector((0, 0.05 - 0.012 * k / 17, -0.016)), 0.007, 0.005, "bone")
        for s in (-1, 1):
            c.limb(p, p + r_ @ Vector((s * (0.044 - 0.01 * k / 17), 0.018, 0.0)), 0.007, 0.005, "bone")
    at = lambda k: spine[k]  # noqa: E731
    chest = Matrix.Rotation(-spine[12][1], 3, "X")
    # Twelve pairs of ribs from the spine round to the breastbone.
    front_top, front_low = at(15)[0] + chest @ Vector((0, -0.075, -0.035)), at(11)[0] + chest @ Vector((0, -0.155, -0.035))
    c.limb(front_top, front_low, 0.013, 0.012, "bone", (chest @ Vector((0, 1, 0)), 1.7))
    for i in range(11):
        p, a = at(15 - i) if 15 - i > 4 else at(5)
        u = i / 10
        wide = 0.062 + 0.078 * math.sin(math.pi * min(1.0, 0.18 + 0.66 * u)) ** 0.9
        deep = 0.06 + 0.075 * math.sin(math.pi * min(1.0, 0.12 + 0.6 * u))
        drop = 0.045 + 0.055 * u
        end = front_top.lerp(front_low, min(1.0, i / 6.5))
        for s in (-1, 1):
            pts = []
            steps = 13 if i < 9 else 8
            for j in range(steps):
                w = j / 12 * math.pi
                q = p + chest @ Vector((s * (0.018 + wide * math.sin(w) ** 0.8), 0.03 + deep * (math.cos(w) - 0.72) if w < 0.4 else 0.03 + deep * (math.cos(w) - 0.72), -drop * (1 - math.cos(w)) * 0.5))
                if i < 8 and j > 8:
                    q = q.lerp(end + chest @ Vector((s * 0.012, 0, 0)), ((j - 8) / 4) ** 1.2)
                pts.append(q)
            c.line(pts, 0.0062, "bone", (chest @ Vector((0, 0.5, 1)), 0.72))
    # The girdle, the shoulder blades and the collarbones.
    for s in (-1, 1):
        c.ball(P + Vector((s * 0.085, 0.02, 0.075)), (0.05, 0.016, 0.062), "bone", Matrix.Rotation(s * 0.7, 3, "Z") @ Matrix.Rotation(-0.3, 3, "X"))
        c.line([P + Vector((s * 0.03, 0.05, 0.09)), P + Vector((s * 0.09, 0.035, 0.135)), P + Vector((s * 0.135, -0.03, 0.1)), P + Vector((s * 0.11, -0.05, 0.04))], [0.012, 0.012, 0.012, 0.014], "bone")
        c.line([P + Vector((s * 0.11, -0.05, 0.04)), P + Vector((s * 0.05, -0.085, -0.005)), P + Vector((0, -0.09, -0.005))], [0.014, 0.01, 0.011], "bone")
        c.line([P + Vector((s * 0.1, -0.02, 0.0)), P + Vector((s * 0.06, 0.0, -0.05)), P + Vector((s * 0.035, -0.06, -0.035))], [0.016, 0.014, 0.01], "bone")
    c.ball(P + Vector((0, 0.05, 0.05)), (0.04, 0.02, 0.055), "bone")
    neck = at(15)[0]
    shoulders = []
    for s, arm in ((-1, right), (1, left)):
        sh = neck + chest @ Vector((s * 0.172, -0.01, -0.035))
        shoulders.append(sh)
        c.line([front_top + Vector((s * 0.012, 0, 0.012)), front_top.lerp(sh, 0.5) + chest @ Vector((0, -0.02, 0.018)), sh + Vector((0, 0, 0.02))], [0.009, 0.0065, 0.009], "bone")
        blade = [neck + chest @ Vector((s * 0.06, 0.055, -0.045)), neck + chest @ Vector((s * 0.15, 0.03, -0.035)), neck + chest @ Vector((s * 0.085, 0.06, -0.175))]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            c.limb(blade[a], blade[b], 0.009, 0.007, "bone")
        c.ball((blade[0] + blade[1] + blade[2]) / 3, (0.034, 0.006, 0.052), "bone", chest)
        el, wr, way = (Vector(v) for v in arm)
        bone(c, sh, el, 0.0125, 1.7)
        side = (wr - el).normalized().cross(Vector((0, -1, 0))).normalized()
        bone(c, el + side * 0.012, wr + side * 0.013, 0.0072, 1.5)
        bone(c, el - side * 0.012, wr - side * 0.013, 0.0072, 1.5)
        hand(c, wr, way.normalized(), side)
    for s, (kn, an, toes) in zip((-1, 1), legs):
        hip = P + Vector((s * 0.1, -0.02, 0.01))
        kn, an, toes = Vector(kn), Vector(an), Vector(toes).normalized()
        bone(c, hip, kn, 0.0165, 1.75)
        c.ball(kn + (kn - (hip + an) / 2).normalized() * 0.026, 0.021, "bone")
        side = (an - kn).normalized().cross(toes).normalized()
        bone(c, kn, an, 0.0145, 1.7)
        bone(c, kn + side * 0.032, an + side * 0.022, 0.007, 1.4)
        c.ball(an - toes * 0.03 + Vector((0, 0, -0.03)), (0.024, 0.03, 0.022), "bone")
        for k in range(5):
            a, b = an + toes * 0.04 + side * (0.012 * (k - 2)) + Vector((0, 0, -0.02)), an + toes * (0.125 - 0.006 * abs(k - 1)) + side * (0.02 * (k - 2)) + Vector((0, 0, -0.04))
            c.limb(a, b, 0.0075, 0.007, "bone")
            c.limb(b, b + toes * 0.045 + Vector((0, 0, -0.006)), 0.0068, 0.0055, "bone")
    H = at(17)[0] + chest @ Vector((0, -0.02, 0.095))
    skull(head or c, H, turn_head)
    return H


def hand(c, wr, way, side):
    """The bones of a hand, its fingers a little spread and curled."""
    out = way.cross(side).normalized()
    for i in range(6):
        c.ball(wr + way * (0.012 + 0.014 * (i // 3)) + side * (0.013 * (i % 3 - 1)), 0.0085, "bone")
    for k in range(5):
        if k == 4:
            a, d = wr + way * 0.02 + side * 0.022, (way * 0.7 + side * 0.75).normalized()
            parts = (0.04, 0.03, 0.024)
        else:
            a, d = wr + way * 0.034 + side * (0.014 * (k - 1.5)), (way + side * (0.16 * (k - 1.5))).normalized()
            parts = (0.062, 0.04 - 0.004 * abs(k - 1), 0.026, 0.02)
        for j, long in enumerate(parts):
            b = a + d * long
            c.limb(a, b, 0.0062 - 0.0009 * j, 0.0056 - 0.0009 * j, "bone")
            c.ball(b, 0.0068 - 0.0009 * j, "bone")
            a, d = b, (d - out * (0.12 + 0.1 * j)).normalized()
