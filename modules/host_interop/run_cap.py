"""Run-cap guard for every real `codex exec` of the host-interop programme (plan 02-05, requirement R20).

One path to a real exec: reserve a ledger row, then hand the spec to the ONE existing runner
(modules/gsd_x/goal/providers/codex.py::CodexProvider). There is no second runner here: this module
imports no process-spawning machinery at all, and a gate greps it for that.

Count-before-spawn: the `reserved` row is appended and fsynced BEFORE dispatch, and the cap counts distinct
reserved run_ids, so a crash after reserve still counts. Refusals live in code and write no row.

Loopback mock-provider execs (Owner D1 Q1 = NO) go to a SEPARATE ledger with counts_against_cap false and
never touch the real count.
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WS = REPO / ".planning" / "workstreams" / "host-interop"
DEFAULT_LEDGER = WS / "codex-run-ledger.jsonl"
DEFAULT_MOCK_LEDGER = WS / "phases" / "02-three-mode-installer-p1" / "02-mock-exec-ledger.jsonl"

# Source: ROADMAP operating constraint (real codex exec hard cap 30, mission-wide) and the spec P2 run budget (2, raised to 3 by Owner decision D2 on 2026-11-23 for the SC4 gap-closure run).
MISSION_CAP = 30
PHASE_BUDGETS = {"02": 3}

_CLAUDE_NAMES = ("claude", "claude.exe", "claude.cmd", "claude.bat", "claude.ps1", "claude.com")


class RunCapExceeded(Exception):
    """The mission cap or the phase budget is spent; nothing was reserved, nothing was spawned."""


class RunRefused(Exception):
    """The provider (kill switch, cooldown, shared per-day budget, held lock) refused; no run was spent."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class ClaudeStillOnPath(Exception):
    """`claude` still resolves after sanitising PATH; fail closed, never spawn."""


