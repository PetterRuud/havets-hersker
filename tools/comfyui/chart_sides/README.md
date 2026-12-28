# What fills the chart's sides on wide windows: mock-ups (2026-12-11)

Design pictures only; nothing in `src/` uses them. In Grafikk: ny the low-poly chart fills the
window's 4:3 middle and a wider window's sides show the low-poly sea fading to black
(`chart.gd` `_side_fill`, `side_strips.gd`). These are four ideas for those sides, as the real screen at
21:9 (2520 x 1080, the chart at x 540 to 1980, the banner bar, ports and flags cut from
`.shots/tripo/chart-wide.png`), in `.shots/chart_sides/`:

| | Picture | Built by |
|---|---|---|
| 1 | `1_table.png`: the chart on a 12 mm board on a captain's table | `table.py`, `compose.py` |
| 2 | `2_period_chart.png`: the sea goes on with a 16th-century chart's roses, rhumb lines, cartouche, monsters and ships | `border_flat.py`, `border_figures.py`, `compose_border.py` |
| 3 | `3_wrapped.png`: the world wrapped, dimmed outward | `wrap.py` |
| 4 | `4_scroll_table.png`: the chart a long scroll on the table, 150 px of the far side, then the rolls, then the table | `table.py mode=scroll`, `compose.py scroll=1` |

Each also at 16:9 (`_1920`) and 32:9 (`_3840`); `sheet.png` has them side by side (`sheet.py`).

The 3D renders are 32:9 masters (3840 x 1080, the chart's middle at the centre), so one picture
serves every width: a narrower window is the middle crop. The table and the scroll hang the camera
2.8 m over a 1.0 x 0.75 m chart, so its top fills the middle exactly; the light is a warm lamp from the
upper left (the chart's own sun is from there), the candle and the lantern. The period chart's flat
layer is seen from straight above with the chart's sun (upper left, 30 degrees); its figures are
sprites seen from 35 degrees, cut at the waterline by a shadow-catcher sea, their shadows eased and
tinted at compositing.

## Commands

From the repository root, one Blender at a time (`B=/Applications/Blender.app/Contents/MacOS/Blender`,
`P="$HOME/Developer/ComfyUI/.venv/bin/python -I"`, `D=tools/comfyui/chart_sides`):

    $B -b -P $D/table.py -- $D/render/table_master.png samples=64
    $P $D/compose.py $D/render/table_master.png .shots/chart_sides/1_table
    $B -b -P $D/border_figures.py -- $D/render/sprites
    $B -b -P $D/border_flat.py -- $D/render/border_flat.png samples=48
    $P $D/compose_border.py $D/render/border_flat.png $D/render/sprites .shots/chart_sides/2_period_chart
    $P $D/wrap.py 2520 1920 3840
    $B -b -P $D/table.py -- $D/render/scroll_master.png samples=64 mode=scroll
    $P $D/compose.py $D/render/scroll_master.png .shots/chart_sides/4_scroll_table scroll=1
    $P $D/sheet.py

`src/` holds copies of `cache/lowpoly/chart-world01-map-v14.png` of the data folder and `-sea-v14.png`; `models/` the
Tripo props (prompts and ids in `models.json`); `render/` is regenerated and ignored by git.
`preview.py` renders GLBs in a row to check how they stand after import.

## In the game (2026-12-11)

The user picked 4 without the far side of the world ("the repeated map on the sides looks wrong"):
`table.py mode=rolls` puts the rolls right at the chart's edges, and `wings.py` cuts the master's left
and right at the rolls' inner edges (x 1193 and 2646 of 3840; the rolls' tops lean a few pixels
outward), darkening their outer 90 px to the table's floor. `Chart._draw_table` draws them against the
chart's edges at its height in "Grafikk: ny", dark beyond, with the left roll's shadow on the chart; one
pair for every chart (`assets/map/ny/table_left.jpg`, `table_right.jpg`).

    $B -b -P $D/table.py -- $D/render/rolls_master.png samples=64 mode=rolls
    $P $D/wings.py $D/render/rolls_master.png assets/map/ny
