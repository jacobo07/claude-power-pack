"""V-HI-RUNCAP-* and V-HI-MOCK-DISCOVERY gates (plan 02-05, R20). Loaded by tools/test_host_installer.py.

Zero real codex runs: the cap logic is driven with a stub provider and a tiny python stub child; the discovery
gate uses the Phase 1 loopback mock only. Every guard has a mutant that goes RED on the real defect.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import host_installer_gate_kit as kit

PP = kit.PP
PY = kit.PY
RUN_CAP = PP / "modules" / "host_interop" / "run_cap.py"
REAL_LEDGER = PP / ".planning" / "workstreams" / "host-interop" / "codex-run-ledger.jsonl"
HERMES_USAGE = Path.home() / ".hermes" / "codex_usage.jsonl"
STUB_CHILD = (
    "import json, os, shutil, sys\n"
    "with open(os.environ['HI_STUB_OUT'], 'a', encoding='utf-8') as fh:\n"
    "    fh.write(json.dumps({'argv': sys.argv[1:], 'codex_home': os.environ.get('CODEX_HOME'),\n"
    "                         'path': os.environ.get('PATH'), 'which_claude': shutil.which('claude')}) + '\\n')\n"
)


# --------------------------------------------------------------------------- helpers

def _load(path: Path):
    spec = importlib.util.spec_from_file_location("hi_runcap_" + uuid.uuid4().hex[:8], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _mutant(old: str, new: str):
    d = kit.make_temp_dir("hi-rcmut-")
    shutil.copyfile(RUN_CAP, d / "run_cap.py")
    kit.apply_mutation(d, "run_cap.py", old, new)
    return _load(d / "run_cap.py")


def _rows(path) -> list:
    p = Path(path)
    if not p.is_file():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _seed(path, n: int, phase: str) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        for i in range(n):
            fh.write(json.dumps({"kind": "reserved", "run_id": f"seed-{phase}-{i}", "phase": phase, "real": True,
                                 "counts_against_cap": True}) + "\n")


@contextmanager
def _env(**kv):
    old = {k: os.environ.get(k) for k in kv}
    try:
        for k, v in kv.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = str(v)
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


@contextmanager
def _keep_path_and_cwd():
    p, c = os.environ.get("PATH"), os.getcwd()
    try:
        yield
    finally:
        os.chdir(c)
        if p is None:
            os.environ.pop("PATH", None)
        else:
            os.environ["PATH"] = p


class StubProvider:
    """No process is spawned: dispatch only records what the ledger held at that moment."""

    def __init__(self, ledger):
        self.ledger, self.calls, self.saw = ledger, 0, None

    def dispatch(self, spec):
        self.calls += 1
        self.saw = [r for r in _rows(self.ledger) if r.get("kind") == "reserved"]
        return {"exit_code": 0, "session_id": "stub", "pid": 0}


class Boom:
    def dispatch(self, spec):
        raise RuntimeError("stub crash")


class EpochError(Exception):
    pass


class RaceRefuser:
    def dispatch(self, spec):
        raise EpochError("refused at dispatch time (stub)")


def _hermes_stat():
    try:
        st = HERMES_USAGE.stat()
        return (st.st_size, st.st_mtime_ns)
    except OSError:
        return None


# --------------------------------------------------------------------------- arms (run against real and mutants)

def ledger_arms(mod) -> dict:
    d = kit.make_temp_dir("hi-cap-")
    a = {}
    L = d / "a.jsonl"
    st = StubProvider(L)
    mod.run_real({}, L, "02", "t", st)
    kinds = [r["kind"] for r in _rows(L)]
    a["one-reserved-one-finished"] = kinds == ["reserved", "finished"]
    a["reserved-before-dispatch"] = st.calls == 1 and st.saw is not None and len(st.saw) == 1
    a["count-is-1"] = mod.real_count(L) == 1
    C = d / "c.jsonl"
    mod.reserve(C, "02", "crash-after-reserve")  # no finished row: a crash
    a["crash-after-reserve-counted"] = mod.real_count(C) == 1
    B = d / "b.jsonl"
    try:
        mod.run_real({}, B, "02", "t", Boom())
    except RuntimeError:
        pass
    rb = _rows(B)
    a["dispatch-raise-counted"] = (mod.real_count(B) == 1 and [r["kind"] for r in rb] == ["reserved", "finished"]
                                   and rb[1].get("exit_code") is None and rb[1].get("error") == "RuntimeError")
    return a


def refuse_arms(mod) -> dict:
    d = kit.make_temp_dir("hi-cap-")
    a = {}
    S = d / "s.jsonl"
    _seed(S, 29, "01")
    ok = StubProvider(S)
    try:
        mod.run_real({}, S, "02", "t", ok)
        a["30th-accepted"] = mod.real_count(S) == 30 and ok.calls == 1
    except Exception:
        a["30th-accepted"] = False
    before = S.read_bytes()
    st = StubProvider(S)
    try:
        mod.run_real({}, S, "02", "t", st)
        a["31st-refused"] = False
    except mod.RunCapExceeded as exc:
        a["31st-refused"] = "mission" in str(exc)
    a["31st-no-row-no-spawn"] = S.read_bytes() == before and st.calls == 0
    P = d / "p.jsonl"
    _seed(P, 3, "02")
    pst, pb = StubProvider(P), P.read_bytes()
    try:
        mod.run_real({}, P, "02", "t", pst)
        a["phase-over-budget-refused"] = False
    except mod.RunCapExceeded as exc:
        a["phase-over-budget-refused"] = "budget" in str(exc)
    a["phase-3rd-no-row-no-spawn"] = P.read_bytes() == pb and pst.calls == 0
    U = d / "u.jsonl"
    ust = StubProvider(U)
    try:
        mod.run_real({}, U, "01", "t", ust)
        a["unbudgeted-refused"] = False
    except mod.RunCapExceeded:
        a["unbudgeted-refused"] = not U.exists() and ust.calls == 0
    return a


# --------------------------------------------------------------------------- V-HI-RUNCAP-LEDGER

def gate_ledger():
    g = "V-HI-RUNCAP-LEDGER"
    real = _load(RUN_CAP)
    arms = ledger_arms(real)
    for k, v in arms.items():
        kit.check(f"{g}:{k}", v, f"real run_cap: {k}", f"real run_cap failed arm {k}")
    kit.check(f"{g}:constants", real.MISSION_CAP == 30 and real.PHASE_BUDGETS == {"02": 3},
              "MISSION_CAP 30, PHASE_BUDGETS {'02': 3}", f"constants wrong: {real.MISSION_CAP} {real.PHASE_BUDGETS}")
    mutants = [
        ("finished-counting", 'r.get("kind") == "reserved" and r.get("real") is True:  # MUT-COUNT-KIND',
         'r.get("kind") == "finished" and r.get("real") is True:  # MUT-COUNT-KIND', "crash-after-reserve-counted"),
        ("reserve-after-dispatch", 'run_id = reserve(ledger_path, phase, purpose)  # MUT-ORDER',
         'run_id = "late"  # MUT-ORDER', "reserved-before-dispatch"),
        ("constant-counter", "return len(ids)  # MUT-CONST", "return 0  # MUT-CONST", "count-is-1"),
    ]
    for label, old, new, arm in mutants:
        try:
            m = _mutant(old, new)
        except kit.MutantNotApplicable as exc:
            kit.fail(f"{g}:mutant-{label}", f"mutant not applicable: {exc}")
            continue
        if label == "reserve-after-dispatch":  # the reserve must still happen, only AFTER the dispatch
            m = _mutant(old + "\n    try:\n        with sanitized_path_env():\n            result = provider.dispatch(spec)",
                        'run_id = "late"  # MUT-ORDER\n    try:\n        with sanitized_path_env():\n'
                        '            result = provider.dispatch(spec)\n            reserve(ledger_path, phase, purpose)')
        try:
            ma = ledger_arms(m)
        except Exception as exc:
            ma = {arm: False, "raised": repr(exc)}
        kit.check(f"{g}:mutant-{label}", ma.get(arm) is False,
                  f"mutant {label} goes RED on arm {arm}", f"mutant {label} NOT caught on arm {arm}: {ma}")
    used = real.real_count(REAL_LEDGER) if REAL_LEDGER.is_file() else -1
    kit.check(f"{g}:committed-ledger-within-cap", 0 <= used <= real.MISSION_CAP,
              f"committed codex-run-ledger.jsonl is readable and holds {used} real run(s), within the cap of {real.MISSION_CAP}",
              f"committed ledger real count is {used}, outside 0..{real.MISSION_CAP}")
    fx = kit.make_temp_dir("hi-cap-") / "one.jsonl"
    _seed(fx, 1, "02")
    kit.check(f"{g}:ledger-empty-can-fail", fx.stat().st_size != 0, "a one-row fixture ledger is non-empty (assertion can fail)",
              "fixture ledger unexpectedly empty")


# --------------------------------------------------------------------------- V-HI-RUNCAP-REFUSE

def gate_refuse():
    g = "V-HI-RUNCAP-REFUSE"
    real = _load(RUN_CAP)
    for k, v in refuse_arms(real).items():
        kit.check(f"{g}:{k}", v, f"real run_cap: {k}", f"real run_cap failed arm {k}")
    mutants = [
        ("off-by-one-bypass", "if total >= MISSION_CAP:  # MUT-CAP", "if total > MISSION_CAP:  # MUT-CAP", "31st-refused"),
        ("ignored-phase-budget", "if used >= PHASE_BUDGETS[phase]:  # MUT-PHASE", "if False:  # MUT-PHASE", "phase-over-budget-refused"),
        ("constant-counter", "return len(ids)  # MUT-CONST", "return 0  # MUT-CONST", "30th-accepted"),
    ]
    for label, old, new, arm in mutants:
        try:
            ma = refuse_arms(_mutant(old, new))
        except kit.MutantNotApplicable as exc:
            kit.fail(f"{g}:mutant-{label}", f"mutant not applicable: {exc}")
            continue
        kit.check(f"{g}:mutant-{label}", ma.get(arm) is False,
                  f"mutant {label} goes RED on arm {arm}", f"mutant {label} NOT caught on arm {arm}: {ma}")


# --------------------------------------------------------------------------- provider-driven fixtures

def _fixture():
    d = kit.make_temp_dir("hi-prov-")
    (d / "work").mkdir()
    (d / "codex-home").mkdir()
    (d / "stub.py").write_text(STUB_CHILD, encoding="utf-8")
    return d


def _spec(d, tok="t1", epoch="e1"):
    return {"prompt": "hello", "root": str(d / "work"), "identity": {"run_token": tok}, "epoch_id": epoch, "revision": "r"}


def _provider(mod, d, max_per_day=10):
    return mod.make_provider(d / "runs", d / "codex-home", 60, max_per_day, [PY, str(d / "stub.py")])


def _wait(prov, out):
    pid = out["result"]["pid"]
    prov._procs[pid].wait(timeout=60)


def _provider_env(d):
    return dict(CODEX_AUDIT_LOG=d / "audit.jsonl", CODEX_COOLDOWN_FILE=d / "cooldown.json",
                CODEX_DISABLE_FLAG=d / "codex.disabled", CODEX_DISABLED=None, HI_STUB_OUT=d / "out.jsonl")


# --------------------------------------------------------------------------- V-HI-RUNCAP-WRAP

def gate_wrap():
    g = "V-HI-RUNCAP-WRAP"
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    real = _load(RUN_CAP)
    src = RUN_CAP.read_text(encoding="utf-8")
    pat = re.compile(r"subprocess|Popen|os\.system|os\.spawn|os\.exec")
    kit.check(f"{g}:no-second-runner", pat.search(src) is None, "run_cap.py has no subprocess/Popen/os.system call",
              f"run_cap.py builds its own process call: {pat.search(src).group(0) if pat.search(src) else ''}")
    try:
        m = _mutant("import contextlib\n", "import contextlib\nimport subprocess\n")
        msrc = (Path(m.__file__)).read_text(encoding="utf-8")
        kit.check(f"{g}:mutant-second-runner", pat.search(msrc) is not None,
                  "second-runner mutant goes RED on the grep arm", "second-runner mutant not caught by the grep arm")
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-second-runner", f"mutant not applicable: {exc}")
    d = _fixture()
    with _env(**_provider_env(d)):
        prov = _provider(real, d)
        ledger = d / "ledger.jsonl"
        out = real.run_real(_spec(d), ledger, "02", "wrap-stub", prov)
        _wait(prov, out)
        rows = _rows(d / "out.jsonl")
        kit.check(f"{g}:one-process", len(rows) == 1, "exactly one child process was spawned", f"{len(rows)} child runs recorded")
        if rows:
            kit.check(f"{g}:argv", rows[0]["argv"] == ["exec", "--skip-git-repo-check", "--sandbox", "workspace-write", "hello"],
                      "argv matches the provider contract", f"argv wrong: {rows[0]['argv']}")
            kit.check(f"{g}:codex-home", os.path.normcase(rows[0]["codex_home"] or "") == os.path.normcase(str(d / "codex-home")),
                      "child CODEX_HOME equals the temp home", f"CODEX_HOME was {rows[0]['codex_home']}")
        prov.release_lock("e1")
    kit.check(f"{g}:ledger", [r["kind"] for r in _rows(ledger)] == ["reserved", "finished"] and real.real_count(ledger) == 1,
              "ledger holds reserved then finished, count 1", f"ledger wrong: {_rows(ledger)}")


# --------------------------------------------------------------------------- V-HI-RUNCAP-PATH

def gate_path():
    g = "V-HI-RUNCAP-PATH"
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    real = _load(RUN_CAP)
    d = _fixture()
    plant = d / "plantbin"
    plant.mkdir()
    (plant / "claude.cmd").write_text("@echo off\n", encoding="utf-8")
    with _keep_path_and_cwd():
        planted = str(plant) + os.pathsep + os.environ.get("PATH", "")
        os.environ["PATH"] = planted
        if not kit.check(f"{g}:instrument-sees-claude", shutil.which("claude") is not None,
                         "claude resolves on the planted PATH before sanitising", "claude not visible on the planted PATH; instrument blind"):
            return
        ctl = kit.run_proc([PY, str(d / "stub.py"), "exec"], dict(os.environ, HI_STUB_OUT=str(d / "ctl.jsonl")), d / "work", 60)
        crow = _rows(d / "ctl.jsonl")
        kit.check(f"{g}:control-child-sees-claude", ctl.rc == 0 and crow and crow[0]["which_claude"] is not None,
                  "control child (no sanitising) resolves claude", f"control child did not see claude: rc={ctl.rc} {crow}")
        with _env(**_provider_env(d)):
            prov = _provider(real, d)
            out = real.run_real(_spec(d), d / "ledger.jsonl", "02", "path-stub", prov)
            _wait(prov, out)
            prov.release_lock("e1")
        rows = _rows(d / "out.jsonl")
        kit.check(f"{g}:child-no-claude", bool(rows) and rows[0]["which_claude"] is None and plant.name not in (rows[0]["path"] or ""),
                  "child under run_real sees no claude and no planted dir on PATH", f"child saw claude: {rows}")
        kit.check(f"{g}:restored", os.environ.get("PATH") == planted, "PATH equals the original byte for byte after run_real",
                  "PATH not restored after run_real")
        try:
            with real.sanitized_path_env():
                raise RuntimeError("inside")
        except RuntimeError:
            pass
        kit.check(f"{g}:restored-after-exception", os.environ.get("PATH") == planted, "PATH restored after an exception in the block",
                  "PATH not restored after an exception")
    # claude surviving in the cwd (Windows resolves the cwd first): the which assertion must fail closed
    with _keep_path_and_cwd():
        os.chdir(plant)
        os.environ["PATH"] = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32")
        if False:
            pass
        else:
            def raises(mod):
                orig = shutil.which
                shutil.which = lambda *a, **k: str(plant / "claude.cmd")  # a survivor the PATH filter did not catch
                try:
                    with mod.sanitized_path_env():
                        return False
                except mod.ClaudeStillOnPath:
                    return True
                finally:
                    shutil.which = orig
            with _keep_path_and_cwd():
                kit.check(f"{g}:which-assertion", raises(real), "a surviving claude raises ClaudeStillOnPath (fail closed)",
                          "surviving claude did not raise")
            try:
                m = _mutant("if found is not None:  # MUT-WHICH", "if False:  # MUT-WHICH")
                with _keep_path_and_cwd():
                    caught = not raises(m)
                kit.check(f"{g}:mutant-no-which", caught, "no-which-assertion mutant goes RED", "no-which mutant NOT caught")
            except kit.MutantNotApplicable as exc:
                kit.fail(f"{g}:mutant-no-which", f"mutant not applicable: {exc}")
    try:
        m = _mutant("if original is None:  # MUT-RESTORE", "if True:  # MUT-RESTORE")
        with _keep_path_and_cwd():
            before = os.environ.get("PATH")
            try:
                with m.sanitized_path_env():
                    pass
            except Exception:
                pass
            lost = os.environ.get("PATH") != before
        kit.check(f"{g}:mutant-no-restore", lost, "no-restore mutant goes RED on the restore arm", "no-restore mutant NOT caught")
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-no-restore", f"mutant not applicable: {exc}")


# --------------------------------------------------------------------------- V-HI-RUNCAP-PROVIDER

def _refusal_arm(g, label, real, d, expect, prov):
    ledger = d / f"{label}.jsonl"
    try:
        real.run_real(_spec(d, tok=label, epoch=label), ledger, "02", label, prov)
        kit.fail(f"{g}:{label}", "run was NOT refused")
        return
    except real.RunRefused as exc:
        reason = exc.reason
    rows = _rows(ledger)
    kit.check(f"{g}:{label}", [r["kind"] for r in rows] == ["refused"] and real.real_count(ledger) == 0 and expect in reason,
              f"refused row written, no reserved row, no run consumed ({reason[:70]})", f"refusal wrong: {rows} reason={reason}")


def gate_provider():
    g = "V-HI-RUNCAP-PROVIDER"
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    real = _load(RUN_CAP)
    hermes0 = _hermes_stat()
    d = _fixture()
    with _env(**_provider_env(d)):
        prov = _provider(real, d)
        out = real.run_real(_spec(d), d / "a.jsonl", "02", "provider-a", prov)
        _wait(prov, out)
        audit = [r for r in _rows(d / "audit.jsonl") if r.get("outcome") == "dispatched"]
        lock = d / "codex-home" / "gsdx-goal-epoch.lock"
        kit.check(f"{g}:a-audit-row", len(audit) == 1, "exactly one dispatched row in the temp audit log", f"audit rows: {audit}")
        held = lock.is_file()
        prov.release_lock("e1")
        kit.check(f"{g}:a-lock", held and not lock.exists(), "lock created by dispatch and released by release_lock",
                  f"lock lifecycle wrong: held={held} after={lock.exists()}")
    d = _fixture()
    with _env(**_provider_env(d)):
        (d / "audit.jsonl").write_text(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "endpoint": "goal-epoch",
                                                    "outcome": "dispatched"}) + "\n", encoding="utf-8")
        _refusal_arm(g, "b-shared-account-day", real, d, "UNVERIFIED-BY-BUDGET", _provider(real, d, max_per_day=1))
    d = _fixture()
    with _env(**_provider_env(d)):
        with _env(CODEX_DISABLED="1"):
            _refusal_arm(g, "c-kill-switch-env", real, d, "disabled", _provider(real, d))
        (d / "codex.disabled").write_text("off", encoding="utf-8")
        _refusal_arm(g, "c-kill-switch-file", real, d, "disabled", _provider(real, d))
    d = _fixture()
    with _env(**_provider_env(d)):
        (d / "cooldown.json").write_text(json.dumps({"until": time.time() + 600}), encoding="utf-8")
        _refusal_arm(g, "d-cooldown", real, d, "cooling", _provider(real, d))
    d = _fixture()
    with _env(**_provider_env(d)):
        (d / "codex-home" / "gsdx-goal-epoch.lock").write_text(json.dumps({"pid": os.getpid(), "epoch_id": "other", "at": time.time()}),
                                                              encoding="utf-8")
        prov = _provider(real, d)
        _refusal_arm(g, "e-held-lock", real, d, "lock", prov)
        try:
            prov.dispatch(_spec(d))
            kit.fail(f"{g}:e-provider-refuses-itself", "provider did not refuse a held lock")
        except Exception as exc:
            kit.check(f"{g}:e-provider-refuses-itself", type(exc).__name__ == "EpochError" and not (d / "out.jsonl").exists(),
                      "provider itself raises EpochError on a held lock, no child spawned (mechanism: exception at dispatch)",
                      f"unexpected provider behaviour: {exc!r}")
    # a refusal that only shows at dispatch keeps its reserved row (safe direction) and is also recorded as refused
    L = kit.make_temp_dir("hi-prov-") / "race.jsonl"
    try:
        real.run_real({}, L, "02", "race", RaceRefuser())
    except real.RunRefused:
        pass
    kinds = [r["kind"] for r in _rows(L)]
    kit.check(f"{g}:f-dispatch-time-refusal", real.real_count(L) == 1 and "refused" in kinds,
              "dispatch-time refusal keeps its reserved row and records refused (cap never under-counted)", f"rows: {kinds}")
    h1 = _hermes_stat()
    kit.check(f"{g}:real-hermes-unchanged", h1 == hermes0, f"~/.hermes/codex_usage.jsonl unchanged: {h1}",
              f"real codex_usage.jsonl changed: {hermes0} -> {h1}")


# --------------------------------------------------------------------------- V-HI-RUNCAP-MOCKLEDGER

def gate_mockledger():
    g = "V-HI-RUNCAP-MOCKLEDGER"
    tools = str(PP / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import codex_mock_provider as cmp

    def arms(mod):
        d = kit.make_temp_dir("hi-mock-")
        real_l, mock_l = d / "real.jsonl", d / "mock.jsonl"
        for i in range(40):
            mod.record_mock_exec(mock_l, f"mock-{i}", "loopback", guard=lambda: None)
        rows = _rows(mock_l)
        a = {"unchanged-real-count": mod.real_count(real_l) == 0 and mod.real_count(mock_l) == 0,
             "forty-rows": len(rows) == 40,
             "field-counts-false": all(r.get("counts_against_cap") is False for r in rows)}
        return a, d, mock_l

    real = _load(RUN_CAP)
    a, d, mock_l = arms(real)
    for k, v in a.items():
        kit.check(f"{g}:{k}", v, f"real run_cap: {k}", f"real run_cap failed arm {k}")
    nowhere = d / "nowhere.jsonl"
    argv_ok = ["exec", "-c", 'model_provider="mock"', "-c", 'model_providers.mock.base_url="http://127.0.0.1:1/v1"']
    try:
        real.record_mock_exec(mock_l, "loopback", "x", guard=lambda: cmp.assert_mock_only(
            codex_home=str(d), argv=argv_ok, env={}, base_url="http://127.0.0.1:1/v1", ledger_path=str(nowhere)))
        kit.ok(f"{g}:loopback-accepted", "a provably loopback exec is accepted (instrument can pass)")
    except Exception as exc:
        kit.fail(f"{g}:loopback-accepted", f"loopback exec refused: {exc!r}")
    n0 = len(_rows(mock_l))
    try:
        real.record_mock_exec(mock_l, "net", "x", guard=lambda: cmp.assert_mock_only(
            codex_home=str(d), argv=["exec"], env={}, base_url="https://api.openai.com/v1", ledger_path=str(nowhere)))
        kit.fail(f"{g}:non-loopback-refused", "a non-loopback exec was recorded")
    except real.MockExecRefused:
        kit.check(f"{g}:non-loopback-refused", len(_rows(mock_l)) == n0, "non-loopback exec refused, no row written",
                  "a row was written for a refused exec")
    muts = [
        ("mock-counted-as-real", 'row.update({"counts_against_cap": False, "real": False})  # MUT-MOCK-COUNTS',
         'row.update({"kind": "reserved", "run_id": uuid.uuid4().hex, "counts_against_cap": False, "real": True})  # MUT-MOCK-COUNTS',
         "unchanged-real-count"),
        ("missing-field", 'row.update({"counts_against_cap": False, "real": False})  # MUT-MOCK-COUNTS',
         'row.update({"real": False})  # MUT-MOCK-COUNTS', "field-counts-false"),
    ]
    for label, old, new, arm in muts:
        try:
            ma, _, _ = arms(_mutant(old, new))
        except kit.MutantNotApplicable as exc:
            kit.fail(f"{g}:mutant-{label}", f"mutant not applicable: {exc}")
            continue
        kit.check(f"{g}:mutant-{label}", ma.get(arm) is False, f"mutant {label} goes RED on arm {arm}",
                  f"mutant {label} NOT caught on arm {arm}: {ma}")


# --------------------------------------------------------------------------- V-HI-MOCK-DISCOVERY

def _tracer_name() -> str:
    inv = json.loads((PP / "tools" / "_inventory" / "skills.json").read_text(encoding="utf-8"))
    names = [i["name"] for i in inv["items"] if isinstance((i.get("hosts") or {}).get("codex"), dict)
             and i["hosts"]["codex"].get("compatible") is True]
    return names[0] if names else ""


def _token(text: str, kind: str):
    m = re.search(rf"cpp-agents-sha {kind}: ([0-9a-f]{{12}})", text)
    return m.group(1) if m else None


def control_is_empty(body: str, name: str, tokens) -> bool:
    return name not in body and not any(t and f"cpp-agents-sha" in body and t in body for t in tokens)


def _install(repo: Path, home: Path):
    return kit.run_cli(["--host", "codex", "--codex-home", home, "--repo", repo], path=kit.sanitized_path())


def gate_discovery():
    g = "V-HI-MOCK-DISCOVERY"
    tools = str(PP / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    import codex_mock_provider as cmp
    from modules.host_interop import agents_md
    name = _tracer_name()
    if not kit.check(f"{g}:tracer", bool(name), f"tracer skill {name}", "no codex-compatible skill declared"):
        return

    def fs_signals(mutate):
        repo = kit.make_temp_repo(mutate)
        kern = PP / agents_md.KERNEL_REL
        (repo / agents_md.KERNEL_REL).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(kern, repo / agents_md.KERNEL_REL)
        for rel in (agents_md.DOCS_REL, "CLAUDE.md"):  # the compiler also reads these
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PP / rel, repo / rel)
        ch = kit.make_temp_dir("hi-codex-") / "codex"
        r = _install(repo, ch)
        ag = ch / "AGENTS.md"
        return ((ch / "skills" / name / "SKILL.md").is_file(),
                bool(ag.is_file() and _token(ag.read_text(encoding="utf-8"), "global")), r.rc)

    sk, tk, rc = fs_signals(None)
    kit.check(f"{g}:fs-control-signals", sk and tk and rc == 0, "unmutated installer projects the skill and the global sha line",
              f"unmutated installer lacks a signal: skill={sk} token={tk} rc={rc}")
    for label, mut, idx in (
        ("wrong-subdir", {"skills.py": ('actions.append(Action(f"skills/{name}/SKILL.md"', 'actions.append(Action(f"skill/{name}/SKILL.md"')}, 0),
        ("no-sha-line", {"agents_md.py": ('f"<!-- cpp-agents-sha {kind}: {body_sha12} -->\\n"', 'f"<!-- cpp-agents {kind}: {body_sha12} -->\\n"')}, 1),
    ):
        try:
            m = fs_signals(mut)
        except kit.MutantNotApplicable as exc:
            kit.fail(f"{g}:mutant-{label}", f"mutant not applicable: {exc}")
            continue
        kit.check(f"{g}:mutant-{label}", m[idx] is False, f"mutant {label} loses its signal (RED)", f"mutant {label} NOT caught: {m}")

    codex = shutil.which("codex")
    if not codex:
        kit.unmeasured(f"{g}:exec", "codex binary not found; loopback exec cannot be run, discovery UNVERIFIED")
        return
    mock_ledger = os.environ.get("HI_MOCK_LEDGER") or str(kit.make_temp_dir("hi-mockl-") / "02-mock-exec-ledger.jsonl")
    real_before = REAL_LEDGER.stat().st_size if REAL_LEDGER.is_file() else 0
    state = {}

    def layout_installed(ctx):
        r = _install(PP, Path(ctx["home"]))
        state["rc"] = r.rc
        shutil.copyfile(PP / "AGENTS.md", Path(ctx["repo"]) / "AGENTS.md")
        return ctx["repo"]

    def layout_empty(ctx):
        return ctx["repo"]

    prompt = "Reply with the single word OK."
    results = {}
    for arm, lay in (("hi-p2-installed", layout_installed), ("hi-p2-control", layout_empty)):
        arm_dir = str(kit.make_temp_dir("hi-disc-") / arm)
        os.makedirs(arm_dir)
        spec = {"layout": lay, "script": [cmp.msg_step("OK")], "prompt": prompt, "purpose": f"02-05 V-HI-MOCK-DISCOVERY {arm}"}
        results[arm] = cmp.run_exec(arm, spec, arm_dir, mock_ledger, codex, datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    inst, ctl = results["hi-p2-installed"], results["hi-p2-control"]
    for arm, res in results.items():
        if res["request_count"] < 1 or not res["captures"]:
            kit.unmeasured(f"{g}:exec-{arm}", f"no request body captured (exit={res['exit_code']}): {res['output'][-200:]}")
            return
    kit.check(f"{g}:installer-ran", state.get("rc") == 0, "installer applied to the temp CODEX_HOME", f"installer rc={state.get('rc')}")
    body = "\n".join(inst["captures"])
    cbody = "\n".join(ctl["captures"])
    g_hex = _token((Path(inst["arm_dir"]) / "home" / "AGENTS.md").read_text(encoding="utf-8"), "global")
    r_hex = _token((PP / "AGENTS.md").read_text(encoding="utf-8"), "repo")
    kit.check(f"{g}:skill-name", name in body, f"request body names projected skill {name}", f"skill {name} not in the request body")
    kit.check(f"{g}:token-global", bool(g_hex) and f"cpp-agents-sha global: {g_hex}" in body,
              f"request body carries cpp-agents-sha global: {g_hex}", f"global sha token {g_hex} not in the request body")
    kit.check(f"{g}:token-repo", bool(r_hex) and f"cpp-agents-sha repo: {r_hex}" in body,
              f"request body carries cpp-agents-sha repo: {r_hex}", f"repo sha token {r_hex} not in the request body")
    gdata = (Path(inst["arm_dir"]) / "home" / "AGENTS.md").read_bytes()
    kit.check(f"{g}:token-hex-is-sha256", bool(g_hex) and hashlib.sha256(gdata.split(b"-->\n\n", 1)[1]).hexdigest()[:12] == g_hex,
              "global token hex equals sha256[:12] of the generated body", "global token hex does not match the body sha256")
    kit.check(f"{g}:control-empty", control_is_empty(cbody, name, (g_hex, r_hex)),
              "empty-home control shows neither the skill name nor a token", "empty-home control contains the skill name or a token")
    kit.check(f"{g}:control-can-fail", not control_is_empty(body, name, (g_hex, r_hex)),
              "the control predicate goes RED on the populated body (a populated control would be caught)",
              "control predicate accepted a populated body")
    rows = [r for r in cmp.ledger_rows(mock_ledger) if str(r.get("arm", "")).startswith("hi-p2-")]
    kit.check(f"{g}:mock-ledgered", len(rows) >= 2 and all(r.get("counts_against_cap") is False for r in rows),
              "both loopback execs ledgered with counts_against_cap false", f"mock ledger rows wrong: {rows}")
    real_after = REAL_LEDGER.stat().st_size if REAL_LEDGER.is_file() else 0
    kit.check(f"{g}:real-count-unchanged", real_before == real_after, "real run ledger byte size unchanged by the mock execs",
              f"real ledger changed: {real_before} -> {real_after}")


GATES = {
    "V-HI-RUNCAP-LEDGER": gate_ledger,
    "V-HI-RUNCAP-REFUSE": gate_refuse,
    "V-HI-RUNCAP-WRAP": gate_wrap,
    "V-HI-RUNCAP-PATH": gate_path,
    "V-HI-RUNCAP-PROVIDER": gate_provider,
    "V-HI-RUNCAP-MOCKLEDGER": gate_mockledger,
    "V-HI-MOCK-DISCOVERY": gate_discovery,
}
