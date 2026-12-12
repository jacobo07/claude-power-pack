#!/usr/bin/env python3
"""V-REVIEW-DEDUPE-* -- one observation, one deduction (backlog D48-B10), both poles.

Fermento (2026-11-30): one page bound as 7 HTML files folded the same render facts 8 times and scored BLOCK 0.
Run: python tools/test_cdio_review_dedupe.py   (exit 0 = all pass)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from modules.cdio import scorer  # noqa: E402
import design_review_record as rec  # noqa: E402

RESULTS: list = []
WEIGHT = "3 viewport(s) over the 1953 KB page budget: desktop: 5726 KB (heaviest gsap.js 612 KB)"


def ok(name: str, cond: bool, detail="") -> None:
    RESULTS.append(bool(cond))
    print("  %s %-44s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(detail)[:300]))


def v(criterion, observed, severity="minor", status="fail", dimension="ux"):
    return scorer.Verdict(criterion=criterion, dimension=dimension, status=status, severity=severity,
                          observed=observed, recommendation="fix")


def main() -> int:
    same = [v("RENDER-PAGE-WEIGHT", WEIGHT) for _ in range(8)] + [v("RENDER-HORIZONTAL-OVERFLOW", "phone: 412px",
                                                                     "major") for _ in range(8)]
    out, dup = rec.dedupe_observations(same)
    ok("V-REVIEW-DEDUPE-SAME-OBSERVATION-ONCE", len(out) == 2 and dup == 14, (len(out), dup))
    ws = rec.dedupe_observations([v("RENDER-PAGE-WEIGHT", WEIGHT), v("RENDER-PAGE-WEIGHT", WEIGHT.replace(" ", "  "))])
    ok("V-REVIEW-DEDUPE-WHITESPACE-IS-SAME", len(ws[0]) == 1, ws)
    diff = rec.dedupe_observations([v("RENDER-HORIZONTAL-OVERFLOW", "phone: 412px", "major"),
                                    v("RENDER-HORIZONTAL-OVERFLOW", "phone: 520px", "major")])
    ok("V-REVIEW-DEDUPE-DIFFERENT-OBSERVATION-COUNTS", len(diff[0]) == 2 and diff[1] == 0, diff)
    sev = rec.dedupe_observations([v("X", "o", "minor"), v("X", "o", "major")])
    ok("V-REVIEW-DEDUPE-SEVERITY-IS-PART-OF-KEY", len(sev[0]) == 2, sev)
    st = rec.dedupe_observations([v("X", "o", status="pass"), v("X", "o", status="fail")])
    ok("V-REVIEW-DEDUPE-FAIL-NOT-HIDDEN-BY-PASS", any(x.status == "fail" for x in st[0]), st)
    before = scorer.score_review(same).score
    after = scorer.score_review(out).score
    ok("V-REVIEW-DEDUPE-SCORE-NOT-MULTIPLIED", after > before and after == 100 - 8 - 2, (before, after))
    failed = RESULTS.count(False)
    print("\nV-REVIEW-DEDUPE: %d passed, %d failed" % (len(RESULTS) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
