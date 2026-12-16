"""Local subprocess adapter (UAEF W3, 04-CONTEXT D2).

The child gets its own process group, and the CHILD's identity (pid, creation time, cmdline sha256) is
recorded on the attempt, so recovery can tell the worker from a recycled pid. On timeout or cancel the
whole tree is killed and the job lands by class: OUTCOME_UNKNOWN for effectful work (the effect may
have happened), FAILED for pure work. Exit 0 lands SUCCEEDED with stdout as the result.
"""
from __future__ import annotations

import os
import subprocess
import threading

from modules.durable_job import procident
from modules.durable_job.adapters.base import PASS, Adapter, Capability, Submission

KIND = "local_run"


class LocalAdapter(Adapter):
    name = "local"

    def __init__(self, db=None):
        super().__init__(db)
        self._live: dict[str, tuple] = {}   # job_id -> (Popen, ProcIdent | None)
        self._lock = threading.Lock()

    def capabilities(self) -> list[Capability]:
        return [Capability("subprocess", PASS, "process group + kill_tree" if procident.psutil else
                           "no psutil: identity unknown, kill falls back to Popen.kill")]

    def submit(self, mission_id: str, key: str, spec: dict, *, job_class: str,
               timeout_s: float | None = None, wait: bool = True) -> Submission:
        argv = [str(a) for a in spec["argv"]]
        st = self._store()
        try:
            jid, created = st.enqueue(mission_id, KIND, key, "1", job_class, payload={"argv": argv},
                                      timeout_s=timeout_s, actor=KIND)
            if not created:  # a repeat key is the same job, never a second run
                return Submission(jid, False, st.get(jid)["state"])
            fence = st.claim(jid, f"{KIND}:{os.getpid()}")
            try:
                proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=spec.get("cwd"),
                                        **procident.popen_group_kwargs())
            except OSError as exc:  # nothing started: the claimed job must not stay RUNNING
                reason = f"not started: {type(exc).__name__}: {exc}"[:200]
                st.finish(jid, fence, "FAILED", reason=reason)
                return Submission(jid, True, "FAILED", {"error": reason})
            ident = procident.identify(proc.pid)
            if ident is not None:
                st.record_process(jid, fence, pid=ident.pid, proc_created=ident.created,
                                  cmdline_sha256=ident.cmdline_sha256)
        finally:
            st.close()
        rss = procident.PeakRss.begin(ident)  # W6 D5: daemon sampler; landing and kill semantics unchanged
        with self._lock:
            self._live[jid] = (proc, ident)
        if wait:
            state, detail = self._land(jid, fence, proc, ident, timeout_s, rss)
            return Submission(jid, True, state, detail)
        threading.Thread(target=self._land, args=(jid, fence, proc, ident, timeout_s, rss), daemon=True).start()
        return Submission(jid, True, "RUNNING", {"pid": proc.pid})

    def _land(self, jid, fence, proc, ident, timeout_s, rss=None):
        detail: dict = {}
        try:
            out, err = proc.communicate(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
            detail["kill"] = self._kill(proc, ident)
            out, err = proc.communicate()
        peak = rss.stop() if rss is not None else None
        detail["peak_rss_mb"] = peak
        st = self._store()
        try:
            st.record_peak_rss(jid, fence, peak)  # before any terminal verb: the attempt must still hold the job
            cancelled = bool(st.get(jid)["cancel_requested"])
            if timed_out or cancelled:
                state = st.timeout(jid, fence, reason="cancelled" if cancelled else "timeout")
            elif proc.returncode == 0:
                st.put_result(jid, fence, out or b"", manifest={"argv_sha256": ident.cmdline_sha256 if ident else None,
                                                                "exit": 0})
                st.finish(jid, fence, "SUCCEEDED")
                state = "SUCCEEDED"
            else:
                st.finish(jid, fence, "FAILED", reason=f"exit {proc.returncode}: "
                          + (err or b"").decode("utf-8", "replace")[-160:])
                state = "FAILED"
        finally:
            st.close()
            with self._lock:
                self._live.pop(jid, None)
        detail.update(exit=proc.returncode, timed_out=timed_out)
        return state, detail

    @staticmethod
    def _kill(proc, ident) -> dict:
        if ident is not None:
            return procident.kill_tree(ident)
        proc.kill()
        return {"killed": True, "reason": "Popen.kill (no recorded identity)", "pids": [proc.pid]}

    def cancel(self, job_id: str) -> str:
        state = super().cancel(job_id)
        with self._lock:
            live = self._live.get(job_id)
        if live is not None:
            self._kill(*live)  # the landing thread sees cancel_requested and lands by class
        return state


__all__ = ["LocalAdapter", "KIND"]
