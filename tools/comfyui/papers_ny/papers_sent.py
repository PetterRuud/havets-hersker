"""What the painter is shown for the drawings washed into the papers of Grafikk: ny (papers_paint.py, issue #93): rough
scenes of our own with everything where the original has it. The cabin is the exception: it has the original's subject and
a room of its own, as the painted one before it followed the original's line by line.

    Blender -b -P tools/comfyui/papers_ny/papers_sent.py -- [NAME ...]

writes tools/comfyui/papers_ny/render/<name>.png. Places are given in the original's own pixels: a book page is 400 x 370
(topics.png), shown square with 15 more over and under it; the battle's paper and the hall of fame are 640 x 480. The credits'
scene is menu_ny/credits_render.py's. PAPERS_SCALE and PAPERS_SAMPLES are for a quick look.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("battle/boards", "films_ny", "book_ny")]
import events_render as E  # noqa: E402  (puts icons/commands and tools/blender on the path)
import bpy  # noqa: E402
import build as B  # noqa: E402
import scene_kit as sk  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

col = E.col
PAGE = (0, -15, 400, 400)       # what is shown, in the original's pixels: x, y, w, h
BOARD = (0, 0, 640, 480)


class View:
    """A camera and the original's pixels it shows."""

    def __init__(self, box, at, look, lens):
        E.camera(at, look, lens)
        self.cam, self.box, self.lens = bpy.context.scene.camera, box, lens
        bpy.context.view_layer.update()

    def ray(self, px, py):
        x, y, w, h = self.box
        side = 36.0 / self.lens         # the wider side's width a unit away
        d = Vector(((px - x - w / 2) / max(w, h) * side, -(py - y - h / 2) / max(w, h) * side, -1.0))
        return self.cam.location.copy(), (self.cam.matrix_world.to_3x3() @ d)

    def at(self, px, py, depth):
        """The point depth units along y that shows at (px, py)."""
        o, d = self.ray(px, py)
        return o + d * ((depth - o.y) / d.y)

    def ground(self, px, py, z=0.0):
        o, d = self.ray(px, py)
        return o + d * ((z - o.z) / d.z)

    def units(self, point, px):
        """How long px of the picture is at the point's distance."""
        return px / max(self.box[2:]) * 36.0 / self.lens * (point - self.cam.location).dot(self.cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))

    def ship(self, kind, px, py, length_px, yaw, **kw):
        """A ship whose waterline's middle shows at (px, py), length_px long were it seen broadside."""
        at = self.ground(px, py)
        return at, E.ship(kind, tuple(at), yaw, scale=self.units(at, length_px) / E.LENGTH[kind], **kw)


def tint(objs, k, toward):
    """A Tripo hull's colours, its vertex colours, mixed towards a colour; k is how much of its own stays."""
    target = B.lin(toward)[:3]
    for o in objs:
        attr = o.data.color_attributes.get("Color") if o.type == "MESH" else None
        for d in attr.data if attr else ():
            d.color = (*(c * k + t * (1 - k) for c, t in zip(d.color, target)), d.color[3])


def captain():
    """The book's first page: a bust, the head turned a little, the light from the right."""
    import book_render as K
    objs = K.import_glb("tools/comfyui/book_ny/models/captain.glb")
    K.transform(objs, Matrix.Rotation(math.radians(-90), 4, "Z"))
    K.fit(objs, 2.0, yaw=-16)
    K.world("efe6d4", 0.75)
    K.sun(64, 30, 3.6)
    View(PAGE, (0.02, -4.1, 1.25), (0.02, 0, 1.0), 52)


def galleon():
    """The ships' page: a great galleon seen low from behind, its stern close at the right, its bow away to the left; the
    shore's hill behind it at the right."""
    E.sky("f2ece0", "cfc8b8", 0.9)
    E.sun(-120, 36, 3.6)
    E.sea("8a7a60", amp=0.2)
    v = View(PAGE, (0, 0, 1.3), (0, 20, 6.4), 30)
    v.ship("galleon", 182, 312, 285, 132)
    p = v.at(330, 296, 40)
    E.grid(60, 30, 3, lambda x, y, r: max(0.0, 9 - 0.018 * (x * x + 2 * y * y)) + r.uniform(0, 0.6), col("6a5a40", 0.9), at=(p.x + 14, p.y + 40, -1.6), seed=12)


