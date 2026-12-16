#!/usr/bin/env python
"""gsd_epoch -- turn continuation is not context rotation (spec vault/specs/parent-context-epoch-rotation.md).

A mission (tools/gsd_mission.py) is carried by `claude --bg` workers. Until 2026-09-28 every turn a
worker ENDED was answered by a FRESH worker: 444 of 499 launches in 43 missions were "owner's turn
ended without completion" and exactly one was the context wall. Each fresh worker pays the startup
floor again (measured: 186,856 tokens resident at call #1, written as a 1-hour cache entry) and
forgets everything it was doing, and none of those launches said WHY it happened -- so a turn end
and a context rotation were indistinguishable in every record.

This module owns the layer between a mission and its turns:

  * CAUSES -- why a worker turn was started. Every launch carries one; UNKNOWN is an answer.
  * decide_turn_end -- when a worker's turn ends and work remains: CONTINUE the same session
    (`claude --bg --resume <id>`, same context epoch), ROTATE to a fresh session (new context
    epoch), or HOLD (children still running, a continuation still in flight).
  * continue_worker -- the same-session continuation effect. Host semantics verified 2026-09-28
    (probe 7a42f96f): after `claude stop`, `claude --bg --resume <sid> "<prompt>"` WITH NO OTHER
    FLAGS wakes the same session id, same transcript, context preserved. With flags the host
    starts a COPY under a new id ("keeps its own saved options, so the flags you passed started
    a copy") -- a copy is a second worker, so it is refused and stopped.
  * child_work -- the background-task barrier (G6): a worker is not stopped while a background
    command or agent it launched has not reported, or while a reported result sits unconsumed.
  * identity_check -- a session that starts as a mission worker must be where the mission is (S7).
  * epochs / census -- per-epoch view (G4) and separated counters built from the ledger, with
    historical launches classified from their recorded reason plus wall evidence.

Economics behind the continuation ceiling (measured, not assumed): a resumed process does NOT
reuse the cached prefix -- probe turn 2 wrote 125,483 tokens and read 33,949, the cache breaking
near the front on every process start. So a continuation costs about the CURRENT context as a
cache write, a fresh worker about the FLOOR plus whatever it must re-read to reconstruct. Below
the ceiling continuing is cost-neutral and keeps the worker's working memory; above it a fresh
context is cheaper. The ceiling is a named, per-mission-overridable number, not a law.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gsd_long_run as lr  # noqa: E402

# ------------------------------------------------------------------------ taxonomy
INITIAL = "INITIAL"                        # first worker of a mission
TURN_CONTINUATION = "TURN_CONTINUATION"    # a turn ended, work remains, no wall
CONTEXT_ROTATION = "CONTEXT_ROTATION"      # the context itself is why a fresh session starts
CONTINUATION_FAILED = "CONTINUATION_FAILED"  # a same-session continuation did not take
PROCESS_RECOVERY = "PROCESS_RECOVERY"      # the owner died
LAUNCH_RETRY = "LAUNCH_RETRY"              # a launched worker never acknowledged
MISSION_RENEWAL = "MISSION_RENEWAL"        # first worker of a renewed (budget) successor
PROVIDER_HOLD = "PROVIDER_HOLD"            # quota refusal: nothing launched (recorded as a hold)
MANUAL_OPERATOR = "MANUAL_OPERATOR"
UNKNOWN = "UNKNOWN"
CAUSES = (INITIAL, TURN_CONTINUATION, CONTEXT_ROTATION, CONTINUATION_FAILED, PROCESS_RECOVERY,
          LAUNCH_RETRY, MISSION_RENEWAL, PROVIDER_HOLD, MANUAL_OPERATOR, UNKNOWN)

RESUME = "resume"   # same session id, same context epoch
FRESH = "fresh"     # new session, new context epoch

CONTINUE, ROTATE, HOLD = "continue", "rotate", "hold"

# Continue in the same session only while the context is below this many tokens (see the module
# docstring: at ~floor+reconstruction a resume stops being cheaper than a fresh worker). Per mission:
# rec["continue_max_tokens"]. The context wall (hooks/mission_wall.js) remains the hard mid-turn stop.
CONTINUE_MAX_TOKENS = 300_000
CONTINUATION_DEADLINE_S = 600   # resume requested -> the transcript shows the new turn
CHILD_WAIT_S = 1800             # longest a relay waits on a pending background child
FINISHED_STATUSES = {"completed", "failed", "killed", "stopped", "cancelled", "canceled", "error"}


def continuation_enabled() -> bool:
    return os.environ.get("CPP_MISSION_CONTINUATION", "").lower() != "off"


# ------------------------------------------------------------------------ transcripts
def _transcript(session_id: str) -> Path | None:
    try:
        return lr.find_transcript(session_id)
    except Exception:  # noqa: BLE001 -- no transcript is its own answer
        return None


def _rows(path: Path) -> list[dict]:
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        return []
    return out


def _ts(value) -> float | None:
    return lr._parse_iso(value) if value else None


def context_tokens(session_id: str) -> int | None:
    """Tokens resident in the worker's context at its LAST model call: input + cache writes +
    cache reads of the last assistant row carrying usage. None when no transcript or no usage --
    unmeasured, never zero."""
    path = _transcript(session_id)
    if not path:
        return None
    for row in reversed(lr._tail_rows(path)):
        msg = row.get("message") if row.get("type") == "assistant" else None
        if isinstance(msg, dict) and msg.get("model") == "<synthetic>":
            # A host-written row (quota refusal, API error) is not a model call: its usage is all
            # zeros. Read as "context 0" it licensed continuations of a ~336k-token worker
            # (m-d82c7cb6b87e, 2026-09-28). Walk back to the last real call.
            continue
        u = (msg or {}).get("usage") if isinstance(msg, dict) else None
        if isinstance(u, dict):
            try:
                return int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0) \
                    + int(u.get("cache_read_input_tokens") or 0)
            except (TypeError, ValueError):
                return None
    return None


def last_compaction(session_id: str) -> dict | None:
    """The host's own record of the worker's last compaction (`compact_boundary` metadata):
    trigger, tokens before and after, duration. None when the transcript does not show one."""
    path = _transcript(session_id)
    if not path:
        return None
    for row in reversed(lr._tail_rows(path)):
        if row.get("type") == "system" and row.get("subtype") == "compact_boundary":
            m = row.get("compactMetadata") or {}
            return {"trigger": m.get("trigger"), "pre_tokens": m.get("preTokens"),
                    "post_tokens": m.get("postTokens"), "duration_ms": m.get("durationMs")}
    return None


def compaction_evidence(rec: dict, comp: dict | None) -> dict:
    """Why this compaction was not a rotation: the predicates in force against the tokens it fired at."""
    wall = rec.get("wall") or {}
    ceiling = rec.get("continue_max_tokens")
    adv = wall.get("advisory_tokens")
    out = {"autocompact": rec.get("autocompact"), "continue_max_tokens": ceiling,
           "wall_advisory_pct": wall.get("advisory"), "wall_advisory_tokens": adv, **(comp or {})}
    pre = (comp or {}).get("pre_tokens")
    if not isinstance(pre, int):
        out["rotation_verdict"] = "UNMEASURED"
    elif (adv and int(adv) <= pre) or (ceiling and int(ceiling) <= pre):
        out["rotation_verdict"] = "REACHABLE_NOT_TAKEN"   # a predicate was at or below it: the hand-off lost
    else:
        out["rotation_verdict"] = "UNREACHABLE"     # no rotation predicate at or below the tokens it fired at
    return out


def last_assistant_at(session_id: str) -> float | None:
    """Timestamp of the worker's last assistant row: proof that a turn actually ran."""
    path = _transcript(session_id)
    if not path:
        return None
    for row in reversed(lr._tail_rows(path)):
        if row.get("type") == "assistant":
            return _ts(row.get("timestamp"))
    return None


