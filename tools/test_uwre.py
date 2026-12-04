#!/usr/bin/env python3
"""V-UWRE-* gates for UWRE. Run: python tools/test_uwre.py (exit 0 = all pass).

Each gate is driven from both poles: a positive control that must pass and a negative control
that must fail, so a gate that cannot say NO is caught here (instrument-before-claim).
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import uwre_done_gate as g  # noqa: E402

REPO = os.path.dirname(HERE)
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))


def sandbox(claims):
    d = tempfile.mkdtemp(prefix="uwre-gate-")
    os.makedirs(os.path.join(d, os.path.dirname(g.REQ)))
    os.makedirs(os.path.join(d, os.path.dirname(g.STATUS)))
    shutil.copy(os.path.join(REPO, g.REQ), os.path.join(d, g.REQ))
    if claims is not None:
        with open(os.path.join(d, g.STATUS), "w", encoding="utf-8") as f:
            json.dump(claims, f)
    return d


def verdicts(root):
    return {r["id"]: r["verdict"] for r in g.evaluate(root)}


def main():
    # V-UWRE-GATE-01: 41 items parsed from the real requirements file.
    items = g.load_items(REPO)
    check("V-UWRE-GATE-01 parses 41 items UWRE-01..41",
          len(items) == 41 and items[0][0] == "UWRE-01" and items[-1][0] == "UWRE-41", len(items))

    # V-UWRE-GATE-02 (negative): empty claims -> every item PENDING, --final refuses, progress mode accepts.
    d = sandbox({})
    v = verdicts(d)
    check("V-UWRE-GATE-02 no claims => all PENDING", set(v.values()) == {"PENDING"})
    check("V-UWRE-GATE-02b --final exits 1 when PENDING remain", g.main(["--root", d, "--final"]) == 1)
    check("V-UWRE-GATE-02c progress mode exits 0 with only PENDING", g.main(["--root", d]) == 0)
    shutil.rmtree(d)

    # V-UWRE-GATE-03 (positive): a reproducible claim passes.
    d = sandbox({"UWRE-01": {"status": "VERIFIED", "evidence": g.REQ,
                             "probe": [sys.executable, "-c", "import sys; sys.exit(0)"]}})
    check("V-UWRE-GATE-03 reproducible VERIFIED accepted", verdicts(d)["UWRE-01"] == "VERIFIED")
    shutil.rmtree(d)

    # V-UWRE-GATE-04 (negative): VERIFIED whose probe fails is FAIL (claim not reproducible).
    d = sandbox({"UWRE-01": {"status": "VERIFIED", "evidence": g.REQ,
                             "probe": [sys.executable, "-c", "import sys; sys.exit(3)"]}})
    check("V-UWRE-GATE-04 failing probe => FAIL", verdicts(d)["UWRE-01"] == "FAIL")
    check("V-UWRE-GATE-04b any FAIL => exit 1", g.main(["--root", d]) == 1)
    shutil.rmtree(d)

    # V-UWRE-GATE-05 (negative): VERIFIED with missing evidence or no probe is FAIL.
    d = sandbox({"UWRE-01": {"status": "VERIFIED", "evidence": "nope.md", "probe": [sys.executable, "-c", "0"]},
                 "UWRE-02": {"status": "VERIFIED", "evidence": g.REQ}})
    v = verdicts(d)
    check("V-UWRE-GATE-05 missing evidence / no probe => FAIL", v["UWRE-01"] == "FAIL" and v["UWRE-02"] == "FAIL")
    shutil.rmtree(d)

    # V-UWRE-GATE-06: honest statuses need a note; unknown status is FAIL; limits need a note.
    d = sandbox({"UWRE-01": {"status": "BLOCKED"},
                 "UWRE-02": {"status": "BLOCKED", "note": "needs owner licence decision"},
                 "UWRE-03": {"status": "SHIPPED"},
                 "UWRE-04": {"status": "DONE-WITH-LIMITS", "evidence": g.REQ,
                             "probe": [sys.executable, "-c", "0"]}})
    v = verdicts(d)
    check("V-UWRE-GATE-06 note rules and unknown status",
          v["UWRE-01"] == "FAIL" and v["UWRE-02"] == "BLOCKED" and v["UWRE-03"] == "FAIL" and v["UWRE-04"] == "FAIL", v)
    shutil.rmtree(d)

    # V-UWRE-GATE-07: the repo's own claims file (if present) must not FAIL.
    real = g.evaluate(REPO)
    bad = [r["id"] for r in real if r["verdict"] == "FAIL"]
    check("V-UWRE-GATE-07 repo claims reproduce (no FAIL)", not bad, bad)

    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print("%s %s %s" % ("PASS" if ok else "FAIL", name, "" if ok else detail))
    print("TOTAL %d PASS %d FAIL %d" % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
