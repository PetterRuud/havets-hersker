"""The intro for Grafikk: ny, rendered in Blender after the original (issue 22), a shot at a time.

    Blender -b -P tools/comfyui/films_ny/intro_films.py -- OUTDIR [shots=morning] [frames=1182,1380 | every=10] [samples=N] [scale=2] [missing=1]

INTRO, 640 x 184 with tall pixels, so 640 x 368; 1537 frames at 12 a second. What is built so far:
 morning   1182..1536 the ships in grey mist; the eye rises, hills come up behind, and it goes to black

writes OUTDIR/intro/NNNN.png, NNNN the film's own frame. The rest of the shots, and what each waits for, are in the issue; what
the original shows and where its camera stands is in notes/ghidra/films.md ("INTRO"). The work is end_films.py's.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import end_films as E  # noqa: E402

E.SHOTS = {"morning": ("intro", "intro_sea", 1182, 1536, E.WIDE)}

if __name__ == "__main__":
    E.main()
