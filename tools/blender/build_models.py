"""Builds the low-poly models for the "Grafikk: ny" look in Blender, all from one palette and one set
of proportions, so every model shares one style (the user, 2026-11-14: Tripo gave each model its own).

    /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/blender/build_models.py -- OUT [MODEL ...]

OUT is a folder: each model is written there as NAME.glb, and a preview of them all as preview.png.
With no MODEL names, all are built. The game reads its models from assets/models/
(src/view/lowpoly/lowpoly_models.gd): Y up, the origin at the middle of the base, the front towards +Z
(Blender's -Y, which the glTF exporter turns into +Z).
"""

import math
import os
import sys

import bpy

# --- The palette: from the user's harbor picture --------------------------------------------------

PALETTE = {
    "stone": (0.54, 0.51, 0.48),
    "stone_dark": (0.47, 0.45, 0.42),
    "stone_light": (0.58, 0.55, 0.51),
    "plaster": (0.82, 0.76, 0.64),
    "plaster_grey": (0.55, 0.58, 0.60),
    "timber": (0.24, 0.16, 0.11),
    "roof_red": (0.55, 0.20, 0.17),
    "roof_brown": (0.62, 0.52, 0.42),
    "wood": (0.45, 0.30, 0.18),
    "window": (0.12, 0.13, 0.16),
    "door": (0.30, 0.19, 0.12),
    "ink": (0.06, 0.05, 0.05),
    "plaster_blue": (0.66, 0.69, 0.70),
    "hull_dark": (0.47, 0.30, 0.17),
    "hull_wale": (0.55, 0.40, 0.25),
    "hull_light": (0.60, 0.44, 0.28),
    "hull_wale_dark": (0.26, 0.17, 0.11),
    "hull_warm": (0.55, 0.36, 0.20),
    "wale_tan": (0.74, 0.60, 0.42),
    "hull_gold": (0.72, 0.55, 0.30),
    "hull_mid": (0.48, 0.33, 0.20),
    "wale_light": (0.70, 0.58, 0.40),
    "deck": (0.40, 0.29, 0.19),
    "sailcloth": (0.97, 0.96, 0.93),
    "sailcloth_lit": (0.93, 0.91, 0.86),
    "jibcloth_lit": (0.95, 0.93, 0.88),
    "flag_red": (0.75, 0.15, 0.13),
    "flag_white": (0.95, 0.95, 0.95),
}

_materials = {}


def mat(name):
    """One flat colour material per palette entry, shared by every model."""
    if name in _materials:
        return _materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    # The palette is picked as on screen (sRGB); Blender's colours are linear.
    r, g, b = (c ** 2.2 for c in PALETTE[name])
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
    if name.endswith("_lit"):
        # Glows a little in its own colour, so a sail turned from the sun still reads pale.
        bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.6 if name.startswith("jib") else 0.12
    _materials[name] = m
    return m


# --- Building blocks --------------------------------------------------------------------------------

def _finish(obj, material):
    obj.data.materials.append(mat(material))
    for poly in obj.data.polygons:
        poly.use_smooth = False
    return obj


def box(parts, centre, size, material, turn=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre, rotation=(0, 0, turn))
    obj = bpy.context.active_object
    obj.scale = size
    parts.append(_finish(obj, material))
    return obj


def cylinder(parts, base, radius, height, material, sides=10, top_radius=None):
    if top_radius is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=height,
                                            location=(base[0], base[1], base[2] + height / 2.0))
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=radius, radius2=top_radius, depth=height,
                                        location=(base[0], base[1], base[2] + height / 2.0))
    obj = bpy.context.active_object
    parts.append(_finish(obj, material))
    return obj


def mesh(parts, verts, faces, material):
    data = bpy.data.meshes.new("part")
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new("part", data)
    bpy.context.collection.objects.link(obj)
    parts.append(_finish(obj, material))
    return obj


