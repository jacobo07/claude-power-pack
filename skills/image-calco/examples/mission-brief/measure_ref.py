"""Measure the Mission Brief reference from pixels: geometry, separators, surfaces, text colours."""
import sys
from collections import Counter
from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB")
W, H = img.size
px = img.load()
hexc = lambda c: "#%02x%02x%02x" % c
lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
print(f"size {W}x{H}")

def mode(box):
    x0, y0, x1, y1 = box
    return Counter(px[x, y] for x in range(x0, x1) for y in range(y0, y1)).most_common(3)

print("page bg", [(hexc(c), n) for c, n in mode((5, 5, 60, 60))])
print("card bg", [(hexc(c), n) for c, n in mode((600, 110, 800, 130))])

# Card outer edges: scan row y=500 and column x=700 for the card border transitions.
def scan(points):
    prev, out = None, []
    for p in points:
        c = px[p]
        if prev is not None and abs(lum(c) - lum(prev)) > 6:
            out.append((p, hexc(prev), hexc(c)))
        prev = c
    return out
print("row y=40..: horizontal edges at x=700 (first 6)", scan([(700, y) for y in range(0, 110)])[:6])
print("col scan y=560 x 0..200", scan([(x, 560) for x in range(0, 200)])[:6])
print("col scan y=560 x 1250..1448", scan([(x, 560) for x in range(1250, W)])[:6])

# Row separators: thin lines across the card; test x=1000 (empty meta column gap) for 1-2px lighter lines.
seps = []
for y in range(150, H - 20):
    row = [px[x, y] for x in range(330, 460)]  # label->value gutter, no text
    m = Counter(row).most_common(1)[0]
    if m[1] > 110:
        seps.append((y, hexc(m[0]), round(lum(m[0]), 1)))
base = lum(px[400, 120])
lines = [s for s in seps if s[2] > base + 4]
print("separator candidates (y, colour):", [(y, c) for y, c, _ in lines])

# Icon tiles: first row tile, find its box edges on y=248.
print("tile edges y=248", scan([(x, 248) for x in range(140, 230)]))
print("tile edges x=182", scan([(182, y) for y in range(215, 285)]))
# Button tiles
print("primary button x=300 edges", scan([(300, y) for y in range(915, 1010)]))
print("primary button colour", [(hexc(c), n) for c, n in mode((160, 940, 200, 950))])
print("secondary button colour", [(hexc(c), n) for c, n in mode((620, 940, 700, 950))])
print("secondary edges x=700", scan([(700, y) for y in range(915, 1010)]))
print("button edges y=965", scan([(x, 965) for x in range(140, 1310)])[:14])
# Chips
print("attention chip", [(hexc(c), n) for c, n in mode((400, 162, 410, 168))])
print("attention text/dot", [(hexc(c), n) for c, n in mode((415, 168, 425, 184))])
print("action card bg", [(hexc(c), n) for c, n in mode((900, 455, 1000, 465))])
print("action card edges x=900", scan([(900, y) for y in range(430, 530)]))
print("unlock chip edges y=570", scan([(x, 570) for x in range(470, 1110)])[:12])

def text_colours(box, top=4):
    x0, y0, x1, y1 = box
    c = Counter(px[x, y] for x in range(x0, x1) for y in range(y0, y1))
    bright = sorted(c.items(), key=lambda kv: -lum(kv[0]))[:top]
    return [(hexc(k), n) for k, n in bright]
print("title text", text_colours((243, 105, 470, 145)))
print("eyebrow text", text_colours((243, 78, 360, 92)))
print("label text", text_colours((232, 238, 300, 258)))
print("value text", text_colours((474, 238, 890, 258)))
print("meta text", text_colours((1170, 242, 1290, 258)))
print("freshness value text", text_colours((474, 857, 900, 876)))
print("updated text", text_colours((1130, 78, 1296, 94)))
print("stage label active", text_colours((1090, 172, 1165, 190)))
print("stage label done", text_colours((845, 172, 905, 190)))
print("stage connector", [(hexc(c), n) for c, n in mode((905, 143, 975, 147))])
print("stage connector future", [(hexc(c), n) for c, n in mode((1150, 143, 1240, 147))])
