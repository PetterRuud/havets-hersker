"""Renders the masters of small.json through the command icons' icon_render.py, with this folder's
builders (build_small.py) added to its build module first.

    Blender -b -P tools/comfyui/icons/small/render.py -- tools/comfyui/icons/small/small.json OUTDIR [ID ...]

The arguments are icon_render.py's: a spec, the folder for the masters and the ids to render (all
without). A "glb" path is taken from the commands folder or, failing that, from the repo's root.
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMMANDS = os.path.join(HERE, "..", "commands")
sys.path.insert(0, HERE)
sys.path.insert(0, COMMANDS)
import build  # noqa: E402
import build_small  # noqa: E402

for name, value in vars(build_small).items():
    if callable(value) and not name.startswith("__"):
        setattr(build, name, value)
runpy.run_path(os.path.join(COMMANDS, "icon_render.py"), run_name="__main__")
