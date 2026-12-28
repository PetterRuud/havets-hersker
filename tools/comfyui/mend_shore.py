"""Mends the painted harbor's shore (issue #68). The painter's answer that took the ships out of the user's
picture was laid on it 10 to 20 pixels too low, in greyer colours, so harbor_bare.png had a vertical step
left of the yard, a second, grey beach under the first one, a doubled cow and crate, and the yard's posts
without their tops; the right wing, painted on from it, had the second beach too.

    PYTHON -I tools/comfyui/mend_shore.py            # the picture, the right wing, painted/sources and the yard's patches

The piers and the waterline stay where the painter put them, as the hulls, the wings and the storm go by
them. Everything else on land is the user's own (harbor.png) again:
- right of the seam its beach is stretched down to the waterline, and the wing's the same way;
- left of it the user's land reaches down to the sand, and the painter's sand under it, which goes round
  the piers, takes the user's colours;
- the yard's states are the mended picture with only what the state changes painted in.
Reads the pictures as they were from refs/harbor_bare_with_seam.png and refs/wide_right_with_seam.png.
Afterwards: even_wings.py (the left wing's sea and the wings' tones), painted/make_b.py (the lit twins),
fort_sizes.py patches, storm_compose.py. PYTHON needs
opencv-python-headless and numpy (~/Developer/ComfyUI/.venv).
"""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NY = os.path.join(ROOT, "assets/harbor/ny/")
SOURCES = os.path.join(HERE, "painted", "sources")
OLD = os.path.join(HERE, "refs", "harbor_bare_with_seam.png")
OLD_WING = os.path.join(HERE, "refs", "wide_right_with_seam.png")
HIGH, WIDE = 768, 1024
SEAM = 698          # the painter's answer is whole left of this, the user's picture right of 710

# The user's picture: where its grass ends and its sand begins, left of the seam.
GRASS_END = [(222, 316), (250, 316), (260, 316), (284, 319), (308, 322), (332, 324), (356, 326), (380, 329),
             (404, 331), (428, 330), (452, 329), (476, 328), (500, 330), (524, 333), (548, 335), (572, 338),
             (596, 340), (620, 341), (644, 343), (668, 345), (676, 349), (684, 353), (692, 358), (700, 360), (712, 361)]
# The grass between the user's tip and the painter's, at that edge's left end.
TIP = [(246.5, 318), (254, 312.5), (262, 311), (292, 317), (322, 323), (322, 329), (292, 325), (262, 322), (249, 320.3)]
# The cove's upper beach right of the seam: grass end and waterline, as they are and as they become.
COVE_GRASS = [(684, 353.5), (693, 359.5), (700, 361), (760, 366), (795.6, 394.5)]
COVE_GRASS_TO = [(684, 364.5), (692, 369.5), (698, 371.5), (774, 377.2), (795.6, 394.5)]
COVE_WATER = [(684, 373.5), (700, 375.5), (740, 381.5), (743.7, 383.5), (770, 403.3)]
COVE_WATER_TO = [(684, 384), (738.5, 391.5), (757, 393.9), (770, 403.3)]
# The long beach under the yard: its grass end near the seam, as it is and as it becomes.
BEACH_GRASS = [(688, 454.5), (700, 464), (708, 471), (730, 491.5), (745, 496.5), (752, 498.7)]
BEACH_GRASS_TO = [(684, 466), (694, 475.5), (698, 479), (750, 497)]
YARD_TIP = [(687.3, 468.3), (694, 464.5), (700, 463.5), (708, 466), (708, 482), (698, 478.8)]
# The right wing: the line where its two beaches meet.
WING_JOIN = [(0, 549), (100, 565), (165, 580), (275, 623), (310, 642), (385, 654), (455, 673), (530, 696), (600, 721),
             (625, 731), (740, 768), (853, 768)]


def line(points: list, x: np.ndarray) -> np.ndarray:
    return np.interp(x, [p[0] for p in points], [p[1] for p in points])


