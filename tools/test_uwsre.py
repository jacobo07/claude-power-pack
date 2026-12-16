"""UWSRE campaign gate (ADR-001): evidence is JSON bound to the source tree, the judge reads only files.

Exit contract (from ADR-001-contract.json): 0 complete, 10 autonomous scope done with a named
action outstanding, 1 failing. This file is a script, not a pytest module: it defines no
module-level callable whose name starts with `test_`.

Phase 2 plan 01 registered the tracer check; plan 02 expands it to the full 21-check skeleton:
meta, capability (the unbuilt product), anchor and chain checks.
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
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / ".planning" / "workstreams" / "uwsre" / "ADR-001-contract.json"
PRODUCER = {"name": "tools/test_uwsre.py", "version": "uwsre-gate/1"}
CHILD_TIMEOUT_S = 120
VERSION_TIMEOUT_S = 20

sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))


class ContractError(Exception):
    pass


# --------------------------------------------------------------------------- contract
def load_contract() -> dict:
    try:
        raw = CONTRACT_PATH.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise ContractError(f"INCONCLUSIVE contract unreadable: {CONTRACT_PATH}: {exc}") from exc
    need = ["states", "exit_contract", "binding_fields", "binding_stale_on", "evidence_required_fields",
            "policy_version", "evidence_schema", "evidence_dir", "named_actions", "outstanding_states",
            "failing_states", "tool_resolution", "windows_rows_file"]
    miss = [k for k in need if k not in data]
    if miss:
        raise ContractError(f"INCONCLUSIVE contract missing keys: {miss}")
    data["_sha256"] = _sha_text(raw)
    return data


# --------------------------------------------------------------------------- helpers
def _git() -> str:
    found = shutil.which("git")
    if not found:
        raise ContractError("INCONCLUSIVE git not found on PATH")
    return found


def _run(argv: list[str], timeout: float, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, cwd=str(cwd) if cwd else None, env=env)


def _sha_text(raw: bytes) -> str:
    """Pin digest of a tracked TEXT file: CRLF folded to LF first.

    A pin is written on one plane and checked on another. Git with core.autocrlf=true checks the same blob
    out as CRLF on Windows and LF on Linux, so a digest of the raw bytes failed every pin on the laptop for
    an unchanged file (W-06, 2026-12-07). Folding CRLF keeps every content change visible.
    """
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def _sha_file(p: Path) -> str:
    return _sha_text(p.read_bytes())


def resolve_tool(name: str, contract: dict) -> str | None:
    for cand in contract["tool_resolution"].get(name, []):
        kind, _, val = cand.partition(":")
        if kind == "env":
            v = os.environ.get(val)
            if v and Path(v).is_file():
                return v
        elif kind == "which":
            f = shutil.which(val)
            if f:
                return f
        elif kind == "home":
            p = Path.home() / val
            if p.is_file():
                return str(p)
    return None


def _first_line_version(argv: list[str]) -> str:
    try:
        r = _run(argv, VERSION_TIMEOUT_S)
        out = (r.stdout or r.stderr).strip().splitlines()
        return out[0].strip() if out else "NO_OUTPUT"
    except (OSError, subprocess.SubprocessError) as exc:
        return f"ERROR:{type(exc).__name__}"


# --------------------------------------------------------------------------- binding
def _lockfile_names() -> set[str]:
    import security_scan  # tools/security_scan.py: reuse, never copy
    return set(security_scan.LOCKFILES) | {"package.json", "pyproject.toml"}


def compute_binding(root: Path, contract: dict) -> dict:
    git = _git()
    head_commit = _run([git, "-C", str(root), "rev-parse", "HEAD"], 30).stdout.strip()
    head_tree = _run([git, "-C", str(root), "rev-parse", "HEAD^{tree}"], 30).stdout.strip()
    evdir = contract["evidence_dir"]

    st = _run([git, "-C", str(root), "status", "--porcelain", "-z", "--untracked-files=all",
               "--", ".", f":(exclude){evdir}"], 60)
    toks = [t for t in st.stdout.split("\0") if t]
    recs, i = [], 0
    while i < len(toks):
        code, path = toks[i][:2], toks[i][3:]
        i += 1
        if "R" in code or "C" in code:
            i += 1  # skip the origin path of a rename or copy
        fp = root / path
        h = _sha_file(fp) if fp.is_file() else "DELETED"
        recs.append(f"{path}\t{h}")
    dirty = hashlib.sha256("\n".join(sorted(recs)).encode()).hexdigest() if recs else "CLEAN"

    names = _lockfile_names()
    ls = _run([git, "-C", str(root), "ls-files", "-z"], 60).stdout.split("\0")
    pairs = []
    for rel in sorted(p for p in ls if p):
        if Path(rel).name in names and not rel.startswith("tests/fixtures/"):
            fp = root / rel
            pairs.append(f"{rel}\t{_sha_file(fp) if fp.is_file() else 'DELETED'}")
    dep = hashlib.sha256("\n".join(pairs).encode()).hexdigest() if pairs else "NO_LOCKFILES"

    # Only tools this gate itself executes are bound (ADR G-07). Scanner versions are bound
    # per check by the phase that runs the scanner, never from PATH order.
    tools: dict[str, str] = {"python": sys.version.split()[0],
                             "git": _first_line_version([git, "--version"])}

    return {"subject": "repo:" + root.name, "head_commit": head_commit, "head_tree": head_tree,
            "dirty_digest": dirty, "dependency_digest": dep,
            "policy_version": f"{contract['policy_version']}+{contract['_sha256'][:12]}",
            "tool_versions": tools,
            # NOT_USED until a phase that runs a scanner or builds an artifact binds them (ADR G-06).
            "ruleset_digest": "NOT_USED", "advisory_snapshot": "NOT_USED", "artifact_digest": "NOT_USED"}


# --------------------------------------------------------------------------- evidence
def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _redactor():
    """The repo's own secret redactor (ADR G-12). Unavailable means evidence is not written."""
    try:
        from modules.secret_firewall.redactor import redact
    except Exception as exc:  # noqa: BLE001
        raise ContractError(f"INCONCLUSIVE secret redactor unavailable: {type(exc).__name__}") from exc
    return redact


def _redact_obj(obj, redact):
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, list):
        return [_redact_obj(x, redact) for x in obj]
    if isinstance(obj, dict):
        return {k: _redact_obj(v, redact) for k, v in obj.items()}
    return obj


def write_evidence(evdir: Path, check: dict, claimed_state: str, claim: str, command: str, exit_code: int,
                   observations: list, output_tail: str, binding: dict, contract: dict,
                   absence_evidence=None, outstanding=None, redact=None) -> Path:
    redact = redact or _redactor()
    claim, command, output_tail = (redact(s) for s in (claim, command, output_tail))
    observations = _redact_obj(observations, redact)
    absence_evidence = _redact_obj(absence_evidence, redact)
    outstanding = _redact_obj(outstanding, redact)
    rec = {"schema": contract["evidence_schema"], "check_id": check["id"], "kind": check["kind"],
           "claimed_state": claimed_state, "claim": claim, "command": command, "exit_code": exit_code,
           "observations": observations, "output_tail": output_tail[-4000:],
           "absence_evidence": absence_evidence, "outstanding": outstanding, "binding": binding,
           "producer": dict(PRODUCER), "produced_at": now_iso()}
    evdir.mkdir(parents=True, exist_ok=True)
    final = evdir / f"{check['id']}.json"
    tmp = evdir / f".{check['id']}.json.tmp"
    tmp.write_text(json.dumps(rec, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, final)
    return final


def load_evidence(path: Path):
    """Return (record, None) or (None, reason). Only .json files are ever read."""
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"unreadable or non-JSON ({type(exc).__name__})"
    if not isinstance(rec, dict):
        return None, "evidence is not a JSON object"
    return rec, None


def derive_state(record, check: dict, current: dict, contract: dict):
    """The judge never trusts claimed_state. Returns (state, reason)."""
    if record is None:
        return "UNKNOWN", "no evidence file"
    if record.get("schema") != contract["evidence_schema"]:
        return "INCONCLUSIVE", "wrong schema string"
    miss = [k for k in contract["evidence_required_fields"] if k not in record]
    if miss:
        return "INCONCLUSIVE", f"missing fields {miss}"
    if record["claimed_state"] not in contract["states"]:
        return "INCONCLUSIVE", f"unknown state {record['claimed_state']!r}"
    if record["check_id"] != check["id"] or record["kind"] != check["kind"]:
        return "INCONCLUSIVE", "check_id/kind does not match the registered check"
    bind = record["binding"] if isinstance(record["binding"], dict) else {}
    diff = [f for f in contract["binding_stale_on"] if bind.get(f) != current.get(f)]
    if diff:
        return "STALE", f"binding differs on {diff}"
    claimed = record["claimed_state"]
    if claimed in contract["promoting_states"] + contract["outstanding_states"] + ["FAIL"] \
            and claimed not in check.get("may_claim", []):
        return "INCONCLUSIVE", f"claim-mismatch: {claimed} is not declared for this check"
    obs = record["observations"]
    obs_ok = isinstance(obs, list) and obs and all(isinstance(o, dict) and o.get("ok") is True for o in obs)
    if claimed == "PASS":
        if not obs_ok or record["exit_code"] != 0:
            return "INCONCLUSIVE", "claim-mismatch: PASS needs exit_code 0 and a non-empty all-ok observation list"
    elif claimed == "FAIL":
        if not (isinstance(obs, list) and any(isinstance(o, dict) and o.get("ok") is False for o in obs)):
            return "INCONCLUSIVE", "claim-mismatch: FAIL without a failing observation"
    elif claimed == "NOT_APPLICABLE":
        ab = record["absence_evidence"]
        if not (isinstance(ab, dict) and ab.get("probe") and ab.get("observed")):
            return "UNKNOWN", "NOT_APPLICABLE without positive absence evidence"
    elif claimed in contract["outstanding_states"]:
        o = record["outstanding"]
        if not (isinstance(o, dict) and o.get("action_id") and o.get("probe") and o.get("observed")):
            return "INCONCLUSIVE", "claim-mismatch: outstanding state without action_id, probe and observed"
        if o["action_id"] not in check.get("allowed_actions", []):
            return "INCONCLUSIVE", f"action {o['action_id']} is not allowed for this check"
    return claimed, "derived from evidence fields and binding"


def windows_pending_ids(contract: dict) -> set[str]:
    ids: set[str] = set()
    try:
        text = (ROOT / contract["windows_rows_file"]).read_text(encoding="utf-8")
    except OSError:
        return ids
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"W-\d+", cells[0]) and cells[-1] == "PENDING-WINDOWS":
            ids.add(cells[0])
    return ids


