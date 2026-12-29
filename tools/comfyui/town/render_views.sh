#!/bin/sh
# Renders the town views at 32:9 with their depth (tools/blender/town_view.py), puts the sky and the
# air on (finish_view.py) and cuts each into the game's picture, its wings and its depth
# (slice_view.py): set 0's look into assets/town/ny/views/, each other set's look (looks/sS.json) into
# assets/town/ny/views/sS/. With arguments, only those looks (0 for set 0's). About 80 s a view on an
# M1 Pro's graphics chip at 48 samples, so an hour and a quarter for all fifty; MISSING=1 skips the
# views whose render in .shots/townview/ is newer than the scripts, its layout and its look. Run it
# under caffeinate, as a sleeping Mac stops it:
#
#     MISSING=1 caffeinate -i sh tools/comfyui/town/render_views.sh [0 1 2 3 6]
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
P=${PYTHON:-$HOME/Developer/ComfyUI/.venv/bin/python}
T=tools/comfyui/town
W=.shots/townview
mkdir -p "$W"
for look in ${*:-0 1 2 3 6}; do
	for g in 00 01 02 03 04 05 06 07 08 09; do
		raw=$W/s${look}_v${g}_raw.png
		wide=$W/s${look}_v${g}_wide.png
		if [ "$look" = 0 ]; then
			out=assets/town/ny/views/view$g; with=""
		else
			mkdir -p assets/town/ny/views/s$look
			out=assets/town/ny/views/s$look/view$g; with=$T/looks/s$look.json
		fi
		have=$MISSING
		[ -f "${raw%.png}_depth.png" ] || have=""
		for made_of in tools/blender/town_view.py tools/blender/town_surfaces.py tools/blender/town_buildings.py $T/views/view$g.json $with; do
			[ "$raw" -nt "$made_of" ] || have=""
		done
		if [ -n "$have" ]; then
			echo "HAVE $raw"
		else
			"$B" -b -P tools/blender/town_view.py -- $T/views/view$g.json $T/tripo $raw width=4096 height=1152 samples=48 ${with:+look=$with} 2>&1 | grep -E "RENDERED|Error|Traceback"
		fi
		"$P" -I $T/finish_view.py $raw $wide $with && "$P" -I $T/slice_view.py $wide $out ${raw%.png}_depth.png
	done
done
