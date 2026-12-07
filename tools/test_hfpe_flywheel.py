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
# The Phase 3 privacy scans and the downstream git helper are reused, not re-implemented. That
# module is guarded by a main check and has no import-time side effect beyond its own imports.
import test_orcax_reference_slice as oxrs  # noqa: E402

import contextlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sqlite3  # noqa: E402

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
NEIGHBOUR_ID = "T-PRODUCERLESS-FIELD-001"
# Fixed negative-arm queries (never reworded to obtain a pass): two unrelated, one near miss that
# paraphrases the neighbouring entry of the ledger.
UNRELATED_QUERIES = (
    "tune the pixel perfect hero typography grid spacing of the restaurant landing page",
    "rotate the database backup schedule for the staging cluster",
)
NEAR_MISS_QUERY = "a field with consumers but no producer is a dead loop"
# A phrase that occurs once in the body of the entry and nowhere else in the ledger: it attributes a
# retrieved chunk to the entry block even after the heading was renamed (presence-only evidence).
BLOCK_MARKER = "promises a measurement"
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
    """default_sources() with the universal ledger swapped for an override path when one is given.
    An override that replaced nothing is an error: a mutant must never run against the real bytes."""
    sources = recall.default_sources()
    if ledger_override is None:
        return sources
    ledger = (_ROOT / LEDGER_REL).resolve()
    out, swapped = [], 0
    for path, kind, scope in sources:
        if Path(path).resolve() == ledger:
            out.append((Path(ledger_override), kind, scope))
            swapped += 1
        else:
            out.append((path, kind, scope))
    if swapped != 1:
        raise ValueError(f"ledger override replaced {swapped} sources (want exactly 1)")
    return out


def title_is_entry(title, entry_id: str = ENTRY_ID) -> bool:
    """Token-exact title match: the id followed by whitespace or the end of the title. A bare
    prefix match would also accept the renamed id with a suffix appended (mutant M3)."""
    return re.match(r"^" + re.escape(entry_id) + r"(?:\s|$)", str(title)) is not None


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


def recall_run(prompts, ledger_override=None):
    """Refresh a fresh recall db over the default sources (the ledger swapped when an override is
    given) and query each prompt. Returns (ledger_path, db_path, stats, [ledger hit or None, ...])."""
    ledger = Path(ledger_override) if ledger_override else _ROOT / LEDGER_REL
    sources = build_sources(ledger_override)
    db = _fresh_dir("fly-recall-") / "recall.db"
    stats = recall.refresh(sources, db)
    return ledger, db, stats, [ukdl_hit(recall.query(p, "", db), ledger) for p in prompts]


def leg_recall_detail(ledger_override=None):
    """(verdict, evidence, detail): each fresh paraphrase makes the first ledger hit's title be
    the entry id token. detail carries the per-paraphrase hits for the mutant legs."""
    ledger = Path(ledger_override) if ledger_override else _ROOT / LEDGER_REL
    if not ledger.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)", {}
    ledger, db, stats, hits = recall_run(PARAPHRASES, ledger_override)
    hit_ok, no_ledger_hit, wrong_title = 0, 0, 0
    for hit in hits:
        if hit is None:
            no_ledger_hit += 1
        elif title_is_entry(hit.get("title", "")):
            hit_ok += 1
        else:
            wrong_title += 1
    total = len(PARAPHRASES)
    ev = (f"{hit_ok} of {total} paraphrases reach the entry by title "
          f"(no ledger hit {no_ledger_hit}, other title {wrong_title}; index files={stats['files']} chunks={stats['chunks']})")
    detail = {"hits": hits, "db": db, "ok": hit_ok, "absent": no_ledger_hit, "other": wrong_title,
              "missed": no_ledger_hit + wrong_title}
    return (OK if hit_ok == total else FAIL), ev, detail


def leg_recall_pos(ledger_override=None):
    verdict, ev, _detail = leg_recall_detail(ledger_override)
    return verdict, ev


def baseline_terms():
    """The query terms each paraphrase matched in the real ledger entry (term words only), or None
    when a paraphrase has no ledger hit and so cannot supply any."""
    _l, _db, _s, hits = recall_run(PARAPHRASES)
    if any(h is None or not h.get("matched") for h in hits):
        return None
    return [list(h["matched"]) for h in hits]


def write_baseline(path, terms) -> None:
    Path(path).write_text(json.dumps(
        {"entry": ENTRY_ID, "paraphrases": {f"P{i + 1}": t for i, t in enumerate(terms)}}, indent=1) + "\n",
        encoding="utf-8")


