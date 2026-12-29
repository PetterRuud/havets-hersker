"""Open water and the day's sky for the rendered pictures (tools/comfyui/missions_ny/missions_scenes.py):
a wind sea made from a wave spectrum, laid out in the camera's own perspective, with white water where the
ships are; and the sky of tools/comfyui/missions_ny/sky.py, a picture of volumetric cumulus, behind it. Imported
inside Blender. The camera stands at (x, y, z) looking more or less along +y.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town_surfaces as S  # noqa: E402


# --- The sky -------------------------------------------------------------------------------------------

def horizon_row(cam, aspect=0.6):
    """Where the horizon lies in the picture, 0 at its foot and 1 at its top (no roll)."""
    pitch = cam.rotation_euler.x - math.pi / 2
    half = cam.data.sensor_width * aspect / 2 / cam.data.lens
    return 0.5 - math.tan(pitch) / half / 2 + cam.data.shift_y * -1 / aspect


def sky(picture, cam, horizon=0.0, scale=1.0, shift=0.0, tone=(1.0, 1.0, 1.0), haze=(178, 204, 240), haze_height=0.10, haze_most=0.85,
        light=1.0, low=(150, 196, 232), high=(34, 92, 172), dark=1.0, aspect=0.6):
    """picture behind everything, its horizon (at `horizon` of its height) on the camera's; scale is how much
    of its width the view takes, shift moves the view along it. What the water mirrors and the shadows get is
    a plain ramp from low to high."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    sc.world = w
    n = S.Net.__new__(S.Net)
    n.m, n.t = w, w.node_tree
    img = bpy.data.images.load(picture)
    iw, ih = img.size
    co = n.node("TexCoord")
    x, y = n.node("SeparateXYZ", co.outputs["Window"]).outputs[:2]
    row = horizon_row(cam, aspect)
    up = n.math("SUBTRACT", y, row)
    u = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", x, 0.5), scale), 0.5 + shift)
    v = n.math("ADD", n.math("MULTIPLY", up, scale * aspect * iw / ih), horizon)
    t = n.node("TexImage", n.node("CombineXYZ", u, v, 0.0).outputs[0])
    t.image, t.extension, t.interpolation = img, "EXTEND", "Cubic"
    c = n.node("VectorMath", t.outputs[0], tone, operation="MULTIPLY").outputs[0]
    c = n.times(c, dark)
    mist = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("MAXIMUM", up, 0.0), -1.0 / haze_height)), haze_most)
    seen = n.node("Background", n.mix(mist, c, S.lin(*haze)), 1.0)
    z = n.node("SeparateXYZ", co.outputs["Generated"]).outputs[2]
    ramp = n.mix(n.span(z, 0.0, 0.6, 0.0, 1.0), S.lin(*low), S.lin(*high))
    mirrored = n.node("Background", ramp, light)
    mix = n.node("MixShader", n.node("LightPath").outputs["Is Camera Ray"], mirrored.outputs[0], seen.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["World Output"].inputs["Surface"])


# --- The sea -------------------------------------------------------------------------------------------

def waves(size, n, wind, wind_way, height, seed, shortest=0.0):
    """One tile of a wind sea, size units a side, the waves' longest about wind units: its spectrum's
    Fourier picture, from which any smoothing can be made."""
    rng = np.random.default_rng(seed)
    k = 2 * np.pi * np.fft.fftfreq(n, size / n)
    kx, ky = np.meshgrid(k, k)
    kk = np.hypot(kx, ky)
    kk[0, 0] = 1
    way = np.radians(wind_way)
    along = (kx * np.cos(way) + ky * np.sin(way)) / kk
    k0 = 2 * np.pi / wind
    p = np.exp(-1.25 * (k0 / kk) ** 2) / kk ** 3.6 * (0.25 + along ** 2) * np.exp(-(kk * shortest) ** 2)
    p[0, 0] = 0
    f = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) * np.sqrt(p)
    f *= height / np.fft.ifft2(f).real.std()
    return f, kx, ky, kk


