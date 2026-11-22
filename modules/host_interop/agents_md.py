"""AGENTS.md compiler for the Codex half of the installer (plan 02-03).

AGENTS.md is DERIVED and never an authority: the global file is the kernel digest verbatim, the repo file is
CLAUDE.md. The byte budget is read from the DOC-AGENTS-3 row of the Phase 1 contract (01-DOCS.md), never
remembered. Refusal is a raise, never a truncation.

Projector contract (fixed by 02-01): CODEX_PROJECTOR = True, PROJECTOR_ORDER, plan(ctx) -> PlanResult.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .codex_installer import Action, PlanResult, Rejected

CODEX_PROJECTOR = True
PROJECTOR_ORDER = 20

DOCS_REL = ".planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-DOCS.md"
KERNEL_REL = "mods/cpp-cognitive-runtime/kernel/HARD-RULES-DIGEST.md"
ROW_ID = "DOC-AGENTS-3"
BUDGET_KEY = "project_doc_max_bytes"

_BYTES_RE = re.compile(r"(\d[\d,_]*)\s*(KiB|KB|bytes?)\b", re.IGNORECASE)
_UNIT = {"kib": 1024, "kb": 1024}


class BudgetError(Exception):
    """The byte budget cannot be read from the contract row."""


class KernelOverBudget(Exception):
    """The kernel digest alone exceeds the budget; it is refused, never truncated."""


class CompileRefused(Exception):
    """The highest-priority content alone exceeds the budget."""


# --------------------------------------------------------------------------- budget

def _bytes_of(m) -> int:
    n = int(re.sub(r"[,_]", "", m.group(1)))
    return n * _UNIT.get(m.group(2).lower(), 1)


def contract_budget(repo) -> int:
    """project_doc_max_bytes from the DOC-AGENTS-3 row of 01-DOCS.md, in bytes."""
    docs = Path(repo) / DOCS_REL
    try:
        text = docs.read_text(encoding="utf-8")
    except OSError as exc:
        raise BudgetError(f"cannot read {DOCS_REL}: {exc}") from exc
    row = next((ln for ln in text.splitlines() if ROW_ID in ln), None)
    if row is None:
        raise BudgetError(f"{ROW_ID} row not found in {DOCS_REL}")
    at = row.find(BUDGET_KEY)
    m = _BYTES_RE.search(row, at) if at >= 0 else None
    if m is None:
        raise BudgetError(f"{ROW_ID} row names no {BUDGET_KEY} byte figure")
    return _bytes_of(m)  # PARSE-RESULT


def effective_budget(repo, codex_home=None) -> int:
    """min(contract budget, project_doc_max_bytes in codex_home/config.toml). config.toml is read-only input."""
    budget = contract_budget(repo)
    if codex_home is None:
        return budget
    try:
        import tomllib
        val = tomllib.loads((Path(codex_home) / "config.toml").read_text(encoding="utf-8")).get(BUDGET_KEY)
    except Exception:  # missing or unparsable config contributes nothing
        val = None
    if isinstance(val, int) and not isinstance(val, bool) and val > 0:
        budget = min(budget, val)
    return budget


# --------------------------------------------------------------------------- header and global file

def _read_lf(path) -> bytes:
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def sha12(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()[:12]


def header(kind: str, body_sha12: str) -> str:
    regen = ("python tools/install_global_core.py --host codex" if kind == "global"
             else "python -m modules.host_interop.agents_md --write-repo")
    return (
        "<!-- GENERATED FILE. Do not edit by hand. -->\n"
        "<!-- This AGENTS.md is derived and never an authority. "
        f"Authorities: CLAUDE.md (repo rules) and {KERNEL_REL} (kernel digest). -->\n"
        f"<!-- Regenerate with: {regen} -->\n"
        f"<!-- cpp-agents-sha {kind}: {body_sha12} -->\n"
        "\n"
    )


def compile_global(repo, budget=None) -> bytes:
    kernel = _read_lf(Path(repo) / KERNEL_REL)
    data = header("global", sha12(kernel)).encode("utf-8") + kernel
    if budget is not None and len(data) > budget:  # BUDGET-CHECK-KERNEL
        raise KernelOverBudget(f"kernel digest is {len(data)} bytes, budget {budget}; refused, not truncated")
    return data


def plan(ctx) -> PlanResult:
    if not (Path(ctx.repo) / KERNEL_REL).is_file():
        return PlanResult(actions=[], rejected=[Rejected("agents_md", f"kernel digest absent: {KERNEL_REL}")])
    budget = effective_budget(ctx.repo, ctx.codex_home)
    data = compile_global(ctx.repo, budget)
    return PlanResult(actions=[Action("AGENTS.md", data, KERNEL_REL, "global instructions: kernel digest verbatim")],
                      rejected=[])


# --------------------------------------------------------------------------- repo file: CLAUDE.md by section priority
import argparse  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
from collections import namedtuple  # noqa: E402

CLAUDE_REL = "CLAUDE.md"
AGENTS_REL = "AGENTS.md"
TOP_RANK = 3        # never dropped; if these alone exceed the budget the compile is refused
DEFAULT_RANK = 2    # a heading that matches no pattern; reported so the table can be extended
# (regex over the heading text after "## ", rank). Lower rank is dropped first. First match wins.
SECTION_PRIORITY = [
    (r"^Compact Instructions", 1),
    (r"Activation Criteria", 1),
    (r"^Experience Contract", 1),
    (r"^Project Governance", 2),
    (r"^Token Austerity", 2),
    (r"^Session Cost Discipline", 2),
    (r"^Mode Selection", 3),
    (r"^HARD RULES", 3),
    (r"^Prompt Defense", 3),
    (r"^Code Review Doctrine", 3),
    (r"^Liveness Standard", 3),
]
CheckResult = namedtuple("CheckResult", "clean reason")


def rank_of(heading: str):
    """(rank, matched). An unmatched heading gets DEFAULT_RANK and matched False."""
    for pat, rank in SECTION_PRIORITY:
        if re.search(pat, heading):
            return rank, True
    return DEFAULT_RANK, False


def split_sections(src: bytes):
    """(preamble, [(heading_text, section_bytes)]); sections split on '## ' outside code fences."""
    pre, secs, cur, fence = [], [], None, False
    for ln in src.splitlines(keepends=True):
        if ln.startswith(b"```"):
            fence = not fence
        elif not fence and ln.startswith(b"## "):
            cur = [ln]
            secs.append(cur)
            continue
        (cur if cur is not None else pre).append(ln)
    return (b"".join(pre),
            [(s[0][3:].decode("utf-8").rstrip("\r\n"), b"".join(s)) for s in secs])


def unmatched_headings(repo) -> list:
    _, secs = split_sections(_read_lf(Path(repo) / CLAUDE_REL))
    return [h for h, _ in secs if not rank_of(h)[1]]


def compile_repo(repo, budget: int) -> bytes:
    """CLAUDE.md compiled into `budget` bytes: whole sections dropped lowest rank first, never cut mid-section."""
    pre, secs = split_sections(_read_lf(Path(repo) / CLAUDE_REL))
    ranks = [rank_of(h)[0] for h, _ in secs]

    def build(kept):
        body = pre + b"".join(secs[i][1] for i in kept)
        dropped = [secs[i][0] for i in range(len(secs)) if i not in kept]
        if body and not body.endswith(b"\n"):
            body += b"\n"
        if dropped:
            body += ("\nOmitted sections (compiled by priority, see CLAUDE.md): " + "; ".join(dropped) + "\n").encode("utf-8")
        return header("repo", sha12(body)).encode("utf-8") + body

    kept = list(range(len(secs)))
    order = sorted((i for i in kept if ranks[i] < TOP_RANK), key=lambda i: (ranks[i], -i))
    for victim in order:  # DROP-LOOP
        if len(build(kept)) <= budget:  # FIT-CHECK
            break
        kept.remove(victim)
    data = build(kept)
    if len(data) > budget:  # BUDGET-CHECK-REPO
        raise CompileRefused(f"highest-priority sections alone are {len(data)} bytes, budget {budget}; refused, not truncated")
    return data


def compile_repo_default(repo, codex_home=None) -> bytes:
    """The committed repo AGENTS.md: budget = effective budget minus the compiled global file."""
    eff = effective_budget(repo, codex_home)
    return compile_repo(repo, eff - len(compile_global(repo, eff)))


def check_repo(repo, codex_home=None) -> CheckResult:
    """Seam for plan 02-04's --check: recompile in memory and compare to the committed repo-root AGENTS.md."""
    target = Path(repo) / AGENTS_REL
    if not target.is_file():
        return CheckResult(False, f"{AGENTS_REL} is missing")
    try:
        fresh = compile_repo_default(repo, codex_home)
    except Exception as exc:
        return CheckResult(False, f"cannot compile: {type(exc).__name__}: {exc}")
    if _read_lf(target) != fresh:
        return CheckResult(False, f"{AGENTS_REL} differs from a fresh compile (drift)")
    return CheckResult(True, "clean")


