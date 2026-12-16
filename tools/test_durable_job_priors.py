"""V-DJ-PRIOR-* gates (UAEF W6, phase 7): learned priors feeding the durable-job router.

Every gate drives the real priors module, the real fenced store in a temp database, or a real
`tools/job.py` subprocess, over Claude Code shaped transcript fixtures written to a temp projects dir.
No gate reads this host's transcripts. Mutation drills flip one module switch and PASS only when their
in-process probe turns red.
Run from the repo root: python tools/test_durable_job_priors.py
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="dj_prior_"))
os.environ["CPP_DURABLE_JOB_DB"] = str(TMP / "jobs.db")
for _k in ("CPP_DURABLE_JOB", "CPP_DURABLE_JOB_PRIORS", "CPP_DURABLE_JOB_ROUTER_CONFIG", "CPP_RESOURCE_ADMISSION"):
    os.environ.pop(_k, None)

from modules.durable_job import priors, router  # noqa: E402
from modules.durable_job.store import SUCCEEDED, DurableJobError, DurableJobStore  # noqa: E402
from tools import job as job_mod  # noqa: E402
from tools import transcript_events  # noqa: E402

transcript_events.DEFAULT_PROJ_BASE = TMP / "no-real-transcripts"  # no gate may read this host's transcripts

PY = sys.executable
JOB = str(ROOT / "tools" / "job.py")
RESULTS: list[tuple[str, bool, str]] = []
_N = [0]
TOKEN = "W6SECRETTOKEN"
PYTEST = "python -m pytest -q"
NOW = datetime.now(timezone.utc)


def gate(name):
    def deco(fn):
        try:
            detail = fn() or ""
            RESULTS.append((name, True, str(detail)))
        except Exception as exc:  # noqa: BLE001 -- a gate reports, it does not crash the run
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def fresh(name="p") -> str:
    _N[0] += 1
    return str(TMP / f"{name}_{_N[0]}.db")


def fresh_base() -> Path:
    _N[0] += 1
    b = TMP / f"projects_{_N[0]}"
    b.mkdir()
    return b


def job_cli(*args, env=None) -> subprocess.CompletedProcess:
    return subprocess.run([PY, JOB, *args], capture_output=True, text=True, timeout=180,
                          env={**os.environ, **(env or {})}, cwd=str(ROOT))


def jrun(*args, env=None) -> dict:
    p = job_cli(*args, env=env)
    assert p.returncode == 0, f"job.py {args[2:4]} exit {p.returncode}: {p.stderr[-400:]}"
    return json.loads(p.stdout)


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def write_transcript(base: Path, project: str, name: str, calls, *, start_offset_s: float = 0.0) -> Path:
    """Claude Code shaped JSONL. Each call: dict(cmd, dur, tool='Bash', bg=False, auto_bg=False,
    interrupted=False, rejected=False, unpaired=False)."""
    d = base / project
    d.mkdir(parents=True, exist_ok=True)
    fp = d / f"{name}.jsonl"
    lines = []
    for i, c in enumerate(calls):
        tid = f"toolu_{name}_{i:04d}"
        t0 = NOW - timedelta(days=3) + timedelta(seconds=start_offset_s + i * 600)
        inp = {"command": c["cmd"], "description": "fixture"}
        if c.get("bg"):
            inp["run_in_background"] = True
        lines.append({"type": "assistant", "timestamp": _iso(t0),
                      "message": {"role": "assistant", "model": "fixture", "content": [
                          {"type": "tool_use", "id": tid, "name": c.get("tool", "Bash"), "input": inp}]}})
        if c.get("unpaired"):
            continue
        t1 = t0 + timedelta(seconds=c["dur"])
        content, is_err, tur = "ok", False, {"stdout": "ok", "stderr": "", "interrupted": False}
        if c.get("rejected"):
            content, is_err = transcript_events.REJECTED_PREFIX + ". STOP what you are doing.", True
        if c.get("interrupted"):
            tur["interrupted"] = True
        if c.get("auto_bg"):
            tur["backgroundTaskId"] = "bg123"
        lines.append({"type": "user", "timestamp": _iso(t1), "toolUseResult": tur,
                      "message": {"role": "user", "content": [
                          {"type": "tool_result", "tool_use_id": tid, "content": content, "is_error": is_err}]}})
    fp.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    return fp


def calls(cmd, durs):
    return [{"cmd": cmd, "dur": d} for d in durs]


def build(db, base, project=None) -> dict:
    args = ["--db", db, "priors", "build", "--projects-dir", str(base), "--json"]
    if project:
        args += ["--project", project]
    return jrun(*args)


def route(db, cmd=PYTEST, env=None) -> dict:
    return jrun("--db", db, "route", "--json", "--", *cmd.split(), env=env)


def row_of(out, cls="test-suite", kind="duration"):
    return next(r for r in out["rows"] if r["cls"] == cls and r["kind"] == kind)


CYCLE = [9, 10, 11, 12]


# ------------------------------------------------------------------------------- tracer (Task 1)
@gate("V-DJ-PRIOR-TRACER")
def _():
    base, db = fresh_base(), fresh()
    durs = [CYCLE[i % 4] for i in range(20)]
    write_transcript(base, "fx", "s1", calls(PYTEST, durs))
    out = build(db, base, "fx")
    r = row_of(out)
    want = statistics.median(durs[:14])
    assert out["version"] == 1 and r["verdict"] == priors.BETTER and r["n"] == 14 and r["value"] == want, (out, want)
    rt = route(db)
    assert rt["inputs"]["expected_source"] == "prior v1 n=14" and rt["inputs"]["expected_s"] == want, rt["inputs"]
    assert rt["modality"] == router.SYNC and rt["rule"] == "sync-default", rt
    bare = route(fresh())
    assert bare["inputs"]["expected_source"] == "static" and bare["inputs"]["expected_s"] == 120, bare["inputs"]
    assert bare["modality"] == router.BACKGROUND, bare
    return f"20 fixture calls -> v1 test-suite BETTER median {want} n=14; route cites `prior v1 n=14` -> SYNC; no prior -> static 120 BACKGROUND"


# --------------------------------------------------------------------- version lifecycle (Task 2)
@gate("V-DJ-PRIOR-PROVENANCE")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "pa", calls(PYTEST, [CYCLE[i % 4] for i in range(10)]))
    write_transcript(base, "fx", "pb", calls(PYTEST, [CYCLE[i % 4] for i in range(10)]), start_offset_s=7000)
    build(db, base, "fx")
    with DurableJobStore(db) as st:
        rows = st.prior_rows(1)
        ids = sorted({s["source_id"] for s in st.prior_samples()})
    want = hashlib.sha256("\n".join(ids).encode()).hexdigest()
    keys = {"source_kinds", "source_count", "sources_sha256", "estimator", "heldout"}
    for r in rows:
        assert keys <= set(r["provenance"]), (r["cls"], sorted(r["provenance"]))
        assert r["provenance"]["estimator"] == priors.ESTIMATOR
    ts = next(r for r in rows if r["cls"] == "test-suite")
    assert ts["provenance"]["sources_sha256"] == want and ts["provenance"]["source_count"] == 2, ts["provenance"]
    assert ids == ["pa.jsonl", "pb.jsonl"] and not any("/" in i or "\\" in i for i in ids), ids
    hk = {"n_train", "n_test", "train_window", "test_window", "prior_s", "static_s", "mae_log1p_prior",
          "mae_log1p_static", "agree_prior", "agree_static", "verdict"}
    assert hk <= set(ts["provenance"]["heldout"]), sorted(ts["provenance"]["heldout"])
    return f"{len(rows)} rows carry the D2 keys; sources_sha256 over {ids} matches; ids are basenames"


class Clock:
    def __init__(self, t: float):
        self.t = t

    def __call__(self) -> float:
        return self.t


@gate("V-DJ-PRIOR-STORE-SOURCE")
def _():
    db = fresh()
    clock = Clock(NOW.timestamp() - 86400)
    with DurableJobStore(db, clock=clock) as st:
        for i in range(3):
            jid, _ = st.enqueue("m", "k", f"s{i}", "v1", payload={"argv": ["python", "-m", "pytest", "-q"]})
            f = st.claim(jid, "w")
            clock.t += 5
            st.finish(jid, f, SUCCEEDED)
        jid, _ = st.enqueue("m", "k", "exp", "v1", payload={"argv": ["python", "-m", "pytest", "-q"]})
        st.claim(jid, "w", lease_s=1)
        clock.t += 100
        moved = st.recover_expired(actor="test")
        exp_fence = st.attempts(jid)[0]["fence"]
    assert moved, "lease did not expire"
    out = build(db, fresh_base())
    with DurableJobStore(db) as st:
        keys = {s["sample_key"] for s in st.prior_samples()}
        prov = next(r for r in st.prior_rows(out["version"]) if r["cls"] == "test-suite")["provenance"]
    assert out["exclusions"]["lease_expired"] == 1, out["exclusions"]
    assert prov["source_kinds"] == ["store"] and out["samples_by_source_kind"]["store"] == 3, (prov, out)
    assert priors.sample_key("duration", "store", jid, f"{jid}:{exp_fence}") not in keys, "expired attempt sampled"
    return "3 finished attempts -> store samples; 1 lease_expired excluded and counted, not sampled"


@gate("V-DJ-PRIOR-IMMUTABLE")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "im", calls(PYTEST, [10] * 10))
    build(db, base, "fx")
    con = sqlite3.connect(db)
    refused = []
    for sql in ("UPDATE prior SET value=1", "DELETE FROM prior", "UPDATE prior_sample SET value=1",
                "DELETE FROM prior_sample", "UPDATE prior_version_sample SET version=9",
                "DELETE FROM prior_version_sample", "UPDATE prior_version SET estimator='x'",
                "DELETE FROM prior_version", "UPDATE prior_activation SET version=9", "DELETE FROM prior_activation"):
        try:
            con.execute(sql)
        except sqlite3.DatabaseError as exc:
            assert "immutable" in str(exc), (sql, exc)
            refused.append(sql.split()[0])
            continue
        raise AssertionError(f"not refused: {sql}")
    con.close()
    return f"{len(refused)} UPDATE/DELETE statements refused as immutable"


@gate("V-DJ-PRIOR-ONE-ACTIVE")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "oa", calls(PYTEST, [10] * 10))
    build(db, base, "fx")
    build(db, base, "fx")
    con = sqlite3.connect(db)
    act = con.execute("SELECT version FROM prior_version WHERE active=1").fetchall()
    assert act == [(2,)], act
    try:
        con.execute("UPDATE prior_version SET active=1 WHERE version=1")
    except sqlite3.IntegrityError:
        con.close()
        return "two builds -> exactly v2 active; activating a second version raises IntegrityError"
    con.close()
    raise AssertionError("a second active version was accepted")


def _without_reasons(r):
    return {k: v for k, v in r.items() if k != "schema_version"}


@gate("V-DJ-PRIOR-ROLLBACK")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "ra", calls(PYTEST, [CYCLE[i % 4] for i in range(20)]))
    build(db, base, "fx")
    ra = route(db)
    write_transcript(base, "fx2", "rb", calls(PYTEST, [45] * 40), start_offset_s=20 * 600 + 3600)
    build(db, base, "fx2")
    rb = route(db)
    assert rb["inputs"]["expected_source"].startswith("prior v2") and rb != ra, (ra["inputs"], rb["inputs"])
    rbk = jrun("--db", db, "priors", "rollback", "--json")
    assert rbk["from"] == 2 and rbk["to"] == 1, rbk
    assert route(db) == ra, "routing after rollback differs from routing under v1"
    # three-build pole (plan-check W2): v1, v2, rollback(v1), v3, rollback -> v1, never the rejected v2
    build(db, base, "fx2")
    again = jrun("--db", db, "priors", "rollback", "--json")
    with DurableJobStore(db) as st:
        active = [v["version"] for v in st.prior_versions() if v["active"]]
    assert again == {**again, "from": 3, "to": 1} and active == [1], (again, active)
    assert route(db) == ra, "after v3 rollback, routing is not v1's"
    return "v1 SYNC, v2 BACKGROUND; rollback -> v1 with identical route; v3 then rollback -> v1 (rejected v2 not revived)"


@gate("V-DJ-PRIOR-ROLLBACK-REFUSED")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "rr", calls(PYTEST, [10] * 10))
    build(db, base, "fx")
    p = job_cli("--db", db, "priors", "rollback", "--json")
    assert p.returncode == 2 and "CPP_DURABLE_JOB_PRIORS=off" in p.stdout + p.stderr, (p.returncode, p.stderr[-300:])
    with DurableJobStore(db) as st:
        active = [v["version"] for v in st.prior_versions() if v["active"]]
    assert active == [1], active
    return "single version: rollback exits 2 naming CPP_DURABLE_JOB_PRIORS=off; v1 stays active"


@gate("V-DJ-PRIOR-OFF-SWITCH")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "os", calls(PYTEST, [CYCLE[i % 4] for i in range(20)]))
    build(db, base, "fx")
    off = route(db, env={"CPP_DURABLE_JOB_PRIORS": "off"})
    assert off["inputs"]["expected_source"] == "static", off["inputs"]
    with DurableJobStore(db) as st:
        r = router.decide(PYTEST.split(), store=st, env={"CPP_DURABLE_JOB_PRIORS": "off"})
        on = router.decide(PYTEST.split(), store=st, env={})
        dj_off = router.decide(PYTEST.split(), store=st, env={"CPP_DURABLE_JOB": "off"})
    assert r.inputs["expected_source"] == "static" and on.inputs["expected_source"].startswith("prior v1"), (r, on)
    assert dj_off.rule == "off" and dj_off.modality == router.SYNC, dj_off
    return "PRIORS=off -> static (subprocess + in-process); unset -> prior v1; CPP_DURABLE_JOB=off -> rule off"


@gate("V-DJ-PRIOR-EVAL-REPRODUCES")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "ev", calls(PYTEST, [CYCLE[i % 4] for i in range(20)]))
    build(db, base, "fx")
    ok = jrun("--db", db, "priors", "eval", "--json")
    assert ok["reproduced"] is True, ok
    with DurableJobStore(db) as st:
        far = priors.Sample(priors.sample_key("duration", "transcript", "far.jsonl", "x"), "duration", "transcript",
                            "far.jsonl", "test-suite", None, 5000.0, NOW.timestamp() + 86400)
        st.insert_prior_samples([far.row()])
        st.con.execute("INSERT INTO prior_version_sample (version, sample_key) VALUES (1, ?)", (far.key,))
    bad = jrun("--db", db, "priors", "eval", "--json")
    assert bad["reproduced"] is False, bad
    return "eval reproduces the stored verdicts; a test-only extra sample link -> reproduced false"


def _report_for(db) -> tuple[Path, dict]:
    path = TMP / f"report_{_N[0]}.json"
    jrun("--db", db, "priors", "eval", "--report", str(path), "--json")
    return path, json.loads(path.read_text(encoding="utf-8"))


@gate("V-DJ-PRIOR-REPORT-SCRUB")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "rs", calls(PYTEST, [CYCLE[i % 4] for i in range(20)]))
    build(db, base, "fx")
    path, rep = _report_for(db)
    assert rep["schema"] == priors.REPORT_SCHEMA and priors.scrub_violations(rep) == [], priors.scrub_violations(rep)
    planted = json.loads(json.dumps(rep))
    planted["duration"][0]["class"] = f"{PYTEST} {TOKEN}"
    planted["notes"][0] = str(Path.home() / "x")
    v = priors.scrub_violations(planted)
    assert "$.duration[0].class" in v and "$.notes[0]" in v and TOKEN not in json.dumps(v), v
    real = priors.build_report
    priors.build_report = lambda st, version=None, cfg=None: {**real(st, version, cfg), "summary": f"{TOKEN} leak"}
    target = TMP / "never_written.json"
    err = io.StringIO()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = job_mod.main(["--db", db, "priors", "eval", "--report", str(target)])
    finally:
        priors.build_report = real
    assert rc == 2 and not target.exists() and TOKEN not in err.getvalue(), (rc, target.exists())
    return "real report scrubs clean; planted command + home path -> violation paths (value not echoed); a dirty report -> exit 2, no file"


@gate("V-DJ-PRIOR-NO-COMMAND-TEXT")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "nt", calls(f"{PYTEST} {TOKEN}", [CYCLE[i % 4] for i in range(20)]))
    out = build(db, base, "fx")
    assert row_of(out)["verdict"] == priors.BETTER, out
    con = sqlite3.connect(db)
    for t in ("prior", "prior_sample", "prior_version", "prior_version_sample", "prior_activation"):
        dump = json.dumps(con.execute(f"SELECT * FROM {t}").fetchall())
        assert TOKEN not in dump, f"token found in table {t}"
    con.close()
    shown = job_cli("--db", db, "priors", "show", "--json").stdout
    ev = job_cli("--db", db, "priors", "eval", "--json").stdout
    _path, rep = _report_for(db)
    assert TOKEN not in shown + ev + json.dumps(rep), "token reached CLI output or the report"
    return "fixture token in every command: absent from 5 tables, show/eval JSON and the report"


@gate("V-DJ-PRIOR-REACH")
def _():
    from modules.liveness import reachability
    rows = {r["unit"]: r for r in reachability.scan(ROOT)}
    pr = rows.get("durable_job/priors")
    assert pr and pr["status"] == reachability.REACHABLE, f"priors not reachable: {pr}"
    ok, _rows, offenders = reachability.gate(ROOT)
    assert ok, f"liveness gate offenders: {[o['unit'] for o in offenders][:8]}"
    return f"durable_job/priors via {pr.get('via')}; liveness gate passes"


# ---------------------------------------------------------- data hygiene and safety (Task 3)
@gate("V-DJ-PRIOR-EXCLUSIONS")
def _():
    base = fresh_base()
    cs = calls(PYTEST, [CYCLE[i % 4] for i in range(20)])
    cs += [{"cmd": PYTEST, "dur": 1, "bg": True}, {"cmd": PYTEST, "dur": 1, "auto_bg": True},
           {"cmd": PYTEST, "dur": 300, "interrupted": True}, {"cmd": PYTEST, "dur": 1, "rejected": True},
           {"cmd": PYTEST, "dur": 1, "unpaired": True}, {"cmd": "echo hi", "dur": 1},
           {"cmd": PYTEST, "dur": 1, "tool": "Read"}]
    fp = write_transcript(base, "fxx", "ex", cs)
    samples, excl = priors.transcript_samples([fp], router.load_config()[0])
    assert len(samples) == 20, len(samples)
    want = {"background": 2, "interrupted": 2, "unpaired": 1, "unknown_class": 1, "negative_duration": 0}
    assert {k: excl[k] for k in want} == want, excl
    ids = {s.key for s in samples}
    bad = [priors.sample_key("duration", "transcript", fp.name, f"toolu_ex_{i:04d}") for i in range(20, 27)]
    assert not ids & set(bad), "an excluded call was sampled"
    return f"26 calls + 1 Read -> 20 samples; exclusions {want}; the Read call counts nowhere"


@gate("V-DJ-PRIOR-UNKNOWN-NEVER")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "un", calls("echo hi", [50] * 30))
    build(db, base, "fx")
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM prior WHERE cls='unknown'").fetchone()[0] == 0
    now = NOW.timestamp()
    con.execute("UPDATE prior_version SET active=0 WHERE active=1")
    con.execute("INSERT INTO prior_version (version, created_at, active, estimator, build_info) VALUES (99,?,1,'x','{}')",
                (now,))
    con.execute("INSERT INTO prior (version, cls, kind, value, n, statistic, verdict, provenance, created_at)"
                " VALUES (99,'unknown','duration',5000,30,'median','BETTER','{}',?)", (now,))
    con.commit()
    con.close()
    with DurableJobStore(db) as st:
        r = router.decide(["some-tool"], store=st)
    assert r.inputs["class"] == "unknown" and r.inputs["expected_source"] == "static", r.inputs
    assert r.inputs["expected_s"] == router.load_config()[0]["unknown_default_s"], r.inputs
    return "30 unknown calls -> no unknown prior row; a forged BETTER unknown prior is never read"


def probe_no_leakage():
    """In-process: the drill flips priors._TEMPORAL_SPLIT in THIS process."""
    ss = [priors.Sample(f"k{i:02d}", "duration", "transcript", "f", "test-suite", None, float(i), 1000.0 + i)
          for i in range(20)]
    train, test = priors.temporal_split(ss)
    assert max(x.at for x in train) < min(x.at for x in test), "train/test leakage: a test sample precedes train"
    tied = [priors.Sample(f"t{i:02d}", "duration", "transcript", "f", "test-suite", None, 1.0,
                          2000.0 + (13 if i in (13, 14, 15) else i)) for i in range(20)]
    tr, te = priors.temporal_split(tied)
    assert all(x.key in {s.key for s in tr} for x in tied if x.at == 2013.0), "a boundary tie went to test"
    assert max(x.at for x in tr) < min(x.at for x in te), "tie handling broke the ordering"


@gate("V-DJ-PRIOR-NO-LEAKAGE")
def _():
    probe_no_leakage()
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "nl", calls(PYTEST, [CYCLE[i % 4] for i in range(20)]))
    build(db, base, "fx")
    with DurableJobStore(db) as st:
        rows = [r for r in st.prior_rows(1) if r["verdict"] != priors.INSUFFICIENT]
    for r in rows:
        h = r["provenance"]["heldout"]
        assert h["train_window"][1] < h["test_window"][0], (r["cls"], h["train_window"], h["test_window"])
    return f"20 ascending -> no leakage; 3-way tie at the boundary -> all train; {len(rows)} stored rows ordered"


NB_BASE = fresh_base()
write_transcript(NB_BASE, "fx", "nb", calls(PYTEST, [200] * 14 + [120] * 6))
NB_DB = fresh()


def probe_not_better_ignored():
    """In-process (plan-check W1): router._REQUIRE_PROMOTED is flipped in THIS process."""
    with DurableJobStore(NB_DB) as st:
        r = router.decide(PYTEST.split(), store=st)
    assert r.inputs["expected_source"] == "static" and r.inputs["expected_s"] == 120, r.inputs


@gate("V-DJ-PRIOR-NOT-BETTER-IGNORED")
def _():
    out = build(NB_DB, NB_BASE, "fx")
    r = row_of(out)
    assert r["verdict"] == priors.NOT_BETTER and r["value"] == 200, r
    probe_not_better_ignored()
    rt = route(NB_DB)
    assert rt["inputs"]["expected_source"] == "static" and rt["inputs"]["expected_s"] == 120, rt["inputs"]
    return "14 x 200 s train, 6 x 120 s test -> NOT_BETTER value 200 stored; router reads static 120 (in-process + job.py)"


@gate("V-DJ-PRIOR-INSUFFICIENT")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "in", calls(PYTEST, [10] * 6))
    out = build(db, base, "fx")
    assert row_of(out)["verdict"] == priors.INSUFFICIENT, row_of(out)
    assert route(db)["inputs"]["expected_source"] == "static"
    empty = row_of(out, "install")
    assert empty["n"] == 0 and empty["value"] is None and empty["verdict"] == priors.INSUFFICIENT, empty
    return "6 calls -> INSUFFICIENT, ignored; a class with no samples -> n 0, value NULL (absent is never 0)"


@gate("V-DJ-PRIOR-PRECEDENCE")
def _():
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", "pr", calls(PYTEST, [CYCLE[i % 4] for i in range(20)]))
    build(db, base, "fx")
    clock = Clock(NOW.timestamp())
    with DurableJobStore(db, clock=clock) as st:
        for i, secs in enumerate((5, 6)):
            jid, _ = st.enqueue("m", "k", f"p{i}", "v1", payload={"argv": PYTEST.split()})
            f = st.claim(jid, "w")
            clock.t += secs
            st.finish(jid, f, SUCCEEDED)
        two = router.decide(PYTEST.split(), store=st).inputs["expected_source"]
        jid, _ = st.enqueue("m", "k", "p2", "v1", payload={"argv": PYTEST.split()})
        f = st.claim(jid, "w")
        clock.t += 7
        st.finish(jid, f, SUCCEEDED)
        three = router.decide(PYTEST.split(), store=st).inputs["expected_source"]
    none = router.decide(PYTEST.split(), store=None).inputs["expected_source"]
    assert two == "prior v1 n=14" and three == "measured n=3" and none == "static", (two, three, none)
    return "2 measured + prior -> prior v1 n=14; 3 measured -> measured n=3; store None -> static"


def _long_prior_db(secs: float) -> str:
    base, db = fresh_base(), fresh()
    write_transcript(base, "fx", f"lp{int(secs)}", calls(PYTEST, [secs] * 20))
    out = build(db, base, "fx")
    assert row_of(out)["verdict"] == priors.BETTER, out
    return db


@gate("V-DJ-PRIOR-SAFETY-OFF")
def _():
    db = _long_prior_db(5000)
    with DurableJobStore(db) as st:
        on = router.decide(PYTEST.split(), store=st, env={})
        off = router.decide(PYTEST.split(), store=st, env={"CPP_DURABLE_JOB": "off"})
    assert on.modality == router.DURABLE and on.inputs["expected_source"].startswith("prior"), on
    assert off.rule == "off" and off.modality == router.SYNC, off
    return "a BETTER 5000 s prior routes DURABLE, yet CPP_DURABLE_JOB=off still returns SYNC/off"


@gate("V-DJ-PRIOR-SAFETY-DURABLE-REQUIRED")
def _():
    db = _long_prior_db(1)
    with DurableJobStore(db) as st:
        r = router.decide(PYTEST.split(), store=st, job_class="effectful-unsafe")
        pure = router.decide(PYTEST.split(), store=st)
    assert r.modality == router.DURABLE and r.rule == "durable-required", r
    assert pure.modality == router.SYNC and pure.inputs["expected_source"].startswith("prior"), pure
    return "a BETTER 1 s prior: pure -> SYNC by prior, effectful-unsafe still DURABLE/durable-required"


@gate("V-DJ-PRIOR-SAFETY-THRESHOLDS")
def _():
    before = router.load_config()[0]
    nums = {k: before[k] for k in ("background_s", "durable_s", "per_job_mb", "admitted_ttl_s", "unknown_default_s")}
    db = _long_prior_db(5000)
    after = router.load_config()[0]
    with DurableJobStore(db) as st:
        with_p = router.decide(PYTEST.split(), store=st).inputs["thresholds"]
    without = router.decide(PYTEST.split(), store=None).inputs["thresholds"]
    assert with_p == without, (with_p, without)
    assert {k: after[k] for k in nums} == nums, "a build changed the router config numbers"
    return f"thresholds identical with and without the prior {with_p}; config numbers unchanged by a build"


# -------------------------------------------------------------- resource priors (07-03, D5)
from modules.durable_job import admission, procident  # noqa: E402
from modules.durable_job.adapters.local import LocalAdapter  # noqa: E402
from tools import resource_admission  # noqa: E402

ARGV64 = [PY, "-c", "b=bytearray(64*1024*1024);import time;time.sleep(1.5)"]
FLOOR = resource_admission.floor_mb(None)


def reader_plus(mb):
    return lambda: {"available_mb": FLOOR + mb, "source": "test"}


def attempt_peaks(db) -> list:
    con = sqlite3.connect(db)
    rows = [r[0] for r in con.execute("SELECT peak_rss_mb FROM attempt ORDER BY started_at")]
    con.close()
    return rows


def seed_peaks(peaks, db=None) -> str:
    """A store whose test-suite attempts carry the given peaks, then one in-process build (no transcripts)."""
    db = db or fresh()
    clock = Clock(NOW.timestamp() - 86400)
    with DurableJobStore(db, clock=clock) as st:
        for i, mb in enumerate(peaks):
            jid, _ = st.enqueue("m-rss", "k", f"r{i}", "v1", payload={"argv": ["python", "-m", "pytest", "-q", f"k{i}"]})
            f = st.claim(jid, "w")
            st.record_peak_rss(jid, f, mb)
            clock.t += 3
            st.finish(jid, f, SUCCEEDED)
        priors.build(st, files=[])
    return db


@contextlib.contextmanager
def env_set(**kv):
    saved = {k: os.environ.get(k) for k in kv}
    os.environ.update({k: v for k, v in kv.items()})
    try:
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


@gate("V-DJ-PRIOR-RESOURCE-TRACER")
def _():
    db = fresh()
    with DurableJobStore(db) as st:
        ids = [st.enqueue("m-rt", "k", f"t{i}", "v1", payload={"argv": ARGV64, "route_class": "test-suite"})[0]
               for i in range(5)]
    printed = []
    for jid in ids:
        out = jrun("--db", db, "run", jid, "--json", env={"CPP_RESOURCE_ADMISSION": "off"})
        assert out["state"] == SUCCEEDED and isinstance(out["peak_rss_mb"], float) and out["peak_rss_mb"] >= 50, out
        printed.append(out["peak_rss_mb"])
    assert attempt_peaks(db) == printed, (attempt_peaks(db), printed)
    out = jrun("--db", db, "priors", "build", "--projects-dir", str(fresh_base()), "--project", "none", "--json")
    r = row_of(out, "test-suite", "resource")
    assert r["verdict"] == priors.SUFFICIENT and r["n"] == 5 and r["value"] == max(printed), (r, printed)
    with DurableJobStore(db) as st:
        c = admission.cap(store=st, reader=reader_plus(20000), cpu_count=64,
                          config={"per_job_mb": 10, "admitted_ttl_s": 300})
        c2 = admission.cap(store=st, reader=reader_plus(20000), cpu_count=64,
                           config={"per_job_mb": 1500, "admitted_ttl_s": 300})
    assert c["per_job_mb"] == r["value"] and c["per_job_source"].startswith("prior v"), c
    assert c["ram_term"] == int(20000 // r["value"]), c
    assert c2["per_job_mb"] == 1500 and c2["per_job_source"] == "config", c2
    return (f"5 real 64 MB children -> peaks {printed} MB recorded; p90 {r['value']} SUFFICIENT; cap reads it via max()"
            f" (configured 10 -> {c['per_job_mb']}); configured 1500 stays config")


@gate("V-DJ-PRIOR-RSS-LOCAL-ADAPTER")
def _():
    db = fresh()
    ad = LocalAdapter(db)
    sub = ad.submit("m-la", "w1", {"argv": ARGV64}, job_class="pure", wait=True)
    assert sub.state == SUCCEEDED, sub
    first = attempt_peaks(db)
    assert len(first) == 1 and first[0] is not None and first[0] >= 50, first
    sub2 = ad.submit("m-la", "w2", {"argv": ARGV64}, job_class="pure", wait=False)
    import time as _t
    deadline = _t.time() + 30
    with DurableJobStore(db) as st:
        while st.get(sub2.job_id)["state"] not in ("SUCCEEDED", "FAILED") and _t.time() < deadline:
            _t.sleep(0.2)
        state = st.get(sub2.job_id)["state"]
    peaks = attempt_peaks(db)
    assert state == SUCCEEDED and len(peaks) == 2 and peaks[1] is not None and peaks[1] >= 50, (state, peaks)
    return f"LocalAdapter wait=True -> {first[0]} MB; wait=False landing thread -> {peaks[1]} MB"


class _FakeProc:
    def __init__(self, pid):
        self.pid = pid

    def create_time(self):
        return 123.0

    def memory_info(self):
        raise RuntimeError("read failed")

    def children(self, recursive=False):
        return []


class _FakePsutil:
    Process = _FakeProc


@gate("V-DJ-PRIOR-RSS-ABSENT")
def _():
    real = procident.psutil
    procident.psutil = None
    try:
        db = fresh()
        sub = LocalAdapter(db).submit("m-ab", "a1", {"argv": [PY, "-c", "print(1)"]}, job_class="pure", wait=True)
        with DurableJobStore(db) as st:
            jid, _ = st.enqueue("m-ab", "k", "a2", "v1", payload={"argv": [PY, "-c", "print(2)"]})
        buf = io.StringIO()
        with env_set(CPP_RESOURCE_ADMISSION="off"), contextlib.redirect_stdout(buf), \
                contextlib.redirect_stderr(io.StringIO()):
            rc = job_mod.main(["--db", db, "run", jid, "--json"])
    finally:
        procident.psutil = real
    printed = json.loads(buf.getvalue().strip().splitlines()[-1])
    assert sub.state == SUCCEEDED and rc == 0 and printed["peak_rss_mb"] is None, (sub, rc, printed)
    assert attempt_peaks(db) == [None, None], attempt_peaks(db)
    procident.psutil = _FakePsutil
    try:
        s = procident.PeakRss.begin(procident.ProcIdent(4242, 123.0, "x"), interval_s=0.05)
        import time as _t
        _t.sleep(0.2)
        got = s.stop()
    finally:
        procident.psutil = real
    assert got is None, got
    con = sqlite3.connect(db)
    zeros = con.execute("SELECT COUNT(*) FROM attempt WHERE peak_rss_mb = 0").fetchone()[0]
    con.close()
    assert zeros == 0
    with DurableJobStore(fresh()) as st:
        jid, _ = st.enqueue("m-ab", "k", "z", "v1", payload={"argv": ["x"]})
        f = st.claim(jid, "w")
        wrote = [st.record_peak_rss(jid, f, v) for v in (None, 0, -1.0, float("nan"), True)]
    assert wrote == [False] * 5, wrote
    return "psutil missing -> adapter and job.py run land with peak NULL (JSON null); failing reads -> stop() None; 0/neg/NaN/bool never written"


@gate("V-DJ-PRIOR-RSS-MIGRATION")
def _():
    db = fresh()
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE attempt (job_id TEXT NOT NULL, fence INTEGER NOT NULL, worker TEXT NOT NULL,"
                " pid INTEGER, proc_created REAL, cmdline_sha256 TEXT, started_at REAL NOT NULL, ended_at REAL,"
                " outcome TEXT, PRIMARY KEY (job_id, fence))")
    con.execute("INSERT INTO attempt (job_id, fence, worker, started_at) VALUES ('old', 1, 'w', 1.0)")
    con.commit()
    con.close()
    with DurableJobStore(db) as st:
        cols = {r["name"] for r in st.con.execute("PRAGMA table_info(attempt)")}
        old = st.con.execute("SELECT peak_rss_mb FROM attempt WHERE job_id='old'").fetchone()[0]
    with DurableJobStore(db):
        pass
    assert "peak_rss_mb" in cols and old is None, (cols, old)
    return "old attempt DDL -> column added on open, old row NULL; a second open is a no-op"


@gate("V-DJ-PRIOR-RESOURCE-INSUFFICIENT")
def _():
    db = fresh()
    with DurableJobStore(db) as st:
        out = priors.build(st, files=[])
    res = [r for r in out["rows"] if r["kind"] == "resource"]
    assert len(res) == len(router.load_config()[0]["classes"]), res
    assert all(r["verdict"] == priors.INSUFFICIENT and r["n"] == 0 and r["value"] is None for r in res), res
    db4 = seed_peaks([800.0] * 4)
    with DurableJobStore(db4) as st:
        r4 = next(r for r in st.prior_rows(1) if r["kind"] == "resource" and r["cls"] == "test-suite")
        c = admission.cap(store=st, reader=reader_plus(20000), cpu_count=8)
    assert r4["verdict"] == priors.INSUFFICIENT and r4["value"] is None and r4["n"] == 4, r4
    assert c["per_job_source"] == "config" and c["per_job_mb_learned"] is None, c
    return "empty store -> every class INSUFFICIENT n 0 NULL; 4 peaks -> INSUFFICIENT NULL; cap uses config"


TIGHT_LOW_DB = seed_peaks([500.0] * 5)


def probe_only_tightens():
    with DurableJobStore(TIGHT_LOW_DB) as st:
        c = admission.cap(store=st, reader=reader_plus(20000), cpu_count=64,
                          config={"per_job_mb": 1500, "admitted_ttl_s": 300})
    assert c["per_job_mb"] >= 1500, f"a learned 500 MB lowered per_job_mb to {c['per_job_mb']}"
    return c


@gate("V-DJ-PRIOR-RESOURCE-ONLY-TIGHTENS")
def _():
    low = probe_only_tightens()
    assert low["per_job_mb"] == 1500 and low["per_job_mb_learned"] == 500 and low["per_job_source"] == "config", low
    hi_db = seed_peaks([4000.0] * 5)
    cfg = {"per_job_mb": 1500, "admitted_ttl_s": 300}
    with DurableJobStore(hi_db) as st:
        hi = admission.cap(store=st, reader=reader_plus(20000), cpu_count=64, config=cfg)
    plain = admission.cap(reader=reader_plus(20000), cpu_count=64, config=cfg)
    assert hi["per_job_mb"] == 4000 and hi["per_job_source"].startswith("prior v"), hi
    assert hi["cap"] <= plain["cap"], (hi["cap"], plain["cap"])
    return f"learned 500 < configured 1500 -> 1500 (config); learned 4000 -> 4000, cap {hi['cap']} <= {plain['cap']}"


@gate("V-DJ-PRIOR-SAFETY-CPU-CAP")
def _():
    db = seed_peaks([4000.0] * 5)
    with DurableJobStore(db) as st, env_set(CPP_RESOURCE_ADMISSION="off"):
        a = admission.cap(store=st, cpu_count=8)
        b = admission.cap(cpu_count=8)
    assert a["cap"] == b["cap"] == 7, (a["cap"], b["cap"])
    with DurableJobStore(db) as st:
        c = admission.cap(store=st, reader=reader_plus(10_000_000), cpu_count=8)
    d = admission.cap(reader=reader_plus(10_000_000), cpu_count=8)
    assert c["cap"] <= 7 and d["cap"] <= 7, (c["cap"], d["cap"])
    return "RAM switch off: cap 7 = cpu-1 with and without a 4000 MB prior; huge RAM: cap <= cpu-1 both ways"


@gate("V-DJ-PRIOR-SAFETY-RAM-FLOOR")
def _():
    db = seed_peaks([4000.0] * 5)
    r = reader_plus(500)
    with DurableJobStore(db) as st:
        a = admission.cap(store=st, reader=r, cpu_count=8)
    b = admission.cap(reader=r, cpu_count=8)
    assert a["floor_mb"] == b["floor_mb"] == FLOOR, (a["floor_mb"], b["floor_mb"], FLOOR)
    ra, rb = resource_admission.refusal(None, reader=r), resource_admission.refusal(None, reader=r)
    assert ra == rb, (ra, rb)
    return f"floor_mb {FLOOR} identical with and without the prior; refusal verdict unchanged"


@gate("V-DJ-PRIOR-RESOURCE-OFF-SWITCH")
def _():
    db = seed_peaks([4000.0] * 5)
    with DurableJobStore(db) as st:
        c = admission.cap(store=st, reader=reader_plus(20000), cpu_count=8, env={"CPP_DURABLE_JOB_PRIORS": "off"},
                          config={"per_job_mb": 1500, "admitted_ttl_s": 300})
    assert c["per_job_mb_learned"] is None and c["per_job_mb"] == 1500 and c["per_job_source"] == "config", c
    assert any("CPP_DURABLE_JOB_PRIORS=off" in x for x in c["reasons"]), c["reasons"]
    return "CPP_DURABLE_JOB_PRIORS=off -> learned None, configured 1500, source config, reason names the switch"


@gate("V-DJ-PRIOR-REPORT-RESOURCE")
def _():
    db = seed_peaks([700.0, 900.0, 1100.0, 1300.0, 1500.0])
    with DurableJobStore(db) as st:
        rep = priors.build_report(st)
    names = {c["name"] for c in router.load_config()[0]["classes"]}
    assert {r["class"] for r in rep["resource"]} == names and len(rep["resource"]) == len(names), rep["resource"]
    ts = next(r for r in rep["resource"] if r["class"] == "test-suite")
    assert ts == {"class": "test-suite", "n": 5, "p90_mb": 1500.0, "verdict": "SUFFICIENT"}, ts
    assert priors.scrub_violations(rep) == [], priors.scrub_violations(rep)
    return f"{len(rep['resource'])} resource rows (class, n, p90_mb, verdict); test-suite p90 1500.0; scrub clean"


HELDOUT = ROOT / ".planning" / "phases" / "07-w6-compounding-execution-intelligence-priors-feeding-the-rou" / \
    "07-heldout.json"


@gate("V-DJ-PRIOR-HELDOUT-REPORT")
def _():
    """The committed W6 done-gate evidence: re-derive every verdict and the overall line from its own numbers."""
    raw = HELDOUT.read_text(encoding="utf-8")
    rep = json.loads(raw)
    assert rep["schema"] == priors.REPORT_SCHEMA, rep.get("schema")
    assert priors.scrub_violations(rep, router.load_config()[0]) == [], priors.scrub_violations(rep)
    low, home = raw.lower(), str(Path.home()).lower()
    assert home not in low and home.replace("\\", "/") not in low, "home path in the committed report"
    assert rep["reproduced"] is True, "report not reproduced from recorded samples"
    better = []
    for r in rep["duration"]:
        assert r["verdict"] in priors.VERDICTS, r
        if r["verdict"] == priors.INSUFFICIENT:
            assert r["n_test"] < priors.MIN_TEST or r["n_train"] == 0, r
            continue
        assert r["n_test"] >= priors.MIN_TEST and r["train_window"][1] < r["test_window"][0], r
        derived = (priors.BETTER if r["mae_log1p_prior"] < r["mae_log1p_static"] and r["agree_prior"] >= r["agree_static"]
                   else priors.NOT_BETTER)
        assert derived == r["verdict"], (r["class"], derived, r["verdict"])
        if derived == priors.BETTER:
            better.append(r["class"])
    assert rep["overall"] == (priors.BETTER if better else priors.NOT_BETTER), rep["overall"]
    assert rep["better_classes"] == sorted(better), (rep["better_classes"], better)
    assert rep["summary"] == priors.REPORT_TEXT["better" if better else "not_better"], rep["summary"]
    assert priors.REPORT_TEXT["latency"] in rep["notes"], rep["notes"]
    for r in rep["resource"]:
        assert r["verdict"] in priors.RESOURCE_VERDICTS, r
        assert (r["p90_mb"] is None) == (r["verdict"] == priors.INSUFFICIENT) and r["p90_mb"] != 0, r
    return (f"v{rep['version']} {rep['overall']} ({', '.join(better) or 'none'}); {len(rep['duration'])} duration rows"
            f" re-derived, windows ordered, reproduced, scrub clean; {len(rep['resource'])} resource rows")


# ------------------------------------------------------------------------------------- drills
def drill(name: str, module, switch: str, value, probe) -> None:
    saved = getattr(module, switch)
    setattr(module, switch, value)
    try:
        probe()
        ok, ev = True, "probe stayed green"
    except Exception as exc:  # noqa: BLE001 -- any failure under the mutant counts as the gate going red
        ok, ev = False, f"{exc.__class__.__name__}: {exc}"
    finally:
        setattr(module, switch, saved)
    RESULTS.append((name, ok is False,
                    f"{switch}={value!r} -> {'PASSED (drill missed)' if ok else 'red'}: {ev[:120]}"))


drill("V-DJ-PRIOR-MUT-SHUFFLE", priors, "_TEMPORAL_SPLIT", False, probe_no_leakage)
drill("V-DJ-PRIOR-MUT-PROMOTION", router, "_REQUIRE_PROMOTED", False, probe_not_better_ignored)
drill("V-DJ-PRIOR-MUT-LOOSEN", admission, "_ONLY_TIGHTEN", False, probe_only_tightens)


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<{width}}  {detail}")
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} V-DJ-PRIOR gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
