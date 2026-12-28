"""Subjects built in Blender code for the battle's symbols and controls (icons.json here, "build"),
added to tools/comfyui/icons/commands/build.py's (whose helpers and materials they use) by
battle_render.py before that folder's icon_render.py runs.

Symbols (BMENUX) lie in the xy plane about two units across, as the command icons do. The animated
or placed pieces (the wind rose, the switch and truce frames, the speed bar, the boarding swords, the
selection frame and the chart mark) are built in their frame's pixels, x right and y up from the
frame's middle, as the wheel is, so every frame of a sheet keeps one scale and centre.
"""
import math

import bmesh
import bpy
from mathutils import Vector

import build as B
import build_front as F
from build import M, box, cyl, slab, torus, uvsphere, place, from_bmesh, mat, arc_points


def MB(kind):
    """The battle pieces' own materials (beside build.M's)."""
    table = {
        "copper": dict(col="8a5a3c", rough=0.35, metal=0.5),
        "copper_shine": dict(col="d89c78", rough=0.4, emit=0.15),
        "maroon": dict(col="7a2018", rough=0.45, metal=0.2),
        "rose_gold": dict(col="ecc474", rough=0.3, metal=0.75),
        "rose_red": dict(col="a81408", rough=0.5),
        "rose_steel": dict(col="f2f5ff", rough=0.3, metal=0.2),
        "rose_steel_dark": dict(col="a4b0ea", rough=0.3, metal=0.2),
        "staff": dict(col="d6d2da", rough=0.35, metal=0.3),
        "cloth_white": dict(col="f0eee6", rough=0.7),
        "cloth_brown": dict(col="8a5530", rough=0.75),
        "truce_white": dict(col="c9cad0", rough=0.8),
        "truce_brown": dict(col="6e5028", rough=0.7),
        "shield_red": dict(col="d42a20", rough=0.4),
        "shield_yellow": dict(col="f0c828", rough=0.4),
        "screen_off": dict(col="181c24", rough=0.2),
        "screen_on": dict(col="5a5cf0", rough=0.2, emit=0.6),
        "led_red": dict(col="ff2a1a", rough=0.3, emit=1.5),
        "led_dim": dict(col="5a1810", rough=0.4),
        "olive": dict(col="658524", rough=1.0, emit=1.0),
        "green1": dict(col="389712", rough=1.0, emit=1.0),
        "green2": dict(col="0caa00", rough=1.0, emit=1.0),
        "green3": dict(col="3cd230", rough=1.0, emit=1.0),
        "green4": dict(col="69fa5d", rough=1.0, emit=1.0),
        "mark": dict(col="ffd820", rough=0.3, metal=0.5, emit=0.4),
    }
    m = mat(kind, **table[kind])
    if kind in ("olive", "green1", "green2", "green3", "green4"):
        # The speed bar's fill keeps the original's own greens: it shines by itself and takes no light.
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0, 0, 0, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    return m


