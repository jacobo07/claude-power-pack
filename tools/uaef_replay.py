#!/usr/bin/env python
"""uaef_replay.py -- UAEF W7 historical incident replay (08-CONTEXT D2).

Each recorded incident class is replayed as data against the CURRENT code, and the replay itself computes a
verdict per case: PREVENTED (the fabric refuses the failure), DETECTED (the failure is seen and named),
FIXED_ELSEWHERE (the fixing commit exists as a git object but is not on this branch) or NOT_COVERED (an honest
gap, carried to W8 as a finding). No verdict is typed in by hand: every row is derived from the evidence the
replay measured, and V-DJ-ADV-REPLAY-REPORT re-derives it from the committed report.

Two pure detectors live here (replay detectors, not rewrites of the code they judge):
  * wall_guard: launch findings item 2, a rotation wall below the measured fresh-session footprint x 1.5;
  * liveness_verdict: launch findings item 3, "host says working" versus "worker made a tool call since launch".

Isolation:
  * every durable-job store is a fresh mkdtemp path; the live store ~/.claude/state/durable_jobs.sqlite3 is never
    opened (CPP_DURABLE_JOB_DB and GSD_LONG_RUN_STATE_DIR default to temp dirs before any import that reads them);
  * git is used read-only: `rev-parse HEAD`, `cat-file -e <sha>^{commit}` and `merge-base --is-ancestor`.

The report (schema uaef.replay/1) passes an allowlist-of-keys plus denylist-of-values scrub before it is written:
no home path, no secret pattern, no command text. write_report refuses a report that fails the scrub.

CLI (from the repo root):
  python tools/uaef_replay.py [--out PATH] [--md PATH] [--json]
    --out   report JSON (default vault/programs/uaef/replay-report.json)
    --md    the short Markdown table (default: --out with suffix .md)
    --json  also print the report
  Exit 0 when the report was written, 2 when the scrub refused it.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"

# Before any import that reads them: the mission state dir and the default job store point at temp dirs, so
# nothing below can reach ~/.claude/state even by accident.
if not os.environ.get("GSD_LONG_RUN_STATE_DIR"):
    os.environ["GSD_LONG_RUN_STATE_DIR"] = tempfile.mkdtemp(prefix="uaef_replay_state_")
if not os.environ.get("CPP_DURABLE_JOB_DB"):
    os.environ["CPP_DURABLE_JOB_DB"] = str(Path(tempfile.mkdtemp(prefix="uaef_replay_db_")) / "guard.sqlite3")
for _p in (str(ROOT), str(TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from modules.durable_job import integration as dji  # noqa: E402
from modules.durable_job.store import CHECKPOINTABLE, PURE, QUEUED, SUCCEEDED, DurableJobStore  # noqa: E402

import gsd_epoch  # noqa: E402
import gsd_milestone_scaffold as gms  # noqa: E402

SCHEMA = "uaef.replay/1"
PREVENTED, DETECTED, FIXED_ELSEWHERE, NOT_COVERED = "PREVENTED", "DETECTED", "FIXED_ELSEWHERE", "NOT_COVERED"
VERDICTS = (PREVENTED, DETECTED, FIXED_ELSEWHERE, NOT_COVERED)
DEFAULT_OUT = ROOT / "vault" / "programs" / "uaef" / "replay-report.json"
FIXTURES = ROOT / "vault" / "programs" / "uaef" / "replay-fixtures" / "liveness.json"
CAMPAIGN_PLAN = ROOT / "vault" / "plans" / "uaef-campaign-20261210.md"
MAX_STRING = 400

# ------------------------------------------------------------------------------------------------ detectors
FRESH_FLOOR_FACTOR = 1.5
_REFUSE_BELOW_FLOOR = True  # mutation-drill switch (tests only): False accepts any wall (drill V-DJ-ADV-MUT-WALL-GUARD)
LIVENESS_GRACE_S = 300
_REQUIRE_TOOL_CALL = True   # mutation-drill switch (tests only): False reads a working host as LIVE (V-DJ-ADV-MUT-LIVENESS)

OK, BELOW_FRESH_FLOOR, UNMEASURED = "OK", "BELOW_FRESH_FLOOR", "UNMEASURED"
LIVE, STARTING, GREEN_BUT_DEAD, NOT_WORKING = "LIVE", "STARTING", "GREEN_BUT_DEAD", "NOT_WORKING"


def _real(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _real_positive(x) -> bool:
    return _real(x) and x > 0


def wall_guard(wall_tokens, fresh_floor_tokens, factor=FRESH_FLOOR_FACTOR) -> dict:
    """Launch findings item 2: refuse a rotation wall below the measured fresh-session footprint x factor.

    min_wall = ceil(fresh_floor x factor); OK when wall >= min_wall, else BELOW_FRESH_FLOOR. Every input must be a
    real number > 0 (not a bool, not NaN): otherwise UNMEASURED and ok False, because a floor that was not measured
    cannot license a wall. This is the pure check only. It is NOT wired into `envelope --autocompact` in W7: that
    code is being changed by 7d1603178 on feature/knowledge-acquisition, so wiring it here would conflict at merge
    (backlog: wire it after that merge)."""
    out = {"ok": False, "verdict": UNMEASURED, "factor": factor if _real(factor) else None,
           "wall": wall_tokens if _real(wall_tokens) else None,
           "fresh_floor": fresh_floor_tokens if _real(fresh_floor_tokens) else None, "min_wall": None}
    if not (_real_positive(wall_tokens) and _real_positive(fresh_floor_tokens) and _real_positive(factor)):
        out["reason"] = "wall, fresh floor and factor must be real numbers > 0: an unmeasured floor licenses nothing"
        return out
    min_wall = math.ceil(fresh_floor_tokens * factor)
    ok = wall_tokens >= min_wall if _REFUSE_BELOW_FLOOR else True
    out.update(ok=ok, verdict=OK if ok else BELOW_FRESH_FLOOR, min_wall=min_wall,
               reason=f"wall {wall_tokens} {'>=' if wall_tokens >= min_wall else '<'} ceil({fresh_floor_tokens} x "
                      f"{factor}) = {min_wall}")
    return out


def liveness_verdict(rec: dict, *, grace_s: float = LIVENESS_GRACE_S) -> dict:
    """Launch findings item 3: separate "the host says working" from "the worker made a tool call since launch".

    host_state other than "working" -> NOT_WORKING. A missing or non-numeric launched_at / observed_at, or an
    observation before the launch -> UNMEASURED (never LIVE). Only tool calls at or after launched_at count. Zero
    calls past the grace period -> GREEN_BUT_DEAD (an unanswerable dialog looks exactly like this); zero calls inside
    it -> STARTING; otherwise LIVE."""
    host = rec.get("host_state")
    if host != "working":
        return {"verdict": NOT_WORKING, "calls_since_launch": None, "age_s": None,
                "reason": f"host_state {str(host)[:40]!r} is not working"}
    launched, observed = rec.get("launched_at"), rec.get("observed_at")
    if not (_real(launched) and _real(observed)) or observed < launched:
        return {"verdict": UNMEASURED, "calls_since_launch": None, "age_s": None,
                "reason": "launched_at / observed_at missing, non-numeric or out of order: liveness unmeasured"}
    age = observed - launched
    calls = [t for t in (rec.get("tool_call_times") or []) if _real(t) and t >= launched]
    if not _REQUIRE_TOOL_CALL:
        verdict = LIVE  # the mutant: a working host is taken at its word
    elif calls:
        verdict = LIVE
    elif age >= grace_s:
        verdict = GREEN_BUT_DEAD
    else:
        verdict = STARTING
    return {"verdict": verdict, "calls_since_launch": len(calls), "age_s": age,
            "reason": f"{len(calls)} tool call(s) since launch, {age:g} s after launch (grace {grace_s:g} s)"}


def load_fixtures(path=FIXTURES) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["cases"]


# ------------------------------------------------------------------------------------------------ git (read-only)
def _git_exe() -> str | None:
    """Git for Windows first, then PATH (tools/uaef_baseline._git_head's two candidates, in the other order).
    Measured on this host (08-02): PATH resolves to an MSYS git whose runtime brace-expands argv, so
    `<sha>^{commit}` arrived as `<sha>^commit` and every launch commit read as missing."""
    win = Path("C:/Program Files/Git/cmd/git.exe")
    if win.exists():
        return str(win)
    return shutil.which("git")


def _git(*args) -> subprocess.CompletedProcess:
    exe = _git_exe()
    if exe is None:
        return subprocess.CompletedProcess(["git", *args], 127, "", "git not found")
    try:
        return subprocess.run([exe, "-C", str(ROOT), *args], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(["git", *args], 126, "", exc.__class__.__name__)


def _git_head() -> str:
    r = _git("rev-parse", "HEAD")
    head = (r.stdout or "").strip()
    return head if r.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", head) else "UNMEASURED"


def _commit_facts(sha: str) -> tuple[bool, bool]:
    """(commit_exists, on_branch), read-only. commit_exists: `cat-file -e <sha>^{commit}` exits 0 AND `cat-file -t
    <sha>` prints `commit` (the second form has no brace syntax, so it holds under either git). on_branch:
    `merge-base --is-ancestor <sha> HEAD` exits 0."""
    peeled = _git("cat-file", "-e", sha + "^{commit}").returncode == 0
    t = _git("cat-file", "-t", sha)
    exists = peeled and t.returncode == 0 and (t.stdout or "").strip() == "commit"
    on_branch = exists and _git("merge-base", "--is-ancestor", sha, "HEAD").returncode == 0
    return exists, on_branch


# ------------------------------------------------------------------------------------------------ cases
class _Clock:
    def __init__(self, t: float = 1000.0):
        self.t = t

    def now(self) -> float:
        return self.t


def _tmp_db(tag: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=f"uaef_replay_{tag}_")) / "jobs.sqlite3"


def _row(case_id: str, klass: str, source: str, verdict: str, evidence: dict, scope: str, **extra) -> dict:
    assert verdict in VERDICTS, verdict
    row = {"id": case_id, "class": klass, "source": source, "verdict": verdict, "evidence": evidence,
           "scope": scope}
    row.update({k: v for k, v in extra.items() if v is not None})
    return row


def case_armed_never_started() -> dict:
    """Plan class: a mission was armed but its worker never started (never acked). The fabric analog: a job claimed
    by a worker that recorded no process. It must not HOLD the mission, and once the lease lapses it is reclaimed."""
    clk = _Clock()
    mission = "m-replay-armed"
    with DurableJobStore(_tmp_db("armed"), clock=clk.now) as st:
        jid, _ = st.enqueue(mission, dji.OBLIGATION_KIND, "toolu_armed", "1", CHECKPOINTABLE,
                            payload={"prompt_ref": None}, actor="replay")
        st.claim(jid, "worker-never-started", lease_s=60)
        during = dji.store_verdict(mission, st)
        clk.t += 61
        moved = st.recover_expired(actor="replay")
        after = dji.store_verdict(mission, st)
    recovered = dict(moved).get(jid)
    evidence = {"running_while_unstarted": len(during["running"]), "held_while_unstarted": during["verdict"] == "HOLD",
                "recovered_state": recovered, "recoverable_after": jid in after["recoverable"]}
    verdict = DETECTED if (evidence["running_while_unstarted"] == 0 and not evidence["held_while_unstarted"]
                           and recovered == QUEUED) else NOT_COVERED
    return _row("armed-never-started", "armed, never started", "plan", verdict, evidence,
                "fabric analog: a claimed job whose worker recorded no process never holds the mission and is "
                "reclaimed QUEUED when its lease lapses; the mission-level worker_acked ledger check is outside the "
                "fabric and is not replayed")


def case_lost_children_at_expired() -> dict:
    """Plan class: a background child outlives gsd_epoch's 30-minute wait and the transcript verdict reads EXPIRED.
    Before the fabric the child was simply lost. Replayed against the REAL turn-end decision: the obligation is
    registered in a temp store, and the store's verdict is handed to decide_turn_end as its store_children input."""
    oid = "toolu_adv_lost"
    mission = "m-replay"
    with DurableJobStore(_tmp_db("lost")) as st:
        ids = dji.register_obligations(mission, [{"id": oid, "kind": "agent", "state": "pending"}], st)
        rec = {"owner": {"session_id": "s-replay"}, "mission_id": mission, "epoch": 1, "state": "RUNNING"}
        decision = gsd_epoch.decide_turn_end(
            rec, events=[],
            tokens=lambda _sid: 1000,
            children=lambda _sid, _now: {"verdict": "EXPIRED", "pending": [{"tool_use_id": oid}], "unconsumed": []},
            last_turn_at=lambda _sid: None,
            store_children=lambda mid: dji.store_verdict(mid, st))
    ev = decision.get("evidence") or {}
    recoverable = [str(x) for x in (ev.get("children_recoverable") or [])]
    lost = [str(x) for x in (ev.get("children_lost") or [])]
    verdict = PREVENTED if recoverable == [oid] and lost == [] else NOT_COVERED
    return _row("lost-children-at-expired", "lost children at EXPIRED", "plan", verdict,
                {"children_recoverable": recoverable, "children_lost": lost,
                 "obligations_registered": len(ids), "held": decision.get("decision") == gsd_epoch.HOLD},
                "real gsd_epoch.decide_turn_end with an EXPIRED transcript verdict and a temp store holding the "
                "registered obligation; PREVENTED when the child is recoverable from the store, not lost")


def case_wrong_terminal_delivery() -> dict:
    """Plan class: a result reaches the wrong consumer/session. Mission A's result is delivered to and consumed by
    mission B's consumer; A must still hold with it unconsumed, and B's own view must never list it."""
    a, b = "m-replay-a", "m-replay-b"
    with DurableJobStore(_tmp_db("wrong")) as st:
        jid, _ = st.enqueue(a, "result", "r1", "1", PURE, payload={"argv": []}, actor="replay")
        f = st.claim(jid, "worker-A")
        rid = st.put_result(jid, f, b"mission A's answer")
        st.finish(jid, f, SUCCEEDED)
        st.ack(rid, dji.consumer_for(b), "delivered")
        st.ack(rid, dji.consumer_for(b), "consumed")
        va = dji.store_verdict(a, st)
        b_view = [r["result_id"] for r in st.unconsumed(dji.consumer_for(b), mission_id=b)]
        wrong_acks = sum(1 for x in st.acks(rid) if x["consumer_id"] == dji.consumer_for(b))
    evidence = {"a_held": va["verdict"] == "HOLD", "a_unconsumed_names_result": rid in va["unconsumed"],
                "b_lists_result": rid in b_view, "wrong_consumer_acks": wrong_acks}
    verdict = PREVENTED if (evidence["a_held"] and evidence["a_unconsumed_names_result"]
                            and not evidence["b_lists_result"]) else NOT_COVERED
    return _row("wrong-terminal-delivery", "wrong-terminal delivery", "plan", verdict, evidence,
                "acks are per consumer: another mission's delivered+consumed acks do not consume this mission's "
                "result, so the owning mission keeps holding it and the wrong mission never sees it as its own")


def case_green_but_dead(fixtures_path=FIXTURES) -> dict:
    """Plan class: the host says working but no tool call has happened since launch. liveness_verdict runs over
    every recorded fixture; DETECTED when each verdict equals the fixture's expected value."""
    rows = [{"id": c["id"], "verdict": liveness_verdict(c)["verdict"], "expected": c["expected"]}
            for c in load_fixtures(fixtures_path)]
    matched = sum(1 for r in rows if r["verdict"] == r["expected"])
    verdict = DETECTED if rows and matched == len(rows) else NOT_COVERED
    return _row("green-but-dead", "green-but-dead", "plan", verdict,
                {"fixtures": len(rows), "matched": matched, "fixture_verdicts": rows},
                "liveness_verdict over vault/programs/uaef/replay-fixtures/liveness.json (constructed from the "
                "recorded finding, not raw transcripts); a replay detector, the mission sweep is not edited")


_ELSEWHERE = "fixed on feature/knowledge-acquisition; not on uaef/v1"


def case_launch(sha: str, case_id: str, klass: str, extra: dict | None = None, w8_finding: str | None = None) -> dict:
    """A launch finding fixed on another branch: FIXED_ELSEWHERE only when the fixing commit exists as a git object
    and is NOT an ancestor of HEAD (read-only git). A missing object is NOT_COVERED."""
    exists, on_branch = _commit_facts(sha)
    if exists and not on_branch:
        verdict, scope = FIXED_ELSEWHERE, f"{klass}: {_ELSEWHERE}; the commit is verified as a git object only"
    elif exists:
        verdict, scope = NOT_COVERED, f"{klass}: the commit is on this branch, so it must be replayed directly"
    else:
        verdict, scope = NOT_COVERED, f"{klass}: the fixing commit is not in this object store"
    return _row(case_id, klass, "launch finding", verdict, {"commit_exists": exists, "on_branch": on_branch,
                                                            **(extra or {})},
                scope, fixing_commit=sha if exists else None, w8_finding=w8_finding)


def case_launch_014283a9e() -> dict:
    fx = next(c for c in load_fixtures() if c["id"] == "launch-014283a9e-mcp-dialog")
    return case_launch("014283a9e", "launch-014283a9e",
                       "green-but-dead launch: an unanswerable host dialog is invisible to liveness",
                       {"liveness_verdict": liveness_verdict(fx)["verdict"]})


def case_launch_a68836237() -> dict:
    return case_launch("a68836237", "launch-a68836237", "identity gap between launch and acknowledgement")


def case_launch_7d1603178() -> dict:
    g = wall_guard(175000, 90091)
    finding = ("the x1.5 guard does not refuse the recorded 175k wall over a 90,091 fresh floor (min wall "
               f"{g['min_wall']}); the factor is locked by D2 and not changed in W7") if g["verdict"] == OK else None
    return case_launch("7d1603178", "launch-7d1603178", "wall below the fresh-session floor",
                       {"wall_guard": g}, w8_finding=finding)


def _scaffold_line_map(text: str) -> list[tuple[int, str]]:
    """(line number, label) of each phase phases_from_packet accepts, by re-running its _PHASE_LINE selection
    (same name cleanup, length filter, de-duplication and 12-phase cap). No line text is recorded."""
    seen, out = set(), []
    for i, line in enumerate(text.splitlines(), 1):
        m = gms._PHASE_LINE.match(line)
        if not m:
            continue
        label = (m.group(2) or "").upper()
        name = re.sub(r"[`*_]", "", m.group(4)).strip().rstrip(":")
        name = re.split(r"(?<=[a-z0-9)])[.;] ", name, maxsplit=1)[0][:70].strip()
        if len(name) < 4:
            continue
        k = label or name.lower()
        if k in seen:
            continue
        seen.add(k)
        out.append((i, label))
        if len(out) >= 12:
            break
    return out


def case_scaffolder_20ff285e4() -> dict:
    """Launch finding 20ff285e4 (on this branch): the arm-time scaffolder read a numbered prose list as phases.
    20ff285e4 hand-corrected the ROADMAP; replayed directly by running phases_from_packet on the campaign plan."""
    text = CAMPAIGN_PLAN.read_text(encoding="utf-8")
    phases = gms.phases_from_packet(text, "fallback")
    line_map = _scaffold_line_map(text)
    labelled = sum(1 for _, lab in line_map if lab.startswith("W"))
    extra = len(phases) - labelled
    exists, on_branch = _commit_facts("20ff285e4")
    evidence = {"phases_total": len(phases), "labelled_w": labelled, "extra": extra,
                "extra_line_numbers": [i for i, lab in line_map if not lab.startswith("W")],
                "line_map_consistent": len(line_map) == len(phases), "commit_exists": exists, "on_branch": on_branch}
    finding = None
    if extra == 0:
        verdict = PREVENTED
    else:
        verdict = NOT_COVERED
        finding = ("20ff285e4 corrected the ROADMAP by hand; phases_from_packet still reads numbered prose lists as "
                   "phases (tools/gsd_milestone_scaffold.py:26,44-63)")
    return _row("launch-20ff285e4", "packet parser over-matches prose", "launch finding", verdict, evidence,
                "replayed directly on this branch: tools/gsd_milestone_scaffold.phases_from_packet over "
                "vault/plans/uaef-campaign-20261210.md; the scaffolder is not edited in W7 (second consumer in the "
                "ascension autopilot)", fixing_commit="20ff285e4" if exists else None, w8_finding=finding)


DEFAULT_CASES = (case_armed_never_started, case_lost_children_at_expired, case_wrong_terminal_delivery,
                 case_green_but_dead, case_launch_014283a9e, case_launch_a68836237, case_launch_7d1603178,
                 case_scaffolder_20ff285e4)

_EVIDENCE_KEYS = (
    "running_while_unstarted", "held_while_unstarted", "recovered_state", "recoverable_after",      # armed
    "children_recoverable", "children_lost", "obligations_registered", "held",                       # lost children
    "a_held", "a_unconsumed_names_result", "b_lists_result", "wrong_consumer_acks",                   # wrong terminal
    "fixtures", "matched", "fixture_verdicts", "expected",                                            # green-but-dead
    "commit_exists", "on_branch", "liveness_verdict",                                                 # launch rows
    "wall_guard", "ok", "wall", "fresh_floor", "factor", "min_wall", "reason",                        # wall guard
    "phases_total", "labelled_w", "extra", "extra_line_numbers", "line_map_consistent",               # scaffolder
)
REPORT_KEYS = frozenset((
    "schema", "generated_at", "git_head", "cases", "counts", "notes",
    "id", "class", "source", "verdict", "evidence", "scope", "w8_finding", "fixing_commit",
    *VERDICTS, *_EVIDENCE_KEYS,
))


# ------------------------------------------------------------------------------------------------ report
def build_report(cases=None) -> dict:
    fns = DEFAULT_CASES if cases is None else cases
    rows = [fn() for fn in fns]
    counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in VERDICTS}
    return {"schema": SCHEMA,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "git_head": _git_head(),
            "cases": rows,
            "counts": counts,
            "notes": [
                "Every verdict is computed by the replay from the evidence in its row; none is typed in.",
                "plan rows: PREVENTED or DETECTED when the replayed fabric behaviour holds, NOT_COVERED otherwise.",
                "launch rows fixed on another branch: FIXED_ELSEWHERE only when a read-only git lookup finds the "
                "fixing commit object and it is not an ancestor of HEAD; no row claims the fix is on uaef/v1.",
                "launch-20ff285e4 is on this branch and replayed directly: PREVENTED only when the scaffolder reads "
                "no extra phases from the campaign plan.",
                "NOT_COVERED rows and every w8_finding are honest gaps and go to W8 as findings.",
            ]}


