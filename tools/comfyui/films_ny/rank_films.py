"""The seven promotion films (RANK1 to 7, full screen, 640 x 480) for Grafikk: ny, rendered in Blender after the
originals (issue 17): one man in the dress of each rank before a place of its own, where the original's camera, man and
things stand. He breathes; the rest is still, as there.

    Blender -b -P tools/comfyui/films_ny/rank_films.py -- OUTDIR [films=1,2] [frames=0,5] [samples=N] [scale=1] [man=0] [set=0]
        [missing=1]

writes OUTDIR/rank<n>/<frame>.png at 1280 x 960, and him<frame>.png, the man alone. The breath goes up and down in 20 frames, so the frames 11 to 19 are 9
to 1 again and are not rendered; ranks() in pack.py lays them out as the film has them.

 1 a town house of ashlar under a red roof, boughs on either side     dress: red cloak, blue sash, a fox's tail on the cap
 2 a quay with a gun, casks and cases, a brig coming in               purple doublet, blue beret and collar, a sealed letter
 3 a grey castle with its flags, trees before its wall                fur waistcoat, a gold cross, a gilt staff
 4 a garden: a fountain, a couple walking, a wall                     black and red, a millstone ruff
 5 a harbor with a galleon and a fleet, casks at a rail               blue coat, yellow sash, a brown cloak
 6 the court of a palace, a coach and two horses                      yellow doublet, purple hat and cloak, a star
 7 a painted hall, gold on blue, two marble lions                     blue robe under ermine, a chain, a sword

The places are rank_sets.py's. The men are Tripo's, one model for each made from words alone in the Studio on 2026-12-30
(models/rank<n>.glb; README, "The promotion films"); MEN says where the original's man has his eyes and his belt, and the
model is stood so that its own come there.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools/comfyui/missions_ny"), os.path.join(ROOT, "tools/comfyui/news_ny"), os.path.join(ROOT, "tools/blender"), os.path.join(ROOT, "tools/comfyui/icons/commands")]
import missions_scenes as M  # noqa: E402

W, H = 640, 480
M.W, M.H = W, H
LENS = 35.0
F = W * LENS / 36.0         # how many pixels a metre is at one metre's distance
METRE = 1.25                # a model is one unit from the hat to the knee, and that is so many metres
FRAMES = 20

# eyes: the point between the original's man's eyes; belt: the height of his belt's or sash's middle; model: the same two
# heights on the model, and how far to the side its eyes are; turn: how far round to our right he is turned from looking at us.
MEN = {
    1: {"eyes": (412, 208), "belt": 430, "model": (0.377, -0.076, -0.03), "turn": 6},
    2: {"eyes": (367, 245), "belt": 433, "model": (0.357, -0.13, 0.0), "turn": 0},
    3: {"eyes": (233, 207), "belt": 432, "model": (0.368, -0.13, 0.009), "turn": 0},
    4: {"eyes": (439, 179), "belt": 384, "model": (0.375, -0.14, 0.0), "turn": 0, "mirror": True},      # his feathers to the left
    5: {"eyes": (458, 242), "belt": 413, "model": (0.34, -0.118, -0.003), "turn": 0},
    6: {"eyes": (461, 237), "belt": 403, "model": (0.356, -0.13, -0.042), "turn": 0},
    7: {"eyes": (199, 246), "belt": 415, "model": (0.345, -0.12, 0.007), "turn": 0},
}


def place(cam, px, d, z=0.0):
    """The point d metres off (along the camera's way) in the picture's column px, z high."""
    return Vector((cam.location.x + (px - W / 2) / F * d, cam.location.y + d, z))


def man(cam, film):
    """The film's man, his eyes and his belt where the original's are. Returns the object and where he is."""
    spec = MEN[film]
    path = os.environ.get("RANK_MODELS", os.path.join(HERE, "models")) + "/rank%d.glb" % film
    objs = M.model(os.path.relpath(path, ROOT), 1.0, (0, 0, 0), 0)
    o = objs[0] if len(objs) == 1 else M.joined(objs, "man")
    o.name = "man"
    n = len(o.data.vertices)
    p = np.zeros(n * 3)
    o.data.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    p[:, 2] -= 0.5
    if spec.get("mirror"):
        p[:, 1] *= -1
        o.data.flip_normals()
    eye_z, belt_z, eye_y = spec["model"]
    pixels = (spec["belt"] - spec["eyes"][1]) / (eye_z - belt_z)       # a unit of the model in the picture
    d = F * METRE / pixels
    ex, ey = spec["eyes"]
    to_eye = math.atan2(ex - W / 2, F)
    yaw = -math.pi / 2 - to_eye + math.radians(spec["turn"])
    c, s = math.cos(yaw), math.sin(yaw)
    p = p * METRE
    p[:, 1] -= eye_y * METRE
    p[:, 0] -= np.median(p[(np.abs(p[:, 2] - eye_z * METRE) < 0.03) & (np.abs(p[:, 1]) < 0.03), 0].max())
    q = np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1)
    eyes = M.ray(cam, ex / W, ey / H)
    eyes = Vector(cam.location) + eyes * (d / eyes.y)
    # Where the camera looks up at him he leans towards it as much, so that he is seen as from his own height, as there.
    lean = max(0.0, cam.rotation_euler.x - math.pi / 2)
    c, s = math.cos(lean), math.sin(lean)
    up = q[:, 2] - eye_z * METRE
    q = np.stack([q[:, 0] + eyes.x, q[:, 1] * c - up * s + eyes.y, q[:, 1] * s + up * c + eyes.z], 1)
    o.data.vertices.foreach_set("co", q.ravel())
    o.data.update()
    if "custom_normal" in o.data.attributes:
        o.data.attributes.remove(o.data.attributes["custom_normal"])
    o.data.shade_smooth()
    for slot in o.material_slots:
        b = next((x for x in slot.material.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if b:
            t = slot.material.node_tree
            for key in ("Metallic", "Roughness"):
                for link in list(b.inputs[key].links):
                    t.links.remove(link)
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.0, 0.72
            b.inputs["Specular IOR Level"].default_value = 0.3
    print("MAN", film, "%.2f m off," % d, "eyes %.2f m up" % eyes.z)
    return o, q, eyes, yaw


def shine(o, rest, eyes, yaw, energy):
    """A soft light on him alone, from beside the camera: his face is under a hat and the originals' eyes show."""
    d = bpy.data.lights.new("shine", "AREA")
    d.size, d.energy, d.color = 0.9, energy, (1.0, 0.95, 0.88)
    lamp = bpy.data.objects.new("shine", d)
    bpy.context.scene.collection.objects.link(lamp)
    lamp.location = eyes + Vector((0.75, -1.3, -0.15))
    lamp.rotation_euler = (eyes - Vector((0, 0, 0.1)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    only = bpy.data.collections.new("him")
    only.objects.link(o)
    lamp.light_linking.receiver_collection = only


def breathe(o, rest, eyes, yaw, k):
    """k from 0 (out) to 1 (in): the breast comes up and out, the shoulders and the head with it."""
    up = (rest[:, 2] - (eyes.z - 0.62)) / 0.42
    up = np.clip(up, 0, 1)
    up = up * up * (3 - 2 * up)
    q = rest.copy()
    q[:, 2] += 0.0055 * k * up
    breast = np.exp(-((rest[:, 2] - (eyes.z - 0.38)) / 0.13) ** 2)
    way = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    front = np.clip((rest - np.array(eyes)) @ way * 8 + 1.2, 0, 1)
    q += way * (0.006 * k * breast * front)[:, None]
    o.data.vertices.foreach_set("co", q.ravel())
    o.data.update()


def options(argv):
    given = dict(a.split("=", 1) for a in argv if "=" in a)
    pick = lambda key, most: [int(v) for v in given[key].split(",")] if key in given else list(most)  # noqa: E731
    return given, pick("films", range(1, 8)), pick("frames", range(FRAMES // 2 + 1))


def main():
    import rank_sets as R
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, (given, films, frames) = os.path.abspath(argv[0]), options(argv)
    for film in films:
        M.reset()
        cam = R.SETS[film]() if given.get("set") != "0" else M.view((0, 0, 1.55), LENS, 0.55)
        stands = man(cam, film) if given.get("man") != "0" else None
        if stands:
            R.WITH.get(film, lambda *a: None)(cam, *stands)
            shine(*stands, MEN[film].get("shine", 5.0))
        sc = bpy.context.scene
        os.environ["MISSIONS_SAMPLES"], os.environ["MISSIONS_SCALE"] = given.get("samples", "256"), given.get("scale", "2")
        folder = os.path.join(out, "rank%d" % film)
        os.makedirs(folder, exist_ok=True)
        others = [o for o in sc.objects if o.type not in ("CAMERA", "LIGHT") and not (stands and o == stands[0]) and not o.hide_render]
        for f in frames:
            if "missing" in given and os.path.exists(os.path.join(folder, "%s%03d.png" % ("him" if stands and len(frames) > 1 else "", f))):
                continue
            if stands:
                breathe(*stands, 0.5 - 0.5 * math.cos(math.tau * f / FRAMES))
            sc.cycles.seed = 0
            M.render(os.path.join(folder, "%03d.png" % f), 256, 2.0)
            if stands and len(frames) > 1:
                # Where he is, for the packer: all but him is taken from the first frame, so that nothing else stirs.
                keep, os.environ["MISSIONS_SAMPLES"] = os.environ["MISSIONS_SAMPLES"], "8"
                for o in others:
                    o.hide_render = True
                sc.render.film_transparent = True
                M.render(os.path.join(folder, "him%03d.png" % f), 8, 2.0)
                sc.render.film_transparent = False
                for o in others:
                    o.hide_render = False
                os.environ["MISSIONS_SAMPLES"] = keep


if __name__ == "__main__":
    main()
