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
in `assets/harbor/ny/harbor.png` that the Blender harbor reads as that type (and that
`Harbor.PICTURE_FALLBACK` now gives that type when it is for sale): the long one with gun ports is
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
4. `Godot --headless --path . --import`. The Blender-only GLBs (the lower pier, its hulls, the harbor
   town) stand in `tools/blender/models/`, which has a `.gdignore`, so the import leaves them alone.

In the game `HarborScene._hoist` puts the owner's flag, cut from the boards' small flags
(`HarborScene.flag_picture`), on the model's highest masthead. About 80 credits a ship in all.

## The harbor picture without its pier ships

`assets/harbor/ny/harbor_bare.png` is the user's picture with the five ships at its piers taken out,
so the game can draw the hulls for sale in 3D there (`Harbor.BACKDROP_BARE`). Tripo's image-to-image
(banana_pro, 15 credits) was asked to remove the five pier ships and keep all else; its answer came
back as a 2048 square in a different framing, so it was lined up on the original with SIFT matches and
a similarity transform (OpenCV, 205 inliers, scale 0.49), and only the sea (the original's blue,
closed, both pier zones added, grown 4 px into the sand) was taken from it, colour-matched to the
original along its inner edge and feathered by 3 px.

2026-12-25 (issue #68): the answer had been laid 10 to 20 pixels too low, and took a strip of the land
along the shore with it, in greyer colours: a vertical step left of the yard, a second, grey beach under
the first (also in the right wing, which was painted on from it), a doubled cow and crate, and the yard's
posts without their tops. `mend_shore.py` mends it without credits:

    PYTHON -I tools/comfyui/mend_shore.py
    PYTHON -I tools/comfyui/painted/make_b.py tools/comfyui/painted
    PYTHON -I tools/comfyui/fort_sizes.py patches
    PYTHON -I tools/comfyui/storm_compose.py

The piers and the waterline stay where they were, as the hulls, the wings and the storm go by them. The
land is the user's own again, its beaches stretched down to that waterline; round the piers the painter's
sand takes the user's colours. The yard's `none` and `idle` are the mended picture with only what differs
painted in (`none` has no painter's pixels left). The pictures as they were are `refs/harbor_bare_with_seam.png`
and `refs/wide_right_with_seam.png`: what was painted over them (the forts, the storm) is still lined up
on those, and then laid on the mended ones.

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

The town screen uses `factory_<a|b><1-3>.glb` when it is there (`TownScene.tripo_factory`); `factory_a1` was made with `make_assets.py` in one go and is in (`.shots/check_tripo_town.gd` shoots a town of them). In the harbor, over the bare picture (which has its castle taken out
too, by banana2) `HarborScene._picture_fort` draws `fort.glb` where the picture drew the castle, cut by
height for the damage stages (`FORT_STAGE_LEFT`), in the builder's scaffolding while it is built, a
charred stump that smokes when in ruins. `.shots/check_tripo_fort.gd` shoots every look.

## The rest of the port (2026-11-20)

`make_assets.py` made the kontor, market, yard and the other five factories in one run (380
credits, the factories capped at their mills' height, `FACTORY_HEIGHT`). The yard's redraw drew the
picture's sand square as a tan block, which the converter drops (`drop=`, everything standing on the
footprint of the large faces of that colour). The bare picture has its yard taken out too (a third
banana2 edit, the sand square kept; the previous one is `refs/harbor_bare_with_yard.png`), and
`HarborScene._picture_yard` draws the model there in its three states. `.shots/check_tripo_fort.gd`
shoots the yard's states after the fort's; `.shots/check_tripo_town.gd` a town of every factory.

The bare picture has its kontor taken out as well (a fourth banana2 edit; the previous picture is
`refs/harbor_bare_with_kontor.png`). That edit came back stretched to a square, unevenly (0.497
across, 0.376 down): a similarity fit fails on it, so it was lined up with a homography
(`cv2.findHomography`, RANSAC). `HarborScene._picture_kontor` draws `kontor.glb` in its place.

## Painted buildings (2026-11-20, replacing the 3D fort, kontor and yard)

The 3D fort and kontor never matched the user's picture (Tripo's models of thin, tall shapes break up,
and the game's camera is lower than the picture's). So the buildings stay painted: `harbor_bare.png`
is the picture with only its pier ships out, and each other state of the fort and the yard is a patch
of the picture repainted by banana_pro (`paint_patch.py`: crop, repaint, line up with a homography,
set back feathered), in `assets/harbor/ny/yard/` (and `fort/`, whose patches are since 2026-12-25 the
seven sizes of the next section). `Harbor._show_patches` lays the state's patch over the picture; the 3D buildings stay off
(`HarborScene.painted`). Under the mouse the fort, kontor and yard light as the ships do: their
`_lit` twin, a quarter brighter with a thin warm line round the building's solid outline (the user's
pick B of five, `.shots/outline-boxes.png`). `painted/` holds the scripts that traced the outlines
(GrabCut seeded by colour against the emptied picture) and made the lit twins, with the full
pictures of every state in `painted/sources/`:

    PYTHON -I tools/comfyui/painted/make_b.py tools/comfyui/painted

(run from the repo root; the fort's lit twins are `fort_sizes.py`'s own).

## The fort in seven sizes (issue #66, 2026-12-25)

The painted harbor showed one castle at every level. The original picks HFORT1..7 by half the fort's places
(`FUN_00045910`), and so does `Harbor.fort_patch` now: `assets/harbor/ny/fort/N/STATE.png`, with the states
`intact`, `stage1`..`5` (the damage frames), `building` (scaffolding) and `ruin`, `0/building` for a new
fort's site (HFORT0) and `none.png` for the bare hill, each but the last with a `_lit` twin.

- **The user's castle is HFORT5**: a pair of towers at the left, one at the front right, one at the back
  right, the roof on the left. HFORT3 (two towers), 4 (three), 6 (five) and 7 (six, white with gilded tops)
  stand on the same ground plan, so they are edits of it. The wooden 1 and 2 are painted over the kontor's
  renders of them, in a narrower crop: the painter fills about half its frame whatever it is asked.
- **What the painter would not do** is drawn on its input or its answer (`sketch`, `MEND`, `cut_low`): it
  always set fort 3's rear tower back and left the sixth tower of 7 out, and it left the towers' stumps
  standing in the last stage, where HFORT's frame 5 has nothing higher than the walls.
- **The damage** comes four states to a picture, after the original's frames laid out the same way.
- **A patch covers only what differs** from the harbor picture, so the storm's sky stays the storm's.
  The wooden forts and the building site, painted in a narrow crop, keep only themselves and the ground at
  their foot; the hill behind them is `none`'s (`on_the_hill`), as the trees were cut off at the crop's edge.
- The painter's answers are in `refs/fort_sizes/` (Tripo's banana_pro, 15 credits each; the tasks are in
  `tripo_made.json`, which also has the tries that were thrown away: 705 credits in all).

      PYTHON -I tools/comfyui/fort_sizes.py paint       # what is missing in refs/fort_sizes (paid)
      PYTHON -I tools/comfyui/fort_sizes.py states      # the same for the damage (paid)
      PYTHON -I tools/comfyui/fort_sizes.py patches     # the game's files
      PYTHON -I tools/comfyui/fort_sizes.py sheet OUT.jpg

`tests/fort_sizes.gd` goes through every level and state.

## The harbor for wide windows (2026-11-20)

