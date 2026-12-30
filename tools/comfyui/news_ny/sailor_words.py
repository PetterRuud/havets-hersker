"""Which picture of the small news board's films (Grafikk: ny) each frame shows in Swedish, Danish and
Finnish: src/data/sailor_words.json, read by FilmStrip.

The sailor says the news, and the other Nordic editions have ESCRD01..21 with their own voices, most of
them of another length. sailor_films.py made his films to the Norwegian voice, so in another language his
mouth would go on without a word and stop in the middle of one. His pictures are used again instead, in an
order made for that voice:

- the salute, or the hands on their way up to the mouth, as they are: no edition's voice begins before
  the hand is down (cabin) or up (deck);
- then for each frame the picture whose mouth is as open as that voice wants it (sailor_films.mouth_at),
  among those that go on well from the one before: the order that costs the least in all, by how far the
  mouth is off and how much the picture jumps;
- on the deck, the hands let down at the end as they are.

The frame counts are the editions' own films' (assets/{sv,da,fi}/video/*.smk, beside their sounds, put
there by tools/original_languages.gd and not tracked).

    PYTHON -I tools/comfyui/news_ny/sailor_words.py [OUT_DIR]     # and strips of OUT_DIR/<language>_<film>.png
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
OUT = ROOT / "src/data/sailor_words.json"
LANGUAGES = ("sv", "da", "fi")
RATE = 15
JUMP = 1.6  # what a jump between two pictures costs against a mouth that is off
HOLD = 0.02  # and showing one picture twice


def from_films():
    """GESTURES and mouth_at from sailor_films.py, whose other half needs Blender."""
    source = (HERE / "sailor_films.py").read_text()
    names = {}
    head = source[source.index("CABIN = {"):source.index("def voices()")]
    exec(head, names)
    mouth = source[source.index("def mouth_at"):source.index("def animate")]
    exec(mouth, names)
    return names["CABIN"], names["GESTURES"], names["mouth_at"]


def loudness(sound, count):
    """How loud each frame of a film's sound is, 0..1, as sailor_films.voices() has it."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(sound), "-ac", "1", "-ar", "24000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float64)
    step = 24000 // RATE
    loud = np.array([np.sqrt((a[i * step:(i + 1) * step] ** 2).mean()) if len(a[i * step:(i + 1) * step]) else 0.0 for i in range(count)])
    return np.clip(loud / max(1.0, np.percentile(loud, 96)), 0, 1)


def frame_count(smk):
    """A Smacker file's frames: the number after its size."""
    return struct.unpack_from("<I", smk.read_bytes()[:16], 12)[0]


def pictures(film):
    """The ny film's pictures, small and grey."""
    data = (ROOT / "assets_hd/video/ny" / (film + ".hdfilm")).read_bytes()
    count = struct.unpack_from("<I", data, 4)[0]
    offsets = struct.unpack_from("<%dI" % (count + 1), data, 20)
    out = []
    for a in offsets[:-1]:
        # A picture's length is the WebP's own: one that is shown again is in the pack once (films_ny/pack.py).
        im = cv2.imdecode(np.frombuffer(data, np.uint8, struct.unpack_from("<I", data, a + 4)[0] + 8, a), cv2.IMREAD_COLOR)
        out.append(cv2.resize(im, (120, 80), interpolation=cv2.INTER_AREA).astype(np.float32))
    return out


def order(film, count, voice, cabin, gestures, mouth_at, own_voice, shown):
    """The picture for each of count frames."""
    own, up0, up1, down0, down1 = gestures[film]
    want = [mouth_at(voice, f) for f in range(count)]
    has = [mouth_at(own_voice, f) for f in range(own)]
    # What is as it is at the start and the end, and the pictures between that are chosen from.
    start, tail = (down1 + 1, 0) if film in cabin else (up1 + 1, own - down0)
    pool = list(range(down1 + 1, own)) if film in cabin else list(range(up1 + 1, down0))
    apart = np.array([[np.abs(shown[a] - shown[b]).mean() for b in range(own)] for a in range(own)])
    usual = float(np.median([apart[i][i + 1] for i in pool[:-1]]))
    jump = np.maximum(0.0, apart / usual - 1.0)
    middle = list(range(start, count - tail))
    cost = np.array([jump[start - 1][p] * JUMP * 0.1 + abs(has[p] - want[middle[0]]) for p in pool])
    back = []
    step = JUMP * 0.1 * jump[np.ix_(pool, pool)] + np.eye(len(pool)) * HOLD
    for f in middle[1:]:
        total = cost[:, None] + step
        best = total.argmin(axis=0)
        back.append(best)
        cost = total.min(axis=0) + np.array([abs(has[p] - want[f]) for p in pool])
    if tail:
        cost = cost + np.array([jump[p][down0] * JUMP * 0.1 for p in pool])
    at = int(cost.argmin())
    chosen = [at]
    for best in reversed(back):
        at = int(best[at])
        chosen.append(at)
    out = list(range(start)) + [pool[i] for i in reversed(chosen)] + list(range(own - tail, own))
    assert len(out) == count, (film, len(out), count)
    off = float(np.mean([abs(has[out[f]] - want[f]) for f in middle]))
    plain = float(np.mean([abs(has[min(f, own - 1)] - want[f]) for f in middle]))
    leaps = float(np.mean([jump[a][b] for a, b in zip(out[start - 1:count - tail], out[start:count - tail])]))
    return out, off, plain, leaps


def main():
    cabin, gestures, mouth_at = from_films()
    voices = json.loads((HERE / "voices.json").read_text())
    strips = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    table = {language: {} for language in LANGUAGES}
    for film in gestures:
        shown = pictures(film)
        for language in LANGUAGES:
            at = ROOT / "assets" / language / "video"
            count = frame_count(at / (film + ".smk"))
            voice = loudness(at / (film + ".mp3"), count)
            table[language][film], off, plain, leaps = order(film, count, voice, cabin, gestures, mouth_at, voices[film], shown)
            print(film, language, "%d frames of %d: the mouth off by %.2f (%.2f as it was), jumps %.2f" % (count, gestures[film][0], off, plain, leaps))
            if strips:
                strips.mkdir(parents=True, exist_ok=True)
                rows = [np.hstack([shown[p] for p in (table[language][film][i:i + 12] + [0] * 12)[:12]]) for i in range(0, count, 12)]
                cv2.imwrite(str(strips / ("%s_%s.png" % (language, film))), np.vstack(rows).astype(np.uint8))
    lines = ",\n".join('\t"%s": {\n%s\n\t}' % (language, ",\n".join('\t\t"%s": %s' % (film, json.dumps(films[film], separators=(",", ":"))) for film in sorted(films)))
                       for language, films in table.items())
    OUT.write_text("{\n" + lines + "\n}\n")


if __name__ == "__main__":
    main()
