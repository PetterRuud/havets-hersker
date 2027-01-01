# The news films of Grafikk: ny

Films for "Grafikk: ny" in place of the large news board's 26 (`NewsBox`, the
240 × 144 film at +31, +67): ESCRA01..10 with ESCRA06A..E, ESCRB01..04 and 06, and ESCRC01..07; and
of the small board's 19, ESCRD01..15, 17 and 19..21 (120 × 80), one sailor ("The sailor", below).
`FilmStrip.path_for` plays `assets_hd/video/ny/<film>.ogv` while ny is on.
The large board's are rendered in the look of the mission letter's pictures and the town views (issue 13,
2026-12-29; until then they were low-poly scenes). They are made of the same kits, and of what the repo had:
no new Tripo model went into them. The small board's have one, the sailor.

Each film keeps its original's frame count, rate and size (read from
`assets/video/<film>.pack`, kept in `src/data/films_ny.json`), so its sound and the board's layout stay right. The frames are rendered
at three times the original's size, 720 × 432, which reads at the board's 240 × 144 on any window up
to three times the game's 640 × 480. The news boards play
a film once and hold its last frame (`NewsBox`, `FilmStrip.last_frame`). Where the original ends on
Smacker's ring frame (ESCRA03, ESCRA06B, ESCRC01..07, `FilmStrip.RING_FILMS`), ny's film has no ring
frame (`NY_RING_FILMS` leaves the news films out): its last frame goes on with the film and is the
one the board holds, so ny's film runs one frame (a tenth of a second) longer before it stops.

## Commands

    B=/Applications/Blender.app/Contents/MacOS/Blender
    P="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd <repo>

    $P tools/comfyui/films_ny/flag_textures.py tools/comfyui/films_ny/out/flags/tex   # ESCRA08's flag
    $B -b -P tools/comfyui/news_ny/news_films.py -- tools/comfyui/news_ny/out/news    # ~3 h; ESCRA04 and 05 are half of it
    $P tools/comfyui/news_ny/telescope.py                                             # ~10 s
    $P tools/comfyui/news_ny/news_pack.py [pack] [compare] [films=escra01,...]
    /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import

`news_films.py` takes `films=escra01,...`, `frames=0,40` (only those), `every=N` (every Nth and the
last, for a quick look), `part=1/2` (every second frame, for two processes), `missing=1` (only the frames
that are not there yet, after a stop), `samples=N` (40) and `scale=N` (3). `scale=1 samples=8` shows a frame in
a second or two. One Blender takes about 5 GB, half of it the GPU's, so do not run two on a machine with 16. `out/` is regenerable and not kept; the grids of the fire and the
smoke are written to `missions_ny/render/grids/`, as the mission pictures' are.

## The files

- `news_films.py` puts the scenes together and renders; `film_kit.py` is what they share: from a place in the original's
  picture to a place in the scene (`seen`, `lying`), what changes its shape from frame to frame (`Moving`), keyed paths
  (`path`), the ship's sway (`shake`) and the render. Where the original's camera moves, ours was fitted to points followed
  through its frames.
- `films_ashore.py`: ESCRA01..05, 07 and ESCRB04. `films_afloat.py`: ESCRA06A..E, 08, 09, 10, ESCRB02 and 03.
  `films_treasure.py`: ESCRB01.
- They are built with the mission letter's kits (`missions_ny/missions_scenes.py`, `missions_fire.py` with its volumes of
  fire and smoke, `missions_quay.py`, `picture_surfaces.py`) and those in `tools/blender/`: `open_sea.py` (its waves roll
  on with `Tile.at_time`), `sail_ships.py`, `town_buildings.py`, and `bodies.py`, which grows people, skeletons and the
  dead in their shrouds from code: limbs melted together in a grid of distances and skinned, posed by where their hands
  and feet are. ESCRA04 and 02 are the letter's pictures 20 and 21 (`scene_20`, `scene_21`) set moving, as in the original.
  The pirate flag's design is `films_ny/flag_textures.py`'s.
- The first, low-poly films' scripts went on 2026-12-29 (`news_render.py` and `fires.py` are in git at `1e77b103`,
  `sent_kit.py` at `0dc74b94`). Four of the frames are also the battle box's pictures (`battle/boards/events_view.py`).
- `telescope.py` makes ESCRC01..07 from the town views (below).
- `news_pack.py` makes the films of the frames (Ogg Theora, quality 56, with `films_ny/ogv.c`, which must be built first;
  ESCRB06 is ESCRB03's frames, as the original's two are one file) and writes the comparison sheets. In the sailor's films every
  16th picture is whole, as the other languages play them in another order.

## The films

