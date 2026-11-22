"""Codex half of the three-mode installer: plan every projector first, then apply.

Interface (fixed in plan 02-01, extended by later plans, never renamed):
  Context(repo, codex_home, dry_run, extra), Action(rel, content, source, note), Rejected(name, reason),
  PlanResult(actions, rejected), discover_projectors(), run(repo, codex_home, dry_run, extra_projectors=()).
A module is a projector iff it defines CODEX_PROJECTOR = True, PROJECTOR_ORDER and plan(ctx) -> PlanResult.
extra_projectors is a documented TEST SEAM only (the gates inject a projector whose plan() raises).

Plan 02-04: the apply step is owned by manifest.apply_journalled (ownership manifest, backups, atomic write,
restore-on-failure). run(..., repair=True), check(repo, codex_home) and rollback(codex_home) are the
--repair / --check / --rollback entry points; they act on the Codex half only.
"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import manifest as manifest_mod
from .codex_home import resolve_codex_home, write_file  # noqa: F401  (write_file: kept for the gate mutants)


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


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


_VERB_APPLY = {manifest_mod.CREATE: "CREATED", manifest_mod.MISSING: "CREATED", manifest_mod.UPDATE: "UPDATED",
               manifest_mod.NOOP: "UNCHANGED"}
_VERB_DRY = {manifest_mod.CREATE: "WOULD CREATE", manifest_mod.MISSING: "WOULD CREATE",
             manifest_mod.UPDATE: "WOULD UPDATE", manifest_mod.NOOP: "UNCHANGED"}


def _print_rows(rows, verbs, repair: bool) -> dict:
    counts = {"created": 0, "updated": 0, "unchanged": 0, "skipped": 0, "drift": 0}
    for kind, rel, note in rows:
        if kind == manifest_mod.NOOP:
            counts["unchanged"] += 1
            print(f"UNCHANGED {rel}")
        elif kind == manifest_mod.FOREIGN:
            counts["skipped"] += 1
            print(f"SKIPPED {rel}: {note} (foreign: never touched)")
        elif kind == manifest_mod.DRIFT:
            if repair and verbs is _VERB_APPLY:
                counts["updated"] += 1
                print(f"REPAIRED {rel}: edited bytes backed up first")
            else:
                counts["drift"] += 1
                print(f"DRIFT {rel}: {note}" + ("" if repair else " (refused without --repair)"))
        else:
            counts["created" if kind in (manifest_mod.CREATE, manifest_mod.MISSING) else "updated"] += 1
            print(f"{verbs[kind]} {rel}")
    return counts


def run(repo, codex_home, dry_run: bool, extra_projectors=(), extra=None, repair: bool = False) -> int:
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

    try:
        manifest = manifest_mod.load_manifest(home)
        if dry_run:  # DRYRUN-GUARD
            rows = manifest_mod.classify_all(actions, home, manifest)
            counts = _print_rows(rows, _VERB_DRY, repair)
        else:
            res = manifest_mod.apply_journalled(actions, home, manifest, _timestamp(), repair=repair)
            counts = _print_rows(res.rows, _VERB_APPLY, repair)
    except Exception as exc:
        print(f"FATAL apply: {type(exc).__name__}: {exc}")
        return 4

    print(f"summary: projected={counts['created'] + counts['unchanged'] + counts['updated']} "
          f"created={counts['created']} unchanged={counts['unchanged']} skipped={counts['skipped']} "
          f"rejected={len(rejected)} updated={counts['updated']} drift={counts['drift']}")
    return 3 if counts["drift"] else 0


def check(repo, codex_home, extra_projectors=()) -> int:
    """Read-only. 0 when every owned file matches the plan and the repo-root AGENTS.md equals its compiled
    form; 1 on drift, a missing owned file, a stale plan or AGENTS.md drift. Writes nothing anywhere."""
    repo = Path(repo)
    home = resolve_codex_home(codex_home)
    print("Codex check (read-only)")
    print(f"  codex home : {home}")
    ctx = Context(repo, home, True, {})
    actions = []
    for mod in sorted(discover_projectors() + list(extra_projectors), key=_sort_key):
        try:
            actions.extend(mod.plan(ctx).actions)
        except Exception as exc:
            print(f"FATAL projector {getattr(mod, '__name__', mod)}: {type(exc).__name__}: {exc}")
            return 4
    manifest = manifest_mod.load_manifest(home)
    rows = manifest_mod.classify_all(actions, home, manifest) + manifest_mod.orphan_drift(actions, home, manifest)
    bad = 0
    for kind, rel, note in rows:
        if kind == manifest_mod.NOOP:
            continue
        if kind == manifest_mod.FOREIGN:
            print(f"FOREIGN {rel}: {note}")
            continue
        bad += 1
        label = {manifest_mod.CREATE: "STALE", manifest_mod.UPDATE: "STALE"}.get(kind, kind)
        print(f"{label} {rel}: {note or 'not installed'}")
    # Dynamic import on purpose: agents_md stays reachable only through projector discovery plus this seam,
    # so the 02-03 registry control (a stripped declaration must be flagged) keeps its premise.
    agents_md = importlib.import_module(f"{__package__}.agents_md")
    if (repo / agents_md.AGENTS_REL).is_file():
        res = agents_md.check_repo(repo, home)
        print(f"AGENTS.md repo-root: {'clean' if res.clean else 'DRIFT'} ({res.reason})")
        if not res.clean:
            bad += 1
    else:
        print(f"AGENTS.md repo-root: skipped ({agents_md.AGENTS_REL} absent in this repo)")
    print(f"check: {'DRIFT' if bad else 'clean'} ({bad} finding(s), {len(manifest['files'])} owned file(s))")
    return 1 if bad else 0


def rollback(codex_home, dry_run: bool = False) -> int:
    home = resolve_codex_home(codex_home)
    print(f"Codex rollback ({'DRY-RUN' if dry_run else 'APPLY'})")
    print(f"  codex home : {home}")
    try:
        rc, rows = manifest_mod.rollback(home, dry_run=dry_run)
    except Exception as exc:
        print(f"FATAL rollback: {type(exc).__name__}: {exc}")
        return 4
    for kind, rel, note in rows:
        print(f"{kind} {rel}" + (f": {note}" if note else ""))
    print(f"rollback: rc={rc} files={len(rows)}")
    return rc
