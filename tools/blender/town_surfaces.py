"""The materials of the town views (tools/blender/town_view.py): worn ground with the plough's rows,
roads, water, plaster and tile, bare and wooded hills, leaves. Each takes its colour from the mesh's
own "col" attribute and puts the grain on it from noise, so a layout's zones and a look's colours
stay the only things that say where what is. Imported inside Blender."""
import bpy
import numpy as np


def linear(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin(*c):
    return tuple(float(v) for v in linear(c))


class Net:
    """A material's nodes, put together by name."""

    def __init__(self, name, rough=0.95, shine=0.1):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes["Principled BSDF"]
        self.b.inputs["Roughness"].default_value = rough
        self.b.inputs["Specular IOR Level"].default_value = shine

    def put(self, sock, v):
        if hasattr(v, "is_output"):
            self.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def node(self, kind, *ins, **props):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for i, v in enumerate(ins):
            if v is not None:
                self.put(n.inputs[i], v)
        return n

    def math(self, op, a, b=None, c=None):
        return self.node("Math", a, b, c, operation=op).outputs[0]

    def colour_of(self, name="col"):
        return self.node("Attribute", attribute_name=name).outputs["Color"]

    def where(self):
        return self.node("NewGeometry").outputs["Position"]

    def noise(self, at, scale, detail=3.0, rough=0.6, stretch=None):
        if stretch:
            at = self.node("Mapping", at, None, None, stretch).outputs[0]
        n = self.t.nodes.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], at)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs[0]

    def span(self, v, a, b, c, d):
        """v from a..b brought to c..d, held at the ends."""
        return self.node("MapRange", v, a, b, c, d).outputs[0]

    def mix(self, f, a, b):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(n.inputs[i], v)
        return n.outputs[2]

    def times(self, colour, v):
        """A colour made lighter or darker by a number."""
        n = self.t.nodes.new("ShaderNodeVectorMath")
        n.operation = "SCALE"
        self.put(n.inputs[0], colour)
        self.put(n.inputs["Scale"], v)
        return n.outputs[0]

    def bump(self, h, strength, distance):
        n = self.t.nodes.new("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = distance
        self.put(n.inputs["Height"], h)
        self.t.links.new(n.outputs[0], self.b.inputs["Normal"])

    def done(self, colour):
        self.put(self.b.inputs["Base Color"], colour)
        return self.m


def ground():
    """Earth, grass and ploughland: "field" holds the rows' way and strength, "more" crop and grass."""
    n = Net("m_ground")
    pos = n.where()
    more = n.node("SeparateColor", n.colour_of("more"))
    crop, grass = more.outputs[0], more.outputs[1]
    way = n.node("VectorMath", n.colour_of("field"), (0.5, 0.5, 0.5), operation="SUBTRACT").outputs[0]
    way = n.node("SeparateXYZ", n.node("VectorMath", way, (2, 2, 2), operation="MULTIPLY").outputs[0])
    xyz = n.node("SeparateXYZ", pos)
    big, mid = n.noise(pos, 0.16, 4), n.noise(pos, 0.9, 5, 0.65)
    streak, fine = n.noise(pos, 1.0, 5, 0.65, (0.55, 2.6, 1.0)), n.noise(pos, 9.0, 4, 0.7)
    rolls = n.noise(pos, 0.55, 3, 0.5, (0.45, 1.3, 1.0))
    across = n.math("SUBTRACT", n.math("MULTIPLY", xyz.outputs[0], way.outputs[1]), n.math("MULTIPLY", xyz.outputs[1], way.outputs[0]))
    across = n.math("ADD", across, n.math("MULTIPLY", mid, 0.22))
    row = n.span(n.math("SINE", n.math("MULTIPLY", across, 6.2832 / 0.46)), -0.5, 0.7, 0.0, 1.0)
    c = n.colour_of()
    for v, lo, hi in ((big, 0.72, 1.25), (streak, 0.72, 1.24), (fine, 0.72, 1.26)):
        c = n.times(c, n.span(v, 0.3, 0.7, lo, hi))
    # Dry patches in the grass, weeds on the bare ground.
    c = n.mix(n.math("MULTIPLY", n.span(mid, 0.52, 0.72, 0.0, 0.55), grass), c, lin(112, 100, 52))
    weeds = n.span(n.noise(pos, 0.5, 6, 0.7), 0.54, 0.68, 0.0, 0.45)
    c = n.mix(n.math("MULTIPLY", weeds, n.math("SUBTRACT", 1.0, grass)), c, n.mix(0.5, c, lin(84, 86, 42)))
    ploughed = n.mix(crop, n.times(c, n.span(row, 0, 1, 0.62, 1.14)), n.mix(row, lin(70, 54, 34), n.times(c, 1.15)))
    c = n.mix(way.outputs[2], c, ploughed)
    rows = n.math("MULTIPLY", n.math("MULTIPLY", row, way.outputs[2]), 0.9)
    # The rolls are the open ground's low waves, which the original's sun picks out.
    swell = n.math("MULTIPLY", rolls, n.math("MULTIPLY", n.math("SUBTRACT", 1.0, way.outputs[2]), 9.0))
    n.bump(n.math("ADD", n.math("ADD", n.math("MULTIPLY", n.math("ADD", fine, streak), 0.5), rows), swell), 0.6, 0.09)
    return n.done(c)


def road():
    """Two ruts and worn edges; "side" runs from -1 to 1 across it."""
    n = Net("m_road")
    pos = n.where()
    fine = n.noise(pos, 11.0, 4, 0.7)
    c = n.times(n.times(n.colour_of(), n.span(fine, 0.3, 0.7, 0.55, 1.4)), n.span(n.noise(pos, 2.2, 4), 0.3, 0.7, 0.75, 1.2))
    edge = n.math("ABSOLUTE", n.node("Attribute", attribute_name="side").outputs["Fac"])
    c = n.times(c, n.span(n.math("ABSOLUTE", n.math("SUBTRACT", edge, 0.42)), 0.0, 0.2, 0.62, 1.0))
    wear = n.math("MULTIPLY", n.math("SUBTRACT", n.noise(pos, 4.0, 4, 0.7), 0.5), 0.9)
    n.put(n.b.inputs["Alpha"], n.span(n.math("ADD", edge, wear), 0.72, 0.95, 1.0, 0.0))
    n.bump(fine, 0.5, 0.06)
    return n.done(c)


def water():
    n = Net("m_water", 0.16, 0.35)
    pos = n.where()
    n.bump(n.noise(pos, 3.2, 3, 0.55, (0.7, 2.4, 1.0)), 0.35, 0.05)
    return n.done(n.times(n.colour_of(), n.span(n.noise(pos, 0.7, 4), 0.3, 0.7, 0.6, 1.25)))


def sea():
    """Ruffled water with darker drifts; the waves long along the shore."""
    n = Net("m_sea", 0.5, 0.2)
    pos = n.where()
    waves = n.noise(pos, 0.42, 6, 0.72, (0.5, 1.0, 1.0))
    c = n.times(n.colour_of(), n.span(waves, 0.36, 0.64, 0.45, 1.5))
    c = n.times(c, n.span(n.noise(pos, 0.02, 4), 0.35, 0.65, 0.75, 1.2))
    return n.done(n.mix(n.span(waves, 0.62, 0.7, 0.0, 0.5), c, lin(150, 190, 196)))


def building():
    """Plaster and stone with their stains; tile courses on whatever slopes."""
    n = Net("m_building", 0.85)
    coord = n.node("TexCoord")
    pos = coord.outputs["Object"]
    nz = n.math("ABSOLUTE", n.node("SeparateXYZ", coord.outputs["Normal"]).outputs[2])
    x, y, z = n.node("SeparateXYZ", pos).outputs[:3]
    slope = n.math("MULTIPLY", n.span(nz, 0.2, 0.3, 0, 1), n.span(nz, 0.9, 0.97, 1, 0))
    course = n.math("FRACT", n.math("MULTIPLY", z, 21.0))
    tile = n.math("SINE", n.math("MULTIPLY", n.math("ADD", y, x), 160.0))
    stain, fine = n.noise(pos, 3.5, 5, 0.65), n.noise(pos, 22.0, 3, 0.7)
    c = n.times(n.colour_of(), n.span(n.node("ObjectInfo").outputs["Random"], 0, 1, 0.74, 1.02))
    wall = n.times(n.times(n.mix(0.4, c, n.times(lin(150, 134, 102), 0.9)), n.span(stain, 0.3, 0.7, 0.62, 1.08)), n.span(fine, 0.3, 0.7, 0.85, 1.1))
    wall = n.times(wall, n.span(z, 0.0, 0.18, 0.66, 1.0))
    tiles = n.times(n.times(c, n.span(course, 0.0, 1.0, 1.12, 0.62)), n.span(tile, -1, 1, 0.86, 1.08))
    tiles = n.times(tiles, n.span(stain, 0.3, 0.7, 0.62, 1.15))
    n.bump(n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", course, slope), -1.0), n.math("MULTIPLY", fine, 0.3)), 0.5, 0.02)
    return n.done(n.mix(slope, wall, tiles))


def rough():
    """Wood and stone: fences, bridges, rocks."""
    n = Net("m_rough")
    pos = n.node("TexCoord").outputs["Object"]
    return n.done(n.times(n.colour_of(), n.span(n.noise(pos, 14.0, 4, 0.7), 0.3, 0.7, 0.55, 1.3)))


def leaves():
    """Leaves built in code (the palms), each plant a little its own."""
    n = Net("m_leaves", 0.7, 0.2)
    return n.done(n.times(n.colour_of(), n.span(n.node("ObjectInfo").outputs["Random"], 0, 1, 0.72, 1.18)))


def hills(slope, wood, meadow, wooded):
    """Far hills: grass and stone, or (wooded) dark woods broken by bright meadows."""
    n = Net("m_hills", 1.0)
    pos = n.where()
    nz = n.node("SeparateXYZ", n.node("NewGeometry").outputs["Normal"]).outputs[2]
    z = n.node("SeparateXYZ", pos).outputs[2]
    streak = n.noise(pos, 0.045, 8, 0.72, (1.0, 0.6, 3.2))
    spots = n.noise(pos, 0.16, 7, 0.75)
    c = n.mix(n.span(spots, 0.4, 0.62, 0, 1), lin(*slope), lin(*meadow))
    if wooded:
        glades = n.noise(pos, 0.05, 6, 0.7, (0.5, 1.0, 2.0))
        c = n.mix(n.span(glades, 0.47, 0.56, 1.0, 0.0), c, n.times(lin(*wood), n.span(spots, 0.3, 0.7, 0.5, 1.5)))
    else:
        c = n.mix(n.span(nz, 0.72, 0.93, 1, 0), c, lin(104, 96, 84))
        foot = n.math("MULTIPLY", n.span(z, 5.0, 15.0, 1, 0), n.span(spots, 0.36, 0.52, 1, 0.25))
        c = n.mix(foot, c, n.times(lin(*wood), n.span(spots, 0.3, 0.7, 0.6, 1.3)))
    c = n.times(c, n.span(streak, 0.32, 0.68, 0.5, 1.4))
    n.bump(n.math("ADD", streak, spots), 1.0, 3.0)
    return n.done(c)


def tone_tree(data, hue, saturation, value, vary, tint):
    """A Tripo tree's leaves brought to the view's light, each tree a little its own."""
    for m in data.materials:
        t = m.node_tree
        b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
        for name, v in (("Roughness", 0.9), ("Metallic", 0.0), ("Specular IOR Level", 0.1)):
            for link in list(b.inputs[name].links):
                t.links.remove(link)
            b.inputs[name].default_value = v
        source = b.inputs["Base Color"].links[0].from_socket
        own = t.nodes.new("ShaderNodeMath")
        own.operation = "MULTIPLY_ADD"
        t.links.new(t.nodes.new("ShaderNodeObjectInfo").outputs["Random"], own.inputs[0])
        own.inputs[1].default_value = vary
        own.inputs[2].default_value = value - vary / 2
        hs = t.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Hue"].default_value = hue
        hs.inputs["Saturation"].default_value = saturation
        t.links.new(own.outputs[0], hs.inputs["Value"])
        t.links.new(source, hs.inputs["Color"])
        by = t.nodes.new("ShaderNodeVectorMath")
        by.operation = "MULTIPLY"
        by.inputs[1].default_value = tint
        t.links.new(hs.outputs["Color"], by.inputs[0])
        t.links.new(by.outputs[0], b.inputs["Base Color"])


def render_on_gpu(scene):
    """Cycles on the graphics chip where there is one: Blender started without its settings knows of
    none, and rendered these views on the processor, at less than half the speed."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for d in prefs.devices:
                d.use = d in found
            scene.cycles.device = "GPU"
            return True
    return False
