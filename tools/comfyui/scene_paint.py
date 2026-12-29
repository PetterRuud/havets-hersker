"""Pictures painted anew from our own rough scenes, for the papers (papers_ny/papers_paint.py), issue #93. The painter is
Tripo's banana_pro through the signed-in `tripo` command line tool, 15 credits a picture; the tasks are in tripo_made.json.
It is shown our own render, never the original, which the words describe. An answer already kept is skipped, so move it
away to have it anew. What the words taught is in tools/comfyui/README.md, "The papers' drawings, painted".
"""
import sys
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tripo_make  # noqa: E402

# The tool takes 1800 characters at most, prompt and style together.
STYLE = (
    " Style: a clean low-poly 3D render of flat, sharp-edged facets, no brush strokes, no grain, no photographic texture; the people well modelled, with natural "
    "proportions, joints and clothes, not mannequins. No text, no frame, no border."
)
ROUGH = "image[1] is only a rough block model of where things stand. Make the finished picture of it, everything modelled anew, nothing left of its blocks: "


def paint(name: str, prompt: str, shown: list[Path], out: Path, shots: Path, style: str = STYLE, aspect: str = "3:2") -> None:
    """Has the picture painted after what is shown (image[1], image[2]...) and keeps the answer as out, a JPEG; the
    answer as it came goes to shots."""
    if out.exists():
        print(name, "is there")
        return
    print(name, "prompt", len(prompt + style), flush=True)
    raw = shots / (name + "_answer.png")
    shots.mkdir(parents=True, exist_ok=True)
    args = ["generate", "image-to-image"] + [str(p) for p in shown] + ["--prompt", prompt + style, "--model", "banana_pro", "-p", "aspect_ratio=" + aspect, "-p", "size=2K"]
    tripo_make.note(name, "image", {**tripo_make.run(args, ".png", str(raw)), "model": "banana_pro"})
    out.parent.mkdir(exist_ok=True)
    img = cv2.imread(str(raw))
    print(name, img.shape)
    cv2.imwrite(str(out), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
