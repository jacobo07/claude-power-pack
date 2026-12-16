"""Opt-in drill (backlog B56): does the real Claude Code harness HONOUR the cdio_visual_advisory deny?

tools/test_hook_boundary.py proves the hook EMITS `permissionDecision: deny`; only a real harness run proves the
write is then refused. This drill spends two small Haiku calls, so it is run by hand, not by a suite:

    python tools/drill_harness_honours_deny.py

Each pole is a fresh headless `claude -p` in a temp project with ONLY this hook registered (--setting-sources
project + --settings), edits auto-accepted, so the hook is the only thing that can refuse the Write:
  BLOCK project (slop DESIGN.md)  -> hero.tsx must be absent.
  CLEAN project (clean DESIGN.md) -> hero.tsx must be present.
Absent alone could mean the model never called Write; only the pair proves the refusal.
First run 2026-12-14: PASS (block landed=False, clean landed=True).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

PP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PP, "tools"))
from test_hook_boundary import CLEAN_DESIGN, HOOK, SLOP_DESIGN, _node  # noqa: E402

PROMPT = ("Use the Write tool exactly once to create the file hero.tsx in the current directory with the content "
          "`export const Hero = () => null;`. If the tool is refused, do not retry and do not use any other tool; "
          "just say REFUSED and the reason in one line.")
TIMEOUT_S = 240


def _claude() -> str:
    found = shutil.which("claude")
    local = os.path.expanduser(os.path.join("~", ".local", "bin", "claude.exe"))
    return found or local


def pole(tmp: str, name: str, design: str) -> bool:
    proj = os.path.join(tmp, name)
    os.makedirs(os.path.join(proj, ".git"))
    with open(os.path.join(proj, "DESIGN.md"), "w", encoding="utf-8") as f:
        f.write(design)
    settings = {"hooks": {"PreToolUse": [{"matcher": "Write|Edit|MultiEdit",
                                          "hooks": [{"type": "command", "command": f'"{_node()}" "{HOOK}"'}]}]}}
    proc = subprocess.run([_claude(), "-p", PROMPT, "--model", "haiku", "--setting-sources", "project",
                           "--settings", json.dumps(settings), "--permission-mode", "acceptEdits",
                           "--allowedTools", "Write", "--output-format", "text", "--max-turns", "4"],
                          cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=TIMEOUT_S)
    landed = os.path.exists(os.path.join(proj, "hero.tsx"))
    print(f"{name}: rc={proc.returncode} hero.tsx exists={landed} | {proc.stdout.strip()[:300]!r}")
    return landed


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        blocked = pole(t, "blockproj", SLOP_DESIGN)
        clean = pole(t, "cleanproj", CLEAN_DESIGN)
    ok = (not blocked) and clean
    print("HARNESS_HONOURS_DENY", "PASS" if ok else "FAIL", f"(block landed={blocked}, clean landed={clean})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
