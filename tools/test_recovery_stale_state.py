#!/usr/bin/env python
"""V-STALE-* gates (AMH obligation 3, 2026-11-29): the AMR unit selector must not hand back a phase ROADMAP already
checked. Incident m-78d180eaf975 (GEX44, experiment-admission): STATE.md `current_phase: 7` (written 2026-10-17)
outranked GSD, the worker marked Phase 7 [x] and closed its receipt twice, and the closed-twice guard parked the
mission 196 h as "GSD still lists it" while GSD listed Phase 1. STATE said 9/11 complete, ROADMAP 1/11.

Each refusal has a control; two mutation drills must turn the refusal gates red. Hermetic temp dirs."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="stale-state-test-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["CPP_CLAUDE_JOBS_DIR"] = str(Path(TMP) / "jobs")
os.environ["CLAUDE_CONFIG_DIR"] = str(Path(TMP) / "cc")
os.environ["CPP_RESOURCE_ADMISSION"] = "off"
os.environ["CPP_MISSION_ACCOUNT_ADMISSION"] = "off"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gsd_mission as gm  # noqa: E402
import mission_recovery as mr  # noqa: E402

gm.progress_fingerprint = lambda work_dir: "fp"
import mission_spend as ms  # noqa: E402
ms.processed_tokens = lambda *a, **k: 1_000_000   # a priced lease needs measured spend (absent is not zero)
GIT = gm.resolve_exe("git") or "git"
NOW = 1_800_000_000.0
passes = fails = 0


def check(gate, cond, ev=""):
    global passes, fails
    passes += bool(cond)
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}"[:400])


def tree(name, *, current, completed, checked, total=11, boxes=True):
    wd = Path(TMP) / name
    ws = wd / ".planning" / "workstreams" / "ea"
    (ws / "phases").mkdir(parents=True)
    fm = f"---\ncurrent_phase: {current}\n" + (f"progress:\n  total_phases: {total}\n  completed_phases: {completed}\n"
                                              if completed is not None else "") + "---\n# State\n"
    (ws / "STATE.md").write_text(fm, encoding="utf-8")
    lines = ["# Roadmap", "", "## Phases", ""]
    if boxes:
        lines += [f"- [{'x' if n in checked else ' '}] **Phase {n}: P{n}**" for n in range(1, total + 1)] + [""]
    lines += [f"### Phase {n}: P{n}\n  1. criterion {n}\n" for n in range(1, total + 1)]
    (ws / "ROADMAP.md").write_text("\n".join(lines), encoding="utf-8")
    subprocess.run([GIT, "-C", str(wd), "init", "-q"], check=True, capture_output=True)
    subprocess.run([GIT, "-C", str(wd), "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A"], check=True,
                   capture_output=True)
    subprocess.run([GIT, "-C", str(wd), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "seed"],
                   check=True, capture_output=True)
    return str(wd)


def manager_for(done, total=11):
    def m(wd, workstream=None):
        return ({"roadmap_exists": True, "state_exists": True, "phase_count": total,
                 "phases": [{"number": str(n), "name": f"P{n}", "phase_complete": n in done}
                            for n in range(1, total + 1)]}, "ok")
    return m


INCIDENT = dict(current=7, completed=9, checked={7})


def gates(tag=""):
    """Returns the refusal-gate verdicts so the drills can assert they go red."""
    wd = tree(f"incident{tag}", **INCIDENT)
    u = mr.gsd_unit(wd, "ea", manager=manager_for({7}))
    b = mr.stale_state_boundary(u, wd)
    flagged = bool(b) and "completed_phases 9" in b and "ROADMAP 1/11" in b and "current_phase 7" in b
    mid = {"": "m-57a1e0000000", "m1": "m-57a1e0000001", "m2": "m-57a1e0000002"}[tag]
    gm.create(wd, "/gsd-autonomous --ws ea", mission_id=mid, workstream="ea", now=NOW)
    r0 = gm.load(mid)
    gm.transition(mid, expect_epoch=r0["epoch"], expect_state=r0["state"], event="t_auth", now=NOW,
                  authority_tokens=100_000_000)
    # The same incident: an Owner priority lived on the card only; the successor packet must carry it too.
    gm.add_directive(mid, "PRIORITY QB-ORDER-PROBE build the quality bar first", now=NOW)
    # HAPE m-51ed30dc8e12 (2026-12-05/06): a worker ticked ROADMAP and left STATE behind; parking for the Owner cost
    # three stalls (one 4 h). The first stale compile is a worker-actionable reconcile, not an Owner boundary.
    def compile_once():
        try:
            return gm.amr_compile(gm.load(mid), failed_sid=None, hold_reason="", cause="unit_closed", now=NOW)
        except KeyError as e:   # a drill that removes the stale branch reaches the no-prior-topology packet path
            return {"ok": False, "boundary": f"compile raised {e!r}"}
    c1 = compile_once()
    res = c1.get("residual") or []
    packet = Path(c1["packet"]).read_text(encoding="utf-8") if c1.get("packet") else ""
    reconciled = (c1.get("ok") is True and c1.get("stale_reconcile") is True and len(res) == 1
                  and "Reconcile STATE.md" in res[0]["do"] and "VERIFICATION" in res[0]["do"]
                  and "## Owner orders" in packet and "QB-ORDER-PROBE" in packet and "phase insert" in packet)
    # Once a reconcile successor ran for this unit and STATE is still stale, it parks with the real cause.
    r1 = gm.load(mid)
    gm.transition(mid, expect_epoch=r1["epoch"], expect_state=r1["state"], event="t_hist", now=NOW,
                  amr={"history": [{"unit": c1.get("unit") or u.get("unit"), "stale_reconcile": True}]})
    c = compile_once()
    refused = (c.get("ok") is False and not c.get("not_applicable") and "already [x] in ROADMAP" in str(c.get("boundary"))
               and "reconcile successor already ran" in str(c.get("boundary")))
    return flagged, reconciled and refused, u, b, {**c, "first": {k: c1.get(k) for k in ("ok", "boundary", "stale_reconcile")}}


def main():
    flagged, refused, u, b, c = gates()
    check("V-STALE-DISAGREEMENT-FLAGGED", flagged, f"unit={u.get('unit')} boundary={b}")
    check("V-STALE-RECONCILE-ONCE-THEN-REFUSES-WITH-CAUSE", refused,
          f"first={c.get('first')} ok={c.get('ok')} boundary={str(c.get('boundary'))[:200]}")

    # Control: STATE and ROADMAP agree (2 and 2): the checked current_phase is stale but harmless -> GSD's next open.
    wd = tree("agree", current=2, completed=2, checked={1, 2}, total=4)
    u = mr.gsd_unit(wd, "ea", manager=manager_for({1, 2}, total=4))
    check("V-STALE-AGREEMENT-ADVANCES-TO-GSD-NEXT", u.get("phase") == 3 and not u.get("stale_state")
          and mr.stale_state_boundary(u, wd) is None, f"phase={u.get('phase')} unit={u.get('unit')}")
    # Control: STATE has no completed_phases: nothing to disagree with -> GSD answers.
    wd = tree("nocount", current=2, completed=None, checked={1, 2}, total=4)
    u = mr.gsd_unit(wd, "ea", manager=manager_for({1, 2}, total=4))
    check("V-STALE-NO-STATE-COUNT-ADVANCES", u.get("phase") == 3 and not u.get("stale_state"), f"phase={u.get('phase')}")
    # Control: current_phase unchecked in ROADMAP -> the frontmatter answers alone, as before (no node call).
    calls = []
    wd = tree("open", current=2, completed=1, checked={1}, total=4)
    u = mr.gsd_unit(wd, "ea", manager=lambda *a, **k: calls.append(1) or manager_for({1}, 4)(*a, **k))
    check("V-STALE-CONTROL-UNCHECKED-FRONTMATTER-ANSWERS", u.get("phase") == 2 and not u.get("stale_state")
          and not calls, f"phase={u.get('phase')} manager_calls={len(calls)}")
    # Control: a roadmap with no checkboxes says nothing about completion -> frontmatter answers (legacy fixtures).
    wd = tree("noboxes", current=2, completed=9, checked=set(), total=4, boxes=False)
    u = mr.gsd_unit(wd, "ea", manager=manager_for(set(), 4))
    check("V-STALE-CONTROL-NO-CHECKBOXES-UNCHANGED", u.get("phase") == 2 and not u.get("stale_state"),
          f"phase={u.get('phase')}")
    # Control: Phase 1 checked must not read as Phase 10/11 checked (prefix match).
    check("V-STALE-CONTROL-NO-PREFIX-MATCH", not mr._roadmap_checked("- [x] **Phase 10: x**\n", "1")
          and mr._roadmap_checked("- [x] **Phase 07: x**\n", "7"))

    # Mutation drills: each must turn at least one refusal gate red.
    real_checked, real_done = mr._roadmap_checked, mr._state_done
    try:
        mr._roadmap_checked = lambda roadmap, num: False          # selector trusts the frontmatter blindly
        f1, r1, *_ = gates("m1")
    finally:
        mr._roadmap_checked = real_checked
    check("V-STALE-DRILL-IGNORE-CHECKBOX-CAUGHT", not (f1 and r1), f"flagged={f1} refused={r1}")
    try:
        mr._state_done = lambda state: None                       # disagreement read as agreement
        f2, r2, *_ = gates("m2")
    finally:
        mr._state_done = real_done
    check("V-STALE-DRILL-DISAGREEMENT-AS-AGREEMENT-CAUGHT", not (f2 and r2), f"flagged={f2} refused={r2}")

    print(f"\n{passes} PASS / {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
