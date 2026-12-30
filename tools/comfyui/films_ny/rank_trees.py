"""Trees, bushes and grass for the promotion films' places (rank_sets.py), grown in code.

A tree is grown towards the light: its crown is filled with points in clumps, and from the trunk's fork every shoot takes a
step towards the points nearest it, until it has reached them (space colonization). A branch is as thick as all that it
carries, so the limbs come out gnarled and divided as a real tree's. The leaves sit on the thin shoots, each its own mesh.
"""
import math

import bpy
import numpy as np

import picture_surfaces as Q
import town_surfaces as S


def grown(rng, high, fork, crown, clumps=34, points=1500, step=0.1, near=0.9, kill=0.2, lean=(0.0, 0.0), low=-0.55, starts=None):
    """The shoots of a tree `high` from its foot to its top: where each is and which it comes out of. crown is the three
    half axes of the crown, fork the height the trunk divides at, low how far down the crown reaches (-1 its whole foot)."""
    rx, ry, rz = crown
    middle = np.array([lean[0], lean[1], high - rz])
    seeds = []
    while len(seeds) < clumps:
        p = rng.uniform(-1, 1, 3)
        if 0.25 < np.linalg.norm(p) < 0.92 and p[2] > low:
            seeds.append(p)
    seeds = np.array(seeds)
    cloud = seeds[rng.integers(0, clumps, points)] + rng.normal(0, 0.17, (points, 3))
    cloud = cloud[(np.linalg.norm(cloud, axis=1) < 1.05)] * np.array([rx, ry, rz]) + middle
    if starts is None:
        n = max(3, int(fork / step))
        k = np.linspace(0, 1, n + 1)
        bend = rng.uniform(-0.06, 0.06, 2) * high * 0.4
        trunk = np.stack([bend[0] * np.sin(k * 3) + lean[0] * 0.2 * k, bend[1] * np.sin(k * 2.4) + lean[1] * 0.2 * k, fork * k], 1)
        at, up = [tuple(p) for p in trunk], [-1] + list(range(n))
    else:
        at, up = [], []
        for foot, top in starts:
            foot, top = np.array(foot, float), np.array(top, float)
            n = max(2, int(np.linalg.norm(top - foot) / step))
            for i in range(n + 1):
                up.append(-1 if i == 0 else len(at) - 1)
                at.append(tuple(foot + (top - foot) * i / n))
    at = np.array(at, float)
    up = list(up)
    best, who = np.full(len(cloud), 1e9), np.zeros(len(cloud), int)

    def seen(first):
        fresh = at[first:]
        if len(fresh):
            d = np.linalg.norm(cloud[:, None] - fresh[None], axis=2)
            i = d.argmin(1)
            m = d[np.arange(len(cloud)), i]
            nearer = m < best
            best[nearer], who[nearer] = m[nearer], i[nearer] + first
    seen(0)
    alive = np.ones(len(cloud), bool)
    for _ in range(260):
        alive &= best > kill
        pull = alive & (best < near)
        if not pull.any():
            pull = alive & (best <= best[alive].min() + 1e-6) if alive.any() else alive
            if not pull.any():
                break
        way = cloud[pull] - at[who[pull]]
        way /= np.linalg.norm(way, axis=1)[:, None] + 1e-9
        total = np.zeros((len(at), 3))
        np.add.at(total, who[pull], way)
        grow = np.unique(who[pull])
        d = total[grow]
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        d += rng.normal(0, 0.22, d.shape)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        first = len(at)
        at = np.vstack([at, at[grow] + d * step])
        up += [int(g) for g in grow]
        seen(first)
        if len(at) > 16000:
            break
    return at, np.array(up)


def thick(up, tip, foot, power=2.9):
    """Every shoot's half thickness: all it carries, the trunk's foot being `foot`."""
    n = len(up)
    r = np.zeros(n)
    kids = np.zeros(n, int)
    for i in range(n - 1, -1, -1):
        r[i] = r[i] if kids[i] else 1.0
        if up[i] >= 0:
            r[up[i]] += r[i]
            kids[up[i]] += 1
    r = r ** (1 / power)
    k = (r - 1) / max(1e-6, r.max() - 1)
    return tip + (foot - tip) * k ** 1.15


