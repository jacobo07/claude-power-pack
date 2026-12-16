"""Certified Durable Job Primitive: the job registry the async-tools protocol asks clients to keep.

SQLite WAL + BEGIN IMMEDIATE (the knowledge_acquisition pattern), plus what that pattern lacked:

* Identity. job_id = sha256(mission|kind|idempotency_key|input_version). A repeat enqueue
  returns the existing job instead of running the work twice.
* Fencing. Every claim bumps the job's monotonic `fence`. Every attempt-scoped mutation
  (heartbeat, progress, result, terminal) is ONE statement guarded by `fence = ?`, so an
  attempt that lost its lease is refused at the store, which is the resource boundary.
* Lifecycle with declared semantics per job class. A timeout or a lost lease on an effectful
  class lands OUTCOME_UNKNOWN, never FAILED: nobody knows whether the effect happened.
* Results are immutable rows (SQL triggers refuse UPDATE/DELETE). A result computed from an
  input_version older than the key's current one reads INVALIDATED, never current.
* Delivery and consumption are separate acks per consumer; consumed requires delivered.

Three module switches exist only so the mutation drills in tools/test_durable_job.py can
remove one guarantee at a time and watch its gate go red. Production code never sets them.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

# --- mutation-drill switches (tests only) -----------------------------------------------
_FENCE_CHECK = True
_CHECK_INPUT_VERSION = True
_REQUIRE_DELIVERED_BEFORE_CONSUMED = True
_CHECK_CYCLES = True          # W4 B1 (drill V-DJ-ROUTE-MUT-CYCLE)
_INVALIDATE_CLOSURE = True    # W4 B3 (drill V-DJ-ROUTE-MUT-CLOSURE)
_RECLAIM_EXPIRED = True       # W7 fault 1: False makes recover_expired move nothing (drill V-DJ-ADV-MUT-RECLAIM)
_DEDUPE_ENQUEUE = True        # W7 fault 3: False gives every enqueue a fresh identity (drill V-DJ-ADV-MUT-DEDUPE)
_EFFECTFUL_TIMEOUT_UNKNOWN = True  # W7 fault 5: False lands every timeout FAILED (drill V-DJ-ADV-MUT-TIMEOUT-UNKNOWN)
_UNSAFE_NO_AUTO_RETRY = True  # W7 fault 5: False retries effectful-unsafe OUTCOME_UNKNOWN (drill V-DJ-ADV-MUT-UNSAFE-RETRY)
_CANCEL_PRE_RUN_ONLY = True   # W7 fault 6: False lets a cancel rewrite a terminal (drill V-DJ-ADV-MUT-CANCEL-TERMINAL)
_VERIFY_BODY_SHA = True       # W7 fault 7: False reads a torn body as CURRENT (drill V-DJ-ADV-MUT-BODY-SHA)
_VERIFY_MANIFEST = True       # W7 fault 7: False passes any manifest in verify_result (drill V-DJ-ADV-MUT-MANIFEST)
_CLAIM_REQUIRES_CLAIMABLE = True  # W7 fault 9: False lets a RUNNING job be claimed again (drill V-DJ-ADV-MUT-DOUBLE-CLAIM)
_CASCADE_CANCEL = True        # W7 fault 10: False stops a cancel from cascading (drill V-DJ-ADV-MUT-DEP-CASCADE)
_ACKS_PER_CONSUMER = True     # W7 fault 12: False lets any consumer's ack consume (drill V-DJ-ADV-MUT-ACK-CONSUMER)

SCHEMA_VERSION = "durable-job/1"
DEFAULT_LEASE_S = 300
DEFAULT_DB_ENV = "CPP_DURABLE_JOB_DB"

QUEUED, ADMITTED, RUNNING = "QUEUED", "ADMITTED", "RUNNING"
SUCCEEDED, FAILED, CANCELLED, OUTCOME_UNKNOWN = "SUCCEEDED", "FAILED", "CANCELLED", "OUTCOME_UNKNOWN"
WAITING_DEP, BLOCKED_AUTH, INVALIDATED = "WAITING_DEP", "BLOCKED_AUTH", "INVALIDATED"
STATES = (QUEUED, ADMITTED, RUNNING, SUCCEEDED, FAILED, CANCELLED, OUTCOME_UNKNOWN,
          WAITING_DEP, BLOCKED_AUTH, INVALIDATED)
TERMINAL = frozenset({SUCCEEDED, FAILED, CANCELLED, OUTCOME_UNKNOWN, INVALIDATED})

PURE, CHECKPOINTABLE = "pure", "checkpointable"
EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE = "effectful-idempotent", "effectful-unsafe"
JOB_CLASSES = (PURE, CHECKPOINTABLE, EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE)
EFFECTFUL = frozenset({EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE})

# Legal moves. INVALIDATED is reachable from everything not already invalidated: a newer
# input makes any older job of the same key obsolete, whatever it was doing.
_LEGAL: dict[str, frozenset[str]] = {
    QUEUED: frozenset({ADMITTED, RUNNING, WAITING_DEP, BLOCKED_AUTH, CANCELLED}),
    ADMITTED: frozenset({RUNNING, QUEUED, CANCELLED}),
    WAITING_DEP: frozenset({QUEUED, CANCELLED}),
    BLOCKED_AUTH: frozenset({QUEUED, CANCELLED}),
    RUNNING: frozenset({SUCCEEDED, FAILED, CANCELLED, OUTCOME_UNKNOWN, QUEUED}),
    FAILED: frozenset({QUEUED}),            # retry, only when retry_allowed()
    OUTCOME_UNKNOWN: frozenset({QUEUED}),   # retry, only when retry_allowed()
    SUCCEEDED: frozenset(),
    CANCELLED: frozenset(),
    INVALIDATED: frozenset(),
}


class DurableJobError(Exception):
    """A refused operation. Never downgraded to a warning."""


class IllegalTransition(DurableJobError):
    pass


class StaleFence(DurableJobError):
    """The attempt's fence was superseded (its lease was recovered and re-claimed)."""


class AckOrderError(DurableJobError):
    pass


