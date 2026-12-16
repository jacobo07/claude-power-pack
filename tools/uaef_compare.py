#!/usr/bin/env python
"""uaef_compare.py -- UAEF W7 benchmark comparison, X-prime versus X (08-CONTEXT D3).

It reads two records of the W0 instrument (tools/uaef_baseline.py): X (pre-fabric, no chooser) and X-prime (the
same instrument, unchanged, with tools/uaef_router_chooser.py as chooser). Every field of the comparison is DERIVED
from those two files plus one supplementary measurement; nothing is typed in. check_comparison() recomputes every
derived field and names each mismatch, so a hand-edited or tampered comparison is caught.

Supplementary rows (the instrument CLI cannot see the fabric on these two points by construction):
  * repeat_call_fabric: the instrument's own, unchanged measure_repeat_call(trials, dispatch=fabric_dispatch). The
    dispatcher enqueues through tools/job.py on a mkdtemp job store (--db, never the live store) and runs the job
    only when the enqueue created it.
  * child_wait_recoverable: the replay case lost-children-at-expired (tools/uaef_replay.py), which drives the real
    gsd_epoch.decide_turn_end against a temp store. The instrument reads only the CHILD_WAIT_S constant.

The written JSON and Markdown pass a scrub before any byte is written: a key allowlist plus the value checks of
uaef_replay.value_violations (no home path, drive path, secret pattern or command text).

CLI (from the repo root):
  python tools/uaef_compare.py --x X.json --x-prime XP.json --out CMP.json --md CMP.md
      [--supplementary-trials 5] [--supplementary-out SUP.json | --supplementary-from SUP.json]
  --supplementary-out persists the first supplementary measurement before the comparison is written;
  --supplementary-from reuses a persisted one and measures nothing.
  Exit 0 when the comparison was written, 2 when the scrub refused it (or an input could not be read).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for _p in (str(ROOT), str(TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import uaef_baseline  # noqa: E402
import uaef_replay  # noqa: E402 -- sets temp GSD_LONG_RUN_STATE_DIR / CPP_DURABLE_JOB_DB defaults on import

SCHEMA = "uaef.benchmark-compare/1"
XPRIME_LABEL = "X-prime"
TRIALS_EXPECTED = 5
TIMED = ("short_sync", "long_sleep")
MEDIAN_KEYS = ("sync_ms", "bg_caller_blocked_ms", "bg_total_ms")
FACT_IDS = ("F1", "F2", "F3", "CHILD_WAIT_EXPIRY")
REPEAT_VERDICTS = ("IDEMPOTENT", "DUPLICATES", "MIXED", "UNMEASURED")
JOB = TOOLS / "job.py"
REPEAT_NOTE = "instrument CLI path is subprocess.run by construction"

# Per fact: what the instrument's probe actually reads, and whether it can observe the UAEF campaign at all
# (08-PLAN-CHECK W2). by_construction True: the probe reads a target no campaign change touched, so an unflipped
# value says nothing about the fabric. F1-F3 read the pre-fabric targets that W1 itself fixed in place (commit
# 70d5d740c, "F1 lease fence, F2 fsync before rename, F3 wrapper delivers payload"), so they CAN flip; none of them
# reads modules/durable_job.
FACT_META = {
    "F1": {"expected_flip": "UNFENCED -> FENCED",
           "measured_target": "modules.knowledge_acquisition Store.transition, reproduced in a temp DB (the "
                              "pre-fabric knowledge-acquisition store, fixed in place by W1 70d5d740c; not "
                              "modules.durable_job)",
           "by_construction": False,
           "fabric_evidence": "the durable-job fence is certified separately by V-DJ-ADV fault 1 and fault 2"},
    "F2": {"expected_flip": "NO_FSYNC -> FSYNC",
           "measured_target": "write_job in tools/continuation_transport.py, read via ast (fixed in place by W1 "
                              "70d5d740c)",
           "by_construction": False,
           "fabric_evidence": "the durable-job store itself writes through SQLite transactions, not write_job"},
    "F3": {"expected_flip": "DISCARDED -> WRITTEN or retired",
           "measured_target": "hooks/async_wrapper.js header claim versus its code, plus settings registration "
                              "(code fixed in place by W1 70d5d740c; registration is read, never changed)",
           "by_construction": False,
           "fabric_evidence": "registration is outside the campaign's authority (no settings.json edit)"},
    "CHILD_WAIT_EXPIRY": {"expected_flip": "EXPIRED -> recoverable",
                          "measured_target": "the CHILD_WAIT_S constant and the EXPIRED branch of decide_turn_end in "
                                             "tools/gsd_epoch.py, read via ast",
                          "by_construction": True,
                          "fabric_evidence": "supplementary child_wait_recoverable (replay case "
                                             "lost-children-at-expired through the real decide_turn_end)"},
}

MUST_NOT_ASYNC_REASON = ("the instrument scores must-not-async by the workload name short_sync (_modality); a second "
                         "case would change the instrument and its sha256, and D3 locks a rerun unchanged, so the "
                         "instrument covers one (08-CONTEXT D3: otherwise record that the instrument covers one)")

NOTE_CHOOSER = ("chooser semantics: router.decide(cls=unknown, job_class from the payload) settles only the off switch "
                "and durable-required; otherwise the router's own duration rule (modality_for over thresholds_for of "
                "the loaded config) is applied to the instrument's measured median")
NOTE_NO_STORE = ("the chooser opens no job store, so measured history and W6 learned priors play no part in the "
                 "X-prime choices; the live store is out of bounds")
NOTE_REPIN = ("D3 re-pin route declined: D3 also locks a rerun of the instrument UNCHANGED, so its probes were not "
              "re-pointed at the fabric; the supplementary rows (repeat_call_fabric, child_wait_recoverable) and the "
              "replay cases stand in for the facts the instrument cannot observe by construction")
NOTE_REPEAT = ("repeat_call in both records dispatches through plain subprocess.run (the instrument CLI path), so "
               "it re-measures the pre-fabric path by construction; the fabric is measured in "
               "supplementary.repeat_call_fabric with the same, unchanged measurement function")


def _long_sleep_note(med_ms) -> str:
    return (f"long_sleep reads WRONG_SYNC in X-prime: its measured median ({med_ms} ms) is below the router's "
            "background_s threshold (30 s), so the router chooses sync, while the W0 expectation is "
            "background_or_durable for any multi-second block; a threshold disagreement reported as measured, "
            "not tuned (W8 finding for the Owner)")


ALLOWED_KEYS = frozenset((
    "schema", "generated_at", "x", "x_prime", "instrument_unchanged", "workloads", "facts", "supplementary",
    "must_not_async", "notes", "repin", "commit", "sha256",
    "label", "git_head", "host", "platform", "python", "instrument_sha256", "trials_requested",
    "id", "n", "median", "delta", "chooser", "chosen_modality", "modality_verdict", "expected_modality",
    "host_noise_sync_ms_spread", "verdict", "dispatcher", "note", *MEDIAN_KEYS,
    "flipped", "expected_flip", "measured_target", "by_construction", "fabric_evidence",
    "repeat_call_fabric", "child_wait_recoverable", "trials", "key", "executions", "duplicates", "store",
    "error", "source", "replay_case", "measured_at",
    "cases", "instrument_covers", "reason", "x_prime_chosen", "x_prime_verdict",
))


# ------------------------------------------------------------------------------------------------ derive
def _header(rep: dict) -> dict:
    host = rep.get("host") or {}
    return {"label": rep.get("label"), "git_head": rep.get("git_head"), "generated_at": rep.get("generated_at"),
            "host": {"platform": host.get("platform"), "python": host.get("python")},
            "instrument_sha256": (rep.get("instrument") or {}).get("sha256"),
            "trials_requested": rep.get("trials_requested")}


def _by_id(rep: dict) -> dict:
    return {w.get("id"): w for w in rep.get("workloads") or [] if isinstance(w, dict)}


def _pair(a, b) -> dict:
    return {"x": a, "x_prime": b}


def _spread(w: dict):
    vals = [t.get("sync_ms") for t in w.get("trials") or [] if isinstance(t, dict)]
    vals = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return round(max(vals) - min(vals), 3) if vals else None


def _delta(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) \
            and not isinstance(b, bool):
        return round(b - a, 3)
    return None


def _timed_row(wid: str, wx: dict, wp: dict) -> dict:
    mx, mp = wx.get("median") or {}, wp.get("median") or {}
    return {"id": wid, "n": _pair(wx.get("n"), wp.get("n")),
            "expected_modality": wp.get("expected_modality", wx.get("expected_modality")),
            "median": {k: {"x": mx.get(k), "x_prime": mp.get(k), "delta": _delta(mx.get(k), mp.get(k))}
                       for k in MEDIAN_KEYS},
            "chooser": _pair(wx.get("chooser"), wp.get("chooser")),
            "chosen_modality": _pair(wx.get("chosen_modality"), wp.get("chosen_modality")),
            "modality_verdict": _pair(wx.get("modality_verdict"), wp.get("modality_verdict")),
            "host_noise_sync_ms_spread": _pair(_spread(wx), _spread(wp))}


def compare(x: dict, xp: dict, supplementary: dict) -> dict:
    """The comparison, derived from the two records and the supplementary measurement only."""
    bx, bp = _by_id(x), _by_id(xp)
    workloads = [_timed_row(wid, bx.get(wid) or {}, bp.get(wid) or {}) for wid in TIMED]
    rx, rp = bx.get("repeat_call") or {}, bp.get("repeat_call") or {}
    workloads.append({"id": "repeat_call", "n": _pair(rx.get("n"), rp.get("n")),
                      "verdict": _pair(rx.get("verdict"), rp.get("verdict")),
                      "dispatcher": _pair(rx.get("dispatcher"), rp.get("dispatcher")), "note": REPEAT_NOTE})
    fx = {f.get("id"): f for f in x.get("facts") or [] if isinstance(f, dict)}
    fp = {f.get("id"): f for f in xp.get("facts") or [] if isinstance(f, dict)}
    facts = []
    for fid in FACT_IDS:
        a, b = (fx.get(fid) or {}).get("verdict"), (fp.get(fid) or {}).get("verdict")
        facts.append({"id": fid, "x": a, "x_prime": b, "flipped": a != b, **FACT_META[fid]})
    ss = bp.get("short_sync") or {}
    notes = [NOTE_CHOOSER, NOTE_NO_STORE, NOTE_REPEAT, NOTE_REPIN]
    ls = bp.get("long_sleep") or {}
    if ls.get("modality_verdict") == "WRONG_SYNC":
        notes.append(_long_sleep_note((ls.get("median") or {}).get("sync_ms")))
    hx, hp = _header(x), _header(xp)
    return {
        "schema": SCHEMA, "x": hx, "x_prime": hp,
        "instrument_unchanged": bool(hx["instrument_sha256"]) and hx["instrument_sha256"] == hp["instrument_sha256"],
        "workloads": workloads, "facts": facts, "supplementary": supplementary,
        "must_not_async": {"cases": ["short_sync"], "instrument_covers": 1, "reason": MUST_NOT_ASYNC_REASON,
                           "x_prime_chosen": ss.get("chosen_modality"),
                           "x_prime_verdict": ss.get("modality_verdict")},
        "notes": notes,
    }


def _diff(want, got, path: str, out: list) -> None:
    if isinstance(want, dict) and isinstance(got, dict):
        for k in sorted(set(want) | set(got)):
            if k not in got:
                out.append(f"{path}.{k}: missing")
            elif k not in want:
                out.append(f"{path}.{k}: not derivable from the records")
            else:
                _diff(want[k], got[k], f"{path}.{k}", out)
    elif isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            out.append(f"{path}: length {len(got)} != derived {len(want)}")
        for i, (a, b) in enumerate(zip(want, got)):
            _diff(a, b, f"{path}[{i}]", out)
    elif want != got or type(want) is not type(got):
        out.append(f"{path}: {got!r} != derived {want!r}"[:300])


def check_comparison(x: dict, xp: dict, cmp: dict, *, record: bool = True) -> list[str]:
    """Every problem with cmp as a comparison of x and xp. Empty list: consistent and honest.

    record=True (the default) also holds xp to the X-prime record rules: label X-prime and must-not-async scored
    CORRECT. record=False checks consistency only (the tracer compares X against itself)."""
    problems: list[str] = []
    if not isinstance(cmp, dict):
        return ["comparison is not a JSON object"]
    sup = cmp.get("supplementary")
    want = compare(x, xp, sup if isinstance(sup, dict) else {})
    # generated_at (when the comparison was written) and repin (a stated re-pin) are the only underived keys
    _diff(want, {k: v for k, v in cmp.items() if k not in ("generated_at", "repin")}, "$", problems)
    if "generated_at" in cmp and not isinstance(cmp["generated_at"], str):
        problems.append("generated_at is not a string")
    if record and xp.get("label") != XPRIME_LABEL:
        problems.append(f"x_prime label {xp.get('label')!r} is not {XPRIME_LABEL!r}")
    if xp.get("trials_requested") != TRIALS_EXPECTED:
        problems.append(f"x_prime trials_requested {xp.get('trials_requested')!r} != {TRIALS_EXPECTED}")
    for wid, w in _by_id(xp).items():
        n = w.get("n")
        if not isinstance(n, int) or n < uaef_baseline.TRIALS_FLOOR:
            problems.append(f"x_prime workload {wid} n={n!r} below the floor {uaef_baseline.TRIALS_FLOOR}")
    for row, ok, reason in uaef_baseline.check_report(xp):
        if not ok:
            problems.append(f"x_prime --check row {row} fails: {reason}")
    if record:
        ss = _by_id(xp).get("short_sync") or {}
        if ss.get("chosen_modality") != "sync" or ss.get("modality_verdict") != "CORRECT":
            problems.append(f"must-not-async violated: short_sync chosen {ss.get('chosen_modality')!r} "
                            f"verdict {ss.get('modality_verdict')!r}")
    if not want["instrument_unchanged"]:
        rp = cmp.get("repin")
        if not (isinstance(rp, dict) and isinstance(rp.get("commit"), str) and rp.get("commit")
                and isinstance(rp.get("sha256"), str) and rp.get("sha256") == want["x_prime"]["instrument_sha256"]):
            problems.append("instrument sha256 differs between X and X-prime without a stated repin {commit, sha256}")
    sup = sup if isinstance(sup, dict) else {}
    rcf = sup.get("repeat_call_fabric")
    if not isinstance(rcf, dict) or rcf.get("verdict") not in REPEAT_VERDICTS:
        problems.append(f"supplementary repeat_call_fabric verdict outside {REPEAT_VERDICTS}")
    cwr = sup.get("child_wait_recoverable")
    if not isinstance(cwr, dict) or cwr.get("verdict") not in uaef_replay.VERDICTS:
        problems.append(f"supplementary child_wait_recoverable verdict outside {uaef_replay.VERDICTS}")
    for f in cmp.get("facts") or []:
        if not isinstance(f, dict) or not isinstance(f.get("measured_target"), str) \
                or not isinstance(f.get("by_construction"), bool):
            problems.append(f"fact {f.get('id') if isinstance(f, dict) else f!r} lacks measured_target or "
                            "by_construction")
    if NOTE_REPIN not in (cmp.get("notes") or []):
        problems.append("the D3 re-pin note is missing from notes")
    return problems


# ------------------------------------------------------------------------------------------------ measure
def measure_supplementary(trials: int = TRIALS_EXPECTED) -> dict:
    """The fabric rows the instrument CLI cannot see. Writes only to a mkdtemp job store."""
    db = Path(tempfile.mkdtemp(prefix="uaef_compare_db_")) / "jobs.sqlite3"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "CPP_DURABLE_JOB_DB": str(db)}
    for k in ("CPP_DURABLE_JOB", "CPP_DURABLE_JOB_ROUTER_CONFIG"):
        env.pop(k, None)
    run_env = {**env, "CPP_RESOURCE_ADMISSION": "off"}  # this host's free RAM sits under the admission floor

    def fabric_dispatch(key: str, argv: list) -> None:
        e = subprocess.run([sys.executable, str(JOB), "--db", str(db), "enqueue", "--mission", "uaefb-xprime",
                            "--kind", "repeat_call", "--key", key, "--input-version", "1", "--json", "--", *argv],
                           capture_output=True, text=True, timeout=120, env=env, cwd=str(ROOT))
        if e.returncode != 0:
            raise RuntimeError(f"job.py enqueue exit {e.returncode}")
        out = json.loads(e.stdout)
        if out.get("created") is True:
            r = subprocess.run([sys.executable, str(JOB), "--db", str(db), "run", out["job_id"], "--json"],
                               capture_output=True, text=True, timeout=120, env=run_env, cwd=str(ROOT))
            if r.returncode != 0:
                raise RuntimeError(f"job.py run exit {r.returncode}")

    measured_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        rcf = uaef_baseline.measure_repeat_call(trials, dispatch=fabric_dispatch)
    except Exception as exc:  # noqa: BLE001 -- a failed measurement is recorded UNMEASURED, never classified
        rcf = {"id": "repeat_call", "n": 0, "trials": [], "verdict": "UNMEASURED", "dispatcher": "fabric_dispatch",
               "error": exc.__class__.__name__}
    rcf["store"] = SUP_STORE_NOTE
    rcf["measured_at"] = measured_at
    row = uaef_replay.case_lost_children_at_expired()
    return {"repeat_call_fabric": rcf,
            "child_wait_recoverable": {"verdict": row["verdict"], "replay_case": row["id"], "source": SUP_CWR_SOURCE}}


# The fixed strings measure_supplementary writes. They must pass the value scrub on their own: the first 08-03
# supplementary run was refused because "job.py --db" reads as command text (a `py` token then a flag), and
# V-DJ-ADV-BENCH-PIPELINE now scrubs these constants so a measurement is never lost to its own label.
SUP_STORE_NOTE = "a mkdtemp job store, named to job.py with the db flag; never the live store"
SUP_CWR_SOURCE = "uaef_replay case_lost_children_at_expired (the real decide_turn_end over a temp store)"


# ------------------------------------------------------------------------------------------------ render / write
def _cell(v) -> str:
    return "n/a" if v is None else str(v).replace("|", "/")


def render_md(cmp: dict) -> str:
    x, xp = cmp["x"], cmp["x_prime"]
    lines = [f"# UAEF W7 benchmark: X-prime versus X ({cmp['schema']})", "",
             f"X: label {_cell(x['label'])}, git head `{_cell(x['git_head'])[:12]}`, generated {_cell(x['generated_at'])}. "
             f"X-prime: label {_cell(xp['label'])}, git head `{_cell(xp['git_head'])[:12]}`, generated "
             f"{_cell(xp['generated_at'])}. Instrument sha256 `{_cell(xp['instrument_sha256'])[:16]}`, unchanged: "
             f"{cmp['instrument_unchanged']}. Rendered from the JSON comparison by tools/uaef_compare.py; never edited "
             "by hand.", "",
             "## Workloads", "",
             "| workload | n X / X-prime | median sync_ms X / X-prime (delta) | caller-blocked ms X / X-prime (delta) "
             "| chosen X / X-prime | verdict X / X-prime | host noise sync_ms spread X / X-prime |",
             "|---|---|---|---|---|---|---|"]
    for w in cmp["workloads"]:
        if w["id"] == "repeat_call":
            continue
        m, b = w["median"]["sync_ms"], w["median"]["bg_caller_blocked_ms"]
        lines.append(f"| `{w['id']}` | {_cell(w['n']['x'])} / {_cell(w['n']['x_prime'])} | {_cell(m['x'])} / "
                     f"{_cell(m['x_prime'])} ({_cell(m['delta'])}) | {_cell(b['x'])} / {_cell(b['x_prime'])} "
                     f"({_cell(b['delta'])}) | {_cell(w['chosen_modality']['x'])} / "
                     f"{_cell(w['chosen_modality']['x_prime'])} | {_cell(w['modality_verdict']['x'])} / "
                     f"**{_cell(w['modality_verdict']['x_prime'])}** | {_cell(w['host_noise_sync_ms_spread']['x'])} / "
                     f"{_cell(w['host_noise_sync_ms_spread']['x_prime'])} |")
    rc = next(w for w in cmp["workloads"] if w["id"] == "repeat_call")
    rcf = cmp["supplementary"].get("repeat_call_fabric") or {}
    lines += ["", "| workload | n X / X-prime | verdict X / X-prime | dispatcher | note |", "|---|---|---|---|---|",
              f"| `repeat_call` | {_cell(rc['n']['x'])} / {_cell(rc['n']['x_prime'])} | {_cell(rc['verdict']['x'])} / "
              f"{_cell(rc['verdict']['x_prime'])} | {_cell(rc['dispatcher']['x_prime'])} | {_cell(rc['note'])} |",
              f"| `repeat_call` through the fabric (supplementary) | {_cell(rcf.get('n'))} | **{_cell(rcf.get('verdict'))}** "
              f"| {_cell(rcf.get('dispatcher'))} | {_cell(rcf.get('store'))} |",
              "", "## Facts", "",
              "| fact | X | X-prime | flipped | D3 expected flip | measured target | by construction |",
              "|---|---|---|---|---|---|---|"]
    for f in cmp["facts"]:
        lines.append(f"| `{f['id']}` | {_cell(f['x'])} | {_cell(f['x_prime'])} | **{'flipped' if f['flipped'] else 'unflipped'}** "
                     f"| {_cell(f['expected_flip'])} | {_cell(f['measured_target'])} | {f['by_construction']} |")
    cwr = cmp["supplementary"].get("child_wait_recoverable") or {}
    mna = cmp["must_not_async"]
    lines += ["", "## Supplementary", "",
              f"- repeat_call_fabric: verdict **{_cell(rcf.get('verdict'))}**, n {_cell(rcf.get('n'))}, dispatcher "
              f"{_cell(rcf.get('dispatcher'))}, measured {_cell(rcf.get('measured_at'))}.",
              f"- child_wait_recoverable (EXPIRED -> recoverable): verdict **{_cell(cwr.get('verdict'))}** from replay "
              f"case `{_cell(cwr.get('replay_case'))}`.",
              "", "## Must-not-async", "",
              f"- cases {', '.join(mna['cases'])}; instrument covers {mna['instrument_covers']}; X-prime short_sync "
              f"chosen {_cell(mna['x_prime_chosen'])}, verdict **{_cell(mna['x_prime_verdict'])}**.",
              f"- {mna['reason']}", "", "## Notes", ""]
    lines += [f"- {n}" for n in cmp["notes"]]
    return "\n".join(lines) + "\n"


def scrub(cmp: dict) -> list[str]:
    """Keys outside ALLOWED_KEYS plus every uaef_replay value violation. Empty list: clean."""
    out: list[str] = []

    def keys(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if k not in ALLOWED_KEYS:
                    out.append(f"{path}.<key>")
                else:
                    keys(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                keys(v, f"{path}[{i}]")

    keys(cmp, "$")
    out += uaef_replay.value_violations(cmp)
    return out


def _md_violations(md: str) -> list[str]:
    # table rows run long by design: the length rule is relaxed for the Markdown, every other value check holds
    return [f"md line {i + 1}" for i, ln in enumerate(md.splitlines())
            if uaef_replay.value_violations(ln, max_len=4000)]


def _atomic_write(path: Path, data: bytes) -> None:
    uaef_replay._atomic_write(Path(path), data)


def write(cmp: dict, out_json, out_md=None) -> Path:
    """Refuses (ValueError) on any scrub violation in the JSON or the rendered Markdown; nothing is written then.
    Otherwise temp + fsync + replace, UTF-8 without BOM."""
    bad = scrub(cmp)
    md = render_md(cmp) if out_md is not None else None
    if md is not None:
        bad += _md_violations(md)
    if bad:
        raise ValueError("benchmark comparison refused: scrub violations at " + ", ".join(bad[:20]))
    out = Path(out_json)
    _atomic_write(out, (json.dumps(cmp, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    if md is not None:
        _atomic_write(Path(out_md), md.encode("utf-8"))
    return out


def _load(path) -> dict:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"{Path(path).name}: top level is not an object")
    return obj


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="uaef_compare.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--x", required=True)
    ap.add_argument("--x-prime", dest="x_prime", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md", default=None)
    ap.add_argument("--supplementary-trials", dest="sup_trials", type=int, default=TRIALS_EXPECTED)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--supplementary-out", dest="sup_out", default=None)
    g.add_argument("--supplementary-from", dest="sup_from", default=None)
    a = ap.parse_args(argv)
    try:
        x, xp = _load(a.x), _load(a.x_prime)
        sup = _load(a.sup_from) if a.sup_from else None
    except (OSError, ValueError) as exc:
        print(f"REFUSED input: {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 2
    if sup is None:
        if a.sup_trials < uaef_baseline.TRIALS_FLOOR:
            print(f"REFUSED: supplementary trials must be >= {uaef_baseline.TRIALS_FLOOR}", file=sys.stderr)
            return 2
        sup = measure_supplementary(a.sup_trials)
        if a.sup_out:
            bad = uaef_replay.value_violations(sup)
            if bad:
                print(f"REFUSED supplementary: scrub violations at {', '.join(bad[:20])}", file=sys.stderr)
                return 2
            _atomic_write(Path(a.sup_out),
                          (json.dumps(sup, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
            print(f"supplementary measurement persisted: {Path(a.sup_out).name}", file=sys.stderr)
    cmp = compare(x, xp, sup)
    cmp["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        write(cmp, a.out, a.md)
    except ValueError as exc:
        print(f"REFUSED {exc}", file=sys.stderr)
        return 2
    for p in check_comparison(x, xp, cmp):
        print(f"PROBLEM {p}", file=sys.stderr)
    rows = {w["id"]: (w.get("modality_verdict") or w.get("verdict")) for w in cmp["workloads"]}
    print(f"comparison written: workloads {rows}; facts flipped "
          f"{[f['id'] for f in cmp['facts'] if f['flipped']]}; repeat_call_fabric "
          f"{sup.get('repeat_call_fabric', {}).get('verdict')}; child_wait_recoverable "
          f"{sup.get('child_wait_recoverable', {}).get('verdict')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
