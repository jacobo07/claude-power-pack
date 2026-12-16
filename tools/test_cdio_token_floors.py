#!/usr/bin/env python3
"""V-TOKEN-FLOOR-* -- the design gate reads the DESIGN.md tokens' contrast and spacing grid (backlog B57).

Driven through tools/design_gate.design_gate(), the entrypoint the PreToolUse hook calls. Both poles, plus the
absent case: no `on-*` pair and no declared spacing base add no verdict, so such a project scores as before.
Run: python tools/test_cdio_token_floors.py   (exit 0 = all pass)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import design_gate as dg  # noqa: E402

TEMPLATE = (ROOT / "modules" / "design-md" / "DESIGN.md.template").read_text(encoding="utf-8")
RESULTS: list = []


def ok(name: str, cond: bool, detail="") -> None:
    RESULTS.append(bool(cond))
    print("  %s %-42s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(detail)[:300]))


def gate(text: str) -> dict:
    d = tempfile.mkdtemp(prefix="v-token-")
    p = Path(d) / "DESIGN.md"
    p.write_text(text, encoding="utf-8")
    return dg.design_gate(str(p))


def crit(out: dict, prefix: str) -> list:
    """design_gate() reports verdicts split by outcome: passed, critical, major, minor."""
    every = [v for k in ("passed", "critical", "major", "minor") for v in (out.get(k) or []) if isinstance(v, dict)]
    return [v for v in every if str(v.get("criterion", "")).startswith(prefix)]


def main() -> int:
    base = gate(TEMPLATE)
    ok("V-TOKEN-FLOOR-TEMPLATE-PAIR-PASSES", any(v["status"] == "pass" for v in crit(base, "token-contrast-on-surface")),
       crit(base, "token-contrast"))
    ok("V-TOKEN-FLOOR-TEMPLATE-NOT-BLOCKED", base.get("verdict") != "BLOCK", base.get("verdict"))
    low = TEMPLATE.replace('on-surface: "#191817"', 'on-surface: "#d9d6cf"')
    out = gate(low)
    bad = [v for v in crit(out, "token-contrast-on-surface") if v["status"] == "fail"]
    ok("V-TOKEN-FLOOR-LOW-CONTRAST-CRITICAL", bad and bad[0].get("severity") == "critical", crit(out, "token-contrast"))
    ok("V-TOKEN-FLOOR-LOW-CONTRAST-BLOCKS", out.get("verdict") == "BLOCK", out.get("verdict"))
    nopair = gate(TEMPLATE.replace('  on-surface: "#191817"\n', ""))
    ok("V-TOKEN-FLOOR-NO-PAIR-NO-VERDICT", not crit(nopair, "token-contrast"), crit(nopair, "token-contrast"))
    ok("V-TOKEN-FLOOR-NO-PAIR-SAME-SCORE", nopair.get("score") == base.get("score"), (nopair.get("score"), base.get("score")))
    spaced = TEMPLATE.replace("colors:\n", "spacing:\n  base: 4px\n  sm: 8px\n  md: 18px\n  lg: 32px\ncolors:\n", 1)
    sv = crit(gate(spaced), "token-spacing-grid")
    ok("V-TOKEN-FLOOR-OFF-GRID-MINOR", sv and sv[0]["status"] == "fail" and sv[0].get("severity") == "minor"
       and "18" in sv[0].get("observed", ""), sv)
    on_grid = crit(gate(spaced.replace("md: 18px", "md: 16px")), "token-spacing-grid")
    ok("V-TOKEN-FLOOR-ON-GRID-PASSES", on_grid and on_grid[0]["status"] == "pass", on_grid)
    undeclared = crit(gate(spaced.replace("  base: 4px\n", "")), "token-spacing-grid")
    ok("V-TOKEN-FLOOR-NO-BASE-NO-VERDICT", not undeclared, undeclared)
    ok("V-TOKEN-FLOOR-TYPE-LEVELS-NOT-FROM-TOKENS", not crit(base, "type-levels"), crit(base, "type-levels"))
    failed = RESULTS.count(False)
    print("\nV-TOKEN-FLOOR: %d passed, %d failed" % (len(RESULTS) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
