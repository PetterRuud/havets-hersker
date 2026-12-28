"""What the painter is shown for the pictures of the box after a battle (events_paint.py, issue #89): a scene of our
own with everything where the original has it, at 3:2, which the painter can answer in. The picture's own 5:3 is cut
from it. Some are a frame of the news film or the mission letter's scene with the same subject, the others are laid
out here, roughly, as the painter models everything anew.

    Blender -b -P tools/comfyui/battle/boards/events_sent.py -- [N ...]

writes tools/comfyui/battle/boards/render/sent/event_<n>.png, 1536 x 1024. BEREIGX has the same picture for 4 and 10
and for 7 and 9, so 9 and 10 are not here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "news_ny"))
import news_render as N  # noqa: E402  (puts the other kits on the path)
import missions_render as M  # noqa: E402

E, B = N.E, N.B


def film(name, frame):
    count, build = N.FILMS[name]
    return lambda: build()(frame, count)


def fleet_won():
    """0: two ships bow on in the middle, a ship's sails and side close on the right in shadow, a bow with its
    bowsprit low on the left, stays across the upper left corner."""
    M.blue_day(150, 34, 3.4, clouds=22, seed=5, cloud_y=200, cloud_z=60, spread=(240, 50, 40), size=(10, 24), high=6)
    E.sea("1e52a8", amp=0.3)
    E.ship("frigate", (-6.0, 33, 0), 268)
    E.ship("galleon", (3.2, 35, 0), 285)
    M.tint(E.ship("galleon", (11.2, 19, 0), 236, scale=1.75), 0.3)
    M.tint(E.ship("fluyt", (-10.2, 13, -1.0), 14, scale=1.2, bare=True), 0.6)
    rope = E.col("3a2c1c", 0.9)
    B.tube([(-5.2, 6, 8.2), (-3.2, 8, 4.8)], 0.03, rope, segs=4)
    E.camera((0, 0, 2.2), (0, 40, 9.0), 30)


def draw():
    """2: a leaden, still sea seen from high up under a pale sky, low black hills along the horizon, one ship left of
    the middle and two close together on the right, all fading."""
    E.sky("c4c6c8", "8e9296", 0.9)
    E.sun(20, 30, 1.0, "e8eef4")
    E.sea("4e5a6a", rough=0.3, amp=0.1)
    E.grid(700, 60, 10, lambda x, y, r: max(0.0, 11 * N.math.sin(x * 0.045 + 2.2) + r.uniform(0, 3)) if abs(y) < 25 else 0,
           E.col("16181c", 0.9), at=(20, 330, -1), seed=4)
    E.ship("frigate", (-7.5, 62, 0), 262, scale=1.5)
    E.ship("galleon", (9.0, 50, 0), 268, scale=1.3)
    E.ship("frigate", (15.0, 52, 0), 282, scale=1.3)
    for d, a in ((56, 0.25), (120, 0.3), (220, 0.35)):
        E.fog(d, a)
    E.camera((0, 0, 17), (0, 70, 9.5), 34)


def truce():
    """3: night; a ship bow on in the middle and a larger one cut by the right edge, both under torn sails that the
    fires on their decks light from below, bare burning masts far off on the left, smoke low over the water, timbers."""
    E.sky("1c2430", "04060a", 0.4, below="0c1016")
    E.sun(160, 20, 0.25, "8090b0")
    E.sea("101a24", rough=0.2, amp=0.3)
    E.ship("galleon", (-0.6, 23, 0), 272, scale=1.5)
    E.ship("galleon", (10.6, 19, 0), 255, scale=1.8)
    M.tint(E.ship("frigate", (-13.5, 46, 0), 250, bare=True), 0.4)
    for at, power in (((-0.6, 18.6, 3.0), 260), ((8.6, 14.6, 3.2), 320), ((9.4, 14.6, 9.0), 140), ((-13.5, 43, 4), 500)):
        E.point_light(at, power, "ff7a20", 0.6)
    for at, seed, size in (((-0.6, 20.0, 2.6), 1, 0.7), ((8.0, 15.8, 2.8), 2, 0.7), ((-14.5, 45, 3.0), 3, 0.9)):
        M.flames(at, seed, size, light=0.0)
    for at, turn in (((-1.5, 9, 0.2), 65), ((-4.5, 10, 0.1), 20), ((3.0, 11, 0.1), -30)):
        B.box((3.0, 0.35, 0.25), at=at, material=B.M("wood"), rot=(0, 0, turn))
    E.camera((0, 0, 3.6), (0, 30, 8.2), 32)


def booty():
    """8: over our deck, its rail, casks lying about, crates and bales, three ropes slanting down on the left: a ship
    under full sail close by, its bow to the right."""
    M.blue_day(150, 34, 3.4, clouds=16, seed=8, cloud_y=200, cloud_z=60, spread=(240, 50, 40), size=(10, 22), high=5)
    E.sea("1c5a80", amp=0.3, at=(0, 200, -2.6))
    M.plank_floor(-14, 14, -4, 9, 0.0, 801, "6a5238", 0.5, "5a4430")
    M.rail((-14, 9.0, 0), (14, 9.0, 0), 1.1, material=E.col("5a4026", 0.75))
    E.ship("galleon", (-1.7, 23, -3.0), 330, scale=1.4)
    for at in ((-0.4, 4.4, 0.5), (0.9, 5.2, 0.5), (1.9, 4.6, 0.5), (2.1, 6.8, 0.5)):
        E.barrel(at, 0.5, 1.1, lying=True)
    E.barrel((3.0, 5.4, 0.6), 0.5, 1.2)
    for at, size, turn in (((4.6, 5.4, 0), 1.2, 0.2), ((5.6, 6.6, 0), 1.7, -0.2), ((5.2, 4.2, 0), 0.8, 0.5)):
        E.crate(at, size, turn)
    B.cyl(0.3, 2.0, at=(3.6, 8.2, 1.0), material=B.M("wood_dark"), segs=8)
    rope = E.col("8a5a3a", 0.9)
    for x in (-4.4, -3.6, -2.7):
        B.tube([(x - 1.6, 4.0, 6.5), (x + 1.0, 3.2, -0.4)], 0.045, rope, segs=5)
    E.camera((0, -3.4, 3.1), (0, 20, 4.4), 28)


# The picture's number and its scene.
SENT = {0: fleet_won, 1: film("escra07", 36), 2: draw, 3: truce, 4: M.scene_2, 5: M.scene_5, 6: film("escra10", 10),
        7: film("escra02", 12), 8: booty}

if __name__ == "__main__":
    wanted = [int(a) for a in sys.argv[sys.argv.index("--") + 1:]] or sorted(SENT)
    out = os.path.join(HERE, "render", "sent")
    os.makedirs(out, exist_ok=True)
    for n in wanted:
        E.reset()
        N.setup(1536, 1024, 32)
        SENT[n]()
        N.sk.render(os.path.join(out, "event_%d.png" % n))
