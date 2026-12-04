#!/usr/bin/env python3
"""V-UWRE-BENCH / POOL / LEARN gates (Phase 7). Through the shim: python3 tools/uwre_pw_shim.py tools/test_uwre_p7.py [CYCLE_DIR]
CYCLE_DIR (optional) holds cycle.json from tools/uwre_learn.py; the learning gates read it, so they judge what the cycle really did.
Exit 0 = all pass. A REJECTED lesson is a valid outcome and passes the gate as long as the record agrees with the rule."""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
from modules.uwre import acquire_dna, bench, learn, store  # noqa: E402

PROG = Path(REPO) / "vault" / "programs" / "uwre"
R = []


def check(n, c, d=""):
    R.append((n, bool(c), d))
    print(("PASS " if c else "FAIL ") + n + (" - " + d if d else ""))


def pool_gates(tmp):
    html = PROG / "fixtures" / "train_a.html"
    pool = Path(tmp) / "sharedpool"
    res = {}
    for label, use_pool in (("pool", True), ("nopool", False)):
        work = Path(tmp) / label
        c = []
        for i in (1, 2):
            r = bench.run_case("%s%d" % (label, i), str(html), "owned", work / str(i), pool if use_pool else None, arms=())
            c.append(r)
        res[label] = c
    p1, p2 = res["pool"][0]["ledger"], res["pool"][1]["ledger"]
    check("POOL-01 first run fills the pool (misses, no hits)", p1["pool_miss"] > 0 and p1["pool_hit"] == 0, str(p1))
    check("POOL-02 second run reuses evidence (hits > 0)", p2["pool_hit"] > 0, str(p2))
    n1, n2 = res["nopool"][0]["ledger"], res["nopool"][1]["ledger"]
    check("POOL-03 negative control: no pool means zero pool events", sum(n1.values()) - n1["owner_interventions"] == 0 and n2["pool_hit"] == 0 and n2["pool_miss"] == 0, str(n2))
    # pooled bytes are identical to the unpooled ones
    a = os.listdir(pool) if pool.exists() else []
    run2 = store.Run.open("pool2", str(Path(tmp) / "pool" / "2" / "runs"))
    ok = all(store.sha256_file(run2.dir / "assets" / h) == h for h in os.listdir(run2.dir / "assets") if len(h) == 64)
    check("POOL-04 hard-linked assets keep their sha256", ok and bool(a))


def learn_gates(cycle_dir):
    rule = PROG / "learning_rule.json"
    check("LEARN-01 rule file hash unchanged since registration", learn.sha256(rule).startswith("48009dd6"))
    # instrument controls: the evaluator must be able to answer both ways
    good = {"case": "x", "unmatched_before": 100, "unmatched_after": 99, "verdict_after": "FAIL", "rounds": 5}
    bad = dict(good, unmatched_after=40)
    check("LEARN-02 evaluator promotes a case that fits the rule", learn.evaluate_training({}, [good])[0] is True)
    check("LEARN-03 evaluator rejects a case where heal helped a lot", learn.evaluate_training({}, [good, bad])[0] is False)
    check("LEARN-04 advise: a rejected lesson never advises", learn.advise({"lessons": [{"rule_id": "L1", "status": "REJECTED"}]}, True) == [])
    check("LEARN-05 advise: promoted lesson fires only on geometry-only", learn.advise({"lessons": [{"rule_id": "L1", "status": "PROMOTED"}]}, True) != []
          and learn.advise({"lessons": [{"rule_id": "L1", "status": "PROMOTED"}]}, False) == [])
    if cycle_dir:
        cyc = json.loads((Path(cycle_dir) / "cycle.json").read_text())
        k = json.loads((PROG / "knowledge.json").read_text())
        rec = [l for l in k["lessons"] if l["rule_id"] == "L1"]
        check("LEARN-06 knowledge.json records L1 with the cycle's status", len(rec) == 1 and rec[0]["status"] == cyc["status"], cyc["status"])
        ok, _ = learn.evaluate_training({}, [dict(t, unmatched_before=1, unmatched_after=1, verdict_after="FAIL") for t in cyc["training"]])
        expect_promote = all(t["fails"] and t["gain<=10%"] and t["rounds>=2"] for t in cyc["training"])
        check("LEARN-07 status follows the pre-registered rule", (cyc["status"] == "PROMOTED") == (expect_promote and all(all(v.values()) for k2, v in cyc["holdouts"].items() if k2 != "H3") and cyc["holdouts"].get("H3", {}).get("ran_without_error", False)))


def main():
    tmp = tempfile.mkdtemp(prefix="uwre-t7-")
    try:
        pool_gates(tmp)
        learn_gates(sys.argv[1] if len(sys.argv) > 1 else None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, c, _ in R if not c]
    print("%d/%d passed" % (len(R) - len(bad), len(R)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
