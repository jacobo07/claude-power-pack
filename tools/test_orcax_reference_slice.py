#!/usr/bin/env python3
"""V-OXRS-* gates for the HFPE phase 3 downstream reference slice (conformance leg).

The CPP receipt verifier and the downstream builder must not drift, and no downstream detail
may enter this repository. This gate judges one synthetic fixture with the REAL verifier and
checks the relation to the builder's recorded verdicts (stricter-only, never looser).

Output contract (as tools/test_human_first_value.py): lines starting with two spaces then OK,
FAIL or UNKNOWN, and a final OXRS_PASS=passed/total line. Exit 0 only when every leg is OK,
1 on any FAIL, 2 when nothing failed but a leg could not run (an unrun leg is never green).

Run: HFPE_ORCAX_WORKTREE=<worktree> python3 -B tools/test_orcax_reference_slice.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.capability_runtime import value_receipt as VR  # noqa: E402

FIXTURE_REL = "fixtures/hfpe/orcax_conformance_receipts.json"
COPY_REL = "src/shared/verified-value-receipt-conformance.fixture.json"
FIXTURE_SCHEMA = "hfpe.orcax_conformance/1"
STATUSES = ("accepted", "rejected", "unknown")
PARITIES = ("same", "ts_stricter")

OK, FAIL, UNKNOWN = "OK", "FAIL", "UNKNOWN"
_COUNT = {OK: 0, FAIL: 0, UNKNOWN: 0}


def emit(verdict: str, gate: str, evidence: str) -> str:
    _COUNT[verdict] += 1
    print(f"  {verdict} {gate}: {evidence}")
    return verdict


def load_fixture(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _epoch(iso: str) -> float:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()


def python_status(case: dict) -> str:
    """The real CPP verifier's status for one fixture case."""
    c = case["context"]
    return VR.verify_receipt(
        case["receipt"], expected_event=c["expected_event"], authorities=set(c["authorities"]),
        now=_epoch(c["now"]), max_age_seconds=c["max_age_seconds"], seen_keys=set(c["seen_keys"]),
    ).status


# --------------------------------------------------------------------------------------
# gate functions: data in, (verdict, evidence) out, so planted data can drive them
# --------------------------------------------------------------------------------------
CASE_KEYS = ("id", "class", "receipt", "context", "python_expected", "ts_expected", "ts_reason", "parity")
CONTEXT_KEYS = ("expected_event", "authorities", "now", "max_age_seconds", "seen_keys", "expected_host_id")


def gate_schema(fx) -> tuple[str, str]:
    try:
        if fx.get("schema") != FIXTURE_SCHEMA:
            return FAIL, "fixture schema key is not the supported version"
        names = fx.get("names")
        if not isinstance(names, dict) or set(names) != {"event", "authority", "host"}:
            return FAIL, "names block must be exactly event, authority, host"
        cases = fx.get("cases")
        if not isinstance(cases, list) or not cases:
            return FAIL, "cases must be a non-empty list"
        seen = set()
        for c in cases:
            if not isinstance(c, dict) or any(k not in c for k in CASE_KEYS):
                return FAIL, f"a case lacks one of {CASE_KEYS}"
            if c["id"] in seen:
                return FAIL, "duplicate case id"
            seen.add(c["id"])
            if any(k not in c["context"] for k in CONTEXT_KEYS):
                return FAIL, f"case {c['id']} context lacks one of {CONTEXT_KEYS}"
            if c["python_expected"] not in STATUSES or c["ts_expected"] not in STATUSES:
                return FAIL, f"case {c['id']} status outside the closed vocabulary"
            if c["parity"] not in PARITIES:
                return FAIL, f"case {c['id']} parity outside the closed vocabulary"
            if (c["ts_expected"] == "accepted") != (c["ts_reason"] is None):
                return FAIL, f"case {c['id']}: ts_reason must be null exactly when the builder accepts"
            if c["ts_reason"] is not None and not (isinstance(c["ts_reason"], str) and c["ts_reason"]):
                return FAIL, f"case {c['id']}: ts_reason is not a rule id"
            if not isinstance(c["context"]["expected_event"], str):
                return FAIL, f"case {c['id']} expected_event is not text"
        return OK, f"{len(cases)} cases, neutral names {sorted(names.values())}"
    except Exception as exc:  # noqa: BLE001 -- a malformed fixture is a FAIL, not a crash
        return FAIL, f"fixture unreadable ({type(exc).__name__})"


