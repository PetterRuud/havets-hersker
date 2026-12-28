"""Renders the masters of the command and control icons (icons.json) in Blender, one or many in
one run, each to render/<id>.png (or render/<id>_<k>.png for the wheel's turns).

    Blender -b -P tools/comfyui/icons/commands/icon_render.py -- icons.json OUTDIR [ID ...]

An icon is a list of parts, each a Tripo model ("glb", a path from this folder or the repo) or a
subject built in code ("build", a function of build.py with its "args"). A part is turned upright
first ("orient", degrees about x, y, z), then, for a glb or with "size", centred on the ground and
scaled so its largest side is "size" (2), then turned ("rot") and moved ("at"), and last cut down to
the box "keep" ([[x0, x1], [y0, y1], [z0, z1]], null where it is not cut). The whole is turned by the
view's yaw about the vertical.

The view and light follow tools/blender/goods_icon.py (the goods icons, after the town factories'
light): an orthographic camera elev degrees above the ground looking along +y, the sun at bearing
sun (80: from the right, a little behind) and height sunel (50), energy 4 and the sky's fill sky
(0.6). The frame is fitted to the outline (fill 0.9 of its larger side) unless the view gives
"frame" (the ortho scale) and "center" (x, y on the picture), as the wheel's turns keep one frame.

Parts with a "layer" (0 the hindmost) are rendered once more a layer at a time in the same frame, to
render/<id>_L<n>.png, so make_sheets.py can put a dark line round each where they lie over each other.
"""
import glob
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
import build  # noqa: E402
import build_front  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
spec = json.load(open(argv[0]))
out_dir = argv[1]
wanted = argv[2:]
VIEW = spec.get("view", {})


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bake(objs):
    """Each mesh's whole transform (its parents' too) put into its data."""
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)


def transform(objs, m):
    for o in objs:
        o.data.transform(m)


def bounds(objs):
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


def rot_matrix(r):
    m = Matrix.Identity(4)
    for i, axis in enumerate("XYZ"):
        if r[i]:
            m = Matrix.Rotation(math.radians(r[i]), 4, axis) @ m
    return m


def recolor(objs, rule):
    """Moves the texture pixels whose hue lies in rule["hue"] (degrees, from, to) to the hue
    rule["to"], their saturation times rule["sat"] and their value times rule["val"] (a Tripo texture
    with patches of a wrong colour, the captain's purple skin, or one darker than the original's)."""
    import numpy as np
    done = set()
    for o in objs:
        for slot in o.material_slots:
            if slot.material is None or not slot.material.node_tree:
                continue
            for node in slot.material.node_tree.nodes:
                img = getattr(node, "image", None)
                if img is None or img.name in done:
                    continue
                done.add(img.name)
                px = np.empty(len(img.pixels), np.float32)
                img.pixels.foreach_get(px)
                p = px.reshape(-1, 4)
                r, g, b = p[:, 0], p[:, 1], p[:, 2]
                mx, mn = p[:, :3].max(1), p[:, :3].min(1)
                d = np.maximum(mx - mn, 1e-6)
                h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
                s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
                lo, hi = rule["hue"]
                sel = (h >= lo) & (h <= hi) & (s > 0.15)
                h2 = np.where(sel, rule["to"], h)
                s2 = np.where(sel, s * rule.get("sat", 1.0), s)
                v = np.where(sel, np.minimum(mx * rule.get("val", 1.0), 1.0), mx)
                c = v * s2
                hp = (h2 / 60) % 6
                x = c * (1 - np.abs(hp % 2 - 1))
                z = np.zeros_like(c)
                k = hp.astype(int)
                rgb = np.select([k[:, None] == i for i in range(6)],
                                [np.stack(t, 1) for t in ((c, x, z), (x, c, z), (z, c, x), (z, x, c), (x, z, c), (c, z, x))])
                rgb += (v - c)[:, None]
                p[sel, :3] = rgb[sel]
                img.pixels.foreach_set(p.reshape(-1))
                img.update()