def gable_roof(parts, centre, length, span, rise, material, overhang=0.12, along_x=True, gable="plaster"):
    """A pitched roof on walls `span` across: the gable walls as a solid triangle in `gable`, and two
    roof slabs over them reaching `overhang` past the walls. Eaves at centre's height; the ridge
    runs along x (along_x) or along y, `length` long."""
    cx, cy, cz = centre

    def at(u, v, w):
        # u across the span, v along the ridge, w up.
        return (cx + v, cy + u, cz + w) if along_x else (cx + u, cy + v, cz + w)

    h = span / 2
    hl = length / 2
    verts = [at(-h, -hl, 0), at(h, -hl, 0), at(0, -hl, rise), at(-h, hl, 0), at(h, hl, 0), at(0, hl, rise)]
    faces = [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (0, 3, 5, 2), (1, 2, 5, 4)]
    mesh(parts, verts, faces, gable)
    t = 0.07
    run = h + overhang
    drop = rise * run / h
    for s in (-1, 1):
        # The slab's top: from the ridge down past the eave; then its underside t below.
        top = [at(0, -hl - overhang, rise + t), at(s * run, -hl - overhang, rise + t - drop),
               at(s * run, hl + overhang, rise + t - drop), at(0, hl + overhang, rise + t)]
        bottom = [at(0, -hl - overhang, rise), at(s * run, -hl - overhang, rise - drop),
                  at(s * run, hl + overhang, rise - drop), at(0, hl + overhang, rise)]
        verts = top + bottom
        faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        mesh(parts, verts, faces, material)


def crenels(parts, centre, length, depth, height, material, along_x=True, every=0.32):
    """A row of merlons along a wall top."""
    count = max(2, int(length / every))
    step = length / count
    for i in range(count):
        if i % 2:
            continue
        offset = -length / 2 + step * (i + 0.5)
        at = (centre[0] + offset, centre[1], centre[2] + height / 2) if along_x else (centre[0], centre[1] + offset, centre[2] + height / 2)
        box(parts, at, (step, depth, height) if along_x else (depth, step, height), material)


def bevel(obj, width=0.025):
    """Softened edges that catch the light, as the picture's models have."""
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = 1
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(40)