# ---- negative arm and the near miss --------------------------------------------------------------

def entry_leak(hits, ledger_path) -> list:
    """Titles of ledger hits that start with the entry id (a leak for a query that is not about it)."""
    hit = ukdl_hit(hits, ledger_path)
    if hit is None:
        return []
    return [hit["title"]] if str(hit.get("title", "")).startswith(ENTRY_ID) else []


def leg_recall_neg():
    """Unrelated queries must not reach the entry; the near miss must reach the neighbour, so the
    title assertion discriminates between two real entries."""
    ledger = _ROOT / LEDGER_REL
    if not ledger.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    planted = [{"path": str(ledger), "title": ENTRY_ID + " -- planted", "kind": "ukdl"}]
    clean = [{"path": str(ledger), "title": NEIGHBOUR_ID + " -- other", "kind": "ukdl"}]
    control = (len(entry_leak(planted, ledger)) == 1 and entry_leak(clean, ledger) == []
               and entry_leak([], ledger) == [])
    ledger, _db, _stats, hits = recall_run(UNRELATED_QUERIES + (NEAR_MISS_QUERY,))
    un_hits, near = hits[:len(UNRELATED_QUERIES)], hits[-1]
    leaks = [t for h in un_hits if h is not None for t in entry_leak([h], ledger)]
    near_title = near.get("title", "") if near else ""
    near_ok = near is not None and title_is_entry(near_title, NEIGHBOUR_ID)
    near_is_entry = near is not None and title_is_entry(near_title)
    good = control and not leaks and near_ok and not near_is_entry
    return ((OK if good else FAIL),
            f"unrelated queries={len(un_hits)} entry_leaks={len(leaks)} "
            f"unrelated_ledger_hits={sum(h is not None for h in un_hits)}; "
            f"near_miss_neighbour={NEIGHBOUR_ID if near_ok else 'NOT-' + NEIGHBOUR_ID} "
            f"near_miss_returns_entry={near_is_entry}; control planted_flagged={len(entry_leak(planted, ledger))} "
            f"clean_flagged={len(entry_leak(clean, ledger))}")


def leg_title_control():
    """The title matcher is token-exact: it refuses a suffixed or prefixed id, accepts the real shape."""
    accepts = [title_is_entry(ENTRY_ID + " -- a measured field"), title_is_entry(ENTRY_ID)]
    refuses = [title_is_entry(ENTRY_ID + "-RENAMED -- a measured field"),
               title_is_entry("X-" + ENTRY_ID + " -- a measured field"),
               title_is_entry(ENTRY_ID + "2 -- a measured field"),
               title_is_entry("")]
    good = all(accepts) and not any(refuses)
    return (OK if good else FAIL), f"accepted {sum(accepts)} of 2 real shapes; refused {4 - sum(refuses)} of 4 near shapes"


# ---- ledger mutants: pure text -> text functions, each applied to a temporary copy ---------------

def locate_entry(text: str, entry_id: str = ENTRY_ID):
    """(start, end) line indexes of the entry block: its heading line up to the line before the next
    heading of the same or higher level, or the end of the text. Raises when the heading is not
    present exactly once: a cutter that cannot find its block must fail, never return its input."""
    lines = text.split("\n")
    rx = re.compile(r"^(#{1,4})\s+" + re.escape(entry_id) + r"(?:\s|$)")
    starts = [i for i, ln in enumerate(lines) if rx.match(ln)]
    if len(starts) != 1:
        raise ValueError(f"entry heading found {len(starts)} times (want exactly 1)")
    level = len(rx.match(lines[starts[0]]).group(1))
    end = len(lines)
    for i in range(starts[0] + 1, len(lines)):
        m = re.match(r"^(#{1,4})\s", lines[i])
        if m and len(m.group(1)) <= level:
            end = i
            break
    return starts[0], end


def cut_entry_block(text: str, entry_id: str = ENTRY_ID):
    """Mutant M1: the entry block removed. Returns (text, removed line count)."""
    start, end = locate_entry(text, entry_id)
    lines = text.split("\n")
    return "\n".join(lines[:start] + lines[end:]), end - start


def mutated_copy(text: str, name: str) -> Path:
    path = _fresh_dir("fly-mutant-") / name
    path.write_text(text, encoding="utf-8", newline="")
    return path


