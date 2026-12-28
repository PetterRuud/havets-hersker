#!/bin/zsh
# Starts DOSBox on the game (stopping one already running) and opens the new-game board.
source ${0:A:h}/env.sh
pkill -f "dosbox --noprimaryconf"; sleep 2
(cd $W && nohup dosbox --noprimaryconf --nolocalconf -conf $W/run.conf >/dev/null 2>&1 &)
sleep 6
$T/g.sh s 11 k 53 s 2 k 53 s 3 c 130 125 s 6
