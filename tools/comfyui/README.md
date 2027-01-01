# Tripo through ComfyUI

A trial of generating models with the Tripo nodes in ComfyUI instead of the Tripo web studio.

ComfyUI lives outside the repo in `~/Developer/ComfyUI` (Python 3.12 venv, ComfyUI-Tripo 2.0,
tripo3d 1.0). The nodes spend Open API credits (platform.tripo3d.ai, the `tsk_` key the `tripo`
CLI uses), not the web studio's credits.

    cd ~/Developer/ComfyUI
    TRIPO_API_KEY=tsk_... .venv/bin/python main.py --listen 127.0.0.1 --port 8188

Open http://127.0.0.1:8188 and load `frigate_api.json`, or post it to `/prompt` as `{"prompt": ...}`.
The graph is Generate model (text, v3.1) -> Smart low poly (P-v3.0, 6000 faces, baked, smart UV);
the GLBs land in `~/Developer/ComfyUI/output` with the prefix `frigate_`.

To see a result as the harbor camera sees the ships (pitch 71, ink lines, the harbor's sea):

    YAW=1.05 Blender -b -P tools/blender/glb_preview.py -- MODEL.glb OUT.png

First run, 2026-11-20: 20 credits for the model (1.46 M faces), 35 for the low poly (6.4 k faces).
From text Tripo makes up a busy ship (three tiers of sail, many yards, a stacked stern), and fewer
faces in the low poly only break its sails into shards; it is not the plain look of the user's
harbor picture.

## From the user's picture (the way that works)

All five hulls in `assets/models/ships/tripo/` were made this way on 2026-11-20, each from the ship
in the owner's harbor picture (`refs/harbor_user.png`) that the Blender harbor read as that type: the long one with gun ports is
the frigate, the upper pier's middle one the corvette, its end one the brig, the small golden
two-master the fluyt, the big one at the lower pier the galleon.

1. Crop the ship (its `PICTURE_SHIPS` box, x 1.6 for the 1024-wide file), scale it up 4x, and have
   Tripo's image-to-image redraw it as a clean, isolated low-poly render that keeps its design
   (15 credits). The hull's description is in the script:

       TRIPO_API_KEY=tsk_... ~/Developer/ComfyUI/.venv/bin/python -I tools/comfyui/clean_reference.py HULL CROP.png refs/HULL.png

   The API takes one generation at a time; run them one after another.
2. Copy `refs/HULL.png` into `~/Developer/ComfyUI/input/HULL_ref.png` and run `ship_image_api.json`
   with that image and the prefix `HULL_img_`: image to model (v3.1), then Smart low poly at 2000
   faces (65 credits for both).
3. Convert it with the built hull's overall length (`HULLS` length x 1.28, the bowsprit included)
   and height cap (`tall` + 1.25):

   | hull     | length | height |
   |----------|--------|--------|
   | brig     | 6.9    | 6.25   |
   | corvette | 8.96   | 7.25   |
   | frigate  | 12.3   | 9.05   |
   | fluyt    | 10.5   | 7.45   |
   | galleon  | 13.6   | 9.65   |

       Blender -b -P tools/blender/tripo_to_flat.py -- MODEL.glb assets/models/ships/tripo/HULL.glb LENGTH height=H

   The converter finds the bow by itself; `flip` turns it if it guessed wrong.
4. `Godot --headless --path . --import`.

About 80 credits a ship in all. The game itself draws none of them any more (2026-12-29); the buttons, the
battle, the chart and the boards are rendered from them.

## Buildings, and the cheaper route (2026-11-20)

Credits are pay-as-you-go API credits ($0.01 each, developers.tripo3d.ai/en/pricing), not the web
studio's. The ships cost about 80 each (banana_pro 15, image to model 30, a separate Smart low poly
35). Buildings take the cheaper route, about 50 each: the redraw with banana2 (10), and image to model
with the generation's own smart low poly (`building_image_api.json`, `smart_low_poly` on, 3000
faces: 30 + 10). The fort was made so and came out well.

`make_assets.py` does every remaining asset in one run, one after another, skipping what is done
(`refs/NAME.png`, `made.json`, `assets/models/buildings/tripo/NAME.glb`):

    TRIPO_API_KEY=tsk_... ~/Developer/ComfyUI/.venv/bin/python -I tools/comfyui/make_assets.py --dry-run
    TRIPO_API_KEY=tsk_... ~/Developer/ComfyUI/.venv/bin/python -I tools/comfyui/make_assets.py [NAME ...]

The kontor, market and yard are cropped from the user's picture; the six factories from the original's
MPRODS sprites in the town's grey (`crops/factory_*.png`, from `assets/town/lots/m00.png`: frame
(pose * 3 + size) * 5 + 4), so the game can tint their walls in the builder's colour. The converter's
building mode (`building`) stands the model on the ground, scales it by width, drops Tripo's grass
plate (`base=`) and darkens it to the picture's tone (`gain=`).

## The rest of the port (2026-11-20)

`make_assets.py` made the kontor, market, yard and the other five factories in one run (380
credits, the factories capped at their mills' height, `FACTORY_HEIGHT`). The yard's redraw drew the
picture's sand square as a tan block, which the converter drops (`drop=`, everything standing on the
footprint of the large faces of that colour). The game draws none of these models itself any more: the
buttons, the boards and the chart's markers are rendered from them.

## The painted harbor (2026-11-20 to 2026-12-29, replaced)

Until 2026-12-29 the harbor of "Grafikk: ny" was one low-poly picture, the owner's own
(`refs/harbor_user.png`), with its pier ships painted out and the forts, the
yard, the storm and the wide window's wings painted over it by Tripo's banana_pro. "The harbor built in
3D" below has taken its place. The game's files of it, the tools and how each was made are in git at `4fc4dd18`
(this file, `assets/harbor/ny/`, and the storm's, the wings' and the shore's scripts here and
`harbor_scene.py` in `tools/blender/`, with their pictures in `refs/`).

The picture on the fleet and port cards was painted after it until the same day, with its forts at seven sizes
(issue #66, 705 credits); its scripts and the painter's answers are in git at `54134df8` (`map_markers/view_paint.py`,
`map_markers/paint/`, `fort_sizes.py`, `refs/fort_sizes/`).

## The models of December 24 (issue #31, 2026-12-24)

What had waited for Tripo credits, made on the Open API (its own credits, $0.01 each, not the web
studio's) through the signed-in `tripo` command line tool:

    PYTHON -I tools/comfyui/tripo_make.py image [ID ...]      # a reference picture, 15 credits; look at it first
    PYTHON -I tools/comfyui/tripo_make.py model [ID ...]      # image to model (H3.1), 30 credits
    PYTHON -I tools/comfyui/tripo_make.py sheet OUT.jpg [ID ...]

`tripo_make.json` holds what each was asked for, `tripo_made.json` the tasks and what they cost,
`refs/<ID>.png` the pictures. A model arrives as 40 MB (over a million faces), so
`tools/blender/slim_glb.py` cuts it to a few hundred KB before it takes its place. All face +x in
Blender. Where each is used:

| Model | Used for |
| --- | --- |
| `goods/slaves_figure`, `metal_heap`, `textiles_pair` | the goods icons ("The goods icons") |
| `goods/x_*` (7) | the second goods set |
| `map_markers/models/fort_1`, `2`, `4`, `5`, `house_a`..`c`, `church` | `town_models.py`: the boards' view, the kontor's fort button, the book's harbor |
| `book_ny/models/captain` | the book's first page |
| `icons/small/models/handshake` | the treaty board's cooperation symbol |
| `news_ny/models/sailor` | the small news board's films (a new one since 2026-12-29, made in Tripo Studio; its words are in `news_ny/README.md`) |

Four more, the battle's dolphin, shark, fish and kraken's head, were used until 2026-12-29 and are in git at `e04c0e6f`.

## The town's factories through the Tripo Studio MCP (2026-12-08)

The original has two kinds of factory, one per build button (the board's MICONS): a, the hall with a
tall gabled middle and two wings; b, the tower with its low wing. The town screen now draws those two
at every lot size (`Plots._add_plot`, `assets/town/ny/factory/<a|b>_<nation>[_lit].png` and
`<a|b>_burnt.png`), where it drew six shapes cut from 2D redraws.

The models come from Tripo Studio through its MCP server (the web studio's account and credits, not
the Open API's `tsk_` key), from the two redraws the user picked (`refs/factory_a2.png`,
`refs/factory_b2.png`) with their grass plate painted out (`town/tripo/input_<a|b>.png`): upload
grant, then image to model. Type a is Smart Mesh Nexus v2 (8000 triangles, textured, delit); type b is
HD v3.5 (300 k faces), as the Smart Mesh b had a hole behind its wing roof and a soft tower. Face
count does not matter here: the models are only rendered offline. Everything Tripo- and
Blender-only lives in `town/tripo/`, which has a `.gdignore` so Godot does not import it.

`tools/blender/factory_sprite.py` renders a model as the user's town picture sees its houses: an
orthographic camera 30 degrees above the ground, the sun from the right and a little behind (so right
faces are light, left ones in shade, as in the picture), its shadow on a shadow-catcher ground, and a
second render without the ground for the building's own outline. `town/make_factories.py` crops,
fits each into a 3x lot cell with its shadow, scales the roofs to the picture's tile red (the median of
its five factories, measured against `refs/town_user_clean.png`), and makes the nation tints, the lit
twins and the burnt one. The commands are in its docstring.

The walls take the original's own colours (2026-12-08; the plaster-lerped `LowpolyBuilder.factory_wall`
read pink): read from the original's lot sheet `assets/town/lots/m00.png` (MPRODS), the walls being
the pixels that change between the five nations' frames, their median per nation over both kinds
(the original's a and b differ, a's red brick and b's crimson; the user wanted a builder's two
factories to match, and the red darker, which the pooled red is). The five are lifted by one factor to
the brightness of the picture's own walls, so each keeps its hue and strength and how dark it stands
beside the others. `.shots/check_factory_colours.gd` shoots a town per colour.

## Town views built in 3D (2026-12-08, the rendered look 2026-12-28)

The original's 70 town views (MBACK: 7 sets x 10 grounds) are built in 3D and rendered offline, each at
32:9, so a wide window sees more of the same ground. Set 4 is set 0 and set 5 is set 3 with small
changes, so fifty views cover them all. `Plots.town_view` finds a town's by its number: ground `t % 10`
in `views/viewGG.jpg` for set 0's look, `views/sS/viewGG.jpg` for another set's (`SET_LOOK`). Every
ground is used by about 40 ports over the eleven maps.

The look is the owner's pick of five on 2026-12-28, "rendered": near the original's own pictures, with
worn ground, tiled roofs, dark woods, haze over the hills and a wind-drawn sky. The bright low-poly one
of 2026-12-08 is what it replaces. None of the original's pixels are in a view: it is all our own scene.

    MISSING=1 caffeinate -i sh tools/comfyui/town/render_views.sh [0 1 2 3 6]

makes every view of the given looks, in three steps:

1. `tools/blender/town_view.py` renders the ground, with a clear sky, and beside the picture how far off
   everything stands (`_far.png`) and the objects' depth for the game (`_depth.png`). 4096 x 1152 at 48
   samples takes 81 s on an M1 Pro's graphics chip and 185 s on its processor, so all fifty take about
   an hour and a quarter. Blender started with `-b` knows of no graphics chip until it is told
   (`town_surfaces.render_on_gpu`), and says nothing.
2. `town/finish_view.py` paints the sky and the air: wisps, or heaped clouds for sets 1 and 2
   (`"sky": "heaps"`), and a haze that thickens with the distance (`"air"`: how far off a thing still
   shows a third of its own colour).
3. `town/slice_view.py` cuts it into the 4:3 picture and its two wings, one render, so the joins cannot
   show, and packs the depth. The pictures are JPEG at quality 94 (the owner's choice, 2026-12-09); the
   depth stays PNG, as it must be exact.

`MISSING=1` skips a view whose render is newer than the scripts, its layout and its look, so a batch that
was stopped goes on where it was. A view's import can come out broken (`valid=false`) when Godot imports
a file still being written: delete its `.import` and import again.

**The layout and the camera.** `town/views/viewGG.json` is ground GG traced by eye on the original's 640 x
480 picture: river, ponds, bridges, roads, fields (`zones`), woods and groves, towns, cattle, fences. A
zone or grove may be `{"blob": [cx, cy, rx, ry]}`, an irregular patch round a point. Grounds 6 to 9 are
open, without water or roads, and 6 to 8 have a low hill (`mounds`). The camera is the one the original's picture implies (the ground's horizon
at y 95, from the river's width near and far and FUN_0007f920's lot sizes: height 10, pitch 14 degrees,
45 degrees high), so every point of the layout, and every one of the original's lots, lands where the
original has it. What lies left of x 0 and right of 640 is ours: no original shows it.

**The ground** is one fine mesh whose corners carry their field's colour and the way of its plough
(`build_ground`); the materials of `town_surfaces.py` put the soil, the furrows, the stubble and the
grass on it from noise, and the fields' edges wander. Roads and the river are bands of constant width
that lie in it. `COLOURS` in `town_view.py` are set 0's, near the original's own hues and a step lighter,
and a look has its own.

**The looks** (`town/looks/sS.json`), each measured against its set's ten original pictures:

- set 0 (no file): the forest band and grey mountains; its open grounds 4 to 9 are darker than 0 to 3;
- set 1: a red-roofed city of 1500 houses fills the back to the horizon (`city`), pale ground;
- set 2: the sea from the left, its shore bending away to the right (`shore`), and plantations in blocks
  of rows and palms where set 0 has woods (`trees: palms`; `palm_model` and `cane_model`, in code);
- sets 3 and 5: hills of woods and bright meadows with the original's outline (`HILL_TOPS`, the dip
  right of the middle), a village on their slope (`hill_village`), and villages of round huts
  (`town_buildings.round_hut`);
- set 6: a flat broadleaf horizon and green ground dotted with trees (`scrub`).

A set is more than set 0 in other colours: on each ground its originals have things of their own. Set 1
has no pond on ground 0 and houses where set 0 keeps cattle; sets 1, 2, 3 and 6 have a row of houses
across grounds 4 and 5; set 2 has palm groves where set 0 has woods; set 6 has a lake behind ground 0. A
look's `grounds` says so for each ground, against the shared layout: `without` (a key of the layout, or
one of its zones, groves or towns by number), `as` (a zone is another kind of ground), and more zones,
groves, towns and so on, all traced on the set's own original beside set 0's (2026-12-29).