def mutant_line(mid: str, verdict: str, ev: str, detail: dict, extra: str = ""):
    """OK only when the mutated recall leg returned FAIL with every paraphrase missed."""
    total = len(PARAPHRASES)
    if verdict == UNKNOWN:
        return UNKNOWN, f"MUTANT {mid}: mutated leg could not run ({ev})"
    if verdict == FAIL and detail.get("missed") == total:
        return OK, (f"MUTANT {mid}: RED observed gate=V-FLY-RECALL-POS missed={detail['missed']} of {total} "
                    f"(no ledger hit {detail['absent']}, other title {detail['other']}){extra}")
    return FAIL, (f"MUTANT {mid}: mutated leg returned {verdict} with missed={detail.get('missed')} of {total} "
                  f"gate=V-FLY-RECALL-POS; the leg is too weak{extra}")


def run_mutant(mid: str, mutate, extra=None):
    """Apply a text mutation to a temporary copy of the real ledger, run the recall leg over it."""
    real = _ROOT / LEDGER_REL
    if not real.is_file():
        return UNKNOWN, f"MUTANT {mid}: ledger input absent (reason NO_LEDGER)"
    try:
        text = real.read_text(encoding="utf-8")
        mutated, n_changes = mutate(text)
        if mutated == text:
            return FAIL, f"MUTANT {mid}: mutation left the ledger text unchanged"
        copy = mutated_copy(mutated, "ukdl-universal.md")
        verdict, ev, detail = leg_recall_detail(copy)
    except (OSError, ValueError, sqlite3.Error) as exc:
        return FAIL, f"MUTANT {mid}: could not be applied ({type(exc).__name__}: {exc})"
    detail["changes"] = n_changes
    return mutant_line(mid, verdict, ev, detail, extra(detail) if extra else "")


def leg_copy_control():
    """A byte-for-byte override copy keeps the recall leg green: the override mechanism alone is
    not what turns a mutant red. Also proves the copy was really the file that was indexed."""
    real = _ROOT / LEDGER_REL
    if not real.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    copy = mutated_copy(real.read_text(encoding="utf-8"), "ukdl-universal.md")
    same_bytes = copy.read_bytes() == real.read_bytes()
    verdict, ev, detail = leg_recall_detail(copy)
    hit_paths = {str(Path(h["path"]).resolve()) for h in detail.get("hits", []) if h}
    from_copy = hit_paths == {str(copy.resolve())}
    good = same_bytes and from_copy and verdict == OK
    return (OK if good else FAIL), (f"copy_identical={same_bytes} hits_from_copy_only={from_copy}; "
                                    f"override leg: {ev}")


def leg_cut_control():
    """The block cutter removes exactly the entry block and refuses an input without it."""
    real = _ROOT / LEDGER_REL
    if not real.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    text = real.read_text(encoding="utf-8")
    cut, removed = cut_entry_block(text)
    shorter = len(cut) < len(text) and removed > 1
    neighbour = f"## {NEIGHBOUR_ID} " in cut
    id_gone = ENTRY_ID not in cut
    one_fewer = cut.count("\n## ") == text.count("\n## ") - 1
    try:
        cut_entry_block(cut)
        refuses = False
    except ValueError:
        refuses = True
    good = shorter and neighbour and id_gone and one_fewer and refuses
    return (OK if good else FAIL), (f"removed_lines={removed} shorter={shorter} neighbour_kept={neighbour} "
                                    f"id_gone={id_gone} one_heading_fewer={one_fewer} refuses_input_without_entry={refuses}")


def leg_mutant_m1():
    return run_mutant("M1", cut_entry_block)


# ---- M2: the retrieval terms scrubbed, the id kept ----------------------------------------------

SCRUB_FILLER = "filler"
_WORD_RX = re.compile(r"[^\W_]+", re.U)


def _stem_key(word: str) -> str:
    """First five characters of the folded word (the whole word when shorter)."""
    return recall.fold(word)[:5]


def scrub_entry_terms(text: str, terms, entry_id: str = ENTRY_ID):
    """Mutant M2: inside the entry block only, replace every word that shares its first five
    characters (or is the whole word when shorter) with one of the terms by a neutral filler word.
    The entry id token is never touched, so a red leg means the retrieval was lost, not the title
    changed. Returns (text, replacement count)."""
    start, end = locate_entry(text, entry_id)
    keys = {_stem_key(t) for t in terms if t}
    if not keys:
        raise ValueError("no terms to scrub")
    count = [0]

    def repl(m):
        if _stem_key(m.group(0)) in keys:
            count[0] += 1
            return SCRUB_FILLER
        return m.group(0)

    lines = text.split("\n")
    block = "\n".join(lines[start:end])
    scrubbed = entry_id.join(_WORD_RX.sub(repl, part) for part in block.split(entry_id))
    return "\n".join(lines[:start] + scrubbed.split("\n") + lines[end:]), count[0]


