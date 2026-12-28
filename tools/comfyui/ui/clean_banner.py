"""The overhaul's parchment banner (assets/ui/ny/banner.png) from the user's art of 2026-12-08
(tools/comfyui/refs/banner_user.png), a title scroll drawn with mock text in it ("94.800", "London",
"1. Jan 1540"): the text is painted out. A pixel is text where it stands apart from the parchment
around it (the median over 31 px), inside the three text places; those are grown by a few pixels
and filled in from their surroundings (OpenCV's Telea inpainting), which the flat facets take well.

    PYTHON -I tools/comfyui/ui/clean_banner.py
"""
import cv2
import numpy as np

im = cv2.imread("tools/comfyui/refs/banner_user.png", cv2.IMREAD_UNCHANGED)
bgr, alpha = im[..., :3].copy(), im[..., 3]
smooth = cv2.medianBlur(bgr, 31).astype(np.int16)
apart = np.abs(bgr.astype(np.int16) - smooth).max(-1) > 14
places = np.zeros(alpha.shape, bool)
for x0, x1 in [(78, 228), (398, 624), (756, 952)]:
    places[48:132, x0:x1] = True
mask = (apart & places & (alpha > 250)).astype(np.uint8)
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
clean = cv2.inpaint(bgr, mask * 255, 9, cv2.INPAINT_TELEA)
cv2.imwrite("assets/ui/ny/banner.png", np.dstack([clean, alpha]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
print("painted out", int(mask.sum()), "px")
