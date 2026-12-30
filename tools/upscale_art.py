#!/usr/bin/env python3
"""Upscale the game's art x4 into assets_hd/, which Style.art draws in place of assets/.

Each picture keeps its logical size: the game reads a file here as a quarter of its pixels.
Real-ESRGAN gives the shapes, and the original the colours, so nothing can drift, and its texture,
which the upscaler smooths away. A .hdimg is a WebP under a name Godot does not import.

    tools/upscale_art.py [folder or file ...]    default: the whole list below

Needs Real-ESRGAN's macOS build unpacked in .shots/esr, or its folder in ESRGAN_DIR.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
from fnmatch import fnmatch
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ROOT / "assets_hd"
TOOL = Path(os.environ.get("ESRGAN_DIR", ROOT / ".shots" / "esr"))
SCALE = 4
QUALITY = 88

# Model, share of the original's light and dark, its texture, fine and coarse grain. Tuned by eye
# at full screen: parchment wants the anime model's clean lines, the chart the original's softness.
RECIPES = {
    "board": ("realesrgan-x4plus-anime", 0.0, 0.55, 0.03, 0.015),
    "picture": ("realesrgan-x4plus", 0.0, 0.35, 0.02, 0.0),
    "chart": ("realesrgan-x4plus", 0.60, 0.25, 0.02, 0.01),
    "sprite": ("realesrgan-x4plus", 0.25, 0.20, 0.0, 0.0),
    "icon": ("realesrgan-x4plus-anime", 0.25, 0.20, 0.0, 0.0),
}
# These are cut out, so what lies under their transparent parts must not show at the edge.
CUT_OUT = ("sprite", "icon")

# Sheets go through a frame at a time, or neighbours would bleed into each other.
SHEETS = {
    "info/topics.png": (400, 370),
    "map/mission_pictures.png": (240, 144),
    "harbor/fort*_damage.png": (101, 67),
    "battle/ball.png": (14, 14),
    "battle/blast.png": (60, 56),
    "battle/cpu.png": (27, 27),
    "battle/events.png": (240, 144),
    "battle/fort.png": (92, 67),
    "battle/fun_[01].png": (36, 17),
    "battle/fun_[23].png": (76, 49),
    "battle/fun_4.png": (79, 79),
    "battle/fun_5.png": (49, 35),
    "battle/fun_6.png": (58, 42),
    "battle/fun_[78].png": (79, 33),
    "battle/fun_9.png": (56, 38),
    "battle/fun_10.png": (56, 38),
    "battle/mark.png": (15, 15),
    "battle/menu.png": (24, 24),
    "battle/puff.png": (9, 9),
    "battle/ram.png": (78, 78),
    "battle/result_ships.png": (70, 48),
    "battle/rose.png": (45, 46),
    "battle/ships_*.png": (79, 79),
    "battle/sink_*.png": (79, 79),
    "battle/smoke_*.png": (30, 30),
    "battle/speed.png": (73, 29),
    "battle/splash.png": (60, 56),
    "battle/swords.png": (32, 33),
    "battle/truce.png": (27, 27),
    "battle/white_flag.png": (55, 41),
    "battle/wreck_*.png": (73, 38),
    "chronicle/pics.png": (98, 97),
    "harbor/fleet_ships*.png": (44, 77),
    "harbor/fleets*.png": (24, 24),
    "harbor/hcomms*.png": (24, 24),
    "harbor/workers.png": (11, 22),
    "info/marks.png": (15, 15),
    "info/list_slider.png": (48, 24),
    "menu/sound_arrows.png": (17, 11),
    "kontor/tcomms*.png": (24, 24),
    "map/card_yard.png": (54, 38),
    "map/forts.png": (46, 30),
    "map/harbors.png": (125, 53),
    "map/pans.png": (526, 105),
    "map/picons*.png": (16, 16),
    "map/route_dots.png": (8, 8),
    "map/sights.png": (175, 105),
    "map/view_rose.png": (24, 24),
    "map/view_ships*.png": (34, 22),
    "map/view_far_ships.png": (21, 13),
    "ships/portraits.png": (44, 77),
    "ships/blue.png": (79, 79),
    "ships/green.png": (79, 79),
    "ships/pirates.png": (79, 79),
    "ships/red.png": (79, 79),
    "ships/yellow.png": (79, 79),
    "transfer/tships*.png": (50, 40),
    "treaty/icons*.png": (48, 32),
    "ui/arrows.png": (17, 11),
    "ui/bullets.png": (16, 16),
    "ui/compass.png": (24, 24),
    "ui/cursors.png": (32, 32),
    "ui/cursor_lots.png": (63, 54),
    "ui/controls*.png": (34, 39),
    "ui/flags_small*.png": (20, 30),
    "ui/flags.png": (48, 32),
    "ui/flags_[lnx]*.png": (48, 32),
    "ui/gcomms_side*.png": (11, 17),
    "ui/gcomms.png": (24, 24),
    "ui/gcomms_lit.png": (24, 24),
    "ui/gicons.png": (24, 24),
    "ui/goods*.png": (24, 24),
    "ui/objects.png": (24, 24),
    "ui/pcomms*.png": (24, 24),
    "ui/ships.png": (70, 48),
    "ui/supplies.png": (24, 24),
    "ui/wheel.png": (54, 54),
    "ui/wheel_ring.png": (54, 54),
}

# A picture laid over another is upscaled in its place, or the two papers no longer meet.
OVER = {
    "info/topics.png": ("info/infoview.png", (220, 86)),
}

WORK = {
    "maps": "chart",
    "map/finance_panel.png": "board",
    "map/fleet_hold.png": "board",
    "map/fleet_hold_own.png": "board",
    "map/fleet_panel.png": "board",
    "map/harbor_card.png": "board",
    "map/harbor_panel.png": "board",
    "map/mission_panel.png": "board",
    "map/mission_panel_split.png": "board",
    "map/mission_pictures.png": "picture",
    "map/news_board.png": "board",
    "map/news_note.png": "board",
    "map/object_panel.png": "board",
    "map/treaty_note.png": "board",
    "map/treaty_offer.png": "board",
    "dialogs": "board",
    "menu/back.png": "board",
    "menu/back2.png": "board",
    "menu/board.png": "board",
    "menu/credits.png": "board",
    "menu/disk.png": "board",
    "menu/hall.png": "board",
    "menu/settings_*.png": "board",
    "menu/sound.png": "board",
    "info/infoview.png": "board",
    "info/quill.png": "picture",
    "info/topics.png": "board",
    "treaty/board.png": "board",
    "chronicle/panel.png": "board",
    "harbor/hback*.png": "picture",
    "harbor/fort*.png": "sprite",
    "harbor/yard_*.png": "sprite",
    "harbor/mooring.png": "sprite",
    "harbor/kontor.png": "sprite",
    "harbor/arsenal.png": "board",
    "harbor/fleet_board.png": "board",
    "harbor/fleet_hold.png": "board",
    "ships/harbor/*.png": "sprite",
    "transfer/tback*.png": "picture",
    "town/mback*.png": "picture",
    "town/lots/*.png": "sprite",
    "battle/back/*.png": "picture",
    "battle/intro.png": "picture",
    "battle/events.png": "picture",
    "battle/results.png": "board",
    "battle/results_fort_*.png": "board",
    "battle/panel.png": "board",
    "battle/defend_board.png": "board",
    "battle/event_board.png": "board",
    "battle/hold.png": "board",
    "battle/fort_hold.png": "board",
    "battle/cpu.png": "icon",
    "battle/truce.png": "icon",
    "battle/rose.png": "icon",
    "battle/speed.png": "icon",
    "battle/menu.png": "icon",
    "battle/mark.png": "icon",
    "battle/frame.png": "icon",
    "battle/route_dot.png": "icon",
    "battle/ships_*.png": "sprite",
    "battle/sink_*.png": "sprite",
    "battle/wreck_*.png": "sprite",
    "battle/smoke_*.png": "sprite",
    "battle/fun_*.png": "sprite",
    "battle/fort.png": "sprite",
    "battle/white_flag.png": "sprite",
    "battle/ball.png": "sprite",
    "battle/puff.png": "sprite",
    "battle/ram.png": "sprite",
    "battle/blast.png": "sprite",
    "battle/splash.png": "sprite",
    "battle/swords.png": "sprite",
    "battle/result_ships.png": "sprite",
    "ships/*.png": "sprite",
    "ui/ships.png": "sprite",
    "ui/cursors.png": "icon",
    "ui/cursor_lots.png": "icon",
    "map/view_ships*.png": "sprite",
    "map/view_far_ships.png": "sprite",
    "map/forts.png": "sprite",
    "map/harbors.png": "sprite",
    "transfer/tships*.png": "sprite",
    "map/pans.png": "picture",
    "map/sights.png": "picture",
    "map/round_back.png": "picture",
    "chronicle/pics.png": "picture",
    "map/options_panel.png": "board",
    "ui/banner.png": "board",
    "ui/first_help.png": "board",
    "ui/gtitle.png": "board",
    "ui/phead.png": "board",
    "ui/arrows.png": "icon",
    "ui/bullets.png": "icon",
    "ui/compass.png": "icon",
    "ui/controls*.png": "icon",
    "ui/flags*.png": "icon",
    "ui/gcomms*.png": "icon",
    "ui/gicons.png": "icon",
    "ui/goods*.png": "icon",
    "ui/objects.png": "icon",
    "ui/pcomms*.png": "icon",
    "ui/supplies.png": "icon",
    "ui/wheel*.png": "icon",
    "map/card_*.png": "icon",
    "map/picons*.png": "icon",
    "map/route_dots.png": "icon",
    "map/view_rose.png": "icon",
    "kontor/tcomms*.png": "icon",
    "treaty/icons*.png": "icon",
    "transfer/gauge*.png": "icon",
    "harbor/fleet_ships*.png": "sprite",
    "harbor/workers.png": "sprite",
    "harbor/fleets*.png": "icon",
    "harbor/hcomms*.png": "icon",
    "info/marks.png": "icon",
    "info/rose.png": "icon",
    "info/scrollbar.png": "icon",
    "info/slider.png": "icon",
    "info/list_slider.png": "icon",
    "menu/sound_arrows.png": "icon",
    "help/*.png": "icon",
    "help/ausgaben.png": "board",
    "help/back.png": "board",
    "help/bar.png": "board",
    "help/festung.png": "board",
    "help/fleet.png": "board",
    "help/gbilanz.png": "board",
    "help/gefecht.png": "board",
    "help/ginfo.png": "board",
    "help/harbour2.png": "board",
    "help/info2.png": "board",
    "help/info3.png": "board",
    "help/kontor10.png": "board",
    "help/lander.png": "board",
    "help/message.png": "board",
    "help/prod1.png": "board",
    "help/savegame.png": "board",
    "help/soundm.png": "board",
    "help/startopt.png": "board",
    "help/startscr.png": "board",
    "help/thema.png": "board",
    "help/titelbar.png": "board",
    "help/transfer.png": "board",
    "help/verm.png": "board",
    "help/waren.png": "board",
    "help/werft.png": "board",
    "help/win.png": "board",
    "help/hafen4.png": "picture",
    "help/makler.png": "picture",
    "help/worldmap.png": "picture",
    "town/demolish*.png": "icon",
}


def noise(size, scale, seed):
    rng = random.Random(seed)
    w, h = max(1, int(size[0] / scale)), max(1, int(size[1] / scale))
    return Image.frombytes("L", (w, h), rng.randbytes(w * h)).resize(size, Image.BICUBIC)


def amplify(image, amount):
    return image.point([max(0, min(255, int(128 + (v - 128) * amount))) for v in range(256)])


def filled(image):
    """The picture with nearby colour under its transparent parts, which hold black, so no dark
    rim runs in from the edge."""
    alpha = image.getchannel("A")
    solid = alpha.point(lambda v: 255 if v > 127 else 0)
    if solid.getbbox() is None:
        return image.convert("RGB")
    rgb = image.convert("RGB")
    mean = rgb.resize((1, 1), Image.BOX, box=solid.getbbox()).getpixel((0, 0))
    grown = Image.composite(rgb, Image.new("RGB", rgb.size, mean), solid)
    for radius in (8, 4, 2, 1, 1):
        grown = Image.composite(rgb, grown.filter(ImageFilter.GaussianBlur(radius)), solid)
    return grown


def cut_edge(small, size):
    """A crisp cut-out from the original's: smooth, then drawn tight."""
    alpha = small.getchannel("A").resize(size, Image.BICUBIC)
    return alpha.point(lambda v: max(0, min(255, (v - 80) * 3)))


