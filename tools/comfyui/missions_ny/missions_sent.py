"""What the painter was shown for the mission letter's pictures with people and fire (missions_paint.py, issue #89): rough
scenes of our own with everything where the original has it, at 3:2, which the painter can answer in. The picture's own 5:3
is cut from its middle. Places are given in the original's 240 x 144 picture (news_render's pic_at, pic_ground).

    Blender -b -P tools/comfyui/missions_ny/missions_sent.py -- [NAME ...]

writes tools/comfyui/missions_ny/render/sent/mission_<name>.png, 1536 x 1024. Pictures 7, 8, 9 and 17 stand on one quay in
the original too: "quay" is that quay without anybody, and theirs show only where the people stand. 19 is 14 on fire and
has no scene. MISSIONS_SCALE and MISSIONS_SAMPLES are for a quick look.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "news_ny"))
import news_render as N  # noqa: E402  (puts the other kits on the path)
from mathutils import Matrix, Vector  # noqa: E402

E, B, M, P = N.E, N.B, N.M, N.P
col = E.col


def film(name, frame):
    count, build = N.FILMS[name]
    return lambda: build()(frame, count)


def ship_at(cam, kind, px, py, length_px, yaw, **kw):
    """A ship whose waterline's middle shows at (px, py), as long as length_px of the picture when seen broadside."""
    at = N.pic_ground(cam, px, py)
    return at, E.ship(kind, tuple(at), yaw, scale=N.pic_units(cam, at, length_px) / E.LENGTH[kind], **kw)


def chase():
    """3: on the left a ship burning, bow to the right; in the middle one bow on; on the right a great one broadside, its
    stern to the right, a row of gun ports flashing."""
    M.blue_day(200, 32, 3.4, clouds=26, seed=31, cloud_y=180, cloud_z=40, spread=(220, 50, 26))
    E.sea("1e52a8", amp=0.32)
    cam = N.camera((0, 0, 2.6), (0, 40, 7.2), 34)
    at, left = ship_at(cam, "frigate", 44, 123, 66, 352)
    M.tint(left, 0.55, "2a1a10")
    for k, (px, py) in enumerate(((22, 112), (34, 108), (48, 112), (60, 108), (38, 92))):
        M.flames(tuple(N.pic_at(cam, px, py, at.y - 0.8)), 10 + k, 0.5, light=0.04 if k < 2 else 0.0)
    M.plume(tuple(N.pic_at(cam, 34, 95, at.y)), 16, (-7, 5, 0), 11, colour="3a3634", size=1.0, n=14, alpha=0.75)
    M.plume(tuple(N.pic_at(cam, 56, 95, at.y)), 14, (-7, 8, 0), 12, colour="4a4644", size=0.9, n=12, alpha=0.7)
    at, _ = ship_at(cam, "galleon", 102, 129, 118, 276)
    M.plume(tuple(N.pic_at(cam, 106, 70, at.y + 1)), 9, (-5, 6, 0), 13, colour="4a4440", size=0.8, n=10, alpha=0.7)
    at, right = ship_at(cam, "galleon", 176, 123, 116, 181)
    for k in range(9):
        p = N.pic_at(cam, 142 + k * 9.0, 115.5, at.y - 1.5)
        B.box((0.42, 0.1, 0.26), at=tuple(p), material=col("ffb040", 0.5, 6.0))


