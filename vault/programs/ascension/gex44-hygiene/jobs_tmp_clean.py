#!/usr/bin/env python3
"""GEX44 hygiene A (Owner "go ahead" 2026-12-04, pane c42b7aea): empty the tmp/ of TERMINAL Claude bg jobs.

A job dir is ~kobii/.claude/jobs/<id>/{state.json,timeline.jsonl,tmp/}. Only tmp/ CONTENTS go; state.json, timeline.jsonl
and the empty tmp/ dir stay (a resumed job finds its dir). Per item, right before the effect: state is terminal
(stopped|done|failed), state.json unchanged since it was read and older than 2 h, and no process has a cwd, root or open
fd inside the job dir (re-measured every 200 items). Usage: jobs_tmp_clean.py [--apply]
"""
import json
import os
import shutil
import sys
import time

J = "/home/kobii/.claude/jobs"
TERMINAL = {"stopped", "done", "failed"}
MIN_AGE_S = 2 * 3600
APPLY = "--apply" in sys.argv


def open_job_ids() -> set:
    ids = set()
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        paths = []
        for link in ("cwd", "root"):
            try:
                paths.append(os.readlink(f"/proc/{p}/{link}"))
            except OSError:
                pass
        try:
            for fd in os.listdir(f"/proc/{p}/fd"):
                try:
                    paths.append(os.readlink(f"/proc/{p}/fd/{fd}"))
                except OSError:
                    pass
        except OSError:
            pass
        for x in paths:
            if x.startswith(J + "/"):
                ids.add(x[len(J) + 1:].split("/", 1)[0])
    return ids


def load(path):
    with open(path) as f:
        return json.load(f)


def main() -> int:
    now = time.time()
    busy = open_job_ids()
    n = {"emptied": 0, "skip_state": 0, "skip_busy": 0, "skip_young": 0, "skip_changed": 0, "skip_unreadable": 0,
         "no_tmp": 0, "already_empty": 0}
    for i, d in enumerate(sorted(os.listdir(J))):
        if i and i % 200 == 0:
            busy = open_job_ids()
        jd, sj, t = os.path.join(J, d), os.path.join(J, d, "state.json"), os.path.join(J, d, "tmp")
        if not os.path.isdir(t) or os.path.islink(t):
            n["no_tmp"] += 1
            continue
        try:
            s = load(sj)
            m0 = os.stat(sj).st_mtime_ns
        except (OSError, ValueError):
            n["skip_unreadable"] += 1
            continue
        if s.get("state") not in TERMINAL:
            n["skip_state"] += 1
            continue
        if now - m0 / 1e9 < MIN_AGE_S:
            n["skip_young"] += 1
            continue
        if d in busy:
            n["skip_busy"] += 1
            continue
        entries = os.listdir(t)
        if not entries:
            n["already_empty"] += 1
            continue
        if not APPLY:
            n["emptied"] += 1
            continue
        # re-authorize this item at the effect: same state file, still terminal, still nobody inside
        try:
            if os.stat(sj).st_mtime_ns != m0 or load(sj).get("state") not in TERMINAL or d in open_job_ids():
                n["skip_changed"] += 1
                continue
        except (OSError, ValueError):
            n["skip_changed"] += 1
            continue
        for e in entries:
            p = os.path.join(t, e)
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p, ignore_errors=True)
            else:
                try:
                    os.unlink(p)
                except OSError:
                    pass
        n["emptied"] += 1
    print(time.strftime("%FT%TZ", time.gmtime()), "APPLY" if APPLY else "DRY", json.dumps(n), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
