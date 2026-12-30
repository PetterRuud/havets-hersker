"""The things the original presses into its boards' paper, built after it and rendered in Blender for
"Grafikk: ny" (issue 18), each in the board's own pixels, so that every arrow, number and picture the game draws
lies where it does on the original's:

    Blender -b -P tools/comfyui/boards_art/objects_render.py -- TEXTURES OUT NAME=x0,y0,x1,y1 ...

    castle    the fort board's (GSECT frame 2): two towers with their heads, the wall between them, the gable behind
              it, and the three rooms for men, shot and guns
    factory   the factory board's, with its windows and its room for what it makes
    hold      a fleet's open hold (GSECT frame 0): two beams with a room under each, the lower one round as the hull is
    shelf     the arsenal's: a room between two beams
    cabinet   the port card's: three shelves of two rooms, each deeper than the one over it
    quill     the book's inkwell and quill (INFOVIEW's FassPos, 161 x 146)
    parrot    the first help's (GPANELFH), feather by feather, on its branch
    houses    the port card's kontor button (PSECT, 57 x 54): three houses under red roofs
    finance   the statement's faded picture (GDIALOGE's 423 x 383): a chest of coins, a stack of them and more strewn
              over the table, and a book; make_art.py washes it into the paper

make_art.py runs it and knows the box of its board that each covers (OBJECTS), and makes the wood, the stone and the
tiles in TEXTURES. A pixel of the board is a unit; x goes right, y down, z towards the eye, and what lies at z 0 is
seen at its own pixel: the camera stands NEAR units off, so what lies deeper draws in towards the point it looks at.
OBJECTS_SAMPLES gives a quick look.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

SCALE = 8
NEAR = 90.0
TEXTURES = OUT = ""
BOX = (0, 0, 1, 1)


# --- What things are made of ----------------------------------------------------------------------

_stuffs = {}


def stuff(name, size, tint=(1, 1, 1), turn=0.0, shift=(0, 0), bump=0.0, rough=0.8):
    """TEXTURES' picture, size units large, tinted, and raised by NAME_h.png by bump."""
    key = (name, size, tint, turn, shift, bump)
    if key in _stuffs:
        return _stuffs[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    shader = n["Principled BSDF"]
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Specular IOR Level"].default_value = 0.25
    where, lay = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    lay.vector_type = "TEXTURE"
    lay.inputs["Location"].default_value = (*shift, 0)
    lay.inputs["Rotation"].default_value = (0, 0, turn)
    lay.inputs["Scale"].default_value = (size[0], size[1], size[1])
    l.new(where.outputs["UV"], lay.inputs["Vector"])

    def picture(file, colour):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEXTURES, file), check_existing=True)
        t.extension = "REPEAT" if name in ("stone", "rubble", "tiles") else "MIRROR"
        if not colour:
            t.image.colorspace_settings.name = "Non-Color"
        l.new(lay.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]
    mix = n.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    l.new(picture(name + ".png", True), mix.inputs["A"])
    mix.inputs["B"].default_value = (*tint, 1)
    l.new(mix.outputs["Result"], shader.inputs["Base Color"])
    if bump:
        b = n.new("ShaderNodeBump")
        b.inputs["Distance"].default_value = bump
        l.new(picture(name + "_h.png", False), b.inputs["Height"])
        l.new(b.outputs["Normal"], shader.inputs["Normal"])
    _stuffs[key] = m
    return m


def plain(name, colour, rough=0.6):
    if name not in _stuffs:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in colour], 1)
        s.inputs["Roughness"].default_value = rough
        _stuffs[name] = m
    return _stuffs[name]


_boards = 0


def wood(tint=1.0, upright=False, kind="wood"):
    """Every board its own part of the wood; kind "calm" has less of the grain."""
    global _boards
    _boards += 1
    shift = (37.0 * _boards % 160, 11.0 * _boards % 48)
    t = tint if isinstance(tint, tuple) else (tint, tint, tint)
    return stuff(kind, (160, 48), t, math.pi / 2 if upright else 0.0, shift, 0.15)


def stone(tint=1.0):
    return stuff("stone", (120, 120), (tint, tint, tint), bump=0.7)


# --- The pieces -----------------------------------------------------------------------------------

def add(name, bm, material, inwards=None):
    """The mesh as an object, with its picture laid on every face from the side it is seen from. Its faces look
    out, or towards the point inwards."""
    me = bpy.data.meshes.new(name)
    if inwards is None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    for f in bm.faces:
        if inwards is not None and f.normal.dot(Vector(inwards) - f.calc_center_median()) < 0:
            f.normal_flip()
    uv = bm.loops.layers.uv.new("lay")
    for f in bm.faces:
        n = [abs(v) for v in f.normal]
        for loop in f.loops:
            x, y, z = loop.vert.co
            loop[uv].uv = (x, y) if n[2] >= max(n) - 0.01 else (z, y) if n[0] > n[1] else (x, z)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def prism(points, z0, z1, material, bevel=0.25, holes=()):
    """The outline (board pixels) from z0 up to z1, its upper edges broken, with holes cut through it."""
    bm = bmesh.new()
    low = [bm.verts.new((x, -y, z0)) for x, y in points]
    high = [bm.verts.new((x, -y, z1)) for x, y in points]
    bm.faces.new(low)
    top = bm.faces.new(high)
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((low[i], low[j], high[j], high[i]))
    if bevel and not holes:
        bmesh.ops.bevel(bm, geom=list(top.edges), offset=bevel, segments=2, profile=0.6, affect="EDGES")
    o = add("prism", bm, material)
    for hole in holes:
        knife = prism(hole, z0 - 9, z1 + 9, material, 0)
        m = o.modifiers.new("cut", "BOOLEAN")
        m.object, m.operation, m.solver = knife, "DIFFERENCE", "EXACT"
        knife.hide_render = True
        knife.location.z = 0
    if bevel and holes:
        m = o.modifiers.new("edge", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 2, "ANGLE", 0.6
    return o


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def room(points, depth, back, sides, from_z=0.0, floor=None):
    """What is seen through an opening: its walls going in from the outline and its back. sides is what they are
    made of (floor: the lowest of them)."""
    # A little inside the opening, clear of the wall it is cut in.
    cx, cy = sum(x for x, _ in points) / len(points), sum(y for _, y in points) / len(points)
    points = [(x + 0.12 * (1 if x < cx else -1), y + 0.12 * (1 if y < cy else -1)) for x, y in points]
    middle = (sum(x for x, _ in points) / len(points), -sum(y for _, y in points) / len(points), from_z - depth / 2)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, -y, from_z - depth)) for x, y in points])
    add("back", bm, back, middle)
    lowest = max(y for _, y in points)
    for i, (x0, y0) in enumerate(points):
        x1, y1 = points[(i + 1) % len(points)]
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in ((x0, -y0, from_z), (x1, -y1, from_z), (x1, -y1, from_z - depth), (x0, -y0, from_z - depth))])
        add("wall", bm, floor if floor and y0 == y1 == lowest else sides, middle)


