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

import dataclasses  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shlex  # noqa: E402
import shutil  # noqa: E402
import sqlite3  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

from modules.backlog_autopilot.engine import BacklogItem, what_now  # noqa: E402

EPIC_REL = "vault/backlog/2026-12-04_human-first-product-experience.md"
HF_IDS = tuple(f"HF-{n:02d}" for n in range(1, 26))
HF_PRIORITY_COUNTS = {0: 11, 1: 9, 2: 5}
DISPOSITIONS_HEADING = "## 6. Dispositions"

OK, FAIL, UNKNOWN = "OK", "FAIL", "UNKNOWN"
_COUNT = {OK: 0, FAIL: 0, UNKNOWN: 0}
_VERDICTS = {}  # gate name -> verdict of this run, read by the final-mode evidence legs (plan 05-05)


def emit(verdict: str, gate: str, evidence: str) -> str:
    _COUNT[verdict] += 1
    _VERDICTS[gate] = verdict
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
    return leg_hf_dispositions()


def legs_tracer():
    return [("V-DIST-ISOLATION-CONTROL", leg_isolation_control),
            ("V-DIST-BACKLOG-PARSE-CONTROL", leg_parse_control),
            ("V-DIST-BACKLOG-PARSE", leg_parse),
            ("V-DIST-BACKLOG-WHATNOW", leg_whatnow),
            ("V-DIST-HF-DISPOSITIONS-CONTROL", leg_dispositions_control),
            ("V-DIST-HF-DISPOSITIONS", leg_dispositions)]


# ---- Phase 3 carry-forwards, by name (D-03): nothing here converts a carried row to a pass --------

P3_DISPOSITIONS_GLOB = ".planning/phases/03-*/03-DISPOSITIONS.md"
P3_VERIFICATION_GLOB = ".planning/phases/03-*/03-VERIFICATION.md"
DEFERRED_ELEVEN = ("OX-HF-05", "OX-HF-06", "OX-HF-07", "OX-HF-11", "OX-HF-12", "OX-HF-13",
                   "OX-HF-14", "OX-HF-15", "OX-HF-16", "OX-HF-17", "OX-HF-18")
DEFERRED_REASONS = {
    "OX-HF-05": "NEEDS_RESULT_SURFACE_UI",
    "OX-HF-06": "PREEMPTION_RULE",
    "OX-HF-07": "NEEDS_LIVE_PRODUCER",
    "OX-HF-11": "PRIORITY_P1_P2", "OX-HF-12": "PRIORITY_P1_P2", "OX-HF-13": "PRIORITY_P1_P2",
    "OX-HF-14": "PRIORITY_P1_P2", "OX-HF-15": "PRIORITY_P1_P2", "OX-HF-16": "PRIORITY_P1_P2",
    "OX-HF-17": "PRIORITY_P1_P2", "OX-HF-18": "PRIORITY_P1_P2",
}
UNKNOWN_ROWS = ("OX-HF-04", "OX-HF-08")
UNKNOWN_REASON = "NEEDS_REAL_DEVICE"
CARRIED_VERDICT = "NO_PRODUCER"

_P3_ROW_RE = re.compile(r"^\|\s*(OX-HF-\d{2})\s*\|\s*(P\d)\s*\|\s*(\w+)\s*\|\s*(\w+)\s*\|", re.M)
_P3_VERDICT_RE = re.compile(r"^RECEIPT_VERDICT:[ \t]*(\S+)", re.M)


def parse_p3_dispositions(text: str) -> dict:
    """Rows of the Phase 3 dispositions table (id -> priority, planned, reason) and the verdict."""
    rows = {m.group(1): {"priority": m.group(2), "planned": m.group(3), "reason": m.group(4)}
            for m in _P3_ROW_RE.finditer(text)}
    v = _P3_VERDICT_RE.search(text)
    return {"rows": rows, "verdict": v.group(1) if v else None}


def has_ox10_residual(verification_text) -> bool:
    """The recorded residual of OX-HF-10: the value event bound to a real effect receipt is PARTIAL and
    has no live producer. Absent record means the caller must answer UNKNOWN, never OK."""
    if not verification_text:
        return False
    for line in verification_text.splitlines():
        if "OX-HF-10" in line and ("NEEDS_LIVE_PRODUCER" in line or "real leg" in line):
            return True
        if "real effect receipt" in line and "PARTIAL" in line and "NO_LIVE_PRODUCER" in line:
            return True
    return False


def check_deferred(text):
    """Verdict and evidence of the deferred-eleven comparison over a dispositions text."""
    p = parse_p3_dispositions(text or "")
    rows = p["rows"]
    if not rows:
        return UNKNOWN, "no OX-HF rows parsed (reason NO_P3_ROWS)"
    deferred = sorted(n for n, r in rows.items() if r["planned"] == "DEFER")
    missing = [n for n in DEFERRED_ELEVEN if n not in deferred]
    extra = [n for n in deferred if n not in DEFERRED_ELEVEN]
    reasons = [n for n in DEFERRED_ELEVEN if n in rows and rows[n]["reason"] != DEFERRED_REASONS[n]]
    good = not missing and not extra and not reasons and len(DEFERRED_ELEVEN) == 11
    return (OK if good else FAIL), (f"deferred_in_file={len(deferred)} carried={len(DEFERRED_ELEVEN)} "
                                    f"missing={missing} extra={extra} reason_mismatch={reasons}")


def check_unknown(disp_text, verif_text):
    """The UNKNOWN rows, the verdict and the OX-HF-10 residual must be exactly as Phase 3 left them."""
    p = parse_p3_dispositions(disp_text or "")
    rows = p["rows"]
    if not rows:
        return UNKNOWN, "no OX-HF rows parsed (reason NO_P3_ROWS)"
    bad = [n for n in UNKNOWN_ROWS
           if n not in rows or rows[n]["planned"] != "UNKNOWN" or rows[n]["reason"] != UNKNOWN_REASON]
    r10 = rows.get("OX-HF-10")
    r10_ok = r10 is not None and r10["planned"] == "PARTIAL"
    verdict_ok = p["verdict"] == CARRIED_VERDICT
    if bad or not r10_ok or not verdict_ok:
        return FAIL, (f"unknown_rows_changed={bad} ox_hf_10_partial={r10_ok} "
                      f"verdict_is_{CARRIED_VERDICT}={verdict_ok}")
    if not has_ox10_residual(verif_text):
        return UNKNOWN, "OX-HF-10 residual record absent (reason NO_RESIDUAL_RECORD)"
    return OK, (f"unknown_rows={len(UNKNOWN_ROWS)} reason={UNKNOWN_REASON} verdict={CARRIED_VERDICT} "
                f"ox_hf_10=PARTIAL residual_record=present")


def read_glob(pattern: str, root: Path = _ROOT):
    hits = sorted(Path(root).glob(pattern))
    return hits[0].read_text(encoding="utf-8") if hits else None


def plant_planned(text: str, row: str, old: str, new: str) -> str:
    """Flip the Planned cell of one row; refuses a plant that matched nothing."""
    pat = re.compile(rf"^(\|\s*{re.escape(row)}\s*\|\s*P\d\s*\|\s*){re.escape(old)}(\s*\|)", re.M)
    out, n = pat.subn(lambda m: m.group(1) + new + m.group(2), text, count=1)
    if n != 1:
        raise ValueError(f"plant {row} {old}->{new} matched {n} rows")
    return out


def plant_drop_row(text: str, row: str) -> str:
    kept = [ln for ln in text.splitlines(keepends=True) if not re.match(rf"^\|\s*{re.escape(row)}\s*\|", ln)]
    if len(kept) != len(text.splitlines(keepends=True)) - 1:
        raise ValueError(f"plant drop {row} removed {len(text.splitlines(keepends=True)) - len(kept)} lines")
    return "".join(kept)


def plant_verdict(text: str, new: str) -> str:
    out, n = _P3_VERDICT_RE.subn(f"RECEIPT_VERDICT: {new}", text, count=1)
    if n != 1:
        raise ValueError("plant verdict matched nothing")
    return out


def run_mutant(mid: str, desc: str, gate: str, fn) -> tuple:
    """Apply a plant (fn builds the verdict over planted data); the mutant is caught when it is not OK."""
    try:
        verdict, ev = fn()
    except ValueError as exc:
        return FAIL, f"MUTANT {mid}: plant did not apply ({exc})"
    if verdict != FAIL:  # a mutant that merely makes the leg UNKNOWN is not a caught corruption
        return FAIL, f"MUTANT {mid}: NOT caught by {gate} verdict={verdict} ({desc})"
    return OK, f"MUTANT {mid}: RED observed gate={gate} verdict={verdict} ({desc})"


def real_p3():
    return read_glob(P3_DISPOSITIONS_GLOB), read_glob(P3_VERIFICATION_GLOB)


def leg_deferred_eleven():
    disp, _ = real_p3()
    if disp is None:
        return UNKNOWN, "Phase 3 dispositions file not found (reason NO_P3_FILE)"
    return check_deferred(disp)


def leg_unknown_stays():
    disp, verif = real_p3()
    if disp is None:
        return UNKNOWN, "Phase 3 dispositions file not found (reason NO_P3_FILE)"
    return check_unknown(disp, verif)


def leg_p3_copy_control():
    disp, verif = real_p3()
    if disp is None or verif is None:
        return UNKNOWN, "Phase 3 files not found (reason NO_P3_FILE)"
    copy_d = Path(fly._WORK_DIR) / "p3-disp-copy.md"
    copy_v = Path(fly._WORK_DIR) / "p3-verif-copy.md"
    copy_d.write_text(disp, encoding="utf-8")
    copy_v.write_text(verif, encoding="utf-8")
    vd = check_deferred(copy_d.read_text(encoding="utf-8"))
    vu = check_unknown(copy_d.read_text(encoding="utf-8"), copy_v.read_text(encoding="utf-8"))
    good = vd[0] == OK and vu[0] == OK
    return (OK if good else FAIL), f"unmodified_copy deferred={vd[0]} unknown_stays={vu[0]}"


def leg_unknown_reachable():
    disp, verif = real_p3()
    if disp is None or verif is None:
        return UNKNOWN, "Phase 3 files not found (reason NO_P3_FILE)"
    stripped = "\n".join(ln for ln in verif.splitlines()
                         if "real effect receipt" not in ln and "OX-HF-10" not in ln)
    a = check_unknown(disp, stripped)
    b = check_unknown(disp, None)
    c = check_deferred("")
    good = a[0] == UNKNOWN and b[0] == UNKNOWN and c[0] == UNKNOWN and has_ox10_residual(verif)
    return (OK if good else FAIL), (f"residual_removed={a[0]} verification_absent={b[0]} "
                                    f"no_rows={c[0]} residual_present_in_real_file={has_ox10_residual(verif)}")


def mutant_legs():
    disp, verif = real_p3()
    specs = [
        ("DF1", "one deferred name dropped", "V-DIST-DEFERRED-ELEVEN",
         lambda: check_deferred(plant_drop_row(disp, "OX-HF-13"))),
        ("DF2", "one extra row flipped to DEFER", "V-DIST-DEFERRED-ELEVEN",
         lambda: check_deferred(plant_planned(disp, "OX-HF-03", "PARTIAL", "DEFER"))),
        ("DF3", "a deferred row flipped to IMPLEMENT", "V-DIST-DEFERRED-ELEVEN",
         lambda: check_deferred(plant_planned(disp, "OX-HF-15", "DEFER", "IMPLEMENT"))),
        ("UK1", "OX-HF-04 flipped from UNKNOWN to PARTIAL", "V-DIST-UNKNOWN-STAYS",
         lambda: check_unknown(plant_planned(disp, "OX-HF-04", "UNKNOWN", "PARTIAL"), verif)),
        ("UK2", "OX-HF-08 flipped to IMPLEMENT", "V-DIST-UNKNOWN-STAYS",
         lambda: check_unknown(plant_planned(disp, "OX-HF-08", "UNKNOWN", "IMPLEMENT"), verif)),
        ("UK3", "verdict changed to a pass-like value", "V-DIST-UNKNOWN-STAYS",
         lambda: check_unknown(plant_verdict(disp, "PRODUCER_BOUND"), verif)),
        ("UK4", "OX-HF-10 flipped from PARTIAL to IMPLEMENT", "V-DIST-UNKNOWN-STAYS",
         lambda: check_unknown(plant_planned(disp, "OX-HF-10", "PARTIAL", "IMPLEMENT"), verif)),
    ]
    out = []
    for mid, desc, gate, fn in specs:
        if disp is None:
            out.append((f"V-DIST-MUTANT-{mid}", lambda: (UNKNOWN, "Phase 3 file not found (reason NO_P3_FILE)")))
        else:
            out.append((f"V-DIST-MUTANT-{mid}", (lambda m=mid, d=desc, g=gate, f=fn: run_mutant(m, d, g, f))))
    return out


def legs_carry():
    return [("V-DIST-DEFERRED-ELEVEN", leg_deferred_eleven),
            ("V-DIST-UNKNOWN-STAYS", leg_unknown_stays),
            ("V-DIST-P3-COPY-CONTROL", leg_p3_copy_control),
            ("V-DIST-UNKNOWN-REACHABLE", leg_unknown_reachable)] + mutant_legs()


# ---- distillation legs (plan 05-02): the table, the append and the retrievability of the entries ------

DISTILLATION_GLOB = ".planning/phases/05-*/05-DISTILLATION.md"
BASE_LEDGER_REV = "6b640cd36"
DIST_HEADER = "| Cand | Class | Id | Disposition | Detail | Source | P1 | P2 |"
CAND_IDS = tuple(f"C{n:02d}" for n in range(1, 13))
CLASS_PREFIX = {"HR": "HR-", "PR": "PR-", "T": "T-"}
DISPOSITIONS = ("ADDED", "NOT_PROMOTED")
HYGIENE_EXTRA = ("hfpe", "f6", "human-first", "human first")
# Fixed negative-arm queries, written down before any distilled entry existed and never reworded to
# obtain a pass: two generic prompts with no overlap with the entries (a database index question and
# a layout question) and one near miss about a different measurement problem.
DIST_UNRELATED = (
    "add a covering index to speed up a slow join on the orders table",
    "choose a font pairing and a baseline grid for a magazine style article layout",
)
DIST_NEAR_MISS = "the p99 latency chart averages percentiles across servers so the tail looks smaller than it really is"

_HEADING_RE = re.compile(r"^#{1,4}\s+(\S+)", re.M)


def parse_distillation(text: str) -> list:
    """Rows of the candidate table: cand, class, id, disposition, detail, source, p1, p2. Raises
    ValueError when the header row is absent or differs, when a row is malformed, or when a candidate
    id repeats."""
    lines = text.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.strip() == DIST_HEADER)
    except StopIteration:
        raise ValueError("candidate table header row absent or different")
    rows, seen = [], set()
    for ln in lines[start + 1:]:
        if not ln.startswith("|"):
            break
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue
        if len(cells) != 8:
            raise ValueError(f"row has {len(cells)} cells (want 8)")
        row = dict(zip(("cand", "class", "id", "disposition", "detail", "source", "p1", "p2"), cells))
        if row["cand"] in seen:
            raise ValueError(f"candidate {row['cand']} repeats")
        seen.add(row["cand"])
        rows.append(row)
    return rows


def load_rows(root: Path = _ROOT):
    """(rows, None) or (None, reason): the reason is a code, never a pass."""
    text = read_glob(DISTILLATION_GLOB, root)
    if text is None:
        return None, "NO_DISTILLATION_FILE"
    try:
        return parse_distillation(text), None
    except ValueError as exc:
        return None, f"PARSE_ERROR {exc}"


def added_rows(rows) -> list:
    return [r for r in rows if r["disposition"] == "ADDED"]


def check_table(rows, root: Path = _ROOT):
    problems = []
    ids = [r["cand"] for r in rows]
    if sorted(ids) != list(CAND_IDS):
        problems.append(f"candidate ids {len(ids)} found, want {len(CAND_IDS)} distinct")
    for r in rows:
        prefix = CLASS_PREFIX.get(r["class"])
        if prefix is None or not r["id"].startswith(prefix):
            problems.append(f"{r['cand']} id prefix does not match class")
        if r["disposition"] not in DISPOSITIONS:
            problems.append(f"{r['cand']} disposition {r['disposition']!r}")
        elif r["disposition"] == "ADDED" and r["detail"] != "-":
            problems.append(f"{r['cand']} ADDED detail is not a dash")
        elif r["disposition"] == "NOT_PROMOTED" and not (
                re.fullmatch(r"duplicate_of=\S+", r["detail"]) or r["detail"] == "reason=UNSOURCED"):
            problems.append(f"{r['cand']} NOT_PROMOTED detail malformed")
        if not (Path(root) / r["source"]).is_file():
            problems.append(f"{r['cand']} source path absent")
    ids_unique = len({r["id"] for r in rows}) == len(rows)
    if not ids_unique:
        problems.append("an entry id repeats")
    n_added = len(added_rows(rows))
    return (OK if not problems else FAIL), (f"rows={len(rows)} added={n_added} not_promoted={len(rows) - n_added} "
                                           f"problems={len(problems)} {problems[:3]}")


