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


PHASE_DIR = os.path.join(REPO, ".planning", "workstreams", "host-interop", "phases", "01-spec-and-host-contract-probe-p0")
REPORT_PATH = os.path.join(PHASE_DIR, "01-probe-ccr.json")


def _write(tmp: str, name: str, text: str) -> str:
    d = tempfile.mkdtemp(prefix=name + "-", dir=tmp)
    path = os.path.join(d, "policy.ts")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return path


def compat_parse_failures(reader, tmp: str) -> list[str]:
    """Contract for the COMPAT reader: None on any doubt, [] only for a real empty array."""
    out: list[str] = []
    real = reader(ccr.ACTIVE_POLICY)
    if not real or real != _real_members():
        out.append(f"active policy: want {_real_members()}, got {real}")
    empty = reader(_write(tmp, "empty", "export const COMPAT = []\nexport const X = 1\n"))
    if empty != []:
        out.append(f"empty array: want [], got {empty!r}")
    cases = {
        "unterminated bracket": ("export const COMPAT = ['2.1.1', '2.1.2'\nexport const X = 1\n", None),
        "no declaration": ("export const OTHER = ['2.1.1']\n", None),
        "two declarations": ("export const COMPAT = ['2.1.1']\nexport const COMPAT = ['2.1.2']\n", None),
        "non-string member": ("export const COMPAT = ['2.1.1', 4]\n", None),
        "double quotes": ('export const COMPAT = ["2.1.1", "2.1.2"]\n', ["2.1.1", "2.1.2"]),
        "trailing comma": ("export const COMPAT = ['2.1.1',]\n", ["2.1.1"]),
        "crlf line ending": ("export const COMPAT = ['2.1.1']\r\nexport const X = 1\r\n", ["2.1.1"]),
    }
    for label, (text, want) in cases.items():
        got = reader(_write(tmp, "case", text))
        if got != want:
            out.append(f"{label}: want {want!r}, got {got!r}")
    return out


def _mutant_read_compat(path: str):
    """Collapses 'cannot parse' into 'empty list': the exact confusion the contract exists to catch."""
    return ccr.read_compat(path) or []