def write_repo(repo, codex_home=None) -> Path:
    data = compile_repo_default(repo, codex_home)  # raises before anything is written
    target = Path(repo) / AGENTS_REL
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, target)
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m modules.host_interop.agents_md")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--codex-home", default=None, help="optional: lower the budget from its config.toml (read-only)")
    grp = ap.add_mutually_exclusive_group(required=True)
    grp.add_argument("--write-repo", action="store_true")
    grp.add_argument("--check-repo", action="store_true")
    a = ap.parse_args(argv)
    repo = Path(a.repo)
    if a.check_repo:
        res = check_repo(repo, a.codex_home)
        print(f"{'clean' if res.clean else 'DRIFT'}: {res.reason}")
        return 0 if res.clean else 1
    try:
        target = write_repo(repo, a.codex_home)
    except Exception as exc:
        print(f"FATAL agents_md: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 4
    eff = effective_budget(repo, a.codex_home)
    glob = len(compile_global(repo, eff))
    size = len(target.read_bytes())
    _, secs = split_sections(_read_lf(repo / CLAUDE_REL))
    text = target.read_bytes()
    omitted = [h for h, body in secs if body not in text]
    print(f"wrote {target}: repo={size} global={glob} total={size + glob} budget={eff}")
    print(f"omitted ({len(omitted)}): {'; '.join(omitted)}")
    print(f"unmatched headings (default rank): {unmatched_headings(repo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
