#!/bin/zsh
# round.sh [N]: plays N rounds (1). Clicks the wheel, then answers what comes up: the end-of-round
# box (tick at 350..380, 260..300) is accepted, other questions are declined, ticks are clicked.
source ${0:A:h}/env.sh
for r in $(seq 1 ${1:-1}); do
  $T/g.sh c 320 35 s 13 shot cur
  for try in 1 2 3 4 5 6; do
    st=($($PY -I $T/box.py $W/shots/curg.png))
    if [ "$st[1]" = Q ] && [ "$st[3]" -gt 260 ] && [ "$st[3]" -lt 300 ] && [ "$st[2]" -gt 350 ] && [ "$st[2]" -lt 380 ]; then $T/g.sh c 365 285 s 7; break; fi
    if [ "$st[1]" = Q ]; then $T/g.sh c $st[4] $st[5] s 2
    elif [ "$st[1]" = T ]; then $T/g.sh c $st[2] $st[3] s 2
    else $T/g.sh c 320 250 s 4; fi
    $T/g.sh s 1 shot cur
  done
done
