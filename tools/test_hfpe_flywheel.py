#!/usr/bin/env python3
"""V-FLY-* gates for the HFPE phase 4 flywheel cycle (the constant-measurement placeholder incident).

Scope of the retrievability claim: recall-module level over the repository ledgers. A fresh
paraphrase that does not name the incident makes modules.gsd_x.recall return the distilled
universal-ledger entry as its first ledger hit. This is NOT a claim that the lesson is injected
into every fresh session (D-04).

Hermetic by construction (D-01): HOME and USERPROFILE are replaced by a temporary directory
BEFORE any repository module is imported, the recall index lives in a second temporary directory,
and a pure scan of the temporary home must find nothing a leg did not declare.

Output contract (as tools/test_orcax_reference_slice.py): lines starting with two spaces then OK,
FAIL or UNKNOWN, and a final FLY_PASS=passed/total line. Exit 0 only when every leg is OK,
1 on any FAIL, 2 when nothing failed but a leg could not run (an unrun leg is never green).

Run: python3 -B tools/test_hfpe_flywheel.py
"""
from __future__ import annotations

# ---- tripwire HOME: must stay above every repository import (D-01) ---------------------------
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

_TRIP_HOME = Path(tempfile.mkdtemp(prefix="hfpe-fly-home-")).resolve()
_WORK_DIR = Path(tempfile.mkdtemp(prefix="hfpe-fly-work-")).resolve()
os.environ["HOME"] = str(_TRIP_HOME)
os.environ["USERPROFILE"] = str(_TRIP_HOME)
os.environ.pop("CPP_RECALL_DIR", None)
atexit.register(shutil.rmtree, str(_TRIP_HOME), True)
atexit.register(shutil.rmtree, str(_WORK_DIR), True)

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.gsd_x import recall  # noqa: E402

# tools/ has no package marker; ceps is imported by file location, after HOME is the tripwire,
# so its log (computed from HOME at import) lands under the temporary home.
if str(_ROOT / "tools") not in sys.path:
    sys.path.append(str(_ROOT / "tools"))
import ceps  # noqa: E402

import contextlib  # noqa: E402
import json  # noqa: E402

# Constants shared with the Owner commands of plan 04-04 (defined once, here).
BUS_TOPIC = "measured-field-constant"
BUS_CLAIM = ("A measured field must not be filled with one literal by every emitter: a type-only "
             "schema accepts the constant, so count distinct values per field over real rows and "
             "refuse the bare constant.")
BUS_EVIDENCE = "vault/knowledge_base/ukdl-universal.md"
NOISE_CLAIM = "ok fine"

CEPS_ORIGIN = "hfpe-phase4"
CEPS_SUBSYSTEM = "telemetry-emitter"
PHASE3_PREFIX = ".planning/phases/03-"
CEPS_PATH_NAMES = ("EVENTS_PATH", "DB_PATH", "LESSONS_PATH", "UKDL_PATH", "DRAFTS_DIR",
                   "REJECTIONS_PATH", "PROMOTED_PATH")
# The one file the CEPS module writes under HOME (its log); nothing else may appear there.
HOME_ALLOWED = frozenset({".claude/logs/ceps.log"})
_CEPS_ORIGINALS = {n: getattr(ceps, n) for n in CEPS_PATH_NAMES}

ENTRY_ID = "T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001"
LEDGER_REL = "vault/knowledge_base/ukdl-universal.md"
PARAPHRASES = (
    "why does my analytics column show the same value on every row even though the schema validates",
    "a duration property in our events is always zero, how do we check the instrumentation is real",
    "a dashboard metric looks healthy but the emitter sends a hard-coded number",
    "the elapsed time field in our telemetry is the same literal everywhere and nobody noticed",
)
FORBIDDEN_LITERALS = ("f6", ENTRY_ID.lower(), "constant measurement", "constant-measurement")

OK, FAIL, UNKNOWN = "OK", "FAIL", "UNKNOWN"
_COUNT = {OK: 0, FAIL: 0, UNKNOWN: 0}


def emit(verdict: str, gate: str, evidence: str) -> str:
    _COUNT[verdict] += 1
    print(f"  {verdict} {gate}: {evidence}")
    return verdict


