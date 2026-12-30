# The captain's table beside the chart

In a window wider than 4:3 the chart in Grafikk: ny is a scroll on a captain's table (the owner's pick of four mock-ups, 2026-12-11).
It is the remake's own: the original is 4:3 and has nothing there. Until 2026-12-30 the table and the things on it were low-poly;
since issue #19 they are built in code of the mission pictures' kit (`missions_ny/missions_scenes.py`), and no Tripo model is in them.
The low-poly table, its four props and the three mock-ups that were not chosen (the chart on a board, a sea chart's painted border,
the world wrapped) are in git at b98c77ec.

`table.py` renders one picture 32:9 with the chart's 4:3 at its middle, seen from 2.8 m straight above a chart 1.0 by 0.75 m, so one
picture serves every chart and every window. A 16:9 window shows the compass in its box, the dividers, the coins, the spyglass
and the inkwell; 21:9 adds the candle, the hourglass, the purse, the astrolabe, the logbook and the letter; 32:9 the lantern, the
globe, the sealed scroll, the rolled charts and the strongbox. The lamp is at the upper left, as the light on the charts is.

`wings.py` cuts the two sides out of it at the inner edges of the chart's rolls (x 1789 and 3973 of 5760, measured on the middle
row), so none of the render's own scroll comes along, and lets their outer 135 pixels go into the dark: `assets/map/ny/table_left.jpg`
and `table_right.jpg`. `Chart._draw_table` draws them against the chart's edges at its height, dark beyond, with the left roll's
shadow on the chart.

`chart=0` leaves out the chart and draws the things in towards the middle: the table of the first screen (`../menu_ny/first_screen.py`).

    B=/Applications/Blender.app/Contents/MacOS/Blender; P="$HOME/Developer/ComfyUI/.venv/bin/python -I"; D=tools/comfyui/chart_sides
    $B -b -P $D/table.py -- $D/render/rolls_master.png height=1620 samples=128               # ~2 min
    $P $D/wings.py $D/render/rolls_master.png assets/map/ny
    $B -b -P $D/table.py -- $D/render/bare_master.png chart=0 height=1080 samples=160         # ~1 min
    $P tools/comfyui/menu_ny/first_screen.py table

Afterwards `Godot --headless --path . --import`. `render/` is made again by these and ignored by git.