`extend_picture.py` paints `harbor_bare.png` out to both sides, 853 file pixels each (32:9 with the
picture): square steps outwards (the inner half the picture's edge so far, the outer half grey),
three a side, banana_pro, 15 credits a step. A wide input was redrawn from scratch in the editor's
own framing; a square one comes back in the same framing and lines up. `Harbor._show_wings` draws
`wide/left.png` and `wide/right.png` beside the picture; nothing in them is clickable.

2026-12-08: the joins showed a step and a ghost (the user: "the fill isn't perfect", and a dark line
on the right). The blend in `step` copied the neighbour's first 24 columns into each step's edge, so
every join repeated a 24-pixel strip. `extend_picture.seam` now fades the painted half's last three
columns to the neighbour's edge column; `fix_wing_seams.py` mended the harbor's and the town's wings
in place (it works the painted columns back out from the known blend), the harbor's with the bare
picture as it was then (`git show 470c972:assets/harbor/ny/harbor_bare.png`). The wings now lie under
the picture and reach `SideWings.TUCK` in beneath it, so the side strips' dark edge cannot show
through a hairline at the join.

2026-12-25 (issue #69): `even_wings.py` makes the three one picture. Each painted step was 2 to 4 levels
off its neighbour, which stood as faint vertical lines in the sky, the sea and the grass; each now takes
its neighbour's edge, from the picture outwards, the difference spread over the step (a membrane, so
the picture itself is not touched). The left wing's choppy sea is painted anew as the picture's calm
water (`refs/wide_left_sea.jpg`, banana_pro, 15 credits), laid under the land as it was, and fades into
the picture's own between its x 157 and 287, past the last dark facets that had reached in. The far
mountain on the outermost join is mended by hand (`mended_peak`). It rebuilds `harbor_bare.png` and both wings from
`mend_shore.py`'s sources and `refs/wide_left_choppy.png`, so the order is `mend_shore.py`, `even_wings.py`,
`storm_compose.py`.

    PYTHON -I tools/comfyui/even_wings.py paint   # the calm sea, if refs/ lacks it (paid)
    PYTHON -I tools/comfyui/even_wings.py         # the picture and its wings

## The harbor in a storm (issue #24, 2026-12-24)

The owner's choice (2026-12-19): a storm version of the harbor picture, made with Tripo images, shown
when the original shows its stormy picture, with the bolts kept.

- **The repaint** (`storm_picture.py`, through the signed-in `tripo` command line tool, banana_pro, 15
  credits a picture): `harbor_bare.png` as in a storm, then each wing from a crop that already holds a
  strip of the finished storm. The left wing's sea needed a second one. The answers stay in
  `refs/storm_*.png`; a picture already there is skipped.
- **Composing** (`storm_compose.py`): the repaint's sky and sea behind the user's own land, over the
  whole panorama, so nothing steps at a join. The land is the fair picture under one colour change
  fitted to the repaint's.
- **What the game reads** (`Harbor.storm_root`, `Harbor.storm_grade_path`; `Harbor.storm_picture`
  wants the first two):
  - `assets/harbor/ny/storm/harbor_bare.png`, `storm/wide/left.png` and `storm/wide/right.png`, in the
    fair pictures' sizes;
  - `src/data/harbor_storm.json`, the fitted colour change, `{"rows": [[r], [g], [b]], "offset": [r,
    g, b]}` (out = rows · colour + offset, colours 0..1). It goes through
    `src/view/ui/storm_grade.gdshader` over everything drawn on the picture: the fort's patches, their
    lit twins, `kontor_lit.png` and the fleet groups. The 3D hulls over the picture dim with
    `HarborScene.set_weather("b")`;
  - `storm/yard/*.png`, the yard's patches: their cove shows the sea, so they have twins of their own,
    already in the storm's colours (`Harbor.patch_look`).
- **When it shows:** with the weather letter "b" (`Harbor._weather_letter`, from `Balance.STORM_LEVEL`
  up). The harbor's refresh switches when the weather changes with it open, and `picture_paths`
  prefetches the storm's three pictures in a storm. tests/harbor_storm.gd covers it;
  `.shots/check_storm_ny.gd` shoots it.

    PYTHON -I tools/comfyui/storm_picture.py      # the repaints that are missing (paid)
    PYTHON -I tools/comfyui/storm_compose.py      # the storm's pictures and the colour change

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
| `battle/ships/models/dolphin`, `shark`, `fish`, `kraken_head` | the battle's sea life |
| `map_markers/models/fort_1`, `2`, `4`, `5`, `house_a`..`c`, `church` | `town_models.py`: the boards' view, the kontor's fort button, the book's harbor |
| `book_ny/models/captain` | the book's first page |
| `menu_ny/models/captain` | the credits |
| `icons/small/models/handshake` | the treaty board's cooperation symbol |
| `news_ny/models/sailor` | the small news board's films |
| `first_help/models/parrot` | the first help's board |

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

## Town views built in 3D (test, 2026-12-08)

The question was whether the 70 town views (MBACK: 7 sets x 10 grounds) are better built in 3D than
painted. The test is view 0 (set 0, ground 0: the river with two bridges). `town/views/view00.json`
is its layout traced by eye on the original's 640 x 480 picture (the river from
`tools/comfyui/town/ground.json`, the bridges, roads, fields, the pond and meadow, the forest band, the
towns, the cattle), and `tools/blender/town_view.py` builds it: the ground a grid in the picture's own
space (so the facets are one size on the screen), roads and the river as bands of constant width,
mountains, clouds and trees made in code, the houses, cows and footbridges Tripo models
(`town/tripo/house_a.glb`, `cow.glb`, `bridge.glb`, Tripo Studio text to model, Smart Mesh Nexus
v2). The camera is the one the original's picture implies (the ground's horizon at y 95, from the
river's width near and far and FUN_0007f920's lot sizes: height 10, pitch 14 degrees, 45 degrees
high), so every point of the layout, and every one of the original's lots, lands where the original
has it. The light is the factory sprites'. A render takes about a minute at 1600 x 1200 (Cycles, 64
samples); a wider one shows more ground at the sides, with no painted wings.

In the game since the same day (`Plots.TOWN_VIEWS`, `town_view`): view 0 is
`assets/town/ny/views/view00.png` with `view00_left.png` and `view00_right.png`, one 4096 x 1152 render
(32:9) cut by `town/slice_view.py` into the 4:3 picture and its wings, so the joins cannot show. Towns 0
and 40 draw it (set 4's ground 0 is set 0's with small changes, its lots on the same fields; Lima and
Leskari are town 40), with the original's own lots (towns.json, unspread) in place of `TOWN_SLOTS`.
The props are seven Tripo models (Tripo Studio text to model, Smart Mesh Nexus v2): three house kinds
(`house_a`, half-timbered `house_b`, long `house_c`), `cow`, `horse`, `bridge` and `tree_round`, toned
in the scene (`tone`: the tree's lime deepened, the roofs turned from magenta towards crimson).
`.shots/check_town_view_game.gd` shoots Lima's town in each colour.

More detail the same day, at the user's wish: six more Tripo props (`church`, `haystack`, `cart`,
`sheep`, `bush`, `boat`; the builder uses each when its file is there, `maybe_model`), and details
made in code: fences on one side of three roads (`fence_roads`), furrows across the ploughed fields
(each field its own way, not under a meadow laid over it), reeds along the river and round the pond,
rocks, and people on the roads. Nothing is put on the original's lots of the towns that draw the view
(`lot_towns`, `clear_of_lots`: each lot's half width kept clear; people and carts on the roads keep
only its inner half clear, as the roads run between lots). A render is now about 90 s at 4096 x 1152.

    B=/Applications/Blender.app/Contents/MacOS/Blender
    $B -b -P tools/blender/town_view.py -- tools/comfyui/town/views/view00.json tools/comfyui/town/tripo .shots/townview/v0_wide.png width=4096 height=1152
    PYTHON -I tools/comfyui/town/slice_view.py .shots/townview/v0_wide.png assets/town/ny/views/view00

The houses, churches and bridges are built in code since 2026-12-11 (`tools/blender/town_buildings.py`),
after the user found the Tripo houses' roofs wrong, the cities too alike with too many churches, and the
bridges unlike the original's. As the original's MBACK: pale stone or half-timbered houses of one to three
storeys under steep warm red roofs in rows of tiles (its roof pixels run R:G:B about 76:24:20, green a
little above blue, so not the Tripo roofs' crimson), a chimney each; the cities and towns of forty houses
or more add tall stepped-gable town houses (stone or brick), long halls with a turret, and towers with
copper or slate spires (`city_set`), with a church in a few hundred buildings (`church_share` 0.004 in
`looks/s1.json`); the bridges are wooden footbridges as long as the crossing, a ramp up from each bank to
a level span on X-braced trestles, rails on both sides. `Blender -b -P tools/blender/town_buildings.py --
OUT.png` renders the whole set in a row under the view's light. The woods are planted thicker
(`FOREST_THICK` 5 times the layout's forest density, `GROVE_THICK` 6 for a grove of conifers, a wood,
`ROUND_GROVE_THICK` 2 for round trees scattered in a field; a look may set its own) and by how much of
the picture a tree covers at its depth (`tree_cover`: a layout's density is per 100 picture pixels where
a tree is 10 pixels across, so near trees are fewer and far ones more, and a wood covers its ground alike
near and far). Nothing tall stands in front of a lot's factory as the game draws it (`hides_lot`: the
factory's box from `Plots.view_factory` in the picture, against each tree's, house's, bush's and
haystack's, when it is nearer), as the game hides a factory's pixels behind anything nearer; a tree of a
wood that would is a clump of low bushes instead, so the wood keeps its undergrowth there. Set 6's look
dots its open grass with bushes and small trees (`scrub` in `looks/s6.json`, as its original's), and set
2's groves are orchards and vineyards in rows (`orchard`). The Tripo `house_a-c`, `church` and `bridge`
models are no longer used.

The factories over a view meet the original's lot sizes half way since 2026-12-11
(`Plots.view_lot_rule`, `VIEW_LOT_RULE` 0.5): the original sizes a lot by its picture y
(`lot_percent`), so its far lots are larger than true perspective (by 25 % at y 150) and its near ones
smaller (by 30 % at y 440); a factory is drawn at the square root of that against perspective (the two
agreeing at y 250), and `town_view.py`'s `hides_lot` sizes its boxes the same way.

The factories over a rendered view (2026-12-08) are the same two models rendered again at the view
camera's slants (11, 16, 21 and 26 degrees, one scale, `factory_sprite.py ortho=4.0`, which also writes
where the model's base middle falls), made into sprites by `town/make_factories.py view`
(`assets/town/ny/factory/view/`, `view.json`). `Plots.view_factory` picks the slant nearest the
camera's line to the lot, sizes the sprite by its depth (2 world units across, by the lot's class) and
stands its base middle 0.8 behind the lot's point, through the view's own camera (`view_ground`,
`view_picture`, the numbers of `town_view.py`).

More views (2026-12-08): ground 1 (`views/view01.json`: the big pond, the river with two bridges, the
cattle's paddock) and ground 2 (`views/view02.json`: the boot-shaped field, the pale field with
conifers, the meadow), each for its set 0 and set 4 towns. The builder takes layouts without a river,
pond or animals now, draws explicit `fences` and `tree_lines`, and draws the road fences it used to
build and drop (view 0 rendered again with them). Every ground is used by about 40 ports over the
eleven maps; sets 0 and 4 go first as they share view 0's mountains (`.shots/list_towns.gd` counts
them). `.shots/check_town_view_game.gd -- town=N` shoots Lima drawn with town picture N.

