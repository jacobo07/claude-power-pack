"""V-DJ-ADV-* gates (UAEF W7, phase 8): adversarial certification of the durable-job fabric.

Each gate injects one fault from the locally applicable fault list (08-CONTEXT D1, derived from the campaign plan's
architecture items 1-7 and the async-tools rules) and shows the fabric lands in the declared state. Every defending
check has a mutation drill that turns it off and PASSES only when its probe goes red (AssertionError): a gate that
cannot fail proves nothing.

Isolation (campaign plan, authorization lines 165-177): faults are injected only into processes this suite spawned
and only into temp stores. CPP_DURABLE_JOB_DB points at a mkdtemp path before any module import, every `job.py` call
passes --db, and the live store ~/.claude/state/durable_jobs.sqlite3 is never opened: the last gate compares its
os.stat before and after the run. Only identities this suite registered are ever killed, and only while
procident.same_process still holds (pid-recycle safe).
Run from the repo root: python tools/test_durable_job_adv.py
"""
from __future__ import annotations

import atexit
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="dj_adv_"))
os.environ["CPP_DURABLE_JOB_DB"] = str(TMP / "default-guard.sqlite3")
for _k in ("CPP_DURABLE_JOB", "CPP_RESOURCE_ADMISSION", "CPP_DURABLE_JOB_PRIORS", "CPP_DURABLE_JOB_ROUTER_CONFIG",
           "CPP_REMOTE_HOST", "CPP_REMOTE_ROOT"):
    os.environ.pop(_k, None)

LIVE = Path.home() / ".claude" / "state" / "durable_jobs.sqlite3"


def _file_stat(path) -> tuple:
    try:
        s = os.stat(path)
    except FileNotFoundError:
        return (False, None, None)
    return (True, s.st_size, s.st_mtime_ns)


def _store_stat(path, *, with_wal: bool = True) -> tuple:
    """os.stat only, never an open. The store runs in WAL mode, so a write lands in `<db>-wal` first and the main
    file's mtime moves only at a checkpoint: the -wal stat is compared too (08-02, an 08-01 finding)."""
    main = _file_stat(path)
    return (main, _file_stat(f"{path}-wal")) if with_wal else (main,)


def _live_stat() -> tuple:
    """The live store is never opened, never constructed as a DurableJobStore."""
    return _store_stat(LIVE)


LIVE_BEFORE = _live_stat()

import psutil  # noqa: E402

import hashlib  # noqa: E402
import math  # noqa: E402
import sqlite3  # noqa: E402

from modules.durable_job import integration as dji  # noqa: E402
from modules.durable_job import procident  # noqa: E402
from modules.durable_job import store as store_mod  # noqa: E402
from modules.durable_job.store import (  # noqa: E402
    CANCELLED, EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE, FAILED, INVALIDATED, OUTCOME_UNKNOWN, PURE, QUEUED, RUNNING,
    SUCCEEDED, TERMINAL, DurableJobStore, IllegalTransition, StaleFence,
)

PY = sys.executable
JOB = str(ROOT / "tools" / "job.py")
RESULTS: list[tuple[str, bool, str]] = []
_seq = [0]
SPAWNED: list[procident.ProcIdent] = []   # every identity this suite created; the only ones it may kill

# The payload: a child that starts a grandchild, then both sleep. sys.executable, never a bare `python`.
TREE = [PY, "-c", "import subprocess, sys, time; "
                  "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); time.sleep(60)"]


def gate(name):
    def deco(fn):
        try:
            detail = fn() or ""
            RESULTS.append((name, True, str(detail)))
        except Exception as exc:  # noqa: BLE001 -- a gate reports, it does not crash the run
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def drill(name: str, module, flag: str, value, probe) -> None:
    """Set `module.<flag>` to the mutant value, run the probe, PASS only on AssertionError. Always restored."""
    @gate(name)
    def _():
        saved = getattr(module, flag)
        setattr(module, flag, value)
        try:
            probe()
        except AssertionError as exc:
            return f"{flag}={value!r} -> red: AssertionError: {str(exc)[:110]}"
        finally:
            setattr(module, flag, saved)
        raise RuntimeError(f"{flag}={value!r} left the probe green: the gate cannot see this check")


def fresh_db() -> str:
    _seq[0] += 1
    return str(TMP / f"adv_{_seq[0]}.db")


def key() -> str:
    _seq[0] += 1
    return f"key-{_seq[0]}"


class FakeClock:
    def __init__(self, t: float = 1000.0):
        self.t = t

    def now(self) -> float:
        return self.t

    def advance(self, s: float) -> None:
        self.t += s


