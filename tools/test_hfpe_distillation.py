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
import sqlite3  # noqa: E402
import subprocess  # noqa: E402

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


def base_ledger_bytes(root: Path = _ROOT):
    """The ledger as of the base revision, by a read-only git show; None when git cannot give it."""
    try:
        done = subprocess.run(["git", "-C", str(root), "show", f"{BASE_LEDGER_REV}:{fly.LEDGER_REL}"],
                              capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 and done.stdout else None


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


def main() -> int:
    legs = legs_tracer() + legs_carry() + legs_distill() + legs_distill_proof()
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