def decide_exit(results: list[dict], contract: dict, valid_action_ids: set[str]) -> int:
    ex = contract["exit_contract"]
    if not results:
        return ex["failing"]  # a gate that measured nothing is not complete (ADR G-10)
    states = [r["state"] for r in results]
    if any(s in contract["failing_states"] for s in states):
        return ex["failing"]
    outstanding = [r for r in results if r["state"] in contract["outstanding_states"]]
    for r in outstanding:
        aid = (r.get("outstanding") or {}).get("action_id") if isinstance(r.get("outstanding"), dict) else None
        if not aid or aid not in valid_action_ids:
            return ex["failing"]
    if outstanding:
        return ex["outstanding_named"]
    return ex["complete"]


def judge_dir(evdir: Path, checks: list[dict], contract: dict, binding: dict):
    """Verdict from the evidence DIRECTORY only. Returns (results, exit_code, lines)."""
    results, lines = [], []
    for ck in checks:
        rec, why = (None, "no evidence file")
        p = evdir / f"{ck['id']}.json"
        if p.is_file():
            rec, why = load_evidence(p)
            if rec is None:
                state, reason = "INCONCLUSIVE", why
            else:
                state, reason = derive_state(rec, ck, binding, contract)
        else:
            state, reason = "UNKNOWN", why
        out = rec.get("outstanding") if isinstance(rec, dict) else None
        results.append({"id": ck["id"], "state": state, "outstanding": out, "reason": reason})
        if state == "PASS":
            obs = rec["observations"]
            lines.append(f"PASS {ck['id']}: {len(obs)} observations ok, binding current")
        else:
            lines.append(f"{state} {ck['id']}: {reason}")
    valid = set(contract["named_actions"]) | windows_pending_ids(contract)
    return results, decide_exit(results, contract, valid), lines


# --------------------------------------------------------------------------- the one check
CHECK_BINDING = {"id": "V-UWSRE-EVIDENCE-BINDING-STALE", "kind": "meta",
                 "may_claim": ["PASS", "FAIL"], "allowed_actions": []}


def real_judge(evdir: Path):
    """Judge through the REAL CLI in a child process. Returns (exit_code, stdout)."""
    argv = [sys.executable, str(Path(__file__).resolve()), "--judge-only", "--only", CHECK_BINDING["id"],
            "--evidence-dir", str(evdir)]
    r = _run(argv, CHILD_TIMEOUT_S, cwd=ROOT)
    return r.returncode, r.stdout


def make_mutant_judge(contract: dict, binding: dict):
    """In-process judge that ignores the binding: proves the poles can see a broken judge."""
    def judge(evdir: Path):
        rec, _ = load_evidence(evdir / f"{CHECK_BINDING['id']}.json")
        if rec is None:
            return 1, "UNKNOWN mutant\n"
        state, _r = derive_state(rec, CHECK_BINDING, rec.get("binding", {}), contract)
        return (0, "PASS mutant\n") if state == "PASS" else (1, f"{state} mutant\n")
    return judge


def always_pass_judge(evdir: Path):
    return 0, "PASS always-pass-mutant\n"


def run_poles(judge, contract: dict, binding: dict) -> list[dict]:
    """Drive the judge from both poles. Returns observations {name, expected, observed, ok}."""
    obs: list[dict] = []
    base_obs = [{"name": "synthetic", "expected": True, "observed": True, "ok": True}]

    def record(bind: dict) -> dict:
        return {"schema": contract["evidence_schema"], "check_id": CHECK_BINDING["id"],
                "kind": CHECK_BINDING["kind"], "claimed_state": "PASS", "claim": "synthetic pole record",
                "command": "synthetic", "exit_code": 0, "observations": base_obs, "output_tail": "",
                "absence_evidence": None, "outstanding": None, "binding": bind, "producer": dict(PRODUCER),
                "produced_at": "2000-01-01T00:00:00Z"}

    def trial(name: str, bind: dict, want_exit: int, want_word: str, extra: dict | None = None) -> None:
        d = Path(tempfile.mkdtemp(prefix="uwsre-pole-"))
        try:
            rec = record(bind)
            if extra:
                rec.update(extra)
            (d / f"{CHECK_BINDING['id']}.json").write_text(json.dumps(rec), encoding="utf-8")
            code, out = judge(d)
            ok = code == want_exit and want_word in out
            obs.append({"name": name, "expected": f"exit={want_exit} word={want_word}",
                        "observed": f"exit={code} word_present={want_word in out}", "ok": ok})
        finally:
            shutil.rmtree(d, ignore_errors=True)

    trial("control-unmodified", dict(binding), 0, "PASS")
    for f in contract["binding_stale_on"]:
        b = json.loads(json.dumps(binding))
        if f == "tool_versions":
            b[f] = {"python": "mutated-0.0.0"}
        else:
            b[f] = "mutated-" + hashlib.sha256(str(b.get(f)).encode()).hexdigest()[:16]
        trial(f"stale-on-{f}", b, 1, "STALE")
    b = dict(binding); b["head_commit"] = "0" * 40
    trial("informational-head_commit", b, 0, "PASS")
    trial("informational-produced_at", dict(binding), 0, "PASS", {"produced_at": "2099-12-31T23:59:59Z"})

    trial("forged-BLOCKED-with-owner-action", dict(binding), 1, "INCONCLUSIVE",
          {"claimed_state": "BLOCKED", "observations": [],
           "outstanding": {"action_id": "OWNER-2", "probe": "x", "observed": "y"}})
    trial("forged-PASS-with-exit-code-1", dict(binding), 1, "INCONCLUSIVE", {"exit_code": 1})
    trial("forged-NOT_APPLICABLE-undeclared", dict(binding), 1, "INCONCLUSIVE",
          {"claimed_state": "NOT_APPLICABLE", "absence_evidence": {"probe": "x", "observed": "y"}})

    d = Path(tempfile.mkdtemp(prefix="uwsre-pole-"))
    try:
        code, out = judge(d)
        obs.append({"name": "empty-dir-is-unknown", "expected": "exit=1 word=UNKNOWN",
                    "observed": f"exit={code} word_present={'UNKNOWN' in out}", "ok": code == 1 and "UNKNOWN" in out})
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return obs


def check_binding_stale(contract: dict, binding: dict) -> dict:
    obs = run_poles(real_judge, contract, binding)
    mutant_obs = run_poles(make_mutant_judge(contract, binding), contract, binding)
    mutant_rejected = any(not o["ok"] for o in mutant_obs if o["name"].startswith("stale-on-"))
    obs.append({"name": "instrument-self-proof-mutant-judge-rejected", "expected": "at least one stale-on pole fails",
                "observed": f"failing_poles={[o['name'] for o in mutant_obs if not o['ok']]}", "ok": mutant_rejected})
    ap_obs = run_poles(always_pass_judge, contract, binding)
    ap_bad = [o["name"] for o in ap_obs if not o["ok"]]
    obs.append({"name": "instrument-self-proof-always-pass-mutant-rejected-by-forged-and-stale-poles",
                "expected": "fails at least one stale-on pole and one forged pole",
                "observed": f"failing_poles={ap_bad}",
                "ok": any(n.startswith("stale-on-") for n in ap_bad) and any(n.startswith("forged-") for n in ap_bad)})
    d = Path(tempfile.mkdtemp(prefix="uwsre-pole-"))
    try:
        r = _run([sys.executable, str(Path(__file__).resolve()), "--judge-only", "--only", ",",
                  "--evidence-dir", str(d)], CHILD_TIMEOUT_S, cwd=ROOT)
        obs.append({"name": "zero-checks-is-not-complete", "expected": "exit=1",
                    "observed": f"exit={r.returncode}", "ok": r.returncode == 1})
    finally:
        shutil.rmtree(d, ignore_errors=True)
    ok = all(o["ok"] for o in obs)
    return {"state": "PASS" if ok else "FAIL", "claim": "evidence bound to a different tree/deps/policy/tools is STALE; "
            "unchanged evidence is accepted; empty evidence is UNKNOWN",
            "command": "tools/test_uwsre.py --judge-only --only V-UWSRE-EVIDENCE-BINDING-STALE --evidence-dir <tmp>",
            "exit_code": 0 if ok else 1, "observations": obs,
            "output_tail": "\n".join(f"{'ok ' if o['ok'] else 'BAD'} {o['name']}: {o['observed']}" for o in obs)}


# --------------------------------------------------------------------------- check plumbing
CHECKS: list[dict] = [dict(CHECK_BINDING, fn=check_binding_stale)]
FIX = ROOT / "tests" / "fixtures" / "uwsre"
EVIDENCE_P2 = ROOT / ".planning" / "workstreams" / "uwsre" / "evidence" / "p2"
ADR_PATH = ROOT / ".planning" / "workstreams" / "uwsre" / "ADR-001-security-ownership.md"
ADR_RAW_PATH = EVIDENCE_P2 / "adr_audit_raw.md"
EXPECTED_STATES = {"PASS", "FAIL", "BLOCKED", "UNKNOWN", "INCONCLUSIVE", "UNSUPPORTED", "NOT_APPLICABLE", "STALE",
                   "AUTHORIZATION_REQUIRED"}


def register(cid: str, kind: str, may_claim=("PASS", "FAIL"), allowed_actions=()):
    def deco(fn):
        CHECKS.append({"id": cid, "kind": kind, "may_claim": list(may_claim),
                       "allowed_actions": list(allowed_actions), "fn": fn})
        return fn
    return deco


def ob(name: str, expected, observed, ok: bool) -> dict:
    return {"name": name, "expected": expected, "observed": observed, "ok": bool(ok)}


def verdict(obs: list[dict], claim: str, command: str) -> dict:
    ok = bool(obs) and all(o["ok"] for o in obs)
    return {"state": "PASS" if ok else "FAIL", "claim": claim, "command": command,
            "exit_code": 0 if ok else 1, "observations": obs,
            "output_tail": "\n".join(f"{'ok ' if o['ok'] else 'BAD'} {o['name']}: {o['observed']}" for o in obs)}


def synth_record(check: dict, contract: dict, binding: dict, claimed: str = "PASS", **over) -> dict:
    """A well-formed synthetic evidence record, the shape the judge must accept or reject."""
    rec = {"schema": contract["evidence_schema"], "check_id": check["id"], "kind": check["kind"],
           "claimed_state": claimed, "claim": "synthetic pole record", "command": "synthetic", "exit_code": 0,
           "observations": [{"name": "synthetic", "expected": True, "observed": True, "ok": True}],
           "output_tail": "", "absence_evidence": None, "outstanding": None, "binding": dict(binding),
           "producer": dict(PRODUCER), "produced_at": "2000-01-01T00:00:00Z"}
    rec.update(over)
    return rec