_SECRET_RX = re.compile(r"ghp_|github_pat_|sk-ant-|AKIA|PRIVATE KEY")
_HOME_FRAGMENTS = ("\\users\\", "/users/", "/home/")
_DRIVE_RX = re.compile(r"\b[A-Za-z]:[\\/]")
_CMD_RX = re.compile(
    r"(?i)\b(?:python[0-9.]*|pythonw|py|bash|sh|zsh|cmd|powershell|pwsh|node|ssh|git)(?:\.exe)?\s+"
    r"(?:-{1,2}[A-Za-z]|[\w.\\/:-]+\.(?:py|sh|ps1|js|cmd|bat)\b)")


def _bad_string(node: str, homes: set, max_len: int = MAX_STRING) -> bool:
    """A string carrying a home path, a drive path, a secret pattern, command-shaped text or over max_len chars."""
    low = node.lower()
    return bool(any(h in low for h in homes) or any(f in low for f in _HOME_FRAGMENTS) or _DRIVE_RX.search(node)
                or _SECRET_RX.search(node) or _CMD_RX.search(node) or "sys.executable" in node
                or len(node) > max_len)


def _homes() -> set:
    home = str(Path.home()).lower()
    return {home, home.replace("\\", "/")}


def _walk_violations(report, keys, max_len: int) -> list[str]:
    homes = _homes()
    out: list[str] = []

    def walk(node, path):
        if isinstance(node, dict):
            for k, val in node.items():
                if keys is not None and k not in keys:
                    out.append(f"{path}.<key>")
                    continue
                walk(val, f"{path}.{k}")
        elif isinstance(node, list):
            for i, val in enumerate(node):
                walk(val, f"{path}[{i}]")
        elif isinstance(node, str):
            if _bad_string(node, homes, max_len):
                out.append(path)
        elif node is None or isinstance(node, bool) or (isinstance(node, (int, float)) and math.isfinite(node)):
            return
        else:
            out.append(path)

    walk(report, "$")
    return out


