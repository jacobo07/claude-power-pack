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
    ok("V-PCO-KEY-HINTS-EQUAL", k(PAGE) == k(PAGE.replace('<img src', '<img  loading="lazy" decoding="async" src')
                                             .replace("<link rel", '<link rel="preload" href="mark.svg" as="image"><link rel')))
    for name, old, new in (("TEXT", "Team plan", "Crew plan"), ("ATTR", 'href="#pricing"', 'href="#plans"'),
                           ("INLINE-JS", "dataset.open='1'", "dataset.open='2'"), ("ASYNC", '<script src', '<script async src'),
                           ("SRC", 'src="mark.svg"', 'src="other.svg"'), ("ALT", "Waveform of", "Picture of")):
        ok("V-PCO-KEY-%s-DIFFERS" % name, k(PAGE) != k(PAGE.replace(old, new, 1)))
    ok("V-PCO-KEY-JS-SPACES-KEPT", k("<script>a  b</script>") != k("<script>a b</script>"))
    ok("V-PCO-OLD-ROW-REFUSED", perf_carry.decide(None, {"structure": "x"})[0] is False)
    hint = '<link rel="preload" as="image" href="mark.svg"%s>'
    ok("V-PCO-KEY-ONLOAD-DIFFERS", k(hint % ' onload="a()"') != k(hint % ' onload="b()"') and k(hint % ' onload="a()"') != k(""))
    ok("V-PCO-KEY-HINT-LINK-DROPPED", k(hint % "") == k(""))
    ok("V-PCO-KEY-NBSP-DIFFERS", k("<p>a&nbsp;b</p>") != k("<p>a b</p>") and k("<p>a \n b</p>") == k("<p>a b</p>"))


# name, page body, {file: bytes}, the file whose change must be seen. Every row was a false carry in a50bcff5b.
SEEN = [
    ("CSS-QUERY", '<link rel="stylesheet" href="s.css?v=3">', {"s.css": "a{}"}, "s.css"),
    ("CSS-UNQUOTED", "<link rel=stylesheet href=s.css>", {"s.css": "a{}"}, "s.css"),
    ("CSS-IMPORT", '<link rel="stylesheet" href="s.css">', {"s.css": '@import "deep/t.css";', "deep/t.css": "b{}"}, "deep/t.css"),
    ("CSS-INLINE-IMPORT", "<style>@import url(s.css);</style>", {"s.css": "a{}"}, "s.css"),
    ("CSS-ROOT-RELATIVE", '<link rel="stylesheet" href="/assets/s.css">', {"assets/s.css": "a{}"}, "assets/s.css"),
    ("JS-UNQUOTED", "<script src=a.js></script>", {"a.js": "1"}, "a.js"),
    ("JS-OUTSIDE-FOLDER", '<script src="js/a.js"></script>', {"js/a.js": "import '../../shared/ui.js'", "../shared/ui.js": "1"},
     "../shared/ui.js"),
    ("JS-FETCHED-DATA", "<script>fetch('data.json')</script>", {"data.json": "{}"}, "data.json"),
    ("IMG-SRCSET", '<img src="a.png" srcset="b.png 2x, c.png 3x">', {"a.png": "1", "b.png": "2", "c.png": "3"}, "c.png"),
    ("VIDEO", '<video poster="p.png"><source src="v.mp4"></video>', {"p.png": "1", "v.mp4": "2"}, "v.mp4"),
    # outside the project folder only the reference walk can see it (../shared has no package.json above it)
    ("OUT-CSS-MIN-IMPORT", '<link rel="stylesheet" href="../shared/s.css">',
     {"../shared/s.css": '@import"t.css";', "../shared/t.css": "a{}"}, "../shared/t.css"),
    ("OUT-DATA-ATTR", '<img src="a.png" data-src="../shared/b c.png">', {"a.png": "1", "../shared/b c.png": "2"}, "../shared/b c.png"),
    ("OUT-LONG-EXT", "<script>fetch('../shared/d.geojson')</script>", {"../shared/d.geojson": "{}"}, "../shared/d.geojson"),
    ("OUT-JSON-IMAGE", "<script>fetch('../shared/d.json')</script>",
     {"../shared/d.json": '{"i":"p.png"}', "../shared/p.png": "1"}, "../shared/p.png"),
    # inside it, the folder hash sees what no reference names
    ("TREE-JOINED-NAME", "<script>i.src='photos/'+n+'.jpg'</script>", {"photos/1.jpg": "1"}, "photos/1.jpg"),
    ("TREE-VUE-CHAIN", '<script src="a.js"></script>', {"a.js": "import './App.vue'", "App.vue": "x", "Modal.vue": "y"}, "Modal.vue"),
    ("TREE-SECOND-ROOT", '<link rel="stylesheet" href="/s.css">', {"s.css": "a{}", "public/s.css": "b{}"}, "public/s.css"),
    ("CSS-FONT", "<style>@font-face{src:url('f.woff2')}</style>", {"f.woff2": "1"}, "f.woff2"),
]
# a page that uses something that cannot be followed must refuse even when nothing changed
BLIND = [
    ("IMPORTMAP", '<script type="importmap">{"imports":{"ui":"./ui.js"}}</script>', {"ui.js": "1"}),
    ("BARE-IMPORT", "<script type=module>import 'ui'</script>", {}),
    ("COMPUTED-IMPORT", "<script>import(`./${x}.js`)</script>", {}),
    ("MISSING-CSS", '<link rel="stylesheet" href="/nowhere/s.css">', {}),
    ("IMPORT-AFTER-SLASH-REGEX", "<script>var r=/^x:\\/\\//;import(`./v/${n}.js`)</script>", {}),
    ("OUT-VUE", "<script>import('../shared/App.vue')</script>", {"../shared/App.vue": "x"}),
    ("IFRAME", '<iframe src="w.html"></iframe>', {"w.html": "x"}),
    ("SRCDOC", '<iframe srcdoc="<script src=a.js></script>"></iframe>', {"a.js": "1"}),
    ("BASE", '<base href="sub/">', {}),
]


