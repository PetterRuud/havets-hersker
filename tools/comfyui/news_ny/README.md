# The news films of Grafikk: ny

Low-poly films for "Grafikk: ny" in place of the large news board's 26 films (`NewsBox`, the
240 × 144 film at +31, +67): ESCRA01..10 with ESCRA06A..E, ESCRB01..04 and 06, and ESCRC01..07; and
of the small board's 19, ESCRD01..15, 17 and 19..21 (120 × 80), one sailor ("The sailor", below).
`FilmStrip.path_for` plays `assets_hd/video/ny/<film>.hdfilm` while ny is on.
The large board's have no Tripo model of their own: the hulls, the treasure chest, the flag design, the town views and the
town's buildings were in the repo, and the rest is built in Blender code with the overhaul's kits.

Each film keeps its original's frame count, rate and size in its header (read from
`assets/video/<film>.pack`), so its sound and the board's layout stay right. The frames are rendered
at three times the original's size, 720 × 432, which reads at the board's 240 × 144 on any window up
to three times the game's 640 × 480 and keeps a render near two seconds a frame. The news boards play
a film once and hold its last frame (`NewsBox`, `FilmStrip.last_frame`). Where the original ends on
Smacker's ring frame (ESCRA03, ESCRA06B, ESCRC01..07, `FilmStrip.RING_FILMS`), ny's film has no ring
frame (`NY_RING_FILMS` leaves the news films out): its last frame goes on with the film and is the
one the board holds, so ny's film runs one frame (a tenth of a second) longer before it stops.

## Commands

    B=/Applications/Blender.app/Contents/MacOS/Blender
    P="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd <repo>

    $P tools/comfyui/films_ny/flag_textures.py tools/comfyui/films_ny/out/flags/tex   # ESCRA08's flag
    $P tools/comfyui/news_ny/fires.py sprites                                         # ~2 min, the fires ESCRA05 and 07 stand up
    $P tools/comfyui/news_ny/fires.py escra04                                         # ~4 min
    $B -b -P tools/comfyui/news_ny/news_render.py -- tools/comfyui/news_ny/out/news   # ~60-75 min
    $P tools/comfyui/news_ny/telescope.py                                             # ~10 s
    $P tools/comfyui/news_ny/news_pack.py [pack] [compare] [films=escra01,...]
    /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import

