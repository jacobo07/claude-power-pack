"""Ink extents (bright pixels) inside boxes: gives cap/x-height and text start/end per element."""
import sys
from PIL import Image

img = Image.open(sys.argv[1]).convert("L")
px = img.load()
BOXES = {
    "title 'Mission Brief'": (240, 95, 480, 150),
    "eyebrow 'SIDECAR BRIEF'": (240, 72, 400, 96),
    "label 'Objetivo'": (225, 232, 330, 266),
    "value 'Llevar Brand...'": (470, 232, 900, 266),
    "meta 'Meta del proyecto'": (1165, 238, 1300, 262),
    "chip 'Brand 001'": (285, 164, 370, 190),
    "action title 'Autorizar Shopify'": (568, 456, 740, 486),
    "action sub": (568, 486, 850, 510),
    "unlock chip text": (518, 560, 645, 582),
    "button 'Continuar mision'": (228, 950, 390, 982),
    "updated": (1125, 74, 1300, 96),
    "stage 'Validacion'": (1085, 170, 1170, 192),
    "label 2-line 'Trabajo delegable'": (228, 690, 400, 745),
}
thr = int(sys.argv[2]) if len(sys.argv) > 2 else 120
for name, (x0, y0, x1, y1) in BOXES.items():
    ys = [y for y in range(y0, y1) if any(px[x, y] > thr for x in range(x0, x1))]
    xs = [x for x in range(x0, x1) if any(px[x, y] > thr for y in range(y0, y1))]
    if ys:
        print(f"{name:34s} ink y {ys[0]}..{ys[-1]} (h={ys[-1]-ys[0]+1})  x {xs[0]}..{xs[-1]} (w={xs[-1]-xs[0]+1})")
    else:
        print(f"{name:34s} no ink >{thr}")