def closed_tube(points, r, material, segs=6, name="ring"):
    """A round line through 3D points, closed into a loop (faceted: segs sides round it)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = max(0, segs // 4 - 1)
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2] if len(p) > 2 else 0.0, 1)
    sp.use_cyclic_u = True
    return B._curve_to_mesh(cu, name, material)


# --- BMENUX symbols ------------------------------------------------------------------------------

def corners(material="red"):
    """BMENUX 0, select: four L-shaped corners of a square."""
    out = []
    a, t, n = 1.0, 0.22, 0.62
    for sx in (1, -1):
        for sy in (1, -1):
            pts = [(a, a), (a - n, a), (a - n, a - t), (a - t, a - t), (a - t, a - n), (a, a - n)]
            pts = [(x * sx, y * sy) for x, y in pts]
            if sx * sy < 0:
                pts.reverse()
            out.append(slab(pts, 0.24, 0.05, M(material), name="corner"))
    return out


def shield():
    """BMENUX 2, guard: a heater shield quartered red and yellow under a light cross, in a steel rim."""
    def outline(scale):
        pts = [(-0.85, 1.0), (0.85, 1.0)]
        pts += [(0.85 * math.cos(math.radians(a)) * 1.0, 0.25 + 1.2 * math.sin(math.radians(a)))
                for a in (-12, -30, -50, -70)]
        pts += [(0.0, -1.05)]
        pts += [(-x, y) for x, y in reversed(pts[2:-1])]
        return [(x * scale, y * scale + (1 - scale) * 0.0) for x, y in pts]
    out = [slab(outline(1.0), 0.18, 0.05, M("steel"), name="rim")]
    inner = outline(0.86)
    # The four quarters, cut from the inner outline by the cross.
    for qx, qy, col in ((-1, 1, "shield_red"), (1, 1, "shield_yellow"), (-1, -1, "shield_yellow"), (1, -1, "shield_red")):
        poly = clip_quarter(inner, qx, qy, 0.07)
        if len(poly) >= 3:
            o = slab(poly, 0.08, 0.02, MB(col), at=(0, 0, 0.16), name="quarter")
            out.append(o)
    out.append(box((0.12, 1.85, 0.1), at=(0, 0.0, 0.2), material=M("white"), bevel=0.02, name="cross"))
    out.append(box((1.5, 0.12, 0.1), at=(0, 0.3, 0.215), material=M("white"), bevel=0.02, name="cross"))
    return out


def clip_quarter(poly, qx, qy, gap):
    """The part of a polygon in one quarter (x * qx > gap, (y - 0.3) * qy > gap), by clipping against
    the two half planes (Sutherland-Hodgman)."""
    def clip(pts, inside, cut):
        out = []
        for i in range(len(pts)):
            p, q = pts[i - 1], pts[i]
            if inside(q):
                if not inside(p):
                    out.append(cut(p, q))
                out.append(q)
            elif inside(p):
                out.append(cut(p, q))
        return out

    def cut_x(p, q):
        x0 = gap * qx
        t = (x0 - p[0]) / (q[0] - p[0])
        return (x0, p[1] + t * (q[1] - p[1]))

    def cut_y(p, q):
        y0 = 0.3 + gap * qy
        t = (y0 - p[1]) / (q[1] - p[1])
        return (p[0] + t * (q[0] - p[0]), y0)
    pts = clip(poly, lambda p: p[0] * qx > gap, cut_x)
    pts = clip(pts, lambda p: (p[1] - 0.3) * qy > gap, cut_y)
    return pts


def grapple():
    """BMENUX 6, board: the grappling hook in the original's pixels, its shaft from the lower left, a steel
    collar and rod, and three claws: one curling back to the left, one down at the right, the dark one between."""
    steel, pale, dark, wood = F.P("9a9c9e", 0.35, 0.2), F.P("c4c6ca", 0.35, 0.2), F.P("4c4e50", 0.45, 0.2), F.P("8a7840", 0.6)
    return [F.bar((1.2, 21.2), (8.0, 14.4), 1.9, wood, 0.0, 1.3, "shaft"),
            F.stroke([(17.4, 6.2), (16.9, 9.4), (16.3, 13.6)], [2.4, 2.6, 0.7], dark, 0.0, 1.3, "claw"),
            F.bar((9.4, 13.0), (17.8, 4.6), 1.6, steel, 0.6, 1.2, "rod"),
            F.bar((7.0, 15.4), (10.2, 12.2), 3.6, pale, 1.2, 1.8, "collar"),
            F.stroke([(19.4, 5.4), (17.4, 3.2), (13.6, 2.4), (8.0, 3.8)], [3.0, 3.2, 2.9, 0.6], steel, 1.4, 1.6, "claw"),
            F.stroke([(18.0, 3.8), (20.5, 6.4), (21.1, 10.8), (19.3, 16.6)], [3.0, 3.2, 3.0, 0.6], pale, 1.6, 1.7, "claw")]


def ram_hammer(part="burst"):
    """BMENUX 7, ram: the hammer coming down to the right into a burst, in the original's pixels. Three layers:
    the burst (orange tongues round a red heart), the handle and the steel head across it."""
    if part == "handle":
        return [F.bar((1.6, 20.2), (11.4, 10.4), 2.7, F.P("a4622e", 0.6), 0.0, 1.6, "handle")]
    if part == "head":
        # Its long side runs down to the right, its faces square to the handle.
        light, grey, deep = F.P("eceef0", 0.35, 0.15), F.P("a8aaac", 0.4, 0.15), F.P("66686a", 0.45, 0.15)
        return [F.flat([(10.6, 3.6), (17.6, 10.6), (13.9, 14.3), (6.9, 7.3)], 2.4, grey, bevel=0.5, name="head"),
                F.flat([(10.4, 3.4), (12.1, 5.1), (8.4, 8.8), (6.7, 7.1)], 2.7, light, bevel=0.4, name="face"),
                F.flat([(16.2, 9.2), (17.8, 10.8), (14.1, 14.5), (12.5, 12.9)], 2.7, deep, bevel=0.4, name="face")]
    tongues = [(15.0, 2.2), (16.9, 6.4), (21.4, 0.8), (20.0, 7.8), (23.2, 11.2), (19.4, 13.2), (17.0, 13.6), (15.2, 21.2), (14.0, 15.6), (9.8, 16.6),
               (12.4, 12.8), (11.0, 8.0), (14.4, 7.8)]
    heart = [(15.3, 5.6), (16.7, 8.0), (18.9, 5.6), (18.7, 9.0), (20.8, 11.2), (18.0, 12.0), (16.2, 12.8), (15.2, 16.8), (13.4, 14.4), (11.4, 14.8),
             (13.0, 12.4), (12.4, 9.0), (14.6, 9.0)]
    return [F.flat(tongues, 0.6, F.P("f89808", 0.5), name="tongues"), F.flat(heart, 0.6, F.P("d02c08", 0.5), 0.6, name="heart")]


def cloth(w, h, waves, depth, material, bend=0.0):
    """A cloth w x h in the xz plane, its left edge on the pole at x = 0, waving waves times along
    its length by depth (flat-shaded quads, the low-poly look)."""
    bm = bmesh.new()
    nx, nz = 8, 4
    grid = []
    for i in range(nx + 1):
        col = []
        for j in range(nz + 1):
            x = w * i / nx
            z = -h * j / nz - bend * (i / nx) ** 2
            y = depth * math.sin(math.pi * waves * i / nx) * (i / nx) ** 0.6
            col.append(bm.verts.new((x, y, z)))
        grid.append(col)
    for i in range(nx):
        for j in range(nz):
            bm.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
    return from_bmesh(bm, "cloth", material)


def white_flag(material="cloth_white"):
    """BMENUX 9, flee: a white flag on a pole leaning to the right, the cloth flying out to the right."""
    out = [cyl(0.07, 2.1, at=(0, 0, 1.05), material=M("wood"), segs=8, name="pole")]
    out.append(uvsphere(0.1, at=(0, 0, 2.12), material=M("brass"), segs=8, rings=5))
    flag = cloth(1.25, 0.95, 1.2, 0.16, MB(material), bend=0.25)
    place(flag, at=(0.05, 0, 2.0))
    out.append(flag)
    for o in out:
        place(o, rot=(0, 28, 0))
        place(o, at=(-0.55, 0, -0.1))
        place(o, rot=(-90, 0, 0))
    return out


# --- The panel: the wind rose, the switch and the truce flags ------------------------------------

ROSE_FRAME = (45, 46)
ROSE_R = 18.2


def rose(lit=0):
    """BBIBX 2, the wind rose (45 x 46 px), after the original's: a thin ring banded in maroon and
    gold, a little point past it at each wind, eight blades lit gold on one side and maroon on the
    other, and an open boss (the sea shows through) in gold with a red band. Frame lit (1 to 8) shows
    the wind's blade in steel, (lit x 45) degrees clockwise from the top (BattleSim.rose_frame), 0 none."""
    out = []
    for k in range(8):
        # Clockwise from each wind: maroon to the middle, then gold.
        top = 90 - 45 * k
        out.append(torus(ROSE_R, 0.95, at=(0, 0, 1.6), material=MB("maroon"), segs=5, rsegs=6, arc=(top - 24, top), name="ring"))
        out.append(torus(ROSE_R, 0.95, at=(0, 0, 1.6), material=MB("rose_gold"), segs=5, rsegs=6, arc=(top - 45, top - 24), name="ring"))
        steel = lit and (k % 8) == (lit % 8)
        main = k % 2 == 0
        a = math.radians(top)
        half = 2.3 if steel else (2.1 if main else 1.75)
        kinds = ("rose_steel", "rose_steel_dark") if steel else ("rose_gold", "maroon")
        out += blade(ROSE_R + (1.9 if main or steel else 1.2), half, [MB(m) for m in kinds], a, 2.6 if steel else 2.2)
    out.append(torus(3.7, 0.6, at=(0, 0, 2.6), material=MB("rose_red"), segs=16, rsegs=5, name="band"))
    out.append(torus(2.75, 0.75, at=(0, 0, 2.9), material=MB("rose_gold"), segs=16, rsegs=5, name="boss"))
    return out


