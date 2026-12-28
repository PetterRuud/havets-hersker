#!/bin/sh
# Renders the town views at 32:9 with their depth (tools/blender/town_view.py) and cuts each into the
# game's picture, its wings and its depth (slice_view.py): set 0's look into assets/town/ny/views/,
# each other set's look (looks/sS.json) into assets/town/ny/views/sS/. With arguments, only those
# looks (0 for set 0's). About 90 s a view on an M1 Pro at 48 samples; MISSING=1 skips the views
# already cut (their depth is there). Run it under caffeinate, as a sleeping Mac stops it:
#
#     MISSING=1 caffeinate -i sh tools/comfyui/town/render_views.sh [0 1 2 3 6]
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
P=${PYTHON:-$HOME/Developer/ComfyUI/.venv/bin/python}
T=tools/comfyui/town
W=.shots/townview
mkdir -p "$W"
for look in ${*:-0 1 2 3 6}; do
	for g in 00 01 02 03 04 05 06 07 08 09; do
		if [ "$look" = 0 ]; then
			out=assets/town/ny/views/view$g; extra=""
		else
			mkdir -p assets/town/ny/views/s$look
			out=assets/town/ny/views/s$look/view$g; extra="look=$T/looks/s$look.json"
		fi
		if [ -n "$MISSING" ] && [ -f "${out}_depth.png" ]; then
			continue
		fi
		"$B" -b -P tools/blender/town_view.py -- $T/views/view$g.json $T/tripo $W/s${look}_v${g}_wide.png width=4096 height=1152 samples=48 $extra 2>&1 | grep -E "RENDERED|Error|Traceback"
		"$P" -I $T/slice_view.py $W/s${look}_v${g}_wide.png $out
	done
done
