"""Makes the port's Tripo models one after another: the crop, the cleaned reference (image-to-image),
the model (ComfyUI's Tripo node, image to model with smart low poly), and the flat GLB the game loads
(tools/blender/tripo_to_flat.py). A step already done is skipped, so a run that stops can be run again.

    TRIPO_API_KEY=tsk_... ~/Developer/ComfyUI/.venv/bin/python -I tools/comfyui/make_assets.py [--dry-run] [NAME ...]

ComfyUI must be running at 127.0.0.1:8188 with the same key (README). With no names, every asset in
ASSETS; --dry-run prints what would be made and what it costs, and spends nothing. The API takes one
generation at a time, so nothing runs in parallel.
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import clean_reference  # noqa: E402

COMFY = "http://127.0.0.1:8188"
COMFY_DIR = os.path.expanduser("~/Developer/ComfyUI")
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
PICTURE = os.path.join(ROOT, "assets", "harbor", "ny", "harbor.png")
MADE = os.path.join(HERE, "made.json")
# Credits (developers.tripo3d.ai/en/pricing, 2026-11-20): the image model's redraw, then image to
# model with standard texture (30) and smart low poly (+10).
REDRAW = {"banana2": 10, "banana_pro": 15}
MODEL = 40

# The built mills' heights, walls and roof (LowpolyBuilder.mill: the tallest block times the size's k,
# plus its roof).
FACTORY_HEIGHT = {"a1": 2.6, "a2": 3.0, "a3": 2.4, "b1": 2.6, "b2": 3.0, "b3": 3.1}

# name: where its crop comes from (a box on the 640 x 480 picture, Harbor.PICTURE_PARTS, or a file
# in crops/ made by hand), the image model, and the converter's arguments after the width.
ASSETS = {
    "fort": {"box": (206, 126, 88, 67), "redraw": "banana2", "width": 6, "args": ["base=0.15", "gain=0.68"]},
    "kontor": {"box": (307, 146, 80, 69), "redraw": "banana2", "width": 4, "args": ["base=0.15", "gain=0.68"]},
    "market": {"box": (380, 146, 114, 69), "redraw": "banana2", "width": 7, "args": ["base=0.15", "gain=0.75"]},
    # The redraw made the picture's sand square into a tan block: dropped, the sand stays the picture's.
    "shipyard": {"box": (431, 240, 194, 94), "redraw": "banana2", "width": 9,
                 "args": ["base=0.15", "gain=0.75", "drop=0.74,0.66,0.5,0.25"]},
    # As wide as LowpolyBuilder.mill's lot at each size (3.1 x 0.8, 0.9, 1.0), and at most 15% taller
    # than its mill (the walls and roof of each pose and size), so the Tripo towers do not stand over
    # the town.
    **{f"factory_{p}{n}": {"redraw": "banana2", "width": round(3.1 * (0.7 + 0.1 * n), 2),
                           "args": ["base=0.15", "gain=0.75", "height=%.2f" % (FACTORY_HEIGHT[p + str(n)] * 1.15)]}
       for p in "ab" for n in (1, 2, 3)},
}
OUT = os.path.join(ROOT, "assets", "models", "buildings", "tripo")


def crop(name: str) -> str:
    path = os.path.join(HERE, "crops", name + ".png")
    if not os.path.exists(path):
        x, y, w, h = ASSETS[name]["box"]
        im = Image.open(PICTURE).convert("RGB")
        k = im.width / 640
        pad = 6
        c = im.crop((int((x - pad) * k), int((y - pad) * k), int((x + w + pad) * k), int((y + h + pad) * k)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        c.resize((c.width * 4, c.height * 4), Image.LANCZOS).save(path)
    return path


def made() -> dict:
    return json.load(open(MADE)) if os.path.exists(MADE) else {}


def model(name: str, ref: str) -> str:
    """Image to model with smart low poly through ComfyUI; the raw GLB's path."""
    shutil.copy(ref, os.path.join(COMFY_DIR, "input", name + "_ref.png"))
    wf = json.load(open(os.path.join(HERE, "building_image_api.json")))
    wf["1"]["inputs"]["image"] = name + "_ref.png"
    wf["2"]["inputs"]["file_prefix"] = name + "_img_"
    req = urllib.request.Request(COMFY + "/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    prompt_id = json.load(urllib.request.urlopen(req))["prompt_id"]
    while True:
        time.sleep(5)
        run = json.load(urllib.request.urlopen(f"{COMFY}/history/{prompt_id}")).get(prompt_id)
        if run and run["status"].get("completed") is not None and run["status"]["status_str"] in ("success", "error"):
            break
    if run["status"]["status_str"] != "success":
        raise RuntimeError(f"{name}: ComfyUI run failed: {run['status'].get('messages')}")
    return run["outputs"]["3"]["text"][0]


def convert(name: str, raw: str) -> str:
    spec = ASSETS[name]
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name + ".glb")
    subprocess.run([BLENDER, "-b", "-P", os.path.join(ROOT, "tools", "blender", "tripo_to_flat.py"), "--", raw, out,
                    str(spec["width"]), "building", *spec["args"]], check=True, capture_output=True)
    return out


def main() -> None:
    dry = "--dry-run" in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(ASSETS)
    done = made()
    total = 0
    for name in names:
        ref = os.path.join(HERE, "refs", name + ".png")
        steps = []
        if not os.path.exists(ref):
            steps.append(("redraw", REDRAW[ASSETS[name]["redraw"]]))
        if name not in done:
            steps.append(("model", MODEL))
        if not os.path.exists(os.path.join(OUT, name + ".glb")):
            steps.append(("convert", 0))
        cost = sum(c for _, c in steps)
        total += cost
        print(f"{name}: {', '.join(s for s, _ in steps) or 'done'} ({cost} credits)")
        if dry or not steps:
            continue
        if not os.path.exists(ref):
            asyncio.run(clean_reference.main(name, crop(name), ref, ASSETS[name]["redraw"]))
        if name not in done:
            done[name] = os.path.relpath(model(name, ref), COMFY_DIR)
            json.dump(done, open(MADE, "w"), indent=1)
        print("  ->", convert(name, os.path.join(COMFY_DIR, done[name])))
    print(f"{'would cost' if dry else 'cost'} {total} credits")


if __name__ == "__main__":
    main()
