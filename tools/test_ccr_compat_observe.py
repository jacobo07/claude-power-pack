#!/usr/bin/env python3
"""Done-gate for tools/ccr_compat_observe.py (host-interop Phase 1, plan 01-02).

Run from the repo root:

    python tools/test_ccr_compat_observe.py [--only GATE[,GATE...]]

Exit 0 = every selected gate is OK. Exit 1 = a gate FAILED or could not be
measured (UNMEASURED is not a pass: a missing node or claude must surface as a
non-zero exit, and the EVIDENCE then records it as BLOCKED).

The policy verdict must come from policy.ts itself, executed by node. The
single-authority gate proves that from both poles: a scratch policy.ts whose
COMPAT holds a sentinel version must flip the verdict for the sentinel, and a
Python reimplementation of the rule (the mutant) must be caught by the same
contract. Nothing here edits a file under ~/.claude or mods/: every rewrite is
made on a scratch copy under %TEMP%.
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

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import ccr_compat_observe as ccr  # noqa: E402

SENTINEL = "9.9.9-hip-sentinel"
TOOL = os.path.join(REPO, "tools", "ccr_compat_observe.py")

PASSES: list[str] = []
FAILS: list[str] = []
UNMEASURED: list[str] = []


def _ok(gate: str, evidence: str) -> None:
    PASSES.append(gate)
    print(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    FAILS.append(gate)
    print(f"  FAIL {gate}: {diagnostic}")


def _unmeasured(gate: str, why: str) -> None:
    UNMEASURED.append(gate)
    print(f"  UNMEASURED {gate}: {why}")


def _sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _real_members() -> list[str]:
    """COMPAT members of the active policy, read by regex for the MUTANT only."""
    text = open(ccr.ACTIVE_POLICY, encoding="utf-8").read()
    line = re.search(r"(?m)^export const COMPAT = \[(.*)\]\s*$", text)
    return re.findall(r"'([^']*)'", line.group(1)) if line else []


def _scratch_policy(tmp: str, name: str, members: list[str] | None) -> str:
    """A scratch copy of the active policy.ts. members=None keeps it verbatim."""
    text = open(ccr.ACTIVE_POLICY, encoding="utf-8").read()
    if members is not None:
        body = ", ".join(repr(m) for m in members)
        text, n = re.subn(r"(?m)^export const COMPAT = .*$", f"export const COMPAT = [{body}]", text)
        if n != 1:
            raise RuntimeError(f"expected exactly one COMPAT line, rewrote {n}")
    d = tempfile.mkdtemp(prefix=name + "-", dir=tmp)
    path = os.path.join(d, "policy.ts")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return path


# ---------------------------------------------------------------- contracts

def single_authority_failures(fn, tmp: str, host_version: str) -> list[str]:
    """Contract: the verdict follows the FILE it is given. Returns the violations."""
    modified = _scratch_policy(tmp, "sentinel", [SENTINEL])
    plain = _scratch_policy(tmp, "plain", None)
    first = _real_members()[0]
    out: list[str] = []

    a = fn(modified, SENTINEL)
    if not (a.get("verdict") == "OBSERVED" and a.get("compatible") is True and a.get("status") is None):
        out.append(f"sentinel copy, sentinel version: want compatible true / status null, got {_brief(a)}")
    b = fn(modified, host_version)
    if b.get("compatible") is not False:
        out.append(f"sentinel copy, host version {host_version}: want compatible false, got {_brief(b)}")
    c = fn(plain, SENTINEL)
    if c.get("compatible") is not False:
        out.append(f"unmodified copy, sentinel version: want compatible false, got {_brief(c)}")
    d = fn(plain, first)
    if d.get("compatible") is not True:
        out.append(f"unmodified copy, first real member {first}: want compatible true, got {_brief(d)}")
    return out


def _brief(r: dict) -> str:
    return json.dumps({k: r.get(k) for k in ("verdict", "compatible", "status", "shadowed", "reason")}, default=str)


def _mutant_policy_verdict(path: str, version: str) -> dict:
    """A Python copy of the rule: right for the real file, blind to the file it is handed."""
    compatible = version in _real_members()
    return {"verdict": "OBSERVED", "compatible": compatible,
            "status": None if compatible else f"CCR SHADOW: host {version} not in COMPAT", "shadowed": not compatible}


# -------------------------------------------------------------------- gates

def gate_single_authority() -> None:
    gate = "V-CCRO-SINGLE-AUTHORITY"
    if ccr.node_version_info() is None:
        return _unmeasured(gate, "node not found or too old; policy.ts cannot be evaluated")
    before = {p: _sha256_file(p) for p in (ccr.ACTIVE_POLICY, ccr.WORKTREE_POLICY)}
    host = ccr.claude_version() or "2.1.330"
    tmp = tempfile.mkdtemp(prefix="ccro-test-")
    try:
        real = single_authority_failures(ccr.policy_verdict, tmp, host)
        mutant = single_authority_failures(_mutant_policy_verdict, tmp, host)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    after = {p: _sha256_file(p) for p in (ccr.ACTIVE_POLICY, ccr.WORKTREE_POLICY)}
    if real:
        return _fail(gate, "policy_verdict does not follow the file: " + "; ".join(real))
    if not mutant:
        return _fail(gate, "the Python-copy mutant passed the single-authority contract, so the contract cannot tell a file-sourced verdict from a copied rule")
    if before != after:
        return _fail(gate, "a source policy.ts changed during the gate; rewrites must stay on scratch copies")
    _ok(gate, f"sentinel flips true/false on the scratch copy, unmodified copy gives the opposite; Python-copy mutant caught ({len(mutant)} violations); source policy.ts hashes unchanged")


def _git() -> str | None:
    # Git for Windows first: an MSYS git on PATH does not apply this clone's core.autocrlf and reports
    # every CRLF checkout file as modified (measured: 6582 false entries), which is a wrong oracle.
    cand = r"C:\Program Files\Git\cmd\git.exe"
    return cand if os.path.exists(cand) else shutil.which("git")


def gate_tracer() -> None:
    gate = "V-CCRO-TRACER"
    if ccr.node_version_info() is None:
        return _unmeasured(gate, "node not found or too old")
    tmp = tempfile.mkdtemp(prefix="ccro-test-")
    try:
        out = os.path.join(tmp, "report.json")
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, TOOL, "--out", out], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=300, env=env)
        if proc.returncode != 0 or not os.path.exists(out):
            return _fail(gate, f"CLI exit {proc.returncode}: {(proc.stdout + proc.stderr)[-400:]}")
        report = json.load(open(out, encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rows = {r["id"]: r for r in report.get("rows", [])}
    want = ("CCR-HOST-VERSION", "CCR-PURE-HOST", "CCR-PURE-CONTROL-MEMBER", "CCR-PURE-CONTROL-EMPTY")
    missing = [w for w in want if w not in rows]
    if missing:
        return _fail(gate, f"rows missing: {missing}")
    if report.get("schema") != ccr.SCHEMA:
        return _fail(gate, f"schema {report.get('schema')!r} != {ccr.SCHEMA!r}")
    member, empty = rows["CCR-PURE-CONTROL-MEMBER"]["data"], rows["CCR-PURE-CONTROL-EMPTY"]["data"]
    if member.get("compatible") is not True or member.get("shadowed") is not False:
        return _fail(gate, f"COMPAT-member control: want compatible true / shadowed false, got {member.get('compatible')}/{member.get('shadowed')}")
    if empty.get("compatible") is not False:
        return _fail(gate, f"empty-string control: want compatible false, got {empty.get('compatible')}")
    host = rows["CCR-PURE-HOST"]["data"]
    need = ("compatible", "status", "shadowed", "effective", "node_version", "policy_sha256", "policy_path")
    absent = [k for k in need if k not in host]
    if absent:
        return _fail(gate, f"CCR-PURE-HOST lacks {absent}")
    if not str(host["policy_path"]).endswith(".claude/ccr/active/hooks/policy.ts"):
        return _fail(gate, f"CCR-PURE-HOST evaluated {host['policy_path']!r}, not the active release policy")
    if host["policy_sha256"] != _sha256_file(ccr.ACTIVE_POLICY):
        return _fail(gate, "CCR-PURE-HOST policy_sha256 is not the sha256 of the active policy.ts")
    git = _git()
    if git is None:
        return _unmeasured(gate, "git not found; cannot confirm mods/ is untouched")
    st = subprocess.run([git, "-C", REPO, "status", "--porcelain", "--", "mods/"], capture_output=True, text=True)
    if st.stdout.strip():
        return _fail(gate, f"mods/ is dirty: {st.stdout.strip()[:200]}")
    _ok(gate, f"4 rows; host {rows['CCR-HOST-VERSION']['data'].get('version')} compatible={host['compatible']} shadowed={host['shadowed']} on node {host['node_version']}; "
              f"member control true, empty control false; policy sha {host['policy_sha256'][:12]}; mods/ clean")


GATES = {
    "V-CCRO-SINGLE-AUTHORITY": gate_single_authority,
    "V-CCRO-TRACER": gate_tracer,
}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma-separated gate names")
    args = ap.parse_args(argv)
    chosen = [g.strip() for g in args.only.split(",") if g.strip()] or list(GATES)
    unknown = [g for g in chosen if g not in GATES]
    if unknown:
        print(f"unknown gate(s): {unknown}; known: {list(GATES)}")
        return 2
    for g in chosen:
        GATES[g]()
    print(f"\n{len(PASSES)} OK, {len(FAILS)} FAIL, {len(UNMEASURED)} UNMEASURED")
    return 0 if not FAILS and not UNMEASURED else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
