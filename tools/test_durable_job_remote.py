"""V-DJ-REMOTE-* gates (UAEF W5, plan 06-02): the remote (GEX44) adapter over direct ssh.

No gate here touches the network. The adapter's lifecycle runs against an in-file FakeOps (a dict of remote job
dirs, a pid -> start_ticks process table, a call log and failure knobs). The real SshOps runs against a recording
`runner` that captures every argv, keyword and stdin script it would have handed to ssh. The live run on the GEX44
is plan 06-03 (tools/cert_durable_job_remote_live.py), not this file.

Two mutation drills turn a production check off (`_CHECK_SHA`, `_CHECK_START_TICKS`) and pass only when the gate
that pins it goes red: a gate that cannot fail proves nothing.
Run from the repo root: python tools/test_durable_job_remote.py
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="dj_remote_"))
os.environ.pop("CPP_DURABLE_JOB", None)
os.environ.pop("CPP_RESOURCE_ADMISSION", None)
os.environ.pop("CPP_REMOTE_HOST", None)
os.environ.pop("CPP_REMOTE_ROOT", None)

from modules.durable_job import admission  # noqa: E402
from modules.durable_job.adapters import ADAPTERS, BLOCKED, PASS, UNVERIFIED, count_pass  # noqa: E402
from modules.durable_job.adapters import remote  # noqa: E402
from modules.durable_job.adapters.remote import (  # noqa: E402
    RemoteAdapter, RemoteConfig, RemoteFetchRefused, RemoteLinkError, RemoteOps, SshOps, job_dir, quoted_command,
    validate_host, validate_root,
)
from modules.durable_job.store import (  # noqa: E402
    ADMITTED, CANCELLED, FAILED, OUTCOME_UNKNOWN, QUEUED, RUNNING, SUCCEEDED, DurableJobStore, StaleFence,
)

sys.path.insert(0, str(ROOT / "tools"))
import job as job_cli  # noqa: E402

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


def drill_in(name, module, flag: str, probe):
    """Turn `module.<flag>` off, run the probe, pass only on AssertionError. The flag is always restored."""
    @gate(name)
    def _():
        setattr(module, flag, False)
        try:
            probe()
        except AssertionError as exc:
            return f"{flag}=False -> red: AssertionError: {str(exc)[:110]}"
        finally:
            setattr(module, flag, True)
        raise RuntimeError(f"{flag}=False left the probe green: the gate cannot see this check")


def drill(name, flag: str, probe):
    """A drill on a `remote` adapter switch."""
    drill_in(name, remote, flag, probe)


def fresh_db() -> str:
    _seq[0] += 1
    return str(TMP / f"jobs_{_seq[0]}.db")


def key() -> str:
    _seq[0] += 1
    return f"key-{_seq[0]}"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def now(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.t += s


class FakeOps(RemoteOps):
    """A remote host in a dict. A launched process completes on its first read unless `never_exit`, or unless its
    argv sleeps (the cert's cancel job), which runs until killed."""

    REMOTE_HOME = "/home/fake-remote-user"

    def __init__(self, stdout: bytes = b"remote-ok\n", exit_code: int = 0, stderr: str = ""):
        self.config = RemoteConfig()
        self.stdout, self.exit_code, self.stderr = stdout, exit_code, stderr
        self.files: dict[str, dict] = {}
        self.procs: dict[int, int] = {}       # live pid -> start_ticks
        self.calls: list[tuple] = []
        self.kills: list[tuple] = []
        self.cleaned: list[str] = []
        self.spawned: list[str] = []          # what SshOps would have spawned: one ssh per op
        self.never_exit = self.link_down = self.corrupt_fetch = self.unreachable = False
        self._pid = 41000

    def _call(self, *rec) -> None:
        self.calls.append(rec)
        self.spawned.append("ssh")
        if self.link_down:
            raise RemoteLinkError("fake link down")

    def count(self, name: str) -> int:
        return sum(1 for c in self.calls if c[0] == name)

    def probe(self) -> dict:
        self.calls.append(("probe",))
        self.spawned.append("ssh")
        if self.unreachable:
            return {"cls": "unreachable", "rc": 255, "stderr": self.stderr or "ssh: connect to host gex44: timed out"}
        return {"cls": "ok", "rc": 0, "stderr": self.stderr}

    def launch(self, jdir, argv) -> dict:
        self._call("launch", jdir, list(argv))
        self._pid += 1
        pid, ticks = self._pid, 900000 + self._pid
        self.procs[pid] = ticks
        self.files[jdir] = {"pid": pid, "hang": any("sleep" in str(a) for a in argv)}
        return {"pid": pid, "pgid": pid, "start_ticks": ticks}

    def read_state(self, jdir, pid) -> dict:
        self._call("read_state", jdir, pid)
        f = self.files.get(jdir)
        if f is None:
            return {"exit_code": None, "sha256": None, "live_start_ticks": self.procs.get(pid), "dir_exists": False}
        if "exit_code" not in f and not self.never_exit and not f.get("hang") and f["pid"] == pid \
                and pid in self.procs:
            f.update(stdout=self.stdout, exit_code=self.exit_code, sha256=sha(self.stdout))
            self.procs.pop(pid, None)
        return {"exit_code": f.get("exit_code"), "sha256": f.get("sha256"),
                "live_start_ticks": self.procs.get(pid), "dir_exists": True}

    def fetch(self, jdir, name, max_bytes) -> bytes:
        self._call("fetch", jdir, name)
        f = self.files.get(jdir) or {}
        if name not in f:
            raise RemoteFetchRefused(f"fetch {name}: missing")
        return f[name] + b"tampered" if self.corrupt_fetch else f[name]

    def kill_group(self, pgid, pid, expected_start_ticks) -> dict:
        self._call("kill_group", pgid, pid, expected_start_ticks)
        self.kills.append((pgid, pid, expected_start_ticks))
        if self.procs.get(pid) != expected_start_ticks:   # the remote side re-checks too
            return {"killed": False, "reason": "start_ticks_mismatch"}
        self.procs.pop(pid)
        return {"killed": True, "reason": "term"}

    def cleanup(self, jdir) -> bool:
        self._call("cleanup", jdir)
        self.cleaned.append(jdir)
        self.files.pop(jdir, None)
        return True

    def facts(self) -> dict:
        self._call("facts")
        return {"home": self.REMOTE_HOME, "uname": "Linux 6.8.0-fake", "python": "Python 3.12.3", "nproc": "12",
                "proc_stat": "1"}


def adapter(ops: FakeOps, db: str | None = None, clock: FakeClock | None = None) -> RemoteAdapter:
    clock = clock or FakeClock()
    return RemoteAdapter(db=db or fresh_db(), ops=ops, clock=clock.now, sleep=clock.sleep)


def last_reason(db: str, jid: str) -> str:
    """Reason of the last state-changing event (a same-state note, e.g. the cleanup note, is skipped)."""
    with DurableJobStore(db) as st:
        moves = [e for e in st.events(jid) if e["from_state"] != e["to_state"]]
        return (moves[-1]["reason"] or "") if moves else ""


def progress_notes(db: str, jid: str) -> list[str]:
    with DurableJobStore(db) as st:
        return [r["note"] for r in st.con.execute("SELECT note FROM progress WHERE job_id=? ORDER BY rowid", (jid,))]


ARGV = ["python3", "-c", "print('remote-ok')"]


# ---------------------------------------------------------------------------------------------- tracer
@gate("V-DJ-REMOTE-TRACER")
def _():
    ops = FakeOps()
    ad = adapter(ops)
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class="pure")
    assert sub.created and sub.state == SUCCEEDED, sub
    with DurableJobStore(ad.db) as st:
        res = st.results(sub.job_id)
        att = st.attempts(sub.job_id)
    assert len(res) == 1, res
    man = res[0]["manifest"]
    assert man["local_sha256"] == man["remote_sha256"] == sha(ops.stdout) == res[0]["sha256"], man
    assert man["verified"] is False, man
    assert att[0]["worker"] == "remote:gex44", att
    assert int(att[0]["proc_created"]) == ops.procs.get(att[0]["pid"], 900000 + att[0]["pid"]), att
    assert ops.count("launch") == 1 and ops.count("cleanup") == 1, ops.calls
    assert ad.result(sub.job_id) == ops.stdout
    return f"SUCCEEDED sha {man['local_sha256'][:12]} worker {att[0]['worker']} launches 1 cleanups 1"


