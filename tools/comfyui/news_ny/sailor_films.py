"""The small news board's films for Grafikk: ny: ESCRD01..15, 17 and 19..21, one sailor (models/sailor.glb,
made by sailor_model.py) before two sets, after the originals:

- the cabin (fourteen films): dark carved wood, a lit post and a round-topped chest behind, a window
  of green glass on the right, green bottles, a candle. He raises his right hand to his brow, holds the
  salute, lets it down and talks.
- the deck (ESCRD02, 07, 10, 13 and 21): a pale lilac sky, two masts, shrouds and stays. He turns to
  us, cups both hands round his mouth, calls, and lets them down.

    PYTHON -I tools/comfyui/news_ny/sailor_films.py                    # voices.json, from the sounds
    Blender -b -P tools/comfyui/news_ny/sailor_films.py -- OUT_DIR [films=escrd01,...] [frames=0,10]
        [every=N] [samples=16] [scale=3]

Each film has the original's frame count; when the arm goes up, stays and comes down was read off the
original's frames (GESTURES). His mouth follows the film's own sound (assets/video/<film>.mp3, how loud
each fifteenth of a second is: voices.json, written without Blender), so the four deck films that are one
picture in the original, and the two pairs of cabin ones, each move to their own words.

The scene is in his heights: he stands on z 0 facing +x, his left hand to +y, which is the picture's
right. news_pack.py packs the frames.
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
VOICES = os.path.join(HERE, "voices.json")
RATE = 15

# film: frames, and the frames the hand (cabin) or hands (deck) begin to rise, are up, begin to go
# down and are down.
CABIN = {"escrd01": (57, 1, 7, 17, 21), "escrd03": (53, 0, 6, 17, 22), "escrd04": (62, 1, 7, 17, 21),
         "escrd05": (69, 1, 8, 17, 21), "escrd06": (69, 1, 8, 17, 21), "escrd08": (64, 1, 7, 18, 22),
         "escrd09": (46, 0, 5, 16, 20), "escrd11": (77, 1, 7, 17, 21), "escrd12": (77, 1, 7, 17, 21),
         "escrd14": (75, 1, 7, 18, 22), "escrd15": (52, 1, 6, 18, 22), "escrd17": (64, 1, 7, 17, 21),
         "escrd19": (73, 1, 7, 17, 21), "escrd20": (64, 1, 7, 17, 21)}
DECK = {"escrd02": (55, 2, 11, 47, 53), "escrd07": (55, 2, 11, 47, 53), "escrd10": (55, 2, 11, 47, 53),
        "escrd13": (55, 2, 11, 47, 53), "escrd21": (74, 2, 12, 65, 71)}
GESTURES = {**CABIN, **DECK}


def voices():
    """How loud each frame of each film's sound is, 0..1, a little smoothed: voices.json."""
    import numpy as np
    out = {}
    for film, (count, *_) in GESTURES.items():
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "assets", "video", film + ".mp3"), "-ac", "1", "-ar",
                              "24000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float64)
        step = 24000 // RATE
        loud = np.array([np.sqrt((a[i * step:(i + 1) * step] ** 2).mean()) if len(a[i * step:(i + 1) * step]) else 0.0
                         for i in range(count)])
        loud = np.clip(loud / max(1.0, np.percentile(loud, 96)), 0, 1)
        out[film] = [round(float(v), 2) for v in loud]
    json.dump(out, open(VOICES, "w"))
    print("VOICES", len(out))


try:
    import bpy
except ImportError:
    if __name__ == "__main__":
        voices()
    raise SystemExit

from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools", "comfyui", "films_ny"))
import scene_kit as sk  # noqa: E402

