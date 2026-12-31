"""The people of the end films given joints, so that they walk, salute, kneel and haul (end_shore.py, end_palace.py).

Tripo's own rigging fails on these meshes, and Blender's weights leave holes in a mesh of so many loose pieces, so both
are done here, in numpy alone: JOINTS are read off square views of each model (he stands on z 0 facing +x, his left hand to
+y, 1 high), each point of him belongs to the bone nearest along his skin, and that is let run out over the seams. The
skirts of a coat hang from the hips and follow the thighs only so far (SKIRT). A pose is turns of the bones, in degrees:

  hips, spine, chest, neck, head   (forward, to his right, to his left about the height)
  arm, fore, hand, thigh, shin, foot  + ".L" or ".R":  (forward, out from the body, about its own length)

forward is always towards the front of him, so a knee bends by a negative turn of the shin and an elbow by a positive one.
Person is him in Blender: shape() a mesh in a pose, for the many who stand alike, Actor one who moves.
"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TRUNK = ("hips", "spine", "chest", "neck", "head")
LIMBS = {"arm": "chest", "fore": "arm", "hand": "fore", "thigh": "hips", "shin": "thigh", "foot": "shin"}
# The joints (x, y, z) of the trunk and of the left side, how thick each bone is, and where the coat hangs: its hem and waist, how
# far it follows the thighs at the hem, and how thick the legs in it are.
JOINTS = {
    "guard": dict(hips=(-0.01, 0, 0.51), spine=(-0.005, 0, 0.60), chest=(-0.005, 0, 0.70), neck=(-0.012, 0, 0.845), head=(0.0, 0, 0.878), top=(0.0, 0, 1.0),
                  arm=(-0.015, 0.112, 0.800), fore=(-0.012, 0.205, 0.692), hand=(0.004, 0.292, 0.588), hand_end=(0.02, 0.342, 0.510),
                  thigh=(-0.004, 0.060, 0.505), shin=(0.0, 0.108, 0.285), foot=(-0.02, 0.136, 0.055), foot_end=(0.075, 0.155, 0.012)),
    "king": dict(hips=(-0.01, 0, 0.52), spine=(-0.005, 0, 0.61), chest=(-0.008, 0, 0.70), neck=(-0.012, 0, 0.862), head=(0.004, 0, 0.888), top=(0.0, 0, 1.0),
                 arm=(-0.022, 0.108, 0.795), fore=(-0.012, 0.192, 0.678), hand=(0.014, 0.268, 0.568), hand_end=(0.034, 0.306, 0.490),
                 thigh=(0.0, 0.055, 0.505), shin=(0.0, 0.090, 0.285), foot=(-0.025, 0.110, 0.055), foot_end=(0.075, 0.128, 0.012)),
    "prince": dict(hips=(0.015, 0, 0.50), spine=(0.02, 0, 0.60), chest=(0.02, 0, 0.70), neck=(0.035, 0, 0.828), head=(0.052, 0, 0.858), top=(0.02, 0, 1.0),
                   arm=(0.015, 0.128, 0.775), fore=(0.035, 0.215, 0.662), hand=(0.070, 0.296, 0.568), hand_end=(0.102, 0.352, 0.478),
                   thigh=(0.030, 0.058, 0.480), shin=(0.032, 0.095, 0.270), foot=(0.012, 0.122, 0.055), foot_end=(0.112, 0.140, 0.014)),
    "sailor": dict(hips=(-0.005, 0, 0.53), spine=(0.0, 0, 0.62), chest=(-0.005, 0, 0.71), neck=(-0.022, 0, 0.848), head=(-0.004, 0, 0.880), top=(0.0, 0, 1.0),
                   arm=(-0.022, 0.108, 0.800), fore=(-0.022, 0.168, 0.665), hand=(0.008, 0.238, 0.556), hand_end=(0.025, 0.272, 0.468),
                   thigh=(0.0, 0.055, 0.515), shin=(0.0, 0.080, 0.285), foot=(-0.022, 0.103, 0.055), foot_end=(0.082, 0.128, 0.012)),
    # Those of the intro.
    "young": dict(hips=(0.006, 0, 0.50), spine=(0.015, 0, 0.60), chest=(-0.002, 0, 0.70), neck=(-0.021, 0, 0.842), head=(-0.012, 0, 0.875), top=(0.006, 0, 1.0),
                  arm=(-0.018, 0.100, 0.785), fore=(-0.021, 0.200, 0.673), hand=(0.007, 0.280, 0.586), hand_end=(0.033, 0.335, 0.515),
                  thigh=(0.004, 0.055, 0.500), shin=(-0.022, 0.088, 0.285), foot=(-0.038, 0.114, 0.050), foot_end=(0.070, 0.140, 0.012)),
    "bald": dict(hips=(0.005, 0, 0.50), spine=(0.017, 0, 0.60), chest=(-0.002, 0, 0.70), neck=(-0.022, 0, 0.848), head=(0.0, 0, 0.878), top=(0.001, 0, 1.0),
                 arm=(-0.028, 0.105, 0.800), fore=(-0.014, 0.205, 0.714), hand=(0.032, 0.292, 0.648), hand_end=(0.070, 0.345, 0.580),
                 thigh=(0.005, 0.060, 0.500), shin=(-0.024, 0.106, 0.285), foot=(-0.034, 0.126, 0.050), foot_end=(0.070, 0.155, 0.012)),
    "kerchief": dict(hips=(0.003, 0, 0.50), spine=(0.019, 0, 0.60), chest=(0.002, 0, 0.70), neck=(-0.016, 0, 0.845), head=(-0.009, 0, 0.878), top=(0.010, 0, 1.0),
                     arm=(-0.028, 0.100, 0.800), fore=(-0.017, 0.200, 0.684), hand=(0.030, 0.290, 0.598), hand_end=(0.065, 0.340, 0.535),
                     thigh=(0.003, 0.058, 0.500), shin=(-0.010, 0.089, 0.285), foot=(-0.030, 0.120, 0.050), foot_end=(0.070, 0.145, 0.012)),
    "skeleton": dict(hips=(-0.011, 0, 0.50), spine=(-0.036, 0, 0.60), chest=(-0.012, 0, 0.70), neck=(-0.020, 0, 0.850), head=(0.005, 0, 0.885), top=(0.006, 0, 1.0),
                     arm=(-0.030, 0.105, 0.822), fore=(-0.034, 0.212, 0.692), hand=(-0.013, 0.302, 0.562), hand_end=(-0.020, 0.365, 0.475),
                     thigh=(0.0, 0.080, 0.490), shin=(0.010, 0.082, 0.285), foot=(-0.015, 0.092, 0.050), foot_end=(0.110, 0.100, 0.010)),
}
INTRO = ("young", "bald", "kerchief", "skeleton")
THICK = dict(hips=0.075, spine=0.075, chest=0.085, neck=0.034, head=0.055, arm=0.036, fore=0.032, hand=0.026, thigh=0.048, shin=0.040, foot=0.030)
SKIRT = {"guard": (0.39, 0.60, 0.62, 0.030), "king": (0.355, 0.60, 0.55, 0.046), "prince": (0.37, 0.58, 0.55, 0.055)}


def turning(axis, degrees):
    a = np.asarray(axis, float) / (np.linalg.norm(axis) + 1e-12)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + s * k + (1 - c) * (k @ k)


class Rig:
    """v: his points, 1 high as in JOINTS; edges: pairs of them."""

    def __init__(self, name, v, edges):
        self.v, self.name = np.asarray(v, float), name
        j = {k: np.array(p, float) for k, p in JOINTS[name].items()}
        self.joint, self.end, self.parent = {}, {}, {}
        for k, b in enumerate(TRUNK):
            self.joint[b], self.end[b], self.parent[b] = j[b], j[(TRUNK + ("top",))[k + 1]], TRUNK[k - 1] if k else None
        for b, up in LIMBS.items():
            tip = {"arm": "fore", "fore": "hand", "hand": "hand_end", "thigh": "shin", "shin": "foot", "foot": "foot_end"}[b]
            for side, s in (("L", 1), ("R", -1)):
                m = np.array([1, s, 1])
                self.joint["%s.%s" % (b, side)], self.end["%s.%s" % (b, side)] = j[b] * m, j[tip] * m
                self.parent["%s.%s" % (b, side)] = up if up in TRUNK else "%s.%s" % (up, side)
        self.bones = list(self.joint)
        self.weigh(np.asarray(edges))
        self.turned = {b: np.eye(4) for b in self.bones}

    def weigh(self, edges):
        v, n = self.v, len(self.v)
        far = np.empty((n, len(self.bones)))
        for k, b in enumerate(self.bones):
            a, d = self.joint[b], self.end[b] - self.joint[b]
            t = np.clip((v - a) @ d / (d @ d), 0, 1)
            far[:, k] = np.linalg.norm(v - a - t[:, None] * d, axis=1) - THICK[b.split(".")[0]]
            if "." in b:                               # what is his left is never moved by his right
                far[:, k] += 4 * np.maximum(0, (-1 if b.endswith("L") else 1) * v[:, 1] - 0.012)
        a, b = np.concatenate([edges[:, 0], edges[:, 1]]), np.concatenate([edges[:, 1], edges[:, 0]])
        own = far.argmin(1)
        # A patch no way joined to the bone it lies nearest is its neighbours': only what hangs together from the bone's own
        # nearest points on is kept, and what is left over is taken from round about.
        kept = np.zeros(n, bool)
        for k in range(len(self.bones)):
            mine = own == k
            if mine.any():
                kept |= mine & (far[:, k] < max(0.012, np.quantile(far[mine, k], 0.6)))
        for _ in range(400):
            grow = kept[a] & ~kept[b] & (own[a] == own[b])
            if not grow.any():
                break
            kept[b[grow]] = True
        for _ in range(400):
            take = kept[a] & ~kept[b]
            if not take.any():
                break
            own[b[take]] = own[a[take]]
            kept[b[take]] = True
        w = np.zeros((n, len(self.bones)))
        w[np.arange(n), own] = 1.0
        count = np.bincount(b, minlength=n)[:, None] + 1e-9
        long = np.linalg.norm(v[a] - v[b], axis=1).mean()
        for _ in range(int(np.clip((0.034 / long) ** 2, 8, 90))):
            near = np.stack([np.bincount(b, w[a, k], n) for k in range(w.shape[1])], 1) / count
            w = 0.4 * w + 0.6 * near
        if self.name in SKIRT:
            hem, waist, most, leg = SKIRT[self.name]
            hip, knee = self.joint["thigh.L"], self.joint["shin.L"]
            t = np.clip((hip[2] - v[:, 2]) / (hip[2] - knee[2]), 0, 1)
            axis = np.hypot(v[:, 0] - (hip[0] + (knee[0] - hip[0]) * t), np.abs(v[:, 1]) - (hip[1] + (knee[1] - hip[1]) * t))
            arms = w[:, [k for k, b_ in enumerate(self.bones) if b_[:3] in ("arm", "for", "han")]].sum(1)
            cloth = (v[:, 2] > hem - 0.02) & (v[:, 2] < waist) & (axis > leg) & (arms < 0.5)
            share = np.where(cloth, 1.0, 0.0)
            for _ in range(6):
                share = 0.4 * share + 0.6 * np.bincount(b, share[a], n) / count[:, 0]
            k = most * np.clip((waist - v[:, 2]) / (waist - hem), 0, 1) ** 1.2
            left = np.clip(v[:, 1] / 0.09 + 0.5, 0, 1)
            q = np.zeros_like(w)
            q[:, self.bones.index("hips")] = 1 - k
            q[:, self.bones.index("thigh.L")] = k * left
            q[:, self.bones.index("thigh.R")] = k * (1 - left)
            w = w * (1 - share[:, None]) + q * share[:, None]
        self.w = w / w.sum(1, keepdims=True)

    def pose(self, turns, ground=True):
        """His points with the bones turned; on the ground, his lowest point is at z 0."""
        for b in self.bones:
            t = turns.get(b, (0, 0, 0))
            if np.shape(t) == (3, 3):                  # from reaching()
                m = np.eye(4)
                m[:3, :3], m[:3, 3] = t, self.joint[b] - np.asarray(t) @ self.joint[b]
                self.turned[b] = self.turned[self.parent[b]] @ m
                continue
            t = tuple(t) + (0,) * (3 - len(t)) if np.ndim(t) else (t, 0, 0)
            if "." in b:
                s = 1 if b.endswith("L") else -1
                d = self.end[b] - self.joint[b]
                d = d / np.linalg.norm(d)
                r = turning((1, 0, 0), s * t[1]) @ turning(d, s * t[2])
                r = turning(np.cross(r @ d, (1, 0, 0)), t[0]) @ r if b[:4] != "foot" else turning((0, 1, 0), -t[0]) @ r
            else:
                r = turning((0, 0, 1), t[2]) @ turning((1, 0, 0), t[1]) @ turning((0, 1, 0), t[0])
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = r, self.joint[b] - r @ self.joint[b]
            self.turned[b] = self.turned[self.parent[b]] @ m if self.parent[b] else m
        out = np.zeros_like(self.v)
        for k, b in enumerate(self.bones):
            m, use = self.turned[b], self.w[:, k] > 1e-4
            out[use] += (self.v[use] @ m[:3, :3].T + m[:3, 3]) * self.w[use, k][:, None]
        self.up = -out[:, 2].min() if ground else 0.0
        out[:, 2] += self.up
        return out

    def reaching(self, turns, side, hand, elbow):
        """The pose with that hand's wrist at a point of the body (1 high, as he stands in JOINTS), the elbow towards `elbow`."""
        self.pose({b: t for b, t in turns.items() if b in TRUNK}, False)
        up = self.turned["chest"]
        a, b, c = (self.joint["%s.%s" % (k, side)] for k in ("arm", "fore", "hand"))
        one, two = np.linalg.norm(b - a), np.linalg.norm(c - b)
        s = up[:3, :3] @ a + up[:3, 3]
        way = np.asarray(hand, float) - s
        far = min(np.linalg.norm(way), (one + two) * 0.999)
        way = way / np.linalg.norm(way)
        along = (one * one - two * two + far * far) / (2 * far)
        out = np.asarray(elbow, float) - s
        out = out - way * (out @ way)
        out = out / np.linalg.norm(out)
        e = s + way * along + out * math.sqrt(max(0.0, one * one - along * along))
        frame = lambda d, n: np.stack([d, n, np.cross(d, n)], 1)  # noqa: E731
        unit = lambda q: q / np.linalg.norm(q)  # noqa: E731
        d1, d2 = unit(e - s), unit(s + way * far - e)
        n = unit(np.cross(d1, d2))
        r1 = frame(d1, n) @ frame(unit(b - a), unit(np.cross(b - a, (1, 0, 0)))).T
        r2 = frame(d2, n) @ frame(unit(c - b), unit(np.cross(c - b, (1, 0, 0)))).T
        out = dict(turns)
        out["arm." + side], out["fore." + side] = up[:3, :3].T @ r1, r1.T @ r2
        return out

    def where(self, bone):
        """How the bone has moved in the last pose, 4 x 4, him still 1 high."""
        m = self.turned[bone].copy()
        m[2, 3] += self.up
        return m