Each view render also writes the depth of its objects (trees, houses, fences, animals, props; not the
ground, water, mountains or sky): `town_view.py` renders it again through a depth material with no
antialiasing, 16-bit over 400 units, and `slice_view.py` packs its 4:3 middle into the red and green
bytes of `views/viewNN_depth.png`. `Plots.VIEW_DEPTH_SHADER` then leaves out a factory's pixels where
the render has something nearer than the factory's front, so the picture's own trees and houses stand in
front of it. The mountains cast no shadow (their foot's shadow drew a dark line across the forest).
Grounds 3 (`view03.json`: the pale field, the crop field, the brown field) and 4 (`view04.json`: open
fields and the meandering river, no roads) are in for their set 0 and set 4 towns; a layout may have no
roads now, and `river_bushes` sets how thick the bushes grow along the river.

All ten grounds are built for sets 0 and 4 (2026-12-08): ground 5 (`view05.json`: the S-shaped river,
the horses grazing free, `horse_fence: false`, `river_trees`) and the open grounds 6 to 9 (no water or
roads; tree belts, villages, the cattle). A zone or grove may be given as `{"blob": [cx, cy, rx, ry]}`,
an irregular patch round a point (`blob` in `town_view.py`), so the tree belts are not boxes.
`Plots.town_view` finds a town's view by its number: ground `t % 10` in `views/viewGG.png` for set 0's
look, `views/sS/viewGG.png` for another set's, set 4 drawing set 0's (`SET_LOOK`).

The other sets' looks (2026-12-08). Set 4 is set 0 and set 5 is set 3 with small changes, so four looks
cover the other fifty towns, each a file in `town/looks/` given to the builder as `look=`: set 1 (a
red-roofed city filling the back to the horizon, larger with distance, `city`; pale grey ground),
set 2 (the sea along the horizon down to picture y 140, `sea_below`, flat water and a sand shore,
vineyards where set 0 has its forest, `vineyards`; sandy ground, turquoise water), sets 3 and 5 (low
green forested hills, `backdrop: hills`; broadleaf woods, `round_share`) and set 6 (a flat broadleaf
horizon, `backdrop: flat`; greener ground). The ground colours follow each set's original ground
against set 0's (measured over its ten pictures). Every look keeps its props off its own towns' lots
(`sets`). `town/render_views.sh [0 1 2 3 6]` renders and cuts every view of the given looks
(set 0's into `views/`, the others into `views/sS/`); all fifty take about an hour.

The views' pictures and wings are JPEG at quality 94 since 2026-12-09 (the user's choice: a quarter of
the PNG's size and alike on the flat facets; all seventy views take 64 MB); the depth maps stay PNG, as
they must be exact. `slice_view.py` writes `viewGG.jpg`, `viewGG_left.jpg`, `viewGG_right.jpg` and
`viewGG_depth.png`. A view's import can come out broken (`valid=false`) when Godot imports a file still
being written: delete its `.import` and import again.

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
2026-12-28; the news films use it still) and the scroll. `icons/commands/icons.json` keeps each prompt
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
from here too. The AUSWERTUNG's whirlpool is in "The battle's boards" below. `chart_sides/table.py` still uses the
first hourglass of `build.py`.

**Icons painted into boards.** Some boards hold these icons as part of the picture (`icons` in `ui/dialogs_ny.json`
and `battle/boards/boards_ny.json`), so they keep the old ones until they are built again. After a change of the arrows,
the controls, the wheel or the armory's icons:

    PYTHON -I tools/comfyui/ui/dialogs_ny.py KIT_DIR arsenal fleet_hold fleet_hold_own fort_board menu_board help_bar
    PYTHON -I tools/comfyui/battle/boards/boards_ny.py KIT_DIR hold fort_hold
    PYTHON -I tools/comfyui/menu_ny/menu_sheets.py arrows

Rendering all the masters takes about 40 s in one Blender run. `.shots/check_icons_commands.gd` shoots
the start menu, the chart's bar with a fleet card open, the ring two thirds round plain and lit, and
the harbor, in Grafikk: ny (`.shots/icons_commands_*.png`).

## The plank and the dialogs (2026-12-11)

The overhaul's wooden plank and every dialog and board in Grafikk: ny, made in Blender and OpenCV
with no Tripo model (no credits). Two tools in `tools/comfyui/ui/`:

- `board_kit.py` (Blender): three low-poly boards, 256 x 32 screen units each, their tops in long
  faceted strips along the grain, chamfered edges and chipped ends, lit from the upper left as the
  banner's rolls are; and a 640 x 480 parchment sheet in large flat facets (grey, coloured later).
  Four pixels a unit. About 50 s.

      Blender -b -P tools/comfyui/ui/board_kit.py -- KIT_DIR

- `dialogs_ny.py` (OpenCV): casts the boards' shadow and stacks them into `assets/ui/ny/plank.png`
  (since 2026-12-28 at 0.84 of the render's light, `PLANK_TONE`: the owner found the words on them hard to
  read, and the original's planks are darker, 86 of 255 in the mean over its boards where ours had 102;
  `.shots/first/plank_measure.py`. The holds and cabinets of boards keep the shade they had)
  (`Style.plank(size, seams, board)`, a nine-slice of any length and height, with a seam laid where the
  original splits a plank between its buttons; `assets/ui/ny/plank_seam.png`), then draws every
  board of `dialogs_ny.json` again in its original's size and layout at four times the pixels into
  `assets/<folder>/ny/x4/<name>.png`, which `Style.art` draws in the original's place. A board is the
  sheet coloured to the banner's paper with straight-sided torn edges, the banner's own rolls (left
  and right, or turned for top and bottom) at the banner's scale, recessed frames where a film or
  picture goes, the plank at each original plank's place, wood shapes of boards for the holds and the
  harbor card's cabinet, the overhaul's low-poly icons where the original paints them into the board
  (the arsenal), and the green gauges drawn at the original's places in its four greens (until
  2026-12-27 they were copied from it; a ny picture holds none of the original's pixels now). The kontor, the transfer and the book
  keep their photo and get new paper, planks and a banner for the title scroll, as half-scale JPEGs. A
  card laid on another board (the port card's lower half, the holds) takes the paper beneath it from
  the same place on the sheet, so the two meet unbroken, and since 2026-12-11 that board's torn edges
  too ("The aged parchment", below).

      PYTHON -I tools/comfyui/ui/dialogs_ny.py KIT_DIR [name ...]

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

- `boards_ny.py` (OpenCV, with `dialogs_ny.py`'s pieces and `board_kit.py`'s KIT_DIR), from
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

      PYTHON -I tools/comfyui/battle/boards/boards_ny.py KIT_DIR [name ...]

- `battle_render.py` (Blender): the masters of the symbols and controls (`icons.json`) into
  `render/`, through the command icons' renderer and builders (`tools/comfyui/icons/commands/`, whose
  anchor, sextants, sword, i, tick (in red), X and wooden arrows BMENUX shares, and whose
  `sextant_and_sword`, `corner_marks` and `quartered_shield` are BMENUX 12, 0 and 2) with the battle's own subjects
  added from `build_battle.py`: the grapple and the ram (both in the
  original's pixels since 2026-12-28), the fort (`castle`, BMENUX 13: four towers round a yard, seen on its
  corner from 40 degrees up as the original's) and the ship (14, the one of the port's button, GCOMMS 4),
  the white flag (`furled_flag` of the command icons since 2026-12-28), the wind rose (its nine frames), the
  computer switch, the truce flags, the speed bar's 22 steps, the boarding sabres (a slim blade, a dark guard, a
  brown grip and a grey bow on the inner side), the selection frame, the chart's ring, the five hulls under sail and
  bare, from the one side and the other, the wreck and the whirlpool (GSHIPS 22, sunk: water turning
  down into its middle, the last of a mast with three torn sails out of it). The hulls are seen from the side, 5
  degrees up, as GSHIPS and TSHIPS draw them (until 2026-12-28 from 14 degrees and turned 22, so they read as
  other ships than the original's). `ship_model` does what that view needs when it is given `wood`: the
  square sails, edge on as the models come, are braced 50 degrees, the hull is pulled to the original's
  brown, bands (`strakes`) follow its side, and the fluyt, whose sails have holes in the model, gets new ones
  (`sails`). `galleon_dress` gives the galleon what the original's has over the Tripo model: third sails, a
  fourth mast, gilt bands at the stern and two rows of gun ports. Without `wood` it is the plain hull the
  book, the mission letter and the boards' drawings use.

      Blender -b -P tools/comfyui/battle/boards/battle_render.py -- tools/comfyui/battle/boards/render [ID ...]

- `events_sent.py` (Blender) and `events_paint.py`: the box's eleven pictures (BEREIGX), painted since
  2026-12-27 (below, "The box's pictures, painted"). `events_render.py` is the scene kit they were
  first built with; the mission letter, the news films, the book and the boards' drawings share it.

- `battle_sheets.py` (OpenCV; `render` first renders the masters) lays the masters into `menu.png`
  (BMENUX, the plain row over the lit, outlined and lit as the command icons are), `result_ships.png`
  (GSHIPS: each hull as long as the original's, the bare hull in its partner's crop and place),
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

### The box's pictures, painted (issue #89, 2026-12-27)

The eleven scenes built in code had stick figures for people and cones for fire. Tripo's
`banana_pro` painted them anew through the signed-in `tripo` command line tool, 15 credits a picture,
165 in all: nine pictures, as BEREIGX has the same one for 4 and 10 and for 7 and 9, and two of them
twice. The mission letter's eleven with people and fire followed the same way ("The mission pictures"
below).

    Blender -b -P tools/comfyui/battle/boards/events_sent.py -- [N ...]
    PYTHON -I tools/comfyui/battle/boards/events_paint.py paint N ...
    PYTHON -I tools/comfyui/battle/boards/events_paint.py compare OUT.jpg

1. `events_sent.py` renders what the painter is shown, at 3:2, a shape it can answer in: a frame of the
   news film or the mission letter's scene with the same subject, or a rough scene laid out there. It is
   our own render with everything where the original has it; the original itself is never sent.