def quay_backdrop(sails=None, barrels=False):
    """The quay of 7, 8, 9 and 17: a three-master moored beyond it, its bow to the left and away from us, its sails over the
    top of the picture; the quay's rail from the lower left inwards with crates before it, two casks on a lower jetty beyond,
    on the right casks lying in two rows and a chest on them. The camera looks level from a man's breast."""
    M.blue_day(-140, 28, 3.6, clouds=26, seed=70, cloud_y=170, cloud_z=40, spread=(220, 50, 24), high=5)
    E.sea("1e52a8", amp=0.25, at=(0, 200, -1.2))
    cam = N.camera((0, 0, 1.42), (0, 20, 1.42), 40)
    a, b = N.pic_ground(cam, -6, 140), N.pic_ground(cam, 108, 112)
    stone = col("4a423a", 0.9)
    B.slab([(a.x, -6), (40, -6), (40, 17), (1.5, 17), (0.6, 12), (b.x, b.y), (a.x, a.y)], 1.3, material=stone, at=(0, 0, -1.3))
    galleon = E.ship("galleon", (-0.6, 26, -1.2), 143, scale=1.5)
    if sails:
        M.tint_sails(galleon, sails)
    B.box((3.0, 1.6, 1.0), at=(-3.9, 11.8, -0.8), material=stone)
    for px in (33, 41):
        p = N.pic_at(cam, px, 101, 11.8)
        E.barrel((p.x, p.y, 0.15), 0.32, 0.9)
    M.rail(tuple(a + Vector((0.12, 0, 0))), tuple(b + Vector((0.1, 0, 0))), 0.95)
    if barrels:
        for level, spots in enumerate(((2, 24, 46), (14, 36))):
            for px in spots:
                p = N.pic_ground(cam, px, 133)
                M.barrel_lying((p.x, p.y, 0.3 + level * 0.52), 0.3, 0.8, 75)
    else:
        for px, py, size, turn in ((52, 124, 0.5, 8), (66, 122, 0.45, -5), (78, 120, 0.5, 12), (92, 118, 0.42, 0), (60, 130, 0.5, 20),
                                   (108, 114, 0.7, 6)):
            p = N.pic_ground(cam, px, py)
            E.crate(tuple(p), size, math.radians(turn))
        p = N.pic_ground(cam, 108, 114)
        E.crate((p.x, p.y, 0.7), 0.5, 0.3)
        for level, spots in enumerate(((186, 206, 227), (197, 217, 238))):
            for px in spots:
                p = N.pic_ground(cam, px, 121)
                M.barrel_lying((p.x, p.y, 0.31 + level * 0.54), 0.31, 0.8, 68)
        p = N.pic_ground(cam, 230, 121)
        B.box((1.0, 0.5, 0.4), at=(p.x, p.y, 1.42), material=B.M("wood_dark"), rot=(0, 12, -12))
    return cam


def feet(px, depth):
    """The place on the quay depth away that shows at px."""
    return ((px - 120.0) / 240.0 * 0.9 * depth, depth, 0.0)


def captain():
    """7: his right hand on his hip, his left arm out, the hand on the hilt of a rapier that stands on its point."""
    quay_backdrop()
    at = feet(157, 3.9)
    at = (at[0], at[1], 0.2)
    arms = (((-0.36, 0.0, 1.16), (-0.2, -0.1, 0.98)), ((0.34, -0.04, 1.16), (0.46, -0.16, 0.92)))
    P.person(at, 14, height=1.92, skin="d8a080", coat="8c947a", waistcoat="7a8268", breeches="34508a", boots="1e1a18", hat="wide",
             hat_up=0.05, hat_size=1.2, arms=arms, beard="moustache", hair="3a2418", cuffs="7a826a", epaulettes="c8a040", belt="3a2a1a",
             detail=3, bulk=1.12)
    hand = P.hand_of(arms, 1, at, 14, 1.92, bulk=1.12)
    B.tube([tuple(hand), (hand.x + 0.02, hand.y - 0.03, 0.22)], 0.014, col("c8ccd4", 0.25, metal=0.8), segs=4)
    B.ico(0.07, at=tuple(hand + Vector((0, -0.02, -0.06))), material=col("b8bcc4", 0.25, metal=0.8), subdiv=1)


