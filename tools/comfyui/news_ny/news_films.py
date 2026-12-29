"""The large news board's films (ESCRA, ESCRB) for Grafikk: ny, rendered in the look of the mission pictures and the
town views.

    Blender -b -P tools/comfyui/news_ny/news_films.py -- OUTDIR [films=escra04,escra07] [frames=0,40] [every=12]
        [part=1/2] [missing=1] [samples=40] [scale=3]

writes OUTDIR/<film>/NNN.png at 720 x 432, that news_pack.py packs. The scenes are films_ashore.py's,
films_afloat.py's and films_treasure.py's, what they share film_kit.py's; the spyglass films are telescope.py's."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit  # noqa: E402
import films_afloat  # noqa: E402
import films_ashore  # noqa: E402
import films_treasure  # noqa: E402

FILMS = {**films_ashore.FILMS, **films_afloat.FILMS, **films_treasure.FILMS}

if __name__ == "__main__":
    film_kit.run(FILMS, sys.argv[sys.argv.index("--") + 1:])