def bowl(x0, x1, top, bend, foot, flat):
    """The lower part of a hull seen from its end: straight sides from top to bend, then round to a flat bottom
    from x0 + flat to x1 - flat."""
    turn = [math.pi / 2 * k / 14 for k in range(15)]
    left = [(x0 + flat - flat * math.cos(a), bend + (foot - bend) * math.sin(a)) for a in turn]
    return [(x0, top)] + left + [(x0 + x1 - x, y) for x, y in left[::-1]] + [(x1, top)]


# --- The scene ------------------------------------------------------------------------------------

def scene(look, sun=3.6, sky=0.75):
    """The camera over the picture's box, looking in towards look."""
    x0, y0, x1, y1 = BOX
    w, h, side = x1 - x0, y1 - y0, max(x1 - x0, y1 - y0)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = int(w * SCALE), int(h * SCALE)
    d = bpy.data.cameras.new("eye")
    d.sensor_width, d.lens, d.clip_end = 36, NEAR * 36 / side, 1000
    d.shift_x, d.shift_y = ((x0 + x1) / 2 - look[0]) / side, (look[1] - (y0 + y1) / 2) / side
    o = bpy.data.objects.new("eye", d)
    o.location = (look[0], -look[1], NEAR)
    sc.collection.objects.link(o)
    sc.camera = o
    # From the upper left and the front, as the boards' own light.
    s = bpy.data.lights.new("sun", "SUN")
    s.energy, s.angle, s.color = sun, math.radians(7), (1.0, 0.97, 0.92)
    o = bpy.data.objects.new("sun", s)
    o.rotation_euler = Vector((0.5, -0.62, -0.72)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.86, 0.90, 1.0, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = sky
    sc.world = world


def render(name):
    sc = bpy.context.scene
    r = sc.render
    r.resolution_percentage = 25 if name == "finance" else 100
    r.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    for dev in p.devices:
        dev.use = True
    sc.cycles.device = "GPU"
    sc.cycles.samples = int(os.environ.get("OBJECTS_SAMPLES", 160))
    sc.cycles.use_denoising = True
    r.film_transparent = True
    r.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    r.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", r.filepath)


# --- The boards' things ---------------------------------------------------------------------------

def castle():
    scene((71, 72))
    grey, pale, black = stone(0.92), stone(1.06), plain("black", (16, 15, 14))
    rooms = [(31, 83), (112, 83), (118, 89), (118, 120), (25, 120), (25, 89)]
    wall = [(19, 133), (123, 133), (123, 88), (125.6, 85), (125.6, 69.6)]
    for x in (98.4, 88.4, 78, 68, 58, 48):
        wall += [(x, 69.6), (x, 63.6), (x - 5, 63.6), (x - 5, 69.6)]
    wall += [(16, 69.6), (16, 85), (19, 88)]
    prism(wall, -5, 0, grey, 0.3, [rooms])
    light = wood((1.7, 1.75, 1.7), kind="calm")
    room(rooms, 11, light, wood((1.5, 1.5, 1.4), True), -0.2, wood((1.45, 1.35, 1.2)))
    for x0, x1 in ((54, 57), (84, 87)):
        prism(rect(x0, 83, x1, 120), -11, -0.6, wood((1.6, 1.6, 1.45), True), 0.2)
    # The gable behind the wall, with its roof's edge.
    slit = lambda x, y0, y1, w=1.5: [(x - w, y0 + 1.5), (x - w * 0.5, y0), (x + w * 0.5, y0), (x + w, y0 + 1.5), (x + w, y1), (x - w, y1)]
    prism([(70.6, 45.4), (95.5, 66), (95.5, 72), (47, 72), (47, 66)], -9, -6, stone(0.8), 0.2, [slit(67.4, 54, 60.6), slit(74.4, 54, 60.6)])
    prism([(70.6, 43.8), (97.4, 65.6), (95.6, 67.2), (70.6, 46.8), (46.6, 67.2), (44.8, 65.6)], -9, -4.6, pale, 0.3)
    prism(rect(60, 50, 82, 66), -12, -10.5, black, 0)
    for turn in (lambda x: x, lambda x: 141.6 - x):
        out = lambda pts: [(turn(x), y) for x, y in pts]
        eyes = [out(slit(22.4, 58, 69)), out(slit(29.6, 58, 69))]
        prism(out([(16, 58), (36, 58), (36, 80), (34, 82), (16, 82)]), -5, 1.6, grey, 0.35, eyes)
        prism(out(rect(18, 56, 34, 71)), -5, -1.6, black, 0)
        # Its head on corbels.
        prism(out([(13, 38), (18, 38), (18, 44), (23, 44), (23, 38), (28.4, 38), (28.4, 44), (33.6, 44), (33.6, 38), (38.6, 38), (38.6, 53.4), (13, 53.4)]), -5, 3.4, pale, 0.35)
        prism(out([(13, 53.4), (38.6, 53.4), (36, 59), (16, 59)]), -5, 2.6, stone(0.7), 0.3)


def factory():
    scene((88, 60))
    room_ = rect(50, 90.6, 124.4, 119.4)
    grey, black, sill, frame = stone(0.92), plain("glass", (38, 42, 50), 0.25), stone(1.5), stone(0.62)
    walls = [(44, 125), (130, 125), (130, 75), (117, 68), (101.6, 68), (101.6, 58), (86, 53), (71.4, 58), (71.4, 68), (44, 78)]
    windows = [(x, 63) for x in (76, 84, 92)] + [(x, 77) for x in (57, 65, 76, 84, 92, 103, 111, 119)]
    prism(walls, -5, 0, grey, 0.25, [room_] + [rect(x, y, x + 5, y + 7) for x, y in windows])
    for x, y in windows:
        prism(rect(x - 0.2, y - 0.2, x + 5.2, y + 7.2), -2.4, -1.6, black, 0)
        prism(rect(x + 2.2, y, x + 2.8, y + 7), -1.8, -1.2, frame, 0)
        prism(rect(x, y + 3.0, x + 5, y + 3.5), -1.8, -1.2, frame, 0)
        prism(rect(x - 1, y + 7, x + 6, y + 8.4), -1, 1.0, sill, 0.2)
    room(room_, 11, wood((1.7, 1.65, 1.5), kind="calm"), wood((1.45, 1.35, 1.15), True), -0.2, wood((1.5, 1.3, 1.1)))
    # The roofs' edges: a board along each slope, under tiles seen from their ends.
    for line in ([(41, 79.4), (72, 67.4)], [(100.6, 66.6), (118, 66.8), (133, 75.8)], [(68.6, 60.0), (86, 53.4), (104.4, 60.0)]):
        lower, upper = [(x, y + 1.4) for x, y in line], [(x, y - 1.7) for x, y in line]
        prism(upper + lower[::-1], -5, 2.6, wood((0.6, 0.55, 0.5)), 0.2)
        prism([(x, y - 1.0) for x, y in upper] + upper[::-1], -5, 3.6, stuff("tiles", (30, 24), (0.5, 0.42, 0.4), bump=0.5), 0.2)


def hold():
    scene((74, 42), sun=3.4, sky=0.85)
    dark, side, floor = wood((0.24, 0.18, 0.15)), wood((0.17, 0.12, 0.10), True), wood((1.6, 1.6, 1.35))
    hull, ring = bowl(12, 136, 90, 104, 140, 35), bowl(8, 140, 88, 105, 144.4, 37)
    room(rect(12, 52, 136, 88), 14, dark, side, -0.2, floor)
    room(hull, 14, wood((0.24, 0.18, 0.15)), wood((0.17, 0.12, 0.10)), -0.2)
    # The frame round it all, the hull's own planking seen from its end.
    prism(ring, -14, 0.8, wood((1.05, 1.05, 0.95)), 0.5, [hull])
    for x0 in (8, 136):
        prism(rect(x0, 40, x0 + 4, 90), -14, 0.8, wood((0.95, 0.95, 0.88), True), 0.4)
    prism(rect(7, 39, 141, 53), -4, 2.0, wood((0.92, 0.9, 0.8)), 0.5)
    prism(rect(9, 88, 139, 102), -14, 1.8, wood((0.92, 0.9, 0.8)), 0.5)
    # The boards at the bottom.
    prism([(45, 130), (103, 130), (107, 140), (41, 140)], -11, -2.0, floor, 0.4)


def shelf():
    scene((74, 42), sun=3.4, sky=0.85)
    room(rect(12, 70, 136, 108), 14, wood((0.24, 0.18, 0.15)), wood((0.17, 0.12, 0.10), True), -0.2, wood((1.6, 1.6, 1.35)))
    for x0 in (8, 136):
        prism(rect(x0, 58, x0 + 4, 121), -14, 0.8, wood((0.95, 0.95, 0.88), True), 0.4)
    prism(rect(7, 57, 141, 71), -4, 2.0, wood((0.92, 0.9, 0.8)), 0.5)
    prism(rect(7, 107, 141, 122), -14, 2.0, wood((0.92, 0.9, 0.8)), 0.5)


def cabinet():
    scene((75, 48), sun=3.2, sky=0.9)
    pale = lambda up=False: wood((1.35, 1.3, 1.15), up)
    dark, side, floor = lambda: wood((0.25, 0.18, 0.15)), lambda: wood((0.17, 0.12, 0.10), True), lambda: wood((1.6, 1.6, 1.35))
    rows = [(8, 141, 46, 63.4, 5.0), (9, 141, 66, 91.4, 9.0), (12, 139, 94, 123.4, 15.0)]
    for x0, x1, y0, y1, deep in rows:
        room(rect(x0, y0, x1, y1), deep, dark(), side(), -0.2, floor())
        prism(rect(x0 - 1, y1, x1 + 1, y1 + 2.6), -deep, 1.0, pale(), 0.4)
        for x in (x0 - 1.4, x1 - 0.6):
            prism(rect(x, y0 - 1, x + 2, y1 + 1), -deep, 0.7, pale(True), 0.35)
        prism(rect(74.4, y0, 76.6, y1 + 1), -deep, 0.8, pale(True), 0.35)
    # The carved board over it: two low gables, their boards laid as a fan.
    for x0, x1 in ((4.5, 75.5), (75.5, 146.5)):
        mid, n = (x0 + x1) / 2, 14
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            top = lambda x: 40.6 + 6.4 * abs(x - mid) / (mid - x0)
            foot = lambda x: 45.4 + 6.8 * abs(x - mid) / (mid - x0)
            lean = lambda x: (x - mid) * 0.06
            prism([(a + lean(a), top(a)), (b + lean(b), top(b)), (b, foot(b)), (a, foot(a))], -4, 1.6 + 0.5 * (k % 2), wood((0.66, 0.7, 0.68), True), 0.3)


def houses():
    scene((28, 14), sun=3.4, sky=0.8)
    front, shade = stuff("rubble", (60, 60), (0.80, 0.82, 0.86), bump=0.12), stuff("rubble", (60, 60), (0.30, 0.30, 0.23), bump=0.12)
    black, sill, edge = plain("glass", (34, 38, 30), 0.3), stuff("rubble", (60, 60), (1.5, 1.45, 1.35)), stuff("tiles", (30, 24), (0.42, 0.42, 0.5), bump=0.4)

    def windows(places, w, h, z):
        for x, y in places:
            prism(rect(x, y, x + w, y + h), z - 0.4, z + 0.05, black, 0)
            prism(rect(x + w / 2 - 0.2, y, x + w / 2 + 0.2, y + h), z, z + 0.3, sill, 0)
            prism(rect(x, y + h * 0.5, x + w, y + h * 0.5 + 0.35), z, z + 0.3, sill, 0)
            prism(rect(x - 0.6, y + h, x + w + 0.6, y + h + 0.8), z - 0.4, z + 0.9, sill, 0.15)

    def roof(corner, along, down, z, tint=1.0):
        """A slope from its upper corner along the ridge and down to the eaves, its tiles in rows along it."""
        c, a, d = Vector((corner[0], -corner[1], z)), Vector((along[0], -along[1], 0)), Vector((down[0], -down[1], 0.8))
        lean = math.atan2(a.y, a.x)
        slope = stuff("tiles", (24, 19.2), (tint * 0.72, tint * 0.8, tint * 0.75), lean, (corner[0], -corner[1]), 0.6)
        bm = bmesh.new()
        low = [bm.verts.new(p - Vector((0, 0, 0.8))) for p in (c, c + a, c + a + d, c + d)]
        high = [bm.verts.new(p) for p in (c, c + a, c + a + d, c + d)]
        bm.faces.new(low)
        bm.faces.new(high)
        for i in range(4):
            bm.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]))
        add("roof", bm, slope)
    # The wing at the right, its roof falling towards us.
    prism([(39, 32), (52.4, 32), (52.4, 46), (39, 46)], -5, 0, front, 0.15)
    windows([(42.0, 36.4), (47.0, 36.4)], 2.8, 3.6, 0)
    prism([(39, 25), (47.2, 25), (53.4, 33.4), (39, 33.4)], -1, 1.0, stuff("tiles", (24, 19.2), (0.95, 0.8, 0.95), 0, (0, 0), 0.6), 0.15)
    prism(rect(39, 33.2, 53.8, 34.3), -1, 1.4, edge, 0.15)
    # The house at the left: its side in the shade, its front, its roof falling to the left.
    prism([(3.8, 25.0), (9.6, 33.6), (11.6, 34.0), (11.6, 46.0), (9.0, 45.4), (4.4, 38.4)], -5, -0.6, shade, 0.1)
    prism([(11.0, 33.0), (21.6, 25.6), (24, 25.6), (24, 46.0), (11.0, 46.0)], -5, 0, front, 0.15)
    windows([(12.6, 37.0), (17.4, 37.0)], 2.8, 3.6, 0)
    roof((15.6, 16.4), (6.8, 9.8), (-13.2, 8.0), 1.6)
    prism([(1.7, 24.2), (2.7, 23.6), (9.8, 33.6), (22.6, 25.8), (23.0, 27.2), (9.4, 35.4)], -1, 1.9, edge, 0.15)
    # The tall house: its side, its front with three rows of windows, its roof's left slope and the right one's edge.
    prism([(15.2, 10.0), (24.4, 21.0), (24.4, 48.8), (21.2, 47.8), (21.2, 25.6), (15.2, 17.0)], -5, 1.0, shade, 0.1)
    prism([(24.0, 22.0), (32.0, 13.0), (40.8, 20.8), (40.8, 48.8), (24.0, 48.8)], -5, 2.4, front, 0.2)
    windows([(x, y) for x in (27.0, 34.4) for y in (22.8, 30.2, 37.6)], 3.4, 4.0, 2.4)
    roof((22.6, 1.4), (9.2, 12.2), (-8.6, 8.8), 3.6)
    prism([(21.9, 1.2), (24.2, 1.2), (42.4, 20.2), (41.6, 22.4), (40.0, 21.9), (31.6, 13.8)], 1, 4.4, edge, 0.2)
    prism([(13.4, 10.7), (14.3, 9.9), (23.4, 22.0), (31.8, 13.0), (32.6, 14.4), (23.0, 24.2)], 1, 4.0, edge, 0.15)