# ---- pure functions: data in, verdict or value out, so later plans can drive them with plants --

def list_files(root: Path) -> list:
    """Every file under root, as paths relative to root (sorted, deterministic)."""
    out = []
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            out.append(str((Path(dirpath) / name).relative_to(root)))
    return sorted(out)


def scan_home(file_list, allowed=frozenset()) -> list:
    """The files found under the temporary home that are not in the allowed set."""
    return [f for f in file_list if f not in allowed]


def contaminated(prompt: str) -> list:
    """The forbidden literals a query contains (case-insensitive); empty means fresh."""
    low = prompt.lower()
    return [lit for lit in FORBIDDEN_LITERALS if lit in low]


def ukdl_hit(hits, ledger_path):
    """The first hit whose resolved path is the ledger path, or None."""
    want = Path(ledger_path).resolve()
    for h in hits:
        try:
            if Path(h["path"]).resolve() == want:
                return h
        except (OSError, KeyError, TypeError):
            continue
    return None


def build_sources(ledger_override=None) -> list:
    """default_sources() with the universal ledger swapped for an override path when one is given."""
    sources = recall.default_sources()
    if ledger_override is None:
        return sources
    ledger = (_ROOT / LEDGER_REL).resolve()
    out = []
    for path, kind, scope in sources:
        if Path(path).resolve() == ledger:
            out.append((Path(ledger_override), kind, scope))
        else:
            out.append((path, kind, scope))
    return out


# ---- legs -------------------------------------------------------------------------------------

def leg_isolation_control():
    """Home really is the tripwire, a plant under it is detected, a clean listing is not."""
    home_ok = (Path.home().resolve() == _TRIP_HOME
               and Path(os.path.expanduser("~")).resolve() == _TRIP_HOME)
    plant = Path.home() / ".claude" / "state" / "fly-control-plant.txt"
    plant.parent.mkdir(parents=True, exist_ok=True)
    plant.write_text("plant", encoding="utf-8")
    try:
        planted = scan_home(list_files(_TRIP_HOME))
    finally:
        plant.unlink()
    clean = scan_home([])
    allowed = scan_home(["a/b.txt"], allowed=frozenset({"a/b.txt"}))
    found = len(planted) == 1 and planted[0].endswith("fly-control-plant.txt")
    good = home_ok and found and clean == [] and allowed == []
    return (OK if good else FAIL,
            f"home_is_tripwire={home_ok} plant_detected={found} clean_flagged={len(clean)} "
            f"allowed_flagged={len(allowed)}")


def leg_query_fresh():
    """No paraphrase carries a forbidden literal; the check itself flags a contaminated query."""
    bad_control = contaminated("a tracked item called F6 about time") and \
        contaminated(f"look up {ENTRY_ID}") and contaminated("the Constant Measurement lesson")
    clean_control = contaminated("a dashboard metric looks healthy") == []
    dirty = [i + 1 for i, p in enumerate(PARAPHRASES) if contaminated(p)]
    if not (bad_control and clean_control):
        return FAIL, f"hygiene check cannot flag a planted contaminated query (bad={bool(bad_control)} clean={clean_control})"
    if dirty:
        return FAIL, f"{len(dirty)} of {len(PARAPHRASES)} paraphrases carry a forbidden literal"
    return OK, f"{len(PARAPHRASES)} paraphrases free of forbidden literals; control flags 3 of 3 planted and 0 of 1 clean"


def leg_recall_pos(ledger_override=None):
    """Each fresh paraphrase makes the first ledger hit's title start with the entry id."""
    ledger = Path(ledger_override) if ledger_override else _ROOT / LEDGER_REL
    if not ledger.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    sources = build_sources(ledger_override)
    db = _WORK_DIR / "fly-recall.db"
    if db.exists():
        db.unlink()
    stats = recall.refresh(sources, db)
    hit_ok, no_ledger_hit, wrong_title = 0, 0, 0
    for prompt in PARAPHRASES:
        hit = ukdl_hit(recall.query(prompt, "", db), ledger)
        if hit is None:
            no_ledger_hit += 1
        elif str(hit.get("title", "")).startswith(ENTRY_ID):
            hit_ok += 1
        else:
            wrong_title += 1
    total = len(PARAPHRASES)
    ev = (f"{hit_ok} of {total} paraphrases reach the entry by title "
          f"(no ledger hit {no_ledger_hit}, other title {wrong_title}; index files={stats['files']} chunks={stats['chunks']})")
    return (OK if hit_ok == total else FAIL), ev