`news_render.py` takes `films=escra01,...`, `frames=0,40` (only those), `every=N` (every Nth and the
last, for a quick look), `samples=N` (16) and `scale=N` (3). On 2026-12-12 the 1,724 rendered frames
took 75 minutes of wall clock in two to four Blender processes sharing the GPU (about two seconds a
frame for one process alone; the alley, the fort's dust and the rain are the slowest). `out/` is
regenerable and not kept.

## The files

- `fires.py` makes the fires (issue #93, 2026-12-27). `CUTS` are three flames the painter made, cut out of the mission letter's
  pictures 19 and 20 (`missions_ny/paint/`); `licking` bends one for a moment in time by waves that run up through it, draws its tongues
  long and short and tears off their tips; `FIRES` puts three together. `sprites` writes 139 pictures of each to `out/fires/`.
  `escra04` makes that film out of the painting of picture 20: the painted fires taken out, moving ones put in, the further one
  behind the fence's black beams, sparks and smoke rising, the ground's glow wavering, the camera going slowly nearer.
- `news_render.py` renders the 18 scenes, each built once and moved frame by frame (`FILMS` maps a
  film to its frame count and builder; `Dyn` rebuilds what changes shape every frame: figures that
  move their arms, rain, smoke, a cloth). Places are given in the original's 240 × 144
  picture where it matters (`pic_at`, `pic_ground`, `pic_units`), so a thing stands where the
  original's does. It uses:
  - the battle box's kit (`battle/boards/events_render.py`: sky, sun, sea, clouds, walls, rubble,
    barrels, crates, `mesh_object` for the town's buildings);
  - the mission letter's (`missions_ny/missions_render.py`: the steep skies, `blue_day`, `streaks`,
    rails, plank floors, barrels lying, the cannon, scaffolds, towers; `missions_ny/people.py`: the figures, black for silhouettes);
  - the ship films' (`films_ny/ships.py`: the ship page's five ships, `place`, and the harbor's hulls for ESCRB02's storm;
    `films_ny/scene_kit.py`: the faceted sea, clouds that carry their own light, glows;
    `films_ny/round_flags.py`: the pirate flag's cloth and texture);
  - `tools/blender/town_buildings.py` (the harbour town, the fort's houses) and the object icons'
    Tripo treasure (`icons/things/treasure.glb`).
- `telescope.py` makes ESCRC01..07 from the town views (below).
- `news_pack.py` packs the frames (WebP, quality 86; ESCRB06 is ESCRB03's frames, as the original's
  two are one file) and writes the comparison sheets.

## The films

| Film | News | Original | Ny |
| --- | --- | --- | --- |
| ESCRA01 (181) | shipbuilding advances | a yard: a ship's pale frame among dark scaffold poles, a log pile on the left, men carrying timber; the camera trucks right | the same: two frames of pale ribs on their stocks (`hull_frame`), dark poles and braces, the log pile, timbers and crates, two men carrying a beam, one waving; the camera trucks right |
| ESCRA02 (61) | an attack by natives | the fort breaking in dust: walls, a round tower, timbers falling, rubble, a man down by a cart wheel, a helmeted defender | stone walls and the tower, the hoarding's beams falling (`falling`), rubble heaps, the bent coping stone, the man down, the defender with a red plume, dust rolling (`dust`); the camera sinks in |
| ESCRA03 (72) | an epidemic | a town alley at night, windows boarded with a red cross, the dead in shrouds, a man carrying one to a cart; the camera turns from the near wall down the alley | the same, the houses as blocks with roofs and windows, a lit door; the original ends on its first picture (ring frame), this one holds on the alley |
| ESCRA04 (83) | a warehouse burnt; sites lost for money | burnt works at dusk: a broken wall, an X-braced fence, a lattice tower, fires, embers | the mission letter's painted picture 20, which is the same scene, its fires moving (`fires.py escra04`) |
| ESCRA05 (139) | sites destroyed or ruined | fenced yards from above at night, fires blazing; the camera flies round | twenty-two fenced yards with timber frames (`compound`), timbers strewn about, seven painted fires (`Fire`) on heaps of charred beams, the camera circling in |
| ESCRA06A..E (76, 66, 76, 76, 76) | a new ship: brig, corvette, frigate, fluyt, galleon | the new ship off a quay by day, a moored ship's stern gallery on the left, barrels, men, the town on its hill; a slow zoom to the right. B: from low under cumulus, the ship tall | the same with the ship page's own ship of each kind (`new_ship`), the moored galleon's sails furled, the harbour town (`harbour_town`), the zoom measured from the original (1.45 times about (176, 80); B 1.2 about (186, 80)) |
| ESCRA07 (61) | a revolt; crew deserting | rebels black against a red sunset, a tower with a flag and a fire at its corner, weapons shaken, the big man in front raising his fist | the same (`mob`), the clouds lit from below; the big man raises his fist from 2.9 s |
| ESCRA08 (181) | a pirate captain hired | the pirate flag at the masthead, the round top with the lookout, stays, a sail; the camera rises up the mast | the flags agent's pirate design (SANIM5's) waving on the round flags' cloth, the top with its rail and the lookout, the ship rolling, the camera rising |
| ESCRA09 (181, 14.085 a second) | a pirate fight | from our deck by a gun, two ships come on bow first, a pirate's black sails close on the right; the camera runs out over the bow until they pass | the same with two brigs and a black-sailed galleon on a dark sea |
| ESCRA10 (121) | a pirate destroyed | the empty deck: banded masts, rail, barrel, boat, ratlines, a dead man hanging head down in the rigging, the wheel turning by itself | the same; the wheel is the command icons' wheel (`build.wheel`) standing up |
| ESCRB01 (76) | a treasure found | an open chest of gold and pearls, a skeleton sitting by it, a skull by a pit, glints | the Tripo treasure, a skeleton built of bones (`skeleton`), the skull and pit, spilt coins, glints flashing (`sparkle`) |
| ESCRB02 (76) | a ship lost in a storm | ships at night in rain, lightning, a ship's sails lit orange, flotsam on a sea green in the flashes | three hulls rolling, rain streaks, lightning bolts and flashes at the original's frames, a lantern on the left ship's sails, barrels and crates bobbing |
| ESCRB03 = ESCRB06 (61) | the crew starved or lost; the cargo plundered | the dark hold: ribs arching overhead, a hanging lantern, a coffin with a cross, crates, a sack, ropes | the same; the lantern swings and the camera sways with the ship |
| ESCRB04 (61) | mutiny | the mob of ESCRA07 on deck under the mast's top, ratlines, a yard, the captain hanged from it | the same mob (`mob`) under the mast, top, ratlines and yard, the hanged man turning |
| ESCRC01..07 (51) | a harbour sighted, by the town's kind | the town's land through a spyglass (below) | the town views' render of the same land |

### The telescope films

The originals are not a flight but the town's own MBACK picture of ground 0 for the town's set
(`World.town_kind`: ESCRC01..07 are sets 0..6) panned behind a moving circle. Matched against MBACK
frame by frame (2026-12-12): the land is MBACK at 0.305 of its size, its middle at y 233 and at x
180 + 5.29 a frame; the circle is 130 across, its middle at y 70.5 and x 69.5 + 1.96 a frame; frame
50 is the ring frame. `telescope.py` does the same with the town views' render of ground 0
(`assets/town/ny/views/[sS/]view00*.jpg`, the 4:3 middle MBACK at 2.4 times, with its wings for the
pan's ends), with a slight fall-off of light towards the rim. Sets 4 and 5 draw sets 0's and 3's views,
as the town does (`Plots.SET_LOOK`), so ESCRC05 and ESCRC06 show the same land as ESCRC01 and ESCRC04
where the originals differ a little in tone.

## Differences and open points

- The scenes are the original's subjects, compositions and motions in the overhaul's low-poly look,
  not traced: the people are the mission letter's faceted figures, the
  smoke and dust see-through faceted lumps, the clouds faceted. The originals' painted textures
  (stone, wood grain, mottled smoke) are flat colours here.
- ESCRA02's fort is a wall face more than the original's crowded ruin seen from inside; ESCRA03's
  houses are blocks with roofs; ESCRA05's fires stand up where two of the original's are blown flat.
- ESCRA06's moored ship is the ship page's galleon with its sails furled, its stern painted in bands and
  not carved as the original's.
- ESCRA09's ships are two brigs and a black-sailed galleon; the original's are three of one full-rigged
  kind.
- The sailor's skin and eyes are flat colours where the original's are painted; his cabin's carving is
  plain boards and beams; his hands are the model's, broader than the original's.

## The sailor (2026-12-24)

One man before two sets, as in the original. In fourteen films he stands in his cabin, raises his
right hand to his brow, holds the salute, lets it down and talks; in five (ESCRD02, 07, 10, 13 and 21)
he is on deck, turns to us and calls through both hands.

- `models/sailor.glb`, made by `sailor_model.py` from a Tripo model (`tripo_make.json` "sailor", 45
  credits) and the skeleton Tripo's rigging gave its small twin (25 credits): cut off at the hips,
  45,000 faces, a mouth cut along the lip line with teeth and dark behind, and a shape key that opens
  it. Its two sources are not kept.
- `sailor_films.py` builds the cabin and the deck by picture points, so they lie where the original's
  do, and poses him: the arm by where its wrist, elbow, fingers and palm point. `GESTURES` has the
  frames his arm begins to rise, is up, begins to go down and is down, read off each original.
- `voices.json` is how loud each fifteenth of a second of each film's own sound is, which moves his
  mouth. Three groups of films are one picture in the original (02, 07, 10 and 13; 05 and 06; 17 and
  20); ny's each follow their own words.
- `sailor_words.py` (2026-12-28) gives the same pictures another order for the Swedish, Danish and
  Finnish voices, in `src/data/sailor_words.json`, which `FilmStrip` plays them by. Nothing is
  rendered for it. It needs the Nordic disc's files in the checkout (`tools/original_languages.gd`);
  run it again when the films are rendered again.

      $P tools/comfyui/news_ny/sailor_films.py        # voices.json (ffmpeg)
      $B -b -P tools/comfyui/news_ny/sailor_films.py -- tools/comfyui/news_ny/out/news [films=escrd01] [every=5]
      $P tools/comfyui/news_ny/news_pack.py films=escrd01,...
      $P tools/comfyui/news_ny/sailor_words.py        # the other languages' order (a folder: strips to look at)

1,196 frames of 360 x 240 take about 45 minutes.
