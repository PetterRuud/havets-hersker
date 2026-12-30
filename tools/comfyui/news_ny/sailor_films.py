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
VOICES, VOWELS = os.path.join(HERE, "voices.json"), os.path.join(HERE, "vowels.json")
RATE = 15

# film: frames, and the frames the hand (cabin) or hands (deck) begin to rise, are up, begin to go
# down and are down.
CABIN = {"escrd01": (57, 2, 8, 17, 21), "escrd03": (53, 1, 7, 17, 22), "escrd04": (62, 2, 8, 17, 21),
         "escrd05": (69, 2, 8, 17, 21), "escrd06": (69, 2, 8, 17, 21), "escrd08": (64, 2, 8, 18, 22),
         "escrd09": (46, 2, 7, 16, 20), "escrd11": (77, 2, 7, 17, 21), "escrd12": (77, 2, 7, 17, 21),
         "escrd14": (75, 2, 9, 18, 22), "escrd15": (52, 2, 9, 18, 22), "escrd17": (64, 2, 7, 17, 21),
         "escrd19": (73, 2, 9, 17, 21), "escrd20": (64, 2, 7, 17, 21)}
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


def vowels():
    """How round the lips are at each frame, 0..1, by where the weight of the sound lies: low for an o, high for an e or an
    s. vowels.json."""
    import numpy as np
    out = {}
    for film, (count, *_) in GESTURES.items():
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "assets", "video", film + ".mp3"), "-ac", "1", "-ar",
                              "24000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float64)
        step, half = 24000 // RATE, 1024
        a = np.concatenate([a, np.zeros(max(0, count * step + 2 * half - len(a)))])
        hz = np.fft.rfftfreq(2 * half, 1 / 24000)
        band = (hz > 250) & (hz < 4000)
        mid = []
        for i in range(count):
            at = max(half, i * step + step // 2)
            power = np.abs(np.fft.rfft(a[at - half:at + half] * np.hanning(2 * half))) ** 2
            mid.append((power[band] * hz[band]).sum() / max(1.0, power[band].sum()))
        mid = np.convolve(np.pad(mid, 1, "edge"), (0.25, 0.5, 0.25), "valid")
        low, high = np.percentile(mid, 10), np.percentile(mid, 85)
        out[film] = [round(float(v), 2) for v in np.clip(1 - (mid - low) / max(1.0, high - low), 0, 1)]
    json.dump(out, open(VOWELS, "w"))
    print("VOWELS", len(out))


try:
    import bpy
except ImportError:
    if __name__ == "__main__":
        voices()
        vowels()
    raise SystemExit

import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "blender")]
import sailor_sets as sets  # noqa: E402
import town_surfaces as S  # noqa: E402

W, H = 120, 80
P = "mixamorig:"
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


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


# The original's strong blue, and what brings the model's own skin and white to the original's tan and grey-white.
SHIRT = (40, 44, 190)
SKIN = (1.03, 1.27, 1.14)
CLOTH = (0.88, 0.94, 1.16)
LID = (150, 114, 87)
HAIR = {"cabin": (0.26, 0.25, 0.25), "deck": (0.62, 0.50, 0.34)}  # nearly black by lamplight, brown in the sun


