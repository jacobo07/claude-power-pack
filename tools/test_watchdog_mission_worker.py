#!/usr/bin/env python3
"""V-WDMW-* gates: a Ralph mission worker never gets the interactive rollover ritual.

Incident 2026-12-10, m-d42e24d16091 epoch 2: the worker's mission record still read
`owner: null` (not yet acknowledged or adopted) and Ralph workers carry no autorun marker, so
context-watchdog.py took the worker for an ordinary pane, asked it to seal a capsule, then
told it to end its turn with `/clear`. It did, and its first turn ended with no work done.

Every refusal is paired with a control in which the ordinary pane IS asked, so a hook that
never asks anybody cannot pass. Hermetic: private state dirs; gate, dispatch and courier stubbed.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WATCHDOG = ROOT / "modules" / "zero-crash" / "hooks" / "context-watchdog.py"

_TMP = Path(tempfile.mkdtemp(prefix="wdmw-"))
os.environ.update({"GSD_LONG_RUN_STATE_DIR": str(_TMP / "state"),
                   "GSD_LONG_RUN_SESSIONS_DIR": str(_TMP / "sessions"),
                   "GSD_AUTORUN_MARKER_DIR": str(_TMP / "state"),
                   "CPP_ROLLOVER_STATE_DIR": str(_TMP / "rollover"),
                   "CTXWD_HEARTBEAT_LOG": str(_TMP / "context-watchdog.log"),
                   "CTXWD_SNAPSHOT_LEDGER": str(_TMP / "context_snapshots.jsonl")})
for _d in ("state", "sessions", "rollover"):
    (_TMP / _d).mkdir()
os.environ.pop("CPP_ROLLOVER_ACTIVE", None)

passes = fails = 0


def check(gate, cond, ev):
    global passes, fails
    if cond:
        passes += 1
        print(f"  PASS {gate}: {ev}")
    else:
        fails += 1
        print(f"  FAIL {gate}: {ev}")


def _load(name, path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def mission(mid, *, owner=None, bg=None, epoch=2):
    rec = {"mission_id": mid, "state": "LAUNCHING", "epoch": epoch,
           "owner": {"session_id": owner} if owner else None,
           "pending": {"kind": "worker_start", "epoch": epoch, "bg_id": bg} if bg else None}
    (_TMP / "state" / f"gsd-mission-{mid}.json").write_text(json.dumps(rec), encoding="utf-8")


def main() -> int:
    wd = _load("ctxwd_wdmw", WATCHDOG)
    state_dir = Path(wd.mk_state_dir())
    check("V-WDMW-HERMETIC", state_dir.resolve() == (_TMP / "state").resolve(), f"state dir {state_dir}")

    pend_sid = f"ca24c522-{uuid.uuid4().hex[:4]}-4bae-8e5e-{uuid.uuid4().hex[:12]}"
    owner_sid = str(uuid.uuid4())
    pane_sid = str(uuid.uuid4())
    mission("m-pend", bg=pend_sid[:8])
    mission("m-own", owner=owner_sid)
    mission("m-short", bg="ab")          # a 2-char id would prefix-match unrelated sessions

    f = wd._mission_for_session(pend_sid)
    check("V-WDMW-PENDING", (f or {}).get("mission_id") == "m-pend" and f.get("epoch") == 2,
          f"unacknowledged worker recognised from pending.bg_id -> {f}")
    f = wd._mission_for_session(owner_sid)
    check("V-WDMW-OWNER", (f or {}).get("mission_id") == "m-own", f"owner session -> {f}")
    check("V-WDMW-PANE-CONTROL", wd._mission_for_session(pane_sid) is None, "ordinary pane -> None")
    check("V-WDMW-SHORT-BG", wd._mission_for_session("ab" + pane_sid[2:]) is None,
          "a bg_id shorter than 8 chars never matches")

    # step 2: gate says SAFE_TO_FORGET; the worker is still never told to type /clear.
    wd._rollover_gate = lambda s: {"verdict": "SAFE_TO_FORGET", "reasons": [], "rc": 0}
    wd._dispatch_continuation = lambda *a, **k: {"route": "manual", "why": "stub"}
    wd._spawn_kresume_courier = lambda *a, **k: True
    for s in (pend_sid, pane_sid):
        for fl in (wd.ROLLOVER_ASK_FLAG, wd.ROLLOVER_CLEAR_FLAG, wd.ROLLOVER_WAIT_FLAG, wd.ROLLOVER_INFLIGHT_FLAG):
            wd._clear_flag(s, fl)
        wd._set_flag(s, wd.ROLLOVER_ASK_FLAG)
    w = wd._rollover_step(pend_sid, str(_TMP), "", 50)
    p = wd._rollover_step(pane_sid, str(_TMP), "", 50)
    check("V-WDMW-STEP2-WITHHELD", w is None, f"mission worker step 2 -> {w}")
    check("V-WDMW-STEP2-CONTROL", isinstance(p, dict) and "/clear" in (p.get("reason") or ""),
          "ordinary pane with the same gate verdict IS asked for /clear")

    # self-sealed step: a capsule the worker sealed itself is not a request to cross.
    cap = _TMP / "rollover" / "cap.json"
    cap.write_text("{}", encoding="utf-8")
    wd._own_capsule = lambda s: cap
    for s in (pend_sid, pane_sid):
        for fl in (wd.ROLLOVER_ASK_FLAG, wd.ROLLOVER_CLEAR_FLAG, wd.ROLLOVER_WAIT_FLAG, wd.ROLLOVER_INFLIGHT_FLAG):
            wd._clear_flag(s, fl)
        (Path(tempfile.gettempdir()) / wd.ROLLOVER_SELF_SEAL_FLAG.format(session_id=s)).unlink(missing_ok=True)
    os.utime(cap, (time.time(), time.time()))
    w = wd._self_sealed_step(pend_sid, str(_TMP), "", 50)
    p = wd._self_sealed_step(pane_sid, str(_TMP), "", 50)
    check("V-WDMW-SELFSEAL-WITHHELD", w is None, f"mission worker self-seal -> {w}")
    check("V-WDMW-SELFSEAL-CONTROL", isinstance(p, dict) and "/clear" in (p.get("reason") or ""),
          "ordinary pane's own seal IS acted on")

    print(f"WDMW {passes}/{passes + fails} PASS")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
