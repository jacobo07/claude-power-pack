"""V-CODE-* gates for modules/cdio/code_checks.py (D48-A1 and D48-A5, promoted by the Owner 2026-12-12).

The fixtures copy the exact lines of the Regina Margherita "Fermento" landing before and after its fixes (4c4de6f):
the loader counter eased per frame with no time basis, and the cut slices read getAttribute('src') once the hero sat
in a <picture>. The tree shape is the real one too: a Vite page whose only <script> is /src/main.js, which imports
the motion files, so a check that does not follow imports never sees the defect. Every check is driven from both
poles. Run: python tools/test_cdio_code_checks.py (exit 0 = all pass).
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.cdio import code_checks, taste  # noqa: E402

RESULTS = []


def ok(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("  %s %-44s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(detail)[:400]))


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title></head><body>
<section class="hero">%s</section>
<script type="module" src="/src/main.js"></script></body></html>"""
PICTURE = ('<picture><source srcset="/img/pizza.avif" type="image/avif">'
           '<img class="pz__whole" src="/img/pizza.webp" alt="pizza"></picture>')
PLAIN_IMG = '<img class="pz__whole" src="/img/pizza.webp" alt="pizza">'
MAIN = "import { loader } from './motion/loader.js';\nimport './motion/pizza.js';\nimport gsap from 'gsap';\nloader();\n"
LOADER_BAD = """export function loader() {
  const shown = { p: 0 };
  let t0 = performance.now();
  function frame() {
    const real = 100, cap = 48;
    shown.p += (Math.min(real, cap) - shown.p) * 0.12;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
"""
LOADER_FIXED = """export function loader() {
  const shown = { p: 0 };
  let last = performance.now();
  function frame(now) {
    const dt = (now - last) / 1000; last = now;
    shown.p += (48 - shown.p) * (1 - Math.exp(-7.6 * dt));
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
"""
FILM_TICK = """import gsap from 'gsap';
let speed = 0, raw = 0, prevRaw = 0;
function tick(_t, dt) {
  speed += (Math.abs(raw - prevRaw) / Math.max(0.008, dt / 1000) - speed) * 0.25;
  prevRaw = raw;
}
gsap.ticker.add(tick);
"""
PIZZA_BAD = "const whole = document.querySelector('.pz__whole');\nconst src = whole.getAttribute('src');\n"
PIZZA_FIXED = ("const whole = document.querySelector('.pz__whole');\n"
               "const src = whole.currentSrc || whole.getAttribute('src');\n"
               "document.querySelectorAll('img[data-src]').forEach((img) => { img.src = img.dataset.src; });\n")


