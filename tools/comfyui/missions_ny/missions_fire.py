"""The mission letter's pictures of the yard, the battle and what burns (14, 19, 3, 20, 21), made as the others
are (missions_scenes.py, which runs them and holds what they share):

 3 kapern        three ships in battle: one on fire, one bow on and hit, the third firing its broadside
14 werft         a bare hull on the slip between its props, furled sails on the yards, casks on the quays
19 brandwerft    the same with the deck and both quays on fire
20 brandprod     a burnt-out works at dusk: a charred wall, a long timber frame, a lattice tower
21 brandfestung  a fort in ruins seen through the hole in its wall

Fire and smoke are real volumes: flame() a tongue of light, plume() smoke that the wind takes.
"""
import math
import os
import random
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np
from mathutils import Matrix, Vector

import missions_scenes as M
import open_sea as O
import picture_surfaces as Q
import sail_ships as V
import town_surfaces as S

W, H = M.W, M.H


# --- Fire and smoke --------------------------------------------------------------------------------------

GRIDS = os.path.join(M.HERE, "render", "grids")
WRITTEN = [0]
LIVE, LIGHTS = [], []      # what stands burning in the scene, for burn(): the news films move it


def noise(p, seed, octaves=5, rough=0.55):
    """Soft noise at the points (n, 3), 0 to 1 about 0.5: a lattice of random numbers read smoothly, finer and
    fainter with each octave."""
    out, amp, total = np.zeros(len(p), np.float32), 1.0, 0.0
    for o in range(octaves):
        g = np.random.default_rng(seed * 101 + o).random((32, 32, 32)).astype(np.float32)
        q = p * 2 ** o + 7.7 * o
        i = np.floor(q).astype(np.int32)
        f = (q - i).astype(np.float32)
        f = f * f * (3 - 2 * f)
        i0, i1 = i % 32, (i + 1) % 32
        row = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    row = row + w * g[(i1 if dx else i0)[:, 0], (i1 if dy else i0)[:, 1], (i1 if dz else i0)[:, 2]]
        out += amp * row
        total += amp
        amp *= rough
    return out / total