def flat_terms(per_paraphrase):
    return sorted({t for terms in per_paraphrase for t in terms})


def leg_scrub_control():
    """The scrubber changed the entry block only (at least 8 replacements), kept the id heading,
    left every other entry byte-identical, and left no baseline term word outside the id tokens."""
    real = _ROOT / LEDGER_REL
    if not real.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    per = baseline_terms()
    if per is None:
        return UNKNOWN, "baseline matched terms not derivable from the real ledger (reason NO_BASELINE)"
    terms = flat_terms(per)
    text = real.read_text(encoding="utf-8")
    out, n = scrub_entry_terms(text, terms)
    start, end = locate_entry(text)
    lines, out_lines = text.split("\n"), out.split("\n")
    heading_ok = out_lines[start].startswith(f"## {ENTRY_ID} ")
    outside_same = (len(out_lines) == len(lines) and out_lines[:start] == lines[:start]
                    and out_lines[end:] == lines[end:])
    keys = {_stem_key(t) for t in terms}
    left = sum(1 for part in "\n".join(out_lines[start:end]).split(ENTRY_ID)
               for w in _WORD_RX.findall(part) if _stem_key(w) in keys)
    try:
        scrub_entry_terms(text.replace(ENTRY_ID, "T-OTHER-001"), terms)
        refuses = False
    except ValueError:
        refuses = True
    good = out != text and n >= 8 and heading_ok and outside_same and left == 0 and refuses
    return (OK if good else FAIL), (f"replacements={n} changed={out != text} heading_keeps_id={heading_ok} "
                                    f"other_entries_identical={outside_same} term_words_left={left} "
                                    f"refuses_input_without_entry={refuses}")


def leg_mutant_m2():
    per = baseline_terms()
    if per is None:
        return UNKNOWN, "MUTANT M2: baseline matched terms not derivable (reason NO_BASELINE)"
    terms = flat_terms(per)
    return run_mutant("M2", lambda t: scrub_entry_terms(t, terms),
                      extra=lambda d: f" replacements={d['changes']}")


# ---- M3: the id renamed, the body kept ----------------------------------------------------------

RENAME_SUFFIX = "-RENAMED"


def rename_entry_id(text: str, entry_id: str = ENTRY_ID):
    """Mutant M3: the id in the entry heading gets a suffix, the body stays byte-identical.
    A bare prefix assertion on the title would still accept the renamed heading."""
    start, _end = locate_entry(text, entry_id)
    lines = text.split("\n")
    lines[start] = lines[start].replace(entry_id, entry_id + RENAME_SUFFIX, 1)
    return "\n".join(lines), 1


def chunk_body(db, chunk_id) -> str:
    con = sqlite3.connect(str(db))
    try:
        row = con.execute("SELECT body FROM chunks WHERE id=?", (chunk_id,)).fetchone()
    finally:
        con.close()
    return row[0] if row else ""


def presence_only(detail) -> list:
    """Presence-only assertion kept as evidence of why the title assertion exists: per paraphrase,
    True when the ledger hit is a chunk cut from the entry block (its body carries the block
    marker), whatever its title says."""
    return [h is not None and BLOCK_MARKER in chunk_body(detail["db"], h["id"]) for h in detail["hits"]]


def prefix_only(detail) -> list:
    """The previous title assertion (a bare prefix match on the id), kept as evidence."""
    return [h is not None and str(h.get("title", "")).startswith(ENTRY_ID) for h in detail["hits"]]


def _m3_extra(detail) -> str:
    pres, pref = presence_only(detail), prefix_only(detail)
    return (f" presence_only={'pass' if all(pres) else 'fail'}"
            f" prefix_only={'pass' if all(pref) else 'fail'}")


def leg_mutant_m3():
    verdict, ev = run_mutant("M3", rename_entry_id, extra=_m3_extra)
    # A rename that lost retrieval proves nothing about the title assertion: demand the body stayed
    # retrievable, i.e. a presence-only check would have stayed green.
    if verdict == OK and "presence_only=pass" not in ev:
        return FAIL, ev + "; the renamed copy lost retrieval, so it does not show the title assertion biting"
    return verdict, ev


