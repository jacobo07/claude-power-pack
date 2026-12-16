"""Remote (GEX44) adapter over direct ssh (UAEF W5, 06-CONTEXT D1-D3).

A job runs on the remote host in `~/<root>/<job_id>/<fence>/`, started detached (nohup + setsid, stdin from
/dev/null), and every outcome lands through the fenced durable-job store. The adapter never uses the VPS
dispatcher and never spends a mission or Dolphin slot: SshOps spawns only `ssh` to the configured alias.

Identity. The remote runner is a session leader, so its pgid equals its pid (asserted at launch). Its identity is
recorded on the attempt row: worker `remote:<host>`, pid = the remote pid, proc_created = the remote start_ticks
(field 22 of /proc/<pid>/stat, clock ticks since the remote boot -- NOT local epoch seconds), cmdline_sha256 = the
sha256 of the quoted remote command. A kill is sent only while (pid, start_ticks) still match, checked here first
and re-checked on the remote side, so a recycled pid is never killed.

Integrity. The result's sha256 is computed locally and compared with the remote one. A mismatch never lands
SUCCEEDED and stores no result row: pure/checkpointable -> FAILED `integrity: ...`; effectful -> OUTCOME_UNKNOWN
`integrity: ...` (store.retry_allowed is True for every FAILED job, so FAILED would invite an automatic re-run of an
effect that may have happened).

Timeout and a lost link are class-aware: effectful -> OUTCOME_UNKNOWN, never FAILED; a pure job on a lost link is
left RUNNING so its lease lapses and recover_expired re-queues it, and its stale attempt is refused by the store.

Capability: `remote_exec` is PASS only when a bounded BatchMode probe exits 0; anything else is UNVERIFIED with
its class. It is never BLOCKED: no Owner credential is missing (D3).
"""
from __future__ import annotations

import abc
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from modules.durable_job.adapters.base import PASS, UNVERIFIED, Adapter, Capability, Submission
from modules.durable_job.store import CANCELLED, EFFECTFUL, FAILED, OUTCOME_UNKNOWN, RUNNING, SUCCEEDED

KIND = "remote_run"
WORKER_PREFIX = "remote:"   # admission.REMOTE_WORKER_PREFIX: a remote job never holds a local slot

# Mutation-drill switches (tools/test_durable_job_remote.py). Production never turns these off.
_CHECK_SHA = True
_CHECK_START_TICKS = True
_HARD_TIMEOUT = True
_REQUIRE_ALNUM_SEGMENT_HEAD = True  # W7 D0 (06 W4): False accepts a '-' or '.' led root segment again

DRAIN_AFTER_KILL_S = 5.0


def run_bounded(argv, *, stdin=None, capture_output=True, timeout=None, **kw):
    """subprocess.run with a timeout that actually bounds the call.

    On Windows, subprocess.run kills the child on timeout and then drains its pipes with NO bound. If anything else
    holds a pipe handle, the call blocks until that holder exits. Live cert run 2 of 06-03 (2026-12-11): a 60 s ssh
    call returned after 19.6 min. Here the drain after the kill is bounded too, and the call raises TimeoutExpired
    within timeout + DRAIN_AFTER_KILL_S."""
    if not _HARD_TIMEOUT:
        # The mutant (tests only). It reproduces the Windows unbounded drain on EVERY platform: kill, then drain with
        # no bound. subprocess.run on POSIX waits after the kill differently, so a mutant built on it could leave
        # V-DJ-REMOTE-MUT-HARD-TIMEOUT passing vacuously there (06-VERIFICATION W2).
        pipe = subprocess.PIPE if capture_output else None
        proc = subprocess.Popen(argv, stdin=stdin, stdout=pipe, stderr=pipe, **kw)
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()   # NO bound: blocks while any other holder keeps a pipe open
            raise subprocess.TimeoutExpired(argv, timeout) from None
        return subprocess.CompletedProcess(argv, proc.returncode, out, err)
    pipe = subprocess.PIPE if capture_output else None
    proc = subprocess.Popen(argv, stdin=stdin, stdout=pipe, stderr=pipe, **kw)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.communicate(timeout=DRAIN_AFTER_KILL_S)
        except subprocess.TimeoutExpired:
            # Abandon the drain. Do NOT close the pipes: on Windows a close waits for the buffer lock that the
            # blocked reader thread holds, which is the same unbounded wait (measured: 12.3 s for a 1 s timeout).
            # The reader threads are daemons and end when the last pipe holder exits.
            pass
        raise subprocess.TimeoutExpired(argv, timeout) from None
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)

