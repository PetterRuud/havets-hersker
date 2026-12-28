"""The battle's symbols and controls made into sheets for Grafikk: ny (assets/battle/ny/x4/<name>.png,
four times the original's pixels, the same frames, order and rows), from the masters battle_render.py
renders (render/<id>.png).

    PYTHON -I tools/comfyui/battle/boards/battle_sheets.py [render] [ID ...]

render first renders the masters (all, or the ids given) in one Blender run. Then:

- menu.png (BMENUX, 17 symbols, the plain row over the lit one): each symbol is fitted into the box
  the original frame's picture fills, outlined as the command icons are (the dark line), with the lit
  row drawn as theirs (tools/comfyui/icons/commands/make_sheets.py: lighter, the warm line inside).
- result_ships.png (GSHIPS for the AUSWERTUNG): the hulls under sail, as long as the original's and
  as tall as the frame allows, the bare hulls in their partner's crop and place, no shadow and no dark
  line (the owner's wish, 2026-12-28), a lit one in a soft warm glow; their grey canvas lifted to white
  as GSHIPS' sails (white_sails).
- events.jpg (BEREIGX): its eleven pictures side by side, painted (events_paint.py).
- rose.png, cpu.png, truce.png, speed.png, swords.png, frame.png, mark.png: the master is the whole
  frame, rendered on its pixels (eight to a pixel, taken down to four), so the animation keeps its
  scale and centre; outlined, and shadowed where the original casts one.

The shadow is the original's place for it (three pixels down and right at four) in a see-through
black rather than the command icons' brown, as these lie on the sea. Writes
.shots/battle_ny/boards/icons_compare.png: each sheet, the original at 4x over the new one.

PYTHON is ~/Developer/ComfyUI/.venv/bin/python (OpenCV, numpy).
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools/comfyui/icons/commands"))
sys.path.insert(0, HERE)
import make_sheets as cmd  # noqa: E402
import events_paint  # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
X = cmd.X
SPEC = json.load(open(os.path.join(HERE, "icons.json")))
RENDER = os.path.join(HERE, "render")
SHADOW_ALPHA = 0.45
SEA = (150, 90, 40)  # BGR, the comparison's backdrop


def render(ids):
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "battle_render.py"), "--", RENDER] + list(ids), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def master(icon_id):
    f = os.path.join(RENDER, icon_id + ".png")
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def gain(icon_id):
    commands = {i["id"]: i for i in json.load(open(os.path.join(ROOT, "tools/comfyui/icons/commands/icons.json")))["icons"]}
    for icon in SPEC["icons"]:
        if icon["id"] == icon_id or ("variants" in icon and icon_id.rsplit("_", 1)[0] == icon["id"]):
            return icon.get("gain", commands.get(icon.get("same_as", ""), {}).get("gain", 1.0))
    return 1.0


def compose(rgb, a, size, at, lit, line_w=cmd.LINE_W, shadow=True, parts=()):
    """One frame: a see-through dark shadow, the dark line and the object (lit: brighter, with the warm
    line inside the dark one), back to front. line_w 0 is no line; lit, it then lies in a soft warm glow.
    parts, the object's layers, are laid over it with a line of their own, as cmd.compose does."""
    w, h = size
    obj = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    x0, y0 = at
    oh, ow = a.shape
    obj[y0:y0 + oh, x0:x0 + ow] = a
    col[y0:y0 + oh, x0:x0 + ow] = cmd.brighten(rgb) if lit else rgb
    inside = (obj >= 0.3).astype(np.uint8)
    d = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    shape = np.maximum(obj, np.clip(line_w + 0.5 - d, 0, 1)) if line_w else obj
    out_c = np.zeros((h, w, 3), np.float32)
    out_a = np.zeros((h, w), np.float32)
    if shadow:
        m = np.float32([[1, 0, cmd.STEP], [0, 1, cmd.STEP]])
        out_a = cv2.warpAffine(shape, m, (w, h)) * SHADOW_ALPHA
    if line_w:
        out_c, out_a = cmd.over(out_c, out_a, np.zeros_like(col) + cmd.LINE / 255, shape)
    elif lit:
        glow = np.clip(cv2.GaussianBlur(obj, (0, 0), 3.5) * 1.5, 0, 0.8)
        out_c, out_a = cmd.over(out_c, out_a, np.zeros_like(col) + cmd.WARM / 255, glow)
    out_c, out_a = cmd.over(out_c, out_a, col, obj)
    for k, (part_rgb, part_a) in enumerate(parts):
        own = np.zeros((h, w), np.float32)
        own[y0:y0 + oh, x0:x0 + ow] = part_a
        col[y0:y0 + oh, x0:x0 + ow] = cmd.brighten(part_rgb) if lit else part_rgb
        if k and line_w:
            d_own = cv2.distanceTransform(1 - (own >= 0.3).astype(np.uint8), cv2.DIST_L2, 5)
            out_c, out_a = cmd.over(out_c, out_a, np.zeros_like(col) + cmd.LINE / 255, np.clip(line_w + 0.5 - d_own, 0, 1) * shape)
        out_c, out_a = cmd.over(out_c, out_a, col, own)
    if lit and line_w:
        d_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        warm = np.clip(cmd.WARM_W + 0.5 - d_in, 0, 1) * obj
        out_c, out_a = cmd.over(out_c, out_a, np.zeros_like(col) + cmd.WARM / 255, warm)
    return np.clip(np.dstack([out_c, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def white_sails(rgb):
    """The Tripo hulls' grey canvas made white, as GSHIPS' sails are: the pale, nearly colourless
    parts (the sails; the hulls' wood is brown, their trim saturated) lifted towards white."""
    high = rgb.max(axis=2)
    low = rgb.min(axis=2)
    sat = (high - low) / np.maximum(high, 1e-4)
    canvas = np.clip((0.2 - sat) / 0.08, 0, 1) * np.clip((high - 0.3) / 0.15, 0, 1)
    return np.clip(rgb + (1 - rgb) * (0.35 * canvas)[..., None], 0, 1)


def fitted(icon_id, orig_frame, lit, shadow=True, partner=None, partner_frame=None, ship=False, line_w=cmd.LINE_W):
    """The master fitted into the box the original frame's picture fills. With a partner (a bare hull's
    hull under sail), the master takes the partner's crop, scale and place instead, so the two match
    (they are rendered in one framing)."""
    img = master(icon_id)
    lead = master(partner) if partner else img
    box = cmd.picture_box(partner_frame if partner else orig_frame)
    if img is None or lead is None or box is None:
        return None
    fh, fw = orig_frame.shape[:2]
    x0, y0, x1, y1 = [v * X for v in box]
    pad = int(np.ceil(line_w))
    step = cmd.STEP if shadow else 0
    iw, ih = x1 - x0 - 2 * pad - step, y1 - y0 - 2 * pad - step
    stretch = icon_id.startswith("tri_")
    ys, xs = np.nonzero(lead[:, :, 3] > 8)
    crop = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
    mh, mw = crop[1] - crop[0], crop[3] - crop[2]
    if stretch:
        nw, nh = iw, ih
    elif ship:
        # As long as the original's, as tall as the frame allows, standing where the original's keel is.
        s = min((x1 - x0) / mw, (fh * X - 2 * pad) / mh)
        nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
    else:
        s = min(iw / mw, ih / mh)
        nw, nh = max(1, round(mw * s)), max(1, round(mh * s))
    m = img[crop[0]:crop[1], crop[2]:crop[3]].astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3]
    rgb = np.clip(np.where(a[..., None] > 1e-4, m[:, :, :3] / np.maximum(a[..., None], 1e-4), 0), 0, 1)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = np.clip(grey[:, :, None] + (rgb - grey[:, :, None]) * cmd.SATURATION, 0, 1)
    rgb = np.clip(rgb * gain(icon_id), 0, 1)
    if ship and icon_id.startswith("ship_"):
        rgb = white_sails(rgb)
    at = (x0 + pad + (iw - nw) // 2, y0 + pad + (ih - nh) // 2)
    if ship:
        at = (int(np.clip(at[0], 0, fw * X - nw)), int(np.clip(y1 - pad - nh, 0, fh * X - nh)))
    parts = [] if ship or partner or stretch else [(np.clip(c * gain(icon_id), 0, 1), pa)
                                                   for c, pa in (cmd.fit(own, iw, ih, of=img) for own in cmd.layers(icon_id, master))]
    return compose(rgb, a, (fw * X, fh * X), at, lit, line_w, shadow, parts)


def glint(img, at, size=3.4):
    """A small star of light on the polished copper, at (x, y) in the original's pixels, as BBIBX's frames
    have: a white heart and four thin rays, pale blue at their ends."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    dx, dy = np.abs(xx / X - at[0]), np.abs(yy / X - at[1])
    ray = np.maximum(np.clip(1 - dx / size, 0, 1) * np.clip(1 - dy / (0.12 + 0.4 * np.clip(1 - dx / size, 0, 1)), 0, 1),
                     np.clip(1 - dy / size, 0, 1) * np.clip(1 - dx / (0.12 + 0.4 * np.clip(1 - dy / size, 0, 1)), 0, 1))
    heart = np.exp(-(dx ** 2 + dy ** 2) / 0.75)
    a = np.clip(np.maximum(ray * 1.3, heart), 0, 1)
    colour = np.float32([1.0, 0.86, 0.78]) + np.float32([0.0, 0.14, 0.22]) * np.clip(a * 1.6, 0, 1)[..., None]
    out_c, out_a = cmd.over(img[:, :, :3].astype(np.float32) / 255, img[:, :, 3].astype(np.float32) / 255, colour, a)
    return np.clip(np.dstack([out_c, out_a]) * 255 + 0.5, 0, 255).astype(np.uint8)


def fixed(icon_id, size, line_w, shadow, glints=()):
    """A master rendered on the whole frame, taken down to four pixels a pixel."""
    img = master(icon_id)
    if img is None:
        return None
    fw, fh = size
    m = img.astype(np.float32) / 255
    m[:, :, :3] *= m[:, :, 3:4]
    m = cv2.resize(m, (fw * X, fh * X), interpolation=cv2.INTER_AREA)
    a = m[:, :, 3:4]
    rgb = np.where(a > 1e-4, m[:, :, :3] / np.maximum(a, 1e-4), 0)
    grey = rgb @ np.float32([0.114, 0.587, 0.299])
    rgb = np.clip(grey[:, :, None] + (rgb - grey[:, :, None]) * cmd.SATURATION, 0, 1)
    out = compose(rgb, a[:, :, 0], (fw * X, fh * X), (0, 0), False, line_w, shadow)
    for at in glints:
        out = glint(out, at)
    return out


def make_sheet(sheet):
    fw, fh = sheet["frame"]
    orig = cmd.to_bgra(cv2.imread(os.path.join(ROOT, "assets/battle", sheet["file"]), cv2.IMREAD_UNCHANGED))
    new = np.zeros((orig.shape[0] * X, orig.shape[1] * X, 4), np.uint8)
    if "fit" in sheet:
        ids = [e if isinstance(e, str) else e[0] for e in sheet["fit"]]
        for row in range(sheet.get("rows", 1)):
            # A ship's lit frame takes the plain one's place (picture_box misses the lit wreck's brightest pieces).
            by = 0 if sheet.get("ship_fit") else row
            for i, entry in enumerate(sheet["fit"]):
                fr = orig[by * fh:(by + 1) * fh, i * fw:(i + 1) * fw]
                partner, partner_frame = None, None
                if not isinstance(entry, str):
                    partner = entry[1]
                    k = ids.index(partner)
                    partner_frame = orig[by * fh:(by + 1) * fh, k * fw:(k + 1) * fw]
                f = fitted(ids[i], fr, row in sheet.get("lit_rows", []), sheet.get("shadow", True), partner, partner_frame,
                           sheet.get("ship_fit", False) and ids[i].startswith("ship_"), sheet.get("line", cmd.LINE_W))
                if f is not None:
                    new[row * fh * X:(row + 1) * fh * X, i * fw * X:(i + 1) * fw * X] = f
    else:
        for i, icon_id in enumerate(sheet["fixed"]):
            f = fixed(icon_id, (fw, fh), sheet.get("line", cmd.LINE_W), sheet.get("shadow", True), sheet.get("glints", ()))
            if f is not None:
                new[:, i * fw * X:(i + 1) * fw * X] = f
    return orig, new


def on_sea(img):
    a = img[:, :, 3:4].astype(np.float32) / 255
    bg = np.zeros(img.shape[:2] + (3,), np.float32) + SEA
    return (img[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)


def compare(made):
    rows = []
    for name, (orig, new) in made.items():
        o4 = cv2.resize(orig, (new.shape[1], new.shape[0]), interpolation=cv2.INTER_NEAREST)
        pair = np.vstack([on_sea(o4), np.zeros((6, new.shape[1], 3), np.uint8) + 30, on_sea(new)])
        head = np.zeros((26, pair.shape[1], 3), np.uint8) + 230
        cv2.putText(head, name + "  (original 4x above, new below)", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 30, 30), 1,
                    cv2.LINE_AA)
        block = np.vstack([head, pair])
        for i in range(0, block.shape[1], 1600):
            rows.append(block[:, i:i + 1600])
    W = max(r.shape[1] for r in rows)
    rows = [cv2.copyMakeBorder(r, 0, 12, 0, W - r.shape[1], cv2.BORDER_CONSTANT, value=(230, 230, 230)) for r in rows]
    out = os.path.join(ROOT, ".shots/battle_ny/boards")
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, "icons_compare.png"), np.vstack(rows))


def events(out_dir):
    """BEREIGX's eleven pictures (events_paint.py, 960 x 576) side by side as events.jpg, four times the original's
    240 x 144 each (a picture throughout, so a JPEG)."""
    row = np.hstack([events_paint.picture(n) for n in range(11)])
    cv2.imwrite(os.path.join(out_dir, "events.jpg"), row, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("events.jpg", row.shape[1], "x", row.shape[0])


def main():
    args = sys.argv[1:]
    if args and args[0] == "render":
        render(args[1:])
    made = {}
    for sheet in SPEC["sheets"]:
        made[sheet["file"]] = make_sheet(sheet)
    out_dir = os.path.join(ROOT, "assets/battle/ny/x4")
    os.makedirs(out_dir, exist_ok=True)
    for name, (orig, new) in made.items():
        cv2.imwrite(os.path.join(out_dir, name), new, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    compare(made)
    events(out_dir)
    print("sheets written:", ", ".join(made))


if __name__ == "__main__":
    main()
