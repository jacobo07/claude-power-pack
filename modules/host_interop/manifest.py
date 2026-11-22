"""Ownership manifest, backups, journalled atomic apply, rollback and the managed config.toml block.

Plan 02-04. Everything the Codex half writes into CODEX_HOME is recorded in
<CODEX_HOME>/.cpp-host-interop/manifest.json (schema host-interop-manifest/1):
  files[rel] = {path, sha256_before (null = the installer created it), sha256_after, owner, backup, history}.
Classification of a planned action against disk:
  NOOP     owned, disk equals sha256_after, planned content equal -> nothing is written, not even the manifest
  CREATE   absent and not owned
  MISSING  owned but deleted by hand -> recreated
  UPDATE   owned, disk equals sha256_after, planned content differs
  DRIFT    owned, disk differs from sha256_after -> refused without --repair (edited bytes backed up first)
  FOREIGN  exists, not owned -> never touched, reported
Only the standard library. auth.json is never opened or hashed: every path goes through
codex_home.assert_codex_target before any filesystem call, and only planned or owned paths are ever read.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .codex_home import assert_codex_target

SCHEMA = "host-interop-manifest/1"
OWNER = "cpp-host-interop"
DIR_REL = ".cpp-host-interop"
MANIFEST_REL = f"{DIR_REL}/manifest.json"
BACKUP_REL = f"{DIR_REL}/backups"

NOOP, CREATE, UPDATE, DRIFT, FOREIGN, MISSING = "NOOP", "CREATE", "UPDATE", "DRIFT", "FOREIGN", "MISSING"


@dataclass
class ApplyResult:
    rows: list = field(default_factory=list)   # (kind, rel, note)
    wrote: int = 0


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path) -> str:
    return sha256_bytes(Path(path).read_bytes())


# --------------------------------------------------------------------------- manifest file

def new_manifest() -> dict:
    return {"schema": SCHEMA, "owner": OWNER, "files": {}, "dirs_created": []}


def manifest_path(home) -> Path:
    return Path(home) / MANIFEST_REL


def load_manifest(home) -> dict:
    _ = None  # HASH-ANCHOR
    p = manifest_path(home)
    if not p.is_file():
        return new_manifest()
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError(f"manifest schema {data.get('schema')!r} is not {SCHEMA}")
    data.setdefault("files", {})
    data.setdefault("dirs_created", [])
    return data


def _atomic_write(path: Path, data: bytes) -> None:
    """Temp file in the destination directory, then os.replace: never an in-place truncating write."""
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".cpp-tmp-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def save_manifest(home, manifest: dict) -> None:
    p = manifest_path(home)
    p.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(p, (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode("utf-8"))


# --------------------------------------------------------------------------- classification

def classify(rel: str, content: bytes, manifest: dict, home, force=()) -> tuple:
    target = assert_codex_target(home, rel)
    entry = manifest["files"].get(rel)
    if not target.is_file():
        if target.exists():
            return FOREIGN, "exists and is not a regular file"
        return (MISSING, "owned file is gone") if entry else (CREATE, "")
    disk = _sha_file(target)
    if entry is None:
        if rel in force:
            return UPDATE, "managed edit of an unowned file (backed up first)"
        return FOREIGN, "exists and is not owned"  # FOREIGN-ANCHOR
    if disk != entry["sha256_after"]:
        return DRIFT, "disk differs from the recorded sha256_after"
    return (NOOP, "") if disk == sha256_bytes(content) else (UPDATE, "planned content changed")


def classify_all(actions, home, manifest, force=()) -> list:
    rows = []
    for a in actions:
        kind, note = classify(a.rel, a.content, manifest, home, force)
        rows.append((kind, a.rel, note))
    return rows


def orphan_drift(actions, home, manifest) -> list:
    """Owned paths the current plan no longer mentions: report DRIFT/MISSING for them (check only)."""
    planned = {a.rel for a in actions}
    out = []
    for rel, e in sorted(manifest["files"].items()):
        if rel in planned:
            continue
        t = assert_codex_target(home, rel)
        if not t.is_file():
            out.append((MISSING, rel, "owned file is gone"))
        elif _sha_file(t) != e["sha256_after"]:
            out.append((DRIFT, rel, "disk differs from the recorded sha256_after"))
    return out


# --------------------------------------------------------------------------- journalled apply

def _ensure_parent(target: Path, home: Path, created: list) -> None:
    missing = []
    d = target.parent
    while not d.exists() and d != home and d.parent != d:
        missing.append(d)
        d = d.parent
    target.parent.mkdir(parents=True, exist_ok=True)
    created.extend(reversed(missing))


def _restore(journal, created_dirs, home: Path, pre_dir_exists: bool, bdir: Path) -> None:
    for target, existed, backup in reversed(journal):
        if existed:
            _atomic_write(target, backup.read_bytes())
        else:
            try:
                target.unlink()
            except FileNotFoundError:
                pass
    for d in reversed(created_dirs):
        try:
            d.rmdir()
        except OSError:
            pass
    if not pre_dir_exists:
        shutil.rmtree(home / DIR_REL, ignore_errors=True)
    else:
        shutil.rmtree(bdir, ignore_errors=True)


def apply_journalled(actions, home, manifest: dict, ts: str, repair: bool = False, force=()) -> ApplyResult:
    """Classify, then write. Any exception restores every touched file from backup, removes every created
    file and directory, leaves the manifest untouched and re-raises. The manifest is saved last."""
    home = Path(home)
    rows = []
    todo = []
    for act in actions:
        kind, note = classify(act.rel, act.content, manifest, home, force)
        rows.append((kind, act.rel, note))
        if kind in (CREATE, UPDATE, MISSING) or (kind == DRIFT and repair):
            todo.append((kind, act))
    if not todo:  # NOOP-EARLY
        return ApplyResult(rows, 0)

    bdir = home / BACKUP_REL / ts
    pre_dir_exists = (home / DIR_REL).exists()
    journal: list = []
    created_dirs: list = []
    new_manifest_ = json.loads(json.dumps(manifest))
    try:
        for kind, act in todo:
            target = assert_codex_target(home, act.rel)
            existed = target.is_file()
            backup_rel = None
            old = b""
            if existed:
                old = target.read_bytes()
                backup_rel = f"{BACKUP_REL}/{ts}/{act.rel}"
                bpath = home / backup_rel
                bpath.parent.mkdir(parents=True, exist_ok=True)
                bpath.write_bytes(old)
            else:
                bpath = None
            journal.append((target, existed, bpath))
            _ensure_parent(target, home, created_dirs)
            _atomic_write(target, act.content)
            after = sha256_bytes(act.content)
            entry = new_manifest_["files"].get(act.rel)
            if entry is None:
                new_manifest_["files"][act.rel] = {
                    "path": act.rel,
                    "sha256_before": sha256_bytes(old) if existed else None,
                    "sha256_after": after,
                    "owner": OWNER,
                    "backup": backup_rel,
                    "history": [],
                }
            else:
                entry["history"].append({
                    "ts": ts,
                    "action": {DRIFT: "repair", MISSING: "recreate"}.get(kind, "update"),
                    "sha256_from": sha256_bytes(old) if existed else None,
                    "backup": backup_rel,
                })
                entry["sha256_after"] = after
        known = set(new_manifest_["dirs_created"])
        for d in created_dirs:
            rel_d = os.path.relpath(str(d), str(home)).replace(os.sep, "/")
            if rel_d not in known:
                new_manifest_["dirs_created"].append(rel_d)
        save_manifest(home, new_manifest_)
    except BaseException:
        _restore(journal, created_dirs, home, pre_dir_exists, bdir)  # RESTORE-ANCHOR
        raise
    manifest.clear()
    manifest.update(new_manifest_)
    return ApplyResult(rows, len(todo))


# --------------------------------------------------------------------------- rollback

def rollback(home, dry_run: bool = False) -> tuple:
    """Return (rc, rows). Removes files the installer created (only when disk still equals sha256_after) and
    restores overwritten files from their original backup (only when disk still equals sha256_after).
    Anything else is LEFT and reported (rc 3); nothing the installer does not own is ever deleted."""
    home = Path(home)
    if not manifest_path(home).is_file():
        return 0, [("NOTHING", "-", "no manifest: nothing to roll back")]
    m = load_manifest(home)
    rows = []
    order = sorted(m["files"], reverse=True)
    for rel in order:  # ROLLBACK-LOOP
        e = m["files"][rel]
        target = assert_codex_target(home, rel)
        if not target.is_file():
            rows.append(("GONE", rel, "already absent" if e["sha256_before"] is None else "missing; original not restored"))
            if e["sha256_before"] is not None and e.get("backup"):
                if not dry_run:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    _atomic_write(target, (home / e["backup"]).read_bytes())
                rows[-1] = ("RESTORED", rel, "recreated from the original backup")
            continue
        cur = _sha_file(target)
        if e["sha256_before"] is None:
            if cur == e["sha256_after"]:
                if not dry_run:
                    target.unlink()
                rows.append(("REMOVED", rel, ""))
            else:
                rows.append(("LEFT", rel, "modified since install; not removed"))
        else:
            if cur == e["sha256_before"]:
                rows.append(("RESTORED", rel, "already original"))
            elif cur == e["sha256_after"]:
                data = (home / e["backup"]).read_bytes()
                if sha256_bytes(data) != e["sha256_before"]:
                    rows.append(("LEFT", rel, "backup does not match sha256_before; not restored"))
                else:
                    if not dry_run:
                        _atomic_write(target, data)
                    rows.append(("RESTORED", rel, "original bytes restored"))
            else:
                rows.append(("LEFT", rel, "modified since install; not restored"))
    left = [r for r in rows if r[0] == "LEFT"]
    if not dry_run:
        for rel_d in sorted(m["dirs_created"], key=len, reverse=True):
            try:
                (home / rel_d).rmdir()
            except OSError:
                pass
        if not left:
            manifest_path(home).unlink()
    return (3 if left else 0), rows


# --------------------------------------------------------------------------- managed config.toml block

_TABLE_RE = re.compile(r"^\s*\[\[?\s*([^\]]+?)\s*\]\]?\s*(?:#.*)?$")
_HEADER_FIRST_RE = re.compile(r"^\s*\[[^\[\]]")
_MODEL_RE = re.compile(r"^\s*model\s*=")


def _begin(block_id: str) -> str:
    return f"# >>> cpp-host-interop:{block_id} >>>"


def _end(block_id: str) -> str:
    return f"# <<< cpp-host-interop:{block_id} <<<"


def _tables(text: str) -> set:
    return {m.group(1) for m in (_TABLE_RE.match(ln) for ln in text.splitlines()) if m}


def validate_block(original: str, body: str) -> None:
    """Raise ValueError naming the refusal reason, else return."""
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines or not _HEADER_FIRST_RE.match(lines[0]):  # HEADER-ANCHOR
        raise ValueError("refused: block body must begin with a table header")
    for t in _tables(body):
        if t == "projects" or t.startswith("projects."):
            raise ValueError("refused: block body touches a [projects table")
    if any(_MODEL_RE.match(ln) for ln in body.splitlines()):  # MODEL-ANCHOR
        raise ValueError("refused: block body sets the model key")
    dup = _tables(body) & _tables(original)
    if dup:
        raise ValueError(f"refused: block body duplicates existing table(s) {sorted(dup)}")
    try:
        tomllib.loads(body)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"refused: block body is not valid TOML: {exc}") from exc


def add_block(original: str, block_id: str, body: str) -> str:
    if _begin(block_id) in original:
        raise ValueError(f"refused: block {block_id} already present")
    validate_block(original, body)
    base = original if original.endswith("\n") or not original else original + "\n"
    out = f"{base}\n{_begin(block_id)}\n{body.rstrip(chr(10))}\n{_end(block_id)}\n"
    tomllib.loads(out)
    return out


def remove_block(text: str, block_id: str) -> str:
    pat = re.compile(r"\n?" + re.escape(_begin(block_id)) + r"\n.*?" + re.escape(_end(block_id)) + r"\n", re.DOTALL)
    return pat.sub("", text, count=1)


def edit_config_block(home, block_id: str, body: str, ts: str) -> ApplyResult:
    """Seam only: Phase 2 ships no real config.toml edit. The edit is journalled through the manifest so
    rollback restores config.toml byte for byte."""
    home = Path(home)
    cfg = home / "config.toml"
    original = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""

    class _A:
        rel = "config.toml"
        content = add_block(original, block_id, body).encode("utf-8")

    manifest = load_manifest(home)
    return apply_journalled([_A], home, manifest, ts, force=("config.toml",))