# --- What they do ------------------------------------------------------------------------------------------

def merged(*poses):
    """Poses laid over each other: a bone's turns are added."""
    out = {}
    for p in poses:
        for b, t in p.items():
            t = np.array(tuple(t) + (0,) * (3 - len(t)) if np.ndim(t) else (t, 0, 0), float)
            out[b] = out.get(b, 0) + t
    return {b: tuple(t) for b, t in out.items()}


def between(a, b, k):
    k = min(1.0, max(0.0, k))
    k = k * k * (3 - 2 * k)
    keys = set(a) | set(b)
    full = lambda p, q: np.array(tuple(p.get(q, (0, 0, 0))) if np.ndim(p.get(q, 0)) else (p.get(q, 0), 0, 0), float)  # noqa: E731
    return {q: tuple(full(a, q) * (1 - k) + full(b, q) * k) for q in keys}


def hanging(out=33.0, bend=10.0):
    """The arms let down at his sides, the legs drawn together."""
    p = {}
    for s in "LR":
        p.update({"arm." + s: (2, -out, 0), "fore." + s: (bend, -4, 0), "hand." + s: (0, 4, 0), "thigh." + s: (0, -8, 0), "shin." + s: (0, 1, 0), "foot." + s: (0, 5, 0)})
    return p


