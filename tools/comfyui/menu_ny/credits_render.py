"""The credits' picture (CR_BACK, assets/menu/credits.png) for Grafikk: ny, rendered in Blender after the
original's composition: the pirate leans forward over his cannon, a rolled chart in the one fist, the other raised
round the hilt of a cutlass whose blade hangs straight down. He is a Tripo model made from words (models/pirate.glb,
issue 20), his blade straightened and his back bent; the cannon with the demon's face on its plate, its carriage and
the brass dome at the lower left are built here. He is on a transparent ground in his own colours: menu_sheets.py
gives him the original's red and gold and lays him on the old chart, and drawings.py washes him into the help's paper.
Beside OUT.png it writes OUT_parts.png, white where the cannon is and black where he is.

    Blender -b -P tools/comfyui/menu_ny/credits_render.py -- OUT.png

A unit of the board (640 x 480) is a hundredth of a metre here, seen at its own pixel at Y 0; x goes right, Z up,
Y away from the eye. MENU_SAMPLES overrides the samples for a quick look.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WIDTH, HEIGHT = 1280, 960  # the 640 x 480 screen at twice its pixels (a photo board's JPEG)
AWAY = 11.0                # how far the eye is from the board
PIRATE_SIZE = 3.75         # the model's height, hat to thighs, in metres
FACE, FACE_AT = (-0.081, 0.261), (314, 181)   # the middle of his face: across and up the model, and on the board
# He is bent about his neck until his raised fist stands as high as the original's; the head stays upright.
ROLL = 11.0
TURN = 6.0      # and he is turned a little towards the cannon
BLADE = 11.0    # how much the blade is turned to hang straight down


def at(x, y, depth=0.0):
    """The point seen at the board's pixel x, y, so far behind the board (or in front, below 0)."""
    k = (AWAY + depth) / AWAY / 100
    return Vector(((x - 320) * k, depth, (240 - y) * k))


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def turned(p, pivot, axis, degrees, much):
    """The points p turned about a line through pivot, each by its share of the degrees."""
    a = np.radians(degrees) * much
    axis = np.array(axis, float) / np.linalg.norm(axis)
    q = p - pivot
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return pivot + q * c + np.cross(axis, q) * s + axis * (q @ axis)[:, None] * (1 - c)