def blade(length, half, materials, angle, height):
    """A compass point from the boss out along angle, its ridge raised: the half on its left (seen from
    the middle) in materials[0], the other in materials[1]."""
    out = []
    for side, material in ((1, materials[0]), (-1, materials[1])):
        bm = bmesh.new()
        tip = bm.verts.new((length, 0, 0.6))
        base = bm.verts.new((3.2, 0, height))
        edge = bm.verts.new((4.8, half * side, 0.4))
        low = bm.verts.new((3.4, 0, 0.0))
        bm.faces.new([base, edge, tip])
        bm.faces.new([low, tip, edge])
        bm.faces.new([base, low, edge])
        bm.faces.new([base, tip, low])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = from_bmesh(bm, "blade", material)
        out.append(place(o, rot=(0, 0, math.degrees(angle)), at=(0, 0, 0.8)))
    return out


BUTTON_FRAME = (27, 27)


def polished(points):
    """A thin polished copper tube through a closed loop of points: the tube, and the light that runs
    along its upper left side."""
    shine = [(x - 0.3, y + 0.3, z + 0.95) for x, y, z in points]
    return [closed_tube(points, 1.05, MB("copper"), segs=8, name="frame"),
            closed_tube(shine, 0.3, MB("copper_shine"), segs=4, name="shine")]


