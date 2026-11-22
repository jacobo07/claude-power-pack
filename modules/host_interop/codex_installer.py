"""Codex half of the three-mode installer: plan every projector first, then apply.

Interface (fixed in plan 02-01, extended by later plans, never renamed):
  Context(repo, codex_home, dry_run, extra), Action(rel, content, source, note), Rejected(name, reason),
  PlanResult(actions, rejected), discover_projectors(), run(repo, codex_home, dry_run, extra_projectors=()).
A module is a projector iff it defines CODEX_PROJECTOR = True, PROJECTOR_ORDER and plan(ctx) -> PlanResult.
extra_projectors is a documented TEST SEAM only (the gates inject a projector whose plan() raises).
"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from pathlib import Path

from .codex_home import resolve_codex_home, write_file


@dataclass
class Context:
    repo: Path
    codex_home: Path
    dry_run: bool
    extra: dict = field(default_factory=dict)


@dataclass
class Action:
    rel: str
    content: bytes
    source: str = ""
    note: str = ""


@dataclass
class Rejected:
    name: str
    reason: str


@dataclass
class PlanResult:
    actions: list = field(default_factory=list)
    rejected: list = field(default_factory=list)


def _is_projector(mod) -> bool:
    return getattr(mod, "CODEX_PROJECTOR", False) is True and callable(getattr(mod, "plan", None))


def discover_projectors() -> list:
    pkg = importlib.import_module(__package__)
    found = []
    for info in pkgutil.iter_modules(pkg.__path__):
        mod = importlib.import_module(f"{__package__}.{info.name}")
        if _is_projector(mod):
            found.append(mod)
    return found


def _sort_key(mod):
    return (getattr(mod, "PROJECTOR_ORDER", 100), getattr(mod, "__name__", str(mod)))


def run(repo, codex_home, dry_run: bool, extra_projectors=(), extra=None) -> int:
    repo = Path(repo)
    home = resolve_codex_home(codex_home)
    print(f"Codex projection ({'DRY-RUN' if dry_run else 'APPLY'})")
    print(f"  codex home : {home}")
    ctx = Context(repo, home, dry_run, dict(extra or {}))

    projectors = sorted(discover_projectors() + list(extra_projectors), key=_sort_key)
    plans = []
    for mod in projectors:
        try:
            res = mod.plan(ctx)
        except Exception as exc:  # a refusal is a raise, not a rejection
            print(f"FATAL projector {getattr(mod, '__name__', mod)}: {type(exc).__name__}: {exc}")
            return 4
        plans.append(res)  # PLAN-COLLECT

    actions = [a for res in plans for a in res.actions]
    rejected = [r for res in plans for r in res.rejected]
    for r in rejected:
        print(f"REJECTED {r.name}: {r.reason}")

    created = unchanged = skipped = 0
    for act in actions:
        target = home / act.rel
        if target.is_file() and target.read_bytes() == act.content:
            unchanged += 1
            print(f"UNCHANGED {act.rel}")
            continue
        if target.exists():
            # No ownership manifest yet (plan 02-04): never overwrite a file we cannot prove we own.
            skipped += 1
            print(f"SKIPPED {act.rel}: exists with different content (manifest ownership arrives in 02-04)")
            continue
        if dry_run:  # DRYRUN-GUARD
            created += 1
            print(f"WOULD CREATE {act.rel}")
            continue
        try:
            write_file(home, act.rel, act.content)
        except Exception as exc:
            print(f"FATAL write {act.rel}: {type(exc).__name__}: {exc}")
            return 4
        created += 1
        print(f"CREATED {act.rel}")

    print(f"summary: projected={created + unchanged} created={created} unchanged={unchanged} "
          f"skipped={skipped} rejected={len(rejected)}")
    return 0
