"""The town's factory sprites over the user's town picture (Plots.town_picture). The original has two
kinds of factory, one for each build button (MICONS, and MPRODS' poses): a, the hall with a tall
gabled middle and two wings; b, the tall tower with a low wing. Every lot size draws the same one.

Each is a Tripo model (tools/comfyui/town/tripo/factory_<a|b>.glb, Tripo Studio image to model from
input_<a|b>.png: the redraws refs/factory_a2.png and refs/factory_b2.png with their grass plate
taken out; a Smart Mesh Nexus v2 at 8000 faces, b HD v3.5 re-textured from a prompt), rendered by
tools/blender/factory_sprite.py at the picture's slant, lit from the right as the picture's houses
are, with its shadow on the ground. Here each render is fitted bottom-centred into a 3x lot cell
(189 x 162), its grey walls in each builder's colour (the original's, original_walls), plus a lit
twin (a quarter brighter, a thin warm line round the building) and a burnt one (charred, fallen in).

    B=/Applications/Blender.app/Contents/MacOS/Blender; T=tools/comfyui/town/tripo
    $B -b -P tools/blender/factory_sprite.py -- $T/factory_a.glb $T/a.png yaw=225
    $B -b -P tools/blender/factory_sprite.py -- $T/factory_b.glb $T/b.png yaw=315
    PYTHON -I tools/comfyui/town/make_factories.py

For the town views built in 3D (Plots.town_view) the same two models are rendered again at the view
camera's slants, at one scale with their point on the ground known (factory_sprite.py ortho=, its
.json) and in the views' own light, so the game can stand each on its lot in the view's perspective:

    LIGHT="ortho=6.0 size=1536 sun=76 sunel=34 energy=4.4 sky=0.7 warm=1"
    for e in 11 16 21 26; do
      $B -b -P tools/blender/factory_sprite.py -- $T/factory_a.glb $T/view/a_$e.png yaw=225 elev=$e $LIGHT
      $B -b -P tools/blender/factory_sprite.py -- $T/factory_b.glb $T/view/b_$e.png yaw=315 elev=$e $LIGHT
    done
    PYTHON -I tools/comfyui/town/make_factories.py view

which writes assets/town/ny/factory/view/<a|b>_<slant>_<nation>[_lit].png, <a|b>_<slant>_burnt.png
and view.json (the sprites' scale, VIEW_PX pixels to a world unit, and each one's anchor).
"""
import json
import os
import sys
import cv2
import numpy as np

T = "tools/comfyui/town/tripo/"
OUT = "assets/town/ny/factory/"
CELL = (189, 162)
# The original's lot sheet (MPRODS, the same factories in every town): frame (pose * 3 + size) * 5 +
# nation, 63 x 54 each (Plots._factory_frame).
SHEET = "assets/town/lots/m00.png"
# How bright the walls stand: the user's picture's own factories' walls (their median, RGB about
# 122, 95, 78 against town_user_clean.png) are at about half. The original's walls are darker (its
# whole palette is), so its colours are lifted to stand there on the whole (original_walls).
WALL_V = 0.5
WARM = np.array([128, 220, 255], np.float32)
# The picture's shadows darken the sand to about 60 %.
SHADOW = 0.4
# The median tile red of the picture's five factories (tools/comfyui/refs/town_user.png against
# town_user_clean.png), BGR: each render's roofs are scaled to it.
ROOF = np.array([58, 65, 144], np.float32)


