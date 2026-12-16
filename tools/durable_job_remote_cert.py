#!/usr/bin/env python
"""durable_job_remote_cert.py -- live certification of the remote (GEX44) durable-job adapter (UAEF W5, plan 06-03).

One harmless hash job goes end to end through the fenced store, and one sleep job proves an identity-checked
cancel. Then both job dirs must be gone. The row is computed here from fixed criteria, never typed by hand:

  PASS        the probe reached the host, the hash job SUCCEEDED with result sha == local == remote == expected
              and was acked delivered then consumed, the cancel job's single kill matched identity and its process
              is gone, and both job dirs were cleaned.
  UNVERIFIED  the probe did not reach the host (reason = probe class), or a criterion failed for an environment
              cause on the host (no python3, /proc unreadable, the link dropped mid-run).
  FAIL        the host was reachable and the adapter misbehaved: a defect to fix in remote.py, not a row to record.

Scope (06-CONTEXT D1/D3): only `ssh` to the configured alias is spawned; it writes only under ~/<root>/<job_id>/;
it uses no dispatcher, mission or Dolphin slot; and it kills only the process it started.
Offline gates: tools/test_durable_job_remote.py V-DJ-REMOTE-CERT-*.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from modules.durable_job.adapters.base import PASS, count_pass  # noqa: E402
from modules.durable_job.adapters.remote import (  # noqa: E402
    RemoteAdapter, RemoteConfig, RemoteLinkError, RemoteOps, SshOps, job_dir,
)
from modules.durable_job.store import CANCELLED, RUNNING, SUCCEEDED, DurableJobStore  # noqa: E402

SCHEMA = "uaef.remote-live/1"
DEFAULT_OUT = (REPO / ".planning" / "phases" / "06-w5-remote-gex44-adapter-and-orca-x-json-contract"
               / "06-remote-live.json")
EXIT_PASS, EXIT_FAIL, EXIT_UNVERIFIED = 0, 1, 2
CONSUMER = "uaef-w5-cert"
MISSION = "uaef-w5-cert"
HASH_SEED = b"uaef-w5-live"
HASH_ARGV = ["python3", "-c", "import hashlib;print(hashlib.sha256(b'uaef-w5-live').hexdigest())"]
SLEEP_ARGV = ["python3", "-c", "import time;time.sleep(120)"]
HASH_TIMEOUT_S, SLEEP_TIMEOUT_S = 120, 300
AUTHORITY = ("campaign plan vault/plans/uaef-campaign-20261210.md line 102 (remote certified live only if the gex44 "
             "runner is reachable); 06-CONTEXT D3; Owner memory feedback-gex44-ssh-rule090-not-a-blocker; "
             "modules.autonomy_gate classify -> AGENT, reversibility A (STATE epoch 13)")


def expected_stdout() -> bytes:
    return (hashlib.sha256(HASH_SEED).hexdigest() + "\n").encode("ascii")


# Landing reasons the adapter writes when the ssh transport, not the job, failed (remote.py RemoteLinkError
# messages and the wait loop's link-loss note). A run with one of these is not a valid certification attempt:
# the row is UNVERIFIED (environment), never FAIL. Live cert run 2 (2026-12-11) was recorded FAIL for this.
LINK_MARKERS = ("RemoteLinkError", "link lost", "ssh rc 255", "ssh call exceeded")
# Mutation-drill switch (tests only; drill V-DJ-REMOTE-MUT-CERT-LINK-ATTRIBUTION). False restores the pre-W7 order:
# any link failure -> UNVERIFIED first, even when the OTHER job failed for real (06-VERIFICATION W3).
_ATTRIBUTE_LINK_PER_JOB = True


def landing_reason(db: str, jid: str) -> str:
    """The reason of the job's last state change, or its last progress note while it is still RUNNING."""
    with DurableJobStore(db) as st:
        job = st.get(jid)
        if job and job["state"] == RUNNING:
            row = st.con.execute("SELECT note FROM progress WHERE job_id=? ORDER BY rowid DESC LIMIT 1",
                                 (jid,)).fetchone()
            return (row["note"] if row else "") or ""
        moves = [e for e in st.events(jid) if e["from_state"] != e["to_state"]]
        return (moves[-1]["reason"] or "") if moves else ""


def is_link_failure(reason: str) -> bool:
    return any(m in (reason or "") for m in LINK_MARKERS)


