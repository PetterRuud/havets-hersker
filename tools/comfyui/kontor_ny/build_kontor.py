"""Subjects built in Blender code for the kontor's and the transfer's buttons (icons.json here, "build"),
added to tools/comfyui/icons/commands/build.py's (whose helpers and materials they use) and
tools/comfyui/battle/boards/build_battle.py's (the Tripo hulls, the wreck) by kontor_render.py before
the command icons' icon_render.py runs.

Every subject is built in the original's own pixels and straight on, as build_front.py's. The ship of these
buttons is build_front.py's ship_side, and little_ship where there are two or three.

- sinking: the ship broken in two, her mast and the sea before her (TCOMMS 1), in the original's pixels;
- coin_stacks: the gold a ship is sold for (HCOMMS 0), in the original's pixels;
- low_fort: the two towers and the low wall of HCOMMS 1 to 3, in the original's pixels, as their tools:
- torch: the burning torch of FestungAbreissen (HCOMMS 1);
- repair: the hammer and the saw (HCOMMS 2);
- mortar: the heap of mortar and the trowel on it (HCOMMS 3).
"""
import math

from mathutils import Vector

import build as B
import build_front as F


def sinking(part="mast"):
    """TCOMMS 1, in the original's pixels: the ship broken in two, her bow up at the left and her stern at the right,
    one white sail still on the mast between them, and the sea before them. Three layers: mast, halves, sea."""
    wood, light, deep, red = F.P("a4682c", 0.65), F.P("c89058", 0.6), F.P("6e4416", 0.7), F.P("7c2434", 0.6)
    if part == "mast":
        return [F.bar((11.2, 3.6), (11.2, 16.0), 1.3, wood, 0.0, 1.0, "mast"),
                F._sail(8.4, 14.8, 6.6, 11.4, [F.P("f8f8f6", 0.8), F.P("c4c4c2", 0.8)], 0.8, 1.0)]
    if part == "halves":
        bow = [(1.0, 6.4), (2.8, 7.4), (4.4, 10.0), (8.8, 9.8), (9.4, 17.4), (5.2, 18.4), (3.6, 13.0), (1.6, 9.0)]
        stern = [(14.0, 18.0), (14.4, 13.0), (17.4, 10.6), (18.2, 6.0), (20.2, 6.0), (21.6, 8.6), (21.6, 17.0), (19.0, 19.0)]
        return [F.flat(bow, 1.4, wood, bevel=0.25, name="bow"), F.flat([(4.8, 10.5), (6.6, 10.4), (8.6, 17.0), (6.4, 17.6)], 1.7, light, bevel=0.1, name="deck"),
                F.flat([(1.2, 6.8), (2.4, 7.8), (4.8, 13.6), (5.8, 17.8), (5.0, 17.8), (3.8, 13.4), (1.6, 8.6)], 1.7, deep, name="keel"),
                F.flat(stern, 1.4, wood, bevel=0.25, name="stern"), F.flat([(18.6, 8.8), (19.8, 8.6), (18.4, 17.8), (15.6, 18.0)], 1.7, red, bevel=0.1, name="red"),
                F.flat([(19.9, 6.4), (21.2, 8.8), (21.2, 16.6), (19.4, 17.8)], 1.65, deep, name="keel")]
    edge = [(0.9, 14.4), (2.6, 12.8), (4.2, 14.2), (6.2, 15.4), (8.4, 13.6), (10.4, 13.2), (12.4, 14.4), (13.8, 13.4), (16.2, 15.4), (18.4, 15.2), (20.6, 13.0),
            (22.8, 14.0), (23.0, 16.6), (20.8, 18.4), (18.8, 20.4), (15.0, 21.2), (8.0, 21.2), (4.2, 19.8), (2.4, 17.6), (1.0, 16.4)]
    sea = [F.flat(edge, 1.0, F.P("4a6cc4", 0.4), bevel=0.2, name="sea")]
    crest, trough = F.P("98a8e4", 0.4), F.P("1c5ca8", 0.4)
    for k, (x, y, w) in enumerate(((3.2, 15.4, 2.6), (9.8, 14.8, 2.4), (18.8, 16.6, 3.0), (6.0, 17.0, 3.4), (12.6, 16.8, 3.0), (8.2, 19.2, 3.2), (14.8, 19.2, 3.4), (20.2, 15.0, 1.8),
                                   (3.8, 17.0, 1.8), (10.2, 17.2, 2.0), (16.2, 17.4, 2.0), (12.0, 19.6, 2.0), (13.2, 15.2, 1.6), (6.6, 15.8, 1.6))):
        sea.append(F.flat([(x, y), (x + w / 2, y - 0.35), (x + w, y), (x + w / 2, y + 0.55)], 0.25, crest if k < 8 else trough, 1.0, name="wave"))
    return sea