def ease(v, a, b):
    k = np.clip((v - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def _grid(name, step, low, shape, value, t=0.0):
    """value(points, seconds) at the cells of a grid, `step` apart from `low` on, as a file."""
    import openvdb
    x, y, z = (low[i] + step * np.arange(shape[i]) for i in range(3))
    p = np.stack(np.meshgrid(x, y, z, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    v = value(p, t).reshape(shape).astype(np.float32)
    v[v < 0.004] = 0
    grid = openvdb.FloatGrid()
    grid.copyFromArray(v)
    grid.name = "density"
    grid.transform = openvdb.createLinearTransform(voxelSize=step)
    f = os.path.join(GRIDS, name)
    openvdb.write(f, grids=[grid])
    return f


def _name(kind):
    # A name of its own every time: Blender keeps what it has once read from a path.
    WRITTEN[0] += 1
    return "%s_%d_%d.vdb" % (kind, os.getpid(), WRITTEN[0])


def _volume(name, at, step, low, shape, value, material):
    """A grid of numbers standing at `at`."""
    os.makedirs(GRIDS, exist_ok=True)
    d = bpy.data.volumes.new(name)
    d.filepath = _grid(_name(name), step, low, shape, value)
    d.materials.append(material)
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(at) + Vector(low)
    LIVE.append((d, name, step, low, shape, value))
    return o


def burn(t, flicker=0.3):
    """Every fire and smoke of the scene as it is t seconds on, its lights wavering with it."""
    old = [q[0].filepath for q in LIVE]
    with ThreadPoolExecutor(6) as pool:
        files = list(pool.map(lambda q: _grid(*q, t), [(_name(name), step, low, shape, value) for _, name, step, low, shape, value in LIVE]))
    for q, f in zip(LIVE, files):
        q[0].filepath = f
    for k, (d, energy) in enumerate(LIGHTS):
        d.energy = energy * (1 + 2 * flicker * float(noise(np.array([[t * 2.6, k * 3.3, 0.5]]), 7, 3)[0] - 0.5))
    for f in old:
        os.remove(f)


def _shader(name, make):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        n = S.Net.__new__(S.Net)
        m.use_nodes = True
        n.m, n.t = m, m.node_tree
        n.t.nodes.remove(n.t.nodes["Principled BSDF"])
        n.t.links.new(make(n, n.node("Attribute", attribute_name="density").outputs["Fac"]), n.t.nodes["Material Output"].inputs["Volume"])
    return m


def flame(at, r=0.4, high=1.4, seed=0, lean=(0.15, 0.0), heat=1.0, wide=1.0, colour=(1.0, 0.30, 0.045), fine=20):
    """A fire standing at `at`: tongues that break up as they rise, white-yellow where they are deep and red at
    the rim. wide draws its foot out along x; fine is how many cells its half breadth has."""
    m = _shader("m_flame_%d_%d" % (int(r * 100), int(heat * 100)), lambda n, d: n.node("Emission", colour, n.math("MULTIPLY", d, 10.0 * heat / r)).outputs[0])

    up = 1.4 * math.sqrt(high)

    def value(cells, t):
        k = np.maximum(cells[:, 2] / high, 0)
        way = k ** 1.3
        # Only the cells it can reach.
        near = np.hypot((cells[:, 0] - way * lean[0]) / wide, cells[:, 1] - way * lean[1]) < 1.5 * r * (1 - 0.72 * np.minimum(k, 1)) + 0.95 * (0.15 + 1.9 * k) * r
        out = np.zeros(len(cells), np.float32)
        p, k, way = cells[near], k[near], way[near]
        own = p / r + np.array((seed * 7.31, seed * 3.77, seed * 5.13)) % 29 - np.array((0, 0, up * t / r))
        slow = own * np.array((0.8, 0.8, 0.42))
        amp = (0.15 + 1.9 * k) * r
        u = (p[:, 0] - way * lean[0] + (noise(slow, seed, 3) - 0.5) * 2.4 * amp) / wide
        v = p[:, 1] - way * lean[1] + (noise(slow, seed + 50, 3) - 0.5) * 2.4 * amp
        body = 1 - np.hypot(u, v) / (r * (1 - 0.72 * np.minimum(k, 1)))
        # The tongues: ridges of noise drawn out upwards.
        warp = np.stack([noise(slow * 2.0, seed + 9, 2), noise(slow * 2.0, seed + 19, 2), 0 * k], -1) * 1.4
        lick = 1 - np.abs(2 * noise((own + warp) * np.array((1.9, 1.9, 0.62)), seed + 3, 5) - 1) * 2.6
        q = 0.95 * body + (lick - 0.62) * (0.35 + 1.25 * np.minimum(k, 1)) - 0.62 * k ** 1.5
        out[near] = ease(q, 0.02, 0.9) ** 1.35 * ease(k, 0, 0.05) * (1 - ease(k, 0.86, 1.0))
        return out
    e = r * max(1, wide) * 1.35 + 0.35 * r
    low = (min(0, lean[0]) - e, min(0, lean[1]) - 1.5 * r, 0)
    step = r / fine
    shape = tuple(int(v / step) + 1 for v in (abs(lean[0]) + 2 * e, abs(lean[1]) + 3 * r, high))
    return _volume("flame", at, step, low, shape, value, m)


def plume(at, r0, r1, high, lean=(1.0, 0.0), seed=0, colour=(70, 70, 78), thick=1.0, bend=1.3, ragged=1.0, fade=0.35, fine=26, up=1.3, glow=0.0):
    """Smoke from r0 wide at `at` to r1 at its top, lean the way its top has gone. fade is the share of the
    height at the top over which it thins away; fine how many cells its half breadth has; up how fast it rises; glow
    the daylight that a cloud this thin has all through it, which a render of few bounces leaves out."""
    def make(n, d):
        p = n.t.nodes.new("ShaderNodeVolumePrincipled")
        p.inputs["Color"].default_value = (*S.lin(*colour), 1)
        p.inputs["Density Attribute"].default_value = ""
        p.inputs["Anisotropy"].default_value = 0.2
        n.put(p.inputs["Density"], n.math("MULTIPLY", d, 4.5 * thick / r1))
        if glow:
            p.inputs["Emission Color"].default_value = (*S.lin(*colour), 1)
            n.put(p.inputs["Emission Strength"], n.math("MULTIPLY", d, 4.5 * thick / r1 * glow))
        return p.outputs[0]
    m = _shader("m_plume_%02x%02x%02x_%d_%d_%d" % (*colour, int(r1 * 100), int(thick * 100), int(glow * 100)), make)

    def value(p, t):
        k = np.clip(p[:, 2] / high, 0, 1)
        way = k ** bend
        wide = r0 + (r1 - r0) * k ** 0.8
        u, v = p[:, 0] - way * lean[0], p[:, 1] - way * lean[1]
        own = p / (0.5 * (r0 + r1)) + np.array((seed * 5.3, seed * 9.1, seed * 2.9)) % 31 - np.array((lean[0] / high, lean[1] / high, 1.0)) * (up * t / (0.5 * (r0 + r1)))
        warp = np.stack([noise(own * 0.9, seed + q, 3) - 0.5 for q in (1, 2, 3)], -1) * 1.5
        # Billows: noise folded at its middle, so that the smoke swells in round heads.
        puff = np.abs(2 * noise((own + warp) * 1.25, seed + 4, 5, 0.5) - 1)
        big = noise(own * 0.55, seed + 5, 2) - 0.5
        q = 1 - np.hypot(u, v) / wide + 1.5 * ragged * big + 1.9 * ragged * (0.42 - 1.5 * puff) * (0.35 + 0.65 * k)
        thin = 1 - (1 - 0.25) * k
        return ease(q, 0.0, 0.6) * ease(k, 0, 0.05) * (1 - ease(k, 1 - fade, 1.0)) * thin * (r1 / wide) ** 0.7
    r = max(r0, r1) * 1.55
    low = (min(0, lean[0]) - r, min(0, lean[1]) - r, 0)
    step = r1 / fine
    shape = tuple(int(v / step) + 1 for v in (abs(lean[0]) + 2 * r, abs(lean[1]) + 2 * r, high))
    return _volume("plume", at, step, low, shape, value, m)


def firelight(at, energy, size=0.6, colour=(255, 150, 60)):
    d = bpy.data.lights.new("fire", "POINT")
    d.energy, d.shadow_soft_size, d.color = energy, size, S.lin(*colour)
    o = bpy.data.objects.new("fire", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.visible_glossy = False
    LIGHTS.append((d, energy))
    return o


SMOKE = (152, 170, 196)


# --- The yard ----------------------------------------------------------------------------------------------

def bare_hull():
    """A hull without its paint, keel at z 0, bow +x, about ten units long: bluff at the bow, its stern raised."""
    aft, fore, beam = -4.5, 4.1, 1.62
    stem = lambda z: fore + 1.05 * math.sin(math.pi / 2 * min(1.0, max(0.0, z / 2.5))) ** 0.75  # noqa: E731
    post = lambda z: aft - 0.32 * z / 3  # noqa: E731

    def rail(k):
        return 2.85 + 1.2 * max(0.0, (0.42 - k) / 0.42) ** 1.2 + 0.26 * max(0.0, (k - 0.55) / 0.45) ** 2

    def skin(k, share):
        z = share * rail(k)
        u = min(1.0, z / 3.1)
        wide = math.sin(math.pi / 2 * min(1.0, share / 0.5 + 0.02)) ** 0.62 - 0.16 * max(0.0, share - 0.6) ** 1.2 * 2
        full = 1.5 + 2.6 * u
        bow = max(0.0, 1.0 - max(0.0, (k - 0.55) / 0.45) ** full) ** 0.8
        stern = 1.0 - (0.9 - 0.55 * min(1.0, share * 1.15)) * max(0.0, (0.4 - k) / 0.4) ** 1.8
        a, b = post(z), stem(z)
        return Vector((a + (b - a) * k, max(0.045, beam * wide * bow * stern), z))
    p = V.Parts()
    steps, rows = 90, 34
    for s in (1, -1):
        verts, extra = [], []
        for i in range(steps + 1):
            k = 1 - (1 - i / steps) ** 1.25
            for j in range(rows + 1):
                q = skin(k, j / rows)
                verts.append((q.x, q.y * s, q.z))
                extra.append((q.x + 9 * s, q.z + 0.35, j / rows))
        n = rows + 1
        p.add("hull", verts, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(steps) for j in range(rows)], extra)
        for share, r in ((1.0, 0.06), (0.86, 0.045), (0.6, 0.05)):
            p.tube("wale", [(q.x, q.y * s, q.z) for q in (skin(1 - (1 - i / 50) ** 1.25, share) for i in range(51))], r, 6)
        # Timberheads and the rail over them, fore and amidships.
        for i in range(17):
            q = skin(0.44 + 0.032 * i, 1.0)
            p.tube("wale", [(q.x, q.y * s, q.z - 0.1), (q.x, q.y * s, q.z + 0.3)], 0.045, 6)
        p.tube("wale", [(q.x, q.y * s, q.z + 0.24) for q in (skin(0.44 + 0.0135 * i, 1.0) for i in range(39))], 0.035, 6)
    # The transom, the deck in two steps and the bulwark's inside.
    ring = [skin(0, j / 12) for j in range(13)]
    p.add("panel", [(q.x, q.y, q.z) for q in ring] + [(q.x, -q.y, q.z) for q in ring], [(j, j + 1, 14 + j, 13 + j) for j in range(12)])
    for k0, k1, low in ((0.0, 0.33, 0.45), (0.33, 0.985, 0.62)):
        deck = []
        z = min(rail(k0), rail(k1)) - low if k0 else rail(0.3) - 0.1
        for i in range(21):
            k = k0 + (k1 - k0) * i / 20
            q = skin(k, z / rail(k))
            deck += [(q.x, q.y * 0.97, z), (q.x, -q.y * 0.97, z)]
        p.add("deck", deck, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(20)])
    q = skin(0.33, 0.9)
    p.box("panel", (q.x, 0, rail(0.33) - 0.45), (0.08, q.y * 1.9, 1.0))
    # Keel and stem, one black timber.
    line = [(aft - 0.2, 0.0), (0, 0.0), (fore - 0.4, 0.0)] + [(stem(z) + 0.02, z) for z in np.linspace(0.12, 3.5, 16)]
    verts, faces = [], []
    for i, (x, z) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        out = Vector((d.z, 0, -d.x))
        for w, y in ((-0.12, -0.1), (0.24, -0.085), (0.24, 0.085), (-0.12, 0.1)):
            verts.append(Vector((x, y, z)) + out * w)
    for i in range(len(line) - 1):
        faces += [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for j in range(4)]
    faces += [(0, 1, 2, 3), tuple(len(verts) - 4 + j for j in range(4))]
    p.add("dark", verts, faces)
    return p, skin, rail


def yard_scene(fire=False):
    quay, big = 0.5, 1.3
    cam = M.view((0, 0, 4.05), 35, 0.40)
    if fire:
        O.sky(M.SKY, cam, M.SKY_HORIZON, 0.62, 0.08, tone=(0.62, 0.74, 0.92), haze=(140, 158, 190), haze_height=0.14, haze_most=0.55, light=0.75, low=(130, 156, 190), high=(56, 88, 140))
        M.sun(205, 42, 3.0, (255, 236, 214), 2.5)
    else:
        O.sky(M.SKY, cam, M.SKY_HORIZON, 0.55, 0.1, haze=(196, 210, 236), haze_height=0.2, haze_most=0.85, light=0.95)
        M.sun(205, 42, 4.4, (255, 240, 220), 1.5)
    O.sea(cam, [], haze_from=14, body=(30, 96, 160), deep=(10, 44, 98))
    on = lambda px, py, z=quay: M.spot(cam, px / W, py / H, z)  # noqa: E731
    p, skin, rail = bare_hull()
    ship = Matrix.Translation((-1.45, 15.2, 0.02)) @ Matrix.Rotation(math.radians(-47), 4, "Z") @ Matrix.Scale(1.02, 4)
    hull = V.timber("m_bare", [(0, (112, 84, 58)), (0.6, (120, 92, 64)), (0.86, (92, 68, 48)), (0.9, (116, 88, 62))], 7.5)
    mats = {"hull": hull, "wale": Q.wood((92, 68, 46), "m_wale", "x"), "panel": Q.wood((74, 56, 42), "m_transom", "y", (0.22, "z")), "deck": Q.wood((140, 108, 74), "m_yard_deck", "x", (0.2, "y")),
            "dark": Q.wood((26, 22, 24), "m_stem", "z")}
    # Masts, furled sails, shrouds; the spritsail out on the bowsprit.
    r = V.Rig(14)
    at = [r.mast((x, 0, 1.5), (x - 0.15, 0, high), thick) for x, high, thick in ((3.35, 11.5, 0.15), (-0.1, 11.5, 0.14), (-2.75, 9.5, 0.11))]
    r.top(at[1](7.0), 0.42, True)
    r.top(at[2](6.5), 0.34, True)
    across = lambda c, half, b, thick=0.06: r.yard(c, half, b, thick)  # noqa: E731
    for c, half, fat, lumps in ((at[0](6.75), 2.3, 0.2, 14), (at[1](7.0), 1.9, 0.19, 12)):
        a, b = across(Vector(c) + Vector((0.2, 0, 0)), half, 40)
        r.furled(a, b, fat, lumps)
        for e in (a, b):
            r.rope(e, Vector(c) + Vector((0, 0, 1.6)), 0.014)
    fore, peak = Vector((-1.5, 0.3, 8.6)), Vector((-4.4, -1.35, 4.35))
    r.tube("spar", [fore, fore.lerp(peak, 0.5), peak], [0.05, 0.08, 0.04], 8)
    r.furled(fore, peak, 0.17, 13)
    r.tube("dark", [(3.7, 0, 2.9), (5.2, 0, 3.55), (7.2, 0, 4.6)], [0.14, 0.13, 0.07], 12)
    a, b = across((6.0, 0, 3.65), 1.65, 38, 0.05)
    r.furled(a, b, 0.15, 9)
    r.rope((7.1, 0, 4.55), at[0](9.6), 0.014)
    for x, top, rows in ((3.35, at[0](7.2), 17), (-0.1, at[1](7.0), 17), (-2.75, at[2](6.4), 13)):
        for s in (1, -1):
            k = (x + 4.6) / 9.6
            q = skin(k, 1.0)
            r.shrouds([(x + 0.15 - 0.17 * i, s * q.y, q.z + 0.1) for i in range(4)], top, rows, 0.016)
    lantern = Vector(skin(0, 1.0))
    r.tube("dark", [(lantern.x - 0.05, 0, lantern.z), (lantern.x - 0.05, 0, lantern.z + 0.22), (lantern.x - 0.05, 0, lantern.z + 0.26), (lantern.x - 0.05, 0, lantern.z + 0.5), (lantern.x - 0.05, 0, lantern.z + 0.62)], [0.03, 0.03, 0.09, 0.1, 0.02], 8)
    p.done(mats, ship, {"hull": "side"})
    r.done({"cloth": V.canvas((232, 222, 204), 0.2, 0.7), "spar": Q.wood((64, 48, 40), "m_yard_spar", "z"), "rope": Q.simple((150, 140, 128) if not fire else (96, 88, 84), 0.9, name="m_yard_rope"), "dark": mats["dark"]}, ship, {"cloth": "cloth"})
    # The quays on either side of the slip, and the props along the hull.
    u, s = Vector((math.cos(math.radians(-47)), math.sin(math.radians(-47)), 0)), Vector((math.cos(math.radians(-137)), math.sin(math.radians(-137)), 0))
    c = ship @ Vector((0, 0, 0))
    c.z = 0
    earth = Q.land((30, 21, 17), (78, 58, 44), (96, 76, 58), 1.6, 1.0, name="m_quay_earth", patches=0.35)
    timber, dark = Q.wood((112, 84, 60), "m_prop", "z", vary=0.35), Q.wood((58, 44, 36), "m_quay_side", "z", (0.3, "x"))
    rnd = random.Random(14)

    def ground(inside, z):
        """A quay's top: the plane z inside a region of the ship's own axes."""
        return M.terrain(-30, 34, 3.0, 42, 0.14, lambda X, Y: np.where(inside(X, Y), z + 0.05 * M.rumple(X, Y, 1.4, 3), -1.2), earth)
    along = lambda X, Y: (X - c.x) * u.x + (Y - c.y) * u.y  # noqa: E731
    beside = lambda X, Y: (X - c.x) * s.x + (Y - c.y) * s.y  # noqa: E731
    ground(lambda X, Y: (beside(X, Y) > 2.3 + 0.05 * M.rumple(X, Y, 0.8, 5)) & (Y < 26 + 0.05 * X), quay)
    ground(lambda X, Y: (beside(X, Y) < -1.95 + 0.12 * M.rumple(X, Y, 0.7, 6)) & (Y < 37 - 0.12 * X) & (along(X, Y) > -4.4 - 0.4 * beside(X, Y)), quay)
    t = M.Timber()
    for k in range(7):
        q = c + u * (-3.75 + 1.27 * k + 0.02 * k * k) + s * (2.42 + 0.1 * math.sin(k))
        t.pole((q.x, q.y, -0.4), (q.x, q.y, 3.72 - 0.02 * k), 0.095, rnd, 0.02)
        for lift, foot in ((1.5, 1.15), (0.9, 0.75)):
            f = q + s * foot + u * 0.12
            t.pole((f.x, f.y, quay - 0.1 if foot > 0.8 else quay - 0.25), (q.x, q.y, quay + lift - 0.45), 0.06)
        t.pole((q.x, q.y, quay + 1.1), (q.x - s.x * 0.95, q.y - s.y * 0.95, quay + 1.5), 0.06)
    # The post with its shores on the right quay, under the spritsail.
    q = on(765, 548)
    t.pole((q.x, q.y, quay - 0.4), (q.x, q.y, 3.72), 0.085, rnd, 0.02)
    for dx, dy, up in ((-1.0, 0.1, 1.0), (0.7, 0.3, 0.8), (-1.25, 0.6, 1.25)):
        t.pole((q.x + dx, q.y + dy, quay - 0.05), (q.x, q.y, quay + up), 0.06)
    t.stand(timber)
    for k in range(150):
        f = c + u * rnd.uniform(2.6, 9.5) - s * (1.9 + abs(rnd.gauss(0, 0.55)))
        z = rnd.uniform(0.12, 0.36)
        M.box((f.x, f.y, quay + rnd.uniform(-0.2, 0.08)), (z * rnd.uniform(1, 2), z * 1.2, z), Q.simple((84, 70, 60), 0.95, name="m_rubble", bump=0.8), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 3)))
    # What stands on the quays.
    dull, pale = (92, 74, 58), (126, 106, 82)
    for px, py, rr, h in ((160, 497, 0.42, 1.05), (52, 455, 0.42, 1.05), (797, 470, 0.4, 1.05), (862, 466, 0.42, 1.05), (775, 424, 0.38, 1.0)):
        f = on(px, py)
        M.cask((f.x, f.y + rr * big, quay), rr * big, h * big, dull, px * 1.7)
    f = on(155, 497)
    M.cask((f.x - 0.6, f.y + 0.9, quay + (1.05 + 0.34) * big), 0.34 * big, 0.95 * big, dull, 78, (90, 0))
    f = on(772, 424)
    M.cask((f.x - 0.4, f.y + 0.6, quay + 1.3 * big), 0.3 * big, 0.8 * big, dull, 70, (90, 0))
    for px, py, w, h, up, turn, col in ((55, 497, 0.9, 0.72, 0, 3, pale), (18, 470, 0.7, 1.0, 0, -6, dull), (88, 470, 0.7, 0.95, 0, 9, dull), (112, 584, 0.82, 0.62, 0, 4, dull), (8, 580, 0.86, 0.6, 0, -4, dull), (60, 500, 0.7, 0.5, 0, 2, dull),
                                      (890, 545, 0.9, 0.9, 0, 4, pale), (908, 460, 0.8, 0.95, 0, -6, dull), (733, 452, 0.6, 0.95, 0, 10, pale), (950, 520, 0.8, 0.8, 0, 12, dull), (838, 592, 0.8, 0.42, 0, 3, dull), (945, 596, 0.8, 0.5, 0, -6, dull),
                                      (962, 440, 0.8, 0.8, 0, 0, dull)):
        f = on(px, py)
        M.chest_crate((f.x, f.y + w * 0.4 * big, quay + up), (w * big, w * 0.9 * big, h * big), turn, col, None, px)
    return cam, ship, skin, rail, on, quay


def scene_14():
    yard_scene()


def scene_19():
    cam, ship, skin, rail, on, quay = yard_scene(True)
    rnd = random.Random(19)
    for k in range(17):
        x = -3.6 + 0.47 * k
        q = ship @ Vector((x, rnd.uniform(-0.7, 0.3), 2.35 if k > 3 else 3.0))
        flame(q, rnd.uniform(0.36, 0.55), rnd.uniform(1.2, 2.1), 190 + k, (rnd.uniform(-0.1, 0.4), 0), 0.5, 1.3)
        if k % 4 == 1:
            firelight(q + Vector((0, 0, 0.8)), 110, 0.5)
            plume(q + Vector((0.1, 0.4, 0.9)), 0.6, 2.2, 6.5, (rnd.uniform(-2.4, 0.4), 0.8), 190 + k, SMOKE, 0.24, 1.3, 1.15, 0.45)
    for px, py, z, r, h in ((8, 470, 1.1, 0.6, 2.2), (95, 455, 0.9, 0.45, 1.7), (55, 440, 0.8, 0.5, 1.8), (795, 455, 1.2, 0.5, 1.9), (850, 450, 1.2, 0.45, 1.3), (905, 440, 1.1, 0.36, 1.0)):
        q = on(px, py) + Vector((0, 0.8, z))
        flame(q, r, h, px, (0.2, 0), 0.5, 1.4)
        firelight(q + Vector((0, -0.4, 0.6)), 80, 0.4)
        plume(q + Vector((0, 0.3, 0.9)), 0.5, 2.1, 6.5, (rnd.uniform(-1.0, 1.0), 0.5), px, SMOKE, 0.24, 1.3, 1.15, 0.45)


# --- The battle --------------------------------------------------------------------------------------------

def tattered(colour, gone=0.5, seed=1.0):
    """Burnt sailcloth: scorched, and holes in it."""
    m = V.canvas(colour, 0.2, 1.5)
    m.name = "m_tattered_%d" % seed
    n = S.Net.__new__(S.Net)
    n.m, n.t = m, m.node_tree
    pos = n.where()
    v = n.math("ADD", n.math("MULTIPLY", n.noise(pos, 0.55, 3, 0.6), 0.6), n.math("MULTIPLY", n.noise(pos, 2.6, 5, 0.7), 0.4))
    out = m.node_tree.nodes["Material Output"]
    whole = out.inputs["Surface"].links[0].from_socket
    char = n.node("BsdfDiffuse", S.lin(20, 17, 16)).outputs[0]
    edge = n.node("MixShader", n.span(v, gone, gone + 0.07, 1.0, 0.0), whole, char).outputs[0]
    n.t.links.new(n.node("MixShader", n.span(v, gone - 0.005, gone + 0.005, 0.0, 1.0), n.node("BsdfTransparent").outputs[0], edge).outputs[0], out.inputs["Surface"])
    return m


def man_of_war(r, brace):
    """Two square masts of two sails, a mizzen with a topsail over its lateen."""
    for foot, truck, thick, top, tiers in (((1.9, 0, 1.0), (1.7, 0, 9.0), 0.14, 5.0, ((4.85, 1.75, 1.9, 1.95), (7.95, 1.2))), ((-0.75, 0, 1.0), (-0.95, 0, 9.9), 0.16, 5.5, ((5.35, 2.0, 2.0, 2.2), (8.7, 1.35)))):
        r.square_mast(foot, truck, (top, top + 3.2), tiers, brace, 1.25, 1.8, thick, 0.42, basket=True)
    r.square_mast((-3.2, 0, 2.0), (-3.4, 0, 7.6), (5.0,), ((6.5, 0.95, 4.75, 1.05),), brace, 0.8, 3.0, 0.11, 0.4)
    fore, peak = Vector((-2.0, 0.2, 3.2)), Vector((-4.6, 0.3, 5.3))
    r.tube("spar", [fore, peak], [0.05, 0.03], 7)
    r.fore_and_aft((fore, peak), (-2.4, 0.2, 2.9), (-5.0, 0.6, 3.3), (0, 0.4, 0))
    r.tube("spar", [(4.3, 0, 1.9), (6.0, 0, 3.0)], [0.1, 0.05], 8)
    for a, c in (((1.6, 0, 7.9), (5.8, 0, 2.9)), ((1.7, 0, 5.1), (4.9, 0, 2.3)), ((-0.95, 0, 8.7), (1.7, 0, 5.4)), ((-3.3, 0, 6.4), (-0.9, 0, 3.2))):
        r.rope(a, c, 0.014)


def scene_3():
    cam = M.view((0, 0, 3.2), 35, 0.705)
    O.sky(M.SKY, cam, M.SKY_HORIZON, 0.9, -0.04, tone=(0.86, 0.93, 1.0), haze_most=0.6)
    M.sun(160, 40, 4.6)
    rnd = random.Random(3)
    wakes = [M.sail(cam, "brig", 0.176, 0.853, 272, 17, 24, 31, sink=0.05, cloth=tattered((168, 166, 164), 0.42, 1)),
             M.sail(cam, "galleon", 0.433, 0.885, 395, -114, 22, 32, sails=(176, 172, 168), tint=(1.5, 0.9, 0.6), sat=0.55, val=1.0, rig=man_of_war, heel=-3),
             M.sail(cam, "galleon", 0.735, 0.853, 362, 178, -28, 33, sails=(196, 194, 194), tint=(1.5, 0.86, 0.56), sat=0.5, val=0.85, rig=man_of_war, flag=(((1.7, 0, 9.05), 0.95), ((-0.95, 0, 9.95), 0.95)))]
    white = bpy.data.materials["m_flag"].node_tree
    white.links.remove(white.nodes["Principled BSDF"].inputs["Base Color"].links[0])
    white.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
    O.sea(cam, wakes, deep=(8, 34, 88), body=(24, 84, 160))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def hit(px, py):
        """What the camera sees there."""
        ok, at, *_ = bpy.context.scene.ray_cast(dg, cam.location, M.ray(cam, px / W, py / H).normalized())
        return at if ok else M.spot(cam, px / W, 0.86)
    # The broadside: a flash at each port, its smoke rolling off towards us.
    for k in range(8):
        q = hit(543 + 41.5 * k, 455)
        flame(q + Vector((0, 0.05, -0.34)), 0.5, 0.74, 30 + k, (0.0, -0.9), 1.6, 1.7, (1.0, 0.42, 0.12))
        plume(q + Vector((0, -1.0, -0.5)), 0.35, 0.95, 1.7, (-0.3, -1.6), 30 + k, (206, 208, 216), 0.16, 1.0, 1.2, 0.6, 14)
        if k % 2:
            firelight(q + Vector((0, -0.7, 0.1)), 60, 0.3)
    # The burning brig, its smoke going up to the left.
    for px, py, r, h in ((118, 440, 0.7, 3.4), (150, 440, 0.6, 2.6), (205, 440, 0.7, 3.8), (238, 435, 0.6, 3.0), (262, 432, 0.4, 1.6), (90, 445, 0.4, 1.8)):
        q = hit(px, py)
        flame(q + Vector((0, 0.1, 0)), r, h, px, (-0.4, 0), 0.6, 1.2)
    for px, high, lean, r1 in ((138, 17.5, -4.6, 3.2), (222, 17.5, -4.2, 3.0)):
        q = hit(px, 430)
        firelight(q + Vector((0, -0.5, 1.4)), 420, 0.8)
        plume(q + Vector((0, 0.3, 1.0)), 0.8, r1, high, (lean, 0.5), px, (96, 108, 130), 0.55, 1.35, 1.1, 0.25, 30)
    # The one in the middle: fire amidships, its smoke, splinters and spray where the shot goes home.
    for px, py, r, h in ((446, 415, 0.5, 2.6), (458, 420, 0.4, 1.7), (470, 425, 0.35, 1.2)):
        flame(hit(px, py) + Vector((0, -0.2, 0)), r, h, px, (0.1, 0), 0.6, 1.0)
    q = hit(452, 415)
    firelight(q + Vector((0, -0.8, 0.8)), 300, 0.6)
    plume(q + Vector((0.1, 1.2, 1.2)), 0.8, 3.0, 15.5, (-4.8, 1.0), 77, (96, 108, 130), 0.55, 1.3, 1.1, 0.25, 30)
    chips = Q.simple((70, 46, 32), 0.9, name="m_chip")
    c = hit(462, 440)
    for _ in range(260):
        d = Vector((abs(rnd.gauss(0, 1.0)), rnd.gauss(-0.4, 0.5), rnd.gauss(0.5, 1.4)))
        z = rnd.uniform(0.03, 0.12)
        M.box(c + Vector((0.3, 0, 0)) + d, (z * rnd.uniform(1, 5), z, z * 0.6), chips, (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)))
    for px, h, r in ((487, 3.4, 0.5), (508, 2.2, 0.45), (474, 1.6, 0.4)):
        q = M.spot(cam, px / W, 0.862)
        plume(q, r * 0.7, r, h, (0.2, 0), px, (236, 242, 250), 1.2, 1.0, 1.6, 0.7, 22)