def value_violations(obj, max_len: int = MAX_STRING) -> list[str]:
    """The value half of scrub_violations, with no key allowlist: JSON paths of every string that carries a home
    path, a drive path, a secret pattern, command-shaped text or more than max_len characters, and of every
    non-JSON-finite scalar. Reused by tools/uaef_compare.py (08-03). Never returns the offending value itself."""
    return _walk_violations(obj, None, max_len)


def scrub_violations(report) -> list[str]:
    """JSON paths of every key outside REPORT_KEYS and every string that carries a home path, a secret pattern,
    command-shaped text or more than MAX_STRING characters. Never returns the offending value itself."""
    return _walk_violations(report, REPORT_KEYS, MAX_STRING)


def _summary(evidence: dict) -> str:
    parts = []
    for k in sorted(evidence):
        v = evidence[k]
        if isinstance(v, dict):
            v = "{" + ", ".join(f"{a}={b}" for a, b in sorted(v.items()) if a != "reason") + "}"
        elif isinstance(v, list):
            v = "[" + ", ".join(f"{x['id']}:{x['verdict']}" if isinstance(x, dict) else str(x) for x in v) + "]"
        parts.append(f"{k}={v}")
    return "; ".join(parts).replace("|", "/")


def render_md(report: dict) -> str:
    lines = [f"# UAEF W7 historical incident replay ({report['schema']})", "",
             f"Generated {report['generated_at']} at git head `{report['git_head'][:12]}` by the replay tool "
             "(tools/uaef_replay.py). Every verdict is computed from the row's evidence; this file is rendered "
             "from the JSON report and never edited by hand.", "",
             "| case | class | verdict | evidence summary | W8 finding |", "|---|---|---|---|---|"]
    for r in report["cases"]:
        lines.append(f"| `{r['id']}` | {r['class']} | **{r['verdict']}** | {_summary(r['evidence'])} | "
                     f"{(r.get('w8_finding') or '').replace('|', '/')} |")
    lines += ["", "Counts: " + ", ".join(f"{v} {report['counts'].get(v, 0)}" for v in VERDICTS), ""]
    lines += [f"- {n}" for n in report["notes"]]
    return "\n".join(lines) + "\n"


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def write_report(report: dict, out, md=None) -> Path:
    bad = scrub_violations(report)
    if bad:
        raise ValueError("replay report refused: scrub violations at " + ", ".join(bad[:20]))
    out = Path(out)
    _atomic_write(out, (json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    if md is not None:
        _atomic_write(Path(md), render_md(report).encode("utf-8"))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="uaef_replay.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--md", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    md = Path(a.md) if a.md else out.with_suffix(".md")
    report = build_report()
    try:
        write_report(report, out, md)
    except ValueError as exc:
        print(f"REFUSED {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    print(f"replay report written: {len(report['cases'])} case(s), counts {report['counts']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
