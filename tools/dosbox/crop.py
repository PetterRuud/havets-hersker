"""crop.py SHOT.png: the game area of a Retina DOSBox window shot as SHOTg.png, 960 x 720."""
import sys
from PIL import Image
for path in sys.argv[1:]:
    image = Image.open(path).convert("RGB")
    # The content runs x 116..2444, y 64..1808 in the window's 2x pixels.
    image.crop((116, 64, 2444, 1808)).resize((960, 720), Image.LANCZOS).save(path[:-4] + "g.png")