@gate("V-DJ-REMOTE-CLI-ADAPTER")
def _():
    db = fresh_db()
    with DurableJobStore(db) as st:
        jid, _ = st.enqueue("m-remote", "remote_run", key(), "1", "pure", payload={"argv": ARGV})
    ops = FakeOps()
    real = job_cli._remote_ops_factory
    job_cli._remote_ops_factory = lambda: ops
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = job_cli.main(["--db", db, "run", jid, "--adapter", "remote", "--json"])
    finally:
        job_cli._remote_ops_factory = real
    out = json.loads(buf.getvalue())
    assert rc == 0, (rc, out)
    assert out["state"] == SUCCEEDED and out["admission"] == "skipped: remote" and out["adapter"] == "remote", out
    assert out.get("schema_version") and out.get("result_id"), out
    assert ops.count("launch") == 1, ops.calls
    assert set(ADAPTERS) >= {"local", "remote"} or "remote" in ADAPTERS, ADAPTERS
    return f"rc 0, {out['state']}, admission {out['admission']!r}, schema {out['schema_version']}"


# ------------------------------------------------------------------------------------------- lifecycle
def probe_sha_mismatch(job_class: str = "pure") -> str:
    ops = FakeOps()
    ops.corrupt_fetch = True
    ad = adapter(ops)
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class=job_class)
    want = OUTCOME_UNKNOWN if job_class.startswith("effectful") else FAILED
    assert sub.state == want, (job_class, sub.state)
    assert last_reason(ad.db, sub.job_id).startswith("integrity:"), last_reason(ad.db, sub.job_id)
    with DurableJobStore(ad.db) as st:
        assert st.results(sub.job_id) == [], "an integrity failure stored a result row"
    return sub.state


@gate("V-DJ-REMOTE-SHA-MISMATCH")
def _():
    a = probe_sha_mismatch("pure")
    b = probe_sha_mismatch("effectful-idempotent")
    return f"pure -> {a}, effectful-idempotent -> {b}; reason integrity:, no result row"


def cancel_run(job_class: str, *, reuse_pid: bool = False):
    ops = FakeOps()
    ops.never_exit = True
    ad = adapter(ops)
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class=job_class, wait=False)
    assert sub.state == RUNNING, sub
    with DurableJobStore(ad.db) as st:
        att = st.attempts(sub.job_id)[-1]
    if reuse_pid:   # the runner died and the kernel handed its pid to an unrelated process
        ops.procs[att["pid"]] = int(att["proc_created"]) + 12345
    ad.cancel(sub.job_id)
    state, _ = ad.wait(sub.job_id)
    return ops, ad, sub.job_id, att, state


