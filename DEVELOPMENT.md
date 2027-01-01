# Developing Havets Hersker

The working reference for the remake: where things are, how to run and test, and how the original's files become the game's. The rules for the work itself are in `AGENTS.md`. What the game is and how to start it is in `README.md`.

## Layout

| Path | What it is |
| --- | --- |
| `src/sim/` | The rules: the world, the commands that change it, the computers, the battle engine. Nothing here draws. |
| `src/view/` | The screens. `game.tscn` is the main scene. |
| `src/net/` | Online play (`notes/multiplayer.md`). |
| `src/original/` | The import from the player's own copy of the original (see "The import"). |
| `src/data/` | The tables the game reads: charts, towns, goods, missions, and the texts under `text/`. The eleven that are the original's are not in git. |
| `assets/` | The art and sound under the paths the game asks for. In git are the "Grafikk: ny" pictures in the `ny/` folders, the models, the fonts and the icon; the original's lie beside them only where they have been decoded (see "What is the original's"). |
| `assets_hd/` | The fonts, and the ny films in `video/ny/`. The original's pictures upscaled four times lie here where `tools/upscale_art.py` made them, not in git (a player's own machine makes them: "The sharp pictures"). |
| `tests/` | One script a test, run by `tools/run_tests.sh`. |
| `tools/` | Converters from the original's files, the art pipelines, profilers, and helpers for reading and driving the original. |
| `notes/` | What is known and settled (see "The notes"). |
| `addons/` | `rendezvous` (join codes, from godot-rendezvous, MIT), `webrtc_native` (fetched, not in git), `without_original` (leaves the original's files out of an export). |
| `docs/` | The README's logo and screenshots, and the text under every release (`release.md`). |
| `.github/workflows/` | The release and its virus scan (see "Releases"), and an online game between two of GitHub's machines. |
| `.shots/` | Scratch: check scripts, shots, the decompile. Git-ignored. |
| `oldgame-no/`, `oldgame/`, `oldgame-en/` | The original, for reference. Git-ignored, and a `.gdignore` keeps Godot from importing them. |
| `original-preview/` | Decoded contact sheets. Git-ignored. |

The game loads `assets/`, `assets_hd/` and `src/data/`, the pack its import made over them, and the pictures it has sharpened. It reads the original itself only to import it.

## What is the original's

Nothing of the original's is in git or in an export, but for the painted charts (below): the player brings it. `OriginalPaths` (`src/original/original_paths.gd`) is the rule: all of `assets/` and `assets_hd/` but the `ny/` folders, the models, the fonts and the icon, and the tables, crops and typed-out pages it names. `.gitignore` says the same, and `addons/without_original` leaves those files out of every export. `tests/original_paths.gd` holds the three together, and `tests/export_pack.gd` makes a pack and lists it. A new file of the original's belongs in one of those places, or in the rule and `.gitignore` both.

- A new checkout runs on an import, as a player's game does: start it and point at the copy, or run `tools/import_original.gd` (see "The import"). Without one the game stops at its first screen.
- A checkout from before 2026-12-27 has the decoded files on disk still, ignored by git, and the game uses those over an import. The converters and the ny art's tools read them there too. `git clean -X` deletes them, and so does going to a commit that has them in git (up to f1a19ca) and back, or pulling past it in another checkout. This brings them back from the history:

  ```bash
  git diff -z --name-only --diff-filter=D f1a19ca HEAD -- assets assets_hd src/data tools/comfyui/crops tools/comfyui/refs | xargs -0 git restore --source=f1a19ca --worktree --
  ```
- The ny pictures are drawn after the original's and hold none of its pixels. A tool that fills a gap in a ny sheet with the original's own frame breaks that: draw it, or leave the frame empty. `tools/comfyui/original_pixels.py` lists what of each is the same picture. One exception, by the owner's word (2026-12-28): the eleven charts in `assets/maps/ny/`, which are the original's pictures painted over (`tools/comfyui/worlds_ny/worlds.py`), and the help's, the README's and the web page's pictures that show them.

## Running, testing and looking

The project is Godot 4.8, GDScript only. `GODOT` below is the Godot program, `/Applications/Godot.app/Contents/MacOS/Godot` on macOS.

```bash
tools/run_tests.sh                 # every script in tests/, failures listed at the end
tools/run_tests.sh save_game rank  # only those
$GODOT --headless --path . -s tests/save_game.gd   # one test, its output on the terminal
$GODOT --headless --path . --import                # after adding a picture or a class_name
$GODOT --path . -- --startup-ms                    # prints the start-up times and quits
```

- Without the original's files (no import and none decoded) `tools/run_tests.sh` runs only the tests whose head says "needs nothing of the original's" and counts the rest as skipped, so a build server can run it. A new test that passes in such a checkout gets the same line.
- Online play by code needs Godot's webrtc-native extension, which is not in git: run `tools/fetch-webrtc.sh` once in a checkout (and before an export). Without it `tests/online_code.gd` skips its games by code, and the game says it cannot play by code. Those games also need a code server: in a clone of godot-rendezvous, `cd worker && pnpm install && pnpm exec wrangler dev --port 8787 --ip 127.0.0.1 --var GAMES:havets-hersker` (notes/multiplayer.md, "A relay"); without it the test skips them too.
- `tools/two_machines.gd` plays one side of an online game by itself, on two machines or twice on one, and `tools/bad_line.py` puts a bad line between two sides on one machine; both say how at their head, and what they found is in `notes/multiplayer.md` ("The check that plays by itself"). `.github/workflows/two-machines.yml` does it between GitHub's machines, by hand.
- The data folder is `user://`, or the folder in `RECOMPLAUNCHER_DATA` when that is set (`src/user_files.gd`). Whatever the game writes asks `UserFiles` where, and what can be made again goes under `cache/` in it. Only Godot's own shader cache and logs stay in `user://`.
- A script run with `-s` keeps its files in `tests/` in the data folder, so a test never touches the player's saves or settings. It also ignores the player's "Grafikk" choice: set `GraphicsOptions.scenes` in the script.
- A screenshot needs a Godot that draws, which `--headless` does not. On macOS `python3 tools/godot_quiet.py --path . --resolution 1280x960 -s SCRIPT` runs a check script without a window: nothing comes to the front, the keyboard stays where it is, and the pictures are the same to the pixel as a window's (2026-12-29). Anywhere else run it in a window, without `--headless`. 1280x960 is a whole 4:3 screen. `.shots/check_*.gd` are the check scripts of earlier work; they are scratch and may lag behind the code.
- `tools/profile_months.gd`, `profile_frames.gd` and `profile_hitches.gd` measure the simulation and the frames.
- `tools/step_equivalence.gd [-- months off|walk]` prints the hash of a seeded game of traders after some months, with whole steps or with the human's walk stopped after every news and resumed at once (`World.stop_mid_step`). The two must match; a change to the step that should not change the game keeps the hash. tests/step_walk.gd runs it for two months.
- The game is also played embedded in the editor's Game tab, where the cursor is drawn by `Game._draw_pointer` and the window's place is not kept. Check a change to the cursor or the window there too.

## Where the original data is

`oldgame-no/` is the Norwegian 1.3 game, the reference. `tools/merge_norwegian.py` links its disc (`CD/HDMEERE`) and the disc's `NOR` folder into `oldgame-no/MERGED`, and the converters read that.

| Path | What it is |
| --- | --- |
| `oldgame-no/HAVETS/HDM.EXE` | The 1.3 game. Logic is recovered from this, not from source. |
| `oldgame-no/MERGED/PICTURES/` | `.ALB` sprite albums, `.PIC` paintings, `.PAL` palettes, `GFONT.FNT` |
| `oldgame-no/MERGED/ANIM/` | `.ALB` animations (the ship's wheel is `GANIM.ALB`) and `.SMK` films |
| `oldgame-no/MERGED/DATA/` | `WORLD01.MAP`–`WORLD11.MAP`, `MAP.INI`, mission and battle data |
| `oldgame-no/MERGED/TEXT/` | Norwegian strings. `MAIN.TXT` is the goods, ships, and menu names. `MOUSE.TXT` names the buttons. `WORLD01.TXT` and `WORLD11.TXT` are the fixed maps' port names. |
| `oldgame-no/MERGED/SOUND/` and `SPEECH/` | Effects and voices |
| `oldgame/HDMEERE/HDM.EXE` | The German 1.0 game, kept because the addresses in `notes/ghidra/` are 1.0's unless they say otherwise |
| `oldgame/HANDBUCH_1.pdf`, `HANDBUCH_2.pdf`, `HANDBUCH_3.pdf` | The printed handbook |
| `oldgame-en/TEXT/` | The fan's English translation of the texts |

The rest of the German 1.0 disc was deleted on 2026-11-16; the Norwegian edition holds the same files.

`oldgame-nordic/` is the owner's *Havets Vargar*: the disc's image and, in `CD/`, its files. It is the same game as `oldgame-no/` with Swedish, Danish and Finnish beside the Norwegian (`notes/ghidra/norwegian.md`, "The Nordic disc"). `tools/original_languages.gd` writes what those three have of their own into a checkout that has the Norwegian's decoded files: the tables, and pictures, films and sounds in `assets/{sv,da,fi}/`. None of it is in git.

`tools/dosbox/README.md` says how to run and drive the real 1.3 game in DOSBox and save it every round.

## How a picture gets into the game

1. Decode the album or picture with the tools below. They write PNGs into `original-preview/`.
2. Look at the sheet and pick the frames the screen needs. A preview goes into the game only when it is the picture the screen should show.
3. Give it a row in `OriginalPictures.ROWS` and a kind in `OriginalSharp.KINDS`: that is how every player gets it. Raise `OriginalImport.FORMAT`.
4. Where the decoded files lie, copy that PNG into `assets/` too, as they are used over the import, and run the headless `--import`. Git ignores it.
5. Keep pixel sheets at their original size. Godot stretches them. Nearest-neighbor filtering stays on for icons, ships, and the compass.

Albums are 8-bit. `PALETTE.PAL` is the usual palette. A few albums bring their own (`BPAL` for battle art, `GMPIC` for the map sights, `PSIGHT`, `PPANS`). On a sprite sheet, palette index 0 is transparent when it covers at least 4% of a picture smaller than 400×300. Full-screen paintings keep index 0 as a real color.

```bash
python3 tools/decode_albums.py oldgame-no/MERGED/PICTURES/GGOODS.ALB
python3 tools/decode_pic.py oldgame-no/MERGED/PICTURES/KONTOR.PIC original-preview/kontor.png
python3 tools/decode_worlds.py
```

`decode_albums.py` with no arguments walks every `.ALB` and `.FNT` in `PICTURES/` and writes `original-preview/index.html`.

A picture is asked for by its `assets/` path and drawn through `Style.art`, which gives the first of three that exists: the redrawn sheet of "Grafikk: ny" (`<folder>/ny/x4/`), the upscaled picture (`Style.hd_file`: in `assets_hd/` where `tools/upscale_art.py` has made it, else the one made on the player's machine, see "The sharp pictures"; the fonts by `tools/make_fonts.py`), or the plain picture. So a new picture in `assets/` wants its upscaled twin, and a screen is checked in both looks. `notes/remake.md`, "Pictures and films", has how each kind is made, imported and budgeted; `tools/comfyui/README.md` has how the ny art was made. A new `.jpg` under `assets/` must be imported Lossy (`compress/mode=1`, `compress/lossy_quality=0.9`), and so must a large `.png` of ny (0.92): `tests/art_sources.gd` fails until they are. Symbols, flags and cursors stay Lossless, and so do pictures that are numbers for a shader.

## The import

The game makes everything of the original's from the player's own copy: the pictures, the fonts, the tables with the texts, the sounds, the songs and the films (issues #72 to #78).

```bash
$GODOT --headless --path . -s tools/import_original.gd                  # from oldgame-no/CD
$GODOT --headless --path . -s tools/import_original.gd -- <the copy>    # from another folder or a disc image
$GODOT --headless --path . -- --prepare --game=<the copy>               # the same, as RecompLauncher's setup step runs it
$GODOT --path . -- --setup                                              # the first screen again, for another copy
$GODOT --path . -- --game=<the copy>                                    # the game, reading the copy first if it has to
```

- The main scene is `start.tscn`. It goes on to `game.tscn` when all is there (`OriginalPack.is_ready`), and opens `FirstScreen` when not. That screen is there before anything of the original's, so it uses no `Style` and no `GameText.text`: they would remember that they found nothing.
- `OriginalCopy` finds and reads the copy (`languages` says what it has beside the Norwegian, and `in_language` reads it in one of them): the disc, a folder at or above `HDMEERE`, the installed game with the disc's image in it, or an image (`OriginalDisc` reads .iso, and .bin with or without its .cue, without unpacking). The `NOR` folder is laid over the shared files, whatever the case of the names.
- `OriginalPictures` is the table of every picture: the album, the chunk, the palette and how the sheet is laid. A new picture of the original's gets its row there. `OriginalArt` unpacks the formats, `OriginalFont` reads the letters' widths.
- `OriginalTables` makes the JSON tables that are the original's: the texts (`no.json`), the help's pages (`help.json`), the charts, the towns, the missions, the ships' names, the credits, the Chronik, the songs and the battle's levels, places and lines. The other files in `src/data/` are the remake's own. A line of `tools/ui_norwegian.txt` that is the original's own names its key (`@MAIN/...`) and is looked up in `no.json` by `GameText.interface_table`, so the remake's table holds none of the original's sentences.
- `OriginalSounds` makes the sounds, the speech and the songs, squeezed with QOA. The speech and the songs keep the `.mp3` names of the decoded ones, with an `AudioStreamWAV` behind them; a script must not ask for an `AudioStreamMP3`.
- `OriginalFilm` reads Smacker 2 files as they play, so the pack holds the disc's own `.smk` files and only their sound is made. `FilmStrip.path_for` takes ny's film, then the upscaled one, then the decoded `.pack`, then the `.smk`.
- A copy with more languages gives each what differs from the Norwegian: its texts, help and credits (`OriginalTables.in_language`), its speech, shouts and spoken news (`OriginalSounds.in_language`), and its pictures where a pixel differs (`OriginalPictures.in_language`). The pack is then about 200 MB and not 167.
- `OriginalImport` makes them all and `OriginalPack` writes them to `original/original.pck` in the data folder (`OriginalPack.file`) under the paths the game asks for, as the editor's importer would have kept them. Raise `OriginalImport.FORMAT` when what it makes changes: the next start then makes it again, by itself where the copy still is where it was.
- The autoload `original_files.gd` loads that pack first of all, but only where `assets/` does not hold the decoded files, so in a checkout that has them an import changes nothing.
- `tests/original_import.gd` makes the pack and holds everything in it against `tests/original_import.json`: the sizes and sums of the decoded pictures, the lengths of the sounds and the sums of the tables (`tools/original_sums.gd`), and three frames of every film as ffmpeg reads them (`tools/original_film_sums.py`). It skips itself without `oldgame-no/CD`. After a change to a table that the import makes too, run `tools/original_sums.gd` again. `tools/original_decoded.gd -- <start of a path> ...` writes the import's pictures and tables where a checkout with the decoded files reads them, for one that no older tool decoded (the help's). `tests/original_copy.gd` (finding and reading a copy) and `tests/first_screen.gd` make up their own discs and need nothing of the original's.

### The sharp pictures

The upscaled pictures in `assets_hd/` are the original's too and cannot ship, so the player's own machine makes them once from the import's (issue #77; `src/original/sharp/`), into `cache/pictures/` of the data folder. It takes a minute and a half and 189 MB on the owner's M1 Pro.

- `OriginalSharp` is the list: each picture's kind and the frames of the sheets (`KINDS`, `FRAMES`). A new picture of the original's gets its place there as well as in `tools/upscale_art.py`; `tests/original_sharp.gd` fails until it has one. It makes only what neither `assets_hd/` nor the cache has, so in a checkout that has them all it never comes up. Raise its `FORMAT` when the pictures come out different.
- `PictureSharpener` draws one picture on the graphics card: `finish.glsl` fills the transparent parts, `Repaint` runs the network (`repaint.glsl`, `repaint.bin`) and `finish.glsl` gives it back the original's colour and texture, by the shares in `RECIPES`.
- `FirstScreen` runs it after the import, or at a later start when something is left, with "Play now" to go on at once. Without a window there is no graphics card, so `--prepare` leaves it to the first start, and the tests hold the drawing against the original only with a window: `$GODOT --path . -s tests/original_sharp.gd`.
- To see the game as a player does, copy what git holds (`git ls-files`) to another folder and start it with `RECOMPLAUNCHER_DATA=<an empty folder>` and `--game=<the copy>`.

## Which original file feeds which asset

The whole table for the pictures is `ROWS` in `src/original/original_pictures.gd`; these are the ones asked for most.

| Original | Asset the game loads |
| --- | --- |
| `DATA/WORLD01.MAP`–`WORLD11.MAP` (WORLD11 from the Norwegian 1.3) | `assets/maps/world01.png`–`world11.png`, ports in `src/data/worlds.json` |
| `PICTURES/GGOODS.ALB` | `assets/ui/goods.png` (frames 1–15 are the wares, in `MAIN.TXT` order) |
| `PICTURES/GFLAGS.ALB` | `assets/ui/flags.png` |
| `PICTURES/GCURSORS.ALB` | `assets/ui/cursors.png` |
| `PICTURES/PROSE.ALB` | `assets/ui/compass.png` (8 directions, frame 1 is north) |
| `PICTURES/OCONTRL.ALB` | `assets/ui/controls.png` and `controls_lit.png` (the help's symbols), `assets/help/bar.png` |
| `PICTURES/OBACK.PIC`, `ODAT.ALB` with `DATA/ODAT.DAT` | `assets/help/back.png` and the pictures in the help's pages |
| `ONLINE/HDM*.HTT`, `DATA/ONLINE.INI`, `DATA/ONLINE.DAT` | `src/data/help.json` |
| `ANIM/GANIM.ALB` chunk 2 | `assets/ui/wheel.png` (the time wheel, 10 frames) |
| `PICTURES/PICONS.ALB` | `assets/map/picons.png` and `picons_selected.png` |
| `PICTURES/GSHIPS.ALB` | `assets/ships/portraits.png` and `assets/ui/ships.png` |
| `PICTURES/BSHIPS*.ALB` | `assets/ships/red.png`, `blue.png`, `yellow.png`, `green.png`, `pirates.png` |
| `PICTURES/HBACK*.PIC` | `assets/harbor/hback1a.png`–`hback7c.png` (seven regions, three weathers) |
| `PICTURES/MBACK*.PIC` | `assets/town/mback*.png` |
| `PICTURES/MPRODS*.ALB` | `assets/town/lots/m00.png`–`m69.png` and the hover strips `m00h.png`–`m69h.png`, baked by `tools/bake_lots.py` |
| `PICTURES/KONTOR.PIC`, `SBACK.PIC`, and the other dialog plates | `assets/dialogs/` |
| `PICTURES/GFONT.FNT` | `assets/ui/font/`, a sheet a face with `metrics.json` (`tools/export_gfont.py`) |

## Text and language

The game comes up in English (`GameText.FIRST`). The player's other choices are the languages of their copy (`GameText.there`): Norwegian, and Swedish, Danish and Finnish from the Nordic disc. Norwegian is what the tests and tools run in unless they say otherwise. `notes/remake.md`, "Text and language", is the full account; the parts that bite:

- `src/data/text/no.json` is 1.3's text, made by `tools/convert_text.py` from `oldgame-no`.
- `src/data/text/en.json` is the fan translation, rebuilt by `tools/convert_text.py` from `oldgame-en/TEXT` and never edited by hand. It is HenrytheSlav's, and may ship with the game with its translator named (the owner's word, issue #81).
- `src/data/text/en_own.json` is the remake's own English, laid over `en.json`. A correction or a new English text goes there.
- `src/data/text/help_en.json` is the remake's English of the help's pages (F1), edited by hand. A page is one text with a few marks: `<c>` centred, `<a page#place>` a link, `<at place>` where one leads, `<img name>` a picture, `<ul>`, `<li>`, `<table>`, `<tr>`, `<td>`. `tests/help_board.gd` holds that each has the marks of its Norwegian page.
- `src/data/text/help_own.json` is the remake's own pages of the help in every language, edited by hand: the introduction (`quickstart`), the advice (`tips`), the ports of Østersjøen and of the historical chart (`chart11`, `chart01`), and the line ("lead") that points to the introduction under the heading of three of the original's pages. They have some marks more: `<img goods/3>` a frame of a sheet of symbols, `<tdr>` a cell written to the right, `<chart world11>` a chart with its ports, `<goods world11>` and `<trade world11>` its tables (`HelpChart`, drawn from the player's own `worlds.json`). `tests/introduction.gd` walks the introduction's figures in new games; change one and it says so.
- The interface strings are English keys in the scripts. `tools/ui_norwegian.txt`, `ui_swedish.txt`, `ui_danish.txt` and `ui_finnish.txt` give each its words, line for line, and `tools/build_ui_text.py` turns them into `ui_{no,sv,da,fi}.json` and stops where one lacks a line. A new string goes into all four.
- What a language has of its own lies in `assets/<language>/` under the path the Norwegian has in `assets/`. Ask for it with `GameText.own(path)`, which gives the Norwegian's where the language has none. The titles in "Grafikk: ny" lie there too (`assets/sv/menu/ny/x4/`) and are in git.
- `tests/languages.gd` holds the three languages against the Norwegian, and makes the import from the Nordic disc where it is.

## Recovered logic

Recovered logic is not a decompiler dump. `notes/ghidra/` (index in `notes/ghidra.md`) lists the function address, what it does, and whether the remake already uses it. Open `HDM.EXE` again only for a row that is still missing. `tools/re/README.md` has the helpers for reading the binary and the command that redoes the decompile.

## The notes

| File | What it holds |
| --- | --- |
| `notes/ghidra.md`, `notes/ghidra/` | What the original does, by subject, with addresses |
| `notes/remake.md` | What is settled about the remake: how its pieces are made, what it does differently on purpose, what was measured, and the owner's recorded choices |
| `notes/multiplayer.md` | Online play: the design, what is built, what is untried |
| `notes/overhaul2.md`, `notes/ny_classic_left.md` | "Grafikk: ny": the plan and its log, and the sweep of what is still the original's |
| `notes/order.md` | The two finished work lists |

Open work is in the GitHub issues, not in a file. An issue number in the notes, the code or a commit up to the first release (0.9.0) is one of the private repository's, `havets-hersker-archive`, where the history before it is too.

## Exports

`export_presets.cfg` has the presets `macOS`, `Windows` and `Linux`, which export to `builds/`. All leave the `oldgame` folders, `.shots/`, `tools/`, `tests/`, `notes/`, `builds/` and `assets/models/` (which only the tools read) out of the pack. The version is `config/version` in `project.godot` and nowhere else: the presets' own are empty, so that Godot takes that one.

## Releases

```bash
tools/make_release.sh                                                    # the downloads, in builds/release
tools/check_app.sh "Havets Hersker.app/Contents/MacOS/Havets Hersker"    # an exported game starts, and has play by code
python3 tools/update_test.py <the folder it is unpacked in> --headless   # an exported game puts in an update, twice
python3 tools/update_pieces.py builds/release [<an older release's lists>]  # the release in pieces, for smaller updates
$GODOT --path . -s tests/sharp_drawing.gd                                # this computer's graphics card draws the sharp pictures
```

`.github/workflows/release.yml` does the same on GitHub's machines. For a tag `v<version>` it publishes the three files and their pieces as a release at once, without a draft in between:

| Job | |
| --- | --- |
| `test` | On Windows and Linux: the tests that need nothing of the original's, `tests/achievements.gd` against a stand-in for the launcher, and `tests/sharp_drawing.gd` through Direct3D 12 and Vulkan |
| `export` | `tools/make_release.sh`: `HavetsHersker-v<version>-Windows-x64.zip`, `-macOS-universal.zip` and `-Linux-x64.tar.gz`. RecompLauncher tells the systems by these names. Beside the program lie `recomplauncher.json`, `LICENSE`, `CREDITS.md` and `licenses/` (Godot and all in it, webrtc-native's libraries, godot-rendezvous, Real-ESRGAN, the fonts) |
| `macos` | On an Intel Mac: the app starts, is signed with a Developer ID and checked by Apple (`tools/sign_macos.sh`) |
| `macos-arm` | On an Apple Silicon Mac: the signed app starts. The release does not wait for it, as GitHub can be hours without such a machine |
| `windows`, `linux` | The game starts, with a window too; the run's files `looks-windows` and `looks-linux` have a picture of it. Then the latest release puts this one in (`tools/update_test.py`) |
| `pieces` | `tools/update_pieces.py` cuts the three files, the signed app among them, into `HavetsHersker-v<version>-update.bin` and a list for each system, `-update-<system>.json`. It takes the lists of the latest release, so that what is new lies together |
| `release` | The release, with the tag's message and then `docs/release.md` as its text |
| `virustotal` | `virustotal.yml` has VirusTotal scan the downloads and what is in them, and adds a table to the release's text, which RecompLauncher's reviewers look at. To scan a release again: Actions, VirusTotal, Run workflow |

- To make a release: set `config/version`, look through `docs/release.md`, commit, tag that commit `v<version>` with a message that tells players what is new, and push the tag. The export stops when the tag is not the version, or when `LICENSE` or `CREDITS.md` is missing.
- To try all of it without publishing: `gh workflow run release.yml`. The files stay in the run for a day.
- Before a tag, start the trial's app on an Apple Silicon Mac, since `macos-arm` may tell of a fault only when the release is out: `gh run download <run> -n release-macos`, `ditto -x -k` the zip into an empty folder, and `tools/check_app.sh` on the program in it.
- In a private repository the minutes are counted, those on a Mac ten times and those on Windows twice.
- Linux minds the case of names. To try that on a Mac: `diskutil image create blank --fs "Case-sensitive APFS" --size 8g <file>`, a clone of the repository on it, and the import from a copy with names in small letters, as Linux shows the disc.
- It needs these secrets, of the repository or of the organization second-voyage (Settings, Secrets and variables, Actions, of either). Without the first four the Mac app is not signed, and macOS asks the player to allow it; without the last nothing is scanned. Both only warn.

  | Secret | |
  | --- | --- |
  | `MACOS_CERTIFICATE` | the Developer ID Application certificate with its private key, saved from Keychain Access as `.p12`, in base64 (`base64 -i cert.p12`) |
  | `MACOS_CERTIFICATE_PASSWORD` | the password of that `.p12` |
  | `NOTARY_KEY` | a key of the App Store Connect API: the text of its `.p8` file |
  | `NOTARY_KEY_ID` | the ID of that key |
  | `NOTARY_ISSUER_ID` | only for the key of a team: the issuer ID above the list of keys |
  | `VIRUSTOTAL_API_KEY` | the key of an account at virustotal.com |

A player hears of a release on the start menu: `NewerVersion` (`src/newer_version.gd`) asks GitHub for the latest one, once each time the exported game starts, and holds its tag against `config/version`. A draft, a prerelease or a tag that is not `v<number>.<number>.<number>` is passed over. From the source, `-- --look-for-new` asks all the same and `-- --newer=9.9.9` shows the line without asking.

The line opens `UpdateBoard`, and `GameUpdate` (`src/game_update.gd`) puts the version in: it downloads the file for the system into `.havets-hersker-update` beside the program, holds it against the SHA-256 GitHub keeps, unpacks it, moves the old files into that folder and the new ones into their place, and starts the new game, which removes the folder. If a file cannot be moved, all go back.

Where the release has its pieces, only what is new is downloaded (`UpdatePieces`, `src/update_pieces.gd`; 2026-12-31). A piece is a file inside the pack, or 1 MiB of a longer one, by its SHA-256. The list of the new version and that of the version here (asked for at the older release) tell which pieces lie in the files here already; the rest is fetched with `Range`, mostly in one stretch, and the new files are put together from both and held against their sums, so the Mac app's signature is whole too. If anything is not as it should be, the whole file is downloaded as before. It begins with the first release that has pieces and works for whoever has that one or a later one. Measured on the releases that are out: Godot's import comes out the same each time, the three systems have the same pack, and from 0.9.0 to 0.10.0, some hours of work, 40 MB of 279 were new; from 0.10.0 to 0.11.0 nearly every picture was. The first release with pieces is 0.12.0: 574 MB of them beside the three files, in its trial. Tests: `tests/update_pieces.gd`, `tests/update_download.gd` (a small server, and every way it can go wrong), `tools/update_test.py` (an exported game; on a Mac it took 8 seconds and 2 kB for a changed CREDITS.md).

The files' names in a release (`tools/make_release.sh`) and the programs' in them must stay as they are, since the games that are out look for them. What lies beside the program and is not needed to play is replaced only where this game's `recomplauncher.json` lies too: on a Mac the app is often alone among others. Where nothing can be put in (a folder that cannot be written to, an app macOS runs from a temporary place, no file for the system, too little room, the source), the board says why and offers the page instead. `-- --update-test=<address>` has an exported game ask that address and put in what it offers without a question; `tools/update_test.py` stands in for GitHub there.

## RecompLauncher

[RecompLauncher](https://recomplauncher.com) installs, sets up and starts games like this one. `recomplauncher.json` tells it how, after its [guide](https://github.com/elripalda/RecompLauncher/blob/main/docs/DEVELOPERS.md); it lies beside the program in every release (`tools/make_release.sh`), not in the pack.

- Setup: the player picks their copy, and the launcher runs the game without a window with `-- --prepare --game=<the copy>` (`OriginalPrepare`). It does so again after every new release, without `--game` when the copy is gone: the step then says that all is there already, unless `OriginalImport.FORMAT` was raised. It also writes down the language the game will come up in, so the launcher's page shows it.
- The launcher refuses an image without the disc's folder `HDMEERE` by itself. Any folder goes on to the setup step, which says why when it will not do.
- Play passes `-- --play`: the start menu, after the sharp pictures on the first start, and never the question for the copy. If the import is not usable, the game quits with code 20, which the launcher has words for.
- From the launcher's Big Picture mode (`RECOMPLAUNCHER_MODE`) the game is in fullscreen until the player leaves it, whatever they have chosen for the desktop (`WindowPlace.big_picture`).
- It brings every release itself and starts the game with `RECOMPLAUNCHER` set, so the game does not look for a newer version there.
- Its page for the game has the look, fullscreen, the volumes and the language, and writes them to `setup.ini`. `tests/recomp_launcher.gd` holds every key, value and default there against what the game itself writes, and the programs' names against the export presets.
- `system` is what a release needs: the newest `GLIBC_` version its Linux program and library ask for (`objdump -T`), and the lowest `minos` of the Mac app (`otool -l`: 11 on Intel, 13 on Apple Silicon). Look again when Godot or the WebRTC library changes.
- `dumps` is left out until someone has set the game up with a disc that Redump knows. That is the one of the Swedish box; the owner's image of it was written again and has another sum (notes/ghidra/norwegian.md).
- Its achievements: the game tells the launcher of 22 deeds (`Achievements`, `LauncherLine`), and `achievements` in the same file is the list of them, live with the release it ships in. A deed's name and number never change. What each is for, and how the line works: `notes/achievements.md`. `python3 tools/fake_launcher.py $GODOT --path .` plays the game with a stand-in for the launcher that shows all it is told.

To check a change: validate the file against its schema (https://recomplauncher.com/schema/recomplauncher.json), put it beside an exported app, and in the launcher turn on Settings, Developers, Developer tools and choose "Add a build". The launcher can also be driven by a script in a home folder of its own, so the player's library is left alone: start a copy of it with `HOME` and `CFFIXED_USER_HOME` set to an empty folder, `RL_API=http://127.0.0.1:9` and a token in `RECOMPLAUNCHER_TEST_CONTROL` (its [test control](https://github.com/elripalda/RecompLauncher/blob/main/docs/TEST-CONTROL.md); the commands are `dev_add`, `dev_check`, `setup_copy`, `set_game_setting`, `play`).

## The web page

The game's web page, https://2ndvoyage.com/havets-hersker/, is `public/havets-hersker/` in [second-voyage/website](https://github.com/second-voyage/website), and is changed and published there.

- A new version needs no change: the page asks GitHub for the latest release and finds the three files by how their names end. Before the first release it says that they are coming.
- It loads nothing from others. Look at it with `npm run dev` there; opened as a file, some browsers leave out the fonts.
- Its pictures and films are the game's own. `tools/readme_shots.gd` takes the screens, the eleven charts on the captain's table, and every frame of the harbor and of a battle, to `.shots/page/`. `tools/page_pictures.py` makes the pictures of them, with the seven promotions, the planks and the wheel of "Grafikk: ny", and the paper the page lies on: the boards' own (`tools/comfyui/ui/vellum.py`), as a tile without an edge (`paper.webp`) and its torn upper end (`edge.webp`), which lies over the harbor. `share.jpg` is what others show with a link to the page. `tools/page_films.py` makes the films: the harbor and the battle, whose end goes over into their beginning, and the five ships.
- The figures of the five ships and the numbers of ports on the page are written in it, from `src/data/worlds.json` and `World.ships`.

  ```bash
  python3 tools/godot_quiet.py --path . --resolution 1920x1080 -s tools/readme_shots.gd -- page
  python3 tools/godot_quiet.py --path . --resolution 1920x1080 -s tools/readme_shots.gd -- page ny
  python3 tools/godot_quiet.py --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page top ny
  python3 tools/godot_quiet.py -t 900 --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page table ny
  python3 tools/page_pictures.py <website>/public/havets-hersker/images    # needs Pillow, numpy and OpenCV

  python3 tools/godot_quiet.py -t 1200 --path . --fixed-fps 30 --resolution 2560x1080 -s tools/readme_shots.gd -- page top film ny
  python3 tools/godot_quiet.py -t 1200 --path . --fixed-fps 30 --resolution 1920x1080 -s tools/readme_shots.gd -- page battle film ny
  python3 tools/page_films.py <website>/public/havets-hersker/films        # needs Pillow, numpy and ffmpeg
  ```

- Its fonts are the game's, cut down to the letters of English and Norwegian with fonttools' `pyftsubset` (`--flavor=woff2`).

## The help's pictures

In "Grafikk: ny" the screens and boards in the help's pages are the game's own, in `assets/help/shots/ny/x4/` (`<name>.webp`, and `<name>_en.webp`, `_sv`, `_da` and `_fi` for a picture with words). `tools/help_shots.gd` plays a game on Østersjøen and shoots them, in half a minute for each language. Run it again when a board it shows changes its look, then import. Run it with `tools/godot_quiet.py` (macOS stalls a window that lies covered, so one that is there needs `--always-on-top`), and with `--fixed-fps 60` so what blinks is shot in the same half each time. `HelpPage.SHEETS` has the icons, which need no shot.

```bash
python3 tools/godot_quiet.py --path . --fixed-fps 60 -s tools/help_shots.gd                          # Norwegian, and those without words
python3 tools/godot_quiet.py --path . --fixed-fps 60 -s tools/help_shots.gd -- en                    # English; also sv, da and fi, with the Nordic disc's files
python3 tools/godot_quiet.py --path . --fixed-fps 60 -s tools/help_shots.gd -- en only=fleet,win     # some of them
$GODOT --headless --path . --import
```

A new picture is imported lossy: set `compress/mode=1` and `compress/lossy_quality=0.85` in its `.import`, as the others have.

## The README's pictures

`docs/screenshots/` is written by `tools/readme_shots.gd`, once for each look. Run it again when a screen it shows changes its look:

```bash
python3 tools/godot_quiet.py --path . --resolution 1280x960 -s tools/readme_shots.gd
python3 tools/godot_quiet.py --path . --resolution 1280x960 -s tools/readme_shots.gd -- ny
```

`intro-ny.jpg` and `intro-day-ny.jpg` there, for the text of 0.12.0, are the pictures 60 and 900 of the new intro's render (`tools/comfyui/films_ny/`).

`docs/logo.jpg` is the title cut from `assets/menu/ny/x4/back.jpg`: 1100 × 190 from (90, 26). `docs/` has a `.gdignore`, so Godot imports nothing in it.
