"""V-AUTOREC-*: the autopilot clears non-Owner stalls (A gate, B stall, C /clear, D own .planning prompt) and leaves
every Owner-required stall alone. Pure plan() over fake records + execute() with a recording runner."""
import json
import os
import pathlib
import sys
import tempfile
import time

TMP = tempfile.mkdtemp(prefix="autorec-")
os.environ["CPP_MISSION_STATE_DIR"] = TMP
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mission_autorecover as ar  # noqa: E402

FAILS = []
NOW = time.time()


def check(gate, cond, ev=""):
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}")
    if not cond:
        FAILS.append(gate)


def repo(name):
    p = pathlib.Path(TMP) / name
    (p / ".planning").mkdir(parents=True, exist_ok=True)
    return str(p)


def rec(mid, cwd, **kw):
    d = {"mission_id": mid, "cwd": cwd, "workstream": "ws", "created_at": NOW - 3600, "authority_tokens": 400_000_000,
         "resume_command": "/gsd-autonomous --ws ws", "permission_mode": "auto", "state": "HALTED",
         "reason": "no_progress: 3 consecutive epochs ended with no commit or work-tree change", "epoch": 5,
         "updated_at": NOW - 600}
    d.update(kw)
    return d


spend = lambda r: 184_000_000  # noqa: E731
ok = lambda r: True  # noqa: E731

# A: fresh BLOCKED_DELIVERY.md -> gate successor
ra = repo("a")
pathlib.Path(ra, "BLOCKED_DELIVERY.md").write_text("## Gate that failed: COMPILE\n### Exact error output:\n```\nTS6307 x\n```\n")
acts = ar.plan([rec("m-a", ra)], {}, NOW, spend, ok)
check("V-AUTOREC-A-GATE", len(acts) == 1 and acts[0]["kind"] == "A_GATE" and "TS6307" in acts[0]["gate"]
      and acts[0]["authority"] == 216_000_000, json.dumps(acts))
# A control: stale gate file (older than the mission) -> treated as B, not A
rs = repo("stale")
g = pathlib.Path(rs, "BLOCKED_DELIVERY.md"); g.write_text("## Gate that failed: X\n"); os.utime(g, (NOW - 7200, NOW - 7200))
acts = ar.plan([rec("m-s", rs)], {}, NOW, spend, ok)
check("V-AUTOREC-A-STALE-GATE-IGNORED", len(acts) == 1 and acts[0]["kind"] == "B_STALL", json.dumps(acts))

# B: no gate, no Owner blocker -> one stall successor; a second B on the same chain is refused
rb = repo("b")
memo = {}
acts = ar.plan([rec("m-b", rb)], memo, NOW, spend, ok)
check("V-AUTOREC-B-STALL", len(acts) == 1 and acts[0]["kind"] == "B_STALL", json.dumps(acts))
memo = {"stall_done": {"m-b": NOW}, "root_of": {"m-b2": "m-b"}}
acts = ar.plan([rec("m-b2", rb, created_at=NOW - 10)], memo, NOW, spend, ok)
check("V-AUTOREC-B-ONCE-PER-CHAIN", acts == [], json.dumps(acts))

# Owner-required blocker on a no_progress halt -> left alone
ro = repo("o")
acts = ar.plan([rec("m-o", ro, blocker={"class": "DECISION_REQUEST", "owner_required": True})], {}, NOW, spend, ok)
check("V-AUTOREC-OWNER-BLOCKER-UNTOUCHED", acts == [], json.dumps(acts))
# exhausted authority -> no successor
acts = ar.plan([rec("m-x", repo("x"), authority_tokens=190_000_000)], {}, NOW, spend, ok)
check("V-AUTOREC-NO-MONEY-NO-SUCCESSOR", acts == [], json.dumps(acts))
# GSD says no work -> nothing
acts = ar.plan([rec("m-g", repo("g"))], {}, NOW, spend, lambda r: False)
check("V-AUTOREC-GSD-DONE-UNTOUCHED", acts == [], json.dumps(acts))
# superseded by a newer mission on the same cwd/ws -> nothing
rn = repo("n")
acts = ar.plan([rec("m-old", rn), rec("m-new", rn, state="RUNNING", reason="x", created_at=NOW)], {}, NOW, spend, ok)
check("V-AUTOREC-SUPERSEDED-UNTOUCHED", acts == [], json.dumps(acts))
# chain cap
memo = {"chains": {"m-c": [NOW - 100, NOW - 50]}}
pathlib.Path(repo("c"), "BLOCKED_DELIVERY.md").write_text("## Gate that failed: LINT\n")
acts = ar.plan([rec("m-c", repo("c"))], memo, NOW, spend, ok)
check("V-AUTOREC-CHAIN-CAP", acts == [], json.dumps(acts))