def small(body: str, files: dict) -> str:
    d = Path(tempfile.mkdtemp(dir=_TMP), "site")
    for name, text in {"package.json": "{}", "index.html": body, **files}.items():
        p = d / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return str(d / "index.html")


def verdict(page: str, change=None) -> tuple:
    """decide() between the page before and after `change`, with equal stills: only the file evidence can refuse."""
    def ev() -> dict:
        return perf_carry.evidence(page, {"stills": ["s"], "local_files": perf_carry.local_files(page)}, [])
    old = ev()
    if change:
        change()
    return perf_carry.decide(old, ev())


def test_references() -> None:
    for name, body, files, target in SEEN:
        page = small(body, files)
        t = Path(os.path.dirname(page), target)
        ctrl = verdict(page)
        got = verdict(page, lambda: t.write_text("changed", encoding="utf-8"))
        ok("V-PCO-SEES-%s" % name, ctrl[0] is True and got[0] is False, (ctrl, got))
    for name, body, files in BLIND:
        got = verdict(small(body, files))
        ok("V-PCO-BLIND-%s-REFUSED" % name, got[0] is False and "compared" in got[1][0], got)
    got = verdict(small('<a href="other.html">x</a><link rel="canonical" href="/en/"><script src="https://cdn.test/a.js"></script>', {}))
    ok("V-PCO-LINKS-ARE-NOT-FILES", got[0] is True, got)


def test_site_wide_hint() -> None:
    """The common real edit: lazy loading added to every page. A sibling page's other changes still refuse."""
    page = small('<a href="b.html">b</a><img src="a.png">', {"a.png": "1", "b.html": '<img src="a.png"><p>Hi</p>'})
    b = Path(os.path.dirname(page), "b.html")
    got = verdict(page, lambda: b.write_text('<img loading="lazy" src="a.png"><p>Hi</p>', encoding="utf-8"))
    ok("V-PCO-SIBLING-HINT-CARRIES", got[0] is True, got)
    got = verdict(page, lambda: b.write_text('<img src="a.png"><p>Bye</p>', encoding="utf-8"))
    ok("V-PCO-SIBLING-TEXT-REFUSED", got[0] is False, got)
    cap, perf_carry.MAX_FILES = perf_carry.MAX_FILES, 1
    ok("V-PCO-HUGE-FOLDER-REFUSED", verdict(page)[0] is False)
    perf_carry.MAX_FILES = cap
    k = perf_carry.structure_key
    ok("V-PCO-KEY-INLINE-SPACE-DIFFERS", k("<b>Team</b> <i>plan</i>") != k("<b>Team</b><i>plan</i>"))


def test_twin_pages() -> None:
    """Same HTML bytes in two folders, different images: each keeps its own stills (review M1)."""
    a, b = project(), project()
    svg = Path(os.path.dirname(b), "mark.svg")
    svg.write_text(svg.read_text(encoding="utf-8").replace("#24594a", "#a03020"), encoding="utf-8")
    rec.render([a, b])
    ev = [rec.carry_evidence(dr.canon(p), dr.sha256(p))["stills"] for p in (a, b)]
    ok("V-PCO-TWIN-PAGES-OWN-STILLS", len(ev[0]) == len(ev[1]) > 0 and ev[0] != ev[1], ev)
    pngs = [set(r["pngs"]) for r in dr.read_rows("renders.jsonl") if r["file"] in (dr.canon(a), dr.canon(b))]
    ok("V-PCO-TWIN-PAGES-OWN-PNGS", len(pngs) == 2 and not pngs[0] & pngs[1])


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
    ev = dict(files={}, structure="s", stills=["a"], defects=["RENDER-CONSOLE-ERROR: one"])
    ok("V-PCO-DECIDE-CONTROL", perf_carry.decide(ev, ev)[0] is True)
    ok("V-PCO-STILLS-ALONE-REFUSE", perf_carry.decide(ev, dict(ev, stills=["b"]))[0] is False)
    ok("V-PCO-SECOND-ERROR-REFUSED", perf_carry.decide(ev, dict(ev, defects=["RENDER-CONSOLE-ERROR: one; two"]))[0] is False)
    ok("V-PCO-NO-FILE-EVIDENCE-REFUSED", perf_carry.decide(dict(ev, files=None), ev)[0] is False)
    rc, appr, _ = edited("min-height:44px", "min-height:60px", "site.css")
    ok("V-PCO-CSS-REFUSED", rc == 1 and not appr, (rc, appr))
    rc, _appr, _ = edited("#24594a", "#a03020", "mark.svg")
    ok("V-PCO-IMAGE-REFUSED", rc == 1)
    page = project()
    approve(page)
    css = Path(os.path.dirname(page), "site.css")
    css.write_text(css.read_text(encoding="utf-8") + "a:hover{color:red}", encoding="utf-8")
    ok("V-PCO-CHANGED-AFTER-RENDER-REFUSED", rec.carry([page]) == 1)


def main() -> int:
    try:
        test_key()
        test_references()
        test_site_wide_hint()
        test_twin_pages()
        test_end_to_end()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
    print("%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