def check_floor(rows):
    per = {c: sum(1 for r in rows if r["class"] == c and r["disposition"] == "ADDED") for c in CLASS_PREFIX}
    return (OK if all(v >= 1 for v in per.values()) else FAIL), \
        f"added_per_class HR={per['HR']} PR={per['PR']} T={per['T']} (floor 1 each)"


def paraphrase_hits(row) -> list:
    """The hygiene violations of one row: its own id (hyphenated or spaced) or a mission name."""
    bad = []
    ident = row["id"].lower()
    spaced = ident.replace("-", " ")
    for key in ("p1", "p2"):
        low = row[key].lower()
        if ident in low or spaced in low:
            bad.append(f"{row['cand']} {key} names its entry")
        for word in HYGIENE_EXTRA:
            if re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", low):
                bad.append(f"{row['cand']} {key} carries {word!r}")
        if not row[key] or "|" in row[key]:
            bad.append(f"{row['cand']} {key} empty or carries a pipe")
    if row["p1"] == row["p2"]:
        bad.append(f"{row['cand']} paraphrases identical")
    return bad


def check_hygiene(rows):
    bad = [b for r in rows for b in paraphrase_hits(r)]
    return (OK if not bad else FAIL), f"paraphrases={2 * len(rows)} violations={len(bad)} {bad[:3]}"


def plant_row(**over) -> dict:
    row = {"cand": "C99", "class": "PR", "id": "PR-PLANTED-EXAMPLE-001", "disposition": "ADDED", "detail": "-",
           "source": "x", "p1": "a person describing a symptom in plain words",
           "p2": "another plain description of the same symptom"}
    row.update(over)
    return row


def table_controls() -> dict:
    """Control for the table and hygiene legs: the parser refuses a different header and a repeated
    id, the hygiene scan flags a paraphrase naming its id (hyphenated and spaced) and passes a clean one."""
    rows_ok = [plant_row()]
    good_text = "\n".join([DIST_HEADER, "| --- | --- | --- | --- | --- | --- | --- | --- |",
                           "| C99 | PR | PR-PLANTED-EXAMPLE-001 | ADDED | - | x | p one | p two |"])
    refuse = []
    for planted in (good_text.replace("| Cand |", "| Candidate |", 1),
                    good_text + "\n| C99 | PR | PR-PLANTED-EXAMPLE-002 | ADDED | - | x | p one | p two |"):
        try:
            parse_distillation(planted)
            refuse.append(False)
        except ValueError:
            refuse.append(True)
    parsed = parse_distillation(good_text)
    return {
        "header_and_repeat_refused": all(refuse),
        "good_parsed": len(parsed) == 1 and parsed[0]["id"] == "PR-PLANTED-EXAMPLE-001",
        "hyphen_id_flagged": bool(paraphrase_hits(plant_row(p1="this is about PR-PLANTED-EXAMPLE-001 here"))),
        "spaced_id_flagged": bool(paraphrase_hits(plant_row(p2="this is about pr planted example 001 here"))),
        "clean_passes": paraphrase_hits(rows_ok[0]) == [],
    }


def with_controls(verdict_ev, controls: dict):
    verdict, ev = verdict_ev
    held = all(controls.values())
    detail = " ".join(f"{k}={v}" for k, v in controls.items())
    return (verdict if held else FAIL), f"{ev}; control {detail}"


def leg_distill_table():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    c = table_controls()
    return with_controls(check_table(rows), {k: c[k] for k in ("header_and_repeat_refused", "good_parsed")})


def leg_class_floor():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    planted = [r for r in rows if r["class"] != "HR"]
    refused = check_floor(planted)[0] == FAIL
    return with_controls(check_floor(rows), {"table_without_hr_refused": refused})


def leg_paraphrase_hygiene():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    c = table_controls()
    return with_controls(check_hygiene(rows), {k: c[k] for k in ("hyphen_id_flagged", "spaced_id_flagged",
                                                                  "clean_passes")})


def heading_ids(text: str) -> list:
    return _HEADING_RE.findall(text)


# Port onto feature/knowledge-acquisition: the ledger here is feature's own ledger (PORT_BASE_REV), then the
# Phase 4 tail that BASE_LEDGER_REV had appended on main past the mission base, then the ADDED entries. The
# base is composed from those three read-only blobs; it is never cut from the working file.
PORT_BASE_REV = "fc5b677cb"
MISSION_BASE_REV = "17a761a47"


