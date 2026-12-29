"""Three of the information book's seven page pictures (INFOVIEW chunk 0, 400 x 370 each) for Grafikk: ny, rendered
in Blender after the originals: the same things at the same places, in the look the mission letter's pictures and the
news films have, and with their kits (tools/comfyui/missions_ny/, tools/comfyui/news_ny/films_treasure.py's pearls).

    Blender -b -P tools/comfyui/book_ny/book_pages.py -- OUTDIR [ID ...]

writes OUTDIR/page_<n>.png at 1200 x 1110, three times the original (make_book.py render runs this, and make_book.py washes
them into the book's paper). MISSIONS_SAMPLES (96) and MISSIONS_SCALE (1.2) give a quick look: 24 and 0.8.

    page_3  the harbor: a three-master moored on the right with a sail hung out to dry, two ships lying in the middle, a
            landing stage on tall piles in the left foreground, a house and trees behind it, light on the water
    page_4  the treasure: close over an open chest that lies slanting across the page, a string of pearls hung over its
            hinge, pearls and a dark necklace on heaps of gold
    page_6  the yard: the bare ship of the mission letter's picture 14 seen from her other bow, between two rows of posts,
            a planked wall ahead of her

Places are given in the original page drawn 1000 wide (1000 x 925). The cameras of the yard and the chest were worked out
from the originals' own lines: the masts, the keel and the bowsprit; the chest's rim.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "missions_ny"))
sys.path.insert(0, os.path.join(HERE, "..", "news_ny"))
import missions_scenes as M  # noqa: E402
import missions_fire as F  # noqa: E402
import open_sea as O  # noqa: E402
import picture_surfaces as Q  # noqa: E402
import sail_ships as V  # noqa: E402
import town_buildings as TB  # noqa: E402
from films_treasure import beads, ring  # noqa: E402

W, H = M.W, M.H = 1000, 925
ASPECT = H / W


# --- The harbor ------------------------------------------------------------------------------------------

def moored(loose=(), flag=None):
    """A rig at rest: every sail furled on its yard but those in loose (mast, yard), which hang out to dry; flag is
    where one flies, how long it is and which way (degrees in the ship's frame)."""
    def rig(r, brace):
        b = math.radians(brace)
        ahead, port = Vector((math.cos(b), -math.sin(b), 0)), Vector((math.sin(b), math.cos(b), 0))
        masts = (((2.3, 0, 0.7), (2.25, 0, 8.7), (3.75, 6.1), ((3.6, 1.6), (5.8, 1.3), (7.3, 0.95)), 1.12, 1.25, 0.13),
                 ((-0.5, 0, 0.7), (-0.6, 0, 9.5), (4.05, 6.6), ((3.9, 1.75), (6.25, 1.42), (7.9, 1.04)), 1.2, 1.22, 0.13),
                 ((-3.05, 0, 0.9), (-3.2, 0, 7.7), (3.5, 5.4), ((4.95, 1.1), (6.35, 0.8)), 1.05, 1.4, 0.11))
        for i, (foot, truck, tops, tiers, side, deck, thick) in enumerate(masts):
            tiers = [(z, half, 1.6, half) for z, half in tiers]
            at = r.square_mast(foot, truck, tops, tiers, brace, side, deck, thick, set_from=9)
            for j, (z, half, _, _) in enumerate(tiers):
                c = at(z) + ahead * (thick + 0.04)
                a, e = c + port * half, c - port * half
                if (i, j) in loose:
                    low = Vector((0, 0, 1.55))
                    r.square([a.lerp(e, 0.04), e.lerp(a, 0.04)], [a.lerp(e, 0.2) - low, e.lerp(a, 0.24) - low * 0.86], ahead * 0.2, roach=0.42)
                else:
                    r.furled(a, e, 0.1 + 0.02 * half, 9)
        r.tube("spar", [(3.8, 0, 1.35), (5.5, 0, 2.2), (6.7, 0, 2.85)], [0.09, 0.055, 0.022], 9)
        for a, c in (((2.25, 0, 8.2), (6.6, 0, 2.8)), ((2.25, 0, 6.1), (5.5, 0, 2.2)), ((2.28, 0, 3.75), (4.7, 0, 1.8)), ((-0.6, 0, 8.9), (2.27, 0, 6.2)), ((-0.55, 0, 6.6), (2.3, 0, 3.9)), ((-3.15, 0, 7.0), (-0.55, 0, 4.2))):
            r.rope(a, c, 0.011)
        r.tube("spar", [(-3.1, 0, 3.0), (-4.9, 0, 4.0)], [0.035, 0.02], 7)
        r.tube("spar", [(-3.1, 0, 1.95), (-5.3, 0, 2.1)], [0.045, 0.025], 7)
        r.furled((-3.2, 0, 3.0), (-4.8, 0, 3.9), 0.12, 7)
        if flag:
            V.pennant(r, flag[0], flag[1], 3, flag[2])
    return rig


def page_3():
    eye = 2.5
    cam = M.view((0, 0, eye), 36 * 1.2, 0.638)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.62, 0.12, tone=(1.0, 1.0, 1.0), haze=(236, 240, 246), haze_height=0.9, haze_most=0.955, light=1.0, low=(226, 232, 240), high=(206, 216, 230), aspect=ASPECT)
    M.sun(3.5, 15, 0.12, (255, 240, 214), 1.0)
    on = lambda px, py, z=0.0: M.spot(cam, px / W, py / H, z)  # noqa: E731
    at = lambda px, d, z=0.0: Vector(((px - 500) / 1200 * d, d, z))  # noqa: E731
    # The three-master, her bow to the right and nearer; dark sides, on hers the pale band the original's has.
    for kind, band in (("frigate", 1.0), ("brig", 0.5), ("corvette", 0.5)):
        V.timber("m_hull_" + kind, [(share, tuple(int(v * (band if sum(c) > 300 else 0.5)) for v in c)) for share, c in V.LOFTED[kind]["bands"]])
    big = at(768, 31)
    V.ship("frigate", big, -71, 14, sails=(214, 206, 190), worn=0.7, light=0.35, seed=3, scale=1.07, rig=moored(((0, 0), (1, 0)), ((-0.62, 0, 9.35), 1.1, 52)))
    # The two in the middle.
    V.ship("brig", at(462, 50), 238, 10, sails=(206, 198, 184), worn=0.7, light=0.3, seed=5, scale=0.98, rig=moored((), ((2.25, 0, 8.55), 1.4, 118)))
    V.ship("corvette", at(524, 72), 246, -12, sails=(206, 198, 184), worn=0.7, light=0.3, seed=6, scale=0.95, rig=moored())
    # Masts behind her stern.
    V.ship("brig", at(640, 84), 250, 8, sails=(206, 198, 184), worn=0.7, light=0.3, seed=7, scale=0.95, rig=moored())
    O.sea(cam, [], rows=900, body=(226, 232, 238), deep=(200, 210, 220), haze=(232, 238, 244), haze_from=9, haze_reach=30, swell=0.12, ripple=0.4, crest=(226, 234, 240), rough=0.16, foot=40)

    # The land on the left: a bank behind the stage, the low shore across.
    bank = [(-9.6, 22), (-8.6, 27), (-7.6, 36), (-7.4, 46), (-9.2, 60), (-12.5, 84), (-13, 120)]
    edge = lambda Y: np.interp(Y, [p[1] for p in bank], [p[0] for p in bank])  # noqa: E731
    grass = Q.land((58, 60, 40), (112, 106, 72), (150, 134, 100), 0.8, 0.6, name="m_bank", patches=0.6)
    height = lambda X, Y: np.where(Y > 21, np.clip((edge(Y) - X) * 1.6, -1.2, 1.15) + np.clip(edge(Y) - X, 0, 12) * 0.05 + 0.1 * M.rumple(X, Y, 3.0, 5), -1.2)  # noqa: E731
    M.terrain(-60, 0, 20, 130, 0.35, height, grass)
    far = lambda X, Y: np.clip((Y - 165 - 6 * M.rumple(X, Y, 40, 7)) * 0.2, -1.0, 1.4)  # noqa: E731
    M.terrain(-160, 160, 150, 260, 1.6, far, grass)
    rnd = random.Random(33)
    trees = M.tree_pool(M.LEAFY[:1])
    top = lambda x, y: float(height(np.array([[x]]), np.array([[y]]))[0, 0])  # noqa: E731
    for px, d, tall in ((122, 44, 4.9), (88, 47, 3.4), (156, 52, 3.4), (60, 40, 2.8), (100, 40, 1.7), (140, 41, 1.5), (300, 74, 2.8), (322, 82, 3.2), (276, 66, 2.3), (30, 46, 4.0)):
        q = at(px, d)
        M.again(trees[rnd.randrange(len(trees))], (q.x, q.y, top(q.x, q.y) - 0.1), rnd.uniform(0, 6.3), tall)
    for k in range(420):
        px = rnd.uniform(-60, 1060)
        d = rnd.uniform(172, 200)
        thin = 0.45 if px > 540 else 1.0
        if rnd.random() < thin:
            q = at(px, d)
            M.again(trees[k % len(trees)], (q.x, q.y, 0.4), rnd.uniform(0, 6.3), rnd.uniform(2.6, 5.6) * (0.75 if px > 540 else 1.0))
    house = M.built(TB.house(random.Random(8), storeys=2, wall=(214, 204, 186), roof=(110, 74, 58), l=1.5))
    q = at(240, 50)
    M.again(house, (q.x, q.y, top(q.x, q.y) - 0.1), math.radians(62), 2.35)
    house.location = (0, -80, 0)
    q = at(196, 58)
    M.again(house, (q.x, q.y, top(q.x, q.y) - 0.1), math.radians(-20), 2.1)

    # The landing stage: piles taller than its deck, the walk from it to the bank with its rail.
    t = M.Timber()
    old, dark = Q.wood((92, 78, 62), "m_stage", "z", vary=0.4, wear=0.6), Q.wood((104, 90, 72), "m_stage_deck", "x", (0.24, "y"), 0.4, wear=0.6)
    deck = 0.78
    M.box((at(266, 19.5).x - 0.1, 19.0, deck - 0.07), (2.05, 8.4, 0.14), dark)
    left, right = at(200, 15).x, at(330, 15).x
    for z in (deck - 0.24, deck - 0.52, 0.12):
        t.pole((left, 14.85, z), (right, 14.85, z), 0.075)
    for px, foot, high in ((165, 785, 665), (212, 792, 640), (335, 800, 626), (313, 800, 700), (357, 800, 756), (228, 742, 642), (246, 730, 642), (262, 722, 642), (276, 716, 642), (290, 712, 642), (305, 720, 668), (318, 716, 640), (102, 726, 655), (124, 716, 655)):
        q = on(px, foot)
        z = eye - (high / H - 0.638) * H / 1200 * q.y
        t.pole((q.x, q.y, -1.0), (q.x + rnd.uniform(-0.03, 0.03), q.y, z), 0.1 if px not in (335, 212) else 0.135, rnd, 0.02)
    for x in (left, right):
        t.pole((x, 14.9, deck - 0.24), (x, 23.2, deck - 0.24), 0.075)
    # The walk along the bank, its posts and rail.
    way = [at(86, 25), at(200, 31), at(300, 44), at(345, 60)]
    for a, b in zip(way, way[1:]):
        n = max(2, int((b - a).length / 1.7))
        for k in range(n):
            p = a.lerp(b, k / n)
            t.pole((p.x, p.y, -0.6), (p.x, p.y, 1.95), 0.07, rnd, 0.02)
        for z, r in ((1.25, 0.09), (1.85, 0.05)):
            t.pole((a.x, a.y, z), (b.x, b.y, z), r)
    # What she is made fast to: a pile at the right, a fence of them behind her.
    for px, foot, high, r in ((890, 742, 612, 0.12), (908, 728, 616, 0.09)):
        q = on(px, foot)
        t.pole((q.x, q.y, -1), (q.x, q.y, eye - (high / H - 0.638) * H / 1200 * q.y), r, rnd, 0.02)
    for k in range(15):
        q = at(792 + 9.5 * k, 46 - 0.25 * k)
        t.pole((q.x, q.y, -1), (q.x, q.y, 2.0 + rnd.uniform(-0.12, 0.12)), 0.09, rnd, 0.02)
    t.pole(at(792, 46, 1.6), at(925, 42.5, 1.6), 0.07)
    t.stand(old)
    p = V.Rig(3)
    q = on(890, 742)
    p.rope((q.x, q.y, 1.3), at(852, 26.2, 1.15), 0.014, 0.1)
    p.rope((q.x, q.y, 1.2), at(832, 26.8, 1.0), 0.014, 0.16)
    p.done({"rope": Q.simple((70, 58, 46), 0.9, name="m_mooring")}, Matrix.Identity(4), {})
    for m in bpy.data.materials:
        if m.name.startswith(("m_bank", "tree", "m_building", "m_hull", "m_spar", "m_rope", "m_canvas", "ship")):
            Q.hazed(m, (226, 232, 238), 44, 130, 0.8)
    return cam


