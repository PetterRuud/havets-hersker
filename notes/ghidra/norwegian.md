# The Norwegian edition (1.3)

How 1.3 differs from 1.0, the rules compared, the Norwegian texts and what was checked against 1.3's screens. Addresses are 1.0's (`.shots/hdm-fixed.bin`) unless they say 1.3 (`.shots/hdm-no.bin`); 1.3 wins where the two differ. The index of every file is `notes/ghidra.md`.

## Sections

- The Norwegian edition
- 1.3's dates in letters

## The Norwegian edition

`oldgame-no/` is Havets Hersker, version 1.3.980317, in a DOSBox wrapper. The German disc is 1.0.971120. `oldgame-no/HAVETS/TARGET.ISO` is the disc, unpacked to `oldgame-no/CD/` (git-ignored). It is 183650 sectors of 2048 bytes, written on 1998-03-20 at 15:21:02 GMT. Redump has no Havets Hersker; its one disc of 1.3 is *Havets Vargar (Disc 1)*, the Swedish box (http://redump.org/disc/124979/, version 1.3.980317, Danish, Finnish, Norwegian and Swedish), written in the same second but 278544 sectors long. What more is on that one is not known, nor whether the import reads it. `NOR/` on ours is the language layer: TEXT (35 files, code page 850), ANIM (the credits films and HILIGHT), PICTURES (8), SOUND (89), SPEECH (10), DATA (6). HDM.EXE reads it through `SETUP.INI`, `Language = NO`.

It is not the German game translated:
- HDM.EXE was rebuilt. `tools/re/load_le.py` makes `.shots/hdm-no.bin`, whose code object is 0x132a30 bytes against 0x174030 and whose data object starts at 0x150000, not 0x190000. So no address in these notes holds there. A function compare with addresses masked finds 1143 of 3310 German functions unchanged and 76 that differ in the operands. The other 2091 don't match, and much of that is the compiler's new register order and moved record fields (mission records grew by 8 bytes), so the count is not a count of rule changes. Rules compared since are listed below.
- MAP.INI holds eleven maps. MAP1 is new: `data\world11.map`, 26 ports, BasicYear 1500, TimeFact 50, RangeFact 400, Scale 8, with its own goods (`xgoods1`), flags (`xflags1`), films (SANIM6..12), history (`xhist1`) and ship names (`shipswe`, `shipdan`, `shiphan`). Its ports are northern European: Bergen, Bodø, Brügge. The other ten are the German maps in order, as MAP2..MAP11. The strings `TimeFact`, `RangeFact`, `RealFact`, `Festungsliste`, `Werftenliste` and `Produktionsliste` are new in 1.3.
- MISSION.INI: 27 of 52 orders change LOHNGELD and 24 change STRAFEGELD. Every order now pays, where 26 paid nothing in the German file. Order 1 goes from 0 and 0 to 6000 and 10000; order 10 pays 80000, not 100000.
- WORLD08.MAP differs in nine bytes at 317170: a port's name.
- GFONT.FNT, GGOODS, GICONS, PCOMMS, PICONS, INTRO.SMK and INTRO7.SMK differ. MUSIC.INI adds `SuccList=35`. ANIM adds DISTRIB and SANIM6..12.
- The 304 spoken Chronik files are gone: the Chronik has text only, in all 307 entries. The Norwegian HISTORY.TXT is complete. The MAP, GGOODS and GFLAGS text files name the maps, goods and nations.

The user chose 1.3 over 1.0 on 2026-11-04. The remake's logic was mapped on 1.0 and is moved over a rule at a time.

Taken from 1.3 so far: `src/data/text/no.json`, the mission money in src/data/missions.json, and the maps (`tools/decode_worlds.py` reads 1.3's WORLDnn.MAP, so WORLD08's second Stoneville is Greencity). The map names are the Norwegian edition's since (below).

LOHNGELD on an order whose reward is not money: the only read of the money at +0x2f (1.0's +0x27) for payment is the money case (`0xee843`, 1.0's `0x88f4e`). So elsewhere it reaches only the letter's `@lohngeld@`, as `Missions._reward` has it.

Compared and the same in 1.3: the gun ranges, cannon prices, gun bodies, the level table `0x190850` (now `0x1526c0`), the first four men-per-gun figures, yard work, cargo, guns, crew least and most, leaks, speed, ship prices, `0x193a14` (`0x15eacc`), site output, goods prices, site values and `0x193390`. `FUN_00149660` is `0xd1800` with the same rolls; the level is `0x1a6bf4` in 1.3.

`.shots/decomp-no/` is Ghidra's pseudocode for 1.3. `.shots/pairs-1.0-1.3.json` pairs 1475 of 3310 1.0 functions with their 1.3 addresses, by exact match or by the same constants. The scripts are `.shots/fdiff.py`, `pair.py`, `cc.py` (constants that differ in a pair) and `cd.py` (a normalised diff of a pair's C). `FUN_0012d430`'s crew loss now chops (`FUN_000938a0`, `frndint` under rounding control 11, toward zero) where it divided, with the same test against 10000. The men-per-gun figures 5..8 and `0x193620` also have to be found.

