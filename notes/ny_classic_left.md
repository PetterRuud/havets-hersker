# The original's pictures left in "Grafikk: ny"

A survey made on 2026-12-11 on `graphics-overhaul2` at `b1eabbf`, with nothing changed in `src/`,
`tests/` or `assets/`. It lists every picture under `assets/` that the game still draws as the
original's pixel art (or its 4x upscale from `assets_hd/`) when "Grafikk: ny" is on, by screen, with
a suggested way to redraw each.

## Method

- **Static pass.** Every PNG and JPG under `assets/` was checked against the code that loads it,
  including paths built with `%`. A picture counts as replaced when one of these holds:
  - its folder's `ny/x4/` holds a file of the same name (`Style._ny_sheet`, which also takes a
    half-scale `.jpg`);
  - the code draws something else under `GraphicsOptions.scenes`:
    - the harbor's picture mode (`Harbor.picture_mode`, `assets/harbor/ny/`);
    - the town's rendered views (`Plots.town_view`);
    - `LowpolyChart`;
    - the chart's table sides;
    - `Style.banner` over GTITLE, and `Style.plank` over PHEAD (`Bar._set_head_look` hides PHEAD).
- **Live pass.** `.shots/ny_sweep.gd` shoots 47 screens and boards in both looks, each pair back to
  back in one state. `.shots/ny_sweep_battle.gd` adds 8 battle screens. Both run at 1280 x 960;
  the shots are in `.shots/ny_sweep/shots/`.
  - `.shots/ny_sweep.py` marks the regions that are pixel-identical in both looks, after opening
    away the text. The marked shots are in `.shots/ny_sweep/marked/`, the boxes in
    `.shots/ny_sweep/same.json`, and side-by-side pairs in `.shots/ny_sweep/pairs/`.
  - The contact sheet is `.shots/ny_sweep/sheet.png` (`.shots/ny_sweep_sheet.py`). Its colours:
    red means no replacement, orange the original's drawing inside a redrawn board, blue in
    progress, grey left alone on purpose.
- **What the diff cannot see.** A redrawn `ny/x4` board that copied the original's drawing into
  itself is not pixel-identical. Those boards were compared by eye against their originals (the
  "Kept inside a redrawn board" section).

## Headline counts