class Tile:
    def __init__(self, size, wind, way, height, seed, n=512, chop=0.9):
        self.size, self.n = size, n
        f, kx, ky, kk = waves(size, n, wind, way, height, seed)
        texel = size / n
        self.levels = []
        for s in (0, 1, 2, 4, 8, 16, 32, 64):
            g = f * np.exp(-(kk * texel * s) ** 2 / 2)
            self.levels.append(np.stack([np.fft.ifft2(g).real, chop * np.fft.ifft2(1j * kx / kk * g).real, chop * np.fft.ifft2(1j * ky / kk * g).real], -1).astype(np.float32))

    def at(self, x, y, step):
        """Height and sideways pull at the points, smoothed for a grid whose rows lie step apart (one number
        a row)."""
        u, v = (x / self.size % 1) * self.n, (y / self.size % 1) * self.n
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = (u - i)[..., None], (v - j)[..., None]
        i0, j0, i1, j1 = i % self.n, j % self.n, (i + 1) % self.n, (j + 1) % self.n
        level = np.clip(np.log2(np.maximum(step / (self.size / self.n), 1e-3) * 0.5) + 1, 0, len(self.levels) - 1.001)
        out = np.zeros((*x.shape, 3), np.float32)
        for q in range(len(self.levels)):
            w = np.clip(1 - np.abs(level - q), 0, 1)
            rows = np.nonzero(w > 0)[0]
            if len(rows) == 0:
                continue
            t = self.levels[q]
            r = (t[j0[rows], i0[rows]] * (1 - a[rows]) + t[j0[rows], i1[rows]] * a[rows]) * (1 - b[rows]) + \
                (t[j1[rows], i0[rows]] * (1 - a[rows]) + t[j1[rows], i1[rows]] * a[rows]) * b[rows]
            out[rows] += r * w[rows][:, None, None]
        return out


