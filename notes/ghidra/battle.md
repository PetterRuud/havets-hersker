# Battles

The battle map and levels, the visible battle, its outcome, the prize, port loot, the computer's tactics, wind and the split screen. Addresses are 1.0's (`.shots/hdm-fixed.bin`) unless they say 1.3 (`.shots/hdm-no.bin`); 1.3 wins where the two differ. The index of every file is `notes/ghidra.md`.

## Sections

- Battles: the map
- The battle clock (1.3, read 2026-12-18)
- The visible battle, `FUN_00032510`
- After the battle: the box and the AUSWERTUNG
- The prize
- A fleet defending its port
- Port loot
- The computer's tactics
- Wind and the firing arc
- Split-screen battle
- The battle, settled 2026-11-09

## Battles: the map

The battle module is 0x20000..0x40000, 207 functions. The remake's old port_battle.gd, a 3D cove where the ship fires at the fort, was the remake's own and none of this; it is gone, and the remake has no 3D screens left (2026-11-09).

How a battle starts:
- Fleet against fleet: `FUN_00025de0`, from the computer's engagement code (`0x12bcc`, near the order dispatcher `FUN_00012a20`) and from the player's attack (`0xa2e9a`). It calls `FUN_00026940`.
- Fleet against a port's fort: `FUN_00026390`, from `0x12c93` and the player's `0xa2fc3`. It calls `FUN_00026ab0`, which refuses an owner byte outside 0..5.

