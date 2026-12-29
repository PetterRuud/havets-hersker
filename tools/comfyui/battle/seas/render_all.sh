#!/bin/sh
# Traces, builds and renders the given battle seas (all 40 by default), one Blender at a time, then
# checks them against the originals, writes them and their water into the game and makes the
# comparison sheets.
#   tools/comfyui/battle/seas/render_all.sh [NN ...]      about 45 s a sea
cd "$(dirname "$0")/../../../.." || exit 1
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
P="${PYTHON:-$HOME/Developer/ComfyUI/.venv/bin/python}"
HERE=tools/comfyui/battle/seas
NUMBERS="${*:-$(seq 1 40)}"
mkdir -p $HERE/renders
"$P" -I $HERE/trace.py $NUMBERS && "$P" -I $HERE/ground.py $NUMBERS || exit 1
for n in $NUMBERS; do
	start=$(date +%s)
	"$B" -b -P $HERE/sea_view.py -- "$n" samples="${SAMPLES:-64}" > "$HERE/renders/build_$n.log" 2>&1
	grep -q "^RENDERED $n$" "$HERE/renders/build_$n.log" || { echo "sea $n failed (renders/build_$n.log)"; continue; }
	echo "rendered $n in $(( $(date +%s) - start )) s"
done
"$P" -I $HERE/check.py $NUMBERS --write --sheet
"$P" -I $HERE/water.py $NUMBERS
