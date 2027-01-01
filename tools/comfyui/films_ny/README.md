# The films of Grafikk: ny

Films for "Grafikk: ny" in place of the original's. The ship page's five, the round screen's twelve flags and the town's fire
are rendered after the originals in the look of the harbor and the battle (2026-12-29), and so are the seven promotions and the
two ends (2026-12-30, issue 17) and the intro (2026-12-31, issue 22); the globe is still that of 2026-12-12, the command icons' Tripo model turned round. The classic
look keeps the original's films. The news boards' films are `../news_ny/`'s.
`FilmStrip.path_for` plays them from `assets_hd/video/ny/` while ny is on: `globe`, `sanim1`..`12` and `manim1` are `.hdfilm` packs
of WebP pictures, the others Ogg Theora, `.ogv`. A film is opened as it
starts, so one started after a switch of "Grafikk" is the new look's. Everything is built in code but the globe and
the people. `models/` has the people of the promotions, the ends and the intro (their words are in `PEOPLE.md`), and the two hulls that Tripo made
on 2026-12-27 for the ship page's earlier films (issue #90); `tools/blender/sail_ships.py` (`stern_hull`) still puts those in
other pictures.

| Film | Where | Original (frames, rate, size) | New |
| --- | --- | --- | --- |
| `brigg`, `korvette`, `fregatte`, `fleute`, `galeone` | the ship page (the buy box's "i", `ShipSheet`) | 81, 81, 61, 81, 101 at 10/s, 640 × 240 shown 640 × 480 | the originals' five scenes built and rendered again (pack ice, a moonlit night, a broadside at dusk, a harbor at night, a swell by day), 1280 × 960 |
| `globe` | the Chronik, CPANEL + (45, 57) | 33 at 10/s, 96 × 96, black clear | the Tripo globe's ball turned once round, 384 × 384 with alpha |
| `sanim1`..`12` | the round screen, (241, 39) on SBACK | 10 (+ ring frame on 1..5) at 10/s, 204 × 252 (6..12: 204 × 240) | the original's twelve flags on the original's cloth, over its masts and clouds built and rendered again, 408 × 504 |
| `manim1` | a burning lot in the town | 77 at 14.08/s, 68 × 56, black clear | the original's tall flame and five small ones in burning volumes, 272 × 224 with alpha |
| `rank1`..`7` | the promotion, full screen (`NewsBox`) | 21 (7: 22), the last the ring frame, at 10/s, 640 × 480 | one man in the dress of each rank before a place of its own, 1280 × 960 |
| `extro1` | under a loss and another's win, full screen | 27 + ring frame at 10/s, 640 × 480 | the prisoner in his cell, 1280 × 960 |
| `extro2` | after the player's win, full screen (`VideoBoard`) | 825 at 10/s, 640 × 184 shown 368 high | the nine shots of the way home to the throne, 1280 × 736 |
| `intro` | the start menu's Intro (`StartMenu`) | 1537 at 12/s, 640 × 184 shown 368 high | its 21 shots built and rendered again, 1280 × 736 |

Each new film keeps its original's frame count, rate and size (a pack in its header, an `.ogv` in `src/data/films_ny.json`), and its
frames are larger. The flags are the exception: all twelve are ten frames, the wave's period, with no ring frame,
and all fill 204 × 252. The facts read from the originals, and the ship page's loop, are in
`notes/ghidra/screens.md` (the scene films).

## Commands

    B=/Applications/Blender.app/Contents/MacOS/Blender
    P="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd <repo>

    $B -b -P tools/comfyui/films_ny/ship_films.py -- tools/comfyui/films_ny/out/ship_films     # ~70 min alone
    $B -b -P tools/comfyui/films_ny/globe.py -- tools/comfyui/films_ny/out/globe        # ~2 min
    $P tools/comfyui/films_ny/round_designs.py tools/comfyui/films_ny/out/flags/tex     # 40 s
    $P tools/comfyui/films_ny/round_sky.py tools/comfyui/films_ny/out/flags/sky.png
    $B -b -P tools/comfyui/films_ny/round_flags.py -- tools/comfyui/films_ny/out/flags \
        tools/comfyui/films_ny/out/flags/sky.png tools/comfyui/films_ny/out/flags/tex \
        back flags=1,2,3,4,5,6,7,8,9,10,11,12       # ~10 min
    $B -b -P tools/comfyui/films_ny/fire.py -- tools/comfyui/films_ny/out/fire          # ~5 min
    $B -b -P tools/comfyui/films_ny/rank_films.py -- tools/comfyui/films_ny/out/rank samples=192 missing=1  # ~80 min
    $B -b -P tools/comfyui/films_ny/end_films.py -- tools/comfyui/films_ny/out/end missing=1                # ~4 hours
    $P tools/comfyui/films_ny/compass_card.py tools/comfyui/films_ny/out/intro/card.png  # first, for the intro's compass
    $B -b -P tools/comfyui/films_ny/intro_films.py -- tools/comfyui/films_ny/out/intro_film missing=1       # ~10.5 hours
    # the encoder, once: how ogv.c is built into out/ogv is said at its top
    $P tools/comfyui/films_ny/pack.py [ships] [globe] [flags] [fire] [ranks] [ends] [intro] [compare]
    /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import

Every Blender script takes `frames=0,40` (only those frames) and `samples=N`. `ship_films.py` also takes
`films=brigg,...`, `missing=1` (only the frames that are not there), `part=1/2` and `scale=N`. `round_flags.py preview=N` renders the whole screen with film N's first frame.
`rank_films.py` takes `films=1,2`, and `end_films.py` and `intro_films.py` `shots=doors,throne`, `every=10` and `scale=N`; from a run that was stopped, `missing=1`
goes on where it was. The throne need only be rendered to frame 727, which is then held (`pack.py`, `ends`).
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
- `scene_kit.py` holds what the first films shared (globe.py uses it still, and the letters' and the icon's scripts): a light, the
  render settings, a sky only the camera sees, a faceted sea that waves, a haze, clouds and spars.
- `globe.py` renders the globe.
  - The command icons' Tripo globe (`icons/commands/models/globe.glb`) is split: the faces within
    0.302 of the ball's middle (0, 0, 0.65) turn, and the rings, the pin and the stand stay.
  - It turns once round in the 33 frames, west to east.
  - It is fitted to the frame's height as the original's: the pin at the top row, the foot on the
    bottom one.
  - The light is the icons'.
- The round screen's flags are `round_flags.py`'s, with `round_designs.py`, `round_sky.py`, `round_sky.json` and
  `round_cloth.json`.
  - **The scene** is SBACK's own: the three masts, each a lower mast and a topmast held together by iron caps, with their
    bands, lashings, crosstrees, yards, lifts, shrouds, ratlines and railed tops, the ropes that cross the picture, the far
    sea and the rows of white clouds. Every one of them is given by where SBACK shows it and how far off it stands (`at`).
  - **The sky** is `round_sky.py`'s: some thousand round puffs heaped where the clouds lie, lit from the upper left. Where
    they lie is a coarse reading of SBACK (`round_sky.json`: 64 × 38 digits), and the colours are its darkest, middle and
    lightest at each height.
  - **The designs** are `round_designs.py`'s, drawn in code after the films' own flags unrolled. SANIM1..5 are England, France,
    Castile, Portugal and the pirates; SANIM6..8 Sweden, Denmark and the Hanse; SANIM9..12 Montague, Kreuzheim, Espinoza and
    vabbLargers.
  - **The cloth** is the original's. Its twelve films show one cloth in one wave of ten frames (SANIM6 and 8..12 begin a frame
    later in it), so the frames were solved together: first where each point of the cloth is in the picture, and how bright;
    then the straight lines of the crosses and quarters made the grid true; then how far each point is towards us, from how
    much the cloth is foreshortened, with the brightness telling which way it leans; last all of it once more as one smooth
    surface. `round_cloth.json` holds its control points, `Flag` lays the surface out again. Against the originals the points
    lie within 0.7 pixel and the light follows theirs (correlation 0.98).
  - **The light on the cloth** is the one found with it (`SUN`, `SKY`, `LIT`), from the upper left and a little behind, and it
    multiplies the design's colours as they are shown, as the original's does. The cloth casts no shadow and is not lit by the
    scene, so the backdrop outside the film's place stays true.
  - The ropes from the ring at the masthead and down to the crosstrees follow the cloth's two eyes frame by frame. The
    backdrop has the lower one as it hangs in the first frame.
  - The backdrop is rendered whole (`back.png`), the flags in the film's place with a margin, for `pack.py` to cut exactly.