def lady():
    """8: her fan spread at her breast in her right hand, the left arm hanging, a wide gown."""
    quay_backdrop()
    at = feet(164, 3.0)
    at = (at[0], at[1], 0.45)
    gown = {"under": "b08a48", "over": "8ab4d0", "trim": "1c3040", "bodice": "b08a48", "frill": "1c3040", "necklace": "8ab4e0", "sleeve": "8ab4d0"}
    arms = (((-0.3, -0.16, 1.18), (-0.26, -0.28, 1.36)), ((0.3, 0.0, 1.12), (0.4, -0.06, 0.86)))
    P.person(at, 0, height=1.76, skin="d8a078", gown=gown, hair="e8c060", hair_style="bun", gloves="f4f2ec", arms=arms, detail=3)
    hand = P.hand_of(arms, -1, at, 0, 1.76)
    r = 0.22
    pts = [(0.0, 0.0)] + [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(35, 186, 15)]
    B.slab(pts, 0.012, material=col("3a2418", 0.7), rot=(90, 0, 0), at=tuple(hand + Vector((-0.02, -0.04, 0.0))))


MUSKETEER = {"coat": "2e7a3a", "waistcoat": "5a3a22", "breeches": "6a4a30", "boots": "1e1a18", "hat": "wide", "hat_up": 0.08, "hat_size": 1.15,
             "collar": "ece8dc", "cuffs": "ece8dc", "hair": "3a2418", "sash": "6a3a1e"}


def crew():
    """9: two musketeers in front, between them a man in a blue shirt and a younger one, a sailor on the right by the casks."""
    quay_backdrop()
    P.person(feet(149, 8.6), 0, height=1.62, skin="b88868", shirt="4a8a50", waistcoat="4a8a50", breeches="2a2622", hat="wide", arms=("down", "hip"))
    P.person(feet(135, 7.4), 6, height=1.8, skin="d8a080", shirt="3a62b8", breeches="e8e4dc", boots="2a2420", hat="wide", hat_colour="8a9298",
             arms=("down", "hip"))
    P.person(feet(117, 5.8), 10, height=1.86, skin="d8a080", arms=("hip", "down"), **MUSKETEER)
    P.person(feet(172, 5.7), -4, height=1.88, skin="c89070", arms=("down", "down"), **MUSKETEER)
    P.person(feet(207, 6.6), -20, height=1.8, skin="c89070", shirt="f0f0f0", stripes="2a4c9a", breeches="2a2e3a", boots="1e1a18", hat="cap",
             hat_colour="2a3050", arms=("down", "out"))


def soldiers():
    """17: eight soldiers behind a row of four guns, casks lying in the lower left, the sails dull violet."""
    cam = quay_backdrop("b8a0a8", barrels=True)
    for k, (px, depth) in enumerate(((113, 10.2), (144, 11.0), (160, 12.6), (172, 12.6), (184, 12.0), (196, 15.6), (214, 14.4), (230, 14.4))):
        kit = dict(MUSKETEER, sash=None, waistcoat="2e6a34", coat="2e6a34")
        P.person(feet(px, depth), 6, height=1.8, skin="d8a888", arms=("hip", "down") if k == 0 else ("down", "down"), **kit)
    for px, py in ((132, 128), (172, 122), (206, 115), (226, 110)):
        p = N.pic_ground(cam, px, py)
        M.cannon((p.x, p.y, 0), 62, 2.2)


