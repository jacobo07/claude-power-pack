#!/usr/bin/env node
// UWSRE OWNER-2 -- family baselines for DELEGATED agents (SubagentStart).
//
// A subagent never sees a UserPromptSubmit of its own, so before this hook it inherited the security
// baseline only when its parent happened to paste it into the task prompt. SubagentStart carries the
// subagent's cwd; `modules/gsd_x/cli.py --subagent` runs the same repo-evidence route of family_block
// that UserPromptSubmit uses and answers with hookSpecificOutput.additionalContext.
//
// Level-2 advisory, fail-open absolute: any failure prints nothing and exits 0, so a delegated agent
// is never lost to this hook. Kill switch: CLAUDE_GSDX=off (same switch as gsd_x_tier.js).

'use strict';

const { spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');

const CHILD_TIMEOUT_MS = 6000;   // same measured cap as gsd_x_tier.js

function pythonExe() {
  const explicit = process.env.CLAUDE_PY_EXE;
  if (explicit && fs.existsSync(explicit)) return explicit;
  const known = path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Python', 'Python312', 'python.exe');
  if (fs.existsSync(known)) return known;
  return process.platform === 'win32' ? 'py' : 'python3';
}

function main() {
  if (String(process.env.CLAUDE_GSDX || '').toLowerCase() === 'off') return;
  let raw = '';
  try { raw = fs.readFileSync(0, 'utf8'); } catch (_) { return; }
  if (!raw || !raw.trim()) return;
  const cli = path.resolve(__dirname, '..', 'modules', 'gsd_x', 'cli.py');
  if (!fs.existsSync(cli)) return;
  const res = spawnSync(pythonExe(), [cli, '--subagent'], {
    input: raw,
    encoding: 'utf8',
    timeout: CHILD_TIMEOUT_MS,
    killSignal: 'SIGKILL',
    shell: false,
    cwd: path.resolve(__dirname, '..'),
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    windowsHide: true,
  });
  if (!res || res.status !== 0 || !res.stdout) return;
  const out = String(res.stdout).trim();
  try {
    const parsed = JSON.parse(out);
    if (parsed && parsed.hookSpecificOutput && parsed.hookSpecificOutput.additionalContext) {
      process.stdout.write(out);
    }
  } catch (_) { /* not JSON: say nothing */ }
}

try { main(); } catch (_) { /* fail-open */ }
process.exit(0);
