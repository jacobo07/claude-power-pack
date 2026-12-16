#!/usr/bin/env python
"""Stop-hook: context-watchdog (BL-0015 + BL-0033 dual-threshold).

Two-tier context-pressure response on Stop event:

  Tier 1 — SNAPSHOT (used_pct >= 60):
    Append session snapshot to vault/sleepy/context_snapshots.jsonl
    AND a human-readable section to vault/progress.md.
    Silent (no advisory). Per-session debounced via tmp flag.

  Tier 2 — ADVISORY (used_pct >= 70):
    Above PLUS inject hookSpecificOutput.additionalContext telling the
    model to ASK the user to type `/compact focus on <current task>`.
    Per BL-0003 hooks CANNOT auto-fire slash commands; this advises
    the model, which advises the user, who types the command.
    Per-session debounced via separate tmp flag.

Reads metrics from /tmp/claude-ctx-<session_id>.json written by
gsd-statusline.js. Writes via lib/atomic_write.py (BL-0014/0018).

Complements gsd-context-monitor.js (PostToolUse, fires mid-turn at
35% remaining for pre-compact vault dump). This hook fires turn-end
and survives mid-turn crash.

Hook contract (Stop event):
  stdin JSON: {"session_id":"...","transcript_path":"...","cwd":"...",
                "stop_hook_active":bool}
  stdout: {} OR {"hookSpecificOutput":{...}} when advisory tier hit
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path

# Thresholds (BL-0033). Owner decision 2026-09-29: an interactive pane rolls over
# (/kclear -> gate -> /clear -> /kresume, spec interactive-context-rollover.md) at
# roughly 40-50 %, not 70 %. The wall is the advisory threshold; missions keep their
# own 35/40/30 through the marker, which outranks these defaults.
THRESHOLD_SNAPSHOT_PCT = 40
THRESHOLD_ADVISORY_PCT = 45
# Rearm floor (spec vault/specs/gsd-autonomous-autocompact.md, gap B). Tier 2
# is debounced once per session; a long unattended run needs it to fire at
# EVERY crossing, not the first. A reading this far below the advisory
# threshold is only reachable through a compaction or a fresh context, so it
# is the signal that the debounce may be cleared. Kept well under
# THRESHOLD_SNAPSHOT_PCT so the rearm band and the snapshot band cannot touch.
# 30, not 45, since the 2026-09-29 wall move: it must stay under the 40 % snapshot and
# at or above REARM_FLOOR_PCT below; a fresh session starts at ~16-20 %, so it is reachable.
THRESHOLD_REARM_PCT = 30
# The lowest rearm that is actually REACHABLE after a compaction, and therefore
# the lowest one that leaves the resume branch alive. The rearm band is where
# the post-compaction resume lives; set it under the floor and the session can
# cross exactly once and then neither compact again (tier 2 stays debounced)
# nor resume (the branch is never entered).
#
# Measured over the 180 real-session readings in ~/.claude/logs/context-watchdog.log:
#     min 15.0 | p05 19.0 | p10 22.0 | median 35.0
#     readings strictly below 15 -> 0        readings strictly below 30 -> 59
# and de7f3c91's own post-compaction reading was 20.0.
#
# SEALED 2026-09-19 from the incident this number would have prevented: that
# session was given rearm 15 and was bricked by it, while 37cfb187 on rearm 30
# resumed and confirmed. The docstring below already said "a rearm below ~28
# would never be reached after a compaction" -- in a comment, which is not a
# constraint, which is why 15 was accepted. It is a constraint now.
REARM_FLOOR_PCT = 28


THRESHOLDS_FILE = "ctxwd-thresholds-{session_id}.json"


def valid_thresholds(snap, adv, rearm):
    """The ONE rule. (snap, adv, rearm) as floats, or None.

    rearm < snapshot <= advisory, all within REARM_FLOOR_PCT..95. Anything else
    is refused, so a typo can never switch the watchdog off -- it falls back to
    the next source and ultimately to the constants.

    The lower bound is the reachability floor rather than a nominal 5: a rearm
    below it is not a typo, it is a configuration that passes every ordering
    check and still guarantees the run can never resume.
    """
    try:
        snap, adv, rearm = float(snap), float(adv), float(rearm)
    except (TypeError, ValueError):
        return None
    return (snap, adv, rearm) if REARM_FLOOR_PCT <= rearm < snap <= adv <= 95 else None


def _thresholds_from_file(session_id: str):
    """Thresholds THIS session asked for while already running, or None.

    Why a file at all: CTXWD_TEST_THRESHOLDS is read from the env of the
    Claude Code process, which is fixed at launch. /cpp-gsd-long is invoked
    from INSIDE a session that is already running ("Open the session IN the
    project you want to run"), so the env knob was unreachable from the only
    place the command is ever used -- the narrow-wall smoke test could be
    described but not performed. Written by
    `tools/gsd_long_run.py thresholds --set`, keyed by session id, and
    validated on read as well as on write: an unreadable or malformed file is
    not a licence, it is simply not an answer.
    """
    try:
        # Same directory the writer uses, including its GSD_LONG_RUN_STATE_DIR
        # relocation -- reader and writer must never disagree about where the
        # answer lives, and a gate that cannot redirect both writes into the
        # Owner's real state directory to test itself.
        base = os.environ.get("GSD_LONG_RUN_STATE_DIR") or (Path.home() / ".claude" / "state")
        p = Path(base) / THRESHOLDS_FILE.format(session_id=session_id)
        data = json.loads(p.read_text(encoding="utf-8"))
        return valid_thresholds(data.get("snapshot"), data.get("advisory"), data.get("rearm"))
    except Exception:
        return None


def _thresholds_from_marker(session_id: str):
    """The wall recorded in the RUN'S OWN record, or None.

    The sidecar has no owner: measured 2026-09-19, this estate's thresholds file
    was removed by something iterating the armed markers, the watchdog fell back
    to the production constants, and a 45 % reading passed a 40 % wall for eleven
    hours while `status`, `report` and every gate stayed green. The marker is
    written when a run is armed and deleted when it ends, so its lifetime IS the
    run's -- which makes it the right place for the parameter the run exists to
    prove. Validated on read like every other source: a hand-edited marker is not
    a licence.
    """
    try:
        # Ask the module that OWNS markers where this one lives. Resolving the
        # path here instead would disagree with the writer the moment the two
        # state directories differ, which is precisely the failure mode the
        # sibling `_thresholds_from_file` docstring warns about.
        mk = _load_tool("gsd_autorun_marker")
        data = mk.read_marker(session_id) if mk is not None else None
        wall = (data or {}).get("wall") or {}
        return valid_thresholds(wall.get("snapshot"), wall.get("advisory"), wall.get("rearm"))
    except Exception:
        return None


def _thresholds(session_id: str = "") -> tuple:
    """(snapshot, advisory, rearm) for THIS session.

    Three sources, most specific first:
      1. the per-session file, which a running session can write to itself;
      2. `CTXWD_TEST_THRESHOLDS="31,36,30"` in the launching process's env, so
         a /cpp-gsd-long smoke test crosses the wall at ~360k tokens instead
         of ~700k;
      3. the production constants.
    The file wins over the env because it is the only one that can change
    during a run, which is the whole reason it exists. Measured baseline on
    this host: a fresh session already reads 15-23% used, so a rearm below
    ~28 would never be reached after a compaction.
    """
    from_file = _thresholds_from_file(session_id) if session_id else None
    if from_file is not None:
        return from_file
    # The sidecar is gone but the run still declares a wall: use it, and SAY SO.
    # A wall that silently reverts to the production constants is the defect
    # (2026-09-19, eleven hours); a wall that heals itself without a trace would
    # be the same defect wearing a better outcome.
    from_marker = _thresholds_from_marker(session_id) if session_id else None
    if from_marker is not None:
        _ledger_once(session_id, "wall_restored_from_marker",
                     snapshot=from_marker[0], advisory=from_marker[1], rearm=from_marker[2])
        return from_marker
    raw = os.environ.get("CTXWD_TEST_THRESHOLDS", "")
    if raw:
        try:
            snap, adv, rearm = raw.split(",")
        except ValueError:
            snap = adv = rearm = None
        checked = valid_thresholds(snap, adv, rearm)
        if checked is not None:
            return checked
    return THRESHOLD_SNAPSHOT_PCT, THRESHOLD_ADVISORY_PCT, THRESHOLD_REARM_PCT

# Post-compaction resume (gap C; Owner-authorised 2026-09-15 via settings
# autoMode.allow). Two flags because the dispatch is two-phase, and the reason
# is a race measured in the existing daemon's own source: it polls every 500 ms
# and presses Enter the moment it sees a trigger flag with Cursor in front.
# Dropping that flag in the same Stop that ASKS the model for the resume line
# would fire Enter while the model is still generating -- into an empty input
# box, consuming the flag for nothing.
#   Stop A: arm, and ask the model to end its turn with the command.
#   Stop B: the turn has ended, so the line is sitting there -- drop the flag
#           and let the daemon press Enter on what the model itself wrote.
# Both are cleared at tier 2, so each compaction cycle gets exactly one resume.
RESUME_ARMED_FLAG = "claude-ctxwd-resumearm-{session_id}.flag"
RESUME_DONE_FLAG = "claude-ctxwd-resumedone-{session_id}.flag"
# Set once the transcript shows the resume command was actually submitted
# (spec gsd-long-run-v2.md, gap 1). Cleared with the other two at tier 2.
RESUME_CONFIRMED_FLAG = "claude-ctxwd-resumeok-{session_id}.flag"

ROOT = Path.home() / ".claude" / "skills" / "claude-power-pack"
# Test-only redirect. Unset in every real session, so live behaviour is unchanged; set by the
# suites that drive this hook, which otherwise appended their fake sessions to the LIVE
# checkout's snapshot ledger (measured by tools/test_state_isolation.py, 2026-09-28).
LEDGER_PATH = Path(os.environ.get("CTXWD_SNAPSHOT_LEDGER") or (ROOT / "vault" / "sleepy" / "context_snapshots.jsonl"))
ATOMIC_WRITE_DIR = ROOT / "lib"
# PROGRESS_PATH is now derived per-project from cwd (BL-0043 globalization).
# Fallback to power-pack vault when cwd is missing or unwriteable.
FALLBACK_PROGRESS_PATH = ROOT / "vault" / "progress.md"


def _resolve_progress_path(cwd: str) -> Path:
    """Return the per-project progress.md path. Per BL-0043:
      1. <cwd>/vault/progress.md     (project has a vault/)
      2. <cwd>/.claude/progress.md   (project has or can have a .claude/)
      3. FALLBACK_PROGRESS_PATH      (power-pack root — last resort)
    """
    if not cwd:
        return FALLBACK_PROGRESS_PATH
    try:
        cwd_path = Path(cwd)
        if not cwd_path.is_dir():
            return FALLBACK_PROGRESS_PATH
        vault_dir = cwd_path / "vault"
        if vault_dir.is_dir():
            return vault_dir / "progress.md"
        dotclaude = cwd_path / ".claude"
        try:
            dotclaude.mkdir(parents=True, exist_ok=True)
            return dotclaude / "progress.md"
        except Exception:
            return FALLBACK_PROGRESS_PATH
    except Exception:
        return FALLBACK_PROGRESS_PATH

SNAPSHOT_FLAG = "claude-ctxwd-snap-{session_id}.flag"
ADVISORY_FLAG = "claude-ctxwd-adv-{session_id}.flag"
# Active rollover (P3, spec vault/specs/interactive-context-rollover.md). ASK is set when
# the wall has requested `/kclear`; CLEAR when `/clear` has been dispatched for the capsule
# that /kclear sealed. WAIT counts the Stops spent waiting for a capsule that never arrived,
# so a model that does not emit the line falls back to /compact instead of coasting past the
# wall with no relief at all -- rollover must never leave a session worse off than today.
ROLLOVER_ASK_FLAG = "claude-ctxwd-rollask-{session_id}.flag"
ROLLOVER_CLEAR_FLAG = "claude-ctxwd-rollclear-{session_id}.flag"
ROLLOVER_WAIT_FLAG = "claude-ctxwd-rollwait-{session_id}.flag"
# Set ONLY when `/clear` was actually dispatched (not on the compact fallback, which also sets
# CLEAR and needs the tier-2 path). While it stands, later Stops of the cycle stay quiet: measured
# 2026-10-06 (eab8a573) the tier-2 block on the Stop after the dispatch re-opened the turn, the
# inbox daemon saw the last line change and WITHDREW the /clear, and nothing re-dispatched it.
ROLLOVER_INFLIGHT_FLAG = "claude-ctxwd-rollinflight-{session_id}.flag"
ROLLOVER_MAX_WAIT = 3
# Self-sealed crossing (_self_sealed_step): the capsule mtime already acted on. Never cleared by
# the rearm, so one seal is acted on at most once.
ROLLOVER_SELF_SEAL_FLAG = "claude-ctxwd-rollself-{session_id}.flag"
# Economic trigger (spec vault/specs/economic-rollover-trigger.md): set beside ASK when the ask
# came from the break-even decider rather than the wall, so a capsule that never arrives
# withdraws the ask instead of falling back to /compact at 25 %. Per-session state (start
# head, last evaluated head, declined head) lives in ROLLOVER_ECON_STATE.
ROLLOVER_ECON_FLAG = "claude-ctxwd-rollecon-{session_id}.flag"
ROLLOVER_ECON_STATE = "claude-ctxwd-rollecon-{session_id}.json"
ROLLOVER_ECON_PCT_DEFAULT = 20.0


def _import_atomic_write():
    sys.path.insert(0, str(ATOMIC_WRITE_DIR))
    try:
        import atomic_write  # type: ignore
        return atomic_write
    finally:
        try:
            sys.path.remove(str(ATOMIC_WRITE_DIR))
        except ValueError:
            pass


def _read_metrics(session_id: str) -> dict | None:
    metrics_path = Path(tempfile.gettempdir()) / f"claude-ctx-{session_id}.json"
    if not metrics_path.exists():
        return None
    try:
        # utf-8-sig tolerates BOM written by PowerShell Out-File / WriteAllText
        return json.loads(metrics_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def _flag_exists(session_id: str, template: str) -> bool:
    flag = Path(tempfile.gettempdir()) / template.format(session_id=session_id)
    return flag.exists()


def _clear_flag(session_id: str, template: str) -> bool:
    """Delete a debounce flag. True when one was actually removed.

    Returning the outcome rather than None keeps "rearmed" distinguishable
    from "there was nothing to rearm" — the gate asserts on the difference.
    """
    flag = Path(tempfile.gettempdir()) / template.format(session_id=session_id)
    try:
        flag.unlink()
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False


def _set_flag(session_id: str, template: str) -> None:
    flag = Path(tempfile.gettempdir()) / template.format(session_id=session_id)
    try:
        flag.write_text("1", encoding="utf-8")
    except Exception:
        pass


#: = the inbox daemon's ttl (auto-compact-sendkeys-daemon: "ttl=600s"): past it the line is not
#: being typed any more, so the wall may speak again.
ROLLOVER_INFLIGHT_MAX_AGE_S = 600


#: Outcomes the inbox daemon ledgers when a request is over (Write-LedgerRow in
#: auto-compact-sendkeys-daemon.ps1): nothing will be typed for it any more.
INBOX_OUTCOME_EVENTS = ("withdrawn", "refused", "compact_dispatched")
INBOX_LEDGER_TAIL_BYTES = 262144


def _inbox_request_ended(session_id: str, since_ts: float) -> bool:
    """True only on POSITIVE evidence: the daemon ledgered an outcome for THIS session after
    `since_ts`. Not "req.json is absent": the daemon writes that file only once the transcript ends
    on the line, i.e. after the model's reply and the Stop chain, so its absence also means "not
    picked up yet". An unreadable ledger is unknown, and unknown keeps the request in flight (the
    600 s bound still applies). Never raises.

    The daemon stamps whole seconds, so a row in the dispatch's own second is ambiguous (it may
    be the PREVIOUS request's outcome) and counts as not-ended. A real outcome cannot land there:
    it follows the model's reply to the dispatching block."""
    base = os.environ.get("GSD_LONG_RUN_STATE_DIR") or (Path.home() / ".claude" / "state")
    try:
        with open(Path(base) / "gsd-autorun-ledger.jsonl", "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - INBOX_LEDGER_TAIL_BYTES))
            tail = fh.read().decode("utf-8", "replace")
    except OSError:
        return False
    for line in reversed(tail.splitlines()):
        if session_id not in line:
            continue
        try:
            row = json.loads(line)
            if row.get("session_id") != session_id or row.get("event") not in INBOX_OUTCOME_EVENTS:
                continue
            ts = _dt.datetime.fromisoformat(str(row.get("ts")).replace("Z", "+00:00")).timestamp()
        except Exception:
            continue
        if ts > since_ts:
            return True
    return False


def _clear_in_flight(session_id: str) -> bool:
    """A dispatched `/clear` is live until the daemon says it is over, bounded by its window.
    Measured 2026-10-06 (1a9ec524): age alone kept a WITHDRAWN request "in flight" for 10 min."""
    flag = Path(tempfile.gettempdir()) / ROLLOVER_INFLIGHT_FLAG.format(session_id=session_id)
    try:
        since = flag.stat().st_mtime
    except OSError:
        return False
    if (_now_ts() - since) > ROLLOVER_INFLIGHT_MAX_AGE_S:
        return False
    return not _inbox_request_ended(session_id, since)


def _append_progress_md(atomic_write, session_id: str, used_pct: float, remaining_pct, cwd: str, transcript_path: str) -> None:
    """Append a markdown section for this session to the per-project progress.md (BL-0043)."""
    target = _resolve_progress_path(cwd)
    now = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    section = (
        f"\n## {now} — session {session_id[:8]}\n"
        f"- used: **{used_pct}%** | remaining: {remaining_pct}%\n"
        f"- cwd: `{cwd}`\n"
        f"- transcript: `{transcript_path}`\n"
    )
    existing = b""
    if target.exists():
        try:
            existing = target.read_bytes()
            if existing and not existing.endswith(b"\n"):
                existing += b"\n"
        except Exception:
            existing = b""
    if not existing:
        existing = b"# progress.md\n\nRoll-up of context-watchdog snapshots (BL-0033 / BL-0043 per-project).\nAppend-only; rotate manually after `/kclear` or `/compact`.\n"
    try:
        atomic_write.atomic_write_bytes(target, existing + section.encode("utf-8"))
    except Exception:
        pass


def _ledger_row(session_id: str, metrics: dict, transcript_path: str, cwd: str, tier: str) -> dict:
    return {
        "iso_ts": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "kind": "context_snapshot",
        "tier": tier,
        "session_id": session_id,
        "used_pct": metrics.get("used_pct"),
        "remaining_pct": metrics.get("remaining_percentage"),
        "tokens_used": metrics.get("tokens_used"),
        "tokens_total": metrics.get("tokens_total"),
        "transcript_path": transcript_path,
        "cwd": cwd,
        "trigger": "stop-watchdog",
        "ledger_law_ref": "BL-0033",
        "schema_version": 2,
    }


def _kclear_equivalent(atomic_write, session_id: str, used_pct, cwd: str,
                       transcript_path: str) -> dict:
    """Tier-2 mechanical kclear-equivalent (sealed 2026-05-20, Owner 2a/3a).
    Runs INSIDE a Stop hook — no LLM available, only structural extraction.
    Writes the same artefacts as /kclear v3 would, with mechanical content:
      <cwd>/memory/project_session_handoff.md           (atomic replace)
      <cwd>/vault/knowledge_base/session_lessons.md     (atomic append)
      <cwd>/_audit_cache/insights.json                  (atomic update)
    Returns a dict of the paths actually written (None on per-file failure).
    """
    now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    cwd_p = Path(cwd) if cwd else Path.cwd()
    paths = {"handoff": None, "lessons": None, "insights": None}

    last_user: list[str] = []
    last_assistant_summary = ""
    try:
        tp = Path(transcript_path) if transcript_path else None
        if tp and tp.is_file():
            with tp.open("rb") as fh:
                size = tp.stat().st_size
                if size > 60_000:
                    fh.seek(-60_000, 2)
                    fh.readline()
                lines = fh.read().decode("utf-8", errors="replace").splitlines()
            for ln in reversed(lines):
                if not ln.strip():
                    continue
                try:
                    e = json.loads(ln)
                except Exception:
                    continue
                t = e.get("type") or e.get("role")
                msg = e.get("message") or e
                if t == "user":
                    content = msg.get("content") if isinstance(msg, dict) else ""
                    if isinstance(content, list):
                        content = " ".join(
                            c.get("text", "") for c in content
                            if isinstance(c, dict) and c.get("type") == "text"
                        )
                    if content and len(last_user) < 5:
                        last_user.append(str(content)[:200])
                elif t == "assistant" and not last_assistant_summary:
                    content = msg.get("content") if isinstance(msg, dict) else ""
                    if isinstance(content, list):
                        for c in content:
                            if isinstance(c, dict) and c.get("type") == "text":
                                content = c.get("text", "")
                                break
                    first_line = str(content).splitlines()[0] if content else ""
                    last_assistant_summary = first_line[:400]
                if len(last_user) >= 5 and last_assistant_summary:
                    break
            last_user.reverse()
    except Exception:
        pass

    summary = (last_assistant_summary
               or f"tier-2 checkpoint at {used_pct}% — no transcript summary"
               )[:400]

    try:
        handoff_dir = cwd_p / "memory"
        handoff_dir.mkdir(parents=True, exist_ok=True)
        handoff_path = handoff_dir / "project_session_handoff.md"
        body = (
            f"# Session Handoff (auto, tier-2 kclear-equivalent)\n\n"
            f"- session_id: {session_id}\n"
            f"- ts: {now_iso}\n"
            f"- used_pct: {used_pct}\n"
            f"- cwd: {cwd}\n\n"
            f"## summary\n{summary}\n\n"
            f"## pending (last user prompts)\n"
            + ("\n".join(f"- {p}" for p in last_user)
               if last_user else "- (none extracted)")
            + f"\n\n## transcript\n`{transcript_path}`\n"
        )
        atomic_write.atomic_write_bytes(handoff_path, body.encode("utf-8"))
        paths["handoff"] = str(handoff_path)
    except Exception:
        pass

    try:
        lessons_dir = cwd_p / "vault" / "knowledge_base"
        lessons_dir.mkdir(parents=True, exist_ok=True)
        lessons_path = lessons_dir / "session_lessons.md"
        section = (
            f"\n## {now_iso} — tier-2 auto-checkpoint @ {used_pct}% "
            f"({session_id[:8]})\n{summary}\n"
        )
        existing = lessons_path.read_bytes() if lessons_path.exists() else b""
        if existing and not existing.endswith(b"\n"):
            existing += b"\n"
        atomic_write.atomic_write_bytes(lessons_path,
                                        existing + section.encode("utf-8"))
        paths["lessons"] = str(lessons_path)
    except Exception:
        pass

    try:
        ic_dir = cwd_p / "_audit_cache"
        ic_dir.mkdir(parents=True, exist_ok=True)
        ic_path = ic_dir / "insights.json"
        data: dict = {"insights": []}
        if ic_path.exists():
            try:
                loaded = json.loads(ic_path.read_text(encoding="utf-8-sig"))
                if isinstance(loaded, dict) and "insights" in loaded:
                    data = loaded
            except Exception:
                pass
        data["insights"].append({
            "ts": now_iso,
            "category": "context-watchdog",
            "title": f"tier-2 checkpoint at {used_pct}%",
            "session_id": session_id,
            "summary": summary,
            "tags": ["tier-2", "auto-checkpoint", "BL-0033"],
        })
        atomic_write.atomic_write_bytes(
            ic_path,
            json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
        )
        paths["insights"] = str(ic_path)
    except Exception:
        pass

    return paths


def _dump_telemetry(atomic_write, session_id: str, used_pct, cwd: str,
                    transcript_path: str, kclear_paths: dict):
    """Empirical-evidence artefact (Owner DONE-gate 6a, 2026-05-20)."""
    now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    cwd_p = Path(cwd) if cwd else Path.cwd()
    try:
        tel_dir = cwd_p / "vault" / "telemetry" / "context_watchdog"
        tel_dir.mkdir(parents=True, exist_ok=True)
        safe_ts = now_iso.replace(":", "-")
        tel_path = tel_dir / f"{safe_ts}_{session_id[:8]}.json"
        record = {
            "ts": now_iso,
            "session_id": session_id,
            "used_pct": used_pct,
            "cwd": cwd,
            "transcript_path": transcript_path,
            "kclear_paths": kclear_paths,
            "trigger": "tier-2-auto",
            "schema_version": 1,
        }
        atomic_write.atomic_write_bytes(
            tel_path, json.dumps(record, indent=2).encode("utf-8")
        )
        return str(tel_path)
    except Exception:
        return None


def mk_state_dir() -> str:
    """The marker directory, as the marker module (and hooks/mission_wall.js) resolve it."""
    mod = _load_tool("gsd_autorun_marker")
    if mod is not None:
        return str(mod.STATE_DIR)
    return os.environ.get("GSD_AUTORUN_MARKER_DIR") or str(Path.home() / ".claude" / "state")


def _read_autorun_marker(session_id: str):
    """Return the autonomous-run marker for this session, or None.

    Spec vault/specs/gsd-autonomous-autocompact.md. The marker is written by
    the launcher and names the command to re-issue after a compaction, so a
    long unattended run continues instead of ending at the compact.

    The marker's contract lives in tools/gsd_autorun_marker.py and is IMPORTED,
    never re-implemented here: a second copy of validate_command() would be
    correct the day it was written and wrong the day either side moved. Fully
    fail-open -- any resolution or parse failure yields None, and tier 2 then
    behaves exactly as it did before this clause existed.
    """
    try:
        mod = _load_tool("gsd_autorun_marker")
        if mod is not None:
            return mod.read_marker(session_id)
    except Exception:
        pass
    return None


_TOOL_CACHE: dict = {}


def _load_tool(name: str):
    """Import a Power Pack tool module by file, or None. Fail-open by contract."""
    if name in _TOOL_CACHE:
        return _TOOL_CACHE[name]
    mod = None
    try:
        import importlib.util
        here = Path(__file__).resolve()
        for path in (here.parents[3] / "tools" / f"{name}.py",
                     Path.home() / ".claude" / "skills" / "claude-power-pack" / "tools"
                     / f"{name}.py"):
            if not path.is_file():
                continue
            tools_dir = str(path.parent)
            if tools_dir not in sys.path:
                sys.path.insert(0, tools_dir)
            spec = importlib.util.spec_from_file_location(f"_ctxwd_{name}", path)
            if spec is None or spec.loader is None:
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            break
    except Exception:
        mod = None
    _TOOL_CACHE[name] = mod
    return mod


def _ledger(session_id: str, event: str, **fields) -> None:
    lr = _load_tool("gsd_long_run")
    if lr is not None:
        lr.ledger_append(session_id, event, **fields)


def _ledger_once(session_id: str, event: str, **fields) -> bool:
    """Ledger this event once per (session, event, values), never on every Stop.

    `_thresholds()` runs on every turn, so an unconditional row would bury the
    ledger the verdict is derived from. The sentinel carries the values, so a
    SECOND reversion to different thresholds still speaks.
    """
    try:
        base = os.environ.get("GSD_LONG_RUN_STATE_DIR") or (Path.home() / ".claude" / "state")
        key = "-".join(str(fields[k]) for k in sorted(fields)) or "x"
        sentinel = Path(base) / f"ctxwd-{event}-{session_id}-{key}.flag"
        if sentinel.exists():
            return False
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_text(
            _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"), encoding="utf-8")
    except Exception:
        return False        # a sentinel we cannot write must not silence the run
    _ledger(session_id, event, **fields)
    return True


def _resume_clause(marker) -> str:
    """The tier-2 sentence that keeps an autonomous run going, or "".

    Pure by design. The full tier-2 path writes checkpoints, drops the
    SendKeys trigger flag and spawns the daemon, so a gate cannot drive it
    without dispatching a real compaction into the Owner's session -- the
    instrument would consume the system it measures. Keeping the clause here,
    free of side effects, is what makes both poles testable: no marker returns
    the empty string, so the message stays byte-identical for an ordinary
    session, and that negative control is the pinned one.
    """
    if not marker:
        return ""
    return (
        " AN AUTONOMOUS RUN IS IN FLIGHT for this session "
        f"(phase={marker.get('phase')}). Compacting is the correct move -- do "
        "NOT wrap up and do NOT stop. After the compaction lands, your FIRST "
        "action is to re-issue the run by emitting exactly "
        f"`{marker.get('resume_command')}` as a single trailing line, so the "
        "remaining phases continue. Clear the marker with "
        "tools/gsd_autorun_marker.py --clear when the run finishes."
    )


def _observe_compaction(session_id: str, marker, event: dict) -> dict:
    """C1: did a compaction actually happen this cycle? Never raises.

    Fails CLOSED. A resume is an effect, and before 2026-09-18 this branch
    claimed "COMPACTION LANDED" from a context reading alone; a module that
    cannot be loaded is an observer that cannot observe, not a licence. Every
    non-observation is ledgered once per cycle reference, so a run that never
    resumes says why instead of going quiet.
    """
    lr = _load_tool("gsd_long_run")
    if lr is None:
        return {"state": "unobservable", "reason": "gsd_long_run unavailable"}
    try:
        ref = lr.resume_reference(session_id, marker)
        obs = dict(lr.compaction_observed(event.get("transcript_path") or "", ref))
    except Exception as exc:
        return {"state": "unobservable", "reason": f"observer error {exc.__class__.__name__}"}
    if obs.get("state") != "observed":
        try:
            seen = any(r.get("event") == "compaction_unobserved" and r.get("reference") == ref
                       for r in lr.ledger_events(session_id))
            if not seen:
                lr.ledger_append(session_id, "compaction_unobserved", reference=ref,
                                 state=obs.get("state"), reason=obs.get("reason"),
                                 latest_boundary_ts=obs.get("boundary_ts"))
        except Exception:
            pass
    return obs


def _route_for(session_id: str) -> dict:
    """Where an automated continuation for THIS session can go. Never raises.

    Captures the endpoint from this hook's own environment first (the hook is
    a child of the session's Claude process, so ORCA_PANE_KEY names its own
    terminal). Two exact providers, never a focused window:
      * "orca-exact"     -- ORCA_PANE_KEY present: continuation_transport.
      * "terminal-inbox" -- anything else: the daemon resolves the session's
        claude.exe chain and the PP Sessions extension that OWNS that terminal
        types it (commit e5ed2d3). No owner answers -> refused, not typed.
      * "manual"         -- kill switch, or the machinery could not be loaded.
    """
    if (os.environ.get("CPP_CONTINUATION_TRANSPORT") or "").lower() == "off":
        return {"route": "manual", "why": "continuation transport disabled (kill switch)"}
    ct = _load_tool("continuation_transport")
    if ct is None:
        return {"route": "manual", "why": "continuation transport unavailable"}
    try:
        ep = ct.capture_endpoint(session_id)
    except Exception as exc:
        return {"route": "manual", "why": f"endpoint capture failed ({exc.__class__.__name__})"}
    if ep.get("host") == "orca":
        return {"route": "orca-exact", "pane_key": ep.get("pane_key")}
    # GEX44 and any other tmux host: the Linux sibling of the Orca transport (2b6f183),
    # so "same behaviour on GEX44" is a route rather than a manual instruction. Probed
    # only when TMUX names a server -- capture_endpoint shells out to tmux, and on Windows
    # that would be a subprocess spawned on every Stop to learn what the environment has
    # already said. Its endpoint file is tmux-endpoint-*, distinct from the Orca one, so
    # the two captures cannot overwrite each other.
    if (os.environ.get("TMUX") or "").strip():
        tm = _load_tool("tmux_transport")
        if tm is not None:
            try:
                tep = tm.capture_endpoint(session_id)
            except Exception:
                tep = {}
            if tep.get("host") == "tmux":
                return {"route": "tmux-exact", "pane_id": tep.get("pane_id")}
    return {"route": "terminal-inbox",
            "legacy_foreground": os.environ.get("CPP_LEGACY_FOREGROUND_SENDKEYS") == "1"}


def _dispatch_continuation(session_id: str, kind: str, *, transcript: str, cwd: str,
                           used_pct, cid: str, expect_line=None, expect_prefix=None) -> dict:
    """C4: the ONE door for every keystroke this hook causes. Never raises.

    Before 2026-09-18 both call sites dropped a flag for a SendKeys daemon that
    typed into whichever Cursor window had focus; it typed `/d1-continue` and
    `/absw2-continue` into sessions that were not theirs. Now each route is
    exact or refuses: Orca's own terminal, or the terminal-inbox owner of the
    session's terminal (the daemon refuses by default when nobody answers; its
    foreground fallback needs CPP_LEGACY_FOREGROUND_SENDKEYS=1).
    """
    route = _route_for(session_id)
    try:
        if route["route"] == "orca-exact":
            ct = _load_tool("continuation_transport")
            ok = bool(ct and ct.spawn_delivery(session_id, kind, expect_line, expect_prefix,
                                               transcript, cid))
            _ledger(session_id, "delivery_spawned" if ok else "delivery_blocked", cid=cid,
                    kind=kind, route=route["route"], pane_key=route.get("pane_key"),
                    **({} if ok else {"outcome": "WORKER_SPAWN_FAILED"}))
            if not ok:
                route = {"route": "manual", "why": "delivery worker failed to start"}
        elif route["route"] == "tmux-exact":
            # tmux_transport.deliver waits for a quiet pane and then for the transcript to
            # show the line, up to minutes. That cannot run inside a Stop hook, so it is
            # spawned detached exactly as the Orca worker is. It types the literal text
            # rather than reading the model's trailing line, so the caller's expect_line is
            # the command itself -- fine for /kclear and /clear, which are fixed strings.
            tool = Path(__file__).resolve().parents[3] / "tools" / "tmux_transport.py"
            text = expect_line or expect_prefix or ""
            ok = bool(text) and tool.is_file() and _detached(
                [sys.executable, str(tool), "deliver", "--session", session_id,
                 "--kind", kind, "--text", text, "--transcript", transcript or "",
                 "--cid", cid],
                session_id, "delivery_spawned", cid=cid, kind=kind, route=route["route"],
                pane_id=route.get("pane_id"))
            if not ok:
                _ledger(session_id, "delivery_blocked", cid=cid, kind=kind,
                        route=route["route"], outcome="WORKER_SPAWN_FAILED")
                route = {"route": "manual", "why": "tmux delivery worker failed to start"}
        elif route["route"] == "terminal-inbox":
            _write_trigger_flag(_import_atomic_write(), session_id, used_pct, cwd,
                                transcript=transcript, expect_line=expect_line,
                                expect_prefix=expect_prefix)
            _spawn_daemon()
            _ledger(session_id, "delivery_inbox_requested", cid=cid, kind=kind,
                    legacy_foreground=route.get("legacy_foreground"))
        else:
            _ledger(session_id, "delivery_blocked", cid=cid, kind=kind,
                    outcome="EXACT_SESSION_ROUTING_UNSUPPORTED", why=route.get("why"))
    except Exception as exc:
        route = {"route": "manual", "why": f"dispatch error {exc.__class__.__name__}"}
    return route


def _route_sentence(route: dict, what: str) -> str:
    """Tell the model (and through it the Owner) what will actually happen."""
    if route.get("route") == "orca-exact":
        return (f"Delivery: the continuation transport will submit {what} into THIS "
                f"session's own Orca terminal (pane {route.get('pane_key')}) once this "
                "turn ends, and records a receipt only when the transcript shows it "
                "arrived. The trailing line is the visible record, not the delivery.")
    if route.get("route") == "tmux-exact":
        return (f"Delivery: the tmux transport will submit {what} into THIS session's own "
                f"pane ({route.get('pane_id')}) once this turn ends -- it waits for the pane "
                "to go quiet, re-resolves it immediately before typing, and records a "
                "receipt only when the transcript shows the line arrived.")
    if route.get("route") == "terminal-inbox":
        tail = (" LEGACY foreground SendKeys is opted in as a fallback (manual-class)."
                if route.get("legacy_foreground") else
                " If no extension owns this terminal the request is REFUSED and "
                "ledgered -- nothing is typed into a focused window -- and the Owner "
                "submits it in this pane.")
        return (f"Delivery: the PP Sessions terminal inbox types {what} into THIS "
                "session's own terminal only if the extension that owns it accepts "
                "(no focus needed)." + tail)
    return (f"Delivery: MANUAL -- {route.get('why')}. Nothing will type {what} for you; "
            "say plainly that the run is paused until the Owner submits it in this pane.")


def _resume_dispatch_message(marker, observed=None, route=None) -> str:
    """Stop A's ask: the exact line, and nothing after it.

    Pure, so the gate can drive both poles without running the tier-2 path.
    The compaction claim names its evidence (the boundary row), and the
    delivery sentence names the route that will actually be used -- the old
    text promised an Enter that a foreground daemon delivered to other panes.
    """
    cmd = (marker or {}).get("resume_command")
    where = (observed or {}).get("boundary_ts") or "unknown"
    # The obligations the model wrote into its own `/compact ...` line, carried
    # across the boundary on the marker. They cannot travel in the command's
    # arguments: the host either empties them or returns them wrapped in a
    # caveat telling the model to ignore them (both measured 2026-09-19). This
    # `reason` is not caveated, so it is where they belong. Absent -> the empty
    # string, leaving an ordinary run's message byte-identical.
    intent = (marker or {}).get("post_compact_intent")
    intent_clause = (
        f" BEFORE anything else, recover the intent this run recorded for itself "
        f"immediately before the compaction: \"{intent}\". That text is the "
        "obligation, not a summary of it -- if it names a check, a re-read or a "
        "verification, that step runs FIRST and the rest of the phase waits on it. "
        "Do not infer it from the post-compaction summary, which is lossy by design."
    ) if intent else ""
    return (
        f"COMPACTION OBSERVED (transcript compact_boundary at {where}) — the "
        "autonomous run must re-enter itself. "
        f"End this response with a SINGLE trailing line, exactly `{cmd}`, "
        "no preface and no markdown. "
        + _route_sentence(route or {"route": "manual", "why": "route not computed"}, f"`{cmd}`")
        + intent_clause
    )


def _ram_note(free_mb, session_id: str) -> str:
    """Gap 12: a resume on a starved host is what tips it into the hang."""
    return (
        f" HOST MEMORY IS LOW ({free_mb:.0f} MB free). BEFORE the trailing line, run "
        "in the foreground: `python "
        f"{Path.home() / '.claude' / 'skills' / 'claude-power-pack' / 'tools' / 'gsd_long_run.py'}"
        f" wait-ram --timeout 600 --session {session_id}`. If it prints RAM TIMEOUT, "
        "do NOT emit the line: say so to the Owner and stop."
    )


def _halt_message(marker, reason: str) -> str:
    """Gaps 7 + 11: the run ends here, deliberately, and says why."""
    return (
        "AUTONOMOUS RUN HALTED by the resume gate — "
        f"{reason}. The marker for `{(marker or {}).get('resume_command')}` has "
        "been cleared, so nothing will re-issue the run. Do NOT re-issue it. "
        "Summarise where the run stopped (last phase finished, what is next) for "
        "the Owner and end the turn."
    )


def _request_resume(session_id: str, marker: dict, observed=None) -> dict:
    """Stop A of a resume cycle: gate it (budget, mission), then ask for the line.

    A halt clears the marker AND sets DONE, so neither this cycle nor any later
    tier-2 crossing can re-issue a run the gate stopped. If the gate module
    cannot be loaded the resume proceeds exactly as before v2 (fail-open), and
    the absence of ledger rows is what shows it.
    """
    lr = _load_tool("gsd_long_run")
    gate = {"halt": False, "reason": "gate unavailable"}
    if lr is not None:
        try:
            gate = lr.resume_gate(marker)
        except Exception as exc:
            gate = {"halt": False, "reason": f"gate error {exc.__class__.__name__}"}
    if gate.get("halt"):
        _set_flag(session_id, RESUME_DONE_FLAG)
        mk = _load_tool("gsd_autorun_marker")
        if mk is not None:
            mk.clear_marker(session_id)
        _ledger(session_id, "halted", kind=gate.get("kind"), reason=gate.get("reason"))
        return {"decision": "block", "reason": _halt_message(marker, gate.get("reason", ""))}

    _set_flag(session_id, RESUME_ARMED_FLAG)
    mk = _load_tool("gsd_autorun_marker")
    cycles = mk.bump_cycles(session_id) if mk is not None else None
    free = lr.free_ram_mb() if lr is not None else None
    low = free is not None and lr is not None and free < lr.RAM_FLOOR_MB
    _ledger(session_id, "resume_requested", cycles=cycles,
            free_mb=None if free is None else round(free), ram_low=low,
            gate=gate.get("reason"),
            boundary_ts=(observed or {}).get("boundary_ts"),
            boundary_uuid=(observed or {}).get("boundary_uuid"))
    reason = _resume_dispatch_message(marker, observed, _route_for(session_id))
    if low:
        reason += _ram_note(free, session_id)
    return {"decision": "block", "reason": reason}


def _confirm_resume(session_id: str, event: dict) -> None:
    """Record resume_confirmed once the transcript shows the command submitted."""
    try:
        marker = _read_autorun_marker(session_id)
        lr = _load_tool("gsd_long_run")
        transcript = event.get("transcript_path") or ""
        if not marker or lr is None or not transcript:
            return
        done = Path(tempfile.gettempdir()) / RESUME_DONE_FLAG.format(session_id=session_id)
        since = done.stat().st_mtime - 5
        if lr.user_issued_command_since(Path(transcript), marker.get("resume_command"), since):
            _set_flag(session_id, RESUME_CONFIRMED_FLAG)
            _ledger(session_id, "resume_confirmed", command=marker.get("resume_command"))
    except Exception:
        pass


def _write_trigger_flag(atomic_write, session_id: str, used_pct, cwd: str,
                        transcript: str = "", expect_line: str | None = None,
                        expect_prefix: str | None = None):
    """Drop the SendKeys-daemon trigger flag (Owner 1c, zero-keystroke).
    The detached PS daemon polls ~/.claude/hooks/auto-compact-trigger.flag
    and, when Cursor is focused, sends Enter to dispatch the slash command
    the model has just emitted. Honest 1-keystroke fallback when Cursor is
    not focused — daemon promotes the flag to auto-compact-pending-<sid>.flag.

    One flag PER SESSION (2026-09-18, vault/specs/autocompact-per-session-flags.md):
    the single global name let a second concurrent /cpp-gsd-long run overwrite
    or be discarded against the first, so one run never got its Enter.
    """
    now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    try:
        flag_dir = Path.home() / ".claude" / "hooks"
        flag_dir.mkdir(parents=True, exist_ok=True)
        safe_sid = re.sub(r"[^A-Za-z0-9-]", "", str(session_id or ""))[:64] or "unknown"
        flag = flag_dir / f"auto-compact-trigger-{safe_sid}.flag"
        body = {"ts": now_iso, "session_id": session_id,
                "used_pct": used_pct, "cwd": cwd}
        # Gap 3 (spec gsd-long-run-v2.md): the daemon presses Enter only when
        # the transcript's last assistant line is what this flag expects, so a
        # sentence added after the command -- or a half-typed prompt -- is
        # never what gets submitted.
        if transcript and (expect_line or expect_prefix):
            body["transcript"] = transcript
            if expect_line:
                body["expect_line"] = expect_line
            if expect_prefix:
                body["expect_prefix"] = expect_prefix
        payload = json.dumps(body)
        atomic_write.atomic_write_bytes(flag, (payload + "\n").encode("utf-8"))
        return str(flag)
    except Exception:
        return None


def _rollover_tool() -> Path:
    return Path(__file__).resolve().parents[3] / "tools" / "rollover.py"


def _detached(argv: list, session_id: str, event: str, **fields) -> bool:
    """Spawn argv with no console and no parent lifetime, on EITHER host. Never raises.

    Windows: pythonw-style DETACHED_PROCESS, because a console here writes escape codes
    into the Owner's terminal. POSIX: start_new_session, which is what GEX44 needs --
    _shadow_rollover below requires pythonw.exe and so silently skips on Linux, and
    "same behaviour on GEX44" cannot be built out of a spawn that only exists on Windows.
    """
    import subprocess
    try:
        if os.name == "nt":
            base = 0x00000008 | 0x00000200      # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            for flags in (base | 0x01000000, base):
                try:
                    subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
                    _ledger(session_id, event, breakaway=bool(flags & 0x01000000), **fields)
                    return True
                except OSError:
                    continue
            return False
        subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        _ledger(session_id, event, **fields)
        return True
    except Exception:
        return False


def _rollover_active() -> bool:
    """ON by default (Owner, 2026-09-28, typed in the owning pane); CPP_ROLLOVER_ACTIVE=0
    disables. Spelled here rather than imported so an absent rollover.py can never be the
    thing that turns it ON; the two spellings are pinned against each other by the gate."""
    return (os.environ.get("CPP_ROLLOVER_ACTIVE") or "").strip().lower() not in ("0", "off", "false")


def _rollover_waits(session_id: str) -> int:
    """How many Stops have passed waiting for a capsule that /kclear never sealed."""
    p = Path(tempfile.gettempdir()) / ROLLOVER_WAIT_FLAG.format(session_id=session_id)
    try:
        n = int(p.read_text(encoding="utf-8").strip() or "0")
    except Exception:
        n = 0
    try:
        p.write_text(str(n + 1), encoding="utf-8")
    except Exception:
        pass
    return n + 1


def _rollover_gate(session_id: str) -> dict:
    """May `/clear` be typed for this session? rollover.py is the ONLY authority and this
    hook never decides it locally. Foreground on purpose: the answer decides THIS reply,
    and backgrounding a verification you are about to block on is how a turn dies waiting.
    It reads one small file and hashes one capsule -- no git, no network. A gate that will
    not run is a REFUSAL, never a licence."""
    tool = _rollover_tool()
    if not tool.is_file():
        return {"verdict": "REFUSED", "reasons": ["rollover.py absent"], "rc": None}
    import subprocess
    try:
        p = subprocess.run([sys.executable, str(tool), "gate", "--session", session_id],
                           capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as exc:
        return {"verdict": "REFUSED", "reasons": [f"gate did not run: {exc.__class__.__name__}"],
                "rc": None}
    out = (p.stdout or "") + (p.stderr or "")
    reasons = [ln.split("refuse", 1)[1].strip() for ln in out.splitlines() if "refuse" in ln]
    return {"verdict": {0: "SAFE_TO_FORGET", 4: "NO_CAPSULE"}.get(p.returncode, "REFUSED"),
            "reasons": reasons, "rc": p.returncode}


def _spawn_kresume_courier(session_id: str, cwd: str, transcript: str) -> bool:
    """Arm `/kresume` for the successor from HERE, the predecessor (spec kresume-courier.md).

    The successor's own SessionStart hook could not be trusted to: on a starved host its stdin
    never arrived and it armed nothing, silently (2026-10-01, 5b46e055 -> d3e92cda). The courier
    watches this session's own claude.exe in the host registry until /clear swaps the id in
    place, then arms the new id. Detached, bounded, one ledger row per crossing. Never raises."""
    tool = Path(__file__).resolve().parents[3] / "tools" / "kresume_courier.py"
    if not tool.is_file():
        _ledger(session_id, "kresume_courier", outcome="ARM_FAILED", why="kresume_courier.py absent")
        return False
    argv = [sys.executable, str(tool), "--predecessor", session_id, "--cwd", cwd or os.getcwd()]
    if transcript:
        argv += ["--transcript", transcript]
    # Resolve THIS process now, while the registry still names this session for certain. A
    # courier left to look it up itself can start after /clear has already swapped the id
    # (measured under load: NO_REGISTRY_ENTRY), and then it has nothing to watch.
    # Filtered by THIS process's ancestry: two live claude.exe can hold one session id (pids
    # 21620/41256 on c4f1031c, 2026-10-01), and the first match may be the other pane. With
    # no unique match nothing is passed, and the courier's own lookup refuses by name.
    try:
        kc = _load_tool("kresume_courier")
        found = kc.find_process(session_id, kc.ancestor_pids(os.getpid())) if kc is not None else None
    except Exception:
        found = None
    if found:
        argv += ["--registry-file", str(found[0]), "--identity", found[1]]
    ok = _detached(argv, session_id, "kresume_courier_spawned")
    if not ok:
        _ledger(session_id, "kresume_courier", outcome="ARM_FAILED", why="courier spawn refused")
    return ok


def _rollover_step(session_id: str, cwd: str, transcript: str, used_pct) -> dict | None:
    """Step 2 of the crossing: `/kclear` was asked for at the wall; if the capsule it sealed
    is good, ask for `/clear`. Returns a Stop reply, or None to fall through.

    The gate is consulted HERE, immediately before the only destructive step -- never at the
    wall a turn earlier, which would authorise forgetting whatever the model did in between.
    """
    if _mission_owner(session_id):
        # A mission worker is rotated by the supervisor; `/clear` typed by it ends its turn with
        # no work (m-d42e24d16091 e2, 2026-12-10). Never request it, whatever flag is standing.
        _ledger(session_id, "rollover_clear_withheld", verdict="MISSION_WORKER", reasons=[], waits=0)
        return None
    if _flag_exists(session_id, ROLLOVER_CLEAR_FLAG):
        if not _resealed_since_clear(session_id):
            return None
        # A /kclear sealed after this cycle's /clear, which is no longer in flight: a new request
        # to cross. Re-open step 2 for it; the gate below judges the new seal as it did the first.
        for _rf in (ROLLOVER_CLEAR_FLAG, ROLLOVER_INFLIGHT_FLAG, ROLLOVER_WAIT_FLAG):
            _clear_flag(session_id, _rf)
        _ledger(session_id, "rollover_reseal_rearmed")
    g = _rollover_gate(session_id)
    if g["verdict"] == "SAFE_TO_FORGET":
        _set_flag(session_id, ROLLOVER_CLEAR_FLAG)   # before the dispatch: never re-entrant
        _set_flag(session_id, ROLLOVER_INFLIGHT_FLAG)
        route = _dispatch_continuation(
            session_id, "clear", transcript=transcript, cwd=cwd, used_pct=used_pct,
            cid=f"{session_id}:clear:{int(_now_ts())}",
            expect_line="/clear", expect_prefix="/clear")
        _ledger(session_id, "rollover_clear_dispatched", route=route.get("route"),
                why=route.get("why"))
        _spawn_kresume_courier(session_id, cwd, transcript)
        return {"decision": "block", "reason": (
            "ROLLOVER — the capsule for this session is sealed and SAFE_TO_FORGET, so this "
            "context can be discarded without losing the thread. "
            + _route_sentence(route, "a trailing `/clear` line") + " "
            "End your next response with a SINGLE trailing line — exactly `/clear` — and "
            "nothing after it. The successor claims the capsule with /kresume, refreshes "
            "reality against the repo and carries the goal on; say nothing else here."
        )}
    waits = _rollover_waits(session_id)
    _ledger(session_id, "rollover_clear_withheld", verdict=g["verdict"],
            reasons=g["reasons"][:4], waits=waits)
    if waits < ROLLOVER_MAX_WAIT:
        return None                                  # /kclear has not landed yet; wait
    if _flag_exists(session_id, ROLLOVER_ECON_FLAG):
        # An economic ask is an offer, not a wall: compacting at 25 % would discard context for
        # nothing. Withdraw, remember the head so it is not re-asked before the next commit,
        # and leave ADVISORY/CLEAR alone so the wall still fires exactly as before.
        st = _econ_state(session_id)
        st["declined_head"] = st.get("asked_head") or st.get("eval_head")
        _econ_save(session_id, st)
        for _rf in (ROLLOVER_ASK_FLAG, ROLLOVER_WAIT_FLAG, ROLLOVER_ECON_FLAG):
            _clear_flag(session_id, _rf)
        _ledger(session_id, "rollover_econ_withdrawn", verdict=g["verdict"], waits=waits,
                head=st.get("declined_head"))
        return None
    # The capsule never arrived. Rollover must not leave a session worse off than the
    # /compact it replaced, so hand the crossing back to the compact path exactly once.
    _set_flag(session_id, ROLLOVER_CLEAR_FLAG)
    _clear_flag(session_id, ADVISORY_FLAG)
    _ledger(session_id, "rollover_fell_back_to_compact", verdict=g["verdict"], waits=waits)
    return None


ROLLOVER_SELF_SEAL_MAX_AGE_S = 30 * 60   # = rollover.RESET_MAX_AGE_S (pinned by the gate)


def _own_capsule(session_id: str) -> Path:
    """Spelled like rollover.capsule_path (pinned by the gate) so an ordinary Stop costs one
    stat, not an import of rollover.py."""
    root = Path(os.environ.get("CPP_ROLLOVER_STATE_DIR")
                or (Path.home() / ".claude" / "state" / "rollover"))
    return root / "capsules" / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', session_id)}.json"


def _resealed_since_clear(session_id: str) -> bool:
    """Did a /kclear seal this session's capsule AFTER this cycle's `/clear` step closed, with no
    `/clear` still in flight? Only write_capsule touches the capsule file (claim and certify use
    sidecars), so its mtime is the seal time. The same seal never qualifies, so a /clear that
    fails to land is retried only by a NEW /kclear -- never by the next Stop, which would loop."""
    if _clear_in_flight(session_id):
        return False
    cap = _own_capsule(session_id)
    try:
        sealed = cap.stat().st_mtime
        closed = (Path(tempfile.gettempdir())
                  / ROLLOVER_CLEAR_FLAG.format(session_id=session_id)).stat().st_mtime
    except OSError:
        return False
    return sealed > closed and not cap.with_suffix(".certified").exists()


def _self_sealed_step(session_id: str, cwd: str, transcript: str, used_pct) -> dict | None:
    """A capsule this session sealed WITHOUT the wall asking -- a /kclear the Owner or the model
    ran, or the one the session-budget breaker tells the model to run -- is the same request
    to cross. Measured 2026-10-06 (d64f90b2): /kclear sealed SAFE_TO_FORGET and nothing typed
    /clear, because step 2 was reachable only through ROLLOVER_ASK_FLAG, which only the wall
    and the economic trigger set; the crossing ended as a sentence asking the Owner to type it.
    Here: set the ask and run the same step 2, so rollover.py's gate stays the only authority
    over /clear and the same courier arms /kresume. A certified or stale capsule is not a
    request (the gate would refuse it anyway). Kill switch: CPP_ROLLOVER_ACTIVE=0.

    ONE act per seal, keyed by the capsule's mtime in a flag the rearm never clears: the rearm
    wipes ASK/CLEAR at a low reading, so without this a /clear whose typing failed would be
    re-dispatched on every later Stop -- a block loop. A REFUSED seal is not retried either;
    sealing again (a new /kclear) is a new seal and is acted on."""
    if _flag_exists(session_id, ROLLOVER_ASK_FLAG):
        return None                                  # step 2 already runs on the ASK branch
    if _flag_exists(session_id, ROLLOVER_CLEAR_FLAG) and not _resealed_since_clear(session_id):
        return None                                  # a closed step re-opens only for a NEW seal
    cap = _own_capsule(session_id)
    try:
        st = cap.stat()
    except OSError:
        return None                                  # nothing sealed here: the common case
    age = _now_ts() - st.st_mtime
    if age > ROLLOVER_SELF_SEAL_MAX_AGE_S or cap.with_suffix(".certified").exists():
        return None
    done = Path(tempfile.gettempdir()) / ROLLOVER_SELF_SEAL_FLAG.format(session_id=session_id)
    try:
        if done.read_text(encoding="utf-8").strip() == str(st.st_mtime_ns):
            return None                              # this seal was already acted on
    except OSError:
        pass
    if (_read_autorun_marker(session_id) or {}).get("mission_id") or _mission_owner(session_id):
        return None                                  # mission workers rotate under gsd_mission
    try:
        done.write_text(str(st.st_mtime_ns), encoding="utf-8")   # before acting: never re-entrant
    except OSError:
        return None                                  # an act that cannot be debounced would loop
    _set_flag(session_id, ROLLOVER_ASK_FLAG)
    _ledger(session_id, "rollover_self_sealed", age_s=int(age), used_pct=used_pct)
    return _rollover_step(session_id, cwd, transcript, used_pct)


def _shadow_rollover(session_id: str, cwd: str, transcript_path: str, used_pct, tier: str) -> bool:
    """P3 SHADOW (vault/specs/interactive-context-rollover.md): record what a fresh-epoch
    rollover WOULD do at this crossing -- capsule, completeness, safe-to-forget, break-even.
    Destroys nothing and changes no reply. Detached so a starved git never eats this hook's
    critical 20 s budget. pythonw.exe has no console: no window, no escapes written to the
    Owner's terminal (the conhost --headless incident). Kill switch CPP_ROLLOVER_SHADOW=off.
    Never raises."""
    if (os.environ.get("CPP_ROLLOVER_SHADOW") or "").lower() == "off":
        return False
    try:
        import subprocess
        tool = _rollover_tool()
        pyw = Path(sys.executable).with_name("pythonw.exe")
        if not tool.is_file() or not pyw.is_file():
            _ledger(session_id, "rollover_shadow_skipped", tier=tier,
                    why="rollover.py or pythonw.exe absent")
            return False
        argv = [str(pyw), str(tool), "shadow", "--session", session_id, "--cwd", cwd or os.getcwd(),
                "--tier", tier, "--used-pct", str(used_pct)]
        if transcript_path:
            argv += ["--transcript", transcript_path]
        base = 0x00000008 | 0x00000200          # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        for flags in (base | 0x01000000, base):  # try CREATE_BREAKAWAY_FROM_JOB first
            try:
                subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
                _ledger(session_id, "rollover_shadow_spawned", tier=tier, used_pct=used_pct,
                        breakaway=bool(flags & 0x01000000))
                return True
            except OSError:
                continue
        _ledger(session_id, "rollover_shadow_skipped", tier=tier, why="spawn refused")
    except Exception:
        pass
    return False


# ------------------------------------------------- economic rollover trigger
# Spec vault/specs/economic-rollover-trigger.md. Measured 2026-10-02: active rollover was
# asked only at the 45 % wall (~450k of 1M), and the break-even decider ran once in shadow
# without a start head, so 110 of 126 decisions read "worth it, but not at a work boundary".
# Here: record the session's start head, evaluate once per commit above the floor (detached,
# tools/rollover_econ.py), and ask for /kclear when that evaluation says the crossing pays at
# the current head. The gate in _rollover_step stays the only authority over /clear.

def _econ_enabled() -> bool:
    return (_rollover_active() and (os.environ.get("CPP_ROLLOVER_ECONOMIC") or "")
            .strip().lower() not in ("0", "off", "false"))


def _econ_floor() -> float:
    try:
        return float(os.environ.get("CPP_ROLLOVER_ECON_PCT") or ROLLOVER_ECON_PCT_DEFAULT)
    except ValueError:
        return ROLLOVER_ECON_PCT_DEFAULT


def _econ_state(session_id: str) -> dict:
    p = Path(tempfile.gettempdir()) / ROLLOVER_ECON_STATE.format(session_id=session_id)
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
        return st if isinstance(st, dict) else {}
    except Exception:
        return {}


def _econ_save(session_id: str, st: dict) -> None:
    p = Path(tempfile.gettempdir()) / ROLLOVER_ECON_STATE.format(session_id=session_id)
    try:
        p.write_text(json.dumps(st), encoding="utf-8")
    except Exception:
        pass


def _git_head(cwd: str):
    """HEAD sha read from the .git files, no process: this runs on every Stop above the floor,
    and a git spawn on a starved host is what eats a hook's budget. Worktrees (a `.git` file
    naming the gitdir, refs in `commondir`) and packed refs are followed. None when unknown."""
    try:
        start = Path(cwd or os.getcwd()).resolve()
        gitdir = None
        for d in (start, *start.parents):
            g = d / ".git"
            if g.is_dir():
                gitdir = g
                break
            if g.is_file():
                line = g.read_text(encoding="utf-8").strip()
                if line.startswith("gitdir:"):
                    gitdir = (d / line[7:].strip()).resolve()
                break
        if gitdir is None:
            return None
        head = (gitdir / "HEAD").read_text(encoding="utf-8").strip()
        if not head.startswith("ref:"):
            return head or None
        ref = head[4:].strip()
        common = gitdir
        cd = gitdir / "commondir"
        if cd.is_file():
            common = (gitdir / cd.read_text(encoding="utf-8").strip()).resolve()
        for base in (gitdir, common):
            rf = base / ref
            if rf.is_file():
                return rf.read_text(encoding="utf-8").strip() or None
        packed = common / "packed-refs"
        if packed.is_file():
            for ln in packed.read_text(encoding="utf-8").splitlines():
                parts = ln.split()
                if len(parts) == 2 and parts[1] == ref:
                    return parts[0]
    except Exception:
        return None
    return None


def _econ_decision(session_id: str) -> dict:
    """The decision tools/rollover_econ.py wrote, or {}. Same path spelling as its
    decision_path(): CPP_ROLLOVER_STATE_DIR or ~/.claude/state/rollover, then decisions/."""
    base = Path(os.environ.get("CPP_ROLLOVER_STATE_DIR")
                or (Path.home() / ".claude" / "state" / "rollover"))
    try:
        d = json.loads((base / "decisions" / f"{session_id}.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _econ_spawn(session_id: str, cwd: str, transcript_path: str, used_pct, start_head: str) -> bool:
    """Detached tools/rollover_econ.py, same spawn discipline as _shadow_rollover."""
    try:
        import subprocess
        tool = _rollover_tool().with_name("rollover_econ.py")
        pyw = Path(sys.executable).with_name("pythonw.exe")
        if not tool.is_file() or not pyw.is_file():
            _ledger(session_id, "rollover_econ_skipped", why="rollover_econ.py or pythonw.exe absent")
            return False
        argv = [str(pyw), str(tool), "--session", session_id, "--cwd", cwd or os.getcwd(),
                "--used-pct", str(used_pct), "--start-head", start_head]
        if transcript_path:
            argv += ["--transcript", transcript_path]
        base = 0x00000008 | 0x00000200
        for flags in (base | 0x01000000, base):
            try:
                subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
                return True
            except OSError:
                continue
    except Exception:
        pass
    return False


_MISSION_UNKNOWN = {"mission_id": None, "epoch": None, "unknown": True}


def _mission_for_session(session_id: str) -> dict | None:
    """{"mission_id", "epoch"} when this session is a mission worker, else None.

    A worker is recognised by the record's `owner.session_id` OR -- before the supervisor has
    acknowledged or adopted it -- by the pending launch it came from (`pending.bg_id`, the host
    id that prefixes its session id). Measured 2026-12-10, m-d42e24d16091 epoch 2: the record
    read `owner: null` for minutes after the launch, the marker is absent by design, so this hook
    took the worker for an ordinary pane, ran the kclear -> /clear rollover ritual, and the
    worker ended its first turn typing `/clear` with no work done. An unreadable state dir is
    _MISSION_UNKNOWN (refusing a rollover offer costs nothing)."""
    if not session_id:
        return None
    try:
        for p in Path(mk_state_dir()).glob("gsd-mission-*.json"):
            try:
                m = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(m, dict):
                continue
            if (m.get("owner") or {}).get("session_id") == session_id:
                return {"mission_id": m.get("mission_id"), "epoch": m.get("epoch")}
            pend = m.get("pending") or {}
            bg = str(pend.get("bg_id") or "")
            if pend.get("kind") == "worker_start" and len(bg) >= 8 and session_id.startswith(bg):
                return {"mission_id": m.get("mission_id"), "epoch": pend.get("epoch") or m.get("epoch")}
    except Exception:
        return dict(_MISSION_UNKNOWN)
    return None


def _mission_owner(session_id: str) -> bool:
    """True when this session is a mission worker (see _mission_for_session). A Ralph worker
    launched by `claude --bg` carries no autorun marker -- measured 2026-10-02, session 4ec01521
    owning mission m-129ddae5ccf3 (mode ralph) -- so the marker check alone let the economic
    trigger reach it. Unknown (unreadable dir) counts as owner: refusing an offer costs nothing."""
    return _mission_for_session(session_id) is not None


def _econ_rollover(session_id: str, cwd: str, transcript_path: str, used_pct) -> dict | None:
    """One Stop of the economic trigger. Returns the /kclear block, or None. Never raises.
    Mission ownership is checked only before a spawn or an ask -- rare events -- not per Stop."""
    try:
        if not _econ_enabled() or _flag_exists(session_id, ROLLOVER_ASK_FLAG):
            return None
        if (_read_autorun_marker(session_id) or {}).get("mission_id"):
            return None                      # mission workers rotate under gsd_epoch
        head = _git_head(cwd)
        if not head:
            return None
        st = _econ_state(session_id)
        if not st.get("start_head"):
            st.update(start_head=head, eval_head=head)
            _econ_save(session_id, st)
            return None
        if used_pct is None or float(used_pct) < _econ_floor() or head == st.get("declined_head"):
            return None
        if head == st.get("asked_head"):
            # 2026-11-06 block loop (Owner-approved fix): between the econ floor and THRESHOLD_REARM_PCT
            # the rearm clears ROLLOVER_ASK_FLAG on every Stop, so the same head was re-asked each turn
            # (10x observed). One ask per head; a new commit re-asks.
            return None
        dec = _econ_decision(session_id)
        if head != st.get("eval_head") or (dec.get("head") == head and
                                           (dec.get("decision") or {}).get("would_rollover") is True):
            if _mission_owner(session_id):
                return None                  # Ralph worker without a marker: Owner's run, untouched
        if dec.get("head") == head and (dec.get("decision") or {}).get("would_rollover") is True:
            st.update(asked_head=head, eval_head=head)   # a withdrawal declines THIS head
            _econ_save(session_id, st)
            _set_flag(session_id, ROLLOVER_ASK_FLAG)
            _set_flag(session_id, ROLLOVER_ECON_FLAG)
            d = dec["decision"]
            _ledger(session_id, "rollover_kclear_asked", used_pct=used_pct, route="economic",
                    head=head, resident=d.get("resident"), breakeven_calls=d.get("breakeven_calls"))
            return {"decision": "block", "reason": (
                f"ROLLOVER PAYS NOW — {used_pct}% used, ~{(d.get('resident') or 0) // 1000}k "
                f"tokens resident, of which ~{(d.get('growth_above_fresh') or 0) // 1000}k is "
                "history a fresh session would not re-read on every call (break-even "
                f"{d.get('breakeven_calls')} calls). A commit has just landed, so this is a "
                "work boundary. Seal the capsule YOURSELF in your next response: invoke the "
                "`kclear` skill (Skill tool) and follow it -- it prints a [capsule] verdict. "
                "ONLY if the verdict is SAFE_TO_FORGET is `/clear` requested on the next Stop; "
                "if the capsule is refused nothing is cleared and you keep working.")}
        if head != st.get("eval_head"):
            st["eval_head"] = head
            _econ_save(session_id, st)
            spawned = _econ_spawn(session_id, cwd, transcript_path, used_pct, st["start_head"])
            _ledger(session_id, "rollover_econ_evaluating", used_pct=used_pct, head=head,
                    spawned=spawned)
    except Exception:
        return None
    return None


def _spawn_daemon() -> bool:
    """Spawn the SendKeys daemon detached (Owner PASO 3, 2026-05-20).
    Belt+suspenders: watchdog drops the trigger flag AND launches the
    consumer immediately, instead of waiting for the next Stop to spawn it
    via the separate auto-compact-stop-launcher.ps1 hook. Daemon enforces
    its own single-flight; duplicate spawn is a no-op. Returns True on
    successful Popen, False on any failure (fail-open).
    """
    try:
        import subprocess
        daemon = Path.home() / ".claude" / "hooks" / "auto-compact-sendkeys-daemon.ps1"
        if not daemon.is_file():
            return False
        # Empirical fix (2026-05-20): a direct subprocess.Popen with
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        # from inside this Python Stop hook silently NO-OPS in the
        # chained-detach context (no log file, trigger flag never consumed).
        # Verified by manual powershell spawn of the same command which DOES
        # work. Vaccine: use the textbook Windows fire-and-forget pattern
        # `cmd.exe /c start "" /B powershell ...`. The intermediate cmd exits
        # immediately; the started powershell survives independently.
        CREATE_NO_WINDOW = 0x08000000
        subprocess.Popen(
            ["cmd.exe", "/c", "start", "", "/B",
             "powershell.exe", "-NoProfile", "-WindowStyle", "Hidden",
             "-ExecutionPolicy", "Bypass", "-File", str(daemon)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Auto-Reset Orchestrator overlay (M4, 2026-06-04, BL-AUTO-RESET-001)
#   Runs the multi-proxy context_monitor (RAM via ram_guard + active-jsonl
#   bytes + turn count) BEFORE the legacy context_pct tiers. On COMPACT/
#   KCLEAR it SAVES structured work_state (task + last_commit + last_file +
#   pending) and emits a resume-injectable advisory -- strictly richer than
#   the plain context_pct advisory, so it supersedes it. The RAM probe spawns
#   PowerShell, so it is THROTTLED (every ORCH_THROTTLE_S); between checks the
#   legacy context_pct tiers still run every Stop. Fail-open: any error falls
#   through to the legacy path. _TEST_ORCH_STATE forces a state (hermetic E2E).
# ---------------------------------------------------------------------------
ORCH_THROTTLE_S = 180
ORCH_THROTTLE_FLAG = "claude-orch-{session_id}.ts"
# No-nag (2026-06-05): emit the auto-reset advisory ONCE per session, like the
# legacy tier-2 ADVISORY_FLAG. The 180s throttle still bounds the RAM probe.
ORCH_ADVISORY_FLAG = "claude-orch-adv-{session_id}.flag"


def _now_ts() -> float:
    return _dt.datetime.now(_dt.timezone.utc).timestamp()


def _orch_throttled(session_id: str) -> bool:
    flag = Path(tempfile.gettempdir()) / ORCH_THROTTLE_FLAG.format(
        session_id=session_id)
    try:
        return (_now_ts() - float(flag.read_text())) < ORCH_THROTTLE_S
    except Exception:
        return False


def _orch_stamp(session_id: str) -> None:
    flag = Path(tempfile.gettempdir()) / ORCH_THROTTLE_FLAG.format(
        session_id=session_id)
    try:
        flag.write_text(str(_now_ts()), encoding="utf-8")
    except Exception:
        pass


def _orchestrator_overlay(event: dict) -> dict | None:
    """Return a Stop {systemMessage: advisory} dict when the orchestrator
    fires, else None (fall through to the legacy context_pct tiers). Never
    raises.

    Softened 2026-06-05 (BL-AUTO-RESET): non-blocking + once-per-session.
    Previously returned decision:block, which the harness renders as a "Stop
    hook error" and which re-invokes the model every throttle window. Now it
    surfaces a single non-blocking systemMessage; the Owner runs /kclear or
    /compact at will. The work-state is still saved (accurate resume)."""
    session_id = event.get("session_id")
    if not session_id:
        return None
    cwd = event.get("cwd") or os.getcwd()
    forced = os.environ.get("_TEST_ORCH_STATE")

    # GUARDS BEFORE THE IMPORT (2026-09-19). They used to sit BELOW it, so a
    # throttled or already-advised Stop still paid `sys.path.insert` plus the
    # auto_reset_orchestrator import chain -- work standing in front of its own
    # guard, on every Stop, forever, including long after the once-per-session
    # advisory had fired. Measured from logs/context-watchdog.log across 256
    # real rows (synthetic gsdac-/gsdlr- drivers and the 09-16..09-18 dark
    # window excluded): ordinary `pass` Stops ran a median 1,555 ms against
    # `block`'s 233 ms, 92 of them multi-second with no crossing to justify the
    # cost. Hoisting cannot change WHEN the overlay fires: `forced` still
    # bypasses both guards, the stamp still precedes orchestrate(), and an
    # import failure still returns None without stamping. It only stops the
    # import from running when the answer is already None. Line 854 was the
    # file's only `sys.path.insert(0, ROOT)` and 855 its only `from modules.`
    # import, so skipping them removes no dependency for later code.
    # Pinned by tools/test_context_watchdog_overlay_guard.py (count-based: it
    # asserts on sys.modules, never on a clock, so it is valid on a host with
    # no memory headroom).
    if not forced:
        if _orch_throttled(session_id):
            return None
        # No-nag: emit the advisory ONCE per session, not every window.
        if _flag_exists(session_id, ORCH_ADVISORY_FLAG):
            return None

    try:
        sys.path.insert(0, str(ROOT))
        from modules.cpc_os.auto_reset_orchestrator import orchestrate
    except Exception:
        return None

    try:
        if forced:
            def _assess(_c, _s):
                return {"state": forced, "tripped": ["_TEST_ORCH_STATE"],
                        "signals": {}}
            result = orchestrate(cwd, session_id, assess_fn=_assess)
        else:
            _orch_stamp(session_id)
            result = orchestrate(cwd, session_id)
    except Exception:
        return None

    if result.get("action") in ("compact", "kclear"):
        if not forced:
            _set_flag(session_id, ORCH_ADVISORY_FLAG)
        # Non-blocking advisory. Stop schema accepts `systemMessage` (NOT
        # hookSpecificOutput.additionalContext -- that is gated to
        # UPS/PostToolUse; verified hook-dispatcher.js:275). systemMessage
        # surfaces the advisory to the Owner WITHOUT blocking the stop, WITHOUT
        # the "Stop hook error" framing, and WITHOUT re-invoking the model.
        return {"systemMessage": result["advisory"]}
    return None


# Same test-only redirect as CTXWD_SNAPSHOT_LEDGER: a suite's fake judgements must not
# advance the live heartbeat, which is the evidence that this guard ran at all.
HEARTBEAT_LOG = Path(os.environ.get("CTXWD_HEARTBEAT_LOG") or (Path.home() / ".claude" / "logs" / "context-watchdog.log"))
_LAST = {}


def _heartbeat(session_id, outcome: str, ms: float) -> None:
    """One line per JUDGEMENT, not per block. Never raises.

    WHY THIS EXISTS. Before it, this hook wrote nothing anywhere -- no log, no
    counter, no state file it did not also consume. So "did the auto-compact
    chain run?" was unanswerable from outside, which is the same observable as
    "it ran and decided not to fire" AND the same observable as "the dispatcher
    killed it at its timeout and discarded its stdout". Three states, one
    appearance, and the third is the one that silently cancels a multi-hour
    unattended run (rules/guard-event-reachability.md).

    MEASURED 2026-09-16, and this is why the line is worth its cost: a real
    tier-2 crossing takes a median 4026 ms (3987 / 4026 / 4635) of a 6000 ms
    budget -- 67% -- with the daemon spawn EXCLUDED and the host at a
    comparatively idle 2781 MB free. This dispatcher's own notes record hooks
    with 4x headroom dying under Stop-chain fan-out; this one has 1.5x. When it
    loses that race the compaction simply does not happen, and without this line
    nothing anywhere says so.

    Records EVERY outcome so a run of `pass` lines with no `block` at a known
    crossing is itself readable evidence, and so a gap in the timestamps names
    the turns where the hook never reported at all.
    """
    try:
        import datetime
        HEARTBEAT_LOG.parent.mkdir(parents=True, exist_ok=True)
        pct = _LAST.get("used_pct")
        with open(HEARTBEAT_LOG, "a", encoding="utf-8") as fh:
            fh.write(
                f"{datetime.datetime.now(datetime.timezone.utc).isoformat()}"
                f" session={session_id}"
                f" used_pct={'?' if pct is None else f'{pct:.1f}'}"
                f" outcome={outcome}"
                f" ms={ms:.0f}\n"
            )
    except Exception:
        pass


def run(event: dict) -> dict:
    """Heartbeat wrapper. The judgement itself is `_run_inner`.

    A wrapper rather than a line at each exit because `_run_inner` returns from
    eight places and the ones that matter most are the early ones -- a missing
    session id, absent metrics, a non-numeric percentage. Those are exactly the
    silent no-ops that need to be visible, and they are exactly the ones a
    hand-placed log line gets left out of.
    """
    import time as _time
    t0 = _time.perf_counter()
    _LAST.clear()
    outcome = "error"
    try:
        out = _run_inner(event) or {}
        # An armed run does not let the auto-reset advisory take its Stop, so
        # the advisory is carried here instead and surfaced only when the
        # continuation path had nothing to return. A crossing or a resume
        # outranks it; silence does not. `_LAST` was cleared above, so this
        # cannot leak between invocations.
        if not out:
            out = _LAST.get("overlay") or {}
        outcome = out.get("decision") or "pass"
        return out
    finally:
        _heartbeat(event.get("session_id"), outcome,
                   (_time.perf_counter() - t0) * 1000.0)


def _run_inner(event: dict) -> dict:
    session_id = event.get("session_id")
    if not session_id:
        return {}

    # Auto-Reset Orchestrator overlay (M4): multi-proxy RAM/jsonl/turns check
    # that saves work_state + emits a resume-injectable advisory. Throttled +
    # fail-open.
    #
    # For an ORDINARY session it still supersedes the plain context_pct
    # advisory and returns here -- it says strictly more, and that is the
    # behaviour V-OVLY-UNARMED-SHORT-CIRCUITS pins.
    #
    # For an ARMED run it must not. Everything the run depends on lives BELOW
    # this point: the used_pct stamp, the endpoint refresh, the resume
    # confirmation, the rearm, the post-compaction resume, the snapshot and
    # the crossing. Returning here costs the run that whole Stop -- and since
    # the overlay fires on CONTEXT PRESSURE, the single Stop it takes is the
    # one most likely to be carrying a crossing. Measured 2026-09-20 on
    # session 37cfb187: `used_pct=?` in the heartbeat is this return, and the
    # line above it is the last reading the run ever got.
    #
    # So the advisory is layered on rather than swapped in: stashed here, and
    # surfaced by `run()` only when the continuation path produced nothing of
    # its own. Fail-open is preserved -- an overlay that raises leaves the
    # continuation path exactly as it was.
    # Pinned by tools/test_watchdog_overlay_precedence.py (both poles).
    #
    # Called BELOW the rollover step since 2026-10-06 (e0332e3a): run first, the overlay's
    # multi-second orchestrate() took the first Stop after a manual /kclear, the dispatcher
    # killed the hook at 20 s, and /clear was never typed. A pending crossing costs one stat
    # and outranks an advisory; the overlay keeps every other Stop exactly as before.
    # Pinned by V-ROLLACT-SELF-CROSSES-AHEAD-OF-OVERLAY.
    def _overlay_first():
        try:
            overlay = _orchestrator_overlay(event)
            if overlay:
                if not _read_autorun_marker(session_id):
                    return overlay
                _LAST["overlay"] = overlay
        except Exception:
            pass
        return None

    # Empirical-test override (Owner DONE-gate 6a, 2026-05-20):
    # `_TEST_CONTEXT_PCT=<n>` forces a used_pct value so a synthetic Stop
    # payload can exercise the full Tier-2 chain end-to-end without needing
    # a live session to be near 70%. Bypasses the /tmp metrics file.
    test_pct = os.environ.get("_TEST_CONTEXT_PCT")
    if test_pct:
        try:
            forced = float(test_pct)
            metrics = {
                "used_pct": forced,
                "remaining_percentage": max(0.0, 100.0 - forced),
                "tokens_used": None,
                "tokens_total": None,
            }
        except ValueError:
            metrics = _read_metrics(session_id)
    else:
        metrics = _read_metrics(session_id)
    if not metrics:
        return _overlay_first() or {}

    used_pct = metrics.get("used_pct")
    if not isinstance(used_pct, (int, float)):
        return _overlay_first() or {}
    # Stashed for the heartbeat. Without the percentage the line can say the
    # hook ran and not whether it SHOULD have fired, which is half an answer:
    # a `pass` at 74% and a `pass` at 12% are different facts about this chain.
    _LAST["used_pct"] = float(used_pct)

    # C2: an autonomous run's endpoint is refreshed on EVERY Stop, from this
    # hook's own env, so the stall sweep (which runs outside the session) and a
    # replaced worker always resolve the session's CURRENT terminal.
    if _read_autorun_marker(session_id):
        _route_for(session_id)

    # Rearm (spec gsd-autonomous-autocompact.md, gap B). MUST run before the
    # snapshot-threshold return below: a post-compaction reading is by
    # definition under that floor, so a rearm placed after it could never fire
    # and tier 2 would stay debounced for the rest of the session, which is
    # exactly the single-cycle behaviour this closes.
    # Gap 1 (spec gsd-long-run-v2.md): an Enter that was pressed is not a
    # resume that happened. Confirm it from the transcript, once per cycle.
    # Placed before every early return: the resumed turn's Stop may land at
    # any context level.
    if _flag_exists(session_id, RESUME_DONE_FLAG) \
            and not _flag_exists(session_id, RESUME_CONFIRMED_FLAG):
        _confirm_resume(session_id, event)

    # ACTIVE ROLLOVER, step 2. The wall asked for `/kclear` on an earlier Stop; every Stop
    # after it asks rollover.py whether the capsule that /kclear sealed licenses a `/clear`.
    # Ahead of the threshold logic on purpose: whether a capsule covers this session does
    # not depend on the current reading, and after a seal the reading has not moved anyway.
    if _rollover_active() and _flag_exists(session_id, ROLLOVER_ASK_FLAG):
        reply = _rollover_step(session_id, event.get("cwd") or os.getcwd(),
                               event.get("transcript_path") or "", used_pct)
        if reply is not None:
            return reply
    elif _rollover_active():
        # Step 2 for a capsule sealed without the wall asking (a manual or breaker /kclear).
        # Must sit ahead of the rearm below, which clears ASK/CLEAR at a low reading.
        reply = _self_sealed_step(session_id, event.get("cwd") or os.getcwd(),
                                  event.get("transcript_path") or "", used_pct)
        if reply is not None:
            return reply

    # A `/clear` is being typed for this cycle: stay quiet, or a block here re-opens the turn and
    # the inbox daemon withdraws the line it was about to type (ROLLOVER_INFLIGHT_FLAG). Bounded by
    # the daemon's own delivery window, so a /clear that never lands cannot mute the wall forever.
    if _rollover_active() and _clear_in_flight(session_id):
        _ledger(session_id, "rollover_stop_quiet_inflight", used_pct=used_pct)
        return {}

    early = _overlay_first()
    if early:
        _LAST.pop("used_pct", None)   # heartbeat as before the move: legacy path never reached
        return early

    snap_pct, adv_pct, rearm_pct = _thresholds(session_id)
    if used_pct < rearm_pct:
        _clear_flag(session_id, ADVISORY_FLAG)
        # A new cycle: the rollover chain re-arms with it, or one crossing per session
        # would be the most this could ever do.
        for _rf in (ROLLOVER_ASK_FLAG, ROLLOVER_CLEAR_FLAG, ROLLOVER_WAIT_FLAG, ROLLOVER_INFLIGHT_FLAG):
            _clear_flag(session_id, _rf)

        # Post-compaction resume (gap C). Same low-context window as the rearm,
        # and it must sit here for the same reason: below the snapshot floor.
        # Gated on a marker the Owner's launcher wrote, so an ordinary session
        # never enters this branch at all.
        if not _flag_exists(session_id, RESUME_DONE_FLAG):
            marker = _read_autorun_marker(session_id)
            # A mission worker is a background process with no terminal to type into,
            # and a native (safety-net) compaction continues its turn by itself; the
            # keystroke resume path is for interactive panes only.
            if marker and not marker.get("mission_id"):
                if not _flag_exists(session_id, RESUME_ARMED_FLAG):
                    # C1 (spec exact-target-continuation.md): a low reading is
                    # not a compaction -- a restarted session reads ~17% too.
                    # Only a transcript boundary newer than this cycle licenses
                    # a resume, and "could not observe" refuses.
                    observed = _observe_compaction(session_id, marker, event)
                    if observed.get("state") != "observed":
                        return {}
                    return _request_resume(session_id, marker, observed)
                # The turn that carried the line has ended: dispatch it. Marked
                # done FIRST -- a failure past this point must not leave the
                # branch re-entrant, or every later Stop dispatches again.
                # C4: through the one door, to this session's own terminal or
                # to nobody; `resume_dispatched` now names the route taken.
                _set_flag(session_id, RESUME_DONE_FLAG)
                route = _dispatch_continuation(
                    session_id, "resume",
                    transcript=event.get("transcript_path") or "",
                    cwd=event.get("cwd") or os.getcwd(), used_pct=used_pct,
                    cid=f"{session_id}:resume:{marker.get('cycles')}",
                    expect_line=marker.get("resume_command"))
                _ledger(session_id, "resume_dispatched",
                        command=marker.get("resume_command"), route=route.get("route"),
                        why=route.get("why"))
                return {}

    # Economic rollover (spec economic-rollover-trigger.md): below the wall, cross when it
    # pays at a commit boundary. Ahead of the snapshot return because its floor (20 %) is
    # under the snapshot tier (40 %); it never acts at the wall, where ASK is already set.
    econ = (_econ_rollover(session_id, event.get("cwd") or os.getcwd(),
                           event.get("transcript_path") or "", used_pct)
            if used_pct < adv_pct else None)   # at the wall, the wall path owns the crossing
    if econ:
        return econ

    if used_pct < snap_pct:
        return {}

    try:
        atomic_write = _import_atomic_write()
    except Exception:
        return {}

    transcript_path = event.get("transcript_path") or ""
    cwd = event.get("cwd") or os.getcwd()

    # Tier 1 (>= 60%) — snapshot, once per session
    if not _flag_exists(session_id, SNAPSHOT_FLAG):
        try:
            atomic_write.atomic_append_jsonl(LEDGER_PATH, _ledger_row(session_id, metrics, transcript_path, cwd, "snapshot"))
            _append_progress_md(atomic_write, session_id, used_pct, metrics.get("remaining_percentage"), cwd, transcript_path)
            _set_flag(session_id, SNAPSHOT_FLAG)
        except Exception:
            pass
        # Mission workers rotate under gsd_epoch; only ordinary sessions are observed here.
        if not (_read_autorun_marker(session_id) or {}).get("mission_id"):
            _shadow_rollover(session_id, cwd, transcript_path, used_pct, "tier1")

    # Tier 2 (>= 70%) — kclear-equivalent + zero-keystroke compact dispatch
    if used_pct >= adv_pct and not _flag_exists(session_id, ADVISORY_FLAG):
        try:
            atomic_write.atomic_append_jsonl(LEDGER_PATH, _ledger_row(session_id, metrics, transcript_path, cwd, "advisory"))
            _set_flag(session_id, ADVISORY_FLAG)
            # A new compaction cycle begins: re-arm the resume machine, or the
            # run resumes once and every later crossing leaves it stranded.
            _clear_flag(session_id, RESUME_ARMED_FLAG)
            _clear_flag(session_id, RESUME_DONE_FLAG)
            _clear_flag(session_id, RESUME_CONFIRMED_FLAG)
        except Exception:
            pass

        crossing_marker = _read_autorun_marker(session_id)
        if not (crossing_marker or {}).get("mission_id"):
            # A Ralph worker has no marker: recognise it from the mission record (owner or the
            # pending launch) so it gets the mission hand-off, never the interactive rollover.
            found = _mission_for_session(session_id)
            if found and found.get("mission_id"):
                crossing_marker = {**(crossing_marker or {}), **found}
        if crossing_marker:
            _ledger(session_id, "crossing", used_pct=used_pct,
                    cycles=crossing_marker.get("cycles"))

        # MISSION WORKER (spec mission-continuity.md, Owner decision 2026-09-23): a worker
        # launched by tools/gsd_mission.py does not compact at its wall -- it hands off
        # and a FRESH process continues, which is what frees the RAM. No /compact line
        # is requested and no keystroke is dispatched; the out-of-band supervisor starts
        # the successor once this turn has ended. The vault checkpoint is still written.
        if crossing_marker and crossing_marker.get("mission_id"):
            # Already asked MID-TURN by hooks/mission_wall.js for this epoch: asking again
            # here would `block` the Stop, i.e. keep the turn from ending after the worker
            # has handed off -- and a turn that cannot end is a relay that cannot happen
            # (measured W8: both witnesses fired, 00:32:00 and 00:33:21, the worker stayed busy).
            wall_flag = Path(mk_state_dir()) / (f"mission-wall-{session_id}-e"
                                                f"{crossing_marker.get('epoch')}.flag")
            if wall_flag.exists():
                _ledger(session_id, "handoff_already_asked", used_pct=used_pct,
                        mission_id=crossing_marker.get("mission_id"))
                return {}
            try:
                _kclear_equivalent(atomic_write, session_id, used_pct, cwd, transcript_path)
            except Exception:
                pass
            mission = _load_tool("gsd_mission")
            instruction = (mission.handoff_instruction(crossing_marker, used_pct)
                           if mission is not None else
                           f"CONTEXT WALL — {used_pct}% used. Finish and commit the step in "
                           "progress, then end your response; a fresh session continues.")
            _ledger(session_id, "handoff_asked", used_pct=used_pct,
                    mission_id=crossing_marker.get("mission_id"),
                    epoch=crossing_marker.get("epoch"))
            return {"decision": "block", "reason": instruction}

        # 1. Save vault BEFORE compact (Owner 2a: save then free).
        kclear_paths = _kclear_equivalent(atomic_write, session_id, used_pct,
                                          cwd, transcript_path)
        # 1b. P3 shadow: what a fresh epoch would do here instead of /compact. Recorded only.
        _shadow_rollover(session_id, cwd, transcript_path, used_pct, "tier2")
        # 2. Empirical-evidence telemetry (Owner DONE-gate 6a).
        tel_path = _dump_telemetry(atomic_write, session_id, used_pct, cwd,
                                   transcript_path, kclear_paths)
        # 3a. ACTIVE ROLLOVER (P3, Owner 2026-09-28, ON by default; CPP_ROLLOVER_ACTIVE=0
        #     disables). A long goal should not need a long context: instead of compacting
        #     lossily in place, seal a capsule and cross into a fresh session. Only the ASK
        #     happens here -- `/clear` is never requested until rollover.py has judged the
        #     capsule that /kclear actually sealed (step 2 above). If that judgement never
        #     comes, step 2 hands the crossing back to /compact, so this can only ever be
        #     as good as the old path or better, never worse.
        if _rollover_active():
            _set_flag(session_id, ROLLOVER_ASK_FLAG)
            # /kclear is work the MODEL can do itself (a skill + session_checkpoint.py), so it
            # is never a keystroke. Measured 2026-09-29 (TUA-X, session 1a73990c): asked for a
            # trailing `/kclear` line, the terminal-inbox route had no owning extension, the
            # request was refused, and the line sat in the chat doing nothing across three
            # walls -- while invoking the kclear skill directly sealed SAFE_TO_FORGET at once.
            # Only `/clear` (a built-in, step 2) still needs the terminal.
            _ledger(session_id, "rollover_kclear_asked", used_pct=used_pct, route="self")
            return {"decision": "block", "reason": (
                f"CONTEXT THRESHOLD CROSSED — {used_pct}% used (>= {adv_pct:g}%). "
                f"Pre-reset vault checkpoint WRITTEN: handoff={kclear_paths.get('handoff')}; "
                f"telemetry={tel_path}. ACTIVE ROLLOVER is on: this session crosses into a "
                "fresh one instead of compacting in place, so the goal stops paying rent on "
                "a long context. "
                "Seal the capsule YOURSELF in your next response: invoke the `kclear` skill "
                "(Skill tool) and follow it -- it runs session_checkpoint.py and prints a "
                "[capsule] verdict. Do NOT end on a trailing `/kclear` line: nothing types it "
                "for you. ONLY if the verdict is SAFE_TO_FORGET is `/clear` requested on the "
                "next Stop; if the capsule is refused nothing is cleared, you are told why, and "
                "you keep working. vault/progress.md remains the anchor either way."
            )}

        # 3b. Compact dispatch (C4, spec exact-target-continuation.md). The
        #    transport waits for this turn to end, reads the model's own
        #    trailing `/compact ...` line, and submits it into THIS session's
        #    Orca terminal. No exact route -> manual, never the focused window.
        compact_route = _dispatch_continuation(
            session_id, "compact", transcript=transcript_path, cwd=cwd,
            used_pct=used_pct, cid=f"{session_id}:compact:{int(_now_ts())}",
            expect_prefix="/compact")

        # Autonomous-run awareness (spec gsd-autonomous-autocompact.md, gap C).
        # Without a marker this is the empty string and the message below is
        # byte-identical to what it has always been -- the negative control the
        # gate pins, so an ordinary session cannot be changed by this clause.
        resume_clause = _resume_clause(_read_autorun_marker(session_id))

        message = (
            f"CONTEXT THRESHOLD CROSSED — {used_pct}% used (>= {adv_pct:g}%). "
            f"Pre-compact vault checkpoint WRITTEN by tier-2 kclear-equivalent: "
            f"handoff={kclear_paths.get('handoff')}; "
            f"lessons={kclear_paths.get('lessons')}; "
            f"insights={kclear_paths.get('insights')}; "
            f"telemetry={tel_path}. "
            + _route_sentence(compact_route, "your trailing `/compact ...` line") + " "
            "End your next response with a SINGLE trailing line — exactly "
            "`/compact focus on <5-12 word current-task summary>` — no preface, "
            "no markdown. Per BL-0003 the model itself cannot auto-dispatch the "
            "slash command; emitting the pre-filled line is the model's "
            "contribution to the chain. vault/progress.md remains the resume "
            "anchor if compact is interrupted." + resume_clause
        )
        # decision="block" + reason re-invokes the model with reason as injected
        # context — the BL-0033 mechanism; Stop schema forbids
        # hookSpecificOutput.additionalContext here.
        return {
            "decision": "block",
            "reason": message,
        }

    return {}


def main() -> int:
    try:
        raw = sys.stdin.read()
        event = json.loads(raw) if raw.strip() else {}
    except Exception:
        event = {}
    try:
        out = run(event) or {}
    except Exception:
        out = {}
    try:
        sys.stdout.write(json.dumps(out))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
