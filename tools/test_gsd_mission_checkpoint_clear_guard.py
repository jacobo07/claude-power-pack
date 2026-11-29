"""V-CCG-*: `checkpoint --clear` refuses while GSD reads ALL_COMPLETE (CPP-CDF-001, 2026-11-29).

Measured on GEX44: m-b1ccc9267009 held at a checkpoint after tranche 1, the Owner authorised tranche 2, the clear
lifted the hold and the sweep closed the mission COMPLETED, because the roadmap GSD read was still tranche 1's
(7/7). These gates drive the guard from both poles: a measured ALL_COMPLETE refuses (and leaves the hold in place),
OK / UNAVAILABLE / a raising reader do not, and --allow-complete is the explicit way through.
Run: python tools/test_gsd_mission_checkpoint_clear_guard.py   (exit 0 = all pass)
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="gsd-mission-ccg-test-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["CPP_CLAUDE_JOBS_DIR"] = str(Path(TMP) / "jobs")
os.environ["GSD_LONG_RUN_PROJECTS_DIR"] = str(Path(TMP) / "projects")
os.environ["CPP_MISSION_RECOVERY"] = "off"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gsd_mission as gm  # noqa: E402

gm.host_sessions = lambda *a, **k: None   # hermetic: the real host is never asked

passes = fails = 0
NOW = 1_800_000_000.0


def check(gate, cond, ev=""):
    global passes, fails
    passes, fails = (passes + 1, fails) if cond else (passes, fails + 1)
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}")


def _held(mid: str) -> None:
    gm.create(TMP, "/gsd-autonomous", mission_id=mid, now=NOW)
    owner = {"session_id": f"{mid}-w", "pid": None, "proc_start": None, "heartbeat_at": NOW, "epoch": 1,
             "kind": "background"}
    gm.transition(mid, expect_epoch=0, expect_state=gm.PREPARED, event="t_setup", now=NOW, state=gm.RUNNING,
                  epoch=1, max_hours=24.0, owner=owner)
    gm.set_checkpoint(mid, "NEXT_PLAN_REQUIRED", "tranche closed", evidence="t1", now=NOW)


def _reader(outcome):
    return lambda c, w: {"outcome": outcome, "reason": "7/7 phases complete" if outcome == "ALL_COMPLETE" else "x"}


def _boom(c, w):
    raise RuntimeError("gsd-tools unreachable")


def _cli(argv):
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        rc = gm._cli(argv)
    return rc, err.getvalue()


def _hold_kind(mid):
    return ((gm.load(mid) or {}).get("owner_hold") or {}).get("kind")


def main() -> int:
    _held("m-ccg")
    r = gm.checkpoint_clear_guard("m-ccg", status_reader=_reader("ALL_COMPLETE"))
    check("V-CCG-ALL-COMPLETE-REFUSES", bool(r) and "ALL_COMPLETE" in r and "--allow-complete" in r, str(r)[:120])
    check("V-CCG-OK-PASSES", gm.checkpoint_clear_guard("m-ccg", status_reader=_reader("OK")) is None)
    check("V-CCG-UNAVAILABLE-IS-NOT-REFUSAL",
          gm.checkpoint_clear_guard("m-ccg", status_reader=_reader("UNAVAILABLE")) is None)
    check("V-CCG-RAISING-READER-IS-NOT-REFUSAL", gm.checkpoint_clear_guard("m-ccg", status_reader=_boom) is None)
    check("V-CCG-UNKNOWN-MISSION-NONE", gm.checkpoint_clear_guard("m-none", status_reader=_reader("ALL_COMPLETE")) is None)

    real = gm.lr.gsd_status
    try:
        gm.lr.gsd_status = lambda c, timeout=45, workstream=None: {"outcome": "ALL_COMPLETE", "reason": "7/7 phases complete"}
        rc, err = _cli(["checkpoint", "--mission", "m-ccg", "--clear", "--reason", "tranche 2 authorised"])
        check("V-CCG-CLI-REFUSES-EXIT-3", rc == 3 and "CHECKPOINT CLEAR REFUSED" in err, f"rc={rc} err={err[:100]!r}")
        check("V-CCG-CLI-REFUSAL-KEEPS-HOLD", _hold_kind("m-ccg") == gm.CHECKPOINT_KIND, str(_hold_kind("m-ccg")))
        rc, _ = _cli(["checkpoint", "--mission", "m-ccg", "--clear", "--allow-complete", "--reason", "close on purpose"])
        check("V-CCG-CLI-ALLOW-COMPLETE-CLEARS", rc == 0 and _hold_kind("m-ccg") is None, f"rc={rc}")

        _held("m-ccg2")
        gm.lr.gsd_status = lambda c, timeout=45, workstream=None: {"outcome": "OK", "reason": "0/4 phases complete"}
        rc, _ = _cli(["checkpoint", "--mission", "m-ccg2", "--clear", "--reason", "new milestone scaffolded"])
        check("V-CCG-CLI-OK-CLEARS", rc == 0 and _hold_kind("m-ccg2") is None, f"rc={rc}")
    finally:
        gm.lr.gsd_status = real

    print(f"\n{passes} passed, {fails} failed")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
