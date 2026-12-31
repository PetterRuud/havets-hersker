"""The pictures of the web page (public/havets-hersker/ in second-voyage/website): the game's own, from what tools/readme_shots.gd has taken in
.shots/page/, and the paper, the planks, the wheel and the title of "Grafikk: ny". Writes them to the folder it is given.

    python3 tools/godot_quiet.py --path . --resolution 1920x1080 -s tools/readme_shots.gd -- page       # and once more with: page ny
    python3 tools/godot_quiet.py --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page top ny
    python3 tools/godot_quiet.py -t 900 --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page table ny
    python3 tools/page_pictures.py <website>/public/havets-hersker/images         # needs Pillow, numpy and OpenCV

The seven promotions are the frames of the game's own films, from tools/comfyui/films_ny/rank_films.py. The title is traced from the original's lettering, so assets/menu/back.png has to be there (tools/comfyui/ui/logo.py).
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / ".shots/page"
OUT = Path(sys.argv[1]) if len(sys.argv) == 2 else sys.exit("Which folder? <website>/public/havets-hersker/images")
sys.path.insert(0, str(ROOT / "tools/comfyui/ui"))
import logo  # noqa: E402
import vellum  # noqa: E402

# The chart between its two rolls, on the table of a window of 2560 x 1080.
CHART = (560, 0, 2000, 1080)
CHARTS = 11
# The 4:3 middle of a wide window: the classic look has no picture beside it.
MIDDLE_4_3 = (240, 0, 1680, 1080)
RANKS = ROOT / "tools/comfyui/films_ny/out/rank"
# The page's sky (--sky in its index.html): the mean of the upper sky of the harbor's picture.
SKY = (66, 87, 167)
# The page's paper: its tile's pixels, shown at half their size, how many more are made to close it, and how much of the boards' ripples and
# stains it has. Its torn edge: the strip's height, how much of that is above the paper, and the row where the tile below it begins.
PAPER_TILE, PAPER_OVER, PAPER_CALM = 2400, 480, (0.2, 0.2)
EDGE_HIGH, EDGE_ABOVE, PAPER_FROM = 280, 44, 100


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


def wrapped(picture, size, axis):
    """A picture's first `size` rows (or columns), which go on into themselves: those past the end are laid over the beginning."""
    picture = np.moveaxis(picture, axis, 0)
    over = len(picture) - size
    share = np.linspace(0, 1, over, dtype=np.float32).reshape(-1, *[1] * (picture.ndim - 1))
    share = share * share * (3 - 2 * share)
    out, mean = picture[:size].copy(), picture.mean((0, 1) if picture.ndim > 2 else None, dtype=np.float64).astype(np.float32)
    # Two unlike papers laid over each other would be paler than either.
    out[:over] = mean + ((picture[:over] - mean) * share + (picture[size:] - mean) * (1 - share)) / np.sqrt(share ** 2 + (1 - share) ** 2)
    return np.moveaxis(out, 0, axis)


def paper():
    """The boards' paper (vellum.py) as a tile that goes on without an edge, its faint ripples across as on an upright scroll. BGR, 0..1."""
    rng = np.random.default_rng([vellum.SEED, 7])
    long = PAPER_TILE + PAPER_OVER
    whole = vellum.vellum(rng, long, long, *PAPER_CALM).transpose(1, 0, 2)
    return np.clip(wrapped(wrapped(whole, PAPER_TILE, 0), PAPER_TILE, 1), 0, 1)


def edge(tile):
    """The paper's upper edge, torn and burnt as the boards' are, with its shadow on the picture it lies on. It goes on sideways without
    an edge, and downwards it goes over into the paper below it, whose tile begins at the strip's row PAPER_FROM."""
    rng = np.random.default_rng([vellum.SEED, 8])
    line = wrapped(vellum.torn(rng, PAPER_TILE + PAPER_OVER, 5.0), PAPER_TILE, 0) + EDGE_ABOVE
    burn = 2.0 * wrapped(vellum.fbm(rng, EDGE_HIGH, PAPER_TILE + PAPER_OVER, 40, 22, 4), PAPER_TILE, 1)
    side = 200  # the burning and the shadow look this far past the tile's sides
    line, burn = np.pad(line, side, "wrap"), np.pad(burn, ((0, 0), (side, side)), "wrap")
    down = np.arange(EDGE_HIGH, dtype=np.float32)[:, None]
    sheet = np.clip(down - line + 0.5, 0, 1)
    colour = np.pad(np.roll(tile, PAPER_FROM, 0)[:EDGE_HIGH], ((0, 0), (side, side), (0, 0)), "wrap") * vellum.wear(sheet, burn)
    shadow = cv2.GaussianBlur(sheet, (0, 0), 14) * 0.62
    alpha = sheet + (1 - sheet) * shadow
    colour = colour * (sheet / np.maximum(alpha, 1e-6))[..., None]
    alpha = alpha * np.clip((EDGE_HIGH - down) / (EDGE_HIGH * 0.4), 0, 1)
    whole = np.dstack([colour[..., ::-1], alpha])[:, side:-side]
    return Image.fromarray((np.clip(whole, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def main():
    top = shot("top-ny").crop((0, 3, 2560, 1077))
    if not np.asarray(top)[:, -200:].any():
        sys.exit("top-ny.png is not 2560 wide: take it with --resolution 2560x1080 (see the head of this file).")
    save(top, "harbor.webp")
    name = title()
    save(name.resize((1200, round(1200 * name.height / name.width)), Image.LANCZOS), "title.webp", 88)

    # The two looks of the same screens.
    for scene in ("town", "harbor", "chart"):
        for look in ("classic", "ny"):
            save(shot(f"{scene}-{look}").crop(MIDDLE_4_3).resize((1280, 960), Image.LANCZOS), f"{scene}-{look}.webp", 80)
    save(shot("kontor-ny").crop(MIDDLE_4_3).resize((1280, 960), Image.LANCZOS), "kontor.webp", 80)

    # The first chart with the whole table, and the others to be laid on it.
    save(shot("table1-ny"), "table.webp", 80)
    for i in range(1, CHARTS + 1):
        save(shot(f"table{i}-ny").crop(CHART).resize((1200, 900), Image.LANCZOS), f"chart{i}.webp", 78)

    for i in range(1, 8):
        save(Image.open(RANKS / f"rank{i}/000.png").convert("RGB").resize((960, 720), Image.LANCZOS), f"rank{i}.webp", 80)

    for i in range(3):
        # As the boards' planks, 256 x 32 units.
        board = vellum.u8(vellum.plank(np.random.default_rng([vellum.SEED, i]), 256, 32))
        save(Image.fromarray(board[..., [2, 1, 0, 3]]), f"plank{i + 1}.webp", 84)
    save(Image.open(ROOT / "assets/ui/ny/x4/wheel.png").convert("RGBA").crop((0, 0, 216, 216)), "wheel.webp", 88)

    tile = paper()
    save(Image.fromarray((tile[..., ::-1] * 255 + 0.5).astype(np.uint8)), "paper.webp", 60)
    save(edge(tile), "edge.webp", 80)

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
