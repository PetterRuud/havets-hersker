"""Redraws a ship or a building cropped from the user's harbor picture as a clean, isolated low-poly
render that keeps its design, for Tripo's image to model (README, "From the user's picture").

    TRIPO_API_KEY=tsk_... ~/Developer/ComfyUI/.venv/bin/python -I tools/comfyui/clean_reference.py NAME CROP.png OUT.png [MODEL]

NAME picks the description below. MODEL is the image model: banana_pro (gemini-3-pro, 15 credits),
which the ships were made with, or banana2 (10 credits).
"""
import asyncio
import os
import shutil
import sys

from tripo3d import TripoClient

SHIPS = {
    "frigate": "a long, low, dark brown wooden hull with one row of small gun ports, three masts, two big plain "
               "white square sails stacked on each mast, a bowsprit with one white jib",
    "galleon": "a big, high galleon: a deep, warm brown wooden hull rising in steps to a high stern castle with "
               "windows, three masts with two big plain white square sails each, a slanting white lateen sail on "
               "the aftmost mast, a long bowsprit with a small spritsail",
    "corvette": "a mid-sized ship: a brown wooden hull with a light band along it, three masts with two or three "
                "plain white square sails each, two white jibs from the bowsprit, a small lateen sail aft",
    "brig": "a small ship: a round, deep brown wooden hull, two masts with two big plain white square sails "
            "each, a small lateen sail aft, one white jib from the bowsprit",
    "fluyt": "a small, round, pear-shaped merchant ship: a golden ochre wooden hull with a high rounded stern, "
             "two masts with two plain white square sails each, a small lateen sail aft, a short bowsprit",
}
# Buildings, seen as the harbor picture sees them, so the model stands right under its camera.
BUILDINGS = {
    # Spelled out from the user's picture (2026-11-20): banana2 made the towers round and added a fifth.
    "fort": "a castle of light warm grey stone. Exactly four tall SQUARE towers with crenellated tops, no "
            "more: two standing close together at the front left corner, one at the front right corner, one "
            "at the back right corner. Crenellated curtain walls between them round a courtyard. Behind the "
            "front wall on the left a hall with an orange-red tiled gable roof and a dark grey gable beside "
            "it. The front wall has two large round arches at ground level and a dark horizontal band above "
            "them; the long right wall has one long dark band. Seen from the front and a little from the "
            "left, as in the picture",
    "kontor": "a plain three-storey house of pale grey-green plaster with a red tiled gable roof and one "
              "short ROUND chimney on the roof's left half. The gable end faces left: two small windows on "
              "each floor, one small window up in the gable, and a brown wooden door at the bottom. The long "
              "front faces right: four small blue-framed windows on each of the three floors and a dark "
              "brown door at its right end. Seen from the front left, as in the picture",
    "market": "a small market square: five or six wooden stalls with sloping cloth awnings in red, blue and "
              "white, counters with crates and baskets of goods, a few sacks and barrels between them",
    "shipyard": "a shipyard on the shore: a tall frame of rough timber posts and beams with a cradle in it, a "
                "fenced wooden crib beside it, and a heap of logs on the ground",
    # The town's factories, from the original's MPRODS sprites in the town's grey (tools/comfyui/crops):
    # pose a is the town's first good, b its second; 1-3 the lot's size. Grey walls, so the game can tint
    # them in the builder's colour; red roofs as every builder's.
    "factory_a1": "a tall narrow house of grey plaster, four storeys with rows of small windows, a steep red "
                  "tiled roof, and a low one-storey wing with its own red roof at its left front",
    "factory_a2": "a tall middle building of grey plaster, three storeys with rows of windows and a red tiled "
                  "gable roof, with a lower wing on each side, each with its own red roof",
    "factory_a3": "a long two-storey hall of grey plaster with a red tiled roof and rows of windows, and a "
                  "lower hall with its own red roof in front of it at the right",
    "factory_b1": "a low workshop with a sawtooth red roof built against a tall square tower of grey plaster "
                  "with rows of windows and a red hipped roof",
    "factory_b2": "a workshop with a two-step sawtooth red roof built against a tall square four-storey tower "
                  "of grey plaster with rows of windows and a red hipped roof",
    "factory_b3": "a tall square tower of grey plaster with rows of windows and a red hipped roof, with a "
                  "walled yard and a low shed at its foot",
}
# The factories' crops are the original's small pixel-art sprites: the model is told so.
SPRITE_NOTE = "The picture is a small pixel-art sprite from an old game; redraw it, do not copy its pixels. "
BUILDING_PROMPT = ("Redraw exactly this building as a clean, isolated low-poly 3D game asset render, seen from the "
                   "same angle, a little from above, on a plain light grey background. Keep its simple design and "
                   "proportions: {}. Flat-shaded, few large polygons, standing on a small flat patch of plain "
                   "grass cut square under it. No trees, no people, no animals, no other buildings, no shadow.")
PROMPT = ("Redraw exactly this ship as a clean, isolated low-poly 3D game asset render, seen from the side and a "
          "little from above, bow to the right, on a plain light grey background. Keep its simple design and "
          "proportions: {}. Flat-shaded, few large polygons, smooth plain sails, no rigging clutter, no flags, "
          "no pier, no water, no shadow, no other ships.")


async def main(name: str, src: str, out: str, model: str = "banana_pro") -> None:
    prompt = PROMPT.format(SHIPS[name]) if name in SHIPS else BUILDING_PROMPT.format(BUILDINGS[name])
    if name.startswith("factory_"):
        prompt = SPRITE_NOTE + prompt
    async with TripoClient(api_key=os.environ["TRIPO_API_KEY"]) as client:
        task_id = await client.image_to_image(src, prompt=prompt, model=model)
        task = await client.wait_for_task(task_id, verbose=False)
        files = await client.download_task_models(task, os.path.dirname(os.path.abspath(out)))
        shutil.move(next(iter(files.values())), out)
        print(name, task_id, task.status, out)


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:5]))