def kinds(im: np.ndarray) -> np.ndarray:
    """1 grass, 2 sand, 3 sea, 4 dark, 0 anything else."""
    h, s, v = cv2.split(cv2.cvtColor(cv2.GaussianBlur(im.astype(np.uint8), (0, 0), 0.7), cv2.COLOR_BGR2HSV).astype(int))
    out = np.zeros(h.shape, np.uint8)
    out[(h >= 30) & (h < 75) & (s > 75)] = 1
    out[(h >= 12) & (h < 30) & (v > 150) & (s < 150)] = 2
    out[(h >= 80) & (h < 118) & (s > 50)] = 3
    out[v < 110] = 4
    return out


def edge_below(kind: np.ndarray, what: int, y0: int, y1: int) -> np.ndarray:
    """In every column, the lower end of the lowest run of `what` between two rows."""
    out = np.zeros(kind.shape[1])
    for x in range(kind.shape[1]):
        rows = np.where(kind[y0:y1, x] == what)[0]
        out[x] = y0 + rows.max() + 1 if len(rows) else np.nan
    good = ~np.isnan(out)
    out = np.interp(np.arange(len(out)), np.where(good)[0], out[good])
    return straight(cv2.medianBlur(np.float32(out)[None], 5)[0])


def straight(edge: np.ndarray, off: float = 0.9) -> np.ndarray:
    """An edge read per column as the few straight lines a low-poly picture has there."""
    points = np.stack([np.arange(len(edge)), edge], 1).astype(np.float32)[:, None]
    few = cv2.approxPolyDP(points, off, False)[:, 0]
    return np.interp(np.arange(len(edge)), few[:, 0], few[:, 1])


def water_edge(im: np.ndarray, near: np.ndarray, reach: int = 8) -> np.ndarray:
    """The waterline to a part of a pixel: where a column turns from sand to sea, close to `near`."""
    red = im[..., 2].astype(np.float32)
    out = near.astype(np.float32).copy()
    for x in range(im.shape[1]):
        y0, y1 = int(near[x]) - reach, min(int(near[x]) + reach, im.shape[0])
        if y1 - y0 < 2 * reach:
            continue
        part = red[y0:y1, x]
        half = (np.median(part[:4]) + np.median(part[-4:])) / 2
        over = np.where(part > half)[0]
        if len(over) and over.max() + 1 < len(part):
            k = over.max()
            out[x] = y0 + k + 0.5 + (part[k] - half) / max(part[k] - part[k + 1], 1)
    return straight(cv2.medianBlur(out[None], 5)[0], 0.6)


def fill(im: np.ndarray, hole: np.ndarray, box: tuple) -> np.ndarray:
    """The hole's pixels as a smooth sheet between what is round them (within the box)."""
    x0, y0, x1, y1 = box
    part, gap = im[y0:y1, x0:x1].astype(np.float32).copy(), hole[y0:y1, x0:x1] > 0
    part[gap] = cv2.inpaint(np.clip(part, 0, 255).astype(np.uint8), gap.astype(np.uint8), 5, cv2.INPAINT_TELEA)[gap]
    for _ in range(600):
        soft = cv2.blur(part, (3, 3), borderType=cv2.BORDER_REPLICATE)
        part[gap] = soft[gap]
    out = im.astype(np.float32).copy()
    out[y0:y1, x0:x1] = part
    return out


