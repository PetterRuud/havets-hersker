# The real game

What was seen running the original in DOSBox: screens, battles, a long game and every action checked. Addresses are 1.0's (`.shots/hdm-fixed.bin`) unless they say 1.3 (`.shots/hdm-no.bin`); 1.3 wins where the two differ. The index of every file is `notes/ghidra.md`.

## Sections

- The ship's page against the real game (2026-11-06)
- The original running
- A long game
- Every action against the real game (2026-11-06)
- Sounds measured on the real game (2026-11-09)

## The ship's page against the real game (2026-11-06)

`FUN_00057ae0`, reached from a right click or the buy box's "i". A right click in the harbor opens the book instead (`0x4eb56`), seen in DOSBox 2026-11-17: on a hull for sale it opens the port's yard page (London, skipsverft, the five hulls with readiness and price), and on a ship of the player's fleet that fleet's page ("flåte A", the ship below it). The remake already opened the yard page over the hulls for sale (`Game._input` takes the right click before the buttons) but the port page over the fleet's own ships; `Harbor.info_target` now gives the fleet there. The ship buttons' own right-click signal, which never fired, is gone. The film fills the 640 x 480 screen, so a 240-high frame is shown at twice its height. `FUN_000570a0` makes two widgets: the whole screen with key 0x1b and the door cursor, which leaves, and (64, 64), 512 x 352 with the hint [Info], where a click lays the text on or takes it off (`FUN_00057180`, flag +0xfb). `FUN_000575d0` and its four twins: the name in font 4 at (64, 64), the text in font 2, 512 wide and justified, the row labels 38 below the last line, the values 190 to the right. `FUN_00057320` prints "%d-%d menn", "2x%d kanoner" (half the guns), tons, knots and leaks, of a new hull at the technology. The colours go through `FUN_00128bf0` with `0x193ad4` and come out yellow, about f8e860; the remake tints the orange faces by `ShipSheet.YELLOW`. Used: `ShipSheet`, tests/news_box.gd.

The hall of fame against the real game (2026-11-06): the rows stand as `FUN_000512b0` says. An empty row reads [kein Eintrag], "Franklin H. Block, III", in font 12. Font 12's letters are a dark edge round a 1-pixel red core, so `tools/make_fonts.py` fills its thicker letters dark too.

The kontor's rename on the real game (2026-11-06): one click blanks the fleet's name where it stands, what is typed shows there in yellow, and Return takes it. No box shows; `FUN_000bb8d0`'s box was not seen on this path. `Market.kontor_rename` does the same.

Small settled points (2026-11-06): GCOMMS 15 is the book's |< and 14 its back arrow; frames 8 and 9 hold stray pixels and are not those. mess1 is a warning box in the queue of reports (`World.settle_debt`, `Game._present_report`). `FUN_00045c70` plays HFANIM at the fort widget's own corner (`FUN_000dcf40`), which is `Harbor.FORT_ORIGIN`.

