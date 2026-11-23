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
    # A temp ledger by default: the committed Phase 1 ledger is sealed evidence at its hard cap (20 rows), so a
    # gate that appended to it refused forever once Phase 1 closed. The cap itself stays pinned by V-MOCK-LOOPBACK.
    ledger = os.environ.get("HIP_MOCK_LEDGER") or os.path.join(_tmp(), "ledger.jsonl")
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


def _res(arm: str, n: str, caps: list[dict], rc: int = 0) -> dict:
    return {"arm": arm, "nonce": n, "exit_code": rc, "timed_out": False, "elapsed_s": 1.0, "request_count": len(caps),
            "captures": [json.dumps(c) for c in caps], "output": "", "reaped": True, "port_closed": True, "ledger_row": 1,
            "key_shape": "no-auth", "profile_override": True, "resolved": [{"picked": "shell_command", "arguments": {"command": "echo x"}}]}


def _c_body(n: str, *, bad: bool = False, body: bool = False, claude: bool = False, order=("AGENTS_GLOBAL", "AGENTS_ROOT", "AGENTS_NESTED")) -> dict:
    mk = cmp.mk
    text = "\n".join(mk(k, n) for k in order) + "\n" + mk("AGENTS_TAIL", n)
    if claude:
        text += "\n" + mk("AGENTS_CLAUDE", n)
    skills = []
    for k in ("HOME", "CODEXREPO", "AGENTSREPO", "USERPROF"):
        skills.append(f"{cmp.skill_name(k, n)}: {mk('SKDESC_' + k, n)}" + (f" {mk('SKBODY_' + k, n)}" if body else ""))
    if bad:
        skills.append(f"{cmp.skill_name('BAD', n)} {mk('SKBAD', n)}")
    return {"instructions": "base", "input": [{"type": "message", "content": text + "\n" + "\n".join(skills)}],
            "tools": [{"type": "function", "name": "shell_command", "parameters": {}}, {"type": "function", "name": "spawn_agent"}]}


