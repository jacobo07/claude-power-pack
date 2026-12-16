"""UAEF W2: the one adapter between CPP's mission machinery and the durable job store.

Call sites (gsd_mission, gsd_epoch, mission_binding, agent_carrier_run, background_verifier_run) wrap
these functions fail-open: a store error or CPP_DURABLE_JOB=off leaves their previous behaviour unchanged.
The functions themselves raise, so the gates see real errors.

Verdict semantics (03-CONTEXT D3):
  HOLD        a RUNNING job of the mission whose recorded process is still alive, or a current result
              the mission's consumer has not consumed. Stopping now would lose live work or its answer.
  CLEAR       nothing of the above. QUEUED obligations whose executor died are listed as `recoverable`:
              a successor runs them from the store, so they never hold the mission (a dead executor
              cannot stall it).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from . import procident
from .store import (CHECKPOINTABLE, EFFECTFUL_UNSAFE, FAILED, OUTCOME_UNKNOWN, PURE, QUEUED, RUNNING,
                    SUCCEEDED, DurableJobStore)

# Mutation hook for V-DJ-INT-MUT-LIVENESS: False makes every RUNNING job count as alive.
_CHECK_LIVENESS = True

OBLIGATION_KIND = "child_obligation"
CARRIER_KIND = "carrier_run"
VERIFIER_KIND = "background_verifier"
CARD_MAX = 5


def enabled() -> bool:
    """Kill switch: CPP_DURABLE_JOB=off restores the pre-UAEF behaviour at every call site."""
    return (os.environ.get("CPP_DURABLE_JOB") or "").strip().lower() not in ("off", "0", "false")


def consumer_for(mission_id: str) -> str:
    return f"mission:{mission_id}"


def resolve_db(db=None) -> Path | None:
    """Explicit path > CPP_DURABLE_JOB_DB > the mission state dir (GSD_LONG_RUN_STATE_DIR, which every
    mission test redirects to a temp dir) > the store default (~/.claude/state)."""
    if db:
        return Path(db)
    if os.environ.get("CPP_DURABLE_JOB_DB"):
        return Path(os.environ["CPP_DURABLE_JOB_DB"])
    sd = os.environ.get("GSD_LONG_RUN_STATE_DIR")
    return Path(sd) / "durable_jobs.sqlite3" if sd else None


def open_store(db=None) -> DurableJobStore:
    return DurableJobStore(resolve_db(db))


# ------------------------------------------------------------------------ obligations
def register_obligations(mission_id: str, obligations, store: DurableJobStore) -> list[str]:
    """Every outstanding child obligation becomes (or stays) a checkpointable job. Idempotent."""
    ids = []
    for o in obligations or []:
        oid = o.get("id")
        if not oid:
            continue
        payload = {"prompt_ref": o.get("prompt_ref"), "what": o.get("what"), "child_kind": o.get("kind"),
                   "obligation_state": o.get("state")}
        jid, _ = store.enqueue(mission_id, OBLIGATION_KIND, str(oid), "1", CHECKPOINTABLE,
                               payload=payload, actor="gsd_mission")
        ids.append(jid)
    return ids


# ------------------------------------------------------------------------ verdict
def _attempt_ident(store: DurableJobStore, job: dict):
    for a in store.attempts(job["job_id"]):
        if a.get("fence") == job.get("fence") and a.get("pid"):
            return procident.ProcIdent(int(a["pid"]), a.get("proc_created"), a.get("cmdline_sha256"))
    return None


def _alive(store: DurableJobStore, job: dict) -> bool:
    if not _CHECK_LIVENESS:
        return True
    return procident.is_alive(_attempt_ident(store, job))


def store_verdict(mission_id: str, store: DurableJobStore, consumer: str | None = None, *,
                  unconsumed_wait_s: float | None = None) -> dict:
    """`unconsumed_wait_s` bounds how long an unconsumed result may hold (the same bound the transcript
    verdict uses for a queued notification), so a successor that never acks cannot stall the mission.
    An older one is reported as `stale_unconsumed`, not dropped."""
    consumer = consumer or consumer_for(mission_id)
    running = [j for j in store.list(mission_id=mission_id, states=[RUNNING]) if _alive(store, j)]
    unconsumed = store.unconsumed(consumer, mission_id=mission_id)
    stale = []
    if unconsumed_wait_s is not None:
        now = store.clock()
        stale = [r for r in unconsumed if now - float(r["created_at"]) >= unconsumed_wait_s]
        unconsumed = [r for r in unconsumed if r not in stale]
    recoverable = [j for j in store.list(mission_id=mission_id, states=[QUEUED])
                   if j["kind"] == OBLIGATION_KIND]
    verdict = "HOLD" if running or unconsumed else "CLEAR"
    return {"verdict": verdict,
            "running": [j["job_id"] for j in running],
            "unconsumed": [r["result_id"] for r in unconsumed],
            "stale_unconsumed": [r["result_id"] for r in stale],
            "recoverable": [j["job_id"] for j in recoverable],
            "recoverable_keys": [j["idempotency_key"] for j in recoverable]}


# ------------------------------------------------------------------------ fail-open entry points
# Call sites in tools/ use only these. Each returns its neutral value plus the error text on any
# failure, so the caller records the error and keeps its pre-UAEF behaviour.
def safe_register(mission_id: str, obligations, db=None) -> dict:
    if not enabled():
        return {"registered": [], "disabled": True}
    try:
        with open_store(db) as st:
            return {"registered": register_obligations(mission_id, obligations, st)}
    except Exception as exc:  # noqa: BLE001 -- fail-open by contract (03-CONTEXT D1); error is returned
        return {"registered": [], "error": f"{exc.__class__.__name__}: {exc}"[:300]}


def safe_verdict(mission_id: str, db=None, *, unconsumed_wait_s: float | None = None) -> dict | None:
    if not enabled() or not mission_id:
        return None
    try:
        with open_store(db) as st:
            return store_verdict(mission_id, st, unconsumed_wait_s=unconsumed_wait_s)
    except Exception as exc:  # noqa: BLE001 -- fail-open by contract (03-CONTEXT D1); error is returned
        return {"verdict": "UNKNOWN", "error": f"{exc.__class__.__name__}: {exc}"[:300]}


def safe_card_lines(mission_id: str, db=None) -> list[str]:
    if not enabled() or not mission_id:
        return []
    try:
        with open_store(db) as st:
            return card_lines(mission_id, st)
    except Exception as exc:  # noqa: BLE001 -- fail-open by contract; the card says the store was unreadable
        return [f"DURABLE JOBS: store unreadable ({exc.__class__.__name__}: {str(exc)[:120]})"]


# ------------------------------------------------------------------------ card
def card_lines(mission_id: str, store: DurableJobStore, consumer: str | None = None) -> list[str]:
    consumer = consumer or consumer_for(mission_id)
    outstanding = store.list(mission_id=mission_id, states=[QUEUED, RUNNING])
    unconsumed = store.unconsumed(consumer, mission_id=mission_id)
    if not outstanding and not unconsumed:
        return []
    lines = [f"DURABLE JOBS (store {store.path}): {len(outstanding)} outstanding, {len(unconsumed)} result(s) unconsumed."]
    for j in outstanding[:CARD_MAX]:
        ref = (j.get("payload") or {}).get("prompt_ref")
        lines.append(f"  - {j['job_id'][:12]} {j['kind']} [{j['state']}, {j['job_class']}]"
                     + (f" prompt: {ref}" if ref else ""))
    for r in unconsumed[:CARD_MAX]:
        lines.append(f"  - result {r['result_id'][:12]} of {r['job_id'][:12]} sha {r['sha256'][:12]}"
                     f" ({'delivered' if r.get('delivered') else 'not delivered'})")
    lines.append(f"  Resume from the store alone: python -m modules.durable_job.integration resume "
                 f"--mission {mission_id} (claims the oldest recoverable job and prints its prompt_ref); "
                 f"inspect: python tools/job.py list --json")
    return lines


# ------------------------------------------------------------------------ fresh-agent resume
def resume_next(mission_id: str, store: DurableJobStore, worker: str) -> dict | None:
    """Claim the oldest recoverable obligation and record THIS process as its attempt."""
    for j in store.list(mission_id=mission_id, states=[QUEUED]):
        if j["kind"] != OBLIGATION_KIND:
            continue
        fence = store.claim(j["job_id"], worker)
        me = procident.identify(os.getpid())
        if me is not None:
            store.record_process(j["job_id"], fence, pid=me.pid, proc_created=me.created,
                                 cmdline_sha256=me.cmdline_sha256)
        return {"job_id": j["job_id"], "fence": fence, "payload": j.get("payload") or {},
                "idempotency_key": j["idempotency_key"]}
    return None


def complete(store: DurableJobStore, job_id: str, fence: int, body, *, mission_id: str,
             ok: bool = True, manifest: dict | None = None) -> str:
    """Record the result, land the job, and deliver it to the mission consumer (not consumed)."""
    rid = store.put_result(job_id, fence, body, manifest=manifest)
    store.finish(job_id, fence, SUCCEEDED if ok else FAILED)
    store.ack(rid, consumer_for(mission_id), "delivered")
    return rid


# ------------------------------------------------------------------------ carriers and verifier
def start_run(store: DurableJobStore, mission_id: str, kind: str, key: str, *, job_class: str,
              payload: dict | None = None, timeout_s: float | None = None) -> tuple[str, int]:
    """Register one run as a job and claim it for this process. A repeat key within the same
    input_version returns the existing job; a run is one attempt, so a fresh key per run is the norm."""
    jid, _ = store.enqueue(mission_id, kind, key, "1", job_class, payload=payload, timeout_s=timeout_s,
                           actor=kind)
    fence = store.claim(jid, f"{kind}:{os.getpid()}")
    me = procident.identify(os.getpid())
    if me is not None:
        store.record_process(jid, fence, pid=me.pid, proc_created=me.created, cmdline_sha256=me.cmdline_sha256)
    return jid, fence


def end_run(store: DurableJobStore, jid: str, fence: int, *, status: str, body=b"",
            manifest: dict | None = None) -> str:
    """status: 'ok' -> SUCCEEDED (with result), 'timeout' -> class timeout semantics, else FAILED."""
    if status == "ok":
        store.put_result(jid, fence, body, manifest=manifest)
        store.finish(jid, fence, SUCCEEDED)
        return SUCCEEDED
    if status == "timeout":
        return store.timeout(jid, fence)
    store.finish(jid, fence, FAILED, reason=str(status)[:200])
    return FAILED


__all__ = ["enabled", "consumer_for", "open_store", "register_obligations", "store_verdict", "card_lines",
           "resume_next", "complete", "start_run", "end_run", "OBLIGATION_KIND", "CARRIER_KIND",
           "VERIFIER_KIND", "CHECKPOINTABLE", "EFFECTFUL_UNSAFE", "PURE", "OUTCOME_UNKNOWN"]


def _main(argv=None) -> int:
    import argparse
    import json
    ap = argparse.ArgumentParser(prog="durable_job.integration")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("resume", help="claim the oldest recoverable obligation of a mission")
    r.add_argument("--mission", required=True)
    r.add_argument("--db")
    r.add_argument("--worker", default=f"resume:{os.getpid()}")
    v = sub.add_parser("verdict")
    v.add_argument("--mission", required=True)
    v.add_argument("--db")
    a = ap.parse_args(argv)
    with open_store(a.db) as st:
        out = resume_next(a.mission, st, a.worker) if a.cmd == "resume" else store_verdict(a.mission, st)
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
