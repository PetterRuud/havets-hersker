"""One ship from build_models.py, seen as the harbor camera sees the ships, for comparing with the
user's picture.   Blender -b -P tools/blender/ship_preview.py -- OUT.png KIND"""
import math, os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harbor_scene as hs  # noqa: E402  (palette and ship kinds)
bm = hs.bm

argv = sys.argv[sys.argv.index("--") + 1:]
out, kind = os.path.abspath(argv[0]), argv[1]
bm.clear()
specs = hs.SHIP_KINDS
obj = bm.ship(kind, **specs[kind])
obj.rotation_euler[2] = math.pi + 0.3
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.01))
bpy.context.active_object.data.materials.append(bm.mat("sea") if "sea" in bm.PALETTE else None)
scene = bpy.context.scene
world = bpy.data.worlds.new("w"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
scene.world = world
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(58), 0, math.radians(-55)))
bpy.context.active_object.data.energy = 2.4
bpy.context.active_object.data.angle = math.radians(14)
pitch = math.radians(hs.PITCH)
d = 11.0
bpy.ops.object.camera_add(location=(0, -d * math.sin(pitch), d * math.cos(pitch) + 1.2), rotation=(pitch, 0, 0))
scene.camera = bpy.context.active_object
scene.camera.data.lens = 50
scene.view_settings.view_transform = "Standard"
scene.render.use_freestyle = True
scene.render.line_thickness_mode = "ABSOLUTE"
scene.render.line_thickness = 1.0
ls = bpy.context.view_layer.freestyle_settings.linesets
lineset = ls[0] if ls else ls.new("ink")
if lineset.linestyle is None:
    lineset.linestyle = bpy.data.linestyles.new("ink")
lineset.linestyle.color = (0.1, 0.08, 0.07)
scene.render.resolution_x, scene.render.resolution_y = 640, 440
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