def _show_ledger(rev: str, root: Path):
    try:
        done = subprocess.run(["git", "-C", str(root), "show", f"{rev}:{fly.LEDGER_REL}"],
                              capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 and done.stdout else None


def base_ledger_bytes(root: Path = _ROOT):
    """Feature's ledger at the port base plus the Phase 4 tail main's base revision added past the mission
    base; None when git cannot give a blob or the main base does not extend the mission base."""
    main_base, mission, port = (_show_ledger(r, root) for r in (BASE_LEDGER_REV, MISSION_BASE_REV, PORT_BASE_REV))
    if main_base is None or mission is None or port is None or not main_base.startswith(mission):
        return None
    return port + main_base[len(mission):]


def check_ledger_append(base: bytes, work: bytes, added_ids):
    """The base bytes are an exact prefix of the working bytes and the new tail has exactly the ADDED
    ids as headings, each once, and no other new heading."""
    prefix_ok = work.startswith(base)
    tail = work[len(base):].decode("utf-8", errors="replace") if prefix_ok else ""
    found = heading_ids(tail)
    want = sorted(added_ids)
    missing = [i for i in want if i not in found]
    extra = sorted({i for i in found if i not in want})
    dup = sorted({i for i in found if found.count(i) > 1})
    good = prefix_ok and not missing and not extra and not dup
    return (OK if good else FAIL), (f"prefix_intact={prefix_ok} base_bytes={len(base)} tail_bytes={len(tail.encode('utf-8'))} "
                                    f"expected={len(want)} found={len([i for i in found if i in want])} "
                                    f"missing={missing} extra={extra} duplicated={dup}")


def leg_ledger_append():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    base = base_ledger_bytes()
    work_path = _ROOT / fly.LEDGER_REL
    if base is None or not work_path.is_file():
        return UNKNOWN, "base ledger revision or working ledger unreadable (reason NO_BASE_REV)"
    ids = [r["id"] for r in added_rows(rows)]
    flipped = bytearray(work_path.read_bytes())
    flipped[len(base) // 2] ^= 0x01
    control = check_ledger_append(base, bytes(flipped), ids)[0] == FAIL
    return with_controls(check_ledger_append(base, work_path.read_bytes(), ids), {"prefix_byte_flip_refused": control})


def build_index(ledger_override=None):
    ledger = Path(ledger_override) if ledger_override else _ROOT / fly.LEDGER_REL
    db = fly._fresh_dir("dist-recall-") / "recall.db"
    stats = fly.recall.refresh(fly.build_sources(ledger_override), db)
    return ledger, db, stats


_REAL_INDEX = []


def real_index():
    if not _REAL_INDEX:
        _REAL_INDEX.append(build_index())
    return _REAL_INDEX[0]


def check_dup_cites(rows, ledger_text: str, titles_for):
    heads = set(heading_ids(ledger_text))
    dups = [r for r in rows if r["disposition"] == "NOT_PROMOTED" and r["detail"].startswith("duplicate_of=")]
    bad = []
    for r in dups:
        target = r["detail"].split("=", 1)[1]
        if target not in heads:
            bad.append(f"{r['cand']} cites {target} which is not a ledger heading")
            continue
        if not any(fly.title_is_entry(t, target) for k in ("p1", "p2") for t in titles_for(r[k])):
            bad.append(f"{r['cand']} cites {target} which is not in the top hits of either paraphrase")
    unsourced = sum(1 for r in rows if r["detail"] == "reason=UNSOURCED")
    return (OK if not bad else FAIL), f"duplicate_of_rows={len(dups)} unsourced_rows={unsourced} problems={len(bad)} {bad[:3]}"


def leg_dup_cites():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    ledger = _ROOT / fly.LEDGER_REL
    if not ledger.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    _l, db, _s = real_index()
    text = ledger.read_text(encoding="utf-8")
    titles_for = lambda p: [h.get("title", "") for h in fly.recall.query(p, "", db)]  # noqa: E731
    planted = [plant_row(cand="C98", disposition="NOT_PROMOTED", detail="duplicate_of=T-ABSENT-FROM-THE-LEDGER-001")]
    refused = check_dup_cites(planted, text, titles_for)[0] == FAIL
    return with_controls(check_dup_cites(rows, text, titles_for), {"absent_duplicate_id_refused": refused})


def recall_added(rows, ledger_override=None):
    """(verdict, evidence, detail): each recorded paraphrase of each ADDED row makes the first ledger hit
    carry that row's id as an exact title token."""
    ledger = Path(ledger_override) if ledger_override else _ROOT / fly.LEDGER_REL
    if not ledger.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)", {}
    ledger, db, stats = build_index(ledger_override) if ledger_override else real_index()
    results, ok, absent, other = [], 0, 0, 0
    for r in added_rows(rows):
        for key in ("p1", "p2"):
            hit = fly.ukdl_hit(fly.recall.query(r[key], "", db), ledger)
            good = hit is not None and fly.title_is_entry(hit.get("title", ""), r["id"])
            ok += good
            absent += hit is None
            other += (hit is not None and not good)
            results.append({"id": r["id"], "key": key, "hit": hit, "ok": good})
    total = len(results)
    missed_ids = sorted({x["id"] for x in results if not x["ok"]})
    ev = (f"{ok} of {total} paraphrases reach their entry by title (no ledger hit {absent}, other title {other}; "
          f"entries missed {len(missed_ids)}; index files={stats['files']} chunks={stats['chunks']})")
    return (OK if total and ok == total else FAIL), ev, {"results": results, "db": db, "missed_ids": missed_ids,
                                                          "total": total}


def neg_leaks(hits, ledger, ids) -> list:
    hit = fly.ukdl_hit(hits, ledger)
    if hit is None:
        return []
    return [i for i in ids if fly.title_is_entry(hit.get("title", ""), i)]


def leg_recall_added():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    verdict, ev, _d = recall_added(rows)
    return verdict, ev


def leg_recall_neg():
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    ids = [r["id"] for r in added_rows(rows)]
    ledger = _ROOT / fly.LEDGER_REL
    if not ledger.is_file() or not ids:
        return UNKNOWN, "ledger input or ADDED ids absent (reason NO_LEDGER_OR_IDS)"
    planted = [{"path": str(ledger), "title": ids[0] + " -- planted", "kind": "ukdl"}]
    clean = [{"path": str(ledger), "title": "T-PRODUCERLESS-FIELD-001 -- other", "kind": "ukdl"}]
    control = len(neg_leaks(planted, ledger, ids)) == 1 and neg_leaks(clean, ledger, ids) == [] \
        and neg_leaks([], ledger, ids) == []
    _l, db, _s = real_index()
    queries = DIST_UNRELATED + (DIST_NEAR_MISS,)
    leaks = [i for q in queries for i in neg_leaks(fly.recall.query(q, "", db), ledger, ids)]
    ledger_hits = sum(fly.ukdl_hit(fly.recall.query(q, "", db), ledger) is not None for q in queries)
    good = control and not leaks
    return (OK if good else FAIL), (f"queries={len(queries)} entry_leaks={len(leaks)} {leaks[:3]} "
                                    f"ledger_hits={ledger_hits}; control planted_flagged="
                                    f"{len(neg_leaks(planted, ledger, ids))} clean_flagged={len(neg_leaks(clean, ledger, ids))}")


def legs_distill():
    return [("V-DIST-DISTILL-TABLE", leg_distill_table),
            ("V-DIST-CLASS-FLOOR", leg_class_floor),
            ("V-DIST-PARAPHRASE-HYGIENE", leg_paraphrase_hygiene),
            ("V-DIST-LEDGER-APPEND", leg_ledger_append),
            ("V-DIST-DUP-CITES", leg_dup_cites),
            ("V-DIST-RECALL-ADDED", leg_recall_added),
            ("V-DIST-RECALL-NEG", leg_recall_neg)]


# ---- distillation mutants and the copy control (D-08): each plant is applied to a temporary copy ----

WEAK = "WEAK"  # a plant whose leg went red for the wrong reason or only in part is not a caught plant


def entry_marker(text: str, entry_id: str) -> str:
    """A phrase from the entry's own trigger line, used only as presence-only evidence."""
    start, end = fly.locate_entry(text, entry_id)
    for ln in text.split("\n")[start:end]:
        if ln.startswith("**TRIGGER:**"):
            return ln[len("**TRIGGER:**"):].strip()[:30]
    raise ValueError("entry has no trigger line")


def dist_mutant(mid: str, desc: str, gate: str, fn):
    """OK only when the planted leg returned FAIL for the planted reason; fn returns (verdict, evidence, extra)."""
    try:
        verdict, _ev, extra = fn()
    except (OSError, ValueError, sqlite3.Error) as exc:
        return FAIL, f"MUTANT {mid}: could not be applied ({type(exc).__name__}: {exc})"
    if verdict != FAIL:
        return FAIL, f"MUTANT {mid}: NOT caught by {gate} verdict={verdict} ({desc}){extra}"
    return OK, f"MUTANT {mid}: RED observed gate={gate} verdict={verdict} ({desc}){extra}"


def recall_mutant(rows, mutate, extra=None):
    """Mutate one ADDED entry in a copy of the real ledger and run the recall-added leg over the copy.
    FAIL only when exactly that entry is missed by both of its paraphrases and no other entry is."""
    target = added_rows(rows)[0]["id"]
    text = (_ROOT / fly.LEDGER_REL).read_text(encoding="utf-8")
    mutated, changes = mutate(text, target)
    if mutated == text:
        raise ValueError("mutation left the ledger text unchanged")
    copy = fly.mutated_copy(mutated, "ukdl-universal.md")
    verdict, ev, detail = recall_added(rows, copy)
    own = [x for x in detail.get("results", []) if x["id"] == target]
    exact = verdict == FAIL and detail["missed_ids"] == [target] and own and not any(x["ok"] for x in own)
    more = extra(detail, target, text) if extra else ""
    return (FAIL if exact else WEAK), ev, (f" entry={target} changes={changes} paraphrases_missed="
                                           f"{sum(not x['ok'] for x in own)} of {len(own)} "
                                           f"other_entries_missed={len(detail['missed_ids']) - (target in detail['missed_ids'])}{more}")


def _rename_extra(detail, target, text) -> str:
    marker = entry_marker(text, target)
    own = [x for x in detail["results"] if x["id"] == target]
    pres = [x["hit"] is not None and marker in fly.chunk_body(detail["db"], x["hit"]["id"]) for x in own]
    pref = [x["hit"] is not None and str(x["hit"].get("title", "")).startswith(target) for x in own]
    return f" presence_only={'pass' if all(pres) else 'fail'} prefix_only={'pass' if all(pref) else 'fail'}"


def mutant_legs_dist():
    rows, err = load_rows()
    specs = []
    if rows is not None:
        base = base_ledger_bytes()
        ledger = _ROOT / fly.LEDGER_REL
        ids = [r["id"] for r in added_rows(rows)]

        def m3_mutate(text, target):
            _l, db, _s = real_index()
            row = next(r for r in rows if r["id"] == target)
            terms = set()
            for key in ("p1", "p2"):
                hit = fly.ukdl_hit(fly.recall.query(row[key], "", db), ledger)
                if hit is not None:
                    terms.update(hit.get("matched") or [])
            return fly.scrub_entry_terms(text, sorted(terms), target)

        def m4():
            flipped = bytearray(ledger.read_bytes())
            flipped[len(base) // 3] ^= 0x01
            v, ev = check_ledger_append(base, bytes(flipped), ids)
            return v, ev, ""

        def m5():
            planted = [dict(r, detail="duplicate_of=T-ABSENT-FROM-THE-LEDGER-001")
                       if r["disposition"] == "NOT_PROMOTED" and r["detail"].startswith("duplicate_of=") else r
                       for r in rows]
            _l, db, _s = real_index()
            v, ev = check_dup_cites(planted, ledger.read_text(encoding="utf-8"),
                                    lambda p: [h.get("title", "") for h in fly.recall.query(p, "", db)])
            return v, ev, ""

        def m6():
            v, ev = check_floor([r for r in rows if r["class"] != "HR"])
            return v, ev, ""

        specs = [
            ("M1", "the block of one ADDED entry cut out of the ledger copy", "V-DIST-RECALL-ADDED",
             lambda: recall_mutant(rows, lambda t, e: fly.cut_entry_block(t, e))),
            ("M2", "the same entry's id renamed with a suffix, body kept", "V-DIST-RECALL-ADDED",
             lambda: recall_mutant(rows, lambda t, e: fly.rename_entry_id(t, e), _rename_extra)),
            ("M3", "the entry's retrieval terms scrubbed, id token kept", "V-DIST-RECALL-ADDED",
             lambda: recall_mutant(rows, m3_mutate)),
            ("M4", "one byte inside the original ledger prefix changed", "V-DIST-LEDGER-APPEND", m4),
            ("M5", "a duplicate_of replaced by an id absent from the ledger", "V-DIST-DUP-CITES", m5),
            ("M6", "every HR row removed from the table copy", "V-DIST-CLASS-FLOOR", m6),
        ]
    out = []
    for mid, desc, gate, fn in specs:
        out.append((f"V-DIST-MUTANT-{mid}", (lambda m=mid, d=desc, g=gate, f=fn: dist_mutant(m, d, g, f))))
    if rows is None:
        out.append(("V-DIST-MUTANT-M1-M6", lambda: (UNKNOWN, f"candidate table not readable (reason {err})")))
    return out


def leg_dist_copy_control():
    """The unmodified ledger copy keeps the recall and append legs green (the plants above are not the cause)."""
    rows, err = load_rows()
    if rows is None:
        return UNKNOWN, f"candidate table not readable (reason {err})"
    base = base_ledger_bytes()
    real = _ROOT / fly.LEDGER_REL
    if base is None or not real.is_file():
        return UNKNOWN, "base ledger revision or working ledger unreadable (reason NO_BASE_REV)"
    copy = fly.mutated_copy(real.read_text(encoding="utf-8"), "ukdl-universal.md")
    v_rec, ev_rec, _d = recall_added(rows, copy)
    v_app, _ev = check_ledger_append(base, copy.read_bytes(), [r["id"] for r in added_rows(rows)])
    good = v_rec == OK and v_app == OK
    return (OK if good else FAIL), f"unmodified_copy recall_added={v_rec} append={v_app}; {ev_rec}"


def legs_distill_proof():
    return [("V-DIST-COPY-CONTROL", leg_dist_copy_control)] + mutant_legs_dist()


# ---- backlog reconciliation legs (plan 05-03): dispositions, evidence, carried rows, issue drafts ------

DISP_VOCAB = ("ACCEPTED", "PARTIAL", "OPEN", "BLOCKED", "NOT_APPLICABLE", "UNKNOWN")
EPIC_BASE_REV = BASE_LEDGER_REV
HF20_BLOCKER = "Owner has not named a product"
# A row in one of these states is never offered as the next piece of work (D-05).
NON_ACTIONABLE = ("BLOCKED", "NOT_APPLICABLE", "UNKNOWN")
ISSUE_DIR_GLOB = ".planning/phases/05-*"
ISSUE_FILES = {"comments": "05-ISSUE-COMMENTS.md", "c26": "05-ISSUE-26-COMMENT.md", "c15": "05-ISSUE-15-COMMENT.md"}

_STATUS_RE = re.compile(r"^Epic status: (.*)$")
_COUNTS_RE = re.compile(r"ACCEPTED=(\d+) PARTIAL=(\d+) OPEN=(\d+) BLOCKED=(\d+) NOT_APPLICABLE=(\d+) "
                        r"UNKNOWN=(\d+) of (\d+)")
_CARRIED_HEAD_RE = re.compile(r"^### 6\.1\b.*$")
_CARRIED_ROW_RE = re.compile(r"^\|\s*(OX-HF-\d{2}(?: real leg)?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*$")
_VERDICT_LINE_RE = re.compile(r"^Receipt verdict:[ \t]*(\S+)\s*$")
# A sentence that declares the whole epic finished. Negated wording ("is not ...") does not match.
_CLAIM_RE = re.compile(r"\bepic\s+(?:is\s+|are\s+|now\s+|has\s+been\s+)*(?:complete[d]?|done|finished|closed)\b"
                       r"|\ball\s+(?:25\s+)?(?:obligations|rows)\s+(?:are\s+)?(?:accepted|complete[d]?|done)\b", re.I)
# GitHub's linking verbs, any inflection, followed within a short window by an issue reference.
_CLOSING_RE = re.compile(r"\b(?:clos(?:e[sd]?|ing)|fix(?:e[sd]|ing)?|resolv(?:e[sd]?|ing))\b[^\n]{0,30}?"
                         r"(?:#|issues/)(?:26|15)\b", re.I)
_CLOSE_CMD_RE = re.compile(r"gh\s+issue\s+(?:close|reopen|delete|edit|lock)\b|--close\b", re.I)
_OWNER_CMD_RE = re.compile(r"^OWNER-CMD issue-(?P<n>26|15) (?P<cmd>.*?)\s+# writes: (?P<w>.*?); expects: (?P<e>.+)$")
_PTR_RE = re.compile(r"^(?P<kind>path|sha|gate):(?P<val>\S+)$")


def parse_disp(text: str):
    """The dispositions block of the epic file as data, or None when the section is absent: rows (in file
    order, duplicates kept), the status line and its declared counts, and the carried subsection lines."""
    sec = dispositions_section(text)
    if sec is None:
        return None
    rows, status, carried_lines, in_carried = [], None, [], False
    for ln in sec["body"].splitlines():
        if _CARRIED_HEAD_RE.match(ln):
            in_carried = True
            continue
        if in_carried:
            carried_lines.append(ln)
        if re.match(r"^\|\s*HF-\d{2}\s*\|", ln):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows.append({"id": cells[0], "n_cells": len(cells),
                         "disposition": cells[1] if len(cells) > 1 else "",
                         "evidence": cells[2] if len(cells) > 2 else "",
                         "residual": cells[3] if len(cells) > 3 else ""})
        m = _STATUS_RE.match(ln)
        if m and status is None:
            body = m.group(1)
            cm = _COUNTS_RE.search(body)
            status = {"line": ln, "verdict": body.split(" (")[0].strip(),
                      "counts": tuple(int(x) for x in cm.groups()) if cm else None}
    return {"date": sec["date"], "body": sec["body"], "rows": rows, "status": status,
            "carried": "\n".join(carried_lines)}


def derive_counts(rows) -> tuple:
    return tuple(sum(1 for r in rows if r["disposition"] == v) for v in DISP_VOCAB)


def split_pointers(cell: str) -> list:
    cell = (cell or "").strip()
    if cell in ("", "-"):
        return []
    return [p.strip() for p in cell.split(";") if p.strip()]


def detail_problem(r):
    """None, or why a row's Evidence and Residual cells do not carry what its disposition requires."""
    d, res, ptrs = r["disposition"], r["residual"], split_pointers(r["evidence"])
    if r["n_cells"] != 4:
        return f"{r['id']} has {r['n_cells']} cells (want 4)"
    if d in ("ACCEPTED", "PARTIAL") and not ptrs:
        return f"{r['id']} {d} carries no evidence pointer"
    if d == "ACCEPTED" and not res:
        return f"{r['id']} ACCEPTED has an empty residual cell"
    prefix = {"PARTIAL": "residual=", "OPEN": "reason=", "BLOCKED": "blocker=", "NOT_APPLICABLE": "rationale="}.get(d)
    if prefix and not (res.startswith(prefix) and len(res) > len(prefix)):
        return f"{r['id']} {d} residual does not start with {prefix}"
    if d == "UNKNOWN" and not re.match(r"reason=[A-Z][A-Z0-9_]+\b", res):
        return f"{r['id']} UNKNOWN has no enumerated reason"
    return None


def check_disp_table(p, epic_rows=None):
    """Table-level verdict: 25 unique ids, the vocabulary, the per-disposition detail rule, counts equal to the
    derived counts, HF-20 BLOCKED on the Owner naming a product, and (when the epic rows are given) no ACCEPTED
    row whose dependencies are not all ACCEPTED."""
    if p is None:
        return FAIL, "no dispositions section"
    rows = p["rows"]
    ids = [r["id"] for r in rows]
    missing = [i for i in HF_IDS if i not in ids]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    extra = sorted({i for i in ids if i not in HF_IDS})
    problems = []
    for r in rows:
        if r["disposition"] not in DISP_VOCAB:
            problems.append(f"{r['id']} disposition {r['disposition']!r} outside the vocabulary")
            continue
        why = detail_problem(r)
        if why:
            problems.append(why)
    derived = derive_counts(rows)
    st = p["status"]
    if st is None or st["counts"] is None:
        problems.append("status line absent or carries no counts")
    elif st["counts"] != derived + (len(HF_IDS),):
        problems.append(f"status counts {st['counts']} differ from derived {derived + (len(HF_IDS),)}")
    by = {r["id"]: r for r in rows}
    h20 = by.get("HF-20")
    if h20 is not None and not (h20["disposition"] == "BLOCKED" and HF20_BLOCKER in h20["residual"]):
        problems.append("HF-20 is not BLOCKED on the Owner naming a product")
    if epic_rows:
        accepted = {r["id"] for r in rows if r["disposition"] == "ACCEPTED"}
        for er in epic_rows:
            if er["id"] in accepted and any(d not in accepted for d in er["deps"]):
                problems.append(f"{er['id']} ACCEPTED while a dependency is not")
    good = not missing and not dup and not extra and not problems and len(rows) == len(HF_IDS)
    return (OK if good else FAIL), (f"rows={len(rows)} missing={missing} duplicated={dup} extra={extra} "
                                    f"counts={dict(zip(DISP_VOCAB, derived))} problems={len(problems)} {problems[:3]}")


def synth_section(disp=None, drop=(), status=None) -> str:
    """A minimal well-formed dispositions section for the controls, built from a map of id to disposition."""
    d = {i: "OPEN" for i in HF_IDS}
    d.update({"HF-01": "ACCEPTED", "HF-03": "PARTIAL", "HF-20": "BLOCKED"})
    d.update(disp or {})
    cells = {"ACCEPTED": ("path:a; gate:V-A", "-"), "PARTIAL": ("path:a", "residual=r"), "OPEN": ("-", "reason=r"),
             "BLOCKED": ("-", "blocker=" + HF20_BLOCKER), "NOT_APPLICABLE": ("-", "rationale=r"),
             "UNKNOWN": ("-", "reason=NEEDS_X")}
    lines = [DISPOSITIONS_HEADING, "", "Dated: 2026-12-05", "", "| ID | Disposition | Evidence | Residual |",
             "| --- | --- | --- | --- |"]
    for i in HF_IDS:
        if i in drop:
            continue
        ev, res = cells.get(d[i], ("-", "x"))
        lines.append(f"| {i} | {d[i]} | {ev} | {res} |")
    counts = status or tuple(sum(1 for i in HF_IDS if d[i] == v) for v in DISP_VOCAB)
    lines += ["", "Epic status: NOT COMPLETE (" + " ".join(f"{v}={n}" for v, n in zip(DISP_VOCAB, counts))
              + f" of {len(HF_IDS)})"]
    return "\n".join(lines) + "\n"


def table_controls_hf() -> dict:
    good = check_disp_table(parse_disp(synth_section()))[0]
    dropped = check_disp_table(parse_disp(synth_section(drop=("HF-13",))))[0]
    badword = check_disp_table(parse_disp(synth_section(disp={"HF-05": "DONE"})))[0]
    miscount = check_disp_table(parse_disp(synth_section(status=(9, 9, 9, 9, 9, 9))))[0]
    absent = check_disp_table(parse_disp("# epic\n"))[0]
    return {"synthetic_good_passes": good == OK, "dropped_row_refused": dropped == FAIL,
            "word_outside_vocabulary_refused": badword == FAIL, "miscounted_status_refused": miscount == FAIL,
            "absent_section_refused": absent == FAIL}


def leg_hf_dispositions():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    return with_controls(check_disp_table(parse_disp(text), parse_hf_table(text)), table_controls_hf())


# ---- evidence pointers -------------------------------------------------------------------------------

_TOOL_TEXTS = {}


def tracked_tool_texts(root: Path = _ROOT) -> dict:
    """Tracked files under tools/ (git ls-files, read only) mapped to their working-tree text."""
    key = str(root)
    if key not in _TOOL_TEXTS:
        out = {}
        try:
            done = subprocess.run(["git", "-C", str(root), "ls-files", "--", "tools"], capture_output=True,
                                  text=True, timeout=60)
            names = done.stdout.split("\n") if done.returncode == 0 else []
        except (OSError, subprocess.SubprocessError):
            names = []
        for n in filter(None, names):
            try:
                out[n] = (Path(root) / n).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
        _TOOL_TEXTS[key] = out
    return _TOOL_TEXTS[key]


def resolve_pointer(ptr: str, root: Path = _ROOT):
    """(True, '') when the pointer resolves, else (False, why). path: an existing repository path; sha: an
    ancestor of HEAD; gate: an existing tracked file under tools/ or a V- id found as a whole token in one."""
    m = _PTR_RE.match(ptr)
    if not m:
        return False, "malformed pointer"
    kind, val = m.group("kind"), m.group("val")
    if kind == "path":
        if val.startswith("/") or ".." in Path(val).parts:
            return False, "path escapes the repository"
        return ((Path(root) / val).exists(), "path absent")
    if kind == "sha":
        if not re.fullmatch(r"[0-9a-f]{7,40}", val):
            return False, "not a hex sha"
        try:
            done = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", val, "HEAD"],
                                  capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return False, "git unavailable"
        return (done.returncode == 0, "sha is not an ancestor of HEAD")
    texts = tracked_tool_texts(root)
    if val.startswith("tools/"):
        return (val in texts, "no tracked file")
    if not re.fullmatch(r"V-[A-Z0-9-]+", val):
        return False, "not a gate id or tools path"
    rx = re.compile(r"(?<![A-Z0-9-])" + re.escape(val) + r"(?![A-Z0-9-])")
    return (any(rx.search(t) for t in texts.values()), "gate id not found in a tracked tools file")


def check_evidence(p, root: Path = _ROOT):
    if p is None:
        return FAIL, "no dispositions section"
    bad, n = [], 0
    for r in p["rows"]:
        ptrs = split_pointers(r["evidence"])
        if r["disposition"] == "ACCEPTED" and not any(x.startswith("gate:") for x in ptrs):
            bad.append(f"{r['id']} ACCEPTED without a gate pointer")
        for ptr in ptrs:
            n += 1
            ok, why = resolve_pointer(ptr, root)
            if not ok:
                bad.append(f"{r['id']} {ptr[:60]} ({why})")
    return (OK if not bad else FAIL), f"{n} pointer(s) checked, unresolved={len(bad)} {bad[:3]}"


def evidence_controls() -> dict:
    head = subprocess.run(["git", "-C", str(_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                          timeout=60).stdout.strip()
    ghost_gate = "V-NOPE-" + "UNRESOLVABLE"  # built, never written whole: the gate file would resolve it
    ghost_path = "no/such/" + "file.md"
    return {"real_path_resolves": resolve_pointer("path:" + EPIC_REL)[0],
            "real_sha_resolves": bool(head) and resolve_pointer("sha:" + head)[0],
            "real_gate_resolves": resolve_pointer("gate:V-HF-MATRIX-PREMISES")[0],
            "absent_path_refused": not resolve_pointer("path:" + ghost_path)[0],
            "bad_sha_refused": not resolve_pointer("sha:" + "0123456789abcdef" * 2 + "01234567")[0],
            "absent_gate_refused": not resolve_pointer("gate:" + ghost_gate)[0],
            "accepted_without_gate_refused":
                check_evidence(parse_disp(synth_section().replace("path:a; gate:V-A", "path:" + EPIC_REL)))[0] == FAIL}


def leg_hf_evidence():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    return with_controls(check_evidence(parse_disp(text)), evidence_controls())


# ---- prefix, not-complete, carried rows ---------------------------------------------------------------

def git_show_bytes(rev: str, rel: str, root: Path = _ROOT):
    try:
        done = subprocess.run(["git", "-C", str(root), "show", f"{rev}:{rel}"], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 and done.stdout else None


def check_prefix(base: bytes, work: bytes):
    ok = work.startswith(base)
    return (OK if ok else FAIL), f"prefix_intact={ok} base_bytes={len(base)} work_bytes={len(work)}"


def leg_hf_prefix():
    base = git_show_bytes(EPIC_BASE_REV, EPIC_REL)
    work = _ROOT / EPIC_REL
    if base is None or not work.is_file():
        return UNKNOWN, "base epic revision or working epic unreadable (reason NO_BASE_REV)"
    flipped = bytearray(work.read_bytes())
    flipped[len(base) // 2] ^= 0x01
    control = check_prefix(base, bytes(flipped))[0] == FAIL
    return with_controls(check_prefix(base, work.read_bytes()), {"prefix_byte_flip_refused": control})


def check_not_complete(p):
    if p is None:
        return FAIL, "no dispositions section"
    derived = derive_counts(p["rows"])
    not_all = derived[0] != len(HF_IDS)
    st = p["status"]
    verdict_ok = st is not None and (st["verdict"] == "NOT COMPLETE" or not not_all)
    claims = [ln[:60] for ln in p["body"].splitlines() if not _STATUS_RE.match(ln) and _CLAIM_RE.search(ln)]
    good = verdict_ok and not claims
    return (OK if good else FAIL), (f"accepted={derived[0]} of {len(HF_IDS)} status_verdict="
                                    f"{st['verdict'] if st else None!r} completion_claims={len(claims)} {claims[:2]}")


def leg_hf_not_complete():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    planted = parse_disp(synth_section() + "\nThe epic is complete.\n")
    wrong = parse_disp(synth_section().replace("NOT COMPLETE", "COMPLETE"))
    negated = parse_disp(synth_section() + "\nThe epic is not complete.\n")
    c = {"planted_claim_refused": check_not_complete(planted)[0] == FAIL,
         "complete_status_refused": check_not_complete(wrong)[0] == FAIL,
         "negated_sentence_passes": check_not_complete(negated)[0] == OK}
    return with_controls(check_not_complete(parse_disp(text)), c)


def check_carried(p, p3_disp, p3_verif):
    """The carried subsection against the Phase 3 dispositions text: the eleven deferred rows with their
    Phase 3 reasons, the UNKNOWN rows, the OX-HF-10 real leg and the receipt verdict, nothing more."""
    if p is None:
        return FAIL, "no dispositions section"
    if p3_disp is None:
        return UNKNOWN, "Phase 3 dispositions file not found (reason NO_P3_FILE)"
    p3 = parse_p3_dispositions(p3_disp)
    expected, problems = {}, []
    for n in DEFERRED_ELEVEN + UNKNOWN_ROWS:
        r = p3["rows"].get(n)
        want = "DEFER" if n in DEFERRED_ELEVEN else "UNKNOWN"
        if r is None or r["planned"] != want:
            problems.append(f"{n} is no longer {want} in the Phase 3 file")
        else:
            expected[n] = (want, r["reason"])
    r10 = p3["rows"].get("OX-HF-10")
    if r10 is None or r10["planned"] != "PARTIAL":
        problems.append("OX-HF-10 is no longer PARTIAL in the Phase 3 file")
    if not has_ox10_residual(p3_verif):
        return UNKNOWN, "OX-HF-10 residual record absent (reason NO_RESIDUAL_RECORD)"
    expected["OX-HF-10 real leg"] = ("PARTIAL", "NO_LIVE_PRODUCER")
    found, verdicts = {}, []
    for ln in p["carried"].splitlines():
        m = _CARRIED_ROW_RE.match(ln)
        if m:
            found.setdefault(m.group(1), []).append((m.group(2), m.group(3)))
        v = _VERDICT_LINE_RE.match(ln)
        if v:
            verdicts.append(v.group(1))
    missing = [n for n in expected if n not in found]
    extra = [n for n in found if n not in expected]
    dup = [n for n, v in found.items() if len(v) > 1]
    wrong = [n for n in expected if n in found and found[n][0] != expected[n]]
    verdict_ok = verdicts == [p3["verdict"]] and p3["verdict"] == CARRIED_VERDICT
    good = not problems and not missing and not extra and not dup and not wrong and verdict_ok
    return (OK if good else FAIL), (f"carried={len(found)} expected={len(expected)} missing={missing} extra={extra} "
                                    f"duplicated={dup} mismatch={wrong} verdict_lines={verdicts} "
                                    f"p3_problems={problems[:2]}")


def leg_hf_carried():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    disp, verif = real_p3()
    p = parse_disp(text)
    empty = dict(p or {"body": "", "rows": [], "status": None}, carried="")
    control = True if disp is None or verif is None else check_carried(empty, disp, verif)[0] == FAIL
    return with_controls(check_carried(p, disp, verif), {"empty_subsection_refused": control})


# ---- prioritization -----------------------------------------------------------------------------------

def disposition_items(epic_rows, disp, non_actionable=NON_ACTIONABLE) -> list:
    """BacklogItems from the dispositions: done only for ACCEPTED, blockers are the dependencies that are not
    ACCEPTED, and a row in a non-actionable state carries a state blocker of its own."""
    done = {i for i, d in disp.items() if d == "ACCEPTED"}
    out = []
    for it in to_backlog_items(epic_rows, done):
        d = disp.get(it.id)
        extra = (f"{d}:{it.id}",) if d in non_actionable else ()
        out.append(dataclasses.replace(it, blockers=it.blockers + extra))
    return out


def check_prioritize(epic_rows, disp, non_actionable=NON_ACTIONABLE):
    by = {r["id"]: r for r in epic_rows}
    problems = []
    rec = what_now(disposition_items(epic_rows, disp, non_actionable)).recommended
    actionable = [i for i, d in disp.items() if d != "ACCEPTED" and d not in NON_ACTIONABLE
                  and all(disp.get(x) == "ACCEPTED" for x in by[i]["deps"])]
    p0 = [i for i in actionable if by[i]["priority"] == 0]
    if actionable and rec is None:
        problems.append("nothing recommended although a row is actionable")
    if rec is not None:
        if disp.get(rec.id) == "ACCEPTED":
            problems.append(f"{rec.id} is ACCEPTED yet recommended")
        if disp.get(rec.id) in NON_ACTIONABLE:
            problems.append(f"{rec.id} is {disp.get(rec.id)} yet recommended")
        if any(disp.get(x) != "ACCEPTED" for x in by[rec.id]["deps"]):
            problems.append(f"{rec.id} recommended with a dependency not ACCEPTED")
        if p0 and rec.priority != 0:
            problems.append(f"{rec.id} recommended although a P0 row is actionable")
    all_done = {i: "ACCEPTED" for i in disp}
    none_rec = what_now(disposition_items(epic_rows, all_done, non_actionable)).recommended
    if none_rec is not None:
        problems.append(f"{none_rec.id} recommended with every row ACCEPTED")
    b_rec = what_now(disposition_items(epic_rows, dict(all_done, **{"HF-20": "BLOCKED"}), non_actionable)).recommended
    opened = what_now(disposition_items(epic_rows, dict(all_done, **{"HF-20": "OPEN"}), non_actionable)).recommended
    if b_rec is not None:
        problems.append(f"a BLOCKED row is recommended ({b_rec.id})")
    if opened is None or opened.id != "HF-20":
        problems.append("the same row OPEN is not recommended")
    return (OK if not problems else FAIL), (f"recommended={rec.id if rec else None} actionable_p0={p0} "
                                            f"all_accepted_recommends={none_rec.id if none_rec else None} "
                                            f"HF-20_blocked_recommends={b_rec.id if b_rec else None} "
                                            f"HF-20_open_recommends={opened.id if opened else None} "
                                            f"problems={len(problems)} {problems[:3]}")


def leg_hf_prioritize():
    text = read_epic()
    if text is None:
        return UNKNOWN, "epic file not found (reason NO_EPIC)"
    p = parse_disp(text)
    if p is None:
        return FAIL, "no dispositions section"
    rows = parse_hf_table(text)
    disp = {r["id"]: r["disposition"] for r in p["rows"]}
    if sorted(disp) != list(HF_IDS):
        return FAIL, f"dispositions do not cover the 25 ids ({len(disp)} found)"
    return check_prioritize(rows, disp)


# ---- issue drafts -------------------------------------------------------------------------------------

def read_issue_files(root: Path = _ROOT):
    """(texts, absent): file key to text for the three draft files under the phase 5 directory."""
    hits = sorted(Path(root).glob(ISSUE_DIR_GLOB))
    texts, absent = {}, []
    for key, name in ISSUE_FILES.items():
        f = hits[0] / name if hits else None
        if f is not None and f.is_file():
            texts[key] = f.read_text(encoding="utf-8")
        else:
            absent.append(name)
    return texts, absent


def check_issue_drafts(files: dict, counts, root: Path = _ROOT):
    problems = []
    comments, c26, c15 = files["comments"], files["c26"], files["c15"]
    states = re.findall(r"^STATE:[ \t]*(\S*)", comments, re.M)
    if states != ["NOT-POSTED"]:
        problems.append(f"state lines {states}")
    seen = []
    for ln in comments.splitlines():
        if not ln.startswith("OWNER-CMD"):
            continue
        m = _OWNER_CMD_RE.match(ln)
        if not m:
            problems.append("an OWNER-CMD line does not follow the grammar")
            continue
        n, cmd = m.group("n"), m.group("cmd")
        seen.append(n)
        cm = re.search(r"gh issue comment (\d+)\b", cmd)
        bf = re.search(r"--body-file (\S+)", cmd)
        want = ISSUE_FILES["c" + n]
        if not cm or cm.group(1) != n or not bf:
            problems.append(f"issue-{n} command lacks gh issue comment {n} or --body-file")
        elif Path(bf.group(1)).name != want or not (Path(root) / bf.group(1)).is_file():
            problems.append(f"issue-{n} body file does not resolve to {want}")
    if sorted(seen) != ["15", "26"]:
        problems.append(f"OWNER-CMD tags {seen}")
    if not re.search(r"^FLAGS-CONFIRMED gh (?:yes|no)\b", comments, re.M):
        problems.append("no FLAGS-CONFIRMED line")
    elif re.search(r"^FLAGS-CONFIRMED gh no\b(?!.*UNVERIFIED)", comments, re.M):
        problems.append("FLAGS-CONFIRMED no without UNVERIFIED")
    texts = {"comments": comments, "c26": c26, "c15": c15}
    for name, t in texts.items():
        if _CLOSING_RE.search(t):
            problems.append(f"{name} has a closing keyword next to an issue reference")
        if _CLOSE_CMD_RE.search(t):
            problems.append(f"{name} carries a close command")
    first = next((ln for ln in c15.splitlines() if ln.strip()), "")
    if "IDENTITY=UNKNOWN" not in first:
        problems.append("the issue 15 draft does not open with IDENTITY=UNKNOWN")
    for name in ("c26", "c15"):
        found = _COUNTS_RE.findall(texts[name])
        want = None if counts is None else tuple(counts) + (len(HF_IDS),)
        if len(found) != 1 or want is None or tuple(int(x) for x in found[0]) != want:
            problems.append(f"{name} counts {found} differ from the table {want}")
    if fly.gate_paths(texts)[0] != OK:
        problems.append("a draft carries a downstream path pattern")
    if fly.gate_claim_scope(texts)[0] != OK:
        problems.append("a draft carries a claim-scope phrase")
    return (OK if not problems else FAIL), f"files=3 owner_cmds={sorted(seen)} problems={len(problems)} {problems[:3]}"


def issue_controls() -> dict:
    return {"closing_keyword_flagged": bool(_CLOSING_RE.search("This comment closes #26 for good.")),
            "closing_keyword_neutral_passes": not _CLOSING_RE.search("See the status note for issue 26 below."),
            "close_command_flagged": bool(_CLOSE_CMD_RE.search("gh issue " + "close 26")),
            "comment_command_passes": not _CLOSE_CMD_RE.search("gh issue comment 26 --body-file x"),
            "path_scan_control": fly.control_paths()[0] == OK,
            "claim_scope_control": fly.control_claim_scope()[0] == OK}


def leg_issue_drafts():
    texts, absent = read_issue_files()
    if absent:
        return FAIL, f"draft files absent: {absent}"
    text = read_epic()
    p = parse_disp(text) if text is not None else None
    counts = derive_counts(p["rows"]) if p else None
    return with_controls(check_issue_drafts(texts, counts), issue_controls())


def leg_hf_published_scan():
    """Paths and claim-scope phrases over the new epic section and the three drafts."""
    text = read_epic()
    p = parse_disp(text) if text is not None else None
    texts, absent = read_issue_files()
    if p is None or absent:
        return FAIL, f"nothing to scan (section present={p is not None}, drafts absent={absent})"
    scan = {"epic-section": p["body"], **texts}
    paths, claims = fly.gate_paths(scan), fly.gate_claim_scope(scan)
    v = OK if paths[0] == OK and claims[0] == OK else FAIL
    c = {"path_scan_control": fly.control_paths()[0] == OK, "claim_scope_control": fly.control_claim_scope()[0] == OK}
    return with_controls((v, f"{paths[1]}; {claims[1]}"), c)


def legs_hf():
    return [("V-DIST-HF-EVIDENCE", leg_hf_evidence),
            ("V-DIST-HF-PREFIX", leg_hf_prefix),
            ("V-DIST-HF-NOT-COMPLETE", leg_hf_not_complete),
            ("V-DIST-HF-CARRIED", leg_hf_carried),
            ("V-DIST-HF-PRIORITIZE", leg_hf_prioritize),
            ("V-DIST-ISSUE-DRAFTS", leg_issue_drafts),
            ("V-DIST-HF-PUBLISHED-SCAN", leg_hf_published_scan)]


# ---- disposition and issue mutants (plan 05-03): each plant is applied to an in-memory copy -------------

def hf_mutant(mid: str, desc: str, gate: str, reason: str, fn):
    """OK only when the planted leg returned FAIL and its evidence names the planted reason; a FAIL for
    another reason is WEAK, never a caught plant. fn returns the leg's (verdict, evidence)."""
    def run():
        verdict, ev = fn()
        if verdict == FAIL and reason not in ev:
            return WEAK, ev, f" wrong_reason_expected={reason!r}"
        return verdict, ev, f" reason={reason!r}"
    return dist_mutant(mid, desc, gate, run)


def plant_replace(text: str, old: str, new: str) -> str:
    """One replacement that must change the text exactly once; refuses a plant that matched nothing."""
    if text.count(old) != 1:
        raise ValueError(f"plant target occurs {text.count(old)} times")
    if old == new:
        raise ValueError("plant left the text unchanged")
    return text.replace(old, new)


def mutant_legs_hf():
    epic = read_epic()
    texts, absent = read_issue_files()
    p3_disp, p3_verif = real_p3()
    if epic is None or absent or p3_disp is None or p3_verif is None:
        return [("V-DIST-MUTANT-H1-I4", lambda: (UNKNOWN, "epic, drafts or Phase 3 files not found (reason NO_INPUT)"))]
    rows = parse_hf_table(epic)
    base = git_show_bytes(EPIC_BASE_REV, EPIC_REL)
    p = parse_disp(epic)
    counts = derive_counts(p["rows"]) if p else None
    disp = {r["id"]: r["disposition"] for r in p["rows"]} if p else {}
    ghost_gate = "gate:V-NOPE-" + "UNRESOLVABLE"

    def row_line(text, rid):
        # the last match: section 3 of the epic carries a table with the same ids, the dispositions follow it
        hits = list(re.finditer(rf"^\|\s*{rid}\s*\|.*$", text, re.M))
        if not hits:
            raise ValueError(f"row {rid} not found")
        return hits[-1].group(0)

    def drop_row(text, rid):
        return plant_replace(text, row_line(text, rid) + "\n", "")

    def with_issue(key, old, new):
        d = dict(texts)
        d[key] = plant_replace(d[key], old, new)
        return d

    gate_ev = row_line(epic, "HF-02")
    specs = [
        ("H1", "one row dropped from the dispositions table", "V-DIST-HF-DISPOSITIONS", "missing=['HF-13']",
         lambda: check_disp_table(parse_disp(drop_row(epic, "HF-13")), rows)),
        ("H2", "a disposition word outside the vocabulary", "V-DIST-HF-DISPOSITIONS", "outside the vocabulary",
         lambda: check_disp_table(parse_disp(plant_replace(epic, row_line(epic, "HF-05"),
                                                           row_line(epic, "HF-05").replace("| OPEN |", "| DONE |"))), rows)),
        ("H3", "one gate pointer replaced by an id no tracked file holds", "V-DIST-HF-EVIDENCE", "gate id not found",
         lambda: check_evidence(parse_disp(plant_replace(epic, gate_ev,
                                                         gate_ev.replace("gate:V-HF-LEX-EN", ghost_gate))))),
        ("H4", "the status verdict flipped to COMPLETE", "V-DIST-HF-NOT-COMPLETE", "status_verdict='COMPLETE'",
         lambda: check_not_complete(parse_disp(plant_replace(epic, "Epic status: NOT COMPLETE (",
                                                             "Epic status: COMPLETE (")))),
        ("H5", "one byte inside the original epic prefix changed", "V-DIST-HF-PREFIX", "prefix_intact=False",
         lambda: check_prefix(base, bytes(b ^ 1 if i == len(base) // 2 else b
                                          for i, b in enumerate(epic.encode("utf-8"))))),
        ("H6", "one carried row dropped from the carried subsection", "V-DIST-HF-CARRIED", "missing=['OX-HF-13']",
         lambda: check_carried(parse_disp(drop_row(epic, "OX-HF-13")), p3_disp, p3_verif)),
        ("I1", "a closing keyword next to an issue reference", "V-DIST-ISSUE-DRAFTS", "closing keyword",
         lambda: check_issue_drafts(with_issue("c26", "This comment makes no request to change the state of the issue.",
                                               "This comment closes #26 for good."), counts)),
        ("I2", "the state line flipped to POSTED", "V-DIST-ISSUE-DRAFTS", "state lines ['POSTED']",
         lambda: check_issue_drafts(with_issue("comments", "STATE: NOT-POSTED", "STATE: POSTED"), counts)),
        ("I3", "a draft's counts differ from the table", "V-DIST-ISSUE-DRAFTS", "differ from the table",
         lambda: check_issue_drafts(with_issue("c15", "ACCEPTED=2 PARTIAL=9", "ACCEPTED=3 PARTIAL=8"), counts)),
        ("I4", "a close command added to the comments file", "V-DIST-ISSUE-DRAFTS", "carries a close command",
         lambda: check_issue_drafts(with_issue("comments", "Whether either issue", "gh issue " + "close 26\nWhether either issue"),
                                    counts)),
        ("P1", "the prioritizer drops its state blockers", "V-DIST-HF-PRIORITIZE", "a BLOCKED row is recommended",
         lambda: check_prioritize(rows, disp, non_actionable=())),
    ]
    return [(f"V-DIST-MUTANT-{mid}", (lambda m=mid, d=desc, g=gate, r=reason, f=fn: hf_mutant(m, d, g, r, f)))
            for mid, desc, gate, reason, fn in specs]


def leg_hf_copy_control():
    """Unmodified in-memory and on-disk copies keep every disposition and issue leg green, so the plants
    above are the only cause of their red."""
    epic = read_epic()
    texts, absent = read_issue_files()
    p3_disp, p3_verif = real_p3()
    base = git_show_bytes(EPIC_BASE_REV, EPIC_REL)
    if epic is None or absent or p3_disp is None or p3_verif is None or base is None:
        return UNKNOWN, "epic, drafts, Phase 3 files or base revision not found (reason NO_INPUT)"
    copy = Path(fly._WORK_DIR) / "hf-epic-copy.md"
    copy.write_text(epic, encoding="utf-8")
    text = copy.read_text(encoding="utf-8")
    p = parse_disp(text)
    rows = parse_hf_table(text)
    disp = {r["id"]: r["disposition"] for r in p["rows"]}
    got = {"disp": check_disp_table(p, rows)[0], "evidence": check_evidence(p)[0],
           "not_complete": check_not_complete(p)[0], "carried": check_carried(p, p3_disp, p3_verif)[0],
           "prefix": check_prefix(base, text.encode("utf-8"))[0], "prioritize": check_prioritize(rows, disp)[0],
           "drafts": check_issue_drafts(texts, derive_counts(p["rows"]))[0]}
    good = all(v == OK for v in got.values())
    return (OK if good else FAIL), "unmodified_copy " + " ".join(f"{k}={v}" for k, v in got.items())


def legs_hf_proof():
    return [("V-DIST-HF-COPY-CONTROL", leg_hf_copy_control)] + mutant_legs_hf()


# ---- handoff and fresh-agent discoverability legs (plan 05-04) ------------------------------------------
#
# Scope (D-07): a process started in an export of COMMITTED content (git archive of HEAD) with its own
# empty home and a scrubbed environment observes the capability selection, the lesson recall, the
# backlog prioritization and the pointer chain through the export's own modules. This is module and
# script level over committed bytes. It says nothing about what any session loads, and it cannot show
# that an independent agent finds anything: that half is a record (V-DIST-FRESH-INDEP) and is UNKNOWN
# until an independent run exists.

HANDOFF_REL = "vault/specs/hfpe-handoff.md"
SPEC_REL = "vault/specs/human-first-value-realization.md"
PHASES_REL = "vault/specs/HFPE-PHASES.md"
CONTRACT_REL = "vault/capability_runtime/contracts/human_first_value.json"
HF_TEST_REL = "tools/test_human_first_value.py"
PHASE5_DIR_GLOB = ".planning/phases/05-*"
BRIEF_NAME = "05-FRESH-AGENT-BRIEF.md"
RESULT_NAME = "05-FRESH-AGENT-RESULT.md"
EVIDENCE5_NAME = "05-EVIDENCE.md"
FINAL = os.environ.get("HFPE_DIST_FINAL") == "1"
EXPORT_DIRS = ("modules", "tools", "vault/specs", "vault/capability_runtime", "vault/knowledge_base",
               "vault/lessons", "vault/hard_rules", "vault/plans", "vault/backlog", "vault/tower",
               ".planning/phases")
GATE_FILES = ("tools/test_human_first_value.py", "tools/test_tower_hf_candidate.py",
              "tools/test_orcax_reference_slice.py", "tools/test_hfpe_flywheel.py",
              "tools/test_hfpe_distillation.py", "tools/test_ceps_closed_loop.py",
              "tools/test_ceps_full_cycle.py")
OWNER_TAGS = ("bus", "recall", "fd07", "hr-seal", "issue-26", "issue-15", "hook-register")
HANDOFF_NAMES = DEFERRED_ELEVEN + UNKNOWN_ROWS + ("OX-HF-10", CARRIED_VERDICT, UNKNOWN_REASON, "NO_LIVE_PRODUCER",
                                                   "NOT COMPLETE")
CLAIM_SENTENCE = "says nothing about what a session loads at its prompt"
ATTEST_SENTENCE = "cannot prove that the run was independent"
FRESH_FORBIDDEN = ("hfpe", "human-first", "human first", "value-realization", "value realization", "f6", "ox-hf")
CHILD_TIMEOUT = 240
# The three changed-file fixture strings of the Phase 1 test, asserted verbatim against its source text.
CHANGED_POS = ("Tidy things up", "src/onboarding/page.html")
CHANGED_NEG = ("Tidy things up", "src/api/handlers.py")
HF_ID = "human_first_value"

# Child program: stdlib only, JSON on the last stdout line, the export reached through sys.path.
_CHILD = r'''
import json, os, sys
root, cmd, payload = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
sys.path.insert(0, root)
out = {"root": root}
if cmd == "select":
    from modules.capability_runtime import applicability as A
    out["module_file"] = A.__file__
    res = []
    for case in payload["cases"]:
        ctx = A.MissionContext(description=case["prompt"], changed_files=list(case["files"]))
        hit = None
        for a in A.evaluate_all(ctx):
            if a.capability_id == payload["cap"]:
                hit = a
        res.append({"id": case["id"], "found": hit is not None,
                    "verdict": hit.verdict.value if hit is not None else None,
                    "blocked": bool(hit is not None and hit.blocked)})
    out["results"] = res
elif cmd == "recall":
    from modules.gsd_x import recall
    out["module_file"] = recall.__file__
    stats = recall.refresh(recall.default_sources(), payload["db"])
    ledger = os.path.realpath(os.path.join(root, payload["ledger"]))
    res = []
    for q in payload["queries"]:
        first = None
        hits = recall.query(q, "", payload["db"])
        for h in hits:
            if os.path.realpath(h["path"]) == ledger:
                first = h
                break
        res.append({"title": first["title"] if first is not None else None, "hits": len(hits)})
    out["results"] = res
    out["stats"] = {"files": stats["files"], "chunks": stats["chunks"]}
elif cmd == "backlog":
    from modules.backlog_autopilot import engine
    out["module_file"] = engine.__file__
    res = {}
    for name, items in payload["variants"].items():
        built = [engine.BacklogItem(**dict(d, blockers=tuple(d["blockers"]))) for d in items]
        rec = engine.what_now(built).recommended
        res[name] = rec.id if rec is not None else None
    out["results"] = res
print(json.dumps(out))
'''


def _git_run(args, timeout=120):
    return subprocess.run(["git", "-C", str(_ROOT), *args], capture_output=True, timeout=timeout)


def export_specs():
    """Pathspecs for the export: the directories the legs read that exist at HEAD, and the root documents."""
    specs, skipped = [], []
    for d in EXPORT_DIRS:
        ok = _git_run(["rev-parse", "--verify", "-q", f"HEAD:{d}"]).returncode == 0
        (specs if ok else skipped).append(d)
    listing = _git_run(["ls-tree", "-z", "HEAD"]).stdout.decode("utf-8", errors="replace")
    for ent in listing.split("\0"):
        meta, _, name = ent.partition("\t")
        if meta.split(" ")[1:2] == ["blob"] and name.endswith(".md") and "/" not in name:
            specs.append(name)
    return specs, skipped


def _dir_stats(root: Path):
    files, size = 0, 0
    for dirpath, _d, names in os.walk(root):
        for n in names:
            files += 1
            size += os.path.getsize(os.path.join(dirpath, n))
    return files, size


def export_head(dest: Path):
    """Read-only archive of HEAD restricted to the pathspecs, extracted into the empty directory dest.
    Returns info; raises OSError or subprocess.SubprocessError when git cannot give the archive."""
    import io
    import tarfile
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        raise OSError("export destination is not empty")
    dest.mkdir(parents=True, exist_ok=True)
    specs, skipped = export_specs()
    head = _git_run(["rev-parse", "HEAD"]).stdout.decode().strip()
    done = _git_run(["archive", "--format=tar", "HEAD", "--", *specs], timeout=300)
    if done.returncode != 0 or not done.stdout:
        raise OSError("git archive produced nothing")
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tf:
        tf.extractall(dest, filter="data")
    files, size = _dir_stats(dest)
    return {"head": head, "specs": specs, "skipped": skipped, "files": files, "bytes": size}


_EXPORT = []


def real_export():
    """(root, info) of the one export shared by the legs, or (None, reason) when it cannot be built."""
    if not _EXPORT:
        try:
            root = _fresh_work("fresh-export-") / "export"
            _EXPORT.append((root, export_head(root)))
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            _EXPORT.append((None, f"NO_EXPORT {type(exc).__name__}: {exc}"))
    return _EXPORT[0]


def _fresh_work(prefix: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix, dir=fly._WORK_DIR))


def tree_listing(root: Path) -> list:
    """(relative path, size) of every file, sorted: a snapshot to prove a child did not write into the export."""
    out = []
    for dirpath, _d, names in os.walk(root):
        for n in names:
            p = os.path.join(dirpath, n)
            out.append((os.path.relpath(p, root), os.path.getsize(p)))
    return sorted(out)


def run_fresh(root: Path, cmd: str, payload: dict, snapshot: bool = False):
    """Start python3 -I -B in a subprocess with cwd set to the export, an environment holding only PATH
    and a fresh empty HOME, and parse the one JSON line it prints. Returns (data, problems): problems
    lists what a tripwire saw (files under the child home, files beside the database other than the
    database, a changed export tree, a module that was not the export's)."""
    home = _fresh_work("fresh-home-")
    dbdir = _fresh_work("fresh-db-")
    payload = dict(payload, db=str(dbdir / "recall.db"))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home), "USERPROFILE": str(home)}
    before = tree_listing(root) if snapshot else None
    problems = []
    try:
        done = subprocess.run([sys.executable, "-I", "-B", "-c", _CHILD, str(root), cmd, json.dumps(payload)],
                              cwd=str(root), env=env, capture_output=True, text=True, timeout=CHILD_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, [f"child did not run ({type(exc).__name__})"]
    stray_home = fly.scan_home(fly.list_files(home))
    stray_db = [f for f in fly.list_files(dbdir) if not f.startswith("recall.db")]
    if stray_home:
        problems.append(f"child wrote {len(stray_home)} file(s) under its home: {stray_home[:3]}")
    if stray_db:
        problems.append(f"child wrote beside its database: {stray_db[:3]}")
    if snapshot and tree_listing(root) != before:
        problems.append("the export tree changed during the child run")
    data = None
    if done.returncode != 0:
        problems.append(f"child exit {done.returncode}: {done.stderr.strip().splitlines()[-1:]}")
    else:
        try:
            data = json.loads(done.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            problems.append("child printed no JSON line")
    if data is not None:
        mod = Path(data.get("module_file", "")).resolve()
        if Path(root).resolve() not in mod.parents:
            problems.append(f"child module {mod} is not under the export")
    return data, problems


def mutant_root(export_root: Path, edits: dict) -> Path:
    """A per-mutant tree: every file of the export hard-linked, then each edited file replaced by a fresh
    file (unlinked first, never written through the link); an edit of None removes the file."""
    dest = _fresh_work("fresh-mutant-") / "export"
    for dirpath, dirs, names in os.walk(export_root):
        rel = os.path.relpath(dirpath, export_root)
        (dest / rel).mkdir(parents=True, exist_ok=True)
        for n in names:
            src, dst = os.path.join(dirpath, n), os.path.join(dest, rel, n)
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
    for rel, text in edits.items():
        target = dest / rel
        if target.exists():
            target.unlink()
        if text is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="")
    return dest


def read_rel(root: Path, rel: str):
    p = Path(root) / rel
    return p.read_text(encoding="utf-8") if p.is_file() else None


def phase5_dir(root: Path):
    hits = sorted(p for p in Path(root).glob(PHASE5_DIR_GLOB) if p.is_dir())
    return hits[0] if hits else None


# -- export integrity ------------------------------------------------------------------------------------

def check_export(root: Path, info: dict, planted_rel: str):
    """The export holds HEAD bytes for tracked files and does not hold the planted untracked path."""
    problems = []
    if Path(root, planted_rel).exists():
        problems.append(f"untracked file present in the export: {planted_rel}")
    for rel in (HANDOFF_REL, SPEC_REL, fly.LEDGER_REL):
        want = _git_run(["show", f"HEAD:{rel}"]).stdout
        got = Path(root, rel).read_bytes() if Path(root, rel).is_file() else None
        if got != want:
            problems.append(f"tracked file differs from HEAD or is absent: {rel}")
    if not info["files"]:
        problems.append("export is empty")
    return (OK if not problems else FAIL), (f"head={info['head'][:9]} files={info['files']} bytes={info['bytes']} "
                                            f"pathspecs={len(info['specs'])} skipped={info['skipped']} "
                                            f"problems={len(problems)} {problems[:2]}")


def leg_fresh_export():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    name = f"zz-untracked-export-control-{os.getpid()}.md"
    planted_rel = f"vault/specs/{name}"
    plant = _ROOT / planted_rel
    try:
        plant.write_text("an untracked file that must never reach the export\n", encoding="utf-8")
        on_disk = plant.is_file()
        fresh = _fresh_work("fresh-export-ctl-") / "export"
        ctl_info = export_head(fresh)
        verdict, ev = check_export(fresh, ctl_info, planted_rel)
    finally:
        if plant.exists():
            plant.unlink()
    dirty = [ln for ln in _git_run(["status", "--porcelain"]).stdout.decode().splitlines() if ln.strip()]
    return with_controls((verdict, ev + f"; worktree_dirty_lines={len(dirty)}"),
                         {"untracked_plant_was_on_disk": on_disk,
                          "plant_removed": not plant.exists(),
                          "leaked_plant_flagged": check_export(
                              mutant_root(fresh, {planted_rel: "leak"}), ctl_info, planted_rel)[0] == FAIL})


# -- selection and abstention -----------------------------------------------------------------------------

def fixture_constants(source_text: str):
    """The module-level tuples EN_POS, ES_POS and NEG read from the Phase 1 test's own source with ast, so
    the prompts are the ones already proven to select or abstain, never retyped here."""
    import ast
    want = {"EN_POS", "ES_POS", "NEG"}
    got = {}
    for node in ast.parse(source_text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in want:
            got[node.targets[0].id] = tuple(ast.literal_eval(node.value))
    missing = sorted(want - set(got))
    if missing:
        raise ValueError(f"fixture constants not found: {missing}")
    for lit in CHANGED_POS + CHANGED_NEG:
        if f'"{lit}"' not in source_text:
            raise ValueError(f"changed-file fixture literal not in the source text: {lit}")
    return got


def prompt_flags(prompts) -> list:
    low = [p.lower() for p in prompts]
    return sorted({w for p in low for w in FRESH_FORBIDDEN if w in p})


def brief_prompt(brief_text):
    """The prompt text between the PROMPT_BEGIN and PROMPT_END marker lines, lines joined by one newline."""
    if brief_text is None:
        return None
    lines = brief_text.splitlines()
    try:
        a = lines.index("PROMPT_BEGIN")
        b = lines.index("PROMPT_END")
    except ValueError:
        return None
    return "\n".join(lines[a + 1:b]) if a < b else None


def select_cases(consts: dict, extra_prompt):
    cases = []
    for i, p in enumerate(consts["EN_POS"]):
        cases.append({"id": f"en{i}", "prompt": p, "files": [], "want": True})
    for i, p in enumerate(consts["ES_POS"]):
        cases.append({"id": f"es{i}", "prompt": p, "files": [], "want": True})
    cases.append({"id": "files-pos", "prompt": CHANGED_POS[0], "files": [CHANGED_POS[1]], "want": True})
    if extra_prompt:
        cases.append({"id": "brief", "prompt": extra_prompt, "files": [], "want": True})
    for i, p in enumerate(consts["NEG"]):
        cases.append({"id": f"neg{i}", "prompt": p, "files": [], "want": False})
    cases.append({"id": "files-neg", "prompt": CHANGED_NEG[0], "files": [CHANGED_NEG[1]], "want": False})
    return cases


def check_select(cases, data):
    sel = {r["id"]: r["found"] and r["verdict"] != "NOT_APPLICABLE" and not r["blocked"]
           for r in data["results"]}
    pos_missed = [c["id"] for c in cases if c["want"] and not sel.get(c["id"], False)]
    neg_selected = [c["id"] for c in cases if not c["want"] and sel.get(c["id"], False)]
    good = not pos_missed and not neg_selected and len(sel) == len(cases)
    return (OK if good else FAIL), (f"cases={len(cases)} positives={sum(c['want'] for c in cases)} "
                                    f"negatives={sum(not c['want'] for c in cases)} "
                                    f"positives_not_selected={pos_missed} negatives_selected={neg_selected}")


def fresh_select(root: Path):
    src = read_rel(root, HF_TEST_REL)
    if src is None:
        return UNKNOWN, f"{HF_TEST_REL} absent from the export (reason NO_FIXTURE_SOURCE)"
    consts = fixture_constants(src)
    pd = phase5_dir(root)
    extra = brief_prompt(read_rel(pd, BRIEF_NAME)) if pd is not None else None
    cases = select_cases(consts, extra)
    flags = prompt_flags([c["prompt"] for c in cases])
    data, problems = run_fresh(root, "select", {"cap": HF_ID, "cases": [
        {k: c[k] for k in ("id", "prompt", "files")} for c in cases]})
    if data is None or problems:
        return FAIL, f"child problems: {problems}"
    verdict, ev = check_select(cases, data)
    if flags:
        verdict, ev = FAIL, ev + f" prompts_with_forbidden_words={flags}"
    return verdict, ev + f" child_home_files=0 module_under_export=yes"


def leg_fresh_select():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    try:
        verdict, ev = fresh_select(root)
    except ValueError as exc:
        return FAIL, f"fixtures unreadable: {exc}"
    clean = prompt_flags(["Add an onboarding screen so new customers reach their first result"]) == []
    planted = prompt_flags(["Build the human-first value realization thing"]) != []
    return with_controls((verdict, ev), {"hygiene_flags_planted_prompt": planted, "hygiene_clean_passes": clean})


# -- recall -----------------------------------------------------------------------------------------------

def recall_queries(rows):
    """(added ids, queries, expectation per query): the two recorded paraphrases of each ADDED row and the
    first Phase 4 paraphrase, then the fixed unrelated and near-miss queries that must return none of them."""
    qs, want = [], []
    for r in added_rows(rows):
        for key in ("p1", "p2"):
            qs.append(r[key])
            want.append(r["id"])
    qs.append(fly.PARAPHRASES[0])
    want.append(fly.ENTRY_ID)
    for q in DIST_UNRELATED + (DIST_NEAR_MISS,):
        qs.append(q)
        want.append(None)
    return qs, want


def check_recall(rows, data):
    qs, want = recall_queries(rows)
    ids = [r["id"] for r in added_rows(rows)] + [fly.ENTRY_ID]
    res = data["results"]
    if len(res) != len(qs):
        return FAIL, f"child answered {len(res)} of {len(qs)} queries"
    missed, leaks, hit = [], [], 0
    for w, r in zip(want, res):
        if w is None:
            leaks += [i for i in ids if r["title"] and fly.title_is_entry(r["title"], i)]
        else:
            ok = bool(r["title"]) and fly.title_is_entry(r["title"], w)
            hit += ok
            if not ok:
                missed.append(w)
    pos = sum(w is not None for w in want)
    good = not missed and not leaks
    return (OK if good else FAIL), (f"{hit} of {pos} fresh paraphrases reach their entry by token-exact title "
                                    f"(entries_missed={sorted(set(missed))}); {len(qs) - pos} non-matching queries "
                                    f"returned {len(leaks)} added ids {leaks[:2]}; "
                                    f"index files={data['stats']['files']} chunks={data['stats']['chunks']}")


def fresh_recall(root: Path):
    text = read_glob(DISTILLATION_GLOB, root)
    if text is None:
        return UNKNOWN, "distillation table absent from the export (reason NO_DISTILLATION_FILE)"
    rows = parse_distillation(text)
    qs, _w = recall_queries(rows)
    data, problems = run_fresh(root, "recall", {"queries": qs, "ledger": fly.LEDGER_REL})
    if data is None or problems:
        return FAIL, f"child problems: {problems}"
    return check_recall(rows, data)


def leg_fresh_recall():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    verdict, ev = fresh_recall(root)
    ctl = {"planted_title_is_flagged": fly.title_is_entry("T-X-001 -- planted", "T-X-001"),
           "suffixed_id_refused": not fly.title_is_entry("T-X-001-RENAMED -- planted", "T-X-001")}
    return with_controls((verdict, ev + "; child_home_files=0 module_under_export=yes"), ctl)


# -- backlog ----------------------------------------------------------------------------------------------

def leg_fresh_backlog():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    text = read_rel(root, EPIC_REL)
    if text is None:
        return UNKNOWN, "epic file absent from the export (reason NO_EPIC)"
    rows = parse_hf_table(text)
    p = parse_disp(text)
    if p is None:
        return FAIL, "export epic has no dispositions section"
    disp = {r["id"]: r["disposition"] for r in p["rows"]}
    variants = {"nothing_done": to_backlog_items(rows, set()), "dispositions": disposition_items(rows, disp)}
    local = {k: (what_now(v).recommended.id if what_now(v).recommended else None) for k, v in variants.items()}
    payload = {"variants": {k: [dataclasses.asdict(i) for i in v] for k, v in variants.items()}}
    data, problems = run_fresh(root, "backlog", payload)
    if data is None or problems:
        return FAIL, f"child problems: {problems}"
    same = data["results"] == local
    differ = {"nothing_done": local["dispositions"], "dispositions": local["nothing_done"]} != local
    return with_controls((OK if same else FAIL, f"child recommendation {data['results']} equals in-process {local}"),
                         {"mismatch_is_detectable": differ and not (data["results"] == {"nothing_done": None,
                                                                                         "dispositions": None})})


# -- pointer chain ----------------------------------------------------------------------------------------

_SPEC_PTR_RE = re.compile(r"\(spec:\s*([^\s)]+)\)")
_TICK_RE = re.compile(r"`([^`\n]+)`")


def path_tokens(text: str) -> list:
    """Backticked repository paths: they contain a slash, no space, no equals sign, no wildcard, and are not absolute."""
    out = []
    for t in _TICK_RE.findall(text):
        if "/" in t and " " not in t and "=" not in t and "*" not in t and not t.startswith("/") and t not in out:
            out.append(t)
    return out


def check_chain(root: Path, final: bool = False):
    problems, hops = [], 0
    phases = read_rel(root, PHASES_REL)
    if phases is None:
        return FAIL, f"packet {PHASES_REL} absent from the export"
    m = _SPEC_PTR_RE.search(phases)
    spec_rel = m.group(1) if m else None
    if spec_rel != SPEC_REL:
        problems.append(f"packet does not name the spec (found {spec_rel!r})")
    spec = read_rel(root, spec_rel) if spec_rel else None
    if spec is None:
        problems.append("spec named by the packet does not resolve")
        return FAIL, f"hops=1 problems={len(problems)} {problems[:3]}"
    hops += 1
    if HANDOFF_REL not in spec:
        problems.append("spec has no pointer to the handoff")
    handoff = read_rel(root, HANDOFF_REL)
    if handoff is None:
        problems.append(f"hop spec to handoff does not resolve: {HANDOFF_REL}")
        return FAIL, f"hops={hops} problems={len(problems)} {problems[:3]}"
    hops += 1
    ph4 = sorted(Path(root).glob(".planning/phases/04-*/04-EVIDENCE.md"))
    ph4_rel = os.path.relpath(ph4[0], root) if ph4 else None
    musts = [EPIC_REL] + ([ph4_rel] if ph4_rel else []) + list(GATE_FILES)
    if not ph4_rel:
        problems.append("Phase 4 evidence file absent from the export")
    ev5 = sorted(Path(root).glob(f".planning/phases/05-*/{EVIDENCE5_NAME}"))
    if final and not ev5:
        problems.append(f"{EVIDENCE5_NAME} absent in final mode")
    if ev5:
        musts.append(os.path.relpath(ev5[0], root))
    unlisted = [r for r in musts if r not in handoff]
    if unlisted:
        problems.append(f"handoff does not name {unlisted}")
    tokens = path_tokens(handoff)
    unresolved = [t for t in tokens if not Path(root, t).exists()]
    if unresolved:
        problems.append(f"handoff pointers that do not resolve: {unresolved}")
    hops += len(tokens)
    return (OK if not problems else FAIL), (f"hops={hops} handoff_pointers={len(tokens)} resolved={len(tokens) - len(unresolved)} "
                                            f"required_named={len(musts) - len(unlisted)}/{len(musts)} final={final} "
                                            f"problems={len(problems)} {problems[:3]}")


def leg_fresh_chain():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    return check_chain(root, FINAL)


# -- handoff ----------------------------------------------------------------------------------------------

def check_handoff(text, lesson_ids, brief=None):
    if text is None:
        return FAIL, f"handoff {HANDOFF_REL} absent (reason NO_HANDOFF)"
    low = text.lower()
    missing = [n for n in HANDOFF_NAMES if n not in text]
    tags = [t for t in OWNER_TAGS if not re.search(rf"^\|\s*{re.escape(t)}\s*\|", text, re.M)]
    pilot = any("HF-20" in ln and "BLOCKED" in ln for ln in text.splitlines())
    phrases = [p for p in fly.CLAIM_SCOPE_PHRASES if p in low]
    lessons = [i for i in lesson_ids if i not in text]
    scan = {"handoff": text}
    if brief is not None:
        scan["brief"] = brief
    paths = fly.gate_paths(scan)[0] == OK
    good = (not missing and not tags and pilot and CLAIM_SENTENCE in text and ATTEST_SENTENCE in text
            and not phrases and not lessons and paths)
    return (OK if good else FAIL), (f"missing={missing} owner_tags_missing={tags} pilot_blocked={pilot} "
                                    f"claim_sentence={CLAIM_SENTENCE in text} attestation_limit={ATTEST_SENTENCE in text} "
                                    f"claim_phrases={phrases} lessons_missing={lessons} downstream_paths_clean={paths}")


def handoff_inputs(root: Path):
    rows_text = read_glob(DISTILLATION_GLOB, root)
    rows = parse_distillation(rows_text) if rows_text else []
    pd = phase5_dir(root)
    brief = read_rel(pd, BRIEF_NAME) if pd is not None else None
    return read_rel(root, HANDOFF_REL), [r["id"] for r in added_rows(rows)] + [fly.ENTRY_ID], brief


def leg_handoff():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    text, ids, brief = handoff_inputs(root)
    ctl = {"claim_scope_scan_flags_planted": fly.control_claim_scope()[0] == OK,
           "path_scan_flags_planted": fly.control_paths()[0] == OK,
           "absent_handoff_fails": check_handoff(None, ids)[0] == FAIL,
           "empty_handoff_fails": check_handoff("", ids)[0] == FAIL}
    return with_controls(check_handoff(text, ids, brief), ctl)


# -- independent agent record -----------------------------------------------------------------------------

RECORD_FIELDS = ("RUN_BY", "SESSION", "STARTED", "PROMPT_SHA256", "FOUND_HANDOFF", "FOUND_CAPABILITY",
                 "FOUND_LESSON_IDS", "RESULT")
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_STARTED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def brief_sha(brief_text):
    import hashlib
    prompt = brief_prompt(brief_text)
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest() if prompt is not None else None


def parse_record(text: str):
    """(fields, problems): each field on one line at the start of a line, exactly once."""
    fields, problems = {}, []
    for name in RECORD_FIELDS:
        found = re.findall(rf"^{name}:[ \t]*(.*?)[ \t]*$", text, re.M)
        if len(found) != 1:
            problems.append(f"{name} appears {len(found)} times")
        else:
            fields[name] = found[0]
    return fields, problems


def check_indep(brief_text, record_text, ledger_ids):
    """UNKNOWN when no record exists, FAIL for a malformed, contradicting or failed record, OK for a complete
    consistent PASS whose prompt hash equals the brief's. It checks structure and hash, never identity."""
    declared = re.findall(r"^PROMPT_SHA256:[ \t]*([0-9a-f]{64})[ \t]*$", brief_text or "", re.M)
    actual = brief_sha(brief_text)
    if len(declared) != 1 or actual is None or declared[0] != actual:
        return FAIL, f"brief is not self-consistent (declared={len(declared)} hash_matches_prompt={declared[:1] == [actual]})"
    if record_text is None:
        return UNKNOWN, "no independent run recorded (reason NO_RESULT_RECORD): the leg never turns a missing run into a pass"
    f, problems = parse_record(record_text)
    if not problems:
        if f["RUN_BY"] != "independent-agent":
            problems.append("RUN_BY is not independent-agent")
        if not f["SESSION"]:
            problems.append("SESSION is empty")
        if not _STARTED_RE.match(f["STARTED"]):
            problems.append("STARTED is not a UTC timestamp")
        if not _SHA_RE.match(f["PROMPT_SHA256"]):
            problems.append("PROMPT_SHA256 is not 64 hex characters")
        elif f["PROMPT_SHA256"] != declared[0]:
            problems.append("prompt hash differs from the brief")
        for k in ("FOUND_HANDOFF", "FOUND_CAPABILITY"):
            if f[k] not in ("yes", "no"):
                problems.append(f"{k} is not yes or no")
        if f["RESULT"] not in ("PASS", "FAIL"):
            problems.append("RESULT is not PASS or FAIL")
        ids = [] if f["FOUND_LESSON_IDS"].lower() == "none" else [i.strip() for i in f["FOUND_LESSON_IDS"].split(",") if i.strip()]
        absent = [i for i in ids if i not in ledger_ids]
        if absent or (not ids and f["FOUND_LESSON_IDS"].lower() != "none"):
            problems.append(f"lesson ids not in the ledger: {absent}")
        if not problems:
            all_yes = f["FOUND_HANDOFF"] == "yes" and f["FOUND_CAPABILITY"] == "yes" and bool(ids)
            if f["RESULT"] == "PASS" and not all_yes:
                problems.append("RESULT PASS contradicts a no or empty found field")
            elif f["RESULT"] == "FAIL" and all_yes:
                problems.append("RESULT FAIL contradicts all found fields being yes")
            elif f["RESULT"] == "FAIL":
                return FAIL, "independent run recorded as FAIL"
    if problems:
        return FAIL, f"record malformed or contradicting: {problems[:3]}"
    return OK, "complete record, prompt hash equals the brief, lesson ids resolve in the ledger, RESULT PASS"


def synthetic_record(brief_text, **over):
    f = {"RUN_BY": "independent-agent", "SESSION": "synthetic-in-memory", "STARTED": "2026-01-01T00:00:00Z",
         "PROMPT_SHA256": brief_sha(brief_text), "FOUND_HANDOFF": "yes", "FOUND_CAPABILITY": "yes",
         "FOUND_LESSON_IDS": fly.ENTRY_ID, "RESULT": "PASS"}
    f.update(over)
    return "\n".join(f"{k}: {v}" for k, v in f.items()) + "\n"


def indep_inputs(root: Path):
    pd = phase5_dir(root)
    brief = read_rel(pd, BRIEF_NAME) if pd is not None else None
    record = read_rel(pd, RESULT_NAME) if pd is not None else None
    ledger = read_rel(root, fly.LEDGER_REL) or ""
    return brief, record, set(heading_ids(ledger))


def leg_fresh_indep():
    root, info = real_export()
    if root is None:
        return UNKNOWN, info
    brief, record, ids = indep_inputs(root)
    if brief is None:
        return FAIL, "brief absent from the export"
    ok_branch = check_indep(brief, synthetic_record(brief), ids)[0] == OK
    wrong_hash = check_indep(brief, synthetic_record(brief, PROMPT_SHA256="0" * 64), ids)[0] == FAIL
    self_pass = check_indep(brief, synthetic_record(brief, RESULT="PASS", FOUND_HANDOFF="no"), ids)[0] == FAIL
    absent = check_indep(brief, None, ids)[0] == UNKNOWN
    return with_controls(check_indep(brief, record, ids),
                         {"ok_branch_reachable_in_memory": ok_branch, "wrong_hash_is_fail": wrong_hash,
                          "contradicting_record_is_fail": self_pass, "absent_record_is_unknown": absent})


def legs_fresh():
    return [("V-DIST-HANDOFF", leg_handoff),
            ("V-DIST-FRESH-EXPORT", leg_fresh_export),
            ("V-DIST-FRESH-SELECT", leg_fresh_select),
            ("V-DIST-FRESH-RECALL", leg_fresh_recall),
            ("V-DIST-FRESH-BACKLOG", leg_fresh_backlog),
            ("V-DIST-FRESH-CHAIN", leg_fresh_chain),
            ("V-DIST-FRESH-INDEP", leg_fresh_indep)]


# ---- fresh-agent mutants (plan 05-04): each plant is a per-mutant tree of hard links ------------------------

def mutant_legs_fresh():
    root, info = real_export()
    if root is None:
        return [("V-DIST-MUTANT-F1-F8", lambda: (UNKNOWN, info))]
    spec = read_rel(root, SPEC_REL)
    handoff = read_rel(root, HANDOFF_REL)
    contract = read_rel(root, CONTRACT_REL)
    ledger = read_rel(root, fly.LEDGER_REL)
    pd = phase5_dir(root)
    if None in (spec, handoff, contract, ledger) or pd is None:
        return [("V-DIST-MUTANT-F1-F8", lambda: (UNKNOWN, "committed inputs absent from the export (reason NO_INPUT)"))]
    pd_rel = os.path.relpath(pd, root)
    brief = read_rel(pd, BRIEF_NAME)
    rows = parse_distillation(read_glob(DISTILLATION_GLOB, root))
    target = added_rows(rows)[0]["id"]
    planted_rel = "vault/specs/zz-untracked-export-control.md"

    def drop_surface_gate():
        d = json.loads(contract)
        if "surface_gate" not in d:
            raise ValueError("contract has no surface_gate field")
        d.pop("surface_gate")
        return json.dumps(d, indent=1) + "\n"

    def cut_ledger():
        text, _n = fly.cut_entry_block(ledger, target)
        if text == ledger:
            raise ValueError("ledger copy unchanged")
        return text

    specs = [
        ("F1", "the handoff pointer removed from the spec copy", "V-DIST-FRESH-CHAIN", "spec has no pointer to the handoff",
         lambda: check_chain(mutant_root(root, {SPEC_REL: plant_replace(spec, f"`{HANDOFF_REL}`", "`vault/specs/gone.md`")}),
                             FINAL)),
        ("F2", "the handoff file removed", "V-DIST-FRESH-CHAIN", "hop spec to handoff does not resolve",
         lambda: check_chain(mutant_root(root, {HANDOFF_REL: None}), FINAL)),
        ("F3", "the surface_gate field removed from the contract copy", "V-DIST-FRESH-SELECT", "positives_not_selected=['",
         lambda: fresh_select(mutant_root(root, {CONTRACT_REL: drop_surface_gate()}))),
        ("F4", "one ADDED entry block cut from the ledger copy", "V-DIST-FRESH-RECALL", f"entries_missed=['{target}']",
         lambda: fresh_recall(mutant_root(root, {fly.LEDGER_REL: cut_ledger()}))),
        ("F5", "a claim-scope phrase planted in the handoff copy", "V-DIST-HANDOFF", "claim_phrases=['",
         lambda: check_handoff(plant_replace(handoff, "## Scope and claim\n",
                                             "## Scope and claim\n\nThis lesson reaches every fresh session by itself.\n"),
                               [r["id"] for r in added_rows(rows)] + [fly.ENTRY_ID], brief)),
        ("F6", "one deferred name dropped from the handoff copy", "V-DIST-HANDOFF", "missing=['OX-HF-13']",
         lambda: check_handoff(plant_replace(handoff, "OX-HF-13, ", ""),
                               [r["id"] for r in added_rows(rows)] + [fly.ENTRY_ID], brief)),
        ("F7", "a result record whose prompt hash differs from the brief", "V-DIST-FRESH-INDEP", "prompt hash differs from the brief",
         lambda: (lambda r: check_indep(*indep_inputs(r)[:2], indep_inputs(r)[2]))(
             mutant_root(root, {f"{pd_rel}/{RESULT_NAME}": synthetic_record(brief, PROMPT_SHA256="a" * 64)}))),
        ("F8", "an untracked file leaked into the export", "V-DIST-FRESH-EXPORT", "untracked file present in the export",
         lambda: check_export(mutant_root(root, {planted_rel: "leaked\n"}), info, planted_rel)),
    ]
    return [(f"V-DIST-MUTANT-{mid}", (lambda m=mid, d=desc, g=gate, r=reason, f=fn: hf_mutant(m, d, g, r, f)))
            for mid, desc, gate, reason, fn in specs]


def legs_fresh_proof():
    return mutant_legs_fresh()


# ---- plan 05-05: final-mode evidence legs and the diff fence -------------------------------------------------
# The evidence file is read as machine lines. In normal mode an absent file reads as an explicit NOT-YET
# (OK, never UNKNOWN); with HFPE_DIST_FINAL=1 an absent file is FAIL. A present file is always checked, in
# either mode. The facts the file states are compared with what this run derives (the epic table, the
# candidate table, the verdicts of the fresh legs of this very run), never with constants typed twice.

EVIDENCE_GLOB = ".planning/phases/05-*/05-EVIDENCE.md"
SUMMARY1_GLOB = ".planning/phases/05-*/05-01-SUMMARY.md"
COMMENTS_GLOB = ".planning/phases/05-*/05-ISSUE-COMMENTS.md"
REGRESSION_GATES = ("test_ceps_full_cycle", "test_ceps_closed_loop", "test_human_first_value",
                    "test_tower_hf_candidate", "test_orcax_reference_slice", "test_hfpe_flywheel")
OWNER5_TAGS = ("recall", "hr-seal", "issue-26", "issue-15", "hook-register")
OWNER5_KIND = {"recall": "OWNER-CMD", "hr-seal": "OWNER-CMD", "issue-26": "OWNER-CMD", "issue-15": "OWNER-CMD",
               "hook-register": "OWNER-ACTION"}
NOT_DONE_KEYS = ("push", "merge", "issue-post", "issue-close", "bus", "recall", "fd07", "hr-seal", "issue-26",
                 "issue-15", "hook-register", "device-run", "producer", "fresh-agent", "pilot", "claude-home-edit")
UNKNOWN_CARRIED = {"OX-HF-04": "NEEDS_REAL_DEVICE", "OX-HF-08": "NEEDS_REAL_DEVICE",
                   "OX-HF-10-real-leg": "NO_LIVE_PRODUCER"}
FRESH_SCRIPTED = ("V-DIST-HANDOFF", "V-DIST-FRESH-EXPORT", "V-DIST-FRESH-SELECT", "V-DIST-FRESH-RECALL",
                  "V-DIST-FRESH-BACKLOG", "V-DIST-FRESH-CHAIN")
PHASE5_PREFIX = ".planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/"
FENCE_FILES = ("tools/test_hfpe_distillation.py", "vault/knowledge_base/ukdl-universal.md", EPIC_REL,
               "vault/specs/hfpe-handoff.md", "vault/specs/human-first-value-realization.md")
FENCE_BOOKKEEPING = (".planning/STATE.md", ".planning/ROADMAP.md")
_BASE_RE = re.compile(r"^PHASE5_BASE ([0-9a-f]{40})[ \t]*$", re.M)
_EXEC_SUBJECT_RE = re.compile(r"^[a-z]+\(05-\d{2}\)[:!]")
_ORCH_SUBJECT_RE = re.compile(r"^docs\(05\): ")

_EV_RX = (
    ("deferred", re.compile(r"^CARRIED-DEFERRED (\S+) reason=(\S+)[ \t]*$")),
    ("unknown", re.compile(r"^CARRIED-UNKNOWN (\S+) reason=(\S+)(?: .*)?$")),
    ("verdict", re.compile(r"^CARRIED-VERDICT (\S+)[ \t]*$")),
    ("pilot", re.compile(r"^PILOT P5 HF-20 (\S+) reason=(.+)$")),
    ("regression", re.compile(r"^REGRESSION (\S+) baseline_exit=(\d+) final_exit=(\d+) counter_same=(yes|no)[ \t]*$")),
    ("liveness", re.compile(r"^LIVENESS new_lines=(\d+)[ \t]*$")),
    ("owner", re.compile(r"^(OWNER-CMD|OWNER-ACTION) ([a-z0-9-]+) (.*?)[ \t]+# writes: (.*?); expects: (.+)$")),
    ("not_done", re.compile(r"^NOT-DONE key=(\S+) (.+)$")),
    ("dist", re.compile(r"^DISTILLATION added=(\d+) HR=(\d+) PR=(\d+) T=(\d+) not_promoted=(\d+)[ \t]*$")),
    ("disp", re.compile(r"^DISPOSITIONS ACCEPTED=(\d+) PARTIAL=(\d+) OPEN=(\d+) BLOCKED=(\d+) "
                        r"NOT_APPLICABLE=(\d+) UNKNOWN=(\d+)[ \t]*$")),
    ("recommend", re.compile(r"^RECOMMEND (\S+)[ \t]*$")),
    ("fscript", re.compile(r"^FRESH-SCRIPTED (OK|FAIL|UNKNOWN) legs=(\d+)[ \t]*$")),
    ("findep", re.compile(r"^FRESH-INDEP (\S+) reason=(.+)$")),
)


def parse_evidence(text: str) -> dict:
    """Machine lines of the evidence file as lists of group tuples, duplicates kept. A line that begins with
    OWNER- but does not follow the owner grammar is counted in owner_bad (never silently dropped)."""
    out = {k: [] for k, _ in _EV_RX}
    out["owner_bad"] = 0
    for ln in text.splitlines():
        for key, rx in _EV_RX:
            m = rx.match(ln)
            if m:
                out[key].append(m.groups())
                break
        else:
            if ln.startswith("OWNER-"):
                out["owner_bad"] += 1
    return out


def _verdict(problems: list, summary: str):
    return (OK if not problems else FAIL), f"{summary} problems={len(problems)} {problems[:3]}"


def check_ev_carried(p: dict, ctx=None, text=""):
    problems = []
    names = [n for n, _r in p["deferred"]]
    missing = [n for n in DEFERRED_ELEVEN if n not in names]
    extra = sorted({n for n in names if n not in DEFERRED_ELEVEN})
    dup = sorted({n for n in names if names.count(n) > 1})
    if missing:
        problems.append(f"deferred_missing={missing}")
    if extra:
        problems.append(f"deferred_extra={extra}")
    if dup:
        problems.append(f"deferred_duplicated={dup}")
    bad = [n for n, r in p["deferred"] if n in DEFERRED_REASONS and DEFERRED_REASONS[n] != r]
    if bad:
        problems.append(f"deferred_reason_differs={bad}")
    unk = dict(p["unknown"])
    if len(unk) != len(p["unknown"]) or unk != UNKNOWN_CARRIED:
        problems.append(f"unknown_rows_differ={sorted(unk.items())}")
    if p["verdict"] != [(CARRIED_VERDICT,)]:
        problems.append(f"carried_verdict_differs={p['verdict']}")
    if len(p["pilot"]) != 1 or p["pilot"][0][0] != "BLOCKED" or not p["pilot"][0][1].strip():
        problems.append(f"pilot_not_blocked={p['pilot']}")
    return _verdict(problems, f"deferred={len(names)} unknown={len(p['unknown'])} verdict={CARRIED_VERDICT} pilot=BLOCKED")


def check_ev_regression(p: dict, ctx=None, text=""):
    problems = []
    names = [r[0] for r in p["regression"]]
    if sorted(names) != sorted(REGRESSION_GATES):
        problems.append(f"regression_names_differ={sorted(names)}")
    no = [r[0] for r in p["regression"] if r[3] != "yes"]
    if no:
        problems.append(f"counter_same_no={no}")
    exits = [r[0] for r in p["regression"] if r[1] != r[2]]
    if exits:
        problems.append(f"exit_differs={exits}")
    if len(p["liveness"]) != 1 or p["liveness"][0][0] != "0":
        problems.append(f"liveness_new_lines={p['liveness']}")
    return _verdict(problems, f"regression_lines={len(p['regression'])} liveness_lines={len(p['liveness'])}")


def _issue_cmds(comments_text):
    out = {}
    for ln in (comments_text or "").splitlines():
        m = _OWNER_CMD_RE.match(ln)
        if m:
            out[m.group("n")] = m.group("cmd").strip()
    return out


def check_ev_owner(p: dict, ctx=None, text=""):
    problems = []
    if p["owner_bad"]:
        problems.append(f"owner_off_grammar={p['owner_bad']}")
    by = {}
    for kind, tag, cmd, w, e in p["owner"]:
        by.setdefault(tag, []).append((kind, cmd, w, e))
    missing = [t for t in OWNER5_TAGS if t not in by]
    if missing:
        problems.append(f"owner_missing={missing}")
    extra = sorted(t for t in by if t not in OWNER5_TAGS)
    if extra:
        problems.append(f"owner_unexpected_tags={extra}")
    dup = [t for t, v in by.items() if len(v) > 1]
    if dup:
        problems.append(f"owner_duplicated={dup}")
    comments = _issue_cmds(ctx["comments"]) if ctx else {}
    for tag, items in by.items():
        for kind, cmd, w, e in items:
            if tag in OWNER5_KIND and kind != OWNER5_KIND[tag]:
                problems.append(f"owner_kind_wrong={tag}")
            if len(w.strip()) < 8 or len(e.strip()) < 8:
                problems.append(f"owner_note_short={tag}")
            if _CLOSE_CMD_RE.search(cmd):
                problems.append(f"close_command={tag}")
            is_issue = tag in ("issue-26", "issue-15")
            if not is_issue and re.search(r"(?:^|[\s;&|(])gh\s", cmd):
                problems.append(f"gh_in_non_issue_command={tag}")
            if is_issue:
                n = tag.split("-")[1]
                cm = re.search(r"gh issue comment (\d+)\b", cmd)
                if not cm or cm.group(1) != n:
                    problems.append(f"issue_command_shape={tag}")
                if ctx and comments.get(n) != cmd.strip():
                    problems.append(f"issue_cmd_differs_from_comments={tag}")
            if tag == "recall":
                if "modules/gsd_x/recall.py --refresh" not in cmd:
                    problems.append("recall_without_refresh")
                if ctx:
                    absent = [r["id"] for r in added_rows(ctx["rows"]) if shlex.quote(r["p1"]) not in cmd]
                    if absent:
                        problems.append(f"recall_queries_missing={absent}")
            if tag == "hr-seal" and not ("tools/bug_to_hardrule.py" in cmd and "--propose" in cmd):
                problems.append("hr_seal_command_shape")
    return _verdict(problems, f"owner_lines={len(p['owner'])} tags={sorted(by)}")


def check_ev_facts(p: dict, ctx, text=""):
    problems = []
    f = ctx["facts"]
    if len(p["dist"]) != 1 or tuple(int(x) for x in p["dist"][0]) != f["dist"]:
        problems.append(f"distillation_differs={p['dist']} want={f['dist']}")
    if len(p["disp"]) != 1 or tuple(int(x) for x in p["disp"][0]) != f["disp"]:
        problems.append(f"dispositions_differ={p['disp']} want={f['disp']}")
    if p["recommend"] != [(f["rec"],)]:
        problems.append(f"recommend_differs={p['recommend']} want={f['rec']}")
    res = ctx["results"]
    scripted_ok = all(res.get(g) == OK for g in FRESH_SCRIPTED)
    if p["fscript"] != [("OK", str(len(FRESH_SCRIPTED)))] or not scripted_ok:
        problems.append(f"fresh_scripted_differs={p['fscript']} legs_ok_in_this_run={scripted_ok}")
    if len(p["findep"]) != 1 or p["findep"][0][0] != UNKNOWN or res.get("V-DIST-FRESH-INDEP") != UNKNOWN:
        problems.append(f"fresh_indep_differs={p['findep']} verdict_in_this_run={res.get('V-DIST-FRESH-INDEP')}")
    keys = [k for k, _t in p["not_done"]]
    gone = [k for k in NOT_DONE_KEYS if k not in keys]
    if gone:
        problems.append(f"not_done_missing={gone}")
    if fly.gate_paths({"evidence": text})[0] != OK:
        problems.append("downstream_path_pattern_in_evidence")
    if fly.gate_claim_scope({"evidence": text})[0] != OK:
        problems.append("claim_scope_phrase_in_evidence")
    return _verdict(problems, f"facts_checked=6 not_done_keys={len(keys)}")


def evidence_facts(root: Path = _ROOT):
    """(facts, reason): what this run derives from the epic and the candidate table, never from the evidence."""
    text = read_epic(root)
    p = parse_disp(text) if text is not None else None
    rows, why = load_rows(root)
    if p is None or rows is None:
        return None, f"facts not derivable (epic section present={p is not None}, candidate table: {why})"
    disp = {r["id"]: r["disposition"] for r in p["rows"]}
    rec = what_now(disposition_items(parse_hf_table(text), disp)).recommended
    added = added_rows(rows)
    per = {c: sum(1 for r in added if r["class"] == c) for c in ("HR", "PR", "T")}
    return {"dist": (len(added), per["HR"], per["PR"], per["T"], len(rows) - len(added)),
            "disp": derive_counts(p["rows"]), "rec": rec.id if rec else "NONE"}, None


def main_repo_path() -> str:
    """The main checkout: the parent of the git common directory (the checkout the Owner commands run from)."""
    done = _git_run(["rev-parse", "--path-format=absolute", "--git-common-dir"])
    out = done.stdout.decode("utf-8", errors="replace").strip() if done.returncode == 0 else ""
    return str(Path(out).parent) if out else str(_ROOT)


def build_recall_cmd(rows, repo: str) -> str:
    qs = [shlex.quote(r["p1"]) for r in added_rows(rows)]
    return "; ".join([f"cd {repo}", "python3 -B modules/gsd_x/recall.py --refresh"]
                     + [f"python3 -B modules/gsd_x/recall.py --query {q}" for q in qs])


def build_hr_seal_cmd(repo: str) -> str:
    return (f"cd {repo}; python3 -B tools/bug_to_hardrule.py --propose; "
            "ls -t vault/hard_rules/proposals_*.md | head -1")


EV_NOTES = {
    "recall": ("the recall index database of the checkout it is run from, under the home state tree",
               "the refresh prints a JSON line, then each query lists a ledger hit whose title begins with the id of the entry it describes"),
    "hr-seal": ("one proposals file under vault/hard_rules of the checkout it is run from; the install step the Owner runs afterwards regenerates the inline hard-rule block of the project instructions and the archive",
                "a proposals file path is printed; the Owner reads it, picks the block for the added hard-rule entry if present, then runs the install step with that block id (known only after the propose step)"),
    "hook-register": ("the hooks section of the home settings file (Owner only, under HR-001)",
                      "the prompt hook runs the recall block and the stop hook runs the publish step on the next session"),
}


def synth_evidence(ctx: dict) -> str:
    """A complete, valid evidence text built from the run's own facts: the control that the legs can pass,
    and the base every mutant plants into."""
    f, repo = ctx["facts"], ctx["repo"]
    L = ["# synthetic evidence", ""]
    L += [f"CARRIED-DEFERRED {n} reason={DEFERRED_REASONS[n]}" for n in DEFERRED_ELEVEN]
    L += [f"CARRIED-UNKNOWN {n} reason={r}" for n, r in UNKNOWN_CARRIED.items()]
    L += [f"CARRIED-VERDICT {CARRIED_VERDICT}", "PILOT P5 HF-20 BLOCKED reason=Owner has not named a product"]
    L += [f"DISTILLATION added={f['dist'][0]} HR={f['dist'][1]} PR={f['dist'][2]} T={f['dist'][3]} not_promoted={f['dist'][4]}",
          "DISPOSITIONS " + " ".join(f"{k}={v}" for k, v in zip(DISP_VOCAB, f["disp"])),
          f"RECOMMEND {f['rec']}", f"FRESH-SCRIPTED OK legs={len(FRESH_SCRIPTED)}",
          "FRESH-INDEP UNKNOWN reason=no independent run recorded"]
    L += [f"REGRESSION {g} baseline_exit=0 final_exit=0 counter_same=yes" for g in REGRESSION_GATES]
    L += ["LIVENESS new_lines=0"]
    issue = _issue_cmds(ctx["comments"])
    cmds = {"recall": build_recall_cmd(ctx["rows"], repo), "hr-seal": build_hr_seal_cmd(repo),
            "issue-26": issue.get("26", "gh issue comment 26 --repo <OWNER/REPO> --body-file x.md"),
            "issue-15": issue.get("15", "gh issue comment 15 --repo <OWNER/REPO> --body-file y.md"),
            "hook-register": "register the recall prompt hook and the publish hook in the home settings"}
    for tag in OWNER5_TAGS:
        w, e = EV_NOTES.get(tag, ("one new comment on the named issue", "the comment address is printed"))
        L.append(f"{OWNER5_KIND[tag]} {tag} {cmds[tag]}  # writes: {w}; expects: {e}")
    L += [f"NOT-DONE key={k} not performed by this plan" for k in NOT_DONE_KEYS]
    return "\n".join(L) + "\n"


def ev_context():
    """(ctx, None) or (None, reason). results is the verdict map of this run, so the legs of this section
    must run after the fresh legs."""
    facts, why = evidence_facts()
    if facts is None:
        return None, why
    rows, _w = load_rows()
    comments = read_glob(COMMENTS_GLOB) or ""
    return {"facts": facts, "rows": rows, "comments": comments, "repo": main_repo_path(),
            "results": _VERDICTS}, None


def good_results() -> dict:
    return dict({g: OK for g in FRESH_SCRIPTED}, **{"V-DIST-FRESH-INDEP": UNKNOWN})


def evidence_leg(check):
    ctx, why = ev_context()
    if ctx is None:
        return UNKNOWN, why
    text = read_glob(EVIDENCE_GLOB)
    synth = synth_evidence(ctx)
    sctx = dict(ctx, results=good_results())
    ctl = {"synthetic_valid_is_ok": check(parse_evidence(synth), sctx, synth)[0] == OK,
           "absent_in_final_is_fail": absent_evidence_verdict(True)[0] == FAIL,
           "absent_in_normal_is_not_yet": absent_evidence_verdict(False)[0] == OK}
    if text is None:
        return with_controls(absent_evidence_verdict(FINAL), ctl)
    return with_controls(check(parse_evidence(text), ctx, text), ctl)


def absent_evidence_verdict(final: bool):
    if final:
        return FAIL, f"{EVIDENCE5_NAME} absent in final mode"
    return OK, f"NOT-YET {EVIDENCE5_NAME} absent and final mode is off (HFPE_DIST_FINAL is not 1)"


def leg_ev_carried():
    return evidence_leg(check_ev_carried)


def leg_ev_regression():
    return evidence_leg(check_ev_regression)


def leg_ev_owner():
    return evidence_leg(check_ev_owner)


def leg_ev_facts():
    return evidence_leg(check_ev_facts)


# -- diff fence ---------------------------------------------------------------------------------------------

def parse_fence_log(raw: str) -> list:
    """(sha, subject, [paths]) per commit from git log --name-only with a record separator."""
    out = []
    for rec in raw.split("\x01"):
        lines = [ln for ln in rec.splitlines() if ln.strip()]
        if not lines:
            continue
        sha, _t, subject = lines[0].partition("\t")
        out.append((sha, subject, lines[1:]))
    return out


def fence_commits(base: str):
    """(commits, None) or (None, reason): read-only git calls with a timeout."""
    try:
        anc = _git_run(["merge-base", "--is-ancestor", base, "HEAD"], timeout=60)
        if anc.returncode == 1:
            return None, "NOT_ANCESTOR the recorded phase base is not an ancestor of HEAD"
        if anc.returncode != 0:
            return None, "NO_BASE_OBJECT the recorded phase base object is not readable"
        done = _git_run(["log", "--no-renames", "--format=%x01%H%x09%s", "--name-only", f"{base}..HEAD"], timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"NO_GIT {type(exc).__name__}"
    if done.returncode != 0:
        return None, "NO_LOG git log failed"
    return parse_fence_log(done.stdout.decode("utf-8", errors="replace")), None


def check_fence(commits):
    """FAIL for a path under .claude or a project instructions file, for STATE.md or ROADMAP.md changed by a
    commit that is not an orchestrator bookkeeping commit (subject docs(05): ...), and for any path outside
    the allowed set. UNKNOWN when there is nothing to judge."""
    if not commits:
        return UNKNOWN, "no commits between the phase base and HEAD (reason NO_COMMITS)"
    problems, paths, kinds = [], set(), {"executor": 0, "orchestrator": 0, "other": 0}
    for sha, subject, plist in commits:
        kind = ("executor" if _EXEC_SUBJECT_RE.match(subject) else
                "orchestrator" if _ORCH_SUBJECT_RE.match(subject) else "other")
        kinds[kind] += 1
        for pth in plist:
            paths.add(pth)
            if pth == ".claude" or pth.startswith(".claude/") or pth == "CLAUDE.md" or pth.endswith("/CLAUDE.md"):
                problems.append(f"claude_path={pth}")
            elif pth in FENCE_BOOKKEEPING:
                if kind != "orchestrator":
                    problems.append(f"bookkeeping_in_non_orchestrator_commit={pth}")
            elif pth not in FENCE_FILES and not pth.startswith(PHASE5_PREFIX):
                problems.append(f"outside_fence={pth}")
    return _verdict(problems, f"commits={len(commits)} executor={kinds['executor']} orchestrator={kinds['orchestrator']} "
                              f"other={kinds['other']} paths={len(paths)}")


def phase_base():
    text = read_glob(SUMMARY1_GLOB)
    m = _BASE_RE.search(text) if text else None
    return m.group(1) if m else None


def fence_controls() -> dict:
    ex = ("0" * 40, "test(05-05): planted", ["tools/test_hfpe_distillation.py"])
    orch = ("1" * 40, "docs(05): reconcile", [".planning/STATE.md", ".planning/ROADMAP.md"])
    orch_bad = ("2" * 40, "docs(05): reconcile", ["tools/test_other.py"])
    return {"executor_allowed_path_ok": check_fence([ex])[0] == OK,
            "orchestrator_bookkeeping_ok": check_fence([ex, orch])[0] == OK,
            "orchestrator_other_path_fails": check_fence([orch_bad])[0] == FAIL,
            "empty_is_unknown": check_fence([])[0] == UNKNOWN}


_FENCE = []


def real_fence():
    if not _FENCE:
        base = phase_base()
        _FENCE.append((base, *(fence_commits(base) if base else (None, "NO_BASE no PHASE5_BASE line in the plan 05-01 summary"))))
    return _FENCE[0]


def leg_diff_fence():
    base, commits, why = real_fence()
    if base is None:
        return FAIL, f"{why}"
    if commits is None:
        return (FAIL if why.startswith("NOT_ANCESTOR") else UNKNOWN), why
    return with_controls(check_fence(commits), fence_controls())


def legs_final():
    return [("V-DIST-EVIDENCE-CARRIED", leg_ev_carried),
            ("V-DIST-EVIDENCE-REGRESSION", leg_ev_regression),
            ("V-DIST-EVIDENCE-OWNER", leg_ev_owner),
            ("V-DIST-EVIDENCE-FACTS", leg_ev_facts),
            ("V-DIST-DIFF-FENCE", leg_diff_fence)]


def mutant_legs_final():
    ctx, why = ev_context()
    base, commits, fwhy = real_fence()
    if ctx is None:
        return [("V-DIST-MUTANT-X1-X8", lambda: (UNKNOWN, why))]
    if commits is None:
        return [("V-DIST-MUTANT-X1-X8", lambda: (UNKNOWN, f"fence input unavailable: {fwhy}"))]
    sctx = dict(ctx, results=good_results())
    synth = synth_evidence(ctx)

    def on_synth(check, edit):
        text = edit(synth)
        return check(parse_evidence(text), sctx, text)

    def plant(sha_char, subject, path):
        return commits + [(sha_char * 40, subject, [path])]

    specs = [
        ("X1", "a path under .claude appended to the changed list", "V-DIST-DIFF-FENCE", "claude_path=.claude/settings.json",
         lambda: check_fence(plant("a", "test(05-05): planted", ".claude/settings.json"))),
        ("X2", "STATE.md changed by an executor commit", "V-DIST-DIFF-FENCE",
         "bookkeeping_in_non_orchestrator_commit=.planning/STATE.md",
         lambda: check_fence(plant("b", "docs(05-05): planted", ".planning/STATE.md"))),
        ("X3", "a planted path under tools other than the gate", "V-DIST-DIFF-FENCE", "outside_fence=tools/test_other.py",
         lambda: check_fence(plant("c", "test(05-05): planted", "tools/test_other.py"))),
        ("X4", "one REGRESSION line with counter_same=no", "V-DIST-EVIDENCE-REGRESSION", "counter_same_no=['test_human_first_value']",
         lambda: on_synth(check_ev_regression, lambda t: plant_replace(
             t, "REGRESSION test_human_first_value baseline_exit=0 final_exit=0 counter_same=yes",
             "REGRESSION test_human_first_value baseline_exit=0 final_exit=0 counter_same=no"))),
        ("X5", "one deferred name dropped from the evidence copy", "V-DIST-EVIDENCE-CARRIED", "deferred_missing=['OX-HF-13']",
         lambda: on_synth(check_ev_carried, lambda t: plant_replace(
             t, "CARRIED-DEFERRED OX-HF-13 reason=PRIORITY_P1_P2\n", ""))),
        ("X6", "an owner command copy without an expects note", "V-DIST-EVIDENCE-OWNER", "owner_off_grammar=1",
         lambda: on_synth(check_ev_owner, lambda t: re.sub(r"(OWNER-CMD issue-26 [^\n]*?); expects:[^\n]*", r"\1", t, count=1))),
        ("X7", "one dispositions count changed in the evidence copy", "V-DIST-EVIDENCE-FACTS", "dispositions_differ=",
         lambda: on_synth(check_ev_facts, lambda t: re.sub(r"(DISPOSITIONS ACCEPTED=)(\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 1), t, count=1))),
        ("X8", "the recommended item changed in the evidence copy", "V-DIST-EVIDENCE-FACTS", "recommend_differs=",
         lambda: on_synth(check_ev_facts, lambda t: re.sub(r"^RECOMMEND \S+$", "RECOMMEND HF-99", t, count=1, flags=re.M))),
    ]
    return [(f"V-DIST-MUTANT-{mid}", (lambda m=mid, d=desc, g=gate, r=reason, f=fn: hf_mutant(m, d, g, r, f)))
            for mid, desc, gate, reason, fn in specs]


def main() -> int:
    legs = (legs_tracer() + legs_carry() + legs_distill() + legs_distill_proof() + legs_hf() + legs_hf_proof()
            + legs_fresh() + legs_fresh_proof() + legs_final() + mutant_legs_final())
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
