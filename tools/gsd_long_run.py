#!/usr/bin/env python
"""gsd_long_run -- the self-checking half of /cpp-gsd-long (spec vault/specs/gsd-long-run-v2.md).

The marker (tools/gsd_autorun_marker.py) says a run is in flight; the watchdog
(modules/zero-crash/hooks/context-watchdog.py) compacts and asks for the resume
line; the daemon (~/.claude/hooks/auto-compact-sendkeys-daemon.ps1) presses
Enter. This module is what lets that chain be judged instead of trusted:

  * a per-run LEDGER of what actually happened,
  * ARM-TIME preflight (right project, GSD can see phases),
  * a RESUME GATE (budget, mission still current),
  * a RAM floor before resuming,
  * a SWEEP that recovers stalled runs and cleans up finished/dead ones,
  * a REPORT whose verdict is derived from the ledger, never asserted.

CLI:
    python tools/gsd_long_run.py report  --session <sid>
    python tools/gsd_long_run.py status
    python tools/gsd_long_run.py sweep   [--dry-run] [--explain]
    python tools/gsd_long_run.py wait-ram [--floor 1500] [--timeout 600] [--session <sid>]
    python tools/gsd_long_run.py preflight --session <sid> --cwd <path> --command <cmd>
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

CLAUDE_HOME = Path.home() / ".claude"
PROJECTS_DIR = CLAUDE_HOME / "projects"
HOOKS_DIR = CLAUDE_HOME / "hooks"
GSD_TOOLS = CLAUDE_HOME / "gsd-core" / "bin" / "gsd-tools.cjs"
DAEMON = HOOKS_DIR / "auto-compact-sendkeys-daemon.ps1"
LEDGER_NAME = "gsd-autorun-ledger.jsonl"

RAM_FLOOR_MB = 1500
DEFAULT_MAX_CYCLES = 12
DEFAULT_MAX_HOURS = 24.0
STALL_MINUTES = 20
PHASE_STALL_MINUTES = 40
DEAD_HOURS = 48
TAIL_BYTES = 262144


# --------------------------------------------------------------------------- paths
def state_dir() -> Path:
    """Resolved at call time so a test can redirect it without patching a copy."""
    override = os.environ.get("GSD_LONG_RUN_STATE_DIR")
    return Path(override) if override else CLAUDE_HOME / "state"


THRESHOLDS_TEMPLATE = "ctxwd-thresholds-{session_id}.json"
WATCHDOG = CLAUDE_HOME / "skills" / "claude-power-pack" / "modules" / "zero-crash" / "hooks" / "context-watchdog.py"


def thresholds_path(session_id: str) -> Path:
    if not re.match(r"^[A-Za-z0-9._-]{1,128}$", session_id or ""):
        raise ValueError(f"invalid session id: {session_id!r}")
    return state_dir() / THRESHOLDS_TEMPLATE.format(session_id=session_id)


def _watchdog_module():
    """The watchdog itself, loaded lazily. Raises when it cannot be had.

    Imported rather than restated: two copies of "rearm < snapshot <= advisory"
    drift, and the copy that drifts is the one nobody drives. Lazy because the
    watchdog imports THIS module at runtime, and a module-level import back
    would close the cycle.

    Returned as the MODULE, not just the rule, so a refusal can quote the
    watchdog's own REARM_FLOOR_PCT instead of restating the number here -- a
    second copy of the floor would be the same drift the validator avoids.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("_ctxwd_for_validation", WATCHDOG)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load the watchdog at {WATCHDOG}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _watchdog_validator():
    """The watchdog's OWN rule. See `_watchdog_module`."""
    return _watchdog_module().valid_thresholds


def write_thresholds(session_id: str, spec: str, reason: str = "") -> dict:
    """Ask the watchdog to use `snapshot,advisory,rearm` for THIS session.

    Fails CLOSED at the boundary: if the watchdog's validator cannot be loaded
    the file is not written at all, because an unvalidated file is exactly the
    thing the validator exists to refuse.
    """
    checked = _watchdog_validator()(*[x.strip() for x in str(spec).split(",")]) \
        if str(spec).count(",") == 2 else None
    if checked is None:
        floor = getattr(_watchdog_module(), "REARM_FLOOR_PCT", None)
        raise ValueError(
            f"refused {spec!r}: need snapshot,advisory,rearm with "
            f"rearm < snapshot <= advisory, all within {floor}..95. "
            f"The lower bound is a REACHABILITY floor, not a typo guard: the resume only "
            f"runs while used_pct < rearm, and a rearm under {floor} is never reached after "
            f"a compaction (measured p10 = 22.0 over 180 real readings), so the run would "
            f"cross once and then never compact or resume again -- exactly how session "
            f"de7f3c91 was bricked on rearm 15 on 2026-09-19.")
    snap, adv, rearm = checked
    payload = {"session_id": session_id, "snapshot": snap, "advisory": adv, "rearm": rearm,
               "reason": reason, "written_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
    path = thresholds_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)
    stamped = _stamp_wall_on_marker(session_id, snap, adv, rearm)
    ledger_append(session_id, "thresholds_set", snapshot=snap, advisory=adv, rearm=rearm,
                  reason=reason, marker=stamped)
    return payload


def _marker_file(session_id: str) -> Path:
    """Where the marker actually is -- asked of the module that owns it.

    `state_dir()` honours GSD_LONG_RUN_STATE_DIR; `gsd_autorun_marker` keeps its
    own STATE_DIR constant. Those are the same directory in production and
    different ones under the suite, so a reimplementation here writes the wall
    into a file the marker module has never heard of -- which is exactly what
    the first version of this did, and the gate caught it.
    """
    mk = _marker_module()
    if mk is not None:
        try:
            return mk.marker_path(session_id)
        except Exception:
            pass
    return state_dir() / f"gsd-autorun-{session_id}.json"


