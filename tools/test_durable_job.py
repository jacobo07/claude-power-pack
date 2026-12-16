#!/usr/bin/env python
"""V-DJ-* gates for the Certified Durable Job Primitive (UAEF W1).

Every guarantee is driven from both poles where one exists, and three are mutation-drilled:
removing the fence predicate, the input_version check or the delivered-before-consumed rule
(module switches in modules/durable_job/store.py) must turn the named gate red. A drill that
stays green means the gate does not actually observe the guarantee.

Run: python tools/test_durable_job.py   (exit 0 = every gate PASS). Temp dirs only.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import modules.durable_job.store as djs  # noqa: E402
from modules.durable_job import procident  # noqa: E402
from modules.durable_job.store import (  # noqa: E402
    CANCELLED, EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE, FAILED, INVALIDATED, OUTCOME_UNKNOWN,
    PURE, QUEUED, RUNNING, SUCCEEDED, AckOrderError, DurableJobStore, IllegalTransition,
    StaleFence, job_id_for, retry_allowed,
)

JOB_PY = REPO / "tools" / "job.py"
CLI_TIMEOUT_S = 120
passes = fails = 0
TMPS: list[Path] = []


def check(gate: str, cond: bool, ev: str = "") -> None:
    global passes, fails
    if cond:
        passes += 1
    else:
        fails += 1
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}".rstrip())


def tmpdir() -> Path:
    d = Path(tempfile.mkdtemp(prefix="dj-test-"))
    TMPS.append(d)
    return d


class Clock:
    def __init__(self, t: float = 1_000_000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


def new_store(clock=None) -> DurableJobStore:
    return DurableJobStore(tmpdir() / "dj.sqlite3", clock=clock or Clock())


# ---------------------------------------------------------------- probes (reused by drills)
def probe_fence() -> tuple[bool, str]:
    """Stale attempt A (lease recovered, B re-claimed) must be refused on every fenced verb."""
    clk = Clock()
    st = new_store(clk)
    try:
        jid, _ = st.enqueue("m", "k", "key", "v1", PURE)
        fa = st.claim(jid, "worker-A", lease_s=10)
        clk.t += 60
        st.recover_expired()
        fb = st.claim(jid, "worker-B", lease_s=10)
        refused = []
        for name, fn in (("progress", lambda: st.progress(jid, fa, "late")),
                         ("put_result", lambda: st.put_result(jid, fa, b"stale")),
                         ("heartbeat", lambda: st.heartbeat(jid, fa)),
                         ("finish", lambda: st.finish(jid, fa, SUCCEEDED))):
            try:
                fn()
            except StaleFence:
                refused.append(name)
        job = st.get(jid)
        n_results = len(st.results(jid))
        ok = (refused == ["progress", "put_result", "heartbeat", "finish"] and job["state"] == RUNNING
              and job["worker"] == "worker-B" and job["fence"] == fb and n_results == 0)
        return ok, f"fa={fa} fb={fb} refused={refused} state={job['state']} worker={job['worker']} results={n_results}"
    finally:
        st.close()


def probe_input_version() -> tuple[bool, str]:
    st = new_store()
    try:
        j1, _ = st.enqueue("m", "build", "app", "v1", PURE)
        f1 = st.claim(j1, "w")
        r1 = st.put_result(j1, f1, b"built v1")
        st.finish(j1, f1, SUCCEEDED)
        before = st.result(r1)["status"]
        j2, _ = st.enqueue("m", "build", "app", "v2", PURE)
        after = st.result(r1)["status"]
        cur = st.current_result("m", "build", "app")
        j1_state = st.get(j1)["state"]
        ok = before == "CURRENT" and after == "INVALIDATED" and cur is None and j1_state == INVALIDATED and j1 != j2
        return ok, f"before={before} after={after} current={cur and cur['result_id']} j1_state={j1_state}"
    finally:
        st.close()


def probe_ack_separation() -> tuple[bool, str]:
    st = new_store()
    try:
        jid, _ = st.enqueue("m", "k", "key", "v1", PURE)
        f = st.claim(jid, "w")
        rid = st.put_result(jid, f, b"out")
        st.finish(jid, f, SUCCEEDED)
        early = False
        try:
            st.ack(rid, "agent-1", "consumed")
        except AckOrderError:
            early = True
        st.ack(rid, "agent-1", "delivered")
        pending_after_delivery = [r["result_id"] for r in st.unconsumed("agent-1")]
        st.ack(rid, "agent-1", "consumed")
        pending_after_consume = [r["result_id"] for r in st.unconsumed("agent-1")]
        other = [r["result_id"] for r in st.unconsumed("agent-2")]
        kinds = sorted((a["consumer_id"], a["kind"]) for a in st.acks(rid))
        ok = (early and pending_after_delivery == [rid] and pending_after_consume == [] and other == [rid]
              and kinds == [("agent-1", "consumed"), ("agent-1", "delivered")])
        return ok, f"early_refused={early} after_delivery={len(pending_after_delivery)} " \
                   f"after_consume={len(pending_after_consume)} other_consumer={len(other)}"
    finally:
        st.close()


# ---------------------------------------------------------------- gates
def gates_identity():
    st = new_store()
    try:
        a, ca = st.enqueue("m", "k", "key", "v1", PURE)
        b, cb = st.enqueue("m", "k", "key", "v1", PURE)
        rows = st.con.execute("SELECT COUNT(*) FROM job").fetchone()[0]
        check("V-DJ-IDEMPOTENT-ENQUEUE", a == b and ca is True and cb is False and rows == 1,
              f"created={ca},{cb} rows={rows}")
        c = job_id_for("m", "k", "key", "v2")
        check("V-DJ-JOBID-DERIVED", a == job_id_for("m", "k", "key", "v1") and a != c and len(a) == 32,
              f"v1={a[:8]} v2={c[:8]}")
    finally:
        st.close()


def gates_fence():
    ok, ev = probe_fence()
    check("V-DJ-FENCE-STALE-REFUSED", ok, ev)
    st = new_store()
    try:
        jid, _ = st.enqueue("m", "k", "key", "v1", PURE)
        f = st.claim(jid, "w")
        st.heartbeat(jid, f)
        st.progress(jid, f, "half")
        rid = st.put_result(jid, f, b"done")
        st.finish(jid, f, SUCCEEDED)
        check("V-DJ-FENCE-HOLDER-OK", st.get(jid)["state"] == SUCCEEDED and st.result(rid)["status"] == "CURRENT",
              f"state={st.get(jid)['state']}")
    finally:
        st.close()


def gates_lifecycle():
    st = new_store()
    try:
        jid, _ = st.enqueue("m", "k", "key", "v1", PURE)
        illegal = []
        for label, fn in (("QUEUED->SUCCEEDED", lambda: st.transition(jid, SUCCEEDED, actor="t")),
                          ("finish-without-claim", lambda: st.finish(jid, 1, SUCCEEDED))):
            try:
                fn()
            except (IllegalTransition, StaleFence):
                illegal.append(label)
        f = st.claim(jid, "w")
        try:
            st.transition(jid, QUEUED, actor="t")
        except IllegalTransition:
            illegal.append("RUNNING-unfenced")
        st.finish(jid, f, SUCCEEDED)
        try:
            st.transition(jid, QUEUED, actor="t")
        except IllegalTransition:
            illegal.append("SUCCEEDED->QUEUED")
        check("V-DJ-LIFECYCLE-ILLEGAL-REFUSED",
              illegal == ["QUEUED->SUCCEEDED", "finish-without-claim", "RUNNING-unfenced", "SUCCEEDED->QUEUED"],
              f"refused={illegal}")
        trail = [(e["from_state"], e["to_state"]) for e in st.events(jid)]
        check("V-DJ-EVENT-TRAIL", trail == [(None, QUEUED), (QUEUED, RUNNING), (RUNNING, SUCCEEDED)], f"{trail}")
    finally:
        st.close()


def gates_classes():
    st = new_store()
    try:
        out = {}
        for cls in (PURE, EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE):
            jid, _ = st.enqueue("m", "k", cls, "v1", cls)
            f = st.claim(jid, "w")
            out[cls] = st.timeout(jid, f)
        check("V-DJ-CLASS-TIMEOUT",
              out == {PURE: FAILED, EFFECTFUL_IDEMPOTENT: OUTCOME_UNKNOWN, EFFECTFUL_UNSAFE: OUTCOME_UNKNOWN},
              f"{out}")
        unsafe = job_id_for("m", "k", EFFECTFUL_UNSAFE, "v1")
        refused = False
        try:
            st.transition(unsafe, QUEUED, actor="auto-retry")
        except IllegalTransition:
            refused = True
        idem = job_id_for("m", "k", EFFECTFUL_IDEMPOTENT, "v1")
        st.transition(idem, QUEUED, actor="auto-retry")
        check("V-DJ-UNSAFE-NEVER-AUTO-RETRIED",
              refused and not retry_allowed(EFFECTFUL_UNSAFE, OUTCOME_UNKNOWN) and st.get(idem)["state"] == QUEUED
              and retry_allowed(PURE, FAILED),
              f"unsafe_refused={refused} idem_state={st.get(idem)['state']}")
    finally:
        st.close()
    clk = Clock()
    st = new_store(clk)
    try:
        p, _ = st.enqueue("m", "k", "pure", "v1", PURE)
        e, _ = st.enqueue("m", "k", "eff", "v1", EFFECTFUL_IDEMPOTENT)
        st.claim(p, "w", lease_s=5)
        st.claim(e, "w", lease_s=5)
        clk.t += 30
        moved = dict(st.recover_expired())
        check("V-DJ-RECOVER-BY-CLASS", moved == {p: QUEUED, e: OUTCOME_UNKNOWN}, f"{moved}")
    finally:
        st.close()


def gates_cancel():
    st = new_store()
    try:
        q, _ = st.enqueue("m", "k", "q", "v1", PURE)
        r, _ = st.enqueue("m", "k", "r", "v1", PURE)
        f = st.claim(r, "w")
        sq = st.request_cancel(q, actor="t")
        sr = st.request_cancel(r, actor="t")
        flagged = st.get(r)
        st.finish(r, f, CANCELLED, reason="attempt confirmed cancel")
        refused = False
        u, _ = st.enqueue("m", "k", "u", "v1", PURE)
        fu = st.claim(u, "w")
        try:
            st.finish(u, fu, CANCELLED)
        except IllegalTransition:
            refused = True
        check("V-DJ-CANCEL-IS-A-FLAG",
              sq == CANCELLED and sr == RUNNING and flagged["state"] == RUNNING and flagged["cancel_requested"]
              and st.get(r)["state"] == CANCELLED and refused,
              f"queued->{sq} running->{sr} then {st.get(r)['state']} unrequested_refused={refused}")
    finally:
        st.close()


def gates_results():
    st = new_store()
    try:
        jid, _ = st.enqueue("m", "k", "key", "v1", PURE)
        f = st.claim(jid, "w")
        rid = st.put_result(jid, f, b"payload", manifest={"files": ["a.txt"]})
        again = st.put_result(jid, f, b"payload")
        blocked = []
        for sql in ("UPDATE result SET sha256='x' WHERE result_id=?", "DELETE FROM result WHERE result_id=?"):
            try:
                st.con.execute(sql, (rid,))
            except sqlite3.DatabaseError:
                blocked.append(sql.split()[0])
        r = st.result(rid)
        import hashlib
        check("V-DJ-RESULT-IMMUTABLE",
              blocked == ["UPDATE", "DELETE"] and again == rid and r["sha256"] == hashlib.sha256(b"payload").hexdigest()
              and r["manifest"] == {"files": ["a.txt"]} and r["input_version"] == "v1",
              f"blocked={blocked} dedup={again == rid}")
    finally:
        st.close()
    ok, ev = probe_input_version()
    check("V-DJ-INPUT-VERSION-INVALIDATES", ok, ev)
    ok, ev = probe_ack_separation()
    check("V-DJ-ACK-SEPARATION", ok, ev)


def gates_durable():
    path = tmpdir() / "reopen.sqlite3"
    with DurableJobStore(path) as st:
        jid, _ = st.enqueue("m", "k", "key", "v1", PURE)
        f = st.claim(jid, "w")
        rid = st.put_result(jid, f, b"x")
        st.ack(rid, "c", "delivered")
    with DurableJobStore(path) as st:
        j = st.get(jid)
        ok = j["state"] == RUNNING and j["fence"] == f and st.acks(rid)[0]["kind"] == "delivered"
        mode = st.con.execute("PRAGMA journal_mode").fetchone()[0]
    check("V-DJ-DURABLE-REOPEN", ok and mode == "wal", f"state={j['state']} fence={j['fence']} journal={mode}")


def gates_procident():
    argv = [sys.executable, "-c", "import time; time.sleep(30)"]
    p = subprocess.Popen(argv, **procident.popen_group_kwargs())
    try:
        a = procident.identify(p.pid)
        b = procident.identify(p.pid)
        recycled = procident.ProcIdent(a.pid, a.created + 5.0, a.cmdline_sha256) if a else None
        other_cmd = procident.ProcIdent(a.pid, a.created, "0" * 64) if a else None
        ok = (a is not None and procident.same_process(a, b) and not procident.same_process(a, recycled)
              and not procident.same_process(a, other_cmd) and procident.is_alive(a)
              and not procident.same_process(a, None))
        check("V-DJ-PROCIDENT-RECYCLE", ok, f"pid={p.pid} created={a and a.created}")
        refused = procident.kill_tree(recycled)
        killed = procident.kill_tree(a)
        p.wait(timeout=15)
        check("V-DJ-KILL-ONLY-OWN", refused["killed"] is False and killed["killed"] and not procident.is_alive(a),
              f"recycled={refused['reason']} own={killed['reason']}")
    finally:
        if p.poll() is None:
            p.kill()


# ---------------------------------------------------------------- CLI
def cli(db: Path, *args) -> tuple[int, dict | str]:
    # W4: `run` admits through the RAM/CPU cap. These gates test the CLI, not this host's free RAM, so the
    # RAM term is switched off here (the CPU cap still applies); V-DJ-ROUTE-CLI-RUN-ADMITS covers admission.
    out = subprocess.run([sys.executable, str(JOB_PY), "--db", str(db), *args],
                         capture_output=True, text=True, timeout=CLI_TIMEOUT_S,
                         env={**os.environ, "CPP_RESOURCE_ADMISSION": "off"})
    try:
        return out.returncode, json.loads(out.stdout)
    except ValueError:
        return out.returncode, (out.stdout + out.stderr).strip()


def gates_cli():
    db = tmpdir() / "cli.sqlite3"
    echo = [sys.executable, "-c", "print('hello-dj')"]
    rc1, e1 = cli(db, "enqueue", "--mission", "m", "--kind", "echo", "--key", "k1", "--input-version", "v1",
                  "--timeout", "60", "--json", "--", *echo)
    rc2, e2 = cli(db, "enqueue", "--mission", "m", "--kind", "echo", "--key", "k1", "--input-version", "v1",
                  "--timeout", "60", "--json", "--", *echo)
    same = isinstance(e1, dict) and isinstance(e2, dict) and e1["job_id"] == e2["job_id"] and e1["created"] \
        and not e2["created"]
    rc3, run = cli(db, "run", e1["job_id"] if isinstance(e1, dict) else "x", "--json")
    rc4, res = cli(db, "results", e1["job_id"] if isinstance(e1, dict) else "x")
    import hashlib
    want = hashlib.sha256(b"hello-dj" + os.linesep.encode()).hexdigest()
    got = res["results"][0]["sha256"] if isinstance(res, dict) and res.get("results") else None
    check("V-DJ-CLI-ENQUEUE-RUN",
          rc1 == rc2 == rc3 == rc4 == 0 and same and isinstance(run, dict) and run["state"] == SUCCEEDED
          and got == want and res["results"][0]["manifest"]["verified"] is False,
          f"rc={rc1},{rc2},{rc3},{rc4} same={same} state={run.get('state') if isinstance(run, dict) else run}")
    rc5, lst = cli(db, "list", "--mission", "m", "--json")
    rc6, stt = cli(db, "status", e1["job_id"] if isinstance(e1, dict) else "x", "--json")
    keys = {"contract", "job_id", "state", "job_class", "fence", "cancel_requested", "attempts_detail"}
    check("V-DJ-CLI-JSON-READS",
          rc5 == rc6 == 0 and isinstance(lst, dict) and len(lst["jobs"]) == 1 and isinstance(stt, dict)
          and keys <= set(stt) and stt["contract"] == "cpp-job-cli/1",
          f"rc={rc5},{rc6} missing={sorted(keys - set(stt)) if isinstance(stt, dict) else stt}")

    # Timeout kills the whole tree: the child spawns a grandchild that would outlive it.
    pidfile = tmpdir() / "grandchild.pid"
    tree = [sys.executable, "-c",
            "import subprocess,sys,time,pathlib;"
            "g=subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']);"
            f"pathlib.Path(r'{pidfile}').write_text(str(g.pid));time.sleep(120)"]
    _, t = cli(db, "enqueue", "--mission", "m", "--kind", "tree", "--key", "t1", "--input-version", "v1",
               "--timeout", "4", "--json", "--", *tree)
    t0 = time.monotonic()
    rc7, tr = cli(db, "run", t["job_id"], "--json")
    elapsed = time.monotonic() - t0
    gpid = int(pidfile.read_text()) if pidfile.exists() else None
    g_alive = gpid is not None and procident.identify(gpid) is not None \
        and "time.sleep(120)" in " ".join((procident.psutil.Process(gpid).cmdline() if procident.psutil else []))
    check("V-DJ-CLI-TIMEOUT-KILLS-TREE",
          rc7 == 1 and isinstance(tr, dict) and tr["state"] == FAILED and gpid is not None and not g_alive
          and elapsed < 60,
          f"rc={rc7} state={tr.get('state') if isinstance(tr, dict) else tr} grandchild={gpid} alive={g_alive} "
          f"elapsed={elapsed:.1f}s")
    if g_alive:  # never leak a process this suite started
        procident.psutil.Process(gpid).kill()

    _, q = cli(db, "enqueue", "--mission", "m", "--kind", "echo", "--key", "c1", "--input-version", "v1",
               "--json", "--", *echo)
    rc8, cn = cli(db, "cancel", q["job_id"], "--json")
    rc9, rr = cli(db, "run", q["job_id"], "--json")
    check("V-DJ-CLI-CANCEL", rc8 == 0 and isinstance(cn, dict) and cn["state"] == CANCELLED and rc9 == 2,
          f"cancel={cn.get('state') if isinstance(cn, dict) else cn} run_rc={rc9}")


# ---------------------------------------------------------------- mutation drills
def drill(name: str, switch: str, probe) -> None:
    saved = getattr(djs, switch)
    setattr(djs, switch, False)
    try:
        ok, ev = probe()
    except Exception as exc:  # noqa: BLE001 -- any crash under mutation still counts as "gate went red"
        ok, ev = False, f"{exc.__class__.__name__}: {exc}"
    finally:
        setattr(djs, switch, saved)
    check(name, ok is False, f"{switch}=False -> probe {'PASSED (drill missed)' if ok else 'red'}: {ev[:160]}")


def main() -> int:
    try:
        gates_identity()
        gates_fence()
        gates_lifecycle()
        gates_classes()
        gates_cancel()
        gates_results()
        gates_durable()
        gates_procident()
        gates_cli()
        drill("V-DJ-MUT-FENCE", "_FENCE_CHECK", probe_fence)
        drill("V-DJ-MUT-INPUT-VERSION", "_CHECK_INPUT_VERSION", probe_input_version)
        drill("V-DJ-MUT-ACK-SEPARATION", "_REQUIRE_DELIVERED_BEFORE_CONSUMED", probe_ack_separation)
    finally:
        for d in TMPS:
            shutil.rmtree(d, ignore_errors=True)
    print(f"\n{passes} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