def last_stop_reason(session_id: str) -> str | None:
    """`stop_reason` of the worker's last assistant row (`end_turn` = the turn finished normally)."""
    path = _transcript(session_id)
    if not path:
        return None
    for row in reversed(lr._tail_rows(path)):
        if row.get("type") == "assistant":
            return ((row.get("message") or {}).get("stop_reason")) or None
    return None


def turn_ended_as_done(rec: dict, sessions: list[dict] | None, stop_reason=last_stop_reason) -> bool:
    """A background worker whose turn finished can be listed by the host as `done` instead of
    `idle`; plan_next then reads the owner as DEAD and plans a REPLACE. Measured 2026-09-28,
    m-47fe0c6cb54a: worker e0feb695's last row was `end_turn` at 23:56:10Z, the host listed it
    `done`, and the supervisor launched epoch 2 fresh as "owner dead" -- a turn end paid the
    startup floor and was recorded as a recovery. True only on BOTH witnesses: the host's `done`
    and the transcript's own `end_turn`; `stopped`, `failed`, `exited` stay recoveries."""
    owner = rec.get("owner") or {}
    sid = owner.get("session_id")
    if not sid or rec.get("state") != "RUNNING":
        return False
    row = next((s for s in sessions or [] if s.get("sessionId") == sid), None)
    return bool(row and row.get("state") == "done" and stop_reason(sid) == "end_turn")


# ------------------------------------------------------------------------ wall evidence
def _marker_dir() -> Path:
    # hooks/mission_wall.js writes its flag here (GSD_AUTORUN_MARKER_DIR or ~/.claude/state).
    d = os.environ.get("GSD_AUTORUN_MARKER_DIR")
    return Path(d) if d else lr.state_dir()


def wall_evidence(session_id: str | None, epoch, events: list[dict] | None = None) -> dict | None:
    """Did THIS worker cross its context wall in THIS epoch? Two independent witnesses:
    the mid-turn flag file hooks/mission_wall.js writes once per (session, epoch), and the
    watchdog's Stop-time ledger row (`handoff_asked` / `handoff_already_asked`). The mission
    record itself never learns of the wall -- which is why 498 of 499 historical launches
    could not be attributed -- so the attribution is made HERE, from the witnesses."""
    if not session_id:
        return None
    flag = _marker_dir() / f"mission-wall-{session_id}-e{epoch}.flag"
    if flag.exists():
        return {"witness": "mission_wall_flag", "path": str(flag)}
    evs = lr.ledger_events(session_id) if events is None else [
        e for e in events if e.get("session_id") == session_id]
    for e in reversed(evs):
        if e.get("event") in ("handoff_asked", "handoff_already_asked"):
            if e.get("epoch") is None or str(e.get("epoch")) == str(epoch):
                return {"witness": f"ledger:{e['event']}", "ts": e.get("ts"),
                        "used_pct": e.get("used_pct")}
    return None


WALL_GRACE_S = 1800   # first wall notice -> the supervisor stops a worker still in its turn
                      # (must match hooks/mission_wall.js DEFAULT_GRACE_S; per mission: wall.grace_s)


def wall_overdue(rec: dict, now: float | None = None) -> dict | None:
    """The wall was asked and the worker is STILL in its turn past the grace period.

    Measured 2026-09-28 (m-916e905e23d4): worker 9e89a87e was asked at 31 % and kept working in the
    same turn for 3.5 h to 49 %; the wall was a request, and nothing enforced it. The clock is the
    FIRST notice's `asked_at` in the mid-turn flag (the flag's mtime for a pre-JSON flag), so
    re-asking never postpones enforcement. None when there is no notice or it is within grace."""
    now = time.time() if now is None else now
    owner = rec.get("owner") or {}
    sid = owner.get("session_id")
    if not sid or rec.get("state") != "RUNNING":
        return None
    flag = _marker_dir() / f"mission-wall-{sid}-e{rec.get('epoch')}.flag"
    try:
        raw = flag.read_text(encoding="utf-8")
        mtime = flag.stat().st_mtime
    except OSError:
        return None
    data = None
    try:
        data = json.loads(raw)
        asked = float(data["asked_at"]) / 1000.0 if isinstance(data, dict) else mtime
    except (ValueError, KeyError, TypeError):
        asked = mtime
    grace = float((rec.get("wall") or {}).get("grace_s") or WALL_GRACE_S)
    if now - asked < grace:
        return None
    return {"asked_at": asked, "overdue_s": int(now - asked - grace), "grace_s": int(grace),
            "notices": data.get("n", 1) if isinstance(data, dict) else 1}


COST_HOLD_GRACE_S = 600   # first COST HOLD notice -> the supervisor stops a worker still in its turn
                          # (per mission: wall.cost_hold_grace_s; flag written by hooks/mission_wall.js)


def cost_hold_overdue(rec: dict, now: float | None = None) -> dict | None:
    """spec mission-cost-hold-stops-worker: the cost hold has stood past the grace and the worker is
    still in its turn. The clock is the FIRST notice's `asked_at` (ms) in `mission-costhold-<sid>.flag`;
    with no notice for THIS hold it is the hold's own `set_at` (clock="hold_set_at"). Measured 2026-10-23
    (T1 m-260aa89142c8, GEX44): that host's mission_wall predates the notice, no flag was ever written, and
    the worker was never stopped through 3 h and 145.85M under a cost hold. None within grace or with no hold."""
    now = time.time() if now is None else now
    sid = (rec.get("owner") or {}).get("session_id")
    if not sid or rec.get("state") != "RUNNING":
        return None
    set_at = (rec.get("owner_hold") or {}).get("set_at")
    data, clock = {}, "notice"
    try:
        data = json.loads((_marker_dir() / f"mission-costhold-{sid}.flag").read_text(encoding="utf-8"))
        asked = float(data["asked_at"]) / 1000.0
        if data.get("hold_set_at") != set_at:
            raise ValueError("a notice for an earlier hold")
    except (OSError, ValueError, KeyError, TypeError):
        try:
            asked, data, clock = float(set_at), {}, "hold_set_at"
        except (TypeError, ValueError):
            return None

    grace = float((rec.get("wall") or {}).get("cost_hold_grace_s") or COST_HOLD_GRACE_S)
    if now - asked < grace:
        return None
    return {"asked_at": asked, "overdue_s": int(now - asked - grace), "grace_s": int(grace),
            "notices": int(data.get("n", 1)) if data else 0, "clock": clock}