# Every pattern ends in \Z, never $: Python's $ also matches just before a trailing newline, so "a\n" passed all four
# (08-01 finding, closed in 08-02; gate V-DJ-REMOTE-INPUT-VALIDATION).
_HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")
# A root segment must start alphanumeric (06-VERIFICATION W4): a '-' led segment reaches `mkdir -p` / `stat` as an
# option, a '.' led one is a hidden dir. The old any-head pattern is kept only for the mutation drill.
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_SEGMENT_RE_ANY_HEAD = re.compile(r"^[A-Za-z0-9._-]+\Z")
_JOB_ID_RE = re.compile(r"^[0-9a-f]{32}\Z")
_FETCHABLE = ("stdout", "stderr")


class RemoteLinkError(Exception):
    """The ssh transport failed (timeout, rc 255, no ssh). Says nothing about the remote job itself."""


class RemoteFetchRefused(Exception):
    """The remote side refused a fetch (missing file, over the byte cap)."""


def validate_host(host: str) -> str:
    if not isinstance(host, str) or not _HOST_RE.match(host):
        raise ValueError(f"remote host {host!r} is not a plain alias (a leading '-' would be an ssh option)")
    return host


def validate_root(root: str) -> str:
    if not isinstance(root, str) or not root or root.startswith("/") or "\\" in root:
        raise ValueError(f"remote root {root!r} must be a relative path under the remote $HOME")
    seg_re = _SEGMENT_RE if _REQUIRE_ALNUM_SEGMENT_HEAD else _SEGMENT_RE_ANY_HEAD
    for seg in root.split("/"):
        if seg in ("", ".", "..") or not seg_re.match(seg):
            raise ValueError(f"remote root {root!r} has an illegal segment {seg!r}")
    return root


@dataclass(frozen=True)
class RemoteConfig:
    host: str = "gex44"
    key_path: str = "~/.ssh/kobicraft_gex44"
    root: str = "uaef-jobs"
    connect_timeout_s: int = 10
    # GEX44 recipe (memory reference_gex44_mission_arming_recipe): ssh retries the connect itself, DSCP marking is
    # off (the local network drops it), and a dead link is noticed in seconds. Live run 1 of 06-03 lost the link on
    # the first script call without these.
    connection_attempts: int = 3
    server_alive_s: int = 5
    call_timeout_s: float = 30.0   # work budget per call; the connect budget below is added on top
    fetch_timeout_s: float = 60.0
    poll_s: float = 2.0
    link_retries: int = 3
    max_result_bytes: int = 16 * 1024 * 1024

    def __post_init__(self):
        validate_host(self.host)
        validate_root(self.root)

    @classmethod
    def from_env(cls, **overrides) -> "RemoteConfig":
        kw = {"host": os.environ.get("CPP_REMOTE_HOST") or "gex44",
              "root": os.environ.get("CPP_REMOTE_ROOT") or "uaef-jobs"}
        kw.update(overrides)
        return cls(**kw)

    @property
    def key(self) -> Path:
        return Path(os.path.expanduser(self.key_path))

    @property
    def connect_budget_s(self) -> int:
        """Worst-case time ssh may spend connecting (every attempt timing out). A local timeout below this kills
        ssh's own retries, so every local timeout is this plus the work budget."""
        return self.connect_timeout_s * self.connection_attempts


def job_dir(root: str, job_id: str, fence: int) -> str:
    """`<root>/<job_id>/<fence>`, relative to the remote $HOME. Validated before any path is formed."""
    validate_root(root)
    if not isinstance(job_id, str) or not _JOB_ID_RE.match(job_id):
        raise ValueError(f"job_id {job_id!r} is not 32 lowercase hex")
    if isinstance(fence, bool) or not isinstance(fence, int) or fence < 1:
        raise ValueError(f"fence {fence!r} must be an int >= 1")
    return f"{root}/{job_id}/{fence}"