def poster():
    """6: a great sheet nailed up close on the right, its top rolled, the pirate drawn on it over lines of scrawl; a small one
    on a board at the left edge, over it a ship's stern with rigging; between them a ship under sail, a rail, casks."""
    ink = M.ink_portrait()
    E.reset()
    N.setup(*SIZE, SAMPLES)
    M.blue_day(-130, 30, 3.6, clouds=24, seed=61, cloud_y=170, cloud_z=40, spread=(220, 50, 24), high=5)
    E.sea("1e52a8", amp=0.25, at=(0, 200, -1.2))
    cam = N.camera((0, 0, 1.42), (0, 20, 1.75), 40)
    B.box((60, 15, 1.2), at=(10, 1.5, -0.6), material=col("4a423a", 0.9))
    paper = M.image_material("poster", M.np_image("poster", M.poster_image(ink)), 0.85)
    tall, r, start = 1.22, 0.06, 0.88

    def curl(u, v):
        dz = dy = 0.0
        if v > start:
            arc = (v - start) * tall
            dz, dy = -(arc - r * math.sin(arc / r)), -r * (1 - math.cos(arc / r))
        return (0, dy - 0.012 * math.sin(u * 7 + v * 3), dz)
    big = M.sheet(1.02, tall, paper, 16, 28, curl, "poster")
    middle = N.pic_at(cam, 168, 70, 2.0)
    big.data.transform(Matrix.Translation(middle) @ Matrix.Rotation(math.radians(-16), 4, "Z") @ Matrix.Rotation(math.radians(-4), 4, "Y"))
    nail = N.pic_at(cam, 144, 8, 1.8)
    B.tube([tuple(nail), tuple(nail + Vector((-0.03, -0.08, 0.05)))], 0.012, col("2a2a2c", 0.4, metal=0.6), segs=6)
    small = M.sheet(0.5, 0.42, M.image_material("poster_small", M.np_image("poster_small", M.poster_image(ink, 300, 260, 7, 2)), 0.85), 6, 6, None,
                    "poster_small")
    spot = N.pic_at(cam, 17, 109, 3.8)
    small.data.transform(Matrix.Translation(spot) @ Matrix.Rotation(math.radians(14), 4, "Z"))
    B.box((0.62, 0.06, 0.56), at=tuple(spot + Vector((0, 0.05, 0))), material=B.M("wood"), rot=(0, 0, 14))
    B.box((0.1, 0.1, 1.2), at=(spot.x + 0.2, spot.y + 0.1, 0.4), material=B.M("wood_dark"))
    M.tint(E.ship("galleon", (-11.5, 14.5, -1.0), 182, scale=1.25, bare=True), 0.55)
    E.ship("frigate", (-1.6, 34, -1.2), 200, scale=1.3)
    M.rail((-5.0, 8.6, 0), (0.4, 8.6, 0), 0.95)
    for px in (71, 79):
        p = N.pic_at(cam, px, 90, 9.6)
        E.barrel((p.x, p.y, 0.45), 0.32, 0.9)
    p = N.pic_ground(cam, 92, 138)
    M.barrel_lying((p.x, p.y, 0.42), 0.42, 1.0, 62)


def yard():
    """14: a bare hull on the slip, its bow towards us and to the right, its sails furled on the yards, a row of posts and
    shores along its side, casks and crates on the piers on both sides, the sea behind under a pale sky."""
    M.blue_day(-150, 32, 3.4, clouds=30, seed=141, cloud_y=170, cloud_z=40, spread=(220, 50, 24), high=6, horizon="d8e4f0", zenith="4a7cc0")
    E.sea("1e52a8", amp=0.25, at=(0, 200, -1.2))
    cam = N.camera((0.6, -4.2, 5.2), (0.2, 20, 3.0), 34)
    wood, dark = B.M("wood"), B.M("wood_dark")
    yaw, centre = 318, Vector((-0.2, 13, -1.2))
    hull = N.BB.ship_model("assets/models/ships/tripo/galleon.glb", bare=True, size=17.0, keep_bounds=False)
    hull.append(M.K.underbody(hull, 1.9, col("4a3420", 0.7)))
    M.K.transform(hull, Matrix.Translation(centre) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Translation((0, 0, 1.9)))
    M.tint(hull, 0.48)
    a = math.radians(yaw)
    along, across = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    for t, z, half in ((-4.6, 11.0, 4.0), (0.6, 12.4, 6.2), (4.6, 11.6, 4.4), (10.5, 6.6, 3.0)):
        mid = centre + along * t + Vector((0, 0, z))
        B.tube([tuple(mid - across * half), tuple(mid + across * half)], 0.3, col("f4f0e6", 0.9, 0.15), segs=5)
    for k in range(8):
        foot = centre + along * (-6.5 + k * 1.55) - across * 3.1
        B.cyl(0.14, 6.2, at=(foot.x, foot.y, foot.z + 3.4), material=wood if k % 2 else dark, segs=6)
        B.tube([tuple(foot - across * 1.3 + Vector((0, 0, 1.3))), tuple(foot + Vector((0, 0, 3.2)))], 0.13, dark, segs=4)
    pier = col("3a332c", 0.9)
    B.box((12, 26, 1.4), at=(-10.4, 9, -0.5), material=pier, rot=(0, 0, 6))
    B.box((12, 26, 1.4), at=(12.0, 9, -0.5), material=pier, rot=(0, 0, 4))
    for px, py, size, up in ((8, 141, 1.0, 0), (34, 140, 0.95, 0), (14, 124, 1.0, 0), (12, 126, 0.85, 1.0), (222, 141, 1.05, 0), (238, 136, 1.0, 0),
                             (228, 126, 1.0, 0), (186, 118, 0.9, 0)):
        p = N.pic_ground(cam, px, py, 0.2)
        E.crate((p.x, p.y, 0.2 + up), size, math.radians(px % 17))
    for px, py, up in ((40, 121, 0), (28, 113, 0), (203, 118, 0), (218, 114, 0), (200, 106, 0), (203, 118, 1.05)):
        p = N.pic_ground(cam, px, py, 0.2)
        E.barrel((p.x, p.y, 0.75 + up), 0.5, 1.05)
    p = N.pic_ground(cam, 40, 121, 0.2)
    M.barrel_lying((p.x, p.y, 1.75), 0.45, 1.0, 20)


