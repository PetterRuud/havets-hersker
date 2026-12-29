"""The shared flags' flat designs (tools/comfyui/flags/designs.py, drawn in code after the original frames), one per
SANIM film. The news film with the pirate's flag flies one of them (../news_ny/); the round screen's own are
round_designs.py's since 2026-12-29.

    PYTHON -I tools/comfyui/films_ny/flag_textures.py OUT_DIR

writes OUT_DIR/sanimN.png (1200 x 900). The films by nation are the original's: FUN_00096e10 plays
SANIM1..5 by nation +0x3036 (England, France, Spain, Portugal, the pirates) and 1.3's MAP.INI gives
the Baltic map SANIM1, 6, 7, 8 (England, Sweden, Denmark, the Hanse) and the nine made-up maps
SANIM9..12 (Montague, Kreuzheim, Espinoza, vabbLargers), SANIM5 the pirates everywhere
(notes/ghidra/screens.md, norwegian.md; worlds.json flag_films).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "flags"))
import designs  # noqa: E402

FILMS = {1: "england", 2: "france", 3: "castile", 4: "portugal", 5: "pirates", 6: "sweden", 7: "denmark",
         8: "hanse", 9: "montague", 10: "kreuzheim", 11: "espinoza", 12: "vabblargers"}


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    for number, name in FILMS.items():
        designs.save(designs.texture(name), os.path.join(out, "sanim%d.png" % number))
        print("TEXTURE", number, name)


if __name__ == "__main__":
    main()
