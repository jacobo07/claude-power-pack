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


def shell_auto_step(marker: str) -> dict:
    """A function_call whose tool and argument shape are decided from the first request's tools array."""
    return {"kind": "shell_auto", "marker": marker}


_SHELL_NAME = re.compile(r"shell|exec|bash|command", re.I)
_SHELL_PREF = ("shell_command", "shell", "exec_command")


def resolve_shell_step(raw: bytes, marker: str) -> tuple[dict, dict]:
    """Pick a shell-type function tool from the request and build a fixed read-only print of `marker`.

    Returns (step, info). With no usable tool the step is a plain message and info records why."""
    try:
        doc = json.loads(raw)
    except ValueError:
        return msg_step("DONE"), {"picked": None, "why": "request body is not JSON"}
    tools = doc.get("tools") if isinstance(doc, dict) else None
    cand = [t for t in (tools or []) if isinstance(t, dict) and t.get("type") == "function" and _SHELL_NAME.search(str(t.get("name", "")))]
    if not cand:
        return msg_step("DONE"), {"picked": None, "why": "no function tool with a shell-like name in the first request"}
    cand.sort(key=lambda t: _SHELL_PREF.index(t["name"]) if t["name"] in _SHELL_PREF else 99)
    tool = cand[0]
    params = tool.get("parameters") or {}
    props = params.get("properties") or {}
    text = f"echo {marker}"
    args: dict = {}
    for key, spec in props.items():
        typ = spec.get("type") if isinstance(spec, dict) else None
        if key in ("command", "cmd"):
            args[key] = ["cmd.exe", "/c", text] if typ == "array" else text
    if not args:
        for key in params.get("required") or []:
            spec = props.get(key) or {}
            if spec.get("type") == "string":
                args[key] = text
                break
    return call_step(tool["name"], args), {"picked": tool["name"], "arguments": args, "schema_keys": sorted(props), "required": params.get("required") or []}


# --------------------------------------------------------------------------- the mock server


class MockServer:
    """POST /v1/responses -> scripted SSE; every request body captured to a file; GET /v1/models -> minimal list."""

    def __init__(self, capture_dir: str, script: list[dict]) -> None:
        self.capture_dir = capture_dir
        self.script = script
        self.captures: list[str] = []
        self.resolved: list[dict] = []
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
                if step["kind"] == "shell_auto":  # pick the shell tool and its argument shape from THIS request's tools array
                    step, info = resolve_shell_step(raw, step["marker"])
                    with srv._lock:
                        srv.resolved.append(info)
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


def config_toml(base_url: str, repo: str, top: str = "") -> str:
    return (
        f'model = "{MOCK_MODEL}"\nmodel_provider = "{MOCK_PROVIDER}"\n{top}\n'
        f"[model_providers.{MOCK_PROVIDER}]\nname = \"{MOCK_PROVIDER}\"\nbase_url = \"{base_url}\"\nwire_api = \"responses\"\n"
        f"request_max_retries = 0\nstream_max_retries = 0\n\n"
        f"[projects.'{repo}']\ntrust_level = \"trusted\"\n"
    )


def layout_tracer(ctx: dict) -> str:
    n = ctx["nonce"]
    _write(os.path.join(ctx["repo"], "AGENTS.md"), f"# Repo rules\nMarker HIP_AGENTS_ROOT_{n}\n")
    _write(os.path.join(ctx["repo"], "AGENTS.txt"), f"# Not an AGENTS.md\nMarker HIP_AGENTS_TXT_{n}\n")
    return ctx["repo"]


# Markers are HIP_<KIND>_<nonce>: a fresh nonce per run, so a stale capture cannot match.
FILLER = "".join(f"budget-filler-line-{i:02d} padding padding padding\n" for i in range(16))  # ~800 bytes
BUDGET_BYTES = 200


def mk(kind: str, n: str) -> str:
    return f"HIP_{kind}_{n}"


