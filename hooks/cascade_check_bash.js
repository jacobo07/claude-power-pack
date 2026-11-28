#!/usr/bin/env node
// PreToolUse Cascade Prevention gate -- BL-CASCADE-001 wiring.
// Checks Bash/PowerShell commands before execution. A C4+ cascade hit OR a
// dangerous-command-registry match -> DENY THE TOOL. Everything else passes.
// Fail-open on any internal error: a guard that crashes is worse than
// one that under-fires.
//
// =========================================================================
// 2026-09-04 -- TWO MEASURED DEFECTS, BOTH FIXED HERE. Read before editing.
// =========================================================================
//
// (1) THE DEAD SCREEN. This gate used to emit `{continue:false, stopReason}`.
//     In the harness contract `continue:false` does not deny a TOOL -- it
//     HALTS THE AGENT. The turn ends at the tool boundary, so no assistant
//     text follows and, critically, the Stop chain never runs: `closer-guard.js`
//     (which exists precisely to kill text-less turns, class SILENT_TOOL_STOP)
//     is a Stop hook and is structurally unable to see a turn that was
//     terminated before Stop. The Owner sees a frozen screen and only ESC
//     recovers. This is the cross-repo hang reported as "me pasa en todos mis
//     repos": the gate is global, so the dead screen is global.
//
//     PROOF, one session, two blocks (KobiiCraft Core Files, 2026-09-04):
//       * R1 anti-thrash denied an `Edit` via the dispatcher's exit-2 path,
//         which maps to `permissionDecision:'deny'`. The agent read the reason
//         and carried on. No dead screen.
//       * THIS gate denied a `PowerShell` call via `continue:false`. The turn
//         died silently on the spot.
//     Same session, same agent, same kind of block. The only variable was the
//     output shape, so the output shape is the cause.
//
//     FIX: emit `hookSpecificOutput.permissionDecision:'deny'` -- the exact
//     shape hook-dispatcher.js already synthesises for exit-2 gates. The tool
//     is still blocked (enforcement is UNCHANGED); the reason is handed back to
//     the model; the turn continues; the Stop chain is reachable again.
//     `continue:false` is reserved for "stop the agent", which is never what a
//     per-tool safety gate means.
//
// (2) A STRING IS NOT A COMMAND. The detector received the raw command text, so
//     a dangerous pattern sitting inside a heredoc or a PowerShell here-string
//     -- i.e. the BODY OF A FILE BEING WRITTEN, frequently to another machine --
//     was read as if the agent were running it locally. The measured case: a
//     PowerShell here-string carrying a remote `run.sh` whose body contained
//     `git reset --hard origin/main`. Nothing was being reset locally; the line
//     was file content bound for a VPS. This is the same class the sibling
//     `windows-bash-bridge-guard.js` already handles by skipping heredoc bodies.
//
//     FIX: elide heredoc and here-string bodies before the probe, and SAY SO in
//     the advisory output. A narrowed aperture that nobody can see is how a gate
//     comes to mean nothing while still reporting green -- so the elision is
//     reported, never silent.
'use strict';

const { spawnSync } = require('node:child_process');
const path = require('node:path');
// A missing helper must never take the HR-CASCADE-002 block down with it: fall back to full text.
let firstInSession = () => true;
try { ({ firstInSession } = require(path.join(__dirname, 'advisory_once.js'))); } catch { /* full text */ }

const PP_ROOT = path.resolve(__dirname, '..');
const PY = process.env.PYTHON_BIN
  || (process.platform === 'win32'
    ? 'C:\\Users\\User\\AppData\\Local\\Programs\\Python\\Python312\\python.exe'
    : 'python3');
const DETECTOR_TIMEOUT_MS = 2500;
const MAX_COMMAND_LEN = 2000;  // commands beyond this are truncated for the probe

