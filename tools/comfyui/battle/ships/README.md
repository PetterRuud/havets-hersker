# The battle's ships, effects, fort and sea life

Low-poly renders of the battle's sprite sheets for "Grafikk: ny", each written as
`assets/battle/ny/x4/<the original's name>.png` in the original's frame grid and order, its subject
where the original's is in every frame, transparent. `Style.art` draws a redrawn sheet in the
original's place at its size whatever its scale, so `sea_battle.gd` needs no change.

Every sheet is one Blender scene with all its frames side by side under one orthographic camera
(`kit.py`), looking north and down by 52 degrees (fit to the original's hull outlines) with the sun
high behind and to the right; the water is a shadow catcher. A render comes in two halves, the
objects and the shadow they cast, each in four passes by the parity of a frame's column and row so
nothing spills into a neighbour (`kit.Sheet.render_split`); `sheets.py` lays them together, the
shadow as see-through dark blue, with a thin dark line round the solid shapes (not the ships, the sinking
films and the wrecks, which lost it on 2026-12-28).

| Sheets | Script | Frames | Scale |
| --- | --- | --- | --- |
| `ships_0`..`4` (albums 5 to 9 draw them too, `Style.NY_SAME`) | `render_ships.py` | 24 headings x 5 hulls of 79 x 79 | 2x |
| `sink_0`..`3`, `wreck_0`..`2`, `ram`, `splash`, `blast`, `puff`, `ball`, `smoke_0`..`5`, `white_flag` | `render_fx.py` | as the originals | 2x (sink), 4x |
| `fort` | `render_fort.py` | 6 damages x 8 sizes of 92 x 67 | 4x |
| `fun_0`..`10` | `render_life.py` | `sea_battle.gd` `SEA_LIFE_ART`, `KRAKEN` | 4x |

- **Ships.** The harbor's five Tripo hulls (`assets/models/ships/tripo/`), the row by
  `Balance.YARD_HULLS` (brig, corvette, frigate, fluyt, galleon). The album is the nation's sail
  colour: red, blue, yellow, green, black, and albums 5 to 9 the same five again (in the original
  B0..B4 differ from A0..A4 by a few pixels only). Each hull's size and middle come from `fit.json`
  (`fit_ships.py` against the original's outlines); its wood is pulled to the original row's colour
  (`HULL_WOOD`: the corvette pale, the fluyt dark); the square sails are braced so their colour shows
  from the side.
- **Fort.** Built in code: a palisade round a timber blockhouse (rows 0-1), a stone castle growing
  (rows 2-5), a pale fortress with gilt tower tops (row 6), the town without a fort (row 7, the town's
  Tripo houses and church). Seen from 36 degrees (the original's fort shows its walls tall), turned so
  the front wall runs down to the right, and each row scaled and moved so its outline fills the
  original's from the left edge (`fit_fort.py`, `fort_fit.json`). The columns are damage: roofs holed,
  walls breached, towers broken, then roofs burning and burnt out.
- **Sea life.** 0/1 a dolphin leaping, 2/3 a shark's fin circling with its wake, 4 the kraken taking
  a ship (the frigate bare of sails, breaking in two), 5 rings spreading, 6 the kraken's arms, 7/8 a
  whale surfacing, spouting and sounding, 9/10 a school of fish. The paths and sizes were measured
  from the original's frames; each odd sheet is its pair's path mirrored and rendered (not flipped).
  The creatures are Tripo models (`models/`, `models/models.json`): the whale of 2026-12-11, and since
  2026-12-24 the dolphin (bent along its leap), the shark (its fin drawn taller, as the original's), the
  fish and the kraken's head. The kraken's arms change from frame to frame and stay code.
  As the whale sounds it rolls with its back to the viewer, so its flukes show from their flat side as
  the original's do (`WHALE_ROLL`, `WHALE_LEAN`, `WHALE_LONG`; `whale_model` turns the model's bent
  flukes square first). Each fish breaks out and dives in a splash of its own; `SCHOOL` and the path are
  the original's places. Both since 2026-12-24, after the sea life was filmed in running battles
  (`.shots/check_sea_life.gd`: it waits for each creature to surface and keeps every frame shown).

## Commands

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd tools/comfyui/battle/ships

    $BLENDER -b -P render_ships.py -- out/ships            # ~10 min, the five colours
    $BLENDER -b -P render_fx.py -- out/fx sink wreck ram splash blast puff ball smoke flag
    $BLENDER -b -P render_fort.py -- out/fort fit && $PY fit_fort.py out/fort/fort_fit.png
    $BLENDER -b -P render_fort.py -- out/fort              # ~5 min
    $BLENDER -b -P render_life.py -- out/life [CHUNK ...]  # ~10 min for all eleven
    $PY sheets.py ships fx fort life compare

Run one Blender at a time. `sheets.py compare` writes original | new for each sheet to
`.shots/battle_ny/ships/`. In-game: `.shots/check_battle_ships_ny.gd` (run `Godot --headless --path .
--import` first, then `Godot --path . --resolution 1600x720 -s .shots/check_battle_ships_ny.gd [--
classic]`) stages the fleet, the action and the fort as `game-*-ny.png` / `game-*-classic.png` there.

`out/` is regenerable and ignored.
