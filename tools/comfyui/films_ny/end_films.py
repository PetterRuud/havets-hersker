"""The two end films for Grafikk: ny, rendered in Blender after the originals (issue 17).

    Blender -b -P tools/comfyui/films_ny/end_films.py -- OUTDIR [shots=cell,fleet] [frames=0,40 | every=10] [samples=N] [scale=2] [missing=1]

EXTRO1, under a loss and under another's win (640 x 480, 27 frames and the ring frame, round):
 cell      0..26    the prisoner on the floor of his cell by night, a torch burning on the wall

EXTRO2, the player's win (640 x 184 with tall pixels, so 640 x 368; 825 frames at 10 a second, the sound's 82.5 seconds):
 fleet     0..70    down an alley to the shore: guards run out, the fleet lies on the sea
 landing   71..131  the ship comes in before the town, the guard drawn up along the quay
 quay      132..222 she is hauled in and the gangway lowered; the prince stands at its head
 square    223..313 he walks over the square to his coach, the guard before the houses
 ride      314..364 in the coach, both hands on his cane, wood and meadow passing
 steps     365..471 from the coach over the gravel to the palace's steps
 doors     472..562 the doors open and he comes in, two guards behind him
 audience  563..693 up the red carpet; the king rises, comes down to him and kneels
 throne    694..824 the prince on the throne, the sword beside him; the win's words are written over it

writes OUTDIR/extro1/NNN.png and OUTDIR/extro2/NNN.png, NNN the film's own frame; ends() in pack.py makes the films of them.
Each shot is a function of end_cell.py, end_shore.py or end_palace.py that builds the place and gives back what sets it to a
frame. The people are Tripo's, made from words alone on 2026-12-30 (README, "The end films"), given bones by end_people.py.
"""
import importlib
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools/comfyui/missions_ny"), os.path.join(ROOT, "tools/comfyui/news_ny"), os.path.join(ROOT, "tools/blender"), os.path.join(ROOT, "tools/comfyui/icons/commands")]
import missions_fire as FI  # noqa: E402
import missions_scenes as M  # noqa: E402

TALL, WIDE = (640, 480), (640, 368)
SHOTS = {
    "cell": ("extro1", "end_cell", 0, 26, TALL),
    "fleet": ("extro2", "end_shore", 0, 70, WIDE),
    "landing": ("extro2", "end_shore", 71, 131, WIDE),
    "quay": ("extro2", "end_shore", 132, 222, WIDE),
    "square": ("extro2", "end_shore", 223, 313, WIDE),
    "ride": ("extro2", "end_palace", 314, 364, WIDE),
    "steps": ("extro2", "end_palace", 365, 471, WIDE),
    "doors": ("extro2", "end_palace", 472, 562, WIDE),
    "audience": ("extro2", "end_palace", 563, 693, WIDE),
    "throne": ("extro2", "end_palace", 694, 824, WIDE),
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, given = os.path.abspath(argv[0]), dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    only = [int(v) for v in given["frames"].split(",")] if "frames" in given else None
    os.environ["MISSIONS_SCALE"] = given.get("scale", "2")
    for shot in given.get("shots", ",".join(SHOTS)).split(","):
        film, place, first, last, size = SHOTS[shot]
        M.W, M.H = size
        M.reset()
        FI.LIVE.clear()
        FI.LIGHTS.clear()
        module = importlib.import_module(place)
        M.W, M.H = size                                   # the kits they take from set their own
        animate = getattr(module, shot)()
        folder = os.path.join(out, film)
        os.makedirs(folder, exist_ok=True)
        os.environ["MISSIONS_SAMPLES"] = given.get("samples", str(getattr(module, "SAMPLES", {}).get(shot, 96)))
        for f in range(first, last + 1):
            path = os.path.join(folder, "%03d.png" % f)
            if (only is not None and f not in only) or (only is None and (f - first) % int(given.get("every", 1))) or ("missing" in given and os.path.exists(path)):
                continue
            animate(f)
            bpy.context.scene.cycles.seed = 0
            bpy.context.scene.render.use_persistent_data = True
            M.render(path, 96, 2.0)
        for q in FI.LIVE:
            if os.path.exists(q[0].filepath):
                os.remove(q[0].filepath)


if __name__ == "__main__":
    main()
