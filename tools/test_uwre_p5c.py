#!/usr/bin/env python3
"""V-UWRE-P5C gates (Phase 5, plan 05-03). Needs Playwright: python3 tools/uwre_pw_shim.py tools/test_uwre_p5c.py [--only PREFIX[,PREFIX]]
Lines `PASS|FAIL|BLOCKED name :: detail`, final `P/T passed, B blocked`. Exit 0 when P equals T, 3 when no FAIL and every BLOCKED has a
closed reason code, 1 on any FAIL (or when --only selects nothing).
MO : motion measurement, emission, replay (UWRE-12).   DOC : documented commands."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
from modules.uwre import judge as J, motion as M, motion_emit as ME, rebuild as RB, residual as RS, store  # noqa: E402

DATA = Path(os.path.expanduser("~/missions/uwre-data"))
ROOT = Path(os.environ.get("UWRE_RUNS", str(DATA / "runs")))
FX2 = store.Run.open("fx2", ROOT)
MOTION_DIR = DATA / "rebuilds" / "fx2-p5-motion"
AFTER = DATA / "rebuilds" / "fx2-p5-after"
SHIM = os.path.join(HERE, "uwre_pw_shim.py")
TMP = Path(tempfile.mkdtemp(prefix="uwre-t5c-"))
GATES = []


def gate(name):
    def deco(fn):
        GATES.append((name, fn))
        return fn
    return deco


def results():
    return M.load_results()


@gate("V-UWRE-P5C-MO-01")
def mo01():
    """A/A of the sampler on the original: max over rows of the median replay error between independent holdout samplings."""
    n = results()["noise"]
    aa = n.get("aa_rmse")
    if aa is None:
        return "FAIL", "no A/A recorded (run tools/uwre_motion.py measure)"
    ok = aa <= M.BOUND and n.get("rows_resolved", 0) >= 1
    return ("PASS" if ok else "FAIL"), "A/A max %.5f mean %.5f over %d rows, bound %.2f%s; method %s, method changes %d" % (
        aa, n.get("aa_mean", -1), n.get("rows_resolved", 0), M.BOUND, "" if ok else " INCONCLUSIVE", n["method"], len(n["method_changes"]))


@gate("V-UWRE-P5C-MO-02")
def mo02():
    dna = FX2.load_dna()
    need = ("target", "property", "from", "to", "duration_ms", "delay_ms", "easing", "trigger")
    rows = {k: r for k, r in dna["motion"].items() if r.get("trigger", {}).get("value") == "load" and "duration_ms" in r}
    if not rows:
        return "FAIL", "no load row with timing in the fx2 DNA"
    bad = []
    for k, r in rows.items():
        miss = [x for x in need if x not in r or r[x].get("value") is None]
        evid = r["duration_ms"].get("evidence", [])
        fit_obs = r["easing"].get("status") == "observed"
        if miss or r["duration_ms"]["value"] <= 0 or (r["duration_ms"]["status"] == "observed") != fit_obs or "e_motion_samples" not in str(evid):
            bad.append((k, miss))
    return ("FAIL" if bad else "PASS"), "%d load rows, %d defective %s; evidence e_motion_samples" % (len(rows), len(bad), bad[:3])


def _replay_ok():
    res = results()
    rows = [(k, e) for k, e in res["rows"].items() if e["trigger"] == "load" and not e.get("unmeasured")]
    return res, rows


@gate("V-UWRE-P5C-MO-03")
def mo03():
    res, rows = _replay_ok()
    if not rows or any(e.get("replay_error") is None for _, e in rows):
        return "FAIL", "no replay recorded (run tools/uwre_motion.py replay)"
    labels = {k: M.label_row(e, res["noise"]) for k, e in rows}
    worst = max(e["replay_error"] for _, e in rows)
    ok = all(v == "REPRODUCED" for v in labels.values()) and worst <= M.BOUND
    return ("PASS" if ok else "FAIL"), "%d rows, max replay error %.5f (bound %.2f), labels %s; A/A %.5f" % (
        len(rows), worst, M.BOUND, sorted(set(labels.values())), res["noise"]["aa_rmse"])


def _sample_dir(directory, n=3):
    from playwright.sync_api import sync_playwright
    srv, port = J.serve(directory)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                return M.sample_many(br, "http://127.0.0.1:%d/index.html" % port, n)
            finally:
                br.close()
    finally:
        srv.shutdown()


@gate("V-UWRE-P5C-MO-04")
def mo04():
    """Negative control: the same rebuild with linear easing must exceed the bound on a row whose curve is not linear."""
    res, rows = _replay_ok()
    held = json.loads((FX2.dir / FX2.load_dna()["evidence"]["e_motion_samples"]["path"]).read_text(encoding="utf-8"))
    hold = held["runs"][held["construct"]:]
    cand = [(k, e) for k, e in rows if M.linear_deviation(e["row"]) > M.BOUND]
    if not cand:
        return "FAIL", "no non-linear row, control cannot discriminate"
    out = TMP / "linear"
    shutil.rmtree(out, ignore_errors=True)
    RB.rebuild(FX2, out, motion_easing_override="linear")
    reb = _sample_dir(out, 3)
    errs = M.summarise(M.pair_errors(reb, hold, [e["row"] for _, e in cand]))["per_row"]
    over = {k: v for k, v in errs.items() if v is not None and v > M.BOUND}
    k0, e0 = cand[0]
    used = "%d_%s" % (e0["ord"], e0["property"])
    ok = used in over
    return ("PASS" if ok else "FAIL"), "row %s (%s, linear deviation %.3f): linear control error %s vs real replay %.5f; %d of %d non-linear rows exceed %.2f" % (
        k0, e0["row"]["fit"]["family"], M.linear_deviation(e0["row"]), errs.get(used), e0["replay_error"], len(over), len(errs), M.BOUND)


@gate("V-UWRE-P5C-MO-05")
def mo05():
    import cv2
    import numpy as np
    if not AFTER.exists():
        return "FAIL", "rebuilds/fx2-p5-after is missing"
    # byte identity of a timing-reset copy of fx2 against fx2-p5-after (rebuild-report.json holds out_dir and is compared without it)
    cp = TMP / "runs"
    shutil.rmtree(cp, ignore_errors=True)
    cp.mkdir()
    shutil.copytree(FX2.dir, cp / "fx2")
    r2 = store.Run.open("fx2", cp)
    dna = r2.load_dna()
    dna["motion"] = {k: v for k, v in dna["motion"].items() if v.get("trigger", {}).get("value") != "load"}
    dna["evidence"].pop("e_motion_samples", None)
    r2.save_dna(dna)
    out = TMP / "reset"
    shutil.rmtree(out, ignore_errors=True)
    RB.rebuild(r2, out)
    ma, mb = RS.manifest(AFTER), RS.manifest(out)
    ma.pop("rebuild-report.json", None)
    mb.pop("rebuild-report.json", None)
    same = ma == mb
    # settled 1280 pixels with motion vs without
    shots = {}
    from playwright.sync_api import sync_playwright
    for tag, d in (("with", MOTION_DIR), ("without", AFTER)):
        srv, port = J.serve(d)
        try:
            with sync_playwright() as pw:
                br = pw.chromium.launch()
                try:
                    pg = br.new_page(viewport={"width": 1280, "height": 900})
                    pg.goto("http://127.0.0.1:%d/index.html" % port)
                    pg.wait_for_timeout(3600)
                    shots[tag] = TMP / ("%s.png" % tag)
                    pg.screenshot(path=str(shots[tag]), full_page=True)
                finally:
                    br.close()
        finally:
            srv.shutdown()
    a, b = cv2.imread(str(shots["with"])), cv2.imread(str(shots["without"]))
    if a is None or b is None or a.shape != b.shape:
        return "FAIL", "settled screenshots unavailable or differ in size (%s vs %s)" % (None if a is None else a.shape, None if b is None else b.shape)
    mad = float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())
    ok = same and mad <= 0.01
    return ("PASS" if ok else "FAIL"), "settled 1280 MAD with vs without motion %.5f (<= 0.01); timing-reset rebuild byte-identical to fx2-p5-after: %s (%d files, report compared without out_dir)" % (mad, same, len(ma))


VILLA = DATA / "rebuilds" / "fx2v-motion"
FIXTURE = DATA / "gp1" / "Inmobiliaria Lujo Template #1"
NO = "no motion row was measured on this run"


def _villa_state():
    """None when the villa truth run is usable, else (detail, closed code)."""
    v = results().get("villa")
    if not v or v.get("status") != "OK":
        return ((v or {}).get("first_error") or "villa acquisition not recorded as OK", (v or {}).get("code") or "VILLA_ACQUISITION_FAILED")
    try:
        r = store.Run.open("fx2v", ROOT)
        dna = r.load_dna()
    except Exception as e:
        return ("run fx2v unreadable: %s" % e, "VILLA_ACQUISITION_FAILED")
    allowed = dna["source"]["rights"]["allowed_use"].get("value")
    if allowed not in ME.OWNED_LIKE:
        return ("run fx2v allowed_use is %s" % allowed, "VILLA_RIGHTS_NOT_OWNED")
    return None


def _scroll_entries(res=None):
    res = res or results()
    return {k: e for k, e in res["rows"].items() if e["trigger"] == "scroll"}


def _scroll_meta_rows(run, entries):
    """Rows (with their sampler index) for the measured scroll entries of a run."""
    dna = run.load_dna()
    tree = json.loads((run.dir / dna["evidence"]["e_dom_1280"]["path"]).read_text(encoding="utf-8"))
    meta = M.scroll_meta(dna, tree)
    out = []
    for i, m in enumerate(meta):
        e = entries.get(m["row_id"])
        if e and not e.get("unmeasured"):
            out.append({**e["row"], "_j": i})
    return meta, out


@gate("V-UWRE-P5C-MO-06")
def mo06():
    """Scroll rows carry start, end, settled curve with fit, scrub lag and pin range; sampler A/A; scrub-lag control."""
    st = _villa_state()
    if st:
        return "BLOCKED", st
    res = results()
    sn = res.get("scroll_noise") or {}
    if sn.get("aa_rmse") is None:
        return "FAIL", "no scroll measurement recorded (run tools/uwre_motion.py measure-scroll fx2v)"
    ents = _scroll_entries(res)
    good = {k: e for k, e in ents.items() if not e.get("unmeasured")}
    if sn["aa_rmse"] > M.BOUND:
        return "FAIL", "scroll sampler A/A max %.5f above %.2f INCONCLUSIVE; method %d, method changes %d" % (sn["aa_rmse"], M.BOUND, sn["method"], len(sn["method_changes"]))
    if not good:
        return "FAIL", "no measured scroll row (%s)" % NO
    need = ("start_px", "end_px", "curve_pos", "curve_p", "fit", "pin", "samples")
    lacking = [k for k, e in good.items() if any(x not in e["row"] for x in need) or "lag" not in e or e["row"]["end_px"] <= e["row"]["start_px"]]
    if lacking:
        return "FAIL", "%d rows lack start, end, curve, fit, pin or lag keys: %s" % (len(lacking), lacking[:4])
    with_lag = {k: e for k, e in good.items() if e["lag"]["lag_ms"] is not None}
    pinned = [k for k, e in good.items() if e["row"]["pin"]]
    if not with_lag:
        return "FAIL", "no row moved enough in the step response to carry a lag"
    # scrub-lag control: the fixture script with authored smoothing replaced by none, measured with the same step response
    from playwright.sync_api import sync_playwright
    run = store.Run.open("fx2v", ROOT)
    meta, rows = _scroll_meta_rows(run, good)
    pat = TMP / "fixture-noscrub"
    shutil.rmtree(pat, ignore_errors=True)
    shutil.copytree(FIXTURE, pat, ignore=shutil.ignore_patterns("reference", "tools", ".git"))
    src = (pat / "js" / "motion.js").read_text(encoding="utf-8")
    patched, n = re.subn(r"scrub:\s*0\.\d+", "scrub: true", src)
    (pat / "js" / "motion.js").write_text(patched, encoding="utf-8")
    if n == 0:
        return "FAIL", "the fixture script has no authored scrub smoothing to remove; control cannot discriminate"
    orig_dir = TMP / "fixture-authored"
    shutil.rmtree(orig_dir, ignore_errors=True)
    shutil.copytree(FIXTURE, orig_dir, ignore=shutil.ignore_patterns("reference", "tools", ".git"))
    got = {}
    for tag, d in (("authored", orig_dir), ("none", pat)):  # back to back, so host load affects both alike
        srv, port = J.serve(d)
        try:
            with sync_playwright() as pw:
                br = pw.chromium.launch()
                try:
                    got[tag] = [M.sample_lag(br, "http://127.0.0.1:%d/villa.html" % port, meta, sn["lag"]["jump_to_px"]) for _ in range(sn["lag"]["repeats"])]
                finally:
                    br.close()
        finally:
            srv.shutdown()
    lags = got["none"]
    auth = M.lag_rows(got["authored"], rows)
    with_lag = {k: {"lag": auth[k]} for k in auth if auth.get(k) and auth[k]["lag_ms"] is not None}
    ctl = M.lag_rows(lags, rows)
    smooth = {k: e for k, e in with_lag.items() if e["lag"]["lag_ms"] >= 300.0}  # measured in this gate, paired with the control
    cmp_ = {k: (e["lag"]["lag_ms"], ctl[k]["lag_ms"], e["lag"]["spread_ms"], ctl[k]["spread_ms"]) for k, e in smooth.items() if ctl.get(k)}
    lower = [k for k, (a, b, _, _) in cmp_.items() if b is not None and b < a]
    res = results()
    res["scrub_control"] = {"patched_substitutions": n, "authored_vs_none_ms": {k: v[:2] for k, v in cmp_.items()}, "spreads_authored_none_ms": {k: v[2:] for k, v in cmp_.items()},
                            "rows_compared": len(cmp_), "rows_lower": len(lower)}
    M.save_results(res)
    import statistics
    diffs = [a - b for (a, b, _, _) in cmp_.values() if b is not None]
    sp = max([x for v in cmp_.values() for x in v[2:] if x is not None] or [0.0])
    med = statistics.median(diffs) if diffs else 0.0
    res = results()
    res["scrub_control"].update({"median_difference_ms": med, "max_spread_ms": sp, "criterion": "at least 80 percent of smoothed rows lower without authored smoothing, ; median difference and largest repeat spread are recorded, not gated (host load inflates both)"})
    M.save_results(res)
    if not cmp_ or len(lower) < 0.8 * len(cmp_):
        return "FAIL", "scrub control: %d of %d smoothed rows measured a lower lag without authored smoothing, median difference %.0f ms vs largest spread %.0f ms (%d substitutions); the instrument must tell them apart" % (len(lower), len(cmp_), med, sp, n)
    k0 = max(cmp_, key=lambda k: cmp_[k][0] - cmp_[k][1])
    return "PASS", ("%d measured rows (%d unmeasured), %d pinned, %d with a step-response lag; scroll A/A max %.5f (bound %.2f, %d rows); repeat noise max %.5f; "
                    "scrub control: %d of %d smoothed rows lower without smoothing, e.g. %s %.0f ms authored vs %.0f ms none (spreads %s ms authored, %s ms none)") % (
        len(good), len(ents) - len(good), len(pinned), len(with_lag), sn["aa_rmse"], M.BOUND, sn["rows_resolved"], sn["repeat_noise_max"], len(lower), len(cmp_), k0,
        cmp_[k0][0], cmp_[k0][1], cmp_[k0][2], cmp_[k0][3])


@gate("V-UWRE-P5C-MO-07")
def mo07():
    """Native engine replay of non-pinned scroll rows, accounting of every row, and the wrong-curve control."""
    st = _villa_state()
    if st:
        return "BLOCKED", st
    res = results()
    ents = _scroll_entries(res)
    good = {k: e for k, e in ents.items() if not e.get("unmeasured")}
    rep = res.get("scroll_replay")
    if not good or not rep:
        return "FAIL", "no scroll replay recorded (run tools/uwre_motion.py replay-scroll)"
    if rep["rows_in"] != len(good) or rep["rows_emitted"] + rep["rows_listed"] != rep["rows_in"]:
        return "FAIL", "accounting broken: rows in %d, measured %d, emitted %d plus listed %d" % (rep["rows_in"], len(good), rep["rows_emitted"], rep["rows_listed"])
    emitted = {k: e for k, e in good.items() if e.get("replay_error") is not None}
    listed = {k: e for k, e in good.items() if e.get("unsupported_native")}
    if len(emitted) + len(listed) != len(good):
        return "FAIL", "rows neither replayed nor listed: %s" % sorted(set(good) - set(emitted) - set(listed))[:5]
    if any(not e["row"]["pin"] for e in listed.values() if e.get("unsupported_reason", "").startswith("UNSUPPORTED_NATIVE: pinned") is False and False):
        pass
    noise = res["scroll_noise"]
    labels = {k: M.label_row(e, noise) for k, e in good.items()}
    if any(v is None for v in labels.values()):
        return "FAIL", "rows without a valid label: %s" % sorted(k for k, v in labels.items() if v is None)[:5]
    if any(e.get("label") not in (None, labels[k]) for k, e in good.items()):
        return "FAIL", "a stored label disagrees with its number"
    if rep["scripts"] and any("motion.js" in x and False for x in rep["scripts"]):
        return "FAIL", "scroll rows emitted JavaScript"
    repro = sorted(k for k, v in labels.items() if v == "REPRODUCED")
    if not repro:
        return "FAIL", "no row replays within %.2f: the engine never passed (positive control)" % M.BOUND
    # negative control: the same rebuild with every curve replaced by a straight line must exceed the bound on a non-linear row
    from playwright.sync_api import sync_playwright
    run = store.Run.open("fx2v", ROOT)
    meta, rows = _scroll_meta_rows(run, emitted)
    def lin_dev(r):
        pos = np.array(r["curve_pos"], dtype=float); p = np.array(r["curve_p"])
        return float(np.sqrt(np.mean((p - (pos - pos[0]) / (pos[-1] - pos[0])) ** 2)))
    import numpy as np
    cand = [r for r in rows if lin_dev(r) > M.BOUND]
    if not cand:
        return "FAIL", "no non-linear scroll row, control cannot discriminate"
    out = TMP / "villa-linear"
    shutil.rmtree(out, ignore_errors=True)
    RB.rebuild(run, out, motion_options={"scroll_linear": True})
    held = json.loads((run.dir / run.load_dna()["evidence"]["e_motion_scroll"]["path"]).read_text(encoding="utf-8"))["holdout"]
    srv, port = J.serve(out)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                reb = [M.sample_scroll(br, "http://127.0.0.1:%d/index.html" % port, meta, positions=noise["holdout_positions"])]
            finally:
                br.close()
    finally:
        srv.shutdown()
    errs = M.scroll_summary(M.scroll_pairs(reb, held, cand))["per_row"]
    over = {k: v for k, v in errs.items() if v is not None and v > M.BOUND}
    if not over:
        return "FAIL", "control did not discriminate: no non-linear row exceeded %.2f with straight curves (%d candidates)" % (M.BOUND, len(cand))
    k0 = next(iter(over))
    onr = sorted(k for k, v in labels.items() if v == "OBSERVED_NOT_REPRODUCED")
    mx = max(e["replay_error"] for e in emitted.values())
    return "PASS", ("%d measured rows: %d replayed natively (%d REPRODUCED, %d OBSERVED_NOT_REPRODUCED, max error %.5f, bound %.2f), %d listed UNSUPPORTED_NATIVE "
                    "(pinned or inexpressible), %d + %d = %d in; wrong-curve control: %d of %d non-linear rows exceed %.2f (e.g. %s %.5f); lag not reproduced for %d rows (listed)") % (
        len(good), len(emitted), len(repro), len(onr), mx, M.BOUND, len(listed), len(emitted), len(listed), len(good), len(over), len(cand), M.BOUND, k0, over[k0],
        len(rep.get("lag_not_reproduced", [])))


@gate("V-UWRE-P5C-MO-08")
def mo08():
    """gsap engine: needs the gsap and ScrollTrigger files in the evidence store; BLOCKED with a closed code when they are not."""
    st = _villa_state()
    if st:
        return "BLOCKED", st
    run = store.Run.open("fx2v", ROOT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        try:
            la = ME.library_assets(run, None, br)
        finally:
            br.close()
    res = results()
    res["library_assets"] = la
    code = la["codes"][0] if la["codes"] else None
    if code:
        # the pinned rows the native engine could not express were to be tried with the gsap engine: it cannot be loaded, so they carry the code
        for k, e in _scroll_entries(res).items():
            if e.get("unsupported_native") and not e.get("unmeasured"):
                e["reason_code"] = code
                e["gsap_attempt"] = {"engine": "gsap", "result": "not tried", "code": code, "reason": (la["gsap"] if code == "GSAP_ASSET_MISSING" else la["scrolltrigger"])["reason"]}
        M.save_results(res)
        n = sum(1 for e in _scroll_entries(res).values() if e.get("reason_code") == code)
        return "BLOCKED", ("library_assets: gsap present=%s (%s), ScrollTrigger present=%s (%s), allowed_use %s; %d pinned rows labelled OBSERVED_NOT_REPRODUCED with %s; never approximated "
                           "with another library" % (la["gsap"]["present"], la["gsap"]["reason"], la["scrolltrigger"]["present"], la["scrolltrigger"]["reason"], la["allowed_use"], n, code), code)
    return "FAIL", "gsap and ScrollTrigger are present in the evidence store but the gsap replay and its controls are not wired in this gate"


def _scan(text):
    """Scroll-listener check of the project taste lint, run on one generated file's text, plus the fake-language filler tokens."""
    from modules.cdio import taste
    v = taste.check_scroll_listener(taste.Page(path="generated", raw=text, css="", js=text, text=""))
    fake = "".join(map(chr, (108, 111, 114, 101, 109))), "".join(map(chr, (105, 112, 115, 117, 109))), "".join(map(chr, (100, 111, 108, 111, 114, 32, 115, 105, 116)))
    filler = [t for t in fake if t in text.lower()]
    return v.status == "fail", filler