# ------------------------------------------------------------------------ G6 child work
_NOTE_RE = re.compile(r"<tool-use-id>(toolu_[A-Za-z0-9_]+)</tool-use-id>.*?<status>([a-z_]+)</status>", re.S)
_BG_RESULT_RE = re.compile(r"running in (?:the )?background|async agent|launched in the background|"
                           r"agent (?:is )?running|backgrounded", re.I)
_TASK_ID_RE = re.compile(r"background with ID: ([A-Za-z0-9_-]+)")


def _content_text(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for b in content or []:
        if isinstance(b, dict):
            if b.get("type") == "text":
                parts.append(b.get("text") or "")
            elif isinstance(b.get("content"), (str, list)):
                parts.append(_content_text(b.get("content")))
    return "\n".join(parts)


def child_work(session_id: str, now: float | None = None, wait_s: float = CHILD_WAIT_S) -> dict:
    """Background work this worker (or any of its subagents) launched and that has not reported.

    Launch: a `tool_use` whose input sets `run_in_background`, or an Agent/Task call whose
    immediate result says it runs in the background. Report: a `<task-notification>` naming that
    tool-use id with a finished status. A notification ENQUEUED and never removed is a result the
    worker has not consumed yet -- the host will wake the worker with it, so stopping now loses it.

    Verdicts: CLEAR (nothing pending) · HOLD (pending, youngest launch within `wait_s`) ·
    EXPIRED (pending but older: proceed, named as lost) · UNKNOWN (no transcript: nothing proves
    there is no child, so the caller records it; it does not hold forever on an absence)."""
    now = time.time() if now is None else now
    main = _transcript(session_id)
    if not main:
        return {"verdict": "UNKNOWN", "reason": "no transcript", "pending": [], "unconsumed": []}
    files = [main] + sorted((main.parent / main.stem / "subagents").glob("*.jsonl"))
    launches: dict[str, dict] = {}
    agent_calls: dict[str, dict] = {}
    finished: set[str] = set()
    queued: dict[str, float | None] = {}
    # A task stopped with TaskStop never emits a <task-notification> (measured 2026-10-06,
    # e5c665bb), so a successful stop is its report. Linked by the host's task id, which only the
    # launch's own result carries.
    task_of: dict[str, str] = {}      # host task id -> launching tool_use id
    stops: dict[str, str] = {}        # TaskStop tool_use id -> host task id
    for f in files:
        for row in _rows(f):
            kind = row.get("type")
            if kind == "queue-operation":
                for tid, status in _NOTE_RE.findall(str(row.get("content") or "")):
                    if status in FINISHED_STATUSES:
                        finished.add(tid)
                    if row.get("operation") == "enqueue":
                        queued[tid] = _ts(row.get("timestamp"))
                    elif row.get("operation") in ("remove", "dequeue"):
                        queued.pop(tid, None)
                continue
            msg = row.get("message")
            if not isinstance(msg, dict):
                continue
            content = msg.get("content")
            if kind == "user":
                text = _content_text(content) if isinstance(content, str) else ""
                for tid, status in _NOTE_RE.findall(text):
                    if status in FINISHED_STATUSES:
                        finished.add(tid)
                    queued.pop(tid, None)   # delivered as a user message: consumed
                for b in content if isinstance(content, list) else []:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        tid = b.get("tool_use_id")
                        text_b = _content_text(b.get("content"))
                        if tid in launches:
                            m = _TASK_ID_RE.search(text_b)
                            if m:
                                task_of[m.group(1)] = tid
                        if tid in stops and not b.get("is_error") and "successfully stopped" in text_b.lower():
                            launched = task_of.get(stops[tid])
                            if launched:
                                finished.add(launched)
                        if tid in launches and tid not in agent_calls and (
                                b.get("is_error")
                                or not _BG_RESULT_RE.search(_content_text(b.get("content")))):
                            # Never started: a PreToolUse hook denied it or it failed to launch,
                            # so no notification will ever arrive (measured 2026-10-01, 697f41a7).
                            launches.pop(tid, None)
                        if tid in agent_calls:
                            if _BG_RESULT_RE.search(_content_text(b.get("content"))):
                                launches[tid] = agent_calls[tid]
                            else:
                                agent_calls.pop(tid, None)   # synchronous agent: its result IS the report
                continue
            if kind != "assistant":
                continue
            for b in content if isinstance(content, list) else []:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                entry = {"tool_use_id": b.get("id"), "tool": b.get("name"),
                         "what": str(inp.get("description") or inp.get("command") or "")[:120],
                         "at": _ts(row.get("timestamp")), "file": f.name}
                if b.get("name") == "TaskStop" and (inp.get("task_id") or inp.get("shell_id")):
                    stops[b.get("id")] = str(inp.get("task_id") or inp.get("shell_id"))
                if inp.get("run_in_background") is True:
                    launches[b.get("id")] = entry
                elif b.get("name") in ("Agent", "Task"):
                    agent_calls[b.get("id")] = entry
    pending = [v for k, v in launches.items() if k not in finished]
    unconsumed = sorted(queued)
    if not pending and not unconsumed:
        return {"verdict": "CLEAR", "pending": [], "unconsumed": []}
    ages = [now - p["at"] for p in pending if p.get("at")] + [now - t for t in queued.values() if t]
    youngest = min(ages) if ages else 0.0
    verdict = "HOLD" if youngest < wait_s else "EXPIRED"
    return {"verdict": verdict, "pending": pending, "unconsumed": unconsumed,
            "youngest_age_s": int(youngest)}


# ------------------------------------------------------------------------ the decision
def budget_evidence(sid: str | None, n: int | None, ceiling: int, kids: dict | None) -> dict:
    """A context-pressure reading for the decision record. Never raises and never decides: a
    reading that cannot be taken is recorded as UNMEASURED with its reason."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from modules.context_budget import epoch_reading
        path = _transcript(sid) if sid else None
        size = age = None
        if path:
            st = path.stat()
            size = st.st_size
            # st_ctime is the creation time on Windows; on POSIX it is metadata change -> unmeasured.
            age = (time.time() - st.st_ctime) if os.name == "nt" else None
        pending = None
        if isinstance(kids, dict) and kids.get("verdict") in ("CLEAR", "HOLD", "EXPIRED"):
            pending = len(kids.get("pending") or []) + len(kids.get("unconsumed") or [])
        return epoch_reading(context_tokens=n, ceiling=ceiling, transcript_bytes=size,
                             session_age_s=age, pending_children=pending)
    except Exception as exc:  # noqa: BLE001 -- evidence only: an unreadable meter is recorded, not raised
        return {"state": "UNMEASURED", "pressure": None, "reason": f"{exc.__class__.__name__}: {exc}"[:200]}


def stalled_fresh_enabled() -> bool:
    """A continuation that changed nothing is followed by a fresh worker (gsd_mission.supervise).
    Kill switch: CPP_STALLED_CONTINUATION_FRESH=off restores resuming the same session."""
    return (os.environ.get("CPP_STALLED_CONTINUATION_FRESH") or "").strip().lower() != "off"


def durable_children(mission_id: str | None, wait_s: float = CHILD_WAIT_S) -> dict | None:
    """UAEF W2: the durable job store's view of this mission's background work (03-CONTEXT D3).
    None when disabled (CPP_DURABLE_JOB=off) or unknown; never raises."""
    if not mission_id:
        return None
    try:
        root = str(Path(__file__).resolve().parent.parent)
        if root not in sys.path:
            sys.path.insert(0, root)
        from modules.durable_job import integration as dji
        return dji.safe_verdict(mission_id, unconsumed_wait_s=wait_s)
    except Exception as exc:  # noqa: BLE001 -- evidence only: the import failing is recorded, not raised
        return {"verdict": "UNKNOWN", "error": f"{exc.__class__.__name__}: {exc}"[:300]}


def decide_turn_end(rec: dict, now: float | None = None, *, events: list[dict] | None = None,
                    tokens=context_tokens, children=child_work, last_turn_at=last_assistant_at,
                    store_children=durable_children) -> dict:
    """The owner's turn ended and GSD says work remains. What starts the next turn?

    Returns {"decision": continue|rotate|hold, "cause", "mechanism", "reason", "evidence"}.
    Order is load-bearing: a child still running beats everything (stopping kills it); the wall is
    stronger evidence than any estimate; a continuation in flight is never doubled; a context we
    cannot measure is not assumed small."""
    now = time.time() if now is None else now
    owner = rec.get("owner") or {}
    sid = owner.get("session_id")
    ev: dict = {}
    kids = children(sid, now) if sid else {"verdict": "UNKNOWN", "reason": "no owner"}
    ev["children"] = kids.get("verdict")
    if kids.get("verdict") == "HOLD":
        return {"decision": HOLD, "cause": None, "mechanism": None, "evidence": {**ev, "child": kids},
                "reason": f"{len(kids.get('pending') or [])} background child(ren) pending, "
                          f"{len(kids.get('unconsumed') or [])} result(s) unconsumed"}
    # UAEF W2: the transcript verdict above is unchanged; the durable store can only ADD a hold (a live
    # recorded process, or a result not yet consumed) or turn "lost" into "recoverable". It is recorded
    # in the evidence only when it says something, so a mission with no durable jobs reads as before.
    dj = store_children(rec.get("mission_id")) if store_children else None
    if dj and (dj.get("verdict") != "CLEAR" or dj.get("recoverable") or dj.get("stale_unconsumed")):
        ev["durable"] = {k: dj.get(k) for k in ("verdict", "running", "unconsumed", "stale_unconsumed",
                                                 "recoverable", "error") if dj.get(k)}
    if dj and dj.get("verdict") == "HOLD":
        return {"decision": HOLD, "cause": None, "mechanism": None, "evidence": ev,
                "reason": f"durable store: {len(dj.get('running') or [])} job(s) running with a live process, "
                          f"{len(dj.get('unconsumed') or [])} result(s) unconsumed"}
    if kids.get("verdict") == "EXPIRED":
        lost = [p.get("tool_use_id") for p in kids.get("pending") or []] + list(kids.get("unconsumed") or [])
        keys = set((dj or {}).get("recoverable_keys") or [])
        if keys:
            ev["children_recoverable"] = [x for x in lost if x in keys]
            lost = [x for x in lost if x not in keys]
        ev["children_lost"] = lost
    wall = wall_evidence(sid, rec.get("epoch"), events)
    if wall:
        return {"decision": ROTATE, "cause": CONTEXT_ROTATION, "mechanism": FRESH,
                "reason": f"context wall crossed in epoch {rec.get('epoch')} ({wall['witness']})",
                "evidence": {**ev, "wall": wall, "trigger": "wall"}}
    if rec.get("state") == "HANDOFF_REQUESTED":
        # The owner itself asked for a successor (gsd_mission handoff): a fresh context by request.
        return {"decision": ROTATE, "cause": CONTEXT_ROTATION, "mechanism": FRESH,
                "reason": "owner requested a hand-off", "evidence": {**ev, "trigger": "handoff_requested"}}
    if not continuation_enabled():
        return {"decision": ROTATE, "cause": TURN_CONTINUATION, "mechanism": FRESH,
                "reason": "same-session continuation disabled (CPP_MISSION_CONTINUATION=off)",
                "evidence": ev}
    # `last_continuation_at` survives the ack (which clears `pending`): a resumed worker can read as
    # idle for a moment before its new turn starts -- probe v1 stopped a booting session that way --
    # so a second continuation is refused until the transcript shows the first one's turn.
    req = rec.get("last_continuation_at")
    if req and sid and (rec.get("last_continuation_session") in (None, sid)):
        ran = last_turn_at(sid)
        if not (ran and ran > float(req)):
            if now > float(req) + CONTINUATION_DEADLINE_S:
                return {"decision": ROTATE, "cause": CONTINUATION_FAILED, "mechanism": FRESH,
                        "reason": f"continuation requested at {int(float(req))} produced no turn "
                                  f"within {CONTINUATION_DEADLINE_S} s", "evidence": ev}
            return {"decision": HOLD, "cause": None, "mechanism": None, "evidence": ev,
                    "reason": "continuation in flight: its turn has not appeared in the transcript yet"}
    # A packet set at an epoch >= the owner's is a work unit the owner predates (a worker launched for
    # it bumps the epoch past it). Its context carries none of the new unit's working set; resuming only
    # pays it on every call (C23b: m-3a1a8b1f7fed resumed a 256k WU-A session for WU-C under the ceiling).
    pkt_epoch, own_epoch = rec.get("wu_packet_epoch"), owner.get("epoch")
    if rec.get("wu_packet") and pkt_epoch is not None and own_epoch is not None \
            and int(pkt_epoch) >= int(own_epoch):
        return {"decision": ROTATE, "cause": TURN_CONTINUATION, "mechanism": FRESH,
                "reason": f"new work unit: fresh worker (packet set at epoch {pkt_epoch}, "
                          f"owner epoch {own_epoch})",
                "evidence": {**ev, "trigger": "new_work_unit", "wu_packet_epoch": pkt_epoch,
                             "owner_epoch": own_epoch}}
    n = tokens(sid) if sid else None
    ev["context_tokens"] = n
    ceiling = int(rec.get("continue_max_tokens") or CONTINUE_MAX_TOKENS)
    # Context Budget (modules/context_budget) is EVIDENCE for this decision, never the decider:
    # the policy below is unchanged until a preregistered comparison justifies moving it.
    ev["context_budget"] = budget_evidence(sid, n, ceiling, kids)
    if n is None:
        return {"decision": ROTATE, "cause": TURN_CONTINUATION, "mechanism": FRESH,
                "reason": "context size unmeasured: a fresh worker is the bounded choice",
                "evidence": ev}
    if n >= ceiling:
        return {"decision": ROTATE, "cause": CONTEXT_ROTATION, "mechanism": FRESH,
                "reason": f"context {n} tokens >= continuation ceiling {ceiling}",
                "evidence": {**ev, "trigger": "economic_ceiling", "ceiling": ceiling}}
    return {"decision": CONTINUE, "cause": TURN_CONTINUATION, "mechanism": RESUME,
            "reason": f"turn ended; context {n} < {ceiling} tokens: same session continues",
            "evidence": ev}


# ------------------------------------------------------------------------ the effect
_COPY_RE = re.compile(r"started a copy as ([0-9a-f]{8})|starts a copy|started a copy", re.I)


def record_cause(mission_id: str, rec: dict, decision: dict, mechanism: str,
                 worker: str | None = None) -> bool:
    """The one row that says why a worker turn started. `epoch` is the context epoch the turn
    runs in (the claimed epoch for a fresh launch, the unchanged one for a resume)."""
    ev = decision.get("evidence") or {}
    fields = {"mission_id": mission_id, "epoch": rec.get("epoch"), "seq": rec.get("seq"),
              "cause": decision.get("cause") or UNKNOWN, "mechanism": mechanism,
              "reason": decision.get("reason"), "context_tokens": ev.get("context_tokens"),
              "trigger": ev.get("trigger"), "children": ev.get("children")}
    if worker:
        fields["worker"] = worker
    if ev.get("children_lost"):
        fields["children_lost"] = ev["children_lost"]
    cb = ev.get("context_budget")
    if isinstance(cb, dict):
        # Compact projection only: state + pressure + band + coverage. UNMEASURED is recorded as such.
        fields["context_budget"] = {k: cb.get(k) for k in ("state", "pressure", "band", "coverage", "reason")
                                    if cb.get(k) is not None}
    return lr.ledger_append(mission_id, "launch_cause", **{k: v for k, v in fields.items() if v is not None})


def cause_for(act: str, plan_reason: str | None, rec: dict, decision: dict | None = None) -> dict:
    """The cause of a FRESH launch the supervisor is about to make, as a decision-shaped dict.
    A relay carries decide_turn_end's own decision; every other act is named from the record."""
    if decision and decision.get("cause"):
        return decision
    pend = rec.get("pending") or {}
    if act == "launch":
        cause = MISSION_RENEWAL if rec.get("renewed_from") else INITIAL
    elif act == "replace" and pend.get("kind") == "turn_continuation":
        cause = CONTINUATION_FAILED
    elif act == "replace" and rec.get("state") == "LAUNCHING":
        cause = LAUNCH_RETRY
    elif act in ("replace", "relay") and _RECOVERY.search(plan_reason or ""):
        cause = PROCESS_RECOVERY
    else:
        cause = UNKNOWN
    return {"cause": cause, "reason": plan_reason, "evidence": {}}


def _claude() -> str:
    """The same `claude` a fresh launch uses (gm.claude_exe: CPP_CLAUDE_EXE, else ~/.local/bin/claude off
    Windows, else PATH). Until 2026-11-14 the wake resolved PATH only: on GEX44 an ssh `decide` reached
    /usr/local/bin/claude 2.1.113, every same-session continuation failed "unknown option '--bg'" and each
    epoch restarted fresh (m-26ea4de62c50: continuation_failed x3, launch_cause CONTINUATION_FAILED)."""
    import gsd_mission as gm
    return gm.claude_exe()


def resume_argv(session_id: str, prompt: str) -> list[str]:
    """NO flags besides --bg/--resume: any other flag makes the host start a COPY (measured)."""
    return [_claude(), "--bg", "--resume", session_id, prompt]


def stop_argv(short_id: str) -> list[str]:
    return [_claude(), "stop", short_id]


def continue_worker(mission_id: str, rec: dict, *, prompt: str, decision: dict, runner=None,
                    stop_runner=None, now: float | None = None, progress: dict | None = None,
                    work_dir: str | None = None) -> dict:
    """Claim the continuation (CAS), then wake the SAME session with the prompt. The caller has
    already stopped the owner and waited for its pid (stop_owner).

    The claim moves the mission to LAUNCHING at the SAME epoch with `pending.bg_id` = the
    session's short id, so every existing piece of the launch machinery applies unchanged: the
    resumed session's own SessionStart acks it (mission_for_session matches the bg_id prefix),
    or the host listing it is adoption; the start deadline turns a wake that never happened into
    a replacement. Keeping RUNNING instead would let a second supervisor -- which reads the
    stopped owner as DEAD -- win its CAS on the unchanged (epoch, state) and launch a fresh
    worker BESIDE the resumed one. `iterations` is counted by that ack/adoption, as for any launch."""
    import subprocess
    import gsd_mission as gm
    now = time.time() if now is None else now
    sid = rec["owner"]["session_id"]
    extra = {"progress": progress} if progress is not None else {}
    if progress is not None and not rec.get("progress_origin") and progress.get("measured"):
        extra["progress_origin"] = progress.get("fp")
    # F1 (adversarial review b6f725e): the record must say where the work IS. A continuation is now
    # the common path, so a worker that entered a worktree and kept continuing left rec.work_dir
    # stale or unset -- and the budget halt, GSD and the progress fingerprint all read it. Resolved
    # exactly as the relay resolves it (the owner's own transcript); None changes nothing.
    wd = work_dir or gm.effective_workdir(sid, rec["cwd"], rec.get("workstream"))
    if wd and wd != rec.get("work_dir"):
        extra["work_dir"] = wd
    # BAMR P3 (2026-11-20): the same-session wake is the second model-spending launch path (launch_worker is
    # the first); it passes the same account governor, BEFORE the claim, so a refusal changes no state. The
    # idle owner was already stopped by the caller (as for continue_refused_admission); the next pass sees it
    # dead and replaces it through launch_worker, which refuses again until the quota admits it.
    awhy = gm.account_refusal(rec, "resume")
    if awhy:
        lr.ledger_append(mission_id, "continue_refused_account", mission_id=mission_id,
                         epoch=rec.get("epoch"), worker=sid, why=awhy[:300])
        return {"ok": False, "mechanism": RESUME, "session": sid, "why": awhy, "account_refused": True}
    claimed = gm.transition(
        mission_id, expect_epoch=rec["epoch"], expect_state=rec["state"], event="turn_continued",
        now=now, state=gm.LAUNCHING, worker=sid, reason=decision.get("reason"),
        owner=None, previous_owner=rec.get("owner"),
        continuations=int(rec.get("continuations") or 0) + 1,
        last_continuation_at=now, last_continuation_session=sid,
        pending={"kind": "turn_continuation", "epoch": rec["epoch"], "bg_id": sid[:8],
                 "session_id": sid, "requested_at": now, "deadline": now + gm.START_DEADLINE_S,
                 "cause": decision.get("cause")},
        **extra)
    record_cause(mission_id, claimed, decision, RESUME, worker=sid)
    run = runner or (lambda argv, cwd: subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                                                      encoding="utf-8", errors="replace", timeout=180))
    try:
        r = run(resume_argv(sid, prompt), rec["cwd"])
        out, rc = gm.ANSI_RE.sub("", (r.stdout or "") + "\n" + (r.stderr or "")), r.returncode
    except Exception as exc:  # noqa: BLE001 -- the wake could not happen
        out, rc = f"{type(exc).__name__}: {exc}", None
    copy = _COPY_RE.search(out)
    ok = rc == 0 and not copy and bool(re.search(rf"\b{re.escape(sid[:8])}\b", out))
    if ok:
        return {"ok": True, "mechanism": RESUME, "session": sid, "epoch": claimed["epoch"]}
    why = "host started a COPY instead of continuing" if copy else f"resume refused (rc={rc})"
    if copy and copy.group(1):
        try:  # a copy is a second worker on the same mission: never leave it running
            (stop_runner or (lambda a: subprocess.run(a, capture_output=True, timeout=120)))(
                stop_argv(copy.group(1)))
        except Exception:  # noqa: BLE001 -- the orphan reaper finds it by name
            pass
    lr.ledger_append(mission_id, "continuation_failed", mission_id=mission_id, epoch=claimed["epoch"],
                     worker=sid, why=why, detail=out.strip()[-300:])
    try:  # fail fast: an overdue LAUNCHING is replaced on the next pass (cause CONTINUATION_FAILED)
        gm.transition(mission_id, expect_epoch=claimed["epoch"], expect_state=gm.LAUNCHING,
                      event="continuation_failed", now=now,
                      pending={**claimed["pending"], "failed": why, "deadline": now})
    except gm.CasConflict:
        pass
    return {"ok": False, "mechanism": RESUME, "session": sid, "why": why}