def gate_rows() -> str:
    rid = lambda rows: {r["id"]: r for r in rows}  # noqa: E731
    n = "aaaa1111"
    out2 = {"input": [{"type": "function_call_output", "call_id": "call_hip_1", "output": "HIP_TOOL_OUT_" + n}]}
    C = _res("agents-c", n, [_c_body(n), out2])
    O = _res("agents-o", "bbbb2222", [{"input": [cmp.mk("AGENTS_OVERRIDE", "bbbb2222")]}])
    B = _res("agents-b", "cccc3333", [{"input": [cmp.mk("AGENTS_ROOT", "cccc3333")]}])
    F = _res("agents-f", "dddd4444", [{"input": [cmp.mk("AGENTS_CLAUDE", "dddd4444")]}])
    r = rid(cmp.rows_agents({"agents-c": C, "agents-o": O, "agents-b": B, "agents-f": F}))
    want = {"MOCK-AGENTS-ORDER": "PROVEN", "MOCK-AGENTS-OVERRIDE": "PROVEN", "MOCK-AGENTS-BUDGET": "PROVEN", "MOCK-AGENTS-FALLBACK": "PROVEN",
            "MOCK-AGENTS-FALLBACK-NEG": "PROVEN", "MOCK-SKILLS-DIRS": "OBSERVED", "MOCK-SKILL-MALFORMED": "PROVEN", "MOCK-SKILL-DISCLOSURE": "PROVEN",
            "MOCK-TOOLS-LIST": "OBSERVED", "MOCK-TOOLCALL-CONTROL": "OBSERVED"}
    for k, v in want.items():
        assert r[k]["verdict"] == v, (k, r[k]["verdict"], r[k]["reason"])
    assert "REPLACES" in r["MOCK-AGENTS-OVERRIDE"]["reason"]
    assert r["MOCK-TOOLS-LIST"]["data"]["subagent_like"] == ["spawn_agent"]
    assert r["MOCK-TOOLCALL-CONTROL"]["data"]["tool_marker_in_output"] is True

    # the other poles: every verdict must be able to go the other way
    C2 = _res("agents-c", n, [_c_body(n, bad=True, body=True, claude=True, order=("AGENTS_ROOT", "AGENTS_GLOBAL", "AGENTS_NESTED"))])
    O2 = _res("agents-o", "bbbb2222", [{"input": [cmp.mk("AGENTS_OVERRIDE", "bbbb2222"), cmp.mk("AGENTS_GLOBAL", "bbbb2222")]}])
    B2 = _res("agents-b", "cccc3333", [{"input": [cmp.mk("AGENTS_ROOT", "cccc3333"), cmp.mk("AGENTS_TAIL", "cccc3333")]}])
    F2 = _res("agents-f", "dddd4444", [{"input": ["nothing"]}])
    r2 = rid(cmp.rows_agents({"agents-c": C2, "agents-o": O2, "agents-b": B2, "agents-f": F2}))
    assert r2["MOCK-AGENTS-ORDER"]["verdict"] == "OBSERVED", r2["MOCK-AGENTS-ORDER"]
    assert r2["MOCK-AGENTS-OVERRIDE"]["verdict"] == "PROVEN" and "BESIDE" in r2["MOCK-AGENTS-OVERRIDE"]["reason"]
    assert r2["MOCK-AGENTS-BUDGET"]["verdict"] == "REFUTED", r2["MOCK-AGENTS-BUDGET"]
    assert r2["MOCK-AGENTS-FALLBACK"]["verdict"] == "REFUTED", r2["MOCK-AGENTS-FALLBACK"]
    assert r2["MOCK-AGENTS-FALLBACK-NEG"]["verdict"] == "REFUTED", r2["MOCK-AGENTS-FALLBACK-NEG"]
    assert r2["MOCK-SKILL-DISCLOSURE"]["verdict"] == "REFUTED", r2["MOCK-SKILL-DISCLOSURE"]
    assert r2["MOCK-SKILL-MALFORMED"]["verdict"] == "REFUTED", r2["MOCK-SKILL-MALFORMED"]

    # no request at the mock: every row is BLOCKED, none is PROVEN
    C3 = _res("agents-c", n, [], rc=1)
    r3 = cmp.rows_agents({"agents-c": C3})
    assert r3 and all(x["verdict"] == "BLOCKED" for x in r3), [(x["id"], x["verdict"]) for x in r3]
    # only the override arm is dead: its row is BLOCKED, the control-only rows still decide
    r4 = rid(cmp.rows_agents({"agents-c": C, "agents-o": _res("agents-o", "bbbb2222", [], rc=1), "agents-b": B, "agents-f": F}))
    assert r4["MOCK-AGENTS-OVERRIDE"]["verdict"] == "BLOCKED" and r4["MOCK-AGENTS-BUDGET"]["verdict"] == "PROVEN"

    # shell-tool picker: string and array command shapes, and the no-tool fallback
    def pick(tools):
        step, info = cmp.resolve_shell_step(json.dumps({"tools": tools}).encode(), "MARK")
        return step, info
    s, _ = pick([{"type": "function", "name": "shell_command", "parameters": {"properties": {"command": {"type": "string"}}, "required": ["command"]}}])
    assert s["kind"] == "function_call" and s["arguments"] == {"command": "echo MARK"}, s
    s, _ = pick([{"type": "function", "name": "shell", "parameters": {"properties": {"command": {"type": "array"}}}}])
    assert s["arguments"] == {"command": ["cmd.exe", "/c", "echo MARK"]}, s
    s, info = pick([{"type": "function", "name": "update_plan", "parameters": {}}])
    assert s["kind"] == "message" and info["picked"] is None
    return "ten agents rows decide both poles from fixtures; zero-request arms are BLOCKED; shell-tool picker handles string, array and none"


