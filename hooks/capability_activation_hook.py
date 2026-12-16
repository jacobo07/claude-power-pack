#!/usr/bin/env python3
"""UserPromptSubmit hook: autonomous capability activation (activation.decide over the contracts).

Prints an additionalContext note ONLY when a capability is newly activated in this session;
otherwise prints nothing. Fail-open: any error exits 0 with no output, never blocks a prompt.

Changed surface = files that became dirty in the session's git work tree AFTER its first prompt
(the first call records a baseline), so files other panes left dirty do not trigger anything.
State: ~/.claude/state/activation/<session_id>.json; files older than 7 days are removed.
Decisions (no prompt text) go to ~/.claude/state/activation/decisions.jsonl.
Kill switch: env CPP_ACTIVATION=off, or the file ~/.claude/state/activation/off.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

STATE_DIR = Path.home() / ".claude" / "state" / "activation"
MAX_AGE_S = 7 * 86400
MAX_PATHS = 500
PP_ROOT = Path(__file__).resolve().parents[1]


def _dirty(cwd: str) -> list:
    try:
        r = subprocess.run(["git", "-C", cwd, "status", "--porcelain", "--untracked-files=normal"],
                           capture_output=True, text=True, timeout=3)
        if r.returncode != 0:
            return []
        out = []
        for line in r.stdout.splitlines()[: MAX_PATHS * 4]:
            p = line[3:].split(" -> ")[-1].strip().strip('"')
            if p:
                out.append(p)
        return out
    except Exception:  # noqa: BLE001
        return []


def _sweep_old() -> None:
    now = time.time()
    for f in STATE_DIR.glob("*.json"):
        try:
            if now - f.stat().st_mtime > MAX_AGE_S:
                f.unlink()
        except OSError:
            pass


def main() -> int:
    if os.environ.get("CPP_ACTIVATION", "").lower() == "off" or (STATE_DIR / "off").exists():
        return 0
    try:
        ev = json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        return 0
    prompt = str(ev.get("prompt") or "")
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(ev.get("session_id") or "nosession"))[:80]
    cwd = str(ev.get("cwd") or os.getcwd())

    sys.path.insert(0, str(PP_ROOT))
    from modules.capability_runtime import activation as A

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    sp = STATE_DIR / f"{sid}.json"
    raw = {}
    if sp.exists():
        try:
            raw = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            raw = {}
    first = "baseline" not in raw
    dirty = _dirty(cwd)
    baseline = set(dirty) if first else set(raw.get("baseline") or [])
    changed = sorted(set(dirty) - baseline)[:MAX_PATHS]

    st = A.ActivationState.from_dict(raw.get("state"))
    d, ns = A.decide(prompt, changed, st)
    sp.write_text(json.dumps({"baseline": sorted(baseline), "state": ns.to_dict()}), encoding="utf-8")
    if first:
        _sweep_old()

    with (STATE_DIR / "decisions.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "session": sid,
                             "action": d.action, "new": d.new, "intents": d.intents,
                             "surfaces": d.surfaces, "reason": d.reason}) + "\n")

    # Announce only capabilities this hook owns (an entry in surfaces.json). Other estate
    # contracts have their own routers; announcing them here put a "cost_routing" note on any
    # prompt saying test/commit/search (measured 2026-12-13, 6 of 10 live activations).
    owned = set((A.load_surfaces().get("capabilities") or {}))
    new = [c for c in d.new if c in owned]
    if d.action != "activate" or not new:
        return 0
    d.new = new
    hints = A.hints_for(d.new, A.load_surfaces())
    why = []
    if d.intents:
        why.append("intent " + ", ".join(d.intents))
    if d.surfaces:
        why.append("changed files reach " + ", ".join(d.surfaces))
    lines = [f"CAPABILITY ACTIVATION (automatic; {'; '.join(why) or 'prompt match'}). Applicable now:"]
    for c in d.new:
        lines.append(f"- {c}: {hints.get(c, 'see its contract in vault/capability_runtime/contracts')}")
    lines.append("Use them where they add value to this task; skip one only with a stated reason. "
                 "Activation grants no authority to publish, deploy or install.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                             "additionalContext": "\n".join(lines)}}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001 -- a prompt hook never blocks or crashes a prompt
        raise SystemExit(0)
