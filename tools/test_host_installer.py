#!/usr/bin/env python3
"""Single entry point for the V-HI-* three-mode installer gates (plan 02-01; later plans add sibling files).

  python tools/test_host_installer.py                 run every gate
  python tools/test_host_installer.py --only A,B      run the named gates (unknown id -> exit 2)
  python tools/test_host_installer.py --list          print the registered gate ids

Sibling gate files tools/host_installer_gates_*.py each expose GATES = {gate_id: callable}. Env HI_GATES_DIR
overrides the directory scanned for siblings (used only by V-HI-LOADER). A sibling that fails to import makes
the whole run FAIL; a gate that returns without an ok/fail verdict is UNMEASURED and exits non-zero.
Every guard below is paired with a mutant arm: the instrument must be able to go RED.
Tests touch temp homes only. Nothing here writes under ~/.claude or reads ~/.codex/auth.json.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import host_installer_gate_kit as kit  # noqa: E402

PP = kit.PP
SELF = Path(__file__).resolve()
KIT_FILE = HERE / "host_installer_gate_kit.py"
# Assembled so the mutant anchors do not occur twice in this very file.
LOADER_ERR_OLD = 'errors.append(f"{path.name}: {exc!r}")' + "  # LOADER" + "-ERR"
LOADER_ERR_NEW = "pass" + "  # LOADER" + "-ERR"
FM_RE = re.compile(rb"---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
VALIDATOR = Path.home() / ".codex" / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py"


# --------------------------------------------------------------------------- sibling loader

def load_siblings(gates_dir):
    gates: dict = {}
    errors: list = []
    for path in sorted(Path(gates_dir).glob("host_installer_gates_*.py")):
        try:
            spec = importlib.util.spec_from_file_location(path.stem, path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for gid, fn in mod.GATES.items():
                gates[gid] = fn
        except Exception as exc:
            errors.append(f"{path.name}: {exc!r}")  # LOADER-ERR
    return gates, errors


# --------------------------------------------------------------------------- helpers

def tracer_skill() -> str:
    inv = json.loads((PP / "tools" / "_inventory" / "skills.json").read_text(encoding="utf-8"))
    names = [i["name"] for i in inv["items"]
             if isinstance(((i.get("hosts") or {}).get("codex")), dict) and i["hosts"]["codex"].get("compatible") is True]
    return names[0] if names else ""


def cli_args(codex_home, repo, *extra):
    return ["--host", "codex", "--codex-home", codex_home, "--repo", repo, *extra]


def parse_projected(data: bytes):
    m = FM_RE.match(data)
    return (m.group(1).decode("utf-8"), data[m.end():]) if m else (None, None)


def run_validator(skill_dir: Path, home: Path):
    env = kit._child_env(home)
    env["PYTHONUTF8"] = "1"
    return kit.run_proc([kit.PY, "-I", str(VALIDATOR), str(skill_dir)], env, skill_dir.parent, 60)


def sandbox_validate(data: bytes, name: str, home: Path):
    scratch = kit.make_temp_dir("hi-val-")
    sk = scratch / name
    sk.mkdir()
    (sk / "SKILL.md").write_bytes(data)
    return run_validator(sk, home)


# --------------------------------------------------------------------------- V-HI-LOADER

_SIB_GOOD = '''import host_installer_gate_kit as kit
def g_ok():
    kit.ok("V-HI-SIB-GOOD", "sibling gate ran")
def g_none():
    pass
GATES = {"V-HI-SIB-GOOD": g_ok, "V-HI-SIB-NOVERDICT": g_none}
'''
_SIB_BROKEN = 'raise RuntimeError("planted import failure")\n'


def _broken_file_arm(script: Path) -> bool:
    """True when the loader DETECTED a sibling that raises on import (non-zero exit naming the file)."""
    d = kit.make_temp_dir("hi-gates-")
    (d / "host_installer_gates_good.py").write_text(_SIB_GOOD, encoding="utf-8")
    (d / "host_installer_gates_broken.py").write_text(_SIB_BROKEN, encoding="utf-8")
    r = kit.run_cli(["--only", "V-HI-SIB-GOOD"], env_overrides={"HI_GATES_DIR": str(d)}, script=script)
    return r.rc != 0 and "host_installer_gates_broken.py" in (r.out + r.err)


def gate_loader():
    g = "V-HI-LOADER"
    empty = kit.make_temp_dir("hi-gates-empty-")
    r = kit.run_cli(["--list"], env_overrides={"HI_GATES_DIR": str(empty)}, script=SELF)
    ids = sorted(l.strip() for l in r.out.splitlines() if l.strip())
    kit.check(f"{g}:empty-set", r.rc == 0 and ids == sorted(BUILTIN),
              f"empty sibling dir lists exactly the builtin gates {ids}", f"empty sibling set wrong: rc={r.rc} ids={ids}")

    d = kit.make_temp_dir("hi-gates-")
    (d / "host_installer_gates_good.py").write_text(_SIB_GOOD, encoding="utf-8")
    r = kit.run_cli(["--only", "V-HI-SIB-GOOD"], env_overrides={"HI_GATES_DIR": str(d)}, script=SELF)
    kit.check(f"{g}:extra-gate-runs", r.rc == 0 and "GATE V-HI-SIB-GOOD: OK" in r.out,
              "a sibling gate in the override dir registers and runs", f"sibling gate not run: rc={r.rc} out={r.out[-300:]}")

    r = kit.run_cli(["--only", "V-HI-SIB-NOVERDICT"], env_overrides={"HI_GATES_DIR": str(d)}, script=SELF)
    kit.check(f"{g}:unmeasured", r.rc != 0 and "GATE V-HI-SIB-NOVERDICT: UNMEASURED" in r.out,
              "a gate with no verdict is UNMEASURED and exits non-zero", f"no-verdict gate not flagged: rc={r.rc} out={r.out[-300:]}")

    r = kit.run_cli(["--only", "V-HI-NOT-A-GATE"], env_overrides={"HI_GATES_DIR": str(d)}, script=SELF)
    kit.check(f"{g}:unknown-id", r.rc == 2, "unknown --only id exits 2", f"unknown id exited {r.rc}, expected 2")

    detected = _broken_file_arm(SELF)
    kit.check(f"{g}:broken-file", detected, "a sibling that raises on import fails the run (never a silent skip)",
              "broken sibling file did not fail the run")

    # mutant: a loader that swallows import errors; the broken-file arm must NOT detect it
    mroot = kit.make_temp_dir("hi-loadermut-")
    (mroot / "tools").mkdir()
    shutil.copyfile(SELF, mroot / "tools" / "test_host_installer.py")
    shutil.copyfile(KIT_FILE, mroot / "tools" / "host_installer_gate_kit.py")
    try:
        kit.apply_mutation(mroot, "tools/test_host_installer.py", LOADER_ERR_OLD, LOADER_ERR_NEW)
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-swallow", f"mutant not applicable: {exc}")
        return
    mut_detected = _broken_file_arm(mroot / "tools" / "test_host_installer.py")
    kit.check(f"{g}:mutant-swallow", detected and not mut_detected,
              "swallowing loader mutant goes RED (broken-file arm reports no detection)",
              f"mutant not caught: real_detected={detected} mutant_detected={mut_detected}")


# --------------------------------------------------------------------------- V-HI-TRACER

def _dry_arm(repo: Path):
    """Returns (cli result, home_tree_changed) for a --dry-run into an empty codex home."""
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    before = kit.tree_snapshot(ch)
    r = kit.run_cli(cli_args(ch, repo, "--dry-run"), path=kit.sanitized_path(), home=home)
    return r, kit.tree_snapshot(ch) != before


def _fatal_arm(repo: Path):
    """run() in a child with a seam projector whose plan() raises. Returns (result, leftover tree)."""
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    code = (
        "import sys, types\n"
        f"sys.path.insert(0, {str(repo)!r})\n"
        "from modules.host_interop import codex_installer as ci\n"
        "m = types.ModuleType('hi_seam')\n"
        "m.CODEX_PROJECTOR = True\n"
        "m.PROJECTOR_ORDER = 99\n"
        "def plan(ctx):\n"
        "    raise RuntimeError('seam boom')\n"
        "m.plan = plan\n"
        f"sys.exit(ci.run({str(repo)!r}, {str(ch)!r}, False, extra_projectors=(m,)))\n"
    )
    r = kit.run_child_code(code, ch.parent, home)
    return r, kit.tree_snapshot(ch)


def gate_tracer():
    g = "V-HI-TRACER"
    name = tracer_skill()
    if not kit.check(f"{g}:tracer-declared", bool(name), f"tracer skill declared: {name}",
                     "no skill declared hosts.codex.compatible in tools/_inventory/skills.json"):
        return
    home = kit.make_temp_home()
    if not kit.check(f"{g}:home-precondition", kit.home_precondition(home),
                     "child Path.home() equals the temp home", "child Path.home() is not the temp home; refusing to run"):
        return
    repo = kit.make_temp_repo()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    planted = ch / "auth.json"
    planted.write_text('{"planted": "harmless-constant"}\n', encoding="utf-8")
    st0 = os.stat(planted)
    before = kit.tree_snapshot(ch)

    r = kit.run_cli(cli_args(ch, repo), path=kit.sanitized_path(), home=home)
    kit.check(f"{g}:cli-exit0", r.rc == 0, "--host codex exits 0", f"--host codex exited {r.rc}: {r.out[-300:]} {r.err[-300:]}")
    skill = ch / "skills" / name / "SKILL.md"
    if not kit.check(f"{g}:skill-written", skill.is_file(), f"skills/{name}/SKILL.md written", f"{skill} missing"):
        return
    after = kit.tree_snapshot(ch)
    new_keys = set(after) - set(before)
    # 02-02: the full projection supersedes the single-skill tracer; every declared skill may appear, nothing else.
    inv = json.loads((PP / "tools" / "_inventory" / "skills.json").read_text(encoding="utf-8"))
    declared = [i["name"] for i in inv["items"]
                if isinstance(((i.get("hosts") or {}).get("codex")), dict) and i["hosts"]["codex"].get("compatible") is True]
    # 02-04: the ownership manifest is the one legitimate non-skill artifact of an apply.
    allowed = ({"skills"} | {f"skills/{n}" for n in declared} | {f"skills/{n}/SKILL.md" for n in declared}
               | {".cpp-host-interop", ".cpp-host-interop/manifest.json"})
    kit.check(f"{g}:only-skill-added", new_keys == allowed and all(after[k] == before[k] for k in before),
              "only the skill subtree was added; planted auth.json untouched in the tree snapshot",
              f"unexpected tree change: new={sorted(new_keys)}")
    st1 = os.stat(planted)
    kit.check(f"{g}:auth-stat", (st0.st_size, st0.st_mtime_ns) == (st1.st_size, st1.st_mtime_ns),
              "planted auth.json stat unchanged", "planted auth.json stat changed")

    projected = skill.read_bytes()
    head, body = parse_projected(projected)
    src = (PP / "skills" / name / "SKILL.md").read_bytes()
    sm = FM_RE.match(src)
    keys = [ln.split(":", 1)[0] for ln in (head or "").split("\n")]
    kit.check(f"{g}:frontmatter-keys", head is not None and keys == ["name", "description"],
              "frontmatter has exactly the keys name and description", f"frontmatter keys wrong: {keys}")
    desc_line = (head or "").split("\n")[-1]
    desc_val = desc_line.split(":", 1)[1].strip() if ":" in desc_line else ""
    try:
        dq = desc_val.startswith('"') and isinstance(json.loads(desc_val), str)
    except ValueError:
        dq = False
    kit.check(f"{g}:description-quoted", dq, "description is a double-quoted string", f"description not double-quoted: {desc_val[:60]!r}")
    kit.check(f"{g}:body-identical", bool(sm) and body == src[sm.end():],
              "body equals the source body byte for byte", "projected body differs from the source body")

    # Codex's own validator, isolated, on a scratch copy in a scratch cwd
    if not VALIDATOR.is_file():
        kit.unmeasured(f"{g}:validator", f"{VALIDATOR} not found")
    else:
        pre = kit.run_proc([kit.PY, "-I", "-c", "import yaml"], kit._child_env(home), home, 30)
        if pre.rc != 0:
            kit.unmeasured(f"{g}:validator", "PyYAML does not import under python -I; validator cannot run")
        else:
            v = sandbox_validate(projected, name, home)
            kit.check(f"{g}:validator-pass", v.rc == 0, f"python -I quick_validate.py passes: {v.out.strip()[:80]}",
                      f"validator rejected the projected skill: rc={v.rc} {v.out[-200:]} {v.err[-200:]}")
            stripped = body if body is not None else b"no front matter\n"
            c = sandbox_validate(stripped, name, home)
            kit.check(f"{g}:validator-can-fail", c.rc != 0, "stripped-front-matter control fails the validator",
                      "validator accepted a skill with no front matter; instrument cannot fail")

    # dry-run arm + removed-guard mutant
    dr, changed = _dry_arm(repo)
    kit.check(f"{g}:dry-run", dr.rc == 0 and not changed and f"WOULD CREATE skills/{name}/SKILL.md" in dr.out.replace("\\", "/"),
              "--dry-run leaves the empty home unchanged and prints the create line",
              f"dry-run wrong: rc={dr.rc} changed={changed} out={dr.out[-200:]}")
    try:
        mrepo = kit.make_temp_repo({"codex_installer.py": ("if dry_run:  # DRYRUN-GUARD", "if False:  # DRYRUN-GUARD")})
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-dryrun", f"mutant not applicable: {exc}")
    else:
        _, mchanged = _dry_arm(mrepo)
        kit.check(f"{g}:mutant-dryrun", mchanged, "removed dry-run guard writes, the dry-run arm reports RED",
                  "removed dry-run guard was not caught (dry-run arm saw no write)")

    # fatal projector: nothing written, rc 4; apply-as-you-go mutant must leave the skill behind
    fr, left = _fatal_arm(repo)
    kit.check(f"{g}:fatal-projector", fr.rc == 4 and "FATAL" in fr.out and left == {},
              "raising projector -> rc 4, FATAL line, home tree unchanged",
              f"fatal arm wrong: rc={fr.rc} left={sorted(left)} out={fr.out[-200:]} err={fr.err[-200:]}")
    try:
        arepo = kit.make_temp_repo({"codex_installer.py": (
            "plans.append(res)  # PLAN-COLLECT",
            "plans.append(res); [write_file(home, a.rel, a.content) for a in res.actions]  # PLAN-COLLECT")})
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-apply-as-you-go", f"mutant not applicable: {exc}")
    else:
        _, aleft = _fatal_arm(arepo)
        kit.check(f"{g}:mutant-apply-as-you-go", f"skills/{name}/SKILL.md" in aleft,
                  "apply-as-you-go mutant leaves the skill behind, the fatal arm reports RED",
                  "apply-as-you-go mutant was not caught")

    # target guard, in process (lexical rules fire before any filesystem call)
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import codex_home as chm
    outside = kit.make_temp_dir("hi-outside-") / "x.txt"
    arms = {
        "outside-home": str(outside),
        "auth-json": "auth.json",
        "token-name": "skills/my-token.txt",
        "under-claude": str(Path.home() / ".claude" / "settings.json"),
    }
    for label, tgt in arms.items():
        try:
            chm.assert_codex_target(ch, tgt)
            kit.fail(f"{g}:target-{label}", f"assert_codex_target accepted {tgt}")
        except ValueError as exc:
            kit.ok(f"{g}:target-{label}", f"refused: {exc}")
    try:
        chm.assert_codex_target(ch, f"skills/{name}/SKILL.md")
        kit.ok(f"{g}:target-control", "an ordinary skill path is accepted (instrument can pass)")
    except ValueError as exc:
        kit.fail(f"{g}:target-control", f"ordinary skill path refused: {exc}")
    try:
        chm.write_file(ch, "auth.json", b"overwrite attempt\n")
        kit.fail(f"{g}:write-refusal", "write_file wrote auth.json")
    except ValueError:
        st2 = os.stat(planted)
        kit.check(f"{g}:write-refusal", (st0.st_size, st0.st_mtime_ns) == (st2.st_size, st2.st_mtime_ns),
                  "write_file refuses auth.json and its stat is unchanged", "auth.json stat changed after refused write")


# --------------------------------------------------------------------------- V-HI-NO-CLAUDE-ON-PATH

def _wrapper(scratch: Path, exe: list, tag: str) -> Path:
    w = scratch / f"wrapper_{tag}.py"
    w.write_text(
        "import runpy, subprocess, sys\n"
        f"subprocess.run({exe!r}, check=True, capture_output=True)\n"
        f"sys.argv = [{str(kit.INSTALL_SCRIPT)!r}] + sys.argv[1:]\n"
        f"runpy.run_path({str(kit.INSTALL_SCRIPT)!r}, run_name='__main__')\n", encoding="utf-8")
    return w


def gate_no_claude():
    g = "V-HI-NO-CLAUDE-ON-PATH"
    p = kit.sanitized_path()
    found = shutil.which("claude", path=p)
    if not kit.check(f"{g}:precondition", found is None,
                     "shutil.which('claude') on the child PATH is None", f"child PATH still resolves claude: {found}"):
        return
    name = tracer_skill()
    repo = kit.make_temp_repo()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    r = kit.run_cli(cli_args(ch, repo), path=p)
    skill = ch / "skills" / name / "SKILL.md"
    kit.check(f"{g}:cli", r.rc == 0 and skill.is_file(), "--host codex exits 0 and writes the skill without claude on PATH",
              f"codex run failed without claude: rc={r.rc} {r.out[-200:]} {r.err[-300:]}")

    scratch = kit.make_temp_dir("hi-wrap-")
    ch2 = kit.make_temp_dir("hi-codex-") / "codex"
    ctl = kit.run_cli(cli_args(ch2, repo), path=p, script=_wrapper(scratch, [kit.PY, "--version"], "ctl"))
    kit.check(f"{g}:wrapper-control", ctl.rc == 0 and (ch2 / "skills" / name / "SKILL.md").is_file(),
              "wrapper that runs python --version still delegates and passes (wrapper machinery is sound)",
              f"wrapper control failed: rc={ctl.rc} {ctl.err[-300:]}")
    ch3 = kit.make_temp_dir("hi-codex-") / "codex"
    mut = kit.run_cli(cli_args(ch3, repo), path=p, script=_wrapper(scratch, ["claude", "--version"], "mut"))
    kit.check(f"{g}:mutant-requires-claude", mut.rc != 0,
              "requires-claude wrapper is RED under the same PATH (the arm can see a claude dependency)",
              "requires-claude wrapper passed; the arm cannot see a claude dependency")


# --------------------------------------------------------------------------- driver

BUILTIN = {
    "V-HI-LOADER": gate_loader,
    "V-HI-TRACER": gate_tracer,
    "V-HI-NO-CLAUDE-ON-PATH": gate_no_claude,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="V-HI-* installer gates")
    ap.add_argument("--only", default=None, help="comma list of gate ids")
    ap.add_argument("--list", action="store_true", help="print registered gate ids")
    args = ap.parse_args(argv)

    sib, errors = load_siblings(os.environ.get("HI_GATES_DIR") or HERE)
    registry = dict(BUILTIN)
    for gid, fn in sib.items():
        if gid in registry:
            errors.append(f"duplicate gate id {gid}")
        registry[gid] = fn
    if args.list:
        for gid in sorted(registry):
            print(gid)
        return 1 if errors else 0
    wanted = [s.strip() for s in args.only.split(",") if s.strip()] if args.only else sorted(registry)
    unknown = [w for w in wanted if w not in registry]
    if unknown:
        print(f"unknown gate id(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    bad = bool(errors)
    for e in errors:
        print(f"GATE LOADER: FAIL {e}")
    verdicts = {}
    for gid in wanted:
        print(f"== {gid}")
        kit.RESULTS.pop(gid, None)
        try:
            registry[gid]()
        except Exception as exc:
            kit.fail(gid, f"gate raised {exc!r}")
        res = kit.RESULTS.get(gid)
        if res is None or not (res["ok"] or res["fail"] or res["unmeasured"]):
            kit.unmeasured(gid, "gate returned without an ok/fail verdict")
            res = kit.RESULTS[gid]
        verdicts[gid] = "FAIL" if res["fail"] else ("UNMEASURED" if res["unmeasured"] else "OK")
    print()
    for gid in wanted:
        print(f"GATE {gid}: {verdicts[gid]}")
        bad = bad or verdicts[gid] != "OK"
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