def leg_rename_control():
    """Only the heading line changed, byte for byte elsewhere; the renamed heading is not found by the
    token-exact locator; the presence attribution works on the real baseline (4 of 4, marker once)."""
    real = _ROOT / LEDGER_REL
    if not real.is_file():
        return UNKNOWN, "ledger input absent (reason NO_LEDGER)"
    text = real.read_text(encoding="utf-8")
    out, n = rename_entry_id(text)
    start, _end = locate_entry(text)
    a, b = text.split("\n"), out.split("\n")
    changed_idx = [i for i in range(len(a)) if a[i] != b[i]] if len(a) == len(b) else [-1]
    only_heading = changed_idx == [start] and b[start].startswith(f"## {ENTRY_ID}{RENAME_SUFFIX} ")
    not_found = False
    try:
        locate_entry(out)
    except ValueError:
        not_found = True
    marker_once = text.count(BLOCK_MARKER) == 1
    verdict, _ev, detail = leg_recall_detail()
    pres = presence_only(detail) if detail else []
    good = (n == 1 and only_heading and not_found and marker_once
            and verdict == OK and len(pres) == len(PARAPHRASES) and all(pres))
    return (OK if good else FAIL), (f"changed_lines={len(changed_idx)} only_heading={only_heading} "
                                    f"renamed_id_not_located={not_found} marker_occurrences={text.count(BLOCK_MARKER)} "
                                    f"baseline_presence={sum(pres)} of {len(PARAPHRASES)}")


# ---- link to the downstream fix and regression commits (read only) -------------------------------

# The downstream commits that fixed the incident (first two) and gate its regression (third), as
# recorded in the Phase 3 summaries; the documents win if they ever name different ones.
LINK_SHAS = ("d1c7a1ee9", "cd0b17ab5", "f3a86b168")
PHASE3_DOC_GLOBS = ("03-0?-SUMMARY.md", "03-EVIDENCE.md")
BAD_SHA = "0123456789abcdef0123456789abcdef01234567"
PHASE4_GLOB = ".planning/phases/04-flywheel-cycle-*"
SUMMARY4 = tuple(f"04-0{i}-SUMMARY.md" for i in (1, 2, 3, 4))
EVIDENCE4 = "04-EVIDENCE.md"
SPEC_REL = "vault/specs/human-first-value-realization.md"
# Wording that would claim more than recall-module retrievability. Lowercase, matched
# case-insensitively, and present only here: no published artifact may carry them, even negated.
CLAIM_SCOPE_PHRASES = ("every fresh session", "every session", "all sessions",
                       "automatically injected", "auto-injected")


def commit_type(subject) -> str:
    """The conventional-commit type word of a subject line (never the subject itself)."""
    m = re.match(r"^(\w+)", subject or "")
    return m.group(1) if m else "unknown"


def recorded_refs(evidence_text: str):
    """(base, head) full shas recorded in the Phase 3 evidence text, or (None, None)."""
    base = re.search(r"^ORCAX_BASE:\s*([0-9a-f]{40})", evidence_text, re.M)
    head = re.search(r"^ORCAX_HEAD:\s*([0-9a-f]{40})", evidence_text, re.M)
    return (base.group(1) if base else None), (head.group(1) if head else None)


def check_link(git, shas, base, head, doc_text):
    """Every sha resolves as a commit in the clone, is a strict descendant of the recorded base and
    an ancestor of the recorded head, and is named in the documents. git is a callable over
    read-only git arguments returning stdout or None. Data in, (verdict, evidence) out."""
    head_full = git("rev-parse", "--verify", head + "^{commit}")
    base_full = git("rev-parse", "--verify", base + "^{commit}")
    if head_full is None or base_full is None:
        return FAIL, "the recorded base or head does not resolve in the clone"
    head_full, base_full = head_full.strip(), base_full.strip()
    problems, shown = [], []
    for sha in shas:
        full = git("rev-parse", "--verify", sha + "^{commit}")
        if full is None:
            problems.append(f"{sha[:9]}:absent")
            continue
        full = full.strip()
        is_anc = git("merge-base", "--is-ancestor", full, head_full) is not None
        is_desc = full != base_full and git("merge-base", "--is-ancestor", base_full, full) is not None
        named = sha[:9] in doc_text or full in doc_text
        shown.append(f"{full[:9]}={commit_type(git('log', '-1', '--format=%s', full))}")
        for flag, why in ((is_anc, "not-ancestor-of-head"), (is_desc, "not-descendant-of-base"),
                          (named, "not-named-in-phase3-docs")):
            if not flag:
                problems.append(f"{full[:9]}:{why}")
    if problems:
        return FAIL, f"{len(problems)} problem(s): {problems}"
    return OK, f"{len(shas)} shas resolved, ancestors of the recorded head, descendants of the recorded base, named in the Phase 3 documents: {' '.join(shown)}"


