"""Bounding boxes of named elements, image px and CSS px.

usage: measure_boxes.py IMAGE SPEC.json [--scale 1.25]
SPEC: {"name": [x0, y0, x1, y1, "ink"|"shape", threshold]}
  ink   - pixels brighter than the window's background by > threshold (text, glyphs)
  shape - pixels whose colour differs from the window's corner by > threshold (fills, borders)
"""
import json, sys
from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB")
spec = json.load(open(sys.argv[2], encoding="utf-8"))
scale = float(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 1.0
px = img.load()
lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
dist = lambda a, b: max(abs(a[i] - b[i]) for i in range(3))

for name, (x0, y0, x1, y1, mode, t) in spec.items():
    bg = px[x0, y0]
    hit = (lambda c: lum(c) - lum(bg) > t) if mode == "ink" else (lambda c: dist(c, bg) > t)
    xs, ys = [], []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if hit(px[x, y]):
                xs.append(x); ys.append(y)
    if not xs:
        print(f"{name:28s} NOTHING (bg {bg})")
        continue
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    w, h = bx1 - bx0 + 1, by1 - by0 + 1
    print(f"{name:28s} img x{bx0}-{bx1} y{by0}-{by1} {w}x{h}   css {w/scale:.1f}x{h/scale:.1f} @({(bx0)/scale:.1f},{by0/scale:.1f})")
