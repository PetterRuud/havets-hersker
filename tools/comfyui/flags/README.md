# The flags

The nations' flags for Grafikk: ny as low-poly cloth renders, in Blender and Python only (no Tripo).
Ten sheets in `assets/ui/ny/x4/`, each in its original's layout at four times its size:

- `flags.png`, `flags_lit.png`, `flags_n.png`, `flags_lit_n.png`, `flags_x.png`, `flags_lit_x.png`:
  19 frames of 48 x 32 in a row (GFLAGS chunks 0 and 3; `_n` the Baltic set, `_x` XFLAGS2).
- `flags_small.png`, `flags_small_lit.png`, `flags_small_n.png`, `flags_small_x.png`: 12 x 2 frames of
  20 x 15, the first 19 filled (GFLAGS chunks 1 and 2).

`Style.art` draws them in the originals' place, so no code changed.

## Commands

PYTHON is `~/Developer/ComfyUI/.venv/bin/python`, Blender `/Applications/Blender.app/Contents/MacOS/Blender`.

    PYTHON -I tools/comfyui/flags/make_sheets.py render           # textures, both cloths in Blender, sheets (about 90 s)
    PYTHON -I tools/comfyui/flags/make_sheets.py render castile   # only the flags holding a design again, then the sheets
    PYTHON -I tools/comfyui/flags/make_sheets.py                  # the sheets from the renders there are
    PYTHON -I tools/comfyui/flags/designs.py OUT.png              # every flat design side by side
    Blender -b -P tools/comfyui/flags/flag_render.py -- tools/comfyui/flags/render/large.json  # one cloth again
    Godot --path . --resolution 1280x960 -s .shots/check_flags_ny.gd       # the boards in both looks
    PYTHON -I tools/comfyui/flags/game_sheet.py                   # those shots side by side

Then `Godot --headless --path . --import` for new pictures.

## The files

- `designs.py` draws each design flat, 4:3, at 1200 x 900 (supersampled), every shape in code: no
  pixels of the original and no font glyphs. A name is a nation, `pirates` or `neutral`; `_grey`
  gives the frame of a nation out of play (the colour design's luminance, as the original's grey
  frames are); `pirates+<nation>` puts the master's flag in the pirates' canton, a third of the
  width and height, as frames 11 to 18 have it.
- `flag_render.py` (Blender) builds the cloth from the vertex grid it is given, flat shaded with
  alternating diagonals, and renders each texture on it at 8x with a clear background.
- `make_sheets.py` makes the textures and the cloths, runs Blender once per cloth, then fits each
  render into the box the original frame's picture fills (less the shadow), lays
  a soft shadow under it (no dark line, as the original's have none), lights the lit sheets and writes the sheets and the comparisons in `.shots/flags_ny/`.
- `game_sheet.py` lays `.shots/check_flags_ny.gd`'s shots side by side.

`tex/` and `render/` are regenerable and not kept.