def gate_python_expected(fx) -> tuple[str, str]:
    seen_status = set()
    for c in fx["cases"]:
        got = python_status(c)
        seen_status.add(got)
        if got != c["python_expected"]:
            return FAIL, f"case {c['id']}: verifier says {got}, fixture says {c['python_expected']}"
    if "accepted" not in seen_status or "rejected" not in seen_status:
        return FAIL, f"instrument answered only {sorted(seen_status)}: it was not shown able to answer both ways"
    return OK, f"{len(fx['cases'])} cases re-judged, results seen {sorted(seen_status)}"


def gate_monotone(fx) -> tuple[str, str]:
    for c in fx["cases"]:
        py, ts, par, why = c["python_expected"], c["ts_expected"], c["parity"], c["ts_reason"]
        if par == "same" and py != ts:
            return FAIL, f"case {c['id']}: tagged same but statuses differ ({py} vs {ts})"
        if par == "ts_stricter" and (py == ts or why is None):
            return FAIL, f"case {c['id']}: tagged stricter without a differing status or rule id"
        if py == "rejected" and ts != "rejected":
            return FAIL, f"case {c['id']}: builder looser than the verifier ({py} -> {ts})"
        if py == "accepted" and ts != "accepted" and not (ts == "rejected" and par == "ts_stricter" and why):
            return FAIL, f"case {c['id']}: builder differs from an accepted verdict without a stricter tag"
        if py == "unknown" and ts not in ("unknown", "rejected"):
            return FAIL, f"case {c['id']}: builder accepted what the verifier judged unknown"
    n = sum(1 for c in fx["cases"] if c["parity"] == "ts_stricter")
    return OK, f"{len(fx['cases'])} cases, builder never looser, {n} stricter-tagged"


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gate_copy_identical(repo_fixture: Path, worktree: str | None) -> tuple[str, str]:
    if not worktree:
        return UNKNOWN, "HFPE_ORCAX_WORKTREE not supplied: the downstream copy was not compared"
    copy = Path(worktree) / COPY_REL
    if not copy.is_file():
        return FAIL, "downstream fixture copy is absent"
    a, b = sha256_of(repo_fixture), sha256_of(copy)
    if a != b:
        return FAIL, f"copies differ cpp={a[:16]} downstream={b[:16]}"
    return OK, f"byte-identical sha256={a}"


REQUIRED_CLASSES = (
    "accepted-live", "client-sourced", "sample-as-live", "stale", "future-dated", "duplicate-key",
    "activity-en", "activity-es", "wrong-schema", "missing-field", "authority-outside-set",
    "zero-no-instants", "zero-equal-instants", "negative-elapsed", "empty-authority-set",
    "wrong-host", "elapsed-unmeasured", "numeric-instant", "activity-effect-only",
)
MIN_STRICTER = 4


def gate_coverage(fx) -> tuple[str, str]:
    classes = {c["class"] for c in fx["cases"]}
    missing = [k for k in REQUIRED_CLASSES if k not in classes]
    if missing:
        return FAIL, f"{len(missing)} required class(es) missing: {missing}"
    n = sum(1 for c in fx["cases"] if c["parity"] == "ts_stricter")
    if n < MIN_STRICTER:
        return FAIL, f"only {n} stricter-tagged case(s), need {MIN_STRICTER}"
    return OK, f"{len(REQUIRED_CLASSES)} required classes present, {n} stricter-tagged"


# --------------------------------------------------------------------------------------
# privacy: inputs, scans, positive controls
# --------------------------------------------------------------------------------------
PHASE_GLOB = ".planning/phases/03-orca-x-reference-slice-*"
SUMMARY_GLOB = "03-0?-SUMMARY.md"
DOWNSTREAM_PATH_RX = re.compile(
    r"src/(?:main|renderer|shared|preload)/|tests/e2e/|\b[\w.-]+\.tsx?\b")
MIN_NAME_LEN = 8
MIN_LINE_LEN = 40
MIN_LINE_WORDS = 3


def phase_dir(root: Path = _ROOT) -> Path | None:
    hits = sorted(root.glob(PHASE_GLOB))
    return hits[0] if hits else None


