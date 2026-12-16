#!/usr/bin/env python3
"""Directive coverage: did every ask in an Owner directive survive into the plan derived from it?

Born from HAPE D38 (2026-12-11). A directive enumerated three asks (A) (B) (C); the plan written from it kept (A)
and silently dropped (B) "run the analysis on the reference videos" and (C) "turn METHOD.md section 7 into the judge
checklist". Nothing compared the plan with the directive, so every later phase inherited the loss.

An ASK is one enumerated item of the directive: "(A) ...", "1. ...", "- MUST ...". Its ANCHORS are the concrete,
checkable things it names: paths, file names, directories, "section N", gate ids (G12), numbered counts with a noun
("90 gates"). An ask is COVERED when at least one of its anchors appears in the plan text. An ask that names no
anchor at all is reported as UNANCHORED (it cannot be checked, so it is never counted as covered).

  python tools/directive_coverage.py DIRECTIVE.md PLAN.md [PLAN2.md ...] [--json]

Exit 0 = every ask covered. Exit 1 = at least one ask UNCOVERED or UNANCHORED. Exit 2 = unreadable input.
This is a tripwire, not a proof: a mentioned anchor does not prove the ask is executed (intent_verify and the
spend-side gates check that). A missing anchor does prove the plan never named it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ITEM = re.compile(r"(?:^|\s)\(([A-Z])\)\s+|^\s*(\d{1,2})[.)]\s+|^\s*[-*]\s+(?=(?:MUST|SHALL|REQUIRED)\b)", re.M)
EXT = r"(?:md|json|jsonl|py|js|ts|mp4|mp3|png|jpg|csv|yaml|yml|toml|sh)"
ANCHOR = re.compile(
    r"(?:~?/)?[\w.-]+/[\w./-]*"                          # candidate paths; filtered by _is_path below
    rf"|[\w-]+\.{EXT}\b"                                  # file names
    r"|\bsection\s+\d+(?:\.\d+)?\b"                      # section 7
    r"|\bG\d{1,3}\b"                                     # gate ids
    r"|\b\d{2,4}\s+(?:gates|prompts|items|files|videos|criteria|checks)\b",  # 90 gates, 26 prompts
    re.I)
# The ask's own clause: its first two sentences. Text after that usually belongs to the whole directive (output
# paths, budgets) and would make every ask look covered by generic words (D38: "(C)" swallowed the closing paragraph).
HEAD = re.compile(r"^(.{20,}?[.!?])\s+(?=[A-Z(])(.{10,}?[.!?])(?:\s+(?=[A-Z(])|$)", re.S)


def _is_path(tok: str) -> bool:
    """a/b counts only when it looks like a real path: a file extension, a trailing slash, or ~/ or / at the start.
    'his/him', 'pass/fail', 'identity/object/scene' are prose, not anchors."""
    if "/" not in tok:
        return True
    return tok.endswith("/") or tok.startswith(("~/", "/")) or re.search(rf"\.{EXT}$", tok, re.I) is not None


def _head(text: str) -> str:
    m = HEAD.match(text)
    return (m.group(1) + " " + m.group(2)) if m else text[:400]


def asks(directive: str) -> list[dict]:
    marks = list(ITEM.finditer(directive))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(directive)
        label = m.group(1) or m.group(2) or f"MUST@{m.start()}"
        text = directive[m.end():end].strip()
        head = _head(text)
        anchors = sorted({a.strip().rstrip(".,;:)").rstrip("/").lower() for a in ANCHOR.findall(head)
                          if len(a.strip()) > 2 and _is_path(a.strip().rstrip(".,;:)"))})
        out.append({"ask": label, "text": head[:160], "anchors": anchors})
    return out


def coverage(directive: str, plan: str) -> list[dict]:
    low = plan.lower()
    res = []
    for a in asks(directive):
        hit = [x for x in a["anchors"] if x in low]
        status = "UNANCHORED" if not a["anchors"] else ("COVERED" if hit else "UNCOVERED")
        res.append({**a, "status": status, "found": hit})
    return res


def main(argv: list[str]) -> int:
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) < 2:
        print(__doc__)
        return 2
    try:
        directive = Path(args[0]).read_text(encoding="utf-8")
        plan = "\n".join(Path(p).read_text(encoding="utf-8") for p in args[1:])
    except OSError as e:
        print(f"DIRECTIVE_COVERAGE unreadable input: {e}")
        return 2
    res = coverage(directive, plan)
    if not res:
        print("DIRECTIVE_COVERAGE no enumerated asks found: nothing checkable (not a pass)")
        return 1
    bad = [r for r in res if r["status"] != "COVERED"]
    if as_json:
        print(json.dumps({"asks": res, "uncovered": len(bad)}, ensure_ascii=False, indent=1))
    else:
        for r in res:
            print(f"{r['status']:<10} ({r['ask']}) anchors={r['anchors'][:6]} found={r['found'][:4]} :: {r['text'][:90]}")
        print(f"DIRECTIVE_COVERAGE {'OK' if not bad else 'GAP'}: {len(res) - len(bad)}/{len(res)} asks covered")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
