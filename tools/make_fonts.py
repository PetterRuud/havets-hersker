#!/usr/bin/env python3
"""Draw the game's font faces again at four times the size, into assets_hd/font/.

The original's 13 faces are pictures with their colour baked in, and everything that draws text
relies on that. So these stay pictures: the letters are IM Fell English, the figures EB Garamond,
each face in its original colours and edge. The two signs are drawn here in the original's places: three
stacks of coins for "$", and EB Garamond's no-end sign for "×". GFont reads assets_hd/font/glyphs.json
and the sheets beside it.

    tools/make_fonts.py

Needs assets/fonts/ (OFL fonts), and the original's sheets (assets/ui/font/) to measure.
"""
import json

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from upscale_art import ASSETS, OUT, ROOT, SCALE

FONTS = ROOT / "assets" / "fonts"
LETTERS = FONTS / "IMFeENrm28P.ttf"
FIGURES = FONTS / "EBGaramond.ttf"
HIGH_CODES = "ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜø£Ø×ƒáíóúñÑª"
COLUMNS = 16
# Each face is sized so this reads a little narrower than the original, so nothing overflows.
SAMPLE = "inntekter siden begynnelsen av måneden Hastighet Reparasj. Støtte fra kongen"
FIT = 0.88
# The sizing still reckons the typeface's space this much wider; the drawn space is GFONT's own.
WORD_SPACE = 1.5
# How far, in sheet pixels, the dark edge falls to the lower right, and how much it spreads.
EDGE_DROP = 2
EDGE_SPREAD = 2
# Figures, a little smaller than the letters, to sit level with them.
FIGURE_SIZE = 0.87
FIGURE_WEIGHT = 500
SIGN_WEIGHT = 700
COIN = "$"
NO_END = "×"
# The coins' own golds, whatever the face: a stack's lit side, its middle, its shade, and a coin's top.
COINS = ("ffc228", "ff9900", "c27500", "ffe45c")
# Each stack in the sign's box: its left, right and top edge as a share, its foot, how many coins.
STACKS = ((0.27, 0.66, 0.0, 0.80, 6), (0.56, 1.0, 0.30, 0.95, 4), (0.0, 0.42, 0.52, 1.0, 3))
FIGURE_CODES = "0123456789"

# By the face's own pixels: one flat fill, as the original has, and its dark edge.
FACES = {
    "body": ("ff9900", "483014"),
    "bright": ("ffe214", "483014"),
    "medium": ("ff9900", "3c2c24"),
    "title": ("ff9900", "483014"),
    "f3": ("ffe214", "3c2c24"),
    "f5": ("ffffff", "615d61"),
    "f6": ("b60404", "692024"),
    "f7": ("b60404", "615d61"),
    "f8": ("fa5050", "483014"),
    "f9": ("da2828", "483014"),
    # Dark on the real game: its 1-pixel red core does not read as the fill a thick letter has.
    "f12": ("5e2a1e", "1c1810"),
}


def face(path, size):
    """Pillow's own layout, whose whole-pixel widths the sheets were measured with, never Raqm's."""
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def code_of(spec, index):
    code = spec["first"] + index
    if code >= 0x80:
        if code - 0x80 >= len(HIGH_CODES):
            return None
        return ord(HIGH_CODES[code - 0x80])
    return code


def draw(char, font, fill, edge, cell, base, x):
    """A flat letter on the original's dark edge, thin all round and heavier to the lower right."""
    shape = Image.new("L", cell, 0)
    ImageDraw.Draw(shape).text((x, base), char, font=font, fill=255, anchor="ls")
    shade = Image.new("L", cell, 0)
    ImageDraw.Draw(shade).text((x + EDGE_DROP, base + EDGE_DROP), char, font=font, fill=255, anchor="ls",
                               stroke_width=EDGE_SPREAD)
    glyph = Image.new("RGBA", cell, edge + (0,))
    glyph.putalpha(shade)
    colour = Image.new("RGBA", cell, fill + (255,))
    colour.putalpha(shape)
    glyph.alpha_composite(colour)
    return glyph