class RecordingOps(RemoteOps):
    """Delegates to the real (or fake) ops and records what the certification must report: the probe answer,
    every op name, and each kill_group call with its result."""

    def __init__(self, inner: RemoteOps):
        self.inner = inner
        self.config = inner.config
        self.calls: list[str] = []
        self.kills: list[dict] = []
        self.last_probe: dict | None = None

    @property
    def spawned(self) -> list[str]:
        return sorted(set(getattr(self.inner, "spawned", []) or []))

    def probe(self) -> dict:
        self.calls.append("probe")
        self.last_probe = self.inner.probe()
        return self.last_probe

    def launch(self, jdir, argv) -> dict:
        self.calls.append("launch")
        return self.inner.launch(jdir, argv)

    def read_state(self, jdir, pid) -> dict:
        self.calls.append("read_state")
        return self.inner.read_state(jdir, pid)

    def fetch(self, jdir, name, max_bytes) -> bytes:
        self.calls.append("fetch")
        return self.inner.fetch(jdir, name, max_bytes)

    def kill_group(self, pgid, pid, expected_start_ticks) -> dict:
        self.calls.append("kill_group")
        res = self.inner.kill_group(pgid, pid, expected_start_ticks)
        self.kills.append({"pgid": pgid, "pid": pid, "expected_start_ticks": expected_start_ticks, **res})
        return res

    def cleanup(self, jdir) -> bool:
        self.calls.append("cleanup")
        return self.inner.cleanup(jdir)

    def facts(self) -> dict:
        self.calls.append("facts")
        return self.inner.facts()


def build(inner: RemoteOps, db: str) -> tuple[RemoteAdapter, RecordingOps]:
    ops = RecordingOps(inner)
    return RemoteAdapter(db=db, ops=ops, config=inner.config), ops


def _scrub(obj, homes: list[str]):
    homes = sorted({h for h in homes if h and len(h) > 2}, key=len, reverse=True)
    if isinstance(obj, str):
        for h in homes:
            obj = obj.replace(h, "~")
        return obj
    if isinstance(obj, dict):
        return {k: _scrub(v, homes) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_scrub(v, homes) for v in obj]
    return obj


def _ms(clock, t0) -> int:
    return int(round((clock() - t0) * 1000))


def _env_cause(facts: dict) -> str | None:
    py = str(facts.get("python") or "")
    if "Python 3" not in py:
        return f"environment: python3 not usable on host ({py[:80] or 'no answer'})"
    if str(facts.get("proc_stat")) == "0":
        return "environment: /proc unreadable on host"
    return None


def _hash_job(adapter: RemoteAdapter, clock, tag: str) -> tuple[dict, list[str]]:
    exp_out = expected_stdout()
    block = {"expected_sha256": hashlib.sha256(exp_out).hexdigest()}
    failures = []
    t0 = clock()
    sub = adapter.submit(MISSION, f"hash-{tag}", {"argv": HASH_ARGV}, job_class="pure", timeout_s=HASH_TIMEOUT_S)
    block["timings_ms"] = {"submit_to_terminal": _ms(clock, t0)}
    block.update(job_id=sub.job_id, state=sub.state, reason=landing_reason(adapter.db, sub.job_id))
    with DurableJobStore(adapter.db) as st:
        rows = st.results(sub.job_id)
        att = st.attempts(sub.job_id)
        block["job_dir"] = job_dir(adapter.config.root, sub.job_id, att[-1]["fence"]) if att else None
        if sub.state != SUCCEEDED or not rows:
            failures.append(f"hash job {sub.state}, {len(rows)} result(s)")
            block.update(local_sha256=None, remote_sha256=None, result_id=None, acks=[])
            return block, failures
        r = rows[-1]
        man = r["manifest"]
        body_sha = hashlib.sha256(st.result_body(r["result_id"]) or b"").hexdigest()
        block.update(local_sha256=man.get("local_sha256"), remote_sha256=man.get("remote_sha256"),
                     result_sha256=body_sha, result_id=r["result_id"])
        if not (body_sha == man.get("local_sha256") == man.get("remote_sha256") == block["expected_sha256"]):
            failures.append("hash job sha256 mismatch against the expected value")
        st.ack(r["result_id"], CONSUMER, "delivered")
        st.ack(r["result_id"], CONSUMER, "consumed")
        acks = [a["kind"] for a in st.acks(r["result_id"]) if a["consumer_id"] == CONSUMER]
        block["acks"] = acks
        if acks != ["delivered", "consumed"]:
            failures.append(f"hash job acks {acks}")
    return block, failures