def quoted_command(argv) -> str:
    """The remote command line. Each element is quoted; a newline could end the runner heredoc, so it is refused."""
    argv = [str(a) for a in argv]
    if not argv:
        raise ValueError("empty argv")
    for a in argv:
        if "\n" in a or "\r" in a or "\x00" in a:
            raise ValueError("argv elements may not contain newlines or NUL")
    return " ".join(shlex.quote(a) for a in argv)


# ----------------------------------------------------------------------------------- transport
class RemoteOps(abc.ABC):
    """What the adapter needs from a remote host. Every op raises RemoteLinkError on a transport failure."""

    @abc.abstractmethod
    def probe(self) -> dict: ...            # {"cls": "ok"|<failure class>, "rc": int|None, "stderr": str}

    @abc.abstractmethod
    def launch(self, jdir: str, argv) -> dict: ...   # {"pid", "pgid", "start_ticks"}

    @abc.abstractmethod
    def read_state(self, jdir: str, pid: int) -> dict: ...  # {exit_code, sha256, live_start_ticks, dir_exists}

    @abc.abstractmethod
    def fetch(self, jdir: str, name: str, max_bytes: int) -> bytes: ...

    @abc.abstractmethod
    def kill_group(self, pgid: int, pid: int, expected_start_ticks: int) -> dict: ...  # {"killed", "reason"}

    @abc.abstractmethod
    def cleanup(self, jdir: str) -> bool: ...

    @abc.abstractmethod
    def facts(self) -> dict: ...


def _stat_field22(var: str) -> str:
    """bash: set START to field 22 (starttime) of /proc/$<var>/stat, parsed after the last ')'."""
    return (f's=$(cat /proc/${var}/stat 2>/dev/null) || s=""; START=""; '
            f'if [ -n "$s" ]; then s=${{s##*) }}; set -- $s; START="${{20}}"; fi')


