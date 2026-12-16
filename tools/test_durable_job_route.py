"""V-DJ-ROUTE-* gates (UAEF W4, phase 5): async router, dependency DAG, admission, advisory hook.

Every gate drives the real router, the real fenced store in a temp database, or a real subprocess,
and each claim is checked from both poles. Mutation drills flip one module switch and PASS only
when their probe turns red.
Run from the repo root: python tools/test_durable_job_route.py
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="dj_route_"))
os.environ["CPP_DURABLE_JOB_DB"] = str(TMP / "jobs.db")
os.environ.pop("CPP_DURABLE_JOB", None)
os.environ.pop("CPP_DURABLE_JOB_ROUTER_CONFIG", None)
os.environ.pop("CPP_RESOURCE_ADMISSION", None)

from modules.durable_job import admission, router  # noqa: E402
from modules.durable_job import store as djs  # noqa: E402
from modules.durable_job.store import SUCCEEDED, DurableJobError, DurableJobStore, job_id_for  # noqa: E402
from tools import job as job_mod  # noqa: E402
from tools import resource_admission  # noqa: E402

PY = sys.executable
JOB = str(ROOT / "tools" / "job.py")
RESULTS: list[tuple[str, bool, str]] = []
_N = [0]


def gate(name):
    def deco(fn):
        try:
            detail = fn() or ""
            RESULTS.append((name, True, str(detail)))
        except Exception as exc:  # noqa: BLE001 -- a gate reports, it does not crash the run
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def fresh_db() -> str:
    _N[0] += 1
    return str(TMP / f"route_{_N[0]}.db")


def job_cli(*args, env=None) -> subprocess.CompletedProcess:
    return subprocess.run([PY, JOB, *args], capture_output=True, text=True, timeout=120,
                          env={**os.environ, **(env or {})}, cwd=str(ROOT))


# ------------------------------------------------------------------------------- tracer
@gate("V-DJ-ROUTE-TRACER")
def _():
    db = fresh_db()
    p = job_cli("--db", db, "route", "--json", "--", "python", "-m", "pytest", "-q")
    assert p.returncode == 0, f"route exit {p.returncode}: {p.stderr[-300:]}"
    out = json.loads(p.stdout)
    assert out["contract"] == "cpp-job-cli/1", out.get("contract")
    assert out["modality"] == router.BACKGROUND, out
    assert out["rule"] == "background-duration", out["rule"]
    assert out["inputs"]["expected_source"] == "static", out["inputs"]
    assert out["inputs"]["class"] == "test-suite", out["inputs"]
    q = job_cli("--db", db, "route", "--json", "--", "echo", "hi")
    other = json.loads(q.stdout)
    assert q.returncode == 0 and other["modality"] == router.SYNC and other["rule"] == "sync-default", other
    assert "echo hi" not in q.stdout and other["inputs"]["command_sha256"], "raw command echoed back"
    return f"pytest -> {out['modality']}/{out['rule']} ({out['inputs']['expected_source']}); echo -> SYNC/sync-default"


# ------------------------------------------------------------------- history fixtures
class Clock:
    def __init__(self, t: float = 1_000_000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


def seeded_store(durations, argv=("python", "-m", "pytest", "-q")):
    """A fresh store holding one finished attempt per duration, seeded through the public verbs."""
    clock = Clock()
    st = DurableJobStore(fresh_db(), clock=clock)
    for i, secs in enumerate(durations):
        jid, _ = st.enqueue("m-route", "seed", f"k{i}", "v1", payload={"argv": [*argv, f"t{i}"]})
        fence = st.claim(jid, "seed-worker")
        clock.t += secs
        st.finish(jid, fence, SUCCEEDED, reason="seed")
        clock.t += 1
    return st


PYTEST = ["python", "-m", "pytest", "-q"]


def probe_n2_static():
    with seeded_store([5, 5]) as st:
        r = router.decide(PYTEST, store=st)
    assert r.inputs["expected_source"] == "static", r.inputs
    assert r.modality == router.BACKGROUND and r.rule == "background-duration", (r.modality, r.rule)
    return r


def probe_off():
    os.environ["CPP_DURABLE_JOB"] = "off"  # set after import: the switch is read at call time
    try:
        r = router.decide(["echo", "hi"], job_class="effectful-unsafe")
    finally:
        os.environ.pop("CPP_DURABLE_JOB", None)
    assert r.modality == router.SYNC and r.rule == "off", (r.modality, r.rule)
    return r


# ----------------------------------------------------------------------------- outcomes
@gate("V-DJ-ROUTE-SYNC")
def _():
    a = router.decide(["echo", "hi"])
    assert a.modality == router.SYNC and a.rule == "sync-default" and a.inputs["class"] == "unknown", a
    with seeded_store([5, 6, 7]) as st:
        b = router.decide(PYTEST, store=st)
    assert b.modality == router.SYNC and b.inputs["class"] == "test-suite", (b.modality, b.inputs)
    return f"unknown -> {a.modality}; test-suite measured {b.inputs['expected_s']} s -> {b.modality}"


@gate("V-DJ-ROUTE-BACKGROUND")
def _():
    r = router.decide(PYTEST)
    assert r.modality == router.BACKGROUND and r.rule == "background-duration", (r.modality, r.rule)
    assert r.inputs["expected_s"] == 120 and r.inputs["expected_source"] == "static", r.inputs
    neg = router.decide(["echo", "hi"])
    assert neg.modality != router.BACKGROUND, "unknown command routed BACKGROUND"
    return "test-suite static 120 s -> BACKGROUND; unknown stays SYNC"


@gate("V-DJ-ROUTE-DURABLE-REQUIRED")
def _():
    seen = []
    for kw in ({"job_class": "effectful-unsafe"}, {"job_class": "effectful-idempotent"},
               {"has_dependents": True}, {"outlive_session": True}):
        r = router.decide(["echo", "hi"], **kw)
        assert r.modality == router.DURABLE and r.rule == "durable-required", (kw, r.modality, r.rule)
        seen.append(next(iter(kw)))
    neg = router.decide(["echo", "hi"], job_class="checkpointable")
    assert neg.modality == router.SYNC, "a non-effectful job without dependents was forced DURABLE"
    return f"DURABLE for {seen}; checkpointable alone stays SYNC"


@gate("V-DJ-ROUTE-DURABLE-DURATION")
def _():
    with seeded_store([700, 700, 700]) as st:
        r = router.decide(PYTEST, store=st)
    assert r.modality == router.DURABLE and r.rule == "durable-duration", (r.modality, r.rule)
    assert r.inputs["expected_source"] == "measured n=3", r.inputs
    return f"measured {r.inputs['expected_s']} s -> DURABLE"


@gate("V-DJ-ROUTE-OFF")
def _():
    r = probe_off()
    on = router.decide(["echo", "hi"], job_class="effectful-unsafe")
    assert on.modality == router.DURABLE, "with the switch unset the same job must be DURABLE"
    via_env = router.decide(["echo", "hi"], job_class="effectful-unsafe", env={"CPP_DURABLE_JOB": "0"})
    assert via_env.rule == "off", via_env.rule
    return f"off -> {r.modality}/{r.rule}; unset -> {on.modality}"


@gate("V-DJ-ROUTE-MEASURED-VS-STATIC")
def _():
    a = probe_n2_static()
    with seeded_store([5, 6, 7]) as st:
        b = router.decide(PYTEST, store=st)
    assert b.inputs["expected_source"] == "measured n=3" and b.inputs["expected_s"] == 6, b.inputs
    assert b.modality == router.SYNC, b.modality
    return f"n=2 -> {a.inputs['expected_source']} {a.modality}; n=3 -> {b.inputs['expected_source']} 6 s {b.modality}"


@gate("V-DJ-ROUTE-UNKNOWN-CLASS")
def _():
    with seeded_store([700, 700, 700]) as st:
        r = router.decide(["some-tool", "--flag"], store=st)
    assert r.inputs["class"] == "unknown" and r.modality == router.SYNC, (r.inputs, r.modality)
    assert r.inputs["expected_source"] == "static" and r.inputs["expected_s"] == 0, r.inputs
    return "unknown command with long history elsewhere -> SYNC static 0 s"


@gate("V-DJ-ROUTE-CONFIG-FALLBACK")
def _():
    missing = router.decide(PYTEST, config_path=TMP / "nope.json")
    assert missing.inputs["config_source"] == "defaults" and any("missing" in x for x in missing.reasons), missing.reasons
    bad = TMP / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    mal = router.decide(PYTEST, config_path=bad)
    assert mal.inputs["config_source"] == "defaults" and any("invalid JSON" in x for x in mal.reasons), mal.reasons
    assert mal.modality == router.BACKGROUND, "fallback must still classify with the in-code table"
    one_bad = TMP / "one_bad.json"
    cfg = json.loads((ROOT / "vault" / "config" / "durable-job-router.json").read_text(encoding="utf-8"))
    cfg["classes"].insert(0, {"name": "broken", "pattern": "(", "default_s": 9999})
    one_bad.write_text(json.dumps(cfg), encoding="utf-8")
    part = router.decide(PYTEST, config_path=one_bad)
    assert part.inputs["config_source"] == "config" and any("'broken' dropped" in x for x in part.reasons), part.reasons
    assert part.inputs["class"] == "test-suite", part.inputs
    good = router.decide(PYTEST)
    assert good.inputs["config_source"] == "config" and not any("in-code defaults" in x for x in good.reasons), good.reasons
    return "missing / invalid JSON -> defaults with a reason; one bad class dropped, rest kept"


@gate("V-DJ-ROUTE-EXPLAINS")
def _():
    secret = "SECRETTOKEN123"
    with seeded_store([5, 6, 7]) as st:
        routes = [router.decide(["echo", secret]), router.decide(PYTEST + [secret]),
                  router.decide(PYTEST + [secret], store=st), router.decide(["echo", secret], has_dependents=True)]
    for r in routes:
        d = r.to_dict()
        assert d["rule"] in router.RULES and d["modality"] in router.MODALITIES, d
        assert d["reasons"], "a decision without reasons"
        assert "class" in d["inputs"] and "expected_source" in d["inputs"], d["inputs"]
        assert secret not in json.dumps(d), "raw command text leaked into the route"
    return f"{len(routes)} routes: named rule, reasons, inputs, no raw command"


# ---------------------------------------------------------------- dependency DAG (B1-B4)
def new_store() -> DurableJobStore:
    return DurableJobStore(fresh_db(), clock=Clock())


def enq(st, key, *, deps=(), version="v1", mission="m-dag"):
    return st.enqueue(mission, "dag", key, version, depends_on=list(deps))[0]


def succeed(st, jid, body=None):
    fence = st.claim(jid, "w")
    if body is not None:
        st.put_result(jid, fence, body)
    st.finish(jid, fence, SUCCEEDED, reason="ok")


def counts(st):
    c = st.con
    return (c.execute("SELECT COUNT(*) FROM job").fetchone()[0], c.execute("SELECT COUNT(*) FROM event").fetchone()[0])


def probe_cycle():
    with new_store() as st:
        refused = []
        self_id = job_id_for("m-dag", "dag", "self", "v1")
        before = counts(st)
        try:
            enq(st, "self", deps=[self_id])
        except DurableJobError as exc:
            refused.append(str(exc))
        assert counts(st) == before, "a refused self-dependency wrote rows"
        b_id, c_id = job_id_for("m-dag", "dag", "b", "v1"), job_id_for("m-dag", "dag", "c", "v1")
        a = enq(st, "a", deps=[b_id])
        before = counts(st)
        try:
            enq(st, "b", deps=[a])
        except DurableJobError as exc:
            refused.append(str(exc))
        assert counts(st) == before, "a refused 2-cycle wrote rows"
        x = enq(st, "x", deps=[job_id_for("m-dag", "dag", "y", "v1")])
        enq(st, "y", deps=[c_id])
        before = counts(st)
        try:
            enq(st, "c", deps=[x])
        except DurableJobError as exc:
            refused.append(str(exc))
        assert counts(st) == before, "a refused 3-cycle wrote rows"
    assert len(refused) == 3, f"only {len(refused)}/3 cycles refused"
    return refused


@gate("V-DJ-ROUTE-DAG-CYCLE")
def _():
    refused = probe_cycle()
    with new_store() as st:
        a = enq(st, "a")
        enq(st, "b", deps=[a])  # negative pole: an acyclic edge is accepted
    return f"3 cycles refused, nothing written ({refused[1][:60]}...); acyclic edge accepted"


@gate("V-DJ-ROUTE-DAG-WAITING")
def _():
    with new_store() as st:
        w = enq(st, "w", deps=[job_id_for("m-dag", "dag", "later", "v1")])
        assert st.get(w)["state"] == "WAITING_DEP", st.get(w)["state"]
        a = enq(st, "a")
        succeed(st, a)
        q = enq(st, "q", deps=[a])
        assert st.get(q)["state"] == "QUEUED", st.get(q)["state"]
    return "missing dep -> WAITING_DEP; all deps SUCCEEDED at enqueue -> QUEUED"


@gate("V-DJ-ROUTE-DAG-UNLOCK")
def _():
    with new_store() as st:
        a, b = enq(st, "a"), enq(st, "b")
        c = enq(st, "c", deps=[a, b])
        assert st.get(c)["state"] == "WAITING_DEP"
        succeed(st, a)
        assert st.get(c)["state"] == "WAITING_DEP", "unlocked with one dep still pending"
        succeed(st, b)
        assert st.get(c)["state"] == "QUEUED", st.get(c)["state"]
        last = st.events(c)[-1]
        assert last["to_state"] == "QUEUED" and b in last["reason"], last
    return "C waits on A and B; unlocked by B's success in the same transaction"


@gate("V-DJ-ROUTE-DAG-CANCEL-CASCADE")
def _():
    with new_store() as st:
        a = enq(st, "a")
        b = enq(st, "b", deps=[a])
        c = enq(st, "c", deps=[b])
        x = enq(st, "x")
        d = enq(st, "d", deps=[x])
        d_events = len(st.events(d))
        st.request_cancel(a, actor="test", reason="no longer needed")
        assert st.get(b)["state"] == "CANCELLED" and st.get(c)["state"] == "CANCELLED", (st.get(b)["state"], st.get(c)["state"])
        assert a in st.events(b)[-1]["reason"] and b in st.events(c)[-1]["reason"], "cascade reason does not name the dep"
        assert st.get(d)["state"] == "WAITING_DEP" and len(st.events(d)) == d_events, "unrelated dependent touched"
    return "A cancelled -> B, C CANCELLED naming their dep; unrelated D untouched"


@gate("V-DJ-ROUTE-DAG-FAILED-HOLDS")
def _():
    with new_store() as st:
        a = enq(st, "a")
        b = enq(st, "b", deps=[a])
        fence = st.claim(a, "w")
        st.finish(a, fence, "FAILED", reason="exit 1")
        assert st.get(b)["state"] == "WAITING_DEP", st.get(b)["state"]
        assert st.blocking_deps(b) == [{"job_id": a, "state": "FAILED"}], st.blocking_deps(b)
        m = enq(st, "m", deps=[job_id_for("m-dag", "dag", "ghost", "v1")])
        assert st.blocking_deps(m)[0]["state"] == "MISSING", st.blocking_deps(m)
    return "dep FAILED -> dependent holds WAITING_DEP; blocking_deps names it (and MISSING ids)"


@gate("V-DJ-ROUTE-RESULT-INVALIDATED")
def _():
    with new_store() as st:
        j1 = enq(st, "k1")
        succeed(st, j1)
        j2 = enq(st, "k2", deps=[j1])
        succeed(st, j2, body="answer")
        rid = st.results(j2)[0]["result_id"]
        assert st.result(rid)["status"] == "CURRENT", "negative pole: a live result must read CURRENT"
        st.transition(j2, "INVALIDATED", actor="test", reason="dependency invalidated")
        assert st.result(rid)["status"] == "INVALIDATED", st.result(rid)["status"]
    return "result of an INVALIDATED job reads INVALIDATED although its own key is current"


def closure_fixture(st):
    j1 = enq(st, "K")
    succeed(st, j1)
    j2 = enq(st, "K2", deps=[j1])
    st.claim(j2, "w")  # a RUNNING dependent in the closure
    j3 = enq(st, "K3", deps=[j2])
    j0 = enq(st, "L")
    s = enq(st, "S", deps=[j0])
    return j1, j2, j3, j0, s


def probe_closure():
    with new_store() as st:
        j1, j2, j3, j0, s = closure_fixture(st)
        new = enq(st, "K", version="v2")
        for j in (j1, j2, j3):
            assert st.get(j)["state"] == "INVALIDATED", (j, st.get(j)["state"])
        assert st.get(j2)["cancel_requested"], "a RUNNING dependent was invalidated without cancel_requested"
        for j in (j2, j3):
            assert j1 in st.events(j)[-1]["reason"] and "v2" in st.events(j)[-1]["reason"], st.events(j)[-1]
        assert st.get(new)["state"] == "QUEUED", st.get(new)["state"]
    return "J1, J2 (RUNNING), J3 INVALIDATED naming J1 and v2"


def probe_sibling():
    with new_store() as st:
        _j1, _j2, _j3, j0, s = closure_fixture(st)
        before = {j: (st.get(j)["state"], len(st.events(j))) for j in (j0, s)}
        enq(st, "K", version="v2")
        after = {j: (st.get(j)["state"], len(st.events(j))) for j in (j0, s)}
        assert before == after, f"sibling touched: {before} -> {after}"
    return "S and J0 states and event counts unchanged"


@gate("V-DJ-ROUTE-INVALIDATE-CLOSURE")
def _():
    return probe_closure()


@gate("V-DJ-ROUTE-INVALIDATE-SIBLING")
def _():
    return probe_sibling()


# ------------------------------------------------------------------- admission (C1, C2, C4)
FLOOR = resource_admission.floor_mb(None)


def reader_at(mb):
    return lambda: {"available_mb": mb, "source": "test"}


def unreadable():
    return {"available_mb": None, "source": "test-unreadable"}


CFG = {"per_job_mb": 1500, "admitted_ttl_s": 300}


def queue_n(st, n, prefix="q"):
    ids = []
    for i in range(n):
        st.clock.t += 1
        ids.append(enq(st, f"{prefix}{i}"))
    return ids


@gate("V-DJ-ROUTE-CAP-FORMULA")
def _():
    rows = [
        (dict(reader=reader_at(FLOOR + 7000), cpu_count=8), 4),
        (dict(reader=reader_at(FLOOR + 7000), cpu_count=3), 2),
        (dict(reader=unreadable, cpu_count=8), 0),
        (dict(reader=reader_at(FLOOR - 1000), cpu_count=8), 0),
        (dict(reader=reader_at(FLOOR + 7000), cpu_count=0), 0),
        (dict(reader=lambda: (_ for _ in ()).throw(OSError("boom")), cpu_count=8), 0),
    ]
    for kw, want in rows:
        got = admission.cap(config=CFG, **kw)
        assert got["cap"] == want, (kw.get("cpu_count"), got)
        assert got["reasons"], "a cap without a reason"
    none_pole = admission.cap(config=CFG, reader=unreadable, cpu_count=8)
    assert none_pole["ram_source"] == "test-unreadable" and any("unreadable" in r for r in none_pole["reasons"]), none_pole
    return f"floor {FLOOR}: 6 poles match C1 (incl. available_mb None, reader raising, cpu 0)"


def probe_admit_cap():
    with new_store() as st:
        ids = queue_n(st, 5)
        res = admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=3, config=CFG)
        assert res["admitted"] == ids[:2], (res["admitted"], ids[:2])
        assert [st.get(j)["state"] for j in ids] == ["ADMITTED"] * 2 + ["QUEUED"] * 3
    with new_store() as st:
        run_id = queue_n(st, 1, "r")[0]
        st.claim(run_id, "w")
        ids = queue_n(st, 4)
        res = admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=3, config=CFG)
        assert res["admitted"] == ids[:1], res["admitted"]
    return "cap 2: the two oldest admitted; one RUNNING + cap 2: one admitted"


@gate("V-DJ-ROUTE-ADMIT-CAP")
def _():
    return probe_admit_cap()


@gate("V-DJ-ROUTE-ADMIT-REFUSAL-RECORDED")
def _():
    seen = []
    for reader, verdict in ((reader_at(FLOOR - 500), "REFUSE_LOW_MEMORY"), (unreadable, "UNKNOWN_REFUSE")):
        with new_store() as st:
            jid = queue_n(st, 1)[0]
            res = admission.admit(st, reader=reader, cpu_count=8, config=CFG)
            assert st.get(jid)["state"] == "QUEUED" and not res["admitted"], res
            last = st.events(jid)[-1]
            assert verdict in last["reason"] and last["to_state"] == "QUEUED", last
            seen.append(verdict)
    with new_store() as st:  # negative pole: enough RAM admits, no refusal event
        jid = queue_n(st, 1)[0]
        admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=8, config=CFG)
        assert st.get(jid)["state"] == "ADMITTED" and "refused" not in st.events(jid)[-1]["reason"]
    return f"refusals recorded as events: {seen}; enough RAM admits"


@gate("V-DJ-ROUTE-ADMIT-OFF-RAM-ONLY")
def _():
    os.environ["CPP_RESOURCE_ADMISSION"] = "off"
    try:
        with new_store() as st:
            ids = queue_n(st, 3)
            res = admission.admit(st, reader=reader_at(10), cpu_count=2, config=CFG)
    finally:
        os.environ.pop("CPP_RESOURCE_ADMISSION", None)
    assert res["admitted"] == ids[:1] and res["cap"] == 1, res
    return "switch off + 10 MB free + cpu 2 -> exactly 1 admitted (CPU cap still holds)"


@gate("V-DJ-ROUTE-ADMIT-STALE-RESERVATION")
def _():
    with new_store() as st:
        jid = queue_n(st, 1)[0]
        admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=2, config=CFG)
        assert st.get(jid)["state"] == "ADMITTED"
        st.clock.t += 100
        early = admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=2, config=CFG)
        assert early["released"] == [], "released a reservation younger than admitted_ttl_s"
        st.clock.t += 250
        late = admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=2, config=CFG)
        assert late["released"] == [jid], late
        assert any(e["to_state"] == "QUEUED" and "released" in e["reason"] for e in st.events(jid)), st.events(jid)
    return "ADMITTED for 100 s kept; for 350 s (> 300) released to QUEUED with an event"


def _deferral_events(st, jid):
    return [e for e in st.events(jid) if e["reason"].startswith("admission deferred")]


def probe_global_deferral_noted():
    """W7 D0 (05-VERIFICATION W3): a GLOBAL admit (job_ids None) that defers on a full cap leaves one event, on the
    first deferred job only."""
    with new_store() as st:
        run_id = queue_n(st, 1, "r")[0]
        st.claim(run_id, "w-local")
        ids = queue_n(st, 2)
        res = admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=2, config=CFG)
        assert res["cap"] == 1 and res["deferred"] == ids and not res["admitted"], res
        first, second = _deferral_events(st, ids[0]), _deferral_events(st, ids[1])
        if not (len(first) == 1 and first[0]["reason"].startswith("admission deferred: cap 1 full")):
            raise AssertionError(f"global deferral left {len(first)} event(s) on the first deferred job")
        assert second == [], f"a second deferral event: {second}"
        assert [st.get(j)["state"] for j in ids] == ["QUEUED", "QUEUED"]
        return first[0]["reason"]


@gate("V-DJ-ROUTE-GLOBAL-DEFERRAL-NOTED")
def _():
    reason = probe_global_deferral_noted()
    with new_store() as st:   # cap-free pole: room for both, no deferral event
        run_id = queue_n(st, 1, "r")[0]
        st.claim(run_id, "w-local")
        ids = queue_n(st, 2)
        res = admission.admit(st, reader=reader_at(FLOOR + 100000), cpu_count=8, config=CFG)
        assert res["admitted"] == ids and res["deferred"] == [], res
        assert not any(_deferral_events(st, j) for j in ids), "a deferral event without a deferral"
    return f"cap 1 full: one event on the first deferred job only ({reason[:60]}...); cpu 8: both admitted, no event"


def job_main(*args) -> tuple[int, str]:
    buf_out, buf_err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
        rc = job_mod.main(list(args))
    return rc, buf_out.getvalue() + buf_err.getvalue()


@gate("V-DJ-ROUTE-CLI-RUN-ADMITS")
def _():
    db = fresh_db()
    rc, out = job_main("--db", db, "enqueue", "--mission", "m", "--kind", "k", "--key", "x", "--input-version", "1",
                       "--json", "--", PY, "-c", "pass")
    jid = json.loads(out.strip().splitlines()[-1])["job_id"]
    saved = resource_admission.read_available_mb
    resource_admission.read_available_mb = reader_at(FLOOR - 500)
    try:
        rc, out = job_main("--db", db, "run", jid)
    finally:
        resource_admission.read_available_mb = saved
    assert rc == 2 and "REFUSED admission REFUSE_LOW_MEMORY" in out and "CPP_RESOURCE_ADMISSION=off" in out, (rc, out)
    with DurableJobStore(db) as st:
        assert st.get(jid)["state"] == "QUEUED" and "refused" in st.events(jid)[-1]["reason"]
    resource_admission.read_available_mb = reader_at(FLOOR + 100000)
    try:
        rc2, out2 = job_main("--db", db, "run", jid)
    finally:
        resource_admission.read_available_mb = saved
    assert rc2 == 0, (rc2, out2)
    return "low RAM: run exits 2, job QUEUED with a refusal event + escape hint; enough RAM: run exits 0"


@gate("V-DJ-ROUTE-CLI-STATUS-BLOCKING")
def _():
    db = fresh_db()
    with DurableJobStore(db) as st:
        a = enq(st, "a")
        b = enq(st, "b", deps=[a])
    rc, out = job_main("--db", db, "status", b, "--json")
    doc = json.loads(out)
    assert rc == 0 and doc["blocking_deps"] == [{"job_id": a, "state": "QUEUED"}], doc.get("blocking_deps")
    rc, out = job_main("--db", db, "status", a, "--json")
    assert json.loads(out)["blocking_deps"] == [], "a job without deps reports a blocker"
    return "status --json names the blocking dep and its state"


# ---------------------------------------------------------------------- phase timings (C3)
@gate("V-DJ-ROUTE-TIMINGS")
def _():
    db = fresh_db()
    clock = Clock()
    with DurableJobStore(db, clock=clock) as st:
        a = enq(st, "a")
        b = enq(st, "b", deps=[a])          # WAITING_DEP from t0
        clock.t += 10
        succeed(st, a)                      # unlocks b -> QUEUED at t0+10
        clock.t += 5
        st.claim(b, "w", lease_s=15)        # RUNNING at t0+15
        clock.t += 20
        assert st.recover_expired() == [(b, "QUEUED")]  # lease expired at t0+35
        clock.t += 7
        fence = st.claim(b, "w")            # re-claimed after 7 s of recovery
        clock.t += 3
        st.finish(b, fence, SUCCEEDED, reason="ok")
        never = enq(st, "solo")
    rc, out = job_main("--db", db, "status", b, "--json")
    t = json.loads(out)["timings"]
    assert rc == 0 and t == {"dep_wait_s": 10.0, "queue_s": 5.0, "run_s": 23.0, "recovery_s": 7.0}, t
    rc, out = job_main("--db", db, "status", never, "--json")
    t2 = json.loads(out)["timings"]
    assert t2["dep_wait_s"] is None and t2["run_s"] is None and t2["recovery_s"] is None, t2
    return f"b: {t}; a never-entered phase is null, not 0"


# ------------------------------------------------------------ PreToolUse advisory hook (D1, D2)
HOOK = ROOT / "hooks" / "durable_job_route_advisory.js"
NODE = shutil.which("node") or "node"
MARKER_DIR = TMP / "sitecustom"
MARKER_DIR.mkdir(exist_ok=True)
MARKER = TMP / "python_started.txt"
(MARKER_DIR / "sitecustomize.py").write_text(
    "import os\nopen(os.environ['DJ_ROUTE_MARKER'], 'a').write('started\\n')\n", encoding="utf-8")
PYTEST_CMD = "python -m pytest -q"


def run_hook(payload, *, db=None, env_extra=None, script=HOOK, raw=None):
    env = {**os.environ, "CPP_DURABLE_JOB_DB": db or fresh_db(), "PYTHONPATH": str(MARKER_DIR),
           "DJ_ROUTE_MARKER": str(MARKER)}
    env.pop("CPP_DURABLE_JOB", None)
    env.update(env_extra or {})
    p = subprocess.run([NODE, str(script)], input=raw if raw is not None else json.dumps(payload),
                       capture_output=True, text=True, timeout=60, env=env, cwd=str(ROOT))
    out = json.loads(p.stdout or "{}")
    assert p.returncode == 0, f"hook exit {p.returncode}: {p.stderr[-300:]}"
    assert "permissionDecision" not in json.dumps(out), f"hook emitted a permission decision: {out}"
    return out


def context(out) -> str:
    return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""


def bash(cmd, bg=False):
    return {"tool_name": "Bash", "tool_input": {"command": cmd, "run_in_background": bg}}


def advice(db):
    with DurableJobStore(db) as st:
        return st.advice_rows()


@gate("V-DJ-ROUTE-HOOK-MATCH-ADVISES")
def _():
    db = fresh_db()
    ctx = context(run_hook(bash(PYTEST_CMD), db=db))
    assert "BACKGROUND" in ctx and "cannot force" in ctx, ctx
    assert PYTEST_CMD not in ctx, "additionalContext quotes the command"
    rows = advice(db)
    assert len(rows) == 1 and rows[0]["already_background"] == 0, rows
    assert rows[0]["cmd_sha256"] == hashlib.sha256(PYTEST_CMD.encode()).hexdigest(), rows[0]
    assert not any(PYTEST_CMD in str(v) for v in rows[0].values()), "advice row holds the raw command"
    return f"foreground pytest -> BACKGROUND advised, 1 advice row (sha256 only)"


@gate("V-DJ-ROUTE-HOOK-ALREADY-BACKGROUND")
def _():
    db = fresh_db()
    ctx = context(run_hook(bash(PYTEST_CMD, bg=True), db=db))
    assert "already backgrounded" in ctx and "cannot force" not in ctx, ctx
    rows = advice(db)
    assert len(rows) == 1 and rows[0]["already_background"] == 1, rows
    return "run_in_background call -> acknowledged, row already_background=1"


@gate("V-DJ-ROUTE-HOOK-NO-MATCH-NO-SPAWN")
def _():
    MARKER.unlink(missing_ok=True)
    db = fresh_db()
    out = run_hook(bash("git status"), db=db)
    assert not context(out) and not MARKER.exists(), "a non-matching command started Python"
    assert advice(db) == [], "advice recorded for a non-matching command"
    run_hook(bash(PYTEST_CMD), db=fresh_db())
    assert MARKER.exists(), "positive pole: a matching command must start Python (marker missing)"
    MARKER.unlink(missing_ok=True)
    db2 = fresh_db()  # W6 D0: a tool named inside another command is no match at the node pre-filter
    out2 = run_hook(bash("echo npm audit"), db=db2)
    assert not context(out2) and not MARKER.exists(), "`echo npm audit` started Python (unanchored class)"
    assert advice(db2) == [], "advice recorded for `echo npm audit`"
    run_hook(bash("cd x && python -m pytest -q"), db=fresh_db())
    assert MARKER.exists(), "positive pole: `cd x && python -m pytest -q` must start Python (marker missing)"
    MARKER.unlink(missing_ok=True)
    return ("git status and echo npm audit: no context, no row, no Python start; pytest and"
            " `cd x && pytest` poles wrote the marker")


@gate("V-DJ-ROUTE-HOOK-SYNC-SILENT")
def _():
    db = fresh_db()
    with DurableJobStore(db, clock=Clock()) as st:
        for i in range(3):
            jid, _ = st.enqueue("m", "seed", f"s{i}", "v1", payload={"argv": ["python", "-m", "pytest", f"t{i}"]})
            f = st.claim(jid, "w")
            st.clock.t += 2
            st.finish(jid, f, SUCCEEDED)
    out = run_hook(bash(PYTEST_CMD), db=db)
    rows = advice(db)
    assert not context(out), f"SYNC advice injected context: {context(out)}"
    assert len(rows) == 1 and rows[0]["modality"] == "SYNC", rows
    return "measured 2 s test-suite -> silent, one SYNC advice row"


@gate("V-DJ-ROUTE-HOOK-FAIL-OPEN")
def _():
    a = run_hook(bash(PYTEST_CMD), env_extra={"PP_PYTHON": str(TMP / "no-such-python.exe")})
    b = run_hook(None, raw="{not json")
    c = run_hook({"tool_name": "Read", "tool_input": {"file_path": "x"}})
    d = run_hook(bash(PYTEST_CMD), env_extra={"CPP_DURABLE_JOB": "off"})
    assert not any(context(x) for x in (a, b, c, d)), (a, b, c, d)
    return "missing PP_PYTHON, malformed stdin, tool Read, CPP_DURABLE_JOB=off: exit 0, silent, no decision"


CONFIG_PATH = ROOT / "vault" / "config" / "durable-job-router.json"
ANCHOR_NEGATIVES = ["echo npm audit", "grep pytest x", "grep -r pytest .", 'git commit -m "fix build"',
                    'git commit -m "make pytest pass"', "echo make"]
ANCHOR_POSITIVES = [
    ("python -m pytest -q", "test-suite"), ("cd /repo && python -m pytest -q", "test-suite"),
    ("git status; npm audit", "audit"), ("FOO=1 pytest -q", "test-suite"),
    ('& "C:\\Program Files\\Python312\\python.exe" -m pytest', "test-suite"),
    ('"python" tools/test_x.py', "test-suite"), ("npx jest", "test-suite"), ("./gradlew build", "build"),
    ("make || echo failed", "build"), ("cd x\npython tools/test_durable_job.py", "test-suite"),
    ("python modules/liveness/reachability.py", "audit"), ("pip install requests", "install"),
]


@gate("V-DJ-ROUTE-CONFIG-SYNC")
def _():
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    code = [(c["name"], c["pattern"], c["default_s"]) for c in router.DEFAULTS["classes"]]
    disk = [(c["name"], c["pattern"], c["default_s"]) for c in cfg["classes"]]
    assert code == disk, f"router.DEFAULTS and {CONFIG_PATH.name} differ: " + str(
        [(a[0], b[0]) for a, b in zip(code, disk) if a != b] or (len(code), len(disk)))
    assert all(p.startswith(router.SEGMENT_HEAD) for _n, p, _d in code), "a class pattern is not segment-anchored"
    return f"{len(code)} classes identical in code and config, all anchored at SEGMENT_HEAD"


@gate("V-DJ-ROUTE-ANCHOR")
def _():
    on_disk = router.load_config()[0]
    from_defaults = router.load_config(TMP / "no-such-router-config.json")[0]
    assert on_disk["source"] == "config" and from_defaults["source"] == "defaults", (on_disk["source"],
                                                                                    from_defaults["source"])
    rows = [(c, "unknown") for c in ANCHOR_NEGATIVES] + ANCHOR_POSITIVES
    wrong = [(c, cfgname, router.classify(c, cfg), want) for c, want in rows
             for cfgname, cfg in (("config", on_disk), ("defaults", from_defaults)) if router.classify(c, cfg) != want]
    assert not wrong, f"misclassified: {wrong}"
    spaced = router.decide(["C:\\Program Files\\Python312\\python.exe", "-m", "pytest"]).inputs["class"]
    assert spaced == "test-suite", f"spaced-path argv classified {spaced!r}"
    rc, out = job_main("--db", fresh_db(), "route", "--json", "--", "echo", "npm", "audit")
    r = json.loads(out)
    assert rc == 0 and r["inputs"]["class"] == "unknown" and r["modality"] == router.SYNC, (rc, r)
    return (f"{len(ANCHOR_NEGATIVES)} negatives unknown, {len(ANCHOR_POSITIVES)} positives kept (config + defaults);"
            " spaced argv test-suite; job.py route `echo npm audit` -> unknown/SYNC")


@gate("V-DJ-ROUTE-REGEX-PARITY")
def _():
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    pats = [c["pattern"] for c in cfg["classes"]]
    cmds = ["python -m pytest -q", r"C:\Py\python.exe -m pytest", '"python" tools/test_x.py', "npm run build",
            "PNPM install", "pip install requests", "npm audit", "git status", "echo pytest-like", "make", "makefile x",
            "cargo test --all", "yarn install", "docker build .", "ls -la", "python tools/run.py"]
    cmds += ANCHOR_NEGATIVES + [c for c, _ in ANCHOR_POSITIVES]
    py = [[bool(re.search(p, c, re.IGNORECASE)) for c in cmds] for p in pats]
    js_src = ("const d=JSON.parse(require('fs').readFileSync(0,'utf8'));"
              "process.stdout.write(JSON.stringify(d.p.map(p=>d.c.map(c=>new RegExp(p,'i').test(c)))));")
    p = subprocess.run([NODE, "-e", js_src], input=json.dumps({"p": pats, "c": cmds}), capture_output=True,
                       text=True, timeout=60)
    js = json.loads(p.stdout)
    diff = [(cfg["classes"][i]["name"], cmds[j]) for i in range(len(pats)) for j in range(len(cmds)) if py[i][j] != js[i][j]]
    assert not diff, f"python/js disagree on {diff}"
    neg = [cmds.index(c) for c in ANCHOR_NEGATIVES]
    leaks = [(cfg["classes"][i]["name"], cmds[j]) for i in range(len(pats)) for j in neg if py[i][j] or js[i][j]]
    assert not leaks, f"a D0 negative matches a class pattern: {leaks}"
    hits = sum(map(sum, py))
    assert 0 < hits < len(pats) * len(cmds), "parity over an all-true or all-false matrix proves nothing"
    return (f"{len(pats)} patterns x {len(cmds)} commands agree ({hits} matches);"
            f" {len(neg)} D0 negatives match nothing in Python or JS")


def probe_advice_recorded():
    with new_store() as st:
        out = router.advise({"command": PYTEST_CMD, "run_in_background": False}, store=st)
        assert out["advice_seq"] is not None and len(st.advice_rows()) == 1, "non-action not recorded"
    return out


# ----------------------------------------------------------- the real registered hook (D3)
@gate("V-DJ-ROUTE-HOOK-REGISTERED-REAL")
def _():
    live = Path.home() / ".claude" / "settings.json"
    hint = (" -- this gate reads THIS host's live ~/.claude/settings.json; on another host or clone a FAIL means"
            " 'not registered here', not a code regression")
    data = json.loads(live.read_text(encoding="utf-8-sig"))
    hits = [h["command"] for e in (data.get("hooks") or {}).get("PreToolUse") or []
            if e.get("matcher") == "Bash" for h in e.get("hooks") or []
            if "durable_job_route_advisory.js" in str(h.get("command", ""))]
    assert len(hits) == 1, f"{len(hits)} registrations of durable_job_route_advisory.js (need exactly 1){hint}"
    m = re.search(r'"([^"]*durable_job_route_advisory\.js)"', hits[0])
    assert m, f"cannot read the script path from {hits[0]!r}{hint}"
    script = Path(m.group(1))
    assert script.is_file(), f"registered script is missing: {script}{hint}"
    db = fresh_db()
    ctx = context(run_hook(bash(PYTEST_CMD), db=db, script=script))
    assert "BACKGROUND" in ctx, f"registered script gave no advice: {ctx!r}"
    assert len(advice(db)) == 1, "registered script wrote no advice row"
    return f"1 registration (matcher Bash) -> {script.name} exists; node -> python advised + 1 advice row"


# --------------------------------------------------------------------- reachability (D4)
@gate("V-DJ-ROUTE-REACH")
def _():
    from modules.liveness import reachability
    rows = {r["unit"]: r for r in reachability.scan(ROOT)}
    rt, adm = rows.get("durable_job/router"), rows.get("durable_job/admission")
    assert rt and rt["status"] == reachability.REACHABLE, f"router not reachable: {rt}"
    assert "durable_job_route_advisory.js" in str(rt.get("via")), f"router reached by {rt.get('via')!r}, not the hook"
    assert adm and adm["status"] == reachability.REACHABLE, f"admission not reachable: {adm}"
    ok, _rows, offenders = reachability.gate(ROOT)
    assert ok, f"liveness gate offenders: {[o['unit'] for o in offenders][:8]}"
    return f"router via {rt['via']}; admission via {adm['via']}; liveness gate passes"


# ------------------------------------------------------------------------------- drills
def drill(name: str, module, switch: str, value, probe, *, still_green=None) -> None:
    saved = getattr(module, switch)
    setattr(module, switch, value)
    try:
        probe()
        ok, ev = True, "probe stayed green"
    except Exception as exc:  # noqa: BLE001 -- any failure under the mutant counts as the gate going red
        ok, ev = False, f"{exc.__class__.__name__}: {exc}"
    extra = ""
    try:
        if still_green is not None:
            still_green()
            extra = "; control stayed green"
    except Exception as exc:  # noqa: BLE001 -- the control must stay green under the mutant
        ok, extra = True, f"; control went red too ({exc.__class__.__name__}: {exc})"
    finally:
        setattr(module, switch, saved)
    RESULTS.append((name, ok is False,
                    f"{switch}={value!r} -> {'PASSED (drill missed)' if ok else 'red'}: {ev[:120]}{extra}"))


drill("V-DJ-ROUTE-MUT-OFF-SWITCH", router, "_HONOR_OFF_SWITCH", False, probe_off)
drill("V-DJ-ROUTE-MUT-MIN-SAMPLES", router, "_MIN_SAMPLES", 1, probe_n2_static)
drill("V-DJ-ROUTE-MUT-CYCLE", djs, "_CHECK_CYCLES", False, probe_cycle)
drill("V-DJ-ROUTE-MUT-CLOSURE", djs, "_INVALIDATE_CLOSURE", False, probe_closure, still_green=probe_sibling)
drill("V-DJ-ROUTE-MUT-CAP", admission, "_ENFORCE_CAP", False, probe_admit_cap)
drill("V-DJ-ROUTE-MUT-ADVICE", router, "_RECORD_ADVICE", False, probe_advice_recorded)
drill("V-DJ-ROUTE-MUT-GLOBAL-DEFERRAL", admission, "_NOTE_GLOBAL_DEFERRAL", False, probe_global_deferral_noted)


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed}/{len(RESULTS)} V-DJ-ROUTE gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