def load_events(root: Path) -> list:
    """Every row of the real events ledger through plain json (not through the CEPS module, so a
    module defect cannot hide a bad row). Unparseable lines are skipped."""
    rows = []
    path = Path(root) / "vault" / "ceps" / "events.jsonl"
    for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def check_ceps_row(rows, root: Path):
    """Field-by-field validation of the one real incident row. Data in, (verdict, evidence) out."""
    mine = [r for r in rows if isinstance(r, dict)
            and r.get("origin") == CEPS_ORIGIN and r.get("subsystem") == CEPS_SUBSYSTEM]
    if len(mine) != 1:
        return FAIL, f"{len(mine)} rows with the phase origin and the emitter subsystem (want exactly 1)"
    r = mine[0]
    bad = []
    cat = r.get("category")
    if cat != "scaffold":
        bad.append("category-not-scaffold")
    if cat not in ceps.VALID_CATEGORIES:
        bad.append("category-not-in-valid-set")
    if r.get("admission_status") != "valid":
        bad.append("admission-status")
    ev = r.get("evidence_path")
    if not (isinstance(ev, str) and ev.startswith(PHASE3_PREFIX) and (Path(root) / ev).is_file()):
        bad.append("evidence-path-missing")
    rc = r.get("root_cause")
    if not (isinstance(rc, str) and 0 < len(rc) <= 600):
        bad.append("root-cause-length")
        sig = None
    else:
        sig = ceps.pattern_signature(rc)
    if sig is None or r.get("pattern_signature") != sig or r.get("id") != f"ceps_{sig}":
        bad.append("signature-inconsistent")
    if r.get("auto_test_eligible") is not False:
        bad.append("auto-test-eligible")
    return ((FAIL if bad else OK),
            f"id={r.get('id')} rows=1 problems={','.join(bad) if bad else 'none'}")


@contextlib.contextmanager
def patched_ceps(tmp: Path):
    """Point all seven CEPS store constants (and the origin tag) at one temporary directory;
    always restore, including on an exception."""
    names = {"EVENTS_PATH": "events.jsonl", "DB_PATH": "patterns.db", "LESSONS_PATH": "lessons.md",
             "UKDL_PATH": "ledger.md", "DRAFTS_DIR": "drafts", "REJECTIONS_PATH": "rejections.jsonl",
             "PROMOTED_PATH": "promoted.jsonl"}
    originals = {n: getattr(ceps, n) for n in CEPS_PATH_NAMES}
    prev_origin = os.environ.get("CEPS_ORIGIN")
    try:
        for n in CEPS_PATH_NAMES:
            setattr(ceps, n, Path(tmp) / names[n])
        os.environ["CEPS_ORIGIN"] = "hfpe-gate"
        yield
    finally:
        for n, v in originals.items():
            setattr(ceps, n, v)
        if prev_origin is None:
            os.environ.pop("CEPS_ORIGIN", None)
        else:
            os.environ["CEPS_ORIGIN"] = prev_origin


def _line_count(path: Path) -> int:
    try:
        return len([ln for ln in Path(path).read_text(encoding="utf-8").split("\n") if ln.strip()])
    except OSError:
        return 0


