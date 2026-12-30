"""The Chronik's picture 7, the microscope of June 1590, built in code and rendered: no scan of the engraving was found. A
compound microscope of turned brass and leather on an open foot, a lens on its arm that gathers the light on the stage, a
curtain with a worked hem, a cloth over it all and the desk's slope. Everything stands where the original's stands, in the
pixels of its 98 x 97.

    blender -b -P tools/comfyui/chronicle_ny/microscope.py        out/microscope.png
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plants import at, bend, clear, mesh, render, stalk, stuff  # noqa: E402

LEAN = Matrix.Rotation(math.radians(16), 3, "X")  # everything turned is seen a little from above


def turned(x: float, profile: list, material: bpy.types.Material, *, z: float = 0.0, cut: tuple | None = None, tones=None, cols: int = 96) -> None:
    """A thing off the lathe, its axis upright at x: (radius, y) from the top down. cut: (from, to) in degrees left open."""
    verts, faces, shades = [], [], []
    for i, (r, y) in enumerate(profile):
        for j in range(cols + 1):
            a = math.radians(cut[1] + (360 - (cut[1] - cut[0])) * j / cols) if cut else math.tau * j / cols
            verts.append(at(x, y, z) + LEAN @ Vector((r * math.cos(a), 0, r * math.sin(a))))
            shades.append(tones(i, a) if tones else 1.0)
    for i in range(len(profile) - 1):
        for j in range(cols):
            k = i * (cols + 1) + j
            faces.append((k, k + 1, k + cols + 2, k + cols + 1))
    thing = mesh("turned", verts, faces, material, shades)
    for p in thing.data.polygons:
        p.use_smooth = True
    mod = thing.modifiers.new("edges", "EDGE_SPLIT")
    mod.split_angle = math.radians(35)


def rings(top: float, low: float, r: float, at_: list, lip: float = 0.5) -> list:
    """A tube from top to low with raised rings at the places in at_."""
    out = [(0.01, top), (r, top)]
    for y in at_:
        out += [(r, y - 0.55), (r + lip, y - 0.4), (r + lip, y + 0.4), (r, y + 0.55)]
    return [*out, (r, low), (0.01, low)]


def cloth(place, cols: int, rows: int, material: bpy.types.Material, tones=None) -> None:
    verts = [place(i / cols, j / rows) for i in range(cols + 1) for j in range(rows + 1)]
    shades = [tones(i / cols, j / rows) for i in range(cols + 1) for j in range(rows + 1)] if tones else None
    faces = [(i * (rows + 1) + j, i * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j) for i in range(cols) for j in range(rows)]
    mesh("cloth", verts, faces, material, shades)


def scene() -> None:
    wall, brass, leather, dark = stuff("wall", 0.70, 0.05, 0.05), stuff("brass", 0.40, 0.15, 0.6), stuff("leather", 0.24, 0.3, 1.6), stuff("dark", 0.05, 0.2)
    curtain, sheet, wood, glass = stuff("curtain", 0.15, 0.25, 0.4), stuff("sheet", 0.42, 0.15, 0.3), stuff("wood", 0.17, 0.3, 0.5), stuff("glass", 0.16, 0.1)
    ray = stuff("ray", 0.16, 0.0)
    # The wall takes no shadow: the engraving's is bare paper, a little darker to the left below.
    glow = wall.node_tree.nodes["Principled BSDF"]
    glow.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    glow.inputs["Emission Strength"].default_value = 0.92
    glow.inputs["Base Color"].default_value = (0, 0, 0, 1)
    for link in list(wall.node_tree.links):
        if link.to_socket == glow.inputs["Base Color"]:
            wall.node_tree.links.remove(link)
    cloth(lambda u, v: at(-10 + 120 * u, -10 + 104.6 * v, -40), 2, 2, wall)
    cloth(lambda u, v: at(-10 + 120 * u, 94.6 + 8 * v, -39), 2, 2, wood)

    # The curtain: folds from the top, gathered away to the left below, with a worked hem down its edge.
    def edge(v: float) -> Vector:
        return bend([at(24.5, -4), at(26.6, 18), at(27, 40), at(26, 58), at(17, 70), at(5, 78), at(-6, 86)], v)[0]

    def hung(u: float, v: float) -> Vector:
        right = edge(v)
        left = bend([at(-8, -4), at(-8, 14), at(-8, 30), at(-9, 44), at(-12, 56), at(-14, 66), at(-16, 76)], v)[0]
        p = left.lerp(right, u)
        deep = 3.4 * math.sin(u * 20 + 1.2 * math.sin(v * 4)) * (1 - 0.5 * v) + 1.5 * math.sin(u * 43 + 2 + v * 3)
        return p + Vector((0, 0, -9 + deep + 3.0 * u + 0.3 * noise.noise(Vector((u * 9, v * 14, 0)))))

    def worked(u: float, v: float) -> float:
        if u < 0.80:
            return 1.0
        if u < 0.83 or u > 0.975:
            return 1.7
        # A scroll that winds down the hem, with a leaf in every bend of it.
        x, y = (u - 0.9025) / 0.0725, v * 15
        k = math.floor(y)
        side = 1 if k % 2 else -1
        f = y - k - 0.5
        scroll = abs(x - 0.62 * math.sin(math.pi * y)) < 0.20
        leaf = ((x + 0.42 * side * -1) / 0.42) ** 2 + (f / 0.30) ** 2 < 1
        return 2.1 if scroll else (1.7 if leaf else 0.62)

    cloth(hung, 260, 500, curtain, worked)

    # The cloth over the top: gathered where the eye comes to the tube, its folds running out from there, one end hanging
    # down in the shade on the right.
    low = [at(11, 2), at(17, 9), at(24, 14.5), at(31, 17.4), at(37, 16.2), at(42, 19.6), at(47, 15), at(53, 13.4), at(59, 14.6), at(65, 13.2), at(70, 17.6), at(76, 17.2), at(80.5, 8), at(82, -4)]
    knot = at(54, 11)

    def draped(u: float, v: float) -> Vector:
        down = bend(low, u)[0]
        p = at(6 + 80 * u, -8).lerp(down, v)
        off = p - knot
        angle, far = math.atan2(off.y, off.x), off.length
        fold = math.sin(angle * 9 + 1.7 * math.sin(angle * 2) + far * 0.05) + 0.45 * math.sin(angle * 21 + far * 0.12)
        roll = 2.6 * max(0.0, math.sin(math.pi * min(1, v * 1.02))) ** 0.5
        dip = 3.2 * math.exp(-(far / 5) ** 2)
        return p + Vector((0, 0, 9 + 2.0 * fold * min(1, far / 9) + roll - dip + 0.8 * noise.noise(Vector((p.x * 0.16, p.y * 0.16, 4)))))

    def shaded(u: float, v: float) -> float:
        p = at(6 + 80 * u, -8).lerp(bend(low, u)[0], v)
        far = (p - knot).length
        return (1.15 - 0.62 * min(1, max(0, (p.x + 49 - 63) / 9))) * (1 - 0.5 * math.exp(-(far / 6) ** 2))

    cloth(draped, 460, 140, sheet, shaded)

    # The desk's slope behind the foot, a paper on it.
    def slab(corners: list, z: float, material: bpy.types.Material, thick: float = 0.0) -> None:
        a = [at(x, y, z + k) for x, y, k in corners]
        mesh("slab", a, [tuple(range(len(a)))], material).data.polygons[0].use_smooth = False

    slab([(24, 63, 0), (43, 91, 0), (43, 98, 0), (18, 98, 0), (4, 79.5, 0), (12, 71, 0)], -11, wood)
    slab([(24, 63, 0), (25.4, 62.4, 0), (44.8, 91, 0), (43, 91, 0)], -10.8, sheet)
    slab([(-2, 80, 0), (4, 79.5, 0), (21, 98, 0), (-2, 98, 0)], -10.5, sheet)
    slab([(4, 79.5, 0), (6.2, 78.4, 0), (24, 98, 0), (21, 98, 0)], -10.3, dark)

    # The microscope: the draw tube, the body with its rings, the flange, and the foot, open towards the light.
    turned(53.4, rings(11.5, 36, 3.7, [15.5]), brass)
    ribs = lambda i, a: 1.0 if math.sin(a * 26) > -0.2 else 0.62
    turned(53.8, rings(34.5, 56, 6.2, [36, 39.4, 53], 0.55), leather, tones=ribs)
    turned(53.8, [(6.3, 34.4), (6.9, 34.6), (6.9, 36.0), (6.3, 36.4)], brass)
    turned(53.8, [(6.3, 38.8), (6.75, 39.0), (6.75, 40.0), (6.3, 40.2)], brass)
    turned(53.8, [(6.3, 52.0), (7.2, 52.4), (7.2, 54.6), (6.3, 55.0)], brass)
    turned(53.8, [(0.01, 55.0), (10.2, 55.0), (10.8, 55.6), (10.8, 57.6), (10.0, 58.2), (0.01, 58.2)], brass)
    # Its foot is a wide drum with an arch cut out of the front and the right side.
    verts, faces, cols, rows = [], [], 220, 160
    for i in range(cols + 1):
        a = math.tau * i / cols
        for j in range(rows + 1):
            y = 58 + 42 * j / rows
            verts.append(at(53.8, y) + LEAN @ Vector((9.9 * math.cos(a), 0, 9.9 * math.sin(a))))
    def open_at(i: int, j: int) -> bool:
        a = math.degrees(math.tau * (i + 0.5) / cols)
        a = a - 360 if a > 180 else a
        y = 58 + 42 * (j + 0.5) / rows
        side = (a - 38) / 74  # 0 in the middle of the arch, 1 at its posts
        return abs(side) < 1 and y > 61.5 + 9.5 * (1 - math.sqrt(1 - side * side)) and y < 95
    for i in range(cols):
        for j in range(rows):
            if not open_at(i, j):
                faces.append((i * (rows + 1) + j, i * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j))
    foot = mesh("foot", verts, faces, brass)
    thick = foot.modifiers.new("thick", "SOLIDIFY")
    thick.thickness, thick.offset = 0.9, -1
    turned(53.8, [(4.4, 58), (4.4, 60.4), (2.9, 61.4), (2.9, 66.5), (1.9, 67.4), (1.6, 70.2), (0.01, 70.2)], brass)
    turned(56.6, [(0.01, 79.2), (9.4, 79.2), (9.9, 79.7), (9.9, 81.2), (9.2, 81.8), (0.01, 81.8)], brass, z=3)
    turned(56.6, [(0.01, 78.7), (2.6, 78.7), (2.6, 79.4)], dark, z=3)
    turned(55.0, [(2.0, 81.5), (1.7, 86), (2.4, 92), (3.4, 97)], brass, z=1)

    # The lens on its arm, and the light it gathers on the stage.
    stalk([at(60.6, 54, 5), at(64, 49.6, 6), at(67.4, 45.4, 6), at(70, 42.4, 6)], 0.55, 0.45, brass)
    stalk([at(70, 42.0, 6), at(70.1, 47, 6), at(69.8, 52, 6), at(69.6, 56.5, 6)], 0.5, 0.42, brass)
    stalk([at(69, 41.6, 6), at(71.2, 43, 6)], 0.9, 0.9, brass)
    stalk([at(69, 55.8, 6), at(71, 58, 6)], 0.8, 0.8, brass)
    heart, tilt = at(75, 62, 6), Matrix.Rotation(math.radians(-42), 3, "Z") @ Matrix.Rotation(math.radians(62), 3, "X")
    ring, disc, n = [], [heart], 72
    for i in range(n):
        a = math.tau * i / n
        way = Vector((math.cos(a), math.sin(a), 0))
        disc.append(heart + tilt @ (way * 5.4))
        for r, z in ((5.3, 0.5), (6.3, 0.5), (6.3, -0.5), (5.3, -0.5)):
            ring.append(heart + tilt @ (way * r + Vector((0, 0, z))))
    mesh("glass", disc, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], glass)
    mesh("ring", ring, [(4 * i + k, 4 * i + (k + 1) % 4, 4 * ((i + 1) % n) + (k + 1) % 4, 4 * ((i + 1) % n) + k) for i in range(n) for k in range(4)], brass)
    for k in range(6):
        t = (k - 2.5) / 2.5
        on = Vector((75 + 3.4 * t, 62 + 3.2 * t, 0))
        far = Vector((100, on.y - (100 - on.x) * 0.74, 0))
        stalk([at(far.x, far.y, 4), at((far.x + on.x) / 2, (far.y + on.y) / 2, 4), at(on.x, on.y, 4)], 0.13, 0.13, ray)
        stalk([at(on.x, on.y, 8), at((on.x + 57) / 2, (on.y + 78) / 2, 9), at(57 + 0.4 * t, 78, 10)], 0.13, 0.11, ray)


if __name__ == "__main__":
    clear()
    scene()
    render("microscope", (1.0, 0.45, 0.5), 0.22)
