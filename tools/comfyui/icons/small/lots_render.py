"""The town's two factories as line drawings, for the lot outline the town shows while a build
button is armed (GCURSORS chunk 1). make_small.py draws the outlines from corners read off these
drawings (LOT_LINES); it does not read the drawings themselves.

    Blender -b -P tools/comfyui/icons/small/lots_render.py -- OUTDIR

Each is the Tripo model the town's factories are rendered from (tools/comfyui/town/tripo/
factory_a.glb and factory_b.glb, make_factories.py), turned as there (yaw 225 and 315) and seen as
tools/blender/factory_sprite.py sees it, orthographic, 30 degrees above the ground. The original's
outline is the building's walls and roofs only, so the model is cut down to them first: a (its tiles
and windows modelled) remeshed into one closed shell of 0.03-unit voxels, then each collapsed to a
few hundred faces (a 200, b 300), which takes off the windows, doors and tiles, and the faces lying
nearly in one plane merged (a planar decimate, 12 degrees); then Freestyle draws the visible
silhouette, borders and creases (faces meeting at under 140 degrees) one pixel wide over a holdout, which leaves only the
lines in the picture (OUTDIR/lot_a.png, lot_b.png, 1024 px, the line in the alpha). A few
short strokes of the windows and ledges are left in them.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TRIPO = os.path.join(ROOT, "tools", "comfyui", "town", "tripo")
# kind, model, yaw, voxel size (0: none), faces after the collapse. Type a (Smart Mesh, its roof tiles
# and windows modelled) is remeshed into one closed shell first, or the collapse tears it apart; b
# (HD, 300 k faces) collapses cleanly as it is.
KINDS = [("a", "factory_a.glb", 225, 0.03, 200), ("b", "factory_b.glb", 315, 0.0, 300)]
ELEV = 30
SIZE = 1024
PLANAR = 12      # degrees: faces closer than this to one plane are merged
CREASE = 140     # degrees: faces meeting at a sharper angle draw a line

out_dir = sys.argv[sys.argv.index("--") + 1]


def render(kind, model, yaw, voxel, faces):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(TRIPO, model))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    # Stand it on the ground, two units across its larger side, turned by yaw (factory_sprite.py).
    pts = [v.co for v in obj.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    obj.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    obj.data.transform(Matrix.Scale(2.0 / max(hi.x - lo.x, hi.y - lo.y), 4))
    obj.data.transform(Matrix.Rotation(math.radians(yaw), 4, "Z"))
    # Tripo's loose seams welded, so the shell is whole.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    # The windows, doors and tiles go first: the mesh collapsed to a few hundred faces keeps only
    # the walls and roofs (the original's outline draws nothing else).
    if voxel:
        rem = obj.modifiers.new("remesh", "REMESH")
        rem.mode = "VOXEL"
        rem.voxel_size = voxel
        bpy.ops.object.modifier_apply(modifier="remesh")
    col = obj.modifiers.new("collapse", "DECIMATE")
    col.decimate_type = "COLLAPSE"
    col.ratio = min(1.0, faces / max(1, len(obj.data.polygons)))
    bpy.ops.object.modifier_apply(modifier="collapse")
    # The nearly flat faces merged, so a wall or a roof is one face with clean edges.
    dec = obj.modifiers.new("planar", "DECIMATE")
    dec.decimate_type = "DISSOLVE"
    dec.angle_limit = math.radians(PLANAR)
    bpy.ops.object.modifier_apply(modifier="planar")
    # Only the lines show: the faces are a holdout.
    m = bpy.data.materials.new("holdout")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    hold = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(hold.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    obj.data.materials.clear()
    obj.data.materials.append(m)

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(CREASE)
    fs.use_culling = False
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
    ls.select_by_visibility = True
    ls.visibility = "VISIBLE"
    ls.select_by_edge_types = True
    for attr in ("select_silhouette", "select_border", "select_crease", "select_external_contour"):
        setattr(ls, attr, True)
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("line")
    ls.linestyle.color = (0, 0, 0)
    ls.linestyle.thickness = 1.0

    elev = math.radians(ELEV)
    look = Vector((0, math.cos(elev), -math.sin(elev)))
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    pts = [v.co for v in obj.data.vertices]
    height = max(p.z for p in pts)
    cam_data.ortho_scale = max(3.0, height * 1.5)
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    target = Vector((0, 0, height * 0.45))
    cam.location = target - look * 50
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = os.path.join(out_dir, "lot_%s.png" % kind)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)


for spec in KINDS:
    render(*spec)