@gate("V-DJ-REMOTE-CANCEL-MATCH")
def _():
    ops, ad, jid, att, state = cancel_run("pure")
    assert state == CANCELLED, state
    assert ops.kills == [(att["pid"], att["pid"], int(att["proc_created"]))], ops.kills
    ops2, _, _, _, state2 = cancel_run("effectful-unsafe")
    assert state2 == OUTCOME_UNKNOWN, state2
    assert len(ops2.kills) == 1, ops2.kills
    return f"one kill_group(pid, pid, ticks); pure -> {state}, effectful-unsafe -> {state2}"


def probe_pid_reuse() -> str:
    ops, ad, jid, _, state = cancel_run("pure", reuse_pid=True)
    assert ops.kills == [], f"kill_group sent to a recycled pid: {ops.kills}"
    assert state != SUCCEEDED, state
    notes = progress_notes(ad.db, jid)
    assert any("kill refused" in n for n in notes), notes
    return state


@gate("V-DJ-REMOTE-CANCEL-PID-REUSE")
def _():
    state = probe_pid_reuse()
    return f"0 kills, 'kill refused' noted, landed {state}"


def timeout_run(job_class: str):
    ops = FakeOps()
    ops.never_exit = True
    ad = adapter(ops)
    t0 = time.monotonic()
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class=job_class, timeout_s=10)
    wall = time.monotonic() - t0
    return ops, ad, sub, wall


@gate("V-DJ-REMOTE-TIMEOUT-EFFECTFUL")
def _():
    ops, ad, sub, wall = timeout_run("effectful-unsafe")
    assert sub.state == OUTCOME_UNKNOWN, sub.state
    assert len(ops.kills) == 1 and wall < 5, (ops.kills, wall)
    return f"{sub.state}, 1 kill, wall {wall:.2f}s (fake clock)"


@gate("V-DJ-REMOTE-TIMEOUT-PURE")
def _():
    ops, ad, sub, wall = timeout_run("pure")
    assert sub.state == FAILED, sub.state
    assert len(ops.kills) == 1 and wall < 5, (ops.kills, wall)
    assert ops.count("cleanup") == 1, ops.calls   # killed -> its dir may be removed
    return f"{sub.state}, 1 kill, cleanup after a confirmed kill, wall {wall:.2f}s"


@gate("V-DJ-REMOTE-LINK-LOST-EFFECTFUL")
def _():
    ops = FakeOps()
    ops.never_exit = True
    ad = adapter(ops)
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class="effectful-idempotent", wait=False)
    ops.link_down = True
    state, detail = ad.wait(sub.job_id)
    assert state == OUTCOME_UNKNOWN and detail.get("link_lost"), (state, detail)
    assert last_reason(ad.db, sub.job_id).startswith("link lost"), last_reason(ad.db, sub.job_id)
    assert ops.count("read_state") == ad.config.link_retries, ops.calls
    return f"{state} after {ad.config.link_retries} failed polls, reason 'link lost'"


@gate("V-DJ-REMOTE-LINK-LOST-PURE-RECLAIM")
def _():
    ops = FakeOps()
    ops.never_exit = True
    ad = adapter(ops)
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class="pure", wait=False)
    jid = sub.job_id
    ops.link_down = True
    state, detail = ad.wait(jid)
    assert state == RUNNING and detail.get("link_lost"), (state, detail)
    with DurableJobStore(ad.db, clock=lambda: time.time() + 3600) as st:
        moved = st.recover_expired()
    assert moved == [(jid, QUEUED)], moved
    ops.link_down = False
    state2, d2 = ad.start(jid)
    assert state2 == RUNNING and d2["fence"] == 2, (state2, d2)
    old_dir = job_dir(ad.config.root, jid, 1)
    late = b"late\n"
    ops.files[old_dir] = {"pid": -1, "stdout": late, "exit_code": 0, "sha256": sha(late)}
    with DurableJobStore(ad.db) as st:
        before = (st.get(jid)["state"], st.get(jid)["fence"], len(st.results(jid)))
        try:
            ad._land_exit(st, jid, 1, "pure", old_dir, {"exit_code": 0, "sha256": sha(late)})
        except StaleFence:
            pass
        else:
            raise AssertionError("a stale fence-1 attempt landed over the fence-2 attempt")
        after = (st.get(jid)["state"], st.get(jid)["fence"], len(st.results(jid)))
    assert before == after == (RUNNING, 2, 0), (before, after)
    return "link lost -> RUNNING; lease lapses -> QUEUED; fence 2 claimed; fence-1 landing -> StaleFence, rows unchanged"


@gate("V-DJ-REMOTE-STALE-FENCE")
def _():
    ops = FakeOps()
    ad = adapter(ops)
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class="pure")
    assert sub.state == SUCCEEDED, sub
    jdir = job_dir(ad.config.root, sub.job_id, 1)
    ops.files[jdir] = {"pid": -1, "stdout": ops.stdout, "exit_code": 0, "sha256": sha(ops.stdout)}
    with DurableJobStore(ad.db) as st:
        try:
            ad._land_exit(st, sub.job_id, 1, "pure", jdir, {"exit_code": 0, "sha256": sha(ops.stdout)})
        except StaleFence:
            pass
        else:
            raise AssertionError("a landed attempt landed twice")
        assert len(st.results(sub.job_id)) == 1 and st.get(sub.job_id)["state"] == SUCCEEDED
    return "second landing of a SUCCEEDED attempt -> StaleFence; one result"


