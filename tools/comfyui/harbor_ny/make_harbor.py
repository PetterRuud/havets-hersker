"""Makes the harbor of "Grafikk: ny" from tools/blender/harbor_view.py's renders, in steps:

    PYTHON -I tools/comfyui/harbor_ny/make_harbor.py land [stages]   Blender: the bay in each size of town, fair and storm
    PYTHON -I tools/comfyui/harbor_ny/make_harbor.py parts [names]   Blender: what the game draws over it
    PYTHON -I tools/comfyui/harbor_ny/make_harbor.py cut             the game's files from them

land takes some 40 minutes on an M1 Pro and parts half an hour (run them under caffeinate); the renders are kept in
.shots/harbor_ny/. cut writes

- assets/harbor/ny/x4/hback1a.jpg to hback7c.jpg, the twins of the original's pictures, with _left and _right for
  wide windows: the bay under the sky of its weather (the calm c has the fair picture's land, as the original's);
- assets/harbor/ny/parts/NAME.png, each thing cut out of its render with its shadow, its mirror image and its white
  water: laid over the place it was rendered in, it gives the render back;
- assets/harbor/ny/water.png, where the wide picture is water, for the waves (HarborWater);
- assets/harbor/ny/x4/fort1_damage.png to fort7_damage.png, HFORT's six stages from the same forts, for the kontor's
  button (Market);
- src/data/harbor_ny.json: where each lies in the original's 640 x 480 and where the ships' flags fly;
- src/data/harbor_storm.json: the one change of colour that turns the fair land into the storm's, for the parts.
"""
import ast
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SHOTS = os.path.join(ROOT, ".shots", "harbor_ny")
VIEWS, PARTS = os.path.join(ROOT, "assets/harbor/ny/x4"), os.path.join(ROOT, "assets/harbor/ny/parts")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
SCALE = 4                       # harbor_view.PARTS_SCALE
ASTERN = (150 - 21, 420 - 66)   # GSHIPS' 44 x 77 round harbor_view.ASTERN_AT, its hull where the original's is
FORT = (191, 173)               # Harbor.FORT_ORIGIN
FLEET = 0.95                    # the chosen fleet's ships at GSHIPS' 77 high, so that no two of them touch at FUN_000ceda0's places
FLEET_FOOT = (22, 70)           # ... shrunk about where they lie in the water, in the original's 44 x 77
SHADOW_END = 44                 # over how many of a part's outermost pixels its shadow dies out
FAR_LIGHT = 1.35                # the fleets far out stand out from the water as HFLEETS' white sails do
JPEG = [cv2.IMWRITE_JPEG_QUALITY, 90]


def render(what, *names):
    os.makedirs(SHOTS, exist_ok=True)
    run = subprocess.run([BLENDER, "-b", "-P", os.path.join(ROOT, "tools/blender/harbor_view.py"), "--", what, SHOTS, *names], capture_output=True, text=True)
    lines = [l for l in (run.stdout + run.stderr).splitlines() if l.startswith(("RENDERED", "Error", "Traceback", "  File")) or "Error:" in l]
    print("\n".join(lines))


def read(name, alpha=False):
    p = cv2.imread(os.path.join(SHOTS, name + ".png"), cv2.IMREAD_UNCHANGED)
    p = p.astype(np.float32) / (65535 if p.dtype == np.uint16 else 255)
    return p if alpha else p[..., :3]


def views():
    os.makedirs(VIEWS, exist_ok=True)
    for stage in range(1, 8):
        for letter in "abc":
            land, sky = read("land%d%s" % (stage, "b" if letter == "b" else "a"), True), read("sky_" + letter)
            # Blender keeps the colours of a see-through PNG whole, not multiplied.
            wide = land[..., :3] * land[..., 3:] + sky * (1 - land[..., 3:])
            wide = np.clip(wide * 255 + 0.5, 0, 255).astype(np.uint8)
            h, w = wide.shape[:2]
            middle = h * 4 // 3
            side = (w - middle) // 2
            stem = os.path.join(VIEWS, "hback%d%s" % (stage, letter))
            for name, x0, x1 in (("_left", 0, side), ("", side, side + middle), ("_right", side + middle, w)):
                cv2.imwrite(stem + name + ".jpg", wide[:, x0:x1], JPEG)


