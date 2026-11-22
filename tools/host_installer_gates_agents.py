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


# --------------------------------------------------------------------------- fixtures

def fixture_repo(kernel=None, docs_sub=None, claude=None, muts=()):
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


def has_header(data: bytes, kind: str) -> bool:
    head = data[:1200]
    m = SHA_RE.search(head)
    return bool(m and m.group(1).decode() == kind and b"derived" in head and b"never an authority" in head
                and b"CLAUDE.md" in head and b"HARD-RULES-DIGEST.md" in head)


# --------------------------------------------------------------------------- V-HI-AGENTS-GLOBAL

def gate_global():
    g = "V-HI-AGENTS-GLOBAL"
    repo, home = fixture_repo(), kit.make_temp_home()
    r, res = run_install(repo, home)
    target = home / "AGENTS.md"
    kit.check(f"{g}:created", bool(res) and res["rc"] == 0 and target.is_file(),
              "run() created CODEX_HOME/AGENTS.md (rc 0)", f"AGENTS.md not created: res={res} out={r.out[-400:]} err={r.err[-400:]}")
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
    real = raises(fixture_repo(), "am.contract_budget(sys.path[0])")
    real = raises(fixture_repo(), "am.contract_budget('.')")
    kit.check(f"{g}:real-row", real == {"v": 32768}, "parser returns 32768 from the real DOC-AGENTS-3 row",
              f"real row parsed as {real}")
    small = fixture_repo(docs_sub=sub_row("32 KiB", "16 KiB"))
    kit.check(f"{g}:fixture-16kib", raises(small, "am.contract_budget('.')") == {"v": 16384},
              "a temp 01-DOCS.md saying 16 KiB returns 16384", "16 KiB fixture not parsed as 16384")
    missing = fixture_repo(docs_sub=lambda t: t.replace("DOC-AGENTS-3", "DOC-AGENTS-X"))
    kit.check(f"{g}:missing-row", raises(missing, "am.contract_budget('.')") == {"exc": "BudgetError"},
              "a temp 01-DOCS.md without the row raises BudgetError", "missing row did not raise BudgetError")
    mut = fixture_repo(docs_sub=sub_row("32 KiB", "16 KiB"),
                       muts=[("    return _bytes_of(m)  # PARSE-RESULT", "    return 32768  # PARSE-RESULT")])
    got = raises(mut, "am.contract_budget('.')")
    kit.check(f"{g}:mutant-hardcoded", got != {"v": 16384},
              f"mutant (hard-coded literal) goes RED against the 16 KiB fixture (returned {got})",
              "hard-coded mutant still satisfied the 16 KiB fixture: the budget check cannot detect a literal")


GATES = {
    "V-HI-AGENTS-GLOBAL": gate_global,
    "V-HI-AGENTS-BUDGET": gate_budget,
}