@gate("V-DJ-REMOTE-IDEMPOTENT")
def _():
    ops = FakeOps()
    ad = adapter(ops)
    k = key()
    a = ad.submit("m-remote", k, {"argv": ARGV}, job_class="pure")
    b = ad.submit("m-remote", k, {"argv": ARGV}, job_class="pure")
    assert a.created and not b.created and a.job_id == b.job_id, (a, b)
    assert ops.count("launch") == 1, ops.calls
    return f"same key -> created False, state {b.state}, 1 launch"


@gate("V-DJ-REMOTE-CLEANUP-SCOPE")
def _():
    ops = FakeOps()
    ad = adapter(ops)
    foreign = job_dir(ad.config.root, "f" * 32, 1)
    ops.files[foreign] = {"pid": 7, "stdout": b"keep"}
    sub = ad.submit("m-remote", key(), {"argv": ARGV}, job_class="pure")
    exact = job_dir(ad.config.root, sub.job_id, 1)
    assert ops.cleaned == [exact], ops.cleaned
    assert foreign in ops.files, "a foreign job dir was removed"
    s = SshOps(RemoteConfig(), runner=lambda *a, **k: None, ssh_path="ssh")
    script = s.cleanup_script(exact)
    assert "*" not in script and shlex.quote(exact) in script, script
    bad = [f"uaef-jobs/{'z' * 32}/1", f"uaef-jobs/{sub.job_id}/0", f"../etc/{sub.job_id}/1",
           f"uaef-jobs/{sub.job_id}/1/..", "uaef-jobs"]
    for b in bad:
        try:
            s.cleanup_script(b)
        except (ValueError, IndexError):
            continue
        raise AssertionError(f"cleanup_script accepted {b!r}")
    return f"exact dir only, foreign dir kept, no wildcard, {len(bad)} bad paths refused"


INLINE_ARGV = [sys.executable, "-c", "print('inline-ok')"]


def _inline_run(db: str, jid: str, worker: str):
    """job.py main in-process with CPP_RESOURCE_ADMISSION=off (so only the remote-worker rule can refuse)."""
    import contextlib
    import io
    saved = os.environ.get("CPP_RESOURCE_ADMISSION")
    os.environ["CPP_RESOURCE_ADMISSION"] = "off"
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = job_cli.main(["--db", db, "run", jid, "--worker", worker, "--json"])
    finally:
        if saved is None:
            os.environ.pop("CPP_RESOURCE_ADMISSION", None)
        else:
            os.environ["CPP_RESOURCE_ADMISSION"] = saved
    return rc, out.getvalue(), err.getvalue()


def probe_inline_remote_worker() -> None:
    db = fresh_db()
    with DurableJobStore(db) as st:
        jid, _ = st.enqueue("m-inline", "k", key(), "1", "pure", payload={"argv": INLINE_ARGV})
    rc, out, err = _inline_run(db, jid, "remote:x")
    assert rc == 2, f"inline remote:x worker returned rc {rc}, not 2 (stderr {err[-200:]!r})"
    msg = (json.loads(out.strip().splitlines()[-1]).get("error") or {}).get("message", "") if out.strip() else ""
    assert "remote:" in msg, f"refusal JSON does not name the remote: rule: {out[-300:]!r}"
    with DurableJobStore(db) as st:
        state = st.get(jid)["state"]
        attempts = st.attempts(jid)
        admitted = [e for e in st.events(jid) if e.get("to_state") == ADMITTED]
    assert state == QUEUED and attempts == [] and not admitted, (state, len(attempts), len(admitted))


@gate("V-DJ-REMOTE-NO-LOCAL-SLOT")
def _():
    from tools.resource_admission import floor_mb
    floor = floor_mb(None)

    def reader():
        return {"available_mb": floor + 100000, "source": "test"}

    cfg = {"per_job_mb": 1500, "admitted_ttl_s": 300}

    def scenario(busy_worker: str) -> str:
        with DurableJobStore(fresh_db()) as st:
            busy, _ = st.enqueue("m-slot", "k", key(), "1", "pure", payload={"argv": ARGV})
            st.claim(busy, busy_worker)
            jid, _ = st.enqueue("m-slot", "k", key(), "1", "pure", payload={"argv": ARGV})
            admission.admit(st, job_ids=[jid], reader=reader, cpu_count=2, config=cfg, actor="test")
            return st.get(jid)["state"]

    with_remote = scenario("remote:gex44")
    with_local = scenario("job.py")
    assert with_remote == ADMITTED, with_remote
    assert with_local == QUEUED, with_local
    probe_inline_remote_worker()
    # the same refusal through a real subprocess
    db2 = fresh_db()
    with DurableJobStore(db2) as st:
        jid2, _ = st.enqueue("m-inline", "k", key(), "1", "pure", payload={"argv": INLINE_ARGV})
    p = subprocess.run([sys.executable, str(ROOT / "tools" / "job.py"), "--db", db2, "run", jid2, "--worker",
                        "remote:x"], capture_output=True, text=True, timeout=120,
                       env={**os.environ, "CPP_RESOURCE_ADMISSION": "off"})
    assert p.returncode == 2 and "REFUSED inline run" in p.stderr, (p.returncode, p.stderr[-300:])
    with DurableJobStore(db2) as st:
        assert st.get(jid2)["state"] == QUEUED and st.attempts(jid2) == [], st.get(jid2)["state"]
    # honest control: an inline job.py worker is not refused by that rule
    db3 = fresh_db()
    with DurableJobStore(db3) as st:
        jid3, _ = st.enqueue("m-inline", "k", key(), "1", "pure", payload={"argv": INLINE_ARGV})
    rc3, _out, _err = _inline_run(db3, jid3, "job.py")
    with DurableJobStore(db3) as st:
        honest = st.get(jid3)["state"]
    assert rc3 == 0 and honest == SUCCEEDED, (rc3, honest, _err[-300:])
    return (f"cap 1: remote RUNNING -> local job {with_remote}; local RUNNING -> {with_local}; inline remote:x"
            f" refused rc 2 (in-process + subprocess), job QUEUED, 0 attempts; honest inline job.py -> {honest}")