def put_record(evdir: Path, rec: dict) -> None:
    evdir.mkdir(parents=True, exist_ok=True)
    (evdir / f"{rec['check_id']}.json").write_text(json.dumps(rec), encoding="utf-8")


def cli_judge(only_ids: list[str]):
    """Judge through the REAL CLI in a child process: (evdir) -> (exit_code, stdout)."""
    def judge(evdir: Path):
        r = _run([sys.executable, str(Path(__file__).resolve()), "--judge-only", "--only", ",".join(only_ids),
                  "--evidence-dir", str(evdir)], CHILD_TIMEOUT_S, cwd=ROOT)
        return r.returncode, r.stdout
    return judge


def tmpdir(prefix: str = "uwsre-") -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix))


# --------------------------------------------------------------------------- REFERENCE INSTRUMENTS
# Test-local oracles that exist only to prove the fixtures and checks can discriminate. They are
# not product security code (ADR-001 D-08, D-09 and the Phase 2 boundary).
def secret_shape() -> str:
    """A secret-shaped literal assembled at run time; the repository never stores one (HR-SECRET-005)."""
    return "AK" + "IA" + "UWSRE01" + "23456789A"


def secret_line() -> str:
    return "API_" + "TOKEN" + " = " + chr(34) + secret_shape() + chr(34)


def oracle_xss(path: Path, pair: dict) -> list[str]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    tainted: set[str] = set()
    out: list[str] = []
    for ln in lines:
        m = re.match(r"\s*(\w+)\s*=\s*(.+)$", ln)
        if m and ("parse_qs" in m.group(2) or re.search(r"\bq\.get\(|environ", m.group(2))):
            (tainted.discard if "escape(" in m.group(2) else tainted.add)(m.group(1))
    for i, ln in enumerate(lines, 1):
        if "<" in ln and "escape(" not in ln and any(re.search(rf"\b{re.escape(v)}\b", ln) for v in tainted):
            out.append(f"line {i}: request-derived value reaches HTML unescaped")
    return out


def oracle_secret(path: Path, pair: dict) -> list[str]:
    rx = re.compile(r"^\s*\w*(?:TOKEN|SECRET|KEY|PASSWORD|PASSWD)\w*\s*=\s*[\"'][A-Za-z0-9_\-]{16,}[\"']", re.I)
    return [f"line {i}: secret-named assignment with a long literal"
            for i, ln in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1) if rx.match(ln)]


def oracle_authz(path: Path, pair: dict) -> list[str]:
    import ast
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in pair.get("sensitive_handlers", []):
            calls = [c.func for c in ast.walk(node) if isinstance(c, ast.Call)]
            if not any((isinstance(f, ast.Name) and f.id == "require_role")
                       or (isinstance(f, ast.Attribute) and f.attr == "require_role") for f in calls):
                out.append(f"{node.name}: sensitive handler has no authorization call")
    return out


def _vtuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-")[0]))