def check_ceps_admit(row: dict):
    """Re-drive the row's content through the REAL record_error against a patched temporary store."""
    tmp = Path(tempfile.mkdtemp(prefix="ceps-", dir=_WORK_DIR))
    with patched_ceps(tmp):
        if not all(str(getattr(ceps, n)).startswith(str(tmp)) for n in CEPS_PATH_NAMES):
            return FAIL, "patch did not take; refusing to call record_error"
        sub = row.get("subsystem") or CEPS_SUBSYSTEM
        ev1 = ceps.record_error(row.get("category"), sub, row.get("root_cause"),
                                evidence_path=row.get("evidence_path"))
        eid = ev1.get("id") if isinstance(ev1, dict) else None
        same_id = bool(eid) and eid == row.get("id")
        events_n = _line_count(ceps.EVENTS_PATH)
        lessons = Path(ceps.LESSONS_PATH)
        ledger = Path(ceps.UKDL_PATH)
        lesson_ok = same_id and lessons.is_file() and f"### CEPS event {eid}" in lessons.read_text(encoding="utf-8")
        bullet_ok = same_id and ledger.is_file() and f"`{eid}`" in ledger.read_text(encoding="utf-8")
        rej0 = _line_count(ceps.REJECTIONS_PATH)
        bad_cat = ceps.record_error("not-a-category", sub, "a genuine failure statement for the control arm")
        rej1 = _line_count(ceps.REJECTIONS_PATH)
        vac = ceps.record_error("scaffold", sub, "0 failed")
        rej2 = _line_count(ceps.REJECTIONS_PATH)
    restored = all(getattr(ceps, n) is _CEPS_ORIGINALS[n] for n in CEPS_PATH_NAMES)
    good = (same_id and events_n == 1 and lesson_ok and bullet_ok and rej0 == 0
            and bad_cat is None and rej1 == 1 and vac is None and rej2 == 2 and restored)
    return ((OK if good else FAIL),
            f"same_id={same_id} events_lines={events_n} lesson={bool(lesson_ok)} bullet={bool(bullet_ok)} "
            f"rejections_before={rej0} invalid_category_none={bad_cat is None} rejections_after_cat={rej1} "
            f"vacuous_none={vac is None} rejections_after_vacuous={rej2} constants_restored={restored}")


def real_row():
    rows = load_events(_ROOT)
    mine = [r for r in rows if r.get("origin") == CEPS_ORIGIN and r.get("subsystem") == CEPS_SUBSYSTEM]
    return rows, (mine[0] if len(mine) == 1 else {})


def leg_ceps_row():
    rows, _row = real_row()
    return check_ceps_row(rows, _ROOT)


def leg_ceps_admit():
    _rows, row = real_row()
    if not row:
        return UNKNOWN, "real row not found exactly once (reason NO_ROW)"
    return check_ceps_admit(row)


# ---- corruptions: each plants one fault on a COPY and must turn its named gate red ---------------

def _mutate_row(rows, **changes):
    out = []
    for r in rows:
        if r.get("origin") == CEPS_ORIGIN and r.get("subsystem") == CEPS_SUBSYSTEM:
            r = {**r, **changes}
        out.append(r)
    return out


def corruption(sid: str, target: str, run_target):
    """OK only when the target gate, driven with the planted fault, returned FAIL."""
    verdict, _ev = run_target()
    if verdict == FAIL:
        return OK, f"MUTANT {sid}: RED observed gate={target}"
    return FAIL, f"MUTANT {sid}: target gate stayed {verdict} gate={target}; the gate is too weak"


def corruptions_ceps():
    rows, row = real_row()
    return [
        ("V-FLY-CORRUPTION-S1", lambda: corruption(
            "S1", "V-FLY-CEPS-ROW", lambda: check_ceps_row(_mutate_row(rows, category="regression"), _ROOT))),
        ("V-FLY-CORRUPTION-S2", lambda: corruption(
            "S2", "V-FLY-CEPS-ROW", lambda: check_ceps_row(
                _mutate_row(rows, evidence_path=PHASE3_PREFIX + "does-not-exist/none.md"), _ROOT))),
        ("V-FLY-CORRUPTION-S3", lambda: corruption(
            "S3", "V-FLY-CEPS-ADMIT", lambda: check_ceps_admit({**row, "root_cause": "0 failed"}))),
    ]


def _fresh_dir(prefix: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix, dir=_WORK_DIR))


