"""What the news films' scenes share (films_ashore.py, films_afloat.py, run by news_films.py): the way from a place in
the original's picture to a place in the scene, things that change shape from frame to frame, keyed paths, and the
render. The scenes themselves are put together from the mission pictures' kits (missions_ny/missions_*.py) and from
tools/blender/ (bodies.py's people, open_sea.py, sail_ships.py). Imported inside Blender.

A place in a picture is given in the mission pictures' 960 x 576, four times the original's 240 x 144."""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools/comfyui/missions_ny"), os.path.join(ROOT, "tools/blender")]
import bodies as B  # noqa: E402
import missions_fire as F  # noqa: E402
import missions_scenes as M  # noqa: E402
import open_sea as O  # noqa: E402
import town_surfaces as S  # noqa: E402

TAU = math.tau
FOCUS = 35 / 36 * M.W      # how many pixels a unit is at a distance of one, in a 35 mm view


def smooth(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def path(keys, f):
    """Numbers or points keyed at frames [(frame, value), ...], followed smoothly through every key."""
    fs = [k[0] for k in keys]
    vs = [np.atleast_1d(np.asarray(k[1], float)) for k in keys]
    if f <= fs[0] or len(keys) == 1:
        out = vs[0]
    elif f >= fs[-1]:
        out = vs[-1]
    else:
        i = next(k for k in range(len(fs) - 1) if fs[k] <= f <= fs[k + 1])
        slope = lambda k: (vs[min(k + 1, len(vs) - 1)] - vs[max(k - 1, 0)]) / (fs[min(k + 1, len(vs) - 1)] - fs[max(k - 1, 0)])  # noqa: E731
        long = fs[i + 1] - fs[i]
        u = (f - fs[i]) / long
        out = (2 * u ** 3 - 3 * u ** 2 + 1) * vs[i] + (u ** 3 - 2 * u ** 2 + u) * long * slope(i) + (3 * u ** 2 - 2 * u ** 3) * vs[i + 1] + (u ** 3 - u ** 2) * long * slope(i + 1)
    return float(out[0]) if np.ndim(keys[0][1]) == 0 else tuple(out)


def shake(t, seed, rate=1.0):
    """A wavering number, about -1 to 1."""
    return float(F.noise(np.array([[t * rate, seed * 3.31, 0.5]]), 5, 2)[0]) * 2 - 1


def seen(cam, px, py, d):
    """The point that lies d ahead of the camera (along +y) under a point of the picture."""
    v = M.ray(cam, px / M.W, py / M.H)
    return Vector(cam.location) + v * (d / v.y)


def lying(cam, px, py, z=0.0):
    """The point at height z under a point of the picture."""
    return M.spot(cam, px / M.W, py / M.H, z)


def shown(cam, p):
    """Where in the picture a point is seen."""
    bpy.context.view_layer.update()
    v = cam.matrix_world.inverted() @ Vector(p)
    k = cam.data.lens / cam.data.sensor_width * M.W
    return M.W / 2 + v.x / -v.z * k, M.H / 2 - v.y / -v.z * k


class Moving:
    """What is built anew in every frame: `with moving:` takes away what was built inside it the time before."""

    def __init__(self):
        self.made = []

    def __enter__(self):
        for name in self.made:
            o = bpy.data.objects.get(name)
            if o:
                data = o.data
                bpy.data.objects.remove(o)
                if data and not data.users:
                    {"MESH": bpy.data.meshes, "CURVE": bpy.data.curves, "LIGHT": bpy.data.lights}.get(data.id_type, bpy.data.meshes).remove(data)
        self.before = {o.name for o in bpy.data.objects}

    def __exit__(self, *_):
        self.made = [o.name for o in bpy.data.objects if o.name not in self.before]


def between(a, b, long, spin=0.0):
    """The place of something that stands `long` high on its own foot, so that it goes from a to b."""
    a, b = Vector(a), Vector(b)
    way = b - a
    return Matrix.Translation(a) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(spin), 4, "Z") @ Matrix.Scale(way.length / long, 4)


def flat(points, material, thick=0.03, name="cut"):
    """A shape cut out of a board: points (x, z), its face to -y."""
    n = len(points)
    return M.put([(x, -thick / 2, z) for x, z in points] + [(x, thick / 2, z) for x, z in points],
                 [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], material, name)


def options(argv):
    return dict(a.split("=", 1) for a in argv if "=" in a)


def run(films, argv):
    """Renders the films' frames to OUT/<film>/NNN.png. films=a,b picks some, frames=0,40 only those frames, every=N
    every Nth and the last, part=1/3 every third from the first (for several processes at once), samples=N, scale=N
    times the original's size."""
    out, opts = os.path.abspath(argv[0]), options(argv[1:])
    scale, samples, every = float(opts.get("scale", 3)), int(opts.get("samples", 40)), int(opts.get("every", 1))
    part, of = (int(v) for v in opts.get("part", "1/1").split("/"))
    only = [int(f) for f in opts["frames"].split(",")] if "frames" in opts else None
    for film in opts.get("films", ",".join(films)).split(","):
        count, rate, build = films[film]
        M.reset()
        F.LIVE.clear()
        F.LIGHTS.clear()
        O.LAID.clear()
        animate = build()
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        S.render_on_gpu(sc)
        sc.cycles.samples, sc.cycles.use_denoising = samples, True
        sc.render.use_persistent_data = True
        sc.render.resolution_x, sc.render.resolution_y = int(240 * scale), int(144 * scale)
        sc.view_settings.view_transform = "Standard"
        os.makedirs(os.path.join(out, film), exist_ok=True)
        start, done = time.time(), 0
        for f in range(count):
            if (only is not None and f not in only) or (only is None and f % every and f != count - 1) or f % of != part - 1:
                continue
            file = os.path.join(out, film, "%03d.png" % f)
            if opts.get("missing") and os.path.exists(file):
                continue
            animate(f, f / rate)
            sc.render.filepath = file
            bpy.ops.render.render(write_still=True)
            done += 1
        print("FILM %s: %d frames in %.0f s" % (film, done, time.time() - start), flush=True)
        for q in F.LIVE:
            if os.path.exists(q[0].filepath):
                os.remove(q[0].filepath)