def water():
    """The bay below harbor_view's COAST, soft towards the shore so that it lies still there."""
    with open(os.path.join(ROOT, "tools/blender/harbor_view.py")) as f:
        coast = ast.literal_eval(re.search(r"^COAST = (\[.*?\])\n", f.read(), re.S | re.M).group(1))
    line = np.array(coast, float)
    for _ in range(3):
        line = np.concatenate([line[:1], np.stack([line[:-1] * 0.75 + line[1:] * 0.25, line[:-1] * 0.25 + line[1:] * 0.75], 1).reshape(-1, 2), line[-1:]])
    line[:, 0] += (640 * 32 / 9 * 0.75 - 640) / 2
    mask = np.zeros((480, 1707), np.uint8)
    cv2.fillPoly(mask, [np.concatenate([line, [[4000, 900], [-1000, 900]]]).round().astype(np.int32)], 255)
    far = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    # Near the horizon a pixel is a long way.
    reach = np.interp(np.arange(480), [190, 250, 480], [2, 6, 16])[:, None]
    cv2.imwrite(os.path.join(ROOT, "assets/harbor/ny/water.png"), cv2.resize((np.clip(far / reach, 0, 1) * 255).astype(np.uint8), (854, 240), interpolation=cv2.INTER_AREA))


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cut(name, entry):
    """The part as (picture, its corner in the 640 x 480)."""
    file = name.replace("/", "_")
    off, on, mask = read(entry["off"]), read(file + "_on"), read(file + "_mask", True)[..., 3]
    # The renders' own noise is no shadow.
    change = cv2.GaussianBlur(np.abs(on - off).max(-1), (0, 0), 1.6)
    on = off + (on - off) * np.maximum(mask, smooth(change, 0.012, 0.035))[..., None]
    # The least cover that a colour from 0 to 1 can give the render with.
    cover = np.maximum((1 - on / np.maximum(off, 1e-3)).max(-1), ((on - off) / np.maximum(1 - off, 1e-3)).max(-1))
    # A shadow longer than the part's box dies out before its edge.
    high, wide = mask.shape
    down, along = np.mgrid[0:high, 0:wide]
    edge = np.minimum(np.minimum(along, wide - 1 - along), np.minimum(down, high - 1 - down))
    cover = np.clip(np.maximum(cover * smooth(edge, 2, SHADOW_END), mask), 0, 1)
    colour = np.clip((on - (1 - cover)[..., None] * off) / np.maximum(cover, 1e-3)[..., None], 0, 1)
    cover[cover < 0.012] = 0
    if name.startswith("far/"):
        colour = np.clip(colour * (1 + (FAR_LIGHT - 1) * mask[..., None]), 0, 1)
    ys, xs = np.nonzero(cover > 0.03)
    x0, x1, y0, y1 = max(0, xs.min() - 3), xs.max() + 4, max(0, ys.min() - 3), ys.max() + 4
    picture = np.dstack([colour, cover])[y0:y1, x0:x1]
    return np.clip(picture * 255 + 0.5, 0, 255).astype(np.uint8), (entry["box"][0] + x0 / SCALE, entry["box"][1] + y0 / SCALE)


