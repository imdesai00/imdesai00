"""Turns a photo into the pixel grid the header draws (assets/portrait.txt).

Run once when you change your photo (needs Pillow and NumPy):
    python scripts/make_portrait.py path/to/photo.jpg LEFT,TOP,RIGHT,BOTTOM
The box is the part of the photo to keep, in pixels. Each digit in the output
is a contribution level from 0 (empty) to 4 (brightest green).
Also writes avatar.png, a square pixel-art version to use as your GitHub photo.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

COLS, ROWS = 40, 58
CELLS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]


def levels(img, box, cols, rows):
    c = img.crop(box).filter(ImageFilter.UnsharpMask(radius=2, percent=150))
    a = np.asarray(c.resize((cols, rows), Image.LANCZOS)).astype(float)
    yy, xx = np.mgrid[0:rows, 0:cols]
    cx, cy, rx, ry = cols * 0.6, rows * 0.5, cols * 0.5, rows * 0.55
    mask = np.clip(1.5 - np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2), 0, 1)
    a = a * mask                                   # fade out the background
    th = np.percentile(a[mask > 0.5], [50, 64, 78, 90])
    return np.digitize(a, th)


def avatar(lv, path, cell=12):
    rows, cols = lv.shape
    pad = cell * 2
    im = Image.new("RGB", (cols * cell + pad * 2, rows * cell + pad * 2), "#0d1117")
    d = ImageDraw.Draw(im)
    for y in range(rows):
        for x in range(cols):
            x0, y0 = pad + x * cell + 1, pad + y * cell + 1
            d.rounded_rectangle([x0, y0, x0 + cell - 3, y0 + cell - 3], 2, fill=CELLS[lv[y, x]])
    im.save(path)


if __name__ == "__main__":
    img = Image.open(sys.argv[1]).convert("L")
    box = tuple(int(v) for v in sys.argv[2].split(","))
    lv = levels(img, box, COLS, ROWS)
    with open("assets/portrait.txt", "w") as f:
        f.write("\n".join("".join(str(v) for v in row) for row in lv) + "\n")
    side = (ROWS - COLS) // 2                     # pad to a square for the avatar
    avatar(np.pad(lv, ((2, 2), (side + 2, ROWS - COLS - side + 2))), "avatar.png")
    print("wrote assets/portrait.txt and avatar.png")