def job_cli(db: str, *args, env_extra=None, timeout=90) -> subprocess.CompletedProcess:
    """A real `tools/job.py` process, always on --db (never the default store)."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **(env_extra or {})}
    return subprocess.run([PY, JOB, "--db", db, *args], capture_output=True, text=True, timeout=timeout,
                          env=env, cwd=str(ROOT))


def register(pid: int) -> procident.ProcIdent | None:
    ident = procident.identify(pid)
    if ident is not None and ident not in SPAWNED:
        SPAWNED.append(ident)
    return ident


def kill_registered_survivors(idents) -> list[int]:
    """Kill only identities this suite registered, and only while same_process still holds."""
    killed = []
    for ident in idents:
        if procident.same_process(ident, procident.identify(ident.pid)):
            try:
                psutil.Process(ident.pid).kill()
                killed.append(ident.pid)
            except psutil.Error:
                continue
    return killed


@atexit.register
def _reap_spawned() -> None:
    kill_registered_survivors(list(SPAWNED))


def wait_until(pred, timeout_s: float, step: float = 0.1):
    end = time.time() + timeout_s
    while time.time() < end:
        v = pred()
        if v:
            return v
        time.sleep(step)
    return pred()


def descendants(pid: int) -> list:
    try:
        return psutil.Process(pid).children(recursive=True)
    except psutil.Error:
        return []


def stale_in_other_process(db: str, jid: str, verb: str) -> subprocess.CompletedProcess:
    """A separate python process replaying a dead attempt's write with fence 1. ROOT, db and jid travel as argv,
    never interpolated into the code string."""
    call = {"finish": "st.finish(sys.argv[3], 1, 'SUCCEEDED')",
            "put_result": "st.put_result(sys.argv[3], 1, b'late')"}[verb]
    code = ("import sys; sys.path.insert(0, sys.argv[1]); "
            "from modules.durable_job.store import DurableJobStore; "
            f"st = DurableJobStore(sys.argv[2]); {call}")
    return subprocess.run([PY, "-c", code, str(ROOT), db, jid], capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}, cwd=str(ROOT))


# ============================================================ fault 1: worker killed mid-run (whole tree)
@gate("V-DJ-ADV-01-WORKER-KILLED")
def _():
    db = fresh_db()
    with DurableJobStore(db) as st:
        jid, created = st.enqueue("m-adv", "fault1", key(), "1", PURE, payload={"argv": TREE})
        assert created, "fresh enqueue must create"
    worker = subprocess.Popen([PY, JOB, "--db", db, "run", jid, "--lease", "2", "--json"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(ROOT),
                              env={**os.environ, "CPP_RESOURCE_ADMISSION": "off", "PYTHONIOENCODING": "utf-8"},
                              **procident.popen_group_kwargs())
    wid = register(worker.pid)
    try:
        assert wid is not None, "worker identity unreadable"
        with DurableJobStore(db) as st:
            def running_with_tree():
                j = st.get(jid)
                att = st.attempts(jid)
                if not (j and j["state"] == RUNNING and j["fence"] == 1 and att and att[0]["pid"]):
                    return None
                kids = descendants(worker.pid)
                return (j, att[0], kids) if len(kids) >= 2 else None
            got = wait_until(running_with_tree, 30)
            assert got, f"worker never reached RUNNING fence 1 with a 2-deep tree: {st.get(jid)}"
            job, att, kids = got
            tree = [wid] + [i for i in (register(k.pid) for k in kids) if i is not None]
            recorded = procident.ProcIdent(att["pid"], att["proc_created"], att["cmdline_sha256"])
            assert procident.is_alive(recorded), "the attempt's recorded payload identity is not alive before kill"
            res = procident.kill_tree(procident.identify(worker.pid))
            assert res["killed"] is True and not res.get("survivors"), f"kill_tree: {res}"
            dead = wait_until(lambda: not any(procident.is_alive(i) for i in tree + [recorded]), 5)
            assert dead, f"survivors after kill_tree: {[i.pid for i in tree + [recorded] if procident.is_alive(i)]}"
            worker.wait(timeout=10)
            j = st.get(jid)
            assert j["state"] == RUNNING and j["fence"] == 1, f"a killed worker wrote a terminal: {j['state']}"
            lease_at = j["lease_expires_at"]
            assert wait_until(lambda: time.time() > lease_at + 0.3, 10), "lease never lapsed"
            rec = job_cli(db, "recover")
            assert rec.returncode == 0, f"job.py recover exit {rec.returncode}: {rec.stderr[-300:]}"
            moved = json.loads(rec.stdout)["moved"]
            assert {"job_id": jid, "state": QUEUED} in moved, f"recover moved {moved}"
            att1 = st.attempts(jid)[0]
            assert att1["fence"] == 1 and att1["outcome"] == "lease_expired", f"attempt 1: {att1}"
            f2 = st.claim(jid, "worker-B", lease_s=60)
            assert f2 == 2, f"reclaim fence {f2}"
            refused = []
            for verb, call in (("put_result", lambda: st.put_result(jid, 1, b"late")),
                               ("finish", lambda: st.finish(jid, 1, SUCCEEDED))):
                try:
                    call()
                except StaleFence:
                    refused.append(verb)
                    continue
                raise AssertionError(f"stale {verb} with fence 1 accepted after reclaim")
            other = stale_in_other_process(db, jid, "finish")
            assert other.returncode != 0 and "StaleFence" in other.stderr, \
                f"cross-process stale finish rc {other.returncode}: {other.stderr[-300:]}"
            j = st.get(jid)
            assert (j["state"], j["fence"], j["worker"]) == (RUNNING, 2, "worker-B"), f"after stale writes: {j}"
            assert st.results(jid) == [], f"a stale result landed: {st.results(jid)}"
            st.finish(jid, 2, FAILED, reason="test cleanup")
    finally:
        if worker.poll() is None:
            kill_registered_survivors([wid] if wid else [])
            worker.wait(timeout=10)
    return (f"tree of {len(tree)} (worker + {len(kids)} descendants) killed: {res['reason']}; RUNNING f1 until "
            f"lease lapsed; job.py recover moved {moved}; claim -> fence 2; stale {', '.join(refused)} refused "
            f"in-process and finish refused from another process (StaleFence)")


def probe_kill_tree() -> None:
    """The TREE spawned straight from the test (no job.py); kill_tree on the root must take every descendant."""
    root = subprocess.Popen(TREE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            **procident.popen_group_kwargs())
    rid = register(root.pid)
    listed: list = [rid] if rid else []
    try:
        kids = wait_until(lambda: descendants(root.pid) or None, 15)
        if not kids:
            raise RuntimeError("setup: the payload never started its grandchild")
        time.sleep(0.3)  # let the grandchild finish exec so its identity is stable
        listed += [i for i in (register(k.pid) for k in descendants(root.pid)) if i is not None]
        procident.kill_tree(rid)
        gone = wait_until(lambda: not any(procident.is_alive(i) for i in listed), 5)
        if not gone:
            alive = [i.pid for i in listed if procident.is_alive(i)]
            raise AssertionError(f"kill_tree left {len(alive)} of {len(listed)} listed identities alive: {alive}")
    finally:
        kill_registered_survivors(listed)
        try:
            root.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass


drill("V-DJ-ADV-MUT-KILL-TREE", procident, "_KILL_DESCENDANTS", False, probe_kill_tree)


def probe_reclaim() -> None:
    clk = FakeClock()
    with DurableJobStore(fresh_db(), clock=clk.now) as st:
        jid, _ = st.enqueue("m-adv", "reclaim", key(), "1", PURE, payload={"argv": [PY, "-c", "pass"]})
        if st.claim(jid, "worker-A", lease_s=10) != 1:
            raise RuntimeError("setup: the first claim of the reclaim probe did not return fence 1")
        clk.advance(11)
        moved = st.recover_expired(actor="adv")
        if moved != [(jid, QUEUED)]:
            raise AssertionError(f"lapsed lease not reclaimed: recover_expired returned {moved}")
        f2 = st.claim(jid, "worker-B", lease_s=10)
        if f2 != 2:
            raise AssertionError(f"reclaim fence {f2}, expected 2")


drill("V-DJ-ADV-MUT-RECLAIM", store_mod, "_RECLAIM_EXPIRED", False, probe_reclaim)


# ============================================================ fault 2: stale fence on every attempt verb
STALE_VERBS = ("heartbeat", "progress", "put_result", "finish", "timeout", "record_process", "record_peak_rss")


def _stale_calls(st, jid: str) -> dict:
    return {
        "heartbeat": lambda: st.heartbeat(jid, 1, lease_s=5),
        "progress": lambda: st.progress(jid, 1, "late progress from the dead attempt"),
        "put_result": lambda: st.put_result(jid, 1, b"late"),
        "finish": lambda: st.finish(jid, 1, SUCCEEDED, reason="late terminal"),
        "timeout": lambda: st.timeout(jid, 1, reason="late timeout"),
        "record_process": lambda: st.record_process(jid, 1, pid=4242, proc_created=1.0, cmdline_sha256="0" * 64),
        "record_peak_rss": lambda: st.record_peak_rss(jid, 1, 10.0),
    }


def _reclaimed_store():
    """A FakeClock store holding one pure job: attempt A (fence 1) lost its lease, attempt B holds fence 2."""
    clk = FakeClock()
    st = DurableJobStore(fresh_db(), clock=clk.now)
    jid, _ = st.enqueue("m-adv", "fault2", key(), "1", PURE, payload={"argv": [PY, "-c", "pass"]})
    if st.claim(jid, "worker-A", lease_s=5) != 1:
        raise RuntimeError("reclaim setup: the first claim did not return fence 1")
    clk.advance(6)
    moved = st.recover_expired(actor="adv")
    if moved != [(jid, QUEUED)]:
        raise RuntimeError(f"reclaim setup: {moved}")
    if st.claim(jid, "worker-B", lease_s=60) != 2:
        raise RuntimeError("reclaim setup: the second claim did not return fence 2")
    return st, clk, jid


def probe_stale_fence() -> None:
    st, _clk, jid = _reclaimed_store()
    try:
        calls = _stale_calls(st, jid)
        for verb in STALE_VERBS:
            try:
                calls[verb]()
            except StaleFence:
                continue
            raise AssertionError(f"stale {verb} with fence 1 accepted after the reclaim")
        j = st.get(jid)
        if (j["state"], j["fence"], j["worker"]) != (RUNNING, 2, "worker-B"):
            raise AssertionError(f"state after stale writes: {j['state']} f{j['fence']} {j['worker']}")
        f1_results = [r for r in st.results(jid) if r["fence"] == 1]
        f1_progress = st.con.execute("SELECT COUNT(*) FROM progress WHERE job_id=? AND fence=1", (jid,)).fetchone()[0]
        if f1_results or f1_progress:
            raise AssertionError(f"fence-1 rows landed: {len(f1_results)} result, {f1_progress} progress")
    finally:
        st.close()


@gate("V-DJ-ADV-02-STALE-FENCE")
def _():
    probe_stale_fence()
    # cross-process pole and the fence-2 writes, on a fresh reclaimed store
    st, _clk, jid = _reclaimed_store()
    try:
        other = stale_in_other_process(str(st.path), jid, "put_result")
        assert other.returncode != 0 and "StaleFence" in other.stderr, \
            f"cross-process stale put_result rc {other.returncode}: {other.stderr[-300:]}"
        assert st.results(jid) == [], f"a stale result landed from the other process: {st.results(jid)}"
        st.progress(jid, 2, "live attempt progress")
        rid = st.put_result(jid, 2, b"fresh")
        st.finish(jid, 2, SUCCEEDED, reason="fence 2 finishes")
        j = st.get(jid)
        assert j["state"] == SUCCEEDED and [r["result_id"] for r in st.results(jid)] == [rid], f"fence 2: {j}"
    finally:
        st.close()
    # effectful pole: a lapsed lease on an effectful job is OUTCOME_UNKNOWN and refuses the stale finish
    clk = FakeClock()
    with DurableJobStore(fresh_db(), clock=clk.now) as st:
        ejid, _ = st.enqueue("m-adv", "fault2-eff", key(), "1", EFFECTFUL_IDEMPOTENT, payload={"argv": [PY, "-c", "pass"]})
        assert st.claim(ejid, "worker-A", lease_s=5) == 1
        clk.advance(6)
        moved = st.recover_expired(actor="adv")
        assert moved == [(ejid, OUTCOME_UNKNOWN)], f"effectful lapse: {moved}"
        try:
            st.finish(ejid, 1, SUCCEEDED)
        except StaleFence:
            pass
        else:
            raise AssertionError("stale finish accepted on an OUTCOME_UNKNOWN effectful job")
        assert st.get(ejid)["state"] == OUTCOME_UNKNOWN, f"effectful state {st.get(ejid)['state']}"
    return (f"fence 1 refused on {len(STALE_VERBS)} verbs ({', '.join(STALE_VERBS)}); RUNNING f2 worker-B kept, no "
            f"fence-1 result/progress row; cross-process put_result refused (StaleFence); fence 2 progress, "
            f"put_result, finish SUCCEEDED written; effectful lapse -> OUTCOME_UNKNOWN, stale finish refused")


drill("V-DJ-ADV-MUT-FENCE", store_mod, "_FENCE_CHECK", False, probe_stale_fence)


# ============================================================ fault 3: duplicate enqueue / repeat call
def probe_repeat_enqueue() -> None:
    with DurableJobStore(fresh_db()) as st:
        k = key()
        a = st.enqueue("m-adv", "fault3", k, "1", PURE, payload={"argv": [PY, "-c", "pass"]})
        b = st.enqueue("m-adv", "fault3", k, "1", PURE, payload={"argv": [PY, "-c", "pass"]})
        rows = st.con.execute("SELECT COUNT(*) FROM job WHERE mission_id='m-adv' AND kind='fault3' AND"
                              " idempotency_key=?", (k,)).fetchone()[0]
        if not (a[0] == b[0] and (a[1], b[1]) == (True, False) and rows == 1):
            raise AssertionError(f"repeat enqueue: first {a}, second {b}, {rows} job rows for the key")
        enq = [e for e in st.events(a[0]) if e["reason"].startswith("enqueued")]
        if len(enq) != 1:
            raise AssertionError(f"{len(enq)} enqueued events for one job")


def _enqueue_argv(db: str, k: str) -> list:
    return [PY, JOB, "--db", db, "enqueue", "--mission", "m-adv", "--kind", "fault3-cli", "--key", k,
            "--input-version", "1", "--json", "--", PY, "-c", "pass"]


@gate("V-DJ-ADV-03-DUPLICATE-ENQUEUE")
def _():
    probe_repeat_enqueue()
    db = fresh_db()
    # input_version pole: a new version is a new job, the old one INVALIDATED, a sibling key untouched
    with DurableJobStore(db) as st:
        k, sib = key(), key()
        old, _ = st.enqueue("m-adv", "fault3", k, "1", PURE, payload={"argv": [PY, "-c", "pass"]})
        other, _ = st.enqueue("m-adv", "fault3", sib, "1", PURE, payload={"argv": [PY, "-c", "pass"]})
        new, created = st.enqueue("m-adv", "fault3", k, "2", PURE, payload={"argv": [PY, "-c", "pass"]})
        assert new != old and created, "a new input_version must be a new job"
        assert st.get(old)["state"] == "INVALIDATED", f"old version state {st.get(old)['state']}"
        assert st.get(other)["state"] == QUEUED, f"sibling key touched: {st.get(other)['state']}"
    # sequential CLI pole
    k = key()
    outs = []
    for _i in range(2):
        p = job_cli(db, *_enqueue_argv(db, k)[4:])
        assert p.returncode == 0, f"job.py enqueue exit {p.returncode}: {p.stderr[-300:]}"
        outs.append(json.loads(p.stdout))
    assert outs[0]["job_id"] == outs[1]["job_id"] and [o["created"] for o in outs] == [True, False], \
        f"sequential CLI enqueue: {[(o['job_id'], o['created']) for o in outs]}"
    seq_jid = outs[0]["job_id"]
    # concurrent pole: 4 processes started before any is waited on
    kc = key()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    procs = [subprocess.Popen(_enqueue_argv(db, kc), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                              env=env, cwd=str(ROOT)) for _ in range(4)]
    for p in procs:
        register(p.pid)
    got = []
    for p in procs:
        out, err = p.communicate(timeout=120)
        assert p.returncode == 0, f"concurrent enqueue exit {p.returncode}: {err[-300:]}"
        got.append(json.loads(out))
    ids = {g["job_id"] for g in got}
    n_created = sum(1 for g in got if g["created"] is True)
    with DurableJobStore(db) as st:
        rows = st.con.execute("SELECT COUNT(*) FROM job WHERE idempotency_key=?", (kc,)).fetchone()[0]
    assert len(ids) == 1 and n_created == 1 and rows == 1, \
        f"concurrent enqueue: ids {ids}, created:true x{n_created}, {rows} rows"
    # repeat after a terminal: the work does not run again
    r = job_cli(db, "run", seq_jid, "--json", env_extra={"CPP_RESOURCE_ADMISSION": "off"})
    assert r.returncode == 0, f"job.py run exit {r.returncode}: {r.stderr[-300:]}"
    assert json.loads(r.stdout)["state"] == SUCCEEDED, f"run: {r.stdout[-300:]}"
    again = job_cli(db, *_enqueue_argv(db, k)[4:])
    o = json.loads(again.stdout)
    with DurableJobStore(db) as st:
        j = st.get(seq_jid)
    assert o["job_id"] == seq_jid and o["created"] is False and o["state"] == SUCCEEDED and j["attempts"] == 1, \
        f"repeat after SUCCEEDED: {o}, attempts {j['attempts']}"
    return ("in-process repeat -> same id, created (True, False), 1 row, 1 enqueued event; new input_version -> "
            "new job, old INVALIDATED, sibling QUEUED; 2 sequential job.py enqueue -> same id, created true/false; "
            f"4 concurrent job.py enqueue -> 1 id, created:true x{n_created}, {rows} row; repeat after SUCCEEDED -> "
            f"created false, attempts {j['attempts']}")


drill("V-DJ-ADV-MUT-DEDUPE", store_mod, "_DEDUPE_ENQUEUE", False, probe_repeat_enqueue)


# ============================================================ shared payloads for faults 4-13
SLEEPER = [PY, "-c", "import time; time.sleep(60)"]
SLEEP30 = [PY, "-c", "import time; time.sleep(30)"]
QUICK = [PY, "-c", "print('ok')"]
ADM_OFF = {"CPP_RESOURCE_ADMISSION": "off"}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def spawn_sleeper():
    p = subprocess.Popen(SLEEPER, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         **procident.popen_group_kwargs())
    ident = wait_until(lambda: register(p.pid), 10)
    if ident is None or ident.cmdline_sha256 is None or ident.created is None:
        raise RuntimeError(f"sleeper identity unreadable: {ident}")  # a broken setup is never a red probe
    return p, ident


def stop_sleeper(p, ident) -> None:
    kill_registered_survivors([ident])
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def attempt_ident(att: dict) -> procident.ProcIdent:
    """The identity an attempt recorded; registered so the atexit reaper may stop it (same_process-checked)."""
    ident = procident.ProcIdent(att["pid"], att["proc_created"], att["cmdline_sha256"])
    if ident not in SPAWNED:
        SPAWNED.append(ident)
    return ident


def finished_job(st, mission: str, kind: str, k: str, body: bytes = b"ok", *, manifest=None, cls=PURE) -> tuple:
    jid, _ = st.enqueue(mission, kind, k, "1", cls, payload={"argv": QUICK})
    f = st.claim(jid, "worker-A")
    rid = st.put_result(jid, f, body, manifest=manifest)
    st.finish(jid, f, SUCCEEDED)
    return jid, rid


# ============================================================ fault 4: PID recycling
def _forged(real: procident.ProcIdent) -> tuple:
    return (procident.ProcIdent(real.pid, real.created + 5.0, real.cmdline_sha256),
            procident.ProcIdent(real.pid, real.created, "0" * 64))


def probe_pid_identity() -> None:
    p, real = spawn_sleeper()
    try:
        forged_created, _ = _forged(real)
        res = procident.kill_tree(forged_created)
        alive = procident.is_alive(real)
        if res.get("killed") or not alive or "not the recorded process" not in str(res.get("reason")):
            raise AssertionError(f"kill_tree on a forged creation time: killed={res.get('killed')} "
                                 f"({res.get('reason')}); the real process alive={alive}")
    finally:
        stop_sleeper(p, real)


@gate("V-DJ-ADV-04-PID-RECYCLE")
def _():
    probe_pid_identity()
    p, real = spawn_sleeper()
    try:
        forged_created, forged_cmd = _forged(real)
        for f in (forged_created, forged_cmd):
            assert not procident.is_alive(f), f"a forged identity reads alive: {f}"
            assert not procident.same_process(f, real) and not procident.same_process(real, f), f"same_process {f}"
            res = procident.kill_tree(f)
            assert res["killed"] is False and "not the recorded process" in res["reason"], f"kill_tree(forged) {res}"
            assert procident.is_alive(real), "the real process died from a kill aimed at a forged identity"
        mission = "m-adv-04"
        with DurableJobStore(fresh_db()) as st:
            forged_job, _ = st.enqueue(mission, "fault4", key(), "1", PURE, payload={"argv": SLEEPER})
            f1 = st.claim(forged_job, "worker-forged", lease_s=600)
            st.record_process(forged_job, f1, pid=forged_created.pid, proc_created=forged_created.created,
                              cmdline_sha256=forged_created.cmdline_sha256)
            v = dji.store_verdict(mission, st)
            assert v["running"] == [] and v["verdict"] == "CLEAR", f"a forged identity held the mission: {v}"
            real_job, _ = st.enqueue(mission, "fault4", key(), "1", PURE, payload={"argv": SLEEPER})
            f2 = st.claim(real_job, "worker-real", lease_s=600)
            st.record_process(real_job, f2, pid=real.pid, proc_created=real.created,
                              cmdline_sha256=real.cmdline_sha256)
            v2 = dji.store_verdict(mission, st)
            assert v2["running"] == [real_job] and v2["verdict"] == "HOLD", f"the real identity did not hold: {v2}"
    finally:
        stop_sleeper(p, real)
    return ("live pid with created+5s or a foreign cmdline hash: not alive, never same_process, kill_tree refused "
            "('not the recorded process'), real sleeper survived both; RUNNING job with the forged identity -> "
            "store_verdict CLEAR (no HOLD); same pid with the true identity -> HOLD")


drill("V-DJ-ADV-MUT-PID-IDENTITY", procident, "_CHECK_CREATE_TIME", False, probe_pid_identity)


# ============================================================ fault 5: timeout on an effectful class
def _enqueue_cli(db: str, mission: str, kind: str, cls: str, argv: list, *extra) -> str:
    p = job_cli(db, "enqueue", "--mission", mission, "--kind", kind, "--key", key(), "--input-version", "1",
                "--class", cls, *extra, "--json", "--", *argv)
    assert p.returncode == 0, f"job.py enqueue exit {p.returncode}: {p.stderr[-300:]}"
    return json.loads(p.stdout)["job_id"]


def _run_past_timeout(db: str, cls: str) -> tuple:
    jid = _enqueue_cli(db, "m-adv-05", "fault5", cls, SLEEP30, "--timeout", "1")
    r = job_cli(db, "run", jid, "--json", env_extra=ADM_OFF, timeout=120)
    out = json.loads(r.stdout)
    with DurableJobStore(db) as st:
        child = attempt_ident(st.attempts(jid)[0])
    return jid, r.returncode, out, child


def probe_effectful_timeout_unknown() -> None:
    clk = FakeClock()
    with DurableJobStore(fresh_db(), clock=clk.now) as st:
        jid, _ = st.enqueue("m-adv", "fault5", key(), "1", EFFECTFUL_UNSAFE, payload={"argv": SLEEP30})
        f = st.claim(jid, "worker-A", lease_s=60)
        got = st.timeout(jid, f, reason="probe")
        if got != OUTCOME_UNKNOWN or st.get(jid)["state"] != OUTCOME_UNKNOWN:
            raise AssertionError(f"an effectful-unsafe timeout landed {got}, expected OUTCOME_UNKNOWN")


def probe_unsafe_not_retried() -> None:
    clk = FakeClock()
    with DurableJobStore(fresh_db(), clock=clk.now) as st:
        jid, _ = st.enqueue("m-adv", "fault5", key(), "1", EFFECTFUL_UNSAFE, payload={"argv": SLEEP30})
        f = st.claim(jid, "worker-A", lease_s=60)
        if st.timeout(jid, f, reason="probe") != OUTCOME_UNKNOWN:
            raise RuntimeError("setup: the timeout must land OUTCOME_UNKNOWN")
        try:
            st.transition(jid, QUEUED, actor="adv", reason="auto retry")
        except IllegalTransition:
            return
        raise AssertionError("an effectful-unsafe OUTCOME_UNKNOWN job was re-queued automatically")


@gate("V-DJ-ADV-05-EFFECTFUL-TIMEOUT")
def _():
    probe_effectful_timeout_unknown()
    probe_unsafe_not_retried()
    db = fresh_db()
    seen = {}
    for cls, want, retry in ((EFFECTFUL_UNSAFE, OUTCOME_UNKNOWN, False), (PURE, FAILED, True),
                             (EFFECTFUL_IDEMPOTENT, OUTCOME_UNKNOWN, True)):
        jid, rc, out, child = _run_past_timeout(db, cls)
        assert rc != 0 and out["state"] == want and out["kill"]["killed"] is True, \
            f"{cls}: job.py run exit {rc}, {out.get('state')}, kill {out.get('kill')}"
        assert wait_until(lambda: not procident.is_alive(child), 5), f"{cls}: the timed-out child survived"
        with DurableJobStore(db) as st:
            try:
                st.transition(jid, QUEUED, actor="adv", reason="retry")
                requeued = True
            except IllegalTransition:
                requeued = False
            assert requeued is retry, f"{cls} in {want}: re-queue {'allowed' if requeued else 'refused'}"
        if not retry:
            ls = job_cli(db, "list", "--state", "QUEUED", "--json")
            assert jid not in {j["job_id"] for j in json.loads(ls.stdout)["jobs"]}, "the unsafe job is listed QUEUED"
        seen[cls] = f"{want} ({out['kill']['reason']}), re-queue {'allowed' if retry else 'refused'}"
    return ("real job.py run past --timeout 1 (child sleeping 30 s): " + "; ".join(f"{c} -> {s}" for c, s in
                                                                                   seen.items())
            + "; the recorded child is dead each time; the unsafe job is not in `job.py list --state QUEUED`")


drill("V-DJ-ADV-MUT-TIMEOUT-UNKNOWN", store_mod, "_EFFECTFUL_TIMEOUT_UNKNOWN", False, probe_effectful_timeout_unknown)
drill("V-DJ-ADV-MUT-UNSAFE-RETRY", store_mod, "_UNSAFE_NO_AUTO_RETRY", False, probe_unsafe_not_retried)


# ============================================================ fault 6: cancel race
def probe_cancel_keeps_terminal() -> None:
    with DurableJobStore(fresh_db()) as st:
        k = key()
        jid, rid = finished_job(st, "m-adv", "fault6", k)
        got = st.request_cancel(jid, actor="adv", reason="late cancel")
        state = st.get(jid)["state"]
        cur = st.current_result("m-adv", "fault6", k)
        if got != SUCCEEDED or state != SUCCEEDED:
            raise AssertionError(f"a cancel rewrote a SUCCEEDED job to {state}")
        if not cur or cur["result_id"] != rid:
            raise AssertionError("the terminal's result is no longer current after a cancel")


def _terminal_moves(st, jid: str) -> list:
    """Events that MOVE a job into a terminal (a same-state note such as `cancel requested` is not a move)."""
    return [e for e in st.events(jid) if e["to_state"] in TERMINAL and e["from_state"] != e["to_state"]]


@gate("V-DJ-ADV-06-CANCEL-RACE")
def _():
    probe_cancel_keeps_terminal()
    db = fresh_db()
    # terminal first, through the CLI
    jid = _enqueue_cli(db, "m-adv-06", "fault6", PURE, QUICK)
    r = job_cli(db, "run", jid, "--json", env_extra=ADM_OFF)
    assert r.returncode == 0 and json.loads(r.stdout)["state"] == SUCCEEDED, f"run: {r.stdout[-200:]}"
    c = job_cli(db, "cancel", jid, "--json")
    cj = json.loads(c.stdout)
    assert c.returncode == 0 and cj["state"] == SUCCEEDED and cj["outcome"] == "already_terminal", f"cancel: {cj}"
    with DurableJobStore(db) as st:
        j = st.get(jid)
        rows = st.results(jid)
        cur = st.current_result(j["mission_id"], j["kind"], j["idempotency_key"])
        assert len(rows) == 1 and rows[0]["status"] == "CURRENT" and cur and cur["result_id"] == rows[0]["result_id"], \
            f"result after a late cancel: {rows}"
    # cancel first: the running attempt is only flagged; its own terminal wins; a later CANCELLED is stale
    with DurableJobStore(fresh_db()) as st:
        cjid, _ = st.enqueue("m-adv-06", "fault6", key(), "1", PURE, payload={"argv": QUICK})
        f = st.claim(cjid, "worker-A")
        assert st.request_cancel(cjid, actor="adv") == RUNNING and st.get(cjid)["cancel_requested"], "flag only"
        st.finish(cjid, f, SUCCEEDED, reason="attempt finished first")
        try:
            st.finish(cjid, f, CANCELLED)
        except StaleFence:
            pass
        else:
            raise AssertionError("a finish(CANCELLED) after the attempt's SUCCEEDED was accepted")
        assert st.get(cjid)["state"] == SUCCEEDED and len(_terminal_moves(st, cjid)) == 1
    # the race: run and cancel started together, 10 rounds
    rdb = fresh_db()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **ADM_OFF}
    jids = []
    with DurableJobStore(rdb) as st:
        for _i in range(10):
            jids.append(st.enqueue("m-adv-06", "race", key(), "1", PURE, payload={"argv": QUICK})[0])
    for rj in jids:
        procs = [subprocess.Popen([PY, JOB, "--db", rdb, verb, rj, "--json"], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, env=env, cwd=str(ROOT))
                 for verb in ("run", "cancel")]
        for p in procs:
            register(p.pid)
        for p in procs:
            p.communicate(timeout=120)
    tally: dict = {}
    with DurableJobStore(rdb) as st:
        for rj in jids:
            state = st.get(rj)["state"]
            moves = _terminal_moves(st, rj)
            assert state in TERMINAL and len(moves) == 1, f"race job {rj[:8]}: {state}, terminal moves {len(moves)}"
            tally[state] = tally.get(state, 0) + 1
        assert not st.list(states=[RUNNING]), "a race job was left RUNNING"
    return ("late cancel on SUCCEEDED -> already_terminal, result CURRENT; cancel while RUNNING -> flag, attempt "
            f"SUCCEEDED, later finish(CANCELLED) StaleFence; 10 run/cancel races -> one terminal each {tally}, none "
            "RUNNING")


drill("V-DJ-ADV-MUT-CANCEL-TERMINAL", store_mod, "_CANCEL_PRE_RUN_ONLY", False, probe_cancel_keeps_terminal)


# ============================================================ fault 7: torn or corrupt result
def tear(db: str, rid: str) -> None:
    """A torn page at rest: raw sqlite3 drops the immutability trigger and appends one byte to the body. Reopening a
    DurableJobStore recreates the trigger (CREATE TRIGGER IF NOT EXISTS)."""
    con = sqlite3.connect(db)
    try:
        con.execute("DROP TRIGGER IF EXISTS result_no_update")
        body = con.execute("SELECT body FROM result WHERE result_id=?", (rid,)).fetchone()[0]
        con.execute("UPDATE result SET body=? WHERE result_id=?", (bytes(body) + b"!", rid))
        con.commit()
    finally:
        con.close()


def probe_torn_body_corrupt() -> None:
    db = fresh_db()
    k = key()
    with DurableJobStore(db) as st:
        _jid, rid = finished_job(st, "m-adv", "fault7", k, b"the answer")
    tear(db, rid)
    with DurableJobStore(db) as st:
        status = st.result(rid)["status"]
        if status != "CORRUPT":
            raise AssertionError(f"a torn body reads {status}, expected CORRUPT")
        if st.current_result("m-adv", "fault7", k) is not None:
            raise AssertionError("current_result returned a torn result")


def probe_manifest_mismatch() -> None:
    with DurableJobStore(fresh_db()) as st:
        _jid, rid = finished_job(st, "m-adv", "fault7", key(), b"payload", manifest={"local_sha256": "0" * 64})
        v = st.verify_result(rid)
    if v["manifest_ok"] or v["ok"]:
        raise AssertionError(f"a manifest local_sha256 mismatch passed verify_result: {v}")


@gate("V-DJ-ADV-07-CORRUPT-RESULT")
def _():
    probe_torn_body_corrupt()
    probe_manifest_mismatch()
    mission = "m-adv-07"
    consumer = dji.consumer_for(mission)
    db = fresh_db()
    k = key()
    with DurableJobStore(db) as st:
        jid, rid = finished_job(st, mission, "fault7", k, b"the answer")
        assert st.result(rid)["status"] == "CURRENT" and st.verify_result(rid)["ok"], "an intact body must be CURRENT"
    tear(db, rid)
    with DurableJobStore(db) as st:
        trig = st.con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name='result_no_update'"
                              ).fetchone()[0]
        assert trig == 1, "reopening the store did not recreate the immutability trigger"
        assert st.result(rid)["status"] == "CORRUPT", f"torn body status {st.result(rid)['status']}"
        assert st.current_result(mission, "fault7", k) is None, "current_result returned the torn result"
        assert rid not in [r["result_id"] for r in st.unconsumed(consumer)], "unconsumed listed the torn result"
        v = st.verify_result(rid)
        assert v["ok"] is False and v["sha_ok"] is False and v["manifest_ok"] is True, f"verify_result {v}"
    cli = job_cli(db, "results", jid, "--json")
    statuses = [r["status"] for r in json.loads(cli.stdout)["results"]]
    assert cli.returncode == 0 and statuses == ["CORRUPT"], f"job.py results statuses {statuses}"
    # manifest poles: clean, artifact changed after put_result, artifact missing, local_sha256 disagreeing
    art = TMP / f"artifact-{key()}.txt"
    art.write_bytes(b"artifact v1")
    man = {"local_sha256": sha(b"payload"), "artifacts": [{"path": art.name, "sha256": sha(b"artifact v1")}]}
    with DurableJobStore(fresh_db()) as st:
        _j, clean = finished_job(st, mission, "fault7-man", key(), b"payload", manifest=man)
        ok = st.verify_result(clean, base=TMP)
        assert ok["ok"] and ok["sha_ok"] and ok["manifest_ok"] and ok["reasons"] == [], f"clean manifest: {ok}"
        art.write_bytes(b"artifact v2, changed after put_result")
        changed = st.verify_result(clean, base=TMP)
        assert changed["sha_ok"] and changed["manifest_ok"] is False and not changed["ok"], f"changed: {changed}"
        art.unlink()
        missing = st.verify_result(clean, base=TMP)
        assert missing["manifest_ok"] is False and "missing" in " ".join(missing["reasons"]), f"missing: {missing}"
        _j, badlocal = finished_job(st, mission, "fault7-man", key(), b"payload", manifest={"local_sha256": "0" * 64})
        bad = st.verify_result(badlocal)
        assert bad["sha_ok"] and bad["manifest_ok"] is False, f"local_sha256 mismatch: {bad}"
    # mission-hold pole (08-PLAN-CHECK W4): delivered, not consumed, then torn
    hdb = fresh_db()
    with DurableJobStore(hdb) as st:
        hjid, _ = st.enqueue(mission, "fault7-hold", key(), "1", PURE, payload={"argv": QUICK})
        hf = st.claim(hjid, "worker-A")
        hrid = dji.complete(st, hjid, hf, b"delivered answer", mission_id=mission)
        before = dji.store_verdict(mission, st)
    assert before["verdict"] == "HOLD" and before["unconsumed"] == [hrid], f"before the tear: {before}"
    tear(hdb, hrid)
    after = dji.safe_verdict(mission, hdb)
    # Measured honest behaviour: the CORRUPT result leaves unconsumed (CURRENT-only), so the hold becomes a CLEAR
    # that names nothing. Asserted as measured; carried to W8 as a false-green finding (08-02 SUMMARY).
    assert after["verdict"] == "CLEAR" and after["unconsumed"] == [] and hrid not in json.dumps(after), \
        f"mission verdict after the tear: {after}"
    return ("torn body (trigger dropped, 1 byte appended) -> CORRUPT, trigger recreated on reopen, current_result "
            "None, not unconsumed, job.py results shows CORRUPT, verify_result sha_ok False; manifest: clean ok, "
            "changed artifact / missing artifact / local_sha256 mismatch -> manifest_ok False; remote fetch sha check "
            "is adapters/remote.py _CHECK_SHA (drill V-DJ-REMOTE-MUT-SHA). W8 FINDING: a delivered-unconsumed "
            "result torn at rest turns the mission HOLD into a CLEAR that does not name it")


drill("V-DJ-ADV-MUT-BODY-SHA", store_mod, "_VERIFY_BODY_SHA", False, probe_torn_body_corrupt)
drill("V-DJ-ADV-MUT-MANIFEST", store_mod, "_VERIFY_MANIFEST", False, probe_manifest_mismatch)


# ============================================================ fault 8: input change mid-run
SLOW_V1 = [PY, "-c", "import time; time.sleep(3); print('v1 done')"]


def probe_stale_input_invalidated() -> None:
    mission = "m-adv-08"
    with DurableJobStore(fresh_db()) as st:
        k, k2 = key(), key()
        _sib, srid = finished_job(st, mission, "fault8", k2, b"sibling")
        _v1, rid1 = finished_job(st, mission, "fault8", k, b"v1 answer")
        st.enqueue(mission, "fault8", k, "2", PURE, payload={"argv": QUICK})
        sib_status = st.result(srid)["status"]
        if sib_status != "CURRENT":
            raise RuntimeError(f"the sibling key's result reads {sib_status}: setup broken")  # never a red probe
        status = st.result(rid1)["status"]
        listed = rid1 in [r["result_id"] for r in st.unconsumed(dji.consumer_for(mission))]
        if status != INVALIDATED or listed or st.current_result(mission, "fault8", k) is not None:
            raise AssertionError(f"the superseded v1 result reads {status}, listed unconsumed={listed}")


@gate("V-DJ-ADV-08-INPUT-CHANGE-MIDRUN")
def _():
    probe_stale_input_invalidated()
    mission = "m-adv-08"
    db = fresh_db()
    k, k2 = key(), key()
    with DurableJobStore(db) as st:
        _sib, srid = finished_job(st, mission, "fault8", k2, b"sibling")
        v1, _ = st.enqueue(mission, "fault8", k, "1", PURE, payload={"argv": SLOW_V1})
    worker = subprocess.Popen([PY, JOB, "--db", db, "run", v1, "--json"], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, cwd=str(ROOT),
                              env={**os.environ, "PYTHONIOENCODING": "utf-8", **ADM_OFF},
                              **procident.popen_group_kwargs())
    wid = register(worker.pid)
    try:
        with DurableJobStore(db) as st:
            def running_with_pid():
                att = st.attempts(v1)
                return att[0] if st.get(v1)["state"] == RUNNING and att and att[0]["pid"] else None
            att = wait_until(running_with_pid, 30)
            assert att, f"v1 never reached RUNNING with a recorded pid: {st.get(v1)['state']}"
            child = attempt_ident(att)
            _v2, created = st.enqueue(mission, "fault8", k, "2", PURE, payload={"argv": QUICK})
            assert created and st.get(v1)["state"] == INVALIDATED, f"v1 after the new input: {st.get(v1)['state']}"
            child_alive = procident.is_alive(child)
        out, err = worker.communicate(timeout=60)
        assert worker.returncode == 2 and "StaleFence" in err, f"worker exit {worker.returncode}: {err[-300:]}"
        with DurableJobStore(db) as st:
            assert st.results(v1) == [], f"a superseded attempt wrote a result: {st.results(v1)}"
            assert st.current_result(mission, "fault8", k) is None, "a current result exists for the superseded key"
            assert st.result(srid)["status"] == "CURRENT", "the sibling key's result was touched"
    finally:
        if worker.poll() is None:
            kill_registered_survivors([wid] if wid else [])
            worker.wait(timeout=10)
    return ("v1 RUNNING in a real job.py run; enqueue v2 -> v1 INVALIDATED at once; the worker's write refused "
            "(exit 2, StaleFence), no v1 result, current_result(k) None, sibling CURRENT. W8 FINDING: the "
            f"superseded v1 child is not stopped (alive right after the invalidation: {child_alive}); it runs to "
            "completion and only its write is refused")


drill("V-DJ-ADV-MUT-INPUT-VERSION-MIDRUN", store_mod, "_CHECK_INPUT_VERSION", False, probe_stale_input_invalidated)


from modules.durable_job import admission  # noqa: E402
from modules.durable_job.adapters import BLOCKED  # noqa: E402
from modules.durable_job.adapters import messages_async as ma  # noqa: E402
from modules.durable_job.adapters.managed_agents import ManagedAgentsAdapter  # noqa: E402


# ============================================================ fault 9: concurrent writers
F9_M = 25
# One worker process: open the store, wait for the shared start file, enqueue the same M keys, then try to claim
# every job in its OWN order (a per-worker seeded shuffle, so claims contend across the whole list instead of the
# worker that is ahead taking every job). ROOT, db, worker name, M and the start file travel as argv. Prints one JSON
# line {claimed, errors}.
WORKER9 = (
    "import json, os, random, sys, time\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from modules.durable_job.store import DurableJobStore, IllegalTransition\n"
    "db, name, m, go, nproc = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6])\n"
    "st = DurableJobStore(db)\n"
    "end = time.time() + 60\n"
    "while not os.path.exists(go) and time.time() < end:\n"
    "    time.sleep(0.005)\n"
    "claimed, errors, ids = [], [], []\n"
    "rng = random.Random(name)\n"
    "for i in range(m):\n"
    "    try:\n"
    "        ids.append(st.enqueue('m-adv-09', 'fault9', f'k{i}', '1', 'pure', payload={'argv': []})[0])\n"
    "    except Exception as exc:\n"
    "        errors.append(f'enqueue {type(exc).__name__}: {exc}')\n"
    "    time.sleep(rng.random() * 0.004)\n"
    "rng.shuffle(ids)\n"
    "open(go + '.ready.' + name, 'w').close()\n"
    "end2 = time.time() + 60\n"
    "while sum(os.path.exists(go + '.ready.w' + str(k)) for k in range(nproc)) < nproc and time.time() < end2:\n"
    "    time.sleep(0.002)\n"
    "for jid in ids:\n"
    "    try:\n"
    "        st.claim(jid, name, lease_s=600)\n"
    "        claimed.append(jid)\n"
    "    except IllegalTransition:\n"
    "        pass\n"
    "    except Exception as exc:\n"
    "        errors.append(f'claim {type(exc).__name__}: {exc}')\n"
    "    time.sleep(rng.random() * 0.004)\n"
    "st.close()\n"
    "print(json.dumps({'claimed': claimed, 'errors': errors}))\n"
)


def f9_sizing() -> tuple:
    cpu = os.cpu_count() or 2
    n = max(2, min(6, cpu - 1))
    avail = psutil.virtual_memory().available / 1048576
    floor = admission._ra().floor_mb(None)
    why = f"cpu {cpu} -> N {n}; RAM available {avail:.0f} MB vs floor {floor} MB + N x 60"
    if avail < floor + n * 60:
        n = 2
        why += ": not met, N reduced to 2"
    else:
        why += ": met"
    return n, why


def f9_contention_problem(sets: list):
    """None when at least two distinct claimer processes each claimed work; else why the proof is vacuous. With every
    claim on one process the disjoint-union check below passes without any contention having happened (08 W1)."""
    claimers = sum(1 for s in sets if s)
    if claimers < 2:
        return (f"only {claimers} of {len(sets)} claimer processes claimed any job (per-worker claims "
                f"{[len(s) for s in sets]}): the contention proof is vacuous")
    return None


def probe_double_claim() -> None:
    db = fresh_db()
    a, b = DurableJobStore(db), DurableJobStore(db)
    try:
        jid, _ = a.enqueue("m-adv", "fault9", key(), "1", PURE, payload={"argv": QUICK})
        fa = a.claim(jid, "worker-A")
        try:
            fb = b.claim(jid, "worker-B")
        except IllegalTransition:
            return
        raise AssertionError(f"one job claimed by two connections: fences {fa} and {fb}")
    finally:
        a.close()
        b.close()


@gate("V-DJ-ADV-09-CONCURRENT-WRITERS")
def _():
    probe_double_claim()
    n, why = f9_sizing()
    db = fresh_db()
    DurableJobStore(db).close()  # schema first, so the hammer measures enqueue/claim, not table creation
    go = TMP / f"go-{key()}"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    procs = [subprocess.Popen([PY, "-c", WORKER9, str(ROOT), db, f"w{i}", str(F9_M), str(go), str(n)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=str(ROOT))
             for i in range(n)]
    for p in procs:
        register(p.pid)
    time.sleep(1.5)  # every worker has its store open and is polling for the start file
    go.write_text("go", encoding="utf-8")
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=180)
        assert p.returncode == 0 and "OperationalError" not in err, f"worker exit {p.returncode}: {err[-300:]}"
        outs.append(json.loads(out.strip().splitlines()[-1]))
    errors = [e for o in outs for e in o["errors"]]
    assert errors == [], f"worker errors: {errors[:3]}"
    sets = [set(o["claimed"]) for o in outs]
    union = set().union(*sets)
    problem = f9_contention_problem(sets)
    assert problem is None, problem
    with DurableJobStore(db) as st:
        rows = st.list(mission_id="m-adv-09")
        assert len(rows) == F9_M, f"{len(rows)} job rows for {F9_M} keys"
        assert sum(len(s) for s in sets) == len(union) == F9_M and union == {r["job_id"] for r in rows}, \
            f"claims: {[len(s) for s in sets]}, union {len(union)} of {F9_M}"
        for r in rows:
            att = st.attempts(r["job_id"])
            run_events = [e for e in st.events(r["job_id"]) if e["to_state"] == RUNNING]
            assert (r["attempts"], r["fence"], len(att), len(run_events)) == (1, 1, 1, 1), \
                f"job {r['job_id'][:8]}: attempts {r['attempts']}, fence {r['fence']}, {len(att)} attempt rows, " \
                f"{len(run_events)} RUNNING events"
        seqs = [row[0] for row in st.con.execute("SELECT seq FROM event ORDER BY rowid")]
        assert all(b > a for a, b in zip(seqs, seqs[1:])), "event seq is not strictly increasing"
    return (f"N={n} processes x M={F9_M} keys ({why}); all exit 0, no OperationalError; {len(rows)} job rows; "
            f"claims per worker {sorted(len(s) for s in sets)} disjoint ({sum(1 for s in sets if s)} claimers, "
            f"second barrier before the claim phase), union {len(union)}; every job attempts 1, "
            f"fence 1, 1 attempt row, 1 RUNNING event; {len(seqs)} event seqs strictly increasing")


@gate("V-DJ-ADV-09B-CONTENTION-NEEDS-TWO-CLAIMERS")
def _():
    """Negative control for the claimer-count assertion of V-DJ-ADV-09: a run where one process claimed all jobs is
    reported, a run with two claimers is accepted, and an empty claim list is reported."""
    one = f9_contention_problem([set(f"j{i}" for i in range(F9_M)), set(), set()])
    two = f9_contention_problem([{"j0", "j1"}, {"j2"}, set()])
    none = f9_contention_problem([set(), set()])
    assert one and "only 1 of 3" in one, f"one claimer read as contention: {one}"
    assert two is None, f"two claimers refused: {two}"
    assert none and "only 0 of 2" in none, f"no claimer read as contention: {none}"
    return "one claimer of 3 and zero of 2 are reported as a vacuous proof; two claimers are accepted"


drill("V-DJ-ADV-MUT-DOUBLE-CLAIM", store_mod, "_CLAIM_REQUIRES_CLAIMABLE", False, probe_double_claim)


# ============================================================ fault 10: dependency faults (W4 semantics)
def _dep(st, k: str, *, deps=(), version: str = "1", cls=PURE, mission: str = "m-adv-10") -> str:
    return st.enqueue(mission, "fault10", k, version, cls, payload={"argv": QUICK}, depends_on=list(deps))[0]


def _succeed(st, jid: str) -> None:
    f = st.claim(jid, "worker-A")
    st.put_result(jid, f, b"ok")
    st.finish(jid, f, SUCCEEDED)


def _row_count(st) -> int:
    return st.con.execute("SELECT COUNT(*) FROM job").fetchone()[0]


def probe_dep_cycle() -> None:
    with DurableJobStore(fresh_db()) as st:
        self_id = store_mod.job_id_for("m-adv-10", "fault10", "self", "1")
        a_id = store_mod.job_id_for("m-adv-10", "fault10", "a", "1")
        b = _dep(st, "b", deps=[a_id])          # B depends on A (A not enqueued yet: WAITING_DEP)
        for k, deps in (("self", [self_id]), ("a", [b])):   # self-dependency; A depending on B closes a 2-cycle
            before = _row_count(st)
            try:
                _dep(st, k, deps=deps)
            except store_mod.DurableJobError as exc:
                if "dependency cycle" in str(exc) and _row_count(st) == before:
                    continue
                raise RuntimeError(f"cycle refusal malformed: {exc}") from exc
            raise AssertionError(f"a dependency cycle was accepted at enqueue ({k} depends on {deps[0][:8]})")


def probe_dep_cascade() -> None:
    with DurableJobStore(fresh_db()) as st:
        a = _dep(st, key())
        b = _dep(st, key(), deps=[a])
        c = _dep(st, key(), deps=[b])
        if (st.get(b)["state"], st.get(c)["state"]) != ("WAITING_DEP", "WAITING_DEP"):
            raise RuntimeError("setup: B and C must wait on A")
        st.request_cancel(a, actor="adv", reason="cancel the root")
        states = (st.get(a)["state"], st.get(b)["state"], st.get(c)["state"])
        if states != (CANCELLED, CANCELLED, CANCELLED):
            raise AssertionError(f"a CANCELLED dependency did not cascade: A, B, C = {states}")


def probe_dep_closure() -> None:
    with DurableJobStore(fresh_db()) as st:
        ka = key()
        a1 = _dep(st, ka)
        _succeed(st, a1)
        b1 = _dep(st, key(), deps=[a1])
        if st.get(b1)["state"] != QUEUED:
            raise RuntimeError("setup: B on a SUCCEEDED A must be QUEUED")
        _dep(st, ka, version="2")
        state, reason = st.get(b1)["state"], st.events(b1)[-1]["reason"]
        if state != INVALIDATED or a1 not in reason:
            raise AssertionError(f"B on a superseded A reads {state} ({reason[:80]})")


@gate("V-DJ-ADV-10-DEPENDENCY-FAULTS")
def _():
    probe_dep_cycle()
    probe_dep_cascade()
    probe_dep_closure()
    db = fresh_db()
    # cycle through the CLI: A (in-process) depends on B's future id; `job.py enqueue B --depends-on A` closes it
    b_id = store_mod.job_id_for("m-adv-10", "fault10-cli", "b", "1")
    with DurableJobStore(db) as st:
        a = st.enqueue("m-adv-10", "fault10-cli", "a", "1", PURE, payload={"argv": QUICK}, depends_on=[b_id])[0]
        before = _row_count(st)
    p = job_cli(db, "enqueue", "--mission", "m-adv-10", "--kind", "fault10-cli", "--key", "b", "--input-version", "1",
                "--depends-on", a, "--json", "--", *QUICK)
    with DurableJobStore(db) as st:
        after = _row_count(st)
    assert p.returncode == 2 and "dependency cycle" in (p.stdout + p.stderr) and after == before, \
        f"CLI cycle: exit {p.returncode}, rows {before} -> {after}"
    ddb = fresh_db()
    with DurableJobStore(ddb) as st:
        # FAILED dependency: dependents WAIT (05-CONTEXT line 52), named by blocking_deps; a retry that succeeds unblocks
        fa = _dep(st, key())
        fb = _dep(st, key(), deps=[fa])
        f = st.claim(fa, "worker-A")
        st.finish(fa, f, FAILED, reason="dependency failed")
        assert st.get(fb)["state"] == "WAITING_DEP", f"B on a FAILED A: {st.get(fb)['state']}"
        assert st.blocking_deps(fb) == [{"job_id": fa, "state": FAILED}], st.blocking_deps(fb)
        cli = job_cli(ddb, "status", fb, "--json")
        assert json.loads(cli.stdout)["blocking_deps"] == [{"job_id": fa, "state": FAILED}], cli.stdout[-200:]
        st.transition(fa, QUEUED, actor="adv", reason="retry")
        _succeed(st, fa)
        assert st.get(fb)["state"] == QUEUED, f"B after A's retry SUCCEEDED: {st.get(fb)['state']}"
        # OUTCOME_UNKNOWN effectful-unsafe dependency: dependents WAIT, and A is not auto-retryable
        ua = _dep(st, key(), cls=EFFECTFUL_UNSAFE)
        ub = _dep(st, key(), deps=[ua])
        assert st.timeout(ua, st.claim(ua, "worker-A")) == OUTCOME_UNKNOWN
        assert st.get(ub)["state"] == "WAITING_DEP" and \
            st.blocking_deps(ub) == [{"job_id": ua, "state": OUTCOME_UNKNOWN}], st.blocking_deps(ub)
        assert st.get(ua)["retry_allowed"] is False, "an effectful-unsafe OUTCOME_UNKNOWN dependency is retryable"
        # invalidated dependency: the closure is invalidated, the re-enqueued dependent waits on the NEW input
        ka, kb = key(), key()
        unrelated = _dep(st, key())
        u_before = (st.get(unrelated)["state"], len(st.events(unrelated)))
        a1 = _dep(st, ka)
        _succeed(st, a1)
        b1 = _dep(st, kb, deps=[a1])
        a2 = _dep(st, ka, version="2")
        assert st.get(a1)["state"] == INVALIDATED and st.get(b1)["state"] == INVALIDATED, "closure not invalidated"
        assert a1 in st.events(b1)[-1]["reason"], f"B's invalidation does not name its dependency: {st.events(b1)[-1]}"
        b2 = _dep(st, kb, version="2", deps=[a2])
        assert st.get(b2)["state"] == "WAITING_DEP", f"B v2 on A v2 (QUEUED): {st.get(b2)['state']}"
        _succeed(st, a2)
        assert st.get(b2)["state"] == QUEUED, f"B v2 after A v2 SUCCEEDED: {st.get(b2)['state']}"
        assert (st.get(unrelated)["state"], len(st.events(unrelated))) == u_before, "an unrelated job was touched"
    return ("certifies 05-CONTEXT line 52 (the W4 semantics; D1 item 10 as amended by 08-PLAN-CHECK W1) for FAILED "
            "dependencies: self- and 2-cycles refused in-process and through job.py enqueue --depends-on (exit 2, no "
            "row); CANCELLED A cascades to B and C; FAILED A leaves B WAITING_DEP with blocking_deps [A FAILED] (job.py "
            "status shows it), A retried to SUCCEEDED -> B QUEUED; effectful-unsafe A OUTCOME_UNKNOWN -> B WAITING_DEP, "
            "A not retryable; A at v2 -> A and B INVALIDATED naming A, B v2 on A v2 WAITING_DEP then QUEUED; an "
            "unrelated job untouched")


drill("V-DJ-ADV-MUT-DEP-CYCLE", store_mod, "_CHECK_CYCLES", False, probe_dep_cycle)
drill("V-DJ-ADV-MUT-DEP-CLOSURE", store_mod, "_INVALIDATE_CLOSURE", False, probe_dep_closure)
drill("V-DJ-ADV-MUT-DEP-CASCADE", store_mod, "_CASCADE_CANCEL", False, probe_dep_cascade)


# ============================================================ fault 11: admission under pressure
F11_CFG = {"per_job_mb": 1500, "admitted_ttl_s": 300}


def reader_at(mb):
    return lambda: {"available_mb": mb, "source": "adv-test"}


def probe_ram_refusal() -> None:
    floor = admission._ra().floor_mb(None)
    with DurableJobStore(fresh_db()) as st:
        jid = _dep(st, key(), mission="m-adv-11")
        res = admission.admit(st, job_ids=[jid], reader=reader_at(floor - 500), cpu_count=8, config=F11_CFG)
        last = st.events(jid)[-1]["reason"]
        if not res["refused"] or st.get(jid)["state"] != QUEUED or not last.startswith("admission refused:"):
            raise AssertionError(f"a low-RAM admit left no refusal: refused {res['refused']}, last event {last[:60]!r}")


@gate("V-DJ-ADV-11-ADMISSION-PRESSURE")
def _():
    probe_ram_refusal()
    floor = admission._ra().floor_mb(None)
    low, high = reader_at(floor - 500), reader_at(floor + 100000)
    clk = FakeClock()   # distinct created_at values: a global admit notes the FIRST job of store.list (created_at, job_id)
    with DurableJobStore(fresh_db(), clock=clk.now) as st:
        jid = _dep(st, key(), mission="m-adv-11")
        res = admission.admit(st, job_ids=[jid], reader=low, cpu_count=8, config=F11_CFG)
        ev = st.events(jid)[-1]["reason"]
        assert st.get(jid)["state"] == QUEUED and res["refused"] and not res["admitted"], res
        for part in ("admission refused:", "REFUSE_LOW_MEMORY", "available_mb", f"floor_mb {floor}"):
            assert part in ev, f"refusal event lacks {part!r}: {ev[:160]}"
        clk.advance(1.0)   # soak run 5 (09-03): two jobs created in one wall-clock tick tie on created_at, job_id decides
        g = _dep(st, key(), mission="m-adv-11")
        n_before = len(st.events(jid))
        gres = admission.admit(st, reader=low, cpu_count=8, config=F11_CFG)  # global admit
        assert gres["refused"] and len(st.events(jid)) == n_before + 1 \
            and st.events(jid)[-1]["reason"].startswith("admission refused:") and st.get(g)["state"] == QUEUED, \
            f"global admit under low RAM: {gres['refused']}"
    with DurableJobStore(fresh_db()) as st:
        jid = _dep(st, key(), mission="m-adv-11")
        res = admission.admit(st, job_ids=[jid], reader=high, cpu_count=8, config=F11_CFG)
        assert res["admitted"] == [jid] and not any("refused" in e["reason"] for e in st.events(jid)), res
    os.environ["CPP_RESOURCE_ADMISSION"] = "off"
    try:
        with DurableJobStore(fresh_db()) as st:
            jid = _dep(st, key(), mission="m-adv-11")
            res = admission.admit(st, job_ids=[jid], reader=low, cpu_count=8, config=F11_CFG)
            assert res["admitted"] == [jid], f"CPP_RESOURCE_ADMISSION=off did not admit: {res}"
    finally:
        os.environ.pop("CPP_RESOURCE_ADMISSION", None)
    return (f"reader at floor-500 ({floor - 500} MB): job stays QUEUED with event 'admission refused: "
            f"REFUSE_LOW_MEMORY available_mb ... floor_mb {floor}' (job_ids admit and global admit); reader at "
            "floor+100000 admits with no refusal event; CPP_RESOURCE_ADMISSION=off admits under the low reader "
            "(env restored)")


@gate("V-DJ-ADV-11B-GLOBAL-REFUSAL-NOTES-FIRST-LISTED-JOB")
def _():
    """The race that failed V-DJ-ADV-11 in soak run 5, made deterministic: two jobs with the SAME created_at, the one
    created first holding the larger job_id. A global admit under low RAM refuses on the first job of store.list and
    notes that job only, so the note lands on the job created second. A gate that assumes creation order fails here."""
    floor = admission._ra().floor_mb(None)
    low = reader_at(floor - 500)
    ids = {k: store_mod.job_id_for("m-adv-11", "fault10", k, "1") for k in (f"tie-{i}" for i in range(40))}
    first_key, second_key = next((a, b) for a in ids for b in ids if a != b and ids[a] > ids[b])
    clk = FakeClock()
    with DurableJobStore(fresh_db(), clock=clk.now) as st:
        first = _dep(st, first_key, mission="m-adv-11")
        second = _dep(st, second_key, mission="m-adv-11")
        listed = [j["job_id"] for j in st.list(states=[QUEUED])]
        assert listed == [second, first], f"a tie on created_at is not broken by job_id: {listed}"
        res = admission.admit(st, reader=low, cpu_count=8, config=F11_CFG)
        assert [r["job_id"] for r in res["refused"]] == [second], f"refusal on {res['refused']}, expected the first listed job"
        notes = {j: [e["reason"] for e in st.events(j) if e["reason"].startswith("admission refused:")] for j in (first, second)}
        assert (len(notes[first]), len(notes[second])) == (0, 1), f"refusal notes per job: { {k[:8]: len(v) for k, v in notes.items()} }"
    return ("two jobs with equal created_at, the first-created holding the larger job_id: store.list orders by job_id, a global "
            "admit under low RAM writes exactly one refusal note and it is on the job created second, so V-DJ-ADV-11 may not "
            "assume creation order")


drill("V-DJ-ADV-MUT-RAM-REFUSAL", admission, "_REFUSE_ON_RAM", False, probe_ram_refusal)


# ============================================================ fault 12: delivery vs consumption across a restart
VERDICT_CODE = ("import json, sys; sys.path.insert(0, sys.argv[1]); "
                "from modules.durable_job import integration as dji; "
                "print(json.dumps(dji.safe_verdict(sys.argv[2], sys.argv[3])))")
EPOCH_CODE = ("import json, sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2]); "
              "import gsd_epoch; print(json.dumps(gsd_epoch.durable_children(sys.argv[3])))")


def fresh_verdict(db: str, mission: str) -> dict:
    p = subprocess.run([PY, "-c", VERDICT_CODE, str(ROOT), mission, db], capture_output=True, text=True,
                       timeout=60, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, cwd=str(ROOT))
    assert p.returncode == 0, f"fresh safe_verdict exit {p.returncode}: {p.stderr[-300:]}"
    return json.loads(p.stdout)


def fresh_epoch_children(db: str, mission: str) -> dict:
    state = TMP / f"gsd-state-{key()}"
    state.mkdir()
    p = subprocess.run([PY, "-c", EPOCH_CODE, str(ROOT), str(ROOT / "tools"), mission], capture_output=True,
                       text=True, timeout=60, cwd=str(ROOT),
                       env={**os.environ, "PYTHONIOENCODING": "utf-8", "CPP_DURABLE_JOB_DB": db,
                            "GSD_LONG_RUN_STATE_DIR": str(state)})
    assert p.returncode == 0, f"fresh durable_children exit {p.returncode}: {p.stderr[-300:]}"
    return json.loads(p.stdout)


def probe_ack_consumer() -> None:
    mission = "m-adv-12"
    with DurableJobStore(fresh_db()) as st:
        _jid, rid = finished_job(st, mission, "fault12", key(), b"answer")
        st.ack(rid, dji.consumer_for(mission), "delivered")
        st.ack(rid, "mission:OTHER", "delivered")
        st.ack(rid, "mission:OTHER", "consumed")
        v = dji.store_verdict(mission, st)
        if v["verdict"] != "HOLD" or v["unconsumed"] != [rid]:
            raise AssertionError(f"a wrong consumer's ack consumed the mission's result: {v['verdict']}, "
                                 f"unconsumed {v['unconsumed']}")


@gate("V-DJ-ADV-12-DELIVERY-VS-CONSUMPTION")
def _():
    probe_ack_consumer()
    mission = "m-adv-12"
    consumer = dji.consumer_for(mission)
    db = fresh_db()
    with DurableJobStore(db) as st:
        _jid, rid = finished_job(st, mission, "fault12", key(), b"answer")
        st.ack(rid, consumer, "delivered")
    # restart: the store is closed; fresh processes read the delivered-but-unconsumed result
    v1 = fresh_verdict(db, mission)
    e1 = fresh_epoch_children(db, mission)
    assert v1["verdict"] == "HOLD" and v1["unconsumed"] == [rid], f"fresh safe_verdict {v1}"
    assert e1["verdict"] == "HOLD" and e1["unconsumed"] == [rid], f"fresh gsd_epoch.durable_children {e1}"
    with DurableJobStore(db) as st:
        st.ack(rid, "mission:OTHER", "delivered")
        st.ack(rid, "mission:OTHER", "consumed")
        wrong = dji.store_verdict(mission, st)
        assert wrong["verdict"] == "HOLD" and wrong["unconsumed"] == [rid], f"after the wrong consumer: {wrong}"
        st.ack(rid, consumer, "consumed")
        right = dji.store_verdict(mission, st)
        assert right["verdict"] == "CLEAR" and right["unconsumed"] == [], f"after the mission's consumer: {right}"
        _j2, rid2 = finished_job(st, mission, "fault12", key(), b"second")
        try:
            st.ack(rid2, consumer, "consumed")
        except store_mod.AckOrderError:
            pass
        else:
            raise AssertionError("consumed before delivered was accepted")
        st.ack(rid2, consumer, "delivered")
        st.ack(rid2, consumer, "consumed")
    v2 = fresh_verdict(db, mission)
    assert v2["verdict"] == "CLEAR", f"fresh process after the consume: {v2}"
    return ("delivered-unconsumed survives a restart: a fresh safe_verdict and a fresh gsd_epoch.durable_children both "
            "HOLD naming the result; mission:OTHER delivered+consumed -> still HOLD; the mission's consumer consumes "
            "-> CLEAR in-process and in a fresh process; consumed before delivered -> AckOrderError")


drill("V-DJ-ADV-MUT-ACK-CONSUMER", store_mod, "_ACKS_PER_CONSUMER", False, probe_ack_consumer)


# ============================================================ fault 13: the async-tools loop (recorded transport)
RUN_TOOL = {"name": "run_tests", "description": "Run tests (slow).",
            "input_schema": {"type": "object", "properties": {"delay": {"type": "number"}}}}
# delay and marker travel as argv, never interpolated into the code string
SLOW_TOOL_CODE = ("import sys, time; m = sys.argv[2]; "
                  "m and open(m, 'a', encoding='utf-8').write('x\\n'); time.sleep(float(sys.argv[1])); print('done')")


def slow_tool(inp: dict) -> list:
    return [PY, "-c", SLOW_TOOL_CODE, str(inp.get("delay", 1.0)), str(inp.get("marker") or "")]


def tool_use(tid: str, name: str, inp=None) -> dict:
    return {"type": "tool_use", "id": tid, "name": name, "input": inp or {}}


def resp(stop: str, *blocks) -> dict:
    return {"stop_reason": stop, "content": list(blocks)}


class Recorded:
    """Replays fixture responses (a dict, or a callable of the request body); answers end_turn once exhausted."""

    def __init__(self, *responses):
        self.responses, self.bodies = list(responses), []

    def __call__(self, **body):
        self.bodies.append(body)
        r = self.responses.pop(0) if self.responses else resp("end_turn")
        return r(body) if callable(r) else r


def async_loop(tr, db: str, mission: str, **kw):
    kw.setdefault("max_wait_seconds", 60)
    kw.setdefault("max_idle_seconds", 30)
    return ma.MessagesAsyncLoop(tr, tools=[RUN_TOOL], slow_tools={"run_tests": slow_tool}, mission_id=mission, db=db,
                                **kw)


def all_results(lp) -> dict:
    return {b["tool_use_id"]: b for m in lp.messages if m["role"] == "user" and isinstance(m["content"], list)
            for b in m["content"] if b.get("type") == "tool_result"}


def cancel_requested(db: str, jid: str) -> bool:
    with DurableJobStore(db) as st:
        return bool(st.get(jid)["cancel_requested"])


def probe_async_repeat() -> dict:
    db, mission = fresh_db(), f"m-adv-13-{key()}"
    marker = TMP / f"marker-{key()}.txt"
    inp = {"delay": 0.5, "marker": str(marker)}
    tr = Recorded(resp("tool_use", tool_use("a", "run_tests", inp)), resp("tool_use", tool_use("w1", "wait")),
                  resp("tool_use", tool_use("b", "run_tests", inp)), resp("end_turn"))
    async_loop(tr, db, mission).run("run the tests twice")
    runs = len(marker.read_text(encoding="utf-8").splitlines()) if marker.exists() else 0
    with DurableJobStore(db) as st:
        jobs = st.list(mission_id=mission)
    if len(jobs) != 1 or runs != 1:
        raise AssertionError(f"a repeat call with identical input made {len(jobs)} job(s) and {runs} execution(s)")
    return {"jobs": len(jobs), "runs": runs}


def probe_async_none_running() -> dict:
    tr = Recorded(resp("tool_use", tool_use("w1", "wait")), resp("end_turn"))
    lp = async_loop(tr, fresh_db(), f"m-adv-13-{key()}", max_wait_seconds=3)
    t0 = time.monotonic()
    lp.run("wait")
    took = time.monotonic() - t0
    answer = all_results(lp)["w1"]["content"]
    if answer != ma.ANSWER_NONE_RUNNING or took >= 1.0:
        raise AssertionError(f"wait with nothing running: {answer!r} after {took:.2f} s (must answer at once)")
    return {"answer": answer, "took_s": round(took, 3)}


def probe_async_cancel_on_stop() -> dict:
    db, mission = fresh_db(), f"m-adv-13-{key()}"
    box = {}

    def second(_body):  # the end-early lands right after the first running result was sent
        box["lp"].stop_event.set()
        return resp("tool_use", tool_use("w1", "wait"))
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 3.0})), second)
    lp = box["lp"] = async_loop(tr, db, mission)
    ended = lp.run("run then stop")
    with DurableJobStore(db) as st:
        (job,) = st.list(mission_id=mission)
        child = attempt_ident(st.attempts(job["job_id"])[0])
    time.sleep(3.5)  # past the payload's own runtime: a result that was going to land has landed
    with DurableJobStore(db) as st:
        state, results = st.get(job["job_id"])["state"], st.results(job["job_id"])
    t1 = all_results(lp)["t1"]
    if state == SUCCEEDED or results or procident.is_alive(child):
        raise AssertionError(f"after the end-early the job is {state} with {len(results)} result(s), child alive="
                             f"{procident.is_alive(child)}")
    if ended != "stopped_early" or t1.get("status") != "failed" or not t1["content"].endswith(ma.STOPPED_TAIL):
        raise AssertionError(f"the ended call's final result: {ended}, {t1}")
    return {"state": state, "ended": ended, "cancel_requested": cancel_requested(db, job["job_id"])}


@gate("V-DJ-ADV-13-ASYNC-LOOP")
def _():
    rep = probe_async_repeat()
    none = probe_async_none_running()
    stop = probe_async_cancel_on_stop()
    assert stop["state"] == OUTCOME_UNKNOWN and stop["cancel_requested"], \
        f"an effectful-idempotent call stopped early lands by class: {stop}"
    saved = {k: os.environ.pop(k, None) for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    try:
        mcaps = {c.name: c.row for c in ma.MessagesAsyncAdapter(fresh_db(), which=lambda _n: None).capabilities()}
        acaps = {c.name: c.row for c in ManagedAgentsAdapter(fresh_db(), which=lambda _n: None).capabilities()}
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
    assert mcaps["async_tools_live"] == BLOCKED and acaps["session_live"] == BLOCKED, (mcaps, acaps)
    return (f"repeat call with identical input -> {rep['jobs']} job, {rep['runs']} execution; wait with nothing "
            f"running -> {none['answer']!r} in {none['took_s']} s; end-early -> {stop['ended']}, job {stop['state']} "
            "(cancel_requested; an effectful-idempotent job lands by class, never CANCELLED), child dead, no result "
            "landed after the end, the call ended failed with the stopped tail; live Messages-API / Managed-Agents: "
            "BLOCKED (no credential), not counted as PASS")


drill("V-DJ-ADV-MUT-ASYNC-REPEAT", store_mod, "_DEDUPE_ENQUEUE", False, probe_async_repeat)
drill("V-DJ-ADV-MUT-ASYNC-NONE-RUNNING", ma, "_HOLD_ONLY_WHEN_RUNNING", False, probe_async_none_running)
drill("V-DJ-ADV-MUT-ASYNC-CANCEL-ON-STOP", ma, "_CANCEL_ON_STOP", False, probe_async_cancel_on_stop)


# ============================================================ D2: the historical incident replay report
sys.path.insert(0, str(ROOT / "tools"))
import uaef_replay  # noqa: E402 -- in-process, so its drill switches are visible to the drills below

REPLAY = str(ROOT / "tools" / "uaef_replay.py")


def _recount(rows) -> dict:
    return {v: sum(1 for r in rows if r["verdict"] == v) for v in uaef_replay.VERDICTS}


CASE_IDS = ("armed-never-started", "lost-children-at-expired", "wrong-terminal-delivery", "green-but-dead",
            "launch-014283a9e", "launch-a68836237", "launch-7d1603178", "launch-20ff285e4")
ELSEWHERE = {"launch-014283a9e": "014283a9e", "launch-a68836237": "a68836237", "launch-7d1603178": "7d1603178"}
COMMITTED_REPORT = ROOT / "vault" / "programs" / "uaef" / "replay-report.json"


def rederive(row: dict) -> str:
    """The verdict rule per case, restated here from the plan (not imported), applied to the row's own evidence."""
    ev, cid = row["evidence"], row["id"]
    if cid == "armed-never-started":
        ok = ev["running_while_unstarted"] == 0 and ev["held_while_unstarted"] is False \
            and ev["recovered_state"] == QUEUED
        return "DETECTED" if ok else "NOT_COVERED"
    if cid == "lost-children-at-expired":
        return "PREVENTED" if ev["children_recoverable"] == ["toolu_adv_lost"] and ev["children_lost"] == [] \
            else "NOT_COVERED"
    if cid == "wrong-terminal-delivery":
        return "PREVENTED" if ev["a_held"] is True and ev["a_unconsumed_names_result"] is True \
            and ev["b_lists_result"] is False else "NOT_COVERED"
    if cid == "green-but-dead":
        fv = ev["fixture_verdicts"]
        ok = bool(fv) and ev["fixtures"] == len(fv) and ev["matched"] == len(fv) \
            and all(f["verdict"] == f["expected"] for f in fv)
        return "DETECTED" if ok else "NOT_COVERED"
    if cid in ELSEWHERE:
        return "FIXED_ELSEWHERE" if ev["commit_exists"] is True and ev["on_branch"] is False else "NOT_COVERED"
    if cid == "launch-20ff285e4":
        return "PREVENTED" if ev["extra"] == 0 else "NOT_COVERED"
    raise AssertionError(f"no re-derivation rule for case {cid!r}")


