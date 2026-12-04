#!/usr/bin/env python3
"""V-UWRE-P5 gates (Phase 5, plan 05-01). Needs Playwright: python3 tools/uwre_pw_shim.py tools/test_uwre_p5.py [--only PREFIX]
Lines `PASS|FAIL name :: detail`, final `N/M`, exit 1 on any failure (or when --only selects nothing).
RES: residual instrument (A/A, MOTION/STATIC poles, INCONCLUSIVE, pinned baseline, pin integrity).
RB : per-viewport pseudo-element rebuild.   BAND: band judge frozen before the first candidate."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
from modules.uwre import acquire_dna, bandjudge as B, judge as J, rebuild as RB, residual as R, store  # noqa: E402

PHASE = Path(REPO) / ".planning/workstreams/uwre/phases/05-video-screenshot-and-component"
DATA = Path(os.path.expanduser("~/missions/uwre-data"))
TRUTH = Path(os.environ.get("UWRE_RUNS", str(DATA / "runs"))) / "fx2"
PINNED = DATA / "rebuilds" / "fx2-pre-p5"
PIN_JSON = PHASE / "prerepair-pin.json"
BEFORE_JSON = PHASE / "residual-1280-before.json"
FIXTURE = DATA / "gp1" / "Inmobiliaria Lujo Template #1"
SHIM = os.path.join(HERE, "uwre_pw_shim.py")
SETTLE = 800
TMP = Path(tempfile.mkdtemp(prefix="uwre-t5-"))
_n = [0]


def site(html):
    _n[0] += 1
    d = TMP / ("site%d" % _n[0])
    d.mkdir()
    (d / "index.html").write_text(html)
    return d


def page(body, css="", head=""):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>%s<style>html,body{margin:0}'
            'body{height:1000px;position:relative;background:#fff}.tx{position:absolute;top:0;left:0;margin:0;font:12px sans-serif;color:#fff}%s'
            '</style></head><body>%s<p class="tx">Fixture.</p></body></html>' % (head, css, body))


def cli(*args):
    p = subprocess.run([sys.executable, SHIM, os.path.join(HERE, "uwre_residual.py"), *args], capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout


def dec(orig_html, reb_html, width=1280):
    return R.decompose(None, site(reb_html), width, source_dir=site(orig_html), settle_ms=SETTLE)


BLOCKS = '<div class="a"></div><div class="b"></div><div class="c"></div>'
BASE_CSS = ".a,.b,.c{position:absolute;left:0;width:800px;height:100px}.a{top:100px;background:#c00}.b{top:400px;background:#06c}.c{top:700px;background:#0a0}"


def res_01():
    r = dec(page(BLOCKS, BASE_CSS), page(BLOCKS, BASE_CSS + ".b{top:430px}"))
    bc = r.get("band_consistency", {})
    ok = (r["status"] == R.OK and r["aa_mad"] == 0.0 and bc.get("total_vs_weighted_delta", 9) <= 0.01
          and bc.get("total_vs_judge_delta", 9) <= 0.01 and r["total_mad"] > 0)
    return ok, "status=%s aa=%s total=%s weighted-vs-page delta=%s judge delta=%s" % (
        r["status"], r.get("aa_mad"), r.get("total_mad"), bc.get("total_vs_weighted_delta"), bc.get("total_vs_judge_delta"))


def res_02():
    anim = '<div class="m"></div>'
    css = (".m{position:absolute;top:300px;left:0;width:600px;height:100px;background:#c00;animation:mv .3s forwards}"
           "@keyframes mv{to{left:600px}}@media (prefers-reduced-motion:reduce){.m{animation:none}}")
    r = dec(page(anim, css), page(anim, ".m{position:absolute;top:300px;left:0;width:600px;height:100px;background:#c00}"))
    labels = {(b["y0"]): b["label"] for b in r.get("bands", []) if b["label"]}
    ok = r["status"] == R.OK and bool(labels) and set(labels.values()) == {"MOTION"}
    return ok, "status=%s labels=%s motion_mad=%s total_mad=%s" % (r["status"], labels, r.get("motion_mad"), r.get("total_mad"))


def res_03():
    css = ".o{position:absolute;top:300px;left:0;width:1280px;height:100px;background:#036}"
    r = dec(page('<div class="o"></div>', css), page('<div class="o"></div>', css + ".o{height:200px}"))
    labels = {(b["y0"]): b["label"] for b in r.get("bands", []) if b["label"]}
    ok = r["status"] == R.OK and bool(labels) and set(labels.values()) == {"STATIC"} and r["motion_mad"] == 0.0
    return ok, "status=%s labels=%s motion_mad=%s" % (r["status"], labels, r.get("motion_mad"))


def res_04():
    rnd = '<script>document.body.style.background="rgb("+[0,0,0].map(function(){return Math.floor(Math.random()*256)})+")"</script>'
    o, rb = site(page(rnd)), site(page(""))
    out = TMP / "inconclusive.json"
    code, so = cli("decompose", "", str(rb), "1280", str(out), "--source", str(o), "--settle", str(SETTLE))
    rep = json.loads(out.read_text()) if out.exists() else {}
    ok = code == 2 and rep.get("status") == R.INCONCLUSIVE and rep.get("bands") == [] and rep.get("aa_mad") not in (0.0, None)
    return ok, "exit=%s status=%s aa_mad=%s classified_bands=%s" % (code, rep.get("status"), rep.get("aa_mad"), len(rep.get("bands", [None])))


def res_05():
    miss = [str(p) for p in (PINNED, PIN_JSON, BEFORE_JSON) if not p.exists()]
    if miss:
        return False, "BLOCKED: missing %s" % miss
    v = R.verify_pin(PINNED, PIN_JSON)
    if v["status"] != R.OK:
        return False, "BLOCKED: pin does not verify: %s" % v
    pin = json.loads(PIN_JSON.read_text())
    before = json.loads(BEFORE_JSON.read_text())
    if before.get("pinned_manifest_sha256") != pin["manifest_sha256"]:
        return False, "BLOCKED: before-report measured a different manifest (%s)" % before.get("pinned_manifest_sha256")
    r = R.decompose(TRUTH, PINNED, 1280, source_dir=FIXTURE)
    bands = r.get("bands", [])
    hot = [b for b in bands if b["label"]]
    mid = [b for b in bands if 1900 <= b["y0"] < 2800]
    j = pin["frozen_judge_per_width"]["1280"]["pixel_mad"]
    ok = (r["status"] == R.OK and r["aa_mad"] == 0.0 and len(hot) >= 1 and all(b["label"] in ("MOTION", "STATIC", "MIXED") for b in hot)
          and bool(mid) and all(b["b_mad"] < r["constants"]["hot_mad"] for b in mid)
          and abs(r["total_mad"] - j) <= 0.05 and abs(r["total_mad"] - before["total_mad"]) <= 0.05)
    return ok, "aa=%s hot=%d bands1900-2800 max b_mad=%s total=%s pinned judge=%s before.json=%s (context only: Phase 4 EVIDENCE 8.2, Phase 3 8.29)" % (
        r.get("aa_mad"), len(hot), max((b["b_mad"] for b in mid), default=None), r.get("total_mad"), j, before.get("total_mad"))


_SYN = {}


def acquire_site(html, name, use="owned"):
    """Acquire a small synthetic page into a temp run store and freeze the judge. Returns the run."""
    d = site(html)
    runs = TMP / "runs"
    srv, port = J.serve(d)
    url = "http://127.0.0.1:%d/index.html" % port
    os.environ["UWRE_RUNS"] = str(runs)
    try:
        run = store.Run.create(name, {"kind": "url", "ref": url}, runs)
        acquire_dna.acquire(url, run, use, "test", settle_ms=SETTLE)
    finally:
        srv.shutdown()
    J.freeze(run.dir)
    return run


def synthetic_run(name="own"):
    """Owned synthetic page, acquired, judge frozen and rebuilt. Returns (run, rebuild_dir)."""
    if name not in _SYN:
        run = acquire_site(page('<div class="a"></div><div class="b"></div><p class="t">Synthetic text.</p>', BASE_CSS + ".t{position:absolute;top:900px}"), name)
        out = TMP / ("rebuild-" + name)
        RB.rebuild(run, out)
        _SYN[name] = (run, out)
    return _SYN[name]


def res_06():
    run, out = synthetic_run()
    pinned, pj = TMP / "pinned", TMP / "pin.json"
    r1 = R.pin(run.dir, out, pinned, pj)
    v1 = R.verify_pin(pinned, pj)
    f = sorted(p for p in pinned.rglob("*") if p.is_file())[0]
    orig = f.read_bytes()
    f.write_bytes(orig[:-1] + bytes([orig[-1] ^ 1]) if orig else b"x")
    v2 = R.verify_pin(pinned, pj)
    f.write_bytes(orig)
    before = R.manifest(pinned)
    code, so = cli("pin", str(run.dir), str(out), str(pinned), str(pj))
    unchanged = R.manifest(pinned) == before
    v3 = R.verify_pin(TMP / "nowhere", pj)
    ok = (r1["status"] == R.OK and v1["status"] == R.OK and v2["status"] == R.ERROR and v2.get("path") == str(f.relative_to(pinned))
          and code == 1 and unchanged and v3["status"] == R.BLOCKED)
    return ok, "pin=%s verify=%s tampered=%s(path %s) second pin exit=%s unchanged=%s missing=%s" % (
        r1["status"], v1["status"], v2["status"], v2.get("path"), code, unchanged, v3["status"])


# ---------------------------------------------------------------- RB: per-viewport pseudo-element rebuild
def rebuilt(html, name, use="owned"):
    run = acquire_site(html, name, use)
    out = TMP / ("rebuild-" + name)
    rep = RB.rebuild(run, out)
    return run, out, rep


def judged(run, out):
    m = J.measure(run, out)
    return m, "; ".join("%s: mad=%s boxes=%s" % (w, r["pixel_mad"], r["boxes_within_tol"]) for w, r in sorted(m["per_width"].items(), key=lambda kv: int(kv[0])))


HERO_CSS = ("body{height:auto}.hero{position:relative;height:300px;background:#eee}@media (min-width:768px){.hero{height:500px}}"
            "@media (min-width:1280px){.hero{height:700px}}.hero::after{content:'';position:absolute;top:0;right:0;bottom:0;left:0;"
            "background:linear-gradient(90deg,#c00,#06c)}.foot{height:100px;background:#222}")
HERO_BODY = '<div class="hero"></div><div class="foot"></div>'
OVERRIDE_RE = r"^\.q[ba]\d+_\d+::(?:before|after)\{[^}]*\}\n"


def rb_01():
    run, out, rep = rebuilt(page(HERO_BODY, HERO_CSS), "hero")
    m, d = judged(run, out)
    return m["verdict"] == "PASS" and rep["pseudo_overrides"] > 0, "verdict=%s overrides=%d %s" % (m["verdict"], rep["pseudo_overrides"], d)


def rb_02():
    import re
    run, out, rep = rebuilt(page(HERO_BODY, HERO_CSS), "hero2")
    css = out / "css" / "main.css"
    txt = css.read_text()
    stripped, n = re.subn(OVERRIDE_RE, "", txt, flags=re.M)
    css.write_text(stripped)
    m, d = judged(run, out)
    fails = [w for w, r in m["per_width"].items() if r["pixel_mad"] > J.THRESHOLDS["pixel_mad_max"] or r["boxes_within_tol"] < J.THRESHOLDS["boxes_within_tol_min"]]
    return n > 0 and m["verdict"] == "FAIL" and bool(fails), "removed %d override rules; verdict=%s failing widths=%s %s" % (n, m["verdict"], sorted(fails), d)


def rb_03():
    css = ("body{height:auto}.z{height:200px;background:#ccc}"
           "@media (max-width:767px){.x::before{content:'';display:block;height:40px;background:#c00}}"
           "@media (min-width:768px){.y::after{content:'';display:block;height:60px;background:#06c}}")
    run, out, rep = rebuilt(page('<div class="x"></div><div class="y"></div><div class="z"></div>', css), "exist")
    m, d = judged(run, out)
    has_none = "content:none" in (out / "css" / "main.css").read_text()
    return m["verdict"] == "PASS" and has_none, "verdict=%s content-none override emitted=%s %s" % (m["verdict"], has_none, d)


def rb_04():
    import re
    css = ("body{height:auto}.t::before{content:'HELLO WORLD';display:block;height:30px}"
           "@media (min-width:768px){.u::after{content:'WIDE ONLY';display:block;height:30px}}")
    run, out, rep = rebuilt(page('<div class="t"></div><div class="u"></div>', css), "withheld", "public_reference_study")
    wh = json.loads((out / "rebuild-report.json").read_text())["withheld"]
    pw = [w for w in wh if w.get("where") in ("::before", "::after")]
    css_txt = (out / "css" / "main.css").read_text()
    site_txt = (out / "content" / "site.js").read_text()
    values = set(re.findall(r'content:("[^"]*")', css_txt))
    allowed = {'"%s"' % RB.mask("HELLO WORLD"), '"%s"' % RB.mask("WIDE ONLY"), '""'}
    ok = (len(pw) == 2 and sorted((w["where"], w["chars"]) for w in pw) == [("::after", 9), ("::before", 11)]
          and "HELLO" not in css_txt + site_txt and "WIDE" not in css_txt + site_txt and values <= allowed
          and '"%s"' % RB.mask("WIDE ONLY") in values and rep["geometry_only"] is True)
    return ok, "pseudo withheld entries=%s (widths 4) content values=%s geometry_only=%s" % (
        [(w["where"], w["chars"]) for w in pw], sorted(values), rep["geometry_only"])


def rb_05():
    v = R.verify_pin(PINNED, PIN_JSON)
    if v["status"] != R.OK:
        return False, "BLOCKED: pin does not verify: %s" % v
    pin = json.loads(PIN_JSON.read_text())["frozen_judge_per_width"]
    copy = TMP / "runs-rb05"
    shutil.copytree(TRUTH, copy / TRUTH.name)  # rebuild() writes the DNA; never rebuild against the truth run itself
    out = TMP / "rebuild-fx2-now"
    RB.rebuild(store.Run.open(TRUTH.name, copy), out)
    m = J.measure(store.Run.open(TRUTH.name, TRUTH.parent), out)["per_width"]
    now = {w: m[w]["pixel_mad"] for w in m}
    ok = now["1280"] < pin["1280"]["pixel_mad"] and now["1440"] < pin["1440"]["pixel_mad"] and now["375"] <= pin["375"]["pixel_mad"] + 0.01
    return ok, "pixel_mad now vs pinned: " + ", ".join("%s %s vs %s" % (w, now[w], pin[w]["pixel_mad"]) for w in sorted(now, key=int))


NUM = r"(?<![\w.])\d+\.\d+(?![\w.])"


def pinned_tokens(pin):
    """Renderings at 1, 2 and 3 decimals of every pinned per-width pixel_mad. A value that renders as 0.0 at one decimal
    (the 375 px value, 0.009) is indistinguishable from the literal zero and is skipped; the repair does not move it."""
    out = {}
    for w, r in pin.items():
        if r["pixel_mad"] < 0.05:
            continue
        for dec in (1, 2, 3):
            out["%.*f" % (dec, r["pixel_mad"])] = w
    return out


def scan(text, tokens, names=()):
    import re
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        for t in re.findall(NUM, line):
            if t in tokens:
                hits.append((n, t))
        for nm in names:
            if nm in line:
                hits.append((n, nm))
    return hits


def rb_06():
    pin = json.loads(PIN_JSON.read_text())["frozen_judge_per_width"] if PIN_JSON.exists() else None
    if pin is None:
        return False, "BLOCKED: no pin file"
    tokens = pinned_tokens(pin)
    names = ("fx2-pre-p5", "prerepair-pin")
    c_bad = scan("x = %s" % sorted(tokens)[-1], tokens, names)
    c_name = scan("p = 'fx2-pre-p5'", tokens, names)
    c_ok = scan("x = 4.0  # threshold\n# 8.244 only a comment\ny = 12", tokens, names)
    res, files = {}, ("test_uwre_p3.py", "test_uwre_p4.py")
    for f in files:
        p = Path(HERE) / f
        if not p.exists():
            return False, "%s is missing (an empty scan is not a pass)" % f
        res[f] = scan(p.read_text(), tokens, names)
    ok = bool(c_bad) and bool(c_name) and not c_ok and not any(res.values())
    return ok, "controls: pinned value flagged=%s, pinned name flagged=%s, clean text flagged=%s; hits %s over %d tokens" % (
        bool(c_bad), bool(c_name), bool(c_ok), {f: h for f, h in res.items() if h} or "none", len(tokens))


# ---------------------------------------------------------------- BAND: band judge frozen before the first candidate
SEC_CSS = ("section{display:flow-root;height:250px}.in{height:50px;margin:20px;background:#fff}"
           ".s1{background:#e8e8e8}.s2{background:#e0e0e0}.s3{background:#d8d8d8}.s4{background:#d0d0d0}")
SEC_BODY = "".join('<section class="s%d"><div class="in"></div></section>' % i for i in (1, 2, 3, 4))
_TR = []


def truth_run():
    if not _TR:
        _TR.append(acquire_site(page(SEC_BODY, SEC_CSS), "secs"))
    return _TR[0]


def band_run():
    run = truth_run()
    B.freeze(run.dir)
    return run


def cand(css_extra):
    return site(page(SEC_BODY, SEC_CSS + css_extra))


def copy_run(run, tag):
    dst = TMP / ("runs-" + tag)
    shutil.copytree(run.dir, dst / run.id)
    (dst / run.id / B.FREEZE_NAME).unlink(missing_ok=True)
    return store.Run.open(run.id, dst)


def band_01():
    run = copy_run(truth_run(), "b01")
    try:
        B.score(run, cand(""))
        raised = False
    except B.BandJudgeNotFrozen:
        raised = True
    p = subprocess.run([sys.executable, SHIM, os.path.join(HERE, "uwre_bandjudge.py"), "score", str(run.dir), str(cand(""))], capture_output=True, text=True, timeout=300)
    return raised and p.returncode == 1 and "REFUSED" in p.stdout, "score raised before freeze=%s; CLI exit=%s %s" % (raised, p.returncode, p.stdout.strip()[:80])


def band_02():
    run = copy_run(truth_run(), "b02")
    B.freeze(run.dir)
    ok_before = B.score(run, cand(""))["verdict"]
    fp = run.dir / B.FREEZE_NAME
    doc = json.loads(fp.read_text())
    doc["band_judge_sha256"] = "0" * 64  # what the file would hold had the source been different when frozen
    fp.write_text(json.dumps(doc))
    try:
        B.score(run, cand(""))
        raised = False
    except B.BandJudgeNotFrozen as e:
        raised = "source changed" in str(e)
    return ok_before == "PASS" and raised, "scored while intact=%s; raised after hash mismatch=%s" % (ok_before, raised)


def band_03():
    r = B.score(band_run(), cand(".s2{position:relative;top:20px}"))
    secs = [f for f in r["failures"] if f["kind"] == "section" and f["node"].startswith("section")]
    return r["verdict"] == "FAIL" and bool(secs), "verdict=%s failing sections=%s bands failing=%d" % (
        r["verdict"], sorted({f["node"] for f in secs}), sum(1 for f in r["failures"] if f["kind"] == "band"))


def band_04():
    run = band_run()
    c = cand(".s3{background:#ccc}")
    m = J.measure(run, c)
    r = B.score(run, c)
    mads = {w: v["pixel_mad"] for w, v in m["per_width"].items()}
    agg_pass = m["verdict"] == "PASS" and all(v < J.THRESHOLDS["pixel_mad_max"] for v in mads.values())
    worst = {w: v.get("max_band_mad") for w, v in r["per_width"].items()}
    ok = agg_pass and r["verdict"] == "FAIL" and all(v > J.THRESHOLDS["pixel_mad_max"] for v in worst.values())
    return ok, "frozen judge verdict=%s page pixel_mad=%s; band judge verdict=%s worst band mad=%s (limit %s)" % (
        m["verdict"], mads, r["verdict"], worst, J.THRESHOLDS["pixel_mad_max"])


def band_05():
    r = B.score(band_run(), cand(""))
    ok = r["verdict"] == "PASS" and not r["failures"] and all(v["bands"] > 0 and v["sections"] == 5 for v in r["per_width"].values())
    return ok, "verdict=%s failures=%d per width=%s" % (r["verdict"], len(r["failures"]), r["per_width"])


def band_06():
    base = truth_run()
    loose = copy_run(base, "b06")
    jf = loose.dir / J.FREEZE_NAME
    doc = json.loads(jf.read_text())
    doc["thresholds"]["pixel_mad_max"] = 20.0
    jf.write_text(json.dumps(doc))
    B.freeze(loose.dir)
    c = cand(".s3{background:#ccc}")
    r_loose = B.score(loose, c)
    r_strict = B.score(band_run(), c)
    doc["thresholds"]["pixel_mad_max"] = 1.0
    jf.write_text(json.dumps(doc))  # edited after the band judge froze: must be refused
    try:
        B.score(loose, c)
        raised = False
    except B.BandJudgeNotFrozen:
        raised = True
    ok = (r_loose["thresholds_applied"]["pixel_mad_max"] == 20.0 and r_strict["thresholds_applied"]["pixel_mad_max"] == 4.0
          and r_loose["verdict"] == "PASS" and r_strict["verdict"] == "FAIL" and raised)
    return ok, "pixel_mad_max applied %s -> %s, %s; %s -> %s; edit after freeze refused=%s" % (
        20.0, r_loose["thresholds_applied"]["pixel_mad_max"], r_loose["verdict"], r_strict["thresholds_applied"]["pixel_mad_max"], r_strict["verdict"], raised)


GATES = [("V-UWRE-P5-RES-01 A/A is 0.0 and band-weighted mean equals judge.pixel_mad", res_01),
         ("V-UWRE-P5-RES-02 animation-only difference is labeled MOTION", res_02),
         ("V-UWRE-P5-RES-03 static overlay size difference is labeled STATIC", res_03),
         ("V-UWRE-P5-RES-04 random per-load colour is INCONCLUSIVE, exit 2, zero bands", res_04),
         ("V-UWRE-P5-RES-05 pinned copy decomposition agrees with pin and before record", res_05),
         ("V-UWRE-P5-RES-06 pin integrity, tamper control, no re-pin, missing is BLOCKED", res_06),
         ("V-UWRE-P5-RB-01 viewport-dependent pseudo geometry renders within frozen thresholds at 4 widths", rb_01),
         ("V-UWRE-P5-RB-02 without the per-width pseudo overrides the frozen judge fails (negative control)", rb_02),
         ("V-UWRE-P5-RB-03 pseudo only at wider widths and only at the base width both render", rb_03),
         ("V-UWRE-P5-RB-04 withheld pseudo text counted once per node, masked, identical at every width", rb_04),
         ("V-UWRE-P5-RB-05 fx2 rebuilt now is below the pinned pre-repair MAD at 1280 and 1440", rb_05),
         ("V-UWRE-P5-RB-06 Phase 3 and 4 gate files carry no pre-repair number", rb_06),
         ("V-UWRE-P5-BAND-01 scoring before the band judge is frozen is refused", band_01),
         ("V-UWRE-P5-BAND-02 a changed band judge source is refused after freezing", band_02),
         ("V-UWRE-P5-BAND-03 one section shifted 20 px fails the band judge", band_03),
         ("V-UWRE-P5-BAND-04 aggregate passes but one band fails: band judge FAILs", band_04),
         ("V-UWRE-P5-BAND-05 an identical candidate passes every band and section", band_05),
         ("V-UWRE-P5-BAND-06 thresholds come from the truth run's judge-freeze.json", band_06)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    sel = [(n, f) for n, f in GATES if n.startswith(a.only)]
    if not sel:
        print("FAIL no gate selected by --only %r" % a.only)
        return 1
    passed = 0
    for n, f in sel:
        try:
            ok, d = f()
        except Exception as e:  # a crashing gate is a failing gate, never a skip
            ok, d = False, "crashed: %s: %s" % (type(e).__name__, e)
        passed += bool(ok)
        print("%s %s :: %s" % ("PASS" if ok else "FAIL", n.split(" ")[0], d if d else ""), flush=True)
    print("%d/%d" % (passed, len(sel)))
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if passed == len(sel) else 1


if __name__ == "__main__":
    sys.exit(main())
