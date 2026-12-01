#!/usr/bin/env python3
"""Demand/Research-family gate (inheritable from UDIE). Reads a done-gate JSON report and enforces the family invariants:
  1. every gate PASS carries non-empty evidence;
  2. no gate is PASS while its evidence starts with PARTIAL or mentions BLOCKED;
  3. a report whose summary says ALL_MANDATORY_PASS must have zero non-PASS gates.
Exit 0 = invariants hold (this is NOT a claim that the project is done); exit 1 = violation. Stdlib only."""
import json
import sys


def check(report: dict) -> list:
    bad = []
    gates = report.get("gates", [])
    for g in gates:
        ev = (g.get("evidence") or "").strip()
        if g.get("status") == "PASS":
            if not ev:
                bad.append(f"gate {g.get('id')}: PASS without evidence")
            if ev.upper().startswith("PARTIAL") or "BLOCKED" in ev.upper():
                bad.append(f"gate {g.get('id')}: PASS whose evidence is qualified partial/blocked")
    if report.get("final_status_hint") == "ALL_MANDATORY_PASS" and any(g.get("status") != "PASS" for g in gates):
        bad.append("final_status_hint says ALL_MANDATORY_PASS but a gate is not PASS")
    if not gates:
        bad.append("report has no gates")
    return bad


if __name__ == "__main__":
    problems = check(json.load(open(sys.argv[1], encoding="utf-8")))
    print("\n".join(problems) if problems else "demand/research family invariants hold")
    sys.exit(1 if problems else 0)
