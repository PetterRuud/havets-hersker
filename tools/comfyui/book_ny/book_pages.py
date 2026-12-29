"""Five of the information book's seven page pictures (INFOVIEW chunk 0, 400 x 370 each) for Grafikk: ny, rendered
in Blender after the originals: the same things at the same places, in the look the mission letter's pictures and the
news films have, and with their kits (tools/comfyui/missions_ny/, tools/comfyui/news_ny/films_treasure.py's pearls).

    Blender -b -P tools/comfyui/book_ny/book_pages.py -- OUTDIR [ID ...]

writes OUTDIR/page_<n>.png at 1200 x 1110, three times the original (make_book.py render runs this, and make_book.py washes
them into the book's paper). MISSIONS_SAMPLES (96) and MISSIONS_SCALE (1.2) give a quick look: 24 and 0.8.

    page_2  the fleet: a two-master close to us on the right, her square sails dark against the light and her jibs pale,
            four more going away behind her to the upper left, seen from a masthead over a glittering sea
    page_3  the harbor: a three-master moored on the right with a sail hung out to dry, two ships lying in the middle, a
            landing stage on tall piles in the left foreground, a house and trees behind it, light on the water
    page_4  the treasure: close over an open chest that lies slanting across the page, a string of pearls hung over its
            hinge, pearls and a dark necklace on heaps of gold
    page_5  the fort: a castle on a wooded slope, the great house under its steep hipped roof with corner turrets and
            dormers, the long low house and the lean-to before it on rough foot walls, the round keep behind
    page_6  the yard: the bare ship of the mission letter's picture 14 seen from her other bow, between two rows of posts,
            a planked wall ahead of her

Places are given in the original page drawn 1000 wide (1000 x 925). The cameras of the yard and the chest were worked out
from the originals' own lines: the masts, the keel and the bowsprit; the chest's rim. The fort's walls and roofs are laid
from the page's own points onto upright planes that stand behind each other, so they lie where the original's do.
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


# --- The fleet -------------------------------------------------------------------------------------------

def running(jibs=None):
    """A brig before the wind, four square sails to a mast, her masts and yards where the original's are; jibs are the
    corners of her fore and aft sails (head, tack, clew) and how full they stand."""
    def rig(r, brace):
        r.square_mast((2.12, 0, 0.6), (2.12, 0, 9.05), (4.0, 7.5), ((3.86, 1.42, 1.75, 1.5), (5.95, 1.52), (7.35, 1.28), (8.28, 0.84)), brace, 1.12, 1.0, belly=0.26)
        r.square_mast((-1.5, 0, 0.6), (-1.85, 0, 9.4), (4.2, 7.7), ((4.08, 1.4, 2.2, 1.45), (6.15, 1.42), (7.6, 1.16), (8.48, 0.72)), brace, 1.14, 1.0, belly=0.26)
        r.tube("spar", [(3.7, 0, 1.25), (5.5, 0, 1.7), (7.0, 0, 2.05)], [0.1, 0.065, 0.03], 9)
        for a, c in (((2.12, 0, 8.6), (6.9, 0, 2.05)), ((2.12, 0, 6.4), (6.1, 0, 1.85)), ((2.12, 0, 4.0), (4.6, 0, 1.5)), ((-1.84, 0, 9.0), (2.1, 0, 6.6)), ((-1.78, 0, 7.4), (2.1, 0, 4.1))):
            r.rope(a, c, 0.011 * r.thin)
        for head, tack, clew, full in jibs or ():
            r.fore_and_aft(head, tack, clew, full)
    return rig


def page_2():
    eye = 7.6
    cam = M.view((0, 0, eye), 32.6, 0.359)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.62, 0.12, tone=(1.0, 1.0, 1.0), haze=(244, 244, 242), haze_height=1.2, haze_most=0.96, light=0.95, low=(255, 254, 250), high=(74, 88, 108), aspect=ASPECT)
    M.sun(22, 25, 4.2, (255, 244, 222), 5.0)
    on = lambda px, d: Vector(((px - 500) / 906 * d, d, 0.0))  # noqa: E731
    dark = V.canvas((74, 64, 54), 0.04, 0.8)
    pale = V.canvas((250, 246, 236), 0.62, 0.35)
    V.timber("m_hull_brig", [(share, tuple(int(v * 0.34) for v in c)) for share, c in V.LOFTED["brig"]["bands"]])
    # The first of them: her square sails against the light, the jibs with the light through them.
    at, yaw, brace = Vector((3.54, 20.74, 0)), -61.9, 3
    V.ship("brig", at, yaw, brace, worn=0.8, seed=21, cloth=dark, rig=running())
    lay = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    here = lay.inverted()

    def off(px, py, y=0.0):
        """What lies behind the page's point y off her middle plane, in her own frame."""
        a, d = here @ Vector(cam.location), here.to_3x3() @ M.ray(cam, px / W, py / H)
        return a + d * ((y - a.y) / d.y)
    # The original's fore and aft sails, corner by corner.
    jibs = ((off(755, 398), off(897, 655), off(778, 640, -0.5), (0.1, -0.5, 0)), (off(722, 426), off(803, 656), off(756, 628, -0.45), (0.1, -0.35, 0)),
            (off(612, 350), off(664, 470), off(634, 515, -0.3), (0.1, -0.25, 0)), (off(609, 408), off(655, 540), off(629, 556, -0.3), (0.1, -0.2, 0)))
    r = V.Rig(8)
    for sail in jibs:
        r.fore_and_aft(*sail)
    skin, rail = V.loft(V.Rig(1), V.LOFTED["brig"])
    for s in (1, -1):
        r.tube("rail", [(p.x, p.y * s, p.z + 0.04) for p in (skin(k / 40, rail(k / 40)) for k in range(41))], 0.045, 6)
    # On her deck: the boat amidships, hatches, casks, a capstan, guns and her people.
    deck = 0.8 * rail(0.5)
    ribs = [[(x, 0.34 * math.sqrt(max(0.0, 1 - (x / 1.05) ** 2)) * math.cos(a), 0.3 - 0.26 * math.sin(a) * math.sqrt(max(0.0, 1 - (x / 1.05) ** 2))) for a in np.linspace(0, math.pi, 9)] for x in np.linspace(-1.05, 1.05, 15)]
    r.add("rail", [Vector(p) + Vector((0.2, 0.05, deck + 0.02)) for row in ribs for p in row], [(9 * i + j, 9 * i + j + 1, 9 * i + j + 10, 9 * i + j + 9) for i in range(14) for j in range(8)])
    for x, y, a, b, c in ((3.0, 0, 0.6, 0.5, 0.12), (-0.6, 0, 0.7, 0.55, 0.12), (-2.4, 0, 0.7, 0.55, 0.3), (-3.3, 0, 0.45, 0.5, 0.22)):
        r.box("wood", (x, y, deck + c / 2), (a, b, c))
    rnd = random.Random(17)
    for x, y in ((1.2, -0.62), (1.42, -0.5), (1.3, 0.6), (-1.75, -0.7), (-1.95, 0.62), (2.55, -0.45)):
        r.tube("wood", [(x, y, deck), (x, y, deck + 0.13), (x, y, deck + 0.28)], [0.09, 0.115, 0.09], 10)
    r.tube("wood", [(-2.9, 0, deck), (-2.9, 0, deck + 0.3)], [0.16, 0.11], 12)
    for k in range(6):
        for s in (1, -1):
            r.tube("dark", [(-2.6 + 0.85 * k, s * 0.55, deck + 0.13), (-2.6 + 0.85 * k, s * 0.95, deck + 0.15)], [0.065, 0.045], 8)
    for x, y in ((-3.7, 0.1), (-3.55, -0.35), (-2.1, -0.55), (-0.2, 0.62), (0.7, -0.6), (0.9, 0.5), (2.2, -0.55), (2.4, 0.3), (3.3, -0.3), (3.55, 0.2)):
        tall = rnd.uniform(0.54, 0.6)
        r.tube("coat", [(x, y, deck), (x, y, deck + tall * 0.48), (x, y, deck + tall * 0.5), (x, y, deck + tall * 0.8), (x, y, deck + tall * 0.86)], [0.06, 0.065, 0.075, 0.095, 0.04], 8)
        r.tube("face", [(x, y, deck + tall * 0.84), (x, y, deck + tall * 0.92), (x, y, deck + tall)], [0.03, 0.05, 0.02], 8)
    r.done({"cloth": pale, "rail": Q.wood((206, 176, 130), "m_book_gunwale", "x", vary=0.2), "wood": Q.wood((150, 120, 86), "m_book_gear", "x"), "dark": Q.simple((26, 24, 24), 0.6, name="m_book_guns"),
            "coat": Q.simple((92, 78, 70), 0.9, name="m_book_coats"), "face": Q.simple((206, 164, 134), 0.8, name="m_book_faces")}, lay, {"cloth": "cloth"})
    wakes = [O.wake(at, yaw, 8.6, 2.4, 0.55, 0.5)]
    # The four that follow on her course.
    for k, (px, far, scale) in enumerate(((488, 60, 1.12), (232, 42.5, 1.03), (307, 86, 1.12), (378, 138, 1.42))):
        q = on(px, far)
        V.ship("brig", q, yaw, brace, seed=30 + k, cloth=pale, scale=scale, thin=1.0 + 0.4 * k, rig=running(jibs))
        wakes.append(O.wake(q, yaw, 8.6 * scale, 2.4 * scale, 0.5, 0.5))
    O.sea(cam, wakes, rows=1100, cols=1700, body=(142, 150, 158), deep=(92, 100, 110), haze=(232, 234, 236), haze_from=7, haze_reach=32, haze_most=0.9, crest=(176, 184, 192), rough=0.12, ripple=0.12, foot=46,
          tiles=[O.Tile(52.0, 6.4, 80, 0.13, 1), O.Tile(21.0, 3.0, 100, 0.03, 2)])
    for m in bpy.data.materials:
        if m.name.startswith(("m_spar", "m_rope", "m_canvas")):
            Q.hazed(m, (244, 244, 242), 32, 200, 0.85)
        elif m.name.startswith(("m_hull", "m_deck", "m_dark", "m_gilt", "m_panel", "m_lid")):
            Q.hazed(m, (238, 238, 236), 60, 260, 0.6)
    return cam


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


