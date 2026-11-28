#!/usr/bin/env python3
"""compound_unattended.py — run /cpp-compound with no human present.

Owner, 2026-09-01: "/cpp-compound debe correr desatendido."

The synthesis step is a judgment operation, not a scriptable one: turning a set
of recurring signals into a durable rule is exactly what a model does and a
regex does not. So "unattended" here means a scheduled HEADLESS AGENT run
(`claude -p`), not a Python reimplementation of the 8-step pipeline. Anything
else would be a different, worse product wearing the same name.

Three properties make that safe enough to leave alone on a timer:

  1. BOUNDED DISCOVERY. Candidates come from graphify's existing active_repos()
     — the estate's own definition of "active", discovered from the live
     session registry — filtered to those with pending learnings. A hand-kept
     list of projects would measure memory, not reality
     (PR-COVERAGE-BY-CONSTRUCTION-001), and the 191-entry state file cannot be
     reversed into paths (its keys are lossy path encodings).
  2. BOUNDED BLAST RADIUS. --max-projects per run, a per-project timeout, and
     `--permission-mode acceptEdits` rather than bypassPermissions. Every run
     writes a receipt naming what was touched, so an unattended write is
     auditable and revertible rather than anonymous.
  3. NO OVERLAP. A mkdir-mutex, the same primitive the pipeline already uses
     for its cursor. Two timers, or a timer racing an interactive
     /cpp-compound, must not both advance the cursor.

Fail-open: a failure here is a missed compound pass, never a broken session.
Exit 0 on "nothing to do" so a scheduled task does not flag healthy silence.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

_HOME = Path(os.path.expanduser("~"))
_PP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_PP_ROOT / "modules" / "graphify"))

_STATE_DIR = _HOME / ".claude" / "state"
_LOCK = _STATE_DIR / "compound-unattended.lock"
_RECEIPT = _STATE_DIR / "compound-unattended.log"
_CURSOR_STATE = _STATE_DIR / "compound-learnings.json"

# The CLI's own rejection line, anchored to the slash so it cannot match prose
# that merely mentions the phrase. Consulted ONLY when no state moved.
_UNRESOLVED_COMMAND = re.compile(r"unknown command:\s*/", re.IGNORECASE)
_CLAUDE = _HOME / ".local" / "bin" / "claude.exe"

# A stale lock must not wedge the timer forever. The pipeline is minutes, not
# hours; anything past this is a dead process, not a slow one.
_LOCK_STALE_S = 45 * 60
_DEFAULT_TIMEOUT_S = 900
_DEFAULT_MAX_PROJECTS = 3

# Bounded tool set: the pipeline reads learnings and writes artifacts; its one
# shell call is step 7's `steps78.py` invocation, which commits the cursor and
# deletes the marker. That runs through PowerShell, because the Bash bridge
# guard blocks `python` on this host. Narrower than the command's own
# allowed-tools on purpose: an unattended run gets less latitude than a watched one.
_ALLOWED_TOOLS = "Read,Write,Edit,Glob,Grep,PowerShell"


def _log(payload: dict) -> None:
    try:
        _STATE_DIR.mkdir(parents=True, exist_ok=True)
        payload["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(_RECEIPT, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


def acquire_lock() -> bool:
    """mkdir-mutex. Returns False when another run holds it."""
    try:
        _STATE_DIR.mkdir(parents=True, exist_ok=True)
        try:
            _LOCK.mkdir()
            return True
        except FileExistsError:
            age = time.time() - _LOCK.stat().st_mtime
            if age < _LOCK_STALE_S:
                return False
            # Stale: the holder died. Reclaim rather than wedge forever.
            _log({"event": "stale_lock_reclaimed", "age_s": round(age)})
            return True
    except OSError:
        return True  # unmeasurable lock must not block the pass


def release_lock() -> None:
    try:
        _LOCK.rmdir()
    except OSError:
        pass


def _canonical_repo(raw) -> Path:
    """Windows drive-letter case, normalized UP.

    Claude Code derives a project key by slugifying the cwd, and that slug is
    CASE-SENSITIVE. `indexer.active_repos()` yields `c:\\Users\\...` while every
    hook and sentinel writes under `C--Users-...`. Passing the lowercase form as
    the child's cwd therefore advances a SECOND cursor entry that no marker
    producer ever reads -- so the marker is never cleared, the pending count
    never drops, and both sides report success forever.

    Measured 2026-09-10: `~/.claude/state/compound-learnings.json` held BOTH
    `C--...Core-Files` (directive_count 60, stuck at 2026-09-04) and
    `c--...Core-Files` (directive_count 1, written that afternoon). The write was
    never blocked; it landed in the wrong key.
    """
    path = Path(raw)
    try:
        path = path.resolve()
    except OSError:
        pass
    text = str(path)
    if len(text) > 1 and text[1] == ":":
        text = text[0].upper() + text[1:]
    return Path(text)


def project_key(repo: Path) -> str:
    """The slug Claude Code uses for this cwd in compound-learnings.json.

    EVERY non-alphanumeric character becomes a dash -- not just the separators.
    Derived from the live cursor file rather than assumed: `.claude` appears as
    `-claude` (so a dot collapses) and `Cursor Projects` as `Cursor-Projects`
    (so does a space), while the hyphen inside `smoke-test` survives unchanged.
    A hand-written `: \\ /` rule reproduces most keys and silently mints a new
    one for any path containing a dot or a space -- which is the same
    cursor-splitting bug as the drive-letter case, on a second axis.
    """
    return re.sub(r"[^A-Za-z0-9]", "-", str(repo))


def _cursor_for(key: str) -> str:
    """This project's `last_run_iso`, or "" when absent/unreadable."""
    try:
        with open(_CURSOR_STATE, encoding="utf-8") as fh:
            data = json.load(fh)
        return str(data.get("projects", {}).get(key, {}).get("last_run_iso", ""))
    except (OSError, ValueError, AttributeError):
        return ""


