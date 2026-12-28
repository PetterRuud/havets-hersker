#!/bin/sh
# The seas' facet maps: facets.sh [NN ...], all 40 without a number (about 2 minutes). Needs work/ (trace.py).
cd "$(dirname "$0")/../../../.." || exit 1
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
P="${PYTHON:-$HOME/Developer/ComfyUI/.venv/bin/python}"
[ $# -gt 0 ] || set -- $(seq 1 40)
for n in "$@"; do
	"$B" -b -P tools/comfyui/battle/seas/build.py -- "$n" facets=1 >/dev/null 2>&1 || echo "$n: Blender failed"
	"$P" -I tools/comfyui/battle/seas/facets.py "$n" || exit 1
done