W, H = 120, 80
P = "mixamorig:"
BLUE = (30, 44, 196)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def linear(rgb):
    return tuple((c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in rgb) + (1.0,)


def mat(rgb, rough=0.85, emit=0.0):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = linear(rgb), rough
    if emit:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = linear(rgb), emit
    return m


def mesh(verts, faces, material):
    me = bpy.data.meshes.new("o")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(material)
    o = bpy.data.objects.new("o", me)
    bpy.context.scene.collection.objects.link(o)
    return o


# --- The picture ----------------------------------------------------------------------------------

LENS = 70.0


class Shot:
    """The camera, and the place behind a point of the picture (in 360 x 240) at a depth x."""

    def __init__(self, at, frame_h):
        self.dist = frame_h * 1.5 * LENS / 36.0
        self.eye = at + X * self.dist
        self.frame_h = frame_h
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.data.lens = LENS
        cam.data.clip_start = 0.01
        cam.location = self.eye
        cam.rotation_euler = (-X).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.scene.camera = cam

    def pic(self, px, py, x):
        k = (self.eye.x - x) / self.dist * self.frame_h / 240.0
        return Vector((x, self.eye.y + (px - 180) * k, self.eye.z - (py - 120) * k))

    def panel(self, pts, x, material, deep=0.02):
        """A flat piece with the outline pts (picture points), deep thick."""
        front = [self.pic(px, py, x) for px, py in pts]
        back = [p - X * deep for p in front]
        n = len(pts)
        return mesh(front + back, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
                    + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], material)

    def rod(self, a, b, x, r, material, x2=None, r2=None, sides=6):
        """A pole or a rope from one picture point to another."""
        p, q = self.pic(*a, x), self.pic(*b, x if x2 is None else x2)
        d = (q - p).normalized()
        u = d.cross(X).normalized() if abs(d.x) < 0.9 else d.cross(Z).normalized()
        w = d.cross(u)
        r2 = r if r2 is None else r2
        ring = lambda c, s: [c + s * (math.cos(2 * math.pi * k / sides) * u + math.sin(2 * math.pi * k / sides) * w) for k in range(sides)]
        return mesh(ring(p, r) + ring(q, r2), [(k, (k + 1) % sides, (k + 1) % sides + sides, k + sides) for k in range(sides)]
                    + [tuple(range(sides - 1, -1, -1)), tuple(range(sides, 2 * sides))], material)


def world(rgb, strength):
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = linear(rgb)
    w.node_tree.nodes["Background"].inputs[1].default_value = strength
    bpy.context.scene.world = w


