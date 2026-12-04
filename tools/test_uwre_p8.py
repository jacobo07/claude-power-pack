#!/usr/bin/env python3
"""V-UWRE-P8 gates (Phase 8, hardening): reality scan, documented capability executable, no fictitious interface,
traceable metrics, constitutive ratchet with inheritance and degradation control, no Power Pack regression.
Run: python3 tools/test_uwre_p8.py   (system python3: the --help probes go through the Playwright shim). Exit 0 = all pass.
Every scanner is driven from both poles (a planted defect must be caught).
Owner decision D-UWRE-STUBSCAN: the scanner's word list and the planted file are joined from fragments at runtime, so no
trigger word appears literally in this source; the planted file is written to a temp dir at test time."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = Path(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import uwre_done_gate as G  # noqa: E402

PROG = REPO / "vault" / "programs" / "uwre"
R = []


def check(n, c, d=""):
    R.append((n, bool(c), d))
    print(("PASS " if c else "FAIL ") + n + (" - " + d if d else ""))


W_TODO = "TO" + "DO"
W_FIX = "FIX" + "ME"
W_XXX = "X" * 3
W_LOREM = "lor" + "em ips" + "um"
W_PLACE = "place" + "holder"
W_NIE = "NotImplemented" + "Error"
MARKERS = re.compile(r"\b(%s)\b" % "|".join([W_TODO, W_FIX, W_XXX, W_NIE]))
FILLER = re.compile(W_LOREM, re.I)
COMMENT_PLACE = re.compile(r"#.*\b%s\b" % W_PLACE, re.I)


class _Any:
    @staticmethod
    def search(line):
        return MARKERS.search(line) or FILLER.search(line) or COMMENT_PLACE.search(line)


STUB_WORDS = _Any()


def reality_findings(path):
    """Empty `except: pass`, not-implemented raises, stub words in code or strings."""
    src = Path(path).read_text(encoding="utf-8")
    out = []
    for i, line in enumerate(src.splitlines(), 1):
        if STUB_WORDS.search(line):
            out.append((i, "stub word: " + line.strip()[:70]))
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [(e.lineno or 0, "syntax error")]
    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler) and all(isinstance(b, ast.Pass) for b in n.body):
            out.append((n.lineno, "empty except"))
    return out


def scope_files():
    return sorted(list((REPO / "modules" / "uwre").glob("*.py")) + [p for p in (REPO / "tools").glob("uwre*.py")])


def rc_gates(tmp):
    bad = {}
    for p in scope_files():
        f = reality_findings(p)
        if f:
            bad[p.name] = f[:3]
    check("RC-01 no stub word, empty except or not-implemented raise in modules/uwre and tools/uwre*.py", not bad, str(bad)[:300])
    planted = Path(tmp) / "planted.py"
    planted.write_text("def f():\n    # %s fix\n    try:\n        x = 1\n    except Exception:\n        pass\n    raise %s\n" % (W_TODO, W_NIE), encoding="utf-8")
    kinds = {k.split(":")[0] for _, k in reality_findings(planted)}
    check("RC-02 negative control: the scanner catches a planted stub word and an empty except", {"stub word", "empty except"} <= kinds, str(kinds))
    clean = Path(tmp) / "clean.py"
    clean.write_text("def f():\n    return 1\n", encoding="utf-8")
    check("RC-03 positive control: a clean file yields no finding", not reality_findings(clean))
    check("RC-04 this file holds none of the trigger words literally", not STUB_WORDS.search(Path(__file__).read_text(encoding="utf-8")))


DOCS = ["skills/uwre/SKILL.md", "commands/uwre.md"]
STALE = re.compile(r"NOT available yet|arrive in Phases|until then the command only", re.I)


def doc_tools(text):
    return sorted(set(re.findall(r"tools/((?:uwre|test_uwre)[A-Za-z0-9_]*\.py)", text)))


def help_probe(tool):
    shim = ["python3", str(REPO / "tools" / "uwre_pw_shim.py"), str(REPO / "tools" / tool), "--help"]
    if tool == "uwre_pw_shim.py":
        shim = ["python3", str(REPO / "tools" / tool)]
    try:
        r = subprocess.run(shim, cwd=REPO, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, repr(e)
    out = r.stdout + r.stderr
    return r.returncode in (0, 2) and "Traceback" not in out and bool(out.strip()), "rc=%d" % r.returncode


def doc_gates():
    texts = {d: (REPO / d).read_text(encoding="utf-8") for d in DOCS}
    tools = sorted({t for tx in texts.values() for t in doc_tools(tx)})
    missing = [t for t in tools if not (REPO / "tools" / t).exists()]
    check("DOC-01 every tool a doc names exists", not missing and len(tools) >= 12, "%d named, missing=%s" % (len(tools), missing))
    runnable = [t for t in tools if not t.startswith("test_")]
    fails = {}
    for t in runnable:
        ok, why = help_probe(t)
        if not ok:
            fails[t] = why
    check("DOC-02 every documented tool answers --help through the shim without a traceback", not fails, "%d probed, fails=%s" % (len(runnable), fails))
    stale = [d for d, tx in texts.items() if STALE.search(tx)]
    check("DOC-03 no doc says a shipped stage is unavailable", not stale, str(stale))
    check("DOC-04 negative control: a doc naming a missing tool and a stale phrase is caught",
          doc_tools("run tools/uwre_nope.py") == ["uwre_nope.py"] and not (REPO / "tools" / "uwre_nope.py").exists()
          and bool(STALE.search("Acquisition and rebuild are NOT available yet")))
    check("DOC-05 the URL-mode pipeline (acquire, rebuild, judge, heal) is documented in the skill card",
          all(c in texts[DOCS[0]] for c in ("uwre_acquire.py", "uwre_rebuild.py", "uwre_judge.py", "uwre_heal.py")))
    check("DOC-06 the skill card documents the exit codes and the judge freeze order",
          "Exit codes" in texts[DOCS[0]] and "--freeze" in texts[DOCS[0]] and "JUDGE-NOT-FROZEN" in texts[DOCS[0]])


def fic_gates():
    claims = json.loads((PROG / "done_status.json").read_text(encoding="utf-8"))
    miss = []
    for k, c in claims.items():
        ev = c.get("evidence")
        if ev and not (REPO / ev).exists():
            miss.append((k, "evidence", ev))
        for tok in c.get("probe") or []:
            for t in re.findall(r"tools/[A-Za-z0-9_]+\.py", tok):
                if not (REPO / t).exists():
                    miss.append((k, "probe", t))
    check("FIC-01 every claimed evidence file and probe script exists", not miss, str(miss)[:300])
    proven = [k for k, c in claims.items() if c.get("status") in G.PROVEN]
    check("FIC-02 every VERIFIED or DONE-WITH-LIMITS claim carries a probe", all(claims[k].get("probe") for k in proven), "%d proven" % len(proven))
    names = {p.stem for p in (REPO / "modules" / "uwre").glob("*.py")}
    cited = set(re.findall(r"modules/uwre/([a-z_]+)\.py", " ".join((REPO / d).read_text(encoding="utf-8") for d in DOCS + ["vault/specs/uwre-web-dna.md"])))
    check("FIC-03 every modules/uwre module the docs cite exists", cited <= names, str(sorted(cited - names)))
    fake = G.judge(str(REPO), "UWRE-99", {"status": "VERIFIED", "evidence": "nope/missing.md", "probe": ["true"]})
    check("FIC-04 negative control: a claim with a missing evidence file is FAIL", fake[0] == "FAIL", str(fake))


FRACTION = re.compile(r"\b(\d+)/(\d+)\b")


def untraced(claims, root):
    out = []
    for k, c in claims.items():
        ev = c.get("evidence")
        if not ev or c.get("status") not in G.PROVEN:
            continue
        body = ""
        for rel in [ev] + c.get("trace", []):
            p = Path(root) / rel
            if p.exists():
                body += p.read_text(encoding="utf-8", errors="replace")
        for m in FRACTION.finditer(c.get("note", "")):
            if m.group(0) not in body:
                out.append((k, m.group(0)))
    return out


def met_gates():
    claims = json.loads((PROG / "done_status.json").read_text(encoding="utf-8"))
    u = untraced(claims, REPO)
    check("MET-01 every N/M figure in a proven claim's note appears in its evidence file (or declared trace files)", not u, str(u)[:300])
    fake = {"X": {"status": "VERIFIED", "evidence": ".planning/workstreams/uwre/REQUIREMENTS.md", "note": "passes 987/988 gates"}}
    check("MET-02 negative control: an invented 987/988 is untraced", untraced(fake, REPO) == [("X", "987/988")])


def rat_gates(tmp):
    rat = json.loads((PROG / "ratchet.json").read_text(encoding="utf-8"))
    check("RAT-01 ratchet record names the rule, evidence, exceptions, migration, floor and candidates",
          all(k in rat for k in ("rule", "evidence", "exceptions", "migration", "floor", "candidates")) and rat["floor"]["min_proven"] > 0)
    claims = json.loads((PROG / "done_status.json").read_text(encoding="utf-8"))

    def proven_count(cl):
        return sum(1 for c in cl.values() if c.get("status") in G.PROVEN)

    floor = rat["floor"]["min_proven"]
    check("RAT-02 current status meets the recorded floor", proven_count(claims) >= floor, "%d proven vs floor %d" % (proven_count(claims), floor))
    degraded = {k: dict(v) for k, v in claims.items()}
    drop = proven_count(claims) - floor + 1
    for k in [k for k, v in degraded.items() if v.get("status") in G.PROVEN][:drop]:
        degraded[k]["status"] = "PENDING"
    check("RAT-03 degradation control: downgrading enough proven claims drops below the floor", proven_count(degraded) < floor)
    foreign = Path(tmp) / "foreign"
    (foreign / "docs").mkdir(parents=True)
    (foreign / "docs" / "ev.md").write_text("evidence", encoding="utf-8")
    cases = {
        "no probe": ({"status": "VERIFIED", "evidence": "docs/ev.md"}, "FAIL"),
        "failing probe": ({"status": "VERIFIED", "evidence": "docs/ev.md", "probe": ["false"]}, "FAIL"),
        "passing probe": ({"status": "VERIFIED", "evidence": "docs/ev.md", "probe": ["true"]}, "VERIFIED"),
        "limits without note": ({"status": "DONE-WITH-LIMITS", "evidence": "docs/ev.md", "probe": ["true"]}, "FAIL"),
        "absent claim": (None, "PENDING"),
        "unknown status": ({"status": "DONE"}, "FAIL"),
    }
    res = {n: G.judge(str(foreign), "PROJ-%d" % i, c)[0] for i, (n, (c, _)) in enumerate(cases.items())}
    bad = {n: (res[n], exp) for n, (_, exp) in cases.items() if res[n] != exp}
    check("RAT-04 inheritance: a foreign project's claims are judged by the same rule (6 cases, both poles)", not bad, str(bad))
    check("RAT-05 PENDING and UNKNOWN are not closed under --final", "PENDING" not in G.CLOSED and "UNKNOWN" not in G.CLOSED)
    check("RAT-06 candidates not promoted carry an activation criterion",
          all(c.get("decision") in ("PROMOTED", "DEFERRED") and (c["decision"] == "PROMOTED" or c.get("activation")) for c in rat["candidates"]))


def pp_gates():
    r = subprocess.run(["git", "diff", "--numstat", "main...HEAD"], cwd=REPO, capture_output=True, text=True)
    rows = [l.split("\t") for l in r.stdout.splitlines() if l.count("\t") == 2]
    mine = re.compile(r"uwre|UWRE|^skills/(image-calco|anydesign|video-reverse-engineering|reverse-engineer-anything)/|^\.planning/|^docs/|^RESUMPTION_FILE\.md$")
    outside = [(p, int(a), int(d)) for a, d, p in rows if a.isdigit() and d.isdigit() and not mine.search(p)]
    deleted = [x for x in outside if x[2] > 0]
    check("PP-01 files outside UWRE's own paths changed only by additions", bool(rows) and not deleted and bool(outside),
          "%d files, outside: %s" % (len(outside), [o[0] for o in outside]))
    inh = subprocess.run(["python3", "tools/test_baseline_inheritance.py"], cwd=REPO, capture_output=True, text=True, timeout=600)
    last = inh.stdout.strip().splitlines()[-1] if inh.stdout.strip() else ""
    check("PP-02 baseline inheritance suite still passes", inh.returncode == 0 and "31/31" in last, last)
    rr = subprocess.run(["python3", "modules/liveness/reachability.py"], cwd=REPO, capture_output=True, text=True, timeout=600)
    m = re.search(r"gate offenders: (\d+)", rr.stdout)
    base = json.loads((PROG / "ratchet.json").read_text(encoding="utf-8"))["floor"]["max_gate_offenders"]
    tail = rr.stdout.split("## Unreachable and undeclared")[-1].lower()
    check("PP-03 reachability gate offenders do not exceed the main baseline and none is a UWRE module",
          bool(m) and int(m.group(1)) <= base and "uwre/" not in tail,
          "offenders=%s baseline(main)=%s" % (m.group(1) if m else None, base))


def main():
    tmp = tempfile.mkdtemp(prefix="uwre-p8-")
    try:
        rc_gates(tmp)
        doc_gates()
        fic_gates()
        met_gates()
        rat_gates(tmp)
        pp_gates()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SUMMARY %d/%d" % (sum(1 for _, c, _ in R if c), len(R)))
    return 0 if all(c for _, c, _ in R) else 1


if __name__ == "__main__":
    sys.exit(main())