def _hres(arm: str, n: str, events: list[str], out: str | None, *, inst: bool = True, requests: int = 2) -> dict:
    """A hook-arm result: request 1 plus (optionally) request 2 whose input quotes the command, then the tool output."""
    call = {"type": "function_call", "call_id": "call_hip_1", "name": "exec_command", "arguments": json.dumps({"cmd": "echo HIP_TOOL_OUT_" + n})}
    caps = [{"input": ["hi"]}]
    if requests >= 2:
        caps.append({"input": [call] + ([] if out is None else [{"type": "function_call_output", "call_id": "call_hip_1", "output": out}])})
    r = _res(arm, n, caps)
    r["hook_events"] = [{"event": e, "keys": ["session_id"]} for e in events]
    r["instrument_ok"] = inst
    r["sandbox"] = "workspace-write"
    return r


def gate_classify() -> str:
    tm, rm, bm = "HIP_TOOL_OUT_aa", "HIP_HOOK_REPL_aa", "HIP_HOOK_BLOCK_aa"
    cls = cmp.classify_post_tool_use
    ctl = f"Exit code: 0\nWall time: 0.1 seconds\nOutput:\n{tm}"
    # each class, and the fixture one marker away that must NOT be that class
    assert cls(ctl, rm, rm, tm) == "REPLACED" and cls(ctl, f"{tm} {rm}", rm, tm) == "AUGMENTED"
    assert cls(ctl, f"{tm} {rm}", rm, tm) == "AUGMENTED" and cls(ctl, tm, rm, tm) == "UNCHANGED"
    assert cls(ctl, f"{bm} {rm}", rm, tm, bm) == "BLOCKED" and cls(ctl, rm, rm, tm, bm) == "REPLACED"
    assert cls(ctl, "Exit code: 0\nWall time: 9.9 seconds\nOutput:\n" + tm, rm, tm) == "UNCHANGED" and cls(ctl, f"{tm} {bm}", rm, tm, bm) == "AUGMENTED"
    assert cls(ctl, None, rm, tm) == "BLOCKED"  # no second request
    assert cls(None, rm, rm, tm) == "UNDETERMINED" and cls("no marker here", rm, rm, tm) == "UNDETERMINED"  # no valid control
    assert cls(ctl, "nothing relevant", rm, tm) == "UNDETERMINED"
    # no second request through the row builder: the PostToolUse row is BLOCKED, never classified
    n1, n2, n3, n4 = "n1n1n1n1", "n2n2n2n2", "n3n3n3n3", "n4n4n4n4"
    ctl_res = _hres("ctl-exec", n4, [], "Exit code: 0\nOutput:\nHIP_TOOL_OUT_" + n4)
    allf = list(cmp.HOOK_EVENTS)
    good = {"ctl-exec": ctl_res,
            "hooks-h1": _hres("hooks-h1", n1, allf, f"Exit code: 0\nOutput:\nHIP_TOOL_OUT_{n1}\nHIP_HOOK_REPL_{n1}"),
            "hooks-h2": _hres("hooks-h2", n2, allf, f"HIP_HOOK_BLOCK_{n2}_HIP_HOOK_REPL_{n2}"),
            "hooks-h3": _hres("hooks-h3", n3, [], f"Exit code: 0\nOutput:\nHIP_TOOL_OUT_{n3}"),
            "hooks-pt": _hres("hooks-pt", "p1p1p1p1", ["SessionStart", "PostToolUse"], "x"),
            "hooks-pu": _hres("hooks-pu", "p2p2p2p2", [], "x")}
    r = {x["id"]: x for x in cmp.rows_hooks(good)}
    assert r["MOCK-HOOKS-EVENTS"]["verdict"] == "PROVEN" and r["MOCK-HOOKS-EVENTS"]["data"]["proven_events"] == sorted(allf), r["MOCK-HOOKS-EVENTS"]
    assert r["MOCK-HOOK-PROJECT-TRUST"]["verdict"] == "PROVEN", r["MOCK-HOOK-PROJECT-TRUST"]
    post = r["MOCK-HOOK-POSTTOOLUSE"]
    assert post["verdict"] == "PROVEN" and post["data"]["control_arm"] == "ctl-exec", post
    assert post["data"]["shapes"]["additionalContext (H1)"]["class"] == "AUGMENTED", post["data"]["shapes"]
    assert post["data"]["shapes"]["decision block (H2)"]["class"] == "BLOCKED", post["data"]["shapes"]
    # a quoted tool marker in the function_call item must not turn a REPLACED output into AUGMENTED
    rep_only = dict(good, **{"hooks-h1": _hres("hooks-h1", n1, allf, f"HIP_HOOK_REPL_{n1}")})
    assert {x["id"]: x for x in cmp.rows_hooks(rep_only)}["MOCK-HOOK-POSTTOOLUSE"]["data"]["shapes"]["additionalContext (H1)"]["class"] == "REPLACED"
    # UNCHANGED, and a hook that never fired is NOT_FIRED rather than UNCHANGED
    unch = dict(good, **{"hooks-h1": _hres("hooks-h1", n1, allf, f"Exit code: 0\nOutput:\nHIP_TOOL_OUT_{n1}")})
    assert {x["id"]: x for x in cmp.rows_hooks(unch)}["MOCK-HOOK-POSTTOOLUSE"]["data"]["shapes"]["additionalContext (H1)"]["class"] == "UNCHANGED"
    nofire = dict(good, **{"hooks-h1": _hres("hooks-h1", n1, ["SessionStart"], f"Exit code: 0\nOutput:\nHIP_TOOL_OUT_{n1}")})
    assert {x["id"]: x for x in cmp.rows_hooks(nofire)}["MOCK-HOOK-POSTTOOLUSE"]["data"]["shapes"]["additionalContext (H1)"]["class"] == "NOT_FIRED"
    # no second request in H1 and H2 -> BLOCKED row
    nosec = dict(good, **{"hooks-h1": _hres("hooks-h1", n1, allf, None, requests=1), "hooks-h2": _hres("hooks-h2", n2, allf, None, requests=1)})
    assert {x["id"]: x for x in cmp.rows_hooks(nosec)}["MOCK-HOOK-POSTTOOLUSE"]["verdict"] == "BLOCKED"
    # no executing control (rejection text in ctl-exec and in the H3 fallback) -> BLOCKED, never a classification
    rej = "exec_command failed: CreateProcess Rejected blocked by policy HIP_TOOL_OUT_"
    nocontrol = dict(good, **{"ctl-exec": _hres("ctl-exec", n4, [], rej + n4), "hooks-h3": _hres("hooks-h3", n3, [], rej + n3)})
    row = {x["id"]: x for x in cmp.rows_hooks(nocontrol)}
    assert row["MOCK-HOOK-POSTTOOLUSE"]["verdict"] == "BLOCKED" and row["MOCK-TOOLCALL-EXEC-CONTROL"]["data"]["tool_executed"] is False
    assert good["ctl-exec"] and {x["id"]: x for x in cmp.rows_hooks(good)}["MOCK-TOOLCALL-EXEC-CONTROL"]["data"]["tool_executed"] is True
    # events: the misspelled-key arm firing makes the events row non-PROVEN; the instrument failing makes every hooks row BLOCKED
    h3fire = dict(good, **{"hooks-h3": _hres("hooks-h3", n3, ["Stop"], f"Exit code: 0\nOutput:\nHIP_TOOL_OUT_{n3}")})
    assert {x["id"]: x for x in cmp.rows_hooks(h3fire)}["MOCK-HOOKS-EVENTS"]["verdict"] == "INCONCLUSIVE"
    noinst = {k: (dict(v, instrument_ok=False) if k.startswith("hooks-") else v) for k, v in good.items()}
    ri = {x["id"]: x["verdict"] for x in cmp.rows_hooks(noinst)}
    assert ri["MOCK-HOOKS-EVENTS"] == ri["MOCK-HOOK-POSTTOOLUSE"] == ri["MOCK-HOOK-PROJECT-TRUST"] == "BLOCKED", ri
    # project trust: both arms firing -> REFUTED, neither -> INCONCLUSIVE
    both = dict(good, **{"hooks-pu": _hres("hooks-pu", "p2p2p2p2", ["SessionStart"], "x")})
    assert {x["id"]: x for x in cmp.rows_hooks(both)}["MOCK-HOOK-PROJECT-TRUST"]["verdict"] == "REFUTED"
    neither = dict(good, **{"hooks-pt": _hres("hooks-pt", "p1p1p1p1", [], "x")})
    assert {x["id"]: x for x in cmp.rows_hooks(neither)}["MOCK-HOOK-PROJECT-TRUST"]["verdict"] == "INCONCLUSIVE"
    # the hook script is real: run it once and read the marker back
    d = _tmp()
    sc = os.path.join(d, "hook.py")
    open(sc, "w", encoding="utf-8", newline="\n").write(cmp.HOOK_SCRIPT)
    mkf = os.path.join(d, "m.jsonl")
    import subprocess
    p = subprocess.run([sys.executable, "-I", sc, "PostToolUse", mkf, "block", "HIP_X"], input='{"hook_event_name":"PostToolUse","tool_name":"x"}',
                       text=True, capture_output=True, timeout=20)
    ev = cmp._read_marker(mkf)
    assert ev and ev[0]["event"] == "PostToolUse" and ev[0]["keys"] == ["hook_event_name", "tool_name"], ev
    assert json.loads(p.stdout) == {"decision": "block", "reason": "HIP_X"}, p.stdout
    return "classifier decides REPLACED/AUGMENTED/BLOCKED/UNCHANGED both ways, no-second-request and no-control are never classified; hook rows decide both poles and the instrument gate"


