#!/usr/bin/env python
"""V-UAEFB-* gates for tools/uaef_baseline.py (UAEF W0 baseline X, rerun in W7 as X-prime).

Every probe and workload verdict is driven from BOTH poles: once on current code, and once
against a synthetic source or injected dependency that must produce the opposite answer.
An instrument that can only print today's answer cannot go green here.
Synthetic sources live only in mkdtemp dirs; nothing under tools/, hooks/ or ~/.claude is written.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import uaef_baseline as ub  # noqa: E402

from modules.knowledge_acquisition.store import Store, StoreError  # noqa: E402

REPO = ub.REPO
passes = fails = 0
TMPS: list[Path] = []


def check(gate, cond, ev=""):
    global passes, fails
    if cond:
        passes += 1
        print(f"PASS {gate} {ev}")
    else:
        fails += 1
        print(f"FAIL {gate} {ev}")


def tmpdir(prefix="uaefb-test-") -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    TMPS.append(d)
    return d


X_PATH = REPO / "vault" / "programs" / "uaef" / "baseline-X.json"


def x_fact(fid: str) -> dict:
    """The fact as recorded in baseline X (pre-fabric). W1 fixed F1-F3 in the code, so the defect
    pole now lives only here; the current code must read the opposite pole."""
    try:
        rep = json.loads(X_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return next((f for f in rep.get("facts", []) if f.get("id") == fid), {})


class FencedStore(Store):
    """The opposite pole for F1: refuses a transition from anyone but the lease owner."""

    def transition(self, prompt_id, target, *, reason="", actor="", **kw):
        row = self.con.execute("SELECT lease_owner FROM job WHERE prompt_id=?", (prompt_id,)).fetchone()
        if row and row[0] and row[0] != actor:
            raise StoreError(f"fenced: lease held by {row[0]}, not {actor}")
        return super().transition(prompt_id, target, reason=reason, actor=actor, **kw)


# ------------------------------------------------------------------- F1
def gates_f1():
    r = ub.probe_f1(tmpdir())
    ev = r["evidence"]
    trail = ev.get("events") or []
    xf = x_fact("F1")
    xev = xf.get("evidence") or {}
    check("V-UAEFB-F1-UNFENCED-IN-X",
          xf.get("verdict") == "UNFENCED" and xev.get("final_state") == "COMPLETE"
          and xev.get("lease_owner_before_stale_call") == "worker-B"
          and ["RUNNING", "COMPLETE", "worker-A", "stale completion"] in (xev.get("events") or []),
          f"x_verdict={xf.get('verdict')} x_final={xev.get('final_state')}")
    check("V-UAEFB-F1-FENCED-ON-CURRENT",
          r["verdict"] == "FENCED" and ev.get("final_state") == "RUNNING"
          and ev.get("final_lease_owner") == "worker-B"
          and ["RUNNING", "COMPLETE", "worker-A", "stale completion"] not in trail,
          f"verdict={r['verdict']} final={ev.get('final_state')} err={ev.get('stale_call_error')} src={r['source']}")
    r = ub.probe_f1(tmpdir(), store_cls=FencedStore)
    ev = r["evidence"]
    check("V-UAEFB-F1-FENCED-POLE",
          r["verdict"] == "FENCED" and ev.get("final_state") == "RUNNING"
          and ev.get("final_lease_owner") == "worker-B" and ev.get("stale_call_error") == "StoreError",
          f"verdict={r['verdict']} err={ev.get('stale_call_error')}")


# ----------------------------------------------------------- short_sync
def gates_trials_and_short_sync():
    out = tmpdir() / "refuse.json"
    rc = ub.main(["--trials", "2", "--out", str(out)])
    check("V-UAEFB-TRIALS-FLOOR", rc == 2 and not out.exists(), f"rc={rc} exists={out.exists()}")
    row = ub.measure_short_sync(3)
    h = ub._reap()
    check("V-UAEFB-SHORT-SYNC-ROW",
          row["n"] == 3 and len(row["trials"]) == 3 and all(t["sync_ms"] > 0 for t in row["trials"])
          and row["expected_modality"] == "sync" and row["chosen_modality"] is None
          and row["chooser"] == ub._router_state() and row["modality_verdict"] == "NO_CHOOSER" and h["leaked"] == 0,
          f"n={row['n']} chooser={row['chooser']} median={row['median']}")


# ------------------------------------------------------------------- F2
def gates_f2():
    r = ub.probe_f2()
    xf = x_fact("F2")
    check("V-UAEFB-F2-NO-FSYNC-IN-X", xf.get("verdict") == "NO_FSYNC", f"x_verdict={xf.get('verdict')}")
    ev = r["evidence"]
    check("V-UAEFB-F2-FSYNC-ON-CURRENT",
          r["verdict"] == "FSYNC_PRESENT" and ev["rename_call_line"] is not None
          and all(line < ev["rename_call_line"] for line in ev["fsync_call_lines"]),
          f"{r['verdict']} {r['source']} fsync={ev.get('fsync_call_lines')} rename_line={ev.get('rename_call_line')}")
    src = tmpdir() / "ct.py"
    src.write_text("import os\n\ndef write_job(path):\n    with open(path, 'w') as f:\n        f.write('x')\n"
                   "        f.flush()\n        os.fsync(f.fileno())\n    os.replace(path, path)\n", encoding="utf-8")
    r = ub.probe_f2(src)
    check("V-UAEFB-F2-FSYNC-POLE", r["verdict"] == "FSYNC_PRESENT", r["verdict"])
    src.write_text("def other():\n    return 1\n", encoding="utf-8")
    r = ub.probe_f2(src)
    check("V-UAEFB-F2-NOT-FOUND-POLE", r["verdict"].startswith("NOT_FOUND"), r["verdict"])


# ----------------------------------------------------------- CHILD_WAIT
def gates_child_wait():
    r = ub.probe_child_wait()
    ev = r["evidence"]
    check("V-UAEFB-CHILD-WAIT-1800-ON-CURRENT",
          r["verdict"] == "EXPIRES_AFTER_S=1800" and ev["value_s"] == 1800 and ev["assignment_line"]
          and ev["expired_verdict_line"] and ev["expired_children_named_lost"] is True and r["waited"] is False,
          f"{r['verdict']} {r['source']} expired_line={ev.get('expired_verdict_line')} "
          f"lost_branch={ev.get('lost_branch_lines')}")
    src = tmpdir() / "ge.py"
    src.write_text("CHILD_WAIT_S = 2 * 3600\n", encoding="utf-8")
    r = ub.probe_child_wait(src)
    check("V-UAEFB-CHILD-WAIT-OTHER-VALUE-POLE", r["verdict"] == "EXPIRES_AFTER_S=7200", r["verdict"])
    src.write_text("OTHER = 5\n", encoding="utf-8")
    r = ub.probe_child_wait(src)
    check("V-UAEFB-CHILD-WAIT-NOT-FOUND-POLE", r["verdict"].startswith("NOT_FOUND"), r["verdict"])


# ------------------------------------------------------------------- F3
def gates_f3():
    d = tmpdir()
    none = [d / "missing-a.json", d / "missing-b.json"]
    r = ub.probe_f3(settings_paths=none)
    ev = r["evidence"]
    xf = x_fact("F3")
    check("V-UAEFB-F3-DISCARDED-IN-X", xf.get("verdict") == "DISCARDED/UNREGISTERED",
          f"x_verdict={xf.get('verdict')}")
    check("V-UAEFB-F3-WRITTEN-ON-CURRENT",
          r["verdict"] == "WRITTEN/UNREGISTERED" and ev["header_claims_payload_written"] is True
          and "tools/test_restart_and_lag.py" in ev["tests_referencing"],
          f"{r['verdict']} header_line={ev['header_claim_line']} stdin_line={ev['stdin_read_line']} "
          f"tests={ev['tests_referencing']}")
    js = d / "w.js"
    js.write_text("/**\n * writes it to a temp file\n */\nconst fs = require('fs');\n"
                  "const payload = fs.readFileSync(0);\nfs.writeFileSync('/tmp/p', payload);\n", encoding="utf-8")
    r = ub.probe_f3(js, settings_paths=none)
    check("V-UAEFB-F3-WRITTEN-POLE", r["evidence"]["code"] == "WRITTEN", r["verdict"])
    settings = d / "settings.json"
    settings.write_text('{"hooks": {"SessionStart": [{"command": "node hooks/async_wrapper.js -- x"}]},'
                        ' "note": "UAEFB-CANARY-NOT-A-SECRET"}', encoding="utf-8")
    r = ub.probe_f3(settings_paths=[settings])
    check("V-UAEFB-F3-REGISTERED-POLE", r["evidence"]["registration"] == "REGISTERED", r["verdict"])
    blob = json.dumps(r)
    check("V-UAEFB-F3-NO-SETTINGS-CONTENT-LEAK",
          "UAEFB-CANARY-NOT-A-SECRET" not in blob and "settings.json" in blob and "SessionStart" not in blob,
          "row carries path only")


# ------------------------------------------------- long_sleep / repeat / chooser
def gates_workloads():
    row = ub.measure_long_sleep(3, sleep_s=1.0)
    ub._reap()
    check("V-UAEFB-LONG-SLEEP-BLOCKS-SYNC",
          row["n"] == 3 and all(t["sync_ms"] >= 1000 and t["bg_caller_blocked_ms"] < t["sync_ms"]
                                for t in row["trials"]) and row["expected_modality"] == "background_or_durable",
          f"median={row['median']}")
    row = ub.measure_repeat_call(3)
    check("V-UAEFB-REPEAT-DUPLICATES-ON-CURRENT",
          row["verdict"] == "DUPLICATES" and all(t["executions"] == 2 and t["duplicates"] == 1 for t in row["trials"]),
          f"{row['verdict']} {[t['executions'] for t in row['trials']]}")
    seen: set = set()

    def dedupe_by_key(key, argv):
        if key in seen:
            return
        seen.add(key)
        subprocess.run(argv, timeout=60, capture_output=True)

    row = ub.measure_repeat_call(3, dispatch=dedupe_by_key)
    check("V-UAEFB-REPEAT-IDEMPOTENT-POLE",
          row["verdict"] == "IDEMPOTENT" and row["dispatcher"] == "dedupe_by_key", row["verdict"])
    d = tmpdir()
    say_sync, say_async = d / "say_sync.py", d / "say_async.py"
    say_sync.write_text("import sys; sys.stdin.read(); print('sync')\n", encoding="utf-8")
    say_async.write_text("import sys; sys.stdin.read(); print('durable_job')\n", encoding="utf-8")
    row = ub.measure_short_sync(3, chooser=say_sync)
    check("V-UAEFB-CHOOSER-CORRECT-SYNC",
          row["modality_verdict"] == "CORRECT" and row["chosen_modality"] == "sync"
          and row["chooser_path"] == "say_sync.py", f"{row['modality_verdict']} path={row['chooser_path']}")
    row = ub.measure_short_sync(3, chooser=say_async)
    check("V-UAEFB-CHOOSER-WRONG-ASYNC-POLE",
          row["modality_verdict"] == "WRONG_ASYNC" and row["chosen_modality"] == "durable_job", row["modality_verdict"])
    # No chooser -> NO_CHOOSER, and the row names the router's state. At W0 router.py did not exist (ABSENT); since
    # W4 (a901072c9) it does (PRESENT). Both poles: the real tree, and ROUTER_SRC pointed at a missing file (08-03).
    row = ub.measure_short_sync(3)
    real_ok = row["chooser"] == ub._router_state() == ("PRESENT" if ub.ROUTER_SRC.exists() else "ABSENT") \
        and row["modality_verdict"] == "NO_CHOOSER"
    saved = ub.ROUTER_SRC
    ub.ROUTER_SRC = tmpdir() / "no_router.py"
    try:
        absent = {"id": "short_sync"}
        ub._modality("short_sync", absent, None)
    finally:
        ub.ROUTER_SRC = saved
    check("V-UAEFB-CHOOSER-ABSENT",
          real_ok and absent["chooser"] == "ABSENT" and absent["modality_verdict"] == "NO_CHOOSER",
          f"real chooser={row['chooser']} {row['modality_verdict']}; missing router -> {absent.get('chooser')} "
          f"{absent.get('modality_verdict')}")
    h = ub._reap()
    check("V-UAEFB-HYGIENE-NO-LEAK", h["spawned"] > 0 and h["leaked"] == 0, json.dumps(h))


# ------------------------------------------------------------------- E2E
def gates_e2e():
    out = tmpdir() / "e2e.json"
    p = subprocess.run([sys.executable, "tools/uaef_baseline.py", "--out", str(out), "--label", "tracer",
                        "--sleep-s", "1.0"], cwd=str(REPO), timeout=120, capture_output=True, text=True)
    ok, ev = False, f"rc={p.returncode}"
    if p.returncode == 0 and out.exists():
        r = json.loads(out.read_text(encoding="utf-8"))
        ids = [w["id"] for w in r["workloads"]]
        facts = {f["id"] for f in r["facts"]}
        ok = (r["schema"] == ub.SCHEMA and ids == ["short_sync", "long_sleep", "repeat_call"]
              and all(w["n"] >= 3 and len(w["trials"]) == w["n"] for w in r["workloads"])
              and facts == {"F1", "F2", "F3", "CHILD_WAIT_EXPIRY"} and r["process_hygiene"]["leaked"] == 0)
        ev += f" ids={ids} facts={sorted(facts)} hygiene={r['process_hygiene']}"
    else:
        ev += f" stderr={p.stderr[-300:]}"
    check("V-UAEFB-E2E-CLI", ok, ev)


# ----------------------------------------------------------------- --check
def _failed_rows(report) -> list[str]:
    return [row for row, ok, _ in ub.check_report(report) if not ok]


def gates_check():
    import copy
    base = ub.build_report("check-fixture", trials=3, sleep_s=0.2)
    bad = _failed_rows(base)
    check("V-UAEFB-CHECK-VALID", not bad, f"failed={bad}")

    r = copy.deepcopy(base)
    w = next(w for w in r["workloads"] if w["id"] == "long_sleep")
    w["n"], w["trials"] = 2, w["trials"][:2]
    bad = _failed_rows(r)
    check("V-UAEFB-CHECK-REJECTS-N2", bad == ["workload:long_sleep"], f"failed={bad}")

    r = copy.deepcopy(base)
    next(f for f in r["facts"] if f["id"] == "F1")["verdict"] = "UNMEASURED"
    bad = _failed_rows(r)
    check("V-UAEFB-CHECK-REJECTS-UNMEASURED", bad == ["fact:F1"], f"failed={bad}")

    r = copy.deepcopy(base)
    r["workloads"] = [w for w in r["workloads"] if w["id"] != "short_sync"]
    bad = _failed_rows(r)
    check("V-UAEFB-CHECK-REJECTS-NO-SHORT-SYNC",
          "short_sync_present" in bad and set(bad) <= {"short_sync_present", "workload:short_sync"}, f"failed={bad}")

    r = copy.deepcopy(base)
    r["process_hygiene"]["leaked"] = 1
    bad = _failed_rows(r)
    check("V-UAEFB-CHECK-REJECTS-LEAK", bad == ["hygiene"], f"failed={bad}")

    d = tmpdir()
    good, mutated = d / "good.json", d / "mutated.json"
    ub.write_report(base, good)
    r["process_hygiene"]["leaked"] = 1
    ub.write_report(r, mutated)

    def cli(path):
        return subprocess.run([sys.executable, "tools/uaef_baseline.py", "--check", str(path)], cwd=str(REPO),
                              timeout=60, capture_output=True, text=True)
    pg, pm, pn = cli(good), cli(mutated), cli(d / "nope.json")
    ok = (pg.returncode == 0 and pm.returncode == 1 and "FAIL hygiene" in pm.stdout and pn.returncode == 1
          and "INFO instrument_sha_matches_current=" in pg.stdout and not (d / "nope.json").exists())
    check("V-UAEFB-CHECK-CLI-EXIT", ok, f"good={pg.returncode} mutated={pm.returncode} missing={pn.returncode}"
          f" mutated_fail_lines={[l for l in pm.stdout.splitlines() if l.startswith('FAIL')]}")


def main() -> int:
    try:
        gates_f1()
        gates_trials_and_short_sync()
        gates_f2()
        gates_child_wait()
        gates_f3()
        gates_workloads()
        gates_e2e()
        gates_check()
    finally:
        for d in TMPS:
            shutil.rmtree(d, ignore_errors=True)
    print(f"\n{passes} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
