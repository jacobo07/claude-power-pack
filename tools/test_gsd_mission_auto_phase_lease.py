#!/usr/bin/env python
"""V-APL-* gates: the roadmap phase lease (gsd_mission._auto_phase_lease + phase_lease.roadmap_lines).

Measured 2026-11-27: GEX44 mission m-4e620e7a90b2 Phase 1 spent 41.4M against the 8M `line` its ROADMAP declared.
The 1.5x stop was prose; the worker wrote it as BLOCKED-ON-OWNER and resolved it itself. No phase lease had been
set, so the phase breaker never judged. These gates drive the real supervise path with a stubbed meter, a real
STATE.md and a real ROADMAP.md. Every stop has a paired control that is left running.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="gsd-mission-autolease-test-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["CPP_CLAUDE_JOBS_DIR"] = str(Path(TMP) / "jobs")
os.environ["GSD_LONG_RUN_PROJECTS_DIR"] = str(Path(TMP) / "projects")
os.environ["CPP_WORK_CLASS_PROFILE_DIR"] = str(Path(TMP) / "profiles")
os.environ.pop("CPP_COST_HOLD_STOP", None)
os.environ.pop("CPP_MISSION_AUTO_PHASE_LEASE", None)
os.environ["CPP_MISSION_RECOVERY"] = "off"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gsd_mission as gm  # noqa: E402
import mission_spend as ms  # noqa: E402
import phase_lease as pls  # noqa: E402

gm.progress_fingerprint = lambda work_dir: None

passes = fails = 0
NOW = 1_800_000_000.0
BASE = 5_000_000
PLAN = Path(TMP) / "proj" / ".planning"
STATE = PLAN / "STATE.md"
ROADMAP = PLAN / "ROADMAP.md"
SPEND: dict[str, object] = {}
gone = lambda pid: False  # noqa: E731
OK_GSD = lambda cwd, workstream=None: {"outcome": "OK"}  # noqa: E731

# The two real row shapes this was written against (GEX44 and laptop workstreams, 2026-11-27).
ROADMAP_TEXT = """# Roadmap
A phase over 1.5x its line -> STOP (prose; a line 99M mentioned here is not a phase row).

