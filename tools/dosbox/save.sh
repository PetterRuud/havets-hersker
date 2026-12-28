#!/bin/zsh
# save.sh DEST: saves to slot 1 from the map (disk icon, "Lagre spill", slot 1, tick, replace)
# and copies GAMES/1.SAV to DEST. Leaves the game in the main menu.
source ${0:A:h}/env.sh
$T/g.sh s 2 c 238 35 s 3 c 131 198 s 3 c 217 181 s 1 c 393 325 s 3 c 363 285 s 4
cp $W/HAVETS/GAMES/1.SAV $1