def add_part(part):
    before = set(bpy.context.scene.objects)
    if "glb" in part:
        bpy.ops.import_scene.gltf(filepath=model_path(part["glb"]))
        bpy.context.view_layer.update()
        new = [o for o in bpy.context.scene.objects if o not in before]
        objs = [o for o in new if o.type == "MESH"]
        bake(objs)
        for o in new:
            if o.type != "MESH":
                bpy.data.objects.remove(o)
        for rule in part.get("recolor", []):
            recolor(objs, rule)
    else:
        maker = getattr(build, part["build"], None) or getattr(build_front, part["build"])
        objs = maker(**part.get("args", {}))
    transform(objs, rot_matrix(part.get("orient", (0, 0, 0))))
    if "glb" in part or "size" in part:
        lo, hi = bounds(objs)
        transform(objs, Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
        transform(objs, Matrix.Scale(part.get("size", 2.0) / max(hi - lo), 4))
    sc = part.get("scale")
    if sc is not None:
        s = sc if isinstance(sc, list) else [sc] * 3
        transform(objs, Matrix.Diagonal((s[0], s[1], s[2], 1)))
    transform(objs, rot_matrix(part.get("rot", (0, 0, 0))))
    transform(objs, Matrix.Translation(Vector(part.get("at", (0, 0, 0)))))
    if "keep" in part:
        keep(objs, part["keep"])
    return objs


def keep(objs, box):
    """Cuts the meshes off at the box's sides."""
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for axis, ends in enumerate(box):
            for end, out in zip(ends or (), (-1, 1)):
                normal = Vector([out if k == axis else 0 for k in range(3)])
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=normal * end * out, plane_no=normal, clear_outer=True)
        bm.to_mesh(o.data)
        bm.free()


def render(icon, out, turn=None):
    reset()
    view = {**VIEW, **icon.get("view", {})}
    objs = []
    layers = {}
    for part in icon["parts"]:
        new = add_part(part)
        objs += new
        if "layer" in part:
            layers.setdefault(part["layer"], []).extend(new)
    yaw = view.get("yaw", 0) + (turn or 0)
    transform(objs, Matrix.Rotation(math.radians(yaw), 4, "Z"))

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(view.get("samples", 64))
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    size = view.get("size", 192)
    sc.render.resolution_x = int(view.get("width", size))
    sc.render.resolution_y = int(view.get("height", size))

    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.8, 0.9, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = view.get("sky", 0.6)
    sc.world = w

    elev = math.radians(view.get("elev", 30))
    look = Vector((0, math.cos(elev), -math.sin(elev)))
    right = Vector((1, 0, 0))
    up = right.cross(look)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.clip_end = 1000
    aspect = sc.render.resolution_x / sc.render.resolution_y
    if "frame" in view:
        cam_data.ortho_scale = view["frame"]
        cx, cy = view.get("center", (0, 0))
        lo, hi = bounds(objs)
        mid = right * cx + up * cy + Vector((0, 0, (lo.z + hi.z) / 2))
        mid = mid - look * mid.dot(look)
    else:
        xs = [(o.matrix_world @ v.co).dot(right) for o in objs for v in o.data.vertices]
        ys = [(o.matrix_world @ v.co).dot(up) for o in objs for v in o.data.vertices]
        mid = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2
        wx, wy = max(xs) - min(xs), max(ys) - min(ys)
        cam_data.ortho_scale = max(wx, wy * aspect) / view.get("fill", 0.9) if aspect >= 1 else \
            max(wx / aspect, wy) / view.get("fill", 0.9)
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = mid - look * 200
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    sun = math.radians(view.get("sun", 80))
    sunel = math.radians(view.get("sunel", 50))
    toward = Vector((math.sin(sun) * math.cos(sunel), math.cos(sun) * math.cos(sunel), math.sin(sunel)))
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = view.get("energy", 4)
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("sun", sun_data)
    sc.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)
    for old in glob.glob(glob.escape(out[:-4]) + "_L[0-9].png"):
        os.remove(old)
    for n, own in sorted(layers.items()):
        for o in objs:
            o.hide_render = o not in own
        sc.render.filepath = out[:-4] + "_L%d.png" % n
        bpy.ops.render.render(write_still=True)


def model_path(path):
    if os.path.isabs(path):
        return path
    here = os.path.join(HERE, path)
    return here if os.path.exists(here) else os.path.join(ROOT, path)


for icon in spec["icons"]:
    if wanted and icon["id"] not in wanted:
        continue
    missing = [p["glb"] for p in icon["parts"] if "glb" in p and not os.path.exists(model_path(p["glb"]))]
    if missing:
        print("SKIP", icon["id"], "no", ", ".join(missing))
        continue
    turns = icon.get("turns")
    if turns:
        for k, t in enumerate(turns):
            render(icon, os.path.join(out_dir, "%s_%d.png" % (icon["id"], k)), t)
    else:
        render(icon, os.path.join(out_dir, icon["id"] + ".png"))
