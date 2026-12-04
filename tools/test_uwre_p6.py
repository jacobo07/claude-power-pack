#!/usr/bin/env python3
"""V-UWRE-TPL / LIB gates (Phase 6). Needs Playwright: python3 tools/uwre_pw_shim.py tools/test_uwre_p6.py (exit 0 = all pass).
A tiny page with sentinel strings is served locally, acquired as owned and as public_reference_study, rebuilt, re-skinned, its
components registered in a library, and a second brand composed from the library directory alone (the run directories are moved away first)."""
import functools
import http.server
import json
import os
import shutil
import socket
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)
from modules.uwre import acquire_dna, component as C, library as L, rebuild as RB, store, template as T  # noqa: E402

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Zq9Title</title>
<style>body{margin:0;background:rgb(244, 242, 238);color:rgb(22, 23, 26);font:16px Georgia,serif}
main{max-width:600px;margin:0 auto;padding:40px 20px}h1{font-size:40px;margin:0 0 16px}
.card{display:flex;gap:12px;background:rgb(22, 23, 26);color:rgb(244, 242, 238);padding:16px;border-radius:8px}
.card p{flex:1;margin:0}</style></head>
<body><main><h1>Zq9Sentinel heading</h1><p>Body text with the sentinel Zq9Body inside it.</p>
<div class="card"><p>First card Zq9Card</p><p>Second card</p></div></main></body></html>"""

R = []


def check(n, c, d=""):
    R.append((n, bool(c), d))


def render(path, width=800):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 700})
        pg.goto("file://" + os.path.abspath(path))
        pg.wait_for_timeout(300)
        out = pg.evaluate("""() => ({text: document.body.innerText, bg: getComputedStyle(document.documentElement).backgroundColor,
            bodyBg: getComputedStyle(document.body).backgroundColor, color: getComputedStyle(document.body).color,
            blocks: [...document.body.querySelectorAll('*')].filter(e => e.getBoundingClientRect().height > 0).length})""")
        b.close()
    return out


def main():
    tmp = tempfile.mkdtemp(prefix="uwre-t6-")
    site, runs, outs, lib, away = (os.path.join(tmp, x) for x in ("site", "runs", "out", "lib", "away"))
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
        own, ref = store.Run.open("own", runs), store.Run.open("ref", runs)
        RB.rebuild(own, os.path.join(outs, "own"))
        base = os.path.join(outs, "own")

        # --- UWRE-19: split and re-skin
        sp = T.split_report(base)
        check("V-UWRE-TPL-01 HTML is a content-free shell and text lives in site.js", sp["ok"], str(sp))
        site_before = T.load_site(base)
        tok = sorted(site_before["tokens"])
        check("V-UWRE-TPL-02 template exposes colour tokens", len(tok) >= 2, str(tok))
        new_tokens = {tok[0]: "rgb(10, 80, 40)", tok[1]: "rgb(250, 230, 120)"}
        rs = T.reskin(base, os.path.join(outs, "skin"), tokens=new_tokens,
                      text_map={"Zq9Sentinel heading": "Brand B heading", "Second card": "Brand B card two"}, title="Brand B")
        check("V-UWRE-TPL-03 re-skin leaves structure files byte-identical",
              rs["structure_unchanged"] and rs["structure_sha256"] == T.structure_hashes(base) == T.structure_hashes(os.path.join(outs, "skin")), str(rs))
        # the instrument can answer the other way: a drill that edits main.css must be seen
        drill = os.path.join(outs, "drill")
        shutil.copytree(base, drill)
        open(os.path.join(drill, "css", "main.css"), "a").write("\n/* drill */\n")
        check("V-UWRE-TPL-04 structure-hash instrument notices a css edit (negative control)",
              T.structure_hashes(drill) != T.structure_hashes(base))
        o, k = render(os.path.join(base, "index.html")), render(os.path.join(outs, "skin", "index.html"))
        check("V-UWRE-TPL-05 re-skinned page renders new text and not the replaced text",
              "Brand B heading" in k["text"] and "Brand B card two" in k["text"] and "Zq9Sentinel" not in k["text"] and "Zq9Sentinel" in o["text"],
              str(k["text"][:120]))
        check("V-UWRE-TPL-06 re-skinned page renders different colours; element count unchanged",
              (k["bodyBg"], k["bg"], k["color"]) != (o["bodyBg"], o["bg"], o["color"]) and k["blocks"] == o["blocks"], "%s vs %s" % (k, o))
        for bad_t, bad_x in (({"nope": "rgb(0,0,0)"}, None), (None, {"text that is not there": "x"}), (None, {"Second card": "  "})):
            try:
                T.reskin(base, os.path.join(outs, "bad%d" % len(os.listdir(outs))), tokens=bad_t, text_map=bad_x)
                refused = False
            except T.TemplateRefused:
                refused = True
            check("V-UWRE-TPL-07 re-skin refuses unknown token / absent text / empty replacement (%s)" % (list(bad_t or bad_x)[0]), refused)

        # --- UWRE-20: library
        cards = C.extract(own, "div", os.path.join(outs, "c_card"))
        head = C.extract(own, "h1", os.path.join(outs, "c_head"))
        ghost = C.extract(ref, "div", os.path.join(outs, "c_ghost"))
        e1, e2, e3 = (L.register(lib, os.path.join(outs, d)) for d in ("c_card", "c_head", "c_ghost"))
        check("V-UWRE-LIB-01 entries carry provenance, licence and hashes",
              all(e["provenance"]["source_run"] and e["licence"]["allowed_use"] and len(e["sha256"]) == 3 for e in (e1, e2, e3))
              and e1["licence"]["allowed_use"] == "owned" and e3["licence"]["allowed_use"] == "public_reference_study", str(e1))
        check("V-UWRE-LIB-02 rights-withheld component is flagged geometry-only", e3["geometry_only"] and e3["withheld_text_runs"] >= 2 and not e1["geometry_only"])
        check("V-UWRE-LIB-03 library verifies intact", L.verify(lib) == [])
        broken = os.path.join(outs, "broken")
        os.makedirs(os.path.join(broken, "component"))
        open(os.path.join(broken, "component", "fragment.html"), "w").write("<div></div>")
        try:
            L.register(lib, broken)
            r = False
        except L.LibraryRefused:
            r = True
        check("V-UWRE-LIB-04 register refuses an incomplete component", r)

        # second brand from the library alone: move the runs and the source site away first
        shutil.move(runs, away)
        srv.shutdown()
        spec = {"brand": {"name": "Brand Two", "palette": {"rgb(22, 23, 26)": "rgb(0, 60, 120)"}, "page_background": "rgb(255, 250, 240)", "page_color": "rgb(0, 30, 60)"},
                "sections": [{"component": e2["id"], "texts": ["Second brand headline"]},
                             {"component": e1["id"], "texts": ["Brand Two card one", "Brand Two card two"]}]}
        rep = L.compose(lib, spec, os.path.join(outs, "brand2"))
        page = open(os.path.join(outs, "brand2", "index.html"), encoding="utf-8").read()
        css = open(os.path.join(outs, "brand2", "components.css"), encoding="utf-8").read()
        check("V-UWRE-LIB-05 second brand built from the library alone (runs moved away)",
              rep["reads_only_library"] and not os.path.exists(runs) and "Second brand headline" in page and "Brand Two card two" in page)
        check("V-UWRE-LIB-06 no reference text in the second brand", not any(t in page + css for t in ("Zq9Sentinel", "Zq9Card", "Zq9Body", "Zq9Title", "Second card")))
        check("V-UWRE-LIB-07 palette swap applied", "rgb(0, 60, 120)" in css and "rgb(22, 23, 26)" not in css)
        check("V-UWRE-LIB-08 manifest repeats provenance and licence per section",
              len(rep["sources"]) == 2 and all(m["source_run"] == "own" and m["licence"]["allowed_use"] == "owned" for m in rep["sources"]))
        v = render(os.path.join(outs, "brand2", "index.html"))
        check("V-UWRE-LIB-09 composed page renders with the brand copy and palette",
              "Second brand headline" in v["text"] and "Brand Two card one" in v["text"] and v["bodyBg"] == "rgb(255, 250, 240)", str(v))
        for name, sp2 in (("unknown component", {"brand": {"name": "x"}, "sections": [{"component": "uwre-c-nope", "texts": ["a"]}]}),
                          ("slot count mismatch", {"brand": {"name": "x"}, "sections": [{"component": e1["id"], "texts": ["only one"]}]}),
                          ("no brand name", {"brand": {}, "sections": [{"component": e2["id"], "texts": ["a"]}]})):
            try:
                L.compose(lib, sp2, os.path.join(outs, "bad_" + name.replace(" ", "_")))
                r = False
            except L.LibraryRefused:
                r = True
            check("V-UWRE-LIB-10 compose refuses: %s" % name, r)
        # geometry-only component: composing it needs real copy for every slot; the blocks never ship as brand copy
        g = L.compose(lib, {"brand": {"name": "Ghost Brand"}, "sections": [{"component": e3["id"], "texts": ["Ghost one", "Ghost two"]}]}, os.path.join(outs, "ghost"))
        gp = open(os.path.join(outs, "ghost", "index.html"), encoding="utf-8").read()
        check("V-UWRE-LIB-11 geometry-only source recomposed only with caller copy, noted in report",
              "█" not in gp and "Ghost one" in gp and "geometry-only" in g["note"] and g["sources"][0]["geometry_only_source"])
        # tamper: a changed file is noticed
        open(os.path.join(lib, e2["id"], "fragment.html"), "a").write(" ")
        check("V-UWRE-LIB-12 library integrity check notices a tampered file (negative control)", L.verify(lib) == ["%s/fragment.html" % e2["id"]])
        every = "".join(open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read() for dp, _, fs in os.walk(outs) for f in fs if f.endswith((".html", ".css", ".js", ".json")))
        check("V-UWRE-LIB-13 no fake-language filler anywhere", "lorem" not in every.lower() and "ipsum" not in every.lower())
    finally:
        try:
            srv.shutdown()
        except Exception:
            pass
    bad = [r for r in R if not r[1]]
    for n, c, d in R:
        print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + d))
    print("%d/%d" % (len(R) - len(bad), len(R)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
