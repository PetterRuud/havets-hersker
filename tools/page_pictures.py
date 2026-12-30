"""The pictures of the web page (public/havets-hersker/ in second-voyage/website): the game's own, from what tools/readme_shots.gd has taken in
.shots/page/, and the scroll, the planks, the wheel, the sea and the title of "Grafikk: ny". Writes them to the folder it is given.

    python3 tools/godot_quiet.py --path . --resolution 1920x1080 -s tools/readme_shots.gd -- page       # and once more with: page ny
    python3 tools/godot_quiet.py --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page top ny
    python3 tools/page_pictures.py <website>/public/havets-hersker/images         # needs Pillow, numpy and OpenCV

The title is traced from the original's lettering, so assets/menu/back.png has to be there (tools/comfyui/ui/logo.py).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / ".shots/page"
OUT = Path(sys.argv[1]) if len(sys.argv) == 2 else sys.exit("Which folder? <website>/public/havets-hersker/images")
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import logo  # noqa: E402
import vellum  # noqa: E402

# The rows of fleet_panel.png: its upper roll with clean paper below it, and the drawn ships with the lower roll.
ROLL_TOP = (0, 214)
SHIPS = (812, 1592)
MIDDLE = 60
# The ships of the battle, closer than the window shows them.
BATTLE = (620, 25, 1660, 610)
# The page's sky (--sky in its index.html): the mean of the upper sky of the harbor's picture.
SKY = (66, 87, 167)
# The page's sea (--sea), and how many pixels its tile is wide.
SEA = (53, 97, 143)
SEA_TILE = 1536


def save(image, name, quality=82):
    image.save(OUT / name, quality=quality, method=6)
    print(f"{name}: {image.size}, {(OUT / name).stat().st_size // 1024} KB")


def shot(name):
    return Image.open(SHOTS / f"{name}.png").convert("RGB")


def title():
    """The title without its ground."""
    layer = np.clip(logo.layer(), 0, 1)
    alpha = layer[..., 3:4]
    colour = np.where(alpha > 0, layer[..., 2::-1] / np.maximum(alpha, 1e-4), 0)
    # The glow under the last letter's swash reaches the box's lower edge: it fades out there.
    alpha = alpha * np.clip(np.arange(len(alpha))[::-1] / 16.0, 0, 1)[:, None, None]
    image = Image.fromarray((np.concatenate([np.clip(colour, 0, 1), alpha], 2) * 255 + 0.5).astype(np.uint8), "RGBA")
    return image.crop(image.getbbox())


def scroll():
    """The game's upright scroll without the picture and the plank in its middle. The page stretches the MIDDLE rows
    (border-image), so they are the paper above fading into the paper below, without grain that would show as streaks."""
    panel = Image.open(ROOT / "assets/map/ny/x4/fleet_panel.png").convert("RGBA")
    parts = [np.asarray(panel.crop((0, a, panel.width, b))).astype(np.float32) for a, b in (ROLL_TOP, SHIPS)]
    upper, lower = parts[0][-12:].mean(0), parts[1][:12].mean(0)
    soft = np.exp(-0.5 * (np.arange(-60, 61) / 20.0) ** 2)
    for mean in (upper, lower):  # smooth between the torn edges
        for c in range(3):
            row = np.convolve(np.pad(mean[45:-45, c], 60, "edge"), soft / soft.sum(), "valid")
            mean[45:-45, c] = row
    fade = np.linspace(0, 1, MIDDLE)[:, None, None]
    middle = upper[None] * (1 - fade) + lower[None] * fade
    # The last rows of each part go over into those means, so no edge shows where the stretching begins.
    for part, mean, rows in ((parts[0], upper, slice(-40, None)), (parts[1], lower, slice(0, 40))):
        share = np.linspace(0, 1, 40)[:, None, None]
        share = share if rows.stop is None else share[::-1]
        part[rows] = part[rows] * (1 - share) + mean[None] * share
    whole = np.concatenate([parts[0], middle, parts[1]])
    return Image.fromarray(np.clip(whole + 0.5, 0, 255).astype(np.uint8), "RGBA")


def sea():
    """The open sea of a battle in a light wind, as src/view/battle/sea_water.gdshader draws it, in the page's own blue. Its
    three layers of waves go 3, 4 and 1 times into the tile, so it goes on without an edge."""
    waves = Image.open(ROOT / "assets/battle/back/ny/waves.png").convert("RGB")

    def layer(times, turned=False):
        wide = SEA_TILE // times
        one = np.asarray((waves.transpose(Image.FLIP_TOP_BOTTOM) if turned else waves).resize((wide, wide), Image.LANCZOS))
        v = np.tile(one.astype(np.float32) / 255, (times, times, 1))
        return v[..., 0] * 2 - 1, v[..., 1], v[..., 2] * 2 - 1

    (a, lit_a, high_a), (b, lit_b, high_b), (swell, _, high) = layer(3), layer(4, True), layer(1)
    light = -(a + 0.8 * b) * 0.13 - swell * 0.07 + (high_a + high_b) * 0.04
    glint = lit_a * np.clip((high_b + 0.4 * high + 0.35) / 0.6, 0, 1) + lit_b * np.clip((high_a + 0.4 * high + 0.35) / 0.6, 0, 1)
    colour = np.array(SEA, np.float32) * (1 + light[..., None])
    colour += (np.array((219, 237, 250), np.float32) - colour) * np.minimum(glint, 1)[..., None] * 0.3
    return Image.fromarray(np.clip(colour + 0.5, 0, 255).astype(np.uint8)).transpose(Image.ROTATE_270)  # the wind from above


def main():
    top = shot("top-ny").crop((0, 3, 2560, 1077))
    if not np.asarray(top)[:, -200:].any():
        sys.exit("top-ny.png is not 2560 wide: take it with --resolution 2560x1080 (see the head of this file).")
    save(top, "harbor.webp")
    name = title()
    save(name.resize((1200, round(1200 * name.height / name.width)), Image.LANCZOS), "title.webp", 88)

    # The two looks of one town, without the sides of the wide window: the classic look has no picture there.
    for look in ("classic", "ny"):
        save(shot(f"town-{look}").crop((240, 0, 1680, 1080)).resize((1280, 960), Image.LANCZOS), f"town-{look}.webp", 80)
    save(shot("chart-ny"), "chart.webp", 80)
    save(shot("harbor-ny").resize((1280, 720), Image.LANCZOS), "harbor-boards.webp")
    save(shot("battle-ny").crop(BATTLE), "battle.webp", 86)

    save(scroll(), "scroll.webp", 84)
    for i in range(3):
        # As the boards' planks, 256 x 32 units.
        board = vellum.u8(vellum.plank(np.random.default_rng([vellum.SEED, i]), 256, 32))
        save(Image.fromarray(board[..., [2, 1, 0, 3]]), f"plank{i + 1}.webp", 84)
    save(Image.open(ROOT / "assets/ui/ny/x4/wheel.png").convert("RGBA").crop((0, 0, 216, 216)), "wheel.webp", 88)

    save(sea(), "sea.webp", 60)

    Image.open(ROOT / "assets/icon.png").convert("RGBA").resize((192, 192), Image.LANCZOS).save(OUT / "icon.png", optimize=True)

    # What others show with a link to the page: as its top, the title in the page's sky, into which the harbor's
    # own fades.
    card = Image.new("RGB", (1200, 630), SKY)
    fade = Image.fromarray(np.tile(np.clip(np.arange(450) / 100.0 * 255, 0, 255).astype(np.uint8)[:, None], (1, 1200)))
    card.paste(top.crop((0, 0, 2560, 960)).resize((1200, 450), Image.LANCZOS), (0, 180), fade)
    small = name.resize((900, round(900 * name.height / name.width)), Image.LANCZOS)
    card.paste(small, (150, 28), small)
    card.save(OUT / "share.jpg", quality=86, optimize=True, progressive=True)
    print("share.jpg:", (OUT / "share.jpg").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
