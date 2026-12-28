"""The forts and town buildings of issue #31 (Tripo models from pictures, tools/comfyui/tripo_make.json
fort_1..5, house_a..c, church) for every scene that shows them close by: the fleet and port boards'
view (render_view.py), the kontor's fort button (kontor_ny/fort_render.py) and the book's harbor and
fort pages (book_ny/book_render.py). Imported inside Blender.

    fort(size, damage)      PFORTS' and HFORT's seven sizes (0..6) and six damages, one joined object
    building(name, h)       house_a, house_b, house_c, church

The forts, after the originals' sprites: size 0 a sandstone square with a tower on its front and a dark
hall, 1 a wider one with a second, grey tower at the right, 2 to 5 the grey castle growing (two front
towers, the back right one from size 4, the back left one from size 5), 6 the white one with gilt domes.
All stand on z 0 about their middle, one unit wide before the turn, the front to -y; TALL draws them as
tall as the originals.

Damage, as the originals show it: the towers go first, then the walls crumble unevenly down to about
half their height, the tops black with soot, no flames. The mesh is cut under a ragged surface that
only ever sinks with the damage: every small face above it is gone, so the breaks are jagged.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")

# The model of each size, how much taller than made it is drawn, its colours' saturation and value
# (the delit textures come stronger than the originals' sandstone), a turn that brings its towers
# where the original's stand, and the back towers it has not got yet ((x, y) of their middles, of a half width of 1).
FORTS = [
    dict(glb="fort_1", tall=1.15, sat=0.85, val=0.62, turn=30),
    dict(glb="fort_2", tall=1.35, sat=0.7, val=0.64, turn=62),
    dict(glb="fort_4", tall=1.45, sat=0.35, val=0.92, without=[(-0.78, 0.78), (0.78, 0.78)]),
    dict(glb="fort_4", tall=1.35, sat=0.35, val=0.92, without=[(-0.78, 0.78), (0.78, 0.78)]),
    dict(glb="fort_4", tall=1.5, sat=0.35, val=0.92, without=[(-0.78, 0.78)]),
    dict(glb="fort_4", tall=1.55, sat=0.35, val=0.92),
    dict(glb="fort_5", tall=1.45, sat=1.0, val=1.05),
]
# How high the ragged edge stands per damage (of the fort's height), how ragged it is, and how far
# below it the soot reaches.
EDGE = [9.0, 0.93, 0.84, 0.72, 0.56, 0.42]
RAGGED = [0.0, 0.05, 0.08, 0.11, 0.12, 0.11]
SOOT = [0.0, 0.3, 0.45, 0.6, 0.75, 0.85]
SOOT_DEPTH = 0.16
# Holes shot in the walls: the damage each comes with and how deep it goes for every damage past it.
HOLES = 7
STONE = 0.055

_cache = {}


def _import(name):
    """The model, joined, its front to -y, one unit across, on z 0."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
    new = [o for o in bpy.context.scene.objects if o not in before]
    bpy.context.view_layer.update()
    obj = next(o for o in new if o.type == "MESH")
    mw = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)
    for o in new:
        if o is not obj:
            bpy.data.objects.remove(o)
    me = obj.data
    me.transform(Matrix.Rotation(math.radians(-90), 4, "Z") @ mw)
    lo, hi = bounds(me)
    k = 1.0 / (hi.x - lo.x)
    me.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    for p in me.polygons:
        p.use_smooth = False
    return obj


def bounds(me):
    return (Vector([min(v.co[i] for v in me.vertices) for i in range(3)]),
            Vector([max(v.co[i] for v in me.vertices) for i in range(3)]))


def _grade(obj, sat, val):
    """The texture's colours through a saturation and value of their own, times the "Soot" colours."""
    for slot in obj.material_slots:
        mat = slot.material = slot.material.copy()
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = sat, val
        soot = nt.nodes.new("ShaderNodeVertexColor")
        soot.layer_name = "Soot"
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY"
        nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], mul.inputs[0])
        nt.links.new(soot.outputs["Color"], mul.inputs[1])
        nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
        for name in ("Metallic", "Roughness"):
            for link in list(bsdf.inputs[name].links):
                nt.links.remove(link)
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.0, 0.9


def _edge(damage, height, wall, holes, rnd_at):
    """The ragged surface's height over (x, y), in steps of STONE, as masonry breaks."""
    def at(x, y):
        x, y = (math.floor(x / STONE) + 0.5) * STONE, (math.floor(y / STONE) + 0.5) * STONE
        h = EDGE[damage] * height
        n = noise.noise(Vector((x * 5.0, y * 5.0, rnd_at))) + 0.6 * noise.cell(Vector((x / STONE, y / STONE, rnd_at + 5.0))) - 0.3
        h += RAGGED[damage] * height * n
        for hx, hy, r, first in holes:
            if damage >= first:
                d = math.hypot(x - hx, y - hy) / r
                if d < 1.0:
                    deep = wall * min(0.75, 0.22 * (damage - first + 1)) * (1.0 - d * d)
                    h = min(h, wall - deep + 0.02 * n)
        return h
    return at


def _pieces(bm):
    """The mesh's faces by the pieces that hang together."""
    seen = set()
    for first in list(bm.faces):
        if first in seen:
            continue
        piece, queue = [], [first]
        seen.add(first)
        while queue:
            f = queue.pop()
            piece.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        queue.append(g)
        yield piece


def _whole(bm):
    """Of each face, the piece it belongs to before the cut: how many faces that has and its foot."""
    layer = bm.faces.layers.int.new("piece")
    whole = []
    for piece in list(_pieces(bm)):
        for f in piece:
            f[layer] = len(whole)
        whole.append((len(piece), min(v.co.z for f in piece for v in f.verts)))
    return layer, whole