2. `events_paint.py` holds the words for each and keeps the answers in `paint/` as JPEGs. One already
   there is skipped, so a run costs nothing twice; move a file away to have it anew.
3. `tools/comfyui/scene_paint.py` is what both sets share: the call, the style's words, and `finished`,
   which cuts the 5:3 from an answer and mends what was cheaper to mend than to ask for again (its
   docstring lists the ways). `battle_sheets.py` lays the eleven into `events.jpg`.

What the words taught:

- Say that the picture shown is "only a rough block model" and that everything is modelled anew. "As
  in the picture" keeps its blocks, cones and mannequins.
- One large figure comes out well from a block figure; several small ones stay dolls. For those, leave
  the block figures out, say in words where each stands, and show a picture already painted as the
  pattern of how people are made (the crew, 9, after the captain, 7; the soldiers, 17, after the crew).
- A painted picture sent back with "keep it exactly" comes back the same to within a few levels, so one
  background can serve several pictures, and whoever was painted into it can be cut out again, moved
  and mirrored (`stood`).
- "Richly modelled" gives photographic wood and rope. Where that happens, ask for the picture's "own
  look: a simple low-poly 3D render, a few large flat facets", and name what it must not have.
- `refs/captain_half.png` as a second picture shows how a low-poly person is made; say to take nothing
  else from it.
- Leave cone flames out of what is shown if you can; the painter tends to keep them, whatever the words
  say. A fire it made well can be laid over them (`burning`: the decks in 3, the yard in mission 21).
- Name the light. The painter lights everything evenly: silhouettes came out brown and the grey draw
  too bright, and both were darkened afterwards.
- Prompt and style together may be 1800 characters; a longer one is refused and costs nothing.
- A rough scene that already looks finished, tidy bricks and square beams, comes back with them. Two
  answers to scenes seen by one camera lie exactly on each other, so the best of each can be joined
  (`laid`: the ruined fort, mission 21, has the second's walls and the first's beams, tower and gallery).

### The papers' drawings, painted (issue #93, 2026-12-27)

The faded drawings washed into the papers went the same way where the scene built in code was poorest:
the book's captain, galleon, fleet and fort, the battle paper's ships, the hall of fame's cabin and the
pirate behind the credits. Seven pictures, 105 credits, in `tools/comfyui/papers_ny/`.

    Blender -b -P tools/comfyui/papers_ny/papers_sent.py -- [NAME ...]
    PYTHON -I tools/comfyui/papers_ny/papers_paint.py paint NAME ...

- `papers_sent.py` renders the rough scenes, each thing at its place in the original's own pixels (a book
  page, or the 640 x 480 screen). The pirate's is `menu_ny/credits_render.py`'s, laid on green
  (`papers_paint.py sent pirate`), so that the painted one can be cut out again.
- The answers are in `paint/`. Each is laid in by the tool that makes its paper: `book_ny/make_book.py`,
  `boards_art/make_art.py` (`battle()`), `menu_ny/drawings.py wash cabin` and `menu_ny/menu_sheets.py credits`.
- A painting's bare paper is nearly one light. Matched to the original's quantile by quantile its grain came
  out as spots, so the book's match is smoothed (`SMOOTH`); the battle's and the cabin's are drawn together
  between two depths (`toned`), as the harbour's is.

## The battle's seas (2026-12-11)