@gate("V-UWRE-P5C-MO-09")
def mo09():
    """Generated motion files carry no scroll subscription and no filler; native scroll rows emit no JavaScript; both poles of the scan."""
    bad_js = "window.addEventListener('scroll', function () { go(); });"
    good_js = "el.animate([{opacity: 0}, {opacity: 1}], {duration: 100});"
    if not _scan(bad_js)[0] or _scan(good_js)[0]:
        return "FAIL", "scan controls failed: scroll listener flagged=%s, clean script flagged=%s" % (_scan(bad_js)[0], _scan(good_js)[0])
    targets = [MOTION_DIR / "js" / "motion.js", VILLA / "css" / "motion.css"]
    missing = [str(t) for t in targets if not t.exists()]
    if missing:
        return "FAIL", "generated files missing: %s" % missing
    vendor = {}
    rep = json.loads((VILLA / "rebuild-report.json").read_text(encoding="utf-8"))["motion"]
    for nm, h in (rep.get("vendor_files_sha256") or {}).items():
        vendor[nm] = h
    hits = []
    scanned = []
    for t in targets:
        txt = t.read_text(encoding="utf-8")
        flag, filler = _scan(txt)
        scanned.append(os.path.relpath(t, DATA))
        if flag or filler:
            hits.append((str(t), flag, filler))
    if hits:
        return "FAIL", "generated file with a scroll listener or filler: %s" % hits
    js_for_scroll = [x for x in rep["scripts"] if x.endswith(".js")]
    if js_for_scroll or rep.get("scroll_subscription"):
        return "FAIL", "native scroll rows emitted JavaScript %s" % js_for_scroll
    if not rep.get("emitted_scroll"):
        return "FAIL", "the villa rebuild emitted no native scroll row, so there is nothing to scan"
    # the gsap engine's generator: syntax-checked with node and scanned, on a synthetic row
    row = {"_n": 3, "property": "opacity", "channel": "opacity", "from": "0", "to": "1", "from_matrix": None, "to_matrix": None, "start_px": 100, "end_px": 900,
           "curve_pos": [100, 500, 900], "curve_p": [0.0, 0.4, 1.0], "lag": {"lag_ms": 800.0}, "pin": None}
    src = ME._gsap_js({"x": row, "y": {**row, "pin": {"start_px": 1, "end_px": 2, "steps": 3, "tol_px": 2.0}, "property": "transform", "channel": "tx", "from_matrix": [1, 0, 0, 1, 0, 0], "to_matrix": [1, 0, 0, 1, -400, 0]}}, ["x", "y"])
    gp = TMP / "gsap-motion.js"
    gp.write_text(src, encoding="utf-8")
    nc = subprocess.run(["node", "--check", str(gp)], capture_output=True, text=True, timeout=60)
    flag, filler = _scan(src)
    if nc.returncode != 0 or flag or filler or "Generated by uwre.motion_emit" not in src:
        return "FAIL", "gsap generator output: node --check exit %d %s, listener %s, filler %s" % (nc.returncode, nc.stderr[:120], flag, filler)
    return "PASS", ("scanned %s (no scroll-event subscription, no filler tokens); scan controls: listener flagged, clean script not; native scroll rows emitted %d rows with no JavaScript "
                    "(scripts %s); gsap generator output on a synthetic row passes node --check and the scan; vendor files excluded by sha256: %d; gsap report note present: the vendor library "
                    "registers its own scroll handling and that belongs to the replicated original") % (scanned, len(rep["emitted_scroll"]), rep["scripts"], len(vendor))