| Film | News | Original | Ny |
| --- | --- | --- | --- |
| ESCRA01 (181) | shipbuilding advances | a yard: a ship's pale frame among dark scaffold poles, a log pile on the left, men carrying timber; the camera trucks right | the same: a pale hull in frame, keel, ribs and ribbands (`ship_frame`), behind dark poles and braces, a second one further off, the pile of barked logs on the left, squared timber across the foreground, cases on the right that come in, men carrying a beam and one waving; the camera trucks right |
| ESCRA02 (61) | an attack by natives | the fort breaking in dust: walls, a round tower, timbers falling, rubble, a man down by a cart wheel, a helmeted defender | the letter's picture 21 in dust, its walls carried on to both sides, for the camera turns from the round tower to the broken wall: the defender in his armour and plumed helmet and the one in blue who falls before him, one in white on the wall's stump with a sword, one down by the gun's wheel who gets his sword up, natives with spear and club in the court, the high tower and the gallery in the haze |
| ESCRA03 (72) | an epidemic | a town alley at night, windows boarded with a red cross, the dead in shrouds, a man carrying one to a cart; the camera turns from the near wall down the alley | the same by moonlight: the boarded door with its cross, the camera turning into the lane; the low house, the plastered wall with its gallery, the tall stone house, the shed, wet round stones; the dead in their shrouds (`shroud`), the man who brings one over his shoulder and lays him on the cart |
| ESCRA04 (83) | a warehouse burnt; sites lost for money | burnt works at dusk: a broken wall, an X-braced fence, a lattice tower, fires, embers | the letter's picture 20, which is the same scene, its fires burning (`burn`), the smoke going, the camera going slowly nearer |
| ESCRA05 (139) | sites destroyed or ruined | fenced yards from above at night, fires blazing; the camera flies round | the same: fenced yards with what is left of their houses, timbers strewn about, woods round it all, seventeen fires, four of the places blown flat by the wind, the camera's way as the original's |
| ESCRA06A..E (76, 66, 76, 76, 76) | a new ship: brig, corvette, frigate, fluyt, galleon | the new ship off a quay by day, a moored ship's stern gallery on the left, barrels, men, the town on its hill; a slow zoom to the right. B: from low under cumulus, the ship tall | the same with a ship of each kind out of `sail_ships.py` (`arrival`), her side painted as the original's (`SIDES`, `browned`), the moored ship's carved stern gallery with its gilt beasts and scrolls (`moored`), the quay's stones, jetty and barrels, the town over the water; the camera's way measured from the original |
| ESCRA07 (61) | a revolt; crew deserting | rebels black against a red sunset, a tower with a flag and a fire at its corner, weapons shaken, the big man in front raising his fist | the same: the mob in black (`mob`), every head, fist and weapon on a path read off the original's frames; the cloud bank whose rims the sun still has (`dusk`), the tower with its flag and torches |
| ESCRA08 (181) | a pirate captain hired | the pirate flag at the masthead, the round top with the lookout, stays, a sail; the camera rises up the mast | the same: the pirate design waving (`waving`), the round top with its two galleries and the lookout, the shrouds, an old tanned sail in its cloths, the yards; the camera climbs round the mast |
| ESCRA09 (181, 14.085 a second) | a pirate fight | from our deck by a gun, two ships come on bow first, a pirate's black sails close on the right; the camera runs out over the bow until they pass | the same: our small ship's bow with a gun's barrel and two cases on deck, two ships coming on, the one with black sails passing close on the right, on a grey sea |
| ESCRA10 (121) | a pirate destroyed | the empty deck: banded masts, rail, barrel, boat, ratlines, a dead man hanging head down in the rigging, the wheel turning by itself | the same: the mast built of staves with its wooldings, yards with their lashings and hanging ropes, the boats and the spars across them, the lantern, the dead man over the yard and the one head down in the rigging, the broken wheel turning |
| ESCRB01 (76) | a treasure found | an open chest of gold and pearls, a skeleton sitting by it, a skull by a pit, glints | the same: the sunken chest full of gold with its lid thrown back, a rolled chart, pearls, the one who still sits by it with his chin in his hand (`skeleton`), another's skull and bones on a black rag, a cup, a wreck down the shore; glints run over the gold where the original has them; the camera's way worked out from the chest's corners |
| ESCRB02 (76) | a ship lost in a storm | ships at night in rain, lightning, a ship's sails lit orange, flotsam on a sea green in the flashes | the same: the near ship with her sails lit by our lanterns, the left one with fire under hers, the far one, seen only in the flashes; clouds lit from behind, the bolts and flashes at the original's frames and in its places, rain, casks, cases and broken timber adrift |
| ESCRB03 = ESCRB06 (61) | the crew starved or lost; the cargo plundered | the dark hold: ribs arching overhead, a hanging lantern, a coffin with a cross, crates, a sack, ropes | the same: the ribs, the coffin with its crucifix, casks, cases and sacks, two lanterns and ropes that swing with the ship; the camera's way worked out from the coffin's corners |
| ESCRB04 (61) | mutiny | the mob of ESCRA07 on deck under the mast's top, ratlines, a yard, the captain hanged from it | the mob of ESCRA07 under the mast, the letter's picture 18 (`gallows`) set moving: top, ratlines, yard and the hanged man turning |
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

