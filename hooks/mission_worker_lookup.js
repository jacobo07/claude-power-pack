// mission_worker_lookup.js -- "is this session a mission worker?", answered the same way for both walls.
//
// A worker is named by its v2 marker (gsd-autorun-<sid>.json) or by the worker index
// (mission-worker-<sid>.json). Both are written by the worker's SessionStart ack (tools/gsd_mission.py
// session_start) or later by the sweep's adoption. Measured 2026-12-14 (m-6a9e6a55c932, worker 98917735):
// on a starved host the hub's ack spawn hit ETIMEDOUT, neither file existed, and rollover_wall.js
// judged the worker as an interactive pane: at 53 % of its window (startup floor ~107k) it was told to
// /kclear and end its turn, 75 s after launch and before any phase work.
//
// Third source, written by the LAUNCHER the moment the host prints the id (no hook deadline involved):
// mission-launch-<bg_id>.json. The host id is the session id's first 8 characters, so one stat answers.
// It is promoted here to the ordinary worker index, after checking the mission still waits on, or is
// owned by, THIS launch. Cost for a non-mission session: three stats on paths that do not exist.
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

const LIVE = new Set(['LAUNCHING', 'RUNNING']);

function markerDir() {
  return process.env.GSD_AUTORUN_MARKER_DIR || path.join(os.homedir(), '.claude', 'state');
}

function missionDir() {
  return process.env.GSD_LONG_RUN_STATE_DIR || path.join(os.homedir(), '.claude', 'state');
}

function readJson(p) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8').replace(/^﻿/, '')); } catch (e) { return null; }
}

// The launch index is trusted only while the mission record agrees it describes this session.
function launchIndexFor(sid) {
  const bg = String(sid).slice(0, 8);
  if (bg.length < 8) return null;
  const p = path.join(markerDir(), `mission-launch-${bg}.json`);
  if (!fs.existsSync(p)) return null;
  const idx = readJson(p);
  if (!idx || !idx.mission_id || !idx.bg_id || !String(sid).startsWith(String(idx.bg_id))) return null;
  const rec = readJson(path.join(missionDir(), `gsd-mission-${idx.mission_id}.json`));
  if (!rec || !LIVE.has(rec.state) || Number(rec.epoch) !== Number(idx.epoch)) return null;
  const pend = rec.pending || {};
  const owner = rec.owner || {};
  const ours = (pend.bg_id && String(sid).startsWith(String(pend.bg_id))) || owner.session_id === sid;
  if (!ours) return null;
  return { session_id: sid, mission_id: idx.mission_id, epoch: idx.epoch, wall: idx.wall || rec.wall || {} };
}

// Returns the marker-or-index object ({mission_id, epoch, wall, ...}) or null.
function lookup(sid) {
  const dir = markerDir();
  const marker = readJson(path.join(dir, `gsd-autorun-${sid}.json`));
  if (marker && marker.mission_id) return marker;
  const indexPath = path.join(dir, `mission-worker-${sid}.json`);
  const index = fs.existsSync(indexPath) ? readJson(indexPath) : null;
  if (index && index.mission_id) return index;
  const found = launchIndexFor(sid);
  if (!found) return null;
  try {
    // Promote: the next tool call takes the ordinary two-stat path. A failed write still answers.
    const tmp = `${indexPath}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(found));
    fs.renameSync(tmp, indexPath);
  } catch (e) { /* answered anyway; promotion is an optimisation */ }
  return found;
}

module.exports = { lookup, launchIndexFor };
