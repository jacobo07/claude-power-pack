#!/usr/bin/env python3
"""uaef_state_detector: judge the state layer of a project on four durability criteria (UAEF W8, phase 9).

    python tools/uaef_state_detector.py <repo_root> [--state <relpath> ...] [--json]

Criteria, each read from the PARSED SOURCE of the state layer (python `ast`; the subject is never imported, executed or
shelled out to; a word in a comment or docstring counts for nothing; a file that does not parse is listed and counts
for nothing):

  fencing   a write is guarded by a fence / version / epoch / generation / lease-token column compared with a bound
            parameter (a `... AND fence = ?` fragment), or a comparison on such a name.
  fsync     an os.fsync call, or a synchronous pragma set to FULL or EXTRA; ABSENT when a synchronous pragma is OFF.
  identity  a pid-based liveness decision (pid_exists, os.kill(pid, 0), an is-alive helper) is backed by a create-time,
            start-time, start-ticks, boot-id or proc-created identifier.
  liveness  a heartbeat or lease-expiry field exists; ABSENT when the only staleness signal is a file modification time.

A criterion is PRESENT, ABSENT or NOT_APPLICABLE (the layer does not do the thing the criterion governs). Exit 0 when no
applicable criterion is ABSENT and at least one is PRESENT; 1 when any applicable criterion is ABSENT; 2 when nothing
could be judged (no readable python file in the layer, no criterion applies, a path missing or outside the repo root).
An empty or unreadable layer is never a pass.

LIMIT, stated plainly. This detector proves the PRESENCE of each mechanism somewhere in the state layer. It does not
prove that every write site is guarded, that every file write is fsynced, or that every pid check uses the identity: it
is heuristic by construction and reads names and string fragments, not data flow. A project can pass and still have an
unguarded write site. For this repo the per-site coverage is pinned by the V-DJ-ADV suite (tools/test_durable_job_adv.py).
tools/ is outside the liveness reachability scan (modules/liveness/reachability.py covers modules/ only); the donegate, the
V-W8 tests and the persistent_state baseline entries invoke this file.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from pathlib import Path

# Mutation-drill switches (tests only). The shipped values are the safe ones.
_USE_RAW_TEXT = False      # True: evidence is matched in raw source text, so comments count (V-W8-DET-MUT-RAW-TEXT)
_ABSENT_FAILS = True       # False: an ABSENT criterion does not change the exit code (V-W8-DET-MUT-ABSENT-PASSES)
_EMPTY_IS_UNJUDGED = True  # False: an empty layer exits 0 (V-W8-DET-MUT-EMPTY-PASSES)

CRITERIA = ("fencing", "fsync", "identity", "liveness")
PRESENT, ABSENT, NOT_APPLICABLE = "PRESENT", "ABSENT", "NOT_APPLICABLE"
SKIP_DIRS = {".git", "node_modules", "__pycache__", "venv", ".venv", "env", ".tox", "site-packages", "dist", "build"}
MAX_FILE_BYTES = 2_000_000
MAX_LAYER_FILES = 400
MAX_WALK_FILES = 5000
MAX_WALK_DEPTH = 8

MUTATING_SQL = re.compile(r"(?i)\b(update\s+[\w\".`\[\]]+\s+set|delete\s+from|replace\s+into|insert\s+or\s+replace)\b")
# A guard is an extra condition on the write ("... AND fence = ?"), not the primary key lookup ("WHERE version = ?").
FENCE_GUARD = re.compile(r"(?i)\band\s+(?:\w+\.)?(?:fence|fence_token|fencing_token|version|epoch|generation|"
                         r"lease_token)\s*=\s*(?:\?|:\w+|%s|\$\d+)")
PRAGMA_SYNC = re.compile(r"(?i)pragma\s+synchronous\s*=\s*(\w+)")
SQL_WORDS = re.compile(r"(?i)\b(create\s+table|alter\s+table|insert|update|select|delete)\b")
FENCE_TOKENS = {"fence", "epoch", "generation", "fencing", "fence_token", "lease_token", "fencing_token"}
IDENTITY_NAMES = re.compile(r"(?i)^(create_time|start_time|starttime|start_ticks|boot_id|proc_created|process_created|"
                            r"creation_time|created_at_ticks)$")
LIVENESS_HELPERS = {"is_alive", "pid_alive", "is_process_alive", "process_alive", "pid_is_alive", "pid_is_running"}
HEARTBEAT_NAMES = re.compile(r"(?i)heartbeat|lease_expires|lease_until|lease_expiry|lease_deadline|expires_at|lease_exp")
MTIME_NAMES = re.compile(r"(?i)^(st_mtime|st_mtime_ns|getmtime|mtime|mtime_ns|modification_time|modified_time)$")
STALE_TOKENS = {"stale", "staleness", "timeout", "age", "expiry", "expire", "expired", "expires", "lease", "ttl",
                "idle", "old"}
FILE_WRITE_ATTRS = {"write_text", "write_bytes", "rename"}
FILE_WRITE_DOTTED = {"os.replace", "os.rename", "shutil.move"}


# --------------------------------------------------------------------------------------------------- fact collection
def _dotted(node) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts)).lower()


def _const_str(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _tokens(name: str) -> set:
    return {t for t in re.split(r"[_\W]+", name.lower()) if t}


def facts_from_ast(src: str):
    """-> facts dict or None when the file does not parse. Evidence is calls, identifiers and string constants."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    skip = set()
    for node in ast.walk(tree):                          # docstrings and bare string statements are not evidence
        if isinstance(node, ast.Expr) and _const_str(node.value) is not None:
            skip.add(id(node.value))
    names, calls, consts, compares = [], [], [], []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Name):
            names.append((node.id.lower(), line))
        elif isinstance(node, ast.Attribute):
            names.append((node.attr.lower(), line))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append((node.name.lower(), line))
        elif isinstance(node, ast.arg):
            names.append((node.arg.lower(), line))
        elif isinstance(node, ast.keyword) and node.arg:
            names.append((node.arg.lower(), line))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
            consts.append((node.value, line))
        elif isinstance(node, ast.Call):
            d = _dotted(node.func)
            mode = None
            if (isinstance(node.func, ast.Name) and node.func.id == "open") or d == "io.open":
                margs = node.args[1:2]                  # open(path, mode)
            elif isinstance(node.func, ast.Attribute) and node.func.attr == "open":
                margs = node.args[:1]                   # path.open(mode)
            else:
                margs = None
            if margs is not None:
                mode = _const_str(margs[0]) if margs else None
                for kw in node.keywords:
                    if kw.arg == "mode":
                        mode = _const_str(kw.value)
            kill0 = d == "os.kill" and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) \
                and node.args[1].value == 0
            calls.append({"name": d, "line": line, "mode": mode, "kill0": kill0})
        elif isinstance(node, ast.Compare):
            compares.append(node)
    funcs = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            inner = {node.name.lower()}
            has_cmp = False
            for sub in ast.walk(node):
                if isinstance(sub, ast.Name):
                    inner.add(sub.id.lower())
                elif isinstance(sub, ast.Attribute):
                    inner.add(sub.attr.lower())
                elif isinstance(sub, ast.arg):
                    inner.add(sub.arg.lower())
                elif isinstance(sub, ast.Compare) or (isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.Sub)):
                    has_cmp = True
            funcs.append({"line": node.lineno, "names": inner, "has_cmp": has_cmp})
    cmp_fence = []     # a fence-named value compared for equality with another non-constant value (not `fence < 1`)
    for c in compares:
        if not all(isinstance(op, (ast.Eq, ast.NotEq)) for op in c.ops):
            continue
        operands = [c.left, *c.comparators]
        named = [o for o in operands if _tokens(o.id if isinstance(o, ast.Name) else o.attr
                                                if isinstance(o, ast.Attribute) else "") & FENCE_TOKENS]
        others = [o for o in operands if o not in named and not isinstance(o, ast.Constant)]
        if named and others:
            cmp_fence.append((_dotted(named[0]) or "fence", c.lineno))
    return {"names": names, "calls": calls, "consts": consts, "funcs": funcs, "cmp_fence": cmp_fence}


