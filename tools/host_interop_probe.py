#!/usr/bin/env python3
"""Codex static contract probe (HOST-INTEROP Phase 1, plan 01-01).

Answers, from the installed Codex binary itself and without a single model run,
which contracts the host exposes (CLI surface, config keys, MCP config shape,
features, plugin and doctor surfaces, shipped skill format, binary literals,
rollout token-event shape). Each answer is a ROW whose verdict was decided by
ARMS that disagree: a positive arm and a negative control. Agreeing arms are
INCONCLUSIVE, never PROVEN.

    python tools/host_interop_probe.py --host codex --out report.json
    python tools/host_interop_probe.py --host codex --only-row HIP-MCP-CONFIG --out r.json

Safety model (each point has a V-HIP-* gate in tools/test_host_interop_probe.py):

* ALLOWLIST: refuse_model_reaching() accepts only known introspection argv forms.
  Anything else (exec and its alias, resume, review, login, logout, apply, cloud,
  a bare prompt, future subcommands) is refused before a process exists.
* GUARD: the real ~/.codex is snapshotted before and after. A config-class change
  aborts with exit 3. Files named auth*, *credential*, *token* are os.stat-ed only,
  never opened.
* REDACTION: every excerpt that reaches a report passes redact_for_log plus an
  e-mail scrub, is tokenised for local paths and is at most 400 characters.

Exit codes: 0 report written; 2 bad arguments; 3 config-class change of the real home.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from modules.secret_firewall.redactor import redact_for_log  # noqa: E402

SCHEMA = "host-interop-probe/1"
ACCEPTED_HOSTS = ("codex",)
VERDICTS = ("PROVEN", "REFUTED", "INCONCLUSIVE", "OBSERVED", "BLOCKED")

# Names reused from modules/gsd_x/goal/providers/codex.py (one account, one set of names).
BIN_ENV = "CODEX_BIN"
HOME_ENV = "CODEX_HOME"
DEFAULT_CODEX_PATH = r"C:\Users\User\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe"

EXCERPT_LIMIT = 400
MAX_HASH_BYTES = 5 * 1024 * 1024
MAX_WALK_FILES = 50000
DEFAULT_TIMEOUT_S = 60
KILL_DRAIN_S = 10
CONFIG_TOP_FILES = {"config.toml", "agents.md", "agents.override.md", "hooks.json"}
CONFIG_DIRS = {"skills", "agents", "rules", "prompts"}

PROBE_ROOT: str | None = None  # set by main(); run_codex() accepts an explicit probe_root too


class ModelReachingRefused(ValueError):
    """Raised before a process exists when an argv is not on the allowlist."""


# --------------------------------------------------------------------------- paths and redaction

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PATH_ALIAS_WARNING = re.compile(r"^WARNING: proceeding, even though we could not create PATH aliases.*$", re.M)


def _path_regex(path: str):
    parts = [p for p in re.split(r"[\\/]+", path) if p]
    if not parts:
        return None
    body = r"[\\/]+".join(re.escape(p) for p in parts)
    return re.compile(body + r"(?![A-Za-z0-9_~-])", re.IGNORECASE)


def tokenise_paths(text: str) -> str:
    """Rewrite the %TEMP% and user-profile prefixes (any separator style) to literal tokens."""
    out = text or ""
    for path, token in ((tempfile.gettempdir(), "%TEMP%"), (os.path.expanduser("~"), "~")):
        rx = _path_regex(path)
        if rx is not None:
            out = rx.sub(lambda _m, t=token: t, out)
    return out


def redact_excerpt(text: str, limit: int = EXCERPT_LIMIT) -> str:
    """Path tokens, then redact_for_log, then an e-mail scrub, then a hard length bound."""
    t = tokenise_paths(text or "")
    t = redact_for_log(t, max_len=max(len(t) + 16, limit))
    t = _EMAIL_RE.sub("[REDACTED:email]", t)
    return t[:limit]


def _clean_output(text: str) -> str:
    """Elide one known, path-only noise line so the evidence fits the excerpt bound."""
    return _PATH_ALIAS_WARNING.sub("[path-alias warning elided]", text or "")


def _under(path: str, root: str | None) -> bool:
    if not root:
        return False
    try:
        p = os.path.normcase(os.path.realpath(path))
        r = os.path.normcase(os.path.realpath(root))
        return p != r and os.path.commonpath([p, r]) == r
    except ValueError:
        return False


# --------------------------------------------------------------------------- real-home snapshot guard


def _is_secret_name(name: str) -> bool:
    low = name.lower()
    return low.startswith("auth") or "credential" in low or "token" in low


def _stat_entry(path: str, klass: str, secret: bool = False) -> dict:
    st = os.stat(path)
    e = {"kind": "stat", "class": klass, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    if secret:
        e["secret"] = True
    return e


def _hash_entry(path: str) -> dict:
    h = hashlib.sha256()
    size = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            h.update(chunk)
    return {"kind": "file", "class": "config", "size": size, "sha256": h.hexdigest()}


def _config_file_entry(path: str, name: str) -> dict:
    # The name is checked BEFORE any read: a secret-named file is never opened.
    if _is_secret_name(name):
        return _stat_entry(path, "config", secret=True)
    if os.stat(path).st_size > MAX_HASH_BYTES:
        return _stat_entry(path, "config")
    return _hash_entry(path)


def _aggregate_dir(path: str) -> dict:
    count = 0
    newest = 0
    truncated = False
    stack = [path]
    while stack and not truncated:
        cur = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            continue
        with it:
            for de in it:
                try:
                    if de.is_dir(follow_symlinks=False):
                        stack.append(de.path)
                        continue
                    count += 1
                    newest = max(newest, de.stat(follow_symlinks=False).st_mtime_ns)
                except OSError:
                    continue
                if count >= MAX_WALK_FILES:
                    truncated = True
                    break
    return {"kind": "dir", "class": "volatile", "count": count, "newest_mtime_ns": newest, "truncated": truncated}


def snapshot_codex_home(home: str) -> dict:
    """Map relative path -> entry. Config-class files are hashed; everything else is stat/aggregate only."""
    snap: dict[str, dict] = {}
    if not os.path.isdir(home):
        return snap
    for de in sorted(os.scandir(home), key=lambda d: d.name):
        name = de.name
        low = name.lower()
        try:
            is_dir = de.is_dir(follow_symlinks=False)
            if not is_dir:
                if _is_secret_name(name):
                    snap[name] = _stat_entry(de.path, "volatile", secret=True)
                elif low in CONFIG_TOP_FILES:
                    snap[name] = _config_file_entry(de.path, name)
                else:
                    snap[name] = _stat_entry(de.path, "volatile")
            elif low in CONFIG_DIRS:
                for dirpath, dirs, files in os.walk(de.path):
                    dirs.sort()
                    for fname in sorted(files):
                        full = os.path.join(dirpath, fname)
                        rel = os.path.relpath(full, home).replace(os.sep, "/")
                        snap[rel] = _config_file_entry(full, fname)
            else:
                snap[name + "/"] = _aggregate_dir(de.path)
        except OSError as exc:
            snap[name] = {"kind": "error", "class": "volatile", "error": type(exc).__name__}
    return snap


def diff_snapshots(a: dict, b: dict) -> dict:
    def tag(path: str, entry: dict) -> dict:
        return {"path": path, "class": entry.get("class", "volatile")}

    return {
        "added": [tag(k, b[k]) for k in sorted(b.keys() - a.keys())],
        "removed": [tag(k, a[k]) for k in sorted(a.keys() - b.keys())],
        "changed": [tag(k, b[k]) for k in sorted(a.keys() & b.keys()) if a[k] != b[k]],
    }


def config_class_changes(diff: dict) -> list[dict]:
    out = []
    for change in ("added", "removed", "changed"):
        for e in diff[change]:
            if e["class"] == "config":
                out.append({"path": e["path"], "change": change})
    return out


def volatile_class_changes(diff: dict) -> list[dict]:
    out = []
    for change in ("added", "removed", "changed"):
        for e in diff[change]:
            if e["class"] != "config":
                out.append({"path": e["path"], "change": change})
    return out


# --------------------------------------------------------------------------- allowlist


_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
_SERVER_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
_OVERRIDE_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_ARG_RE = re.compile(r"^[A-Za-z0-9_./=:-]{1,80}$")
HELP_FLAGS = ("--help", "-h")
MAX_HELP_DEPTH = 3
FAKE_COMMAND_PREFIX = "hip-"
DOCTOR_FLAGS = {"--summary", "--no-color", "--json"}


def _strip_overrides(argv: list[str]) -> list[str]:
    i = 0
    while i < len(argv) and argv[i] in ("-c", "--config"):
        if i + 1 >= len(argv) or "=" not in argv[i + 1]:
            raise ModelReachingRefused(f"override without key=value: {argv[i:i + 2]}")
        if not _OVERRIDE_KEY_RE.match(argv[i + 1].split("=", 1)[0]):
            raise ModelReachingRefused(f"override key not a dotted name: {argv[i + 1]!r}")
        i += 2
    return argv[i:]


def refuse_model_reaching(argv: list[str], codex_home: str | None, probe_root: str | None) -> None:
    """Allow ONLY known introspection forms; raise ModelReachingRefused for everything else."""
    if not argv:
        raise ModelReachingRefused("empty argv")
    rest = _strip_overrides(list(argv))
    if not rest:
        raise ModelReachingRefused("only overrides, no command")
    sandbox = _under(codex_home or "", probe_root)

    if rest in (["--version"], ["-V"]):
        return
    if rest[-1] in HELP_FLAGS:
        path = rest[:-1]
        if len(path) <= MAX_HELP_DEPTH and all(_NAME_RE.match(t) for t in path):
            return
        raise ModelReachingRefused(f"help form carries a non-subcommand token or is too deep: {rest}")
    if rest == ["features", "list"]:
        return
    if rest[:2] == ["mcp", "list"] and rest[2:] in ([], ["--json"]):
        return
    if rest[:2] == ["mcp", "get"] and len(rest) in (3, 4) and _SERVER_RE.match(rest[2]) and rest[3:] in ([], ["--json"]):
        return

    # Everything below may write config or files, so it needs a sandbox home under the probe root.
    if not sandbox:
        raise ModelReachingRefused(f"not an allowed read-only form for a non-sandbox home: {rest}")
    if rest[0] == "doctor" and len(set(rest[1:])) == len(rest[1:]) and set(rest[1:]) <= DOCTOR_FLAGS:
        return
    if len(rest) == 3 and rest[:2] == ["mcp", "remove"] and _SERVER_RE.match(rest[2]):
        return
    if (
        len(rest) >= 5
        and rest[:2] == ["mcp", "add"]
        and _SERVER_RE.match(rest[2])
        and rest[3] == "--"
        and rest[4].startswith(FAKE_COMMAND_PREFIX)
        and all(_ARG_RE.match(a) for a in rest[4:])
    ):
        return
    if (
        rest[:2] == ["app-server", "generate-json-schema"]
        and len(rest) in (4, 5)
        and rest[2] in ("--out", "-o")
        and _under(rest[3], probe_root)
        and rest[4:] in ([], ["--experimental"])
    ):
        return
    raise ModelReachingRefused(f"not on the allowlist: {rest}")


# --------------------------------------------------------------------------- running codex


def resolve_codex() -> tuple[str | None, str]:
    env = os.environ.get(BIN_ENV)
    if env and os.path.isfile(env):
        return env, BIN_ENV
    if os.path.isfile(DEFAULT_CODEX_PATH):
        return DEFAULT_CODEX_PATH, "default-install-path"
    found = shutil.which("codex")
    if found:
        return found, "PATH"
    return None, "not-found"


def _scrub_name(name: str) -> bool:
    u = name.upper()
    if u == HOME_ENV:
        return False
    return u.startswith("OPENAI_") or u.startswith("CODEX_") or u.endswith("_API_KEY") or u.endswith("_TOKEN")


def scrubbed_env(codex_home: str) -> dict:
    env = {k: v for k, v in os.environ.items() if not _scrub_name(k)}
    env[HOME_ENV] = codex_home
    return env


def _kill_tree(pid: int) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, check=False)


def run_codex(
    argv: list[str],
    codex_home: str,
    timeout: float = DEFAULT_TIMEOUT_S,
    *,
    probe_root: str | None = None,
    codex_path: str | None = None,
) -> dict:
    """Spawn codex for an allowlisted argv. Refusal happens BEFORE any process exists."""
    refuse_model_reaching(argv, codex_home, probe_root if probe_root is not None else PROBE_ROOT)
    path = codex_path or resolve_codex()[0]
    if not path:
        return {"exit_code": None, "elapsed_s": 0.0, "output": "", "timed_out": False, "error": "codex binary not found"}
    started = time.monotonic()
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.Popen(
            [path, *argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=scrubbed_env(codex_home), creationflags=flags,
        )
    except OSError as exc:
        return {"exit_code": None, "elapsed_s": 0.0, "output": "", "timed_out": False, "error": f"spawn failed: {exc}"}
    timed_out = False
    try:
        raw, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_tree(proc.pid)
        try:
            raw, _ = proc.communicate(timeout=KILL_DRAIN_S)
        except subprocess.TimeoutExpired:
            proc.kill()
            raw = b""
    return {
        "exit_code": None if timed_out else proc.returncode,
        "elapsed_s": round(time.monotonic() - started, 2),
        "output": (raw or b"").decode("utf-8", errors="replace"),
        "timed_out": timed_out,
        "error": None,
    }


# --------------------------------------------------------------------------- discrimination


def _errored(arm: dict) -> bool:
    return bool(arm.get("error")) or bool(arm.get("timed_out"))


def discriminate(positive: dict, negative, matcher, control: dict | None = None) -> tuple[str, str]:
    """Decide a verdict from arms that must disagree. matcher(arm) -> bool.

    PROVEN needs a positive that matches and every negative that does not.
    """
    negs = list(negative) if isinstance(negative, (list, tuple)) else [negative]
    labelled = [("positive", positive)] + [(f"negative[{i}]", n) for i, n in enumerate(negs)]
    if control is not None:
        labelled.append(("control", control))
    for label, arm in labelled:
        if _errored(arm):
            return "BLOCKED", f"{label} arm errored or timed out ({arm.get('error') or 'timeout'}); no verdict from a failed arm"
    if control is not None and not matcher(control):
        return "BLOCKED", "control arm did not match: the instrument is broken, so no arm can be trusted"
    pos = bool(matcher(positive))
    neg = any(bool(matcher(n)) for n in negs)
    if pos and not neg:
        return "PROVEN", "positive arm matched and every negative arm did not: the arms disagree"
    if pos and neg:
        return "INCONCLUSIVE", "positive and negative arms agree (both match), so the arms did not discriminate"
    if not pos and not neg:
        if control is not None:
            return "REFUTED", "neither positive nor negative arm matched while the control matched: the claimed effect is absent"
        return "INCONCLUSIVE", "neither arm matched and there is no control, so absence cannot be told from a blind probe"
    return "INCONCLUSIVE", "inverted arms: the negative arm matched and the positive did not"


# --------------------------------------------------------------------------- probe context and rows


class Ctx:
    """Shared state for the rows: where the sandbox is, which arms hit the real home."""

    def __init__(self, sandbox_root: str, real_home: str, codex_path: str | None) -> None:
        self.sandbox_root = sandbox_root
        self.real_home = real_home
        self.codex_path = codex_path
        self.used_real = False
        self.top_help: tuple[dict, list[str]] | None = None
        self._homes = 0

    def new_home(self, label: str, config_text: str | None = None) -> str:
        self._homes += 1
        home = os.path.join(self.sandbox_root, "homes", f"{self._homes:02d}-{label}")
        os.makedirs(home, exist_ok=True)
        if config_text is not None:
            with open(os.path.join(home, "config.toml"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(config_text)
        return home

    def run(self, name: str, argv: list[str], home: str, timeout: float = DEFAULT_TIMEOUT_S) -> dict:
        kind = "sandbox" if _under(home, self.sandbox_root) else "real"
        if kind == "real":
            self.used_real = True
        res = run_codex(argv, home, timeout, probe_root=self.sandbox_root, codex_path=self.codex_path)
        res = dict(res)
        res["output"] = _clean_output(res["output"])
        res.update({"name": name, "argv": list(argv), "home_kind": kind})
        return res


def _public_arm(arm: dict) -> dict:
    return {
        "name": arm["name"],
        "argv": [redact_excerpt(a, 200) for a in arm["argv"]],
        "home_kind": arm["home_kind"],
        "exit_code": arm.get("exit_code"),
        "elapsed_s": arm.get("elapsed_s"),
        "excerpt": redact_excerpt(arm.get("output", "") or arm.get("error") or ""),
    }


def make_row(row_id: str, contract: str, question: str, arms: list[dict], verdict: str, reason: str, data: dict | None = None) -> dict:
    assert verdict in VERDICTS, verdict
    row = {
        "id": row_id, "contract": contract, "question": question,
        "arms": arms, "verdict": verdict, "reason": reason,
    }
    if data is not None:
        row["data"] = data
    return row


_MCP_FIXTURE = '[mcp_servers.hipprobe]\ncommand = "hip-nonexistent"\n'
_MCP_MISSPELLED = '[mcp_serverz.hipprobe]\ncommand = "hip-nonexistent"\n'


def _lists_hipprobe(arm: dict) -> bool:
    return arm.get("exit_code") == 0 and re.search(r"\bhipprobe\b", arm.get("output", "")) is not None


def row_mcp_config(ctx: Ctx) -> list[dict]:
    """Tracer: MCP-CONFIG and CODEX-HOME from the same three sandbox arms."""
    pos = ctx.run("sandbox-declares-mcp_servers.hipprobe", ["mcp", "list"], ctx.new_home("mcp-declared", _MCP_FIXTURE))
    neg_empty = ctx.run("sandbox-empty-home", ["mcp", "list"], ctx.new_home("mcp-empty"))
    neg_typo = ctx.run("sandbox-misspelled-mcp_serverz-table", ["mcp", "list"], ctx.new_home("mcp-typo", _MCP_MISSPELLED))
    verdict, reason = discriminate(pos, [neg_empty, neg_typo], _lists_hipprobe)
    arms = [_public_arm(a) for a in (pos, neg_empty, neg_typo)]
    mcp = make_row(
        "HIP-MCP-CONFIG", "MCP-CONFIG",
        "Does a [mcp_servers.<name>] table in config.toml make `codex mcp list` show the server, and does a misspelled table not?",
        arms, verdict, reason,
    )
    home_reason = (
        "the same three arms differ only by which CODEX_HOME they point at, and only the home whose config.toml declares "
        "the server lists it; so CODEX_HOME selects the config root. " + reason
        if verdict == "PROVEN" else reason
    )
    home = make_row(
        "HIP-CODEX-HOME", "CODEX-HOME",
        "Does the CODEX_HOME environment variable select the config root that codex reads?",
        [dict(a) for a in arms], verdict, home_reason,
    )
    return [mcp, home]


# ----- Task 2: CLI introspection rows -------------------------------------------------------

_VERSION_RE = re.compile(r"\bcodex-cli\s+(\d+\.\d+\.\d+)\b")
_CMD_LINE_RE = re.compile(r"^  ([a-z][a-z0-9-]*)(\s.*)?$")
_FEATURE_RE = re.compile(r"^(\S+)\s{2,}(.+?)\s{2,}(true|false)\s*$")
_CHECK_RE = re.compile(r"^\s+([✓⚠✗○])\s+([A-Za-z][\w-]*)\s")
_TABLE_KEY_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=")
_TABLE_HDR_RE = re.compile(r"^\s*\[+([^\]]+)\]+\s*$")
HELP_WALK_MAX_CALLS = 60
SCHEMA_KEYWORDS = ("hook", "skill", "agent", "mcp", "plugin")
SCHEMA_FILE_LIMIT_BYTES = 40 * 1024 * 1024


def parse_subcommands(text: str) -> list[str]:
    """Subcommand names from the Commands: section of clap-style help; [] for anything else."""
    out: list[str] = []
    in_cmds = False
    for line in (text or "").splitlines():
        if line.strip() == "Commands:":
            in_cmds = True
            continue
        if in_cmds:
            if not line.strip():
                break
            m = _CMD_LINE_RE.match(line)
            if m and m.group(1) != "help":
                out.append(m.group(1))
    return out


def parse_features(text: str) -> list[dict]:
    out = []
    for line in (text or "").splitlines():
        m = _FEATURE_RE.match(line.rstrip())
        if m:
            out.append({"name": m.group(1), "stage": m.group(2), "enabled": m.group(3) == "true"})
    return out


def feature_state(arm: dict, name: str):
    for f in parse_features(arm.get("output", "")):
        if f["name"] == name:
            return f["enabled"]
    return None


def toml_shape(text: str) -> list[str]:
    """Table headers and key NAMES of a TOML text. Values never leave this function."""
    out: list[str] = []
    table = ""
    for line in (text or "").splitlines():
        h = _TABLE_HDR_RE.match(line)
        if h:
            table = h.group(1).strip()
            out.append(f"table:{table}")
            continue
        k = _TABLE_KEY_RE.match(line)
        if k:
            out.append(f"key:{table + '.' if table else ''}{k.group(1)}")
    return out


def _read_text(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def _top_subcommands(ctx: Ctx) -> tuple[dict, list[str]]:
    if ctx.top_help is None:
        arm = ctx.run("top-level --help", ["--help"], ctx.new_home("help"))
        ctx.top_help = (arm, parse_subcommands(arm["output"]) if arm.get("exit_code") == 0 else [])
    return ctx.top_help


def row_version(ctx: Ctx) -> list[dict]:
    arm = ctx.run("sandbox --version", ["--version"], ctx.new_home("version"))
    m = _VERSION_RE.search(arm["output"])
    if arm.get("exit_code") == 0 and m:
        verdict, reason = "OBSERVED", "version parsed from `codex --version`; state reported, not compared"
    else:
        verdict, reason = "INCONCLUSIVE", "`codex --version` output did not carry a dotted codex-cli version"
    return [make_row("HIP-VERSION", "VERSION", "Which codex-cli version is installed?", [_public_arm(arm)], verdict, reason,
                     {"version": m.group(1) if m else None})]


def _is_real_help(arm: dict) -> bool:
    return arm.get("exit_code") == 0 and "list" in parse_subcommands(arm.get("output", ""))


def row_help_tree(ctx: Ctx) -> list[dict]:
    home = ctx.new_home("help-tree")
    top_arm, top_subs = _top_subcommands(ctx)
    tree: dict[str, list[str]] = {}
    queue = [()]
    calls = 0
    unvisited: list[str] = []
    while queue:
        path = queue.pop(0)
        if calls >= HELP_WALK_MAX_CALLS:
            unvisited.append(" ".join(path))
            continue
        arm = ctx.run("help " + (" ".join(path) or "(top)"), [*path, "--help"], home)
        calls += 1
        subs = parse_subcommands(arm["output"]) if arm.get("exit_code") == 0 else []
        tree[" ".join(path) or "(top)"] = subs
        if len(path) < MAX_HELP_DEPTH:
            queue.extend(path + (s,) for s in subs)
    paths = sorted({(k if k != "(top)" else "") + (" " if k != "(top)" else "") + s for k, subs in tree.items() for s in subs})
    bogus = "hipbogus" + os.urandom(4).hex()
    pos = ctx.run("mcp --help (real subcommand)", ["mcp", "--help"], home)
    neg = ctx.run("mcp <bogus subcommand> --help (negative control)", ["mcp", bogus, "--help"], home)
    verdict, reason = discriminate(pos, neg, _is_real_help)
    if verdict == "PROVEN" and not top_subs:
        verdict, reason = "BLOCKED", "the top-level help listed no subcommands, so the walk has no subjects"
    data = {"paths": paths, "invocations": calls, "bound_hit": bool(unvisited), "unvisited": unvisited,
            "bogus_control_exit_code": neg.get("exit_code")}
    return [make_row("HIP-HELP-TREE", "CLI-SURFACE",
                     "Which subcommand paths does the help tree expose, and can the parser tell a real subcommand from noise?",
                     [_public_arm(a) for a in (top_arm, pos, neg)], verdict, reason, data)]


def row_features(ctx: Ctx) -> list[dict]:
    arm = ctx.run("real-home features list", ["features", "list"], ctx.real_home)
    feats = parse_features(arm["output"])
    if arm.get("exit_code") == 0 and feats:
        verdict, reason = "OBSERVED", f"{len(feats)} feature rows parsed (name, stage, enabled) from the real home"
    else:
        verdict, reason = "INCONCLUSIVE", "`features list` gave no parsable rows"
    return [make_row("HIP-FEATURES", "FEATURES", "Which feature flags does this codex expose, and in what state?",
                     [_public_arm(arm)], verdict, reason, {"features": feats})]


def row_features_override(ctx: Ctx) -> list[dict]:
    home = ctx.new_home("features-override")
    pos = ctx.run("-c features.hooks=false", ["-c", "features.hooks=false", "features", "list"], home)
    neg = ctx.run("no override", ["features", "list"], home)
    verdict, reason = discriminate(pos, neg, lambda a: feature_state(a, "hooks") is False)
    with_ov, without_ov = feature_state(pos, "hooks"), feature_state(neg, "hooks")
    reason += f" (positive arm: hooks={with_ov} with the override; negative arm: hooks={without_ov} without)"
    return [make_row("HIP-FEATURES-OVERRIDE", "CONFIG-OVERRIDE",
                     "Does a -c features.<name>=false override reach the feature table?",
                     [_public_arm(pos), _public_arm(neg)], verdict, reason,
                     {"hooks_with_override": with_ov, "hooks_without_override": without_ov})]


def row_config_override(ctx: Ctx) -> list[dict]:
    home = ctx.new_home("config-override")
    pos = ctx.run("-c mcp_servers.hipovr.command", ["-c", 'mcp_servers.hipovr.command="hip-x"', "mcp", "list"], home)
    neg = ctx.run("-c mcp_serverz (misspelled root key)", ["-c", 'mcp_serverz.hipovr.command="hip-x"', "mcp", "list"], home)
    verdict, reason = discriminate(pos, neg, lambda a: a.get("exit_code") == 0 and re.search(r"\bhipovr\b", a["output"]) is not None)
    return [make_row("HIP-CONFIG-OVERRIDE", "CONFIG-OVERRIDE",
                     "Does a -c override of a nested config table reach the config that `mcp list` reads?",
                     [_public_arm(pos), _public_arm(neg)], verdict, reason)]


def parse_mcp_names(text: str) -> list[str]:
    names: list[str] = []
    seen_header = False
    for line in (text or "").splitlines():
        if line.startswith("Name "):
            seen_header = True
            continue
        if seen_header and line.strip():
            names.append(line.split()[0])
    return names


def row_mcp_real_home(ctx: Ctx) -> list[dict]:
    arm = ctx.run("real-home mcp list", ["mcp", "list"], ctx.real_home)
    if arm.get("exit_code") == 0:
        names = parse_mcp_names(arm["output"])
        verdict, reason = "OBSERVED", f"{len(names)} MCP server name(s) in the real home (names only)"
    else:
        names, verdict, reason = [], "INCONCLUSIVE", "`mcp list` failed on the real home"
    return [make_row("HIP-MCP-REAL-HOME", "MCP-CONFIG", "Which MCP servers does the real home declare?",
                     [_public_arm(arm)], verdict, reason, {"server_names": names})]


def row_mcp_add_shape(ctx: Ctx) -> list[dict]:
    home = ctx.new_home("mcp-add")
    cfg = os.path.join(home, "config.toml")
    add = ctx.run("sandbox mcp add (stdio, fake command)", ["mcp", "add", "hipadd", "--", "hip-nonexistent", "--flag"], home)
    after_add = toml_shape(_read_text(cfg))
    add["output"] += "\n[config.toml shape after add]\n" + "\n".join(after_add)
    rem = ctx.run("sandbox mcp remove", ["mcp", "remove", "hipadd"], home)
    after_rem = toml_shape(_read_text(cfg))
    rem["output"] += "\n[config.toml shape after remove]\n" + "\n".join(after_rem)
    verdict, reason = discriminate(
        add, rem, lambda a: a.get("exit_code") == 0 and "table:mcp_servers.hipadd" in a["output"].splitlines())
    return [make_row("HIP-MCP-ADD-SHAPE", "MCP-CONFIG",
                     "What config.toml shape does `codex mcp add` write for a stdio server, and does `mcp remove` undo it?",
                     [_public_arm(add), _public_arm(rem)], verdict, reason,
                     {"shape_after_add": after_add, "shape_after_remove": after_rem})]


def row_plugin_help(ctx: Ctx) -> list[dict]:
    top_arm, top_subs = _top_subcommands(ctx)
    if "plugin" not in top_subs:
        verdict = "REFUTED" if top_subs else "BLOCKED"
        reason = ("no `plugin` subcommand in the top-level help, which lists " + str(len(top_subs)) + " subcommands (the listing works)"
                  if top_subs else "the top-level help listing could not be parsed, so absence cannot be judged")
        return [make_row("HIP-PLUGIN-HELP", "PLUGIN-SURFACE", "Does codex expose a plugin subcommand?",
                         [_public_arm(top_arm)], verdict, reason)]
    home = ctx.new_home("plugin-help")
    plug = ctx.run("plugin --help", ["plugin", "--help"], home)
    market = ctx.run("plugin marketplace --help", ["plugin", "marketplace", "--help"], home)
    ok = plug.get("exit_code") == 0
    return [make_row("HIP-PLUGIN-HELP", "PLUGIN-SURFACE", "Which plugin subcommands does codex expose?",
                     [_public_arm(plug), _public_arm(market)],
                     "OBSERVED" if ok else "INCONCLUSIVE",
                     "plugin help parsed; state reported, not compared" if ok else "`plugin --help` failed",
                     {"plugin_subcommands": parse_subcommands(plug["output"]),
                      "marketplace_subcommands": parse_subcommands(market["output"])})]


def row_doctor_sandbox(ctx: Ctx) -> list[dict]:
    top_arm, top_subs = _top_subcommands(ctx)
    if "doctor" not in top_subs:
        verdict = "REFUTED" if top_subs else "BLOCKED"
        reason = ("no `doctor` subcommand in the top-level help, which lists " + str(len(top_subs)) + " subcommands (the listing works)"
                  if top_subs else "the top-level help listing could not be parsed, so absence cannot be judged")
        return [make_row("HIP-DOCTOR-SANDBOX", "DOCTOR-SURFACE", "Does codex expose a doctor subcommand?",
                         [_public_arm(top_arm)], verdict, reason)]
    # Sandbox home ONLY, and the child env has no API keys or tokens: doctor sees no credentials.
    arm = ctx.run("sandbox doctor --summary", ["doctor", "--summary", "--no-color"], ctx.new_home("doctor"), timeout=90)
    checks = [{"status": {"✓": "ok", "⚠": "warn", "✗": "fail", "○": "off"}[m.group(1)], "name": m.group(2)}
              for m in (_CHECK_RE.match(line) for line in arm["output"].splitlines()) if m]
    if arm.get("timed_out") or arm.get("error"):
        verdict, reason = "BLOCKED", "doctor did not complete in the sandbox home"
    elif checks:
        verdict, reason = "OBSERVED", f"{len(checks)} check rows parsed (status and name only) from a sandbox-home run"
    else:
        verdict, reason = "INCONCLUSIVE", "doctor output carried no parsable check rows"
    return [make_row("HIP-DOCTOR-SANDBOX", "DOCTOR-SURFACE",
                     "Which checks does `codex doctor` run (sandbox home only, never the real home)?",
                     [_public_arm(arm)], verdict, reason, {"checks": checks})]


def collect_methods(node, out: set) -> None:
    """Walk a JSON-Schema document for `method` properties and collect their literal names."""
    if isinstance(node, dict):
        prop = node.get("properties")
        if isinstance(prop, dict) and isinstance(prop.get("method"), dict):
            m = prop["method"]
            for v in (m.get("enum") or []) + ([m["const"]] if "const" in m else []):
                if isinstance(v, str):
                    out.add(v)
        for v in node.values():
            collect_methods(v, out)
    elif isinstance(node, list):
        for v in node:
            collect_methods(v, out)


def row_appserver_schema(ctx: Ctx) -> list[dict]:
    home = ctx.new_home("schema")
    out_dir = os.path.join(ctx.sandbox_root, "app-server-schema")
    os.makedirs(out_dir, exist_ok=True)
    arm = ctx.run("sandbox app-server generate-json-schema", ["app-server", "generate-json-schema", "--out", out_dir], home, timeout=120)
    methods: set[str] = set()
    files = 0
    skipped = 0
    for dirpath, _dirs, names in os.walk(out_dir):
        for n in names:
            if not n.lower().endswith(".json"):
                continue
            p = os.path.join(dirpath, n)
            if os.path.getsize(p) > SCHEMA_FILE_LIMIT_BYTES:
                skipped += 1
                continue
            files += 1
            try:
                with open(p, encoding="utf-8") as fh:
                    collect_methods(json.load(fh), methods)
            except (OSError, ValueError):
                skipped += 1
    names_sorted = sorted(methods)
    mentions = {kw: [m for m in names_sorted if kw in m.lower()] for kw in SCHEMA_KEYWORDS}
    if arm.get("exit_code") == 0 and names_sorted:
        verdict, reason = "OBSERVED", f"{len(names_sorted)} JSON-RPC method names read from {files} schema file(s); names only"
    else:
        verdict, reason = "BLOCKED", "schema generation failed or yielded no method names"
    return [make_row("HIP-APPSERVER-SCHEMA", "APP-SERVER-PROTOCOL",
                     "Which JSON-RPC methods does the app-server protocol define, and do any concern hooks, skills, agents, MCP or plugins?",
                     [_public_arm(arm)], verdict, reason,
                     {"method_names": names_sorted, "keyword_hits": mentions, "files_read": files, "files_skipped": skipped})]


# Ordered row table: (ids produced, function). Later tasks append rows here.
ROWS: list[tuple[tuple[str, ...], object]] = [
    (("HIP-MCP-CONFIG", "HIP-CODEX-HOME"), row_mcp_config),
    (("HIP-VERSION",), row_version),
    (("HIP-HELP-TREE",), row_help_tree),
    (("HIP-FEATURES",), row_features),
    (("HIP-FEATURES-OVERRIDE",), row_features_override),
    (("HIP-CONFIG-OVERRIDE",), row_config_override),
    (("HIP-MCP-REAL-HOME",), row_mcp_real_home),
    (("HIP-MCP-ADD-SHAPE",), row_mcp_add_shape),
    (("HIP-PLUGIN-HELP",), row_plugin_help),
    (("HIP-DOCTOR-SANDBOX",), row_doctor_sandbox),
    (("HIP-APPSERVER-SCHEMA",), row_appserver_schema),
]


def all_row_ids() -> list[str]:
    return [rid for ids, _fn in ROWS for rid in ids]


# --------------------------------------------------------------------------- report


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_report(rows: list[dict], path: str, *, meta: dict | None = None) -> None:
    doc = {"schema": SCHEMA, "host": "codex"}
    doc.update(meta or {})
    doc["rows"] = rows
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def _guard_row(diff: dict, snap_after: dict) -> dict:
    cfg = config_class_changes(diff)
    vol = volatile_class_changes(diff)
    auth = snap_after.get("auth.json")
    data = {
        "config_class_changes": len(cfg),
        "volatile_class_changes": len(vol),
        "auth_json": None if auth is None else {"present": True, "hashed": "sha256" in auth, "opened": False},
    }
    if cfg:
        return make_row(
            "HIP-GUARD", "PROBE-SAFETY", "Did the probe change a config-class file of the real ~/.codex?", [],
            "BLOCKED", f"config-class change of the real home: {cfg}; the run was aborted", data,
        )
    note = ""
    if vol:
        note = " Volatile-class changes were seen (a concurrent writer, such as a live Codex session, is possible)."
    return make_row(
        "HIP-GUARD", "PROBE-SAFETY", "Did the probe change a config-class file of the real ~/.codex?", [],
        "OBSERVED", "no config-class change between the before and after snapshots." + note, data,
    )


def _diff_block(diff: dict) -> dict:
    def tok(items):
        return [{"path": redact_excerpt(i["path"], 200), "change": i["change"]} for i in items]

    return {"config_class": tok(config_class_changes(diff)), "volatile_class": tok(volatile_class_changes(diff))}


def run_probe(only_rows: set[str] | None, out_path: str, sandbox_root: str) -> int:
    global PROBE_ROOT
    os.makedirs(sandbox_root, exist_ok=True)
    PROBE_ROOT = sandbox_root
    codex_path, source = resolve_codex()
    real_home = os.path.join(os.path.expanduser("~"), ".codex")
    ctx = Ctx(sandbox_root, real_home, codex_path)
    baseline = snapshot_codex_home(real_home)
    rows: list[dict] = []
    aborted = False
    for ids, fn in ROWS:
        if only_rows is not None and not (set(ids) & only_rows):
            continue
        ctx.used_real = False
        rows.extend(fn(ctx))
        if ctx.used_real:
            mid = snapshot_codex_home(real_home)
            if config_class_changes(diff_snapshots(baseline, mid)):
                aborted = True
                break
    after = snapshot_codex_home(real_home)
    diff = diff_snapshots(baseline, after)
    guard = _guard_row(diff, after)
    rows.insert(0, guard)
    meta = {
        "codex_path": redact_excerpt(codex_path or "", 200),
        "codex_path_source": source,
        "generated_at": _utc_now(),
        "sandbox_root": redact_excerpt(sandbox_root, 200),
        "real_home_diff": _diff_block(diff),
    }
    write_report(rows, out_path, meta=meta)
    if aborted or guard["verdict"] == "BLOCKED":
        print("HIP-GUARD: config-class change of the real ~/.codex; report written, exit 3", file=sys.stderr)
        return 3
    print(f"wrote {out_path} ({len(rows)} rows)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Codex static contract probe (no model runs).")
    ap.add_argument("--host", default="codex", choices=ACCEPTED_HOSTS, help="host to probe (accepted: codex)")
    ap.add_argument("--out", default="host-interop-probe-codex.json", help="report path")
    ap.add_argument("--only-row", default=None, help="comma list of row ids")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ap.add_argument("--sandbox-root", default=os.path.join(tempfile.gettempdir(), "cpp-host-interop-probe", stamp))
    args = ap.parse_args(argv)
    only = None
    if args.only_row:
        only = {r.strip() for r in args.only_row.split(",") if r.strip()}
        unknown = only - set(all_row_ids())
        if unknown:
            print(f"unknown row id(s) {sorted(unknown)}; known: {all_row_ids()}", file=sys.stderr)
            return 2
    return run_probe(only, args.out, args.sandbox_root)


if __name__ == "__main__":
    sys.exit(main())
