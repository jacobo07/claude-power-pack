"""Fixture state layers for tools/uaef_state_detector.py (UAEF W8, phase 9).

One source for two users: the V-W8 detector gates (tools/test_uaef_w8.py) and the persistent_state B2 promotion
(tools/uaef_tower_promote.py), so the test and the promotion judge the same text. Importing this module runs nothing.
"""
from __future__ import annotations


def fixture_src(*, fence: bool, fsync: bool, identity: bool, heartbeat: bool) -> str:
    """A tiny state layer. All four flags True is the good fixture, all False the deficient one; flipping one flag off
    from the good fixture is that criterion's single-defect fixture."""
    cols = "id TEXT PRIMARY KEY, state TEXT" + (", fence INTEGER" if fence else "") \
        + (", heartbeat_at REAL" if heartbeat else "")
    guard = " AND fence=?" if fence else ""
    fa = ", fence" if fence else ""
    lines = ["import os, sqlite3, time", "import psutil", "", "", "class Store:",
             "    def __init__(self, path):", "        self.con = sqlite3.connect(path)",
             f"        self.con.execute({'CREATE TABLE job (' + cols + ')'!r})", "",
             f"    def finish(self, job_id{fa}, state):",
             f"        self.con.execute({'UPDATE job SET state=? WHERE id=?' + guard!r}, (state, job_id{fa}))"]
    if heartbeat:
        lines += ["", f"    def beat(self, job_id{fa}):",
                  f"        self.con.execute({'UPDATE job SET heartbeat_at=? WHERE id=?' + guard!r}, "
                  f"(time.time(), job_id{fa}))"]
    lines += ["", "", "def publish(path, data):", "    tmp = path + '.tmp'", "    with open(tmp, 'wb') as fh:",
              "        fh.write(data)"]
    if fsync:
        lines += ["        fh.flush()", "        os.fsync(fh.fileno())"]
    lines += ["    os.replace(tmp, path)", "", ""]
    if identity:
        lines += ["def alive(pid, created):", "    return psutil.pid_exists(pid) and psutil.Process(pid).create_time() == created"]
    else:
        lines += ["def alive(pid):", "    return psutil.pid_exists(pid)"]
    if not heartbeat:
        lines += ["", "", "def is_stale(path, max_age):", "    return time.time() - os.path.getmtime(path) > max_age"]
    return "\n".join(lines) + "\n"


GOOD = dict(fence=True, fsync=True, identity=True, heartbeat=True)
DEFICIENT = dict(fence=False, fsync=False, identity=False, heartbeat=False)
# criterion name (as the detector prints it) -> the flag whose removal from GOOD is that criterion's single defect
SINGLE_DEFECTS = (("fencing", "fence"), ("fsync", "fsync"), ("identity", "identity"), ("liveness", "heartbeat"))
