# The book in Grafikk: ny (2026-12-11)

The information book's own pictures drawn again as low-poly renders (four of the page pictures painted, 2026-12-27), in the originals' layouts and
frame orders, into `assets/info/ny/x4/`. `Style.art` draws each in the original's place at the
original's size, so no text, click area or frame moved. Its paper and planks were redrawn earlier
(`ny/x4/infoview.jpg`, `tools/comfyui/ui/dialogs_ny.py`).

The pieces come from existing models and from Blender code:

| Sheet | Original | New |
|---|---|---|
| `quill.png` | 161 x 146, the ink and quill (FassPos 65/320) | The chart sides' Tripo inkwell (`chart_sides/models/inkwell.glb`) without its tray, the quill leant over to the upper left and darkened to the original's black feather |
| `rose.png` | 70 x 88, the speed page's rose (chunk 4) | The ship from above, bow up, built in code in the original's pixels (a brown hull, white sails along her, two yards across), and eight thin arrows at the original arrows' places and colours: black ahead, red on the bows, yellow abeam, green on the quarters, blue astern |
| `list_slider.png` | 96 x 24, the list's slider, plain and lit | A red gem in a gold bezel between two red arrows; in the lit frame gem and arrows are amber, as the original's are, with the lit treatment |
| `scrollbar.png` | 8 x 204, the list's scroll bar | An eight-sided wooden rod with brass ends |
| `slider.png` | 21 x 33, a small scroll (the game does not draw it) | A parchment sheet between two rolls |
| `marks.png` | 150 x 15, ten yellow rings, radius 1 to 6 and back (the game does not draw it) | An eight-sided gold ring at each radius |
| `topics.jpg` | 2800 x 370, the seven page pictures (chunk 0) | Low-poly scenes and paintings after each original, washed onto the new book's paper; at 2x as a JPEG, as `infoview.jpg` is |

The pieces get the overhaul's line and shadow, as the command icons have them
(`tools/comfyui/icons/commands/make_sheets.py`, whose treatment is copied here): a 2.5 px line in
0c0c0c, and the outlined shape again in 482410, 3 px down and to the right. The rings have a 1.5 px
line and a 2 px shadow, because they are tiny.

## The page pictures

Four of the seven were rendered like the others at first, from whatever Tripo model came nearest: a bust with flat hair, a galleon
seen from ahead, a fluyt with bare poles. They are painted now, by the way `tools/comfyui/scene_paint.py` describes, from our own rough scenes
(`tools/comfyui/papers_ny/papers_sent.py`), each made after the original's subject and places.

Each scene follows the original's subject and composition:

| Frame | Original | New |
|---|---|---|
| 0 | A long-haired captain's portrait | Painted (`papers_ny/paint/captain.jpg`): a bareheaded man of forty, his long hair blown out to both sides, a small earring, a coat with a high collar, half his face in shadow |
| 1 | A galleon from behind, sailing away to the left, a hill behind on the right | Painted (`galleon.jpg`): the high, carved stern close to us, the long side with its gun ports running away to the left, a wooded hill behind |
| 2 | A fleet: a two-master close on the right, dark sails and white jibs, four more going away to the upper left | Painted (`fleet.jpg`): the same five, on a faceted, glittering sea |
| 3 | A harbor: a jetty on piles, ships moored, a three-master | A jetty on piles built in code going away on the left, a fluyt and a brig moored at it, the frigate at anchor on the right, a town in a haze behind (`map_markers/town_models.py`) |
| 4 | The treasure: an open chest with pearls and coins from above | The object icons' Tripo treasure chest (`icons/things/treasure.glb`) from above, slanting across the page |
| 5 | The fort: a castle with steep roofs and a tall round keep | Painted (`fort.jpg`): the pale house under its steep hip roof, the lower buildings before it, the dark round tower with a jutting top, bushes on the slope |
| 6 | The yard: a bare hull on the slip among piles | The galleon bare of sails (`build_battle.strip_sails`) with a keel and bilge added under it, on a slip with shores and keel blocks, a row of piles in front and behind, the bow to the left |

Each page is the new book's paper under the page, cut from `ny/x4/infoview.jpg` at 220, 86, so the
page meets the paper round it unbroken. The render is washed into it as the originals' pictures are:
- The paper is multiplied by the render's light.
- That light is matched, quantile by quantile, to the original page's light against its paper, over
  the page's middle. The originals keep their pictures faint (the darkest about 0.8 of the paper, the
  middle the paper itself), so the book's text stays legible.
- The spread is widened 1.45 times for the flat facets. The yard's original is the faintest, so its
  page gets 1.9.
- The light is clipped to 0.62 to 1.06 of the paper.
- For a painting the match is smoothed (`SMOOTH`): its bare paper is nearly one light, and the
  match alone makes spots of its grain.
- It fades out towards the page's edges through a soft, cloudy border.
- The shadows are warmer, with blue taken down more than red, as sepia.

The port card's info box shows frame 3 (the harbor) at 0.55, as in the original.

## Commands

From the repository root, one Blender at a time (`P="$HOME/Developer/ComfyUI/.venv/bin/python -I"`):

    $P tools/comfyui/book_ny/make_book.py render            # every master (about 8 min), then the sheets
    $P tools/comfyui/book_ny/make_book.py render page_3     # one master again, then the sheets
    $P tools/comfyui/book_ny/make_book.py                   # the sheets from the masters on disk
    Blender -b -P tools/comfyui/book_ny/book_render.py -- tools/comfyui/book_ny/render quill rose

`BOOK_SAMPLES=12` before a Blender run renders quickly for a look. The masters are in `render/`,
which git ignores. `make_book.py` also writes the comparisons, the original over the new:
- `.shots/book_ny/sheets_compare.png` (the pieces at 4x);
- `.shots/book_ny/pages_compare.jpg` (the seven pages).

## In the game

In Grafikk: ny the book's minimap draws the low-poly chart (`LowpolyChart.texture_for`) instead of
the original chart picture. `Market._info_minimap` polls for it each frame until it is made, as
`BattleIntro._poll_lowpoly` does, and shows the original chart until then. Usually the chart has
made it already. The port's yellow ring stays over it.

`.shots/check_book_ny.gd` shoots eight pages in both looks into `.shots/book_ny/`: the goal, a
ship's speed page (the rose), a fleet, a port (the minimap's ring), the countries, the fort, the yard
and the trade list (the scroll bar). `.shots/book_ny_pairs.py` puts each pair side by side
(`<page>.png`, classic | new) and all of them in `sheet.jpg`.

    Godot --headless --path . --import
    Godot --path . --resolution 1280x960 -s .shots/check_book_ny.gd
    $P .shots/book_ny_pairs.py
