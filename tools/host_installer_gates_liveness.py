#!/usr/bin/env python3
"""V-HI-REGISTRY, V-HI-LIVENESS (plan 02-01 Task 3).

Discovered by tools/test_host_installer.py through the host_installer_gates_*.py glob.
The module list is DERIVED FROM DISK at run time (modules/host_interop/*.py), never curated:
a later plan that adds a module without declaring it in vault/liveness/reachability_registry.json
turns these gates RED. Neither gate runs --baseline or edits any registry entry.
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import host_installer_gate_kit as kit  # noqa: E402

PP = kit.PP
PKG = "host_interop"
REGISTRY = PP / "vault" / "liveness" / "reachability_registry.json"
VALID_CLASSES = ("LIBRARY", "DEPRECATED", "PLANNED", "SCHEDULED", "DORMANT")
EDGE_TOKENS = ("tools/install_global_core.py", "codex_installer", "tools/test_host_installer.py", "V-HI-")


def _reach():
    """The real scanner, imported from the repo under test."""
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.liveness import reachability  # noqa: WPS433
    return reachability


def disk_modules(pkg_dir: Path) -> list:
    """Directory listing, not a curated list: every .py stem directly under the package."""
    return sorted(p.stem for p in pkg_dir.glob("*.py") if p.is_file())


def strip_pkg(registry: dict) -> dict:
    out = copy.deepcopy(registry)
    out["modules"] = {k: v for k, v in out.get("modules", {}).items() if not k.startswith(PKG + "/")}
    return out


def registry_problems(registry: dict, stems) -> list:
    """Per on-disk stem: key host_interop/<stem>, valid class, non-empty note naming a surface."""
    probs = []
    mods = registry.get("modules", {})
    for stem in stems:
        key = f"{PKG}/{stem}"
        entry = mods.get(key)
        if not isinstance(entry, dict):
            probs.append(f"{key}: no registry key")
            continue
        if entry.get("class") not in VALID_CLASSES:
            probs.append(f"{key}: invalid class {entry.get('class')!r}")
        note = entry.get("note") or ""
        if not note.strip():
            probs.append(f"{key}: empty note")
        elif not any(t in note for t in EDGE_TOKENS):
            probs.append(f"{key}: note names no reaching surface")
    return probs


def _load_registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def gate_registry():
    g = "V-HI-REGISTRY"
    try:
        reg = _load_registry()
    except Exception as exc:  # noqa: BLE001 - any parse or IO failure is the finding
        kit.fail(g, f"registry does not parse: {exc!r}")
        return
    pkg_dir = PP / "modules" / PKG
    stems = disk_modules(pkg_dir)
    kit.check(f"{g}:discovered", len(stems) >= 4 and "__init__" in stems and "codex_installer" in stems,
              f"discovered {len(stems)} module(s) from disk: {stems}",
              f"disk discovery looks wrong: {stems}")

    probs = registry_problems(reg, stems)
    kit.check(f"{g}:declared", not probs,
              f"every on-disk module has a valid-class, non-empty-note registry key ({len(stems)} checked)",
              "; ".join(probs))

    stripped = strip_pkg(reg)
    ctrl = registry_problems(stripped, stems)
    kit.check(f"{g}:control-stripped", len(ctrl) >= len(stems) > 0,
              f"control: registry with {PKG} keys removed makes the same check fail for all {len(ctrl)} module(s)",
              f"stripped-registry control did NOT flag every module: {ctrl}")

    tmp = kit.make_temp_dir("hi-stray-") / PKG
    shutil.copytree(pkg_dir, tmp, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (tmp / "stray.py").write_text("# undeclared module (mutant)\n", encoding="utf-8")
    mut = registry_problems(reg, disk_modules(tmp))
    kit.check(f"{g}:mutant-stray", any(p.startswith(f"{PKG}/stray") for p in mut) and len(mut) == 1,
              "mutant: an extra undeclared stray.py in a temp copy of the package goes RED (and only it)",
              f"stray.py mutant not caught exactly: {mut}")

    kit.check(f"{g}:no-baseline-edit", isinstance(reg.get("known_orphans", []), list),
              "registry keeps its standing-debt list; this gate never writes it",
              "registry known_orphans malformed")


def gate_liveness():
    g = "V-HI-LIVENESS"
    try:
        rch = _reach()
        reg = _load_registry()
    except Exception as exc:  # noqa: BLE001
        kit.fail(g, f"cannot load scanner or registry: {exc!r}")
        return
    stems = disk_modules(PP / "modules" / PKG)
    units = {f"{PKG}/{s}" for s in stems}

    rows = rch.scan(PP, registry=reg)
    mine = [r for r in rows if r["package"] == PKG]
    seen = {r["unit"] for r in mine}
    kit.check(f"{g}:scanned", units <= seen and len(mine) > 0,
              f"scan() sees every on-disk {PKG} unit ({len(mine)} rows)",
              f"scan() missed {sorted(units - seen)}")

    offs = [r for r in rch.offenders(rows, registry=reg, repo_root=PP) if r["package"] == PKG]
    bad = [r for r in mine if r["status"] != rch.REACHABLE and r["klass"] is None]
    kit.check(f"{g}:real-registry", not offs and not bad,
              f"real registry: no {PKG} unit is unreachable-and-undeclared "
              f"({', '.join(f'{r['unit']}={r['status']}/{r['klass']}' for r in mine)})",
              f"{PKG} offenders: {[(r['unit'], r['status'], r['klass']) for r in offs + bad]}")

    stripped = strip_pkg(reg)
    srows = [r for r in rch.scan(PP, registry=stripped) if r["package"] == PKG]
    sbad = [r for r in srows if r["status"] != rch.REACHABLE and r["klass"] is None]
    soffs = [r for r in rch.offenders(srows, registry=stripped, repo_root=PP) if r["package"] == PKG]
    kit.check(f"{g}:control-stripped", len(sbad) >= 1 and len(soffs) >= 1,
              f"control: scan with {PKG} keys removed reports {len(sbad)} unit(s) not REACHABLE and not declared "
              f"({len(soffs)} offender(s))",
              f"stripped-registry control saw no undeclared {PKG} unit: the instrument cannot see them "
              f"(statuses {[(r['unit'], r['status']) for r in srows]})")


GATES = {
    "V-HI-REGISTRY": gate_registry,
    "V-HI-LIVENESS": gate_liveness,
}
