#!/usr/bin/env python3
"""V-MOCK-* gates for tools/codex_mock_provider.py (HOST-INTEROP Phase 1, plan 01-04).

    python tools/test_codex_mock_provider.py --only V-MOCK-LOOPBACK,V-MOCK-SSE,V-MOCK-TRACER

Prints one `OK <gate>` or `FAIL <gate>: <why>` line per gate. Exit 0 only when every selected gate is OK.
V-MOCK-TRACER is live: it runs codex exec twice against the loopback mock (zero spend) and counts both
execs in the phase-dir ledger (override with env HIP_MOCK_LEDGER while debugging).
"""

from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
import traceback
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
for p in (REPO, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import codex_mock_provider as cmp  # noqa: E402


def _tmp() -> str:
    return tempfile.mkdtemp(prefix="hipmock-test-")


def _clean_case(root: str):
    """Everything a legal exec needs: sandbox home, scrubbed env, loopback argv, empty ledger."""
    home = os.path.join(root, "home")
    os.makedirs(home)
    real = os.path.join(root, "real-codex-home")
    os.makedirs(real)
    url = "http://127.0.0.1:50999/v1"
    argv = ["exec", *cmp.provider_overrides(url), "--skip-git-repo-check", "hello"]
    env = {"CODEX_HOME": home, "PATH": "x"}
    ledger = os.path.join(root, "ledger.jsonl")
    return dict(codex_home=home, argv=argv, env=env, base_url=url, ledger_path=ledger, real_home=real)


def _refuses(case: dict, needle: str) -> None:
    try:
        cmp.assert_mock_only(**case)
    except cmp.MockOnlyRefused as exc:
        assert needle in str(exc), f"refused for the wrong reason: {exc} (wanted {needle!r})"
        return
    raise AssertionError(f"guard passed although it must refuse ({needle})")


def gate_loopback() -> str:
    root = _tmp()
    case = _clean_case(root)
    cmp.assert_mock_only(**case)  # clean input passes

    c = dict(case, base_url="http://api.example.com/v1")
    c["argv"] = ["exec", *cmp.provider_overrides("http://api.example.com/v1"), "hello"]
    _refuses(c, "loopback")
    c = dict(case, base_url="http://127.0.0.1.evil.example/v1")
    _refuses(c, "loopback")
    for ok_url in ("http://localhost:1/v1", "http://[::1]:1/v1"):
        c = dict(case, base_url=ok_url, argv=["exec", *cmp.provider_overrides(ok_url)])
        cmp.assert_mock_only(**c)

    _refuses(dict(case, codex_home=case["real_home"]), "real")
    inside = os.path.join(case["real_home"], "sub")
    os.makedirs(inside)
    _refuses(dict(case, codex_home=inside), "real")

    with open(os.path.join(case["codex_home"], "auth.json"), "w") as fh:
        fh.write("{}")
    _refuses(case, "auth.json")
    os.remove(os.path.join(case["codex_home"], "auth.json"))
    nested = os.path.join(case["codex_home"], "deep")
    os.makedirs(nested)
    with open(os.path.join(nested, "auth.json"), "w") as fh:
        fh.write("{}")
    _refuses(case, "auth.json")
    os.remove(os.path.join(nested, "auth.json"))

    for bad in ("OPENAI_API_KEY", "CODEX_ACCESS", "FOO_API_KEY", "GITHUB_TOKEN"):
        _refuses(dict(case, env={**case["env"], bad: "x"}), "env")
    cmp.assert_mock_only(**dict(case, env={**case["env"], "HIP_MOCK_KEY": "mock-not-a-key"}))

    _refuses(dict(case, argv=["exec", "--skip-git-repo-check", "hello"]), "override")
    _refuses(dict(case, argv=["exec", "-c", 'model_provider="mock"', "hello"]), "override")
    _refuses(dict(case, argv=["exec", "-c", 'model_providers.mock.base_url="http://example.com/v1"', "-c", 'model_provider="mock"']), "loopback")

    with open(case["ledger_path"], "w") as fh:
        for i in range(19):
            fh.write(json.dumps({"n": i}) + "\n")
    cmp.assert_mock_only(**case)  # 19 rows: one more exec is still legal
    with open(case["ledger_path"], "a") as fh:
        fh.write(json.dumps({"n": 19}) + "\n")
    _refuses(case, "ledger")
    return "clean passes; refuses non-loopback, real home, auth.json, unscrubbed env, missing override, full ledger"


def _post(url: str, body: dict) -> tuple[int, str]:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status, r.read().decode("utf-8")


def _events(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.split("\n\n"):
        ev, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                ev = line[7:]
            elif line.startswith("data: "):
                data = json.loads(line[6:])
        if ev:
            out.append((ev, data))
    return out


def gate_sse() -> str:
    root = _tmp()
    srv = cmp.MockServer(root, [cmp.msg_step("HELLO_MARK")])
    port = srv.start()
    try:
        st, text = _post(f"http://127.0.0.1:{port}/v1/responses", {"input": "probe-body-ONE"})
        assert st == 200
        evs = _events(text)
        assert [e for e, _ in evs] == ["response.created", "response.output_item.done", "response.completed"], evs
        assert "HELLO_MARK" in json.dumps(evs[1][1])
        assert evs[2][1]["response"]["usage"]["total_tokens"] >= 0
        assert srv.request_count == 1
        cap = open(srv.captures[0], encoding="utf-8").read()
        assert "probe-body-ONE" in cap
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=10) as r:
            assert r.status == 200 and "data" in json.loads(r.read())
        assert srv.request_count == 1, "GET /models must not count as a model request"
    finally:
        srv.stop()
    assert not cmp.port_open(port), "port still open after stop"

    fc = cmp.MockServer(root, [cmp.call_step("shell_command", {"command": "echo X"}), cmp.msg_step("DONE")])
    port = fc.start()
    try:
        _, t1 = _post(f"http://127.0.0.1:{port}/v1/responses", {"input": "a"})
        _, t2 = _post(f"http://127.0.0.1:{port}/v1/responses", {"input": "b"})
        e1, e2 = _events(t1), _events(t2)
        assert e1[1][1]["item"]["type"] == "function_call" and e1[1][1]["item"]["name"] == "shell_command"
        assert json.loads(e1[1][1]["item"]["arguments"]) == {"command": "echo X"}
        assert e2[1][1]["item"]["type"] == "message"
        assert fc.request_count == 2
    finally:
        fc.stop()
    return "event sequence, usage, capture, request counting, /models, function-call script, port closed"


def gate_tracer() -> str:
    ledger = os.environ.get("HIP_MOCK_LEDGER") or cmp.DEFAULT_LEDGER
    before = cmp.ledger_rows(ledger)
    out = os.path.join(_tmp(), "report.json")
    mission_ledger = os.path.join(cmp.PHASE_DIR, "..", "..", "codex-run-ledger.jsonl")
    had_mission = os.path.exists(mission_ledger)
    rc = cmp.main(["run", "--arms", "tracer,traffic", "--out", out, "--ledger", ledger])
    assert rc == 0, f"run exited {rc}"
    rep = json.load(open(out, encoding="utf-8"))
    rows = {r["id"]: r for r in rep["rows"]}
    root, traffic = rows["MOCK-AGENTS-ROOT"], rows["MOCK-TRAFFIC"]
    assert root["verdict"] == "PROVEN", root
    assert traffic["verdict"] == "PROVEN", traffic
    assert root["data"]["request_count"] >= 1 and traffic["data"]["negative_request_count"] == 0
    assert root["data"]["root_marker_present"] and not root["data"]["txt_marker_present"]
    assert rep["real_home_config_class_changes"] == [], rep["real_home_config_class_changes"]
    assert rep["ports_closed"] is True
    new = cmp.ledger_rows(ledger)[len(before):]
    assert len(new) == 2, new
    for r in new:
        assert r["provider"] == "mock-loopback" and r["counts_against_cap"] is False and "request_count" in r
    assert os.path.exists(mission_ledger) == had_mission, "mission ledger was created or removed"
    return f"MOCK-AGENTS-ROOT PROVEN (requests={root['data']['request_count']}), MOCK-TRAFFIC PROVEN (negative requests=0), 2 ledger rows"


GATES = {
    "V-MOCK-LOOPBACK": gate_loopback,
    "V-MOCK-SSE": gate_sse,
    "V-MOCK-TRACER": gate_tracer,
}


def main(argv: list[str]) -> int:
    only = None
    if "--only" in argv:
        only = [s.strip() for s in argv[argv.index("--only") + 1].split(",") if s.strip()]
    failed = 0
    for name, fn in GATES.items():
        if only is not None and name not in only:
            continue
        try:
            print(f"OK {name}: {fn()}")
        except Exception as exc:  # noqa: BLE001 - a gate failure must print and continue
            failed += 1
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
            traceback.print_exc(limit=3)
    if only:
        unknown = [o for o in only if o not in GATES]
        if unknown:
            print(f"FAIL: unknown gate(s) {unknown}")
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