**What stands on it.** The houses, halls, churches, towers and bridges are built in code
(`town_buildings.py`, since 2026-12-11, when the Tripo houses' roofs were wrong): pale stone or
half-timbered houses under steep red roofs in rows of tiles, a chimney each; the cities add stepped-gable
town houses, long halls with a turret and towers with copper or slate spires, with a church in a few
hundred buildings; the bridges are the original's ramped trestles. `Blender -b -P
tools/blender/town_buildings.py -- OUT.png` renders the set in a row. The spruce and the broadleaf tree
are two Tripo Studio models (HD v3.5, 2026-12-28, `town/tripo/spruce.glb`, `broadleaf.glb`), and so are
the cattle, horses, sheep, carts, haystacks, bushes and the boat (Smart Mesh, 2026-12-08). The woods are
planted by how much of the picture a tree covers at its depth (`tree_cover`), so they are as thick far off
as near (`FOREST_THICK`, `GROVE_THICK`, `ROUND_GROVE_THICK`). `tree_round`, `house_a` to `house_c`,
`church` and `bridge` in `town/tripo/` are not used any more.

**The lots.** Nothing is put on the original's lots of the towns that draw the view (`lot_towns`,
`clear_of_lots`; people and carts keep only its inner half clear, as the roads run between lots), and
nothing tall stands in front of a lot's factory as the game draws it (`hides_lot`: the factory's box
against each tree's, house's, church's and haystack's): a wood's tree that would is a clump of low bushes,
and a house is left out. So the row of houses across ground 4 is thinner than the original's, which stands
in front of eight lots and is painted over by the factories there. Where
something still does, the game leaves the factory's pixels out behind it: the depth of the objects (not
of the ground, water, hills or sky), 16-bit over 400 units, goes into the red and green bytes of
`viewGG_depth.png`, and `Plots.VIEW_DEPTH_SHADER` compares it with the factory's front.

**The factories over a view** are the two models of the section above rendered again at the view camera's
slants (11, 16, 21 and 26 degrees, one scale) and in the views' own light, a low warm sun and a blue sky
(`factory_sprite.py ... warm=1`, the command in `make_factories.py`'s docstring), then made into sprites
by `town/make_factories.py view` (`assets/town/ny/factory/view/`, `view.json`). In that light a grey wall
is not grey, so the renderer also writes the building in even daylight (`_flat.png`), from which the
walls are found. `Plots.view_factory` picks the slant nearest the camera's line to the lot, sizes the
sprite by its depth (2 world units across, by the lot's class) and stands its base middle 0.8 behind the
lot's point, through the view's own camera (`view_ground`, `view_picture`, `town_view.py`'s numbers).
They meet the original's lot sizes half way (`Plots.view_lot_rule`, `VIEW_LOT_RULE` 0.5): the original
sizes a lot by its picture y (`lot_percent`), its far lots larger than true perspective (by 25 % at y
150) and its near ones smaller (by 30 % at y 440), and a factory is drawn at the square root of that. The
low sun throws a long shadow over the lot beside, so a factory is clicked on its building only
(`Plots._view_body`, `tests/town_factory_click.gd`).

If the views' sun changes (`town_view.py`: bearing 76, 34 degrees up, energy 4.4), the factories' must
change with it.

## The harbor built in 3D (2026-12-29)

The harbor of "Grafikk: ny" after the original's own: the bay of HBACK1A to HBACK7C with the town in its
seven sizes and three weathers, and over it the seven forts in their states, the kontor, the piers, the
yard, the hulls for sale, the chosen fleet and the fleets far out, each where the classic harbor draws it,
in the town views' look. The owner chose it on 2026-12-29 from a mock, with sandy land as the original's.
None of the original's pixels are in it, and no credits went into it.

    caffeinate -i PYTHON -I tools/comfyui/harbor_ny/make_harbor.py land [stages]    # Blender: the bays and the skies
    caffeinate -i PYTHON -I tools/comfyui/harbor_ny/make_harbor.py parts [names]    # Blender: what lies over them
    PYTHON -I tools/comfyui/harbor_ny/make_harbor.py cut [views water parts forts storm]   # the game's files
    Godot --headless --path . --import

The renders are kept in `.shots/harbor_ny/`; the times are in the script. HARBOR_SAMPLES=8 gives a quick look.

- **The scene** is `tools/blender/harbor_view.py`, in code from the mission pictures' kit
  (`missions_scenes.py`, `open_sea.py`, `sail_ships.py`). Its places are the original picture's own 640 x
  480: `COAST` the waterline, `LAND` the height by column and distance, `TOWN` what each size has, traced
  on HBACK. The camera stands where the original's horizon (row 165) and its ships' sizes put it. What
  lies outside the original's picture, in a wide window, is ours.
- **The bays** (`assets/harbor/ny/x4/hback1a.jpg` to `7c.jpg`, 1536 x 1152, with `_left` and `_right`) are one
  render of 32:9 each, so the joins cannot show. A bay is rendered in fair light and in the storm's, with
  nothing where the sky is, and laid over the sky of its weather; the calm has the fair bay, as HBACK's.
- **The parts** (`assets/harbor/ny/parts/`, `src/data/harbor_ny.json`) are rendered in the bay's own light three
  times: the place without the thing, with it, and its outline. `cut` works out the least cover and the
  colour that turn the first into the second, so a part brings its shadow, its mirror image and its white
  water, and laid over its place gives the render back.
- **The storm on the parts** is one colour change (`src/data/harbor_storm.json`), fitted from the fair bays' land to
  the storm's, in `harbor_part.gdshader`.
- **In the game** a part (`HarborPart`) lies under the button that the classic look draws its picture with, which
  keeps the original's box and is not seen. It lights up under the mouse, a ship rolls at anchor and flies
  her owner's flag (the owner's wish, 2026-12-28; the original's have none), the yard's men work and a fallen
  fort burns (HYARDA and HFANIM in the original; the fires stand and flare as the films'). The water moves by `HarborWater`, a shader over the bay
  that knows the water from `water.png`, in the place of the HWATER films.
- **The chosen fleet's ships** are seen from astern, as GSHIPS' 44 x 77 are, and narrow enough to keep clear of
  each other at all ten places (`tests/harbor_ships_apart.gd`). A lost one is GSHIPS' wreck, the redrawn
  sheet's.
- The kontor's fort button (`fort1_damage.png` to `fort7_damage.png`) is cut from the same forts (`forts`).

`tests/fort_sizes.gd`, `harbor_storm.gd` and `ship_flags.gd` go through the forts' states, the weathers and the
flags.

## The goods icons through the Tripo Studio MCP (2026-12-11)

New icons for the fifteen trade goods (frames 1 to 15 of the original's `assets/ui/goods.png`, the
frames of `src/data/trade_goods.json`), for Grafikk: ny: `assets/ui/ny/x4/goods.png` (960 x 384, 96 px
frames, the frames without a new icon empty, as nothing draws them; `Style.art` draws any sheet in
`assets/ui/ny/x4/` in place of the same-named one in `assets/ui/` in Grafikk: ny) and `assets/ui/ny/goods_1x.png` (240 x 96, 24 px frames), in the original's layout (rows of
10, frame 0 empty, frames 16 and up empty). Each good is the original's own subject, colours and
three-quarter view, made as a Tripo model and rendered in the town factories' light. The slaves, the
metal and the textiles were made again on December 24, 2026 (below).

The models come from Tripo Studio through its MCP server: text to model, Smart Mesh Nexus v2
(`Nexus-v2.0-20260801`, textured, the default 5000-face quads; 9 to 11 k triangles on import), one
prompt per good, then exported as GLB (meshopt) and saved as `goods/<id>.glb`. `goods/goods.json`
keeps each good's prompt, its Studio model id and its render options; `goods/` has a `.gdignore`.
Three were made twice, as the first came out wrong (`first_try` in goods.json): textiles, a standing
figure with feet and blue trousers (the second, asked for as a flat lay, came out as empty clothes
standing, with no feet, and is seen from the front); ivory, four tusks fixed to a bar like a rake;
carpets, a scroll split down the middle. Eighteen textured generations and eighteen GLB exports in
all. Ten of the fifteen are built in code since 2026-12-28 ("The wares built in code" below). The MCP does not report credits, so the cost is an estimate: 20 to 40 credits a textured
generation, 360 to 720 in all, plus whatever the exports cost.

`tools/blender/goods_icon.py` renders one model: joined, two units across, turned by `yaw` (a Tripo
text-to-model faces the camera at yaw -90), seen by an orthographic camera `elev` degrees above the
ground and framed so its outline's larger side fills 0.9 of a 192 px picture, on a clear background.
The light is `factory_sprite.py`'s (the sun at bearing 80 degrees, from the right and a little
behind, 50 degrees high, energy 4, Standard view transform), with the sky fill doubled to 0.6
(`light` in goods.json), as that sun leaves faces turned to the camera in shade and they read murky
on the paper. So the upright goods (the shield, the clothes, the bottles) are turned with their
faces a little to the right, into the sun. `sz=0.45` flattens the ingot, which Tripo made as tall
as a wedge of cheese.

`goods/make_sheet.py` crops each master to its alpha, scales it by area (premultiplied) into an 84
px box (20 px at 1x), lifts its saturation by 1.15 towards the original's palette, and outlines and
shadows it as the original's icons are: a line of the original's 1c1810 round the outline (2.5 px
at 4x, one pixel at 1x) and the outlined shape again in its 482410 one step down and right (3 px,
one pixel). The 1x icons are sharpened a little and get a hard alpha, as the original's do. It also
writes `.shots/goods_compare.png`: each original at 4x beside the new 4x icon and the new 1x one
at 4x.

    PYTHON -I tools/comfyui/goods/make_sheet.py render          # all masters, the sheets, the comparison
    PYTHON -I tools/comfyui/goods/make_sheet.py render sugar    # one master again, then the sheets
    PYTHON -I tools/comfyui/goods/make_sheet.py                 # the sheets from the masters there are
    Blender -b -P tools/blender/goods_icon.py -- tools/comfyui/goods/metal.glb out.png yaw=-120 sz=0.45 sky=0.6

PYTHON is `~/Developer/ComfyUI/.venv/bin/python`. Rendering all fifteen takes about 30 s, one
Blender at a time.

Colour fixes after the user's review (2026-12-11), with no new models (the Tripo account was out of
credits): `goods.json` may give a good a `grade` (hue, sat, contrast, val, and warm, a gold sheen on the
bright parts) applied to its master before the sheets (`make_sheet.py` `grade`): the ham darker and
redder, the carpet brighter, as the original's. The metal bar Tripo made gold is rendered in a plain
metallic silver instead of its texture (`goods_icon.py` `paint=196,198,206 metallic=0.85 rough=0.32`),
with a little warm sheen.

**After the originals (2026-12-24, "The models of December 24", issue #31).** Three goods differed from
the original's picture and have new models: the slaves a seated figure in chains on sand
(`slaves_figure.glb`, where the shackles stood in; `slaves.glb` stays, the mission objects' prisoners
use it), the metal a heap of silver bars with gold and copper (`metal_heap.glb`), the textiles the
shirt and trousers side by side as wide as they are tall (`textiles_pair.glb`). `goods.json` names a
good's file in `glb` and keeps the old one in `until_december_24`; a `grade` with `only: [from, to]`
touches just the pixels of those hues (the slaves' sand).

**The second set.** `assets/ui/goods_x.png` (XGOODS1, the Baltic chart's own wares, `Balance.goods_set`) has its
sheet too,
`assets/ui/ny/x4/goods_x.png` (`goods.json` `goods_x`). Eight of its fifteen pictures are pixel for pixel
the first set's and take those renders (`same`); fish, beer, iron, hemp, timber, grain and the luxury
goods' diamond are models of their own (`x_*.glb`). Comparison: `.shots/goods_x_compare.png`. The diamond
is cut in Blender code since 2026-12-28 (`goods/cut_gem.py` writes `x_luxury_cut.glb`): the original's
stone, wide at the shoulder and drawn in to a blunt foot, white on the left and deep blue down its right
side, where the Tripo one was a jeweller's brilliant seen at a slant. It is seen straight on, and a ware's
`box` is its own share of the 84 px box, as the original draws this one smaller. The spices, the same in
both sets, are built in code too (`goods/spice_mill.py` writes `spices_mill.glb`): the original's pepper
mill with its steel crank before a heap of ground spice, where there were a sack and a jar.

### The wares built in code (2026-12-28)

Sixteen goods and most of the mission objects and armory icons. First came ten goods (fine cloth, coffee, tobacco,
sugar, silver and gold, food, weapons, ivory, carpets, hides) and eight mission objects (food, weapons, crown,
document, statue, woman, pirate, ambassador), which were the right subject but not the original's picture of it: the
ham lay where a leg stands with its bone up, the swords crossed behind the shield, the carpet was half rolled. They
are made in `icons/wares/` now, after the original's own pixels, as the command icons' "Straight on" ones are:

- `build_wares.py` has the subjects, with `build_front.py`'s pieces. `pillow` rounds up a body in small facets from
  its outline in frame pixels (the ham, the loaf, the egg, the hide, the helmet, the sugar), `lying` turns one between two
  frame pixels (the leg, the pipe's bowl, the bottle, the letter), `blade` is a sword between two. The cloths and
  the bars stand in space.
- `wares.json` lists them with their views, parts and layers, and `render.py` gives them to the command icons'
  `icon_render.py`.
- `masters.py` renders them, and `master(id)` gives the two sheet makers one picture with the original's dark
  lines between its layers already drawn, as wide as the sheets' own line will be. `goods/goods.json` and
  `icons/things/things.json` name it as `ware` and keep the model from before in `until_december_28`.
- The heads are the Tripo models still, seen as close as the original's. `bust` makes the ambassador's head larger
  on narrower shoulders, and the statue is he in marble, its shoulders curved in over a short foot. The pirate's
  hat has lost its gold edge, which the original's has not.
- The document (GSGOODS 6 and 15) and the mission letter (PCOMMS 19) are one picture in the original, so
  `icons/commands/icons.json` takes the same master, `wares:letter`. It falls to the right as the original's does.

The seventh round of the same day took the rest of both sheets and the armory's:

- Cotton (`cotton`, round lumps close together with thin cords), textiles (`garments`), spirits (`bottle`, a round
  flask before two green bottles), fish, beer and powder (`cask`), the closed chest and the open one (`chest`, its
  `lid` in degrees), the fur coat (`furcoat`), the citizens (`townsmen`) and the soldiers (`soldiers`) are built.
- The slave is `slaves_figure.glb` still, the man alone (`captive` takes the sand and the ball off him by the
  texture's colours), turned as the original's, on a built heap of sand with a built ball.
- The taxes' chest (`taxes` in `icons/things/icon_render.py`) is `chest` too.

Kept: the grain, whose original can be read more than one way, and, the owner's choice, the shot piles and the cannons
(GICONS 2 to 5 and 11, HCOMMS 4). The cannon was built in code too, blue-grey on pale wheels as the original's pixels
are, and the owner found the model (`cannon.glb`) better.

    PYTHON -I tools/comfyui/icons/wares/masters.py [ID ...]     # the masters (all 30, about a minute), then the two sheet makers

## The armory and object icons (2026-12-11)

New icons for the armory and stores (GICONS, `assets/ui/gicons.png`, `Style.armory_icon`) and the
mission objects (GSGOODS, `assets/ui/objects.png`, `Style.object_icon`), for Grafikk: ny, made the way
the goods were: `assets/ui/ny/x4/gicons.png` (1152 x 96), `assets/ui/ny/x4/supplies.png` (the same
file: `assets/ui/supplies.png` is GICONS again, pixel for pixel) and `assets/ui/ny/x4/objects.png`
(1632 x 192, plain on the top row and lit on the second), in the original's layout at four times its
size. Every frame has a new icon; GSGOODS frame 0 stays empty, as the original's is. `Style.art` draws
them in the originals' place, so nothing in `src/` changed.

The frames are what the code reads them as, which is not always what they look like at 24 px. GICONS
0 is the crew (three sailors in striped shirts and white caps; `Market.KONTOR_ARMORY_FRAMES`,
`Harbor.HOLD_ICONS`), 1 provisions (an apple and a cheese), 2 to 5 the cannon of gun type 1 to 4 with
its one to four red dots, 6 to 9 the shot pile of each type (the balls larger, the pile the same
size), 10 a barrel, 11 the fleet's cannons (several on their carriages). GSGOODS has the objects by
their code (`Missions.OBJECT_FRAMES`, SOBJNAME): 1 chest, 2 food, 3 weapons, 4 fur coats, 5 crown,
6 document, 7 statue, 8 woman, 9 pirate, 10 ambassador, 11 citizens, 12 soldiers, 13 prisoners (two men
in striped clothes, each with an iron ball), 14 taxes (a chest and gold on a sealed parchment), 15 the escort's scroll (the same picture as 6 in the original, so the
same icon here) and 16 the treasure (Schatz).

The models come from Tripo Studio through its MCP server as the goods did: text to model, Smart Mesh
Nexus v2 (`Nexus-v2.0-20260801`, textured, the default 5000-face quads), one prompt per subject,
exported as GLB and saved in `icons/things/` (which has a `.gdignore`). `icons/things/things.json`
keeps each prompt, Studio model id and render option. Seventeen generations, none redone, and
seventeen GLB exports; the MCP reports no credits, so the cost is an estimate: 20 to 40 credits a
textured generation, 340 to 680 in all, plus the exports. Most of the pictures are the wares' since
2026-12-28 ("The wares built in code" above); of the models the crew, the apple and cheese, the cannon, the prisoners and
the tax sack are still drawn. Three cost nothing: the statue is
the ambassador's model in pale marble; the fleet's cannons are the cannon three times
in a row; the shot piles and the calibre dots are built in Blender code (triangular piles of iron
balls, which stand as steep as the original's heaps; one red ball).

`icons/things/icon_render.py` is a copy of `tools/blender/goods_icon.py` (the same camera, fit and
factory light, sky 0.6) with what these need besides: `shot:N` and `ball` built in place of a model,
`dup=N dupx= dupy=` for copies in a row, `marble=1` for one pale polished stone material, and
`plinth=F` for the round foot.

`icons/things/make_sheets.py` is the goods' `make_sheet.py` at 4x for these two albums: the 84 px box,
saturation 1.15, a 2.5 px line in their 0c0c0c (the goods' is 1c1810) and the outlined shape again in
482410 3 px down and right. The busts stand on the frame's foot, as the original's portraits do. The cannons are fitted at 0.86 to 1.0 of the box at the bottom
left, growing with the gun type as the original's do, under red balls at the original's dot centres.

The lit row: the original's lit frames have the same outline, with every colour one step up its
palette ramp. Measured over the sixteen frames that is a brightness lift V' = 1 - (1 - V)^1.85 (68 to
113, 113 to 165, 141 to 206 of 255), the saturation times 0.93 and the hue kept; the dark line stays
dark and the brown shadow turns from 482410 to 794418. The new lit row does the same to the render
and shadow, and adds the overhaul's lit mark, the factories' thin warm line (ffdc80, 1.5 px at 4x),
along the object's edge inside the dark line, so the outline keeps its shape. It also writes
`.shots/icons_things_compare.png`: each original frame at 4x beside the new one, plain and lit.

    PYTHON -I tools/comfyui/icons/things/make_sheets.py render          # all masters, the sheets, the comparison
    PYTHON -I tools/comfyui/icons/things/make_sheets.py render chest    # one master again, then the sheets
    PYTHON -I tools/comfyui/icons/things/make_sheets.py                 # the sheets from the masters there are
    Blender -b -P tools/comfyui/icons/things/icon_render.py -- shot:4 out.png yaw=20 elev=25 sky=0.6

**After the originals (2026-12-28, the owner: "need to be more like the original").** The prisoners were
the goods' shackles and the taxes a sealed sack. Now the prisoners are the original's two men in stripes
(`prisoners.glb`, one more Studio generation and export), made a third broader and each given a ball at his
outer foot by `icon_render.py`'s `prisoners`, and the taxes its chest, gold and parchment with the white
ribbon and red seal (`taxes`, from `chest.glb` and the command icons' builders). Both face the player.
`taxsack` stays for the treaty board's icon and the trade table's purse. The fur coats and the citizens
got new models the same day, after the original's: a hooded coat, its arms out, open on a dark lining, with
a red cape (`furcoat_hooded.glb`), and two townsmen facing the player, one in grey with green breeches and
one in a tan coat with a broad hat (`citizens_front.glb`); two more generations and exports. The ones before
are `furcoat.glb` and `citizens.glb`. Later that day both, the powder, the two chests and the soldiers
were built in code instead ("The wares built in code" above). The ship's cannons (GICONS 11) were three far apart, small
and thin; they are three close behind each other now, stouter than the model (`sy`, `sz`) and as large in the frame as
the original's.

Rendering all 26 masters takes about 45 s, one Blender at a time. `.shots/check_icons_things.gd` opens
the kontor in Grafikk: ny and draws every frame of both sheets over it through `Style`
(`.shots/icons-things-kontor.png`).

## The command and control icons (2026-12-11)

New command buttons, controls and the ship's wheel for Grafikk: ny, made the way the goods were, in
the originals' layouts at four times their size in `assets/ui/ny/x4/`: `pcomms.png` and
`pcomms_lit.png` (PCOMMS, the chart bar's and boards' buttons, `Style.pcomms_icon`), `gcomms.png` and
`gcomms_lit.png` (GCOMMS chunks 0 and 1, the port's buttons, `Style.gcomms_icon`), `gcomms_side.png`
and `gcomms_side_lit.png` (the side arrows, chunks 3 and 4), `controls.png` (`Style.control_icon`),
`arrows.png` (chunks 5 and 6, lit up, lit down, plain up, plain down), `bullets.png` (the start menu's
and kontor's anchors, the plain row over the lit one), `controls_lit.png` (since 2026-12-27, the help's
symbols under the mouse), `wheel.png` (GANIM's ten turns,
`Style.wheel_icon`) and `wheel_ring.png` (GANIM chunks 4 and 5, the 71 frames of the ring,
`Style.wheel_ring`). Every frame the original fills has a new icon; the empty frames stay empty.
`Style.art` draws them in the originals' place (every user goes through it, `start_menu.gd`'s `_tex`
and `harbor.gd`'s `_small_arrow` too), so nothing in `src/` changed.

The frames are what the code and the notes read them as, which is not always what they look like at
24 px. PCOMMS: 0 the main menu (a computer, an arrow to the left on its screen), 1 the treaties (an
old parchment with VP on it, rolled in at the left, its lower right corner turned over), 2 to 4 the statistics (bars, lines, a pie under crossed swords), 5 the
options (a parchment list with red and green marks), 6 and 12 Hafentafel (the globe, the harbor gate, each
with the red i), 7 an hourglass, 8 Angriff (a sword), 9 Ausguck (a telescope between red arrows
forward and back; it is no sword), 10 Ankern (an anchor), 11 and 20 a sextant, 13 the harbor gate behind a
chain, 14 the gate with coins, 15 a floppy disk, 16 InHafen (the gate, a green arrow into it), 17 a red
X, 18 a red i, 19 the mission letter (a scroll with a red seal), 21 the sextant with a red plus.
GCOMMS: 0 to 3 the shares (three sailors, an apple and a cheese, a pile of shot, the computer, each
inside two red arrows coming down either side), 4 Flottentransfer (a galleon, a red arrow), 5 the
harbor gate with a red arrow, 6 the green tick, 7 the red X, 8, 9 and 12 to 17 the wooden arrows (15 is
|<), 10 the red i, 11 the delete sign (an anchor crossed out), 18 a computer player (the computer
under a tricorne), 19 a human player (the captain), 20 nobody (the hat), 21 one thick upright board.
Frames 8, 9, 12 and 13 hold stray white pixels round their arrows in the original; the new ones are
clean. The controls are |<, .<, the magnifier, double and single arrows, the double door,
the magnifier with an arrow, left and right.

The harbor gate is the sign of a port in PCOMMS 12, 13, 14 and 16 and GCOMMS 5: two round towers of grey
stone with pale pointed roofs, a wooden gate under a small pale roof between them, all standing in water.

Seven subjects come from Tripo Studio through its MCP server as the goods did: text to model, Smart Mesh
Nexus v2 (`Nexus-v2.0-20260801`, textured, the default 5000-face quads), exported as GLB and saved in
`icons/commands/models/` (`icons/commands/` has a `.gdignore`): the globe, the sextant and the kontor
(neither used by these icons since 2026-12-28), the captain, the tricorne, the sailor (GCOMMS 0 until
2026-12-28) and the scroll. `icons/commands/icons.json` keeps each prompt
and Studio model id. None was redone. Seven textured generations and seven exports; the MCP reports no
credits, so the cost is an estimate: 20 to 40 credits a generation, 140 to 280 in all, plus the exports.
The captain's texture has purple patches where his face is; a part's `recolor` moves that hue to skin at
render time.

Everything else is built in Blender code, `icons/commands/build.py`: the symbols (the i with its ball,
the straight arrow, the leaves of the door), the simple things and the
wheel, and in
`build_front.py` the ones that stand straight on (below). The wheel is built
in the original's pixels, its rim on the ring's radius (12.9 of the 27 to the handles' tips), and
rendered from above at GANIM's ten angles, frame k turned 6k degrees clockwise (measured on the
original: the handles' six-fold phase steps 6 degrees a frame, frame 0 upright), in one fixed frame.
It was built again on 2026-12-28 after a pixel by pixel look at GANIM (the owner: "this has to be redone
as well, compare to original"): dark wood with a brass band let into the rim, spokes that widen into the
rim and leave rounded windows, a brass dome and slender dark handles. The first was one pale wood
throughout, with a second ring inside the rim and thicker handles.

`icons/commands/icon_render.py` renders an icon of `icons.json` from its parts (a model, or a builder
of `build.py` with its args), each turned upright, scaled, turned and placed, in the goods' camera and
factory light (sky 0.6).

`icons/commands/make_sheets.py` fits each icon into the box the original frame's picture fills (its
alpha's bounds, leaving out parts with none of the dark outline), so every icon stands where the
original's stood and as large; the arrows are stretched to the box. Then the goods' treatment: a 2.5 px
line in these albums' 0c0c0c and the outlined shape again in 482410 3 px down and right. The lit
frames: the originals' lit twins have every colour a step or two up its ramp, and on the wooden
arrows the browns go to gold (99653c to d2b269, 79441c to 99653c); the new ones take the value 1.35
times, softly capped, the saturation 0.95 times and the browns' hue 45 % of the way to gold, the
shadow in 613c1c (the original's lit shadow), and the overhaul's lit mark inside the dark line, the
thin warm line of the factories and `icons/things` (ffdc80, 1.5 px). The wheel gets the dark line,
thinner (1.8 px, as its own wood is dark), without the shadow (its handles reach the frame's edge; the original's has neither, on the classic
bar's dark wood, but the overhaul's banner is parchment). The ring is drawn in code: a faceted tube on
the wheel's rim, its dark edge (5a4628, 7a6640 lit) and its light from the upper right, frame f filled
f / 70 of the way round clockwise from the top (the original's frames, measured, fill f × 360 / 70
degrees), its colour by the angle as the original's frame 70 has it, yellow to 135, orange to 250,
then dark red and red, the steps smoothed; in the lit row the orange goes yellow, as the original's
does. It also writes `.shots/icons_commands_compare.png`: each sheet, the original at 4x over the new
one, the ring every tenth frame over the wheel.

**Straight on, as the original's (2026-12-28).** The owner went through a table of every icon beside its
original: closer to the original, not tilted where the original is not, the subject and not its arrows in
the focus, and a thinner tick and X. The computer, the treaties' sheet, the options' scroll, the sextant,
the diskette, the harbor gate, the shares, the ship of GCOMMS 4, the tick and the X are built again in
`build_front.py`, each in the original's own pixels read off its 24 x 24 frame. The flat ones are seen from
straight above, lit from the upper left; the ones that stand are seen from the front, 5 to 15 degrees up,
with no yaw. A colour read off the original goes through `P`, which takes it down by what the light adds.

A part's `layer` keeps the original's dark lines inside an icon. `icon_render.py` renders each layer once
more by itself (`<id>_L0.png`, `_L1.png`), and `make_sheets.py` lays them over the first with a line of
their own, so the arrow, the chain or the coins stand off the gate behind them as they do in the original.

The shares of GCOMMS 0 to 2 are the stores' own pictures with the arrows over them, as the original draws
the same ones in both places: the crew (`icons/things/crew.glb`, GICONS 0), the apple and cheese
(`apple_cheese.glb`, GICONS 1) and the heap of five layers (GICONS 7), each turned and seen as there. The
owner saw that the cheese did not match the stores' and chose the other two of A and B.

The same day's third round went outside these sheets, by the same rule: the three buttons of the fort
(HCOMMS 1 to 3) in the original's pixels, the ships of the kontor, the transfer, the
AUSWERTUNG and the yard list from the side ("The kontor and transfer" below), the fort and the ship of the
battle's menu, the fleets on the chart and the ship's cannons. The owner kept the wreck as it was, a raft
of planks with two rags of sail, over one with the original's pieces, and saw that the fleets came stern
first where the original's come bow first.

And the fourth: the captain and the tricorne look straight at us (GCOMMS 19 and 20). `captain.glb` stands
turned with one shoulder forward, so he is turned back and cut down to head and shoulders by a part's `keep` (a box in
the icon's units, null where nothing is cut), given his long hair on both sides (`long_hair`) and
the tricorne's own model, as the original draws the same hat in both frames. The book's exit (controls 7) is two
leaves of planks (`door_leaf`), a layer each, so the gap between them keeps its dark line. With them went the
ships of the fleet card, the speed page's rose, the first lot outline and the port card's yard
("The ships without a line", "The book", "The small icons and pointers" and "The boards' drawings" below).

And the fifth: the wooden arrows (`wood_arrow`, `wood_skip`, `wood_step`, `wood_double`) have no grain but the
original's cut edges. `bevelled` gives each edge its brown by how far it turns from the light at the upper
left, with a gleam along the brightest; the bar of |<, the block of .< and the two arrows of a pair stand
clear of each other; the plank button is one block (`wood_board`). The anchor (`stout_anchor`) stands upright with its near
palm broad at the left, in PCOMMS 10, GCOMMS 11, the menu's bullet and the battle's menu alike. One sees through
the magnifiers' glass, whose gleams are a master of their own (`gleams` in `icons.json`) laid on without a line.
With them went the battle's corners, shield and sabres, the treaties, the demolish button and the pointers, the harbors
and the wind rose on the chart, the kontor on the port card, the book's lit slider and two flags.

    PYTHON -I tools/comfyui/icons/commands/make_sheets.py render            # all masters, the sheets, the comparison
    PYTHON -I tools/comfyui/icons/commands/make_sheets.py render floppy     # one master again, then the sheets
    PYTHON -I tools/comfyui/icons/commands/make_sheets.py                   # the sheets from the masters there are
    Blender -b -P tools/comfyui/icons/commands/icon_render.py -- tools/comfyui/icons/commands/icons.json OUTDIR wheel

And the sixth: the lines of the statistics run along the original's own points over thin axes (`line_graph`), with
a thinner line round them (`line` in `icons.json`; the original's have none) and no warm one when they are lit. The pie (`pie_front`)
is seen from the front, its red slice drawn out towards us and the two bare swords crossing over it. The telescope
(`lookout`) goes from corner to corner, its two arrows small. The mission letter is the missions' document
("The wares built in code" above).

And the seventh: the bars of the statistics (`bar_front`), the hourglass (`brass_hourglass`) and the sword
(`long_sword`) in the original's pixels. The pointers and the battle's menu show the same hourglass and sword, as the
original does, and that menu has its white flag (`furled_flag`) and its sextant with a sword (`sextant_and_sword`)
from here too. The AUSWERTUNG's whirlpool is in "The battle's boards" below.

**Icons painted into boards.** Some boards hold these icons as part of the picture (`icons` in `ui/dialogs_ny.json`
and `battle/boards/boards_ny.json`), so they keep the old ones until they are built again. After a change of the arrows,
the controls, the wheel or the armory's icons:

    PYTHON -I tools/comfyui/ui/dialogs_ny.py arsenal fleet_hold fleet_hold_own fort_board menu_board help_bar
    PYTHON -I tools/comfyui/battle/boards/boards_ny.py hold fort_hold
    PYTHON -I tools/comfyui/menu_ny/menu_sheets.py arrows

Rendering all the masters takes about 40 s in one Blender run. `.shots/check_icons_commands.gd` shoots
the start menu, the chart's bar with a fleet card open, the ring two thirds round plain and lit, and
the harbor, in Grafikk: ny (`.shots/icons_commands_*.png`).

## The plank and the dialogs (2026-12-30)

The planks, the banner and every dialog and board in Grafikk: ny, made anew for issue #18 in the look of the harbor and
the town views and closer to the original's: a yellow parchment with ripples, burnt and frayed edges, rolls with a hard
light on them and dark, sawn oak with a frayed end. No model and no credits. (The boards of 2026-12-11 were cut from
three low-poly planks and a faceted sheet that Blender rendered, `board_kit.py`, and the banner was the owner's own of
2026-12-08; all in git at `76c4da46`.) Two tools in `tools/comfyui/ui/`:

- `vellum.py`: what every board is made of, each a height field with a light on it from the upper left (`lit()`):
  - `sheet(lie)`, the parchment, in three kinds: its ripples up and down between rolls at the left and right, "across"
    between rolls at the top and foot, "calm" for a paper without rolls. Every paper is cut from it at a place of its own,
    so a card meets the board beneath it unbroken;
  - `cut()`, `torn()` and `wear()`, the edge: frayed, burnt brown and black, with deep notches here and there;
  - `roll()`, the sheet wound up, with its outer edge as a line along it and its ends hollow, 21 units wide as the
    original's; `rolled_on()` is the dark its bend leaves on the paper beside it;
  - `plank()` and `grain()`, a board sawn along a trunk: long arches of growth rings, dark pores, chipped ends, its colours
    measured on the original's.

  Run by itself it writes what the game's code draws: `assets/ui/ny/plank.png` (`Style.plank(size, seams, board)`, a
  nine-slice of any length and height out of three boards), `plank_seam.png` (laid where the original splits a plank between
  its buttons), `banner.png` (`Style.banner`, a nine-slice too: the rolls and the torn edges keep their size) and
  `banner_shadow.png`, drawn behind it.

- `dialogs_ny.py` draws every board of `dialogs_ny.json` in its original's size and layout at four times the pixels into
  `assets/<folder>/ny/x4/<name>.png`, which `Style.art` draws in the original's place. A board is its scroll, recessed
  frames where a film or picture goes, a plank of its own at each original plank's place (no two alike), what the original
  presses into its paper ("The boards' drawings" below), the redrawn icons where the original paints them into the board
  and the green gauges in its four greens. The kontor, the transfer and the book are half-scale JPEGs. The specs' words are
  explained in the file's own `_about`.

      PYTHON -I tools/comfyui/ui/dialogs_ny.py [name ...]     # all of them take about 3.5 min; "code" is the banner and the planks

`.shots/check_dialogs_ny.gd` shoots each board in both looks into `.shots/dialogs_ny/`, and
`.shots/dialogs_ny_sheet.py` puts them side by side in `.shots/dialogs_ny/sheet.png`.

## The battle's boards (2026-12-11)

The pre-battle screen, the box after a battle, the defender's choice, the AUSWERTUNG and the
battle's controls, drawn again for Grafikk: ny into `assets/battle/ny/x4/` (same name, same frames,
order and rows, four times the pixels; the full-screen pictures as half-scale JPEGs), which
`Style.art` draws in the originals' place, so every text, button, frame and click area stays. No new Tripo model (no credits): the hulls are the
harbor's `assets/models/ships/tripo/`, the fort the harbor's Tripo fort, the town the town views'
buildings (`tools/blender/town_buildings.py`), the rest built in Blender code. The tools are in
`tools/comfyui/battle/boards/`:

- `boards_ny.py` (OpenCV, with `dialogs_ny.py`'s pieces), from
  `boards_ny.json`: `intro.jpg` (BINTRO: a wood ground, a torn scroll, the recessed frame the chart
  goes in, the original's faded ships as shading on the paper), `panel.png` (BPANELX chunk 1, a
  scroll rolled at top and bottom with its plank, casting the aged parchment's shadow on the intro's
  paper so it reads as a sheet laid on the sheet, as the original's dark torn edges make it; its torn
  sides are the fleet card's from 150 down, so the holds meet them), `fort_hold.png` (the fort
  board, GSECT frame 2, its fort the original's drawing), `hold.png` (GSECT frame 1, the same picture
  as the chart's `fleet_hold.png`; no screen draws this copy), `event_board.png` (the box, as the
  news board), `defend_board.png` (the defender's choice, as the treaty offer), `results.jpg` (the
  AUSWERTUNG's two pages under the banner, with the original's faded ships) and its fort patches
  `results_fort_left.jpg` and `_right.jpg`, cut from the new pages with the original patch's darkness
  multiplied in. About 15 s.

      PYTHON -I tools/comfyui/battle/boards/boards_ny.py [name ...]

- `battle_render.py` (Blender): the masters of the symbols and controls (`icons.json`) into
  `render/`, through the command icons' renderer and builders (`tools/comfyui/icons/commands/`, whose
  anchor, sextants, sword, i, tick (in red), X and wooden arrows BMENUX shares, and whose
  `sextant_and_sword`, `corner_marks` and `quartered_shield` are BMENUX 12, 0 and 2) with the battle's own subjects
  added from `build_battle.py`: the grapple and the ram (both in the
  original's pixels since 2026-12-28), the fort (`castle`, BMENUX 13: four towers round a yard, seen on its
  corner from 40 degrees up as the original's) and the ship (14, the one of the port's button, GCOMMS 4),
  the white flag (`furled_flag` of the command icons since 2026-12-28), the wind rose (its nine frames), the
  computer switch, the truce flags, the speed bar's 22 steps, the boarding sabres (a slim blade, a dark guard, a
  brown grip and a grey bow on the inner side), the selection frame and the chart's ring. `ship_model` is the
  plain Tripo hull the book's and the boards' drawings use; the AUSWERTUNG's own ships are "The small ships" below.

      Blender -b -P tools/comfyui/battle/boards/battle_render.py -- tools/comfyui/battle/boards/render [ID ...]

- `events_scenes.py` (Blender) and `events_view.py`: the box's eleven pictures (BEREIGX), rendered since
  2026-12-29 (below, "The box's pictures"). `events_render.py` is the low-poly scene kit they were first
  built with; the book, the papers and the boards' drawings still use it.

- `battle_sheets.py` (OpenCV; `render` first renders the masters) lays the masters into `menu.png`
  (BMENUX, the plain row over the lit, outlined and lit as the command icons are),
  `rose.png`, `cpu.png`, `truce.png`, `speed.png`, `swords.png`, `frame.png` and `mark.png` (each
  frame rendered on its own pixels, so an animation keeps its scale and centre, with a see-through
  shadow where the original casts one) and `events.jpg`, and writes
  `.shots/battle_ny/boards/icons_compare.png` (each sheet, the original at 4x over the new one).
  From the masters on disk it rebuilds the sheets exactly.

      PYTHON -I tools/comfyui/battle/boards/battle_sheets.py [render [ID ...]]

The panel by the wind rose was built again on 2026-12-28 (the owner: "you don't see that the icons are
flags like in the original"), each piece against BBIBX at four times its size
(`.shots/battle_ny/boards/icons_compare.png`):

- the truce flags fly from a pale staff that runs from the frame's side up to its top, brown when down
  and white when raised, waved in folds, the enemy's mirrored (chunk 3's frames 2 and 3; both sides had
  the same picture before, a brown stub on a brown stick);
- the frames and the speed bar's rim are thin tubes of polished copper with light along them and the
  original's small stars (`glint`, the sheets' `glints`), where they were bands of matt wood;
- the computer stands free inside its frame, and the speed bar is open beyond its fill, whose greens are
  the original's own;
- the rose has a thin ring banded in maroon and gold, blades lit on one side and dark on the other, and
  an open boss.

These sheets take a thinner dark line (`line`, 1.5 px for 2.5), which leaves the thin tubes their width.

The pre-battle board and the battle's ship board (BMENUX "i") draw the chart's own-fleet hold
(`assets/map/fleet_hold_own.png`, in `dialogs_ny.json`): it carries the original's task arrows and
column arrows again (the fleet card draws its buttons over the same places), and the paper of all the
holds now lies inside the scrolls' torn edges, so nothing sticks out where a board lies on the sea or
the chart.

`.shots/check_battle_ny.gd [-- ny]` shoots every screen in one look (the pre-battle screen of a fleet
and of a port, the field with the symbols, the ship board, the box, the AUSWERTUNG of a fleet and of
a port, the defender's choice) into `.shots/battle_ny/boards/`; `.shots/battle_ny_sheet.py` puts them
side by side with the corner panel, the symbols and the box's eleven pictures in
`.shots/battle_ny/boards/sheet.png`.

### The route's dot (2026-12-29)

`route_dot.png` (BBIBX chunk 10, 5 x 5), the dots of a chosen ship's route with "Kurs i slag: prikker" on the
Innstillinger board: a round bead in the original's blue, 20 x 20, by `tools/comfyui/battle/boards/route_dot.py`.

### The box's pictures (2026-12-29)

BEREIGX's eleven pictures are nine, as 4 and 10 and 7 and 9 are the same. Laid over every frame of the news films and
every picture of the mission letter, six of the nine turn out to be scenes from those, taken down to the battle's
colours: 0 is ESCRA09's first frame, 1 ESCRA07's frame 31, 6 ESCRA10's 61, 7 ESCRA02's 29, 4 the letter's picture 2 and
5 its picture 5 (0.93 to 0.999 alike). So ny shows its own scenes of 1, 4, 6 and 7 there, rendered at the same frame and
graded to the box's colours (`PICTURES` in `events_view.py`).
The others are built in `events_scenes.py`, with the ship page's kit (`films_ny/ship_kit.py`), so that every
mast, yard, sail, cask and hill stands where the original's is seen:

- 0, the fleet has won: the film's two ships that come on, in golden light, but the great one on the right with her black
  foresails before the sunlit mainsail, as the original's stands at that frame (`marked`: the stripe of sun, the shade);
- 2, a draw: the leaden sea from high up, its colours row by row (`toned`), a grey ship on the left, one with four amber
  jibs on the right, and between them the two mastheads of one that has gone down;
- 3, both give up: three ships in the smoke by night, their sails lit from below by the fires on deck, with holes
  where the original's have theirs (`shot`); the smoke is soft cards in banks (`fog`);
- 8, the fort's booty: the ship under her pile of sails over our rail, the gun, the casks with their hoops of withy,
  the bitts, the folded cloth, the boards, a chest with a gun's barrel on it, three stays before us, the hulk on the left;
- 5 is the letter's own scene under the plain blue evening that the box has in place of clouds.

      PYTHON -I tools/comfyui/battle/boards/events_view.py render [N ...]   # ten minutes for all
      PYTHON -I tools/comfyui/battle/boards/events_view.py compare OUT.jpg
      PYTHON -I tools/comfyui/battle/boards/battle_sheets.py                # lays them into events.jpg

They were low-poly at first, then painted by Tripo's `banana_pro` from 2026-12-27 on, as the mission letter's eleven with people and fire
were; the scripts and the paintings of both are in git at `0dc74b94`.

### The papers' drawings, painted (issue #93, 2026-12-27)

The faded drawings washed into the papers were painted where the scene built in code was poorest:
the book's captain, galleon, fleet and fort, the battle paper's ships, the hall of fame's cabin and the
pirate behind the credits. Seven pictures, 105 credits, in `tools/comfyui/papers_ny/`. The book's fleet and fort
are rendered since 2026-12-29 ("The book" below) and the pirate since 2026-12-30 ("The start menu" below), and
their paintings are gone (in git at 98b74d91 and b98c77ec).

Tripo's `banana_pro` paints through the signed-in `tripo` command line tool, 15 credits a picture
(`tools/comfyui/scene_paint.py`: the call and the style's words). It is shown a rough scene of our own with everything
where the original has it; the original itself is never sent. An answer already in `paint/` is skipped, so a run
costs nothing twice; move a file away to have it anew.

    Blender -b -P tools/comfyui/papers_ny/papers_sent.py -- [NAME ...]
    PYTHON -I tools/comfyui/papers_ny/papers_paint.py paint NAME ...

- `papers_sent.py` renders the rough scenes, each thing at its place in the original's own pixels (a book
  page, or the 640 x 480 screen).
- The answers are in `paint/`. Each is laid in by the tool that makes its paper: `book_ny/make_book.py`,
  `boards_art/make_art.py` (`battle()`) and `menu_ny/drawings.py wash cabin`.
- A painting's bare paper is nearly one light. Matched to the original's quantile by quantile its grain came
  out as spots, so the book's match is smoothed (`SMOOTH`); the battle's and the cabin's are drawn together
  between two depths (`toned`), as the harbour's is.

What the words taught, here and with the box's and the mission letter's pictures that were painted first:

- Say that the picture shown is "only a rough block model" and that everything is modelled anew. "As
  in the picture" keeps its blocks, cones and mannequins.
- One large figure comes out well from a block figure; several small ones stay dolls. For those, leave
  the block figures out, say in words where each stands, and show a picture already painted as the
  pattern of how people are made.
- A painted picture sent back with "keep it exactly" comes back the same to within a few levels, so one
  background can serve several pictures.
- "Richly modelled" gives photographic wood and rope. Where that happens, ask for the picture's "own
  look: a simple low-poly 3D render, a few large flat facets", and name what it must not have.
- Leave cone flames out of what is shown if you can; the painter tends to keep them, whatever the words say.
- Name the light. The painter lights everything evenly, silhouettes too.
- Prompt and style together may be 1800 characters; a longer one is refused and costs nothing.
- A rough scene that already looks finished, tidy bricks and square beams, comes back with them. Two
  answers to scenes seen by one camera lie exactly on each other, so the best of each can be joined.

## The battle's seas (2026-12-11, rendered anew 2026-12-29)

The 40 battle backgrounds (`assets/battle/back/bbackNN.png`) rendered in the look of the harbor and the town views after
the originals: rock, trees, quays, halls, piers and the shelves under the water, each at the original's place and in its
colours, so every coast, island and rock stays where the battle's own hex grid (`assets/battle/levels.json`) has it; no
Tripo model. Each is `assets/battle/back/ny/x4/bbackNN.jpg` (2048 x 1536), which `Style.art` draws in the original's place
at its size, and the game moves a wind sea with the original's white glints over its water (`SeaWater`). They took the
place of the low-poly seas of 2026-12-11 (in git at `83d0f657`). `bback41.png` (the developers' hex grid, no level uses
it) is not redrawn. The tools, the reading, the checks and the per-picture tuning are in
`tools/comfyui/battle/seas/README.md`; the comparison sheets (original | new) are `.shots/battle_ny/seas/sheet_*.jpg`,
the grid overlays `grid_NN.jpg`, and `.shots/check_sea_water.gd` takes shots and films in the game.

## The battle's ships and effects (2026-12-29)

The battle's sprite sheets, rendered in the look of the harbor and the battle's seas and after the originals' own frames, each
in `assets/battle/ny/x4/` under the original's name and in its frame grid, which `Style.art` draws in the original's place at
its size: the five hulls at 24 headings in the nations' five sail colours (`ships_0`..`4`), the sinking films and the wrecks
(`sink_0`..`3`, `wreck_0`..`2`), the fort in eight sizes and six stages of damage (`fort`), the shots, the smoke and the white
flag, and the sea life (`fun_0`..`10`). Camera, light, hulls, masts, walls, breaches and paths were measured on the originals;
everything is built in code, with no Tripo model. They took the place of the low-poly sheets of 2026-12-11 and their models
(in git at `e04c0e6f`). The tools, what was measured and the commands are in `tools/comfyui/battle/ships/README.md`; the
comparison sheets (original | new) are `.shots/battle_ny/ships/<name>.png` and the in-game shots `game-*-ny.png` there
(`.shots/check_battle_ships_ny.gd`).

## The chart's markers (2026-12-11)

What the chart draws on its map and the picture on the fleet and port boards, redrawn for Grafikk: ny
as low-poly renders in the originals' grids at four times their pixels in `assets/map/ny/x4/`, which
`Style.art` draws in the originals' place; the tools are `tools/comfyui/map_markers/` (its README
has the commands).

- **On the chart** (`Chart`): PICONS chunk 0, `picons.png` and the lit `picons_selected.png`: the six
  fleets as a ship that comes straight at us, two broad sails in the nation's colour (red, blue, yellow,
  green, the pirates' black, white) over her bow, whose stem and bowsprit are the original's dark line down
  the middle, its one side in the light and the other in the shade; built in the original's pixels since
  2026-12-28 (`ship` in `render_markers.py`; before it the Tripo galleon from astern, thinner and smaller
  than the original's), the six harbors as a pennant swept to the left from a pole that leans to the right, its
  shadow flat on the ground (`flag`, in the original's pixels too since 2026-12-28; before it a square flag
  in a cairn), and the red X (the command icons' master). Each is fitted into its
  original frame's box with a see-through shadow, the harbors and the X with the overhaul's dark line
  too (the fleets had it until 2026-12-28); the lit sheet lifts the colours and adds the thin warm line
  or, for the fleets, the original's pale blue halo. The route's bead (`route_dots.png`, eight
  headings, displaced as the original's dot) and end ring (`route_ring.png`, three growing frames in
  the original's three yellows). `chart.gd` fetches these again when "Grafikk" is switched mid-game (`_icons_look`).
- **On the boards** (`FleetView`): the coast, the towns and the forts are rendered since 2026-12-29 in the look of
  the harbor and the town views (issue #13; `tools/blender/coast_view.py`, cut into the sheets by
  `map_markers/make_view.py`), in place of the painted ones of 2026-12-25. No credits went into it.
  - The land is `harbor_view.py`'s with PPANS' numbers put in its terms: the camera 15 up, the horizon at row 24, the
    waterline, the height by column and distance, the far hills' line. Trees and houses are planted by where they are
    seen (`ground_under`), as large in the picture as the original's.
  - The panorama (`pans.jpg`) has what PPANS has: one land, two waters (the calm's is the fair day's) and three skies.
    The storm's land is the fair day's, darker (`STORM`), and `FleetView` draws the town and the fort in it as dark
    (`STORM_NY`).
  - The town's seven sizes (`harbors.png`) are the coast rendered with it, cut out as the harbor's parts are; the cells
    are the window's whole land (175 x 72 at pan x 351, y 0), as the woods change with the town.
  - The forts (`forts.png`) are the harbor's own, seven sizes in six states, brought over, turned to be seen from the
    same side, stretched, their towers at each stage as high as PFORTS' and the wall away from the sun as dark (`fort` in `coast_view.py`). Their cells are 64 x 46 at (360, 9), with room for the shadow.
  - The spyglass (`sights.jpg`) shows the town views: PSIGHT's seven are MBACK's ground 0 of the seven sets, 0.22 as
    large, so ours are ours, cut alike.
  - The view's ships (`view_ships.png`, `view_ships_lit.png`, `view_far_ships.png`) are "The small ships" below, and the
    red wind rose with its pale blade (`view_rose.png`, frame 1 north as the original's) is as before, its slanting points
    nearly as long as the straight ones.
- **Left alone**: `assets/ui/ships.png` (no code draws it; the chart's fleets are PICONS) and
  `assets/ui/compass.png` (the same picture as `view_rose.png`; `Chart` fetches it but never draws it).

Comparisons (original | new): `.shots/map_markers/<sheet>.png`; the chart in both looks:
`game-<look>-<size>.png` and `close-<look>-<size>.png` (`.shots/check_map_markers.gd`); the boards'
view: `view-<look>-<size>.png`, `fleet_card-*`, `port_card-*` (`.shots/check_map_view.gd`).

### The ships without a line (2026-12-28)

The overhaul's icons have a dark line round them, and the small ships had it too. The owner, looking at
the fleet card: "we have several images with the new ships that has a black outline, we should try
without it", and of five variants (`.shots/ship_variants/`) chose the same ships without the line, with
foam and the livelier sea. No model or painting was made again.

- The line is off (`line_w` 0 in `map_markers/make_sheets.py`'s `compose`) for the chart's fleets, the
  view's ships near and far, the kontor's and transfer's ships and wrecks, the battle's result and the
  yard list's shadows. A lit ship has a soft warm glow (`glow`) where the thin warm line was.
- The view's ships lie in the water, with a broken reflection, a thin foam along the waterline, higher at the bow, and a
  short wake (`afloat`, now in `small_ships/small_sheets.py`). They need room round the original's box, so the cells are
  44 x 28 at (-5, -3) and 27 x 17 at (-3, -2) from it (`FleetView.SHIP_NY`, `FAR_SHIP_NY`); the widgets keep the
  original's boxes.
- The kontor's and transfer's ships have a thin foam where the hull meets the water (`foam_along` there).
- The harbor's 3D ships and the sea battle's followed the same day, the owner's choice again from
  variants beside each other (`.shots/ship_line/`, `.shots/check_ship_line.gd`). The harbor's (which had
  had the line since 2026-11-14) have a ring of foam at the waterline in its place (`FOAM_SHADER`,
  `_foam_ring` in `harbor_scene.gd`: round the outline of what the hull has at the water). The
  battle's have their foam from the render, and nothing in the battle has a line.

### The small ships (2026-12-29)

The ships seen from the side, on the AUSWERTUNG and the yard list (GSHIPS chunks 0 and 1, `result_ships.png`), in the kontor
and the transfer (TSHIPS, `tships.png`, `tships_lit.png`) and in the port and fleet cards' picture (PSHIPS,
`view_ships.png`, `view_ships_lit.png`, `view_far_ships.png`), built in code in the look of the battle's ships and as the
original draws them (issue #13). Until then they were the harbor's Tripo hulls of November from the side, faceted, with sails
twice as broad as the original's and other masts, and the wreck was two flags on a heap of logs.

- `small_ships/small_view.py` (Blender) builds the five hulls with `tools/blender/sail_ships.py`, under sail and bare, the
  wreck and the whirlpool. Everything in it is given where it stands in GSHIPS' own frame, in its pixels: the bow's and the
  stern's line, the rail with its steps, the bands and ports, each mast, yard, sail, jib and pennant. The yards are braced
  35 degrees so that the sails show as narrow as the original's. TSHIPS and PSHIPS are the same drawings smaller in the
  original too, so they come from the same pictures.
- `small_ships/small_sheets.py` lays the six sheets; the rules for each are at its head.
- `small_ships/README.md` has what was measured, and what in the original is a slip that is kept.
- The yard list's shadows are the outlines of `result_ships.png`, so `boards_art/make_art.py` and `ui/dialogs_ny.py
  ships` run after it.

      Blender -b -P tools/comfyui/small_ships/small_view.py -- tools/comfyui/small_ships/render samples=96   # 3 minutes
      PYTHON -I tools/comfyui/small_ships/small_sheets.py

## The charts (2026-12-28)

The eleven charts are the original's own pictures painted again at four times their size, the owner's
pick of six styles (low-poly in more detail, painted, a relief model, an old sea chart, an engraved
atlas, the relief on parchment). `tools/comfyui/worlds_ny/worlds.py` reads `assets/maps/worldNN.png`
and writes `assets/maps/ny/x4/worldNN.jpg`, two seconds a chart, with no Tripo credits; its head says
how. `Style.art` draws them in the originals' place, on the chart, the pre-battle screen, the book's
minimap, the new game board and the help. They took the place of the low-poly charts the game built
while it ran (`LowpolyChart`, to 2026-12-28), which had no rivers and few mountains.

    PYTHON -I tools/comfyui/worlds_ny/worlds.py            # all eleven
    PYTHON -I tools/comfyui/worlds_ny/worlds.py world11    # one

Then import. Measured on all eleven against the original's own pixels: 0.990 to 0.999 of the land
kept, at most 0.010 of the sea become land, no island lost, every port as near its coast as before.

## The book (2026-12-11)

The information book's own pictures drawn again for Grafikk: ny in the originals' layouts and frame
orders, into `assets/info/ny/x4/`. `Style.art` draws each in the original's place at its size. The
book's paper and planks were redrawn earlier (`infoview.jpg`, "The plank and the dialogs"). The
tools are in `tools/comfyui/book_ny/` (its README has the details):

- `book_render.py` (Blender) renders the masters into `render/`.
  - The pieces are built in their frames' own pixels and seen from straight above:
    - the speed page's rose: the ship from above, bow up, built in the original's pixels (a brown hull
      with its wells, white sails along her, two yards across; until 2026-12-28 the harbor's Tripo galleon,
      whose sails were lost from above), and eight thin arrows at the original arrows' places and colours;
    - the list's slider: a red gem in a gold bezel between two red arrows, gem and arrows amber in the lit frame;
    - the scroll bar: an eight-sided wooden rod with brass ends;
    - the small scroll and the ten rings (`slider.png`, `marks.png`), which the game does not draw.
  - The inkwell with its quill is `boards_art/objects_render.py`'s (`make_art.py render quill`, 2026-12-30): the original's
    round pot in a cracked blue and white glaze and its black feather, hair by hair, with the white shaft.
- `book_pages.py` (Blender) renders five of the seven page pictures (since 2026-12-29, in place of low-poly
  scenes and two paintings), after the originals and from where they are seen, with the mission pictures' and the news films' kits:
  the harbor with the three-master moored on the right and the landing stage on the left; the open chest
  slanting across the page; the bare ship of the mission letter's picture 14 among the yard's posts; the fleet
  with the brig close to us on the right and four ships behind her; the castle with its round keep, its walls and
  roofs laid from the original page's own points.
  The captain and the galleon are painted since 2026-12-27 ("The papers' drawings,
  painted" above).

      Blender -b -P tools/comfyui/book_ny/book_render.py -- tools/comfyui/book_ny/render [ID ...]
      Blender -b -P tools/comfyui/book_ny/book_pages.py -- tools/comfyui/book_ny/render [page_2 page_3 page_4 page_5 page_6]

- `make_book.py` (OpenCV) lays the masters into the sheets.
  - The pieces get the command icons' line and shadow, and the lit slider their lit treatment.
  - The pages are washed onto the new book's paper, cut from `infoview.jpg` at the page's place.
    Each page's light is matched quantile by quantile to the original page's, so the pictures stay
    as faint as the originals', spread 1.45 times or more, faded at the edges and warmed in the shadows.
  - `topics.jpg` is a JPEG at 2x, as `infoview.jpg` is.
  - It also writes the comparisons, the original over the new: `.shots/book_ny/sheets_compare.png`
    and `pages_compare.jpg`.

      PYTHON -I tools/comfyui/book_ny/make_book.py [render [ID ...]]

The book's minimap is the chart's own picture ("The charts"). `.shots/check_book_ny.gd`
shoots eight pages in both looks into `.shots/book_ny/`, and `.shots/book_ny_pairs.py` puts each pair
side by side (`<page>.png`, classic | new) and all of them in `sheet.jpg`.

## The flags (2026-12-11)

The nations' flags in Grafikk: ny, as low-poly cloth renders made in Blender and Python with no Tripo
model (no credits), in `tools/comfyui/flags/` (its README has the commands). Ten sheets in
`assets/ui/ny/x4/`, each in its original's layout at four times its size, every frame filled:
`flags.png`, `flags_lit.png`, `flags_n.png`, `flags_lit_n.png`, `flags_x.png`, `flags_lit_x.png` (19
frames of 48 x 32) and `flags_small.png`, `flags_small_lit.png`, `flags_small_n.png`,
`flags_small_x.png` (12 x 2 frames of 20 x 15). `Style.art` draws them in the originals' place on the
bar, the cards, the harbor's boards, the kontor's seller column, the treaties, the news, the factory
board, the yard list, the book and the battle's boards, and since 2026-12-11 the start menu too
("The start menu", below).

The frames are what `Balance.flag_frame` and `fleet_flag_frame` read them as: 0 to 3 the four
nations in play, 4 to 7 the same out of play (grey), 8 and 9 the pirates (one picture in the
original), 10 the neutral N, 11 to 14 the pirates' flag with the master's flag in its canton, 15 to
18 the same with the master grey. The sets: England, France, Castile and León, Portugal (Historisk);
England, Sweden, Denmark, the Hanse (Østersjøen, `_n`); Montague, Kreuzheim, Espinoza, vabbLargers
(the nine made-up maps, `_x`).

- **The designs** (`designs.py`) are drawn flat in code after the original frames' layout, charges
  and colours (sampled from the flat small frames), none traced from their pixels and no font
  glyphs:
  - England's red cross; France's gold lilies on blue, 5-4-5 as the large frame has them and 4 x 3
    as the small one does; Castile and León quarterly, the gold castles with blue gates on red and
    the crowned red lions rampant to the hoist on white, langued blue; Portugal's five blue quinas
    with white bezants in a cross on white within a red border of eight gold castles.
  - The pirates' skull over two crossed cutlasses and crossbones; the neutral's blue cross and N in
    the canton (the cross stands where each size's original has it: they differ).
  - Sweden's and Denmark's crosses; the Hanse's white ring round a cog on red; Montague's white
    saltire on blue with a gold sun of gold and red rays; Kreuzheim's black hoist with two white
    crosses and yellow, blue and yellow with a row of darker squares, as its small frame; Espinoza's
    red, yellow and red with a green canton and a white crescent; vabbLargers' green and white with
    a sun with a face on the seam.
  - The lion, the castle, the lily, the quina, the skull, the cutlass and the cog are hand-set
    shapes (points and Bézier paths) drawn outline first, then filled.
  - The grey frames are the designs' luminance, as the original's are (gv = 1.00 lum - 2 on England
    and Castile). Frames 11 to 18 put the master's design in the pirates' canton, a third of the
    width and height (the original's is 14 x 10 of 43 x 31).
- **The cloth** (`flag_render.py`): one low-poly sheet, flat shaded, its quads split along
  alternating diagonals, 12 x 8 for the large flags and 7 x 5 for the small. The large cloth's
  outline is the original's: the edges of GFLAGS frame 0's picture (the columns and rows it mostly
  fills, smoothed by 1.2 pixels; every frame shares it within a few pixels), filled as a patch
  between them. Its folds are two sine waves across it, growing towards the fly, with a little
  jitter so the facets differ. The small flags fill their frame as the originals do, so their cloth
  is a rectangle with a quarter of the wave. The originals have no pole, so neither do these.
- **The light** is the overhaul's: Cycles, the Standard view, the sky's fill (0.72, 0.8, 0.9), a sun
  of energy 4 with a 2-degree disc. The flag faces the camera as the command icons' flat symbols do,
  so the sun stands as theirs does, from the upper right at bearing 60, but 30 degrees above the
  cloth (35 for the symbols) and with the sky's fill 0.18. With the goods' 0.6 the white flags came
  out flat and as bright as the lit ones; now their mean value is 0.83 against the original's 0.77
  (England) and 0.73 against 0.69 (Castile), and the folds read.
- **The sheets** (`make_sheets.py`): each render is fitted into the box the original frame's picture
  fills, less the shadow, so every flag stands where the original's stood and as large. They have no
  dark line round them since 2026-12-28 (the owner: "could we try without the outline"), as the
  original's have none. A soft shadow in 482410 lies one step down and right (3 px at 4x for the large
  flags, 2 for the small), so that a white flag stands off the parchment. The lit sheets take the
  original's lit step, measured on all four lit sheets as V' = 1 - (1 - V)^1.85 with the hue and
  saturation kept, and the large ones a soft warm glow (ffdc80) in the shadow's place, as the chart's
  ships have. The masthead flags of the harbor are cut from the small ones (`HarborPart.FLAG_CLOTH`).

Two places differ from the original on purpose. XFLAGS2's frames 15, 17 and 18 (the made-up set's
pirates under a master out of play) hold a coloured Montague and the Baltic set's grey Denmark and
Hanse, left over in the original's art; the new frames show the made-up masters grey, as the frame
means (`fleet_flag_frame`: 15 + master). The original's small Portugal has a pale blue field and
corner castles; the new small one is the large one's design.

Rendering all 92 (46 textures on each cloth) takes about 90 s, one Blender run per cloth.
`.shots/flags_ny/<sheet>.png` has each frame, the original at 4x beside the new one, on parchment.
`.shots/check_flags_ny.gd` shoots the bar, the treaty offer and note, the news, the treaty board,
the port and fleet cards, the object list, the harbor's fleet board and the kontor in both looks,
and the treaty board and kontor again with the `_n` and `_x` sets switched in
(`.shots/flags_ny/game/`); `game_sheet.py` puts them side by side in `.shots/flags_ny/game_sheet.png`.

## The kontor and transfer (2026-12-11)

The rest of the kontor and the transfer drawn again for Grafikk: ny, every sheet in its original's
layout, frame order and rows at four times its pixels, which `Style.art` draws in the original's
place; no code changed and no Tripo model was made (no credits). The tools are in
`tools/comfyui/kontor_ny/` (its README has the details):

- The painted tops, `top_render.py` (Blender) into `kontor_ny/tops/`, at twice the original's size. Since
  2026-12-29 they are in the look of the harbor and the town views and after the original's own (low-poly
  before): the kontor's bay is made of `tools/blender/harbor_view.py`'s land, trees, water and light, with a
  coast of its own traced on the original's (`COAST`, `LAND`, in its pixels) and a camera higher up, so the
  seller's flags and the fort stand on the sand at the left, a spit runs out under the fort, the dark woods
  stand behind and the ships, the status and the toolbar lie on the water. Its water is the original's
  green, which the harbor's is not quite. The transfer's three seas (TBACK01 the flat calm, 02 at wind 14 and
  over, 03 the breeze; `Market.transfer_sea`) are one plane of water seen from above with no horizon: light
  blue with the pale sky in it in patches, brown-grey under white flecks, turquoise with small ripples. The
  ripples are a wave spectrum's own (`swell`), the patches and flecks noise in the water's colour (`own`);
  the colours were measured against the originals'.
  `ui/dialogs_ny.py` takes them through the `backdrop` key in `dialogs_ny.json` (the kontor and
  tback01..03; the picture laid as the board's base instead of the original's painted one) and lays
  the paper, banner and planks over them. The kontor's original picture has the seller column's flags baked
  in; ours has none, the live flags stand on the land.
- The sides and the beach (issue #92, 2026-12-27). In a wide window the two boards had the dark blurred
  strips beside them. `top_render.py` now renders the coast and the seas 32:9 wide, the boards lie on the
  middle, and `wings.py` cuts what is beside them into `assets/dialogs/ny/wide/` and
  `assets/transfer/ny/wide/`, laid by `SideWings` as the harbor's and the towns' wings are. The coast
  beside the original's picture is our own. The beach was pale, and the speed, the fleet's name and the
  date, which lie on it where the original has them, could not be read; it is brown and wet at the water
  now, as the original's shore.
- The ships, `assets/transfer/ny/x4/tships.png` and `tships_lit.png` (TSHIPS, `Style.tships_frame`), are "The small ships"
  above.
- The buttons, `assets/kontor/ny/x4/tcomms.png` (TCOMMS: swap, two ships and the red turning
  arrows; sink, a ship broken in two behind the sea, one sail left on her mast; to the left and to the
  right, a ship under two red arrows; the whole fleet, three ships) and
  `assets/harbor/ny/x4/hcomms.png` (HCOMMS: sell, a ship and a red arrow into stacks of gold; demolish,
  a burning torch at the fort; hammer and saw at the fort; a trowel in a heap of mortar at the fort; gun
  size, two of the armory's cannon and the turning arrows), with their `_lit` twins, through the command
  icons' renderer, fit and outline (`icons/commands/`). Since 2026-12-28 all are built in the original's
  pixels, the ships side on and bow to the right as there, the fort two round towers with a red flag on each
  and a low wall between them ("Straight on, as the original's", above). Both rows are laid by the plain
  frames' places: measured on the lit ones the marked wreck came out a fifth smaller.
- The kontor's fort button, `assets/harbor/ny/x4/fort1_damage.png` .. `fort7_damage.png` (HFORT1-7
  chunk 0, all six damage frames): since 2026-12-29 the built harbor's own forts
  (`harbor_ny/make_harbor.py forts`, "The harbor built in 3D"). Before that `map_markers/town_models.py`'s Tripo forts since 2026-12-24 (two in
  sandstone, the grey castle growing, the white one with gilt domes, the same seven as the original's;
  the battle keeps its code-built ones) seen as
  the harbor sees its fort, from 16 degrees, the front wall across, lit from the front left, each
  level as wide as the original's frame 0 and standing on its bottom edge; the battle's flames left
  out (the original's ruined frames do not burn). Only the kontor shows these sheets; the ny harbor
  has its forts as parts.

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $BLENDER -b -P tools/comfyui/kontor_ny/top_render.py -- [kontor] [tback01] [tback02] [tback03]   # the kontor ~2 min, a sea ~15 s
    $PY tools/comfyui/ui/dialogs_ny.py kontor tback01 tback02 tback03
    $PY tools/comfyui/kontor_ny/wings.py                                                             # what lies beside the boards
    $PY tools/comfyui/kontor_ny/kontor_sheets.py render    # the masters (~20 s), the sheets

`.shots/kontor_ny/icons_compare.png` has every sheet, the original at 4x over the new one.
`.shots/check_kontor_ny.gd` stages the kontor (an own stone fort, all five hulls and a wreck, a marked
ship, the fort's kontor), the transfer with a second fleet and a ship marked on each side in all
three seas, and the harbor's fort and ship boards, in both looks; `.shots/kontor_ny_sheet.py` puts
them side by side as `.shots/kontor_ny/<name>-pair.png` and `sheet.png`.

## How the boards lie (2026-12-11, 2026-12-30)

`tools/comfyui/ui/aged.py` lays a scroll on its picture: a thin dark outline just outside the sheet, paper and rolls
together, and a soft drop shadow, 1.25 units right and 2.5 down, where its picture has room, faded out before the picture's
border. On the full-screen boards it falls on the photo or the wood. Round the rolls the boards' pictures leave about two
units, so the shadow is tighter there than under the paper.

Cards and the boards cut from one scroll: a card lying on a board (`"on": [board, x, y]` in
`dialogs_ny.json`: the harbor card, the holds, the harbor's fort board and hold, the battle's holds) is
cut to that board's paper and worn by its torn edges, replayed from the board's seed
(`board_masks`), and draws no outline or shadow (the board's show round it). The short port card, the
harbor's fleet board and the battle's panel take the fleet card's torn sides (`"edges_of"`: they are
its lower part, ending where it ends), so the holds meet the same edges on each. Before, the harbor
card and the harbor's holds stuck out past their board's torn edge with a straight side (and the
harbor's holds had a torn side of their own inside the board's paper); now they follow it. The short
port card's paper is taken from the fleet card's place on the sheet (`sheet_at` 152), so the holds the
fleet hover lays on it match it as well.

Room at the left (2026-12-30, the owner's wish): the original's boards have their words, planks and drawings at the very
edge of the paper, or of the plank, at the left. A board with `"room": n` in its spec is made n units wider than the original's
there (`roomy()`; every place is still given from the original's corner), and `BoardPicture` (`src/view/ui/board_picture.gd`)
draws what it has more to the left of the original's place, so all that lies on the board, and every click, stays where it was,
and the classic look is as it was. The fleet card's family (its panels, the holds, the port card, both fort boards, the
harbor's fleet board, the arsenal, the battle's panel) has 12, the chart's list and its options 8. The planks with words on
them begin 6 units further left than the original's. The book's list and small map have wider sheets on the same full-screen
picture, and the remake's own report keeps clear of its rolls (`Style.parchment_box`).

The flag places: the port card, fleet card, short port card, harbor's fleet board and battle panel
kept the original's black flag place, the treaty board its four, and the factory board the
original's pixel flag; the live flags are drawn over them, and as the new cloth flags carry their own
line and shadow the old ones showed as a dark band beside them. They are no longer copied.

The harbor's arsenal slides out over the fleet's board and the original's is one scroll with it, so its picture has a roll
at its top alone (`"rolls": "t"`) and takes the fleet card's edges at its foot. The board under it has an upper roll of its
own, whose ends stuck out beside the arsenal: `Harbor._cut_board` hides that roll while the arsenal is out.

    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $PY tools/comfyui/ui/dialogs_ny.py               # the planks, the banner and every board, ~3.5 min
    $PY tools/comfyui/battle/boards/boards_ny.py     # the battle's boards, ~20 s
    $PY tools/comfyui/menu_ny/first_screen.py        # the first screen's scroll
    $PY tools/comfyui/book_ny/make_book.py           # the book's page pictures, which lie on its paper

`.shots/check_aged_ny.gd -- <tag> [classic]` shoots the chart with its bar, the port card and a
question, the treaty board, the news, the harbor's fleet board with the arsenal, the fort board, the
town's build board, a factory board and the kontor into `.shots/aged_ny/<tag>/`;
`.shots/aged_ny_sheet.py after` puts before | after side by side in `.shots/aged_ny/sheet.png` (and
`sheet_classic.png`, the classic look, unchanged), `options` the three strengths.

`.shots/check_switch_ny.gd -- <classic|ny> [fresh] [wide]` builds every screen and board in one look,
switches "Grafikk" as the start menu's settings board does and shoots them again (or, with "fresh",
shoots a game started in that look); `.shots/switch_ny_diff.py [threshold [wide]]` compares the two and
writes the screens that differ. It found the town's build board keeping the redrawn scroll after a
switch to classic (`Plots.refresh` now fetches it again); the rest differ only by the moored ships
rocking.

## The start menu (2026-12-11)

The start menu and its boards in Grafikk: ny, at the user's word ("lets do the start menu as well");
until now it fetched through `Style.classic` and kept the original's pictures in both looks. Every
picture is drawn again in its original's size and layout into `assets/menu/ny/x4/`, which `Style.art`
draws in its place; no Tripo model was made.

- The title, HAVETS HERSKER (`tools/comfyui/ui/logo.py`): the original's lettering from DBACK1 traced
  at four times its pixels (brightness against the glow round it, after a light blur, so the thin
  arms of the E's and the K and the second H's swash stay), its edges cut to short straight runs,
  filled cream lighter at the top, with a thin dark line and a dark brown glow of its own in place of
  the old grainy one, as dark and wide as the original's (2026-12-12: with the first cut's soft glow
  the cream letters faded into the lighter paper). It is the game's mark, so its letters are the
  original's. HAVETS VARGAR, HAVETS HERRE and MERIEN VALTIAS (2026-12-28) are traced the same way
  from the Nordic disc's own DBACK1 (`assets/<language>/menu/back.png`, `PLACES` and `BOXES`), and
  `dialogs_ny.py` (`menu_back_sv`, ...) and `menu_sheets.py` put them on the same boards, in
  `assets/{sv,da,fi}/menu/ny/x4/`. They need that disc's files in the checkout
  (`tools/original_languages.gd`).
- The boards, as `dialogs_ny.py` boards (`menu_*` in `dialogs_ny.json`), with the aged parchment:
  - `back.jpg` and `back2.jpg` (DBACK1 and 2): the wood under a torn sheet, the pirates on
    the beach washed into it ("The menu's drawings" below), the title, the nine menu
    planks (the ninth, which the code copied from the eighth on the original, is drawn, and the code
    draws the copy only in the classic look) and the four nation planks; DBACK2 adds the settings'
    scroll at (280, 266).
  - `board.png` (the new game board, DPANEL 0): a scroll with the player, goal, level, map, amount
    and year planks, the arrows the original paints on them (the overhaul's arrows, frames 2 and 3),
    a recessed frame for the map and the tick and cross plank. The original is opaque, its corners
    painted with the menu behind; this one keeps the room round the scroll transparent (`"transparent"`),
    and the menu leaves out its flags and settings while it is open in ny, as the opaque board hid them.
  - `disk.png` (loading and saving), `sound.png` (the online board; the sound board until
    2026-12-30), `settings_game.png`, `settings_screen.png` and `settings_sound.png` (the settings board, one for each tab open; a
    plank's seventh number is its own shade, for the shut tabs), and `hall.jpg` (the hall of fame: the cabin washed into the paper, the title).
- The menu's drawings (2026-12-25, issue #67; `tools/comfyui/menu_ny/drawings.py`): the beach fight with the
  pirate, and the cabin. Until then `faded()` carried the original's over, blurred. The cabin is our own since
  2026-12-27 (issue #93, "The papers' drawings, painted" above): the great cabin with its five stern windows, a chart
  table, a carved chair and a globe. The first had been painted after the original's, line by line, and is gone.
  The beach is drawn in pen since 2026-12-30 (issue #21), as the original's is. `beach_render.py` (Blender) stands the scene where the
  original has it, with the people of the end films (`films_ny/end_people.py`): close to us at the lower right the pirate in his headcloth,
  bare to the waist, bent low over his cutlass with one hand on the sand; behind him the three who stride to the left, and the drummer; seven
  who run along the water; palms, bushes, the smoke of a shot and the walled town on the horizon. It is rendered as three passes (the light,
  which way each surface faces, how far off it is), and `pen.py` works the drawing out of them: outlines gone over twice, folds and features,
  creases, three sets of hatching, black filled in, a thin tone under it all, and a lighter hand for what is far off (`render/beach.png`).
  How strong the ink is on the paper (`BEACH_INK`) is measured on DBACK1: at the pirate its darkest hundredth is 0.71 of the paper round
  it in both, its darkest twentieth 0.79 there and 0.77 here. The original's hidden parts, the big pirates' upper bodies and the
  drummer, are our own. Until then it was a low-poly painting by Tripo's `banana_pro` (30 credits; in git at b98c77ec).
  `wash` makes `menu_ny/washes/*.png`, fading out towards the sheet's edges and with `make_art.py`'s warmth: the beach's
  lines as they are, the cabin's light drawn together to a faint range (`WASH`'s `depth`, set by eye beside the original). In `dialogs_ny.json` they are `washes` with a sixth field
  `"sheet"`: washed into the first sheet, under the title and the settings' scroll.
- The credits (`tools/comfyui/menu_ny/`): `credits_render.py` (Blender) has the original's painted half figure (2026-12-30,
  issue #20): the pirate leans forward over his cannon, a rolled chart in his right fist, his left fist raised round the
  hilt of a cutlass whose blade hangs straight down. He is one model from Tripo Studio, made from words alone
  (`menu_ny/models/pirate.glb`, 90,000 faces; the words are below); in Blender his body is rolled eleven degrees about his
  neck, so that the raised fist stands as high as the original's with his head still upright, and the blade is turned straight. The cannon with
  the demon's face on its plate, its carriage and the brass dome at the lower left are built there. `menu_sheets.py`
  gives him the original's red and the cannon its gold (each part's brightness matched to the original's part quantile by
  quantile, and coloured through that part's colours from dark to light, `RED` and `GOLD`), lets his legs go into the
  dark, and lays the title where the original has it (31, 13). Behind him lies the old chart
  that stands behind the original's (`chart()`, 2026-12-30, until then a ground of flat facets): rough parchment in dark red,
  its thirteen rhumb lines, its dark lands and the coast at the lower left at the places measured on CR_BACK, and as light
  about the picture as it is there. The painting of a low-poly captain that stood here before is in git at b98c77ec.
- `sound_arrows.png` (the Chronik's and the fleet card's arrows): frames 2 and 3 of the
  overhaul's arrows, which is what the original's two are.

The code: the start menu, the settings and online boards no longer fetch through
`Style.classic` (removed from `Style`), and the menu keeps its pictures per look, redrawing at once
when "Grafikk" is switched on the settings board; the new game board's map is the
chart's own picture ("The charts"); the settings board fetches its
pictures as it draws, and its tick and cross light from the lit sheet (the
classic look showed frame 18, the computer, under the mouse). The classic look is unchanged (the menu
compared pixel for pixel).

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $BLENDER -b -P tools/comfyui/menu_ny/beach_render.py -- .shots/beach21/pass   # ~1 min
    $PY tools/comfyui/menu_ny/drawings.py draw .shots/beach21/pass   # menu_ny/render/beach.png
    $PY tools/comfyui/menu_ny/drawings.py wash                  # menu_ny/washes/
    $PY tools/comfyui/ui/dialogs_ny.py menu_back menu_back2 menu_board menu_disk menu_sound menu_hall
    $PY tools/comfyui/ui/dialogs_ny.py menu_back_sv menu_back2_sv menu_hall_sv   # also _da, _fi
    $BLENDER -b -P tools/comfyui/menu_ny/credits_render.py -- tools/comfyui/menu_ny/render/credits.png   # ~30 s, and credits_parts.png
    $PY tools/comfyui/menu_ny/menu_sheets.py                    # credits.jpg and sound_arrows.png

The pirate's words, 2026-12-30, model `v3.5-20261108` with a detailed texture and the light taken out of it
(task `01a2c791-b86a-71e8-9243-219da02a9f54`):

> Realistic half length figure, from the hat down to the thighs, of a menacing pirate captain of about 1680, a
> grown man of about forty, broad shouldered and strong, leaning forward from the hips towards the viewer with his
> head lowered a little. Natural human proportions, detailed realistic face: narrow face, high cheekbones, strong
> straight nose, dark angry eyes looking straight ahead from under low frowning brows, a dark drooping moustache
> and a narrow pointed goatee. Long straight dark hair hanging down in front of both shoulders, a gold ring in
> each ear. A very broad black felt hat with a turned up brim, thickly trimmed with black ostrich feathers. An
> open white shirt collar with two points, a dark waistcoat with round brass buttons, and over it a heavy, worn
> dark brown leather coat with wide lapels, shoulder straps and very wide turned back cuffs embroidered with
> scrolls. A broad leather belt slants across the breast from his left shoulder, with a large oblong brass buckle
> in the middle. His right arm reaches down across the front of his body, elbow bent, the bare fist closed in
> front of his belly round the middle of a thick rolled up parchment chart that lies crosswise. His left arm is
> held out to his left side and raised, the elbow bent, the fist at the height of his shoulder, gripping the hilt
> of a cutlass with a curved brass hand guard, its blade pointing straight down.

`.shots/check_start_ny.gd -- <classic|ny>` shoots the menu at the start and with a game, the new game
board, loading and saving, the sound, screen and online boards, the menu after a switch on the screen
board, the hall of fame and the credits; `.shots/start_ny_sheet.py` puts them side by side in
`.shots/start_ny/sheet.png`.


### The first screen (2026-12-28)

The screen that asks for the player's copy (`src/original/first_screen.gd`) comes before anything of the
original's is there, so it may only use what is the remake's own. `tools/comfyui/menu_ny/first_screen.py`
makes `assets/menu/ny/first/`: the table that lies beside the chart (`chart_sides/README.md`), rendered once more without
the chart (2026-12-30, issue #19), a scroll as the boards', and the title in each language. The buttons are
`assets/ui/ny/plank.png`. No Tripo model was made.

    $BLENDER -b -P tools/comfyui/chart_sides/table.py -- tools/comfyui/chart_sides/render/bare_master.png chart=0 height=1080 samples=160
    $PY tools/comfyui/menu_ny/first_screen.py [table]

### The help's board (issue #94, 2026-12-27)

The board of the help on F1 in Grafikk: ny, `assets/help/ny/x4/back.jpg` (OBACK) and `bar.png` (OCONTRL chunk 0), and
its lit symbols (`controls_lit.png`, "The command and control icons" above). No credits were spent: the original has a
ship at anchor and pirates on the beach washed into its paper, so `drawings.py`'s `help_wash()` puts together two that
were there, the book's galleon (painted for issue #93) at the left and the credits' pirate at the right, in `washes/help.png`.
The two are boards of `dialogs_ny.json`, `help_back` and `help_bar`. The plank is darkened (`"plank_shade"`), as the
symbols are of wood too, and holds each symbol faintly (the last two numbers of an `icons` row, its size and its
light), as the original's does for the ones that cannot be used. How faint the two are is set by eye, so that the white letters read clearly over them (`HELP_SHIP` and
`HELP_PIRATE`, `open` and `depth`).

    $PY tools/comfyui/menu_ny/drawings.py wash help
    $PY tools/comfyui/ui/dialogs_ny.py help_back help_bar

The rope over and under a page's heading (`ruler`, 445 × 12, which the original has twice) is drawn from nothing by
`tools/comfyui/ui/ruler_ny.py` (issue #96, 2026-12-28): three strands wound round a dark core, an iron ferrule near each
end. The other pictures in the pages are shots of the game ("The help's pictures" in DEVELOPMENT.md).

    $PY -I tools/comfyui/ui/ruler_ny.py

## The films (2026-12-12)

"Grafikk: ny" has its own films in place of the original's. The tools are in
`tools/comfyui/films_ny/` (its README has the commands and the details). The globe is the command icons' Tripo model, the
people of the promotions and the ends are Tripo's too, and the rest is built in Blender code. `FilmStrip.path_for` plays ny's film from `assets_hd/video/ny/` while ny is on, and a
film is opened as it starts, so a mid-game switch of "Grafikk" shows the right one. Each keeps its
original's frame count, rate and size, read from the original's files (`notes/ghidra/screens.md`, the
scene films), with larger frames:

- **The ship page** (`brigg`, `korvette`, `fregatte`, `fleute`, `galeone`; 81, 81, 61, 81 and 101
  frames at 10 a second, shown 640 × 480, rendered 1280 × 960). Since 2026-12-29 the originals' own five scenes, built
  and rendered in the look of the harbor and the battle (`ship_films.py`, `ship_kit.py`), in place of the low-poly scenes of
  2026-12-12 (in git at 8f52b90e). The eye of each was worked out from the original's picture, so masts, sails, windows, rocks and crates stand
  where they are seen there, and how each ship rolls, trims and heaves was read off the original's frames. `brigg`: the
  brig nearly bow on in the ice. `korvette`: the corvette by night, the full moon behind her sails. `fregatte`: the frigate at
  dusk, firing her broadside. `fleute`: the fluyt at the quay by night, from under her stern. `galeone`: the galleon from
  low on the water, the sun behind her sails. Every motion is after the film's length as it was at its start, so the
  last frame is the first, as the original's ring frame is, and `ShipSheet` loops the film from frame 1 after it as the
  original does (flags 0x409; since 2026-12-12, in both looks).
- **The Chronik's globe** (`globe`, 33 frames at 10, 96 × 96). The command icons' Tripo globe has its
  ball turned once round while the rings and stand stay, with a clear background at 4x, as tall in
  its frame as the original's.
- **The round screen** (`sanim1`..`12`, ten frames at 10, 204 × 252 at (241, 39)). Since 2026-12-29 SBACK's own three
  masts, with every band, yard, shroud and rope where SBACK has it, before its sea and rows of clouds, and the original's
  twelve flags on the original's own cloth, whose shape and light in all ten frames were solved from the films
  (`round_flags.py`; the low-poly scene of 2026-12-12 is in git at `0dc74b94`). The films are cut from the same scene
  as the backdrop (`assets/map/ny/x4/round_back.jpg`), so their edge is the backdrop's own pixels. `RoundFlags` fetches its
  backdrop again as it opens.
- **The town's fire** (`manim1`, 77 frames at 14.08, 68 × 56). Since 2026-12-29 the original's six flames, a tall one and
  five small ones, in the burning volumes of the mission pictures, as high and as bright from frame to frame as the
  original's (`fire.py`), in place of the low-poly spires, smoke and embers of 2026-12-12. It is round in its 77 frames, as
  the original's town plays it round for as long as the town is shown (widget flags 0x835). Over a rendered view
  `Plots.play_fire` stands it on the burnt factory's own ground point at the sprite's scale (`Plots.view_fire`), hidden
  behind what stands nearer, as the factory is.

- **The promotions** (`rank1`..`7`, 21 and 22 frames at 10, full screen). Since 2026-12-30 (issue #17) one man in the dress of
  each rank before the original's own place: a town house, a quay, a castle, a garden, a harbor, a palace's court and a painted
  hall, built in code (`rank_films.py`, `rank_sets.py`, `rank_trees.py`). Each man is a Tripo Studio model made from words alone, and
  breathes as the original's does.
- **The ends** (`extro1`, 28 frames, and `extro2`, 825 at 10 with sound). Since 2026-12-30 the prisoner in his cell, and the nine
  shots from the shore to the throne with the original's cameras, walks and cuts (`end_films.py`). Seven more models from
  words alone, given joints by our own tool (`end_people.py`). All fourteen models' words are in `films_ny/PEOPLE.md`.

The intro is the original's in both looks; the news boards' 45 are "The news films" below. `ChronicleBoard` starts the
globe's film again after a switch. `tests/films_ny.gd` checks the films against the originals, the
globe after a switch and the fire's foot. Comparison sheets, classic above ny: `.shots/films_ny/`
`<ship film>.jpg`, `globe.png`, `manim1.png`, `sanim.jpg`, `round_screen.jpg`. In game, classic | ny |
switched: `.shots/films_ny/game_sheet.jpg` (`.shots/check_films_ny.gd`,
`tools/comfyui/films_ny/game_sheet.py`).

### The two sterns (issue #90, 2026-12-27)

Two of the ship page's films look at a ship from astern, the galleon and the fluyt, and the harbor's small
hulls had nothing to show there. The films have hulls of their own in code since 2026-12-29; the two models are still what
`tools/blender/sail_ships.py` (`stern_hull`) puts in the harbor's and the missions' pictures. 80 credits: two reference pictures (`banana2`, 10 each, words only,
`refs/stern_galleon.png` and `stern_fluyt.png`) and two models from them (H3.1, 30 each).

- The words ask for the bare hull, "with no masts, no sails, no ropes", seen from behind the corner that the
  film shows. A hull alone comes out clean and whole, also on the side the picture does not show; ropes and
  spars would have been lumps, and code makes them better.
- `slim_glb.py` got `bake=1` for them. Bringing 1.5 million faces down to 60,000 drags the picture along
  on flat walls, so the painted triangles and stripes of the galleon's stern came out torn. The slim model
  is laid out anew and the full one's colours are baked onto it; 2 MB each.

## The small icons and pointers (2026-12-12)

The last small pictures still drawn as the original's in Grafikk: ny: the town factory board's
demolish button (`assets/town/demolish.png`, `demolish_lit.png`), the treaty symbols (PICONS chunks 2
and 3, `assets/treaty/icons.png`, `icons_lit.png`), the mouse pointers (GCURSORS chunk 0,
`assets/ui/cursors.png`) and the lot outline the town shows while a build button is armed (GCURSORS
chunk 1, `assets/ui/cursor_lots.png`). Each has a twin at four times the pixels in its folder's
`ny/x4/`, in the original's frames and order. The models are the town's two factories
(`town/tripo/factory_a.glb`, `factory_b.glb`) and the clasped hands (`icons/small/models/handshake.glb`);
everything else is built in Blender code.

The tools are in `icons/small/` (it has a `.gdignore`):

- `build_small.py`: the builders: the house the torch is held to, its front, its side in the shade and the red
  slope of its roof (the torch is the fort button's, `torch` in `build_front.py`); the treaty card,
  a small scroll lying flat (faceted paper between two rolls, a gilt line top and bottom, the original's
  grey-brown sheet), with its lower right corner cut on the diagonal and turned back over it, pale back
  up and rolled; the thick wreath, open at the top, the dove flying to the right with its wings raised, and the arm
  whose fist holds the money bag;
  the pointers' slim sword (`pointer_sword`; the wait and battle pointers are the command icons' hourglass and
  sword since 2026-12-28), target mark, exit door
  (a light arch round dark planks, a black gap between the leaves, a ring and a green arrow out to the left),
  bronze arrowheads and the battle's slim coloured arrows. All but the card and the mark are in the original's own
  pixels since 2026-12-28, a layer for each part that lies over another.
- `render.py`: renders the masters of `small.json` through `icons/commands/icon_render.py` (the
  command icons' camera, light and part placing), with the builders added to its `build` module.
- `lots_render.py`: the two factories as line drawings. Each model is turned and seen as
  `tools/blender/factory_sprite.py` sees it (yaw 225 and 315, 30 degrees above the ground), cut down to
  its walls and roofs (a remeshed into 0.03-unit voxels, as its modelled tiles and windows tear apart
  in a plain collapse; then each collapsed to 200 or 300 faces and its nearly flat faces merged, 12
  degrees), and Freestyle draws the visible silhouette, borders and creases over a holdout. It is kept as
  the source of the corners below; the sheets do not read its drawings.
- `make_small.py`: the sheets and the comparisons. Each frame is a list of layers in `small.json`,
  a master (`battle:` and `commands:` before an id are those folders', so the hook, the shield and the sextant
  are the very ones of the battle's menu, as in the original) fitted into a box of the original frame, so it
  stands where the original's did and as large, with the command icons' treatment (`icons/commands/make_sheets.py`): the 2.5 px dark line and
  the brown shadow three pixels down and right, and in the lit frames the lighter picture, the browns
  towards gold and the warm line. The pointers whose hotspot is a tip are pinned to that corner or
  edge of their box (`align`): the arrow's tip lies on (1, 1), the up and down spears' on (15, 2) and
  (16, 30) within a pixel (`Style.CURSOR_HOTSPOTS`, 0x193a34). A treaty frame is built from parts: the
  card, the symbol with its own finer line and a soft shadow on the paper, then by the state (frames 0,
  1, 2 of each symbol: none, offered, in force; `TreatyBoard`, FUN_000ac4a0) a red X (the command
  icons' cross, thinner), the turned corner laid over the symbol, or neither. The lot outlines are
  drawn from the corners of the two factories' walls and roofs (`LOT_LINES`, read off `lots_render.py`'s
  drawings, which had strokes left of windows, tiles and ledges), a pale line (ece2d4) with a dark edge, as the
  original's 141 grey line between 68 grey.

What the frames show, as read off the originals at 12x: the treaty's trade symbol is an arm in a black
sleeve and a white cuff whose fist holds a brown money bag by its tied neck (until 2026-12-28 the sleeve was read as
a black iron ball beside a sack, and drawn so); the cooperation symbol is two hands clasped between brown sleeves, a gold button on the left cuff (a Tripo
model since 2026-12-24, where hands of blocks built in code stood in).
GCURSORS 0 is a slim sword, not an arrow; 2 to 5 carry the target mark at their top left (the hotspot,
(5, 5)) over a sword, the battle's boarding hook, its quartered shield and a sextant. HDM.EXE never makes 2 to 5 the mouse; they are drawn for the sheet's sake.

The pointers bypassed `Style.art`: `Style.cursor_image` reads the sheet's pixels from the file (a
texture on the GPU gives nothing back), and it now takes `assets/ui/ny/x4/<sheet>` while
`GraphicsOptions.scenes` is on, cached apart from the classic one. `Game._make_cursor` runs every
frame and makes the cursor again when the look differs from the one it was made in
(`_cursor_ny`), so a switch on the start menu's settings board shows at once, as a system cursor or as
the pointer the game draws itself in the editor's Game tab (whose filter is now linear for the
smooth ny pictures, nearest for the classic pixels). The battle's second pointer comes through
`Style.cursor_region` and `Style.art`, so it takes the ny sheet with nothing changed.
`tests/cursor_look.gd` checks both.

    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $PY tools/comfyui/icons/small/make_small.py render          # all masters (about 20 s), the sheets, the comparisons
    $PY tools/comfyui/icons/small/make_small.py render coop     # one master again, then the sheets
    $PY tools/comfyui/icons/small/make_small.py                 # the sheets from the masters there are

Comparisons, the original at 4x over the new one, on the parchment and on a dark ground:
`.shots/small_icons/town_demolish.png`, `treaty_icons.png`, `ui_cursors.png`, `ui_cursor_lots.png`.
In the game: `.shots/check_small_icons.gd [-- classic]` shoots the chart, the treaty board with all
three states, a factory board with the demolish button, the town with a build button armed and the
door on its edge into `.shots/small_icons/game_<look>_<scene>.png`; as a screenshot has no system
cursor and the game's drawn pointer follows the real mouse, it draws `Style.cursor_image`'s frame at
the point hovered, at the game's scale.

## The boards' drawings (2026-12-12)

What the original paints into its boards and the port card, drawn again for Grafikk: ny where the
redrawn boards had copied the original's drawing or carried its faded picture as shading (the
"Kept inside a redrawn board" rows of `notes/ny_classic_left.md`). Since 2026-12-30 (issue #18) what the original presses into
its paper is built and rendered after it in the board's own pixels, so that every arrow, number and picture the
game draws lies where it does on the original's. The tools are in
`tools/comfyui/boards_art/` (`.gdignore`; the masters in `render/` are git-ignored, the pieces the
boards read in `pieces/` are kept):

- `objects_render.py` (Blender) builds what stands in the paper, a pixel of the board a unit: the castle, the factory, the
  holds, the shelf, the cabinet, the kontor button's houses, the statement's coins, the parrot and the book's inkwell. Its
  wood is `vellum.py`'s, its stone, rubble, tiles and coins are made by `make_art.py`.
- `art_render.py` (Blender) renders the card's yard and the harbour, which are scenes with a light of their own.
- `make_art.py` (OpenCV) makes the pictures from the masters; `pressed()` gives what stands in the paper its dark edge and
  the light on its rim. It also draws a strange fleet's planked stern (`hull()`).
- **The port card** (`Style.art` draws both in the original's place; no code changed):
  - `assets/map/ny/x4/card_kontor.png` (57 x 54): the original's three houses in its own pixels, a tall one with its gable to
    us and rows of two windows, a lower one on the left whose roof falls the same way and a low one on the right,
    of grey-brown stone under red tiles.
  - `assets/map/ny/x4/card_yard.png` (two frames of 54 x 38), built again on 2026-12-28 in the original's own
    pixels (`yard_at` puts a part on a frame pixel at a depth of its own, so the light and the
    shadows are true): a patch of sand, the scaffold's posts behind the ship and before her, the front ones on
    slanting feet; frame 0 a hull in frame, round ribs under a thin rail, the near ones bellying to the left
    and the far ones to the right, and a great curved stem; frame 1 a plain round-sided hull with a dark
    stem, three masts with one long spar across them, a gaff aft and the bowsprit with its stay
    (the port card shows frame 1 while a finished hull waits, FUN_000d1f90). The yard list's sketch
    (`pieces/ships_yard.png`) is frame 1 again. The ones before were a planked hull with upright ribs on keel blocks,
    low and dark on the card, and the Tripo galleon bare of sails. The sand fades out at its edge. There is
    no dark line: round the ribs it read as a black cage at this size.
- **The boards** (`dialogs_ny.py` and the battle's `boards_ny.py` lay the pieces on, by two keys of
  `dialogs_ny.json` and `boards_ny.json`):
  - `"drawn": [path, x, y, w, h]`, a picture laid over the rect (units) under the board's frames and
    planks, or over the frames with a sixth field `"over"`;
  - `"washes": [path, x, y, w, h]`, a shading picture over the whole board (16-bit BGR PNG at any
    scale, 32768 the paper unchanged) multiplied into the rect and faded out at its edges.
  - The fort board (`dialogs/ny/x4/fort_board.png`, and the same picture `battle/ny/x4/fort_hold.png`): two square towers with
    their heads, the wall between them, the gable with its two windows behind, and three rooms for the men, the shot and
    the guns.
  - The factory board (`dialogs/ny/x4/factory.png`): the long stone hall with its raised middle, its red eaves, its small
    windows and its room for what it makes.
  - The holds (`map/ny/x4/fleet_hold_own.png`, `harbor/ny/x4/fleet_hold.png`, `battle/ny/x4/hold.png`): two beams with a room
    under each, the lower one round as a hull is; a strange fleet's (`map/ny/x4/fleet_hold.png`) its planked stern.
  - The port card's lower half (`map/ny/x4/harbor_card.png`): the cabinet's three shelves under their two gables.
  - The first help (`ui/ny/x4/first_help.png`, GPANELFH): over its top right corner the original's scarlet macaw leaning
    forward on his branch, built feather by feather (`Feathers`, some 900 of them in their rows along the body, the
    flight feathers in fans), with the bark of the branch and the post that goes into the paper. (A Tripo model from
    2026-12-24 to 2026-12-30.)
  - The arsenal (`harbor/ny/x4/arsenal.png`): a shelf between two beams, and the harbor view's own kontor
    (`assets/harbor/ny/parts/kontor.png`).
  - The yard list (`dialogs/ny/x4/ships.png`): the original's black hull shapes are the shadows of the
    pictures the code lays on them, so they are now the shadows of the redrawn GSHIPS pictures
    (`battle/ny/x4/result_ships.png`, galleon 8 at 28, 57 down to the brig 4 at 37, 212), grown a
    little, cast down and right, soft; the sketch top right is the card's yard frame 1. The black
    flag place under the owner's flag is gone, as the cloth flags carry their own shadow.
  - The Chronik (`chronicle/ny/x4/panel.png`): the globe in its frame is frame 0 of ny's own globe
    film, rendered by the films' `tools/comfyui/films_ny/globe.py` (`make_art.py render globe`), on
    the original's black where the film plays (45, 57). The film turns on a clear background over the
    panel, so a globe of another view would show twice; this one is covered exactly.
  - The statement (`map/ny/x4/finance_panel.png`): the original's still life seen from as high up: a deep chest at the upper
    right, open and full of coins, a tall stack in the middle, 28 coins strewn over the table at the original's places, each
    struck with a cross or a crowned shield, and a thick book on the left, washed in.
  - The battle paper (`battle/ny/x4/intro.jpg`, `results.jpg`, and the fort patches
    `results_fort_left.jpg` and `_right.jpg`, which `boards_ny.py` cuts from the new results): the
    ships after a battle, painted since 2026-12-27 ("The papers' drawings, painted" above), each where BINTRO has it: a great
    ship of the line close on the right under shot-torn sails, a ship bare of sails far off in the middle, a wreck going
    down on the left, a broken mast with its top and crossed yards standing out of the water, guns, beams and a rail awash
    in front. The intro and both pages of the AUSWERTUNG take the one wash.
  - The fleet board (`map/ny/x4/fleet_panel.png`, 2026-12-25, issue #70): the harbour of the original's lower half,
    `art_render.py`'s `harbour`, its camera set from the original's horizon (y 310) and waterlines (345 and 331): the
    galleon with bare yards on the right, the fluyt nearly end on in the middle, both with shrouds built in code, a
    timber pier with somebody on it, a bush and a low wooded shore. The figure is a reading of a pale patch on the
    original's pier. Its wash is `make_art.toned()`, not the matched one below, which hollowed the hulls out. **The
    game never shows this drawing**: the hold, the port's card or the fort's board lies over all of it on every state of
    the fleet and port cards, in both looks (measured with the board painted pink, `.shots/check_fleet_pink.gd`).
- **The washes**: each is its picture's own light, drawn together to a faint range (`finance()`, `toned()`), the shadows
  warmed (blue taken down more than red), coming up out of the bare paper towards the edges (`out_of_paper()`).

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $PY tools/comfyui/boards_art/make_art.py render boards            # all masters (~1.5 min), pieces, boards, comparisons
    $PY tools/comfyui/boards_art/make_art.py render castle boards     # one master again
    $PY tools/comfyui/boards_art/make_art.py                                  # the card and the pieces from the masters there are
    OBJECTS_SAMPLES=32 $PY tools/comfyui/boards_art/make_art.py render castle   # a quick look

`boards` rebuilds the nine boards (`fort_board`, `arsenal`, `factory`, `ships`, `chronicle`,
`finance_panel`; the battle's `fort_hold`, `intro`, `results` and the fort patches) and writes
`.shots/boards_art/<board>.png` (the original at the new one's scale beside it) and `sheet.jpg`.
`.shots/check_boards_art_ny.gd` shoots the port card (the yard idle and with a finished hull), the
statement, the Chronik, the arsenal, the fort board, the yard list and a factory board in both looks
into `.shots/boards_art/game/`; `.shots/check_battle_ny.gd` (run once per look) the pre-battle screens
and the AUSWERTUNG, copied there as `battle_*`; `.shots/boards_art_game_sheet.py` pairs them
(`<name>-pair.jpg`, `game_sheet.jpg`).

## The mission pictures (2026-12-12, 2026-12-29)

The mission letter's 21 pictures (GMPICS, `assets/map/mission_pictures.png`, 240 x 144 each, seven to
a row) drawn again for Grafikk: ny, each after the original's subject and composition. The sheet is
`assets/map/ny/x4/mission_pictures.jpg` (6720 x 1728, four times the original, a JPEG as `events.jpg`);
`Style.art` finds it beside the original and draws it at 1680 x 432, so `mission_board.gd`'s
`Style.sheet_region(..., 7)` regions land on the same pictures and nothing in `src/` changed.

All were low-poly scenes first (2026-12-12); the eleven with people and fire were painted on 2026-12-27
(issue #89). All 21 were rendered anew on 2026-12-29 in the look the owner chose for the town views
("rendered", issue #13): the original's things at the original's places, in worn wood, stone, canvas and
paper, under a sky of real clouds. The pictures by keyword (`mission_board.gd` `PICTURES`):

| # | Keyword | The new picture |
|---|---|---|
| 1 | ware | Goods on deck in the sails' shade: casks and marked crates round the mast, the shrouds' shadow on the sunlit planks, the rail against the sky, the stern house with its windows on the right |
| 2 | eskort | Five ships under full sail on open sea, two brigs, a frigate nearest, a corvette and a brig bow on, under the cumulus sky |
| 3 | kapern | A two-master burning on the left, her sails in tatters under black smoke; a great ship bow on in the middle, hit, fire on her deck and splinters flying from her side; a third broadside on the right, two white pennants, her row of gun ports firing |
| 4 | flotte | A galleon close on the left, her sails half in shade, another close on the right with her two rows of guns, three ships far off between them |
| 5 | hafen | Five ships sailing in on a town seen from above: red roofs to the horizon, a castle on the shore, a quay on posts, a sandy beach |
| 6 | pirat | The wanted bill close on the right, its top rolled and nailed, the pirate on it drawn in lines like an engraving over writing nobody can read; a small copy on a board at the left edge, a ship's stern above it, a ship under sail beyond the rail, a cask |
| 7 | mann | The captain on the quay: a wide black hat, a grey-green coat with golden epaulettes, blue breeches, one hand on his hip, the other on a rapier that stands on its point |
| 8 | frau | The lady: blond curls, a blue necklace, a golden-brown gown under a light blue satin overskirt with dark ruffles, long white gloves, a brown pleated fan |
| 9 | gruppe | Two musketeers in green, a man in a blue shirt and a young one behind them, a sailor in a striped shirt with his arms crossed by the casks |
| 10 | dokument | A sealed scroll across a red table, a blue inkwell with its quill, rolled maps behind, a torn chart in its shadow (a coastline made by noise) |
| 11 | geld | Silver and gold coins strewn and stacked on the table, an open iron-bound strongbox full of them, rolled maps |
| 12 | schatz | A dark treasure room: a black figure before a moon and a man with a shield on a bridge, both in gilt frames, a marble bust on a column, a bronze shield, a helmet, chests, scrolls, a ship model, a chart |
| 13 | schiff | A brig under full sail, three quarters on, bow to the lower left |
| 14 | werft | The bare hull on the slip, its sails furled on the yards, a row of posts with shores along it, casks and crates on the piers |
| 15 | ausbau | A grey fort going up on a dark bare hill: two round towers, a gate, the curtain wall, six scaffolds, one fallen in a heap, torn storm cloud |
| 16 | gebaeude | Three tall houses, yellow, green and rose, with wings, arched windows and low red roofs on rough grass, two chimneys smoking, the fort and its scaffolds far off between them |
| 17 | ausruestung | Eight soldiers in green in a row behind four ship's guns, two lying casks on the left, the ship's sails dull violet |
| 18 | moral | Black against a red evening: the mast, its top and the yard, the hanged man, the big man from behind with his arm thrown up, others with a sword, a halberd, a spear and a sickle |
| 19 | brandwerft | Picture 14 on fire: flames along the deck and on both piers, grey smoke before the sky |
| 20 | brandprod | A burnt works at dusk: a charred wall and a high fire on the left, timber frames with cross braces, a lattice tower, beams on the ground, long violet-grey clouds |
| 21 | brandfestung | The fort's yard through its broken wall: beams across the wall on the left, a snapped stone beam on the right, a round tower with a gallery, the shell of a burnt house, fallen timbers with a fire, two spills of rubble |

The tools are in `tools/comfyui/missions_ny/` (it has a `.gdignore`; `render/` is git-ignored):

- `missions_scenes.py` (Blender, on the GPU) renders the pictures as `render/mission_<n>.png` at 1920 x 1152,
  72 samples. It holds the ten without people or fire (20 to 60 s each) and what all share. A thing's place is
  given as the point of the original's picture it stands on (`view`, `spot`, `tall`). Its parts are in
  `tools/blender/`: `open_sea.py` (a wind sea made from a wave spectrum, wakes, the sky behind it), `sail_ships.py`
  (brig, corvette and frigate built in code, the galleon and the fluyt on Tripo's textured hulls from
  `films_ny/models/`, all rigged and set in code), `picture_surfaces.py` (stone, planks, parchment, metal, land) and the
  town views' `town_buildings.py` and `town_surfaces.py`. `MISSIONS_SAMPLES` and `MISSIONS_SCALE` give a quick look.
- `missions_fire.py` has the yard, the sea fight and what burns (3, 14, 19, 20, 21). Fire and smoke are volumes:
  `flame` a tongue of light, `plume` smoke that the wind takes. Their grids are made with numpy and written as
  OpenVDB (`render/grids/`), and the material only shows them: the same shapes from noise nodes in the shader
  took the GPU down (Metal gives up on a too long command). They take one minute (21) to twelve (19). Blender
  keeps a grid by its path, so each has a name of its own.
- `missions_quay.py` has the people and the wanted bill (6, 7, 8, 9, 17, 18). 6 to 9 and 17 stand on one quay before one
  ship, as the original's do (`quay`). The five figures are Tripo's, made from words in the Studio on 2026-12-29
  (`models/`, taken down by `tools/blender/slim_glb.py`): the captain, the lady, a musketeer, a sailor and a man in
  blue; their clothes are dyed to the original's colours in the material. The young one in 9 is the man in blue
  again; the crowd of 18 is the same figures in black, its leader, the swordsman and the raised arms built in code (`flesh`). The pirate on the bill is the icons' (`icons/things/pirate.glb`),
  rendered in grey and drawn in lines (`likeness`, `engraved`).
- `sky.py` (Blender) rendered `sky_day.jpg`, the clouds behind every picture under a day sky, and the red evening of 18: volumes, about seven minutes.
- `people.py` builds figures in code (faceted limbs, a coat or a gown swept round the body, a pose
  given by the hands' and elbows' places); the two paintings in 12 are its.
- The first, low-poly kit (`missions_render.py`) and the painted eleven of 2026-12-27 (`missions_sent.py`,
  `missions_paint.py`, `paint/`) are in git at `0dc74b94`. Scenes 2 and 5 are also the battle box's (`events_view.py`).
- The scenes of 18, 20 and 21, the evening sky, the fires and the smoke also stand in the news films, where they move
  (`burn` lays a scene's fire and smoke out again for a moment in time).
- `missions_sheet.py` (OpenCV; `render` first renders) lays the 21 into the sheet and writes
  `.shots/missions_ny/compare.jpg` (each original at 2x above the new one).

      BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
      PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
      $PY tools/comfyui/missions_ny/missions_sheet.py render          # all 21 (half an hour), the sheet, the comparison
      $PY tools/comfyui/missions_ny/missions_sheet.py render 12 13    # two again, then the sheet
      $PY tools/comfyui/missions_ny/missions_sheet.py                 # the sheet from what there is
      $BLENDER -b -P tools/comfyui/missions_ny/missions_scenes.py -- OUTDIR 7   # one picture alone

What still differs: the soldiers in 17 are one man eight times and the musketeers in 9 one man twice; the lady's gown in 8 has short sleeves where the original's leaves her arms bare; the burnt frames
in 20 are lighter than the original's.

`.shots/check_missions_ny.gd` opens the letter in the running game in both looks
(`.shots/missions_ny/board-*.png`) and draws all 21 pictures through the board
(`ingame-*.png`); `tests/mission_pictures_ny.gd` checks the sheet's size and regions, that every
picture is drawn and none is the original's, and that classic keeps the original sheet.

## The news films (2026-12-12, rendered anew 2026-12-29)

The large news board's films (`NewsBox`, 240 × 144 at +31, +67) are ny's own in "Grafikk: ny":
ESCRA01..10 with ESCRA06A..E, ESCRB01..04 and 06, and ESCRC01..07, 26 films. `FilmStrip.path_for`
plays `assets_hd/video/ny/<film>.ogv` while ny is on. The small board's ESCRD01..15, 17 and 19..21
(19 films, 120 × 80, a sailor saluting and talking in his cabin, or calling through his hands on deck)
are ny's own since 2026-12-24 and made anew on 2026-12-29 (`sailor_films.py`, at the end). The
tools, the commands and a table of every film are in `tools/comfyui/news_ny/README.md`.

- Each film keeps its original's frame count, rate and size (`src/data/films_ny.json`), so its sound and the
  board's layout stay right; the frames are three times the original's size (720 × 432, Ogg Theora).
- They are played once and hold their last frame. Ny's have no ring frame: where the original ends
  on one (ESCRA03, ESCRA06B, ESCRC01..07), ny's last frame goes on with the film and is the one the
  board holds (`FilmStrip.NY_RING_FILMS` leaves them out).
- `news_films.py` (Blender) renders the 18 scenes of ESCRA and ESCRB after the originals' subjects, compositions, light and
  motion, in the look of the mission pictures and the town views (issue #13): with their kits, a sea whose waves roll, ships
  rigged in code, fire and smoke as volumes, and people, skeletons and shrouds grown in code (`tools/blender/bodies.py`).
  Where an original's camera moves, ours goes its way, fitted to points followed through its frames; heads, fists and weapons
  of the mob, the lightning and the glints of the gold are at the original's frames. It costs no Tripo credits.
- `telescope.py` (OpenCV) makes ESCRC01..07, the harbour seen through a spyglass. The originals pan
  the town's own MBACK picture behind a moving circle (measured: the land at 0.305 of its size
  moving 5.29 MBACK pixels a frame, the circle 130 across moving 1.96 a frame); ny's pans the town
  views' render of the same ground the same way (`assets/town/ny/views/`, sets 4 and 5 drawing sets
  0's and 3's, as the town does).
- `news_pack.py` packs them and writes the comparison sheets, the original above ny at six points of
  each film: `.shots/news_ny/<film>.jpg`, `all.jpg` and `sailor.jpg` with every film's middle frame.
- `sailor_model.py`, `sailor_sets.py` and `sailor_films.py` (Blender) make the small board's sailor, since
  2026-12-29 in the look of the others (issue #13): one Tripo model with a skeleton and a mouth made in Blender,
  posed in code before a cabin or a deck built after the originals. When his arm goes up and comes down and which way
  he stands are read off each original's frames; his mouth follows each film's own sound (`voices.json`,
  `vowels.json`), so films that share one picture in the original (02, 07, 10 and
  13; 05 and 06; 17 and 20) each move to their own words.

`tests/films_ny.gd` checks the 45 against the originals (count, rate, size), that they end on a real
last frame, that a news board in ny holds it, and that the classic look keeps the original's.

## The shipyard's workers (2026-12-29)

The two workers that stand in a row on the yard list's planks (HICONS, `assets/harbor/workers.png`, 11 x 22 each) for
Grafikk: ny, in `tools/comfyui/workers_ny/`. No Tripo model:

- `workers_render.py` (Blender) grows them with the news films' clay (`tools/blender/bodies.py`), each part at its place
  in the original's own pixels: the master in a blue jacket, white trousers and a three-cornered hat, and the
  workman, who counts for two, with a grey cap, long dark hair, a grey-brown jacket and brown trousers. Both have the red
  belt with its gold buckle and black boots.
- `make_workers.py` lays them into `assets/harbor/ny/x4/workers.png`, their soles on the row's bar as the original's,
  with a thin dark line, which the original has too: the brown one would be lost on the brown plank without it.

      PYTHON -I tools/comfyui/workers_ny/make_workers.py render

The help's picture of the yard list (`werft`) shows them: `tools/help_shots.gd -- LANGUAGE only=werft`.

## The storm's lightning (2026-12-29)

The bolts that flash over the harbor in a storm (GANIM chunk 0, `assets/harbor/bolts.png`, four frames of 31 x 73) and over
the fleet card's view (chunk 1, `assets/map/view_bolts.png`, 16 x 24) for Grafikk: ny, drawn in code by
`tools/comfyui/bolts_ny/make_bolts.py`. Where each stroke runs, forks and ends is the original's, given as points in its
pixels; between them the thread is broken up finer, white and thicker in the stem, bluer and thinning out in the
branches, with a violet glow. `StormBolts` shows them as it shows the original's: 20 a second, at the same places.

    PYTHON -I tools/comfyui/bolts_ny/make_bolts.py      # both sheets, and .shots/bolts/: the original over the new

## The birds (2026-12-29)

The birds over the harbor and over the boards' view in fair weather (1.3's `0xcdb10`, up to seven dark pixels each) are
gulls in Grafikk: ny, from one sheet drawn in code by `tools/comfyui/birds_ny/make_gull.py`: `assets/ui/ny/gull.png`,
768 x 48, eight steps of a wing beat from the original's one form (wings up) to its other (wings down), twelve times the
original's pixel. `PixelBirds` steps its birds as before and lays the gull on them: it glides over the quarter second in
which the original's jumps a pixel, and grows and shrinks as the pixels are more or fewer. The sheet is drawn at an eighth
of its size and less, so its `.import` has mipmaps on.

    PYTHON -I tools/comfyui/birds_ny/make_gull.py       # the sheet, and .shots/birds/gull.png: enlarged on a sky

## The Chronik's pictures (2026-12-30)

The seventeen engravings and portraits of the Chronik (`assets/chronicle/pics.png`, 98 x 97 each) are
`assets/chronicle/ny/x4/pics.png` in Grafikk: ny, taken from public scans of the same works on Wikimedia Commons, cut where
the original cut them and given its browns. Nine are the same picture as the original's, four are the nearest of their kind,
and four are drawn or rendered in code (the potato, the tobacco, the barometers, the microscope). No Tripo model. The list
with every source and licence, the tools and the commands are in `tools/comfyui/chronicle_ny/README.md`.

## The town's pennant (2026-12-12)

The pennant the town puts on each free lot once a build button is pressed, and over a ruin (frame 60
of every lot sheet, `Plots.FLAG_FRAME`; the same in all 70), is drawn for Grafikk: ny as
`assets/town/ny/x4/pennant.png` (252 x 216, the lot cell at four times its size). `Plots._pennant`
takes it in ny through `Style.art("res://assets/town/pennant.png")`, which finds it under `ny/x4/` and
draws it at 63 x 54 in the cell's place; the classic look keeps the sheet's frame. No Tripo: it is
built in code by `tools/comfyui/town/pennant.py` (Blender):

- an eight-sided pole of warm brown wood with a small cap, its foot and top on the original's rows
  (x 29, y 46.5 and 7 of the cell), the camera orthographic and 16 degrees down, the middle of the
  town views' slants (a pole stands the same at all of them);
- the cloth, its top and foot traced from the frame's outline row by row (`CLOTH_TOP`, `CLOTH_FOOT`:
  12 deep at the pole, sagging to 15, its tail curling up to a point 23 to the right), mid grey, with
  two folds in depth so its facets catch the light in bands as the original's folds;
- a tuft of faceted grass blades round the foot;
- lit as the view's factories were until 2026-12-28 (the sun 80 degrees from the line of sight and 50 up,
  energy 3.9, sky 0.6; in their lower sun of now its shadow would run out of the lot's cell), its shadow on the ground at their strength (40 %).

Over a rendered view a ruin's pennant stands on the ruin's lot, where a free lot's stands, not at the
burnt factory's corner (the burnt factory stands larger at the view's slant). `tests/town_pennant.gd`
checks both looks' pennants and where the ruin's stands.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/comfyui/town/pennant.py   # ~5 s