def diamond_ring():
    """The switch's and the truce flags' frame (27 x 27 px): a thin polished copper tube round a square
    stood on its corner, the corners well rounded, as far out as the original's."""
    pts = []
    r, c = 6.6, 4.7
    for cx, cy, a0 in ((c, 0, 0), (0, c, 90), (-c, 0, 180), (0, -c, 270)):
        for k in range(6):
            a = math.radians(a0 - 45 + 90 * k / 5)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), 1.4))
    return polished(pts)


def switch(on=False):
    """BBIBX 15, the Computerkampf switch: the frame round a small computer that stands free in it, as
    the original's, its screen dark (off) or lit blue with the red light on (on)."""
    out = diamond_ring()
    out += [box((9.8, 3.8, 2.4), at=(0, -4.2, 1.2), material=M("beige"), bevel=0.35, name="case"),
            box((4.6, 1.4, 1.4), at=(0, -1.8, 0.8), material=M("beige_dark"), name="neck"),
            box((9.8, 7.2, 2.6), at=(0, 2.0, 1.5), material=M("beige"), bevel=0.45, name="bezel"),
            box((7.6, 5.0, 0.4), at=(0, 2.1, 2.85), material=MB("screen_on" if on else "screen_off"),
                bevel=0.1, name="screen"),
            box((1.3, 1.0, 0.4), at=(0.4, -4.1, 2.45), material=MB("led_red" if on else "led_dim")),
            box((1.3, 1.0, 0.4), at=(2.8, -4.1, 2.45), material=M("green")),
            box((3.0, 0.7, 0.3), at=(-2.9, -4.1, 2.45), material=M("beige_dark"))]
    return out