# The statement's coins, measured on the original: each one's middle and radius in the board's pixels.
COINS = [(144, 157, 10.5), (122, 174, 9.5), (142, 174, 9.5), (127, 193, 12), (85, 200, 12.8), (63, 243, 13), (163, 194, 15), (171, 175, 11.5), (173, 135, 8), (215, 139, 10.5), (212, 161, 10.5),
         (127, 238, 15.4), (148, 240, 14.6), (220, 220, 17.6), (185, 250, 14.6), (163, 262, 15.4), (198, 269, 17), (246, 236, 13.6), (250, 252, 13.6), (254, 288, 14.4), (142, 300, 16), (154, 311, 14), (108, 336, 14.6),
         (156, 336, 14.4), (138, 352, 13), (210, 315, 17.6), (213, 338, 16), (276, 352, 16.4)]
STACK, STACK_HIGH, STACK_COINS = (190, 214, 12.2), 84, 15
CHEST = (322, 330)      # where its near lower corner stands


def finance():
    """Seen from HIGH degrees up, without perspective."""
    import random
    rnd = random.Random(23)
    HIGH = math.radians(58)
    x0, y0, x1, y1 = BOX
    sc = bpy.context.scene
    scene(((x0 + x1) / 2, (y0 + y1) / 2), sun=3.6, sky=0.55)
    eye = sc.camera
    eye.data.type, eye.data.ortho_scale, eye.data.shift_x, eye.data.shift_y = "ORTHO", max(x1 - x0, y1 - y0), 0, 0
    look = Vector((0, math.cos(HIGH), -math.sin(HIGH)))
    eye.location, eye.rotation_euler = Vector(((x0 + x1) / 2, 0, 0)) - look * 900, look.to_track_quat("-Z", "Y").to_euler()
    eye.data.clip_end = 3000
    middle = (y0 + y1) / 2
    ground = lambda x, y, z=0.0: Vector((x, (middle - y - z * math.cos(HIGH)) / math.sin(HIGH), z))
    for o in sc.objects:
        if o.type == "LIGHT":
            o.rotation_euler = Vector((0.75, -0.35, -0.62)).to_track_quat("-Z", "Y").to_euler()

    def block(at, along, across, high, material, low=0.0, lean=0.0):
        """A box on its lower corner at, its sides the vectors along and across."""
        bm = bmesh.new()
        a, b = Vector((*along, 0)), Vector((*across, 0))
        foot = [Vector((at[0], at[1], low)) + v for v in (Vector(), a, a + b, b)]
        out = b.normalized() * lean
        v = [bm.verts.new(p) for p in foot] + [bm.verts.new(p + Vector((0, 0, high - low)) + out) for p in foot]
        for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in f])
        return add("block", bm, material)
    grey = lambda k, up=False: wood((k, k, k), up)
    block((-60, -330), (560, 0), (0, 660), 0, plain("table", (92, 80, 66), 0.9), -6)
    faces = [stuff(n, (2, 2), (3.0, 2.3, 1.5), 0, (-1, -1), 0.09, 0.5) for n in ("coin_a", "coin_b")]

    def coin(at, r, tilt=0.0, way=0.0, thick=0.17):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=1, radius2=1, depth=thick)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4], offset=0.03, segments=2, affect="EDGES")
        o = add("coin", bm, rnd.choice(faces))
        o.scale = (r, r, r)
        o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(way, 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(r, 4)
    for k, (x, y, r) in enumerate(COINS):
        # They lie on each other, leaning towards us: the original's are nearly round.
        near = sum(1 for (u, v, q) in COINS[:k] if math.hypot(x - u, y - v) < r + q - 1)
        coin(ground(x, y, 2 + 2.6 * near), r, math.radians(rnd.uniform(6, 14)) if near else 0, rnd.uniform(-0.5, 0.5))
    for k in range(STACK_COINS):
        z = STACK_HIGH / math.cos(HIGH) * k / STACK_COINS
        p = ground(STACK[0], STACK[1])
        coin(p + Vector((rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2), z + 1)), STACK[2], 0, 0, STACK_HIGH / math.cos(HIGH) / STACK_COINS / STACK[2] * 0.9)
    # The chest: its long side runs up and to the left from its near corner, its lid open behind its right side.
    corner = ground(*CHEST, 0)
    long_, short = Vector((-86, 208, 0)), Vector((132, 40, 0))
    high, wall = 218, 7
    n_long, n_short = long_.normalized(), short.normalized()
    side = lambda at, along, across, up=high: [block(at, along, across, up * (i + 1) / 3 - 1.2, grey(rnd.uniform(0.6, 0.78)), up * i / 3) for i in range(3)]
    side(corner, long_.xy, (n_short * wall).xy)
    side(corner + short - n_short * wall, long_.xy, (n_short * wall).xy)
    side(corner, short.xy, (n_long * wall).xy)
    side(corner + long_ - n_long * wall, short.xy, (n_long * wall).xy)
    rim = grey(2.4)
    for k, (at, a, b) in enumerate(((corner, long_, n_short * (wall + 2)), (corner + short - n_short * (wall + 2), long_, n_short * (wall + 2)), (corner, short, n_long * (wall + 2)), (corner + long_ - n_long * (wall + 2), short, n_long * (wall + 2)))):
        block(at - n_short - n_long, a.xy, b.xy, high + 3 + 0.4 * k, rim, high)
    block(corner + short + n_short * 2, long_.xy, (n_short * 6).xy, high + 96, grey(0.8), high + 4, 50)
    iron = plain("iron", (52, 46, 42), 0.5)
    for u in (0.12, 0.86):
        block(corner + long_ * u - n_short * 1.4, (n_long * 12).xy, (n_short * 1.6).xy, high + 4, iron)
    for _ in range(170):
        u, v = rnd.uniform(0.07, 0.93), rnd.uniform(0.12, 0.88)
        heap = 24 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)
        p = corner + long_ * u + short * v
        coin(Vector((p.x, p.y, high - 62 + heap + rnd.uniform(0, 5))), rnd.uniform(12, 14.5), math.radians(rnd.uniform(0, 34)), rnd.uniform(0, 6.28))
    block(corner + long_ * 0.03 + short * 0.05, (long_ * 0.94).xy, (short * 0.9).xy, high - 68, plain("gold", (150, 110, 50), 0.5))
    # The book, a thick one, at the upper left.
    at, a, b = ground(16, 176), Vector((186, 44, 0)), Vector((-32, 118, 0))
    leather, leaves = plain("leather", (58, 40, 30), 0.7), plain("leaves", (196, 180, 150), 0.9)
    block(at, a.xy, b.xy, 4, leather)
    block(at + a * 0.0 + b * 0.02, (a * 0.985).xy, (b * 0.96).xy, 36, leaves, 4)
    block(at - Vector((0, 1, 0)), (a * 1.01).xy, (b * 1.01).xy, 41, leather, 36)