# ------------------------------------------------------------------------ S7 identity
def identity_check(rec: dict, session_id: str, session_cwd: str | None) -> dict:
    """Does the session that just started belong where the mission says? Cheap by design (the
    SessionStart hub has a deadline): string and filesystem checks only, no git subprocess.
    Verdicts: OK · MISMATCH (named) · UNKNOWN (nothing to compare with)."""
    problems = []
    norm = lambda p: os.path.normcase(os.path.abspath(str(p))) if p else None  # noqa: E731
    if session_cwd is None:
        return {"verdict": "UNKNOWN", "reason": "session cwd unrecorded"}
    if norm(session_cwd) != norm(rec.get("cwd")):
        problems.append(f"session cwd {session_cwd} != mission cwd {rec.get('cwd')}")
    wd = rec.get("work_dir") or rec.get("cwd")
    if wd and not (Path(wd) / ".git").exists():
        problems.append(f"work tree {wd} has no .git")
    owner = rec.get("owner") or {}
    pend = rec.get("pending") or {}
    if owner.get("session_id") == session_id and owner.get("epoch") not in (None, rec.get("epoch")):
        problems.append(f"owner lease is for epoch {owner.get('epoch')}, mission is at {rec.get('epoch')}")
    if pend.get("kind") == "worker_start" and pend.get("epoch") not in (None, rec.get("epoch")):
        problems.append(f"pending launch is for epoch {pend.get('epoch')}, mission is at {rec.get('epoch')}")
    return {"verdict": "MISMATCH", "problems": problems} if problems else {"verdict": "OK"}