def stretched(source: np.ndarray, columns: np.ndarray, start: np.ndarray, frm: list, to: list) -> np.ndarray:
    """Each column of source with the rows start, frm[0], frm[1].. moved to start, to[0], to[1].., straight between."""
    h, w = source.shape[:2]
    rows = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w))
    for x in columns:
        at = [0, start[x]] + [t[x] for t in to]
        of = [0, start[x]] + [f[x] for f in frm]
        rows[:, x] = np.interp(np.arange(h), at, of)
    across = np.tile(np.arange(w, dtype=np.float32)[None], (h, 1))
    return cv2.remap(source.astype(np.float32), across, rows, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def below(edge: np.ndarray, h: int) -> np.ndarray:
    """1 under the edge (one row per column), 0 over it, a pixel's step between."""
    return np.clip(np.arange(h, dtype=np.float32)[:, None] - edge[None].astype(np.float32) + 0.5, 0, 1)


def to_users_colours(old: np.ndarray, user: np.ndarray, kold: np.ndarray, kuser: np.ndarray) -> np.ndarray:
    """The painter's land in the user's colours: one 3 x 4 matrix that takes its sand and grass to the
    user's where both have the same, and leaves its piers and sea alone."""
    a, b, weight = [], [], []
    area = np.zeros(old.shape[:2], bool)
    area[322:392, 262:690] = True
    area[455:530, 650:694] = True
    for kind in (1, 2):
        both = area & (cv2.erode((kold == kind).astype(np.uint8), np.ones((3, 3))) > 0) & (cv2.erode((kuser == kind).astype(np.uint8), np.ones((3, 3))) > 0)
        a.append(old[both]); b.append(user[both]); weight.append(np.full(both.sum(), 1.0 / both.sum()))
        print("land", kind, int(both.sum()), np.median(old[both], 0), "->", np.median(user[both], 0))
    for kind in (3, 4):
        same = area & (kold == kind)
        a.append(old[same]); b.append(old[same]); weight.append(np.full(same.sum(), 1.0 / same.sum()))
    a, b, weight = np.vstack(a).astype(np.float64), np.vstack(b).astype(np.float64), np.sqrt(np.hstack(weight))[:, None]
    x = np.hstack([a, np.ones((len(a), 1))])
    m = np.linalg.lstsq(x * weight, b * weight, rcond=None)[0]
    flat = old.reshape(-1, 3).astype(np.float64)
    return (np.hstack([flat, np.ones((len(flat), 1))]) @ m).reshape(old.shape).astype(np.float32)


def mended(user: np.ndarray, old: np.ndarray) -> np.ndarray:
    xs, h = np.arange(WIDE), HIGH
    kold, kuser = kinds(old), kinds(user)
    u, b = user.astype(np.float32), old.astype(np.float32)
    # Where the painter's answer lies, with its soft edge.
    answer = cv2.morphologyEx((np.abs(u - b).max(2) > 2).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9)))
    inside = np.clip((cv2.distanceTransform(answer, cv2.DIST_L2, 5) - 2) / 6, 0, 1)
    sea = cv2.GaussianBlur((kold == 3).astype(np.float32), (0, 0), 0.8)
    painted = to_users_colours(old, user, kold, kuser)
    out = b + (painted - b) * (inside * (1 - sea))[..., None]
    # The narrow beach at its left end: the user's sand, and the painter's strip along it in its colours.
    ends = np.zeros((h, WIDE), bool)
    ends[248:316, 200:262] = True
    clean = cv2.erode((kuser == 2).astype(np.uint8), np.ones((7, 7))) > 0
    sand = np.where(ends & (kold == 2) & ~clean, 1, 0).astype(np.float32)
    sand = cv2.GaussianBlur(sand, (0, 0), 0.7)[..., None] * (1 - sea[..., None])
    out = out * (1 - sand) + sheet(u, clean) * sand
    whole = cv2.GaussianBlur((ends & clean).astype(np.float32), (0, 0), 1.0)[..., None]
    out = out * (1 - whole) + u * whole
    # Left of the seam: the user's land down to its sand.
    top = np.clip((line(GRASS_END, xs)[None] - 1 - np.arange(h)[:, None]) / 4, 0, 1).astype(np.float32)
    top[:, :250] = 0
    top[:, 250:262] *= np.linspace(0, 1, 12)[None]
    out = out * (1 - top[..., None]) + u * top[..., None]
    out = cleared(out, line(GRASS_END, xs), edge_below(np.where(kold == 1, 1, 0), 1, 305, 372))
    # Right of it: the user's land, its beaches stretched down to the waterline.
    right = np.clip((xs - (SEAM - 6)) / 5.0, 0, 1).astype(np.float32)[None, :, None]
    columns = np.arange(SEAM - 10, 776)
    grass, grass_to = line(COVE_GRASS, xs), line(COVE_GRASS_TO, xs)
    land = stretched(u, columns, grass - 11, [grass + 1, line(COVE_WATER, xs) - 2.5], [grass_to + 1, line(COVE_WATER_TO, xs)])
    water = out.copy()
    posts = cv2.dilate((kold == 4).astype(np.uint8), np.ones((5, 5)))
    hole = np.zeros((h, WIDE), np.uint8)
    for x in range(SEAM - 10, 757):
        y = int(line(COVE_WATER_TO, np.array([x]))[0])
        hole[y - 6:y + 6, x] = 1
        hole[y + 6:412, x] = posts[y + 6:412, x]
    water = fill(water, hole, (SEAM - 40, 374, 770, 424))
    # Only the sea next to the hole may colour it, so the land over it is taken out before.
    for x in range(SEAM - 10, 757):
        y = int(line(COVE_WATER_TO, np.array([x]))[0])
        clean = [r for r in range(max(y + 6, 402 if x > 736 else 0), 424) if not posts[r, x] and kold[r, x] == 3]
        if clean:
            water[y - 6:clean[0], x] = water[clean[0], x]
    water[374:412, SEAM - 10:757] = cv2.GaussianBlur(water[374:412, SEAM - 10:757], (0, 0), 1.0)
    wet = below(line(COVE_WATER_TO, xs), h)[..., None]
    wet[:, 757:] = 0
    cove = land * (1 - wet) + water * wet
    band = np.zeros((h, WIDE, 1), np.float32)
    band[340:404, SEAM - 10:776] = 1
    band[404:408, SEAM - 10:757] = np.linspace(1, 0, 4)[:, None, None]
    band[:, 757:776] = 1 - below(line(COVE_WATER_TO, xs[757:776]) - 4, h)[..., None]
    band[:340, 757:776] = 0
    out = out * (1 - band * right) + cove * band * right
    out = clear_sea(out)
    # The posts' tops, cut out of the user's picture.
    out = posts_on(out, u, b)
    # The long beach.
    waterline = water_edge(old, edge_below(kold, 2, 500, 600))
    grass = np.where(xs < 752, line(BEACH_GRASS, xs), edge_below(np.where(kuser == 1, 1, 0), 1, 455, 545))
    grass_to = np.where(xs < 750, np.maximum(line(BEACH_GRASS_TO, xs), grass), grass)
    foot = edge_below(kuser, 2, 480, 580)
    land = stretched(u, np.arange(SEAM - 10, WIDE), grass - 8, [grass + 1.5, foot - 2.0], [grass_to + 1.5, waterline])
    water = out.copy()
    for x in range(SEAM - 10, WIDE):
        y = int(waterline[x])
        water[y - 30:y + 4, x] = water[y + 4, x]
    wet = below(waterline, h)[..., None]
    beach = land * (1 - wet) + water * wet
    band = below(np.where(xs < 712, 466, grass - 8), h)[..., None]
    # The grass tip by the pier, where the user's is too thin to stretch.
    tip = np.zeros((h, WIDE), np.uint8)
    cv2.fillPoly(tip, [np.int32(np.array(YARD_TIP) * 16)], 255, cv2.LINE_AA, 4)
    turf = cv2.erode((kinds(np.clip(out, 0, 255)) == 1).astype(np.uint8), np.ones((3, 3))) > 0
    turf[:, 700:708] = False
    foot_mask = cv2.GaussianBlur(((kold == 4) & (np.arange(WIDE)[None] > 694) & (np.arange(WIDE)[None] < 708)
                                  & (np.arange(h)[:, None] < 472) & (np.arange(h)[:, None] > 440)).astype(np.float32), (0, 0), 0.7)[..., None]
    mixed = out * (1 - band * right) + beach * band * right
    share = (tip / 255.0 * np.clip((705 - xs) / 7.0, 0, 1)[None]).astype(np.float32)[..., None]
    mixed = mixed * (1 - share) + sheet(mixed, turf, 7) * share
    out = mixed * (1 - foot_mask) + b * foot_mask
    return np.clip(out, 0, 255)


