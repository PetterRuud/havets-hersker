# The Chronik's pictures of Grafikk: ny

The seventeen months of `data\histpic.ini` that have a picture (CPIC, 98 x 97 each, `assets/chronicle/pics.png`) in ny:
`assets/chronicle/ny/x4/pics.png`, 6664 x 388, which `Style.art` takes by itself. Issue #17, 2026-12-30, at the owner's
word; until then they were kept on purpose, as the only pictures in ny still the original's.

The original's are small scans of old engravings and paintings, dithered to 256 colours. The same works are in public
collections, so ny shows them from there. Each was found by laying its small picture over thousands of scans on Wikimedia
Commons and comparing the lines, and it is cut where the original cut it. Its light and dark are given the original's
browns, from the crop's darkest to its lightest; nothing else is the original's.

| | Month | Picture | From |
| --- | --- | --- | --- |
| 0 | October 1548 | The potato | Grown in code and rendered (`plants.py`); no old plate of it was found |
| 1 | September 1549 | Two barometers | Drawn in code (`barometer.py`): the original's is a modern dictionary's figure |
| 2 | September 1555 | The tobacco | As the potato |
| 3 | October 1562 | Elizabeth I | **Stand-in**: the portrait called Zuccaro's (no known restrictions). Same ruff, veil and pearls |
| 4 | April 1572 | St Bartholomew's night | **Stand-in**: Daniel Chodowiecki's etching to Chénier's *Charles IX* (public domain), mirrored, so the man with the sword stands where the original has one seen from behind |
| 5 | December 1577 | Francis Drake | The same work (public domain) |
| 6 | June 1584 | Walter Raleigh | The same portrait, Rijksmuseum RP-P-OB-48.308 (CC0), its figure freed from the engraved ground, as in the original |
| 7 | June 1590 | The microscope | Built in code and rendered (`microscope.py`); the engraving was not found |
| 8 | April 1607 | John Smith | The same portrait, Houghton Library STC 22790 (public domain) |
| 9 | March 1609 | Henry Hudson | The same work (public domain) |
| 10 | June 1609 | Galileo Galilei | Ottavio Leoni's drawing (public domain), mirrored as in the original |
| 11 | April 1610 | Johannes Kepler | The same engraving (public domain) |
| 12 | April 1618 | The Thirty Years' War | **Stand-in**: Vicente Carducho's relief of Constance (public domain), the rider on the grey horse |
| 13 | October 1625 | Wallenstein | Hondius's engraving of 1625 (public domain) |
| 14 | March 1635 | Richelieu | Philippe de Champaigne's triple portrait (public domain), the same head |
| 15 | January 1649 | Oliver Cromwell | Pierre Lombart's engraving, Yale Center for British Art B1994.4.345 (CC0), mirrored as in the original |
| 16 | October 1651 | Duke Jacob's page | **Stand-in**: Pieter de Jode's Ferdinand III, British Museum 1875,0508.781 (public domain). The original's man with a laurel wreath and a lace collar was not found; none of the duke's portraits found has the wreath |

The file names on Commons, the licence each page gives and the place of each crop are in `pictures.json`. A better match for
a stand-in is a new `file` there, then `fetch`, `fit` and `make`.

## Commands

    B=/Applications/Blender.app/Contents/MacOS/Blender
    P="$HOME/Developer/ComfyUI/.venv/bin/python -I"
    cd <repo>

    $B -b -P tools/comfyui/chronicle_ny/plants.py            # out/potato.png, out/tobacco.png
    $B -b -P tools/comfyui/chronicle_ny/microscope.py        # out/microscope.png
    $P tools/comfyui/chronicle_ny/pictures.py fetch          # scans/, slowly: Commons answers 429 to haste
    $P tools/comfyui/chronicle_ny/pictures.py fit 5          # finds a crop in its scan, and writes its place down
    $P tools/comfyui/chronicle_ny/pictures.py make           # the sheet, and out/compare.png (original | ny)

`fit` compares the two pictures' lines, not their light and dark, by which any two faces are alike, and then turns and
stretches the scan a little. `alike` is how well the lines agree before and after that; the same works reach 0.69 to 0.97.
Rows with `by_hand` are the stand-ins, placed by eye. `make` writes the sheet only when all seventeen are there, so that no
picture of the original's comes into ny's folder. `scans/` and `out/` are not in git.