def facts_from_raw(src: str) -> dict:
    """Drill mutant (_USE_RAW_TEXT): every line is a 'constant', every word a name, every x( a call. Comments count."""
    names, calls, consts = [], [], []
    for n, ln in enumerate(src.splitlines(), 1):
        consts.append((ln, n))
        for w in re.findall(r"[A-Za-z_]\w*", ln):
            names.append((w.lower(), n))
        for m in re.finditer(r"([A-Za-z_][\w.]*)\s*\(", ln):
            mode = None
            if m.group(1) in ("open", "io.open"):
                mm = re.search(r"open\([^)]*['\"]([wax+]+b?)['\"]", ln)
                mode = mm.group(1) if mm else None
            calls.append({"name": m.group(1).lower(), "line": n, "mode": mode,
                          "kill0": bool(re.search(r"os\.kill\([^,]+,\s*0\s*\)", ln))})
    funcs = [{"line": 1, "names": {w for w, _ in names}, "has_cmp": bool(re.search(r"[<>]|==", src))}]
    return {"names": names, "calls": calls, "consts": consts, "funcs": funcs, "cmp_fence": []}


# ------------------------------------------------------------------------------------------------------- criteria
def _first(items, pred):
    for it in items:
        if pred(it):
            return it
    return None


def judge_criteria(layer: list) -> dict:
    """layer: [(relpath, facts)]. -> {criterion: {status, evidence: [{file, line, detail}], reason}}."""
    def ev(file, line, detail):
        return {"file": file, "line": line, "detail": detail}

    out = {}
    sql_mut, writes, guards, fsyncs, sync_off, sync_any = [], [], [], [], [], []
    pid_live, ident, heart, mtime_stale, cmp_fence = [], [], [], [], []
    for rel, f in layer:
        for text, line in f["consts"]:
            if MUTATING_SQL.search(text):
                sql_mut.append(ev(rel, line, "mutating SQL statement"))
            if FENCE_GUARD.search(text):
                if not re.search(r"(?i)\bselect\b", text):      # a WHERE version = ? on a read guards no write
                    guards.append(ev(rel, line, f"guard fragment {text.strip()[:60]!r}"))
            for m in PRAGMA_SYNC.finditer(text):
                val = m.group(1).upper()
                item = ev(rel, line, f"PRAGMA synchronous={val}")
                sync_any.append(item)
                if val in ("FULL", "EXTRA", "2", "3"):
                    fsyncs.append(item)
                elif val in ("OFF", "0"):
                    sync_off.append(item)
            if SQL_WORDS.search(text) and HEARTBEAT_NAMES.search(text):
                heart.append(ev(rel, line, "heartbeat / lease-expiry column in SQL"))
        for c in f["calls"]:
            n = c["name"]
            if (c["mode"] and re.search(r"[wax+]", c["mode"])) or n in FILE_WRITE_DOTTED \
                    or n.rsplit(".", 1)[-1] in FILE_WRITE_ATTRS:
                writes.append(ev(rel, c["line"], f"file write via {n or 'open'}"))
            if n.endswith("fsync") or n.endswith("fdatasync"):
                fsyncs.append(ev(rel, c["line"], f"call {n}"))
            if n.endswith("pid_exists") or c["kill0"] or n.rsplit(".", 1)[-1] in LIVENESS_HELPERS:
                pid_live.append(ev(rel, c["line"], "pid-based liveness decision (" + (n or "os.kill") + ")"))
        for nm, line in f["names"]:
            if nm in LIVENESS_HELPERS:
                pid_live.append(ev(rel, line, f"liveness helper {nm}"))
            if IDENTITY_NAMES.match(nm):
                ident.append(ev(rel, line, f"identity attribute {nm}"))
            if HEARTBEAT_NAMES.search(nm):
                heart.append(ev(rel, line, f"heartbeat / lease-expiry name {nm}"))
        for fn in f["funcs"]:
            if any(MTIME_NAMES.match(n) for n in fn["names"]) and fn["has_cmp"] \
                    and any(_tokens(n) & STALE_TOKENS for n in fn["names"]):
                mtime_stale.append(ev(rel, fn["line"], "modification time compared in a staleness function"))
        cmp_fence += [ev(rel, line, f"comparison on {nm}") for nm, line in f["cmp_fence"]]

    # fencing
    if not (sql_mut or writes):
        out["fencing"] = {"status": NOT_APPLICABLE, "evidence": [], "reason": "the layer mutates no state"}
    elif guards or cmp_fence:
        out["fencing"] = {"status": PRESENT, "evidence": (guards or cmp_fence)[:3], "reason": "a write is fence-guarded"}
    else:
        out["fencing"] = {"status": ABSENT, "evidence": (sql_mut or writes)[:3],
                          "reason": "state is written and no write is guarded by a fence / version / epoch column"}
    # fsync
    if sync_off:
        out["fsync"] = {"status": ABSENT, "evidence": sync_off[:3], "reason": "a synchronous pragma is OFF"}
    elif not (writes or sync_any):
        out["fsync"] = {"status": NOT_APPLICABLE, "evidence": [], "reason": "the layer writes no files"}
    elif fsyncs:
        out["fsync"] = {"status": PRESENT, "evidence": fsyncs[:3], "reason": "an fsync or synchronous FULL exists"}
    else:
        out["fsync"] = {"status": ABSENT, "evidence": (writes or sync_any)[:3],
                        "reason": "files are written and no fsync or synchronous FULL exists"}
    # identity
    if not pid_live:
        out["identity"] = {"status": NOT_APPLICABLE, "evidence": [], "reason": "no pid-based liveness decision"}
    elif ident:
        out["identity"] = {"status": PRESENT, "evidence": ident[:3], "reason": "a pid is paired with a create-time identity"}
    else:
        out["identity"] = {"status": ABSENT, "evidence": pid_live[:3],
                           "reason": "liveness is decided from a pid and no create-time / start-ticks identity is used"}
    # liveness
    if heart:
        out["liveness"] = {"status": PRESENT, "evidence": heart[:3], "reason": "a heartbeat or lease-expiry field exists"}
    elif mtime_stale:
        out["liveness"] = {"status": ABSENT, "evidence": mtime_stale[:3],
                           "reason": "staleness is judged from a modification time only"}
    else:
        out["liveness"] = {"status": NOT_APPLICABLE, "evidence": [], "reason": "no staleness decision in the layer"}
    return out