def frame_works(seed):
    """The burnt works (20): a long timber frame of posts, beams and cross braces, a lattice
    tower, a dark broken wall on the left."""
    rnd = random.Random(seed)
    m = col("3a2a1e", 0.85)
    for row, y in enumerate((24.0, 29.0)):
        for k in range(9):
            x = -4 + k * 2.6
            h = 4.2 + rnd.uniform(-0.6, 0.6) if k % 4 else 5.0
            B.box((0.3, 0.3, h), at=(x, y, h / 2), material=m)
            if k < 8:
                B.box((2.6, 0.26, 0.26), at=(x + 1.3, y, 4.1 + rnd.uniform(-0.15, 0.15)), material=m, rot=(0, rnd.uniform(-3, 3), 0))
                B.tube([(x, y - 0.1, 0.4), (x + 2.6, y - 0.1, 4.0)], 0.1, m, segs=4)
                B.tube([(x + 2.6, y - 0.1, 0.4), (x, y - 0.1, 4.0)], 0.1, m, segs=4)
    for k in range(9):
        x = -4 + k * 2.6
        B.box((0.24, 5, 0.24), at=(x, 26.5, 4.2), material=m)
    # The lattice tower.
    for dx in (0, 1.4):
        for dy in (0, 1.4):
            B.box((0.2, 0.2, 8.5), at=(3.2 + dx, 26.0 + dy, 4.25), material=m)
    for k in range(6):
        z = k * 1.4
        B.tube([(3.2, 26.0, z), (4.6, 26.0, z + 1.4)], 0.07, m, segs=4)
        B.tube([(4.6, 26.0, z), (3.2, 26.0, z + 1.4)], 0.07, m, segs=4)
    # The dark wall on the left, broken.
    E.wall(-14, -6.5, 20, 6.5, col("1e1a18", 0.9), seed, 1.2, broken=3.5, step=0.9)


