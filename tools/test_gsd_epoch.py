#!/usr/bin/env python
"""V-EPOCH-* gates for tools/gsd_epoch.py (spec vault/specs/parent-context-epoch-rotation.md).

Hermetic: state, transcripts, markers and the session registry are redirected to a temp dir
BEFORE import; the host, git and the launcher are injected. Every refusal or rotation has a
paired control that must come out the other way, so a module that always rotates (today's
behaviour) or always continues cannot go green.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="gsd-epoch-test-")
PROJ = Path(TMP) / "projects"
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["CPP_MISSION_ACCOUNT_ADMISSION"] = "off"  # account quota: covered by test_mission_account_admission
# RAM floor reads host memory; covered by test_a5_u6. Without this the gate went red whenever the laptop had
# < 3000 MB free (2026-11-28: 11 FAILs at 2200 MB free, green with it off; AMH R1).
os.environ["CPP_RESOURCE_ADMISSION"] = "off"
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["GSD_LONG_RUN_PROJECTS_DIR"] = str(PROJ)
os.environ.pop("CPP_MISSION_CONTINUATION", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gsd_long_run as lr  # noqa: E402
import gsd_mission as gm  # noqa: E402
import gsd_epoch as ge  # noqa: E402

gm.progress_fingerprint = lambda work_dir: None   # hermetic: never run git in TMP

passes = fails = 0
NOW = 1_800_000_000.0


def check(gate, cond, ev=""):
    global passes, fails
    if cond:
        passes += 1
        print(f"PASS {gate} {ev}")
    else:
        fails += 1
        print(f"FAIL {gate} {ev}")


def iso(t):
    import datetime as dt
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()


def transcript(sid, rows, sub=None):
    d = PROJ / "C--proj"
    d.mkdir(parents=True, exist_ok=True)
    main = d / f"{sid}.jsonl"
    with open(main, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    for name, srows in (sub or {}).items():
        sd = d / sid / "subagents"
        sd.mkdir(parents=True, exist_ok=True)
        with open(sd / name, "w", encoding="utf-8") as fh:
            for r in srows:
                fh.write(json.dumps(r) + "\n")
    return main


def asst(t, usage=None, tool_uses=(), text="ok", stop=None):
    content = [{"type": "text", "text": text}] + [
        {"type": "tool_use", "id": tid, "name": name, "input": inp} for tid, name, inp in tool_uses]
    msg = {"id": f"msg-{t}", "content": content}
    if stop:
        msg["stop_reason"] = stop
    if usage:
        msg["usage"] = {"input_tokens": usage[0], "cache_creation_input_tokens": usage[1],
                        "cache_read_input_tokens": usage[2]}
    return {"type": "assistant", "timestamp": iso(t), "message": msg}


def result(t, tid, text, is_error=False):
    block = {"type": "tool_result", "tool_use_id": tid, "content": text}
    if is_error:
        block["is_error"] = True
    return {"type": "user", "timestamp": iso(t), "message": {"content": [block]}}


def note(t, tid, status, op="enqueue"):
    return {"type": "queue-operation", "operation": op, "timestamp": iso(t),
            "content": f"<task-notification>\n<task-id>x</task-id>\n<tool-use-id>{tid}</tool-use-id>\n"
                       f"<status>{status}</status>\n</task-notification>"}


def running(mid, sid, epoch=1, **extra):
    gm.create(TMP, "/gsd-autonomous", mission_id=mid, now=NOW)
    gm.transition(mid, expect_epoch=0, expect_state=gm.PREPARED, event="t", state=gm.RUNNING,
                  epoch=epoch, owner={"session_id": sid, "kind": "background", "epoch": epoch}, now=NOW,
                  **extra)
    return gm.load(mid)


def main() -> int:
    small = (2, 150_000, 30_000)     # 180k resident
    big = (2, 250_000, 100_000)      # 350k resident

    # --- context size is measured from the transcript, unmeasured is None --------------------
    transcript("s-ctx", [asst(NOW - 100, small)])
    check("V-EPOCH-CONTEXT-MEASURED", ge.context_tokens("s-ctx") == 180_002, ge.context_tokens("s-ctx"))
    check("V-EPOCH-CONTEXT-UNMEASURED-IS-NONE", ge.context_tokens("s-none") is None)
    # 2026-09-28 (m-d82c7cb6b87e): the host writes a quota refusal as an assistant row with model
    # `<synthetic>` and all-zero usage. It is not a model call; read as "context 0" it licensed two
    # same-session continuations on a worker holding ~336k tokens. The real call before it counts.
    quota = asst(NOW - 50, (0, 0, 0), text="You've hit your session limit")
    quota["message"]["model"] = "<synthetic>"
    quota["message"]["usage"] = {"input_tokens": 0, "cache_creation_input_tokens": 0,
                                 "cache_read_input_tokens": 0}
    transcript("s-quota", [asst(NOW - 100, big), quota])
    check("V-EPOCH-CONTEXT-SYNTHETIC-ROW-SKIPPED", ge.context_tokens("s-quota") == 350_002,
          ge.context_tokens("s-quota"))
    transcript("s-quota-only", [quota])
    check("V-EPOCH-CONTEXT-SYNTHETIC-ONLY-IS-UNMEASURED", ge.context_tokens("s-quota-only") is None,
          ge.context_tokens("s-quota-only"))

    # --- the core split: a turn end continues, the wall rotates -------------------------------
    rec = running("m-cont", "s-cont")
    transcript("s-cont", [asst(NOW - 100, small)])
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-TURN-END-CONTINUES", d["decision"] == ge.CONTINUE and d["cause"] == ge.TURN_CONTINUATION
          and d["mechanism"] == ge.RESUME, d["reason"])

    rec = running("m-wall", "s-wall")
    transcript("s-wall", [asst(NOW - 100, small)])
    (Path(TMP) / "mission-wall-s-wall-e1.flag").write_text("1")
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-WALL-ROTATES", d["decision"] == ge.ROTATE and d["cause"] == ge.CONTEXT_ROTATION
          and d["evidence"].get("trigger") == "wall", d["reason"])
    # control: a wall flag for ANOTHER epoch is not evidence for this one
    rec2 = running("m-wall2", "s-wall2", epoch=2)
    transcript("s-wall2", [asst(NOW - 100, small)])
    (Path(TMP) / "mission-wall-s-wall2-e1.flag").write_text("1")
    check("V-EPOCH-WALL-IS-PER-EPOCH", ge.decide_turn_end(rec2, NOW)["decision"] == ge.CONTINUE)

    rec = running("m-led", "s-led")
    transcript("s-led", [asst(NOW - 100, small)])
    lr.ledger_append("s-led", "handoff_already_asked", used_pct=40, mission_id="m-led")
    check("V-EPOCH-WALL-LEDGER-WITNESS", ge.decide_turn_end(rec, NOW)["cause"] == ge.CONTEXT_ROTATION)

    rec = running("m-big", "s-big")
    transcript("s-big", [asst(NOW - 100, big)])
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-ECONOMIC-CEILING-ROTATES", d["decision"] == ge.ROTATE and d["cause"] == ge.CONTEXT_ROTATION
          and d["evidence"].get("trigger") == "economic_ceiling", d["reason"])
    rec = running("m-bigok", "s-bigok", continue_max_tokens=400_000)
    transcript("s-bigok", [asst(NOW - 100, big)])
    check("V-EPOCH-CEILING-PER-MISSION", ge.decide_turn_end(rec, NOW)["decision"] == ge.CONTINUE)

    rec = running("m-unm", "s-unm")
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-UNMEASURED-GOES-FRESH-NOT-ROTATION",
          d["decision"] == ge.ROTATE and d["cause"] == ge.TURN_CONTINUATION, d["reason"])

    rec = running("m-ho", "s-ho")
    transcript("s-ho", [asst(NOW - 100, small)])
    gm.transition("m-ho", expect_epoch=1, expect_state=gm.RUNNING, event="t", state=gm.HANDOFF, now=NOW)
    check("V-EPOCH-HANDOFF-IS-ROTATION", ge.decide_turn_end(gm.load("m-ho"), NOW)["cause"] == ge.CONTEXT_ROTATION)

    os.environ["CPP_MISSION_CONTINUATION"] = "off"
    try:
        d = ge.decide_turn_end(running("m-ks", "s-cont"), NOW)
        check("V-EPOCH-KILL-SWITCH", d["decision"] == ge.ROTATE and d["cause"] == ge.TURN_CONTINUATION
              and d["mechanism"] == ge.FRESH, d["reason"])
    finally:
        os.environ.pop("CPP_MISSION_CONTINUATION", None)

    # --- G6 child work ------------------------------------------------------------------------
    bg = ("toolu_bg1", "Bash", {"command": "vitest", "run_in_background": True})
    transcript("s-kid", [asst(NOW - 60, small, [bg])])
    k = ge.child_work("s-kid", NOW)
    check("V-EPOCH-CHILD-PENDING-HOLDS", k["verdict"] == "HOLD" and len(k["pending"]) == 1, k)
    rec = running("m-kid", "s-kid")
    check("V-EPOCH-CHILD-HOLD-BEATS-CONTINUE", ge.decide_turn_end(rec, NOW)["decision"] == ge.HOLD)
    transcript("s-kid2", [asst(NOW - 60, small, [bg]), note(NOW - 30, "toolu_bg1", "completed"),
                          note(NOW - 20, "toolu_bg1", "completed", op="remove")])
    check("V-EPOCH-CHILD-REPORTED-CLEARS", ge.child_work("s-kid2", NOW)["verdict"] == "CLEAR")
    transcript("s-kid3", [asst(NOW - 60, small, [bg]), note(NOW - 30, "toolu_bg1", "completed")])
    k = ge.child_work("s-kid3", NOW)
    check("V-EPOCH-UNCONSUMED-RESULT-HOLDS", k["verdict"] == "HOLD" and k["unconsumed"] == ["toolu_bg1"], k)
    transcript("s-kid4", [asst(NOW - 4000, small, [bg])])
    k = ge.child_work("s-kid4", NOW)
    check("V-EPOCH-CHILD-EXPIRES", k["verdict"] == "EXPIRED", k)
    rec = running("m-kid4", "s-kid4")
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-EXPIRED-NAMED-LOST", d["decision"] != ge.HOLD
          and d["evidence"].get("children_lost") == ["toolu_bg1"], d)
    sync = ("toolu_ag1", "Agent", {"description": "sync"})
    transcript("s-sync", [asst(NOW - 60, small, [sync]), result(NOW - 30, "toolu_ag1", "final answer: 42")])
    check("V-EPOCH-SYNC-AGENT-IS-NOT-A-CHILD", ge.child_work("s-sync", NOW)["verdict"] == "CLEAR")
    transcript("s-async", [asst(NOW - 60, small, [("toolu_ag2", "Agent", {"description": "a"})]),
                           result(NOW - 59, "toolu_ag2", "Async agent launched successfully.")])
    check("V-EPOCH-ASYNC-AGENT-IS-A-CHILD", ge.child_work("s-async", NOW)["verdict"] == "HOLD")
    transcript("s-sub", [asst(NOW - 60, small)],
               sub={"agent-1.jsonl": [asst(NOW - 50, None, [("toolu_sb", "Bash", {"run_in_background": True})])]})
    check("V-EPOCH-SUBAGENT-CHILD-SEEN", ge.child_work("s-sub", NOW)["verdict"] == "HOLD")
    check("V-EPOCH-NO-TRANSCRIPT-UNKNOWN", ge.child_work("s-nobody", NOW)["verdict"] == "UNKNOWN")
    # A background call a PreToolUse hook DENIED never ran, so no notification will ever come.
    # Measured 2026-10-01 (session 697f41a7): it held the /kclear capsule at REFUSED for the full
    # 30-minute wait bound although nothing was running.
    denied = ("toolu_dn", "PowerShell", {"description": "commit", "run_in_background": True})
    transcript("s-denied", [asst(NOW - 60, small, [denied]),
                            result(NOW - 59, "toolu_dn", "PreToolUse:PowerShell hook error: "
                                   "[Remove-Item] -- this command was NOT run", is_error=True)])
    k = ge.child_work("s-denied", NOW)
    check("V-EPOCH-DENIED-BG-IS-NOT-A-CHILD", k["verdict"] == "CLEAR", k)
    # control: the same call that the host DID start still holds
    transcript("s-started", [asst(NOW - 60, small, [denied]),
                             result(NOW - 59, "toolu_dn", "Command running in background with ID: by7")])
    check("V-EPOCH-STARTED-BG-STILL-HOLDS", ge.child_work("s-started", NOW)["verdict"] == "HOLD")
    # A background task stopped with TaskStop never emits a <task-notification>, so it held the
    # /kclear capsule at REFUSED although the process was dead (measured 2026-10-06, e5c665bb:
    # a local duel server stopped by TaskStop, port no longer listening, 3 refusals).
    stop = ("toolu_ts", "TaskStop", {"task_id": "by7"})
    transcript("s-stopped", [asst(NOW - 60, small, [denied]),
                             result(NOW - 59, "toolu_dn", "Command running in background with ID: by7"),
                             asst(NOW - 30, small, [stop]),
                             result(NOW - 29, "toolu_ts", '{"message":"Successfully stopped task: by7 (x)"}')])
    k = ge.child_work("s-stopped", NOW)
    check("V-EPOCH-TASKSTOP-ENDS-CHILD", k["verdict"] == "CLEAR", k)
    # controls: a failed stop, and a stop of a different task, both still hold
    transcript("s-stopfail", [asst(NOW - 60, small, [denied]),
                              result(NOW - 59, "toolu_dn", "Command running in background with ID: by7"),
                              asst(NOW - 30, small, [stop]),
                              result(NOW - 29, "toolu_ts", "No task found with ID: by7", is_error=True)])
    check("V-EPOCH-FAILED-TASKSTOP-STILL-HOLDS", ge.child_work("s-stopfail", NOW)["verdict"] == "HOLD")
    other = ("toolu_ts2", "TaskStop", {"task_id": "zz9"})
    transcript("s-stopother", [asst(NOW - 60, small, [denied]),
                               result(NOW - 59, "toolu_dn", "Command running in background with ID: by7"),
                               asst(NOW - 30, small, [other]),
                               result(NOW - 29, "toolu_ts2", '{"message":"Successfully stopped task: zz9 (x)"}')])
    check("V-EPOCH-OTHER-TASKSTOP-STILL-HOLDS", ge.child_work("s-stopother", NOW)["verdict"] == "HOLD")

    # --- a continuation in flight is never doubled ------------------------------------------
    rec = running("m-fl", "s-fl", last_continuation_at=NOW - 30, last_continuation_session="s-fl")
    transcript("s-fl", [asst(NOW - 100, small)])
    check("V-EPOCH-CONTINUATION-IN-FLIGHT-HOLDS", ge.decide_turn_end(rec, NOW)["decision"] == ge.HOLD)
    check("V-EPOCH-CONTINUATION-NEVER-RAN-FAILS",
          ge.decide_turn_end(rec, NOW + ge.CONTINUATION_DEADLINE_S + 60)["cause"] == ge.CONTINUATION_FAILED)
    transcript("s-fl", [asst(NOW - 100, small), asst(NOW - 5, small)])
    check("V-EPOCH-CONTINUATION-RAN-CONTINUES-AGAIN", ge.decide_turn_end(rec, NOW)["decision"] == ge.CONTINUE)

    # --- a new work-unit packet starts a fresh worker (C23b) ---------------------------------
    # 2026-10-05 (m-3a1a8b1f7fed): WU-C was attached to a worker holding WU-A's 256k context and the
    # ceiling (256,403 < 300,000) resumed it. A packet set at an epoch >= the owner's epoch postdates
    # the owner, so the next turn is a fresh worker whatever the context size.
    pkt = {"path": "/x/WU-C.md", "sha256": "c" * 64, "bytes": 9, "set_at": NOW - 10}
    rec = running("m-wu", "s-wu", epoch=4, wu_packet=pkt, wu_packet_epoch=4)
    transcript("s-wu", [asst(NOW - 100, small)])
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-NEW-PACKET-ROTATES-FRESH", d["decision"] == ge.ROTATE and d["mechanism"] == ge.FRESH
          and "new work unit" in d["reason"] and d["evidence"].get("trigger") == "new_work_unit", d["reason"])
    # control: a worker launched for the current packet (owner epoch > packet epoch) keeps the ceiling rule
    rec = running("m-wu-cur", "s-wu-cur", epoch=5, wu_packet=pkt, wu_packet_epoch=4)
    transcript("s-wu-cur", [asst(NOW - 100, small)])
    check("V-EPOCH-SAME-PACKET-CONTINUES", ge.decide_turn_end(rec, NOW)["decision"] == ge.CONTINUE)
    rec = running("m-wu-big", "s-wu-big", epoch=5, wu_packet=pkt, wu_packet_epoch=4)
    transcript("s-wu-big", [asst(NOW - 100, big)])
    d = ge.decide_turn_end(rec, NOW)
    check("V-EPOCH-SAME-PACKET-CEILING-ROTATES", d["decision"] == ge.ROTATE
          and d["evidence"].get("trigger") == "economic_ceiling", d["reason"])
    # children and an in-flight continuation still win over the new packet
    transcript("s-wu-kid", [asst(NOW - 60, small, [bg])])
    rec = running("m-wu-kid", "s-wu-kid", epoch=4, wu_packet=pkt, wu_packet_epoch=4)
    check("V-EPOCH-NEW-PACKET-CHILD-STILL-HOLDS", ge.decide_turn_end(rec, NOW)["decision"] == ge.HOLD)
    rec = running("m-wu-fl", "s-wu-fl", epoch=4, wu_packet=pkt, wu_packet_epoch=4,
                  last_continuation_at=NOW - 30, last_continuation_session="s-wu-fl")
    transcript("s-wu-fl", [asst(NOW - 100, small)])
    check("V-EPOCH-NEW-PACKET-INFLIGHT-STILL-HOLDS", ge.decide_turn_end(rec, NOW)["decision"] == ge.HOLD)

    # --- the effect: exact argv, LAUNCHING at the same epoch, copy refused ------------------
    rec = running("m-eff", "abcdef12-0000-0000-0000-000000000000", epoch=3)
    seen = []
    runner = lambda argv, cwd: (seen.append(argv), type("R", (), {  # noqa: E731
        "returncode": 0, "stdout": "backgrounded · abcdef12 · m-eff-e3", "stderr": ""})())[1]
    dec = {"decision": ge.CONTINUE, "cause": ge.TURN_CONTINUATION, "reason": "t", "evidence": {"context_tokens": 1}}
    res = ge.continue_worker("m-eff", rec, prompt="/gsd-autonomous", decision=dec, runner=runner, now=NOW)
    after = gm.load("m-eff")
    check("V-EPOCH-RESUME-ARGV-HAS-NO-FLAGS",
          seen and seen[0][1:] == ["--bg", "--resume", "abcdef12-0000-0000-0000-000000000000", "/gsd-autonomous"],
          seen)
    check("V-EPOCH-CONTINUATION-SAME-EPOCH-LAUNCHING", res["ok"] and after["epoch"] == 3
          and after["state"] == gm.LAUNCHING and after["pending"]["bg_id"] == "abcdef12"
          and after["continuations"] == 1, after.get("state"))
    check("V-EPOCH-RESUMED-SESSION-IS-RECOGNISED",
          (gm.mission_for_session("abcdef12-0000-0000-0000-000000000000") or {}).get("mission_id") == "m-eff")
    acked = gm.ack_session("abcdef12-0000-0000-0000-000000000000", now=NOW + 5)
    check("V-EPOCH-ACK-RETURNS-TO-RUNNING-SAME-EPOCH", acked and acked["state"] == gm.RUNNING
          and acked["epoch"] == 3 and acked["iterations"] == rec.get("iterations", 0) + 1)
    rows = [e for e in lr.ledger_events("m-eff") if e.get("event") == "launch_cause"]
    check("V-EPOCH-CAUSE-RECORDED", rows and rows[-1]["cause"] == ge.TURN_CONTINUATION
          and rows[-1]["mechanism"] == ge.RESUME and rows[-1]["epoch"] == 3, rows[-1:])
    # F1: the continuation records where the work IS (the owner's transcript), and a transcript that
    # cannot tell (None) leaves the record's work_dir alone.
    orig_ewd = gm.effective_workdir
    try:
        gm.effective_workdir = lambda sid, cwd, ws=None: str(PROJ)
        rec = running("m-wd", "77777777-0000-0000-0000-000000000000", epoch=1, work_dir=TMP)
        ge.continue_worker("m-wd", rec, prompt="/x", decision=dec, runner=runner, now=NOW)
        check("V-EPOCH-CONTINUATION-RECORDS-WORK-DIR", gm.load("m-wd").get("work_dir") == str(PROJ),
              gm.load("m-wd").get("work_dir"))
        gm.effective_workdir = lambda sid, cwd, ws=None: None
        rec = running("m-wd0", "78787878-0000-0000-0000-000000000000", epoch=1, work_dir=TMP)
        ge.continue_worker("m-wd0", rec, prompt="/x", decision=dec, runner=runner, now=NOW)
        check("V-EPOCH-CONTINUATION-UNKNOWN-WORK-DIR-KEPT", gm.load("m-wd0").get("work_dir") == TMP)
    finally:
        gm.effective_workdir = orig_ewd

    # a concurrent supervisor that observed RUNNING at the same epoch loses its CAS after the claim
    rec = running("m-race", "11111111-0000-0000-0000-000000000000", epoch=2)
    ge.continue_worker("m-race", rec, prompt="/x", decision=dec, runner=runner, now=NOW)
    try:
        gm.transition("m-race", expect_epoch=2, expect_state=gm.RUNNING, event="rival_replace",
                      state=gm.LAUNCHING, epoch=3, now=NOW)
        check("V-EPOCH-RIVAL-SUPERVISOR-LOSES-CAS", False, "rival claimed epoch 3 beside the resume")
    except gm.CasConflict:
        check("V-EPOCH-RIVAL-SUPERVISOR-LOSES-CAS", True)

    rec = running("m-copy", "22222222-0000-0000-0000-000000000000", epoch=1)
    stopped = []
    copy_runner = lambda argv, cwd: type("R", (), {"returncode": 0, "stderr": "",  # noqa: E731
        "stdout": "note: background session 22222222 keeps its own saved options, so the flags you "
                  "passed started a copy as 9f9f9f9f."})()
    res = ge.continue_worker("m-copy", rec, prompt="/x", decision=dec, runner=copy_runner,
                             stop_runner=lambda a: stopped.append(a), now=NOW)
    after = gm.load("m-copy")
    check("V-EPOCH-COPY-REFUSED-AND-STOPPED", not res["ok"] and stopped and stopped[0][-1] == "9f9f9f9f"
          and after["pending"].get("failed"), res)
    plan = gm.plan_next(after, NOW + 1, [])
    check("V-EPOCH-FAILED-CONTINUATION-IS-REPLACED", plan["action"] == "replace", plan)
    check("V-EPOCH-FAILED-CONTINUATION-CAUSE",
          ge.cause_for("replace", plan["reason"], after)["cause"] == ge.CONTINUATION_FAILED)

    # --- cause_for names every fresh launch -------------------------------------------------
    check("V-EPOCH-CAUSE-INITIAL", ge.cause_for("launch", "prepared", {"state": "PREPARED"})["cause"] == ge.INITIAL)
    check("V-EPOCH-CAUSE-RENEWAL", ge.cause_for("launch", "p", {"renewed_from": "m-x"})["cause"] == ge.MISSION_RENEWAL)
    check("V-EPOCH-CAUSE-RETRY", ge.cause_for("replace", "start ack overdue",
                                              {"state": "LAUNCHING", "pending": {"kind": "worker_start"}})["cause"] == ge.LAUNCH_RETRY)
    check("V-EPOCH-CAUSE-RECOVERY", ge.cause_for("replace", "owner dead: host lists session stopped",
                                                 {"state": "RUNNING"})["cause"] == ge.PROCESS_RECOVERY)
    check("V-EPOCH-CAUSE-UNKNOWN-IS-AN-ANSWER", ge.cause_for("replace", "???", {"state": "RUNNING"})["cause"] == ge.UNKNOWN)

    # --- S7 identity ------------------------------------------------------------------------
    (Path(TMP) / ".git").mkdir(exist_ok=True)
    base = {"mission_id": "m-id", "cwd": TMP, "epoch": 2, "owner": None,
            "pending": {"kind": "worker_start", "epoch": 2}}
    check("V-EPOCH-IDENTITY-OK", ge.identity_check(base, "s", TMP)["verdict"] == "OK")
    check("V-EPOCH-IDENTITY-WRONG-CWD", ge.identity_check(base, "s", str(PROJ))["verdict"] == "MISMATCH")
    check("V-EPOCH-IDENTITY-STALE-EPOCH",
          ge.identity_check({**base, "pending": {"kind": "worker_start", "epoch": 1}}, "s", TMP)["verdict"] == "MISMATCH")
    check("V-EPOCH-IDENTITY-UNKNOWN", ge.identity_check(base, "s", None)["verdict"] == "UNKNOWN")

    # --- G3 compaction ----------------------------------------------------------------------
    rec = running("m-cmp", "s-cmp")
    ge.on_session_start(rec, "s-cmp", "compact", TMP, first=False)
    ge.on_session_start(rec, "s-cmp", "resume", TMP, first=False)
    rows = [e for e in lr.ledger_events("m-cmp") if e.get("event") == "epoch_compacted"]
    check("V-EPOCH-COMPACTION-OBSERVED-ONCE", len(rows) == 1 and rows[0]["requested"] is False, rows)

    # --- G4 epochs view + historical classification -----------------------------------------
    mid = "m-view"
    for row in [
        {"event": "launch_claimed", "epoch": 1, "reason": "armed"},
        {"event": "worker_acked", "epoch": 1, "worker": "w1"},
        {"event": "turn_continued", "epoch": 1, "worker": "w1"},
        {"event": "worker_acked", "epoch": 1, "worker": "w1"},
        {"event": "epoch_compacted", "epoch": 1, "worker": "w1"},
        {"event": "launch_claimed", "epoch": 2, "reason": "owner's turn ended without completion: x"},
        {"event": "worker_acked", "epoch": 2, "worker": "w2"},
        {"event": "launch_claimed", "epoch": 3, "reason": "owner's turn ended without completion: x"},
        {"event": "worker_adopted", "epoch": 3, "worker": "w3"},
        {"event": "launch_claimed", "epoch": 4, "reason": "owner dead: gone"},
        {"event": "mission_halted", "epoch": 4},
    ]:
        lr.ledger_append(mid, row.pop("event"), mission_id=mid, **row)
    (Path(TMP) / "mission-wall-w2-e2.flag").write_text("1")   # w2 crossed its wall in epoch 2
    eps = ge.epochs(mid)
    check("V-EPOCH-VIEW-COUNTS", len(eps) == 4 and eps[0]["turns"] == 2 and eps[0]["continuations"] == 1
          and eps[0]["compactions"] == 1, [(e["epoch"], e["turns"], e["continuations"]) for e in eps])
    check("V-EPOCH-VIEW-CAUSES", [e["start_cause"] for e in eps] ==
          [ge.INITIAL, ge.TURN_CONTINUATION, ge.CONTEXT_ROTATION, ge.PROCESS_RECOVERY],
          [e["start_cause"] for e in eps])
    check("V-EPOCH-VIEW-WALL-BASIS", eps[2]["basis"] == "reason+wall_witness" and eps[1]["wall"] is True)
    check("V-EPOCH-VIEW-END-CAUSE", eps[0]["end_cause"] == ge.TURN_CONTINUATION and eps[3]["end_cause"] == "HALTED")

    # --- supervise end to end: the relay branch decides continue / rotate / hold --------------
    def host(sid, status="idle"):
        return [{"sessionId": sid, "id": sid[:8], "status": status, "kind": "background",
                 "pid": 4242, "name": "x"}]

    def sup(sid, fp="fp-A", **kw):
        calls = {"run": [], "stop": []}

        def runner(argv, cwd):
            calls["run"].append(argv)
            name = argv[argv.index("-n") + 1] if "-n" in argv else sid[:8]
            short = argv[3][:8] if "--resume" in argv else "fe5e5e5e"
            return type("R", (), {"returncode": 0, "stderr": "",
                                  "stdout": f"backgrounded · {short} · {name}"})()
        gsd = kw.get("gsd") or {"outcome": "OK"}
        rows = gm.supervise(now=kw.get("now", NOW), sessions=kw.get("sessions") or host(sid),
                            gsd_status=lambda cwd, workstream=None: gsd,
                            runner=runner, stop_runner=lambda a: calls["stop"].append(a),
                            pid_alive=lambda p: False, fingerprint=lambda wd: fp)
        return rows, calls

    for m in gm.all_missions():   # the unit cases above left RUNNING records; retire them
        if m["state"] not in gm.TERMINAL:
            gm.transition(m["mission_id"], expect_epoch=m["epoch"], expect_state=m["state"],
                          event="t_retire", state=gm.HALTED, now=NOW)

    sid = "aaaa1111-0000-0000-0000-000000000000"
    running("m-s1", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small)])
    rows, calls = sup(sid)
    r = next(x for x in rows if x["mission_id"] == "m-s1")
    after = gm.load("m-s1")
    check("V-EPOCH-SUP-CONTINUES-SAME-SESSION", r.get("action") == "continue" and calls["run"]
          and calls["run"][0][1:4] == ["--bg", "--resume", sid] and after["epoch"] == 1
          and after["state"] == gm.LAUNCHING, (r.get("action"), calls["run"][:1]))
    check("V-EPOCH-SUP-STOPS-BEFORE-RESUME", calls["stop"] and calls["stop"][0][-1] == sid[:8], calls["stop"])
    check("V-EPOCH-SUP-CONTINUATION-COUNTED-BY-PROGRESS", (after.get("progress") or {}).get("fp") == "fp-A")

    # --- route admission on the continuation (review F2, 2026-10-06) ----------------------------
    # The continuation sends the compiled packet too. Its admitted session may continue (the admission
    # is already consumed by the launch that started it: control); a packet edited in place since
    # admission must not be sent, and nothing is launched instead.
    wu, rt = Path(TMP) / "WU-F2.md", Path(TMP) / "route-F2.json"
    wu.write_text("# F2\n", encoding="utf-8")
    rt.write_text("{}", encoding="utf-8")
    dg = gm._packet_digest
    adm = {"verdict": "ADMISSIBLE", "packet_sha256": dg(str(wu)), "route_path": str(rt),
           "route_file_sha256": dg(str(rt)), "consumed_epoch": 1,
           "envelope": {"target": 1, "warn": 1, "stop": 1, "calls": 1}}
    pk = {"path": str(wu), "sha256": dg(str(wu)), "bytes": 5, "set_at": NOW - 50}
    for mid_, sid_ in (("m-f2", "bbbb2222-0000-0000-0000-000000000000"),
                       ("m-f2e", "cccc3333-0000-0000-0000-000000000000")):
        for m in gm.all_missions():
            if m["state"] not in gm.TERMINAL:
                gm.transition(m["mission_id"], expect_epoch=m["epoch"], expect_state=m["state"],
                              event="t_retire", state=gm.HALTED, now=NOW)
        if mid_ == "m-f2e":
            wu.write_text("# F2 edited in place, never admitted\n", encoding="utf-8")
        running(mid_, sid_, epoch=2, wu_packet=pk, wu_packet_epoch=1, admission=adm)
        transcript(sid_, [asst(NOW - 100, small)])
        rows, calls = sup(sid_)
        r = next(x for x in rows if x["mission_id"] == mid_)
        if mid_ == "m-f2":
            check("V-EPOCH-ADMITTED-PACKET-CONTINUES", r.get("action") == "continue" and calls["run"]
                  and "--resume" in calls["run"][0], (r.get("action"), r.get("why")))
        else:
            check("V-EPOCH-EDITED-PACKET-NOT-CONTINUED", r.get("action") == "continue_refused_admission"
                  and not calls["run"] and gm.load(mid_)["epoch"] == 2
                  and any(e.get("event") == "continue_refused_admission" for e in lr.ledger_events(mid_)),
                  (r.get("action"), r.get("why"), calls["run"][:1]))

    sid = "bbbb2222-0000-0000-0000-000000000000"
    running("m-s2", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small)])
    (Path(TMP) / f"mission-wall-{sid}-e1.flag").write_text("1")
    rows, calls = sup(sid)
    r = next(x for x in rows if x["mission_id"] == "m-s2")
    after = gm.load("m-s2")
    causes = [e for e in lr.ledger_events("m-s2") if e.get("event") == "launch_cause"]
    check("V-EPOCH-SUP-WALL-LAUNCHES-FRESH", calls["run"] and "--resume" not in calls["run"][0]
          and after["epoch"] == 2 and r.get("cause") == ge.CONTEXT_ROTATION, (r.get("cause"), after["epoch"]))
    check("V-EPOCH-SUP-FRESH-CAUSE-LEDGERED", causes and causes[-1]["cause"] == ge.CONTEXT_ROTATION
          and causes[-1]["mechanism"] == ge.FRESH and causes[-1]["epoch"] == 2
          and causes[-1].get("trigger") == "wall", causes[-1:])

    sid = "cccc3333-0000-0000-0000-000000000000"
    running("m-s3", sid, epoch=1)
    transcript(sid, [asst(NOW - 60, small, [("toolu_k", "Bash", {"run_in_background": True})])])
    rows, calls = sup(sid)
    r = next(x for x in rows if x["mission_id"] == "m-s3")
    check("V-EPOCH-SUP-CHILD-HOLDS-NOTHING-STOPPED", not calls["stop"] and not calls["run"]
          and gm.load("m-s3")["state"] == gm.RUNNING and "background child" in (r.get("held") or ""), r)

    sid = "dddd4444-0000-0000-0000-000000000000"
    running("m-s4", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small)])
    os.environ["CPP_MISSION_CONTINUATION"] = "off"
    try:
        rows, calls = sup(sid)
    finally:
        os.environ.pop("CPP_MISSION_CONTINUATION", None)
    check("V-EPOCH-SUP-KILL-SWITCH-IS-TODAY", calls["run"] and "--resume" not in calls["run"][0]
          and gm.load("m-s4")["epoch"] == 2 and next(x for x in rows if x["mission_id"] == "m-s4").get("cause")
          == ge.TURN_CONTINUATION)

    # --- GSD's own next action rides every wake (m-b8541432cbf9, 2026-10-18) ------------------
    # GSD answered "phase 1: 3 plans, 0 summaries -> /gsd-execute-phase 1" on every pass; the worker
    # was woken with the bare resume command, read one phase directory as "the milestone's only
    # phase", answered "nothing to run" three times and the mission halted no_progress.
    nxt = {"outcome": "OK", "reason": "1/7 phases complete",
           "next": {"phase": "2", "phase_name": "Row 24 freshness window", "action": "discuss",
                    "command": "/gsd-discuss-phase 2", "reason": "Unblocked, ready to gather context"}}
    mgr = {"recommended_actions": [{"phase": "1", "phase_name": "Row 59 model turn", "action": "execute",
                                    "reason": "3 plans ready, dependencies met",
                                    "command": "/gsd-execute-phase 1"}]}
    na = getattr(lr, "next_action", lambda data: None)
    check("V-EPOCH-GSD-NEXT-READ-FROM-MANAGER", (na(mgr) or {}).get("command") == "/gsd-execute-phase 1"
          and na({"recommended_actions": []}) is None and na({}) is None, na(mgr))
    sid = "eeee5555-0000-0000-0000-000000000000"
    running("m-gf1", sid, epoch=1, progress={"fp": "fp-0", "stalls": 0, "measured": True})
    transcript(sid, [asst(NOW - 100, small)])
    rows, calls = sup(sid, fp="fp-B", gsd=nxt)
    sent = calls["run"][0][-1] if calls["run"] else ""
    check("V-EPOCH-GSD-FACT-ON-CONTINUATION", "--resume" in (calls["run"][0] if calls["run"] else [])
          and "/gsd-discuss-phase 2" in sent and "Row 24 freshness window" in sent, sent[:300])
    sid = "ffff6666-0000-0000-0000-000000000000"
    running("m-gf2", sid, epoch=1, progress={"fp": "fp-0", "stalls": 0, "measured": True})
    transcript(sid, [asst(NOW - 100, small)])
    rows, calls = sup(sid, fp="fp-B")
    check("V-EPOCH-GSD-FACT-ABSENT-PROMPT-UNCHANGED", calls["run"] and calls["run"][0][-1] == "/gsd-autonomous",
          calls["run"][0][-1:] if calls["run"] else None)

    # --- a continuation that changed nothing is not resumed again (same incident) ---------------
    # The resumed session keeps its wrong belief; a fresh worker reads the card and GSD's answer.
    sid = "abab7777-0000-0000-0000-000000000000"
    running("m-st1", sid, epoch=1, progress={"fp": "fp-S", "stalls": 0, "measured": True},
            last_continuation_at=NOW - 300, last_continuation_session=sid)
    transcript(sid, [asst(NOW - 100, small)])
    rows, calls = sup(sid, fp="fp-S", gsd=nxt)
    r = next(x for x in rows if x["mission_id"] == "m-st1")
    check("V-EPOCH-STALLED-CONTINUATION-GOES-FRESH", calls["run"] and "--resume" not in calls["run"][0]
          and gm.load("m-st1")["epoch"] == 2, (r.get("action"), r.get("turn_end"), calls["run"][:1]))
    check("V-EPOCH-GSD-FACT-ON-FRESH-LAUNCH", calls["run"] and "/gsd-discuss-phase 2" in calls["run"][0][-1],
          calls["run"][0][-1][:300] if calls["run"] else None)
    sid = "cdcd8888-0000-0000-0000-000000000000"
    running("m-st2", sid, epoch=1, progress={"fp": "fp-S", "stalls": 0, "measured": True},
            last_continuation_at=NOW - 300, last_continuation_session=sid)
    transcript(sid, [asst(NOW - 100, small)])
    rows, calls = sup(sid, fp="fp-T", gsd=nxt)
    check("V-EPOCH-PROGRESSING-CONTINUATION-STAYS", calls["run"] and "--resume" in calls["run"][0]
          and gm.load("m-st2")["epoch"] == 1, calls["run"][:1])

    # e9 (T5) contract: a loop that never changes the tree still HALTs, resumed or fresh.
    def idle_loop(mid, sid):
        running(mid, sid, epoch=1)
        t, cur = NOW, sid
        for i in range(8):
            transcript(cur, [asst(t - 100 + i, small)])
            sup(cur, fp="fp-SAME", now=t)
            rec5 = gm.load(mid)
            if rec5["state"] == gm.HALTED:
                return "no_progress" in (rec5.get("reason") or "") or any(
                    "no_progress" in str(e.get("reason")) for e in lr.ledger_events(mid)), (i, rec5["state"])
            if rec5["state"] == gm.LAUNCHING:   # the printed worker acks, then its turn runs and ends
                bg = (rec5.get("pending") or {}).get("bg_id") or cur[:8]
                cur = bg + cur[len(bg):] if cur.startswith(bg) else bg + "-0000-0000-0000-000000000000"
                gm.ack_session(cur, now=t + 1)
                t += 120
                transcript(cur, [asst(t - 10, small)])
            t += 60
        return False, (i, gm.load(mid)["state"])

    os.environ["CPP_STALLED_CONTINUATION_FRESH"] = "off"
    try:
        halted, ev = idle_loop("m-s5", "eeee5555-0000-0000-0000-000000000000")
    finally:
        os.environ.pop("CPP_STALLED_CONTINUATION_FRESH", None)
    check("V-EPOCH-SUP-SAME-SESSION-LOOP-STILL-HALTS", halted, ev)
    halted, ev = idle_loop("m-s6", "eeee6666-0000-0000-0000-000000000000")
    check("V-EPOCH-SUP-STALLED-FRESH-LOOP-STILL-HALTS", halted, ev)

    # --- a finished turn the host lists `done` is a turn end, not a death (m-47fe0c6cb54a) -----
    def listed(sid, state):
        return [{"sessionId": sid, "id": sid[:8], "state": state, "kind": "background", "pid": 4242,
                 "name": "x"}]

    sid = "d0d0d0d0-0000-0000-0000-000000000000"
    running("m-done", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small, stop="end_turn")])
    rows, calls = sup(sid, sessions=listed(sid, "done"))
    r = next(x for x in rows if x["mission_id"] == "m-done")
    check("V-EPOCH-DONE-END-TURN-CONTINUES", r.get("action") == "continue"
          and any(sid in a and "--resume" in a for a in calls["run"]) and gm.load("m-done")["epoch"] == 1,
          (r.get("action"), r.get("turn_end")))
    sid = "d1d1d1d1-0000-0000-0000-000000000000"
    running("m-done2", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small, stop="tool_use")])
    rows, calls = sup(sid, sessions=listed(sid, "done"))
    r = next(x for x in rows if x["mission_id"] == "m-done2")
    check("V-EPOCH-DONE-MIDTURN-IS-RECOVERY", r.get("cause") == ge.PROCESS_RECOVERY
          and gm.load("m-done2")["epoch"] == 2, (r.get("action"), r.get("cause")))
    sid = "d2d2d2d2-0000-0000-0000-000000000000"
    running("m-fail", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small, stop="end_turn")])
    rows, calls = sup(sid, sessions=listed(sid, "failed"))
    r = next(x for x in rows if x["mission_id"] == "m-fail")
    check("V-EPOCH-FAILED-IS-RECOVERY", r.get("cause") == ge.PROCESS_RECOVERY, (r.get("action"), r.get("cause")))

    # --- crash consistency: every death point resolves to one owner or an explicit halt ------
    # supervise() passes over EVERY mission in the test state; each assertion below counts only the
    # launches of its own mission (by the worker name or the resumed session id), never the total.
    def mine(calls, mid, sid):
        return [a for a in calls["run"] if any(str(x).startswith(mid + "-e") for x in a) or sid in a]

    def stopped_host(sid):
        return [{"sessionId": sid, "id": sid[:8], "state": "stopped", "kind": "background",
                 "pid": 4242, "name": "x"}]

    # (1) died AFTER stopping the owner, BEFORE the claim: record still RUNNING, host says stopped
    sid = "f1f1f1f1-0000-0000-0000-000000000000"
    running("m-c1", sid, epoch=1)
    transcript(sid, [asst(NOW - 100, small)])
    rows, calls = sup(sid, sessions=stopped_host(sid))
    r = next(x for x in rows if x["mission_id"] == "m-c1")
    check("V-EPOCH-CRASH-AFTER-STOP-RECOVERS-FRESH", gm.load("m-c1")["epoch"] == 2
          and r.get("cause") == ge.PROCESS_RECOVERY and len(mine(calls, "m-c1", sid)) == 1,
          (r.get("action"), r.get("cause")))

    # (2) died AFTER the claim, BEFORE the wake: LAUNCHING same epoch, session still stopped
    sid = "f2f2f2f2-0000-0000-0000-000000000000"
    running("m-c2", sid, epoch=1)
    rec = gm.load("m-c2")
    gm.transition("m-c2", expect_epoch=1, expect_state=gm.RUNNING, event="turn_continued", now=NOW,
                  state=gm.LAUNCHING, owner=None, previous_owner=rec["owner"], last_continuation_at=NOW,
                  pending={"kind": "turn_continuation", "epoch": 1, "bg_id": sid[:8], "session_id": sid,
                           "requested_at": NOW, "deadline": NOW + gm.START_DEADLINE_S})
    rows, calls = sup(sid, sessions=stopped_host(sid), now=NOW + 60)
    check("V-EPOCH-CRASH-AFTER-CLAIM-AWAITS-DEADLINE", not mine(calls, "m-c2", sid)
          and gm.load("m-c2")["state"] == gm.LAUNCHING)
    rows, calls = sup(sid, sessions=stopped_host(sid), now=NOW + gm.START_DEADLINE_S + 60)
    r = next(x for x in rows if x["mission_id"] == "m-c2")
    check("V-EPOCH-CRASH-AFTER-CLAIM-REPLACED-AS-FAILED-CONTINUATION", gm.load("m-c2")["epoch"] == 2
          and r.get("cause") == ge.CONTINUATION_FAILED and len(mine(calls, "m-c2", sid)) == 1,
          (r.get("cause"), gm.load("m-c2")["epoch"], len(mine(calls, "m-c2", sid))))

    # (3) died AFTER the wake, BEFORE its ack: the host lists the SAME session working -> adopted,
    # same epoch, no second worker
    sid = "f3f3f3f3-0000-0000-0000-000000000000"
    running("m-c3", sid, epoch=1)
    rec = gm.load("m-c3")
    gm.transition("m-c3", expect_epoch=1, expect_state=gm.RUNNING, event="turn_continued", now=NOW,
                  state=gm.LAUNCHING, owner=None, previous_owner=rec["owner"], last_continuation_at=NOW,
                  pending={"kind": "turn_continuation", "epoch": 1, "bg_id": sid[:8], "session_id": sid,
                           "requested_at": NOW, "deadline": NOW + gm.START_DEADLINE_S})
    rows, calls = sup(sid, sessions=host(sid, status="busy"), now=NOW + 60)
    after = gm.load("m-c3")
    check("V-EPOCH-CRASH-AFTER-WAKE-ADOPTS-SAME-SESSION", after["state"] == gm.RUNNING and after["epoch"] == 1
          and after["owner"]["session_id"] == sid and not mine(calls, "m-c3", sid), (after["state"], after["epoch"]))

    # (4) budget expires while the continuation is in flight: halted, and the woken session reaped
    sid = "f4f4f4f4-0000-0000-0000-000000000000"
    running("m-c4", sid, epoch=1, max_hours=1)
    rec = gm.load("m-c4")
    gm.transition("m-c4", expect_epoch=1, expect_state=gm.RUNNING, event="turn_continued", now=NOW,
                  state=gm.LAUNCHING, owner=None, previous_owner=rec["owner"], last_continuation_at=NOW,
                  pending={"kind": "turn_continuation", "epoch": 1, "bg_id": sid[:8], "session_id": sid,
                           "requested_at": NOW, "deadline": NOW + gm.START_DEADLINE_S})
    woke = [{"sessionId": sid, "id": sid[:8], "status": "busy", "kind": "background", "pid": 1,
             "name": "m-c4-e1"}]
    rows, calls = sup(sid, sessions=woke, now=NOW + 7200)
    check("V-EPOCH-BUDGET-DURING-CONTINUATION-HALTS-AND-REAPS", gm.load("m-c4")["state"] == gm.HALTED
          and any(a[-1] == sid[:8] for a in calls["stop"]) and not mine(calls, "m-c4", sid),
          (gm.load("m-c4")["state"], calls["stop"]))

    # --- the wall is enforced, not requested (m-916e905e23d4 worked 3.5 h past it) ----------
    def wall_flag(sid, epoch, asked_at_s, n=1, legacy=False):
        p = Path(TMP) / f"mission-wall-{sid}-e{epoch}.flag"
        p.write_text(str(int(asked_at_s * 1000)) if legacy else
                     json.dumps({"asked_at": asked_at_s * 1000, "pct": 31, "n": n}))
        if legacy:
            os.utime(p, (asked_at_s, asked_at_s))

    sid = "e1e1e1e1-0000-0000-0000-000000000000"
    running("m-wo", sid, epoch=1)
    wall_flag(sid, 1, NOW - 600)
    check("V-EPOCH-WALL-WITHIN-GRACE", ge.wall_overdue(gm.load("m-wo"), NOW) is None)
    wall_flag(sid, 1, NOW - ge.WALL_GRACE_S - 60, n=4)
    over = ge.wall_overdue(gm.load("m-wo"), NOW)
    check("V-EPOCH-WALL-OVERDUE", over and over["overdue_s"] == 60 and over["notices"] == 4, over)
    wall_flag(sid, 1, NOW - ge.WALL_GRACE_S - 60, legacy=True)
    check("V-EPOCH-WALL-OVERDUE-LEGACY-FLAG", ge.wall_overdue(gm.load("m-wo"), NOW) is not None)
    check("V-EPOCH-WALL-NO-FLAG-NOT-OVERDUE", ge.wall_overdue(running("m-wo0", "nf", epoch=1), NOW) is None)

    sid = "e2e2e2e2-0000-0000-0000-000000000000"
    running("m-enf", sid, epoch=1)
    transcript(sid, [asst(NOW - 30, small)])
    wall_flag(sid, 1, NOW - ge.WALL_GRACE_S - 120)
    rows, calls = sup(sid, sessions=host(sid, status="busy"))
    r = next(x for x in rows if x["mission_id"] == "m-enf")
    causes = [e for e in lr.ledger_events("m-enf") if e.get("event") == "launch_cause"]
    check("V-EPOCH-SUP-WALL-ENFORCED-ROTATES", gm.load("m-enf")["epoch"] == 2 and any(
        a[-1] == sid[:8] for a in calls["stop"]) and causes and causes[-1]["cause"] == ge.CONTEXT_ROTATION
        and causes[-1].get("trigger") == "wall_enforced", (r.get("action"), causes[-1:]))
    sid = "e3e3e3e3-0000-0000-0000-000000000000"
    running("m-enf2", sid, epoch=1)
    transcript(sid, [asst(NOW - 30, small)])
    wall_flag(sid, 1, NOW - 300)
    rows, calls = sup(sid, sessions=host(sid, status="busy"))
    check("V-EPOCH-SUP-WALL-WITHIN-GRACE-LEFT-ALONE", gm.load("m-enf2")["epoch"] == 1
          and not any(a[-1] == sid[:8] for a in calls["stop"]))
    sid = "e4e4e4e4-0000-0000-0000-000000000000"
    running("m-enf3", sid, epoch=1)
    transcript(sid, [asst(NOW - 30, small)])
    wall_flag(sid, 1, NOW - ge.WALL_GRACE_S - 120)
    rows, calls = sup(sid, sessions=[{"sessionId": "someone-else", "id": "zz", "status": "busy"}])
    check("V-EPOCH-SUP-UNKNOWN-OWNER-NEVER-FORCED", gm.load("m-enf3")["epoch"] == 1
          and not any(a[-1] == sid[:8] for a in calls["stop"]))

    # --- certify: a rotation counts only with every independent witness ---------------------
    def cert_fixture(mid, w_prev, wall_text=True, record_cause=True):
        running(mid, "x", epoch=1)
        for row in [{"event": "launch_claimed", "epoch": 1, "reason": "armed"},
                    {"event": "worker_acked", "epoch": 1, "worker": w_prev},
                    {"event": "launch_claimed", "epoch": 2, "reason": "owner's turn ended without completion: x"},
                    {"event": "worker_acked", "epoch": 2, "worker": w_prev + "-next"}]:
            lr.ledger_append(mid, row.pop("event"), mission_id=mid, **row)
        if record_cause:
            lr.ledger_append(mid, "launch_cause", mission_id=mid, epoch=2, cause=ge.CONTEXT_ROTATION,
                             mechanism=ge.FRESH, trigger="wall")
        (Path(TMP) / f"mission-wall-{w_prev}-e1.flag").write_text("1")
        transcript(w_prev, [asst(NOW - 50, small, text=("CONTEXT WALL — 30% used" if wall_text else "working"))])

    cert_fixture("m-cert", "cw1")
    c1 = ge.certify("m-cert", commits=lambda wd, s, u: 3)
    check("V-EPOCH-CERTIFY-POSITIVE-CONTROL", c1["rotations_certified"] == 1, c1["epochs"][-1].get("rotation"))
    check("V-EPOCH-CERTIFY-NEEDS-USEFUL-WORK",
          ge.certify("m-cert", commits=lambda wd, s, u: 0)["rotations_certified"] == 0)
    cert_fixture("m-cert2", "cw2", wall_text=False)
    check("V-EPOCH-CERTIFY-NEEDS-PREDECESSOR-TRANSCRIPT",
          ge.certify("m-cert2", commits=lambda wd, s, u: 3)["rotations_certified"] == 0)
    cert_fixture("m-cert3", "cw3", record_cause=False)
    check("V-EPOCH-CERTIFY-NEEDS-RECORDED-CAUSE",
          ge.certify("m-cert3", commits=lambda wd, s, u: 3)["rotations_certified"] == 0)
    answers = iter([[{"name": "m-cert-e2", "state": "working", "id": "a"}], None])
    gm.transition("m-cert", expect_epoch=1, expect_state=gm.RUNNING, event="t_end", state=gm.HALTED, now=NOW)
    n = ge.watch("m-cert", every_s=0, max_s=5, host=lambda: next(answers, None))
    c1 = ge.certify("m-cert", commits=lambda wd, s, u: 3)
    check("V-EPOCH-WATCH-SAMPLES-UNTIL-TERMINAL", n == 1 and c1["owner_samples"]["answered"] == 1
          and c1["owner_samples"]["max_live_workers"] == 1, c1["owner_samples"])

    # --- an Owner decision is durable mission state and reaches a worker blocked on it --------
    dsid = "dec1dec1-0000-0000-0000-000000000000"
    running("m-dec", dsid, epoch=1)
    dcalls = {"run": [], "stop": []}

    def drun(argv, cwd):
        dcalls["run"].append(argv)
        return type("R", (), {"returncode": 0, "stderr": "", "stdout": f"backgrounded · {dsid[:8]} · m-dec-e1"})()

    dkw = dict(runner=drun, stop_runner=lambda a: dcalls["stop"].append(a), pid_alive=lambda p: False,
               host_fetch=lambda: [], now=NOW)
    out = gm.deliver_decision("m-dec", "Decision B: ship the 7-character name", decision_id="B", sessions=host(dsid),
                              **dkw)
    after = gm.load("m-dec")
    check("V-DECIDE-RECORDED-ON-MISSION", out["recorded"] and [d["id"] for d in after["decisions"]] == ["B"]
          and "DECISION B: Decision B: ship the 7-character name" in after["directives"], after.get("directives"))
    check("V-DECIDE-STOPS-THEN-RESUMES-SAME-SESSION", out["woke"].get("ok") and dcalls["stop"]
          and dcalls["stop"][0][-1] == dsid[:8] and dcalls["run"][0][1:4] == ["--bg", "--resume", dsid]
          and "OWNER DECISION B" in dcalls["run"][0][-1], (out["woke"], dcalls["run"][:1]))
    check("V-DECIDE-RESEND-IS-NOOP", (lambda r: not r["recorded"] and len(dcalls["run"]) == 1)(
        gm.deliver_decision("m-dec", "Decision B: ship the 7-character name", decision_id="B",
                            sessions=host(dsid), **dkw)))
    try:
        gm.deliver_decision("m-dec", "other text", decision_id="B", sessions=host(dsid), **dkw)
        check("V-DECIDE-SAME-ID-OTHER-TEXT-REFUSED", False, "accepted")
    except gm.MissionError:
        check("V-DECIDE-SAME-ID-OTHER-TEXT-REFUSED", True)
    # control: with no live owner the decision is still recorded and the next card carries it (no wake)
    running("m-dec2", "dec2dec2-0000-0000-0000-000000000000", epoch=1)
    out2 = gm.deliver_decision("m-dec2", "first answer", decision_id="A", sessions=[], **dkw)
    out3 = gm.deliver_decision("m-dec2", "better answer", decision_id="C", supersedes="A", wake=False, **dkw)
    after2 = gm.load("m-dec2")
    live_lines = [x for x in after2["directives"] if x.startswith("DECISION ")]
    check("V-DECIDE-NO-LIVE-OWNER-STILL-RECORDED", out2["recorded"] and not out2["woke"]["ok"], out2["woke"])
    check("V-DECIDE-SUPERSEDED-DROPPED-FROM-CARD", out3["recorded"] and live_lines == ["DECISION C: better answer"],
          live_lines)
    try:
        gm.deliver_decision("m-dec2", "x", supersedes="nope", wake=False, **dkw)
        check("V-DECIDE-UNKNOWN-SUPERSEDES-REFUSED", False, "accepted")
    except gm.MissionError:
        check("V-DECIDE-UNKNOWN-SUPERSEDES-REFUSED", True)
    try:
        gm.deliver_decision("m-dec2", "   ", wake=False, **dkw)
        check("V-DECIDE-EMPTY-REFUSED", False, "accepted")
    except gm.MissionError:
        check("V-DECIDE-EMPTY-REFUSED", True)
    gm.transition("m-dec2", expect_epoch=after2["epoch"], expect_state=after2["state"], event="t_end",
                  state=gm.HALTED, now=NOW)
    try:
        gm.deliver_decision("m-dec2", "late", wake=False, **dkw)
        check("V-DECIDE-TERMINAL-MISSION-REFUSED", False, "accepted")
    except gm.MissionError:
        check("V-DECIDE-TERMINAL-MISSION-REFUSED", True)
    # the real CLI parses and reaches the handler (no-wake: nothing launches)
    import subprocess
    running("m-dec3", "dec3dec3-0000-0000-0000-000000000000", epoch=1)
    cp = subprocess.run([sys.executable, str(Path(gm.__file__)), "decide", "--mission", "m-dec3", "--id", "B",
                         "--text", "cli answer", "--no-wake"], capture_output=True, text=True, timeout=60)
    check("V-DECIDE-CLI-RECORDS", cp.returncode == 0 and "DECISION RECORDED" in cp.stdout
          and [d["id"] for d in gm.load("m-dec3")["decisions"]] == ["B"], (cp.returncode, cp.stdout, cp.stderr[-200:]))

    # S5: any transition row into a terminal state closes the epoch; a row that only mentions one does not
    t0, t1 = "2026-01-01T00:00:00+00:00", "2026-01-01T01:00:00+00:00"
    ev_s5 = [{"mission_id": "m-s5t", "event": "launch_claimed", "epoch": 1, "ts": t0},
             {"mission_id": "m-s5t", "event": "slim_worker_finished", "state": "COMPLETED", "seq": 4, "ts": t1}]
    e_s5 = ge.epochs("m-s5t", ev_s5)
    check("V-EPOCH-SLIM-FINISHED-CLOSES", len(e_s5) == 1 and e_s5[0]["end"] == t1 and e_s5[0]["end_cause"] == "COMPLETED"
          and e_s5[0]["end_event"] == "slim_worker_finished", e_s5)
    e_nr = ge.epochs("m-s5t", [ev_s5[0], {**ev_s5[1], "seq": None}])
    check("V-EPOCH-STATE-MENTION-NO-SEQ-NOT-TERMINAL", len(e_nr) == 1 and e_nr[0]["end"] is None, e_nr)

    c = ge.census()
    check("V-EPOCH-CENSUS-SEPARATES-COUNTERS",
          c["fresh_worker_sessions"] >= 4 and c["context_rotations"] >= 1 and c["same_session_continuations"] >= 1
          and c["fresh_by_cause"][ge.TURN_CONTINUATION] >= 1, {k: c[k] for k in ("fresh_worker_sessions",
                                                                                  "context_rotations",
                                                                                  "same_session_continuations")})

    print(f"EPOCH_PASS={passes}/{passes + fails}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
