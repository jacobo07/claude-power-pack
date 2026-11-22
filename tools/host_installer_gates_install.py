#!/usr/bin/env python3
"""V-HI-CLAUDE-UNCHANGED, V-HI-HOST-BOTH, V-HI-PS1-PASSTHROUGH (plan 02-01 Task 2).

Discovered by tools/test_host_installer.py through the host_installer_gates_*.py glob.
The Claude half of the installer is NEVER applied here: every run is --dry-run, under a temp
USERPROFILE/HOME, with the snapshot task disabled. The real ~/.claude/settings.json is only hashed.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import host_installer_gate_kit as kit  # noqa: E402

PP = kit.PP
BASELINE_COMMIT = "26853b25"
BASELINE_REL = "tools/install_global_core.py"
GIT_EXE = r"C:\Program Files\Git\cmd\git.exe"
ISO_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z")
PS1 = PP / "install-global.ps1"
SH = PP / "install-global.sh"


# --------------------------------------------------------------------------- helpers

def _git() -> str:
    return GIT_EXE if os.path.isfile(GIT_EXE) else (shutil.which("git") or GIT_EXE)


def export_baseline() -> Path:
    """git archive of the baseline installer script, unpacked with the stdlib tarfile. The script reads every
    sibling (settings_merger, inventories) from --repo, so the one file is the whole baseline behaviour."""
    r = subprocess.run([_git(), "-C", str(PP), "archive", BASELINE_COMMIT, BASELINE_REL],
                       capture_output=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"git archive {BASELINE_COMMIT} failed: {r.stderr.decode('utf-8', 'replace')[:300]}")
    dest = kit.make_temp_dir("hi-baseline-")
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
        for m in tf.getmembers():
            if m.isfile() and m.name == BASELINE_REL:
                target = dest / "tools" / "install_global_core.py"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tf.extractfile(m).read())
    script = dest / "tools" / "install_global_core.py"
    if not script.is_file():
        raise RuntimeError("baseline script missing after unpack")
    return script


def mutant_script(old: str, new: str) -> Path:
    """Single-file source-substitution copy of the CURRENT installer (old must occur exactly once)."""
    d = kit.make_temp_dir("hi-igc-mut-")
    (d / "tools").mkdir()
    shutil.copyfile(kit.INSTALL_SCRIPT, d / "tools" / "install_global_core.py")
    kit.apply_mutation(d, "tools/install_global_core.py", old, new)
    return d / "tools" / "install_global_core.py"


def norm(text: str) -> str:
    return ISO_TS_RE.sub("<ISO_TS>", text)


def real_settings_hash() -> str:
    p = Path.home() / ".claude" / "settings.json"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "absent"


def make_settings() -> Path:
    s = kit.make_temp_dir("hi-settings-") / "settings.json"
    s.write_text("{}\n", encoding="utf-8")
    return s


def dry_args(settings: Path, *extra):
    return ["--dry-run", "--settings", settings, "--repo", PP, *extra]


def diff_hint(a: str, b: str) -> str:
    al, bl = a.splitlines(), b.splitlines()
    for i in range(max(len(al), len(bl))):
        x = al[i] if i < len(al) else "<EOF>"
        y = bl[i] if i < len(bl) else "<EOF>"
        if x != y:
            return f"first diff at line {i + 1}: current={x[:100]!r} baseline={y[:100]!r}"
    return "no line diff (byte diff)"


def _wrapper(scratch: Path, exe: list, tag: str) -> Path:
    w = scratch / f"wrapper_{tag}.py"
    w.write_text(
        "import runpy, subprocess, sys\n"
        f"subprocess.run({exe!r}, check=True, capture_output=True)\n"
        f"sys.argv = [{str(kit.INSTALL_SCRIPT)!r}] + sys.argv[1:]\n"
        f"runpy.run_path({str(kit.INSTALL_SCRIPT)!r}, run_name='__main__')\n", encoding="utf-8")
    return w


def path_without_codex() -> str:
    p = kit.sanitized_path(without=("claude", "codex"))
    node = shutil.which("node")  # the claude flow may probe node; keep it available when it holds no codex
    if node and not kit._holds(str(Path(node).parent), ("codex",)):
        p = p + os.pathsep + str(Path(node).parent)
    return p


# --------------------------------------------------------------------------- V-HI-CLAUDE-UNCHANGED

def gate_claude_unchanged():
    g = "V-HI-CLAUDE-UNCHANGED"
    home = kit.make_temp_home()
    if not kit.check(f"{g}:home-precondition", kit.home_precondition(home),
                     "child Path.home() equals the temp home", "child Path.home() is not the temp home; refusing to run"):
        return
    try:
        base = export_baseline()
    except Exception as exc:
        kit.fail(f"{g}:baseline-export", f"baseline {BASELINE_COMMIT} export failed: {exc}")
        return
    kit.ok(f"{g}:baseline-export", f"baseline {BASELINE_COMMIT} installer exported from git ({base.stat().st_size} bytes)")
    settings = make_settings()
    real0 = real_settings_hash()
    tree0 = kit.tree_snapshot(home)

    cur = kit.run_cli(dry_args(settings), home=home)
    old = kit.run_cli(dry_args(settings), home=home, script=base)
    cn, bn = norm(cur.out), norm(old.out)
    eq = cur.rc == old.rc and cn.encode("utf-8") == bn.encode("utf-8")
    kit.check(f"{g}:equality", eq and cur.rc == 0 and len(cn) > 200,
              f"default (no --host) dry-run stdout is byte-identical to {BASELINE_COMMIT} after ISO_TS normalisation "
              f"(rc {cur.rc}, {len(cn)} chars)",
              f"default dry-run differs from baseline: rc cur={cur.rc} base={old.rc}; {diff_hint(cn, bn)}; "
              f"err={cur.err[-200:]} / {old.err[-200:]}")
    kit.check(f"{g}:home-tree", kit.tree_snapshot(home) == tree0, "temp HOME tree identical before and after both runs",
              "temp HOME tree changed by a dry-run")
    kit.check(f"{g}:real-settings", real_settings_hash() == real0,
              "real ~/.claude/settings.json hash unchanged", "real ~/.claude/settings.json changed")

    # arm 2: no codex anywhere on PATH
    p = path_without_codex()
    found = shutil.which("codex", path=p)
    if kit.check(f"{g}:no-codex-precondition", found is None, "shutil.which('codex') on the child PATH is None",
                 f"child PATH still resolves codex: {found}"):
        nc = kit.run_cli(dry_args(settings), path=p, home=home)
        kit.check(f"{g}:no-codex-path", nc.rc == 0, "default claude run exits 0 with codex absent from PATH",
                  f"default claude run failed without codex: rc={nc.rc} {nc.out[-200:]} {nc.err[-300:]}")

    # mutants (each must be RED on the arm it targets)
    try:
        mdef = mutant_script('default="claude",', 'default="codex",')
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-default-codex", f"mutant not applicable: {exc}")
    else:
        mo = kit.run_cli(dry_args(settings), home=home, script=mdef)
        kit.check(f"{g}:mutant-default-codex", not (mo.rc == old.rc and norm(mo.out) == bn),
                  "default-to-codex mutant is RED on the equality arm", "default-to-codex mutant matched the baseline")
    try:
        mx = mutant_script('print(f"  run_ts   : {ISO_TS}")',
                           'print(f"  run_ts   : {ISO_TS}")\n    print("extra")')
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-extra-line", f"mutant not applicable: {exc}")
    else:
        mo = kit.run_cli(dry_args(settings), home=home, script=mx)
        kit.check(f"{g}:mutant-extra-line", not (mo.rc == old.rc and norm(mo.out) == bn),
                  "extra-line mutant is RED on the equality arm", "extra-line mutant matched the baseline")
    scratch = kit.make_temp_dir("hi-wrap-")
    ctl = kit.run_cli(dry_args(settings), path=p, home=home, script=_wrapper(scratch, [kit.PY, "--version"], "ctl"))
    kit.check(f"{g}:wrapper-control", ctl.rc == 0, "wrapper that runs python --version still delegates and passes",
              f"wrapper control failed: rc={ctl.rc} {ctl.err[-300:]}")
    mc = kit.run_cli(dry_args(settings), path=p, home=home, script=_wrapper(scratch, ["codex", "--version"], "mut"))
    kit.check(f"{g}:mutant-requires-codex", mc.rc != 0,
              "requires-codex wrapper is RED on the PATH-without-codex arm",
              "requires-codex wrapper passed; the arm cannot see a codex dependency")
    kit.check(f"{g}:real-settings-final", real_settings_hash() == real0,
              "real ~/.claude/settings.json hash unchanged after all arms", "real ~/.claude/settings.json changed")


# --------------------------------------------------------------------------- V-HI-HOST-BOTH

_TAIL_CODE = (
    "import importlib.util, sys, types\n"
    "from pathlib import Path\n"
    "spec = importlib.util.spec_from_file_location('igc_tail', {script!r})\n"
    "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
    "ns = types.SimpleNamespace(host='both', codex_home={ch!r}, dry_run=True)\n"
    "rc = m._both_tail(ns, Path({repo!r}), {rc})\n"
    "print('TAIL_RC', rc)\n"
)


def _tail_arm(script: Path, rc_in: int):
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    code = _TAIL_CODE.format(script=str(script), ch=str(ch), repo=str(PP), rc=rc_in)
    return kit.run_child_code(code, ch.parent, home), kit.tree_snapshot(ch)


def gate_host_both():
    g = "V-HI-HOST-BOTH"
    home = kit.make_temp_home()
    if not kit.check(f"{g}:home-precondition", kit.home_precondition(home),
                     "child Path.home() equals the temp home", "child Path.home() is not the temp home; refusing to run"):
        return
    settings = make_settings()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    real0 = real_settings_hash()
    h0, c0 = kit.tree_snapshot(home), kit.tree_snapshot(ch)
    r = kit.run_cli(dry_args(settings, "--host", "both", "--codex-home", ch), home=home)
    out = r.out.replace("\\", "/")
    ci = out.find("Codex half (--host both)")
    cb = out.find("Claude Power Pack")
    kit.check(f"{g}:both-dry", r.rc == 0 and cb != -1 and ci != -1 and cb < ci and "WOULD CREATE" in out[ci:],
              "--host both --dry-run exits 0, prints the claude banner then the codex section with its create line",
              f"both dry-run wrong: rc={r.rc} claude_at={cb} codex_at={ci} out={r.out[-300:]} err={r.err[-300:]}")
    kit.check(f"{g}:trees", kit.tree_snapshot(home) == h0 and kit.tree_snapshot(ch) == c0,
              "temp HOME tree and temp CODEX_HOME tree unchanged by the dry-run", "a temp tree changed in the both dry-run")
    kit.check(f"{g}:real-settings", real_settings_hash() == real0,
              "real ~/.claude/settings.json hash unchanged", "real ~/.claude/settings.json changed")

    miss = kit.make_temp_dir("hi-nosettings-") / "missing.json"
    r2 = kit.run_cli(dry_args(miss, "--host", "both", "--codex-home", ch), home=home)
    kit.check(f"{g}:claude-fail-skips-codex", r2.rc == 5 and "Codex half" not in r2.out,
              "missing settings: exit 5 and the codex section is absent",
              f"claude failure arm wrong: rc={r2.rc} out={r2.out[-200:]}")

    # the tail itself, in a child: a non-zero claude rc must not run the codex half; mutants must go RED
    res, tree = _tail_arm(kit.INSTALL_SCRIPT, 1)
    kit.check(f"{g}:tail-nonzero", "TAIL_RC 1" in res.out and "Codex half" not in res.out and tree == {},
              "_both_tail(rc=1) returns 1 and never runs the codex half",
              f"tail non-zero arm wrong: rc={res.rc} out={res.out[-200:]} err={res.err[-300:]}")
    res, tree = _tail_arm(kit.INSTALL_SCRIPT, 0)
    kit.check(f"{g}:tail-zero", "TAIL_RC 0" in res.out and "Codex half" in res.out,
              "_both_tail(rc=0) runs the codex half (control: the instrument can see it run)",
              f"tail zero arm wrong: rc={res.rc} out={res.out[-200:]} err={res.err[-300:]}")
    try:
        m_run = mutant_script('if args.host != "both" or rc != 0:', "if args.host != \"both\":")
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-runs-after-failure", f"mutant not applicable: {exc}")
    else:
        res, _ = _tail_arm(m_run, 1)
        kit.check(f"{g}:mutant-runs-after-failure", "Codex half" in res.out,
                  "runs-codex-after-claude-failure mutant is RED on the tail arm",
                  "mutant that ignores the claude rc was not caught")
    try:
        m_skip = mutant_script('if args.host != "both" or rc != 0:', "if True:")
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-no-codex-section", f"mutant not applicable: {exc}")
    else:
        mr = kit.run_cli(dry_args(settings, "--host", "both", "--codex-home", ch), home=home, script=m_skip)
        kit.check(f"{g}:mutant-no-codex-section", "Codex half (--host both)" not in mr.out,
                  "no-codex-section mutant is RED on the both-dry arm", "mutant without a codex section was not caught")


# --------------------------------------------------------------------------- V-HI-PS1-PASSTHROUGH

def _powershell() -> str:
    root = os.environ.get("SystemRoot", r"C:\Windows")
    p = Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(p) if p.is_file() else (shutil.which("powershell.exe") or "powershell.exe")


def run_ps1(home: Path, *ps_args):
    env = kit._child_env(home, None, {"CLAUDE_PY_EXE": kit.PY})
    cmd = [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PS1), *[str(a) for a in ps_args]]
    return kit.run_proc(cmd, env, PP, 120)


def invoking_tokens(out: str):
    for ln in out.splitlines():
        if ln.startswith("Invoking:"):
            return ln.split()
    return None


def gate_ps1_passthrough():
    g = "V-HI-PS1-PASSTHROUGH"
    if not PS1.is_file():
        kit.fail(g, f"{PS1} missing")
        return
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    c0 = kit.tree_snapshot(ch)
    r = run_ps1(home, "-Host", "codex", "-CodexHome", ch, "-DryRun")
    toks = invoking_tokens(r.out)
    good = (r.rc == 0 and toks is not None and "--host" in toks and toks[toks.index("--host") + 1] == "codex"
            and "--codex-home" in toks and toks[toks.index("--codex-home") + 1] == str(ch) and "--dry-run" in toks)
    kit.check(f"{g}:host-codex", good, "-Host codex -CodexHome <tmp> -DryRun exits 0 and forwards --host codex --codex-home <tmp> --dry-run",
              f"ps1 passthrough wrong: rc={r.rc} invoking={toks} err={r.err[-300:]} out={r.out[-300:]}")
    kit.check(f"{g}:codex-tree", kit.tree_snapshot(ch) == c0, "temp CODEX_HOME unchanged by the dry-run",
              "temp CODEX_HOME changed by the ps1 dry-run")

    r = run_ps1(home, "-DryRun", "-Settings", make_settings())
    toks = invoking_tokens(r.out)
    kit.check(f"{g}:no-host-token", toks is not None and "--host" not in toks and "--codex-home" not in toks
              and "--rollback" not in toks and "--check" not in toks and "--repair" not in toks and "--dry-run" in toks,
              "without -Host the Invoking line has no --host (nor any new token): argv is exactly the old one",
              f"default ps1 argv wrong: rc={r.rc} invoking={toks} err={r.err[-200:]}")

    r = run_ps1(home, "-Host", "codex", "-CodexHome", ch, "-DryRun", "-Rollback", "-Check", "-Repair")
    toks = invoking_tokens(r.out)
    kit.check(f"{g}:rollback-check-repair", toks is not None and all(t in toks for t in ("--rollback", "--check", "--repair")),
              "-Rollback -Check -Repair are forwarded as --rollback --check --repair (python side lands in 02-04)",
              f"switch forwarding wrong: rc={r.rc} invoking={toks} err={r.err[-200:]}")
    kit.check(f"{g}:codex-tree-switches", kit.tree_snapshot(ch) == c0, "temp CODEX_HOME unchanged after the switch arm",
              "temp CODEX_HOME changed after the switch arm")

    r = run_ps1(home, "-Host", "bogus", "-CodexHome", ch, "-DryRun")
    kit.check(f"{g}:bogus-host", r.rc != 0 and invoking_tokens(r.out) is None,
              "-Host bogus exits non-zero before Python runs (no Invoking line)",
              f"bogus host not refused early: rc={r.rc} invoking={invoking_tokens(r.out)}")

    ps1_text = PS1.read_text(encoding="utf-8")
    kit.check(f"{g}:no-host-param", re.search(r"\[string\]\s*\$Host\b", ps1_text) is None
              and "$TargetHost" in ps1_text and "Alias('Host')" in ps1_text,
              "$TargetHost carries the Host alias; no parameter is named $Host",
              "install-global.ps1 parameter naming wrong")

    sh_text = SH.read_text(encoding="utf-8")
    kit.check(f"{g}:sh-static", '"$@"' in sh_text and "--host" not in sh_text,
              'install-global.sh forwards "$@" and hard-codes no --host',
              'install-global.sh lost "$@" forwarding or hard-codes --host')


GATES = {
    "V-HI-CLAUDE-UNCHANGED": gate_claude_unchanged,
    "V-HI-HOST-BOTH": gate_host_both,
    "V-HI-PS1-PASSTHROUGH": gate_ps1_passthrough,
}
