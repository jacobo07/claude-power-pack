"""Execution adapter contract (UAEF W3, 04-CONTEXT D1/D7).

An adapter runs work somewhere (a local subprocess, a carrier, a remote API) and lands every outcome
through the fenced durable-job store. It never writes job rows directly: it goes through the store's
enqueue/claim and fenced verbs, so a stale attempt cannot overwrite a newer one.

Capabilities are detected, never assumed. A row is PASS only when the capability is usable here;
BLOCKED means a credential or spend authorization is missing; UNVERIFIED means the tool is absent.
BLOCKED is never counted as PASS.
"""
from __future__ import annotations

import abc
from dataclasses import dataclass, field

from modules.durable_job import integration

PASS, BLOCKED, UNVERIFIED = "PASS", "BLOCKED", "UNVERIFIED"
ROW_STATES = (PASS, BLOCKED, UNVERIFIED)


@dataclass(frozen=True)
class Capability:
    name: str
    row: str          # PASS (usable here) / BLOCKED (credential or spend) / UNVERIFIED (tool absent)
    detail: str = ""

    def __post_init__(self):
        if self.row not in ROW_STATES:
            raise ValueError(f"unknown row state {self.row!r}")

    @property
    def usable(self) -> bool:
        return self.row == PASS


def count_pass(rows) -> int:
    """Only PASS counts. A BLOCKED or UNVERIFIED row is reported, never added to the pass total."""
    return sum(1 for r in rows if getattr(r, "row", r) == PASS)


@dataclass
class Submission:
    job_id: str
    created: bool                 # False when an existing job of the same key was returned
    state: str
    detail: dict = field(default_factory=dict)


class Adapter(abc.ABC):
    """Contract: capabilities/submit are adapter-specific; poll/cancel/result read the store."""
    name = "base"

    def __init__(self, db=None):
        self.db = db

    def _store(self):
        return integration.open_store(self.db)

    @abc.abstractmethod
    def capabilities(self) -> list[Capability]:
        ...

    @abc.abstractmethod
    def submit(self, mission_id: str, key: str, spec: dict, *, job_class: str,
               timeout_s: float | None = None) -> Submission:
        ...

    def poll(self, job_id: str) -> str | None:
        st = self._store()
        try:
            job = st.get(job_id)
            return job["state"] if job else None
        finally:
            st.close()

    def cancel(self, job_id: str) -> str:
        """Records the cancel request. A running attempt confirms it (subclasses also stop the work)."""
        st = self._store()
        try:
            return st.request_cancel(job_id, actor=f"{self.name}:cancel", reason="adapter cancel")
        finally:
            st.close()

    def result(self, job_id: str) -> bytes | None:
        st = self._store()
        try:
            rows = st.results(job_id)
            return st.result_body(rows[-1]["result_id"]) if rows else None
        finally:
            st.close()


__all__ = ["PASS", "BLOCKED", "UNVERIFIED", "ROW_STATES", "Capability", "Submission", "Adapter", "count_pass"]