def walk(phase, stride=24.0, arms=20.0, out=33.0, lean=2.0):
    """A step of a man walking: phase goes once round for two steps, the left foot forward at 0.25. How far he comes in a
    round is reach()."""
    p = hanging(out)
    a = math.tau * phase
    for s, k in (("L", 0.0), ("R", math.pi)):
        swing = math.sin(a + k)
        thigh = 4 + stride * swing
        bend = 5 + 1.95 * stride * max(0.0, math.cos(a + k + 0.42)) ** 1.6 + 6 * max(0.0, -math.cos(a + k)) ** 2
        flat = max(0.0, -math.cos(a + k))                        # how far he stands on it
        heel = 18 * max(0.0, -swing) ** 2 * (1 if math.cos(a + k) < 0.5 else 0.6)
        foot = -(thigh - bend) * (0.55 + 0.45 * flat) - heel + 9 * max(0.0, swing) ** 3
        p["thigh." + s], p["shin." + s], p["foot." + s] = (thigh, -8, 0), (-bend, 1, 0), (foot, 5, 0)
        p["arm." + s] = (2 - arms * swing, -out, 0)
        p["fore." + s] = (12 + 0.5 * arms * max(0.0, -swing), -4, 0)
    p["hips"] = (0, 1.5 * math.cos(a), -5 * math.sin(a))
    p["spine"] = (lean, -1.5 * math.cos(a), 6 * math.sin(a))
    p["chest"] = (0, 0, 3 * math.sin(a))
    p["head"] = (-lean * 0.5, 0, -4 * math.sin(a))
    return p