def gather_docs(pdir: Path, fixture: Path) -> dict[str, str]:
    """The text inputs both privacy scans cover: fixture, dispositions, evidence (when it
    exists) and every phase summary found by glob, so a new summary is inside by construction."""
    docs = {"fixture": fixture.read_text(encoding="utf-8")}
    for name in ("03-DISPOSITIONS.md", "03-EVIDENCE.md"):
        f = pdir / name
        if f.is_file():
            docs[name] = f.read_text(encoding="utf-8")
    for f in sorted(pdir.glob(SUMMARY_GLOB)):
        docs[f.name] = f.read_text(encoding="utf-8")
    return docs


def scan_private(docs: dict[str, str], names: dict[str, list[str]]) -> list[tuple[str, str]]:
    """Which documents carry a downstream path pattern, a real name or a changed-file name.
    Returns (document, kind) pairs only, never the matching text."""
    hits = []
    for doc, text in docs.items():
        low = text.lower()
        if DOWNSTREAM_PATH_RX.search(text):
            hits.append((doc, "path"))
        for kind, values in names.items():
            if any(v and v.lower() in low for v in values):
                hits.append((doc, kind))
    return hits


def scan_verbatim(docs: dict[str, str], lines: set[str]) -> list[str]:
    """Documents that contain a qualifying downstream source line verbatim (names only)."""
    return sorted(doc for doc, text in docs.items() if any(line in text for line in lines))


