#!/usr/bin/env python3
"""Interim lineage-only renewer for the ASCENSION autonomy mission (Owner D14, 2026-12-04, pane c42b7aea).

The main-env sweep exports CPP_MISSION_RENEW=off, so no main-env mission renews by itself. The Owner asked for
auto-renewal of THIS lineage only, with a renewal cap of 25. Until D14 lands in gsd_mission.py this cron job applies it:
every check of gsd_mission._renewal_why_not still binds (budget halt, GSD work remains, owner hold, lineage budget,
authority, goal conflict, progress); the ONLY refusal it overrides is the global MAX_RENEWALS cap, and only below 25.
Remove: delete the crontab line tagged autonomy-renew. Usage: renew.py [--dry]
"""
import os
import sys
import time

os.environ.pop("CPP_MISSION_RENEW", None)
TOOLS = os.path.expanduser("~/.claude/skills/claude-power-pack/tools")
sys.path.insert(0, TOOLS)
os.chdir(TOOLS)
import gsd_mission as gm  # noqa: E402

LINEAGE = "m-3f5bf8f0cb97"
CAP = 25
DRY = "--dry" in sys.argv


def say(msg: str) -> None:
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}", flush=True)


def main() -> int:
    ms = [m for m in gm.all_missions() if m.get("mission_id") == LINEAGE or m.get("lineage_id") == LINEAGE]
    if not ms:
        say("no mission in lineage")
        return 1
    renewed_from = {m.get("renewed_from") for m in ms}
    tips = [m for m in ms if m["mission_id"] not in renewed_from]
    tip = max(tips, key=lambda m: float(m.get("created_at") or 0))
    mid, n = tip["mission_id"], int(tip.get("renewal") or 0)
    if tip.get("state") != gm.HALTED:
        if DRY:
            say(f"tip {mid} is {tip.get('state')} (renewal {n}); nothing to do")
        return 0
    events = gm.lr.ledger_events(mid)
    reason = tip.get("reason") or ""
    if any(e.get("event") == "autonomy_renew_refused" and e.get("halt_reason") == reason for e in events):
        return 0  # already refused this halt once, with its reason on the ledger
    if n >= CAP:
        why = f"Owner renewal cap {CAP} reached"
    else:
        wd = gm.live_root(tip)
        st = gm._supervise_gsd_status(wd, workstream=tip.get("workstream"))
        # D14 overrides only the global MAX_RENEWALS cap: judge a copy whose renewal count is 0, so that cap cannot fire
        # and every other check (which would be skipped after a cap refusal) runs on the real record's data.
        why = gm._renewal_why_not({**tip, "renewal": 0}, reason, st, wd)
    if not why and tip.get("rollover_protocol") and not (tip.get("continuity") or {}).get("capsule_key"):
        why = "capsule-v2 mission whose halt handed on no capsule"
    if why:
        say(f"{mid} HALTED ({reason[:120]}); NOT renewed: {why}")
        if not DRY:
            gm.lr.ledger_append(mid, "autonomy_renew_refused", mission_id=mid, halt_reason=reason, reason=why[:400])
        return 0
    if DRY:
        say(f"{mid} would be renewed (renewal {n} -> {n + 1})")
        return 0
    ck = (tip.get("continuity") or {}).get("capsule_key") if tip.get("rollover_protocol") else None
    new = gm.renew_mission(tip, now=time.time(), capsule_key=ck,
                           continuity_from={"mission_id": mid, "kind": "owner_renewal"})
    gm.lr.ledger_append(mid, "owner_renewal", mission_id=mid, successor=new["mission_id"],
                        reason=f"D14 interim renewer (cap {CAP}); halt: {reason[:200]}")
    say(f"{mid} renewed as {new['mission_id']} (renewal {n + 1}/{CAP})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
