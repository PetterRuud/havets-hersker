# Driving the original in DOSBox

Scripts that play the Norwegian 1.3 game in DOSBox and save it every round, so the computer
nations can be read with `tools/read_original_save.py` and set beside the remake.

- `setup.sh` once: copies `oldgame-no/HAVETS` to `.shots/dosbox/HAVETS`, compiles `ev.swift`
  (mouse and keys) and `wins.swift` (the window id), and makes a venv with Pillow.
- `start.sh` starts DOSBox and opens the new-game board. `g.sh` sends clicks in game pixels and
  takes shots into `.shots/dosbox/shots`. `round.sh` plays a round, `save.sh` saves to slot 1.
- `trace.sh CLICKS NAME [MONTHS]` plays a whole trace: CLICKS steps up from Østersjøen on the
  board (1 Historisk, 2 Riesland, 3 Castilo, 4 Atlantis, 5 Viking, 6 Djevelbukta, 7 Passasje,
  8 Dødens Bukt, 9 Paradis, 10 Eldorado), level Sjømann, messages off, full speed, a save a round
  in `.shots/dosbox/NAME/`. About 50 seconds a round.

The window must stay where DOSBox opens it at 1280 x 960 and be in front; the clicks go to screen
points from its origin (174, 65). The mouse stops reaching the game now and then: a fresh
`start.sh` cures it, which is why `trace.sh` starts its own DOSBox.

Saves already traced (2026-11-07, the last four maps 2026-11-09) are in `.shots/dosbox/traces/`; Dødens Bukt, Paradis, Eldorado and Passasje use the nations Montague, Kreuzheim, Espinoza and vabbLargers and the first ports Ishevellir 39, Falburn 38, Luna 37 and Stoneville 40. The first port and the port
count for the reader come from the save: Portsmouth 38 on Historisk, London 26 on Østersjøen,
Stoneville 38 on Castilo and Atlantis, Kawikhenge 39 on Viking.

The work copy has no `GAMES/DEFAULT.GAM` since 2026-11-09 (moved to `.shots/dosbox/keep/`). The game writes that file itself and a new game inherits the computers' running costs from it; the copy from earlier play gave slot 1 34,343 and slot 3 21,188 a month for ever, which stalled Sweden on Østersjøen. Traces made before then carry those costs.