def wake(at, yaw, length=9.0, beam=2.4, churn=1.0, trail=1.0):
    """White water round a ship: along her sides, off her bow and in the track behind her, as a function
    of the sea's points."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def f(x, y):
        dx, dy = x - at[0], y - at[1]
        u, v = (dx * c + dy * s) / length, np.abs(-dx * s + dy * c) / beam
        half = 0.5 * np.clip(1 - np.clip((u - 0.1) / 0.4, 0, None) ** 2.2, 0, 1) * np.clip(1 - 0.35 * np.clip((-0.15 - u) / 0.35, 0, None) ** 2, 0, 1)
        beside = np.exp(-np.clip(v - half, 0, None) / 0.16) * (np.abs(u) < 0.52)
        # The bow wave thrown out and falling back along the side.
        curl = 0.52 + 0.5 * np.clip(0.42 - u, 0, None) ** 0.8
        bow = np.exp(-((v - curl) / 0.16) ** 2) * np.clip((u + 0.35) / 0.5, 0, 1) * (u < 0.5) * 0.9
        behind = np.clip((-0.42 - u) / 0.08, 0, 1) * np.exp(-(-0.42 - u).clip(0) / (0.55 * trail)) * np.exp(-(v / (0.42 + 0.5 * (-0.4 - u).clip(0))) ** 4)
        return churn * np.maximum(np.maximum(beside * 1.0, bow), behind * 0.9)
    return f


def sea(cam, wakes=(), deep=(8, 40, 96), body=(28, 98, 172), haze=(150, 190, 232), tiles=None, foot=70.0, wide=1.15, rows=900, cols=1500,
        haze_from=22.0, haze_reach=150.0, haze_most=0.8, caps=0.0, rough=0.14, ripple=0.8, crest=(150, 190, 235), foam_grain=1.0, swell=1.0, shoal=None):
    """The water from under the camera to the horizon. Its rows lie evenly in the picture, foot degrees down
    to none; wide is how much more than the picture's width it takes. shoal, a function of the sea's points from 0
    to 1 and a colour, is where the bottom shows through."""
    sc = bpy.context.scene
    cx, cy, cz = cam.location
    tiles = tiles or [Tile(46.0 * swell, 3.2 * swell, 80, 0.075 * swell, 1), Tile(19.3 * swell, 1.1 * swell, 100, 0.036 * swell, 2)]
    down = np.radians(np.concatenate([np.linspace(foot, 1.2, rows - 160), np.geomspace(1.2, 0.02, 161)[1:]]))
    dist = cz / np.tan(down)
    step = np.abs(np.gradient(dist))
    half = cam.data.sensor_width / 2 / cam.data.lens * wide
    across = np.linspace(-half, half, cols)
    lead = -cam.rotation_euler.z
    fx, fy = math.sin(lead), math.cos(lead)
    near = np.maximum(dist, 3.0)
    x = cx + dist[:, None] * fx + near[:, None] * across[None] * fy
    y = cy + dist[:, None] * fy - near[:, None] * across[None] * fx
    d = sum(t.at(x, y, step) for t in tiles)
    foam = np.zeros(x.shape, np.float32)
    for w in wakes:
        foam = np.maximum(foam, w(x, y))
    if caps:
        fine = tiles[0].at(x, y, step)[..., 0]
        foam = np.maximum(foam, caps * np.clip((fine / 0.07 - 1.9) / 0.8, 0, 1))
    z = d[..., 0] + 0.02 * np.clip(foam, 0, 1)
    v = np.stack([x + d[..., 1], y + d[..., 2], z], -1).reshape(-1, 3).astype(np.float32)
    r, c = x.shape
    i = np.arange((r - 1) * c).reshape(r - 1, c)[:, :-1].ravel()
    f = np.stack([i, i + 1, i + c + 1, i + c], -1).astype(np.int32)
    me = bpy.data.meshes.new("sea")
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.attributes.new("foam", "FLOAT", "POINT").data.foreach_set("value", foam.ravel().astype(np.float32))
    me.attributes.new("lift", "FLOAT", "POINT").data.foreach_set("value", (d[..., 0]).ravel().astype(np.float32))
    if shoal:
        me.attributes.new("shoal", "FLOAT", "POINT").data.foreach_set("value", shoal[0](x, y).ravel().astype(np.float32))
    me.shade_smooth()
    o = bpy.data.objects.new("sea", me)
    sc.collection.objects.link(o)
    n = S.Net("m_open_sea", rough, 0.5)
    pos = n.where()
    n.b.inputs["IOR"].default_value = 1.33
    far = n.node("CameraData").outputs["View Distance"]
    lift = n.node("Attribute", attribute_name="lift").outputs["Fac"]
    white = n.node("Attribute", attribute_name="foam").outputs["Fac"]
    colour = n.mix(n.span(lift, -0.12 * swell, 0.16 * swell, 0.0, 1.0), S.lin(*deep), S.lin(*body))
    # Drifts: the wind's darker and lighter lanes over the water.
    colour = n.times(colour, n.span(n.noise(pos, 0.12, 4, 0.6, (0.35, 1.0, 1.0)), 0.32, 0.68, 0.62, 1.4))
    if shoal:
        colour = n.mix(n.node("Attribute", attribute_name="shoal").outputs["Fac"], colour, n.times(S.lin(*shoal[1]), n.span(n.noise(pos, 0.35, 5, 0.65), 0.32, 0.68, 0.7, 1.25)))
    # Streaks as fine far off as near: laid out by the way one looks and by the distance's logarithm.
    px, py, _ = n.node("SeparateXYZ", n.node("VectorMath", pos, tuple(cam.location), operation="SUBTRACT").outputs[0]).outputs[:3]
    seen = n.node("CombineXYZ", n.math("DIVIDE", px, far), n.math("LOGARITHM", far, math.e), 0.0).outputs[0]
    streak = n.noise(seen, 1.0, 5, 0.66, (9.0, 26.0, 1.0))
    colour = n.times(colour, n.span(streak, 0.34, 0.66, 0.5, 1.5))
    colour = n.mix(n.span(streak, 0.56, 0.72, 0.0, 0.42), colour, S.lin(*crest))
    # The light in the crests.
    colour = n.mix(n.math("MULTIPLY", n.span(lift, 0.08 * swell, 0.24 * swell, 0.0, 0.6), n.span(n.noise(pos, 1.3, 4, 0.7), 0.4, 0.65, 0.0, 1.0)), colour, S.lin(*crest))
    lace = n.noise(pos, 5.0 * foam_grain, 6, 0.8)
    spots = n.noise(pos, 26.0 * foam_grain, 3, 0.7)
    cover = n.span(n.math("ADD", n.math("MULTIPLY", white, 0.5), n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", lace, 0.5), 1.5), n.math("MULTIPLY", n.math("SUBTRACT", spots, 0.5), 1.1))), 0.32, 0.5, 0.0, 1.0)
    cover = n.math("MULTIPLY", cover, n.span(white, 0.02, 0.15, 0.0, 1.0))
    colour = n.mix(cover, colour, S.lin(226, 236, 246))
    n.put(n.b.inputs["Roughness"], n.math("MAXIMUM", n.span(far, 5.0 * cz, 90.0 * cz, rough, 0.36), n.math("MULTIPLY", cover, 0.9)))
    small = n.math("ADD", n.noise(pos, 2.6 / swell, 6, 0.72, (0.5, 1.3, 1.0)), n.math("MULTIPLY", n.noise(pos, 9.0 / swell, 3, 0.6), 0.35))
    bump = n.t.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.2 * swell
    n.put(bump.inputs["Strength"], n.math("MULTIPLY", n.span(far, 6.0 * cz, 80.0 * cz, 1.0, 0.45), ripple))
    n.put(bump.inputs["Height"], small)
    n.t.links.new(bump.outputs[0], n.b.inputs["Normal"])
    n.done(colour)
    veil = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", far, haze_from * cz), 0.0), -1.0 / (haze_reach * cz)))), haze_most)
    air = n.node("Emission", S.lin(*haze), 1.0)
    mix = n.node("MixShader", veil, n.b.outputs[0], air.outputs[0])
    n.t.links.new(mix.outputs[0], n.t.nodes["Material Output"].inputs["Surface"])
    me.materials.append(n.m)
    return o