def join(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    # The joined object takes the first part's transform (a box's stretch); bake it into the mesh,
    # so the model's origin is the world's and its scale 1.
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


## Draw the ink line as an inverted hull on each model (for the exported .glb); the harbor scene
## turns it off and draws its lines with Freestyle instead.
INK_HULL = True


def ink_outline(obj, thickness=0.035):
    """The dark line round each model, as the user's pictures draw them: an inverted hull."""
    bevel(obj)
    if not INK_HULL:
        return
    obj.data.materials.append(mat("ink"))
    ink = obj.modifiers.new("ink", "SOLIDIFY")
    ink.thickness = thickness
    ink.offset = 1.0
    ink.use_flip_normals = True
    ink.material_offset = len(obj.data.materials) - 1
    mat("ink").use_backface_culling = True


# --- The models ---------------------------------------------------------------------------------------

def house(name="house_a", width=1.2, depth=1.6, floors=2, roof="roof_red", plaster="plaster", jetty=0.07, framed=True):
    """A half-timbered town house, its gable to the front as the user's picture draws the town: a
    stone plinth, plastered storeys in a dark frame, each upper storey jutting out, small dark
    windows, a door, a steep roof with its ridge running back, the gable framed. Front towards -Y."""
    parts = []
    storey = 0.85
    beam = "timber" if framed else plaster
    box(parts, (0, 0, 0.08), (width + 0.06, depth + 0.06, 0.16), "stone")
    for f in range(floors):
        w = width + jetty * 2 * f
        d = depth + jetty * 2 * f
        z0 = 0.16 + f * storey
        box(parts, (0, 0, z0 + storey / 2), (w, d, storey), plaster)
        for side in (-1, 1):
            y = side * (d / 2 + 0.012)
            for x in (-w / 2, w / 2):
                box(parts, (x, y, z0 + storey / 2), (0.07, 0.03, storey), beam)
            for z in (z0 + 0.04, z0 + storey - 0.04):
                box(parts, (0, y, z), (w, 0.03, 0.07), beam)
            box(parts, (0, y, z0 + storey / 2), (0.05, 0.03, storey), beam)
            for cx in (-w / 4, w / 4):
                if f == 0 and side == -1 and cx > 0:
                    box(parts, (cx, y - 0.005, z0 + 0.3), (0.24, 0.03, 0.5), "door")
                else:
                    box(parts, (cx, y - 0.005, z0 + storey * 0.58), (0.17, 0.03, 0.24), "window")
        for side in (-1, 1):
            x = side * (w / 2 + 0.012)
            for y in (-d / 2, 0.0, d / 2):
                box(parts, (x, y, z0 + storey / 2), (0.03, 0.06, storey), beam)
            box(parts, (x, 0, z0 + storey * 0.55), (0.03, d, 0.06), beam)
    top = 0.16 + floors * storey
    w = width + jetty * 2 * (floors - 1)
    d = depth + jetty * 2 * (floors - 1)
    rise = w * 0.95
    gable_roof(parts, (0, 0, top), d, w, rise, roof, overhang=0.1, along_x=False, gable=plaster)
    # The gables front and back: a king post and a window.
    for side in (-1, 1):
        y = side * (d / 2)
        box(parts, (0, y + side * 0.02, top + rise * 0.4), (0.06, 0.03, rise * 0.8), beam)
        box(parts, (0, y + side * 0.025, top + rise * 0.3), (0.16, 0.03, 0.2), "window")
    box(parts, (w * 0.2, d * 0.2, top + rise * 0.7), (0.18, 0.18, rise * 0.7), "stone_dark")
    obj = join(parts, name)
    ink_outline(obj, 0.015)
    return obj


def castle(name="castle"):
    """The harbor's fort as the user's picture draws it, solid all round so it reads at a three-quarter
    view: a square curtain wall with a walk along its top (merlons on both edges), an arcade of arches
    along the front, slim round crenellated towers at the corners and a fifth beside the front-left
    one, and a hall with a steep red roof standing in the courtyard. Front -Y."""
    parts = []
    width, depth, wall_h, thick = 3.6, 3.0, 1.5, 0.5
    hx, hy = width / 2, depth / 2
    for side in (-1, 1):
        box(parts, (0, side * hy, wall_h / 2), (width, thick, wall_h), "stone")
        box(parts, (side * hx, 0, wall_h / 2), (thick, depth, wall_h), "stone")
        for edge in (-1, 1):
            crenels(parts, (0, side * hy + edge * (thick / 2 - 0.05), wall_h), width, 0.1, 0.18, "stone", along_x=True, every=0.2)
            crenels(parts, (side * hx + edge * (thick / 2 - 0.05), 0, wall_h), depth, 0.1, 0.18, "stone", along_x=False, every=0.2)
    # The walk's paving shows from above, a shade lighter.
    for side in (-1, 1):
        box(parts, (0, side * hy, wall_h + 0.005), (width, thick * 0.8, 0.01), "stone_light")
        box(parts, (side * hx, 0, wall_h + 0.005), (thick * 0.8, depth, 0.01), "stone_light")
    # The arcade along the front: arches with dark openings, a string course over them.
    for k in range(4):
        x = -1.2 + k * 0.8
        box(parts, (x, -hy - thick / 2 - 0.005, 0.3), (0.44, 0.02, 0.6), "window")
        cylinder(parts, (x, -hy - thick / 2 + 0.005, 0.6), 0.22, 0.02, "window", sides=12).rotation_euler = (math.pi / 2, 0, 0)
    box(parts, (0, -hy - thick / 2 - 0.01, 0.98), (width, 0.04, 0.06), "stone_dark")
    tower_h = 2.5
    r = 0.36
    for cx, cy in [(-hx, -hy), (hx, -hy), (-hx, hy), (hx, hy), (-hx + 0.62, -hy - 0.05)]:
        cylinder(parts, (cx, cy, 0), r, tower_h, "stone_dark", sides=12)
        cylinder(parts, (cx, cy, tower_h - 0.2), r, 0.2, "stone_dark", sides=12, top_radius=r * 1.25)
        for k in range(12):
            if k % 2:
                continue
            a = math.tau * k / 12
            box(parts, (cx + math.cos(a) * r * 1.15, cy + math.sin(a) * r * 1.15, tower_h + 0.1), (0.12, 0.12, 0.2), "stone_dark", turn=a)
        for z in (0.55, 0.78):
            a = -math.pi / 2
            box(parts, (cx, cy - r * 1.0, tower_h * z), (0.06, 0.03, 0.2), "window")
    # The hall in the courtyard, its steep red roof over the wall, nearer the left.
    box(parts, (-0.55, 0.2, 1.0), (1.3, 1.0, 2.0), "stone_light")
    gable_roof(parts, (-0.55, 0.2, 2.0), 1.0, 1.3, 0.9, "roof_red", overhang=0.06, along_x=False, gable="stone_light")
    obj = join(parts, name)
    ink_outline(obj, 0.02)
    return obj


def kontor(name="kontor"):
    """The harbor's trading house as the user's picture draws it: a tall block of three storeys in
    pale blue-grey plaster on a stone plinth, rows of small dark windows in white frames on the front
    and the side, a brown door, dark corner quoins, and a hipped red roof with a chimney. Front -Y."""
    parts = []
    w, d, floors, storey = 1.7, 1.25, 3, 0.62
    h = floors * storey
    box(parts, (0, 0, 0.06), (w + 0.06, d + 0.06, 0.12), "stone")
    box(parts, (0, 0, 0.12 + h / 2), (w, d, h), "plaster_blue")
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(parts, (sx * w / 2, sy * d / 2, 0.12 + h / 2), (0.06, 0.06, h), "stone")
    for f in range(floors):
        z = 0.12 + storey * (f + 0.55)
        for k in range(4):
            x = -w / 2 + w * (k + 0.5) / 4
            if f == 0 and k == 2:
                box(parts, (x, -d / 2 - 0.012, 0.12 + 0.26), (0.2, 0.03, 0.44), "door")
                continue
            box(parts, (x, -d / 2 - 0.01, z), (0.19, 0.02, 0.26), "plaster")
            box(parts, (x, -d / 2 - 0.018, z), (0.13, 0.02, 0.2), "window")
        for k in range(3):
            y = -d / 2 + d * (k + 0.5) / 3
            box(parts, (w / 2 + 0.01, y, z), (0.02, 0.19, 0.26), "plaster")
            box(parts, (w / 2 + 0.018, y, z), (0.02, 0.13, 0.2), "window")
        box(parts, (0, -d / 2 - 0.008, 0.12 + storey * f), (w, 0.02, 0.04), "stone")
    # A hipped roof: four slopes up to a short ridge.
    top = 0.12 + h
    o = 0.1
    rise = 0.62
    ridge = w * 0.32
    v = [(-w / 2 - o, -d / 2 - o, top), (w / 2 + o, -d / 2 - o, top), (w / 2 + o, d / 2 + o, top), (-w / 2 - o, d / 2 + o, top),
         (-ridge, 0, top + rise), (ridge, 0, top + rise)]
    mesh(parts, v, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)], "roof_red")
    box(parts, (w * 0.22, d * 0.12, top + rise * 0.8), (0.16, 0.16, 0.5), "stone")
    obj = join(parts, name)
    ink_outline(obj, 0.015)
    return obj