- [x] **Phase 1: GEX44 rent census (B Phase 10, measure part)** -- line 1M, stop 1.5M
- [ ] **Phase 2: zero-process wait for parked missions, shadow** -- line 2.5M, stop 3.75M
- [ ] **Phase 3: process governor acts on liveness (deferred P6)** -- MOVED to GEX44 (its Phase 3)
- [ ] **Phase 4: close** -- line 500K
"""


def check(gate, cond, ev=""):
    global passes, fails
    if cond:
        passes += 1
        print(f"PASS {gate} {ev}")
    else:
        fails += 1
        print(f"FAIL {gate} {ev}")


def _meter(rec):
    v = SPEND[rec["mission_id"]]
    if isinstance(v, Exception):
        raise v
    return v


ms.processed_tokens = _meter


def _phase(n: str) -> None:
    PLAN.mkdir(parents=True, exist_ok=True)
    STATE.write_text(f"---\ncurrent_phase: {n}\n---\n", encoding="utf-8")


def _roadmap(text: str = ROADMAP_TEXT) -> None:
    PLAN.mkdir(parents=True, exist_ok=True)
    ROADMAP.write_text(text, encoding="utf-8")


def _running(mid: str) -> dict:
    gm.create(str(PLAN.parent), "/gsd-autonomous", mission_id=mid, now=NOW)
    owner = {"session_id": f"{mid}-w", "pid": None, "proc_start": None, "heartbeat_at": NOW,
             "epoch": 1, "kind": "background"}
    SPEND[mid] = BASE
    gm.transition(mid, expect_epoch=0, expect_state=gm.PREPARED, event="t_setup", now=NOW, state=gm.RUNNING,
                  epoch=1, max_hours=100.0, owner=owner, token_estimate=1_000_000_000)
    return gm.load(mid)


def _row(mid: str) -> list[dict]:
    return [{"sessionId": f"{mid}-w", "id": f"{mid}-w"[:8], "kind": "background", "state": "running"}]


def _sweep(mid: str, stops: list, dt: float = 60):
    rows = gm.supervise(now=NOW + dt, sessions=_row(mid), runner=lambda *a, **k: "",
                        stop_runner=lambda a: stops.append(a), pid_alive=gone, gsd_status=OK_GSD,
                        fingerprint=lambda wd: None)
    return {x["mission_id"]: x for x in rows}.get(mid), gm.load(mid)


def main() -> int:
    # 0. parser, both poles, on the real row shapes.
    lines = pls.roadmap_lines(ROADMAP_TEXT)
    check("V-APL-PARSE-ROWS", lines == {"1": 1_000_000, "2": 2_500_000, "4": 500_000}, str(lines))
    check("V-APL-PARSE-MOVED-HAS-NO-LINE", "3" not in lines, "a MOVED row carries no line")
    check("V-APL-PARSE-PROSE-IGNORED", 99_000_000 not in lines.values(), "a `line` outside a phase row is not a line")
    check("V-APL-PARSE-ZERO-PADDED", pls.roadmap_lines("- [ ] **Phase 03: x** -- line 15M, stop 22.5M") == {"3": 15_000_000})
    check("V-APL-JUDGE-PADDED-PHASE-SAME",
          pls.judge(pls.make_lease(phase="3", forecast=10, base=0, state_file="s", set_at=0), 1, "03")["verdict"] == pls.OK,
          "'03' and '3' are one phase")

    # 1. a mission with no lease gets one from its ROADMAP line, base measured.
    _phase("1")
    _roadmap()
    _running("m-apl-set")
    stops: list = []
    _, r = _sweep("m-apl-set", stops)
    pl = r.get("phase_lease") or {}
    check("V-APL-LEASES-FROM-ROADMAP", pl.get("set_by") == "roadmap" and pl.get("phase") == "1"
          and pl.get("forecast") == 1_000_000 and pl.get("base") == BASE and pl.get("hard") == 1.5, str(pl))
    check("V-APL-LINES-FROZEN-ON-RECORD", r.get("roadmap_lines") == lines, str(r.get("roadmap_lines")))
    check("V-APL-CONTROL-UNDER-LEFT-RUNNING", not r.get("owner_hold") and not stops, f"hold={r.get('owner_hold')}")

    # 2. over 1.5x the line: held AND stopped by the runtime in the same pass (the GEX44 incident shape).
    _running("m-apl-over")
    SPEND["m-apl-over"] = BASE
    _sweep("m-apl-over", [])
    SPEND["m-apl-over"] = BASE + 1_500_001
    stops = []
    _, r = _sweep("m-apl-over", stops, dt=120)
    hold = r.get("owner_hold") or {}
    check("V-APL-OVER-HARD-HOLDS-AND-STOPS", hold.get("phase_breaker") is True and hold.get("verdict") == "TRIP"
          and len(stops) == 1, f"hold={hold} stops={stops}")
    # 2b. the roadmap stop is the Owner's: with AMR on, the planner does NOT pick autonomous recovery for it;
    #     control: the same hold without the roadmap flag IS recovered (the instrument can say the other thing).
    os.environ["CPP_MISSION_RECOVERY"] = "on"
    try:
        act = gm.plan_next(r, NOW + 180, _row("m-apl-over"), pid_alive=gone).get("action")
        ctl = dict(r, owner_hold={k: v for k, v in hold.items() if k != "roadmap_stop"})
        act_ctl = gm.plan_next(ctl, NOW + 180, _row("m-apl-over"), pid_alive=gone).get("action")
    finally:
        os.environ["CPP_MISSION_RECOVERY"] = "off"
    check("V-APL-ROADMAP-STOP-NOT-AUTORECOVERED", hold.get("roadmap_stop") is True and act != "recover", f"action={act}")
    check("V-APL-CONTROL-PLAIN-PHASE-HOLD-RECOVERS", act_ctl == "recover", f"action={act_ctl}")

    # 3. mutation drill: the same over-spend with the auto lease switched off is NOT held -> the hold above comes
    #    from the roadmap lease, not from some other breaker.
    os.environ["CPP_MISSION_AUTO_PHASE_LEASE"] = "off"
    try:
        _running("m-apl-killed")
        SPEND["m-apl-killed"] = BASE
        _sweep("m-apl-killed", [])
        SPEND["m-apl-killed"] = BASE + 1_500_001
        stops = []
        _, r = _sweep("m-apl-killed", stops, dt=120)
    finally:
        os.environ.pop("CPP_MISSION_AUTO_PHASE_LEASE", None)
    check("V-APL-KILL-SWITCH-OFF-NO-LEASE", not r.get("phase_lease") and not r.get("owner_hold") and not stops,
          f"lease={r.get('phase_lease')} hold={r.get('owner_hold')}")

    # 4. phase advances: the next phase is leased from the FROZEN line, even after the worker raises it on disk.
    _phase("1")
    _roadmap()
    _running("m-apl-advance")
    SPEND["m-apl-advance"] = BASE
    _sweep("m-apl-advance", [])
    _roadmap(ROADMAP_TEXT.replace("line 2.5M", "line 250M"))
    _phase("2")
    SPEND["m-apl-advance"] = BASE + 800_000
    stops = []
    _, r = _sweep("m-apl-advance", stops, dt=120)
    pl = r.get("phase_lease") or {}
    check("V-APL-ADVANCE-RELEASES-NEXT-PHASE", pl.get("phase") == "2" and pl.get("set_by") == "roadmap"
          and not r.get("owner_hold") and not stops, f"lease={pl} hold={r.get('owner_hold')}")
    check("V-APL-RAISED-LINE-ON-DISK-IGNORED", pl.get("forecast") == 2_500_000, f"forecast={pl.get('forecast')}")
    check("V-APL-NEXT-BASE-IS-PHASE-START", pl.get("base") == BASE + 800_000, f"base={pl.get('base')}")

    # 5. a phase with no line: nothing set, ledgered once; the older roadmap lease then BLOCKS (conservative).
    _phase("2")
    _roadmap()
    _running("m-apl-noline")
    SPEND["m-apl-noline"] = BASE
    _sweep("m-apl-noline", [])
    _phase("3")
    stops = []
    _, r = _sweep("m-apl-noline", stops, dt=120)
    none_rows = [e for e in gm.lr.ledger_events("m-apl-noline") if e.get("event") == "phase_lease_auto_none"]
    hold = r.get("owner_hold") or {}
    check("V-APL-NO-LINE-LEDGERED", len(none_rows) == 1, f"rows={len(none_rows)}")
    check("V-APL-NO-LINE-AFTER-LEASE-BLOCKS", hold.get("verdict") == "BLOCKED" and len(stops) == 1, f"hold={hold}")

    # 6. a lease set through envelope is the Owner's: never replaced, even when the phase moves.
    _phase("1")
    _roadmap()
    _running("m-apl-manual")
    gm.set_envelope("m-apl-manual", phase_lease={"phase": "1", "forecast": 9_000_000, "state_file": str(STATE)},
                    now=NOW)
    _sweep("m-apl-manual", [])
    pl = (gm.load("m-apl-manual") or {}).get("phase_lease") or {}
    check("V-APL-MANUAL-LEASE-KEPT", pl.get("set_by") == "envelope" and pl.get("forecast") == 9_000_000, str(pl))

    # 7. no ROADMAP at all: no lease, no hold (the cost breaker still governs).
    ROADMAP.unlink()
    _phase("1")
    _running("m-apl-noroadmap")
    stops = []
    _, r = _sweep("m-apl-noroadmap", stops)
    check("V-APL-NO-ROADMAP-NO-LEASE", not r.get("phase_lease") and not r.get("owner_hold") and not stops,
          f"lease={r.get('phase_lease')}")

    print(f"AUTO_PHASE_LEASE_PASS={passes}/{passes + fails}  threshold={passes + fails}/{passes + fails}")
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
