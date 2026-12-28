"""One master for the armory and object icons (assets/ui/ny/x4/gicons.png, objects.png): a Tripo model,
or a shape built here, seen from above at a slant in the town factories' light, on a clear background,
fitted so its outline fills the same share of the picture whatever its shape. A copy of
tools/blender/goods_icon.py (the goods icons) with what these icons need besides; make_sheets.py in
this folder crops, outlines and shadows the masters into the sheets.

    Blender -b -P tools/comfyui/icons/things/icon_render.py -- IN OUT.png [key=value ...]

IN is a .glb, or a shape built here:
    shot:N   a triangular pile of iron balls N layers high, a face to the camera at yaw=0
    ball     one red ball (the calibre dots over the cannons)

The options as goods_icon.py's: yaw, elev, rx/ry/rz, sx/sy/sz, sun, sunel, energy, sky, fill, samples,
size. And:
    dup=N dupx=F dupy=F   N copies of the model in a row, each (dupx, dupy) on from the last in the
                          model's own units (two across), before yaw: the cannons standing together
    marble=1              every material a pale grey polished marble (the statue)
    plinth=F              a round marble foot under it, F of its width across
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


def material(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb + (1,)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def ball(loc, r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=loc)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


if src.startswith("shot:"):
    # A triangular pile (the original's are steep, pointed heaps): layer k from the ground is a
    # triangle of n - k balls a side, resting in the hollows of the one below, r * sqrt(8/3) higher.
    # One face looks along -y, at the camera at yaw=0.
    n = int(src.split(":")[1])
    iron = material("iron", (0.1, 0.1, 0.105), 0.42, 0.7)
    for k in range(n):
        m = n - k
        cells = [(j + i / 2, i * math.sqrt(3) / 2) for i in range(m) for j in range(m - i)]
        cx = sum(c[0] for c in cells) / len(cells)
        cy = sum(c[1] for c in cells) / len(cells)
        for x, y in cells:
            ball(((x - cx) * 2, (y - cy) * 2, 1 + k * math.sqrt(8 / 3)), 1, iron)
elif src == "ball":
    ball((0, 0, 1), 1, material("red", (0.55, 0.012, 0.01), 0.25))
else:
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

for axis in "xyz":
    a = num("r" + axis, 0)
    if a:
        obj.data.transform(Matrix.Rotation(math.radians(a), 4, axis.upper()))
obj.data.transform(Matrix.Diagonal((num("sx", 1), num("sy", 1), num("sz", 1), 1)))


def bounds():
    pts = [v.co for v in obj.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


def stand():
    """On the ground at the middle, two units across its largest side."""
    lo, hi = bounds()
    obj.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    obj.data.transform(Matrix.Scale(2.0 / max(hi - lo), 4))


stand()

if num("marble", 0):
    stone = material("marble", (0.78, 0.77, 0.74), 0.32)
    obj.data.materials.clear()
    obj.data.materials.append(stone)

copies = int(num("dup", 1))
if copies > 1:
    step = Vector((num("dupx", 0), num("dupy", 0), 0))
    one = obj.data.copy()
    for i in range(1, copies):
        o = bpy.data.objects.new("copy", one.copy())
        o.data.transform(Matrix.Translation(step * i))
        bpy.context.scene.collection.objects.link(o)
        o.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()
    stand()

if num("plinth", 0):
    lo, hi = bounds()
    r = num("plinth", 0) * (hi.x - lo.x) / 2
    h = r * 0.9
    obj.data.transform(Matrix.Translation(Vector((0, 0, h))))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=h, location=(0, 0, h / 2))
    foot = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    foot.data.materials.append(obj.data.materials[0] if num("marble", 0) else material("stone", (0.7, 0.7, 0.68), 0.35))
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()
    stand()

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