def check_report(rep: dict) -> list[str]:
    """Shared checks for a replay report; returns the case ids."""
    assert rep["schema"] == "uaef.replay/1", f"schema {rep.get('schema')}"
    assert uaef_replay.scrub_violations(rep) == [], f"scrub violations: {uaef_replay.scrub_violations(rep)}"
    ids = [r["id"] for r in rep["cases"]]
    assert len(ids) == len(set(ids)), f"duplicate case ids: {ids}"
    for r in rep["cases"]:
        assert r["verdict"] in uaef_replay.VERDICTS, f"{r['id']}: verdict {r['verdict']!r}"
        assert rederive(r) == r["verdict"], f"{r['id']}: verdict {r['verdict']} but its evidence says {rederive(r)}"
        # no row ever claims a launch-finding fix is on this branch
        assert r["scope"].count("uaef/v1") == r["scope"].count("not on uaef/v1"), f"{r['id']}: scope claims uaef/v1"
        if r["verdict"] == "FIXED_ELSEWHERE":
            ev = r["evidence"]
            assert ev["commit_exists"] is True and ev["on_branch"] is False \
                and r.get("fixing_commit") == ELSEWHERE.get(r["id"]) and "not on uaef/v1" in r["scope"], \
                f"{r['id']}: FIXED_ELSEWHERE without a verified off-branch commit: {ev}, {r.get('fixing_commit')}"
        if r["id"] == "launch-7d1603178":
            g = r["evidence"]["wall_guard"]
            want_min = math.ceil(g["fresh_floor"] * g["factor"])
            assert g["min_wall"] == want_min and g["ok"] == (g["wall"] >= want_min) \
                and g["verdict"] == ("OK" if g["ok"] else "BELOW_FRESH_FLOOR"), f"wall_guard evidence {g}"
            assert bool(r.get("w8_finding")) == (g["verdict"] == "OK"), "7d1603178: W8 finding must track OK"
        if r["id"] == "launch-20ff285e4":
            ev = r["evidence"]
            assert ev["extra"] == ev["phases_total"] - ev["labelled_w"] == len(ev["extra_line_numbers"]) \
                and ev["line_map_consistent"] is True, f"scaffolder evidence {ev}"
            assert bool(r.get("w8_finding")) == (ev["extra"] > 0), "20ff285e4: W8 finding must track extra > 0"
    assert rep["counts"] == _recount(rep["cases"]), f"counts {rep['counts']} != recount {_recount(rep['cases'])}"
    return ids