# --- The burnt works ----------------------------------------------------------------------------------------

def scene_20():
    cam = M.view((0, 0, 2.6), 35, 0.63)
    M.storm(cam, 0.8, 0.72)
    M.sun(205, 24, 2.2, (214, 206, 214), 6)
    at = lambda px, d, z=0.0: Vector(((px - 480) / 933 * d, d, z))  # noqa: E731
    up = lambda py, d: 2.6 - (py - 363) / 933 * d  # noqa: E731
    on = lambda px, py: M.spot(cam, px / W, py / H, 0.0)  # noqa: E731
    rnd = random.Random(20)
    M.terrain(-46, 60, 4.5, 90, 0.3, lambda X, Y: 0.12 * M.rumple(X, Y, 3.0, 20) + 0.05 * M.rumple(X, Y, 0.7, 21), Q.land((14, 13, 14), (50, 46, 45), (74, 60, 48), 1.4, 1.0, name="m_burnt_ground", patches=0.4))
    grey, black = Q.wood((96, 84, 74), "m_frame", "z", vary=0.45), Q.wood((24, 22, 23), "m_charred", "z", vary=0.5)
    # The long frame, its two rows of posts with the braces crossed between them.
    t = M.Timber()
    a, b = at(322, 24.0), at(886, 42.0)
    for row, off in enumerate((Vector((0, 0, 0)), Vector((-1.6, 2.4, 0)))):
        marks = [0.0]
        count = 10
        feet = [a.lerp(b, k / count) + off for k in range(count + 1)]
        tops = [2.65 + rnd.uniform(-0.1, 0.12) for _ in feet]
        for k, p in enumerate(feet):
            high = tops[k]
            if not row and k in (4, 10):
                high = up(270 if k == 4 else 286, p.y)
                t.pole(p + Vector((0, 0, high - 0.1)), feet[k - 1] + Vector((0.5, 0, 2.7)), 0.12)
            if row and rnd.random() < 0.3:
                high *= rnd.uniform(0.4, 0.9)
            t.pole(p - Vector((0, 0, 0.3)), p + Vector((rnd.uniform(-0.05, 0.05), 0, high)), 0.15, rnd, 0.02)
        for k, (p, q) in enumerate(zip(feet, feet[1:])):
            if row and rnd.random() < 0.35:
                continue
            t.pole(p + Vector((0, 0, tops[k] - 0.15)), q + Vector((0, 0, tops[k + 1] - 0.15)), 0.12)
            for one, two in (((p, q),) if k % 4 == 3 else ((q, p),) if k % 4 == 1 else ((p, q), (q, p))):
                t.pole(one + Vector((0, 0, 0.1)), two + Vector((0, 0, 2.4)), 0.1)
    # What fell across it.
    for px, d, n in ((415, 26, 9), (385, 28, 7), (705, 40, 8), (770, 41, 9), (820, 40, 6)):
        c = at(px, d, 1.9)
        for _ in range(n):
            v = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(0.0, 1.0))).normalized() * rnd.uniform(0.7, 1.9)
            o = c + Vector((rnd.uniform(-0.9, 0.9), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.4, 0.7)))
            t.pole(o - v * 0.5, o + v * 0.5, rnd.uniform(0.05, 0.1))
    # The two tall posts at the left with their stay.
    p = at(72, 19.0)
    t.pole(p - Vector((0, 0, 0.3)), p + Vector((0, 0, up(232, 19.0))), 0.2, rnd, 0.02)
    t.pole(at(22, 19.4), at(66, 19.6, up(240, 19.6)), 0.12)
    t.pole(at(28, 19.4, 2.0), at(60, 19.0, 2.6), 0.08)
    p = at(326, 24.0)
    t.pole(p, p + Vector((0, 0, up(286, 24.0))), 0.2)
    t.stand(grey)
    # The charred wall: boards burnt off uneven, and the orange-lit stump of another behind it.
    line = [(84, 240), (96, 246), (104, 262), (118, 288), (134, 292), (142, 330), (160, 348), (188, 346), (205, 356), (222, 368), (236, 384), (250, 414), (268, 418), (296, 424)]
    px = 84.0
    while px < 298:
        d = 19.2 + (px - 84) / 214 * 3.4
        top = np.interp(px, [q[0] for q in line], [q[1] for q in line]) + rnd.choice((0, 0, 6, -10, 16, 34)) * rnd.uniform(0.3, 1.2)
        w = rnd.uniform(0.12, 0.42)
        o = M.box(at(px, d + rnd.uniform(-0.15, 0.15), up(top, d) / 2), (w * 1.1, 0.07, up(top, d)), black, 0.16 + rnd.uniform(-0.12, 0.12))
        o.rotation_euler.y = rnd.uniform(-0.03, 0.03)
        px += w * 933 / d
    for z in (0.9, 2.2):
        M.bar(at(86, 19.4, z), at(230 if z < 2 else 150, 21.6 if z < 2 else 20.2, z), 0.14, black)
    for k in range(9):
        q = 286 + 5.2 * k
        h = up(rnd.uniform(296, 352), 25.5)
        M.box(at(q, 25.5, h / 2), (0.16, 0.08, h), grey, rnd.uniform(-0.1, 0.1))
    # The lattice tower and the black ruin.
    s = M.Timber()
    d = 40.0
    c, top = at(547, d), up(186, d)
    leg = lambda i, j, k: c + Vector((i * (0.72 - 0.42 * k), j * (0.72 - 0.42 * k), top * k))  # noqa: E731
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.pole(leg(i, j, 0), leg(i, j, 1), 0.085)
    for k in range(9):
        z0, z1 = k / 9, (k + 1) / 9
        for (i, j), (m, n) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            s.pole(leg(i, j, z0), leg(m, n, z1) if k % 2 else leg(m, n, z0), 0.05)
            s.pole(leg(i, j, z0), leg(m, n, z1), 0.05)
    s.pole(c + Vector((-0.3, 0, top)), c + Vector((0.7, 0, top - 0.9)), 0.06)
    s.stand(black)
    d = 35.0
    for k in range(15):
        q = 570 + 4.9 * k
        h = up(np.interp(q, (570, 585, 600, 612, 628, 640), (346, 312, 298, 292, 318, 372)) + rnd.uniform(-7, 7), d)
        M.box(at(q, d + rnd.uniform(-0.6, 0.6), h / 2), (rnd.uniform(0.2, 0.36), 0.4, h), black, rnd.uniform(-0.3, 0.3))
    # Beams on the ground.
    lying = Q.wood((40, 34, 33), "m_lying", "z", vary=0.5)
    for (ax, ay), (bx, by), w in (((-20, 500), (325, 517), 0.17), ((-20, 516), (150, 520), 0.12), ((38, 530), (415, 560), 0.2), ((60, 541), (240, 545), 0.12), ((322, 478), (520, 496), 0.17), ((425, 499), (602, 556), 0.17),
                                 ((640, 436), (822, 481), 0.17), ((676, 431), (880, 464), 0.15), ((740, 431), (936, 448), 0.16), ((505, 455), (640, 470), 0.12), ((120, 480), (330, 487), 0.13), ((560, 500), (760, 515), 0.12),
                                 ((795, 520), (985, 545), 0.18), ((230, 468), (300, 480), 0.12)):
        M.bar(on(ax, ay) + Vector((0, 0, 0.1)), on(bx, by) + Vector((0, 0, 0.1)), w, lying)
    for _ in range(120):
        q = on(rnd.uniform(-20, 980), rnd.uniform(425, 560))
        z = rnd.uniform(0.06, 0.22)
        M.box(q + Vector((0, 0, 0.04)), (z * 2.4, z, z), lying, (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3)))
    # The fires: the high one behind the charred wall, low ones behind the frame.
    for px, h, r in ((206, 7.6, 1.0), (232, 7.4, 1.0), (264, 7.4, 1.05), (298, 8.6, 1.0), (250, 5.0, 1.5), (285, 5.4, 1.4), (225, 5.2, 1.3)):
        flame(at(px, 26.0), r, h, px, (0.25, 0), 0.34, 1.2)
    firelight(at(258, 24.6, 1.6), 2200, 0.8)
    firelight(at(305, 22.6, 0.8), 420, 0.5)
    for px, d, h, r in ((432, 34, 4.6, 0.7), (450, 34, 3.0, 0.8), (688, 45, 3.6, 1.2), (722, 45, 4.4, 1.1), (756, 46, 3.4, 1.2), (668, 44, 2.6, 0.9), (800, 47, 2.6, 1.0)):
        flame(at(px, d), r, h, px, (0.4, 0), 0.4, 1.5)
        firelight(at(px, d - 1.4, 1.0), 700 if px < 600 else 1700, 0.8)
    plume(at(258, 27.0, 3.0), 1.2, 3.6, 12, (3.5, 1), 5, (60, 56, 60), 0.35, 1.2, 1.1, 0.6)
    plume(at(150, 20.6, 0.2), 0.8, 1.4, 4.2, (0.8, -0.4), 6, (30, 28, 30), 0.5, 1.1, 1.2, 0.5)
    plume(at(720, 46.0, 2.0), 2.0, 4.5, 11, (4.0, 1), 7, (70, 62, 62), 0.25, 1.2, 1.1, 0.6)


