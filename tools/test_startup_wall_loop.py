#!/usr/bin/env python
"""V-SWL-* gates for Plan B (Owner 2026-12-10 "rec ambos"): the startup context-wall epoch loop.

Measured: HAPE m-0ef61b4bd0a9 ran 63 epochs (~39M processed). Startup floor ~72k + packet ~16k, and a 40 % percent wall
on a 250k window (~100k) walled every epoch after one step; each epoch committed only a hand-off line to
docs/hape/V1.1-PROGRESS.md, which counted as progress, so no_progress never fired.
Run: python tools/test_startup_wall_loop.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TMP = tempfile.mkdtemp(prefix="swl-")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["TMPDIR"] = TMP

import gsd_mission as gm  # noqa: E402
import mission_autoresume as mar  # noqa: E402

results: list[tuple[str, bool, str]] = []


def check(gate, cond, msg):
    results.append((gate, bool(cond), msg))
    print(f"[{'PASS' if cond else 'FAIL'}] {gate}: {msg}")


def transcript(resident: int) -> str:
    p = Path(TMP) / f"t-{resident}.jsonl"
    row = {"type": "assistant", "message": {"model": "claude-sonnet", "usage": {
        "input_tokens": 10, "cache_creation_input_tokens": 0, "cache_read_input_tokens": resident - 10}}}
    p.write_text(json.dumps(row) + "\n")
    return str(p)


def hook(name: str, sid: str, used_pct: int, resident: int, wall: dict | None, index_only: bool) -> dict | None:
    marker = {"mission_id": "m-swl", "epoch": 1, "wall": wall or {}}
    if index_only:
        (Path(TMP) / f"mission-worker-{sid}.json").write_text(json.dumps(marker))
    else:
        (Path(TMP) / f"gsd-autorun-{sid}.json").write_text(json.dumps(marker))
    Path(tempfile.gettempdir(), f"claude-ctx-{sid}.json").write_text(json.dumps({"session_id": sid, "used_pct": used_pct}))
    ev = {"session_id": sid, "transcript_path": transcript(resident), "tool_name": "Bash"}
    js = (f"const w=require({json.dumps(str(HERE.parent / 'hooks' / name))});"
          f"const r=w.decide({json.dumps(ev)});process.stdout.write(JSON.stringify(r===undefined?null:r));")
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30,
                         env=dict(os.environ, GSD_AUTORUN_MARKER_DIR=TMP, TMPDIR=tempfile.gettempdir()))
    try:
        return json.loads(out.stdout or "null")
    except ValueError:
        return {"error": out.stderr[:300]}


def main() -> int:
    tw = {"advisory": 40.0, "advisory_tokens": 175_000}
    # P1: the HAPE startup shape (41 %, ~100k resident) is silent under a token wall ...
    r = hook("mission_wall.js", "swl-a", 41, 100_000, tw, index_only=True)
    check("V-SWL-PCT-OFF-UNDER-TOKEN-WALL", r is None, f"41% / 100k with a 175k token wall -> {r}")
    # ... the token wall still fires ...
    r = hook("mission_wall.js", "swl-b", 72, 180_000, tw, index_only=True)
    check("V-SWL-TOKEN-WALL-STILL-FIRES", isinstance(r, dict) and r.get("decision") == "block", str(r)[:120])
    # ... and a mission with only the percent wall keeps it (control)
    r = hook("mission_wall.js", "swl-c", 41, 100_000, {"advisory": 40.0}, index_only=True)
    check("V-SWL-PCT-ONLY-KEPT", isinstance(r, dict) and r.get("decision") == "block", str(r)[:120])
    # P1b: the interactive rollover wall leaves a supervisor-indexed mission worker alone
    os.environ["CPP_ROLLOVER_ACTIVE"] = "1"
    r = hook("rollover_wall.js", "swl-d", 60, 150_000, tw, index_only=True)
    check("V-SWL-ROLLOVER-LEAVES-WORKER", r is None, str(r)[:120])

    # P3: progress and hand-off logs are not work; code and plans still are
    cases = {"docs/hape/V1.1-PROGRESS.md": False, "docs/HANDOFF-notes.md": False, ".planning/STATE.md": False,
             "modules/x/lipsync_local.py": True, ".planning/phases/18-x/18-02-SUMMARY.md": True}
    got = {p: gm._counts_as_work(p) for p in cases}
    check("V-SWL-PROGRESS-LOG-NOT-WORK", got == cases, json.dumps(got))

    # P3 in the stall pass: a repo whose only commit since `since` is a progress line -> not progress
    d = tempfile.mkdtemp(prefix="swl-repo-")
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    subprocess.run(["git", "init", "-q", d], check=True, env=env)
    Path(d, "a.py").write_text("x=1\n")
    subprocess.run(["git", "-C", d, "add", "a.py"], check=True, env=env)
    old = dict(env, GIT_AUTHOR_DATE="@1700000000 +0000", GIT_COMMITTER_DATE="@1700000000 +0000")
    subprocess.run(["git", "-C", d, "commit", "-q", "-m", "old work"], check=True, env=old)
    Path(d, "docs").mkdir()
    Path(d, "docs", "V1.1-PROGRESS.md").write_text("- epoch 7 handoff\n")
    subprocess.run(["git", "-C", d, "add", "docs"], check=True, env=env)
    subprocess.run(["git", "-C", d, "commit", "-q", "-m", "handoff"], check=True, env=env)
    since = 1_800_000_000 - 10**8   # between the two commits' dates is not needed: old is 1.7e9, handoff is now
    p_only = mar._committed_since(d, 1_750_000_000)
    Path(d, "b.py").write_text("y=2\n")
    subprocess.run(["git", "-C", d, "add", "b.py"], check=True, env=env)
    subprocess.run(["git", "-C", d, "commit", "-q", "-m", "work"], check=True, env=env)
    with_work = mar._committed_since(d, 1_750_000_000)
    check("V-SWL-HANDOFF-COMMIT-NOT-PROGRESS", p_only is False and with_work is True,
          f"progress-only={p_only} with-code={with_work} (since={since})")

    bad = [g for g, ok, _ in results if not ok]
    print(f"\nSWL_PASS={len(results) - len(bad)}/{len(results)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
