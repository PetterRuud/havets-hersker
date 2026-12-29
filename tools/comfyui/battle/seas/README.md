# The battle's seas (2026-12-11, rendered anew 2026-12-29)

The 40 battle backgrounds (`assets/battle/back/bback01.png` … `bback40.png`, 1024 x 768, seen from straight above) for
"Grafikk: ny", rendered in the look of the harbor and the town views after the originals: craggy rock, trees from above,
paved quays with their halls and piers, and shelves of rock showing through the water. Each is
`assets/battle/back/ny/x4/bbackNN.jpg` (2048 x 1536, JPEG quality 90), which `Style.art` draws in the original's place at
its size, and `assets/battle/back/ny/water/bbackNN.webp`, by which the game moves the waves over it. `bback41.png` is the
developers' hex grid (no level uses it) and is not redrawn. No Tripo model. The low-poly seas of 2026-12-11 and their
builder are in git at `83d0f657`.

    tools/comfyui/battle/seas/render_all.sh [NN ...]      # about 45 seconds a sea, half an hour for all 40

does it all, one Blender at a time: `trace.py`, `ground.py`, `sea_view.py` per picture, then `check.py --write --sheet`
and `water.py`. By hand:

    P=~/Developer/ComfyUI/.venv/bin/python
    B=/Applications/Blender.app/Contents/MacOS/Blender
    $P -I tools/comfyui/battle/seas/trace.py 3           # or: all; where the original's land is
    $P -I tools/comfyui/battle/seas/ground.py 3          # heights, colours, trees
    $B -b -P tools/comfyui/battle/seas/sea_view.py -- 3  # [samples=64] [scale=2] [sun=-45] [sunel=44]
    $P -I tools/comfyui/battle/seas/check.py 3 [--write] [--sheet] [--grid]
    $P -I tools/comfyui/battle/seas/water.py 3           # and once: water.py waves

`work/` (the traces) and `renders/` (the PNG renders, their masks, `check.json`, the build logs) are made again and not
kept in git.

## Why the coasts must stay put

The battle sails its own hex grid of open and blocked cells (`assets/battle/levels.json`), not the picture, so a coast
drawn elsewhere would let ships sail over drawn land. `trace.py` reads the land pixel by pixel: the original's water tints
all it covers blue, land above it is not tinted. A pixel is land where the blue tint (blue minus the larger of red and
green, on the picture with the waves' glints median-filtered out) is well under the line (`LAND_CORE`), and from there
over pixels just under it (`LAND_TINT`) for at most `LAND_REACH` pixels, so the rock under the shallows (nearly untinted
in patches, never well under) stays sea. Pockets of sea inside the land are filled when small, or when barely tinted and
without glints (dark land in shadow); tinted or glinting pockets are water.

`check.py` takes the render's land (`renders/bbackNN_mask.png`) to 1024 x 768 and compares it with the original's: the
share kept, the share true, the IoU, every island or rock of 6 pixels or more that is lost, and the open cells of the
level's hex grid that lie on land in the original and in the render (they should match).

## The ground (`ground.py`)

A height and a colour for every pixel of the render, twice as fine as the original's.

- What is taken from the original is smoothed over several of its pixels: the land's colours, the water's (more in the
  deep, less over a shelf), where the rock is light (it stands a little higher and paler there), and how far the ground
  shows through the water (the blue tint again, from the coast's to the open sea's).
- The coast is the traced one, its corners rounded and made ragged by about a pixel. The land rises steeply from it and
  then slowly inland. On it lies broken rock: slabs of four sizes, each tilted its own way (`slabs`), over long ridges.
  Where the original is green, it is grass and smoother.
- Under the water the same rock lies softly, as strong as it shows through.
- The trees are round crowns laid into the original's dark, light green and autumn clumps, the largest first (`crowns`).
- `manmade.json` has the piers, the halls and the paved quays, traced by hand on the originals at 3-5x. A quay is laid
  with cobbles, the ground under a hall is levelled, and under a pier it is kept below the deck. They are painted out of
  the original before anything else is read.

`tuning.json` holds the per-picture settings of `trace.py` (below).

## The picture (`sea_view.py`)

The ground as one mesh with a point for every pixel (3.5 million), trees of leaves on boughs, planked piers on posts,
tiled halls. The halls lean a little to the north: the original's eye stood somewhat to the south and saw the wall or the
gable on that side. The sun stands in the upper left (bearing -45, 44 degrees high) as over the harbor. Pale rock is held
back in `ground.py`, or the sun would burn it white. There are no waves in the picture.

## The moving water (2026-12-28, for the rendered seas 2026-12-29)

`SeaWater` (`src/view/battle/sea_water.gdshader`) moves the waves over the picture with the battle's wind. The model is
the original's own water, painted with short white glints, and BWATER.ALB, which 1.3 never loads (see
`notes/ghidra/battle.md`).

- `assets/battle/back/ny/waves.png` (`water.py waves`) is one tile of a wind sea made from its spectrum: its slope along
  the wind, its height, and the glints, thin broken lines on the crests. The shader lays it twice, a little turned and at
  another size, and shows the glints of the one where the other stands high, so they come and go; and once more, large, as
  a swell. Its `.import` has mipmaps on.
- `assets/battle/back/ny/water/bbackNN.webp` (`water.py NN`) says where the water lies open and how far each point is
  from its edge (a pier, a tree or a hall is an edge too), and how much of the ground shows through. The waves are quieter
  by the shore and over a shelf, and a little foam comes and goes along the coast.
- A wave is lit on the side that faces the upper left, by its own slope along the wind. (Lit by the sun's true bearing, a
  wind across it showed only the ripples between the waves, like cloth.)

`.shots/check_sea_water.gd` takes shots and films of any sea under any wind.

## The shelves under the water (2026-12-11)

The IoU above only says the render keeps the trace; it cannot say the trace read the original right. `check.py --grid`
puts the level's own hex grid over both pictures and rings every open cell (one the ships sail) whose middle the render
draws mostly as land. Most rings sit on a coast, where the grid is coarser than the picture and the original's land lies
under the ring too. Rings well off the visible coast found a real fault: round brown and green land the original lays a
shelf of dark rock under the water (still blue-tinted, the waves' glints on it, tint about -1 to -9 where the land reads
-30 to -90), and the general line (`LAND_CORE` -2.5, `LAND_TINT` 2, chosen for the pale grey rock of 2, 28 and 37, which
reads near 0) took that shelf for grey rock above the water. Worst on 40 (the shelf north-west of the lower island, ten
open cells under drawn rock) and 24 (round the left island, islets between the two), less on 1, 10, 15, 19, 23, 34 and 39.

Those nine take `core` -14, `tint` -5 in `tuning.json`, which follows the visible coast and leaves the shelf under the
water. On 10, 23 and 39 the stricter line also read the paved quay behind a pier as water; a land polygon there keeps the
coast on the pier's deck. 21 keeps the general line (the stricter one cut false notches into its cliffs' shadows) and two
sea polygons take out its two shelf islets. Not changed: 13, 22 and 38, whose dark or grey land the stricter line eats
into, and the pale-rock pictures.