def reach(tall, stride=24.0):
    """How far a round of walk() takes one so tall."""
    return 4 * 0.47 * tall * math.sin(math.radians(stride * 0.94))


# --- In Blender --------------------------------------------------------------------------------------------

class Person:
    """One of the models, `tall` metres, at the origin and looking along +x."""

    def __init__(self, name, tall, dye=None, rough=0.75, kind=None):
        import bmesh
        import bpy
        import missions_quay as MQ
        import missions_scenes as M
        self.name, self.tall, self.kind = name, tall, kind or name
        old = MQ.MODELS
        MQ.MODELS = "tools/comfyui/films_ny/models/%s_%%s.glb" % ("intro" if name in INTRO else "end")
        try:
            objs = MQ.figure(name, 1.0, (0, 0, 0), 0.0, dye, False, rough)
        finally:
            MQ.MODELS = old
        o = M.joined(objs, name) if len(objs) > 1 else objs[0]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(o.data)
        bm.free()
        if "custom_normal" in o.data.attributes:
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        o.data.shade_smooth()
        self.mesh = o.data
        bpy.data.objects.remove(o)
        n = len(self.mesh.vertices)
        v = np.empty(n * 3, np.float32)
        self.mesh.vertices.foreach_get("co", v)
        # A dye asks how high on him a point is: that is where it is as he stands here, wherever he goes and however he bends.
        self.mesh.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v)
        for m in self.mesh.materials:
            t = m.node_tree
            # (ship_kit has a dye ask the object instead; the end films' dyes were chosen by eye with that as it is.)
            for q in [k for k in t.nodes if k.type == "NEW_GEOMETRY" or (k.type == "TEX_COORD" and name in INTRO)]:
                rest = t.nodes.new("ShaderNodeAttribute")
                rest.attribute_name = "rest"
                for k in list(q.outputs["Position" if q.type == "NEW_GEOMETRY" else "Object"].links):
                    t.links.new(rest.outputs["Vector"], k.to_socket)
        e = np.empty(len(self.mesh.edges) * 2, np.int32)
        self.mesh.edges.foreach_get("vertices", e)
        self.rig = Rig(name, v.reshape(-1, 3), e.reshape(-1, 2))

    def shape(self, turns, ground=True):
        me = self.mesh.copy()
        self.into(me, turns, ground)
        return me

    def into(self, me, turns, ground=True):
        me.vertices.foreach_set("co", (self.rig.pose(turns, ground) * self.tall).astype(np.float32).ravel())
        me.update()

    def standing(self, me, at, yaw, scale=1.0):
        """One more who stands as the mesh does, looking along yaw (degrees)."""
        import bpy
        o = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler, o.scale = at, (0, 0, math.radians(yaw)), (scale,) * 3
        return o


