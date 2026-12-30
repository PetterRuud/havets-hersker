"""The Chronik's pictures 0 and 2, the potato and the tobacco, grown in code and rendered. No old plate of them was found:
the original's are drawings of the twentieth century. Every part stands where the original's stands, in the pixels of its
98 x 97 (x to the right, y down); the camera looks straight on.

    blender -b -P tools/comfyui/chronicle_ny/plants.py -- [potato] [tobacco]     out/potato.png, out/tobacco.png
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

OUT = Path(__file__).resolve().parent / "out"
W, H, SIZE = 98, 97, 10


def clear() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def at(x: float, y: float, z: float = 0.0) -> Vector:
    return Vector((x - W / 2, H / 2 - y, z))


def stuff(name: str, light: float, spots: float = 0.0, grain: float = 1.0) -> bpy.types.Material:
    """A dull surface of one grey, with darker spots; the colours come later from the original's own."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links
    out = n["Principled BSDF"]
    out.inputs["Roughness"].default_value = 0.75
    out.inputs["Specular IOR Level"].default_value = 0.25
    where = n.new("ShaderNodeTexCoord")
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 0.6 * grain
    tex.inputs["Detail"].default_value = 6
    ramp = n.new("ShaderNodeValToRGB")
    low = light * (1 - spots)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.62
    ramp.color_ramp.elements[0].color = (low, low, low, 1)
    ramp.color_ramp.elements[1].color = (light, light, light, 1)
    link.new(where.outputs["Object"], tex.inputs["Vector"])
    link.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    tone = n.new("ShaderNodeAttribute")
    tone.attribute_name = "tone"
    both = n.new("ShaderNodeVectorMath")
    both.operation = "MULTIPLY"
    link.new(ramp.outputs["Color"], both.inputs[0])
    link.new(tone.outputs["Color"], both.inputs[1])
    link.new(both.outputs["Vector"], out.inputs["Base Color"])
    return m