# an old halt (days ago) is the Owner's archive -> nothing
acts = ar.plan([rec("m-old2", repo("old2"), updated_at=NOW - 3 * 86400)], {}, NOW, spend, ok)
check("V-AUTOREC-OLD-HALT-UNTOUCHED", acts == [], json.dumps(acts))

# C: /clear ask -> rotate once per epoch
rc_ = repo("clr")
r = rec("m-clr", rc_, state="BLOCKED", reason="launched worker blocked before its first turn: host needs: run /clear")
acts = ar.plan([r], {}, NOW, spend, ok)
check("V-AUTOREC-C-CLEAR", [x["kind"] for x in acts] == ["C_CLEAR"], json.dumps(acts))
acts = ar.plan([r], {"done": {"C:m-clr:5": NOW}}, NOW, spend, ok)
check("V-AUTOREC-C-ONCE-PER-EPOCH", acts == [], json.dumps(acts))

# D: own .planning write -> approve; outside .planning, outside the repo, or a forbidden path -> refused
rd = repo("d")
mk = lambda p: rec("m-d", rd, state="BLOCKED",  # noqa: E731
                   reason=f"host: waiting for permission prompt; host needs: approve Write: {p}")
acts = ar.plan([mk(os.path.join(rd, ".planning", "phases", "04", "tools", "gate.py"))], {}, NOW, spend, ok)
check("V-AUTOREC-D-PLANNING-APPROVED", [x["kind"] for x in acts] == ["D_PLAN"], json.dumps(acts))
acts = ar.plan([mk(os.path.join(rd, "src", "main.ts"))], {}, NOW, spend, ok)
check("V-AUTOREC-D-OUTSIDE-PLANNING-REFUSED", acts == [], json.dumps(acts))
acts = ar.plan([mk(os.path.join(TMP, "other", ".planning", "x.md"))], {}, NOW, spend, ok)
check("V-AUTOREC-D-OTHER-REPO-REFUSED", acts == [], json.dumps(acts))
acts = ar.plan([mk(os.path.join(rd, ".planning", "..", ".git", "hooks", "pre-commit"))], {}, NOW, spend, ok)
check("V-AUTOREC-D-TRAVERSAL-REFUSED", acts == [], json.dumps(acts))
key = "D:m-d:" + os.path.normpath(os.path.join(rd, ".planning", "phases", "04", "tools", "gate.py"))
acts = ar.plan([mk(os.path.join(rd, ".planning", "phases", "04", "tools", "gate.py"))], {"done": {key: 2}}, NOW, spend, ok)
check("V-AUTOREC-D-CAP", acts == [], json.dumps(acts))

# execute A: arm --no-launch, budget with carried authority, directives carried, decision delivered
calls = []
recA = rec("m-a", ra, directives=["Owner: fold bugs", "Owner: port recorder"])
(pathlib.Path(TMP) / "gsd-mission-m-a.json").write_text(json.dumps(recA))


def runner(argv, cwd=None):
    calls.append(argv)
    if "arm" in argv:
        return 0, '{"mission": {"mission_id": "m-5ccc01"}}'
    return 0, "ok"


memo = {}
res = ar.execute({"kind": "A_GATE", "mission": "m-a", "root": "m-a", "gate": "gate COMPILE: TS6307",
                  "authority": 216_000_000, "topups": 1, "step": 200_000_000}, memo, NOW, runner)
verbs = [c[2] for c in calls]
check("V-AUTOREC-EXEC-A", res == {"ok": True, "successor": "m-5ccc01"} and verbs == ["arm", "budget", "directive",
      "directive", "decide"] and "--no-launch" in calls[0] and "216000000" in calls[1] and "TS6307" in calls[-1][-1]
      and "--no-wake" in calls[-1] and memo["root_of"]["m-5ccc01"] == "m-a", json.dumps(verbs))
# arm failure -> nothing else runs
calls.clear()
res = ar.execute({"kind": "B_STALL", "mission": "m-a", "root": "m-a", "gate": None, "authority": 1, "topups": 0,
                  "step": 0}, {}, NOW, lambda a, c=None: (calls.append(a), (1, "refused"))[1])
check("V-AUTOREC-EXEC-ARM-FAIL-STOPS", res["ok"] is False and len(calls) == 1, json.dumps(res))

# kill switch
os.environ["CPP_MISSION_AUTORECOVER"] = "off"
check("V-AUTOREC-KILL-SWITCH", ar.main([]) == 0)
os.environ.pop("CPP_MISSION_AUTORECOVER")

print("ALL PASS" if not FAILS else "FAILED: " + ", ".join(FAILS))
sys.exit(1 if FAILS else 0)