def load(pose):
    """The building (straight colour, its alpha) and its shadow's alpha, cropped and fitted."""
    full = cv2.imread(f"{T}{pose}.png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    body = cv2.imread(f"{T}{pose}_body.png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    ba = body[..., 3] / 255
    fa = full[..., 3] / 255
    shadow = np.where(ba < 0.999, np.clip((fa - ba) / np.maximum(1 - ba, 1e-3), 0, 1), 0)
    shadow = shadow / max(shadow.max(), 1e-3) * SHADOW
    alpha = ba + (1 - ba) * shadow
    ys, xs = np.nonzero(alpha > 0.01)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    img, ba, shadow = body[y0:y1, x0:x1, :3], ba[y0:y1, x0:x1], shadow[y0:y1, x0:x1]
    k = min(CELL[0] * 0.96 / img.shape[1], CELL[1] * 0.96 / img.shape[0])
    size = (round(img.shape[1] * k), round(img.shape[0] * k))
    # Premultiplied while scaling, so the edges keep their colour.
    pre = cv2.resize(img * ba[..., None], size, interpolation=cv2.INTER_AREA)
    ba = cv2.resize(ba, size, interpolation=cv2.INTER_AREA)
    shadow = cv2.resize(shadow, size, interpolation=cv2.INTER_AREA)
    img = pre / np.maximum(ba, 1e-3)[..., None]
    img = roofs(img, ba)
    x = (CELL[0] - size[0]) // 2
    y = CELL[1] - size[1]
    out = np.zeros((CELL[1], CELL[0], 3), np.float32)
    oba = np.zeros((CELL[1], CELL[0]), np.float32)
    osh = np.zeros((CELL[1], CELL[0]), np.float32)
    out[y:, x:x + size[0]] = img
    oba[y:, x:x + size[0]] = ba
    osh[y:, x:x + size[0]] = shadow
    return out, oba, osh


def original_walls(bright=WALL_V):
    """The five nations' wall colours (red, blue, yellow, green, the town's grey), BGR 0-255, one per
    nation for both kinds, so a builder's two factories match: the walls are the pixels that change
    between the nations' frames of the original's lot sheet (roofs, windows and shadow are the same in
    all five), over both kinds and the three sizes, and their median is the colour. The five are lifted
    by one factor, so that their mean brightness is bright: each keeps its hue, its strength and how
    dark it stands beside the others."""
    sheet = cv2.imread(SHEET, cv2.IMREAD_UNCHANGED)
    px = [[] for _ in range(5)]
    for p in range(2):
        for size in range(3):
            first = (p * 3 + size) * 5
            frames = [sheet[:, f * 63:(f + 1) * 63] for f in range(first, first + 5)]
            stack = np.stack([f[..., :3].astype(np.int16) for f in frames])
            walls = ((stack.max(0) - stack.min(0)).max(-1) > 24) & np.all(np.stack([f[..., 3] > 200 for f in frames]), 0)
            for n in range(5):
                px[n].append(frames[n][walls][:, :3])
    medians = [np.median(np.concatenate(px[n]), 0).astype(np.float32) for n in range(5)]
    lift = bright * 255 / np.mean([c.max() for c in medians])
    return [c * lift for c in medians]


def roofs(img, body, tile=ROOF, flat=None):
    hsv = cv2.cvtColor(np.clip(img if flat is None else flat, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV)
    red = ((hsv[..., 0] < 12) | (hsv[..., 0] > 165)) & (hsv[..., 1] > 60) & (body > 0.5)
    if not red.any():
        return img
    out = img.copy()
    out[red] = img[red] * (tile / np.median(img[red], axis=0))
    return out


def tint(img, body, wall):
    hsv = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    grey = (hsv[..., 1] < 40) & (body > 0.5)
    mean = hsv[..., 2][grey].mean() if grey.any() else 128
    walls = grey & (hsv[..., 2] > mean * 0.55)
    shade = np.clip(hsv[..., 2] / max(mean, 1), 0.45, 1.4)[..., None]
    out = img.copy()
    out[walls] = (np.array(wall) * shade)[walls]
    return out


def view_tint(img, body, flat, wall):
    """The view's own: the walls known from the even light (flat), their shading and the light's colour
    kept from the render."""
    hsv = cv2.cvtColor(np.clip(flat, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    grey = (hsv[..., 1] < 40) & (body > 0.5)
    walls = grey & (hsv[..., 2] > hsv[..., 2][grey].mean() * 0.55)
    share = cv2.GaussianBlur(walls.astype(np.float32), (0, 0), 0.6)[..., None]
    light = np.clip(img / max(img[walls].mean(), 1), 0.18, 1.9)
    return img * (1 - share) + np.array(wall) * light * share


def save(path, img, body, shadow):
    """The building over its shadow, straight alpha."""
    alpha = body + (1 - body) * shadow
    rgb = img * (body / np.maximum(alpha, 1e-3))[..., None]
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255]).astype(np.uint8)
    rgba[alpha < 1 / 255, :3] = 0
    cv2.imwrite(path, rgba, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def lit(img, body, shadow):
    solid = (body > 0.5).astype(np.float32)
    ring = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) - solid
    ring = cv2.GaussianBlur(ring, (0, 0), 0.7)
    out = img * (1 + 0.25 * solid[..., None])
    out = out * (1 - ring[..., None]) + WARM * ring[..., None]
    return out, np.maximum(body, ring), shadow


def burnt(img, body, shadow):
    lum = img.mean(-1, keepdims=True)
    out = lum * np.array([0.24, 0.27, 0.32]) * 1.1
    # Fallen in: the lower 55 % stands, and casts no shadow to speak of.
    h = body.shape[0]
    top = np.nonzero(body.max(1) > 0.5)[0][0]
    keep = int(top + (h - top) * 0.45)
    b = body.copy()
    b[:keep] = 0
    return out, b, shadow * 0.35


VIEW_OUT = OUT + "view/"
# Pixels to a world unit in the view sprites (the model is 2 units across): a front lot's factory
# comes out near 190 pixels wide, enough for the HD view at 2.4 times the 640 x 480 picture.
VIEW_PX = 96.0
VIEW_SLANTS = [11, 16, 21, 26]
# In the rendered views (2026-12-28): the walls' mean brightness, the houses' own tile red there (BGR)
# and how much the low sun's shadows darken the ground.
VIEW_WALL_V = 0.40
VIEW_ROOF = np.array([27, 28, 92], np.float32)
VIEW_SHADOW = 0.55


def view_load(name):
    """A view render's building, the same in even light, its shadow and its anchor, cropped and scaled
    to VIEW_PX."""
    meta = json.load(open(f"{T}view/{name}.json"))
    full = cv2.imread(f"{T}view/{name}.png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    body = cv2.imread(f"{T}view/{name}_body.png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    flat = cv2.imread(f"{T}view/{name}_flat.png", cv2.IMREAD_UNCHANGED).astype(np.float32)[..., :3]
    ba = body[..., 3] / 255
    fa = full[..., 3] / 255
    shadow = np.where(ba < 0.999, np.clip((fa - ba) / np.maximum(1 - ba, 1e-3), 0, 1), 0)
    # The ground darkens a little all round the building; only its shadow is wanted.
    shadow = np.clip(shadow / max(shadow.max(), 1e-3) - 0.12, 0, 1) / 0.88 * VIEW_SHADOW
    alpha = ba + (1 - ba) * shadow
    ys, xs = np.nonzero(alpha > 0.01)
    y0, y1, x0, x1 = max(ys.min() - 3, 0), ys.max() + 4, max(xs.min() - 3, 0), xs.max() + 4
    k = VIEW_PX / meta["px_per_unit"]
    img, flat, ba, shadow = body[y0:y1, x0:x1, :3], flat[y0:y1, x0:x1], ba[y0:y1, x0:x1], shadow[y0:y1, x0:x1]
    size = (round(img.shape[1] * k), round(img.shape[0] * k))
    img, flat = (cv2.resize(i * ba[..., None], size, interpolation=cv2.INTER_AREA) for i in (img, flat))
    ba = cv2.resize(ba, size, interpolation=cv2.INTER_AREA)
    shadow = cv2.resize(shadow, size, interpolation=cv2.INTER_AREA)
    img, flat = (i / np.maximum(ba, 1e-3)[..., None] for i in (img, flat))
    img = roofs(img, ba, VIEW_ROOF, flat)
    anchor = [(meta["anchor"][0] - x0) * k, (meta["anchor"][1] - y0) * k]
    return img, flat, ba, shadow, anchor


def make_view():
    os.makedirs(VIEW_OUT, exist_ok=True)
    walls = original_walls(VIEW_WALL_V)
    table = {"px_per_unit": VIEW_PX, "slants": VIEW_SLANTS, "sprites": {}}
    for pose in "ab":
        for slant in VIEW_SLANTS:
            name = f"{pose}_{slant}"
            img, flat, body, shadow, anchor = view_load(name)
            for n, wall in enumerate(walls):
                t = view_tint(img, body, flat, wall)
                save(f"{VIEW_OUT}{name}_{n}.png", t, body, shadow)
                save(f"{VIEW_OUT}{name}_{n}_lit.png", *lit(t, body, shadow))
            save(f"{VIEW_OUT}{name}_burnt.png", *burnt(img, body, shadow))
            table["sprites"][name] = {"anchor": [round(anchor[0], 2), round(anchor[1], 2)], "size": [body.shape[1], body.shape[0]]}
    json.dump(table, open(VIEW_OUT + "view.json", "w"), indent=1)
    print("view sprites", len(table["sprites"]))


if __name__ == "__main__" and sys.argv[1:] == ["view"]:
    make_view()
elif __name__ == "__main__":
    walls = original_walls()
    print("walls RGB", [w[::-1].astype(int).tolist() for w in walls])
    for pose in "ab":
        img, body, shadow = load(pose)
        for n, wall in enumerate(walls):
            t = tint(img, body, wall)
            save(f"{OUT}{pose}_{n}.png", t, body, shadow)
            save(f"{OUT}{pose}_{n}_lit.png", *lit(t, body, shadow))
        save(f"{OUT}{pose}_burnt.png", *burnt(img, body, shadow))
    print("done")