def _planted(rep: dict, text: str) -> dict:
    bad = json.loads(json.dumps(rep))
    bad["cases"][0]["scope"] = text
    return bad


@gate("V-DJ-ADV-REPLAY-REPORT")
def _():
    out = TMP / "replay.json"
    p = subprocess.run([PY, REPLAY, "--out", str(out), "--json"], capture_output=True, text=True, timeout=300,
                       cwd=str(ROOT), env={**os.environ, "PYTHONIOENCODING": "utf-8",
                                           "CPP_DURABLE_JOB_DB": str(TMP / "replay-guard.sqlite3")})
    assert p.returncode == 0, f"uaef_replay exit {p.returncode}: {p.stderr[-400:]}"
    assert out.is_file() and out.with_suffix(".md").is_file(), "the temp run did not write --out and its .md"
    rep = json.loads(out.read_text(encoding="utf-8"))
    ids = check_report(rep)
    assert tuple(ids) == CASE_IDS, f"temp run case ids {ids}"
    # negative poles: a home path, a secret pattern and command text are each a scrub violation; write_report refuses
    plants = {"home path": str(Path.home() / "transcript.jsonl"),
              "secret": "token " + "gh" + "p_" + "0" * 36,
              "command": "ran " + "python " + "tools/x.py"}
    for label, text in plants.items():
        bad = _planted(rep, text)
        assert uaef_replay.scrub_violations(bad), f"a planted {label} passed the scrub"
        refused_to = TMP / f"refused-{label.replace(' ', '-')}.json"
        try:
            uaef_replay.write_report(bad, refused_to)
        except ValueError:
            pass
        else:
            raise AssertionError(f"write_report wrote a report carrying a {label}")
        assert not refused_to.exists(), "a refused report left a file behind"
    # the COMMITTED report: written only by the tool, checked by the same rules, consistent with the fresh replay
    raw = COMMITTED_REPORT.read_text(encoding="utf-8")
    com = json.loads(raw)
    cids = check_report(com)
    assert len(cids) == 8 and tuple(cids) == CASE_IDS, f"committed report case ids {cids}"
    low, home = raw.lower(), str(Path.home()).lower()
    assert home not in low and home.replace("\\", "/") not in low, "the committed report holds a home path"
    md = COMMITTED_REPORT.with_suffix(".md")
    assert md.is_file() and all(f"`{c}`" in md.read_text(encoding="utf-8") for c in CASE_IDS), \
        "the committed .md is missing or does not name all 8 cases"
    fresh = {r["id"]: r["verdict"] for r in rep["cases"]}
    committed = {r["id"]: r["verdict"] for r in com["cases"]}
    assert fresh == committed, f"committed verdicts differ from a fresh replay: {committed} vs {fresh}"
    return (f"fresh temp run and committed report: 8 cases, every verdict re-derived from its own evidence, counts "
            f"{com['counts']}; FIXED_ELSEWHERE only with a verified, off-branch commit; scrub clean, no home path, "
            ".md names all 8; committed verdicts == fresh replay; planted home path / secret / command text each "
            "refused by write_report")