def wood(at, up, r, sides=7, flare=0.5):
    """The branches' mesh: a tube along every run of shoots, the thickest shoot going on as the same branch."""
    n = len(at)
    heir = np.full(n, -1)
    for i in range(n):
        p = up[i]
        if p >= 0 and (heir[p] < 0 or r[i] > r[heir[p]]):
            heir[p] = i
    verts, faces, side = [], [], []
    ring = np.linspace(0, math.tau, sides, endpoint=False)
    for i in range(n):
        if up[i] >= 0 and heir[up[i]] == i:
            continue
        run = [i] if up[i] < 0 else [up[i], i]
        while heir[run[-1]] >= 0:
            run.append(heir[run[-1]])
        p = at[run].copy()
        rad = r[run].copy()
        if up[i] >= 0:
            rad[0] = r[i] * 1.15
        elif flare:
            h = p[:, 2] - p[0, 2]
            rad *= 1 + flare * np.exp(-h / (2.2 * rad[0]))
        for _ in range(2):
            p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
        way = np.gradient(p, axis=0) if len(p) > 1 else np.array([[0, 0, 1.0]])
        way /= np.linalg.norm(way, axis=1)[:, None] + 1e-9
        u = np.cross(way[0], [0.31, 0.95, 0.05])
        long = 0.0
        many = sides if rad.max() < 0.05 else sides * 2
        turn = ring if many == sides else np.linspace(0, math.tau, many, endpoint=False)
        base = len(verts)
        for j in range(len(p)):
            u = u - way[j] * (u @ way[j])
            u /= np.linalg.norm(u) + 1e-9
            v = np.cross(way[j], u)
            long += np.linalg.norm(p[j] - p[j - 1]) if j else 0
            rr = rad[j] * (1 + (0.09 * np.sin(turn * 3 + long * 2) + 0.06 * np.sin(turn * 5 - long * 5) if rad[j] > 0.04 else 0))
            q = p[j] + (np.cos(turn) * rr)[:, None] * u + (np.sin(turn) * rr)[:, None] * v
            verts.extend(q)
            side.extend([(a / math.tau * 1.0, long, rad[j]) for a in turn])
        for j in range(len(p) - 1):
            for s in range(many):
                a, b = base + j * many + s, base + j * many + (s + 1) % many
                faces.append((a, b, b + many, a + many))
    return np.array(verts), faces, np.array(side)


OVAL = (((0, 0, 0), (0.30, 0.38, 0.07), (0.20, 0.74, 0.03), (0, 1, -0.06), (-0.20, 0.74, 0.03), (-0.30, 0.38, 0.07), (0, 0.5, -0.02)),
        ((0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)))
# A leaf with five points, as a maple's or a vine's.
LOBED = (((0, 0, 0), (0.42, 0.02, 0.05), (0.26, 0.26, 0.04), (0.58, 0.5, 0.0), (0.22, 0.56, 0.03), (0, 1.05, -0.08), (-0.22, 0.56, 0.03), (-0.58, 0.5, 0.0), (-0.26, 0.26, 0.04),
          (-0.42, 0.02, 0.05), (0, 0.32, -0.01)), tuple((k, (k + 1) % 10, 10) for k in range(10)))


def leafage(rng, at, size, shape=OVAL, up=0.55, spread=0.6):
    """A leaf at every point: its place, a frame that mostly faces the sky, its own size and shade."""
    pts, tris = np.array(shape[0], float), np.array(shape[1])
    n = len(at)
    face = rng.normal(0, 1, (n, 3)) * (1 - up) + np.array([0, 0, 1.0]) * up * 1.6
    face /= np.linalg.norm(face, axis=1)[:, None]
    along = rng.normal(0, 1, (n, 3)) + np.array([0, 0, -0.35])
    along -= face * (along * face).sum(1)[:, None]
    along /= np.linalg.norm(along, axis=1)[:, None]
    across = np.cross(along, face)
    s = size * rng.uniform(0.65, 1.25, n)[:, None, None]
    v = at[:, None] + s * (pts[None, :, 0, None] * across[:, None] + pts[None, :, 1, None] * along[:, None] + pts[None, :, 2, None] * face[:, None])
    f = (tris[None] + (np.arange(n) * len(pts))[:, None, None]).reshape(-1, 3)
    tone = np.repeat(rng.random(n), len(pts))
    rib = np.tile(np.abs(pts[:, 0]) * 2, n)
    return v.reshape(-1, 3), f, tone, rib


