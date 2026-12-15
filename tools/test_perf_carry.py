#!/usr/bin/env python3
"""V-PCO-* -- an APPROVE carries over only to a provably perf-only edit (backlog D48-B12, Owner question 14).

Real renders in headless Chromium through the recorder's own `render`, `record` and `carry`; state dir is temp.
Run: python tools/test_perf_carry.py   (exit 0 = all pass)
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
_TMP = tempfile.mkdtemp(prefix="v-pco-")
os.environ["CPP_DESIGN_STATE_DIR"] = os.path.join(_TMP, "state")
from modules.cdio import design_route as dr, perf_carry  # noqa: E402
import design_review_record as rec  # noqa: E402

RESULTS: list = []
PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Tidewell</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="site.css"></head>
<body><header><h1>Action items from every meeting</h1>
<p>Upload a recording and get the decisions and owners back in a minute.</p>
<a href="#pricing">See pricing</a></header>
<section><h2>Features</h2><p>Speaker labels, owners and due dates.</p>
<img src="mark.svg" alt="Waveform of a recorded meeting" width="160" height="80"></section>
<section id="pricing"><h2>Pricing</h2><p>Team plan and Studio plan.</p>
<button id="b">Compare plans</button></section>
<script>document.getElementById('b').addEventListener('click',function(){this.dataset.open='1'})</script>
<script src="app.js"></script></body></html>
"""
VERDICTS = [{"criterion": c, "dimension": d, "status": "pass"} for c, d in
            [("hierarchy", "visual"), ("type-levels", "visual"), ("contrast", "visual"), ("primary-cta", "conversion"),
             ("task-clarity", "ux"), ("trust-signals", "trust"), ("spacing-system", "visual")]]


def ok(name: str, cond: bool, detail="") -> None:
    RESULTS.append(bool(cond))
    print("  %s %-34s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(detail)[:500]))


def project() -> str:
    d = tempfile.mkdtemp(dir=_TMP)
    for name, text in (("index.html", PAGE), ("site.css", "a,button{display:inline-block;min-height:44px;min-width:44px}"),
                       ("app.js", "window.ready=true;if(window.never)import('./lib.js');"), ("lib.js", "window.lib=1;"),
                       ("mark.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="80">'
                                    '<rect width="160" height="80" fill="#24594a"/></svg>')):
        Path(d, name).write_text(text, encoding="utf-8")
    return os.path.join(d, "index.html")


def approve(page: str) -> dict:
    rec.render([page])
    v = os.path.join(_TMP, "v.json")
    Path(v).write_text(json.dumps(VERDICTS), encoding="utf-8")
    return rec.record(v, [page])


def is_approved(page: str) -> bool:
    return dr.sha256(page) in dr.approved().get(dr.canon(page), set())


def edited(old: str, new: str, name: str = "index.html") -> tuple:
    """(exit code of carry, approved after?) for one edit made to a freshly approved project."""
    page = project()
    row = approve(page)
    if row["is_done"] is not True:
        raise SystemExit("fixture is not approvable: %s" % json.dumps(row)[:800])
    target = Path(os.path.dirname(page), name)
    text = target.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit("edit does not apply: %r" % old)
    target.write_text(text.replace(old, new, 1), encoding="utf-8")
    rec.render([page])
    return rec.carry([page]), is_approved(page), page


def test_key() -> None:
    k = perf_carry.structure_key
    ok("V-PCO-KEY-HINTS-EQUAL", k(PAGE) == k(PAGE.replace('<img src', '<!-- x --><img  loading="lazy" decoding="async" src')
                                             .replace("<link rel", '<link rel="preload" href="mark.svg" as="image"><link rel')))
    for name, old, new in (("TEXT", "Team plan", "Crew plan"), ("ATTR", 'href="#pricing"', 'href="#plans"'),
                           ("INLINE-JS", "dataset.open='1'", "dataset.open='2'"), ("ASYNC", '<script src', '<script async src'),
                           ("SRC", 'src="mark.svg"', 'src="other.svg"'), ("ALT", "Waveform of", "Picture of")):
        ok("V-PCO-KEY-%s-DIFFERS" % name, k(PAGE) != k(PAGE.replace(old, new, 1)))
    ok("V-PCO-KEY-JS-SPACES-KEPT", k("<script>a  b</script>") != k("<script>a b</script>"))
    ok("V-PCO-OLD-ROW-REFUSED", perf_carry.decide(None, {"structure": "x"}, {}, {})[0] is False)


def test_end_to_end() -> None:
    rc, appr, page = edited("<img src", '<img loading="eager" decoding="async" src')
    ok("V-PCO-HINT-EDIT-CARRIES", rc == 0 and appr, (rc, appr))
    Path(page).write_text(Path(page).read_text(encoding="utf-8").replace("<img ", '<img fetchpriority="high" ', 1),
                          encoding="utf-8")
    ok("V-PCO-UNRENDERED-REFUSED", rec.carry([page]) == 1 and not is_approved(page))
    rec.render([page])
    ok("V-PCO-SECOND-HINT-EDIT-CARRIES", rec.carry([page]) == 0 and is_approved(page))
    # the case that made this an Owner question: behaviour changes, every still stays identical
    rc, appr, page = edited("dataset.open='1'", "dataset.open='2'")
    c = dr.canon(page)
    first = [r for r in dr.read_rows("reviews.jsonl") if c in r["files"]][-1]["carry"][c]["stills"]
    ok("V-PCO-SAME-PIXELS-NEW-JS", first == rec.carry_evidence(c, dr.sha256(page))["stills"], "the drill needs equal stills")
    ok("V-PCO-INLINE-JS-REFUSED", rc == 1 and not appr, (rc, appr))
    rc, _appr, _ = edited("ready=true", "ready=false", "app.js")
    ok("V-PCO-LINKED-JS-REFUSED", rc == 1)
    rc, _appr, _ = edited("lib=1", "lib=2", "lib.js")
    ok("V-PCO-IMPORTED-JS-REFUSED", rc == 1)
    ev = dict(scripts={"unresolved /app.js": ""}, structure="s", stills=["a"], render_failed=[])
    ok("V-PCO-UNREAD-JS-REFUSED", perf_carry.decide(ev, ev, {}, {})[0] is False)
    ok("V-PCO-DECIDE-CONTROL", perf_carry.decide(dict(ev, scripts={}), dict(ev, scripts={}), {}, {})[0] is True)
    rc, appr, _ = edited("min-height:44px", "min-height:60px", "site.css")
    ok("V-PCO-CSS-REFUSED", rc == 1 and not appr, (rc, appr))
    rc, _appr, _ = edited("#24594a", "#a03020", "mark.svg")   # the HTML is untouched: only the stills can tell
    ok("V-PCO-PIXELS-REFUSED", rc == 1)


def main() -> int:
    try:
        test_key()
        test_end_to_end()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
    print("%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
