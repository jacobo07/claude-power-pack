"""V-DJ-CONTRACT-* gates (UAEF W5, plan 06-01): the uaef.job.v1 JSON contract of tools/job.py for Orca X.

Every contract verb (status, list, cancel, results and their error paths) runs as a real subprocess of
tools/job.py against a temp DB, and its stdout is validated against the checked-in schema. Jobs are seeded
in-process through the public store verbs, because `job.py run` refuses on a host under the RAM floor.
Negative controls must turn validation red: a contract test that cannot fail proves nothing.
Run from the repo root: python tools/test_durable_job_contract.py
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="dj_contract_"))
DB = str(TMP / "jobs.db")
os.environ["CPP_DURABLE_JOB_DB"] = DB
os.environ.pop("CPP_DURABLE_JOB", None)

from modules.durable_job import contract  # noqa: E402
from modules.durable_job.contract.checker import validate  # noqa: E402
from modules.durable_job.store import JOB_CLASSES, STATES, SUCCEEDED, DurableJobStore  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
import job as job_cli  # noqa: E402

JOB_PY = str(ROOT / "tools" / "job.py")
D4_KEYS = {"job_id", "mission_id", "kind", "state", "job_class", "attempt", "fence", "timestamps",
           "cancel_requested", "result"}
RESULTS: list[tuple[str, bool, str]] = []
_seq = [0]


def gate(name):
    def deco(fn):
        try:
            detail = fn() or ""
            RESULTS.append((name, True, str(detail)))
        except Exception as exc:  # noqa: BLE001 -- a gate reports, it does not crash the run
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def run_verb(*args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    p = subprocess.run([sys.executable, JOB_PY, "--db", DB, *args], capture_output=True, text=True,
                       timeout=60, env=env, cwd=str(ROOT))
    try:
        parsed = json.loads(p.stdout) if p.stdout.strip() else None
    except json.JSONDecodeError:
        parsed = None
    return p.returncode, parsed, p.stdout


def seed(state: str = "QUEUED", job_class: str = "pure") -> str:
    """A job in the asked state, through the public store verbs only."""
    _seq[0] += 1
    with DurableJobStore(DB) as st:
        jid, _ = st.enqueue("m-contract", "k", f"key-{_seq[0]}", "v1", job_class,
                            payload={"argv": ["python", "-c", "print(1)"]})
        if state in ("RUNNING", SUCCEEDED):
            fence = st.claim(jid, "contract-test", lease_s=600)
            if state == SUCCEEDED:
                st.put_result(jid, fence, b"hello\n", manifest={"seeded": True})
                st.finish(jid, fence, SUCCEEDED, reason="seeded")
    return jid


def clean(obj, def_name):
    problems = validate(obj, def_name)
    assert problems == [], f"{def_name} invalid: {problems[:3]}"


def must_fail(obj, def_name, key):
    problems = validate(obj, def_name)
    assert problems, f"mutant accepted by the checker ({def_name})"
    assert any(key in p for p in problems), f"problems do not name {key!r}: {problems[:3]}"
    return problems[0]


UNKNOWN = "0" * 32


# ------------------------------------------------------------------------------------ tracer
@gate("V-DJ-CONTRACT-TRACER")
def _():
    jid = seed()
    rc, out, raw = run_verb("status", jid, "--json")
    assert rc == 0, f"rc {rc}: {raw[:200]}"
    assert out["schema_version"] == "uaef.job.v1", out.get("schema_version")
    clean(out, "status")
    assert D4_KEYS <= set(out), D4_KEYS - set(out)
    return f"status --json valid, {len(out)} keys"


@gate("V-DJ-CONTRACT-ERROR-STATUS")
def _():
    rc, out, raw = run_verb("status", UNKNOWN, "--json")
    assert rc != 0, "unknown id exited 0"
    assert out is not None, f"stdout is not JSON: {raw[:120]!r}"
    clean(out, "error")
    return f"rc {rc}, error.code {out['error']['code']}"


# ------------------------------------------------------------------------------ expansion
@gate("V-DJ-CONTRACT-LIST")
def _():
    a, b = seed(), seed()
    rc, out, raw = run_verb("list", "--mission", "m-contract", "--json")
    assert rc == 0, raw[:200]
    clean(out, "list")
    ids = {j["job_id"] for j in out["jobs"]}
    assert {a, b} <= ids, "seeded jobs missing from list"
    for j in out["jobs"]:
        clean(j, "job")
    return f"{len(out['jobs'])} jobs, each a valid job"


@gate("V-DJ-CONTRACT-CANCEL")
def _():
    seen = {}
    for state, want_outcome, want_state in (("QUEUED", "cancelled", "CANCELLED"),
                                           ("RUNNING", "requested", "RUNNING"),
                                           (SUCCEEDED, "already_terminal", SUCCEEDED)):
        jid = seed(state)
        rc, out, raw = run_verb("cancel", jid, "--json")
        assert rc == 0, raw[:200]
        clean(out, "cancel")
        assert (out["outcome"], out["state"]) == (want_outcome, want_state), (state, out)
        seen[state] = out["outcome"]
    return seen


@gate("V-DJ-CONTRACT-RESULTS")
def _():
    jid = seed(SUCCEEDED)
    rc, out, raw = run_verb("results", jid, "--json")
    assert rc == 0, raw[:200]
    clean(out, "results")
    assert out["result"]["count"] == 1 and out["result"]["latest"]["status"] == "CURRENT", out["result"]
    r0 = out["results"][0]
    assert {"result_id", "sha256", "status", "acks"} <= set(r0), set(r0)
    return f"count 1, latest {out['result']['latest']['result_id'][:8]}"


@gate("V-DJ-CONTRACT-ERROR-RESULTS")
def _():
    rc, out, raw = run_verb("results", UNKNOWN, "--json")
    assert rc != 0 and out is not None, (rc, raw[:120])
    clean(out, "error")
    return f"rc {rc}"


@gate("V-DJ-CONTRACT-ERROR-CANCEL")
def _():
    rc, out, raw = run_verb("cancel", UNKNOWN, "--json")
    assert rc != 0 and out is not None, (rc, raw[:120])
    clean(out, "error")
    return f"rc {rc}"


@gate("V-DJ-CONTRACT-SCHEMA-PINS-D4")
def _():
    defs = contract.load_schema()["$defs"]
    assert set(defs["job"]["required"]) == D4_KEYS, set(defs["job"]["required"]) ^ D4_KEYS
    assert set(defs["cancel"]["required"]) == {"schema_version", "job_id", "outcome", "state"}
    return "job.required == D4; cancel.required pinned"


@gate("V-DJ-CONTRACT-STATE-ENUM-SYNC")
def _():
    props = contract.load_schema()["$defs"]["job"]["properties"]
    assert props["state"]["enum"] == list(STATES), "schema state enum drifted from store.STATES"
    assert props["job_class"]["enum"] == list(JOB_CLASSES), "schema job_class enum drifted"
    return f"{len(STATES)} states, {len(JOB_CLASSES)} classes"


@gate("V-DJ-CONTRACT-ADDITIVE-OK")
def _():
    _, out, _ = run_verb("status", seed(), "--json")
    out["orca_note"] = "a key added by a newer emitter"
    clean(out, "status")
    return "added key accepted"


# ------------------------------------------------------------------------- negative controls
@gate("V-DJ-CONTRACT-MUT-DROP-KEY")
def _():
    _, out, _ = run_verb("status", seed(), "--json")
    del out["fence"]
    return must_fail(out, "status", "fence")


@gate("V-DJ-CONTRACT-MUT-RENAME-STATE")
def _():
    _, out, _ = run_verb("status", seed(), "--json")
    out["status"] = out.pop("state")
    first = must_fail(out, "status", "state")
    _, lst, _ = run_verb("list", "--json")
    lst = copy.deepcopy(lst)
    lst["jobs"][0]["status"] = lst["jobs"][0].pop("state")
    must_fail(lst, "list", "state")
    return first


@gate("V-DJ-CONTRACT-MUT-TYPE")
def _():
    _, out, _ = run_verb("status", seed(), "--json")
    a = dict(out, fence=str(out["fence"]))
    first = must_fail(a, "status", "fence")
    b = dict(out, cancel_requested=1)
    must_fail(b, "status", "cancel_requested")
    return first


@gate("V-DJ-CONTRACT-MUT-EMITTER")
def _():
    jid = seed()
    real = contract.job_view

    def broken(st, job):
        v = real(st, job)
        v.pop("state", None)
        return v

    contract.job_view = broken
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = job_cli.main(["--db", DB, "status", jid, "--json"])
    finally:
        contract.job_view = real
    assert rc == 0, rc
    return must_fail(json.loads(buf.getvalue()), "status", "state")


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed}/{len(RESULTS)} V-DJ-CONTRACT gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
