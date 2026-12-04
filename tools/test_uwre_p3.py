#!/usr/bin/env python3
"""V-UWRE-ACQ/RB gates (Phase 3). Needs Playwright: python3 tools/uwre_pw_shim.py tools/test_uwre_p3.py (exit 0 = all pass).
A tiny page with a sentinel string is served locally, acquired twice (owned, and public_reference_study), rebuilt both ways."""
import functools
import http.server
import json
import os
import socket
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)
from modules.uwre import acquire_dna, dna as D, rebuild as RB, store  # noqa: E402
import uwre_rebuild as UR  # noqa: E402

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Zq9Title</title>
<style>body{margin:0;background:#f4f2ee;color:#16171a;font:16px Georgia,serif}
main{max-width:600px;margin:0 auto;padding:40px 20px}h1{font-size:40px;margin:0 0 16px}
.card{display:flex;gap:12px;background:#16171a;color:#f4f2ee;padding:16px;border-radius:8px}
.card p{flex:1;margin:0}@media (min-width:768px){main{max-width:900px}.card p{font-size:20px}}
.hero{height:60px;background-image:url(Zq9Bg.png)}.hero::before{content:"";display:block;height:10px;background-image:url(Zq9Pseudo.png)}</style></head>
<body><main><h1>Zq9Sentinel heading</h1><p>Body text with the sentinel Zq9Body inside it, long enough to wrap onto a second line at narrow widths.</p>
<div class="card"><p>First card Zq9Card</p><p>Second card</p></div><div class="hero"></div></main></body></html>"""

R = []


def check(n, c, d=""):
    R.append((n, bool(c), d))


def main():
    tmp = tempfile.mkdtemp(prefix="uwre-t3-")
    site, runs, outs = (os.path.join(tmp, x) for x in ("site", "runs", "out"))
    os.makedirs(site)
    open(os.path.join(site, "index.html"), "w").write(PAGE)
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site)
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/index.html" % port
    try:
        for rid, use in (("own", "owned"), ("ref", "public_reference_study")):
            run = store.Run.create(rid, {"kind": "url", "ref": url}, runs)
            acquire_dna.acquire(url, run, use, "test", settle_ms=500)
        # unit: the mask keeps length and whitespace, uses the full block
        check("V-UWRE-RB-01 mask keeps length and whitespace", RB.mask("ab c") == "██ █" and len(RB.mask("x y z")) == 5)
        own, ref = store.Run.open("own", runs), store.Run.open("ref", runs)
        o_rep = RB.rebuild(own, os.path.join(outs, "own"))
        r_rep = RB.rebuild(ref, os.path.join(outs, "ref"))
        o_site = open(os.path.join(outs, "own", "content", "site.js"), encoding="utf-8").read()
        r_site = open(os.path.join(outs, "ref", "content", "site.js"), encoding="utf-8").read()
        # sentinel present when owned, absent when withheld: the leak check can return both answers
        check("V-UWRE-RB-02 owned rebuild ships reference text", "Zq9Sentinel" in o_site and o_rep["reference_content_shipped"])
        check("V-UWRE-RB-03 withheld rebuild leaks no reference text",
              not any(t in r_site for t in ("Zq9Sentinel", "Zq9Body", "Zq9Card", "Zq9Title")) and not r_rep["reference_content_shipped"])
        check("V-UWRE-RB-04 withheld uses block characters and counts items",
              "█" in r_site and r_rep["withheld_text_runs"] >= 4 and r_rep["geometry_only"] is True
              and "GEOMETRY-ONLY" in r_rep["status"] and "not a finished site" in r_rep["status"])
        every = open(os.path.join(outs, "ref", "content", "site.js"), encoding="utf-8").read() + open(os.path.join(outs, "ref", "css", "main.css"), encoding="utf-8").read() \
            + open(os.path.join(outs, "ref", "js", "render.js"), encoding="utf-8").read() + open(os.path.join(outs, "ref", "rebuild-report.json"), encoding="utf-8").read()
        check("V-UWRE-RB-05 no fake-language filler in any output", "lorem" not in every.lower() and "ipsum" not in every.lower())
        d = ref.load_dna()
        check("V-UWRE-RB-06 DNA records each withheld item and still validates",
              D.validate(d)["ok"] and len(d["rebuild"]["withheld"]) == r_rep["withheld_items"]
              and all(w["label"] in ("text withheld for rights", "image withheld for rights") for w in d["rebuild"]["withheld"]))
        check("V-UWRE-RB-07 owned DNA rebuild record says nothing withheld", own.load_dna()["rebuild"]["withheld"] == [])
        check("V-UWRE-RB-08 no asset or font copied when rights withhold", r_rep["assets_copied"] == 0 and r_rep["font_faces"] == 0)
        # CSS url() images (review 2026-12-03): both poles, so the check can return either answer
        o_css = open(os.path.join(outs, "own", "css", "main.css"), encoding="utf-8").read()
        r_css = open(os.path.join(outs, "ref", "css", "main.css"), encoding="utf-8").read()
        check("V-UWRE-RB-13 owned rebuild keeps CSS background images", "Zq9Bg" in o_css and "Zq9Pseudo" in o_css)
        css_held = [w for w in ref.load_dna()["rebuild"]["withheld"] if "css" in str(w.get("what", ""))]
        check("V-UWRE-RB-14 withheld rebuild loads no CSS url() and counts each as a withheld image",
              "url(" not in r_css.lower() and not any(t in r_css for t in ("Zq9Bg", "Zq9Pseudo"))
              and len(css_held) >= 2 and r_rep["withheld_images"] >= 2, str(css_held))
        res, blind = UR.verify(own, os.path.join(outs, "own"))
        for w, r in res.items():
            check("V-UWRE-RB-09 owned rebuild matches heights at %s px" % w, r["page_height_original"] == r["page_height_rebuilt"], str(r))
            check("V-UWRE-RB-10 owned boxes within 2px >= 0.95 at %s px" % w, (r["boxes_within_2px"] or 0) >= 0.95, str(r))
            check("V-UWRE-RB-11 negative control is worse at %s px" % w,
                  r["boxes_within_2px_negative_control"] < r["boxes_within_2px"] and r["pixel_mad_negative_control"] > r["pixel_mad"], str(r))
        check("V-UWRE-RB-12 verification instrument not blind", not blind, str(blind))
    finally:
        srv.shutdown()
    bad = [r for r in R if not r[1]]
    for n, c, d in R:
        print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + d))
    print("%d/%d" % (len(R) - len(bad), len(R)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