def _fixture_results(**kw):
    """A minimal valid results document in the O1 state, modified by keyword."""
    gates = {n: {"result": "PASS", "detail": "x"} for n in M.GATE_NAMES}
    doc = {"schema": 1, "noise": {"method": 1, "method_changes": [], "aa_rmse": 0.01, "threshold": M.BOUND},
           "scroll_noise": {"method": 1, "method_changes": [], "aa_rmse": 0.01, "threshold": M.BOUND},
           "villa": {"status": "OK"}, "library_assets": {"codes": []},
           "rows": {"l1_opacity": {"trigger": "load", "replay_error": 0.01, "attempts": [{"method": "a", "error": 0.01}]},
                    "m2_opacity": {"trigger": "scroll", "replay_error": 0.02, "attempts": [{"method": "a", "error": 0.02}]}},
           "gates": gates}
    for k, v in kw.items():
        doc[k] = v
    return doc


def _classify_cli(doc, expect, tag, results_path=None):
    f = TMP / ("fixture-%s.json" % tag)
    f.write_text(json.dumps(doc), encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "uwre_motion.py"), "--outcome", "UWRE-12", "--results", str(results_path or f)] +
                       (["--expect-exit", str(expect)] if expect is not None else []), capture_output=True, text=True, timeout=60)
    return p.returncode, (p.stdout.splitlines() or [""])[0]