def cleared(out: np.ndarray, users: np.ndarray, painters: np.ndarray) -> np.ndarray:
    """The strip of grass between the user's sand edge and the painter's: rid of the shadows and feet of
    the painter's lower people, and at its left end of the sand between the two tips."""
    hole = np.zeros(out.shape[:2], np.uint8)
    wide = cv2.medianBlur(np.clip(out, 0, 255).astype(np.uint8), 21).astype(np.float32)
    odd = np.abs(cv2.GaussianBlur(out, (0, 0), 0.6) - wide).max(2) > 9
    for x in range(300, SEAM - 12):
        y0, y1 = int(users[x]) - 5, int(painters[x]) - 3
        if y1 > y0:
            hole[y0:y1, x] = odd[y0:y1, x]
    hole = cv2.dilate(hole, np.ones((3, 3), np.uint8))
    out = fill(out, hole, (244, 308, SEAM, 366))
    tip = np.zeros(out.shape[:2], np.uint8)
    cv2.fillPoly(tip, [np.int32(np.array(TIP) * 16)], 255, cv2.LINE_AA, 4)
    grass = cv2.erode((kinds(np.clip(out, 0, 255)) == 1).astype(np.uint8), np.ones((3, 3))) > 0
    share = (tip / 255.0).astype(np.float32)[..., None]
    return out * (1 - share) + sheet(out, grass) * share


