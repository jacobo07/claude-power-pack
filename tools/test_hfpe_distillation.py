#!/usr/bin/env python3
"""V-DIST-* gates for the HFPE phase 5 distillation and reconciliation.

Scope of the claim (D-07): this gate observes repository files at the working tree and the
recall-module level. It makes no statement about what any session loads.

Hermetic by construction (D-01): the first repository import is the Phase 4 gate module, which sets
HOME and USERPROFILE to one temporary directory before any other repository module is imported and
registers its own cleanup. This gate installs no second tripwire. A pure scan of that temporary home
must find only what a leg declared (positive control: a planted file is reported).

Output contract (as tools/test_hfpe_flywheel.py): lines starting with two spaces then OK, FAIL or
UNKNOWN, and one final DIST_PASS=passed/total FAIL=n UNKNOWN=n line. Exit 0 only when every leg is
OK, 1 on any FAIL, 2 when nothing failed but a leg could not run (an unrun leg is never green).

Run: python3 -B tools/test_hfpe_distillation.py
"""
from __future__ import annotations

# ---- tripwire HOME comes from the Phase 4 gate: its import must stay the first repository import --
import os
import sys
from pathlib import Path

_TOOLS = Path(__file__).resolve().parent
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

import test_hfpe_flywheel as fly  # noqa: E402  (sets HOME/USERPROFILE to a temporary directory)

_ROOT = fly._ROOT
_TRIP_HOME = fly._TRIP_HOME
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import re  # noqa: E402

from modules.backlog_autopilot.engine import BacklogItem, what_now  # noqa: E402

EPIC_REL = "vault/backlog/2026-12-04_human-first-product-experience.md"
HF_IDS = tuple(f"HF-{n:02d}" for n in range(1, 26))
HF_PRIORITY_COUNTS = {0: 11, 1: 9, 2: 5}
DISPOSITIONS_HEADING = "## 6. Dispositions"

OK, FAIL, UNKNOWN = "OK", "FAIL", "UNKNOWN"
_COUNT = {OK: 0, FAIL: 0, UNKNOWN: 0}


def emit(verdict: str, gate: str, evidence: str) -> str:
    _COUNT[verdict] += 1
    print(f"  {verdict} {gate}: {evidence}")
    return verdict


# ---- pure functions: text in, value out, so legs and mutants drive them with planted data --------

_ROW_RE = re.compile(r"^\|\s*(HF-\d{2})\s*\|", re.M)
_DEP_RE = re.compile(r"HF-(\d{2})(?:\.\.(\d{2}))?((?:,\d{2})*)")


def expand_deps(obligation: str, self_id: str = "") -> list:
    """Dependency ids written in an Obligation cell: single ids, comma lists (HF-03,08) and ranges
    written with two dots (HF-04..06). The word onward after an id is ignored. Order of first
    appearance, no duplicates, never the row's own id."""
    out = []
    for m in _DEP_RE.finditer(obligation):
        start = int(m.group(1))
        nums = [start]
        if m.group(2):
            nums = list(range(start, int(m.group(2)) + 1))
        for extra in filter(None, m.group(3).split(",")):
            nums.append(int(extra))
        for n in nums:
            ident = f"HF-{n:02d}"
            if ident != self_id and ident not in out:
                out.append(ident)
    return out


def parse_hf_table(text: str) -> list:
    """The HF rows of the epic table: id, priority (int, 0 is P0), obligation text and dependency ids."""
    rows = []
    for line in text.splitlines():
        if not _ROW_RE.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not re.fullmatch(r"P[0-9]", cells[1]):
            continue
        rows.append({"id": cells[0], "priority": int(cells[1][1]), "obligation": cells[2],
                     "deps": expand_deps(cells[2], cells[0])})
    return rows


def missing_ids(rows) -> list:
    """The HF ids of 01..25 absent from the parsed rows."""
    have = {r["id"] for r in rows}
    return [i for i in HF_IDS if i not in have]


# One documented rule (the table carries no sizing): effort is M for every row because the table gives
# no estimate; impact follows the priority, P0 Critical, P1 High, P2 Medium. The ranking the engine
# produces is therefore driven by priority and by which dependencies are still open.
_IMPACT_BY_PRIORITY = {0: "Critical", 1: "High", 2: "Medium"}


def to_backlog_items(rows, done_ids) -> list:
    """BacklogItem objects: blockers are the dependency ids that are not in done_ids."""
    done = set(done_ids)
    items = []
    for r in rows:
        items.append(BacklogItem(
            id=r["id"], title=r["obligation"][:80], priority=r["priority"], effort="M",
            impact=_IMPACT_BY_PRIORITY.get(r["priority"], "Low"),
            blockers=tuple(d for d in r["deps"] if d not in done),
            done=r["id"] in done))
    return items


_HEAD_RE = re.compile(r"^## 6\. Dispositions[ \t]*$", re.M)
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def dispositions_section(text: str):
    """The dispositions block of the epic file, or None when the heading, or the dated line that must
    follow it, is absent. Returns {date, body}."""
    m = _HEAD_RE.search(text)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^## ", rest, re.M)
    block = rest[:nxt.start()] if nxt else rest
    lines = [ln for ln in block.splitlines() if ln.strip()]
    if not lines:
        return None
    d = _DATE_RE.search(lines[0])
    if not d:
        return None
    return {"date": d.group(0), "body": "\n".join(lines[1:])}