def mesh(name: str, points: list, faces: list, material: bpy.types.Material, tones: list | None = None) -> bpy.types.Object:
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    data.materials.append(material)
    data.update()
    layer = data.attributes.new("tone", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", [c for t in (tones or [1.0] * len(points)) for c in (t, t, t, 1.0)])
    thing = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(thing)
    return thing


def bend(points: list, t: float) -> tuple[Vector, Vector]:
    """A place on a smooth line through the points, and the way it goes there."""
    n = len(points) - 1
    k = min(int(t * n), n - 1)
    f = t * n - k
    p = [points[max(0, k - 1)], points[k], points[k + 1], points[min(n, k + 2)]]
    place = 0.5 * ((2 * p[1]) + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)
    way = 0.5 * ((p[2] - p[0]) + 2 * (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f + 3 * (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f * f)
    return place, way.normalized() if way.length > 1e-6 else Vector((0, 1, 0))


def stalk(points: list, thick: float, thin: float, material: bpy.types.Material) -> None:
    ring, steps = 8, 6 * len(points)
    verts, faces = [], []
    for i in range(steps + 1):
        place, way = bend(points, i / steps)
        side = way.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(way)
        r = thick + (thin - thick) * i / steps
        for j in range(ring):
            a = j * math.tau / ring
            verts.append(place + r * (math.cos(a) * side + math.sin(a) * up))
    for i in range(steps):
        for j in range(ring):
            faces.append((i * ring + j, i * ring + (j + 1) % ring, (i + 1) * ring + (j + 1) % ring, (i + 1) * ring + j))
    mesh("stalk", verts, faces, material)


def blade(points: list, wide: float, material: bpy.types.Material, *, full: float = 0.42, veins: int = 6, deep: float = 0.16, fold: float = 0.25,
          wave: float = 0.0, long: int = 44, across: int = 11, turn: float = 0.0, seed: float = 0.0, light: float = 0.35, crumple: float = 0.0, ragged: float = 0.05) -> None:
    """A leaf along a line: widest at `full`, folded a little along its rib, its veins sunk between swelling fields."""
    verts, faces, tones = [], [], []
    row = 2 * across + 1
    for i in range(long + 1):
        t = i / long
        place, way = bend(points, t)
        side = way.cross(Vector((0, 0, 1))).normalized()
        side = Matrix.Rotation(turn, 3, way) @ side
        up = side.cross(way)
        rise = t / full if t < full else (1 - t) / (1 - full)
        whole = wide * (math.sin(max(0.0, rise) * math.pi / 2) ** (0.8 if t < full else 1.05)) + 0.02
        edge = [1 + ragged * (1.6 * noise.noise(Vector((t * 5, seed * 7, hand * 9))) + noise.noise(Vector((t * 15, seed * 5, hand * 4)))) for hand in (-1, 1)]
        for j in range(-across, across + 1):
            s = j / across
            w = whole * edge[0 if j < 0 else 1]
            field = abs(math.sin(math.pi * veins * (t - 0.22 * abs(s) ** 1.25 + (0.035 if s > 0 else 0)) * 1.25))
            vein = max(math.exp(-(field / 0.16) ** 2) * (1 - 0.6 * abs(s)), math.exp(-(abs(s) / 0.05) ** 2))
            tones.append((1 + light * vein) * (1 - 0.18 * abs(s) ** 3))
            bump = deep * wide * (field ** 0.6) * min(1.0, abs(s) * 5) * (1 - abs(s) ** 4)
            bump -= deep * wide * 0.7 * math.exp(-(abs(s) * 9) ** 2)
            curl = wave * wide * abs(s) ** 2 * math.sin(t * 17 + seed * 7 + (1.7 if s > 0 else 0)) - fold * wide * abs(s) ** 1.4 * (-1)
            grain = 0.05 * wide * noise.noise(Vector((place.x + s * w, place.y, seed * 11)) * (4.0 / wide))
            if crumple:
                spot = Vector((place.x + s * w, place.y, seed * 11))
                grain += crumple * wide * (1.0 * noise.noise(spot * (2.2 / wide)) + 0.40 * abs(noise.noise(spot * (5.0 / wide))) + 0.07 * noise.noise(spot * (16.0 / wide)))
            verts.append(place + side * (s * w) + up * (bump + curl * 0.6 + grain))
    for i in range(long):
        for j in range(row - 1):
            faces.append((i * row + j, i * row + j + 1, (i + 1) * row + j + 1, (i + 1) * row + j))
    mesh("leaf", verts, faces, material, tones)


def lump(x: float, y: float, rx: float, ry: float, tilt: float, material: bpy.types.Material, *, z: float = 0.0, eyes: int = 0, seed: float = 0.0, rough: float = 0.05, dents: tuple = ()) -> None:
    """A tuber: an egg with dents, its eyes under small brows."""
    rng = random.Random(seed)
    holes = []
    for _ in range(eyes):
        a, b = rng.uniform(0, math.tau), rng.uniform(0.15, 0.85)
        holes.append(Vector((b * math.cos(a), b * math.sin(a), math.sqrt(1 - b * b))))
    marks = [Vector((x, y, math.sqrt(max(0.0, 1 - x * x - y * y)))) for x, y in dents]
    verts, faces = [], []
    rows, cols = 180, 280
    for i in range(rows + 1):
        a = math.pi * i / rows
        for j in range(cols):
            b = math.tau * j / cols
            n = Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))
            r = 1 + rough * noise.noise(n * 1.6 + Vector((seed, 0, 0))) * 2 + rough * 0.25 * noise.noise(n * 9 + Vector((0, seed, 0)))
            for h in holes:
                d = (n - h).length
                r -= 0.045 * math.exp(-(d / 0.085) ** 2) - 0.02 * math.exp(-(((n - h - Vector((0, 0.13, 0))).length) / 0.10) ** 2)
            for h in marks:  # a large tuber's eye: a hollow under a brow
                d = n - h
                r -= 0.055 * math.exp(-(d.x / 0.13) ** 2 - ((d.y - 0.10 * (1 - (d.x / 0.16) ** 2)) / 0.055) ** 2) - 0.022 * math.exp(-(d.x / 0.17) ** 2 - ((d.y - 0.19 * (1 - (d.x / 0.3) ** 2)) / 0.05) ** 2)
            p = Vector((n.x * rx * r, n.y * ry * r, n.z * min(rx, ry) * r))
            p = Matrix.Rotation(math.radians(tilt), 3, "Z") @ p
            verts.append(at(x, y, z) + p)
    for i in range(rows):
        for j in range(cols):
            faces.append((i * cols + j, i * cols + (j + 1) % cols, (i + 1) * cols + (j + 1) % cols, (i + 1) * cols + j))
    mesh("tuber", verts, faces, material)


def star(centre: Vector, size: float, face: Vector, material: bpy.types.Material, heart: bpy.types.Material, *, deep: float = 0.25, points: int = 5, spin: float = 0.0, cone: float = 0.3, parted: float = 0.42) -> None:
    """A flower of petals grown together, a cup turned towards `face`, with its cone of stamens."""
    turn = face.normalized().to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(spin, 3, "Z")
    verts, faces, tones = [centre + turn @ Vector((0, 0, -deep * size))], [], [0.6]
    rings, cols = 14, 90
    for i in range(1, rings + 1):
        t = i / rings
        for j in range(cols):
            a = math.tau * j / cols
            petal = abs(math.cos(points * a / 2))
            r = size * t * (1 - (1 - petal ** 0.7) * parted * t ** 1.5)
            z = -deep * size * (1 - t ** 1.7) + 0.07 * size * t * math.cos(points * a) + 0.03 * size * math.cos(points * 2 * a + 1) * t
            verts.append(centre + turn @ Vector((r * math.cos(a), r * math.sin(a), z)))
            tones.append(1 - 0.3 * math.exp(-((petal - 1) / 0.03) ** 2) * t - 0.35 * (1 - t) ** 2)
    for j in range(cols):
        faces.append((0, 1 + j, 1 + (j + 1) % cols))
    for i in range(rings - 1):
        for j in range(cols):
            a, b = 1 + i * cols, 1 + (i + 1) * cols
            faces.append((a + j, b + j, b + (j + 1) % cols, a + (j + 1) % cols))
    mesh("flower", verts, faces, material, tones)
    if cone:
        for j in range(points):
            a = math.tau * (j + 0.5) / points
            foot = centre + turn @ Vector((0.13 * size * math.cos(a), 0.13 * size * math.sin(a), -deep * size))
            stalk([foot, centre + turn @ Vector((0.10 * size * math.cos(a), 0.10 * size * math.sin(a), cone * size * 0.5)), centre + turn @ Vector((0.03 * size * math.cos(a), 0.03 * size * math.sin(a), cone * size))], 0.09 * size, 0.05 * size, heart)


def grown_leaf(foot: Vector, way: float, long: float, rng: random.Random, material: bpy.types.Material, stem: bpy.types.Material, z: float) -> None:
    """A potato's leaf: pairs of leaflets along a rib and one at its end. way: degrees from upright, to the right."""
    a = math.radians(way)
    drop = math.copysign(0.22, way) if way else 0.0
    line = [foot + long * t * Vector((math.sin(a + drop * t * 2), math.cos(a + drop * t * 2), 0)) + Vector((0, 0, z * min(1, 3 * t) + math.sin(t * math.pi) * 1.5)) for t in (0, 0.33, 0.66, 1)]
    stalk(line, 0.42, 0.2, stem)
    pairs = 3 if long > 13 else 2
    for i in range(pairs + 1):
        t = 0.36 + 0.62 * i / pairs if i < pairs else 1.0
        place, along = bend(line, min(t, 0.999))
        size = long * (0.36 + 0.1 * t) * rng.uniform(0.9, 1.1)
        for hand in ((-1, 1) if i < pairs else (0,)):
            b = hand * rng.uniform(0.95, 1.25)
            d = Matrix.Rotation(-b, 3, "Z") @ along
            fall = Vector((0, -0.10, 0)) * size
            dz = rng.uniform(-0.5, 0.5)
            blade([place, place + d * size * 0.35 + Vector((0, 0, 0.5 + dz)), place + d * size * 0.7 + fall * 0.5 + Vector((0, 0, 0.6 + dz)), place + d * size + fall * 1.6 + Vector((0, 0, -0.6 + dz))],
                  size * 0.27, material, veins=5, deep=0.22, fold=rng.uniform(0.15, 0.5), long=26, across=7, turn=rng.uniform(-0.5, 0.5), seed=rng.random() * 10)


def potato() -> None:
    rng = random.Random(12)
    leaf, stem, soil = stuff("leaf", 0.13, 0.45, 1.2), stuff("stem", 0.10, 0.3), stuff("soil", 0.13, 0.55, 1.4)
    petal, heart, skin, young = stuff("petal", 0.34, 0.12), stuff("heart", 0.25), stuff("skin", 0.125, 0.25, 0.5), stuff("young", 0.17, 0.3, 0.8)
    # The stalks out of the hill, close together and hidden above by their leaves, and the bush the leaves make.
    tops = [((24, 71), (22, 52), (16, 30), (13, 11)), ((27, 71), (27.5, 50), (27, 26), (25.5, 4)), ((28.5, 71), (32, 50), (37, 28), (42, 12)),
            ((25, 71), (17, 58), (9, 44), (6, 30)), ((29, 71), (38, 58), (48, 44), (53, 30)), ((26, 71), (24, 60), (26, 44), (31, 30))]
    for k, line in enumerate(tops):
        pts = [at(x, y, 0.9 * k) for x, y in line]
        stalk(pts, 0.75, 0.3, stem)
        many = 10
        for i in range(many):
            t = 0.17 + 0.80 * i / (many - 1)
            place, along = bend(pts, t)
            lean = math.degrees(math.atan2(along.x, along.y))
            hand = 1 if (i + k) % 2 else -1
            grown_leaf(place, lean * 0.6 + hand * rng.uniform(42, 84), rng.uniform(11.5, 15.5) * (1.08 - 0.42 * t), rng, leaf, stem, rng.uniform(0.5, 6))
    for x, y in ((5.5, 19.5), (8, 22.5), (16.5, 6.5), (20, 4), (16, 10), (39.5, 13), (44.5, 9.5), (47, 13.5), (42.5, 17), (52.5, 28.5)):
        star(at(x, y, 9), rng.uniform(2.3, 2.9), Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.1, 0.8), 1)), petal, heart, spin=rng.random(), parted=0.3)
    # The hill, cut open: its dark crust, the paler earth below, the roots and the young potatoes in it.
    top = [(-3, 85.5), (6, 81.5), (15, 75), (22, 71.3), (28, 70.3), (35, 71.6), (43, 76.5), (50, 80), (57.5, 81.5)]
    low = [(-3, 86.5), (3, 90), (10, 94), (20, 95.4), (30, 95.6), (40, 95.2), (47, 92.5), (53, 87.5), (57.5, 82.3)]
    verts, faces, tones, cols, rows = [], [], [], 200, 80
    a, b = [at(*p) for p in top], [at(*p) for p in low]
    for i in range(cols + 1):
        up, down = bend(a, i / cols)[0], bend(b, i / cols)[0]
        for j in range(rows + 1):
            t = j / rows
            p = up.lerp(down, t)
            rough = noise.fractal(Vector((p.x, p.y, 3)) * 0.35, 1.0, 2.1, 5) * 0.9 + noise.noise(Vector((p.x * 0.5, p.y * 2.2, 8))) * 0.4
            verts.append(p + Vector((0, rough * 0.35 if j in (0, rows) else 0, 1 + rough + 2.4 * math.sin(math.pi * min(1, t * 1.2 + 0.1)))))
            crust = min(1.0, (up.y - p.y) / 3.0)
            tones.append(0.35 + 0.75 * crust ** 2 + 0.9 * max(0.0, t - 0.62) ** 0.8)
    for i in range(cols):
        for j in range(rows):
            faces.append((i * (rows + 1) + j, i * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j))
    mesh("hill", verts, faces, soil, tones)
    for k, (x, y, rx, ry, tilt) in enumerate(((10, 88.6, 4.6, 2.7, 16), (17, 78.8, 3.8, 2.2, 14), (13.5, 83.6, 4.4, 2.2, 6), (21, 91.8, 3.9, 2.5, 38), (33.5, 80, 3.6, 2.1, -20),
                                             (40.5, 78.6, 4.0, 2.2, -10), (43, 84.2, 5.0, 2.5, 8), (41.5, 90.8, 4.4, 2.7, -12), (31, 91.6, 3.4, 2.1, 10))):
        lump(x, y, rx, ry, tilt, young, z=3.6, eyes=4, seed=k + 3)
        for side in (-0.35, 0.25):
            stalk([at(27.3 + side * 3, 73, 3.4), at(27.3 + (x - 27.3) * 0.35 + side * 3, 73 + (y - 73) * 0.55, 4.6), at(27.3 + (x - 27.3) * 0.75, 73 + (y - 73) * 0.9 + side, 4.8), at(x, y, 4)], 0.24, 0.13, young)
    for k in range(9):
        x = 27.3 + (k - 4) * 1.3
        stalk([at(27.3, 73, 4), at(x, 80 + rng.uniform(-2, 2), 5), at(x + (k - 4) * 0.5, 88, 5), at(x + (k - 4) * 1.4, 93.5, 4)], 0.26, 0.10, young)
    # The flower by itself, and the two potatoes.
    star(at(80.8, 6.8, 2), 9.6, Vector((0.10, 0.32, 1)), petal, heart, deep=0.26, spin=0.12, cone=0.30, parted=0.17)
    stalk([at(63.8, 25.5), at(66.2, 20.5), at(70, 15.5), at(75.5, 9.5, -2)], 0.62, 0.42, stem)
    stalk([at(63.8, 25.5), at(65.4, 21.5), at(66.6, 17)], 0.95, 0.6, stem)
    stalk([at(68, 18.2), at(73, 18), at(77.5, 19), at(80, 21)], 0.42, 0.34, stem)
    blade([at(77.6, 19.4, 1), at(79.4, 22, 1.8), at(81.5, 24.4, 1.4), at(83.2, 26.8, 0.4)], 3.0, leaf, veins=4, seed=2)
    stalk([at(82.4, 25.6), at(84.4, 29)], 0.5, 0.9, stem)
    lump(80.2, 49, 12.6, 11.0, 4, skin, seed=21, rough=0.022, dents=((0.30, 0.10), (-0.45, -0.35), (0.1, 0.72)))
    lump(81.6, 81, 17.4, 11.4, 38, skin, seed=36, rough=0.022, dents=((0.25, 0.25), (-0.35, 0.05), (0.62, -0.2), (-0.1, -0.55)))


