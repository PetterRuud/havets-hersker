# Where things are in HDM.EXE

Short map of recovered addresses. The binary is `oldgame/HDMEERE/HDM.EXE`, opened as `.shots/hdm-fixed.bin`. File offset 0 is virtual address `0x10000`. The real entry instruction is at `0xD0310`; do not pass that as the load address. Pass a function's entry to the decompiler. An interior address is treated as a file offset and comes back wrong.

The notes are split by subject into `notes/ghidra/`. Version 1.3 (`oldgame-no/`, `.shots/hdm-no.bin`) wins where the two differ: see "The Norwegian edition" in `norwegian.md`, and each rule's 1.3 address where it was checked. A new address goes into the file of its subject, with what it decides and whether the remake uses it.

`FUN_00117740` clamps EAX into EDX..EBX; the prices in `rules.md` call it that way.

## [The rules](ghidra/rules.md)

Prices, ports, production, diplomacy, ranks, missions, the month, levels and the other rules of the world.

- Already in the remake
- Prices (recovered, only partly in the remake)
- Prices checked against 1.3 (2026-11-06)
- Hold and technology (in the remake)
- Population and port pools
- Rank and score
- Ship auto-equip
- Market price
- The map file's harbor record
- Production
- Diplomacy
- The player's fleet orders
- Reefs and sand, cut
- Game goals and the end of the game
- Privateers, patrols and pirates
- Sailor wages
- The land mask
- Passage speed and the local wind
- Nations
- Town plots
- The town pictures' grounds
- Missions
- At sea
- The fleet week
- The month's money
- Towns over the months
- The player's harbor actions
- The kontor's money
- Ordered fleets on the way
- Sea transfers and income kinds
- Events and messages
- The refusals
- Level options
- Burned sites
- Site decay

## [The computer nations](ghidra/ai.md)

The computers' trade and war fleets, the planner, forts, ports, their rounds and running costs.

- Computer trade fleets
- Computer war fleets
- Computer nations: the map of the AI
- The planner, FUN_0014d9d0
- Computer nations: forts, ports and fleets
- Computer fleets at sea
- The computers' rounds
- Computers' running costs and DEFAULT.GAM

## [Battles](ghidra/battle.md)

The battle map and levels, the visible battle, its outcome, the prize, port loot, the computer's tactics, wind and the split screen.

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

## [Screens and boards](ghidra/screens.md)

The harbor, chart, bar, kontor, yard, fort, transfer, book, treaty, mission and option boards, cursors, news and the art.

- Harbor ship pictures
- Harbor view
- Game bar
- Yard board
- The chart
- Harbor panel on the chart
- Cursors
- Buying a ship
- Fort board
- Kontor screen layout
- The yes/no box
- Screen header
- Fleet transfer screen
- Information book
- The treaty board (Vertragstafel)
- Pause and quit
- The opening films
- The mission board
- The options board
- The month's statement
- The round's flag screen
- Harbor card
- News boards
- Closing boards: Escape and the click beside
- Upscaled art

## [The story films](ghidra/films.md)

What the promotions and the two ends show, measured on their pictures.

- RANK1 to 7
- EXTRO1
- EXTRO2

## [Start menu, sound and files](ghidra/menus-sound.md)

The start menu, sound options, music, speech, the Chronik, the hall of fame and saving.

- The start menu
- Sound options
- Music
- Speech
- The Chronik
- The hall of fame
- Save and load
- The help on F1

## [The Norwegian edition (1.3)](ghidra/norwegian.md)

How 1.3 differs from 1.0, the rules compared, the Norwegian texts and what was checked against 1.3's screens.

- The Norwegian edition
- 1.3's dates in letters

## [The real game](ghidra/real-game.md)

What was seen running the original in DOSBox: screens, battles, a long game and every action checked.

- The ship's page against the real game (2026-11-06)
- The original running
- A long game
- Every action against the real game (2026-11-06)
- Sounds measured on the real game (2026-11-09)