# ---- legs ----------------------------------------------------------------------------------------

def read_epic(root: Path = _ROOT):
    p = Path(root) / EPIC_REL
    return p.read_text(encoding="utf-8") if p.is_file() else None


def leg_isolation_control():
    home_ok = (Path(os.environ.get("HOME", "")).resolve() == _TRIP_HOME
               and Path(os.environ.get("USERPROFILE", "")).resolve() == _TRIP_HOME)
    before = fly.scan_home(fly.list_files(_TRIP_HOME))
    marker = _TRIP_HOME / ".claude" / "state" / "dist_plant.txt"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("plant", encoding="utf-8")
    try:
        planted = fly.scan_home(fly.list_files(_TRIP_HOME))
    finally:
        marker.unlink()
    after = fly.scan_home(fly.list_files(_TRIP_HOME))
    good = home_ok and len(planted) == len(before) + 1 and after == before
    return (OK if good else FAIL), (f"home_is_tripwire={home_ok} planted_reported={len(planted) - len(before)} "
                                    f"clean_after_removal={after == before}")


def leg_parse_control():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    rows = parse_hf_table(text)
    planted = "\n".join(ln for ln in text.splitlines() if not re.match(r"^\|\s*HF-13\s*\|", ln))
    miss_plant = missing_ids(parse_hf_table(planted))
    miss_real = missing_ids(rows)
    good = miss_plant == ["HF-13"] and miss_real == []
    return (OK if good else FAIL), f"planted_missing={len(miss_plant)} real_missing={len(miss_real)}"


def leg_parse():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    rows = parse_hf_table(text)
    ids = [r["id"] for r in rows]
    counts = {p: sum(1 for r in rows if r["priority"] == p) for p in (0, 1, 2)}
    by = {r["id"]: r for r in rows}
    spot = (by.get("HF-01", {}).get("deps") == []
            and by.get("HF-04", {}).get("deps") == ["HF-01", "HF-02", "HF-03"]
            and by.get("HF-10", {}).get("deps") == ["HF-03", "HF-08"]
            and by.get("HF-25", {}).get("deps") == ["HF-01"]
            and by.get("HF-18", {}).get("deps") == ["HF-01", "HF-17"])
    good = ids == list(HF_IDS) and counts == HF_PRIORITY_COUNTS and spot
    return (OK if good else FAIL), (f"rows={len(rows)} ordered={ids == list(HF_IDS)} P0={counts[0]} P1={counts[1]} "
                                    f"P2={counts[2]} dependency_spot_checks={spot}")


def leg_whatnow():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    rows = parse_hf_table(text)
    first = what_now(to_backlog_items(rows, set()))
    rec0 = first.recommended.id if first.recommended else None
    done = {"HF-01"}
    second = what_now(to_backlog_items(rows, done))
    rec1 = second.recommended
    by = {r["id"]: r for r in rows}
    ok1 = (rec1 is not None and rec1.priority == 0 and rec1.id not in done
           and all(d in done for d in by[rec1.id]["deps"]))
    good = rec0 == "HF-01" and ok1
    return (OK if good else FAIL), (f"nothing_done_recommends={rec0} actionable={first.candidates_considered}; "
                                    f"after_HF-01_done_recommends={rec1.id if rec1 else None} "
                                    f"p0_with_deps_done={ok1}")


def leg_dispositions_control():
    planted = "# epic\n\n## 5. x\n\ntext\n\n## 6. Dispositions\n\n2026-12-05 snapshot\n\n| HF-01 | x |\n"
    got = dispositions_section(planted)
    absent = dispositions_section("# epic\n\n## 5. x\n\ntext\n")
    undated = dispositions_section("# epic\n\n## 6. Dispositions\n\nno date here\n")
    good = got is not None and got["date"] == "2026-12-05" and absent is None and undated is None
    return (OK if good else FAIL), (f"planted_found={got is not None} absent_reported={absent is None} "
                                    f"undated_reported={undated is None}")


def leg_dispositions():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    sec = dispositions_section(text)
    if sec is None:
        return FAIL, "no dispositions section"
    return OK, f"dispositions section dated {sec['date']}"


def legs_tracer():
    return [("V-DIST-ISOLATION-CONTROL", leg_isolation_control),
            ("V-DIST-BACKLOG-PARSE-CONTROL", leg_parse_control),
            ("V-DIST-BACKLOG-PARSE", leg_parse),
            ("V-DIST-BACKLOG-WHATNOW", leg_whatnow),
            ("V-DIST-HF-DISPOSITIONS-CONTROL", leg_dispositions_control),
            ("V-DIST-HF-DISPOSITIONS", leg_dispositions)]


def main() -> int:
    legs = legs_tracer()
    for gate, fn in legs:
        verdict, ev = fn()
        emit(verdict, gate, ev)
    total = sum(_COUNT.values())
    print(f"DIST_PASS={_COUNT[OK]}/{total} FAIL={_COUNT[FAIL]} UNKNOWN={_COUNT[UNKNOWN]}")
    if _COUNT[FAIL]:
        return 1
    return 2 if _COUNT[UNKNOWN] else 0


if __name__ == "__main__":
    sys.exit(main())