- `flag_textures.py` writes the shared flags' flat designs (`../flags/designs.py`) by film. The news film with the pirate's
  flag uses it still (`../news_ny/`); the round screen did until 2026-12-29.
- `fire.py` renders the fire.
  - MANIM1 is one filmed flame laid six times over a building: a tall one at its foot and five small ones round it. Where
    each stands (`FIRES`), and how high and how bright the flame is through the film (`HIGH`, `STRONG`: high, a lull a
    fourth of the way in, slowly up again, a spurt, a shorter lull), were read from its frames.
  - The flames are the mission letter's burning volumes (`../missions_ny/missions_fire.py`, `flame` and `burn`), each with
    its own tongues. The two that burn on the roof stand lower than the original's, since ny's burnt works are lower; so all
    six stand on both works' sprites at all four slants.
  - A flame has no body, so `clear` gives each pixel as much cover as it shines.
  - The lot's middle stands at (34, 50) of the 68 × 56 frame, seen at 18 degrees, and the frame is 2.9 units across (the works
    are two); `Plots.FIRE_FOOT` and `FIRE_UNITS` must match these.
  - The original's town plays the film round for as long as the town is shown (widget flags 0x835), so the last 14 frames
    pass over into the fire as it was before the first, and frame 76 runs into frame 0.
