"""UWSRE phase 6: the done-gate verdict over security-scan evidence bound to the source tree.

`judge(record, binding)` reads only the evidence fields and the CURRENT binding. It never trusts
`claimed_state` (an agent-written PASS satisfies nothing), invalidates evidence whose binding no
longer matches the tree, dependency state or policy version, and never averages: any FINDINGS
outcome is FAIL, absence or an unchecked scan is UNKNOWN, never PASS.
"""
from __future__ import annotations

import json
from pathlib import Path

CONTRACT = Path(__file__).resolve().parents[2] / ".planning" / "workstreams" / "uwsre" / "ADR-001-contract.json"
DEFAULT_STALE_ON = ("head_tree", "dirty_digest", "dependency_digest", "policy_version")


def _stale_fields() -> tuple:
    try:
        return tuple(json.loads(CONTRACT.read_text(encoding="utf-8"))["binding_stale_on"])
    except Exception:  # noqa: BLE001 -- absent contract falls back to the closed default, never to "fresh"
        return DEFAULT_STALE_ON


def _outcome(record: dict):
    for o in record.get("observations") or []:
        if isinstance(o, dict) and o.get("name") == "scan_outcome":
            return o.get("observed")
    return None


def judge(record, binding) -> str:
    """PASS | FAIL | STALE | UNKNOWN | INCONCLUSIVE for one scan evidence record against the current binding."""
    if not isinstance(record, dict) or not isinstance(binding, dict):
        return "UNKNOWN"
    bound = record.get("binding")
    if not isinstance(bound, dict):
        return "INCONCLUSIVE"
    if any(bound.get(f) != binding.get(f) for f in _stale_fields()):
        return "STALE"
    outcome = _outcome(record)
    if outcome == "FINDINGS":
        return "FAIL"
    if outcome == "CLEAN":
        obs = record.get("observations")
        ok = isinstance(obs, list) and obs and all(isinstance(o, dict) and o.get("ok") is True for o in obs)
        return "PASS" if ok and record.get("exit_code") == 0 else "INCONCLUSIVE"
    return "UNKNOWN"


# ---- repo-level wiring (phase 6): the binding is recomputed from the repo, never read from the evidence ----
import hashlib
import shutil
import subprocess

EVIDENCE_REL = Path(".uwsre") / "security-scan-evidence.json"
POLICY_FILE = Path(__file__).resolve().parents[2] / "vault" / "knowledge_base" / "security_standards" / "semgrep" / "uwsre-web.yml"
LOCKNAMES = {"requirements.txt", "poetry.lock", "Pipfile.lock", "uv.lock", "pdm.lock", "package-lock.json",
             "yarn.lock", "pnpm-lock.yaml", "go.mod", "Cargo.lock", "Gemfile.lock", "composer.lock", "pom.xml",
             "gradle.lockfile", "packages.lock.json"}
_SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".uwsre"}


def _git(repo: Path, *args: str):
    exe = shutil.which("git") or "git"
    try:
        r = subprocess.run([exe, "-C", str(repo), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def current_binding(repo) -> dict | None:
    """Binding of the repo NOW: committed tree, dirty digest (ignores .uwsre/), lockfile digest, policy version.
    None when the repo is not a git work tree (nothing to bind to, so nothing can be judged fresh)."""
    repo = Path(repo)
    tree = _git(repo, "rev-parse", "HEAD^{tree}")
    status = _git(repo, "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude).uwsre")
    if tree is None or status is None:
        return None
    dirty = hashlib.sha256(status.encode())
    for line in sorted(status.splitlines()):
        # porcelain gives the path only: bind the CONTENT too, or a second edit to an already-modified file stays "fresh"
        rel = (line.split(None, 1) + [""])[1].split(" -> ")[-1].strip().strip('"')   # _git strips the first line's leading space
        try:
            dirty.update(b"\0" + rel.encode() + b"\0" + (repo / rel).read_bytes())
        except OSError:
            dirty.update(b"\0" + rel.encode() + b"\0<unreadable-or-deleted>")
    dep = hashlib.sha256()
    import os
    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP)
        for f in sorted(files):
            if f in LOCKNAMES:
                p = Path(root, f)
                dep.update(p.relative_to(repo).as_posix().encode() + b"\0" + p.read_bytes())
    try:
        policy = hashlib.sha256(POLICY_FILE.read_bytes()).hexdigest()[:12]
    except OSError:
        policy = ""
    return {"head_tree": tree, "dirty_digest": dirty.hexdigest() if status else "clean",
            "dependency_digest": dep.hexdigest(), "policy_version": policy}


def judge_repo(repo) -> tuple:
    """(state, detail) for the repo's committed scan evidence against the binding recomputed now."""
    repo = Path(repo)
    cur = current_binding(repo)
    if cur is None:
        return "UNKNOWN", "not a git work tree: no binding to judge against"
    path = repo / EVIDENCE_REL
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "UNKNOWN", "no readable scan evidence at %s (run tools/security_scan.py --bind-repo --evidence-out)" % EVIDENCE_REL.as_posix()
    state = judge(rec, cur)
    return state, "security scan evidence judged %s against the current tree binding" % state
