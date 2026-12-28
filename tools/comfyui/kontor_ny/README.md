# The kontor and transfer in Grafikk: ny

The kontor's and the transfer's own pictures drawn again for "Grafikk: ny" (2026-12-11), in Blender and
OpenCV with no new Tripo model. Every sheet keeps its original's layout, frame order and rows at four
times its pixels and lies in its folder's `ny/x4/`, where `Style.art` draws it in the original's place
at the original's size. What goes on beside the boards in a wide window (issue #92, 2026-12-27) is
`Market._wing_paths` through `SideWings`. The summary is in `tools/comfyui/README.md`, "The
kontor and transfer".

| Made | Original | From |
|---|---|---|
| `tops/kontor.jpg` → `assets/dialogs/ny/x4/kontor.jpg` | the painted harbor of `assets/dialogs/kontor.png` | `top_render.py`, then `ui/dialogs_ny.py` |
| `tops/tback01..03.jpg` → `assets/transfer/ny/x4/tback01..03.jpg` | the painted seas of `assets/transfer/tback01..03.png` | `top_render.py`, then `ui/dialogs_ny.py` |
| `assets/dialogs/ny/wide/kontor_left.jpg`, `_right.jpg`; `assets/transfer/ny/wide/tback01..03_left.jpg`, `_right.jpg` | none: the original has no wide window | the same renders' sides, `wings.py` |
| `assets/transfer/ny/x4/tships.png`, `tships_lit.png` | TSHIPS, 12 of 50 x 40 | `kontor_render.py` (the `ship_*`, `wreck_*` masters), `kontor_sheets.py` |
| `assets/kontor/ny/x4/tcomms.png`, `tcomms_lit.png` | TCOMMS, 5 of 24 x 24 | `kontor_render.py` (`t_*`), `kontor_sheets.py` |
| `assets/harbor/ny/x4/hcomms.png`, `hcomms_lit.png` | HCOMMS, 5 of 24 x 24 | `kontor_render.py` (`h_*`), `kontor_sheets.py` |
| `assets/harbor/ny/x4/fort1_damage.png` .. `fort7_damage.png` | HFORT1-7 chunk 0, 6 of 101 x 67 | `fort_render.py`, `kontor_sheets.py` |

## Files

- `top_render.py` (Blender): the pictures behind the boards, written to `tops/` at 3414 x 960, the
  board's 1280 x 960 in the middle and 32:9 in all (kept in git: `dialogs_ny.py` reads the middle through
  `backdrop` in `dialogs_ny.json`, `wings.py` the sides).
  - The kontor's coast is `COAST`, traced by hand from the original picture in its pixels (a colour
    mask missed the dark shallows). The land above it is low-poly ground (Delaunay, the coast among its
    edges) in the harbor picture's grass, with a beach `BEACH` pixels wide, brown and wet at the water
    as the original's (a pale one took the orange labels that lie on it), and conifers where the
    original's forest stands (`forest`, thinned by `clearing`), none on the fort's place (`FORT`). The
    camera is orthographic, looking down by `ELEV` (52); the ground is laid out stretched along the
    line of sight by 1 / sin(ELEV), so every point at sea level shows at its pixel of the original.
  - The transfer's seas: rows of points outward from a perspective camera (9 up, 42 degrees down, no
    horizon), the spacing growing with distance, lifted at random and by a swell; `WEATHER` has each
    one's colour, waves, white caps (a fleck in a crest's highest corner), sky and sun. The sun is out
    to the left so the sea does not mirror it into a white glare.
- `wings.py`: cuts the sides after `dialogs_ny.py` has laid the boards, and carries the paper's shadow
  at the board's edge out over the first pixels, so no line shows at the join.
- `build_kontor.py`: the buttons' subjects built in code in the original's pixels (the sinking ship, the
  stacks of gold, the low fort with its two towers, the torch, the hammer and saw, the mortar and trowel), added to the command icons'
  builders, of which `build_front.py` has the ships of the buttons and their arrows.
- `icons.json`: the masters, each a list of parts as in `icons/commands/icons.json` (a Tripo hull,
  `icons/things/cannon.glb`, or a builder), with its view; a part's `layer` as there.
- `kontor_render.py` (Blender): renders `icons.json` into `render/` with
  `tools/comfyui/icons/commands/icon_render.py`, the battle boards' builders (`ship_model`, `wreck`)
  and `build_kontor.py` added to its `build`.
- `fort_render.py` (Blender): the seven forts at six damages, `tools/comfyui/map_markers/town_models.py`'s
  Tripo models (2026-12-24; the battle's code-built ones before) on `kit.Sheet`, into `render/fort/`.
- `kontor_sheets.py`: lays the sheets from the masters (the ships with `battle/boards/battle_sheets.py`'s
  fit, foam at the hull (`foamed`) and no line round them, the buttons with
  `icons/commands/make_sheets.py`'s fit and outline, the forts with a thinner dark line over their own
  shadow) and writes `.shots/kontor_ny/icons_compare.png`.

`render/` is regenerable and ignored.

## Commands

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"

    $BLENDER -b -P tools/comfyui/kontor_ny/top_render.py -- [kontor] [tback01] [tback02] [tback03] [samples=64]
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR kontor tback01 tback02 tback03
    $PY tools/comfyui/kontor_ny/wings.py [kontor] [tback01] [tback02] [tback03]
    $PY tools/comfyui/kontor_ny/kontor_sheets.py [render [ID ...]] [fort]

`KIT_DIR` is `tools/comfyui/ui/board_kit.py`'s output. `render` renders the icon masters first (about
20 s), `fort` the forts (about 6 minutes at 48 samples); without either the sheets are laid from the
renders on disk. Run one Blender at a time.

In the game: `Godot --headless --path . --import`, then
`Godot --path . --resolution 1280x960 -s .shots/check_kontor_ny.gd` and
`$PY .shots/kontor_ny_sheet.py` (`.shots/kontor_ny/<name>-pair.png`, classic | ny, and `sheet.png`).
