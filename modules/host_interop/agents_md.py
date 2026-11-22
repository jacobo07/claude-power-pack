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
