#!/usr/bin/env python3
"""Score activation.decide against a pre-registered scenario file (kobimcp contracts).

Usage: python tools/activation_benchmark.py <scenarios.json> [--out results.json]
Exit 0 when the file's pass criteria hold (precision >= 0.90, recall >= 0.90, no activation on
any negative), 1 otherwise. Only the capabilities named in `kobimcp_caps` are scored.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.capability_runtime import activation as A  # noqa: E402

MIN_PRECISION = 0.90
MIN_RECALL = 0.90


def score(scenarios: dict) -> dict:
    os.environ.pop(A.DEPTH_ENV, None)
    caps = set(scenarios["kobimcp_caps"])
    rows, tp, fp, fn = [], 0, 0, 0
    for s in scenarios["single"]:
        d, _ = A.decide(s["prompt"], s.get("paths", []), A.ActivationState())
        got, exp = set(d.active) & caps, set(s["expect"])
        t, f, n = len(got & exp), len(got - exp), len(exp - got)
        tp, fp, fn = tp + t, fp + f, fn + n
        rows.append({"id": s["id"], "kind": s["kind"], "expected": sorted(exp), "got": sorted(got),
                     "pass": f == 0 and n == 0, "reason": d.reason})
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    neg_fired = [r["id"] for r in rows if r["kind"] == "negative" and r["got"]]
    mids = []
    for m in scenarios.get("mid_session", []):
        st, steps = A.ActivationState(), []
        for i, step in enumerate(m["steps"]):
            d, st = A.decide(step["prompt"], step.get("paths", []), st)
            new = sorted(set(d.new) & caps)
            steps.append({"step": i, "pass": d.action == step["expect_action"] and new == sorted(step["expect_new"]),
                          "got_action": d.action, "got_new": new})
        mids.append({"id": m["id"], "pass": all(s["pass"] for s in steps), "steps": steps})
    ok = (precision is not None and precision >= MIN_PRECISION and recall is not None
          and recall >= MIN_RECALL and not neg_fired and all(m["pass"] for m in mids))
    return {"precision": precision, "recall": recall, "tp": tp, "fp": fp, "fn": fn,
            "negatives_fired": neg_fired, "pass": ok,
            "single_pass": sum(r["pass"] for r in rows), "single_total": len(rows), "rows": rows,
            "mid_pass": sum(m["pass"] for m in mids), "mid_total": len(mids), "mids": mids}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    res = score(json.loads(Path(a.scenarios).read_text(encoding="utf-8")))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("precision", "recall", "tp", "fp", "fn",
                                          "negatives_fired", "single_pass", "single_total",
                                          "mid_pass", "mid_total", "pass")}))
    for r in res["rows"]:
        if not r["pass"]:
            print("MISS", r["id"], "expected", r["expected"], "got", r["got"])
    for m in res["mids"]:
        for s in m["steps"]:
            if not s["pass"]:
                print("MID-FAIL", m["id"], s)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