# ============================================================ D2 detectors: wall guard and liveness
WALL_POLES = (((120000, 90091), "BELOW_FRESH_FLOOR", False), ((135136, 90091), "BELOW_FRESH_FLOOR", False),
              ((135137, 90091), "OK", True), ((175000, 90091), "OK", True))
WALL_UNMEASURED = ((None, 90091), (175000, 0), (175000, float("nan")), (True, 90091), (175000, -1))


def probe_wall_guard() -> None:
    g = uaef_replay.wall_guard(120000, 90091)
    if g["ok"] or g["verdict"] != "BELOW_FRESH_FLOOR":
        raise AssertionError(f"a 120,000 wall over a 90,091 fresh floor reads {g['verdict']} (ok={g['ok']})")


@gate("V-DJ-ADV-WALL-GUARD")
def _():
    probe_wall_guard()
    for (wall, floor), verdict, ok in WALL_POLES:
        g = uaef_replay.wall_guard(wall, floor)
        assert (g["verdict"], g["ok"], g["min_wall"]) == (verdict, ok, 135137), f"wall_guard({wall}, {floor}) -> {g}"
    for wall, floor in WALL_UNMEASURED:
        g = uaef_replay.wall_guard(wall, floor)
        assert g["verdict"] == "UNMEASURED" and g["ok"] is False, f"wall_guard({wall!r}, {floor!r}) -> {g}"
    return ("min wall ceil(90,091 x 1.5) = 135,137: 120,000 and 135,136 BELOW_FRESH_FLOOR, 135,137 and 175,000 OK; "
            "None / 0 / NaN / bool / negative -> UNMEASURED, ok False (fails closed); the x1.5 guard ACCEPTS the "
            "recorded 175k incident wall (W8 finding)")