def battle():
    """The battle's paper: at the right a great ship under full sail, its bow to the left; a ship under bare masts far off in
    the middle; a wreck at the left with its mast leaning out; a mast with its yard crossed, standing out of the water; in
    front old guns, timbers and a broken rail awash."""
    E.sky("f2e8d4", "d8ccb4", 1.0)
    E.sun(-60, 32, 3.4)
    E.sea("a08c68", amp=0.12, step=2.0)
    v = View(BOARD, (0, 0, 2.6), (0, 30, 6.4), 30)
    wood, dark, iron = col("6a4e30", 0.85), col("3e2e1e", 0.9), col("38322c", 0.6)
    v.ship("galleon", 548, 352, 410, 236)
    v.ship("frigate", 311, 326, 125, 178, bare=True)
    at = v.ground(122, 334)
    wreck = E.ship("fluyt", (0, 0, 0), 0, bare=True, scale=v.units(at, 100) / 9.0, sink=0.0)
    m = Matrix.Translation(at + Vector((0, 0, -0.9))) @ Matrix.Rotation(math.radians(30), 4, "Z") @ Matrix.Rotation(math.radians(16), 4, "Y")
    for o in wreck:
        o.data.transform(m)
    tint(wreck, 0.3, "4a3a28")
    foot = v.ground(362, 380)
    d = foot.y
    B.tube([tuple(v.at(356, 388, d)), tuple(v.at(446, 262, d))], 0.13, dark, segs=6)
    B.tube([tuple(v.at(386, 278, d)), tuple(v.at(452, 332, d))], 0.07, dark, segs=6)
    B.tube([tuple(v.at(366, 324, d)), tuple(v.at(434, 378, d))], 0.1, dark, segs=6)
    for (x0, y0), (x1, y1), r, material in (((212, 346), (312, 380), 0.24, iron), ((300, 376), (352, 390), 0.12, wood), ((146, 386), (190, 420), 0.2, iron),
                                            ((132, 402), (160, 432), 0.14, iron), ((268, 338), (308, 372), 0.09, dark)):
        a, b = v.ground(x0, y0), v.ground(x1, y1)
        B.tube([(a.x, a.y, 0.25), (b.x, b.y, 0.1)], r, material, segs=8)
    a, b = v.ground(216, 418), v.ground(294, 414)
    for k in range(7):
        p = a.lerp(b, k / 6)
        B.box((0.1, 0.1, 0.7), at=(p.x, p.y, 0.3), material=dark)
    B.tube([(a.x, a.y, 0.65), (b.x, b.y, 0.65)], 0.09, dark, segs=5)