# --- The ruined fort ----------------------------------------------------------------------------------------

def sooty(colour, name, soot=0.6, scale=1.0):
    """Rendered wall gone grey: patches fallen off it, black runs down from its top."""
    n = S.Net(name, 0.95, 0.08)
    pos = n.where()
    x, y, z = n.node("SeparateXYZ", pos).outputs[:3]
    along = n.math("ADD", x, n.math("MULTIPLY", y, 0.7))
    runs = n.noise(n.node("CombineXYZ", n.math("MULTIPLY", along, 1.1 * scale), n.math("MULTIPLY", z, 0.16 * scale), 0.0).outputs[0], 1.0, 5, 0.62)
    patch, fine = n.noise(pos, 0.7 * scale, 5, 0.62), n.noise(pos, 6.0 * scale, 5, 0.7)
    c = n.times(S.lin(*colour), n.span(fine, 0.3, 0.7, 0.66, 1.2))
    c = n.mix(n.span(patch, 0.5, 0.58, 0.0, 0.55), c, n.times(S.lin(*(int(v * 0.6) for v in colour)), n.span(fine, 0.3, 0.7, 0.6, 1.3)))
    c = n.mix(n.span(runs, 0.44, 0.66, 0.0, soot), c, S.lin(24, 23, 24))
    n.bump(n.math("ADD", patch, n.math("MULTIPLY", fine, 0.6)), 0.8, 0.12 / scale)
    return n.done(c)