class Eyes:
    """His eyes, painted anew for each frame on the face as it is seen from the front: whites, irises that look where they are
    told, the lids' edges, and the lid that comes down when he blinks. The model's own are a blur."""

    BOX = (-0.036, 0.036, 0.916, 0.948)  # y from, to, z from, to
    SIZE = (720, 320)
    AT, WIDE, OVER, UNDER = (0.01725, 0.9312), 0.0081, 0.0036, 0.0028
    IRIS, PUPIL, BALL = 0.0034, 0.0014, 0.0071

    def __init__(self, body):
        w, h = self.SIZE
        self.image, self.node = None, None
        y0, y1, z0, z1 = self.BOX
        me = body.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.shape_keys.key_blocks[0].data.foreach_get("co", co)
        co = co.reshape(-1, 3)
        front = np.stack([(co[:, 1] - y0) / (y1 - y0), (co[:, 2] - z0) / (z1 - z0), np.zeros(len(co))], 1).astype(np.float32)
        front[co[:, 0] < 0.02] = -9.0
        for name, data in (("front", front), ("own", co)):
            me.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", data.ravel())
        self.y, self.z = np.meshgrid(y0 + (np.arange(w) + 0.5) / w * (y1 - y0), z0 + (np.arange(h) + 0.5) / h * (z1 - z0))
        self.soft = (y1 - y0) / w
        self.last = None

    def show(self, rgba):
        """A new picture each time: a render that keeps its data does not look at an old one again."""
        old = self.image
        self.image = bpy.data.images.new("eyes", *self.SIZE, alpha=True)
        self.image.alpha_mode = "STRAIGHT"
        self.image.pixels.foreach_set(rgba.astype(np.float32).ravel())
        self.image.update()
        self.node.image = self.image
        if old:
            bpy.data.images.remove(old)

    def paint(self, blink, look, wide):
        now = (round(blink, 2), round(look[0], 1), round(look[1], 1), round(wide, 2))
        if now == self.last:
            return
        self.last = now
        px = self.soft
        edge = lambda d, w=1.0: np.clip(0.5 + d / (2 * px * w), 0, 1)
        rgb, alpha = np.zeros(self.y.shape + (3,)), np.zeros(self.y.shape)
        lay = lambda colour, a: rgb.__setitem__(slice(None), rgb * (1 - a[..., None]) + np.array(colour) / 255.0 * a[..., None])
        rgb[:] = np.array(LID) / 255.0
        for s in (-1, 1):
            u = (self.y * s - self.AT[0]) / self.WIDE  # -1 by the nose, 1 at the temple
            v = self.z - self.AT[1] - 0.0004 * u
            bow = np.sqrt(np.clip(1 - np.abs(u) ** 2.3, 0, 1))
            over, under = self.OVER * (1 + 0.35 * wide) * bow * (1 - 0.10 * u), -self.UNDER * (1 + 0.1 * wide) * bow * (1 + 0.12 * u)
            lid = over + (under - over) * blink
            inside = edge(np.minimum(lid - v, v - under)) * (np.abs(u) < 1)
            # The skin round the eye, under all: the model's painted eye is hidden by it.
            around = np.clip((1.22 - np.sqrt((u / 1.05) ** 2 + (v / 0.0043) ** 2)) / 0.22, 0, 1)
            fold = np.exp(-((v - over - 0.0013) / 0.0005) ** 2) * (np.abs(u) < 1.05) * bow
            shade = 1 - 0.22 * fold - 0.10 * np.clip((v - over) / 0.003, 0, 1)
            here = self.y * s > 0
            rgb[here] = (np.array(LID) / 255.0 * shade[..., None])[here]
            alpha = np.maximum(alpha, around * here)
            a = inside * here
            lay((222, 216, 204), a)
            # The ball's own shading: darker into the corners and under the lid.
            dark = np.clip(np.abs(u) ** 3 * 0.45 + np.clip(1 - (lid - v) / 0.0016, 0, 1) * 0.45, 0, 0.75) * a
            lay((96, 72, 62), dark)
            cy = s * self.AT[0] + self.BALL * math.sin(math.radians(look[0]))
            cz = self.AT[1] + 0.0003 + self.BALL * math.sin(math.radians(look[1]))
            r = np.hypot(self.y - cy, self.z - cz)
            lay((40, 44, 50), a * edge(self.IRIS - r, 1.5))
            streak = 0.75 + 0.25 * np.sin(np.arctan2(self.z - cz, self.y - cy) * 23)
            lay((104, 128, 140), a * edge(self.IRIS * 0.84 - r, 2.5) * np.clip(r / self.IRIS, 0, 1) * streak)
            lay((8, 8, 10), a * edge(self.PUPIL - r, 1.2))
            lay((60, 48, 42), a * edge(self.IRIS - r) * np.clip(1 - (lid - v) / 0.0018, 0, 1) * 0.6)
            lay((255, 255, 255), a * edge(0.0007 - np.hypot(self.y - cy + 0.0012, self.z - cz - 0.0012), 1.4))
            # The lids' edges: lashes above, a thin wet line under.
            lash = np.exp(-((v - lid) / (0.00042 + 0.0002 * u)) ** 2) * (np.abs(u) < 1.0) * here
            lay((30, 20, 16), np.clip(lash * 1.1, 0, 1))
            lay((112, 66, 54), 0.55 * np.exp(-((v - under) / 0.0003) ** 2) * (np.abs(u) < 0.97) * here * (1 - blink * 0.5))
        self.show(np.dstack([rgb, alpha]))