drill("V-DJ-ADV-MUT-WALL-GUARD", uaef_replay, "_REFUSE_BELOW_FLOOR", False, probe_wall_guard)

FIXTURE_FILE = ROOT / "vault" / "programs" / "uaef" / "replay-fixtures" / "liveness.json"


def probe_liveness() -> None:
    fx = next(c for c in uaef_replay.load_fixtures(FIXTURE_FILE) if c["id"] == "launch-014283a9e-mcp-dialog")
    v = uaef_replay.liveness_verdict(fx)["verdict"]
    if v != "GREEN_BUT_DEAD":
        raise AssertionError(f"the 014283a9e-shaped launch (working, 0 calls, 1200 s) reads {v}")


@gate("V-DJ-ADV-LIVENESS-DETECTOR")
def _():
    probe_liveness()
    raw = FIXTURE_FILE.read_text(encoding="utf-8")
    home = str(Path.home()).lower()
    assert home not in raw.lower() and home.replace("\\", "/") not in raw.lower(), "the fixture file holds a home path"
    cases = uaef_replay.load_fixtures(FIXTURE_FILE)
    got = {c["id"]: uaef_replay.liveness_verdict(c)["verdict"] for c in cases}
    want = {c["id"]: c["expected"] for c in cases}
    assert got == want, f"liveness verdicts {got} != expected {want}"
    assert {"GREEN_BUT_DEAD", "LIVE", "STARTING", "NOT_WORKING", "UNMEASURED"} <= set(got.values()), got
    assert all(c.get("provenance") for c in cases), "a fixture lacks its provenance"
    # the grace boundary, synthetic: 0 calls at exactly the grace -> GREEN_BUT_DEAD, one second inside -> STARTING
    base = {"host_state": "working", "launched_at": 0.0, "tool_call_times": []}
    edge = uaef_replay.liveness_verdict({**base, "observed_at": float(uaef_replay.LIVENESS_GRACE_S)})["verdict"]
    inside = uaef_replay.liveness_verdict({**base, "observed_at": uaef_replay.LIVENESS_GRACE_S - 1.0})["verdict"]
    assert (edge, inside) == ("GREEN_BUT_DEAD", "STARTING"), (edge, inside)
    return (f"{len(cases)} committed fixtures, every verdict as expected ({', '.join(f'{k}={v}' for k, v in got.items())}); "
            f"grace {uaef_replay.LIVENESS_GRACE_S} s boundary GREEN_BUT_DEAD / STARTING; a missing launched_at is "
            "UNMEASURED, never LIVE; no home path in the fixtures")