def sign_box(spec, code):
    """The pixels the original's sign fills in its own cell."""
    sheet = Image.open(ASSETS / "ui" / "font" / spec["file"]).convert("RGBA")
    index = next(i for i in range(len(spec["advances"])) if code_of(spec, i) == code)
    cell = sheet.crop((index * spec["width"], 0, (index + 1) * spec["width"], spec["height"]))
    return cell.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()


def edged(picture, edge):
    """A drawn sign on its face's dark edge, as draw() puts a letter's."""
    shape = picture.getchannel("A")
    shade = Image.new("L", picture.size, 0)
    shade.paste(shape, (EDGE_DROP, EDGE_DROP))
    shade = shade.filter(ImageFilter.MaxFilter(EDGE_SPREAD * 2 + 1))
    glyph = Image.new("RGBA", picture.size, edge + (0,))
    glyph.putalpha(shade)
    glyph.alpha_composite(picture)
    return glyph


def coins(box, cell, edge, x, y):
    """Three stacks of coins in the original sign's box, whose dark edge is one of its pixels wide."""
    fine = 4
    width, height = [(box[i + 2] - box[i] - 1.5) * SCALE * fine for i in (0, 1)]
    big = Image.new("RGBA", (cell[0] * fine, cell[1] * fine))
    pen = ImageDraw.Draw(big)
    at = ((x + (box[0] + 0.5) * SCALE) * fine, (y + (box[1] + 0.5) * SCALE) * fine)
    light, middle, shade, top = [rgb(c) + (255,) for c in COINS]
    line = max(2, fine)
    for left, right, head, foot, count in STACKS:
        x0, x1 = at[0] + left * width, at[0] + right * width
        rim = (x1 - x0) * 0.17
        y0, y1 = at[1] + head * height + rim, at[1] + foot * height - rim
        # The stack's body, lit from the left, on a line that parts it from the stack behind.
        body = Image.new("L", big.size, 0)
        mask = ImageDraw.Draw(body)
        mask.rectangle((x0, y0, x1, y1), fill=255)
        mask.ellipse((x0, y1 - rim, x1, y1 + rim), fill=255)
        mask.ellipse((x0, y0 - rim, x1, y0 + rim), fill=255)
        big.paste(edge + (255,), (0, 0), body.filter(ImageFilter.MaxFilter(line * 2 + 1)))
        big.paste(middle, (0, 0), body)
        for colour, start, end in ((light, 0.0, 0.32), (shade, 0.72, 1.0)):
            band = Image.new("L", big.size, 0)
            ImageDraw.Draw(band).rectangle((x0 + (x1 - x0) * start, y0 - rim, x0 + (x1 - x0) * end, y1 + rim), fill=255)
            big.paste(colour, (0, 0), ImageChops.multiply(band, body))
        for step in range(1, count):
            level = y0 + (y1 - y0) * step / count
            pen.arc((x0, level - rim, x1, level + rim), 0, 180, fill=shade, width=line)
        pen.ellipse((x0, y0 - rim, x1, y0 + rim), fill=top, outline=shade, width=line // 2)
    return edged(big.resize(cell, Image.LANCZOS), edge)


def no_end(box, cell, edge, fill, x, y):
    """EB Garamond's no-end sign, as wide as the original's and in the middle of its box."""
    room = (box[2] - box[0] - 2) * SCALE
    font = face(str(FIGURES), 400)
    font.set_variation_by_axes([SIGN_WEIGHT])
    wide = font.getbbox("∞", anchor="ls")
    font = face(str(FIGURES), round(400 * room / (wide[2] - wide[0])))
    font.set_variation_by_axes([SIGN_WEIGHT])
    bounds = font.getbbox("∞", anchor="ls")
    middle = (y + (box[1] + box[3] - 1) / 2 * SCALE) - (bounds[1] + bounds[3]) / 2
    left = x + (box[0] + 0.5) * SCALE - bounds[0]
    return draw("∞", font, fill, edge, cell, round(middle), round(left))


def baseline(spec):
    """The row the original's letters stand on, which is not the same distance up in every face."""
    sheet = Image.open(ASSETS / "ui" / "font" / spec["file"]).convert("RGBA")
    index = ord("H") - spec["first"]
    cell = sheet.crop((index * spec["width"], 0, (index + 1) * spec["width"], spec["height"]))
    return cell.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()[3]


def fitted(spec):
    """The size at which SAMPLE is FIT of its width in the original face."""
    width = 0
    for char in SAMPLE:
        index = next(i for i in range(len(spec["advances"])) if code_of(spec, i) == ord(char))
        width += spec["advances"][index] or spec["width"]
    probe = face(str(LETTERS), 1000)
    extra = SAMPLE.count(" ") * probe.getlength(" ") * (WORD_SPACE - 1)
    return width * FIT / ((probe.getlength(SAMPLE) + extra) / 1000 + 0.6 * len(SAMPLE) / spec["height"])


def main():
    metrics = json.loads((ASSETS / "ui" / "font" / "metrics.json").read_text())
    faces = [spec for spec in metrics["faces"] if spec["id"] in FACES]
    target = OUT / "font"
    target.mkdir(parents=True, exist_ok=True)
    table = {}
    for spec in faces:
        px = spec["height"]
        ascent = px - 4
        em = fitted(spec)
        letters = face(str(LETTERS), int(em * SCALE))
        figures = face(str(FIGURES), int(em * FIGURE_SIZE * SCALE))
        figures.set_variation_by_axes([FIGURE_WEIGHT])
        colour, edge = FACES[spec["id"]]
        fill = rgb(colour)
        pad = 2 * SCALE
        cell_w = (int(px * 1.6) + 4) * SCALE
        cell_h = (px + 8) * SCALE
        base = (baseline(spec) + 3) * SCALE
        codes = [c for c in (code_of(spec, i) for i in range(len(spec["advances"]))) if c is not None and c > 32]
        rows = (len(codes) + COLUMNS - 1) // COLUMNS
        sheet = Image.new("RGBA", (cell_w * COLUMNS, cell_h * rows))
        glyphs = {}
        for slot, code in enumerate(codes):
            char = chr(code)
            index = next(i for i in range(len(spec["advances"])) if code_of(spec, i) == code)
            at = (slot % COLUMNS * cell_w, slot // COLUMNS * cell_h)
            if char in (COIN, NO_END):
                box, cell = sign_box(spec, code), (cell_w, cell_h)
                sheet.alpha_composite(coins(box, cell, rgb(edge), pad, 3 * SCALE) if char == COIN
                                      else no_end(box, cell, rgb(edge), fill, pad, 3 * SCALE), at)
                advance = spec["advances"][index] or spec["width"]
                left = (spec["width"] - advance) // 2
                glyphs[str(code)] = [advance, slot, left]
                continue
            font = figures if char in FIGURE_CODES else letters
            advance = font.getlength(char) / SCALE + 0.6
            sheet.alpha_composite(draw(char, font, fill, rgb(edge), (cell_w, cell_h), base, pad), at)
            glyphs[str(code)] = [round(advance, 2), slot, 0]
        # The space is the original's own (glyph 0's advance): beside the real game's screens
        # the words stood closer with the typeface's space (2026-11-09).
        glyphs["32"] = [spec["advances"][0] or spec["width"], -1, 0]
        sheet.save(target / f"{spec['id']}.hdimg", format="WEBP", lossless=True)
        table[spec["id"]] = {"px": px, "ascent": ascent, "cell": [cell_w, cell_h], "pad": pad // SCALE,
                             "top": 3, "columns": COLUMNS, "glyphs": glyphs}
        print(spec["id"], sheet.size, (target / f"{spec['id']}.hdimg").stat().st_size // 1024, "KB")
    (target / "glyphs.json").write_text(json.dumps(table))


if __name__ == "__main__":
    main()
