#!/usr/bin/env python3
"""Shared helpers for the V-HI-* installer gates (plan 02-01; later plans reuse, never rename).

Everything here is stdlib-only. Temp homes, a sanitised PATH, a CLI runner whose child process sees a
temp USERPROFILE/HOME (so a wrong HOME can never reach the real ~/.claude), tree snapshots, and
source-substitution repo copies for mutants (an inapplicable mutant is itself a FAIL).
"""
from __future__ import annotations

import atexit
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import namedtuple
from pathlib import Path

PP = Path(__file__).resolve().parents[1]
PY = sys.executable
INSTALL_SCRIPT = PP / "tools" / "install_global_core.py"

CliResult = namedtuple("CliResult", "rc out err")
RESULTS: dict = {}
_TEMPS: list = []


class MutantNotApplicable(AssertionError):
    pass


# --------------------------------------------------------------------------- result recording

def _rec(gate: str, kind: str, text: str) -> None:
    base = gate.split(":")[0]
    RESULTS.setdefault(base, {"ok": [], "fail": [], "unmeasured": []})[kind].append((gate, text))


def ok(gate: str, evidence: str) -> None:
    print(f"  [PASS] {gate}: {evidence}")
    _rec(gate, "ok", evidence)


def fail(gate: str, diagnostic: str) -> None:
    print(f"  [FAIL] {gate}: {diagnostic}")
    _rec(gate, "fail", diagnostic)


def unmeasured(gate: str, why: str) -> None:
    print(f"  [UNMEASURED] {gate}: {why}")
    _rec(gate, "unmeasured", why)


def check(gate: str, cond: bool, evidence: str, diagnostic: str) -> bool:
    (ok if cond else fail)(gate, evidence if cond else diagnostic)
    return bool(cond)


# --------------------------------------------------------------------------- temp dirs and homes

def _cleanup() -> None:
    for d in _TEMPS:
        shutil.rmtree(d, ignore_errors=True)


atexit.register(_cleanup)


def make_temp_dir(prefix: str = "hi-") -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    _TEMPS.append(d)
    return d


def make_temp_home() -> Path:
    h = make_temp_dir("hi-home-") / "home"
    h.mkdir()
    return h


# --------------------------------------------------------------------------- PATH sanitising

_EXTS = ("", ".exe", ".cmd", ".bat", ".ps1", ".com")


def _holds(directory: str, names) -> bool:
    for n in names:
        for e in _EXTS:
            if (Path(directory) / (n + e)).is_file():
                return True
    return False


def sanitized_path(without=("claude",)) -> str:
    """PATH = python dir + codex dir + system dirs, minus every directory holding any of `without`."""
    sysroot = os.environ.get("SystemRoot", r"C:\Windows")
    cands = [str(Path(PY).parent)]
    w = shutil.which("codex")
    if w:
        cands.append(str(Path(w).parent))
    cands += [str(Path(sysroot) / "System32"), sysroot, str(Path(sysroot) / "System32" / "Wbem")]
    keep, seen = [], set()
    for d in cands:
        k = os.path.normcase(d)
        if k in seen or not os.path.isdir(d):
            continue
        seen.add(k)
        if not _holds(d, without):
            keep.append(d)
    return os.pathsep.join(keep)


# --------------------------------------------------------------------------- CLI runner