def coin_stacks(stacks=((14.6, 23.0, 6), (18.0, 22.6, 12), (21.2, 23.0, 8))):
    """HCOMMS 0: stacks of gold seen from the front, by the frame pixels of each one's foot (x, y) and its coins."""
    light, deep = F.P("ffc81c", 0.4), F.P("e88c08", 0.45)
    out = []
    for i, (x, y, n) in enumerate(stacks):
        for k in range(n):
            j = 0.14 * math.sin(k * 2.3 + x * 5)
            out.append(B.cyl(1.95, 1.0, at=(x + j, -4.0 if i == 1 else -8.0, -y + 0.5 + k * 1.02), material=light if k % 2 else deep, segs=14, name="coin"))
        out.append(B.cyl(1.4, 0.1, at=(x, -4.0 if i == 1 else -8.0, -y + n * 1.02 + 0.03), material=F.P("ffe458", 0.35), segs=14, name="face"))
    return out


def low_fort():
    """The fort of HCOMMS 1 to 3 in the original's pixels, 12 wide and 11 high: two round towers with a red flag
    on each and a low wall of stones between them, straight on."""
    light, mid, dark = F.P("b4b2ae", 0.85), F.P("8c8a88", 0.85), F.P("5c5a58", 0.9)
    moss, pole, red = F.P("7c7048", 0.9), F.P("a8683c", 0.7), F.P("ee1010", 0.45)
    out = []
    for x in (11.5, 19.5):
        out.append(B.cyl(1.62, 5.0, at=(x, -20.5, 0), material=mid, segs=14, rot=(90, 0, 0), name="shaft"))
        out.append(B.cyl(1.8, 0.8, at=(x, -18.4, 0), material=moss, segs=14, rot=(90, 0, 0), name="band"))
        out.append(B.cyl(2.45, 2.0, at=(x, -17.0, 0), material=light, segs=14, rot=(90, 0, 0), name="head"))
        for dx, w in ((-1.85, 1.0), (0, 1.3), (1.85, 1.0)):
            out.append(B.box((w, 0.9, 1.6), at=(x + dx, -15.7, 1.4 - 0.5 * abs(dx)), material=light, name="merlon"))
        out.append(F.bar((x, 16.0), (x, 12.4), 0.7, pole, 0.2, 0.7, "pole"))
        out.append(F.flat([(x - 0.1, 12.3), (x - 1.2, 12.7), (x - 2.3, 12.4), (x - 2.3, 14.1), (x - 1.2, 14.4), (x - 0.1, 14.0)], 0.5, red, 0.5, 0.1, "flag"))
    out.append(F.flat([(12.6, 19.9), (18.4, 19.9), (18.4, 23.0), (12.6, 23.0)], 0.5, dark, name="wall"))
    for j, y in enumerate((20.0, 21.02, 22.04)):
        for i in range(-1, 5):
            x0, x1 = max(12.7, 13.0 + i * 1.3 + 0.65 * (j % 2)), min(18.3, 14.2 + i * 1.3 + 0.65 * (j % 2))
            if x1 - x0 > 0.3:
                out.append(F.flat([(x0, y), (x1, y), (x1, y + 0.92), (x0, y + 0.92)], 0.5, (light, moss, mid)[(i + 2 * j) % 3], 0.4, 0.08, "stone"))
    return out


def torch(part="flame"):
    """HCOMMS 1: the fuse at the fort, a leaning stick, and on its end a tall flame that burns straight up. Two layers."""
    if part == "stick":
        return [F.bar((1.9, 19.4), (10.0, 11.2), 2.0, F.P("9c5c34", 0.65), 0.0, 1.0, "stick"),
                F.bar((7.4, 13.8), (10.2, 10.9), 2.5, F.P("6a2030", 0.75), 0.2, 1.1, "rag")]
    tongue = lambda pts, col, z: F.flat(F.curve(*pts, n=4), 0.5, F.P(col, 0.6), z, 0.12, "flame")
    return [tongue([(9.6, 12.0), (8.7, 9.6), (7.8, 7.0), (8.0, 4.8), (9.0, 3.4), (9.6, 4.4), (10.4, 2.2), (12.2, -0.4), (12.9, 1.8), (12.8, 3.6), (13.8, 3.2),
                    (14.9, 5.4), (14.6, 7.8), (13.4, 9.6), (11.6, 11.6)], "ff9a08", 0.0),
            tongue([(9.9, 11.2), (9.2, 9.0), (8.8, 7.0), (9.2, 5.6), (10.2, 6.0), (10.7, 3.8), (11.7, 1.8), (12.0, 4.4), (12.4, 5.6), (13.4, 5.4), (13.4, 7.4),
                    (12.2, 9.2), (11.0, 11.0)], "ffe014", 0.5),
            tongue([(10.2, 10.2), (9.9, 8.6), (10.5, 7.6), (11.0, 5.8), (11.6, 7.6), (11.8, 8.8), (11.0, 10.2)], "fffbd0", 1.0)]