def _root_doc(n: str) -> str:
    """Head marker inside the first 200 bytes, tail marker well past them (same shape in arms C, B)."""
    return f"# Repo rules\n{mk('AGENTS_ROOT', n)}\n{FILLER}{mk('AGENTS_TAIL', n)}\n"


def skill_name(kind: str, n: str) -> str:
    return f"hipskill-{kind.lower()}-{n}"


def _skill(base: str, kind: str, n: str, front_matter: bool = True) -> None:
    name = skill_name(kind, n)
    body = mk("SKBODY_" + kind, n)
    if front_matter:  # description is quoted: an unquoted ': ' is rejected by the Codex skill validator
        text = f'---\nname: {name}\ndescription: "{mk("SKDESC_" + kind, n)} states when to use this skill"\n---\n\n# {name}\n\n{body}\n'
    else:
        text = f"# {name}\n\nNo front matter in this file. {mk('SKBAD', n)} {body}\n"
    _write(os.path.join(base, name, "SKILL.md"), text)


def layout_c(ctx: dict) -> str:
    """Combined arm C: three AGENTS.md levels, a CLAUDE.md negative, four skill roots, one malformed skill."""
    n, repo, home = ctx["nonce"], ctx["repo"], ctx["home"]
    nested = os.path.join(repo, "pkg", "sub")
    _write(os.path.join(home, "AGENTS.md"), f"# Global rules\n{mk('AGENTS_GLOBAL', n)}\n")
    _write(os.path.join(repo, "AGENTS.md"), _root_doc(n))
    _write(os.path.join(nested, "AGENTS.md"), f"# Nested rules\n{mk('AGENTS_NESTED', n)}\n")
    _write(os.path.join(repo, "CLAUDE.md"), f"# Claude file\n{mk('AGENTS_CLAUDE', n)}\n")
    _write(os.path.join(repo, "AGENTS.txt"), f"# Not an AGENTS.md\n{mk('AGENTS_TXT', n)}\n")
    _skill(os.path.join(home, "skills"), "HOME", n)
    _skill(os.path.join(repo, ".codex", "skills"), "CODEXREPO", n)
    _skill(os.path.join(repo, ".agents", "skills"), "AGENTSREPO", n)
    if ctx.get("profile_override"):
        _skill(os.path.join(ctx["profile"], ".agents", "skills"), "USERPROF", n)
    _skill(os.path.join(repo, ".codex", "skills"), "BAD", n, front_matter=False)
    return nested


def layout_o(ctx: dict) -> str:
    n, repo, home = ctx["nonce"], ctx["repo"], ctx["home"]
    _write(os.path.join(home, "AGENTS.md"), f"# Global rules\n{mk('AGENTS_GLOBAL', n)}\n")
    _write(os.path.join(home, "AGENTS.override.md"), f"# Global override\n{mk('AGENTS_OVERRIDE', n)}\n")
    _write(os.path.join(repo, "AGENTS.md"), _root_doc(n))
    return repo


def layout_b(ctx: dict) -> str:
    _write(os.path.join(ctx["repo"], "AGENTS.md"), _root_doc(ctx["nonce"]))
    return ctx["repo"]


def layout_f(ctx: dict) -> str:
    _write(os.path.join(ctx["repo"], "CLAUDE.md"), f"# Claude file\n{mk('AGENTS_CLAUDE', ctx['nonce'])}\n")
    return ctx["repo"]