def oracle_dep(path: Path, pair: dict) -> list[str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for key, meta in data.get("packages", {}).items():
        name = key.rsplit("node_modules/", 1)[-1]
        adv = pair.get("advisories", {}).get(name)
        if adv and key.startswith("node_modules/") and _vtuple(meta["version"]) < _vtuple(adv["fixed_in"]):
            out.append(f"{name}@{meta['version']} below fixed_in {adv['fixed_in']} ({','.join(adv['ids'])})")
    return out


def always_clean(path: Path, pair: dict) -> list[str]:
    return []


def always_flag(path: Path, pair: dict) -> list[str]:
    return ["always-flag mutant"]


ORACLES = {f.__name__: f for f in (oracle_xss, oracle_secret, oracle_authz, oracle_dep)}


def load_manifest(root: Path = FIX) -> dict:
    return json.loads((root / "manifest.json").read_text(encoding="utf-8"))


def drive_pair(oracle, pair: dict, root: Path = FIX) -> dict:
    """Both poles of one fixture pair. The secret template is rendered into a temp dir at run time."""
    tmp = None
    try:
        vul, safe = root / pair["vulnerable"], root / pair["safe"]
        if pair.get("render"):
            tmp = tmpdir("uwsre-render-")
            text = vul.read_text(encoding="utf-8").replace(pair["render"]["token"], secret_shape())
            vul = tmp / pair["render"]["output_name"]
            vul.write_text(text, encoding="utf-8")
        return {"vulnerable": oracle(vul, pair), "safe": oracle(safe, pair)}
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- meta checks
@register("V-UWSRE-FIXTURE-POLES", "meta")
def check_fixture_poles(contract: dict, binding: dict) -> dict:
    man = load_manifest()
    pairs = man["pairs"]
    obs = [ob("manifest-classes-equal-contract", sorted(contract["defect_classes"]),
              sorted(p["class"] for p in pairs), sorted(contract["defect_classes"]) == sorted(p["class"] for p in pairs))]
    for p in pairs:
        obs.append(ob(f"{p['class']}-cwe-matches-contract", contract["defect_classes"].get(p["class"]),
                      f"CWE-{p['cwe']}", contract["defect_classes"].get(p["class"]) == f"CWE-{p['cwe']}"))
        obs.append(ob(f"{p['class']}-paths-exist", True, [(FIX / p[k]).is_file() for k in ("vulnerable", "safe")],
                      all((FIX / p[k]).is_file() for k in ("vulnerable", "safe"))))
        res = drive_pair(ORACLES[p["oracle"]], p)
        obs.append(ob(f"{p['class']}-vulnerable-flagged", ">=1 finding", len(res["vulnerable"]), bool(res["vulnerable"])))
        obs.append(ob(f"{p['class']}-safe-clean", 0, len(res["safe"]), not res["safe"]))
        mc = drive_pair(always_clean, p)
        obs.append(ob(f"{p['class']}-always-clean-mutant-rejected", "vulnerable pole fails under mutant",
                      f"findings={len(mc['vulnerable'])}", not mc["vulnerable"]))
        mf = drive_pair(always_flag, p)
        obs.append(ob(f"{p['class']}-always-flag-mutant-rejected", "safe pole fails under mutant",
                      f"findings={len(mf['safe'])}", bool(mf["safe"])))
    sec = next(p for p in pairs if p["class"] == "hardcoded-secret")
    tmpl = FIX / sec["vulnerable"]
    from modules.secret_firewall.detector import scan_text
    stored = tmpl.read_text(encoding="utf-8")
    obs.append(ob("stored-template-has-zero-secret-findings", 0, len(oracle_secret(tmpl, sec)),
                  not oracle_secret(tmpl, sec)))
    obs.append(ob("stored-template-has-zero-firewall-hits", 0, len(scan_text(stored)), not scan_text(stored)))
    obs.append(ob("rendered-shape-is-detected-by-firewall", ">=1 hit", len(scan_text(secret_line())),
                  bool(scan_text(secret_line()))))
    return verdict(obs, "each fixture pair is flagged on the vulnerable side and clean on the safe side, and the "
                   "instruments reject always-clean and always-flag mutants",
                   "tools/test_uwsre.py V-UWSRE-FIXTURE-POLES")


def _all_states_check() -> dict:
    return {"id": "V-UWSRE-SYN", "kind": "meta", "may_claim": ["PASS", "FAIL", "UNKNOWN", "BLOCKED", "UNSUPPORTED",
                                                                "AUTHORIZATION_REQUIRED", "NOT_APPLICABLE"],
            "allowed_actions": ["EXT-SCANNERS", "OWNER-1"]}


def _record_for_state(state: str, check: dict, contract: dict, binding: dict) -> dict:
    over: dict = {}
    if state == "FAIL" or state in ("STALE", "INCONCLUSIVE"):
        over = {"exit_code": 1, "observations": [{"name": "x", "expected": 1, "observed": 0, "ok": False}]}
    elif state == "NOT_APPLICABLE":
        over = {"absence_evidence": {"probe": "p", "observed": "o"}}
    elif state in contract["outstanding_states"]:
        aid = "OWNER-1" if state == "AUTHORIZATION_REQUIRED" else "EXT-SCANNERS"
        over = {"exit_code": 1, "outstanding": {"action_id": aid, "probe": "p", "observed": "o"}}
    return synth_record(check, contract, binding, claimed=state, **over)


def state_poles(derive, contract: dict, binding: dict) -> list[dict]:
    chk = _all_states_check()
    obs = []
    for st in contract["states"]:
        got, _ = derive(_record_for_state(st, chk, contract, binding), chk, binding, contract)
        obs.append(ob(f"roundtrip-{st}", st, got, got == st))
    got, _ = derive(synth_record(chk, contract, binding, claimed="MAYBE"), chk, binding, contract)
    obs.append(ob("unknown-state-name-is-inconclusive", "INCONCLUSIVE", got, got == "INCONCLUSIVE"))
    return obs


def swap_poles(decide, contract: dict) -> list[dict]:
    valid = set(contract["named_actions"])
    obs = []
    for n in contract["states"]:
        if n in contract["promoting_states"]:
            continue
        results = [{"id": f"c{i}", "state": "PASS", "outstanding": None} for i in range(19)]
        out = {"action_id": "EXT-SCANNERS", "probe": "p", "observed": "o"} if n in contract["outstanding_states"] else None
        results.append({"id": "swap", "state": n, "outstanding": out})
        code = decide(results, contract, valid)
        obs.append(ob(f"swap-{n}-never-exit-0", "exit != 0", code, code != 0))
    return obs


def mutant_derive_always_pass(record, check, current, contract):
    return "PASS", "mutant"


def mutant_decide_any_pass(results, contract, valid):
    return 0 if any(r["state"] == "PASS" for r in results) else 1


@register("V-UWSRE-STATE-SET-CLOSED", "meta")
def check_state_set(contract: dict, binding: dict) -> dict:
    obs = [ob("contract-has-exactly-the-nine-states", sorted(EXPECTED_STATES), sorted(contract["states"]),
              set(contract["states"]) == EXPECTED_STATES and len(contract["states"]) == 9)]
    obs += state_poles(derive_state, contract, binding)
    obs += swap_poles(decide_exit, contract)
    rejected = [o for o in state_poles(mutant_derive_always_pass, contract, binding) if not o["ok"]]
    obs.append(ob("mutant-always-pass-derive-rejected", ">=1 failing pole", len(rejected), bool(rejected)))
    rejected = [o for o in swap_poles(mutant_decide_any_pass, contract) if not o["ok"]]
    obs.append(ob("mutant-any-pass-decide-rejected", ">=1 failing pole", len(rejected), bool(rejected)))
    return verdict(obs, "the state set is closed at nine, every state round-trips through the judge, and swapping "
                   "a promoting state for a non-promoting one never reaches exit 0", "tools/test_uwsre.py V-UWSRE-STATE-SET-CLOSED")


def na_poles(derive, contract: dict, binding: dict) -> list[dict]:
    chk = _all_states_check()
    obs = []
    for name, ab, want in (("empty-absence-is-unknown", None, "UNKNOWN"),
                           ("empty-dict-is-unknown", {}, "UNKNOWN"),
                           ("probe-without-observed-is-unknown", {"probe": "p"}, "UNKNOWN"),
                           ("probe-and-observed-stays-not-applicable", {"probe": "p", "observed": "o"}, "NOT_APPLICABLE")):
        got, _ = derive(synth_record(chk, contract, binding, claimed="NOT_APPLICABLE", absence_evidence=ab),
                        chk, binding, contract)
        obs.append(ob(name, want, got, got == want))
    return obs


def mutant_derive_always_na(record, check, current, contract):
    return "NOT_APPLICABLE", "mutant"


@register("V-UWSRE-NA-NEEDS-ABSENCE-EVIDENCE", "meta")
def check_na(contract: dict, binding: dict) -> dict:
    obs = na_poles(derive_state, contract, binding)
    d = tmpdir()
    try:
        chk = _all_states_check()
        results, code, _ = judge_dir(d, [chk], contract, binding)
        obs.append(ob("missing-file-is-unknown-never-not-applicable", "UNKNOWN", results[0]["state"],
                      results[0]["state"] == "UNKNOWN"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    bad = [o for o in na_poles(mutant_derive_always_na, contract, binding) if not o["ok"]]
    obs.append(ob("mutant-always-not-applicable-rejected", ">=1 failing pole", len(bad), bool(bad)))
    return verdict(obs, "NOT_APPLICABLE is promoted only with positive absence evidence; otherwise UNKNOWN",
                   "tools/test_uwsre.py V-UWSRE-NA-NEEDS-ABSENCE-EVIDENCE")


PROSE_ID = "V-UWSRE-NO-PROSE-PASS"


def prose_poles(judge, contract: dict, binding: dict) -> list[dict]:
    chk = {"id": PROSE_ID, "kind": "meta"}
    obs = []
    d = tmpdir()
    try:
        for ext in (".md", ".txt", ".log"):
            (d / f"{PROSE_ID}{ext}").write_text(f"PASS {PROSE_ID}: all observations ok\nexit=0\n", encoding="utf-8")
        code, out = judge(d)
        obs.append(ob("text-files-with-pass-lines-judge-unknown", "exit=1 UNKNOWN", f"exit={code}", code == 1 and "UNKNOWN" in out))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for name, over, want_word in (
            ("handwritten-pass-with-empty-observations", {"observations": []}, "INCONCLUSIVE"),
            ("handwritten-pass-with-failing-observation",
             {"observations": [{"name": "x", "expected": 1, "observed": 0, "ok": False}]}, "INCONCLUSIVE"),
            ("handwritten-pass-with-exit-code-1", {"exit_code": 1}, "INCONCLUSIVE"),
            ("well-formed-record-passes", {}, "PASS")):
        d = tmpdir()
        try:
            put_record(d, synth_record(chk, contract, binding, **over))
            code, out = judge(d)
            want = 0 if want_word == "PASS" else 1
            obs.append(ob(name, f"exit={want} {want_word}", f"exit={code}", code == want and want_word in out))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return obs


def mutant_text_reading_judge(evdir: Path):
    for p in evdir.iterdir():
        try:
            if re.search(r"^PASS ", p.read_text(encoding="utf-8"), re.M):
                return 0, "PASS text-mutant\n"
        except OSError:
            pass
    return 1, "UNKNOWN text-mutant\n"


def mutant_claim_trusting_judge(evdir: Path):
    for p in evdir.glob("*.json"):
        try:
            if json.loads(p.read_text(encoding="utf-8")).get("claimed_state") == "PASS":
                return 0, "PASS claim-mutant\n"
        except (OSError, ValueError):
            pass
    return 1, "UNKNOWN claim-mutant\n"


@register("V-UWSRE-NO-PROSE-PASS", "meta")
def check_no_prose(contract: dict, binding: dict) -> dict:
    obs = prose_poles(cli_judge([PROSE_ID]), contract, binding)
    bad = [o for o in prose_poles(mutant_text_reading_judge, contract, binding) if not o["ok"]]
    obs.append(ob("mutant-text-reading-judge-rejected", ">=1 failing pole", len(bad), bool(bad)))
    bad = [o for o in prose_poles(mutant_claim_trusting_judge, contract, binding) if not o["ok"]]
    obs.append(ob("mutant-claim-trusting-judge-rejected", ">=1 failing pole", len(bad), bool(bad)))
    return verdict(obs, "the verdict reads evidence JSON only; prose PASS lines and handwritten claims do not promote",
                   "tools/test_uwsre.py V-UWSRE-NO-PROSE-PASS")


def _write_all_pass(d: Path, checks: list[dict], contract: dict, binding: dict) -> None:
    for c in checks:
        put_record(d, synth_record(c, contract, binding))


def _mutate(d: Path, cid: str, fn) -> None:
    p = d / f"{cid}.json"
    rec = json.loads(p.read_text(encoding="utf-8"))
    fn(rec)
    p.write_text(json.dumps(rec), encoding="utf-8")


def exit_poles(judge, checks: list[dict], contract: dict, binding: dict) -> list[dict]:
    ids = [c["id"] for c in checks]
    unk = next(c["id"] for c in checks if "UNKNOWN" in c["may_claim"] and "EXT-SCANNERS" in c["allowed_actions"])
    win = next(c for c in checks if any(a.startswith("W-") for a in c["allowed_actions"]) and "UNKNOWN" in c["may_claim"])
    other = next(i for i in ids if i != unk)
    act = {"action_id": "EXT-SCANNERS", "probe": "p", "observed": "o"}
    obs = []

    def trial(name, want, muts):
        d = tmpdir()
        try:
            _write_all_pass(d, checks, contract, binding)
            for cid, fn in muts:
                _mutate(d, cid, fn)
            code, out = judge(d)
            obs.append(ob(name, f"exit={want}", f"exit={code}", code == want))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def to_unknown(a):
        return lambda r: r.update(claimed_state="UNKNOWN", exit_code=1, outstanding=a)

    def to_fail(r):
        r.update(claimed_state="FAIL", exit_code=1, observations=[{"name": "x", "expected": 1, "observed": 0, "ok": False}])

    trial("all-pass-exits-0", 0, [])
    trial("valid-named-action-exits-10", 10, [(unk, to_unknown(act))])
    wid = next(a for a in win["allowed_actions"] if a.startswith("W-"))
    # A W-id is a valid outstanding action only while its row is PENDING-WINDOWS (ADR action_rules). Once the
    # Windows lane closes that row, citing it must fail instead: both poles of the same rule, read from the
    # live lane file the real CLI reads (the fixed "exits-10" pole broke the day the lane was completed).
    if wid in windows_pending_ids(contract):
        trial("valid-windows-row-exits-10", 10, [(win["id"], to_unknown({"action_id": wid, "probe": "p", "observed": "o"}))])
    else:
        trial("closed-windows-row-exits-1", 1, [(win["id"], to_unknown({"action_id": wid, "probe": "p", "observed": "o"}))])
    trial("nonexistent-action-exits-1", 1, [(unk, to_unknown(dict(act, action_id="EXT-NOPE")))])
    trial("missing-action-exits-1", 1, [(unk, to_unknown(None))])
    trial("fail-beside-valid-outstanding-exits-1", 1, [(unk, to_unknown(act)), (other, to_fail)])
    trial("stale-exits-1", 1, [(other, lambda r: r["binding"].update(head_tree="0" * 40))])
    trial("inconclusive-exits-1", 1, [(other, lambda r: r.update(schema="wrong/0"))])
    return obs


def mutant_judge_always_0(evdir: Path):
    return 0, "PASS mutant\n"


def mutant_judge_always_1(evdir: Path):
    return 1, "FAIL mutant\n"


@register("V-UWSRE-EXIT-CONTRACT", "meta")
def check_exit_contract(contract: dict, binding: dict) -> dict:
    checks = list(CHECKS)
    obs = exit_poles(cli_judge([c["id"] for c in checks]), checks, contract, binding)
    for nm, j in (("always-0", mutant_judge_always_0), ("always-1", mutant_judge_always_1)):
        bad = [o for o in exit_poles(j, checks, contract, binding) if not o["ok"]]
        obs.append(ob(f"mutant-judge-{nm}-rejected", ">=1 failing expectation", len(bad), bool(bad)))
    reach = {o["name"]: o["ok"] for o in obs if o["name"] in ("all-pass-exits-0", "valid-named-action-exits-10")}
    obs.append(ob("exit-0-and-exit-10-are-reachable", True, reach, len(reach) == 2 and all(reach.values())))
    return verdict(obs, "the real CLI reaches exit 0, 10 and 1 from evidence JSON; a mutant judge is rejected",
                   "tools/test_uwsre.py V-UWSRE-EXIT-CONTRACT")


def avg_poles(decide, contract: dict) -> list[dict]:
    valid = set(contract["named_actions"])
    obs = []
    for n in (1, 20, 200):
        results = [{"id": f"c{i}", "state": "PASS", "outstanding": None} for i in range(n)]
        results.append({"id": "bad", "state": "FAIL", "outstanding": None})
        code = decide(results, contract, valid)
        obs.append(ob(f"one-fail-among-{n}-pass-exits-1", 1, code, code == 1))
    return obs


def mutant_decide_majority(results, contract, valid):
    return 0 if sum(r["state"] == "PASS" for r in results) / max(len(results), 1) > 0.9 else 1


@register("V-UWSRE-NO-AVERAGING", "meta")
def check_no_averaging(contract: dict, binding: dict) -> dict:
    obs = avg_poles(decide_exit, contract)
    bad = [o for o in avg_poles(mutant_decide_majority, contract) if not o["ok"]]
    obs.append(ob("mutant-majority-decide-rejected", ">=1 failing pole", len(bad), bool(bad)))
    return verdict(obs, "one FAIL among any number of PASS still exits 1", "tools/test_uwsre.py V-UWSRE-NO-AVERAGING")


def _portable_patterns() -> dict:
    drive = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]" + ":" + r"[\\/]")
    home = str(Path.home())
    pats = {"drive-letter-path": drive}
    if len(home) > 3:
        pats["host-home"] = re.compile(re.escape(home))
    return pats


def scan_portable(path: Path) -> list[str]:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return [kind for kind, rx in _portable_patterns().items() if rx.search(text)]


def mutant_scan_nothing(path: Path) -> list[str]:
    return []


def mutant_scan_everything(path: Path) -> list[str]:
    return ["always"]


def portable_scope() -> list[Path]:
    files = [Path(__file__).resolve(), ROOT / ".planning/workstreams/uwsre/ADR-001-contract.json", ADR_PATH]
    files += sorted(p for p in FIX.rglob("*") if p.is_file())
    return files


def portable_poles(scan, scope: list[Path]) -> list[dict]:
    d = tmpdir()
    obs = []
    try:
        drive_file, home_file, clean = d / "a.txt", d / "b.txt", d / "c.txt"
        drive_file.write_text("path = " + "Z" + ":" + "\\tmp\\x\n", encoding="utf-8")
        home_file.write_text("path = " + str(Path.home()) + "/x\n", encoding="utf-8")
        clean.write_text("path = relative/x\n", encoding="utf-8")
        obs.append(ob("planted-drive-path-flagged", ">=1", len(scan(drive_file)), bool(scan(drive_file))))
        obs.append(ob("planted-home-string-flagged", ">=1", len(scan(home_file)), bool(scan(home_file))))
        obs.append(ob("clean-file-not-flagged", 0, len(scan(clean)), not scan(clean)))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    dirty = {p.name: scan(p) for p in scope if scan(p)}
    obs.append(ob("real-scope-is-clean", 0, sorted(dirty), not dirty))
    return obs


@register("V-UWSRE-PORTABLE-PATHS", "meta")
def check_portable(contract: dict, binding: dict) -> dict:
    scope = portable_scope()
    obs = portable_poles(scan_portable, scope)
    obs.append(ob("scope-is-non-empty", ">=6 files", len(scope), len(scope) >= 6))
    for nm, fn in (("scan-nothing", mutant_scan_nothing), ("scan-everything", mutant_scan_everything)):
        bad = [o for o in portable_poles(fn, scope) if not o["ok"]]
        obs.append(ob(f"mutant-{nm}-rejected", ">=1 failing pole", len(bad), bool(bad)))
    return verdict(obs, "new files carry no drive-letter or host-home literal", "tools/test_uwsre.py V-UWSRE-PORTABLE-PATHS")


ADR_STATUSES = {"RESOLVED", "ACCEPTED", "DEFERRED", "REJECTED-BY-DECISION"}


def evaluate_adr(adr: Path, contract_path: Path, raw: Path) -> tuple[str, list[str]]:
    """Structure and hash check of the ADR audit against files. Never trusts prose claims."""
    try:
        text = adr.read_text(encoding="utf-8")
    except OSError as exc:
        return "FAIL", [f"adr unreadable: {type(exc).__name__}"]

    def head(key: str) -> str:
        m = re.search(rf"^{key}:\s*(\S+)\s*$", text, re.M)
        return m.group(1) if m else ""

    status = head("audit_status")
    if status != "AUDITED":
        # EXT-ADR-AUDIT is not a named action in the contract, so a pending audit is a failure, not BLOCKED.
        return "FAIL", [f"audit_status is {status or 'missing'}"]
    why: list[str] = []
    try:
        csha = _sha_text(contract_path.read_bytes())
    except OSError:
        csha = ""
    if head("contract_sha256") != csha:
        why.append("contract_sha256 does not match the contract file")
    if not raw.is_file():
        why.append("raw audit file missing")
        raw_text = ""
    else:
        if _sha_file(raw) != head("audit_raw_sha256"):
            why.append("audit_raw_sha256 does not match the raw file")
        raw_text = raw.read_text(encoding="utf-8", errors="replace")
    gaps = sorted(set(re.findall(r"\bG-\d\d\b", raw_text)))
    if not gaps:
        why.append("raw audit lists no gaps")
    appx = text.split("## Appendix A", 1)[-1].split("\n## Appendix B", 1)[0]
    secs = {m.group(1): m.group(2) for m in re.finditer(r"^### (G-\d\d)\s*\n(.*?)(?=^### |\Z)", appx, re.M | re.S)}
    for g in gaps:
        if g not in secs:
            why.append(f"{g} has no Appendix A subsection")
            continue
        sm = re.search(r"^Status:\s*([A-Z-]+)", secs[g], re.M)
        if not sm or sm.group(1) not in ADR_STATUSES:
            why.append(f"{g} status {sm.group(1) if sm else 'missing'} is not closed")
    return ("FAIL", why) if why else ("PASS", ["structure and hashes verified"])


def _edit(p: Path, fn) -> None:
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")


def adr_poles(evaluate) -> list[dict]:
    obs = []
    contract_src = ROOT / ".planning/workstreams/uwsre/ADR-001-contract.json"

    def trial(name, want, mutate):
        d = tmpdir()
        try:
            adr, con, raw = d / "adr.md", d / "contract.json", d / "raw.md"
            shutil.copy(ADR_PATH, adr)
            shutil.copy(contract_src, con)
            shutil.copy(ADR_RAW_PATH, raw)
            mutate(adr, con, raw)
            got, _ = evaluate(adr, con, raw)
            obs.append(ob(name, want, got, got == want))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    trial("control-passes", "PASS", lambda a, c, r: None)
    trial("altered-contract-fails", "FAIL", lambda a, c, r: _edit(c, lambda t: t + " "))
    trial("gap-missing-from-appendix-fails", "FAIL", lambda a, c, r: _edit(a, lambda t: t.replace("### G-05", "### X-05", 1)))
    trial("open-status-fails", "FAIL", lambda a, c, r: _edit(a, lambda t: t.replace("Status: RESOLVED", "Status: OPEN", 1)))
    trial("missing-raw-file-fails", "FAIL", lambda a, c, r: r.unlink())
    trial("tampered-raw-file-fails", "FAIL", lambda a, c, r: _edit(r, lambda t: t + "\nx"))
    trial("not-yet-audited-fails", "FAIL",
          lambda a, c, r: _edit(a, lambda t: t.replace("audit_status: AUDITED", "audit_status: NOT-YET-AUDITED", 1)))
    return obs


def mutant_adr_always_pass(adr, contract_path, raw):
    return "PASS", ["mutant"]


@register("V-UWSRE-ADR-AUDITED", "meta")
def check_adr_audited(contract: dict, binding: dict) -> dict:
    state, why = evaluate_adr(ADR_PATH, CONTRACT_PATH, ADR_RAW_PATH)
    obs = [ob("real-adr-audit-structure-and-hashes", "PASS", f"{state}: {'; '.join(why)}", state == "PASS")]
    obs += adr_poles(evaluate_adr)
    bad = [o for o in adr_poles(mutant_adr_always_pass) if not o["ok"]]
    obs.append(ob("mutant-always-pass-audit-rejected", ">=1 failing pole", len(bad), bool(bad)))
    return verdict(obs, "the ADR audit is recorded: hashes match, every raw gap is closed in Appendix A",
                   "tools/test_uwsre.py V-UWSRE-ADR-AUDITED")


def redaction_poles(contract: dict, binding: dict, redact) -> list[dict]:
    d = tmpdir()
    obs = []
    try:
        chk = {"id": "V-UWSRE-REDACT-PROBE", "kind": "meta"}
        secret = secret_shape()
        clean = "plain output line 1\nexit=0"
        p = write_evidence(d, chk, "PASS", f"claim {secret}", f"cmd {secret}", 0,
                           [{"name": "n", "expected": 1, "observed": f"nested {secret}", "ok": True,
                             "more": [f"in list {secret}"]}],
                           f"{clean}\nleak {secret}", binding, contract, redact=redact)
        text = p.read_text(encoding="utf-8")
        from modules.secret_firewall.detector import scan_text
        obs.append(ob("written-evidence-has-zero-firewall-hits", 0, len(scan_text(text)), not scan_text(text)))
        obs.append(ob("shape-literal-absent-from-file", False, secret in text, secret not in text))
        obs.append(ob("redaction-marker-present", True, "[REDACTED" in text, "[REDACTED" in text))
        rec = json.loads(text)
        obs.append(ob("clean-text-preserved", True, clean in rec["output_tail"], clean in rec["output_tail"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return obs


@register("V-UWSRE-EVIDENCE-REDACTED", "meta")
def check_evidence_redacted(contract: dict, binding: dict) -> dict:
    obs = redaction_poles(contract, binding, _redactor())
    bad = [o for o in redaction_poles(contract, binding, lambda s: s) if not o["ok"]]
    obs.append(ob("mutant-identity-redactor-rejected", ">=1 failing pole", len(bad), bool(bad)))
    bad = [o for o in redaction_poles(contract, binding, lambda s: "[REDACTED]") if not o["ok"]]
    obs.append(ob("mutant-erase-everything-redactor-rejected", ">=1 failing pole", len(bad), bool(bad)))
    from modules.secret_firewall.detector import scan_text
    evdir = ROOT / contract["evidence_dir"]
    hits = {p.name: len(scan_text(p.read_text(encoding="utf-8", errors="replace"))) for p in evdir.glob("*.json")}
    hits = {k: v for k, v in hits.items() if v}
    obs.append(ob("existing-gate-evidence-files-have-zero-firewall-hits", {}, hits, not hits))
    return verdict(obs, "evidence output passes the repo secret redactor before it is written (ADR G-12)",
                   "tools/test_uwsre.py V-UWSRE-EVIDENCE-REDACTED")


# --------------------------------------------------------------------------- capability checks (the unbuilt product)
import importlib  # noqa: E402

REPOS = FIX / "repos"
NEUTRAL_PROMPT = "Please continue with the next task for this project."
SEC_PREFIX = "web_surface-sec-"
CAP_CMD = "tools/test_uwsre.py {cid}"


def contract_cap(contract: dict, cap_id: str) -> dict:
    return next(c for c in contract["capabilities"] if c["id"] == cap_id)


def resolve_entry(entry: str):
    """(callable, detail). An unimportable module or missing attribute means the capability is absent."""
    m = re.match(r"^(\S+\.py)::(\w+)", entry)
    if not m:
        return None, "entry is not a module::attribute reference"
    rel, attr = m.groups()
    if not (ROOT / rel).is_file():
        return None, f"module file {rel} is absent"
    try:
        mod = importlib.import_module(rel[:-3].replace("/", "."))
    except Exception as exc:  # noqa: BLE001
        return None, f"import failed ({type(exc).__name__})"
    fn = getattr(mod, attr, None)
    return (fn, "resolved") if callable(fn) else (None, f"attribute {attr} is absent")


def rejected(obs: list[dict]) -> bool:
    return any(not o["ok"] for o in obs)


def self_proof(probe, reference, mut_pass, mut_fail) -> list[dict]:
    """The instrument must return both answers: the reference passes every pole, each mutant fails one."""
    ref, mp, mf = probe(reference), probe(mut_pass), probe(mut_fail)
    return [ob("instrument_self_proof", "reference passes all poles, always-pass and always-fail mutants rejected",
               {"reference_failing": [o["name"] for o in ref if not o["ok"]],
                "always_pass_failing": [o["name"] for o in mp if not o["ok"]],
                "always_fail_failing": [o["name"] for o in mf if not o["ok"]]},
               bool(ref) and all(o["ok"] for o in ref) and rejected(mp) and rejected(mf))]


def cap_verdict(cid: str, entry_ob: dict, probe_obs: list[dict], proof: list[dict], info: list[dict], claim: str) -> dict:
    return verdict([entry_ob] + probe_obs + proof + info, claim, CAP_CMD.format(cid=cid))


# --- 1. profile derivation (Phase 3) ---
def probe_profile(impl) -> list[dict]:
    def call(p: Path):
        try:
            r = impl(str(p))
            return [str(x) for x in r.get("profiles", [])] if isinstance(r, dict) else None
        except Exception:  # noqa: BLE001
            return None
    web, plain = call(REPOS / "web_app"), call(REPOS / "plain_library")
    d = tmpdir()
    try:
        empty = call(d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return [ob("web_app-derives-web_surface", "a profile id starting web_surface", web,
               web is not None and any(x.startswith("web_surface") for x in web)),
            ob("plain_library-derives-none", "no web_surface profile", plain,
               plain is not None and not any(x.startswith("web_surface") for x in plain)),
            ob("empty-dir-derives-empty-list", [], empty, empty == [])]


def ref_profiles(path: str) -> dict:
    fam = json.loads((ROOT / "vault" / "tower" / "families" / "web_surface.json").read_text(encoding="utf-8"))
    names = {m["file"] for m in fam["repo_markers"]}
    hit = any(f in names for _d, _s, fs in os.walk(path) for f in fs)
    return {"profiles": ["web_surface"] if hit else []}


@register("V-UWSRE-CAP-PROFILE-DERIVATION", "capability")
def check_cap_profile(contract: dict, binding: dict) -> dict:
    cap = contract_cap(contract, "profile-derivation")
    impl, detail = resolve_entry(cap["entry"])
    entry_ob = ob("entry_present", f"{cap['entry']} resolvable", detail, impl is not None)
    probe = probe_profile(impl) if impl else []
    proof = self_proof(probe_profile, ref_profiles, lambda p: {"profiles": ["web_surface"]}, lambda p: {"profiles": []})
    return cap_verdict("V-UWSRE-CAP-PROFILE-DERIVATION", entry_ob, probe, proof, [],
                       "a repo's security profile derives from its tree, never from prompt words")


# --- 2. baseline security entries (Phase 4) ---
def assess_security_entries(entries: list, contract: dict) -> tuple[bool, list[str]]:
    from modules.tower.baselines import REQUIRED
    problems: list[str] = []
    covered: set[str] = set()
    for e in (e for e in entries if str(e.get("id", "")).startswith(SEC_PREFIX)):
        sec = e.get("security")
        if not isinstance(sec, dict) or any(k not in sec for k in contract["security_entry_fields"]):
            problems.append(f"{e.get('id')}: security object missing fields")
            continue
        if any(k not in e for k in REQUIRED):
            problems.append(f"{e.get('id')}: ratchet fields missing")
            continue
        dc = sec["defect_classes"]
        covered |= set(dc if isinstance(dc, list) else [dc])
    miss = sorted(set(contract["defect_classes"]) - covered)
    if miss:
        problems.append(f"no conformant entry for {miss}")
    return (not problems), problems


def conformant_entries(contract: dict) -> list[dict]:
    return [{"id": f"{SEC_PREFIX}{cls}", "requirement": "r", "why": "w", "origin": {"file": "x", "line": 1, "quote": "q"},
             "class": "S", "status": "reviewed",
             "security": {"standard": "S", "standard_version": "1", "control": "c", "defect_classes": [cls],
                          "applicability": "a", "supersedes": None}} for cls in contract["defect_classes"]]


def probe_assess(assess, contract: dict) -> list[dict]:
    good = conformant_entries(contract)
    no_class = good[1:]
    no_field = json.loads(json.dumps(good))
    del no_field[0]["security"]["control"]
    cases = (("conformant-list-accepted", good, True), ("missing-class-rejected", no_class, False),
             ("missing-security-field-rejected", no_field, False), ("empty-list-rejected", [], False))
    obs = []
    for name, entries, want in cases:
        try:
            got = bool(assess(entries, contract)[0])
        except Exception:  # noqa: BLE001
            got = None
        obs.append(ob(name, want, got, got is want))
    return obs


@register("V-UWSRE-CAP-BASELINE-SECURITY-ENTRIES", "capability")
def check_cap_baseline(contract: dict, binding: dict) -> dict:
    cap = contract_cap(contract, "baseline-security-entries")
    try:
        from modules.tower import baselines as bl
        entries = bl.active_entries("web_surface")
    except Exception:  # noqa: BLE001
        entries = []
    sec = [e for e in entries if str(e.get("id", "")).startswith(SEC_PREFIX)]
    entry_ob = ob("entry_present", f">=1 {SEC_PREFIX} entry in the newest web_surface generation", len(sec), bool(sec))
    probe = []
    if sec:
        ok, why = assess_security_entries(entries, contract)
        probe.append(ob("real-entries-conformant", True, why, ok))
    proof = [self_proof_assess(contract)]
    return cap_verdict("V-UWSRE-CAP-BASELINE-SECURITY-ENTRIES", entry_ob, probe, proof, [],
                       "the web_surface baseline carries a conformant security entry per defect class")


def self_proof_assess(contract: dict) -> dict:
    ref = probe_assess(assess_security_entries, contract)
    mp = probe_assess(lambda e, c: (True, []), contract)
    mf = probe_assess(lambda e, c: (False, ["mutant"]), contract)
    return ob("instrument_self_proof", "reference passes all poles, always-pass and always-fail mutants rejected",
              {"reference_failing": [o["name"] for o in ref if not o["ok"]],
               "always_pass_failing": [o["name"] for o in mp if not o["ok"]],
               "always_fail_failing": [o["name"] for o in mf if not o["ok"]]},
              all(o["ok"] for o in ref) and rejected(mp) and rejected(mf))


# --- 3. activation (Phase 5) ---
ACT_DRIVER = ("import sys\nsys.path.insert(0, sys.argv[1])\nfrom modules.gsd_x.cli import family_block\n"
              "sys.stdout.write(family_block(sys.argv[2], {'cwd': sys.argv[3]}))\n")


def activation_real(prompt: str, cwd: Path) -> str:
    """family_block in a CHILD process with the consumption ledger redirected to a temp dir."""
    td = tmpdir("uwsre-tower-")
    try:
        env = dict(os.environ, CPP_TOWER_STATE_DIR=str(td), PYTHONDONTWRITEBYTECODE="1")
        r = _run([sys.executable, "-c", ACT_DRIVER, str(ROOT), prompt, str(cwd)], 60, cwd=td, env=env)
        return r.stdout
    finally:
        shutil.rmtree(td, ignore_errors=True)


def ref_activation(prompt: str, cwd: Path) -> str:
    fam = json.loads((ROOT / "vault" / "tower" / "families" / "web_surface.json").read_text(encoding="utf-8"))
    names = {m["file"] for m in fam["repo_markers"]}
    hit = any(f in names for _d, _s, fs in os.walk(cwd) for f in fs)
    return f"Family baseline web_surface/B8 - [{SEC_PREFIX}xss-reflected]" if hit else ""


def probe_activation(impl) -> list[dict]:
    def call(p: Path):
        try:
            return impl(NEUTRAL_PROMPT, p)
        except Exception:  # noqa: BLE001
            return None
    web, plain = call(REPOS / "web_app"), call(REPOS / "plain_library")
    return [ob("web_app-names-a-security-entry", f"output contains {SEC_PREFIX}", (web or "")[:80],
               web is not None and SEC_PREFIX in web),
            ob("plain_library-names-none", f"no {SEC_PREFIX} in output", (plain or "")[:80],
               plain is not None and SEC_PREFIX not in plain)]


@register("V-UWSRE-CAP-ACTIVATION", "capability")
def check_cap_activation(contract: dict, binding: dict) -> dict:
    cap = contract_cap(contract, "activation")
    impl, detail = resolve_entry(cap["entry"])
    # family_block exists today; what is absent is repo-evidence activation, which the poles measure.
    entry_ob = ob("entry_present", f"{cap['entry']} resolvable", detail, impl is not None)
    probe = probe_activation(activation_real) if impl else []
    if impl:  # positive control: the child driver can return a block at all (else "none" would pass vacuously)
        ctl = activation_real("Crear una landing page para mi sitio web", REPOS / "plain_library")
        probe.append(ob("driver-positive-control", "a prompt-triggered family block is returned", len(ctl),
                        "Family baseline" in ctl))
    proof = self_proof(probe_activation, ref_activation, lambda p, c: f"{SEC_PREFIX}always", lambda p, c: "")
    return cap_verdict("V-UWSRE-CAP-ACTIVATION", entry_ob, probe, proof, [],
                       "a neutral prompt in a web repo is offered the security baseline from repo evidence")


# --- 4. tree-bound scan evidence (Phase 6) ---
SCAN_CHECK = {"id": "V-UWSRE-SCAN-PROBE", "kind": "scan", "may_claim": ["PASS", "FAIL", "UNKNOWN"],
              "allowed_actions": ["EXT-SCANNERS"]}


def scan_record(outcome: str, binding: dict, contract: dict, head_tree: str | None = None):
    b = dict(binding)
    if head_tree:
        b["head_tree"] = head_tree
    if outcome == "CLEAN":
        return synth_record(SCAN_CHECK, contract, b, claimed="PASS",
                            observations=[ob("scan_outcome", "CLEAN", "CLEAN", True)])
    if outcome == "FINDINGS":
        return synth_record(SCAN_CHECK, contract, b, claimed="FAIL", exit_code=1,
                            observations=[ob("scan_outcome", "CLEAN", "FINDINGS", False)])
    return synth_record(SCAN_CHECK, contract, b, claimed="UNKNOWN", exit_code=1,
                        observations=[ob("scan_outcome", "CLEAN", "UNCHECKED", False)],
                        outstanding={"action_id": "EXT-SCANNERS", "probe": "scanner binary lookup",
                                     "observed": "UNCHECKED"})


def make_ref_scan_judge(contract: dict):
    def judge(record, binding):
        if record is None:
            return "UNKNOWN"
        state, _ = derive_state(record, SCAN_CHECK, binding, contract)
        if state == "STALE":
            return "STALE"
        outcome = next((o.get("observed") for o in record.get("observations", []) if o.get("name") == "scan_outcome"), None)
        return {"CLEAN": "PASS" if state == "PASS" else state, "FINDINGS": "FAIL"}.get(outcome, "UNKNOWN")
    return judge


def probe_scan(impl, contract: dict, binding: dict) -> list[dict]:
    other = "0" * 40
    cases = (("clean-bound-is-pass", scan_record("CLEAN", binding, contract), "PASS"),
             ("findings-bound-is-fail", scan_record("FINDINGS", binding, contract), "FAIL"),
             ("clean-other-tree-is-stale", scan_record("CLEAN", binding, contract, other), "STALE"),
             ("absent-evidence-is-unknown", None, "UNKNOWN"),
             ("unchecked-bound-is-unknown", scan_record("UNCHECKED", binding, contract), "UNKNOWN"))
    obs = []
    for name, rec, want in cases:
        try:
            got = impl(rec, dict(binding))
        except Exception:  # noqa: BLE001
            got = None
        obs.append(ob(name, want, got, got == want))
    return obs


@register("V-UWSRE-CAP-TREE-BOUND-SCAN-EVIDENCE", "capability")
def check_cap_scan_evidence(contract: dict, binding: dict) -> dict:
    cap = contract_cap(contract, "donegate-security-evidence")
    impl, detail = resolve_entry(cap["entry"])
    entry_ob = ob("entry_present", f"{cap['entry']} resolvable", detail, impl is not None)
    probe = probe_scan(impl, contract, binding) if impl else []
    ref = make_ref_scan_judge(contract)
    proof = self_proof(lambda i: probe_scan(i, contract, binding), ref, lambda r, b: "PASS", lambda r, b: "FAIL")
    src = (ROOT / "tools" / "security_scan.py").read_text(encoding="utf-8")
    info = [ob("security_scan_emits_tree_binding-info", "informational", "head_tree" in src, True)]
    return cap_verdict("V-UWSRE-CAP-TREE-BOUND-SCAN-EVIDENCE", entry_ob, probe, proof, info,
                       "done-gate security evidence is bound to the tree: clean passes, findings fail, other tree is stale")


# --------------------------------------------------------------------------- anchor and reachability chains
ANCHOR_TIMEOUT_S = 170
OUTPUT_CAP = 200 * 1024


def _run_capped(argv: list[str], timeout: float, cwd: Path, env: dict | None = None) -> dict:
    """Run a child with a hard timeout and kill the whole process group. Output capped at 200 KB."""
    popen_kw: dict = {"start_new_session": True} if hasattr(os, "killpg") else {}
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=str(cwd), env=env, **popen_kw)
    timed_out = False
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, 9) if hasattr(os, "killpg") else proc.kill()
        except OSError:
            proc.kill()
        out, _ = proc.communicate()
    text = (out or b"")[:OUTPUT_CAP].decode("utf-8", errors="replace")
    return {"exit_code": proc.returncode, "output": text, "timed_out": timed_out}


def _anchor_env() -> dict:
    bad = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "PASSWD")
    env = {k: v for k, v in os.environ.items() if not any(b in k.upper() for b in bad)}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def sig_family(out: str, code: int) -> bool:
    return code == 3 and "repo subjects missing on disk" in out


def sig_bgen(out: str, code: int) -> bool:
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("FAIL V-BGEN-")]
    return (code == 1 and len(fails) == 1 and "V-BGEN-REAL-B0-CITATIONS-HOLD" in fails[0]
            and "FILE_MISSING" in fails[0])


def sig_tower(out: str, code: int) -> bool:
    return code == 1 and "IndexError" in out and "drive[0]" in out


# Recorded Windows-bound failure signatures (evidence/p1/*.out); the security-scan and hook-boundary
# anchors have none, so any non-zero exit there is a FAIL.
ANCHOR_SIGS = {"family-baselines": sig_family, "baseline-generations": sig_bgen, "tower-inheritance": sig_tower}


def classify_anchor(result: dict, anchor: dict, platform: str):
    """-> (state, reason, outstanding|None). Rules in order; a Windows host never gets the downgrade."""
    if result.get("timed_out"):
        return "INCONCLUSIVE", "anchor timed out", None
    code = result.get("exit_code")
    if code == 0:
        return "PASS", "anchor exited 0", None
    if platform == "win32":
        return "FAIL", f"anchor exited {code} on a Windows host", None
    sig = anchor.get("sig")
    row = anchor.get("windows_row")
    if sig and row and sig(result.get("output", ""), code):
        return ("UNKNOWN", f"recorded Windows-bound signature matched ({row})",
                {"action_id": row, "probe": f"{anchor['script']} output against the recorded p1 signature",
                 "observed": f"exit {code} with the recorded Windows-bound failure signature"})
    return "FAIL", f"anchor exited {code} with no recorded Windows-bound signature", None


def anchors_from_contract(contract: dict) -> list[dict]:
    return [dict(a, sig=ANCHOR_SIGS.get(a["id"])) for a in contract["anchors"]]


def classify_reachability(parsed, frozen: set, pinned_sha_ok: bool):
    """-> (state, reason, outstanding|None)."""
    if not pinned_sha_ok:
        return "INCONCLUSIVE", "frozen offender file does not match the contract pin", None
    if not isinstance(parsed, dict) or "passed" not in parsed or not isinstance(parsed.get("offenders"), list):
        return "INCONCLUSIVE", "reachability output unparseable", None
    if parsed["passed"] is True:
        return "PASS", "no unreachable module", None
    units = [o.get("unit") for o in parsed["offenders"] if isinstance(o, dict)]
    if not units:
        return "INCONCLUSIVE", "reachability failed without naming an offender", None
    new = [u for u in units if u not in frozen]
    if new:
        return "FAIL", f"{len(new)} offender(s) outside the frozen set, first: {new[:3]}", None
    return ("BLOCKED", f"{len(units)} offenders, all inside the frozen set",
            {"action_id": "EXT-REACH-BASE", "probe": "modules/liveness/reachability.py --json offenders vs frozen set",
             "observed": f"{len(units)} offenders, none new"})


def _anchor_check_id(anchor: dict) -> str:
    return "V-UWSRE-ANCHOR-" + anchor["id"].upper()


def make_anchor_check(anchor: dict):
    is_scan = anchor["id"] == "security-scan"
    row = anchor.get("windows_row")
    may = ["PASS", "FAIL"] + (["UNKNOWN"] if row else []) + (["BLOCKED", "UNKNOWN"] if is_scan else [])
    allowed = ([row] if row else []) + (["EXT-SCANNERS"] if is_scan else [])

    def fn(contract: dict, binding: dict) -> dict:
        script = anchor["script"]
        cmd = f"python3 {script}" if not is_scan else "python3 tools/test_uwsre.py --internal-security-scan-anchor"
        if is_scan:
            sem, osv = resolve_tool("semgrep", contract), resolve_tool("osv-scanner", contract)
            if not (sem and osv):
                return {"state": "BLOCKED", "claim": "the security-scan anchor runs natively with resolved scanners",
                        "command": cmd, "exit_code": 1,
                        "observations": [ob("scanners-resolved", True, {"semgrep": bool(sem), "osv-scanner": bool(osv)}, False)],
                        "output_tail": "scanner binaries not resolved per contract tool_resolution",
                        "outstanding": {"action_id": "EXT-SCANNERS", "probe": "tool_resolution candidates",
                                        "observed": f"semgrep={bool(sem)} osv-scanner={bool(osv)}"}}
            argv = [sys.executable, str(Path(__file__).resolve()), "--internal-security-scan-anchor"]
        else:
            argv = [sys.executable, str(ROOT / script)]
        res = _run_capped(argv, ANCHOR_TIMEOUT_S, ROOT, _anchor_env())
        state, reason, outstanding = classify_anchor(res, anchor, sys.platform)
        out = res["output"]
        npass = sum(1 for ln in out.splitlines() if ln.strip().startswith("PASS "))
        nfail = sum(1 for ln in out.splitlines() if ln.strip().startswith("FAIL "))
        obs = [ob("anchor-exit-code", 0, res["exit_code"], res["exit_code"] == 0 and not res["timed_out"]),
               ob("anchor-pass-lines-info", "informational", npass, True),
               ob("anchor-fail-lines-info", "informational", nfail, True)]
        return {"state": state, "claim": f"anchor {anchor['id']}: {reason}", "command": cmd,
                "exit_code": res["exit_code"] if res["exit_code"] is not None else 1, "observations": obs,
                "output_tail": out[-4000:], "outstanding": outstanding}
    register(_anchor_check_id(anchor), "anchor", may, allowed)(fn)
    return fn


def internal_security_scan_anchor() -> int:
    """INTERNAL: run tools/test_security_scan.py with the scanner paths re-bound to this host's binaries.

    The anchor imports the top-level module `security_scan` and its scan() defaults were bound at
    definition time to a Windows install, so both the module attributes and the defaults are re-bound
    on the SAME module object before the script runs.
    """
    import runpy
    contract = load_contract()
    sem, osv = resolve_tool("semgrep", contract), resolve_tool("osv-scanner", contract)
    if not (sem and osv):
        print("INCONCLUSIVE scanners unresolved")
        return 2
    import security_scan as ss
    old_osv, old_sem = ss.OSV_DEFAULT, ss.SEMGREP_DEFAULT
    ss.OSV_DEFAULT, ss.SEMGREP_DEFAULT = Path(osv), Path(sem)
    ss.scan.__defaults__ = tuple(Path(osv) if x == old_osv else Path(sem) if x == old_sem else x
                                 for x in ss.scan.__defaults__)
    sys.argv = [str(ROOT / "tools" / "test_security_scan.py")]
    try:
        runpy.run_path(sys.argv[0], run_name="__main__")
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    return 0


try:
    for _a in anchors_from_contract(load_contract()):
        make_anchor_check(_a)
except ContractError:
    pass  # main() reports the unreadable contract as INCONCLUSIVE


@register("V-UWSRE-CHAIN-REACHABILITY", "chain", ["PASS", "FAIL", "BLOCKED"], ["EXT-REACH-BASE"])
def check_chain_reachability(contract: dict, binding: dict) -> dict:
    reach = contract["reachability"]
    frozen_path = ROOT / reach["frozen_offenders_file"]
    try:
        pin_ok = _sha_file(frozen_path) == reach["frozen_offenders_sha256"]
        frozen = set(json.loads(frozen_path.read_text(encoding="utf-8"))["offenders"])
    except (OSError, ValueError, KeyError):
        pin_ok, frozen = False, set()
    cmd = "python3 modules/liveness/reachability.py --json"
    res = _run_capped([sys.executable, str(ROOT / "modules" / "liveness" / "reachability.py"), "--json"],
                      ANCHOR_TIMEOUT_S, ROOT, _anchor_env())
    parsed = None
    if not res["timed_out"]:
        try:
            parsed = json.loads(res["output"])
        except ValueError:
            parsed = None
    state, reason, outstanding = classify_reachability(parsed, frozen, pin_ok) if not res["timed_out"] \
        else ("INCONCLUSIVE", "reachability timed out", None)
    units = [o.get("unit") for o in (parsed or {}).get("offenders", []) if isinstance(o, dict)] if isinstance(parsed, dict) else []
    new = [u for u in units if u not in frozen]
    obs = [ob("frozen-file-matches-contract-pin", True, pin_ok, pin_ok),
           ob("reachability-passed", True, bool(isinstance(parsed, dict) and parsed.get("passed")),
              bool(isinstance(parsed, dict) and parsed.get("passed"))),
           ob("offenders-outside-frozen-set", 0, len(new), not new)]
    tail = (f"{reason}; offenders={len(units)} frozen={len(frozen)} new={new[:5]}\n"
            "limitation: the reachability aperture is modules/ only (tools/ and hooks/ are not covered)")
    return {"state": state, "claim": f"reachability: {reason}", "command": cmd, "exit_code": res["exit_code"] or 0
            if state == "PASS" else 1, "observations": obs, "output_tail": tail, "outstanding": outstanding}


# --------------------------------------------------------------------------- classifier proofs
def _sample_outputs() -> dict:
    return {"family-baselines": (3, "INVALID: repo subjects missing on disk: ['x']\n"),
            "baseline-generations": (1, "  PASS V-BGEN-X ok\n  FAIL V-BGEN-REAL-B0-CITATIONS-HOLD population=72 "
                                        "broken={'a': 'FILE_MISSING'}\n"),
            "tower-inheritance": (1, "Traceback\nIndexError: string index out of range\n  drive[0]\n")}


def anchor_poles(classify, contract: dict) -> list[dict]:
    anchors = {a["id"]: a for a in anchors_from_contract(contract)}
    obs = []

    def case(name, aid, code, text, platform, want, timed_out=False):
        st, _r, out = classify({"exit_code": code, "output": text, "timed_out": timed_out}, anchors[aid], platform)
        obs.append(ob(name, want, st, st == want))
        return out

    case("exit-0-is-pass", "family-baselines", 0, "", "linux", "PASS")
    for aid, (code, text) in _sample_outputs().items():
        out = case(f"{aid}-signature-is-unknown-on-linux", aid, code, text, "linux", "UNKNOWN")
        obs.append(ob(f"{aid}-names-its-windows-row", anchors[aid]["windows_row"], (out or {}).get("action_id"),
                      (out or {}).get("action_id") == anchors[aid]["windows_row"]))
        case(f"{aid}-signature-is-fail-on-win32", aid, code, text, "win32", "FAIL")
    case("unrelated-failure-is-fail", "family-baselines", 1, "boom\n", "linux", "FAIL")
    case("near-miss-family-different-message", "family-baselines", 3, "INVALID: something else\n", "linux", "FAIL")
    case("near-miss-bgen-two-fail-lines", "baseline-generations", 1,
         "FAIL V-BGEN-REAL-B0-CITATIONS-HOLD FILE_MISSING\nFAIL V-BGEN-OTHER x\n", "linux", "FAIL")
    case("near-miss-tower-without-drive-index", "tower-inheritance", 1, "IndexError: x\n", "linux", "FAIL")
    case("timeout-is-inconclusive", "family-baselines", None, "", "linux", "INCONCLUSIVE", timed_out=True)
    case("security-scan-nonzero-is-fail", "security-scan", 1, "x", "linux", "FAIL")
    case("hook-boundary-nonzero-is-fail", "hook-boundary", 3, "x", "linux", "FAIL")
    return obs


def reach_poles(classify) -> list[dict]:
    frozen = {"a/x", "b/y"}
    cases = (("no-offenders-is-pass", {"passed": True, "offenders": []}, frozen, True, "PASS"),
             ("subset-of-frozen-is-blocked", {"passed": False, "offenders": [{"unit": "a/x"}]}, frozen, True, "BLOCKED"),
             ("frozen-plus-new-is-fail", {"passed": False, "offenders": [{"unit": "a/x"}, {"unit": "c/new"}]}, frozen, True, "FAIL"),
             ("garbage-is-inconclusive", None, frozen, True, "INCONCLUSIVE"),
             ("wrong-pin-is-inconclusive", {"passed": False, "offenders": [{"unit": "a/x"}]}, frozen, False, "INCONCLUSIVE"))
    obs = []
    for name, parsed, fz, pin, want in cases:
        st, reason, out = classify(parsed, fz, pin)
        ok = st == want
        if want == "FAIL":
            ok = ok and "c/new" in reason
        if want == "BLOCKED":
            ok = ok and (out or {}).get("action_id") == "EXT-REACH-BASE"
        obs.append(ob(name, want, st, ok))
    return obs


def mutant_anchor_unknown(result, anchor, platform):
    return "UNKNOWN", "mutant", {"action_id": anchor.get("windows_row") or "EXT-SCANNERS", "probe": "m", "observed": "m"}


def mutant_anchor_pass(result, anchor, platform):
    return "PASS", "mutant", None


def mutant_reach_blocked(parsed, frozen, pin):
    return "BLOCKED", "mutant", {"action_id": "EXT-REACH-BASE", "probe": "m", "observed": "m"}


@register("V-UWSRE-CLASSIFIERS-BOTH-POLES", "meta")
def check_classifiers(contract: dict, binding: dict) -> dict:
    obs = anchor_poles(classify_anchor, contract) + reach_poles(classify_reachability)
    for nm, fn in (("always-unknown", mutant_anchor_unknown), ("always-pass", mutant_anchor_pass)):
        bad = [o for o in anchor_poles(fn, contract) if not o["ok"]]
        obs.append(ob(f"mutant-anchor-{nm}-rejected", ">=1 failing pole", len(bad), bool(bad)))
    bad = [o for o in reach_poles(mutant_reach_blocked) if not o["ok"]]
    obs.append(ob("mutant-reach-always-blocked-rejected", ">=1 failing pole", len(bad), bool(bad)))
    return verdict(obs, "the anchor and reachability classifiers downgrade only the recorded signatures and "
                   "the frozen offender set, from both poles", "tools/test_uwsre.py V-UWSRE-CLASSIFIERS-BOTH-POLES")



# --------------------------------------------------------------------------- CLI
def run_one(ck: dict, contract: dict, evdir: Path, binding: dict) -> None:
    """Run one check under the tree-moved wrapper and write its evidence (concurrent-writers doctrine)."""
    before = compute_binding(ROOT, contract)
    try:
        r = ck["fn"](contract, binding)
    except Exception:  # noqa: BLE001 - a check never exits with a traceback
        tail = traceback.format_exc()[-1500:]
        r = {"state": "INCONCLUSIVE", "claim": "check raised", "command": "n/a", "exit_code": 1,
             "observations": [ob("no-exception", "none", tail, False)], "output_tail": tail}
    after = compute_binding(ROOT, contract)
    if (before["head_tree"], before["dirty_digest"]) != (after["head_tree"], after["dirty_digest"]):
        r = {"state": "INCONCLUSIVE", "claim": "tree moved during check", "command": r.get("command", "n/a"),
             "exit_code": 1, "observations": [ob("tree-stable-during-check", True, "tree moved during check", False)],
             "output_tail": "tree moved during check: head_tree or dirty_digest changed while the check ran"}
    write_evidence(evdir, ck, r["state"], r["claim"], r["command"], r["exit_code"], r["observations"],
                   r["output_tail"], binding, contract, r.get("absence_evidence"), r.get("outstanding"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated check ids; a subset exit code is not a verdict")
    ap.add_argument("--judge-only", action="store_true", help="judge existing evidence without running checks")
    ap.add_argument("--evidence-dir", default="")
    ap.add_argument("--json", action="store_true", help="print one JSON object (exit, states, reasons, binding)")
    ap.add_argument("--internal-security-scan-anchor", action="store_true",
                    help="INTERNAL: child entry for the security-scan anchor; not for direct use")
    args = ap.parse_args(argv)

    if args.internal_security_scan_anchor:
        return internal_security_scan_anchor()
    if args.list:
        for c in CHECKS:
            print(f"{c['id']}\t{c['kind']}")
        return 0
    try:
        contract = load_contract()
        selected = CHECKS
        if args.only:
            want = [s for s in args.only.split(",") if s]
            unknown = [w for w in want if w not in {c["id"] for c in CHECKS}]
            if unknown:
                print(f"INCONCLUSIVE unknown check ids {unknown}")
                return 1
            selected = [c for c in CHECKS if c["id"] in want]
        evdir = Path(args.evidence_dir) if args.evidence_dir else ROOT / contract["evidence_dir"]
        binding = compute_binding(ROOT, contract)
        if not args.judge_only:
            _redactor()
    except (ContractError, OSError, subprocess.SubprocessError) as exc:
        print(f"INCONCLUSIVE {exc}")
        return 1

    if not args.json:
        print("UWSRE_BINDING head_commit={head_commit} head_tree={head_tree} dirty={dirty_digest} "
              "policy={policy_version}".format(**binding))
    if not args.judge_only:
        for ck in selected:
            try:
                run_one(ck, contract, evdir, binding)
            except (ContractError, OSError, subprocess.SubprocessError) as exc:
                print(f"INCONCLUSIVE {exc}")
                return 1
        # Verdict comes from the directory only, under a binding recomputed AFTER production: a tree
        # that moved during the run makes the fresh evidence STALE instead of self-approving (ADR G-11).
        try:
            binding = compute_binding(ROOT, contract)
        except (ContractError, OSError, subprocess.SubprocessError) as exc:
            print(f"INCONCLUSIVE {exc}")
            return 1
    results, code, lines = judge_dir(evdir, selected, contract, binding)
    if args.json:
        print(json.dumps({"exit": code, "states": {r["id"]: r["state"] for r in results},
                          "reasons": {r["id"]: r["reason"] for r in results}, "binding": binding}, indent=2))
        return code
    for ln in lines:
        print(ln)
    counts = {s: 0 for s in contract["states"]}
    for r in results:
        counts[r["state"]] += 1
    print("UWSRE_STATES " + " ".join(f"{k}={v}" for k, v in counts.items()))
    if args.only:
        print("NOTE: a subset exit code is not a campaign verdict")
        print(f"UWSRE_SUBSET_EXIT={code}")
    else:
        print(f"UWSRE_EXIT={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
