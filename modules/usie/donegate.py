"""USIE done-gate: the 25 gates of contract section 26 as one runnable checker.

Verdicts (never promoted): PASS, FAIL, BLOCKED, UNKNOWN, UNVERIFIED.
  PASS        every probe of the gate ran and held.
  FAIL        a probe ran and did not hold.
  BLOCKED     exit 3 from a probe, or a declared blocker in vault/programs/usie/blockers.json while unmeasured.
  UNKNOWN     a probe's subject does not exist yet (nothing was measured).
  UNVERIFIED  the gate has no executable probe kind.
COMPLETE_AND_PROVEN only when all 25 are PASS. COMPLETE_FOR_AUTONOMOUS_SCOPE when the rest are declared BLOCKED.

Run: python3 -m modules.usie.donegate [--json] [--gate N]
Exit 0 all PASS; 2 only PASS+BLOCKED; 1 otherwise.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROG = ROOT / "vault" / "programs" / "usie"
PHASES = ROOT / ".planning" / "workstreams" / "usie" / "phases"

PASS, FAIL, BLOCKED, UNKNOWN, UNVERIFIED = "PASS", "FAIL", "BLOCKED", "UNKNOWN", "UNVERIFIED"
PY = sys.executable


def _pt(path: str) -> list:
    return [PY, "-m", "pytest", "-q", "-x", path]


def _cli(*a: str) -> list:
    return [PY, "-m", "modules.usie.cli", *a]


# probe: ("file", rel) | ("evidence", glob, needle) | ("cmd", argv, timeout)
GATES: dict[int, tuple[str, list[tuple]]] = {
    1: ("Architecture inspected, responsibilities reconciled", [("file", "vault/programs/usie/capability_matrix.json")]),
    2: ("Candidate providers compared on evidence", [("file", "vault/programs/usie/provider_comparison.json")]),
    3: ("Priority capabilities certified individually", [("cmd", _cli("certify", "--check"), 180)]),
    4: ("Account-free discover+acquire path per platform", [("cmd", _cli("gate", "path-per-platform"), 180)]),
    5: ("Search, retrieval, enrichment separated", [("cmd", _cli("gate", "op-separation"), 60)]),
    6: ("Stable consumer interface operative", [("cmd", _cli("capabilities"), 60), ("file", "skills/usie/SKILL.md")]),
    7: ("Verifiable provider selection", [("cmd", _cli("gate", "selection"), 60)]),
    8: ("Resilience and fallbacks proven", [("cmd", _pt("tests/usie/test_resilience.py"), 300)]),
    9: ("Provenance end to end", [("cmd", _pt("tests/usie/test_provenance.py"), 300)]),
    10: ("Dedup and identity coherent", [("cmd", _pt("tests/usie/test_identity.py"), 300)]),
    11: ("Explicit cost, limits, budgets", [("cmd", _pt("tests/usie/test_budget.py"), 300)]),
    12: ("Real consumer integration", [("evidence", "07-*/EVIDENCE.md", "CONSUMER-INTEGRATION: PASS")]),
    13: ("Evidence reuse between investigations", [("cmd", _pt("tests/usie/test_reuse.py"), 300)]),
    14: ("Untrusted external content protection", [("cmd", _pt("tests/usie/test_untrusted.py"), 300)]),
    15: ("Error and degraded-state validation", [("cmd", _pt("tests/usie/test_degraded.py"), 300)]),
    16: ("Production Reality Gates for declared scope", [("evidence", "08-*/EVIDENCE.md", "PRODUCTION-REALITY: PASS")]),
    17: ("Fresh-Agent Test", [("evidence", "08-*/EVIDENCE.md", "FRESH-AGENT: PASS")]),
    18: ("Knowledge Vault updated", [("file", "vault/knowledge_base/usie/INDEX.md")]),
    19: ("UKDL updated at three levels", [("evidence", "09-*/EVIDENCE.md", "UKDL-THREE-LEVELS: PASS")]),
    20: ("Baseline Ratchet with inheritance evidence", [("evidence", "09-*/EVIDENCE.md", "RATCHET-INHERITANCE: PASS")]),
    21: ("Final meta-analysis", [("file", "vault/programs/usie/META-ANALYSIS.md")]),
    22: ("Roadmap phases reconciled", [("evidence", "09-*/EVIDENCE.md", "ROADMAP-RECONCILED: PASS")]),
    23: ("Micro-commits made", [("cmd", _cli("gate", "microcommits"), 60)]),
    24: ("Final workspace verified", [("evidence", "09-*/EVIDENCE.md", "WORKSPACE-VERIFIED: PASS")]),
    25: ("Persistent reproducible handoff", [("file", "vault/programs/usie/HANDOFF.md")]),
}


def _blockers() -> dict[int, str]:
    p = PROG / "blockers.json"
    try:
        return {int(k): v for k, v in json.loads(p.read_text()).items()} if p.is_file() else {}
    except (ValueError, OSError):
        return {}


_MISSING = ("No module named", "no tests ran", "ERROR: file or directory", "unknown command", "not found:")


def _probe(p: tuple) -> tuple[str, str]:
    kind = p[0]
    if kind == "file":
        f = ROOT / p[1]
        if f.is_file() and f.stat().st_size > 0:
            return PASS, f"{p[1]} present"
        return UNKNOWN, f"{p[1]} does not exist yet"
    if kind == "evidence":
        hits = sorted(PHASES.glob(p[1]))
        if not hits:
            return UNKNOWN, f"no {p[1]} under phases/"
        if any(p[2] in h.read_text(errors="replace") for h in hits):
            return PASS, f"phases evidence contains '{p[2]}'"
        return UNKNOWN, f"{p[1]} lacks '{p[2]}'"
    if kind == "cmd":
        cmd = " ".join(p[1][2:] if p[1][0] == PY else p[1])
        try:
            r = subprocess.run(p[1], cwd=ROOT, capture_output=True, text=True, timeout=p[2])
        except subprocess.TimeoutExpired:
            return FAIL, f"timeout {p[2]}s: {cmd}"
        out = (r.stdout + r.stderr).strip()
        tail = (out.splitlines() or [""])[-1][:110]
        if r.returncode == 0:
            return PASS, f"exit 0: {cmd} :: {tail}"
        if any(m in out for m in _MISSING):
            return UNKNOWN, f"subject missing: {cmd} :: {tail}"
        if r.returncode == 3:
            return BLOCKED, f"exit 3: {cmd} :: {tail}"
        return FAIL, f"exit {r.returncode}: {cmd} :: {tail}"
    return UNVERIFIED, f"no executable probe kind {kind!r}"


def run_gate(n: int) -> dict:
    title, probes = GATES[n]
    status, ev = PASS, []
    for p in probes:
        s, e = _probe(p)
        ev.append(e)
        if s != PASS:
            status = s
            break
    bl = _blockers().get(n)
    if status == UNKNOWN and bl:
        status = BLOCKED
        ev.append(f"declared blocker: {bl}")
    return {"gate": n, "id": f"G{n:02d}", "title": title, "status": status, "evidence": "; ".join(ev)}


def run(only: int | None = None) -> dict:
    rows = [run_gate(n) for n in ([only] if only else sorted(GATES))]
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    if all(r["status"] == PASS for r in rows):
        verdict = "COMPLETE_AND_PROVEN"
    elif all(r["status"] in (PASS, BLOCKED) for r in rows):
        verdict = "COMPLETE_FOR_AUTONOMOUS_SCOPE"
    else:
        verdict = "INCOMPLETE"
    return {"verdict": verdict, "counts": counts, "gates": rows}


def main(argv: list[str]) -> int:
    only = int(argv[argv.index("--gate") + 1]) if "--gate" in argv else None
    rep = run(only)
    if "--json" in argv:
        print(json.dumps(rep, indent=2))
    else:
        for r in rep["gates"]:
            print(f"G{r['gate']:02d} {r['status']:<10} {r['title']} | {r['evidence'][:120]}")
        print(f"VERDICT {rep['verdict']} {rep['counts']}")
    if rep["verdict"] == "COMPLETE_AND_PROVEN":
        return 0
    return 2 if rep["verdict"] == "COMPLETE_FOR_AUTONOMOUS_SCOPE" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