# --- The first help's parrot ----------------------------------------------------------------------

RED, DEEP, YELLOW, OLIVE, BLUE, NIGHT = (206, 24, 20), (120, 12, 14), (232, 176, 18), (150, 118, 14), (26, 74, 168), (22, 30, 96)
IVORY, SKIN, BLACK, LEG = (226, 214, 190), (232, 224, 212), (26, 24, 26), (74, 60, 44)


def curve(points, n):
    """n + 1 rows through the points, bent smoothly (Catmull and Rom)."""
    import numpy as np
    p = np.array(points, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(p) - 1, n + 1):
        i = min(int(t), len(p) - 2)
        u, a, b, c, d = t - i, *q[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


class Tube:
    """A body round a bent line: points are (x, y, z, half its width across the picture, half its depth)."""

    def __init__(self, points, n=48):
        self.rows, self.n = curve(points, n), n

    def at(self, t, a):
        """The point on it at t of its length and the angle a round it (pi / 2 faces the eye, 0 is its right hand side
        going along it, up in the picture for a line that runs right), and the way along it."""
        import numpy as np
        k = min(max(t, 0), 1) * self.n
        i = min(int(k), self.n - 1)
        r = self.rows[i] * (1 - k + i) + self.rows[i + 1] * (k - i)
        lo, hi = self.rows[max(i - 1, 0)], self.rows[min(i + 2, self.n)]
        way = Vector((hi[0] - lo[0], lo[1] - hi[1], 0)).normalized()
        side = Vector((-way.y, way.x, 0))
        return Vector((r[0], -r[1], r[2])) + side * (r[3] * math.cos(a)) + Vector((0, 0, r[4] * math.sin(a))), way, side

    def mesh(self, material, rough=None, round_=48):
        bm = bmesh.new()
        rings = []
        for i in range(self.n + 1):
            ring = []
            for j in range(round_):
                a = 2 * math.pi * j / round_
                p, way, side = self.at(i / self.n, a)
                if rough:
                    d = rough(i / self.n, a)
                    p += side * (d * math.cos(a)) + Vector((0, 0, d * math.sin(a)))
                ring.append(bm.verts.new(p))
            rings.append(ring)
        for i in range(self.n):
            for j in range(round_):
                bm.faces.new((rings[i][j], rings[i][(j + 1) % round_], rings[i + 1][(j + 1) % round_], rings[i + 1][j]))
        bm.faces.new(rings[0]), bm.faces.new(rings[-1])
        o = add("tube", bm, material)
        for f in o.data.polygons:
            f.use_smooth = True
        return o


class Feathers:
    """Many feathers in one mesh, each with its own colour; the vane's hairs are in its picture (UV: along the vane's
    hairs, and across it)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv, self.tint = self.bm.loops.layers.uv.new("lay"), self.bm.loops.layers.float_color.new("tint")

    def one(self, base, way, up, long_, wide, colour, camber=0.18, bend=0.0, tip=0.5, lift=0.0):
        """From base along way, up the side it shows; tip: how much of it its round end takes."""
        way = way.normalized()
        across = up.cross(way).normalized()
        up = way.cross(across)
        n, m = 14, 6
        col = [(c / 255) ** 2.2 for c in colour]
        grid = []
        for i in range(n + 1):
            t = i / n
            w = wide / 2 * (0.55 + 0.45 * min(t / 0.4, 1)) * (1.0 if t < 1 - tip else math.sqrt(max(1 - ((t - 1 + tip) / tip) ** 2, 0.0)) + 0.02)
            row = []
            for j in range(m + 1):
                s = 2 * j / m - 1
                p = base + way * (long_ * t) + across * (w * s + bend * long_ * t * t) + up * (lift * t - camber * w * s * s + 0.05 * wide * (abs(s) < 0.1))
                row.append((self.bm.verts.new(p), (long_ * t - 0.9 * abs(w * s), w * s), t, s))
            grid.append(row)
        for i in range(n):
            for j in range(m):
                q = (grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])
                f = self.bm.faces.new([v[0] for v in q])
                f.smooth = True
                for loop, (_, uv, t, s) in zip(f.loops, q):
                    loop[self.uv].uv = uv
                    k = (0.62 + 0.5 * t) * (1 - 0.18 * abs(s) ** 3) * (0.86 if abs(s) < 0.05 else 1)
                    loop[self.tint] = (*[c * k for c in col], 1)

    def done(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        shader = n["Principled BSDF"]
        shader.inputs["Roughness"].default_value, shader.inputs["Specular IOR Level"].default_value = 0.5, 0.3
        tint = n.new("ShaderNodeVertexColor")
        tint.layer_name = "tint"
        where, hairs, bump, mix = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexWave"), n.new("ShaderNodeBump"), n.new("ShaderNodeMix")
        hairs.inputs["Scale"].default_value, hairs.inputs["Distortion"].default_value = 1.25, 2.5
        l.new(where.outputs["UV"], hairs.inputs["Vector"])
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.24
        l.new(tint.outputs["Color"], mix.inputs["A"])
        l.new(hairs.outputs["Color"], mix.inputs["B"])
        l.new(mix.outputs["Result"], shader.inputs["Base Color"])
        bump.inputs["Distance"].default_value = 0.10
        l.new(hairs.outputs["Fac"], bump.inputs["Height"])
        l.new(bump.outputs["Normal"], shader.inputs["Normal"])
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)


def inside(x, y, outline):
    odd = False
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            odd = not odd
    return odd


FACE = [(14.2, 6.2), (16.0, 4.6), (19.4, 4.2), (22.2, 6.2), (23.2, 10), (22.4, 14), (20.6, 17.6), (18.4, 17.4), (16.2, 14.2), (14.2, 11.6)]
GOLD = [(34.5, 24.5), (41, 22.6), (52, 22.8), (57, 25.6), (58.2, 30), (56.5, 33.4), (51, 35.2), (43, 32.4), (35, 30.4)]


def parrot():
    """The scarlet macaw from its left side, leaning forward on its branch, at the original's places (pixels from the
    board's x 315)."""
    import random
    from mathutils import noise
    rnd = random.Random(61)
    scene((52, 40), sun=3.4, sky=0.9)
    vary = lambda c, k=0.13: tuple(v * (1 + rnd.uniform(-k, k)) for v in c)
    body = Tube([(9.5, 6.0, 0, 2.2, 2.5), (13.5, 7.6, 0, 6.0, 5.5), (19, 9.6, 0, 7.9, 7.2), (25.5, 13.2, 0, 8.6, 8.4), (33, 17.5, 0, 11.6, 10.2), (42, 22.5, 0, 11.4, 10.4), (52, 28.5, 0, 8.6, 8.6), (62, 35, 0, 5.6, 5.5),
                 (72, 43, 0, 3.0, 3.0)])
    body.mesh(plain("skin", (96, 12, 12), 0.8))
    # The wing on the far side: its shoulder stands up behind the back.
    far = Tube([(29, 9.5, -7, 2.0, 2), (35, 7.6, -7, 4.4, 4), (43, 7.0, -7, 5.2, 4.5), (52, 10.8, -7, 6.0, 4.5), (60, 17.5, -7, 5.6, 4), (67, 23.5, -7, 3.8, 3), (72, 27, -7, 2, 2)])
    far.mesh(plain("far", (70, 10, 10), 0.8))
    near = Tube([(26, 19.5, 6, 2.5, 2), (31, 20, 7, 7.0, 4.5), (39, 21.4, 8, 9.2, 5.5), (48, 25.2, 8, 9.0, 5.5), (57, 30.4, 7.0, 7.0, 4.3), (65, 35.4, 4.5, 4.4, 3.0), (72, 39.5, 2, 1.5, 1.5)])
    near.mesh(plain("near", (80, 14, 14), 0.8))

    out = Feathers()
    def coat(tube, t0, t1, rows, long_, wide, paint, spread=1.0, a0=0.06, a1=0.94, lift=0.35):
        """Rows of feathers over the side of tube that is seen, each row under the one before it."""
        for r in range(rows):
            t = t0 + (t1 - t0) * (r + 0.5 * rnd.random() * 0.4) / rows
            p0, _, side = tube.at(t, 0)
            p1, _, _ = tube.at(t, math.pi)
            deep = tube.at(t, math.pi / 2)[0].z - p0.z
            girth = math.pi * math.sqrt(((p0 - p1).length / 2) ** 2 / 2 + deep ** 2 / 2)
            size = long_ * (0.8 + 0.4 * r / rows)
            count = max(int(girth / (wide * 0.62)), 3)
            for c in range(count):
                a = math.pi * (a0 + (a1 - a0) * (c + (0.5 if r % 2 else 0) + rnd.uniform(-0.12, 0.12)) / count)
                # Along the body's own side, which swells and narrows under it.
                p, _, side = tube.at(t, a)
                way = (tube.at(min(t + 0.05, 1), a)[0] - tube.at(t, a)[0]).normalized() if t < 0.94 else tube.at(t, a)[1]
                up = (side * math.cos(a) + Vector((0, 0, math.sin(a) + 0.15)))
                up = (up - way * up.dot(way)).normalized()
                colour = paint(p.x + way.x * size * 0.6, -(p.y + way.y * size * 0.6), a)
                if colour is None:
                    continue
                # Out from the middle of the side to its edges, as they grow.
                turn = -spread * 9 * math.cos(a) + rnd.uniform(-5, 5)
                out.one(p + up * 0.05, Matrix.Rotation(math.radians(-turn), 3, up) @ way, up, size * rnd.uniform(0.92, 1.08), wide * rnd.uniform(0.92, 1.1), vary(colour), lift=lift)

    def long(points0, points1, z0, z1, wide, colours, bend=0.0):
        """A fan of flight feathers from between points0 to between points1 (x, y)."""
        n = len(colours)
        for i, colour in enumerate(colours):
            k = i / max(n - 1, 1)
            a = curve(points0, 40)[int(round(k * 40))]
            b = curve(points1, 40)[int(round(k * 40))]
            base, tip = Vector((a[0], -a[1], z0 + 0.10 * i)), Vector((b[0], -b[1], z1 + 0.16 * i))
            way = tip - base
            out.one(base, way, Vector((0.05, 0.1, 1)), way.length, wide * rnd.uniform(0.95, 1.05), vary(colour, 0.10), camber=0.22, bend=bend, tip=0.22)

    blues = lambda n, a=BLUE, b=NIGHT: [tuple(p + (q - p) * i / max(n - 1, 1) for p, q in zip(a, b)) for i in range(n)]
    # The tail, the longest feather on top.
    long([(60, 37), (66, 38)], [(84.5, 52.5), (90, 57.5), (94.6, 62.4)], -3, -2.5, 3.0, blues(6, (30, 62, 150), (34, 60, 158)))
    long([(62, 34), (67, 39)], [(80, 49), (86, 54)], -2, -1.5, 3.2, blues(4, (150, 24, 26), (36, 66, 160)))
    # The far wing's flight feathers, and its coat.
    long([(60, 22), (64, 19)], [(79, 39.5), (84.5, 39.4), (89.4, 39.2)], -9, -8.5, 3.6, blues(7, NIGHT, (40, 60, 140)))
    long([(58, 24), (63, 18)], [(72, 33), (78, 31.5), (81, 30.0)], -7.6, -6.6, 4.0, blues(5, NIGHT, (52, 70, 130)))
    coat(far, 0.02, 0.90, 17, 5.2, 3.0, lambda x, y, a: (OLIVE if y < 22 + (x - 58) * 0.1 else YELLOW) if x > 57.5 + 0.35 * (18 - y) else RED if a < 1.25 else DEEP)
    # The body: red, dark underneath, blue where the wing's edge lies on it.
    coat(body, 0.0, 0.34, 17, 2.6, 1.7, lambda x, y, a: None if inside(x, y, FACE) or x < 13 and y > 7.5 else RED, 0.6, lift=0.25)
    coat(body, 0.32, 0.95, 22, 4.6, 2.7, lambda x, y, a: RED if x < 60 else (40, 70, 160))
    # The near wing: flight feathers in two fans, blue; then its coat over their roots.
    long([(41, 31), (50, 33)], [(52, 38.6), (61, 41.6), (69, 43.6)], 6.5, 7.0, 4.2, blues(8, (36, 52, 150), BLUE))
    long([(50, 32), (56, 27.5)], [(69, 43.4), (77, 44.2), (84.2, 43.0)], 7.2, 8.2, 4.4, blues(9, (24, 70, 170), (30, 96, 190)))
    long([(54, 31), (57, 27)], [(64, 41), (69, 38.5), (71, 35.5)], 9.0, 9.4, 4.6, blues(6, (30, 88, 182), (34, 110, 196)))
    long([(27, 26.4), (36, 31)], [(37, 32.6), (43, 34.8), (50, 37)], 7.0, 7.2, 2.8, blues(5, (36, 44, 140), (34, 56, 156)))

    def wing(x, y, a):
        if inside(x, y, GOLD):
            return YELLOW
        if x > 54 + 0.55 * (30 - y) or y > 31.5:
            return (34, 104, 190)
        return RED
    coat(near, 0.0, 0.80, 24, 4.2, 2.5, wing, 1.2)
    out.done("feathers")

    # The bare face with its rows of small feathers, the eye and the beak.
    face = Tube([(13.6, 8.6, 3.0, 2.6, 2.5), (16.4, 9.6, 3.6, 5.0, 4.2), (19.4, 11.2, 3.4, 6.2, 4.8), (22.6, 13.2, 2.6, 3.4, 4.0)], 30)
    face.mesh(plain("face", SKIN, 0.75))
    small = Feathers()
    for k in range(5):
        for i in range(9):
            t = i / 9
            x, y = 14.6 + 1.7 * k + 1.2 * t, 9.4 + 1.2 * k * 0.6 + t * (6.5 - abs(k - 2.4))
            small.one(Vector((x, -y, 8.55 - 0.02 * (x - 17) ** 2 - 0.045 * (y - 10) ** 2)), Vector((0.35, -1, -0.05)), Vector((0, 0, 1)), 1.1, 0.34, (176, 40, 34), lift=0.12)
    small.done("face")

    def ball(at, r, material, flat=1.0):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
        for v in bm.verts:
            v.co.z *= flat
            v.co += Vector((at[0], -at[1], at[2]))
        for f in bm.faces:
            f.smooth = True
        add("ball", bm, material)
    ball((17.4, 7.0, 7.4), 1.55, plain("lid", (150, 138, 126), 0.6), 0.55)
    ball((17.4, 7.0, 7.75), 1.2, plain("iris", (214, 190, 96), 0.2), 0.6)
    ball((17.3, 7.0, 8.15), 0.75, plain("pupil", (8, 8, 8), 0.05), 0.6)
    horn = Tube([(13.8, 9.6, 1, 3.4, 3.6), (11.0, 9.8, 1, 3.4, 3.5), (8.9, 12.0, 1, 2.9, 3.0), (8.8, 15.4, 1, 2.4, 2.3), (10.0, 18.4, 1, 1.5, 1.4), (11.6, 21.0, 1, 0.25, 0.3)], 40)
    horn.mesh(plain("beak", IVORY, 0.28))
    chin = Tube([(18.6, 17.0, 0.6, 1.6, 3.0), (16.0, 16.4, 0.6, 2.9, 3.0), (13.6, 15.8, 0.6, 2.5, 2.4), (12.3, 13.8, 0.6, 1.2, 1.4)], 24)
    chin.mesh(plain("chin", BLACK, 0.3))

    # Its legs and toes.
    leg = plain("leg", LEG, 0.7)
    for dx, z in ((0, 4), (4.6, -3)):
        Tube([(45.5 + dx, 33, z, 2.0, 2.0), (45.2 + dx, 38, z, 1.5, 1.5), (45.4 + dx, 43.2, z, 1.3, 1.4)], 12).mesh(leg)
        for k, (tx, ty) in enumerate(((-3.2, 0.4), (-0.6, 1.8), (2.6, 2.6))):
            x, y = 45.4 + dx, 43.4
            Tube([(x, y - 0.4, z + 0.6, 1.1, 1.1), (x + tx * 0.7, y + ty * 0.5, z + 2.6, 1.0, 0.9), (x + tx, y + ty + 2.4, z + 3.6, 0.85, 0.8), (x + tx * 1.05, y + ty + 4.4, z + 3.2, 0.25, 0.3)], 14).mesh(leg)

    # The branch and the post it sits on, in their bark.
    bark = bpy.data.materials.new("bark")
    bark.use_nodes = True
    n, l = bark.node_tree.nodes, bark.node_tree.links
    shader = n["Principled BSDF"]
    shader.inputs["Roughness"].default_value, shader.inputs["Specular IOR Level"].default_value = 0.85, 0.15
    hue = n.new("ShaderNodeVertexColor")
    hue.layer_name = "bark"
    l.new(hue.outputs["Color"], shader.inputs["Base Color"])

    def log(points, seed, long_):
        def ridges(t, a):
            p = Vector((math.cos(a) * 3.1 + seed, math.sin(a) * 3.1, t * long_ / 11))
            deep = noise.fractal(p, 0.8, 2.1, 4)
            crack = 1 - abs(noise.noise(Vector((p.x * 1.7, p.y * 1.7, p.z * 0.8))))
            return (0.75 * deep - 1.5 * max(crack - 0.80, 0) / 0.2) * min(min(t, 1 - t) / 0.05, 1)
        o = Tube(points, 260).mesh(bark, ridges, 220)
        me = o.data
        hues = me.color_attributes.new("bark", "FLOAT_COLOR", "POINT")
        for i, v in enumerate(me.vertices):
            t, a = (i // 220) / 260, 2 * math.pi * (i % 220) / 220
            d = ridges(t, a)
            green = max(noise.noise(Vector((t * long_ / 4, a * 1.3, seed))), 0)
            k = min(max(0.62 + 0.5 * d, 0.12), 1.25)
            c = (132 + 14 * green, 84 + 34 * green, 46 + 4 * green)
            hues.data[i].color = (*[(q * k / 255) ** 2.2 for q in c], 1)
    log([(23.8, 42.6, -2, 4.6, 4.6), (25.0, 43.4, -2, 5.6, 5.6), (36, 49.4, -2, 6.2, 6.2), (52, 55.6, -2, 6.4, 6.4), (70, 61.6, -2, 6.0, 6.0), (83.6, 66.2, -2, 4.8, 4.8), (85, 66.7, -2, 3.8, 3.8)], 3.0, 66)
    log([(60.5, 58, -4.5, 6.4, 6), (60.3, 74, -4.5, 6.6, 6), (59.6, 97, -4.5, 6.6, 6)], 9.0, 38)


# --- The book's inkwell ---------------------------------------------------------------------------

# The quill's shaft, and how far its vane reaches over and under it, at places of its length from the tip.
SHAFT = [(0.5, 2.6), (14, 6.6), (40, 17), (64, 31), (84, 46), (101, 63.5), (114, 82), (126.5, 98)]
VANE = [(0.0, 0.2, 0.3), (0.06, 1.9, 3.2), (0.18, 6.4, 8.5), (0.32, 13.0, 15.5), (0.45, 16.0, 19.0), (0.56, 17.5, 20.5), (0.64, 15.0, 19.0), (0.71, 10.0, 12.0), (0.78, 7.5, 9.5), (0.83, 4.0, 6.0), (0.86, 0.0, 0.0)]


def quill():
    """The book's ink (INFOVIEW's FassPos): a round pot in a cracked blue and white glaze, seen from above and in front,
    and a black feather with a white shaft leaning out of it to the upper left."""
    import random
    import numpy as np
    from mathutils import noise
    rnd = random.Random(13)
    scene((80, 73), sun=3.0, sky=0.6)
    eye = bpy.context.scene.camera.data
    eye.type, eye.ortho_scale = "ORTHO", max(BOX[2] - BOX[0], BOX[3] - BOX[1])      # no perspective: the pot is deep
    up = math.radians(50)       # how high over the table it is seen from
    mid, foot, tall = 123.0, 123.5, 1.14
    turn = Matrix(((1, 0, 0), (0, math.sin(up), math.cos(up)), (0, -math.cos(up), math.sin(up))))
    stand = lambda x, y, z: Vector((mid, -foot, -40)) + turn @ Vector((x, y, z * tall))

    def lathe(profile, material, colour=None, round_=160):
        bm = bmesh.new()
        tint = bm.loops.layers.float_color.new("tint")
        rows = curve([(r, z, 0) for r, z in profile], (len(profile) - 1) * (24 if colour is glaze else 6))
        rings = [[(bm.verts.new(stand(r * math.cos(a), r * math.sin(a), z)), r, a, z) for a in (2 * math.pi * k / round_ for k in range(round_))] for r, z, _ in rows]
        for a, b in zip(rings, rings[1:]):
            for k in range(round_):
                q = (a[k], a[(k + 1) % round_], b[(k + 1) % round_], b[k])
                f = bm.faces.new([v[0] for v in q])
                f.smooth = True
                for loop, (_, r, t, z) in zip(f.loops, q):
                    loop[tint] = (*(colour(r, t, z) if colour else (1, 1, 1)), 1)
        me = bpy.data.meshes.new("pot")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(material)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("pot", me))

    # The glaze: patches of pale blue, white and a warm grey, each with its own lean of colour, thin dark cracks
    # between them, bluer where it ran thick at the foot.
    seeds = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(-2, 46), rnd.random()) for _ in range(120)]
    lin = lambda c: tuple((v / 255) ** 2.2 for v in c)
    glazes = [(128, 152, 182), (118, 146, 176), (146, 160, 180), (134, 132, 130), (108, 138, 166), (130, 126, 120), (156, 166, 180), (118, 146, 178)]

    def glaze(r, t, z):
        bend = noise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, z / 9))) * 2.5
        far = sorted((math.hypot(min(abs(t - a), 2 * math.pi - abs(t - a)) * 30, (z - b + bend) * 1.0), k) for a, b, k in seeds)
        crack = min((far[1][0] - far[0][0]) / 0.75, 1)
        c = glazes[int(far[0][1] * len(glazes))]
        low = min(max((17 - z) / 13, 0), 1)
        c = [v * (1 - 0.55 * low) + w * 0.55 * low for v, w in zip(c, (36, 74, 118))]
        n = 1 + 0.16 * noise.fractal(Vector((math.cos(t) * 9, math.sin(t) * 9, z / 3)), 1, 2, 4)
        return lin([min(v * n, 255) * (0.42 + 0.58 * crack) for v in c])

    def shiny(name, rough, coat):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Roughness"].default_value, s.inputs["Coat Weight"].default_value, s.inputs["Coat Roughness"].default_value = rough, coat, 0.08
        t = m.node_tree.nodes.new("ShaderNodeVertexColor")
        t.layer_name = "tint"
        m.node_tree.links.new(t.outputs["Color"], s.inputs["Base Color"])
        return m
    pot = shiny("glaze", 0.4, 0.3)
    lathe([(8, 0), (24, 0.5), (30.5, 7), (35, 17), (36.8, 28), (35.4, 37), (31.6, 43), (28.6, 45.6), (28.2, 48.4), (27.0, 50.4), (25.2, 50.2), (23.4, 47.5), (22.8, 42), (22.6, 30)], pot, glaze, 900)
    lathe([(0.01, 41.4), (12, 41.4), (23.4, 41.6)], shiny("ink", 0.08, 0.0), lambda r, t, z: lin((8, 12, 13)))

    # The feather: every hair of its vane a narrow ribbon out from the shaft and along it, in tufts that part from each
    # other here and there.
    n = 400
    way = curve([(x, y, 0) for x, y in SHAFT], n)[:, :2]
    heights = np.interp(np.linspace(0, 1, n + 1), [0, 0.5, 1], [34, 30, 6])
    shaft = Tube([(x, y, z, r, r) for (x, y), z, r in zip(SHAFT, (34, 33.5, 32.5, 31, 27, 21, 13, 5), (0.35, 0.55, 0.8, 1.05, 1.25, 1.45, 1.6, 1.6))], 120)
    shaft.mesh(plain("shaft", (206, 204, 198), 0.4))
    Tube([(126, 97.2, 5.4, 1.55, 1.5), (127.9, 101.4, 4.6, 1.35, 1.3), (129.4, 106.5, 3.6, 0.8, 0.8)], 12).mesh(plain("nib", (46, 42, 40), 0.4))
    bm = bmesh.new()
    tint = bm.loops.layers.float_color.new("tint")
    places, over_, under_ = zip(*VANE)
    for side, reach in ((1, over_), (-1, under_)):
        tuft, left, back = 1.0, 0, 0.0
        for i in range(3 * n):
            t = i / (3 * n)
            if t > places[-1]:
                break
            if left <= 0:
                left, tuft, back = rnd.randint(14, 60), rnd.uniform(0.86, 1.05) if rnd.random() < 0.85 else rnd.uniform(0.7, 0.86), rnd.uniform(-3, 3)
            left -= 1
            k = t * n
            j = min(int(k), n - 1)
            p = way[j] + (way[j + 1] - way[j]) * (k - j)
            d = way[max(j - 3, 0)] - way[min(j + 4, n)]
            d = d / np.hypot(*d)                       # towards the tip
            out = np.array([d[1], -d[0]]) * -side      # away from the shaft
            if (out[1] < 0) != (side > 0):
                out = -out
            long_ = np.interp(t, places, reach) * tuft * rnd.uniform(0.90, 1.05) * 1.12
            if long_ < 0.6:
                continue
            lean = math.radians(36 + back)
            z = heights[j]
            shade = rnd.uniform(0.7, 1.3)
            rows = []
            for s in range(9):
                u = s / 8
                a = lean + math.radians(16) * u          # the hairs bend towards the tip
                q = p + (out * math.sin(math.pi / 2 - a + math.radians(18)) + d * math.cos(math.pi / 2 - a + math.radians(18))) * long_ * u
                w = 0.30 * (1 - 0.6 * u ** 2)
                h = z + 1.4 * math.sin(u * 2.2) * (1 if side > 0 else 0.7) - 2.2 * u * u + rnd.uniform(-0.05, 0.05)
                rows.append([bm.verts.new((q[0] + d[0] * w * e, -(q[1] + d[1] * w * e), h + 0.12 * e)) for e in (-1, 1)])
            for s, (a, b) in enumerate(zip(rows, rows[1:])):
                f = bm.faces.new((a[0], a[1], b[1], b[0]))
                f.smooth = True
                for loop in f.loops:
                    v = shade * (1 - 0.3 * s / 8)
                    loop[tint] = (0.0055 * v, 0.0065 * v, 0.0075 * v, 1)
    me = bpy.data.meshes.new("vane")
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(shiny("vane", 0.42, 0.0))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("vane", me))


THINGS = {"castle": castle, "factory": factory, "hold": hold, "shelf": shelf, "cabinet": cabinet, "houses": houses, "finance": finance, "parrot": parrot, "quill": quill}


def main():
    global TEXTURES, OUT, BOX, _boards
    TEXTURES, OUT, *wanted = sys.argv[sys.argv.index("--") + 1:]
    TEXTURES, OUT = os.path.abspath(TEXTURES), os.path.abspath(OUT)
    for name, box in (w.split("=") for w in wanted):
        BOX = [float(v) for v in box.split(",")]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _stuffs.clear()
        _boards = 7 * list(THINGS).index(name)
        THINGS[name]()
        render(name)


main()