def parts():
    os.makedirs(PARTS, exist_ok=True)
    with open(os.path.join(SHOTS, "parts.json")) as f:
        made = json.load(f)
    places = {}
    for name in sorted(made):
        picture, at = cut(name, made[name])
        flag = made[name]["flags"].get(name)
        if name.startswith("fleet/"):
            def small(point):
                return [foot + (v - corner - foot) * FLEET for v, corner, foot in zip(point, ASTERN, FLEET_FOOT)]
            wide, high = round(picture.shape[1] * FLEET), round(picture.shape[0] * FLEET)
            clear = picture[:, :, 3:].astype(np.float32) / 255
            picture = cv2.resize(np.dstack([picture[:, :, :3] * clear, clear * 255]), (wide, high), interpolation=cv2.INTER_AREA)
            picture[:, :, :3] /= np.maximum(picture[:, :, 3:] / 255, 1e-3)
            picture = np.clip(picture + 0.5, 0, 255).astype(np.uint8)
            at, flag = small(at), flag and small(flag)
        cv2.imwrite(os.path.join(PARTS, name.replace("/", "_") + ".png"), picture, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        places[name] = {"at": [round(v, 2) for v in at]}
        if flag:
            u, v = flag
            places[name]["flag"] = [round(u - at[0], 2), round(v - at[1], 2)]
    with open(os.path.join(ROOT, "src/data/harbor_ny.json"), "w") as f:
        f.write("{\n" + ",\n".join("\t%s: %s" % (json.dumps(k), json.dumps(v)) for k, v in places.items()) + "\n}\n")


def forts():
    """The parts' forts in HFORT's sheets: six stages beside each other, 101 x 67 at Harbor.FORT_ORIGIN."""
    with open(os.path.join(ROOT, "src/data/harbor_ny.json")) as f:
        places = json.load(f)
    w, h = 101 * SCALE, 67 * SCALE
    for size in range(1, 8):
        sheet = np.zeros((h, 6 * w, 4), np.uint8)
        for stage in range(6):
            picture = cv2.imread(os.path.join(PARTS, "fort_%d_%d.png" % (size, stage)), cv2.IMREAD_UNCHANGED)
            x, y = (round((places["fort/%d/%d" % (size, stage)]["at"][i] - FORT[i]) * SCALE) for i in (0, 1))
            # Room all round for what of it (its shadow, a hillside) lies outside the box.
            room = np.zeros((h * 3, w * 3, 4), np.uint8)
            room[h + y:h + y + picture.shape[0], w + x:w + x + picture.shape[1]] = picture
            sheet[:, stage * w:(stage + 1) * w] = room[h:2 * h, w:2 * w]
        cv2.imwrite(os.path.join(VIEWS, "fort%d_damage.png" % size), sheet, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def storm():
    """The least squares' 3 x 3 and offset from the fair land's colours to the storm's, over all seven bays."""
    xs, ys = [], []
    for stage in range(1, 8):
        a, b = read("land%da" % stage, True)[300:800:3, 1700::3], read("land%db" % stage, True)[300:800:3, 1700::3]
        on = (a[..., 3] > 0.999) & (b[..., 3] > 0.999)
        xs.append(a[on][:, 2::-1])
        ys.append(b[on][:, 2::-1])
    x, y = np.concatenate(xs), np.concatenate(ys)
    x = np.hstack([x, np.ones((len(x), 1), np.float32)])
    m = np.linalg.lstsq(x, y, rcond=None)[0].T
    print("storm's error", np.abs(x @ m.T - y).mean())
    with open(os.path.join(ROOT, "src/data/harbor_storm.json"), "w") as f:
        json.dump({"rows": [[round(float(v), 4) for v in row[:3]] for row in m], "offset": [round(float(row[3]), 4) for row in m]}, f, indent="\t")
        f.write("\n")


if __name__ == "__main__":
    step, rest = sys.argv[1], sys.argv[2:]
    if step == "land":
        render("skies")
        for stage_ in (rest[0] if rest else "1234567"):
            render("land", "stages=" + stage_)
    elif step == "parts":
        render("parts", *rest)
    else:
        for piece in rest or ("views", "water", "parts", "forts", "storm"):
            {"views": views, "water": water, "parts": parts, "forts": forts, "storm": storm}[piece]()
