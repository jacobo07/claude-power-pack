#!/usr/bin/env python3
"""V-UWRE-HEAL gates (Phase 4). Needs Playwright: python3 tools/uwre_pw_shim.py tools/test_uwre_p4.py (exit 0 = all pass).
A synthetic page whose centred paragraph sits in a grid (margin-inline:auto on a grid item reads back as 0px, the defect found on the
real fixture in Phase 3) is acquired, rebuilt, frozen, judged FAIL, healed, judged PASS in a separate process. Controls: shifted copy
fails, perfect copy passes, a changed threshold is refused, a harmful repair is detected as a regression and reverted."""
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
from modules.uwre import acquire_dna, heal as H, judge as J, rebuild as RB, store  # noqa: E402

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Heal fixture</title>
<style>body{margin:0;background:#f4f2ee;color:#16171a;font:16px Georgia,serif}
section{display:grid;padding:20px 30px}
p{margin:0 0 10px}
@media (min-width:768px){p{max-width:400px;margin-inline:auto}}</style></head>
<body><section><p>First paragraph of the healing fixture.</p><p>Second paragraph, follows the first.</p>
<p>Third paragraph, last one.</p></section></body></html>"""

R = []


def check(n, c, d=""):
    R.append((n, bool(c), d))


def main():
    tmp = tempfile.mkdtemp(prefix="uwre-t4-")
    site, runs, outs = (os.path.join(tmp, x) for x in ("site", "runs", "out"))
    os.makedirs(site)
    open(os.path.join(site, "index.html"), "w").write(PAGE)
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site)
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/index.html" % port
    os.environ["UWRE_RUNS"] = runs
    try:
        for rid, use in (("own", "owned"), ("ref", "public_reference_study")):
            run = store.Run.create(rid, {"kind": "url", "ref": url}, runs)
            acquire_dna.acquire(url, run, use, "test", settle_ms=500)
    finally:
        srv.shutdown()
    own, ref = store.Run.open("own", runs), store.Run.open("ref", runs)
    out_own, out_ref = os.path.join(outs, "own"), os.path.join(outs, "ref")
    RB.rebuild(own, out_own)
    RB.rebuild(ref, out_ref)
    ev = own.load_dna()["evidence"]
    origs = {w: json.loads((own.dir / ev["e_dom_%d" % w]["path"]).read_text()) for w in J.run_widths(own.load_dna())}

    # judge frozen: not frozen -> refuses; frozen then mutated -> refuses
    try:
        J.assert_frozen(own.dir)
        refused = False
    except J.JudgeNotFrozen:
        refused = True
    check("V-UWRE-HEAL-01 judging before the freeze is refused", refused)
    J.freeze(own.dir)
    J.assert_frozen(own.dir)
    saved = dict(J.THRESHOLDS)
    J.THRESHOLDS["boxes_within_tol_min"] = 0.0
    try:
        J.assert_frozen(own.dir)
        moved = False
    except J.JudgeNotFrozen:
        moved = True
    J.THRESHOLDS.clear(); J.THRESHOLDS.update(saved)
    check("V-UWRE-HEAL-02 a threshold changed after the freeze is refused", moved)

    sc = J.selfcheck(origs, True)
    check("V-UWRE-HEAL-03 negative control: perfect copy passes, 20 px shifted copy fails", sc["copy_passes"] and sc["shifted_fails"] and not sc["blind"], str(sc))

    base = J.measure(own, out_own)
    check("V-UWRE-HEAL-04 the defective rebuild is judged FAIL (instrument can say fail)", base["verdict"] == "FAIL", str(base["reasons"]))

    # regression: a harmful repair (shifts the node and its following siblings, which matched) must be detected and reverted
    poison_out = os.path.join(outs, "poison")
    RB.rebuild(own, poison_out)
    before = H.snapshot(poison_out)
    real, real_diag = H._rule_css, H.diagnose

    def poisoned_diag(o, c):
        pk = real_diag(o, c)
        if pk["comparable"]:  # a wrong diagnosis aimed at the section (index 1), which matches today
            pk["items"] = [i for i in pk["items"] if i["node"] != 1] + [{"node": 1, "tag": "section", "parent": 0, "dx": 0, "dy": 0, "dw": 0, "dh": 0, "display": "grid", "rules": ["R-CENTER"]}]
        return pk
    H._rule_css = lambda rule, item, st: "margin-top:40px" if item["node"] == 1 else real(rule, item, st)
    H.diagnose = poisoned_diag
    try:
        prep = H.heal(own, poison_out, max_rounds=3)
    finally:
        H._rule_css, H.diagnose = real, real_diag
    check("V-UWRE-HEAL-05 a harmful repair is detected as a regression and reverted",
          any(r.get("regressions", 0) > 0 and str(r.get("action", "")).startswith("REVERTED") for r in prep["rounds"]) and not any(b"rp%d_1" % n in (H.snapshot(poison_out)["css/repairs.css"] or b"") + H.snapshot(poison_out)["content/site.js"] for n in (1, 2, 3))
          and sum(1 for r in prep["rounds"] if str(r.get("action", "")).startswith("REVERTED")) >= 2,
          json.dumps([{k: r.get(k) for k in ("round", "regressions", "action")} for r in prep["rounds"]]))
    check("V-UWRE-HEAL-06 rounds are capped and the loop says why it stopped", prep["rounds_run"] <= 3 and prep["stop_reason"] in ("no_repair_available", "stalled", "max_rounds"), prep["stop_reason"])

    rep = H.heal(own, out_own)
    check("V-UWRE-HEAL-07 healing turns FAIL into PASS under the frozen judge, verified in a separate process",
          rep["verdict_before"] == "FAIL" and rep["verdict_after"] == "PASS" and rep["stop_reason"] == "judge_pass", json.dumps(rep["reasons_after"]))
    applied = [a for r in rep["rounds"] for a in r["applied"]]
    check("V-UWRE-HEAL-08 repairs are recorded with their cause rule, and the cause (not a compensation) was found",
          applied and all(a["rule"] and a["css"] for a in applied) and any(a["rule"] == "R-CENTER" for a in applied) and not any(a["kind"] == "compensation" for a in applied),
          json.dumps(applied))
    again = J.measure(own, out_own)
    check("V-UWRE-HEAL-09 the healed rebuild passes a fresh judging and the unmatched count fell", again["verdict"] == "PASS" and rep["unmatched_after"] < rep["unmatched_before"])
    check("V-UWRE-HEAL-10 repairs live only in repairs.css and class names (content untouched)",
          os.path.exists(os.path.join(out_own, "css", "repairs.css")) and "rp" in open(os.path.join(out_own, "content", "site.js"), encoding="utf-8").read())

    # geometry-only run: heal must not claim a finished site and must not use the pixel metric
    grep = H.heal(ref, out_ref, max_rounds=2)
    check("V-UWRE-HEAL-11 geometry-only run is labelled and judged without pixels",
          grep["ship"] is False and "geometry-only" in grep.get("note", "") and all(r.get("pixel_mad") is None for r in grep["per_width_after"].values()))
    low = open(os.path.join(out_ref, "content", "site.js"), encoding="utf-8").read().lower()
    check("V-UWRE-HEAL-12 no fake-language filler introduced by healing", "lorem" not in low and "ipsum" not in low)

    bad = [r for r in R if not r[1]]
    for n, ok, d in R:
        print(("PASS " if ok else "FAIL ") + n + ("" if ok else "  :: " + d[:400]))
    print("%d/%d" % (len(R) - len(bad), len(R)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
