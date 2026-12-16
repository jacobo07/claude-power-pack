#!/usr/bin/env node
/**
 * async_wrapper.js -- generic detached spawner for slow SessionStart hooks.
 *
 * Usage in ~/.claude/settings.json:
 *   {
 *     "hooks": [{
 *       "type": "command",
 *       "command": "node \"<PP>/hooks/async_wrapper.js\" -- <real-hook-cmd> <args>"
 *     }]
 *   }
 *
 * The wrapper:
 *   1. Reads stdin (the hook payload) and writes it to a temp file
 *      (os.tmpdir()/pp-hook-payload-*.json, pruned after 1 h); the wrapped
 *      hook reads it from the path in env PP_HOOK_PAYLOAD_FILE ('' when
 *      stdin was closed). It never receives the payload on stdin.
 *   2. Spawns the wrapped command DETACHED with stdio:'ignore'.
 *   3. Calls child.unref() to disconnect from the event loop.
 *   4. Calls process.exit(0) IMMEDIATELY -- typical wall time < 30 ms.
 *
 * Use ONLY for hooks that:
 *   - Do not emit additionalContext on stdout (their stdout is dropped).
 *   - Do side-effecting cleanup / watchdog work that the Owner does not
 *     need to see synchronously at SessionStart.
 *
 * Do NOT wrap hooks that produce additionalContext (the wrapper drops
 * stdout). Examples of NOT-WRAPPABLE hooks: jit_warm only because it
 * already self-detaches; restart_resume.js because its whole purpose
 * is to emit additionalContext.
 *
 * Sealed BL-LAG-001 (2026-05-31).
 */
'use strict';

const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const PAYLOAD_PREFIX = 'pp-hook-payload-';
const PAYLOAD_MAX_AGE_MS = 60 * 60 * 1000;

// Payload files are left for the child to read; anything older than an hour
// is past any hook's useful life and is removed here, so they never pile up.
function prunePayloads() {
  try {
    const dir = os.tmpdir();
    const cutoff = Date.now() - PAYLOAD_MAX_AGE_MS;
    for (const name of fs.readdirSync(dir)) {
      if (!name.startsWith(PAYLOAD_PREFIX)) continue;
      const full = path.join(dir, name);
      try {
        if (fs.statSync(full).mtimeMs < cutoff) fs.unlinkSync(full);
      } catch (pruneErr) {
        note('payload prune skip', pruneErr);
      }
    }
  } catch (dirErr) {
    note('payload prune failed', dirErr);
  }
}

function note(reason, err) {
  try {
    const logDir = path.join(os.tmpdir());
    const logFile = path.join(logDir, 'pp-async-wrapper.log');
    fs.appendFileSync(logFile,
      `${new Date().toISOString()} ${reason}`
      + (err ? ` (${err && err.message ? err.message : err})` : '')
      + '\n');
  } catch (writeErr) {
    void writeErr;
  }
}

try {
  // Parse argv: everything after "--" is the wrapped command + args.
  const argv = process.argv.slice(2);
  const sep = argv.indexOf('--');
  if (sep === -1 || sep === argv.length - 1) {
    note('no -- separator or no wrapped command');
    process.exit(0);
  }
  const wrappedCmd = argv[sep + 1];
  const wrappedArgs = argv.slice(sep + 2);

  // Drain our own stdin so subprocess.run(shell=True, input=...) does not
  // sit waiting for the pipe to close. The child never gets a stdin pipe
  // (stdio:['pipe', ...] held the parent alive 200-3700 ms on Windows,
  // BL-LAG-001 iteration 2), so the payload goes to a file instead and the
  // child receives its path in PP_HOOK_PAYLOAD_FILE (UAEF F3, 2026-12-10:
  // the header promised this while the code threw the bytes away).
  let payloadFile = '';
  try {
    const payload = fs.readFileSync(0);
    payloadFile = path.join(os.tmpdir(),
      `${PAYLOAD_PREFIX}${process.pid}-${Date.now()}.json`);
    fs.writeFileSync(payloadFile, payload);
  } catch (stdinErr) {
    // Stdin already closed by parent -- expected, not an error.
    payloadFile = '';
    note('stdin drain noop', stdinErr);
  }
  prunePayloads();

  // Spawn fully ignored stdio. On Windows this is the only configuration
  // where child.unref() + process.exit(0) reliably returns under 100 ms
  // even when the wrapped script runs for several seconds.
  const child = spawn(wrappedCmd, wrappedArgs, {
    detached: true,
    stdio: 'ignore',
    windowsHide: true,
    env: Object.assign({}, process.env, { PP_HOOK_PAYLOAD_FILE: payloadFile }),
  });

  child.unref();
  note(`SPAWNED detached pid=${child.pid || '?'} cmd=${wrappedCmd}`);
  process.exit(0);
} catch (err) {
  note('wrapper threw', err);
  process.exit(0);
}
