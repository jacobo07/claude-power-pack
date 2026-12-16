"""Process identity that survives pid recycling, and whole-tree termination.

A pid alone is not a process: the OS hands the same number to a new process after the old
one exits. Identity here is (pid, creation time, command-line sha256); two observations name
the same process only when all three agree. An unreadable field is None, and None never
matches, so an identity we could not establish is never mistaken for a live worker.
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import subprocess
import sys
from dataclasses import asdict, dataclass

try:
    import psutil  # type: ignore
except ImportError:  # pragma: no cover - psutil is present on this estate; absence degrades to "unknown"
    psutil = None

KILL_TIMEOUT_S = 15
_KILL_DESCENDANTS = True  # mutation-drill switch (tests only): False kills the root alone (drill V-DJ-ADV-MUT-KILL-TREE)
_CHECK_CREATE_TIME = True  # mutation-drill switch (tests only): False ignores creation time (drill V-DJ-ADV-MUT-PID-IDENTITY)


@dataclass(frozen=True)
class ProcIdent:
    pid: int
    created: float | None
    cmdline_sha256: str | None

    def to_dict(self) -> dict:
        return asdict(self)


def cmdline_sha256(argv) -> str:
    """Stable hash of an argv list (json, so quoting differences cannot collide)."""
    return hashlib.sha256(json.dumps([str(a) for a in argv]).encode("utf-8")).hexdigest()


def identify(pid: int) -> ProcIdent | None:
    """Observe a running process. None when it does not exist (or cannot be observed)."""
    if psutil is None:
        return None
    try:
        p = psutil.Process(pid)
        with p.oneshot():
            created = p.create_time()
            try:
                argv = p.cmdline()
            except (psutil.AccessDenied, psutil.ZombieProcess):
                argv = None
    except (psutil.NoSuchProcess, psutil.AccessDenied, ProcessLookupError):
        return None
    return ProcIdent(pid, created, cmdline_sha256(argv) if argv else None)


def same_process(a: ProcIdent | None, b: ProcIdent | None) -> bool:
    if a is None or b is None:
        return False
    if a.created is None or b.created is None or a.cmdline_sha256 is None or b.cmdline_sha256 is None:
        return False
    same_created = abs(a.created - b.created) < 1e-3 if _CHECK_CREATE_TIME else True
    return a.pid == b.pid and same_created and a.cmdline_sha256 == b.cmdline_sha256


def is_alive(ident: ProcIdent | None) -> bool:
    """True only when the recorded process (not merely its pid) still runs."""
    if ident is None:
        return False
    return same_process(ident, identify(ident.pid))


def popen_group_kwargs() -> dict:
    """Spawn kwargs that give the child its own process group, so the whole tree can be killed."""
    if sys.platform == "win32":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


class PeakRss:
    """UAEF W6 D5: the peak resident memory of a running job -- the child plus its descendants, the same tree
    kill_tree treats as the job -- sampled by a daemon thread every interval_s while it runs.

    Neither spawn site has a poll loop (both block in communicate), so the sampler is a separate thread and the
    timeout / kill path is untouched. A sample counts only while the root's create_time matches the recorded
    identity (a recycled pid is never measured); a failed read is skipped, never counted as 0. stop() returns
    the peak in MB rounded to 1 decimal, or None when nothing was measured (psutil missing, no identity, every
    read failed). Absent is never 0."""

    def __init__(self, ident: ProcIdent | None, interval_s: float = 0.25):
        import threading
        self.ident, self.interval_s = ident, interval_s
        self._stop = threading.Event()
        self._thread = None
        self._peak: float | None = None
        self._dead = False

    @classmethod
    def begin(cls, ident: ProcIdent | None, interval_s: float = 0.25) -> "PeakRss":
        s = cls(ident, interval_s)
        s.start()
        return s

    def _sample(self) -> None:
        if self._dead:
            return
        try:
            root = psutil.Process(self.ident.pid)
            created = root.create_time()
            if self.ident.created is None or abs(created - self.ident.created) >= 1e-3:
                self._dead = True  # not the recorded process any more: stop measuring
                return
            total = root.memory_info().rss
        except Exception:  # noqa: BLE001 -- an unreadable root is a skipped sample, never a 0
            return
        try:
            kids = root.children(recursive=True)
        except Exception:  # noqa: BLE001 -- descendants unreadable: the root alone is still a real lower bound
            kids = []
        for k in kids:
            try:
                total += k.memory_info().rss
            except Exception:  # noqa: BLE001 -- a vanished or access-denied descendant is skipped
                continue
        if total > 0 and (self._peak is None or total > self._peak):
            self._peak = float(total)

    def _run(self) -> None:
        while not self._stop.wait(self.interval_s):
            self._sample()

    def start(self) -> None:
        import threading
        if psutil is None or self.ident is None:
            return
        self._sample()
        self._thread = threading.Thread(target=self._run, name="peak-rss", daemon=True)
        self._thread.start()

    def stop(self) -> float | None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
        if self._peak is None:
            return None
        return round(self._peak / (1024 * 1024), 1)


def kill_tree(ident: ProcIdent) -> dict:
    """Kill the recorded process and its descendants. Refuses when the pid now belongs to
    another process (recycled): killing it would hit something the store never started."""
    live = identify(ident.pid)
    if not same_process(ident, live):
        return {"killed": False, "reason": "not the recorded process (exited or pid recycled)", "pids": []}
    # Descendants are listed BEFORE anything dies: once the root exits, its children are
    # re-parented and no longer reachable by walking down from it.
    try:
        root = psutil.Process(ident.pid)
        procs = [root] + root.children(recursive=True) if _KILL_DESCENDANTS else [root]
    except psutil.NoSuchProcess:
        return {"killed": False, "reason": "exited before kill", "pids": []}
    pids = [p.pid for p in procs]
    if sys.platform != "win32":
        try:
            if _KILL_DESCENDANTS:
                os.killpg(os.getpgid(ident.pid), signal.SIGKILL)
            else:
                os.kill(ident.pid, signal.SIGKILL)  # the mutant: the root alone
        except (ProcessLookupError, PermissionError):
            pass  # fall through to per-process kill below
    else:
        tree = ["/T"] if _KILL_DESCENDANTS else []
        subprocess.run(["taskkill", *tree, "/F", "/PID", str(ident.pid)],
                       capture_output=True, text=True, timeout=KILL_TIMEOUT_S)
    for p in procs:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            continue
    gone, alive = psutil.wait_procs(procs, timeout=KILL_TIMEOUT_S)
    return {"killed": not alive, "reason": f"killed {len(gone)}/{len(procs)}", "pids": pids,
            "survivors": [p.pid for p in alive]}