def phase3_docs_text(root: Path):
    pdir = oxrs.phase_dir(root)
    if pdir is None:
        return None, None
    names = sorted({f for g in PHASE3_DOC_GLOBS for f in pdir.glob(g)})
    return "\n".join(f.read_text(encoding="utf-8") for f in names), \
        ((pdir / "03-EVIDENCE.md").read_text(encoding="utf-8") if (pdir / "03-EVIDENCE.md").is_file() else "")


def leg_link(worktree):
    if not worktree:
        return UNKNOWN, "HFPE_ORCAX_WORKTREE not supplied or not a directory: the downstream commits were not resolved (reason NO_CLONE)"
    docs, evidence = phase3_docs_text(_ROOT)
    if docs is None:
        return UNKNOWN, "Phase 3 documents not found (reason NO_PHASE3_DOCS)"
    base, head = recorded_refs(evidence)
    if base is None or head is None:
        return UNKNOWN, "Phase 3 evidence records no base and head (reason NO_RECORDED_REFS)"

    def git(*args):
        return oxrs._git(worktree, *args)

    if git("rev-parse", "--is-inside-work-tree") is None:
        return UNKNOWN, "the clone is not readable as a git work tree (reason NO_CLONE)"
    verdict, ev = check_link(git, LINK_SHAS, base, head, docs)
    bad = check_link(git, LINK_SHAS + (BAD_SHA,), base, head, docs)[0]
    unnamed = check_link(git, LINK_SHAS, base, head, docs.replace(LINK_SHAS[2], ""))[0]
    wrong_head = check_link(git, LINK_SHAS, base, base, docs)[0]
    controls = bad == FAIL and unnamed == FAIL and wrong_head == FAIL
    ctl = f"; controls planted_bad_sha={bad} unnamed_sha={unnamed} head_set_to_base={wrong_head}"
    return (OK if verdict == OK and controls else FAIL), ev + ctl


def clone_snapshot(worktree):
    """(HEAD, porcelain status) of the downstream clone through read-only git, or None."""
    if not worktree:
        return None
    head = oxrs._git(worktree, "rev-parse", "HEAD")
    status = oxrs._git(worktree, "status", "--porcelain")
    if head is None or status is None:
        return None
    return head.strip(), status


def leg_clone_readonly(before, worktree):
    after = clone_snapshot(worktree)
    if before is None or after is None:
        return UNKNOWN, "downstream clone not readable before or after the run (reason NO_CLONE)"
    same = before == after
    return (OK if same else FAIL), f"clone head unchanged={before[0] == after[0]} status unchanged={before[1] == after[1]}"


# ---- privacy and claim-scope scans over every text this phase publishes ---------------------------

def gather_published(root: Path, pdir):
    """Name -> text for the ledger entry, the CEPS row's cause and rule, every 04-0N summary present
    and the evidence file when present. Not the plan files and not the research file."""
    texts = {}
    ledger = (Path(root) / LEDGER_REL).read_text(encoding="utf-8")
    start, end = locate_entry(ledger)
    texts["t-entry"] = "\n".join(ledger.split("\n")[start:end])
    _rows, row = real_row()
    texts["ceps-row"] = f"{row.get('root_cause', '')}\n{row.get('prevention_rule', '')}"
    if pdir is not None:
        for f in sorted(Path(pdir).glob("04-0?-SUMMARY.md")):
            texts[f.name] = f.read_text(encoding="utf-8")
        ev = Path(pdir) / EVIDENCE4
        if ev.is_file():
            texts[EVIDENCE4] = ev.read_text(encoding="utf-8")
    return texts


def allowed_filter(names, spec_text: str):
    """The scan names minus any the public spec already states (derived from its text at run time)."""
    low = spec_text.lower()
    return {kind: [v for v in values if v and v.lower() not in low] for kind, values in names.items()}


def gate_paths(texts):
    hits = [h for h in oxrs.scan_private(texts, {}) if h[1] == "path"]
    if hits:
        return FAIL, f"{len(hits)} document(s) carry a downstream path pattern: {sorted({h[0] for h in hits})}"
    return OK, f"{len(texts)} text(s) scanned, none carries a downstream path pattern"


