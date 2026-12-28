#!/usr/bin/env bash
# Starts an exported game without a window, as RecompLauncher's setup step does, and shows it an empty folder:
# it has to say that this is no copy of the game, and load its library for play by code.
#
#   tools/check_app.sh "Havets Hersker.app/Contents/MacOS/Havets Hersker"
set -euo pipefail
[ $# -eq 1 ] && [ -f "$1" ] || { echo "usage: tools/check_app.sh <the program>" >&2; exit 2; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/data" "$work/none"
code=0
# The Windows program has no terminal to write to, so its words are read from the log.
RECOMPLAUNCHER_DATA="$work/data" perl -e 'alarm shift; exec @ARGV' 120 "$1" --headless --log-file "$work/data/start.log" -- --prepare "--game=$work/none" > "$work/said.log" 2>&1 || code=$?
cat "$work/said.log" "$work/data/start.log" > "$work/all.log" 2> /dev/null || true
if [ "$code" -ne 1 ] || ! grep -q "^wrong-input game" "$work/all.log" || grep -qi "dynamic library\|gdextension\|SCRIPT ERROR" "$work/all.log"; then
	cat "$work/all.log"
	echo "The game does not start as it should (code $code)" >&2
	exit 1
fi
echo "The game starts"