// The command text is passed via stdin (NOT interpolated into the -c
// body) so shell metacharacters in the command can never break the
// probe or inject code.
const PY_SCRIPT = `import json, os, sys
sys.path.insert(0, os.environ['PP_ROOT'])
from modules.cascade_prevention.engine import detect
from modules.cascade_prevention.dangerous_cmds import (
    is_dangerous, reasons, trap_warnings)
from modules.cascade_prevention.verification_state import was_verified
import re as _re
cmd = sys.stdin.read()
hits = detect('bash', {'command': cmd})

# HR-CASCADE-001 / HR-CASCADE-003 were implemented and unreachable: their
# surfaces were never dispatched and their 'verified' input had no producer
# anywhere in the estate. Both are supplied here, from the one hook that
# already sees every command.
#
# THREE-VALUED. was_verified() returns None when nothing was ever recorded,
# and a None NEVER fires either rule. A guard that treated "no record" as
# "tests failed" would block on its own ignorance.
_verified = was_verified()
if _verified is not None:
    if _re.search(r'\\bgit\\s+commit\\b', cmd):
        hits += detect('commit', {'is_commit': True, 'verified': _verified})
    if _re.search(r'\\b(deploy|kubectl\\s+apply|helm\\s+install|fly\\s+deploy)\\b',
                  cmd):
        hits += detect('deploy', {'is_deploy': True, 'tests_passed': _verified,
                                  'verified': _verified})

blockers = [h for h in hits if h.should_block]
warns = [h for h in hits if h.should_warn and not h.should_block]
danger = is_dangerous(cmd)
print(json.dumps({
    'block': bool(blockers) or danger,
    'cascade_blockers': len(blockers),
    'dangerous': danger,
    'reasons': (reasons(cmd) + [h.reason for h in blockers])[:4],
    'warnings': [h.reason for h in warns][:3],
    'verified': _verified,
    'traps': trap_warnings(cmd)[:3],
}))
`;

/**
 * Elide the bodies of heredocs and PowerShell here-strings.
 *
 * Those bodies are DATA the command WRITES, not commands the host RUNS -- most
 * often a script being shipped to another machine. Scanning them for local
 * danger asks the wrong question of the wrong machine.
 *
 * Deliberately conservative in one direction: if the command also carries a
 * LOCAL execution sink for that text (`Invoke-Expression` / `iex`, or a pipe
 * into a local shell), the body really can become a local command, so nothing
 * is elided and the full text is scanned. An `ssh ... bash` sink is remote by
 * construction and is not such a case.
 *
 * @returns {{text: string, elided: number, sink: boolean}}
 */