def _loft(parts, rings, material, close_ends=True):
    """A skin through rings of points (each ring the same count), quads between neighbours."""
    verts = [v for ring in rings for v in ring]
    n = len(rings[0])
    faces = []
    for r in range(len(rings) - 1):
        for k in range(n - 1):
            a = r * n + k
            faces.append((a, a + 1, a + n + 1, a + n))
    if close_ends:
        faces.append(tuple(range(n - 1, -1, -1)))
        last = (len(rings) - 1) * n
        faces.append(tuple(range(last, last + n)))
    return mesh(parts, verts, faces, material)


def _sail(parts, x, bottom, height, half_w, brace, belly_k=0.5, taper=0.2, material="sailcloth_lit"):
    """A square sail on a mast at x: a grid across the ship, bellied towards the bow and braced round
    the mast by `brace`, a little narrower at its head."""
    cols, rows = 5, 4
    grid = []
    for r in range(rows + 1):
        v = r / rows
        row = []
        for c in range(cols + 1):
            u = c / cols
            y = (u - 0.5) * 2 * half_w * (1 - taper * v)
            belly = math.sin(math.pi * u) * math.sin(math.pi * (0.2 + 0.8 * v)) * half_w * belly_k
            row.append((x + belly * math.cos(brace) - y * math.sin(brace), belly * math.sin(brace) + y * math.cos(brace),
                        bottom + v * height))
        grid.append(row)
    verts = [p for row in grid for p in row]
    faces = [(r * (cols + 1) + c, r * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c)
             for r in range(rows) for c in range(cols)]
    sail = mesh(parts, verts, faces, material)
    # Smooth, so the belly shades softly instead of in a quilted grid.
    for poly in sail.data.polygons:
        poly.use_smooth = True


