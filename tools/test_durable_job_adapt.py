"""V-DJ-ADAPT-* gates (UAEF W3, plan 04-01): adapter contract, local adapter, carrier adapter.

Every gate drives a real subprocess or the real fenced store in a temp database, and each claim is
checked from both poles (a gate that cannot fail proves nothing).
Run from the repo root: python tools/test_durable_job_adapt.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="dj_adapt_"))
os.environ["CPP_DURABLE_JOB_DB"] = str(TMP / "jobs.db")
os.environ.pop("CPP_DURABLE_JOB", None)

import psutil  # noqa: E402

from modules.durable_job import integration  # noqa: E402
from modules.durable_job.adapters import BLOCKED, PASS, UNVERIFIED, Adapter, Capability, count_pass  # noqa: E402
from modules.durable_job.adapters.carrier import CarrierAdapter  # noqa: E402
from modules.durable_job.adapters.local import LocalAdapter  # noqa: E402

PY = sys.executable
DB = os.environ["CPP_DURABLE_JOB_DB"]
RESULTS: list[tuple[str, bool, str]] = []


def gate(name):
    def deco(fn):
        try:
            detail = fn() or ""
            RESULTS.append((name, True, str(detail)))
        except Exception as exc:  # noqa: BLE001 -- a gate reports, it does not crash the run
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def store():
    return integration.open_store(DB)


def dead(pid: int) -> bool:
    try:
        return psutil.Process(pid).status() == psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return True


# ------------------------------------------------------------------------------------- base
@gate("V-DJ-ADAPT-BASE-ROWS")
def _():
    rows = [Capability("a", PASS), Capability("b", BLOCKED), Capability("c", UNVERIFIED)]
    assert count_pass(rows) == 1, "BLOCKED or UNVERIFIED counted as PASS"
    assert not Capability("b", BLOCKED).usable
    try:
        Capability("d", "MAYBE")
    except ValueError:
        return "only PASS counts; unknown row refused"
    raise AssertionError("unknown row state accepted")


@gate("V-DJ-ADAPT-BASE-ABSTRACT")
def _():
    try:
        Adapter()
    except TypeError:
        return "base contract cannot be instantiated without capabilities/submit"
    raise AssertionError("abstract Adapter instantiated")


# ------------------------------------------------------------------------------------ local
LA = LocalAdapter(DB)


@gate("V-DJ-ADAPT-LOCAL-OK")
def _():
    sub = LA.submit("m-adapt", "ok-1", {"argv": [PY, "-c", "print('hi')"]}, job_class="pure", timeout_s=30)
    assert sub.state == "SUCCEEDED", sub
    assert LA.result(sub.job_id).strip() == b"hi"
    st = store()
    try:
        att = st.attempts(sub.job_id)
    finally:
        st.close()
    assert att and att[-1]["pid"] not in (None, os.getpid()), f"child identity not recorded: {att}"
    return f"SUCCEEDED, child pid {att[-1]['pid']} recorded"


@gate("V-DJ-ADAPT-LOCAL-FAIL")
def _():
    sub = LA.submit("m-adapt", "fail-1", {"argv": [PY, "-c", "import sys; sys.exit(3)"]}, job_class="pure",
                    timeout_s=30)
    assert sub.state == "FAILED" and LA.result(sub.job_id) is None, sub
    return "exit 3 -> FAILED, no result"


@gate("V-DJ-ADAPT-LOCAL-TIMEOUT-EFFECTFUL-TREE")
def _():
    pidfile = TMP / "grandchild.pid"
    code = ("import subprocess,sys,time;"
            "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);"
            f"open(r'{pidfile}','w').write(str(p.pid));time.sleep(60)")
    t0 = time.time()
    sub = LA.submit("m-adapt", "to-eff", {"argv": [PY, "-c", code]}, job_class="effectful-unsafe", timeout_s=3)
    assert sub.state == "OUTCOME_UNKNOWN", sub
    assert sub.detail.get("timed_out") and time.time() - t0 < 40
    gpid = int(pidfile.read_text())
    deadline = time.time() + 10
    while not dead(gpid) and time.time() < deadline:
        time.sleep(0.2)
    assert dead(gpid), f"grandchild {gpid} survived the tree kill"
    return f"OUTCOME_UNKNOWN, grandchild {gpid} killed"


@gate("V-DJ-ADAPT-LOCAL-TIMEOUT-PURE")
def _():
    sub = LA.submit("m-adapt", "to-pure", {"argv": [PY, "-c", "import time; time.sleep(60)"]}, job_class="pure",
                    timeout_s=2)
    assert sub.state == "FAILED", sub
    return "pure timeout -> FAILED (safe to retry)"


@gate("V-DJ-ADAPT-LOCAL-CANCEL")
def _():
    sub = LA.submit("m-adapt", "cancel-1", {"argv": [PY, "-c", "import time; time.sleep(60)"]},
                    job_class="effectful-unsafe", timeout_s=120, wait=False)
    assert sub.state == "RUNNING"
    time.sleep(1)
    LA.cancel(sub.job_id)
    deadline = time.time() + 30
    while LA.poll(sub.job_id) == "RUNNING" and time.time() < deadline:
        time.sleep(0.2)
    state = LA.poll(sub.job_id)
    assert state == "OUTCOME_UNKNOWN", state
    assert dead(sub.detail["pid"]), "cancelled child still alive"
    return "cancel kills the child; effectful lands OUTCOME_UNKNOWN"


@gate("V-DJ-ADAPT-LOCAL-IDEMPOTENT")
def _():
    marker = TMP / "runs.txt"
    argv = [PY, "-c", f"open(r'{marker}','a').write('x')"]
    a = LA.submit("m-adapt", "idem-1", {"argv": argv}, job_class="effectful-idempotent", timeout_s=30)
    b = LA.submit("m-adapt", "idem-1", {"argv": argv}, job_class="effectful-idempotent", timeout_s=30)
    assert a.created and not b.created and a.job_id == b.job_id, (a, b)
    assert marker.read_text() == "x", f"ran {len(marker.read_text())} times"
    return "repeat key returns the existing job, one run"


# ---------------------------------------------------------------------------------- carrier
@gate("V-DJ-ADAPT-CARRIER-CAP")
def _():
    absent = CarrierAdapter(DB, which=lambda _n: None).capabilities()
    present = CarrierAdapter(DB, which=lambda _n: "C:/fake/claude.exe").capabilities()
    assert absent[0].row == UNVERIFIED and count_pass(absent) == 0, absent
    assert present[0].row == PASS, present
    return "claude absent -> UNVERIFIED (0 pass); present -> PASS"


def _fake_run_registering(spec_id, mission, **kw):
    from tools import agent_carrier_run as acr
    job = acr._durable_start(spec_id, mission, kw.get("timeout", 900))
    rec = {"status": "MEASURED", "reply": "carrier says hi", "spec": spec_id, "seconds": 0.1}
    acr._durable_end(job, {"started": True}, rec)
    return rec


@gate("V-DJ-ADAPT-CARRIER-ONE-JOB")
def _():
    ad = CarrierAdapter(DB, run_fn=_fake_run_registering, which=lambda _n: "claude")
    sub = ad.submit("m-carrier", "k1", {"spec_id": "spec-x"}, timeout_s=60)
    assert sub.created and sub.state == "SUCCEEDED", sub
    st = store()
    try:
        jobs = [j for j in st.list(mission_id="m-carrier") if j["kind"] == integration.CARRIER_KIND]
    finally:
        st.close()
    assert len(jobs) == 1, f"{len(jobs)} carrier jobs for one run"
    assert ad.result(sub.job_id) == b"carrier says hi"
    return "one run -> exactly one carrier_run job, found not re-registered"


@gate("V-DJ-ADAPT-CARRIER-UNREGISTERED")
def _():
    ad = CarrierAdapter(DB, run_fn=lambda *a, **k: {"status": "MEASURED"}, which=lambda _n: "claude")
    sub = ad.submit("m-carrier-none", "k1", {"spec_id": "spec-y"})
    assert sub.state == "UNREGISTERED" and sub.job_id == "", sub
    try:
        ad.submit("m-carrier-none", "k2", {"spec_id": "spec-y"}, job_class="pure")
    except ValueError:
        return "no registration is reported, never invented; non-effectful class refused"
    raise AssertionError("pure carrier class accepted")


# ------------------------------------------------------------------- messages async (04-02)
from modules.durable_job.adapters import messages_async as ma  # noqa: E402
from modules.durable_job.adapters.managed_agents import ManagedAgentsAdapter, session_defaults  # noqa: E402

_N = [0]


def mid() -> str:
    _N[0] += 1
    return f"m-msg-{_N[0]}"


def tool_use(tid, name, inp=None):
    return {"type": "tool_use", "id": tid, "name": name, "input": inp or {}}


def resp(stop, *blocks):
    return {"stop_reason": stop, "content": list(blocks)}


class Recorded:
    """Replays fixture responses (a dict, or a callable of the request body) and records every body."""

    def __init__(self, *responses):
        self.responses, self.bodies = list(responses), []

    def __call__(self, **body):
        self.bodies.append(body)
        r = self.responses.pop(0)
        return r(body) if callable(r) else r


def slow(inp):
    code = f"import time; time.sleep({inp.get('delay', 1.0)}); print('227 passed, 1 failed: <test_login>')"
    if inp.get("marker"):
        code = f"open(r'{inp['marker']}','a').write('x'); " + code
    if inp.get("fail"):
        code = "import sys; sys.exit(4)"
    return [PY, "-c", code]


RUN_TESTS = {"name": "run_tests", "description": "Run tests (slow).",
             "input_schema": {"type": "object", "properties": {"package": {"type": "string"}}}}


def make_loop(tr, **kw):
    kw.setdefault("max_wait_seconds", 60)
    kw.setdefault("max_idle_seconds", 30)
    return ma.MessagesAsyncLoop(tr, tools=[RUN_TESTS], slow_tools={"run_tests": slow},
                                quick_tools={"lookup": lambda i: "quick <answer>"}, mission_id=mid(), db=DB, **kw)


def results_of(body, idx=-1):
    return [b for b in body["messages"][idx]["content"] if isinstance(b, dict) and b.get("type") == "tool_result"]


def job_state(jid):
    st = store()
    try:
        return st.get(jid)["state"]
    finally:
        st.close()


@gate("V-DJ-ADAPT-MSG-1-RUNNING-AT-ONCE")
def msg1():
    seen = {}

    def r2(body):
        first = results_of(body)[0]
        jid = first["content"].split()[2].rstrip(".")
        seen.update(first=first, jid=jid, state=job_state(jid))
        return resp("tool_use", tool_use("w1", "wait"))
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 1.5})), r2, resp("end_turn"))
    t0 = time.time()
    make_loop(tr).run("run the tests")
    first = seen["first"]
    assert first["status"] == "running" and seen["jid"] in first["content"], first
    assert seen["state"] == "RUNNING", f"store says {seen['state']} while the call runs"
    assert len(tr.bodies) == 3 and time.time() - t0 < 30
    return f"running result names durable job {seen['jid'][:12]}..., store RUNNING"


@gate("V-DJ-ADAPT-MSG-2-WAIT-TOOL-EVERY-REQUEST")
def msg2():
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 0.8})),
                  resp("tool_use", tool_use("w1", "wait")), resp("end_turn"))
    make_loop(tr, max_wait_seconds=120).run("go")
    for i, body in enumerate(tr.bodies):
        waits = [t for t in body["tools"] if t.get("type") == ma.WAIT_TOOL_TYPE]
        assert len(waits) == 1 and waits[0] == {"type": "wait_20261101", "name": "wait", "max_wait_seconds": 120}, \
            f"request {i + 1} tools: {body['tools']}"
    return f"wait_20261101 on all {len(tr.bodies)} requests"


@gate("V-DJ-ADAPT-MSG-3-WAIT-HOLD")
def msg3():
    # A: only wait, a call running -> held until the result, answered "A result arrived."
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 1.5})),
                  resp("tool_use", tool_use("w1", "wait")), resp("end_turn"))
    make_loop(tr).run("go")
    last = {b["tool_use_id"]: b for b in results_of(tr.bodies[2])}
    assert last["w1"]["content"] == ma.ANSWER_ARRIVED and "t1" in last, last
    # B: wait with nothing running -> answered at once
    tr = Recorded(resp("tool_use", tool_use("w1", "wait")), resp("end_turn"))
    t0 = time.time()
    make_loop(tr).run("go")
    assert results_of(tr.bodies[1])[0]["content"] == ma.ANSWER_NONE_RUNNING and time.time() - t0 < 5
    # C: wait beside another call -> not held
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 3})),
                  resp("tool_use", tool_use("w1", "wait"), tool_use("q1", "lookup")),
                  resp("end_turn"), resp("end_turn"))
    t0 = time.time()
    lp = make_loop(tr)
    lp.run("go")
    wb = {b["tool_use_id"]: b for b in results_of(tr.bodies[2])}
    assert wb["w1"]["content"] == ma.ANSWER_NO_NEWS.format(s=0), wb
    # D: limit = min(timeout_seconds, max_wait_seconds)
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 3})),
                  resp("tool_use", tool_use("w1", "wait", {"timeout_seconds": 1})), resp("end_turn"),
                  resp("end_turn"))
    make_loop(tr).run("go")
    wd = {b["tool_use_id"]: b for b in results_of(tr.bodies[2])}
    assert wd["w1"]["content"] == ma.ANSWER_NO_NEWS.format(s=1), wd
    return "held only when all-wait + running; 3 answers; limit=min(timeout,max)"


def _shape_ok(bodies):
    sent_final = set()
    for body in bodies:
        for m in body["messages"]:
            if m["role"] != "user" or isinstance(m["content"], str):
                continue
            kinds = [b.get("type") for b in m["content"]]
            assert kinds == sorted(kinds, key=lambda k: k != "tool_result"), f"text before results: {kinds}"
            ids = [b["tool_use_id"] for b in m["content"] if b.get("type") == "tool_result"]
            assert len(ids) == len(set(ids)), f"two results for one call: {ids}"
            for b in m["content"]:
                assert not ("status" in b and "is_error" in b), f"status and is_error: {b}"
                if b.get("status") == "failed":
                    assert isinstance(b["content"], str) and b["content"].strip()
    last = bodies[-1]["messages"]
    for i, m in enumerate(last):
        if m["role"] == "user" and not isinstance(m["content"], str):
            for b in m["content"]:
                if b.get("type") == "tool_result" and b["tool_use_id"] in sent_final:
                    raise AssertionError(f"result after the final one for {b['tool_use_id']}")
            for b in m["content"]:
                if b.get("type") == "tool_result" and b.get("status") != "running":
                    sent_final.add(b["tool_use_id"])


@gate("V-DJ-ADAPT-MSG-4-RESULT-SHAPE")
def msg4():
    b = ma.block("t", "boom", "failed", is_error=True)
    assert "is_error" not in b, f"block carries status and is_error: {b}"
    try:
        ma.block("t", "  ", "failed")
        raise AssertionError("empty failed content accepted")
    except ValueError:
        pass
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 0.8}), tool_use("t2", "run_tests",
                                                                                         {"fail": True})),
                  resp("tool_use", tool_use("w1", "wait")), resp("tool_use", tool_use("w2", "wait")),
                  resp("end_turn"))
    make_loop(tr).run("go")
    _shape_ok(tr.bodies)
    return "one result per call per message, results first, no status+is_error, failed text non-empty"


@gate("V-DJ-ADAPT-MSG-5-END-TURN-WITH-RUNNING")
def msg5():
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 1.0})),
                  resp("end_turn", {"type": "text", "text": "Tests are running."}), resp("end_turn"))
    lp = make_loop(tr)
    ended = lp.run("go")
    assert len(tr.bodies) == 3, f"loop ended after {len(tr.bodies)} requests ({ended}) with a call running"
    late = results_of(tr.bodies[2])
    assert late and late[0]["tool_use_id"] == "t1" and "status" not in late[0], late
    return "end_turn with a call running -> idle wait, late result sent in request 3"


@gate("V-DJ-ADAPT-MSG-6-EMPTY-AND-REPLACE")
def msg6():
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 1.0})), resp("end_turn"),
                  resp("end_turn"))
    make_loop(tr).run("go")
    msgs = tr.bodies[2]["messages"]
    assert all(m["content"] for m in msgs if m["role"] == "assistant"), "empty response stored"
    last = results_of(tr.bodies[2])
    assert len(last) == 1 and "status" not in last[0] and "Job " in last[0]["content"], last
    tr = Recorded(resp("max_tokens", tool_use("t1", "run_tests")))
    assert make_loop(tr).run("go") == "stopped:max_tokens"
    fr = ma.block("a", "Started job J.", "running")
    upd = ma.block("a", "J: 10 done so far", "running")
    assert ma.merge_result(fr, ma.FIRST_RUNNING, ma.block("a", "J: done"), ma.FINAL)[0]["content"] == "J: done"
    kept, _k, held = ma.merge_result(fr, ma.FIRST_RUNNING, upd, ma.PROGRESS)
    assert kept is fr and held is upd
    merged, kind, _ = ma.merge_result(upd, ma.PROGRESS, ma.block("a", "J: all done"), ma.FINAL)
    assert merged["content"] == "J: 10 done so far\nJ: all done" and "status" not in merged and kind == ma.FINAL
    return "empty response left out; odd stop ends; replace table 3/3 rows"


@gate("V-DJ-ADAPT-MSG-7-END-EARLY")
def msg7():
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 60})),
                  resp("tool_use", tool_use("w1", "wait")))
    lp = make_loop(tr)
    threading.Timer(1.5, lp.stop_event.set).start()
    t0 = time.time()
    ended = lp.run("go")
    assert ended == "stopped_early" and time.time() - t0 < 40, ended
    last = {b["tool_use_id"]: b for b in lp.messages[-1]["content"]}
    assert last["w1"]["content"] == ma.ANSWER_ARRIVED, last
    f = last["t1"]
    jid = f["content"].split(":")[0]
    assert f["status"] == "failed" and f["content"].endswith(ma.STOPPED_TAIL), f
    assert job_state(jid) == "OUTCOME_UNKNOWN", job_state(jid)
    assert len(tr.bodies) == 2, "a request was sent to end the call"
    return "failed result starts with job id, held wait answered, work stopped -> OUTCOME_UNKNOWN"


@gate("V-DJ-ADAPT-MSG-8-STORE-MAPPING")
def msg8():
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 0.6}),
                       tool_use("t2", "run_tests", {"fail": True})),
                  resp("tool_use", tool_use("w1", "wait")), resp("tool_use", tool_use("w2", "wait")),
                  resp("end_turn"))
    lp = make_loop(tr)
    lp.run("go")
    st = store()
    try:
        jobs = {j["job_id"]: j["state"] for j in st.list(mission_id=lp.mission_id)}
        ok = [jid for jid, s in jobs.items() if s == "SUCCEEDED"]
        assert len(ok) == 1 and "FAILED" in jobs.values(), jobs
        rid = st.results(ok[0])[-1]["result_id"]
        kinds = sorted(a["kind"] for a in st.acks(rid) if a["consumer_id"] == ma.CONSUMER)
    finally:
        st.close()
    assert kinds == ["consumed", "delivered"], f"acks {kinds}"
    return "SUCCEEDED/FAILED landed; delivered then consumed acks recorded separately"


@gate("V-DJ-ADAPT-MSG-9-RETRIES-AND-IDEMPOTENT")
def msg9():
    seen = {}

    def factory(**kw):
        seen.update(kw)

        class C:
            class messages:  # noqa: N801
                @staticmethod
                def create(**_b):
                    raise AssertionError("live transport called")
        return C()
    ma.make_live_transport(factory)
    assert seen.get("max_retries") == 10, seen
    marker = TMP / f"idem-{_N[0]}.txt"
    inp = {"delay": 0.5, "marker": str(marker)}
    tr = Recorded(resp("tool_use", tool_use("a", "run_tests", inp)), resp("tool_use", tool_use("w1", "wait")),
                  resp("tool_use", tool_use("b", "run_tests", inp)), resp("end_turn"))
    lp = make_loop(tr)
    lp.run("go")
    second = {x["tool_use_id"]: x for x in results_of(tr.bodies[3])}["b"]
    assert "status" not in second and "227 passed" in second["content"], second
    assert marker.read_text() == "x", f"ran {len(marker.read_text())} times"
    return "max_retries=10; repeat call returned the stored job, one run"


@gate("V-DJ-ADAPT-MSG-10-UNTRUSTED-OUTPUT")
def msg10():
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 0.5}), tool_use("q1", "lookup")),
                  resp("tool_use", tool_use("w1", "wait")), resp("end_turn"))
    make_loop(tr, sources={"run_tests": "the CI test runner (third-party text)"}).run("go")
    q = {b["tool_use_id"]: b for b in results_of(tr.bodies[1])}["q1"]
    late = {b["tool_use_id"]: b for b in results_of(tr.bodies[2])}["t1"]
    assert "&lt;test_login&gt;" in late["content"] and "<test_login>" not in late["content"], late
    assert "the CI test runner" in late["content"] and q["content"] == "quick &lt;answer&gt;", (late, q)
    return "source named; angle brackets escaped in slow and quick output"


def mission_jobs(mission_id):
    st = store()
    try:
        return {j["job_id"]: j["state"] for j in st.list(mission_id=mission_id)}
    finally:
        st.close()


@gate("V-DJ-ADAPT-MSG-11-NO-START-AFTER-STOP")
def msg11():
    marker = TMP / f"after-stop-{_N[0]}.txt"
    box = {}

    def r2(_body):                      # the stop lands before this response is handled
        box["lp"].stop_event.set()
        return resp("tool_use", tool_use("w1", "wait"), tool_use("t2", "run_tests", {"marker": str(marker)}))
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests", {"delay": 60})), r2)
    lp = box["lp"] = make_loop(tr)
    assert lp.run("go") == "stopped_early"
    last = {b["tool_use_id"]: b for b in lp.messages[-1]["content"]}
    assert last["t2"]["status"] == "failed" and "not started" in last["t2"]["content"], last
    assert last["t1"]["status"] == "failed" and last["t1"]["content"].endswith(ma.STOPPED_TAIL), last
    jobs = mission_jobs(lp.mission_id)
    assert len(jobs) == 1, f"a job was submitted after the stop: {jobs}"
    time.sleep(0.5)
    assert not marker.exists(), "the post-stop call ran"
    return "[wait, run_tests] after stop -> failed 'not started', no second job, no effect"


@gate("V-DJ-ADAPT-MSG-12-BUILDER-RAISES")
def msg12():
    def boom(_inp):
        raise ValueError("bad <input>")
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests")), resp("end_turn"))
    lp = ma.MessagesAsyncLoop(tr, tools=[RUN_TESTS], slow_tools={"run_tests": boom}, mission_id=mid(), db=DB,
                              max_idle_seconds=5)
    assert lp.run("go") == "end_turn"
    r = results_of(tr.bodies[1])
    assert len(r) == 1 and r[0]["status"] == "failed" and "&lt;input&gt;" in r[0]["content"], r
    assert mission_jobs(lp.mission_id) == {}, "a job exists for a call that never started"
    _shape_ok(tr.bodies)
    try:
        lp.run("again")
        raise AssertionError("second run on one loop accepted")
    except RuntimeError:
        pass
    return "builder error -> failed result, loop continues, no job; second run refused"


@gate("V-DJ-ADAPT-LOCAL-MISSING-BINARY")
def _():
    argv = {"argv": ["definitely-not-a-binary-uaef-xyz"]}
    from modules.durable_job.store import EFFECTFUL_IDEMPOTENT as EI
    sub = LA.submit("m-adapt", "missing-1", argv, job_class=EI, timeout_s=10)
    assert sub.state == "FAILED" and "not started" in sub.detail["error"], sub
    assert job_state(sub.job_id) == "FAILED", f"job left {job_state(sub.job_id)}"
    again = LA.submit("m-adapt", "missing-1", argv, job_class=EI, timeout_s=10)
    assert again.job_id == sub.job_id and not again.created and again.state == "FAILED", again
    tr = Recorded(resp("tool_use", tool_use("t1", "run_tests")), resp("end_turn"))
    lp = ma.MessagesAsyncLoop(tr, tools=[RUN_TESTS], slow_tools={"run_tests": lambda _i: argv["argv"]},
                              mission_id=mid(), db=DB, max_idle_seconds=5)
    assert lp.run("go") == "end_turn" and len(tr.bodies) == 2
    r = results_of(tr.bodies[1])
    assert r[0]["status"] == "failed" and "FAILED" in r[0]["content"], r
    return "Popen OSError -> job FAILED (not RUNNING), repeat key returns FAILED, loop answers failed"


@gate("V-DJ-ADAPT-MSG-CAP")
def msg_cap():
    none = ma.MessagesAsyncAdapter(DB, env={}, which=lambda _n: None)
    key = ma.MessagesAsyncAdapter(DB, env={"ANTHROPIC_API_KEY": "x"}, which=lambda _n: None)
    for ad in (none, key):
        caps = {c.name: c.row for c in ad.capabilities()}
        assert caps == {"async_tools_contract": PASS, "async_tools_live": BLOCKED}, caps
        assert count_pass(ad.capabilities()) == 1
    assert none.submit("m", "k", {}).state == BLOCKED
    return "live BLOCKED with and without a credential; submit without transport BLOCKED"


@gate("V-DJ-ADAPT-MA-CONTRACT")
def ma_contract():
    body = session_defaults({"agent": "agent_x", "async_tools": {"type": "disabled"}})
    assert body["async_tools"] == {"type": "enabled"} and body["agent"] == "agent_x", body
    sub = ManagedAgentsAdapter(DB, env={}, which=lambda _n: None).submit("m", "k", {"session": {"agent": "a"}})
    assert sub.state == BLOCKED and sub.detail["session_body"]["async_tools"] == {"type": "enabled"}, sub
    return "every session body carries async_tools enabled; submit returns the body, sends nothing"


@gate("V-DJ-ADAPT-MA-LIVE-BLOCKED")
def ma_live():
    rows = []
    for env, auth in (({}, False), ({"ANTHROPIC_API_KEY": "x"}, False), ({"ANTHROPIC_API_KEY": "x"}, True)):
        caps = {c.name: c for c in ManagedAgentsAdapter(DB, env=env, which=lambda _n: None,
                                                         spend_authorized=auth).capabilities()}
        assert caps["session_live"].row == BLOCKED, caps
        rows.append(caps["session_live"].detail)
    absent = ManagedAgentsAdapter(DB, sdk_probe=lambda: False).capabilities()[0]
    assert absent.row == UNVERIFIED, absent
    return f"live BLOCKED in 3/3 configurations; SDK absent -> UNVERIFIED"


# ------------------------------------------------------------------------- D8 mutation drills
def _drill(name, switch, gate_fn):
    @gate(name)
    def _():
        setattr(ma, switch, False)
        try:
            gate_fn()
            raise RuntimeError("mutant survived")
        except AssertionError as exc:
            return f"mutant {switch}=False caught: {str(exc)[:60]}"
        finally:
            setattr(ma, switch, True)


_drill("V-DJ-ADAPT-MUT-END-TURN-RUNNING", "_CONTINUE_ON_END_TURN_RUNNING", msg5)
_drill("V-DJ-ADAPT-MUT-STATUS-AND-IS-ERROR", "_NO_STATUS_WITH_IS_ERROR", msg4)
_drill("V-DJ-ADAPT-MUT-WAIT-TOOL-DROPPED", "_WAIT_TOOL_EVERY_REQUEST", msg2)


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed}/{len(RESULTS)} V-DJ-ADAPT gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
