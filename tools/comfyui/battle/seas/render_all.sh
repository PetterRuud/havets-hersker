#!/bin/sh
# Traces, builds and renders the given battle seas (all 40 by default), one Blender at a time, then
# checks them against the originals, writes them into the game and makes the comparison sheets.
#   tools/comfyui/battle/seas/render_all.sh [NN ...]
cd "$(dirname "$0")/../../../.." || exit 1
B=/Applications/Blender.app/Contents/MacOS/Blender
P="$HOME/Developer/ComfyUI/.venv/bin/python"
HERE=tools/comfyui/battle/seas
NUMBERS="${*:-$(seq 1 40)}"
"$P" -I $HERE/trace.py $NUMBERS || exit 1
for n in $NUMBERS; do
	start=$(date +%s)
	"$B" -b -P $HERE/build.py -- "$n" > "$HERE/renders/build_$n.log" 2>&1 || { echo "build $n failed (renders/build_$n.log)"; continue; }
	echo "rendered $n in $(( $(date +%s) - start )) s"
done
"$P" -I $HERE/check.py $NUMBERS --write --sheet