def ship(name="ship", length=4.0, masts=3, tiers=2, brace=0.6, beam_k=0.26, stern=1.0, hull="hull_dark",
         wale="hull_wale", ports=5, rise=1.0, mast_k=1.0, freeboard=1.0, lateen=False, jib=False, jibs=1,
         port_band=False, spritsail=False, mizzen_small=False):
    """A sailing ship as the user's picture draws them, bow towards +X, waterline at z 0: a deep hull
    with tall sides of brown strakes, a pale rail and a dark wale, rising to a forecastle and a high
    quarterdeck, a long bowsprit with a small spritsail, square sails on the fore and main masts,
    deeply bellied and braced nearly fore and aft so they show tall and narrow from the side, a
    lateen on the mizzen (lateen) or square sails there, a jib (jib), and a pennant at the main top."""
    parts = []
    half = length / 2
    beam = length * beam_k
    stations = 21
    sections = 9

    def sheer(t):  # t from -1 (stern) to 1 (bow)
        quarter = 0.07 * stern * min(1.0, max(0.0, (-0.45 - t) / 0.45))
        fore = 0.03 * min(1.0, max(0.0, (t - 0.55) / 0.3))
        return length * (0.12 * freeboard + 0.03 * rise * t * t + quarter + fore)

    def width(t):
        # Full amidships, a fine entry at the bow, a broad flat stern for the transom.
        bow = max(0.0, t) ** 1.6
        return beam / 2 * max(0.04, (1 - bow) ** 0.9 * (1 - 0.18 * max(0.0, -t) ** 3))

    def depth(t):
        return length * 0.085 * (1 - abs(t) ** 3)

    def x_at(t):
        return t * half * (1.0 if t < 0 else 1.08)

    rings = []
    for i in range(stations):
        t = -1 + 2 * i / (stations - 1)
        w, d, top = width(t), depth(t), sheer(t)
        ring = []
        for k in range(sections):
            a = math.pi * k / (sections - 1)
            # Round bilges and a vee to the keel; tumblehome near the rail.
            c, sn = math.cos(a), math.sin(a)
            y = -w * (abs(c) ** 0.7) * (1 if c >= 0 else -1) * (0.9 if k in (0, sections - 1) else 1.0)
            z = top - (top + d) * sn ** 0.85
            ring.append((x_at(t), y, z))
        rings.append(ring)
    _loft(parts, rings, hull)
    # Strakes: a pale rail at the top, a dark wale lower down, gun ports between if any.
    for side in (-1, 1):
        for lo, hi, mat_name in ((0.9, 1.0, wale), (0.5, 0.56, "hull_wale_dark")):
            band = []
            for i in range(stations):
                t = -1 + 2 * i / (stations - 1)
                w = width(t) * (0.93 if hi == 1.0 else 1.0) * 1.01
                band.append([(x_at(t), side * w, sheer(t) * hi), (x_at(t), side * w, sheer(t) * lo)])
            _loft(parts, band, mat_name, close_ends=False)
        if port_band and ports:
            # A dark band along the gun deck, the ports in it, as the picture's frigate.
            band = []
            for i in range(2, stations - 2):
                t = -1 + 2 * i / (stations - 1)
                w = width(t) * 1.012
                band.append([(x_at(t), side * w, sheer(t) * 0.86), (x_at(t), side * w, sheer(t) * 0.56)])
            _loft(parts, band, "hull_wale_dark", close_ends=False)
        for g in range(ports):
            gx = -half * 0.5 + g * half * 1.1 / max(ports - 1, 1)
            t = gx / half
            box(parts, (gx, side * width(t) * 1.03, sheer(t) * 0.71), (length * 0.032, 0.012, length * 0.04),
                "wale_light" if port_band else "window")
    deck = [(x_at(-0.97), 0), (x_at(-0.6), -width(-0.6) * 0.9), (x_at(0.6), -width(0.6) * 0.9), (x_at(1.0), 0),
            (x_at(0.6), width(0.6) * 0.9), (x_at(-0.6), width(-0.6) * 0.9)]
    mesh(parts, [(x, y, sheer(x / half) - length * 0.015) for x, y in deck], [tuple(range(len(deck)))], "deck")
    # The stern: a flat transom with an overhanging gallery of windows, and a quarter gallery on each side.
    sw = width(-1.0)
    top_s = sheer(-1.0)
    box(parts, (-half - length * 0.012, 0, top_s * 0.72), (length * 0.03, sw * 2.1, top_s * 0.56), wale)
    for k in range(4):
        box(parts, (-half - length * 0.028, -sw * 0.75 + k * sw * 0.5, top_s * 0.78), (0.01, length * 0.022, length * 0.03), "window")
    box(parts, (-half - length * 0.03, 0, top_s * 0.6), (0.012, sw * 2.1, length * 0.008), "hull_wale_dark")
    for side in (-1, 1):
        qx = -half * 0.88
        box(parts, (qx, side * (width(-0.88) + length * 0.012), sheer(-0.88) * 0.78), (length * 0.07, length * 0.025, sheer(-0.88) * 0.3), wale)
        box(parts, (qx, side * (width(-0.88) + length * 0.026), sheer(-0.88) * 0.8), (length * 0.045, 0.01, length * 0.022), "window")
    # A stern lantern on a post.
    cylinder(parts, (-half * 0.98, 0, top_s), length * 0.004, length * 0.05, "timber", sides=5)
    box(parts, (-half * 0.98, 0, top_s + length * 0.06), (length * 0.018, length * 0.018, length * 0.024), "sailcloth_lit")
    # The bow: a curved stem rising from the keel to a beakhead under the bowsprit.
    stem = []
    for k in range(6):
        u = k / 5
        ang = u * math.pi / 2
        stem.append((x_at(1.0) + length * 0.06 * math.sin(ang), -depth(0.9) * (1 - u) + sheer(1.0) * u))
    verts = [(x, -length * 0.008, z) for x, z in stem] + [(x, length * 0.008, z) for x, z in stem]
    mesh(parts, verts, [(k, k + 1, 6 + k + 1, 6 + k) for k in range(5)], hull)
    beak = [(x_at(1.0), -width(0.9) * 0.6, sheer(1.0) * 0.82), (x_at(1.0) + length * 0.08, 0, sheer(1.0) * 0.9),
            (x_at(1.0), width(0.9) * 0.6, sheer(1.0) * 0.82), (x_at(1.0), 0, sheer(1.0) * 1.02)]
    mesh(parts, beak, [(0, 1, 3), (1, 2, 3), (0, 2, 1)], wale)
    # A rail on posts along each side's gunwale.
    for side in (-1, 1):
        for i in range(2, stations - 2, 2):
            t = -1 + 2 * i / (stations - 1)
            box(parts, (x_at(t), side * width(t) * 0.9, sheer(t) + length * 0.012), (length * 0.006, length * 0.006, length * 0.024), "timber")
        rail = []
        for i in range(1, stations - 1):
            t = -1 + 2 * i / (stations - 1)
            rail.append([(x_at(t), side * width(t) * 0.9, sheer(t) + length * 0.026), (x_at(t), side * width(t) * 0.9, sheer(t) + length * 0.02)])
        _loft(parts, rail, "timber", close_ends=False)
    # On deck: a hatch and a capstan amidships.
    dz = sheer(0.0) - length * 0.015
    box(parts, (-half * 0.15, 0, dz + length * 0.008), (length * 0.08, beam * 0.35, length * 0.016), "hull_wale_dark")
    cylinder(parts, (-half * 0.45, 0, dz), length * 0.014, length * 0.03, "timber", sides=8)
    # An anchor hanging at the bow.
    ax = half * 0.8
    box(parts, (ax, -(width(0.8) + length * 0.01), sheer(0.8) * 0.55), (length * 0.006, 0.01, sheer(0.8) * 0.45), "window")
    box(parts, (ax, -(width(0.8) + length * 0.01), sheer(0.8) * 0.33), (length * 0.035, 0.01, length * 0.006), "window")
    # The long bowsprit and a small spritsail hanging under its tip.
    bow_top = (x_at(1.0), 0, sheer(1.0))
    tip = (half * 1.6, 0, sheer(1.0) + length * 0.12)
    mesh(parts, [bow_top, tip, (bow_top[0], 0.025, bow_top[2]), (tip[0], 0.025, tip[2])], [(0, 1, 3, 2)], "timber")
    mesh(parts, [bow_top, tip, (bow_top[0], 0, bow_top[2] + 0.025), (tip[0], 0, tip[2] + 0.025)], [(0, 1, 3, 2)], "timber")
    if spritsail:
        _sail(parts, half * 1.4, sheer(1.0) - length * 0.03, length * 0.08, length * 0.07, brace, belly_k=0.6)
    # The masts: two or three with square sails, and an aft mast with a lateen (lateen).
    if masts == 3:
        plan = [(half * 0.46, 1.0), (-half * 0.06, 1.12), (-half * 0.58, 0.62 if mizzen_small else 0.8)]
    elif lateen:
        plan = [(half * 0.4, 1.0), (-half * 0.16, 1.08), (-half * 0.66, 0.62)]
    else:
        plan = [(half * 0.32, 1.0), (-half * 0.28, 1.08)]
    deck_z = sheer(0.0)
    mast_tops = []
    for idx, (x, tall_k) in enumerate(plan):
        tall = length * tall_k * mast_k
        aft = idx == len(plan) - 1 and len(plan) == 3
        if aft and lateen:
            # A broad lateen on a yard slanting at about 45 degrees, leaning aft over the stern.
            cylinder(parts, (x, 0, deck_z - 0.02), length * 0.008, tall * 0.8, "timber", sides=6)
            low = (x + length * 0.1, 0, deck_z + tall * 0.18)
            high = (x - length * 0.17, 0, deck_z + tall * 0.55)
            mesh(parts, [low, high, (high[0], 0.015, high[2]), (low[0], 0.015, low[2])], [(0, 1, 2, 3)], "timber")
            foot = (x - length * 0.14, 0, deck_z + tall * 0.1)
            mesh(parts, [low, high, foot], [(0, 1, 2)], "sailcloth_lit")
            mesh(parts, [low, foot, high], [(0, 1, 2)], "sailcloth_lit")
            continue
        n = 1 if (aft and mizzen_small) else tiers
        top_z = deck_z
        for k in range(n):
            # Broad sails, about as wide as tall, a small gap between the tiers.
            # Taller than wide (about 1:1.6), a thin gap between tiers.
            # A large course below, smaller topsails over it, the tiers overlapping a little.
            bottom = deck_z + tall * (0.16 + (0.0 if k == 0 else 0.29 + 0.21 * (k - 1)))
            height = tall * (0.31 if k == 0 else 0.23 - 0.03 * (k - 1))
            w = length * (0.33 if k == 0 else 0.25 - 0.04 * (k - 1)) / 2 * (0.6 if (aft and mizzen_small) else 1.0)
            box(parts, (x, 0, bottom + height + 0.008), (length * 0.006, w * 2.05, length * 0.006), "timber")
            _sail(parts, x, bottom, height, w, brace + (0.15 if idx == 0 else -0.1 if idx == 1 else 0.05), belly_k=0.6)
            top_z = bottom + height
        # A thin mast, hardly above its top sail.
        # A thin mast with its bare top standing clear above the top sail.
        cylinder(parts, (x, 0, deck_z - 0.02), length * 0.008, top_z - deck_z + length * 0.12, "timber", sides=6, top_radius=length * 0.005)
        mast_tops.append((x, top_z + length * 0.12))
    for jn in range(jibs if jib else 0):
        # A slim jib, turned a little to the light so it reads pale, not a dark sheet.
        # Steep white jibs fanning from the foremast high up down to the bowsprit.
        # Separate overlapping triangles, each from its own point on the bowsprit, offset across.
        top_z = deck_z + length * plan[0][1] * mast_k * (0.66 - 0.13 * jn)
        jtip = (half * (1.58 - 0.16 * jn), -length * 0.012 * jn, sheer(1.0) + length * (0.11 - 0.025 * jn))
        low = (x_at(0.86) - length * 0.05 * jn, -length * (0.03 + 0.012 * jn), sheer(0.86) + length * 0.03)
        mesh(parts, [jtip, (plan[0][0] + 0.01, 0, top_z), low], [(0, 1, 2)], "jibcloth_lit")
        mesh(parts, [jtip, low, (plan[0][0] + 0.01, 0, top_z)], [(0, 1, 2)], "jibcloth_lit")
    # A pale pennant at the main top.
    mx, top_z = max(mast_tops, key=lambda m: m[1]) if mast_tops else (0.0, deck_z + length)
    mesh(parts, [(mx, 0, top_z), (mx - length * 0.1, 0, top_z - length * 0.015), (mx, 0, top_z - length * 0.04)], [(0, 1, 2)], "sailcloth")
    obj = join(parts, name)
    ink_outline(obj, 0.01)
    return obj