def _drop_scraps(bm, low, layer, whole):
    """Pieces the cut left hanging in the air: the small ones that reach neither down to low nor to the
    foot of what they were part of (a tower stands on the wall as a piece of its own)."""
    for piece in list(_pieces(bm)):
        count, foot = whole[piece[0][layer]]
        z = min(v.co.z for f in piece for v in f.verts)
        if z > low and (z > foot + 0.01 or len(piece) < 0.35 * count):
            bmesh.ops.delete(bm, geom=piece, context="FACES")


def fort(size, damage):
    """The fort of size (0..6) at damage (0..5): a new object in the scene, its front to -y."""
    spec = FORTS[size]
    obj = _import(spec["glb"])
    me = obj.data
    me.transform(Matrix.Rotation(math.radians(spec.get("turn", 0)), 4, "Z") @ Matrix.Diagonal((1, 1, spec["tall"], 1)))
    lo, hi = bounds(me)
    height = hi.z
    half = Vector((hi.x, hi.y))
    bm = bmesh.new()
    bm.from_mesh(me)
    # The seams of its texture closed, or a tower's shaft is loose from its foot.
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    # Long faces split, so the edge has corners to sink.
    for _ in range(5):
        long = [e for e in bm.edges if e.calc_length() > 0.03]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    # The wall's height: the top of the front between the towers, below its crown.
    wall = height * WALL[spec["glb"]]
    for tx, ty in spec.get("without", []):
        c = Vector((tx * half.x, ty * half.y))
        gone = [v for v in bm.verts if (v.co.xy - c).length < 0.36 * half.x and v.co.z > wall * 0.97]
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
    sooty = bm.loops.layers.color.new("Soot")
    if damage:
        layer, whole = _whole(bm)
        rnd = random.Random(40 + size)
        holes = []
        for k in range(HOLES):
            # Between the corners: a hole under a tower would cut it off.
            along = rnd.uniform(-0.42, 0.42)
            side = [(along, -0.9), (0.9, along), (along, 0.9)][k % 3]
            holes.append((side[0] * half.x, side[1] * half.y, rnd.uniform(0.09, 0.17), 1 + (k * 2) % 5))
        at = _edge(damage, height, wall, holes, 3.7 + size)
        top = {v: at(v.co.x, v.co.y) for v in bm.verts}
        gone = []
        for f in bm.faces:
            c = f.calc_center_median()
            if c.z > at(c.x, c.y):
                gone.append(f)
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        _drop_scraps(bm, wall * 0.5, layer, whole)
    for f in bm.faces:
        for loop in f.loops:
            shade = 1.0
            if damage:
                v = loop.vert
                near = 1.0 - min(1.0, max(0.0, (top[v] - v.co.z) / (SOOT_DEPTH * height)))
                shade = 1.0 - SOOT[damage] * (0.12 + 0.88 * near)
            loop[sooty] = (shade, shade * 0.98, shade * 0.95, 1.0)
    bm.to_mesh(me)
    bm.free()
    me.update()
    _grade(obj, spec["sat"], spec["val"])
    return obj


# The top of each fort's wall, of its height (measured on the models).
WALL = {"fort_1": 0.62, "fort_2": 0.6, "fort_4": 0.56, "fort_5": 0.5}


def building(name, height=1.0, colour=(1.0, 1.0, 1.0)):
    """house_a, house_b, house_c or church, height tall, on z 0, its front to -y, its colours times
    colour. The mesh is shared: a town of a hundred houses keeps four."""
    if name not in _cache or _cache[name].name not in bpy.data.meshes:
        obj = _import(name)
        _, hi = bounds(obj.data)
        obj.data.transform(Matrix.Scale(1.0 / hi.z, 4))
        for mat in obj.data.materials:
            nt = mat.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            info = nt.nodes.new("ShaderNodeObjectInfo")
            mul = nt.nodes.new("ShaderNodeVectorMath")
            mul.operation = "MULTIPLY"
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = MUTED.get(name, 1.0)
            nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], mul.inputs[0])
            nt.links.new(info.outputs["Color"], mul.inputs[1])
            nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
        _cache[name] = obj.data
        bpy.data.objects.remove(obj)
    out = bpy.data.objects.new(name, _cache[name])
    out.scale = (height, height, height)
    out.color = (*colour, 1.0)
    bpy.context.scene.collection.objects.link(out)
    return out


# A town's houses by kind: how tall (as town_buildings.py's, a house one unit wide) and how often each
# comes in a village and in a city.
TOWN = {"house_a": (1.35, 1.0, 1.0), "house_b": (1.95, 0.0, 1.1), "house_c": (0.95, 0.25, 0.5)}
CHURCH = 2.5
# The delit brick and plaster came stronger than the rest of the town's colours.
MUTED = {"house_b": 0.82, "house_c": 0.9}
WALLS = [(1.0, 1.0, 1.0), (1.0, 0.92, 0.78), (0.9, 0.84, 0.76), (0.97, 0.88, 0.84)]


def town_house(rnd, city=0.0):
    """One of the town's houses, city (0..1) how much of a city it stands in, and its height."""
    names = list(TOWN)
    name = rnd.choices(names, [TOWN[n][1] * (1 - city) + TOWN[n][2] * city for n in names])[0]
    height = TOWN[name][0] * rnd.uniform(0.9, 1.12)
    return building(name, height, rnd.choice(WALLS)), height


def forget():
    """After the scene is reset: the shared meshes are gone."""
    _cache.clear()
