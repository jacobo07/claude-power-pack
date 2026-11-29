#!/usr/bin/env python
"""V-AMHD-* gates: three debts found on host-interop m-2c1103c976ba (GEX44, 2026-11-29), fixed with the Owner's go.

1. An Owner decision rode the launch card under "Predecessor's note (a claim to verify, not a fact)".
2. Owner decision AMH-V1 ("verify phase 02 only, stop at the verification commit") let one worker through; it
   committed and ended on a question, and decision recovery relaunched epoch 5 (a hand hold won by 17 s).
3. Cost-hold time counted as run time: 127.7 h of hold read as 128.9 h of age against a 9.61 h ceiling.

Each fix has its control; mutation drills must turn the fix gates red. Hermetic temp dirs."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="amh-debts-test-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["CPP_CLAUDE_JOBS_DIR"] = str(Path(TMP) / "jobs")
os.environ["GSD_LONG_RUN_PROJECTS_DIR"] = str(Path(TMP) / "projects")
os.environ["CLAUDE_CONFIG_DIR"] = str(Path(TMP) / "cc")
os.environ["CPP_RESOURCE_ADMISSION"] = "off"
os.environ["CPP_MISSION_ACCOUNT_ADMISSION"] = "off"
os.environ.pop("CPP_COST_HOLD_WAITS", None)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gsd_mission as gm  # noqa: E402
import mission_recovery as mr  # noqa: E402

gm.progress_fingerprint = lambda work_dir: "fp"
NOW = 1_800_000_000.0
passes = fails = 0
_N = [0]


def check(gate, cond, ev=""):
    global passes, fails
    passes += bool(cond)
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}"[:400])


def mid():
    _N[0] += 1
    return f"m-a4d0000000{_N[0]:02x}"


def running(m, **extra):
    gm.create(TMP, "/gsd-autonomous --ws wsx", mission_id=m, workstream="wsx", now=NOW)
    return gm.transition(m, expect_epoch=0, expect_state=gm.PREPARED, event="t_setup", now=NOW, state=gm.RUNNING,
                         epoch=1, **extra)


# ------------------------------------------------------------------ 1. decision framing
def framing():
    dec = "OWNER DECISION AMH-V1 (binding; ...): verify phase 02 only, then stop."
    rec = {**running(mid()), "pending_decision": dec, "note": f"{dec}\n\nprevious worker: tests half done"}
    card = gm.render_card(rec, {"head": "abc1234", "dirty": []}, "")
    head = "DECISION FOR THIS EPOCH (binding; recorded by the supervisor, not a claim to verify):"
    pred = card.split("Predecessor's note (a claim to verify, not a fact):", 1)
    check("V-AMHD-DECISION-OWN-HEADING", head in card and dec in card.split(head, 1)[1]
          and len(pred) == 2 and dec not in pred[1] and "tests half done" in pred[1], pred[-1][:120])
    plain = gm.render_card({**rec, "pending_decision": None, "note": "previous worker: x"}, {}, "")
    check("V-AMHD-CONTROL-NO-DECISION-NO-HEADING", head not in plain and "previous worker: x" in plain)


# ------------------------------------------------------------------ 2. an override authorizes ONE worker
def override_mission(owner_epoch, *, override_epoch=3):
    m = mid()
    pkt = Path(TMP) / f"{m}-packet.md"
    pkt.write_text("# unit\n", encoding="utf-8")
    sid = f"{m}-worker"
    entry = {"n": 2, "cause": "unit_closed", "unit": "wsx/phase-02", "compiled_at": NOW - 100,
             "owner_override": "AMH-V1", **({"override_epoch": override_epoch} if override_epoch is not None else {})}
    running(m, owner={"session_id": sid, "pid": None, "proc_start": None, "heartbeat_at": NOW - 50,
                      "epoch": owner_epoch, "kind": "background"},
            wu_packet={"path": str(pkt), "sha256": gm._packet_digest(str(pkt))}, wu_packet_epoch=owner_epoch - 1,
            amr={"unit": "wsx/phase-02", "packet": str(pkt), "launched": True, "history": [entry]})
    return m, [{"sessionId": sid, "id": sid[:8], "kind": "background", "state": "done"}]


def drive(m, sessions):
    launches = []
    gm.supervise(now=NOW, sessions=sessions, pid_alive=lambda p: False,
                 gsd_status=lambda c, workstream=None: {"outcome": "OK", "reason": "1/4 phases complete"},
                 runner=lambda argv, cwd: launches.append(argv) or None, stop_runner=lambda argv: None)
    r = gm.load(m)
    return r, launches


def overrides():
    m, s = override_mission(owner_epoch=4)
    r, launches = drive(m, s)
    hold = r.get("owner_hold") or {}
    parked = (not launches and (hold.get("recovery") or {}).get("state") == mr.OWNER_BOUNDARY
              and "authorized one worker" in str((hold.get("recovery") or {}).get("why")))
    check("V-AMHD-OVERRIDE-SPENT-PARKS", parked, f"launches={len(launches)} why={(hold.get('recovery') or {}).get('why')}")
    rec = gm.load(m)
    base = {**rec, "owner": {**rec["owner"], "epoch": 3}}
    check("V-AMHD-CONTROL-OVERRIDE-WORKER-NOT-YET-ADOPTED", gm._override_spent(base) is None)
    legacy = {**rec, "amr": {**rec["amr"], "history": [{k: v for k, v in rec["amr"]["history"][0].items()
                                                         if k != "override_epoch"}]}}
    check("V-AMHD-CONTROL-LEGACY-ENTRY-NOT-GUESSED", gm._override_spent(legacy) is None)
    plain = {**rec, "amr": {**rec["amr"], "history": [{"n": 1, "cause": "breaker", "unit": "wsx/phase-02"}]}}
    check("V-AMHD-CONTROL-NO-OVERRIDE", gm._override_spent(plain) is None)
    real = gm._override_spent
    gm._override_spent = lambda rec: None     # mutant: decision recovery may relaunch past the Owner's scope
    try:
        m2, s2 = override_mission(owner_epoch=4)
        r2, l2 = drive(m2, s2)
    finally:
        gm._override_spent = real
    check("V-AMHD-DRILL-OVERRIDE-IGNORED-CAUGHT",
          ((r2.get("owner_hold") or {}).get("recovery") or {}).get("state") != mr.OWNER_BOUNDARY,
          f"mutant hold={(r2.get('owner_hold') or {}).get('recovery')}")


# ------------------------------------------------------------------ 3. cost-hold time is waiting
def cost_hold(kind="cost", lift_at=NOW + 3600):
    m = mid()
    running(m, max_hours=1.0)
    reason = ("cost breaker: 4,000,000 processed since the work tree last changed" if kind == "cost"
              else "Owner park: wait for the quota reset")   # a "cost breaker" prefix IS a cost hold (legacy rows)
    gm.set_owner_hold(m, reason, now=NOW, kind=kind)
    r = gm.load(m)
    return gm.transition(m, expect_epoch=r["epoch"], expect_state=r["state"], event="t_release", now=lift_at,
                         owner_hold=None)


def waits():
    r = cost_hold()
    check("V-AMHD-COST-HOLD-CREDITED-ON-LIFT", int(r.get("waited_s") or 0) == 3600, f"waited_s={r.get('waited_s')}")
    check("V-AMHD-COST-HOLD-NOT-EXHAUSTED", gm.budget_exhausted(r, NOW + 3600 + 1800) is None,
          str(gm.budget_exhausted(r, NOW + 3600 + 1800)))
    check("V-AMHD-CONTROL-RUN-TIME-STILL-COUNTS", gm.budget_exhausted(r, NOW + 3600 + 3700) is not None,
          str(gm.budget_exhausted(r, NOW + 3600 + 3700)))
    m = mid()
    running(m, max_hours=1.0)
    gm.set_owner_hold(m, "cost breaker: stall", now=NOW, kind="cost")
    check("V-AMHD-STANDING-COST-HOLD-IS-WAITING", gm.budget_exhausted(gm.load(m), NOW + 7200) is None,
          str(gm.budget_exhausted(gm.load(m), NOW + 7200)))
    r = cost_hold(kind="owner")
    check("V-AMHD-CONTROL-OWNER-HOLD-NOT-CREDITED", not r.get("waited_s"), f"waited_s={r.get('waited_s')}")
    os.environ["CPP_COST_HOLD_WAITS"] = "off"   # kill switch == the mutant that drops the credit
    try:
        r = cost_hold()
    finally:
        os.environ.pop("CPP_COST_HOLD_WAITS", None)
    check("V-AMHD-DRILL-KILL-SWITCH-RESTORES-RUN-TIME", not r.get("waited_s")
          and gm.budget_exhausted(r, NOW + 3600 + 1800) is not None, f"waited_s={r.get('waited_s')}")


def main():
    framing()
    overrides()
    waits()
    print(f"\n{passes} PASS / {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
