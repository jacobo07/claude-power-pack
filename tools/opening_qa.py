#!/usr/bin/env python3
"""Measure a designed opening (loader, intro, pinned first scene) in headless Chromium (backlog D48-D17/D18/D19).

Promoted from the per-site scripts in vault/backlog/d48-fermento-qa/ (Regina Margherita "Fermento", 2026-11-30),
with every site-specific selector turned into an argument. Three lessons from that session are built in:

  D17  an aggregate A/B that surprises is decomposed into PHASES before guessing (`phases`, `--mark`)
  D18  on a real domain compare from HTML arrival, not from navigation start: HTML took 2.7 s in one live run and
       0.7 s in the next, so every time is also reported as `*_from_html` (minus the document's responseEnd)
  A1   the frame rate the page actually ran at is reported, because rAF-step easing runs at the display's rate

Subcommands. Serve the build over http(s), even locally (`python -m http.server`): over file:// the timings and
marks still work, but the waterfall comes back empty and "KB before release" means nothing (observed 2026-12-14).
  ab        --a URL --b URL --release JS [--n 5] [--profile phone,desktop]
            interleaved A,B,A,B runs so host noise hits both; medians of release, LCP (largest paint up to
            SETTLE_MS after the release) and KB before release
  phases    --url URL --release JS [--mark name=JS ...] [--n 5] [--profile desktop]
            when each mark first became true, when the opening released, frames per second
  waterfall --url URL --release JS [--profile phone]
            each resource that finished before the release, start -> end, KB

`--release` is a JS expression that is true once the opening has let go, e.g.
"!document.body.classList.contains('is-loading')". A mark is name=JS, e.g. "counter_48=document.querySelector('.n')
?.textContent==='48'". Every run uses an emulated network and CPU and a cold cache. Prints JSON with --json.
A value that was never observed (a mark that never came true, LCP the browser did not report, the size of a
cross-origin file without Timing-Allow-Origin) is None, never 0. fps counts frames from the first frame to the release.
Plane: headless Chromium on this machine with emulated network and CPU. It is not a field measurement (no RUM, no
real phone); say so wherever these numbers are reported.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from typing import Any

PROFILES: dict[str, dict[str, Any]] = {
    # the two profiles the Fermento measurements used (phone: 9 Mbps, 150 ms, 4x CPU; desktop: 40 Mbps, 30 ms)
    "phone": {"viewport": {"width": 390, "height": 844}, "mobile": True, "scale": 3, "cpu": 4,
              "net": {"latency": 150, "downloadThroughput": 9e6 / 8, "uploadThroughput": 1.5e6 / 8}},
    "desktop": {"viewport": {"width": 1456, "height": 840}, "mobile": False, "scale": 1, "cpu": 1,
                "net": {"latency": 30, "downloadThroughput": 40e6 / 8, "uploadThroughput": 10e6 / 8}},
}

# LCP is read this long after the release: on a designed opening the main content is hidden until the release, so
# the largest paint comes AFTER it and a read at the release would report the loader (review 1cf88e5c0, MEDIUM-3).
SETTLE_MS = 500

# Runs from document creation. Each predicate is compiled ONCE (a compile error is kept and the predicate stays
# false; recompiling per frame added main-thread work to the opening being timed). A predicate that throws at run time
# (its element is not parsed yet) reads false for that frame and its last error is kept, so one that throws on every
# frame (a typo) is reported instead of timing out silently. Times are performance.now(), from navigation start.
# `first` is the first frame: fps counts frames over first -> release, not over navigation -> release, which would
# fold DNS, TTFB and HTML transfer (no frames) into the denominator (review MEDIUM-2).
PROBE_JS = """(cfg) => {
  const m = (window.__oqa = { marks: {}, frames: 0, first: 0, release: 0, lcp: null, errors: {} });
  const compile = (key, src) => {
    try { return new Function('return (' + src + ')'); }
    catch (e) { m.errors[key] = 'does not compile: ' + String(e); return null; }
  };
  const run = (key, fn) => {
    if (!fn) return false;
    try { return !!fn(); } catch (e) { m.errors[key] = String(e); return false; }
  };
  const marks = Object.entries(cfg.marks).map(([k, src]) => [k, compile(k, src)]);
  const release = compile('release', cfg.release);
  try {
    new PerformanceObserver((l) => { for (const e of l.getEntries()) m.lcp = e.startTime; })
      .observe({ type: 'largest-contentful-paint', buffered: true });
  } catch (e) { m.errors.lcp = 'LCP observer unavailable: ' + String(e); }
  const tick = (now) => {
    if (!m.frames) m.first = performance.now();
    m.frames++;
    for (const [k, fn] of marks) if (!m.marks[k] && run(k, fn)) m.marks[k] = performance.now();
    if (run('release', release)) { m.release = performance.now(); return; }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}"""

# Sizes on the page's own clock, the same one the release uses (review MEDIUM-1: bytes summed from CDP events as
# Python happened to receive them included assets that finished after the release). A size the browser does not
# expose (cross-origin without Timing-Allow-Origin: transferSize and decodedBodySize both 0) is null, never 0.
ENTRIES_JS = """(release) => {
  const size = (e) => (e.transferSize === 0 && e.decodedBodySize === 0) ? null : e.transferSize / 1024;
  const nav = performance.getEntriesByType('navigation')[0];
  return { m: window.__oqa, html: nav ? nav.responseEnd : 0, html_kb: nav ? size(nav) : null,
           res: performance.getEntriesByType('resource').map(e => ({ name: e.name.split('/').pop() || e.name,
             start: e.startTime, end: e.responseEnd, kb: size(e) })).filter(x => x.end <= release) };
}"""


def _context(browser: Any, profile: str) -> tuple[Any, Any, Any]:
    p = PROFILES[profile]
    # bypass_csp: the probe compiles predicates with new Function, which a CSP without 'unsafe-eval' refuses
    ctx = browser.new_context(viewport=p["viewport"], is_mobile=p["mobile"], has_touch=p["mobile"],
                              device_scale_factor=p["scale"], bypass_csp=True)
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
    cdp.send("Network.emulateNetworkConditions", {"offline": False, **p["net"]})
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": p["cpu"]})
    return ctx, page, cdp


class OpeningTimeout(RuntimeError):
    """The release predicate never came true; carries the predicate errors seen, if any."""


def run_once(browser: Any, url: str, release: str, marks: dict[str, str], profile: str,
             timeout_ms: int = 90000) -> dict[str, Any]:
    """One cold load. Returns ms from navigation start and from HTML arrival, fps, LCP and KB before release."""
    ctx, page, _cdp = _context(browser, profile)
    page.add_init_script(script=f"({PROBE_JS})({json.dumps({'release': release, 'marks': marks})})")
    try:
        page.goto(url, wait_until="commit")
        try:
            page.wait_for_function("() => window.__oqa && window.__oqa.release > 0", timeout=timeout_ms, polling=50)
        except Exception as e:  # Playwright TimeoutError: name what the predicate said, then re-raise
            errs = page.evaluate("() => window.__oqa ? window.__oqa.errors : {}")
            raise OpeningTimeout(f"release never true after {timeout_ms} ms on {url} ({profile}); "
                                 f"predicate errors: {errs or 'none'}") from e
        page.wait_for_timeout(SETTLE_MS)   # entries are filtered by the page's release time, so waiting is safe
        rel = page.evaluate("() => window.__oqa.release")
        r = page.evaluate(ENTRIES_JS, rel)
    finally:
        ctx.close()
    m, html = r["m"], r["html"]
    sizes = [r["html_kb"]] + [x["kb"] for x in r["res"]]
    known = [s for s in sizes if s is not None]
    span = m["release"] - m["first"]
    out: dict[str, Any] = {
        "release_ms": round(m["release"]), "release_from_html_ms": round(m["release"] - html),
        "html_ms": round(html),
        "lcp_ms": round(m["lcp"]) if m["lcp"] is not None else None,      # largest paint up to SETTLE_MS after
        "kb_before_release": round(sum(known)) if known else None,        # a lower bound when some are unexposed
        "kb_unexposed_before_release": len(sizes) - len(known),
        "fps": round(m["frames"] / (span / 1000)) if span > 0 else None,
    }
    for k in marks:
        t = m["marks"].get(k)
        out[f"{k}_ms"] = round(t) if t else None                   # never reached: None, not 0
        out[f"{k}_from_html_ms"] = round(t - html) if t else None
    out["resources"] = sorted(({"name": x["name"], "start_ms": round(x["start"]), "end_ms": round(x["end"]),
                                "kb": round(x["kb"], 1) if x["kb"] is not None else None} for x in r["res"]),
                              key=lambda x: x["end_ms"])
    out["errors"] = m["errors"]
    return out


def _median(runs: list[dict[str, Any]], key: str) -> float | None:
    vals = [r[key] for r in runs if r.get(key) is not None]
    return statistics.median(vals) if vals else None


def summarize(runs: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [k for k in runs[0] if k.endswith("_ms") or k in ("fps", "kb_before_release")]
    s: dict[str, Any] = {k: _median(runs, k) for k in keys}
    s["kb_unexposed_before_release"] = max(r["kb_unexposed_before_release"] for r in runs)
    s["runs"] = len(runs)
    s["release_all_ms"] = [r["release_ms"] for r in runs]
    errs = {k: v for r in runs for k, v in r["errors"].items()}
    if errs:
        s["errors"] = errs
    return s


def parse_marks(pairs: list[str]) -> dict[str, str]:
    out = {}
    for p in pairs or []:
        name, sep, src = p.partition("=")
        if not sep or not name.strip() or not src.strip():
            raise SystemExit(f"--mark needs name=JS, got {p!r}")
        out[name.strip()] = src.strip()
    return out


def parse_profiles(spec: str) -> list[str]:
    names = [x.strip() for x in spec.split(",") if x.strip()]
    bad = [n for n in names if n not in PROFILES]
    if bad or not names:
        raise SystemExit(f"--profile must be from {sorted(PROFILES)}, got {spec!r}")
    return names


def cmd_ab(browser: Any, a: str, b: str, release: str, n: int, profiles: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for prof in profiles:
        ra, rb = [], []
        for _ in range(n):                                         # interleaved: A, B, A, B ...
            ra.append(run_once(browser, a, release, {}, prof))
            rb.append(run_once(browser, b, release, {}, prof))
        sa, sb = summarize(ra), summarize(rb)
        out[prof] = {"A": sa, "B": sb,
                     "delta_release_from_html_ms": sb["release_from_html_ms"] - sa["release_from_html_ms"]}
    return out


def cmd_phases(browser: Any, url: str, release: str, marks: dict[str, str], n: int, prof: str) -> dict[str, Any]:
    return {prof: summarize([run_once(browser, url, release, marks, prof) for _ in range(n)])}


def cmd_waterfall(browser: Any, url: str, release: str, prof: str) -> dict[str, Any]:
    r = run_once(browser, url, release, {}, prof)
    return {prof: {k: r[k] for k in ("html_ms", "release_ms", "release_from_html_ms", "kb_before_release",
                                          "kb_unexposed_before_release")}
            | {"resources": r["resources"]}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="opening_qa", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("ab", "phases", "waterfall"):
        s = sub.add_parser(name)
        s.add_argument("--release", required=True, help="JS expression, true once the opening has let go")
        s.add_argument("--json", action="store_true")
        if name == "ab":
            s.add_argument("--a", required=True)
            s.add_argument("--b", required=True)
        else:
            s.add_argument("--url", required=True)
        if name != "waterfall":
            s.add_argument("--n", type=int, default=5)
        if name == "phases":
            s.add_argument("--mark", action="append", default=[], help="name=JS; repeatable")
        s.add_argument("--profile", default={"ab": "phone,desktop", "phases": "desktop", "waterfall": "phone"}[name])
    args = ap.parse_args(argv)
    profiles = parse_profiles(args.profile)
    if args.cmd != "ab" and len(profiles) != 1:
        raise SystemExit("phases and waterfall take one --profile")
    if getattr(args, "n", 1) < 1:
        raise SystemExit("--n must be >= 1")
    marks = parse_marks(getattr(args, "mark", []))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            if args.cmd == "ab":
                res = cmd_ab(browser, args.a, args.b, args.release, args.n, profiles)
            elif args.cmd == "phases":
                res = cmd_phases(browser, args.url, args.release, marks, args.n, profiles[0])
            else:
                res = cmd_waterfall(browser, args.url, args.release, profiles[0])
        except OpeningTimeout as e:
            print(f"opening_qa: {e}", file=sys.stderr)
            return 2
        finally:
            browser.close()

    if args.json:
        print(json.dumps(res, indent=1))
        return 0
    for prof, body in res.items():
        if args.cmd == "ab":
            for side in ("A", "B"):
                s = body[side]
                print(f"{prof} {side}: release {s['release_ms']} ms ({s['release_from_html_ms']} from HTML), "
                      f"LCP {s['lcp_ms']} ms, {s['kb_before_release']} KB before release, {s['fps']} fps, "
                      f"runs {s['release_all_ms']}")
            print(f"{prof} B - A, from HTML: {body['delta_release_from_html_ms']:+} ms")
        elif args.cmd == "phases":
            print(prof + ": " + ", ".join(f"{k} {v}" for k, v in body.items() if k.endswith("_ms") or k == "fps"))
        else:
            print(f"{prof}: HTML {body['html_ms']} ms, release {body['release_ms']} ms "
                  f"({body['release_from_html_ms']} from HTML), {body['kb_before_release']} KB before release"
                  f" ({body['kb_unexposed_before_release']} with a size the browser does not expose)")
            for x in body["resources"]:
                print(f"  {x['start_ms']:>6} -> {x['end_ms']:>6} ms {'?' if x['kb'] is None else x['kb']:>5} KB  {x['name']}")
    print("plane: headless Chromium, emulated network and CPU; not a field measurement")
    return 0


if __name__ == "__main__":
    sys.exit(main())