function elideLiteralBodies(cmd) {
  const LOCAL_SINK = /(?:\bInvoke-Expression\b|\biex\b\s|\|\s*(?:bash|sh|zsh)\b(?![^\n]*\bssh\b))/i;
  if (LOCAL_SINK.test(cmd)) return { text: cmd, elided: 0, sink: true };

  let elided = 0;
  let out = cmd;

  // PowerShell here-strings:  @'...'@   and   @"..."@
  out = out.replace(/@(['"])[\s\S]*?\1@/g, () => {
    elided += 1;
    return "'<here-string body elided>'";
  });

  // POSIX heredocs:  <<TAG ... TAG  |  <<'TAG' ... TAG  |  <<-TAG ... TAG
  out = out.replace(
    /<<-?\s*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\1[\s\S]*?^[ \t]*\2[ \t]*$/gm,
    () => {
      elided += 1;
      return '<<HEREDOC_BODY_ELIDED';
    });

  return { text: out, elided, sink: false };
}

function emit(obj) {
  process.stdout.write(JSON.stringify(obj));
  process.exit(0);
}

(async () => {
  let payload = '';
  try {
    process.stdin.setEncoding('utf8');
    for await (const chunk of process.stdin) payload += chunk;
  } catch {
    return emit({ continue: true });
  }

  // PowerShell 5.1 on Windows prepends a UTF-8 BOM on the pipe -- strip
  // (sibling fix to hooks/secret_firewall_gate.js + the BOM doctrine).
  if (payload.charCodeAt(0) === 0xFEFF) payload = payload.slice(1);

  let req;
  try {
    req = JSON.parse(payload);
  } catch {
    return emit({ continue: true });
  }

  // PowerShell is checked too. This gate accepted only Bash, while global
  // doctrine MANDATES the PowerShell tool for python/pytest/git/npm on this
  // host -- so the guard was blind to the surface it is most needed on, and
  // `Remove-Item -Recurse -Force`, a PowerShell-only pattern sitting in the
  // dangerous registry, could never fire. A registry entry with no reachable
  // input is not enforcement.
  if (!['Bash', 'PowerShell'].includes(req.tool_name || '')) {
    return emit({ continue: true });
  }

  const rawCommand = ((req.tool_input || {}).command || '');
  if (!rawCommand.trim()) return emit({ continue: true });

  const { text: scanned, elided, sink } = elideLiteralBodies(rawCommand);
  const command = scanned.slice(0, MAX_COMMAND_LEN);

  let result;
  try {
    result = spawnSync(PY, ['-c', PY_SCRIPT], {
      input: command,
      env: { ...process.env, PP_ROOT },
      encoding: 'utf8',
      timeout: DETECTOR_TIMEOUT_MS,
      windowsHide: true,
    });
  } catch {
    return emit({ continue: true });
  }

  if (result.status !== 0 || !result.stdout) return emit({ continue: true });

  let info;
  try {
    info = JSON.parse(result.stdout.trim().split('\n').pop());
  } catch {
    return emit({ continue: true });
  }

  if (info.block) {
    const why = (info.reasons && info.reasons.length)
      ? info.reasons.join('; ')
      : `${info.cascade_blockers} cascade blocker(s)`;
    // DENY THE TOOL, DO NOT HALT THE AGENT. See defect (1) at the top of this
    // file. The trailing instruction is not decoration: when a PreToolUse gate
    // denies, the Stop chain still runs, but the model has just lost its next
    // action and that is exactly the moment a turn ends with no text.
    return emit({
      hookSpecificOutput: {
        hookEventName: 'PreToolUse',
        permissionDecision: 'deny',
        permissionDecisionReason:
          `HR-CASCADE-002 -- Cascade Prevention denied this command (${why}). `
          + 'Add an explicit backup / verification, narrow the command, or '
          + 'confirm the override, then retry.'
          + (elided
            ? ` [${elided} heredoc/here-string body elided before scanning; `
              + 'if the match is inside a script body you are WRITING rather '
              + 'than running, report that instead of reshaping the command.]'
            : '')
          + ' Do NOT end the turn here: say what was denied and what you are '
          + 'doing instead. A silent turn after a denial is a dead screen.',
      },
    });
  }

  // Correctness traps are advisory. Each one is already written down
  // somewhere in this repo and each one has still been re-issued by an
  // agent that had read it -- documented knowledge that does not reach the
  // moment of use is not institutionalised. A pattern reaches it.
  const notes = [];
  if (Array.isArray(info.traps) && info.traps.length) {
    notes.push('[Woz] [correctness-trap] this command matches a known trap:\n'
      + info.traps.map((t) => `- ${t.trap}\n  -> ${t.fix}`).join('\n'));
  }
  // C3 cascade warnings, e.g. HR-CASCADE-003's commit-without-verification.
  // These warn rather than block by design, so without an emission path they
  // would be computed and thrown away -- which is how the surface came to be
  // implemented and silent in the first place.
  if (Array.isArray(info.warnings) && info.warnings.length) {
    notes.push('[Woz] [cascade] '
      + info.warnings.map((w) => `- ${w}`).join('\n'));
  }
  // Aperture is part of the instrument: a scan that skipped part of the command
  // must say so, or a green means "nothing dangerous in the part I looked at"
  // while reading as "nothing dangerous".
  // Full sentence once per session, then a per-command tag: the fact qualifies THIS scan, the
  // explanation does not need re-billing on every call (wiki hook-injection-diet; it fired 12x in
  // one session). The sink note below is a security warning and is never shortened.
  if (elided) {
    notes.push(firstInSession(req.session_id, 'cascade-aperture')
      ? `[Woz] [cascade-aperture] ${elided} heredoc/here-string body(ies) `
        + 'were elided before the dangerous-command scan (script content being '
        + 'written, not run locally).'
      : `[Woz] [cascade-aperture] ${elided} body(ies) elided (see earlier note).`);
  }
  if (sink) {
    notes.push('[Woz] [cascade-aperture] literal bodies were NOT elided: this '
      + 'command carries a local execution sink (Invoke-Expression / pipe to a '
      + 'local shell), so the body can become a local command.');
  }
  if (notes.length) {
    return emit({
      continue: true,
      hookSpecificOutput: {
        hookEventName: 'PreToolUse',
        additionalContext: notes.join('\n'),
      },
    });
  }

  return emit({ continue: true });
})();