def works():
    """20: the burnt works at dusk under a dark cloudy sky: the timber frames black against the evening, fire behind the
    broken wall on the left and along the fence on the right, embers on the ground, smoke going up."""
    M.sky("8a8a98", "2a2c38", 0.7, mid="4a4c5a")
    E.sun(60, 6, 1.0, "ffb070")
    E.clouds(22, (0, 150, 34), (220, 40, 18), 401, colour="4a4a56", emit=0.1, size=(10, 22))
    E.grid(200, 120, 4, lambda x, y, r: r.uniform(0, 0.5), col("2a2420", 0.95), at=(0, 50, -0.3), seed=402)
    frame_works(403)
    rnd = random.Random(410)
    for k in range(12):
        B.box((rnd.uniform(2, 5), 0.25, 0.25), at=(rnd.uniform(-10, 10), rnd.uniform(4, 16), 0.12), material=col("1e1612", 0.9),
              rot=(0, 0, rnd.uniform(-40, 40)))
    for k in range(24):
        B.ico(rnd.uniform(0.04, 0.09), at=(rnd.uniform(-9, 12), rnd.uniform(8, 26), 0.03), material=col("ff6a18", 0.5, 3.0), subdiv=1)
    E.point_light((-3, 14, 3), 1200, "ff7a20", 2.0)
    E.point_light((10, 24, 3), 1000, "ff7a20", 2.0)
    for k, (at, size, light) in enumerate((((-6.0, 19.5, 0.0), 1.0, 0.3), ((-4.6, 20.5, 1.5), 0.9, 0.0), ((-3.6, 18.5, 0.0), 0.8, 0.0),
                                           ((-6.8, 19.0, 2.5), 0.8, 0.0), ((9.0, 26.0, 0.0), 0.9, 0.25), ((11.5, 27.0, 0.0), 0.8, 0.0),
                                           ((13.5, 25.5, 0.0), 0.7, 0.0), ((7.0, 27.5, 0.5), 0.6, 0.0))):
        M.flames(at, 420 + k, size, light)
    N.smoke_rising((-5.0, 20.0, 4.0), 430, 2.0, n=12, size=1.4, rise=20, drift=(8.0, 12.0), colour="5a5654", alpha=0.32)
    N.smoke_rising((10.0, 26.0, 3.0), 431, 2.0, n=10, size=1.2, rise=18, drift=(6.0, 10.0), colour="5a5654", alpha=0.28)
    N.camera((0.5, -5.5, 1.9), (2.5, 30, 5.2), 32)


