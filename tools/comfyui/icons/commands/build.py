"""Subjects built in Blender code for the command and control icons (icons.json, "build"): the
symbols (arrows, the check, the X, the i, the plus, the door), the simple objects (the computer,
the charts, the floppy disk, coins, shot, the hourglass, the sword, the telescope, the anchor, the
magnifier, chains) and the ship's wheel. Imported by icon_render.py inside Blender.

Every builder returns a list of mesh objects in the scene, flat shaded (the low-poly look). Units:
an object is built about two units across, standing on z = 0 with its front to -y; the flat symbols
lie in the xy plane (x right, y up in a view from straight above) with their thickness along +z.
The wheel is built in the original's pixels (radius 27 to the handles' tips), as its frames keep one
scale and centre.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


# --- Materials -----------------------------------------------------------------------------------

def lin(hexcol):
    """An sRGB hex colour as linear RGBA."""
    h = hexcol.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def mat(name, col, rough=0.55, metal=0.0, col2=None, tex=None, scale=6.0, alpha=1.0, emit=0.0):
    """A Principled material, cached by name. tex "noise" or "wood" mixes col and col2 by a
    procedural pattern in object space (wood: bands across x)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = lin(col)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
    if emit:
        bsdf.inputs["Emission Color"].default_value = lin(col)
        bsdf.inputs["Emission Strength"].default_value = emit
    if col2 and tex:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if tex == "wood":
            t = nt.nodes.new("ShaderNodeTexWave")
            t.wave_type = "BANDS"
            t.bands_direction = "X"
            t.inputs["Scale"].default_value = scale
            t.inputs["Distortion"].default_value = 6.0
            t.inputs["Detail"].default_value = 2.0
        else:
            t = nt.nodes.new("ShaderNodeTexNoise")
            t.inputs["Scale"].default_value = scale
            t.inputs["Detail"].default_value = 3.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = lin(col)
        ramp.color_ramp.elements[1].color = lin(col2)
        if tex == "noise":
            ramp.color_ramp.elements[0].position = 0.35
            ramp.color_ramp.elements[1].position = 0.65
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def M(kind):
    """The icons' shared materials."""
    table = {
        "wood": dict(col="8e5428", col2="7a4620", tex="wood", scale=1.6, rough=0.6),
        "wood_light": dict(col="b07840", col2="9a6632", tex="wood", scale=1.6, rough=0.6),
        "wood_dark": dict(col="5a3418", col2="4a2a12", tex="wood", scale=1.6, rough=0.6),
        "red": dict(col="d81e1e", rough=0.35),
        "green": dict(col="38b030", rough=0.35),
        "green_dark": dict(col="1e8a20", rough=0.4),
        "white": dict(col="ececec", rough=0.45),
        "beige": dict(col="d8d2c0", rough=0.5),
        "beige_dark": dict(col="a8a090", rough=0.5),
        "screen": dict(col="2a52c8", rough=0.25),
        "screen_light": dict(col="9ab8f0", rough=0.3),
        "black": dict(col="202020", rough=0.5),
        "blue": dict(col="3a48d0", rough=0.4),
        "yellow": dict(col="f0cc20", rough=0.4),
        "steel": dict(col="b8bcc4", rough=0.3, metal=0.6),
        "steel_dark": dict(col="6e7a88", rough=0.4, metal=0.5),
        "iron": dict(col="3a3c42", rough=0.45, metal=0.4),
        "brass": dict(col="c89a40", rough=0.35, metal=0.7),
        "gold": dict(col="f0b828", rough=0.3, metal=0.75),
        "leather": dict(col="5a3018", rough=0.7),
        "glass": dict(col="e0eef8", rough=0.08, alpha=0.4),
        "lens": dict(col="a8c0d8", rough=0.05, alpha=0.8),
        "sand": dict(col="e0a840", rough=0.8),
        "parchment": dict(col="d8c088", col2="c0a068", tex="noise", scale=4.0, rough=0.8),
        "ink": dict(col="4a3a2a", rough=0.8),
        "stone": dict(col="8a8278", col2="6a6058", tex="noise", scale=9.0, rough=0.85),
        "stone_dark": dict(col="3c3632", rough=0.8),
        "floppy": dict(col="5a6cc8", rough=0.4),
        "label": dict(col="e4e4e4", rough=0.6),
        "apple": dict(col="7aae2a", rough=0.45),
        "cheese": dict(col="ecc838", rough=0.6),
        "rind": dict(col="d8a020", rough=0.6),
        "wheel": dict(col="46300f", rough=0.6),
        "wheel_handle": dict(col="5a3816", rough=0.34),
        "wheel_brass": dict(col="a08040", rough=0.4, metal=0.35),
        "wheel_cap": dict(col="d0aa54", rough=0.3, metal=0.35),
    }
    return mat(kind, **table[kind])