def pirate():
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "models/pirate.glb"))
    man = next(o for o in bpy.context.selected_objects if o.type == "MESH")
    man.data.transform(man.matrix_world)
    man.matrix_world = Matrix.Identity(4)
    man.parent = None
    mesh = man.data
    p = np.zeros(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    p -= (p.max(0) + p.min(0)) / 2
    # The cutlass's blade hangs straight down from the guard.
    blade = (p[:, 0] > np.where(p[:, 2] > -0.3, 0.04, -0.01)) & (p[:, 1] > np.where(p[:, 2] > -0.3, 0.29, 0.22)) & (p[:, 2] < 0.06)
    p[blade] = turned(p[blade], np.array([0.08, 0.342, 0.05]), (1, 0, 0), -BLADE, 1 - smooth(-0.01, 0.055, p[blade, 2]))
    # The body rolls about the neck (the model looks along +x, y is to our right).
    side = np.abs(p[:, 1] + 0.07)
    top, foot = np.where(side < 0.09, 0.265, 0.285), np.where(side < 0.09, 0.15, 0.2)
    body = 1 - smooth(foot, top, p[:, 2])
    p = turned(p, np.array([0.0, -0.07, 0.19]), (1, 0, 0), ROLL, body)
    p = turned(p, np.array([0.0, -0.07, 0.19]), (0, 0, 1), TURN, np.ones(len(p)))
    # To the board: the model's front towards the eye.
    p = p * PIRATE_SIZE
    q = np.stack([p[:, 1], -p[:, 0], p[:, 2]], 1)
    face = np.array([FACE[0], 0, FACE[1]]) * PIRATE_SIZE
    q += np.array(at(*FACE_AT)) - face
    mesh.vertices.foreach_set("co", q.ravel())
    mesh.update()
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    mesh.shade_smooth()
    return man


def metal(name, colour, rough=0.42, metallic=0.75, pits=0.35, scale=9.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    shader = n["Principled BSDF"]
    where = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = scale, 9, 0.68
    l.new(where.outputs["Object"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.62
    ramp.color_ramp.elements[0].color = (*[c * 0.35 for c in colour], 1)
    ramp.color_ramp.elements[1].color = (*colour, 1)
    l.new(noise.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs[0], shader.inputs["Base Color"])
    shader.inputs["Metallic"].default_value = metallic
    rougher = n.new("ShaderNodeMapRange")
    rougher.inputs["To Min"].default_value, rougher.inputs["To Max"].default_value = rough + 0.25, rough - 0.08
    l.new(noise.outputs[0], rougher.inputs[0])
    l.new(rougher.outputs[0], shader.inputs["Roughness"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = pits, 0.05
    l.new(noise.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], shader.inputs["Normal"])
    return m


def plain(name, colour, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
    return m


def worn(name):
    """Old bronze, black in its hollows and rubbed bright on its heights."""
    m = plain(name, (1, 1, 1), 0.55)
    n, l = m.node_tree.nodes, m.node_tree.links
    where, z, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.10, 0.36
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.015, 0.008, 0.005, 1), (0.95, 0.66, 0.32, 1)
    l.new(where.outputs["Object"], z.inputs[0])
    l.new(z.outputs[2], ramp.inputs[0])
    l.new(ramp.outputs[0], n["Principled BSDF"].inputs["Base Color"])
    n["Principled BSDF"].inputs["Metallic"].default_value = 0.2
    return m


def add(name, bm, material, place=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_auto_smooth() if hasattr(mesh, "shade_auto_smooth") else mesh.shade_smooth()
    mesh.materials.append(material)
    o = bpy.data.objects.new(name, mesh)
    if place is not None:
        o.matrix_world = place
    bpy.context.scene.collection.objects.link(o)
    return o


def turnery(profile, steps=128):
    """What a lathe makes of a line of (along, radius), about the x axis."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, r * math.cos(t), r * math.sin(t))) for t in np.linspace(0, math.tau, steps, endpoint=False)] for x, r in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return bm


def rounded(profile, much=0.02, steps=5):
    """The line with its corners taken off."""
    out = [profile[0]]
    for a, b, c in zip(profile, profile[1:], profile[2:]):
        a, b, c = np.array(a), np.array(b), np.array(c)
        k = min(much, np.linalg.norm(a - b) * 0.45, np.linalg.norm(c - b) * 0.45)
        s, e = b + (a - b) / np.linalg.norm(a - b) * k, b + (c - b) / np.linalg.norm(c - b) * k
        for t in np.linspace(0, 1, steps):
            out.append(tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e))
    return out + [profile[-1]]


def demon():
    """The plate's face, a relief: brows, eyes, a nose and an open mouth with its teeth; 1 wide, 1.25 high."""
    n = 220
    m = int(n * 1.25)
    x, y = np.meshgrid(np.linspace(-0.5, 0.5, n), np.linspace(-0.625, 0.625, m))
    a = np.abs(x)

    def lump(cx, cy, rx, ry, turn=0.0):
        c, s = math.cos(turn), math.sin(turn)
        u, v = (a - cx) * c + (y - cy) * s, -(a - cx) * s + (y - cy) * c
        return np.exp(-(u / rx) ** 2 - (v / ry) ** 2)
    h = 0.20 * np.exp(-(a / 0.36) ** 4 - ((y - 0.02) / 0.52) ** 4)            # the head
    h += 0.13 * lump(0.17, 0.26, 0.17, 0.06, 0.45)                           # brows, drawn down to the nose
    h += 0.08 * lump(0.0, 0.42, 0.10, 0.10) + 0.10 * lump(0.33, 0.46, 0.05, 0.13, -0.5)   # forehead, horns
    h -= 0.13 * lump(0.17, 0.15, 0.09, 0.045, 0.35)                          # eyes
    h += 0.07 * lump(0.17, 0.14, 0.035, 0.025)
    h += 0.13 * lump(0.0, 0.08, 0.06, 0.11) + 0.09 * lump(0.07, 0.0, 0.05, 0.04)          # nose
    h += 0.10 * lump(0.29, -0.02, 0.09, 0.09)                                # cheeks
    mouth = 1 / (1 + np.exp((np.sqrt((a / 0.23) ** 2 + ((y + 0.27) / 0.17) ** 2) - 1) * 16))
    lips = np.exp(-((np.sqrt((a / 0.26) ** 2 + ((y + 0.27) / 0.20) ** 2) - 1) / 0.16) ** 2)
    h += 0.08 * lips - 0.24 * mouth
    h += 0.05 * lump(0.0, -0.52, 0.12, 0.06)                                 # chin
    bm = bmesh.new()
    v = [[bm.verts.new((x[j, i], y[j, i], h[j, i])) for i in range(n)] for j in range(m)]
    for j in range(m - 1):
        for i in range(n - 1):
            bm.faces.new((v[j][i], v[j][i + 1], v[j + 1][i + 1], v[j + 1][i]))
    return bm


def box(size, place, material, bevel=0.02):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect="EDGES")
    return add("box", bm, material, place)


MUZZLE, BREECH = ((171, 391), -2.6), ((372, 418), 0.9)   # the middle of the bore and the barrel's end
R = 0.485                                                 # the muzzle's radius, metres


# The demon's teeth in the plate's own measure: across, where it is rooted, how far it reaches (down below 0), how thick.
FANGS = [(s * x, y, t, r) for s in (-1, 1) for x, y, t, r in ((0.045, -0.115, -0.10, 0.034), (0.125, -0.12, -0.21, 0.040), (0.19, -0.17, -0.08, 0.026),
                                                             (0.05, -0.425, 0.09, 0.030), (0.13, -0.405, 0.16, 0.036))]


def cannon():
    bronze = metal("bronze", (0.62, 0.40, 0.17))
    dark = metal("iron", (0.20, 0.15, 0.11), 0.55, 0.6)
    front, back = at(*MUZZLE[0], MUZZLE[1]), at(*BREECH[0], BREECH[1])
    along = (back - front).normalized()
    long = (back - front).length
    side = along.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(along)
    place = Matrix.Translation(front) @ Matrix((along, up, side)).transposed().to_4x4()
    line = [(1.6, 0.0), (1.6, 0.44), (0.05, 0.46), (0.0, 0.52), (0.0, 0.93), (0.05, 1.0), (0.17, 1.0), (0.22, 0.95), (0.36, 0.86), (0.60, 0.80), (0.66, 0.88),
            (0.74, 0.88), (0.80, 0.80), (1.05, 0.79), (1.55, 0.83), (1.60, 0.91), (1.70, 0.94), (1.80, 0.91), (1.85, 0.85), (2.5, 0.89), (2.56, 0.98), (2.72, 0.98), (2.78, 0.9),
            (long, 0.95), (long + 0.05, 0.6), (long + 0.05, 0.0)]
    add("barrel", turnery(rounded([(x, r * R) for x, r in line], 0.03)), bronze, place)
    # The plate, screwed on the side turned to us, a little more towards the eye than the barrel is round there.
    middle = front + along * 1.22
    eye = (Vector((0, -AWAY, 0)) - middle).normalized()
    out = (eye - along * eye.dot(along)).normalized()
    middle += out * (R * 0.80) + Vector((0, 0, -0.02))
    face = (out * 0.45 + eye * 0.55).normalized()
    right = (Vector((1, 0, -0.10)) - face * face.dot(Vector((1, 0, -0.10)))).normalized()
    plate = Matrix.Translation(middle) @ Matrix((right, face.cross(right), face)).transposed().to_4x4()
    wide = 0.44
    box((wide * 1.22, wide * 1.52, 0.24), plate @ Matrix.Translation((0, 0, -0.07)), bronze, 0.03)
    box((wide * 1.02, wide * 1.30, 0.13), plate, dark, 0.02)
    add("demon", demon(), worn("mask"), plate @ Matrix.Translation((0, 0, 0.05)) @ Matrix.Diagonal((wide, wide, wide * 1.5, 1)))
    for tx, root, tall, wide_at in FANGS:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, segments=20, radius1=wide_at, radius2=0.002, depth=abs(tall), cap_ends=True)
        turn = Matrix.Rotation(math.radians(90 if tall < 0 else -90), 4, "X")
        add("fang", bm, plain("tooth", (0.95, 0.80, 0.50), 0.45), plate @ Matrix.Translation((0, 0, 0.05)) @ Matrix.Diagonal((wide, wide, wide * 1.5, 1))
            @ Matrix.Translation((tx, root + tall / 2, 0.21)) @ turn)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.032)
            add("rivet", bm, bronze, plate @ Matrix.Translation((sx * wide * 0.70, sy * wide * 0.62, 0.02)))
    # Rivets round the band behind the muzzle.
    for k in range(16):
        t = k / 16 * math.tau
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.026)
        add("rivet", bm, bronze, place @ Matrix.Translation((0.70, R * 0.89 * math.cos(t), R * 0.89 * math.sin(t))))
    # The carriage: two cheeks of oak under the barrel, and their iron.
    oak = plain("oak", (0.16, 0.07, 0.035), 0.75)
    for s in (-1, 1):
        lay = place @ Matrix.Translation((2.35, -0.74, s * 0.42))
        box((2.9, 0.55, 0.16), lay, oak, 0.03)
        for k in range(3):
            box((0.12, 0.57, 0.18), lay @ Matrix.Translation((-1.2 + k * 1.0, 0, 0)), dark, 0.01)


def dome():
    """The brass thing at the lower left, cut by the board's edge: a lantern's round lid with its rings."""
    brass = metal("brass", (0.72, 0.46, 0.15), 0.28, 0.9, 0.12, 5.0)
    place = Matrix.Translation(at(130, 480, -2.2)) @ Matrix.Rotation(math.radians(20), 4, "Y") @ Matrix.Rotation(math.radians(-90), 4, "Y")
    line = [(-0.4, 0.36), (-0.06, 0.36), (-0.05, 0.40), (0.0, 0.41), (0.03, 0.37), (0.10, 0.345), (0.18, 0.30), (0.25, 0.22), (0.29, 0.12), (0.30, 0.06), (0.36, 0.05), (0.40, 0.055), (0.43, 0.03), (0.435, 0.0)]
    add("dome", turnery(rounded(line, 0.02)), brass, place)


def lamp(place, energy, colour, size, look=(0, 0, 0)):
    light = bpy.data.lights.new("lamp", "AREA")
    light.energy, light.color, light.size = energy, colour, size
    o = bpy.data.objects.new("lamp", light)
    o.location = place
    o.rotation_euler = (Vector(place) - Vector(look)).to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def scene(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    man = pirate()
    cannon()
    dome()
    world = bpy.data.worlds.new("w")
    s.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.10, 0.07, 0.06, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.3
    # The original's light: high at the left and in front, a weaker one low at the right.
    lamp((-4.2, -5.5, 4.6), 1100, (1, 0.86, 0.68), 0.8, (0, -0.5, 0.2))
    lamp((5.0, -2.0, 1.6), 420, (1, 0.55, 0.32), 1.2, (0.8, 0, 0))
    lamp((-3.5, 3.0, 2.5), 300, (1, 0.6, 0.35), 1.5, (0, 0, 0.6))
    camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    camera.data.sensor_width, camera.data.lens = 36, 36 * AWAY / 6.4
    camera.location, camera.rotation_euler = (0, -AWAY, 0), (math.radians(90), 0, 0)
    s.collection.objects.link(camera)
    s.camera = camera
    s.render.engine = "CYCLES"
    s.cycles.samples = int(os.environ.get("MENU_SAMPLES", 256))
    s.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        s.cycles.device = "GPU"
    except Exception:
        pass
    s.view_settings.view_transform = "Standard"
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = WIDTH, HEIGHT
    s.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)
    # And which of it is the cannon (white) and which the pirate (black): the original lights them each its own way.
    for o in bpy.data.objects:
        if o.type == "MESH":
            flat = bpy.data.materials.new("flat")
            flat.use_nodes = True
            tree = flat.node_tree
            tree.nodes.clear()
            glow, put = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeOutputMaterial")
            glow.inputs[0].default_value = (0, 0, 0, 1) if o.name == man.name else (1, 1, 1, 1)
            tree.links.new(glow.outputs[0], put.inputs[0])
            o.data.materials.clear()
            o.data.materials.append(flat)
    s.cycles.samples, s.cycles.use_denoising = 16, False
    s.render.filepath = os.path.splitext(os.path.abspath(out))[0] + "_parts.png"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    scene(sys.argv[sys.argv.index("--") + 1])