@gate("V-DJ-REMOTE-MUT-INLINE-REMOTE-WORKER")
def _():
    job_cli._REFUSE_REMOTE_WORKER_INLINE = False
    try:
        probe_inline_remote_worker()
    except AssertionError as exc:
        return f"_REFUSE_REMOTE_WORKER_INLINE=False -> red: AssertionError: {str(exc)[:110]}"
    finally:
        job_cli._REFUSE_REMOTE_WORKER_INLINE = True
    raise RuntimeError("_REFUSE_REMOTE_WORKER_INLINE=False left the probe green: the gate cannot see this rule")


# ------------------------------------------------------------------------------------------- transport
class Rec:
    """A recording subprocess.run: argv, keywords and the stdin script, never a real ssh."""

    def __init__(self, rc=0, stdout=b"pid=5\npgid=5\nstart_ticks=99\nok=1\nkilled=1\nreason=term\n", stderr=b"",
                 raise_exc=None):
        self.calls: list[dict] = []
        self.rc, self.stdout, self.stderr, self.raise_exc = rc, stdout, stderr, raise_exc

    def __call__(self, argv, **kw):
        stdin = kw.get("stdin")
        mode = body = None
        if hasattr(stdin, "read"):
            mode, body = stdin.mode, stdin.read()
        self.calls.append({"argv": argv, "kw": kw, "stdin_mode": mode, "body": body})
        if self.raise_exc is not None:
            raise self.raise_exc
        return subprocess.CompletedProcess(argv, self.rc, self.stdout, self.stderr)


KEYFILE = TMP / "id_fake"
KEYFILE.write_text("not a key\n", encoding="ascii")
CFG = RemoteConfig(key_path=str(KEYFILE))


@gate("V-DJ-REMOTE-UNREACHABLE-UNVERIFIED")
def _():
    cases = {
        "ok": SshOps(CFG, runner=Rec(rc=0), ssh_path="ssh"),
        "unreachable": SshOps(CFG, runner=Rec(rc=255, stderr=b"ssh: connect to host gex44: timed out"),
                              ssh_path="ssh"),
        "auth_refused": SshOps(CFG, runner=Rec(rc=255, stderr=b"Permission denied (publickey)."), ssh_path="ssh"),
        "no_ssh": SshOps(CFG, runner=Rec(), ssh_path=""),
        "no_key": SshOps(RemoteConfig(key_path=str(TMP / "absent_key")), runner=Rec(), ssh_path="ssh"),
        "probe_timeout": SshOps(CFG, runner=Rec(raise_exc=subprocess.TimeoutExpired(["ssh"], 15)), ssh_path="ssh"),
    }
    rows = []
    for want, ops in cases.items():
        got = ops.probe()["cls"]
        assert got == want, (want, got)
        cap = RemoteAdapter(db=fresh_db(), ops=ops).capabilities()
        assert len(cap) == 1 and cap[0].name == "remote_exec", cap
        assert cap[0].row == (PASS if want == "ok" else UNVERIFIED), (want, cap)
        rows.extend(cap)
    assert count_pass(rows) == 1, rows
    return f"{len(cases)} classes; only ok is PASS; count_pass {count_pass(rows)}"


@gate("V-DJ-REMOTE-NEVER-BLOCKED")
def _():
    rows = []
    for runner, path in ((Rec(rc=0), "ssh"), (Rec(rc=255, stderr=b"Permission denied"), "ssh"), (Rec(), "")):
        rows += RemoteAdapter(db=fresh_db(), ops=SshOps(CFG, runner=runner, ssh_path=path)).capabilities()
    assert all(r.row != BLOCKED for r in rows), rows
    return "no class maps to BLOCKED (no Owner credential is missing, D3)"


def seven_calls():
    rec = Rec()
    s = SshOps(CFG, runner=rec, ssh_path="ssh")
    jdir = job_dir(CFG.root, "a" * 32, 1)
    s.probe()
    s.launch(jdir, ARGV)
    s.read_state(jdir, 5)
    s.fetch(jdir, "stdout", CFG.max_result_bytes)
    s.kill_group(5, 5, 99)
    s.cleanup(jdir)
    s.facts()
    return rec


