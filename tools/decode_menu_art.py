#!/usr/bin/env python3
"""Decode the start menu's pictures into assets/menu/.

- back.png: DBACK1.PIC, the start menu (FUN_0001a110).
- board.png: DPANEL chunk 0, 477 x 363, the new game board (FUN_0001d480), in that palette.
- disk.png: DPANEL chunk 1, 324 x 252, the load and save board (FUN_00018070).

Needs Pillow.
"""

import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from decode_albums import parse_album, read_palette  # noqa: E402
from decode_pic import decode_pic  # noqa: E402

PICTURES = ROOT / "oldgame-no" / "MERGED" / "PICTURES"
OUT = ROOT / "assets" / "menu"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    width, height, pixels, palette = decode_pic((PICTURES / "DBACK1.PIC").read_bytes())
    picture = Image.frombytes("P", (width, height), pixels)
    picture.putpalette([value for color in palette for value in color])
    picture.save(OUT / "back.png", optimize=True)
    # DBACK2.PIC, the same with the scroll, once there is a game (0xe0266, byte 0x1a74c1).
    width, height, pixels, second = decode_pic((PICTURES / "DBACK2.PIC").read_bytes())
    picture = Image.frombytes("P", (width, height), pixels)
    picture.putpalette([value for color in second for value in color])
    picture.save(OUT / "back2.png", optimize=True)
    width, height, pixels, hall = decode_pic((PICTURES / "LBACK1.PIC").read_bytes())
    picture = Image.frombytes("P", (width, height), pixels)
    picture.putpalette([value for color in hall for value in color])
    picture.save(OUT / "hall.png", optimize=True)
    # INFOVIEW.ALB chunks 2 and 3, the book's scrollbar and slider.
    book = decode_pic((PICTURES / "INFOVIEW.PIC").read_bytes())[3]
    album = parse_album(PICTURES / "INFOVIEW.ALB")[0]
    for chunk, name in [(album[1], "quill.png"), (album[2], "scrollbar.png"), (album[3], "slider.png"), (album[4], "rose.png")]:
        piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else book[b] + (255,) for b in chunk["pixels"][:chunk["frame"]]])
        piece.save(ROOT / "assets" / "info" / name, optimize=True)
    book_slider(book)
    # INFOVIEW chunk 0, the seven topic pictures. Index 0 is clear: the paper shows through it.
    topics = album[0]
    sheet = Image.new("RGBA", (topics["width"] * topics["count"], topics["height"]))
    for frame in range(topics["count"]):
        pixels = topics["pixels"][frame * topics["frame"]:(frame + 1) * topics["frame"]]
        piece = Image.new("RGBA", (topics["width"], topics["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else book[b] + (255,) for b in pixels])
        sheet.paste(piece, (frame * topics["width"], 0))
    sheet.save(ROOT / "assets" / "info" / "topics.png", optimize=True)
    # PPANEL chunk 5, the Flottentafel on the chart (FUN_000a55b0).
    fleet = parse_album(PICTURES / "PPANEL.ALB")[0][5]
    chart = read_palette(PICTURES / "PALETTE.PAL")
    piece = Image.new("RGBA", (fleet["width"], fleet["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in fleet["pixels"][:fleet["frame"]]])
    piece.save(ROOT / "assets" / "map" / "fleet_panel.png", optimize=True)
    # PPANEL chunk 1, the board with a plank for tick and cross, a treaty offered (FUN_000bc730).
    offer = parse_album(PICTURES / "PPANEL.ALB")[0][1]
    piece = Image.new("RGBA", (offer["width"], offer["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in offer["pixels"][:offer["frame"]]])
    piece.save(ROOT / "assets" / "map" / "treaty_offer.png", optimize=True)
    # PPANEL chunk 7, the short board over a harbor or fleet in the route input (FUN_0009ea70).
    short = parse_album(PICTURES / "PPANEL.ALB")[0][7]
    piece = Image.new("RGBA", (short["width"], short["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in short["pixels"][:short["frame"]]])
    piece.save(ROOT / "assets" / "map" / "harbor_panel.png", optimize=True)
    # PSECT chunk 0, the harbor card, and PHEAD, the game bar's picture. Index 0 is clear.
    for path, chunk in [
        (ROOT / "assets" / "map" / "harbor_card.png", parse_album(PICTURES / "PSECT.ALB")[0][0]),
        (ROOT / "assets" / "ui" / "phead.png", parse_album(PICTURES / "PHEAD.ALB")[0][0]),
    ]:
        piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in chunk["pixels"][:chunk["frame"]]])
        piece.save(path, optimize=True)
    # HPANEL chunk 1, the purchase scroll, and GICONS chunks 5 and 6, its anchors, plain and lit.
    scroll = parse_album(PICTURES / "HPANEL.ALB")[0][1]
    piece = Image.new("RGBA", (scroll["width"], scroll["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in scroll["pixels"][:scroll["frame"]]])
    piece.save(ROOT / "assets" / "dialogs" / "buy_ship.png", optimize=True)
    gicons = parse_album(PICTURES / "GICONS.ALB")[0]
    bullets = Image.new("RGBA", (32, 32))
    for row, chunk in enumerate(gicons[5:7]):
        for frame in range(chunk["count"]):
            piece = Image.new("RGBA", (16, 16))
            piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in chunk["pixels"][frame * chunk["frame"]:(frame + 1) * chunk["frame"]]])
            bullets.paste(piece, (frame * 16, row * 16))
    bullets.save(ROOT / "assets" / "ui" / "bullets.png", optimize=True)
    # HYARDA..C, three frames: at work, idle, and the bare beach of a port with no yard.
    for letter in "abc":
        album = parse_album(PICTURES / f"HYARD{letter.upper()}.ALB")[0][0]
        beach = decode_pic((PICTURES / f"HBACK1{letter.upper()}.PIC").read_bytes())[3]
        for frame, name in enumerate(["", "_idle", "_bare"]):
            pixels = album["pixels"][frame * album["frame"]:(frame + 1) * album["frame"]]
            piece = Image.new("RGBA", (album["width"], album["height"]))
            piece.putdata([(0, 0, 0, 0) if b == 0 else beach[b] + (255,) for b in pixels])
            piece.save(ROOT / "assets" / "harbor" / f"yard_{letter}{name}.png", optimize=True)
    # GSHIPS chunks 2 and 3, the chosen fleet's ships in the harbor, plain and lit, 44 x 77.
    fleet_ships = parse_album(PICTURES / "GSHIPS.ALB")[0]
    harbor_colors = decode_pic((PICTURES / "HBACK1A.PIC").read_bytes())[3]
    for chunk, name in [(2, "fleet_ships"), (3, "fleet_ships_lit")]:
        album = fleet_ships[chunk]
        sheet = Image.new("RGBA", (album["width"] * album["count"], album["height"]))
        for frame in range(album["count"]):
            piece = Image.new("RGBA", (album["width"], album["height"]))
            piece.putdata([(0, 0, 0, 0) if b == 0 else harbor_colors[b] + (255,) for b in album["pixels"][frame * album["frame"]:(frame + 1) * album["frame"]]])
            sheet.paste(piece, (frame * album["width"], 0))
        sheet.save(ROOT / "assets" / "harbor" / f"{name}.png", optimize=True)
    # GPANEL chunk 1, the plain parchment of the warning box (FUN_000bbef0).
    parchment = parse_album(PICTURES / "GPANEL.ALB")[0][1]
    warning_colors = decode_pic((PICTURES / "HBACK1A.PIC").read_bytes())[3]
    piece = Image.new("RGBA", (parchment["width"], parchment["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else warning_colors[b] + (255,) for b in parchment["pixels"][:parchment["width"] * parchment["height"]]])
    piece.save(ROOT / "assets" / "dialogs" / "warning.png", optimize=True)
    # GPANELFH, the board of the first help (FUN_000231e0).
    help_board = parse_album(PICTURES / "GPANELFH.ALB")[0][0]
    piece = Image.new("RGBA", (help_board["width"], help_board["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in help_board["pixels"][:help_board["frame"]]])
    piece.save(ROOT / "assets" / "ui" / "first_help.png", optimize=True)
    # HKONTOR chunk 1, the arsenal over the fleet board (FUN_000b8f30).
    arsenal = parse_album(PICTURES / "HKONTOR.ALB")[0][1]
    harbor_colors = decode_pic((PICTURES / "HBACK1A.PIC").read_bytes())[3]
    piece = Image.new("RGBA", (arsenal["width"], arsenal["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else harbor_colors[b] + (255,) for b in arsenal["pixels"][:arsenal["frame"]]])
    piece.save(ROOT / "assets" / "harbor" / "arsenal.png", optimize=True)
    # HPANEL chunk 0, the fleet and ship board (FUN_000476b0). Index 0 is clear.
    board = parse_album(PICTURES / "HPANEL.ALB")[0][0]
    harbor = decode_pic((PICTURES / "HBACK1A.PIC").read_bytes())[3]
    piece = Image.new("RGBA", (board["width"], board["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else harbor[b] + (255,) for b in board["pixels"][:board["frame"]]])
    piece.save(ROOT / "assets" / "harbor" / "fleet_board.png", optimize=True)
    # The round screen's sky and rigging (PLAYER_CHANGE_SCREEN, FUN_00096e10).
    width, height, pixels, sky = decode_pic((PICTURES / "SBACK.PIC").read_bytes())
    picture = Image.frombytes("P", (width, height), pixels)
    picture.putpalette([value for color in sky for value in color])
    picture.save(ROOT / "assets" / "map" / "round_back.png", optimize=True)
    # The mission board: GMPANEL's two chunks, and GMPICS with each frame's own palette.
    for chunk, name in zip(parse_album(PICTURES / "GMPANEL.ALB")[0], ["mission_panel_split", "mission_panel"]):
        piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in chunk["pixels"][:chunk["frame"]]])
        piece.save(ROOT / "assets" / "map" / f"{name}.png", optimize=True)
    pics = parse_album(PICTURES / "GMPICS.ALB")[0][0]
    # Seven across: the upscaled sheet must stay within the GPU's 16384 pixels.
    sheet = Image.new("RGB", (pics["width"] * 7, pics["height"] * ((pics["count"] + 6) // 7)))
    for frame in range(pics["count"]):
        own = read_palette(PICTURES / f"GMPIC{frame}.PAL")
        piece = Image.new("RGB", (pics["width"], pics["height"]))
        piece.putdata([own[b] for b in pics["pixels"][frame * pics["frame"]:(frame + 1) * pics["frame"]]])
        sheet.paste(piece, (frame % 7 * pics["width"], frame // 7 * pics["height"]))
    sheet.save(ROOT / "assets" / "map" / "mission_pictures.png", optimize=True)
    # GICONS chunk 0, the armory's items (FUN_00075910).
    icons = parse_album(PICTURES / "GICONS.ALB")[0][0]
    sheet = Image.new("RGBA", (icons["width"] * icons["count"], icons["height"]))
    for frame in range(icons["count"]):
        piece = Image.new("RGBA", (icons["width"], icons["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in icons["pixels"][frame * icons["frame"]:(frame + 1) * icons["frame"]]])
        sheet.paste(piece, (frame * icons["width"], 0))
    sheet.save(ROOT / "assets" / "ui" / "gicons.png", optimize=True)
    # FPANEL, the month's statement (FUN_00014f00).
    panel = parse_album(PICTURES / "FPANEL.ALB")[0][0]
    piece = Image.new("RGBA", (panel["width"], panel["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in panel["pixels"][:panel["frame"]]])
    piece.save(ROOT / "assets" / "map" / "finance_panel.png", optimize=True)
    # GSECT frame 1, the hold without arrows, on the chart's fleet panel (FUN_0009ea70).
    hold = parse_album(PICTURES / "GSECT.ALB")[0][0]
    piece = Image.new("RGBA", (hold["width"], hold["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in hold["pixels"][hold["frame"]:2 * hold["frame"]]])
    piece.save(ROOT / "assets" / "map" / "fleet_hold.png", optimize=True)
    # GSECT frame 0, the hold with its shelves and arrows, for an own fleet (real game, 1.3).
    piece = Image.new("RGBA", (hold["width"], hold["height"]))
    piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in hold["pixels"][:hold["frame"]]])
    piece.save(ROOT / "assets" / "map" / "fleet_hold_own.png", optimize=True)
    # PICONS chunk 4, the route's dot in eight places by heading (FUN_000846e0).
    dots = parse_album(PICTURES / "PICONS.ALB")[0][4]
    sheet4 = Image.new("RGBA", (dots["width"] * dots["count"], dots["height"]))
    for frame in range(dots["count"]):
        part = Image.new("RGBA", (dots["width"], dots["height"]))
        size = dots["width"] * dots["height"]
        part.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in dots["pixels"][frame * size:(frame + 1) * size]])
        sheet4.paste(part, (frame * dots["width"], 0))
    sheet4.save(ROOT / "assets" / "map" / "route_dots.png", optimize=True)
    # PICONS chunks 2 and 3, the treaty symbols, and PCOMMS, which 1.3 redrew.
    for chunk, name in [(2, "treaty/icons"), (3, "treaty/icons_lit")]:
        icons3 = parse_album(PICTURES / "PICONS.ALB")[0][chunk]
        sheet3 = Image.new("RGBA", (icons3["width"] * icons3["count"], icons3["height"]))
        for frame in range(icons3["count"]):
            part = Image.new("RGBA", (icons3["width"], icons3["height"]))
            part.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in icons3["pixels"][frame * icons3["frame"]:(frame + 1) * icons3["frame"]]])
            sheet3.paste(part, (frame * icons3["width"], 0))
        sheet3.save(ROOT / "assets" / f"{name}.png", optimize=True)
    for chunk, name in [(0, "pcomms"), (1, "pcomms_lit")]:
        commands = parse_album(PICTURES / "PCOMMS.ALB")[0][chunk]
        sheet4 = Image.new("RGBA", (commands["width"] * 12, commands["height"] * 2))
        for frame in range(commands["count"]):
            part = Image.new("RGBA", (commands["width"], commands["height"]))
            part.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in commands["pixels"][frame * commands["frame"]:(frame + 1) * commands["frame"]]])
            sheet4.paste(part, ((frame % 12) * commands["width"], (frame // 12) * commands["height"]))
        sheet4.save(ROOT / "assets" / "ui" / f"{name}.png", optimize=True)
    # The news boards (NewsBox): PPANEL chunks 0, 8 and 2.
    for index, name in [(0, "news_board"), (8, "news_note"), (2, "treaty_note"), (10, "object_panel"), (9, "options_panel")]:
        board = parse_album(PICTURES / "PPANEL.ALB")[0][index]
        piece = Image.new("RGBA", (board["width"], board["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in board["pixels"][:board["frame"]]])
        piece.save(ROOT / "assets" / "map" / f"{name}.png", optimize=True)
    # The fleet view (FUN_000a3a90): PPANS by weather with PPANSA..C.PAL, PSHIPS chunk 2 and
    # PROSE, on the chart palette.
    pans = parse_album(PICTURES / "PPANS.ALB")[0]
    sheet = Image.new("RGB", (pans[0]["width"], pans[0]["height"] * 3))
    for row, letter in enumerate("ABC"):
        colors = read_palette(PICTURES / f"PPANS{letter}.PAL")
        piece = Image.new("RGB", (pans[row]["width"], pans[row]["height"]))
        piece.putdata([colors[b] for b in pans[row]["pixels"][:pans[row]["frame"]]])
        sheet.paste(piece, (0, row * pans[0]["height"]))
    sheet.save(ROOT / "assets" / "map" / "pans.png", optimize=True)
    # PSHIPS chunks 0 and 1, 21 x 13: the second fleet in the distance (0xa4616).
    for album, index, name in [("PSHIPS", 0, "view_far_ships"), ("PSHIPS", 2, "view_ships"), ("PSHIPS", 3, "view_ships_lit"), ("PROSE", 0, "view_rose")]:
        chunk = parse_album(PICTURES / f"{album}.ALB")[0][index]
        size = chunk["width"] * chunk["height"]
        strip = Image.new("RGBA", (chunk["width"] * chunk["count"], chunk["height"]))
        for frame in range(chunk["count"]):
            piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
            piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in chunk["pixels"][frame * size:(frame + 1) * size]])
            strip.paste(piece, (frame * chunk["width"], 0))
        strip.save(ROOT / "assets" / "map" / f"{name}.png", optimize=True)
    # GANIM chunks 1 and 0, the storm's lightning: the lookout's three small bolts (1.3 0xf5b81)
    # and the stormy harbor's three large ones (0xc7020). Each chunk has eleven frames, of which
    # the first four hold the bolt and the rest are empty, so only those four are kept.
    ganim = parse_album(ROOT / "oldgame-no" / "MERGED" / "ANIM" / "GANIM.ALB")[0]
    stormy = decode_pic((PICTURES / "HBACK1B.PIC").read_bytes())[3]
    for index, colors, path in [(1, chart, ROOT / "assets" / "map" / "view_bolts.png"), (0, stormy, ROOT / "assets" / "harbor" / "bolts.png")]:
        chunk = ganim[index]
        size = chunk["width"] * chunk["height"]
        bolts = Image.new("RGBA", (chunk["width"] * 4, chunk["height"]))
        for frame in range(4):
            piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
            piece.putdata([(0, 0, 0, 0) if b == 0 else colors[b] + (255,) for b in chunk["pixels"][frame * size:(frame + 1) * size]])
            bolts.paste(piece, (frame * chunk["width"], 0))
        bolts.save(path, optimize=True)
    # GFLAGS chunk 3, the large flags lit, for the kontor (FUN_000b83c0).
    lit = parse_album(PICTURES / "GFLAGS.ALB")[0][3]
    kontor = decode_pic((PICTURES / "KONTOR.PIC").read_bytes())[3]
    size = lit["width"] * lit["height"]
    flags = Image.new("RGBA", (lit["width"] * lit["count"], lit["height"]))
    for frame in range(lit["count"]):
        piece = Image.new("RGBA", (lit["width"], lit["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else kontor[b] + (255,) for b in lit["pixels"][frame * size:(frame + 1) * size]])
        flags.paste(piece, (frame * lit["width"], 0))
    flags.save(ROOT / "assets" / "ui" / "flags_lit.png", optimize=True)
    # XFLAGS2 and XFLAGS1, the same four chunks, for the other maps (1.3's MAP.INI).
    sheets = []
    for album, end in [("XFLAGS2", "_x"), ("XFLAGS1", "_n")]:
        other = parse_album(PICTURES / f"{album}.ALB")[0]
        sheets += [(other[0], f"flags{end}", 19, chart), (other[1], f"flags_small{end}", 12, chart), (other[3], f"flags_lit{end}", 19, kontor)]
    for chunk, name, across, colors in sheets:
        size = chunk["width"] * chunk["height"]
        rows = (chunk["count"] + across - 1) // across
        sheet = Image.new("RGBA", (across * chunk["width"], rows * chunk["height"]))
        for frame in range(chunk["count"]):
            piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
            piece.putdata([(0, 0, 0, 0) if b == 0 else colors[b] + (255,) for b in chunk["pixels"][frame * size:(frame + 1) * size]])
            sheet.paste(piece, ((frame % across) * chunk["width"], (frame // across) * chunk["height"]))
        sheet.save(ROOT / "assets" / "ui" / f"{name}.png", optimize=True)
    # GTITLE, the 621 x 74 title scroll of the harbor, town and kontor.
    title = parse_album(PICTURES / "GTITLE.ALB")[0][0]
    scroll = Image.new("RGBA", (title["width"], title["height"]))
    scroll.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in title["pixels"][:title["width"] * title["height"]]])
    scroll.save(ROOT / "assets" / "ui" / "gtitle.png", optimize=True)
    # XGOODS1, the eleventh map's goods, laid out as goods.png: both chunks in one run of 10 across.
    own = parse_album(PICTURES / "XGOODS1.ALB")[0]
    goods = Image.new("RGBA", (240, 96))
    cell = 0
    for chunk in own:
        size = chunk["width"] * chunk["height"]
        for frame in range(chunk["count"]):
            piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
            piece.putdata([(0, 0, 0, 0) if b == 0 else chart[b] + (255,) for b in chunk["pixels"][frame * size:(frame + 1) * size]])
            goods.paste(piece, ((cell % 10) * 24, (cell // 10) * 24))
            cell += 1
    goods.save(ROOT / "assets" / "ui" / "goods_x.png", optimize=True)
    panel = parse_album(PICTURES / "DPANEL.ALB")[0]
    # GCOMMS chunk 5 frames 12 and 13, the sound board's arrows (FUN_0001f6c0).
    comms = parse_album(PICTURES / "GCOMMS.ALB")[0][5]
    size = comms["width"] * comms["height"]
    arrows = Image.new("RGBA", (comms["width"] * 2, comms["height"]))
    for place, frame in enumerate([12, 13]):
        piece = Image.new("RGBA", (comms["width"], comms["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else palette[b] + (255,) for b in comms["pixels"][frame * size:(frame + 1) * size]])
        arrows.paste(piece, (place * comms["width"], 0))
    arrows.save(OUT / "sound_arrows.png", optimize=True)
    for chunk, name in [(panel[0], "board.png"), (panel[1], "disk.png"), (panel[2], "sound.png")]:
        board = Image.new("RGBA", (chunk["width"], chunk["height"]))
        board.putdata([(0, 0, 0, 0) if b == 0 else palette[b] + (255,) for b in chunk["pixels"][:chunk["frame"]]])
        board.save(OUT / name, optimize=True)
    print(f"menu art -> {OUT.relative_to(ROOT)}")


def book_slider(book):
    """GCOMMS chunk 2, the list scrollbar's 48 x 24 slider, plain and lit (FUN_00055b60)."""
    chunk = parse_album(PICTURES / "GCOMMS.ALB")[0][2]
    size = chunk["width"] * chunk["height"]
    sheet = Image.new("RGBA", (chunk["width"] * chunk["count"], chunk["height"]))
    for frame in range(chunk["count"]):
        piece = Image.new("RGBA", (chunk["width"], chunk["height"]))
        piece.putdata([(0, 0, 0, 0) if b == 0 else book[b] + (255,) for b in chunk["pixels"][frame * size:(frame + 1) * size]])
        sheet.paste(piece, (frame * chunk["width"], 0))
    sheet.save(ROOT / "assets" / "info" / "list_slider.png", optimize=True)


if __name__ == "__main__":
    main()