def truce(raised=False, mirrored=False):
    """BBIBX 3, a truce flag in the frame: its staff from the frame's left side up to the right, and the
    flag flying from the staff's upper end down to the right, waved: the brown one (frames 0 and 2) or
    the white one, larger (1 and 3). The enemy's, on the right of the panel, are mirrored (2 and 3)."""
    out = diamond_ring()
    k = 0.70710678
    along, fly = Vector((k, k, 0)), Vector((k, -k, 0))
    foot, length = Vector((-9.6, -1.9, 0)), 14.8
    staff = cyl(0.62, length, material=MB("staff"), segs=6, rot=(90, 0, -45), name="staff")
    middle = foot + along * (length / 2)
    out.append(place(staff, at=(middle.x, middle.y, 2.4)))
    top = foot + along * (length - 0.9)
    hoist, reach = (6.8, 8.6) if raised else (6.0, 8.2)
    out.append(flown(top, along, fly, hoist, reach, MB("truce_white" if raised else "truce_brown")))
    if mirrored:
        for o in out[2:]:
            for v in o.data.vertices:
                v.co.x = -v.co.x
            o.data.flip_normals()
    return out


def flown(top, along, fly, hoist, reach, material, waves=1.6, depth=1.5, sway=0.55):
    """A flag in the picture's plane, its hoist on the staff from top down against along, flying out
    along fly in waves: up and down for its light and shade, and a little along the staff, so that its
    edges wave too."""
    bm = bmesh.new()
    nx, nz = 10, 2
    grid = []
    for i in range(nx + 1):
        f = i / nx
        turn = 2 * math.pi * waves * f
        grid.append([bm.verts.new(top - along * (hoist * j / nz - sway * math.sin(turn) * min(1, 3 * f)) + fly * (0.3 + reach * f)
                                  + Vector((0, 0, 3.4 + depth * math.sin(turn + 0.6)))) for j in range(nz + 1)])
    for i in range(nx):
        for j in range(nz):
            bm.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(bm, "flag", material)


SPEED_FRAME = (73, 29)
# The speed bar's channel, measured on BBIBX 13's full frame: column, top and bottom of the fill, and
# each frame's last filled column (none for frame 0).
SPEED_CHANNEL = [(7, 7, 10), (12, 7, 12), (13, 8, 14), (15, 10, 18), (17, 13, 21), (19, 16, 22), (22, 19, 22),
                 (52, 19, 22), (53, 18, 22), (55, 16, 22), (57, 13, 21), (59, 11, 19), (61, 8, 14), (62, 8, 12),
                 (67, 7, 10)]
SPEED_FILL = [None, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40, 42, 45, 48, 51, 54, 57, 60, 63, 67]
SPEED_COLOURS = [(19, "olive"), (24, "green1"), (40, "green2"), (54, "green3"), (99, "green4")]


