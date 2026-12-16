"""UWSRE phase 6 fixture proof with the REAL scanners (semgrep + osv-scanner).

For each fixture pair in tests/fixtures/uwsre/manifest.json, in a throwaway git repo OUTSIDE any `tests/`
directory (semgrep ignores `tests/` by default, which silently turns every fixture CLEAN):
  vulnerable -> the scanner reports the actual defect class (rule metadata / advisory alias), judge FAIL
  corrected  -> that defect is absent, judge PASS
  mutant     -> the corrected file with the defect put back is flagged again (faithful mutant rejected)
Instrument self-proof: a stub scanner that reports nothing is rejected on the vulnerable pole, and a missing
scanner is UNCHECKED (judge UNKNOWN), never CLEAN. Evidence is bound to the fixture tree (uwsre-evidence/1) and
judged by modules.done_gate.security_evidence.judge; an agent-written PASS satisfies nothing.

Needs network (semgrep p/default fetch, OSV queries). Exit 0 only when every observation holds.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import security_scan as ss  # noqa: E402
from modules.done_gate.security_evidence import judge  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "uwsre"
RULES = ROOT / "vault" / "knowledge_base" / "security_standards" / "semgrep" / "uwsre-web.yml"
SECRET_VALUE = "uwsre-render-" + "x" * 12  # not secret-shaped for any firewall; rendered at run time only
DEFECT_RULE = {"xss-reflected": "uwsre.wsgi-reflected-xss", "hardcoded-secret": "uwsre.hardcoded-credential-literal",
               "missing-authz": "uwsre.mutating-handler-without-authorization"}
MUTANTS = {  # corrected file -> the same file with the defect put back
    "xss-reflected": lambda t: t.replace("html.escape(q.get(\"name\", [\"world\"])[0])", "q.get(\"name\", [\"world\"])[0]"),
    "hardcoded-secret": lambda t: t.replace('os.environ["API_TOKEN"]', '"%s"' % SECRET_VALUE),
    "missing-authz": lambda t: t.replace('    require_role(request, "admin")\n', ""),
    "vulnerable-dependency": lambda t: t.replace("4.17.21", "4.17.15"),
}
obs: list[tuple[str, bool, str]] = []


def ob(name: str, ok: bool, detail: str) -> None:
    obs.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + f"{name}: {detail}")


def git(repo: Path, *a: str) -> str:
    r = subprocess.run([ss._git(), "-C", str(repo), "-c", "user.name=uwsre", "-c", "user.email=uwsre@example.invalid",
                        *a], check=True, capture_output=True, text=True)
    return r.stdout.strip()


def make_repo(files: dict[str, str]) -> tuple[Path, str, dict]:
    """Throwaway repo: base commit (README only), then the fixture commit. Returns (repo, base, binding)."""
    repo = Path(tempfile.mkdtemp(prefix="uwsre-proof-")) / "proj"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "README.md").write_text("fixture proof\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "fixture")
    locks = sorted(rel for rel in files if Path(rel).name in ss.LOCKFILES)
    dep = hashlib.sha256("".join(files[k] for k in locks).encode()).hexdigest() if locks else ""
    binding = {"head_tree": git(repo, "rev-parse", "HEAD^{tree}"), "dirty_digest": "clean",
               "dependency_digest": dep, "policy_version": hashlib.sha256(RULES.read_bytes()).hexdigest()[:12]}
    return repo, base, binding


def osv_aliases(repo: Path, osv: Path, lock: str) -> set[str]:
    r = subprocess.run([str(osv), "scan", "source", "--format", "json", "--lockfile", lock], cwd=repo,
                       capture_output=True, text=True, timeout=120)
    ids: set[str] = set()
    try:
        for res in json.loads(r.stdout).get("results") or []:
            for pkg in res.get("packages") or []:
                for v in pkg.get("vulnerabilities") or []:
                    ids.add(v["id"])
                    ids.update(v.get("aliases") or [])
    except ValueError:
        pass
    return ids


def detected(cls: str, res: dict, repo: Path, osv: Path, pair: dict, lock: str | None) -> bool:
    """Defect-scoped: did the scanners report THIS defect class (not merely 'something')?"""
    if cls == "vulnerable-dependency":
        want = set(pair["advisories"]["lodash"]["ids"])
        return bool(want & osv_aliases(repo, osv, lock))
    return any(f["rule"].endswith(DEFECT_RULE[cls]) for f in res["sast"]["findings"])


def evidence(cls: str, hit: bool, res: dict, binding: dict) -> dict:
    rec = ss.evidence_record(res, binding, f"V-UWSRE-SCAN-PROOF-{cls}")
    base = rec["observations"][0]["observed"]  # UNCHECKED stays UNCHECKED: a scanner that did not run proves nothing
    outcome = "UNCHECKED" if base == "UNCHECKED" else ("FINDINGS" if hit else "CLEAN")
    ok = outcome == "CLEAN"
    rec["observations"] = [{"name": "scan_outcome", "expected": "CLEAN", "observed": outcome, "ok": ok}]
    rec["exit_code"] = 0 if ok else 1
    rec["claimed_state"] = "PASS" if ok else "FAIL"
    return rec


def run_pole(cls: str, pair: dict, text: str, relname: str, semgrep: Path, osv: Path):
    lock = relname if relname in ss.LOCKFILES else None
    repo, base, binding = make_repo({relname: text})
    try:
        res = ss.scan(repo, base, osv, semgrep, rules=(RULES,))
        hit = detected(cls, res, repo, osv, pair, lock)
        return res, hit, evidence(cls, hit, res, binding), binding
    finally:
        shutil.rmtree(repo.parent, ignore_errors=True)


def main() -> int:
    semgrep, osv = ss.SEMGREP_DEFAULT, ss.OSV_DEFAULT
    for tool in (semgrep, osv):
        if not Path(tool).is_file():
            ob("scanner-present", False, f"{tool} missing; set $SEMGREP_BIN/$OSV_SCANNER_BIN (UNCHECKED, not CLEAN)")
            return 2
    man = json.loads((FIX / "manifest.json").read_text(encoding="utf-8"))
    for pair in man["pairs"]:
        cls = pair["class"]
        vul = (FIX / pair["vulnerable"]).read_text(encoding="utf-8")
        safe = (FIX / pair["safe"]).read_text(encoding="utf-8")
        name = Path(pair["safe"]).name
        if pair.get("render"):
            vul = vul.replace(pair["render"]["token"], SECRET_VALUE)
        res, hit, rec, binding = run_pole(cls, pair, vul, name, semgrep, osv)
        ob(f"{cls}-vulnerable-flagged-for-the-actual-defect", hit and res["verdict"] == "MEASURED",
           f"verdict={res['verdict']} hit={hit}")
        ob(f"{cls}-vulnerable-judged-FAIL", judge(rec, binding) == "FAIL", f"judge={judge(rec, binding)}")
        res, hit, rec, binding = run_pole(cls, pair, safe, name, semgrep, osv)
        ob(f"{cls}-corrected-clean-for-that-defect", (not hit) and res["verdict"] == "MEASURED", f"hit={hit}")
        ob(f"{cls}-corrected-judged-PASS", judge(rec, binding) == "PASS", f"judge={judge(rec, binding)}")
        stale = dict(binding, head_tree="0" * 40)
        ob(f"{cls}-evidence-stale-on-other-tree", judge(rec, stale) == "STALE", f"judge={judge(rec, stale)}")
        forged = dict(rec, observations=[{"name": "scan_outcome", "expected": "CLEAN", "observed": "FINDINGS",
                                          "ok": False}], claimed_state="PASS")
        ob(f"{cls}-agent-written-PASS-satisfies-nothing", judge(forged, binding) == "FAIL", f"judge={judge(forged, binding)}")
        mutant = MUTANTS[cls](safe)
        ob(f"{cls}-mutant-differs-from-corrected", mutant != safe, "mutation applied")
        res, hit, rec, binding = run_pole(cls, pair, mutant, name, semgrep, osv)
        ob(f"{cls}-mutant-rejected", hit and judge(rec, binding) == "FAIL", f"hit={hit} judge={judge(rec, binding)}")
    # instrument self-proof: a scanner that sees nothing must be caught by the vulnerable pole
    stub = Path(tempfile.mkdtemp(prefix="uwsre-stub-")) / "stub.sh"
    stub.write_text('#!/bin/sh\necho \'{"results":[],"errors":[]}\'\nexit 0\n', encoding="utf-8")
    stub.chmod(0o755)
    try:
        pair = next(p for p in man["pairs"] if p["class"] == "xss-reflected")
        text = (FIX / pair["vulnerable"]).read_text(encoding="utf-8")
        res, hit, rec, binding = run_pole("xss-reflected", pair, text, "handler.py", stub, osv)
        ob("blind-scanner-mutant-rejected", not hit, f"stub scanner hit={hit} (vulnerable pole fails under the mutant)")
        res, hit, rec, binding = run_pole("xss-reflected", pair, text, "handler.py", Path("/nonexistent/semgrep"),
                                          Path("/nonexistent/osv"))
        ob("missing-scanner-is-unchecked-not-clean", judge(rec, binding) == "UNKNOWN",
           f"verdict={res['verdict']} judge={judge(rec, binding)}")
    finally:
        shutil.rmtree(stub.parent, ignore_errors=True)
    bad = [n for n, ok, _ in obs if not ok]
    print(f"UWSRE_SCAN_PROOF {len(obs) - len(bad)}/{len(obs)} ok")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