The 40 battle backgrounds (`assets/battle/back/bbackNN.png`) redrawn as low-poly renders in Blender
from a pixel-exact reading of each original's land, so every coast, island and rock stays where the
battle's own hex grid (`assets/battle/levels.json`) has it; no Tripo model (no credits). Each is
`assets/battle/back/ny/x4/bbackNN.jpg` (2048 x 1536), which `Style.art` draws in the original's place
at its size. `bback41.png` (the developers' hex grid, no level uses it) is not redrawn. The tools,
the reading, the checks and the per-picture tuning are in `tools/comfyui/battle/seas/README.md`;
the comparison sheets (original | new) are `.shots/battle_ny/seas/sheet_*.jpg`, the grid overlays
`grid_NN.jpg` and the in-game shots `ingame_*.png` (`.shots/check_battle_seas_ny.gd`).

## The battle's ships and effects (2026-12-11)

The battle's sprite sheets redrawn as low-poly Blender renders in the originals' frame grids, each
`assets/battle/ny/x4/<name>.png`, drawn by `Style.art` in the original's place at its size:
`ships_0`..`9` (the harbor's five Tripo hulls at the 24 headings, the album the nation's sail colour,
2x), the effects (`sink_0`..`3`, `wreck_0`..`2`, `ram`, `splash`, `blast`, `puff`, `ball`,
`smoke_0`..`5`, `white_flag`), the fort (`fort`: a palisade, a stone castle growing, the pale
fortress, the town given up; six damages each, 4x) and the sea life (`fun_0`..`10`: dolphin, shark,
the kraken taking a ship, rings, the kraken's arms, whale, fish; 4x). The sea life's bodies are Tripo
models (`tools/comfyui/battle/ships/models/`; the dolphin, shark, fish and the kraken's head since
2026-12-24), everything else is built in code. The tools, the fits to the originals and the commands
are in `tools/comfyui/battle/ships/README.md`; the comparison sheets (original | new) are
`.shots/battle_ny/ships/<name>.png` and the in-game shots `game-*-ny.png` beside `game-*-classic.png`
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
- **On the boards** (`FleetView`): the coast, the towns, the forts and the spyglass are painted in the
  painted harbor's look since 2026-12-25 (issue #71, `map_markers/view_paint.py`, by Tripo's banana_pro
  from the original's own strips; the answers are kept in `map_markers/paint/`). The panorama
  (`pans.jpg`) is two pictures, the open sea and the coast, each fair and in a storm; the storm changes
  the sky and the sea alone, as in the original, so its land is the fair day's laid back over it, and
  the calm is the fair day with a third of the water's contrast (0.8 of it at sea). The fair sea was a
  flat blue until 2026-12-28; `breeze` lays the light of the storm painting's facets on it, in the fair
  day's own colours and with the storm's foam painted out, half as much off the coast. The town at its
  seven sizes (`harbors.png`) was built into the coast by the painter, lined up again on what it left alone and cut out where it differs; its cells are the
  window's whole land (175 x 64 at pan x 351, y 0), not PHARBS' 125 x 53, so `FleetView` asks
  `Style.redrawn` where to draw them. The fort (`forts.png`) is the painted harbor's own seven sizes and
  six stages (`fort_sizes.py`) in PFORTS' boxes. The spyglass (`sights.jpg`) is painted after PSIGHT's seven,
  in two steps: all in its place (`sights_drawn`), then in the harbor's facets (`sights`). Rendered, as before: the five hulls broadside with
  their square sails braced (`view_ships.png`, `view_ships_lit.png`, `view_far_ships.png`; below, "The
  ships without a line") and the red
  wind rose with its pale blade (`view_rose.png`, frame 1 north as the original's), its slanting points nearly as long as
  the straight ones.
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
- The view's ships lie in the water: `afloat` in `make_view_sheets.py` adds a broken reflection, a thin
  foam along the waterline, higher at the bow, and a short wake. They need room round the original's
  box, so the cells are 44 x 28 at (-5, -3) and 27 x 17 at (-3, -2) from it (`FleetView.SHIP_NY`,
  `FAR_SHIP_NY`); the widgets keep the original's boxes.
- The kontor's and transfer's ships have a thin foam where the hull meets the water (`foamed` in
  `kontor_ny/kontor_sheets.py`).
- `mm_kit.brace` no longer turns the sails that lie along the ship, which tore the corvette's jib, nor
  anything below `HULL_TOP`: the corvette's pale rail counted as sail and tore her bow. `mm_kit.paint` pulls
  a hull's wood to a brown and gives the sails one even white.
- The view's ships are the ones the kontor and the AUSWERTUNG show (`ship_model` of
  `battle/boards/build_battle.py` with each hull's own arguments in `battle/boards/icons.json`; since the fourth round of
  2026-12-28, "The command and control icons"), so the galleon has her third sails and fourth mast here too.
- The harbor's 3D ships and the sea battle's followed the same day, the owner's choice again from
  variants beside each other (`.shots/ship_line/`, `.shots/check_ship_line.gd`). The harbor's (which had
  had the line since 2026-11-14) have a ring of foam at the waterline in its place (`FOAM_SHADER`,
  `_foam_ring` in `harbor_scene.gd`: round the outline of what the hull has at the water). The
  battle's have their foam from the render; the ships, the sinking films and the wrecks are laid out
  with `line` 0 in `battle/ships/sheets.py`.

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
  - The quill is the chart sides' Tripo inkwell without its tray, the quill leant to the upper left
    and blackened as the original's.
  - Three of the seven page pictures are low-poly scenes after each original, built from the Tripo hulls,
    the town views' buildings and the battle box's scene kit:
    - a harbor with a jetty on piles, two ships moored, a frigate at anchor and a town behind
      (`map_markers/town_models.py`);
    - the object icons' treasure chest from above;
    - a galleon bare of sails on the slip among piles.

    The captain, the galleon, the fleet and the fort are painted since 2026-12-27 ("The papers' drawings,
    painted" above).

      Blender -b -P tools/comfyui/book_ny/book_render.py -- tools/comfyui/book_ny/render [ID ...]

- `make_book.py` (OpenCV) lays the masters into the sheets.
  - The pieces get the command icons' line and shadow, and the lit slider their lit treatment.
  - The pages are washed onto the new book's paper, cut from `infoview.jpg` at the page's place.
    Each page's light is matched quantile by quantile to the original page's, so the pictures stay
    as faint as the originals', spread 1.45 times, faded at the edges and warmed in the shadows.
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
  ships have. The masthead flags of the harbor are cut from the small ones (`HarborScene.FLAG_CLOTH`).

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

- The painted tops. `top_render.py` (Blender) renders the coast and the sea behind the boards in the
  user's harbor picture's look (teal sea in flat facets, a pale sand beach, grass in two greens, dark
  low-poly conifers) into `kontor_ny/tops/` at twice the original's size. The kontor's coast is traced
  by hand from the original's picture and kept where it was, so the seller's flags and the fort stand
  on the land at the left, a sand spit runs out under the fort, and the ships, the status and the
  toolbar lie on the water: the ground is laid out stretched by 1 / sin(elevation) under an
  orthographic camera, so every point at sea level shows at its pixel of the original while land and
  trees stand up from it. The transfer's three seas (TBACK01, 02 at wind 14 and over, 03 under 2;
  `Market.refresh_transfer`) are open water under a perspective camera with no horizon, as the
  originals: blue, grey with white flecks under an overcast sky, and pale and smooth.
  `ui/dialogs_ny.py` takes them through a new `backdrop` key in `dialogs_ny.json` (the kontor and
  tback01..03; the picture laid as the board's base instead of the original's painted one) and lays
  the paper, banner and planks over them as before. Rebuilding every board left the 29 others and the
  plank byte-identical. The kontor's old picture had the seller column's flags baked in; the new one
  has none, the live flags stand on the land.
- The sides and the beach (issue #92, 2026-12-27). In a wide window the two boards had the dark blurred
  strips beside them. `top_render.py` now renders the coast and the seas 32:9 wide, the boards lie on the
  middle, and `wings.py` cuts what is beside them into `assets/dialogs/ny/wide/` and
  `assets/transfer/ny/wide/`, laid by `SideWings` as the harbor's and the towns' wings are. The coast
  beside the original's picture is our own. The beach was pale, and the speed, the fleet's name and the
  date, which lie on it where the original has them, could not be read; it is brown and wet at the water
  now, as the original's shore.
- The ships, `assets/transfer/ny/x4/tships.png` and `tships_lit.png` (TSHIPS, `Style.tships_frame`):
  the harbor's five Tripo hulls under sail from the side, as the AUSWERTUNG's (`battle/boards`,
  `result_ships`; since 2026-12-28, "The battle's boards" above), frames 0-4 facing right (fluyt, corvette, brig, frigate,
  galleon), 5-9 facing left, 10 and 11 the battle boards' wreck; each as long as the original's and
  standing where its keel stands, the canvas lifted to white, with foam at the hull and no line (until
  2026-12-28 the dark one) and no shadow. The lit sheet (the marked ship blinks) is lifted as the
  command icons' lit frame, with a soft warm glow for its line.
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
  chunk 0, all six damage frames): `map_markers/town_models.py`'s Tripo forts since 2026-12-24 (two in
  sandstone, the grey castle growing, the white one with gilt domes, the same seven as the original's;
  the battle keeps its code-built ones) seen as
  the harbor sees its fort, from 16 degrees, the front wall across, lit from the front left, each
  level as wide as the original's frame 0 and standing on its bottom edge; the battle's flames left
  out (the original's ruined frames do not burn). The ny harbor hides these sheets (its picture
  draws the fort), so only the kontor shows them.

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $BLENDER -b -P tools/comfyui/kontor_ny/top_render.py -- [kontor] [tback01] [tback02] [tback03]   # ~1 min each
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR kontor tback01 tback02 tback03
    $PY tools/comfyui/kontor_ny/wings.py                                                             # what lies beside the boards
    $PY tools/comfyui/kontor_ny/kontor_sheets.py render fort    # the masters (~20 s), the forts (~6 min), the sheets

`.shots/kontor_ny/icons_compare.png` has every sheet, the original at 4x over the new one.
`.shots/check_kontor_ny.gd` stages the kontor (an own stone fort, all five hulls and a wreck, a marked
ship, the fort's kontor), the transfer with a second fleet and a ship marked on each side in all
three seas, and the harbor's fort and ship boards, in both looks; `.shots/kontor_ny_sheet.py` puts
them side by side as `.shots/kontor_ny/<name>-pair.png` and `sheet.png`.

## The aged parchment (2026-12-11)

The user, looking at the port card: "The banners and dialogs need some kind of outline or box shadow
and maybe some small texture so they look a bit aged", and the port card's flag had its shadow above
it. One treatment, `tools/comfyui/ui/aged.py`, ages the banner (`Style.banner`) and every board
`dialogs_ny.py` and the battle's `boards_ny.py` draw, so they all read as the same old paper:

- the paper's marks, multiplied into the paper and the rolls: faint fibres, a fine grain, soft clouds,
  a few stains with a darker tide line and rusty foxing spots in loose clusters. They are made once
  over the whole parchment sheet (`board_kit.py`'s, 640 x 480 units) and cut at the paper's own place
  on it, so a card meets the board beneath unbroken;
- wear: the paper browned and darkened towards its torn edges, the most in the notches and corners,
  in a band whose width wanders. A side that is not torn (under a roll, at the picture's border, a
  card's straight side) gets none;
- a thin dark outline (`Style.INK`, a little darker) just outside the sheet, paper and rolls
  together, 0.6 units wide;
- a soft drop shadow, 1.25 units right and 2.5 down, blurred 1.75, laid under each scroll where its
  picture has room (below the torn edges, round the rolls) and faded out before the picture's border.
  On the full-screen boards (the kontor, transfer, book, pre-battle screen and AUSWERTUNG) it falls on
  the photo or the wood. Round the rolls the boards' pictures leave about two units, so the shadow is
  tighter there than under the paper.

Three strengths were shot in the game before choosing (`.shots/aged_ny/options/sheet.png`, before |
light | medium | strong); `aged.STRENGTH` is "medium": the outline and shadow are clear on the busy
chart and the harbor, the marks show on a second look, and the text reads as before. "light" hardly
shows the marks; "strong" makes the foxing busy behind the text. `aged.PRESETS` holds all three.

The banner: `aged.py` (or `dialogs_ny.py` with "banner") writes `assets/ui/ny/banner_aged.png` (the
user's `banner.png` aged, the outline in its file's margin, the wear only between the rolls) and
`banner_shadow.png` (its shadow, `BANNER_SHADOW_PAD` 16 file pixels larger all round). `Style.BANNER`
points at the aged file; `Style.banner` adds the shadow as a nine-slice child drawn behind the banner
(`show_behind_parent`) with the margins grown by the pad, which follows the banner's size, so the
banner and the bar's and title's texts on it stay where they were. The boards' title banners (the
kontor, transfer, AUSWERTUNG) are the same aged banner over the same shadow (`banner_piece`).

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

The fleet card's scroll and those cut from it had their paper from x 9.5 while the planks and the hull
began at 10 to 13, so the hold lay on the paper's edge (the original's paper begins at 0). Since
2026-12-28 `scroll` and `insets` in the specs set the paper from x 4 and the planks and the hull begin
at 12, with 8 units of paper to their left.

The flag places: the port card, fleet card, short port card, harbor's fleet board and battle panel
kept the original's black flag place, the treaty board its four, and the factory board the
original's pixel flag; the live flags are drawn over them, and as the new cloth flags carry their own
line and shadow the old ones showed as a dark band beside them. They are no longer copied.

The planks keep their own shadow and are not aged (rebuilt byte-identical).

The rolls: the banner's roll with its shaded fold is about 30 units wide where the originals' are
about 20, which only matters where the code draws close to it: the object list's flags (at x 24) lay
on the fold. That board's rolls are narrowed to 0.68 of their width (`"roll_across"` in
`dialogs_ny.json`, the knobs keeping their height), so the flags stand on the paper as in the
original (`.shots/aged_ny/object_list.png`, classic | ny).

    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR               # the plank, the banner and every board, ~2 min
    $PY tools/comfyui/battle/boards/boards_ny.py KIT_DIR     # the battle's boards, ~20 s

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
  - `back.jpg` and `back2.jpg` (DBACK1 and 2): the wood under a torn sheet, the fight on
    the beach and the pirate washed into it ("The menu's drawings" below), the title, the nine menu
    planks (the ninth, which the code copied from the eighth on the original, is drawn, and the code
    draws the copy only in the classic look) and the four nation planks; DBACK2 adds the settings'
    scroll at (280, 266).
  - `board.png` (the new game board, DPANEL 0): a scroll with the player, goal, level, map, amount
    and year planks, the arrows the original paints on them (the overhaul's arrows, frames 2 and 3),
    a recessed frame for the map and the tick and cross plank. The original is opaque, its corners
    painted with the menu behind; this one keeps the room round the scroll transparent (`"transparent"`),
    and the menu leaves out its flags and settings while it is open in ny, as the opaque board hid them.
  - `disk.png` (loading and saving), `sound.png` (the sound board; the settings board, whole since 2026-12-18
    when it took five rows; the online board), and `hall.jpg` (the hall of fame: the cabin washed into the paper, the title).
- The menu's drawings (2026-12-25, issue #67; `tools/comfyui/menu_ny/drawings.py`): the beach fight with the
  pirate, and the cabin. Until then `faded()` carried the original's over, blurred. The cabin is our own since
  2026-12-27 (issue #93, "The papers' drawings, painted" above): the great cabin with its five stern windows, a chart
  table, a carved chair and a globe. The first had been painted after the original's, line by line, and is gone. The
  beach was sent to Tripo's `banana_pro` as the original has it, its title, planks and flags painted out and its contrast raised, beside the credits'
  captain for the look; the answers are in `menu_ny/paint/` (two pictures, 30 credits). The painter filled in
  what the planks hide: the three big pirates whose boots show under the flags, and the drummer. Its first beach
  gave the crouching pirate a third arm, so that was painted out and sent back (`MEND`), and the pit it then dug
  in the sand is smoothed over (`levelled()`). `wash` makes `menu_ny/washes/*.png`: the picture's light drawn
  together to a faint range (`WASH`'s `depth`, set by eye beside the original), with `make_art.py`'s ink lines
  and warmth, fading out towards the sheet's edges. In `dialogs_ny.json` they are `washes` with a sixth field
  `"sheet"`: washed into the first sheet, under the title and the settings' scroll.
- The credits (`tools/comfyui/menu_ny/`): `credits_render.py` (Blender) sets a Tripo captain after the
  original's painted half figure (`menu_ny/models/captain.glb`, 2026-12-24: a wide hat, long hair, a
  moustache, a sword upright in his left fist) in the middle under the title, the cannon before him with
  its muzzle towards us at the lower left and the rolled chart in his right fist. That scene is what the painter was
  shown for the pirate the credits have since 2026-12-27 (issue #93; `papers_ny/paint/pirate.jpg`, on green). `menu_sheets.py`
  cuts him off the green, stands him under the title and gives him the original's red and gold (his
  brightness matched to the original's figure quantile by quantile, coloured through the figure's
  colours from dark to light, `RAMP`), over a ground of flat facets that take the original's tones beneath them (its title
  painted out first) with a few dark chart lines, and lays the title where the original has it (31,
  13).
- `sound_arrows.png` (the sound and settings boards' and the Chronik's arrows): frames 2 and 3 of the
  overhaul's arrows, which is what the original's two are.

The code: the start menu, the sound, screen and online boards no longer fetch through
`Style.classic` (removed from `Style`), and the menu keeps its pictures per look, redrawing at once
when "Grafikk" is switched on the settings board; the new game board's map is the
chart's own picture ("The charts"); the settings board fetches its
pictures as it draws, and its tick and cross light from the lit sheet as the sound board's do (the
classic look showed frame 18, the computer, under the mouse). The classic look is unchanged (the menu
compared pixel for pixel).

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $PY tools/comfyui/menu_ny/drawings.py wash                  # menu_ny/washes/, from the painted pictures
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR menu_back menu_back2 menu_board menu_disk menu_sound menu_hall
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR menu_back_sv menu_back2_sv menu_hall_sv   # also _da, _fi
    $BLENDER -b -P tools/comfyui/menu_ny/credits_render.py -- tools/comfyui/menu_ny/render/credits.png   # ~15 s
    $PY tools/comfyui/menu_ny/menu_sheets.py                    # credits.jpg and sound_arrows.png

`.shots/check_start_ny.gd -- <classic|ny>` shoots the menu at the start and with a game, the new game
board, loading and saving, the sound, screen and online boards, the menu after a switch on the screen
board, the hall of fame and the credits; `.shots/start_ny_sheet.py` puts them side by side in
`.shots/start_ny/sheet.png`.


### The first screen (2026-12-28)

The screen that asks for the player's copy (`src/original/first_screen.gd`) comes before anything of the
original's is there, so it may only use what is the remake's own. `tools/comfyui/menu_ny/first_screen.py`
makes `assets/menu/ny/first/`: the table that lies beside the chart, its two sides brought together with
the chart's rolls and their shadow taken out and the planks drawn out between them, a scroll as the
boards', and the title in each language. The buttons are `assets/ui/ny/plank.png`. No Tripo model was made.

    $PY tools/comfyui/menu_ny/first_screen.py KIT_DIR

### The help's board (issue #94, 2026-12-27)

The board of the help on F1 in Grafikk: ny, `assets/help/ny/x4/back.jpg` (OBACK) and `bar.png` (OCONTRL chunk 0), and
its lit symbols (`controls_lit.png`, "The command and control icons" above). No credits were spent: the original has a
ship at anchor and pirates on the beach washed into its paper, so `drawings.py`'s `help_wash()` puts together two that
were painted for issue #93, the book's galleon at the left and the credits' pirate at the right, in `washes/help.png`.
The two are boards of `dialogs_ny.json`, `help_back` and `help_bar`. The plank is darkened (`"plank_shade"`), as the
symbols are of wood too, and holds each symbol faintly (the last two numbers of an `icons` row, its size and its
light), as the original's does for the ones that cannot be used. How faint the two are is set by eye, so that the white letters read clearly over them (`HELP_SHIP` and
`HELP_PIRATE`, `open` and `depth`).

    $PY tools/comfyui/menu_ny/drawings.py wash help
    $PY tools/comfyui/ui/dialogs_ny.py KIT_DIR help_back help_bar