`FUN_00026940(battle, attacker nation, defender nation, …)`:
1. Adds 10 to the resentment table `0x21282c` (`FUN_000dbad0`, defender row, attacker column; `FUN_00026ab0` shows it, with the port's owner as the row).
2. Calls `FUN_00027fd0`.
3. With `0x1b1aa0` clear (a human takes part): the info screens (`FUN_000b75c0` twice, then `FUN_00026db0`, 743 lines). This is the handbook's "Vor dem Gefecht", the two fleet boards under the small chart.
4. `FUN_00028df0` and `FUN_0002dcb0` place the fleets.
5. The battle runs: `FUN_00032510`, the visible "Gefecht", with `0x1b1aa0` clear; `FUN_000320a0`, the same engine with no display, with it set.
6. A result of 0 or more (+0xa1a53) goes to `FUN_00029450` (619 lines: captures, ports changing hands, the 2/3 population), then `FUN_00039100`, the sounds and the screen back, and `FUN_0002a8d0`.

The battle object:
- ships at +0x28a, 0x4dd7 bytes each, with their count at +0x921c0: the attacker's in the first half, the defender's in the second
- the sea map at +0x92270 (`FUN_00021ea0` reads it at a point)
- the two sides' controllers at +0x9e74a and +0x9e74e (`FUN_00020e80`, the "Computerkampf")
- the result word at +0xa1a53: −1 while the fight goes on

`FUN_000320a0`, the unseen loop:
- Setup: each ship's start cell from the map (`FUN_00021ea0`, +0x31a), and `FUN_0003e400`.
- Each tick:
  - `FUN_000c82e0`; quit when `0x2314a0` = 0x2d00 or `FUN_00016de0`
  - both controllers (`FUN_00020e80`) and the map (`FUN_0003c2e0`)
  - every ship's step (`FUN_0003e400` on ship + 0xb3)
  - each attacker i paired with defender n/2 + i through `FUN_0003cdc0` and `FUN_0002f400` (ship, x − width/2, y − height/2, from the ship's floats at +3 / +7 and the field +0x132 / +0x134)
  - the result `FUN_0002a620`. With `0x1b1aa8` set and every ship gone from the field (`FUN_0002ee60`), the result is 0x66.

The battle ship (0x4dd7 bytes; `FUN_0003cdc0` is passed the ship + 0xb3), read so far:
- +0x9e points at the fleet ship record (0x28 bytes), so the battle changes the fleet's ships directly. In use: the crew word +0, morale +2 (see below), gun type +5, guns +6, shot word +7, leaks +0x20 and +0x21.
- +0x87 is 1 for a fort; then +0xaa points at the port record.
- +0x3c is the hull byte, the record's +0x1f (5 for the fort; the join keeps ECX there, 1.3 `0x4c007`, 1.0 `FUN_0002b710`); it was read here as a controller kind until 2026-12-18. +0x48 is the nation (a human when its +0x3034 is set).
- +0x30df is the battle's ship array, +0x30e7 this ship's index, +0x30db its target's index, and +0x30eb the battle clock when it last fired.
- In the + 0xb3 block: byte +2 is the state (0x0b..0x15) and byte +0 the command (0..0x12). `FUN_0003cdc0` runs `FUN_000400b0` (while +0x30f3) and `FUN_00040cb0` each tick, then dispatches on the state (table `0x3cd8c`) and the command: `FUN_0003f550`, `FUN_0003fb60` + `FUN_0003e4f0`, `FUN_0003cfc0`, `FUN_0003d530`, `FUN_0003d310`, `FUN_0003d830`, `FUN_00041630`, `FUN_00041980` (the default), `FUN_00041d60`, `FUN_00041510`. Afterwards it reads its cell from the map (`FUN_00021ea0`) into the ship's +0x94, undoes the map marks and marks every ship again (`FUN_0003e400`: each ship's cells become 0x0b, the old values kept).
- `FUN_0002ee60`: the state pair +0xb3 / +0xb4 unchanged for more than 32 ticks counts as stuck (the 0x66 result when every ship is).

Out of the fight (`FUN_0002f260`) when any of:
- leaks +0x20 ≥ the hull's maximum (`FUN_000d50c0`) (`FUN_0002f1b0`)
- +0x21 ≥ 100 (`FUN_0002f1d0`)
- state 0x13, or morale +2 ≥ 99 (`FUN_0002f1f0`)
- crew under the hull's least crew (`FUN_000d4fe0`, `FUN_0002f220`): the white flag

Firing:
- `FUN_00030460` is the interval by gun type: base b = 6, 7, 8, 9 for types 0..3. It is b / 2 + (99 − morale +2) × (b / 2) / 99 (a steady crew waits the full base, a broken one half), and a third of that for a fort. A fort's +0x9e is the stand-in ship `FUN_00026cf0` fills from the port (1.3 `0x47b19`..`0x47b68`): gun type port +0, guns +1, shot +2, crew the garrison +4, provisions 2000, damage +0x135, and morale +2 set to 0, which nothing raises (hits on the fort go to port +6). So a fort always waits b / 3. Used: `BattleSim.interval` (since 2026-11-21; before, the fort's morale +6 sped it up).
- Reach, read 2026-11-21: R is `0x190370` by gun type (1.3 `0x152a9c`, the same 1300, 1828, 2285, 987), times 1.2 for a fort (`0x19c588`; 1.3 `0x168090`, `0x168018`). The fire routine `FUN_0003f550` (`0x3f644`..`0x3f6f9`) opens fire within 0.074 R (`0x19c594`; 1.3 `0x16808c`, `0x5bf45`) and, once firing (+1 = 9), keeps on until the target is beyond 0.111 R (`0x19c590`). `FUN_00041980`, the nearest enemy for a ship holding, takes it within 0.074 R too (`0x419c5`, the fort's 1.2 at `0x419f7`). 0.111 R alone is the guard's measure. So a type-2 fort opens at 203 pixels and holds on to 304. Used: `BattleSim.open_range`, `gun_range`, `_in_reach`, `_fire_in_range` (since 2026-11-21; before, every unit opened at 0.111 R with no 1.2).
- `FUN_0003fdb0`, the broadside, fires when the battle clock (`FUN_00025ce0`) is at least interval × 60 past the last shot.
  - 1.3 `0x5a5d0`, read 2026-12-03: the time of the shot is taken first (`0x5a6ac`), and a ship with a volley still in the air (+0x30f3) then fires nothing (`0x5a6d1`..`0x5a6dd`), so it waits its interval again; a fort fires on, up to its five slots. Used: `BattleSim._broadside` (tests/battle_pace.gd).
  - Guns fired: those the crew can serve (`FUN_000d3de0`), halved for one side when more than 1. A fort fires `FUN_000d1df0`.
  - It is held to the shot left (+7; a fort's is the port's +2), and the shot drops by that many (`FUN_000d39c0`; a fort's also through `FUN_000d1e30`).
  - Then `FUN_000305e0` (the sound) and `FUN_0003ff50`, which launches the shots.
  - Damage comes from the shots' flight and hits, not from a roll.
  - Where a volley falls, read 2026-11-21: `FUN_0003ff50` keeps the target's index (+0x310b) and its cell +0x94 at the shot (+0x3109, `0x40017`). Its +0x30f5 is the clock and +0x30f9 distance × 0.024 × 60, kept once a unit, not a volley's landing time. The landing waits on the slot's first ball (unit +0x358e + slot × 0x4a6, byte +0x24): `0x305e0` starts the broadside before `FUN_0003ff50` moves the slot on, and its `FUN_00044100` fires at once every place with no delay (`0x44124`), as every BANIM2 table's first place is; the ball (`FUN_00031020`) is aimed at the target's place give or take 15 (random(30) − 15) and runs a line a pixel each clock unit (`FUN_00044ba0`, `0x44a30`, step `0x1906b4` = 1), so it lands max(|dx|, |dy|) + 1 units on; +0x94 is set every tick from the unit's pixel place (`0x3cf49`, through `FUN_00021ea0`), and +0x90 is the cell it is sailing into. On landing (`0x400b0`; 1.3 `0x5a94a`, `0x5ab11`, routed by `0x5ac40`) the target is hit (`FUN_00040440`) only while its +0x94 is still that cell (and `FUN_0002ee20` finds it in the fight, or its film +0x323e is playing); otherwise every unit whose +0x94 is that cell is hit, whichever side, and with none the ball splashes there (`FUN_000306a0`, nothing for a fort target). So a ship under sail a few cells off is often missed, by a fort or a ship alike; a ship lying still is always reached. Used: `BattleSim._broadside`, `_land_volleys` (tests/volley_cell.gd; since 2026-11-21, before which every volley struck its target wherever it had sailed and flew distance × 1.44 units). `tools/fort_pass.gd` sails a brig past Dublin's fort; its figures are under "The battle, settled 2026-11-09" (Losses). Checked in 1.3 on 2026-12-03: the ball's step `0xa3130` takes (clock − last) / `0x15ecfc` (1) steps of the line `0xa2ee0`, max(|dx|, |dy|) + 1 in all (`0xa2eca`), and clears the slot's byte +0x24 when the line ends (`0xa3287`); the places are divided by the picture scale (`0x1a78d8`, `0x1a78dc`), so the line is in the field's pixels. +0x94 is the cell whose middle is nearest the middle of the unit's box (`0x57f16`..`0x57f63`, `0xa40b0`).
- `FUN_0003fd10` sets the command byte to 9 and starts the clock when there are guns to fire.
- `FUN_0003fb60(ship, range)` measures the distance to the target from the ship's floats +3 / +7 and the target's position (`FUN_00030fe0`, `FUN_00031000`). Under the range (not at it) it clears the way (+0x28a6, +0x28a8, +0x28b2 = 9999); see "The chase and the approach to a fort" for 1.3.
- `FUN_000304f0`, the battle clock: real time (`FUN_0013efc8`) scaled by the battle speed `0x1b47c0` into `0x1b47bc`, held while `0x1b47c8` is set.

Display only: `FUN_0002f400` (the ship's screen rectangle) and `FUN_0002eee0` (its label widget).

Joining the battle, `FUN_0002b710(battle, x, y, side, record, …, fort?)`, called three times from `FUN_0002b090`..`0x2b6f9`:
- It clamps the ship on the way in: morale +2 above 80 becomes 80; +0x21 at 100 or more becomes 95; leaks +0x20 at the hull's maximum or more become one under.
- It sets the ship's floats +0xb6 / +0xba from (x, y), clears its map cell, and fills in:
  - the array pointers (+0x3192, +0x3196) and its index (+0x30e7)
  - the hull byte (+0x3c, ECX: the record's +0x1f for a ship, 5 for the fort) and the nation (+0x48, also +0x50); +0x4c counts the ship within its side (`0x92264` attacker, `0x92268` defender)
  - the record (+0x9e) and the fort flag (+0x87)
- A fort takes the port (`0x9e9de`) as +0xaa and clamp(places +0x136 / 2, 1, 7) + 4 as +0xae; a ship takes the side's argument.
- Each ship gets a 0x52-byte entry at +0x9dd42 for the side's controller (`FUN_00020c10` into +0x9e6de for the attacker or +0x9e714 for the defender, kept in the ship's +0x3236 / +0x323a).
- The side's fleet and nation pointers go into +0xa2 / +0xa6.
- The count +0x921c0 goes up.

Byte +2 of the ship record is the crew's demoralization (0..99), not hull damage: the handbook's "Moral" (2, Mannschaft). Hits raise it and firing lowers it. At 99 the crew gives up (`FUN_0002f1f0`). The remake's `damage` is byte +0x21.

Hits. `FUN_00040440` routes a landed volley. The shooter's own hit comes first: ship on ship `FUN_00013bd0`, fort on ship `FUN_00014050` (the port record), ship on fort `FUN_000147b0` (the port from `0x1b494c`). Each skips a target already out of the fight (`FUN_0002f260`).
- Shared scaling. Each total t is applied as max(t × 20 / 100, min(t, 1)), so a fifth of it, and at least 1 when there is any. Helpers: `FUN_00117730` clamps, `FUN_001177a0` is max.
- Luck. With l = nation cursor `0x2128e0` + month word `0x1f6868` + 2, a ship's draw uses the lucky row when l % 7 = 0 and a fort's when l % 5 = 0. The remake uses the shooting nation's index.
- `FUN_00013bd0`, ship on ship. Guns = crew-servable `FUN_000d3de0` / 2, held to the shot +7. Each gun draws a zone with `FUN_001132e0`: r = random(255).
  - Normal: r < 100 is 4 (a miss), < 135 is 3, < 145 is 2, < 180 is 1, and the rest is 0.
  - Lucky: < 70 is 4, < 120 is 3, < 145 is 2, < 180 is 1, and the rest is 0.
  - A hit (zone < 4) adds:
    - crew lost `0x193958`[zone][shooter's gun type]: 3,4,5,6 / 2,2,2,2 / 1,1,1,1 / 0,0,0,0
    - damage +0x21 `0x193918`[zone][type]: 5,8,10,12 / 25,28,30,30 / 12,12,15,15 / 1,1,2,2
    - target morale: random(36) + 10, or random(9) when the target has guns, shot and at least 2 weeks of provisions (`FUN_000d3fe0`)
    - shooter's morale relief: random(9)
  - Zone 3 adds a leak. Zone 0 also rolls three times: 20 % for each of the two cargo slots to lose a load, and 30 % for 200 provisions.
  - Applied to the target: crew word +0 down, held to 0..the hull's maximum (`FUN_000d4f90`, set through `FUN_000d3e40`); +0x21 up, held to 0..100; morale +2 up, held to 0..99; leaks +0x20 up, held to 0..the hull's leak limit (`FUN_000d50c0`); each cargo slot down (`FUN_000d4390` / `FUN_000d43a0`), with the good cleared at 0 (`FUN_000d4370`); provisions word +3 down, held to 0..0xffff (`FUN_000d4020`). The shooter's morale goes down by its relief, held to 0..99.
- `FUN_00014050`, fort on ship. The same, but:
  - Guns = `FUN_000d1df0` held to the fort's shot word (port +2), with the gun type from port byte +0.
  - The zone comes from `FUN_001131f0`. Normal: r < 40 is 4, < 130 is 3, < 150 is 2, < 190 is 1, and the rest is 0. Lucky: < 10 is 4, < 120 is 3, < 150 is 2, < 190 is 1, and the rest is 0.
  - The relief lowers the fort's morale byte (port +6).
- `FUN_000147b0`, ship on fort. Guns are as for ship on ship. k = clamp(((dword `0x2128c8` + 1) >> 1 + 10 − places +0x136) / 2, 2, 10). Each gun draws `FUN_001131c0`: random(255) < 140 is 4, else 0. 1.3 `0xb76b2` is the same, with the technology at `0x1a6bf0`. Used: `BattleSim.ship_on_fort` (since 2026-11-18; before, the remake left the technology out).
  - Zone 4 hits the town: random(population +0x162 / 5000 + 2) dead, counted in `0x1b4948`.
  - Zone 0 hits the fort:
    - garrison += random(`0x193798`[row][type]) + 1 (`FUN_001133d0`), where the row is clamp(places, 0, 11) and the type is the ship's gun type. Rows: 5,5,6,6 / 5,5,6,6 / 4,5,5,6 / 4,4,5,6 / 3,4,5,5 / 3,3,4,5 / 2,3,4,4 / 2,2,3,4 / 1,2,3,3 / 1,1,2,3 / 1,1,2,3 / 1,1,2,3.
    - fort damage += `0x193858`[row][type] (`FUN_00113410`). Row 0 is 99, then 3,4,5,6 / 3,4,5,6 / 3,4,5,6 / 2,3,4,5 / 2,3,4,5 / 2,2,3,4 / 2,2,3,4 / 1,2,3,3 / 1,2,3,3 / 1,1,2,3 / 1,1,2,3.
    - fort morale += random(5k) when the fort has no shot or no guns, else random(k)
    - shooter's relief += random(k + 1)
    - port byte +0x160 = 4, and `FUN_00127990` runs (the owner is told the port is attacked)
  - Applied, with the same fifth-scaling: garrison word +4 down, held to 0..800 (`FUN_000d1e80`); fort damage +0x135 up, held to 0..99; fort morale +6 up, held to 0..99; the shooter's morale down; population down by a fifth of the town total, held to 100..50000.
- `FUN_000144d0(a, b)`, ramming. Each ship adds to the other's leaks by its own leak limit: 4 or 5 gives random(2) + 2, 6 gives random(2) + 3, 8 gives random(3) + 3. Each result is held to the other ship's limit. It is called from `0x404f0` when the target is still in the fight.
- `FUN_000145e0(a, b, n)`, boarding. It runs from `0x40540` at most every 120 clock units (`+0x52` keeps the last time).
  - p = 0.25 + 0.01 × (random(50) + 0.15 × (morale a − morale b)), held to 0..1.
  - a loses 40/n × p crew and b loses 40/n × (1 − p), each held to 0.
  - a's morale rises by 33.3 × p and b's by 33.3 × (1 − p), each held to 0..99.
  - n comes from the caller's EBX. `FUN_00030c90` runs on b, and on a too when n = 1.

The remake's fort fields are these port bytes: +0 gun type, +1 guns, +2 shot word, +4 garrison word, +6 morale, +0x135 damage, +0x136 places.

The battle field:
- `DATA\BLEVELS.DAT` (text) lists 40 levels. Each has a code, a background album `pictures\bbackNN.alb` and a grid `data\bbackNN.hex`.
  - The code is the land around the fleet's sea cell, packed as 8 bits a..h. The bits run abc across the top row, then h and d for the left and right of the middle row, then gfe across the bottom row; a is the high bit. For example, level 8 (open sea) is code 0.
  - The code plays no part in the choice. `FUN_00028920` loads `DATA\\WORLDnn.lev` (`FUN_00042050`: 80 × 60 comma-separated numbers) and `FUN_000420d0` looks up the cell, x × 60 + y, counted from 0, so 29 is level 30. With no human in the battle it is 7, level 8 (1.0 `0x28c74`; 1.3 `0x497d2`, where `0x559c0` counts the human sides). Used: `BattleSim.choose_level` (since 2026-11-18). Checked against the real game: Færøyene 30, Liverpool 11, Königsberg 35 are the pictures seen. Used: `tools/decode_levels.py`, `src/data/battle_levels.json`, `BattleSim.choose_level`.
- A `.HEX` file has the magic 0xabad, the width 23 and the height 17 (words), and 391 cell bytes: 0 sea, 1 land, 4 the edge, and 2 and 3, small spots beside land. The path grid `FUN_000229a0` takes each cell's first word from the table at `0x1901d4` (14 bytes a row): 0 is free, 1..4 and 11 are blocked, so 2 and 3 sail no differently from land. 11 is a cell a ship holds for the moment (`FUN_0003e400`), put back by `FUN_0003c2e0`. Then come 21 words: 10 attacker start cells, 10 defender start cells, and the fort's cell. A cell index is row × 23 + column.
- `FUN_00021b60` lays the grid out from `0x285a4` as an offset hex grid:
  - a cell is 30 wide, and a row is 3 × 10 = 30 high
  - cell → pixel: x = column × 30 + (row & 1) × 15 − 15 − 2 (`FUN_00021dc0`), and y = row × 30 (`FUN_00021e20`)
  - the field is 690 × 510
- During a fight, every ship marks its cells 0x0b (`FUN_0003e400`), so ships path around one another.

Movement:
- A ship follows a path of cells (+0x28a6 count, +0x28a8 step, entries at +0x86a, 0x80c each). It moves in a straight line to each next cell (`FUN_0003ccd0`), one pixel at a time (`FUN_0003ea80`): a pixel along the longer of the run's two distances and its share along the other (1.3 `0x59534`..`0x59654`, the count +0x1d is the longer distance + 1), so a run down a hex side, 15 across and 30 down, is 30 steps and not 33.5. Used: `BattleSim._step_toward` (since 2026-12-03).
- Time per pixel, in clock units (60 a second): (16 − speed / 10 + w) × 2, at least 1, plus 20 for a ship that struck its flag (state 0x0c; 1.0 `0x3eae6`, 1.3 `0x594d1`). Used: `BattleSim.pixel_time`, and the 20 in `_drift` (since 2026-11-18).
  - The speed is the passage speed `FUN_0010c060`, which the remake has as `Balance.passage_speed` × 10.
  - w is `FUN_0003e750`, the wind term (see "Wind and the firing arc").
  - That time is the period, not the pace, read 2026-12-03 (1.3 `0x59470`, 1.0 `0x3eabd`..`0x3eb4b`; 1.3 divides by `0x16802c` = 0.5 where 1.0 multiplies by 2). On every pass of the battle's loop the ship's count +0x39 gets the clock less +0x35 (1.3 `0x594ab`..`0x594db`), and +0x35 is not the last pass: it is set only when a pixel is taken (`0x59531`) and when the straight run to a cell starts (`0x57d8e`). While the count holds more than the period, the period comes off it and a pixel is taken (`0x5950c`..`0x5951b`). So the count gets the whole wait since the last pixel again on each pass, 2, 4, 6 … for a pass of 2, and the pixel comes after about the root of 2 × period × pass instead of the period: at a period of 10 and a pass of 2, every 5 or 6 clock units. +0x39 is cleared only as the ship joins (`0x5754f`). The turn's count (+0x44, `0x59720`) sets its time +0x48 on every pass (`0x598d7`), so a turn is not quicker. With no human (1.3 `0x1a787c`) the ship is put at the run's end at once (`0x59689`). The pass is one screen of the visible loop (1.3 `0x556ff`..`0x55758` steps each unit once, then draws), so the pace is the machine's. The count is read from the binary; the length of a pass is not, and the remake assumes 2 clock units, 42 passes a second at the original's starting speed (`BattleSim.SAIL_PASS`). Corrected 2026-12-18 ("The battle clock"): the starting speed is 41.8 units a second, not 84, and the clock moves only on the BIOS tick, so 2 units a pass is about one pass a tick, and the pixels a second below are about half in real time; more passes a tick sail a ship faster. At that speed a full brig (period 10) then sails 15.7 field pixels a second, a corvette or frigate (14) 12.9, a galleon (18) 11.2, a fluyt (20) 10.5 and a wreck drifting with the wind (period 30) 8.4, against 8.4, 6.0, 4.7, 4.2 and 2.8 at a pixel a period. Two sightings on the real game bear on it, and neither settles it. One is a corvette at 94 pixels in 5.4 s: as field pixels, 17.4 a second, it is past what any corvette's period gives (6 at best, 14 a second) and fits the count; as screen pixels (1.5 to one; which it was is not written down) it is 11.6 field pixels a second. The other is wrecks crossing the field at about 15 pixels a second (notes/ghidra/real-game.md), at a speed level not written down. A pass of 4, tried on 2026-12-03 when the user found the battle a bit too fast, sails the brig at 12.0, the corvette at 10.5 and the wreck at 6.2: further from the wrecks and from the corvette as field pixels, about as near it as screen pixels, and the fort far deadlier to a ship sailing past (see "Losses" below). So the remake keeps 2 for the unknown, and the slowing the user asked for is its own on the speed level instead (see "The remake's screen"). Port 0x3da is read at 1.3 `0x64fea`.. and `0x6c648`..; whether the battle's draw `0x4caa0` waits on it is unread. To settle: time a ship of known sails and crew over ten cells at the starting speed on the real game. Used: `BattleSim._pixel_steps` (tests/battle_pace.gd); before, a ship took a pixel each period, about half the pace, and a brig or corvette could not sail out of a cell before the ball came down.
- The heading for firing (+0x30bd) is one of 24 directions (see "Wind and the firing arc").

Gun range by gun type (`0x190370`): 1300, 1828, 2285, 987. A unit opens fire within range × 0.074 pixels, so 96, 135, 169, 73, and a fort's range is 1.2 times more: 115, 162, 203, 88; once firing it keeps on to range × 0.111 (see "Reach" under Firing). Checked again in 1.3 on 2026-12-03: the table `0x152a9c`, 0.074 at `0x16808c` and `0x16807c`, 0.111 at `0x168078`, the 1.2 at `0x168090` and `0x168070`, and in both the holding unit's search (`0x5bf00`) and the attack command (`0x59f00`) the 1.2 is taken on the shooter's own fort byte +0x87. The distance runs from the shooter's place (+3 / +7) to the middle of the target's box (`0x50120`, `0x50140`), which is a ship's place.

Targets (`FUN_00041980`, the default command): the enemies of another nation that are still fighting (state not 0x0b, 0x0c or 0x13) and within range, sorted by distance. The nearest is taken (+0x30db). If it is abeam (`FUN_0003ef40`), the ship fires (`FUN_0003fd10`); else it turns (+1 = 8). With no enemy in range, +1 = 5 (stop). In 1.3 see "The commands in 1.3".

Each tick, the status test `FUN_00040cb0` runs for each ship in state 6:
- Fort: when `FUN_00113480` is above 0, the fort strikes (state 0x0c). `FUN_00113480` returns 5 with no places +0x136, 3 at damage +0x135 ≥ 99, 2 with garrison +4 under 15, 1 at morale +6 ≥ 99, else 0.
- Ship:
  - leaks at the limit or +0x21 above 99: sinking (state 0x15, or 0x0b with +0x343e)
  - morale above 98 or crew under the minimum: the white flag (state 0x0c)
  - command 0x12 with +1 = 5: state 0x13, which `FUN_00024d60` names a ship run aground; the escaped state is 0x0e
  - `0x1b47ec` with a human in the fight (`0x1b5a14`) gives a ship, on its timer +0x315f (1000), random(100) above 90, the leak limit (`0x40d25`..`0x40d67`). Read 2026-11-17: `FUN_00027fd0` sets `0x1b47ec` from `0x164f0(0x15, 0x17)` (`0x28274`..`0x28286`), a look-up in the program's switch table at `0x1a93f4` (a string starting with 'a'), and clears it when neither side is human (`0x282b3`). It is a test switch, not a rule of play, so it is not built.
  - The kraken, corrected 2026-11-08 (this line said `0x1b47ed` was a leak option): `FUN_00027fd0` sets `0x1b47ed` to random(500) > 490 at each battle's start (`0x27fdb`..`0x27ff2`) and clears `0x1b47ee`. With it set and `0x1b47ee` clear, a ship in state 6 whose byte +1 is not 4, at its timer +0x316f (1000, `0x3c36c`), lying at a heading of 21..3 or 9..15 (`0x40dc1`), with random(100) above 90, starts the kraken film (`0x309a0`) and gets the leak limit (`FUN_000d50c0`, `0x40e04`..`0x40e21`); `0x1b47ee` is set, so one ship a battle. The leak test then sinks it as state 0x0b while the film runs, else 0x15 (`0x40e94`..`0x40ea5`). `BattleSim._kraken`, tests/battle_kraken.gd. +1 = 4 is set by `FUN_0003ccd0` as the ship starts its straight run to the next cell, so a ship under way is never taken (`BattleSim._kraken`).
- A target that has left the fight is dropped.

Guns a crew can serve, `FUN_000d3de0`: min(guns +6, max(0, (crew − least crew) / men per gun)). Men per gun `0x190874` by type are 5, 7, 10, 13; the remake's `GUN_CREW[1..4]` and its `gun_type` are the original type + 1. A fort's guns, `FUN_000d1df0`, are min(guns +1, garrison +4 / men per gun).

The sides' controllers, `FUN_00020e80` = `FUN_00020eb0` + `FUN_000211a0` + `FUN_00021580`, run each tick (corrected 2026-12-18: the unseen loop runs them every pass, the shown loop on its 300 timer or its call; see "The battle clock"). There is one per side, built at `0x28777`: the object's +8 is the enemy's list and +0xc its own. See "The computer's tactics".

The result, `FUN_0002a620`, counts the ships out of the fight (state 0x0b, 0x0c, 0x0e, 0x13, or command 0x12) for each side. The attacker counts `0x9e774` and the defender counts `0x9e776` come from the fleets' ship totals (`FUN_000d65c0`). The result is:
- 0x65 when `0x1b493c` is set (abandoned)
- in a port battle (`0x9e778`) with every attacker out, the defender, if `FUN_0002bb90` holds
- with both sides all out:
  - the side with more ships not sunk (state not 0x0b) wins
  - 99 on a tie
- otherwise:
  - the attacker, if `FUN_0002bb90` holds
  - the defender, if every attacker is out
  - the attacker, if every defender is out
  - 100 when both +0xa54ca and +0xa54cc are set
  - else −1, and the fight goes on

The unseen loop also returns 0x66 when `0x1b1aa8` is set and every ship has been stuck for 32 ticks.

The visible loop's ending (`0x3817a`..`0x382c7`): the result is asked every pass into +0xa1a53. When it is first set, the timer +0xa20aa (period 300 on the battle clock, `0x2884a`) restarts, the speed returns to the start level `0x1b49b0`, and with no human side the fight leaves at once. Otherwise the fight runs on, asking again: a result of −1 cancels the closing, and the timer's end leaves. That is 300 units, 7.2 s at the starting speed's 41.8 units a second ("The battle clock"; 3.6 s by the old reading of 84). A port battle's side counts: FUN_000d65c0 cannot be 0 for the fort's side or the fight would end at once, and the fort itself (+0x87) is never counted out, so only `FUN_0002bb90` lets the attacker win. The remake's count of 1 for the fort gives the same results.

Sinking (`0x40e99`, `FUN_00041d60`; 1.3 `0x5b5c0`, `0x5c290`), read again 2026-12-03:
- State 0x15 sets timer +0x3135 to 50 and +0x3145 to 200. Until the timer ends the ship is drawn as a ship: the draw drops the picture only for a state read as 0x0b (`0x2cd47`).
- When it ends, the smoke stops and the sinking film starts (`FUN_00030750`, 1.3 `0x4fa00`, only in a shown battle): BANIMX chunk 8 for headings 21..2, 9 for 3..8, 11 for 9..14 and 12 for 15..20 (table `0x306e8`, 1.3 `0x4f998`), frames 0..8 at 6 a second, stopping after 9 steps, with effect 0x15, the sinking noise. The film is drawn centred on the ship while its state reads 0x0b (`0x2cea3`..`0x2cf87`).
- Then the state becomes 0x0b, or, with damage at 100 and the leaks under the limit (`FUN_0002f1d0` and not `FUN_0002f1b0`, 1.3 `0x4e990`, `0x4e970`), +0x3155 is set: the ship stays 0x15 and `FUN_0003c4d0` reads it as 0x0b. While +0x3155 is set, the first pass on which the sinking film no longer plays (its word +0x323e is 0) turns the ship 0x0b and starts its wreck film (`0x41d66`..`0x41da4`, 1.3 `0x5c296`..`0x5c2d4`, through `FUN_00030aa0`, 1.3 `0x4fd00`, its only caller). In a battle not shown no film starts, so that is the next pass.
- So a sinking ship is not out for 50 units, and the tie count, which reads the raw state, takes a wreck as afloat only while its sinking film plays. A ship that sank leaves nothing after its film; only a wreck gets the BWRACK film (see "Wrecks" under the visible battle).
- The state table (1.0 `0x3cd8c`, 1.3 `0x57db0`): 0x0b runs `FUN_00041510` when the damage is at 100 and the leaks under the limit, so only a wreck; 0x0c always runs it; 0x13 does nothing; 0x15 runs `FUN_00041d60` and nothing more, so nothing drifts while it sinks.
- `FUN_00041510` (1.3 `0x5ba70`), the drift: a unit not on a run (byte +1 not 4) takes a hex heading by the map's wind word +0x20 (table 1.3 `0x5ba44`: 0 any of six, 1 → 4, 2 → 5, 3 → 0, 4 → 0 or 1, 5 → 1, 6 → 2, 7 → 3, 8 → 3 or 4) and starts the run to that neighbour (`FUN_0003c6d0`) only when its grid byte is 0; then the move `FUN_0003e4f0` (1.3 `0x58f20`) steps at the ship's own pace, 20 more a pixel for a struck ship. The grid holds `FUN_0003e400`'s marks, which every unit puts on its cells except those in states 0x0b and 0x0e (`0x3e404`..`0x3e413`): a ship's cell stops a drift, while ships sail over the sunk and over wrecks, and wrecks drift onto one another (they heaped against a jetty on the real game, notes/ghidra/real-game.md).
- Used since 2026-12-03: `BattleSim._sinking`, `wreck`, `sink_film_frame`, `_drift`, `_sunk`, and since 2026-12-04 `_marks` for the drift and the path search (which had let a ship that sailed off hold its cell); `SeaBattle._draw_unit`, `_draw_wreck`, `sink_sheet` (tests/battle_drift.gd, and since 2026-12-04 tests/battle_outcome.gd and tests/battle_results.gd for a wreck that ends as 0x0b: it stays in its fleet and reads as damaged). Before, every ship that sank stayed on the field as a still wreck, a wreck drifted from its first moment and counted as afloat for good, a ship stopped no drift, the film began as the ship was struck and was chosen by the ship's number, and the noise came 50 units early. Also `_counts_out`, `close_tick` and `SeaBattle._step_clock` as before.

Still to read for the unseen engine:
- `FUN_00041630` (command 0x12)

The path search, read 2026-12-18 (`BattleSim._path`, `_search`, tests/battle_path.gd). A ship's +0x5e is the battle's map object (+0x9226c, made in `FUN_00027fd0` at `0x285e7`..`0x285ff`; the battle wind at its +0x20), and its table 0x1a77d0's second entry is the search: 1.0 `FUN_000229a0`, 1.3 `0xa4b60`, the same code in both, as are its tables.
- The grid (1.0 `FUN_00021b60`): the field's border cells are kind 4 (every level's 76 border cells are 4 in BLEVELS too); the neighbour offsets at +0x12 are up left, up right, right, down right, down left, left by the row's parity, as `BattleSim.hex_step`, but only bounded by 0 <= cell < width × height, not by the column.
- Every cell starts at its kind's first word (1.3 `0x15ed00` + kind × 14, `0xa4820`): 0 for open sea, 1 for kinds 1..4 and a ship's mark 0x0b, so those are never entered. The start is 3 and the goal 0 (`0xa4bb1`..`0xa4bde`), so a held or edge goal can be reached. Kinds 5..10 of the table are one-way cells; no level has them.
- Waves from 100 up (`0xa4b72`, +1 a wave at `0xa4c05`) take each listed cell whose mark is at most the wave, the rest wait for a later wave (`0xa49e7`). A taken cell gives each neighbour its own mark (100 for the start) plus the wind row's step (1.3 `0x15eda8` + wind × 12 + direction × 2: 1000 straight into the wind, wind 1 → up right, 2 right, 3 down right, 5 down left, 6 left, 7 up left; 0, 4 and 8 none) plus the neighbour kind's step (1 for sea); an unmarked neighbour is listed, a marked one only lowered (`0xa48a5`..`0xa4994`). A 0 ends a list, so cell 0 never spreads. The fill runs until no cell is new.
- The way back (`0xa4a20`): from the goal, each time to the neighbour with the smallest positive drop; a tie goes to the later direction while the mixed word is even, which then becomes 2 × itself + best drop × the last neighbour's drop + the cell + the parity (`0xa4b2e`..`0xa4b41`). The step's direction word (`0x15ee14`: 3, 4, 5, 0, 1, 2, the reverse) is kept with each cell.
- No way when the goal is unreached, the start is the goal, or the goal's kind is 1, 2 or 3 with the object's +0x22 clear (`0xa4c2b`..`0xa4c56`). +0x22 is cleared at the object's making (`FUN_00022580`); no setter was found.
- `FUN_0003c6d0` (orders, chasing a target `FUN_0003fb60`, `FUN_0003f7c0`) searches twice: with every ship's mark lifted (the list at the grid's +0x5ec), then marked again (`FUN_0003e400`); it keeps the marked way unless that is more than twice as long or missing, then the free way. A way stopped by a ship's cell (0x14) is searched again on the marked grid alone (`FUN_0003e1d0` → `FUN_0003cc10`).
- The remake: as above, and since 2026-12-18 it refuses a goal of kind 1, 2 or 3 too (`BattleSim._search`). Before, a goal on land got a way to its side, the remake's own rule for the fort's land cell; the original needs no such rule, as the join opens the fort's cell (below). The remake's `_path` leaves the goal off without onto, so a chase ends beside its target, as the original's stops before a cell another unit holds (`0x58c90`, +1 = 0x14).

The chase and the approach to a fort, read in 1.3 on 2026-12-18 (`BattleSim._open_under`, `_search`, `_in_reach`, `_run_on`; tests/battle_fort_approach.gd, tools/fort_attack.gd):
- Order 5 from the controller: `0xa58b0` (1.0 `FUN_00021580`) calls slot +0x50 of the entry's vtable `0x1728a8` (set at `0x5105f` into entry +0x3d). Its slots: +0x48 `0x50d80` (sail to a cell, ships only; no controller code calls it), +0x4c `0x50de0` (→ `0x5a0f0`, command 3), +0x50 `0x50e50` (→ `0x5a0c0`, with no fort guard, so the fort takes order 5 too), +0x54 `0x50e80` (→ `0x5a2e0`, guard), +0x5c `0x50ec0` (→ `0x5a250`, board), +0x60 `0x50f00` (→ `0x5a2a0`, ram), +0x64 `0x50e20` (→ `0x5a140`, flee). The thunks pass the target entry's ship index (+0x30e7).
- `0x5a0c0` (1.0 `FUN_0003f710`): unless the command is 0x12, or already 1 at this target, the command becomes 1, the target +0x30db, and `0x5a100` runs.
- `0x5a100`, the stop: the way is cleared (+0x28a8, +0x28a6 = 0), `0x576a0` sets +0x28b2 to 9999, and a ship whose +0x3c is 1 gets +1 = 5 (`0x5a12b`). +0x3c is the hull byte (above), and 1 is the corvette, so only a corvette halts at once; another hull keeps its course byte, and one under way (+1 = 4) sails on to the end of its run. The TODO had read this test as "in a port battle".
- The attack `0x59f00` is called only from `0x57e79` and `0x58a79`, both with DL = 1, so it always runs the chase, with chop(R′ × 0.074) (`0x5a000`..`0x5a019`, `0x16807c` = 0.074; R′ a fort's chop(R × 1.2)).
- The chase `0x5a3b0` (1.0 `FUN_0003fb60`): the gap runs from the ship's point to the middle of the target's box. Under the range it runs `0x5a100` (`0x5a449`: `cmp edx, gap; jle` past it, so not at a gap equal to the range). At or under the range it returns 1 (`0x5a460`, `0x5a51b`: `jge`), so a gap equal to the reach is in reach (the remake had `<`) but the way is kept: a ship sailing a way (+1 = 2 or 4) sails on, as the attack turns only +1 = 5 (`0x5a026`..`0x5a03e`), unless it lies abeam; one with no way turns and fires. Under way (+1 = 4) it returns 1 or 0 at once, with no search (`0x5a456` → `0x5a51b`). Beyond it: +1 8 becomes 5; with a way, the way's last cell (+0x874) becomes the target's cell +0x94; with none and +0x30d7 under 2, `0x57790` searches to the middle of the target's box (`0x5a4d1`..`0x5a50b`) and it returns 0.
- Back in the attack with 1: +1 = 5 and not abeam turns (+1 = 8); abeam it is +1 = 5, and abeam (or a fort) engages, `0x5a530` (`0x5a026`..`0x5a086`). So a ship under way (+1 = 4) that lies abeam stops and fires there; one that does not sails its run to the end.
- The box: +0x4dc7 / +0x4dcb its corner, +0x4dcf / +0x4dd3 its size; `0x50120` / `0x50140` give corner + size / 2. The join sets the size (`0x4bf05`..`0x4bf6f`: BSHIPS `0x346708` frame hull × 24 for a ship, BFORTX `0x3482ec` frame 0 for the fort) and the corner (`0x4c0f5`..`0x4c178`, point less half the same frame), and `0x4eb40`, the only writer of the corner, runs again in the fort's draw (`0x4cff0`..`0x4d05e`, point less half its frame) and on every unseen pass for every unit (`0x51223`..`0x51304`, point less half the battle's +0x134 / +0x132, BSHIPS frame 0, `0x4998c`..`0x499ab`). `0x452f0` / `0x45360` give 0 for an album not loaded (`0x44f20`), and BSHIPS and BFORTX are loaded only by the info screen `0x47b70` (`0x47fd6`, `0x48125`; 1.0 `FUN_00026db0`), which runs only with a human side. So in both games the middle is the unit's point: the chase aims at the fort's own point and searches for the fort's own cell.
- The join `0x4be60` (1.0 `FUN_0002b710`) clears the grid byte under each unit's point (`0x4bfba`..`0x4bfd3`: `0xa40b0`, then byte 0 at the grid +0xa). The fort is placed by `0x4bd60` on the map's list 2 (`0xa4650`, the level's fort cell) at the cell's corner (`0xa3fd0`, `0xa4010`), so its land cell becomes open sea for the fight. The search reads the same bytes: the search object's +0 is the grid object (`0xa4740`, made at `0x4920c`..`0x4922b` with vtable `0x172ce8`, whose +4 is `0xa4b60`), and its goal test reads [+0] +0xa (`0xa4c36`). So the refusal of a land goal never meets the fort's cell, and both of `0x57790`'s searches find a way to it. The remake does this since 2026-12-18 (`BattleSim._open_under`, on the fight's own copy of the level).
- `0x57790` (1.0 `FUN_0003c6d0`), read again: the goal is the cell at the point (`0xa40b0`); the start is the cell the ship is sailing into (+0x90 of the ship), or the last way's first cell. Marks lifted (`0x573e0`), the free search; every unit marks again (`0x58e90`); the free way is kept aside (+0x209a); the marked search; if the marked way is more than twice the free one the free one comes back (`0x57ac4`), so a missing free way wins too. With no way +1 = 7 and the free search runs once more (`0x57b0e`..`0x57bbf`); with one +1 = 2 unless 4. +0x28a6 goes up either way (`0x57c16`), and `0x57670` runs when this is the current way.
- The pass `0x58f20`: +1 = 2 runs `0x58ae0`; 4 the pixel step `0x59470`; 5 makes a command 0 into 5; 7 searches again (`0x57c40`) on the timer +0x30c3 / +0x30c7 and nothing else, so a ship with no way waits; 9 in state 6 fires; 0x14 searches again and after 20 tries steps over the cell (`0x59006`..`0x59046`).
- `0x58ae0` (arrival, +1 = 2; not for a fort, `0x58af7`): `0x58c90` tests the next cell (+1 = 0x14 when another unit holds it); the way's index +0x86a counts down to its goal; with the way spent it is +1 = 5 and `0x5a100` (`0x58c01`..`0x58c07`), else +0x90 becomes the next cell and the run starts (`0x57670`, `0x57d00`, `0x596b0`).
- So against a fort the computer's ships sail a way to the fort's cell and stop at the first point within chop(R × 0.074): a corvette there at once, other hulls at the end of the run they are on, unless abeam. With no human side a run ends in the pass it starts (`0x59689`), so no ship is under way at the test and every hull stops on the first cell under its reach, as the remake had it (a cell exactly at the reach is sailed past, see the chase above). The DOSBox Dublin run fits: Flåte A (save 2) carries gun type 2 on seven galleons (reach 169), type 1 on the eighth, the frigate and the corvette (135), and type 0 on the fluyt Deliverance (96); the remake's same fight seen now brings the fluyt to 84 and the others 0 to 35 pixels inside their reach (closest median 150), where every ship had stopped 1 inside it (95, 134, 168; `tools/fort_attack.gd seen`, 8 seeds).
- The remake's own: a new order while under way (`0x5a0c0` → `0x5a100`) lets a non-corvette finish its run in the original and then plan from +0x90; the remake plans at once from the cell nearest its point.

The remake's unseen engine, `BattleSim` (src/sim/battle_sim.gd):
- It follows the above for the levels, start cells, hits, intervals, ranges, volleys (5 at most for a fort, one for a ship; the first ball's flight, a pixel a clock unit), the cell a volley falls on, the pace under sail (`_pixel_steps`), the status test, the fort test, the sinking and the drift, the result, ramming and boarding.
- What it does not have:
  - Its path search follows the original's since 2026-12-18 (above).
  - The shown fight's clock steps by 2 a pass, an assumed pass ("The battle clock"); the unseen fight's moves by level 21's 72 or 97 on one pass in 40. A fight runs until it settles, as the original's without `-bto` (the remake's 20-minute limit was dropped on 2026-12-20, issue #15).
  - The result names the side that won, not the nation number.
- The ship field `morale` is the record's +2, and the port gets `fort_morale` (+6). Both start at 0.
- With no human in the fight (read in 1.3 2026-12-18; `BattleSim.unseen`, tests/battle_outcome.gd). `0x48f57` counts the human sides (`0x559c0`); with none, `0x48f7f` sets `0x1a7880` (1.0 `0x1b1aa0`, no screens) and `0x1a787c` together, and `0x48f8b` takes the clock factor `0x1a7900` from `0x1a7ae8`, the speed table's last entry (`0x1a7a94` + level × 4, level 21, filled at run time; not 0.0 as an earlier note had it). So the unseen fight runs on the clock at the top speed. `0x1a787c` changes three things:
  - A straight run ends the pass it starts: the run's start (`0x57d99`) runs the pixel step `0x59470` at once, and there `0x594fc` jumps to `0x59689`, which puts the ship at the run's end (+0xb, +0xf into +3, +7), marks it arrived (+1 = 2) and clears +0x30d7, so the ship's step `0x57de0` is not run again: one cell a pass. Wrecks drift and fleeing ships leave the same way.
  - A turn is made at once: `0x59758` sets the turn count past its step, and `0x597e0` sets the heading +0x30bd to the aim mod 24.
  - No ball flies: the gun smoke and ball sprites are made only with `0x1a7880` clear (`0x4f893`, `0x4f90a`), so the landing test (`0x5a8d0`, the sprite's byte at +0x24) finds none in the air and the volley lands on the next pass.
  - Also `0x1e990`, the sprite stepper, steps a frame on every call when the flag is set; with no sprites made, it changes nothing in the fight.
  - The remake: `BattleSim.unseen` (no side `"player"` and no parked hot-seat human, `BattleSim.is_human`) makes `_pixel_steps` give a whole run and `_sail_to` stop after one cell, `_turn` turn at once, and `_broadside` land the volley a `CLOCK_STEP` later. The original's pass, in clock units, is the machine's: 72 or 97 on the one pass in a tick that sees the BIOS tick and 0 on the rest; the remake moves its clock on one pass in `UNSEEN_PASSES` (40), and the results are the same from 10 passes a tick up ("The battle clock").

The outcome, `FUN_00029450(battle)`, after the result +0xa1a53:
- It clears both fleets' path ends (+0x1cc / +0x1cd) and compacts their ships (`FUN_000d51d0`).
- A port battle the attacker wins first calls `FUN_00109ad0` and keeps `FUN_0012b6e0` in `0x1b4940`.
- With a nation as the result (under 99), the winner nation, winner fleet, loser nation and loser fleet go to esp+0x768, +0x748, +0x76c and +0x780.
  - In a fleet battle, a copy of the loser fleet's record without its ships (its place, path and order bytes +0x24b..+0x263) is kept as the template for a prize fleet.
  - The first loser ship in state 0x0e (sailed off the field's edge, `FUN_0003cfc0`) puts the loser fleet at sea (+0x24c = 0).
  - Every ship with leaks at the limit or +0x21 at 100 or more loses its crew, shot, guns and provisions (`FUN_000d3e40`, `FUN_000d39c0`, `FUN_000d3c60`, `FUN_000d4020` with 0). With leaks at the limit it also loses both cargo slots (`FUN_000d43a0`).
  - `FUN_0002bc40(loser)` is the battle's closing display (it frees the battle's pictures and draws the markers).
  - A port battle won by the attacker:
    - the port's owner +0x13a becomes the attacker
    - the ordered places +0x137 drop to the built ones +0x136 (`FUN_000d1350`)
    - the population +0x162 becomes clamp(population × 2 / 3, 100, 50000)
  - In a port battle with the fort beaten at 3 (damage 99, `FUN_00113480`), the fort is ruined (`FUN_000d12b0`): repair flag +0x138 cleared, damage 99, ordered places 0, guns +1, shot +2 and garrison +4 all 0. `FUN_000d25c0`(port, 5 for a town's port, else 0) runs after that, when `0x1b1a98` is set (`FUN_000305e0`, the broadside's sound, sets it: a shot was fired) or +0xa54c6 (a defender came out), each only while the port-battle flag +0x9e778 is set; both defence paths (`FUN_0002dcb0`, `FUN_0002e270`) clear +0x9e778, so in effect it is a port battle with no defender in which a shot was fired, won or lost (1.0 `0x29a3a`; 1.3 `0x4a504`, flag `0x1a7878`, the close `0x13900`). Used: `BattleSim.fired`, `BattleOutcome.apply` (since 2026-11-18).
  - Each ship in the battle:
    - A loser ship in state 0x0e is set aside and leaves the loser fleet.
    - Otherwise it is booked in the war record `0x211f40` with its value (`FUN_000d5140`) when it sank, or when it struck or was beaten and is not on the winning side (`FUN_000db450` and `FUN_000db710`). The tables are [nation][nation][hull] pairs of count and value at +0xa0 and +0x320; `FUN_000db520` / `FUN_000db7e0` take a booking back. The two functions are the halves of one booking (the winner's +0xa0 table, the loser's +0x320), called together once a ship (`0x29b91`..`0x29dd9`): a wreck of either side (leaks at the limit or damage 100), or a ship of the losing side for which `0x29c5b` holds (state 0x13 or morale +2 ≥ 99) or that is under its least crew; a ship that sailed off (0x0e) is set aside unbooked. Every ship given back after the prize is unbooked once (`0x2a0d5`). 1.3 calls the same test as `0x4e9b0` from `0x4a668`. Used: `BattleOutcome.apply` (since 2026-11-18; before, a beaten wreck was booked as sunk and again as taken, and struck ships against a fort not at all), with `BattleOutcome.BOOKED` so a ship given back is unbooked under the remake's own kind ("sunk" or "taken").
    - It leaves its fleet (`FUN_000d3830`) with leaks at the limit, and in a port battle also at +0x21 above 99 when it is on the winning side.
    - Morale above 80 becomes 80.
  - Every ship left in the loser fleet is then taken out of it.
    - In a fleet battle the transfer screen opens (`FUN_00091d10`, size 0x25f3, then `FUN_00095ce0(template, loser, winner)`). The handbook (2, 5.3) has the winner take the ships it wants from the "Prise" fleet. For a computer winner `FUN_00095ce0` calls `FUN_00117430`, read below under "The prize".
    - The ships not taken go back to the loser fleet, and their bookings are taken back (`FUN_000db520`, `FUN_000db7e0`).
    - In a port battle they are simply lost.
  - The ships set aside in state 0x0e return to the loser fleet's free slots.
- On a draw (99) or an agreed retreat (100), each sunk ship (state 0x0b) is booked by its nation.
- On 0x65 (abandoned) at a port, the port goes to the attacker as above.
- Finally, a pirate fleet's +0x256 (the nation it serves) is checked against both sides. It may change (`FUN_00109ad0`, `FUN_00085b80`, `FUN_00085c60`) and becomes 4 when it fought its own master.

The remake's outcome (`BattleOutcome.apply`):
- It follows the above.
- The ships left in the loser fleet go through the transfer step (see "The prize").
- Its war record keeps, by nation and opponent, the count and value of ships sunk and taken. The value is `Planner.ship_value`, which is `FUN_000d5140`.
- The categories of `FUN_000db9d0`, read 2026-11-17: 12 dwords a nation at `0x211f40` + nation × 0x30 + 0x820, 0..5 gains and 6..11 the matching losses: the battle booking `0x39100` writes 0/6 and 1/7 (a port taken or lost), the plunder 0 and 3 to the attacker, 6 and 9 to the owner, a burned site 8 and 11. The rank's won/lost totals are a separate five-a-nation table whose writers (1.3 `0x192b0`, `0x192e0`, `0x19350`, `0x19380`; 1.0 `FUN_000db330`, `FUN_000db3a0`) are never called, so the score's B is 1 (read 2026-11-17; see "Rank and score").

The pre-battle screen, `FUN_00026db0` (handbook 2, 5.1):
- The background is `pictures\bintro.pic` (0x19bc02), and the screen takes its palette from it.
- The chart is drawn scaled by `FUN_00083970(0x2131a8, 190, 24, 260, 192)` into the frame painted on the picture.
- The blinking mark is BANIMX (`anim\banimx.alb`, object `0x1b3e4c`) chunk 4, 10 frames of 15 × 15, at the battle's place. It is placed at x × 260 / 640 and y × 192 / 480 (`FUN_001024b0`).
- Two boards, BPANELX (`0x1b3c70`) chunk 1 (234 × 249), sit at (50, 218) for the attacker and (370, 218) for the defender. On each board:
  - the flag (`FUN_000b84a0`) at +184, +35
  - the name (`FUN_000b7670`) at +17, +29
  - GSECT frame 1, the hold without arrows (`FUN_000b17c0` with 1), at +0, +52
- A port defender shows its fort instead: the name (`FUN_000b7940`) and GSECT frame 2 (`FUN_000b48f0`) when `FUN_000d1220` says it has a fort. Without one it shows "keine Festung vorhanden" (0x19bc16) at (385, 305) (`FUN_0012a050`).
- After the drawing come the nations' speech, `FUN_0013af70` for each nation present.
- The remake builds it in src/view/map/battle_intro.gd (tests/battle_intro.gd), with assets/battle/intro.png, panel.png, mark.png, hold.png and fort_hold.png, all decoded with the BINTRO palette.
  - It is scaled to the window's height.
  - A click fights the battle with the unseen engine (`World.fight_battle`), and a report gives the winner.
  - Built since (2026-11-04): the result box `FUN_00038a40` and the AUSWERTUNG `FUN_00024230` (src/view/battle/battle_results.gd), and the battle speech (`Voices.battle_line`). Before them the report after the battle used `TEXT\GEFECHT.TXT`'s lines instead ([fleet has won], [fleet has lost], [harbour has won], [harbour has lost], [fleet has won against fort], [unentschieden], [keine festung]), then the AUSWERTUNG words for each of the player's ships ([ship successful], [ship damage], [ship sinked], [sailors demoralisiert], [ship has no sailors]).
- GEFECHT.TXT also names one thing the remake does not have yet:
  - running aground ([ship on sandbank])
- A player win at sea: the fleet transfer opens with the beaten fleet as "Prise", and what is left there goes back (see "The prize").

Build order (item 19 in order.md):
1. The ship state and the unseen engine: movement, firing, damage, surrender (the white flag), boarding, ramming, fleeing, and the result. Then computer fleets can fight one another, and war fleets can sail.
2. The outcome `FUN_00029450`: captured and sunk ships, ports changing hands, population, the war record (`0x211f40`), news.
3. The pre-battle screens `FUN_00026db0`.
4. The visible battle `FUN_00032510`: BBACK backgrounds and palettes, BSHIPS, BFORTX, BPANELX, BMENUX, BEREIGX, BWRACK and GEFECHT.TXT. The command symbols, the selection frame, the truce flags, the speed arrows and the Computerkampf switch, as the handbook (2, 5) describes.

## The battle clock (1.3, read 2026-12-18)

The length of a pass in clock units, and the exchange of fire read again against `BattleSim`. Addresses are 1.3's.

The clock, `0x46c70` (1.0 `FUN_00025ce0`):
- It reads the time as t = chop(clock() / 100.0 × 60.0) sixtieths (`0x167996` 100.0f, `0x16799a` 60.0), and the clock `0x1a78fc` becomes chop(float32(clock) + (t − the last t) × [`0x1a7900`]), chop being `0x938a0` (frndint, truncating). It does not move while `0x1a7908` is set (set at `0x46b10` and `0x55411`, cleared at `0x46b26`, `0x490e1` and `0x55468`).
- clock() is Watcom's: `0xafa00` → `0x101966` (hundredths since the start, wrapping at 0x83d600) → `0x101900`, int 21h AH = 2Ch, DOS's time of day. DOS's time moves only on the BIOS tick, 1193182 / 65536 = 18.2065 Hz. So each tick brings 3 or 4 sixtieths (about 29.55 % are 4), and the passes between ticks bring none.
- The speed scale `0x1a7900` is one of 22 levels. `0x565f0` fills `0x1a7a94` with float32(i^5 × float32(30 / 22^5) + 0.5) for i = 0..21. The start is the last level under 1.0, level 9, kept in `0x1a7aec` and `0x1a7af0`.
- So the clock moves by chop(3 × scale) or chop(4 × scale) once a tick:
  - level 8 (0.6907): always 2, 36.4 units a second;
  - level 9 (0.8437): 2 or 3, 41.8 units a second;
  - level 10: about 60 units a second;
  - level 21 (24.274): 72 or 97, about 79.4 a tick.
- The notes had this as hundredths × the scale, 84 units a second at level 9 and 69 at level 8. That was a misreading: the hundredths are made sixtieths first, and only whole sixtieths count. The remake's view ran at 84 units a second until this date, so the shown battle now runs at half its old pace in real time.
- So the shown battle steps about 18 times a second, and 1.3 draws each ship where the last step left it: ships move in jumps. The remake keeps the steps and, with "Seiling i slag: jevn" on the Innstillinger board (the owner's choice, issue #33, 2026-12-19; `RemakeOptions.battle_smooth`, on by default), draws each ship on its way from where it stood before the last steps to where it stands, by the time since them over the time between the two before (`SeaBattle.drawn_at`, about one step behind). "rykkvis" is the original's. Only the drawing: clicks, menus and the fight go by where the ships stand; a mirror (an online guest) draws where they stand. tests/battle_smooth.gd.
- The writers of `0x1a7900`:
  - `0x48e0f`: the start level.
  - `0x48f90`: with no human side, level 21 from `0x1a7ae8`.
  - `0x554d8` and `0x55541`: '+' (0x2b) and '−' (0x2d).
  - `0x555d1` and `0x55648`: the speed arrows.
  - `0x558bc`: a result brings back the start level from `0x1a7af0`.
- The writers of the clock `0x1a78fc`: `0x46d34` (the clock itself), `0x490e8` (the reset at the start) and `0x55430` (step mode, below).

The unseen loop, `0x510a0`, waits on nothing and draws nothing. On every pass:
- the attacker's controller runs (`0xa51c0` on +0x9e74a, `0x51188`), then the defender's (+0x9e74e, `0x51193`);
- then the map `0x573e0` and the ships `0x57de0` run.

So a pass is 72 or 97 units on the one pass in a tick that sees the tick, and 0 on the rest. The number of passes in a tick is the machine's.

The end 0x66 for a stuck fight is tested only with `0x1a7888` set. Only the `-bto` switch sets it (`0x105d6`, string at `0x166705`, not in the handbook). The remake had a 20-minute limit of its own (`BattleSim.CLOCK_LIMIT`), a guard against a fight that never ends; at the owner's word it was dropped on 2026-12-20 (issue #15), so the remake has no 0x66 either.

The shown loop (`0x51420`..`0x55ac0`; the units are stepped at `0x556ff`..`0x55758`) runs the controllers at `0x55658`..`0x556b2` when either of these holds:
- the timer +0x9e756 comes round. Its period is 300 on the battle clock (`0x49462`, through `0x1cb10`), and `0x1cb50` returns the whole periods since it was last asked and keeps the rest;
- the call +0x9e766 is above 2.

When they run, the call drops by 2 (`0x5567e`; this can take it below 0). The attacker's controller runs if +0x9e754 is set, then the defender's if +0x9e752 is set: the Computerkampf flags, set up by `0x4b850`. The test also needs [ebp − 0x42]; that is set to 1 at the start (`0x51d13`) and by every menu order, and is never cleared.
- The call at the start (`0x51ced`..`0x51d31`) is 1, plus 1 with both Computerkampf flags on, plus 1 when `0x559c0` counts one human side in a port battle (+0x9e778).
- Each order from the battle's menus adds to it. The anchor (`0x5342d`; keys `0x5464a`) and the shield (`0x53505`; `0x54722`) add 1 for every ship that takes them. Sail and the flag (`0x536dd`; `0x54c41`), a route's point (`0x537ba`; `0x54d16`) and the sword, grapple and ram (`0x53a4d`; `0x55087`) add 1 in all, however many ships are in hand (`Commands.BattleOrder.calls`; until 2026-12-31 the remake added 1 a ship for all). The controllers' own commands add nothing; every writer is in the shown loop.
- Turning Computerkampf on adds a whole period to the timer (`0x52531`..`0x52543`), so the controllers run on the next pass.
- The remake had run them every 30 clock units, and the notes said every tick.

Step mode (`0x55401`..`0x55468`) runs on every pass after the loop has marked the whole 640 × 480 screen for redrawing (`0x553fc` → `0x944f0`, which only adds the rectangle to a list). No switch gates it:
- The key 'y' (0x79) holds real time (`0x1a7908` = 1) and turns step mode on. In step mode each pass adds 1 to the clock (`0x55430`). The key is read only in the split-screen branch (see the timing below).
- 'g' (0x67) takes the time afresh (`0x1a790c`) and lets go of the hold.

Port 0x3da, the retrace:
- It is read at `0x64fe0` and `0x65020`, which nothing calls (no E8, E9 or stored pointer), and in `0x6c080`, `0x6c690`, `0x6c800`, `0x6c880` and `0x6cd50`, the palette functions. `-nrc` turns the waits off (`0x15e741`).
- Following E8 calls back four levels from all of these reaches the shown loop only in three places:
  - the 'p' key (0x70, `0x55478` → `0x6eea0`);
  - the message poll `0x7b900` (`0x5541a`, every pass), and only in its branch under `0x15e750`;
  - the loop's own end `0x559f0`, which calls the palette functions (`0x55a06`, `0x55a27`, `0x55a9f`).
- So no retrace wait was found on a pass. Indirect calls were not followed. The pass rate is then the machine's (the work of a pass and the screen copy), and it would move with DOSBox's cycles.

The first volley:
- A unit's last shot +0x30eb starts at −1 (`0x574b3`).
- The engage `0x5a530` (with guns to serve it sets +1 = 9) turns −1 into clock − interval × 60 (`0x5a59a`..`0x5a5bb`), so the first volley comes on the pass it engages.
- The remake had used 0 as "never fired". At 30 or 40 unseen passes a tick, with the clock standing still between ticks, that let a unit fire on every pass while the clock was still 0, and fights ended at clock 0 to 231. It now uses −1 as the original does.

Read again and the same in the remake:
- The interval `0x4f7e0`: b = 6, 7, 8 or 9 by gun type, then b / 2 + (99 − morale) × (b / 2) / 99, and a third of that for a fort.
- The broadside `0x5a5d0`:
  - It fires when clock − last ≥ interval × 60, and the time is taken first (`0x5a6ac`).
  - A ship with a volley in the air (+0x30f3) then fires nothing.
  - A ship fires half its guns.
  - The shot and gun test is at `0x5a6e3`..`0x5a6f3`.
- The launch `0x5a770` and the landing `0x5a8d0` take one slot a pass. A volley hits only while the target's +0x94 is still the cell kept at the shot and `0x4e5e0` returns 1, meaning the target is in the fight.
- The zones:
  - `0xb0110`, a ship on the fort: random(255) < 140 is the town, 55 %.
  - `0xb0140`, the fort: 40, 130, 150, 190; when lucky 10, 120, 150, 190.
  - `0xb0230`.
  - random `0x84570` gives 0..n − 1.
- The fort on a ship `0xb6f40`: the leaks are scaled as max(t × 20 / 100, min(t, 1)), so any ball in zone 3 makes at least one leak.
- The fort beaten `0xb03d0`: 5, 3, 2, 1. The attacker's win test is `0x4c2d0`. The leak limits are `0x14f70` → `0x1521cc`: 4, 5, 6, 6, 8.
- The side word's pirate bits, 1.3 `0xa51f0` (1.0 `FUN_00020eb0`): the word gets 0x1f when the side's +0x2a (pirate) and +0x2c (attacker) are both set, and 0x1c when +0x2a and +0x2e (defender) are set and it has one of 0x10, 8 or 4. So a pirate attacker's word is 0xdf, as `BattleSim.side_word` has it. The rows the word picks (`SIDE_ROWS`, the flee masks) were not read again in 1.3.

The remake since 2026-12-18:
- `BattleSim.TICK_HZ`, `speed_scale`, `tick_units`, `Pace`, `TOP_LEVEL`, `UNSEEN_PASSES` (40), `CONTROL_PERIOD`, `wake`, `_start_wake`, `control_soon`, and the −1 first shot.
- `SeaBattle` and `BattleHost` take the clock from `BattleSim.Pace`: whole BIOS ticks of real time at the speed level.
- The unseen fight moves its clock by level 21's 72 or 97 on one pass in `unseen_passes`.
- The shown fight still steps 2 units a pass (`CLOCK_STEP`, `SAIL_PASS`), about 1 pass a tick. `seen_passes` (tools only) gives it the tick model: the clock moves by `tick_units` at `seen_level` on one pass in that many, `_turn` adds the pass's change (`0x59752`: +0x44 gains the clock less +0x48, which is set every call at `0x598dc`), and `_pixel_steps` tests the last pass instead of the clock.
- The menu order (`Commands.BattleOrder`) raises the call; Computerkampf on (`BattleAuto`) brings the timer round.
- Tests: tests/battle_clock.gd, and the computer truce in tests/sea_battle.gd now waits for the 300 timer.

`tools/fort_attack.gd` (8 seeds; ships out, the fort's damage, garrison and shot after, the clock, as means):
- Before (the base tree, 2 units a pass):
  - "james13": attacker 0 of 8, 3.0 out, 19.9, 101.2, 497.9, clock 2507.
  - "james": 0 of 8, 4.0 out, 31.4, 122.0, 169.4.
  - "dublin": 8 of 8, 4.9 out, 99, 147.8, 658.6.
  - "seen": 1 of 8, 9.9 out, 89.8, 156.0, 211.8, clock 6859.
- After, unseen at 40 passes a tick:
  - "james13": 0 of 8, 3.0 out, 23.2, 98.9, 498.2, clock 3279.
  - "james": 0 of 8, 33.9, 119.6, 175.8.
  - "dublin": 8 of 8, 2.9 to 3.0 out, garrison 141 to 145, shot about 760, clock about 2440.
- The unseen results are the same from 10 passes a tick up. At 1 and 3 passes a tick, "dublin" still wins 8 of 8 and "james13" loses 0 of 8.
- "seen" with the game's 2 units a pass: 2 of 8, 9.8 out, 89.4, 157.6, 220.9, clock 6792.
- "seen" with `seen_passes` at level 9:

  | Passes a tick | Won | Ships out | Fort damage | Clock |
  |---|---|---|---|---|
  | 1 | 0 of 8 | 10.0 | 78.2 | 6922 |
  | 2 | 2 of 8 | 9.6 | 91.2 | 6698 |
  | 3 | 7 of 8 | 7.1 | 98.8 | 5238 |
  | 4 | 6 of 8 | 7.8 | 98.1 | 5532 |
  | 8 | 8 of 8 | 6.9 | 99.0 | 4778 |
  | 16 | 8 of 8 | 6.2 | 99.0 | 4014 (32 the same) |

  The shown fight turns on the machine's passes a tick, because a ship's count gains the whole time since its last pixel on every pass (see the time per pixel above). The original's DOSBox fight was won in about two minutes (about 5000 units at level 9) with five ships out. That fits 3 passes a tick or more, and not the remake's 2 units a pass.

The original's own Fort James fight, from the 10-year trace's saves (`.shots/dosbox/hist10`):
- The fort is the 8 bytes before "Ft. James": gun type 2, 3 guns, 562 shot, 119 men, morale 0. The first byte is the gun type: Portsmouth's is 2, as `worlds.json` has it; Fort James's starts at 1 there. The eighth byte, 8, is not the places (Dublin 7, Portsmouth 0, Lissabon 15).
- The places are +0x136. Read 2026-12-20 (#15) from the 1.0 reader `FUN_00165120`. A port is saved field by field: +0xd1 (50 bytes) first, then the fort's +0..+7, the name +8, and on to +0x22 (24 bytes). Then +0x3a, +0x6d and +0x9f (50 each), so +0x6c is not saved. Then +0x135 the fort's damage, +0x136 the places, and so on to the owner +0x13a. So in the decoded save the damage is the byte 200 after the name and the places the byte 201. Fort James has 3 places in every save of the trace, the same as its guns. Its damage is 0 at m35, 31 at m36 after the fight, and 68 at m38. The neutral forts differ from `worlds.json` in the trace's first save: the forts are rolled for each game (`PortRoll`).
- At month 25 (m35) the pirates' fleet 0 holds:
  - the corvette Charleston: 114 men, morale 3, stores 861, gun type 0, 14 guns, 350 shot;
  - the frigate Antoinette: 174 men, morale 3, stores 2835, gun type 0, 20 guns, 500 shot;
  - the brig Saint Marie: 56 men, morale 3, stores 571, gun type 0, 6 guns, 150 shot.
- At month 26 (m36) that fleet is empty and none of the three names is left in the save. The fort has 499 shot and 91 men (21 volleys, 28 men lost).
- The fort has 427 shot and 63 men at m37, 355 and 33 at m38, and 335 and 60 at m41, when the pirates have a new fleet: the corvette St. Malo and the brig Hermine.
- So the original's pirates lost the whole fleet in each of the first attacks, as the remake's do. The remake's "james13" has the same three ships against the same fort, at Fort James with gun type 2. With the places taken as 6 it lost all three with 64 shot fired against the original's 63, but with 20 men lost against 28 and fort damage 23 against 31. With the save's 3 places (2026-12-20, #15) the means of 8 seeds are fort damage 31.0, garrison 91.6 and shot 498.6, against the original's 31, 91 and 499. That is one fight of the original's against 8 seeds.
- With no human side the field is always level 8, the open sea (`0x497d2`), so the port only lends its fort. "dublin" and "james" take port 0 of chart 0, Portsmouth, with their own fort figures, which is the same fight.

The shown loop's passes a tick, timed in DOSBox-X on 2026-12-20 (issue #15). The Dublin battle came from the staged save 2 (`.shots/dosbox/keep/t8/dublin585.sav`), with Lydeffekter on.
- 'y', 'g', '+' and '−' read the key word `0x34e688` (`0x55401`, `0x55436`, `0x554af`, `0x554fc`), but only in the split-screen branch. `0x53261` is `cmp word [obj+0x9e76c], 0; je 0x5546f`, and +0x9e76c is the keyboard human's split-screen flag, so in a battle with one human the keys do nothing.
- So for the measurement two code bytes were patched in memory (DOSBox-X `SM`; linear = 1.3 address + 0x1f2000):
  - the jne at linear `0x247408` (`75 10`) became `90 90`;
  - the je at `0x53269` (linear `0x24526b`, rel `00 22 00 00`) was sent to `0x55401` (`92 21 00 00`).
  After that the clock (`0x1a78fc`) gains 1 a pass and the pause flag `0x1a7908` reads 1. Both were restored afterwards.
- The clock was read twice, about 20 s apart, through the battle object's pointer (`0x1a7a90`). Passes a tick = (units ÷ seconds) ÷ 18.2065:

  | cycles | the fight | passes a second | passes a tick |
  |---|---|---|---|
  | 60000 | ten ships lying still | 73.2, 73.5 | 4.02, 4.04 |
  | 60000 | ten ships under the fort's fire | 71.5 | 3.93 |
  | 60000 | two ships left | 82.8 | 4.55 |
  | 30000 | ships lying still | 35.4, 35.6 | 1.95 |
  | 30000 | ships under fire | 31.8, 33.6 | 1.75, 1.85 |

- The rate follows the cycles, so the pass is the machine's: the work of a pass and the screen copy, with no retrace wait. Without step mode the clock ran 40.0 units a second at 60000 cycles and 39.2 at 30000, against 41.8 on paper.
- `tools/dosbox/run.conf` (Staging) plays at `cpu_cycles=60000`, as does `.shots/dosboxx/run.conf`. So the remake takes 4: `BattleSim.SHOWN_PASSES`, the default of `seen_passes`. `SeaBattle._process` and `BattleHost.step` run that many passes on each BIOS tick of real time (`BattleSim.Pace.passes`), and the sim moves the clock on one pass in four by `tick_units` at the view's speed (`seen_level`). `tools/fort_attack.gd seen` wins 6 of 8 at 4, as in the table above.
- The staged fleet, ten ships of about 60 men, lost Dublin in its one unpatched fight in the original (the second retry above, with box 6). This run lost too ("Flåten din led nederlag", every ship damaged), but in forced step mode, where the clock gains 1 a pass (about 73 units a second, not 41.8), so it is no evidence for the fight. The first retry was the 751-man fleet. The won fight this section began with was another fleet. `fort_attack.gd` has no setup for the staged fleet yet.

## The visible battle, `FUN_00032510`

The art is loaded by the block at `0x25880` into album objects. Its file names are at `0x19b988`:
- bbibx `0x1b1abc` and bereigx `0x1b1c98`
- bshipsa0..c4 `0x1b1e74` + n × 0x1dc
- bfortx `0x1b3a94`, bpanelx `0x1b3c70`, banimx `0x1b3e4c`, banim2x `0x1b4028`
- bmenux `0x1b4204`, bwrack `0x1b43e0` and bfun `0x1b45bc`

Only BSHIPSA* and BSHIPSB* are on the disc.

The field:
- The level picture is BBACKnn.ALB, 1024 × 768, with BPALnn.PAL.
- The picture is the hex field × 1.6, from the cell's corner. Settled 2026-12-18 from the binary and the real Dublin field; the remake uses it since then (`SeaBattle.picture_at`, `SCALE`, `HALF_CELL`).
  - The scale floats are 1.3 `0x1a78d8` / `0x1a78dc` (1.0 `0x1b4798` / `0x1b479c`). Both versions set them to 1.6 (`0x3fcccccd`) at the battle's start, and that is their only store (1.3 `0x48e1c`..`0x48e27`, 1.0 `0x2814c`..`0x281c7`). Every draw multiplies a unit's point by them, less the scroll `0x1a78e0` / `0x1a78e4` (the unit draw `0x4eb40`, its board marks at `0x4ec0a`).
  - A unit's point is its cell's corner: the placing `0x4be60` keeps the cell functions' `0xa3fd0` / `0xa4010` results as they are (the floats at +0xb3+3 / +7, `0x4bf90`). `0xa4050` is col × 30 + (row & 1) × 15 − 15 − 2, row × 30, the remake's `BattleSim.cell_pixel`. The remake keeps the cell's middle, 15 more on both axes, so the picture's point is (pos − 15) × 1.6.
  - A click goes back by the same rule: over 1.6 to a corner point (`SeaBattle._field_at`: (at + scroll) / 1.6 + 15 in the remake's middles).
  - A point's cell, for clicks and wherever the battle asks it (`0xa40b0`): the point in whole pixels (chopped), the 3 × 3 cells from (x / 30, y / 30) on, and of those the one whose corner is nearest, the first of equals, rows before columns. The table it searches holds the corners (`0xa3ec8`..`0xa3ef5`, from `0xa4050` / `0xa40a0`), so in the remake's middles it is the nearest middle. `BattleSim.cell_at` has it since 2026-12-18; it had taken the row by y and then the column, which gave another cell for 9.7 % of the field's points, along the zig-zag between the rows.
  - Measured on the real Dublin field (level 9, `bback09`): the remake's own ship frames (the original's sprites, the blue sheet) were fitted to the shots `back1g` at scroll (23, 288) and `field1g` at (43, 288). All ten ships stood within (0..+1, +1) of (corner × 1.6 − scroll) as the frame's middle; the half pixel is the 79-pixel frame's. The fort frame on cell 58 stood within (−1, +1) of it in `fortvg` at (23, 0). The fit scripts: `.shots/dublin_field.gd`, which renders the field the same way.
  - The 1.5 these notes had before came from a grid fit of the .HEX land on the picture without the corner. It put these ships about 18 pixels off, and further toward the field's far edges.
  - `FUN_0002f400` sizes a picture by 2/3.
- The opening view: the side's first ship's cell corner as it is, unscaled, becomes the view's corner, held to 0..384 × 0..288 (1.3 `0x4bae2` attacker into `0x1a78e8` / `0x1a78ec`, `0x4bbe6` defender into `0x1a78f0` / `0x1a78f4`, the clamps `0x4bc4f`..`0x4bcdd`). `0x4cab6` makes the attacker's the scroll for a full view and the left half; `0x4cb0e` makes the defender's the right half's. When only the defender is human, the defender's is also copied into the first (`0x4bd36`). The real Dublin shot `field1g` opened at (43, 288), the first ship's corner (43, 360) clamped. The ship so stands at 0.6 × its corner on the screen, not in the middle. The remake has this since 2026-12-18 (`SeaBattle.open_on`), and also clamps it to the view for a wider window. Until then it centred the first ship.
- `0x1a78f0` / `0x1a78f4` are the second view's corner, the keyboard player's in a split. Shift and an arrow step it by 20 (`0x53c2b`), and the keyboard's pointer goes to the field through it (`0x540c1`: (screen + it) / 1.6).
- The level palettes share entries 0..176 and 255, so the sprites decode with any of them.

Ships (`FUN_0002fa20`):
- The album is `0x1b3a58`[ship +0x50], and +0x50 is the nation (+0x48), filled at `0x28311`.
- The frame is +0x3c × 24 + +0x38, where +0x3c is the hull byte +0x1f (passed in ECX from `FUN_0002b090`) and +0x38 the heading (0..23).
- The remake takes the albums in nation order (red, blue, yellow, green, black, then the B set) and the hulls in `Balance.YARD_HULLS` order. On the real Dublin field (2026-12-18, "The field") the Swedish fleet fitted the blue sheet (album 1), and the corvette, whose board read "korvett", fitted hull row 1, the corvette's in that order. Its nine others fitted rows 4, 3 and 2, and all ten heading 5, an attacker's start at y 320 or more. The other albums and rows are confirmed only by the pictures.
- The heading runs clockwise, 15° a step. `FUN_0002b090` starts an attacker on 13, 9 or 5 and a defender on 17, 21 or 1 when its start row's y is under 160, under 320 or more. That makes 9 east and 21 west, so 3 is up.
- The first ship's place on each side is kept for the opening view (`0x1b47a8` / `0x1b47ac` for the attacker, `0x1b47b0` / `0x1b47b4` for the defender): its cell corner, unscaled, as the view's corner (see "The field").

The fort (`0x2fdd4`):
- The BFORTX chunk is clamp(places / 2, 1, 7) − 1.
- The frame is set by damage +0x135: under 20 is 0, then 35, 50, 65 and 80 are 1..4, and the rest is 5.
- With `0x1b493c` set, it shows chunk 7, frame 0.

BANIMX:
- 0 the ball (7 frames, 9 × 9)
- 1 the splash and 2 the hit (60 × 56)
- 3 the white flag (15 frames, 55 × 41)
- 4 the chart mark
- 8, 9, 11 and 12 sinking ships (10 frames, 79 × 79)

BBIBX:
- 0 and 1: the BMENUX symbols again
- 2: the wind rose, 9 frames
- 3: the truce flags, frames 0/1 for the left (own) and 2/3 for the right
- 4: route marks, 21 frames
- 13: the speed bar, 22 frames
- 15: the Computerkampf switch, off and on
- 16: the selection frame
- 17: a 73 × 9 bar

BMENUX chunks 0 and 1 are the 17 command symbols, plain and lit: select, anchor, shield, sail, add route, sword, grapple, ram, i, flag, tick, cross, ?, chest, ship, ◀ and ▶. Chunks 2 and 3 are empty buffers.

BEREIGX holds 11 pictures (240 × 144) for the battle's end. GEFECHT.TXT names the ship labels (Pause, Flucht, Bewegung, Angriff, Ankern, Verfolgung, Entern, Rammen, Verteidigen, Beobachtung) and [beide geben auf1], the truce.

The panel, `FUN_0003ab60`, from its corner (X, Y):
- the Computerkampf switch at +22, +0
- the truce flags at +0, +13 and +46, +13 (frames +0x877 and +0x87b + 2)
- the wind rose at +13, +26
- the arrows (BMENUX 15 and 16) at −2, +38 and +54, +38
- the speed bar at −1, +57

The one-player screen places the speed bar widget at (550, 350) (`0x33014`), so the remake puts the corner at (551, 293). The widget at (590, 400) with BBIBX 15 (`0x32684`) is not placed. A wrong corner at (567, 395) (from a Let's Play) put the Computerkampf switch where an intro click often left the mouse, so the next click armed auto-fight and the human could not steer; restored to (551, 293), with the pointer moved to the field centre on open and `auto_sides` reset each fight (`SeaBattle.open`, `BattleSim.setup`, tests/spain_battle_control.gd, 2026-11-18). Seen on the real 1.3 on 2026-12-18 (Dublin, one human attacker, 4:3): the corner panel's copper frame spans about (571, 399) to (627, 469), 13 pixels from the right and about 10 from the bottom. Its top symbol, at about (600, 400), is the Computerkampf switch: a click there armed it. So the Let's Play's (567, 395) was right for this screen, and "101 above the bottom" (below) does not hold for it. Which call places it (`0x33014`'s (550, 350) or `0x32684`'s (590, 400)) is not read again. The remake's place, bottom right at 13 and 13, is the user's choice and is within a few pixels of this.

The remake's screen is `src/view/battle/sea_battle.gd`:
- It steps `BattleSim.tick()` against real time: the clock (`FUN_00025ce0`) is hundredths of a second (`FUN_00174ed0`) times `0x1b47c0`. The 22 levels are level ^ 5 × 30 / 22 ^ 5 + 0.5 (`0x280a7`, `0x19bce8`; 1.3 `0x157f98`), and the start is the last under 1.0, level 9 at 0.84. So 84 units a second, not 60, and the lowest level is 0.5, not a stop. Corrected 2026-12-18 ("The battle clock"): the hundredths are made whole sixtieths first and move only on the BIOS tick, so level 9 is 41.8 units a second and level 8 36.4, not 84 and 69; `SeaBattle` and `BattleHost` now step by `BattleSim.Pace`. From 2026-12-03 to 2026-12-19 the remake started a level lower, at 8 (0.69, then 69 units a second, 36.4 on the corrected clock), at the user's word; since 2026-12-19 it starts at the original's 9 again, and a result brings the speed back to it (`SeaBattle.start_speed`). Since 2026-12-18 the Innstillinger board's "Fart i slag" chooses between them, "vanlig" the original's 9 (the default since 2026-12-19) and "rolig" 8 (`SeaBattle.start_speed`, `RemakeOptions.battle_calm`). Level 8 slows the ships, the guns and the balls alike, so who is hit stays as at 9. On the real game a corvette covered about 94 pixels in 5.4 s, while the old 60 gave about 10 a second. A fight with no human (1.3 `0x48f57`, 1.0 `0x282ad`) takes `0x1b49a8` (1.3 `0x1a7ae8`) as its clock factor, the speed table's last entry, filled at run time (an earlier reading had it as never written, 0.0; corrected 2026-12-18), and the kraken flags are cleared (`BattleSim.setup`, tests/battle_kraken.gd; read 2026-11-17).
- It scrolls at the screen's edge and with Shift and the arrows.
- The symbols stand around the pointer from the press: the mouse poll sets the held flag `0x221a5b` as the button goes down (`0x124e64`, unless it is a double click's second press), and the mouse block opens the menu while it is set. So a click on a foe with ships in hand shows the sword under the pointer while the button is down, as seen on the real game on 2026-11-19 (the user took it for the cursor changing). A quick click selects, attacks or sails; the remake opens the menu on the press and takes a release over the middle symbol within `HOLD_TIME` as that click (`SeaBattle._gui_input`, tests/sea_battle.gd). Dragging selects where no menu opens, and a right click clears the selection.
- It takes the keys 1..0, + / − and C.
- The human's ships obey `BattleSim.command` (hold, move with a route, attack, board, ram, guard, flee). The rules are written at `BattleSim._obey`.
- A chosen ship's route: the original draws BBIBX chunk 10, a 5 × 5 blue dot every 8 pixels along the way (seen on the real game, notes/ghidra/real-game.md). The remake's own since 2026-12-03, at the user's word, as the dots were hard to make out on the sea: a dashed line in the same rhythm, 5 pixels drawn of every 8, 1.5 wide, light blue with a dark edge of 0.75 (`SeaBattle._draw_route`, `route_dashes`, `ROUTE_*`). Since 2026-12-18 "Kurs i slag: prikker" on the Innstillinger board draws the original's dots again (`route_dots`, assets/battle/route_dot.png at 5 × 5, `RemakeOptions.battle_dashes`).
- A ship with no command holds and fires at what is in range.
- Both truce flags end the fight with 100. The computer's rule is the original's (see "The computer's tactics").
- Ships that fled (0x0e) stay with their fleet in the outcome.
- The information board is BPANELX chunk 1 at the ship board's places, (24, 180) and (390, 180), but its rows are the remake's text. `FUN_0003a450` is only the box's generic draw: it calls slot 1 of the class table at +0x192. The tables found are the empty base `0x1a7810`, the port defence board `0x1a77dc` (`FUN_0003b560`, `FUN_0003b680`, `FUN_0003ba30`) and the computer battle sliders `0x1a7804` (`FUN_0003ab60`..). None of those draws a ship. Read 2026-11-17: the ship board's own class table is `0x1a71a0`; its slot 4, `FUN_0003a7c0`, draws for the unit at +0x196 the ship widget (the fort board for a fort), the flag, and the order word from GEFECHT by +0xb3 (0 Bewegung, 1 Angriff, 3 Verfolgung, 5 Ankern, … 'unbekannter Befehl'), as the remake's panel does (`SeaBattle`, `ORDER_NAMES`). Checked again 2026-11-07: every store to +0x192 in the binary is one of those three or a pointer copy in another structure (`0x33378`); the ship board keeps `0x1a7810`, whose slots are bare returns.
- Wrecks: `0x31a14` (1.3 `0x50ae4`) sets each ship's wreck film to one of BWRACK's three chunks at random, from a random frame of its five, at 3 frames a second, looping for good. Only a wreck plays it: `FUN_00030aa0` (1.3 `0x4fd00`, only in a shown battle) starts it as the wreck turns 0x0b after its sinking film (see "Sinking" above). The draw loop draws every wreck's film before the ships (1.0 `0x2c9eb`..`0x2cadf`), with its middle 15 left of and 20 below the unit's place (1.0 `0x2ca5a`..`0x2cab8`, 1.3 `0x4fd20`..`0x4fd87`), so it goes with the unit as it drifts and ships pass over it. Read 2026-12-03; before, this line read five frames that then stay, and the remake gave the film to every ship that sank and held it still on its last frame. Used: `SeaBattle._draw_wreck`.
- Smoke: `FUN_000446d0` (1.3 `0xa2c76`): the harm `FUN_000d47f0` (1.3 `0x14bf0`) past 0x32, 0x42, 0x52 gives levels 1 to 3, which only rise, BSMOKE chunk by level and the plume's kind word × 3. Each BSMOKE frame is a plume with a fire at its foot. The harm is not the damage, read 2026-12-04: it is damage + (100 − damage) × (leaks × 100 / leak limit) / 100 in whole numbers, the limit by the hull byte +0x1f from `0x1932cc` (1.3 `0x1521cc`: 4, 5, 6, 6, 8, as `Balance.hull_row` has them), so 0 for a sound ship and 100 at damage 100 or at the leak limit. A ship near its leak limit therefore burns as one near damage 100 does; the remake had read the damage alone, so a ship that went down by its leaks never burned. In eight fights run on 2026-12-04 (three frigates against three, and against a fort of 15 cannons), every one of the 30 ships that went down smoked first, from 809 clock units before on average where the damage alone gave 531; against the fort the two are about the same, as its balls take the damage to 100 fast. The ship albums hold only the 120 hull and heading frames, so these plumes, with the hit's blast, are all the fire a ship shows. The smoke stops as the sinking timer runs out (`FUN_00041d60`, `0x41ddd` → `FUN_00044690`), when the sinking film starts. Used: `BattleSim.harm`, `SeaBattle._draw_smoke` (tests/sea_battle.gd). The gun places' fourth field is a layer: `FUN_0002c420` draws, for each ship, `FUN_00044180` with EDX = 1 before the ship (`0x2cd25`) and with 0 after it (`0x2ce84`), and `FUN_00044180` draws a place's puff only in its own layer, so 1 is under the hull and 0 over it (`SeaBattle._draw_puffs`, 2026-11-07). There is one plume at each place of DATA\BANIM3X.DAT by hull and heading (`FUN_00044520`, table object `0x1b1a88`). Used: `sea_battle._draw_smoke`, src/data/battle_places.json. Read 2026-11-08:
  - The smoke object sits in the ship at +0x3262 (`0x3183d`), its plumes 0x24 apart from +0, the ship pointer at +0xa0, the places table at +0xa4, the plume count (the place row's word +0x50) at +0xa8, the level at +0xac. `FUN_00044520` builds it, `FUN_00044630` / `FUN_00044690` start and stop the films.
  - The kind word is `[smoke + 4i + 0x90]` (`0x44803`: `[esp+0x28]` is the object plus 4 per plume), ship +0x32f2. Nothing stores there: the constructor `0x44620` is a bare `ret`, and the only other 0x32f2 in the binary is not a store. BSMOKE has six chunks, so the kind is 0 or 1; whether the ship array holds a 1 there needs the running game. The remake takes the side.
  - `FUN_001024b0(album, chunk)` returns the chunk header's first word, the frame count (chunk table at album +0x1bb, 0x40 a record, count at +0xbe). So `0x447f2` passes BSMOKE chunk 0's four frames to the film setup `0x3bd50(film, x, chunk, start 0, frames, fps 10, loops 0x7ff8)`, which sets the frame to 0 and 60 / fps ticks a frame; `0x3bdb0` restarts it. So when the level rises every plume of the ship starts on frame 0 at 10 a second. The remake does so (`SeaBattle._smoke`); it had started each plume on its own frame.
- The place files are text from the original's editor: `[size]` rows,headings, then `[row,heading]`, a count, and lines of delay,x,y,layer. In memory a record is 0x52 bytes: x,y pairs at +0, delays at +0x28, layers at +0x3c, the count at +0x50. x,y are the top left of the sprite on the unit's frame: `FUN_000393b0` does not centre.
  - DATA\BANIM2L.DAT (`0x1b1a78`) and BANIM2R.DAT (`0x1b1a80`) are the guns' places, "Schusswolken", 12 rows by +0xae (0..4 hulls, 5..11 forts) and 24 headings. +0x3159 picks the right table (`0x30602`). The places left of or above the picture are negative, 143 of 1248 in each file and all of them the forts': the remake had dropped those until 2026-12-27, so a fort fired with too few puffs, or none, at 6 to 9 of the 24 headings of each fort's row. DATA\BANIM3X.DAT is the smoke, "Rauchwolken", 5 rows. BANIM4X.DAT is the "Wasserfontaene" of a ship running on a sandbank, not used, as nothing runs aground yet.
- The broadside, `FUN_00044340`, `FUN_00044180`: up to min(places, half the guns or, for a fort, `FUN_000d1df0`) puffs, each when the elapsed time reaches its delay. A puff is BANIMX chunk 0 (`FUN_00043ff0`) at 30 a second, moved with the ship. Corrected: chunk 0 is this puff, not the ball. Each puff also starts a ball (`FUN_00031020`) that lands up to 15 off. A fort's heading is turned by 15 (`0x441d0`), on top of its picture heading: the draw loop copies each ship's +0x3170 into +0x38 (`0x2c8cf`..`0x2c8d6`), and for a fort (+0x87 = 1) `FUN_0003e4f0` stores (`FUN_0003f160` + 15) mod 24 there, where `FUN_0003f160` is angle / 15 from the arctangent (`0x19c578` = 1/15) without `FUN_0003ef40`'s + 9. In heading terms the fort's places are read at the bearing + 21 (2026-11-08; the remake had + 15). The fort's builder passes 0 as the first heading (`0x2b6f2`). Used: `sea_battle._fire`.
- The ball, `FUN_00044ba0` / `FUN_00044cc0`: BBIBX (`0x1b1abc`) chunk 7, 14 × 14, four frames up and back down over the flight. Used.
- BANIM2X (`0x1b4028`): chunk 3, the crossed swords, 10 frames at 15 a second, loops over a ship in the boarding state 6 (`FUN_00030c90` starts them, `FUN_00030cf0` draws them centred and stops them when nobody is left boarding). Chunk 1, 12 frames at 30 a second, is the wreckage thrown up by a ram (`FUN_00030e70` from `FUN_0003d310`, beside `FUN_000144d0`). Chunks 0 and 2 are empty 5 × 5 frames. Used: `_draw_unit`, the "ram" effect.
- The sea stands still in 1.3 and 1.0 (read 2026-12-28). `FUN_0002c420` draws the level picture as it is, less the scroll (`0x2c79e` → `FUN_001024f0`), then the sea life. The palette is not turned either: the calls to 1.3's palette functions (`0x6c080`, `0x6c690`, `0x6c800`, `0x6c880`, `0x6cd50`) in the battle's code stand at its start and end only, and the writer of a range (`0x6be40`) is reached from those and from the loaders of pictures and palettes (`0x91c70`..`0x92a82`). The white streaks are painted in BBACKnn: in the real shots `back1g` and `field1g` of Dublin they stand on the picture's own places.
- BWATER.ALB is the moving water the makers drew and left out. No `bwater` stands in either HDM.EXE, in FILES.INI or in the DATA files, so nothing loads it. It holds 36 films of 10 frames, 48 × 48, which is one hex cell of the picture (30 × 1.6): white glints in broken lines across the wind that go with it, about 10 pixels a frame. They come in sixes, one a hex direction (0 down left, 1 down right, 2 up right, 3 up left, 4 left, 5 right), and the six sixes differ in how many glints a frame has (about 44, 50, 40, 14, 47 and 27). Colour 0 is clear; the films 10, 11, 16, 17, 22, 23, 28 and 29 have white corners left from being turned. Used as the model for the moving sea of "Grafikk: ny" (`SeaWater`, tests/sea_water.gd); the classic look stands still as 1.3 does.
- The sea life, `FUN_00028df0` ("FUN_ANIMATION" in GEFECHT.CPP) and `FUN_00044ed0`, from `FUN_0002c420` before the ships. Ten objects (`FUN_00044e50`) over BFUN (`0x1b45bc`): chunk, frames a second, period, roll, first wait = 0: 15, 100, 0, 0; 1: 15, 100, 0, 100; 2: 15, 1000, 80, 200; 3: 15, 1000, 80, 300; 5: 15, 1000, 80, 150; 7: 15, 1000, 80, 250; 8: 15, 1000, 80, 350; 9: 6, 1000, 80, 400; 10: 6, 1000, 80, 450; 6: 6, 100, 0, 450. After the wait, each period it needs random(100) above the roll, then takes a random cell whose 3 × 3 block is 0 or 11 and whose middle is 0, and plays once, centred on the cell. The last object, chunk 6 (the kraken's arm rising from the water), is made only when `0x1b47ed` is set (`0x29185`), so only in a kraken battle, about 1 in 55; the remake had it in every battle, every 100 units with nothing to beat, which put the arm on screen almost without pause (fixed 2026-11-19 at the user's word). Used: `sea_battle._step_sea_life`. The chunks are small fish, dolphins, a whirlpool, a kraken arm, whales and fish shoals. Chunk 4 is the kraken (2026-11-08): `FUN_00031810` gives every ship a film at +0x343e, BFUN chunk 4, 10 frames of 79 × 79 at 6 a second (`0x31a5d`..`0x31a94`), the ship itself pulled down on the diagonal. `0x309a0` starts it, only while the battle is shown; `0x2cf96` draws it centred on the ship. The status test starts it (see the status test). Used: `BattleSim._kraken`, `SeaBattle._draw_unit`, assets/battle/fun_4.png.
- The wind rose shows `BattleSim.rose_frame`, the original's frame (see "Wind and the firing arc").
- The remake's own, for a window other than 4:3 (2026-11-19, at the user's word): the view is as much of the 1024 x 768 field as the window holds at the scale that fits 640 x 480, and black past the field's edges (`SeaBattle.widen`, `Game._place_sea_battle`); the mirrored, blurred sides are gone, as the user could not tell the field's edge from them. The whole window's edge scrolls, the black too (`SeaBattle._edge_scroll`). The corner panel sits in the view's bottom right corner, 13 pixels from the right as in the original and 13 from the bottom (in the original it stands 101 above the bottom; `SeaBattle._panel_shift`, `PANEL_DROP`, at the user's word, also in a 4:3 window), and the defender's ship board keeps its gap from the right edge. The box and the AUSWERTUNG stand in the middle of the view, the AUSWERTUNG with the mirrored, blurred sides of the other screens, which the user kept for it (`Game._place_battle_results`). A split battle keeps its two 315-pixel halves. The original is 4:3 and sees 640 x 480 of the field.
- The cursor: the original never makes the mouse the sword; the sword seen for a moment after a click on a foe is the menu's middle symbol, open from the press (above) (see "Cursors" in notes/ghidra/screens.md). The sword is the BMENUX symbol held over a foe while own ships are in hand (mode 4); with none in hand, holding or clicking a foe does nothing, in the original and here.

## After the battle: the box and the AUSWERTUNG

`FUN_00038a40(battle, nation?, ..., n)` is the end-of-battle box. `FUN_0002bc40` calls it at `0x2be24`, `0x2bf40`, `0x2c003`, `0x2c01f`, `0x2c03f`, `0x2def5` and `0x2e0f3`.
- The board is BPANELX chunk 2 (310 × 302), centred on the screen.
- The BEREIGX picture n (240 × 144) is at +30, +65.
- The origin then moves by +1, +14. From there the flag (`FUN_000b84a0`) is at +29, +24, the port's (`FUN_000b7940`) or fleet's (`FUN_000b7670`) name at +54, +22, and the text at +23, +203.
- Case n names both the text and the picture:

| n | GEFECHT.TXT |
| --- | --- |
| 0 | [fleet has won] |
| 1 | [harbour has won] |
| 2 | [unentschieden] |
| 3 | [beide geben auf1] |
| 4 | [CPU use defend fleet] |
| 5 | [keine festung] |
| 6 | [fleet has lost] |
| 7 | [harbour has lost] |
| 8 | [fort booty], with the amount `0x1b4940` |
| 9 | [fleet has won against fort] |
| 10 | [your fleet has escaped] |

Seen on the real game (Bristol, ten ships, 16 Oct 1511, save 2): a lost port attack ends with box 6 over the undimmed field, and a click opens the AUSWERTUNG; Esc leaves it. Settled 2026-11-17: the three earlier fights showed no box because they never ended ("no result had come 5 minutes on", see "A battle on the real game"). The box runs only from `FUN_00029450`, which `0x26a3f` calls once the result word is 0 or more, and all three calls into it (`0x2999b`, `0x2a1b2`, `0x2a384`) wait on `0x1b1aa0`, which only a fight with no human side sets (`0x282d4`); so every finished fight with a human side shows its box. Watched 2026-11-17 in DOSBox (save 2, Flåte A of 2698 men and 430 cannons against Dublin's 225 men and 15 cannons): the attack ended about 2.5 minutes after the lead-in with the result box and then the EVALUERING (each ship and the fort open their status on a click), Dublin changed hands, and back on the chart the fleet lay outside the port with InHafen offered, as the remake has it (the outcome does not move the fleet); a losing attack ends as well (watched the same day: one ship, "eskorte", against London; about 1.5 minutes, box 6 [Flåten din led nederlag] over the field, then the EVALUERING with London left, [Havna ble ikke beseiret], and the ship [demoralisert] with its damage and leak bars only partly filled, as the remake draws them). The three that never ended were ten-ship undermanned attacks whose wrecks drifted against the coast; seen again on 2026-11-18 (DOSBox 1.3, save 2, Flåte A cut to about 60 men a ship in Liverpool's kontor, 613 men and 42 manned cannons in all, against Dublin's 225 men and 15 cannons; a galleon below its least crew of 30 does not sail, and the book reads 99 weeks): the ten ships, boxed and sailed at the fort, were all wrecks heaped against the jetty under the fort within about 2 minutes, and 11 minutes after the lead-in there was still no result box. The fort was undamaged and no longer fired, and the wrecks only jittered in place. The result (`FUN_0002a620`, read again) counts a ship out by its state through `FUN_0003c4d0` (0x0b, 0x0c, 0x0e, 0x13, or command 0x12; +0x311 is the battle's view of the ship's +0x87 fort flag, so only the fort is skipped), while the fort's targeting drops a ship once +0x21 reaches 100 (`FUN_0002f260`). So a wreck that never entered the sinking state 0x15 stays in for the result and out for the guns, which would hang the fight; what keeps these wrecks out of 0x15 is not read (a memory dump of one in DOSBox-X would show its state). The remake counts every wreck out and ends such a fight with box 6, by choice: a fight that can only be left by quitting is not worth copying. A fight with no order given stands idle: the ships had to be boxed and sent to the fort, and they were then all out in about 90 s. Tried again in DOSBox-X on 2026-12-20 (#8), and the fight ended both times. Run 1 was a later game from save 2 (16 Nov 1511, Flåte A of 751 men, 28 to 115 a ship); run 2 was save 2 itself with Flåte A written to Dublin's point and cut to 60 men a ship (the fluyt kept 45, 585 in all, the hung run's 613 near enough). Both were boxed and sailed at the fort as before, at cycles 60000 (core normal), and box 6 [Flåten din led nederlag] came 3.5 to 4 minutes after the order. In run 1 the result word was 3 (the Hansa, Dublin's owner): nine ships were in state 0x0b at damage 100 with +0x3155 set, and the brig was 0x0c with 12 men at damage 99 (the EVALUERING's [underbemannet]). In run 2 all ten were 0x0b and the fort was 6. So a wreck does reach 0x0b and is counted out, as the result reads it, and neither run hung. The hung runs were in DOSBox Staging (core auto), so the hang may be that emulator's or a rare heap of wrecks; it is still not caught. How to read a fight's units: the battle object's pointer is the global 1.3 `0x1a7a90` (linear + 0x1e5000), the ships start at its +0x28a, 0x4dd7 each, and the + 0xb3 block holds the command (+0), state (+2), +0x3155, the film word +0x323e and the index +0x30e7 (0..10). The object can lie above 16 MB, where a whole-memory MEMDUMPBIN of selector 168 reads zeros, so dump the object itself (`MEMDUMPBIN 168:<pointer> A3000 name`). The run 2 object is kept in `.shots/dosbox/keep/t8/`, with `st.py`, which reads the states. Tried twice more on 2026-12-20 with the same staged save (`dublin585.sav`): in DOSBox-X with `core=dynamic` box 6 came about 4 minutes after the order (the third clean end); in DOSBox Staging (core auto) a quick click gave no order (the drive needs a held press there, `g.sh` `d` then `u`), and after a sail order and a second order to the fort that reached none of them, five ships lay idle out of the fort's reach with the fort silent. They sailed at the next order, so they were live ships waiting for orders, not the wreck heap of the hung runs. The hang is still not caught. The remake is unchanged.

- `0x2c003` passes 2 for a draw (99), `0x2c01f` passes 3 for the truce (100), and `0x2c03f` passes 5 for an abandoned port battle (0x65). `0x2be15` and `0x2bf31` pass 9 (also 1, 6 and 7 at `0x2be09`, `0x2bf09`, `0x2bf27`).
- The full choice, read 2026-11-17 in 1.3 (`0x4c49f`..`0x4c6e4`; 1.0 `0x2bd92`..`0x2c03f`): winner 99, 100 and 101 give 2, 3 and 5. Both sides human: a port held 1, taken 9 (then 8 with booty), at sea 0. One side human: a port held 1 for a human defender, and for a human attacker 10 when one of its ships got away (state 0xe), else 6; a port taken 7 for a human defender, else 9 (+8); at sea 0 for a human winner, else 10 with a ship away, else 6. The remake had given 6 for every lost port attack (`BattleResults.event_for`, tests/battle_results.gd). Seen in DOSBox the same day: a port attack left by sailing off the field's edge ends with box 10, "Flåten din lykkes med å omgå fienden", under the fleet's flag and name. The remake chooses from the human's side: at sea 0 for a win, 6 for a loss and 10 when its ships fled; attacking a port 9 for a win (5 when it had no fort) and 6 for a loss; defending one 1 or 7.
- BEREIGX uses palette entries 0..175 only, and its index 0 is black, not clear. It decodes cleanly with BPAL.PAL. Pictures 4 and 10 are the same, pixel for pixel, and so are 7 and 9: nine pictures for the eleven cases.

`FUN_00024230` is the results screen, the AUSWERTUNG (called at `0x241f8`, loop `FUN_00024730`):
- The background is `pictures\bausw.pic` (`0x19b838`), with its own palette. Its two parchment pages have flags painted at (43, 25) and (545, 24).
- The title "AUSWERTUNG" (`0x19b84b`) is centred across 640 at y 26.
- The winner has the left page: `0x2c166` compares the attacker's nation with the result, and passes attacker then defender when they match, else defender then attacker (so a draw leaves the defender left). Seen on the real game: a lost attack on Bristol has Bristol on the left, Flåte A on the right. Also seen at sea in a German let's play (LmgehXvLxSM, 2:11): Henry Morgan, the winner, on the left with three [erfolgreich], England's Kampf on the right with two wrecks at [beschaedigt] and one [gesunken]. The Swedish playthrough (6Sm75G3IRdU) shows no evaluation from 6:40 on, and its first 6:40 were not looked through for one. The remake: `BattleResults.page`.
- The loop `FUN_00024730`: a full-screen door widget (+0xfb, frame 6, key Esc) with an arrow widget at (30, 50), 580 × 390, on top. A click on the inner one closes the boards and stays, as seen on the real game at (320, 240); a click on the outer one, or Esc, Enter or Space, leaves. A row opens its board only for the viewer's side (`0x24820`). The remake does all of this, with the door cursor on the edge. In a window wider than 4:3 the door also covers the mirrored strips beside the table, as the other screens' doors do (`BattleResults._spread_door`, the remake's own, 2026-11-19).
- A fort has no bars. On its page BAUSW.ALB's 280 × 180 patch (chunk 0 at (20, 160), chunk 1 at (341, 160), matched against BAUSW.PIC), the BFORTX frame at (109, 194) or (430, 194) (`FUN_00024d60`: page x + 0x57, less 0x10 on the left page; y from the real shot), and the state centred under it at about y 307.
- A wreck (damage bar full, leak bar not) reads [skadd] with GSHIPS 10; only a ship at the leak limit reads [sunket]. A lost port attack on the real game: nine wrecks and one sunk, and the whole fleet was gone from the chart afterwards.
- A won attack on the real game (Færøyene, Flåte A, 11 Oct 1511, 210 men and 14 cannons, ten ships, about 2 minutes under fire): box 9 [fleet has won against fort] over the field, then EVALUERING with Flåte A left, the fort on the right patch with [zu stark beschaedigt] as "for kraftig skadd". Seven wrecks and one sunk left the fleet, and the two [vellykket] ships stayed. The port went to Sweden closed ("Havna er stengt") and the ruin left the sea view, as `FUN_000a4210` tests `FUN_000d1220`; the remake's `BattleSim.fort_stands`. The sword is lit only while the fleet is at sea beside the port: a click on the wheel there took it into the berth (+0x24c, the gold fell by 1000 for the fee) and the sword stayed grey, as only a fleet at sea looks out (`FUN_000a8a50`). `World.in_sight` returns nothing in a berth.
- The approach to a fort, seen on the real 1.3 on 2026-12-18 (save 2, Sverige, Flåte A, ten ships at Dublin, 3 Okt 1511: 225 men, 999 shot, 15 cannons). Distances here are screen pixels of the 640 × 480 view; the field's own pixels are these over 1.6 (see "The field").
  - The fleet opens in its block, the fort 316 to 469 field pixels away by their cells (cell 259, the corvette's, nearest; the attackers on cells 278, 324, 348, 302, 256, 281, 327, 351, 305 and 259, the fort on 58); the two views used lie 288 screen pixels apart. The fort did not fire for the four minutes the fleet lay there. The corvette kept 160 men and empty Skade and Hull gauges. That fits a fort's opening reach of R × 1.2 × 0.074 (203 field pixels for gun type 2, `BattleSim.open_range`), so the start lies outside it in both games.
  - The corvette was picked and given the fort from the block, and again from about 475 screen pixels. Neither time did it move, and both times its board then read "Kast anker" (`Ankern`, order 5). The first try was a held press: the hold showed the menu's sword over the fort, but where the button came up is not sure. The second was a quick click with no board open. A third click came while the board was open and only closed it. No fort click was seen to give "Angriff", in range or out, so this does not yet show that the order is refused; it shows only that the ship did not sail. Seen again on 2026-12-19 (#9; Østersjøen, England, 16 Jan 1500, Flåte B a lone corvette "Sedge" from London, 45 men, 3 shot and no guns, as London's kontor sells none; Computerkampf off): the corvette lay still in its block at the field's bottom left, was taken in hand with a quick click (`ev C`, no homing, as homing scrolls the field), the view scrolled up to the fort, and a quick click on the fort, well out of reach, set it sailing at once: within about eight seconds it was up the bay below the jetty, under the fort's fire. So a human's fort order from out of reach does sail in, as the remake's chase has it (`SeaBattle._open_menu`, `BattleSim._search`). The fight ended at once with the corvette demoralised and [Havna ble ikke beseiret], so its board's title was not read. Explained in the binary 2026-12-31: the sword's order goes only to a ship whose shot is above 0 ("The orders", under the battle's menus). "Sedge" had 3 shot and sailed; Flåte A's corvette most likely had none of its fleet's 999 aboard (its own figure was not written down), and a ship without shot keeps the order it had, "Kast anker".
  - A quick click on open water moved the corvette at once.
  - A click at (600, 400), meant to close the board, hit the corner panel's top symbol, and its screen went from black to blue: Computerkampf. From then the computer took every ship, the corvette's own move included. They came up the bay together, a few to the jetty about 130 screen pixels from the fort, firing as they came. The fort was ruined within about two minutes, under box "Flåten har lykkes i å sikre havna." The EVALUERING showed five "vellykket", four "skadd" (wrecks), one "sunket" and the fort "for kraftig skadd", and Dublin was Swedish. (The panel's right square blinks white the whole fight, from before Computerkampf too; it marks nothing new.)
  - So the original's computer attackers close well inside the fort's reach. Settled in the binary the same day ("The chase and the approach to a fort", under the path search): order 5 aims each ship at the fort's own point, its cell is open sea from the fort's join, and a ship stops within chop(R × 0.074), a corvette at once and the other hulls at the end of their run. Flåte A's fluyt carries type-0 guns (reach 96), and the other nine 135 or 169, so the ships at the jetty about 85 field pixels off fit that rule. How the menu takes a human's fort click was read 2026-12-31: "The orders", under the battle's menus.
- The ship board in a fight (BPANELX chunk 1, 234 × 249, the object at +0x92274) does not stand at a fixed place in 1.3, as it does in 1.0 ((4, 72) for the attacker). Read and settled 2026-12-18; the remake has it since then (`SeaBattle.info_place`, `unit_box`, `_info_box`):
  - The place (1.3 `0x53a58`..`0x53b23`): x is the left of a box and y its foot. If y + 249 passes 480, y is the box's top less 249. If x + 234 passes 640, x is 640 − 234. With a second, keyboard human (`0x9e76c`, the split) the board stands at (0, 0) instead (`0x53b07`). `0x4e3a2`..`0x4e468` places it by the same rule from one unit's box.
  - The box (`0x52c9a`..`0x52d5d`) joins the boxes of the units under the press (`0x4eb20` against the press rectangle) and of the mouse human's chosen units (`0x4ead0`, +0x2d2 the mouse's nation), by `0x1ca70` (copy) and `0x1cad0` (join). A unit's box at +2..+0x11 is its point less half its frame, with the frame's size (BSHIPS 79 × 79), as the unit draw `0x4eb40` sets it (`0x4eb5e`, from its callers `0x4c12d`, `0x4d05e`, `0x51273`).
  - The box is in the field's own pixels, so the board's place takes field pixels as screen pixels, neither × 1.6 nor less the scroll. The board so stands near its ship only towards the field's top left.
  - Seen on the real Dublin field (scroll (23, 288), see "The field"), measured by fitting BPANELX chunk 1 to the shots: (139, 42) in `board1g` for the corvette on cell 259, corner (178, 330), whose box is (139, 291)..(218, 370): 370 + 249 passes 480, so 291 − 249 = 42, as the rule gives. In `board3g`, (275, 73), for a press at about (477, 283) on the corvette after it had sailed: that fits a corner of (314, 361), whose screen place (479, 290) is where it was pressed.
  - The two calls once read as the board's (`0x52f3f` into +0xa27de, `0x53f94` into +0xa3e4a) are the menu's: `0x1cd80` (1.0 `FUN_0003a240`) opens a box the size of an album frame, and both pass BMENUX chunk 2 frame 0 (75 × 90, the nine places' buffer; `0x452f0` / `0x45360` take the frame in EDX and the chunk in EBX). The locals `[ebp-0x2e]` / `[ebp-0x7e]` are half that frame, 37 and 45 (`0x51542`, `0x5155f`). So the mouse's menu is centred on the press, and the keyboard's Space (0x20, `0x53ee6`) opens or closes its own menu centred on the cursor's unit (its point × 1.6, less the second view's corner `0x1a78f0` / `0x1a78f4`). `0x1cf00` holds such a box inside the bounds at +0x30..+0x3c.
- The flags: the left side's at (41, 24) and the right's at 0x270 less a margin and its width. The remake puts it over the painted one at (543, 24). The names (`FUN_000b7940` / `FUN_000b7670`) are under the flags.
- `FUN_00024ae0` lays out a row for every battle ship from (38, 95), with the defender's page 0x131 further right. Each row is `FUN_00024d60`:
  - A ship's icon is GSHIPS (`pictures\gships.alb`, object `0x227b50`, the sixth album of the table at `0x193b00`). Chunk 0 is plain and chunk 1 lit. The frame is [2, 1, 3, 0, 4][hull] × 2, 10 (the wreck) at damage +0x21 ≥ 100, and 22 (the whirlpool) with leaks at the limit. The hull's name follows: Brigg, Korvette, Fregatte, Fleute, Galeone.
  - A ship's state starts as [ship successful]. Each later test overrides the one before: crew under the minimum gives [ship has no sailors], morale ≥ 99 [sailors demoralisiert], +0x21 ≥ 100 [ship damage], leaks at the limit [ship sinked], state 0x0e [ship escaped], and state 0x13 [ship on sandbank].
  - The fort's row uses album `0x1b1820` and `FUN_00113480`: 0 [Hafen nicht besiegt], 1 [Besatzung demoralisiert], 2 [zu geringe Besatzung], 3 and 4 [zu stark beschädigt], 5 [keine Festung mehr].
- A click on a row opens that ship's board (`FUN_0003a240` with BPANELX chunk 1, filled by `FUN_0003a450`) at (24, 180) for the attacker's page or (390, 180) for the defender's. Esc, Enter, Space or a click ends the screen.
- In the original 0x0e is the escaped state and 0x13 the sandbank. `BattleSim.ESCAPED` is 0x0e. Nothing runs aground in the remake, and nothing does in the shipped game: see "Reefs and sand, cut".

The remake (src/view/battle/battle_results.gd, tests/battle_results.gd) shows the box over the last battle frame and then the AUSWERTUNG, after `World.finish_battle` with no text report. Its art is decoded by tools/decode_battle_art.py:
- event_board.png and events.png, with BPAL.PAL
- results.png
- result_ships.png, GSHIPS in BAUSW's palette

The remake's own choices:
- The title is "RESULTS".
- The fort row uses the BFORTX picture.
- The ship board shows its figures as text.
- [fort booty] and the defending fleet (4) are not used.

`World.battle_result`'s states follow the same order.

## The prize

`FUN_00029450`, a fleet battle with a winner:
- Each ship left in the loser fleet is copied into the template fleet on the stack and leaves the loser (`FUN_000d3830`); the count is at esp+0x77c. In 1.3 (read 2026-12-19, issue #30) the same at `0x4a902..0x4a94b`: each ship in use (+0x23) is copied, 10 dwords (0x28 bytes), to esp+0x4c8 + i × 0x28, and freed in the loser (`0x145d0` with 0xff). Then the transfer object (0x25f3 bytes, `0x46800`) is built by `0xac220` (`0x4a95c..0x4a96a`). The harbor's and the chart's transfers (`0xae9e0` from `0xc95d8` and `0xf4707`) and the treasure's (`0x78922`) build their other side on the stack too. So the prize is none of the nation's twenty fleet records: it has no letter, no key 'a'..'t' and no arrow, and lasts only while the screen is open. The remake keeps it in `world.fleets` under `World.prize_fleet_id` for the screen's time, with no letter (`World.fleet_letter` −1), not counted by `World.room_for_fleet`, while the game stands still. That is the same as seen from play.
- With at least one ship, `FUN_00095ce0` is called with EDX the winner nation (esp+0x768), EBX the winner fleet (esp+0x748) and ECX the template. Without the transfer object (out of memory), `FUN_00118860` runs instead.
- Afterwards each ship still in the template goes back to its slot in the loser fleet, and its booking is taken back (`FUN_000db520`, `FUN_000db7e0`, at `0x2a0a8`). The escaped ships then return to free slots.
- A port battle has no transfer: the ships are simply lost.

`FUN_00095ce0` by winner:
- A nation not in play: nothing.
- A computer nation: `FUN_00117430(winner fleet, template)`, re-read in 1.3 `0xdbcd0` 2026-12-18 (the earlier reading had the loop's test first and called `FUN_00116ba0` a compacting). It first takes the men, stores and shot (`0xeb890`) and both cargo slots (`0xeb8c0`) of both fleets into one pool. Then a do-while (`0xdbd06..0xdbd4f`) that always runs once: the ships at damage ≥ the mark leave both fleets (`0xdb580`, 1.0 `FUN_00116b40`), and from the second pass the leak drop (`0xdb5d0`, 1.0 `FUN_00116ba0`) takes those whose leaks + clamp(pass, 0, 2/3 of the leak limit `0x1521cc`) reach the limit; the mark goes 99, 94, 89… and the loop goes on while the two hold more than 10 ships and the mark is over 10. `FUN_00116c30` with BL = 1 (1.3 `0xdb650`) then moves the template's ships in slot order into the winner's free slots (`0x15160`, each moved one reset in the template), the pool is dealt to the winner (`0xeb980`, `0xeb9b0`), and the template is wiped (`0x15060`): what did not fit is lost, so nothing goes back to the loser. A ship's slot is freed by `0x145d0` with hull 0xff, whose `0x14fa0` clears the in-use byte +0x23. The remake: `BattleOutcome._computer_prize` since 2026-12-18 (`FleetAI.take_pool`, `deal_pool`; tests/battle_outcome.gd). Before, it dropped only while over 10, kept leaking ships, shared out only the merged fleet and gave the leftovers back.
- A human: the transfer screen `FUN_00093110` with the template on the other side. Its title key is `Trans`, and MAIN.TXT [Prise] names the fleet. The handbook (2, 5.3) leaves it out when no ship was taken or the player's fleet was destroyed.

The remake:
- `BattleOutcome._open_prize` puts the "Prize" fleet in `world.fleets` under `World.prize_fleet_id`, beside the winner.
- `Market.show_prize` opens the transfer with those two fleets, which works at sea: `MoveShip` and `SpreadFleet` allow it while a prize is open, and the empty Prize fleet stays until the close.
- A new fleet founded there starts at the same place.
- `BattleOutcome.close_prize` gives back what is left when the screen closes. A fleet with no ships left is dropped. The view sends it as `Commands.ClosePrize` (since 2026-12-18), which also empties the clipboard.
- When the transfer screen closes (`0xaea60`, the prize and the harbour's both), 1.3 drops every ship at damage 99 or more from both its fleets (`0xaf045..0xaf059`, `0xdb580` with 99), and before that [Transout] is asked when a ship at damage 100 in either fleet still carries something (`0xaeedf..0xaef6f`, `0x14c60` over 0 tons) as well as for the clipboard. The remake since 2026-12-18: `BattleOutcome.scrap_wrecks` in `close_prize` and `Commands.CloseTransfer`, and `Market.wreck_holds_value` (`Balance.load_tons` is `0x14c60`); tests/transfer.gd.
- With no screens (`World.finish_battle` with its report) it fills the winner's free places first.
- That the winner sits on the left is the remake's reading of the argument order.
- The prize can be looted through the clipboard as usual.

## A fleet defending its port

`FUN_0002dcb0(battle)` runs after the ships are placed (`0x26a21`, `0x26c54`). It acts in a port battle (0x9e778) whose defender is a nation under 5 and not the neutrals. It walks the owner's 20 fleets, listing those in the port (`FUN_000d64e0`, `FUN_000d6550`: berthed at the port's cell) at +0xa20ba, with the count at +0xa210a.
- A pirate owner's fleet serving the attacker (+0x256) can be listed but not chosen.
- The best fleet is the one with the most guns manned (`FUN_000d5b80`), which must be at least 1. `FUN_00113c20` is called but its result is overwritten.
- A computer owner sends it out:
  - 0x9e778 becomes 0, so it is a fleet battle
  - +0x142 is the fleet
  - `FUN_0002b090` places the ships again, with no fort
  - +0xa54c6 = 1, +0xa27da = 1, and `0x1b493c` (surrender with no fort) is cleared
  - with screens, box 4 of `FUN_00038a40`, [CPU use defend fleet]
- A human owner gets `FUN_0002e270`:
  - a board at (100, 200) with [select defend fleet] and [Verteidiger], and the `Hafenverteidigung1` / `2` buttons (`FUN_0003b563`, enabled by `FUN_0003ba10`)
  - the buttons step through the fleets and the fort, and each step places the choice on the field (`0x2e4c5`, `0x2e590`; the fort back at `0x2e1b8`, with 0x9e778 = 1, the dummy fleet +0x9e77a, +0xa54c6 = 0, and `0x1b493c` set again when `FUN_00113480` is above 0)
  - Enter takes the choice; Escape leaves at `0x2e0ca`
- Online (the remake's own, since 2026-12-18) a human owner at another machine chooses on their own machine's battle view (`Commands.BattleGuard` to the host), and the host's battle stands at clock 0 until they do, as the board holds the local one; a machine that leaves before choosing gets the computer's choice (`BattleHost.choose_guard`; notes/multiplayer.md, step 5).

The port is not at stake in the fleet battle. The remake's attacker may simply come again; +0xa54c6 marks a port defended by a fleet (`FUN_0002dcb0`); after the battle it only lets the news of a hired captain's attack name the port (1.3 `0x4afae`, 1.0 `0x2a572`), and the port-closing at `0x29a66` needs 0x9e778, the port battle, so the port stays out of play, as the remake has it (read 2026-11-17).

The remake:
- `BattleSim.set_defender`, `FleetAI.port_guards` and `best_defender`, `World.defend_port`, tests/port_defence.gd.
- The chooser is in sea_battle.gd on the BPANELX chunk 1 board. It opens on the fort, which is the remake's choice, and its inner layout and the tick button are the remake's own.
- Escape keeps the fort.
- With no screens, the human's port uses the computer's choice.
- Box 4 shows over the field with the clock held.

## Port loot

`FUN_0012b6e0(port, attacker, owner, fleet)` runs at `0x2954f`, in a port battle whose result is the attacker's nation (so not on 0x65, a port with no fort). It returns the loads, kept in `0x1b4940` (cleared at `0x2809c`). The stock is `FUN_000d14e0`, the word at port +0x22 + nation × 4 + slot × 2 for the port's two products. The value is each stock × the goods price `FUN_000d10d0`.
- Attacker not the pirates: nothing when the owner is in the attacker's trade set (+0x303e) or is the neutral town (5). Otherwise the owner's two stocks drop to 0 and are added to the attacker's, held to 999.
- Attacker the pirates (4): the owner's stocks drop to 0 and nothing is added. When the fleet's +0x256 names a master other than 4, that master is credited the value (`FUN_000d9b00` on `0x1f6fdc`, +0x1e80 + nation × 4), the handbook's pirate share.
- `FUN_000db9d0` books into `0x211f40`, at nation × 0x30 + 0x820: categories 0 and 3 for the attacker (value and loads), 6 and 9 for the owner.

`FUN_0002bc40`, with one human side and a port battle (`0x2bf1d`..): a human owner who lost gets box 7. A human attacker who won gets box 9, then box 8 when `0x1b4940` is not 0, with the amount in [fort booty]'s `#`. This confirms the remake's box choice: a human loser at sea gets 10 when one of its ships is in state 0x0e, else 6.

The remake (`BattleOutcome._plunder`, `BattleSim.loot`; tests/battle_outcome.gd, tests/battle_results.gd):
- The owner's stock moves to the attacker's, held to 999; the pirates empty it. The master's credit for a hired pirate is as above.
- `World.war_record` keeps `booty`, `plundered` and `sites_lost` as [count, value], and `forts_won` and `forts_lost` as the fort value a battle took off (categories 1 and 7, `FUN_00039100`; what +0x14a holds is read as that loss).
- A hired captain's master gets the full value of a plundered port as pirate booty (read 2026-11-17 in 1.3 `0x96960`..`0x96978` → `0x182b0`, 1.0 `FUN_0012b6e0` → `FUN_000d9b00`, the master's account +0x1e80), with no news; only the human's settlement pays that account out, so a computer master gets nothing. `BattleOutcome._plunder`, tests/battle_outcome.gd.

## The computer's tactics

Each side has a list at +0x9e6de (attacker) or +0x9e714 (defender): the ships' 0x52-byte entries, their count at +0x28, and flags. +0x2a is the pirates, +0x2c the attacker, +0x2e the defender, +0x30 a port battle (defender's list only), all set at `0x28526`..`0x28573`. An entry's vtable is `0x1a712c` (base `0x1a71b8`, set at `0x32053`).

`FUN_00020eb0`, the side word:
- The score is the sum of slot +8 × 100 / 260: a ship's `FUN_000d4f50`, ((sail byte × s) >> 3) + s, masked with 0xfe, where s is `0x193290`[hull] = 6, 14, 20, 6, 26; a fort's guns × 3.
- The score less the enemy's gives the level: 16 from 40, 8 from 15, 4 from −15, 2 from −40, else 1.
- The role adds 0x80 pirates, 0x40 attacker, 0x20 defender. A pirate attacker gets all the levels (0x1f). A pirate defender at level 4 or more gets 0x1c.
- Truce (list vtable slot +4 sets the flag, +8 reads the other's), cleared each step, then unless byte +0x15 is set:
  - at level 1, a defender or a non-pirate attacker offers
  - an attacker at level 1 on the first step (+0x14) sets +0x15 and never offers again after that step
  - a non-pirate defender takes the other side's offer

`FUN_00021400`, the ship's flags:
- Firepower = (100 − damage) × 0.01 × broadside (slot +0xc: servable guns, halved above 1) × 2: above 15 is 0x80, 8..15 is 0x40, under 8 is 0x20.
- The hull (slot +0x3c): 0x10 for brig or corvette, else 8.
- For the two cargo slots: goods 3, 9 or 12 (spices, precious metal, ivory) with more than 1 load add 6; more than 4 loads of anything add 4.
- Crew (slot +0x24) / the crew maximum (slot +0x20), divided as integers before × 100, must reach 70 for bit 1, so only a full crew has it.

`FUN_000211a0`, the order (entry +0x10). The row is `0x190164`[index of the word in `0x1901b8`], 6 bytes. `FUN_00021930` tests a mask: each group it names (0xe0, 0x18, 4, 2, 1) must meet the ship. Starting at 5 unless the order is 1 or 2:
- byte +4 meets: 5 unless 1 or 2
- byte +3: 4 (guard), unless 1; byte +2: 3 (ram), unless 1; byte +1: 2 (board), unless 1. In a port battle each of these gives 5 unless 1 or 2.
- byte +0: 1 (flee), unless its own side has the fort
- order 5 with no broadsides left (slot +0x10, shot / broadside rounded up): 1 against a fort, else 3

| Word | +0 flee | +1 board | +2 ram | +3 guard | +4 attack |
| --- | --- | --- | --- | --- | --- |
| df, bc | | c0 | 30 | | e8 |
| a2 | 30 | | | | e0 |
| a1 | f0 | | | | e8 |
| 50, 30 | | c1 | | | e0 |
| 48 | | 81 | | | e0 |
| 44, 42, 41 | | | | | e0 |
| 28 | 22 | 81 | | | e0 |
| 24 | 66 | | | | e0 |
| 22 | 66 | | | f0 | e8 |
| 21 | 66 | | | e0 | |

`FUN_00021580`, the commands. `FUN_000217d0` sorts each entry's targets by distance: enemies for orders 1, 2, 3, 5, its own side for 4. Order 5 is slot +0x50, `FUN_0003f710`, command 1 (1.3: the vtable `0x1728a8`, slot +0x50 `0x50e50` → `0x5a0c0`; see "The chase and the approach to a fort"). Order 2 is +0x5c, `FUN_0003f930`, command 0xf. Order 3 is +0x60, `FUN_0003f9b0`, command 0x10. Order 1 is +0x64, `FUN_0003f7c0`. Order 4 calls +0x54, `FUN_0003fa30`, command 0x11, for each friend with order 1 in turn, so the farthest stands; with no such friend it flees.
- Command 0xf sails to the target's cell (`FUN_0003d530`) and becomes 0xc there, with a boarding round every 120 units (`FUN_00040540`), and it draws the target into boarding too.
- Command 0x10 (`FUN_0003d310`) sails onto the target, rams (`FUN_000144d0`) and turns to 0xf.
- Command 0x11 (`FUN_0003d830`) keeps near the friend and uses the ship's gun range.
- `FUN_0003f7c0` tries the screen's left or right edge (x 0 or 0x27e, by the ship's byte +0xb2), every 30 of y, and takes the shortest path. Command 0xd then sails it, and `FUN_0003cfc0` takes the ship over the edge: state and command 0x0e.

The remake (`BattleSim._control`, `side_word`, `ship_flags`, `ship_order`, `_truce_step`; tests/battle_tactics.gd):
- It follows the above. Since 2026-12-18 the unseen fight runs the controllers every pass, and the shown fight on the 300 timer or the call, as 1.3 does ("The battle clock"); before, every 30 clock units.
- A fort always fires at the nearest enemy.
- Fleeing goes to the nearest edge cell of the field, not by byte +0xb2. The ship then sails over it (`_sail_off`).
- The boarded ship does not turn to board back.
- A ship goes alongside rather than onto the target's cell.
- The guard's firing rule, read 2026-11-17 in 1.3 (`0x586a7`..`0x5880d`, `0x58aa6`; 1.0 `FUN_0003d830`, constants `0x19c538`/`0x19c53c`/`0x19c540`): with R its range-table value, it stays close while within 0.074 R of its friend and comes back only under 0.035 R; while close it fires on the enemy nearest itself among those within gun range (0.111 R) of the friend, and otherwise sails to the friend. The remake had fired at the enemy nearest the friend at any distance (`BattleSim._obey` "guard", tests/battle_tactics.gd).

A ten-year run after this: 34 ports changed hands (seed 5), about 55 s, so the wars still move.

## Wind and the firing arc

The battle wind is set at `0x28691`..`0x28763`:
- `FUN_000d7540` gives the local direction and strength at the battle. With the direction clamped to 0..7, w = (direction + 5) % 8, with 8 for 0. A strength of 0 (clamped to 0..16) gives w = 0.
- With no human in the battle w is 0, so computer battles have no wind.
- w goes into the map object's word +0x20. The rose's frame (+0x873 of the panel at +0x990bc) is (w + 3) % 8 + 1, or 0 in a calm.

`FUN_0003e750`, the wind term, by the hex heading +0x30bf (0..5). `FUN_0003ed50` draws them as pictures 1, 5, 9, 13, 17, 21: up-left, up-right, right, down-right, down-left, left.
- Each w names two headings beside the wind, and for odd cases the one between: 1: 0, 2 with 1; 2: 1, 3 with 2; 3: 2, 4 with 3; 4: 3, 4; 5: 3, 5 with 4; 6: 4, 0 with 5; 7: 5, 1 with 0; 8: 0, 1.
- Those two give +2, the middle one +4, their opposites −2 and −4. Cells 5..10 would add a current, but no level has such cells (the .HEX files hold 0..4).
- The total then maps in sequence: −4 → −2 → −1, −2 → −1, 2 → 1, 4 → 2. So the earlier note that −4 becomes −2 was wrong: every favourable heading gives −1.
- The term adds to the time per pixel, so w names where the wind comes from. Sailing into it takes up to 4 clock units a pixel longer, and sailing with it 2 shorter. w runs clockwise: 1 north-east, 2 east, 3 south-east, 4 south, 5 south-west, 6 west, 7 north-west, 8 north.

`FUN_0003ed50`, the turn: the picture heading +0x30bd turns the short way toward its goal every 8 clock units (50 in state 0xc): 1 picture, 2 while more than 8 away. The goal is the hex heading's picture under way, and `FUN_0003ef40` with +1 between 8 and 10.

`FUN_0003ef40`: the bearing is (angle / 15 + 9) % 24, from the arctangent with `FUN_00031aa0`'s quadrant (+360 or +180). With d = (bearing − heading) mod 24, it returns bearing + 6 (+0x3159 = 0) when d > 24 − d, else bearing − 6 (+0x3159 = 1). So a ship turns to lie 90° off the bearing, on the nearer side. `FUN_00041980` fires when the heading equals that, and otherwise turns (+1 = 8). For a fort, `FUN_0003e4f0` sets the picture straight from `FUN_0003f160`.

The remake (`BattleSim.battle_wind`, `wind_term`, `pixel_time`, `abeam`, `_turn`; tests/battle_wind.gd):
- It follows the above. The bearing is the original's chopped arithmetic since 2026-12-18 (`BattleSim.bearing`, see "The commands in 1.3"); `heading_toward`, which rounds, is kept for the ships' own courses, and the hex heading of a step is taken from its direction, not the path's stored value.
- A ship on a move order keeps its course and fires only if the target happens to lie abeam; that rule is the remake's.
- The fort fires without turning.
- The 50-unit turn of a struck ship is not used, since struck ships stop turning.

## The commands in 1.3 (read 2026-12-18)

Each re-read in the 1.3 disassembly and built the same day (`BattleSim`, tests/battle_orders.gd, tests/battle_wind.gd). Before, the remake differed as the TODO's items E to K said.

- The pass (`0x58f20`): the turn `0x59720` (not in state 0x0e), for a fort its picture (`0x59b20`), then the shot under way `0x59cb0` while +0x3f is set, then the move byte +1. With +1 = 9 in state 6 it fires (`0x5a5d0`) with no test of the heading (`0x59106`..`0x5910e`). The turn's goal for +1 in 8..10 is the abeam heading (`0x597b6`..`0x59897`), so an engaged ship goes on turning abeam while it fires. Remake: `_broadside` keeps `firing` as +1 = 9, set when the ship is abeam with a gun to serve (`0x5a530`; with no shot yet it sets the time so the first comes at once), and then skips the heading test.
- The bearing (`0x598f0`..`0x59a62`): dx, dy = chop(own point − chopped point of the target, the middle of its box `0x50120`/`0x50140`); a = atan(dy / dx) × 57.29577951 (`0x168034`); the quadrant `0x50b70` from the own point A and A + (dx, dy): +360 (`0x168040`) up and right, +180 (`0x16803c`) left or straight up or down, none down and right or straight right; heading = (chop(a) / 15 + 9) mod 24. Then `0x571f0` gives the turns both ways, and with the clockwise one the longer the result is bearing + 6 (`0x168048`, +0x3159 = 0), else bearing − 6 (`0x168044`, + 24 below 0). Remake: `BattleSim.bearing`, `abeam`. Two units on one pixel give 0 / 0, which the x87 turns into its integer indefinite; the remake takes east.
- The turn (`0x59720`): the count +0x44 gets the clock less +0x48; while it holds more than 8 (50 in state 0xc), 8 comes off and the heading steps (`0x5976a`: `cmp ebp, eax; jge` out, so 8 is not yet a step). With no human the count is set to 9 and the heading put on the goal. Remake: `_turn` (`>`).
- The hold (`0x5bf00`, the default command): reach = chop(R × 0.074), a fort's chop(that × 1.2); the enemies (owner +0x48 differs, state not 0x0b, `0x5b390` clear) with distance under it, the distance chop(√(dx² + dy²)) of the chopped differences, sorted by a bubble sort that swaps only the greater, so of equals the first. If the nearest is the current target and +1 is neither 8 nor 5, nothing changes (`0x5c212`..`0x5c22f`). Otherwise it becomes the target, and the ship turns (+1 = 8) or, abeam, engages (`0x5a530`). With none in reach +1 = 5 (`0x5c26e`): no further reach for the held target. Remake: `_fire_in_range`, `_nearest_enemy`, `gap`, `open_reach`.
- The attack (`0x59f00`, 1.0 `FUN_0003f550`): engaged (+1 = 9) it stops (+1 = 5) only once the distance passes R′ × 0.111 (`0x5a08d`, R′ a fort's chop(R × 1.2)); else, at or within chop(R′ × 0.074) (`0x5a3b0`, `jge`), it turns abeam and engages there; a fort engages at once. Exactly at the reach a ship sailing a way sails on, and under it a non-corvette under way sails on to the end of its run, unless it is abeam (see "The chase and the approach to a fort"). Remake: `_in_reach` (`<=` since 2026-12-18), `keep_reach`, `_run_on`.
- The shot under way (`0x59cb0`, 1.0 `FUN_0003f2d0`). The flight (`0x57fb0`) sets on every pass, after the pass itself, the nearest unit of another owner as its target (`0x580de`..`0x58242`, by the box corners, every unit, the sunk too) through `0x59c90`, which sets +0x3f and keeps the command in +0x43. Then, while +0x3f holds: a target out of the fight (`0x4e5e0`: state 0x0b, 0x0c, 0x0e, 0x13 or command 0x12) clears +0x3f and +0x41. Reach chop(R × 0.074) (`0x168064`), × 1.2 for a fort (`0x168068`). Not engaged (+0x41 clear), within reach and in the arc, it engages: `0x5a530` with the course byte +1 put back after (`0x59e42`..`0x59e4c`), +0x41 = 1. Out of reach it is no longer engaged. Engaged, it fires (`0x5a5d0`) while the arc holds and is no longer engaged when it fails. The arc: x = (abeam − 6) mod 24 against the heading, 3 to 9 steps either way (`0x59de7`..`0x59e3e`, `0x59e78`..`0x59ecf`), so the target bears 45 to 135 degrees off the bow. A changed command clears +0x3f (`0x59ee2`). Only the flight calls `0x59c90`; the human's path to it is menu code 13 (icon 12 "?"), which no menu mode shows. Remake: `_fire_under_way`, `_in_arc`, `_nearest_other`, from the "flee" order.
- Boarding (`0x583c0`, commands 0xc and 0xf): in 0xc the ship turns abeam of its target (+1 = 8) and, abeam, runs the round `0x5ad40`, which needs the clock to be more than 120 past +0x52 (`0x5ad4c`, `jle` out). EBX = 2 when the target boards it back (its +0x318e is this ship and its command 0xc) only keeps this ship's boarding sound (`0x4fe30`) from playing twice; the round itself (`0xb74b0`) is the same. If the target's cell (+0x94) is no longer the one kept (+0x5a), the command becomes 0xf. In 0xf, with the path's cell on the target's and the ship not under way (+1 ≠ 4), the command becomes 0xc, the cell is kept and +0x52 = clock − 120 (`0x5ad30`), so the first round can come on the next pass; and a target that is neither boarding nor chasing is set on this ship (`0x584a2`..`0x584c5` → `0x5a250`: its target this ship and, a ship, command 0xf; not with command 0x12). Remake: the "board" and "ram" orders (`order.held`, `_board_back`); the remake's arrival is still `_alongside`.
- The prize screen (`0xaeaa0`) goes by the winner's human byte (+0x3034), not by who sits at the screen. In the remake a hot-seat human not in the chair who wins (attacked by the human in the chair, as the split-screen fight's other side) has the "Prise" fleet put among their own fleets (`BattleOutcome._open_prize`, `prize_holder`); when the results close the game lends them the chair for the transfer and gives it back after (`game.gd` `_on_results_closed`, `_give_seat_back`). A fight fought unseen fills their fleet at once (`close_prize`). A human at another machine (online) has the world lent to their machine for the transfer since 2026-12-18 (`Game._lend_prize`, notes/multiplayer.md step 5); only one whose machine is away or leaves gets the share-out. tests/hot_seat_prize.gd, tests/online_prize.gd.

## Split-screen battle

Handbook 2, 5.2 (Mehrspielergefecht) and the code agree. 1.3 has the same constants (`0x4d7ba` for `0x2daea`).

- `FUN_0002b090`: with both sides human, 0x9e76e is the mouse, for the attacker at +0x136, and 0x9e76c the keyboard, for the defender at +0x13a. A lone human defender keeps the mouse. 0x9e770 and 0x9e772 are the mouse's and the keyboard's nations.
- `FUN_0002c420(view)`: 0 the whole screen, 1 the left half clipped to x 0..0x13b, 2 the right clipped to 0x145..0x280, each with its own scroll (`0x1b47a8` and `0x1b47b0`). Marks go only on a half's own ships (`0x2c9a8`), and each half has its own boards (0xa27de.. left, 0xa3e4a.. right).
- `0x2daea`: `FUN_0011f150(x 0x13b, bottom 0xfa, height 0x32, width 0xa, colour 0)` fills x 315..324, y 201..250. Nothing else writes those columns. The remake has the whole strip in colour 0, black.
- `0x32a98`: the left half's right scroll zone starts at 0x139, and the mouse is limited to 0x13b (`FUN_00123a10`); the remake puts it back there (`SeaBattle._edge_scroll`). `0x331e0`: it starts at (160, 240), edge margin 40. The boards are kept in their half (`FUN_0003a230`).
- `0x34b9c`, only while 0x9e76c is set: the second human's keys, a stage in `local_1c`. Stage 0: arrows highlight the next unit that way (the block at `0x1b59d4`, `local_21c` 1 left, 2 right, 3 down, 4 up), 1-9 and 0 pick by the number at +0x2d6, with the German Shift digits (! " § $ % & / ( ) =) adding, Esc lets all go, Space opens the menu at the ship. Stage 1: the menu, arrows moving on its 3 x 3 grid from the middle (`local_23c`, `local_238`, clamped to -1..1). Stage 2: the free pointer, arrows by a step of 5 that grows by 1 while held, clamped to 0x271 x 0x1d2. Stages 3 and 4: the target. Esc goes back. Shift+arrows scroll 20. `c` flips the truce at 0xa54ca + `0x1b47e8` × 2.
- Single player has none of those keys. `+` and `-` work for all (`0x2b`, `0x2d`), and Alt+X ends the battle (`0x2d00`).
- `FUN_0002dcb0`: a human holding the port chooses the defender; on a split that is the keyboard.

Used: `SeaBattle.split_screen`, `open_second`, `_key_space`, `_key_arrow`, `_near`, `_key_number`, `_keyboard_half`, `Game._split_battle`, tests/hot_seat.gd. BBACK08 goes from fine to coarse ripples left to right, so the halves' seas differ by the picture.

### The battle's menus

`FUN_0003bcf0(menu, mode)` sets +0x1668, and `FUN_0003bb40` lays the symbols: nine places 25 apart around the pointer (`0x190530`, 3 x 3), and by mode the BMENUX number (1-based) on each place (`0x190380`, 36 bytes a mode; 1.3 `0x152724`, the same). BMENUX chunk 2 (75 x 90) is an empty buffer, so no board stands behind them.

- 0 anchor, select, i in a row; 1 the same with the shield under; 2 sail, route; 3 flag, sail, route; 4 grapple, sword, ram; 5 tick; 6 grapple, sword, ram over anchor, select, i over sail, route; 7 the same with the shield; 8 and 10 the sword; 9 the i; 11 sword, i.
- Mouse, `0x34273`..`0x34636`: the number of own ships in hand (+0x21e) and what is under the pointer. An own ship: 0 with one in hand, 1 with more, none with none. Free water, with ships in hand: 3 at the edge, else 2. A foe, with ships in hand: 4, or 8 in a port battle. The side holding the port (0x13a in a port battle): 9 on its own, 10 on a foe, else none.
- Keyboard, `0x35e84`: 6, 7 with ships in hand, and 11 for the side holding a port.
- 1.3's mouse chooser is `0x52c24`..`0x52f48`, the same (read 2026-12-31). Its locals: +0x66 the units in hand, +0x8e over an own unit, +0x7e over a foe, +0x82 an own unit of the side holding the port, +0x72 a free cell, +0x76 outside the edge's rectangle. A foe with ships in hand is mode 4 (`0x52e7d`), or 8 in a port battle (`0x52e9b`, +0x9e778), so a press on the fort opens the sword alone; the side holding the port has 9 or 10 (`0x52ea0`..`0x52eeb`); 12 is no menu.

Used: `SeaBattle.MENU_MODES`, `_open_menu`, `_key_menu`.

#### The orders

Read in 1.3 on 2026-12-31, and used from then (`SeaBattle._order_selected`, `_in_hand`, `_act`, `_key_space`, `Commands.BattleOrder`; tests/sea_battle.gd, tests/port_defence.gd). The symbol under the pointer as the button comes up goes through the table at `0x51390`; the keys have the same orders at `0x5457c`..`0x55087`.

- **In hand** is `0x4ead0`: byte +0 of the unit's entry (set by `0x4ea80`), 0 for one out of the fight, and always 1 for a fort (+0x87). So a click on a foe is the fort's order with nothing chosen first. The remake had wanted the fort clicked first, and gave no order without it.
- **An order lets the ships go** (`0x4ea80` with 0), as seen on the real game (notes/ghidra/real-game.md). Only a route's point leaves them in hand. The remake had kept them all in hand.
- **The sword** (`0x537c5`..`0x53a4d`): `0x5a0c0` is called only when the unit's shot, word +7 of its ship, is above 0 (`0x538e5`..`0x538eb`). One without keeps the order it had, but is let go with the rest. The controllers' own attacks have no such test. Grapple (`0x5a250`) and ram (`0x5a2a0`) need no shot.
  - The line: 0x20 nomuni when no unit in hand has shot (`0x53a20`), else 0x21 fort_att when a fort is in hand (`0x53872`, `0x53a03`), else 0x16 att. So fort_att is what a fort's gunners say, not what is said to ships sent at a fort, as the remake had it: its section in PLAYER1.DAT is att0, att1 and att3, the att lines less two.
- **The anchor** (`0x5338d`) is for every own unit in hand and the one pressed; `0x5bee0` for each, and one line 0x19. The remake had stopped only the one pressed.
- **The shield** (`0x5347a`): `0x5a2e0` for each unit in hand but the one pressed, which stays in hand; line 0x18.
- **Sail and the flag** (`0x53552`): a new course (`0x5a100`, `0x57790`, `0x58e80`); with the flag and a point past the edge the state is 0x0d. **A route's point** (`0x536e8`) goes after the course the ship has. Both say line 0x17; the remake had been silent for a route.
- Every line's mood is the mean harm (`0x14bf0`) of all the units the order was for, its voice the nation's at +0x9e770.
- **The keys**: sail (`0x5476f`), route (`0x547bd`) and the choice of a foe (`0x54868`) first take the highlighted ship in hand if it is not. A route's pointer starts at the last point of that ship's course (`0x547ef`..`0x54842`), else at the ship. The remake had given these orders to the chosen ships alone, so with none chosen nothing happened.
- Not taken over: the original's call for the controllers also rises when the order reaches no ship at all.

## The battle, settled 2026-11-09

From a real fort fight (save 2, Flåte I's fluyt Axe against Dublin, in DOSBox Staging and again in DOSBox-X with a memory dump) and the binary:
- The held own ship with none in hand shows anchor, select and i in a live fight too (`SeaBattle._open_menu`, tests/sea_battle.gd).
- The ship board (BMENUX "i", `FUN_0003a240` / `FUN_0003a450`) is the chart's fleet panel for one ship, at (4, 72) for the attacker in 1.0 (1.3 places it by the units it is for, see "The ship board in a fight"): the order's GEFECHT word as the title in face 2 ([Ankern] "Kast anker"), the flag, the hull on the plank, GSECT frame 0 with its column arrows two pixels lower than on the chart, the stores, crew, shot and guns 2, 3, 3 and 2 digits wide, the cargo slots without side arrows and the five gauges. A figure is red only at 0. The AUSWERTUNG's board after a click on a row is the same board at (24, 180) or (390, 180) with the ship's name as its title. The remake: `FleetHover.show_unit`, `HoldBoard.fill_ship`, `SeaBattle._update_info`, `BattleResults._update_board`. A press off the board closes it and opens no menu for that press (`0x336fc`: the held flag, the board open and `FUN_00010300` false call `FUN_0003a1d0` and set `local_30`); the remake does this in `SeaBattle._gui_input` and also closes it on Escape, its own (2026-11-19). The defender's place is taken as the mirror.
- Smoke: 1.3's smoke object (`0xa2a30` builds it: +0xa0 the unit, +0xa8 the plume count from `0xa2520`, +0xac the level) gives each of its four plumes a kind at +0x90 + 4i, random(2), in its constructor (`0xa2a0d`); `0xa2d16` reads chunk kind × 3 + level − 1 for each plume. The running game's memory had 0, 1, 1 for the fluyt's three plumes. 1.0's constructor is a bare return, which is why the field looked never written. `SeaBattle._draw_smoke` now picks the kinds so; it had used the side.
- The kraken passes over a ship whose byte +1 is 4 before reading its timer (`0x40d90`); `FUN_0003ccd0` sets 4 as the ship starts its straight run to the next cell, so a ship under way is never taken (`BattleSim._kraken`). The timers (`FUN_00039f50` with EBX 0, so +0xc = 0) run on the battle clock (`FUN_00025ce0`), not real time (`0x25db0`), as the remake has them.
- `0x1b47ec` is `FUN_000164f0(0x15, 0x17) == 0` (`0x28274`): a check of two of the disc's files against the file table, cleared when no human fights. Only a copy that fails it has its ships spring their full leaks, so it is copy protection and stays out of the remake.
- The AUSWERTUNG's title is face 2 (`0x244e3`), as the remake draws it. GEFECHT.TXT holds every key the battle uses, with the same words (the remake joins the file's broken lines).
- An order to several ships speaks once, its mood their mean harm (`0x34d46`..`0x34ecd`, 1.3 `0x533ed`..`0x533f8`: `FUN_000d47f0` summed at +0x1ba over the count at +0x1de); the remake used the first ship's (`SeaBattle._order_selected`). Until 2026-12-04 this was read, and the remake spoke, at the mean morale, but `FUN_000d47f0` is the damage and the leaks (see "Smoke" under the visible battle). The other order paths take the same mean (the attack `0x34f81`, the stop line `0x36910` → `0x369cc`..`0x369f8`, the sailing line `0x37411` → `0x374a9`..`0x374d5`), so a single ship's order speaks at its own harm (`SeaBattle._act` for the anchor). The other lines, such as a ship that starts to sink, take the ship's morale byte +2 (`0x40f5e`).
- Losses: the fort (225 men, 15 cannons, 999 shot) wrecked the 12-gun fluyt within about 6 s of its coming in range; the remake's same match-up (`tools/fort_fight.gd`) takes it out 336 to 452 clock units (4 to 5 s) after the first hit; with volleys on the target's cell, the first ball's flight, and the fort's reach and pace as read on 2026-11-21, it is 256 to 590 units after the first hit, which comes at 195 pixels. A ship under sail is another matter since 2026-12-03 (`_pixel_steps`): `tools/fort_pass.gd` sails a brig (period 10) past the same fort, and over ten passes at each distance it is wrecked every time at 2 cells, 3 and 2 times at 3 and 4 cells, and not struck once at 5 and 6 cells, where every volley falls behind it; at 7 and 8 cells the fort does not fire (run again 2026-12-04). These figures move with the assumed pass: with a pass of 4 it was wrecked every time at 2 to 5 cells, and at 6 cells 15 of 150 volleys struck it; with a pixel each period it was wrecked on every pass at every distance. The start level does not move them, as the clock carries the ships and the guns alike.

## Flight, and who sees a battle (2026-11-19)

- Flight edge: a fleeing ship sails for the side of the field opposite where its own side started (handbook 2, "Strid, våpenhvile": "sette kurs for den kanten av skjermen der du ikke startet slaget"; the user read it so too). The remake mirrors the side's start through the field's middle and takes the nearest edge cell (`BattleSim._flee_edge`, tests/battle_flee.gd). It had taken the edge nearest the ship, so a fleet fled off the edge beside it at the start. The address of the flight's edge choice in HDM.EXE is not read yet.
- Who sees a battle: the screens come only with a human nation on one side. 1.0 `0x2827e`..`0x282d4` and 1.3 `0x48f57` → `FUN_000559c0` count the human byte +0x3034 of the two side nations (+0x136, +0x13a); with none, `0x1b1aa0` (1.3 `0x1a787c`) is set and the fight runs unseen. The engagement (1.0 `0x12b61`..`0x12bcc`) passes the attacker fleet's own nation, so a hired captain fights as the pirates, unseen; its master hears of it ([Piratengefecht1/2], `FUN_000c40c0`). The remake had shown every fight it was handed (`World.call_battle`, now `World.involves_player`).
- The loop this left: a hired captain whose prey sailed off met it again on every one of the pirates' sailing steps, since both fleets lie still after a fight and the attack mark (`FUN_0010eab0`, written at 1.0 `0x12bd6`..`0x12be9` when the target lost no ship) is read only for a human's fleet (1.0 `0x11405e`..`0x114073`, `FUN_00109be0`). Replayed from the user's autosave (December 1541, Henry Morgan's 8 ships against Frankrike 3's one): 26 battle screens in a row before; none after, one unseen fight. The original does the same unseen, so the mark rule is unchanged.
- The box texts are the eleven in GEFECHT.TXT (`CD/HDMEERE/NOR/TEXT/GEFECHT.TXT`); none is "the enemy escaped". A human winner at sea gets box 0, [fleet has won] "Flåten gikk seirende ut av striden".
