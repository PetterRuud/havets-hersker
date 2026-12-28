# The battle's seas, low-poly (2026-12-11)

The 40 battle backgrounds (`assets/battle/back/bback01.png` … `bback40.png`, 1024 x 768, seen from
straight above) redrawn as low-poly renders for "Grafikk: ny", in the look of the low-poly chart and
the town views. Each is `assets/battle/back/ny/x4/bbackNN.jpg` (2048 x 1536, JPEG quality 90), which
`Style.art` draws in the original's place at its size. `bback41.png` is the
developers' hex grid (no level uses it) and is not redrawn.

    tools/comfyui/battle/seas/render_all.sh [NN ...]      # all 40: about 35 minutes

does it all, one Blender at a time: `trace.py`, `build.py` per picture, then `check.py --write --sheet`.
By hand:

    P=~/Developer/ComfyUI/.venv/bin/python
    B=/Applications/Blender.app/Contents/MacOS/Blender
    $P -I tools/comfyui/battle/seas/trace.py 3          # or: all
    $B -b -P tools/comfyui/battle/seas/build.py -- 3     # [samples=48] [scale=2] [mask=1] [sun=-45] [sunel=42]
    $P -I tools/comfyui/battle/seas/check.py 3 [--write] [--sheet] [--grid]

`render_all.sh` starts Blender without waiting for one another agent may be running; to wait, loop on
`pgrep -x Blender` (not `pgrep -f`, which matches the loop's own shell).

`work/` (the traces) and `renders/` (the PNG renders, their land masks, `check.json`, the build logs)
are regenerated and not kept in git.

## Why the coasts must stay put

The battle sails its own hex grid of open and blocked cells (`assets/battle/levels.json`), not the
picture, so a coast drawn elsewhere would let ships sail over drawn land. `trace.py` reads the land
pixel by pixel: the original's water tints all it covers blue, land above it is not tinted. A pixel
is land where the blue tint (blue minus the larger of red and green, on the picture with the waves'
glints median-filtered out) is well under the line (`LAND_CORE`), and from there over pixels just
under it (`LAND_TINT`) for at most `LAND_REACH` pixels, so the rock under the shallows (nearly
untinted in patches, never well under) stays sea. Pockets of sea inside the land are filled when
small, or when barely tinted and without glints (dark land in shadow); tinted or glinting pockets
are water. The coast is traced between the pixel centres at four times the size and cut into
straight sides at most 1.2 pixels off the traced line and at most 8 long, as the chart's coast.

`check.py` renders the land again as a mask, takes it to 1024 x 768 and compares it with the
original's land: the share kept, the share true, the IoU, every island or rock of 6 pixels or more
that is lost, and the open cells of the level's hex grid that lie on land in the original and in
the render (they should match).

## The scene (`build.py`)

- One constrained Delaunay triangulation (`mathutils.geometry.delaunay_2d_cdt`) of the picture, every
  coast side among its edges: a point every 10 pixels on land, at sea from 13 pixels by the coast to
  46 in the deep (Poisson-disc), so the deep sea lies in large facets as on the chart.
- Land faces rise from the coast (0.35) by the relief `trace.py` reads (higher inland, higher where
  the original is light, with noise), coloured by the original's land smoothed and lifted into the
  overhaul's palette, sand at a low shore (`SAND_WIDTH`).
- Sea faces lie nearly flat, their corners lifted a little at random (more in the deep) so the low
  sun breaks on them, coloured by the water's depth read from the original's tint: shore turquoise,
  shallow, mid, deep blue (`SEA_*` in `trace.py`).
- A thin pale surf line round every coast, fading outward.
- Low-poly trees (icospheres) where the original has its dark green or autumn clumps, in the
  original's colours lifted.
- The piers and sheds of `manmade.json`, traced by hand on the originals at 3-5x: piers as planks on
  posts (on the ground where they run over land), sheds as `tools/blender/town_buildings.house`
  (one storey, no chimney) on level ground. The paved quays and the stone halls under them are left
  to the land's own colour. The piers and sheds are painted out of the original
  (`cv2.inpaint`) before the depth, colours and trees are read.
- The chart's light: a warm sun from the upper left (bearing -45, 42 degrees high), a pale sky.
  Cycles, 48 samples, denoised, about 20-90 s a picture.

`tuning.json` holds the per-picture fixes (picture 29: one shadowed notch in its coast filled).

## The shelves under the water (second pass, 2026-12-11)

The IoU above only says the render keeps the trace; it cannot say the trace read the original right.
`check.py --grid` puts the level's own hex grid over both pictures and rings every open cell (one
the ships sail) whose middle the render draws mostly as land. Most rings sit on a coast, where the
grid is coarser than the picture and the original's land lies under the ring too. Rings well off the
visible coast found a real fault: round brown and green land the original lays a shelf of dark rock
under the water (still blue-tinted, the waves' glints on it, tint about -1 to -9 where the land reads
-30 to -90), and the general line (`LAND_CORE` -2.5, `LAND_TINT` 2, chosen for the pale grey rock of
2, 28 and 37, which reads near 0) took that shelf for grey rock above the water. Worst on 40 (the
shelf north-west of the lower island, ten open cells under drawn rock) and 24 (round the left
island, islets between the two), less on 1, 10, 15, 19, 23, 34 and 39.

Those nine take `core` -14, `tint` -5 in `tuning.json`, which follows the visible coast and leaves
the shelf as shallow water (the depth's shore line is the same `tint`, so it reads turquoise). On 10,
23 and 39 the stricter line also read the paved quay behind a pier as water; a land polygon there
keeps the coast on the pier's deck as before. 21 keeps the general line (the stricter one cut false
notches into its cliffs' shadows) and two sea polygons take out its two shelf islets. Not changed:
13, 22 and 38, whose dark or grey land the stricter line eats into, and the pale-rock pictures.

## The moving water (2026-12-28)

The sea moves with the battle's wind (`src/view/battle/sea_water.gdshader`, `SeaWater`): a swell that
lights the picture's own facets one by one as it passes, and small pale crests, broken lines across
the wind, that ride on it. The model is the original's BWATER.ALB, which 1.3 never loads (see
`notes/ghidra/battle.md`). The shader needs to know the facets, so each picture has a map:

    tools/comfyui/battle/seas/facets.sh [NN ...]      # all 40: about 2 minutes, needs work/ (trace.py)

`build.py ... facets=1` writes the sea's triangles without rendering, and `facets.py` draws them into
`assets/battle/back/ny/facets/bbackNN.webp` (2048 x 1536, lossless, 45-80 KB): red and green the
facet's middle, blue 255 on open water. Land, surf, piers, trees and sheds are left out by the
render's own colour (blue at least 28 over red). Run it again after `render_all.sh`: a map of another
triangulation would light parts of facets.

`.shots/check_sea_water.gd` takes shots and films of any sea under any wind.