class Actor:
    """One who moves: set() him to a pose, a place and the way he looks. What he wears or holds, wear(), follows a bone."""

    def __init__(self, person):
        self.person = person
        self.o = person.standing(person.mesh.copy(), (0, 0, 0), 0)
        self.worn = []

    def wear(self, thing, bone, rest):
        """thing is made at the origin; rest puts it on him as he stands in JOINTS, 1 high."""
        self.worn.append((thing, bone, rest))

    def set(self, turns, at, yaw, ground=True):
        from mathutils import Matrix
        self.person.into(self.o.data, turns, ground)
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        self.o.matrix_world = m
        for thing, bone, rest in self.worn:
            thing.matrix_world = m @ Matrix.Scale(self.person.tall, 4) @ Matrix(self.person.rig.where(bone).tolist()) @ rest


def kerchief(person_tall=1.0, red=(190, 36, 44)):
    """A sailor's kerchief, knotted behind, for the head of the striped sailor 1 high (wear it on "head" with no more ado)."""
    import missions_scenes as M
    import picture_surfaces as Q
    m = Q.simple(red, 0.8, 0.2, "m_kerchief_%d" % red[0], 0.3, 40, 0.6)
    v, f, n, k = [], [], 28, 9
    for i in range(k + 1):
        t = i / k
        for j in range(n):
            a = math.tau * j / n
            ruck = 1 + 0.012 * math.sin(7 * a + 3 * t)
            low = 0.945 - 0.020 * math.cos(a) * -1 - 0.012 * math.cos(a) ** 2
            r = math.cos(math.pi / 2 * t) ** 0.62
            v.append((-0.001 + 0.0585 * r * math.cos(a) * ruck, 0.0465 * r * math.sin(a) * ruck, low + (1.007 - low) * math.sin(math.pi / 2 * t) ** 0.9))
    for i in range(k):
        for j in range(n):
            f.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    cap = M.put(v, f, m, "kerchief", True)
    tails = []
    for s in (-1, 1):
        tails.append(M.put([(-0.055, 0.004 * s, 0.935), (-0.058, 0.012 * s, 0.925), (-0.078, 0.026 * s, 0.885), (-0.072, 0.010 * s, 0.880), (-0.066, 0.002 * s, 0.905)], [(0, 1, 2, 3, 4)], m, "tail"))
    return M.joined([cap] + tails, "kerchief")
