"""Carrier adapter (UAEF W3, 04-CONTEXT D3).

A thin adapter over `tools/agent_carrier_run.run`. That function has registered its own `carrier_run`
durable job since 03-02, so this adapter never enqueues: it runs the carrier and then finds the one job
the run registered. Two registrations would be two jobs for one run.

Usable only where `claude` is on PATH; elsewhere the capability row is UNVERIFIED.
"""
from __future__ import annotations

import shutil

from modules.durable_job import integration
from modules.durable_job.adapters.base import PASS, UNVERIFIED, Adapter, Capability, Submission


def _default_run(spec_id: str, mission: str, **kw):
    from tools import agent_carrier_run
    return agent_carrier_run.run(spec_id, mission, **kw)


class CarrierAdapter(Adapter):
    name = "carrier"

    def __init__(self, db=None, *, run_fn=None, which=shutil.which):
        super().__init__(db)
        self._run = run_fn or _default_run
        self._which = which

    def capabilities(self) -> list[Capability]:
        path = self._which("claude")
        if path:
            return [Capability("claude_cli", PASS, path)]
        return [Capability("claude_cli", UNVERIFIED, "claude not on PATH")]

    def _carrier_jobs(self, mission_id: str) -> set[str]:
        st = self._store()
        try:
            return {j["job_id"] for j in st.list(mission_id=mission_id) if j["kind"] == integration.CARRIER_KIND}
        finally:
            st.close()

    def submit(self, mission_id: str, key: str, spec: dict, *, job_class: str = integration.EFFECTFUL_UNSAFE,
               timeout_s: float | None = None) -> Submission:
        if job_class != integration.EFFECTFUL_UNSAFE:
            raise ValueError("a carrier run spends tokens and may write: its class is effectful-unsafe")
        before = self._carrier_jobs(mission_id)
        kw = dict(spec.get("kwargs") or {})
        if timeout_s is not None:
            kw["timeout"] = int(timeout_s)
        rec = self._run(spec["spec_id"], mission_id, **kw)
        new = sorted(self._carrier_jobs(mission_id) - before)
        detail = {"caller_key": key, "status": (rec or {}).get("status"), "registered": len(new)}
        if len(new) != 1:
            # 0: durable jobs off or registration failed (fail-open in the carrier); >1: a second writer.
            return Submission("", False, "UNREGISTERED", detail)
        return Submission(new[0], True, self.poll(new[0]), detail)


__all__ = ["CarrierAdapter"]
