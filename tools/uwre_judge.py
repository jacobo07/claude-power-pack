#!/usr/bin/env python3
"""Independent fidelity judge, run in its own process (fresh browser, fresh local server). Through the Playwright shim:
    python3 tools/uwre_pw_shim.py tools/uwre_judge.py RUN_ID OUT_DIR [--root DIR] [--freeze]
Prints a human summary and one machine line `JUDGEMENT {json}`. Exit 0 PASS, 1 FAIL, 4 judge not frozen / changed,
5 judge blind (cannot fail the negative control). It imports only the frozen judge, never the repair code."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import judge as J, store  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(prog="uwre_judge")
    p.add_argument("run_id"); p.add_argument("out_dir"); p.add_argument("--root"); p.add_argument("--freeze", action="store_true")
    a = p.parse_args(argv)
    run = store.Run.open(a.run_id, a.root)
    if a.freeze:
        J.freeze(run.dir)
    try:
        doc = J.measure(run, a.out_dir)
    except J.JudgeNotFrozen as e:
        print("JUDGE-NOT-FROZEN:", e)
        return 4
    ev = run.load_dna()["evidence"]
    origs = {w: json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text()) for w in J.run_widths(run.load_dna())}
    sc = J.selfcheck(origs, doc["ship"])
    doc["selfcheck"] = sc
    print(doc["verdict"], "; ".join(doc["reasons"]) or "all thresholds met")
    print("JUDGEMENT " + json.dumps(doc))
    if sc["blind"]:
        return 5
    return 0 if doc["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