# --- The treasure ----------------------------------------------------------------------------------------

DEEP = 0.62


def coffer():
    """The chest, its length 1 and its rim at z 0; its lid is thrown back and leans away."""
    board = Q.wood((62, 44, 32), "m_book_coffer", "x", (0.12, "z"), 0.5, wear=0.6)
    inner = Q.wood((74, 54, 40), "m_book_coffer_in", "x", (0.1, "z"), 0.45, wear=0.6)
    lining = Q.wood((150, 122, 88), "m_book_lid", "x", (0.13, "z"), 0.35, wear=0.5)
    edge = Q.wood((196, 166, 118), "m_book_rim", "x", vary=0.3, wear=0.3)
    cross = Q.wood((180, 150, 106), "m_book_rim_y", "y", vary=0.3, wear=0.3)
    t = 0.028
    for (x0, x1, y0, y1), m in (((0, 1, -t, 0), board), ((0, 1, DEEP, DEEP + t), inner), ((-t, 0, -t, DEEP + t), inner), ((1, 1 + t, -t, DEEP + t), inner)):
        M.box(((x0 + x1) / 2, (y0 + y1) / 2, -0.3), (x1 - x0, y1 - y0, 0.6), m)
    M.bar((-0.03, -0.012, 0.004), (1.03, -0.012, 0.004), 0.034, edge)
    M.bar((-0.03, DEEP + 0.012, 0.0), (1.03, DEEP + 0.012, 0.0), 0.022, edge)
    for x in (-0.012, 1.012):
        M.bar((x, 0, 0.0), (x, DEEP, 0.0), 0.028, cross)
    # The lid from the hinge: its rim board in the shade, then the pale inside of its vault.
    lean = Matrix.Translation((0, DEEP + 0.035, 0.012)) @ Matrix.Rotation(math.radians(-24), 4, "X")
    arc = [Vector((0, 0.17 * math.sin(math.pi * k / 24) ** 0.8, 0.52 * (0.5 - 0.5 * math.cos(math.pi * k / 24)))) for k in range(25)]
    shell = M.put([lean @ (p + Vector((x, 0, 0))) for x in (0.0, 1.0) for p in arc], [(k, k + 1, 26 + k, 25 + k) for k in range(24)], lining, "lid", True)
    shell.modifiers.new("thick", "SOLIDIFY").thickness = 0.02
    for x in (0.0, 1.0):
        M.put([lean @ (p + Vector((x, 0, 0))) for p in arc], [tuple(range(25))], inner, "lid's end")
    dark = M.box((0.5, 0.004, 0.055), (1.0, 0.02, 0.11), board)
    bpy.context.view_layer.update()
    dark.matrix_world = lean @ dark.matrix_world
    for o, a, b in ((0.02, (0, 0, 0.0), (1, 0, 0.0)), (0.026, (0, 0, 0.52), (1, 0, 0.52))):
        M.bar(lean @ Vector(a), lean @ Vector(b), o, edge)
    return lean


