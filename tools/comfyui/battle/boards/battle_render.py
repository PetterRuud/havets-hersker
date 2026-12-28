"""Renders the masters of the battle's symbols and controls (icons.json here) in Blender, with the
command icons' renderer (tools/comfyui/icons/commands/icon_render.py) and its builders, to which
build_battle.py's subjects are added first.

    Blender -b -P tools/comfyui/battle/boards/battle_render.py -- OUTDIR [ID ...]

An icon with same_as takes that command icon's parts, view and gain; one with variants is rendered
once per entry (its args merged into the first part's), as <id>_<k>.png.
"""
import json
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
COMMANDS = os.path.join(ROOT, "tools/comfyui/icons/commands")
sys.path.insert(0, COMMANDS)
sys.path.insert(0, HERE)
import build  # noqa: E402
import build_battle  # noqa: E402

for name in dir(build_battle):
    if not name.startswith("_") and not hasattr(build, name):
        setattr(build, name, getattr(build_battle, name))

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir = argv[0]
wanted = set(argv[1:])
spec = json.load(open(os.path.join(HERE, "icons.json")))
commands = {i["id"]: i for i in json.load(open(os.path.join(COMMANDS, "icons.json")))["icons"]}

icons = []
for icon in spec["icons"]:
    base = dict(icon)
    if "same_as" in icon:
        src = commands[icon["same_as"]]
        base = {**{k: v for k, v in src.items() if k != "id"}, **{k: v for k, v in icon.items() if k != "same_as"}}
    variants = base.pop("variants", None)
    if variants is None:
        if not wanted or base["id"] in wanted:
            icons.append(base)
        continue
    for k, args in enumerate(variants):
        one = json.loads(json.dumps(base))
        one["id"] = "%s_%d" % (base["id"], k)
        one["parts"][0]["args"] = {**one["parts"][0].get("args", {}), **args}
        if not wanted or base["id"] in wanted or one["id"] in wanted:
            icons.append(one)

os.makedirs(out_dir, exist_ok=True)
expanded = os.path.join(out_dir, "_icons_expanded.json")
json.dump({"view": spec.get("view", {}), "icons": icons}, open(expanded, "w"))
sys.argv = [sys.argv[0], "--", expanded, out_dir]
runpy.run_path(os.path.join(COMMANDS, "icon_render.py"), run_name="__main__")