def pending_learnings(repo: Path) -> dict:
    """What this repo has waiting. A marker OR unconsumed learning files —
    the marker is the sentinel's signal, the files are the ground truth, and
    either alone is enough to justify a pass."""
    marker = repo / "LEARNINGS_PENDING.md"
    cache = repo / ".claude" / "cache" / "learnings"
    files = []
    try:
        if cache.is_dir():
            files = sorted(p.name for p in cache.glob("*.md"))
    except OSError:
        files = []
    return {"marker": marker.is_file(), "files": len(files)}


def candidates(max_projects: int) -> tuple:
    """(to_run, filling) — active repos ready to compound, and those still
    accumulating.

    Selection is the MARKER, not the files. `LEARNINGS_PENDING.md` is the
    sentinel's "threshold crossed" signal; the files under
    .claude/cache/learnings/ are raw input that has not yet earned a pass.
    Selecting on files would spawn an agent session per repo that would
    immediately STOP under the --unattended policy ("no marker -> stop") --
    the driver and the policy it invokes must agree on what "ready" means, or
    every run is three wasted sessions. Caught by the first dry-run: all three
    candidates had marker=false.

    `filling` is returned so the receipt shows the pipeline loading rather
    than reporting bare idleness. A producer that fires into an empty sink
    looked healthy here for 80 days once already.
    """
    try:
        import indexer  # graphify's discovery — reused, not reinvented
        repos = indexer.active_repos()
    except Exception as exc:  # noqa: BLE001 — discovery failure != crash
        _log({"event": "discovery_failed", "error": str(exc)})
        return [], []

    ready, filling = [], []
    for raw in repos:
        repo = _canonical_repo(raw)
        try:
            if not repo.is_dir():
                continue
        except OSError:
            continue
        state = pending_learnings(repo)
        if state["marker"]:
            ready.append({"repo": str(repo), **state})
        elif state["files"]:
            filling.append({"repo": str(repo), **state})
    ready.sort(key=lambda r: -r["files"])
    filling.sort(key=lambda r: -r["files"])
    return ready[:max_projects], filling


