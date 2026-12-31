"""Packs the renders of ship_films.py, globe.py, round_flags.py, fire.py, rank_films.py, end_films.py and intro_films.py into the films of
Grafikk: ny, in the layout FilmStrip reads (tools/convert_video.py): "HDMV", the frame count, the rate, the
original's width and height, the offsets, then the frames, here WebP (with alpha where the original
is drawn over a picture with black clear). The frames are larger than the original's; FilmStrip's
callers draw them at the original's size, as the upscaled films in assets_hd/video/ are. A picture a
film shows more than once (a breath's way back, the held throne at the end) is in the file once.

    PYTHON -I tools/comfyui/films_ny/pack.py [ships] [globe] [flags] [fire] [ranks] [ends] [intro] [compare]

Each film keeps its original's frame count, rate and size (read from assets/video/<film>.pack):

    film                      frames  rate    size       frames here
    brigg korvette fleute     81      10      640 x 240  1280 x 960 (the page is 640 x 480)
    fregatte                  61      10      640 x 240  1280 x 960
    galeone                   101     10      640 x 240  1280 x 960
    globe                     33      10      96 x 96    384 x 384, alpha
    sanim1..5                 11      10      204 x 252  408 x 504 (ten, the wave's period)
    sanim6..12                10      10      204 x 240  408 x 504 (all twelve fill the same place)
    manim1                    77      14.08   68 x 56    272 x 224, alpha
    rank1..7                  21, 22  10      640 x 480  1280 x 960
    extro1                    28      12      640 x 480  1280 x 960 (the game plays both at 10)
    extro2                    825     12      640 x 184  1280 x 736 (it is shown 368 high)
    intro                     1537    12      640 x 184  1280 x 736 (it is shown 368 high)

They are written to assets_hd/video/ny/<film>.hdfilm, which FilmStrip plays in Grafikk: ny in place
of the original. flags also writes the round screen's backdrop, assets/map/ny/x4/round_back.jpg
(1280 x 960, the half-scale JPEG Style.art takes), and checks that every flag frame's edge is the
backdrop's own pixels. compare writes the comparison sheets to .shots/films_ny/.
"""
import glob
import io
import os
import struct
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "out")
FILMS_NY = os.path.join(ROOT, "assets_hd", "video", "ny")
SHOTS = os.path.join(ROOT, ".shots", "films_ny")
SHIP_FILMS = ["brigg", "korvette", "fregatte", "fleute", "galeone"]
# EXTRO2's last shot begins, and stands still.
THRONE, HELD = 694, 727
FLAG_RECT = (241, 39, 204, 252)
QUALITY = {"ships": 82, "globe": 90, "flags": 90, "fire": 90, "ranks": 86, "ends": 56, "still": 84, "intro": 56}


def read_pack(path):
    data = open(path, "rb").read()
    frames, fps, width, height = struct.unpack("<IfII", data[4:20])
    offsets = struct.unpack("<%dI" % (frames + 1), data[20:24 + frames * 4])
    blobs = []
    for n in range(frames):
        at, end = offsets[n], offsets[n + 1]
        if data[at:at + 4] == b"RIFF":
            end = at + 8 + struct.unpack("<I", data[at + 4:at + 8])[0]
        blobs.append(data[at:end])
    return fps, width, height, blobs


def decode(blob):
    img = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_UNCHANGED)
    return img


def write_pack(path, blobs, fps, width, height):
    """A picture shown more than once is written once: its frames have the same offset, and FilmStrip and read_pack take
    its length from the WebP itself."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    end = 4 + 4 + 4 + 4 + 4 + 4 * (len(blobs) + 1)
    offsets, places, own = [], {}, []
    for blob in blobs:
        if blob not in places:
            assert blob[:4] == b"RIFF" and struct.unpack("<I", blob[4:8])[0] + 8 == len(blob)
            places[blob] = end
            own.append(blob)
            end += len(blob)
        offsets.append(places[blob])
    offsets.append(end)
    with open(path, "wb") as f:
        f.write(b"HDMV" + struct.pack("<IfII", len(blobs), fps, width, height))
        f.write(struct.pack("<%dI" % len(offsets), *offsets))
        for blob in own:
            f.write(blob)
    print("PACK", os.path.relpath(path, ROOT), len(blobs), "frames", len(own), "pictures", round(fps, 3), "fps", width, "x", height,
          "%.1f MB" % (offsets[-1] / 1e6))


def webp(img, quality):
    ok, buf = cv2.imencode(".webp", img, [cv2.IMWRITE_WEBP_QUALITY, quality])
    assert ok
    return buf.tobytes()


def small_webp(img, quality):
    """A tenth smaller than webp()'s at the same quality, and slower: for the long film."""
    out = io.BytesIO()
    Image.fromarray(img[:, :, ::-1]).save(out, "WEBP", quality=quality, method=6)
    return out.getvalue()


def original(film):
    return read_pack(os.path.join(ROOT, "assets", "video", film + ".pack"))


def frames_of(folder):
    return sorted(glob.glob(os.path.join(folder, "[0-9][0-9][0-9].png")))


