#!/usr/bin/env python3
"""Temporal QA of a served site: keyboard path, scroll sweep (horizontal overflow, console errors), reload, back-nav,
viewport change, video-blocked + slow network + reduced motion. Plane: whatever --base serves. One Chromium at a time.
Usage: temporal_qa.py --base http://localhost:3000 --out qa.json [--paths / /en] [--ignore TEXT ...] [--chrome PATH]
       temporal_qa.py --selftest   (positive and negative control on in-memory pages)
Exit 1 when any check fails."""
import argparse, functools, http.server, json, os, sys, tempfile, threading
from playwright.sync_api import sync_playwright

OVER = "document.documentElement.scrollWidth>document.documentElement.clientWidth+1"


def launch(p, a):
    kw = {"args": ["--no-sandbox"]}
    if a.chrome:
        kw["executable_path"] = a.chrome
    return p.chromium.launch(**kw)


def page_for(p, a, **ctx_kw):
    b = launch(p, a)
    pg = b.new_context(**{**dict(viewport={"width": 1440, "height": 900}), **ctx_kw}).new_page()
    errs = []
    ign = tuple(a.ignore or ())
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and not any(i in m.text for i in ign) else None)
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    return b, pg, errs


def check_path(p, a, path):
    url = a.base.rstrip("/") + path
    b, pg, errs = page_for(p, a)
    pg.goto(url, wait_until="load"); pg.wait_for_timeout(800)
    stops = []
    for _ in range(25):
        pg.keyboard.press("Tab")
        stops.append(pg.evaluate("""(()=>{const e=document.activeElement;if(!e||e===document.body)return null;
          const s=getComputedStyle(e);const r=e.getBoundingClientRect();
          return {tag:e.tagName,txt:(e.innerText||e.getAttribute('aria-label')||'').slice(0,30),
            ring:(s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>0)||s.boxShadow!=='none',size:r.width>0&&r.height>0}})()"""))
    real = [s for s in stops if s]
    r = {"tab_stops": len(real),
         "stops_without_ring": [s for s in real if not s["ring"]][:8],
         "stops_zero_size": [s for s in real if not s["size"]][:8]}
    h = pg.evaluate("document.documentElement.scrollHeight"); over = False
    for y in range(0, h, 600):
        pg.evaluate("window.scrollTo(0,%d)" % y); pg.wait_for_timeout(120)
        over = over or pg.evaluate(OVER)
    r["overflow_during_sweep"] = over
    pg.evaluate("window.scrollTo(0,1500)"); pg.reload(wait_until="load"); pg.wait_for_timeout(500)
    r["h1_after_reload"] = pg.evaluate("document.querySelectorAll('h1').length")
    pg.goto(a.base, wait_until="load"); pg.go_back(wait_until="load"); pg.wait_for_timeout(400)
    r["back_nav_url_ok"] = pg.url.rstrip("/") == url.rstrip("/")
    for w, hh in ((390, 844), (1440, 900)):
        pg.set_viewport_size({"width": w, "height": hh}); pg.wait_for_timeout(400)
        r["overflow_at_%d" % w] = pg.evaluate(OVER)
    r["console_errors"] = errs
    b.close()
    return r


def check_degraded(p, a):
    b, pg, errs = page_for(p, a, reduced_motion="reduce")
    pg.route("**/*.{mp4,webm}", lambda route: route.abort())
    cdp = pg.context.new_cdp_session(pg)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 400,
             "downloadThroughput": 50000, "uploadThroughput": 50000})
    pg.goto(a.base.rstrip("/") + a.paths[0], wait_until="domcontentloaded", timeout=60000); pg.wait_for_timeout(3000)
    r = {"h1_visible": pg.is_visible("h1"),
         "video_playing": pg.evaluate("[...document.querySelectorAll('video')].some(v=>!v.paused)"),
         "console_errors": [e for e in errs if "ERR_FAILED" not in e]}
    b.close()
    return r


def failures(res):
    out = []
    for path, r in res["paths"].items():
        for k in ("stops_without_ring", "stops_zero_size", "console_errors"):
            if r[k]:
                out.append(f"{path}: {k}")
        for k in ("overflow_during_sweep", "overflow_at_390", "overflow_at_1440"):
            if r[k]:
                out.append(f"{path}: {k}")
        if not r["tab_stops"]:
            out.append(f"{path}: no tab stops")
        if r["h1_after_reload"] != 1:
            out.append(f"{path}: h1_after_reload={r['h1_after_reload']}")
        if not r["back_nav_url_ok"]:
            out.append(f"{path}: back_nav")
    d = res["degraded"]
    if not d["h1_visible"]:
        out.append("degraded: h1 not visible")
    if d["video_playing"]:
        out.append("degraded: video playing under reduced motion")
    if d["console_errors"]:
        out.append("degraded: console_errors")
    return out


def run(a):
    with sync_playwright() as p:
        res = {"base": a.base, "paths": {x: check_path(p, a, x) for x in a.paths}, "degraded": check_degraded(p, a)}
    res["failures"] = failures(res)
    return res


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def selftest(a):
    good = '<link rel="icon" href="data:,"><h1>ok</h1><a href="#">link</a>'
    bad = ('<link rel="icon" href="data:,"><style>a{outline:none}</style><a href="#">link</a>'
           '<div style="width:3000px;height:10px"></div><script>console.error("boom")</script>')
    with tempfile.TemporaryDirectory() as d:
        for name, body in (("good.html", good), ("bad.html", bad)):
            with open(os.path.join(d, name), "w") as f:
                f.write("<!doctype html>" + body)
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=d))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        a.base = f"http://127.0.0.1:{srv.server_port}"
        a.paths = ["/good.html"]
        ok = run(a)["failures"]
        a.paths = ["/bad.html"]
        ko = " ".join(run(a)["failures"])
        srv.shutdown()
    missed = [k for k in ("stops_without_ring", "console_errors", "overflow", "h1_after_reload", "h1 not visible")
              if k not in ko]
    passed = not ok and not missed
    print("selftest", "PASS" if passed else f"FAIL good={ok} missed={missed}")
    return 0 if passed else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base"); ap.add_argument("--out"); ap.add_argument("--paths", nargs="+", default=["/"])
    ap.add_argument("--ignore", nargs="*", help="console error substrings to ignore (state why in the report)")
    ap.add_argument("--chrome", default=os.environ.get("CHROME_PATH")); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest(a)
    if not (a.base and a.out):
        ap.error("--base and --out are required")
    res = run(a)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print("\n".join(res["failures"]) or "no failures")
    return 1 if res["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
