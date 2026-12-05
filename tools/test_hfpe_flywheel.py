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


def leg_home_clean():
    """After every leg ran, nothing is left under the temporary home."""
    left = scan_home(list_files(_TRIP_HOME))
    return (OK if not left else FAIL), f"{len(left)} files left under the temporary home"


def main() -> int:
    for gate, fn in (("V-FLY-ISOLATION-CONTROL", leg_isolation_control),
                     ("V-FLY-QUERY-FRESH", leg_query_fresh),
                     ("V-FLY-RECALL-POS", leg_recall_pos),
                     ("V-FLY-HOME-CLEAN", leg_home_clean)):
        verdict, ev = fn()
        emit(verdict, gate, ev)
    total = sum(_COUNT.values())
    print(f"FLY_PASS={_COUNT[OK]}/{total} FAIL={_COUNT[FAIL]} UNKNOWN={_COUNT[UNKNOWN]}")
    if _COUNT[FAIL]:
        return 1
    return 2 if _COUNT[UNKNOWN] else 0


if __name__ == "__main__":
    sys.exit(main())
