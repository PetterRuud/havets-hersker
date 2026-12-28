"""People built in Blender code for the mission pictures (missions_render.py): the captain, the lady,
the men on the quay, the soldiers and the mutineers' silhouettes. No Tripo credits for figures, so
each is put together from faceted pieces in the overhaul's flat-shaded look: tapered limbs, a coat
or a gown swept round the body, a head with a nose and eyes, a hat. A pose is the hands' and elbows'
places; the rest follows.

A figure stands on z = 0 facing -y (towards a camera at -y looking along +y), x to the viewer's
right, and is built for a height of 1.8 units, scaled to its own. person() returns its objects.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import build as B


def col(hexcol, rough=0.6, emit=0.0, metal=0.0):
    return B.mat("p_%s_%d_%d_%d" % (hexcol, int(rough * 100), int(emit * 100), int(metal * 100)), hexcol, rough=rough,
                 emit=emit, metal=metal)


def shell(profile, material, segs=10, start=0.0, sweep=360.0, flat=0.62, wobble=None, name="shell"):
    """A surface swept round z from (radius, z) pairs, open at its ends (a coat's skirt, a sleeve,
    a gown); flat squeezes it front to back; wobble(angle, k) adds to the radius (folds)."""
    bm = bmesh.new()
    full = sweep >= 360
    n = segs if full else segs + 1
    rings = []
    for k, (r, z) in enumerate(profile):
        ring = []
        for i in range(n):
            a = math.radians(start + sweep * i / segs)
            rr = r + (wobble(a, k) if wobble else 0.0)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a) * flat, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            j = (i + 1) % n if full else i + 1
            bm.faces.new([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return B.from_bmesh(bm, name, material)


def solid(profile, material, segs=10, flat=0.62, name="solid"):
    """A closed body of revolution, squeezed front to back (a torso, a head)."""
    o = B.lathe(profile, material=material, segs=segs, name=name)
    o.data.transform(Matrix.Diagonal((1, flat, 1, 1)))
    return o


def limb(a, b, r0, r1, material, segs=6, name="limb"):
    """A tapered faceted limb from a (radius r0) to b (radius r1)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = B.cyl(r0, d.length, material=material, segs=segs, r2=r1, name=name)
    o.data.transform(Matrix.Translation((0, 0, d.length / 2)))
    q = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    o.data.transform(Matrix.Translation(a) @ q)
    return o


def joint(at, r, material, name="joint"):
    return B.ico(r, at=at, material=material, subdiv=1, name=name)