def registry_cwd(session_id: str) -> str | None:
    """The session's working directory as the host's session registry records it; None when the
    registry does not name this session (unknown, never "the mission's cwd")."""
    try:
        for p in lr.sessions_dir().glob("*.json"):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001 -- a file being rewritten; the next one is read
                continue
            if isinstance(d, dict) and d.get("sessionId") == session_id:
                return d.get("cwd")
    except OSError:
        return None
    return None


def on_session_start(rec: dict, session_id: str, source: str, session_cwd: str | None,
                     first: bool) -> str:
    """G3 + S7, called from gsd_mission.session_start for a mission worker. Returns a line to put
    in front of the worker's card ('' when there is nothing to say).

    G3: a SessionStart whose source is `compact` is the host's own postcondition that this
    worker's context was compacted. Missions never REQUEST compaction (the wall hands off
    instead; `--autocompact` is only the native safety net), so every observed compaction is an
    unplanned one and is ledgered as `epoch_compacted` -- the epoch is no longer a clean context.
    S7: the first start of a launch or continuation checks the session is where the mission is."""
    line = ""
    if (source or "").lower() == "compact":
        lr.ledger_append(rec["mission_id"], "epoch_compacted", mission_id=rec["mission_id"],
                         epoch=rec.get("epoch"), worker=session_id, requested=False,
                         observed="SessionStart source=compact",
                         **compaction_evidence(rec, last_compaction(session_id)))
    if first:
        ident = identity_check(rec, session_id, session_cwd)
        if ident["verdict"] == "MISMATCH":
            lr.ledger_append(rec["mission_id"], "rehydration_mismatch", mission_id=rec["mission_id"],
                             epoch=rec.get("epoch"), worker=session_id, problems=ident["problems"])
            line = ("IDENTITY CHECK FAILED -- do not continue this mission from here: "
                    + "; ".join(ident["problems"])
                    + ". End your turn with one line saying so; the supervisor will surface it.")
        elif ident["verdict"] == "OK":
            lr.ledger_append(rec["mission_id"], "rehydration_verified", mission_id=rec["mission_id"],
                             epoch=rec.get("epoch"), worker=session_id, source=source or None)
    return line