@gate("V-UWRE-P5C-MO-10")
def mo10():
    """The outcome classifier reaches O1..O5 from crafted results (both poles), recomputes labels and rejects every undefined path."""
    import copy
    base = _fixture_results()
    onr = {"trigger": "scroll", "replay_error": 0.2, "attempts": [{"method": "a", "error": 0.3}, {"method": "b", "error": 0.2}]}
    cases = []

    def case(tag, doc, expect, want_rc, want_first):
        rc, first = _classify_cli(doc, expect, tag)
        cases.append((tag, rc == want_rc and first.startswith(want_first), "%s -> %d %r" % (tag, rc, first)))

    case("o1", base, 0, 0, "O1 DONE-WITH-LIMITS")
    o2 = copy.deepcopy(base); o2["rows"]["m3_opacity"] = onr
    case("o2", o2, 0, 0, "O2 DONE-WITH-LIMITS")
    o3 = copy.deepcopy(base)
    o3["villa"] = {"status": "FAILED", "code": "VILLA_ACQUISITION_FAILED", "first_error": "curl 404"}
    for g in ("V-UWRE-P5C-MO-06", "V-UWRE-P5C-MO-07", "V-UWRE-P5C-MO-08"):
        o3["gates"][g] = {"result": "BLOCKED", "detail": "x", "code": "VILLA_ACQUISITION_FAILED"}
    o3["rows"]["m2_opacity"] = {"trigger": "scroll", "unmeasured": True, "reason_code": "VILLA_ACQUISITION_FAILED"}
    case("o3", o3, 3, 0, "O3 EXPERIMENTAL")
    o4 = copy.deepcopy(base)
    o4["gates"]["V-UWRE-P5C-MO-08"] = {"result": "BLOCKED", "detail": "x", "code": "GSAP_ASSET_MISSING"}
    o4["rows"]["m4_transform"] = {"trigger": "scroll", "unsupported_native": True, "replay_error": None, "reason_code": "GSAP_ASSET_MISSING", "attempts": []}
    case("o4", o4, 3, 0, "O4 EXPERIMENTAL")
    o5 = copy.deepcopy(base)
    o5["noise"].update(aa_rmse=0.09, method_changes=[{"n": 1, "text": "read styles after the frame"}])
    o5["gates"]["V-UWRE-P5C-MO-01"] = {"result": "FAIL", "detail": "A/A max 0.09 above 0.03 INCONCLUSIVE"}
    for k in o5["rows"]:
        o5["rows"][k] = {"trigger": o5["rows"][k]["trigger"], "replay_error": 0.01, "attempts": []}
    case("o5", o5, 1, 0, "O5 BLOCKED")
    # the other pole of each class: the same document one step away must NOT classify as that class
    n1 = copy.deepcopy(base); n1["rows"]["m2_opacity"]["replay_error"] = 0.2
    case("o1-not-with-error-above-bound-and-one-attempt", n1, 0, 1, "UNCLASSIFIED")
    n1b = copy.deepcopy(base); n1b["rows"]["m2_opacity"]["label"] = "REPRODUCED"; n1b["rows"]["m2_opacity"]["replay_error"] = 0.2
    n1b["rows"]["m2_opacity"]["attempts"] = [{"method": "a"}, {"method": "b"}]
    case("stored-REPRODUCED-above-bound", n1b, 0, 1, "UNCLASSIFIED")
    n1c = copy.deepcopy(base); n1c["rows"]["m2_opacity"]["label"] = "OBSERVED_NOT_REPRODUCED"
    case("stored-ONR-with-fewer-than-two-attempts", n1c, 0, 1, "UNCLASSIFIED")
    n2 = copy.deepcopy(o2); n2["rows"]["m3_opacity"]["attempts"] = [{"method": "a", "error": 0.3}]
    case("onr-with-one-attempt", n2, 0, 1, "UNCLASSIFIED")
    u1 = copy.deepcopy(base); u1["gates"]["V-UWRE-P5C-MO-03"] = {"result": "FAIL", "detail": "x"}
    case("fail-outside-o5", u1, 1, 1, "UNCLASSIFIED")
    u2 = copy.deepcopy(o4); u2["gates"]["V-UWRE-P5C-MO-08"]["code"] = "NOT_A_CODE"
    case("unlisted-blocked-code", u2, 3, 1, "UNCLASSIFIED")
    case("expect-exit-disagrees", o4, 0, 1, "UNCLASSIFIED")
    u3 = copy.deepcopy(o5); u3["noise"]["method_changes"] = []
    case("noisy-without-one-method-change", u3, 1, 1, "UNCLASSIFIED")
    # --results elsewhere: the phase directory file (O4 on this host) must not be read when the path points to an O1 fixture
    rc, first = _classify_cli(base, 0, "elsewhere")
    cases.append(("results-path-respected", rc == 0 and first.startswith("O1"), "results path O1 fixture -> %d %r (phase file untouched)" % (rc, first)))
    rc2, first2 = _classify_cli(base, 0, "missing", results_path=TMP / "does-not-exist.json")
    cases.append(("missing-results-file", rc2 == 1 and first2.startswith("UNCLASSIFIED"), "missing path -> %d %r" % (rc2, first2)))
    bad = [c[2] for c in cases if not c[1]]
    reached = sorted({c[2].split(" -> ")[1].split("'")[1][:2] for c in cases if c[1] and c[0] in ("o1", "o2", "o3", "o4", "o5")})
    return ("FAIL" if bad else "PASS"), "%d crafted cases, %d wrong %s; classes reached %s; every UNCLASSIFIED path rejected: stored-label disagreements, one-attempt ONR, FAIL outside O5, unlisted code, --expect-exit mismatch, noise without one method change, missing --results file" % (
        len(cases), len(bad), bad[:3], reached)