def tobacco() -> None:
    rng = random.Random(4)
    leaf, stem, dried, rib = stuff("leaf", 0.36, 0.3, 0.8), stuff("stem", 0.30, 0.2), stuff("dried", 0.40, 0.38, 0.45), stuff("rib", 0.60)
    petal, heart = stuff("petal", 0.66, 0.15), stuff("heart", 0.3)
    # The plant: its leaves by hand, as the original's stand (foot on the stalk, tip, width), the lowest first.
    line = [at(17.8, 92.5), at(17.4, 70), at(16.8, 45), at(16, 22), at(15, 3)]
    stalk(line, 0.75, 0.28, stem)
    for k, (foot, tip, wide, z) in enumerate((
        ((17.6, 84), (12.5, 93), 3.4, 6), ((17.8, 80), (24.5, 92.5), 4.4, 7), ((17.6, 80), (1, 82), 3.9, 3), ((17.6, 78), (33.5, 83.5), 3.9, 3), ((17.4, 74), (24, 87), 4.6, 9), ((17.4, 72), (6, 80), 3.7, 5),
        ((17.4, 70), (0.5, 72), 3.8, 2), ((17.3, 66), (33, 69), 4.0, 4), ((17.2, 63), (4, 62), 3.7, 3), ((17.2, 61), (31.5, 58), 4.0, 2), ((17, 57), (1, 55), 3.3, 5), ((17, 54), (25, 61), 3.3, 7),
        ((16.9, 50), (2.5, 46), 3.4, 3), ((16.8, 49), (29.5, 46.5), 3.5, 3), ((16.8, 45), (11, 53), 3.0, 7), ((16.7, 42), (24.5, 38.5), 2.7, 4), ((16.6, 40), (8.5, 34), 2.7, 3), ((16.5, 34), (24, 30.5), 2.3, 4), ((16.4, 32), (10, 26), 2.0, 3), ((16.3, 27), (22.5, 24), 1.7, 3))):
        a, b = at(*foot), at(*tip)
        far = b - a
        arch = Vector((0, 0.20 * abs(far.x) + 0.6, 0))
        blade([a, a + far * 0.33 + arch * 0.8 + Vector((0, 0, z * 0.8)), a + far * 0.68 + arch + Vector((0, 0, z)), b + Vector((0, 0, z - 2))], wide, leaf, veins=5, fold=rng.uniform(0.25, 0.5), wave=0.2,
              turn=rng.uniform(-0.45, 0.45), seed=k * 1.7, long=60, across=13, crumple=0.16, ragged=0.10, full=0.45)
    for x, y in ((15, 3), (12.5, 6.5), (18, 5.5), (10, 10), (15.5, 9.5), (21, 9), (8, 15), (13, 14), (18.5, 13.5), (24, 13.5), (6, 20.5), (11, 19), (20.5, 18.5), (26, 18), (7.5, 26), (22.5, 21.5), (25, 25), (9, 23)):
        near, _ = bend(line, min(0.995, max(0.6, 1 - (y + 5) / 92)))
        head = at(x, y, rng.uniform(1, 5))
        stalk([near, near.lerp(head, 0.55) + Vector((0, -0.8, 0.5)), head], 0.20, 0.34, stem)
        star(head + Vector((0, 0.5, 0.5)), rng.uniform(1.6, 2.1), Vector((rng.uniform(-0.9, 0.9), rng.uniform(-0.2, 0.9), 1)), petal, heart, deep=0.45, spin=rng.random(), cone=0.12)
    # The three leaves hung up to dry.
    for k, (line, wide, z) in enumerate((
        ([at(55.5, 2, 0), at(52, 14, 1), at(47.8, 38, 2.5), at(46.2, 64, 2), at(45.6, 91, 0)], 12.6, 0),
        ([at(59.5, 1.0, 4), at(61, 14, 6), at(60.8, 40, 7), at(60, 66, 6), at(57, 93, 3)], 12.4, 4),
        ([at(71, 12.0, 0), at(75, 24, 1), at(81.5, 46, 2), at(88.5, 70, 1.5), at(94.5, 92, 0)], 10.8, 0))):
        blade(line, wide, dried, full=(0.56, 0.60, 0.50)[k], veins=(8, 9, 8)[k], deep=0.10, fold=0.10, wave=0.14, long=220, across=60, seed=k * 3 + 1.5, turn=(-0.10, 0.08, 0.15)[k], light=0.75, crumple=0.17, ragged=0.13)
        stalk([p + Vector((0, 0, 1.0)) for p in line], 0.62, 0.12, rib)
    stalk([at(65.4, 2.0, 0), at(67.4, 6, 0.5), at(70, 10.5, 0.8), at(72, 15, 1)], 0.9, 0.7, rib)
    lump(71, 13.5, 2.2, 2.6, 20, dried, z=0.5, seed=2, rough=0.2)


def render(name: str, sun_from: tuple = (-0.75, 0.8, 0.95), sky: float = 0.34) -> None:
    scene = bpy.context.scene
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = W
    camera.location = (0, 0, 80)
    scene.camera = camera
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    bpy.context.collection.objects.link(sun)
    sun.data.energy, sun.data.angle = 4.2, 0.12
    sun.rotation_euler = Vector(sun_from).to_track_quat("Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = sky
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = True
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = W * SIZE, H * SIZE
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for name, make in (("potato", potato), ("tobacco", tobacco)):
        if not asked or name in asked:
            clear()
            make()
            render(name)