def mesh(name, verts, faces, material, marks=None, smooth=False):
    """A mesh out of arrays; faces all of one size."""
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces, np.int32)
    k = faces.shape[1]
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", np.asarray(verts, np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    for key, values in (marks or {}).items():
        values = np.asarray(values, np.float32)
        a = me.attributes.new(key, "FLOAT_VECTOR" if values.ndim == 2 else "FLOAT", "POINT")
        a.data.foreach_set("vector" if values.ndim == 2 else "value", values.ravel())
    me.update(calc_edges=True)
    if smooth:
        me.shade_smooth()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def bark(colour=(96, 74, 52), name="m_bark", rough=1.0):
    def make(name):
        n = S.Net(name, 0.92, 0.1)
        a, z, r = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
        pos = n.where()
        q = n.math("MULTIPLY", a, math.tau)
        thick_ = n.math("MAXIMUM", r, 0.03)
        at = n.node("CombineXYZ", n.math("MULTIPLY", n.math("SINE", q), thick_), n.math("MULTIPLY", n.math("COSINE", q), thick_), n.math("MULTIPLY", z, 0.16)).outputs[0]
        ridge = n.noise(at, 34.0, 6, 0.65)
        crack = n.math("ABSOLUTE", n.math("SUBTRACT", ridge, 0.5))
        c = n.times(S.lin(*colour), n.span(crack, 0.0, 0.14, 0.42, 1.25))
        c = n.times(c, n.span(n.noise(pos, 3.0, 4, 0.6), 0.3, 0.7, 0.7, 1.25))
        n.bump(n.math("MULTIPLY", n.span(crack, 0.0, 0.16, 0.0, 1.0), rough), 0.9, 0.02)
        return n.done(c)
    return Q._once(name, make)


def leaf(dark=(24, 54, 14), light=(96, 140, 40), name="m_leaf", through=0.34, rough=0.5):
    """A leaf's green, each its own, light coming through it."""
    def make(name):
        n = S.Net(name, rough, 0.4)
        tone = n.node("Attribute", attribute_name="tone").outputs["Fac"]
        rib = n.node("Attribute", attribute_name="rib").outputs["Fac"]
        c = n.mix(n.span(tone, 0.0, 1.0, 0.0, 1.0), S.lin(*dark), S.lin(*light))
        c = n.times(c, n.span(rib, 0.0, 0.3, 1.18, 0.94))
        m = n.done(c)
        clear = n.t.nodes.new("ShaderNodeBsdfTranslucent")
        n.t.links.new(n.b.inputs["Base Color"].links[0].from_socket, clear.inputs["Color"])
        both = n.t.nodes.new("ShaderNodeMixShader")
        both.inputs[0].default_value = through
        n.t.links.new(n.b.outputs[0], both.inputs[1])
        n.t.links.new(clear.outputs[0], both.inputs[2])
        out = next(x for x in n.t.nodes if x.type == "OUTPUT_MATERIAL")
        n.t.links.new(both.outputs[0], out.inputs["Surface"])
        return m
    return Q._once(name, make)


def tree(at, high, fork, crown, foot, seed, leaves=5, size=0.09, green=None, barked=None, clumps=34, points=1500, step=None, lean=(0.0, 0.0), shape=OVAL, low=-0.55, starts=None, thin=0.35, spread=0.09, tip=0.0045,
         near=None, kill=None):
    """A tree standing on `at`. leaves is how many sit on every thin shoot, size a leaf's length, thin the share of the
    shoots (the thinnest) that carry them."""
    rng = np.random.default_rng(seed)
    step = step or max(crown) * 0.055
    p, up = grown(rng, high, fork, crown, clumps, points, step, near or max(crown) * 0.5, kill or step * 1.7, lean, low, starts)
    r = thick(up, tip, foot)
    v, f, side = wood(p, up, r)
    b = mesh("wood", v, f, barked or bark(), {"side": side}, True)
    kids = np.bincount(up[up >= 0], minlength=len(up))
    order = np.argsort(r + (kids > 0) * 1e-4)
    carry = order[:int(len(order) * (1 - thin))]
    where = np.repeat(p[carry], leaves, 0) + rng.normal(0, spread, (len(carry) * leaves, 3))
    v, f, tone, rib = leafage(rng, where, size, shape)
    g = mesh("leaves", v, f, green or leaf(), {"tone": tone, "rib": rib})
    for o in (b, g):
        o.location = at
    print("TREE", len(p), "shoots", len(where), "leaves")
    return b, g


