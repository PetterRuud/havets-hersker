"""Materials for the rendered pictures (tools/comfyui/missions_ny/missions_scenes.py) beside the town views'
(town_surfaces.py): coursed stone, planks, oak, parchment, wax, glass and metal, ploughed and grassy land. They
take their colours as sRGB 0 to 255. Imported inside Blender."""
import math

import bpy

import town_surfaces as S

lin = S.lin


def _once(name, make):
    m = bpy.data.materials.get(name)
    return m if m else make(name)


def stone(colour=(150, 146, 140), size=(0.62, 0.26), mortar=0.018, name=None, rough_edge=0.5):
    """Coursed stone. "side" on the mesh is (along the wall, height, 0), in units; size is one stone's."""
    def make(name):
        n = S.Net(name, 0.92, 0.1)
        x, z, _ = n.node("SeparateXYZ", n.colour_of("side")).outputs[:3]
        at = n.node("CombineXYZ", x, z, 0.0).outputs[0]
        wob = n.node("VectorMath", at, n.times(n.node("CombineXYZ", n.noise(at, 5.0, 2), n.noise(at, 6.0, 2), 0.0).outputs[0], 0.05 * rough_edge), operation="ADD").outputs[0]
        b = n.t.nodes.new("ShaderNodeTexBrick")
        n.put(b.inputs["Vector"], wob)
        for k, v in (("Color1", (1, 1, 1, 1)), ("Color2", (0.62, 0.62, 0.64, 1)), ("Mortar", (0.3, 0.29, 0.28, 1)), ("Scale", 1.0), ("Mortar Size", mortar),
                     ("Mortar Smooth", 0.35), ("Bias", 0.0), ("Brick Width", size[0]), ("Row Height", size[1])):
            b.inputs[k].default_value = v
        fine, stain = n.noise(at, 9.0, 5, 0.7), n.noise(at, 0.55, 5, 0.65)
        runs = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", x, 2.4), n.math("MULTIPLY", z, 0.28), 0.0).outputs[0], 1.0, 4, 0.7)
        c = n.node("VectorMath", b.outputs[0], lin(*colour), operation="MULTIPLY").outputs[0]
        for v, lo, hi in ((fine, 0.62, 1.32), (stain, 0.66, 1.22), (runs, 0.68, 1.18)):
            c = n.times(c, n.span(v, 0.3, 0.7, lo, hi))
        n.bump(n.math("ADD", n.math("MULTIPLY", b.outputs[1], -1.0), n.math("MULTIPLY", fine, 0.7)), 0.8, 0.05)
        return n.done(c)
    return _once(name or "m_stone_%02x%02x%02x" % colour, make)


def wood(colour, name=None, along="x", plank=None, vary=0.45, rough=0.7, shine=0.2, fine=1.0, gap=0.045, wear=0.4):
    """Wood with its grain along x, y or z of the object; plank (its width, and the axis they lie side by side
    on) draws the gaps between boards and gives each its own shade."""
    def make(name):
        n = S.Net(name, rough, shine)
        pos = n.node("TexCoord").outputs["Object"]
        k = {"x": (0.7, 11.0, 11.0), "y": (11.0, 0.7, 11.0), "z": (11.0, 11.0, 0.7)}[along]
        c = lin(*colour)
        own = n.node("ObjectInfo").outputs["Random"]
        at = n.node("VectorMath", pos, n.node("CombineXYZ", n.math("MULTIPLY", own, 31.0), n.math("MULTIPLY", own, 17.0), n.math("MULTIPLY", own, 23.0)).outputs[0], operation="ADD").outputs[0]
        lines = 0.0
        if plank:
            wide, axis = plank
            a = n.node("SeparateXYZ", pos).outputs["xyz".index(axis)]
            q = n.math("DIVIDE", a, wide)
            board = n.t.nodes.new("ShaderNodeTexWhiteNoise")
            board.noise_dimensions = "1D"
            n.put(board.inputs["W"], n.math("FLOOR", q))
            shade = board.outputs["Value"]
            at = n.node("VectorMath", at, n.times(board.outputs["Color"], 20.0), operation="ADD").outputs[0]
            edge = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", q), 0.5))
            lines = n.span(edge, 0.5 - gap, 0.5 - gap * 0.35, 0.0, 1.0)
        grain, rings = n.noise(at, fine, 6, 0.72, k), n.noise(at, 0.35 * fine, 3, 0.6, tuple(v * 0.8 for v in k))
        blot = n.noise(at, 1.3 * fine, 4, 0.6)
        c = n.times(c, n.span(grain, 0.3, 0.7, 1.0 - vary, 1.0 + vary))
        c = n.times(c, n.span(rings, 0.35, 0.65, 0.78, 1.16))
        c = n.times(c, n.span(blot, 0.3, 0.7, 1.0 - wear, 1.0 + wear * 0.4))
        c = n.times(c, n.span(own, 0.0, 1.0, 0.82, 1.1))
        h = n.math("MULTIPLY", grain, 0.5)
        if plank:
            c = n.times(c, n.span(shade, 0.0, 1.0, 0.72, 1.14))
            c = n.times(c, n.span(lines, 0.0, 1.0, 1.0, 0.14))
            h = n.math("SUBTRACT", h, n.math("MULTIPLY", lines, 1.4))
        n.bump(h, 0.5, 0.02)
        return n.done(c)
    return _once(name or "m_wood_%02x%02x%02x_%s_%s" % (*colour, along, plank), make)


