"""The scene kit the low-poly pictures share, built here in Blender: a sky, a sun, a faceted sea, clouds, smoke, fog, the
Tripo hulls (assets/models/ships/tripo/), walls, rubble, barrels, crates and a figure. The box after a battle, the mission
letter, the news films, the book and the boards' drawings use it (events_sent.py, missions_render.py, news_render.py,
book_render.py, art_render.py). It was made for the box's eleven pictures, which are painted now (events_paint.py).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
sys.path.insert(0, os.path.join(ROOT, "tools/blender"))
sys.path.insert(0, HERE)
import build as B  # noqa: E402
import build_battle as BB  # noqa: E402

SHIPS = "assets/models/ships/tripo/%s.glb"
LENGTH = {"brig": 8.0, "corvette": 9.5, "fluyt": 9.0, "frigate": 11.0, "galleon": 12.0}


# --- Kit -----------------------------------------------------------------------------------------

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def col(hexcol, rough=0.6, emit=0.0, metal=0.0):
    return B.mat("c_%s_%d_%d" % (hexcol, int(rough * 100), int(emit * 100)), hexcol, rough=rough, emit=emit, metal=metal)


def sky(horizon, zenith, strength=0.7, below=None):
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mad = nt.nodes.new("ShaderNodeMath")
    mad.operation = "MULTIPLY_ADD"
    mad.inputs[1].default_value = 1.6
    mad.inputs[2].default_value = 0.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = B.lin(below or horizon)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = B.lin(zenith)
    mid = ramp.color_ramp.elements.new(0.04)
    mid.color = B.lin(horizon)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mad.inputs[0])
    nt.links.new(mad.outputs[0], ramp.inputs["Fac"])
    bg = nt.nodes["Background"]
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w


def sun(bearing, height, energy=3.5, colour="fff4e0"):
    d = bpy.data.lights.new("sun", "SUN")
    d.energy = energy
    d.color = B.lin(colour)[:3]
    d.angle = math.radians(3)
    o = bpy.data.objects.new("sun", d)
    bpy.context.scene.collection.objects.link(o)
    b, h = math.radians(bearing), math.radians(height)
    toward = Vector((math.sin(b) * math.cos(h), math.cos(b) * math.cos(h), math.sin(h)))
    o.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()


def point_light(at, energy, colour="ff8a30", radius=0.5):
    d = bpy.data.lights.new("lamp", "POINT")
    d.energy = energy
    d.color = B.lin(colour)[:3]
    d.shadow_soft_size = radius
    o = bpy.data.objects.new("lamp", d)
    o.location = at
    bpy.context.scene.collection.objects.link(o)


def camera(at, look, lens=35):
    d = bpy.data.cameras.new("cam")
    d.lens = lens
    d.clip_end = 2000
    o = bpy.data.objects.new("cam", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o


def grid(w, h, step, height, material, at=(0, 0, 0), seed=0, name="grid"):
    """A faceted sheet w x h, its corners lifted by height(x, y, rnd), flat-shaded triangles."""
    import bmesh
    rnd = random.Random(seed)
    bm = bmesh.new()
    nx, ny = int(w / step), int(h / step)
    verts = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = -w / 2 + i * step + (rnd.uniform(-0.3, 0.3) * step if 0 < i < nx else 0)
            y = -h / 2 + j * step + (rnd.uniform(-0.3, 0.3) * step if 0 < j < ny else 0)
            row.append(bm.verts.new((x + at[0], y + at[1], height(x, y, rnd) + at[2])))
        verts.append(row)
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]
            if (i + j) % 2:
                bm.faces.new([a, b, c])
                bm.faces.new([a, c, d])
            else:
                bm.faces.new([a, b, d])
                bm.faces.new([b, c, d])
    return B.from_bmesh(bm, name, material)


def sea(colour="2a5aa8", rough=0.18, amp=0.35, step=3.0, size=(600, 600), at=(0, 200, 0), seed=1):
    return grid(size[0], size[1], step, lambda x, y, r: r.uniform(-amp, amp), col(colour, rough), at, seed, "sea")


def ship(kind, at, yaw, bare=False, scale=1.0, sink=0.05):
    objs = BB.ship_model(SHIPS % kind, bare=bare, size=LENGTH[kind] * scale, keep_bounds=False)
    m = Matrix.Translation(Vector(at) - Vector((0, 0, LENGTH[kind] * scale * sink))) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in objs:
        o.data.transform(m)
    return objs


def glb(path, at, yaw=0.0, size=None, material=None):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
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
    s = (size / max(hi - lo)) if size else 1.0
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(s, 4) @ \
        Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    for o in objs:
        o.data.transform(m)
        if material is not None:
            o.data.materials.clear()
            o.data.materials.append(material)
    return objs


def mesh_object(mesh, at, turn=0.0, scale=1.0):
    """A town_buildings Mesh (sRGB colour per face) as an object."""
    me = bpy.data.meshes.new("b")
    me.from_pydata(mesh.v, [], mesh.f)
    attr = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    k = 0
    for f, c in zip(mesh.f, mesh.c):
        lc = B.lin("%02x%02x%02x" % tuple(c))
        for _ in f:
            attr.data[k].color = lc
            k += 1
    m = bpy.data.materials.get("town") or bpy.data.materials.new("town")
    if not any(n.type == "ATTRIBUTE" for n in m.node_tree.nodes):
        a = m.node_tree.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "col"
        bsdf = m.node_tree.nodes["Principled BSDF"]
        m.node_tree.links.new(a.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.9
    me.materials.append(m)
    o = bpy.data.objects.new("b", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.transform(Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4))
    return o


def clouds(n, centre, spread, seed, colour="f4f4f4", emit=0.25, size=(6, 16)):
    """Banks of cloud: loose clusters of faceted lumps, flat underneath, of every size."""
    rnd = random.Random(seed)
    m = col(colour, 0.9, emit)
    shade = col(B_shade(colour, 0.82), 0.9, emit * 0.6)
    for _ in range(n):
        c = Vector(centre) + Vector((rnd.uniform(-spread[0], spread[0]), rnd.uniform(-spread[1], spread[1]), rnd.uniform(-spread[2], spread[2])))
        r = rnd.uniform(*size)
        for k in range(rnd.randint(4, 9)):
            rr = r * rnd.uniform(0.35, 1.0)
            at = c + Vector((rnd.uniform(-2.2, 2.2) * r, rnd.uniform(-0.6, 0.6) * r, rnd.uniform(0.0, 0.5) * r))
            o = B.ico(rr, at=(0, 0, 0), material=m if k % 3 else shade, subdiv=1)
            B.place(o, scale=(rnd.uniform(1.0, 1.6), 0.8, rnd.uniform(0.45, 0.7)), at=at)


def B_shade(hexcol, k):
    return "%02x%02x%02x" % tuple(max(0, min(255, int(int(hexcol[i:i + 2], 16) * k))) for i in (0, 2, 4))


def smoke(at, n, seed, colour="5a5550", size=1.5, rise=8.0, lean=(1.5, 0.5)):
    """A plume: lumps rising and spreading, drifting with lean, see-through and paler as they go."""
    rnd = random.Random(seed)
    mats = []
    for k in range(3):
        m = bpy.data.materials.new("smoke%d_%d" % (seed, k))
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = B.lin(B_shade(colour, 1.0 + 0.25 * k))
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Alpha"].default_value = 0.85 - 0.22 * k
        mats.append(m)
    for k in range(n * 3):
        t = (k / 3) / max(1, n - 1)
        wob = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.4))) * size * (0.6 + 1.6 * t)
        c = Vector(at) + Vector((lean[0] * t * rise / 4, lean[1] * t, t * rise)) + wob
        o = B.ico(size * (0.5 + 1.4 * t) * rnd.uniform(0.6, 1.1), at=(0, 0, 0), material=mats[min(2, int(t * 3))], subdiv=1)
        B.place(o, scale=(rnd.uniform(0.9, 1.3), rnd.uniform(0.9, 1.3), rnd.uniform(0.7, 1.0)), rot=(0, 0, rnd.uniform(0, 90)), at=c)



def fog(distance, alpha, colour="c8ccd0", cam_y=0.0, width=600, height=200):
    """A sheet of mist across the view at distance: see-through, glowing a little in its colour."""
    m = bpy.data.materials.new("fog%d" % int(distance))
    m.use_nodes = True
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = B.lin(colour)
    em.inputs["Strength"].default_value = 1.0
    mix.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    B.box((width, 0.01, height), at=(0, cam_y + distance, height / 2 - 5), material=m, name="fog")



def figure(at, height=1.8, weapon="spear", lean=0.0, material=None, seed=0):
    """A low-poly figure (legs, body, arms, head), a spear, an axe, a pike or a banner held up."""
    rnd = random.Random(seed)
    m = material or col("101010", 1.0)
    x, y, z = at
    s = height / 1.8
    B.cyl(0.11 * s, 0.85 * s, at=(x - 0.12 * s, y, z + 0.42 * s), material=m, segs=5, rot=(0, -6, 0))
    B.cyl(0.11 * s, 0.85 * s, at=(x + 0.12 * s, y, z + 0.42 * s), material=m, segs=5, rot=(0, 6, 0))
    B.cyl(0.2 * s, 0.7 * s, at=(x, y, z + 1.15 * s), material=m, segs=6, r2=0.26 * s, rot=(0, lean, 0))
    B.ico(0.14 * s, at=(x + lean * 0.004, y, z + 1.65 * s), material=m, subdiv=1)
    # The raised arm and its weapon.
    hand = Vector((x + 0.35 * s, y, z + 1.75 * s + rnd.uniform(0, 0.2) * s))
    B.tube([(x + 0.22 * s, y, z + 1.4 * s), tuple(hand)], 0.07 * s, m, segs=4)
    B.tube([(x - 0.22 * s, y, z + 1.4 * s), (x - 0.4 * s, y, z + 1.0 * s)], 0.07 * s, m, segs=4)
    tilt = math.radians(rnd.uniform(-18, 18))
    up = Vector((math.sin(tilt), 0, math.cos(tilt)))
    if weapon in ("spear", "pike", "banner"):
        length = (2.8 if weapon == "pike" else 2.2) * s
        a, b = hand - up * 0.9 * s, hand + up * (length - 0.9 * s)
        B.tube([tuple(a), tuple(b)], 0.035 * s, m, segs=4)
        if weapon == "banner":
            flag = BB.cloth(0.9 * s, 0.6 * s, 1.0, 0.08 * s, m, bend=0.1)
            flag.data.transform(Matrix.Translation(b))
        else:
            B.cyl(0.09 * s, 0.35 * s, at=tuple(b + up * 0.15 * s), material=m, segs=4, r2=0.0, rot=(0, math.degrees(tilt), 0))
    elif weapon == "axe":
        b = hand + up * 0.6 * s
        B.tube([tuple(hand - up * 0.5 * s), tuple(b)], 0.035 * s, m, segs=4)
        B.box((0.32 * s, 0.05 * s, 0.28 * s), at=tuple(b + Vector((0.12 * s, 0, -0.05 * s))), material=m)


def wall(x0, x1, y, h, material, seed, thick=1.2, broken=0.0, step=1.0):
    """A wall from x0 to x1 at depth y, crenellated, or its top broken by up to broken."""
    rnd = random.Random(seed)
    x = x0
    k = 0
    while x < x1:
        w = min(step, x1 - x)
        top = h - (rnd.uniform(0, broken) if broken else 0) + (0.4 if (not broken and k % 2 == 0) else 0)
        B.box((w, thick, top), at=(x + w / 2, y, top / 2), material=material)
        x += w
        k += 1


def rubble(centre, spread, n, seed, materials, size=(0.3, 1.2)):
    rnd = random.Random(seed)
    for _ in range(n):
        s = rnd.uniform(*size)
        B.box((s, s * rnd.uniform(0.6, 1.2), s * rnd.uniform(0.4, 0.9)),
              at=(centre[0] + rnd.uniform(-spread[0], spread[0]), centre[1] + rnd.uniform(-spread[1], spread[1]), centre[2] + s * 0.3),
              material=rnd.choice(materials), rot=(rnd.uniform(-25, 25), rnd.uniform(-25, 25), rnd.uniform(0, 90)))


def barrel(at, r=0.4, h=1.0, lying=False):
    rot = (90, 0, 20) if lying else (0, 0, 0)
    B.cyl(r, h, at=at, material=B.M("wood_light"), segs=10, rot=rot)
    for k in (-0.32, 0.32):
        o = B.cyl(r * 1.04, 0.08, at=(0, 0, k * h), material=col("3a3028", 0.6), segs=10)
        B.place(o, rot=rot, at=at)


def crate(at, s=1.0, turn=0.0):
    B.box((s, s, s), at=(at[0], at[1], at[2] + s / 2), material=B.M("wood"), bevel=0.04, rot=(0, 0, turn))