def hat_wide(material, r=0.3, crown=0.13, tall=0.13, up=0.0, segs=14, band=None):
    """A wide-brimmed felt hat (the cavalier's): the brim's edge lifted by up at the left (x < 0),
    a low round crown."""
    out = []
    bm = bmesh.new()
    ring_in, ring_out = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        lift = up * max(0.0, -math.cos(a)) ** 1.5 + 0.02 * math.sin(3 * a)
        ring_in.append(bm.verts.new((crown * math.cos(a), crown * math.sin(a), 0.0)))
        ring_out.append(bm.verts.new((r * math.cos(a), r * math.sin(a), -0.02 + lift)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([ring_in[i], ring_out[i], ring_out[j], ring_in[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out.append(B.from_bmesh(bm, "brim", material))
    out.append(B.lathe([(crown, 0.0), (crown * 0.98, tall * 0.7), (crown * 0.8, tall), (0.0, tall * 1.04)], material=material,
                       segs=segs, name="crown"))
    if band:
        out.append(B.lathe([(crown * 1.01, 0.0), (crown * 1.0, 0.03), (0.0, 0.03)], material=band, segs=segs, name="band"))
    return out


def hat_tricorn(material, r=0.2, crown=0.11, tall=0.1, segs=18):
    bm = bmesh.new()
    ring_in, ring_out = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs + math.pi / 2
        lift = 0.1 * max(0.0, math.cos(3 * (a - math.pi / 2) + math.pi)) ** 0.7
        ring_in.append(bm.verts.new((crown * math.cos(a), crown * math.sin(a), 0.0)))
        ring_out.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0.02 + lift)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([ring_in[i], ring_out[i], ring_out[j], ring_in[j]])
    brim = B.from_bmesh(bm, "tricorn", material)
    top = B.lathe([(crown, 0.0), (crown * 0.95, tall * 0.8), (0.0, tall)], material=material, segs=segs, name="crown")
    return [brim, top]


def cap(material, r=0.12):
    """A sailor's round cap."""
    return [B.lathe([(r * 0.95, 0.0), (r * 1.15, 0.05), (r * 1.1, 0.08), (0.0, 0.09)], material=material, segs=10, name="cap")]


def place_all(objs, m):
    for o in objs:
        o.data.transform(m)
    return objs


HEAD_Z = 1.66


def head(skin, hair=None, hair_style="short", beard=None, eyes="2a1e18", lips="a04838", brows=None, face_turn=0.0, detail=2,
         nose=1.0):
    """A head centred on (0, 0, HEAD_Z), the face to -y: a faceted egg, a nose, eyes, brows and a
    mouth; hair short, long, tied up (a bun) or none; a beard or moustache."""
    out = []
    h = B.ico(0.112, material=skin, subdiv=detail, name="head")
    h.data.transform(Matrix.Translation((0, 0, HEAD_Z)) @ Matrix.Diagonal((0.86, 0.94, 1.08, 1)))
    out.append(h)
    # The jaw and chin, a little forward and down.
    jaw = B.ico(0.075, material=skin, subdiv=1, name="jaw")
    jaw.data.transform(Matrix.Translation((0, -0.03, HEAD_Z - 0.06)) @ Matrix.Diagonal((1.0, 0.95, 0.8, 1)))
    out.append(jaw)
    nz = B.cyl(0.022 * nose, 0.06 * nose, material=skin, segs=4, r2=0.006, name="nose")
    nz.data.transform(Matrix.Translation((0, -0.106 - 0.006 * nose, HEAD_Z - 0.01)) @ Matrix.Rotation(math.radians(-70), 4, "X"))
    out.append(nz)
    for s in (-1, 1):
        e = B.ico(0.013, at=(s * 0.036, -0.093, HEAD_Z + 0.018), material=col(eyes, 0.3), subdiv=1, name="eye")
        out.append(e)
        if brows:
            out.append(B.box((0.04, 0.012, 0.01), at=(s * 0.037, -0.096, HEAD_Z + 0.042), material=col(brows, 0.8),
                             rot=(0, -s * 10, 0), name="brow"))
    out.append(B.box((0.036, 0.012, 0.009), at=(0, -0.1, HEAD_Z - 0.052), material=col(lips, 0.5), name="mouth"))
    for s in (-1, 1):
        ear = B.ico(0.02, at=(s * 0.096, 0.0, HEAD_Z), material=skin, subdiv=1, name="ear")
        ear.data.transform(Matrix.Translation((s * 0.096, 0, HEAD_Z)) @ Matrix.Diagonal((0.5, 1.0, 1.4, 1)) @
                           Matrix.Translation((-s * 0.096, 0, -HEAD_Z)))
        out.append(ear)
    if hair is not None:
        hm = col(hair, 0.75)
        if hair_style in ("short", "long", "bun"):
            cap_ = B.ico(0.118, material=hm, subdiv=detail, name="hair")
            cap_.data.transform(Matrix.Translation((0, 0.012, HEAD_Z + 0.022)) @ Matrix.Diagonal((0.9, 0.96, 1.0, 1)))
            # Cut the face out: drop the vertices in front and below the brow behind the face.
            bm = bmesh.new()
            bm.from_mesh(cap_.data)
            gone = [v for v in bm.verts if (v.co.y < -0.04 and v.co.z < HEAD_Z + 0.06) or v.co.z < HEAD_Z - 0.05]
            bmesh.ops.delete(bm, geom=gone, context="VERTS")
            bm.to_mesh(cap_.data)
            bm.free()
            out.append(cap_)
        if hair_style == "long":
            back = B.ico(0.1, material=hm, subdiv=1, name="hair_back")
            back.data.transform(Matrix.Translation((0, 0.05, HEAD_Z - 0.1)) @ Matrix.Diagonal((1.1, 0.6, 1.3, 1)))
            out.append(back)
        if hair_style == "bun":
            out.append(B.ico(0.07, at=(0, 0.035, HEAD_Z + 0.12), material=hm, subdiv=1, name="bun"))
            for s in (-1, 1):
                curl = B.ico(0.038, at=(s * 0.095, -0.01, HEAD_Z - 0.02), material=hm, subdiv=1, name="curl")
                out.append(curl)
    if beard == "moustache" or beard == "full":
        bm_ = col(hair or "3a2a1e", 0.8)
        for s in (-1, 1):
            out.append(B.box((0.045, 0.014, 0.014), at=(s * 0.022, -0.103, HEAD_Z - 0.036), material=bm_, rot=(0, s * 14, 0),
                             name="moustache"))
        if beard == "full":
            b = B.ico(0.06, material=bm_, subdiv=1, name="beard")
            b.data.transform(Matrix.Translation((0, -0.06, HEAD_Z - 0.095)) @ Matrix.Diagonal((1.0, 0.7, 1.1, 1)))
            out.append(b)
        else:
            out.append(B.cyl(0.016, 0.05, at=(0, -0.088, HEAD_Z - 0.1), material=bm_, segs=4, r2=0.002, rot=(180, 0, 0),
                             name="goatee"))
    if face_turn:
        place_all(out, Matrix.Translation((0, 0, HEAD_Z)) @ Matrix.Rotation(math.radians(face_turn), 4, "Z") @
                  Matrix.Translation((0, 0, -HEAD_Z)))
    return out


# The arms' poses: (elbow, hand) for the viewer's left arm (x < 0); the right arm is mirrored unless
# given its own. Positions on a figure 1.8 tall, facing -y.
POSES = {
    "down": ((-0.26, 0.0, 1.13), (-0.27, -0.02, 0.86)),
    "hip": ((-0.43, 0.04, 1.18), (-0.2, -0.06, 1.0)),
    "hilt": ((-0.3, -0.06, 1.12), (-0.26, -0.16, 0.95)),
    "fan": ((-0.32, -0.16, 1.2), (-0.16, -0.3, 1.45)),
    "front": ((-0.26, -0.14, 1.16), (-0.12, -0.26, 1.06)),
    "raise": ((-0.38, -0.02, 1.68), (-0.42, -0.04, 1.98)),
    "raise_fwd": ((-0.3, -0.18, 1.6), (-0.34, -0.3, 1.92)),
    "out": ((-0.46, -0.02, 1.4), (-0.72, -0.05, 1.42)),
    "shoulder": ((-0.3, -0.08, 1.2), (-0.17, -0.12, 1.47)),
    "hang": ((-0.22, 0.0, 1.12), (-0.2, 0.0, 0.84)),
}


def _mirror(p):
    return (-p[0], p[1], p[2])


def person(at=(0, 0, 0), yaw=0.0, height=1.8, skin="e0a882", coat=None, coat_long=True, waistcoat=None, shirt="e8e4d8",
           stripes=None, breeches="3a3a48", stockings=None, boots="1e1a18", hat=None, hat_colour="141414", hat_up=0.06,
           hair="4a3020", hair_style="short", beard=None, arms=("down", "down"), cuffs=None, collar=None, belt=None,
           gloves=None, all_black=False, gown=None, lean=0.0, head_turn=0.0, head_tilt=0.0, legs_apart=0.0, trim=None,
           detail=2, epaulettes=None, hat_size=1.0, bulk=1.0, sash=None, lips="a04838", nose=1.0):
    """A figure. coat: its colour (to the knee if coat_long, else a jacket to the hip), open in front
    over the waistcoat (or the shirt); stripes: the shirt's band colour. gown: {"under", "over",
    "trim"} for the lady (the body a bodice, the legs a gown). arms: two pose names or explicit
    (elbow, hand) pairs for the viewer's left and right arm. all_black makes it a silhouette."""
    objs = []
    blk = col("080605", 1.0) if all_black else None

    def m(hexcol, rough=0.7):
        return blk or col(hexcol, rough)

    skin_m = m(skin, 0.55)
    # Legs (hidden by a gown).
    if gown is None:
        for s in (-1, 1):
            x = s * (0.1 + legs_apart)
            hip, knee, ankle = (s * 0.1, 0, 0.92), (x * 0.95 + s * 0.005, -0.01, 0.5), (x, 0.0, 0.08)
            objs.append(limb(hip, knee, 0.085, 0.06, m(breeches), name="thigh"))
            objs.append(joint(knee, 0.062, m(breeches)))
            low = boots or stockings or breeches
            objs.append(limb(knee, ankle, 0.066 if boots else 0.055, 0.045, m(low), name="shin"))
            if boots:
                objs.append(limb((x, 0.0, 0.64), (x, 0.0, 0.4), 0.08, 0.07, m(boots), name="boot_top"))
            foot = B.box((0.09, 0.22, 0.08), at=(x, -0.06, 0.04), material=m(boots or "2a2420"), name="foot")
            objs.append(foot)
        objs.append(solid([(0.0, 0.86), (0.17, 0.88), (0.18, 0.96), (0.17, 1.02), (0.0, 1.03)], m(breeches), segs=10,
                          name="hips"))
    else:
        under, over_, gtrim = gown["under"], gown.get("over"), gown.get("trim")
        fold = lambda a, k: 0.025 * math.sin(9 * a) * (k / 3.0)
        objs.append(shell([(0.15, 1.04), (0.24, 0.86), (0.4, 0.45), (0.52, 0.0)], m(under, 0.8), segs=18, flat=0.75,
                          wobble=fold, name="underskirt"))
        if over_:
            # The overskirt, open in front where the underskirt shows (the front is -y, angle 270).
            objs.append(shell([(0.16, 1.05), (0.27, 0.86), (0.44, 0.45), (0.57, 0.0)], m(over_, 0.6), segs=14, start=-60,
                              sweep=300, flat=0.77, wobble=fold, name="overskirt"))
            if gtrim:
                for a in (-60, 240):
                    pts = []
                    for r, z in ((0.165, 1.05), (0.275, 0.86), (0.445, 0.45), (0.575, 0.0)):
                        ra = math.radians(a)
                        pts.append((r * math.cos(ra), r * math.sin(ra) * 0.77, z))
                    objs.append(B.tube(pts, 0.035, m(gtrim, 0.8), segs=4, name="trim"))
    # The body.
    top = waistcoat or shirt
    if gown is None:
        body = solid([(0.0, 0.98), (0.16, 0.99), (0.17, 1.12), (0.2, 1.3), (0.215, 1.42), (0.16, 1.49), (0.0, 1.5)],
                     m(coat or top), segs=10, name="torso")
        objs.append(body)
        if coat:
            # The open front: the waistcoat or shirt down the middle.
            objs.append(B.box((0.12, 0.03, 0.44), at=(0, -0.12, 1.2), material=m(top), name="front"))
            if belt:
                objs.append(B.box((0.36, 0.26, 0.05), at=(0, 0.0, 1.02), material=m(belt), name="belt"))
            skirt_bot = 0.5 if coat_long else 0.86
            objs.append(shell([(0.18, 1.04), (0.2, 0.92), (0.25, skirt_bot)], m(coat), segs=12, start=-70, sweep=320, flat=0.72,
                              name="skirt"))
            if trim:
                for a in (-70, 250):
                    ra = math.radians(a)
                    pts = [(r * math.cos(ra), r * math.sin(ra) * 0.72, z) for r, z in ((0.155, 1.45), (0.18, 1.04), (0.2, 0.92),
                                                                                        (0.25, skirt_bot))]
                    objs.append(B.tube(pts, 0.016, m(trim, 0.4), segs=4, name="trim"))
        elif stripes:
            for k in range(6):
                z = 1.02 + k * 0.075
                r = 0.172 + 0.04 * min(1.0, (z - 1.0) / 0.3)
                o = B.lathe([(r * 1.01, z), (r * 1.015, z + 0.032), (0.0, z + 0.032)], material=m(stripes), segs=10, name="stripe")
                o.data.transform(Matrix.Diagonal((1, 0.62, 1, 1)))
                objs.append(o)
        elif belt:
            objs.append(B.box((0.36, 0.26, 0.05), at=(0, 0.0, 1.0), material=m(belt), name="belt"))
        if collar:
            objs.append(B.box((0.2, 0.05, 0.07), at=(0, -0.1, 1.47), material=m(collar, 0.6), rot=(-20, 0, 0), name="collar"))
        if epaulettes:
            for s in (-1, 1):
                objs.append(B.box((0.12, 0.13, 0.03), at=(s * 0.18, 0, 1.49), material=m(epaulettes, 0.35), name="epaulette"))
    else:
        # The bodice to the waist, bare shoulders, a frilled edge round the neckline.
        objs.append(solid([(0.0, 0.98), (0.14, 1.0), (0.13, 1.1), (0.17, 1.26), (0.19, 1.36), (0.0, 1.37)], m(gown["bodice"], 0.7),
                          segs=12, flat=0.66, name="bodice"))
        objs.append(solid([(0.0, 1.34), (0.185, 1.35), (0.2, 1.42), (0.15, 1.48), (0.0, 1.49)], skin_m, segs=12, flat=0.62,
                          name="shoulders"))
        if gown.get("frill"):
            ring = []
            for i in range(19):
                a = 2 * math.pi * i / 18
                ring.append((0.192 * math.cos(a), 0.192 * math.sin(a) * 0.68, 1.365 + 0.012 * math.sin(6 * a)))
            objs.append(B.tube(ring, 0.024, m(gown["frill"], 0.8), segs=4, name="frill"))
        if gown.get("necklace"):
            pts = []
            for i in range(11):
                a = math.radians(200 + 140 * i / 10)
                pts.append((0.07 * math.cos(a), 0.07 * math.sin(a) * 0.7 - 0.045 - 0.01 * math.sin(math.radians(140 * i / 10)), 1.47 - 0.03 * math.sin(math.radians(180 * i / 10))))
            for p in pts:
                objs.append(B.ico(0.009, at=p, material=col(gown["necklace"], 0.2), subdiv=1, name="pearl"))
    if sash:
        pts = [(-0.17, -0.11, 1.43), (0.0, -0.13, 1.22), (0.17, -0.11, 1.0)]
        objs.append(B.tube(pts, 0.035, m(sash, 0.7), segs=4, name="sash"))
    # Neck and head.
    objs.append(limb((0, 0, 1.45), (0, -0.005, 1.58), 0.055, 0.05, skin_m, name="neck"))
    hd = head(skin_m if all_black else col(skin, 0.55), None if all_black else hair, hair_style,
              None if all_black else beard, detail=detail, brows=None if all_black else (hair or "3a2a1e"), lips=lips, nose=nose)
    if all_black:
        for o in hd:
            o.data.materials.clear()
            o.data.materials.append(blk)
    if hat:
        hm = m(hat_colour, 0.8)
        if hat == "wide":
            hp = hat_wide(hm, up=hat_up)
            place_all(hp, Matrix.Translation((0, 0.01, HEAD_Z + 0.075)) @ Matrix.Rotation(math.radians(-6), 4, "X") @
                      Matrix.Rotation(math.radians(8), 4, "Y") @ Matrix.Scale(hat_size, 4))
        elif hat == "tricorn":
            hp = hat_tricorn(hm)
            place_all(hp, Matrix.Translation((0, 0.0, HEAD_Z + 0.07)) @ Matrix.Scale(hat_size, 4))
        else:
            hp = cap(hm)
            place_all(hp, Matrix.Translation((0, 0.0, HEAD_Z + 0.06)) @ Matrix.Scale(hat_size, 4))
        hd += hp
    if head_turn or head_tilt:
        place_all(hd, Matrix.Translation((0, 0, 1.55)) @ Matrix.Rotation(math.radians(head_turn), 4, "Z") @
                  Matrix.Rotation(math.radians(head_tilt), 4, "X") @ Matrix.Translation((0, 0, -1.55)))
    objs += hd
    # Arms.
    sleeve = coat or (top if gown is None else None)
    for k, s in enumerate((-1, 1)):
        pose = arms[k]
        if isinstance(pose, str):
            elbow, hand = POSES[pose]
            if s > 0:
                elbow, hand = _mirror(elbow), _mirror(hand)
        else:
            elbow, hand = pose
        shoulder = (s * 0.2, 0.0, 1.43)
        if gown is not None:
            shoulder = (s * 0.18, 0.0, 1.42)
            objs.append(limb(shoulder, elbow, 0.045, 0.038, skin_m, name="upper_arm"))
            objs.append(joint(elbow, 0.038, m(gloves or skin, 0.5)))
            objs.append(limb(elbow, hand, 0.04, 0.032, m(gloves or skin, 0.5), name="forearm"))
            objs.append(joint(shoulder, 0.05, skin_m))
            if gown.get("sleeve"):
                objs.append(limb(shoulder, Vector(shoulder).lerp(Vector(elbow), 0.35), 0.065, 0.06, m(gown["sleeve"], 0.8),
                                 name="puff"))
        else:
            sm = m(sleeve)
            objs.append(joint(shoulder, 0.075, sm))
            objs.append(limb(shoulder, elbow, 0.068, 0.058, sm, name="upper_arm"))
            objs.append(joint(elbow, 0.058, sm))
            wrist = Vector(elbow).lerp(Vector(hand), 0.84)
            objs.append(limb(elbow, wrist, 0.058, 0.052 if not cuffs else 0.05, sm, name="forearm"))
            if cuffs:
                objs.append(limb(Vector(elbow).lerp(Vector(hand), 0.62), wrist, 0.068, 0.072, m(cuffs), name="cuff"))
            if stripes and not coat:
                for t in (0.3, 0.55, 0.8):
                    p = Vector(shoulder).lerp(Vector(elbow), t)
                    objs.append(limb(p, p + (Vector(elbow) - Vector(shoulder)).normalized() * 0.03, 0.07, 0.068, m(stripes), name="sstripe"))
        h = B.ico(0.045, at=hand, material=m(gloves or skin, 0.55), subdiv=1, name="hand")
        h.data.transform(Matrix.Translation(hand) @ Matrix.Diagonal((0.8, 1.0, 1.25, 1)) @ Matrix.Translation(-Vector(hand)))
        objs.append(h)
    if bulk != 1.0:
        # A stockier build: everything but the head widened (the arms with the body).
        heads = {id(o) for o in hd}
        for o in objs:
            if id(o) not in heads:
                o.data.transform(Matrix.Diagonal((bulk, 1.0 + (bulk - 1) * 0.6, 1.0, 1)))
    # The whole figure: leant, scaled to its height, turned and put in place.
    sc = height / 1.8
    place_all(objs, Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(sc, 4) @
              Matrix.Rotation(math.radians(lean), 4, "X"))
    return objs


def hand_of(arms, side, at=(0, 0, 0), yaw=0.0, height=1.8, lean=0.0, bulk=1.0):
    """Where a figure's hand ends up (side -1 the viewer's left, 1 the right), to put a weapon in it."""
    pose = arms[0 if side < 0 else 1]
    if isinstance(pose, str):
        elbow, hand = POSES[pose]
        if side > 0:
            hand = _mirror(hand)
    else:
        hand = pose[1]
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(height / 1.8, 4) @ \
        Matrix.Rotation(math.radians(lean), 4, "X")
    return m @ Vector((hand[0] * bulk, hand[1] * (1.0 + (bulk - 1) * 0.6), hand[2]))


def transform_point(p, at=(0, 0, 0), yaw=0.0, height=1.8, lean=0.0):
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(height / 1.8, 4) @ \
        Matrix.Rotation(math.radians(lean), 4, "X")
    return m @ Vector(p)
