"""Row separators and vertical rhythm: mean brightness of each scanline over a text-free band."""
import sys
from PIL import Image

img = Image.open(sys.argv[1]).convert("L")
W, H = img.size
px = img.load()
x0, x1 = int(sys.argv[2]), int(sys.argv[3])
prof = [sum(px[x, y] for x in range(x0, x1)) / (x1 - x0) for y in range(H)]
base = sorted(prof)[len(prof) // 2]
print(f"band x={x0}..{x1} median={base:.1f}")
for y in range(1, H - 1):
    if prof[y] > base + 8 and prof[y] >= prof[y - 1] and prof[y] >= prof[y + 1]:
        print(y, round(prof[y], 1))
