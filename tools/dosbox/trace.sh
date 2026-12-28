#!/bin/zsh
# trace.sh CLICKS NAME [MONTHS]: a new game on the map CLICKS steps up from Østersjøen on the
# board (1 Historisk, 2 Riesland, 3 Castilo, 4 Atlantis ... 10 Eldorado), level Sjømann, the first
# player idle, all messages off, full speed; then MONTHS rounds (16), each saved to
# .shots/dosbox/NAME/mNN.sav (m00 the start). Read them with tools/read_original_save.py.
source ${0:A:h}/env.sh
out=$W/$2
mkdir -p $out
$T/start.sh
for i in $(seq 1 $1); do $T/g.sh c 441 158 s 2; done
$T/g.sh c 341 377 s 1 c 341 377 s 2 shot ${2}_board
$T/g.sh c 527 419 s 15 c 320 250 s 3 c 270 35 s 3 c 405 113 s 1 c 405 143 s 1 c 405 198 s 1 c 405 228 s 1 c 405 280 s 1 c 405 310 s 1 c 405 365 s 1 c 405 395 s 1 shot ${2}_options
$T/g.sh c 407 430 s 2 c 613 17 c 613 17 c 613 17 c 613 17 c 613 17 c 613 17 c 613 17 c 613 17 c 613 17 c 613 17 s 1
$T/save.sh $out/m00.sav
for m in $(seq 1 ${3:-16}); do
  $T/g.sh c 131 234 s 6
  $T/round.sh 1
  $T/save.sh $out/m$(printf %02d $m).sav
  echo "month $m" >> $out/log.txt
done
echo done >> $out/log.txt