# --- Meshes --------------------------------------------------------------------------------------

def _link(name, me, material):
    if material is not None:
        me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def from_bmesh(bm, name, material):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _link(name, me, material)


def place(o, at=(0, 0, 0), rot=(0, 0, 0), scale=None):
    """Turns (degrees about x, y, z in that order), scales and moves an object's mesh data."""
    m = Matrix.Identity(4)
    if scale is not None:
        s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
        m = Matrix.Diagonal((s[0], s[1], s[2], 1)) @ m
    for i, axis in enumerate("XYZ"):
        if rot[i]:
            m = Matrix.Rotation(math.radians(rot[i]), 4, axis) @ m
    m = Matrix.Translation(Vector(at)) @ m
    o.data.transform(m)
    return o


def box(size, at=(0, 0, 0), material=None, bevel=0.0, rot=(0, 0, 0), name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    return place(from_bmesh(bm, name, material), at, rot)


def cyl(r, depth, at=(0, 0, 0), material=None, segs=16, r2=None, rot=(0, 0, 0), name="cyl"):
    """A cylinder (or a cone, r2 the top radius) along z, centred on at."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2,
                          depth=depth)
    return place(from_bmesh(bm, name, material), at, rot)


def ico(r, at=(0, 0, 0), material=None, subdiv=1, name="ball"):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    return place(from_bmesh(bm, name, material), at)


def uvsphere(r, at=(0, 0, 0), material=None, segs=12, rings=8, name="sphere", scale=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    return place(from_bmesh(bm, name, material), at, scale=scale)


def lathe(profile, material=None, segs=16, at=(0, 0, 0), name="lathe", start=0.0, sweep=360.0):
    """A solid of revolution about z from (radius, z) pairs, bottom to top; a radius of 0 closes
    the end. sweep < 360 leaves a wedge open at both sides (capped)."""
    bm = bmesh.new()
    full = sweep >= 360
    n = segs if full else segs + 1
    rings = []
    for r, z in profile:
        ring = []
        for i in range(n):
            a = math.radians(start + sweep * i / segs)
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            j = (i + 1) % n if full else i + 1
            quad = [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
            uniq = []
            for v in quad:
                if all((v.co - u.co).length > 1e-6 for u in uniq):
                    uniq.append(v)
            if len(uniq) >= 3:
                bm.faces.new(uniq)
    if full:
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if all((v.co - ring[0].co).length < 1e-6 for v in ring):
                continue
            face = bm.faces.new(list(reversed(ring)) if flip else ring)
    else:
        # The two cut faces of the wedge.
        axis = [bm.verts.new((0, 0, z)) for _, z in profile]
        for side in (0, n - 1):
            for k in range(len(rings) - 1):
                vs = [axis[k], rings[k][side], rings[k + 1][side], axis[k + 1]]
                uniq = []
                for v in vs:
                    if all((v.co - u.co).length > 1e-6 for u in uniq):
                        uniq.append(v)
                if len(uniq) >= 3:
                    bm.faces.new(uniq if side else list(reversed(uniq)))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(from_bmesh(bm, name, material), at)


def torus(R, r, at=(0, 0, 0), material=None, segs=32, rsegs=8, arc=(0, 360), rot=(0, 0, 0), name="torus",
          sx=1.0):
    """A torus in the xy plane, or the part of it between arc angles (degrees from +x, counter-
    clockwise); sx stretches it along x (a chain link)."""
    bm = bmesh.new()
    full = arc[1] - arc[0] >= 360
    n = segs if full else segs + 1
    rings = []
    for i in range(n):
        a = math.radians(arc[0] + (arc[1] - arc[0]) * i / segs)
        c, s = math.cos(a), math.sin(a)
        ring = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new((rr * c * sx, rr * s, r * math.sin(b))))
        rings.append(ring)
    for i in range(segs):
        i2 = (i + 1) % n if full else i + 1
        for j in range(rsegs):
            j2 = (j + 1) % rsegs
            bm.faces.new([rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]])
    if not full:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(from_bmesh(bm, name, material), at, rot)


def _curve_to_mesh(cu, name, material):
    o = bpy.data.objects.new(name + "_c", cu)
    bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    for p in me.polygons:
        p.use_smooth = False
    return _link(name, me, material)


def slab(points, depth, bevel=0.0, material=None, at=(0, 0, 0), rot=(0, 0, 0), name="slab", holes=(), rounded=True):
    """A flat shape in the xy plane (its outline counter-clockwise, holes clockwise), extruded
    upwards from z = 0 by depth, its edges bevelled by bevel (the outline grows by the bevel;
    rounded in two steps, or one flat chamfer)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = max(depth / 2 - bevel, 1e-4)
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1 if bevel and rounded else 0
    for loop in (points,) + tuple(holes):
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for i, (x, y) in enumerate(loop):
            sp.points[i].co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    o = _curve_to_mesh(cu, name, material)
    place(o, (0, 0, depth / 2))
    return place(o, at, rot)


def text(body, size, depth, bevel=0.0, material=None, at=(0, 0, 0), rot=(0, 0, 0), name="text"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = max(depth / 2 - bevel, 1e-4)
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1 if bevel else 0
    o = _curve_to_mesh(cu, name, material)
    place(o, (0, 0, depth / 2))
    return place(o, at, rot)


def tube(points, r, material=None, segs=6, name="tube"):
    """A round line through 3D points."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = max(0, segs // 4 - 1)
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    return _curve_to_mesh(cu, name, material)


def arc_points(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# --- Symbols -------------------------------------------------------------------------------------

def triangle(w=2.0, h=1.3, depth=0.4, bevel=0.2, material="wood", point="up", at=(0, 0, 0)):
    """The wooden arrow: a triangle pointing up, down, left or right, its edges cut in one flat
    chamfer all round, so it stands like the original's raised arrows."""
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (0, h / 2)]
    rot = {"up": 0, "down": 180, "left": 90, "right": -90}[point]
    return [slab(pts, depth, bevel, M(material), at=at, rot=(0, 0, rot), name="triangle", rounded=False)]


def bar(w=0.35, h=1.3, depth=0.4, bevel=0.12, material="wood", at=(0, 0, 0)):
    return [slab([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], depth, bevel,
                 M(material), at=at, name="bar", rounded=False)]


def skip(point="left", w=1.4, h=1.6):
    """The |< sign: a bar and a triangle pointing at it."""
    out = bar(0.34, h, at=(-0.75, 0, 0))
    out += triangle(h, w, point=point, at=(0.25, 0, 0))
    return out


def step(point="left", w=1.3, h=1.6):
    """The controls' .< sign: a small square and a triangle."""
    out = bar(0.34, 0.34, at=(-0.95, -0.55, 0))
    out += triangle(h, w, point=point, at=(0.15, 0, 0))
    return out


def double(point="up", w=1.8, h=1.0, gap=0.12):
    out = triangle(w, h, point=point, at=(0, (h + gap) / 2, 0))
    out += triangle(w, h, point=point, at=(0, -(h + gap) / 2, 0))
    return out


def check(material="green"):
    pts = [(-1.0, 0.05), (-0.62, 0.42), (-0.22, 0.0), (0.68, 1.0), (1.02, 0.66), (-0.22, -0.78)]
    return [slab(pts, 0.3, 0.07, M(material), name="check")]


def cross(material="red", length=2.0, width=0.36):
    out = []
    for k, a in enumerate((40, -40)):
        out.append(box((length, width, 0.26), at=(0, 0, 0.13 + 0.02 * k), material=M(material), bevel=0.06,
                       rot=(0, 0, a), name="cross"))
    return out


def plus(material="red", length=1.6, width=0.5):
    w, l = width / 2, length / 2
    pts = [(-w, -l), (w, -l), (w, -w), (l, -w), (l, w), (w, w), (w, l), (-w, l), (-w, w), (-l, w),
           (-l, -w), (-w, -w)]
    return [slab(pts, 0.3, 0.07, M(material), name="plus")]


def info(material="red"):
    """The red i with its ball and serifs, lying in the xy plane, 2.1 high."""
    pts = [(-0.46, -1.0), (0.46, -1.0), (0.46, -0.8), (0.2, -0.8), (0.2, 0.42), (-0.4, 0.42),
           (-0.4, 0.24), (-0.18, 0.24), (-0.18, -0.8), (-0.46, -0.8)]
    out = [slab(pts, 0.4, 0.08, M(material), name="i")]
    out.append(uvsphere(0.26, at=(0.02, 0.8, 0.2), material=M(material), segs=12, rings=7, name="dot"))
    return out


def arrow(material="red", length=1.6, width=0.42, head=0.9, head_len=0.7, depth=0.24):
    """A straight arrow along +x, its tail at x = 0."""
    w, hw = width / 2, head / 2
    s = length - head_len
    pts = [(0, -w), (s, -w), (s, -hw), (length, 0), (s, hw), (s, w), (0, w)]
    return [slab(pts, depth, 0.05, M(material), name="arrow")]


def ring_arrows(R=1.25, w=0.15, material="red", tilt=62, depth=0.12):
    """Two red arrows round a subject, from the top down either side to heads at the front, on a
    ring tilted tilt degrees back from upright (the original's GCOMMS 0 to 3)."""
    out = []
    for side in (1, -1):
        a0, a1 = 100, 238
        pts = []
        pts += arc_points(0, 0, R + w / 2, a0, a1, 24)
        a = math.radians(a1)
        tip = math.radians(a1 + 26)
        pts.append(((R + w * 1.5) * math.cos(a), (R + w * 1.5) * math.sin(a)))
        pts.append((R * math.cos(tip), R * math.sin(tip)))
        pts.append(((R - w * 1.5) * math.cos(a), (R - w * 1.5) * math.sin(a)))
        pts += arc_points(0, 0, R - w / 2, a1, a0, 24)
        if side < 0:
            pts = [(-x, y) for x, y in reversed(pts)]
        o = slab(pts, depth, 0.03, M(material), name="ring_arrow")
        place(o, at=(0, 0, -depth / 2))
        place(o, rot=(tilt, 0, 0))
        out.append(o)
    return out


def door_arch(material="wood", planks=5, w=1.4, h=2.0, gap=0.04):
    """The controls' arched door of upright planks."""
    r = w / 2
    cy = h / 2 - r
    out = []
    step = w / planks
    for i in range(planks):
        x0 = -r + i * step + gap / 2
        x1 = -r + (i + 1) * step - gap / 2
        n = 6
        top = [(x1 - (x1 - x0) * k / n, cy + math.sqrt(max(r * r - (x1 - (x1 - x0) * k / n) ** 2, 0)))
               for k in range(n + 1)]
        pts = [(x0, -h / 2), (x1, -h / 2)] + top
        out.append(slab(pts, 0.22, 0.03, M(material), name="plank"))
    return out


def plank_door(material="wood", w=1.2, h=1.9, planks=3):
    """GCOMMS 21: an upright board of planks with a light edge, in a frame."""
    out = []
    step = w / planks
    for i in range(planks):
        x0 = -w / 2 + i * step + 0.015
        out.append(box((step - 0.03, h, 0.2), at=(x0 + (step - 0.03) / 2, 0, 0.1), material=M(material),
                       bevel=0.03, name="plank"))
    out.append(box((0.1, h + 0.06, 0.26), at=(-w / 2 - 0.02, 0, 0.13), material=M("wood_light"), bevel=0.03))
    return out


def magnifier(handle="wood", with_arrow=False):
    out = [torus(0.62, 0.09, at=(-0.25, 0.25, 0.09), material=M("steel"), segs=28, rsegs=6, name="rim"),
           cyl(0.58, 0.05, at=(-0.25, 0.25, 0.08), material=M("lens"), segs=28, name="lens")]
    d = Vector((1, -1, 0)).normalized()
    start = Vector((-0.25, 0.25, 0.09)) + d * 0.68
    out.append(torus(0.4, 0.045, at=(-0.25, 0.25, 0.12), material=M("white"), segs=10, rsegs=4, arc=(105, 165), name="glint"))
    out.append(cyl(0.1, 0.25, at=start + d * 0.1, material=M("steel"), segs=10, rot=(90, 0, 45)))
    out.append(cyl(0.11, 0.8, at=start + d * 0.62, material=M(handle), segs=10, rot=(90, 0, 45), name="handle"))
    if with_arrow:
        out += triangle(0.6, 0.45, 0.2, 0.06, "wood", "right", at=(0.75, 0.9, 0))
    return out


# --- Objects -------------------------------------------------------------------------------------

def computer(screen_arrow=True):
    """A beige desktop case with a CRT on it, the screen blue with a white arrow to the left."""
    out = [box((1.9, 1.3, 0.42), at=(0, 0, 0.21), material=M("beige"), bevel=0.03, name="case")]
    out.append(box((0.12, 0.03, 0.06), at=(-0.62, -0.66, 0.2), material=M("green")))
    out.append(box((0.12, 0.03, 0.06), at=(-0.44, -0.66, 0.2), material=M("red")))
    out.append(box((0.6, 0.03, 0.05), at=(0.45, -0.66, 0.26), material=M("black")))
    out.append(box((0.6, 0.03, 0.05), at=(0.45, -0.66, 0.14), material=M("beige_dark")))
    # The monitor: its front frame, the tube behind it and the stand.
    out.append(box((1.0, 0.7, 0.08), at=(0, 0.05, 0.46), material=M("beige_dark"), bevel=0.02))
    out.append(box((1.56, 0.5, 1.22), at=(0, -0.2, 1.11), material=M("beige"), bevel=0.04, name="bezel"))
    out.append(box((1.1, 0.7, 0.9), at=(0, 0.35, 1.08), material=M("beige_dark"), bevel=0.06, name="tube"))
    out.append(box((1.26, 0.04, 0.92), at=(0, -0.46, 1.13), material=M("screen"), bevel=0.02, name="screen"))
    if screen_arrow:
        a = arrow("screen_light", length=0.8, width=0.2, head=0.5, head_len=0.32, depth=0.04)[0]
        place(a, at=(-0.4, 0, 0))
        place(a, rot=(90, 0, 180))
        place(a, at=(0.0, -0.49, 1.13))
        out.append(a)
    else:
        out.append(box((0.5, 0.03, 0.12), at=(-0.25, -0.485, 1.42), material=M("screen_light"), rot=(0, 25, 0)))
    return out


def tablet_vp():
    """PCOMMS 1: a stone plaque with its right corner cut and folded, VP cut in it."""
    pts = [(-1.0, -0.62), (0.62, -0.62), (1.0, -0.2), (1.0, 0.62), (-1.0, 0.62)]
    out = [slab(pts, 0.22, 0.04, M("stone"), name="plaque")]
    out.append(slab([(0.62, -0.62), (0.66, -0.24), (1.0, -0.2)], 0.3, 0.02, M("stone"), name="fold"))
    out.append(text("VP", 0.95, 0.06, 0.012, M("stone_dark"), at=(-0.1, 0.0, 0.21), name="vp"))
    return out


def bar_chart():
    """PCOMMS 2: six bars, black to green, along the axes."""
    out = [box((0.1, 1.9, 0.12), at=(-1.0, 0.0, 0.06), material=M("black")),
           box((2.1, 0.1, 0.12), at=(0.0, -0.95, 0.06), material=M("black"))]
    lengths = [0.55, 1.05, 0.95, 1.2, 1.7, 1.45]
    for i, (n, c) in enumerate(zip(lengths, ["black", "white", "blue", "yellow", "red", "green"])):
        y = 0.72 - i * 0.28
        out.append(box((n, 0.22, 0.2), at=(-0.94 + n / 2, y, 0.1), material=M(c), bevel=0.02))
    return out


def line_chart():
    """PCOMMS 3: four coloured lines over the axes."""
    out = [box((0.08, 1.9, 0.1), at=(-1.0, 0.0, 0.05), material=M("black")),
           box((2.1, 0.08, 0.1), at=(0.0, -0.95, 0.05), material=M("black"))]
    lines = {"green": [0.2, 0.55, 0.15, 0.6, 0.45, 0.8], "yellow": [-0.3, 0.1, 0.35, -0.05, 0.3, 0.1],
             "red": [0.5, 0.05, -0.2, 0.25, -0.15, -0.35], "blue": [-0.6, -0.3, -0.55, -0.45, -0.1, -0.6]}
    for c, ys in lines.items():
        pts = [(-0.9 + 1.85 * i / (len(ys) - 1), y, 0.08) for i, y in enumerate(ys)]
        out.append(tube(pts, 0.04, M(c), segs=6))
    return out


def pie_chart():
    """PCOMMS 4: a pie in blue, green, yellow and red, its red share drawn out."""
    out = []
    parts = [("blue", 20, 130), ("green", 130, 235), ("yellow", 235, 300), ("red", 300, 380)]
    for c, a0, a1 in parts:
        o = lathe([(0, 0), (0.95, 0), (0.95, 0.35), (0, 0.35)], M(c), segs=max(3, int((a1 - a0) / 10)),
                  start=a0, sweep=a1 - a0, name="pie")
        if c == "red":
            mid = math.radians((a0 + a1) / 2)
            place(o, at=(0.2 * math.cos(mid), 0.2 * math.sin(mid), 0))
        out.append(o)
    return out


def ledger():
    """PCOMMS 5 (options): a parchment list in a dark wooden frame, red and green marks by its lines."""
    out = [box((2.0, 1.6, 0.14), at=(0, 0, 0.07), material=M("wood_dark"), bevel=0.03, name="frame"),
           box((1.76, 1.36, 0.06), at=(0, 0, 0.16), material=M("parchment"), name="sheet")]
    marks = ["red", "green", "green", "green"]
    for i, c in enumerate(marks):
        y = 0.45 - i * 0.3
        if c == "red":
            out.append(box((0.16, 0.16, 0.05), at=(-0.68, y, 0.2), material=M("red")))
        else:
            o = check("green")[0]
            place(o, at=(0, 0, 0), scale=(0.11, 0.11, 0.15))
            place(o, at=(-0.68, y, 0.18))
            out.append(o)
        for k, (x0, x1) in enumerate([(-0.48, -0.05), (0.05, 0.55)]):
            out.append(box((x1 - x0, 0.07, 0.03), at=((x0 + x1) / 2, y, 0.2), material=M("ink")))
    return out


def hourglass():
    out = [cyl(0.55, 0.14, at=(0, 0, 0.07), material=M("wood"), segs=12, name="foot"),
           cyl(0.55, 0.14, at=(0, 0, 1.93), material=M("wood"), segs=12, name="cap")]
    for k in range(3):
        a = math.radians(90 + 120 * k)
        out.append(cyl(0.05, 1.72, at=(0.45 * math.cos(a), 0.45 * math.sin(a), 1.0), material=M("wood"), segs=6))
    prof = [(0, 0.14), (0.2, 0.14), (0.36, 0.3), (0.4, 0.5), (0.3, 0.78), (0.07, 0.98), (0.07, 1.02),
            (0.3, 1.22), (0.4, 1.5), (0.36, 1.7), (0.2, 1.86), (0, 1.86)]
    out.append(lathe([(0, 0.15), (0.34, 0.15), (0.37, 0.3), (0.3, 0.45), (0, 0.62)], M("sand"), segs=14, name="sand"))
    out.append(lathe([(0, 1.0), (0.28, 1.24), (0.33, 1.4), (0, 1.4)], M("sand"), segs=14, name="sand_top"))
    out.append(lathe(prof, M("glass"), segs=14, name="glass"))
    return out


def sword(blade="steel", length=2.4):
    """A sword lying along +y, its pommel at the origin."""
    out = [uvsphere(0.1, at=(0, 0, 0.1), material=M("brass"), segs=8, rings=6),
           cyl(0.06, 0.42, at=(0, 0.3, 0.1), material=M("leather"), segs=8, rot=(90, 0, 0)),
           box((0.62, 0.1, 0.1), at=(0, 0.53, 0.1), material=M("brass"), bevel=0.02, name="guard")]
    b0, b1 = 0.58, length
    w, t = 0.13, 0.05
    pts = [(-w, b0), (w, b0), (w * 0.8, b1 - 0.3), (0, b1), (-w * 0.8, b1 - 0.3)]
    out.append(slab(pts, t * 2, 0.0, M(blade), at=(0, 0, 0.06), name="blade"))
    out.append(slab([(-w * 0.25, b0), (w * 0.25, b0), (w * 0.2, b1 - 0.3), (0, b1 - 0.05), (-w * 0.2, b1 - 0.3)],
                    0.03, 0.0, M("steel"), at=(0, 0, 0.15), name="ridge"))
    return out


def crossed_swords():
    out = []
    for a in (35, -35):
        for o in sword():
            place(o, at=(0, -1.2, 0))
            place(o, rot=(0, 0, a))
            out.append(o)
    return out


def telescope():
    """PCOMMS 9 (lookout): a brass-bound telescope across the frame, red arrows forward and back."""
    out = []
    secs = [(0.34, 0.9, "steel"), (0.27, 0.7, "steel"), (0.2, 0.55, "steel"), (0.14, 0.25, "brass")]
    x = -1.2
    for r, n, m in secs:
        out.append(cyl(r, n, at=(x + n / 2, 0, r + 0.02), material=M(m), segs=12, rot=(0, 90, 0)))
        out.append(cyl(r + 0.035, 0.08, at=(x + n - 0.04, 0, r + 0.02), material=M("brass"), segs=12, rot=(0, 90, 0)))
        x += n
    out.append(cyl(0.39, 0.1, at=(-1.2, 0, 0.36), material=M("brass"), segs=12, rot=(0, 90, 0)))
    for o in out:
        place(o, rot=(0, 0, -40))
    for at, rot in (((0.85, 0.75, 0), 0), ((-0.85, -0.75, 0), 180)):
        for o in arrow("red", length=0.7, width=0.24, head=0.55, head_len=0.4, depth=0.2):
            place(o, at=(-0.375, 0, 0), rot=(0, 0, rot))
            place(o, at=at)
            out.append(o)
    return out


def anchor(material="steel_dark"):
    """An anchor lying in the xy plane, its ring at the top."""
    m = M(material)
    out = [box((0.16, 1.7, 0.16), at=(0, 0.05, 0.08), material=m, bevel=0.03, name="shank"),
           torus(0.17, 0.05, at=(0, 1.05, 0.08), material=m, segs=14, rsegs=5, name="ring"),
           box((1.0, 0.13, 0.13), at=(0, 0.66, 0.08), material=m, bevel=0.03, name="stock")]
    for x in (-0.5, 0.5):
        out.append(uvsphere(0.08, at=(x, 0.66, 0.08), material=m, segs=8, rings=5))
    out.append(torus(0.72, 0.08, at=(0, -0.08, 0.08), material=m, segs=16, rsegs=5, arc=(200, 340), name="arms"))
    for side in (1, -1):
        a = math.radians(200 if side < 0 else 340)
        cx, cy = 0.72 * math.cos(a), -0.08 + 0.72 * math.sin(a)
        pts = [(cx - 0.16 * side, cy - 0.1), (cx + 0.12 * side, cy - 0.02), (cx + 0.06 * side, cy + 0.42)]
        if side < 0:
            pts = list(reversed(pts))
        out.append(slab(pts, 0.12, 0.02, m, at=(0, 0, 0.02), name="fluke"))
    out.append(cyl(0.12, 0.16, at=(0, -0.8, 0.08), material=m, segs=8, name="crown"))
    return out


def anchor_crossed():
    out = anchor()
    for o in out:
        place(o, rot=(0, 0, 0), scale=0.85)
    for o in cross("red", length=2.3, width=0.3):
        place(o, at=(0, 0, 0.2))
        out.append(o)
    return out


def floppy():
    """PCOMMS 15: a blue diskette, its label with the red bar, the metal shutter below."""
    pts = [(-1.0, -1.0), (1.0, -1.0), (1.0, 0.86), (0.86, 1.0), (-1.0, 1.0)]
    out = [slab(pts, 0.14, 0.03, M("floppy"), name="disk"),
           box((1.4, 1.0, 0.04), at=(0, 0.42, 0.15), material=M("label"), name="label"),
           box((1.4, 0.18, 0.05), at=(0, 0.84, 0.16), material=M("red"), name="bar")]
    for k in range(3):
        out.append(box((1.1, 0.05, 0.02), at=(0, 0.5 - k * 0.2, 0.18), material=M("beige_dark")))
    out.append(box((1.0, 0.62, 0.04), at=(0.05, -0.66, 0.15), material=M("steel"), name="shutter"))
    out.append(box((0.24, 0.42, 0.03), at=(-0.18, -0.66, 0.18), material=M("iron"), name="window"))
    return out


def coins(stacks=((0, 0, 7), (0.62, -0.25, 4), (-0.5, -0.38, 3))):
    out = []
    m = M("gold")
    for x, y, n in stacks:
        for k in range(n):
            j = 0.03 * math.sin(k * 2.3 + x * 5)
            out.append(cyl(0.3, 0.1, at=(x + j, y + 0.6 * j, 0.05 + k * 0.11), material=m, segs=14, name="coin"))
    return out


def cannonballs():
    out = []
    r = 0.34
    m = M("iron")
    rows = [(0, 0), (2 * r, 0), (4 * r, 0), (r, r * math.sqrt(3)), (3 * r, r * math.sqrt(3)), (2 * r, 2 * r * math.sqrt(3))]
    cx, cy = 2 * r, 2 * r * math.sqrt(3) / 3
    for x, y in rows:
        out.append(ico(r, at=(x - cx, y - cy, r), material=m, subdiv=2))
    h = r * math.sqrt(8 / 3)
    second = [(r, r * math.sqrt(3) / 3), (3 * r, r * math.sqrt(3) / 3), (2 * r, r * math.sqrt(3) * 4 / 3)]
    for x, y in second:
        out.append(ico(r, at=(x - cx, y - cy, r + h), material=m, subdiv=2))
    out.append(ico(r, at=(2 * r - cx, 2 * r * math.sqrt(3) / 3 - cy, r + 2 * h), material=m, subdiv=2))
    return out


def provisions():
    """GCOMMS 1: an apple and a wedge of cheese (the original's green fruit and yellow cheese)."""
    out = [uvsphere(0.52, at=(-0.35, 0.25, 0.5), material=M("apple"), segs=12, rings=8, scale=(1, 1, 0.92)),
           cyl(0.035, 0.3, at=(-0.33, 0.25, 1.05), material=M("leather"), segs=6, rot=(0, 12, 0))]
    leaf = slab([(0, 0), (0.25, 0.08), (0.32, 0.0), (0.25, -0.08)], 0.03, 0.0, M("green_dark"))
    place(leaf, rot=(0, -30, 0), at=(-0.3, 0.25, 1.05))
    out.append(leaf)
    w = lathe([(0, 0), (0.95, 0), (0.95, 0.5), (0, 0.5)], M("cheese"), segs=6, start=-110, sweep=70, name="cheese")
    place(w, at=(0.15, -0.1, 0))
    out.append(w)
    return out


def chain(n=7, R=0.16, r=0.05):
    out = []
    for i in range(n):
        o = torus(R, r, material=M("steel"), segs=12, rsegs=5, sx=1.6, rot=(90 if i % 2 else 0, 0, 0), name="link")
        place(o, at=(-(n - 1) * R * 1.25 + i * R * 2.5, 0, 0))
        out.append(o)
    return out


def wheel():
    """The ship's wheel, lying flat (seen from above), in the original's pixels, after GANIM's: a rim of
    dark wood with a brass band let into it (on the ring's radius, 12.9, GANIM chunks 4 and 5), six
    spokes that widen into the rim and the hub and leave rounded windows between them, a brass dome,
    and six slender dark handles to 26."""
    out = []
    wood, brass = M("wheel"), M("wheel_brass")
    out.append(_ring([(10.6, 0.4), (10.6, 2.2), (11.5, 3.0), (14.3, 3.0), (15.2, 2.2), (15.2, 0.4)], wood, 48, "rim"))
    out.append(_ring([(11.9, 2.6), (12.2, 3.5), (13.6, 3.5), (13.9, 2.6)], brass, 48, "band"))
    out.append(cyl(5.7, 2.6, at=(0, 0, 1.9), material=wood, segs=24, name="hub"))
    out.append(uvsphere(5.0, at=(0, 0, 3.0), material=brass, segs=18, rings=8, scale=(1, 1, 0.42), name="dome"))
    out.append(uvsphere(2.1, at=(0, 0, 4.9), material=M("wheel_cap"), segs=12, rings=6, scale=(1, 1, 0.5), name="cap"))
    for k in range(6):
        a = 60 * k
        # Inside the rim: a flat spoke, wide at both ends.
        half = [(4.6, 2.1), (5.8, 1.35), (7.2, 0.95), (8.6, 1.15), (9.7, 1.9), (10.6, 3.1), (11.6, 4.8)]
        shape = [(h, y) for y, h in half] + [(-h, y) for y, h in reversed(half)]
        out.append(slab(shape, 1.7, 0.25, wood, at=(0, 0, 0.5), rot=(0, 0, a), name="spoke"))
        bead = uvsphere(0.9, at=(0, 7.4, 2.2), material=brass, segs=8, rings=4, scale=(1.2, 0.8, 0.7), name="bead")
        out.append(place(bead, rot=(0, 0, a)))
        # Outside it: the foot that grows out of the rim, and the turned handle.
        foot = [(3.3, 14.4), (2.4, 15.4), (1.9, 16.4), (-1.9, 16.4), (-2.4, 15.4), (-3.3, 14.4)]
        out.append(slab(foot, 1.8, 0.2, wood, at=(0, 0, 0.6), rot=(0, 0, a), name="foot"))
        handle = lathe([(0, 15.6), (1.7, 15.6), (1.75, 16.5), (1.2, 17.0), (1.25, 17.8), (1.6, 19.6), (1.85, 21.8), (1.8, 23.8),
                        (1.45, 25.2), (0.7, 25.9), (0, 26.0)], M("wheel_handle"), segs=8, name="handle")
        place(handle, rot=(-90, 0, 0))
        out.append(place(handle, at=(0, 0, 1.9), rot=(0, 0, a)))
    return out


def _ring(profile, material, segs, name):
    """A ring about z from its section, (radius, z) pairs from its inner foot over its top to its outer
    foot, closed underneath."""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]
             for r, z in profile]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(bm, name, material)
