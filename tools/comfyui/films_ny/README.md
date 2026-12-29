# The films of Grafikk: ny

Films for "Grafikk: ny" in place of four groups of the original's films. The ship page's five are rendered after the
originals in the look of the harbor and the battle (2026-12-29); the globe, the flags and the fire are the low-poly ones of
2026-12-12. The classic look keeps the original's films, and so does ny for the end films (`extro*`); the news boards' films
are `../news_ny/`'s.
`FilmStrip.path_for` plays `assets_hd/video/ny/<film>.hdfilm` while ny is on. A film is opened as it
starts, so one started after a switch of "Grafikk" is the new look's. Everything is built in code but the globe, a Tripo
model of the command icons'. `models/` has the two hulls that Tripo made on 2026-12-27 for the ship page's earlier films
(issue #90); `tools/blender/sail_ships.py` (`stern_hull`) still puts them in other pictures.

| Film | Where | Original (frames, rate, size) | New |
| --- | --- | --- | --- |
| `brigg`, `korvette`, `fregatte`, `fleute`, `galeone` | the ship page (the buy box's "i", `ShipSheet`) | 81, 81, 61, 81, 101 at 10/s, 640 × 240 shown 640 × 480 | the originals' five scenes built and rendered again (pack ice, a moonlit night, a broadside at dusk, a harbor at night, a swell by day), 1280 × 960 |
| `globe` | the Chronik, CPANEL + (45, 57) | 33 at 10/s, 96 × 96, black clear | the Tripo globe's ball turned once round, 384 × 384 with alpha |
| `sanim1`..`12` | the round screen, (241, 39) on SBACK | 10 (+ ring frame on 1..5) at 10/s, 204 × 252 (6..12: 204 × 240) | the nation's cloth flag waving at the main mast's head, 408 × 504 |
| `manim1` | a burning lot in the town | 77 at 14.08/s, 68 × 56, black clear | low-poly flames, smoke and embers, 272 × 224 with alpha |

Each new film keeps its original's frame count, rate and size in its header, and its frames are
larger. The flags are the exception: all twelve are ten frames, the wave's period, with no ring frame,
and all fill 204 × 252. The facts read from the originals, and the ship page's loop, are in
`notes/ghidra/screens.md` (the scene films).

## Commands

    B=/Applications/Blender.app/Contents/MacOS/Blender
    P="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd <repo>

    $B -b -P tools/comfyui/films_ny/ship_films.py -- tools/comfyui/films_ny/out/ship_films     # ~70 min alone
    $B -b -P tools/comfyui/films_ny/globe.py -- tools/comfyui/films_ny/out/globe        # ~2 min
    $P tools/comfyui/films_ny/flag_textures.py tools/comfyui/films_ny/out/flags/tex
    $B -b -P tools/comfyui/films_ny/round_flags.py -- tools/comfyui/films_ny/out/flags \
        tools/comfyui/films_ny/out/flags/tex back flags=1,2,3,4,5,6,7,8,9,10,11,12       # ~15 min
    $B -b -P tools/comfyui/films_ny/fire.py -- tools/comfyui/films_ny/out/fire          # ~3 min
    $P tools/comfyui/films_ny/pack.py [ships] [globe] [flags] [fire] [compare]
    /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import

Every Blender script takes `frames=0,40` (only those frames) and `samples=N`. `ship_films.py` also takes
`films=brigg,...`, `missing=1` (only the frames that are not there), `part=1/2` and `scale=N`. `round_flags.py preview=N` renders the whole screen with film N's first frame.
`out/` is regenerable and not kept.

## The files

- `ship_films.py` renders the ship page's five films, and `ship_kit.py` has what they share. Each film is the original's own
  scene: the same ship from the same side, in the same light, with what stands round her where it stands there.
  - **The eye.** Where the original's camera stood was worked out from its picture (the horizon, the ship's masts, the water's
    edge), so a place in the picture is a place in the scene (`Eye.far`, `Eye.lie`), and masts, yards, sails, windows, crates
    and rocks are given by where they are seen, in 1280 x 960. The hulls are `tools/blender/sail_ships.py`'s where they fit,
    and `Castled` for the galleon and the fluyt, whose steps and painted sides are read from the picture.
  - **The motion.** A few places of each ship were followed through the original's frames and solved for her roll, trim and
    heave, in whole swings over the film (`tide`), so the ship rides here as she does there. The galleon's seven gulls fly the
    rings that the original's were solved to fly. The sea, the smoke, the flames and the clouds are also after the film's
    length as they were at its start: the last frame is the first again, as the ring frame is, and the page's loop has no jump.
    `ship_films.py` leaves that last frame out and `pack.py` puts it back.
  - `brigg`: the brig in the ice by day, nearly bow on, the leads and the floes in the ice and the mountains along the
    outlines of the original's.
  - `korvette`: the corvette by night, her green and blue side to us, the full moon behind her sails.
  - `fregatte`: the frigate at dusk, close, her stern cut by the picture's edge, two ships of her fleet beyond. She fires her
    broadside at the original's frames, and her smoke is gone by the end.
  - `fleute`: the fluyt at the quay by night, from under her stern: the carved ropes, the three windows, the gilt panels, the
    lantern, the torches, the swags of the near yard's sail, the crates, the pick on the gangway, and the town on its hill.
  - `galeone`: the galleon from low on the water, the sun behind her sails, her painted castle, the cliffs and the gulls.
  - Different from the originals on purpose: the pictures are sharp where the originals have the marks of a film pressed
    small, and the fluyt's town is a town of houses where the original's is a smear of them.
- `scene_kit.py` holds what the low-poly films share (and the small news board's, `../news_ny/sailor_films.py`): a light, the
  render settings, a sky only the camera sees, a faceted sea that waves, a haze, clouds and spars.
- `globe.py` renders the globe.
  - The command icons' Tripo globe (`icons/commands/models/globe.glb`) is split: the faces within
    0.302 of the ball's middle (0, 0, 0.65) turn, and the rings, the pin and the stand stay.
  - It turns once round in the 33 frames, west to east.
  - It is fitted to the frame's height as the original's: the pin at the top row, the foot on the
    bottom one.
  - The light is the icons'.
- `flag_textures.py` writes the flags agent's flat designs (`flags/designs.py`) by film, using the
  original's order. SANIM1..5 are England, France, Castile, Portugal and the pirates. SANIM6..8 are
  Sweden, Denmark and the Hanse. SANIM9..12 are Montague, Kreuzheim, Espinoza and vabbLargers.
- `round_flags.py` renders the round screen's scene and flags.
  - The scene is SBACK's, seen from aloft in the rigging: the main mast 22 ahead, bare above one
    long yard just over its top as SBACK's (three short yards up it with their footropes read as a
    ladder's rungs at first; one since 2026-12-12), its top and shrouds with ratlines, and two nearer
    masts at the sides. The sea lies below, with the
    horizon at the screen's y 385 as the original's, and big low-poly clouds fill the sky.
  - The flag is a 16 × 12 cloth on the staff above the main mast. Its folds travel to the fly,
    periodic in ten frames. It casts no shadow, so the backdrop outside the film's place stays
    true.
  - It stays inside the film's place (x 251 to 438, y 41 to 189 of 241 to 445, 39 to 291) in every
    frame.
  - The backdrop is rendered whole (`back.png`). The flags are rendered in the film's place with a
    margin, for `pack.py` to cut exactly.
- `fire.py` renders the fire.
  - It burns in a footprint the size of the view factories (two units across, seen at 18 degrees).
    Its middle stands at (34, 50) of the 68 × 56 frame, and the frame is 2.9 units across;
    `Plots.FIRE_FOOT` and `FIRE_UNITS` must match these.
  - The flames are 18 five-sided spires. They are flat-shaded emissive facets, coloured by height:
    a yellow core, orange, red tips. They sway and flicker every frame.
  - Smoke puffs rise and drift right, and fade out before the frame's top edge (they were cut off
    there at first, 2026-12-12); embers rise.
  - The fire follows MANIM1's course: high, a lull a third of the way in, high again, a shorter
    lull near the end. Every motion (the envelope, the flames' flicker and sway, the puffs, the
    embers) is periodic in the 77 frames, so frame 76 runs into frame 0: the original's town plays
    the film round for as long as the town is shown (widget flags 0x835). The first cut sank to
    embers over its last 16 frames, when the remake played it once (2026-12-12).
- `pack.py` turns the renders into the HDMV films (WebP frames, alpha where the original's black is
  clear).
  - The original's frame count, rate and size are read from `assets/video/<film>.pack`. A ship film's last frame is its first.
  - It writes the round screen's backdrop, `assets/map/ny/x4/round_back.jpg` (1280 × 960, the
    half-scale JPEG `Style.art` takes).
  - It checks that every flag frame's edge is the backdrop's own pixels (the mean difference is
    about 0.2 of 255).
  - `compare` writes the sheets in `.shots/films_ny/`, classic above ny: `<ship film>.jpg`,
    `globe.png`, `manim1.png`, `sanim.jpg` and `round_screen.jpg`.

## In the game

- `FilmStrip.path_for` picks the ny film.
- `ChronicleBoard` starts the globe's film again when the look has changed since its last page.
- `RoundFlags` fetches SBACK again as it opens (`Style.redress`), so its backdrop follows a switch.
- `Plots.play_fire` stands ny's fire on the burnt factory over a rendered view. `Plots.view_fire`
  puts its foot on the ground point the sprite stands on, at the sprite's scale. Like the factory,
  it is hidden behind what stands nearer in the picture (`_view_hide`).
- `tests/films_ny.gd` checks the films' choice by look, their counts, rates and sizes against the
  originals, the globe after a switch, and the fire's foot.
- `.shots/check_films_ny.gd -- <classic|ny|switched>` shoots the ship pages, the Chronik, the round
  screen and the fire. `switched` starts the game classic, opens them, then switches.
  `game_sheet.py` puts the three side by side in `.shots/films_ny/game_sheet.jpg`.