def _git(worktree: str, *args: str) -> str | None:
    try:
        p = subprocess.run(["git", "-C", worktree, "-c", "core.quotepath=off", *args],
                           capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout if p.returncode == 0 else None


def downstream_names(worktree: str, base: str | None) -> dict[str, list[str]] | None:
    """Real event name, authority id and changed-file basenames, read through the worktree
    path at run time and never written anywhere."""
    out: dict[str, list[str]] = {"name": [], "changed-file": []}
    verdict = Path(worktree) / ".planning/HFPE-REFERENCE-SLICE-RECEIPT-VERDICT.md"
    if verdict.is_file():
        for line in verdict.read_text(encoding="utf-8").splitlines():
            for key in ("RECEIPT_EVENT:", "CANDIDATE_AUTHORITY:"):
                if line.startswith(key):
                    out["name"].append(line.split(":", 1)[1].strip())
    if not out["name"]:
        return None
    if base:
        names = _git(worktree, "diff", "--name-only", base, "HEAD")
        if names is None:
            return None
        base_names = {Path(n).name for n in names.splitlines() if n.strip()}
        out["changed-file"] = sorted(n for n in base_names if len(n) >= MIN_NAME_LEN)
    return out


def qualifying_lines(worktree: str, base: str) -> set[str] | None:
    diff = _git(worktree, "diff", "-U0", "--no-color", base, "HEAD", "--", "src", "tests",
                f":(exclude){COPY_REL}")
    if diff is None:
        return None
    lines = set()
    for raw in diff.splitlines():
        if not raw.startswith("+") or raw.startswith("+++"):
            continue
        s = raw[1:].strip()
        if len(s) >= MIN_LINE_LEN and len(re.findall(r"\w+", s)) >= MIN_LINE_WORDS:
            lines.add(s)
    return lines


def gate_noprivate_paths(docs) -> tuple[str, str]:
    hits = [h for h in scan_private(docs, {}) if h[1] == "path"]
    if hits:
        return FAIL, f"{len(hits)} document(s) carry a downstream path pattern: {sorted({h[0] for h in hits})}"
    return OK, f"{len(docs)} document(s) scanned, none carries a downstream path pattern"


def gate_noprivate_names(docs, names) -> tuple[str, str]:
    if names is None:
        return UNKNOWN, "worktree (or its verdict file) not supplied: real names and changed files not scanned"
    hits = scan_private(docs, names)
    if hits:
        return FAIL, f"{len(hits)} hit(s): {sorted(set(hits))}"
    return OK, (f"{len(docs)} document(s) scanned for {len(names['name'])} real name(s) and "
                f"{len(names['changed-file'])} changed-file name(s), none found")


def gate_noverbatim(docs, lines) -> tuple[str, str]:
    if lines is None:
        return UNKNOWN, "worktree and base not supplied: no downstream diff to compare"
    hits = scan_verbatim(docs, lines)
    if hits:
        return FAIL, f"{len(hits)} document(s) repeat a downstream source line: {hits}"
    return OK, f"{len(docs)} document(s) vs {len(lines)} qualifying added line(s), no overlap"


def control_noprivate(names) -> tuple[str, str]:
    """The scan must detect each planted kind and pass a clean sample."""
    real = names or {"name": [], "changed-file": []}
    planted_name = (real["name"] or ["planted-real-name-9q"])[0]
    planted_file = (real["changed-file"] or ["planted-changed-file-9q.ts"])[0]
    scan_names = {"name": [planted_name], "changed-file": [planted_file]}
    clean = {"clean": "a clean sample about receipts and verdicts, nothing else"}
    probes = {
        "path": "see src/main/runtime/x for details",
        "name": f"the event {planted_name} was emitted",
        "changed-file": f"edited {planted_file} today",
    }
    for kind, text in probes.items():
        if (("planted", kind) not in scan_private({"planted": text}, scan_names)):
            return FAIL, f"planted {kind} was not detected"
    if scan_private(clean, scan_names):
        return FAIL, "a clean sample was flagged"
    return OK, "planted path, real name and changed-file name detected; clean sample passes"


def control_noverbatim() -> tuple[str, str]:
    planted = "this is a planted overlapping source line for the scan control"
    if scan_verbatim({"planted": f"x\n{planted}\ny"}, {planted}) != ["planted"]:
        return FAIL, "a planted overlapping line was not detected"
    if scan_verbatim({"clean": "nothing in common with it"}, {planted}):
        return FAIL, "a clean sample was flagged"
    return OK, "planted overlapping line detected; clean sample passes"


def gate_summaries(pdir: Path | None, final: bool) -> tuple[str, str]:
    if pdir is None:
        return FAIL, "phase directory not found"
    found = sorted(f.name for f in pdir.glob(SUMMARY_GLOB))
    if final:
        need = [f"03-0{i}-SUMMARY.md" for i in (1, 2, 3, 4)] + ["03-EVIDENCE.md"]
        absent = [n for n in need if not (pdir / n).is_file()]
        if absent:
            return FAIL, f"final run requires {absent}"
    return OK, f"{len(found)} phase summary file(s) scanned" + (" (final run)" if final else "")


# --------------------------------------------------------------------------------------
# planted corruptions: each runs the target gate over a damaged COPY and must see it go red
# --------------------------------------------------------------------------------------
def _copy(fx):
    return json.loads(json.dumps(fx))


def corruptions(fx, docs, pdir, fixture, names, lines):
    """Yield (id, expected gate, verdict-or-None-when-it-cannot-run, detail)."""
    # C1: wrong python_expected on one case
    bad = _copy(fx)
    bad["cases"][0]["python_expected"] = "rejected" if bad["cases"][0]["python_expected"] != "rejected" else "accepted"
    yield "C1", "V-OXRS-PYTHON-EXPECTED", gate_python_expected(bad)[0]
    # C2: the builder accepts what the verifier rejects
    bad = _copy(fx)
    victim = next(c for c in bad["cases"] if c["python_expected"] == "rejected")
    victim.update(ts_expected="accepted", ts_reason=None, parity="same")
    yield "C2", "V-OXRS-MONOTONE", gate_monotone(bad)[0]
    # C3: a required class removed
    bad = _copy(fx)
    bad["cases"] = [c for c in bad["cases"] if c["class"] != REQUIRED_CLASSES[3]]
    yield "C3", "V-OXRS-COVERAGE", gate_coverage(bad)[0]
    # C4: a downstream source path appended to a copy of the dispositions text
    bad_docs = dict(docs)
    bad_docs["03-DISPOSITIONS.md"] = docs.get("03-DISPOSITIONS.md", "") + "\nsee src/shared/example-planted.ts\n"
    yield "C4", "V-OXRS-NOPRIVATE", gate_noprivate_paths(bad_docs)[0]
    # C5: one real qualifying added line appended to a copy of the evidence text
    if lines:
        bad_docs = dict(docs)
        bad_docs["03-EVIDENCE.md"] = docs.get("03-EVIDENCE.md", "") + "\n" + sorted(lines)[0] + "\n"
        yield "C5", "V-OXRS-NO-VERBATIM", gate_noverbatim(bad_docs, lines)[0]
    else:
        yield "C5", "V-OXRS-NO-VERBATIM", None
    # C6: a real changed-file basename in a copy of a summary, read through the real input functions
    if names and names["changed-file"] and pdir is not None:
        with tempfile.TemporaryDirectory(prefix="oxrs-c6-") as tmp:
            copy_dir = Path(tmp) / "phase"
            shutil.copytree(pdir, copy_dir)
            target = copy_dir / "03-01-SUMMARY.md"
            target.write_text(target.read_text(encoding="utf-8") + "\nplanted " + names["changed-file"][0] + "\n",
                              encoding="utf-8")
            planted_docs = gather_docs(copy_dir, fixture)
            yield "C6", "V-OXRS-NOPRIVATE", gate_noprivate_names(planted_docs, names)[0]
    else:
        yield "C6", "V-OXRS-NOPRIVATE", None


def main() -> int:
    repo_fixture = _ROOT / FIXTURE_REL
    worktree = os.environ.get("HFPE_ORCAX_WORKTREE") or None
    if worktree and not Path(worktree).is_dir():
        worktree = None
    base = os.environ.get("HFPE_ORCAX_BASE") or None
    final = os.environ.get("HFPE_OXRS_FINAL") == "1"

    try:
        fx = load_fixture(repo_fixture)
    except Exception as exc:  # noqa: BLE001
        emit(FAIL, "V-OXRS-FIXTURE-SCHEMA", f"fixture unreadable ({type(exc).__name__})")
        fx = None
    schema_ok = False
    if fx is not None:
        verdict, ev = gate_schema(fx)
        emit(verdict, "V-OXRS-FIXTURE-SCHEMA", ev)
        schema_ok = verdict == OK
        if schema_ok:
            for gate, fn in (("V-OXRS-PYTHON-EXPECTED", gate_python_expected),
                             ("V-OXRS-MONOTONE", gate_monotone), ("V-OXRS-COVERAGE", gate_coverage)):
                v, e = fn(fx)
                emit(v, gate, e)
    v, e = gate_copy_identical(repo_fixture, worktree)
    emit(v, "V-OXRS-COPY-IDENTICAL", e)

    pdir = phase_dir()
    v, e = gate_summaries(pdir, final)
    emit(v, "V-OXRS-SUMMARIES", e)
    names = downstream_names(worktree, base) if worktree else None
    lines = qualifying_lines(worktree, base) if worktree and base else None
    docs = gather_docs(pdir, repo_fixture) if pdir is not None else {}
    if docs:
        v, e = control_noprivate(names)
        emit(v, "V-OXRS-NOPRIVATE-CONTROL", e)
        v, e = gate_noprivate_paths(docs)
        emit(v, "V-OXRS-NOPRIVATE", e)
        v, e = gate_noprivate_names(docs, names)
        emit(v, "V-OXRS-NOPRIVATE-NAMES", e)
        v, e = control_noverbatim()
        emit(v, "V-OXRS-NO-VERBATIM-CONTROL", e)
        # the gate script itself is scanned only here, because it must name the one copy path it reads
        v, e = gate_noverbatim({**docs, "gate-script": Path(__file__).read_text(encoding="utf-8")}, lines)
        emit(v, "V-OXRS-NO-VERBATIM", e)
    else:
        emit(FAIL, "V-OXRS-NOPRIVATE", "no privacy scan inputs found")

    if schema_ok and docs:
        for cid, gate, result in corruptions(fx, docs, pdir, repo_fixture, names, lines):
            if result is None:
                emit(UNKNOWN, f"V-OXRS-CORRUPTION-{cid}", f"needs the worktree and base: {gate} not shown able to fail")
            elif result == FAIL:
                emit(OK, f"V-OXRS-CORRUPTION-{cid}", f"MUTANT {cid}: RED observed gate={gate}")
            else:
                emit(FAIL, f"V-OXRS-CORRUPTION-{cid}", f"MUTANT {cid}: stayed {result} gate={gate} (the gate cannot fail)")

    total = sum(_COUNT.values())
    print(f"OXRS_PASS={_COUNT[OK]}/{total} FAIL={_COUNT[FAIL]} UNKNOWN={_COUNT[UNKNOWN]}")
    if _COUNT[FAIL]:
        return 1
    return 2 if _COUNT[UNKNOWN] else 0


if __name__ == "__main__":
    sys.exit(main())