def sheet(im: np.ndarray, good: np.ndarray, reach: float = 5.0) -> np.ndarray:
    """The good pixels' colour spread smoothly over what lies near them."""
    g = good.astype(np.float32)
    return (cv2.GaussianBlur(im.astype(np.float32) * g[..., None], (0, 0), reach)
            / np.maximum(cv2.GaussianBlur(g, (0, 0), reach), 1e-6)[..., None])


def clear_sea(out: np.ndarray) -> np.ndarray:
    """The sea between the yard's posts, which the seam had left pale, in the colour of the sea about them."""
    xs, h = np.arange(WIDE), HIGH
    about = cv2.erode((kinds(out) == 3).astype(np.uint8), np.ones((5, 5))) > 0
    about[:, 696:758] = False
    about[:384] = about[446:] = False
    grey = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    wood = (grey < 96) | (out[..., 2] > out[..., 0] - 4)
    here = (below(line(COVE_WATER_TO, xs) + 1, h) > 0.5) & (below(line(BARE_WATER, xs) - 1, h) < 0.5)
    here[:, :698] = here[:, 759:] = False
    pale = cv2.GaussianBlur((here & ~wood).astype(np.float32), (0, 0), 0.5)[..., None]
    return out * (1 - pale) + sheet(out, about, 14) * pale