@gate("V-DJ-REMOTE-SSH-ARGV")
def _():
    rec = seven_calls()
    assert len(rec.calls) == 7, len(rec.calls)
    for i, c in enumerate(rec.calls):
        argv, kw = c["argv"], c["kw"]
        assert isinstance(argv, list) and argv[0] == "ssh", argv
        assert "BatchMode=yes" in argv and f"ConnectTimeout={CFG.connect_timeout_s}" in argv, argv
        assert argv[argv.index("-i") + 1] == str(CFG.key), argv
        assert CFG.host in argv and "-t" not in argv and "-tt" not in argv, argv
        # GEX44 recipe: ssh retries the connect itself, no DSCP marking, dead links noticed in seconds.
        for opt in (f"ConnectionAttempts={CFG.connection_attempts}", "IPQoS=none",
                    f"ServerAliveInterval={CFG.server_alive_s}"):
            assert opt in argv and argv[argv.index(opt) - 1] == "-o", (opt, argv)
        assert argv.index(CFG.host) > argv.index("IPQoS=none"), "an option after the host is a remote argument"
        # A local timeout at or below the connect budget would kill ssh's own connect retries.
        assert "timeout" in kw and kw["timeout"] > CFG.connect_budget_s, (kw.get("timeout"), CFG.connect_budget_s)
        assert kw.get("shell") is not True, kw
        if i == 0:
            assert kw["stdin"] is subprocess.DEVNULL and argv[-1] == "true", (argv, kw)
        else:
            assert c["stdin_mode"] == "rb" and argv[-2:] == ["bash", "-s"], (argv, c["stdin_mode"])
    return ("7 argv-only calls: BatchMode, ConnectTimeout=10, ConnectionAttempts=3, IPQoS=none, ServerAliveInterval=5,"
            f" -i key, host last; every timeout > connect budget {CFG.connect_budget_s}s; probe stdin DEVNULL")


@gate("V-DJ-REMOTE-SCRIPT-HYGIENE")
def _():
    rec = seven_calls()
    bodies = [c["body"] for c in rec.calls[1:]]
    for b in bodies:
        assert b and b"\r" not in b and not b.startswith(b"\xef\xbb\xbf") and b.endswith(b"\n"), b[:80]
    hostile = ["echo", "$(id)", "it's", 'a"b', "a;b", "x y", "`uname`"]
    assert shlex.split(quoted_command(hostile)) == hostile, quoted_command(hostile)
    for bad in (["echo", "a\nb"], ["echo", "a\rb"], ["echo", "a\x00b"], []):
        try:
            quoted_command(bad)
        except ValueError:
            continue
        raise AssertionError(f"quoted_command accepted {bad!r}")
    s = SshOps(CFG, runner=Rec(), ssh_path="ssh")
    try:
        s.script("echo a\r\n", timeout=1)
    except ValueError:
        pass
    else:
        raise AssertionError("a CRLF script was sent")
    return f"{len(bodies)} scripts LF, no BOM, trailing LF; hostile argv round-trips; newline/NUL refused"


@gate("V-DJ-REMOTE-INPUT-VALIDATION")
def _():
    rec = Rec()
    s = SshOps(CFG, runner=rec, ssh_path="ssh")
    jid = "b" * 32
    refused = []

    def refuse(label, fn):
        try:
            fn()
        except ValueError:
            refused.append(label)
            return
        raise AssertionError(f"accepted {label}")

    refuse("host -oProxyCommand", lambda: validate_host("-oProxyCommand=x"))
    refuse("config host", lambda: RemoteConfig(host="-oProxyCommand=x"))
    for r in ("../etc", "/tmp/x", "a/../b", "a\\b", ""):
        refuse(f"root {r!r}", lambda r=r: validate_root(r))
    # W7 D0 (06-VERIFICATION W4): a segment must start alphanumeric ('-' would reach mkdir/stat as an option)
    for r in ("-rf", "a/-rf", "-", ".x", "a/.b"):
        refuse(f"root {r!r}", lambda r=r: validate_root(r))
    # 08-02 (08-01 finding): a trailing newline must not slip past a `$` anchor (the patterns end in \Z)
    refuse("host 'a\\n'", lambda: validate_host("a\n"))
    for r in ("a\n", "uaef-jobs/x\n", "a\n/b"):
        refuse(f"root {r!r}", lambda r=r: validate_root(r))
    refuse("job_id + '\\n'", lambda: job_dir("uaef-jobs", jid + "\n", 1))
    assert validate_host("a") == "a" and validate_host("gex44") == "gex44", "a legal host was refused"
    assert job_dir("uaef-jobs", jid, 1).endswith(f"{jid}/1"), "a legal job_id was refused"
    for r in ("uaef-jobs", "a.b/c_d-1"):
        assert validate_root(r) == r, f"a legal root {r!r} was refused or rewritten"
    refuse("job_id ../../x", lambda: job_dir("uaef-jobs", "../../x", 1))
    refuse("fence 0", lambda: job_dir("uaef-jobs", jid, 0))
    refuse("fence True", lambda: job_dir("uaef-jobs", jid, True))
    refuse("fetch pid", lambda: s.fetch(job_dir("uaef-jobs", jid, 1), "pid", 10))
    refuse("launch ../etc", lambda: s.launch("../etc", ARGV))
    os.environ["CPP_REMOTE_HOST"] = "-oProxyCommand=x"
    try:
        refuse("env host", RemoteConfig.from_env)
    finally:
        os.environ.pop("CPP_REMOTE_HOST", None)
    assert rec.calls == [], rec.calls
    return f"{len(refused)} inputs refused before any ssh call"