def _cancel_job(adapter: RemoteAdapter, ops: RecordingOps, clock, tag: str) -> tuple[dict, list[str]]:
    failures = []
    kills_before = len(ops.kills)
    sub = adapter.submit(MISSION, f"cancel-{tag}", {"argv": SLEEP_ARGV}, job_class="pure",
                         timeout_s=SLEEP_TIMEOUT_S, wait=False)
    block = {"job_id": sub.job_id, "state": sub.state}
    with DurableJobStore(adapter.db) as st:
        atts = st.attempts(sub.job_id)
    if atts:   # known even when the launch failed: the cleanup check then records whether a dir was left behind
        block["job_dir"] = job_dir(adapter.config.root, sub.job_id, atts[-1]["fence"])
    if sub.state != RUNNING:
        block["reason"] = landing_reason(adapter.db, sub.job_id)
        failures.append(f"cancel job did not start: {sub.state} {sub.detail}")
        block.update(kill={"killed": False, "identity_match": False, "reason": "not started"}, gone_after=None,
                     timings_ms={})
        return block, failures
    att = atts[-1]
    pid, ticks, fence = att.get("pid"), att.get("proc_created"), att["fence"]
    if pid is None or ticks is None:
        failures.append("cancel job attempt has no recorded remote identity")
    t0 = clock()
    adapter.cancel(sub.job_id)
    state, _ = adapter.wait(sub.job_id)
    block["timings_ms"] = {"cancel_to_terminal": _ms(clock, t0)}
    block["state"] = state
    block["reason"] = landing_reason(adapter.db, sub.job_id)
    jdir = job_dir(adapter.config.root, sub.job_id, fence)
    block["job_dir"] = jdir
    kills = ops.kills[kills_before:]
    k = kills[0] if kills else {}
    identity = bool(k.get("killed")) and k.get("reason") in ("term", "kill") and ticks is not None \
        and int(k.get("expected_start_ticks", -1)) == int(ticks)
    block["kill"] = {"killed": bool(k.get("killed")), "identity_match": identity, "reason": k.get("reason", ""),
                     "calls": len(kills)}
    gone = ops.read_state(jdir, int(pid)).get("live_start_ticks") is None if pid is not None else None
    block["gone_after"] = gone
    if len(kills) != 1:
        failures.append(f"cancel job: {len(kills)} kill_group call(s), expected exactly 1")
    if not identity:
        failures.append(f"cancel job: kill did not match identity ({k.get('reason')!r})")
    if state != CANCELLED:
        failures.append(f"cancel job landed {state}")
    if gone is not True:
        failures.append("cancel job: process still live after the kill")
    return block, failures


