"""A Tripo model of a trade good rendered for the goods icons (assets/ui/ny/goods.png): seen from
above at a slant, three-quarter on, in the town factories' light (tools/blender/factory_sprite.py: the
sun from the right and a little behind), on a clear background. The model is fitted so its outline
fills the same share of the picture whatever its shape; tools/comfyui/goods/make_sheet.py crops,
outlines and shadows it into the sheets.

    Blender -b -P tools/blender/goods_icon.py -- IN.glb OUT.png [yaw=DEG] [elev=DEG] [rx=DEG] [ry=DEG]
        [rz=DEG] [sx=F] [sy=F] [sz=F] [sun=DEG] [sunel=DEG] [energy=W] [sky=S] [fill=F] [samples=N] [size=PX]
        [paint=R,G,B] [metallic=F] [rough=F]

rx, ry and rz turn the model about those axes first (in that order), to stand up or lay down what
Tripo made lying or standing; yaw then turns it about the vertical, so a front view is yaw=0 and a
three-quarter one is yaw=30 or so (positive turns its left side towards the camera; a Tripo
text-to-model faces the camera at yaw=-90). sx, sy and sz stretch it along those axes after the
turns (sz=0.6 flattens a block Tripo made too tall). elev is the
camera's height above the ground in degrees (30). sun is the light's bearing clockwise from the
camera's line of sight (80: from the right, a little behind) and sunel its height (50); energy (4)
and sky (0.3) as factory_sprite.py. fill is the share of the picture's side the model's larger
extent takes (0.9). size is the picture's side (192).
"""
import math
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
opts = dict(a.split("=", 1) for a in argv[2:] if "=" in a)
num = lambda k, d: float(opts.get(k, d))
yaw = math.radians(num("yaw", 30))
elev = math.radians(num("elev", 30))
sun = math.radians(num("sun", 80))
sunel = math.radians(num("sunel", 50))
fill = num("fill", 0.9)
size = int(num("size", 192))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.context.view_layer.update()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
# Bake each mesh's whole transform (its parents' too) into its data before joining.
for o in meshes:
    mw = o.matrix_world.copy()
    o.parent = None
    o.data.transform(mw)
    o.matrix_world = Matrix.Identity(4)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
for o in list(bpy.context.scene.objects):
    if o is not obj:
        bpy.data.objects.remove(o)

# paint=R,G,B replaces the model's own texture with one plain material of that colour (sRGB 0-255),
# metallic=F and rough=F its finish: for a good whose Tripo texture came out the wrong metal (the
# silver bar Tripo made gold).
if "paint" in opts:
    rgb = [int(c) / 255.0 for c in opts["paint"].split(",")]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    paint = bpy.data.materials.new("paint")
    paint.use_nodes = True
    p_bsdf = paint.node_tree.nodes["Principled BSDF"]
    p_bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    p_bsdf.inputs["Metallic"].default_value = num("metallic", 0.0)
    p_bsdf.inputs["Roughness"].default_value = num("rough", 0.5)
    obj.data.materials.clear()
    obj.data.materials.append(paint)

for axis in "xyz":
    a = num("r" + axis, 0)
    if a:
        obj.data.transform(Matrix.Rotation(math.radians(a), 4, axis.upper()))
obj.data.transform(Matrix.Diagonal((num("sx", 1), num("sy", 1), num("sz", 1), 1)))


def bounds():
    pts = [v.co for v in obj.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


# Stand it on the ground at the middle, two units across its largest side, turned by yaw.
lo, hi = bounds()
obj.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
obj.data.transform(Matrix.Scale(2.0 / max(hi - lo), 4))
obj.data.transform(Matrix.Rotation(yaw, 4, "Z"))

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(num("samples", 64))
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = size

w = bpy.data.worlds.new("sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = num("sky", 0.3)
sc.world = w

# The camera looks along +y from the -y side (the model's front) and down by elev. Its frame is
# the model's outline seen along that line, centred, the larger side filling `fill` of the picture.
look = Vector((0, math.cos(elev), -math.sin(elev)))
right = Vector((1, 0, 0))
up = right.cross(look)
xs = [v.co.dot(right) for v in obj.data.vertices]
ys = [v.co.dot(up) for v in obj.data.vertices]
mid = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2
cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) / fill
cam_data.clip_end = 100
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
cam.location = mid - look * 20
cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

# The sun as factory_sprite.py's: where it stands, turned clockwise (seen from above) from the line
# of sight; its light runs the other way.
toward = Vector((math.sin(sun) * math.cos(sunel), math.cos(sun) * math.cos(sunel), math.sin(sunel)))
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = num("energy", 4)
sun_data.angle = math.radians(2.0)
sun_obj = bpy.data.objects.new("sun", sun_data)
sc.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("FACES", len(obj.data.polygons))
