#!/usr/bin/env python3
"""V-MERGER-*: settings_merger finds a hook in both registration forms, so it never appends a duplicate.

  python tools/test_settings_merger.py      # exit 0 = all PASS
Runs on a scratch settings.json; the live one is never opened.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "settings_merger.py"
fails: list[str] = []


def gate(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'} {name} {'' if ok else detail}")
    if not ok:
        fails.append(name)


def run(tmp: Path, hook: dict | None) -> tuple[int, int, str]:
    """Register probe.js over settings that hold `hook`. -> (rc, PreToolUse entries after, output)."""
    settings, script = tmp / "settings.json", tmp / "probe.js"
    script.write_text("process.exit(0)\n", encoding="utf-8")
    entries = [{"matcher": "Bash", "hooks": [hook]}] if hook else []
    settings.write_text(json.dumps({"hooks": {"PreToolUse": entries}}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(TOOL), "register-pretool", "--settings", str(settings), "--node-script",
                        str(script), "--matcher", "Bash", "--timeout", "10"], capture_output=True, text=True,
                       errors="replace")
    after = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    return r.returncode, len(after), r.stdout + r.stderr


with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    script = (tmp / "probe.js").as_posix()
    rc, n, out = run(tmp, None)
    gate("V-MERGER-ADDS-WHEN-ABSENT", rc == 0 and n == 1, f"rc={rc} n={n} {out}")
    rc, n, out = run(tmp, {"type": "command", "command": f'"node" "{script}"'})
    gate("V-MERGER-SHELL-FORM-NOT-DUPLICATED", rc == 0 and n == 1, f"rc={rc} n={n} {out}")
    rc, n, out = run(tmp, {"type": "command", "command": "C:/node.exe", "args": [script]})
    gate("V-MERGER-EXEC-FORM-NOT-DUPLICATED", rc == 0 and n == 1, f"rc={rc} n={n} {out}")
    rc, n, out = run(tmp, {"type": "command", "command": "C:/node.exe", "args": ["C:/other.js"]})
    gate("V-MERGER-OTHER-SCRIPT-STILL-ADDS", rc == 0 and n == 2, f"rc={rc} n={n} {out}")

print("ALL PASS" if not fails else "FAILED: " + ", ".join(fails))
sys.exit(1 if fails else 0)
