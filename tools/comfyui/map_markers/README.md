# The chart's markers and the boards' view

Pictures for "Grafikk: ny" of what the chart draws on its map and of the picture on the fleet
and port boards (`FleetView`), each written as `assets/map/ny/x4/<the original's name>` in the
original's frame grid and order at four times its pixels, transparent where the original is.
`Style.art` draws a redrawn sheet in the original's place at its size, so only `chart.gd` changed (it
fetches its sheets again when the look is switched), and `FleetView` for the towns' and forts' larger
cells. The hulls are the harbor's `assets/models/ships/tripo/`, the red X the command icons' master, the
rest of the markers built in code. The view's coast, towns and forts are `tools/blender/coast_view.py`'s,
in the harbor's look, and the spyglass shows the town views (`make_view.py`, issue #13, 2026-12-29).

`town_models.py` serves the renders that show these buildings close up: the kontor's fort button and
the book's harbor. `fort(size, damage)` gives the original's seven forts at six damages from
four models (the grey castle's back towers cut away for the smaller ones). Damage cuts the mesh under a
ragged, stepped surface that sinks from step to step, with holes shot in the walls between the towers
and soot under the breaks; as in the original, the towers stand to the fourth picture and the walls
crumble to half their height by the last. `town_house` and `building` give the town's houses and church.

| Sheet | What | Made by |
| --- | --- | --- |
| `picons.png`, `picons_selected.png` | the six fleets (a ship from right ahead, two broad sails in the nation's colour over her bow), the six harbors (a pennant swept to the left from a leaning pole, its shadow on the ground), the red X; the chosen fleet and blinking harbor lit | `render_markers.py`, `make_sheets.py` |
| `route_dots.png`, `route_ring.png` | the route's orange bead by heading, the yellow ring at its end | same |
| `pans.jpg` | the view's panorama in three weathers (fair, storm, calm) | `coast_view.py`, `make_view.py` |
| `harbors.png` | the town on the pan's hill at its seven sizes, in cells of 175 x 72 | same |
| `forts.png` | the harbor's forts at seven sizes and six damages, in cells of 64 x 46 | same |
| `view_ships.png`, `view_ships_lit.png`, `view_far_ships.png` | the five hulls broadside, the same ships as the kontor's and the AUSWERTUNG's (`../battle/boards/icons.json`), afloat with no line round them, in cells of 44 x 28 and 27 x 17 | `render_view.py ships`, `make_view_sheets.py` |
| `view_rose.png` | the red eight-point star and the wind's pale blade | `render_view.py rose` |
| `sights.jpg` | a foreign port through the spyglass by town kind | `make_view.py`, from the town views |

The markers are fitted into the box each original frame's picture fills (so they stand where the
original's stood, as large) with a see-through shadow a step down and right, so they read on the sea,
the land and the ice; the harbors and the X have the overhaul's 2.5 px dark line too. The lit sheet
lifts the colours and adds the overhaul's thin warm line or, for the fleets, the original's pale blue
halo.

No ship has a line round it since 2026-12-28 (`../README.md`, "The ships without a line"): the
fleets here, the view's ships (`make_view_sheets.py`), the kontor's (`../kontor_ny/`) and the battle's
result (`../battle/boards/`).

The view's scene is `tools/blender/coast_view.py`: PPANS' own 526 x 105 seen by one camera, the waterline and
the hills traced on it, trees and houses planted by where they are seen. `make_view.py` runs it into
`.shots/cards_ny/` and cuts the sheets. The land is one for all weathers, as the original's; the storm
darkens it (`STORM`, and `FleetView.STORM_NY` for what is drawn over it, which must be the same). The first
and second towns changed places: the original's first is drawn larger than its second, and here a town that
grows never shrinks.

Until 2026-12-29 the view was painted by Tripo's banana_pro in the painted harbor's low-poly look: `view_paint.py`
with its answers in `paint/`, and `../fort_sizes.py` for the forts. Nothing uses them now.

## Commands

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd tools/comfyui/map_markers

    $PY make_sheets.py render            # markers: masters (~15 s) and the four sheets
    caffeinate -i $PY make_view.py render       # the view: coast, towns and forts in Blender (half an hour; or the ones named)
    $PY make_view.py sheets              # its sheets, and the spyglass's from the town views (or the ones named)
    $PY make_view_sheets.py render       # the view's ships and rose: renders and their four sheets
    $BLENDER -b -P render_view.py -- out/view rose          # one mode again (ships, rose)
    $PY make_view_sheets.py              # the sheets from the renders there are

Run one Blender at a time. The two render scripts write original | new comparisons to `.shots/map_markers/`.
In-game: run `Godot --headless --path . --import`, then `.shots/check_map_markers.gd` (the chart in
both looks, switched mid-game) and `.shots/check_map_view.gd [-- classic]` (the boards' view), each
with `Godot --path . --resolution 1280x960 -s <script>` (or 2520x1080).

`out/` is regenerable and ignored.