# ------------------------------------------------------------------------ G4 view + census
_RECOVERY = re.compile(r"owner dead|hand-off owner gone|owner gone", re.I)
_TURN_END = re.compile(r"turn ended|finished its step", re.I)


def classify_launch(row: dict, prev_owner: str | None, prev_epoch, events: list[dict],
                    renewed: bool) -> tuple[str, str]:
    """(cause, basis) for one `launch_claimed` ledger row. A row written after 2026-09-28 names its
    cause; an older one is classified from its recorded reason plus the wall witnesses."""
    if row.get("cause") in CAUSES:
        return row["cause"], "recorded"
    reason = str(row.get("reason") or "")
    if reason in ("armed", "prepared, nothing launched") or row.get("epoch") == 1:
        return (MISSION_RENEWAL if renewed else INITIAL), "reason"
    if "start ack overdue" in reason or "never acknowledged" in reason:
        return LAUNCH_RETRY, "reason"
    if _RECOVERY.search(reason):
        return PROCESS_RECOVERY, "reason"
    if _TURN_END.search(reason):
        if prev_owner and wall_evidence(prev_owner, prev_epoch, events):
            return CONTEXT_ROTATION, "reason+wall_witness"
        return TURN_CONTINUATION, "reason"
    return UNKNOWN, "reason unrecognised"


_TERMINAL_STATES = ("COMPLETED", "HALTED", "ORPHANED")


def is_terminal_row(e: dict) -> bool:
    """A ledger row that ends a mission: the two legacy events, or a transition row (it carries a
    `seq`) whose state is terminal. A row that merely mentions a state is not a transition."""
    if e.get("event") in ("mission_halted", "mission_completed"):
        return True
    return e.get("state") in _TERMINAL_STATES and e.get("seq") is not None