_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS job (
    job_id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL, kind TEXT NOT NULL, idempotency_key TEXT NOT NULL,
    input_version TEXT NOT NULL, job_class TEXT NOT NULL,
    state TEXT NOT NULL, cancel_requested INTEGER NOT NULL DEFAULT 0,
    fence INTEGER NOT NULL DEFAULT 0, worker TEXT, lease_expires_at REAL,
    timeout_s REAL, payload TEXT NOT NULL DEFAULT '{}', depends_on TEXT NOT NULL DEFAULT '[]',
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL, updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS job_key ON job (mission_id, kind, idempotency_key);
CREATE INDEX IF NOT EXISTS job_state ON job (state);
CREATE TABLE IF NOT EXISTS current_input (
    mission_id TEXT NOT NULL, kind TEXT NOT NULL, idempotency_key TEXT NOT NULL,
    input_version TEXT NOT NULL, updated_at REAL NOT NULL,
    PRIMARY KEY (mission_id, kind, idempotency_key)
);
CREATE TABLE IF NOT EXISTS attempt (
    job_id TEXT NOT NULL, fence INTEGER NOT NULL, worker TEXT NOT NULL,
    pid INTEGER, proc_created REAL, cmdline_sha256 TEXT,
    started_at REAL NOT NULL, ended_at REAL, outcome TEXT, peak_rss_mb REAL,
    PRIMARY KEY (job_id, fence)
);
CREATE TABLE IF NOT EXISTS event (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL,
    from_state TEXT, to_state TEXT NOT NULL, fence INTEGER, actor TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '', at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS progress (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL, fence INTEGER NOT NULL,
    note TEXT NOT NULL, at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS result (
    result_id TEXT PRIMARY KEY, job_id TEXT NOT NULL, fence INTEGER NOT NULL,
    sha256 TEXT NOT NULL, body BLOB, manifest TEXT NOT NULL DEFAULT '{}',
    input_version TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TRIGGER IF NOT EXISTS result_no_update BEFORE UPDATE ON result
    BEGIN SELECT RAISE(ABORT, 'result rows are immutable'); END;
CREATE TRIGGER IF NOT EXISTS result_no_delete BEFORE DELETE ON result
    BEGIN SELECT RAISE(ABORT, 'result rows are immutable'); END;
CREATE TABLE IF NOT EXISTS advice (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL, cls TEXT NOT NULL,
    cmd_sha256 TEXT NOT NULL, modality TEXT NOT NULL, rule TEXT NOT NULL,
    already_background INTEGER NOT NULL, expected_s REAL, expected_source TEXT
);
CREATE TABLE IF NOT EXISTS ack (
    result_id TEXT NOT NULL, consumer_id TEXT NOT NULL, kind TEXT NOT NULL,
    at REAL NOT NULL, PRIMARY KEY (result_id, consumer_id, kind)
);
CREATE TABLE IF NOT EXISTS prior_sample (
    sample_key TEXT PRIMARY KEY, kind TEXT NOT NULL, source_kind TEXT NOT NULL, source_id TEXT NOT NULL,
    cls TEXT NOT NULL, cmd_sha256 TEXT, value REAL NOT NULL, at REAL NOT NULL, mined_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS prior_version (
    version INTEGER PRIMARY KEY, created_at REAL NOT NULL, active INTEGER NOT NULL DEFAULT 0,
    estimator TEXT NOT NULL, window_days REAL, build_info TEXT NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS prior_one_active ON prior_version (active) WHERE active = 1;
CREATE TABLE IF NOT EXISTS prior (
    version INTEGER NOT NULL, cls TEXT NOT NULL, kind TEXT NOT NULL, value REAL, n INTEGER NOT NULL,
    statistic TEXT NOT NULL, train_from REAL, train_to REAL, verdict TEXT NOT NULL, provenance TEXT NOT NULL,
    created_at REAL NOT NULL, PRIMARY KEY (version, cls, kind)
);
CREATE TABLE IF NOT EXISTS prior_version_sample (
    version INTEGER NOT NULL, sample_key TEXT NOT NULL, PRIMARY KEY (version, sample_key)
);
CREATE TABLE IF NOT EXISTS prior_activation (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL, version INTEGER NOT NULL, prev_active INTEGER,
    actor TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS prior_no_update BEFORE UPDATE ON prior
    BEGIN SELECT RAISE(ABORT, 'prior rows are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_no_delete BEFORE DELETE ON prior
    BEGIN SELECT RAISE(ABORT, 'prior rows are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_sample_no_update BEFORE UPDATE ON prior_sample
    BEGIN SELECT RAISE(ABORT, 'prior samples are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_sample_no_delete BEFORE DELETE ON prior_sample
    BEGIN SELECT RAISE(ABORT, 'prior samples are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_link_no_update BEFORE UPDATE ON prior_version_sample
    BEGIN SELECT RAISE(ABORT, 'prior version-sample links are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_link_no_delete BEFORE DELETE ON prior_version_sample
    BEGIN SELECT RAISE(ABORT, 'prior version-sample links are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_version_frozen
    BEFORE UPDATE OF version, created_at, estimator, window_days, build_info ON prior_version
    BEGIN SELECT RAISE(ABORT, 'prior versions are immutable except the active flag'); END;
CREATE TRIGGER IF NOT EXISTS prior_version_no_delete BEFORE DELETE ON prior_version
    BEGIN SELECT RAISE(ABORT, 'prior versions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_activation_no_update BEFORE UPDATE ON prior_activation
    BEGIN SELECT RAISE(ABORT, 'prior activation log is immutable'); END;
CREATE TRIGGER IF NOT EXISTS prior_activation_no_delete BEFORE DELETE ON prior_activation
    BEGIN SELECT RAISE(ABORT, 'prior activation log is immutable'); END;
"""


def job_id_for(mission_id: str, kind: str, idempotency_key: str, input_version: str) -> str:
    raw = "\x1f".join((mission_id, kind, idempotency_key, input_version))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def default_db_path() -> Path:
    env = os.environ.get(DEFAULT_DB_ENV)
    if env:
        return Path(env)
    return Path.home() / ".claude" / "state" / "durable_jobs.sqlite3"


def retry_allowed(job_class: str, state: str) -> bool:
    """Declared retry semantics. effectful-unsafe in OUTCOME_UNKNOWN goes to reconciliation
    or the Owner; it is never retried automatically."""
    if state == FAILED:
        return True
    if state == OUTCOME_UNKNOWN:
        return job_class != EFFECTFUL_UNSAFE or not _UNSAFE_NO_AUTO_RETRY
    return False


class DurableJobStore:
    def __init__(self, path=None, *, clock=time.time, busy_timeout_s: float = 30):
        self.path = Path(path) if path else default_db_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self.con = sqlite3.connect(str(self.path), isolation_level=None, timeout=busy_timeout_s)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.execute("PRAGMA synchronous=FULL")
        self.con.executescript(_SCHEMA)
        # W6 D5 additive migration: a store created before peak_rss_mb existed gains the column (old rows NULL)
        if "peak_rss_mb" not in {r["name"] for r in self.con.execute("PRAGMA table_info(attempt)")}:
            self.con.execute("ALTER TABLE attempt ADD COLUMN peak_rss_mb REAL")
        self.con.execute("INSERT OR IGNORE INTO meta (k, v) VALUES ('schema', ?)", (SCHEMA_VERSION,))

    def close(self) -> None:
        self.con.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        self.con.execute("BEGIN IMMEDIATE")
        try:
            yield self.con
        except BaseException:
            self.con.execute("ROLLBACK")
            raise
        self.con.execute("COMMIT")

    # -- reads -------------------------------------------------------------------------
    def get(self, job_id: str) -> dict | None:
        row = self.con.execute("SELECT * FROM job WHERE job_id=?", (job_id,)).fetchone()
        return _job_dict(row) if row else None

    def list(self, *, mission_id: str | None = None, states=None) -> list[dict]:
        sql, args = "SELECT * FROM job WHERE 1=1", []
        if mission_id:
            sql += " AND mission_id=?"
            args.append(mission_id)
        if states:
            sql += f" AND state IN ({','.join('?' * len(states))})"
            args.extend(states)
        return [_job_dict(r) for r in self.con.execute(sql + " ORDER BY created_at, job_id", args)]

    def events(self, job_id: str) -> list[dict]:
        return [dict(r) for r in self.con.execute("SELECT * FROM event WHERE job_id=? ORDER BY seq", (job_id,))]

    def attempts(self, job_id: str) -> list[dict]:
        return [dict(r) for r in self.con.execute("SELECT * FROM attempt WHERE job_id=? ORDER BY fence", (job_id,))]

    def results(self, job_id: str) -> list[dict]:
        rows = self.con.execute("SELECT result_id FROM result WHERE job_id=? ORDER BY created_at", (job_id,))
        return [self.result(r["result_id"]) for r in rows]

    def result(self, result_id: str) -> dict | None:
        r = self.con.execute(
            "SELECT r.*, j.mission_id, j.kind, j.idempotency_key, j.state AS job_state FROM result r"
            " JOIN job j USING (job_id) "
            "WHERE r.result_id=?", (result_id,)).fetchone()
        if r is None:
            return None
        d = {k: r[k] for k in ("result_id", "job_id", "fence", "sha256", "input_version", "created_at")}
        d["manifest"] = json.loads(r["manifest"])
        d["status"] = self._result_status(r)
        return d

    def _result_status(self, r) -> str:
        """CORRUPT when the stored body no longer hashes to its sha256 (W7 fault 7: a torn page bypasses the
        immutability triggers). A CORRUPT result is never current. Checked before the input-version early return,
        so the MUT-INPUT-VERSION drill cannot hide a corrupt body."""
        if _VERIFY_BODY_SHA and "body" in r.keys() and r["body"] is not None \
                and hashlib.sha256(_as_bytes(r["body"])).hexdigest() != r["sha256"]:
            return "CORRUPT"
        if not _CHECK_INPUT_VERSION:
            return "CURRENT"
        if "job_state" in r.keys() and r["job_state"] == INVALIDATED:
            return "INVALIDATED"  # W4 B4: invalidated through its dependency closure
        cur = self.con.execute(
            "SELECT input_version FROM current_input WHERE mission_id=? AND kind=? AND idempotency_key=?",
            (r["mission_id"], r["kind"], r["idempotency_key"])).fetchone()
        return "CURRENT" if cur is not None and cur["input_version"] == r["input_version"] else "INVALIDATED"

    def result_body(self, result_id: str) -> bytes | None:
        r = self.con.execute("SELECT body FROM result WHERE result_id=?", (result_id,)).fetchone()
        return None if r is None else r["body"]

    def verify_result(self, result_id: str, base=None) -> dict:
        """W7 fault 7: does the stored result still match what was recorded? sha_ok compares sha256(body) with the
        row (always computed). manifest_ok, while _VERIFY_MANIFEST is on: a manifest `local_sha256` must equal the
        row sha256, and each `artifacts` entry {path, sha256} must name a file (relative paths resolve against
        `base`, or the cwd) whose sha256 matches; a missing file is a mismatch. Reasons name the failing check,
        never the body."""
        r = self.con.execute("SELECT sha256, body, manifest FROM result WHERE result_id=?", (result_id,)).fetchone()
        if r is None:
            raise DurableJobError(f"no result {result_id}")
        reasons: list[str] = []
        sha_ok = hashlib.sha256(_as_bytes(r["body"])).hexdigest() == r["sha256"]
        if not sha_ok:
            reasons.append("body sha256 does not match the recorded sha256")
        manifest_ok = True
        if _VERIFY_MANIFEST:
            try:
                man = json.loads(r["manifest"] or "{}")
            except ValueError:
                man = None
            if not isinstance(man, dict):
                manifest_ok = False
                reasons.append("manifest is not a JSON object")
                man = {}
            local = man.get("local_sha256")
            if local is not None and local != r["sha256"]:
                manifest_ok = False
                reasons.append("manifest local_sha256 disagrees with the result sha256")
            arts = man.get("artifacts") or []
            if not isinstance(arts, list):
                manifest_ok = False
                reasons.append("manifest artifacts is not a list")
                arts = []
            root = Path(base) if base is not None else Path.cwd()
            for i, a in enumerate(arts):
                if not isinstance(a, dict) or not isinstance(a.get("path"), str) or not isinstance(a.get("sha256"), str):
                    manifest_ok = False
                    reasons.append(f"artifact {i} is not {{path, sha256}}")
                    continue
                p = Path(a["path"])
                p = p if p.is_absolute() else root / p
                try:
                    got = hashlib.sha256(p.read_bytes()).hexdigest()
                except OSError:
                    manifest_ok = False
                    reasons.append(f"artifact {i} is missing")
                    continue
                if got != a["sha256"]:
                    manifest_ok = False
                    reasons.append(f"artifact {i} sha256 mismatch")
        return {"result_id": result_id, "ok": sha_ok and manifest_ok, "sha_ok": sha_ok, "manifest_ok": manifest_ok,
                "reasons": reasons}

    def current_result(self, mission_id: str, kind: str, idempotency_key: str) -> dict | None:
        """The newest result for the key that is still current; None when every result is stale.
        A CORRUPT result is never current, so it is never returned here (nor by unconsumed)."""
        rows = self.con.execute(
            "SELECT r.result_id FROM result r JOIN job j USING (job_id) "
            "WHERE j.mission_id=? AND j.kind=? AND j.idempotency_key=? ORDER BY r.created_at DESC",
            (mission_id, kind, idempotency_key))
        for row in rows:
            d = self.result(row["result_id"])
            if d and d["status"] == "CURRENT":
                return d
        return None

    # -- enqueue / identity --------------------------------------------------------------
    def enqueue(self, mission_id: str, kind: str, idempotency_key: str, input_version: str,
                job_class: str = PURE, *, payload: dict | None = None, depends_on=(),
                timeout_s: float | None = None, actor: str = "enqueue") -> tuple[str, bool]:
        """Returns (job_id, created). A repeat call returns the existing job, created=False.
        A new input_version for an existing key invalidates every older job of that key."""
        if job_class not in JOB_CLASSES:
            raise DurableJobError(f"unknown job class {job_class!r}")
        jid = job_id_for(mission_id, kind, idempotency_key, input_version)
        if not _DEDUPE_ENQUEUE:  # the mutant (tests only): a nonce in the id, so a repeat call runs the work twice
            jid = hashlib.sha256((jid + os.urandom(8).hex()).encode("utf-8")).hexdigest()[:32]
        deps = [str(d) for d in depends_on]
        now = self.clock()
        with self._tx() as con:
            if con.execute("SELECT 1 FROM job WHERE job_id=?", (jid,)).fetchone():
                return jid, False
            if _CHECK_CYCLES:
                self._refuse_cycle(con, jid, deps)
            state, why = self._initial_state(con, deps)
            con.execute(
                "INSERT INTO job (job_id, mission_id, kind, idempotency_key, input_version, job_class, state,"
                " cancel_requested, timeout_s, payload, depends_on, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (jid, mission_id, kind, idempotency_key, input_version, job_class, state,
                 1 if state in (CANCELLED, INVALIDATED) else 0, timeout_s,
                 json.dumps(payload or {}), json.dumps(deps), now, now))
            self._event(con, jid, None, state, None, actor, "enqueued" + (f"; {why}" if why else ""))
            con.execute(
                "INSERT INTO current_input (mission_id, kind, idempotency_key, input_version, updated_at)"
                " VALUES (?,?,?,?,?) ON CONFLICT (mission_id, kind, idempotency_key)"
                " DO UPDATE SET input_version=excluded.input_version, updated_at=excluded.updated_at",
                (mission_id, kind, idempotency_key, input_version, now))
            stale = con.execute(
                "SELECT job_id, state FROM job WHERE mission_id=? AND kind=? AND idempotency_key=?"
                " AND job_id<>? AND state<>?", (mission_id, kind, idempotency_key, jid, INVALIDATED)).fetchall()
            for s in stale:
                con.execute("UPDATE job SET state=?, cancel_requested=1, updated_at=? WHERE job_id=?",
                            (INVALIDATED, now, s["job_id"]))
                self._event(con, s["job_id"], s["state"], INVALIDATED, None, actor,
                            f"input_version superseded by {input_version}")
            if _INVALIDATE_CLOSURE:
                self._invalidate_closure(con, [s["job_id"] for s in stale], jid, input_version, actor)
            if state == CANCELLED:
                self._cascade_cancel(con, jid, actor)
        return jid, True

    # -- dependency DAG (W4, 05-CONTEXT B1-B3) -------------------------------------------
    @staticmethod
    def _deps(row) -> list[str]:
        try:
            return [str(d) for d in json.loads(row["depends_on"] or "[]")]
        except ValueError:
            return []

    def _dependents(self, con, job_id: str) -> list:
        """Jobs whose depends_on names job_id: LIKE prefilter, confirmed by JSON decode."""
        rows = con.execute("SELECT * FROM job WHERE depends_on LIKE ?", (f'%"{job_id}"%',)).fetchall()
        return [r for r in rows if job_id in self._deps(r)]

    def _refuse_cycle(self, con, jid: str, deps: list[str]) -> None:
        if jid in deps:
            raise DurableJobError(f"dependency cycle: {jid} depends on itself")
        stack = [(d, [jid, d]) for d in deps]
        seen: set[str] = set()
        while stack:
            node, path = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            row = con.execute("SELECT depends_on FROM job WHERE job_id=?", (node,)).fetchone()
            for nxt in (self._deps(row) if row else []):
                if nxt == jid:
                    raise DurableJobError("dependency cycle: " + " -> ".join(path + [jid]))
                stack.append((nxt, path + [nxt]))

    @staticmethod
    def _initial_state(con, deps: list[str]) -> tuple[str, str]:
        if not deps:
            return QUEUED, ""
        states = {}
        for d in deps:
            row = con.execute("SELECT state FROM job WHERE job_id=?", (d,)).fetchone()
            states[d] = row["state"] if row else None
        for d, s in states.items():
            if s == CANCELLED:
                return CANCELLED, f"dependency {d} cancelled"
        for d, s in states.items():
            if s == INVALIDATED:
                return INVALIDATED, f"dependency {d} invalidated"
        waiting = [d for d, s in states.items() if s != SUCCEEDED]
        if waiting:
            return WAITING_DEP, "waiting on " + ", ".join(f"{d}={states[d] or 'MISSING'}" for d in waiting)
        return QUEUED, "all dependencies succeeded"

    def _unlock_dependents(self, con, job_id: str, actor: str) -> None:
        for dep_row in self._dependents(con, job_id):
            if dep_row["state"] != WAITING_DEP:
                continue
            others = [con.execute("SELECT state FROM job WHERE job_id=?", (d,)).fetchone() for d in self._deps(dep_row)]
            if all(o is not None and o["state"] == SUCCEEDED for o in others):
                con.execute("UPDATE job SET state=?, updated_at=? WHERE job_id=?", (QUEUED, self.clock(), dep_row["job_id"]))
                self._event(con, dep_row["job_id"], WAITING_DEP, QUEUED, None, actor,
                            f"dependency {job_id} succeeded; all dependencies met")

    def _cascade_cancel(self, con, root: str, actor: str) -> None:
        if not _CASCADE_CANCEL:
            return  # the mutant (tests only): a cancelled dependency leaves its dependents waiting
        queue = [root]
        while queue:
            cur = queue.pop(0)
            for dep_row in self._dependents(con, cur):
                if dep_row["state"] != WAITING_DEP:
                    continue
                con.execute("UPDATE job SET state=?, cancel_requested=1, updated_at=? WHERE job_id=?",
                            (CANCELLED, self.clock(), dep_row["job_id"]))
                self._event(con, dep_row["job_id"], WAITING_DEP, CANCELLED, None, actor, f"dependency {cur} cancelled")
                queue.append(dep_row["job_id"])

    def _invalidate_closure(self, con, roots: list[str], new_jid: str, input_version: str, actor: str) -> None:
        queue = [(r, r) for r in roots]
        while queue:
            cur, root = queue.pop(0)
            for dep_row in self._dependents(con, cur):
                if dep_row["job_id"] == new_jid or dep_row["state"] == INVALIDATED:
                    continue
                con.execute("UPDATE job SET state=?, cancel_requested=1, updated_at=? WHERE job_id=?",
                            (INVALIDATED, self.clock(), dep_row["job_id"]))
                self._event(con, dep_row["job_id"], dep_row["state"], INVALIDATED, None, actor,
                            f"dependency {root} superseded by {input_version}")
                queue.append((dep_row["job_id"], root))

    def blocking_deps(self, job_id: str) -> list[dict]:
        """Each dependency that is not SUCCEEDED, with its state (MISSING for an id not enqueued yet)."""
        row = self.con.execute("SELECT depends_on FROM job WHERE job_id=?", (job_id,)).fetchone()
        out = []
        for d in (self._deps(row) if row else []):
            r = self.con.execute("SELECT state FROM job WHERE job_id=?", (d,)).fetchone()
            if r is None or r["state"] != SUCCEEDED:
                out.append({"job_id": d, "state": r["state"] if r else "MISSING"})
        return out

    def phase_timings(self, job_id: str) -> dict:
        """Seconds spent per phase, derived from the event table (05-CONTEXT C3). Each interval between
        two events belongs to the state the first one entered. An interval that starts at a `lease expired`
        event and runs until the next RUNNING is recovery, not queueing. A non-terminal job's open interval
        runs to now. A phase the job never entered is None, never 0."""
        events = self.events(job_id)
        job = self.get(job_id)
        out: dict = {"dep_wait_s": None, "queue_s": None, "run_s": None, "recovery_s": None}
        if job is None:
            return out
        recovering = False
        for i, e in enumerate(events):
            if e["reason"] == "lease expired":
                recovering = True
            elif e["to_state"] == RUNNING:
                recovering = False
            if i + 1 < len(events):
                end = events[i + 1]["at"]
            elif job["state"] not in TERMINAL:
                end = self.clock()
            else:
                continue
            state = e["to_state"]
            if recovering and state in (QUEUED, ADMITTED, OUTCOME_UNKNOWN):
                key = "recovery_s"
            else:
                key = {WAITING_DEP: "dep_wait_s", QUEUED: "queue_s", ADMITTED: "queue_s",
                       RUNNING: "run_s"}.get(state)
            if key is not None:
                out[key] = round((out[key] or 0.0) + max(0.0, float(end) - float(e["at"])), 3)
        return out

    # -- router advice (W4 D2): what the PreToolUse hook advised, never the command text --------
    def record_advice(self, *, cls: str, cmd_sha256: str, modality: str, rule: str, already_background: bool,
                      expected_s=None, expected_source=None) -> int:
        with self._tx() as con:
            cur = con.execute(
                "INSERT INTO advice (at, cls, cmd_sha256, modality, rule, already_background, expected_s,"
                " expected_source) VALUES (?,?,?,?,?,?,?,?)",
                (self.clock(), cls, cmd_sha256, modality, rule, 1 if already_background else 0, expected_s,
                 expected_source))
            return int(cur.lastrowid)

    def advice_rows(self, limit: int = 50) -> list[dict]:
        return [dict(r) for r in self.con.execute("SELECT * FROM advice ORDER BY seq DESC LIMIT ?", (limit,))]

    # -- W6 priors (07-02 D2): immutable samples and versions, exactly one active version ---------------------
    _SAMPLE_COLS = ("sample_key", "kind", "source_kind", "source_id", "cls", "cmd_sha256", "value", "at")

    def insert_prior_samples(self, rows) -> int:
        """INSERT OR IGNORE: re-mining the same call or attempt is idempotent. Returns the inserted count."""
        now, n = self.clock(), 0
        with self._tx() as con:
            for r in rows:
                cur = con.execute(
                    "INSERT OR IGNORE INTO prior_sample (sample_key, kind, source_kind, source_id, cls, cmd_sha256,"
                    " value, at, mined_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    tuple(r[c] for c in self._SAMPLE_COLS) + (now,))
                n += cur.rowcount
        return n

    def prior_samples(self, kind: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM prior_sample", ()
        if kind is not None:
            sql, args = sql + " WHERE kind=?", (kind,)
        return [dict(r) for r in self.con.execute(sql + " ORDER BY at, sample_key", args)]

    def _active_version(self, con) -> int | None:
        row = con.execute("SELECT version FROM prior_version WHERE active=1").fetchone()
        return int(row["version"]) if row else None

    def write_prior_version(self, *, estimator: str, window_days, build_info: dict, rows, sample_keys) -> int:
        """ONE transaction: a new version with its prior rows and sample links becomes the one active version."""
        now = self.clock()
        with self._tx() as con:
            prev = self._active_version(con)
            version = int(con.execute("SELECT COALESCE(MAX(version), 0) + 1 FROM prior_version").fetchone()[0])
            con.execute("UPDATE prior_version SET active=0 WHERE active=1")
            con.execute("INSERT INTO prior_version (version, created_at, active, estimator, window_days, build_info)"
                        " VALUES (?,?,1,?,?,?)",
                        (version, now, estimator, window_days, json.dumps(build_info, sort_keys=True, default=str)))
            for r in rows:
                con.execute("INSERT INTO prior (version, cls, kind, value, n, statistic, train_from, train_to, verdict,"
                            " provenance, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (version, r["cls"], r["kind"], r["value"], r["n"], r["statistic"], r.get("train_from"),
                             r.get("train_to"), r["verdict"], json.dumps(r["provenance"], sort_keys=True), now))
            con.executemany("INSERT INTO prior_version_sample (version, sample_key) VALUES (?,?)",
                            [(version, k) for k in sorted(set(sample_keys))])
            con.execute("INSERT INTO prior_activation (at, version, prev_active, actor) VALUES (?,?,?,'build')",
                        (now, version, prev))
        return version

    def active_prior(self, cls: str, kind: str, *, verdicts=("BETTER",)) -> dict | None:
        sql = ("SELECT p.version, p.value, p.n, p.verdict FROM prior p JOIN prior_version v USING (version)"
               " WHERE v.active=1 AND p.cls=? AND p.kind=?")
        args: tuple = (cls, kind)
        if verdicts is not None:
            sql += " AND p.verdict IN (%s)" % ",".join("?" * len(verdicts))
            args += tuple(verdicts)
        row = self.con.execute(sql, args).fetchone()
        return dict(row) if row else None

    def prior_versions(self) -> list[dict]:
        out = []
        for r in self.con.execute("SELECT * FROM prior_version ORDER BY version"):
            d = dict(r)
            d["build_info"] = json.loads(d["build_info"] or "{}")
            out.append(d)
        return out

    def prior_rows(self, version: int) -> list[dict]:
        out = []
        for r in self.con.execute("SELECT * FROM prior WHERE version=? ORDER BY kind, cls", (version,)):
            d = dict(r)
            d["provenance"] = json.loads(d["provenance"] or "{}")
            out.append(d)
        return out

    def version_samples(self, version: int) -> list[dict]:
        return [dict(r) for r in self.con.execute(
            "SELECT s.* FROM prior_sample s JOIN prior_version_sample l USING (sample_key) WHERE l.version=?"
            " ORDER BY s.at, s.sample_key", (version,))]

    def rollback_prior(self) -> dict:
        """Re-activate the version that was active before the current one (the activation log, not "the
        largest lower number": a version already rolled back is never revived). ONE transaction."""
        with self._tx() as con:
            cur = self._active_version(con)
            if cur is None:
                raise DurableJobError("no active prior version; nothing to roll back")
            row = con.execute("SELECT prev_active FROM prior_activation WHERE version=? ORDER BY seq DESC LIMIT 1",
                              (cur,)).fetchone()
            prev = row["prev_active"] if row else None
            if prev is None:
                raise DurableJobError("no earlier prior version to roll back to; set CPP_DURABLE_JOB_PRIORS=off"
                                      " to route without priors")
            back = con.execute("SELECT prev_active FROM prior_activation WHERE version=? ORDER BY seq DESC LIMIT 1",
                               (prev,)).fetchone()
            con.execute("UPDATE prior_version SET active=0 WHERE active=1")
            con.execute("UPDATE prior_version SET active=1 WHERE version=?", (prev,))
            con.execute("INSERT INTO prior_activation (at, version, prev_active, actor) VALUES (?,?,?,'rollback')",
                        (self.clock(), prev, back["prev_active"] if back else None))
        return {"from": cur, "to": int(prev)}

    def note(self, job_id: str, actor: str, reason: str) -> None:
        """A same-state event: something was decided about the job without moving it (e.g. an admission refusal)."""
        with self._tx() as con:
            job = self._job(con, job_id)
            self._event(con, job_id, job["state"], job["state"], None, actor, reason)

    # -- unfenced lifecycle (no attempt holds the job) -----------------------------------
    def transition(self, job_id: str, target: str, *, actor: str, reason: str = "") -> None:
        """Moves that need no attempt fence: admission, waits, retries, cancellation of a job
        that is not running. A RUNNING job only moves through the fenced verbs below."""
        with self._tx() as con:
            job = self._job(con, job_id)
            if job["state"] == RUNNING and target != INVALIDATED:
                raise IllegalTransition(f"{job_id}: RUNNING moves only through a fenced attempt verb")
            self._check_legal(job, target)
            if target == QUEUED and job["state"] in (FAILED, OUTCOME_UNKNOWN) \
                    and not retry_allowed(job["job_class"], job["state"]):
                raise IllegalTransition(f"{job_id}: {job['job_class']} in {job['state']} is not retried automatically")
            con.execute("UPDATE job SET state=?, updated_at=? WHERE job_id=?", (target, self.clock(), job_id))
            self._event(con, job_id, job["state"], target, None, actor, reason)
            if target == CANCELLED:
                self._cascade_cancel(con, job_id, actor)

    def request_cancel(self, job_id: str, *, actor: str, reason: str = "") -> str:
        """cancel_requested is a fact, not a state. A job that is not running is cancelled now;
        a running one is only flagged, and becomes CANCELLED when its attempt confirms."""
        with self._tx() as con:
            job = self._job(con, job_id)
            con.execute("UPDATE job SET cancel_requested=1, updated_at=? WHERE job_id=?", (self.clock(), job_id))
            pre_run = job["state"] in (QUEUED, ADMITTED, WAITING_DEP, BLOCKED_AUTH)
            if pre_run or (not _CANCEL_PRE_RUN_ONLY and job["state"] != CANCELLED):  # the mutant rewrites a terminal
                con.execute("UPDATE job SET state=? WHERE job_id=?", (CANCELLED, job_id))
                self._event(con, job_id, job["state"], CANCELLED, None, actor, reason or "cancelled before start")
                self._cascade_cancel(con, job_id, actor)
                return CANCELLED
            self._event(con, job_id, job["state"], job["state"], job["fence"], actor,
                        f"cancel requested: {reason}".strip())
            return job["state"]

    # -- claim and recovery --------------------------------------------------------------
    def claim(self, job_id: str, worker: str, *, lease_s: float = DEFAULT_LEASE_S) -> int:
        """QUEUED/ADMITTED -> RUNNING. Returns the new fence; every later mutation by this
        attempt must present it."""
        now = self.clock()
        with self._tx() as con:
            job = self._job(con, job_id)
            if job["state"] not in (QUEUED, ADMITTED) and _CLAIM_REQUIRES_CLAIMABLE:
                raise IllegalTransition(f"{job_id}: cannot claim from {job['state']}")
            if job["cancel_requested"]:
                raise IllegalTransition(f"{job_id}: cancel requested")
            fence = job["fence"] + 1
            con.execute("UPDATE job SET state=?, fence=?, worker=?, lease_expires_at=?, attempts=attempts+1,"
                        " updated_at=? WHERE job_id=? AND fence=?",
                        (RUNNING, fence, worker, now + lease_s, now, job_id, job["fence"]))
            con.execute("INSERT INTO attempt (job_id, fence, worker, started_at) VALUES (?,?,?,?)",
                        (job_id, fence, worker, now))
            self._event(con, job_id, job["state"], RUNNING, fence, worker, "claimed")
        return fence

    def recover_expired(self, *, actor: str = "recovery") -> list[tuple[str, str]]:
        """RUNNING jobs whose lease lapsed. pure/checkpointable go back to QUEUED (safe restart);
        an effectful job's effect may or may not have happened, so it lands OUTCOME_UNKNOWN."""
        if not _RECLAIM_EXPIRED:
            return []  # the mutant (tests only): a lapsed lease is never reclaimed
        now = self.clock()
        moved = []
        with self._tx() as con:
            rows = con.execute("SELECT * FROM job WHERE state=? AND lease_expires_at < ?", (RUNNING, now)).fetchall()
            for job in rows:
                target = OUTCOME_UNKNOWN if job["job_class"] in EFFECTFUL else QUEUED
                con.execute("UPDATE job SET state=?, worker=NULL, lease_expires_at=NULL, updated_at=?"
                            " WHERE job_id=? AND fence=?", (target, now, job["job_id"], job["fence"]))
                con.execute("UPDATE attempt SET ended_at=?, outcome=? WHERE job_id=? AND fence=?",
                            (now, "lease_expired", job["job_id"], job["fence"]))
                self._event(con, job["job_id"], RUNNING, target, job["fence"], actor, "lease expired")
                moved.append((job["job_id"], target))
        return moved

    # -- fenced attempt verbs ------------------------------------------------------------
    def _fence_sql(self) -> str:
        return " AND fence=?" if _FENCE_CHECK else ""

    def _fence_args(self, fence: int) -> tuple:
        return (fence,) if _FENCE_CHECK else ()

    def _guarded_update(self, con, job_id: str, fence: int, set_sql: str, args: tuple) -> None:
        cur = con.execute(f"UPDATE job SET {set_sql} WHERE job_id=? AND state=?{self._fence_sql()}",
                          (*args, job_id, RUNNING, *self._fence_args(fence)))
        if cur.rowcount != 1:
            raise StaleFence(f"{job_id}: fence {fence} is not the running attempt")

    def record_process(self, job_id: str, fence: int, *, pid: int, proc_created: float | None,
                       cmdline_sha256: str | None) -> None:
        with self._tx() as con:
            self._guarded_update(con, job_id, fence, "updated_at=?", (self.clock(),))
            con.execute("UPDATE attempt SET pid=?, proc_created=?, cmdline_sha256=? WHERE job_id=? AND fence=?",
                        (pid, proc_created, cmdline_sha256, job_id, fence))

    def record_peak_rss(self, job_id: str, fence: int, mb) -> bool:
        """W6 D5: the attempt's measured peak RSS. Only a real number > 0 is written; None, a bool, NaN or <= 0
        writes nothing (absent is never 0). Fenced like record_process. Returns whether it wrote."""
        if not isinstance(mb, (int, float)) or isinstance(mb, bool) or mb != mb or mb <= 0:
            return False
        with self._tx() as con:
            self._guarded_update(con, job_id, fence, "updated_at=?", (self.clock(),))
            con.execute("UPDATE attempt SET peak_rss_mb=? WHERE job_id=? AND fence=?", (float(mb), job_id, fence))
        return True

    def active_resource_prior(self, verdicts=("SUFFICIENT",)) -> dict | None:
        """The active version's resource row with the LARGEST value among `verdicts` (the conservative global
        per_job_mb: one heavy class tightens admission for all, never loosens it)."""
        sql = ("SELECT p.version, p.cls, p.value, p.n FROM prior p JOIN prior_version v USING (version)"
               " WHERE v.active=1 AND p.kind='resource' AND p.value IS NOT NULL")
        args: tuple = ()
        if verdicts is not None:
            sql += " AND p.verdict IN (%s)" % ",".join("?" * len(verdicts))
            args = tuple(verdicts)
        row = self.con.execute(sql + " ORDER BY p.value DESC, p.cls LIMIT 1", args).fetchone()
        return dict(row) if row else None

    def heartbeat(self, job_id: str, fence: int, *, lease_s: float = DEFAULT_LEASE_S) -> None:
        now = self.clock()
        with self._tx() as con:
            self._guarded_update(con, job_id, fence, "lease_expires_at=?, updated_at=?", (now + lease_s, now))

    def progress(self, job_id: str, fence: int, note: str) -> None:
        with self._tx() as con:
            cur = con.execute(
                "INSERT INTO progress (job_id, fence, note, at) SELECT job_id, ?, ?, ? FROM job"
                f" WHERE job_id=? AND state=?{self._fence_sql()}",
                (fence, note, self.clock(), job_id, RUNNING, *self._fence_args(fence)))
            if cur.rowcount != 1:
                raise StaleFence(f"{job_id}: fence {fence} is not the running attempt")

    def put_result(self, job_id: str, fence: int, body, *, manifest: dict | None = None) -> str:
        """Immutable result row, written only by the running attempt. Returns result_id."""
        data = body.encode("utf-8") if isinstance(body, str) else bytes(body or b"")
        sha = hashlib.sha256(data).hexdigest()
        rid = hashlib.sha256(f"{job_id}\x1f{fence}\x1f{sha}".encode()).hexdigest()[:32]
        with self._tx() as con:
            if con.execute("SELECT 1 FROM result WHERE result_id=?", (rid,)).fetchone():
                return rid  # the same attempt reporting the same bytes twice is one result
            cur = con.execute(
                "INSERT INTO result (result_id, job_id, fence, sha256, body, manifest, input_version, created_at)"
                " SELECT ?, job_id, ?, ?, ?, ?, input_version, ? FROM job"
                f" WHERE job_id=? AND state=?{self._fence_sql()}",
                (rid, fence, sha, data, json.dumps(manifest or {}), self.clock(), job_id, RUNNING,
                 *self._fence_args(fence)))
            if cur.rowcount != 1:
                raise StaleFence(f"{job_id}: fence {fence} is not the running attempt")
        return rid

    def finish(self, job_id: str, fence: int, target: str, *, reason: str = "") -> None:
        """RUNNING -> SUCCEEDED / FAILED / OUTCOME_UNKNOWN / CANCELLED, by the running attempt only.
        CANCELLED requires that cancellation was requested."""
        if target not in (SUCCEEDED, FAILED, OUTCOME_UNKNOWN, CANCELLED):
            raise IllegalTransition(f"finish cannot target {target}")
        with self._tx() as con:
            job = self._job(con, job_id)
            if target == CANCELLED and not job["cancel_requested"]:
                raise IllegalTransition(f"{job_id}: CANCELLED without a cancel request")
            now = self.clock()
            self._guarded_update(con, job_id, fence, "state=?, worker=NULL, lease_expires_at=NULL, updated_at=?",
                                 (target, now))
            con.execute("UPDATE attempt SET ended_at=?, outcome=? WHERE job_id=? AND fence=?",
                        (now, target, job_id, fence))
            self._event(con, job_id, RUNNING, target, fence, job["worker"] or "attempt", reason)
            if target == SUCCEEDED:
                self._unlock_dependents(con, job_id, job["worker"] or "attempt")
            elif target == CANCELLED:
                self._cascade_cancel(con, job_id, job["worker"] or "attempt")

    def timeout(self, job_id: str, fence: int, *, reason: str = "timeout") -> str:
        """A timed-out effectful attempt is OUTCOME_UNKNOWN, never FAILED."""
        job = self.get(job_id)
        if job is None:
            raise DurableJobError(f"no job {job_id}")
        target = OUTCOME_UNKNOWN if job["job_class"] in EFFECTFUL and _EFFECTFUL_TIMEOUT_UNKNOWN else FAILED
        self.finish(job_id, fence, target, reason=reason)
        return target

    # -- acks ----------------------------------------------------------------------------
    def ack(self, result_id: str, consumer_id: str, kind: str) -> None:
        if kind not in ("delivered", "consumed"):
            raise DurableJobError(f"unknown ack kind {kind!r}")
        with self._tx() as con:
            if not con.execute("SELECT 1 FROM result WHERE result_id=?", (result_id,)).fetchone():
                raise DurableJobError(f"no result {result_id}")
            if kind == "consumed" and _REQUIRE_DELIVERED_BEFORE_CONSUMED and not con.execute(
                    "SELECT 1 FROM ack WHERE result_id=? AND consumer_id=? AND kind='delivered'",
                    (result_id, consumer_id)).fetchone():
                raise AckOrderError(f"{result_id}: consumed by {consumer_id!r} before it was delivered")
            con.execute("INSERT OR IGNORE INTO ack (result_id, consumer_id, kind, at) VALUES (?,?,?,?)",
                        (result_id, consumer_id, kind, self.clock()))

    def acks(self, result_id: str) -> list[dict]:
        return [dict(r) for r in self.con.execute(
            "SELECT consumer_id, kind, at FROM ack WHERE result_id=? ORDER BY at, rowid", (result_id,))]

    def unconsumed(self, consumer_id: str, *, mission_id: str | None = None) -> list[dict]:
        """Current results this consumer has not consumed (delivered or not)."""
        per_consumer = " AND a.consumer_id=?" if _ACKS_PER_CONSUMER else ""  # the mutant: any consumer's ack counts
        sql = ("SELECT r.result_id FROM result r JOIN job j USING (job_id) WHERE NOT EXISTS ("
               f" SELECT 1 FROM ack a WHERE a.result_id=r.result_id{per_consumer} AND a.kind='consumed')")
        args: list = [consumer_id] if _ACKS_PER_CONSUMER else []
        if mission_id:
            sql += " AND j.mission_id=?"
            args.append(mission_id)
        out = []
        for row in self.con.execute(sql + " ORDER BY r.created_at", args):
            d = self.result(row["result_id"])
            if d and d["status"] == "CURRENT":
                d["delivered"] = bool(self.con.execute(
                    "SELECT 1 FROM ack WHERE result_id=? AND consumer_id=? AND kind='delivered'",
                    (d["result_id"], consumer_id)).fetchone())
                out.append(d)
        return out

    # -- internals -----------------------------------------------------------------------
    def _job(self, con, job_id: str):
        row = con.execute("SELECT * FROM job WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise DurableJobError(f"no job {job_id}")
        return row

    @staticmethod
    def _check_legal(job, target: str) -> None:
        if target not in STATES:
            raise IllegalTransition(f"unknown state {target!r}")
        if target == INVALIDATED and job["state"] != INVALIDATED:
            return
        if target not in _LEGAL[job["state"]]:
            raise IllegalTransition(f"{job['job_id']}: {job['state']} -> {target} is not a legal move")

    def _event(self, con, job_id, from_state, to_state, fence, actor, reason) -> None:
        con.execute("INSERT INTO event (job_id, from_state, to_state, fence, actor, reason, at)"
                    " VALUES (?,?,?,?,?,?,?)", (job_id, from_state, to_state, fence, actor, reason, self.clock()))


def _as_bytes(body) -> bytes:
    """A stored body as bytes (a BLOB comes back as bytes; a TEXT value, e.g. written by a raw tool, as str)."""
    if body is None:
        return b""
    return body.encode("utf-8") if isinstance(body, str) else bytes(body)


def _job_dict(row) -> dict:
    d = dict(row)
    d["payload"] = json.loads(d["payload"])
    d["depends_on"] = json.loads(d["depends_on"])
    d["cancel_requested"] = bool(d["cancel_requested"])
    d["retry_allowed"] = retry_allowed(d["job_class"], d["state"])
    return d