def cabin():
    """The hall of fame: a great cabin seen from its door towards the stern, nobody in it: a row of five tall windows slanting
    out over the sea, a bench under them, beams overhead with a lamp on chains; a table across the middle with a chart, books and
    candles; an armchair turned from it at the left, a globe on its stand and a chest at the right, a bunk behind a curtain."""
    E.sky("fff6e4", "f4e8d0", 1.6)
    E.sun(-172, 32, 5.0)
    wood, dark, pale, cloth = col("9a7a52", 0.85), col("5a4228", 0.9), col("d8c49c", 0.9), col("8a6a48", 0.95)
    paper, glass = col("f4e8cc", 0.9), col("fff8e8", 0.4, 1.6)
    View(BOARD, (0.5, -4.6, 1.75), (0.1, 3.0, 1.42), 25)
    for k in range(16):
        B.box((0.42, 9.0, 0.05), at=(-3.3 + k * 0.42, 0, 0), material=wood if k % 2 else dark)
    B.box((7.4, 9.0, 0.06), at=(0, 0, 2.95), material=wood)
    for k in range(6):
        B.box((7.4, 0.2, 0.24), at=(0, -3.6 + k * 1.3, 2.8), material=pale)
    for side in (-1, 1):
        B.box((0.1, 9.0, 3.0), at=(side * 3.45, 0, 1.5), material=wood)
        for k in range(4):
            B.box((0.18, 0.18, 2.9), at=(side * 3.32, -3.0 + k * 1.9, 1.45), material=pale)
    B.box((7.0, 0.12, 0.95), at=(0, 3.62, 0.47), material=wood)
    B.box((7.0, 0.7, 0.12), at=(0, 3.25, 0.62), material=cloth)
    B.box((7.0, 0.12, 0.5), at=(0, 3.9, 2.75), material=wood)
    for k in range(5):
        x = -2.5 + k * 1.25
        B.box((1.02, 0.03, 1.6), at=(x, 3.78, 1.72), material=glass, rot=(-8, 0, 0))
        for dx in (-0.25, 0.0, 0.25):
            B.box((0.035, 0.05, 1.6), at=(x + dx, 3.74, 1.72), material=dark, rot=(-8, 0, 0))
        for dz in (-0.5, -0.17, 0.17, 0.5):
            B.box((1.02, 0.05, 0.035), at=(x, 3.74 + dz * 0.13, 1.72 + dz), material=dark)
    for k in range(6):
        B.box((0.2, 0.16, 1.9), at=(-3.12 + k * 1.25, 3.72, 1.7), material=pale, rot=(-8, 0, 0))
    # The table with its cloth, a chart, two books and candles.
    B.box((2.5, 1.15, 0.09), at=(0.15, 0.6, 0.86), material=wood)
    for x in (-0.95, 1.25):
        for y in (0.2, 1.0):
            B.cyl(0.07, 0.84, at=(x, y, 0.42), material=dark, segs=8)
    B.box((1.2, 0.75, 0.015), at=(0.1, 0.5, 0.92), material=paper, rot=(0, 0, 6))
    B.tube([(-0.55, 0.2, 0.96), (-0.45, 0.85, 0.96)], 0.05, paper, segs=8)
    B.box((0.4, 0.3, 0.1), at=(1.0, 0.75, 0.96), material=dark, rot=(0, 0, 20))
    B.box((0.34, 0.26, 0.08), at=(1.0, 0.75, 1.05), material=cloth, rot=(0, 0, -8))
    for x, h in ((-0.75, 0.34), (0.72, 0.26)):
        B.cyl(0.11, 0.03, at=(x, 0.95, 0.93), material=dark, segs=10)
        B.cyl(0.035, h, at=(x, 0.95, 0.93 + h / 2), material=paper, segs=8)
    # The lamp over it.
    B.cyl(0.17, 0.3, at=(0.15, 0.7, 2.06), material=paper, segs=8, r2=0.12)
    for a in (90, 210, 330):
        B.tube([(0.15 + 0.15 * math.cos(math.radians(a)), 0.7 + 0.15 * math.sin(math.radians(a)), 2.2), (0.15, 0.7, 2.7)], 0.012, dark, segs=4)
    # The armchair at the left, turned to the windows.
    turn = Matrix.Translation(Vector((-1.75, -0.7, 0))) @ Matrix.Rotation(math.radians(-32), 4, "Z")
    for o in (B.box((0.8, 0.75, 0.16), at=(0, 0, 0.46), material=cloth), B.box((0.8, 0.14, 0.95), at=(0, -0.38, 0.95), material=cloth, rot=(8, 0, 0)),
              B.box((0.12, 0.7, 0.1), at=(-0.4, 0, 0.74), material=dark), B.box((0.12, 0.7, 0.1), at=(0.4, 0, 0.74), material=dark)):
        o.data.transform(turn)
    # At the right a globe on its stand, a chest, and the bunk behind its curtain.
    B.uvsphere(0.36, at=(1.95, -0.75, 0.95), material=pale, segs=14, rings=8)
    B.torus(0.42, 0.03, at=(1.95, -0.75, 0.95), material=dark, segs=24, rsegs=6)
    for a in (30, 150, 270):
        B.tube([(1.95 + 0.4 * math.cos(math.radians(a)), -0.75 + 0.4 * math.sin(math.radians(a)), 0.93), (1.95 + 0.26 * math.cos(math.radians(a)), -0.75 + 0.26 * math.sin(math.radians(a)), 0.0)],
               0.03, dark, segs=5)
    B.box((0.75, 1.5, 0.5), at=(3.0, 1.6, 0.7), material=dark)
    B.box((0.05, 0.9, 2.0), at=(2.6, 1.3, 1.6), material=cloth)
    B.box((1.0, 0.55, 0.5), at=(-2.7, 2.4, 0.27), material=dark, rot=(0, 0, 10))
    B.box((0.05, 0.85, 1.05), at=(-3.36, 0.9, 1.75), material=paper)
    B.box((0.03, 0.68, 0.88), at=(-3.32, 0.9, 1.75), material=dark)


SENT = {"captain": (captain, PAGE), "galleon": (galleon, PAGE), "battle": (battle, BOARD), "cabin": (cabin, BOARD)}
K = float(os.environ.get("PAPERS_SCALE", 1.0))
SAMPLES = int(os.environ.get("PAPERS_SAMPLES", 32))

if __name__ == "__main__":
    out = os.path.join(HERE, "render")
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[sys.argv.index("--") + 1:] or list(SENT):
        scene, box = SENT[name]
        E.reset()
        sc = sk.setup_render(int(1280 * K), int(1280 * K * box[3] / box[2]), SAMPLES)
        sc.cycles.use_denoising = True
        sc.view_settings.exposure = 0.0
        scene()
        sk.render(os.path.join(out, name + ".png"))
