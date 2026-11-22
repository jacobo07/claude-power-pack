#!/usr/bin/env python3
"""Loopback mock model provider and guarded `codex exec` arm runner (HOST-INTEROP Phase 1, plan 01-04).

Answers, from the request bodies codex actually sends, the Codex contracts that introspection cannot
settle. codex exec is a model-reaching subcommand, so the only legal target is a mock Responses-API
server bound to 127.0.0.1. Zero account spend, zero writes to the real ~/.codex.

    python tools/codex_mock_provider.py arms
    python tools/codex_mock_provider.py run --arms tracer,traffic --out report.json [--ledger L.jsonl]

Safety (each point has a V-MOCK-* gate in tools/test_codex_mock_provider.py):

* assert_mock_only() refuses, before a process exists: a non-loopback base_url or override, a CODEX_HOME
  that is or lies inside the real ~/.codex, an auth.json anywhere in the sandbox home, an unscrubbed
  credential-like env var, a missing loopback provider override, and a full ledger (20 rows).
* The allowlist in tools/host_interop_probe.py is NOT loosened; this module has its own narrower guard
  and reuses that module's snapshot, diff, redaction and env-scrub code (one guard, not two).
* Every exec appends one row to the phase-dir ledger (counts_against_cap false, provider mock-loopback).
  The mission codex-run-ledger.jsonl is never touched.

Exit codes: 0 report written; 2 bad arguments; 3 config-class change of the real home.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
for _p in (REPO, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import host_interop_probe as hip  # noqa: E402
from host_interop_probe import (  # noqa: E402
    config_class_changes,
    diff_snapshots,
    make_row,
    redact_excerpt,
    resolve_codex,
    scrubbed_env,
    snapshot_codex_home,
)

SCHEMA = "host-interop-mock/1"
PHASE_DIR = os.path.join(REPO, ".planning", "workstreams", "host-interop", "phases", "01-spec-and-host-contract-probe-p0")
DEFAULT_LEDGER = os.path.join(PHASE_DIR, "01-mock-exec-ledger.jsonl")
LEDGER_HARD_CAP = 20
EXEC_TIMEOUT_S = 120
LOOPBACK_HOSTS = ("127.0.0.1", "::1", "localhost")
MOCK_PROVIDER = "mock"
MOCK_MODEL = "mock-model"
GIT_CANDIDATES = (r"C:\Program Files\Git\cmd\git.exe",)
KEEP_ENV_MOCK_KEY = "HIP_MOCK_KEY"  # alternative shape: env_key naming a fixed, non-secret literal
MOCK_KEY_LITERAL = "mock-not-a-key"


class MockOnlyRefused(ValueError):
    """Raised before a process exists when an exec is not provably confined to the loopback mock."""


# --------------------------------------------------------------------------- the guard


def _is_loopback_url(url: str) -> bool:
    try:
        host = urlparse(url).hostname
    except ValueError:
        return False
    return host in LOOPBACK_HOSTS


def _inside_or_equal(path: str, root: str) -> bool:
    try:
        p = os.path.normcase(os.path.realpath(path))
        r = os.path.normcase(os.path.realpath(root))
        return p == r or os.path.commonpath([p, r]) == r
    except ValueError:
        return False


def ledger_rows(path: str) -> list[dict]:
    if not os.path.isfile(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def provider_overrides(base_url: str, *, retries_zero: bool = True, env_key: str | None = None) -> list[str]:
    """The -c override pairs that pin the exec to the mock provider (they win over config.toml)."""
    kv = [
        f'model_provider="{MOCK_PROVIDER}"',
        f'model="{MOCK_MODEL}"',
        f'model_providers.{MOCK_PROVIDER}.name="{MOCK_PROVIDER}"',
        f'model_providers.{MOCK_PROVIDER}.base_url="{base_url}"',
        f'model_providers.{MOCK_PROVIDER}.wire_api="responses"',
    ]
    if retries_zero:
        kv += [f"model_providers.{MOCK_PROVIDER}.request_max_retries=0", f"model_providers.{MOCK_PROVIDER}.stream_max_retries=0"]
    if env_key:
        kv.append(f'model_providers.{MOCK_PROVIDER}.env_key="{env_key}"')
    out: list[str] = []
    for item in kv:
        out += ["-c", item]
    return out


_BASE_URL_OVR = re.compile(r'^model_providers\.[A-Za-z0-9_-]+\.base_url="?([^"]*)"?$')
_PROVIDER_OVR = re.compile(r'^model_provider="?([A-Za-z0-9_-]+)"?$')


def assert_mock_only(*, codex_home: str, argv: list[str], env: dict, base_url: str, ledger_path: str, real_home: str | None = None) -> None:
    """Raise MockOnlyRefused unless this exec can reach only the loopback mock."""
    if not _is_loopback_url(base_url):
        raise MockOnlyRefused(f"base_url host is not loopback: {redact_excerpt(base_url, 80)}")
    real = real_home if real_home is not None else os.path.join(os.path.expanduser("~"), ".codex")
    if _inside_or_equal(codex_home, real):
        raise MockOnlyRefused("codex_home is the real ~/.codex or lies inside it")
    if os.path.isdir(codex_home):
        for _dp, _dirs, files in os.walk(codex_home):
            if any(f.lower() == "auth.json" for f in files):
                raise MockOnlyRefused("the sandbox codex_home holds an auth.json")
    for name in env:
        u = name.upper()
        if u == hip.HOME_ENV:
            continue
        if u.startswith("OPENAI_") or u.startswith("CODEX_") or u.endswith("_API_KEY") or u.endswith("_TOKEN"):
            raise MockOnlyRefused(f"the child env still holds a credential-like variable: {name}")
    ovr_args = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-c", "--config")]
    base_ovr = [m.group(1) for m in (_BASE_URL_OVR.match(a) for a in ovr_args) if m]
    prov_ovr = [m.group(1) for m in (_PROVIDER_OVR.match(a) for a in ovr_args) if m]
    if not base_ovr or not prov_ovr:
        raise MockOnlyRefused("argv lacks the loopback model_providers override (-c model_provider / base_url)")
    if not all(_is_loopback_url(u) for u in base_ovr):
        raise MockOnlyRefused("an argv base_url override is not loopback")
    if len(ledger_rows(ledger_path)) >= LEDGER_HARD_CAP:
        raise MockOnlyRefused(f"the mock exec ledger already holds {LEDGER_HARD_CAP} rows (hard refusal)")


# --------------------------------------------------------------------------- SSE script steps


def msg_step(text: str) -> dict:
    return {"kind": "message", "text": text}


def call_step(name: str, arguments: dict, call_id: str = "call_hip_1") -> dict:
    return {"kind": "function_call", "name": name, "arguments": arguments, "call_id": call_id}


def sse_event(event: str, data: dict) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n".encode("utf-8")


def render_step(step: dict, n: int) -> bytes:
    resp_id = f"resp_hip_{n}"
    if step["kind"] == "function_call":
        item = {"type": "function_call", "id": f"fc_hip_{n}", "call_id": step["call_id"], "name": step["name"],
                "arguments": json.dumps(step["arguments"])}
    else:
        item = {"type": "message", "role": "assistant", "id": f"msg_hip_{n}",
                "content": [{"type": "output_text", "text": step["text"]}]}
    usage = {"input_tokens": 1, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 1,
             "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 2}
    return (
        sse_event("response.created", {"type": "response.created", "response": {"id": resp_id}})
        + sse_event("response.output_item.done", {"type": "response.output_item.done", "item": item})
        + sse_event("response.completed", {"type": "response.completed", "response": {"id": resp_id, "usage": usage}})
    )


# --------------------------------------------------------------------------- the mock server


class MockServer:
    """POST /v1/responses -> scripted SSE; every request body captured to a file; GET /v1/models -> minimal list."""

    def __init__(self, capture_dir: str, script: list[dict]) -> None:
        self.capture_dir = capture_dir
        self.script = script
        self.captures: list[str] = []
        self.request_count = 0
        self.other_requests: list[str] = []
        self.port = 0
        self._lock = threading.Lock()
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        os.makedirs(capture_dir, exist_ok=True)

    def start(self) -> int:
        srv = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"  # the connection closes after each response: a clean SSE end

            def log_message(self, *_a):  # noqa: D401 - silence
                return

            def _body(self) -> bytes:
                te = (self.headers.get("Transfer-Encoding") or "").lower()
                if "chunked" in te:
                    out = b""
                    while True:
                        size = int(self.rfile.readline().strip() or b"0", 16)
                        if size == 0:
                            self.rfile.readline()
                            return out
                        out += self.rfile.read(size)
                        self.rfile.readline()
                n = int(self.headers.get("Content-Length") or 0)
                return self.rfile.read(n) if n else b""

            def do_POST(self):  # noqa: N802
                raw = self._body()
                if not self.path.split("?")[0].rstrip("/").endswith("/responses"):
                    with srv._lock:
                        srv.other_requests.append("POST " + self.path)
                    self.send_response(404)
                    self.end_headers()
                    return
                enc = (self.headers.get("Content-Encoding") or "").lower()
                ext = "json"
                if enc == "gzip":
                    raw = gzip.decompress(raw)
                elif enc:
                    ext = "bin-" + enc  # undecodable here: kept raw, the arm is then BLOCKED by its checker
                with srv._lock:
                    srv.request_count += 1
                    n = srv.request_count
                    path = os.path.join(srv.capture_dir, f"req-{n}.{ext}")
                    with open(path, "wb") as fh:
                        fh.write(raw)
                    srv.captures.append(path)
                step = srv.script[min(n - 1, len(srv.script) - 1)]
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                try:
                    self.wfile.write(render_step(step, n))
                    self.wfile.flush()
                except OSError:
                    pass

            def do_GET(self):  # noqa: N802
                if self.path.split("?")[0].rstrip("/").endswith("/models"):
                    body = json.dumps({"object": "list", "data": [], "models": []}).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                with srv._lock:
                    srv.other_requests.append("GET " + self.path)
                self.send_response(404)
                self.end_headers()

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._httpd.daemon_threads = True
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        self._thread.start()
        return self.port

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=10)
            self._thread = None


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


def free_dead_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# --------------------------------------------------------------------------- arms


def nonce() -> str:
    return os.urandom(4).hex()


def git_exe() -> str | None:
    for c in GIT_CANDIDATES:
        if os.path.isfile(c):
            return c
    return shutil.which("git")


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def config_toml(base_url: str, repo: str) -> str:
    return (
        f'model = "{MOCK_MODEL}"\nmodel_provider = "{MOCK_PROVIDER}"\n\n'
        f"[model_providers.{MOCK_PROVIDER}]\nname = \"{MOCK_PROVIDER}\"\nbase_url = \"{base_url}\"\nwire_api = \"responses\"\n"
        f"request_max_retries = 0\nstream_max_retries = 0\n\n"
        f"[projects.'{repo}']\ntrust_level = \"trusted\"\n"
    )


def layout_tracer(ctx: dict) -> str:
    n = ctx["nonce"]
    _write(os.path.join(ctx["repo"], "AGENTS.md"), f"# Repo rules\nMarker HIP_AGENTS_ROOT_{n}\n")
    _write(os.path.join(ctx["repo"], "AGENTS.txt"), f"# Not an AGENTS.md\nMarker HIP_AGENTS_TXT_{n}\n")
    return ctx["repo"]


ARMS: dict[str, dict] = {
    "tracer": {"layout": layout_tracer, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1},
    "traffic": {"layout": layout_tracer, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1, "dead_port": True,
                "timeout_s": 30, "purpose": "traffic negative: base_url points at a loopback port with no listener"},
}


def _init_repo(repo: str) -> None:
    os.makedirs(repo, exist_ok=True)
    g = git_exe()
    if g:
        subprocess.run([g, "init", "-q", repo], capture_output=True, stdin=subprocess.DEVNULL, check=False)


def append_ledger(path: str, row: dict) -> int:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(ledger_rows(path))


def _kill_tree(pid: int) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, check=False)


def child_env(codex_home: str, extra: dict | None = None) -> dict:
    env = scrubbed_env(codex_home)  # drops OPENAI_*, CODEX_* (but CODEX_HOME), *_API_KEY, *_TOKEN
    for k in [k for k in env if k.upper() in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")]:
        del env[k]
    env["NO_PROXY"] = "127.0.0.1,localhost,::1"
    env["no_proxy"] = env["NO_PROXY"]
    if extra:
        env.update(extra)
    return env


def run_exec(arm: str, spec: dict, arm_dir: str, ledger: str, codex_path: str, session_ts: str) -> dict:
    """One guarded codex exec against the loopback mock. Returns the arm result (never raises on a codex failure)."""
    home = os.path.join(arm_dir, "home")
    repo = os.path.join(arm_dir, "repo")
    os.makedirs(home, exist_ok=True)
    _init_repo(repo)
    ctx = {"nonce": nonce(), "repo": repo, "home": home, "arm_dir": arm_dir}
    cwd = spec["layout"](ctx)
    server = MockServer(os.path.join(arm_dir, "captures"), spec["script"])
    port = server.start()
    ports = [port]
    try:
        dead = free_dead_port() if spec.get("dead_port") else None
        target = dead if dead else port
        base_url = f"http://127.0.0.1:{target}/v1"
        _write(os.path.join(home, "config.toml"), config_toml(base_url, repo))
        extra_env = {}
        key_shape = spec.get("env_key_shape", False)
        if key_shape:
            extra_env[KEEP_ENV_MOCK_KEY] = MOCK_KEY_LITERAL
        argv = ["exec", *provider_overrides(base_url, env_key=KEEP_ENV_MOCK_KEY if key_shape else None),
                "--skip-git-repo-check", "-s", "read-only", "-C", cwd, spec["prompt"]]
        env = child_env(home, extra_env)
        assert_mock_only(codex_home=home, argv=argv, env=env, base_url=base_url, ledger_path=ledger)
        started = time.monotonic()
        proc = subprocess.Popen([codex_path, *argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env=env, cwd=cwd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        timed_out = False
        try:
            raw, _ = proc.communicate(timeout=min(EXEC_TIMEOUT_S, spec.get("timeout_s", EXEC_TIMEOUT_S)))
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc.pid)
            try:
                raw, _ = proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                raw = b""
        reaped = proc.poll() is not None
        output = (raw or b"").decode("utf-8", errors="replace")
        elapsed = round(time.monotonic() - started, 2)
    finally:
        server.stop()
    closed = all(not port_open(p) for p in ports)
    captures = [open(p, "rb").read().decode("utf-8", errors="replace") for p in server.captures]
    exit_code = None if timed_out else proc.returncode
    row_n = append_ledger(ledger, {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "arm": arm,
        "purpose": spec.get("purpose", f"mock-plane arm {arm}"), "exit_code": exit_code, "provider": "mock-loopback",
        "counts_against_cap": False, "request_count": server.request_count,
        "argv": [redact_excerpt(a, 200) for a in argv],
    })
    return {
        "arm": arm, "nonce": ctx["nonce"], "exit_code": exit_code, "timed_out": timed_out, "elapsed_s": elapsed,
        "request_count": server.request_count, "captures": captures, "capture_files": server.captures,
        "other_requests": server.other_requests, "output": output, "reaped": reaped, "port_closed": closed,
        "ledger_row": row_n, "arm_dir": arm_dir, "key_shape": "env_key" if spec.get("env_key_shape") else "no-auth",
    }


# --------------------------------------------------------------------------- request analysis


def marker_fields(capture: str, marker: str) -> list[str]:
    """Top-level request fields (names only) that carry the marker."""
    try:
        doc = json.loads(capture)
    except ValueError:
        return ["<unparsable>"] if marker in capture else []
    if not isinstance(doc, dict):
        return ["<non-object>"] if marker in capture else []
    return sorted(k for k, v in doc.items() if marker in json.dumps(v, ensure_ascii=False))


def any_capture_has(res: dict, marker: str) -> bool:
    return any(marker in c for c in res["captures"])


def _arm_public(res: dict) -> dict:
    return {
        "name": res["arm"], "exit_code": res["exit_code"], "timed_out": res["timed_out"], "elapsed_s": res["elapsed_s"],
        "request_count": res["request_count"], "ledger_row": res["ledger_row"], "key_shape": res["key_shape"],
        "reaped": res["reaped"], "port_closed": res["port_closed"], "excerpt": redact_excerpt(res["output"]),
    }


def rows_tracer(tracer: dict, traffic: dict | None) -> list[dict]:
    n = tracer["nonce"]
    root_m, txt_m = f"HIP_AGENTS_ROOT_{n}", f"HIP_AGENTS_TXT_{n}"
    arms = [_arm_public(tracer)]
    rows: list[dict] = []
    root_present = any_capture_has(tracer, root_m)
    txt_present = any_capture_has(tracer, txt_m)
    data = {"request_count": tracer["request_count"], "root_marker_present": root_present, "txt_marker_present": txt_present,
            "root_marker_fields": sorted({f for c in tracer["captures"] for f in marker_fields(c, root_m)}),
            "exit_code": tracer["exit_code"]}
    if tracer["request_count"] < 1 or not tracer["captures"]:
        verdict, reason = "BLOCKED", f"no request reached the mock (exit {tracer['exit_code']}); diagnostic: {redact_excerpt(tracer['output'], 300)}"
    elif root_present and not txt_present:
        verdict, reason = "PROVEN", "the captured request carries the repo AGENTS.md marker and not the AGENTS.txt marker (negative control in the same request)"
    elif root_present and txt_present:
        verdict, reason = "INCONCLUSIVE", "both markers present: AGENTS.txt was also read, so the negative control did not discriminate"
    else:
        verdict, reason = "REFUTED", "requests reached the mock but the AGENTS.md marker is absent from every captured request"
    rows.append(make_row("MOCK-AGENTS-ROOT", "AGENTS-MD", "Does codex 0.153.4 carry the repo-root AGENTS.md (and not AGENTS.txt) into the model request?",
                         arms, verdict, reason, data))
    if traffic is not None:
        neg_n = traffic["request_count"]
        arms2 = [_arm_public(tracer), _arm_public(traffic)]
        tdata = {"positive_request_count": tracer["request_count"], "negative_request_count": neg_n,
                 "negative_exit_code": traffic["exit_code"]}
        neg_failed = traffic["timed_out"] or traffic["exit_code"] not in (0,)
        if tracer["request_count"] >= 1 and neg_n == 0 and neg_failed:
            how_failed = "timed out (codex keeps retrying a refused connection; killed and reaped)" if traffic["timed_out"] else f"exited {traffic['exit_code']}"
            tv, tr = "PROVEN", f"tracer arm reached the mock (>=1 request) and the closed-port arm never completed ({how_failed}) with 0 mock requests: the traffic check can go RED"
        elif tracer["request_count"] < 1:
            tv, tr = "BLOCKED", "the tracer arm never reached the mock, so the traffic check has no positive pole"
        elif neg_n > 0:
            tv, tr = "INCONCLUSIVE", "the closed-port arm still produced mock requests: traffic is not tied to base_url"
        else:
            tv, tr = "INCONCLUSIVE", f"the closed-port arm did not fail (exit {traffic['exit_code']})"
        rows.append(make_row("MOCK-TRAFFIC", "MOCK-TRAFFIC", "Does the request count prove an exec reached the mock, and can it go RED?", arms2, tv, tr, tdata))
    return rows


# --------------------------------------------------------------------------- orchestration


def utc_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def run_arms(names: list[str], ledger: str) -> dict:
    codex_path, how = resolve_codex()
    if not codex_path:
        raise SystemExit("codex binary not found")
    real_home = os.environ.get("HIP_MOCK_REAL_HOME") or os.path.join(os.path.expanduser("~"), ".codex")
    before = snapshot_codex_home(real_home)
    session = utc_ts()
    root = os.path.join(tempfile.gettempdir(), "cpp-host-interop-mock", session)
    results: dict[str, dict] = {}
    blocked = None
    for name in names:
        spec = ARMS[name]
        res = run_exec(name, spec, os.path.join(root, name), ledger, codex_path, session)
        # Regla 12: one allowed alternative if codex refuses to start without credentials.
        if name in ("tracer",) and res["request_count"] == 0 and not spec.get("env_key_shape") and "ARM_RETRIED" not in res:
            alt = dict(spec, env_key_shape=True, purpose="tracer retry with env_key literal (alternative shape)")
            res_alt = run_exec(name + "-envkey", alt, os.path.join(root, name + "-envkey"), ledger, codex_path, session)
            res_alt["first_attempt_output"] = redact_excerpt(res["output"], 300)
            if res_alt["request_count"] > 0:
                res_alt["arm"] = name
                res = res_alt
            else:
                blocked = {"first": redact_excerpt(res["output"], 300), "second": redact_excerpt(res_alt["output"], 300)}
                res = res_alt
                res["arm"] = name
        results[name] = res
        if blocked:
            break
    after = snapshot_codex_home(real_home)
    changes = config_class_changes(diff_snapshots(before, after))
    rows: list[dict] = []
    if "tracer" in results:
        rows += rows_tracer(results["tracer"], results.get("traffic"))
    return {
        "schema": SCHEMA, "host": "codex", "generated": utc_ts(), "codex_resolved_by": how,
        "rows": rows, "real_home_config_class_changes": changes, "blocked_diagnostic": blocked,
        "ports_closed": all(r["port_closed"] and r["reaped"] for r in results.values()),
        "ledger": os.path.basename(ledger),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("run")
    pr.add_argument("--arms", required=True)
    pr.add_argument("--out", required=True)
    pr.add_argument("--ledger", default=DEFAULT_LEDGER)
    sub.add_parser("arms")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if args.cmd == "arms":
        for k, v in ARMS.items():
            print(f"{k}\t{v['execs']}")
        return 0
    names = [a.strip() for a in args.arms.split(",") if a.strip()]
    unknown = [n for n in names if n not in ARMS]
    if unknown:
        print(f"unknown arm(s): {unknown}", file=sys.stderr)
        return 2
    report = run_arms(names, args.ledger)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    if report["real_home_config_class_changes"]:
        print("ABORT: config-class change of the real home: " + json.dumps(report["real_home_config_class_changes"]), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
