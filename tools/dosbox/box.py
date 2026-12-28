"""box.py SHOTg.png: finds a question box (Q) or a single tick (T) on a 960 x 720 crop by its
green tick, and prints the kind and the tick's and the cross's game pixels; N for none."""
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
px = im.load()
W, H = im.size
pts = []
for x in range(180, 900, 2):
    for y in range(165, 690, 2):
        r, g, b = px[x, y]
        if g > 120 and g > r + 40 and g > b + 40:
            pts.append((x, y))
if len(pts) < 12:
    print("N")
    sys.exit()
xs = sorted(p[0] for p in pts)
ys = sorted(p[1] for p in pts)
cx, cy = xs[len(xs) // 2], ys[len(ys) // 2]
red = 0
for x in range(cx + 25, cx + 80, 2):
    for y in range(cy - 15, cy + 15, 2):
        if x < W:
            r, g, b = px[x, y]
            if r > 140 and r > g + 60 and r > b + 60:
                red += 1
print("Q" if red > 3 else "T", int(cx / 1.5), int(cy / 1.5), int((cx + 50) / 1.5), int(cy / 1.5))