drill("V-DJ-ADV-MUT-LIVENESS", uaef_replay, "_REQUIRE_TOOL_CALL", False, probe_liveness)


# ============================================================ D3: benchmark X-prime vs X (08-03)
from modules.durable_job import router as router_mod  # noqa: E402

import uaef_baseline  # noqa: E402
import uaef_compare  # noqa: E402
import uaef_router_chooser  # noqa: E402 -- in-process, so the router drill switch is visible to it

CHOOSER = str(ROOT / "tools" / "uaef_router_chooser.py")
BASELINE_X = ROOT / "vault" / "programs" / "uaef" / "baseline-X.json"
PURE_PAYLOAD = {"workload": "adv", "side_effect": "none", "idempotent": True}


def run_chooser(payload=None, *, raw=None, env_extra=None) -> subprocess.CompletedProcess:
    text = raw if raw is not None else json.dumps(payload)
    return subprocess.run([PY, CHOOSER], input=text, capture_output=True, text=True, timeout=60, cwd=str(ROOT),
                          env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env_extra or {})})


@gate("V-DJ-ADV-CHOOSER")
def _():
    must_not = TMP / "chooser-must-not-create.sqlite3"
    guard = {"CPP_DURABLE_JOB_DB": str(must_not)}
    poles = [((206.7, None), "sync"), ((2162.6, None), "sync"), ((31000, None), "background"),
             ((700000, None), "durable_job"), ((31000, {"CPP_DURABLE_JOB": "off"}), "sync")]
    seen = []
    for (median, extra), want in poles:
        p = run_chooser({**PURE_PAYLOAD, "median_ms": median}, env_extra={**guard, **(extra or {})})
        assert p.returncode == 0 and p.stdout.strip() == want, \
            f"median {median} env {extra}: exit {p.returncode} stdout {p.stdout!r} (want {want}); {p.stderr[-200:]}"
        seen.append(f"{median}{'/off' if extra else ''}->{want}")
    p = run_chooser({"workload": "adv", "median_ms": 200, "side_effect": "write", "idempotent": False},
                    env_extra=guard)
    assert p.returncode == 0 and p.stdout.strip() == "durable_job", f"effectful-unsafe 200 ms: {p.stdout!r}"
    for raw in ("{not json", json.dumps({**PURE_PAYLOAD, "median_ms": -1}), json.dumps({**PURE_PAYLOAD})):
        p = run_chooser(raw=raw, env_extra=guard)
        assert p.returncode == 2 and p.stdout == "", f"malformed stdin {raw!r}: exit {p.returncode} stdout {p.stdout!r}"
    assert not must_not.exists(), "the chooser created a job store at CPP_DURABLE_JOB_DB"
    return (f"subprocess poles {', '.join(seen)}, write+non-idempotent 200 ms -> durable_job (durable-required); "
            "malformed JSON / negative / missing median -> exit 2, empty stdout; the must-not-create store path "
            "does not exist after all calls")


