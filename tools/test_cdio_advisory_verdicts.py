#!/usr/bin/env python3
"""V-ADV-VERDICT-* -- the CDIO visual advisory says what the gate's verdict means, per verdict (backlog B55).

The advisory used to tell APPROVE, REVISE, SKIP and ABSTAIN alike that the DESIGN.md "clears the anti-slop floor".
Drives hooks/cdio_visual_advisory.js adviseReview() through node for each verdict.
Run: python tools/test_cdio_advisory_verdicts.py   (exit 0 = all pass)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "cdio_visual_advisory.js"
CLEARS = "clears the anti-slop floor"
RESULTS: list = []


def ok(name: str, cond: bool, detail="") -> None:
    RESULTS.append(bool(cond))
    print("  %s %-40s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(detail)[:300]))


def advise(verdict: str, score) -> str:
    js = ("const m=require(%s);process.stdout.write(m.adviseReview('site/index.html',"
          "{verdict:%s,score:%s,design_md:'DESIGN.md'}))") % (json.dumps(str(HOOK)), json.dumps(verdict),
                                                             json.dumps(score))
    r = subprocess.run([shutil.which("node") or "node", "-e", js], capture_output=True, text=True,
                       encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise SystemExit("node failed: " + r.stderr[-400:])
    return r.stdout


def main() -> int:
    a = advise("APPROVE", 92)
    ok("V-ADV-VERDICT-APPROVE-CLEARS", CLEARS in a, a)
    r = advise("REVISE", 74)
    ok("V-ADV-VERDICT-REVISE-NOT-CLEAR", CLEARS not in r and "does NOT clear" in r, r)
    for v in ("SKIP", "ABSTAIN"):
        t = advise(v, None)
        ok("V-ADV-VERDICT-%s-UNASSESSED" % v, CLEARS not in t and "UNASSESSED" in t and "not a pass" in t, t)
    u = advise("WEIRD", 50)
    ok("V-ADV-VERDICT-UNKNOWN-UNASSESSED", CLEARS not in u and "unassessed" in u, u)
    ok("V-ADV-VERDICT-ALL-NAME-REVIEW", all("cdio-reviewer" in x for x in (a, r, u)))
    failed = RESULTS.count(False)
    print("\nV-ADV-VERDICT: %d passed, %d failed" % (len(RESULTS) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