def epochs(mission_id: str, events: list[dict] | None = None) -> list[dict]:
    """One row per CONTEXT EPOCH of a mission (a fresh worker session), with the turns it carried."""
    events = lr.ledger_events() if events is None else events
    mine = [e for e in events if e.get("mission_id") == mission_id]
    renewed = any(e.get("event") == "mission_renewed" and e.get("session_id") == mission_id
                  and "successor" not in e for e in mine)
    causes = {}
    for e in mine:
        if e.get("event") == "launch_cause" and e.get("mechanism") == FRESH:
            causes[e.get("epoch")] = e
    out: list[dict] = []
    cur = None
    for e in mine:
        ev = e.get("event")
        if ev == "launch_claimed":
            prev_owner = cur.get("session") if cur else None
            prev_epoch = cur.get("epoch") if cur else None
            rec_cause = causes.get(e.get("epoch"))
            cause, basis = classify_launch({**e, **({"cause": rec_cause["cause"]} if rec_cause else {})},
                                           prev_owner, prev_epoch, events, renewed)
            if cur and cur["end"] is None:
                # a terminal end already recorded is never rewritten by the next launch
                cur["end"] = e.get("ts")
                cur["end_cause"] = cause
            cur = {"epoch": e.get("epoch"), "start": e.get("ts"), "start_cause": cause,
                   "basis": basis, "reason": e.get("reason"), "session": None, "turns": 0,
                   "continuations": 0, "compactions": 0, "wall": False, "end": None, "end_cause": None,
                   "end_event": None}
            out.append(cur)
        elif cur is None:
            continue
        elif ev in ("worker_acked", "worker_adopted"):
            # The first ack of an epoch is its first turn; a later ack is a continued turn's
            # restart, already counted at `turn_continued`.
            if not cur.get("ack"):
                cur["turns"] += 1
                cur["ack"] = ev
            cur["session"] = cur["session"] or e.get("worker")
        elif ev == "turn_continued":
            cur["turns"] += 1
            cur["continuations"] += 1
            cur["session"] = cur["session"] or e.get("worker")
        elif ev == "epoch_compacted":
            cur["compactions"] += 1
        elif is_terminal_row(e) and cur["end"] is None:
            # first terminal row wins; any event name that carries a transition into a terminal state closes
            cur["end"] = e.get("ts")
            cur["end_cause"] = e.get("state") or ev.replace("mission_", "").upper()
            cur["end_event"] = ev
    for c in out:
        if c["session"] and wall_evidence(c["session"], c["epoch"], events):
            c["wall"] = True
    return out


def census(events: list[dict] | None = None) -> dict:
    """Separated counters across every mission on this host. No counter stands in for another:
    a fresh launch is not a rotation, a rotation is not progress, a session is not an epoch."""
    import gsd_mission as gm
    events = lr.ledger_events() if events is None else events
    missions = gm.all_missions()
    # The population is DISCOVERED from both sources: a mission whose record is gone (or never
    # parsed) but whose launches are in the ledger still launched workers, and must be counted.
    ids = {m["mission_id"] for m in missions} | {
        e["mission_id"] for e in events if e.get("event") == "launch_claimed" and e.get("mission_id")}
    lineage = {m["mission_id"]: m.get("lineage_id") or m["mission_id"] for m in missions}
    lineages = {lineage.get(i, i) for i in ids}
    by_cause: dict[str, int] = {c: 0 for c in CAUSES}
    rotation_triggers: dict[str, int] = {}
    fresh = continuations = compactions = zero_turn_epochs = 0
    for mid in sorted(ids):
        for ep in epochs(mid, events):
            fresh += 1
            by_cause[ep["start_cause"]] = by_cause.get(ep["start_cause"], 0) + 1
            continuations += ep["continuations"]
            compactions += ep["compactions"]
            if ep["turns"] == 0:
                zero_turn_epochs += 1
    for e in events:
        if e.get("event") == "launch_cause" and e.get("cause") == CONTEXT_ROTATION:
            t = e.get("trigger") or "unrecorded"
            rotation_triggers[t] = rotation_triggers.get(t, 0) + 1
    holds = sum(1 for e in events if e.get("event") in ("quota_held", "provider_held"))
    return {"logical_runs": len(lineages), "missions": len(ids), "fresh_worker_sessions": fresh,
            "fresh_by_cause": by_cause, "context_rotations": by_cause[CONTEXT_ROTATION],
            "rotation_triggers_recorded": rotation_triggers, "same_session_continuations": continuations,
            "compactions_observed": compactions, "provider_holds": holds,
            "epochs_never_acknowledged": zero_turn_epochs,
            "note": "historical launches are classified from their recorded reason plus wall witnesses; "
                    "`basis` per epoch says which (tools/gsd_epoch.py epochs --mission <id>)"}


def owners_log(mission_id: str) -> Path:
    return lr.state_dir() / f"gsd-epoch-owners-{mission_id}.jsonl"


def watch(mission_id: str, every_s: int = 180, max_s: int = 12 * 3600, host=None) -> int:
    """Single-owner witness, out of process: sample the host's session list every `every_s` and
    record the live workers carrying this mission's name, until the mission is terminal. A sample
    the host could not answer is recorded as such (None), never as "no workers"."""
    import gsd_mission as gm
    ask = host or gm.host_sessions
    deadline = time.time() + max_s
    n = 0
    while time.time() < deadline:
        rows = ask()
        rec = gm.load(mission_id) or {}
        live = None if rows is None else [
            {"id": s.get("id"), "session": s.get("sessionId"), "state": s.get("state"), "status": s.get("status")}
            for s in rows if str(s.get("name", "")).startswith(mission_id + "-e")
            and s.get("state") not in ("stopped", "done", "exited", "failed")]
        with open(owners_log(mission_id), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": time.time(), "state": rec.get("state"), "epoch": rec.get("epoch"),
                                 "live_workers": live}) + "\n")
        n += 1
        if rec.get("state") in gm.TERMINAL:
            break
        time.sleep(every_s)
    return n


def _commits_between(work_dir: str, since, until) -> int | None:
    import subprocess
    g = os.environ.get("CPP_GIT_EXE") or r"C:\Program Files\Git\cmd\git.exe"
    if not Path(g).exists():
        g = "git"
    args = [g, "-C", work_dir, "log", "--format=%h"] + ([f"--since={since}"] if since else []) + (
        [f"--until={until}"] if until else [])
    try:
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except Exception:  # noqa: BLE001 -- unmeasured, never zero
        return None
    return len([l for l in r.stdout.splitlines() if l.strip()]) if r.returncode == 0 else None


def _transcript_has_wall(session_id: str | None) -> bool | None:
    p = _transcript(session_id) if session_id else None
    if not p:
        return None
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return any("CONTEXT WALL" in line for line in fh)
    except OSError:
        return None


def _routing(mission_id: str, events: list[dict]) -> dict:
    """How each continuation ROUTE of this mission performed (tools/routing_metrics.py, T8 item 29):
    per cause/mechanism/model, runs passed/failed and observed token sums including cache reads --
    the cost side a rotation is certified against. Unknown stays unknown; any failure is UNJUDGED,
    never a certify error."""
    try:
        import routing_metrics as rm
        attempts, unjudged = rm.build_attempts([e for e in events if e.get("mission_id") == mission_id])
        if not attempts:
            return {"outcome": "EMPTY", "unjudged_runs": len(unjudged)}
        an = rm.analyze(attempts)
        if an.get("outcome") != "OK":
            return {"outcome": "UNJUDGED", "error": an.get("error"), "unjudged_runs": len(unjudged)}
        groups = [{"route": g["route"], "runs": g["runCount"], "passed": g["successfulRuns"],
                   "failed": g["failedRuns"], "history_complete": g["historyComplete"],
                   "input_tokens_observed": g["metrics"]["inputTokens"]["observedTotal"],
                   "output_tokens_observed": g["metrics"]["outputTokens"]["observedTotal"],
                   "cache_read_tokens_observed": g.get("cacheReadTokensObserved")}
                  for g in an["value"]["groups"]]
        return {"outcome": "OK", "unjudged_runs": len(unjudged), "routes": groups}
    except Exception as exc:  # noqa: BLE001 -- measurement must never break certification
        return {"outcome": "UNJUDGED", "error": f"{type(exc).__name__}: {exc}"}


