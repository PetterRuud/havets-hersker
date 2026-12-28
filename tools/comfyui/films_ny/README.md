# The films of Grafikk: ny

Low-poly films for "Grafikk: ny" in place of four groups of the original's films. The classic look
keeps the original's films, and so does ny for the end films (`extro*`) and the small news board's
ESCRD films; the large board's news films are `../news_ny/`'s.
`FilmStrip.path_for` plays `assets_hd/video/ny/<film>.hdfilm` while ny is on. A film is opened as it
starts, so one started after a switch of "Grafikk" is the new look's. Tripo made two hulls for them on
2026-12-27 (issue #90, `models/`); the globe, the flag designs and the town's buildings were already in
the repo, and the rest is built in code.

| Film | Where | Original (frames, rate, size) | New |
| --- | --- | --- | --- |
| `brigg`, `korvette`, `fregatte`, `fleute`, `galeone` | the ship page (the buy box's "i", `ShipSheet`) | 81, 81, 61, 81, 101 at 10/s, 640 × 240 shown 640 × 480 | five still scenes after the originals' (pack ice, a moonlit night, a broadside at dusk, a harbor at night, a swell by day), 1280 × 960 |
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

    $B -b -P tools/comfyui/films_ny/ships.py -- tools/comfyui/films_ny/out/ships        # ~40 min alone
    $B -b -P tools/comfyui/films_ny/globe.py -- tools/comfyui/films_ny/out/globe        # ~2 min
    $P tools/comfyui/films_ny/flag_textures.py tools/comfyui/films_ny/out/flags/tex
    $B -b -P tools/comfyui/films_ny/round_flags.py -- tools/comfyui/films_ny/out/flags \
        tools/comfyui/films_ny/out/flags/tex back flags=1,2,3,4,5,6,7,8,9,10,11,12       # ~15 min
    $B -b -P tools/comfyui/films_ny/fire.py -- tools/comfyui/films_ny/out/fire          # ~3 min
    $P tools/comfyui/films_ny/pack.py [ships] [globe] [flags] [fire] [compare]
    /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import

Every Blender script takes `frames=0,40` (only those frames) and `samples=N`. `ships.py` also takes
`films=brigg,...`. `round_flags.py preview=N` renders the whole screen with film N's first frame.
`out/` is regenerable and not kept.

## The files

- `scene_kit.py` holds the shared Blender pieces:
  - the battle seas' light: a warm sun of 3.6 with a 2-degree disc, the sky's fill (0.72, 0.8, 0.92)
    at 0.55, and the Standard view;
  - a sky gradient that only the camera sees;
  - a faceted sea, a Delaunay triangulation of jittered rings that waves;
  - a haze that fades distant things into the horizon's colour;
  - low-poly clouds, far islands and tapered spars;
  - for the ship films: where a point of the 1280 × 960 picture lies in the scene (`ray`, `on_plane`,
    `at_depth`, `units`), so a rock, a crate or a cloud is put where the original's stands; faceted
    rocks with snow on their upward faces (`rock`); a far range whose skyline is a traced line of the
    picture, every point on its own ray (`ridge`); clouds whose faces carry their own light and shade
    for dusk and night skies (`cloud_vc`); glowing materials (`glow`, `glow_vc`), smoke that thins
    (`fading`) and a faceted ball (`ball`, the moon and the sun's disc). `Sea` also takes `spec` and
    `emit` (the night seas glow faintly in their own teal).
- `ships.py` renders the ship films, each its own still scene after the original's: the camera holds
  still, the ship barely moves, and every motion is periodic over the film, so the last frame is the
  first, as the ring frame is, and the page's loop has no jump.
  - The ships were the harbor's small Tripo hulls until 2026-12-27 and did not bear being seen close.
    Now the galleon's and the fluyt's hulls are Tripo's, made to be seen from astern
    (`models/galleon.glb`, `fluyt.glb`; `tripo_make.py`'s `stern_galleon` and `stern_fluyt`), without
    masts, since what Tripo makes of ropes and spars is lumps. The brig's, the corvette's and the
    frigate's are lofted here (`lofted`: strips of colour from the keel up, ports with guns, a quarter
    gallery, a gilt head). `rig.py` has the masts, tops, yards, ropes, sails and furled sails for all
    five (`galleon_rig`, `fluyt_rig`, `square_rig`), set where the original's stand: a point of its
    picture was read back into the ship's own frame through the scene's camera.
  - `brigg`: the brig nearly bow on in pack ice by day, four square sails on each of its two masts,
    under a pale lavender sky with thin streaks of cloud, the
    sun low behind its sails. The ice is faceted in the picture's own space, and a facet is water
    where the original's first frame is blue (`original_picture`, read from
    `assets/video/brigg.pack`), so its leads lie where the original's do. Grey mountains along the
    horizon follow the original's skyline, read column by column; the dark rocks and icy crags stand
    where the original's do (`BRIGG_ROCKS`). It rolls half a degree.
  - `korvette`: the corvette broadside at night, its bow to the right, green sides under a dark blue
    strake as the original's, its sails dim against a sky of faceted dark clouds. The full moon, radius 108, stands
    at (790, 205), 40 pixels right of the original's, and lights the scene from behind the ship (its light kept out of reflections,
    so the sea has no hard glint). The faceted teal sea glows faintly. The ship rolls a degree and
    the sea's facets shimmer as they move.
  - `fregatte`: the frigate broadside and close under a stormy dusk ceiling, its bow to the right and
    its stern cut by the picture's left edge, a lantern on the quarterdeck lighting its mizzen orange;
    the corvette and the brig of its fleet lie beyond on the right by a dark low coast. It fires a
    broadside from frame 10: each gun port flashes for two frames, from the middle outwards, and four faceted puffs of
    smoke roll out along the gun deck and thin away over 26 frames, gone by frame 45.
  - `fleute`: the fluyt at night in harbor, the camera low on the quay by its stern quarter (set in
    the ship's own frame, `FLEUTE_CAM`), looking up at its high plum-brown stern with gilt mouldings.
    Its square sails are furled under their yards, and the lateen yard's sail hangs in swags across the
    top left (`swags`). A lamp post with its lantern, torches (`Flame`, flickering in
    whole cycles of the film) and crates, barrels and a gangplank stand on the quay; the galleon lies
    moored ahead, and tall houses, halls and a church of
    `tools/blender/town_buildings.py` stand dark across the harbor, a third of their windows lit
    (`town_mesh`).
  - `galeone`: the galleon by day, seen from low at the water three quarters from astern, as the
    original's: its painted stern castle at the right, the bow away to the left. The camera was solved
    from seven points of the original's hull. It heaves and rolls three
    and a half degrees on a teal swell (the sea's rings start at the camera, so the near facets are
    small, and the near swell hides the hull's foot), the sun stands behind its sails with a glare
    of faint rings (`halo`), and its sails glow through (`sail_glow`). Rocky cliffs follow the
    original's skyline at both sides, and four gulls circle, beating their wings (`Gull`).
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
  - The original's frame count, rate and size are read from `assets/video/<film>.pack`.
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