Ruins, by the user's playing (2026-11-06): a burnt site burns for a few seconds, then stands as a ruin until a new site is built on the lot, which the user remembers as the original's way. Corrected 2026-11-07 from a real-game shot (burnt sites stood in an owner's colour in the remake): the lot sheet's second half is laid out by nation, six ruins for each colour in turn (red, blue, yellow, green, the town's grey), so a ruin is frame 30 + nation × 6 + building, not the built frame + 30; a ruin belongs to no one and takes the grey block. In build mode the pennant stands over a ruin as over an empty lot (`FUN_00082390` takes plot kind 0 and 0x10, holds the lot's fire and draws the pennant on top, `0x8262a`..`0x8268e`). `Plots._factory_frame`, `.shots/check_ruins.gd`.

The new game board against the real game (2026-11-06): it stands at (0x99, 0x69) (`0x1d4ab`), not in the middle. Each row keeps its country's name, centred in the plank's long cell, with the map's flag over the ones painted on DPANEL and the menu list's icon: GCOMMS 0x13 human, 0x12 computer, 0x14 out. [DSpieler] and [DKarte] head the top planks. The remake's "Computer" row text is gone.

Hints: the harbor's buildings and the town's sites and build buttons read MOUSE.TXT by the widget's name ([Makler] "Bymeny", [Kontorgebaeude], [Werft], [Festung], [Produktionsstaetten], [Prod]). The other screens' English hints take MOUSE.TXT's words through tools/ui_norwegian.txt, so code and tests keep their keys. The wheel is [Steuerrad], "Klokka". A hold arrow has one hint per item and direction (`Style.stock_hint`). The sea battle's panel has the "b:" hints (`SeaBattle._panel_hint`).

Hints traced by the code that loads each MOUSE.TXT key (1.0): the frame in EBX says which arrow. HafenFreigabe is the up arrow (`0xb6b8d`), Hafen_sperren the down one. Both expansion arrows are FestungAusbauen (`0xb5d1f`, `0xb5db9`) and both repair arrows FestungReparieren. The fort's columns are FestungsbesatzungInc/Dec, KanonenkugelnInc/Dec, KanonenanzahlInc/Dec. The board's arrows are Objekt_wechseln (`0x47836`), the order plank's FlottenAuftrag (`0xb4207`), the goods selector's FlottenWareDec/Inc (`0xb36c1`), the names Flottenname (`0xa38ac`). The strings at `0x3a8cc`..`0x3aa58` (Angriff, Beobachtung, Flucht, Bewegung, Ankern, Verfolgung) are the ship's status in GEFECHT.TXT, not hints on the menu. No widget hint was found for the ship menu's symbols, so the remake has none. The start menu's boards and the sound board have theirs through `_hint`.

The bar's country name is a field (`0x983fb`, [BezLand]): on the real game a click keeps "England", typing goes on after it, Return takes it. Used: `Bar.edit_name`, `Commands.SetCaptain`. A click outside the field takes the name too, and Escape keeps the old one, as on the real game (checked in DOSBox 2026-11-17; tests/captain_name.gd). The transfer's [Waren_verladen] is its cargo arrows (`0x8c974`). [Mannschaft] at `0x8c84a` goes through `FUN_000dd3f0` with Proviant and Munition, the item cells' names, which the remake's cell tips already say.

An empty bought hull on the real game (2026-11-06): the route can be drawn, and a week later the fleet still lies at London, with no loss and no news. `Commands.SailToPort` and `SteerTo` now leave `World.unmanned` fleets in port. Read 2026-11-17: under the least crew the speed is 0 (`FUN_0010c060`), and `0x8fc98` takes the speed off the move counter, so it never runs out: the drawn route waits and the fleet stays berthed until it has a crew. The remake now keeps the course as the fleet's order and holds it in port while it cannot sail (`World.apply_orders`, tests/chart_route.gd); it had taken the empty fleet out of its berth.

Bar boards against the real game (2026-11-06): the options board's heads stand left at +40, not centred as read for 1.0. The mission letter's lines are 18 apart. A Label's `line_spacing` is added to the face's height, so a step of 18 in font 0 is 0, the news boards' 16 is -2, and the ship page's 23 in font 2 is 0. The treaty board's head stays [Traktater]; the bar's hint alone is [Vertraege].

All 87 films are upscaled (2026-11-06): `assets_hd/video` 248 MB. The slowest frame to decode is a rank film's, 12.5 ms at 10 frames a second. The intro and extro2 are WebP quality 60: frame-to-frame change in 57 sampled pairs is the same as at 82.

## The original running

`brew install dosbox-staging` runs `oldgame-no` with its own setup: mount HAVETS as C, TARGET.ISO as D, machine svga_s3. The driver is a scratch tool: `screencapture -l` of the window and CGEvent input (needs Screen Recording and Accessibility). The game counts mouse movement, one game pixel per window point, so a click goes to the far corner and back to zero the pointer, then moves the exact distance. Window grabs are not true colour: DOSBox's CRT profile and macOS's display conversion shift them, so a colour is only settled from the files (WORLD11.MAP's sea is (45, 97, 138), as in the remake). There is also a Let's Play of the DOS game on YouTube, over 130 parts by Dutchman64; part 29 has a battle at 1:22, the game 1:1 at (320, 179) in the 1280 x 720 video.

Found by running it:
- A round at the first speed takes 31.4 s, not the remake's 12. 0x2128fc is 50 at the start and the wait of each of the 64 steps; `+` takes 5 off, `-` adds 5, each 0.2 s held, and the gauge is (50 - it) / 5, ten notches, empty at the start (`FUN_000a8960`, `0xab095`). `World.run_speed`, `Game.day_seconds`.
- Østersjøen's round is half a month: 1 Jan to 15 Jan, then 16 Jan. `_turn_the_calendar` rounded 0.5 up and showed February. `0x126a3a` is the chop, so TimeFact sums truncate: `Balance.timed`, and the taxes port by port at `0x18243` (population x 0.25 x TimeFact).
- The bar's rank is MAIN [Titel0..7], lower case and abbreviated. Top right the country's name until the human names themself.
- The statement's fee row is [Gebuehren], "Lønninger". The figures' box is 67 wide, not 80. The bar keeps the old gold while the statement is open; the remake shows the new.
- [Zugende] is in INFO, "Er du ferdig med ditt for denne turen?".
- The computers' rounds take about 3 s in all on a new game, then the statement comes.
- The battle's panel stands in the corner at (567, 395), as the video shows, not at (551, 293).
- A left click on the chart takes a port in a box 6 either way around its point, not the remake's 14. A right click opens the book.
- The port board's words are MAIN [PHSperre] and so on, [Angebot], [Bedarf].
- HYARD has three frames: 0 at work, 1 idle, 2 the bare beach. The remake drew 0 always.

### The chosen fleet in the harbor

`FUN_000b89b0` is the ship widget (`FUN_000b8e10` sets its view at +0x125, +0x114 is its side). Frame by hull byte +0x1f, brig, corvette, frigate, fluyt, galleon; the remake uses all of it (`Style.fleet_ship`, `Style.tships_frame`, `Style.harbor_ship`):

| View | Side | Album | Frames |
| --- | --- | --- | --- |
| 0 | other | GSHIPS chunk 2, lit 3 | 2, 1, 3, 4, 0: the chosen fleet in the harbor |
| 0 | 6 | GSHIPS chunk 0 | 4, 2, 6, 0, 8, +1 with the flag at +0x118 (no sails) |
| 0 | 2 | GSHIPS chunk 0 | 16, 14, 18, 12, 20, −1 with the flag |
| 1 | 2 | TSHIPS | 2, 1, 3, 0, 4: the transfer's left side |
| 1 | 6 | TSHIPS | 7, 6, 8, 5, 9: the transfer's right side and the kontor |
| 2 | | HSHIPS | 0, 1, 2, 3, 4, outlined +5: the mooring |

With no ship (+0x23 clear) or at 99 damage (+0x21): TSHIPS 10 on side 6, else 11, and GSHIPS chunk 0 the same. The remake shows the wreck frames at 99 damage in the kontor, transfer and harbor. No real-game shot of a wrecked ship yet.

Read from the real game too: in a new game at London one of each hull was bought and the harbor, kontor, fleet card and mooring matched by pixel at offset 0, the corvette under the mouse as HSHIPS 6. The hulls for sale stay at the mooring beside the chosen fleet. `FUN_000a4210` draws PSHIPS by the plain hull byte; K11's five ships fit frames 0..4 that way.

`FUN_000d5320` adds a ship to a fleet: slot 2 if free, otherwise `random(10)`, then forward with wrap to the first free slot. The real game gave 2, 9, 3, 4, 8. Slots are the record's own place, so every picture draws by slot and a lost ship leaves a gap: `World.ship_slots`, settled when first shown and with the global `randi`, so that it spends no game roll.

### Nasjonalbalanse's three tabs

From `0x60b00`, in the remake as `_book_wealth`, `_book_property` and `WealthGraph`.

- History: `FUN_000da800(nation, months ago)`. The page shows the month word `0x1f6868` modulo 118 (`0x60b01`), so save 2 at 141 months shows 23 and the graph starts over after 118 months.
- Verdier (`0x60d38`): wealth by month, axis from 0.
- Seire/tap (`0x60f91`, `LBVermoegen 2`): each month's change, averaged forward over 12 months at `0x60c7c` and fewer at the oldest end, so it swings most at the left. A "0" stands at the zero line.
- Axis, `FUN_00057de0`: the first of the table `0x19074c` (1000, 5000, 10000, 25000, 50000 and so on to 100000000) above the range, in ten steps. A minimum other than 0 becomes (min / step − 1) × step. So 21 M tops at 25 M, and −400000 to 450000 reads ±500000: both seen on the real game.
- Grid: 300 × 180 at (270, 161), ten columns of 30 (12 months each) and ten rows of 18, a tenth of the axis each: `0x12a7c0` in 1.3 gets the steps 120 / 10 and axis / 10 (`0x134f19`..`0x134f4c`), and the help's own picture `lander` shows them. The remake had 12 columns and 6 rows until 2026-12-28. The lines are the palette's 30 for the grid (`b68548`) and 14, 11, 8 and 5 for the nations (`0x152468`: `da2828`, `4830d2`, `e6e600`, `3cd230`), one pixel of the original's thick. A nation's own little line is `0x12a0b0`: steps of 5, heights 0, 0, -1, 1, 0, 0 of half a text line (`0x164bfc`). The record (`FUN_000586d0`, from `0x60d76`..`0x60dae`) is the rectangle 300 × 180 and the range x 0..120, y 0..the axis, and `FUN_00058850` maps linearly (left + (x − min) · width / range), so a month is 2.5 pixels and the 118 months before the history starts over fill 295 of the 300. Seen on the real game (2026-11-09, the historical map at 62 months, 1. Jan 1540 – 1. Mar 1545): the lines run 155 pixels and carry on past 60 with nothing else changed. The earlier measure of 5 pixels a month was wrong; the remake had 5 and now has 2.5 (`WealthGraph.MONTH_STEP`).
- Eiendom (`0x61500`): flags at x 270, 360, 440, 520 over 40-wide colour keys, then four 300 × 56 grids 84 apart from y 150 (20 × 14 cells, `FUN_00061960`), the title 0x1c above. Capital (+0x303a) to 99,999,999, ports (`FUN_000d3160`) to the map's count, sites (`FUN_000d3390`, by plot owner) to the plots of all ports (`FUN_000d1ac0`), ships to 200. The keys and the bars are boxes 11 high with a lit edge above and to the left and a dark one below and to the right (1.3 `0x135d50`, `0x1359b0`, `0x6afb0`; colours 13, 14, 15, then 10, 11, 12, then 7, 8, 9, then 4, 5, 6), a bar never less than 3 wide: `PropertyBox`.

### A real battle, save 2 at Dublin

The sword (`0xa5029`, the widget `0x1cff74`): lit when `FUN_00113e20` passes for the fleet and what is in sight, and the fleet's nation is the cursor's. For a human's fleet at sea the port branch only wants another nation that is not on the peace list; it does not look at the port's closed byte. The closed ports of a new game are the capitals, and every pair of nations starts at peace (`FUN_0010a6b0`), so their swords are dull until the treaty is cancelled. tests/closed_port.gd. Seen on the real game (DOSBox 2026-11-17): the sword is dull beside a capital at the start.

Attacking a neutral port, seen at Bristol (England, new game): a course into a port and a course out of one both stop on the port's point at sea, with the rose, [InHafen] and the sword lit; berthed, the sword is dull. The sword opens the board against Bristol. `FUN_00113e20`'s port branch wants only another nation that is not on the peace list, so a neutral town counts. Sight is `FUN_0010cd30`'s one point, the same cell here: a fleet six pixels off Færøyene has nothing in sight. Used: `World.in_sight`, the fleet's `at_gate`, cleared when the clock runs. Hovering a fleet shows its route and only its name, no weeks.

The attack symbol lights for a hostile object in sight only: England and the Hanse have no peace with Sweden in save 2. A route must end on open water; a click on a foreign port's flag sets none. The sword opens the board of fleet and fort on a parchment, with the map above, the fort's stores and [Reparasj.]; "Heis seilene" goes on to the field.

Flåte A's card reads seven galleons, a fluyt, a frigate and a corvette. On the field the ten ships match BSHIPSA1 rows at heading 5 as the same seven, one, one and one, and the mouse over the pale-hulled ship reads "Korvett". So row 1 is the corvette, as `0x2b3fe` to `0x2b8c7` says. A held button on the water with a ship in hand shows mode 2, sail and route, at the pointer and 25 to its right, as in `MENU_MODES`; the ship leaves the hand when it gets its order. The driver's homing scrolls the field about 20 pixels a click, so a ship must be aimed at with that added. A sea creature crossed the field (BFUN).

A second try sailed the fleet at the fort. Seen: a dragged box is yellow; a chosen ship's way shows as blue dots about 8 pixels apart (BBIBX chunk 10, 5 × 5), drawn so in `SeaBattle._draw_route` until 2026-12-03, when the remake took a thin dashed line with a dark edge in the same rhythm at the user's word (notes/ghidra/battle.md); flames in the fort are the hit pictures; ships smoke as `FUN_000446d0` says. Dublin's fort with 15 cannons sank or broke the undermanned ten-ship fleet in about a minute and a half at start speed, a figure to test the remake's fights against. The remake, the same ten hulls at about the same crew and guns ordered at a 15-gun fort, five runs: over in 52 to 83 s with 5 to 10 ships sunk and the fort at 97 to 99 damage, the fleet winning four of five. So the pace is of the same order; one real fight cannot say whether the real fort is harder. A second real fight went the same way: the fleet was gone from view after about 2 minutes, and no result had come 5 minutes on, so the real end of a fight like this is still not seen. With ships in hand a held button on an own ship shows mode 1, anchor, select and i in a row, as in `MENU_MODES`; on the fort it is mode 8, the sword alone at the pointer (shot Z10), also as in the table. A third fort fight, run at top speed with no ship left in any corner of the field, still gave no result for minutes, and Alt+X sent through the driver did nothing, so the real end of a lost port attack is not seen. Wrecks drifted east that time and lay against the cape: the wind sets the way.

Wrecks do not lie still. `FUN_0003cdc0` runs `FUN_00041510` for state 0x0c and for state 0x0b at damage over 99 with leaks under the limit: by the wind 0..8 the hex is random(6), 4, 5, 0, random(2), 1, 2, 3, random(2) + 3, and the ship takes that cell if the map leaves it free. On the real game they crossed the field at about 15 pixels a second and lay in a row on its bottom edge. `BattleSim._drift`: read 2026-11-17, `FUN_00041510` (1.3 `0x5ba86`) sets the next hex and moves the wreck through the ship's own move `FUN_0003e4f0` (1.3 `0x58f20`), so it drifts at its sailing pace, a pixel each `pixel_time`; the remake had a measured fixed `DRIFT_TIME`. Read again 2026-12-03: the pace is the sailing count (`BattleSim._pixel_steps`, "Movement" in notes/ghidra/battle.md), and the free cell is one the grid leaves free, where every unit marks its cell but the sunk and those gone off the field, so a ship's cell stops a drift and wrecks drift over one another; a wreck drifts only once its sinking film is over ("Sinking" there).

### A fleet at sea on the real game

Save 2, Flåte A sent from Liverpool to Bergen and caught in the round, near a harbor. The remake's card matched: view with the rose, the sextant and InHafen lit, the attack symbols greyed. Corrected from it: the hold's ten arrows are greyed on the chart, the crew number is red when a ship is short of men, and an empty gauge has no green tips.

`FUN_000e4b10` is not a second greyed style. It is the switch back on (`+0x114` to 0), the pair of `FUN_000e4ae0`; both redraw through `FUN_000e4b40`.

Ship byte +0xa is the mission object code, read by `FUN_0009cf90` for object 1. The kontor's provisions cell returns the pool +0x14a raw (`0x77359`); the ÷100 is in the shown count, `FUN_00076630`.

The hold's numbers (`FUN_000af470`, `FUN_000af860`) use font 9 for red: crew when `FUN_000d45d0` says too few, provisions when `FUN_000d4670` fails, which is no provisions, or more than none with 3 weeks or fewer (no men passes), or when a route (`FUN_0010c1b0`) needs more (`FUN_0010bfa0`). `HoldBoard.hold_font`; the need is `FUN_000d0f10` over the speed, `FUN_0010c1b0`. The ship's board has no goods arrows (`FUN_000ae260`, only `FUN_000aeba0` calls `FUN_000b0500`), as on the real game. The bar holds the statement's capital until the statement closes, seen again on the real game (16 Oct 1511: 5.731.786 until closed, then 5.697.348). On the chart a round runs about two weeks, then asks [Er du ferdig]; the fleet orders step ingen oppdr., handelsflåte, krigsflåte, kaperfart, sjørøveri, patrulje.

### The kontor with a fleet on the real game

Save 2, Flåte A at Liverpool. The layout was right. The fleet column's provisions read in weeks, as on the hold (20), and its crew turns red when short. The status's Last is a share beside its gauge (60), not tons. A greyed symbol is pale tan with its dark lines, not darker than the wood: `engraved.gdshader`.

### The book's pages on the real game

Save 2, October 1511, page by page. Rows stand 18 apart, 20 on the goal page and 28 on the finances, at INI's stops. [Anzahl Flotten] with the seven orders, [Anzahl Schiffe] with the hulls; ports with people, blocked, forts, men, cannons, yards, ships for sale by hull, and the arsenals' sailors and rations. Trade: [HListeName], [HListeWare], [HListeArt], a row per good. Nasjonalbalanse's first tab is a graph of each nation's wealth over the last 23 rounds, red, blue, yellow, green (see "Nasjonalbalanse's three tabs"). Stridsbalanse's first tab is the hulls down and the opponents across (pirates and neutrals last), a green and a red bar each. Finances is one tab; the rest hang under its plus. `Market._book_page`, `_book_war`, `_book_wealth`, `World.wealth_log`, `BattleOutcome._book_versus`.

`FUN_00024d60` at `0x25563`..: the result bars are +0x21 (damage) and +0x20 x 100 / the hull's limit (`FUN_000d50c0`), drawn by `FUN_0011f9a0`.

Timed with the gauge full: a round in about 1.3 s, against 31.4 s at speed 50. Speed moves only while `+`, `-` or an arrow is held: the first step after 0.2 s.

### The fleet card, treaties and 1.3's art

Only five albums differ from 1.0: PCOMMS, GICONS, GGOODS, GFONT and PICONS. The treaty symbols are drawn pictures in 1.3 (wreath, sack, ships), not 1.0's letters; `assets/treaty` and `assets/ui/pcomms*` were 1.0's until now. GGOODS has 16 frames against 1.0's 35, and the Baltic's goods are XGOODS.

The fleet card at sea, seen on the real game (2026-11-09, Østersjøen, a fitted brig from London, .shots/dosbox/shots/seacard1g.png and seacard2g.png): the sea picture with the ship and the wind rose, the symbols, the plank and the hold stand as the remake has them, with the same words. The anchor is greyed while the fleet has no course (it had reached its point) and lit once it has one; the remake had it lit at sea always (`FleetCard`, now greyed with no lane, planned points or destination). The ship stood 4 to 6 pixels lower in the picture than the remake drew it. Settled 2026-11-09: the view's origin is the card's corner + (0x19, 0x3a) (`0xa42cd`..`0xa42e6`, `[ebp+0x62]` x and `[ebp+0x5e]` y), as the remake's `SIGHT`, but the loop over the ten ship records adds 3 to the first row's base 0x38 and 1 to the second row's 0x46 at every record (`0xa4513`, `0xa4516`), so the rows slope: y = 56 + 3·i + 3·(i % 2) for i < 5 and 70 + i + 2·(i % 2) after. The distant ships' loop adds 2 a record to its 0x17 (`0xa4670`). The remake had flat rows; `FleetView.ship_place` and `far_place` now slope, and the brig at place 2 stands within a pixel of the real game's.

GSECT frame 0 is an own fleet's hold, with the shelves and arrows; frame 1 is the bare hull of a foreign fleet. The plank's words are MAIN [Manuelleflotte] and so on. In port the anchor stays, greyed. A click on a port with a fleet lists the fleet first.

The port board's picture has two widgets (`0xa48de`..): `Hafenoberflaeche` (0x1ce290, callback `0xa1660`) and `Festung` (0x1ce194, `0xa08f0`), over the drawn town and fort. Over the fort of an own port the lower half is GSECT frame 2 and the hint [Festung]; the gold on it is the expansion price. The town enters the harbor, and so does the fort of your own port, onto its fort board (corrected 2026-12-20; see the fort board in screens.md): its widget is 115 × 34 at the view + (0x37, 5), picture (406, 5) at the harbor pan (1.3 `0xf62e4`, 1.0 `0xa4807`), and the fort's 46 × 30 at + (0x11, 0xf); a click on the water does nothing (`FleetView.at_town`, tests/port_card_info.gd; the remake had measured 125 × 36 from x 394). The hints (`0xa48b6`..`0xa490e`): the fort widget's is MOUSE [Festung], "Festning", on every port, and the picture's [Hafenoberflaeche1], "Havn", only when the object's owner is the human (`0x1d63c6` = `0x2128e0`) and the scene is a harbor (`0x1d63dc` = 3). Seen on the real game (2026-11-17) on Spain's Cadiz. The remake had switched the picture's mouse off on a port it may not enter, which hid the fort's hint; it now keeps the mouse and only the click needs entry (`FleetView.enterable`, `own_port`, tests/port_card_info.gd).

### The kontor, book and mission board on the real game

- The kontor with no fleet in port is the fort's: flags, Lager, the town's column with men, shot and cannons alone, Marked, [Ausbaustufe] and [Schaeden] for the status. `Market.show_market`, `_kontor_fort_status`.
- `0x71f6e`: +0x2504, the seller, starts as the human's nation, not neutral. The bottom flag has to be pressed for the town's goods.
- Lager shows a port's 5000 provisions as 50: a cell's shown count is slot +0x18 of the column's vtable, `FUN_00076630`, which takes the real count (+0x14) and divides cell 1, provisions, by 100. Cell 0x14 shows the object byte at +0x64. Both versions keep 5000 at `0x19341c` / `0x15243c`.
- The book: INFOVIEW's words, lower case, a plus before what opens, the open topic in red at the left. Each tab is a plank of its own: it ends 9 after its word, the next begins 7 on and its word stands 9 in (measured 2026-12-30 on a free port's page; `Market.INFO_TAB_ROOM`, `INFO_PLANK_ENDS`, both looks). Chunk 0's index 0 is clear: decoded as black it looked dithered. The goal page has rank with the date, score, missions, the goal, and a table of shares (ships, ports, the two at 1 to 5). Two arrows stand at the top left; seen in DOSBox 2026-11-17 they step back through the pages opened, which the remake's arrows do.
- The mission symbol is grey until an order waits, then its seal is red, and a press on the grey one still gives an order. `consider_offer` runs at the round's start only, `FUN_0009d4f0`'s two callers, and at a new game: the first day's seal is red over that first order (seen again in DOSBox 2026-11-07 on Historisk, Østersjøen and Castilo; an earlier note had it grey), and in save 2 a press with no order opened nothing. So one order a round; a finished or refused one brings no new one before the next round. Harbors are drawn at random until a pair fits; the remake took the first port of each role, and only 6 of 52 orders ever fitted on Østersjøen.
- `@zeit@` is the last day of a round, "14. Februar 1500".

### A battle on the real game

Save 2 (Sweden, October 1511) with a war fleet running: the Hansa attacked Königsberg. Seen:
- The defender's box: BPANELX chunk 3 (396 x 161) at (100, 200), [Havneforsvaret], the text, the choice in the big face (the port first, then the fleets), and on the plank the BMENUX ship, hint "Velg flåte", and the tick. The remake had a tall board with arrows.
- The panel in its corner at (567, 395). It is gone on the result box.
- The result box's name is in the big face.
- EVALUERING (`FUN_00024ae0`): no hull names, a hint gives them. Columns 90 apart, a ship every 88 (the icon's 48 + 0x28), every other column starting 44 lower, the first of them. Under each icon at +50 and +62 two bars 70 x 5, red over beige, damage and leaks; both drawn by `FUN_0011f9a0` from the values alone, damage × 70 / 100 and leaks × 100 / limit × 70 / 100 in whole pixels, held to 70 (1.0 `0x25561`..`0x2562e`, read 2026-11-17); there is no sunk case, so a sunk ship's bars are full only when it went down at its limits (`BattleResults._draw_row`). The state is centred under them. The fleet's name is in the big face.
- Orders on the plank: ingen oppdr., handelsflåte, krigsflåte, kaperfart. A report stops the clock and selects its fleet. At full speed a round took under 12 s.
- The fleet card's second symbol steps through what is in sight, and the sword takes the object shown, so it is grey with nothing in sight (handbook 2).

Seen in DOSBox 2026-11-17: a port with its white flag up and the human's flag clicked ends the fight with box 3, "Begge sidene enes om våpenhvile" (the remake's truce, `BattleSim._truce_step`, tests/battle_tactics.gd); and a held left button on water at the field's edge shows the white flag beside sail and route (mode 3), which sails the ship off the field, as the remake has it (`SeaBattle._at_edge`). The hold menus, seen at Königsberg with Flåte G chosen in the defender's box. They come on a held left button, not the right. An own ship in hand: anchor, select, i, 25 apart, as table `0x190380`'s mode 0. Water: sail and route, mode 2. So the side holding the port gets 9 and 10 only with no ships in hand, not always as read from `0x34273`: `SeaBattle._open_menu`. A foe's menu, caught with DOSBox slowed (ctrl+F11): grapple, sword, ram, mode 4. An own ship held with none in hand has mode 0 too, in a port scene with the fleet: the press takes it in hand, so the "none" read at `0x34273` is never reached from a press. `SeaBattle._open_menu`.

The pre-battle screen against the real one (Færøyene, Königsberg): the fort board is the chart's, now `HoldBoard.fort`, with [Tillegg], +n, price, [Reparatur], [Schaeden] and all arrows greyed. The hold is GSECT frame 0 on both boards, also an attacking nation's. Names in the big face. MOUSE [weiter] under the mouse. The repair's price stands only on a damaged fort. `FUN_000b5e30`: under the expansion price, one month a place ordered, or MAIN [Ausbaustop] while a damaged fort is not under repair (Königsberg: +2, 2 måneder). Text for no fort: GEFECHT [keine Festung vorhanden].

The battle's pace now takes `World.ship_fill` and the crew's morale, as `FUN_0010c060`.

EVALUERING for a held fort, seen at Liverpool: the fort on its dark patch, [Hafen nicht besiegt], and the ships with bars; the remake's layout agrees. [harbour has won] on the result box. Sea view at Færøyene: land, rain and panel agree.

## A long game

`.shots/play.gd` drives the real window by mouse from New game, the board's OK and Start to a foreign harbor, through every tip. `.shots/play_battle.gd` does the same through a battle: select, the tip, the hold menu, the sword, results, the chart. The first found the parrot's board lying behind the menu and the battle, which were made after it; `Game._tip` now brings it forward, and a tip holds the battle, as `FUN_00022c80` waits for its click.

tests/long_game.gd runs the game's own loop and answers every board as a click would. `LONG_MONTHS=120` plays ten years with one human and ten at one table. It has no choices of a real player: it answers yes to all and leaves its fleets alone.

## Every action against the real game (2026-11-06)

London, a new game on Østersjøen, driven in DOSBox; shots in `.shots/real/audit_*.png`. `tests/stale_screens.gd` runs the actions and compares each screen with a full redraw.

Hold boards:
- A ship's own hold has 3, 3 and 2 digits for crew, shot and cannons; the fleet's 4, 4 and 3 (`Harbor.HOLD_DIGITS_SHIP`). The shot and cannon pictures of a ship show its gun type.
- Food with no crew reads 99 and none reads 00 (`FUN_000d3fe0`).
- Crew is red below max(least + guns × men per gun, 2 × least) (`FUN_000d45d0`, `World.ship_well_manned`). Shot is red below the cannons (`FUN_000d4650`), though the original redraws only the clicked column, so it can lag.
- A food arrow moves a week for the crew, at least 1, down to what the gold and hold allow, single rations at the end (`FUN_00127b60`). On a fleet it is a week of the whole crew, to the manned ships.
- The cannon arrows are dead on a whole fleet. A bought hull's own board follows the purchase, also when added to a fleet.

Fort board: the same fields as the port card's fort, [Ausbaustufe] and the places, +n, the price, [Reparatur] ja/nein, [Schaeden] and the gauge by damage. The repair arrows grey when they cannot act; the expand pair stays live and warns (mess8, mess7). Cannons are red below the places.

Kontor:
- It opens on what the harbor's board shows: the marked ship, or the fort. The column is headed by the ship's name, and the top field keeps the fleet's.
- Over a pair (`0x7a2b0`): [Einkauf] or [Verkauf], the good, its price, and in font 9 "ø" and the goods price `FUN_000d10d0`. A store has only the head and its price; food is a week for the crew.
- Only an arrow that can act is lit, and a good no arrow can move cannot be chosen.
- With the whole fleet chosen the Lager's cannons are dark under the ∞.

Market prices in 1.3 (`0x11f365`, `0x11f59c`, `Balance.market_scaled`): after the ask or the bid, before the duty, the distance from the goods price is divided by chop((Scale − 1) × 0.5 + 1), 4 on Østersjøen, 1 elsewhere. London: våpen 9.585 neutral, 9.605 Sweden; spannmål 474 and 478; pays 6.785 and 20.812.

Pace (`FUN_0010c060`): the crew term is 128 − ((128 − ratio) × 10 >> 7), so a fuller crew sails faster; the remake had it the wrong way round. The hold term takes all a ship carries, as the Last gauge (`FUN_000d4910`; 40 men: 11 at load 50, 10 at load 100; 59 men: 11 at load 96). A crew at morale byte 80 or more loses a knot. The kontor's number is the calm pace, chopped.

Transfer: food reads in weeks on a fleet and in hundreds, rounded, on the clipboard, and moves a week of the side's crew. The chosen item's name stands over both pairs, and an arrow is lit only with something to move. Leaving with the clipboard full asks [Transout], and sinking asks [Schiff versenken?].

Yard: hull names are lower case as MAIN.TXT has them, and a slot with no order has an empty bar. Town: the site board reads DESCRIBE.TXT's [Produktion], [Prodkosten], [pro Monat], with the month's cost, not the round's. The town's picture and lots are rolled per game, so they differ between runs.

The goal page's share table (`FUN_0005df93`, read 2026-11-08, `0x5e360`..`0x5e4cb`): over the nations in play (+0x3035) only, each one's ships present in its in-use fleets (`FUN_000d65c0`) and its ports (`FUN_000d3160`). A share is 100 × the count / all, 0 when it has none and others have some, and 100 / the nations in play when nobody has any; the third column is (ship share + 5 × port share) / 6. A weighted total, ships / 5 + ports, is worked out but not used for the shares. `World.goal_shares` follows it.

Questions use INFO.TXT's texts. Beside an open board the question box stands at (100, 160) and the warning box at (0x28, 0xa3). The name warning stood at about (145, 177).

### The rest of the pass (2026-11-06)

Mission board and treaty answers, against the real game: the running mission's board has [MissionStop] on its plank and a tick to close, an offered one a cross, and the letter has no lines added to it. The round's treaty answer is a small board with the flag, title and body from INFO.TXT: FV (peace), HV (trade) and KV (coop) with Angebot, Ablehnung, Akzeptanz and Kuendigung, each with a Titel key, `#` being the nation. Seen: [KVAblehnungTitel] and [KVAblehnung] for Sweden. The remake reads these in `Diplomacy._info` and `_board_title`.

Treaties: `FUN_0010a6b0` gives each pair of nations in play a trade and a peace treaty at the start, and clears cooperation and the inboxes; a new game's treaty board shows them in force. `Diplomacy.start_treaties`. The remake had started with none.

Options board: all its heads, rows and values are MAIN.TXT's ([Meldungen], [EigeneFlotten], [An], [Aus] and so on).

The book:
- [Spielziel R2]: [MPunkte], [MAnzahl], indented [MAbgelehnt], [MAngenommen], indented again [MErfolg], [MAktiv]. [Spielziel R3] lists only the ranks reached, with their dates, in the large face.
- The plus of finances, wealth, income and spending steps into a list of its own; the back arrow steps out. Finances: rikdom, inntekt, utgifter. Wealth: three columns, then the five lists with their total at the foot. The list of forts has the places; the wealth page adds the cannons, and shot and garrison are [Wert Verbrauch].
- Income and spending have [Einnahmen R1..R3] and [Ausgaben R1..R4]. `World.trade_log` keeps goods by good and nation, and hulls and sites by type. Their plus lists the months; the remake has one line for the whole span.
- Ships have [Schiff R01..R03] with `Market._info_ship`; the fleets' and ships' goods page lists every good. The trade list holds 17 rows; the war page's last column carries the pirates' and the free towns' flags.

Voyage, seen on the real game: a fleet's news opens its board beside the report and the clock stops, so `fleet_news` carries the fleet. A course onto a port's own cell ends "fleet entering", off it "awaiting orders" (checked against the remake in DOSBox 2026-11-17). A course to London's neighbour took a day. Over a port with a course in hand the short port board shows, the same in the remake (compared in DOSBox 2026-11-17).

A sale at Brügge: spannmål 538, the mean 500, [Verkauf] over the right pair. With d = 4 and byte +0x15 = 19 the formula gives 654 and the Scale step 538. The words stand only over a pair that can move the item. Selling took the load from 87 to 50 and the speed from 10 to 11, and the undo restored them.

Month's end on Østersjøen: 15 Jan's question, then the statement on 16 Jan: wages 170 (20 + 150), taxes 1.244, the king 250, all as `World._on_new_month`.

A repair, run on a scratch copy of the 1.3 exe with the store at file offset 0x1070db changed to give every new fort 40 damage. London, ten places: [Reparatur] nein with 84.000 under it; ja takes 84.000 at once, the fort goes under the scaffolding, and "4 måneder" stands under the price; nein pays it all back. A round later 25%, 51.251, 3 måneder.
- `FUN_000b6480` shows `FUN_000d13f0`(port, 100) always and the months only under +0x138. `FUN_0012dbe0` counts the steps to mended, at most 48, and the board shows (steps + 3) / 4 with [Monat] at 1, else [Monate]. Used: `Planner.repair_months`, `repair_rate`, `Harbor`.
- `FUN_000b60c0`: the damage bar runs red from the left. The remake had it green, had no price or months, and no scaffolding for a repair.

Checked again 2026-11-07: [ShipSpeed] is read at `0x701ba` for ScreenRect, ColGrid (`0x701f3`), ColSpeed, ColCur and Col0..Col4. Only ColGrid (30, the grid lines every 100) and Col0..Col4 (the curves) are drawn; ColSpeed and ColCur are read and never used, and the cross takes palette 19 from `0x19345c`. In INFOVIEW.PIC's palette these are 30 #b68548, 67 #181899, 6 #0caa00, 2 #ffc228, 14 #da2828, 18 #0c0c0c and 19 #101410, which `SpeedGraph` already has. The labels match too: every 500 the strength × 3 (`FUN_0010ead0`) under the grid at half a line, the speed right-aligned 10 left of it, and the two heads above and below. The rose is INFOVIEW chunk 4 at the page's lower left (`0x70916`), [Windrichtung] centred over it, and [Windstaerke] and [Geschwindigkeit] 40 right of it; the rose stands at the page window's left, its y the window's bottom less the rose and one line (`0x70916`..`0x7095f`); the window object ([ebp+0x36] in `FUN_0006e643`) is set in code, not INFOVIEW.INI's [ShipSpeed] graph rect 270/130/320/160. The remake's measured (270, 354) agrees with the left; the window's bottom is set in code not traced (read 2026-11-17). Set beside the real page (2026-11-09, the Hanse's brig Aventurier): the remake's heads, axis figures, rose and both lines stand within a pixel of the original's, so the page rectangle need not be read. Measured on 1.3 on 2026-11-18 (Sweden's galleon Mården, the window grab boxed down to 640 x 480 and the rose matched against `assets/info/rose.png`): the rose's top-left is (270, 354) and the grid's lines run y 130 to 290, the remake's places to the pixel, so the window's untraced bottom is settled by the measure.

Ship's speed page (`0x701ba`), used: `SpeedGraph`, `Market._info_speed`, `World.speed_curves`. The grid is 16 by 16 steps of 100 in [ShipSpeed]'s ScreenRect, labelled every 5 (`FUN_0010ead0`, a strength is 3 knots). For each of the 5 angles and 17 strengths `FUN_0010c330` is drawn in Col0..Col4 (palette 67, 6, 2, 14, 18); the cross, ±5 in palette 19, is the wind and speed now, with [Windstaerke] and [Geschwindigkeit] by the rose, and [Man Unfaehig] when every point is 0. A fleet with no course has heading 8 (`FUN_000d0b70`), which the wind's difference treats as 0. `FUN_00126a3a` is frndint under chop mode, so a speed is cut to tenths: the brig's 8,3 from 11,6 × 0,9 × 0,8.

`FUN_000d4910` is read now: it is the ship's load percent, the same sum as `Balance.fitting_tons` over the hold (`FUN_000d5db0` for a fleet). The fit in the pace was right; 40 men and 13 weeks' stores are 40 tons, 50%.

The branch under income and spending, seen on save 2: the round under way, then eleven past ones, "16. 9. - 30. 9. 1511". A line narrows all the tabs to that round, under [Einnahmen Topic11] and the like with its days. Used: `World.book_rounds`, `book_round`, `Market._info_ledger`.

[Protektion durch] and the income rows by nation: `FUN_000d91a0` has one caller, the treaty board's tick `0xad89d`, so only a human pays them and they are 0 in a game with one. A hot seat's are booked by `World.book_support` as the receiver sits down.

The short port board, with a course in hand: PPANEL frame 7, the card at +44, no sight, symbols or object arrows, the rest of the arrows dull; `PortCard.set_short`. PPANEL frame 7's edge is index 0, so `harbor_panel.png` is now cut out; it had been a black box. [PHOffen] and [PHVoll] are the status texts, and a foreign port's arrows are dull on the full card too.

Treaties, seen in save 2: an offer stands on the board with arrows round its picture. At the round's end, after the statement and the yard's news, each answer has its own board: [KVAblehnungTitel], [FVAblehnungTitel], [FVAkzeptanzTitel], with the bodies, the nation for #.

A treaty offered, from the binary (`FUN_000bc730`): PPANEL chunk 1, 396 × 161, at (135, 173), with a plank in the art; title in font 2 and body at 318 wide as the answers have them, the flag at (471, 195), GCOMMS 6 and 7 at (430, 278) and (462, 278). `FUN_000bccd0`, a treaty cancelled, is the answers' board with [FVKuendigungTitel] and the like. Used: `QuestionBox.ask_treaty`, `treaty_offer.png`. The box had not been scaled to the window, which also made the end of turn's question small. Both seen on scratch copies of the 1.3 exe: `cmp eax, 0xa` at file offset 0x112aa1 made 0x7f, so a nation offers on every round (`FUN_0014c500`), then with treaties cancelled on the board, Denmark's peace and Sweden's trade came as this board; and the three `jne` at 0x112a14, 0x112a49, 0x112a7e nopped, so nations drop what they hold, gave [FVKuendigungTitel] and [HVKuendigungTitel] on the answers' board.

A mission run to its end: Godta at (209, 424); the object waits in the kontor's last cell with its count of 1, and chosen it reads [Einkauf], its name and 0; aboard it lies in the hold's goods as 01. Bodø reached on 6 Jan: the board has the coins, the letter and the tick, its plank bare; the 10.000 shows in the top bar on closing. The remake had no object in the hold or text in the kontor, and its plank held the mission counts. The reward is paid in `FUN_000889a0` before the board, and the bar is only drawn again when it shuts; `Missions.paid_from` and `bar.gold_held`. With two goods aboard the object stands after them, reached by the hold's arrows.

A marked ship in the kontor, seen with four guns and three shot: its column has the cannon by gun type, 2 + type, and shot 6 + type, as its hold; the count of shot is red under the cannons. The whole fleet keeps the plain pictures.

## Sounds measured on the real game (2026-11-09)

Recorded with DOSBox-X's `DX-CAPTURE /A HDM.EXE` (the WAV is written when the game exits; `.shots/dosboxx`).
- The clock: CLOCK.WAV matched against the recording on a log-frequency scale. Four notches below top speed it plays +6 semitones, eight notches below +2, so one semitone a notch with the top at +10, as `Voices.keep_ticking` has it (gauge 0..10, pitch 2^(gauge/12)).
- The hall of fame: each row the strips move plays sound 5 at note 0x3c (`0x51a2d` up, `0x51ab4` down, the same call as the click's sound 1), and sound 5 is the table's entry loaded with no file (`0x12eb9c`: `xor edx, edx`), so the scroll is silent, as the remake is.
- The music's gain: see "Volume" above.
