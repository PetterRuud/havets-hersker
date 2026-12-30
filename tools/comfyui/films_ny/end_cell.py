"""EXTRO1's cell (end_films.py), read off the original's picture: an eye 0.97 m over the floor, 35 mm, the corner 5.4 m off, the
torch's wall running 34 degrees to the right of the way we look. A unit is a metre."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import missions_fire as FI
import missions_scenes as M
import picture_surfaces as Q
import rank_sets as R
import sail_ships as V
import town_surfaces as S
from rank_films import F

EYE, HORIZON = 0.97, 222.7
SAMPLES = {"cell": 220}
CORNER = (-0.0865, 5.38)
ROWS = (0.0, 0.437, 0.763, 1.108, 1.446, 1.743, 2.051, 2.363, 2.71, 3.05, 3.4)       # the courses, up from the floor
# The upright joints of each course as the original has them: columns of its picture, three to a pixel.
LEFT = ((205, 353, 560, 803), (205, 353, 803), (42, 392, 622, 780, 880), (5, 307, 547, 735, 893), (187, 460, 665, 835), (270, 548, 775, 893), (5, 230, 710, 870), (160, 610, 800), (230, 610, 860), (100, 480, 800))
RIGHT = ((1090, 1320, 1672), (1108, 1205, 1430, 1703, 1890), (1025, 1235, 1448, 1665, 1880), (1008, 1175, 1372, 1600, 1880), (948, 1105, 1293, 1505, 1760), (1013, 1154, 1375, 1610, 1830), (985, 1130, 1885), (1058, 1565, 1835), (1002, 1170, 1640, 1850), (1060, 1500, 1800))
LOOP = 27


def wall(f, columns, material, hole=None):
    """A wall of dressed blocks, each a little out of line, over a dark core. f is its Front, columns its joints; hole (s0, s1, z0)
    is left open from z0 up."""
    def along(px):                                  # where a column of the picture meets the wall
        t = (px / 3 - 320) / F
        return (f.foot.x - f.foot.y * t) / (f.way.y * t - f.way.x)
    rng = np.random.default_rng(5)
    parts = V.Parts()
    for k, (z0, z1) in enumerate(zip(ROWS, ROWS[1:])):
        s = sorted(along(px) for px in columns[k])
        s = [0.0] + [v for v in s if v > 0.12] + [s[-1] + 0.55 * i for i in range(1, 5)]
        for a, b in zip(s, s[1:]):
            spans = [(a, b)]
            if hole and z0 >= hole[2] - 0.02:
                spans = [(p, q) for p, q in ((a, min(b, hole[0])), (max(a, hole[1]), b)) if q - p > 0.03]
            for p, q in spans:
                o, g = rng.normal(0, 0.004), 0.0045
                corner = [f.at(u, o + d, z) for d in (0.0, -0.35) for u, z in ((p + g, z0 + g), (q - g, z0 + g), (q - g, z1 - g), (p + g, z1 - g))]
                tone = (rng.random(), rng.random(), rng.random())
                parts.add("stone", corner, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [tone] * 8)
    o = parts.done({"stone": material}, Matrix.Identity(4), {"stone": "own"})[0]
    o.data.shade_flat()
    b = o.modifiers.new("worn", "BEVEL")
    b.width, b.segments, b.limit_method = 0.009, 3, "ANGLE"
    core = Q.simple((26, 24, 22), 1.0, 0.0, "m_cellcore")
    for a, b, z0, z1 in ([(-0.6, 6, 0, 3.4)] if not hole else [(-0.6, hole[0], 0, 3.4), (hole[1], 6, 0, 3.4), (hole[0], hole[1], 0, hole[2])]):
        f.wall(a, b, z0, z1, core, -0.012, 0.3).visible_camera = True


def dressed():
    n = S.Net("m_cellstone", 0.88, 0.22)
    pos = n.where()
    own = n.node("SeparateXYZ", n.colour_of("own"))
    fine, coarse, stain = n.noise(pos, 42.0, 5, 0.75), n.noise(pos, 9.0, 5, 0.65), n.noise(pos, 1.1, 5, 0.6)
    pits = n.t.nodes.new("ShaderNodeTexVoronoi")
    n.put(pits.inputs["Vector"], pos)
    pits.inputs["Scale"].default_value = 60.0
    c = n.mix(own.outputs[1], S.lin(150, 140, 118), S.lin(128, 126, 116))
    c = n.times(c, n.span(own.outputs[0], 0, 1, 0.78, 1.1))
    c = n.times(n.times(c, n.span(fine, 0.3, 0.7, 0.66, 1.25)), n.span(coarse, 0.3, 0.7, 0.8, 1.14))
    c = n.times(c, n.span(stain, 0.3, 0.7, 0.72, 1.12))
    c = n.times(c, n.span(n.node("SeparateXYZ", pos).outputs[2], 0.0, 0.5, 0.62, 1.0))        # damp at the foot
    n.bump(n.math("ADD", n.math("ADD", n.math("MULTIPLY", fine, 0.5), n.math("MULTIPLY", coarse, 0.9)), n.math("MULTIPLY", n.span(pits.outputs["Distance"], 0.0, 0.35, 0.0, 1.0), 0.25)), 0.75, 0.012)
    return n.done(c)


def earth():
    """The floor: trodden earth and broken flags, wet in patches."""
    n = S.Net("m_cellfloor", 0.8, 0.4)
    pos = n.where()
    big, mid, fine = n.noise(pos, 1.5, 5, 0.6), n.noise(pos, 6.0, 6, 0.7), n.noise(pos, 30.0, 5, 0.7)
    wet = n.span(n.math("ADD", n.math("MULTIPLY", big, 0.75), n.math("MULTIPLY", mid, 0.25)), 0.44, 0.53, 1.0, 0.0)
    c = n.mix(n.span(mid, 0.35, 0.65, 0.0, 1.0), S.lin(74, 60, 44), S.lin(142, 122, 92))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.6, 1.3))
    c = n.mix(n.math("MULTIPLY", wet, 0.75), c, S.lin(34, 36, 34))
    n.put(n.b.inputs["Roughness"], n.span(wet, 0.0, 1.0, 0.9, 0.12))
    n.put(n.b.inputs["Specular IOR Level"], n.span(wet, 0.0, 1.0, 0.15, 0.6))
    n.bump(n.math("MULTIPLY", n.math("ADD", mid, n.math("MULTIPLY", fine, 0.6)), n.span(wet, 0.0, 1.0, 1.0, 0.12)), 0.9, 0.035)
    return n.done(c)


def chain(points, long, r, material, twist=0.0, sag=0.0):
    """Links from point to point, every other one turned a quarter."""
    pts = [Vector(p) for p in points]
    if sag:
        a, b = pts
        pts = [a.lerp(b, k / 24) - Vector((0, 0, sag * 4 * (k / 24) * (1 - k / 24))) for k in range(25)]
    t = V.Parts()
    wide = 0.36 * long
    ring = []
    for k in range(20):
        a = math.tau * k / 20
        ring.append(((wide - r) * math.cos(a), (long / 2 - wide) * (1 if math.sin(a) >= 0 else -1) + (wide - r) * math.sin(a)))
    ring.append(ring[0])
    step = long - 2.6 * r
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    n = max(1, int(lengths[-1] / step))
    for i in range(n):
        s = (i + 0.5) * step
        k = max(0, min(len(pts) - 2, int(np.searchsorted(lengths, s)) - 1))
        q = (s - lengths[k]) / max(1e-6, lengths[k + 1] - lengths[k])
        mid, way = pts[k].lerp(pts[k + 1], q), (pts[k + 1] - pts[k]).normalized()
        side = way.cross(Vector((0.31, 0.95, 0.05))).normalized()
        out = way.cross(side)
        turn = twist + (math.pi / 2 if i % 2 else 0.0) + 0.12 * math.sin(2.7 * i)
        u = side * math.cos(turn) + out * math.sin(turn)
        t.tube("iron", [mid + u * x + way * y for x, y in ring], r, 9)
    return t.done({"iron": material}, Matrix.Identity(4), {})


def bone(t, a, b, r, knob=1.8):
    a, b = Vector(a), Vector(b)
    line = [(0.0, 0.5), (0.02, knob * 0.9), (0.06, knob), (0.12, 1.15), (0.3, 0.88), (0.5, 0.82), (0.7, 0.88), (0.88, 1.2), (0.94, knob), (0.98, knob * 0.9), (1.0, 0.5)]
    side = (b - a).cross(Vector((0, 1, 0.2))).normalized()
    t.tube("bone", [a.lerp(b, k) + side * r * 0.7 * math.sin(math.pi * k) for k, _ in line], [r * w for _, w in line], 12)


def hanging_arm(cam, material):
    """The skeleton's arm in the shackle, its hand through the ring: the joints where the picture has them."""
    P = lambda px, py, d: R.on(cam, px, py, d)  # noqa: E731
    t = V.Parts()
    wrist, elbow, end = P(561, 214, 1.32), P(601, 309, 1.40), P(572, 462, 1.36)
    off = Vector((0.0125, 0, 0.003))
    bone(t, wrist - off, elbow - off * 0.8, 0.0062, 1.6)
    bone(t, wrist + off, elbow + off * 0.7, 0.0052, 1.7)
    bone(t, elbow + Vector((0, 0, -0.004)), end, 0.0118, 1.75)
    # The hand: eight little bones, then the palm's and the fingers', bent over the ring.
    for k in range(8):
        a = wrist + Vector((-0.016 + 0.011 * (k % 4), 0.004 * (k % 2), 0.006 + 0.011 * (k // 4)))
        t.tube("bone", [a - Vector((0, 0, 0.006)), a, a + Vector((0, 0, 0.006))], [0.004, 0.008, 0.004], 8)
    fingers = (((549, 196), (541, 178), (534, 160)), ((556, 194), (552, 172), (546, 157), (541, 160)), ((563, 193), (563, 172), (562, 158), (559, 163)), ((570, 196), (574, 178), (575, 166), (572, 171)))
    for j, line in enumerate(fingers):
        d = 1.31 - 0.004 * j
        pts = [wrist + Vector((-0.012 + 0.009 * j, 0, 0.024))] + [P(x, y, d - 0.018 * k) for k, (x, y) in enumerate(line)]
        for a, b in zip(pts, pts[1:]):
            bone(t, a, b, 0.0036, 1.6)
    pts = [wrist + Vector((-0.016, -0.004, 0.014)), P(545, 199, 1.29), P(532, 191, 1.27), P(521, 184, 1.26)]
    for a, b in zip(pts, pts[1:]):
        bone(t, a, b, 0.0040, 1.6)
    for a in fingers[:1]:
        pts = [P(541, 178, 1.3), P(537, 163, 1.28)]
        bone(t, pts[0], pts[1], 0.0034, 1.6)
    return t.done({"bone": material}, Matrix.Identity(4), {})


def ball(parts, p, r, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1.0, location=p, rotation=[math.radians(v) for v in rot])
    o = bpy.context.object
    o.scale = r if isinstance(r, tuple) else (r, r, r)
    parts.append(o)
    return o


def skull(at_, yaw, high, bone_):
    """Looks along yaw, `high` from the chin to the crown."""
    parts = []
    ball(parts, (-0.02, 0, 0.66), (0.42, 0.33, 0.34))
    ball(parts, (0.18, 0, 0.62), (0.2, 0.27, 0.26))
    ball(parts, (0.24, 0, 0.36), (0.13, 0.17, 0.17))
    for s in (-1, 1):
        ball(parts, (0.2, s * 0.2, 0.42), (0.11, 0.06, 0.06))
        ball(parts, (0.12, s * 0.2, 0.24), (0.06, 0.045, 0.15), (0, -20, 0))
    ball(parts, (0.24, 0, 0.1), (0.1, 0.15, 0.075))
    ball(parts, (0.17, 0, 0.12), (0.12, 0.18, 0.05))
    o = M.joined(parts, "skull")
    o.data.materials.clear()
    o.data.materials.append(bone_)
    r = o.modifiers.new("one", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", 0.02, True
    k = o.modifiers.new("soft", "SMOOTH")
    k.iterations, k.factor = 5, 0.5
    dark = []
    for s in (-1, 1):
        ball(dark, (0.335, s * 0.115, 0.52), (0.055, 0.082, 0.078))
    ball(dark, (0.365, 0, 0.385), (0.03, 0.035, 0.05))
    ball(dark, (0.345, 0, 0.19), (0.03, 0.11, 0.012))
    d = M.joined(dark, "sockets")
    d.data.materials.clear()
    d.data.materials.append(Q.simple((10, 9, 8), 1.0, 0.0, "m_socket"))
    m = Matrix.Translation(at_) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(18), 4, "Y") @ Matrix.Scale(high, 4)
    o.matrix_world = d.matrix_world = m
    return o


def dead_man(f, g, bone_):
    """The skeleton sitting in the corner, its back to the right wall, its legs along it."""
    t = V.Parts()
    foot = f.foot
    at_ = lambda s, o, z: g.at(s, o, z)  # noqa: E731
    neck, hip = at_(0.05, 0.2, 0.78), at_(0.16, 0.24, 0.12)
    spine = [neck.lerp(hip, k / 10) + g.out * 0.03 * math.sin(math.pi * k / 10) for k in range(11)]
    for a, b in zip(spine, spine[1:]):
        t.tube("bone", [a, a.lerp(b, 0.5), b], [0.012, 0.021, 0.012], 8)
    for k in range(9):
        c = neck.lerp(hip, 0.12 + 0.062 * k) + g.out * 0.03
        w, d = 0.085 + 0.045 * math.sin(math.pi * (k + 1) / 10), 0.1
        for s in (-1, 1):
            t.tube("bone", [c + g.way * s * w * math.sin(a) + g.out * (d - d * math.cos(a)) - Vector((0, 0, 0.035 * a / math.pi)) for a in np.linspace(0.0, math.pi * 0.94, 11)], 0.0058, 7)
    for s in (-1, 1):
        t.tube("bone", [hip + g.way * s * 0.02 + Vector((0, 0, -0.02)), hip + g.way * s * 0.1 + Vector((0, 0, 0.07)), hip + g.way * s * 0.12 + g.out * 0.09 + Vector((0, 0, 0.0))], [0.02, 0.028, 0.02], 8)
        shoulder = neck + g.way * s * 0.14 - Vector((0, 0, 0.05))
        elbow = shoulder + g.way * s * 0.06 + g.out * 0.05 - Vector((0, 0, 0.3))
        bone(t, shoulder, elbow, 0.0105)
        bone(t, elbow, elbow + g.way * (0.16 + 0.05 * s) + g.out * 0.1 - Vector((0, 0, 0.2)), 0.0075)
        bone(t, neck + g.way * s * 0.015, shoulder, 0.007)
    for o, bend in ((0.2, 0.13), (0.42, 0.04)):
        a = hip + g.way * 0.06 + g.out * (o - 0.24) - Vector((0, 0, 0.05))
        knee = a + g.way * 0.4 + g.out * 0.05 + Vector((0, 0, bend))
        ankle = knee + g.way * 0.36 + g.out * 0.03 - Vector((0, 0, bend + 0.03))
        bone(t, a, knee, 0.0135)
        bone(t, knee, ankle, 0.0105)
        bone(t, knee + g.out * 0.022, ankle + g.out * 0.018, 0.0055)
        for k in range(4):
            bone(t, ankle + g.out * 0.012 * k, ankle + g.way * 0.1 + g.out * (0.016 * k) + Vector((0, 0, 0.03 - 0.008 * k)), 0.0042)
    t.done({"bone": bone_}, Matrix.Identity(4), {})
    skull(neck + g.out * 0.02 + Vector((0, 0, 0.01)), math.atan2(g.out.y, g.out.x) - 0.25, 0.225, bone_)


def straw(centre, along, wide, high, count, seed):
    rng = np.random.default_rng(seed)
    u, v = rng.normal(0, 0.42, (2, count))
    keep = u * u + v * v < 1
    u, v = u[keep], v[keep]
    n = len(u)
    across = Vector((-along.y, along.x, 0))
    top = high * (1 - u * u - v * v)
    p = np.array(centre)[None] + np.outer(u * wide[0], along) + np.outer(v * wide[1], across)
    p[:, 2] = 0.004 + top * rng.random(n)
    a = rng.uniform(0, math.pi, n)
    d = np.stack([np.cos(a), np.sin(a), rng.normal(0, 0.16, n)], 1) * rng.uniform(0.03, 0.12, n)[:, None]
    w = np.cross(d, rng.normal(0, 1, (n, 3)))
    w = w / np.linalg.norm(w, axis=1)[:, None] * 0.0016
    verts = np.stack([p - d - w, p - d + w, p + d + w, p + d - w], 1).reshape(-1, 3)
    verts[:, 2] = np.maximum(verts[:, 2], 0.003)
    m = S.Net("m_straw", 0.75, 0.3)
    tone = m.node("Attribute", attribute_name="tone").outputs["Fac"]
    m = m.done(m.mix(tone, S.lin(120, 86, 40), S.lin(222, 184, 104)))
    return R.T.mesh("straw", verts, np.arange(n * 4).reshape(-1, 4), m, {"tone": np.repeat(rng.random(n), 4)})


def prisoner(at_, yaw, high):
    """The man, and what makes him breathe."""
    o = M.joined(M.model("tools/comfyui/films_ny/models/end_prisoner.glb", high, at_, yaw), "prisoner")
    n = len(o.data.vertices)
    rest = np.zeros(n * 3, np.float32)
    o.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(-1, 3)
    for slot in o.material_slots:
        b = next(q for q in slot.material.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
        for key in ("Metallic", "Roughness"):
            for link in list(b.inputs[key].links):
                slot.material.node_tree.links.remove(link)
        # His trousers came out blue; the original's are brown.
        n = S.Net.__new__(S.Net)
        n.m, n.t, n.b = slot.material, slot.material.node_tree, b
        c = b.inputs["Base Color"].links[0].from_socket
        q = n.node("SeparateColor", c)
        blue = n.span(n.math("SUBTRACT", q.outputs[2], q.outputs[0]), 0.002, 0.012, 0.0, 1.0)
        n.put(b.inputs["Base Color"], n.mix(blue, c, n.times(S.lin(196, 150, 96), n.math("MULTIPLY", q.outputs[2], 5.5))))
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.0, 0.8, 0.25
    back = np.array((-math.cos(math.radians(yaw)), -math.sin(math.radians(yaw)), 0.0), np.float32)

    def breathe(k):
        up = np.clip((rest[:, 2] - 0.3 * high) / (0.6 * high), 0, 1)
        up = up * up * (3 - 2 * up)
        behind = np.clip((rest - np.array(at_, np.float32)) @ back * 4, 0, 1)
        q = rest.copy()
        q[:, 2] += 0.011 * k * up
        q += back * (0.008 * k * behind * up)[:, None]
        o.data.vertices.foreach_set("co", q.ravel())
        o.data.update()
    return breathe


def cell():
    cam = R.eye(HORIZON, EYE)
    cam.data.clip_start = 0.02
    a = math.radians(34.3)
    torch_wall = R.Front(CORNER, (-math.sin(a), -math.cos(a)), (math.cos(a), -math.sin(a)))
    moon_wall = R.Front(CORNER, (math.cos(a), -math.sin(a)), (-math.sin(a), -math.cos(a)))
    f, g = torch_wall, moon_wall
    stone = dressed()
    s0, s1, sill = 0.86, 1.69, 2.051
    wall(f, LEFT, stone)
    wall(g, RIGHT, stone, (s0, s1, sill))
    grate = R.at(cam, 540, 435)
    floor = lambda X, Y: 0.012 * M.rumple(X, Y, 0.35, 3, 5) + 0.02 * M.rumple(X, Y, 1.4, 8, 3) - 0.045 * np.exp(-(((X - grate.x) / 0.62) ** 4 + ((Y - grate.y) / 0.5) ** 4))  # noqa: E731
    M.terrain(-4.5, 4.5, 0.6, 6.4, 0.02, floor, earth())
    iron = Q.metal((98, 84, 66), 0.6, "m_celliron", 0.7, 60, (88, 62, 42))
    black = Q.metal((66, 62, 60), 0.5, "m_cellblack", 0.6, 40, (70, 46, 34))
    pale = Q.simple((150, 122, 78), 0.7, 0.25, "m_bone", 0.35, 30, 0.5)

    # The window: its deep reveal, four bars, the moon in the haze.
    side_ = Q.simple((128, 124, 112), 0.9, 0.15, "m_reveal", 0.25, 9, 0.8)
    for s in (s0 - 0.15, s1 + 0.15):
        g.box(s, sill, 0.3, 1.4, 0.0, 0.62, side_)
    g.box((s0 + s1) / 2, sill - 0.12, s1 - s0, 0.12, 0.0, 0.62, side_)
    for k in range(5):
        M.turned([(0.021, 0), (0.021, 1.4)], Q.simple((92, 104, 132), 0.7, 0.3, "m_bar", 0.25, 20, 0.4), 14, "bar").location = g.at(s0 + (s1 - s0) * (k + 0.5) / 5, -0.3, sill)
    n = S.Net("m_night", 1.0, 0.0)
    moon = R.on(cam, 473.0, 31.0, 14.0)
    far = n.node("VectorMath", n.where(), tuple(moon), operation="DISTANCE").outputs["Value"]
    cloud = n.noise(n.where(), 0.55, 5, 0.6)
    c = n.mix(n.span(cloud, 0.35, 0.65, 0.0, 1.0), S.lin(22, 46, 128), S.lin(44, 74, 164))
    c = n.mix(n.span(n.math("ADD", far, n.math("MULTIPLY", n.math("SUBTRACT", cloud, 0.5), 0.5)), 0.12, 0.62, 1.0, 0.0), c, S.lin(236, 240, 250))
    n.put(n.b.inputs["Emission Color"], c)
    n.b.inputs["Emission Strength"].default_value = 0.95
    night = M.put([R.on(cam, px, py, 14.0) for px, py in ((300, 200), (660, 200), (660, -400), (300, -400))], [(0, 1, 2, 3)], n.done((0, 0, 0)), "night")
    night.visible_diffuse = night.visible_glossy = night.visible_shadow = False

    # The plank bed on its two chains.
    bed = Q.wood((176, 132, 82), "m_bed", "x", (0.235, "y"), 0.5)
    q = M.box((0, 0, 0), (1.71, 0.7, 0.055), bed)
    b = q.modifiers.new("worn", "BEVEL")
    b.width, b.segments = 0.007, 2
    q.matrix_world = Matrix.Translation(f.at(1.875, 0.35, 0.478)) @ Matrix.Rotation(math.atan2(f.way.y, f.way.x), 4, "Z")
    for s, z in ((0.96, 1.84), (2.645, 1.893)):
        end = 1.12 if s < 1.5 else 2.62
        chain([f.at(s, 0.02, z), f.at(end, 0.67, 0.53)], 0.062, 0.0065, iron)
        M.box(f.at(s, 0.012, z), (0.09, 0.02, 0.09), black, f.turn)
        t = V.Parts()
        t.tube("iron", [f.at(end + 0.045 * math.cos(q_), 0.67, 0.505 + 0.07 * math.sin(q_)) for q_ in np.linspace(0, math.pi, 13)], 0.008, 8)
        t.done({"iron": black}, Matrix.Identity(4), {})
    rust = Q.simple((186, 112, 90), 0.8, 0.2, "m_rustplate", 0.3, 20, 0.5)
    f.box(2.19, 0.6, 0.13, 0.05, 0.012, 0.02, rust)

    # The torch in its iron, leaning out of the wall.
    s = 1.9
    foot, tip = f.at(s - 0.0, 0.075, 1.44), f.at(s - 0.03, 0.2, 1.80)
    t = V.Parts()
    t.tube("wood", [foot, foot.lerp(tip, 0.6), tip], [0.016, 0.018, 0.023], 12)
    t.done({"wood": Q.wood((88, 62, 42), "m_torch", "z", None, 0.5)}, Matrix.Identity(4), {})
    M.box(f.at(s + 0.05, 0.008, 1.45), (0.34, 0.016, 0.055), black, f.turn)
    M.box(f.at(s + 0.05, 0.008, 1.60), (0.34, 0.016, 0.04), black, f.turn)
    cup = M.turned([(0.035, 0.0), (0.075, 0.03), (0.115, 0.17), (0.12, 0.175), (0.08, 0.03), (0.0, 0.02)], black, 28, "cup")
    cup.location = f.at(s + 0.02, 0.1, 1.435)
    burn_at = tip + Vector((0, 0, -0.02))
    FI.flame(burn_at, 0.088, 0.66, seed=5, lean=(0.012, 0.0), heat=1.0, fine=16)
    d, name, step, low, shape, still = FI.LIVE[-1]

    def value(p, when):                             # its last third passes over into what was before the first frame
        out = still(p, when)
        late = when * 10 % LOOP - (LOOP - 9)
        if late > 0:
            k = FI.ease(np.float32(late / 9), 0, 1)
            out = np.sqrt((1 - k) * out ** 2 + k * still(p, when - LOOP / 10) ** 2)
        return out
    FI.LIVE[-1] = (d, name, step, low, shape, value)
    fire = FI.firelight(burn_at + Vector((0, 0, 0.17)), 1.0, 0.06, (255, 200, 142))
    fire.data.use_nodes = True                      # it carries further than a flame's light does, as the original's lamp
    t_ = fire.data.node_tree
    fall = t_.nodes.new("ShaderNodeLightFalloff")
    fall.inputs["Strength"].default_value, fall.inputs["Smooth"].default_value = 1.0, 0.6
    t_.links.new(fall.outputs["Linear"], t_.nodes["Emission"].inputs["Strength"])

    # The shackles on the moon's wall, each with its chain down to the floor.
    for px, s in ((430, 1.12), (537, 1.92)):
        g.box(s, 0.98, 0.17, 0.045, 0.014, 0.02, rust)
        chain([g.at(s, 0.035, 0.99), g.at(s + 0.01, 0.045, 0.16)], 0.066, 0.007, black, 0.4)
        t = V.Parts()
        t.tube("iron", [g.at(s + 0.01 + 0.06 * math.cos(q_), 0.06, 0.09 + 0.065 * math.sin(q_)) for q_ in np.linspace(0, math.tau, 25)], 0.012, 8)
        t.done({"iron": black}, Matrix.Identity(4), {})
    dead_man(f, g, pale)
    for k, (px, py) in enumerate(((40, 226), (46, 225), (52, 226), (58, 224), (75, 229), (82, 228), (88, 226))):           # the days he has counted
        t_ = (px - 320) / F
        s = (f.foot.x - f.foot.y * t_) / (f.way.y * t_ - f.way.x)
        d_ = f.foot.y + f.way.y * s
        z = EYE - (py - HORIZON) / F * d_
        t = V.Parts()
        t.tube("chalk", [f.at(s, 0.006, z - 0.035), f.at(s - 0.004 * (k % 3 - 1), 0.006, z + 0.035)], 0.0022, 5)
        if k == 3 or k == 6:
            t.tube("chalk", [f.at(s + 0.07, 0.007, z - 0.03), f.at(s - 0.012, 0.007, z + 0.025)], 0.0022, 5)
        t.done({"chalk": Q.simple((168, 164, 150), 1.0, 0.0, "m_chalk", 0.4, 60)}, Matrix.Identity(4), {})

    # The floor's things: the bowl, the grate, the straw, a flag, scraps.
    p = R.at(cam, 427, 391)
    M.turned([(0.0, 0.012), (0.105, 0.0), (0.115, 0.006), (0.158, 0.135), (0.17, 0.142), (0.166, 0.152), (0.15, 0.146), (0.108, 0.02), (0.0, 0.018)], Q.simple((132, 80, 58), 0.7, 0.3, "m_clay", 0.25, 12, 0.3), 48, "bowl").location = (p.x, p.y, 0.002)
    old = Q.wood((112, 96, 78), "m_grate", "x", None, 0.5)
    corners = [R.at(cam, x, y, 0.034) for x, y in ((484, 402), (640, 421), (612, 476), (417, 452))]
    a_, b_, c_, d_ = corners
    M.put([v - Vector((0, 0, 0.012)) for v in corners], [(3, 2, 1, 0)], Q.simple((4, 4, 5), 1.0, 0.0, "m_pit"), "pit")
    for k in range(6):
        p0, p1, q0, q1 = (x.lerp(y, k_) for k_ in ((k + 0.06) / 6, (k + 0.72) / 6) for x, y in ((a_, d_), (b_, c_)))
        verts = [v + Vector((0, 0, z)) for z in (0.0, 0.022) for v in (p0, p1, q1, q0)]
        slat = M.put(verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], old, "slat")
        slat.modifiers.new("worn", "BEVEL").width = 0.004
    straw(R.at(cam, 604, 372), Vector((0.82, -0.57, 0)), (0.75, 0.34), 0.1, 9000, 3)
    straw(R.at(cam, 318, 452), Vector((0.9, 0.3, 0)), (0.5, 0.16), 0.012, 260, 4)
    rough = Q.simple((150, 134, 110), 0.8, 0.25, "m_flagstone", 0.35, 14, 1.0)
    rng = np.random.default_rng(12)
    for px, py, w, d_, turn in ((500, 383, 0.62, 0.42, -30), (338, 456, 0.3, 0.24, 12), (384, 474, 0.24, 0.16, 20), (455, 470, 0.4, 0.2, -8), (22, 470, 0.3, 0.24, 4), (110, 458, 0.22, 0.14, 30), (565, 470, 0.36, 0.22, 10)):
        c_ = R.at(cam, px, py)
        ring = [(w / 2 * math.cos(q_) * k_, d_ / 2 * math.sin(q_) * k_) for q_, k_ in zip(np.linspace(0, math.tau, 13)[:-1], rng.uniform(0.78, 1.12, 12))]
        ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        verts = [(c_.x + x * ca - y * sa, c_.y + x * sa + y * ca, z) for z in (0.0, 0.026) for x, y in ring]
        o = M.put(verts, [tuple(range(12, 24))] + [(k, (k + 1) % 12, 12 + (k + 1) % 12, 12 + k) for k in range(12)], rough, "flag")
        o.modifiers.new("worn", "BEVEL").width = 0.008
    p = R.at(cam, 536, 385, 0.03)
    t = V.Parts()
    t.tube("iron", [p + Vector((0.07 * math.cos(q_), 0.05 * math.sin(q_), 0.012)) for q_ in np.linspace(0.3, 4.6, 20)], 0.009, 8)
    t.done({"iron": rust}, Matrix.Identity(4), {})

    # The chains that hang close to us, and the dead arm in the shackle.
    P = lambda px, py, d: R.on(cam, px, py, d)  # noqa: E731
    big = 0.0088
    chain([P(500, -30, 1.36), P(516, 6, 1.36), P(546, 42, 1.34), P(553, 78, 1.33), P(556, 112, 1.32), P(559, 158, 1.32)], 0.094, big, iron, 0.5)
    chain([P(551, -46, 1.42), P(556, 10, 1.42), P(563, 58, 1.42), P(581, 98, 1.40), P(600, 132, 1.38), P(612, 170, 1.36), P(632, 208, 1.34), P(668, 250, 1.3)], 0.094, big, iron, 1.1)
    t = V.Parts()
    c_ = P(558, 189, 1.32)
    t.tube("iron", [c_ + Vector((0.052 * math.cos(q_), 0.012 * math.sin(q_), 0.066 * math.sin(q_))) for q_ in np.linspace(0, math.tau, 41)], 0.0095, 12)
    t.done({"iron": iron}, Matrix.Identity(4), {})
    hanging_arm(cam, pale)

    c_ = R.at(cam, 236, 446)
    breathe = prisoner((c_.x, c_.y, 0.004), -20, 0.86)

    # Light: the torch's (above), the moon's through the bars, the night's own blue, a little on what hangs close to us.
    inward = -g.out
    R.lamp(g.at(1.27, -1.6, 3.6), g.at(0.9, 1.6, 0.0), 110, (0.7, 0.9), (126, 160, 255))
    M.room((62, 92, 132), 0.17)
    R.lamp(Vector((1.7, 0.2, 2.4)), Vector((0.5, 3.8, 0.3)), 14.0, (1.8, 1.8), (166, 192, 222))
    R.lamp(Vector((-1.2, 1.0, 2.2)), Vector((-0.3, 2.7, 0.4)), 5.0, (0.5, 0.5), (255, 226, 190), 70)
    R.lamp(Vector((0.9, 1.6, 2.6)), R.at(cam, 470, 380), 9.0, (0.5, 0.5), (150, 182, 224), 80)
    near = R.lamp(Vector((-0.2, 0.2, 1.5)), P(575, 200, 1.35), 0.55, (0.4, 0.4), (255, 196, 128), 60)
    near.visible_glossy = True

    def animate(k):
        FI.burn(k / 10, 0.0)
        w = lambda q_, p_: math.sin(math.tau * q_ * k / LOOP + p_)  # noqa: E731
        fire.data.energy = 7.0 * (1 + 0.09 * w(4, 0.4) + 0.07 * w(7, 2.1) + 0.05 * w(11, 4.0))
        fire.location = burn_at + Vector((0.012 * w(5, 1.0), 0.0, 0.17 + 0.03 * w(4, 0.4) + 0.02 * w(9, 1.7)))
        breathe(0.5 - 0.5 * math.cos(math.tau * k / LOOP))
    return animate