def check_bus(pub_dir, qry_dir, repo: str, topic: str, claim: str, anchor_path):
    """Publish with a publishing bus, read back through a querying bus (both on explicit state
    directories). Data in, (verdict, evidence) out."""
    from modules.parallel_mesh import pm_03_bus as pm
    pub, qry = pm.FindingsBus(pub_dir), pm.FindingsBus(qry_dir)
    anchor = {"type": "file", "path": str(anchor_path), "hash": pm.file_hash(anchor_path)}
    pub.publish(repo, topic, claim, evidence=BUS_EVIDENCE, sid="hfpe-gate", anchor=anchor)
    pub.publish(repo, topic, claim, evidence=BUS_EVIDENCE, sid="hfpe-gate", anchor=anchor)  # repeat
    pub.publish(repo, "measured-field-lead", "an unanchored observation, verify before trust",
                evidence="", sid="hfpe-gate")
    tax = pm.RedundancyTax(qry)
    hit, _f, trust = tax.consult(repo, topic, claim)
    lead_hit, _f2, lead_trust = tax.consult(repo, "measured-field-lead")
    other_topic = tax.consult(repo, "an-unrelated-topic")
    other_repo = tax.consult(repo + "-other", topic)
    own_lines = [ln for ln in Path(pub.path_for(repo)).read_text(encoding="utf-8").split("\n")
                 if ln.strip() and json.loads(ln).get("topic") == topic]
    good = (hit and trust == "fresh" and lead_hit and lead_trust == "lead"
            and other_topic == (False, None, "none") and other_repo == (False, None, "none")
            and len(own_lines) == 1)
    return ((OK if good else FAIL),
            f"fresh_hit={hit and trust == 'fresh'} lead={lead_hit and lead_trust == 'lead'} "
            f"other_topic_none={other_topic[0] is False} other_repo_none={other_repo[0] is False} "
            f"lines_for_topic={len(own_lines)}")


def leg_bus():
    d = _fresh_dir("bus-")
    return check_bus(d, d, str(_ROOT), BUS_TOPIC, BUS_CLAIM, _ROOT / BUS_EVIDENCE)


def check_fd07(claim: str, dir1, dir2, repo: str, noise: str):
    """Run the real flywheel on supplied findings with explicit state directories and recording
    off. The queue is only read; nothing is promoted (D-06). dir2 is the directory of the second
    run (the same directory as dir1 in the real leg)."""
    from modules.fable_distillation import fd_07_flywheel as fd
    from modules.fable_distillation import ukdl_queue as uq
    finding = {"topic": BUS_TOPIC, "claim": claim, "evidence": BUS_EVIDENCE}
    r1 = fd.run_flywheel(repo, "hfpe-gate", findings=[finding], state_dir=dir1, record=False)
    pend = uq.pending(repo, dir1)
    r2 = fd.run_flywheel(repo, "hfpe-gate", findings=[finding], state_dir=dir2, record=False)
    r3 = fd.run_flywheel(repo, "hfpe-gate", findings=[{"topic": "noise", "claim": noise, "evidence": ""}],
                         state_dir=dir1, record=False)
    pend_after = uq.pending(repo, dir1)
    statuses = sorted({c["status"] for c in uq.candidates(repo, dir1)})
    good = (r1.processed == 1 and r1.deposited == 1 and r1.destinations.get("hard_rule") == 1
            and len(pend) == 1 and pend[0]["status"] == "pending"
            and r2.dup == 1 and r2.deposited == 0
            and r3.discarded == 1 and r3.deposited == 0
            and len(pend_after) == 1 and statuses == ["pending"])
    return ((OK if good else FAIL),
            f"run1 processed={r1.processed} deposited={r1.deposited} dest={dict(r1.destinations)} "
            f"pending={len(pend)}; run2 dup={r2.dup} deposited={r2.deposited}; "
            f"noise discarded={r3.discarded}; pending_after={len(pend_after)} statuses={statuses}")


def leg_fd07():
    d = _fresh_dir("fd07-")
    return check_fd07(BUS_CLAIM, d, d, str(_ROOT), NOISE_CLAIM)


KEYWORDLESS_CLAIM = ("A recorded field holding one literal everywhere carries no information about "
                     "the thing it names, whatever its schema declares for that column")


def corruptions_stores():
    repo = str(_ROOT)
    anchor = _ROOT / BUS_EVIDENCE

    def s5():
        d = _fresh_dir("fd07-s5-")
        return check_fd07(KEYWORDLESS_CLAIM, d, d, repo, NOISE_CLAIM)

    return [
        ("V-FLY-CORRUPTION-S4", lambda: corruption(
            "S4", "V-FLY-BUS", lambda: check_bus(_fresh_dir("bus-p-"), _fresh_dir("bus-q-"),
                                                 repo, BUS_TOPIC, BUS_CLAIM, anchor))),
        ("V-FLY-CORRUPTION-S5", lambda: corruption("S5", "V-FLY-FD07", s5)),
        ("V-FLY-CORRUPTION-S6", lambda: corruption(
            "S6", "V-FLY-FD07", lambda: check_fd07(BUS_CLAIM, _fresh_dir("fd07-s6a-"),
                                                   _fresh_dir("fd07-s6b-"), repo, NOISE_CLAIM))),
    ]


