#!/usr/bin/env python3
"""Observe which CCR mode the installed Claude Code runs on this host (host-interop Phase 1, plan 01-02).

    python tools/ccr_compat_observe.py --out PATH

policy.ts is the single authority for the compatibility rule. This tool never
re-implements it: it copies a policy.ts into a scratch dir, checks the copy's
sha256 against the source, and lets node import the COPY and answer. If node is
missing or too old, or strip-types rejects the file, the verdict is BLOCKED.
There is no Python fallback that computes the policy.

Read-only against ~/.claude. The only claude subcommand ever spawned is
`claude --version`. Node imports a scratch copy, never the file in place.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCHEMA = "ccr-compat-observe/1"

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
CLAUDE_DIR = os.path.join(HOME, ".claude")
CCR_DIR = os.path.join(CLAUDE_DIR, "ccr")
ACTIVE_POLICY = os.path.join(CCR_DIR, "active", "hooks", "policy.ts")
WORKTREE_POLICY = os.path.join(REPO, "mods", "cpp-cognitive-runtime", "hooks", "policy.ts")
FALLBACK_CLAUDE = os.path.join(HOME, ".local", "bin", "claude.exe")
FALLBACK_NODE = r"C:\Program Files\nodejs\node.exe"

MIN_NODE = (22, 6)
SUBPROCESS_TIMEOUT_S = 30
STRIP_FLAG = "--experimental-strip-types"
TRANSFORM_FLAG = "--experimental-transform-types"

_VERSION_RE = re.compile(r"(?<![\d.])(\d+\.\d+\.\d+)(?![\d.])")
_NODE_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)")

# Runs inside node. The module URL and the version arrive as process arguments,
# never interpolated into this text. Every value printed comes from policy.ts.
_NODE_SCRIPT = """
const [url, version] = process.argv.slice(1);
const m = await import(url);
const compatible = m.COMPAT.includes(version);
const cs = m.compatStatus(version, compatible, m.DEFAULT_MODES);
const effective = m.effectiveModes(m.DEFAULT_MODES, compatible, false);
console.log(JSON.stringify({ compatible, status: cs.status, shadowed: cs.shadowed, effective, compat: m.COMPAT }));
"""


# ------------------------------------------------------------------ helpers

def tokenise(text: str) -> str:
    """Replace the home directory with ~ and normalise slashes, so reports carry no user path."""
    home = HOME.replace("\\", "/")
    out = str(text).replace("\\", "/")
    return re.sub(re.escape(home), "~", out, flags=re.IGNORECASE)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_row(row_id: str, verdict: str, reason: str, data: dict | None = None) -> dict:
    return {"id": row_id, "verdict": verdict, "reason": reason, "data": data or {}}


def _run(cmd: list[str], cwd: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=SUBPROCESS_TIMEOUT_S, cwd=cwd, env=env, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None


# ------------------------------------------------------------- host version

def find_claude() -> str | None:
    return shutil.which("claude") or (FALLBACK_CLAUDE if os.path.exists(FALLBACK_CLAUDE) else None)


def claude_version() -> str | None:
    """Dotted triple from `claude --version`, or None. Never spawns another claude subcommand."""
    exe = find_claude()
    if exe is None:
        return None
    proc = _run([exe, "--version"])
    if proc is None or proc.returncode != 0:
        return None
    m = _VERSION_RE.search(proc.stdout or "")
    return m.group(1) if m else None


# --------------------------------------------------------------------- node

def find_node() -> str | None:
    return shutil.which("node") or (FALLBACK_NODE if os.path.exists(FALLBACK_NODE) else None)


def node_version_info() -> tuple[str, tuple[int, int, int]] | None:
    """(node path, version triple) when node is present AND new enough for strip-types, else None."""
    exe = find_node()
    if exe is None:
        return None
    proc = _run([exe, "--version"])
    if proc is None or proc.returncode != 0:
        return None
    m = _NODE_RE.match((proc.stdout or "").strip())
    if not m:
        return None
    triple = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return (exe, triple) if triple[:2] >= MIN_NODE else None


def _node_env() -> dict:
    env = dict(os.environ)
    env.pop("NODE_OPTIONS", None)
    return env


def _node_eval(node: str, flag: str, url: str, version: str, cwd: str) -> subprocess.CompletedProcess | None:
    cmd = [node, flag, "--input-type=module", "-e", _NODE_SCRIPT, "--", url, version]
    return _run(cmd, cwd=cwd, env=_node_env())


def policy_verdict(policy_path: str, version: str) -> dict:
    """Verdict for `version` computed by policy.ts itself, executed by node on a hashed scratch copy.

    Returns verdict OBSERVED with compatible/status/shadowed/effective/compat, or BLOCKED with a reason.
    """
    result: dict = {"verdict": "BLOCKED", "policy_path": tokenise(policy_path), "version": version, "reason": ""}
    try:
        src = Path(policy_path).read_bytes()
    except OSError as exc:
        result["reason"] = f"cannot read policy file: {exc.__class__.__name__}"
        return result
    src_sha = hashlib.sha256(src).hexdigest()
    result["policy_sha256"] = src_sha
    info = node_version_info()
    if info is None:
        result["reason"] = f"node missing or older than {MIN_NODE[0]}.{MIN_NODE[1]} (strip-types unavailable); no Python fallback computes the policy"
        return result
    node, triple = info
    result["node_version"] = "v" + ".".join(map(str, triple))

    scratch = tempfile.mkdtemp(prefix="ccro-")
    try:
        copy = os.path.join(scratch, "policy.ts")
        with open(copy, "wb") as fh:
            fh.write(src)
        if sha256_file(copy) != src_sha:
            result["reason"] = "scratch copy sha256 differs from the source; refusing to evaluate"
            return result
        url = Path(copy).as_uri()
        flag_used = STRIP_FLAG
        proc = _node_eval(node, flag_used, url, version, scratch)
        if proc is not None and proc.returncode != 0:
            flag_used = TRANSFORM_FLAG  # one retry with the other flag, then BLOCKED (Regla 12)
            proc = _node_eval(node, flag_used, url, version, scratch)
        result["flag"] = flag_used
        if proc is None:
            result["reason"] = "node timed out or could not be spawned"
            return result
        if proc.returncode != 0:
            result["reason"] = "node failed to evaluate policy.ts: " + tokenise((proc.stderr or "").strip())[-400:]
            return result
        lines = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()]
        try:
            got = json.loads(lines[-1])
        except (IndexError, ValueError):
            result["reason"] = "node printed no JSON verdict: " + tokenise((proc.stdout or "") + (proc.stderr or ""))[-300:]
            return result
        for key in ("compatible", "status", "shadowed", "effective", "compat"):
            if key not in got:
                result["reason"] = f"node verdict lacks {key}"
                return result
        result.update({k: got[k] for k in ("compatible", "status", "shadowed", "effective", "compat")})
        result["verdict"] = "OBSERVED"
        result["reason"] = f"computed by policy.ts under node {result['node_version']} ({flag_used})"
        return result
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


# ------------------------------------------------------------------- report

def build_rows() -> list[dict]:
    rows: list[dict] = []
    version = claude_version()
    exe = find_claude()
    if version is None:
        rows.append(make_row("CCR-HOST-VERSION", "UNMEASURED", "claude --version gave no dotted triple", {"version": None}))
    else:
        rows.append(make_row("CCR-HOST-VERSION", "OBSERVED", "claude --version", {"version": version}))

    active = policy_verdict(ACTIVE_POLICY, version) if version else None
    if active is None:
        rows.append(make_row("CCR-PURE-HOST", "UNMEASURED", "no host version to evaluate", {}))
    else:
        rows.append(make_row("CCR-PURE-HOST", active["verdict"], active["reason"],
                             {**active, "governing": True, "why_governing": "the host loads ~/.claude/ccr/active (register.ts stateDir branch)"}))

    compat = (active or {}).get("compat") or []
    if compat:
        member = policy_verdict(ACTIVE_POLICY, compat[0])
        ok = member["verdict"] == "OBSERVED" and member.get("compatible") is True and member.get("shadowed") is False
        rows.append(make_row("CCR-PURE-CONTROL-MEMBER", "OBSERVED" if ok else "CONTRADICTED",
                             "first COMPAT member must be compatible and not shadowed", member))
    else:
        rows.append(make_row("CCR-PURE-CONTROL-MEMBER", "UNMEASURED", "no COMPAT list came back from node", {}))
    empty = policy_verdict(ACTIVE_POLICY, "")
    ok = empty["verdict"] == "OBSERVED" and empty.get("compatible") is False
    rows.append(make_row("CCR-PURE-CONTROL-EMPTY", "OBSERVED" if ok else "CONTRADICTED",
                         "the empty version must be incompatible", empty))
    return rows, exe


def write_report(rows: list[dict], path: str, claude_path: str | None = None) -> None:
    report = {
        "schema": SCHEMA,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claude_path": tokenise(claude_path) if claude_path else None,
        "rows": rows,
    }
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, help="where to write the JSON report")
    args = ap.parse_args(argv)
    rows, exe = build_rows()
    write_report(rows, args.out, exe)
    for r in rows:
        print(f"{r['verdict']:12} {r['id']}: {r['reason']}")
    blocked = [r["id"] for r in rows if r["verdict"] in ("BLOCKED", "UNMEASURED", "CONTRADICTED")]
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