- `ogv.c` writes an Ogg Theora film of plain pictures, as neither Homebrew's ffmpeg nor OpenCV does.
- `pack.py` turns the renders into the films: HDMV packs of the globe, the flags and the fire (WebP frames, alpha where the
  original's black is clear), Theora of the rest.
  - The original's frame count, rate and size are read from `assets/video/<film>.pack`. A ship film's last frame is its first.
  - An `.ogv` leaves out a ring film's last frame, which is its first picture again, and has the picture a film holds to its end
    once: EXTRO2 is 728 pictures for its 825 frames. The table says how many, and `FilmStrip` does the rest.
  - The Theora qualities are `THEORA` in `pack.py`, 0 to 63. EXTRO2's moving shots have 42 and its throne, which one looks at for
    long, 58. At least every 64th picture is whole, as Godot finds a picture from the whole one before it.
  - `film_of` reads a film of either kind back, for the comparison sheets and `news_ny/sailor_words.py`.
  - It writes the round screen's backdrop, `assets/map/ny/x4/round_back.jpg` (1280 × 960, the
    half-scale JPEG `Style.art` takes).
  - It checks that every flag frame's edge is the backdrop's own pixels (the mean difference is
    about 0.1 of 255).
  - `compare` writes the sheets in `.shots/films_ny/`, classic above ny: `<ship film>.jpg`,
    `globe.png`, `manim1.png`, `sanim.jpg` and `round_screen.jpg`.
- The promotions are `rank_films.py`'s, with `rank_sets.py` (the seven places) and `rank_trees.py` (trees, bushes and grass grown in
  code: a branch grows towards the light and is as thick as all that it carries).
  - **The place.** The camera was found from each picture's horizon and its straight lines, so a point of the picture is a point on
    the ground (`at`, `R.place`), and walls, windows, columns, casks, ships and trees stand where the original has them.
  - **The man** is a model of his own for each rank, a half figure with his dress and his things. `MEN` says where the original's man has
    his eyes and his belt, and the model is stood so that its own come there. `rank1_tail.py` moved the first man's fox tail to
    the side the original has it on.
  - **The breath** goes up and down in 20 frames: chest, shoulders and head, as far as the original's do. Eleven are rendered, and `pack.py`
    lays them there and back. No man blinks, in the original either. Each frame is also rendered with the man alone, and only he
    is taken from it; what is round him is the first frame's, so that nothing flickers there.
