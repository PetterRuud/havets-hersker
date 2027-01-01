"""Packs the renders of ship_films.py, globe.py, round_flags.py, fire.py, rank_films.py, end_films.py and intro_films.py into the films of
Grafikk: ny, in the two ways FilmStrip reads. The frames are larger than the original's; FilmStrip's callers draw them at the
original's size, as the upscaled films in assets_hd/video/ are.

- The globe, the town's fire (with alpha, where the original is drawn over a picture with black clear) and the flags are
  packs, assets_hd/video/ny/<film>.hdfilm, as tools/convert_video.py's: "HDMV", the frame count, the rate, the original's
  width and height, the offsets, then the frames, here WebP. A picture shown more than once is in the file once.
- The rest, and the news films (news_pack.py), are Ogg Theora, assets_hd/video/ny/<film>.ogv, less than half a pack of the same
  likeness, as it keeps what changes from one picture to the next. ogv.c is the encoder and says how it is built. What the
  film does not say itself is in src/data/films_ny.json: how many frames the original has, its rate and size, and how many
  pictures the .ogv holds. A ring film's last frame is its first picture again, and a film that stands still at its end
  has that picture once.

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

FilmStrip plays them in Grafikk: ny in place of the original. flags also writes the round screen's backdrop, assets/map/ny/x4/round_back.jpg
(1280 x 960, the half-scale JPEG Style.art takes), and checks that every flag frame's edge is the
backdrop's own pixels. compare writes the comparison sheets to .shots/films_ny/.
"""
import glob
import json
import os
import struct
import subprocess
import sys
from fractions import Fraction

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "out")
FILMS_NY = os.path.join(ROOT, "assets_hd", "video", "ny")
SHOTS = os.path.join(ROOT, ".shots", "films_ny")
SHIP_FILMS = ["brigg", "korvette", "fregatte", "fleute", "galeone"]
# FilmStrip.NY_RING_FILMS: the last frame is the first picture.
RING_FILMS = SHIP_FILMS + ["rank%d" % n for n in range(1, 8)] + ["extro1"]
# EXTRO2's last shot begins, and stands still.
THRONE, HELD = 694, 727
FLAG_RECT = (241, 39, 204, 252)
# WebP's, 0 to 100.
QUALITY = {"globe": 90, "flags": 90, "fire": 90}
# Theora's, 0 to 63: as like the renders as the WebP packs of before (notes/remake.md).
THEORA = {"ships": 50, "ranks": 54, "extro1": 48, "extro2": 42, "throne": 58, "intro": 41}
TABLE = os.path.join(ROOT, "src", "data", "films_ny.json")
ENCODER = os.environ.get("OGV", os.path.join(OUT, "ogv"))
# FilmStrip finds a picture from the whole one before it, a millisecond or two for each between.
KEYFRAME = 64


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


def write_theora(film, pictures, quality, frames, fps, width, height, keyframe=KEYFRAME, better=()):
    """pictures: the film's own, without the ring frame or a held one's repeats; any iterable of BGR arrays. better: from which
    picture on the quality is another, and which."""
    path = os.path.join(FILMS_NY, film + ".ogv")
    rate = Fraction(fps).limit_denominator(1000)
    scale, encode, count = None, None, 0
    for img in pictures:
        if scale is None:
            high, wide = img.shape[:2]
            scale = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (wide, high),
                                      "-r", "%d/%d" % (rate.numerator, rate.denominator), "-i", "-", "-vf",
                                      "scale=out_color_matrix=bt601:out_range=tv:flags=accurate_rnd+full_chroma_int+area", "-pix_fmt", "yuv420p",
                                      "-strict", "-1", "-f", "yuv4mpegpipe", "-"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            encode = subprocess.Popen([ENCODER, "/dev/stdin", path, str(quality), str(keyframe), *map(str, better)], stdin=scale.stdout)
            scale.stdout.close()
        scale.stdin.write(img.tobytes())
        count += 1
    scale.stdin.close()
    assert scale.wait() == 0 and encode.wait() == 0, film
    table = json.load(open(TABLE, encoding="utf-8")) if os.path.exists(TABLE) else {}
    table[film] = {"frames": frames, "fps": fps, "width": width, "height": height, "pictures": count}
    with open(TABLE, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join("\t%s: %s" % (json.dumps(k), json.dumps(table[k])) for k in sorted(table)) + "\n}\n")
    print("THEORA", os.path.relpath(path, ROOT), frames, "frames", count, "pictures", round(fps, 3), "fps", width, "x", height,
          "%.1f MB" % (os.path.getsize(path) / 1e6))