class SshOps(RemoteOps):
    """argv-only ssh: BatchMode=yes, ConnectTimeout, the key, a hard local timeout, stdin never inherited."""

    def __init__(self, config: RemoteConfig | None = None, runner=None, ssh_path: str | None = None):
        self.config = config or RemoteConfig.from_env()
        self.runner = runner if runner is not None else run_bounded
        self.ssh_path = ssh_path if ssh_path is not None else shutil.which("ssh")
        self.spawned: list[str] = []   # basename of every argv[0] handed to the runner (06-03 evidence `spawned`)

    def _argv(self, tail) -> list[str]:
        if not self.ssh_path:
            raise RemoteLinkError("no ssh binary on PATH")
        c = self.config
        # normcase: Windows names are case-insensitive and shutil.which returns `ssh.EXE` (live cert run 3).
        self.spawned.append(os.path.normcase(os.path.basename(self.ssh_path)))
        return [self.ssh_path, "-i", str(c.key), "-o", "BatchMode=yes", "-o", f"ConnectTimeout={c.connect_timeout_s}",
                "-o", f"ConnectionAttempts={c.connection_attempts}", "-o", "IPQoS=none",
                "-o", f"ServerAliveInterval={c.server_alive_s}", validate_host(c.host), *tail]

    def probe(self) -> dict:
        c = self.config
        if not self.ssh_path:
            return {"cls": "no_ssh", "rc": None, "stderr": ""}
        if not c.key.exists():
            return {"cls": "no_key", "rc": None, "stderr": ""}
        try:
            p = self.runner(self._argv(["true"]), stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=c.connect_budget_s + 5)
        except FileNotFoundError:
            return {"cls": "no_ssh", "rc": None, "stderr": ""}
        except subprocess.TimeoutExpired:
            return {"cls": "probe_timeout", "rc": None, "stderr": ""}
        err = _text(p.stderr)
        if p.returncode == 0:
            return {"cls": "ok", "rc": 0, "stderr": err}
        if "Permission denied" in err:
            return {"cls": "auth_refused", "rc": p.returncode, "stderr": err}
        return {"cls": "unreachable", "rc": p.returncode, "stderr": err}

    def script(self, body: str, *, timeout: float):
        """Run `bash -s` remotely with the script on stdin (a no-BOM LF temp file). rc 255 / timeout -> link error."""
        if "\r" in body:
            raise ValueError("remote script must be LF only")
        data = body.encode("utf-8")
        if not data.endswith(b"\n"):
            data += b"\n"
        fd, path = tempfile.mkstemp(prefix="uaef_remote_", suffix=".sh")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            timeout = timeout + self.config.connect_budget_s   # work budget + worst-case connect (all attempts)
            with open(path, "rb") as stdin:
                try:
                    p = self.runner(self._argv(["bash", "-s"]), stdin=stdin, capture_output=True, timeout=timeout)
                except FileNotFoundError as exc:
                    raise RemoteLinkError(f"ssh not runnable: {exc}") from exc
                except subprocess.TimeoutExpired as exc:
                    raise RemoteLinkError(f"ssh call exceeded {timeout:g}s") from exc
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
        if p.returncode == 255:
            raise RemoteLinkError(f"ssh rc 255: {_text(p.stderr)[:160]}")
        return p

    @staticmethod
    def _kv(p) -> dict:
        out = {}
        for line in _text(p.stdout).splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
        return out

    # -- scripts (every value shlex-quoted; paths are validated relative paths under $HOME) --------------
    def launch_script(self, jdir: str, argv) -> str:
        validate_root(jdir)
        q = shlex.quote(jdir)
        cmd = quoted_command(argv)
        return "\n".join([
            "set -u",
            'cd "$HOME"',
            f"D={q}",
            'if [ -e "$D/pid" ]; then echo "error=already_launched"; exit 3; fi',
            'mkdir -p "$D"',
            "cat > \"$D/run.sh\" <<'UAEF_RUNNER_EOF'",
            'cd "$(dirname "$0")"',
            'echo $$ > pid.tmp && mv pid.tmp pid',
            _stat_field22("$"),   # /proc/$$/stat: the runner's own start_ticks
            'set -- $s; echo "${3}" > pgid.tmp && mv pgid.tmp pgid',
            'echo "$START" > start_ticks.tmp && mv start_ticks.tmp start_ticks',
            f"{cmd} </dev/null >stdout 2>stderr",
            "rc=$?",
            "sha256sum stdout | cut -d' ' -f1 > result.sha256.tmp && mv result.sha256.tmp result.sha256",
            'echo "$rc" > exit_code.tmp && mv exit_code.tmp exit_code',
            "UAEF_RUNNER_EOF",
            'nohup setsid bash "$D/run.sh" </dev/null >/dev/null 2>&1 &',
            'for i in $(seq 1 50); do [ -s "$D/start_ticks" ] && [ -s "$D/pgid" ] && break; sleep 0.1; done',
            'echo "pid=$(cat "$D/pid" 2>/dev/null)"',
            'echo "pgid=$(cat "$D/pgid" 2>/dev/null)"',
            'echo "start_ticks=$(cat "$D/start_ticks" 2>/dev/null)"',
        ]) + "\n"

    def read_state_script(self, jdir: str, pid: int) -> str:
        validate_root(jdir)
        return "\n".join([
            'cd "$HOME"',
            f"D={shlex.quote(jdir)}",
            f"PID={int(pid)}",
            'if [ -d "$D" ]; then echo dir_exists=1; else echo dir_exists=0; fi',
            'echo "exit_code=$(cat "$D/exit_code" 2>/dev/null)"',
            'echo "sha256=$(cat "$D/result.sha256" 2>/dev/null)"',
            _stat_field22("PID"),
            'echo "live_start_ticks=$START"',
        ]) + "\n"

    def fetch_script(self, jdir: str, name: str, max_bytes: int) -> str:
        validate_root(jdir)
        if name not in _FETCHABLE:
            raise ValueError(f"cannot fetch {name!r}")
        return "\n".join([
            'cd "$HOME"',
            f"F={shlex.quote(jdir + '/' + name)}",
            'n=$(stat -c %s "$F" 2>/dev/null) || { echo "missing" >&2; exit 4; }',
            f'if [ "$n" -gt {int(max_bytes)} ]; then echo "too_big=$n" >&2; exit 5; fi',
            'cat "$F"',
        ]) + "\n"

    def kill_script(self, pgid: int, pid: int, expected_start_ticks: int) -> str:
        return "\n".join([
            f"PID={int(pid)}; PGID={int(pgid)}; EXP={int(expected_start_ticks)}",
            'if [ "$PGID" != "$PID" ]; then echo killed=0; echo reason=pgid_not_pid; exit 0; fi',
            _stat_field22("PID"),
            'if [ -z "$START" ]; then echo killed=0; echo reason=gone; exit 0; fi',
            'if [ "$START" != "$EXP" ]; then echo killed=0; echo reason=start_ticks_mismatch; exit 0; fi',
            'kill -TERM -- "-$PGID" 2>/dev/null',
            'for i in $(seq 1 30); do [ -r "/proc/$PID/stat" ] || break; sleep 0.1; done',
            'if [ -r "/proc/$PID/stat" ]; then kill -KILL -- "-$PGID" 2>/dev/null; echo reason=kill; '
            'else echo reason=term; fi',
            "echo killed=1",
        ]) + "\n"

    def cleanup_script(self, jdir: str) -> str:
        # Exactly the validated `<root>/<32-hex>/<int>` dir; then its job parent only when empty. No wildcard.
        parts = jdir.split("/")
        root, jid, fence = "/".join(parts[:-2]), parts[-2], parts[-1]
        exact = job_dir(root, jid, int(fence))
        if exact != jdir:
            raise ValueError(f"cleanup path {jdir!r} is not a validated job dir")
        return "\n".join([
            'cd "$HOME"',
            f"rm -rf -- {shlex.quote(exact)}",
            f"rmdir -- {shlex.quote(root + '/' + jid)} 2>/dev/null || true",
            f'if [ -e {shlex.quote(exact)} ]; then echo ok=0; else echo ok=1; fi',
        ]) + "\n"

    def facts_script(self) -> str:
        return "\n".join([
            'echo "home=$HOME"',   # read only so evidence can scrub it to `~`
            'echo "uname=$(uname -sr)"',
            'echo "python=$(python3 --version 2>&1)"',
            'echo "nproc=$(nproc)"',
            'if [ -r /proc/self/stat ]; then echo proc_stat=1; else echo proc_stat=0; fi',
        ]) + "\n"

    # -- ops -------------------------------------------------------------------------------------
    def launch(self, jdir: str, argv) -> dict:
        p = self.script(self.launch_script(jdir, argv), timeout=self.config.call_timeout_s)
        kv = self._kv(p)
        if p.returncode != 0 or not kv.get("pid") or not kv.get("start_ticks"):
            raise RemoteLaunchFailed(f"launch rc {p.returncode}: {kv.get('error') or _text(p.stderr)[:160]}")
        return {"pid": int(kv["pid"]), "pgid": int(kv.get("pgid") or -1), "start_ticks": int(kv["start_ticks"])}

    def read_state(self, jdir: str, pid: int) -> dict:
        p = self.script(self.read_state_script(jdir, pid), timeout=self.config.call_timeout_s)
        kv = self._kv(p)
        ec = kv.get("exit_code") or ""
        live = kv.get("live_start_ticks") or ""
        return {"exit_code": int(ec) if ec.lstrip("-").isdigit() else None,
                "sha256": kv.get("sha256") or None,
                "live_start_ticks": int(live) if live.isdigit() else None,
                "dir_exists": kv.get("dir_exists") == "1"}

    def fetch(self, jdir: str, name: str, max_bytes: int) -> bytes:
        p = self.script(self.fetch_script(jdir, name, max_bytes), timeout=self.config.fetch_timeout_s)
        if p.returncode != 0:
            raise RemoteFetchRefused(f"fetch {name} rc {p.returncode}: {_text(p.stderr)[:120]}")
        return p.stdout if isinstance(p.stdout, bytes) else str(p.stdout).encode("utf-8")

    def kill_group(self, pgid: int, pid: int, expected_start_ticks: int) -> dict:
        kv = self._kv(self.script(self.kill_script(pgid, pid, expected_start_ticks),
                                  timeout=self.config.call_timeout_s))
        return {"killed": kv.get("killed") == "1", "reason": kv.get("reason", "")}

    def cleanup(self, jdir: str) -> bool:
        return self._kv(self.script(self.cleanup_script(jdir), timeout=self.config.call_timeout_s)).get("ok") == "1"

    def facts(self) -> dict:
        return self._kv(self.script(self.facts_script(), timeout=self.config.call_timeout_s))


