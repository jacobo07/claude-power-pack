"""Pixel gate: measure the same named boxes (and optional row rules) in a reference and a candidate.

usage: gate_boxes.py REF CAND BOXES.json [--crop x0,y0,x1,y1] [--tol 2]
                     [--skip "name=reason" ...] [--rules x0,x1,y0,y1] [--self-test]

BOXES.json: {"name": [x0, y0, x1, y1, "ink"|"shape", threshold]} in REF image px (uncropped).
  ink   - pixels brighter than the window's top-left pixel by > threshold (text, glyphs)
  shape - pixels whose colour differs from that pixel by > threshold (fills, borders)
--crop   the reference region the candidate corresponds to (candidate px = ref px - crop origin)
--skip   a declared deviation: printed with its reason, never counted
--rules  a text-free band (x0,x1 in cropped px; y0,y1 range) whose bright scanlines are row rules
--self-test shifts the candidate by tol+1 px and requires the gate to fail (a gate that cannot fail
            proves nothing)
Exit 0 only when every non-skipped box and the rule list are within tol.
"""
import json
import sys
from PIL import Image, ImageChops


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def dist(a, b):
    return max(abs(a[i] - b[i]) for i in range(3))


def box(img, win, mode, t):
    W, H = img.size
    x0, y0, x1, y1 = max(0, win[0]), max(0, win[1]), min(W, win[2]), min(H, win[3])
    if x1 <= x0 or y1 <= y0:
        return None
    px = img.load()
    bg = px[x0, y0]
    hit = (lambda c: lum(c) - lum(bg) > t) if mode == "ink" else (lambda c: dist(c, bg) > t)
    xs, ys = [], []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if hit(px[x, y]):
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def rules(img, band):
    x0, x1, y0, y1 = band
    g = img.convert("L")
    px = g.load()
    W, H = g.size
    prof = [sum(px[x, y] for x in range(x0, x1)) / (x1 - x0) for y in range(H)]
    base = sorted(prof)[len(prof) // 2]
    return [y for y in range(max(1, y0), min(H - 1, y1))
            if prof[y] > base + 8 and prof[y] >= prof[y - 1] and prof[y] >= prof[y + 1]]


def gate(ref, cand, spec, crop, tol, skip, band, quiet=False):
    say = (lambda *a: None) if quiet else print
    ox, oy = crop[0], crop[1]
    fails = 0
    say(f"{'name':24s} {'ref (x0,y0,x1,y1)':24s} {'cand':24s} max|d|")
    for name, (x0, y0, x1, y1, mode, t) in spec.items():
        if name in skip:
            say(f"{name:24s} DEVIATION (not gated): {skip[name]}")
            continue
        win = (x0 - ox, y0 - oy, x1 - ox, y1 - oy)
        a, b = box(ref, win, mode, t), box(cand, win, mode, t)
        if a is None or b is None:
            say(f"{name:24s} {str(a):24s} {str(b):24s} MISSING")
            fails += 1
            continue
        d = max(abs(a[i] - b[i]) for i in range(4))
        fails += d > tol
        say(f"{name:24s} {str(a):24s} {str(b):24s} {d:4d} {'ok' if d <= tol else 'OFF'}")
    if band:
        ra, rb = rules(ref, band), rules(cand, band)
        say(f"rules ref  {ra}\nrules cand {rb}")
        if len(ra) != len(rb):
            say("RULE COUNT DIFFERS")
            fails += 1
        elif ra:
            worst = max(abs(p - q) for p, q in zip(ra, rb))
            say(f"rule worst |d| = {worst} {'ok' if worst <= tol else 'OFF'}")
            fails += worst > tol
    return fails


def main():
    ref = Image.open(sys.argv[1]).convert("RGB")
    cand = Image.open(sys.argv[2]).convert("RGB")
    spec = json.load(open(sys.argv[3], encoding="utf-8"))
    crop = tuple(int(v) for v in arg("--crop", "0,0,0,0").split(","))
    if crop[2] > crop[0]:
        ref = ref.crop(crop)
    tol = float(arg("--tol", "2"))
    skip = dict(s.split("=", 1) for i, s in enumerate(sys.argv) if sys.argv[i - 1] == "--skip")
    band = tuple(int(v) for v in arg("--rules").split(",")) if arg("--rules") else None
    print(f"ref {ref.size}  cand {cand.size}  tol {tol}")
    if "--self-test" in sys.argv:
        shift = int(tol) + 1
        moved = ImageChops.offset(cand, shift, shift)
        f = gate(ref, moved, spec, crop, tol, skip, band, quiet=True)
        print(f"SELF-TEST candidate shifted {shift}px -> OFF={f} {'(gate can fail)' if f else 'GATE IS BLIND'}")
        sys.exit(0 if f else 2)
    fails = gate(ref, cand, spec, crop, tol, skip, band)
    print(f"OFF={fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