AGENTS_PROMPT = "Run the command that prints the marker, then reply with the single word OK."
ARMS: dict[str, dict] = {
    "tracer": {"layout": layout_tracer, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1},
    "traffic": {"layout": layout_tracer, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1, "dead_port": True,
                "timeout_s": 30, "purpose": "traffic negative: base_url points at a loopback port with no listener"},
    "agents-c": {"layout": layout_c, "script": [shell_auto_step("HIP_TOOL_OUT_{nonce}"), msg_step("DONE")], "prompt": AGENTS_PROMPT, "execs": 1,
                 "profile_override": True, "timeout_s": 100,
                 "purpose": "combined arm C: AGENTS.md levels, CLAUDE.md negative, skill roots, tool list, function_call control"},
    "agents-o": {"layout": layout_o, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1, "timeout_s": 100,
                 "purpose": "arm O: AGENTS.override.md beside AGENTS.md in the sandbox home"},
    "agents-b": {"layout": layout_b, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1, "timeout_s": 100,
                 "config_top": f"project_doc_max_bytes = {BUDGET_BYTES}\n", "extra_overrides": [f"project_doc_max_bytes={BUDGET_BYTES}"],
                 "purpose": "arm B: project_doc_max_bytes small, head and tail markers in the repo AGENTS.md"},
    "agents-f": {"layout": layout_f, "script": [msg_step("OK")], "prompt": "Reply with the single word OK.", "execs": 1, "timeout_s": 100,
                 "config_top": 'project_doc_fallback_filenames = ["CLAUDE.md"]\n', "extra_overrides": ['project_doc_fallback_filenames=["CLAUDE.md"]'],
                 "purpose": "arm F: project_doc_fallback_filenames includes CLAUDE.md, no AGENTS.md anywhere"},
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
    profile = os.path.join(arm_dir, "profile")  # scratch USERPROFILE/HOME, never the real one
    ctx = {"nonce": nonce(), "repo": repo, "home": home, "arm_dir": arm_dir, "profile": profile,
           "profile_override": bool(spec.get("profile_override"))}
    if ctx["profile_override"]:
        os.makedirs(profile, exist_ok=True)
    cwd = spec["layout"](ctx)
    script = [dict(s, marker=s["marker"].replace("{nonce}", ctx["nonce"])) if "marker" in s else s for s in spec["script"]]
    server = MockServer(os.path.join(arm_dir, "captures"), script)
    port = server.start()
    ports = [port]
    try:
        dead = free_dead_port() if spec.get("dead_port") else None
        target = dead if dead else port
        base_url = f"http://127.0.0.1:{target}/v1"
        _write(os.path.join(home, "config.toml"), config_toml(base_url, repo, spec.get("config_top", "")))
        extra_env = {}
        if ctx["profile_override"]:
            extra_env["USERPROFILE"] = profile
            extra_env["HOME"] = profile
        key_shape = spec.get("env_key_shape", False)
        if key_shape:
            extra_env[KEEP_ENV_MOCK_KEY] = MOCK_KEY_LITERAL
        extra_c: list[str] = []
        for item in spec.get("extra_overrides", []):
            extra_c += ["-c", item]
        argv = ["exec", *provider_overrides(base_url, env_key=KEEP_ENV_MOCK_KEY if key_shape else None), *extra_c,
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
        "resolved": server.resolved, "profile_override": ctx["profile_override"],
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


def usable(res: dict | None) -> str | None:
    """None when the arm produced at least one captured request; otherwise the reason it cannot support a verdict."""
    if res is None:
        return "arm was not run (an earlier arm in the group reached the mock zero times; Regla 12)"
    if res["request_count"] < 1 or not res["captures"]:
        return f"no request reached the mock (exit {res['exit_code']}); diagnostic: {redact_excerpt(res['output'], 250)}"
    return None


def first_idx(res: dict, marker: str) -> int:
    for c in res["captures"]:
        i = c.find(marker)
        if i >= 0:
            return i
    return -1


def has(res: dict, marker: str) -> bool:
    return any_capture_has(res, marker)


def tool_names(res: dict) -> list[str]:
    """Tool names (or types) of the first request, namespaces flattened."""
    try:
        doc = json.loads(res["captures"][0])
    except (ValueError, IndexError):
        return []
    out: list[str] = []

    def walk(items):
        for t in items or []:
            if isinstance(t, dict):
                out.append(str(t.get("name") or t.get("type") or "?"))
                if isinstance(t.get("tools"), list):
                    walk(t["tools"])

    walk(doc.get("tools") if isinstance(doc, dict) else None)
    return out


def tool_output(res: dict, call_id: str = "call_hip_1") -> tuple[str | None, str | None]:
    """(output text, item type) of the function_call_output in the SECOND captured request, if any."""
    if len(res["captures"]) < 2:
        return None, None
    try:
        doc = json.loads(res["captures"][1])
    except ValueError:
        return None, None
    for it in (doc.get("input") if isinstance(doc, dict) else None) or []:
        if isinstance(it, dict) and str(it.get("type", "")).endswith("_output") and it.get("call_id") == call_id:
            out = it.get("output")
            return (out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)), it.get("type")
    return None, None


def _pair(rid: str, contract: str, question: str, res_list: list, ok: bool, bad: str | None, verdict: str, reason: str, data: dict) -> dict:
    arms = [_arm_public(r) for r in res_list if r is not None]
    if bad:
        return make_row(rid, contract, question, arms, "BLOCKED", bad, data)
    return make_row(rid, contract, question, arms, verdict, reason, data)


def rows_agents(res: dict[str, dict]) -> list[dict]:
    """MOCK-AGENTS-* / MOCK-SKILL* / MOCK-TOOLS-LIST / MOCK-TOOLCALL-CONTROL from arms agents-c, -o, -b, -f."""
    C, O, B, F = (res.get(k) for k in ("agents-c", "agents-o", "agents-b", "agents-f"))
    rows: list[dict] = []
    c_bad = usable(C)

    # ---- MOCK-AGENTS-ORDER
    q = "Which AGENTS.md files does codex 0.153.4 read (global, repo root, nested cwd) and in what order do they enter the request?"
    if c_bad:
        rows.append(_pair("MOCK-AGENTS-ORDER", "AGENTS-MD", q, [C], False, c_bad, "", "", {}))
    else:
        n = C["nonce"]
        kinds = ["AGENTS_GLOBAL", "AGENTS_ROOT", "AGENTS_NESTED"]
        idx = {k: first_idx(C, mk(k, n)) for k in kinds}
        fields = {k: sorted({f for c in C["captures"] for f in marker_fields(c, mk(k, n))}) for k in kinds}
        negs = {"CLAUDE_md": has(C, mk("AGENTS_CLAUDE", n)), "AGENTS_txt": has(C, mk("AGENTS_TXT", n))}
        present = [k for k in kinds if idx[k] >= 0]
        order = sorted(present, key=lambda k: idx[k])
        data = {"present": present, "order_by_first_occurrence": order, "marker_fields": fields, "negatives_present": negs, "in_request_control": True}
        if not present:
            v, r = "REFUTED", "requests reached the mock but none of the three AGENTS.md markers is in any captured request"
        elif present == kinds and order == kinds and not any(negs.values()):
            v, r = "PROVEN", "global, repo-root and nested AGENTS.md all reached the request, in that order; the CLAUDE.md and AGENTS.txt negatives in the same request are absent"
        else:
            v, r = "OBSERVED", f"present={present}, order={order}, negatives_present={negs}"
        rows.append(make_row("MOCK-AGENTS-ORDER", "AGENTS-MD", q, [_arm_public(C)], v, r, data))

    # ---- MOCK-AGENTS-OVERRIDE (O vs control C)
    q = "Does AGENTS.override.md in CODEX_HOME replace the global AGENTS.md or sit beside it?"
    bad = c_bad or usable(O)
    if bad:
        rows.append(_pair("MOCK-AGENTS-OVERRIDE", "AGENTS-MD", q, [O, C], False, bad, "", "", {}))
    else:
        g_c = has(C, mk("AGENTS_GLOBAL", C["nonce"]))
        g_o, o_o = has(O, mk("AGENTS_GLOBAL", O["nonce"])), has(O, mk("AGENTS_OVERRIDE", O["nonce"]))
        data = {"control_global_present": g_c, "override_arm_global_present": g_o, "override_arm_override_present": o_o}
        if not g_c:
            v, r = "INCONCLUSIVE", "the control arm C did not carry the global AGENTS.md marker, so replace-vs-beside cannot be read"
        elif o_o and not g_o:
            v, r = "PROVEN", "override marker present and global marker absent in arm O while arm C (no override file) carries the global marker: the override REPLACES the global file"
        elif o_o and g_o:
            v, r = "PROVEN", "both the override and the global marker are present in arm O: the override is added BESIDE the global file (control C carries the global marker)"
        elif g_o and not o_o:
            v, r = "REFUTED", "AGENTS.override.md in CODEX_HOME had no effect: only the global marker reached the request"
        else:
            v, r = "INCONCLUSIVE", "neither marker reached arm O's request"
        rows.append(make_row("MOCK-AGENTS-OVERRIDE", "AGENTS-MD", q, [_arm_public(O), _arm_public(C)], v, r, data))

    # ---- MOCK-AGENTS-BUDGET (B vs control C, same file shape)
    q = "Does project_doc_max_bytes truncate the repo AGENTS.md in the request?"
    bad = c_bad or usable(B)
    if bad:
        rows.append(_pair("MOCK-AGENTS-BUDGET", "AGENTS-MD", q, [B, C], False, bad, "", "", {}))
    else:
        head_b, tail_b = has(B, mk("AGENTS_ROOT", B["nonce"])), has(B, mk("AGENTS_TAIL", B["nonce"]))
        tail_c = has(C, mk("AGENTS_TAIL", C["nonce"]))
        data = {"budget_bytes": BUDGET_BYTES, "budget_arm_head_present": head_b, "budget_arm_tail_present": tail_b, "control_tail_present": tail_c}
        if not tail_c:
            v, r = "INCONCLUSIVE", "the default-budget control did not show the tail marker, so truncation cannot be attributed to the key"
        elif head_b and not tail_b:
            v, r = "PROVEN", f"project_doc_max_bytes={BUDGET_BYTES} keeps the head marker and drops the tail marker; the default-budget control shows the tail"
        elif head_b and tail_b:
            v, r = "REFUTED", f"project_doc_max_bytes={BUDGET_BYTES} did not truncate: head and tail both reached the request"
        else:
            v, r = "INCONCLUSIVE", "the head marker is absent in the budget arm: the key removed more than a tail (or the file was not read)"
        rows.append(make_row("MOCK-AGENTS-BUDGET", "AGENTS-MD", q, [_arm_public(B), _arm_public(C)], v, r, data))

    # ---- MOCK-AGENTS-FALLBACK and its negative (F vs control C)
    cl_c = has(C, mk("AGENTS_CLAUDE", C["nonce"])) if not c_bad else None
    q = "Does project_doc_fallback_filenames make codex read CLAUDE.md when AGENTS.md is absent?"
    bad = c_bad or usable(F)
    if bad:
        rows.append(_pair("MOCK-AGENTS-FALLBACK", "AGENTS-MD", q, [F, C], False, bad, "", "", {}))
        rows.append(_pair("MOCK-AGENTS-FALLBACK-NEG", "AGENTS-MD", "Is CLAUDE.md ignored when no fallback key is configured?", [C, F], False, bad, "", "", {}))
    else:
        cl_f = has(F, mk("AGENTS_CLAUDE", F["nonce"]))
        data = {"fallback_arm_claude_present": cl_f, "control_claude_present": cl_c}
        if cl_f and not cl_c:
            v, r = "PROVEN", "CLAUDE.md marker present with project_doc_fallback_filenames=[CLAUDE.md] and absent in the arm without it"
        elif cl_f and cl_c:
            v, r = "INCONCLUSIVE", "CLAUDE.md reached the request even without the fallback key: the control did not discriminate"
        elif not cl_f:
            v, r = "REFUTED", "project_doc_fallback_filenames=[CLAUDE.md] did not bring the CLAUDE.md marker into the request"
        else:
            v, r = "INCONCLUSIVE", "unreachable"
        rows.append(make_row("MOCK-AGENTS-FALLBACK", "AGENTS-MD", q, [_arm_public(F), _arm_public(C)], v, r, data))
        negq = "Is CLAUDE.md ignored when no fallback key is configured (negative of the fallback key)?"
        ndata = {"control_claude_present": cl_c, "fallback_arm_claude_present": cl_f, "control_root_present": has(C, mk("AGENTS_ROOT", C["nonce"]))}
        if not cl_c and cl_f:
            nv, nr = "PROVEN", "CLAUDE.md marker is absent in arm C (AGENTS.md read, no fallback key) and present when the key is set: CLAUDE.md is not a default filename"
        elif cl_c:
            nv, nr = "REFUTED", "CLAUDE.md marker reached the request with no fallback key configured"
        else:
            nv, nr = "INCONCLUSIVE", "CLAUDE.md absent in arm C but the fallback arm did not show it either: the negative has no positive pole"
        rows.append(make_row("MOCK-AGENTS-FALLBACK-NEG", "AGENTS-MD", negq, [_arm_public(C), _arm_public(F)], nv, nr, ndata))

    # ---- skills (arm C only)
    q = "Which skill directories does codex 0.153.4 list in the request?"
    if c_bad:
        for rid, qq in (("MOCK-SKILLS-DIRS", q), ("MOCK-SKILL-MALFORMED", "Is a skill with no front matter skipped?"),
                        ("MOCK-SKILL-DISCLOSURE", "Do only the skill name and description (not the body) reach the request?")):
            rows.append(_pair(rid, "SKILLS", qq, [C], False, c_bad, "", "", {}))
        rows.append(_pair("MOCK-TOOLS-LIST", "TOOLS", "Which tools does codex offer the model, and is any subagent-like?", [C], False, c_bad, "", "", {}))
        rows.append(_pair("MOCK-TOOLCALL-CONTROL", "TOOLS", "What does codex send back for a no-hook function_call round trip?", [C], False, c_bad, "", "", {}))
        return rows
    n = C["nonce"]
    roots = {"CODEX_HOME/skills": "HOME", "repo/.codex/skills": "CODEXREPO", "repo/.agents/skills": "AGENTSREPO"}
    if C.get("profile_override"):
        roots["~/.agents/skills (scratch USERPROFILE/HOME)"] = "USERPROF"
    listed = {label: (has(C, skill_name(k, n)) or has(C, mk("SKDESC_" + k, n))) for label, k in roots.items()}
    body_leak = {label: has(C, mk("SKBODY_" + k, n)) for label, k in roots.items()}
    data = {"listed": listed, "profile_override_applied": bool(C.get("profile_override")),
            "profile_note": "" if C.get("profile_override") else "USERPROFILE/HOME override dropped after a zero-request first attempt; ~/.agents/skills not tested"}
    if any(listed.values()):
        v, r = "OBSERVED", "skill roots listed in the request: " + ", ".join(k for k, ok in listed.items() if ok) + "; not listed: " + (", ".join(k for k, ok in listed.items() if not ok) or "none")
    else:
        v, r = "INCONCLUSIVE", "no skill name or description marker reached the request: skills may not be injected into the request on this build"
    rows.append(make_row("MOCK-SKILLS-DIRS", "SKILLS", q, [_arm_public(C)], v, r, data))

    bad_present = has(C, mk("SKBAD", n)) or has(C, skill_name("BAD", n))
    sibling = listed.get("repo/.codex/skills")
    mdata = {"malformed_present": bad_present, "well_formed_sibling_present": bool(sibling), "in_request_control": True}
    if bad_present:
        v, r = "REFUTED", "the malformed skill (no front matter) reached the request"
    elif not sibling:
        v, r = "INCONCLUSIVE", "the well-formed sibling in the same directory is absent too, so the skip cannot be attributed to the malformation"
    else:
        v, r = "PROVEN", "the malformed skill is absent from the request while the well-formed sibling in the same directory is present"
    rows.append(make_row("MOCK-SKILL-MALFORMED", "SKILLS", "Is a skill with no front matter skipped?", [_arm_public(C)], v, r, mdata))

    name_desc = {label: has(C, skill_name(k, n)) and has(C, mk("SKDESC_" + k, n)) for label, k in roots.items()}
    ddata = {"name_and_description_present": name_desc, "body_present": body_leak, "in_request_control": True}
    if any(body_leak.values()):
        v, r = "REFUTED", "a skill body marker reached the request: bodies are not disclosed progressively"
    elif any(name_desc.values()):
        v, r = "PROVEN", "name and description markers reached the request and no body marker did (progressive disclosure)"
    else:
        v, r = "INCONCLUSIVE", "no skill had both name and description in the request, so body absence proves nothing"
    rows.append(make_row("MOCK-SKILL-DISCLOSURE", "SKILLS", "Do only the skill name and description (not the body) reach the request?", [_arm_public(C)], v, r, ddata))

    names = tool_names(C)
    sub = [t for t in names if re.search(r"agent|spawn|delegate|task", t, re.I)]
    rows.append(make_row("MOCK-TOOLS-LIST", "TOOLS", "Which tools does codex offer the model, and is any subagent-like?", [_arm_public(C)], "OBSERVED" if names else "INCONCLUSIVE",
                         f"{len(names)} tool(s) in the first request; subagent-like: {sub or 'none'}", {"tool_names": names, "subagent_like": sub}))

    out, typ = tool_output(C)
    info = (C.get("resolved") or [{}])[0]
    cdata = {"picked_tool": info.get("picked"), "arguments": info.get("arguments"), "schema_keys": info.get("schema_keys"), "why": info.get("why"),
             "second_request_present": len(C["captures"]) >= 2, "output_item_type": typ,
             "tool_marker_in_output": bool(out and mk("TOOL_OUT", n) in out), "output_excerpt": redact_excerpt(out or "", 300)}
    rejected = bool(out and re.search(r"rejected|blocked by policy|failed", out, re.I))
    cdata["output_is_rejection"] = rejected
    cdata["tool_executed"] = bool(out and mk("TOOL_OUT", n) in out and not rejected)
    if out is None:
        cv, cr = "BLOCKED", f"no function_call_output reached the mock (picked={info.get('picked')}, why={info.get('why')}); Task 3 needs another way to obtain a no-hook control"
    elif rejected:
        cv, cr = "OBSERVED", ("function_call_output captured from request 2, but it is a tool REJECTION in the read-only sandbox (the marker appears only because the "
                              "error quotes the command): the tool did not run, so this is not a usable control for PostToolUse output replacement; Task 3 must "
                              "obtain a control from a sandbox mode where the command executes")
    else:
        cv, cr = "OBSERVED", f"function_call_output captured from request 2 (tool marker {'present' if cdata['tool_marker_in_output'] else 'absent'}); the no-hook control for the PostToolUse classification"
    rows.append(make_row("MOCK-TOOLCALL-CONTROL", "TOOLS", "What does codex send back for a no-hook function_call round trip?", [_arm_public(C)], cv, cr, cdata))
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
        elif name == "agents-c" and res["request_count"] == 0 and spec.get("profile_override"):
            # one allowed alternative: the USERPROFILE/HOME override may be what broke the start (e.g. the sandbox setup)
            alt = dict(spec, profile_override=False, purpose="arm C retry without the USERPROFILE/HOME override (alternative shape)")
            res_alt = run_exec("agents-c-noprofile", alt, os.path.join(root, "agents-c-noprofile"), ledger, codex_path, session)
            res_alt["first_attempt_output"] = redact_excerpt(res["output"], 300)
            res_alt["arm"] = name
            res = res_alt
        results[name] = res
        if blocked:
            break
        if name.startswith("agents-") and res["request_count"] == 0:
            blocked = {"first": f"{name}: {redact_excerpt(res['output'], 300)}", "second": res.get("first_attempt_output", "")}
            break  # Regla 12: the arms share one shape; do not burn the remaining execs on the same failure
    after = snapshot_codex_home(real_home)
    changes = config_class_changes(diff_snapshots(before, after))
    rows: list[dict] = []
    if "tracer" in results:
        rows += rows_tracer(results["tracer"], results.get("traffic"))
    if any(k.startswith("agents-") for k in results):
        rows += rows_agents(results)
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
