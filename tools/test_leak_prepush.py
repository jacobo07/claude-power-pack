#!/usr/bin/env python3
"""V-LEAKPUSH-*: tools/leak_prepush.py and Check 3 of tools/git-hooks/pre-push, driven from both poles on a scratch repo.

  python tools/test_leak_prepush.py      # exit 0 = all PASS
The planted client name is synthetic ("Acmelease"); the real denylist is never read by this test.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "leak_prepush.py"
HOOK = ROOT / "tools" / "git-hooks" / "pre-push"
RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail[:200]))


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def env(deny: Path | None, **extra):
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "PP_LEAK_PUSH", "PP_PUSH_DENYLIST")}
    e["PP_PUSH_DENYLIST"] = str(deny) if deny else str(Path(tempfile.gettempdir()) / "no-such-denylist.txt")
    e["CPP_PYTHON"] = sys.executable
    e.update(extra)
    return e


def run_tool(repo: Path, rng: list[str], e: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--repo", str(repo), "--", *rng], capture_output=True, text=True, env=e)


def run_hook(repo: Path, stdin: str, e: dict) -> subprocess.CompletedProcess:
    sh = shutil.which("sh") or r"C:\Program Files\Git\bin\sh.exe"
    # bytes, not text: text mode on Windows turns "\n" into "\r\n" and the hook would read "<sha>\r" (git itself sends LF)
    r = subprocess.run([sh, str(repo / ".git" / "hooks" / "pre-push"), "origin", "https://github.com/example/repo.git"],
                       cwd=repo, input=stdin.encode(), capture_output=True, env=e)
    return subprocess.CompletedProcess(r.args, r.returncode, r.stdout.decode(errors="replace"), r.stderr.decode(errors="replace"))


def main() -> int:
    d = Path(tempfile.mkdtemp(prefix="leakpush-"))
    try:
        repo = d / "r"
        repo.mkdir()
        git("init", "-q", "-b", "main", cwd=repo)
        git("config", "user.name", "t", cwd=repo)
        git("config", "user.email", "t@example.com", cwd=repo)
        (repo / "tools").mkdir()
        shutil.copy(TOOL, repo / "tools" / "leak_prepush.py")
        (repo / "a.md").write_text("base\n")
        git("add", ".", cwd=repo)
        git("commit", "-qm", "base", cwd=repo)
        base = git("rev-parse", "HEAD", cwd=repo)
        (repo / "a.md").write_text("base\nTenant A ran a test.\n")
        git("commit", "-qam", "clean", cwd=repo)
        clean = git("rev-parse", "HEAD", cwd=repo)
        (repo / "b.md").write_text("notes about acmelease pricing\n")
        git("add", ".", cwd=repo)
        git("commit", "-qm", "leak in content", cwd=repo)
        leak = git("rev-parse", "HEAD", cwd=repo)
        deny = d / "deny.txt"
        deny.write_text("# test\nAcmelease\n", encoding="utf-8")

        r = run_tool(repo, [f"{base}..{clean}"], env(deny))
        check("V-LEAKPUSH-CLEAN-PASSES", r.returncode == 0, r.stderr)
        r = run_tool(repo, [f"{base}..{leak}"], env(deny))
        check("V-LEAKPUSH-NAME-REFUSED", r.returncode == 3 and "a***(9)" in r.stderr, r.stderr)
        check("V-LEAKPUSH-OUTPUT-MASKED", "acmelease" not in (r.stderr + r.stdout).lower(), r.stderr)
        r = run_tool(repo, [leak, "--not", base], env(deny))
        check("V-LEAKPUSH-NOT-RANGE", r.returncode == 3, r.stderr)
        r = run_tool(repo, [f"{base}..{leak}"], env(None))
        check("V-LEAKPUSH-NO-DENYLIST-UNKNOWN", r.returncode == 0 and "UNKNOWN" in r.stderr, r.stderr)
        r = run_tool(repo, [f"{base}..{leak}"], env(deny, PP_LEAK_PUSH="off"))
        check("V-LEAKPUSH-BYPASS-ANNOUNCED", r.returncode == 0 and "BYPASSED" in r.stderr, r.stderr)
        r = run_tool(repo, ["no-such-rev..HEAD"], env(deny))
        check("V-LEAKPUSH-GIT-ERROR-FAILS-CLOSED", r.returncode == 2, r.stderr)
        # a client name in a FILE PATH only
        (repo / "acmelease-notes.md").write_text("nothing\n")
        git("add", ".", cwd=repo)
        git("commit", "-qm", "path leak", cwd=repo)
        r = run_tool(repo, [f"{leak}..HEAD"], env(deny))
        check("V-LEAKPUSH-PATH-REFUSED", r.returncode == 3, r.stderr)
        # a client domain ONLY in the author email (files clean): the 2026-12-02 rewrite found 7,156 such commits
        pathleak = git("rev-parse", "HEAD", cwd=repo)
        (repo / "c.md").write_text("clean\n")
        git("add", ".", cwd=repo)
        git("-c", "user.email=me@acmelease.es", "commit", "-qm", "ident", cwd=repo)
        r = run_tool(repo, [f"{pathleak}..HEAD"], env(deny))
        check("V-LEAKPUSH-AUTHOR-EMAIL-REFUSED", r.returncode == 3 and "author" in r.stderr, r.stderr)
        identleak = git("rev-parse", "HEAD", cwd=repo)
        (repo / "d.md").write_text("clean\n")
        git("add", ".", cwd=repo)
        git("commit", "-qm", "ship the Acmelease thing", cwd=repo)
        r = run_tool(repo, [f"{identleak}..HEAD"], env(deny))
        check("V-LEAKPUSH-MESSAGE-REFUSED", r.returncode == 3 and "message" in r.stderr, r.stderr)
        msgleak = git("rev-parse", "HEAD", cwd=repo)
        (repo / "e.md").write_text("clean\n")
        git("add", ".", cwd=repo)
        git("commit", "-qm", "all clean", cwd=repo)
        r = run_tool(repo, [f"{msgleak}..HEAD"], env(deny))
        check("V-LEAKPUSH-META-CLEAN-PASSES", r.returncode == 0, r.stderr)

        # the real hook, end to end (Check 3 only: CLAUDE_CODE_SESSION_ID is removed, so Check 0 is skipped)
        hooks = repo / ".git" / "hooks"
        shutil.copy(HOOK, hooks / "pre-push")
        zero = "0" * 40
        r = run_hook(repo, f"refs/heads/main {clean} refs/heads/main {base}\n", env(deny))
        check("V-LEAKPUSH-HOOK-CLEAN-PUSH", r.returncode == 0, r.stderr)
        r = run_hook(repo, f"refs/heads/main {leak} refs/heads/main {base}\n", env(deny))
        check("V-LEAKPUSH-HOOK-REFUSES", r.returncode == 1 and "client names" in r.stderr, r.stderr)
        r = run_hook(repo, f"refs/heads/main {zero} refs/heads/old {base}\n", env(deny))
        check("V-LEAKPUSH-HOOK-DELETE-PASSES", r.returncode == 0, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    w = max(len(n) for n, _o, _d in RESULTS)
    for n, ok, det in RESULTS:
        print(f"{n:<{w}}  {'PASS' if ok else 'FAIL'}  {'' if ok else det}")
    fails = sum(1 for _n, ok, _d in RESULTS if not ok)
    print(f"LEAKPUSH_PASS={len(RESULTS) - fails}/{len(RESULTS)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