### Norwegian is the remake's language

`tools/merge_norwegian.py` links the disc and its NOR folder into `oldgame-no/MERGED`, as `Language = NO` has the game do, and every converter now reads that. So the speech, battle voices, credits, films, menu art, fonts, Chronik and map names are the Norwegian edition's. The 304 spoken Chronik files are gone from `assets/speech`, as they are from this edition, so `chronicle.json`'s voices are empty. Song 35 now loops (`SuccList=35`). `GameText.language` is "no". The goods and nation names are GGOODS.TXT and GFLAGS.TXT. `missions.json` lost its German `source_*` texts. HARBNAME.TXT only covers the random maps' names. The two fixed maps name theirs through `HarbnamesTxt` in `DATA/MAP.INI`: Historisk reads `NOR\text\world01.txt` (Kappstaden, Lisboa, Napoli, Aleksandria, Massawa, Mogadishu, Ny Albion, Newfundland, Hudsonbukta, Fort James) and Østersjøen `world11.txt`. `tools/decode_worlds.py` applies both, and keeps the map's German name as `info_key` for WELTINFO/XWELT1.

GFONT.FNT holds code page 850 from 0x80 on. `GFont.HIGH_CODES` maps those glyphs to their letters; before that an umlaut drew nothing.

The Norwegian HILIGHT.SMK is a blank 16 x 16 stub of 1284 bytes that ffmpeg can't read, so the start menu has no sparkle in this edition, and the remake dropped it.

1.3's MAP.INI gives each map its own nations. MAP2, Historisk, keeps GFLAGS, SANIM1..5 and the Chronik. MAP3..MAP11, the nine other shipped maps, have XFLAGS2 and XFLAGS2.TXT: Montague, Kreuzheim, Espinoza and vabbLargers (spelled so in the file), SANIM9..12 for the four and SANIM5 for the pirates, and empty ChronicleTxt and HistoricalTxt. All of them keep GGOODS. In the remake these are `made_up_nations`, `nations` and `chronicle` in worlds.json, `Balance.nation_names`, `flag_sheet` and `flag_film`, and `World.has_chronicle`. The ships' name lists stay the old ones.

### Rules compared with 1.3

The nation step lines up one to one: `FUN_0012b020` is `0x96040`, `FUN_0012b3d0` `0x963d0`, `FUN_0012d9d0` `0x98d70`, `FUN_0012e200` `0x994f0`, `FUN_0012e260` `0x99550`, `FUN_0012c190` `0x97230`, `FUN_0012c540` `0x97750`, `FUN_0012c5d0` `0x97800`, `FUN_0012e2a0` `0x995a0`. `tools`-free scripts in `.shots/` (`propagate.py`, `rules.py`, `global.py`) then paired 2751 of 3310 functions through the call graph; those later pairs are not all right, as call order shifted in places.

