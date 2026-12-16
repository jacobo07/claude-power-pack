"""UWSRE OWNER-2: SubagentStart delivers the family baseline to a delegated agent, from both poles."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "gsd_x_subagent.js"
NODE = shutil.which("node")


def _run(cwd: Path, extra_env=None, payload=None) -> str:
    import os
    env = {**os.environ, "CLAUDE_PY_EXE": sys.executable, **(extra_env or {})}
    body = payload if payload is not None else json.dumps(
        {"hook_event_name": "SubagentStart", "session_id": "parent-sid", "agent_type": "Explore", "cwd": str(cwd)})
    r = subprocess.run([NODE, str(HOOK)], input=body, capture_output=True, text=True, encoding="utf-8",
                       timeout=60, env=env)
    assert r.returncode == 0
    return r.stdout.strip()


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_static_site_subagent_receives_baseline(tmp_path):
    (tmp_path / "index.html").write_text("<!doctype html><title>Restaurante</title><h1>Menu</h1>", encoding="utf-8")
    out = _run(tmp_path)
    doc = json.loads(out)
    hso = doc["hookSpecificOutput"]
    assert hso["hookEventName"] == "SubagentStart"
    assert "Family baseline web_surface/B" in hso["additionalContext"]


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_non_web_repo_subagent_gets_nothing(tmp_path):
    (tmp_path / "solver.py").write_text("def solve(x):\n    return x * 2\n", encoding="utf-8")
    assert _run(tmp_path) == ""


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_kill_switch_and_garbage_are_silent(tmp_path):
    (tmp_path / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
    assert _run(tmp_path, extra_env={"CLAUDE_GSDX": "off"}) == ""
    assert _run(tmp_path, payload="not json") == ""


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_parent_session_counter_does_not_suppress(tmp_path):
    """The parent's session_id is dropped: many subagents of one parent each get the block."""
    (tmp_path / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
    outs = [_run(tmp_path) for _ in range(4)]
    assert all("Family baseline web_surface/B" in o for o in outs)
