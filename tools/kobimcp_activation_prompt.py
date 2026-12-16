#!/usr/bin/env python3
"""UserPromptSubmit: surface KobiMCP capabilities a prompt or the changed files call for (ACT-ROUTE-03).

Wires modules/capability_runtime/activation.decide (KobiMCP act-1.0 Phase 5) into the prompt chain.
Evidence: the Owner's own prompt text (machine hand-backs filtered by owner_text) plus the files changed
in the cwd's git tree. The Applicability Engine stays the only decision maker; this hook only reports
NEWLY activated kobimcp_* contracts, once per session (activation.py dedupes through the state file).
Silent otherwise. Fail-open: any error prints nothing and is logged. Kill switch: CPP_KOBIMCP_ACTIVATION=off.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[1]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

STATE_DIR = Path(os.environ.get("CPP_KOBIMCP_ACTIVATION_STATE")
                 or Path.home() / ".claude" / "state" / "capability_activation")
PREFIX = "kobimcp_"
GIT_TIMEOUT_S = 2.0
MAX_CHANGED = 200

# What each capability means in practice for the agent reading the block.
HOW = {
    "kobimcp_seo_audit": "run `mcp__kobimcp__seo_audit` on the served pages and cite real packs "
                         "(knowledge_search + knowledge_cite), per rules/seo-geo-corpus-methodology.md",
    "kobimcp_blog_gates": "run `mcp__kobimcp__humanize_check` (and `voice_check` once a voice profile exists) "
                          "on the copy before it goes anywhere",
    "kobimcp_flow_retrieval": "search every real pack incl. FLOW (`mcp__kobimcp__knowledge_search`), "
                              "read the items that drive a decision (`knowledge_get`) and cite them",
}


def _git_exe() -> str:
    """git on PATH, else the Git for Windows default (bare `git` is not on every hook child's PATH here)."""
    import shutil
    found = shutil.which("git")
    if found:
        return found
    win = Path(r"C:\Program Files\Git\cmd\git.exe")
    return str(win) if win.exists() else "git"


def changed_paths(cwd: str) -> list:
    """Paths changed against HEAD plus untracked ones; [] outside a git tree or on any failure."""
    try:
        # untracked-files=all: "normal" collapses a new directory to "src/" and no file surface matches it.
        out = subprocess.run([_git_exe(), "-C", cwd, "status", "--porcelain", "--untracked-files=all"],
                             capture_output=True, text=True, timeout=GIT_TIMEOUT_S)
        if out.returncode != 0:
            return []
        paths = []
        for line in out.stdout.splitlines():
            p = line[3:].strip()
            if " -> " in p:
                p = p.split(" -> ", 1)[1]
            if p:
                paths.append(p.strip('"'))
        return paths[:MAX_CHANGED]
    except Exception:  # noqa: BLE001 -- no git, timeout: no surface evidence
        return []


def _state_path(sid: str) -> Path:
    safe = "".join(c for c in sid if c.isalnum() or c in "-_")[:80] or "nosession"
    return STATE_DIR / f"{safe}.json"


def _row(rec: dict) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        rec["ts"] = round(time.time(), 3)
        with open(STATE_DIR / "rows.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=True) + "\n")
    except Exception:  # noqa: BLE001
        pass


def block(new: list, contracts: dict, intents: list, surfaces: list) -> str:
    why = []
    if intents:
        why.append("prompt intent " + "+".join(intents))
    if surfaces:
        why.append("changed files on " + ", ".join(surfaces))
    lines = ["KobiMCP activation (Power Pack, automatic; %s):" % ("; ".join(why) or "prompt text")]
    for cid in new:
        c = contracts.get(cid)
        q = getattr(c, "sovereign_question", "") if c else ""
        lines.append("- %s: %s. %s." % (cid, q or "applies", HOW.get(cid, "use the matching kobimcp tool")))
    lines.append("- KobiMCP unreachable = say so and continue with the local bases; never claim it ran when it did not.")
    return "\n".join(lines)


def run(payload: dict) -> dict | None:
    from modules.gsd_x.prompt_origin import owner_text
    from modules.capability_runtime import activation as act
    from modules.capability_runtime.contract import load_contracts

    prompt = owner_text(str(payload.get("prompt") or payload.get("user_prompt") or ""))
    if not prompt:
        return None
    sid = str(payload.get("session_id") or payload.get("sessionId") or "")
    cwd = str(payload.get("cwd") or os.getcwd())
    sp = _state_path(sid)
    st = act.ActivationState()
    if sp.exists():
        try:
            st = act.ActivationState.from_dict(json.loads(sp.read_text(encoding="utf-8")))
        except Exception:  # noqa: BLE001
            st = act.ActivationState()
    cs = load_contracts()
    d, ns = act.decide(prompt, changed_paths(cwd), st, contracts=cs)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    sp.write_text(json.dumps(ns.to_dict()), encoding="utf-8")
    new = [c for c in d.new if c.startswith(PREFIX)]
    _row({"sid": sid, "action": d.action, "reason": d.reason, "new": new, "intents": d.intents,
          "surfaces": d.surfaces})
    if d.action != "activate" or not new:
        return None
    by_id = {c.id: c for c in cs}
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                   "additionalContext": block(new, by_id, d.intents, d.surfaces)}}


def main() -> int:
    if os.environ.get("CPP_KOBIMCP_ACTIVATION", "").strip().lower() in ("off", "0", "false"):
        return 0
    try:
        raw = sys.stdin.read().lstrip("﻿")
        payload = json.loads(raw) if raw.strip() else {}
        out = run(payload if isinstance(payload, dict) else {})
        if out:
            sys.stdout.write(json.dumps(out, ensure_ascii=True))
    except Exception as exc:  # noqa: BLE001 -- fail-open, never silently
        _row({"error": "%s: %s" % (type(exc).__name__, exc)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
