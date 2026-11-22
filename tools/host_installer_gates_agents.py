#!/usr/bin/env python3
"""V-HI-AGENTS-* gates (plan 02-03): the compiled global and repo AGENTS.md.

Discovered by tools/test_host_installer.py through the host_installer_gates_*.py glob.
Every guard is driven from both poles (a control or a mutant that must go RED). Temp repos and homes only.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import host_installer_gate_kit as kit  # noqa: E402

PP = kit.PP
KERNEL_REL = "mods/cpp-cognitive-runtime/kernel/HARD-RULES-DIGEST.md"
DOCS_REL = ".planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-DOCS.md"
AGENTS_PY = "modules/host_interop/agents_md.py"
SHA_RE = re.compile(rb"cpp-agents-sha (global|repo): ([0-9a-f]{12})")
TS_RE = re.compile(rb"\d{4}-\d{2}-\d{2}[T ]\d{1,2}:\d{2}")

# Mutation anchors (each occurs exactly once in agents_md.py; an inapplicable mutant is itself a FAIL).
M_PARSE = ("    return _bytes_of(m)  # PARSE-RESULT", "    return 32768  # PARSE-RESULT")
M_KERNEL = ("    if budget is not None and len(data) > budget:  # BUDGET-CHECK-KERNEL", "    if False:  # BUDGET-CHECK-KERNEL")
M_REPO_OFF = ("    if len(data) > budget:  # BUDGET-CHECK-REPO", "    if False:  # BUDGET-CHECK-REPO")
M_NODROP = ("    for victim in order:  # DROP-LOOP", "    for victim in []:  # DROP-LOOP")
M_CUT = ("    if len(data) > budget:  # BUDGET-CHECK-REPO",
         "    data = data[:budget]\n    if len(data) > budget:  # BUDGET-CHECK-REPO")
M_NOFIT = ("        if len(build(kept)) <= budget:  # FIT-CHECK", "        if True:  # FIT-CHECK")


# --------------------------------------------------------------------------- fixtures and helpers

def fixture_repo(kernel=None, docs_sub=None, claude=None, muts=(), agents=None):
    """Temp repo (kit.make_temp_repo) plus the kernel, 01-DOCS.md and CLAUDE.md the compiler reads."""
    repo = kit.make_temp_repo()
    kp = repo / KERNEL_REL
    kp.parent.mkdir(parents=True, exist_ok=True)
    kp.write_bytes(kernel if kernel is not None else (PP / KERNEL_REL).read_bytes())
    dp = repo / DOCS_REL
    dp.parent.mkdir(parents=True, exist_ok=True)
    text = (PP / DOCS_REL).read_text(encoding="utf-8")
    dp.write_bytes((docs_sub(text) if docs_sub else text).encode("utf-8"))
    (repo / "CLAUDE.md").write_bytes(claude if claude is not None else (PP / "CLAUDE.md").read_bytes())
    if agents is not None:
        (repo / "AGENTS.md").write_bytes(agents)
    for old, new in muts:
        kit.apply_mutation(repo, AGENTS_PY, old, new)
    return repo


def sub_row(old, new):
    def f(text):
        out, n = [], 0
        for ln in text.split("\n"):
            if "DOC-AGENTS-3" in ln and old in ln:
                ln, n = ln.replace(old, new), n + 1
            out.append(ln)
        if n != 1:
            raise kit.MutantNotApplicable(f"DOC-AGENTS-3 row substitution {old!r} applied {n}x")
        return "\n".join(out)
    return f


def child(repo, code, home=None):
    """Run `code` in a child python whose cwd is `repo`, with am (agents_md) and ci (codex_installer) imported."""
    pre = (f"import sys, json\nsys.path.insert(0, {str(repo)!r})\n"
           "from modules.host_interop import agents_md as am, codex_installer as ci\n")
    return kit.run_child_code(pre + code, Path(repo), home or kit.make_temp_home())


def result(r):
    for ln in reversed(r.out.splitlines()):
        if ln.startswith("RESULT:"):
            return json.loads(ln[7:])
    return None


def run_install(repo, home):
    r = child(repo, f"rc = ci.run({str(repo)!r}, {str(home)!r}, False)\nprint('RESULT:' + json.dumps({{'rc': rc}}))")
    return r, result(r)


def raises(repo, expr):
    code = (f"try:\n    v = {expr}\n    print('RESULT:' + json.dumps({{'v': v}}))\n"
            "except Exception as e:\n    print('RESULT:' + json.dumps({'exc': type(e).__name__}))\n")
    return result(child(repo, code))


_OUT = ("eff = am.effective_budget('.', None)\n"
        "g = am.compile_global('.', eff)\nd = am.compile_repo_default('.')\n"
        "open('_g.md', 'wb').write(g)\nopen('_r.md', 'wb').write(d)\n"
        "print('RESULT:' + json.dumps({'eff': eff}))\n")


def outputs(repo):
    """(eff, global bytes, repo bytes) compiled inside the repo under test, or None if the compile raised."""
    res = result(child(repo, _OUT))
    if not res:
        return None
    return res["eff"], (Path(repo) / "_g.md").read_bytes(), (Path(repo) / "_r.md").read_bytes()


def has_header(data: bytes, kind: str) -> bool:
    head = data[:1200]
    m = SHA_RE.search(head)
    return bool(m and m.group(1).decode() == kind and b"derived" in head and b"never an authority" in head
                and b"CLAUDE.md" in head and b"HARD-RULES-DIGEST.md" in head)


def split_src(src: bytes):
    """Independent section splitter: (preamble, [(headline_bytes, section_bytes)])."""
    pre, secs = [], []
    for ln in src.replace(b"\r\n", b"\n").splitlines(keepends=True):
        if ln.startswith(b"## "):
            secs.append([ln])
        else:
            (secs[-1] if secs else pre).append(ln)
    return b"".join(pre), [(s[0].rstrip(b"\n"), b"".join(s)) for s in secs]


def grank(headline: bytes) -> int:
    if any(k in headline for k in (b"Activation Criteria", b"Compact Instructions", b"Experience Contract")):
        return 1
    if any(k in headline for k in (b"Mode Selection", b"HARD RULES", b"Prompt Defense", b"Code Review Doctrine",
                                   b"Liveness Standard")):
        return 3
    return 2


def audit_sections(src: bytes, out: bytes):
    """Classify every source section as kept (wholly present), dropped (heading absent) or partial."""
    _, secs = split_src(src)
    lines = set(out.split(b"\n"))
    kept, dropped, partial = [], [], []
    for head, body in secs:
        if body in out:
            kept.append(head)
        elif head in lines:
            partial.append(head)
        else:
            dropped.append(head)
    return kept, dropped, partial


# --------------------------------------------------------------------------- V-HI-AGENTS-GLOBAL

def gate_global():
    g = "V-HI-AGENTS-GLOBAL"
    repo, home = fixture_repo(), kit.make_temp_home()
    r, res = run_install(repo, home)
    target = home / "AGENTS.md"
    kit.check(f"{g}:created", bool(res) and res["rc"] == 0 and target.is_file(),
              "run() created CODEX_HOME/AGENTS.md (rc 0)",
              f"AGENTS.md not created: res={res} out={r.out[-400:]} err={r.err[-400:]}")
    if not target.is_file():
        return
    data = target.read_bytes()
    kernel = (repo / KERNEL_REL).read_bytes().replace(b"\r\n", b"\n")
    kit.check(f"{g}:verbatim", data.endswith(kernel) and len(data) > len(kernel),
              f"kernel digest ({len(kernel)} bytes) appears byte for byte after the header",
              "kernel digest is not verbatim at the end of the global file")
    kit.check(f"{g}:control-changed-kernel", not data.endswith(bytes([kernel[0] ^ 1]) + kernel[1:]),
              "control: a kernel with one byte changed does not compare equal (the comparison can fail)",
              "changed-kernel control still compares equal: the verbatim comparison cannot fail")
    kit.check(f"{g}:header", has_header(data, "global"),
              "generated header: derived, never an authority, names CLAUDE.md and the kernel, carries the global token",
              "header lacks the derived-not-authority statement, the authorities or the cpp-agents-sha global line")
    m = SHA_RE.search(data)
    want = hashlib.sha256(kernel).hexdigest()[:12]
    kit.check(f"{g}:token", bool(m) and m.group(2).decode() == want,
              f"cpp-agents-sha global {want} equals the independently computed sha256 prefix",
              f"token {m.group(2) if m else None} != independent {want}")
    kit.check(f"{g}:bytes", b"\r" not in data and not data.startswith(b"\xef\xbb\xbf"),
              "LF only, no BOM", "global file has CR or a BOM")


# --------------------------------------------------------------------------- V-HI-AGENTS-BUDGET

def gate_budget():
    g = "V-HI-AGENTS-BUDGET"
    real = raises(fixture_repo(), "am.contract_budget('.')")
    kit.check(f"{g}:real-row", real == {"v": 32768}, "parser returns 32768 from the real DOC-AGENTS-3 row",
              f"real row parsed as {real}")
    small = fixture_repo(docs_sub=sub_row("32 KiB", "16 KiB"))
    kit.check(f"{g}:fixture-16kib", raises(small, "am.contract_budget('.')") == {"v": 16384},
              "a temp 01-DOCS.md saying 16 KiB returns 16384", "16 KiB fixture not parsed as 16384")
    missing = fixture_repo(docs_sub=lambda t: t.replace("DOC-AGENTS-3", "DOC-AGENTS-X"))
    kit.check(f"{g}:missing-row", raises(missing, "am.contract_budget('.')") == {"exc": "BudgetError"},
              "a temp 01-DOCS.md without the row raises BudgetError", "missing row did not raise BudgetError")
    mut = fixture_repo(docs_sub=sub_row("32 KiB", "16 KiB"), muts=[M_PARSE])
    got = raises(mut, "am.contract_budget('.')")
    kit.check(f"{g}:mutant-hardcoded", got != {"v": 16384},
              f"mutant (hard-coded literal) goes RED against the 16 KiB fixture (returned {got})",
              "hard-coded mutant still satisfied the 16 KiB fixture: the budget check cannot detect a literal")

    # extended: combined size on the real repo, config.toml can only lower the budget, ignore-check mutant
    rr = result(child(PP, "eff = am.effective_budget('.', None)\n"
                          "g = len(am.compile_global('.', eff))\n"
                          "a = len(open('AGENTS.md', 'rb').read().replace(b'\\r\\n', b'\\n'))\n"
                          "print('RESULT:' + json.dumps({'eff': eff, 'g': g, 'a': a}))\n"))
    kit.check(f"{g}:combined", bool(rr) and rr["g"] + rr["a"] <= rr["eff"],
              f"real repo: global {rr and rr['g']} + repo {rr and rr['a']} <= effective budget {rr and rr['eff']}",
              f"real repo over budget or committed AGENTS.md missing: {rr}")
    repo = fixture_repo()
    for label, toml, want in (("smaller", "project_doc_max_bytes = 4096\n", 4096),
                              ("larger-cannot-raise", "project_doc_max_bytes = 1000000000\n", 32768),
                              ("unparsable", "project_doc_max_bytes = [[[\n", 32768)):
        home = kit.make_temp_home()
        (home / "config.toml").write_text(toml, encoding="utf-8")
        got = raises(repo, f"am.effective_budget('.', {str(home)!r})")
        kit.check(f"{g}:config-{label}", got == {"v": want},
                  f"config.toml '{toml.strip()}' gives effective budget {want}", f"config {label}: got {got}, want {want}")
    mrepo = fixture_repo(muts=[M_NOFIT, M_REPO_OFF])
    outs = outputs(mrepo)
    kit.check(f"{g}:mutant-ignore-budget", bool(outs) and len(outs[1]) + len(outs[2]) > outs[0],
              "mutant that ignores the budget check emits an over-budget pair: the combined-size check goes RED",
              "ignore-budget mutant still produced a within-budget pair (or crashed): the budget check is not load-bearing")


# --------------------------------------------------------------------------- V-HI-AGENTS-REPO

def gate_repo():
    g = "V-HI-AGENTS-REPO"
    repo = fixture_repo()
    src = (repo / "CLAUDE.md").read_bytes().replace(b"\r\n", b"\n")
    outs = outputs(repo)
    if not kit.check(f"{g}:compiled", bool(outs), "compile_repo_default produced output", "compile raised"):
        return
    eff, gdat, rdat = outs
    kit.check(f"{g}:within-budget", len(gdat) + len(rdat) <= eff,
              f"global {len(gdat)} + repo {len(rdat)} = {len(gdat) + len(rdat)} <= {eff}",
              f"over budget: {len(gdat) + len(rdat)} > {eff}")
    kept, dropped, partial = audit_sections(src, rdat)
    pre, _ = split_src(src)
    kit.check(f"{g}:whole-sections", not partial and pre in rdat and bool(kept),
              f"{len(kept)} sections kept byte for byte, {len(dropped)} dropped whole, none cut mid-section; preamble kept",
              f"partial sections {partial}; preamble kept={pre in rdat}")
    kit.check(f"{g}:priority", bool(dropped) and all(grank(h) < 3 for h in dropped)
              and not (any(grank(h) == 2 for h in dropped) and any(grank(h) == 1 for h in kept)),
              "dropped sections are lowest rank first (activation criteria before governance; top rank never dropped)",
              f"priority order violated: dropped={[d[:40] for d in dropped]}")
    line = next((l for l in rdat.split(b"\n") if l.startswith(b"Omitted sections")), b"")
    kit.check(f"{g}:omitted-named", bool(dropped) and all(h[3:] in line for h in dropped),
              f"trailing line names all {len(dropped)} omitted headings",
              f"omitted headings missing from trailing line: {[h[:40] for h in dropped if h[3:] not in line]}")
    kit.check(f"{g}:header", has_header(rdat, "repo"), "repo file carries the derived header and the repo token",
              "repo header missing or malformed")
    mrepo = fixture_repo(muts=[M_NODROP, M_CUT])
    mouts = outputs(mrepo)
    _, _, mpartial = audit_sections(src, mouts[2]) if mouts else ([], [], [])
    kit.check(f"{g}:mutant-mid-cut", bool(mouts) and bool(mpartial) and len(mouts[2]) <= mouts[0],
              f"mutant that truncates at the byte limit goes RED on the whole-section check ({len(mpartial)} partial)",
              "mid-section-cut mutant was not caught by the whole-section check")


# --------------------------------------------------------------------------- V-HI-AGENTS-REFUSE

def cli_write(repo, home):
    return kit.run_proc([kit.PY, "-X", "utf8", "-m", "modules.host_interop.agents_md", "--write-repo",
                         "--repo", str(repo)], kit._child_env(home), repo, 60)


def gate_refuse():
    g = "V-HI-AGENTS-REFUSE"
    big_kernel = (PP / KERNEL_REL).read_bytes() + b"filler line to exceed the byte budget\n" * 1200
    repo, home = fixture_repo(kernel=big_kernel), kit.make_temp_home()
    before = kit.tree_snapshot(home)
    r, res = run_install(repo, home)
    fatal = [l for l in r.out.splitlines() if l.startswith("FATAL")]
    kit.check(f"{g}:kernel", bool(res) and res["rc"] == 4 and len(fatal) == 1 and "agents_md" in fatal[0]
              and kit.tree_snapshot(home) == before and not (home / "AGENTS.md").exists(),
              "over-budget kernel: run() returns 4, one FATAL line naming agents_md, CODEX_HOME unchanged",
              f"kernel refusal wrong: res={res} fatal={fatal} unchanged={kit.tree_snapshot(home) == before}")
    mk = fixture_repo(kernel=big_kernel, muts=[M_KERNEL])
    mh = kit.make_temp_home()
    _, mres = run_install(mk, mh)
    kit.check(f"{g}:mutant-kernel", bool(mres) and mres["rc"] == 0 and (mh / "AGENTS.md").is_file(),
              "mutant with the kernel budget check removed writes the oversize file: the refusal gate goes RED",
              f"kernel-check mutant was still refused: {mres}")

    huge = b"# T\n\n## HARD RULES big\n" + b"x" * 40000 + b"\n"
    rr = fixture_repo(claude=huge)
    kit.check(f"{g}:repo-raises", raises(rr, "len(am.compile_repo_default('.'))") == {"exc": "CompileRefused"},
              "CLAUDE.md whose top-rank section alone exceeds the budget raises CompileRefused",
              "unfittable CLAUDE.md did not raise CompileRefused")
    c = cli_write(rr, kit.make_temp_home())
    kit.check(f"{g}:repo-cli", c.rc != 0 and not (rr / "AGENTS.md").exists() and not (rr / "AGENTS.md.tmp").exists(),
              f"--write-repo exits {c.rc} and writes nothing", f"CLI did not refuse cleanly: rc={c.rc} err={c.err[-200:]}")
    mr = fixture_repo(claude=huge, muts=[M_REPO_OFF])
    mc = cli_write(mr, kit.make_temp_home())
    kit.check(f"{g}:mutant-repo", mc.rc == 0 and (mr / "AGENTS.md").is_file(),
              "mutant with the repo budget check removed writes the oversize file: the refusal gate goes RED",
              f"repo-check mutant was still refused: rc={mc.rc}")
    nk = fixture_repo()
    (nk / KERNEL_REL).unlink()
    nh = kit.make_temp_home()
    nr, nres = run_install(nk, nh)
    kit.check(f"{g}:control-kernel-absent", bool(nres) and nres["rc"] == 0 and "REJECTED agents_md" in nr.out
              and not (nh / "AGENTS.md").exists(),
              "control: a repo without the kernel rejects agents_md visibly (REJECTED line) and writes no AGENTS.md",
              f"absent-kernel control wrong: res={nres} out={nr.out[-300:]}")


# --------------------------------------------------------------------------- V-HI-AGENTS-DETERMINISM

def gate_determinism():
    g = "V-HI-AGENTS-DETERMINISM"
    repo = fixture_repo()
    a, b = outputs(repo), outputs(repo)
    kit.check(f"{g}:identical", bool(a) and a == b, "two compiles of the same inputs are byte-identical",
              "two compiles differ or one raised")
    if not a:
        return
    for name, data in (("global", a[1]), ("repo", a[2])):
        kit.check(f"{g}:bytes-{name}", b"\r" not in data and not data.startswith(b"\xef\xbb\xbf")
                  and not TS_RE.search(data),
                  f"{name}: no CR, no BOM, no timestamp-shaped token", f"{name}: CR, BOM or timestamp present")
    src = (repo / "CLAUDE.md").read_bytes()
    changed = fixture_repo(claude=src.replace(b"# Claude", b"# Klaude", 1))
    c = outputs(changed)
    ta, tc = SHA_RE.search(a[2]), SHA_RE.search(c[2]) if c else None
    kit.check(f"{g}:token-follows-source", bool(ta and tc) and ta.group(2) != tc.group(2),
              f"one changed CLAUDE.md byte changes the repo token ({ta and ta.group(2).decode()} -> {tc and tc.group(2).decode()})",
              "repo token did not change when CLAUDE.md changed")


# --------------------------------------------------------------------------- V-HI-AGENTS-DERIVED

def gate_derived():
    g = "V-HI-AGENTS-DERIVED"
    committed = PP / "AGENTS.md"
    real = result(child(PP, "r = am.check_repo('.')\nprint('RESULT:' + json.dumps({'clean': r.clean, 'reason': r.reason}))\n"))
    kit.check(f"{g}:committed-clean", bool(real) and real["clean"] is True,
              "committed repo AGENTS.md equals a fresh compile_repo output (check_repo clean)",
              f"committed AGENTS.md is not a fresh compile: {real}")
    if not committed.is_file():
        return
    data = committed.read_bytes().replace(b"\r\n", b"\n")
    kit.check(f"{g}:header-repo", has_header(data, "repo"), "committed file states derived, never an authority",
              "committed AGENTS.md header missing or malformed")
    pos = fixture_repo(agents=data)
    kit.check(f"{g}:control-clean", raises(pos, "am.check_repo('.').clean") == {"v": True},
              "control: an unmodified copy checks clean", "unmodified copy did not check clean")
    drift = fixture_repo(agents=data[:-2] + bytes([data[-2] ^ 1]) + data[-1:])
    kit.check(f"{g}:control-drift", raises(drift, "am.check_repo('.').clean") == {"v": False},
              "control: a one-byte edit makes check_repo report drift", "one-byte edit not reported as drift")
    headerless = data[data.index(b"\n\n") + 2:]
    kit.check(f"{g}:control-headerless", not has_header(headerless, "repo")
              and raises(fixture_repo(agents=headerless), "am.check_repo('.').clean") == {"v": False},
              "control: a header-less output fails the derived check and reads as drift",
              "header-less output was accepted as derived")
    gl = outputs(pos)
    kit.check(f"{g}:header-global", bool(gl) and has_header(gl[1], "global"),
              "global output states derived, never an authority", "global header missing or malformed")


# --------------------------------------------------------------------------- V-HI-AGENTS-REGISTRY

def gate_registry():
    import copy
    g = "V-HI-AGENTS-REGISTRY"
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.liveness import reachability as rch  # noqa: WPS433
    reg = json.loads((PP / "vault" / "liveness" / "reachability_registry.json").read_text(encoding="utf-8"))
    entry = reg.get("modules", {}).get("host_interop/agents_md")
    note = entry.get("note", "") if isinstance(entry, dict) else ""
    kit.check(f"{g}:declared", isinstance(entry, dict) and entry.get("class") == "LIBRARY"
              and "codex_installer" in note and "--write-repo" in note and "V-HI-AGENTS" in note,
              "host_interop/agents_md is LIBRARY with a note naming the production edge, the CLI and the proving gate",
              f"registry entry missing or incomplete: {entry}")

    def mine(registry):
        rows = [r for r in rch.scan(PP, registry=registry) if r["package"] == "host_interop"]
        offs = [r for r in rch.offenders(rows, registry=registry, repo_root=PP) if r["package"] == "host_interop"]
        bad = [r for r in rows if r["status"] != rch.REACHABLE and r["klass"] is None]
        return rows, offs, bad

    rows, offs, bad = mine(reg)
    seen = [r for r in rows if str(r["unit"]).endswith("agents_md")]
    kit.check(f"{g}:reachability", bool(seen) and not offs and not bad,
              f"real registry: agents_md scanned and no host_interop unit is unreachable-and-undeclared ({len(rows)} units)",
              f"agents_md seen={bool(seen)} offenders={[(r['unit'], r['status']) for r in offs + bad]}")
    stripped = copy.deepcopy(reg)
    stripped["modules"].pop("host_interop/agents_md", None)
    srows, soffs, sbad = mine(stripped)
    hit = [r for r in sbad + soffs if str(r["unit"]).endswith("agents_md")]
    kit.check(f"{g}:control-stripped", bool(hit),
              "control: a registry copy without the agents_md key is reported (the 02-01 scan goes RED for agents_md)",
              "stripped-registry control did not flag agents_md: the instrument cannot see the missing declaration")


GATES = {
    "V-HI-AGENTS-REGISTRY": gate_registry,
    "V-HI-AGENTS-GLOBAL": gate_global,
    "V-HI-AGENTS-BUDGET": gate_budget,
    "V-HI-AGENTS-REPO": gate_repo,
    "V-HI-AGENTS-REFUSE": gate_refuse,
    "V-HI-AGENTS-DETERMINISM": gate_determinism,
    "V-HI-AGENTS-DERIVED": gate_derived,
}