def _stamp_wall_on_marker(session_id: str, snap, adv, rearm) -> bool:
    """Record the wall in the RUN'S OWN record, beside the budget and the mission.

    Measured 2026-09-19: this run's thresholds sidecar was cleared at 12:49:37 by
    something iterating the armed markers, `_thresholds()` fell back to the
    production constants, and at 13:13 the watchdog read 45 % against a 40 % wall
    and passed -- correctly, under constants it should never have been using. For
    eleven hours `status` said armed, `report` said PARTIAL and every gate was
    green while the wall the run exists to prove was not in force.

    A sidecar with no owner is the wrong home for a run's most important
    parameter. The marker already carries the budget and the mission and is
    deleted only when the run ends, so it is the one file whose lifetime IS the
    run's. This is not redundancy for its own sake: the watchdog prefers the
    sidecar (a running session can rewrite it), falls back to here, and says so
    in the ledger -- so an accidental loss self-heals visibly, while a deliberate
    `--clear` removes both and still means what it says.
    """
    path = _marker_file(session_id)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return False
        data["wall"] = {"snapshot": snap, "advisory": adv, "rearm": rearm,
                        "stamped_at": _now_iso()}
        tmp = path.with_suffix(".json.wall.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)
        return True
    except (OSError, ValueError):
        return False        # no marker, or unreadable: the sidecar still stands


def read_thresholds(session_id: str) -> dict | None:
    try:
        return json.loads(thresholds_path(session_id).read_text(encoding="utf-8"))
    except Exception:
        return None


def clear_thresholds(session_id: str) -> bool:
    """Remove the wall from BOTH homes, so a clear means what it says.

    Clearing only the sidecar would leave the marker's copy in force and turn an
    explicit instruction into a no-op -- the mirror image of the defect this
    pair exists to fix.
    """
    # Three outcomes, never two: the marker had no wall, the wall was removed,
    # or a wall IS there and could not be removed. The first version collapsed
    # the third into the first with a bare `pass`, so a clear that half-applied
    # still returned True -- and it was not hypothetical: under memory pressure
    # this gate went red once and green on the next run, which is exactly what a
    # swallowed write failure looks like from outside.
    dropped_marker = False
    marker_blocked = None
    path = _marker_file(session_id)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.pop("wall", None) is not None:
            tmp = path.with_suffix(".json.wall.tmp")
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            tmp.replace(path)
            dropped_marker = True
    except FileNotFoundError:
        pass                      # no marker: nothing of ours lives there
    except (OSError, ValueError) as exc:
        marker_blocked = exc.__class__.__name__

    if marker_blocked is not None:
        # Do not unlink the sidecar: leaving the run with a wall in one home and
        # a "cleared" verdict is worse than leaving it consistently walled.
        ledger_append(session_id, "thresholds_clear_failed", marker_error=marker_blocked)
        return False
    try:
        thresholds_path(session_id).unlink()
    except (FileNotFoundError, ValueError, OSError):
        if dropped_marker:
            ledger_append(session_id, "thresholds_cleared", sidecar=False, marker=True)
            return True
        return False
    ledger_append(session_id, "thresholds_cleared", sidecar=True, marker=dropped_marker)
    return True


def ledger_path() -> Path:
    return state_dir() / LEDGER_NAME


def hooks_dir() -> Path:
    override = os.environ.get("GSD_LONG_RUN_HOOKS_DIR")
    return Path(override) if override else HOOKS_DIR


def projects_dir() -> Path:
    override = os.environ.get("GSD_LONG_RUN_PROJECTS_DIR")
    return Path(override) if override else PROJECTS_DIR


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _parse_iso(value) -> float | None:
    try:
        return _dt.datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def norm_dir(path) -> str:
    return os.path.normcase(os.path.abspath(str(path))).rstrip("\\/")


# --------------------------------------------------------------------------- ledger
def ledger_append(session_id: str, event: str, **fields) -> bool:
    """Append one event; True when written. Never raises: a ledger write must not break the
    loop it records. It is not SILENT either (2026-09-27, T4): a failure says so on stderr --
    the sweep captures its stderr into its log -- and mission transitions carry a `seq`, so a
    row that never arrived is a detectable gap (gsd_mission.history_gaps), not an absence."""
    try:
        path = ledger_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {"ts": _now_iso(), "session_id": session_id, "event": event}
        row.update(fields)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except Exception as exc:  # noqa: BLE001 -- reported, never raised
        try:
            print(f"LEDGER_WRITE_FAILED event={event} session={session_id} "
                  f"{type(exc).__name__}: {exc}", file=sys.stderr)
        except Exception:  # noqa: BLE001 -- stderr itself gone: nothing left to tell
            pass
        return False


def _parse_ledger_text(text: str) -> list[dict]:
    out = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except Exception:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


# Append-aware ledger index (AMH R1, 2026-11-28). Measured: the ledger reached 16.3 MB, one full
# re-parse cost 1.51 s, and autoresume_pass alone made one per HALTED mission (335 x 1.51 s = 507 s),
# so the 600 s sweep stage was killed 5-19 times a day. The index parses only bytes appended since the
# last call. Only complete lines (ending in b"\n") are cached; a trailing fragment is re-read on every
# call, exactly as the full read treated it. The cache is used only while the file's first and last
# consumed bytes are unchanged; a shrink, a rewrite or a replacement re-parses from byte 0.
# Kill switch: CPP_LEDGER_INDEX=off (read per call).
_LEDGER_SIG = 4096
_ledger_cache: dict[str, dict] = {}


def _ledger_index_on() -> bool:
    return os.environ.get("CPP_LEDGER_INDEX", "").strip().lower() not in ("off", "0", "false", "no")


def _ledger_rows_indexed(path: Path) -> tuple[list[dict], dict[str, list[dict]], list[dict]]:
    """(cached complete rows, the same rows by session_id, rows of the uncached trailing fragment)."""
    key = str(path)
    with open(path, "rb") as fh:
        size = os.fstat(fh.fileno()).st_size
        c = _ledger_cache.get(key)
        if c is not None:
            off = c["offset"]
            ok = size >= off
            if ok and off:
                fh.seek(0)
                ok = fh.read(min(_LEDGER_SIG, off)) == c["head"]
                if ok:
                    t = min(_LEDGER_SIG, off)
                    fh.seek(off - t)
                    ok = fh.read(t) == c["tail"]
            if not ok:
                c = None
        if c is None:
            c = {"offset": 0, "rows": [], "by_sid": {}, "head": b"", "tail": b""}
        fh.seek(c["offset"])
        new = fh.read(size - c["offset"])
    cut = new.rfind(b"\n") + 1          # bytes [0, cut) are complete lines; the rest is a fragment
    if cut:
        enc = "utf-8-sig" if c["offset"] == 0 else "utf-8"
        rows = _parse_ledger_text(new[:cut].decode(enc, errors="replace"))
        for row in rows:
            c["rows"].append(row)
            c["by_sid"].setdefault(row.get("session_id"), []).append(row)
        consumed = c["offset"] + cut
        if c["offset"] < _LEDGER_SIG:
            c["head"] = (c["head"] + new[:cut])[:_LEDGER_SIG]
        c["tail"] = (c["tail"] + new[:cut])[-min(_LEDGER_SIG, consumed):]
        c["offset"] = consumed
        _ledger_cache[key] = c
    frag = new[cut:]
    frag_rows = _parse_ledger_text(frag.decode("utf-8-sig" if c["offset"] == 0 else "utf-8", errors="replace")) \
        if frag else []
    return c["rows"], c["by_sid"], frag_rows


def ledger_events(session_id: str | None = None) -> list[dict]:
    path = ledger_path()
    if not path.is_file():
        return []
    if not _ledger_index_on():
        rows = _parse_ledger_text(path.read_text(encoding="utf-8-sig", errors="replace"))
        return rows if session_id is None else [r for r in rows if r.get("session_id") == session_id]
    rows, by_sid, frag = _ledger_rows_indexed(path)
    # Fresh dicts: a caller that edits a row must never edit the index.
    if session_id is None:
        return [dict(r) for r in rows] + frag
    return [dict(r) for r in by_sid.get(session_id, ())] + [r for r in frag if r.get("session_id") == session_id]


# --------------------------------------------------------------------------- host
def free_ram_mb() -> float | None:
    """Free physical memory in MB, or None when it cannot be measured."""
    forced = os.environ.get("_TEST_FREE_MB")
    if forced:
        try:
            return float(forced)
        except ValueError:
            return None
    if os.name != "nt":
        return None
    try:
        import ctypes

        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        ms = _MS()
        ms.dwLength = ctypes.sizeof(_MS)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return None
        return ms.ullAvailPhys / (1024 * 1024)
    except Exception:
        return None


# --------------------------------------------------------------------------- transcripts
def find_transcript(session_id: str) -> Path | None:
    root = projects_dir()
    if not root.is_dir() or not session_id:
        return None
    for path in root.glob(f"*/{session_id}.jsonl"):
        if path.is_file():
            return path
    return None


def session_cwd(transcript: Path) -> str | None:
    """The session's own working directory: the first `cwd` its transcript records."""
    try:
        with open(transcript, encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                if i > 400:
                    break
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                cwd = row.get("cwd") if isinstance(row, dict) else None
                if cwd:
                    return str(cwd)
    except OSError:
        return None
    return None


def _tail_rows(transcript: Path, tail_bytes: int = TAIL_BYTES) -> list[dict]:
    try:
        size = transcript.stat().st_size
        with open(transcript, "rb") as fh:
            fh.seek(max(0, size - tail_bytes))
            raw = fh.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    rows = []
    lines = raw.splitlines()
    if size > tail_bytes and lines:
        lines = lines[1:]  # first line is a fragment
    for line in lines:
        try:
            row = json.loads(line)
        except Exception:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _text_of(message) -> str:
    content = (message or {}).get("content")
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text") or "")
    return "\n".join(parts)


def last_assistant_text(transcript: Path) -> str | None:
    """Text of the LAST assistant entry, or None. An entry with no text (a tool call) is ''."""
    for row in reversed(_tail_rows(transcript)):
        if row.get("type") == "assistant":
            return _text_of(row.get("message"))
    return None


def last_line(text: str | None) -> str:
    for line in reversed((text or "").splitlines()):
        if line.strip():
            return line.strip().strip("`").strip()
    return ""


CONFIRM_TAIL_BYTES = 8 * 1024 * 1024


def user_issued_command_since(transcript: Path, command: str, since_epoch: float,
                              tail_bytes: int = CONFIRM_TAIL_BYTES) -> bool:
    """True when a user entry after `since_epoch` carries the command.

    Claude Code records a slash command as `<command-name>/name</command-name>`;
    typed text is recorded verbatim. Either counts.

    The window is 8 MB rather than the 256 KB `_tail_rows` default, and that is a
    measured defect rather than caution. A resume is confirmed by a Stop hook
    running at the END of the turn the resume began -- and that turn has already
    written its whole tool output into the transcript by then. Measured
    2026-09-19 on session 37cfb187: the `/gsd-autonomous` row sat 598 KB from the
    end of a 5.8 MB transcript, so a 256 KB window could not see it, every Stop
    chain read False, and the run could never confirm its own resume. The
    coupling is perverse -- the more work the turn did, the further back the row
    is pushed -- so the confirmation failed exactly when the run was working
    hardest, which is the case the whole mechanism exists for.

    Widening is affordable because only lines that CONTAIN the command name are
    parsed: the cost is a substring scan, not 8 MB of JSON inside a hook budget.
    """
    name = (command or "").split()[0] if command else ""
    if not name:
        return False
    needle = name.encode("utf-8", errors="replace")
    try:
        size = transcript.stat().st_size
        with open(transcript, "rb") as fh:
            fh.seek(max(0, size - tail_bytes))
            raw = fh.read()
    except OSError:
        return False
    lines = raw.split(b"\n")
    if size > tail_bytes and lines:
        lines = lines[1:]  # first line is a fragment
    for line in lines:
        if needle not in line:
            continue
        try:
            row = json.loads(line.decode("utf-8", errors="replace"))
        except Exception:
            continue
        if not isinstance(row, dict) or row.get("type") != "user":
            continue
        ts = _parse_iso(row.get("timestamp"))
        if ts is None or ts < since_epoch:
            continue
        text = _text_of(row.get("message"))
        if f"<command-name>{name}</command-name>" in text or text.strip().startswith(name):
            return True
    return False


# --------------------------------------------------------------------------- compaction truth
# Spec vault/specs/exact-target-continuation.md (C1). A low context reading is
# not a compaction: a RESUMED session reads ~15-23% too, and on 2026-09-18 that
# is exactly what told session 8178f7d0 "COMPACTION LANDED" 25 hours after its
# last compaction. The host writes a `compact_boundary` system row when it
# compacts; that row is the post-condition, and nothing else is.
BOUNDARY_TAIL_BYTES = 8 * 1024 * 1024


def compaction_observed(transcript, since_epoch: float | None) -> dict:
    """Is there a compaction boundary in `transcript` newer than `since_epoch`?

    Returns {"state": "observed"|"unobserved"|"unreadable", "boundary_ts",
    "boundary_uuid", "trigger", "reason"}. Rows are parsed, never substring-
    matched: this estate's own transcripts quote the boundary row in prose.
    A boundary older than the tail window reads as unobserved, which refuses a
    resume -- the safe direction for a claim that licenses an effect.
    """
    path = Path(transcript) if transcript else None
    if path is None or not path.is_file():
        return {"state": "unreadable", "reason": f"no transcript at {transcript!r}"}
    if since_epoch is None:
        return {"state": "unobserved", "reason": "no cycle reference to compare against"}
    try:
        size = path.stat().st_size
        with open(path, "rb") as fh:
            fh.seek(max(0, size - BOUNDARY_TAIL_BYTES))
            raw = fh.read()
    except Exception as exc:
        return {"state": "unreadable", "reason": f"{exc.__class__.__name__} reading transcript"}
    latest = None
    # Only lines carrying the token are parsed (this runs inside a Stop hook with
    # a 6 s budget); the parsed type/subtype is what decides, not the token.
    for line in raw.split(b"\n"):
        if b"compact_boundary" not in line:
            continue
        try:
            row = json.loads(line.decode("utf-8", errors="replace"))
        except Exception:
            continue
        if not isinstance(row, dict):
            continue
        if row.get("type") != "system" or row.get("subtype") != "compact_boundary":
            continue
        ts = _parse_iso(row.get("timestamp"))
        if ts is not None and (latest is None or ts > latest[0]):
            latest = (ts, row)
    if latest is None:
        return {"state": "unobserved", "reason": "no compact_boundary row in the transcript tail"}
    ts, row = latest
    found = {"boundary_ts": row.get("timestamp"), "boundary_uuid": row.get("uuid"),
             "trigger": (row.get("compactMetadata") or {}).get("trigger")}
    if ts <= since_epoch:
        return {"state": "unobserved", **found,
                "reason": "latest boundary is not newer than the cycle reference"}
    return {"state": "observed", **found, "reason": "boundary newer than the cycle reference"}


def resume_reference(session_id: str, marker: dict) -> float | None:
    """The instant a boundary must postdate to license a resume.

    max(marker armed_at -- or `ts` on a schema-1 marker --, the boundary_ts of
    the last resume this session already requested). Each boundary therefore
    licenses at most one resume.
    """
    marker = marker or {}
    points = [_parse_iso(marker.get("armed_at") or marker.get("ts"))]
    for row in ledger_events(session_id):
        if row.get("event") == "resume_requested" and row.get("boundary_ts"):
            points.append(_parse_iso(row.get("boundary_ts")))
    points = [p for p in points if p is not None]
    return max(points) if points else None


# --------------------------------------------------------------------------- GSD
def archived_milestone_complete(project, milestone: str | None,
                                workstream: str | None = None) -> str | None:
    """A reason string when GSD's own state says THIS milestone finished and was archived.

    Measured 2026-09-28 (canary m-916e905e23d4, found by peer pane c2): after /gsd-autonomous
    completes and archives a milestone, ROADMAP.md collapses the phases into a <details> block,
    init.manager parses 0 phases, and gsd_status answered NO_PHASES -- so a FINISHED mission sat
    relay_held every pass and could only end on budget. Positive evidence required, all of it:
    .planning/state.json names the SAME milestone init.manager reports, and lists phases, all
    `complete`. A different milestone name (a new roadmap that fails to parse) stays NO_PHASES.
    Workstream layouts are not measured here yet, so a workstream never takes this path."""
    if workstream or not milestone:
        return None
    try:
        st = json.loads((Path(project) / ".planning" / "state.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    phases = st.get("phases") if isinstance(st, dict) else None
    if st.get("milestone") != milestone or not isinstance(phases, list) or not phases:
        return None
    if not all(isinstance(p, dict) and p.get("status") == "complete" for p in phases):
        return None
    return f"milestone {milestone!r} archived: {len(phases)}/{len(phases)} phases complete (state.json)"


def gsd_status(project, timeout: int = 45, workstream: str | None = None) -> dict:
    # 45 s, not 20: measured 5 s alone and >20 s beside other suites on this host
    # at 2.5 GB free. A short ceiling turns a loaded host into an arming refusal.
    """Ask GSD what it sees in `project`. Outcomes: OK, NO_PHASES, ALL_COMPLETE, UNAVAILABLE.

    UNAVAILABLE means we could not ask -- it is never read as "0 phases".
    `workstream` asks about that GSD workstream instead of the root milestone; passed as
    `--ws`, which outranks any env or session pointer, so the answer cannot drift to the
    root when this process lacks the session's env.
    """
    forced = os.environ.get("_TEST_GSD_STATUS")
    if forced:
        return json.loads(forced)
    data, why = gsd_manager(project, timeout=timeout, workstream=workstream)
    if data is None:
        return {"outcome": "UNAVAILABLE", "reason": why}
    total = int(data.get("phase_count") or 0)
    done = int(data.get("completed_count") or 0)
    base = {"phase_count": total, "completed": done, "incomplete": max(0, total - done),
            "milestone": data.get("milestone_version"), "all_complete": bool(data.get("all_complete"))}
    if not data.get("roadmap_exists") or not data.get("state_exists"):
        return dict(base, outcome="NO_PHASES", reason="GSD finds no ROADMAP.md/STATE.md")
    if total == 0:
        archived = archived_milestone_complete(project, base.get("milestone"), workstream)
        if archived:
            return dict(base, outcome="ALL_COMPLETE", reason=archived)
        return dict(base, outcome="NO_PHASES",
                    reason="GSD parses 0 phases from ROADMAP.md (headings must be GSD phases)")
    if base["all_complete"] or base["incomplete"] == 0:
        return dict(base, outcome="ALL_COMPLETE", reason=f"{done}/{total} phases complete")
    # CPP-CDF-001 defect 2: a drifted STATE header / empty phase dirs make init.manager count 0 completed while every
    # ROADMAP phase is `[x]`. The roadmap checkbox is the milestone's own claim of closure: read it as ALL_COMPLETE and
    # name the drift, so the arm does not reuse a closed milestone as if work remained.
    rm = [p.get("roadmap_complete") for p in (data.get("phases") or []) if isinstance(p, dict)]
    if rm and len(rm) == total and all(v is True for v in rm):
        return dict(base, outcome="ALL_COMPLETE", drift=True,
                    reason=f"ROADMAP marks {total}/{total} phases [x] but GSD counts {done} complete (STATE/disk drift)")
    return dict(base, outcome="OK", reason=f"{done}/{total} phases complete", next=next_action(data))


def next_action(data: dict) -> dict | None:
    """GSD's own first recommended action from `init.manager` ({phase, phase_name, action, command,
    reason}), or None when it names none. The supervisor hands it to the worker verbatim."""
    acts = data.get("recommended_actions") or []
    first = acts[0] if acts and isinstance(acts[0], dict) else None
    if not first or not first.get("command"):
        return None
    return {k: first.get(k) for k in ("phase", "phase_name", "action", "command", "reason")}


def gsd_manager(project, timeout: int = 45, workstream: str | None = None) -> tuple[dict | None, str]:
    """GSD's own `init.manager` answer for `project`, parsed: (data, "") or (None, why it could not
    be asked). The one reader of that query: gsd_status interprets it into an outcome, and the
    mission capsule (tools/mission_capsule.py) takes its state_path, phases and recommended_actions."""
    node = shutil.which("node")
    if not node or not GSD_TOOLS.is_file():
        return None, "node or gsd-tools.cjs not found"
    argv = [node, str(GSD_TOOLS), "query", "init.manager"]
    if workstream:
        argv += ["--ws", str(workstream)]
    try:
        # stdin=DEVNULL is load-bearing: with an inherited pipe gsd-tools waits on
        # stdin and the call times out (measured: 20 s from Python, instant from a TTY).
        r = subprocess.run(argv, cwd=str(project),
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
    except Exception as exc:
        return None, f"{exc.__class__.__name__}: {exc}"
    out = (r.stdout or "").strip()
    if out.startswith("@file:"):
        try:
            out = Path(out[6:]).read_text(encoding="utf-8")
        except OSError as exc:
            return None, f"cannot read {out[6:]}: {exc}"
    try:
        data = json.loads(out)
    except Exception:
        return None, f"gsd-tools rc={r.returncode}: {(r.stderr or out)[:200]}"
    if not isinstance(data, dict):
        return None, f"gsd-tools answered a {type(data).__name__}, not an object"
    return data, ""


# --------------------------------------------------------------------------- arm / resume gates
def arm_preflight(session_id: str, cwd: str, command: str,
                  workstream: str | None = None) -> tuple[bool, str]:
    """Refuse to arm a run that would execute somewhere else, or do nothing.

    Gap 6: `--cwd` is metadata; the run executes in the SESSION's directory.
    Gap 8: a roadmap GSD cannot parse yields a run with nothing to do.
    """
    transcript = find_transcript(session_id)
    if transcript is None:
        return False, (f"cannot find this session's transcript ({session_id}); "
                       "cannot tell which project the run would execute in")
    actual = session_cwd(transcript)
    if not actual:
        return False, "the session transcript records no cwd; cannot tell where the run executes"
    if norm_dir(actual) != norm_dir(cwd or "."):
        return False, (f"this session runs in {actual!r} but --cwd is {cwd!r}; the resumed command "
                       f"would execute in the session's project. Open the session in {cwd!r} and arm there")
    if (command or "").strip().startswith("/gsd-autonomous"):
        st = gsd_status(cwd, workstream=workstream)
        if st["outcome"] == "UNAVAILABLE":
            return False, f"could not ask GSD for the phase list: {st['reason']}"
        if st["outcome"] == "NO_PHASES":
            return False, st["reason"]
        if st["outcome"] == "ALL_COMPLETE":
            return False, f"nothing to run: {st['reason']}"
    return True, "ok"


def budget_verdict(marker: dict, now: float | None = None) -> tuple[bool, str]:
    now = time.time() if now is None else now
    max_cycles = int(marker.get("max_cycles") or DEFAULT_MAX_CYCLES)
    max_hours = float(marker.get("max_hours") or DEFAULT_MAX_HOURS)
    cycles = int(marker.get("cycles") or 0)
    if cycles >= max_cycles:
        return False, f"cycle budget spent: {cycles}/{max_cycles} resumes"
    started = _parse_iso(marker.get("armed_at") or marker.get("ts"))
    if started is not None and (now - started) / 3600.0 >= max_hours:
        return False, f"time budget spent: {(now - started) / 3600.0:.1f} h of {max_hours:g} h"
    return True, f"{cycles}/{max_cycles} resumes"


def resume_gate(marker: dict, now: float | None = None) -> dict:
    """Decide at resume time whether the run may continue. Budget first, then mission."""
    ok, why = budget_verdict(marker, now)
    if not ok:
        return {"halt": True, "reason": why, "kind": "budget"}
    mission = marker.get("mission") or {}
    terms = mission.get("terms")
    cwd = marker.get("cwd")
    if terms and cwd:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import gsd_mission_freshness as _mf
            verdict = _mf.check(cwd, terms, marker.get("workstream"))
        except Exception as exc:
            return {"halt": True, "kind": "mission",
                    "reason": f"mission re-check could not run: {exc.__class__.__name__}: {exc}"}
        if not verdict.armable:
            return {"halt": True, "kind": "mission",
                    "reason": f"mission {verdict.outcome}: {verdict.reason}"}
        return {"halt": False, "reason": why + f"; mission {verdict.outcome}", "kind": "ok"}
    return {"halt": False, "reason": why + "; mission unchecked (marker carries none)", "kind": "ok"}


def owed_line(session_id: str, marker: dict, transcript, tail: str, cmd: str) -> dict:
    """What a stalled run is owed NOW: the line to re-deliver, or a halt.

    `tail` is the transcript's last assistant line, and when it is a `/compact`
    line it is the same in two OPPOSITE states: the line was never submitted,
    and the line WAS submitted and the compaction landed. After a compaction the
    agent has not spoken yet, so the tail does not move -- the two states are
    indistinguishable from the tail alone, and they need opposite actions.
    Re-typing `/compact` is right only in the first; in the second the host
    answers "Not enough messages to compact" and the run can never advance.

    Measured 2026-09-19 on session 37cfb187: one `/compact` line, three sweep
    recoveries that each re-typed it, then nine idle hours. What was owed after
    the compaction was the resume command, and nothing ever sent it.

    The boundary row is the only thing that separates the two states (C1), so
    this asks it, and gates the resume exactly as the watchdog does -- a resume
    issued from outside the session is still a resume and still spends budget.
    """
    if not tail.startswith("/compact") or not cmd:
        return {"line": tail, "compaction": "n/a", "halt": False}
    obs = compaction_observed(transcript, resume_reference(session_id, marker))
    if obs.get("state") != "observed":
        # Not observed means the compaction cannot be claimed, so the `/compact`
        # line is still owed. Fail-safe: re-typing it is idempotent, re-typing
        # the resume when nothing compacted would skip the wall entirely.
        return {"line": tail, "compaction": obs.get("state"), "halt": False,
                "reason": obs.get("reason")}
    gate = resume_gate(marker)
    if gate.get("halt"):
        return {"line": None, "compaction": "observed", "halt": True,
                "reason": gate.get("reason"), "kind": gate.get("kind")}
    return {"line": cmd, "compaction": "observed", "halt": False,
            "gate": gate.get("reason"),
            "boundary_ts": obs.get("boundary_ts"), "boundary_uuid": obs.get("boundary_uuid")}


def _marker_module():
    """Lazy import: the marker module imports nothing from here, but keep it late anyway."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import gsd_autorun_marker as mk
        return mk
    except Exception:
        return None


# --------------------------------------------------------------------------- flags
def _flag_names(session_id: str) -> list[str]:
    return [f"auto-compact-{k}-{session_id}.flag" for k in ("trigger", "pending", "refused")]


def flags_for(session_id: str) -> list[Path]:
    return [hooks_dir() / n for n in _flag_names(session_id) if (hooks_dir() / n).exists()]


def write_trigger(session_id: str, cwd: str, transcript: str, expect_line: str,
                  cid: str | None = None) -> Path:
    """Write the flag the daemon consumes, AND record that a delivery was requested.

    The ledger row belongs HERE, beside the flag, and not in the caller. The
    watchdog's equivalent branch records `delivery_inbox_requested`
    (context-watchdog.py:675), so every delivery IT requests is visible to
    `report`; every delivery requested through this function was invisible. The
    flag still reached the daemon and the line was still typed -- what was
    missing was any record that it had happened, so a delivery that SUCCEEDED
    could not be counted by the milestone gate it was serving. Two producers of
    one effect, one of them mute.

    Measured 2026-09-21: this session's delivery deadlock was broken by calling
    write_trigger by hand. It worked, and it left no row. Recording at the point
    of the effect is what stops the next caller forgetting -- a caller-side row
    is a convention, and this one had already been forgotten once.

    `kind` is DERIVED from the payload just written, never recomputed from the
    arguments. Same rule as the `armed` row at gsd_autorun_marker.py:253 and the
    same reason: two records of one event must not be able to disagree.

    `producer` is recorded because the event name is now written by two places.
    A reader that cannot tell which one emitted a row cannot tell a swept
    re-delivery from a watchdog crossing.
    """
    path = hooks_dir() / f"auto-compact-trigger-{session_id}.flag"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"ts": _now_iso(), "session_id": session_id, "cwd": cwd, "used_pct": None,
               "transcript": transcript, "expect_line": expect_line}
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    line = payload.get("expect_line") or ""
    # ledger_append never raises (see its docstring), so the flag -- the thing the
    # daemon actually consumes -- is never at risk from the record of it.
    ledger_append(session_id, "delivery_inbox_requested", cid=cid,
                  kind="compact" if line.startswith("/compact") else "resume",
                  producer="gsd_long_run.write_trigger", expect_line=line)
    return path


def daemon_alive() -> bool:
    lock = hooks_dir() / ".auto-compact-daemon.lock"
    if not lock.is_file():
        return False
    try:
        pid = int(lock.read_text(encoding="ascii").split("|")[0])
    except Exception:
        return False
    try:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                           text=True, errors="replace", timeout=10)
        return str(pid) in (r.stdout or "")
    except Exception:
        return True  # cannot tell: do not stack a second daemon


def spawn_daemon() -> bool:
    if os.environ.get("GSD_LONG_RUN_NO_SPAWN") == "1" or not DAEMON.is_file():
        return False
    try:
        subprocess.Popen(["cmd.exe", "/c", "start", "", "/B", "powershell.exe", "-NoProfile",
                          "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-File", str(DAEMON)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=0x08000000)
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------- sweep
SESSIONS_DIR_ENV = "GSD_LONG_RUN_SESSIONS_DIR"
IDLE_TAIL_BYTES = 4 * 1024 * 1024


def sessions_dir() -> Path:
    override = os.environ.get(SESSIONS_DIR_ENV)
    return Path(override) if override else CLAUDE_HOME / "sessions"


def marker_project(marker: dict) -> Path | None:
    """The run's project directory, or None when the marker cannot name it.

    A marker's `cwd` is whatever the arming caller typed, and `/cpp-gsd-long`
    documents `--cwd .`: measured 2026-09-19, 8 of 9 armed markers held `"."`.
    The sweep reads them from its OWN directory, so a relative path resolves
    against the reader rather than the run -- and `Path(".").is_dir()` is true
    everywhere, which is what would let one project's `ALL_COMPLETE` unlink
    every other project's marker and restore the wrong `.planning/config.json`.

    So a relative `cwd` is not resolved, it is REFUSED. Newly armed markers
    carry an absolute path (gsd_autorun_marker.resolve_cwd); the legacy ones
    simply cannot be acted on by project, which is the honest reading of a
    field that never recorded one.
    """
    raw = (marker or {}).get("cwd") or ""
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        return None
    return p if p.is_dir() else None


def session_idle_seconds(transcript: Path) -> tuple[float, str]:
    """Seconds since the SESSION last spoke, and which clock produced it.

    The file's mtime is a proxy the conversation does not own: transcripts also
    carry host metadata rows (`custom-title`, `cost-state`) that advance mtime
    and carry no timestamp at all. Measured 2026-09-19 across nine armed
    markers, the file clock ran up to **19.0 h** behind the conversation clock
    on a 48 h reap threshold.

    Returns ("conversation", ...) when a timestamped row was found in the tail,
    else ("mtime", ...) -- the weaker reading is labelled rather than hidden, so
    a reap taken on it is identifiable in the ledger afterwards.
    """
    now = time.time()
    try:
        size = transcript.stat().st_size
        mtime_idle = now - transcript.stat().st_mtime
    except OSError:
        return 0.0, "unreadable"
    try:
        with open(transcript, "rb") as fh:
            fh.seek(max(0, size - IDLE_TAIL_BYTES))
            raw = fh.read()
    except OSError:
        return mtime_idle, "mtime"
    lines = raw.split(b"\n")
    if size > IDLE_TAIL_BYTES and lines:
        lines = lines[1:]  # the first line is a fragment
    for line in reversed(lines):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line.decode("utf-8", errors="replace"))
        except Exception:
            continue
        if not isinstance(row, dict):
            continue
        ts = _parse_iso(row.get("timestamp")) if row.get("timestamp") else None
        if ts is not None:
            return now - ts, "conversation"
    return mtime_idle, "mtime"


def _pid_alive(pid: int) -> bool | None:
    """True/False, or None when the question could not be asked.

    Pid reuse can only produce a false LIVE here, which keeps a marker; it
    cannot produce a false dead, so the registry's `procStart` is not consulted.
    """
    if not isinstance(pid, int) or pid <= 0:
        return None
    try:
        if sys.platform == "win32":
            import ctypes
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            k32 = ctypes.windll.kernel32
            handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not handle:
                return False if k32.GetLastError() == 87 else None  # 87 = no such pid
            code = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
            k32.CloseHandle(handle)
            if not ok:
                return None
            return code.value == 259  # STILL_ACTIVE
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except Exception:
        return None


def session_liveness(session_id: str) -> str:
    """"live" when a running CLI names this session, else "unknown". Never "dead".

    The registry under ~/.claude/sessions/<pid>.json names the sessionId of a
    running process, which is a far better liveness instrument than a file
    mtime -- but it has false negatives on real sessions. Measured 2026-09-19:
    `fa6961b6` had NO registry row while its transcript's last row was a `user`
    row written 0.00 h earlier. So absence is `unknown`, and only presence
    speaks; every error path fails open to `unknown` because an unreadable
    registry must never become a licence to delete.
    """
    root = sessions_dir()
    if not session_id or not root.is_dir():
        return "unknown"
    try:
        entries = sorted(root.glob("*.json"))
    except OSError:
        return "unknown"
    for path in entries:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict) or data.get("sessionId") != session_id:
            continue
        alive = _pid_alive(data.get("pid"))
        if alive is True:
            return "live"
        if alive is None:
            return "unknown"  # a row we cannot check is not evidence of death
    return "unknown"


def reap_decision(session_id: str, transcript: Path | None) -> dict:
    """Should this marker be reaped? Returns the verdict AND what held it back.

    Two clauses, and the second is a conjunction on purpose: the clock says the
    session has been silent, and liveness does not say it is running. An empty
    sweep can then say why it is empty, per marker, instead of reading like a
    sweep that judged nothing.
    """
    if transcript is None:
        return {"reap": True, "reason": "transcript missing", "clock": "none",
                "idle_h": None, "liveness": session_liveness(session_id)}
    idle_s, clock = session_idle_seconds(transcript)
    liveness = session_liveness(session_id)
    idle_h = round(idle_s / 3600.0, 2)
    if idle_s <= DEAD_HOURS * 3600:
        return {"reap": False, "reason": f"spoke {idle_h} h ago (< {DEAD_HOURS} h)",
                "clock": clock, "idle_h": idle_h, "liveness": liveness}
    if liveness == "live":
        return {"reap": False, "reason": f"silent {idle_h} h but a running CLI owns it",
                "clock": clock, "idle_h": idle_h, "liveness": liveness}
    return {"reap": True, "reason": f"idle {idle_h} h, liveness {liveness}",
            "clock": clock, "idle_h": idle_h, "liveness": liveness}


def _scan_markers() -> tuple[list[tuple[Path, dict]], list[tuple[Path, str]]]:
    """Every `gsd-autorun-*.json`, split into ADMITTED markers and REFUSALS.

    Phase 4 made the sweep's DECLINES auditable: `kept` names the clause that
    held each marker, so "reaped nothing" stops being confusable with "judged
    nothing". It left NON-ADMISSIONS invisible one level below -- a file matching
    this glob that never became a marker produced no row, no log and no count.

    Measured 2026-09-21: two 82-byte files (`gsd-autorun-intent-ghost-*.json`,
    test residue carrying `post_compact_intent` and no `session_id`) had sat in
    the state directory since 09-19. A live `--explain` sweep judged 6 of the 8
    files matching its own glob and could not say so, which is exactly the
    distinction the phase's own done-criterion claims to provide.

    Refusing them is right; refusing them SILENTLY is not. One predicate, one
    pass, both halves returned -- so the reason a file was not admitted cannot
    drift from the rule that excluded it.
    """
    ok: list[tuple[Path, dict]] = []
    rejected: list[tuple[Path, str]] = []
    for path in sorted(state_dir().glob("gsd-autorun-*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            rejected.append((path, f"unreadable: {exc.__class__.__name__}"))
            continue
        if not isinstance(data, dict):
            rejected.append((path, f"not an object: {type(data).__name__}"))
            continue
        if not data.get("session_id"):
            rejected.append((path, "no session_id"))
            continue
        ok.append((path, data))
    return ok, rejected


def _markers() -> list[tuple[Path, dict]]:
    """The admitted half. Signature unchanged -- three callers depend on it."""
    return _scan_markers()[0]


# Mirrors gsd_mission.TERMINAL. Not imported: gsd_mission imports this module, and the
# names are its record format, pinned by tools/test_sweep_ralph_markers.py.
_MISSION_TERMINAL = frozenset({"COMPLETED", "HALTED", "ORPHANED"})
_MISSION_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def _mission_state(mission_id) -> str:
    """The state a mission record states, or UNKNOWN(<why>). Never guesses terminal."""
    if not isinstance(mission_id, str) or not _MISSION_ID_RE.match(mission_id):
        return "UNKNOWN(no mission id)"
    try:
        rec = json.loads((state_dir() / f"gsd-mission-{mission_id}.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "UNKNOWN(record absent)"
    except (OSError, ValueError) as exc:
        return f"UNKNOWN(record unreadable: {type(exc).__name__})"
    st = rec.get("state") if isinstance(rec, dict) else None
    return st if isinstance(st, str) else "UNKNOWN(no state)"


def _already(session_id: str, event: str, key: str, value) -> bool:
    return any(e.get("event") == event and e.get(key) == value for e in ledger_events(session_id))


def _restore_config(project: str) -> str:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import gsd_long_run_config as cfg
        cfg.restore(Path(project))
        return "restored"
    except Exception as exc:
        return f"not restored: {exc}"


def _recover_via_transport(sid: str, cwd: str, transcript: str, tail: str, cmd: str,
                           mtime: int) -> str:
    """Re-deliver a stalled run's line to the session's OWN terminal, or to nobody.

    Spec exact-target-continuation.md (C4). This path used to write a trigger
    flag keyed by cwd only; on 2026-09-18 the daemon then typed
    `/absw2-continue` into a different session's Cursor window. The sweep runs
    outside the session, so an Orca-hosted run uses the endpoint its own hook
    recorded; any other run goes to the terminal inbox by SESSION id (the
    daemon types only through the extension that owns that terminal, and by
    default refuses when none answers).
    """
    cid = f"{sid}:recover:{mtime}"
    if (os.environ.get("CPP_CONTINUATION_TRANSPORT") or "").lower() == "off":
        ledger_append(sid, "delivery_blocked", cid=cid, outcome="BLOCKED_TRANSPORT_DISABLED")
        return "manual"
    try:
        import continuation_transport as ct  # lazy: it imports this module
    except Exception as exc:
        ledger_append(sid, "delivery_blocked", cid=cid, outcome="TRANSPORT_UNAVAILABLE",
                      why=exc.__class__.__name__)
        return "manual"
    compact = tail.startswith("/compact")
    ep = ct.read_endpoint(sid) or {}
    if ep.get("host") == "orca":
        if ct.spawn_delivery(sid, "compact" if compact else "resume",
                             None if compact else cmd, "/compact" if compact else None,
                             transcript, cid):
            return "orca-exact"
        ledger_append(sid, "delivery_blocked", cid=cid, outcome="WORKER_SPAWN_FAILED")
        return "manual"
    write_trigger(sid, cwd, transcript, tail, cid=cid)
    return "terminal-inbox"


def phase_boundary_owed(marker: dict, status: dict | None, tail: str, cmd: str,
                        waiting: list, idle_s: float) -> dict:
    """May this idle run be advanced across a PHASE boundary? {"ok", "reason"}.

    The recover path resumes a run whose transcript ends on its own resume line
    or a `/compact` line. A run that finished a phase and ENDED ON PROSE matches
    neither, so it fell through to `stalled` and was never re-entered.

    Measured 2026-09-18/19 on session fa6961b6 (KobiiSports Resort, Page 2):
    armed 12:16Z, mission FRESH 5/5, budget 1/12 spent, verdict NO_CROSSINGS --
    so the compaction path that owns the only resume was never reached. Phase
    10.1 closed at 18:54 and the turn ended "Next is phase 11: pagination with
    your cylinder, the arrow and the N/M indicator." The sweep then logged
    `stalled` six times over fourteen hours against a transcript that could not
    become resumable, while the milestone still had six actionable phases.

    So the gap is structural, not a misconfiguration: /cpp-gsd-long has a
    CONTEXT-boundary advance and no PHASE-boundary advance, and the two had been
    read as one thing.

    Every clause below REFUSES; none of them licenses. In particular:

    * OPT-IN per marker. An already-armed run keeps its old behaviour, so this
      cannot start typing into panes armed before it existed. A new field is
      fail-open where a peer ignores it and fail-CLOSED here, because the
      absence of the field means "do not advance".
    * A QUESTION is never advanced past. A turn ending in `?` is the agent
      asking its Owner something, and typing a resume over it answers for them.
    * UNAVAILABLE is not actionable. `gsd_status` separates "could not ask" from
      "0 phases"; only OK proves a next phase exists to advance to.
    * An EMPTY tail is not evidence. The same session logged one `stalled` with
      `last_line: ""`; nothing was observed there, so nothing is owed.
    * Longer idle than the recover path (40 min vs 20), so a live conversation
      between Owner and agent is never raced.

    Budget and mission freshness are NOT checked here -- the caller puts them
    through `resume_gate`, the same gate the watchdog uses, so an advance issued
    from outside the session still spends a cycle and still halts on a stale
    mission.
    """
    if marker.get("advance_on_phase_boundary") is not True:
        return {"ok": False, "reason": "marker did not opt in to phase-boundary advance"}
    if not cmd.startswith("/gsd-autonomous"):
        return {"ok": False, "reason": f"phases are a GSD concept; command is {cmd!r}"}
    if not status or status.get("outcome") != "OK":
        outcome = (status or {}).get("outcome", "not asked")
        return {"ok": False, "reason": f"no proven actionable phase (gsd outcome {outcome})"}
    if waiting:
        return {"ok": False, "reason": "a flag is already waiting for this session"}
    if not tail:
        return {"ok": False, "reason": "no assistant line observed; nothing is owed"}
    if tail == cmd or tail.startswith("/compact"):
        return {"ok": False, "reason": "resumable tail belongs to the recover path"}
    if tail.rstrip().endswith("?"):
        return {"ok": False, "reason": "turn ends on a question to the Owner"}
    if idle_s < PHASE_STALL_MINUTES * 60:
        return {"ok": False, "reason": f"idle {round(idle_s / 60)}m < {PHASE_STALL_MINUTES}m"}
    return {"ok": True, "reason": f"phase boundary, gsd {status.get('reason') or 'OK'}"}


def sweep(now: float | None = None, dry_run: bool = False,
          explain: bool = False) -> list[dict]:
    """One pass. Every action is also a ledger event, so the sweep audits itself.

    `explain` adds one `kept` row per marker the reap path declined, naming the
    clause that held it. A sweep that reaps nothing and a sweep that judged
    nothing return the same empty list otherwise, and they are different facts.
    """
    now = time.time() if now is None else now
    actions: list[dict] = []
    kept: list[dict] = []
    cleared_projects: set[str] = set()

    for path, m in _markers():
        sid = m["session_id"]
        if m.get("mode") == "ralph":
            # A mission worker's marker. Its lifecycle belongs to gsd_mission.supervise, which
            # runs after this stage; this v2 stage must never ask GSD about it (2026-09-27:
            # 399 leaked markers of ended missions, one gsd-tools call each per pass, piled 7
            # sweeps up and starved the supervisor). It only retires markers whose mission is
            # provably terminal. An absent or unreadable record is UNKNOWN and keeps the marker.
            mstate = _mission_state(m.get("mission_id"))
            if mstate in _MISSION_TERMINAL:
                why = f"mission {m.get('mission_id')} is {mstate}"
                actions.append({"session_id": sid, "action": "retired", "reason": why})
                if not dry_run:
                    path.unlink(missing_ok=True)
                    ledger_append(sid, "retired", mission_id=m.get("mission_id"), mission_state=mstate)
            else:
                kept.append({"session_id": sid, "clock": None, "liveness": None,
                             "held_by": f"mission worker ({m.get('mission_id')}: {mstate}); "
                                        "supervised by gsd_mission"})
            continue
        cmd = m.get("resume_command") or ""
        cwd = m.get("cwd") or ""
        transcript = find_transcript(sid)
        idle_s = (now - transcript.stat().st_mtime) if transcript else None
        project = marker_project(m)

        decision = reap_decision(sid, transcript)
        if decision["reap"]:
            why = decision["reason"]
            actions.append({"session_id": sid, "action": "reaped", "reason": why,
                            "clock": decision["clock"], "liveness": decision["liveness"]})
            if not dry_run:
                path.unlink(missing_ok=True)
                ledger_append(sid, "reaped", reason=why, clock=decision["clock"],
                              idle_h=decision["idle_h"], liveness=decision["liveness"])
                if project is not None:
                    cleared_projects.add(str(project))
            continue
        kept.append({"session_id": sid, "held_by": decision["reason"],
                     "clock": decision["clock"], "liveness": decision["liveness"]})

        st = None
        if cmd.startswith("/gsd-autonomous") and project is not None:
            st = gsd_status(str(project), workstream=m.get("workstream"))
            if st["outcome"] == "ALL_COMPLETE":
                actions.append({"session_id": sid, "action": "finished", "reason": st["reason"]})
                if not dry_run:
                    path.unlink(missing_ok=True)
                    ledger_append(sid, "finished", reason=st["reason"])
                    cleared_projects.add(str(project))
                continue

        if idle_s < STALL_MINUTES * 60:
            continue
        mtime = int(transcript.stat().st_mtime)
        tail = last_line(last_assistant_text(transcript))
        waiting = [p for p in flags_for(sid) if "refused" not in p.name]
        resumable = tail == cmd or tail.startswith("/compact")
        if resumable and not waiting:
            if _already(sid, "recovered", "transcript_mtime", mtime):
                continue
            owed = owed_line(sid, m, transcript, tail, cmd)
            if owed["halt"]:
                actions.append({"session_id": sid, "action": "halted", "reason": owed["reason"]})
                if not dry_run:
                    path.unlink(missing_ok=True)
                    ledger_append(sid, "halted", kind=owed.get("kind"),
                                  reason=owed.get("reason"), via="sweep")
                continue
            line = owed["line"]
            actions.append({"session_id": sid, "action": "recovered", "line": line,
                            "compaction": owed["compaction"]})
            if not dry_run:
                if line == cmd and owed["compaction"] == "observed":
                    # This IS the resume request the watchdog never got to make:
                    # it spends a cycle and advances the one-resume-per-boundary
                    # fence, which reads `resume_requested` rows carrying a
                    # boundary_ts. A bare `recovered` row would leave the fence
                    # where it was and let the same boundary license a resume again.
                    mk = _marker_module()
                    cycles = mk.bump_cycles(sid) if mk is not None else None
                    ledger_append(sid, "resume_requested", cycles=cycles, via="sweep",
                                  gate=owed.get("gate"),
                                  boundary_ts=owed.get("boundary_ts"),
                                  boundary_uuid=owed.get("boundary_uuid"))
                route = _recover_via_transport(sid, cwd, str(transcript), line, cmd, mtime)
                ledger_append(sid, "recovered", line=line, transcript_mtime=mtime, route=route,
                              compaction=owed["compaction"])
            continue

        # PHASE-boundary advance. `phase_boundary_owed` was written against a
        # real 14-hour stall (session fa6961b6) and had NO caller, so the stall
        # it documents stayed live: a predicate with no event cannot fire. This
        # is that event, and it sits exactly where the docstring says the run
        # "fell through to `stalled` and was never re-entered".
        #
        # The 40-minute clause must not be judged on a clock the conversation
        # does not own -- host metadata rows advance the transcript's mtime
        # without the session speaking, measured to 19.0 h. Take the MORE
        # CONSERVATIVE of the two readings, so this path can only ever refuse
        # sooner and never advance sooner than the raw proxy would.
        conv_idle, conv_clock = session_idle_seconds(transcript)
        advance_idle = min(idle_s, conv_idle)
        boundary = phase_boundary_owed(m, st, tail, cmd, waiting, advance_idle)
        if boundary["ok"]:
            if _already(sid, "advanced", "transcript_mtime", mtime):
                continue
            gate = resume_gate(m)
            if gate["halt"]:
                actions.append({"session_id": sid, "action": "halted",
                                "reason": gate["reason"], "via": "phase-boundary"})
                if not dry_run:
                    path.unlink(missing_ok=True)
                    ledger_append(sid, "halted", kind=gate.get("kind"),
                                  reason=gate.get("reason"), via="phase-boundary")
                continue
            actions.append({"session_id": sid, "action": "advanced", "line": cmd,
                            "reason": boundary["reason"], "clock": conv_clock})
            if not dry_run:
                mk = _marker_module()
                cycles = mk.bump_cycles(sid) if mk is not None else None
                ledger_append(sid, "resume_requested", cycles=cycles, via="phase-boundary",
                              gate=gate.get("reason"), reason=boundary["reason"])
                route = _recover_via_transport(sid, cwd, str(transcript), cmd, cmd, mtime)
                ledger_append(sid, "advanced", line=cmd, transcript_mtime=mtime,
                              route=route, reason=boundary["reason"], clock=conv_clock)
            continue
        if explain:
            # An advance that did not happen must be nameable. A sweep that
            # declined every marker and one that judged none are otherwise the
            # same empty result -- the distinction Phase 4 paid for on `kept`.
            actions.append({"session_id": sid, "action": "advance_declined",
                            "reason": boundary["reason"], "clock": conv_clock})

        if not _already(sid, "stalled", "transcript_mtime", mtime):
            actions.append({"session_id": sid, "action": "stalled", "idle_min": round(idle_s / 60),
                            "last_line": tail[:120], "flags": [p.name for p in flags_for(sid)]})
            if not dry_run:
                ledger_append(sid, "stalled", idle_min=round(idle_s / 60), last_line=tail[:120],
                              transcript_mtime=mtime)

    # Which projects a SURVIVING marker still needs, by absolute path. Built
    # through marker_project so an unnameable `cwd` contributes nothing: the old
    # `norm_dir(cwd or "")` resolved both "" and "." to the SWEEP's directory,
    # which protected whatever project the sweep happened to run in and named no
    # other correctly.
    live = {norm_dir(p) for p in (marker_project(m) for _, m in _markers()) if p is not None}
    for project in cleared_projects:
        if norm_dir(project) in live:
            continue
        result = "dry-run" if dry_run else _restore_config(project)
        actions.append({"action": "config", "project": project, "result": result})

    pending = [p for p in hooks_dir().glob("auto-compact-*.flag")
               if p.name.startswith(("auto-compact-trigger", "auto-compact-pending"))]
    if pending and not daemon_alive():
        spawned = False if dry_run else spawn_daemon()
        actions.append({"action": "daemon", "flags": len(pending), "spawned": spawned})
    if explain:
        actions.extend({"action": "kept", **k} for k in kept)
        # Non-admissions, and the population floor. A file matching the marker
        # glob that never became a marker is the one case `--explain` could not
        # previously name, so a sweep that judged SIX of eight files reported
        # exactly like one that judged all eight. The `scanned` row makes the
        # denominator explicit: without it, a glob that silently stopped
        # matching reads the same as an estate with nothing to judge.
        admitted, rejected = _scan_markers()
        actions.extend({"action": "not_a_marker", "file": p.name, "reason": why}
                       for p, why in rejected)
        actions.append({"action": "scanned", "files": len(admitted) + len(rejected),
                        "admitted": len(admitted), "rejected": len(rejected)})
    return actions


# --------------------------------------------------------------------------- report
PROVEN_WINDOW = 2


def report(session_id: str) -> dict:
    """Verdict derived from the ledger.

    PROVEN = the LAST `PROVEN_WINDOW` crossings were each followed by a confirmed
    resume.

    It used to read `confirmed == len(cycles)` -- every crossing ever recorded.
    That made PROVEN **structurally unreachable** for any session that missed one
    crossing, because the denominator is permanent history and only grows. On
    2026-09-21 both candidate sessions were barred for good: `37cfb187` at 7
    crossings / 2 confirmed, and `9af80e55` whose very FIRST crossing went
    unconfirmed, each of them for transport defects that have since been found
    and fixed (the TTL/deferral contradiction, and compaction itself failing on
    EBUSY). A gate that can never go green again after one early failure is not
    measuring "does continuation work"; it is measuring "was this session ever
    imperfect", which is a question about the past that no amount of correct
    behaviour can answer.

    The window measures CURRENT capability and stays honest in both directions:
    it still demands two consecutive successes, and a regression drops the
    verdict straight back to PARTIAL on the next missed crossing. It cannot be
    satisfied by accumulating successes around a failure, only by a clean run of
    the last two.

    Deliberately NOT changed: `confirmed` and `cycles` still report the WHOLE
    history. The verdict narrows; the evidence does not, so a reader can always
    see what the window is hiding.
    """
    events = ledger_events(session_id)
    cycles = []
    current = None
    for e in events:
        ev = e.get("event")
        if ev == "crossing":
            current = {"crossing": e.get("ts"), "confirmed": None}
            cycles.append(current)
        elif ev == "resume_confirmed" and current is not None and current["confirmed"] is None:
            current["confirmed"] = e.get("ts")
    confirmed = sum(1 for c in cycles if c["confirmed"])
    window = cycles[-PROVEN_WINDOW:]
    if len(window) >= PROVEN_WINDOW and all(c["confirmed"] for c in window):
        verdict = "PROVEN"
    elif confirmed:
        verdict = "PARTIAL"
    elif cycles:
        verdict = "UNPROVEN"
    else:
        verdict = "NO_CROSSINGS"
    counts: dict[str, int] = {}
    for e in events:
        counts[e.get("event")] = counts.get(e.get("event"), 0) + 1
    return {"session_id": session_id, "verdict": verdict, "crossings": len(cycles),
            "confirmed": confirmed, "cycles": cycles, "counts": counts,
            "proven_window": PROVEN_WINDOW,
            "window_confirmed": sum(1 for c in window if c["confirmed"]),
            "last": events[-1] if events else None}


def status() -> list[dict]:
    rows = []
    for _, m in _markers():
        sid = m["session_id"]
        r = report(sid)
        rows.append({"session_id": sid, "command": m.get("resume_command"), "cwd": m.get("cwd"),
                     "cycles": m.get("cycles", 0), "max_cycles": m.get("max_cycles"),
                     "verdict": r["verdict"], "flags": [p.name for p in flags_for(sid)],
                     "last_event": (r["last"] or {}).get("event")})
    return rows


def wait_ram(floor: float, timeout: float, session_id: str = "") -> int:
    deadline = time.time() + timeout
    while True:
        free = free_ram_mb()
        if free is None:
            print("RAM UNMEASURABLE -- proceeding (cannot tell, not low)")
            return 0
        if free >= floor:
            print(f"RAM OK {free:.0f} MB free (floor {floor:.0f})")
            return 0
        if time.time() >= deadline:
            print(f"RAM TIMEOUT {free:.0f} MB free after {timeout:.0f} s (floor {floor:.0f}) -- "
                  "do NOT emit the resume line; tell the Owner")
            if session_id:
                ledger_append(session_id, "ram_timeout", free_mb=round(free))
            return 1
        time.sleep(15)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="/cpp-gsd-long self-checking tools")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report")
    r.add_argument("--session", required=True)
    sub.add_parser("status")
    s = sub.add_parser("sweep")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--explain", action="store_true",
                   help="also report, per marker the reap path declined, which clause held it")
    w = sub.add_parser("wait-ram")
    w.add_argument("--floor", type=float, default=RAM_FLOOR_MB)
    w.add_argument("--timeout", type=float, default=600)
    w.add_argument("--session", default="")
    p = sub.add_parser("preflight")
    p.add_argument("--session", required=True)
    p.add_argument("--cwd", required=True)
    p.add_argument("--command", required=True)
    t = sub.add_parser("thresholds", help="narrow THIS session's context wall while it is running")
    t.add_argument("--session", required=True)
    t.add_argument("--set", dest="spec", default="",
                   help='"snapshot,advisory,rearm" as percentages used, e.g. "35,40,30"')
    t.add_argument("--reason", default="")
    t.add_argument("--clear", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "report":
        print(json.dumps(report(args.session), indent=2))
        return 0
    if args.cmd == "status":
        print(json.dumps(status(), indent=2))
        return 0
    if args.cmd == "sweep":
        print(json.dumps(sweep(dry_run=args.dry_run, explain=args.explain), indent=2))
        return 0
    if args.cmd == "wait-ram":
        return wait_ram(args.floor, args.timeout, args.session)
    if args.cmd == "thresholds":
        if args.clear:
            print("CLEARED" if clear_thresholds(args.session) else "ABSENT")
            return 0
        if not args.spec:
            current = read_thresholds(args.session)
            print(json.dumps(current, indent=2) if current else "ABSENT (watchdog uses env or the constants)")
            return 0 if current else 1
        try:
            print(json.dumps(write_thresholds(args.session, args.spec, args.reason), indent=2))
        except (ValueError, RuntimeError) as exc:
            sys.stderr.write(f"REFUSED: {exc}\n")
            return 2
        return 0
    ok, why = arm_preflight(args.session, args.cwd, args.command)
    print(("OK: " if ok else "REFUSED: ") + why)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
