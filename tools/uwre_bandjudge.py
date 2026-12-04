#!/usr/bin/env python3
"""Band judge CLI. Run through the shim: python3 tools/uwre_pw_shim.py tools/uwre_bandjudge.py <cmd> ...
  freeze TRUTH_RUN_DIR                       record the band judge before the first candidate
  score TRUTH_RUN_DIR REBUILD_DIR [OUT_JSON] exit 0 PASS, 1 FAIL or refused (not frozen / changed)"""
import json
import os
import sys
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import bandjudge as B, store  # noqa: E402


def main(argv):
    if len(argv) < 2 or argv[0] not in ("freeze", "score"):
        print(__doc__)
        return 2
    tr = Path(argv[1])
    try:
        if argv[0] == "freeze":
            print(json.dumps(B.freeze(tr)))
            return 0
        run = store.Run.open(tr.name, tr.parent)
        res = B.score(run, argv[2])
    except B.BandJudgeNotFrozen as e:
        print("REFUSED: %s" % e)
        return 1
    if len(argv) > 3:
        Path(argv[3]).write_text(json.dumps(res, indent=1))
    print(json.dumps({"verdict": res["verdict"], "failures": len(res["failures"]), "per_width": res["per_width"]}))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
