#!/usr/bin/env node
/**
 * durable_job_route_advisory.js -- PreToolUse(Bash) advisory for the UAEF W4 async router.
 *
 * On a Bash call whose command matches a long command class (test suite, build, audit, install), ask the
 * router which modality fits (SYNC / BACKGROUND / DURABLE) and inject that advice as additionalContext.
 * The router records every advised call (class, cmd sha256, modality, rule, already_background), because
 * this hook cannot force anything: whether the advice was taken is data, not something to enforce here.
 *
 * Cost on ordinary work: the class patterns are tested here in node, so a command that matches no class
 * exits without starting Python. Python (`modules.durable_job.router --advise`) starts only on a match.
 *
 * Never denies, never asks, always exits 0. Fail-open on every path: no python, spawn error, timeout,
 * unreadable config, bad stdin, any throw -> `{}`. CPP_DURABLE_JOB=off silences it.
 * The command text is never echoed into the context (HR-SECRET-002/006): the router speaks in classes.
 */

'use strict';

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const PP_ROOT = path.resolve(__dirname, '..');
const ROUTER_MODULE = 'modules.durable_job.router';
const SPAWN_TIMEOUT_MS = 4000;   // under the 10 s hook timeout registered in settings.json
const STDIN_BUDGET_MS = 2000;

function switchedOff() {
  const v = String(process.env.CPP_DURABLE_JOB || '').trim().toLowerCase();
  return v === 'off' || v === '0' || v === 'false';
}

function classPatterns() {
  const cfgPath = process.env.CPP_DURABLE_JOB_ROUTER_CONFIG ||
    path.join(PP_ROOT, 'vault', 'config', 'durable-job-router.json');
  let raw = fs.readFileSync(cfgPath, 'utf8');
  if (raw.charCodeAt(0) === 0xFEFF) raw = raw.slice(1);
  const cfg = JSON.parse(raw);
  const out = [];
  for (const c of (cfg && Array.isArray(cfg.classes)) ? cfg.classes : []) {
    if (!c || typeof c.pattern !== 'string') continue;
    try { out.push(new RegExp(c.pattern, 'i')); } catch (err) { void err; /* the router reports a bad pattern */ }
  }
  return out;
}

function pythonExe() {
  if (process.env.PP_PYTHON) return process.env.PP_PYTHON;   // explicit override is used as given
  return process.platform === 'win32' ? 'python' : 'python3';
}

function run(data) {
  if (!data || data.tool_name !== 'Bash' || switchedOff()) return {};
  const input = data.tool_input || {};
  const command = typeof input.command === 'string' ? input.command : '';
  if (!command) return {};
  if (!classPatterns().some(rx => rx.test(command))) return {};   // no match: no Python started
  const res = spawnSync(pythonExe(), ['-m', ROUTER_MODULE, '--advise', '--json'], {
    cwd: PP_ROOT,
    input: JSON.stringify({ command, run_in_background: Boolean(input.run_in_background) }),
    encoding: 'utf8',
    timeout: SPAWN_TIMEOUT_MS,
    windowsHide: true,
    env: Object.assign({}, process.env, { PYTHONIOENCODING: 'utf-8' }),
  });
  if (!res || res.error || res.status !== 0 || !res.stdout) return {};
  const reply = JSON.parse(res.stdout.trim().split(/\r?\n/).pop());
  if (!reply || typeof reply.text !== 'string' || !reply.text) return {};
  return { hookSpecificOutput: { hookEventName: 'PreToolUse', additionalContext: reply.text } };
}

if (require.main === module) {
  let raw = '';
  let settled = false;
  const releaseStdin = () => {
    try {
      process.stdin.removeAllListeners();
      process.stdin.pause();
    } catch (err) {
      void err;   // stdin already gone, which is the state we want
    }
  };
  const finish = () => {
    if (settled) return;
    settled = true;
    clearTimeout(timer);
    releaseStdin();
    let out = {};
    try {
      if (raw && raw.charCodeAt(0) === 0xFEFF) raw = raw.slice(1);
      out = run(JSON.parse(raw || '{}')) || {};
    } catch (err) {
      void err;   // fail-open: an advisory that cannot read its input says nothing
      out = {};
    }
    try { process.stdout.write(JSON.stringify(out)); } catch (err) { void err; }
    process.exit(0);
  };
  const timer = setTimeout(finish, STDIN_BUDGET_MS);
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', c => { raw += c; });
  process.stdin.on('end', finish);
  process.stdin.on('error', finish);
}

module.exports = { run };
