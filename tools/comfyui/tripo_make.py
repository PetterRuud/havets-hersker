"""The models of issue #31, made through the signed-in `tripo` command line tool: for each asset in
tripo_make.json a reference picture (text to image, or image to image from a crop of the original), then
image to model from that picture. Look at the picture before paying for the model.

    PYTHON -I tools/comfyui/tripo_make.py image [ID ...]      # the pictures that are missing (refs/ID.png)
    PYTHON -I tools/comfyui/tripo_make.py model [ID ...]      # the models that are missing (the asset's "glb")
    PYTHON -I tools/comfyui/tripo_make.py sheet OUT.jpg [ID ...]   # refs and previews side by side

What is there already is skipped, so a run can be broken off and taken up again; to make one anew, move
its file away first. A model comes as 40 MB, so tools/blender/slim_glb.py cuts it to a few hundred KB
before it takes its place ("slim" in an asset gives that tool's options). tripo_made.json keeps what was
sent and paid for each; the service's preview pictures go to .shots/tripo_previews. Credits are the Open API's
($0.01 each), not the web studio's; `tripo balance` shows them. PYTHON is ~/Developer/ComfyUI/.venv.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, "tripo_make.json")))
MADE = os.path.join(HERE, "tripo_made.json")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PREVIEWS = os.path.join(ROOT, ".shots", "tripo_previews")
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"


def run(args: list, want: str, out: str) -> dict:
    """One job of the command line tool: its answer's file (ending in want) moved to out, the task and price."""
    work = tempfile.mkdtemp()
    done = subprocess.run(["tripo"] + args + ["-o", work, "--json", "--yes"], capture_output=True, text=True,
                          env={**os.environ, "TRIPO_CLIENT_APP": "claude"})
    if done.returncode:
        print(done.stdout[-600:], done.stderr[-600:])
        sys.exit("tripo stopped with %d" % done.returncode)
    answer = json.loads(done.stdout.strip().splitlines()[-1])
    found = sorted(f for f in glob.glob(os.path.join(work, "**", "*"), recursive=True) if f.endswith(want))
    found = [f for f in found if not os.path.basename(f).startswith("preview")] or found
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.move(found[0], out)
    for f in glob.glob(os.path.join(work, "**", "preview.png"), recursive=True):
        os.makedirs(PREVIEWS, exist_ok=True)
        shutil.move(f, os.path.join(PREVIEWS, os.path.basename(out).rsplit(".", 1)[0] + (".model" if want == ".glb" else ".image") + ".png"))
    shutil.rmtree(work, ignore_errors=True)
    return {"task": answer.get("task_id"), "credits": answer.get("credits_consumed")}


def note(name: str, key: str, value: dict) -> None:
    made = json.load(open(MADE)) if os.path.exists(MADE) else {}
    made.setdefault(name, {}).setdefault(key, []).append(value)
    json.dump(made, open(MADE, "w"), indent="\t", sort_keys=True)
    print(name, key, value, flush=True)


def image(name: str, asset: dict) -> None:
    out = os.path.join(HERE, "refs", name + ".png")
    if os.path.exists(out) or "prompt" not in asset:
        return
    model = asset.get("image_model", SPEC["image_model"])
    prompt = asset["prompt"] + " " + asset.get("style", SPEC["style"])
    flags = ["--model", model, "-p", "aspect_ratio=" + asset.get("aspect", "1:1"), "-p", "size=" + asset.get("size", SPEC["image_size"])]
    if "from" in asset:
        args = ["generate", "image-to-image"] + [os.path.join(HERE, f) for f in asset["from"]] + ["--prompt", prompt] + flags
    else:
        args = ["generate", "text-to-image", prompt] + flags
    note(name, "image", {**run(args, ".png", out), "model": model})


def model(name: str, asset: dict) -> None:
    if "glb" not in asset:
        return
    out = os.path.join(HERE, asset["glb"])
    if os.path.exists(out):
        return
    params = {**SPEC["model_params"], **asset.get("params", {})}
    args = ["generate", "image-to-model", os.path.join(HERE, "refs", name + ".png"), "--model", SPEC["model"]]
    for k, v in params.items():
        args += ["-p", "%s=%s" % (k, str(v).lower() if isinstance(v, bool) else v)]
    raw = os.path.join(tempfile.mkdtemp(), os.path.basename(out))
    paid = run(args, ".glb", raw)
    note(name, "model", {**paid, "model": SPEC["model"], "params": params})
    slim(raw, out, asset)


def slim(raw: str, out: str, asset: dict) -> None:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", os.path.join(ROOT, "tools/blender/slim_glb.py"), "--", raw, out]
                   + ["%s=%s" % kv for kv in asset.get("slim", {}).items()], check=True, stdout=subprocess.DEVNULL)


def sheet(out: str, names: list) -> None:
    import cv2
    import numpy as np
    cells = []
    for name in names:
        row = []
        for path in (os.path.join(HERE, "refs", name + ".png"), os.path.join(PREVIEWS, os.path.basename(SPEC["assets"][name].get("glb", "-"))[:-4] + ".model.png")):
            im = cv2.imread(path)
            box = np.full((360, 360, 3), 60, np.uint8)
            if im is not None:
                k = 360 / max(im.shape[:2])
                im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)[:360, :360]
                box[:im.shape[0], :im.shape[1]] = im
            row.append(box)
        cv2.putText(row[0], name, (6, 350), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 200), 2)
        cells.append(np.vstack(row))
    while len(cells) % 6:
        cells.append(np.zeros_like(cells[0]))
    cv2.imwrite(out, np.vstack([np.hstack(cells[i:i + 6]) for i in range(0, len(cells), 6)]))


def main() -> None:
    what, rest = sys.argv[1], sys.argv[2:]
    if what == "sheet":
        out, rest = rest[0], rest[1:]
    names = rest or list(SPEC["assets"])
    if what == "sheet":
        return sheet(out, names)
    for name in names:
        {"image": image, "model": model}[what](name, SPEC["assets"][name])


if __name__ == "__main__":
    main()