class RemoteLaunchFailed(Exception):
    """The launch script ran but did not report a started runner."""


def _text(v) -> str:
    if v is None:
        return ""
    return v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v)


def _scrub(text: str) -> str:
    home = os.path.expanduser("~")
    return text.replace(home, "~").replace(home.replace("\\", "/"), "~")


# ------------------------------------------------------------------------------------- adapter
class RemoteAdapter(Adapter):
    name = "remote"

    def __init__(self, db=None, ops: RemoteOps | None = None, config: RemoteConfig | None = None,
                 clock=time.monotonic, sleep=time.sleep):
        super().__init__(db)
        self.config = config or (getattr(ops, "config", None)) or RemoteConfig.from_env()
        self.ops = ops if ops is not None else SshOps(self.config)
        self.clock = clock
        self.sleep = sleep

    @property
    def worker(self) -> str:
        return f"{WORKER_PREFIX}{self.config.host}"

    def capabilities(self) -> list[Capability]:
        pr = self.ops.probe()
        row = PASS if pr.get("cls") == "ok" else UNVERIFIED
        detail = _scrub(f"{pr.get('cls')}: rc {pr.get('rc')} {(pr.get('stderr') or '').strip()[:160]}").strip()
        return [Capability("remote_exec", row, detail)]

    def _dir(self, jid: str, fence: int) -> str:
        return job_dir(self.config.root, jid, fence)

    def submit(self, mission_id: str, key: str, spec: dict, *, job_class: str,
               timeout_s: float | None = None, wait: bool = True) -> Submission:
        argv = [str(a) for a in spec["argv"]]
        quoted_command(argv)  # refuse an unplaceable argv before anything is enqueued
        st = self._store()
        try:
            jid, created = st.enqueue(mission_id, KIND, key, "1", job_class, payload={"argv": argv},
                                      timeout_s=timeout_s, actor=KIND)
            if not created:  # a repeat key is the same job, never a second launch
                return Submission(jid, False, st.get(jid)["state"])
        finally:
            st.close()
        state, detail = self.start(jid)
        if wait and state == RUNNING:
            state, detail = self.wait(jid)
        return Submission(jid, True, state, detail)

    # -- start ------------------------------------------------------------------------------------
    def start(self, jid: str) -> tuple[str, dict]:
        st = self._store()
        try:
            job = st.get(jid)
            argv = (job["payload"] or {}).get("argv") or []
            cls = job["job_class"]
            lease = max(60.0, 2.0 * float(job["timeout_s"] or 0))
            fence = st.claim(jid, self.worker, lease_s=lease)
            jdir = self._dir(jid, fence)
            cmd = quoted_command(argv)
            try:
                info = self.ops.launch(jdir, argv)
            except (RemoteLinkError, RemoteLaunchFailed) as exc:
                return self._land_unstarted(st, jid, fence, cls, f"launch: {type(exc).__name__}: {exc}"[:200])
            if info.get("pgid") != info.get("pid"):
                return self._land_unstarted(st, jid, fence, cls,
                                            f"launch: pgid {info.get('pgid')} != pid {info.get('pid')}")
            st.record_process(jid, fence, pid=int(info["pid"]), proc_created=float(info["start_ticks"]),
                              cmdline_sha256=hashlib.sha256(cmd.encode("utf-8")).hexdigest())
            st.progress(jid, fence, f"remote launch host={self.config.host} pid={info['pid']}"
                                    f" start_ticks={info['start_ticks']} dir={jdir}")
            return RUNNING, {"fence": fence, "pid": info["pid"], "job_dir": jdir}
        finally:
            st.close()

    @staticmethod
    def _land_unstarted(st, jid, fence, cls, reason) -> tuple[str, dict]:
        # pure: nothing is known to have started; effectful: the command may have started.
        target = OUTCOME_UNKNOWN if cls in EFFECTFUL else FAILED
        st.finish(jid, fence, target, reason=reason)
        return target, {"error": reason}

    # -- attempt identity -------------------------------------------------------------------------
    @staticmethod
    def _attempt(st, jid: str, fence: int) -> dict:
        for a in st.attempts(jid):
            if a["fence"] == fence:
                return a
        raise ValueError(f"{jid}: no attempt with fence {fence}")

    def _stop(self, st, jid: str, fence: int) -> dict:
        """Kill the remote group only while (pid, start_ticks) still match the recorded identity."""
        att = self._attempt(st, jid, fence)
        pid = att.get("pid")
        recorded = None if att.get("proc_created") is None else int(att["proc_created"])
        if pid is None or recorded is None:
            st.progress(jid, fence, "kill refused: no recorded remote identity")
            return {"killed": False, "reason": "no identity"}
        jdir = self._dir(jid, fence)
        state = self.ops.read_state(jdir, int(pid))
        if _CHECK_START_TICKS and state.get("live_start_ticks") != recorded:
            st.progress(jid, fence, "kill refused: start_ticks mismatch or process gone")
            return {"killed": False, "reason": "identity mismatch or gone"}
        res = self.ops.kill_group(int(pid), int(pid), recorded)
        st.progress(jid, fence, f"remote kill: {res}")
        return res

    def cancel(self, job_id: str) -> str:
        state = super().cancel(job_id)
        if state == RUNNING:
            st = self._store()
            try:
                job = st.get(job_id)
                if job and job["state"] == RUNNING and str(job.get("worker") or "").startswith(WORKER_PREFIX):
                    try:
                        self._stop(st, job_id, job["fence"])
                    except RemoteLinkError as exc:  # the waiter retries the stop on its next poll
                        st.progress(job_id, job["fence"], f"remote kill deferred: {exc}"[:200])
            finally:
                st.close()
        return state

    # -- wait and land ----------------------------------------------------------------------------
    def wait(self, jid: str) -> tuple[str, dict]:
        st = self._store()
        try:
            job = st.get(jid)
            if job is None or job["state"] != RUNNING:
                return (job or {}).get("state"), {}
            fence, cls = job["fence"], job["job_class"]
            att = self._attempt(st, jid, fence)
            pid = int(att["pid"])
            recorded = int(att["proc_created"])
            jdir = self._dir(jid, fence)
            lease = max(60.0, 2.0 * float(job["timeout_s"] or 0))
            deadline = None if not job["timeout_s"] else self.clock() + float(job["timeout_s"])
            fails, stop_sent, gone_once = 0, False, False
            while True:
                job = st.get(jid)
                if job["state"] != RUNNING or job["fence"] != fence:
                    return job["state"], {"note": "landed elsewhere"}
                if job["cancel_requested"] and not stop_sent:
                    try:
                        self._stop(st, jid, fence)
                        stop_sent = True
                    except RemoteLinkError:
                        pass
                try:
                    s = self.ops.read_state(jdir, pid)
                    fails = 0
                except RemoteLinkError as exc:
                    fails += 1
                    if fails >= self.config.link_retries:
                        if cls in EFFECTFUL:
                            st.finish(jid, fence, OUTCOME_UNKNOWN, reason=f"link lost: {cls}: {exc}"[:200])
                            return OUTCOME_UNKNOWN, {"link_lost": True}
                        st.progress(jid, fence, f"link lost after {fails} polls; lease left to lapse")
                        return RUNNING, {"link_lost": True}
                    self.sleep(self.config.poll_s)
                    continue
                st.heartbeat(jid, fence, lease_s=lease)
                if s.get("exit_code") is not None:
                    return self._land_exit(st, jid, fence, cls, jdir, s)
                alive = s.get("live_start_ticks") is not None and s.get("live_start_ticks") == recorded
                if not alive:
                    if not gone_once:   # exit_code is written just before the runner exits: read once more
                        gone_once = True
                        continue
                    return self._land_gone(st, jid, fence, cls, jdir, bool(st.get(jid)["cancel_requested"]))
                if deadline is not None and self.clock() >= deadline:
                    try:
                        kill = self._stop(st, jid, fence)
                    except RemoteLinkError as exc:
                        kill = {"killed": False, "reason": f"link: {exc}"[:120]}
                    state = st.timeout(jid, fence, reason=f"timeout after {job['timeout_s']}s; kill {kill}"[:200])
                    if kill.get("killed"):   # never remove the dir of a process that may still be running
                        self._cleanup(st, jid, fence, jdir, landed=True)
                    return state, {"timed_out": True, "kill": kill}
                self.sleep(self.config.poll_s)
        finally:
            st.close()

    def _land_gone(self, st, jid, fence, cls, jdir, cancelled) -> tuple[str, dict]:
        if cancelled:
            target = OUTCOME_UNKNOWN if cls in EFFECTFUL else CANCELLED
            reason = "cancelled: remote group stopped" if target == CANCELLED else "cancelled: effect may have happened"
        else:
            target = OUTCOME_UNKNOWN if cls in EFFECTFUL else FAILED
            reason = "lost: remote process gone without exit_code"
        st.finish(jid, fence, target, reason=reason)
        self._cleanup(st, jid, fence, jdir, landed=True)
        return target, {"reason": reason}

    def _land_exit(self, st, jid, fence, cls, jdir, s) -> tuple[str, dict]:
        """The completed attempt lands here. Every store call is fenced: a stale attempt raises StaleFence."""
        remote_sha = s.get("sha256")
        try:
            body = self.ops.fetch(jdir, "stdout", self.config.max_result_bytes)
        except RemoteFetchRefused as exc:
            body, fetch_error = None, str(exc)
        else:
            fetch_error = None
        local_sha = None if body is None else hashlib.sha256(body).hexdigest()
        if fetch_error is not None or (_CHECK_SHA and local_sha != remote_sha):
            reason = (f"integrity: {fetch_error}" if fetch_error else
                      f"integrity: local sha256 {local_sha} != remote {remote_sha}")[:200]
            target = OUTCOME_UNKNOWN if cls in EFFECTFUL else FAILED
            st.finish(jid, fence, target, reason=reason)
            self._cleanup(st, jid, fence, jdir, landed=True)
            return target, {"integrity": False, "reason": reason}
        att = self._attempt(st, jid, fence)
        manifest = {"host": self.config.host, "remote_sha256": remote_sha, "local_sha256": local_sha,
                    "exit_code": s["exit_code"], "verified": False, "argv_sha256": att.get("cmdline_sha256"),
                    "job_dir": jdir}
        rid = st.put_result(jid, fence, body, manifest=manifest)
        target = SUCCEEDED if s["exit_code"] == 0 else FAILED
        st.finish(jid, fence, target, reason=f"exit {s['exit_code']}")
        self._cleanup(st, jid, fence, jdir, landed=True)
        return target, {"result_id": rid, "exit": s["exit_code"], "sha256": local_sha}

    def _cleanup(self, st, jid, fence, jdir, *, landed: bool) -> None:
        try:
            ok = self.ops.cleanup(jdir)
        except (RemoteLinkError, ValueError) as exc:
            ok = False
            note = f"cleanup failed: {exc}"[:200]
        else:
            note = "cleanup ok" if ok else "cleanup left the dir"
        st.note(jid, "remote", f"{note} ({jdir})")


__all__ = ["KIND", "WORKER_PREFIX", "RemoteConfig", "RemoteLinkError", "RemoteFetchRefused", "RemoteLaunchFailed",
           "RemoteOps", "SshOps", "RemoteAdapter", "job_dir", "quoted_command", "validate_host", "validate_root"]