MODELS = {
    "kontor": lambda: kontor("kontor"),
    "house_a": lambda: house("house_a", 1.6, 1.3, 2, "roof_red"),
    "castle": castle,
}


# --- The scene, the export and the preview ---------------------------------------------------------

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()


def export(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB")


def preview(objects, path):
    """All the models in a row, lit like the harbor picture: a pale sky, a warm sun from the left."""
    scene = bpy.context.scene
    x = 0.0
    for obj in objects:
        width = obj.dimensions.x
        obj.location.x = x + width / 2
        x += width + 1.2
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.78, 0.85, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
    scene.world = world
    bpy.ops.mesh.primitive_plane_add(size=60, location=(x / 2, 0, 0))
    ground = bpy.context.active_object
    ground.data.materials.append(bpy.data.materials.new("grass"))
    ground.data.materials[0].use_nodes = True
    ground.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.55, 0.28, 1)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(-40)))
    bpy.context.active_object.data.energy = 4.5
    bpy.context.active_object.data.color = (1.0, 0.95, 0.88)
    # The harbor picture's view: from the sea, a little above, looking down at about 25 degrees.
    bpy.ops.object.camera_add(location=(x / 2, -16, 7.5), rotation=(math.radians(66), 0, 0))
    scene.camera = bpy.context.active_object
    scene.camera.data.lens = 45
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[0] if argv else "assets/models")
    names = argv[1:] or list(MODELS)
    os.makedirs(out, exist_ok=True)
    clear()
    built = []
    for name in names:
        obj = MODELS[name]()
        export(obj, os.path.join(out, name + ".glb"))
        built.append(obj)
    preview(built, os.path.join(out, "preview.png"))
    print("BUILT", ", ".join(names), "->", out)


if __name__ == "__main__":
    main()