The rope over and under a page's heading (`ruler`, 445 × 12, which the original has twice) is drawn from nothing by
`tools/comfyui/ui/ruler_ny.py` (issue #96, 2026-12-28): three strands wound round a dark core, an iron ferrule near each
end. The other pictures in the pages are shots of the game ("The help's pictures" in DEVELOPMENT.md).

    $PY -I tools/comfyui/ui/ruler_ny.py

## The films (2026-12-12)

"Grafikk: ny" has its own films in place of four groups of the original's. The tools are in
`tools/comfyui/films_ny/` (its README has the commands and the details). Two hulls were made for them
through Tripo on 2026-12-27 ("The two sterns" below); the globe, the flag designs and the town's
buildings were in the repo, and the rest is built in Blender code. `FilmStrip.path_for` plays `assets_hd/video/ny/<film>.hdfilm` while ny is on, and a
film is opened as it starts, so a mid-game switch of "Grafikk" shows the right one. Each keeps its
original's frame count, rate and size, read from the original's files (`notes/ghidra/screens.md`, the
scene films), with larger frames:

- **The ship page** (`brigg`, `korvette`, `fregatte`, `fleute`, `galeone`; 81, 81, 61, 81 and 101
  frames at 10 a second, shown 640 × 480, rendered 1280 × 960). Five still scenes after the
  original's five, each with its own camera, light and motion, the camera holding still as theirs
  do (since 2026-12-12; turntables of the hulls on one daylit sea before). `brigg`: the brig nearly
  bow on in pack ice under a pale lavender sky, the leads of blue water lying where the
  original's first frame has them, its skyline of grey mountains and its icy rocks traced from the
  same frame. `korvette`: the corvette broadside at night, green and blue, dim sails against faceted dark clouds,
  the full moon behind its rigging at the upper right, a faintly glowing, shimmering teal sea. `fregatte`: the frigate broadside and close at a stormy dusk, its stern cut by the
  left edge, a lantern lighting its mizzen orange, two ships of its fleet beyond by a dark coast; its
  broadside fires from frame 10, flashes from the middle ports outwards and faceted smoke along the
  gun deck thinning away by frame 45. `fleute`: the fluyt at night in harbor from low on the quay by
  its high gilt stern, sails furled, the lateen sail in swags overhead,
  crates, barrels, a lamp post and flickering torches, the galleon moored ahead and the dark town
  (`tools/blender/town_buildings.py`) with lit windows behind. `galeone`: the galleon from low at
  the water three quarters from astern, its stern castle painted in bands, heaving and rolling on a teal swell, the sun behind its
  glowing sails with a ringed glare, cliffs at both sides and gulls circling. The ships have been
  made for the films since 2026-12-27; before, they were the battle sheets' small hulls. Every
  motion is periodic, so the last frame is the first, as the original's ring frame is, and
  `ShipSheet` loops the film from frame 1 after it as the original does (flags 0x409; since
  2026-12-12, in both looks).
- **The Chronik's globe** (`globe`, 33 frames at 10, 96 × 96). The command icons' Tripo globe has its
  ball turned once round while the rings and stand stay, with a clear background at 4x, as tall in
  its frame as the original's.
- **The round screen** (`sanim1`..`12`, ten frames at 10, 204 × 252 at (241, 39)). SBACK is redrawn
  as a low-poly scene seen from aloft in the rigging, with masts, yards, shrouds and ratlines (the
  main mast bare above one long yard as SBACK's, since 2026-12-12; three short yards up it read as a
  ladder), big clouds, and the sea's horizon where the original's is (`assets/map/ny/x4/round_back.jpg`). Each
  nation's flag waves at the main mast's head: the flags agent's flat designs on a faceted cloth,
  periodic in ten frames. The films are cut from the same scene, so their edge is the backdrop's own
  pixels. `RoundFlags` fetches its backdrop again as it opens.
- **The town's fire** (`manim1`, 77 frames at 14.08, 68 × 56). Low-poly flames (flat emissive
  spires, a yellow core to red tips), smoke (gone before the frame's top edge) and embers burn over a
  factory's footprint at the town views' slant. The fire follows the original's course, high, a lull
  a third of the way in, high again, a shorter lull near the end, and is round in its 77 frames, as
  the original's town plays it round for as long as the town is shown (widget flags 0x835; the first
  cut sank to embers at the end, when the remake played it once). Over a rendered view `Plots.play_fire` stands it on the burnt factory's own
  ground point at the sprite's scale (`Plots.view_fire`), hidden behind what stands nearer, as the
  factory is.

The end films (`extro*`) stay the original's; the news boards' 45 are "The news films" below. `ChronicleBoard` starts the
globe's film again after a switch. `tests/films_ny.gd` checks the films against the originals, the
globe after a switch and the fire's foot. Comparison sheets, classic above ny: `.shots/films_ny/`
`<ship film>.jpg`, `globe.png`, `manim1.png`, `sanim.jpg`, `round_screen.jpg`. In game, classic | ny |
switched: `.shots/films_ny/game_sheet.jpg` (`.shots/check_films_ny.gd`,
`tools/comfyui/films_ny/game_sheet.py`).

