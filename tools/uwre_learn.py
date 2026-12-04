#!/usr/bin/env python3
"""Phase 7: ONE learning cycle against the pre-registered learning_rule.json. Through the Playwright shim:
    python3 tools/uwre_pw_shim.py tools/uwre_learn.py WORKDIR     (WORKDIR holds <train_x>.json bench results; holdout runs are written there)
Refuses if learning_rule.json changed since registration. Writes vault/programs/uwre/knowledge.json and WORKDIR/cycle.json."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))
from modules.uwre import bench, learn, store, component as C, shots as S  # noqa: E402

PROG = ROOT / "vault" / "programs" / "uwre"
RULE_SHA_PREFIX = "48009dd6"


def main(argv=None):
    args = list(argv if argv is not None else sys.argv[1:])
    if not args or args[0].startswith('-'):
        print(__doc__)
        return 0 if args and args[0] in ('-h', '--help') else 2
    work = Path(args[0])
    learn.check_rule_unchanged(PROG / "learning_rule.json", RULE_SHA_PREFIX)
    rule = json.loads((PROG / "learning_rule.json").read_text())
    cases = []
    for cid in rule["training"]["cases"]:
        r = json.loads((work / (cid + ".json")).read_text())
        cases.append({"case": cid, **r["arms"]["heal"]})
    promote, detail = learn.evaluate_training(rule, cases)
    cyc = {"training": detail, "training_promote": promote, "holdouts": {}}
    status = "REJECTED"
    evidence = {"training": detail}
    if promote:
        hu = str(PROG / "fixtures" / "holdout_url.html")
        geo = bench.run_case("holdout_geo", hu, "public_reference_study", work)
        h1 = learn.evaluate_h1(geo["arms"]["heal"], geo["arms"]["skip"])
        own = bench.run_case("holdout_owned", hu, "owned", work, arms=("heal",))
        h2 = learn.evaluate_h2(own["arms"]["heal"], learn.advise({"lessons": [{"rule_id": "L1", "status": "PROMOTED"}]}, own["geometry_only"]) != [])
        h3 = {"ran_without_error": False}
        try:
            run = store.Run.open("holdout_owned", str(work / "runs"))
            meta = C.extract(run, "ul", str(work / "comp"))
            pw = C.render_and_score(run, meta, str(work / "comp"), work / "comp_tmp", S.blank_site)
            h3 = {"ran_without_error": True, "widths": sorted(pw)}
        except Exception as e:  # recorded, not swallowed: a failed H3 rejects the lesson
            h3["error"] = "%s: %s" % (type(e).__name__, str(e)[:300])
        cyc["holdouts"] = {"H1": h1, "H2": h2, "H3": h3}
        if all(h1.values()) and all(h2.values()) and h3["ran_without_error"]:
            status = "PROMOTED"
        evidence["holdouts"] = cyc["holdouts"]
    cyc["status"] = status
    learn.record(PROG / "knowledge.json", rule, status, evidence)
    (work / "cycle.json").write_text(json.dumps(cyc, indent=1), encoding="utf-8")
    print(json.dumps(cyc, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