def control_paths():
    planted = oxrs.scan_private({"planted": "see src/main/runtime/x for details"}, {})
    clean = oxrs.scan_private({"clean": "a clean sample about telemetry and ledgers"}, {})
    good = ("planted", "path") in planted and clean == []
    return (OK if good else FAIL), f"planted path flagged={len(planted)} clean flagged={len(clean)}"


def gate_names(texts, names, spec_text):
    if names is None:
        return UNKNOWN, "downstream names not readable (reason NO_CLONE): real names and changed files not scanned"
    scan = allowed_filter(names, spec_text)
    hits = oxrs.scan_private(texts, scan)
    hits = [h for h in hits if h[1] != "path"]
    if hits:
        return FAIL, f"{len(hits)} hit(s): {sorted(set(hits))}"
    allowed = sum(len(names[k]) - len(scan[k]) for k in names)
    return OK, (f"{len(texts)} text(s) scanned for {len(scan['name'])} real name(s) and "
                f"{len(scan['changed-file'])} changed-file name(s), none found; {allowed} name(s) already public in the spec")


def control_names():
    """A name absent from the public spec is flagged, a name the spec states is allowed."""
    spec = "the public spec states beta-public-name-9q openly"
    names = {"name": ["alpha-private-name-9q", "beta-public-name-9q"], "changed-file": []}
    flagged = gate_names({"d": "uses alpha-private-name-9q here"}, names, spec)[0]
    allowed = gate_names({"d": "uses beta-public-name-9q here"}, names, spec)[0]
    clean = gate_names({"d": "nothing of interest"}, names, spec)[0]
    good = flagged == FAIL and allowed == OK and clean == OK
    return (OK if good else FAIL), f"private name flagged={flagged == FAIL} public name allowed={allowed == OK} clean passes={clean == OK}"


def gate_verbatim(texts, lines):
    if lines is None:
        return UNKNOWN, "downstream diff not readable (reason NO_CLONE_OR_BASE): no source line to compare"
    hits = oxrs.scan_verbatim(texts, lines)
    if hits:
        return FAIL, f"{len(hits)} text(s) repeat a downstream source line: {hits}"
    return OK, f"{len(texts)} text(s) vs {len(lines)} qualifying added line(s), no overlap"


def control_verbatim():
    planted_line = "this is a planted overlapping source line for the scan control"
    flagged = oxrs.scan_verbatim({"p": f"x\n{planted_line}\ny"}, {planted_line})
    clean = oxrs.scan_verbatim({"c": "nothing in common with it"}, {planted_line})
    good = flagged == ["p"] and clean == []
    return (OK if good else FAIL), f"planted overlapping line flagged={len(flagged)} clean flagged={len(clean)}"


def gate_claim_scope(texts):
    hits = sorted((name, p) for name, text in texts.items() for p in CLAIM_SCOPE_PHRASES if p in text.lower())
    if hits:
        return FAIL, f"{len(hits)} claim-scope hit(s) in {sorted({h[0] for h in hits})}"
    return OK, f"{len(texts)} text(s) scanned for {len(CLAIM_SCOPE_PHRASES)} claim-scope phrases, none found"


def control_claim_scope():
    planted = gate_claim_scope({"p": "this lesson reaches Every Fresh Session by itself"})[0]
    clean = gate_claim_scope({"c": "retrievable at the recall-module level from a fresh query"})[0]
    good = planted == FAIL and clean == OK
    return (OK if good else FAIL), f"planted phrase flagged={planted == FAIL} clean passes={clean == OK}"


def check_summaries(listing, final: bool):
    """Summaries of completed plans must exist: 04-01 and 04-02 by default, all four plus the
    evidence file when final. Data in (a file-name listing), (verdict, evidence) out."""
    need = list(SUMMARY4) + [EVIDENCE4] if final else list(SUMMARY4[:2])
    absent = [n for n in need if n not in set(listing)]
    if absent:
        return FAIL, f"{'final run' if final else 'default run'} requires {absent}"
    return OK, f"{len(need)} required file(s) present ({'final' if final else 'default'} mode)"


def leg_summaries(pdir, final: bool):
    if pdir is None:
        return UNKNOWN, "phase directory not found (reason NO_PHASE_DIR)"
    listing = sorted(f.name for f in Path(pdir).iterdir() if f.is_file())
    verdict, ev = check_summaries(listing, final)
    ctl_missing = check_summaries(SUMMARY4[:1], False)[0]
    ctl_final = check_summaries(list(SUMMARY4), True)[0]
    ctl_ok = check_summaries(list(SUMMARY4) + [EVIDENCE4], True)[0]
    controls = ctl_missing == FAIL and ctl_final == FAIL and ctl_ok == OK
    ctl = f"; controls one_missing={ctl_missing} evidence_missing={ctl_final} complete_listing={ctl_ok}"
    return (verdict if controls else FAIL), ev + ctl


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


