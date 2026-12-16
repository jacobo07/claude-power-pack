#!/usr/bin/env python3
"""Tests for tools/directive_coverage.py. Synthetic fixtures shaped like the HAPE D38 case (no private text).
Run: python -I tools/test_directive_coverage.py   (exit 0 = all pass)"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import directive_coverage as dc  # noqa: E402

DIRECTIVE = ("PRIORITY (Owner). Build the bar from three private sources under refs/: "
             "(A) catalog-x/: 26 prompts (prompts.json); regenerate every item. "
             "(B) trend-ref/: 92 media files (media_index.json); run the analysis on its videos as the bar. "
             "(C) trend-ref/GUIDE.md: turn section 7 into the judge checklist and record per gate.")
PLAN_D38 = "Plan: regenerate the 26 prompts from catalog-x/prompts.json; judge each clause of our own prompt."
PLAN_FULL = PLAN_D38 + " Compare against trend-ref/ videos (media_index.json). Judge with GUIDE.md section 7 gates."

fails = 0


def check(name, cond):
    global fails
    fails += not cond
    print(("PASS" if cond else "FAIL"), "|", name)


a = dc.asks(DIRECTIVE)
check("three lettered asks parsed", [x["ask"] for x in a] == ["A", "B", "C"])
check("anchors are concrete things", "media_index.json" in a[1]["anchors"] and "section 7" in a[2]["anchors"])
r = {x["ask"]: x["status"] for x in dc.coverage(DIRECTIVE, PLAN_D38)}
check("D38 shape: B and C uncovered, A covered", r == {"A": "COVERED", "B": "UNCOVERED", "C": "UNCOVERED"})
r2 = {x["ask"]: x["status"] for x in dc.coverage(DIRECTIVE, PLAN_FULL)}
check("full plan covers all three", set(r2.values()) == {"COVERED"})
r3 = dc.coverage("(A) be excellent. (B) make it great.", "anything")
check("an ask with no anchor is UNANCHORED, never COVERED", {x["status"] for x in r3} == {"UNANCHORED"})
check("numbered asks parsed", [x["ask"] for x in dc.asks("Do this:\n1. update app/main.py\n2. run tests/test_x.py\n")] == ["1", "2"])

with tempfile.TemporaryDirectory() as t:
    d, p, q = Path(t, "d.md"), Path(t, "p.md"), Path(t, "q.md")
    d.write_text(DIRECTIVE, encoding="utf-8"); p.write_text(PLAN_D38, encoding="utf-8"); q.write_text(PLAN_FULL, encoding="utf-8")
    cli = [sys.executable, "-I", str(ROOT / "tools" / "directive_coverage.py")]
    check("CLI exit 1 on the D38 gap", subprocess.run(cli + [str(d), str(p)], capture_output=True).returncode == 1)
    check("CLI exit 0 when covered", subprocess.run(cli + [str(d), str(q)], capture_output=True).returncode == 0)
    e = Path(t, "e.md"); e.write_text("no enumerated asks here", encoding="utf-8")
    check("no asks is not a pass", subprocess.run(cli + [str(e), str(q)], capture_output=True).returncode == 1)
    check("missing file is exit 2", subprocess.run(cli + [str(Path(t, "nope.md")), str(q)], capture_output=True).returncode == 2)

print("RESULT", "ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
