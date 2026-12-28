"""A GLB seen as the harbor camera sees the ships (pitch 71), ink lines, on the harbor's sea.
   Blender -b -P glb_preview.py -- IN.glb OUT.png"""
import math, sys, bpy
from mathutils import Vector
src, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
for o in bpy.context.scene.objects:
    if o.parent is None and o is not root: o.parent = root
s = 6.0 / max(hi - lo)
root.scale = (s, s, s)
root.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
root.rotation_euler[2] = float(__import__("os").environ.get("YAW", "1.87"))
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0.0))
m = bpy.data.materials.new("sea"); m.diffuse_color = (0.24, 0.48, 0.62, 1)
m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.24, 0.48, 0.62, 1)
bpy.context.active_object.data.materials.append(m)
sc = bpy.context.scene
w = bpy.data.worlds.new("w"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
sc.world = w
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(58), 0, math.radians(-55)))
bpy.context.active_object.data.energy = 2.4
pitch = math.radians(float(sys.argv[-1]) if len(sys.argv[sys.argv.index("--") + 1:]) > 2 else 71.0)
d = 17.0
bpy.ops.object.camera_add(location=(0, -d * math.sin(pitch), d * math.cos(pitch) + 2.6), rotation=(pitch, 0, 0))
sc.camera = bpy.context.active_object; sc.camera.data.lens = 50
sc.view_settings.view_transform = "Standard"
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.0
ls = bpy.context.view_layer.freestyle_settings.linesets
ln = ls[0] if ls else ls.new("ink")
if ln.linestyle is None: ln.linestyle = bpy.data.linestyles.new("ink")
ln.linestyle.color = (0.1, 0.08, 0.07)
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 640, 440
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("FACES", sum(len(o.data.polygons) for o in meshes))