# --- The fort --------------------------------------------------------------------------------------------

def page_5():
    eye, level = 20.0, 385 / H
    cam = M.view((0, 0, eye), 36 * 1.2, level)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.7, 0.05, tone=(0.5, 0.5, 0.5), haze=(178, 178, 176), haze_height=0.15, haze_most=0.9, light=0.3, low=(236, 238, 240), high=(170, 186, 208), aspect=ASPECT)
    M.sun(254, 34, 5.6, (255, 244, 224), 0.8)
    turn = math.radians(27)
    along, back = Vector((math.cos(turn), -math.sin(turn), 0)), Vector((math.sin(turn), math.cos(turn), 0))
    corner = Vector(((432 - 500) / 1200 * 62, 62, 0))      # the great house's right front corner

    def at(px, py, off=0.0):
        """What the page shows at a point, on the upright plane that lies off units behind the great house's front."""
        a, d = Vector(cam.location), M.ray(cam, px / W, py / H)
        return a + d * (((corner + back * off - a).dot(back)) / d.dot(back))

    def deep(px, py, off):
        """The same on the plane through the great house's right side, off units to the right of it."""
        a, d = Vector(cam.location), M.ray(cam, px / W, py / H)
        return a + d * (((corner + along * off - a).dot(along)) / d.dot(along))
    down = lambda p, z: Vector((p.x, p.y, z))  # noqa: E731

    def face(points, material, name="wall"):
        """A flat piece with its stones or slates laid level."""
        points = [Vector(p) for p in points]
        n = (points[1] - points[0]).cross(points[-1] - points[0]).normalized()
        level_ = Vector((-n.y, n.x, 0)).normalized() if abs(n.z) < 0.98 else Vector((1, 0, 0))
        up = n.cross(level_)
        return M.put(points, [tuple(range(len(points)))], material, name, points={"side": [((q - points[0]).dot(level_), (q - points[0]).dot(up), 0) for q in points]})
    lime = Q.simple((236, 228, 212), 0.95, 0.02, "m_book_lime", 0.16, 0.45, 0.25)
    shade = Q.simple((84, 77, 70), 0.95, 0.02, "m_book_shade", 0.2, 0.45, 0.25)       # the walls the page has nearly black
    slate = Q.stone((255, 252, 246), (0.4, 0.23), 0.018, "m_book_slate", 0.3)
    cones = Q.stone((74, 70, 70), (0.4, 0.24), 0.03, "m_book_cones", 0.3)
    next(n for n in slate.node_tree.nodes if n.type == "TEX_BRICK").inputs["Color2"].default_value = (0.8, 0.8, 0.81, 1)
    rough = Q.stone((250, 238, 218), (0.52, 0.24), 0.02, "m_book_rough", 3.0)
    keep = [Q.stone([a + (b - a) * k / 7 for a, b in ((300, 62), (286, 57), (264, 53))], (0.62, 0.31), 0.02, "m_book_keep%d" % k, 1.6) for k in range(8)]
    dark, frame = Q.simple((30, 28, 28), 0.5, name="m_book_pane"), Q.simple((214, 206, 192), 0.9, name="m_book_frame", vary=0.1)
    eaves = Q.wood((66, 54, 46), "m_book_eaves", "x")

    def block(front_left, front_right, foot, far):
        """The four walls under two eave points, far units deep; they stand on foot."""
        a, b = front_left, front_right
        c, d = b + back * far, a + back * far
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            face((down(p, foot), down(q, foot), q, p), shade if p is b else lime)
        return a, b, c, d

    def window(px, py, wide, high, off, cross=True, out=0.03):
        c = at(px, py, off - out)
        k = (c - Vector(cam.location)).length / 1200
        w, h = wide * k / math.cos(turn), high * k
        e = along * (w / 2)
        for o, m, grow in ((0.0, frame, 0.09), (0.02, dark, 0.0)):
            g = along * grow
            q = c - back * o
            M.put([q - e - g - Vector((0, 0, h / 2 + grow)), q + e + g - Vector((0, 0, h / 2 + grow)), q + e + g + Vector((0, 0, h / 2 + grow)), q - e - g + Vector((0, 0, h / 2 + grow))], [(0, 1, 2, 3)], m, "window")
        if cross:
            q = c - back * 0.05
            M.bar(q - Vector((0, 0, h / 2)), q + Vector((0, 0, h / 2)), 0.07, frame)
            M.bar(q - e, q + e, 0.06, frame)

    # The great house: its front from the eave down, the high hipped roof with its dormers and chimneys.
    a, b = at(243, 516), at(432, 528)
    b.z = a.z = (a.z + b.z) / 2
    a, b, c, d = block(a, b, 2.0, 10.5)
    over = 0.35
    ea, eb, ec, ed = a - along * over - back * over, b + along * over - back * over, c + along * over + back * over, d - along * over + back * over
    r0, r1 = at(352, 379, 5.2), at(420, 379, 5.2)
    r1.z = r0.z
    face((ea, eb, r1, r0), slate, "roof")
    face((eb, ec, r1), cones, "roof")
    face((ec, ed, r0, r1), slate, "roof")
    face((ed, ea, r0), slate, "roof")
    for p, q in ((ea, eb), (eb, ec), (ed, ea)):
        M.bar(p - Vector((0, 0, 0.16)), q - Vector((0, 0, 0.16)), 0.3, eaves)
    M.bar(r0, r1, 0.18, cones)
    for px, py, w, h in ((272, 547, 17, 24), (342, 552, 17, 24), (272, 607, 17, 26), (343, 611, 16, 26), (341, 676, 15, 24)):
        window(px, py, w, h, 0.0)
    for px, y0, y1 in ((369, 536, 584), (247, 526, 640)):
        M.bar(at(px, y0, -0.12), at(px, y1, -0.12), 0.16, eaves)
    slope = (r0 - ea).cross(eb - ea).normalized()
    slope = slope if slope.z > 0 else -slope

    def on_roof(px, py):
        o, k = Vector(cam.location), M.ray(cam, px / W, py / H)
        return o + k * ((ea - o).dot(slope) / k.dot(slope))

    def dormer(px, py, wide, high, gable, pane):
        """A dormer whose sill is at (px, py) on the front of the roof."""
        s = on_roof(px, py) - back * 0.12
        e, h, g = along * (wide / 2), Vector((0, 0, high)), Vector((0, 0, gable))
        run = high / math.tan(math.acos(slope.z)) + 0.2
        peak = (high + gable) / math.tan(math.acos(slope.z)) + 0.2
        face((s - e, s + e, s + e + h, s + g + h, s - e + h), lime, "dormer")
        for q in (-1, 1):
            face((s + e * q, s + e * q + h, s + e * q + h + back * run), shade if q > 0 else lime, "cheek")
            face((s + e * q * 1.25 + h - back * 0.15 - g * 0.25, s + h + g - back * 0.15, s + h + g + back * peak, s + e * q * 1.25 + h + back * run - g * 0.25), cones if q > 0 else slate, "roof")
        q = s - back * 0.03 + Vector((0, 0, high * 0.52))
        w = along * (wide * pane / 2)
        t = Vector((0, 0, high * 0.36))
        M.put([q - w - t, q + w - t, q + w + t, q - w + t], [(0, 1, 2, 3)], dark, "window")
    dormer(350, 501, 1.7, 1.8, 1.4, 0.55)
    dormer(332, 447, 0.95, 0.42, 0.5, 0.75)
    dormer(404, 449, 0.95, 0.42, 0.5, 0.75)

    def stack(px, y0, y1, wide, off):
        p, q = at(px, y1, off), at(px, y0, off)
        M.box(((p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2), (wide, wide * 0.8, q.z - p.z), lime, -turn)
        M.box((q.x, q.y, q.z), (wide * 1.25, wide * 1.05, 0.22), lime, -turn)
    stack(336, 372, 420, 0.95, 4.0)
    stack(446, 372, 440, 0.75, 9.0)
    stack(457, 368, 440, 0.75, 9.0)
    stack(278, 428, 480, 0.6, 0.9)

    def lathe(p, rings, materials, n=48, name="round"):
        """A round thing about p by its radius and height, its material by the way each side looks (0 the light's)."""
        verts, side = [], []
        for r, z in rings:
            for k in range(n + 1):
                q = math.tau * k / n
                verts.append((p.x + r * math.cos(q), p.y + r * math.sin(q), z))
                side.append((q * max(rings[0][0], rings[-1][0]), z, 0))
        for m, (lo, hi) in materials:
            use = [k for k in range(n) if lo <= abs((math.tau * (k + 0.5) / n - math.radians(198) + math.pi) % math.tau - math.pi) < hi]
            M.put(verts, [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(len(rings) - 1) for k in use], m, name, points={"side": side})
    everywhere = (0, 9)

    def turret(px, tip, brim, foot, r, off, eave=1.35, lit=0.95):
        p, q, z = at(px, brim, off), at(px, tip, off), at(px, foot, off).z
        lathe(p, ((r * 0.35, z - 1.2), (r, z), (r, p.z + 0.1)), ((lime, (0, lit)), (shade, (lit, 9))), 28)
        lathe(p, ((r * eave, p.z - 0.05), (r * 0.62, p.z + (q.z - p.z) * 0.42), (0.03, q.z)), ((slate, (0, lit * 0.8)), (cones, (lit * 0.8, 9))), 28, "cone")
        M.bar(q - Vector((0, 0, 0.2)), q + Vector((0, 0, 0.7)), 0.05, eaves)
    turret(270, 347, 441, 600, 1.0, 3.2)
    turret(445, 409, 479, 552, 1.08, 0.3, 1.2, 0.5)
    # The little spire on its ridge.
    p = at(384, 381, 5.2)
    for k in range(4):
        q0, q1 = (Vector((math.cos(math.radians(45 + 90 * i) - turn), math.sin(math.radians(45 + 90 * i) - turn), 0)) * 0.95 for i in (k, k + 1))
        face((p + q0 - Vector((0, 0, 0.3)), p + q1 - Vector((0, 0, 0.3)), at(384, 340, 5.2)), cones, "spire")
    # The wing behind it, running back to the keep: only the side away from the sun is seen.
    w0, w1 = deep(486, 456, 1.2), deep(604, 458, 1.2)
    w1.z = w0.z
    low0, low1 = w0 + along * 3.0 - Vector((0, 0, 4.6)), w1 + along * 3.0 - Vector((0, 0, 4.6))
    face((low0, low1, w1, w0), cones, "roof")
    face((down(low0, 0), down(low1, 0), low1, low0), shade)
    face((down(w0 - along * 4, 0), down(low0, 0), low0, w0, w0 - along * 4 - Vector((0, 0, 4.6))), shade)
    for px, py in ((503, 470), (517, 470)):
        q = deep(px, py, 1.9)
        M.put([q + along * 0.05 - back * 0.45 - Vector((0, 0, 0.35)), q + along * 0.05 + back * 0.45 - Vector((0, 0, 0.35)), q + back * 0.45 + Vector((0, 0, 0.3)), q - back * 0.45 + Vector((0, 0, 0.3))], [(0, 1, 2, 3)], frame, "light")

    # The long low house before it, on its rough foot.
    off = -7.0
    a, b = at(352, 600, off), at(535, 622, off)
    a.z = b.z = (a.z + b.z) / 2
    foot = (at(352, 700, off).z + at(535, 722, off).z) / 2
    a, b, c, d = block(a, b, foot, 5.6)
    ea, eb, ec, ed = a - along * 0.3 - back * 0.3, b + along * 0.3 - back * 0.3, c + along * 0.3, d - along * 0.3
    r0, r1 = at(432, 553, off + 4.2), at(543, 556, off + 4.2)
    r0.z = r1.z = (r0.z + r1.z) / 2
    for poly in ((ea, eb, r1, r0), (eb, ec, r1), (ed, ea, r0), (ec, ed, r0, r1)):
        face(poly, cones if poly[0] is eb else slate, "roof")
    M.bar(ea - Vector((0, 0, 0.1)), eb - Vector((0, 0, 0.1)), 0.22, eaves)
    M.bar(eb - Vector((0, 0, 0.1)), ec - Vector((0, 0, 0.1)), 0.22, eaves)
    for px, py in ((382, 618), (416, 623), (462, 629), (498, 633)):
        window(px, py, 6, 14, off, False)
    for px, py in ((371, 662), (394, 665), (417, 669), (440, 672), (463, 675), (487, 678), (511, 681)):
        window(px, py, 7, 19, off, False)

    def footing(px0, px1, y0, y1, off, thick, batter=0.0, lean=0.8):
        """A rough wall under a building, its top along the page's line, its foot lost in the bushes."""
        p, q = at(px0, y0, off), at(px1, y1, off)
        z = (p.z + q.z) / 2
        g = back * lean
        face((down(p, -6) - g, down(q, -6) - g, down(q, z), down(p, z)), rough)
        face((down(q, -6) - g, down(q + back * thick, -6), down(q + back * thick, z), down(q, z)), shade)
        return z
    footing(350, 538, 699, 723, off - 0.25, 7)
    for px, y0, y1 in ((371, 738, 772), (400, 742, 776), (506, 760, 794), (452, 750, 784)):
        window(px, (y0 + y1) / 2, 5, y1 - y0, off - 0.75, False)
    # The lean-to on the right: a pale roof over a dark gallery.
    off = -3.4
    ea, eb = at(520, 666, off), at(693, 685, off)
    ea.z = eb.z = (ea.z + eb.z) / 2
    r0, r1 = at(560, 601, off + 5.2), at(738, 610, off + 5.2)
    r0.z = r1.z = (r0.z + r1.z) / 2
    face((ea, eb, r1, r0), slate, "roof")
    M.bar(ea - Vector((0, 0, 0.12)), eb - Vector((0, 0, 0.12)), 0.24, eaves)
    floor = at(620, 703, off + 0.4).z
    inner = off + 1.4
    p, q = at(530, 690, inner), at(688, 690, inner)
    face((down(p, floor - 1), down(q, floor - 1), down(q, ea.z + 0.8), down(p, ea.z + 0.8)), Q.simple((120, 106, 92), 0.95, name="m_book_gallery"))
    p, q = at(606, 690, off + 0.35), at(688, 690, off + 0.35)
    face((down(p, floor), down(q, floor), down(q, ea.z), down(p, ea.z)), lime)
    face((down(q, floor), down(q + back * 5, floor), down(q + back * 5, r1.z), down(q, ea.z)), shade)
    for px in (548, 566, 586):
        t = at(px, 690, off + 0.3)
        M.bar(down(t, floor), down(t, ea.z), 0.2, eaves)
    footing(520, 652, 696, 706, off, 6, lean=0.7)
    footing(640, 690, 752, 756, off - 1.2, 4, lean=1.6)
    for px, y0, y1 in ((585, 766, 800), (628, 770, 804)):
        window(px, (y0 + y1) / 2, 5, y1 - y0, off - 0.5, False)
    # The open turret at the left end, the sky in its gallery.
    off = 1.0
    a, b = at(196, 618, off), at(243, 618, off)
    a.z = b.z = (a.z + b.z) / 2
    a, b, c, d = block(a, b, -6.0, 3.2)
    z = at(220, 588, off).z
    for p in (a, b, c, d, a.lerp(b, 0.5)):
        M.bar(p, down(p, z), 0.24, eaves)
    ea, eb, ec, ed = (down(p, z) + s for p, s in ((a, -along * 0.55 - back * 0.4), (b, along * 0.2 - back * 0.4), (c, along * 0.2 + back * 0.4), (d, -along * 0.55 + back * 0.4)))
    tip0, tip1 = down(b, z + 1.45) + back * 1.2, down(b, z + 1.45) + back * 2.2
    for poly in ((ea, eb, tip0), (ec, ed, tip1), (ed, ea, tip0, tip1)):
        face(poly, cones, "roof")
    for px in (210, 229):
        window(px, 692, 7, 11, off, False)

    # The keep, and the stair turret at its foot.
    d = 80.0
    k = d / 1200
    p = Vector(((684 - 500) * k, d, 0))
    high = lambda y: eye - (y - 385) * k  # noqa: E731
    r = 79 * k
    parts = [(keep[0], (0.0, 0.5))] + [(keep[1 + n], (0.5 + n * 0.09, 0.59 + n * 0.09)) for n in range(6)] + [(keep[7], (1.04, 9))]
    lathe(p, ((r * 1.03, 0), (r, high(500)), (r * 0.985, high(320)), (r * 1.2, high(300)), (r * 1.2, high(243))), parts, 140, "keep")
    lathe(p, ((r * 1.2, high(243)), (r * 0.95, high(243)), (r * 0.95, high(262)), (0.01, high(262))), ((keep[7], everywhere),), 48, "keep")
    for c in range(22):
        q0 = math.tau * (c + 0.5) / 22
        far = abs((q0 - math.radians(198) + math.pi) % math.tau - math.pi)
        q = Vector((math.cos(q0), math.sin(q0), 0))
        o = M.box((p.x + q.x * r * 1.09, p.y + q.y * r * 1.09, high(241.5)), (r * 0.2, r * 0.26, 0.55), next(m for m, (lo, hi) in parts if lo <= far < hi), q0)
        o.data.attributes.new("side", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array([(v.co.x + v.co.y, v.co.z, 0) for v in o.data.vertices], np.float32).ravel())
    for px, py in ((700, 330), (672, 420), (706, 500)):
        q = math.asin((px - 684) / 79)
        M.box((p.x + r * math.sin(q), p.y - r * math.cos(q) - 0.02, high(py)), (0.3, 0.2, 1.1), dark, q)
    # The low wing at its foot, in its shadow, and the stair turret in the sun before that.
    k = 74 / 1200
    for x0, x1, y0 in ((632, 704, 487), (700, 762, 497)):
        z = eye - (y0 - 385) * k
        face((((x0 - 500) * k, 74, 0), ((x1 - 500) * k, 74, 0), ((x1 - 500) * k, 74, z), ((x0 - 500) * k, 74, z)), keep[6])
        face((((x0 - 500) * k, 74, z), ((x1 - 500) * k, 74, z), ((x1 - 500) * k, 80, z), ((x0 - 500) * k, 80, z)), keep[4])
    k = 60 / 1200
    q = Vector(((614 - 500) * k, 60, 0))
    high2 = lambda y: eye - (y - 385) * k  # noqa: E731
    sides = [(keep[0], (0.0, 0.85))] + [(keep[1 + n], (0.85 + n * 0.09, 0.94 + n * 0.09)) for n in range(4)] + [(keep[5], (1.21, 9))]
    lathe(q, ((15.5 * k, 0), (15.5 * k, high2(526)), (22 * k, high2(512)), (22 * k, high2(498))), sides, 60, "stair")
    lathe(q, ((23 * k, high2(498)), (0.01, high2(486))), ((slate, everywhere),), 40, "stair")
    M.box((q.x + 4 * k, q.y - 15.6 * k, high2(560)), (0.24, 0.3, 2.6), dark)

    # The rock it stands on, falling to us and to the right, and what grows there.
    base = corner - back * 7.6
    ground = lambda X, Y: 0.6 - 0.5 * np.clip(-((X - base.x) * back.x + (Y - base.y) * back.y), 0, None) - 0.5 * np.clip((X - base.x) * along.x + (Y - base.y) * along.y - 16, 0, None) - 0.42 * np.clip(-((X - base.x) * along.x + (Y - base.y) * along.y) - 9, 0, None) + 0.7 * M.rumple(X, Y, 5, 8)  # noqa: E731
    M.terrain(-60, 70, 30, 120, 0.7, ground, Q.land((96, 92, 66), (158, 148, 108), (196, 180, 144), 0.8, 0.8, name="m_book_rock", patches=0.7))
    rnd = random.Random(55)
    trees = M.tree_pool(M.LEAFY[:1])
    pale = M.tree_pool((("broadleaf", (0.5, 0.6, 1.5, 0.8, (1.0, 1.0, 0.95))),))
    top = lambda x, y: float(ground(np.array([[x]]), np.array([[y]]))[0, 0])  # noqa: E731

    def bush(px, y0, y1, off, wide=1.1):
        """One bush between two heights on the page."""
        p, q = at(px, y1, off), at(px, y0, off)
        tall = q.z - p.z
        M.again(rnd.choice(trees), (q.x, q.y, p.z - tall * 0.22), rnd.uniform(0, 6.3), (tall * wide * 1.22,) * 2 + (tall * 1.22,))

    def grow(px, off, tall, sink=0.25):
        t = at(px, 500, off)
        M.again(rnd.choice(pale), (t.x, t.y, top(t.x, t.y) - tall * sink), rnd.uniform(0, 6.3), (tall * rnd.uniform(0.95, 1.35),) * 2 + (tall,))
    for k in range(620):
        px = rnd.uniform(70, 720)
        off = -8.4 - 13 * rnd.random() ** 1.2
        grow(px, off if px < 540 else off + 3.0, rnd.uniform(0.7, 1.7))
    # The dark one that climbs the great house's corner, and the two before the foot walls.
    for px, y0, y1, off, wide in ((284, 632, 700, -1.6, 1.0), (298, 668, 730, -2.0, 1.0), (276, 690, 760, -2.4, 0.95), (268, 735, 806, -5.0, 1.15), (296, 748, 806, -5.6, 1.0), (452, 730, 818, -9.4, 0.95), (432, 772, 822, -9.8, 1.1), (474, 768, 820, -9.6, 1.0)):
        bush(px, y0, y1, off, wide)
    for px, y0, y1 in ((205, 706, 738), (182, 716, 760), (150, 716, 768), (118, 722, 776), (92, 716, 770), (222, 742, 790)):
        bush(px, y0, y1, -1.4, 1.3)
    p, q = at(250, 632, -0.9), at(250, 760, -0.9)
    M.box((p.x, p.y, (p.z + q.z) / 2), (0.75, 0.9, p.z - q.z), lime, -turn)
    p = Vector(((579 - 500) * 78 / 1200, 78, eye - (500 - 385) * 78 / 1200))
    M.again(trees[0], p, 1.0, (4.2, 4.2, 4.0))
    face((down(at(105, 700, 0.4), -6), down(at(243, 700, 0.4), -6), at(243, 716, 0.4), at(105, 716, 0.4)), rough)
    # The wooded slope on the right, dark by the walls and paler away from them.
    for k in range(620):
        off = rnd.uniform(-9, 30)
        px = rnd.uniform(692, 1040)
        t = at(px, 500, off)
        z = 7.5 - 0.42 * max(0.0, (t.x - 11.5)) - 0.33 * max(0.0, 12 - off) + rnd.uniform(-0.6, 0.6)
        tall = rnd.uniform(2.4, 4.4)
        M.again(trees[0] if px < 800 + rnd.gauss(0, 30) and off < 8 + rnd.gauss(0, 3) else pale[0], (t.x, t.y, z - 0.6), rnd.uniform(0, 6.3), (tall * 1.2, tall * 1.2, tall))
    for m in bpy.data.materials:
        if m.name.startswith(("tree", "m_book_rock")):
            Q.hazed(m, (190, 190, 186), 64, 60, 0.75)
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


PAGES = {"page_2": page_2, "page_3": page_3, "page_4": page_4, "page_5": page_5, "page_6": page_6}


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(argv[0], exist_ok=True)
    for name in argv[1:] or list(PAGES):
        M.reset()
        PAGES[name]()
        M.render(os.path.join(argv[0], name + ".png"), 96, 1.2)
