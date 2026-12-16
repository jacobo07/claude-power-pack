"""V-BPP-* gates for tools/boundary_prepush.py (backlog B54, spec vault/specs/boundary-prepush-trigger.md).

Every gate runs against a real temporary git repo and drives both poles. The suite runner is injected, so a gate
proves which suites the trigger WOULD run and what it does with their exit codes, without running the real suites.
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

GIT = r"C:\Program Files\Git\cmd\git.exe" if os.path.isfile(r"C:\Program Files\Git\cmd\git.exe") else "git"
_fails = 0
_passes = 0


def check(name: str, ok: bool, detail: str) -> None:
    global _fails, _passes
    if ok:
        _passes += 1
    else:
        _fails += 1
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def git(repo: Path, *args: str) -> str:
    return subprocess.run([GIT, "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def make_repo(tmp: Path, name: str = "r") -> Path:
    """A repo that, like the real one, carries both suites and a tracked file under agents/."""
    repo = tmp / name
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.invalid")
    git(repo, "config", "user.name", "t")
    git(repo, "config", "core.autocrlf", "false")
    for rel in ("README.md", "tools/test_hook_boundary.py", "tools/test_callable_reach.py", "agents/a.md",
                "hooks/cdio_visual_advisory.js"):
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    return repo


def commit(repo: Path, rel: str, text: str = "y\n") -> str:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", f"touch {rel}")
    return git(repo, "rev-parse", "HEAD")


def run(bp, repo: Path, sha: str, rng: list[str], codes: dict | None = None):
    calls: list[str] = []

    def runner(suite: str, cwd: Path) -> int:
        calls.append(suite)
        return (codes or {}).get(suite, 0)

    out = io.StringIO()
    with redirect_stdout(out):
        rc = bp.main(["--repo", str(repo), "--sha", sha, "--", *rng], runner=runner)
    return rc, calls, out.getvalue()


def main() -> int:
    import tools.boundary_prepush as bp

    B, C = bp.BOUNDARY, bp.CALLABLE
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        repo = make_repo(tmp)
        base = git(repo, "rev-parse", "HEAD")

        sha = commit(repo, "docs/notes.md")
        rc, calls, _ = run(bp, repo, sha, [f"{base}..{sha}"])
        b2 = sha
        sha = commit(repo, "modules/cdio/scorer.py")
        rc2, calls2, _ = run(bp, repo, sha, [f"{b2}..{sha}"])
        check("V-BPP-NO-TRIGGER", rc == 0 and calls == [] and rc2 == 0 and calls2 == [B, C],
              f"docs-only push ran {calls} (rc {rc}); a modules/cdio push ran {calls2}")

        cases = {
            ("modules/cdio/scorer.py",): [B, C], ("modules/other/x.py",): [C],
            ("hooks/cdio_visual_advisory.js",): [B, C], ("vault/liveness/callable_inventory.json",): [C],
            ("modules/cdio/README.md",): [B], ("tools/some_cli.py",): [C], ("skills/s/run.ps1",): [C],
            ("agents/x.md", "docs/a.md", "README.md", "tools/notes.md"): [],
        }
        got = {k: bp.select_suites(list(k)) for k in cases}
        bad = {k: v for k, v in got.items() if v != cases[k]}
        check("V-BPP-SELECTS", not bad, f"all {len(cases)} path sets select as specified" if not bad
              else f"mismatches: {bad}")

        b3 = sha
        sha = commit(repo, "modules/cdio/scorer.py", "z\n")
        rc_bad, calls_bad, out_bad = run(bp, repo, sha, [f"{b3}..{sha}"], codes={B: 1})
        rc_ok, calls_ok, _ = run(bp, repo, sha, [f"{b3}..{sha}"])
        check("V-BPP-SUITE-FAIL-REFUSES", rc_bad == 3 and rc_ok == 0 and calls_bad == [B, C] and B in out_bad,
              f"failing suite -> rc {rc_bad}, passing suites -> rc {rc_ok}")

        rc_to, calls_to, out_to = run(bp, repo, sha, [f"{b3}..{sha}"], codes={C: bp.TIMED_OUT})
        check("V-BPP-TIMEOUT-NOT-REFUSED", rc_to == 0 and calls_to == [B, C] and "NOT VERIFIED" in out_to
              and rc_bad == 3,
              f"a suite past its budget -> rc {rc_to} with NOT VERIFIED; a real failure still -> rc {rc_bad}")

        prev = git(repo, "rev-parse", "HEAD~1")
        rc_nh, calls_nh, out_nh = run(bp, repo, prev, [f"{b2}..{prev}"])
        check("V-BPP-PLANE-SHA-NOT-HEAD", rc_nh == 0 and calls_nh == [] and "NOT VERIFIED" in out_nh
              and calls_ok == [B, C],
              f"pushed sha != HEAD: rc {rc_nh}, ran {calls_nh}; sha == HEAD ran {calls_ok}")

        rng = [f"{b3}..{sha}"]
        (repo / "modules" / "cdio" / "scorer.py").write_text("dirty\n")
        _, calls_m, out_m = run(bp, repo, sha, rng)
        git(repo, "checkout", "--", "modules/cdio/scorer.py")
        (repo / "agents" / "a.md").write_text("dirty\n")
        _, calls_a, out_a = run(bp, repo, sha, rng)
        git(repo, "checkout", "--", "agents/a.md")
        (repo / "scratch.txt").write_text("untracked, outside scope\n")
        (repo / "docs" / "notes.md").write_text("tracked, outside scope\n")
        (repo / "modules" / "cdio" / "notes.txt").write_text("untracked, not a source suffix\n")
        _, calls_c, out_c = run(bp, repo, sha, rng)
        check("V-BPP-PLANE-DIRTY", calls_m == [] and calls_a == [] and "NOT VERIFIED" in out_m + out_a
              and calls_c == [B, C] and "NOT VERIFIED" not in out_c,
              f"modified modules/ file ran {calls_m}, modified agents/ file ran {calls_a}; "
              f"edits outside the scope ran {calls_c}")

        (repo / "modules" / "pkg").mkdir(parents=True)
        (repo / "modules" / "pkg" / "tmp.py").write_text("scratch\n")
        _, calls_u, out_u = run(bp, repo, sha, rng)
        (repo / "modules" / "pkg" / "tmp.py").unlink()
        check("V-BPP-PLANE-UNTRACKED", calls_u == [] and "untracked source" in out_u and calls_c == [B, C],
              f"an untracked modules/pkg/tmp.py ran {calls_u}; untracked non-source files ran {calls_c}")

        rc_g, calls_g, _ = run(bp, repo, sha, ["deadbeef..nosuchref"])
        check("V-BPP-GIT-FAIL-CLOSED", rc_g == 2 and calls_g == [],
              f"unreadable range -> rc {rc_g}, ran {calls_g}")

        git(repo, "checkout", "--", "docs/notes.md")
        for scratch in ("scratch.txt", "modules/cdio/notes.txt"):
            (repo / scratch).unlink()
        b4 = git(repo, "rev-parse", "HEAD")
        git(repo, "mv", "hooks/cdio_visual_advisory.js", "hooks/old_advisory.js")
        git(repo, "commit", "-qm", "move the hook")
        mv = git(repo, "rev-parse", "HEAD")
        _, calls_mv, _ = run(bp, repo, mv, [f"{b4}..{mv}"])
        check("V-BPP-RENAME-SEES-OLD-PATH", calls_mv == [B, C],
              f"moving hooks/cdio_visual_advisory.js away ran {calls_mv}")

        git(repo, "checkout", "-q", "-b", "side", base)
        side = commit(repo, "modules/cdio/m.py")
        git(repo, "checkout", "-q", "main")
        main_before = git(repo, "rev-parse", "HEAD")
        git(repo, "merge", "-q", "--no-ff", "-m", "merge side", "side")
        merge = git(repo, "rev-parse", "HEAD")
        _, calls_mg, _ = run(bp, repo, merge, [merge, f"^{side}", f"^{main_before}"])
        check("V-BPP-MERGE-LISTS-FILES", calls_mg == [B, C],
              f"a range holding only a merge that brings in modules/cdio/m.py ran {calls_mg}")

        bare = make_repo(tmp, "noSuite")
        nb = git(bare, "rev-parse", "HEAD")
        git(bare, "rm", "-q", "tools/test_callable_reach.py")
        git(bare, "commit", "-qm", "drop the callables suite")
        ns = commit(bare, "modules/cdio/x.py")
        rc_ns, calls_ns, out_ns = run(bp, bare, ns, [f"{nb}..{ns}"])
        check("V-BPP-SUITE-ABSENT-NOT-REFUSED", rc_ns == 0 and calls_ns == [B] and "does not exist" in out_ns,
              f"suite missing at the pushed commit -> rc {rc_ns}, ran {calls_ns}")

    hook = (ROOT / "tools" / "git-hooks" / "pre-push").read_text(encoding="utf-8")
    wired = "boundary_prepush.py" in hook and '"$brc" -eq 3' in hook and '"$brc" -ne 0' in hook
    common = Path(subprocess.run([GIT, "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                 capture_output=True, text=True).stdout.strip())
    installed = common / "hooks" / "pre-push"
    same = installed.is_file() and installed.read_bytes() == (ROOT / "tools" / "git-hooks" / "pre-push").read_bytes()
    check("V-BPP-HOOK-WIRED", wired and same,
          f"tracked hook calls boundary_prepush.py and refuses on rc 3 / other non-zero: {wired}; "
          f"installed .git/hooks/pre-push equals the tracked source: {same}")

    print(f"BPP_PASS={_passes}/{_passes + _fails}")
    return 1 if _fails else 0


if __name__ == "__main__":
    sys.exit(main())