def posts_on(out: np.ndarray, u: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The tops of the yard's posts, which the painter's sea and sand had covered."""
    x0, y0, x1, y1 = 696, 382, 760, 412
    part = u[y0:y1, x0:x1]
    dark = cv2.cvtColor(np.clip(part, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    cover = np.clip((118 - dark) / 40, 0, 1)
    cover[:, :][cv2.dilate((cover > 0.5).astype(np.uint8), np.ones((3, 3))) == 0] = 0
    cover *= np.clip((y1 - 2 - np.arange(y0, y1)) / 5.0, 0, 1)[:, None]
    wood = np.minimum(part, 96)
    out = out.copy()
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - cover[..., None]) + wood * cover[..., None]
    return out


def mended_wing(old: np.ndarray) -> np.ndarray:
    """The right wing's two beaches made one: the upper stretched down to the waterline."""
    h, w = old.shape[:2]
    xs, kind, b = np.arange(w), kinds(old), old.astype(np.float32)
    # The first sand under the grass (the painter left a sliver of green between the beaches).
    grass = straight(cv2.medianBlur(np.float32(500 + np.argmax(kind[500:h] == 2, 0))[None], 5)[0])
    # Past column 640 the waterline leaves the picture, and the lower beach with it.
    water = water_edge(old, np.where(xs < 640, edge_below(np.where(kind == 3, 0, 2), 2, 520, h), h + 40))
    join = np.minimum(line(WING_JOIN, xs), h)
    far = np.clip((xs - 639) / 101.0, 0, 1)
    water = np.where(xs < 640, water, join + (water[639] - join[639]) * (1 - far) - 7 * far)
    land = stretched(b, np.where(join < h)[0], grass, [grass + 1.5, join - 7], [grass + 1.5, water])
    under = b.copy()
    for x in range(640):
        y = int(water[x])
        if y + 4 < h:
            under[y - 20:y + 4, x] = under[y + 4, x]
    wet = below(water, h)[..., None]
    wet[:, 640:] = 0
    here = below(grass, h)[..., None] * (join < h)[None, :, None]
    return np.clip(b * (1 - here) + (land * (1 - wet) + under * wet) * here, 0, 255)


# The shore with no yard on it: the cove's waterline and the grass over it, behind where the posts stood.
BARE_WATER = [(688, 455), (694, 452), (706, 440.5), (718, 430), (737.5, 418), (752.5, 408.8), (770, 403.3)]
BARE_GRASS = [(687, 468), (694, 464), (706, 449), (718, 438), (737.5, 425), (752.5, 414.6), (795.6, 394.8)]
POSTS = [(697, 383), (757, 384), (757, 416), (752, 474), (694, 474)]
# Where the ladder's shadow, the fence and the logs lie, all of them on grass.
ON_GRASS = [[(748, 436), (764, 436), (786, 446), (786, 462), (748, 466)],
            [(732, 452), (778, 452), (790, 456), (799, 456), (812, 478), (822, 484), (818, 500), (790, 508), (764, 506), (732, 492)],
            [(822, 494), (846, 488), (890, 484), (902, 480), (932, 478), (1002, 486), (1002, 504), (984, 524), (866, 526), (822, 514)]]


def without_yard(new: np.ndarray) -> np.ndarray:
    kind, h = kinds(new), HIGH
    xs = np.arange(WIDE)
    solid = lambda what, size=5: cv2.erode((kind == what).astype(np.uint8), np.ones((size, size))) > 0
    polygon = lambda points: cv2.fillPoly(np.zeros((h, WIDE), np.uint8), [np.int32(points)], 1) > 0
    out = new.astype(np.float32).copy()
    # On the grass: whatever stands out from the grass round it.
    grass = solid(1, 3)
    calm = cv2.medianBlur(np.clip(new, 0, 255).astype(np.uint8), 5).astype(np.float32)
    for points in ON_GRASS:
        inside = polygon(points)
        level = np.median(calm[inside & grass], 0)
        thing = inside & ((np.abs(new - level).max(2) > 26) | (kind != 1))
        thing = inside & (cv2.dilate(thing.astype(np.uint8), np.ones((7, 7))) > 0)
        clear = cv2.erode((~thing & (kind == 1)).astype(np.uint8), np.ones((3, 3))) > 0
        share = cv2.GaussianBlur(thing.astype(np.float32), (0, 0), 1.0)[..., None]
        out = out * (1 - share) + sheet(new, clear, 9) * share
    # Behind the posts: sand, sea, sand and grass, each in the colour it has beside them.
    stand = polygon(POSTS)
    beside = ~(cv2.dilate(stand.astype(np.uint8), np.ones((5, 5))) > 0)
    near = np.zeros((h, WIDE), bool)
    near[360:500, 664:800] = True
    kind = kinds(np.clip(out, 0, 255))
    sea = sheet(out, solid(3) & beside & near, 14)
    beach = near.copy()
    beach[412:, 700:] = False
    sand = sheet(out, solid(2, 3) & beside & beach, 24)
    turf = sheet(out, solid(1) & beside & near, 10)
    shore, wet = below(line(COVE_WATER_TO, xs), h)[..., None], below(line(BARE_WATER, xs), h)[..., None]
    lawn = below(line(BARE_GRASS, xs), h)[..., None]
    ground = sand * (1 - shore) + sea * shore
    ground = ground * (1 - wet) + sand * wet
    ground = ground * (1 - lawn) + turf * lawn
    share = cv2.GaussianBlur(stand.astype(np.float32), (0, 0), 1.2)[..., None]
    return np.clip(out * (1 - share) + ground * share, 0, 255)


def idle_yard(new: np.ndarray, painted: np.ndarray) -> np.ndarray:
    """The yard with no boat between its posts, there the painter's idle yard, its posts in the picture's brown."""
    p = painted.astype(np.float32)
    dark = cv2.cvtColor(painted, cv2.COLOR_BGR2GRAY).astype(np.float32)
    wood = np.clip((92 - dark) / 24, 0, 1)[..., None]
    posts = new[395:470, 698:757][kinds(new)[395:470, 698:757] == 4].astype(np.float32)
    posts = posts[posts.max(1) > 40]
    brown = np.median(posts / posts.mean(1, keepdims=True), 0)[None, None] * p.mean(2, keepdims=True)
    p = p * (1 - wood) + brown * wood
    share = np.zeros((HIGH, WIDE), np.float32)
    cv2.fillPoly(share, [np.int32([(705, 432), (716, 422), (738, 416), (750, 424), (749, 462), (705, 462)])], 1)
    share = cv2.GaussianBlur(share, (0, 0), 1.0)[..., None]
    return np.clip(clear_sea(new * (1 - share) + p * share), 0, 255)


def patch(state: np.ndarray, new: np.ndarray) -> np.ndarray:
    """What of a yard's state differs from the picture, with a soft edge, and nothing else."""
    differs = (np.abs(state.astype(np.int16) - new.astype(np.int16)).max(2) > 2).astype(np.uint8)
    differs = cv2.morphologyEx(cv2.morphologyEx(differs, cv2.MORPH_OPEN, np.ones((2, 2))), cv2.MORPH_CLOSE, np.ones((5, 5)))
    alpha = cv2.GaussianBlur(cv2.dilate(differs, np.ones((5, 5))).astype(np.float32), (0, 0), 1.0)
    out = np.dstack([state, np.clip(alpha * 255 + 0.5, 0, 255).astype(np.uint8)])
    out[out[..., 3] == 0] = 0
    return out


def main() -> None:
    whole = lambda im: np.clip(im + 0.5, 0, 255).astype(np.uint8)
    save = lambda path, im: cv2.imwrite(path, im, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    user, old = cv2.imread(NY + "harbor.png"), cv2.imread(OLD)
    new = whole(mended(user, old))
    save(NY + "harbor_bare.png", new)
    save(NY + "wide/right.png", whole(mended_wing(cv2.imread(OLD_WING))))
    # The full pictures the lit twins and the fort are made from; the painter's idle yard as it was made.
    none = whole(without_yard(new))
    idle = whole(idle_yard(new, cv2.imread(os.path.join(HERE, "refs", "yard_idle_painted.png"))))
    emptied = cv2.imread(os.path.join(HERE, "refs", "harbor_emptied.png"))
    box = np.zeros((HIGH, WIDE), bool)
    box[160:352, 300:612] = True
    gone = box & (np.abs(emptied.astype(np.int16) - old.astype(np.int16)).max(2) > 3)
    gone = cv2.GaussianBlur(cv2.dilate(gone.astype(np.uint8), np.ones((7, 7))).astype(np.float32), (0, 0), 1.5)[..., None]
    for name, picture in (("stage0", new), ("yardidle", idle), ("yardnone", none), ("empty", whole(none * (1 - gone) + emptied * gone))):
        save(os.path.join(SOURCES, name + ".png"), picture)
    save(NY + "yard/idle.png", patch(idle, new))
    save(NY + "yard/none.png", patch(none, new))


if __name__ == "__main__":
    main()