### The two sterns (issue #90, 2026-12-27)

Two of the ship page's films look at a ship from astern, the galleon and the fluyt, and the harbor's small
hulls had nothing to show there. 80 credits: two reference pictures (`banana2`, 10 each, words only,
`refs/stern_galleon.png` and `stern_fluyt.png`) and two models from them (H3.1, 30 each).

- The words ask for the bare hull, "with no masts, no sails, no ropes", seen from behind the corner that the
  film shows. A hull alone comes out clean and whole, also on the side the picture does not show; ropes and
  spars would have been lumps, and `films_ny/rig.py` makes them better.
- `slim_glb.py` got `bake=1` for them. Bringing 1.5 million faces down to 60,000 drags the picture along
  on flat walls, so the painted triangles and stripes of the galleon's stern came out torn. The slim model
  is laid out anew and the full one's colours are baked onto it; 2 MB each.
- The other three ships of the page cost nothing: `lofted()` in `films_ny/ships.py` builds their hulls.
- The news films of a new ship (ESCRA06A..E) show the same five ships, with the galleon moored on the left, and
  the pirate fight (ESCRA09) two brigs and the galleon in black.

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
"Kept inside a redrawn board" rows of `notes/ny_classic_left.md`). Everything is the repository's
models (the Tripo kontor, shipyard and hulls, the command icons' globe; the first help's parrot since
2026-12-24) and Blender code, the battle box's scene
kit (`battle/boards/events_render.py`) and the battle fort's builders (`battle/ships/render_fort.py`,
read through its source as `kontor_ny/fort_render.py` does). The tools are in
`tools/comfyui/boards_art/` (`.gdignore`; the masters in `render/` are git-ignored, the pieces the
boards read in `pieces/` are kept):

