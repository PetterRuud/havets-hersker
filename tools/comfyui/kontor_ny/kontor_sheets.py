"""The kontor's and the transfer's ships, buttons and fort made into sheets for Grafikk: ny, each in its
original's layout, frame order and rows at four times its pixels, in the folder's ny/x4/ where
Style.art draws it in the original's place:

    assets/transfer/ny/x4/tships.png, tships_lit.png    TSHIPS, 12 frames of 50 x 40
    assets/kontor/ny/x4/tcomms.png, tcomms_lit.png      TCOMMS, 5 frames of 24 x 24
    assets/harbor/ny/x4/hcomms.png, hcomms_lit.png      HCOMMS, 5 frames of 24 x 24
    assets/harbor/ny/x4/fort1_damage.png .. fort7_damage.png   HFORT1-7 chunk 0, 6 frames of 101 x 67

from the masters kontor_render.py renders (render/<id>.png) and fort_render.py's (render/fort/).

    PYTHON -I tools/comfyui/kontor_ny/kontor_sheets.py [render [ID ...]] [fort]

render first renders the icon masters (all, or the ids given) in one Blender run; fort renders the
forts (about 2 minutes) and lays their sheets, which since 2026-12-29 are the harbor's own forts
(tools/comfyui/harbor_ny/make_harbor.py forts), so leave it out. Then every sheet is laid from the masters on disk, and
.shots/kontor_ny/icons_compare.png shows each sheet, the original at 4x over the new one.

- TSHIPS (Style.tships_frame): frames 0-4 face right (the transfer's left side; the hulls fluyt,
  corvette, brig, frigate, galleon, Style.TSHIPS_LEFT), 5-9 the same facing left (its right side and
  the kontor, TSHIPS_RIGHT), 10 and 11 the wreck at 99 damage (right and left side). Each hull is as
  long as the original's and stands where its keel does (the AUSWERTUNG's result_ships fit,
  tools/comfyui/battle/boards/battle_sheets.py), its grey canvas lifted to white, with foam along
  its waterline and no dark line (the owner's wishes, 2026-12-28), and no shadow (the original has
  none, on the water). The lit sheet (the marked ship, blinking) is lighter, in a soft warm glow.
- TCOMMS and HCOMMS: each button fitted into the box the original frame's picture fills, with the
  command icons' dark line and brown shadow (tools/comfyui/icons/commands/make_sheets.py), the lit
  twin as theirs.
- HFORT: fort_render.py's frames as they are (rendered on the frame's own pixels, each level fitted
  to the original's frame 0), with the dark line; their shadow is in the render.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/battle/boards"))
import make_sheets as cmd  # noqa: E402
import battle_sheets as bs  # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
X = cmd.X
RENDER = os.path.join(HERE, "render")
SPEC = {i["id"]: i for i in json.load(open(os.path.join(HERE, "icons.json")))["icons"]}
SHEETS = [
    {"file": "assets/transfer/tships.png", "lit": "assets/transfer/tships_lit.png", "frame": [50, 40], "ships": True,
     "frames": ["ship_fluyt_r", "ship_corvette_r", "ship_brig_r", "ship_frigate_r", "ship_galleon_r",
                "ship_fluyt_l", "ship_corvette_l", "ship_brig_l", "ship_frigate_l", "ship_galleon_l",
                "wreck_l", "wreck_r"]},
    {"file": "assets/kontor/tcomms.png", "lit": "assets/kontor/tcomms_lit.png", "frame": [24, 24],
     "frames": ["t_swap", "t_sink", "t_left", "t_right", "t_fleet"]},
    {"file": "assets/harbor/hcomms.png", "lit": "assets/harbor/hcomms_lit.png", "frame": [24, 24],
     "frames": ["h_sell", "h_demolish", "h_repair", "h_build", "h_guns"]},
]
FOAM = np.float32([0xf0, 0xf2, 0xe4]) / 255     # the boards' view's (map_markers/make_view_sheets.py)
FORT_FRAME = (101, 67)
FORT_LEVELS = 7
FORT_STAGES = 6


def render(ids):
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "kontor_render.py"), "--", RENDER] + list(ids), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def render_forts():
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "fort_render.py"), "--", os.path.join(RENDER, "fort")], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def master(icon_id):
    f = os.path.join(RENDER, icon_id + ".png")
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def cropped(img):
    """The master cut to its alpha, premultiplied (float)."""
    ys, xs = np.nonzero(img[:, :, 3] > 8)
    m = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    return m


def colour(m, gain, ship):
    """Straight colour as the icons take it: a little more saturation, the gain, and for a hull its
    grey canvas lifted to white."""
    a = m[:, :, 3]
    rgb = np.clip(np.where(a[..., None] > 1e-4, m[:, :, :3] / np.maximum(a[..., None], 1e-4), 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = np.clip(grey[:, :, None] + (rgb - grey[:, :, None]) * cmd.SATURATION, 0, 1)
    rgb = np.clip(rgb * gain, 0, 1)
    if ship:
        rgb = bs.white_sails(rgb)
    return rgb, a


def ship_frame(icon_id, orig_frame, lit):
    """A hull (or the wreck) as long as the original's and as tall as the frame allows, standing where
    the original's keel is: the AUSWERTUNG's fit (battle_sheets.fitted), with foam at a hull, no dark
    line and no shadow."""
    img = master(icon_id)
    box = cmd.picture_box(orig_frame)
    if img is None or box is None:
        return None
    fh, fw = orig_frame.shape[:2]
    x0, y0, x1, y1 = [v * X for v in box]
    m = cropped(img)
    mh, mw = m.shape[:2]
    s = min((x1 - x0) / mw, (fh * X if icon_id.startswith("ship_") else y1 - y0) / mh)
    nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    rgb, a = colour(m, SPEC[icon_id].get("gain", 1.0), icon_id.startswith("ship_"))
    at = (int(np.clip(x0 + (x1 - x0 - nw) // 2, 0, fw * X - nw)), int(np.clip(y1 - nh, 0, fh * X - nh)))
    frame, plain = [bs.compose(rgb, a, (fw * X, fh * X), at, l, line_w=0, shadow=False) for l in (lit, False)]
    return foamed(frame, plain, sum(icon_id.encode())) if icon_id.startswith("ship_") else frame


def foamed(frame, plain, seed):
    """The frame with a thin broken line of foam where the hull meets the water. The line follows its lower edge
    (the plain frame's, as a lit one has a glow round it), from the stern to where the edge leaves the water
    under the bow."""
    h, w = frame.shape[:2]
    solid = plain[:, :, 3] > 200
    cols = np.nonzero(solid.any(0))[0]
    low = np.array([np.nonzero(solid[:, c])[0].max() for c in cols], np.float32)
    middle = len(low) // 4
    keel = middle + int(np.argmax(low[middle:-middle]))     # not the rudder
    first = last = keel
    while first > 0 and abs(low[first - 1] - low[first]) < 2.5 and low[first - 1] > low[keel] - 20:
        first -= 1
    while last < len(cols) - 1 and abs(low[last + 1] - low[last]) < 2.5 and low[last + 1] > low[keel] - 20:
        last += 1
    edge = cv2.GaussianBlur(low[first:last + 1][None], (9, 1), 0)[0]
    rng = np.random.default_rng(seed)
    knots = np.arange(-2, len(edge) + 6, 7)
    ys = np.interp(knots, np.arange(len(edge)), edge)
    over = [(cols[first] + x, y - 0.8 + rng.uniform(-0.5, 0.5)) for x, y in zip(knots, ys)]
    thick = np.clip(np.minimum(np.arange(len(over)), np.arange(len(over))[::-1]) / 2.0, 0, 1)
    under = [(x, y + (1.9 + rng.uniform(0, 1.6)) * k) for (x, y), k in zip(over, thick)]
    foam = np.zeros((h * 4, w * 4), np.uint8)
    cv2.fillPoly(foam, [np.int32(np.array(over + under[::-1]) * 4)], 255, cv2.LINE_AA)
    foam = cv2.resize(foam.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA) * 0.85
    a = frame[:, :, 3].astype(np.float32) / 255
    col = frame[:, :, :3].astype(np.float32) / 255
    out_a = foam + a * (1 - foam)
    out = (FOAM * foam[..., None] + col * (a * (1 - foam))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
    return np.clip(np.dstack([out, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def button_frame(icon_id, orig_frame, lit):
    """A button fitted into the box the original frame's picture fills, outlined and shadowed as the
    command icons (make_sheets.icon_frame)."""
    img = master(icon_id)
    box = cmd.picture_box(orig_frame)
    if img is None or box is None:
        return None
    fh, fw = orig_frame.shape[:2]
    x0, y0, x1, y1 = [v * X for v in box]
    pad = int(math.ceil(cmd.LINE_W))
    iw, ih = x1 - x0 - 2 * pad - cmd.STEP, y1 - y0 - 2 * pad - cmd.STEP
    rgb, a = cmd.fit(img, iw, ih)
    gain = SPEC[icon_id].get("gain", 1.0)
    rgb = np.clip(rgb * gain, 0, 1)
    parts = [(np.clip(c * gain, 0, 1), pa) for c, pa in (cmd.fit(own, iw, ih, of=img) for own in cmd.layers(icon_id, master))]
    oh, ow = a.shape
    at = (x0 + pad + (iw - ow) // 2, y0 + pad + (ih - oh) // 2)
    out = cmd.compose(rgb, a, (fw * X, fh * X), at, lit, parts=parts)
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def make_sheet(sheet):
    fw, fh = sheet["frame"]
    made = {}
    # Both sheets are laid by the plain frames: a lit one's bright pieces have none of the dark picture_box looks for.
    plain = cmd.to_bgra(cv2.imread(os.path.join(ROOT, sheet["file"]), cv2.IMREAD_UNCHANGED))
    for name, lit in ((sheet["file"], False), (sheet["lit"], True)):
        orig = cmd.to_bgra(cv2.imread(os.path.join(ROOT, name), cv2.IMREAD_UNCHANGED))
        new = np.zeros((orig.shape[0] * X, orig.shape[1] * X, 4), np.uint8)
        missing = []
        for i, icon_id in enumerate(sheet["frames"]):
            fr = plain[:, i * fw:(i + 1) * fw]
            f = (ship_frame if sheet.get("ships") else button_frame)(icon_id, fr, lit)
            if f is None:
                missing.append(icon_id)
                continue
            new[:, i * fw * X:(i + 1) * fw * X] = f
        if missing:
            raise SystemExit("%s: no master for %s (run with render)" % (name, ", ".join(missing)))
        made[name] = (orig, new)
    return made


def make_forts():
    """HFORT1-7 chunk 0 from fort_render.py's sheet (render/fort/fort_<c><r>.png and its shadow twin, the
    frames of one parity of column and row each, four times the original's pixels), with the dark line
    round the solid shapes (not round the shadow)."""
    made = {}
    fw, fh = FORT_FRAME
    renders = {}
    for c in (0, 1):
        for r in (0, 1):
            f = os.path.join(RENDER, "fort", "fort_%d%d.png" % (c, r))
            s = os.path.join(RENDER, "fort", "fort_shadow_%d%d.png" % (c, r))
            if not os.path.exists(f) or not os.path.exists(s):
                raise SystemExit("no %s (run with fort)" % f)
            renders[c, r] = (cv2.imread(f, cv2.IMREAD_UNCHANGED), cv2.imread(s, cv2.IMREAD_UNCHANGED))
    for level in range(1, FORT_LEVELS + 1):
        name = "assets/harbor/fort%d_damage.png" % level
        orig = cmd.to_bgra(cv2.imread(os.path.join(ROOT, name), cv2.IMREAD_UNCHANGED))
        new = np.zeros((fh * X, fw * FORT_STAGES * X, 4), np.uint8)
        row = level - 1
        for stage in range(FORT_STAGES):
            obj_img, shadow_img = renders[stage % 2, row % 2]
            cut = (slice(row * fh * X, (row + 1) * fh * X), slice(stage * fw * X, (stage + 1) * fw * X))
            obj = obj_img[cut].astype(np.float32) / 255
            a = obj[:, :, 3]
            rgb = np.where(a[..., None] > 1e-4, obj[:, :, :3] / np.maximum(a[..., None], 1e-4), 0)
            shadow = shadow_img[cut][:, :, 3].astype(np.float32) / 255
            new[:, stage * fw * X:(stage + 1) * fw * X] = fort_compose(rgb, a, shadow)
        made[name] = (orig, new)
    return made


FORT_SHADOW_ALPHA = 0.55


def fort_compose(rgb, a, shadow):
    """The fort over its see-through shadow, the dark line round its solid shape (thinner than an
    icon's, the fort being drawn larger)."""
    h, w = a.shape
    inside = (a >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    line_w = 1.6
    shape = np.maximum(a, np.clip(line_w + 0.5 - d, 0, 1))
    out_c = np.zeros((h, w, 3), np.float32)
    out_a = np.zeros((h, w), np.float32)
    if shadow is not None:
        out_a = np.clip(shadow, 0, 1) * FORT_SHADOW_ALPHA
    out_c, out_a = cmd.over(out_c, out_a, np.zeros_like(rgb) + cmd.LINE / 255, shape)
    out_c, out_a = cmd.over(out_c, out_a, rgb, a)
    return np.clip(np.dstack([out_c, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def dest(name):
    folder, file = os.path.split(name)
    return os.path.join(ROOT, folder, "ny", "x4", file)


def compare(made):
    rows = []
    for name, (orig, new) in made.items():
        o4 = cv2.resize(orig, (new.shape[1], new.shape[0]), interpolation=cv2.INTER_NEAREST)
        pair = np.vstack([cmd.on_paper(o4), np.zeros((6, new.shape[1], 3), np.uint8) + 90, cmd.on_paper(new)])
        head = np.zeros((26, pair.shape[1], 3), np.uint8) + np.uint8(cmd.PARCHMENT)
        cv2.putText(head, os.path.basename(name) + "  (original 4x above, new below)", (6, 18), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, (30, 40, 60), 1, cv2.LINE_AA)
        block = np.vstack([head, pair])
        for i in range(0, block.shape[1], 1600):
            rows.append(block[:, i:i + 1600])
    W = max(r.shape[1] for r in rows)
    rows = [cv2.copyMakeBorder(r, 0, 12, 0, W - r.shape[1], cv2.BORDER_CONSTANT, value=cmd.PARCHMENT) for r in rows]
    out = os.path.join(ROOT, ".shots/kontor_ny")
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, "icons_compare.png"), np.vstack(rows))


def main():
    args = sys.argv[1:]
    forts = "fort" in args
    if forts:
        args.remove("fort")
        render_forts()
    if args and args[0] == "render":
        render(args[1:])
    made = {}
    for sheet in SHEETS:
        made.update(make_sheet(sheet))
    if forts:
        made.update(make_forts())
    for name, (orig, new) in made.items():
        path = dest(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        cv2.imwrite(path, new, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    compare(made)
    print("sheets written:", ", ".join(os.path.relpath(dest(n), ROOT) for n in made))


if __name__ == "__main__":
    main()