class MockExecRefused(Exception):
    """The exec is not provably loopback-only; no mock row was written."""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _append(path, row: dict) -> None:
    """Append-only, UTF-8, LF, no BOM, flushed and fsynced. The file is never rewritten or truncated."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "ab") as fh:
        fh.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        fh.flush()
        os.fsync(fh.fileno())


def read_rows(path) -> list:
    """Tolerant read. A malformed line is counted as a reserved real row (fail closed: never skipped)."""
    p = Path(path)
    if not p.is_file():
        return []
    rows = []
    for n, line in enumerate(p.read_bytes().decode("utf-8", errors="replace").splitlines()):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("not an object")
        except ValueError:
            row = {"kind": "reserved", "run_id": f"malformed-{n}", "phase": None, "real": True, "malformed": True}
        rows.append(row)
    return rows


def _reserved_ids(path, phase=None) -> set:
    ids = set()
    for r in read_rows(path):
        if r.get("kind") == "reserved" and r.get("real") is True:  # MUT-COUNT-KIND
            if phase is None or r.get("phase") == phase or r.get("malformed"):
                ids.add(r.get("run_id"))
    return ids


def real_count(ledger_path) -> int:
    ids = _reserved_ids(ledger_path)
    return len(ids)  # MUT-CONST


def phase_count(ledger_path, phase: str) -> int:
    return len(_reserved_ids(ledger_path, phase))


def check_caps(ledger_path, phase: str) -> None:
    """Raise RunCapExceeded BEFORE anything is reserved or spawned."""
    total = real_count(ledger_path)
    if total >= MISSION_CAP:  # MUT-CAP
        raise RunCapExceeded(f"mission cap {MISSION_CAP} reached ({total} real runs reserved)")
    if phase not in PHASE_BUDGETS:
        raise RunCapExceeded(f"phase {phase!r} has no budget in PHASE_BUDGETS; unbudgeted spend is refused")
    used = phase_count(ledger_path, phase)
    if used >= PHASE_BUDGETS[phase]:  # MUT-PHASE
        raise RunCapExceeded(f"phase {phase} budget {PHASE_BUDGETS[phase]} reached ({used} real runs reserved)")


def reserve(ledger_path, phase: str, purpose: str, real: bool = True) -> str:
    run_id = uuid.uuid4().hex
    _append(ledger_path, {"kind": "reserved", "run_id": run_id, "ts": _now(), "phase": phase, "purpose": purpose,
                          "real": bool(real), "counts_against_cap": bool(real)})
    return run_id


def finish(ledger_path, run_id: str, exit_code, session_id=None, error=None, **extra) -> None:
    row = {"kind": "finished", "run_id": run_id, "ts": _now(), "exit_code": exit_code, "session_id": session_id,
           "real": True}
    if error:
        row["error"] = error
    row.update(extra)
    _append(ledger_path, row)


def provider_preflight(provider) -> str:
    """The provider's own refusal reasons, read without spawning: kill switch, shared cooldown, shared per-day
    budget, held lock. '' means none applies. A refusal found here consumes no run."""
    import time
    why = provider.disabled_reason()
    if why:
        return f"codex is disabled: {why}"
    until = provider.cooling_until()
    if until > time.time():
        return f"the codex account is cooling down for another {int(until - time.time())}s (shared cooldown)"
    used = provider.used_today()
    if used >= provider.max_per_day:
        return (f"shared-account per-day budget spent: {used}/{provider.max_per_day} dispatched today "
                "(UNVERIFIED-BY-BUDGET, not a pass)")
    lock = getattr(provider, "_lock_path", None)
    if lock is not None and Path(lock()).is_file():
        return f"a lock file is held at {lock()} (clear it or wait; refused without waiting)"
    return ""


def make_provider(run_dir, codex_home, wall_bound_s: float = 1200.0, max_per_day: int = 10, argv_prefix=None):
    """The only runner: the existing CodexProvider. Imported here so importing run_cap never touches it."""
    from modules.gsd_x.goal.providers.codex import CodexProvider
    return CodexProvider(Path(run_dir), wall_bound_s, max_per_day, argv_prefix, Path(codex_home))


def _holds_claude(directory: str) -> bool:
    exts = {e.lower() for e in os.environ.get("PATHEXT", "").split(os.pathsep) if e}
    names = set(_CLAUDE_NAMES) | {"claude" + e for e in exts}  # every extension the shell could resolve
    return any((Path(directory) / n).is_file() for n in names)


@contextlib.contextmanager
def sanitized_path_env():
    """Remove every PATH entry holding a claude executable; assert `claude` no longer resolves; restore PATH
    exactly afterwards, including after an exception."""
    original = os.environ.get("PATH")
    try:
        kept = [d for d in (original or "").split(os.pathsep) if d and not _holds_claude(d)]
        os.environ["PATH"] = os.pathsep.join(kept)
        found = shutil.which("claude")
        if found is not None:  # MUT-WHICH
            raise ClaudeStillOnPath(f"claude still resolves after sanitising PATH: {found}")
        yield
    finally:
        if original is None:  # MUT-RESTORE
            os.environ.pop("PATH", None)
        else:
            os.environ["PATH"] = original


def run_real(spec: dict, ledger_path, phase: str, purpose: str, provider) -> dict:
    """caps -> provider refusal pre-check -> reserve -> dispatch (claude off PATH) -> finished row."""
    check_caps(ledger_path, phase)
    why = provider_preflight(provider) if hasattr(provider, "disabled_reason") else ""
    if why:
        _append(ledger_path, {"kind": "refused", "ts": _now(), "phase": phase, "purpose": purpose, "reason": why,
                              "real": True, "counts_against_cap": False})
        raise RunRefused(why)
    run_id = reserve(ledger_path, phase, purpose)  # MUT-ORDER
    try:
        with sanitized_path_env():
            result = provider.dispatch(spec)
    except Exception as exc:
        # A refusal that only shows at dispatch keeps its reserved row: the safe direction for the cap.
        finish(ledger_path, run_id, None, error=type(exc).__name__)
        if type(exc).__name__ == "EpochError":
            _append(ledger_path, {"kind": "refused", "ts": _now(), "run_id": run_id, "phase": phase,
                                  "reason": str(exc)[:300], "real": True, "counts_against_cap": True})
            raise RunRefused(str(exc)) from exc
        raise
    res = result if isinstance(result, dict) else {}
    finish(ledger_path, run_id, res.get("exit_code"), res.get("session_id"), pid=res.get("pid"))
    return {"run_id": run_id, "result": result}


def record_mock_exec(mock_ledger_path, purpose: str, request_summary: str, *, guard) -> None:
    """Ledger one loopback mock exec (D1 Q1 = NO: counts_against_cap false, never the real count).
    `guard` is required: a zero-arg callable that raises unless the exec is provably loopback-only
    (the gate passes tools/codex_mock_provider.assert_mock_only). A refusal writes nothing."""
    try:
        guard()
    except Exception as exc:
        raise MockExecRefused(f"not provably loopback-only: {exc}") from exc
    row = {"kind": "mock", "ts": _now(), "purpose": purpose, "request_summary": request_summary[:200], "loopback_only": True}
    row.update({"counts_against_cap": False, "real": False})  # MUT-MOCK-COUNTS
    _append(mock_ledger_path, row)