The new thing in the rules is four map factors, set in `FUN_00087120`, each held to 0.1..10 and 1.0 when the key is missing: TimeFact (`0x152364`), RealFact (`0x15236c`), RangeFact (`0x152368`) and Scale (`0x152370`, up to 25, else RangeFact / TimeFact). No map sets RealFact, so the nine functions that read it, the nation step's among them, do what 1.0 did. The ten old maps have 100, 100 and 1, which also changes nothing. So all of this only matters for Østersjøen, with TimeFact 50, RangeFact 400 and Scale 8:
- A round is always the 64 steps, and the turn ends with it (real game on Østersjøen: the question on 15 Oct, the statement on 16 Oct), so the remake's clock stops on `calendar_rounds`, not on the month.
- TimeFact scales the calendar: `0x16420` and `0x162b0` take the month and year from the month word × the factor, `0x8e3d0` a fleet's provisions test, `0xe9ed0` a pay or provisions sum, and the crew loss `0x98822`.
- RangeFact sets what a move costs: on each step `0x8fc98` takes the fleet's speed in tenths (`FUN_0009a7a0`, the slowest ship's `FUN_0009a5c0`) off its counter +0x251, and each time it runs out a move is made and it gets 32 / the factor again (`0x15b90`, `0x15be0`). A move is not a cell, as this note said before 2026-11-07: `FUN_000d0c70` makes one sub-step, 5 to a straight cell and 7 to a diagonal one. The point comes from `0x193490` and `0x193510`: the fleet leaves the centre by sub-steps 1 and 2 (3 on a diagonal), then takes the next cell, turns its direction by 4 and counts down to 0. Read it as 1.6 pixels a move, so 12.0 knots is 232 moves and about 371 pixels a round; the old 30 days gave 360. The marker is still drawn by cell. The remake: `World._sail_step`, `_moves_due`, `_move_once`, `_move_point`, `fleet_position`, and `segment_progress` counts moves. Routes are walked out a cell at a time (`_cell_by_cell`); a new course from inside a cell starts with the reverse of the fleet's direction (`0x10f96a`, `FUN_000d0be0`), so `FUN_000d0c70` counts the sub-steps down to the centre of the cell it stands in, and the search starts from there (`World._way_back`, the first leg of `sea_route`). `Chart._sailing_at` still walks a step's way cell by cell (`before_step`, `set_step_share`).
- Scale divides amounts in the planner (`0xddb79`, `0xddb96`: `fdiv [0x152370]` on the route test's two thresholds, so 31 and 312 a route at level 2 on Østersjøen), and in the buying port's choice (`0x121a8a`, `0x121aa7`, 1.0 `FUN_00110700`). An earlier note said "multiplies". The buying step (`0xd8da0`, 1.0 `FUN_00105fc0`) reads `0x193420` at `0xd8dbb` without the division, so a good is bought only past 250 a load at level 2 while the route was chosen at 31 (`Planner.buy_least`, 2026-11-09).
The crew loss in 1.3 is crew × table × TimeFact × 0.33, chopped (`0x98843`, `0x938a0`), not / 3.

The remake (`Balance.time_fact`, `map_scale`, `timed`, `World._turn_the_calendar`, `Planner.route_least`) has TimeFact on the date, the crew loss, fees (`FUN_000d8f60`), pay (`0x17c75`), sites (`0x17e8b`), the king's protection (`0x180a0`), taxes (`0x18257`) and the provisions warning (`0x8e4d7`). A crew's food is scaled too (`0x9869f`, in `FUN_0012d2f0`'s code), and the pirates' allowance (`0x99272`). Scale is on a route's least gain (`0xddb79`, `0x1219e0`) and the way in weeks (`0x9a2a9`). `0x14b70` (1.0 `FUN_000d4670`), stores lasting chop(TimeFact × 4.0 at `0x166904`) weeks, the weeks being stores / men capped at 99 (`0x148c0`), is `Balance.stores_last` (2026-11-07), used by the hold board's red figure. Its 1.3 callers are the ship-ready test `0x14ba0` (crew, guns manned, stores), the fleet tests `0x1fe00` (1.0 `FUN_000d5b00`) and `0x155f0`, which set widgets' looks in `FUN_0008e2d0` and the transfer screens, and the ship pages. `0x8e6e1`, listed here before, is a human-nation test, not this one. 

Read and the same in 1.3: the new-game roll (`0xd35a0`: `0xd1610`, `0xd2910`, `0xd2680`, `0xd1a60`, `0xd1b60`, `0xd1800`, with the same figures), the pools, the town size, ship on ship (`0xb6af0`), boarding (`0xb74b0`), the zone draws (`0xb0230`, `0xb0140`), and ramming. GGOODS.INI, new in 1.3, repeats the price, factory and output tables exactly, with `Food = 1` on Mat alone.

Across 596 paired functions of the AI, the rounds, events and the setup, the set of number constants is the same in both builds, apart from record offsets. That is a check on the numbers, not on the logic of every branch, and the battle view's code was not covered this way.

### The interface in Norwegian

The scripts keep their English strings as keys. `tools/ui_norwegian.txt` is the table, English|Norsk a line, and `tools/build_ui_text.py` makes src/data/text/ui_no.json. `GameText.start`, from `game.gd`, gives it to Godot's TranslationServer, so labels, buttons and tooltips translate themselves. Formatted strings, returned strings and `draw_string` go through `GameText.ui` or `tr`. Tests that run the rules without the game keep the English keys.

The words follow the edition: the ranks and levels from MAIN.TXT, the treaty letters from INFO.TXT, the promotions from NEWS.TXT [TextRank1..7], and the ship descriptions from DESCRIBE.TXT. Most strings have no counterpart in the game's text, because they are the remake's own wording, and those Norwegian lines are the remake's. They were read through again on 2026-12-24 and settled at the owner's word (issue #32), with eight lines reworded and one word that had stayed English (a mission's reward of "equipment") put in the table.

### Østersjøen, the eleventh map

MAP1, `world11.map`, 26 ports, starts in 1500. `FUN_000e5060` opens the board on the first map that loads, so it is 1.3's default, and the Norwegian copy's high score lists Sverige. Nation 0 is England, as FlagSmk1 and Shipnames1 say, then Sverige, Danmark and Hanseatene; XFLAGS1.TXT opens with [02.Land], so the file's order misleads. Its goods are XGOODS1.INI and .TXT, in the frames of the usual goods. Fisk stands where Bomull does, and the remake keeps the ids. XHIST1.TXT is empty, so it has no Chronik.

The remake has it as chart 10, last, so the old maps keep their numbers, and the start menu opens on it, as in 1.3 (`FUN_000e5060`). The fields are `flag_set`, `flag_films`, `goods`, `basic_year`, `time_fact`, `range_fact`, `scale` in worlds.json, `Balance.flag_set`, `flag_films`, `goods_set`, `site_output`. Choosing it on the board sets the year to 1500 (`0xe5273`). Ship names (SHIP*.TXT) are in no map of the remake yet, and neither are the port texts `xwelt1.txt` and `weltinfo.txt`.

### Ship names and end letters

Each nation holds 200 ship names, 15 bytes each, at `0x1da9ac` (`FUN_000b9d90` and `0xb9b20` load them from the pointers at `0x191020`, or MAP.INI's Shipnames1..5 in 1.3). `FUN_000b9dd0` hands out the next one and wraps at 200 (the counters at `0x1de444`); `0x89069` and `0x126ec2` call it. The remake's `World.name_ship` does this for bought, mission and computer ships, from src/data/ship_names.json. Its order is the file's. `0xb9c14` onward wasn't read, so if the load shuffles the list, the remake's order differs.

The end letters are NEWS.TXT's [TextLooser], [TextComputerLooser], [TextComputerWinner] and [TextWinner*], through `World._said`.

### The harbor panel's two information symbols

`FUN_000a4a50` adds, on a harbor's panel only (`0x1d63c4` set and `0x1d63c5` clear), PCOMMS 12 and 6 on the row at +0x12, +0xae and +0x27 further on, both with the tooltip Hafentafel. The callbacks `0xa2340` and `0xa23c0` run on the mouse entering (1) and leaving (2). The first shows `FUN_0009fea0`: the [Daten] heads of WELTINFO.TXT, then the population `%ld`, `FUN_00109db0`'s spare workforce, `FUN_0010a200`'s mean productivity and `FUN_000d9ab0`'s taxes. The second shows `FUN_000a0100`: the port's own text, by name, from HistoricalTxt. Both draw a box at +10, +0xce, 0xe0 x 0xa5, which runs past the panel's foot. `src/view/map/port_card.gd` has them; `World.town_productivity` is `FUN_0010a200`. Read 2026-11-08: `FUN_0009fea0` writes the [Daten] heads as one text at +8 from the box's top left (`0x9ff29`, `FUN_0012a050`), and each figure as a widget at +0x82, 64 × 18, face 2 (`0x9ff5b`..`0x9ff83`), the rows at +0, +0x12, +0x24, +0x36 (`0x9ffcc`..`0xa005e`); the remake follows that. Before it the box restores a saved picture (`FUN_000dc6b0` with `0x1d5f30`) rather than a fill. Seen on the real game (2026-11-09, Hamburg's card): it is the book's harbor picture (INFOVIEW chunk 0, the fourth) at 0.55, its corner 6 left of and 30 above the box's (matched by correlation, 0.64); the figures stand right in their 64-wide fields; the taxes are `FUN_000d9ab0`'s, a quarter of the people by TimeFact as on the book's page, printed `%ld` with the coin (1886 for 15091 people on Østersjøen; the remake had people / 4 with a thousands point); and under the rows, 22 pixels below the last, `FUN_000adf00` (from `0xa00cf`) writes the mood by the unrest `FUN_0012c790`: under 6 [sehr gluecklich], 12 [gluecklich], 18 [zufrieden], 24 [unzufrieden], 28 [sehr unzufrieden], else [aufstaendisch]. All in `PortCard`, tests/port_card_info.gd. `FUN_00124690` is not the box: it hides the mouse cursor while a drawing overlaps it, and `FUN_00124a40` shows it again. Kristiania has no text in the file, so its second symbol is hidden.

Start on the menu with no game set up used to play the plain map load, with no port roll. It now rolls a game from the board's settings first. The board's defaults (10 ports, 20000000 gold) match `FUN_000e5060`.

Battle numbers: over 310 paired functions of 0x12000..0x46000 the constants that differ are screen places and record offsets, not rule figures.

The two tables left over: 1.0's `0x190874` is four men-per-gun figures followed by another table, and 6, 10, 18, 32 stand at `0x164190` in 1.3. `0x193620` is three entries, 1, 0, 2, the same in both.

Low lots: the scroll covers x 100..553 from y 371. Of the 70 town pictures' cells only one lies wholly below y 371, picture 10's at x 39, and that is left of the scroll. So a rolled site can always be seen and clicked, if some are half covered.

A computer's cargo sale, read 2026-11-07: `FUN_00116420` (sell everything) sells a hold slot only when the port's price (`FUN_001145a0`) passes the goods price (`FUN_000d10d0`); `FUN_001166b0` sells one good. Both price the visit's two goods once through `FUN_00114240`, which starts from the port's wants (+0x1a, +0x1c) and puts the ship's hold good in each place when that good is not one of the port's products (`FUN_000d10b0` against +0x16, +0x18; `FUN_000d1200`). `FUN_00114ee0` then sells only those two goods. So any good but the port's own products sells, at the "other good" price when it is not wanted. 1.3's twins (`FUN_0011f080`, `FUN_001202f0`, `FUN_00120930`) are the same. The remake: `FleetAI.sell_all` (the goods-price test, added) and `unload_good`.

Cargo on a sold ship: `FUN_00115b50` gives each hold slot to `FUN_00114ee0` and `FUN_00114c20`, and `FUN_00114ee0` returns 0 for a good that is not on the port's two lists. So what the market won't take goes with the ship, as `Commands` has it. The pirates' branch (nation 4, `FUN_00114ee0`, read 2026-11-17): any good sells, at the port's price when on the visit's list, else at the mean goods price, with no stock or books touched; and the pirates sell their whole hold in port with `FUN_00115db0` (1.3 `0x120840`). `FleetAI.unload_good`, `pirate_turn`, tests/pirates.gd.

`0x14b70` (`FUN_000d4670`, 4 weeks of stores × TimeFact; see above). On every map but Østersjøen it is the plain 4.

### Harbor fees between nations

`FUN_0012e180`, after each fleet week, runs `FUN_000d8e00` for any fleet in a harbor. The fee comes off the payer and goes to the books at +0xf10 + payer × 0x10, by owner. It is free in one's own port and when either side is not a country (over 3). A fleet that can't pay puts to sea. Only the human's settlement reads those books, so a computer owner never collects. The remake had this only for the human; `World.computer_harbor_fee` does it for computer fleets, and the statement's Fees row (`fees_due`) now fills. "Protection by a nation" stays 0 with one human, and that is right: `FUN_000d91a0`'s only caller is the treaty board's tick (`0xad89d`), so only a human ever pays it.

### The yard, kontor and town against the original's screens

Compared with the MobyGames shots of 1.0 in `original-preview/screenshots`. The remake now follows these:

- Yard board (`FUN_00046da0`): the owner's flag at +45, +17 (`FUN_000b84a0`) and each hull's GSHIPS frame over its black shape on the board (`FUN_00047000`): galleon 8 at +28, +57; frigate 6 at +28, +99; corvette 2 at +32, +136; fluyt 0 at +32, +174; brig 4 at +37, +212. Chunk 1 is the lit frame. The title is font 2 and "Technologie" font 0, both centred. The picture is not dimmed and has no close button: a click on the yard shuts it (`0x4ee9f`), and the fleet board stays open under it. The remake's modal covers the harbor, so a click anywhere off the board shuts it.
- HPANEL chunk 0 has a clear index 0. `assets/harbor/fleet_board.png` had it black; `tools/decode_menu_art.py` writes it now, with HBACK1A's palette.
- Kontor flags: `FUN_000d0a80` asks whether the nation is in the list at the player's +0x303e. The remake colours a flag for every nation in play. Which flags can be clicked is still `FUN_00074690`.
- Kontor title: font 4 (`0x71fbf`). `Lager`, the middle column's name and `Markt` are font 0, centred. The gold (`FUN_000b7cc0`) and the date (`FUN_000b8210`) are on the picture in the top corners, in font 3 by the shot.
- Column counts: the vtable at `0x1a814c` is Storage. Its slot +0x14, `FUN_000772a0`, gives provisions +0x14a, sailors +0x146, 0x7fffffff for shot where +0x14e is set and for cannons where +0x14f is set, -1 otherwise. Only `FUN_001499e0` writes those two bytes, to 1, so every port sells both; `0xb79e8` and `FUN_000b78b0` are widgets, not ports. The dim cannons in the shot are the fleet: `FUN_0007b2d0` asks the middle column for its gun type (slot +8), the fleet class at `0x1a80ec` answers -1 (`0x76620`), and the cannon cell goes dim. The ship and fort class at `0x1a811c` answers with `0x77f40`. `Market.kontor_guns_off` is this rule. `FUN_00075b60` draws 0x7fffffff as the string at `0x19e9e2`, GFONT 0x9e, the sign for no end; the remake's font map has that glyph on "×". Numbers stand over the cell.
- Storage draws only the goods the seller can hold; other cells are bare wood. A switched-off widget (`FUN_000e4ae0`) shows as a shape in the wood: empty cells, the arrows with nothing chosen, the fleet arrows with one fleet, and the sharing buttons with one ship. Read 2026-11-08: `FUN_000e4ae0` sets +0x114 and +0x115 and `FUN_000e4b40` draws the widget plain, then passes every pixel of its box through the table at `0x2274bc` (`FUN_0011e920`, pixel = table[pixel]). `FUN_00120ab0` builds the table at start (`0x7ec56`..`0x7ec8f`) from `pictures\palette.pal` and `pictures\disable.pal`: index 0 stays, a colour equal in both stays, and every other takes the nearest non-black disable colour by the sum of the differences of its 6-bit parts (`0x120bb2`..`0x120c33`). disable.pal is black but for 88..93, the six wood browns, so a switched-off widget is those browns only. `engraved.gdshader` does exactly that per pixel.
- The selector's arrows and the toolbar's four buttons are always on the plank (`FUN_0008a4b0`, `0x7232a`).
- Town: the header is MAIN `Makler` (1.3: "Landstykke"), not the port's name. The good's name on the build scroll is the large face; `FUN_00080ae0` sets font 0 only after it, so the size comes from the shot. The scroll's gold and date are the dark face, font 12.
- Pennants: `FUN_00082390` puts up frame 0x3c on the free lots (kinds 0 and 0x10), from the 40 widgets at +0x74f6, only when a build button is pressed (`0x806f2`). `FUN_00081030` ends it: the right button or Escape takes them in (`FUN_000826a0`), a left click on a free lot takes them in and builds (`FUN_000812e0`), and a left click anywhere else does nothing. So the remake's `selected_good` is the building in hand; it empties on a build, and the door does not work while it is held. The shots of the town with free lots show no pennants.

### The book's lists

`0x12c60c` on: the finance book has [Schiffsliste], [Warenliste], [Festungsliste], [Produktionsliste] and [Werftenliste], and `0x12fa41` [Vermoegen], the sum by kind (`FUN_000da930`'s parts). Columns from `0x12e27e`: name, type, value; goods, place, amount, value; name, level, value; place, good, value; place, level, value. `Market._info_assets`, as two topics in the tree because the remake's tabs fit four across. [Wert BezReparatur], [Wert BezAusbau] and [Wert Verbrauch] are shown since (`market.gd`).

### A session with real input

`.shots/play.gd` (not in git) runs the game in a window and pushes mouse events through the viewport: start, the first help, the port, the harbor by its picture, a purchase, the arsenal by hovering an arrow, a provisions click, the kontor, the chart, the object list, the fleet board, a route, sailing and arrival. Window coordinates are the canvas's × 0.8 at 1280 × 960. It found what the tests couldn't: a hint stayed after a click, hints used English hull names, fleets were "Flåte 1" and not "Flåte A", and `Style.text` centred wrapped labels, which put text outside the news board.

### Hot seat

The original's nation cursor `0x2128e0` gives each nation a round in turn, and with more than one human (`FUN_00109b70`) the flag screen waits for a click on the human's own flag (`0xaa6e8`). `FUN_000aa910` adds to the month word when the cursor wraps.

The remake's `Seats` (src/sim/seats.gd, tests/hot_seat.gd). The rules know one human, "player". The others are parked as nations with "human" set. Each human plays the round's 64 steps. At the end `World.seat_due` is set, and once that human's reports are read `Seats.next` packs their state into their nation entry ("seat" for what a nation has no field for), unpacks the next one's, and renames the owners through ports, nations, treaties, resentment, war_record, pirates and battles. The calendar, the monthly rules and the computers run in the last seat's round. `Game._hand_over` shuts the boards, passes the computers' flags and waits on the next human's.

Since 2026-11-07 the order is the original's. `FUN_000aa910` adds 1 to the cursor at each nation's end, and where it wraps past the pirates (0x190edc = 5) to 0 the month word goes up, whoever plays. So with humans 0 and 2: England, France, Spain, Portugal, the pirates, the month. `World._open_rounds` and `run_rounds` run the cursor from the human whose round is over to the next human, so a one-human game on nation 2 also turns the month before nations 0 and 1 sail. `World.round_order` gives the computers up to the next human, and `Game` shows their flags, stopping for battles, before `_hand_over`.

A human's treaties and other news come at their own round start (`FUN_000a9950` at `0xaa5e0`), so `World.human_round_start` on sitting down (`Seats.sit`) is the original's. The month's news (a hull finished, `[Newship]`) waits the same way: `Game._battle_queued` lets only a battle stop the computers' rounds, so a human after England sees it at their round start, not over the flags. A computer's battle against a parked human is fought then and there (`0x12d99`, `0x3840d`): `Seats.lend_for` gives that human the chair for the battle (`Seats.sit`, lent, with no treaties delivered), and `Game._give_seat_back` returns it. The round itself stops for it: `World.run_rounds` keeps the cursor and the steps left (`round_cursor`, `round_left`), returns at the fleet that brought a battle when the game's screens are up (`stop_for_battles`), with the fleets that have had the step in `round_done`, and `Game` starts it again once the battle and its reports are done. So the fleets of later nations have not sailed yet when a battle is fought, in a one-human game too. The remake's old "While you were away" report is gone. A human's fleets stand still in the others' rounds, as in the original.

### The arsenal

`FUN_000b8f30` is the Zeughaus, the "Förråd" board in the video: HKONTOR chunk 1 (234 × 123) over the fleet board at (400, 91), [Zeughaus] at (408, 125), the port's provisions and sailors in four digits at x 415 and 447, y 159, the sign for no end at 485 and 512, and the arrow matching the one under the mouse at the pair `0x190fe0`[n] (lit GCOMMS 12 or 13). `FUN_0004d960` raises it on the mouse entering a column arrow of the hold (`FUN_000e5150` event 1), and event 2 (`FUN_000b9410`) sets the countdown 0x1da958 that `FUN_000b9420` ends. `Harbor.show_arsenal`.

### Playing any country

`Spielerart_aendern` lets each of the four be human, computer or out. Seen on the real game (2026-11-07): the up arrow runs computer, out, human and round, the down arrow the other way, on every row. The rules have one "player", but any country: `Balance.player_nation` and `World.human_nation`, so `owner_for` gives "player" for that country and its id for England. [MinOnePlayer] stops a game with no human. Tables by country use `Balance.country_id`; own fleets take icon 0..3 by nation, ports by country.

### The transfer screen against the video

The gold and date stand as on the kontor. The fleets' names are over the ships, centred. The left plank has the Flotte symbol first, then the arrows. Four status rows as on the kontor, from (12, 84) and (536, 84), the right ones with the number on the left (the mode at +8 in `FUN_0008a9c0`), which settles where TSHADOWS go. The columns are the kontor's twenty cells with the numbers over them. The arrow planks have GCOMMS 21 between the arrows, and under them the name, order, [Freiraum] and the tons, which is the widget +0x8fa's text.

### The first help

`FUN_00022c80(0x1b1130, key)`, the Einstiegshilfe, shows each tip of FIRST.TXT once, ever: the keys seen are in `data\first.dat`, up to 50, as [size] and [start] lines. `FUN_00022de0` asks whether a key is unseen. `FUN_000231e0` draws it: `pictures\gpanelfh.alb` (`0x1b1644`), 427 × 265 with the parrot, centred 30 above the middle; [First Help] in font 2 at +15, +0x4c, the text in font 0 0x1e under it. The remake's `FirstHelp`, with the seen keys in user://.

Where they fire: NeuesSpiel the new game board (`0x1a3c5`), Spielbeginn1 the first round (`0xaa75b`), Heimathafen1 the harbor and HafenAnlaufen4 a foreign one (`0x4fd9a`), MaklerAufruf1 the town and HafenAnlaufen5 a foreign one (`0x7f147`), HafenAnlaufen3 a foreign kontor (`0x71ac4`), Touch* the mouse over a building, SchiffGekauft1 a purchase (`0x4c6df`), GebäudeBauen1 a build button (`0x806b1`), Worldmapagain back on the chart (`0xa1636`), Flottenverteiler1 and Transferscreen1 the transfer (`0x9609e`), the news codes 0x12 ProviantEnde1, 0x14 Moral1, 0x19 FeindFlotte1 (`0x9cd11`), HafenAnlaufen1 and 2 on arrival (`0x9ccda`), Seegefecht1 and Festungsangriff1 a battle (`0x3311f`, `0x3315c`).

Heimathafen1b (`0x4d972`) comes with a fleet in an own harbor, Touchbuilding (`0x80443`) with the mouse over a site. Seegefecht3 comes with the first own ship going down, Festungsangriff2 with Festungsangriff1, Transferscreen3 with a ship past damage 100, Verhungern1 with the starving crew; those triggers are read from the texts, not the code. Seegefecht2 is wired (`sea_battle.gd`, the first ship taken in hand). HafenAnlaufen6 has no reference in 1.0.

### The start menu in 1.3

`0xe0240`: DBACK1 before a game, DBACK2 with the scroll once byte `0x1a74c1` is set (`0xe0266`). Rows 36 apart: the map's flag, the player type at +0x40 (GCOMMS 0x13 human, 0x12 computer, 0x14 out), the name at +0x5c, 158 wide. The scroll: heads [DSpielziel], [DZielMenge], [DLevel], [DStartjahr], [DKarte] at x 322, y 288 + 28n, the values at x 443. All planks are [DNeu] and so on from MAIN. The purchase box (`FUN_0004b6c0`, 1.3 `0xc81d0`): HPANEL chunk 1, centred (0xa3, 0xad), or with a board open at (8, 0xa0) past mouse x 320, else (0x13d, 0x6e); the question at +0x28, +0x11, 0xd2 wide; GCOMMS 10 at +0x11b, +0x14 for the ship's sheet; GICONS chunk 5 anchors at +0x28 with the choices at +0x3c.

The statement in 1.3 heads [Nachtrag] with the round as a range (`0x27180`, "1. Feb - 14. Feb 1500") and the others with the long month (`0x27450`, "15. Februar 1500"): `World.period_text`, `round_text`. The battle screens' words are GEFECHT.TXT.

### 1.3 against a video of the Swedish edition

A playthrough of *Havets Vargar* on YouTube (6Sm75G3IRdU, 640 × 480, Baltic map) shows these. The binary confirms the first three.

- The date has the day in 1.3. `0x26fa0`: `FUN_00016420` the month, `0x162b0` the day, `0x16470` the year, and "%i %s %i" when the language word at `0x152378` is "svenska", else "%i. %s %i". The 1.0 format is "%s %i". `0x27180` and `0x27450` are the same with a range. `0x162b0`, with s the step (+4), S the steps (+6), d the month's days (`0x1521f4`), T the time factor: below 1, (word mod round(1 / T)) × dT + s (dT − 1) / S; at 1, s (d − 1) / S; above 1, (word × 30T + s (30T − 1) / S) mod 31; always held to 0..d − 1, shown + 1. So the Baltic shows 1 and 16 at a round's start, as the video does. `World.date_text`. The remake's step comes from its day of 30.
- The fleet board has the hold: `0xa59b2` calls `FUN_000b17c0` at +0xca, own by `0x1d63c6`. It is in 1.0 too; the remake had text lines of its own there. `FleetCard._fill_hold`. Its symbols stay on the row, cut into the wood when there is nothing to do. The hold's column arrows show dull at sea.
- The treaty board's headings start at their x; 1.3 keeps (115, 120) and (258, 120) (`0x10bc99`).
- Hints: see "Cursors" and `Game.show_hint`.

### The chart's boards against the original's screens

- The bar's picture is PHEAD (`pictures\phead.alb`), 640 × 58, at (0, 8), with the two planks and the speed gauge's frame and arrows in it, and a Portuguese flag the flag widget covers. `assets/ui/phead.png` replaces the remake's drawn panel. `BezLand` and the date stand right in their fields. The speed gauge is one green bar in that frame.
- PSECT chunk 0, the harbor card, has a clear index 0, which `assets/map/harbor_card.png` had black. It left a black line across the board.
- The tall board has the `Objekt_wechseln` pair beside the flag (+164, +32 and +43, `FUN_000a3770`). The remake steps the fleets with it (`0xa2340`) and shows the fleet's card. The port's name is font 2 by the shot, the status stands left, and the hulls' count is right-aligned like the kontor's.
- The statement's heads run on the line: [Nachtrag], [Laufende Ausgaben], [Laufende Einnahmen], then the month and a colon. Every figure carries its sign, "+ 0" included, by the shot. Its rows come from MAIN. [Gebuehren] reads "Lønninger" in 1.3, the same as [Soldausgaben], so the fee row uses [Zollgebuehren].
- The mission's planks are [MissionJa] and [MissionNein] in font 2 by the shot.

### The fleet board against the original's screen

The user's screenshot of the running game (2026-11-05) settled these. Each hold column has a GICONS picture at the column's x on the hold line (album `0x227d2c`, frames crew 0, provisions 1, shot 7, cannons 11, chunk 1 under the mouse; `0xb2670` and its siblings), and its value has a fixed digit count through `FUN_000dd630`: provisions 2, crew 4, shot 4, cannons 3. The goods selector shows both amounts always, 00 when a slot is empty. The order is orange. The harbor keeps the yard, HMOORING and the moored hulls in view with a fleet chosen; the remake had hidden them, and had drawn HMOORING only in ports with no yard, the wrong way round. The order names are MAIN.TXT's: [Manuelleflotte] is "ingen oppdr.", the German "kein Auftrag". The three share symbols only come with two or more ships (`FUN_000469e0`).

## 1.3's dates in letters

`0xee640`, 1.3's filler of the `@...@` marks, gives `@zeit@` through `0x27450`, the long date, where 1.0's `FUN_000b8080` gave month and year: `Missions._begin_offer`, `World.round_text`.

`@zeit@` reads the date record at mission +0x11 (1.0's +0xd). 1.3's offer `0xef1c0` fills it: +0x11 the month word plus ZEIT (+9), +0x13 the year base, and +0x15 and +0x17 both the round's step count (`0x18ab8e`), so `0x162b0` gives the round's last day. The letter therefore names the last day of round word + ZEIT, and `0xefcac` (1.3's `FUN_000889a0`) fails the order only once the word is past it, so the order lives through that date. The remake printed the day before that round, a round early, and set the deadline on acceptance; since 2026-11-16 both come from the offer (`Missions._begin_offer`, tests/missions.gd). Used. Seen in DOSBox 2026-11-16 on Historisk: order 33 (ZEIT 8) offered 1 January 1540 says "senere enn 30. September 1540" and fails on 1 October, with the ship penalty turned to 20000 as no ship lay at the goal. The statement's two dates were already 1.3's (`0xdc2b0`). `0xfc910` is the book's status bar (INFOVIEW.INI [StatusBar]: flag at 15, country at 75, date at 400): today's long date through `0x27450`, which the remake's book draws (`Market`, `World.date_text(true)`).

The gauge labels were compared with MAIN: Hastighet [Tempo], Last [Ladung], Skade [Schaeden] are the same words as the interface table's. The video's lower case is the Swedish edition's.