- `art_render.py` (Blender) renders the masters; `make_art.py` (OpenCV) makes the pictures from them.
- **The port card** (`Style.art` draws both in the original's place; no code changed):
  - `assets/map/ny/x4/card_kontor.png` (57 x 54): the original's three red-roofed houses, built again on
    2026-12-28 in its own pixels: a tall one with its gable to us and three rows of two windows, a lower
    one on the left whose roof falls the same way, to the left, and a low one on the right, their fronts
    straight on, in a warm grey-brown stone, fitted into the box the original's picture fills with the icons'
    line and shadow. (Before it the town views' house builder made three houses seen from a corner.)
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
- **The boards** (`dialogs_ny.py` and the battle's `boards_ny.py` lay the pieces on; two new keys in
  `dialogs_ny.json` and `boards_ny.json`, every other board rebuilt byte-identical):
  - `"drawn": [path, x, y, w, h]`, a picture with its line and shadow laid over the rect (units)
    under the board's frames, wood and planks, or over the frames and wood with a sixth field
    `"over"` (where `keep_all` lays the original's picture);
  - `"washes": [path, x, y, w, h]`, a shading picture over the whole board (16-bit BGR PNG at any
    scale, 32768 the paper unchanged) multiplied into the rect and faded out at its edges as
    `faded()` fades the original's.
  - The fort board (`dialogs/ny/x4/fort_board.png`, and the same picture `battle/ny/x4/fort_hold.png`):
    a castle on the board's own pixels (`board_camera`: 20 board pixels a unit, 10 degrees down):
    the front wall from x 12 to 128 with merlons along its walk, square towers at its corners (a
    corbelled band under three merlons a face, two slits), and behind the walk a stone gable a shade
    darker with two windows, as the original's, in the battle fort's stone with its courses finer,
    lit from the front left (2026-12-12, at the user's word: the first build's round towers and red
    roof over the gable read as a house). The stock slots (25..117 x 83..120) are a sunk wood panel with
    two posts, and the overhaul's arrows (`assets/ui/arrows.png` frames 2 and 3) stand where the
    original paints them: over and under the slots at the code's click areas, and on the expansion
    and repair planks at 186, 5/16 and 100/111. The first redraw had copied only the castle, so those
    two pairs were missing and the harbor's expansion and repair arrows did not show in ny.
  - The first help (`ui/ny/x4/first_help.png`, GPANELFH, 2026-12-24): the aged parchment with torn sides
    all round and, over its top right corner, the original's scarlet macaw on his perch, a Tripo model
    (`first_help/models/parrot.glb`) from his left side (`make_art.py` `PARROT_VIEW`, `PARROT_RECT`).
  - The arsenal (`harbor/ny/x4/arsenal.png`): the harbor's own kontor, as the original's is, cut from the
    drawing its model was made from (`refs/kontor.png`), with a storey less (the original's has three) and
    its walls made grey stone (`make_art.py` `kontor_drawn()`, 2026-12-27; until then the Tripo model, whose
    crumpled roof hung down past its wall).
  - The factory board (`dialogs/ny/x4/factory.png`): the original's long hall, built in code on the
    board's pixels (8 degrees down): a low stone hall from x 44 to 130, its gable to the front, with
    a raised middle from x 72 to 102 peaking at y 54, under the town factories' red tiles, eight
    windows along the hall (two, three and three, as the original's) and three in the middle; the
    board lays a sunk wood panel where the goods stand (50..125 x 90..119). The first build was the
    Tripo factory a1 front-on (a tall middle between low wings), replaced at the user's word.
  - The yard list (`dialogs/ny/x4/ships.png`): the original's black hull shapes are the shadows of the
    pictures the code lays on them, so they are now the shadows of the redrawn GSHIPS pictures
    (`battle/ny/x4/result_ships.png`, galleon 8 at 28, 57 down to the brig 4 at 37, 212), grown a
    little, cast down and right, soft; the sketch top right is the card's yard frame 1. The black
    flag place under the owner's flag is gone, as the cloth flags carry their own shadow.
  - The Chronik (`chronicle/ny/x4/panel.png`): the globe in its frame is frame 0 of ny's own globe
    film, rendered by the films' `tools/comfyui/films_ny/globe.py` (`make_art.py render globe`), on
    the original's black where the film plays (45, 57). The film turns on a clear background over the
    panel, so a globe of another view would show twice; this one is covered exactly.
  - The statement (`map/ny/x4/finance_panel.png`): a plain open wooden box at the upper right, deep,
    dark and full of gold coins well under its rim, as the original's (built in code; the object
    icons' Tripo treasure chest with its pearls stood there at first, replaced 2026-12-12), coins in
    heaps over a table, a stack of them in the middle and a dark cloth on the left, as
    the original's still life, washed in.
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
- **The washes**: the statement's is the render's light against its own light blurred wide (40 units;
  `faded()`'s base is about 12, but the renders' flat facets have less fine detail than the original's
  paint, so the chest keeps its shade and not only its edges), matched quantile by quantile to the
  original's faded picture as `faded()` carried it (its strength, 0.7) over the same rect, then spread
  1.3 times, the shadows warmed (blue taken down more than red). The battle's and the harbour's are the
  picture's own light drawn together between two depths (`toned()`).

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    $BLENDER -b -P tools/comfyui/ui/board_kit.py -- KIT_DIR                   # once, ~50 s
    $PY tools/comfyui/boards_art/make_art.py render boards KIT_DIR            # all masters (~1.5 min), pieces, boards, comparisons
    $PY tools/comfyui/boards_art/make_art.py render castle boards KIT_DIR     # one master again
    $PY tools/comfyui/boards_art/make_art.py                                  # the card and the pieces from the masters there are
    BOARDS_SAMPLES=12 $BLENDER -b -P tools/comfyui/boards_art/art_render.py -- OUT castle   # a quick look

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

All were low-poly scenes first (2026-12-12). The eleven with people and fire were painted on 2026-12-27
(below) and still have that look. The ten others were rendered anew on 2026-12-29 in the look the owner
chose for the town views ("rendered"): the original's things at the original's places, in worn wood, stone,
canvas and paper, under a sky of real clouds, without credits. The pictures by keyword (`mission_board.gd` `PICTURES`):

| # | Keyword | The new picture |
|---|---|---|
| 1 | ware | Goods on deck in the sails' shade: casks and marked crates round the mast, the shrouds' shadow on the sunlit planks, the rail against the sky, the stern house with its windows on the right |
| 2 | eskort | Five ships under full sail on open sea, two brigs, a frigate nearest, a corvette and a brig bow on, under the cumulus sky |
| 3 | kapern | **Painted.** A two-master burning on the left under black smoke, a ship bow on in the middle with fire at its side, a great one broadside on the right, its row of gun ports firing, splinters between them |
| 4 | flotte | A galleon close on the left, her sails half in shade, another close on the right with her two rows of guns, three ships far off between them |
| 5 | hafen | Five ships sailing in on a town seen from above: red roofs to the horizon, a castle on the shore, a quay on posts, a sandy beach |
| 6 | pirat | **Painted.** A wanted poster close on the right, its top rolled and nailed, the pirate drawn on it like an engraving over lines nobody can read; a small copy on a board at the left edge, a ship's stern above it, a ship under sail beyond the rail |
| 7 | mann | **Painted.** The captain on the quay: a wide black hat, a grey-green coat with golden epaulettes, one hand on his hip, the other on a rapier that stands on its point |
| 8 | frau | **Painted.** The lady: blond curls, a blue necklace, a golden-brown gown under a light blue satin overskirt with dark ruffles, white gloves, a pleated fan |
| 9 | gruppe | **Painted.** Two musketeers in green, a man in a blue shirt and a young one behind them, a sailor in a striped shirt leaning on the chest |
| 10 | dokument | A sealed scroll across a red table, a blue inkwell with its quill, rolled maps behind, a torn chart in its shadow (a coastline made by noise) |
| 11 | geld | Silver and gold coins strewn and stacked on the table, an open iron-bound strongbox full of them, rolled maps |
| 12 | schatz | A dark treasure room: a black figure before a moon and a man with a shield on a bridge, both in gilt frames, a marble bust on a column, a bronze shield, a helmet, chests, scrolls, a ship model, a chart |
| 13 | schiff | A brig under full sail, three quarters on, bow to the lower left |
| 14 | werft | **Painted.** The bare hull on the slip, its sails furled on the yards, a row of posts with shores along it, casks and crates on the piers |
| 15 | ausbau | A grey fort going up on a dark bare hill: two round towers, a gate, the curtain wall, six scaffolds, one fallen in a heap, torn storm cloud |
| 16 | gebaeude | Three tall houses, yellow, green and rose, with wings, arched windows and low red roofs on rough grass, two chimneys smoking, the fort and its scaffolds far off between them |
| 17 | ausruestung | **Painted.** Soldiers in green in a row behind four ship's guns, casks in the lower left, the ship's sails dull violet |
| 18 | moral | **Painted.** Black against a red evening: the mast, its top and the yard, the hanged man, the big man from behind with his arm thrown up, others with a sword, a halberd, a spear and a sickle |
| 19 | brandwerft | **Painted.** Picture 14 on fire: flames along the deck and on both piers, grey-blue smoke before the sky |
| 20 | brandprod | **Painted.** A burnt works at dusk: a charred wall and a high fire on the left, timber frames with cross braces, a lattice tower, a black house, beams on the ground, long violet-grey clouds |
| 21 | brandfestung | **Painted.** The fort's yard through its broken wall: beams across the wall on the left, a snapped stone beam on the right, a round tower with a gallery, the shell of a burnt house, fallen timbers with a fire, rubble |

The tools are in `tools/comfyui/missions_ny/` (it has a `.gdignore`; `render/` is git-ignored):

- `missions_sent.py` (Blender) renders what the painter is shown for the eleven, at 3:2, each thing at
  its place in the original's 240 x 144 picture. 18 is a frame of the news film ESCRB04; the film ESCRA04 is
  made of 20 ("The news films" below).
- `missions_paint.py` holds the words, keeps the answers in `paint/` and mends them. Pictures 7, 8, 9
  and 17 share one backdrop, as the original's four do: the empty quay (`mission_quay.jpg`) was painted
  first and the people put into it. The captain came the wrong way round and was mirrored, the lady was
  moved to the right (`stood`). 17's first answer kept the block figures (`mission_17_first.jpg`); the
  second put men in their place. 19 is 14 sent back to be set on fire. 21 was painted twice (issue #93): its walls and yard
  are the second's, the splintered beams, the tower and the gallery the first's (`mission_21_first.jpg`), laid
  over it. 225 credits for fifteen pictures.
- `missions_scenes.py` (Blender, on the GPU) renders the ten others as `render/mission_<n>.png` at 1920 x 1152,
  72 samples, 20 to 60 s each. A thing's place is given as the point of the original's picture it stands on
  (`view`, `spot`, `tall`). Its parts are in `tools/blender/`: `open_sea.py` (a wind sea made from a wave
  spectrum, wakes, the sky behind it), `sail_ships.py` (brig, corvette and frigate built in code, the galleon and
  the fluyt on Tripo's textured hulls from `films_ny/models/`, all rigged and set in code), `picture_surfaces.py` (stone,
  planks, parchment, metal, land) and the town views' `town_buildings.py` and `town_surfaces.py`. `MISSIONS_SAMPLES` and
  `MISSIONS_SCALE` give a quick look.
- `sky.py` (Blender) rendered `sky_day.jpg`, the clouds behind 1, 2, 4, 5, 13 and 16: volumes, about seven minutes.
- `missions_render.py` is the first, low-poly kit, kept for what `missions_sent.py` shows the painter, the news
  films and the battle box (whose events 4 and 5 are its `scene_2` and `scene_5`).
- `people.py` builds the figures in code (faceted limbs, a coat or a gown swept round the body, a pose
  given by the hands' and elbows' places), for `missions_sent.py` and the news films; `people` in
  `missions_render.py` renders a line-up of them.
- `missions_sheet.py` (OpenCV; `render` first renders) lays the 21 into the sheet and writes
  `.shots/missions_ny/compare.jpg` (each original at 2x above the new one).

      BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
      PY="$HOME/Developer/ComfyUI/.venv/bin/python -I"
      $BLENDER -b -P tools/comfyui/missions_ny/missions_sent.py -- 7 quay       # what the painter is shown
      $PY tools/comfyui/missions_ny/missions_paint.py paint 7                   # 15 credits, if paint/ lacks it
      $PY tools/comfyui/missions_ny/missions_sheet.py render          # the ten (six minutes), the sheet, the comparison
      $PY tools/comfyui/missions_ny/missions_sheet.py render 12 13    # two again, then the sheet
      $PY tools/comfyui/missions_ny/missions_sheet.py                 # the sheet from what there is

What still differs: the eleven painted ones are flat and faceted beside the ten rendered ones (issue #13); 21's stones are cut squarer than the original's rough ones; 17 has ten soldiers for the original's eight, the first before his gun and not behind it; in 3
the gun ports burn rather than flash.

`.shots/check_missions_ny.gd` opens the letter in the running game in both looks
(`.shots/missions_ny/board-*.png`) and draws all 21 pictures through the board
(`ingame-*.png`); `tests/mission_pictures_ny.gd` checks the sheet's size and regions, that every
picture is drawn and none is the original's, and that classic keeps the original sheet.

## The news films (2026-12-12)

The large news board's films (`NewsBox`, 240 × 144 at +31, +67) are ny's own in "Grafikk: ny":
ESCRA01..10 with ESCRA06A..E, ESCRB01..04 and 06, and ESCRC01..07, 26 films. `FilmStrip.path_for`
plays `assets_hd/video/ny/<film>.hdfilm` while ny is on. The small board's ESCRD01..15, 17 and 19..21
(19 films, 120 × 80, a sailor saluting and talking in his cabin, or calling through his hands on deck)
are ny's own since 2026-12-24 (`sailor_films.py`, at the end). The
tools, the commands and a table of every film are in `tools/comfyui/news_ny/README.md`.

- Each film keeps its original's frame count, rate and size in its header, so its sound and the
  board's layout stay right; the frames are three times the original's size (720 × 432, WebP).
- They are played once and hold their last frame. Ny's have no ring frame: where the original ends
  on one (ESCRA03, ESCRA06B, ESCRC01..07), ny's last frame goes on with the film and is the one the
  board holds (`FilmStrip.NY_RING_FILMS` leaves them out).
- `fires.py` (OpenCV) makes the fires (issue #93, 2026-12-27), which were faceted cones: the painter's flames, cut out of
  the mission letter's pictures 19 and 20, bent by waves that run up through them, their tips torn off. It writes them as
  sprites, which `news_render.py` stands up in its scenes (ESCRA05, and ESCRA07's fire at the tower), and it makes ESCRA04 whole: the
  original's film and the letter's picture 20 are one scene, so ny's film is that painting with its fires moving, sparks,
  smoke, a wavering glow, and the camera going slowly nearer.
- `news_render.py` (Blender) renders 18 scenes after the originals' subjects, compositions, light and
  motion, built with the battle box's and the mission letter's kits (people, rails,
  scaffolds, skies), the ship films' Tripo hulls, sea and clouds, the round flags'
  cloth with the pirate design, the town's buildings and the object icons' Tripo treasure. The
  shipyard, the fort breaking, the plague alley at night, the burning yards
  from above, the new ship at the quay (one scene with each of the five hulls; ESCRA06B from low
  under cumulus), the rebels and the mutineers black against the sunset, the pirate flag at the
  masthead, the pirate fight, the beaten pirate's deck with its wheel turning, the treasure with its
  skeleton, the storm at night with lightning and flotsam, and the dark hold with its lantern.
- `telescope.py` (OpenCV) makes ESCRC01..07, the harbour seen through a spyglass. The originals pan
  the town's own MBACK picture behind a moving circle (measured: the land at 0.305 of its size
  moving 5.29 MBACK pixels a frame, the circle 130 across moving 1.96 a frame); ny's pans the town
  views' render of the same ground the same way (`assets/town/ny/views/`, sets 4 and 5 drawing sets
  0's and 3's, as the town does).
- `news_pack.py` packs them and writes the comparison sheets, the original above ny at six points of
  each film: `.shots/news_ny/<film>.jpg`, `all.jpg` and `sailor.jpg` with every film's middle frame.
- `sailor_model.py` and `sailor_films.py` (Blender) make the small board's sailor: one Tripo model with
  Tripo's own biped rig, a mouth cut in Blender, posed in code before a cabin or a deck built after the
  originals. When his arm goes up and comes down is read off each original's frames; his mouth follows
  each film's own sound (`voices.json`), so films that share one picture in the original (02, 07, 10 and
  13; 05 and 06; 17 and 20) each move to their own words.

`tests/films_ny.gd` checks the 45 against the originals (count, rate, size), that they end on a real
last frame, that a news board in ny holds it, and that the classic look keeps the original's.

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
- lit as the view's factories (`make_factories.py`: the sun 80 degrees from the line of sight and 50
  up, energy 3.9, sky 0.6), its shadow on the ground at their strength (40 %).

Over a rendered view a ruin's pennant stands on the ruin's lot, where a free lot's stands, not at the
burnt factory's corner (the burnt factory stands larger at the view's slant). `tests/town_pennant.gd`
checks both looks' pennants and where the ruin's stands.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/comfyui/town/pennant.py   # ~5 s