def leg_home_clean():
    """After every leg ran, nothing is left under the temporary home except the allowed set."""
    left = scan_home(list_files(_TRIP_HOME), allowed=HOME_ALLOWED)
    return (OK if not left else FAIL), f"{len(left)} files outside the allowed set under the temporary home"


def status_changed(before, after) -> list:
    """The porcelain lines present in one snapshot and not the other (sorted); empty = unchanged."""
    return sorted(set(before) ^ set(after))


def git_snapshot():
    """git status --porcelain from the repository root as a list of lines, or None if git failed."""
    import subprocess
    try:
        p = subprocess.run(["git", "status", "--porcelain"], cwd=str(_ROOT), capture_output=True,
                           text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    return [ln for ln in p.stdout.split("\n") if ln.strip()]


def leg_hermetic_control_status():
    base = [" M a/b.py", "?? c.txt"]
    planted = status_changed(base, base + [" M vault/ceps/events.jsonl"])
    same = status_changed(base, list(reversed(base)))
    good = planted == [" M vault/ceps/events.jsonl"] and same == []
    return (OK if good else FAIL), f"planted_line_reported={len(planted)} identical_pair_reported={len(same)}"


def leg_hermetic_control_home():
    planted = scan_home([".claude/logs/ceps.log", ".claude/state/fable_distillation/deposits_x.jsonl"],
                        allowed=HOME_ALLOWED)
    clean = scan_home([".claude/logs/ceps.log"], allowed=HOME_ALLOWED)
    good = planted == [".claude/state/fable_distillation/deposits_x.jsonl"] and clean == []
    return (OK if good else FAIL), f"global_state_path_reported={len(planted)} allowed_listing_reported={len(clean)}"


def leg_hermetic(before):
    after = git_snapshot()
    if before is None or after is None:
        return UNKNOWN, "git status unavailable (reason NO_GIT_STATUS)"
    changed = status_changed(before, after)
    found = list_files(_TRIP_HOME)
    outside = scan_home(found, allowed=HOME_ALLOWED)
    good = not changed and not outside
    return ((OK if good else FAIL),
            f"status_lines_before={len(before)} after={len(after)} changed={len(changed)}; "
            f"home_files_found={len(found)} outside_allowed={len(outside)} allowed_set_size={len(HOME_ALLOWED)}")


def main() -> int:
    status_before = git_snapshot()
    legs = [("V-FLY-ISOLATION-CONTROL", leg_isolation_control),
            ("V-FLY-QUERY-FRESH", leg_query_fresh),
            ("V-FLY-RECALL-POS", leg_recall_pos),
            ("V-FLY-CEPS-ROW", leg_ceps_row),
            ("V-FLY-CEPS-ADMIT", leg_ceps_admit),
            ("V-FLY-BUS", leg_bus),
            ("V-FLY-FD07", leg_fd07)]
    legs += corruptions_ceps()
    legs += corruptions_stores()
    legs.append(("V-FLY-HOME-CLEAN", leg_home_clean))
    legs.append(("V-FLY-HERMETIC-CONTROL-STATUS", leg_hermetic_control_status))
    legs.append(("V-FLY-HERMETIC-CONTROL-HOME", leg_hermetic_control_home))
    legs.append(("V-FLY-HERMETIC", lambda: leg_hermetic(status_before)))
    for gate, fn in legs:
        verdict, ev = fn()
        emit(verdict, gate, ev)
    total = sum(_COUNT.values())
    print(f"FLY_PASS={_COUNT[OK]}/{total} FAIL={_COUNT[FAIL]} UNKNOWN={_COUNT[UNKNOWN]}")
    if _COUNT[FAIL]:
        return 1
    return 2 if _COUNT[UNKNOWN] else 0


if __name__ == "__main__":
    sys.exit(main())
