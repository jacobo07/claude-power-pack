#!/usr/bin/env python3
"""V-UWRE-DNA/STORE/CLASS/ADAPT/ROUTE gates (Phase 2). Run: python3 -I tools/test_uwre_p2.py. Every rule has a mutation that must FAIL."""
import copy
import json
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
from modules.uwre import adapters, classifier, dna as D, store  # noqa: E402

R = []


def check(n, c, d=""):
    R.append((n, bool(c), d))


H = "a" * 64
NOW = "2026-12-01T00:00:00Z"


def good():
    d = D.new_dna("r1", {"kind": "url", "ref": "https://x.test", "rights": {
        "licence_observed": {"status": "not_checked", "value": None},
        "robots": {"status": "checked", "value": "allowed", "checked_at": NOW, "evidence": [D.ev("e1", "robots.txt")]},
        "terms_ref": {"status": "not_checked", "value": None},
        "allowed_use": {"status": "checked", "value": "authorised_clone", "checked_at": NOW, "evidence": [D.ev("e1", "x")]}}},
        [{"stage": "acquire", "tool": "playwright", "version": "1", "at": NOW}])
    d["evidence"]["e1"] = {"kind": "computed_style", "path": "assets/" + H, "sha256": H, "captured_at": NOW, "tool": "playwright", "tool_version": "1"}
    d["evidence"]["e2"] = {"kind": "llm", "path": "assets/" + H, "sha256": H, "captured_at": NOW, "tool": "playwright", "tool_version": "1"}
    d["tokens"] = {"bg": D.observed("#0b0b0b", 0.95, [D.ev("e1", "body{background-color}")]),
                   "accent": D.inferred("#c9a86a", 0.6, [D.ev("e2", "palette guess")], "dominant warm hue"),
                   "radius": D.unknown("not measured")}
    d["coverage"]["tokens"] = {"state": "partial", "reason": "colours only"}
    return d


def codes(d):
    return {e[1] for e in D.validate(d)["errors"]}


def mut(fn):
    d = good(); fn(d); return codes(d)