def film_of(film):
    """Ny's film as it is: its rate, width and height, and the picture of every frame."""
    path = os.path.join(FILMS_NY, film + ".ogv")
    if not os.path.exists(path):
        fps, width, height, blobs = read_pack(os.path.join(FILMS_NY, film + ".hdfilm"))
        return fps, width, height, [decode(b) for b in blobs]
    facts = json.load(open(TABLE, encoding="utf-8"))[film]
    video, own = cv2.VideoCapture(path), []
    while True:
        there, img = video.read()
        if not there:
            break
        own.append(img)
    assert len(own) == facts["pictures"], "%s: %d pictures, want %d" % (film, len(own), facts["pictures"])
    ring = film in RING_FILMS
    return facts["fps"], facts["width"], facts["height"], [own[0 if ring and f == facts["frames"] - 1 else min(f, len(own) - 1)]
                                                          for f in range(facts["frames"])]


def original(film):
    return read_pack(os.path.join(ROOT, "assets", "video", film + ".pack"))


def frames_of(folder):
    """By their number: the intro has more than a thousand."""
    return sorted(glob.glob(os.path.join(folder, "[0-9]*.png")), key=lambda path: int(os.path.basename(path)[:-4]))


def pack_folder(film, folder, quality):
    """The frames of a folder, with their alpha, as a pack."""
    fps, width, height, old = original(film)
    files = frames_of(folder)
    assert len(files) == len(old), "%s: %d frames, want %d" % (film, len(files), len(old))
    write_pack(os.path.join(FILMS_NY, film + ".hdfilm"), [webp(cv2.imread(path, cv2.IMREAD_UNCHANGED), quality) for path in files],
               fps, width, height)


def theora_folder(film, folder, quality, keyframe=KEYFRAME):
    """The frames of a folder as a Theora film."""
    fps, width, height, old = original(film)
    files = frames_of(folder)
    want = len(old) - (1 if film in RING_FILMS else 0)
    assert len(files) == want, "%s: %d pictures, want %d" % (film, len(files), want)
    write_theora(film, (cv2.imread(path, cv2.IMREAD_COLOR) for path in files), quality, len(old), fps, width, height, keyframe)


def ships():
    for film in SHIP_FILMS:
        theora_folder(film, os.path.join(OUT, "ship_films", film), THEORA["ships"])


def globe():
    pack_folder("globe", os.path.join(OUT, "globe"), QUALITY["globe"])


def fire():
    pack_folder("manim1", os.path.join(OUT, "fire"), QUALITY["fire"])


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
            up.append((first * (1 - m) + img * m + 0.5).astype(np.uint8))
        fps, width, height, old = original(film)
        there_and_back = [up[round(10 - abs(20 * k / (len(old) - 1) - 10))] for k in range(len(old) - 1)]
        write_theora(film, there_and_back, THEORA["ranks"], len(old), fps, width, height)


def ends():
    """The end films. EXTRO1 goes round and ends on its first picture. EXTRO2 is played once, and from frame 727 the original
    holds one picture, not a pixel of it changed, to the end: so does this. The throne is packed better than the moving shots before it,
    as one looks at it for long."""
    theora_folder("extro1", os.path.join(OUT, "end", "extro1"), THEORA["extro1"])
    fps, width, height, old = original("extro2")
    folder = os.path.join(OUT, "end", "extro2")
    write_theora("extro2", (cv2.imread(os.path.join(folder, "%03d.png" % f), cv2.IMREAD_COLOR) for f in range(HELD + 1)), THEORA["extro2"],
                 len(old), fps, width, height, better=(THRONE, THEORA["throne"]))


def intro():
    """The intro: every frame its own picture."""
    theora_folder("intro", os.path.join(OUT, "intro_film", "intro"), THEORA["intro"])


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


def strip(film, picks, size, back=(40, 40, 40)):
    """The original's and the new film's frames at the picks (shares of the film), original above."""
    rows = []
    for which, frames in (("classic", [decode(b) for b in original(film)[3]]), ("ny", film_of(film)[3])):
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