def pack_folder(film, folder, quality, crop=None, alpha=False, count=None, ring=False):
    """The frames of a folder as a film; ring puts the first one after the last, as the original's ring frame is."""
    fps, width, height, old = original(film)
    files = frames_of(folder)
    files += files[:1] if ring else []
    want = count if count is not None else len(old)
    assert len(files) == want, "%s: %d frames, want %d" % (film, len(files), want)
    blobs = []
    for path in files:
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED if alpha else cv2.IMREAD_COLOR)
        if crop is not None:
            x, y, w, h = crop
            img = img[y:y + h, x:x + w]
        blobs.append(webp(img, quality))
    write_pack(os.path.join(FILMS_NY, film + ".hdfilm"), blobs, fps, width, height)


def ships():
    for film in SHIP_FILMS:
        pack_folder(film, os.path.join(OUT, "ship_films", film), QUALITY["ships"], ring=True)


def globe():
    pack_folder("globe", os.path.join(OUT, "globe"), QUALITY["globe"], alpha=True)


def fire():
    pack_folder("manim1", os.path.join(OUT, "fire"), QUALITY["fire"], alpha=True)


def ranks():
    """The promotion films: the breath's eleven frames there and back again, the last the ring's (21 frames, RANK7 22, whose
    breath is held a frame longer when it is full). Only the man is taken from each frame; what is round him is the first
    one's."""
    for n in range(1, 8):
        film = "rank%d" % n
        folder = os.path.join(OUT, "rank", film)
        if not os.path.isdir(folder):
            continue
        first = cv2.imread(os.path.join(folder, "000.png"), cv2.IMREAD_COLOR).astype(np.float32)
        him = [cv2.imread(os.path.join(folder, "him%03d.png" % k), cv2.IMREAD_UNCHANGED)[:, :, 3] for k in range(11)]
        up = []
        for k in range(11):
            img = cv2.imread(os.path.join(folder, "%03d.png" % k), cv2.IMREAD_COLOR).astype(np.float32)
            m = cv2.dilate(np.maximum(him[0], him[k]), np.ones((7, 7), np.uint8))
            m = cv2.GaussianBlur(m, (0, 0), 1.6).astype(np.float32)[:, :, None] / 255
            up.append(webp((first * (1 - m) + img * m + 0.5).astype(np.uint8), QUALITY["ranks"]))
        fps, width, height, old = original(film)
        blobs = [up[round(10 - abs(20 * k / (len(old) - 1) - 10))] for k in range(len(old))]
        write_pack(os.path.join(FILMS_NY, film + ".hdfilm"), blobs, fps, width, height)


def ends():
    """The end films. EXTRO1 goes round and ends on its first picture. EXTRO2 is played once, and from frame 727 the original
    holds one picture, not a pixel of it changed, to the end: so does this. Its moving shots are packed harder than the
    throne, which one looks at for long."""
    pack_folder("extro1", os.path.join(OUT, "end", "extro1"), QUALITY["still"], ring=True)
    fps, width, height, old = original("extro2")
    held = [min(f, HELD) for f in range(len(old))]
    made = {}
    for f in sorted(set(held)):
        img = cv2.imread(os.path.join(OUT, "end", "extro2", "%03d.png" % f), cv2.IMREAD_COLOR)
        made[f] = small_webp(img, QUALITY["still" if f >= THRONE else "ends"])
    write_pack(os.path.join(FILMS_NY, "extro2.hdfilm"), [made[f] for f in held], fps, width, height)


def intro():
    """The intro: every frame its own picture, but where the original has gone to black and holds it."""
    fps, width, height, old = original("intro")
    folder = os.path.join(OUT, "intro_film", "intro")
    blobs = []
    for f in range(len(old)):
        img = cv2.imread(os.path.join(folder, "%03d.png" % f), cv2.IMREAD_COLOR)
        assert img is not None and img.shape[:2] == (736, 1280), "intro: frame %d" % f
        blobs.append(small_webp(img, QUALITY["intro"]))
    write_pack(os.path.join(FILMS_NY, "intro.hdfilm"), blobs, fps, width, height)


def flags():
    back = cv2.imread(os.path.join(OUT, "flags", "back.png"), cv2.IMREAD_COLOR)
    assert back.shape[:2] == (960, 1280)
    dest = os.path.join(ROOT, "assets", "map", "ny", "x4", "round_back.jpg")
    cv2.imwrite(dest, back, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("BACK", os.path.relpath(dest, ROOT))
    x, y, w, h = [v * 2 for v in FLAG_RECT]
    for n in range(1, 13):
        folder = os.path.join(OUT, "flags", "sanim%d" % n)
        fps, _, _, _ = original("sanim%d" % n)
        files = frames_of(folder)
        assert len(files) == 10, "sanim%d: %d frames" % (n, len(files))
        blobs, worst = [], 0.0
        for path in files:
            img = cv2.imread(path, cv2.IMREAD_COLOR)[y:y + h, x:x + w]
            ring = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]]).astype(np.float32)
            was = np.concatenate([back[y, x:x + w], back[y + h - 1, x:x + w], back[y:y + h, x], back[y:y + h, x + w - 1]])
            worst = max(worst, float(np.abs(ring - was.astype(np.float32)).mean()))
            blobs.append(webp(img, QUALITY["flags"]))
        # Every flag film fills the original's 204 x 252 (SANIM6..12 were 204 x 240 over SBACK).
        write_pack(os.path.join(FILMS_NY, "sanim%d.hdfilm" % n), blobs, fps, FLAG_RECT[2], FLAG_RECT[3])
        print("SEAM sanim%d: the frames' edge differs from the backdrop by %.2f of 255 on the mean" % (n, worst))