def certify(adapter: RemoteAdapter, ops: RecordingOps, *, clock=time.monotonic) -> dict:
    """Run the live certification and return the evidence dict (unscrubbed; write_evidence scrubs it).

    Link attribution is per job (W7 D0, 06-VERIFICATION W3): a job's failures are explained only by a link marker
    on that SAME job, so a link failure on the cancel job can never turn a real hash-job failure into UNVERIFIED."""
    tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    ev = {"schema": SCHEMA, "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
          "host_alias": adapter.config.host, "authority": AUTHORITY, "store": "temp", "host_facts": {},
          "hash_job": {}, "cancel_job": {}, "cleanup": {"confirmed": False, "dirs": []}, "timings_ms": {}}
    t0 = clock()
    caps = adapter.capabilities()
    pr = ops.last_probe or {}
    ev["probe"] = {"rc": pr.get("rc"), "class": pr.get("cls"), "ms": _ms(clock, t0),
                   "stderr_head": str(pr.get("stderr") or "").strip()[:200], "capability": caps[0].row,
                   "count_pass": count_pass(caps)}
    ev["timings_ms"]["probe"] = ev["probe"]["ms"]
    if caps[0].row != PASS:
        return _finish(ev, ops, "UNVERIFIED", f"probe {pr.get('cls')}: remote_exec {caps[0].row}")
    failures: list[str] = []
    try:
        ev["host_facts"] = dict(ops.facts())
        env = _env_cause(ev["host_facts"])
        if env:
            return _finish(ev, ops, "UNVERIFIED", env)
        ev["hash_job"], f1 = _hash_job(adapter, clock, tag)
        ev["cancel_job"], f2 = _cancel_job(adapter, ops, clock, tag)
        failures += f1 + f2
        per_job = {"hash_job": list(f1), "cancel_job": list(f2)}   # kept apart: attribution is per job
        dirs = [d for d in (ev["hash_job"].get("job_dir"), ev["cancel_job"].get("job_dir")) if d]
        checks = []
        for d in dirs:
            checks.append({"dir": d, "exists": bool(ops.read_state(d, 0).get("dir_exists"))})
        confirmed = len(dirs) == 2 and not any(c["exists"] for c in checks)
        ev["cleanup"] = {"confirmed": confirmed, "dirs": checks}
        if not confirmed:
            failures.append(f"cleanup not confirmed: {checks}")
            left = {c["dir"] for c in checks if c["exists"]}
            for name in per_job:   # a cleanup failure belongs to the job whose dir is still there (or never named)
                d = ev[name].get("job_dir")
                if not d:
                    per_job[name].append(f"cleanup not confirmed: {name} recorded no job_dir")
                elif d in left:
                    per_job[name].append(f"cleanup not confirmed: {name} dir {d} still exists")
    except RemoteLinkError as exc:
        return _finish(ev, ops, "UNVERIFIED", f"environment: ssh link lost during certification: {exc}"[:200])
    link_jobs = [name for name in ("hash_job", "cancel_job") if is_link_failure(ev[name].get("reason", ""))]
    link = [f"{name}: {ev[name].get('reason')}" for name in link_jobs]
    if _ATTRIBUTE_LINK_PER_JOB:
        unexplained = [f for name, fs in per_job.items() if name not in link_jobs for f in fs]
        if unexplained:   # a real failure on a job whose own transport held: the link elsewhere cannot hide it
            return _finish(ev, ops, "FAIL", "; ".join(unexplained)[:400])
    if link:   # the transport failed, so this run says nothing about the adapter: environment, not FAIL
        return _finish(ev, ops, "UNVERIFIED", ("environment: ssh link failed during certification: "
                                               + "; ".join(link))[:400])
    if failures:
        return _finish(ev, ops, "FAIL", "; ".join(failures)[:400])
    return _finish(ev, ops, "PASS", "all criteria held: hash, ack, identity-checked cancel, cleanup")


def _finish(ev: dict, ops: RecordingOps, row: str, reason: str) -> dict:
    ev["row"], ev["reason"] = row, reason
    ev["spawned"] = ops.spawned
    ev["dispatcher_used"] = any("dispatch" in s.lower() for s in ev["spawned"])
    return ev


def write_evidence(ev: dict, out: Path) -> dict:
    homes = [os.path.expanduser("~"), os.path.expanduser("~").replace("\\", "/"),
             str((ev.get("host_facts") or {}).get("home") or "")]
    clean = _scrub(ev, homes)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((json.dumps(clean, sort_keys=True, indent=2, default=str) + "\n").encode("utf-8"))
    return clean


def _ops_factory() -> RemoteOps:
    """The real transport. Offline gates replace this function."""
    return SshOps(RemoteConfig.from_env())


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="durable_job_remote_cert.py", description=__doc__.split("\n\n")[0],
                                epilog="exit codes: 0 PASS, 2 UNVERIFIED (host not reached or environment cause), "
                                       "1 FAIL (host reached, adapter misbehaved: fix remote.py)")
    p.add_argument("--out", default=str(DEFAULT_OUT))
    p.add_argument("--db", default=None, help="store path (default: a fresh temp DB)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    db = a.db or str(Path(tempfile.mkdtemp(prefix="uaef_remote_cert_")) / "jobs.db")
    adapter, ops = build(_ops_factory(), db)
    ev = write_evidence(certify(adapter, ops), Path(a.out))
    if a.json:
        print(json.dumps(ev, sort_keys=True, indent=2))
    else:
        print(f"{ev['row']}: {ev['reason']}")
        print(f"evidence: {a.out}")
    return {"PASS": EXIT_PASS, "UNVERIFIED": EXIT_UNVERIFIED}.get(ev["row"], EXIT_FAIL)


if __name__ == "__main__":
    sys.exit(main())