class Sailor:
    """The model on its skeleton, posed by directions in his own space (he faces +x)."""

    def __init__(self, path=None, hair=(0.3, 0.3, 0.3)):
        self.hair = hair
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=path or os.path.join(HERE, "models", "sailor.glb"))
        new = [o for o in bpy.context.scene.objects if o not in before]
        self.arm = next(o for o in new if o.type == "ARMATURE")
        meshes = [o for o in new if o.type == "MESH"]
        self.body = max(meshes, key=lambda o: len(o.data.polygons))
        self.moved = [o.data.shape_keys for o in meshes if o.data.shape_keys and o.find_armature()]
        for o in new:
            if o != self.arm and not (o.type == "MESH" and o.find_armature()):
                bpy.data.objects.remove(o)
            elif o.type == "MESH":
                o.data.shade_smooth()
                sets.only(sets.HIM, [o])
        self.eye = Eyes(self.body)
        self._surface()
        self.arm.rotation_mode = "XYZ"
        self.bones = self.arm.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in self.bones}
        self.order = [b.name for b in self.bones]

    def _surface(self):
        """His skin, the shirt in the original's strong blue, the eyes, and the dark inside of the mouth: one surface."""
        m = self.body.material_slots[0].material
        t = m.node_tree
        n = S.Net.__new__(S.Net)
        n.m, n.t, n.b = m, t, next(k for k in t.nodes if k.type == "BSDF_PRINCIPLED")
        for name in ("Metallic", "Roughness", "Normal"):
            for link in list(n.b.inputs[name].links):
                t.links.remove(link)
        colour = n.b.inputs["Base Color"].links[0].from_socket
        r, g, b = n.node("SeparateColor", colour).outputs[:3]
        light = n.node("RGBToBW", colour).outputs[0]
        blue = n.span(n.math("SUBTRACT", b, n.math("MULTIPLY", r, 1.15)), 0.004, 0.02, 0.0, 1.0)
        skin = n.span(n.math("SUBTRACT", r, n.math("MULTIPLY", b, 1.25)), 0.0, 0.03, 0.0, 1.0)
        dyed = n.times(S.lin(*SHIRT), n.span(light, 0.004, 0.045, 0.45, 1.5))
        tan = n.node("VectorMath", colour, SKIN, operation="MULTIPLY").outputs[0]
        c = n.mix(skin, n.node("VectorMath", colour, CLOTH, operation="MULTIPLY").outputs[0], tan)
        c = n.mix(blue, c, dyed)
        rest = n.node("Attribute", attribute_name="own").outputs["Vector"]
        x, _, z = n.node("SeparateXYZ", rest).outputs[:3]
        hair = n.math("MULTIPLY", n.span(light, 0.05, 0.11, 1.0, 0.0), n.span(n.math("SUBTRACT", z, n.math("MULTIPLY", x, 0.35)), 0.905, 0.92, 0.0, 1.0))
        c = n.mix(hair, c, n.node("VectorMath", c, self.hair, operation="MULTIPLY").outputs[0])
        # The sides of his head, where the model's hair is thin: cropped short all the way to the ears.
        edge = n.math("MINIMUM", 0.0235, n.math("ADD", 0.0085, n.math("MULTIPLY", n.math("SUBTRACT", z, 0.930), 0.92)))
        side = n.math("MULTIPLY", n.span(n.math("SUBTRACT", x, edge), -0.003, 0.0015, 1.0, 0.0), n.span(z, 0.937, 0.942, 0.0, 1.0))
        short = n.times(n.node("VectorMath", (0.085, 0.066, 0.052), self.hair, operation="MULTIPLY").outputs[0], n.span(n.noise(rest, 260.0, 4, 0.7), 0.3, 0.7, 0.5, 1.5))
        c = n.mix(n.math("MULTIPLY", side, n.span(light, 0.05, 0.11, 0.0, 1.0)), c, short)
        place = n.node("Attribute", attribute_name="front").outputs["Vector"]
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.extension, tex.interpolation = "CLIP", "Cubic"
        self.eye.node = tex
        t.links.new(place, tex.inputs[0])
        eye = tex.outputs["Alpha"]
        c = n.mix(eye, c, tex.outputs["Color"])
        back = n.node("NewGeometry").outputs["Backfacing"]
        c = n.mix(back, c, S.lin(58, 14, 12))
        t.links.new(c, n.b.inputs["Base Color"])
        n.put(n.b.inputs["Emission Color"], S.lin(58, 14, 12))
        n.put(n.b.inputs["Emission Strength"], n.math("MULTIPLY", back, 0.35))
        n.b.inputs["Metallic"].default_value = 0.0
        hairy = n.math("MAXIMUM", hair, side)
        bare = n.math("MULTIPLY", skin, n.math("SUBTRACT", 1.0, hairy))
        rough = n.math("SUBTRACT", n.span(bare, 0.0, 1.0, 0.90, 0.52), n.math("MULTIPLY", eye, 0.22))
        t.links.new(rough, n.b.inputs["Roughness"])
        n.put(n.b.inputs["Specular IOR Level"], n.span(bare, 0.0, 1.0, 0.12, 0.42))
        n.put(n.b.inputs["Subsurface Weight"], n.math("MULTIPLY", n.math("MULTIPLY", bare, 0.22), n.math("SUBTRACT", 1.0, eye)))
        n.b.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.2)
        n.b.inputs["Subsurface Scale"].default_value = 0.005
        pores = n.noise(rest, 420.0, 3, 0.6)
        n.bump(n.math("MULTIPLY", pores, n.math("SUBTRACT", 1.0, eye)), 0.25, 0.0008)

    def pose(self, spine, head, arms, mouth, blink=0.0, lips=0.0, look=(0.0, 0.0), wide=0.0):
        """spine, head: (turn, nod, tilt) in degrees; arms: {"Right"/"Left": (wrist, pole, fingers,
        palm, curl, close)}, places and directions in his space; mouth and lips (how round) 0..1; look: how far
        his eyes are turned (degrees, to his left and up); wide: how much wider they are than at rest."""
        rest, G = self.rest, {}
        extra = {}
        for name, share in (("Spine1", 0.5), ("Spine2", 0.5)):
            extra[P + name] = tuple(v * share for v in spine)
        extra[P + "Neck"] = tuple(v * 0.4 for v in head)
        extra[P + "Head"] = tuple(v * 0.6 for v in head)
        for side, s in (("Right", 1), ("Left", -1)):
            if side in arms:
                # The shoulder goes up and forward with the arm.
                lift = smooth((arms[side][0].z - 0.6) / 0.25)
                extra[P + side + "Shoulder"] = (8.0 * s * lift, 0.0, -9.0 * s * lift)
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
        for keys in self.moved:
            for name, value in (("open", mouth), ("round", lips)):
                if name in keys.key_blocks:
                    keys.key_blocks[name].value = value
        self.eye.paint(blink, look, wide)
        bpy.context.view_layer.update()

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
HANGING = (Vector((0.0, -0.215, 0.545)), Vector((-0.6, -0.8, 0.0)), Vector((0.1, 0.05, -1)), Vector((0.1, 1, 0)), 9.0, 0.3)
BESIDE = (Vector((0.112, -0.122, 0.838)), Vector((0.1, -0.7, -1.0)), Vector((-0.25, 0.24, 0.92)), Vector((0.62, 0.7, -0.2)), 6.0, 0.8)
SALUTE = (Vector((0.105, -0.112, 0.896)), Vector((0.1, -0.8, -1.0)), Vector((-0.50, 0.58, 0.55)), Vector((0.36, 0.25, -0.90)), 2.0, 1.0)
CHEST = (Vector((0.11, -0.135, 0.770)), Vector((0.1, -0.9, -0.8)), Vector((0.1, 0.7, 0.6)), Vector((-0.5, 0.6, -0.4)), 20.0, 0.8)
CALLING = (Vector((0.100, -0.088, 0.842)), Vector((0.1, -0.8, -1)), Vector((-0.02, 0.50, 0.85)), Vector((-0.62, 0.70, -0.30)), 17.0, 0.8)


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


