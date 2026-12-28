"""Renders the masters of the kontor's and the transfer's ships and buttons (icons.json here) in
Blender, with the command icons' renderer (tools/comfyui/icons/commands/icon_render.py) and its
builders, to which the battle boards' (tools/comfyui/battle/boards/build_battle.py: the Tripo hulls,
the wreck) and this folder's (build_kontor.py) are added first. Nothing in those folders changes.

    Blender -b -P tools/comfyui/kontor_ny/kontor_render.py -- OUTDIR [ID ...]
"""
import json
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
COMMANDS = os.path.join(ROOT, "tools/comfyui/icons/commands")
BOARDS = os.path.join(ROOT, "tools/comfyui/battle/boards")
sys.path.insert(0, COMMANDS)
sys.path.insert(0, BOARDS)
sys.path.insert(0, HERE)
import build  # noqa: E402
import build_battle  # noqa: E402
import build_kontor  # noqa: E402

for module in (build_battle, build_kontor):
    for name in dir(module):
        if not name.startswith("_") and not hasattr(build, name):
            setattr(build, name, getattr(module, name))

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir = argv[0]
wanted = set(argv[1:])
spec = json.load(open(os.path.join(HERE, "icons.json")))
icons = [i for i in spec["icons"] if not wanted or i["id"] in wanted]
os.makedirs(out_dir, exist_ok=True)
expanded = os.path.join(out_dir, "_icons_expanded.json")
json.dump({"view": spec.get("view", {}), "icons": icons}, open(expanded, "w"))
sys.argv = [sys.argv[0], "--", expanded, out_dir]
runpy.run_path(os.path.join(COMMANDS, "icon_render.py"), run_name="__main__")