def probe_chooser_off() -> None:
    word, _ = uaef_router_chooser.choose({**PURE_PAYLOAD, "median_ms": 31000}, env={"CPP_DURABLE_JOB": "off"})
    if word != "sync":
        raise AssertionError(f"CPP_DURABLE_JOB=off with a 31 s median chose {word!r}, not sync")


drill("V-DJ-ADV-MUT-CHOOSER-OFF", router_mod, "_HONOR_OFF_SWITCH", False, probe_chooser_off)


def x_scored_by_router(x: dict) -> dict:
    """X relabelled X-prime, its two timed rows scored by the INSTRUMENT's own _modality with the router chooser at
    X's recorded medians. Nothing is measured: this is the tracer's stand-in for the record run."""
    sim = json.loads(json.dumps(x))
    sim["label"] = "X-prime"
    try:
        for w in sim["workloads"]:
            if w["id"] in ("short_sync", "long_sleep"):
                uaef_baseline._modality(w["id"], w, CHOOSER)
    finally:
        uaef_baseline._reap()
    return sim


def _tampered(obj: dict, edit) -> dict:
    bad = json.loads(json.dumps(obj))
    edit(bad)
    return bad


@gate("V-DJ-ADV-BENCH-PIPELINE")
def _():
    x = json.loads(BASELINE_X.read_text(encoding="utf-8"))
    # the stub carries measure_supplementary's fixed strings, so a label that would trip the scrub is caught here,
    # before any measurement (the first 08-03 supplementary run was refused on "job.py --db")
    stub = {"repeat_call_fabric": {"verdict": "IDEMPOTENT", "dispatcher": "fabric_dispatch",
                                   "store": uaef_compare.SUP_STORE_NOTE},
            "child_wait_recoverable": {"verdict": "PREVENTED", "replay_case": "lost-children-at-expired",
                                       "source": uaef_compare.SUP_CWR_SOURCE}}
    assert uaef_compare.scrub(stub) == [], f"measure_supplementary's fixed strings fail the scrub: {uaef_compare.scrub(stub)}"
    assert uaef_replay.value_violations("ran job.py --db x"), "the scrub no longer sees a py token followed by a flag"
    # X against itself: consistent; the record rules (label, must-not-async) are exactly what it lacks
    cmp = uaef_compare.compare(x, x, stub)
    assert uaef_compare.check_comparison(x, x, cmp, record=False) == [], \
        uaef_compare.check_comparison(x, x, cmp, record=False)
    rec = uaef_compare.check_comparison(x, x, cmp)
    assert len(rec) == 2 and "label" in rec[0] and rec[1].startswith("must-not-async violated"), rec
    # chooser -> the instrument's own scoring -> compare -> check, end to end with no measurement
    sim = x_scored_by_router(x)
    ws = {w["id"]: w for w in sim["workloads"]}
    assert (ws["short_sync"]["chosen_modality"], ws["short_sync"]["modality_verdict"]) == ("sync", "CORRECT"), \
        ws["short_sync"]
    assert (ws["long_sleep"]["chosen_modality"], ws["long_sleep"]["modality_verdict"]) == ("sync", "WRONG_SYNC"), \
        ws["long_sleep"]
    cmp = uaef_compare.compare(x, sim, stub)
    assert uaef_compare.check_comparison(x, sim, cmp) == [], uaef_compare.check_comparison(x, sim, cmp)
    assert any(n.startswith("long_sleep reads WRONG_SYNC") for n in cmp["notes"]), "long_sleep note missing"
    # three tampered poles, each caught
    tampered = {
        "fact flipped inverted": (sim, _tampered(cmp, lambda c: c["facts"][0].update(flipped=not c["facts"][0]["flipped"]))),
        "median altered": (sim, _tampered(cmp, lambda c: c["workloads"][0]["median"]["sync_ms"].update(
            x_prime=c["workloads"][0]["median"]["sync_ms"]["x_prime"] + 1.0))),
        "short_sync chosen background": (_tampered(sim, lambda s: next(
            w for w in s["workloads"] if w["id"] == "short_sync").update(chosen_modality="background")), cmp),
    }
    for label, (xp, c) in tampered.items():
        probs = uaef_compare.check_comparison(x, xp, c)
        assert probs, f"tampered copy ({label}) passed check_comparison"
        if label == "short_sync chosen background":
            assert any(p.startswith("must-not-async violated") for p in probs), probs
    # the temp write passes the scrub; a planted home path is refused and leaves no file
    out, md = TMP / "bench.json", TMP / "bench.md"
    uaef_compare.write(cmp, out, md)
    assert out.is_file() and md.is_file() and uaef_compare.scrub(json.loads(out.read_text(encoding="utf-8"))) == []
    bad = _tampered(cmp, lambda c: c["notes"].append(str(Path.home() / "x.json")))
    refused = TMP / "bench-refused.json"
    try:
        uaef_compare.write(bad, refused, TMP / "bench-refused.md")
    except ValueError:
        pass
    else:
        raise AssertionError("write() wrote a comparison carrying a home path")
    assert not refused.exists() and not (TMP / "bench-refused.md").exists(), "a refused write left a file"
    return ("X vs X consistent (record rules name label + must-not-async only); X scored by the router through the "
            "instrument's _modality: short_sync sync CORRECT, long_sleep sync WRONG_SYNC, check == []; tampered "
            "fact / median / short_sync chosen each caught; temp write scrub-clean, planted home path refused")


BENCH_DIR = ROOT / "vault" / "programs" / "uaef"
BENCH_FILES = ("baseline-X.json", "baseline-X-prime.json", "benchmark-X-prime-vs-X.json")


@gate("V-DJ-ADV-BENCH-REPORT")
def _():
    raws = {name: (BENCH_DIR / name).read_text(encoding="utf-8") for name in BENCH_FILES}
    md_raw = (BENCH_DIR / "benchmark-X-prime-vs-X.md").read_text(encoding="utf-8")
    x, xp, cmp = (json.loads(raws[name]) for name in BENCH_FILES)
    probs = uaef_compare.check_comparison(x, xp, cmp)
    assert probs == [], f"the committed comparison does not re-derive from the two baselines: {probs[:5]}"
    failing = [(row, reason) for row, ok, reason in uaef_baseline.check_report(xp) if not ok]
    assert failing == [], f"X-prime --check rows fail: {failing}"
    assert xp["instrument"]["sha256"] == x["instrument"]["sha256"] and cmp["instrument_unchanged"] is True, \
        "instrument sha256 differs between X and X-prime (no re-pin is stated for W7)"
    assert xp["label"] == "X-prime" and xp["trials_requested"] == 5 and all(w["n"] == 5 for w in xp["workloads"]), \
        f"X-prime label/trials/n: {xp['label']} {xp['trials_requested']} {[w['n'] for w in xp['workloads']]}"
    ws = {w["id"]: w for w in xp["workloads"]}
    assert (ws["short_sync"]["chosen_modality"], ws["short_sync"]["modality_verdict"]) == ("sync", "CORRECT"), \
        f"must-not-async violated: {ws['short_sync']['chosen_modality']} {ws['short_sync']['modality_verdict']}"
    assert uaef_compare.scrub(cmp) == [], f"comparison scrub: {uaef_compare.scrub(cmp)}"
    home = str(Path.home()).lower()
    forms = {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}
    for name, raw in {**raws, "benchmark-X-prime-vs-X.md": md_raw}.items():
        assert not any(f in raw.lower() for f in forms), f"{name} holds a home path"
    named = ("short_sync", "long_sleep", "repeat_call", "F1", "F2", "F3", "CHILD_WAIT_EXPIRY")
    assert all(f"`{n}`" in md_raw for n in named), "the committed .md does not name every workload and fact"
    first = json.loads((BENCH_DIR / "benchmark-supplementary-first.json").read_text(encoding="utf-8"))
    assert cmp["supplementary"] == first, "the comparison's supplementary rows are not the first persisted measurement"
    # the committed file is not vacuously consistent: one inverted flip on a copy of it is caught
    bad = json.loads(raws["benchmark-X-prime-vs-X.json"])
    bad["facts"][0]["flipped"] = not bad["facts"][0]["flipped"]
    assert uaef_compare.check_comparison(x, xp, bad), "an inverted flip on the committed comparison passed"
    verdicts = {w["id"]: (w.get("modality_verdict") or w.get("verdict")) for w in cmp["workloads"]}
    flips = {f["id"]: f["flipped"] for f in cmp["facts"]}
    return (f"committed comparison re-derived from X and X-prime: workloads {verdicts}; flipped {flips}; "
            f"repeat_call_fabric {cmp['supplementary']['repeat_call_fabric']['verdict']}, child_wait_recoverable "
            f"{cmp['supplementary']['child_wait_recoverable']['verdict']}; X-prime --check all ok, sha equal, n=5 each, "
            "short_sync sync CORRECT; scrub clean, no home path in 4 files; supplementary == first persisted run")


# ============================================================ isolation: registered LAST
def probe_store_stat_sees_a_write(with_wal: bool) -> str:
    """The comparator itself, on a STAND-IN store in TMP (never the live one): opening it as a DurableJobStore and
    writing one advice row, exactly what the router hook does, must change the compared stat. Another connection
    holds the stand-in open meanwhile, as a second session would, so nothing checkpoints into the main file."""
    import sqlite3
    stand_in = TMP / "stand-in-live.sqlite3"
    advice = dict(cls="test", cmd_sha256="0" * 64, modality="SYNC", rule="stand-in", already_background=False)
    with DurableJobStore(stand_in) as st:
        st.record_advice(**advice)
    before = _store_stat(stand_in, with_wal=with_wal)
    holder = sqlite3.connect(str(stand_in))
    try:
        holder.execute("SELECT COUNT(*) FROM advice").fetchone()
        with DurableJobStore(stand_in) as st:
            st.record_advice(**advice)
            after = _store_stat(stand_in, with_wal=with_wal)
    finally:
        holder.close()
    if after == before:
        raise AssertionError(f"an open + write left the compared stat unchanged (with_wal={with_wal})")
    return f"stat moved: {before} -> {after}"


@gate("V-DJ-ADV-LIVE-STORE-UNTOUCHED")
def _():
    after = _live_stat()
    assert after == LIVE_BEFORE, (f"live store stat changed: before {LIVE_BEFORE} after {after} (main, -wal). "
                                  "Another session's router hook can also write advice rows there; a red here "
                                  "is reported, never waived")
    main, wal = after
    shown = "absent before and after" if not main[0] else f"size {main[1]} mtime_ns {main[2]} unchanged"
    shown += "; -wal " + ("absent before and after" if not wal[0] else f"size {wal[1]} mtime_ns {wal[2]} unchanged")
    # The comparator can still go red: on a stand-in, an open + advice write moves the (main, -wal) stat ...
    probe_store_stat_sees_a_write(with_wal=True)
    # ... and the -wal term is load-bearing: the main-file-only comparator of 08-01 misses the same write.
    try:
        probe_store_stat_sees_a_write(with_wal=False)
    except AssertionError:
        missed = True
    else:
        missed = False
    assert missed, "main-only comparator saw the held-open write too: the -wal pole proves nothing on this host"
    return (f"{LIVE}: {shown} (stat only, never opened); stand-in open+write -> (main, -wal) stat red, "
            f"main-only stat blind to it")


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<{width}}  {detail}")
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} V-DJ-ADV gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
