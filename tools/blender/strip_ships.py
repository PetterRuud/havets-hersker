"""Cuts the user's Tripo model of the lower pier (tools/blender/models/lower_pier.glb) down to its two
hulls: drops the pier behind them and everything above each hull's rail (the thin sails and masts),
so the scene can rig them with build_models' sails.

    Blender -b -P tools/blender/strip_ships.py -- CUT_GALLEON CUT_FLUYT
"""
import os, sys
import bpy, bmesh

# Blender's own models stand outside assets/ (models/.gdignore), so the game neither imports nor ships them.
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
SRC = os.path.join(MODELS, "lower_pier.glb")
OUT = os.path.join(MODELS, "lower_hulls.glb")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
cut_g = float(argv[0]) if argv else 0.105
cut_f = float(argv[1]) if len(argv) > 1 else 0.085
SPLIT_X = 0.05     # the galleon lies left of this, the fluyt right
FRONT_Y = -0.08    # the ships stand in front of this; the pier behind it

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(SRC))
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new()
bm.from_mesh(obj.data)
drop = []
for f in bm.faces:
    c = f.calc_center_median()
    cut = cut_g if c.x < SPLIT_X else cut_f
    if c.y > FRONT_Y or c.z > cut:
        drop.append(f)
bmesh.ops.delete(bm, geom=drop, context="FACES")
bm.to_mesh(obj.data)
bm.free()
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(OUT), use_selection=True, export_format="GLB")
print("STRIPPED", len(obj.data.polygons), "faces ->", OUT)
