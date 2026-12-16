"""V-CLOCK-*: a mission with an Owner token authority is never stopped by the cycle or hour cap (Owner 2026-12-10).
Measured cause: m-5849a52f19f0 halted on `iterations 12 >= max 12` with 110M of its 720M authority unspent."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gsd_mission as gm  # noqa: E402

FAILS = []


def check(gate, cond, ev=""):
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}")
    if not cond:
        FAILS.append(gate)


NOW = 1_800_000_000.0
os.environ.pop("CPP_MISSION_CLOCK_CAPS", None)
cycles = {"iterations": 12, "max_cycles": 12, "max_hours": 24, "created_at": NOW}
hours = {"iterations": 1, "max_cycles": 12, "max_hours": 24, "created_at": NOW - 25 * 3600}
fresh = {"iterations": 1, "max_cycles": 12, "max_hours": 24, "created_at": NOW}

check("V-CLOCK-CYCLES-NO-AUTHORITY-HALTS", "iterations 12 >= max 12" in (gm.budget_exhausted(cycles, NOW) or ""))
check("V-CLOCK-HOURS-NO-AUTHORITY-HALTS", "older than 24" in (gm.budget_exhausted(hours, NOW) or ""))
check("V-CLOCK-CYCLES-AUTHORITY-CONTINUES", gm.budget_exhausted({**cycles, "authority_tokens": 720_000_000}, NOW) is None)
check("V-CLOCK-HOURS-AUTHORITY-CONTINUES", gm.budget_exhausted({**hours, "authority_tokens": 720_000_000}, NOW) is None)
check("V-CLOCK-FRESH-CONTROL", gm.budget_exhausted(fresh, NOW) is None)
os.environ["CPP_MISSION_CLOCK_CAPS"] = "on"
check("V-CLOCK-KILL-SWITCH-RESTORES-CAP",
      "iterations 12 >= max 12" in (gm.budget_exhausted({**cycles, "authority_tokens": 720_000_000}, NOW) or ""))
os.environ.pop("CPP_MISSION_CLOCK_CAPS", None)
# the halt the plan makes from it: a dead owner at the cap with authority is replaced, not halted
check("V-CLOCK-PLAN-NOT-HALT", gm.clock_caps_apply({"authority_tokens": 1}) is False
      and gm.clock_caps_apply({}) is True)

print(f"{'ALL PASS' if not FAILS else 'FAILED: ' + ', '.join(FAILS)}")
sys.exit(1 if FAILS else 0)
