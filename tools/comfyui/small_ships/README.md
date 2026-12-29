# The small ships

The ships seen from the side in "Grafikk: ny" (issue #13), built in code on 2026-12-29 in the look of the battle's ships
(`tools/blender/sail_ships.py`) and after the original's own frames, in place of the Tripo hulls of November (in git at
`2e7262d8`: `battle/boards/`, `kontor_ny/`, `map_markers/`). No Tripo model and no credits.

| Sheet | Original | Where |
| --- | --- | --- |
| `assets/battle/ny/x4/result_ships.png` | GSHIPS chunks 0 and 1, 23 frames of 70 x 48 | the AUSWERTUNG, the yard list, the wreck in the harbor |
| `assets/transfer/ny/x4/tships.png`, `tships_lit.png` | TSHIPS, 12 frames of 50 x 40 | the kontor, the transfer |
| `assets/map/ny/x4/view_ships.png`, `view_ships_lit.png`, `view_far_ships.png` | PSHIPS chunks 2, 3 and 0 | the port and fleet cards' picture |

`small_view.py` (Blender) makes the pictures and `small_sheets.py` lays them; each has its own rules at its head. The yard
list's shadows are the outlines of the first sheet, so after a change to that:

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"

    $PY tools/comfyui/small_ships/small_sheets.py render [fluyt ...]    # three minutes for all
    $PY tools/comfyui/boards_art/make_art.py                            # pieces/ships_hulls.png
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR ships                    # assets/dialogs/ny/x4/ships.png
    Godot --headless --path . --import

In the game: `.shots/check_kontor_ny.gd`, `.shots/check_battle_ny.gd -- ny`, `.shots/check_boards_art_ny.gd` and
`.shots/check_map_view.gd`, each through `tools/godot_quiet.py`.

## What was measured

- GSHIPS' frames 0 to 9 are the fluyt, corvette, brig, frigate and galleon with the bow to the left, each under sail and
  then bare; 12 to 21 are the same mirrored, and TSHIPS and PSHIPS the same drawings again, about 0.85 and 0.5 as large. So
  every hull is built once, with every part given in GSHIPS' pixels: the hulls stand on row 46, 33 to 51 pixels long.
- The original sees them level from the side. The camera here is 4 degrees up.
- Their yards are braced hard round, which makes the sails a third to a half as broad as they are high: 35 degrees here,
  the near ends aft, so the sails' full side is seen in front of the masts.
- The rigs are not each other's: the fluyt has two sails on each of two masts and a bare mizzen; the corvette three, three
  and one, a gaff sail and two jibs; the brig four on each of two masts, with staysails between; the frigate two, two and one
  with a gaff sail, a small mast on the end of the bowsprit and pennants towards the bow; the galleon three and three, a
  lateen on the third mast, the fourth's furled along its yard, and a beak under the bowsprit.
- The wreck (10, 11) is five things apart: planks, a mast with a rag and wreckage at its foot, a thin spar, two masts across
  each other with torn sails, and the stern of a fluyt going down. The whirlpool (22) turns round 31, 38 with a mast of three
  torn sails in it.

Kept of the original: its bare brig stands two pixels further aft than the one under sail. Not kept: PSHIPS' few pixels give
some hulls other colours (the frigate's ports are pink); here all three sizes are one ship. The stays and shrouds are ours,
as the original's pixels are too large for them.
