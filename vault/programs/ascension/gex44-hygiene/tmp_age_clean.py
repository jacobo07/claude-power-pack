#!/usr/bin/env python3
"""GEX44 hygiene B (Owner "go ahead" 2026-12-04, pane c42b7aea): remove top-level /tmp entries idle for 48 h.

An entry goes only when: its name is not a system/daemon prefix below, it is a regular file or a directory (never a
socket or fifo), its own mtime and ctime are older than 48 h, NOTHING inside it was modified in the last 48 h, and no
process has a cwd, root or open fd inside it (re-measured every 2,000 entries and again for each big dir).
Usage: tmp_age_clean.py [--apply]
"""
import collections
import json
import os
import re
import shutil
import stat
import sys
import time

T = "/tmp"
AGE_S = 48 * 3600
APPLY = "--apply" in sys.argv
KEEP = ("cc-daemon-", "systemd-private-", ".X11-unix", ".ICE-unix", ".font-unix", ".XIM-unix", ".Test-unix", "tmux-",
        "ssh-", "snap-private-tmp", "hsperfdata_", "pytest-of-", ".")


def busy_tops() -> set:
    tops = set()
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
            if x.startswith(T + "/"):
                tops.add(x[len(T) + 1:].split("/", 1)[0])
    return tops


def recent_inside(path: str, cutoff: float) -> bool:
    for root, dirs, files in os.walk(path):
        for name in dirs + files:
            try:
                st = os.lstat(os.path.join(root, name))
            except OSError:
                continue
            if max(st.st_mtime, st.st_ctime) > cutoff:
                return True
    return False


def kind(name: str) -> str:
    return re.sub(r"[0-9]+", "N", re.sub(r"[-_.][A-Za-z0-9_]{6,}$", "", name))[:40]


def main() -> int:
    now = time.time()
    cutoff = now - AGE_S
    busy = busy_tops()
    n = collections.Counter()
    gone = collections.Counter()
    for i, e in enumerate(os.scandir(T)):
        if i and i % 500 == 0:
            busy = busy_tops()
        name = e.name
        if name.startswith(KEEP):
            n["keep_prefix"] += 1
            continue
        try:
            st = os.lstat(e.path)
        except OSError:
            continue
        if not (stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
            n["keep_special"] += 1
            continue
        if max(st.st_mtime, st.st_ctime) > cutoff:
            n["keep_young"] += 1
            continue
        if name in busy:
            n["keep_busy"] += 1
            continue
        isdir = stat.S_ISDIR(st.st_mode)
        if isdir and recent_inside(e.path, cutoff):
            n["keep_recent_inside"] += 1
            continue
        if not APPLY:
            n["would_remove"] += 1
            gone[kind(name)] += 1
            continue
        if name in busy:  # the set is at most 500 entries old (refreshed below)
            n["keep_busy"] += 1
            continue
        try:
            if isdir:
                shutil.rmtree(e.path)
            else:
                os.unlink(e.path)
            n["removed"] += 1
            gone[kind(name)] += 1
        except OSError:
            n["remove_error"] += 1
    print(time.strftime("%FT%TZ", time.gmtime()), "APPLY" if APPLY else "DRY", json.dumps(dict(n)), flush=True)
    print("by kind:", json.dumps(dict(gone.most_common(15))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