def verdict_of(criteria: dict, n_files: int) -> tuple:
    """-> (verdict, exit_code)."""
    if n_files == 0:
        return ("UNJUDGED", 2) if _EMPTY_IS_UNJUDGED else ("PASS", 0)
    status = [c["status"] for c in criteria.values()]
    if PRESENT not in status and ABSENT not in status:
        return "UNJUDGED", 2
    if ABSENT in status and _ABSENT_FAILS:
        return "FAIL", 1
    return "PASS", 0


# ------------------------------------------------------------------------------------------------- layer discovery
def _inside(root: Path, p: Path) -> bool:
    return p == root or root in p.parents


def _py_files(base: Path):
    if base.is_file():
        return [base] if base.suffix == ".py" else []
    out = []
    for dp, dns, fns in os.walk(base):
        depth = len(Path(dp).relative_to(base).parts)
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".") and depth < MAX_WALK_DEPTH]
        out += [Path(dp) / f for f in sorted(fns) if f.endswith(".py")]
        if len(out) >= MAX_WALK_FILES:
            break
    return sorted(out)


def collect_layer(root: Path, state) -> tuple:
    """-> (files, errors). files: [Path]; an escape, a missing path or an unreadable root is an error (exit 2)."""
    errors, files = [], []
    if not root.is_dir():
        return [], [f"repo root {root} is not a directory"]
    if state:
        for rel in state:
            p = (root / rel).resolve()
            if not _inside(root, p):
                errors.append(f"--state {rel!r} escapes the repo root")
            elif not p.exists():
                errors.append(f"--state {rel!r} does not exist")
            else:
                files += _py_files(p)
    else:
        for p in _py_files(root):
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if re.search(r"(?m)^\s*(import|from)\s+sqlite3\b", text) or re.search(r"\bopen\(|write_text|write_bytes", text):
                files.append(p)
    return sorted(set(files))[:MAX_LAYER_FILES], errors