def site(markup: str, loader: str, pizza: str, extra: dict | None = None) -> str:
    d = tempfile.mkdtemp(prefix="v-code-")
    files = {"index.html": PAGE % markup, "src/main.js": MAIN, "src/motion/loader.js": loader,
             "src/motion/pizza.js": pizza}
    files.update(extra or {})
    for rel, text in files.items():
        p = Path(d, rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return os.path.join(d, "index.html")


def verdict(page: str, cid: str):
    return next(v for v in code_checks.lint(page, site_root=os.path.dirname(page)) if v.criterion == cid)


def main() -> int:
    a1, a5 = "MOTION-FRAME-RATE-INDEPENDENT", "ASSET-CURRENTSRC"
    bad = site(PICTURE, LOADER_BAD, PIZZA_BAD)
    fixed = site(PICTURE, LOADER_FIXED, PIZZA_FIXED)

    v = verdict(bad, a1)
    ok("V-CODE-A1-FAILS-ON-FERMENTO-LOADER", v.status == "fail" and v.severity == "major"
       and "loader.js:6" in v.observed and "0.12" in v.observed, v)
    ok("V-CODE-A1-PASSES-TIME-SCALED", verdict(fixed, a1).status == "pass", verdict(fixed, a1))
    # the dt in the measured value does not excuse a literal smoothing step applied once per tick
    film = site(PICTURE, LOADER_FIXED, PIZZA_FIXED, {"src/motion/film.js": FILM_TICK,
                                                     "src/main.js": MAIN + "import './motion/film.js';\n"})
    fv = verdict(film, a1)
    ok("V-CODE-A1-LITERAL-K-WITH-DT", fv.status == "fail" and "film.js:4" in fv.observed, fv)
    # the same lerp in a file with no frame loop (a one-off reducer) is not a per-frame step
    once = site(PICTURE, LOADER_BAD.replace("requestAnimationFrame(frame);", "frame();"), PIZZA_FIXED)
    ok("V-CODE-A1-NEEDS-FRAME-LOOP", verdict(once, a1).status == "pass", verdict(once, a1))
    # the defect is only reachable through an import: the taste loader never read it, this one must
    ok("V-CODE-FOLLOWS-IMPORTS", "shown.p +=" not in taste.load(bad, os.path.dirname(bad)).js
       and "loader.js" in v.observed, taste.load(bad, os.path.dirname(bad)).js[:200])

    v5 = verdict(bad, a5)
    ok("V-CODE-A5-FAILS-ON-PICTURE-PLUS-SRC-READ", v5.status == "fail" and v5.severity == "minor"
       and "pizza.js:2" in v5.observed, v5)
    ok("V-CODE-A5-PASSES-CURRENTSRC-AND-DATASET", verdict(fixed, a5).status == "pass", verdict(fixed, a5))
    plain = site(PLAIN_IMG, LOADER_FIXED, PIZZA_BAD)
    ok("V-CODE-A5-NEEDS-SWAPPABLE-MARKUP", verdict(plain, a5).status == "pass", verdict(plain, a5))
    # markup built in script (JSX, template strings) counts as swappable too
    jsx = site(PLAIN_IMG, LOADER_FIXED, PIZZA_BAD + "const pic = `<picture><source srcset=\"a.avif\"></picture>`;\n")
    ok("V-CODE-A5-SWAPPABLE-IN-SCRIPT", verdict(jsx, a5).status == "fail", verdict(jsx, a5))

    # an import that climbs out of the site root is not read (same confinement as the taste loader)
    outside = tempfile.mkdtemp(prefix="v-code-out-")
    Path(outside, "evil.js").write_text(LOADER_BAD, encoding="utf-8")
    climb = site(PLAIN_IMG, LOADER_FIXED, PIZZA_FIXED,
                 {"src/main.js": MAIN + "import '../../%s/evil.js';\n" % os.path.basename(outside)})
    ok("V-CODE-CONFINED-TO-SITE-ROOT", verdict(climb, a1).status == "pass", verdict(climb, a1))

    # an app source file is linted directly, with its own imports
    app = Path(os.path.dirname(bad), "src", "motion", "loader.js")
    ok("V-CODE-LINTS-APP-SOURCE", next(x for x in code_checks.lint(str(app), site_root=os.path.dirname(bad))
                                       if x.criterion == a1).status == "fail")
    ok("V-CODE-EVERY-CHECK-EMITTED", sorted(x.criterion for x in code_checks.lint(fixed)) == sorted(code_checks.CHECKS))

    # --- review of the promotion (2026-12-12): one gate per finding, each failing-first against the first version
    # MEDIUM-1: the page and loader.js under one review reach the same loader: one verdict, one hit, not two
    u = [x for x in code_checks.lint_many([bad, str(app)]) if x.criterion == a1]
    ok("V-CODE-UNION-ONE-OBSERVATION", len(u) == 1 and u[0].observed.count("loader.js:6") == 1, u)
    # MEDIUM-2: a component passing props through, a script's own URL, a video: not an <img> the browser chose
    comp = site(PICTURE, LOADER_FIXED, PIZZA_FIXED, {"src/motion/pizza.js": (
        "export const Img = (props) => `<img src=\"${props.src}\" srcset=\"${props.srcSet}\">`;\n"
        "const me = document.currentScript.src;\nconst clip = video.src;\nconst own = this.src;\n")})
    ok("V-CODE-A5-ONLY-IMAGE-RECEIVERS", verdict(comp, a5).status == "pass", verdict(comp, a5))
    img_read = site(PICTURE, LOADER_FIXED, "const img = document.querySelector('img');\nfetch(img.src);\n")
    ok("V-CODE-A5-IMG-DOT-SRC-READ", verdict(img_read, a5).status == "fail" and "pizza.js:2" in verdict(img_read, a5).observed,
       verdict(img_read, a5))
    # MEDIUM-3: the default Vite TypeScript template names /src/main.ts
    ts = site(PICTURE, LOADER_BAD, PIZZA_FIXED, {"index.html": (PAGE % PICTURE).replace("main.js", "main.ts"),
                                                 "src/main.ts": MAIN})
    ok("V-CODE-FOLLOWS-TS-ENTRY", verdict(ts, a1).status == "fail", verdict(ts, a1))
    # LOW-1: semicolon-free and minified forms
    nosemi = site(PICTURE, LOADER_BAD.replace("* 0.12;", "* 0.12"), PIZZA_FIXED)
    mini = site(PICTURE, "export function loader(){let t=0;function f(){this.x+=(t-this.x)*.1,requestAnimationFrame(f)}}",
                PIZZA_FIXED)
    ok("V-CODE-A1-NO-SEMICOLON", verdict(nosemi, a1).status == "fail" and verdict(mini, a1).status == "fail",
       (verdict(nosemi, a1), verdict(mini, a1)))
    # LOW-2: a commented-out defect and a commented-out import are not read; a URL in a string survives
    commented = site(PICTURE, LOADER_FIXED + "// shown.p += (48 - shown.p) * 0.12;\n/*\n img.src\n*/\n",
                     "const u = 'http://x/a.png'; // import './dead.js'\n",
                     {"src/motion/dead.js": "const img = document.querySelector('img'); img.src;\n"})
    ok("V-CODE-COMMENTS-BLANKED", verdict(commented, a1).status == "pass" and verdict(commented, a5).status == "pass"
       and "http://x/a.png" in code_checks.strip_comments("const u = 'http://x/a.png'; // c"),
       (verdict(commented, a1), verdict(commented, a5)))
    # LOW-3: a page inside a repo whose scripts resolve from its own folder is read from there, not the repo root
    repo = tempfile.mkdtemp(prefix="v-code-repo-")
    Path(repo, ".git").mkdir()
    Path(repo, "app.js").write_text("// unrelated repo-root script\n", encoding="utf-8")
    sub = Path(repo, "sites", "a")
    (sub / "src").mkdir(parents=True)
    (sub / "index.html").write_text(PAGE % PICTURE, encoding="utf-8")
    (sub / "src" / "main.js").write_text(LOADER_BAD + "requestAnimationFrame(() => 0);\n", encoding="utf-8")
    ok("V-CODE-PAGE-FOLDER-FIRST", next(x for x in code_checks.lint(str(sub / "index.html"))
                                        if x.criterion == a1).status == "fail")
    # LOW-4: a scan cut at the file cap says so instead of reading as a clean pass
    cap, code_checks.MAX_FILES = code_checks.MAX_FILES, 1
    try:
        cut = verdict(fixed, a1)
    finally:
        code_checks.MAX_FILES = cap
    ok("V-CODE-CAP-REPORTED", "partial" in cut.observed, cut)
    # LOW-5: a label on another drive than the root does not crash
    ok("V-CODE-LABEL-OTHER-DRIVE", code_checks._label(r"D:\x\a.js", r"C:\site") == "D:/x/a.js")

    passed = sum(1 for _, c in RESULTS if c)
    print("V-CODE: %d passed, %d failed" % (passed, len(RESULTS) - passed))
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
