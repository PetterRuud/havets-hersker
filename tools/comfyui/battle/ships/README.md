# The battle's ships, effects, fort and sea life

The battle's sprite sheets for "Grafikk: ny" (issue #13), rendered on 2026-12-29 in the look of the harbor and the seas
(`tools/blender/harbor_view.py`, `../seas/`) and after the originals' own frames, in place of the low-poly ones of
2026-12-11 (in git at `e04c0e6f`). Each is written to `assets/battle/ny/x4/` in the original's frame grid and order, its
subject where the original's is in every frame, transparent. `Style.art` draws a redrawn sheet in the original's place at
its size whatever its scale, so `sea_battle.gd` needed no change.

Everything is built in code: no Tripo model and no credits.

| Sheets | Script | Frames | Kept as |
| --- | --- | --- | --- |
| `ships_0`..`4` (albums 5 to 9 draw them too, `Style.NY_SAME`) | `ships_view.py` | 24 headings x 5 hulls of 79 x 79 | WebP, 3x |
| `sink_0`..`3`, `wreck_0`..`2` | `sink_view.py` | 10 of 79 x 79, 5 of 73 x 38 | WebP, 3x |
| `fort` | `fort_view.py` | 6 damages x 8 sizes of 92 x 67 | WebP, 4x |
| `fun_0`..`10` but 5 | `life_view.py` | `sea_battle.gd` `SEA_LIFE_ART`, `KRAKEN` | PNG, 4x |
| `splash`, `blast`, `ram`, `puff`, `ball`, `smoke_0`..`5`, `white_flag`, `fun_5` | `effects.py` (no Blender) | as the originals | PNG, 4x |

A render comes as two pictures, the objects and the shadow they cast on the water alone; `sheets.py` lays the shadow under
as see-through dark blue, faded towards the frame's edge. Nothing has an outline (the owner's choice of 2026-12-28).

## What was measured

- **The ships' camera** stands 55 degrees up and 23 of the ship's units from it, a hull being about ten long: the
  original's is a perspective, its masts lean out of the picture's middle. The sun is 45 degrees to the right behind and 63
  up. The five colour sheets differ in the sails only, so what is hull and what is sail is known for every pixel; hull,
  masts, yards and sails (`HULLS`) were fitted to both over all 24 headings. The yards are braced 20 degrees round with
  their port ends forward. The hulls are `tools/blender/sail_ships.py`'s (`loft`).
- **The sinking films** (BANIMX 8, 9, 11, 12) are the frigate bare of sails, in the original's four headings and at its
  depth and heel in every frame; the wrecks (BWRACK) are pieces broken off the brig.
- **The fort** (BFORTX) is seen from 45 degrees up with the light from the left: the wall towards the lower left is lit, the
  one towards the lower right dark. Every tower, wall, roof and breach is a pixel of the original's frame at a height over
  the ground, and each breach comes in the frame where the original first shows it. Rows 0 and 1 are a palisade round a
  timber hall, 2 to 5 the grey castle as it grows, 6 the great pale one with its gilt tower tops, 7 the town without a fort.
- **The sea life** (BFUN) has the ships' camera, light and water. Paths, sizes and bends are read off the frames: 0/1 the
  dolphin's leap, 2/3 the shark's ring, 4 the kraken and the ship (the frigate, broken in two, the arm round her mainmast),
  5 the rings on the water, 6 the kraken alone, 7/8 the whale, 9/10 the five fish. The odd film of a pair is the even
  one's way mirrored and rendered by itself, so the light stays where it is.
- **The effects** are heaps of lit puffs, drops drawn as the streak they leave, and fire by its heat, at the places and in
  the frames of the original's jets, flames and splinters.

## Commands

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    OUT=tools/comfyui/battle/ships/out/ships

    $BLENDER -b -P tools/comfyui/battle/ships/ships_view.py -- $OUT [hulls=frigate] [colours=red] [heads=0,3] [samples=64]
    $BLENDER -b -P tools/comfyui/battle/ships/sink_view.py -- $OUT [subjects=sink,wreck] [films=0] [frames=0]
    $BLENDER -b -P tools/comfyui/battle/ships/fort_view.py -- $OUT [rows=2] [cols=0,3] samples=128
    $BLENDER -b -P tools/comfyui/battle/ships/life_view.py -- $OUT [films=7,8] [frames=0]
    $PY tools/comfyui/battle/ships/effects.py [NAME ...]
    $PY tools/comfyui/battle/ships/sheets.py ships sink fort life compare

Run one Blender at a time. A new WebP is imported lossy at 0.9 (`compress/mode=1`, `compress/lossy_quality=0.9` in its
`.import`), as the other rendered pictures. `sheets.py compare` writes original | new for each sheet to
`.shots/battle_ny/ships/`. In the game: `.shots/check_battle_ships_ny.gd` (after `Godot --headless --path . --import`, run
through `tools/godot_quiet.py`) stages the fleet, the action, the fort and the kraken as `game-*-ny.png` there.

`out/` is regenerable and ignored. `kit.py` and `render_fort.py` with its `fit.json` and `fort_fit.json` are left of
the low-poly makers of 2026-12-11. The battle no longer uses them; the kontor (`kontor_ny/`), the boards' drawings (`boards_art/`),
the chart's border (`chart_sides/`) and the program's icon (`tools/blender/icon.py`) borrow from them.
