"""uaef.job.v1 -- the frozen JSON contract of tools/job.py for Orca X (UAEF W5, 06-CONTEXT D4).

Every --json emission carries `schema_version`. The job shape (status, list items, results) is the
store's job dict plus the D4 keys `attempt`, `timestamps` and `result`; nothing the store already
emitted is removed or renamed, so older readers keep working. The shape is pinned by
`job_v1.schema.json` and `tools/test_durable_job_contract.py` (V-DJ-CONTRACT-*).
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from modules.durable_job.store import CANCELLED, TERMINAL

SCHEMA_VERSION = "uaef.job.v1"
SCHEMA_PATH = Path(__file__).resolve().parent / "job_v1.schema.json"


@lru_cache(maxsize=1)
def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_bytes().decode("utf-8"))


def job_view(st, job: dict) -> dict:
    """A new dict: the store job dict plus attempt, timestamps and a result summary."""
    view = dict(job)
    view["attempt"] = int(job.get("attempts") or 0)
    view["timestamps"] = {"created_at": job["created_at"], "updated_at": job["updated_at"]}
    rows = st.results(job["job_id"])
    latest = rows[-1] if rows else None
    view["result"] = {
        "count": len(rows),
        "latest": None if latest is None else {k: latest[k] for k in ("result_id", "sha256", "status", "created_at")},
    }
    return view


def cancel_view(job_id: str, state_before: str, state_after: str) -> dict:
    """`requested` never means done: a running job is only flagged until its attempt confirms."""
    if state_before in TERMINAL:
        outcome = "already_terminal"
    elif state_after == CANCELLED:
        outcome = "cancelled"
    else:
        outcome = "requested"
    return {"job_id": job_id, "outcome": outcome, "state": state_after}


def error_view(code: str, message: str) -> dict:
    """Class and message only: no argv, no DB path, no traceback (T-06-03)."""
    return {"schema_version": SCHEMA_VERSION, "error": {"code": code, "message": message}}


__all__ = ["SCHEMA_VERSION", "SCHEMA_PATH", "load_schema", "job_view", "cancel_view", "error_view"]