- The ends are `end_films.py`'s. Each shot is a function that builds its place and gives back what sets it to a frame:
  `end_cell.py` (EXTRO1), `end_shore.py` with `end_town.py` (fleet, landing, quay, square) and `end_palace.py` (ride, steps, doors, audience,
  throne). The cameras, the walks and the doors' swing follow the original's frame by frame, solved from points that could be
  followed through its pictures (`notes/ghidra/films.md`), so every cut and every step falls on the sound as it did.
  - **The people** are given joints by `end_people.py`, in numpy alone: Tripo's own rigging fails on these meshes, and Blender's weights
    leave holes in a mesh of so many loose pieces. The joints are read off square views of each model, a point belongs to the
    bone nearest along the skin, and a coat's skirts follow the thighs only so far. The rows of guards share a few poses.
  - **The hall** of the doors and the audience is the seventh promotion's, as in the original. Its two paintings are the original's
    own, Perugino's Christ Giving the Keys and Veronese's Wedding at Cana, cut from public-domain scans on Wikimedia Commons
    (`paintings/make.py`).
  - **The sun on the water** (`glints` in `end_shore.py`) is small wave facets that mirror the sun's lamp to the eye, on the
    crests alone and equally many over the picture, where the original has white dots. They are mirrors and not lights, so
    where a wall or a ship keeps the sun off there are none, and it must stay so.
  - **The prince on the throne** is a model of its own, made sitting. It looked straight out with the chin up, so `bow` in
    `end_palace.py` bends the head forward and down to where the original's is; the win's words then stand clear of his eyes.
  - Different from the originals on purpose: sharp pictures; the guards' faces and the sailors are people and not pins; the sky's clouds are
    clouds.
- The intro is `intro_films.py`'s, which has the table of its 21 shots; the work of rendering them is `end_films.py`'s. The cameras, the cuts
  and what happens at which frame are the original's (`notes/ghidra/films.md`, "INTRO"), so it all falls on the sound as it did.
  - `intro_sea.py`: the two ships by night, in the dusk and in the morning mist, one place in all three; the ships are
    `tools/blender/sail_ships.py`'s. `intro_guns.py`: the linstock and the muzzle.
  - `intro_deck.py` has what every shot aboard is put together from (planks, masts, rails, crates, casks, rope, nets, lanterns, the smoky night, the poses
    of those who fight) and the fight. `intro_ship.py` is the great deck by night and by day with the skeleton on its boom, and
    `Swinger`, one who hangs on a rope and is moved by where in the picture his hands are. `intro_boarding.py` is the other
    ship's side and the four shots of the boarding, `intro_barrel.py` the barrel, `intro_wheel.py` the helm.
  - `intro_cabin.py`: the captain's cabin, measured from its two wide views, by night and the day after. Its three paintings
    stand in for the original's, whose they are was not found: cut from public-domain scans on Wikimedia Commons (`paintings/make.py`).
  - `intro_compass.py` and `compass_card.py`: the compass, its card drawn anew with curves.
  - **The people** are three sailors in five sets of clothes, a skeleton and a pair of hands. Their breeches' other colours are
    dyes that ask where on the resting body a point is, so they do not swim when he moves (`INTRO` in `end_people.py`).
  - Different from the original on purpose: the pictures are sharp and the people are people; some more is seen in the dark; the
    skeleton has no rags.

## In the game

- `FilmStrip.path_for` picks the ny film.
- `ChronicleBoard` starts the globe's film again when the look has changed since its last page.
- `RoundFlags` fetches SBACK again as it opens (`Style.redress`), so its backdrop follows a switch.
- `Plots.play_fire` stands ny's fire on the burnt factory over a rendered view. `Plots.view_fire`
  puts its foot on the ground point the sprite stands on, at the sprite's scale. Like the factory,
  it is hidden behind what stands nearer in the picture (`_view_hide`).
- `NewsBox` lays the promotions and EXTRO1 under their words, and `VideoBoard` plays EXTRO2, as in the classic look.
- `tests/films_ny.gd` checks the films' choice by look, their counts, rates and sizes against the
  originals, the globe after a switch, and the fire's foot.
- `.shots/check_films_ny.gd -- <classic|ny|switched>` shoots the ship pages, the Chronik, the round
  screen and the fire. `switched` starts the game classic, opens them, then switches.
  `game_sheet.py` puts the three side by side in `.shots/films_ny/game_sheet.jpg`.