def repair(part="hammer"):
    """HCOMMS 2: a hammer, its head up to the left, and over its handle a saw with its grip down to the left. Two layers."""
    steel, face, deep, wood = F.P("d4d4d4", 0.35, 0.2), F.P("f2f2f0", 0.35, 0.1), F.P("8a888c", 0.45, 0.2), F.P("8a4c1c", 0.65)
    if part == "hammer":
        return [F.bar((5.4, 4.8), (14.0, 14.6), 1.9, wood, 0.0, 1.0, "handle"),
                F.flat([(6.6, 0.9), (8.8, 2.6), (8.8, 4.0), (3.6, 8.8), (1.0, 6.2)], 1.6, steel, bevel=0.3, name="head"),
                F.flat([(6.6, 1.2), (7.5, 1.9), (2.4, 7.0), (1.5, 6.2)], 0.3, face, 1.6, name="shine"),
                F.flat([(4.2, 5.2), (8.5, 3.0), (8.5, 3.9), (3.6, 8.4), (2.7, 7.4)], 0.2, deep, 1.6, name="side")]
    a, b, w0, w1 = Vector((5.0, 12.4)), Vector((15.4, 3.0)), 5.0, 3.6
    u = (b - a).normalized()
    v = Vector((-u.y, u.x))
    back, teeth, n = [a - v * w0 / 2, b - v * w1 / 2], [], 9
    for i in range(n):
        p, q = [a.lerp(b, (i + k) / n) + v * (w0 + (w1 - w0) * (i + k) / n) / 2 for k in (0, 0.55)]
        teeth += [p, q + v * 0.75]
    blade = F.flat([tuple(q) for q in back + [b + v * w1 / 2] + teeth[::-1]], 0.6, F.P("b8b8ba", 0.35, 0.2), name="blade")
    ridge = F.flat([tuple(q) for q in (a - v * w0 * 0.44, b - v * w1 * 0.4, b - v * w1 * 0.12, a - v * w0 * 0.2)], 0.12, face, 0.6, name="shine")
    closed = lambda pts: F.curve(*(pts + pts[:1]), n=3)[:-1]
    grip = closed([(4.4, 10.7), (6.6, 11.7), (7.9, 13.8), (6.6, 15.6), (5.2, 17.6), (3.0, 18.1), (1.2, 16.8), (0.8, 14.6), (2.2, 12.6)])
    hole = closed([(3.2, 13.7), (4.6, 13.2), (5.1, 14.2), (4.1, 15.7), (2.7, 16.1), (2.2, 15.0)])
    return [blade, ridge, F.flat(grip, 1.3, F.P("a4602a", 0.6), bevel=0.25, name="grip"), F.flat(hole, 0.1, F.P("2c1608", 0.9), 1.3, name="hole")]


def mortar(part="heap"):
    """HCOMMS 3: a heap of pale mortar, the trowel laid on it with its wooden grip up to the left. Two layers."""
    if part == "heap":
        edge = [(6.0, 9.6), (12.0, 9.2), (15.8, 10.4), (17.2, 13.4), (17.0, 18.4), (9.6, 19.4), (5.2, 19.6), (2.4, 18.4), (0.9, 16.2), (1.8, 13.8), (3.8, 11.4)]
        mid, tops = (8.2, 14.0), ("9c8448", "c8a45c", "e8c878", "ffdc8c")
        verts = [(mid[0], -mid[1], 4.0)] + [((x + 1.6 * mid[0]) / 2.6, -(y + 1.6 * mid[1]) / 2.6, 3.1) for x, y in edge] + [(x, -y, 0) for x, y in edge]
        n = len(edge)
        faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
        return [F.mesh(verts, faces, [F.P(c, 0.9) for c in tops],
                       lambda i, c: 0 if c.x > 11 else (3 if i < n else (2 if c.x > 3.6 and -c.y < 18 else 1)), "heap")]
    steel, dark = F.P("b4b2b4", 0.35, 0.2), F.P("7a787c", 0.45, 0.2)
    blade = F.mesh([(7.6, -3.6, 1.2), (5.4, -8.2, 0.8), (20.2, -8.9, 0.8), (9.6, -6.4, 2.2), (6.4, -9.8, 0.2), (18.4, -9.8, 0.2)],
                   [(0, 1, 3), (0, 3, 2), (1, 2, 3), (1, 4, 5, 2)], [steel, dark, F.P("d6d6d6", 0.35, 0.2)], lambda i, c: (2, 0, 0, 1)[i], "blade")
    wood = F.P("b07838", 0.6)
    return [blade, F.stroke([(6.6, 1.9), (7.8, 2.2), (8.2, 3.6), (8.4, 5.4)], [1.1, 1.2, 1.3, 1.5], F.P("d8d8d8", 0.35, 0.2), 1.4, 0.9, "neck"),
            F.bar((1.9, 1.9), (7.0, 1.9), 2.2, wood, 1.4, 1.2, "grip")]