def heap(x, y):
    """How high the gold lies: mounds where the original has them, a hollow under the ring of pearls."""
    z = -0.085
    for cx, cy, wide, high in ((0.80, 0.20, 0.17, 0.10), (0.67, 0.13, 0.12, 0.05), (0.33, 0.21, 0.16, 0.09), (0.47, 0.30, 0.10, 0.06), (0.21, 0.45, 0.10, 0.075), (0.09, 0.28, 0.12, 0.05), (0.92, 0.38, 0.10, 0.04), (0.62, 0.40, 0.10, -0.05), (0.82, 0.52, 0.14, -0.01)):
        z += high * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / wide ** 2)
    return z


def nugget(rnd, material):
    """A lump of gold."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    seed = rnd.uniform(0, 50)
    from mathutils import noise as N
    for v in bm.verts:
        v.co *= 1 + 0.45 * N.noise(v.co * 1.1 + Vector((seed, 0, 0))) + 0.16 * N.noise(v.co * 3.1 + Vector((0, seed, 0)))
    me = bpy.data.meshes.new("nugget")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(material)
    o = bpy.data.objects.new("nugget", me)
    bpy.context.scene.collection.objects.link(o)
    o.location = (0, 0, -50)
    return o


def page_4():
    cam = M.look((0, 0, 1), (0, 0, 0), 36 * 2.0)
    m = Matrix.Translation((1.041, -1.213, 1.7)) @ Matrix.Rotation(math.radians(15.7), 4, "Z") @ Matrix.Rotation(math.radians(45), 4, "X") @ Matrix.Rotation(math.radians(-32.2), 4, "Z")
    cam.location, cam.rotation_euler = m.translation, m.to_euler()
    bpy.context.view_layer.update()
    M.room((226, 218, 204), 0.55)
    M.lamp((-0.7, 0.1, 2.3), (0.5, 0.25, 0), 52, 0.5, (255, 244, 224))
    M.lamp((1.6, -1.6, 1.4), (0.6, 0.2, 0), 7, 1.2, (255, 236, 214))
    coffer()
    # Around it nothing but the page.
    M.put([(-9, -9, -0.75), (9, -9, -0.75), (9, 9, -0.75), (-9, 9, -0.75)], [(0, 1, 2, 3)], Q.simple((206, 194, 172), 0.9, name="m_book_floor", vary=0.1, scale=1.2))
    rnd = random.Random(44)
    gold = M.turned([(0.0, 0.1), (0.8, 0.1), (0.86, 0.14), (0.97, 0.14), (1.0, 0.1), (1.0, -0.1), (0.97, -0.14), (0.0, -0.14)], M.coin_metal("m_book_ducat", (255, 238, 186), (198, 160, 100)), 26, "ducat", False)
    a = gold.data.attributes.new("on", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.array([(v.co.x, v.co.y, 0) for v in gold.data.vertices], np.float32).ravel())
    gold.location = (0, 0, -50)
    ore = Q.simple((250, 220, 150), 0.42, 0.6, "m_book_nugget", 0.22, 3.0)
    lumps = [nugget(rnd, ore) for _ in range(7)]
    M.box((0.5, DEEP / 2, -0.2), (1.0, DEEP, 0.02), Q.simple((52, 36, 18), 0.9, name="m_book_dark"))
    n = 40
    M.put([(x, y, heap(x, y) - 0.012) for y in np.linspace(0, DEEP, n) for x in np.linspace(0, 1, n)], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], Q.simple((96, 68, 30), 0.8, name="m_book_under"), "under", True)
    for k in range(1250):
        x, y = rnd.uniform(0.03, 0.97), rnd.uniform(0.03, DEEP - 0.03)
        M.drop(gold, (x, y, heap(x, y) - 0.012 + 0.03 * rnd.random()), rnd.uniform(0.027, 0.036), rnd, 30)
    for k in range(210):
        x, y = rnd.uniform(0.05, 0.95), rnd.uniform(0.04, DEEP - 0.12)
        o = M.again(rnd.choice(lumps), (x, y, heap(x, y) + 0.014), 0, rnd.uniform(0.02, 0.046))
        o.rotation_euler = [rnd.uniform(0, 6.3) for _ in range(3)]

    # What lies on it, by its place in the page.
    def lies(px, py, up=0.012):
        q = M.spot(cam, px / W, py / H, 0.0)
        for _ in range(6):
            q = M.spot(cam, px / W, py / H, heap(q.x, q.y) + up)
        return q
    pearl = 0.0155
    # Every pearl of these white: beads() paints each fourth with the first m_violet there is.
    Q.simple((186, 178, 188), 0.25, 0.6, "m_violet", 0.06)
    laid = [(480, 470), (497, 425), (545, 398), (605, 400), (660, 425), (690, 455), (640, 500), (560, 510), (505, 505)]
    list(beads(ring([tuple(lies(*q, 0.055)) for q in laid], 90), pearl, "pearls"))
    for laid in ([(640, 372), (690, 335), (760, 328), (830, 352), (850, 385), (790, 420), (715, 420), (660, 405)], [(700, 352), (770, 345), (815, 375), (760, 392), (705, 385)]):
        list(beads(ring([tuple(lies(*q, 0.055)) for q in laid], 90), pearl * 0.95, "pearls"))
    # The string over the hinge: up from the gold on both sides, hung on the lid.
    up = lambda px, py, y: (lambda d: Vector(cam.location) + d * ((y - cam.location.y) / d.y))(M.ray(cam, px / W, py / H))  # noqa: E731
    string = [tuple(lies(392, 474, 0.03)), tuple(up(366, 425, DEEP - 0.035)), tuple(up(345, 370, DEEP - 0.01)), tuple(up(334, 300, DEEP + 0.07)), tuple(up(352, 235, DEEP + 0.12)), tuple(up(400, 180, DEEP + 0.15)),
              tuple(up(480, 150, DEEP + 0.16)), tuple(up(550, 172, DEEP + 0.15)), tuple(up(586, 225, DEEP + 0.11)), tuple(up(597, 285, DEEP - 0.01)), tuple(up(600, 318, DEEP - 0.035)), tuple(lies(560, 400, 0.0)), tuple(lies(470, 452, 0.0))]
    list(beads(ring(string, 160), pearl, "pearls"))
    # The great necklace in front, of dark stones.
    stone = Q.simple((74, 48, 30), 0.22, 0.6, "m_book_stone", 0.3)
    setting = Q.metal((190, 150, 84), 0.35, "m_book_setting", 0.3)
    bead = M.turned([(0.0, -1.0), (0.5, -0.87), (0.87, -0.5), (1.0, 0.0), (0.87, 0.5), (0.5, 0.87), (0.0, 1.0)], stone, 16, "stone")
    link = M.turned([(0.0, -1.0), (0.7, -0.7), (1.0, 0.0), (0.7, 0.7), (0.0, 1.0)], setting, 12, "link")
    bead.location = link.location = (0, 0, -50)
    line = ring([tuple(lies(*q, 0.052)) for q in ((470, 545), (520, 580), (585, 598), (640, 610), (640, 660), (585, 705), (510, 742), (430, 755), (350, 742), (300, 700), (268, 652), (285, 600), (350, 566), (410, 548))], 300)
    long = np.cumsum([0] + [(b - a).length for a, b in zip(line, line[1:] + line[:1])])
    step = 0.024
    for k in range(int(long[-1] / step)):
        i = min(len(line) - 1, int(np.searchsorted(long, k * step, "right")) - 1)
        big = k % 2 == 0
        M.again(bead if big else link, line[i], rnd.uniform(0, 6.3), (0.019 if k % 8 else 0.027) if big else 0.009)
    return cam


# --- The yard --------------------------------------------------------------------------------------------

def page_6():
    eye = 5.69
    cam = M.view((0, 0, eye), 36 * 0.65, 0.5275)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.7, 0.1, tone=(1.0, 1.0, 1.0), haze=(236, 238, 242), haze_height=3.0, haze_most=0.97, light=0.95, low=(214, 220, 230), high=(150, 176, 214), aspect=ASPECT)
    M.sun(48, 60, 4.4, (255, 242, 222), 2.0)
    ship = Matrix.Rotation(math.radians(-32.94), 4, "Z") @ Matrix.Translation((-8.6, 9.73, 0.0))
    here = ship.inverted()
    p, skin, rail = F.bare_hull()
    hull = V.timber("m_book_bare", [(0, (56, 40, 30)), (0.6, (64, 47, 34)), (0.86, (42, 31, 24)), (0.9, (60, 45, 33))], 7.5)
    mats = {"hull": hull, "wale": Q.wood((74, 54, 38), "m_book_wale", "x"), "panel": Q.wood((66, 50, 38), "m_book_transom", "y", (0.22, "z")), "deck": Q.wood((128, 98, 68), "m_book_deck", "x", (0.2, "y")), "dark": Q.wood((26, 22, 22), "m_book_stem", "z")}
    r = V.Rig(6)
    fore, main, mizzen = 3.52, -0.88, -3.5
    # Each mast a thick lower one and a thin topmast; two yards on the fore and the main, the sails furled under the lower.
    yards = []
    for x, low, high, thick in ((fore, 7.05, 10.6, 0.15), (main, 7.55, 10.35, 0.14), (mizzen, 6.8, 9.85, 0.12)):
        r.tube("spar", [(x, 0, 1.2), (x - 0.04, 0, low)], [thick, thick * 0.8], 12)
        r.tube("spar", [(x + 0.06, 0, low - 0.75), (x - 0.06, 0, high)], [thick * 0.55, thick * 0.3], 10)
    across = lambda x, z, half, thick: r.yard((x + 0.17, 0, z), half, 40, thick)  # noqa: E731
    for x, z, half, thick, fat in ((fore, 6.22, 2.3, 0.075, 0.15), (fore, 9.4, 1.25, 0.05, 0), (main, 6.68, 2.0, 0.075, 0.13), (main, 10.0, 1.05, 0.05, 0)):
        a, b = across(x, z, half, thick)
        yards.append((a, b))
        if fat:
            r.furled(a, b, fat, 19)
            for e in (a, b):
                r.rope(e, (x, 0, z + 1.4), 0.013)
    r.top((main, 0, 6.75), 0.34, True)
    r.top((mizzen, 0, 7.05), 0.3, True)
    r.top((main - 0.05, 0, 10.35), 0.09, False)
    # The lateen yard, forward end up, its sail furled along it; the bowsprit and the spritsail under it.
    a, b = Vector((mizzen + 2.0, 0.15, 8.55)), Vector((mizzen - 2.1, 0.15, 4.9))
    r.tube("spar", [a, a.lerp(b, 0.5), b], [0.05, 0.075, 0.04], 8)
    r.furled(a.lerp(b, 0.1), b.lerp(a, 0.02), 0.12, 13)
    r.tube("dark", [(3.6, 0, 2.95), (5.2, 0, 3.2), (7.45, 0, 3.8)], [0.15, 0.13, 0.07], 12)
    r.furled((5.55, 0, 3.24), (7.1, 0, 3.66), 0.13, 8)
    for s in (1, -1):
        for x, z in ((fore, 6.9), (main, 7.4), (mizzen, 6.7)):
            k = (x + 4.6) / 9.6
            q = skin(k, 1.0)
            for i in range(3):
                r.rope((x - 0.25 - 0.3 * i, s * q.y, q.z), (x, 0, z), 0.012)
    lantern = Vector(skin(0, 1.0))
    r.tube("dark", [(lantern.x, 0, lantern.z), (lantern.x, 0, lantern.z + 0.22), (lantern.x, 0, lantern.z + 0.26), (lantern.x, 0, lantern.z + 0.52), (lantern.x, 0, lantern.z + 0.66)], [0.035, 0.035, 0.1, 0.11, 0.02], 8)
    V.pennant(r, (fore - 0.05, 0, 10.35), 1.15, 6, -25)
    spar = Q.wood((60, 44, 34), "m_book_spar", "z")
    p.done(mats, ship, {"hull": "side"})
    r.done({"cloth": V.canvas((214, 202, 180), 0.2, 0.7), "spar": spar, "rope": Q.simple((112, 98, 84), 0.9, name="m_book_rope"), "dark": mats["dark"], "flag": Q.simple((120, 40, 34), 0.8, name="m_book_flag")}, ship, {"cloth": "cloth"})
    # The ground, worn into tracks towards the slip.
    sand = Q.land((186, 168, 138), (216, 198, 166), (226, 210, 180), 0.7, 0.7, (1.0, 1.0, 1.0), "m_book_yard", 0.6)
    M.terrain(-40, 40, 2, 90, 0.2, lambda X, Y: 0.05 * M.rumple(X, Y, 2.0, 3) + 0.03 * M.rumple(X * 0.4, Y * 2.2, 1.0, 4), sand)
    t = M.Timber()
    rnd = random.Random(66)
    post = Q.wood((78, 60, 46), "m_book_post", "z", vary=0.4, wear=0.6)

    def set_up(q, top, side, thick=0.17):
        """A post with the shores that flare from its foot."""
        t.pole((q.x, q.y, -0.3), (q.x, q.y, top), thick, rnd, 0.015)
        for s, out in side:
            t.pole((q.x + s.x * out, q.y + s.y * out, -0.1), (q.x, q.y, 1.35), thick * 0.8)
            t.pole((q.x + s.x * out * 0.5, q.y + s.y * out * 0.5, -0.1), (q.x, q.y, 0.95), thick * 0.8)
    outward = (ship.to_3x3() @ Vector((-0.25, -1, 0))).normalized()
    # The near row, where the original's posts stand on the ground.
    for px, foot in ((160, 690), (192, 712), (232, 735)):
        set_up(M.spot(cam, px / W, foot / H), 4.55, ((outward, 0.8),))
    # Under her bilge they are props, cut off where they meet her side.
    for px, foot in ((280, 762), (330, 795), (392, 832), (468, 876)):
        q = here @ M.spot(cam, px / W, foot / H)
        k = (q.x + 4.6) / 9.6
        q.y = min(q.y, -0.55 - 0.35 * max(0.0, q.x))
        share = next((j / 60 for j in range(60) if skin(k, j / 60).y > -q.y - 0.1), 0.5)
        high = skin(k, share).z + 0.1
        q = ship @ q
        t.pole((q.x, q.y, -0.3), (q.x, q.y, high), 0.19, rnd, 0.015)
        for out, z in ((0.8, 1.15), (0.42, 0.8)):
            t.pole((q.x + outward.x * out, q.y + outward.y * out, -0.1), (q.x, q.y, min(z, high - 0.1)), 0.15)
    # The far row: on its line beyond her, by where the tops show.
    beyond = 2.9
    for px in (348, 387, 431, 480, 532, 596, 615, 670, 795):
        d = M.ray(cam, px / W, 0.5)
        o0, d0 = here @ Vector(cam.location), here.to_3x3() @ d
        q = ship @ (o0 + d0 * (((beyond if px < 700 else 5.6) - o0.y) / d0.y))
        q.z = 0
        set_up(q, (4.75, 4.15)[px == 596] + rnd.uniform(-0.1, 0.1), ((outward, 0.75), (-outward, 0.7)) if px == 670 else (), 0.17)
    t.stand(post)
    Q.hazed(sand, (236, 238, 242), 16, 14, 0.96)
    # The planked wall ahead of her.
    wall = Q.wood((84, 66, 50), "m_book_wall", "z", (0.3, "x"), 0.4, wear=0.6)
    a, b = M.spot(cam, 0.625, 0.722), M.spot(cam, 0.842, 0.792)
    way = (b - a).normalized()
    c = a.lerp(b, 0.5)
    turn = math.atan2(way.y, way.x)
    M.box((c.x, c.y, 0.95), ((b - a).length, 0.16, 2.5), wall, turn)
    M.box((b.x, b.y, 1.9), (0.34, 0.34, 4.6), wall, turn)
    return cam


PAGES = {"page_3": page_3, "page_4": page_4, "page_6": page_6}


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(argv[0], exist_ok=True)
    for name in argv[1:] or list(PAGES):
        M.reset()
        PAGES[name]()
        M.render(os.path.join(argv[0], name + ".png"), 96, 1.2)