REQUIRED_ROWS = ["MOCK-AGENTS-ORDER", "MOCK-AGENTS-OVERRIDE", "MOCK-AGENTS-BUDGET", "MOCK-AGENTS-FALLBACK", "MOCK-AGENTS-FALLBACK-NEG",
                 "MOCK-SKILLS-DIRS", "MOCK-SKILL-MALFORMED", "MOCK-SKILL-DISCLOSURE", "MOCK-TOOLS-LIST",
                 "MOCK-HOOKS-EVENTS", "MOCK-HOOK-POSTTOOLUSE", "MOCK-HOOK-PROJECT-TRUST"]
COMPARATIVE = {"MOCK-AGENTS-OVERRIDE", "MOCK-AGENTS-BUDGET", "MOCK-AGENTS-FALLBACK", "MOCK-AGENTS-FALLBACK-NEG", "MOCK-HOOKS-EVENTS", "MOCK-HOOK-PROJECT-TRUST"}
ONLY_ROWS: list[str] | None = None
REPORT_PATH: str | None = None


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


def gate_report() -> str:
    path = REPORT_PATH or os.path.join(cmp.PHASE_DIR, "01-probe-codex-mock.json")
    ledger_path = os.environ.get("HIP_MOCK_LEDGER") or cmp.DEFAULT_LEDGER
    rep = json.load(open(path, encoding="utf-8"))
    assert rep["schema"] == cmp.SCHEMA, rep.get("schema")
    ledger = cmp.ledger_rows(ledger_path)
    assert len(ledger) <= cmp.LEDGER_HARD_CAP, f"ledger holds {len(ledger)} rows"
    for i, lr in enumerate(ledger, 1):
        blob = json.dumps(lr["argv"]).replace("--dangerously-bypass-hook-trust", "")  # the only dangerously-* flag allowed: hook-definition review, scratch hooks
        assert "danger" not in blob and "full-access" not in blob and "--yolo" not in blob, f"ledger row {i} used a full-access mode"
        assert lr["provider"] == "mock-loopback" and lr["counts_against_cap"] is False, f"ledger row {i}"
    assert rep["real_home_config_class_changes"] == [] and rep["ports_closed"] is True
    for s in _strings(rep):
        assert len(s) <= 800, f"a report string is {len(s)} chars: a request body may have leaked"
        assert not s.lstrip().startswith('{"model"') and '"instructions"' not in s, "a request body fragment is in the report"
    rows = {r["id"]: r for r in rep["rows"]}
    want = ONLY_ROWS or REQUIRED_ROWS
    for rid in want:
        assert rid in rows, f"required row {rid} is missing"
        r = rows[rid]
        assert r["verdict"] in cmp.hip.VERDICTS, (rid, r["verdict"])
        assert r.get("reason"), f"{rid}: no reason"
        arms = r["arms"]
        if rid in COMPARATIVE and r["verdict"] != "BLOCKED":
            assert len(arms) >= 2, f"{rid}: a comparative row needs two arms"
        if r["verdict"] == "PROVEN" and len(arms) < 2:
            assert r.get("data", {}).get("in_request_control") is True, f"{rid}: PROVEN on one arm without an in-request control"
        for a in arms:
            assert isinstance(a.get("ledger_row"), int) and 1 <= a["ledger_row"] <= len(ledger), f"{rid}: arm {a.get('name')} cites no ledger row"
            if r["verdict"] != "BLOCKED":
                assert a["request_count"] >= 1, f"{rid}: arm {a['name']} shows zero mock requests but the row is {r['verdict']}"
    for rid in ("MOCK-HOOKS-EVENTS", "MOCK-HOOK-POSTTOOLUSE", "MOCK-HOOK-PROJECT-TRUST"):
        if rid in rows and rows[rid]["verdict"] == "PROVEN":
            assert rows[rid]["data"].get("instrument_ok") is True, f"{rid} PROVEN without the instrument control"
    if "MOCK-HOOKS-EVENTS" in rows and rows["MOCK-HOOKS-EVENTS"]["verdict"] == "PROVEN":
        dd = rows["MOCK-HOOKS-EVENTS"]["data"]
        assert dd["proven_events"] and not (set(dd["proven_events"]) & set(dd["fired_h3_misspelled"])), "PROVEN event also fired under the misspelled key"
    if "MOCK-HOOK-PROJECT-TRUST" in rows and rows["MOCK-HOOK-PROJECT-TRUST"]["verdict"] == "PROVEN":
        dd = rows["MOCK-HOOK-PROJECT-TRUST"]["data"]
        assert dd["fired_trusted"] and not dd["fired_untrusted"], "PROJECT-TRUST PROVEN with both arms firing"
    if "MOCK-HOOK-POSTTOOLUSE" in rows and rows["MOCK-HOOK-POSTTOOLUSE"]["verdict"] != "BLOCKED":
        assert rows["MOCK-HOOK-POSTTOOLUSE"]["data"].get("control_arm"), "POSTTOOLUSE classified without a no-hook control"
    return f"{len(want)} row(s) checked: " + ", ".join(f"{k}={rows[k]['verdict']}" for k in want) + f"; ledger rows={len(ledger)}"


GATES = {
    "V-MOCK-LOOPBACK": gate_loopback,
    "V-MOCK-SSE": gate_sse,
    "V-MOCK-TRACER": gate_tracer,
    "V-MOCK-ROWS": gate_rows,
    "V-MOCK-CLASSIFY": gate_classify,
    "V-MOCK-REPORT": gate_report,
}


def main(argv: list[str]) -> int:
    global ONLY_ROWS, REPORT_PATH
    only = None
    if "--only" in argv:
        only = [s.strip() for s in argv[argv.index("--only") + 1].split(",") if s.strip()]
    if "--only-row" in argv:
        ONLY_ROWS = [s.strip() for s in argv[argv.index("--only-row") + 1].split(",") if s.strip()]
    if "--report" in argv:
        REPORT_PATH = argv[argv.index("--report") + 1]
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