def gate_compat_parse() -> None:
    gate = "V-CCRO-COMPAT-PARSE"
    tmp = tempfile.mkdtemp(prefix="ccro-test-")
    try:
        real = compat_parse_failures(ccr.read_compat, tmp)
        mutant = compat_parse_failures(_mutant_read_compat, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if real:
        return _fail(gate, "read_compat violates its contract: " + "; ".join(real))
    if not mutant:
        return _fail(gate, "the mutant that returns [] on malformed input passed, so None vs [] is not actually asserted")
    note = "node parity not measured (node unavailable)"
    if ccr.node_version_info() is not None:
        node_compat = ccr.policy_verdict(ccr.ACTIVE_POLICY, "0.0.0").get("compat")
        if node_compat != ccr.read_compat(ccr.ACTIVE_POLICY):
            return _fail(gate, f"parser and node disagree on the active COMPAT: parser {ccr.read_compat(ccr.ACTIVE_POLICY)}, node {node_compat}")
        note = f"parser equals node's own COMPAT ({len(node_compat)} members)"
    _ok(gate, f"9 parse cases hold, None and [] are distinct, empty-on-malformed mutant caught ({len(mutant)} violations); {note}")


def _line(**kw) -> str:
    return json.dumps(kw, separators=(",", ":")) + "\n"


EFF_SHADOW = {"main": "shadow", "subagent": "shadow", "unit": "shadow", "project": "shadow"}


def _fixture(tmp: str, with_compat: bool = True, old_second: bool = False) -> str:
    state = tempfile.mkdtemp(prefix="state-", dir=tmp)
    repo = os.path.join(state, "receipts", "repo-one")
    os.makedirs(repo)
    f1 = os.path.join(repo, "a.jsonl")
    with open(f1, "w", encoding="utf-8") as fh:
        fh.write(_line(ts=1, sid="SID-SECRET-1", ev="start", version="2.1.330", compatible=False, effective=EFF_SHADOW,
                       releaseId="0.1.0-aaaaaaaa", repoKey="REPOKEY-SECRET-1", release="C:/Users/someone/release-path"))
        fh.write(_line(ts=2, sid="SID-SECRET-1", ev="tools", n=3))
        if with_compat:
            fh.write(_line(ts=3, sid="SID-SECRET-1", ev="compat", verdict="SHADOW", version="2.1.330", compat=["2.1.318"], status="CCR SHADOW"))
    f2 = os.path.join(repo, "b.jsonl")
    with open(f2, "w", encoding="utf-8") as fh:
        fh.write(_line(ts=4, sid="SID-SECRET-2", ev="start", version="2.1.318", compatible=True,
                       effective={"main": "shadow", "subagent": "enforce", "unit": "enforce", "project": "shadow"}, releaseId="0.1.0-aaaaaaaa"))
        fh.write('{"ts":5,"sid":"SID-SECRET-2","ev":"start","version":"2.1.330"\n')  # truncated: corrupt
    if old_second:
        old = 1_000_000_000  # year 2001, far outside any window
        os.utime(f2, (old, old))
    return state


def receipts_failures(agg_fn, classify_fn, tmp: str) -> list[str]:
    out: list[str] = []
    agg = agg_fn(_fixture(tmp))
    if agg["corrupt_lines"] != 1:
        out.append(f"corrupt lines: want 1, got {agg['corrupt_lines']}")
    for ver, want in (("2.1.330", "SHADOW_OBSERVED"), ("2.1.318", "COMPATIBLE_OBSERVED"), ("2.1.999", "UNVERIFIED")):
        got = classify_fn(agg, ver)
        if got != want:
            out.append(f"{ver}: want {want}, got {got}")
    no_compat = agg_fn(_fixture(tmp, with_compat=False))
    got = classify_fn(no_compat, "2.1.330")
    if got != "INCONSISTENT":
        out.append(f"2.1.330 without a compat receipt: want INCONSISTENT, got {got}")
    windowed = agg_fn(_fixture(tmp, old_second=True))
    got = classify_fn(windowed, "2.1.318")
    if got != "UNVERIFIED":
        out.append(f"2.1.318 in a file outside the window: want UNVERIFIED, got {got}")
    capped = agg_fn(_fixture(tmp), max_files=1)
    if capped["files_scanned"] != 1:
        out.append(f"max_files=1 scanned {capped['files_scanned']} files")
    blob = json.dumps(agg)
    for leaked in ("SID-SECRET", "REPOKEY-SECRET", "release-path", '"sid"', '"repoKey"', "someone"):
        if leaked in blob:
            out.append(f"aggregate leaks {leaked!r}")
    return out


def _mutant_classify(aggregate: dict, host_version):
    """Trusts compatible=false starts alone and ignores whether the compat receipt exists."""
    b = (aggregate.get("by_version") or {}).get(host_version or "")
    if not b or b["starts"] < 1:
        return "UNVERIFIED"
    if b["compatible_false"] >= 1:
        return "SHADOW_OBSERVED"
    return "COMPATIBLE_OBSERVED"


def gate_receipts() -> None:
    gate = "V-CCRO-RECEIPTS"
    tmp = tempfile.mkdtemp(prefix="ccro-test-")
    try:
        real = receipts_failures(ccr.aggregate_receipts, ccr.classify_mode, tmp)
        mutant = receipts_failures(ccr.aggregate_receipts, _mutant_classify, tmp)
    except Exception as exc:  # a corrupt line must never raise out of the reader
        return _fail(gate, f"raised {exc.__class__.__name__}: {exc}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if real:
        return _fail(gate, "; ".join(real))
    if not mutant:
        return _fail(gate, "the mutant that ignores the compat receipt passed, so SHADOW_OBSERVED is not tied to it")
    _ok(gate, f"2.1.330 SHADOW_OBSERVED, 2.1.318 COMPATIBLE_OBSERVED, absent version UNVERIFIED, corrupt=1 without raising; no compat line gives INCONSISTENT; "
              f"old file leaves the window; max_files caps; no sid/repoKey/release path in the aggregate; mutant caught ({len(mutant)} violations)")


def _keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _keys(v)
    elif isinstance(node, list):
        for v in node:
            yield from _keys(v)


def gate_live() -> None:
    import contextlib
    import io

    gate = "V-CCRO-LIVE"
    if ccr.node_version_info() is None:
        return _unmeasured(gate, "node not found or too old")
    if ccr.claude_version() is None:
        return _unmeasured(gate, "claude --version gave no version")
    # The guard must be able to fail: a hash snapshot that cannot see a change proves nothing.
    tmp = tempfile.mkdtemp(prefix="ccro-test-")
    try:
        fake = os.path.join(tmp, "claude")
        os.makedirs(os.path.join(fake, "ccr", "active", "hooks"))
        for name, body in (("settings.json", "{}"), ("CLAUDE.md", "x"), (os.path.join("ccr", "active", "hooks", "p.ts"), "a")):
            with open(os.path.join(fake, name), "w") as fh:
                fh.write(body)
        s1 = ccr.guard_snapshot(fake)
        with open(os.path.join(fake, "ccr", "active", "hooks", "p.ts"), "w") as fh:
            fh.write("b")
        s2 = ccr.guard_snapshot(fake)
        with open(os.path.join(fake, "ccr", "active", "hooks", "q.ts"), "w") as fh:
            fh.write("new")
        s3 = ccr.guard_snapshot(fake)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if s1 == s2 or s2 == s3:
        return _fail(gate, "guard_snapshot did not notice an edited or an added file under ccr/active")

    before = ccr.guard_snapshot()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ccr.main(["--out", REPORT_PATH])
    after = ccr.guard_snapshot()
    if before != after:
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        return _fail(gate, f"a guarded ~/.claude surface changed during the run: {changed}")
    if rc != 0:
        return _fail(gate, f"observer exit {rc}: {buf.getvalue()[-400:]}")
    text = open(REPORT_PATH, encoding="utf-8").read()
    report = json.loads(text)
    rows = {r["id"]: r for r in report["rows"]}
    if "CCR-MODE" not in rows:
        return _fail(gate, "report lacks CCR-MODE")
    mode = rows["CCR-MODE"]
    if mode["verdict"] not in ("OBSERVED", "UNVERIFIED"):
        return _fail(gate, f"CCR-MODE verdict {mode['verdict']!r}")
    d = mode["data"]
    if mode["verdict"] == "OBSERVED":
        pure = rows["CCR-PURE-HOST"]["data"]
        counts = d["receipt_counts"]
        if d.get("mode") == "SHADOW" and not (pure.get("compatible") is False and counts["compatible_false"] >= 1 and counts["compat_shadow"] >= 1):
            return _fail(gate, "CCR-MODE is OBSERVED SHADOW but the pure verdict and the receipt counts do not both say so")
        if d.get("mode") != "SHADOW" and pure.get("compatible") is not True:
            return _fail(gate, "CCR-MODE is OBSERVED compatible but the pure verdict is not compatible")
    bad_keys = sorted({k for k in _keys(report) if k.lower() in ("sid", "repokey")})
    if bad_keys or '"sid"' in text or '"repoKey"' in text:
        return _fail(gate, f"report carries session or repo identifiers: {bad_keys}")
    _ok(gate, f"CCR-MODE {mode['verdict']} ({d.get('mode')}) from {d['receipt_counts']['starts']} starts / {d['receipt_counts']['compat_shadow']} compat SHADOW receipts, "
              f"pure verdict compatible={rows['CCR-PURE-HOST']['data'].get('compatible')}; {len(before)} guarded files hash-equal before/after; guard proven able to fail; no sid/repoKey; report written")


GATES = {
    "V-CCRO-SINGLE-AUTHORITY": gate_single_authority,
    "V-CCRO-TRACER": gate_tracer,
    "V-CCRO-COMPAT-PARSE": gate_compat_parse,
    "V-CCRO-RECEIPTS": gate_receipts,
    "V-CCRO-LIVE": gate_live,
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