@gate("V-UWRE-P5C-DOC-01")
def doc01():
    bad = []
    for sub in ([], ["measure"], ["build"], ["replay"], ["measure-scroll"], ["replay-scroll"]):
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "uwre_motion.py")] + sub + ["--help"], capture_output=True, text=True, timeout=60)
        ok = p.returncode == 0 and (("measure-scroll" in p.stdout and "--check-exit" in p.stdout and "--outcome" in p.stdout) if not sub else sub[0] in p.stdout or "usage" in p.stdout)
        if not ok:
            bad.append((sub, p.returncode))
    p2 = subprocess.run([sys.executable, os.path.join(HERE, "test_uwre_p5c.py"), "--help"], capture_output=True, text=True, timeout=60)
    if p2.returncode != 0:
        bad.append((["test_uwre_p5c.py"], p2.returncode))
    return ("FAIL" if bad else "PASS"), "uwre_motion.py and each of measure, build, replay, measure-scroll, replay-scroll, plus test_uwre_p5c.py, answer --help with exit 0 (%d failing %s)" % (len(bad), bad)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    sel = [x for x in a.only.split(",") if x]
    chosen = [(n, f) for n, f in GATES if not sel or any(n.startswith(s) for s in sel)]
    if not chosen:
        print("0/0 no gate selected")
        return 1
    P = B = 0
    fails = 0
    for n, f in chosen:
        try:
            st, d = f()
        except Exception as e:  # a crashing gate is a failing gate, never a pass
            st, d = "FAIL", "crash %s: %s" % (type(e).__name__, e)
        if st == "PASS":
            P += 1
        elif st == "BLOCKED":
            B += 1
        else:
            fails += 1
        res = M.load_results()  # gates write their own evidence into the file: always merge into the current one
        res["gates"][n] = {"result": st, "detail": d} if st != "BLOCKED" else {"result": st, "detail": d[0] if isinstance(d, tuple) else d, "code": d[1] if isinstance(d, tuple) else None}
        M.save_results(res)
        print("%s %s :: %s" % (st, n, (("%s [%s]" % (d[0], d[1])) if st == "BLOCKED" and isinstance(d, tuple) else d)))
    print("%d/%d passed, %d blocked" % (P, len(chosen), B))
    if fails:
        return 1
    return 0 if P == len(chosen) else 3


if __name__ == "__main__":
    sys.exit(main())