def bush(at, radii, count, size, seed, green=None, rough=0.3, inner=(10, 20, 8)):
    """A clipped or a wild bush: leaves over a lumpy round, dark within."""
    rng = np.random.default_rng(seed)
    way = rng.normal(0, 1, (count, 3))
    way /= np.linalg.norm(way, axis=1)[:, None]
    way[:, 2] = np.abs(way[:, 2])
    lumps = rng.normal(0, 1, (26, 3))
    lumps /= np.linalg.norm(lumps, axis=1)[:, None]
    lumps[:, 2] = np.abs(lumps[:, 2])
    swell = lambda d: 1 + rough * (np.exp((d @ lumps.T - 1) * 14).max(1) - 0.45)  # noqa: E731
    r = swell(way) * (1 - np.abs(rng.normal(0, 0.09, count)))
    where = way * r[:, None] * np.array(radii)
    v, f, tone, rib = leafage(rng, where, size, up=0.4)
    g = mesh("bush", v, f, green or leaf(), {"tone": tone, "rib": rib})
    n = 24
    ball = [(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)) for b in np.linspace(0, math.pi / 2, 9) for a in np.linspace(0, math.tau, n, endpoint=False)]
    ball = np.array(ball)
    inside = ball * (swell(ball) * 0.88)[:, None] * np.array(radii)
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(8) for i in range(n)]
    d = mesh("bush_in", inside, faces, Q.simple(inner, 1.0, 0.0, "m_bush_in", 0.3))
    for o in (g, d):
        o.location = at
    return g


def grass(cam, rows, count, high, seed, ground, keep=None, dark=(22, 44, 12), light=(108, 142, 46), name="m_blade", far=60.0, width=None, drive=None):
    """Blades of grass on the ground the picture shows between two rows (0 to 1 from its top), as many near as far in the
    picture. ground(x, y) is its height, keep(x, y) whether it bears grass there; drive is how far the ground goes by under the
    camera, whose view is then filled all the way."""
    import missions_scenes as M
    rng = np.random.default_rng(seed)
    px, py = rng.uniform(-0.03, 1.03, count), rng.uniform(rows[0], rows[1], count)
    mat = np.array(cam.rotation_euler.to_matrix())
    k = cam.data.sensor_width / cam.data.lens
    d = np.stack([(px - 0.5) * k, (0.5 - py) * k * M.H / M.W, -np.ones(count)], 1) @ mat.T
    eye = np.array(cam.location)
    away = -eye[2] / np.minimum(d[:, 2], -1e-4)
    p = eye + d * away[:, None]
    ok = away < far
    if drive:
        p[:, :2] += np.outer(rng.random(count), drive)
    if keep is not None:
        ok &= keep(p[:, 0], p[:, 1])
    p, away = p[ok], away[ok]
    p[:, 2] = ground(p[:, 0], p[:, 1])
    n = len(p)
    pixel = away / (M.W / k * 2)              # a rendered pixel, on the ground there
    w = np.maximum(width or 0.0035, pixel * 1.1)
    h = high * rng.uniform(0.45, 1.2, n)
    a = rng.uniform(0, math.tau, n)
    side = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
    a = rng.uniform(0, math.tau, n)
    bend = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1) * (h * rng.uniform(0.1, 0.8, n))[:, None]
    up = np.array([0, 0, 1.0])
    v = np.stack([p - side * w[:, None] / 2, p + side * w[:, None] / 2, p + up * (h * 0.6)[:, None] + bend * 0.35 + side * w[:, None] * 0.36, p + up * (h * 0.6)[:, None] + bend * 0.35 - side * w[:, None] * 0.36,
                  p + up * h[:, None] + bend], 1).reshape(-1, 3)
    f = (np.array([(0, 1, 2), (0, 2, 3), (3, 2, 4)])[None] + (np.arange(n) * 5)[:, None, None]).reshape(-1, 3)
    patch = 0.5 + 0.5 * M.rumple(p[:, 0], p[:, 1], 1.7, seed + 5, 4)
    tone = np.repeat(np.clip(patch * 0.7 + rng.uniform(0, 0.45, n), 0, 1), 5)
    rib = np.tile([0.5, 0.5, 0.25, 0.25, 0.0], n)
    o = mesh("grass", v, f, leaf(dark, light, name, 0.3, 0.6), {"tone": tone, "rib": rib})
    print("GRASS", n)
    return o


def turf(name="m_turf", dark=(20, 40, 12), light=(84, 112, 38), earth=(84, 66, 42), bare=0.25):
    """The ground under the grass."""
    def make(name):
        n = S.Net(name, 0.97, 0.05)
        pos = n.where()
        c = n.mix(n.span(n.noise(pos, 0.6, 5, 0.65), 0.35, 0.65, 0.0, 1.0), S.lin(*dark), S.lin(*light))
        c = n.times(c, n.span(n.noise(pos, 22.0, 4, 0.7), 0.3, 0.7, 0.55, 1.35))
        c = n.mix(n.span(n.noise(pos, 1.1, 5, 0.7), 0.62, 0.72, 0.0, bare), c, S.lin(*earth))
        n.bump(n.noise(pos, 38.0, 4, 0.7), 0.8, 0.02)
        return n.done(c)
    return Q._once(name, make)