def inside(poly, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def masonry(cam, poly, d, stone, rnd, long=0.25, high=0.105, thick=0.7):
    """A wall laid stone by stone in the plane y = d, where poly (the picture's points) says it still stands."""
    zero = cam.location.z
    k = d / 933
    horizon = H * (1 - O.horizon_row(cam))
    pts = [((px - 480) * k, zero - (py - horizon) * k) for px, py in poly]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    z, z1 = min(p[1] for p in pts), max(p[1] for p in pts)
    row = 0
    parts = []
    while z < z1:
        h = high * rnd.uniform(0.75, 1.3)
        x = x0 - rnd.uniform(0, long)
        while x < x1:
            w = long * rnd.uniform(0.55, 1.5)
            if inside(pts, x + w / 2, z + h / 2):
                o = M.box((x + w / 2, d + thick / 2 + rnd.uniform(-0.07, 0.07), z + h / 2), (w - 0.012, thick, h - 0.01), stone, (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.07, 0.07)))
                M.soft(o, 0.018)
                parts.append(o)
            x += w
        z += h
        row += 1
    M.put([(x, d + 0.12, z) for x, z in pts], [tuple(range(len(pts)))], Q.simple((14, 13, 13), 1.0, name="m_joint"), "joint")
    return parts


def scene_21():
    cam = M.view((0, 0, 2.2), 35, 0.46)
    M.storm(cam)
    M.sun(-140, 34, 2.6, (246, 234, 220), 5)
    horizon = 0.46 * H
    at = lambda px, d, z=0.0: Vector(((px - 480) / 933 * d, d, z))  # noqa: E731
    up = lambda py, d: 2.2 - (py - horizon) / 933 * d  # noqa: E731
    rnd = random.Random(21)
    M.terrain(-34, 40, 5.5, 70, 0.2, lambda X, Y: 0.14 * M.rumple(X, Y, 3.0, 22) + 0.07 * M.rumple(X, Y, 0.6, 23) + 0.5 * np.clip((9 - Y) / 3, 0, 1), Q.land((22, 23, 19), (70, 68, 58), (104, 88, 62), 1.3, 1.0, name="m_yard_21", patches=0.5))
    pale, grey = sooty((196, 194, 190), "m_pale_21", 0.75), sooty((84, 80, 78), "m_grey_21", 0.9)
    # The far wall with its arches of soot, the round tower, the gallery's timbers on top.
    M.straight_wall(tuple(at(60, 25.5)[:2]), tuple(at(445, 35)[:2]), -0.3, [(0, 6.5), (0.3, 6.4), (0.31, 5.6), (0.42, 5.7), (0.43, 6.4), (1, 6.4)], pale, 1.4)
    M.straight_wall(tuple(at(500, 35.5)[:2]), tuple(at(660, 54)[:2]), -0.3, [(0, 6.2), (0.5, 6.1), (0.6, 5.0), (1, 5.4)], pale, 1.4)
    M.round_tower(at(480, 34.5, -0.3), 1.45, up(118, 34.5) + 0.3, pale, 9)
    hole = Q.simple((13, 12, 13), 1.0, name="m_hole_21")
    wood, burnt = Q.wood((92, 62, 46), "m_beam_21", "z", vary=0.45), Q.wood((46, 38, 34), "m_burnt_21", "z", vary=0.5)
    a, b = at(60, 25.5), at(445, 35)
    way = (b - a).normalized()
    for k in range(9):
        q = a.lerp(b, 0.45 + 0.062 * k)
        # A niche under the gallery, a corbel on either side of it.
        o = M.box(q + Vector((way.y, -way.x, 0)) * 0.62 + Vector((0, 0, 4.5)), (0.4, 0.3, 1.0), hole, math.atan2(way.y, way.x))
        M.box(q + way * 0.52 + Vector((way.y, -way.x, 0)) * 0.95 + Vector((0, 0, 5.2)), (0.24, 0.6, 0.42), pale, math.atan2(way.y, way.x))
    t = M.Timber()
    a, b = at(80, 25.0, 6.5), at(440, 34.0, 6.5)
    for k in range(27):
        q = a.lerp(b, k / 26)
        if rnd.random() < 0.85:
            t.pole(q, q + Vector((rnd.uniform(-0.1, 0.1), 0, rnd.uniform(0.7, 1.15))), 0.05)
        if k < 26 and k not in (9, 10, 17):
            t.pole(q + Vector((0, 0, 0.95)), a.lerp(b, (k + 1) / 26) + Vector((0, 0, 0.95)), 0.045)
            t.pole(q + Vector((0, -0.3, 0.05)), a.lerp(b, (k + 1) / 26) + Vector((0, -0.3, 0.05)), 0.07)
    a, b = at(515, 35.5, 6.2), at(626, 47.0, 6.2)
    for k in range(9):
        q = a.lerp(b, k / 8)
        t.pole(q, q + Vector((0, 0, rnd.uniform(0.6, 1.1))), 0.055)
        if k < 8:
            t.pole(q + Vector((0, 0, 0.9)), a.lerp(b, (k + 1) / 8) + Vector((0, 0, 0.9 + rnd.uniform(-0.1, 0.1))), 0.05)
    for (ax, ay), (bx, by), d, r in (((250, 208), (412, 148), 27, 0.07), ((222, 150), (246, 215), 26, 0.1), ((268, 246), (356, 188), 26, 0.09), ((258, 230), (330, 236), 26, 0.08), ((300, 250), (322, 192), 27, 0.07), ((612, 245), (638, 186), 25, 0.07), ((575, 250), (612, 200), 24, 0.07),
                                     ((588, 238), (640, 252), 25, 0.06), ((622, 372), (628, 244), 24, 0.07), ((656, 372), (650, 240), 24.5, 0.07), ((676, 340), (668, 250), 24.6, 0.05), ((602, 262), (690, 248), 24.4, 0.07), ((640, 300), (690, 262), 24.2, 0.05),
                                     ((372, 330), (402, 408), 14, 0.05), ((440, 338), (460, 412), 14, 0.05), ((300, 322), (420, 316), 24, 0.05)):
        t.pole(at(ax, d, up(ay, d)), at(bx, d, up(by, d)), r)
    for _ in range(46):
        q = at(rnd.uniform(372, 508), rnd.uniform(16.5, 20), 0.1)
        v = Vector((math.cos(rnd.uniform(0, 3.1)), rnd.uniform(-1, 1), rnd.uniform(-0.05, 0.12))) * rnd.uniform(0.4, 1.0)
        t.pole(q - v, q + v, 0.035)
    t.stand(wood)
    # The burnt house in the court, its roof fallen in; the fire at its corner.
    d = 23.0
    M.straight_wall(tuple(at(492, d)[:2]), tuple(at(640, d)[:2]), -0.2, [(0, up(262, d)), (0.12, up(250, d)), (0.2, up(270, d)), (0.32, up(262, d)), (0.42, up(282, d)), (0.55, up(268, d)), (0.66, up(252, d)), (0.74, up(272, d)), (0.9, up(262, d)), (1, up(284, d))], grey, 0.6)
    M.straight_wall(tuple(at(640, d)[:2]), tuple(at(650, d + 4)[:2]), -0.2, [(0, up(280, d)), (1, up(290, d))], grey, 0.6)
    M.box(at(560, d - 0.32, up(338, d)), (1.15, 0.1, 1.5), hole)
    for (ax, ay), (bx, by), w in (((502, 184), (590, 262), 0.5), ((544, 190), (600, 256), 0.42), ((520, 262), (566, 206), 0.2)):
        M.bar(at(ax, d - 0.4, up(ay, d - 0.4)), at(bx, d - 0.4, up(by, d - 0.4)), w, burnt)
    flame(at(680, 22.0, 0.0), 0.42, 2.5, 5, (0.1, 0), 0.4, 1.1)
    flame(at(664, 22.2, 0.0), 0.3, 1.2, 6, (0.1, 0), 0.4, 1.3)
    firelight(at(682, 21.3, 0.8), 150, 0.4)
    plume(at(684, 22.4, 1.6), 0.5, 1.8, 7, (1.4, 0.5), 8, (70, 68, 72), 0.35, 1.2, 1.1, 0.6)
    plume(at(372, 27.0, 1.0), 1.2, 2.6, 7, (0.6, 0.5), 9, (180, 180, 186), 0.12, 1.2, 1.1, 0.6)
    # The pike with its scrap of a flag, dark roofs and the house at the right.
    M.bar(at(748, 20.0, 0.0), at(748, 20.0, up(158, 20.0)), 0.06, burnt)
    M.put([at(745, 20.0, up(166, 20.0)), at(757, 20.0, up(182, 20.0)), at(753, 20.0, up(204, 20.0)), at(743, 20.0, up(206, 20.0))], [(0, 1, 2, 3)], Q.simple((120, 58, 40), 0.9, name="m_rag"), "rag")
    slate = Q.simple((26, 26, 31), 0.9, name="m_slate", vary=0.4, scale=3)

    def shape(points, d, material, thick=4.0):
        f = [at(px, d, up(py, d)) for px, py in points]
        n = len(f)
        return M.put(f + [p + Vector((0, thick, 0)) for p in f], [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], material, "shape")
    shape([(700, 380), (700, 262), (742, 232), (800, 212), (818, 188), (842, 196), (842, 380)], 30, slate)
    shape([(842, 420), (842, 148), (965, 92), (1010, 80), (1010, 420)], 13, slate)
    # The pale stump of a turret that stands by the breach.
    o = M.round_tower(at(98, 13.5, up(158, 13.5)), 0.42, (158 - 42) / 933 * 13.5, sooty((214, 212, 206), "m_turret", 0.4, 2.0), 7)
    o.rotation_euler = (0, 0, 0)
    # The wall in front, laid stone by stone, with the hole one looks through.
    rough = Q.simple((92, 89, 86), 0.95, 0.1, "m_rough_stone", 0.6, 7.0, 1.6)
    left = [(-40, 640), (-40, 60), (20, 96), (60, 150), (96, 158), (130, 176), (176, 190), (188, 232), (246, 246), (262, 250), (300, 262), (296, 286), (318, 322), (330, 356), (322, 392), (280, 404), (250, 420), (212, 446), (196, 500), (170, 640)]
    right = [(560, 640), (596, 560), (610, 505), (656, 476), (682, 432), (704, 402), (716, 352), (730, 318), (744, 300), (766, 286), (806, 288), (842, 302), (880, 330), (930, 334), (1000, 350), (1000, 640)]
    masonry(cam, left, 5.4, rough, rnd)
    masonry(cam, right, 5.0, rough, rnd)
    masonry(cam, [(180, 640), (200, 560), (330, 548), (520, 556), (600, 540), (620, 640)], 4.9, rough, rnd)
    light = Q.simple((168, 168, 166), 0.9, 0.1, "m_light_stone", 0.3, 5.0, 0.8)
    for px, py, d, size, m in ((190, 188, 5.2, (0.28, 0.22, 0.17), light), (172, 512, 4.7, (0.24, 0.2, 0.17), light), (400, 404, 4.95, (0.3, 0.24, 0.17), light), (308, 486, 4.7, (0.28, 0.22, 0.2), rough), (676, 440, 4.7, (0.34, 0.24, 0.2), rough),
                               (752, 290, 4.9, (0.36, 0.26, 0.16), rough), (872, 290, 4.9, (0.32, 0.24, 0.2), rough), (344, 328, 5.4, (0.12, 0.1, 0.09), light), (640, 462, 4.7, (0.2, 0.2, 0.16), rough), (446, 540, 4.7, (0.16, 0.12, 0.1), light), (322, 560, 4.6, (0.2, 0.16, 0.14), rough)):
        M.soft(M.box(at(px, d, up(py, d)), size, m, (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6))), 0.015)
    beam = Q.wood((116, 70, 34), "m_beam_near", "z", vary=0.6, wear=0.8)
    for (ax, ay), (bx, by), d, w, m in (((44, -30), (78, 156), 5.0, 0.24, beam), ((62, 352), (78, 640), 4.5, 0.4, beam), ((112, 388), (216, 432), 4.5, 0.17, beam), ((226, 212), (172, 342), 4.9, 0.3, burnt), ((252, 186), (216, 236), 5.0, 0.14, beam),
                                        ((284, 280), (322, 322), 5.0, 0.1, beam), ((505, 546), (652, 478), 4.6, 0.15, burnt), ((640, 560), (900, 500), 4.4, 0.12, burnt), ((694, 420), (736, 306), 4.7, 0.13, burnt)):
        M.bar(at(ax, d, up(ay, d)), at(bx, d, up(by, d)), w, m)
    # The snapped beam of pale stone.
    for (ax, ay), (bx, by), d in (((794, 316), (922, 505), 4.34), ((924, 438), (842, 640), 4.28)):
        M.bar(at(ax, d, up(ay, d)), at(bx, d, up(by, d)), 0.23, light)
    # Two spills of pale rubble under the hole.
    grit = Q.simple((150, 146, 138), 0.95, 0.1, "m_grit", 0.5, 9.0, 0.9)
    pebble = M.soft(M.box((0, 0, -9), (0.06, 0.05, 0.04), grit), 0.01)
    for px, py, wide in ((228, 404, 0.36), (404, 412, 0.5)):
        d = 5.0
        top, foot = at(px, d, up(py, d)), up(620, 4.4)
        n, m = 40, 24
        verts = []
        for j in range(m + 1):
            for i in range(n):
                a, k = math.tau * i / n, j / m
                q = wide * k ** 0.85 * (1 + 0.14 * math.sin(3 * a + px) + rnd.uniform(-0.07, 0.07))
                verts.append(top + Vector((q * math.cos(a) + 0.12 * k * (1 if px > 300 else -0.6), q * math.sin(a) * 1.2, (foot - top.z) * k + rnd.uniform(-0.015, 0.015))))
        M.put(verts, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)], grit, "heap", True)
        for q in verts:
            for _ in range(5):
                M.again(pebble, q + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.01, 0.015))), rnd.uniform(0, 3), rnd.uniform(0.2, 0.8))


SCENES = {3: scene_3, 14: scene_14, 19: scene_19, 20: scene_20, 21: scene_21}