def judge(repo_root, state=None) -> dict:
    root = Path(repo_root).resolve()
    files, errors = collect_layer(root, list(state) if state else None)
    layer, unparsed = [], []
    for p in files:
        if not _inside(root, p.resolve()):              # a symlink that points out of the repo is not read
            unparsed.append(f"{p.name} (resolves outside the repo root)")
            continue
        rel = p.resolve().relative_to(root).as_posix()
        try:
            if p.stat().st_size > MAX_FILE_BYTES:
                unparsed.append(f"{rel} (too large)")
                continue
            src = p.read_bytes().decode("utf-8", errors="replace")
        except OSError:
            unparsed.append(f"{rel} (unreadable)")
            continue
        facts = facts_from_raw(src) if _USE_RAW_TEXT else facts_from_ast(src)
        if facts is None:
            unparsed.append(f"{rel} (does not parse)")
        else:
            layer.append((rel, facts))
    criteria = judge_criteria(layer)
    if errors:
        verdict, code = "UNJUDGED", 2
    else:
        verdict, code = verdict_of(criteria, len(layer))
    if not layer:
        criteria = {c: {"status": NOT_APPLICABLE, "evidence": [], "reason": "no readable python file in the layer"}
                    for c in CRITERIA}
    return {"repo": str(root), "state": list(state or []), "files": len(layer), "unparsed": unparsed, "errors": errors,
            "criteria": {c: criteria[c] for c in CRITERIA}, "verdict": verdict, "exit_code": code}


def render(res: dict) -> str:
    lines = [f"state layer: {res['files']} python file(s) judged, {len(res['unparsed'])} not counted"
             + (f" ({', '.join(res['unparsed'][:3])})" if res["unparsed"] else "")]
    lines += [f"error: {e}" for e in res["errors"]]
    for c in CRITERIA:
        r = res["criteria"][c]
        e = r["evidence"][0] if r["evidence"] else None
        where = f"{e['file']}:{e['line']}  {e['detail']}" if e else r["reason"]
        lines.append(f"{c:<9} {r['status']:<14} {where}")
    lines.append(f"verdict: {res['verdict']} (exit {res['exit_code']})")
    lines.append("limit: presence of each mechanism in the state layer, not coverage of every write site")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="uaef_state_detector", description="judge a state layer: fencing, fsync, identity, liveness")
    ap.add_argument("repo_root")
    ap.add_argument("--state", action="append", default=[], help="repo-relative file or directory of the state layer")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    res = judge(args.repo_root, args.state)
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(render(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