def paper(colour=(190, 164, 122), name=None, worn=1.0, light=0.0):
    """Old parchment: blotched, foxed, darker where it is handled."""
    def make(name):
        n = S.Net(name, 0.85, 0.12)
        pos = n.node("TexCoord").outputs["Object"]
        blot, fox, fibre = n.noise(pos, 3.0, 5, 0.65), n.noise(pos, 16.0, 4, 0.7), n.noise(pos, 60.0, 3, 0.7, (1.0, 0.25, 1.0))
        c = n.times(lin(*colour), n.span(blot, 0.3, 0.7, 1.0 - 0.35 * worn, 1.12))
        c = n.mix(n.math("MULTIPLY", n.span(fox, 0.58, 0.75, 0.0, 0.5), worn), c, lin(116, 78, 44))
        c = n.times(c, n.span(fibre, 0.3, 0.7, 0.88, 1.08))
        n.bump(n.math("ADD", blot, n.math("MULTIPLY", fibre, 0.3)), 0.4, 0.02)
        return n.done(c)
    return _once(name or "m_paper_%02x%02x%02x" % colour, make)


def metal(colour, rough=0.35, name=None, dents=0.4, scale=14.0, patina=None):
    def make(name):
        n = S.Net(name, rough, 0.5)
        n.b.inputs["Metallic"].default_value = 0.92
        pos = n.node("TexCoord").outputs["Object"]
        a, b = n.noise(pos, scale, 5, 0.7), n.noise(pos, scale * 0.22, 4, 0.65)
        c = n.times(lin(*colour), n.span(a, 0.3, 0.7, 0.66, 1.22))
        c = n.times(c, n.span(b, 0.3, 0.7, 0.7, 1.15))
        if patina:
            c = n.mix(n.span(b, 0.48, 0.66, 0.0, 0.75), c, lin(*patina))
        n.put(n.b.inputs["Roughness"], n.span(a, 0.3, 0.7, rough * 0.7, min(1.0, rough * 1.5)))
        n.bump(n.math("ADD", a, b), dents, 0.01)
        return n.done(c)
    return _once(name or "m_metal_%02x%02x%02x" % colour, make)


def simple(colour, rough=0.8, shine=0.2, name=None, vary=0.3, scale=8.0, bump=0.0, alpha=1.0, glow=0.0):
    def make(name):
        n = S.Net(name, rough, shine)
        v = n.noise(n.node("TexCoord").outputs["Object"], scale, 5, 0.68)
        if bump:
            n.bump(v, bump, 0.03)
        if alpha < 1:
            n.b.inputs["Alpha"].default_value = alpha
        if glow:
            n.b.inputs["Emission Color"].default_value = (*lin(*colour), 1)
            n.b.inputs["Emission Strength"].default_value = glow
        return n.done(n.times(lin(*colour), n.span(v, 0.3, 0.7, 1 - vary, 1 + vary)))
    return _once(name or "m_simple_%02x%02x%02x_%d" % (*colour, int(rough * 100)), make)


def land(low, high, dry, scale=1.0, bump=0.8, streak=(1.0, 1.0, 1.0), name="m_land", patches=0.5, drop=None):
    """Open ground: low and high the two shades its tufts run between, dry what shows in patches. drop, an
    attribute of the mesh, brings in the dry ground where it is 1 (a beach, a path)."""
    n = S.Net(name, 0.95, 0.05)
    pos = n.where()
    big, mid, fine = n.noise(pos, 0.22 * scale, 4, 0.6), n.noise(pos, 1.3 * scale, 6, 0.72, streak), n.noise(pos, 9.0 * scale, 4, 0.72, streak)
    c = n.mix(n.span(mid, 0.32, 0.68, 0.0, 1.0), lin(*low), lin(*high))
    c = n.times(c, n.span(fine, 0.3, 0.7, 0.55, 1.4))
    c = n.times(c, n.span(big, 0.32, 0.68, 0.7, 1.25))
    bare = n.span(n.math("ADD", n.math("MULTIPLY", big, 0.6), n.math("MULTIPLY", mid, 0.4)), 0.5, 0.6, 0.0, patches)
    if drop:
        bare = n.math("MAXIMUM", bare, n.node("Attribute", attribute_name=drop).outputs["Fac"])
    c = n.mix(bare, c, n.times(lin(*dry), n.span(fine, 0.3, 0.7, 0.7, 1.25)))
    n.bump(n.math("ADD", mid, n.math("MULTIPLY", fine, 0.35)), bump, 0.25 / scale)
    return n.done(c)


def hazed(material, colour, start, reach, most=0.9):
    """The air between: material fades into colour with the distance from the camera."""
    t = material.node_tree
    n = S.Net.__new__(S.Net)
    n.m, n.t = material, t
    out = t.nodes["Material Output"]
    if out.get("hazed") or not out.inputs["Surface"].links:
        return material
    before = out.inputs["Surface"].links[0].from_socket
    far = n.node("CameraData").outputs["View Distance"]
    veil = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", far, start), 0.0), -1.0 / reach))), most)
    mix = n.node("MixShader", veil, before, n.node("Emission", lin(*colour), 1.0).outputs[0])
    t.links.new(mix.outputs[0], out.inputs["Surface"])
    out["hazed"] = True
    return material
