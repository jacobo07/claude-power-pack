"""Which device-pixel ratio was this reference rendered at?

usage: detect_scale.py IMAGE [--rule x0,x1,yc] [--rule-lum L]
                             [--lens L1,L2,...] [--grid 2] [--tokens t1,t2,...]

Two independent signals; trust the scale only when both agree.
  --rule      a horizontal 1px CSS rule: text-free band x0..x1, rule near row yc. Its integrated
              coverage (excess brightness summed over the scanlines / the rule's full contrast) is
              its rendered thickness in image px, which is ~= the scale. Resampled and blurred
              references still conserve the integral, which a peak or edge count does not.
  --rule-lum  the rule's own luminance (0-255) from the design token it should be, e.g. 39 for
              #272727. Without it the peak excess is used, which overstates thickness < 1 px wide.
  --lens      image-px lengths that were whole CSS px in the source (card width, button height,
              tile, row pitch, gaps). 6+ across different elements.
  --grid      the design system's spacing grid in CSS px (default 2). Image px are always integers,
              so "L/scale is an integer" is trivially true at scale 1; a grid (or --tokens) is the
              prior that makes the test discriminate.
  --tokens    known CSS values the lengths should land on (used instead of --grid).
  --cap       cap height (ink of a capital, no descender) of BODY text in image px; breaks the
              harmonic tie (1.25 vs 2.5) the length test cannot, via plausible font size.
On image-model references the rule integral also collects blur halo: read it as an upper bound.
A candidate scale is confirmed only by rendering at it and passing gate_boxes.py.
"""
import sys
from PIL import Image

SCALES = [1, 1.25, 1.5, 1.75, 2, 2.5, 3]


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def rule_thickness(img, x0, x1, yc, rule_lum):
    px = img.load()
    prof = [sum(px[x, y] for x in range(x0, x1)) / (x1 - x0) for y in range(yc - 6, yc + 7)]
    base = sorted(prof[:3] + prof[-3:])[3]
    excess = sum(max(0.0, p - base) for p in prof)
    delta = (rule_lum - base) if rule_lum is not None else max(p - base for p in prof)
    return excess / delta if delta > 0 else None, base


def length_scores(lens, grid, tokens):
    def off(v):
        if tokens:
            return min(abs(v - t) for t in tokens)
        return abs(v / grid - round(v / grid)) * grid
    return sorted((sum(off(L / s) for L in lens) / len(lens), s) for s in SCALES)


def main():
    img = Image.open(sys.argv[1]).convert("L")
    print(f"image {img.size[0]}x{img.size[1]}")
    if arg("--rule"):
        x0, x1, yc = (int(v) for v in arg("--rule").split(","))
        lum = float(arg("--rule-lum")) if arg("--rule-lum") else None
        t, base = rule_thickness(img, x0, x1, yc, lum)
        near = sorted(SCALES, key=lambda s: abs(s - t))[:2] if t else []
        print(f"rule thickness {t:.2f} img px (bg lum {base:.1f}) -> nearest scales {near}")
    if arg("--lens"):
        lens = [float(v) for v in arg("--lens").split(",")]
        tokens = [float(v) for v in arg("--tokens").split(",")] if arg("--tokens") else None
        scores = length_scores(lens, float(arg("--grid", "2")), tokens)
        prior = f"tokens {tokens}" if tokens else f"{arg('--grid', '2')}px grid"
        for err, s in scores:
            print(f"scale {s:<5} mean css distance to {prior} = {err:.2f}")
        (e1, s1), (e2, s2) = scores[0], scores[1]
        verdict = "clear" if e2 - e1 >= 0.15 else "WEAK - harmonics tie; use --cap"
        print(f"best {s1} ({e1:.2f}) vs {s2} ({e2:.2f}): {verdict}")
    if arg("--cap"):
        # Body text is 11-20 CSS px on any desktop UI; cap height is ~0.7 of the font size.
        cap = float(arg("--cap"))
        for s in SCALES:
            font = cap / s / 0.7
            print(f"scale {s:<5} body cap {cap:g} img px -> ~{font:.1f} css font "
                  f"{'plausible' if 11 <= font <= 20 else 'implausible'}")


if __name__ == "__main__":
    main()