def finish(small, big, kind):
    """The upscaler's shapes with the original's colour, texture and a little grain."""
    _, share, texture, fine, coarse = RECIPES[kind]
    cut = kind in CUT_OUT
    source = filled(small) if cut else small.convert("RGB")
    soft = source.resize(big.size, Image.BICUBIC)
    light = big.convert("L")
    if share:
        light = Image.blend(light, soft.convert("L"), share)
    _, cb, cr = soft.filter(ImageFilter.GaussianBlur(3)).convert("YCbCr").split()
    if texture:
        flat = source.convert("L").resize(big.size, Image.BICUBIC)
        lost = ImageChops.subtract(flat, flat.filter(ImageFilter.GaussianBlur(10)), 1, 128)
        light = ImageChops.add(light, amplify(lost, texture), 1, -128)
    if fine:
        light = ImageChops.add(light, amplify(noise(big.size, 2, 1), fine), 1, -128)
    if coarse:
        light = ImageChops.add(light, amplify(noise(big.size, 5, 2), coarse), 1, -128)
    done = Image.merge("YCbCr", (light, cb, cr)).convert("RGBA")
    done.putalpha(cut_edge(small, big.size) if cut else big.convert("RGBA").getchannel("A"))
    return done


def upscale(folder, target, model):
    target.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(TOOL / "realesrgan-ncnn-vulkan"), "-i", str(folder), "-o", str(target), "-n", model,
         "-s", str(SCALE), "-m", str(TOOL / "models")],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wanted(args):
    found = {}
    for key, recipe in WORK.items():
        path = ASSETS / key
        files = sorted(ASSETS.glob(key)) if "*" in key else sorted(path.glob("*.png")) if path.is_dir() else [path]
        for file in files:
            rel = file.relative_to(ASSETS).as_posix()
            if not args or any(rel == a or rel.startswith(a.rstrip("/") + "/") for a in args):
                found[rel] = recipe
    return found