def _child_env(home: Path, path=None, env_overrides=None) -> dict:
    env = dict(os.environ)
    drive, rest = os.path.splitdrive(str(home))
    env.update(USERPROFILE=str(home), HOME=str(home), HOMEDRIVE=drive, HOMEPATH=rest or "\\",
               CLAUDEPP_SNAPSHOT_DISABLE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("CODEX_HOME", None)
    if path is not None:
        env["PATH"] = path
    env.update(env_overrides or {})
    return env


def run_proc(cmd, env, cwd, timeout: float = 120.0) -> CliResult:
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(cwd))
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        out, err = p.communicate()
        return CliResult(124, out.decode("utf-8", "replace"), "TIMEOUT\n" + err.decode("utf-8", "replace"))
    return CliResult(p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"))


def run_cli(args, env_overrides=None, path=None, home=None, script=None, cwd=None,
            timeout: float = 120.0) -> CliResult:
    """Run a script (default the repo installer) with a temp USERPROFILE/HOME and the snapshot task off."""
    home = Path(home) if home else make_temp_home()
    env = _child_env(home, path, env_overrides)
    return run_proc([PY, str(script or INSTALL_SCRIPT), *[str(a) for a in args]], env,
                    cwd or home, timeout)


def home_precondition(home: Path) -> bool:
    """The child's Path.home() must equal the temp home, else the gate could touch the real home."""
    r = run_proc([PY, "-c", "from pathlib import Path;print(Path.home())"], _child_env(home), home, 30)
    return r.rc == 0 and os.path.normcase(r.out.strip()) == os.path.normcase(str(home))


def run_child_code(code: str, cwd: Path, home: Path, timeout: float = 120.0) -> CliResult:
    return run_proc([PY, "-c", code], _child_env(home), cwd, timeout)


# --------------------------------------------------------------------------- snapshots

def tree_snapshot(root) -> dict:
    """rel path -> sha256 for every file (stat only for secret-named files), '<dir>' for directories."""
    root = Path(root)
    snap: dict = {}
    if not root.is_dir():
        return snap
    for dirpath, dirs, files in os.walk(root):
        dirs.sort()
        for d in dirs:
            snap[os.path.relpath(os.path.join(dirpath, d), root).replace(os.sep, "/")] = "<dir>"
        for f in sorted(files):
            full = os.path.join(dirpath, f)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            low = f.lower()
            if low.startswith("auth") or "credential" in low or "token" in low:
                st = os.stat(full)
                snap[rel] = f"stat:{st.st_size}:{st.st_mtime_ns}"
            else:
                snap[rel] = hashlib.sha256(Path(full).read_bytes()).hexdigest()
    return snap


def snapshot(home) -> dict:
    """The Phase 1 probe snapshot (tools/host_interop_probe.py::snapshot_codex_home), via importlib."""
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    spec = importlib.util.spec_from_file_location("hi_probe_for_gate", PP / "tools" / "host_interop_probe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.snapshot_codex_home(str(home))


# --------------------------------------------------------------------------- mutant repo copies

def apply_mutation(base: Path, rel: str, old: str, new: str) -> None:
    p = base / rel
    text = p.read_text(encoding="utf-8")
    n = text.count(old)
    if n != 1:
        raise MutantNotApplicable(f"{rel}: pattern occurs {n}x, expected exactly 1: {old!r}")
    p.write_text(text.replace(old, new), encoding="utf-8", newline="")


def make_temp_repo(mutate=None) -> Path:
    """Temp repo = modules/host_interop + skills.json + every skills/<name> the inventory declares for codex.
    mutate maps a file (bare name = modules/host_interop/<name>, or a repo-relative path with '/')
    to (old, new); `old` must occur exactly once."""
    root = make_temp_dir("hi-repo-")
    shutil.copytree(PP / "modules" / "host_interop", root / "modules" / "host_interop",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    inv_rel = Path("tools") / "_inventory" / "skills.json"
    (root / inv_rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PP / inv_rel, root / inv_rel)
    inv = json.loads((PP / inv_rel).read_text(encoding="utf-8"))
    for item in inv["items"]:
        cx = (item.get("hosts") or {}).get("codex")
        if isinstance(cx, dict) and cx.get("compatible") is True:
            shutil.copytree(PP / "skills" / item["name"], root / "skills" / item["name"])
    for fname, (old, new) in (mutate or {}).items():
        rel = fname if "/" in fname else f"modules/host_interop/{fname}"
        apply_mutation(root, rel, old, new)
    return root