def phase4_dir(root: Path = _ROOT):
    hits = sorted(Path(root).glob(PHASE4_GLOB))
    return hits[0] if hits else None


def published_legs(worktree, clone_before):
    """The link, privacy, claim-scope and summary-presence legs over the texts this phase publishes."""
    base = os.environ.get("HFPE_ORCAX_BASE") or None
    final = os.environ.get("HFPE_FLY_FINAL") == "1"
    pdir = phase4_dir()
    try:
        texts = gather_published(_ROOT, pdir)
        err = None
    except (OSError, ValueError) as exc:
        texts, err = None, type(exc).__name__

    def need(fn):
        if texts is None:
            return FAIL, f"published texts could not be gathered ({err})"
        return fn()

    spec = _ROOT / SPEC_REL
    spec_text = spec.read_text(encoding="utf-8") if spec.is_file() else None
    names = oxrs.downstream_names(worktree, base) if worktree else None
    lines = oxrs.qualifying_lines(worktree, base) if worktree and base else None

    def names_leg():
        if spec_text is None:
            return UNKNOWN, "public spec not found (reason NO_SPEC)"
        return gate_names(texts, names, spec_text)

    def verbatim_leg():
        return gate_verbatim({**texts, "gate-script": Path(__file__).read_text(encoding="utf-8")}, lines)

    return [
        ("V-FLY-LINK", lambda: leg_link(worktree)),
        ("V-FLY-NOPRIVATE-CONTROL-PATHS", control_paths),
        ("V-FLY-NOPRIVATE-CONTROL-NAMES", control_names),
        ("V-FLY-NOVERBATIM-CONTROL", control_verbatim),
        ("V-FLY-CLAIM-SCOPE-CONTROL", control_claim_scope),
        ("V-FLY-NOPRIVATE-PATHS", lambda: need(lambda: gate_paths(texts))),
        ("V-FLY-NOPRIVATE-NAMES", lambda: need(names_leg)),
        ("V-FLY-NOVERBATIM", lambda: need(verbatim_leg)),
        ("V-FLY-CLAIM-SCOPE", lambda: need(lambda: gate_claim_scope(texts))),
        ("V-FLY-SUMMARIES", lambda: leg_summaries(pdir, final)),
    ]


def main() -> int:
    status_before = git_snapshot()
    worktree = os.environ.get("HFPE_ORCAX_WORKTREE") or None
    if worktree and not Path(worktree).is_dir():
        worktree = None
    clone_before = clone_snapshot(worktree)
    baseline_out = os.environ.get("HFPE_FLY_BASELINE_OUT")
    if baseline_out:  # evidence aid only: the mutant legs derive their terms live, never from this file
        terms = baseline_terms()
        if terms is not None:
            write_baseline(baseline_out, terms)
    legs = [("V-FLY-ISOLATION-CONTROL", leg_isolation_control),
            ("V-FLY-QUERY-FRESH", leg_query_fresh),
            ("V-FLY-RECALL-POS", leg_recall_pos),
            ("V-FLY-TITLE-CONTROL", leg_title_control),
            ("V-FLY-RECALL-NEG", leg_recall_neg),
            ("V-FLY-COPY-CONTROL", leg_copy_control),
            ("V-FLY-CUT-CONTROL", leg_cut_control),
            ("V-FLY-MUTANT-M1", leg_mutant_m1),
            ("V-FLY-SCRUB-CONTROL", leg_scrub_control),
            ("V-FLY-MUTANT-M2", leg_mutant_m2),
            ("V-FLY-RENAME-CONTROL", leg_rename_control),
            ("V-FLY-MUTANT-M3", leg_mutant_m3),
            ("V-FLY-CEPS-ROW", leg_ceps_row),
            ("V-FLY-CEPS-ADMIT", leg_ceps_admit),
            ("V-FLY-BUS", leg_bus),
            ("V-FLY-FD07", leg_fd07)]
    legs += published_legs(worktree, clone_before)
    legs += corruptions_ceps()
    legs += corruptions_stores()
    legs.append(("V-FLY-CLONE-READONLY", lambda: leg_clone_readonly(clone_before, worktree)))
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