def _channel_at(x):
    """The channel's middle and half height at column x (pixels, y down), interpolated."""
    pts = SPEED_CHANNEL
    for (x0, t0, b0), (x1, t1, b1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            f = (x - x0) / float(x1 - x0) if x1 > x0 else 0
            t, b = t0 + (t1 - t0) * f, b0 + (b1 - b0) * f
            return (t + b + 1) / 2.0, (b + 1 - t) / 2.0
    t, b = (pts[0][1], pts[0][2]) if x < pts[0][0] else (pts[-1][1], pts[-1][2])
    return (t + b + 1) / 2.0, (b + 1 - t) / 2.0


def _px(x, y):
    """The frame's pixel (x right, y down from its top left) in the build's units (from its middle, y up)."""
    return x - SPEED_FRAME[0] / 2.0, SPEED_FRAME[1] / 2.0 - y


def speed(level=0):
    """BBIBX 13, the speed bar (73 x 29 px): a thin copper rim round a channel shaped as the original's,
    filled from the left end to the frame's column (olive up the left arm, then greens lighter to the
    right, as the original's) and open beyond it, so the sea shows through."""
    out = []
    xs = [7 + 0.5 * k for k in range(0, 2 * (68 - 7) + 1)]
    # The rim: round the channel's outline, out by off, its ends rounded.
    off = 1.6
    upper, lower = [], []
    for x in xs[::2]:
        mid, half = _channel_at(x)
        upper.append((x, mid - half - off))
        lower.append((x, mid + half + off))
    ends = []
    for x, side in ((68, 1), (7, -1)):
        mid, half = _channel_at(x)
        ends.append([(x + side * 2.2 * math.sin(math.radians(a)), mid - side * (half + off) * math.cos(math.radians(a)))
                     for a in (30, 60, 90, 120, 150)])
    loop = upper + ends[0] + list(reversed(lower)) + ends[1]
    out += polished([_px(x, y) + (1.6,) for x, y in loop])
    # The channel's fill, as strips one half column wide.
    last = SPEED_FILL[level] if level < len(SPEED_FILL) else None
    for x0, x1 in zip(xs, xs[1:]):
        m0, h0 = _channel_at(x0)
        m1, h1 = _channel_at(x1)
        if last is None or x0 >= last + 1:
            break
        kind = next(name for edge, name in SPEED_COLOURS if x0 < edge)
        quad = [_px(x0, m0 + h0 + 0.2), _px(x1, m1 + h1 + 0.2), _px(x1, m1 - h1 - 0.2), _px(x0, m0 - h0 - 0.2)]
        out.append(slab(quad, 0.6, 0.0, MB(kind), at=(0, 0, 0.4), name="cell"))
    return out


# --- Over the field: the boarding swords, the selection frame, the chart mark --------------------

SWORDS_FRAME = (32, 33)
# BANIM2X chunk 3, measured: per frame the two sabres' hilt and tip (pixels, y down).
SWORDS = [
    [((7, 26), (24, 4)), ((22, 26), (6, 4))],
    [((7.5, 26), (9, 2)), ((20, 26), (22, 4))],
    [((8.5, 26), (5, 1)), ((21, 26), (28, 4))],
    [((10, 26), (11.5, 1)), ((21.5, 26), (23.5, 2))],
    [((11, 26), (19.5, 1)), ((23, 26), (15.5, 1))],
    [((9, 26), (22.5, 4)), ((21, 26), (10, 4))],
    [((10.5, 26), (10.5, 1)), ((21.75, 26), (24, 2.5))],
    [((9.75, 26), (3.5, 1)), ((22.25, 26), (27.25, 4))],
    [((7.75, 26), (7.75, 1)), ((20.25, 26), (21.5, 2.5))],
    [((9.5, 26), (17, 1)), ((23.25, 26), (16.5, 1))],
]


def sabre(hilt, tip, frame_size, curve=1.0, z=1.0):
    """A sabre from hilt to tip (pixels, y down in a frame of frame_size): a curved steel blade, a
    brass knuckle bow and a dark grip below the hilt."""
    w, h = frame_size
    H = Vector((hilt[0] - w / 2.0, h / 2.0 - hilt[1], 0))
    T = Vector((tip[0] - w / 2.0, h / 2.0 - tip[1], 0))
    d = (T - H).normalized()
    n = Vector((-d.y, d.x, 0))
    L = (T - H).length
    pts_a, pts_b = [], []
    for k in range(9):
        f = k / 8.0
        bow = curve * 1.6 * math.sin(math.pi * f * 0.9) * f
        width = 1.7 * (1 - f) ** 0.6 + 0.25
        c = H + d * (L * f) + n * bow
        pts_a.append(c + n * width * 0.5)
        pts_b.append(c - n * width * 0.25)
    poly = [(p.x, p.y) for p in pts_a] + [(p.x, p.y) for p in reversed(pts_b)]
    if _area(poly) < 0:
        poly.reverse()
    out = [slab(poly, 0.5, 0.0, M("steel"), at=(0, 0, z), name="blade")]
    g = H - d * 2.6
    out.append(cyl(0.65, 3.2, at=(g.x, g.y, 1.2), material=M("leather"), segs=6, rot=(90, 0, math.degrees(math.atan2(d.y, d.x)) - 90)))
    bow = torus(2.0, 0.42, at=(H.x - d.x * 2.2 + n.x * 1.2, H.y - d.y * 2.2 + n.y * 1.2, 1.3), material=M("brass"),
                segs=12, rsegs=4, name="bow")
    out.append(bow)
    return out


def _area(poly):
    return sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly))) / 2.0


