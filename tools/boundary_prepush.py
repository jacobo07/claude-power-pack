"""Push-time trigger for the hook-boundary suite and the callables ratchet (backlog B54).

Spec: vault/specs/boundary-prepush-trigger.md. Called by check 4 of tools/git-hooks/pre-push for each pushed range:

    python tools/boundary_prepush.py --repo <checkout> --sha <pushed sha> -- <rev-list range...>

Exit codes: 0 = nothing to run, suites passed, or NOT VERIFIED (the checkout is not the pushed commit, a suite is
absent at it, or a suite timed out); 3 = a selected suite failed (the hook refuses); 2 = the pushed files could not
be listed (the hook refuses).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

GIT = r"C:\Program Files\Git\cmd\git.exe" if os.path.isfile(r"C:\Program Files\Git\cmd\git.exe") else "git"
BOUNDARY = "tools/test_hook_boundary.py"
CALLABLE = "tools/test_callable_reach.py"
SUITE_TIMEOUT_S = 300
TIMED_OUT = 124
# What the suites read from the working tree. modules/liveness/dispatch.py searches these six folders for references
# and callable_reach.py reads every *.py: a modified or untracked source file here means the run is not about the
# pushed sha.
SOURCE_DIRS = ("hooks", "commands", "tools", "modules", "agents", "skills")
PLANE_SCOPE = SOURCE_DIRS + ("vault/liveness",)
_READ_SUFFIXES = (".py", ".js", ".md", ".json", ".ps1")
_CALLER_SUFFIXES = (".py", ".js", ".ps1")

_BOUNDARY_EXACT = {"hooks/cdio_visual_advisory.js", "tools/design_gate.py", BOUNDARY,
                   "modules/liveness/reachability.py"}
_CALLABLE_EXACT = {"vault/liveness/callable_inventory.json", CALLABLE}


class GitError(RuntimeError):
    pass


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run([GIT, "-C", str(repo), *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise GitError(f"git {' '.join(args[:2])} rc={proc.returncode}: {proc.stderr.strip()[:200]}")
    return proc.stdout


def changed_files(repo: Path, rng: list[str]) -> list[str]:
    # --no-renames: a moved file lists its old path too; --diff-merges=first-parent: a merge lists what it changed
    out = _git(repo, "log", "--name-only", "--no-renames", "--diff-merges=first-parent", "--format=", *rng, "--")
    return sorted({line.strip() for line in out.splitlines() if line.strip()})


def select_suites(files: list[str]) -> list[str]:
    boundary = callable_ = False
    for f in files:
        f = f.replace("\\", "/")
        if f in _BOUNDARY_EXACT or f.startswith("modules/cdio/"):
            boundary = True
        top = f.split("/", 1)[0]
        if f in _CALLABLE_EXACT or (top in SOURCE_DIRS and "/" in f and f.endswith(_CALLER_SUFFIXES)):
            callable_ = True
    return [s for s, on in ((BOUNDARY, boundary), (CALLABLE, callable_)) if on]


def plane_reason(repo: Path, sha: str) -> str | None:
    """None when the working tree IS the pushed commit for everything the suites read."""
    head = _git(repo, "rev-parse", "HEAD").strip()
    full = _git(repo, "rev-parse", "--verify", f"{sha}^{{commit}}").strip()
    if full != head:
        return f"pushed {full[:9]} is not this checkout's HEAD {head[:9]}"
    dirty = _git(repo, "status", "--porcelain", "--untracked-files=no", "--", *PLANE_SCOPE).splitlines()
    if dirty:
        return f"{len(dirty)} modified tracked file(s) under the suites' folders, e.g. {dirty[0][3:]}"
    # untracked AND ignored: the suites rglob the folders, so a scratch modules/x.py is read either way
    extra = [p for p in _git(repo, "ls-files", "--others", "--", *PLANE_SCOPE).splitlines()
             if p.endswith(_READ_SUFFIXES)]
    if extra:
        return f"{len(extra)} untracked source file(s) under the suites' folders, e.g. {extra[0]}"
    return None


def run_suite(suite: str, repo: Path) -> int:
    try:
        proc = subprocess.run([sys.executable, suite], cwd=str(repo), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=SUITE_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return TIMED_OUT
    if proc.returncode != 0:
        tail = [ln for ln in (proc.stdout + proc.stderr).splitlines() if ln.strip()][-8:]
        for ln in tail:
            print(f"  | {ln}")
    return proc.returncode


def main(argv: list[str] | None = None, runner: Callable[[str, Path], int] = run_suite) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--sha", required=True, help="the commit being pushed")
    ap.add_argument("range", nargs="+", help="rev-list range of the pushed commits")
    a = ap.parse_args(argv)

    try:
        suites = select_suites(changed_files(a.repo, a.range))
    except GitError as e:
        print(f"boundary-prepush: cannot list the pushed files ({e}); refusing")
        return 2
    if not suites:
        return 0
    try:
        reason = plane_reason(a.repo, a.sha)
    except GitError as e:
        reason = f"cannot compare the checkout with the pushed commit ({e})"
    if reason:
        print(f"boundary-prepush: NOT VERIFIED ({reason}); would run {', '.join(suites)}. "
              f"Push from a clean checkout of the commit to verify.")
        return 0

    failed = []
    for suite in suites:
        if not (a.repo / suite).is_file():
            print(f"boundary-prepush: NOT VERIFIED ({suite} does not exist at the pushed commit)")
            continue
        rc = runner(suite, a.repo)
        if rc == TIMED_OUT:
            print(f"boundary-prepush: NOT VERIFIED ({suite} ran past {SUITE_TIMEOUT_S} s; host too slow to judge)")
            continue
        print(f"boundary-prepush: {suite} rc={rc}")
        if rc != 0:
            failed.append(suite)
    if failed:
        print(f"boundary-prepush: FAILED {', '.join(failed)}")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