@gate("V-DJ-REMOTE-REACH")
def _():
    p = subprocess.run([sys.executable, str(ROOT / "modules" / "liveness" / "reachability.py")], capture_output=True,
                       text=True, timeout=600, cwd=str(ROOT), env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    tail = (p.stdout or p.stderr).strip().splitlines()[-1:] or [""]
    assert p.returncode == 0, f"rc {p.returncode}: {tail[0][:160]}"
    return f"reachability exit 0: {tail[0][:120]}"


# --------------------------------------------------------------------------- 06-03 certification (offline)
import durable_job_remote_cert as cert  # noqa: E402  (tools/ is on sys.path)


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


@gate("V-DJ-REMOTE-CERT-UNVERIFIED")
def _():
    fake = FakeOps()
    fake.unreachable = True
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    assert ev["row"] == "UNVERIFIED" and ev["probe"]["class"] == "unreachable" and ev["probe"]["rc"] == 255, ev
    assert ev["reason"] and ev["probe"]["count_pass"] == 0, ev
    assert fake.count("launch") == 0 and ev["hash_job"] == {} and ev["cancel_job"] == {}, fake.calls
    fake2 = FakeOps()
    fake2.unreachable = True
    real = cert._ops_factory
    cert._ops_factory = lambda: fake2
    out = TMP / f"live_unverified_{key()}.json"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = cert.main(["--out", str(out), "--db", fresh_db()])
    finally:
        cert._ops_factory = real
    written = json.loads(out.read_text(encoding="utf-8"))
    assert rc == 2 and written["row"] == "UNVERIFIED" and written["schema"] == "uaef.remote-live/1", (rc, written)
    return f"row UNVERIFIED ({ev['reason']}), no launch, count_pass 0, main exit {rc}"


@gate("V-DJ-REMOTE-CERT-PASS-SHAPE")
def _():
    fake = FakeOps(stdout=cert.expected_stdout())
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    assert ev["row"] == "PASS", ev["reason"]
    h, c = ev["hash_job"], ev["cancel_job"]
    assert h["state"] == SUCCEEDED and h["local_sha256"] == h["remote_sha256"] == h["expected_sha256"], h
    assert h["acks"] == ["delivered", "consumed"], h
    assert c["state"] == CANCELLED and c["kill"]["identity_match"] and c["kill"]["calls"] == 1, c
    assert c["gone_after"] is True and ev["cleanup"]["confirmed"] is True, (c, ev["cleanup"])
    assert ev["spawned"] == ["ssh"] and ev["dispatcher_used"] is False, ev["spawned"]
    s = SshOps(CFG, runner=Rec(), ssh_path="ssh")
    s.probe()
    s.facts()
    assert s.spawned == ["ssh", "ssh"], s.spawned   # the real transport records what it spawned
    w = SshOps(CFG, runner=Rec(), ssh_path=os.path.join("C:" + os.sep, "Tools", "SSH.EXE"))
    w.probe()
    want = os.path.normcase("SSH.EXE")   # 'ssh.exe' on Windows: names are case-insensitive there
    assert w.spawned == [want] and (os.name != "nt" or want == "ssh.exe"), w.spawned
    assert set(w.spawned) <= {"ssh", "ssh.exe"} or os.name != "nt", "the 06-03 evidence allowlist would refuse it"
    return "PASS: hash sha x3 == expected, acks delivered+consumed, 1 identity kill, gone, cleanup confirmed"


@gate("V-DJ-REMOTE-CERT-NOT-PASS-ON-CORRUPT")
def _():
    fake = FakeOps(stdout=cert.expected_stdout())
    fake.corrupt_fetch = True
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    # an adapter-side integrity failure on a reachable host is FAIL, not an environment UNVERIFIED
    assert ev["row"] == "FAIL", (ev["row"], ev["reason"])
    assert ev["hash_job"]["state"] != SUCCEEDED, ev["hash_job"]
    return f"corrupt fetch -> row {ev['row']} ({ev['reason'][:80]})"


@gate("V-DJ-REMOTE-CERT-SCRUB")
def _():
    local = os.path.expanduser("~")
    fake = FakeOps(stdout=cert.expected_stdout(),
                   stderr=f"warning: {local}{os.sep}.ssh{os.sep}known_hosts; {FakeOps.REMOTE_HOME}/uaef-jobs")
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    raw = " ".join(_strings(ev))
    assert local in raw and FakeOps.REMOTE_HOME in raw, "the probe planted no home path: the gate could not fail"
    out = TMP / f"live_scrub_{key()}.json"
    cert.write_evidence(ev, out)
    text = " ".join(_strings(json.loads(out.read_text(encoding="utf-8"))))
    for needle in (local, local.replace("\\", "/"), FakeOps.REMOTE_HOME):
        assert needle not in text, f"{needle!r} survived the scrub"
    assert not out.read_bytes().startswith(b"\xef\xbb\xbf"), "BOM written"
    return "local and remote home scrubbed to ~ in the written evidence; no BOM"


@gate("V-DJ-REMOTE-CERT-LINK-UNVERIFIED")
def _():
    class LaunchLinkDown(FakeOps):
        def launch(self, jdir, argv):
            self.calls.append(("launch", jdir, list(argv)))
            raise RemoteLinkError("ssh rc 255: ssh: connect to host gex44 port 22: Connection timed out")

    fake = LaunchLinkDown(stdout=cert.expected_stdout())
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    assert ev["row"] == "UNVERIFIED" and "link" in ev["reason"], (ev["row"], ev["reason"])
    assert ev["hash_job"]["state"] == FAILED and cert.is_link_failure(ev["hash_job"]["reason"]), ev["hash_job"]
    assert not cert.is_link_failure("integrity: local sha256 a != remote b"), "integrity read as a link failure"
    return f"launch link failure -> row UNVERIFIED ({ev['reason'][:90]})"


class CancelLaunchLinkDown(FakeOps):
    """The hash job launches normally; the cancel job's launch (its argv sleeps) loses the ssh link."""

    def launch(self, jdir, argv):
        if any("sleep" in str(a) for a in argv):
            self.calls.append(("launch", jdir, list(argv)))
            raise RemoteLinkError("ssh rc 255: ssh: connect to host gex44 port 22: Connection timed out")
        return super().launch(jdir, argv)


def probe_link_does_not_hide_fail() -> None:
    """W7 D0 (06-VERIFICATION W3): a corrupt hash fetch plus a link failure on the OTHER job must stay FAIL."""
    fake = CancelLaunchLinkDown(stdout=cert.expected_stdout())
    fake.corrupt_fetch = True
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    if not cert.is_link_failure(ev["cancel_job"].get("reason", "")):
        raise RuntimeError(f"setup: the cancel job did not land a link failure: {ev['cancel_job']}")
    if not (ev["row"] == "FAIL" and "hash job" in ev["reason"]):
        raise AssertionError(f"corrupt hash job hidden by the cancel job's link failure: row {ev['row']} "
                             f"({ev['reason'][:90]})")


@gate("V-DJ-REMOTE-CERT-LINK-DOES-NOT-HIDE-FAIL")
def _():
    probe_link_does_not_hide_fail()
    fake = CancelLaunchLinkDown(stdout=cert.expected_stdout())   # clean hash job, link failure on the cancel only
    ad, ops = cert.build(fake, fresh_db())
    ev = cert.certify(ad, ops)
    assert ev["hash_job"]["state"] == SUCCEEDED, ev["hash_job"]
    assert ev["row"] == "UNVERIFIED" and "link" in ev["reason"], (ev["row"], ev["reason"])
    return ("corrupt hash + link-failed cancel -> FAIL (hash job named); clean hash + link-failed cancel -> "
            f"UNVERIFIED ({ev['reason'][:70]})")


# The grandchild is handed the child's stdout/stderr explicitly: on Windows only then does it inherit the pipe
# handles (a bare Popen does not), and so killing the child leaves the pipes open for 12 s.
GRANDCHILD = ("import subprocess,sys,time;"
              "subprocess.Popen([sys.executable,'-c','import time;time.sleep(12)'],stdout=sys.stdout,"
              "stderr=sys.stderr);time.sleep(12)")


def probe_hard_timeout() -> float:
    """A child whose grandchild inherits its pipes: killing the child does not close them."""
    t0 = time.monotonic()
    try:
        remote.run_bounded([sys.executable, "-c", GRANDCHILD], stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=1)
    except subprocess.TimeoutExpired:
        pass
    else:
        raise AssertionError("a 12 s child returned inside a 1 s timeout")
    took = time.monotonic() - t0
    assert took < 1 + remote.DRAIN_AFTER_KILL_S + 3, f"1 s timeout took {took:.1f}s: the timeout is not hard"
    return took


@gate("V-DJ-REMOTE-HARD-TIMEOUT")
def _():
    took = probe_hard_timeout()
    assert SshOps(CFG, ssh_path="ssh").runner is remote.run_bounded, "SshOps does not default to run_bounded"
    return f"1 s timeout with a pipe-holding grandchild raised after {took:.1f}s; SshOps defaults to run_bounded"


@gate("V-DJ-REMOTE-HARD-TIMEOUT-POSIX-SIM")
def _():
    """06-VERIFICATION W2: on POSIX subprocess.run returns soon after the kill, so a mutant built on it would leave the
    HARD-TIMEOUT drill green there. Simulate that here (subprocess.run raises TimeoutExpired at once): the mutant must
    still hang on the grandchild's pipes, i.e. it may not depend on subprocess.run at all."""
    def posix_run(argv, *a, timeout=None, **kw):
        raise subprocess.TimeoutExpired(argv, timeout)

    real_run = subprocess.run
    remote._HARD_TIMEOUT = False
    subprocess.run = posix_run
    t0 = time.monotonic()
    try:
        probe_hard_timeout()
    except AssertionError as exc:
        return (f"_HARD_TIMEOUT=False with a POSIX-like subprocess.run -> red after {time.monotonic() - t0:.1f}s: "
                f"{str(exc)[:80]}")
    finally:
        subprocess.run = real_run
        remote._HARD_TIMEOUT = True
    raise RuntimeError(f"the mutant stayed green under the POSIX simulation ({time.monotonic() - t0:.1f}s): "
                       "V-DJ-REMOTE-MUT-HARD-TIMEOUT would pass vacuously on POSIX")


def probe_dash_root() -> None:
    for r in ("-rf", "a/-rf"):
        try:
            validate_root(r)
        except ValueError:
            continue
        raise AssertionError(f"validate_root accepted the dash-led root {r!r}")


# ---------------------------------------------------------------------------------------------- drills
drill("V-DJ-REMOTE-MUT-HARD-TIMEOUT", "_HARD_TIMEOUT", probe_hard_timeout)
drill("V-DJ-REMOTE-MUT-SHA", "_CHECK_SHA", probe_sha_mismatch)
drill("V-DJ-REMOTE-MUT-START-TICKS", "_CHECK_START_TICKS", probe_pid_reuse)
drill_in("V-DJ-REMOTE-MUT-CERT-LINK-ATTRIBUTION", cert, "_ATTRIBUTE_LINK_PER_JOB", probe_link_does_not_hide_fail)
drill("V-DJ-REMOTE-MUT-SEGMENT-HEAD", "_REQUIRE_ALNUM_SEGMENT_HEAD", probe_dash_root)


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed}/{len(RESULTS)} V-DJ-REMOTE gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