def swords(frame=0):
    out = []
    for side, (hilt, tip) in enumerate(SWORDS[frame]):
        out += sabre(hilt, tip, SWORDS_FRAME, curve=1.0 if side == 0 else -1.0, z=1.0 + 0.7 * side)
    return out


RETICLE_FRAME = (79, 79)


def reticle():
    """BBIBX 16, the selection frame (79 x 79 px): four steel arcs of a circle round the ship at its
    diagonals, each crossed by a short tick pointing at the middle."""
    out = []
    R = 31.0
    for k in range(4):
        a = 45 + 90 * k
        out.append(torus(R, 1.1, at=(0, 0, 1.2), material=M("steel"), segs=8, rsegs=6, arc=(a - 22, a + 22), name="arc"))
        out.append(box((12.0, 1.7, 1.5), at=(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), 1.4),
                       material=M("steel"), bevel=0.35, rot=(0, 0, a), name="tick"))
    return out


MARK_FRAME = (15, 15)
MARK_RADII = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 5.0, 4.0, 3.0, 2.0]


def mark(frame=0):
    """BANIMX 4, the battle's place on the pre-battle chart (15 x 15 px): a gold ring that grows and
    shrinks over the ten frames, as the original's yellow circle does."""
    R = MARK_RADII[frame]
    if R <= 1.0:
        return [uvsphere(1.1, at=(0, 0, 0.8), material=MB("mark"), segs=8, rings=4, name="dot")]
    return [torus(R - 0.45, 0.55, at=(0, 0, 0.8), material=MB("mark"), segs=max(8, int(R * 4)), rsegs=4, name="mark")]


# --- The AUSWERTUNG's ships (GSHIPS in result_ships.png) ------------------------------------------

