"""The two places the small news board's sailor stands in (sailor_films.py), after the originals', each part
where the original's picture has it (taken from the middle value of its frames, in 360 x 240):

- the cabin: dark panelled wood, a lit post with a collar and a cask behind him, the corner of a carved
  canopy with its bracket on the right and a leaded window under it, green bottles and candles;
- the deck: a pale lilac sky, two masts, shrouds with their ratlines, three tarred stays.

The scene is in his heights (he is 1 high, his front to +x). Imported inside Blender."""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "blender")))
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402
import town_surfaces as S  # noqa: E402

TAU, LENS, BIG = math.tau, 70.0, 10.0  # BIG: the surfaces are made for things ten times this size
HIM = "him"  # the collection sailor_films.py puts him in
FLAT = ("g1", "g2", "yellow", "deep")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def setup(scene, w, h, samples):
    scene.render.engine = "CYCLES"
    S.render_on_gpu(scene)
    scene.cycles.samples, scene.cycles.use_denoising = samples, True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 6, 8
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


class Shot:
    """The camera, the place behind a point of the picture (in 360 x 240) at a depth x, and what is built there."""

    def __init__(self, at, frame_h, soft=0.0):
        self.dist = frame_h * 1.5 * LENS / 36.0
        self.eye = at + X * self.dist
        self.frame_h = frame_h
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.data.lens, cam.data.clip_start = LENS, 0.01
        cam.location = self.eye
        cam.rotation_euler = (-X).to_track_quat("-Z", "Y").to_euler()
        if soft:
            cam.data.dof.use_dof = True
            cam.data.dof.focus_distance = self.dist - 0.03
            cam.data.dof.aperture_fstop = soft
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.scene.camera = cam
        self.parts = V.Parts()

    def unit(self, x):
        """How long a pixel of the picture is at the depth x."""
        return (self.eye.x - x) / self.dist * self.frame_h / 240.0

    def pic(self, px, py, x):
        k = self.unit(x)
        return Vector((x, self.eye.y + (px - 180) * k, self.eye.z - (py - 120) * k))

    def panel(self, key, pts, x, deep=0.02):
        """A flat piece with the outline pts (picture points), deep thick."""
        front = [self.pic(px, py, x) for px, py in pts]
        n = len(pts)
        self.parts.add(key, front + [p - X * deep for p in front], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
                       + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])

    def board(self, key, x0, y0, x1, y1, x, deep=0.02):
        self.panel(key, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], x, deep)

    def beam(self, key, a, b, high, x, x2=None, deep=0.03):
        """A squared timber between two picture points (its upper edge), high pixels high, that can go away from us."""
        x2 = x if x2 is None else x2
        vs = []
        for (px, py), at in ((a, x), (b, x2)):
            for dy in (0, high):
                for back in (0, deep):
                    vs.append(self.pic(px, py + dy, at) - X * back)
        self.parts.add(key, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def pole(self, key, a, b, x, r, r2=None, x2=None, sides=20, n=1):
        """A round pole between two picture points, r and r2 (pixels) thick."""
        p, q = self.pic(*a, x), self.pic(*b, x if x2 is None else x2)
        k = self.unit(x)
        r2 = r if r2 is None else r2
        self.parts.tube(key, [p.lerp(q, i / n) for i in range(n + 1)], [k * (r + (r2 - r) * i / n) for i in range(n + 1)], sides)

    def turned(self, key, px, rings, x, sides=32, stave=0):
        """A piece turned about an upright axis: rings of (row of the picture, radius in pixels). stave: how many staves it is
        put together from, a groove between each two."""
        k = self.unit(x)
        verts, faces = [], []
        sides = stave * 5 if stave else sides
        for row, r in rings:
            c = self.pic(px, row, x)
            for i in range(sides):
                a = TAU * i / sides
                d = r * k * (0.985 if stave and i % 5 == 0 else 1.0)
                verts.append(c + Vector((math.cos(a), math.sin(a), 0)) * d)
        for j in range(len(rings) - 1):
            for i in range(sides):
                n = (i + 1) % sides
                faces.append((j * sides + i, (j + 1) * sides + i, (j + 1) * sides + n, j * sides + n))
        faces += [tuple(range(sides)), tuple((len(rings) - 1) * sides + i for i in reversed(range(sides)))]
        self.parts.add(key, verts, faces)

    def done(self, materials, sharp=()):
        """The meshes, ten times as large in their own space for the surfaces' grain. sharp: the kinds with edges, bevelled."""
        out = {}
        for o, key in zip(self.parts.done(materials, Matrix.Scale(BIG, 4), {}), list(self.parts.by)):
            o.scale = (1 / BIG,) * 3
            if key in sharp:
                o.data.shade_flat()
                b = o.modifiers.new("edge", "BEVEL")
                b.width, b.segments, b.limit_method = 0.018, 2, "ANGLE"
            elif key in FLAT:
                o.data.shade_flat()
            out[key] = o
        return out


def world(rgb, strength):
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*S.lin(*rgb), 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = strength
    bpy.context.scene.world = w


def sun(toward, energy, rgb, soft=6.0):
    """Light from the direction toward."""
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.color, d.angle = energy, S.lin(*rgb), math.radians(soft)
    o = bpy.data.objects.new("sun", d)
    o.rotation_euler = (-Vector(toward)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def only(name, objects=()):
    """What a light falls on when it is not to fall on everything."""
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in objects:
        c.objects.link(o)
    return c


def lamp(at, watts, rgb, size=0.05):
    d = bpy.data.lights.new("lamp", "POINT")
    d.energy, d.color, d.shadow_soft_size = watts, S.lin(*rgb), size
    o = bpy.data.objects.new("lamp", d)
    o.location = at
    bpy.context.scene.collection.objects.link(o)
    return o


def glass(colour, name, glow=0.0, rough=0.12):
    n = S.Net(name, rough, 0.6)
    pos = n.node("TexCoord").outputs["Object"]
    v = n.noise(pos, 2.2, 3, 0.6)
    c = n.times(S.lin(*colour), n.span(v, 0.3, 0.7, 0.45, 1.5))
    n.b.inputs["Transmission Weight"].default_value = 0.35
    if glow:
        n.put(n.b.inputs["Emission Color"], c)
        n.b.inputs["Emission Strength"].default_value = glow
    n.bump(v, 0.25, 0.02)
    return n.done(c)


# --- The cabin --------------------------------------------------------------------------------------

def cabin(left=False):
    """left: he stands turned to his left, and the light comes lower, or his hand's shadow lies over his face."""
    s = Shot(Vector((0.03, -0.008, 0.896)), 0.218, soft=11.0)
    world((70, 62, 60), 0.10)
    rnd = random.Random(4)
    # The dark back wall: boards, a beam along it, shelves nobody sees much of.
    x = -40
    while x < 400:
        w = rnd.uniform(17, 25)
        s.board("dark", x, -30, x + w - 0.6, 270, -0.74 + rnd.uniform(0, 0.006), 0.02)
        x += w
    s.beam("dark", (-20, 24), (150, 27), 8, -0.60, deep=0.06)
    s.beam("dark", (-20, 6), (240, 8), 9, -0.66, deep=0.05)
    s.board("dark", -20, 176, 62, 181, -0.46, 0.10)
    # The lit post with its cap and its collar.
    s.board("post", 58, 30, 78, 250, -0.46, 0.036)
    s.board("post", 55, 27, 81, 33, -0.452, 0.05)
    s.board("post", 56, 80, 80, 86, -0.452, 0.05)
    s.board("post", 61, 34, 75, 78, -0.456, 0.01)
    s.board("post", 62, 90, 74, 150, -0.456, 0.01)
    # Slats beside it.
    for k in range(4):
        s.board("slat", 30 + 7 * k, 70 - (k % 2) * 2, 35.4 + 7 * k, 172, -0.50, 0.012)
    s.board("slat", 28, 66, 58, 71, -0.495, 0.02)
    # The cask: staves, a belly, iron hoops, its head sunk in.
    c, x = (117, -0.50), 0
    bulge = lambda row: 33.0 + 5.0 * math.sin(math.pi * min(1, max(0, (row - 62) / 118)))
    s.turned("cask", c[0], [(66, 24)] + [(66, 31.5), (62, 33.0)] + [(62 + 7 * i, bulge(62 + 7 * i)) for i in range(1, 17)] + [(181, 33)], c[1], stave=17)
    for row in (70, 86, 150, 168):
        s.turned("iron", c[0], [(row, bulge(row) + 0.1), (row, bulge(row) + 0.9), (row + 6, bulge(row + 6) + 0.9), (row + 6, bulge(row + 6) + 0.1)], c[1], 64)
    s.board("dark", 70, 181, 200, 190, -0.40, 0.2)
    # The candle on its dish before the post.
    s.turned("wax", 71, [(134, 0.2), (134.5, 3.0), (137, 3.6), (150, 3.7), (162, 3.8)], -0.40)
    s.pole("dark", (71, 134.5), (71.4, 130.5), -0.40, 0.35)
    s.turned("brass", 70, [(161, 10.5), (162, 11.5), (164, 10.5), (166, 5), (172, 2.4), (182, 2.6), (186, 7), (189, 8)], -0.40)
    # Green bottles at the left edge.
    for px, foot, k in ((5, 137, 1.0), (4, 190, 0.92), (22, 192, 0.7)):
        s.turned("green", px, [(foot - v * k, r * k) for v, r in ((0, 10), (1, 12), (22, 12.5), (28, 10.5), (32, 5.5), (36, 3.6), (46, 3.2), (47, 4.4), (50, 4.4), (50.5, 2.6))], -0.44)
    s.board("dark", -20, 137, 27, 141, -0.42, 0.1)
    s.turned("brass", 24, [(174, 5), (176, 7), (185, 8), (190, 6)], -0.40)
    # The leaded window: green glass, a yellow arch with its spire, a dark blue middle, a yellow foot.
    pane = lambda key, *pts: s.panel(key, pts, -0.452, 0.004)
    pane("g1", (243, 71), (262, 71), (262, 88), (254, 93), (243, 85))
    pane("g2", (243, 86), (254, 94), (254, 126), (243, 126))
    pane("yellow", (263, 88), (268, 71), (273, 88), (278, 90), (286, 91), (286, 107), (255, 107), (255, 94))
    pane("g1", (274, 71), (288, 71), (288, 90), (278, 89))
    pane("deep", (257, 108), (274, 108), (274, 141), (265, 146), (257, 141))
    pane("g2", (275, 108), (287, 108), (287, 143), (275, 143))
    pane("yellow", (243, 127), (256, 127), (256, 143), (264, 147), (275, 144), (287, 144), (287, 156), (243, 156))
    for a, b in (((243, 85.5), (254, 93.5)), ((254.5, 93), (254.5, 126)), ((262.5, 71), (262.5, 88)), ((262.5, 88), (254, 93.5)), ((268, 71), (263, 88)),
                 ((268, 71), (273.5, 88)), ((273.5, 88), (287, 91)), ((255, 107.5), (287, 107.5)), ((256.5, 107), (256.5, 142)), ((274.5, 107), (274.5, 143)),
                 ((243, 126.5), (256, 126.5)), ((256.5, 142), (265, 147)), ((265, 147), (275, 143.5)), ((275, 143.5), (287, 143.5)), ((243, 156), (287, 156))):
        s.pole("lead", a, b, -0.449, 0.75, sides=8)
    # Its frame: lintel, posts, sill.
    s.board("post", 226, 104, 239, 250, -0.45, 0.03)
    s.board("frame", 239, 68, 244, 250, -0.448, 0.03)
    s.board("pale", 240, 62.5, 291, 68, -0.435, 0.04)
    s.board("frame", 238, 45, 296, 62, -0.45, 0.03)
    s.board("frame", 246, 48.5, 290, 59, -0.446, 0.02)
    s.board("frame", 287, 68, 292, 250, -0.448, 0.03)
    s.board("post", 292, 66, 301, 250, -0.43, 0.04)
    s.board("frame", 301, 66, 313, 250, -0.45, 0.03)
    s.board("post", 313, 60, 330, 250, -0.44, 0.04)
    s.board("frame", 317, 70, 326, 250, -0.436, 0.02)
    s.board("frame", 240, 157, 291, 164, -0.43, 0.05)
    # The canopy over it, its corner towards us: the near moulding goes up to the right, the long one along the wall.
    for k, (key, drop, deep) in enumerate((("post", 0, 0.03), ("frame", 7, 0.03), ("dark", 13, 0.03))):
        s.beam(key, (225 + 5 * k, 19 + drop), (292 + 5 * k, -17 + drop), 7.4 - k, -0.335 - 0.02 * k, -0.21 - 0.02 * k, deep=deep)
    s.panel("under", [(238, 24), (290, -8), (420, 2), (420, 36), (300, 30)], -0.40, 0.01)
    s.beam("post", (276, -4), (420, 6), 9, -0.36, deep=0.03)
    s.beam("dark", (280, 21), (420, 24), 5, -0.375, deep=0.03)
    s.beam("post", (238, 31.5), (330, 33), 9.5, -0.40, deep=0.05)
    s.beam("frame", (236, 41), (420, 44), 5, -0.41, deep=0.05)
    # The carved bracket: a scroll from under the canopy down to the post.
    curve = [(364, 28), (359, 36), (349, 45), (341, 55), (337, 66), (336, 77), (331, 87), (322, 95)]
    width = [13, 14, 14, 12.5, 11.5, 11, 9, 5]
    left, right = [], []
    for i, (px, py) in enumerate(curve):
        a, b = curve[max(0, i - 1)], curve[min(len(curve) - 1, i + 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        left.append((px - d.y * width[i], py + d.x * width[i]))
        right.append((px + d.y * width[i] * 0.6, py - d.x * width[i] * 0.6))
    for i in range(len(curve) - 1):
        s.panel("post", [left[i], left[i + 1], right[i + 1], right[i]], -0.37 - 0.008 * i, 0.05)
    s.turned("post", 322, [(92, 1), (93, 4.5), (97, 6.5), (101, 5), (103, 1)], -0.40)
    # The right edge in the dark: a hanging ring that catches the light, the candle stand, a small candle by the frame.
    ring = [s.pic(350 + 8 * math.cos(TAU * i / 40), 114 + 10 * math.sin(TAU * i / 40), -0.40) for i in range(41)]
    s.parts.tube("silver", ring, 1.5 * s.unit(-0.40), 10)
    s.pole("dark", (350, 104), (350, 70), -0.40, 0.7)
    s.turned("wax", 346, [(169.5, 0.4), (170, 4.6), (173, 5.2), (196, 5.4)], -0.38)
    s.pole("dark", (346, 170), (346.5, 166), -0.38, 0.4)
    s.turned("brass", 346, [(195, 9.5), (196, 11), (199, 10), (201, 5), (210, 3), (220, 9)], -0.38)
    s.turned("wax", 313, [(155, 0.4), (155.5, 2.6), (168, 2.9)], -0.38)
    s.board("dark", 290, 168, 420, 176, -0.36, 0.08)
    wood = Q.wood
    parts = s.done({
        "dark": wood((52, 38, 28), "c_dark", "z", vary=0.5, rough=0.7, shine=0.25, fine=1.3),
        "post": wood((168, 104, 62), "c_post", "z", vary=0.4, rough=0.5, shine=0.35, fine=1.6),
        "slat": wood((150, 88, 52), "c_slat", "z", vary=0.45, rough=0.6, shine=0.3, fine=1.6),
        "frame": wood((104, 62, 36), "c_frame", "z", vary=0.45, rough=0.55, shine=0.35, fine=1.5),
        "under": wood((112, 68, 40), "c_under", "y", vary=0.45, rough=0.6, shine=0.3, fine=1.2),
        "pale": wood((186, 150, 112), "c_pale", "y", vary=0.3, rough=0.6, shine=0.3, fine=1.5),
        "cask": wood((172, 112, 66), "c_cask", "z", vary=0.45, rough=0.55, shine=0.3, fine=1.4, wear=0.5),
        "iron": Q.metal((74, 70, 70), 0.5, "c_iron", patina=(92, 54, 34)),
        "brass": Q.metal((170, 128, 62), 0.32, "c_brass"),
        "silver": Q.metal((226, 226, 232), 0.2, "c_silver"),
        "lead": Q.metal((52, 54, 58), 0.6, "c_lead"),
        "wax": Q.simple((226, 210, 166), 0.5, 0.35, "c_wax", vary=0.08, scale=3.0),
        "green": glass((30, 120, 40), "c_green", 0.10),
        "g1": glass((52, 122, 34), "c_g1", 0.32, 0.3), "g2": glass((38, 130, 30), "c_g2", 0.42, 0.3),
        "yellow": glass((168, 156, 52), "c_yellow", 0.36, 0.3), "deep": glass((22, 40, 52), "c_deep", 0.3, 0.3),
    }, sharp=("dark", "post", "slat", "frame", "under", "pale"))
    # Warm light from before him and to his right; a lantern out of sight for the wood behind.
    key, room = sun((0.8, -0.62, 0.62), 3.5, (255, 234, 206), 8), only("cabin", parts.values())
    if left:
        low = sun((0.9, -0.50, 0.20), 3.3, (255, 234, 206), 8)
        key.light_linking.receiver_collection = room
        low.light_linking.receiver_collection = only(HIM)
    # The lamps are so near behind him that they would light the edge of his head.
    for px, py, x in ((98, 118, -0.24), (312, 60, -0.20)):
        lamp(s.pic(px, py, x), 0.22, (255, 188, 126), 0.03).light_linking.receiver_collection = room
    return s, parts


# --- The deck ---------------------------------------------------------------------------------------

def deck():
    s = Shot(Vector((0.03, 0.004, 0.905)), 0.227)
    world((176, 178, 214), 0.42)
    # The masts, with their bands, and the rope wound round them.
    for px, r, x in ((40, 10.6, -0.80), (287, 7.8, -0.86)):
        s.pole("mast", (px - 0.6, -40), (px + 0.4, 280), x, r, r * 1.05, sides=48, n=12)
        for row in (22, 118, 214):
            s.turned("band", px, [(row, r * 0.9), (row, r * 1.07), (row + 3.4, r * 1.08), (row + 3.4, r * 0.9)], x, 48)
        for row in (70, 166):
            for i in range(5):
                k = s.unit(x)
                c = s.pic(px, row + i * 1.5, x)
                s.parts.tube("rope", [c + Vector((math.cos(TAU * j / 32), math.sin(TAU * j / 32), 0)) * (r * 1.07 * k) for j in range(33)], 0.85 * k, 6)
    # The stays: two that meet at one block, one down past the right mast.
    for a, b, r in (((107.4, -25), (250, 177), 2.3), ((161, -25), (250, 177), 2.7), ((238, -25), (290, 196), 3.2)):
        s.pole("tar", a, b, -0.66, r, r * 0.8, sides=14)
    # The shrouds, fans from the mastheads, and the ratlines across them.
    for top, feet, x in (((42, -15), [-46 + 18.3 * i for i in range(10)], -0.98), ((274, -12), (233, 240, 247, 254), -1.02), ((293.5, -6), (300, 308, 315, 322), -1.02)):
        for f in feet:
            s.pole("shroud", top, (top[0] + (f - top[0]) * (270 - top[1]) / (215 - top[1]), 270), x, 0.55, sides=6)
        n = 0
        row = 12.0
        while row < 265:
            t = (row - top[1]) / (215 - top[1])
            l, r = (top[0] + (f - top[0]) * t for f in (feet[0], feet[-1]))
            hang = 0.5 + 0.3 * math.sin(n * 2.1)
            pts = [s.pic(l + (r - l) * i / 8, row + hang * math.sin(math.pi * i / 8 * (len(feet) - 1)) ** 2, x + 0.004) for i in range(9)]
            s.parts.tube("shroud", pts, 0.36 * s.unit(x), 5)
            row += 7.8 if len(feet) > 5 else 6.0
            n += 1
    # The thin line across it all.
    pts = [s.pic(-15 + 390 * i / 16, 137 + 85.5 * i / 16 + 3 * math.sin(math.pi * i / 16), -0.90) for i in range(17)]
    s.parts.tube("line", pts, 0.95 * s.unit(-0.90), 8)
    parts = s.done({
        "mast": Q.wood((150, 84, 52), "d_mast", "z", vary=0.38, rough=0.55, shine=0.3, fine=1.1, wear=0.35),
        "band": Q.metal((62, 52, 50), 0.55, "d_band", patina=(86, 48, 30)),
        "rope": Q.simple((112, 86, 58), 0.9, 0.05, "d_rope", vary=0.35, scale=9.0, bump=0.4),
        "tar": Q.simple((34, 29, 28), 0.7, 0.25, "d_tar", vary=0.4, scale=6.0, bump=0.6),
        "shroud": Q.simple((92, 86, 104), 0.9, 0.05, "d_shroud", vary=0.2),
        "line": Q.simple((92, 78, 80), 0.9, 0.05, "d_line", vary=0.2)})
    # The sky: the original's one pale lilac, a little lighter low down, thin high cloud in it.
    n = S.Net("d_sky")
    out = n.t.nodes["Material Output"]
    pos = n.node("TexCoord").outputs["Object"]
    z = n.node("SeparateXYZ", pos).outputs[2]
    c = n.mix(n.span(z, 5.0, 12.5, 0.0, 1.0), S.lin(186, 186, 222), S.lin(166, 168, 213))
    thin = n.noise(pos, 0.42, 6, 0.62, (1.0, 0.5, 1.7))
    c = n.mix(n.span(thin, 0.48, 0.78, 0.0, 0.55), c, S.lin(206, 204, 230))
    n.t.links.new(n.node("Emission", c, 1.0).outputs[0], out.inputs["Surface"])
    sky = V.Parts()
    sky.add("sky", [s.pic(px, py, -1.6) for px, py in ((-80, -80), (440, -80), (440, 320), (-80, 320))], [(0, 1, 2, 3)])
    o = sky.done({"sky": n.m}, Matrix.Scale(BIG, 4), {})[0]
    o.scale = (1 / BIG,) * 3
    o.visible_diffuse = o.visible_shadow = o.visible_glossy = False
    sun((0.62, 0.72, 0.66), 3.6, (255, 240, 214), 3)
    return s, parts
