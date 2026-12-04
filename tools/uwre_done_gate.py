#!/usr/bin/env python3
"""UWRE done-gate: the contract's 41 DEFINITION OF DONE items as one runnable checker.

Items come from .planning/workstreams/uwre/REQUIREMENTS.md (UWRE-01..41). Claims come from
vault/programs/uwre/done_status.json: {"UWRE-NN": {"status": ..., "evidence": "path",
"probe": ["cmd", "arg", ...], "note": "..."}}.

Rules (the gate must be able to say NO):
  * No entry                      -> PENDING (never PASS).
  * VERIFIED / DONE-WITH-LIMITS   -> needs an existing evidence file AND a probe command that exits 0 now.
                                     Anything else is FAIL (a claim the gate cannot reproduce).
  * DONE-WITH-LIMITS              -> also needs a non-empty "note" naming the limit.
  * EXPERIMENTAL/BLOCKED/PENDING/OUT-OF-SCOPE/N-A -> accepted as honest statuses; need a non-empty "note".
  * Unknown status                -> FAIL.
Exit codes: 0 = no FAIL (progress mode); with --final: 0 only if every item is closed
(VERIFIED, DONE-WITH-LIMITS, EXPERIMENTAL, BLOCKED, OUT-OF-SCOPE or N-A, none PENDING) and none FAIL.
UNKNOWN, INCONCLUSIVE, BLOCKED and UNVERIFIED are never counted as PASS by the summary line.
Usage: python tools/uwre_done_gate.py [--root DIR] [--final] [--json]
"""
import argparse
import json
import os
import re
import subprocess
import sys

REQ = ".planning/workstreams/uwre/REQUIREMENTS.md"
STATUS = "vault/programs/uwre/done_status.json"
PROVEN = {"VERIFIED", "DONE-WITH-LIMITS"}
HONEST = {"EXPERIMENTAL", "BLOCKED", "PENDING", "OUT-OF-SCOPE", "N-A"}
CLOSED = PROVEN | {"EXPERIMENTAL", "BLOCKED", "OUT-OF-SCOPE", "N-A"}


def load_items(root):
    items = []
    with open(os.path.join(root, REQ), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"- \[[ x]\] \*\*(UWRE-\d{2})\*\* (.*)", line)
            if m:
                items.append((m.group(1), m.group(2).strip()))
    return items


def load_claims(root):
    p = os.path.join(root, STATUS)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def run_probe(root, probe):
    try:
        r = subprocess.run(probe, cwd=root, capture_output=True, timeout=int(os.environ.get("UWRE_PROBE_TIMEOUT", "300")), stdin=subprocess.DEVNULL)
        return r.returncode == 0, "exit=%d" % r.returncode
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, repr(e)


def judge(root, item_id, claim):
    """Return (verdict, reason). verdict in PASS-class names, PENDING, FAIL or the honest statuses."""
    if claim is None:
        return "PENDING", "no claim recorded"
    st = str(claim.get("status", "")).upper()
    note = str(claim.get("note", "")).strip()
    if st in PROVEN:
        ev = claim.get("evidence")
        probe = claim.get("probe")
        if not ev or not os.path.exists(os.path.join(root, ev)):
            return "FAIL", "%s claimed but evidence file missing: %r" % (st, ev)
        if not probe or not isinstance(probe, list):
            return "FAIL", "%s claimed without a reproducible probe" % st
        if st == "DONE-WITH-LIMITS" and not note:
            return "FAIL", "DONE-WITH-LIMITS needs a note naming the limit"
        ok, why = run_probe(root, probe)
        return (st, why) if ok else ("FAIL", "probe failed (%s): %s" % (why, " ".join(probe)))
    if st in HONEST:
        if not note:
            return "FAIL", "%s needs a note saying why" % st
        return st, note
    return "FAIL", "unknown status %r" % st


def evaluate(root):
    claims = load_claims(root)
    out = []
    for item_id, title in load_items(root):
        verdict, reason = judge(root, item_id, claims.get(item_id))
        out.append({"id": item_id, "title": title, "verdict": verdict, "reason": reason})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rows = evaluate(a.root)
    if len(rows) != 41:
        print("GATE-ERROR: expected 41 items in %s, found %d" % (REQ, len(rows)))
        return 2
    counts = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    if a.json:
        print(json.dumps({"counts": counts, "items": rows}, indent=1))
    else:
        for r in rows:
            print("%-8s %-17s %s | %s" % (r["id"], r["verdict"], r["title"][:60], r["reason"][:90]))
        print("SUMMARY " + " ".join("%s=%d" % kv for kv in sorted(counts.items())))
    if counts.get("FAIL"):
        return 1
    if a.final and any(r["verdict"] not in CLOSED for r in rows):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