def run_one(repo: str, timeout_s: int, dry_run: bool) -> dict:
    prompt = ("/cpp-compound --unattended\n\nYou are running with NO HUMAN "
              "PRESENT. Do not ask questions; follow the --unattended policy "
              "in the command definition and stop if it does not cover a case.")
    cmd = [str(_CLAUDE), "-p", prompt,
           "--permission-mode", "acceptEdits",
           "--allowed-tools", _ALLOWED_TOOLS]
    if dry_run:
        return {"repo": repo, "dry_run": True, "verdict": "DRY_RUN",
                "cmd": " ".join(cmd[:5]) + " ..."}
    import model_spend_gate
    refused = model_spend_gate.refusal("compound_unattended")   # BAMR obligation 5: unattended spend asks first
    if refused:
        return {"repo": repo, "verdict": "REFUSED_ACCOUNT", "why": refused}

    # Measure BEFORE, so "did this pass do anything" is answerable afterwards.
    # rc == 0 cannot answer it: `claude -p` exits 0 after successfully ANSWERING,
    # including when the answer is "Unknown command". That is not a hypothetical
    # -- it is how 60 consecutive auto-invocations reported success while the
    # cursor sat still (2026-09-10). A chat CLI's exit code reports that it
    # replied, never that your command ran.
    repo_path = _canonical_repo(repo)
    key = project_key(repo_path)
    before_cursor = _cursor_for(key)
    before = pending_learnings(repo_path)

    t0 = time.time()
    try:
        res = subprocess.run(cmd, cwd=str(repo_path), capture_output=True,
                             text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return {"repo": repo, "rc": "timeout", "verdict": "TIMEOUT",
                "elapsed_s": round(time.time() - t0, 1)}
    except (OSError, ValueError) as exc:
        return {"repo": repo, "rc": "error", "verdict": "ERROR",
                "error": str(exc)}

    stdout = res.stdout or ""
    after_cursor = _cursor_for(key)
    after = pending_learnings(repo_path)

    # PRECEDENCE: observed state outranks anything scraped from prose.
    #
    # A moved cursor or a cleared marker is positive proof the command ran; a
    # phrase in stdout is only a guess about it. The first cut of this ladder put
    # the guess on top and promptly mislabelled a run that DID advance as
    # NOT_RUN -- because the agent's own report discussed the Unknown-command bug
    # by name. Any detector that greps free prose for an error string will match
    # every honest description of that error. When a verdict contradicts the
    # evidence printed beside it, the parser is wrong, not the world.
    advanced = (before["marker"] and not after["marker"]) or after_cursor != before_cursor
    if advanced:
        verdict = "ADVANCED"
    elif res.returncode != 0:
        verdict = "FAILED"
    elif _UNRESOLVED_COMMAND.search(stdout):
        # Only reachable when NOTHING moved, so the phrase is the CLI's own
        # error line rather than an agent narrating history.
        verdict = "NOT_RUN"
    else:
        verdict = "RAN_NO_ADVANCE"

    return {"repo": repo, "rc": res.returncode, "verdict": verdict,
            "elapsed_s": round(time.time() - t0, 1),
            "project_key": key,
            "cursor": {"before": before_cursor, "after": after_cursor},
            "pending_before": before, "pending_after": after,
            "stdout_tail": stdout[-600:],
            "stderr_tail": (res.stderr or "")[-300:]}


def main() -> int:
    ap = argparse.ArgumentParser(description="Unattended /cpp-compound driver")
    ap.add_argument("--max-projects", type=int, default=_DEFAULT_MAX_PROJECTS)
    ap.add_argument("--timeout", type=int, default=_DEFAULT_TIMEOUT_S,
                    help="per-project wall-clock budget in seconds")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would run; invoke nothing")
    args = ap.parse_args()

    if not _CLAUDE.is_file():
        _log({"event": "claude_missing", "path": str(_CLAUDE)})
        print(json.dumps({"ok": False, "error": f"claude not at {_CLAUDE}"}))
        return 0  # a missing binary is not a scheduled-task failure to alarm on

    todo, filling = candidates(args.max_projects)
    if not todo:
        _log({"event": "idle", "candidates": 0, "filling": len(filling),
              "filling_repos": [f["repo"] for f in filling[:5]]})
        print(json.dumps({"ok": True, "candidates": 0, "ran": 0,
                          "filling": filling}, indent=2))
        return 0

    if not args.dry_run and not acquire_lock():
        _log({"event": "locked", "skipped": len(todo)})
        print(json.dumps({"ok": True, "locked": True, "ran": 0}))
        return 0

    results = []
    try:
        for item in todo:
            r = run_one(item["repo"], args.timeout, args.dry_run)
            results.append(r)
            _log({"event": "ran", **r})
    finally:
        if not args.dry_run:
            release_lock()

    # `ok` is now a claim about the CURSOR, not about process exit codes. A pass
    # that resolved nothing, or ran and moved nothing, is a failed pass and says
    # so -- otherwise a wedged pipeline reports health indefinitely, which is
    # exactly what happened here for 60 firings.
    good = {"ADVANCED", "DRY_RUN"}
    verdicts = [r.get("verdict", "UNKNOWN") for r in results]
    print(json.dumps({"ok": all(v in good for v in verdicts),
                      "candidates": len(todo), "ran": len(results),
                      "verdicts": verdicts, "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