def ruins():
    """21: we look through a broken wall into the fort's yard: the wall close on the left with great beams fallen over it,
    lower on the right with a pale, snapped beam; in the yard a round tower with battlements, a wooden gallery along the
    far wall, a small fire; at the right edge a black building; heaps of rubble before us; a heavy sky."""
    M.sky("8a8a94", "34343e", 0.8, mid="5a5a66")
    E.sun(-150, 30, 2.6, "e8e4e0")
    E.clouds(30, (0, 150, 46), (220, 40, 26), 211, colour="6a6a78", emit=0.1, size=(12, 26))
    stone = B.mat("fort_stone_r", "6a6864", col2="4a4846", tex="noise", scale=2.2, rough=0.95)
    wood, dark = col("7a4a22", 0.85), col("3a2a1c", 0.85)
    E.grid(200, 120, 4, lambda x, y, r: r.uniform(0, 0.3), col("3e3a34", 0.95), at=(0, 50, -0.2), seed=212)
    cam = N.camera((0, -1.5, 2.6), (0, 20, 2.0), 32)
    # The near walls of small stones in courses, broken down towards the gap between them: their tops by the picture's x.
    rnd = random.Random(213)
    stones = [B.mat("near_stone_%d" % k, c, col2="4a4846", tex="noise", scale=2.2, rough=0.95) for k, c in enumerate(("7a7874", "6a6864", "5c5a58"))]
    tops = ((-14, 20), (30, 24), (36, 40), (56, 44), (64, 62), (78, 70), (84, 94), (94, 116), (101, 190), (166, 190), (174, 116), (184, 94), (194, 76), (208, 68), (222, 76), (262, 72))
    for row in range(28):
        z = 0.1 + row * 0.2
        x = -5.0 + (row % 2) * 0.22
        while x < 5.6:
            w = rnd.uniform(0.34, 0.5)
            here = N.pic_at(cam, 0, 72, 5.0), N.pic_at(cam, 240, 72, 5.0)
            px = (x + w / 2 - here[0].x) / (here[1].x - here[0].x) * 240
            top = next((y0 + (y1 - y0) * (px - x0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(tops, tops[1:]) if x0 <= px <= x1), 144)
            if z < N.pic_at(cam, px, top, 5.0).z + rnd.uniform(-0.12, 0.12):
                B.box((w * 0.96, 0.9, 0.19), at=(x + w / 2, 5.0 + rnd.uniform(-0.05, 0.05), z), material=rnd.choice(stones), rot=(0, 0, rnd.uniform(-2, 2)))
            x += w
    E.sun(-20, 40, 1.0, "d8d8e0")
    for a, b, r, m in (((8, 86), (20, 168), 0.22, wood), ((26, 92), (58, 112), 0.16, wood), ((58, 44), (40, 90), 0.17, dark), ((22, -8), (8, 40), 0.2, wood)):
        B.tube([tuple(N.pic_at(cam, a[0], a[1], 4.4)), tuple(N.pic_at(cam, b[0], b[1], 4.2))], r, m, segs=4)
    pale = col("b8b6b2", 0.8)
    B.tube([tuple(N.pic_at(cam, 200, 82, 4.6)), tuple(N.pic_at(cam, 228, 118, 4.2)), tuple(N.pic_at(cam, 212, 150, 3.8))], 0.2, pale, segs=4)
    # The yard behind: the tower, the wall with its gallery, broken timbers, a fire, the black house.
    M.tower(tuple(N.pic_ground(cam, 120, 86)), 1.5, 5.6, stone)
    E.wall(-13, 3, 24, 4.4, stone, 215, 1.4, broken=1.0)
    for k in range(12):
        x = -13 + k * 1.4
        B.box((0.16, 0.16, 1.6), at=(x, 23.2, 5.2), material=wood)
    B.box((16.5, 0.18, 0.18), at=(-5.0, 23.2, 5.9), material=wood)
    rnd = random.Random(217)
    for k in range(12):
        p = N.pic_ground(cam, rnd.uniform(140, 178), 90)
        B.tube([(p.x, p.y, 0.3), (p.x + rnd.uniform(-1.5, 1.5), p.y + 0.4, rnd.uniform(2.2, 3.6))], 0.12, wood if k % 2 else dark, segs=4)
    M.flames(tuple(N.pic_ground(cam, 162, 92)), 219, 0.6, light=0.1)
    p = N.pic_at(cam, 232, 60, 14)
    B.box((6, 5, 5.4), at=(p.x + 2.4, 14, 2.7), material=col("16161a", 0.9))
    for px in (58, 106):
        c = N.pic_ground(cam, px, 140)
        for _ in range(60):
            r, a = rnd.uniform(0, 0.7), rnd.uniform(0, math.tau)
            B.box((0.16, 0.16, 0.13), at=(c.x + r * math.cos(a), c.y + r * math.sin(a) * 0.6, (0.7 - r) * 1.1), material=stone,
                  rot=(rnd.uniform(0, 40), rnd.uniform(0, 40), rnd.uniform(0, 90)))
    E.rubble((0.5, 9, 0), (4, 2.5), 26, 220, [stone, dark], (0.2, 0.6))


# The picture's name in missions_paint.py and its scene.
SENT = {"3": chase, "6": poster, "quay": quay_backdrop, "7": captain, "8": lady, "9": crew, "14": yard, "17": soldiers,
        "18": film("escrb04", 20), "20": works, "21": ruins}
K = float(os.environ.get("MISSIONS_SCALE", 1.0))
SIZE = (int(1536 * K), int(1024 * K))
SAMPLES = int(os.environ.get("MISSIONS_SAMPLES", 32))

if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--") + 1:] or list(SENT)
    out = os.path.join(HERE, "render", "sent")
    os.makedirs(out, exist_ok=True)
    for name in wanted:
        E.reset()
        N.setup(*SIZE, SAMPLES)
        SENT[name]()
        N.sk.render(os.path.join(out, "mission_%s.png" % name))
