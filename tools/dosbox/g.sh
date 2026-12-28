#!/bin/zsh
# g.sh <commands...> [shot NAME]: input to DOSBox in game pixels (640 x 480), see ev.swift:
# c x y click, r x y right click, k code key, x code Ctrl+key (Ctrl+F6 did not start Staging's wave capture here, 2026-11-09), s secs wait. "shot NAME" saves the window to
# .shots/dosbox/shots/NAME.png and a 960 x 720 crop of the game as NAMEg.png.
# The window must stand where DOSBox puts it at 1280 x 960 (origin 174, 65 in screen points).
source ${0:A:h}/env.sh
pid=$(pgrep -f "dosbox --noprimaryconf" | tail -1)
name=""
args=()
while [ $# -gt 0 ]; do if [ "$1" = shot ]; then name=$2; shift 2; else args+=("$1"); shift; fi; done
$W/bin/ev $pid 174 65 1.0 "${args[@]}"
if [ -n "$name" ]; then w=$($W/bin/wins | grep -E "^[0-9]" | head -1 | cut -d' ' -f1); screencapture -x -o -l $w $W/shots/$name.png; $PY -I $T/crop.py $W/shots/$name.png; fi
