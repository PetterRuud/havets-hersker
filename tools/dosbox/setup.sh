#!/bin/zsh
# One-time setup: the game copied from oldgame-no/HAVETS, the input and window helpers
# compiled, and a Python with Pillow for the screenshots, all under .shots/dosbox.
source ${0:A:h}/env.sh
set -e
mkdir -p $W/bin $W/shots
[ -d $W/HAVETS ] || cp -R ${T:h:h}/oldgame-no/HAVETS $W/HAVETS
sed "s#mount C HAVETS#mount C $W/HAVETS#; s#imgmount D HAVETS/TARGET.ISO#imgmount D $W/HAVETS/TARGET.ISO#; s#capture_dir=capture#capture_dir=$W/capture#" $T/run.conf > $W/run.conf
swiftc -O -o $W/bin/ev $T/ev.swift
swiftc -O -o $W/bin/wins $T/wins.swift
[ -x $PY ] || { python3 -m venv $W/venv && $W/venv/bin/pip install -q pillow==13.0.0; }
echo "set up in $W"
