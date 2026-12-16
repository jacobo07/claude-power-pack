"""V-PRINT-* -- `kclaude -p` is a pure passthrough (T-KCLAUDE-PRINT-PASSTHROUGH-001).

Why (2026-12-10): Orca X sends its commit-message AI (`claude -p`, read by a
program) through the same agentCmdOverrides.claude command as its panes. Once
that override is "kclaude", a print call must reach claude with the same args,
the same stdin and the same exit code, and nothing kclaude prints may be mixed
into the answer.

Measured while building it: the old `[CmdletBinding()]` param block bound `-p`
by prefix to a PowerShell common parameter, so `kclaude -p "say hi"` reached
claude as a bare interactive launch with the prompt gone. V-PRINT-ARGS holds that.

Drives the real launcher with a stub `claude` first on PATH. Two-sided: an
interactive launch must NOT take the passthrough, and a mutant launcher with the
guard disabled must take the normal path (proof the trace can say no).

  python tools/test_kclaude_print_passthrough.py          # judge the live launcher
  KCLAUDE_PS1=<copy> python tools/...                      # judge a copy

Exit 0 = all pass, 1 = a gate failed, 2 = HARNESS-FAILED.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HOME = Path.home()
PS1 = Path(os.environ.get("KCLAUDE_PS1") or HOME / ".claude" / "bin" / "kclaude.ps1")
POWERSHELL = r"C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe"
GUARD_RE = re.compile(r"^if \(\$ClaudeArgs \| Where-Object \{ \$_ -in @\('-p', '--print'\)", re.M)

STUB_PS1 = (
    "$A = [string[]]@($args)\r\n"
    "$in = ''\r\n"
    "try { if ([Console]::IsInputRedirected) { $in = [Console]::In.ReadToEnd().Trim() } } catch { }\r\n"
    "[Console]::Out.Write('STUB:' + ($A -join '|') + ';STDIN=' + $in)\r\n"
    "exit 7\r\n"
)

passes = fails = 0


def _ok(gate, ev):
    global passes
    passes += 1
    print(f"PASS {gate}: {ev}")


def _fail(gate, ev):
    global fails
    fails += 1
    print(f"FAIL {gate}: {ev}")


def run(root: Path, ps1: Path, args: list[str]):
    bin_dir, temp, state = root / "bin", root / "temp", root / "state"
    for d in (bin_dir, temp, state):
        d.mkdir(parents=True, exist_ok=True)
    (bin_dir / "stub.ps1").write_text(STUB_PS1, encoding="ascii")
    (bin_dir / "claude.cmd").write_text(
        '@echo off\r\n"%s" -NoProfile -ExecutionPolicy Bypass -File "%%~dp0stub.ps1" %%*\r\n'
        "exit /b %%ERRORLEVEL%%\r\n" % POWERSHELL, encoding="ascii")
    trace = root / "trace.txt"
    env = dict(os.environ)
    env.update(PATH=f"{bin_dir};{env.get('PATH', '')}", TEMP=str(temp), TMP=str(temp),
               CLAUDE_STATE_DIR=str(state), KCLAUDE_TRACE_FILE=str(trace))
    argv = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1), *args]
    p = subprocess.run(argv, env=env, input="STDIN-X\n", capture_output=True, text=True, timeout=120)
    steps = trace.read_text(encoding="ascii").split() if trace.exists() else []
    if p.returncode not in (0, 7) or (not p.stdout and not steps):
        print(f"  [diag] rc={p.returncode} stderr={p.stderr.strip()[:300]!r}")
    return p.returncode, p.stdout.strip(), steps


def main() -> int:
    if not PS1.exists():
        print(f"HARNESS-FAILED: launcher not found: {PS1}")
        return 2
    src = PS1.read_text(encoding="utf-8")
    if not GUARD_RE.search(src):
        _fail("V-PRINT-GUARD-PRESENT", f"no print-mode guard in {PS1}")
        print(f"PRINT_PASS={passes}/{passes + fails}")
        return 1
    root = Path(tempfile.mkdtemp(prefix="kclaude-print-"))
    try:
        rc, out, steps = run(root / "a", PS1, ["-p", "say hi", "--output-format", "text"])
        want = "STUB:-p|say hi|--output-format|text;STDIN=STDIN-X"
        (_ok if out == want else _fail)("V-PRINT-ARGS", f"stdout={out!r}")
        (_ok if out.startswith("STUB:") else _fail)("V-PRINT-PURE", f"nothing before the answer: {out[:40]!r}")
        (_ok if rc == 7 else _fail)("V-PRINT-RC", f"exit code propagated rc={rc}")
        (_ok if steps == ["print-passthrough"] else _fail)("V-PRINT-NO-STEPS", f"trace={steps}")

        rc, out, steps = run(root / "b", PS1, ["--resume", "abc-123", "--print", "two words"])
        (_ok if out == "STUB:--resume|abc-123|--print|two words;STDIN=STDIN-X" else _fail)(
            "V-PRINT-LONG-FLAG", f"stdout={out!r}")

        rc, out, steps = run(root / "c", PS1, ["--dangerously-skip-permissions"])
        (_ok if "launch" in steps and "print-passthrough" not in steps else _fail)(
            "V-PRINT-INTERACTIVE-UNTOUCHED", f"trace={steps}")

        mutant = root / "mutant-kclaude.ps1"
        mutant.write_text(
            GUARD_RE.sub("if ($false -and ($ClaudeArgs | Where-Object { $_ -in @('-p', '--print')", src)
            .replace("$_ -like '--print=*' }) {", "$_ -like '--print=*' })) {", 1), encoding="utf-8")
        rc, out, steps = run(root / "d", mutant, ["-p", "say hi", "--output-format", "text"])
        (_ok if "print-passthrough" not in steps and "launch" in steps else _fail)(
            "V-PRINT-MUTANT-CAUGHT", f"guard disabled -> normal path taken, trace={steps}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(f"PRINT_PASS={passes}/{passes + fails}  threshold=7/7")
    return 0 if fails == 0 and passes == 7 else 1


if __name__ == "__main__":
    raise SystemExit(main())
