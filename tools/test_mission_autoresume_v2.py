#!/usr/bin/env python
"""V-MAR2-* gates for spec vault/specs/mission-autoresume-v2.md (Owner 2026-12-10: "que esto no vuelva a pasar nunca").

Fixtures replay the three HAPE stops of 2026-12-08..10 (real reason strings): a unit-lease DEFER halt, an
EXECUTOR_STALL owner boundary under a cost-breaker hold, and an Owner decision crossing the closed-twice boundary on a
phase ROADMAP already ticks. Real mission records and a real ledger in a temp state dir; GSD, the spend meter and host
liveness are the only injected parts.
Run: python tools/test_mission_autoresume_v2.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STATE = tempfile.mkdtemp(prefix="mar2-state-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = STATE
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(STATE) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = STATE
for k in ("CPP_MISSION_AUTORESUME", "CPP_MISSION_RENEW", "CPP_AUTORESUME_HOLDS"):
    os.environ.pop(k, None)

import gsd_mission as gm  # noqa: E402
import gsd_long_run as lr  # noqa: E402
import mission_autoresume as mar  # noqa: E402
import mission_spend as ms  # noqa: E402

LEASE = ("relay re-admission DEFER: the unit lease cannot fund another epoch; no steward goal owns this mission: "
         "raise its authority (gsd_mission.py authority) and arm a successor")
STALL_BOUNDARY = "recovery owner boundary: no materially different strategy known for EXECUTOR_STALL"
BREAKER = ("cost breaker: 3,351,919 processed since the work tree last changed (stall budget 1,000,000); semantic "
           "progress is not keeping up with spend")
results: list[tuple[str, bool, str]] = []

ms.lineage_spend = lambda mid, all_missions=None, extra=None, root=None, cache=None: {
    "processed": 330_000_000, "unmeasured": [], "members": [mid]}


def _remaining(rec, all_missions=None, root=None, cache=None):
    b = rec.get("lineage_token_budget") or rec.get("token_estimate")
    return {"budget": int(b) if b else None, "spent": 330_000_000,
            "remaining": (int(b) - 330_000_000) if b else None, "unmeasured": []}


ms.lineage_remaining = _remaining
gsd = lambda wd, workstream=None: {"outcome": "OK"}  # noqa: E731
LIVE = {"verdict": "DEAD"}
gm.liveness = lambda owner, sessions, **k: (LIVE["verdict"], "fixture")
gm.host_sessions = lambda *a, **k: []
notes: list[tuple[str, str]] = []
_delivered: set = set()


def notify(mid, key, why):
    if (mid, key) in _delivered:
        return None
    _delivered.add((mid, key))
    notes.append((mid, why))
    return "sent"


def check(gate: str, cond: bool, msg: str) -> None:
    results.append((gate, bool(cond), msg))
    print(f"[{'PASS' if cond else 'FAIL'}] {gate}: {msg}")


def git_repo(commit_age_s: float) -> str:
    d = tempfile.mkdtemp(prefix="mar2-cwd-")
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    when = f"@{int(time.time() - commit_age_s)} +0000"
    env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = when
    subprocess.run(["git", "init", "-q", d], check=True, env=env)
    Path(d, "f.py").write_text("x = 1\n")
    subprocess.run(["git", "-C", d, "add", "f.py"], check=True, env=env)
    subprocess.run(["git", "-C", d, "commit", "-q", "-m", "work"], check=True, env=env)
    return d


def lease_halted(*, renewal=8, hold=None, lineage=None) -> dict:
    cwd = tempfile.mkdtemp(prefix="mar2-cwd-")
    rec = gm.create(cwd, "Execute the fixture packet", max_cycles=36, max_hours=72.0)
    changes = dict(state=gm.HALTED, epoch=4, iterations=4, token_estimate=7_576_071, token_estimate_src="amr",
                   authority_tokens=2_000_000_000, lineage_token_budget=2_329_499_335,
                   lineage_authority_tokens=2_330_499_335, renewal=renewal,
                   created_at=rec["created_at"] - 3 * 3600, reason=LEASE)
    if hold:
        changes["owner_hold"] = hold
    if lineage:
        changes["lineage_id"] = lineage
    return gm.transition(rec["mission_id"], expect_epoch=0, expect_state=gm.PREPARED, event="unit_lease_exhausted",
                         **changes)


def stall_held(*, commit_age_s=600, hold_reason=BREAKER) -> dict:
    cwd = git_repo(commit_age_s)
    rec = gm.create(cwd, "Execute the fixture packet", max_cycles=36, max_hours=72.0)
    rec = gm.transition(rec["mission_id"], expect_epoch=0, expect_state=gm.PREPARED, event="cost_breaker_tripped",
                        state=gm.RUNNING, epoch=2, iterations=2, token_estimate=200_000_000,
                        authority_tokens=2_000_000_000, lineage_token_budget=2_329_499_335,
                        lineage_authority_tokens=2_330_499_335, renewal=6,
                        created_at=time.time() - 2 * 3600,
                        owner={"session_id": "dead-worker", "pid": 1, "kind": "background"},
                        owner_hold={"reason": hold_reason, "set_at": time.time() - 900})
    lr.ledger_append(rec["mission_id"], "recovery_boundary", mission_id=rec["mission_id"], reason=STALL_BOUNDARY)
    return rec


def successors(mid) -> list[dict]:
    return [m for m in gm.all_missions() if m.get("renewed_from") == mid]


def run(dt=360):
    return mar.autoresume_pass(time.time() + dt, gsd_status=gsd, notify=notify)


def state(mid) -> str:
    return gm.load(mid)["state"] if hasattr(gm, "load") else next(
        m for m in gm.all_missions() if m["mission_id"] == mid)["state"]


def main() -> int:
    # R1: the unit-advance lease is marked machine-set (pinned in source; the functional effect is R2 below)
    src = (HERE / "gsd_mission.py").read_text()
    i = src.index('event="recovery_unit_leased"')
    block = src[i:src.index("reason=", i)]
    check("V-MAR2-R1-AMR-SRC", 'token_estimate_src="amr"' in block, "recovery_unit_leased carries src amr")

    # R2: a unit-lease DEFER halt resumes, even past the lifetime budget-renewal cap (HAPE lineage had renewal 8)
    a = lease_halted()
    rows = run()
    s = successors(a["mission_id"])
    check("V-MAR2-LEASE-RESUMES", len(s) == 1 and gm._ledger_has(a["mission_id"], "autoresume_renewed")
          and any("auto-resumed" in w for m, w in notes if m == a["mission_id"]),
          f"successors={len(s)} rows={[r.get('status') for r in rows if r.get('mission_id') == a['mission_id']]}")
    run(700)
    check("V-MAR2-LEASE-ONCE", len(successors(a["mission_id"])) == 1, "second pass: still one successor")

    # control: an iteration-cap (budget) halt at renewal 8 is still refused by MAX_RENEWALS
    cwd = tempfile.mkdtemp(prefix="mar2-cwd-")
    b0 = gm.create(cwd, "Execute the fixture packet", max_cycles=12, max_hours=72.0)
    b = gm.transition(b0["mission_id"], expect_epoch=0, expect_state=gm.PREPARED, event="mission_halted",
                      state=gm.HALTED, epoch=7, iterations=12, token_estimate=23_000_000, token_estimate_src="auto",
                      authority_tokens=2_000_000_000, renewal=8, created_at=b0["created_at"] - 3600,
                      reason="turn ended and budget: iterations 12 >= max 12")
    run()
    check("V-MAR2-BUDGET-CAP-KEPT", not successors(b["mission_id"])
          and gm._ledger_has(b["mission_id"], "autoresume_refused"), "budget halt at renewal 8: refused")

    # Owner hold on a lease halt: never touched
    c = lease_halted(hold={"reason": "owner: stop here", "set_at": time.time()})
    run()
    check("V-MAR2-OWNER-HOLD-KEPT", not successors(c["mission_id"]), "owner hold: no successor")

    # R5: 3 mechanical renewals in 24 h on the lineage -> the 4th is a person's
    d = lease_halted(lineage="L-cap")
    for _ in range(3):
        lr.ledger_append(d["mission_id"], "autoresume_renewed", mission_id=d["mission_id"], key="old",
                         reason=LEASE[:200])
    run()
    check("V-MAR2-R5-CAP", not successors(d["mission_id"]) and gm._ledger_has(d["mission_id"], "autoresume_refused")
          and any("cap 3/24 h" in w for m, w in notes if m == d["mission_id"]), "4th mechanical renewal refused")

    # R3: stall hold with a commit in this attempt, worker dead -> one renewal, old record HALTED
    e = stall_held()
    rows = run()
    s = successors(e["mission_id"])
    check("V-MAR2-STALL-RESUMES", len(s) == 1 and state(e["mission_id"]) == gm.HALTED
          and gm._ledger_has(e["mission_id"], "autoresume_renewed"),
          f"successors={len(s)} state={state(e['mission_id'])} "
          f"rows={[r.get('status') for r in rows if r.get('mission_id') == e['mission_id']]}")
    run(700)
    check("V-MAR2-STALL-ONCE", len(successors(e["mission_id"])) == 1, "second pass: still one successor")

    # R3 negative: no commit since the attempt began -> refused and notified (no token loop)
    f = stall_held(commit_age_s=3 * 86400)
    run()
    check("V-MAR2-STALL-NO-COMMIT", not successors(f["mission_id"])
          and gm._ledger_has(f["mission_id"], "autoresume_refused")
          and any("no commit" in w for m, w in notes if m == f["mission_id"]), "no-progress stall stays parked")

    # R3 negative: worker alive -> nothing
    LIVE["verdict"] = "ALIVE"
    g = stall_held()
    run()
    check("V-MAR2-STALL-ALIVE", not successors(g["mission_id"]), "live worker: no successor")
    LIVE["verdict"] = "DEAD"

    # R3 negative: an Owner's hold is never released by the plane
    h = stall_held(hold_reason="owner: wait for my review")
    run()
    check("V-MAR2-STALL-OWNER-HOLD", not successors(h["mission_id"]), "owner hold: no successor")

    # kill switch for R3 alone
    os.environ["CPP_AUTORESUME_HOLDS"] = "off"
    k = stall_held()
    run()
    check("V-MAR2-HOLDS-KILL-SWITCH", not successors(k["mission_id"]), "CPP_AUTORESUME_HOLDS=off: no successor")
    os.environ.pop("CPP_AUTORESUME_HOLDS")

    # R4: a decision crossing the boundary on a ticked phase opens a milestone instead of re-running it
    real = lr.gsd_manager
    lr.gsd_manager = lambda wd, timeout=45, workstream=None: (
        {"phases": [{"number": "1", "roadmap_complete": True}, {"number": "16", "roadmap_complete": False}]}, "")
    try:
        rec = {"cwd": tempfile.gettempdir(), "mission_id": "m-x"}
        t1, t16 = gm._unit_ticked(rec, "root/phase-01"), gm._unit_ticked(rec, "root/phase-16")
    finally:
        lr.gsd_manager = real
    d36 = {"id": "D36h", "text": "open hape-v1.2"}
    p_closed, p_open = gm._override_prompt(d36, "root/phase-01", closed=True), gm._override_prompt(d36, "root/phase-16")
    check("V-MAR2-R4-TICKED", t1 is True and t16 is False, f"phase-01 ticked={t1} phase-16 ticked={t16}")
    check("V-MAR2-R4-PROMPT", "do NOT re-verify" in p_closed and "new GSD milestone" in p_closed
          and "do NOT re-verify" not in p_open and "D36h" in p_closed, "closed phase -> milestone-open prompt")

    bad = [g_ for g_, ok, _ in results if not ok]
    print(f"\nMAR2_PASS={len(results) - len(bad)}/{len(results)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