# How each cabin film's original has him stand: turned how far (degrees, to his left), how much nearer to us.
STANDS = {"escrd01": (-13, 0.0), "escrd03": (12, 0.0), "escrd04": (-13, 0.0), "escrd05": (-14, 0.0), "escrd06": (-13, 0.0), "escrd08": (-11, 0.0),
          "escrd09": (15, 0.025), "escrd11": (14, 0.0), "escrd12": (12, 0.0), "escrd14": (-20, 0.0), "escrd15": (-19, 0.0), "escrd17": (9, 0.035),
          "escrd19": (-9, 0.025), "escrd20": (11, 0.035)}


def animate(film, sailor, voice, vowel):
    count, *times = GESTURES[film]
    seed = int(film[-2:])

    def sway(f, rate, phase):
        return math.sin(2 * math.pi * f / RATE * rate + phase + seed)

    def heard(f, wide=2):
        """How much he is saying just now, without the beats of the words."""
        return sum(voice[max(0, f - wide - 1):f + wide]) / (2 * wide + 1)

    def at(f):
        talk = mouth_at(voice, f)
        slow = heard(f)
        blink = (0.55, 1.0, 0.5)[(f + seed * 7) % 41] if (f + seed * 7) % 41 < 3 else 0.0
        lips = vowel[f] * 0.75 * smooth(talk * 2.5)
        if film in CABIN:
            body, near = STANDS[film]
            left = body > 0
            # Turned to his left he holds the hand higher, over his brow.
            right, t = raised(BESIDE, ((SALUTE[0] + Vector((-0.004, 0.0, 0.014))),) + SALUTE[1:] if left else SALUTE, f, times)
            sailor.arm.location = (near, -0.016 if left else 0.0, -0.17 * near)
            spine = (1.5 * sway(f, 0.17, 0) + 2.0 * t, 0.8 + 0.8 * sway(f, 0.23, 1) - 1.5 * t, 0.8 * sway(f, 0.13, 2))
            head = ((3 if left else -2) - 2.0 * t + 3.4 * sway(f, 0.31, 3) * (1 - t), -1.5 * t + 4.0 * slow - 1.0 + 1.2 * sway(f, 0.53, 1) * (1 - t), 2.2 * sway(f, 0.27, 4) * (1 - t))
            arms, away = {"Right": right, "Left": mirrored(HANGING)}, 0.0
        else:
            right, t = raised(CHEST, CALLING, f, times)
            first = 1 if film == "escrd21" else -1  # which hand goes before the other
            late = [times[0] + first, times[1] + first, times[2] + 1, times[3] + 1]
            left, _ = raised(CHEST, CALLING, f, late)
            # He turns from looking off to the right to us, and in the last of them back again.
            away = 1 - smooth(f / 9.0) + (0.8 * smooth((f - 65) / 8.0) if film == "escrd21" else 0.0)
            body = 4 + 6 * away
            head = (13 * away + 1.5 * sway(f, 0.3, 3) - 3, -2 - 4 * slow, 1.2 * sway(f, 0.27, 4))
            spine = (3 * away, -1.0 - 1.5 * slow, 0.6 * sway(f, 0.2, 1))
            arms = {"Right": right, "Left": mirrored(left)}
        sailor.arm.rotation_euler.z = math.radians(body)
        # His eyes stay on us while his head moves.
        look = (-0.85 * (1 - away) * (body + spine[0] + head[0]), 0.7 * (spine[1] + head[1]))
        sailor.pose(spine, head, arms, 0.85 * talk, blink, lips, look, 0.35 + 0.3 * slow)
    return at


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    scale, samples, every = int(opts.get("scale", 3)), int(opts.get("samples", 96)), int(opts.get("every", 1))
    loud, shapes = json.load(open(VOICES)), json.load(open(VOWELS))
    for film in opts.get("films", ",".join(GESTURES)).split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        sets.setup(scene, W * scale, H * scale, samples)
        if film in CABIN:
            sets.cabin(STANDS[film][0] > 0)
        else:
            sets.deck()
        sailor = Sailor(opts.get("model"), HAIR["cabin" if film in CABIN else "deck"])
        at = animate(film, sailor, loud[film], shapes[film])
        count = GESTURES[film][0]
        frames = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else [f for f in range(count) if f % every == 0 or f == count - 1]
        os.makedirs(os.path.join(out, film), exist_ok=True)
        for f in frames:
            at(f)
            scene.render.filepath = os.path.join(out, film, "%03d.png" % f)
            bpy.ops.render.render(write_still=True)
        print("FILM", film, len(frames), "frames")


if __name__ == "__main__":
    main()