"Files" counts pictures that ny still draws as the original's and that have no replacement. Shared
pictures are counted once, in the first row. The counts are the sweep's of 2026-12-11; the rows in the sections below
say which have been drawn since (the chart's markers, flags, kontor, book and start menu on
2026-12-11; the boards' drawings, the small icons and pointers, and the films on 2026-12-12).

| Screen | Files left | Original drawing inside a redrawn board | Films | Identical in the live diff |
|---|---|---|---|---|
| Shared by every screen: flags, goods_x, mouse pointers | 13 | – | – | – |
| Chart | 1, plus 4 in progress | – | – | 0 % |
| Port card, fleet card, fleet hover | 4, plus the view's 8 in progress | – | – | 6.5–7 % |
| Harbor (picture mode) and its boards | 2 | 3 (fort board's fort, arsenal's kontor, yard list's shadows and sketch) | – | 0–0.6 % |
| Kontor | 11 (`fort1..7_damage`, `tships`×2, `tcomms`×2) | 1 (the painted harbor at the top) | – | 4.9 % |
| Transfer | shares the kontor's | 1 (the painted water, 3 JPEGs) | – | 6.2 % |
| Book | 4 (`topics` counted with the cards), and the minimap draws the original chart | – | – | 46–52 % |
| Town | 142 (140 lot sheets, now only for the pennants; demolish ×2) | 1 (the factory board's building) | 1 (`manim1`) | 0.1–0.7 % |
| Chart boards (missions, treaties, Chronik, first help, round flags, statement…) | 5 | 3 (treaty flag shadows, Chronik globe frame, statement coins) | 58 (45 news, 12 flags, globe) | 0–82 % |
| Ship sheet, end film | – | – | 7 | 48–49 % |
| Battle | 0 of its own (`bback41`, the developers' level, only) | 2 (fort board's fort; faded ships on the intro's and AUSWERTUNG's paper) | – | 0–2.4 % |
| Start menu, on purpose (`Style.classic`) | 8 | – | 7 (`rank1..7`) | 94–100 % |
| Fonts, on purpose (the user kept the lettering) | 13 | – | – | – |
| Not drawn by the game at all | 18 | – | – | – |

2026-12-12: the small-icons agent drew the mouse pointers, the lot outlines, the factory board's demolish button and the treaty symbols in ny (`tools/comfyui/icons/small/`, README "The small icons and pointers"); the pointers and lot outlines were a bypass and now follow the look (`Style.cursor_image`).

2026-12-12: the films agent drew the ship films, the globe, the twelve round flags with their backdrop and the town's fire in ny (`tools/comfyui/films_ny/`, README "The films"); of the films, the 45 news films and the 2 end films remained the original's (the large board's 26 news films were drawn later the same day; see the films row).

2026-12-12: the mission pictures agent drew the mission letter's 21 pictures in ny (`map/ny/x4/mission_pictures.jpg`, `tools/comfyui/missions_ny/`, README "The mission pictures"), one of the chart boards' five files left.

2026-12-12: the boards agent drew the port card's kontor and yard and the drawings kept inside the redrawn boards (the fort board's castle, the arsenal's kontor, the factory board's building, the yard list's shadows and sketch, the Chronik's globe, the statement's chest and coins, the battle paper's ships) in ny (`tools/comfyui/boards_art/`, README "The boards' drawings"); of "Kept inside a redrawn board" the treaty board's flag shadows, the kontor's top and the transfer's water were done before, so none is left.

In total, 194 files are still drawn as the original's in ny, not counting the two on-purpose groups
(start menu and fonts). Leaving out the town's 140 lot sheets and the 12 sheets now in progress (the
chart's 4 markers and the card view's 8), 42 remain. On top of those come 10 kinds of
redrawn board (14 files) that keep an original drawing inside, and 66 films (45 news, 12 round flags, 5 ship films,
2 end films, the globe and the town fire).

## The sweep again (2026-12-12)

Shot again on 2026-12-12 at `e371c73` with the same scripts (`.shots/ny_sweep/`, `run5.log`). Every
screen's pixel-identical share is under 3 % but two:

- The first help, 30.7 % (24.6 % before): the parrot, and the sweep's own classic shot, which switches
  only the first help back to classic and leaves ny's bar and Chronik on it, so they count as the same.
- The end film, 48.6 %: EXTRO kept on purpose until **2026-12-30** (issue #17, `tools/comfyui/films_ny/`).

The book went from about 50 % to 0–2.5 %, the start menu's boards from 94–100 % to 0–0.1 %, the round
screen from 72.8 % to 0, the ship page from 48.4 % to 0.3 %, the mission letter from 10.5 % to 0, and
the cards from 6.5–7 % to 0–0.4 %. What the patches left elsewhere are, looked at one by one:

- the lettering and its coin sign, the fonts kept on purpose;
- the gauges the code draws in the original's colours over the boards (repair, speed, load, damage,
  the yard list's rows, the kontor's and transfer's bars), the book's yellow highlight and its red and
  green bars: drawn by code, not pictures;
- the Chronik's portraits (1.5 %), kept on purpose until **2026-12-30** (issue #17, `tools/comfyui/chronicle_ny/`);
- the town's pennant, drawn since (the Town section).

What is left of the original's pictures in ny after this sweep:

- `ui/first_help.png`'s parrot, `ui/goods_x.png` (the Baltic chart's own wares) and the small news board's
  ESCRD01..21 (19 films, the sailor): **done 2026-12-24** (README "The models of December 24"), rendered anew with a new man on 2026-12-29;
- the start menu's faded drawings (the beach fight, the pirate, the cabin), carried into the redrawn
  boards as shading, which the diff cannot see: **done 2026-12-25** (README "The start menu");
- the fleet board's faded harbour with its two ships (`map/ny/x4/fleet_panel.png`), carried over the same way:
  **done 2026-12-25** (README "The boards' drawings", issue #70), though the game
  never shows it: the panels laid on the board cover it;
- the end films and the promotion films `rank1..7`, kept on purpose: **done 2026-12-30** at the owner's word (issue #17,
  `tools/comfyui/films_ny/README.md`);
- kept on purpose: the fonts. The Chronik's portraits and engravings were kept until **2026-12-30**, when they were
  made from public scans of the same works (`tools/comfyui/chronicle_ny/README.md`).

## Shared by every screen

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `ui/flags.png`, `flags_lit.png`, the `_x` set (Riesland to Eldorado) and the `_n` set (Østersjøen) | 912 x 32 (19 of 48 x 32), 6 files | `Style.art` via `Balance.flag_sheet()` | Nation flags on the bar, kontor seller column, treaty board, news, factory board, yard list, book, battle results, end film caption | A low-poly cloth flag, rendered once per nation texture (taken from the original's flag fields) at the original's wave, one Blender script like `tools/blender/goods_icon.py`. 19 frames, flat designs. **Done 2026-12-11** (README "The flags", `tools/comfyui/flags/`). |
| `ui/flags_small.png`, `_lit`, `_x`, `_n` | 240 x 30 (24 of 20 x 15), 4 files | `Style.art` | Small flags on the port, fleet and hover cards, harbor fleet board, object list, pre-battle boards, defender's choice, book | The same renders as above, cut small **Done 2026-12-11** (README "The flags", `tools/comfyui/flags/`). |
| `ui/goods_x.png` | 240 x 96 | `Style.art` (`Balance.goods_set` is `_x` on Østersjøen) | That map's own wares in every hold, kontor and town | `tools/comfyui/goods/` as for `goods.png`. **Done 2026-12-24**: seven more models, the other eight pictures are the first set's |
| `ui/cursors.png` | 416 x 32 (13 of 32 x 32) | **Bypass**: `Style.cursor_image` reads `assets/` or `assets_hd/` directly, so a `ny/x4` file would not show. The battle's second-player pointer uses `Style.cursor_region` → `Style.art`. | The mouse pointers (arrow, hourglass, door, up and down), and the coloured arrows as the battle's second human's pointer | The icon pipeline (`tools/comfyui/icons/`). `cursor_image` needs to consult `_ny_sheet` first. **Done 2026-12-12**: all 13 frames as low-poly renders at the original's hotspots (`ui/ny/x4/cursors.png`, `tools/comfyui/icons/small/`); `Style.cursor_image` takes it in ny and `Game._make_cursor` makes the cursor again on a switch of the look (`tests/cursor_look.gd`) |
| `ui/cursor_lots.png` | 126 x 54 | **Bypass**, as above | The lot outline while a town build button is armed | A wireframe of the two Tripo factory kinds (`assets/models/buildings/tripo/factory_a*.glb`, `factory_b*`), or the outline drawn in code. **Done 2026-12-12**: Freestyle line drawings of the town's own two factory models (`tools/comfyui/town/tripo/factory_a.glb`, `factory_b.glb`, cut down to their walls and roofs), `ui/ny/x4/cursor_lots.png` |

## Chart

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `ui/first_help.png` | 427 x 265 | `Style.art` | The parrot on the first help's parchment | The parchment from `dialogs_ny.py`, plus a parrot model. **Done 2026-12-24**, the parrot anew in code 2026-12-30 (README "The boards' drawings") |
| `map/picons.png`, `picons_selected.png` | 208 x 16 | `Style.art`, fetched once (`Chart._ensure_icons`) | Port and fleet markers | **Done 2026-12-11**: `map/ny/x4/picons*.png` (README "The chart's markers", `tools/comfyui/map_markers/`) |
| `map/route_dots.png`, `route_ring.png` | 64 x 8, 24 x 8 | `Style.art`, fetched once | A course's dots and ring | **Done 2026-12-11**: `map/ny/x4/route_*.png` (README "The chart's markers", `tools/comfyui/map_markers/`) |
| `ui/ships.png` | 700 x 144 | – | Not drawn: no code loads it (the brief lists it as in progress) | – |

## Port card, fleet card and fleet hover

The view on the card (`FleetView`, FUN_000a3a90) was the largest leftover the player sees on the
chart: a 175 x 105 window of the 1997 pre-rendered art in the middle of the low-poly chart. While
this survey ran, the chart-marker agent added `ny/x4` files for all eight of its sheets
(`tools/comfyui/map_markers/`, untracked), so the whole view is **in progress**. The shots here
predate them.

`FleetView` holds its sheets as member variables from its creation, so a mid-game switch of
"Grafikk" will not show them until a restart (see "Found on the way").

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `map/pans.png` | 526 x 315 (3 weathers) | `Style.art`, held as a member from `FleetView`'s creation (stale after a mid-game switch) | The bay panned from open sea to harbor | **Rendered in the harbor's look 2026-12-29** (issue #13, `tools/blender/coast_view.py`, `tools/comfyui/map_markers/make_view.py`); painted 2026-12-25. **Done 2026-12-11**: `map/ny/x4/pans.jpg` (README "The chart's markers", `tools/comfyui/map_markers/`). Suggested at the survey: a wide render of the low-poly harbor's bay (`HarborScene`/`HarborLand`, `tools/blender/harbor_scene.py`) with the battle seas' water, three weathers |
| `map/harbors.png` | 875 x 53 (7 towns) | as above | The town on the shore by size | **Rendered in the harbor's look 2026-12-29** (issue #13, as `pans.png`); painted 2026-12-25. **Done 2026-12-11** (README "The chart's markers", `tools/comfyui/map_markers/`). This is the card's view, not a chart marker. Suggested at the survey: the town views' buildings (`tools/blender/town_buildings.py`) as a far skyline |
| `map/forts.png` | 322 x 180 (7 levels x 6 damage) | as above | The fort by level and damage | **Rendered in the harbor's look 2026-12-29** (issue #13, as `pans.png`: the harbor's own forts); painted 2026-12-25. **Done 2026-12-11** (README "The chart's markers", `tools/comfyui/map_markers/`). Suggested at the survey: the battle's fort renders (`tools/comfyui/battle/ships/render_fort.py`, the palisade-to-fortress rows), from further off |
| `map/sights.png` | 1225 x 105 (7) | as above | A foreign harbor through the spyglass | **The town views through the glass since 2026-12-29** (issue #13, `make_view.py`), as PSIGHT's are MBACK; painted 2026-12-25. **Done 2026-12-11** (README "The chart's markers", `tools/comfyui/map_markers/`). Suggested at the survey: the same bay render in a round mask, by town kind |
| `map/view_ships.png`, `view_ships_lit.png` | 170 x 22 (5 of 34 x 22) | as above | The fleet's ships in the view | **Done 2026-12-11** (README "The chart's markers", `tools/comfyui/map_markers/`). Suggested at the survey: the Tripo hulls (`assets/models/ships/tripo/`) side-on, as the AUSWERTUNG's `result_ships` were made (`tools/comfyui/battle/boards/`) |
| `map/view_far_ships.png` | 105 x 13 | as above | Far ships of a second fleet | **Done 2026-12-11** (README "The chart's markers", `tools/comfyui/map_markers/`) |
| `map/view_rose.png` | 216 x 24 (9) | as above | The wind rose at sea | **Done 2026-12-11** (README "The chart's markers", `tools/comfyui/map_markers/`). Suggested at the survey: the compass rose of the chart's border mock-up (gone, in git at b98c77ec), or the battle's `rose.png` redraw |
| `map/card_kontor.png` | 57 x 54 | `Style.art` | The port card's kontor button | The Tripo kontor (`assets/models/buildings/tripo/kontor.glb`) rendered like the town's factories. **Done 2026-12-12**: `map/ny/x4/card_kontor.png`, the original's three red-roofed blocks built as the town views' houses, in the factories' light with the icons' line and shadow (`tools/comfyui/boards_art/`) |
| `map/card_yard.png` | 108 x 38 (2) | `Style.art` | The port card's yard, idle and at work | The Tripo shipyard (`shipyard.glb`) with a hull on the slip. **Done 2026-12-12**: `map/ny/x4/card_yard.png`, the slip with the Tripo yard's crane behind: frame 0 a hull's ribs, frame 1 the galleon bare of sails (shown while a finished hull waits, FUN_000d1f90) |
| `info/topics.png` (frame 3, at 0.55) | region of 2800 x 370 | `Style.art` | The harbor picture in the port card's info box | Comes with the book's pages (below) **Done 2026-12-11** with the book's pages (README "The book"). |
| `menu/sound_arrows.png` | 34 x 11 | `Style.art` | The fleet card's switch arrows (plain; their hover is the redrawn `arrows.png`) | Frames of the redrawn `ui/ny/x4/arrows.png` **Done 2026-12-11**: `menu/ny/x4/sound_arrows.png` (README "The start menu"). |

## Harbor

Picture mode replaces the background, the fort, the yard, the kontor, the mooring, the fleets in
port, the moored hulls and the water, crane and fort-fall films. The diff of the harbor itself is
0 %.

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `harbor/hcomms.png`, `hcomms_lit.png` | 120 x 24 (5 of 24 x 24) | `Style.art` | The fort board's and kontor's command buttons (repair, demolish, and so on) | The command-icon pipeline (`tools/comfyui/icons/commands/`), as `gcomms`/`pcomms` were made **Done 2026-12-11** (README "The kontor and transfer", `tools/comfyui/kontor_ny/`). |

## Kontor and transfer

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `harbor/fort1..7_damage.png`, frame 0 | 101 x 67 of 606 x 67 | `Style.art` (`Market`, `KONTOR_FORT`) | The kontor's fort button. The harbor hides these sheets in ny, but the kontor still draws them. | The painted fort patches (`assets/harbor/ny/fort/intact.png`, cut to the box), or the battle's fort rows **Done 2026-12-11** (README "The kontor and transfer", `tools/comfyui/kontor_ny/`). |
| `transfer/tships.png`, `tships_lit.png` | 600 x 40 (12 of 50 x 40) | `Style.art` | The kontor's ship and the transfer's two ships, plain and marked, and the wrecks | The Tripo hulls side-on: the same renders as the redrawn `battle/ny/x4/result_ships.png`, at 50 x 40, plus outlined twins **Done 2026-12-11** (README "The kontor and transfer", `tools/comfyui/kontor_ny/`). |
| `kontor/tcomms.png`, `tcomms_lit.png` | 120 x 24 (5) | `Style.art` | The transfer's swap, sink and move buttons and the kontor's whole-fleet button | The command-icon pipeline **Done 2026-12-11** (README "The kontor and transfer", `tools/comfyui/kontor_ny/`). |

## Book

The book's page pictures are the biggest classic area on any ny screen: 46–52 % of the book is
pixel-identical in both looks.

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `info/topics.png` | 2800 x 370 (7 of 400 x 370) | `Style.art` | The sepia page picture behind each page: captain, galleon, fleet, harbor, treasure, fort, yard | Low-poly renders in a sepia wash: the captain (`icons/things` captain model), a Tripo galleon, the fleet, the harbor scene, the chest (`icons/things/chest.glb`), the Tripo fort, a hull on the slip **Done 2026-12-11** (README "The book", `tools/comfyui/book_ny/`); the captain, the galleon, the fleet and the fort painted **2026-12-27** (`tools/comfyui/papers_ny/`). The harbor, the treasure, the yard, and in place of the paintings the fleet and the fort, rendered after the originals **2026-12-29** (`book_pages.py`). |
| `info/quill.png` | 161 x 146 | `Style.art` | The inkwell and quill | `tools/comfyui/chart_sides/models/inkwell.glb` (already a quill in an inkwell) **Done 2026-12-11** (README "The book", `tools/comfyui/book_ny/`). |
| `info/rose.png` | 70 x 88 | `Style.art` | The ship-and-wind rose on the speed page | The Tripo hull from above, with redrawn arrows **Done 2026-12-11** (README "The book", `tools/comfyui/book_ny/`). |
| `info/scrollbar.png`, `info/list_slider.png` | 8 x 204, 96 x 24 | `Style.art` | The list's scroll bar and slider | The plank kit **Done 2026-12-11** (README "The book", `tools/comfyui/book_ny/`). |
| `maps/world01..11.png` as the minimap | 120 x 90 drawn | `Style.art(world.chart_image)` (`Market._info_minimap`) | The original's chart in the book's corner, while the chart itself is low-poly | A code change only: take `LowpolyChart.texture_for` the way `BattleIntro._poll_lowpoly` does **Done 2026-12-11**: the minimap draws the chart's own picture (since 2026-12-28 README "The charts"). |

## Town

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `town/lots/m00..m69.png`, `m00h..m69h.png` | 140 files | `Style.art` (`Plots._sheet`) | In ny only the free lot's pennant (`FLAG_FRAME`) while a build button is armed, and the pennant over a ruin. Factories and ruins are the new renders. | A pennant model rendered once, at the view's slant like `Plots.view_factory`, instead of a lot sheet's frame **Done 2026-12-12** for the pennant: `town/ny/x4/pennant.png`, a pole, a grey pennant traced from the frame's outline and a tuft of grass, built in code and lit as the view's factories (`tools/comfyui/town/pennant.py`, `Plots._pennant`), so over a rendered view ny draws no frame of the lot sheets. |
| `town/demolish.png`, `demolish_lit.png` | 24 x 24 | `Style.art` | The factory board's demolish button | The command-icon pipeline (a torch over a house). **Done 2026-12-12**: `town/ny/x4/demolish*.png`, built in Blender code (`tools/comfyui/icons/small/`) |
| Film `manim1` | – | **Bypass**: `FilmStrip` | The fire over a burning lot (`Plots.play_fire` has no ny branch), so it plays over the rendered view | Burn the view factory (`_burnt` exists) with a particle or film made from it. **Done 2026-12-12**: ny's own film, low-poly flames and smoke standing on the burnt factory (`Plots.view_fire`, `tools/comfyui/films_ny/fire.py`); **made again after the original's 2026-12-29** in the mission pictures' burning volumes |

## Chart boards and screens

| Picture | Size | Loaded | Shows | Redraw with |
|---|---|---|---|---|
| `map/mission_pictures.png` | 1680 x 432 (21 of 240 x 144) | `Style.art` | The mission letter's picture | Low-poly scenes as the battle box's eleven were first made (kit: `tools/comfyui/battle/boards/events_render.py`): harbor, fleets, the captain, the lady, the chest, the burning yard…. **Done 2026-12-12**: `map/ny/x4/mission_pictures.jpg`, all 21 as low-poly scenes after the originals with the battle box's kit, the eleven with people and fire painted anew on 2026-12-27, all 21 rendered anew on 2026-12-29 in the town views' look (`tools/comfyui/missions_ny/`, README "The mission pictures") |
| `treaty/icons.png`, `icons_lit.png` | 432 x 32 (9 of 48 x 32) | `Style.art` | The treaty symbols: dove, a hand with a money bag, handshake, crossed | The icon pipeline (`tools/comfyui/icons/things/`). **Done 2026-12-12**: `treaty/ny/x4/icons*.png`, a small scroll with the dove in its laurel (peace), a fist round a money bag (trade; until 2026-12-28 a sack and an iron ball, a misreading) or the clasped hands (cooperation), struck out, its corner turned (offered) or flat (in force) (`tools/comfyui/icons/small/`) |
| `chronicle/pics.png` | 1666 x 97 (17 of 98 x 97) | `Style.art` | The Chronik's portraits and engravings | Keep, as period engravings? If not, sepia low-poly busts. A taste question for the user. **Kept on purpose 2026-12-12**: they are real period portraits and engravings (Elizabeth I, Drake, Raleigh, Galileo, Richelieu, Cromwell; the potato, tobacco, a clock, a microscope), which suit a chronicle; busts built in code would lose the likeness, and Tripo has no credits until January 2027. **Done 2026-12-30** (issue #17): `chronicle/ny/x4/pics.png`, from public scans of the same works, with four stand-ins and four drawn or rendered in code (`tools/comfyui/chronicle_ny/README.md`). |
| `map/round_back.png` | 640 x 480 | `Style.art` | The round's flag screen behind the flag film | A Blender scene of the masts and sky, with the cloth flag of the shared flags above, animated in code instead of `sanim*`. **Done 2026-12-12**: `map/ny/x4/round_back.jpg`, the scene the ny flag films are cut from (`tools/comfyui/films_ny/round_flags.py`), **built and rendered again after SBACK 2026-12-29** (issue #13) |
| Films `sanim1..12` | – | **Bypass**: `FilmStrip` | The waving flag of the round screen | As above. **Done 2026-12-12**: pre-rendered cloth flags (the flags agent's designs) in ny's own films (`FilmStrip.path_for`); since **2026-12-29** the original's own designs on the original's cloth |
| Film `globe` | – | **Bypass**: `FilmStrip` | The turning globe on the Chronik | `icons/commands/models/globe.glb` turned in code. **Done 2026-12-12**: its ball turned in pre-rendered frames (`tools/comfyui/films_ny/globe.py`); the panel's own globe picture is the boards agent's |
| Films `escr*` (45) | – | **Bypass**: `FilmStrip` | The news films | The largest job: keep them, or low-poly vignettes from the battle-box pictures. **Done 2026-12-12 for the large board's 26** (ESCRA01..10 with 06A..E, ESCRB01..04 and 06, ESCRC01..07): low-poly scenes after each original in ny's own films (`tools/comfyui/news_ny/`, README "The news films"), the spyglass films panned over the town views; the small board's ESCRD01..21 (19, the talking sailor) **done 2026-12-24**, rendered anew 2026-12-29 (`sailor_films.py`); ESCRA and ESCRB rendered anew in the look of the mission pictures on **2026-12-29** (`news_films.py`) |
| Films `brigg`, `korvette`, `fregatte`, `fleute`, `galeone` | – | **Bypass**: `FilmStrip` | The ship sheet (buy box "i") | A still scene after each original (pack ice, a moonlit night, a broadside at dusk, a harbor at night, a swell by day) with the Tripo hulls. **Done 2026-12-12**, with ships of their own since **2026-12-27**; **built and rendered again 2026-12-29** after the originals' own frames, in the look of the harbor (issue #13, `tools/comfyui/films_ny/ship_films.py`) |
| Films `extro1`, `extro2` | – | **Bypass**: `FilmStrip` | The end films | Keep (story films). **Done 2026-12-30** (issue #17) |

## Kept inside a redrawn board

The diff cannot find these: the `ny/x4` board copied the original's drawing into itself. TODO.md
lists most of them already.

| Redrawn board | Original drawing kept | Redraw with |
|---|---|---|
| `dialogs/ny/x4/fort_board.png`, `battle/ny/x4/fort_hold.png` | The castle behind the three stock slots | The Tripo fort (`fort.glb`) front-on, or the battle fort's level-4 row. **Done 2026-12-12**: a castle as the original's (square towers, a stone gable behind the walk) built from the battle fort's stone and builders on the board's own pixels, the slots a sunk wood panel, the overhaul's arrows where the original paints them (the expansion and repair arrows on the planks too, which the first redraw had lost) |
| `dialogs/ny/x4/ships.png` (yard list) | The hull shadows down the left and the yard sketch top right | Silhouettes of the Tripo hulls, and a slip render. **Done 2026-12-12**: the shadows of the redrawn GSHIPS pictures where the code lays them, and the port card's yard frame 1 as the sketch; the black flag place is gone (the cloth flag has its own shadow) |
| `harbor/ny/x4/arsenal.png` | The kontor building | `kontor.glb`. **Done 2026-12-12**: the Tripo kontor, three storeys, its long front to the right; **2026-12-27** the harbor's own drawn kontor in its place (README "The boards' drawings") |
| `dialogs/ny/x4/factory.png` | The factory building with two workers, and a flag baked in under the live flag | The Tripo factory (`factory_a1.glb`). **Done 2026-12-12**: the original's long stone hall with a raised middle, built in code, under the town factories' red tiles, a sunk wood panel where the goods stand (the "workers" are the textiles' icons, drawn live) |
| `treaty/ny/x4/board.png` | The four flag shadows | Shadows of the new cloth flags **Settled 2026-12-11**: the redrawn board leaves the flag places plain, and the live cloth flags carry their own line and shadow (README "The plank and the dialogs"); the 2026-12-12 sweep finds none of the original's drawing there. |
| `chronicle/ny/x4/panel.png` | The globe picture in its frame | `globe.glb`. **Done 2026-12-12**: frame 0 of ny's globe film (rendered by `tools/comfyui/films_ny/globe.py`) on the original's black, where the film turns over it on a clear background |
| `map/ny/x4/finance_panel.png` | The coin chest as faded shading (not in TODO.md) | `icons/things/chest.glb` and coins (`icons/commands/build.py`), in a sepia wash. **Done 2026-12-12**: a plain open wooden box full of gold as the original's, heaps and a stack of coins and a cloth, washed into the paper as faint as the original's |
| `dialogs/ny/x4/kontor.jpg` | The painted harbor at the top (and the flag column baked in under the live flags) | A render of the low-poly harbor's quay, or the harbor picture's own bay **Done 2026-12-11** (README "The kontor and transfer"). |
| `transfer/ny/x4/tback01..03.jpg` | The painted water at the top | The battle seas' water (`assets/battle/back/ny/x4/`) **Done 2026-12-11** (README "The kontor and transfer"). |
| `battle/ny/x4/intro.png`, `results.png` | The faded ships as paper shading | Sepia renders of the Tripo hulls. **Done 2026-12-12**: the Tripo hulls in the original's scene (a galleon close on the right, a ship going down, a wreck, a ship far off, wreckage), washed in; the AUSWERTUNG's fort patches recut from it; painted **2026-12-27** (`tools/comfyui/papers_ny/`) |

## Left alone on purpose

- **The start menu** (`Style.classic`, until 2026-12-11; drawn in ny since, README "The start menu"): `menu/back.png`, `back2.png`, `board.png`, `disk.png`,
  `hall.png`, `credits.png`, `sound.png` and `sound_arrows.png`, the flags on it, and the hall of
  fame's films `rank1..7`.
  - Its sub-boards (`SoundBoard`, `ScreenBoard`, `HallBoard`, `CreditsBoard`, `OnlineBoard`) fetch
    through `Style.art`, not `Style.classic`, so in ny they mix the classic panel with the redrawn
    tick, cross and arrows (`pairs/menu_screen.jpg`).
- **The fonts**: `ui/font/*.png`, 13 glyph sheets, loaded with `load()` and `assets_hd/font` in
  `GFont`, so they bypass the swap. The user kept the original's lettering on 2026-12-08.
- **`battle/back/bback41.png`**: the developers' hex-grid level, not redrawn on purpose.

## Not drawn by the game at all

These 18 files can be left out of any redraw:
- `ui/ships.png`;
- `ships/red`, `blue`, `yellow`, `green`, `pirates`, `portraits.png` (`Style.ship_sheet` and
  `Style.ship_portrait` have no callers);
- `ui/compass.png` (`Chart._rose` is fetched but never drawn);
- `battle/route_dot.png` (it is, with "Kurs i slag: prikker": redrawn 2026-12-29);
- `transfer/gauge0..3.png` (the gauges are drawn in code);
- `info/marks.png`, `info/slider.png`;
- `dialogs/deck.png`, `dialogs/fort.png`, `dialogs/prod.png`.

Neither look draws `ui/banner.png` in ny: it is the classic report panel's scroll.

Also kept classic in ny, drawn in code: the gauges under Hastighet/Last/Skade/Hull/Reparasj. on
every hold, the transfer and the battle boards. They are flat red, green and yellow `ColorRect`
lines in the original's colours.

## Found on the way (bugs; the harbor, question box, harbor fleet icons and start-menu boards fixed 2026-12-11, see notes/overhaul2.md)

- **Ny's harbor picture stays after switching back to classic.** After a switch from ny to
  classic, the harbor keeps ny's picture under the classic sprites, fort and water film.
  - Cause: `Harbor.refresh` sets the weather's picture only when its key changes (`_picture_key`),
    and `_dress_scene` puts `BACKDROP` on `_picture` without clearing that key.
  - The sweep resets the key to shoot the true classic harbor.
- **Boards keep the look they were built in.** A few boards hold textures made once, so a mid-game
  switch keeps the old look until a restart:
  - `QuestionBox`'s tick and cross (made in `_init`, never redressed);
  - `FleetView`'s eight sheets (member variables);
  - the chart's `picons` (`_ensure_icons` runs once);
  - `Harbor`'s fleet sheets (`_ready`).

  The chart-marker agent needs to know about `FleetView` and `picons`, or its redraw shows only
  after a restart.
- **`Game._open_kontor_at_berth` crashes before any fleet card exists.** It assumes
  `_fleet_card` exists and fails with a null error when no fleet card was ever opened. In play it is
  only reached from the fleet card, so this matters only to scripts.

## What to redraw first

(All three below were drawn on 2026-12-11; what is left is in "The sweep again" above.)

The card view would have been second, but the chart-marker agent is already redrawing it. These are
the first three of what nobody has taken:

1. **The flags** (`flags*` and `flags_small*`, 10 files). They are on almost every ny screen: the
   bar, all three cards, the harbor board, the kontor's seller column, treaties, news, the factory
   board, the yard list, the book, the battle boards and the results. They are small and flat, so
   one cloth-flag render script covers them all, and the treaty board's flag shadows come free with
   it.
2. **The kontor and transfer's own pieces**: `tships`, `tcomms`, `hcomms`, the kontor's fort
   button, and the painted harbor and water kept at the top of their redrawn boards.
   - These are the trading screens, seen on every port visit. About half of each screen is still
     the original's painting.
   - The hulls can come from the same Tripo renders as the redrawn `result_ships`, and the buttons
     from the command-icon pipeline.
3. **The book**: `topics.png`'s seven page pictures, the quill, the rose and the minimap.
   - It has the biggest classic area of any ny screen: 46–52 % of it is pixel-identical in both
     looks.
   - The book opens from every screen with a right click.
   - The minimap is a small code fix: draw the low-poly chart there. The quill is already modelled
     (`chart_sides/models/inkwell.glb`).

## Reproduce

```sh
/Applications/Godot.app/Contents/MacOS/Godot --path . --resolution 1280x960 -s .shots/ny_sweep.gd
#   -- steps=chart,boards,port,town,films,flags,help,video skip_menu only=<shot>,<shot>
/Applications/Godot.app/Contents/MacOS/Godot --path . --resolution 1280x960 -s .shots/ny_sweep_battle.gd -- classic
/Applications/Godot.app/Contents/MacOS/Godot --path . --resolution 1280x960 -s .shots/ny_sweep_battle.gd -- ny
~/Developer/ComfyUI/.venv/bin/python -I .shots/ny_sweep_pairs.py   # side-by-side pairs
~/Developer/ComfyUI/.venv/bin/python -I .shots/ny_sweep.py         # identical regions, same.json
~/Developer/ComfyUI/.venv/bin/python -I .shots/ny_sweep_sheet.py   # sheet.png
```

Run notes:
- The sweep keeps its window on top. A covered window stops drawing on macOS and the run hangs
  waiting for a frame, which is likely the hang once noted for `check_overhaul2.gd`.
- Blender's own models (`harbor_town.glb`, `lower_pier.glb`, `lower_hulls.glb`) stood in
  `tools/blender/models/` from 2026-12-15 so that a run left no import files beside them. They are gone since
  2026-12-29, as nothing uses them (git has them at `cc391285`).