def ship_model(path, bare=False, size=2.0, keep_bounds=True):
    """A Tripo hull (assets/models/ships/tripo/, vertex coloured), centred on the ground and scaled so
    its length is size; bare strips the sails (the faces whose colour is near white), as GSHIPS' odd
    frames show the hull with its masts alone. A two-vertex mesh without faces keeps the whole ship's
    bounds, so the bare hull is framed as the one under sail."""
    import os
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(root, path))
    bpy.context.view_layer.update()
    new = [o for o in bpy.context.scene.objects if o not in before]
    objs = [o for o in new if o.type == "MESH"]
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world.identity()
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    pts = [v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    from mathutils import Matrix
    m = Matrix.Scale(size / max(hi - lo), 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    for o in objs:
        o.data.transform(m)
    if bare:
        for o in objs:
            strip_sails(o)
    if keep_bounds:
        me = bpy.data.meshes.new("bounds")
        me.from_pydata([tuple(m @ lo), tuple(m @ hi)], [], [])
        o = bpy.data.objects.new("bounds", me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def strip_sails(o):
    """Deletes the faces whose corners' colour is light and grey (the sails and their flags)."""
    me = o.data
    col = me.color_attributes.get("Color")
    if col is None:
        return
    bm = bmesh.new()
    bm.from_mesh(me)
    layer = bm.loops.layers.color.get(col.name) or bm.loops.layers.float_color.get(col.name)
    doomed = []
    for f in bm.faces:
        cs = [l[layer] for l in f.loops]
        r = sum(c[0] for c in cs) / len(cs)
        g = sum(c[1] for c in cs) / len(cs)
        b = sum(c[2] for c in cs) / len(cs)
        mx, mn = max(r, g, b), min(r, g, b)
        if mx > 0.45 and (mx - mn) < 0.12 * max(mx, 1e-3) + 0.03:
            doomed.append(f)
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bm.to_mesh(me)
    bm.free()


def wreck(seed=0):
    """GSHIPS 10 and 11, a wreck: planks, a broken mast with a rag of sail, a barrel and a spar,
    strewn along the water line (seen from the side, as the hulls are)."""
    import random
    rnd = random.Random(seed)
    out = []
    for k in range(6):
        x = -0.9 + k * 0.36 + rnd.uniform(-0.08, 0.08)
        out.append(box((rnd.uniform(0.35, 0.6), 0.12, 0.06), at=(x, rnd.uniform(-0.2, 0.2), 0.03 + rnd.uniform(0, 0.05)),
                       material=M("wood" if k % 2 else "wood_dark"), bevel=0.01, rot=(rnd.uniform(-20, 20), rnd.uniform(-25, 25), rnd.uniform(-40, 40)), name="plank"))
    for x, lean, h in ((-0.35 + 0.2 * seed, -28 if seed else 24, 1.15), (0.55 - 0.3 * seed, 35 if seed else -40, 0.75)):
        out.append(cyl(0.045, h, at=(x, 0, h / 2 - 0.05), material=M("wood"), segs=6, rot=(0, lean, 0), name="mast"))
        rag = cloth(0.5, 0.4, 1.0, 0.06, MB("cloth_white"), bend=0.15)
        place(rag, rot=(0, lean, 0))
        top = Vector((x, 0, h / 2 - 0.05)) + Vector((math.sin(math.radians(lean)), 0, math.cos(math.radians(lean)))) * (h / 2 - 0.05)
        place(rag, at=(top.x, -0.02, top.z))
        out.append(rag)
    out.append(cyl(0.11, 0.24, at=(0.25, 0.1, 0.1), material=M("wood_light"), segs=8, rot=(80, 0, 20), name="barrel"))
    out.append(cyl(0.035, 1.0, at=(0.1, 0.0, 0.05), material=M("wood_dark"), segs=6, rot=(0, 86, 10), name="spar"))
    return out


def whirlpool():
    """GSHIPS 22, sunk: a whirlpool, rings of blue water stepping down into a funnel, white foam
    curling round it, the last of a mast and a rag of sail going down in the middle."""
    out = []
    blues = ["2a4cc0", "3458d0", "2440a8", "4068e0", "1e3898"]
    for k in range(5):
        r0, r1 = 1.0 - k * 0.19, 1.0 - (k + 1) * 0.19
        z0, z1 = -k * 0.05, -(k + 1) * 0.05
        ring = B.lathe([(r1, z1), (r0, z0), (r0, z0 + 0.01), (r1, z1 + 0.01)], mat("pool%d" % k, blues[k], rough=0.25),
                       segs=18, start=k * 11, name="pool")
        out.append(ring)
    for k in range(3):
        pts = []
        for i in range(14):
            a = math.radians(k * 120 + i * 22)
            r = 0.95 - i * 0.055
            pts.append((r * math.cos(a), r * math.sin(a), 0.02 - i * 0.012))
        out.append(B.tube(pts, 0.035, M("white"), segs=4, name="foam"))
    out.append(cyl(0.035, 0.5, at=(0.05, 0.02, 0.1), material=M("wood"), segs=6, rot=(0, 18, 0), name="mast"))
    rag = cloth(0.22, 0.2, 1.0, 0.03, MB("cloth_white"), bend=0.05)
    place(rag, at=(0.1, 0.0, 0.32))
    out.append(rag)
    return out