def frames_of(rel, image):
    size = next((frame for key, frame in SHEETS.items() if fnmatch(rel, key)), None)
    if size is None:
        return [(0, 0, image)]
    fw, fh = size
    return [(x, y, image.crop((x, y, x + fw, y + fh)))
            for y in range(0, image.height, fh) for x in range(0, image.width, fw)]


def placed(rel, frame):
    if rel not in OVER:
        return frame
    under, at = OVER[rel]
    whole = Image.open(ASSETS / under).convert("RGBA")
    whole.alpha_composite(frame, at)
    return whole


def main():
    jobs = wanted(sys.argv[1:])
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        models = {}
        for rel, kind in jobs.items():
            model = RECIPES[kind][0]
            folder = work / "in" / model
            folder.mkdir(parents=True, exist_ok=True)
            image = Image.open(ASSETS / rel).convert("RGBA")
            for n, (_, _, frame) in enumerate(frames_of(rel, image)):
                source = filled(frame) if kind in CUT_OUT else placed(rel, frame)
                source.save(folder / f"{rel.replace('/', '__')}__{n}.png")
            models[model] = folder
        for model, folder in models.items():
            upscale(folder, work / "out" / model, model)
        for rel, kind in jobs.items():
            image = Image.open(ASSETS / rel).convert("RGBA")
            sheet = Image.new("RGBA", (image.width * SCALE, image.height * SCALE))
            for n, (x, y, frame) in enumerate(frames_of(rel, image)):
                big = Image.open(work / "out" / RECIPES[kind][0] / f"{rel.replace('/', '__')}__{n}.png").convert("RGBA")
                if rel in OVER:
                    at = OVER[rel][1]
                    big = big.crop((at[0] * SCALE, at[1] * SCALE, (at[0] + frame.width) * SCALE, (at[1] + frame.height) * SCALE))
                    big.putalpha(frame.getchannel("A").resize(big.size, Image.BICUBIC))
                sheet.paste(finish(frame, big, kind), (x * SCALE, y * SCALE))
            if max(sheet.size) > 16383:
                raise SystemExit(f"{rel}: {sheet.size} is over the GPU's and WebP's 16384 pixels")
            target = (OUT / rel).with_suffix(".hdimg")
            target.parent.mkdir(parents=True, exist_ok=True)
            sheet.save(target, format="WEBP", quality=QUALITY, method=6)
            print(rel, kind, target.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