- The people are built in code and plainer near by than the original's painted ones; most of the films keep them in the
  dark, in dust or far off, as the original does.
- ESCRB02's far ship and ESCRA09's three are of `sail_ships.py`'s kinds, not the original's one full-rigged kind.
- The sailor is a more natural man than the original's, whose head is longer and whose eyes stand out;
  his shirt's topmost white stripe is broken by the straps. The window behind him has the colours and
  the shapes that can be made out in the original's, which is a smear.

## The sailor (2026-12-29)

One man before two sets, as in the original. In fourteen films he stands in his cabin, raises his
right hand to his brow, holds the salute, lets it down and talks; in five (ESCRD02, 07, 10, 13 and 21)
he is on deck, turns to us and calls through both hands. The first ones, of 2026-12-24, were low-poly;
these are in the look of the other films (issue 13), with a new man.

- `models/sailor.glb`, made by `sailor_model.py` from one model of Tripo Studio's (text to model, HD
  v3.5, by the words below; the original's picture was not given to it): cut off at the hips, 90,000
  faces with the face kept densest, the lip line cut open with the lips folded in and teeth and a
  tongue behind, and two shape keys, `open` (the lower lip and the jaw) and `round` (the mouth drawn
  together). Tripo's own rigging failed on him, so his skeleton is made here: its joints were read off
  square views of him (`SPINE`, `ARM`, `HAND`), the weights are Blender's. The raw model is not kept.
- `sailor_sets.py` builds the cabin and the deck by picture points read off the middle value of the
  original's frames, so each post, cask, candle, stay and shroud lies where the original's does.
- `sailor_films.py` poses him: the arm by where its wrist, elbow, fingers and palm point. `GESTURES`
  has the frames his arm begins to rise, is up, begins to go down and is down, and `STANDS` which way he
  is turned and how near he stands, both read off each original: in six of the cabin films he is turned
  to his left and holds the hand higher. His eyes are painted anew for each frame (`Eyes`): they stay
  on us while his head moves, and he blinks.
- `voices.json` is how loud each fifteenth of a second of each film's own sound is, which opens his
  mouth, and `vowels.json` where the weight of the sound lies, which rounds it. Three groups of films
  are one picture in the original (02, 07, 10 and 13; 05 and 06; 17 and 20); ny's each follow their own
  words.
- `sailor_words.py` (2026-12-28) gives the same pictures another order for the Swedish, Danish and
  Finnish voices, in `src/data/sailor_words.json`, which `FilmStrip` plays them by. Nothing is
  rendered for it. It needs the Nordic disc's files in the checkout (`tools/original_languages.gd`);
  run it again when the films are rendered again.

      $B -b -P tools/comfyui/news_ny/sailor_model.py -- RAW.glb tools/comfyui/news_ny/models/sailor.glb
      $P tools/comfyui/news_ny/sailor_films.py        # voices.json, vowels.json (ffmpeg)
      $B -b -P tools/comfyui/news_ny/sailor_films.py -- tools/comfyui/news_ny/out/news [films=escrd01] [frames=0,12]
      $P tools/comfyui/news_ny/news_pack.py films=escrd01,...
      $P tools/comfyui/news_ny/sailor_words.py        # the other languages' order (a folder: strips to look at)

1,196 frames of 360 x 240 take about 25 minutes. The words the model was made by:

> Realistic full body figure of a young sailor of about 1600, a grown man in his late twenties, lean and
> strong. Natural human proportions, detailed realistic face: long narrow face, high forehead, strong
> cheekbones, straight narrow nose, light grey eyes open and looking straight ahead, clean shaven, full
> lips closed, calm serious look. Very short cropped dark brown hair, ears free. Tanned skin with fine
> natural skin detail, muscular bare arms and shoulders. He wears a sleeveless knitted shirt with broad
> horizontal stripes of deep blue and off-white, a thick round blue hem at the wide neckline and at the
> armholes, and plain dark linen trousers, bare feet. He stands upright and symmetrical in an A-pose
> facing forward, both arms held straight and well away from the body, palms turned towards the thighs,
> hands open with all five fingers straight and clearly apart.

Not wanted: low poly, faceted, cartoon, stylized, doll, big head, hat, cap, beard, moustache, sleeves,
collar, holding anything, fists, fused fingers, tattoos, extra limbs, asymmetrical pose, base, pedestal.