def main():
    v = D.validate(good())
    check("V-UWRE-DNA-01 valid document passes", v["ok"] and v["counts"] == {"observed": 1, "inferred": 1, "unknown": 1}, v)
    check("V-UWRE-DNA-02 empty new_dna passes", D.validate(D.new_dna("r", {"kind": "url", "ref": "u", "rights": {k: {"status": "not_checked", "value": None} for k in D.RIGHTS_FIELDS}}, [{"stage": "init", "tool": "t", "version": "1", "at": NOW}]))["ok"])
    cases = {
        "guess laundered: observed on llm evidence only": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [D.ev("e2", "x")])), "OBSERVED_WITHOUT_MEASURED_EVIDENCE"),
        "observed without locator": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [{"id": "e1", "locator": ""}])), "BAD_EVIDENCE_REF"),
        "observed no evidence": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [])), "NO_EVIDENCE"),
        "dangling evidence": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [D.ev("zz", "x")])), "DANGLING_EVIDENCE"),
        "inferred above cap": (lambda d: d["tokens"].__setitem__("accent", D.inferred("#fff", .95, [D.ev("e2", "x")], "b")), "INFERRED_ABOVE_CAP"),
        "inferred no basis": (lambda d: d["tokens"].__setitem__("accent", D.fact("#fff", "inferred", .5, [D.ev("e2", "x")])), "INFERRED_NO_BASIS"),
        "unknown carries a number (absent->0)": (lambda d: d["tokens"].__setitem__("radius", D.fact(0, "unknown", 0)), "UNKNOWN_HAS_VALUE"),
        "unknown with confidence": (lambda d: d["tokens"].__setitem__("radius", D.fact(None, "unknown", .3)), "UNKNOWN_HAS_CONFIDENCE"),
        "observed null value": (lambda d: d["tokens"].__setitem__("bg", D.observed(None, .9, [D.ev("e1", "x")])), "NULL_VALUE_NOT_UNKNOWN"),
        "composite value hides absent": (lambda d: d["tokens"].__setitem__("bg", D.observed({"duration": 0, "easing": None}, .9, [D.ev("e1", "x")])), "NON_SCALAR_OR_EMPTY_VALUE"),
        "empty string observed": (lambda d: d["tokens"].__setitem__("bg", D.observed("", .9, [D.ev("e1", "x")])), "NON_SCALAR_OR_EMPTY_VALUE"),
        "observed with basis": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [D.ev("e1", "x")], basis="because")), "OBSERVED_HAS_BASIS"),
        "observed but contradicted": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [D.ev("e1", "x")], contradicted_by=["e2"])), "OBSERVED_CONTRADICTED"),
        "bare leaf value": (lambda d: d["tokens"].__setitem__("bg", "#fff"), "BARE_VALUE"),
        "bad when": (lambda d: d["tokens"].__setitem__("bg", D.observed("#fff", .9, [D.ev("e1", "x")], when={"mood": 1})), "BAD_WHEN"),
        "covered but only unknown": (lambda d: (d["layout"].__setitem__("a", D.unknown()), d["coverage"].__setitem__("layout", {"state": "covered", "reason": "r"})), "COVERED_WITHOUT_EVIDENCE"),
        "not_attempted holding facts": (lambda d: d["coverage"].__setitem__("tokens", {"state": "not_attempted", "reason": "r"}), "UNATTEMPTED_BUT_HAS_FACTS"),
        "coverage reason missing": (lambda d: d["coverage"].__setitem__("motion", {"state": "blocked", "reason": ""}), "BAD_COVERAGE"),
        "missing section": (lambda d: d.pop("motion"), "MISSING_SECTION"),
        "motion row missing keys": (lambda d: (d["motion"].__setitem__("row1", {"target": D.unknown()}), d["coverage"].__setitem__("motion", {"state": "blocked", "reason": "r"})), "NODE_MISSING_KEYS"),
        "bad sha256 evidence": (lambda d: d["evidence"]["e1"].__setitem__("sha256", "zz"), "BAD_SHA256"),
        "bad evidence kind": (lambda d: d["evidence"]["e1"].__setitem__("kind", "vibes"), "BAD_EVIDENCE_RECORD"),
        "evidence tool not in provenance": (lambda d: d["evidence"]["e1"].__setitem__("tool", "ghost"), "EVIDENCE_TOOL_NOT_IN_PROVENANCE"),
        "junk provenance": (lambda d: d["provenance"].__setitem__("produced_by", ["junk"]), "BAD_PROVENANCE_ROW"),
        "file source without sha": (lambda d: d["source"].update({"kind": "video"}), "FILE_SOURCE_WITHOUT_SHA256"),
        "rights checked without value": (lambda d: d["source"]["rights"]["robots"].update({"value": None}), "CHECKED_WITHOUT_VALUE"),
        "rights checked without evidence": (lambda d: d["source"]["rights"]["robots"].update({"evidence": []}), "CHECKED_WITHOUT_TIME_OR_EVIDENCE"),
        "robots n/a on url": (lambda d: d["source"]["rights"]["robots"].update({"status": "not_applicable", "value": None}), "ROBOTS_NA_ON_URL"),
        "allowed_use free text": (lambda d: d["source"]["rights"]["allowed_use"].update({"value": "sure why not"}), "BAD_ALLOWED_USE"),
        "unsupported major": (lambda d: d.update({"dna_version": "2.0"}), "UNSUPPORTED_MAJOR"),
        "missing run_id": (lambda d: d.pop("run_id"), "MISSING_RUN_ID"),
    }
    for name, (fn, code) in cases.items():
        got = mut(fn)
        check("V-UWRE-DNA-NEG %s => %s" % (name, code), code in got, got)
    d = good(); d["dna_version"] = "1.7"; d["surprise"] = 1
    w = D.validate(d)
    check("V-UWRE-DNA-03 newer minor + unknown key are warnings, not errors", w["ok"] and {x[1] for x in w["warnings"]} == {"NEWER_MINOR", "UNKNOWN_TOP_KEY"}, w)
    row = good(); row["motion"] = {"r1": {k: D.observed("x", .9, [D.ev("e1", "t")]) for k in D.SHAPES["motion"]}}
    row["coverage"]["motion"] = {"state": "partial", "reason": "one row"}
    check("V-UWRE-DNA-04 complete motion row passes shape check", D.validate(row)["ok"], D.validate(row)["errors"])
    check("V-UWRE-DNA-05 rights_ok true when established, false when not", D.rights_ok(good())[0] and not D.rights_ok(D.new_dna("r", {"kind": "url", "ref": "u", "rights": {}}, []))[0])
    check("V-UWRE-DNA-06 migrate identity and refusal", D.migrate(good())["run_id"] == "r1" and _raises(lambda: D.migrate({"dna_version": "0.9"})))

    # store: create, ledger, resume skip, interrupted/failed re-run, atomicity, assets
    root = tempfile.mkdtemp(prefix="uwre-store-")
    r = store.Run.create("s1", {"kind": "url", "ref": "u"}, root)
    n = {"a": 0}
    def stage():
        n["a"] += 1; return {"n": n["a"]}
    _, ran1 = r.run_stage("acq", stage, {"u": 1}); _, ran2 = r.run_stage("acq", stage, {"u": 1}); _, ran3 = r.run_stage("acq", stage, {"u": 2})
    check("V-UWRE-STORE-01 done stage skipped on resume, re-run on changed input", (ran1, ran2, ran3) == (True, False, True) and n["a"] == 2, (ran1, ran2, ran3, n))
    def boom(): raise RuntimeError("x")
    check("V-UWRE-STORE-02 failure is recorded and re-raised", _raises(lambda: r.run_stage("bad", boom, {})) and r.stage_states()["bad"]["state"] == "failed")
    r._log("half", "started", {"inputs": {}})
    check("V-UWRE-STORE-03 a started-never-finished stage reads interrupted and re-runs", r.stage_states()["half"]["state"] == "interrupted" and r.run_stage("half", lambda: 1, {})[1])
    check("V-UWRE-STORE-04 duplicate create refused; bad id refused", _raises(lambda: store.Run.create("s1", {}, root)) and _raises(lambda: store.Run("../x", root)))
    with open(os.path.join(r.dir, "ledger.jsonl"), "a") as fh: fh.write("{torn line")
    check("V-UWRE-STORE-05 torn ledger line surfaces as corrupt_line, not a crash", any(e.get("event") == "corrupt_line" for e in r.events()))
    src = os.path.join(root, "blob.bin"); open(src, "wb").write(b"hello")
    a = r.put_asset(src, "file")
    ev = {"e": a}
    check("V-UWRE-STORE-06 asset content-addressed and verifies", a["sha256"] == __import__("hashlib").sha256(b"hello").hexdigest() and r.verify_assets(ev) == [])
    open(r.dir / a["path"], "wb").write(b"tampered")
    check("V-UWRE-STORE-07 tampered asset detected (negative control)", r.verify_assets(ev) == [("e", "HASH_MISMATCH")])
    os.remove(r.dir / a["path"])
    check("V-UWRE-STORE-08 missing asset detected", r.verify_assets(ev) == [("e", "MISSING_ASSET")])
    r.save_dna(good())
    check("V-UWRE-STORE-09 dna round trip", r.load_dna()["run_id"] == "r1")

    # classifier
    tmp = tempfile.mkdtemp(prefix="uwre-cls-")
    def touch(p, b=b"x"): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
    touch(tmp + "/a.mp4"); touch(tmp + "/b.png"); touch(tmp + "/c.tsx"); touch(tmp + "/shots/1.png"); touch(tmp + "/shots/2.png"); touch(tmp + "/proj/index.html"); touch(tmp + "/z.xyz"); touch(tmp + "/empty/n.txt")
    k = lambda x, h=None: classifier.classify(x, h)["kind"]
    check("V-UWRE-CLASS-01 each kind classified", (k("https://a.test"), k(tmp + "/a.mp4"), k(tmp + "/b.png"), k(tmp + "/c.tsx"), k(tmp + "/shots"), k(tmp + "/proj")) == ("url", "video", "screenshots", "component", "screenshots", "project"))
    check("V-UWRE-CLASS-02 unplaceable input is None, never a default", (k(tmp + "/z.xyz"), k(tmp + "/empty"), k(tmp + "/nope"), k("not a thing")) == (None, None, None, None))
    check("V-UWRE-CLASS-03 bad hint refused; every kind states a limit", k("https://a.test", "zzz") is None and all(classifier.classify(x)["limit"] for x in ("https://a.test", tmp + "/a.mp4")))

    # adapters
    ad = adapters.check_all()
    check("V-UWRE-ADAPT-01 four vendored skills found with matching hash", all(ad[n]["state"] == "found" for n in adapters.VENDORED), ad)
    notice = REPO + "/skills/anydesign/NOTICE.md"; orig = open(notice).read()
    try:
        open(notice, "w").write(re.sub(r"`[0-9a-f]{64}`", "`" + "0" * 64 + "`", orig))
        bad = adapters.check_all()["anydesign"]["state"]
    finally:
        open(notice, "w").write(orig)
    check("V-UWRE-ADAPT-02 a wrong recorded hash is reported (negative control)", bad == "hash_mismatch", bad)
    check("V-UWRE-ADAPT-03 every vendored skill has a licence file or Owner-authored statement", all(("LICENSE" in os.listdir(REPO + "/skills/" + n)) or "Owner-authored" in open(REPO + "/skills/%s/NOTICE.md" % n).read() for n in adapters.VENDORED))

    # route
    routes = json.load(open(REPO + "/vault/config/design_routes.json"))["surfaces"]
    rx = re.compile(routes["reconstruction"]["prompt"], re.I)
    pos = ["clone this website from a screen recording", "reconstruct the landing page from this URL", "clona esta web a partir de un video", "/uwre exact https://x.com"]
    neg = ["fix the login page", "make a website for my bakery", "build a landing page for a SaaS", "copy the file to the server"]
    check("V-UWRE-ROUTE-01 reconstruction kind matches reconstruction asks", all(rx.search(p) for p in pos))
    check("V-UWRE-ROUTE-02 and not ordinary web asks", not any(rx.search(p) for p in neg), [p for p in neg if rx.search(p)])
    check("V-UWRE-ROUTE-03 required skill exists with a card", os.path.exists(REPO + "/skills/uwre/SKILL.md") and os.path.exists(REPO + "/commands/uwre.md"))

    failed = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("%s %s %s" % ("PASS" if ok else "FAIL", n, "" if ok else d))
    print("TOTAL %d PASS %d FAIL %d" % (len(R), len(R) - len(failed), len(failed)))
    return 1 if failed else 0


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


if __name__ == "__main__":
    sys.exit(main())