def certify(mission_id: str, events: list[dict] | None = None, commits=_commits_between) -> dict:
    """Is each context rotation of this mission REAL? The mission does not certify itself: a rotation
    counts only with (a) its recorded cause CONTEXT_ROTATION, (b) the wall witness for the
    predecessor's epoch (flag or watchdog row), (c) the predecessor's OWN transcript carrying the wall
    instruction, (d) a different session after it, and (e) commits in the work tree during the
    predecessor's epoch -- useful work, not churn. Single-owner evidence comes from `watch`."""
    import gsd_mission as gm
    events = lr.ledger_events() if events is None else events
    rec = gm.load(mission_id) or {}
    wd = rec.get("work_dir") or rec.get("cwd") or ""
    eps = epochs(mission_id, events)
    causes = {c.get("epoch"): c for c in events if c.get("event") == "launch_cause"
              and c.get("mission_id") == mission_id and c.get("mechanism") == FRESH}
    out = {"mission": mission_id, "state": rec.get("state"), "epoch": rec.get("epoch"),
           "iterations": rec.get("iterations"), "continuations": rec.get("continuations"), "epochs": []}
    certified = 0
    for i, ep in enumerate(eps):
        row = dict(ep)
        row["commits"] = commits(wd, ep.get("start"), ep.get("end")) if wd else None
        rc = causes.get(ep["epoch"])
        row["recorded_cause"], row["recorded_trigger"] = (rc or {}).get("cause"), (rc or {}).get("trigger")
        if i and (rc or {}).get("cause") == CONTEXT_ROTATION:
            prev = out["epochs"][i - 1]
            w = wall_evidence(prev.get("session"), prev.get("epoch"), events)
            said = _transcript_has_wall(prev.get("session"))
            ok = bool(w) and said is True and prev.get("session") != ep.get("session") \
                and (prev.get("commits") or 0) > 0
            row["rotation"] = {"certified": ok, "wall_witness": w, "predecessor_transcript_says_wall": said,
                               "new_session": prev.get("session") != ep.get("session"),
                               "predecessor_commits": prev.get("commits")}
            certified += int(ok)
        out["epochs"].append(row)
    out["rotations_certified"] = certified
    out["turn_continuations"] = sum(1 for e in events if e.get("event") == "turn_continued"
                                    and e.get("mission_id") == mission_id)
    out["routing"] = _routing(mission_id, events)
    log = owners_log(mission_id)
    if log.exists():
        samples = []
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                samples.append(json.loads(line))
            except Exception:  # noqa: BLE001 -- a torn last line while the watcher writes
                continue
        answered = [s for s in samples if s.get("live_workers") is not None]
        out["owner_samples"] = {"taken": len(samples), "answered": len(answered),
                                "max_live_workers": max((len(s["live_workers"]) for s in answered), default=None)}
    else:
        out["owner_samples"] = None
    return out


# ------------------------------------------------------------------ rollover breakeven (advisory)
def breakeven_advisory(context_tokens: int | None, expected_calls: int | None, *, successor_floor: int | None,
                       bootstrap_tokens: int | None, page_in_tokens: int = 0, growth_per_call: int = 0,
                       at_boundary: bool = False) -> dict:
    """Advisory only: would a successor pane cost fewer processed tokens than continuing?

    continue  = sum_{i<E} (C + g*i)               (every call re-carries the whole context)
    successor = B + P + sum_{i<E} (F + g*i)        (bootstrap + page-ins, then a lean floor)
    An input that is None makes the verdict UNMEASURED, never ROTATE. ROTATE_ADVISED needs a
    semantic boundary and a saving; it never rotates a pane, it only names the numbers.
    """
    need = {"context_tokens": context_tokens, "expected_calls": expected_calls,
            "successor_floor": successor_floor, "bootstrap_tokens": bootstrap_tokens}
    missing = [k for k, v in need.items() if v is None]
    if missing:
        return {"verdict": "UNMEASURED", "missing": missing, "advisory_only": True}
    e = max(0, int(expected_calls))
    ramp = growth_per_call * (e * (e - 1) // 2)
    cont = e * context_tokens + ramp
    succ = bootstrap_tokens + page_in_tokens + e * successor_floor + ramp
    saving = cont - succ
    if saving <= 0:
        verdict = "CONTINUE"
    elif not at_boundary:
        verdict = "HOLD_UNTIL_BOUNDARY"
    else:
        verdict = "ROTATE_ADVISED"
    be = None
    per_call_gain = context_tokens - successor_floor
    if per_call_gain > 0:
        be = -(-(bootstrap_tokens + page_in_tokens) // per_call_gain)
    return {"verdict": verdict, "continue_tokens": cont, "successor_tokens": succ,
            "saving_tokens": saving, "breakeven_calls": be, "at_boundary": bool(at_boundary),
            "advisory_only": True}


def _cli(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="context epochs of GSD missions")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("census")
    e = sub.add_parser("epochs")
    e.add_argument("--mission", required=True)
    c = sub.add_parser("children")
    c.add_argument("--session", required=True)
    t = sub.add_parser("context")
    t.add_argument("--session", required=True)
    f = sub.add_parser("certify")
    f.add_argument("--mission", required=True)
    b = sub.add_parser("breakeven")
    for k in ("context", "calls", "floor", "bootstrap"):
        b.add_argument("--" + k, type=int, required=True)
    b.add_argument("--page-in", type=int, default=0)
    b.add_argument("--growth", type=int, default=0)
    b.add_argument("--boundary", action="store_true")
    w = sub.add_parser("watch")
    w.add_argument("--mission", required=True)
    w.add_argument("--every", type=int, default=180)
    w.add_argument("--max-hours", type=float, default=12)
    a = ap.parse_args(argv)
    if a.cmd == "watch":
        print(json.dumps({"samples": watch(a.mission, a.every, int(a.max_hours * 3600)),
                          "log": str(owners_log(a.mission))}))
        return 0
    if a.cmd == "breakeven":
        out = breakeven_advisory(a.context, a.calls, successor_floor=a.floor, bootstrap_tokens=a.bootstrap,
                                 page_in_tokens=a.page_in, growth_per_call=a.growth, at_boundary=a.boundary)
    elif a.cmd == "certify":
        out = certify(a.mission)
    elif a.cmd == "census":
        out = census()
    elif a.cmd == "epochs":
        out = epochs(a.mission)
    elif a.cmd == "children":
        out = child_work(a.session)
    else:
        out = {"session": a.session, "context_tokens": context_tokens(a.session)}
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
