#!/usr/bin/env python
"""V-DJ-INT-* gates: the UAEF W2 integration of the durable job store into CPP's mission machinery.

Plan 03-01 gates drive modules/durable_job/integration.py directly; plan 03-02 gates (WIRE/CARRIER/VERIFIER)
drive the real call sites in tools/. The fresh-agent resume gate runs in a NEW python process that is
given only the DB path: no transcript, no conversation, no in-memory state.

Run: python tools/test_durable_job_int.py   (exit 0 = every gate PASS). Temp dirs only.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import modules.durable_job.integration as dji  # noqa: E402
from modules.durable_job import procident  # noqa: E402
from modules.durable_job.store import (  # noqa: E402
    OUTCOME_UNKNOWN, QUEUED, RUNNING, SUCCEEDED, DurableJobStore,
)

SUBPROC_TIMEOUT_S = 120
passes = fails = 0
TMPS: list[Path] = []
MID = "m-test-int"


def check(gate: str, cond: bool, ev: str = "") -> None:
    global passes, fails
    if cond:
        passes += 1
    else:
        fails += 1
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}".rstrip())


def tmpdir() -> Path:
    d = Path(tempfile.mkdtemp(prefix="dji-test-"))
    TMPS.append(d)
    return d


def new_store() -> DurableJobStore:
    return DurableJobStore(tmpdir() / "jobs.sqlite3")


OBS = [{"id": "toolu_A", "kind": "gsd-executor", "what": "execute plan 03-01", "state": "KILLED_WITH_PARENT",
        "prompt_ref": "/state/obligations/m/toolu_A.md"},
       {"id": "toolu_B", "kind": "Bash", "what": "run suite", "state": "KILLED_WITH_PARENT", "prompt_ref": None}]


def spawn_sleeper() -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], **procident.popen_group_kwargs())


# ------------------------------------------------------------------ 03-01: adapter
def gates_adapter() -> None:
    st = new_store()
    a = dji.register_obligations(MID, OBS, st)
    b = dji.register_obligations(MID, OBS, st)
    rows = st.list(mission_id=MID)
    check("V-DJ-INT-REGISTER-IDEMPOTENT", a == b and len(a) == 2 and len(rows) == 2,
          f"ids_equal={a == b} rows={len(rows)}")
    check("V-DJ-INT-REGISTER-CLASS", all(r["job_class"] == "checkpointable" and r["state"] == QUEUED for r in rows)
          and rows[0]["payload"].get("prompt_ref") == OBS[0]["prompt_ref"], rows[0]["job_class"])

    v = dji.store_verdict(MID, st)
    check("V-DJ-INT-RECOVERABLE-NOT-HOLD", v["verdict"] == "CLEAR" and len(v["recoverable"]) == 2,
          f"verdict={v['verdict']} recoverable={len(v['recoverable'])}")

    # A RUNNING job whose recorded process is alive HOLDs; the same job after the process dies does not.
    st2 = new_store()
    jid, _ = st2.enqueue(MID, "x", "k1", "1")
    fence = st2.claim(jid, "w")
    p = spawn_sleeper()
    try:
        ident = None
        for _ in range(50):
            ident = procident.identify(p.pid)
            if ident and ident.cmdline_sha256:
                break
            time.sleep(0.1)
        st2.record_process(jid, fence, pid=ident.pid, proc_created=ident.created,
                           cmdline_sha256=ident.cmdline_sha256)
        live = dji.store_verdict(MID, st2)
        check("V-DJ-INT-LIVE-HOLDS", live["verdict"] == "HOLD" and live["running"] == [jid], str(live["running"]))
    finally:
        procident.kill_tree(procident.identify(p.pid) or procident.ProcIdent(p.pid, None, None))
        p.wait(timeout=30)
    dead = dji.store_verdict(MID, st2)
    check("V-DJ-INT-DEAD-NO-HOLD", dead["verdict"] == "CLEAR" and dead["running"] == [], str(dead))
    # Mutation drill: ignoring liveness must turn the dead-process gate red.
    dji._CHECK_LIVENESS = False
    try:
        mut = dji.store_verdict(MID, st2)
    finally:
        dji._CHECK_LIVENESS = True
    check("V-DJ-INT-MUT-LIVENESS", mut["verdict"] == "HOLD",
          f"_CHECK_LIVENESS=False -> verdict={mut['verdict']} (the dead-no-hold probe goes red)")

    # A recycled pid (this very process, wrong creation time) is not the recorded process.
    st3 = new_store()
    jid3, _ = st3.enqueue(MID, "x", "k2", "1")
    f3 = st3.claim(jid3, "w")
    me = procident.identify(os.getpid())
    st3.record_process(jid3, f3, pid=me.pid, proc_created=(me.created or 0) - 100, cmdline_sha256=me.cmdline_sha256)
    check("V-DJ-INT-RECYCLED-PID-NO-HOLD", dji.store_verdict(MID, st3)["verdict"] == "CLEAR")

    # Unconsumed result HOLDs until consumed.
    st4 = new_store()
    jid4, _ = st4.enqueue(MID, "x", "k3", "1")
    f4 = st4.claim(jid4, "w")
    rid = dji.complete(st4, jid4, f4, "answer", mission_id=MID)
    held = dji.store_verdict(MID, st4)
    st4.ack(rid, dji.consumer_for(MID), "consumed")
    clear = dji.store_verdict(MID, st4)
    check("V-DJ-INT-UNCONSUMED-HOLDS", held["verdict"] == "HOLD" and clear["verdict"] == "CLEAR",
          f"before={held['verdict']} after_consume={clear['verdict']}")

    # Card.
    check("V-DJ-INT-CARD-EMPTY", dji.card_lines(MID, new_store()) == [])
    card = dji.card_lines(MID, st)
    check("V-DJ-INT-CARD-LISTS", len(card) == 4 and "DURABLE JOBS" in card[0] and "toolu_A.md" in card[1]
          and "integration resume" in card[-1], f"lines={len(card)}")


def gates_fresh_resume() -> None:
    """The successor knows only the DB path. It finds the work, claims it, records the result."""
    d = tmpdir()
    db = d / "jobs.sqlite3"
    with DurableJobStore(db) as st:
        dji.register_obligations(MID, OBS[:1], st)
    script = d / "successor.py"
    script.write_text(
        "import json, sys\n"
        f"sys.path.insert(0, {str(REPO)!r})\n"
        "import modules.durable_job.integration as dji\n"
        "from modules.durable_job.store import DurableJobStore\n"
        "st = DurableJobStore(sys.argv[1])\n"
        f"before = dji.store_verdict({MID!r}, st)\n"
        f"job = dji.resume_next({MID!r}, st, 'successor')\n"
        "rid = dji.complete(st, job['job_id'], job['fence'], 'residual done: ' + str(job['payload']['prompt_ref']),"
        f" mission_id={MID!r})\n"
        f"st.ack(rid, dji.consumer_for({MID!r}), 'consumed')\n"
        f"after = dji.store_verdict({MID!r}, st)\n"
        "print(json.dumps({'before': before, 'job': job, 'rid': rid, 'after': after}))\n", encoding="utf-8")
    p = subprocess.run([sys.executable, str(script), str(db)], capture_output=True, text=True,
                       timeout=SUBPROC_TIMEOUT_S, cwd=str(d))
    try:
        out = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        check("V-DJ-INT-FRESH-AGENT-RESUME", False, f"rc={p.returncode} err={p.stderr[-300:]}")
        return
    with DurableJobStore(db) as st:
        job = st.get(out["job"]["job_id"])
        body = st.result_body(out["rid"])
    ok = (out["before"]["recoverable_keys"] == ["toolu_A"] and job["state"] == SUCCEEDED
          and out["after"]["verdict"] == "CLEAR" and out["after"]["recoverable"] == []
          and body == f"residual done: {OBS[0]['prompt_ref']}".encode())
    check("V-DJ-INT-FRESH-AGENT-RESUME", ok,
          f"rc={p.returncode} state={job['state']} after={out['after']['verdict']} "
          f"fence={out['job']['fence']} (separate process, DB path only)")


def gates_kill_switch() -> None:
    old = os.environ.get("CPP_DURABLE_JOB")
    os.environ["CPP_DURABLE_JOB"] = "off"
    try:
        off = dji.enabled()
    finally:
        if old is None:
            os.environ.pop("CPP_DURABLE_JOB", None)
        else:
            os.environ["CPP_DURABLE_JOB"] = old
    check("V-DJ-INT-KILL-SWITCH", off is False and dji.enabled() is (old not in ("off", "0", "false")),
          f"off->{off}")


def gates_runs() -> None:
    st = new_store()
    jid, fence = dji.start_run(st, MID, dji.CARRIER_KIND, "run-1", job_class=dji.EFFECTFUL_UNSAFE)
    check("V-DJ-INT-RUN-CLAIMED", st.get(jid)["state"] == RUNNING and dji.store_verdict(MID, st)["running"] == [jid])
    t = dji.end_run(st, jid, fence, status="timeout")
    check("V-DJ-INT-RUN-TIMEOUT-UNKNOWN", t == OUTCOME_UNKNOWN and st.get(jid)["state"] == OUTCOME_UNKNOWN, t)
    jid2, f2 = dji.start_run(st, MID, dji.VERIFIER_KIND, "run-2", job_class=dji.PURE)
    s = dji.end_run(st, jid2, f2, status="ok", body="r")
    check("V-DJ-INT-RUN-OK", s == SUCCEEDED and len(st.results(jid2)) == 1, s)


# ------------------------------------------------------------------ 03-02: the real call sites
def gates_wiring() -> None:
    state = tmpdir()
    os.environ["GSD_LONG_RUN_STATE_DIR"] = str(state)
    os.environ.pop("CPP_DURABLE_JOB_DB", None)
    import gsd_epoch as ge
    import gsd_mission as gm
    import mission_binding as mb
    db = state / "durable_jobs.sqlite3"

    gm._durable_register(MID, OBS)
    gm._durable_register(MID, OBS)
    with DurableJobStore(db) as st:
        rows = st.list(mission_id=MID)
    check("V-DJ-INT-WIRE-REGISTER", len(rows) == 2 and {r["idempotency_key"] for r in rows} == {"toolu_A", "toolu_B"},
          f"rows={len(rows)} db_in_mission_state_dir={db.exists()}")

    rec = {"mission_id": MID, "owner": {"session_id": "sess-x", "epoch": 1}, "epoch": 1, "state": "RUNNING"}
    expired = lambda sid, now: {"verdict": "EXPIRED", "pending": [{"tool_use_id": "toolu_A"}, {"tool_use_id": "toolu_Z"}],
                                "unconsumed": []}
    d = ge.decide_turn_end(rec, children=expired)
    evd = d.get("evidence") or {}
    check("V-DJ-INT-WIRE-EPOCH-RECOVERABLE", evd.get("children_recoverable") == ["toolu_A"]
          and evd.get("children_lost") == ["toolu_Z"],
          f"recoverable={evd.get('children_recoverable')} lost={evd.get('children_lost')} decision={d.get('decision')}")

    clear = lambda sid, now: {"verdict": "CLEAR", "pending": [], "unconsumed": []}
    with DurableJobStore(db) as st:
        jid, _ = st.enqueue(MID, "x", "res", "1")
        f = st.claim(jid, "w")
        rid = dji.complete(st, jid, f, "answer", mission_id=MID)
    held = ge.decide_turn_end(rec, children=clear)
    check("V-DJ-INT-WIRE-EPOCH-HOLD", held.get("decision") == ge.HOLD and "durable store" in str(held.get("reason")),
          f"decision={held.get('decision')} reason={held.get('reason')}")
    os.environ["CPP_DURABLE_JOB"] = "off"
    try:
        off = ge.decide_turn_end(rec, children=clear)
        off_card = mb.durable_card_lines(MID)
    finally:
        os.environ.pop("CPP_DURABLE_JOB", None)
    check("V-DJ-INT-WIRE-KILL-SWITCH", off.get("decision") != ge.HOLD and "durable" not in (off.get("evidence") or {})
          and off_card == [], f"decision={off.get('decision')}")

    card = mb.card_lines({"mission_id": MID, "obligations": [], "cwd": str(state)})
    check("V-DJ-INT-WIRE-CARD", any("DURABLE JOBS" in ln for ln in card) and any("toolu_A.md" in ln for ln in card),
          f"lines={len(card)}")
    with DurableJobStore(db) as st:
        st.ack(rid, dji.consumer_for(MID), "consumed")
    after = ge.decide_turn_end(rec, children=clear)
    check("V-DJ-INT-WIRE-EPOCH-RELEASE", after.get("decision") != ge.HOLD, f"decision={after.get('decision')}")


def gates_carrier_and_verifier() -> None:
    d = tmpdir()
    db = d / "jobs.sqlite3"
    os.environ["CPP_DURABLE_JOB_DB"] = str(db)
    os.environ["CPP_MODEL_SPEND_ADMISSION"] = "off"
    import agent_carrier_run as acr
    raised = False
    try:
        acr.run("no-such-spec-uaef", MID)
    except Exception:  # noqa: BLE001 -- the typed spec error is the pole under test
        raised = True
    with DurableJobStore(db) as st:
        runs = st.list(mission_id=MID)
    check("V-DJ-INT-CARRIER-FAILED-RECORDED", raised and len(runs) == 1 and runs[0]["kind"] == dji.CARRIER_KIND
          and runs[0]["state"] == "FAILED" and runs[0]["job_class"] == dji.EFFECTFUL_UNSAFE,
          f"raised={raised} runs={[(r['kind'], r['state']) for r in runs]}")
    job = acr._durable_start("spec-t", MID, 5)
    acr._durable_end(job, {"timed_out": True}, None)
    with DurableJobStore(db) as st:
        t = st.get(job[1])["state"]
    check("V-DJ-INT-CARRIER-TIMEOUT-UNKNOWN", t == OUTCOME_UNKNOWN, t)

    cwd = tmpdir()
    (cwd / "vault").mkdir()
    env = {**os.environ, "CPP_DURABLE_JOB_DB": str(db)}
    p = subprocess.run([sys.executable, str(REPO / "tools" / "background_verifier_run.py"), "--cwd", str(cwd),
                        "--session", "uaef-int"], capture_output=True, text=True, timeout=SUBPROC_TIMEOUT_S, env=env)
    with DurableJobStore(db) as st:
        v = st.list(mission_id="session:uaef-int")
    check("V-DJ-INT-VERIFIER-RECORDED", p.returncode == 0 and len(v) == 1 and v[0]["kind"] == dji.VERIFIER_KIND
          and v[0]["state"] == SUCCEEDED, f"rc={p.returncode} jobs={[(j['kind'], j['state']) for j in v]}")
    os.environ.pop("CPP_DURABLE_JOB_DB", None)


def main() -> int:
    try:
        gates_adapter()
        gates_fresh_resume()
        gates_kill_switch()
        gates_runs()
        gates_wiring()
        gates_carrier_and_verifier()
    finally:
        for d in TMPS:
            shutil.rmtree(d, ignore_errors=True)
    print(f"\n{passes} passed, {fails} failed")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