# ---------------------------------------------------------------- comparisons


def on(img, colour=(40, 40, 40)):
    if img.ndim == 3 and img.shape[2] == 4:
        a = img[:, :, 3:4].astype(np.float32) / 255.0
        bg = np.empty_like(img[:, :, :3])
        bg[:] = colour
        return (img[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)
    return img


def label(img, text):
    img = img.copy()
    (w, h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
    cv2.rectangle(img, (0, 0), (w + 10, h + 10), (0, 0, 0), -1)
    cv2.putText(img, text, (5, h + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def film_frames(path):
    fps, w, h, blobs = read_pack(path)
    return fps, w, h, [decode(b) for b in blobs]


def strip(film, picks, size, back=(40, 40, 40)):
    """The original's and the new film's frames at the picks (shares of the film), original above."""
    rows = []
    for which, path in (("classic", os.path.join(ROOT, "assets", "video", film + ".pack")),
                        ("ny", os.path.join(FILMS_NY, film + ".hdfilm"))):
        fps, w, h, frames = film_frames(path)
        tiles = []
        for p in picks:
            k = min(len(frames) - 1, int(round(p * (len(frames) - 1))))
            img = cv2.resize(on(frames[k], back), size, interpolation=cv2.INTER_AREA)
            tiles.append(label(img, "%s %s %d/%d" % (film, which, k, len(frames))))
        rows.append(np.hstack(tiles))
    return np.vstack(rows)


def compare():
    os.makedirs(SHOTS, exist_ok=True)
    for film in SHIP_FILMS:
        cv2.imwrite(os.path.join(SHOTS, film + ".jpg"), strip(film, [0, 0.25, 0.5, 0.75, 1.0], (480, 360)),
                    [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(os.path.join(SHOTS, "globe.png"), strip("globe", [i / 7 for i in range(8)], (192, 192)))
    cv2.imwrite(os.path.join(SHOTS, "manim1.png"), strip("manim1", [i / 7 for i in range(8)], (204, 168)))
    rows = []
    for n in range(1, 13):
        rows.append(strip("sanim%d" % n, [0, 0.2, 0.4, 0.6, 0.8], (153, 189)))
    sheet = np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, 12, 2)])
    cv2.imwrite(os.path.join(SHOTS, "sanim.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(os.path.join(SHOTS, "ranks.jpg"), np.vstack([strip("rank%d" % n, [0, 0.5], (640, 480)) for n in range(1, 8)]),
                [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(os.path.join(SHOTS, "extro1.jpg"), strip("extro1", [0, 0.5], (640, 480)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(os.path.join(SHOTS, "extro2.jpg"), np.vstack([strip("extro2", [f / 824 for f in row], (640, 368)) for row in
                ((40, 110, 180), (250, 340, 420), (530, 660, 800))]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(os.path.join(SHOTS, "intro.jpg"), np.vstack([strip("intro", [f / 1536 for f in row], (512, 294)) for row in
                ((12, 70, 150, 190), (220, 256, 287, 340), (430, 520, 575, 592), (750, 910, 990, 1110), (1160, 1200, 1300, 1420))]),
                [cv2.IMWRITE_JPEG_QUALITY, 88])
    # The whole round screen with each film's first frame, classic and ny.
    old_back = cv2.imread(os.path.join(ROOT, "assets", "map", "round_back.png"), cv2.IMREAD_COLOR)
    new_back = cv2.imread(os.path.join(ROOT, "assets", "map", "ny", "x4", "round_back.jpg"), cv2.IMREAD_COLOR)
    tiles = []
    for n in (1, 3, 5, 9):
        o = old_back.copy()
        f = decode(original("sanim%d" % n)[3][0])
        o[39:39 + f.shape[0], 241:241 + f.shape[1]] = f
        nb = new_back.copy()
        g = decode(read_pack(os.path.join(FILMS_NY, "sanim%d.hdfilm" % n))[3][0])
        nb[78:78 + g.shape[0], 482:482 + g.shape[1]] = g
        tiles.append(np.hstack([cv2.resize(o, (640, 480), interpolation=cv2.INTER_NEAREST), cv2.resize(nb, (640, 480), interpolation=cv2.INTER_AREA)]))
    cv2.imwrite(os.path.join(SHOTS, "round_screen.jpg"), np.vstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("COMPARE", SHOTS)


if __name__ == "__main__":
    jobs = sys.argv[1:] or ["ships", "globe", "flags", "fire", "ranks", "ends", "intro", "compare"]
    for job in jobs:
        globals()[job]()
