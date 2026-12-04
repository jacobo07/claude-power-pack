"""UWRE evidence store: run directory, content-addressed assets, append-only ledger, resumable stages.

Layout of one run:  <root>/<run_id>/{run.json, ledger.jsonl, dna.json, assets/<sha256>}
Every write is tmp + os.replace (atomic); a crash leaves the previous file intact. UWRE-21/23/25/32.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

DEFAULT_ROOT = Path(os.environ.get("UWRE_RUNS", str(Path.home() / ".uwre" / "runs")))
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp-%d" % os.getpid())
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


class StageFailed(Exception):
    pass


class Run:
    def __init__(self, run_id: str, root=None):
        if not _ID.match(run_id):
            raise ValueError("bad run_id %r" % run_id)
        self.id = run_id
        self.dir = Path(root or DEFAULT_ROOT) / run_id
        self.ledger_path = self.dir / "ledger.jsonl"
        self.meta_path = self.dir / "run.json"

    # -- lifecycle
    @classmethod
    def create(cls, run_id: str, source: dict, root=None) -> "Run":
        r = cls(run_id, root)
        if r.meta_path.exists():
            raise FileExistsError("run %s already exists; use resume" % run_id)
        (r.dir / "assets").mkdir(parents=True, exist_ok=True)
        _atomic_write(r.meta_path, json.dumps({"run_id": run_id, "source": source, "created": _now()}, indent=1).encode())
        r._log("run", "created", {"source": source})
        return r

    @classmethod
    def open(cls, run_id: str, root=None) -> "Run":
        r = cls(run_id, root)
        if not r.meta_path.exists():
            raise FileNotFoundError("no run %s under %s" % (run_id, r.dir.parent))
        return r

    def meta(self) -> dict:
        return json.loads(self.meta_path.read_text(encoding="utf-8"))

    # -- ledger (append-only; one line per event, O_APPEND so a crash can lose only the last line)
    def _log(self, stage: str, event: str, extra: dict | None = None) -> None:
        rec = {"at": _now(), "stage": stage, "event": event, **(extra or {})}
        line = (json.dumps(rec, sort_keys=True) + "\n").encode()
        fd = os.open(self.ledger_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, line)
            os.fsync(fd)
        finally:
            os.close(fd)

    def events(self) -> list:
        if not self.ledger_path.exists():
            return []
        out = []
        for ln in self.ledger_path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                out.append({"stage": "?", "event": "corrupt_line", "raw": ln[:80]})
        return out

    def stage_states(self) -> dict:
        """stage -> done | failed | interrupted (started, no end: process died) | never-run (absent)."""
        st = {}
        for e in self.events():
            s, ev = e.get("stage"), e.get("event")
            if s in (None, "run", "?"):
                continue
            if ev == "started":
                st[s] = {"state": "interrupted", "inputs": e.get("inputs")}
            elif ev == "done":
                st[s] = {"state": "done", "inputs": e.get("inputs"), "output": e.get("output")}
            elif ev == "failed":
                st[s] = {"state": "failed", "inputs": e.get("inputs"), "error": e.get("error")}
        return st

    def run_stage(self, name: str, fn, inputs: dict | None = None):
        """Run fn() once per (name, inputs). A done stage with identical inputs is skipped (resume);
        interrupted, failed or changed-input stages re-run. Returns (result_or_None, ran: bool)."""
        inputs = inputs or {}
        cur = self.stage_states().get(name)
        if cur and cur["state"] == "done" and cur.get("inputs") == inputs:
            return cur.get("output"), False
        self._log(name, "started", {"inputs": inputs})
        try:
            out = fn()
        except Exception as ex:  # a stage failure is recorded, then re-raised: never swallowed
            self._log(name, "failed", {"inputs": inputs, "error": "%s: %s" % (type(ex).__name__, str(ex)[:300])})
            raise
        self._log(name, "done", {"inputs": inputs, "output": out})
        return out, True

    def status(self) -> dict:
        return {"run_id": self.id, "stages": self.stage_states(), "events": len(self.events())}

    # -- content-addressed assets
    def put_asset(self, src_path, kind: str, tool: str = "uwre", tool_version: str = "1") -> dict:
        h = sha256_file(src_path)
        dst = self.dir / "assets" / h
        pool = os.environ.get("UWRE_POOL")  # optional shared pool: identical bytes already captured by an earlier run are hard-linked, not copied (UWRE-31)
        if not dst.exists():
            pooled = Path(pool) / h if pool else None
            if pooled is not None and pooled.exists() and sha256_file(pooled) == h:
                try:
                    os.link(pooled, dst)
                    self._log("pool", "hit", {"sha256": h})
                except OSError:
                    pooled = None
            else:
                pooled = None
            if pooled is None:
                tmp = dst.with_name(h + ".tmp-%d" % os.getpid())
                with open(src_path, "rb") as a, open(tmp, "wb") as b:
                    for chunk in iter(lambda: a.read(1 << 20), b""):
                        b.write(chunk)
                os.replace(tmp, dst)
                if pool:
                    try:
                        Path(pool).mkdir(parents=True, exist_ok=True)
                        if not (Path(pool) / h).exists():
                            os.link(dst, Path(pool) / h)
                        self._log("pool", "miss", {"sha256": h})
                    except OSError as e:
                        self._log("pool", "link_error", {"sha256": h, "error": repr(e)})
        return {"kind": kind, "path": "assets/" + h, "sha256": h, "captured_at": _now(),
                "tool": tool, "tool_version": tool_version, "origin": os.fspath(src_path)}

    def verify_assets(self, evidence: dict) -> list:
        """Re-hash every referenced asset; returns [(id, code)] for missing or tampered files."""
        bad = []
        for eid, rec in evidence.items():
            p = self.dir / rec["path"]
            if not p.exists():
                bad.append((eid, "MISSING_ASSET"))
            elif sha256_file(p) != rec["sha256"]:
                bad.append((eid, "HASH_MISMATCH"))
        return bad

    # -- DNA persistence
    def save_dna(self, dna: dict) -> None:
        _atomic_write(self.dir / "dna.json", json.dumps(dna, indent=1, sort_keys=True).encode())

    def load_dna(self) -> dict:
        return json.loads((self.dir / "dna.json").read_text(encoding="utf-8"))
