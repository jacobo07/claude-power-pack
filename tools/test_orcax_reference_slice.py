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
import sys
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


def main() -> int:
    repo_fixture = _ROOT / FIXTURE_REL
    worktree = os.environ.get("HFPE_ORCAX_WORKTREE") or None
    if worktree and not Path(worktree).is_dir():
        worktree = None
    try:
        fx = load_fixture(repo_fixture)
    except Exception as exc:  # noqa: BLE001
        emit(FAIL, "V-OXRS-FIXTURE-SCHEMA", f"fixture unreadable ({type(exc).__name__})")
        fx = None
    if fx is not None:
        verdict, ev = gate_schema(fx)
        emit(verdict, "V-OXRS-FIXTURE-SCHEMA", ev)
        if verdict == OK:
            for gate, fn in (("V-OXRS-PYTHON-EXPECTED", gate_python_expected), ("V-OXRS-MONOTONE", gate_monotone)):
                v, e = fn(fx)
                emit(v, gate, e)
    v, e = gate_copy_identical(repo_fixture, worktree)
    emit(v, "V-OXRS-COPY-IDENTICAL", e)
    total = sum(_COUNT.values())
    print(f"OXRS_PASS={_COUNT[OK]}/{total} FAIL={_COUNT[FAIL]} UNKNOWN={_COUNT[UNKNOWN]}")
    if _COUNT[FAIL]:
        return 1
    return 2 if _COUNT[UNKNOWN] else 0


if __name__ == "__main__":
    sys.exit(main())