def sun(toward, energy, rgb):
    """Light on the sailor from the direction toward."""
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = energy, linear(rgb)[:3], math.radians(3)
    o = bpy.data.objects.new("sun", l)
    o.rotation_euler = (-Vector(toward)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def lamp(at, watts, rgb, size=0.05):
    l = bpy.data.lights.new("lamp", "POINT")
    l.energy, l.color, l.shadow_soft_size = watts, linear(rgb)[:3], size
    o = bpy.data.objects.new("lamp", l)
    o.location = at
    bpy.context.scene.collection.objects.link(o)


def cabin():
    s = Shot(Vector((0.03, -0.012, 0.892)), 0.262)
    world((60, 50, 60), 0.12)
    sun((0.8, -0.55, 0.62), 3.0, (255, 230, 196))
    wood, dark, deep, lit = mat((92, 54, 32)), mat((36, 20, 14)), mat((13, 9, 8)), mat((124, 76, 46))
    s.panel([(-40, -40), (400, -40), (400, 280), (-40, 280)], -0.62, deep)
    # Panels of the back wall, in and out a little.
    for k, x0 in enumerate(range(-20, 400, 46)):
        s.panel([(x0, 30), (x0 + 42, 30), (x0 + 42, 250), (x0, 250)], -0.6 + 0.012 * (k % 2), dark if k % 3 else deep)
    # The lit post on the left with its cap and collar.
    s.panel([(56, 34), (78, 34), (78, 200), (56, 200)], -0.42, wood, 0.03)
    s.panel([(50, 26), (84, 26), (80, 40), (54, 40)], -0.41, lit, 0.04)
    s.panel([(52, 150), (82, 150), (82, 160), (52, 160)], -0.41, lit, 0.04)
    s.panel([(30, 70), (48, 66), (48, 160), (30, 164)], -0.45, dark, 0.03)
    # The round-topped chest behind his shoulder: staves round a barrel lid.
    for k in range(7):
        a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
        c, r = (128, 112), 46
        s.panel([(c[0] - r * math.cos(a0), c[1] - r * math.sin(a0)), (c[0] - r * math.cos(a1), c[1] - r * math.sin(a1)),
                 (c[0] - r * math.cos(a1), 176), (c[0] - r * math.cos(a0), 176)], -0.46 + 0.05 * math.sin((a0 + a1) / 2), wood if k % 2 else lit, 0.02)
    s.panel([(78, 138), (180, 138), (180, 146), (78, 146)], -0.39, dark, 0.01)
    # The window: a carved frame, panes of green and yellow glass with the day behind.
    s.panel([(236, 44), (300, 44), (300, 176), (236, 176)], -0.45, wood, 0.03)
    panes = [mat(c, 0.4, 0.22) for c in ((34, 104, 40), (120, 116, 30), (22, 70, 40), (60, 130, 44), (92, 70, 24))]
    for i in range(3):
        for j in range(5):
            x0, y0 = 246 + i * 15.5, 58 + j * 21.5
            s.panel([(x0, y0 + 2), (x0 + 7, y0), (x0 + 13, y0 + 2), (x0 + 13, y0 + 19), (x0, y0 + 19)], -0.44, panes[(i * 2 + j * 3) % 5], 0.005)
    # The carved beams over it, stepping down to the right.
    for k, (y0, m) in enumerate(((-6, wood), (12, lit), (26, wood), (38, dark))):
        s.panel([(226 + 12 * k, y0 + 8), (400, y0 - 22 + 6 * k), (400, y0 - 8 + 6 * k), (222 + 12 * k, y0 + 20)], -0.36 - 0.02 * k, m, 0.05)
    s.panel([(306, 40), (328, 34), (328, 250), (306, 250)], -0.4, wood, 0.03)
    for y in (70, 110, 150):
        s.panel([(302, y), (332, y - 2), (332, y + 8), (302, y + 10)], -0.385, lit, 0.03)
    # Bottles on the left edge, a candle and a brass knob on the right.
    glass = mat((20, 110, 44), 0.25, 0.25)
    for y in (96, 152):
        s.rod((4, y + 26), (4, y), -0.4, 0.014, glass, r2=0.012, sides=8)
        s.rod((4, y), (4, y - 14), -0.4, 0.006, glass, r2=0.004, sides=8)
    wax, flame = mat((196, 176, 116)), mat((255, 190, 80), 0.5, 6.0)
    s.rod((345, 214), (345, 184), -0.38, 0.008, wax, sides=8)
    s.rod((345, 183), (345, 170), -0.38, 0.004, flame, r2=0.0005, sides=6)
    lamp(s.pic(345, 160, -0.33), 0.25, (255, 180, 90))
    s.rod((345, 118), (345, 112), -0.38, 0.004, mat((220, 200, 150), 0.3, 0.3), sides=6)
    # What lights the post and the chest.
    lamp(s.pic(92, 60, -0.2), 0.42, (255, 170, 100))
    lamp(s.pic(330, 10, -0.2), 0.2, (255, 160, 90))
    return s


def deck():
    s = Shot(Vector((0.03, 0.004, 0.882)), 0.254)
    world((172, 172, 216), 0.75)
    # The sky itself, not brighter than the original's pale lilac.
    s.panel([(-60, -60), (420, -60), (420, 300), (-60, 300)], -1.6, mat((0, 0, 0), 1.0))
    sky = bpy.context.scene.objects[-1]
    sky.data.materials[0] = mat((0, 0, 0), 1.0)
    b = sky.data.materials[0].node_tree.nodes["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.0
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = linear((174, 174, 216)), 1.0
    sky.visible_diffuse = sky.visible_shadow = sky.visible_glossy = False
    sun((0.75, 0.62, 0.55), 3.6, (255, 238, 210))
    mast, rope, tar = mat((122, 62, 38)), mat((70, 66, 78)), mat((24, 20, 20))
    s.rod((40, -30), (40, 270), -0.8, 0.021, mast, r2=0.023, sides=8)
    s.rod((285, -30), (289, 270), -0.8, 0.018, mast, r2=0.02, sides=8)
    band = mat((60, 34, 26))
    for y in (52, 176):
        s.rod((40, y), (40, y + 7), -0.8, 0.0235, band, sides=8)
        s.rod((287, y + 12), (287, y + 18), -0.8, 0.0205, band, sides=8)
    # Stays, thick and black.
    for a, b_ in (((112, -20), (292, 268)), ((176, -20), (262, 190)), ((238, -20), (292, 170))):
        s.rod(a, b_, -0.7, 0.0042, tar)
    # Shrouds and ratlines: fans of ropes from the mastheads, rungs across.
    for top, feet in (((44, -60), [(60 + 26 * k, 250) for k in range(5)]), ((282, -60), [(196 + 18 * k, 250) for k in range(4)]),
                      ((292, -60), [(306 + 18 * k, 250) for k in range(5)])):
        for foot in feet:
            s.rod(top, foot, -0.95, 0.0012, rope, sides=4)
        for n in range(1, 26):
            t = n / 25.0
            a = [top[i] + (feet[0][i] - top[i]) * t for i in (0, 1)]
            c = [top[i] + (feet[-1][i] - top[i]) * t for i in (0, 1)]
            s.rod(a, c, -0.95, 0.0009, rope, sides=4)
    s.rod((-20, 128), (380, 226), -0.75, 0.0025, mast)
    return s


# --- The sailor -----------------------------------------------------------------------------------

def frame_of(d, side):
    """A turn's axes: along d, side made square to it."""
    d = d.normalized()
    side = (side - d * side.dot(d)).normalized()
    return Matrix((d, side, d.cross(side))).transposed()


def turned(d0, s0, d1, s1):
    """The turn that takes the direction d0 (its side s0) to d1 (its side s1)."""
    return frame_of(d1, s1) @ frame_of(d0, s0).transposed()


def about(rot, at):
    return Matrix.Translation(at) @ rot.to_4x4() @ Matrix.Translation(-at)


class Sailor:
    """The rigged model, posed by directions in his own space (he faces +x)."""

    def __init__(self):
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "models", "sailor.glb"))
        new = [o for o in bpy.context.scene.objects if o not in before]
        self.arm = next(o for o in new if o.type == "ARMATURE")
        self.body = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.polygons))
        for o in new:
            if o not in (self.arm, self.body):
                bpy.data.objects.remove(o)
        for p in self.body.data.polygons:
            p.use_smooth = False
        self._shirt()
        self.arm.rotation_mode = "XYZ"
        self.bones = self.arm.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in self.bones}
        self.order = [b.name for b in self.bones]
        self.eyes = self._eyes()

    def _shirt(self):
        """The stripes in the original's strong blue: what is bluer than red in the texture."""
        nt = self.body.material_slots[0].material.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        colour = bsdf.inputs["Base Color"].links[0].from_socket
        split, less, mask, mix = (nt.nodes.new(k) for k in ("ShaderNodeSeparateColor", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix"))
        less.operation = "SUBTRACT"
        nt.links.new(colour, split.inputs[0])
        nt.links.new(split.outputs[2], less.inputs[0])
        nt.links.new(split.outputs[0], less.inputs[1])
        nt.links.new(less.outputs[0], mask.inputs["Value"])
        mask.inputs["From Min"].default_value, mask.inputs["From Max"].default_value = 0.05, 0.16
        mix.data_type = "RGBA"
        nt.links.new(mask.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(colour, mix.inputs[6])
        mix.inputs[7].default_value = linear(BLUE)
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    def _eyes(self):
        """The model's eyes are slits under the brow: whites and dark irises before them, wide open as
        the original's are."""
        white, iris = mat((226, 222, 210), 0.35), mat((34, 40, 52), 0.3)
        out = []
        for s in (-1, 1):
            c = Vector((0.0685, 0.0198 * s, 0.9282))
            fw = Vector((1, 0.28 * s, -0.02)).normalized()
            u = Z.cross(fw).normalized()
            v = fw.cross(u)
            ring = lambda rx, rz, o, n, turn=0.0: [c + fw * o + u * rx * math.cos(2 * math.pi * k / n + turn) + v * rz * math.sin(2 * math.pi * k / n + turn)
                                                  for k in range(n)]
            out.append(mesh(ring(0.0074, 0.0039, 0.0, 8) + [c + fw * 0.0012], [(k, (k + 1) % 8, 8) for k in range(8)], white))
            out.append(mesh(ring(0.0027, 0.0029, 0.0017, 6, 0.5), [tuple(range(6))], iris))
        return out

    def pose(self, spine, head, arms, mouth, blink=0.0):
        """spine, head: (turn, nod, tilt) in degrees; arms: {"Right"/"Left": (wrist, pole, fingers,
        palm, curl, close)}, places and directions in his space; mouth 0..1."""
        rest, G = self.rest, {}
        extra = {}
        for name, share in (("Spine1", 0.5), ("Spine2", 0.5)):
            extra[P + name] = tuple(v * share for v in spine)
        extra[P + "Neck"] = tuple(v * 0.4 for v in head)
        extra[P + "Head"] = tuple(v * 0.6 for v in head)
        for name in self.order:
            if name in G:
                continue  # a hand or finger _arm has placed
            parent = self.bones[name].parent
            G[name] = (G[parent.name] @ rest[parent.name].inverted() @ rest[name]) if parent else rest[name].copy()
            if name in extra:
                turn, nod, tilt = (math.radians(v) for v in extra[name])
                r = Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(nod, 3, "Y") @ Matrix.Rotation(tilt, 3, "X")
                G[name] = about(r, G[name].translation.copy()) @ G[name]
            for side in arms:
                if name == P + side + "Arm":
                    self._arm(side, G, *arms[side])
        for name in self.order:
            parent = self.bones[name].parent
            local = (rest[parent.name].inverted() @ rest[name]) if parent else rest[name]
            basis = local.inverted() @ (G[parent.name].inverted() @ G[name] if parent else G[name])
            self.arm.pose.bones[name].matrix_basis = basis
        self.body.data.shape_keys.key_blocks["open"].value = mouth
        bpy.context.view_layer.update()  # his turn (animate) into matrix_world, for the eyes
        m = self.arm.matrix_world @ G[P + "Head"] @ rest[P + "Head"].inverted()
        for o in self.eyes:
            k = 1.0 - 0.9 * blink
            o.matrix_world = m @ Matrix.Translation((0, 0, 0.9282)) @ Matrix.Diagonal((1, 1, k, 1)) @ Matrix.Translation((0, 0, -0.9282))

    def _arm(self, side, G, wrist, pole, fingers, palm, curl, close):
        rest = self.rest
        names = {k: P + side + v for k, v in (("up", "Arm"), ("fore", "ForeArm"), ("hand", "Hand"))}
        r0 = {k: rest[n].translation.copy() for k, n in names.items()}
        s = G[names["up"]].translation.copy()
        l1, l2 = (r0["fore"] - r0["up"]).length, (r0["hand"] - r0["fore"]).length
        to = wrist - s
        d = min(to.length, (l1 + l2) * 0.999)
        axis = to.normalized()
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        h = math.sqrt(max(0.0, l1 * l1 - a * a))
        out = (pole - axis * pole.dot(axis)).normalized()
        elbow, wrist = s + axis * a + out * h, s + axis * d
        du0, df0 = r0["fore"] - r0["up"], r0["hand"] - r0["fore"]
        du, df = elbow - s, wrist - elbow
        n1 = du.cross(df)
        n1 = n1.normalized() if n1.length > 1e-6 else du.cross(X).normalized()
        ru = turned(du0, du0.cross(X), du, n1)
        # The hand: along the fingers, the palm's way; its thumb side for the frame.
        mid = rest[P + side + "HandMiddle1"].translation - r0["hand"]
        thumb0 = rest[P + side + "HandIndex1"].translation - rest[P + side + "HandPinky1"].translation
        fingers = fingers.normalized()
        palm = (palm - fingers * palm.dot(fingers)).normalized()
        thumb1 = fingers.cross(palm) if side == "Right" else palm.cross(fingers)
        rh = turned(mid, thumb0, fingers, thumb1)
        # The forearm bends with the elbow and takes half of the hand's twist.
        rf = turned(df0, df0.cross(X), df, n1)
        ax = df.normalized()
        flat = lambda v: (v - ax * v.dot(ax)).normalized()
        t0, t1 = flat(rf @ thumb0), flat(thumb1)
        twist = math.atan2(t0.cross(t1).dot(ax), t0.dot(t1))
        rf = Matrix.Rotation(twist * 0.5, 3, ax) @ rf
        place = lambda r, name, at: Matrix.Translation(at) @ (r @ rest[name].to_3x3()).to_4x4()
        G[names["up"]], G[names["fore"]], G[names["hand"]] = place(ru, names["up"], s), place(rf, names["fore"], elbow), place(rh, names["hand"], wrist)
        bend = fingers.cross(palm).normalized()
        for finger in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
            parent = names["hand"]
            total = 0.0
            # The fingers lie apart in the model: brought together by the share close.
            lies = rh @ (rest[P + side + "Hand" + finger + "2"].translation - rest[P + side + "Hand" + finger + "1"].translation)
            lies = (lies - palm * lies.dot(palm)).normalized()
            apart = math.atan2(fingers.cross(lies).dot(palm), fingers.dot(lies))
            together = Matrix.Rotation(-apart * close * (0.6 if finger == "Thumb" else 1.0), 3, palm)
            for k in range(1, 5):
                name = P + side + "Hand" + finger + str(k)
                if name not in rest:
                    break
                total += math.radians(curl * (0.35 if finger == "Thumb" else 1.0))
                at = (G[parent] @ rest[parent].inverted() @ rest[name]).translation
                G[name] = place(Matrix.Rotation(total, 3, bend) @ together @ rh, name, at)
                parent = name


def blend(a, b, t):
    """From one arm (wrist, pole, fingers, palm, curl) to another."""
    return tuple((x.lerp(y, t) if isinstance(x, Vector) else x + (y - x) * t) for x, y in zip(a, b))


def mirrored(arm):
    f = lambda v: Vector((v.x, -v.y, v.z)) if isinstance(v, Vector) else v
    return tuple(f(v) for v in arm)


# His right arm (y below 0), in his own space: hanging, beside the shoulder on the way to the brow, at the
# salute, before the chest on the way to the mouth, round the mouth. Wrist, the way the elbow points, the
# fingers, the palm, the curl of each joint, how close together the fingers lie.
HANGING = (Vector((0.0, -0.175, 0.52)), Vector((-0.6, -0.8, 0.0)), Vector((0.1, 0.05, -1)), Vector((0.1, 1, 0)), 9.0, 0.3)
BESIDE = (Vector((0.07, -0.17, 0.768)), Vector((0.1, -0.9, -0.8)), Vector((0.0, 0.34, 0.94)), Vector((0.42, 0.9, -0.2)), 5.0, 1.0)
SALUTE = (Vector((0.08, -0.108, 0.884)), Vector((0.25, -1, -0.75)), Vector((-0.05, 0.62, 0.78)), Vector((0.5, 0.55, -0.7)), 2.0, 1.0)
CHEST = (Vector((0.11, -0.125, 0.742)), Vector((0.1, -0.9, -0.8)), Vector((0.2, 0.7, 0.6)), Vector((-0.5, 0.6, -0.4)), 20.0, 0.8)
CALLING = (Vector((0.094, -0.104, 0.792)), Vector((0.15, -0.8, -1)), Vector((0.3, 0.46, 0.8)), Vector((-0.45, 0.85, -0.25)), 20.0, 0.8)


def raised(between, up_pose, f, times):
    """The arm at frame f: from hanging through between to up_pose from times[0] to times[1], and back
    the same way from times[2] to times[3]."""
    t = smooth((f - times[0]) / (times[1] - times[0])) * (1 - smooth((f - times[2]) / (times[3] - times[2])))
    if t < 0.5:
        return blend(HANGING, between, t / 0.5), t
    return blend(between, up_pose, (t - 0.5) / 0.5), t


def mouth_at(voice, f):
    """The mouth a little ahead of the sound, opening faster than it shuts."""
    get = lambda i: voice[i] if 0 <= i < len(voice) else 0.0
    return min(1.0, 1.15 * (0.55 * get(f) + 0.3 * get(f + 1) + 0.15 * get(f - 1)) ** 0.8)


def animate(film, sailor, voice):
    count, *times = GESTURES[film]
    seed = int(film[-2:])

    def sway(f, rate, phase):
        return math.sin(2 * math.pi * f / RATE * rate + phase + seed)

    def at(f):
        talk = mouth_at(voice, f)
        slow = sum(voice[max(0, f - 3):f + 2]) / 5.0
        blink = 1.0 if (f + seed * 7) % 41 in (0, 1) else 0.0
        if film in CABIN:
            right, t = raised(BESIDE, SALUTE, f, times)
            sailor.arm.rotation_euler.z = math.radians(-13)
            spine = (1.5 * sway(f, 0.17, 0), 0.8 + 0.8 * sway(f, 0.23, 1) - 1.5 * t, 0.8 * sway(f, 0.13, 2))
            head = (5 + 3.0 * sway(f, 0.31, 3) * (1 - t), -1.5 * t + 4.5 * slow - 1.0, 2.0 * sway(f, 0.27, 4) * (1 - t))
            sailor.pose(spine, head, {"Right": right, "Left": mirrored(HANGING)}, talk, blink)
        else:
            right, t = raised(CHEST, CALLING, f, times)
            late = [times[0] - 1, times[1] - 1, times[2] + 1, times[3] + 1]
            left, _ = raised(CHEST, CALLING, f, late)
            # He turns from looking off to the right to us.
            turn = 1 - smooth(f / 9.0)
            sailor.arm.rotation_euler.z = math.radians(4 + 6 * turn)
            head = (9 * turn + 1.5 * sway(f, 0.3, 3), -2 - 4 * slow, 1.2 * sway(f, 0.27, 4))
            sailor.pose((3 * turn, -1.0 - 1.5 * slow, 0.6 * sway(f, 0.2, 1)), head, {"Right": right, "Left": mirrored(left)}, talk, blink)
        bpy.context.view_layer.update()
    return at


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    scale, samples, every = int(opts.get("scale", 3)), int(opts.get("samples", 16)), int(opts.get("every", 1))
    loud = json.load(open(VOICES))
    for film in opts.get("films", ",".join(GESTURES)).split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sk.setup_render(W * scale, H * scale, samples)
        cabin() if film in CABIN else deck()
        sailor = Sailor()
        at = animate(film, sailor, loud[film])
        count = GESTURES[film][0]
        frames = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else [f for f in range(count) if f % every == 0 or f == count - 1]
        os.makedirs(os.path.join(out, film), exist_ok=True)
        for f in frames:
            at(f)
            sk.render(os.path.join(out, film, "%03d.png" % f))
        print("FILM", film, len(frames), "frames")


if __name__ == "__main__":
    main()
